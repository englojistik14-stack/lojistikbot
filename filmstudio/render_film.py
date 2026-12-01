"""Kullanım: .venv/bin/python render_film.py <sahne.py> <kalite> <kare_klasörü> [--only 1,300] [--samples N] [--res WxH]"""
import runpy, sys, time
sys.path.insert(0, '.')
from filmstudio import core
scene, q, out = sys.argv[1], sys.argv[2], sys.argv[3]
mod = runpy.run_path(scene, run_name='scene')
spec = core.RenderSpec(quality=q, frames=mod['FRAMES'], out_dir=out)
mod['build'](spec)
import bpy
s = bpy.context.scene
if '--samples' in sys.argv: s.cycles.samples = int(sys.argv[sys.argv.index('--samples') + 1])
if '--res' in sys.argv:
    w, h = sys.argv[sys.argv.index('--res') + 1].split('x'); s.render.resolution_x, s.render.resolution_y = int(w), int(h)
only = [int(x) for x in sys.argv[sys.argv.index('--only') + 1].split(',')] if '--only' in sys.argv else None
if '--step' in sys.argv:
    st = int(sys.argv[sys.argv.index('--step') + 1]); import os
    only = [f for f in range(1, mod['FRAMES'] + 1, st) if not os.path.exists(os.path.join(out, f'f{f:04d}.png'))]
t = time.time(); core.render_frames(spec, only=only); print('TOTAL', round(time.time() - t, 1), flush=True)
