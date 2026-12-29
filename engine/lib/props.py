"""现成模型的摆放：自动归中、底面落地，或落到下面的台面上。

原点统一成“包围盒底面中心”，所以 loc 就是它站的位置。朝向每个模型不一样，先跑 `agentscene3d.py inspect` 看图再定 rz。
"""
import math
import os
import bpy
import numpy as np
from mathutils import Matrix, Vector
from . import core as K

_src = {}


def reset():
    _src.clear()


def _load(name):
    if name in _src:
        return _src[name]
    path = f'{K.MODEL}/{name}/{name}.gltf'
    if not os.path.exists(path):
        raise FileNotFoundError(f'模型没下载：{name}，加进 assets.json')
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    parts = {}
    for o in new:
        if o.type != 'MESH' or not len(o.data.polygons):
            continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)) if o.modifiers else o.data
        parts[o.name] = (me, o.matrix_world.copy())
    for me, _ in parts.values():
        me.use_fake_user = True
    for o in new:
        bpy.data.objects.remove(o)
    for me, _ in parts.values():
        me.use_fake_user = False
    _src[name] = parts
    return parts


def parts(name):
    """部件名 → (最小角, 最大角)，单位米。成套模型（烛台、书、植物）用它挑其中一件。"""
    return {n: _bbox([(me, mw)]) for n, (me, mw) in _load(name).items()}


def _bbox(items):
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for me, mw in items:
        co = np.empty(len(me.vertices) * 3, 'f4')
        me.vertices.foreach_get('co', co)
        w = np.array(mw)
        p = co.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]
        lo, hi = np.minimum(lo, p.min(0)), np.maximum(hi, p.max(0))
    return Vector(lo), Vector(hi)


def put(name, loc, rz=0., scale=1., only=None, skip=None, c=None, tilt=(0, 0), mats=None, drop=False, center=False):
    """摆一个模型，返回部件列表。
    loc=(x, y, z)：底面中心的位置；rz 角度（逆时针）；scale 数或三元组。
    only / skip：按部件名子串挑选或排除。mats={'材质名子串': 新材质} 换料。
    drop=True：从 loc 的 z 往下找支撑面，把它放上去（桌面摆件都用这个，不会悬空或陷进去）。
    center=True：loc 指包围盒中心（挂墙、吊挂的东西用）。"""
    items = [(n, me, mw) for n, (me, mw) in _load(name).items()
             if (not only or any(s in n for s in ([only] if isinstance(only, str) else only)))
             and not (skip and any(s in n for s in ([skip] if isinstance(skip, str) else skip)))]
    if not items:
        raise ValueError(f'{name} 没有匹配的部件，可选：{list(_load(name))}')
    lo, hi = _bbox([(me, mw) for _, me, mw in items])
    pivot = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, (lo.z + hi.z) / 2 if center else lo.z))
    loc = Vector(loc)
    if drop:
        loc.z = floor_under(loc)
    S = Matrix.Diagonal((*((scale,) * 3 if isinstance(scale, (int, float)) else scale), 1))
    R = Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(tilt[0]), 4, 'X') @ Matrix.Rotation(math.radians(tilt[1]), 4, 'Y')
    T = Matrix.Translation(loc) @ R @ S @ Matrix.Translation(-pivot)
    out = []
    for n, me, mw in items:
        if mats:
            me = me.copy()
            for i, m in enumerate(me.materials):
                hit = next((v for k, v in mats.items() if m and k.lower() in m.name.lower()), None)
                if hit:
                    me.materials[i] = hit
        o = bpy.data.objects.new(f'{name}.{n}', me)
        K.link(o, c)
        o.matrix_world = T @ mw
        out.append(o)
    return out


def floor_under(p):
    """p 正下方第一个面的高度。"""
    bpy.context.view_layer.update()
    ok, hit, *_ = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector(p), Vector((0, 0, -1)))
    if not ok:
        raise ValueError(f'{tuple(p)} 下面什么都没有')
    return hit.z
