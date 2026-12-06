"""End-to-end test with synthetic footage in an isolated FILMSTUDIO_HOME (never touches real projects).
Synthetic clips only exercise the code path (user library -> QC -> conform -> mix -> 3 renders);
they are test patterns, not production footage."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _ffmpeg(*args):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], check=True)


@pytest.fixture(scope="module")
def home(tmp_path_factory):
    h = tmp_path_factory.mktemp("studio")
    for d in ("workflows",):
        shutil.copytree(ROOT / d, h / d)
    shutil.copy(ROOT / "TOOL_REGISTRY.json", h / "TOOL_REGISTRY.json")
    if (ROOT / "models").exists():
        shutil.copytree(ROOT / "models", h / "models")
    lib = h / "library" / "footage"
    lib.mkdir(parents=True)
    names = ["factory_production_line", "istanbul_bosphorus_dawn", "forklift_loading_pallet", "van_driving_sunrise",
             "truck_highway_aerial", "highway_night_rain_truck", "truck_unloading_loading_dock", "factory_running",
             "highway_sunset_aerial", "logistics_office_documents"]
    for i, n in enumerate(names):
        _ffmpeg("-f", "lavfi", "-i", f"testsrc2=size=1920x1080:rate=25:duration={4 + i % 4}", "-vf",
                f"hue=h={i * 36}", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(lib / f"{n}.mp4"))
        (lib / f"{n}.json").write_text(json.dumps({"license": "test pattern (generated)", "tags": n.split("_")}))
    (h / "settings.json").write_text(json.dumps({"allow_wikimedia": False, "qc_threshold": 50}))
    return h


def test_end_to_end(home):
    env = {**os.environ, "FILMSTUDIO_HOME": str(home)}
    r = subprocess.run([sys.executable, "-m", "filmstudio", "create", "--preset", "eng", "--duration", "30"],
                       cwd=ROOT, env=env, capture_output=True, text=True, timeout=1200)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
    proj = next((home / "projects").iterdir())
    out = proj / "output"
    for f in ["final_linkedin_16x9.mp4", "final_linkedin_4x5.mp4", "final_vertical_9x16.mp4", "thumbnail.jpg",
              "storyboard.pdf", "script.txt", "voiceover.wav", "subtitles.srt", "linkedin_post.txt", "hashtags.txt",
              "production_report.json", "asset_licenses.json", "quality_report.json", "cost_report.json"]:
        assert (out / f).exists(), f
    q = json.loads((out / "quality_report.json").read_text())
    assert all(v["pass"] for v in q["files"].values()), q["files"]
    rep = json.loads((out / "production_report.json").read_text())
    assert rep["source_mix"].get("user_footage", 0) >= 4
    assert json.loads((out / "cost_report.json").read_text())["total_eur"] == 0


def test_caption_chunks():
    from filmstudio.post.subtitles import _chunks
    assert _chunks("Somewhere in Europe, a production line is waiting.") == \
        ["Somewhere in Europe,", "a production line is waiting."]
    assert all(len(c) <= 50 for c in _chunks("Express road transport, planned around your deadline."))


def test_wikimedia_license_filter():
    from filmstudio.providers.stock import WikimediaProvider
    ok = WikimediaProvider.OK
    assert ok.match("CC0") and ok.match("Public domain") and ok.match("CC BY 4.0")
    assert not ok.match("CC BY-SA 4.0") and not ok.match("CC BY-NC 2.0")


def test_commercial_voice_policy():
    from filmstudio.audio.tts import pick_voice
    assert pick_voice("tr", "male", commercial=True) is None          # only NC Turkish voice exists
    assert pick_voice("en", "male", commercial=True)[3] is True
