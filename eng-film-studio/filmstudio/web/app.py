"""Local web UI (FastAPI). Binds to 127.0.0.1 only - nothing is exposed to the network."""
from __future__ import annotations

import json
import shutil
import threading
import webbrowser
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .. import hardware, pipeline
from ..config import PROJECTS_DIR, REGISTRY_FILE, ensure_dirs, load_settings
from ..project import Brief, Project, create_project, list_projects

STATIC = Path(__file__).parent / "static"
app = FastAPI(title="ENG AI Film Studio")
app.mount("/static", StaticFiles(directory=STATIC), name="static")
_running: dict[str, threading.Thread] = {}


def _start(p: Project, redo_from: str | None = None) -> None:
    if p.id in _running and _running[p.id].is_alive():
        raise HTTPException(409, "Proje zaten çalışıyor")
    t = threading.Thread(target=pipeline.run, args=(p, redo_from), daemon=True)
    _running[p.id] = t
    t.start()


def _safe_project(pid: str) -> Project:
    if not pid or "/" in pid or "\\" in pid or ".." in pid or not (PROJECTS_DIR / pid / "state.json").exists():
        raise HTTPException(404, "Proje bulunamadı")
    return Project(pid)


@app.get("/", response_class=HTMLResponse)
def index():
    return (STATIC / "index.html").read_text(encoding="utf-8")


@app.get("/api/status")
def status():
    s = load_settings()
    from ..providers.router import Router
    return {"settings": s.public(), "providers": Router(s).report()}


@app.get("/api/hardware")
def hw():
    return hardware.analyze()


@app.get("/api/registry")
def registry():
    return json.loads(REGISTRY_FILE.read_text(encoding="utf-8")) if REGISTRY_FILE.exists() else {}


@app.post("/api/settings")
async def save_settings(payload: dict):
    s = load_settings()
    for k, v in payload.items():
        if hasattr(s, k) and not (isinstance(v, str) and v.startswith("••••")):
            cur = getattr(s, k)
            try:
                setattr(s, k, type(cur)(v) if not isinstance(cur, bool) else bool(v))
            except (TypeError, ValueError):
                raise HTTPException(400, f"geçersiz değer: {k}")
    s.save()
    return s.public()


@app.get("/api/projects")
def projects():
    return list_projects()


@app.post("/api/projects")
async def new_project(
    niche: str = Form("logistics"), topic: str = Form(""), brand: str = Form(...), audience: str = Form(""),
    language: str = Form("en"), duration: int = Form(45), style: str = Form("cinematic"),
    platform: str = Form("linkedin"), website: str = Form(""), tagline: str = Form(""),
    closing: str = Form(""), voice: str = Form("male"), budget: float = Form(0.0), fps: int = Form(25),
    logo: UploadFile | None = File(None), voiceover: UploadFile | None = File(None),
    refs: list[UploadFile] | None = File(None),
):
    if budget > 0:
        raise HTTPException(400, "Bu sürüm yalnızca ZERO COST modunda çalışır (bütçe 0 EUR).")
    lines = [ln.strip() for ln in closing.splitlines() if ln.strip()] or [brand.upper()]
    b = Brief.from_dict({"niche": niche, "topic": topic, "brand": brand, "audience": audience, "language": language,
                         "duration": duration, "style": style, "platform": platform, "website": website,
                         "tagline": tagline, "closing_lines": lines, "voice": voice, "budget_eur": 0.0, "fps": fps})
    p = create_project(b)
    bd = p.read_json("brief")
    inp = p.dir / "inputs"
    if logo and logo.filename:
        ext = Path(logo.filename).suffix.lower()
        if ext not in (".png", ".jpg", ".jpeg", ".webp"):
            raise HTTPException(400, "Logo PNG/JPG/WEBP olmalı (şeffaf PNG önerilir)")
        dst = inp / f"logo{ext}"
        with open(dst, "wb") as fh:
            shutil.copyfileobj(logo.file, fh)
        bd["logo_path"] = str(dst)
    if voiceover and voiceover.filename:
        with open(inp / "voiceover.wav", "wb") as fh:
            shutil.copyfileobj(voiceover.file, fh)
    for r in refs or []:
        if r.filename:
            dst = inp / Path(r.filename).name
            with open(dst, "wb") as fh:
                shutil.copyfileobj(r.file, fh)
            bd.setdefault("reference_images", []).append(str(dst))
    p.write_json("brief", bd)
    p.state["brief"] = bd
    p.save()
    _start(p)
    return {"id": p.id}


@app.get("/api/projects/{pid}")
def project(pid: str):
    p = _safe_project(pid)
    st = dict(p.state)
    st["running"] = pid in _running and _running[pid].is_alive()
    st["outputs"] = sorted(f.name for f in p.out.iterdir()) if p.out.exists() else []
    return JSONResponse(st)


@app.post("/api/projects/{pid}/resume")
def resume(pid: str, redo_from: str | None = None):
    _start(_safe_project(pid), redo_from)
    return {"ok": True}


@app.get("/api/projects/{pid}/files/{name}")
def project_file(pid: str, name: str):
    p = _safe_project(pid)
    f = (p.out / name).resolve()
    if f.parent != p.out.resolve() or not f.exists():
        raise HTTPException(404)
    return FileResponse(f)


def serve(open_browser: bool = True) -> None:
    import socket
    import sys

    import uvicorn
    ensure_dirs()
    port = load_settings().port
    if sys.stdout is None or sys.stderr is None:  # started by the desktop icon (pythonw, no console)
        from ..config import CACHE_DIR
        logf = open(CACHE_DIR / "studio.log", "a", encoding="utf-8", buffering=1)  # noqa: SIM115
        sys.stdout = sys.stderr = logf
    with socket.socket() as sock:
        if sock.connect_ex(("127.0.0.1", port)) == 0:  # already running -> just open the browser
            if open_browser:
                webbrowser.open(f"http://127.0.0.1:{port}")
            return
    if open_browser:
        threading.Timer(1.5, lambda: webbrowser.open(f"http://127.0.0.1:{port}")).start()
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
