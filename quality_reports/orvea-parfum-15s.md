# Quality report — ORVÉA Parfum 15s

Backend: `wan21_t2v_1.3b` · Format: fhd 24fps · Takes rendered: 5 · GPU-free render time: 268.1 min

| Shot | Status | Takes | Sharp | Warp | Flicker | Realism | Anatomy | Motion | Product | Light | Cine | Overall | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| s01 | qc_pass | 1 | 1200.55 | 1.357 | 0.159 | 7.5 | 10 | 6 | 5.5 | 8.5 | 7.5 | 7.5 | Photographic amber glass, strong rim light and refraction. The drop comes from an inner tube rather than sliding down the outer glass, and between f25 and f32 it partly retracts upward (borderline physics). The flacon reads as abstract glass, not the product sheet's rectangular flacon. Acceptable as an abstract opening detail. |
| s02 | qc_pass | 1 | 141.99 | 1.054 | 0.315 | 8.5 | 10 | 8 | 9 | 7.5 | 8 | 8.5 | Convincing high-speed liquid physics: Worthington jet, rebound droplet, concentric ripples with gold backlight. Slightly underexposed, so lift in the grade. f5 has a dark cavity blob that reads fine in motion. No product in shot (N/A). |
| s03 | qc_pass | 1 | 891.23 | 0.818 | 0.065 | 8 | 10 | 6 | 8.5 | 7.5 | 7.5 | 7.92 | Product matches the sheet: rectangular flacon, thick base, amber liquid, black cap, no text. Shape is stable across all frames. The requested orbit came out as near-static with slight parallax. Wet slate and droplets read as real. The background light falls as an oval beam, which looks slightly artificial. The cap sits close to the top edge. |
| s04 | qc_pass | 1 | 671.65 | 2.357 | 0.499 | 7.5 | 10 | 6 | 6 | 8 | 7.5 | 7.5 | Rich photoreal condensation with refraction and gold through-light. A large drip appears at f6 and dissolves by f12 (mild morphing, visible only on close inspection at 0.68x). The image risks reading as a cold beer glass rather than perfume. The lateral track is minimal. |
| s05 | qc_pass | 1 | 1152.47 | 0.658 | 0.286 | 8.5 | 10 | 6.5 | 6.5 | 8.5 | 8 | 8.0 | Convincing hero pack shot: strip-light edges, wet reflective floor, stable geometry within the shot. Cross-shot inconsistency: this flacon is wider with a stepped two-tier cap and visible dip tube, while s03 is slimmer. Text-to-video cannot lock product identity, so use keyframe I2V or a reference adapter on GPU. The push-in is barely perceptible. |

## Final master QC (Quality Inspector)

- Duration 15.000 s, 1920×1080, 24 fps, H.264 High. Loudness −14.5 LUFS integrated, true peak −1.4 dBTP. Passes the online spec.
- **Native generation: 832×480 @ 16 fps.** Delivery resolution comes from Real-ESRGAN 4× SR (blended 70/30 with Lanczos), and 24 fps comes from motion-compensated interpolation. The 4K file is **upscaled, not native**.
- Every visible water event has a synced sound (droplet, splash, riser, shimmer, sub boom). Music is a procedural pad plus a felt-piano motif, royalty-free by construction.
- End card moved to the right third so it does not overlap the centred flacon.

### Defects that remain (reported, not hidden)
1. **Cross-shot product inconsistency**: s03 and s05 show two different flacon designs (s05 is wider, with a stepped cap). Text-only generation cannot lock product identity.
2. **Weak camera motion**: requested orbit, push-in and lateral tracks rendered near-static (a known 1.3B limitation).
3. **SR texture**: glass edges in the hero shot look slightly over-sharpened and "painted" at 1080p.
4. s01 drop partly retracts (borderline physics). s04 has one dissolving drip.

### Verdict
Average shot score **7.9/10**, with every shot passing on the first take (0 retries, 0 `failed_final`). As a 15 s premium perfume spot it reads as **photographic and cinematic**, which meets the "no SVG / slideshow look" bar. Against Kling 3 / Veo 3.1 it is **below** on native resolution, camera-move control and product consistency. Treat it as suitable for social and digital use or a pitch animatic, not as a broadcast hero film. The upgrade path is described in `docs/ai-studio/SETUP_REPORT.md`.
