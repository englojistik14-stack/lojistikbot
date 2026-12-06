---
name: film-review
description: Review a finished ENG AI Film Studio project - scene QC scores, unverified checks, licences, claims needing approval - and recommend re-generation of weak scenes.
---
# /film-review
1. `filmstudio review <project_id>`; also read production_report.json and asset_licenses.json.
2. Look at sampled frames in `projects/<id>/frames/` (Read tool shows images). Check: wheels/axles, truck/trailer
   geometry, lane markings, forklift forks, anatomy, garbled text, third-party logos, unrealistic loads.
3. Flag stock shots that show other companies' vehicles/facilities - they must not be presented as the brand's own.
4. List scenes to regenerate and run `filmstudio resume <id> --from footage` only if the user agrees.
