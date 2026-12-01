# Models

Weights are **not** stored in git. They live in `$STUDIO_MODELS_DIR` (default `/home/user/models_cache`).
`registry.json` lists what is installed, the licence and commercial status of each model, and measured benchmarks.

Install or refresh: `bash workflows/download_models.sh [cpu|gpu24|gpu80]` (see `docs/ai-studio/RESEARCH.md` for the tiers).

Before adding a model: check its licence for commercial use, prefer safetensors, download it only from the official organisation repo, and record it in `registry.json`.
