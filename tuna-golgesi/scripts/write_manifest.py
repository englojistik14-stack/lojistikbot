"""production_manifest.json — neyin üretildiğini ve neyin üretilmediğini dürüstçe kaydeder."""
import json
import pathlib
import subprocess
import sys
from datetime import date

ROOT = pathlib.Path(__file__).resolve().parent.parent
out, dur, frames = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])


def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate:format=duration", "-of", "json", str(p)], capture_output=True, text=True)
    return json.loads(r.stdout)


def files(d, pat="*"):
    return sorted(str(p.relative_to(ROOT)) for p in (ROOT / d).glob(pat) if p.is_file())


scenes = json.loads((ROOT / "scripts" / "scenes.json").read_text(encoding="utf-8"))["scenes"]
manifest = {
    "title": "TUNA’NIN GÖLGESİ",
    "year_setting": 1462,
    "generated_on": str(date.today()),
    "target_spec": {"duration_sec": 30, "scenes": 6, "scene_duration_sec": 5, "resolution": "3840x2160", "aspect": "16:9", "fps": 24, "style": "Photorealistic cinematic 3D (UE5 quality)", "container": "MP4 H.264 + AAC"},
    "environment_capabilities": {
        "gpu": False,
        "image_generation_api": "YOK — Runway, fal.ai, Replicate, OpenAI erişimi ağ politikası tarafından engelli (HTTP 403); API anahtarı tanımlı değil",
        "video_generation_api": "YOK — aynı nedenle (Runway / Kling / Veo / Luma erişilemedi)",
        "google_vertex_ai": "Erişilemedi — geçerli proje/kimlik bilgisi yok",
        "tts": "Sadece yerel espeak-ng (robotik; yalnızca zamanlama kılavuzu). ElevenLabs engelli.",
        "lip_sync": "YOK — dudak senkronizasyon modeli/servisi yok",
        "available": ["ffmpeg", "Remotion 4 (React/SVG render)", "Node.js ses sentezi", "espeak-ng"],
    },
    "deliverables": {
        "characters/": {"status": "KISMEN", "produced": files("characters", "*/*.md"), "not_produced": "Fotogerçekçi ön/yan/arka/üç çeyrek referans görselleri (görsel üretim modeli yok). Promptlar: prompts/characters.json"},
        "storyboard/": {"status": "ÜRETİLDİ (animatik çizim)", "produced": files("storyboard"), "note": "Vektör/silüet storyboard kareleri; fotogerçekçi başlangıç/bitiş kareleri DEĞİL"},
        "prompts/": {"status": "ÜRETİLDİ", "produced": files("prompts")},
        "scenes/": {"status": "KISMEN", "produced": files("scenes", "*.mp4"), "not_produced": "Fotogerçekçi image-to-video sahne klipleri (S0x_final.mp4)"},
        "audio/": {"status": "KISMEN", "produced": files("audio", "*.wav") + files("audio/vo_guide", "*.wav"), "note": "music.wav ve sfx.wav orijinal prosedürel sentezdir (telifsiz). vo_guide/*.wav espeak-ng ile geçici kılavuz seslendirmedir; profesyonel Türkçe seslendirme ÜRETİLMEDİ"},
        "subtitles.srt": {"status": "ÜRETİLDİ"},
        "production_manifest.json": {"status": "ÜRETİLDİ"},
        "tuna_golgesi_1462.mp4": {"status": "ÜRETİLMEDİ", "reason": "Fotogerçekçi video, profesyonel seslendirme ve dudak senkronu için gerekli araçlar bu ortamda yok"},
        "tuna_golgesi_1462_animatik.mp4": {"status": "ÜRETİLDİ" if out.endswith("_animatik.mp4") else "—", "probe": probe(ROOT / out), "verified_duration_sec": dur, "verified_frames": frames, "note": "Zamanlama, kamera hareketi, ses ve altyazı ön izlemesi; fotogerçekçi değildir"},
    },
    "workflow": [
        {"step": 1, "task": "Araç / API tespiti", "status": "TAMAMLANDI"},
        {"step": 2, "task": "Karakter referans görselleri", "status": "BEKLİYOR (yalnızca promptlar hazır)"},
        {"step": 3, "task": "6 sahnelik storyboard", "status": "TAMAMLANDI (animatik çizim)"},
        {"step": 4, "task": "Başlangıç/bitiş kareleri (fotogerçekçi)", "status": "BEKLİYOR (promptlar hazır)"},
        {"step": 5, "task": "6 × 5 sn image-to-video", "status": "BEKLİYOR (promptlar hazır)"},
        {"step": 6, "task": "Karakter/çevre tutarlılık kontrolü", "status": "BEKLİYOR"},
        {"step": 7, "task": "Türkçe seslendirme", "status": "KISMEN (espeak-ng kılavuz)"},
        {"step": 8, "task": "Orijinal müzik + efektler", "status": "TAMAMLANDI (prosedürel sentez)"},
        {"step": 9, "task": "Dudak senkronizasyonu", "status": "BEKLİYOR (araç yok)"},
        {"step": 10, "task": "FFmpeg ile birleştirme", "status": "TAMAMLANDI (animatik); final için scripts/assemble.sh FINAL=1"},
        {"step": 11, "task": "30 sn doğrulama", "status": f"TAMAMLANDI: {dur:.3f} sn, {frames} kare"},
    ],
    "timeline": [{"id": s["id"], "title": s["title"], "start": s["start"], "end": s["end"], "dialogue": s["dialogue"]} for s in scenes],
}
(ROOT / "production_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("production_manifest.json yazıldı")
