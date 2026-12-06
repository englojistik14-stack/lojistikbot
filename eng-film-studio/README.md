# ENG AI FILM STUDIO

Kendi bilgisayarınızda çalışan, **ücretsiz (ZERO COST)**, çok ajanlı reklam filmi prodüksiyon sistemi.
Bir konu/sektör girersiniz; sistem araştırma → konsept → senaryo → storyboard → görüntü temini/üretimi → kalite kontrol →
seslendirme + müzik + efekt → montaj → altyazı → 3 formatta render → LinkedIn paketi → raporlar adımlarını kendisi yapar.

---

## 1. Kurulum (Windows) – masaüstü ikonu dahil

1. Bu klasörü bilgisayarınıza indirin (örn. `C:\ENG-Film-Studio`). GitHub'dan: **Code → Download ZIP** ve `eng-film-studio` klasörünü çıkarın.
2. **`KURULUM_WINDOWS.bat`** dosyasına çift tıklayın.
   - Python 3.10+ ve FFmpeg yoksa, `winget` ile kurmayı **size sorar** (ikisi de ücretsiz).
   - `.venv` içinde izole bir ortam kurar (diğer projelerinize dokunmaz).
   - Ticari kullanıma uygun ücretsiz sesleri indirir (~250 MB).
   - **Masaüstüne ve Başlat menüsüne "ENG AI Film Studio" ikonunu** ekler.
3. Masaüstündeki **ENG AI Film Studio** ikonuna çift tıklayın → tarayıcıda `http://127.0.0.1:8765` açılır.

macOS / Linux: `./install_linux_mac.sh` (masaüstüne `.command` / `.desktop` başlatıcı ekler).

> Arayüz yalnızca `127.0.0.1` üzerinde çalışır; ağa açılmaz. Konsollu başlatma (hata ayıklama): `BASLAT_WINDOWS.bat`.

## 2. Kullanım

**Arayüz:** "Yeni film" sekmesinde alanları doldurun (varsayılanlar ENG Logistics test filmidir), logonuzu yükleyin,
**REKLAM FİLMİ ÜRET**'e basın. "Projeler" sekmesinde gerçek aşamaları, uyarıları, ön izlemeyi ve tüm dosyaları görürsünüz.

**Komut satırı:**
```
.venv\Scripts\filmstudio create --niche logistics --brand "ENG Logistics" --duration 45 --language en --platform linkedin --style cinematic --budget 0
.venv\Scripts\filmstudio create --preset eng --logo C:\logo\eng.png      # ENG Logistics referans filmi
.venv\Scripts\filmstudio resume <proje_no>                                 # kaldığı yerden devam
.venv\Scripts\filmstudio render <proje_no>                                 # yeniden montaj
.venv\Scripts\filmstudio review <proje_no>                                 # kalite raporu
.venv\Scripts\filmstudio benchmark                                         # sağlayıcı karşılaştırması
.venv\Scripts\filmstudio discover                                          # araç keşfi / kayıt güncelleme
.venv\Scripts\filmstudio config pexels_api_key=XXXX pixabay_api_key=YYYY
```

## 3. Gerçek görüntü kaynakları (önemli)

Sistem hiçbir kaynak bulamazsa **açıkça "DRAFT" yazan yer tutucu kartlar** kullanır ve filmi **TASLAK** olarak işaretler –
asla sahte "üretildi" demez. Gerçek görüntü için en az birini etkinleştirin:

| Kaynak | Maliyet | Ne yapmalı |
|---|---|---|
| **Kendi çekimleriniz** | 0 € | Videoları `library/footage/` klasörüne koyun. Dosya adı etiket olur (`truck_highway_aerial.mp4`). İsteğe bağlı `aynı_ad.json`: `{"tags":[...],"license":"own footage","owned_by_brand":true}` |
| **Pexels** | 0 € | pexels.com/api → ücretsiz anahtar → Ayarlar'a yapıştırın (200 istek/saat) |
| **Pixabay** | 0 € | pixabay.com/api/docs → ücretsiz anahtar |
| **Wikimedia Commons** | 0 € | Anahtar gerekmez; yalnızca CC0 / kamu malı / CC BY kabul edilir |
| **Yerel AI video (ComfyUI + Wan2.2-TI2V-5B, Apache-2.0)** | 0 € | NVIDIA GPU ≥ 8 GB VRAM. ComfyUI'yi kurun, modelleri `workflows/wan22_ti2v_5b_api.json` içindeki notlara göre yerleştirin, ComfyUI'yi çalıştırın |
| **Yerel AI görsel (SDXL / FLUX.1-schnell)** | 0 € | Görsel + sanal kamera hareketi; raporda "durağan görsel" olarak etiketlenir |

Lojistik sahnelerinde (kamyon, forklift, otoyol) önce **gerçek stok/kendi görüntünüz**, sonra AI denenir; çünkü AI hâlâ
tekerlek/aks/dorse geometrisinde hata yapabilir. Stokta görünen başka firmaların araçları **ENG filosu gibi sunulmaz.**

İsteğe bağlı yerel yapay zekâ (Ollama, ücretsiz): `ollama pull qwen2.5:7b-instruct` (fikir zenginleştirme) ve
`ollama pull qwen2.5vl:7b` (karelerde tekerlek/aks/anatomi/bozuk yazı denetimi). Yoksa bu maddeler raporda "unverified" kalır.

## 4. Çıktılar (`projects/<proje_no>/output/`)

`final_linkedin_16x9.mp4`, `final_linkedin_4x5.mp4`, `final_vertical_9x16.mp4` (H.264, AAC, 1080p, 25/30 fps, gömülü altyazı,
-14 LUFS), `thumbnail.jpg`, `storyboard.pdf`, `script.txt`, `voiceover.wav`, `subtitles.srt`, `linkedin_post.txt`,
`hashtags.txt`, `production_report.json`, `asset_licenses.json`, `quality_report.json`, `cost_report.json`.

Kalite durumu: **READY** (tüm sahneler eşik üstünde) · **NEEDS_REVIEW** (bazı sahneler eşik altı / doğrulanamadı) ·
**DRAFT** (yer tutucu var – yayınlamayın).

## 5. Ses ve lisanslar

| Dil | Ses | Lisans |
|---|---|---|
| İngilizce | Piper en_US-norman / john (erkek), libritts_r (kadın) | Kamu malı / CC BY 4.0 |
| Almanca | Piper de_DE-thorsten | CC0 |
| Fransızca | Piper fr_FR-siwis | CC BY 4.0 |
| Rusça | Piper ru_RU-denis / dmitri | CC0 |
| **Türkçe** | Ticari kullanıma uygun doğal açık ses **bulunamadı** (tek Piper TR sesi CC BY-NC-SA) | → Kendi seslendirmenizi yükleyin (`--voiceover` / arayüz) veya espeak-ng (robotik) |

Müzik: `library/music/` içine lisansı belli parçalar (+ `.json` lisans dosyası) koyabilirsiniz; yoksa sistem **özgün,
telifsiz** bir müzik yatağı ve efektleri kendisi sentezler.

## 6. Mimari (ajanlar)

RESEARCH → CREATIVE DIRECTOR → SCREENWRITER → STORYBOARD → VISUAL IDENTITY → IMAGE GENERATION (prompt) →
VIDEO GENERATION (+ PROVIDER ROUTER, kota takibi, yedek sağlayıcı) → QUALITY CONTROL (100 puanlık rubrik, ≤ N yeniden deneme) →
AUDIO PRODUCTION → EDITOR → FINAL QC → SOCIAL MEDIA → REPORTS. TOOL DISCOVERY ayrı çalışır (`filmstudio discover`).
Her ajan `projects/<id>/work/*.json` üzerinden JSON aktarır; her aşama kaydedilir, böylece `resume` kaldığı yerden devam eder.

Claude Code ile: bu klasörde `claude` açın → `/film-create`, `/film-research`, `/film-benchmark`, `/film-update`,
`/film-render`, `/film-review`, `/film-resume`.

## 7. Bakım
- `filmstudio discover`: kayıtlı araçların erişimini, GitHub lisans/bakım durumunu kontrol eder; yeni adayları **entegre etmeden** listeler (yedek: `cache/`).
- `filmstudio benchmark`: aynı 7 test promptu ile tüm etkin sağlayıcıları karşılaştırır → `BENCHMARK_REPORT.md`.
- Testler: `.venv\Scripts\python -m pytest -q tests`.
- Ayarlar ve anahtarlar: `settings.json` (git'e girmez).

## 8. Bilinen sınırlamalar (dürüst durum)
- Bu sürüm bulut geliştirme ortamında GPU ve stok sitelerine erişim olmadan test edildi: boru hattı, ses, montaj, 3 format,
  raporlar ve arayüz **çalışıyor ve test edildi**; Pexels/Pixabay/Wikimedia/ComfyUI adaptörleri kod olarak hazır ama
  **gerçek ağ/GPU ile henüz test edilmedi** – ilk çalıştırmada `filmstudio benchmark` ile doğrulayın.
- Listelenen web uygulamaları (wan2.video, seedance2video.ai, upsampler, yovid, makefun, perchance) için kullanım şartlarında
  otomasyon izni doğrulanamadı → tarayıcı adaptörleri **kapalı**. `adapters/README.md`'ye bakın.
- Otomatik kalite puanı kesin değildir; yayın öncesi filmi izleyin.
