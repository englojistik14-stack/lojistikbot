# AI Cinematic Production Studio — Technology research (Dec 2026)

Checked against the Hugging Face API (sizes, licences, update dates) and public docs on 2026-12-01. Before you approve any purchase, check the live price pages again. The prices below are list prices quoted in public comparisons, and they change often.

## 1. Video generation models

| Model | Weights | Licence / commercial | Size on disk | Min. hardware (practical) | Notes |
|---|---|---|---|---|---|
| **Wan 2.1 T2V 1.3B** ([HF](https://huggingface.co/Wan-AI/Wan2.1-T2V-1.3B-Diffusers)) | open | **Apache-2.0, commercial OK** | 28.9 GB (fp32 text encoder 22.7 GB) | 8 GB VRAM GPU; **runs on CPU** (bf16/AMX) slowly | **Installed and used for the test.** 480p, 16 fps, ≤81 frames |
| Wan 2.2 TI2V 5B ([HF](https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B-Diffusers)) | open | Apache-2.0 | 34.2 GB | 24 GB VRAM (offload: 12 GB) | 720p 24 fps, T2V+I2V. Next upgrade on GPU |
| Wan 2.2 A14B T2V/I2V | open | Apache-2.0 | ~120 GB | 48–80 GB VRAM (or fp8 + offload: 24 GB) | MoE high/low-noise experts. Best open Apache model |
| Wan2.2-Lightning ([HF](https://huggingface.co/lightx2v/Wan2.2-Lightning)) | open LoRA | Apache-2.0 | 1.2–2.5 GB | same as A14B | 4-step distillation, ~10× faster |
| HunyuanVideo 1.5 ([HF](https://huggingface.co/tencent/HunyuanVideo-1.5)) | open | Tencent Hunyuan Community licence. **Excludes EU/UK/South Korea**, and services over 100M MAU need a separate licence | 372 GB repo (8.3B model) | 24 GB VRAM with offload | Strong temporal consistency |
| LTX-2 / LTX-2.x ([HF](https://huggingface.co/Lightricks/LTX-2)) | open | LTX-2 Community licence: free under $10M annual revenue | 314 GB repo (19B) | 32–48 GB VRAM | Generates audio and video in one pass, fast. Repo updated 2026-10 |
| LTX-Video 0.9.x 2B/13B | open | LTXV Open Weights licence (revenue cap) | 254 GB repo | 12–24 GB | Fast drafts |
| AnyFlow-Wan2.1 1.3B ([HF](https://huggingface.co/nvidia/AnyFlow-Wan2.1-T2V-1.3B-Diffusers)) | open | **NVIDIA NSCLv1: NON-commercial** | 2.8 GB transformer | as Wan 1.3B | 4-step any-step distill. **Not used, because of the licence** |
| Self-Forcing (Wan 1.3B, [HF](https://huggingface.co/gdhe17/Self-Forcing)) | open | Apache-2.0 | 5.7 GB | 12 GB+ GPU | Real-time autoregressive 4-step. Lower fidelity |
| **Kling 3.x** (API) | closed | commercial per ToS | – | cloud | Very strong human motion. ~$0.14–0.28/s on fal.ai |
| **Google Veo 3.1** (API) | closed | commercial per Google ToS | – | cloud | Native audio. $0.40/s (1080p), Fast $0.10/s, Lite $0.05/s |
| Runway Gen-4 / Gen-4 Turbo (API) | closed | commercial | – | cloud | ~$0.05–0.12/s. Strong references/consistency |

## 2. Image, consistency and control

| Tool | Licence | Role |
|---|---|---|
| FLUX.1-schnell ([HF](https://huggingface.co/black-forest-labs/FLUX.1-schnell)) | Apache-2.0 | Keyframes / product stills (12B: GPU ≥ 16 GB) |
| FLUX.1-dev / Kontext | FLUX non-commercial (outputs may be used commercially per BFL terms, but check them) | Image editing, reference consistency |
| Stable Diffusion 3.5 / SDXL | Stability Community (free < $1M revenue) / OpenRAIL++ | Stills, inpainting |
| ControlNet (depth/canny), Wan ControlNets ([TheDenk](https://huggingface.co/TheDenk/wan2.1-t2v-1.3b-controlnet-depth-v1)) | Apache-2.0 / various | Shape lock for product geometry |
| IP-Adapter / PuLID / Wan VACE / Phantom | Apache-2.0 (VACE) / various | Character and product identity across shots |
| Blender MCP ([github](https://github.com/ahujasid/blender-mcp), now `mcp-for-blender`) | MIT | Exact 3D product model → keyframes → I2V. `claude mcp add blender uvx mcp-for-blender` (needs a Blender GUI install) |

## 3. Post-production, audio, editing

| Tool | Licence | Status here |
|---|---|---|
| FFmpeg 6.1 | LGPL/GPL | **installed** (system) |
| Real-ESRGAN `realesr-general-x4v3` ([github](https://github.com/xinntao/Real-ESRGAN)) | BSD-3 | **installed** (own loader in `post.py`, no basicsr) |
| Practical-RIFE / RIFE 4.x | MIT | Recommended upgrade for frame interpolation. Currently FFmpeg `minterpolate` MCI |
| Remotion + Agent Skills ([docs](https://www.remotion.dev/docs/ai/skills)) | Remotion licence (free for individuals/≤3 staff, company licence otherwise) | Recommended for motion-graphics end cards. Install: `npx remotion skills add` |
| ComfyUI ([github](https://github.com/comfyanonymous/ComfyUI)) + WanVideoWrapper | GPL-3.0 / Apache-2.0 | Client built (`backends/remote.py`). Server only makes sense on a GPU machine |
| Kokoro-82M TTS ([HF](https://huggingface.co/hexgrad/Kokoro-82M)) | Apache-2.0 | Recommended VO (CPU-capable, 0.4 GB) |
| Stable Audio Open Small | Stability Community licence (gated) | Optional music/SFX generator |
| MusicGen | CC-BY-NC weights: **non-commercial** | Rejected |
| LatentSync / MuseTalk (lip-sync) | Apache-2.0 / MIT | For spokesperson ads, GPU only |
| Procedural sound engine (`workflows/studio/sound.py`) | own code | **installed**. Royalty-free by construction |

## 4. Hardware tiers

| Tier | Machine | Recommended stack | 15 s ad (5 shots) render |
|---|---|---|---|
| **0 (this sandbox)** | 4 vCPU Xeon (AMX-bf16), 15 GB RAM, **no GPU**, 60 GB disk | Wan2.1-1.3B CPU, 832×480 native → Real-ESRGAN + interpolation → 1080p | see `models/registry.json → benchmarks` (hours) |
| 1 | RTX 4090/5090 24–32 GB | Wan2.2 TI2V-5B, or Wan2.2 A14B fp8 + Lightning LoRA, ComfyUI | 5–15 min |
| 2 | Cloud H100 80 GB (~$2–3/h on RunPod/Lambda/Vast) | Wan2.2 A14B full, HunyuanVideo 1.5, LTX-2 | ~10 min ≈ **$0.5–1 per ad** of compute |
| 3 | Paid API | Kling 3 / Veo 3.1 / Runway Gen-4 | minutes. 15 s × 3 takes ≈ **$6–18** (Kling), **$18** (Veo 3.1 1080p) |

Paid services are disabled in code unless `STUDIO_ALLOW_PAID=1` is set (`backends/remote.py`).

## 5. Security notes
- Model weights came only from the official organisation repos (Wan-AI, xinntao releases). Weights load as safetensors. The Real-ESRGAN `.pth` is loaded with `torch.load` (weights_only default in torch ≥ 2.6).
- No third-party install scripts were run. ComfyUI custom nodes run arbitrary Python, so on GPU machines install only reviewed nodes.

## Sources
- [ltx.io – best open-source video models](https://ltx.io/blog/best-open-source-video-generation-models) · [aimagicx – Wan 2.2 vs HunyuanVideo 1.5 vs LTX](https://www.aimagicx.com/blog/open-source-ai-video-models-comparison-2026) · [dev.to – open-source video benchmark](https://dev.to/jondavis/open-source-ai-video-generators-in-2026-a-developers-benchmark-stack-guide-54i3)
- [invideo – AI video model pricing (Aug 2026)](https://invideo.io/blog/ai-video-model-pricing) · [fal.ai – AI video generators](https://fal.ai/learn/tools/ai-video-generators) · [developersdigest – fal video pricing](https://www.developersdigest.tech/models/video-generation/fal)
- [Remotion Agent Skills](https://www.remotion.dev/docs/ai/skills) · [Blender MCP](https://github.com/ahujasid/blender-mcp)
