---
name: produce-commercial
description: End-to-end AI commercial production. Use whenever the user gives an advertising scenario, brief or script (any language) and wants a finished ad film; runs the 14-step pipeline through the studio agents and workflows/studio CLI, reusing existing models, products and characters.
---

# Produce a commercial from a scenario

The studio is already installed. **Do not reinstall anything.** Check `models/registry.json` and `python -m workflows.studio.cli status <slug>` first.

`PY=/home/user/studio-venv/bin/python` (reference machine; see `models/README.md` on others). Run all commands from the repo root.

## Pipeline (agent → artefact)
| # | Step | Agent | Artefact |
|---|------|-------|----------|
| 1 | Analyse scenario | creative-director | `projects/<slug>/concept.md`, `project.json` |
| 2 | Scenes & timings | screenwriter | `script.md`, `shots.json` (ids, durations, transitions) |
| 3 | Character / product refs | casting-director, product-specialist | `characters/*.json`, `products/*.json` |
| 4 | Storyboard | storyboard-artist | `storyboards/<slug>.md` |
| 5 | Camera & light | cinematographer | `camera`, `lighting`, `speed` in shots.json |
| 6 | Prompts | ai-video-engineer (skill: cinematic-prompting) | `prompt`, `negative`, `seed` |
| 7 | Generate | ai-video-engineer | `$PY -m workflows.studio.cli encode <slug>` then `generate <slug>` (long: run in background) |
| 8 | QC loop | quality-inspector (skill: quality-control) | `qc`, `review`, regenerate failed shots, max 3 attempts |
| 9 | Sound | sound-designer | `sound_cues`, `project.json.sound` |
| 10–11 | Edit, grade, SR, VFX | film-editor, vfx-specialist | `$PY -m workflows.studio.cli post <slug> --sr --derive uhd,h265` |
| 12 | Final QC | quality-inspector | watch master: extract frames with ffmpeg, review |
| 13 | Report | quality-inspector | `cli report <slug>` → `quality_reports/<slug>.md` |
| 14 | Deliver | film-editor | `renders/<slug>/*.mp4` + sidecar JSON |

Agents can be run as subagents (`.claude/agents/*.md`) or, for speed, their checklists can be applied inline by the main session. All hand-off happens through `project.json` / `shots.json` — never through chat memory.

## Creating the project
```
$PY -m workflows.studio.cli new --title "Brand Product 15s" --brief "<scenario>" --format fhd --fps 24 --duration 15
```
Then edit `projects/<slug>/shots.json` (see `projects/orvea-parfum-15s/shots.json` as the reference example).

## Budget on the reference machine (4-core CPU, no GPU)
Wan2.1-1.3B at 832×480, 33–49 frames, 30 steps ≈ see `models/registry.json → benchmarks`. Plan generation time before starting and tell the user. For better quality/speed, offer GPU options from `docs/ai-studio/RESEARCH.md` (cost table) — never use paid services without approval.

## Honesty rules
- Report native vs upscaled resolution.
- Report every `failed_final` shot.
- If the quality target is not met, say so in the final report.
