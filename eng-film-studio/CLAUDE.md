# ENG AI Film Studio - working principles

Local, zero-cost, multi-agent pipeline that turns a short brief into a 30-60 s advertising film package.
Code: `filmstudio/` (Python 3.10+, FFmpeg). Entry points: `filmstudio` CLI, web UI (`filmstudio ui`, desktop icon).

## Non-negotiable rules
1. **ZERO COST MODE.** Never call a paid API or start a paid action without the user's explicit approval. `budget_eur` is 0.
2. **Honesty.** Never present an unproduced video as produced. Placeholder scenes are labelled DRAFT on screen and in
   `production_report.json`. Upscaled footage is never called native 1080p. Unverified QC items stay "unverified".
3. **No fabricated claims.** No invented statistics, fleet sizes, guarantees, customer counts, awards.
   Service-process sentences go to `claims_to_verify` for the user to approve.
4. **Licences.** Every asset is logged in `asset_licenses.json`. Commercial mode blocks non-commercial voices/assets.
   CC BY-SA is rejected for stock (share-alike would cover the whole ad). HunyuanVideo/FramePack are excluded (EU/UK territory
   exclusion). FLUX.1-dev is excluded (non-commercial). Remotion is not used (company licence above 3 employees).
5. **Brand.** The logo is composited from the user's file, never AI-drawn. Third-party stock vehicles/facilities are never
   presented as the brand's own fleet or facility.
6. **Respect services.** Official APIs only; respect rate limits (`provider_usage.json`). No scraping, no hidden APIs,
   no CAPTCHA/watermark/limit bypassing. Browser adapters stay disabled until the user verifies the site's ToS.
7. **No auto-publishing.** Social posts are drafts.
8. **Don't break other work.** Everything lives in this folder; existing projects on the machine are only read.
9. **Bounded retries.** `max_retries_per_scene` per provider, then next provider, then best candidate + warning. No infinite loops.

## Pipeline (resumable, JSON hand-off in `projects/<id>/work/`)
hardware -> research -> creative -> script -> storyboard -> identity -> prompts -> footage (router + QC retries) ->
scene_qc -> audio (Piper VO, original score, SFX, ducking, -14 LUFS) -> edit (16:9, 4:5, 9:16, captions, end card) ->
final_qc -> social -> reports.

Provider order per scene: user library -> stock APIs (Pexels, Pixabay, Wikimedia) -> local ComfyUI video (Wan2.2) ->
ComfyUI still + camera move (labelled) -> DRAFT card. For non-vehicle scenes AI video is tried before stock.

## Commands
`/film-create`, `/film-research`, `/film-benchmark`, `/film-update`, `/film-render`, `/film-review`, `/film-resume`
(see `.claude/skills/`). Tests: `python -m pytest -q tests` (end-to-end test uses an isolated FILMSTUDIO_HOME).

## Adding a tool
Discover -> record in TOOL_REGISTRY.json with sources -> test in isolation (`filmstudio benchmark`) -> user approval ->
integrate. Back up the working registry/version before changes (`cache/*.bak.json`, git tag).
