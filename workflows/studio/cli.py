"""Studio command line. Run from the repository root:

    studio-venv/bin/python -m workflows.studio.cli <command> ...

Commands (in pipeline order):
    new       create projects/<slug>/ from a brief
    status    show shot table
    encode    stage 1: cache text embeddings for every shot that needs a take
    generate  stage 2: render takes for shots not yet passed (resumable)
    qc        automatic metrics + contact sheets for latest takes
    review    record the Quality Inspector's visual verdict for a shot
    post      conform, super-resolve, grade, assemble, sound, end card, deliver
    report    write quality_reports/<slug>.md
    bench     measure seconds/step on this machine
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from . import config
from .project import Project, new_project, native_frames


def _proj(slug: str) -> Project:
    p = Project(slug)
    if not p.exists():
        sys.exit(f"no project '{slug}' in {config.PROJECTS}")
    return p


def _native_size(meta: dict, args=None) -> tuple[int, int]:
    b = config.BACKENDS[meta["backend"]]
    w, h = b["native_portrait"] if meta["format"] == "vertical" else b["native_landscape"]
    if args is not None and getattr(args, "width", None):
        w, h = args.width, args.height
    return w, h


def cmd_new(a):
    p = new_project(a.title, a.brief, a.format, a.fps, a.duration, a.backend, a.codec)
    print(f"created {p.dir}")


def cmd_status(a):
    p = _proj(a.slug)
    print(f"{'shot':6} {'dur':>5} {'status':12} {'try':>3}  take")
    for s in p.load_shots():
        print(f"{s.id:6} {s.duration_s:5.2f} {s.status:12} {s.attempts:3}  {Path(s.selected_take or (s.takes[-1] if s.takes else '-')).name}")


def _needs_take(s) -> bool:
    return s.status in ("planned", "prompted", "encoded", "qc_fail") and \
        s.attempts < config.QC_LIMITS["max_attempts_per_shot"]


def cmd_encode(a):
    from .backends import wan_diffusers as wan
    p = _proj(a.slug)
    meta = p.load_meta()
    shots = [s for s in p.load_shots() if _needs_take(s) and (not a.shots or s.id in a.shots.split(","))]
    t0 = time.time()
    wan.encode_prompts(meta["backend"], [(s.id, s.prompt, s.negative) for s in shots], p.embeds_dir)
    print(f"encoded {len(shots)} prompts in {time.time() - t0:.0f}s")


def cmd_generate(a):
    from .backends import wan_diffusers as wan
    p = _proj(a.slug)
    meta = p.load_meta()
    b = config.BACKENDS[meta["backend"]]
    w, h = _native_size(meta, a)
    shots = [s for s in p.load_shots() if _needs_take(s) and (not a.shots or s.id in a.shots.split(","))]
    if not shots:
        print("nothing to generate"); return
    r = wan.WanRenderer(meta["backend"])
    log = p.dir / "generation_log.jsonl"
    for s in shots:
        frames = s.num_frames or native_frames(s.duration_s, s.speed, b["native_fps"])
        seed = s.seed + 1000 * s.attempts
        out = p.clips_dir / f"{s.id}_t{s.attempts + 1}.mp4"
        print(f"[{s.id}] take {s.attempts + 1}: {w}x{h} {frames}f steps={s.steps or b['steps']} seed={seed}", flush=True)
        info = r.generate(p.embeds_dir / f"{s.id}.pt", out, w, h, frames,
                          a.steps or s.steps or b["steps"], s.guidance or b["guidance"], seed)
        s.attempts += 1
        s.takes.append(str(out.relative_to(config.ROOT)))
        s.status = "generated"
        p.update_shot(s)
        with log.open("a") as f:
            f.write(json.dumps({"shot": s.id, **info}) + "\n")
        print(f"[{s.id}] done in {info['seconds']}s", flush=True)


def cmd_qc(a):
    from . import qc
    p = _proj(a.slug)
    for s in p.load_shots():
        if s.status != "generated" or not s.takes:
            continue
        rep = qc.inspect(config.ROOT / s.takes[-1], p.qc_dir, s.id)
        s.qc = {"auto_pass": rep["auto_pass"], "auto_issues": rep["auto_issues"],
                "metrics": rep["metrics"], "contact_sheet": rep["contact_sheet"]}
        p.update_shot(s)
        print(f"[{s.id}] auto_pass={rep['auto_pass']} {rep['auto_issues']}  sheet={rep['contact_sheet']}")


def cmd_review(a):
    from . import qc
    p = _proj(a.slug)
    shots = {s.id: s for s in p.load_shots()}
    s = shots[a.shot]
    take = config.ROOT / s.takes[-1]
    rep = qc.merge_visual_review(p.qc_dir / f"{take.stem}_qc.json", json.loads(a.scores), a.notes)
    s.qc.update({"visual": rep["visual_review"], "final_pass": rep["final_pass"]})
    if rep["final_pass"] or a.accept:
        s.status, s.selected_take = "qc_pass", s.takes[-1]
    elif s.attempts >= config.QC_LIMITS["max_attempts_per_shot"]:
        s.status = "failed_final"
        s.selected_take = s.takes[-1]   # best effort, flagged in report
    else:
        s.status = "qc_fail"
    if a.new_prompt:
        s.prompt = a.new_prompt
    p.update_shot(s)
    print(f"[{s.id}] -> {s.status} overall={rep['visual_review']['overall']}")


def cmd_post(a):
    from . import post, sound
    p = _proj(a.slug)
    meta = p.load_meta()
    b = config.BACKENDS[meta["backend"]]
    fmt = config.FORMATS[meta["format"]]
    W, H, fps = fmt["width"], fmt["height"], meta["fps"]
    shots = p.load_shots()
    missing = [s.id for s in shots if not (s.selected_take or s.takes)]
    if missing:
        sys.exit(f"shots without takes: {missing}")
    t0 = time.time()
    conformed, sr_used = [], False
    weights = config.MODELS_DIR / "realesrgan" / "realesr-general-x4v3.pth"
    for s in shots:
        take = config.ROOT / (s.selected_take or s.takes[-1])
        src = take
        if a.sr and weights.exists():
            import numpy as np
            sr_file = p.edit_dir / f"{s.id}_sr.mp4"
            if not sr_file.exists():
                frames = np.load(take.with_suffix(".npy"))
                post.frames_to_video(post.super_resolve(frames, weights), b["native_fps"], sr_file)
            src, sr_used = sr_file, True
        out = p.edit_dir / f"{s.id}_conform.mp4"
        if out.exists() and out.stat().st_mtime > src.stat().st_mtime and not a.reconform:
            conformed.append(out)
            continue
        post.conform_shot(src, out, native_fps=b["native_fps"], target_fps=fps, speed=s.speed,
                          duration=s.duration_s, width=W, height=H, look=meta["look"]["grade"])
        conformed.append(out)
        print(f"[{s.id}] conformed", flush=True)
    picture, starts = post.assemble(conformed, [s.transition_in for s in shots],
                                    [s.duration_s for s in shots], p.edit_dir / "picture_lock.mp4")
    total = post.probe_duration(picture)
    cues = sound.parse_cues(shots, starts)
    mix = sound.render_mix(total, cues, p.audio_dir / "mix.wav", music=meta["sound"]["music"] == "procedural")
    ec = meta.get("endcard", {})
    overlay = None
    if ec.get("brand"):
        overlay = post.endcard_overlay(W, H, ec["brand"], ec.get("tagline", ""), p.edit_dir / "endcard.png",
                                       layout=ec.get("layout", "right"))
    ov_start = starts[-1] + float(ec.get("delay", 0.6))
    master = p.render_dir / f"{p.slug}_{W}x{H}_{fps}p_{meta['codec']}.mp4"
    post.finish(picture, mix, overlay, ov_start, master, meta["codec"], meta["sound"]["lufs"],
                grain=meta["look"].get("grain", 3.0), vignette=bool(meta["look"].get("vignette", 1)))
    nw, nh = _native_size(meta)
    side = {"native_resolution": f"{nw}x{nh}", "native_fps": b["native_fps"],
            "delivery_resolution": f"{W}x{H}", "delivery_fps": fps, "upscaled": True,
            "super_resolution": "Real-ESRGAN realesr-general-x4v3 (blended)" if sr_used else "lanczos",
            "frame_interpolation": "ffmpeg minterpolate (MCI, bidirectional)",
            "model": b["repo"], "model_license": b["license"], "duration_s": round(total, 3),
            "post_seconds": round(time.time() - t0, 1)}
    post.write_sidecar(master, side)
    outs = [master]
    for d in (a.derive or "").split(","):
        if d == "uhd":
            o = p.render_dir / f"{p.slug}_3840x2160_{fps}p_h265_UPSCALED.mp4"
            outs.append(post.derive(master, o, 3840, 2160, "h265"))
            post.write_sidecar(o, {**side, "delivery_resolution": "3840x2160", "codec": "h265"})
        elif d == "h265":
            o = p.render_dir / f"{p.slug}_{W}x{H}_{fps}p_h265.mp4"
            outs.append(post.derive(master, o, W, H, "h265"))
        elif d in ("vertical", "square"):
            f2 = config.FORMATS[d]
            o = p.render_dir / f"{p.slug}_{f2['width']}x{f2['height']}_{fps}p_REFRAMED.mp4"
            outs.append(post.derive(master, o, f2["width"], f2["height"], "h264", mode="crop"))
            post.write_sidecar(o, {**side, "delivery_resolution": f"{f2['width']}x{f2['height']}",
                                   "note": "centre-crop reframe of 16:9 master; generate natively for best result"})
    for o in outs:
        print("delivered", o)


def cmd_report(a):
    p = _proj(a.slug)
    meta = p.load_meta()
    shots = p.load_shots()
    gen = [json.loads(l) for l in (p.dir / "generation_log.jsonl").read_text().splitlines()] \
        if (p.dir / "generation_log.jsonl").exists() else []
    lines = [f"# Quality report — {meta['title']}", "",
             f"Backend: `{meta['backend']}` · Format: {meta['format']} {meta['fps']}fps · "
             f"Takes rendered: {len(gen)} · GPU-free render time: {sum(g['seconds'] for g in gen)/60:.1f} min", "",
             "| Shot | Status | Takes | Sharp | Warp | Flicker | Realism | Anatomy | Motion | Product | Light | Cine | Overall | Notes |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in shots:
        m = s.qc.get("metrics", {})
        v = s.qc.get("visual") or {}
        sc = v.get("scores", {})
        lines.append(f"| {s.id} | {s.status} | {s.attempts} | {m.get('sharpness','')} | {m.get('warp_error','')} | "
                     f"{m.get('jitter','')} | " + " | ".join(str(sc.get(k, '')) for k in
                     ("realism", "anatomy", "motion", "product_fidelity", "lighting", "cinematic")) +
                     f" | {v.get('overall','')} | {v.get('notes','').replace('|','/')} |")
    out = config.QUALITY_REPORTS / f"{p.slug}.md"
    out.write_text("\n".join(lines) + "\n")
    print("wrote", out)


def cmd_bench(a):
    """Times a 2-step render at the requested size to extrapolate cost."""
    import torch
    from .backends import wan_diffusers as wan
    r = wan.WanRenderer(a.backend)
    emb = Path(a.embed)
    t0 = time.time()
    r.generate(emb, Path("/tmp/bench.mp4"), a.width, a.height, a.frames, 2, 5.0, 0)
    dt = time.time() - t0
    print(json.dumps({"width": a.width, "height": a.height, "frames": a.frames,
                      "seconds_for_2_steps_incl_decode": round(dt, 1), "threads": torch.get_num_threads()}))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="studio")
    sp = ap.add_subparsers(dest="cmd", required=True)
    n = sp.add_parser("new"); n.add_argument("--title", required=True); n.add_argument("--brief", required=True)
    n.add_argument("--format", default="fhd", choices=list(config.FORMATS)); n.add_argument("--fps", type=int, default=24)
    n.add_argument("--duration", type=int, default=15); n.add_argument("--backend", default="wan21_t2v_1.3b")
    n.add_argument("--codec", default="h264", choices=list(config.CODECS)); n.set_defaults(f=cmd_new)
    for name, fn in (("status", cmd_status), ("encode", cmd_encode), ("qc", cmd_qc), ("report", cmd_report)):
        x = sp.add_parser(name); x.add_argument("slug"); x.add_argument("--shots", default=""); x.set_defaults(f=fn)
    g = sp.add_parser("generate"); g.add_argument("slug"); g.add_argument("--shots", default="")
    g.add_argument("--width", type=int); g.add_argument("--height", type=int); g.add_argument("--steps", type=int)
    g.set_defaults(f=cmd_generate)
    r = sp.add_parser("review"); r.add_argument("slug"); r.add_argument("shot"); r.add_argument("--scores", required=True)
    r.add_argument("--notes", default=""); r.add_argument("--new-prompt", default="")
    r.add_argument("--accept", action="store_true"); r.set_defaults(f=cmd_review)
    po = sp.add_parser("post"); po.add_argument("slug"); po.add_argument("--sr", action="store_true")
    po.add_argument("--reconform", action="store_true", help="redo per-shot conform even if cached")
    po.add_argument("--derive", default="", help="comma list: uhd,h265,vertical,square"); po.set_defaults(f=cmd_post)
    b = sp.add_parser("bench"); b.add_argument("--backend", default="wan21_t2v_1.3b"); b.add_argument("--embed", required=True)
    b.add_argument("--width", type=int, default=832); b.add_argument("--height", type=int, default=480)
    b.add_argument("--frames", type=int, default=33); b.set_defaults(f=cmd_bench)
    a = ap.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
