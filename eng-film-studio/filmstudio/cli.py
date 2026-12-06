"""filmstudio CLI.

  filmstudio create --niche logistics --brand "ENG Logistics" --duration 45 --language en \
                    --platform linkedin --style cinematic --budget 0
  filmstudio resume <project_id>
  filmstudio render <project_id>          # re-run edit + QC + social + reports
  filmstudio review <project_id>
  filmstudio research --niche logistics
  filmstudio benchmark
  filmstudio discover                     # tool discovery / registry update (no auto-integration)
  filmstudio hardware
  filmstudio setup                        # download free commercial-safe voices
  filmstudio config pexels_api_key=XXXX   # save a setting
  filmstudio ui                           # web interface (also: desktop icon)
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from . import hardware, pipeline
from .config import PROJECTS_DIR, ensure_dirs, load_settings
from .project import Brief, Project, create_project, list_projects

ENG_PRESET = {
    "brand": "ENG Logistics",
    "niche": "International express road transport",
    "topic": "Express road transport between Türkiye and Europe",
    "audience": "Manufacturers, importers, exporters and logistics managers in Europe",
    "tagline": "When time matters, every kilometre counts.",
    "closing_lines": ["ENG LOGISTICS", "Express Transport Between Türkiye and Europe"],
    "website": "www.englogistics.com.tr",
}


def _brief_from_args(a) -> Brief:
    d = {}
    if a.preset == "eng":
        d.update(ENG_PRESET)
    for k in ("niche", "topic", "brand", "audience", "language", "duration", "style", "platform", "website",
              "tagline", "voice", "fps"):
        v = getattr(a, k, None)
        if v not in (None, ""):
            d[k] = v
    d["budget_eur"] = a.budget
    if a.closing:
        d["closing_lines"] = a.closing
    if not d.get("closing_lines"):
        d["closing_lines"] = [d.get("brand", "BRAND").upper()]
    return Brief.from_dict(d)


def _attach_inputs(p: Project, logo: str | None, voiceover: str | None, refs: list[str] | None) -> None:
    b = p.read_json("brief")
    if logo:
        dst = p.dir / "inputs" / ("logo" + Path(logo).suffix.lower())
        shutil.copy(logo, dst)
        b["logo_path"] = str(dst)
    if voiceover:
        shutil.copy(voiceover, p.dir / "inputs" / "voiceover.wav")
    for r in refs or []:
        dst = p.dir / "inputs" / Path(r).name
        shutil.copy(r, dst)
        b.setdefault("reference_images", []).append(str(dst))
    p.write_json("brief", b)
    p.state["brief"] = b
    p.save()


def main(argv=None) -> int:
    if sys.stdout is not None and sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except AttributeError:
            pass
    ensure_dirs()
    ap = argparse.ArgumentParser(prog="filmstudio", description="ENG AI Film Studio")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("create", help="yeni reklam filmi üret")
    c.add_argument("--preset", choices=["eng"], help="ENG Logistics test projesi ön ayarı")
    c.add_argument("--niche", default="logistics")
    c.add_argument("--topic", default="")
    c.add_argument("--brand", default=None)
    c.add_argument("--audience", default="")
    c.add_argument("--language", default="en", choices=["en", "tr", "de", "fr", "ru"])
    c.add_argument("--duration", type=int, default=45)
    c.add_argument("--style", default="cinematic")
    c.add_argument("--platform", default="linkedin")
    c.add_argument("--website", default="")
    c.add_argument("--tagline", default="")
    c.add_argument("--closing", nargs="*", help="kapanış satırları")
    c.add_argument("--voice", default="male", choices=["male", "female"])
    c.add_argument("--fps", type=int, default=25, choices=[25, 30])
    c.add_argument("--budget", type=float, default=0.0)
    c.add_argument("--logo")
    c.add_argument("--voiceover", help="kendi seslendirme dosyanız (wav)")
    c.add_argument("--ref", nargs="*", help="referans görseller")
    r = sub.add_parser("resume")
    r.add_argument("project_id")
    r.add_argument("--from", dest="redo_from", default=None, help="bu aşamadan itibaren yeniden çalıştır")
    rr = sub.add_parser("render")
    rr.add_argument("project_id")
    rv = sub.add_parser("review")
    rv.add_argument("project_id")
    rs = sub.add_parser("research")
    rs.add_argument("--niche", default="logistics")
    rs.add_argument("--topic", default="")
    sub.add_parser("benchmark")
    sub.add_parser("discover")
    sub.add_parser("hardware")
    sub.add_parser("list")
    st = sub.add_parser("setup")
    st.add_argument("--languages", nargs="*", default=["en", "de", "fr", "ru"])
    cf = sub.add_parser("config")
    cf.add_argument("pairs", nargs="*")
    u = sub.add_parser("ui")
    u.add_argument("--no-browser", action="store_true")
    a = ap.parse_args(argv)

    if a.cmd == "create":
        if a.budget > 0:
            print("UYARI: bütçe > 0 verildi, ancak bu sürümde hiçbir ücretli sağlayıcı etkin değil.")
        p = create_project(_brief_from_args(a))
        _attach_inputs(p, a.logo, a.voiceover, a.ref)
        print(f"Proje: {p.id}\nKlasör: {p.dir}")
        res = pipeline.run(p)
        print(json.dumps({"project": p.id, "result": res, "quality": p.state.get("quality_status"),
                          "output": str(p.out)}, indent=2, ensure_ascii=False))
        return 0 if res == "done" else 1
    if a.cmd in ("resume", "render"):
        p = Project(a.project_id)
        res = pipeline.run(p, redo_from="edit" if a.cmd == "render" else a.redo_from)
        print(res, p.out)
        return 0 if res == "done" else 1
    if a.cmd == "review":
        p = Project(a.project_id)
        q = p.out / "quality_report.json"
        print(q.read_text(encoding="utf-8") if q.exists() else "QC raporu henüz yok")
        return 0
    if a.cmd == "research":
        p = create_project(Brief.from_dict({"niche": a.niche, "topic": a.topic}))
        from .agents.planning import ResearchAgent
        print(json.dumps(ResearchAgent(p).execute(), indent=2, ensure_ascii=False))
        return 0
    if a.cmd == "benchmark":
        from .benchmark import run_benchmark
        print(run_benchmark())
        return 0
    if a.cmd == "discover":
        from .agents.discovery import discover
        print(json.dumps(discover(), indent=2, ensure_ascii=False))
        return 0
    if a.cmd == "hardware":
        print(json.dumps(hardware.analyze(), indent=2))
        return 0
    if a.cmd == "list":
        for it in list_projects():
            print(f"{it['id']}  {it['status']:8}  {it['brand']}")
        return 0
    if a.cmd == "setup":
        from .audio import tts
        for lang in a.languages:
            for g in ("male", "female"):
                v = tts.pick_voice(lang, g, True)
                if v:
                    print(f"indiriliyor: {v[0]} ({v[2]})")
                    tts.ensure_voice(v)
        return 0
    if a.cmd == "config":
        s = load_settings()
        for pair in a.pairs:
            k, _, v = pair.partition("=")
            if not hasattr(s, k):
                print(f"bilinmeyen ayar: {k}")
                return 1
            cur = getattr(s, k)
            setattr(s, k, type(cur)(v) if not isinstance(cur, bool) else v.lower() in ("1", "true", "yes", "on"))
        s.save()
        print(json.dumps(s.public(), indent=2))
        return 0
    if a.cmd == "ui":
        from .web.app import serve
        serve(open_browser=not a.no_browser)
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
