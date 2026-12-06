---
name: film-create
description: Produce a 30-60 s advertising film with ENG AI Film Studio from a short brief (sector, brand, language, duration). Use when the user asks to make/produce a commercial, ad film, reklam filmi or video ad.
---
# /film-create

1. Collect (or infer from the request) niche, topic, brand, language (en/tr/de/fr/ru), duration (30-60, default 45), platform (default linkedin), website, tagline, closing lines. Budget is always 0.
2. Never invent statistics, fleet sizes, guarantees or customer counts in any field.
3. Run from the studio folder (Windows: `.venv\Scripts\filmstudio.exe`, macOS/Linux: `.venv/bin/filmstudio`):
   ```
   filmstudio create --niche "<niche>" --topic "<topic>" --brand "<brand>" --duration 45 --language en \
     --platform linkedin --style cinematic --budget 0 --website "<url>" --tagline "<tagline>" \
     --closing "<LINE 1>" "<LINE 2>" [--logo path/to/logo.png] [--voiceover my_vo.wav]
   ```
   For the ENG Logistics reference film: `filmstudio create --preset eng`.
4. Read `projects/<id>/output/production_report.json` and `quality_report.json` and report honestly:
   status READY / NEEDS_REVIEW / DRAFT, source mix, scenes below QC threshold, `claims_to_verify`, warnings.
5. If status is DRAFT, say plainly that placeholder cards were used and what is missing (stock API key, ComfyUI, own footage).
6. Never publish anywhere. Never call paid services.
