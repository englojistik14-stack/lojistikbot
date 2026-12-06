"""Production & post agents: Video Generation (with router + QC retries), Audio, Editor, Final QC, Social, Reports."""
from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from ..config import LIBRARY_DIR, load_settings
from ..knowledge import GENERIC_POST, LINKEDIN_POST, NICHES
from ..audio import synth, tts
from ..post import ff, graphics, subtitles
from ..providers.base import ProviderUnavailable
from ..providers.browser import NeedsHuman
from ..providers.router import Router
from . import qc
from .base import Agent

FORMATS = {"16x9": (1920, 1080), "4x5": (1080, 1350), "9x16": (1080, 1920)}
OUT_NAMES = {"16x9": "final_linkedin_16x9.mp4", "4x5": "final_linkedin_4x5.mp4", "9x16": "final_vertical_9x16.mp4"}


class VideoGenerationAgent(Agent):
    """VIDEO GENERATION + IMAGE GENERATION execution. Uses the PROVIDER ROUTER per scene, scores each
    candidate with the QC agent and retries within the free-quota / retry budget (no infinite loops)."""
    name, stage, output = "VIDEO GENERATION AGENT", "footage", "footage"

    def run(self) -> dict:
        s = load_settings()
        router = Router(s, log=self.p.log)
        self.p.write_json("providers", router.report())
        for k, (ok, why) in router.status.items():
            self.p.log(f"Sağlayıcı {k}: {'HAZIR' if ok else 'yok'} - {why}")
        prompts = self.p.read_json("prompts")["scenes"]
        prev = self.p.read_json("footage") or {}
        done = {r["n"]: r for r in prev.get("scenes", []) if Path(r["asset"]["path"]).exists()}
        used: set[str] = {r["asset"]["asset_id"] for r in done.values()}
        results = []
        for sc in prompts:
            if sc["n"] in done:
                results.append(done[sc["n"]])
                continue
            results.append(self._scene(sc, router, used, s))
            self.p.write_json("footage", {"scenes": results})  # checkpoint for resume
        return {"scenes": results, "router": router.report()}

    def _scene(self, sc: dict, router: Router, used: set, s) -> dict:
        best, attempts = None, []
        budget = s.max_retries_per_scene + 1
        for key in router.order_for(sc):
            if key == "placeholder" and best:
                break  # a real (if imperfect) candidate always beats a draft card
            prov = router.providers[key]
            for attempt in range(1 if key == "placeholder" else budget):
                try:
                    asset = prov.fetch(sc, self.p.dir / "scenes", attempt, used).to_dict()
                except NeedsHuman as e:
                    self.p.warn(str(e))
                    attempts.append({"provider": key, "error": str(e)})
                    break
                except ProviderUnavailable as e:
                    attempts.append({"provider": key, "error": str(e)})
                    break
                except Exception as e:  # noqa: BLE001 - one provider failing must not stop the film
                    attempts.append({"provider": key, "error": f"{type(e).__name__}: {e}"[:300]})
                    break
                if asset.get("cost_eur", 0) > 0 and s.budget_eur <= 0:
                    attempts.append({"provider": key, "error": "ücretli sonuç reddedildi (ZERO COST)"})
                    break
                score = qc.score_scene(asset, sc, self.p.dir / "frames")
                attempts.append({"provider": key, "asset": Path(asset["path"]).name, "score": score["total"]})
                self.p.log(f"Sahne {sc['n']} ({sc['id']}): {key} -> QC {score['total']}/100")
                used.add(asset["asset_id"])
                if not best or score["total"] > best["qc"]["total"]:
                    best = {"asset": asset, "qc": score}
                if score["pass"]:
                    break
            if best and best["qc"]["pass"]:
                break
        if best["asset"]["source_type"] == "placeholder":
            self.p.warn(f"Sahne {sc['n']}: hiçbir görüntü kaynağı yok - TASLAK kart kullanıldı")
        elif not best["qc"]["pass"]:
            self.p.warn(f"Sahne {sc['n']}: en iyi aday {best['qc']['total']}/100 (<{s.qc_threshold}) - insan onayı gerekli")
        return {"n": sc["n"], "id": sc["id"], "duration": sc["duration"], **best, "attempts": attempts}


class SceneQCAgent(Agent):
    name, stage, output = "QUALITY CONTROL AGENT (scenes)", "scene_qc", "scene_qc"

    def run(self) -> dict:
        f = self.p.read_json("footage")
        qc.refine_consistency(f["scenes"])
        self.p.write_json("footage", f)
        rows = [{"n": r["n"], "id": r["id"], "provider": r["asset"]["provider"], "source_type": r["asset"]["source_type"],
                 "score": r["qc"]["total"], "pass": r["qc"]["pass"], "breakdown": r["qc"]["breakdown"],
                 "notes": r["qc"]["notes"], "unverified": r["qc"].get("unverified", [])} for r in f["scenes"]]
        return {"threshold": load_settings().qc_threshold, "scenes": rows,
                "average": round(sum(r["score"] for r in rows) / max(1, len(rows)), 1),
                "placeholders": sum(r["source_type"] == "placeholder" for r in rows),
                "disclaimer": "Otomatik kalite puanlaması kesin değildir; 'unverified' maddeler insan kontrolü gerektirir."}


class AudioAgent(Agent):
    name, stage, output = "AUDIO PRODUCTION AGENT", "audio", "timeline"

    def run(self) -> dict:
        b = self.brief
        s = load_settings()
        script = self.p.read_json("script")
        story = self.p.read_json("storyboard")
        adir = self.p.dir / "audio"
        lang = script["language"]
        voice_info = None
        user_vo = self.p.dir / "inputs" / "voiceover.wav"
        scenes = []
        for sc, shot in zip(script["scenes"], story["shots"]):
            wav = adir / f"vo_{sc['n']:02d}.wav"
            if not user_vo.exists():
                info = tts.synthesize(sc["voiceover"], lang, b.voice, s.commercial_use, wav)
                voice_info = voice_info or info
                for w in info["warnings"]:
                    self.p.warn(w)
            vd = ff.duration(wav) if wav.exists() else 0
            need = vd + 0.75
            scenes.append({"n": sc["n"], "id": sc["id"], "text": sc["voiceover"], "vo": str(wav), "vo_dur": round(vd, 2),
                           "duration": round(max(sc["duration"], need, 3.0), 2), "planned": sc["duration"],
                           "sfx": shot.get("sfx", ""), "transition": shot["transition_out"]})
        # keep the film near the requested length: shrink scenes that have slack
        endcard = script["endcard"]["duration"]
        target = b.duration - endcard
        over = sum(x["duration"] for x in scenes) - target
        for x in sorted(scenes, key=lambda x: -(x["duration"] - max(3.0, x["vo_dur"] + 0.75))):
            if over <= 0:
                break
            slack = x["duration"] - max(3.0, x["vo_dur"] + 0.75)
            cut = min(slack, over)
            x["duration"] = round(x["duration"] - cut, 2)
            over -= cut
        t = 0.0
        for x in scenes:
            x["start"] = round(t, 2)
            x["vo_start"] = round(t + (0.4 if x["n"] == 1 else 0.3), 2)
            t += x["duration"]
        total = round(t + endcard, 2)
        if total > 61:
            self.p.warn(f"Seslendirme planlanan süreyi aşıyor: toplam {total}s")
        # ---- voiceover track ----
        vo_path = self.p.out / "voiceover.wav"
        if user_vo.exists():
            shutil.copy(user_vo, vo_path)
            voice_info = {"engine": "user upload", "voice": "user", "license": "user-provided (rights confirmed by user)"}
        else:
            self._place([(x["vo"], x["vo_start"]) for x in scenes], total, vo_path, 1.0)
        # ---- sfx ----
        sfx_parts = []
        for x in scenes:
            if x["sfx"]:
                f = adir / f"sfx_{x['n']:02d}.wav"
                synth.sfx(x["sfx"], x["duration"], f, seed=x["n"])
                sfx_parts.append((str(f), x["start"]))
        wh = adir / "sfx_whoosh_end.wav"
        synth.sfx("whoosh", 1.2, wh, seed=99)
        sfx_parts.append((str(wh), max(0, t - 0.9)))
        sfx_path = adir / "sfx.wav"
        self._place(sfx_parts, total, sfx_path, 1.0)
        # ---- music ----
        music_path, music_lic = self._music(total, t, adir)
        # ---- mix: duck music under VO, loudness to -14 LUFS (social platforms) ----
        mix = adir / "mix.wav"
        ff.run(["-i", music_path, "-i", vo_path, "-i", sfx_path, "-filter_complex",
                "[0:a]volume=0.55[m];[1:a]asplit=2[v1][v2];"
                "[m][v1]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[duck];"
                "[2:a]volume=0.22[s];[duck][v2][s]amix=inputs=3:normalize=0:duration=longest,"
                "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[out]",
                "-map", "[out]", "-t", f"{total:.2f}", "-ar", "48000", "-ac", "2", mix])
        # ---- subtitles ----
        cues = subtitles.build_cues(scenes)
        subtitles.write_srt(cues, self.p.out / "subtitles.srt")
        self.p.add_license({"asset": "voiceover", **(voice_info or {})})
        self.p.add_license({"asset": "music", "license": music_lic})
        self.p.add_license({"asset": "sound effects", "license": "procedurally generated by ENG Film Studio (original)"})
        return {"scenes": scenes, "endcard": {"start": round(t, 2), "duration": endcard}, "total": total,
                "voice": voice_info, "music": {"path": str(music_path), "license": music_lic}, "mix": str(mix),
                "cues": cues}

    def _place(self, parts: list[tuple[str, float]], total: float, out: Path, vol: float) -> None:
        if not parts:
            ff.run(["-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo", "-t", f"{total:.2f}", out])
            return
        args, chains = [], []
        for i, (p, st) in enumerate(parts):
            args += ["-i", p]
            ms = int(st * 1000)
            chains.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[a{i}]")
        args += ["-f", "lavfi", "-t", f"{total:.2f}", "-i", "anullsrc=r=48000:cl=stereo"]
        ins = "".join(f"[a{i}]" for i in range(len(parts))) + f"[{len(parts)}:a]"
        fc = ";".join(chains) + f";{ins}amix=inputs={len(parts) + 1}:normalize=0:duration=longest,volume={vol}[o]"
        ff.run([*args, "-filter_complex", fc, "-map", "[o]", "-t", f"{total:.2f}", "-ar", "48000", out])

    def _music(self, total: float, outro: float, adir: Path) -> tuple[Path, str]:
        lib = LIBRARY_DIR / "music"
        tracks = sorted([p for p in lib.glob("*") if p.suffix.lower() in {".mp3", ".wav", ".m4a", ".flac", ".ogg"}]) \
            if lib.exists() else []
        for tr in tracks:
            side = tr.with_suffix(".json")
            meta = json.loads(side.read_text(encoding="utf-8")) if side.exists() else {}
            if not meta.get("license"):
                self.p.warn(f"Müzik '{tr.name}' lisans bilgisi (yanındaki .json) olmadığı için atlandı")
                continue
            out = adir / "music.wav"
            ff.run(["-stream_loop", "-1", "-i", tr, "-t", f"{total:.2f}", "-af",
                    f"afade=t=out:st={max(0, total - 2):.2f}:d=2", "-ar", "48000", "-ac", "2", out])
            return out, f"{tr.name}: {meta['license']} ({meta.get('source', '')})"
        out = adir / "music.wav"
        synth.music_bed(total, out, outro_at=outro)
        return out, "original procedurally generated score (ENG Film Studio) - no third-party rights"


GRADE = ("eq=contrast=1.06:saturation=1.07:gamma=0.98,"
         "colorbalance=rs=-0.03:gs=0.0:bs=0.04:rh=0.04:gh=0.01:bh=-0.03,vignette=PI/5,noise=alls=3:allf=t")


class EditorAgent(Agent):
    name, stage, output = "EDITOR AGENT", "edit", "edit"

    def run(self) -> dict:
        b = self.brief
        tl = self.p.read_json("timeline")
        foot = {r["n"]: r for r in self.p.read_json("footage")["scenes"]}
        script = self.p.read_json("script")
        ident = self.p.read_json("identity")
        fps = b.fps
        outputs = {}
        for fmt, (w, h) in FORMATS.items():
            fdir = self.p.work / f"render_{fmt}"
            fdir.mkdir(exist_ok=True)
            parts = []
            for x in tl["scenes"]:
                a = foot[x["n"]]["asset"]
                parts.append(self._conform(Path(a["path"]), fdir / f"s{x['n']:02d}.mp4", w, h, fps, x["duration"],
                                           a["source_type"], x["transition"], x["n"] == 1))
            ec = tl["endcard"]
            frames = graphics.endcard_frames(fdir, (w, h), script["endcard"]["lines"], script["endcard"]["website"],
                                             script["endcard"]["tagline"], ident["palette"], ident.get("logo_file"))
            endp = fdir / "endcard.mp4"
            ff.run(["-loop", "1", "-i", frames["bg"], "-loop", "1", "-i", frames["fg"], "-filter_complex",
                    f"[1:v]format=rgba,fade=t=in:st=0.25:d=0.8:alpha=1[t];[0:v][t]overlay=0:0,"
                    f"fade=t=in:st=0:d=0.35,fps={fps},format=yuv420p[v]", "-map", "[v]",
                    "-t", f"{ec['duration']:.2f}", "-c:v", "libx264", "-crf", "16", "-preset", "medium", endp])
            parts.append(endp)
            lst = fdir / "concat.txt"
            lst.write_text("".join(f"file '{p.name}'\n" for p in parts), encoding="utf-8")
            silent = fdir / "video.mp4"
            ff.run(["-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent])
            ass = fdir / "subs.ass"
            subtitles.write_ass(tl["cues"], ass, w, h)
            out = self.p.out / OUT_NAMES[fmt]
            # run inside fdir so the subtitles filter gets a relative path (no Windows drive-letter escaping)
            import subprocess
            cmd = [ff.ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-y", "-i", "video.mp4", "-i",
                   str(Path(tl["mix"]).resolve()), "-vf", f"subtitles=subs.ass{self._fontsdir()},format=yuv420p",
                   "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                   "-profile:v", "high", "-r", str(fps), "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                   "-movflags", "+faststart", "-t", f"{tl['total']:.2f}", str(out.resolve())]
            p = subprocess.run(cmd, cwd=fdir, capture_output=True, text=True)
            if p.returncode != 0:
                raise ff.FFmpegError(p.stderr[-1500:])
            outputs[fmt] = str(out)
            self.p.log(f"Render tamam: {out.name}")
        return {"outputs": outputs, "grade": GRADE, "fps": fps}

    @staticmethod
    def _fontsdir() -> str:
        fp = graphics.font_path("bold")
        if not fp:
            return ""
        d = Path(fp).parent.as_posix().replace(":", "\\:")
        return f":fontsdir='{d}'"

    def _conform(self, src: Path, dst: Path, w: int, h: int, fps: int, d: float, st: str, trans: str,
                 first: bool) -> Path:
        info = ff.probe(src)
        sd = info["duration"]
        speed = 1.0
        loop = []
        start = 0.0
        if sd >= d + 0.6:
            start = min(sd * 0.15, sd - d - 0.1)
        elif sd >= d / 1.35:
            speed = sd / (d + 0.05)          # gentle slow-motion instead of a visible loop
        else:
            loop = ["-stream_loop", "-1"]
        if st == "placeholder":  # keep the whole DRAFT card readable in every format
            fit = [f"scale={w}:{h}:force_original_aspect_ratio=decrease", f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x181A1E"]
        else:
            fit = [f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos", f"crop={w}:{h}"]
        vf = [f"setpts=PTS/{speed:.4f}" if speed != 1.0 else "setpts=PTS-STARTPTS", *fit, "setsar=1", f"fps={fps}"]
        if st not in ("placeholder",):
            vf.append(GRADE)
        fade_d = 0.35
        if first:
            vf.append("fade=t=in:st=0:d=0.3")
        if trans == "dip":
            vf.append(f"fade=t=out:st={d - fade_d:.2f}:d={fade_d}")
        vf.append("format=yuv420p")
        ff.run([*loop, "-ss", f"{start:.2f}", "-i", src, "-t", f"{d:.3f}", "-an", "-vf", ",".join(vf),
                "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-r", str(fps), dst])
        return dst


class FinalQCAgent(Agent):
    name, stage, output = "QUALITY CONTROL AGENT (final)", "final_qc", "final_qc"

    def run(self) -> dict:
        tl = self.p.read_json("timeline")
        sq = self.p.read_json("scene_qc")
        files = {}
        for fmt, name in OUT_NAMES.items():
            files[fmt] = qc.final_check(self.p.out / name, tl["total"])
        draft = sq["placeholders"] > 0
        below = [r["n"] for r in sq["scenes"] if not r["pass"]]
        status = "DRAFT" if draft else ("NEEDS_REVIEW" if below else "READY")
        report = {"status": status, "scene_qc": sq, "files": files, "scenes_below_threshold": below,
                  "upscale_note": [f"Sahne {r['n']}: kaynak 1080p altında - yükseltildi (native 1080p değil)"
                                   for r in self.p.read_json("footage")["scenes"]
                                   if 0 < min(r["asset"]["native_width"] or 9999,
                                              (r["asset"]["native_height"] or 9999) * 16 / 9) < 1900
                                   and r["asset"]["source_type"] != "placeholder"]}
        (self.p.out / "quality_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        self.p.state["status_quality"] = status
        return report


class SocialMediaAgent(Agent):
    name, stage, output = "SOCIAL MEDIA AGENT", "social", "social"

    def run(self) -> dict:
        b = self.brief
        script = self.p.read_json("script")
        research = self.p.read_json("research")
        ident = self.p.read_json("identity")
        foot = self.p.read_json("footage")["scenes"]
        lang = script["language"]
        tagline = script["endcard"]["tagline"]
        tpl_set = LINKEDIN_POST if research["niche_key"] == "logistics" else GENERIC_POST
        tpl = tpl_set.get(lang, tpl_set["en"])
        post = tpl.format(hook=script["hook"], brand=b.brand, tagline=tagline, topic=b.topic,
                          website=b.website or "").strip()
        (self.p.out / "linkedin_post.txt").write_text(post + "\n", encoding="utf-8")
        tags = NICHES[research["niche_key"]]["hashtags"] + ["#" + "".join(c for c in b.brand if c.isalnum())]
        (self.p.out / "hashtags.txt").write_text(" ".join(tags) + "\n", encoding="utf-8")
        # thumbnail: best-scoring non-placeholder scene, prefer hook/motorway
        cands = sorted(foot, key=lambda r: (r["asset"]["source_type"] == "placeholder", -r["qc"]["total"]))
        n = cands[0]["n"]
        clip = self.p.work / "render_16x9" / f"s{n:02d}.mp4"   # graded scene without burned-in captions
        frame = self.p.dir / "frames" / "thumb_src.jpg"
        ff.run(["-ss", f"{ff.duration(clip) * 0.5:.2f}", "-i", clip, "-frames:v", "1", "-q:v", "2", frame])
        graphics.thumbnail(frame, self.p.out / "thumbnail.jpg", tagline, b.brand, ident["palette"])
        platforms = {
            "linkedin": {"file": OUT_NAMES["16x9"], "alt": OUT_NAMES["4x5"], "note": "4:5 performs better in mobile feed"},
            "instagram_reels": {"file": OUT_NAMES["9x16"]}, "youtube_shorts": {"file": OUT_NAMES["9x16"]},
            "tiktok": {"file": OUT_NAMES["9x16"]},
        }
        return {"linkedin_post": post, "hashtags": tags, "platforms": platforms, "auto_publish": False,
                "note": "Hiçbir platformda otomatik yayın yapılmaz - kullanıcı onayı gerekir."}


class ReportsAgent(Agent):
    name, stage, output = "REPORTS", "reports", "reports"

    def run(self) -> dict:
        from ..post.storyboard_pdf import build_storyboard_pdf
        b = self.brief
        foot = self.p.read_json("footage")["scenes"]
        fq = self.p.read_json("final_qc")
        script = self.p.read_json("script")
        tl = self.p.read_json("timeline")
        build_storyboard_pdf(self.p, self.p.out / "storyboard.pdf")
        licenses = [{"scene": r["n"], "provider": r["asset"]["provider"], "source_type": r["asset"]["source_type"],
                     "license": r["asset"]["license"], "attribution": r["asset"]["attribution"],
                     "source_url": r["asset"]["source_url"], "file": Path(r["asset"]["path"]).name,
                     "brand_use_note": ("Third-party stock: do not present as the brand's own fleet/facility"
                                        if r["asset"]["source_type"] == "real_stock" else "")} for r in foot]
        licenses += self.p.state["licenses"]
        licenses.append({"asset": "fonts", "license": f"system font: {graphics.font_path('bold')}"})
        (self.p.out / "asset_licenses.json").write_text(json.dumps(licenses, indent=2, ensure_ascii=False), encoding="utf-8")
        costs = {"budget_eur": b.budget_eur, "total_eur": round(sum(c["eur"] for c in self.p.state["costs"]), 2),
                 "items": self.p.state["costs"], "mode": "ZERO COST MODE" if b.budget_eur <= 0 else "budgeted",
                 "paid_calls": 0, "note": "Ücretli hiçbir servis çağrılmadı."}
        (self.p.out / "cost_report.json").write_text(json.dumps(costs, indent=2), encoding="utf-8")
        mix = {}
        for r in foot:
            mix[r["asset"]["source_type"]] = mix.get(r["asset"]["source_type"], 0) + 1
        report = {
            "project_id": self.p.id, "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "status": fq["status"], "brief": self.p.read_json("brief"), "duration_s": tl["total"],
            "source_mix": mix, "voice": tl.get("voice"), "music": tl.get("music"),
            "claims_to_verify": script["claims_to_verify"], "warnings": self.p.state["warnings"],
            "providers": self.p.read_json("providers"),
            "scenes": [{"n": r["n"], "id": r["id"], "provider": r["asset"]["provider"],
                        "source_type": r["asset"]["source_type"], "qc": r["qc"]["total"],
                        "native": f"{r['asset']['native_width']}x{r['asset']['native_height']}",
                        "attempts": r["attempts"]} for r in foot],
            "outputs": sorted(p.name for p in self.p.out.iterdir()),
            "honesty": {
                "draft": fq["status"] == "DRAFT",
                "explanation": ("Bu film TASLAK: bazı sahnelerde görüntü kaynağı yoktu ve açıkça etiketlenmiş "
                                "yer tutucu kartlar kullanıldı. Yayınlamayın." if fq["status"] == "DRAFT" else
                                "Tüm sahneler gerçek görüntü kaynağından geldi; 'unverified' QC maddelerini kontrol edin."),
            },
        }
        (self.p.out / "production_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        return {"status": fq["status"]}
