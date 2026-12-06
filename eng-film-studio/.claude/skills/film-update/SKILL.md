---
name: film-update
description: TOOL DISCOVERY - re-verify TOOL_REGISTRY.json (licences, reachability, maintenance) and look for new free video/image tools without integrating them.
---
# /film-update
1. Run `filmstudio discover` (keeps a dated registry backup in cache/).
2. Review `changes_to_review` and `cache/discovery_candidates.json`.
3. For a promising candidate: read its licence and README, check commercial use, hardware needs and whether its install
   scripts are trustworthy. Do NOT run unreviewed install scripts. Test it in an isolated ComfyUI workflow and with
   `filmstudio benchmark` before proposing integration. Never enable a tool automatically; propose it to the user.
4. Update TOOL_REGISTRY.json entries you verified (license_verified_by + date). Commit a backup of the working version first.
