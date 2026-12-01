# ComfyUI graphs (GPU tier)

Use `backends/remote.py → ComfyUIClient` to run these graphs against a ComfyUI server (`COMFYUI_URL`).

Export graphs from ComfyUI with **Save (API format)**, then swap the literal values for placeholders:
`{{PROMPT}}`, `{{NEGATIVE}}`, `{{SEED}}`, `{{WIDTH}}`, `{{HEIGHT}}`, `{{FRAMES}}`.

Recommended graphs to build on a GPU box:
- `wan22_t2v_a14b_lightning.json`: Wan2.2 A14B fp8 + Lightning 4-step LoRA, 1280×720, 81 frames
- `wan22_i2v_keyframe.json`: product keyframe (FLUX.1-schnell or a Blender render) → video, for exact product shape
- `wan_vace_reference.json`: character/product reference-to-video for consistency

Not tested in this sandbox, because there is no GPU. The client code path is ready.
