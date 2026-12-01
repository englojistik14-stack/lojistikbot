---
name: studio-setup
description: Re-create or extend the studio runtime on a new machine (venv, model weights, GPU/ComfyUI options). Use only when models/registry.json shows missing weights or on a new computer — never for each new project.
---

# Studio setup on a new machine

1. Hardware check: `nvidia-smi` (GPU/VRAM), `nproc`, `free -h`, `df -h`.
2. Choose tier from `docs/ai-studio/RESEARCH.md → Hardware tiers`.
3. Python env:
   ```
   python3 -m venv ~/studio-venv
   ~/studio-venv/bin/pip install --index-url https://download.pytorch.org/whl/cpu torch torchvision   # or cu12x wheel on GPU
   ~/studio-venv/bin/pip install -r workflows/requirements.txt
   ```
4. Weights (outside git): `STUDIO_MODELS_DIR=~/models_cache bash workflows/download_models.sh <tier>`.
5. Verify: `~/studio-venv/bin/python -m workflows.studio.cli bench --embed <any cached .pt>`; write the number into `models/registry.json → benchmarks`.
6. GPU tier: install ComfyUI (github.com/comfyanonymous/ComfyUI, GPL-3.0) + ComfyUI-WanVideoWrapper; point `COMFYUI_URL` at it and use `workflows/comfyui/` graphs.

Network hosts needed in a restricted sandbox: huggingface.co, us.aws.cdn.hf.co (HF CDN), download.pytorch.org, download-r2.pytorch.org, github.com, release-assets.githubusercontent.com, raw.githubusercontent.com.
