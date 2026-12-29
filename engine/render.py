"""Render every camera in a packed .blend to render/<camera>.png. Finished images are skipped, so rerun to resume.

blender -b SCENE.blend -P render.py -- [--cams a,b] [--res 2560x1440] [--spp 512] [--out DIR] [--cpu] [--force] [--raw]
"""
import argparse
import json
import os
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lens  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--cams', default='')
ap.add_argument('--res', default='2560x1440')
ap.add_argument('--spp', type=int, default=512)
ap.add_argument('--out', default=os.path.join(HERE, 'render'))
ap.add_argument('--cpu', action='store_true')
ap.add_argument('--force', action='store_true')
ap.add_argument('--raw', action='store_true', help='skip the lens effects')
a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
s = bpy.context.scene
r, c = s.render, s.cycles


def pick_gpu():
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
        except Exception:
            continue
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            return kind
    return None


gpu = None if a.cpu else pick_gpu()
if not gpu and not a.cpu:
    print('ERROR: no GPU found. Update the graphics driver, or add --cpu to render on CPU (slow).', flush=True)
    sys.exit(2)
print('DEVICE', gpu or 'CPU', flush=True)
r.engine = 'CYCLES'
c.device = 'GPU' if gpu else 'CPU'
c.denoising_use_gpu = bool(gpu)
c.samples = a.spp
r.resolution_x, r.resolution_y = map(int, a.res.split('x'))
r.resolution_percentage = 100
r.image_settings.file_format = 'PNG'
r.use_persistent_data = True

cams = {o.name[4:]: o for o in s.objects if o.type == 'CAMERA' and o.name.startswith('CAM_')}
names = [n for n in a.cams.split(',') if n] or list(cams)
unknown = [n for n in names if n not in cams]
if unknown:
    print('ERROR: unknown cameras', unknown, 'available:', list(cams), flush=True)
    sys.exit(2)
out = os.path.abspath(a.out)
os.makedirs(out, exist_ok=True)
for n in names:
    target = os.path.join(out, n + '.png')
    if os.path.exists(target) and not a.force:
        print('SKIP', target, flush=True)
        continue
    s.camera = cams[n]
    s.view_settings.exposure = s.get('base_ev', 0) + cams[n].get('ev', 0)
    r.filepath = os.path.join(out, n + '_part.png')
    t = time.time()
    bpy.ops.render.render(write_still=True)
    if s.get('lens') and not a.raw:
        lens.finish(r.filepath, json.loads(s['lens']), len(cams[n].name))
    os.replace(r.filepath, target)
    print(f'RENDERED {target} {time.time() - t:.1f}s', flush=True)
print('DONE', flush=True)
