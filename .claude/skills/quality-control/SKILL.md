---
name: quality-control
description: Bounded automatic + visual quality-control loop for generated shots and final masters. Use after every generation batch and before delivery.
---

# Quality control loop

1. `$PY -m workflows.studio.cli qc <slug>` — computes sharpness, flicker/jitter, optical-flow warp error, frozen-frame ratio, clipping, colour drift; writes `projects/<slug>/qc/<take>_sheet.jpg`.
2. **Look at every contact sheet** with the Read tool. Score 0–10:
   - `realism` (photographic, not CGI/cartoon), `anatomy` (10 if no people), `motion` (physically plausible, no morphing), `product_fidelity` (vs products/<id>.json), `lighting`, `cinematic` (composition, DOF, grade).
3. `$PY -m workflows.studio.cli review <slug> <shot> --scores '{"realism":7,...}' --notes "..." [--new-prompt "..."]`
4. Regenerate only `qc_fail` shots: `cli encode <slug> && cli generate <slug>`. Attempts are capped (`QC_LIMITS.max_attempts_per_shot` = 3); after that a shot is `failed_final` and MUST appear in the report.
5. Final master: extract 1 frame/s (`ffmpeg -i master.mp4 -vf fps=1,scale=960:-1 qc/final_%02d.jpg`), review, listen to the mix (check peaks with `ffmpeg -af ebur128`).
6. `$PY -m workflows.studio.cli report <slug>`.

Pass = auto metrics pass AND no score < 5 AND mean ≥ 6.5. Metric thresholds live in `workflows/studio/config.py → QC_LIMITS`.
