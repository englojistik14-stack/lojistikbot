# AI Cinematic Production Studio: Setup & first performance test report

Date: 2026-12-01/02 · Branch: `claude/ai-cinematic-production-studio-y63ful`

## 1. Hardware analysis
| Item | Value |
|---|---|
| OS | Linux 6.18 (cloud container), Python 3.13, FFmpeg 6.1 |
| CPU | 4 vCPU Intel Xeon @ 2.1 GHz, with AVX-512 and **AMX-bf16** |
| GPU / VRAM | **none** |
| RAM | 15 GB |
| Free disk | 60 GB |

**Verdict:** the machine *can* run a real generative video model (Wan2.1-T2V-1.3B in bf16 on the CPU), but slowly: about 116 s per denoising step, or about 55 min per 2-second, 480p shot. Larger models (Wan2.2 5B/A14B, HunyuanVideo 1.5, LTX-2) need a GPU. The cost options are in `RESEARCH.md §4`.

## 2. Researched repositories and services
See `RESEARCH.md` for the full table with licences, hardware needs and maintenance state. Main sources:
- Wan-AI/Wan2.1-T2V-1.3B-Diffusers, Wan-AI/Wan2.2-TI2V-5B-Diffusers, lightx2v/Wan2.2-Lightning (huggingface.co)
- tencent/HunyuanVideo-1.5, Lightricks/LTX-2, Lightricks/LTX-Video, nvidia/AnyFlow-*, gdhe17/Self-Forcing
- black-forest-labs/FLUX.1-schnell, TheDenk Wan ControlNets, hexgrad/Kokoro-82M, stabilityai/stable-audio-open-small
- github.com/xinntao/Real-ESRGAN, github.com/comfyanonymous/ComfyUI, github.com/ahujasid/blender-mcp, remotion.dev Agent Skills
- Paid APIs: Kling 3 (fal.ai), Google Veo 3.1, Runway Gen-4

## 3. What was installed
| Component | Result |
|---|---|
| Python venv `/home/user/studio-venv` (torch 2.15.0+cpu, diffusers 0.43.0, transformers 5.24.1, OpenCV, SciPy) | ✅ |
| Wan2.1-T2V-1.3B-Diffusers (28.9 GB, Apache-2.0) | ✅ working |
| Real-ESRGAN realesr-general-x4v3 (BSD-3, sha256 recorded) | ✅ working |
| Cormorant Garamond font (OFL) | ✅ |
| AnyFlow 4-step distill | ❌ deliberately not used: NVIDIA non-commercial licence |
| ComfyUI server, Blender MCP, Remotion | ⏸ not installed here. ComfyUI and Blender need a GPU or desktop GUI to be useful, and Remotion is for motion graphics. The ComfyUI client and setup steps are ready (`workflows/comfyui/`, `studio-setup` skill) |
| First download attempts | ⚠️ blocked by the sandbox network policy. Fixed by allowing the HF/PyTorch/GitHub hosts in the environment settings |

## 4. Agents and skills
- `.claude/agents/`: creative-director, screenwriter, storyboard-artist, cinematographer, casting-director, product-specialist, ai-video-engineer, vfx-specialist, sound-designer, film-editor, quality-inspector. Hand-off goes through `projects/<slug>/project.json` and `shots.json`, where each agent owns its own fields.
- `.claude/skills/`: `produce-commercial` (14-step pipeline), `cinematic-prompting`, `quality-control` (bounded loop, at most 3 attempts per shot), `studio-setup`.
- `workflows/studio/`: CLI with `new`, `encode`, `generate`, `qc`, `review`, `post`, `report` and `bench`. It also holds the Wan backend (two-stage, so it fits in 15 GB RAM), the ComfyUI client, a paid-API guard, the QC metrics, the procedural sound engine and the post/finishing code.

## 5. Performance test: ORVÉA 15 s premium perfume ad
| | |
|---|---|
| Shots | 5 (macro droplet · crown splash · flacon on wet slate · condensation macro · hero pack shot + end card) |
| Model | Wan2.1-T2V-1.3B, 832×480, 16 fps, 25 steps, CFG 5 |
| Generation time | **268 min** for 5 takes. Text encoding took 67 s and post-production took 18.5 min |
| QC | 5/5 passed on the first take. Mean visual score 7.9/10 (see `quality_reports/orvea-parfum-15s.md`) |
| Master | `renders/orvea-parfum-15s/orvea-parfum-15s_1920x1080_24p_h264.mp4` |
| Other deliveries | `…_1920x1080_24p_h265.mp4` · `…_3840x2160_24p_h265_UPSCALED.mp4` · `…_1080x1920_24p_REFRAMED.mp4` (centre crop) |
| Resolution honesty | native 832×480 @ 16 fps → SR plus interpolation → 1080p24. 4K is upscaled. Every file has a sidecar JSON |
| Audio | procedural, royalty-free. −14.5 LUFS, −1.4 dBTP |

### Production cost
- This run: **$0 extra**. It used the existing sandbox CPU for about 4.8 h, roughly $0.2 at typical 4-vCPU cloud rates.
- Same ad on a rented H100 (Wan2.2 A14B + Lightning): about 10–15 min, **≈ $0.5–1**.
- Same ad through APIs with 1–3 takes per shot: Kling 3 ≈ **$2–13**, Veo 3.1 1080p ≈ **$6–18**. Nothing was paid without approval.

## 6. Quality assessment
- ✅ Photographic glass, liquid, refraction and rim light. Real high-speed splash physics in s02. No cartoon or SVG look. Cinematic grade and grain.
- ⚠️ The flacon design differs between s03 and s05, because text-to-video has no product lock.
- ⚠️ Camera moves are much weaker than requested (near-static).
- ⚠️ Native resolution is low (480p). SR leaves slightly painted edges on the glass.
- ✅ Logo and typography accuracy is guaranteed, because text is never generated: it comes from VFX.

## 7. Gaps and next improvements (in priority order)
1. **GPU tier** (an RTX 4090/5090 or a rented H100). Switch the backend to Wan2.2 TI2V-5B or A14B with Lightning to get native 720p/1080p, 24 fps and real camera motion, with renders about 20× faster.
2. **Product lock:** generate one approved product keyframe (FLUX.1-schnell, or Blender MCP from a 3D model of the real bottle), then use image-to-video for every product shot. Add a depth ControlNet or VACE reference for shape lock.
3. **Better interpolation:** replace FFmpeg `minterpolate` with RIFE 4.x (MIT).
4. **Lip-sync and VO** for spokesperson ads: Kokoro-82M TTS plus LatentSync/MuseTalk (GPU).
5. **Automatic visual QC model:** add a VLM-based frame judge so QC runs without a human or Claude in the loop.
6. **Native vertical:** render 480×832 / 720×1280 instead of cropping the 16:9 master.
