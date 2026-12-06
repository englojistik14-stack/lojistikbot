# BENCHMARK_REPORT

Generated: 2026-12-06T10:29:46  
Machine: Linux · GPU: none · RAM 15.7 GB · tier `none`

Same 7 test prompts for every provider. QC scores are automatic and heuristic (see quality rubric); items listed as *unverified* need a human look. Rows marked NOT RUN / FAILED are **not** results.

| Provider | Test | Result | Time (s) | QC /100 | Native res | Cost € | Unverified |
|---|---|---|---|---|---|---|---|
| user_library | - | NOT RUN - library/footage boş |  |  |  |  |  |
| comfyui_video | - | NOT RUN - ComfyUI çalışmıyor (127.0.0.1:8188) |  |  |  |  |  |
| pexels | - | NOT RUN - Pexels API anahtarı yok (ücretsiz: pexels.com/api) |  |  |  |  |  |
| pixabay | - | NOT RUN - Pixabay API anahtarı yok (ücretsiz: pixabay.com/api/docs) |  |  |  |  |  |
| wikimedia | truck_motorway | FAILED - ProxyError: HTTPSConnectionPool(host='commons.wikimedia.org', port=443): Max retries exceeded with url: /w/api.php?action=query&form | 0.3 |  |  |  |  |
| wikimedia | warehouse_rain | FAILED - ProxyError: HTTPSConnectionPool(host='commons.wikimedia.org', port=443): Max retries exceeded with url: /w/api.php?action=query&form | 0.0 |  |  |  |  |
| wikimedia | forklift_pallet | FAILED - ProxyError: HTTPSConnectionPool(host='commons.wikimedia.org', port=443): Max retries exceeded with url: /w/api.php?action=query&form | 0.0 |  |  |  |  |
| wikimedia | van_sunrise | FAILED - ProxyError: HTTPSConnectionPool(host='commons.wikimedia.org', port=443): Max retries exceeded with url: /w/api.php?action=query&form | 0.3 |  |  |  |  |
| wikimedia | factory_shipping | FAILED - ProxyError: HTTPSConnectionPool(host='commons.wikimedia.org', port=443): Max retries exceeded with url: /w/api.php?action=query&form | 0.3 |  |  |  |  |
| wikimedia | human_motion | FAILED - ProxyError: HTTPSConnectionPool(host='commons.wikimedia.org', port=443): Max retries exceeded with url: /w/api.php?action=query&form | 0.3 |  |  |  |  |
| wikimedia | product_closeup | FAILED - ProxyError: HTTPSConnectionPool(host='commons.wikimedia.org', port=443): Max retries exceeded with url: /w/api.php?action=query&form | 0.3 |  |  |  |  |
| comfyui_image | - | NOT RUN - ComfyUI çalışmıyor |  |  |  |  |  |

**Successful measured generations: 0**

No provider produced footage on this machine, so there is no quality comparison yet. Add a free Pexels/Pixabay key, start ComfyUI with Wan2.2-TI2V-5B, or allow Wikimedia access, then run `filmstudio benchmark` again.
