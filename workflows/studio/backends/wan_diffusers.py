"""Local Wan 2.x text-to-video backend (Hugging Face diffusers).

Runs on CUDA when present, otherwise on CPU in bfloat16 (uses AMX/AVX-512 on
modern Xeons). Generation is split in two stages so it fits in ~15 GB RAM:

  stage 1  encode_prompts()  - loads only the 5.7B umT5 text encoder, caches
                               prompt embeddings to projects/<slug>/embeds/,
                               then frees it.
  stage 2  generate()        - loads transformer + VAE only and renders from
                               the cached embeddings.
"""
from __future__ import annotations

import gc
import json
import os
import time
from pathlib import Path

import numpy as np

from .. import config


def _torch():
    import torch
    torch.set_num_threads(int(os.environ.get("STUDIO_THREADS", os.cpu_count() or 4)))
    return torch


def device_and_dtype():
    torch = _torch()
    if torch.cuda.is_available():
        return "cuda", torch.bfloat16
    return "cpu", torch.bfloat16


def model_path(backend: str) -> Path:
    repo = config.BACKENDS[backend]["repo"]
    return config.MODELS_DIR / repo.split("/")[-1]


def encode_prompts(backend: str, items: list[tuple[str, str, str]], out_dir: Path) -> list[Path]:
    """items = [(shot_id, prompt, negative)] -> cached .pt files."""
    torch = _torch()
    from diffusers import WanPipeline

    todo = [(sid, p, n) for sid, p, n in items if not _embed_valid(out_dir / f"{sid}.pt", p, n)]
    paths = [out_dir / f"{sid}.pt" for sid, _, _ in items]
    if not todo:
        return paths
    dev, dtype = device_and_dtype()
    pipe = WanPipeline.from_pretrained(model_path(backend), transformer=None, vae=None,
                                       torch_dtype=dtype)
    pipe.text_encoder.to(dev)
    with torch.inference_mode():
        for sid, prompt, negative in todo:
            pe, ne = pipe.encode_prompt(prompt=prompt, negative_prompt=negative,
                                        do_classifier_free_guidance=True,
                                        num_videos_per_prompt=1, max_sequence_length=512,
                                        device=dev, dtype=dtype)
            torch.save({"prompt": prompt, "negative": negative,
                        "prompt_embeds": pe.cpu(), "negative_embeds": ne.cpu()},
                       out_dir / f"{sid}.pt")
    del pipe
    gc.collect()
    return paths


def _embed_valid(path: Path, prompt: str, negative: str) -> bool:
    if not path.exists():
        return False
    torch = _torch()
    d = torch.load(path, map_location="cpu")
    return d.get("prompt") == prompt and d.get("negative") == negative


class WanRenderer:
    """Keeps transformer + VAE resident across shots."""

    def __init__(self, backend: str):
        torch = _torch()
        from diffusers import AutoencoderKLWan, WanPipeline, UniPCMultistepScheduler

        self.backend = backend
        self.cfg = config.BACKENDS[backend]
        self.dev, self.dtype = device_and_dtype()
        path = model_path(backend)
        vae = AutoencoderKLWan.from_pretrained(path, subfolder="vae", torch_dtype=torch.float32)
        self.pipe = WanPipeline.from_pretrained(path, vae=vae, text_encoder=None, tokenizer=None,
                                                torch_dtype=self.dtype)
        self.pipe.scheduler = UniPCMultistepScheduler.from_config(
            self.pipe.scheduler.config, flow_shift=self.cfg["flow_shift"])
        self.pipe.to(self.dev)
        self.pipe.vae.to(torch.float32)
        self.pipe.set_progress_bar_config(disable=False)

    def generate(self, embed_file: Path, out_mp4: Path, width: int, height: int,
                 num_frames: int, steps: int, guidance: float, seed: int) -> dict:
        torch = _torch()
        from diffusers.utils import export_to_video

        d = torch.load(embed_file, map_location="cpu")
        gen = torch.Generator(device="cpu").manual_seed(int(seed))
        t0 = time.time()
        with torch.inference_mode():
            frames = self.pipe(
                prompt_embeds=d["prompt_embeds"].to(self.dev, self.dtype),
                negative_prompt_embeds=d["negative_embeds"].to(self.dev, self.dtype),
                height=height, width=width, num_frames=num_frames,
                num_inference_steps=steps, guidance_scale=guidance,
                generator=gen, output_type="np",
            ).frames[0]
        elapsed = time.time() - t0
        frames = np.clip(frames, 0, 1)
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        export_to_video(list(frames), str(out_mp4), fps=self.cfg["native_fps"])
        np.save(out_mp4.with_suffix(".npy"), (frames * 255).astype(np.uint8))  # lossless for post
        info = {"file": str(out_mp4), "seconds": round(elapsed, 1), "width": width,
                "height": height, "frames": num_frames, "fps": self.cfg["native_fps"],
                "steps": steps, "guidance": guidance, "seed": seed,
                "device": self.dev, "backend": self.backend}
        out_mp4.with_suffix(".json").write_text(json.dumps(info, indent=2))
        return info
