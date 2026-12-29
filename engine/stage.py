"""在 Blender 里跑：搭场景、出预览、打包、看模型。由 ../agentscene3d.py 调用，不用直接执行。

场景目录：scene.json（光、机位、曝光、模块顺序）、mod_*.py（每个有 build()）、assets.json、DESIGN.md。
"""
import argparse
import importlib
import json
import math
import os
import sys
import time
import traceback
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lens  # noqa: E402
from lib import arch as A, core as K, light as LT, mat as M, props as P, street as S  # noqa: E402,F401


def say(*a):
    print(*a, flush=True)


def clear():
    for group in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
        for x in list(group):
            group.remove(x)
    M.reset()
    P.reset()


def build(folder, cfg, only):
    clear()
    os.environ['AGENTSCENE3D_DIR'] = folder.as_posix()
    LT.setup(cfg['light'])
    LT.fills(cfg['light'])
    for p in cfg['light'].get('portals', []):
        LT.portal(*p)
    sys.path.insert(0, str(folder))
    bad = 0
    for name in cfg['mods']:
        if only and name not in only:
            continue
        t, n = time.time(), len(bpy.data.objects)
        try:
            importlib.import_module('mod_' + name).build()
            say(f'BUILD {name} {time.time() - t:.1f}s {len(bpy.data.objects) - n} objects')
        except Exception:
            bad += 1
            say('ERROR in module', name)
            traceback.print_exc()
    K.flatten()
    return bad


def cameras(cfg):
    made = []
    for c in cfg['cams']:
        d = bpy.data.cameras.new(c['name'])
        d.sensor_width, d.clip_start, d.clip_end = 36, .02, 3000
        d.lens = c.get('lens', 28)
        o = bpy.data.objects.new('CAM_' + c['name'], d)
        K.link(o)
        p, look = K.Vector(c['p']), K.Vector(c['look'])
        if c.get('level'):
            # 建筑摄影的移轴：镜头保持水平，竖线不倾斜，靠平移画面取景
            flat = K.Vector((look.x, look.y, p.z))
            d.shift_y = (look.z - p.z) / (flat - p).length * d.lens / d.sensor_width
            aim = flat
        else:
            aim = look
        o.location, o.rotation_euler = p, (aim - p).to_track_quat('-Z', 'Y').to_euler()
        if c.get('fstop'):
            d.dof.use_dof = True
            d.dof.aperture_fstop = c['fstop']
            d.dof.focus_distance = c.get('focus') or (look - p).length
        o['ev'] = float(c.get('ev', 0))
        made.append(o)
    bpy.context.scene.camera = made[0]
    return made


def settings(cfg, res, spp):
    s = bpy.context.scene
    r, c, v = s.render, s.cycles, s.view_settings
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y = res
    r.resolution_percentage = 100
    c.device, c.samples = 'CPU', spp
    c.use_adaptive_sampling, c.adaptive_threshold = True, .02
    c.use_denoising, c.denoiser, c.denoising_use_gpu = True, 'OPENIMAGEDENOISE', False
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 10, 6, 4
    c.transmission_bounces, c.transparent_max_bounces = 8, 24
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect, c.blur_glossy = 8, .5
    v.view_transform = 'AgX'
    v.look = cfg.get('look', 'AgX - Medium High Contrast')
    v.exposure = cfg.get('exposure', 0)
    if cfg.get('wb'):                  # 白平衡色温：画面偏黄就调低（如 5200），偏蓝调高
        v.use_white_balance, v.white_balance_temperature = True, cfg['wb']
    s['base_ev'] = float(cfg.get('exposure', 0))
    k = cfg.get('lens', {})
    s['lens'] = '' if k is False else json.dumps(k)


def shoot(cam, path):
    s = bpy.context.scene
    s.camera = cam
    s.view_settings.exposure = s['base_ev'] + cam.get('ev', 0)
    s.render.image_settings.file_format = 'PNG'
    s.render.filepath = str(path)
    t = time.time()
    bpy.ops.render.render(write_still=True)
    if s.get('lens') and cam.name.startswith('CAM_'):
        lens.finish(path, json.loads(s['lens']), len(cam.name))
    say(f'SHOT {path} {time.time() - t:.1f}s')


def check():
    """能自动查的毛病：缺贴图、空网格、没材质、物体之间明显重叠的重复件。"""
    bad = []
    for im in bpy.data.images:
        if im.source == 'FILE' and im.users and not im.packed_file and not os.path.exists(bpy.path.abspath(im.filepath)):
            bad.append('missing image ' + im.filepath)
    seen, tris = {}, 0
    for o in bpy.context.scene.objects:
        if o.type != 'MESH':
            continue
        if not len(o.data.polygons):
            bad.append('empty mesh ' + o.name)
            continue
        if not any(o.data.materials):
            bad.append('no material ' + o.name)
        tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
        key = (o.data.name, *(round(x, 3) for row in o.matrix_world for x in row))
        if key in seen:
            bad.append(f'duplicate in place {o.name} = {seen[key]}')
        seen[key] = o.name
    for b in bad:
        say('PROBLEM', b)
    say(f'CHECK {len(bad)} problems, {len(bpy.context.scene.objects)} objects, {tris / 1e6:.2f}M triangles')
    return len(bad)


def top_view(folder, res, cut):
    """正投影俯视图：从 cut 高度往下切，查布局、间距、穿插。"""
    lo, hi = K.Vector((1e9, 1e9, 0)), K.Vector((-1e9, -1e9, 0))
    for o in bpy.context.scene.objects:
        if o.type == 'MESH' and not o.get('far'):
            for q in o.bound_box:
                w = o.matrix_world @ K.Vector(q)
                lo.x, lo.y, hi.x, hi.y = min(lo.x, w.x), min(lo.y, w.y), max(hi.x, w.x), max(hi.y, w.y)
    d = bpy.data.cameras.new('TOP')
    d.type, d.clip_start, d.clip_end = 'ORTHO', .01, 500
    d.ortho_scale = max(hi.x - lo.x, (hi.y - lo.y) * res[0] / res[1]) * 1.04
    o = K.link(bpy.data.objects.new('TOP', d))
    o.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, cut)
    lamp = LT.lamp('TOPLIGHT', (o.location.x, o.location.y, cut - .02), 40 * d.ortho_scale, (1, 1, 1), kind='AREA', look=(o.location.x, o.location.y, 0), sx=d.ortho_scale, sy=d.ortho_scale)
    lamp.visible_camera = False
    shoot(o, folder / 'preview' / 'top.png')
    bpy.data.objects.remove(o)
    bpy.data.objects.remove(lamp)


def inspect(names, out):
    """把模型排成网格渲一张图：都是 rz=0，镜头站在 -Y 一侧稍高处。脸朝镜头 = 模型正面是 -Y。"""
    clear()
    LT.setup(dict(sky=dict(top=(.9, .95, 1), low=(1, 1, 1), see=1., fill=.8), sun=(200, 50, 2.5, (1, 1, 1), 3)))
    floor, ink = M.plain('floor', .35, .8), M.plain('ink', .01, .8)
    cols, cell = 6, 2.6
    for i, n in enumerate(names):
        x, y = i % cols * cell, -(i // cols) * cell * 1.15
        try:
            b = P.parts(n)
            lo = K.Vector([min(v[0][k] for v in b.values()) for k in range(3)])
            hi = K.Vector([max(v[1][k] for v in b.values()) for k in range(3)])
            size = hi - lo
            P.put(n, (x, y, 0), scale=min(1., 2. / max(size)))
            say(f'MODEL {n} size {size.x:.2f} x {size.y:.2f} x {size.z:.2f} m')
            for k, (a, z) in (b.items() if len(b) > 1 else ()):
                say(f'   part {k}: {z.x - a.x:.2f} x {z.y - a.y:.2f} x {z.z - a.z:.2f} at x {(a.x + z.x) / 2:.2f} y {(a.y + z.y) / 2:.2f} z {a.z:.2f}')
        except Exception as e:
            say('ERROR', n, e)
        t = bpy.data.curves.new(n, 'FONT')
        t.body, t.size, t.align_x = n, .17, 'CENTER'
        t.materials.append(ink)
        o = K.link(bpy.data.objects.new('label', t))
        o.location = (x, y - 1.15, .01)
    rows = -(-len(names) // cols)
    K.box('floor', (400, 400, .1), (0, 0, -.05), mat=floor, bev=0)
    mid = ((cols - 1) * cell / 2, -(rows - 1) * cell * 1.15 / 2, .3)
    d = bpy.data.cameras.new('INSPECT')
    d.type, d.ortho_scale = 'ORTHO', cols * cell
    o = K.link(bpy.data.objects.new('INSPECT', d))
    o.location = K.Vector(mid) + K.Vector((0, -30, 30))
    o.rotation_euler = (K.Vector(mid) - o.location).to_track_quat('-Z', 'Y').to_euler()
    settings(dict(look='None'), (1600, int(1600 * (rows * cell * 1.15 * .72 + 1.2) / (cols * cell))), 24)
    shoot(o, out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['preview', 'pack', 'inspect'])
    ap.add_argument('folder')
    ap.add_argument('--cams', default='')
    ap.add_argument('--mods', default='')
    ap.add_argument('--res', default='960x540')
    ap.add_argument('--spp', type=int, default=48)
    ap.add_argument('--clay', action='store_true')
    ap.add_argument('--top', type=float, default=0)
    ap.add_argument('--models', default='')
    a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
    folder = Path(a.folder).resolve()
    (folder / 'preview').mkdir(exist_ok=True)
    res = tuple(map(int, a.res.split('x')))
    if a.mode == 'inspect':
        names = [n for n in a.models.split(',') if n] or list(json.loads((folder / 'assets.json').read_text('utf-8')).get('model', {}))
        return inspect(names, folder / 'preview' / 'inspect.png')
    cfg = json.loads((folder / 'scene.json').read_text('utf-8'))
    bad = build(folder, cfg, [m for m in a.mods.split(',') if m])
    cams = cameras(cfg)
    bad += check()
    settings(cfg, res, a.spp)
    if a.clay:
        clay = M.plain('CLAY', .55, .9)
        for o in bpy.context.scene.objects:
            if o.type in ('MESH', 'CURVES'):
                for i, m in enumerate(o.data.materials):
                    if m and not m.name.startswith(('GL_', 'SH_')):
                        o.data.materials[i] = clay
        for m in bpy.data.materials:                 # 窗帘、灯罩去掉颜色，保留透光
            if m.name.startswith('SH_') and m.use_nodes:
                base = m.node_tree.nodes['Principled BSDF'].inputs['Base Color']
                for link in list(base.links):
                    m.node_tree.links.remove(link)
                base.default_value = (.55, .55, .55, 1)
    M.render_fix()
    if a.mode == 'pack':
        if bad:
            say('ERROR not packing: fix the problems above first')
            sys.exit(4)
        settings(cfg, (2560, 1440), 512)
        for block in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
            for x in [x for x in block if not x.users]:
                block.remove(x)
        bpy.ops.file.pack_all()
        target = folder / 'out' / (cfg['name'] + '.blend')
        target.parent.mkdir(exist_ok=True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
        return say(f'PACKED {target} {target.stat().st_size / 1e6:.0f} MB')
    if a.top:
        top_view(folder, res, a.top)
    wanted = [n for n in a.cams.split(',') if n]
    for o in cams:
        if wanted != ['none'] and (not wanted or o.name[4:] in wanted):
            shoot(o, folder / 'preview' / (o.name[4:] + '.png'))
    if bad:
        sys.exit(4)


main()
