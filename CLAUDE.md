# Repository guide

This repository holds two unrelated areas:
- **ENG Logistics material** (`docs/` reports, `wallpaper/`) — leave it as it is unless the user asks.
- **AI Cinematic Production Studio** — everything below.

## AI Cinematic Production Studio

When the user gives an advertising scenario or brief in any language, use the **`produce-commercial`** skill. The studio is already installed, so **reuse it and never rebuild it per project**.

### Layout
| Path | Purpose |
|---|---|
| `.claude/agents/` | 11 specialist agents (creative-director → quality-inspector) |
| `.claude/skills/` | `produce-commercial`, `cinematic-prompting`, `quality-control`, `studio-setup` |
| `workflows/studio/` | Python pipeline: `cli.py` (entry), `backends/` (Wan local, ComfyUI, paid APIs behind a guard), `qc.py`, `sound.py`, `post.py` |
| `workflows/comfyui/` | ComfyUI API-format graphs for GPU machines |
| `models/` | `registry.json` (installed weights, licences, benchmarks) + README. **Weights live outside git** in `$STUDIO_MODELS_DIR` (default `/home/user/models_cache`) |
| `products/`, `characters/` | Reusable product / character sheets with fixed prompt fragments |
| `storyboards/` | Storyboards per project |
| `projects/<slug>/` | `project.json`, `shots.json` (the agent hand-off contract), concept, script, embeds, clips, qc, audio, edit |
| `renders/<slug>/` | Final deliveries + sidecar JSON (native vs delivery resolution) |
| `quality_reports/` | QC reports per project |
| `docs/ai-studio/` | Research (tools, licences, costs, hardware tiers) and the setup report |

### Commands (from the repo root)
```
PY=/home/user/studio-venv/bin/python
$PY -m workflows.studio.cli new --title "..." --brief "..." --format fhd --fps 24 --duration 15
$PY -m workflows.studio.cli encode <slug>      # text encoder stage (needs ~12 GB RAM)
$PY -m workflows.studio.cli generate <slug>    # long; run in background
$PY -m workflows.studio.cli qc <slug>          # then review contact sheets visually
$PY -m workflows.studio.cli review <slug> <shot> --scores '{...}' --notes "..."
$PY -m workflows.studio.cli post <slug> --sr --derive uhd,h265
$PY -m workflows.studio.cli report <slug>
```

### Hard rules
- Never call paid APIs or rent GPUs without explicit user approval and a cost estimate (`STUDIO_ALLOW_PAID=1` gate).
- Use only models with licences that fit the use. For client work, check `models/registry.json → license`. Non-commercial models (AnyFlow, MusicGen) are for internal drafts only.
- Do not run install scripts or ComfyUI custom nodes you have not read.
- QC is bounded: at most 3 attempts per shot. Report failures explicitly.
- Always state native vs upscaled resolution. Never present upscaled 4K as native.
- Generated packaging carries no text. Logos and typography come from VFX.
- Do not commit weights, `*.npy`, embeds or intermediate clips (see `.gitignore`).
