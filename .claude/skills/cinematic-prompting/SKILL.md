---
name: cinematic-prompting
description: Write model-ready cinematic video prompts (Wan 2.x, HunyuanVideo, LTX, Kling, Veo, Runway) from a shot's camera/lighting/action fields. Use when filling the prompt field of shots.json or rewriting a prompt after a QC failure.
---

# Cinematic prompt engineering

## Structure (60–120 words, English, concrete nouns, no abstract adjectives stacking)
1. **Shot & lens** — "Extreme macro close-up, 100mm macro lens, f/2.8"
2. **Hero subject** — paste the product/character fragment verbatim from `products/<id>.json` / `characters/<id>.json`.
3. **Action with physics** — cause → effect, slow, continuous: "a single water droplet slides down the curved glass, gathering smaller beads, leaving a thin wet trail".
4. **Environment** — background tone/material: "seamless black velvet background, glossy black acrylic floor with soft reflection".
5. **Lighting** — key/rim/practicals, colour temperature, haze: "warm amber rim light from behind, cool soft key from left, light haze, volumetric beams".
6. **Camera move** — one move, with speed: "the camera slowly pushes in", "slow 30-degree orbit to the right", "locked-off static camera".
7. **Texture cues** — "visible condensation micro-droplets, caustic reflections, refraction through thick glass".
8. **Film look** — "photorealistic luxury perfume commercial, shot on ARRI Alexa 65, shallow depth of field, cinematic color grading, high detail".

## Do
- One subject, one action, one camera move per shot.
- Physical words for liquids: viscosity, surface tension, crown splash, meniscus, ripples, caustics.
- Keep the same lighting sentence across a sequence for continuity.

## Don't
- Text, logos, brand names on product (add in VFX).
- Hands manipulating small objects unless the backend is ≥14B and QC budget allows.
- Contradictions ("static camera" + "orbit").
- More than ~120 words on Wan (umT5 handles 512 tokens but focus dilutes).

## Negative prompt
Start from `config.DEFAULT_NEGATIVE`; add the specific failure seen in QC ("second bottle", "bottle melting", "cartoon water").

## After a QC failure
1. Same prompt, new seed (cheap).
2. Remove the hardest element of the action.
3. Tighter framing (macro hides geometry errors) or slower motion.
