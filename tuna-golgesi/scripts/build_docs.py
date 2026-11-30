"""TUNA'NIN GÖLGESİ — karakter, prompt, storyboard ve altyazı dosyalarını tek kaynaktan üretir."""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent

STYLE = (
    "Photorealistic medieval historical cinematic animation, realistic human anatomy, authentic 15th-century "
    "Ottoman and Wallachian clothing, physically based rendering, realistic skin texture, detailed metal armor, "
    "volumetric fog, cinematic lighting, natural facial expressions, realistic cloth physics, film grain, epic "
    "atmosphere, consistent character identity, Unreal Engine 5 quality, 4K UHD, 16:9, anamorphic lens look"
)
NEGATIVE = (
    "plastic skin, cartoonish proportions, anime, modern clothing, modern weapons, deformed hands, extra fingers, "
    "distorted faces, inconsistent characters, floating objects, excessive saturation, flickering, unnatural motion, "
    "watermarks, graphic gore, blood, text artifacts, logos"
)

CHARACTERS = {
    "FATIH_01": {
        "name_tr": "Fatih Sultan Mehmet",
        "age": 30,
        "description_tr": "Koyu kahverengi gözler, belirgin burun, kısa koyu sakal, beyaz Osmanlı sarığı, bordo kaftan, döneme uygun zırh. Kontrollü, otoriter, sakin.",
        "voice_tr": "Kontrollü, otoriter, sakin; orta-pes bariton, yavaş tempo.",
        "identity_prompt": (
            "FATIH_01: 30-year-old Ottoman sultan, olive skin, dark brown eyes, prominent aquiline nose, short neatly "
            "trimmed dark beard and moustache, calm authoritative gaze, large white Ottoman turban (kavuk) wrapped "
            "with fine muslin, deep burgundy silk kaftan with subtle gold brocade, mail-and-plate Ottoman armor "
            "(krug) underneath with brass rivets, leather belt with dagger, 15th century"
        ),
    },
    "VLAD_01": {
        "name_tr": "Vlad Tepeş",
        "age": 31,
        "description_tr": "Uzun koyu saçlar, belirgin bıyık, keskin yüz hatları, kırmızı hükümdar başlığı, koyu pelerin, tarihsel Eflak zırhı. Derin, soğuk, tehditkâr.",
        "voice_tr": "Derin, soğuk, tehditkâr; pes bas, yavaş ve vurgulu.",
        "identity_prompt": (
            "VLAD_01: 31-year-old Wallachian voivode, pale skin, long dark wavy shoulder-length hair, thick dark "
            "moustache, no beard, sharp angular cheekbones, piercing green-grey eyes, deep-red velvet princely cap "
            "with pearl band and small gem brooch, dark charcoal wool cloak with fur collar, blackened steel "
            "15th-century Eastern European armor with mail, cold menacing expression"
        ),
    },
    "YUSUF_01": {
        "name_tr": "Akıncı Yusuf",
        "age": 25,
        "description_tr": "Kahverengi gözler, kısa sakal, deri ve metal zırh, koyu kahverengi at. Cesur ve dikkatli Osmanlı süvarisi.",
        "voice_tr": "Genç, gergin ama kararlı; orta tiz bariton, alçak sesle.",
        "identity_prompt": (
            "YUSUF_01: 25-year-old Ottoman akinji light cavalryman, tanned skin, brown eyes, short dark beard, "
            "alert brave expression, conical steel helmet with mail aventail, layered leather lamellar and small "
            "steel plates, dark green wool coat, composite bow and quiver, curved sword, riding a dark brown "
            "Anatolian horse with simple leather tack"
        ),
    },
}

TURNAROUND = {
    "front": "full-body front view, neutral A-pose, facing camera",
    "side": "full-body left profile view, neutral pose",
    "back": "full-body back view, neutral pose",
    "three_quarter": "full-body three-quarter view facing left, slight head turn",
    "face_closeup": "head-and-shoulders portrait, front view, neutral expression",
}

SCENES = [
    {
        "id": "S01", "title": "Tuna Nehri", "start": 0.0, "end": 5.0, "characters": [],
        "action_tr": "Sisli bir sabah. Kamera Tuna Nehri üzerinde ileri süzülür; uzakta Osmanlı çadırları ve atlı askerler.",
        "camera": "Low aerial dolly forward over the river, 1 m above water, slow push-in, 24 mm lens",
        "start_frame": "Misty dawn over the wide Danube river, calm grey-blue water, thick volumetric fog, distant riverbank barely visible, cold blue hour light",
        "end_frame": "Closer to the far riverbank: rows of Ottoman army tents with red and white banners, small groups of horsemen silhouetted in fog, first warm sunlight touching tent tops",
        "motion": "Camera glides steadily forward over the water, fog drifts slowly, banners flutter gently, horsemen ride along the bank",
        "dialogue": [{"speaker": "Anlatıcı", "text": "Yıl 1462. Tuna’nın ötesinde savaşın gölgesi büyüyordu.", "start": 0.4, "end": 4.6}],
        "sound": "Rüzgâr, nehir akışı, uzaktan savaş davulları",
    },
    {
        "id": "S02", "title": "Fatih’in otağı", "start": 5.0, "end": 10.0, "characters": ["FATIH_01"],
        "action_tr": "Mumlarla aydınlatılmış otağda Fatih eski bir haritayı inceler; kamera yavaşça yüzüne yaklaşır.",
        "camera": "Slow push-in from medium shot to close-up, 50 mm to 85 mm, shallow depth of field",
        "start_frame": "Interior of an Ottoman imperial campaign tent at night, rich burgundy and gold textiles, many candles, FATIH_01 standing over a wooden table studying an old parchment map of the Danube",
        "end_frame": "Close-up of FATIH_01's face lit by warm candlelight, eyes lifting from the map, calm and resolute expression",
        "motion": "Candle flames flicker, FATIH_01 slowly lifts his gaze and speaks calmly, camera pushes in",
        "dialogue": [{"speaker": "Fatih", "text": "Korku, bir hükümdarın en büyük düşmanıdır.", "start": 5.8, "end": 9.4}],
        "sound": "Mum alevleri, hafif metal sesleri, derin yaylı müzik",
    },
    {
        "id": "S03", "title": "Vlad’ın kalesi", "start": 10.0, "end": 15.0, "characters": ["VLAD_01"],
        "action_tr": "Vlad karanlık taş kalenin balkonunda durur, rüzgâr pelerinini dalgalandırır, şimşek çakar; alçak açıdan yüzüne yaklaşılır.",
        "camera": "Low-angle shot from below the balcony, slow push-in toward face, 35 mm",
        "start_frame": "Dark stone Wallachian fortress on a cliff at night, storm clouds, VLAD_01 standing on a stone balcony, cloak blowing in the wind",
        "end_frame": "Low-angle close-up of VLAD_01's face illuminated by a lightning flash, cold menacing stare",
        "motion": "Cloak billows realistically in strong wind, lightning flashes twice, VLAD_01 turns his head toward camera and speaks",
        "dialogue": [{"speaker": "Vlad", "text": "Bu topraklarda korkunun bir adı var.", "start": 10.8, "end": 14.2}],
        "sound": "Fırtına, gök gürültüsü, pelerin dalgalanması, koyu yaylılar",
    },
    {
        "id": "S04", "title": "Sisli orman", "start": 15.0, "end": 20.0, "characters": ["YUSUF_01"],
        "action_tr": "Yusuf atıyla sisli ormanda ilerler, ağaçların arasında belirsiz gölgeler görür, atını durdurur.",
        "camera": "Tracking shot alongside the rider, then settle to medium close-up as he stops, 40 mm",
        "start_frame": "Dense misty beech forest at dawn, shafts of light through fog, YUSUF_01 riding his dark brown horse at a slow walk",
        "end_frame": "YUSUF_01 has stopped, horse snorting, he looks toward vague human silhouettes between distant trees, tense alert expression",
        "motion": "Horse walks then stops and snorts, breath visible in cold air, YUSUF_01 pulls the reins and whispers",
        "dialogue": [{"speaker": "Yusuf", "text": "Sultanım, düşman yakında.", "start": 16.8, "end": 19.2}],
        "sound": "At nefesi, yapraklar, gerilim müziği",
    },
    {
        "id": "S05", "title": "Karşılaşma", "start": 20.0, "end": 25.0, "characters": ["FATIH_01", "VLAD_01"],
        "action_tr": "Sisli ovada iki ordu karşı karşıya; atlar, sancaklar, zırhlar. Fatih’in kararlı yüzü ile Vlad’ın sert bakışları arasında sinematik geçiş. Kan ve grafik şiddet yok.",
        "camera": "Wide establishing crane shot, then match-cut close-ups FATIH_01 / VLAD_01, 24 mm then 100 mm",
        "start_frame": "Epic wide shot of a foggy plain, Ottoman army on the left with red banners, Wallachian army on the right with dark banners, cavalry lines facing each other, no combat",
        "end_frame": "Split cinematic composition: FATIH_01 determined face on the left in warm light, VLAD_01 hard stare on the right in cold light",
        "motion": "Banners wave, horses shift restlessly, slow crane up, then cross-dissolve between the two leaders' faces",
        "dialogue": [],
        "sound": "Yükselen orkestral müzik, at kişnemeleri, sancak dalgalanması",
    },
    {
        "id": "S06", "title": "Final", "start": 25.0, "end": 30.0, "characters": ["FATIH_01"],
        "action_tr": "Fatih atının üzerinde ufka bakar, güneş bulutların arasından yükselir, kamera yavaşça uzaklaşır. Son 2 saniyede başlık.",
        "camera": "Slow pull-back from medium shot to wide silhouette, 50 mm to 24 mm",
        "start_frame": "FATIH_01 on a white horse on a hilltop, looking toward the horizon, golden sunrise breaking through clouds",
        "end_frame": "Wide silhouette of the rider on the hill against the sunrise, god rays, space for title text",
        "motion": "Sun rises through clouds, light rays sweep, cape and horse mane move in wind, camera pulls back",
        "dialogue": [{"speaker": "Anlatıcı", "text": "İki hükümdar. Tek kader. Tarih onları unutmayacaktı.", "start": 25.2, "end": 28.6}],
        "sound": "Orkestral final, rüzgâr",
        "title_card": {"text": "TUNA’NIN GÖLGESİ\n1462", "start": 28.0, "end": 30.0},
    },
]


def scene_prompts(sc):
    ids = "; ".join(CHARACTERS[c]["identity_prompt"] for c in sc["characters"])
    ref = (" Use character reference images: " + ", ".join(f"characters/{c}/" for c in sc["characters"]) + ".") if sc["characters"] else ""
    ident = f" Characters: {ids}." if ids else ""
    return {
        "scene": sc["id"],
        "duration_sec": 5,
        "fps": 24,
        "resolution": "3840x2160",
        "image_generation": {
            "start_frame": f"{sc['start_frame']}.{ident} {STYLE}.",
            "end_frame": f"{sc['end_frame']}.{ident} {STYLE}.",
        },
        "image_to_video": f"{sc['motion']}. Camera: {sc['camera']}. Duration 5 seconds, 24 fps.{ident}{ref} {STYLE}.",
        "negative_prompt": NEGATIVE,
        "lip_sync": [d for d in sc["dialogue"] if d["speaker"] != "Anlatıcı"],
    }


def srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def main():
    (ROOT / "prompts").mkdir(exist_ok=True)
    all_prompts = {"style": STYLE, "negative_prompt": NEGATIVE, "characters": {}, "scenes": []}
    for cid, ch in CHARACTERS.items():
        d = ROOT / "characters" / cid
        d.mkdir(parents=True, exist_ok=True)
        views = {v: f"Character reference sheet, {desc}. {ch['identity_prompt']}. Plain neutral grey studio background, even soft lighting. {STYLE}." for v, desc in TURNAROUND.items()}
        all_prompts["characters"][cid] = views
        md = [f"# {cid} — {ch['name_tr']}", "", f"**Yaş:** {ch['age']}", "", f"**Tanım:** {ch['description_tr']}", "", f"**Ses:** {ch['voice_tr']}", "",
              "**Kimlik promptu (tüm sahnelerde aynen kullanılır):**", "", f"> {ch['identity_prompt']}", "",
              "## Referans görselleri", "", "Durum: **ÜRETİLMEDİ.** Bu ortamda görsel üretim modeli/API erişimi yok. Aşağıdaki promptlarla üretilip bu klasöre konmalı:", ""]
        for v in views:
            md.append(f"- `{cid}_{v}.png` — prompts/characters.json → `{cid}.{v}`")
        (d / "README.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (ROOT / "prompts" / "characters.json").write_text(json.dumps(all_prompts["characters"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    sb = ["# Storyboard — TUNA’NIN GÖLGESİ", "", "Toplam 30 sn · 6 sahne × 5 sn · 24 fps · 16:9", "",
          "`S0x_start.png` / `S0x_end.png` dosyaları **animatik storyboard çizimleridir** (vektör, silüet tarzı); fotogerçekçi değildir.", ""]
    for sc in SCENES:
        p = scene_prompts(sc)
        all_prompts["scenes"].append(p)
        (ROOT / "prompts" / f"{sc['id']}.json").write_text(json.dumps(p, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        sb += [f"## {sc['id']} — {sc['title']} ({sc['start']:04.1f}–{sc['end']:04.1f} sn)", "", f"![başlangıç]({sc['id']}_start.png) ![bitiş]({sc['id']}_end.png)", "",
               f"- **Aksiyon:** {sc['action_tr']}", f"- **Kamera:** {sc['camera']}", f"- **Ses:** {sc['sound']}"]
        for dl in sc["dialogue"]:
            sb.append(f"- **{dl['speaker']}** ({dl['start']}–{dl['end']} sn): “{dl['text']}”")
        if sc.get("title_card"):
            sb.append(f"- **Başlık kartı** ({sc['title_card']['start']}–{sc['title_card']['end']} sn): {sc['title_card']['text'].replace(chr(10), ' / ')}")
        sb.append("")
    (ROOT / "storyboard" / "storyboard.md").write_text("\n".join(sb), encoding="utf-8")
    (ROOT / "prompts" / "all_prompts.json").write_text(json.dumps(all_prompts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    srt, n = [], 1
    for sc in SCENES:
        for dl in sc["dialogue"]:
            srt += [str(n), f"{srt_time(dl['start'])} --> {srt_time(dl['end'])}", f"{dl['speaker'].upper()}: {dl['text']}" if dl["speaker"] != "Anlatıcı" else dl["text"], ""]
            n += 1
    (ROOT / "subtitles.srt").write_text("\n".join(srt), encoding="utf-8")
    (ROOT / "scripts" / "scenes.json").write_text(json.dumps({"characters": CHARACTERS, "scenes": SCENES}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("docs ok")


if __name__ == "__main__":
    main()
