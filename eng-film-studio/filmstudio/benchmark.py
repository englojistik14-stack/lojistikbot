"""PROVIDER BENCHMARK - same 7 prompts for every available provider. Writes BENCHMARK_REPORT.md.
Only results that were actually produced and measured are reported as successful."""
from __future__ import annotations

import platform
import time
from datetime import datetime
from pathlib import Path

from . import hardware
from .agents import qc
from .agents.planning import PromptDesignerAgent
from .config import CACHE_DIR, ROOT, load_settings
from .providers.router import Router

TESTS = [
    ("truck_motorway", "realistic European cab-over tractor unit with curtain-side trailer driving on a motorway",
     ["truck highway europe", "semi truck highway"]),
    ("warehouse_rain", "logistics warehouse exterior in heavy rain, trucks at the docks", ["warehouse rain", "logistics warehouse"]),
    ("forklift_pallet", "forklift loading a pallet into a truck", ["forklift pallet", "forklift loading truck"]),
    ("van_sunrise", "white express delivery van driving at sunrise", ["van sunrise road", "delivery van highway"]),
    ("factory_shipping", "modern factory and shipping area with loading docks", ["factory loading dock", "factory shipping"]),
    ("human_motion", "logistics worker walking and checking a tablet, realistic human motion", ["warehouse worker tablet", "worker walking warehouse"]),
    ("product_closeup", "cinematic product close-up of an industrial part on a turntable", ["industrial part close up", "product close up metal"]),
]


def run_benchmark() -> str:
    s = load_settings()
    router = Router(s)
    hw = hardware.analyze()
    out_dir = CACHE_DIR / "benchmark"
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for key, (ok, why) in router.status.items():
        if key == "placeholder":
            continue
        if not ok:
            rows.append({"provider": key, "test": "-", "result": f"NOT RUN - {why}"})
            continue
        for tid, desc, queries in TESTS:
            sc = {"n": 90 + TESTS.index((tid, desc, queries)), "id": tid, "duration": 5.0, "stock_queries": queries,
                  "image_prompt": desc + ", photorealistic commercial", "video_prompt": desc + ", photorealistic",
                  "negative_prompt": PromptDesignerAgent.NEG}
            t0 = time.time()
            try:
                asset = router.providers[key].fetch(sc, out_dir, 0, set()).to_dict()
                score = qc.score_scene(asset, sc, out_dir / "frames")
                rows.append({"provider": key, "test": tid, "result": "OK", "seconds": round(time.time() - t0, 1),
                             "qc": score["total"], "native": f"{asset['native_width']}x{asset['native_height']}",
                             "cost_eur": asset.get("cost_eur", 0), "unverified": ", ".join(score.get("unverified", []))})
            except Exception as e:  # noqa: BLE001
                rows.append({"provider": key, "test": tid, "result": f"FAILED - {type(e).__name__}: {str(e)[:120]}",
                             "seconds": round(time.time() - t0, 1)})
    lines = [
        "# BENCHMARK_REPORT", "",
        f"Generated: {datetime.now().isoformat(timespec='seconds')}  ",
        f"Machine: {platform.system()} · GPU: {', '.join(g['name'] for g in hw['gpus']) or 'none'} · "
        f"RAM {hw['ram_gb']} GB · tier `{hw['generation_tier']}`", "",
        "Same 7 test prompts for every provider. QC scores are automatic and heuristic (see quality rubric); "
        "items listed as *unverified* need a human look. Rows marked NOT RUN / FAILED are **not** results.", "",
        "| Provider | Test | Result | Time (s) | QC /100 | Native res | Cost € | Unverified |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(f"| {r['provider']} | {r['test']} | {r['result']} | {r.get('seconds', '')} | {r.get('qc', '')} | "
                     f"{r.get('native', '')} | {r.get('cost_eur', '')} | {r.get('unverified', '')} |")
    ok_rows = [r for r in rows if r["result"] == "OK"]
    lines += ["", f"**Successful measured generations: {len(ok_rows)}**", ""]
    if not ok_rows:
        lines += ["No provider produced footage on this machine, so there is no quality comparison yet. "
                  "Add a free Pexels/Pixabay key, start ComfyUI with Wan2.2-TI2V-5B, or allow Wikimedia access, "
                  "then run `filmstudio benchmark` again."]
    report = "\n".join(lines) + "\n"
    (ROOT / "BENCHMARK_REPORT.md").write_text(report, encoding="utf-8")
    return report
