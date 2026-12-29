"""室外街景通用件：落水管、招牌、电线、木电杆、公园长椅、枯树、冰凌、雪檐、铁锹。"""
import math
import random
import numpy as np
from mathutils import Vector
from . import arch as A, core as K


def downpipe(w, s, top, mat, c=None, r=.055, low=.35, out=.13):
    """贴墙落水管：顶上漏斗、每隔两米一道箍、底下往外撇。w 是 arch.Wall。"""
    p = lambda z, d: w.at(s, z, d)
    K.tube('downpipe', [p(top, .32), p(top - .12, .3), p(top - .45, out), p(top - .7, out), p(low + .35, out), p(low + .12, out + .02), p(low - .05, out + .2)], r, mat, c, res=12, sub=3)
    K.lathe('downpipe_funnel', [(r, 0), (r, .06), (r * 2.4, .24), (r * 2.4, .27), (r * 2.2, .27), (0, .1)], 16, mat, c, loc=p(top - .02, .32))
    for k in range(int((top - low - 1) / 2.1) + 1):
        w.box('downpipe_clip', s, low + .6 + k * 2.1, out - .03, (r * 2.7, .15, .035), mat=mat, c=c, bev=.004)


def signboard(w, s, z, size, mat, frame, c=None, d=.09, tilt=0.):
    """招牌：mat 用 M.picture（整张图），四周薄框，背后有支架，略微歪一点。"""
    b = w.box('sign', s, z, d, (size[0], .035, size[1]), mat=mat, c=c, bev=0)
    K.uv_planar(b, 'Y', (1, 0, 0, 1))                     # 墙的局部 x 从外面看是反的
    parts = [b]
    for ds, dz, q in ((-size[0] / 2, 0, (.045, .06, size[1] + .045)), (size[0] / 2, 0, (.045, .06, size[1] + .045)), (0, -size[1] / 2, (size[0], .06, .045)), (0, size[1] / 2, (size[0], .06, .045))):
        parts.append(w.box('sign_frame', s + ds, z + dz, d, q, mat=frame, c=c, bev=.005))
    for o in parts:
        o.rotation_euler.y += tilt
    for k in (-.3, .3):
        w.box('sign_stay', s + k * size[0], z, d / 2, (.03, d, .03), mat=frame, c=c, bev=0)


def wires(pairs, mat, c=None, seed=0, r=(.006, .014)):
    """几对端点之间各拉一根下垂的线，粗细、松紧都不一样。"""
    rng = random.Random(seed)
    for a, b in pairs:
        L = (Vector(a) - Vector(b)).length
        K.tube('wire', K.catenary(a, b, L * rng.uniform(.012, .035), 18), rng.uniform(*r), mat, c, res=5, smooth=False)


def pole(x, y, h, wood, metal, c=None, seed=0, rz=0.):
    """木电杆，略歪，两道横担带瓷瓶。返回挂线点（世界坐标）。"""
    rng = random.Random(seed)
    lean = Vector((rng.uniform(-.02, .02), rng.uniform(-.02, .02), 1)).normalized()
    foot = Vector((x, y, 0))
    K.tube('pole', [foot - lean * .2, foot + lean * h * .5, foot + lean * h], [.14, .12, .095], wood, c, res=14, smooth=False)
    u, hooks = Vector((math.cos(rz), math.sin(rz), 0)), []
    for dz, half in ((.35, .85), (.95, .6)):
        q = foot + lean * (h - dz)
        K.box('crossarm', (half * 2, .09, .11), q + Vector((-u.y, u.x, 0)) * .12, (rng.uniform(-.03, .03), rng.uniform(-.03, .03), rz), wood, c, bev=.01)
        for k in (-1, -.45, .45, 1):
            p = q + u * half * k * .93 + Vector((-u.y, u.x, 0)) * .12
            K.lathe('insulator', [(.012, .05), (.012, .1), (.04, .11), (.045, .14), (.028, .16), (.034, .2), (0, .22)], 12, metal, c, loc=p)
            hooks.append(p + Vector((0, 0, .17)))
    return hooks


def park_bench(L, wood, iron, c=None):
    """铸铁脚木条长椅，坐的人脸朝 -Y，原点在地面中心。返回并好的一个物体，用 K.dup 摆。"""
    parts = []
    for i, (y, z) in enumerate(((-.23, .44), (-.13, .435), (-.03, .43), (.07, .43), (.16, .44))):
        parts.append(K.box('slat', (L, .082, .034), (0, y, z), (.0, 0, .004 * (i % 2)), wood, c, bev=.006, swap=True))
    for i in range(4):
        t = i / 3
        parts.append(K.box('slat', (L, .034, .078), (0, .235 + .1 * t, .54 + .34 * t), (-.27, 0, 0), wood, c, bev=.006, swap=True))
    for x in (-L / 2 + .14, L / 2 - .14) + ((0,) if L > 1.9 else ()):
        path = lambda q: [Vector((x, y, z)) for y, z in q]
        parts.append(K.tube('leg', path([(-.3, .015), (-.27, .06), (-.24, .25), (-.26, .4), (-.22, .415), (0, .405), (.18, .415), (.25, .55), (.36, .92)]), .019, iron, c, res=8))
        parts.append(K.tube('leg', path([(.17, .41), (.2, .25), (.27, .08), (.34, .015)]), .019, iron, c, res=8))
        parts.append(K.tube('scroll', path([(-.245, .3), (-.1, .2), (.05, .22), (.19, .3)]), .012, iron, c, res=6))
        parts.append(K.tube('arm', path([(-.25, .42), (-.29, .55), (-.27, .64), (-.1, .665), (.1, .65), (.29, .7)]), .016, iron, c, res=8))
    return K.join(parts, 'park_bench')


def bare_tree(h, mat, c=None, seed=0, levels=4, spread=1.):
    """落叶后的树：主干分叉、枝越细越往上翘。一棵一个网格（三四万面），造两三种后用 K.dup。"""
    rng = random.Random(seed)
    V, F, sides = [], [], (10, 7, 5, 3, 3)

    def limb(p, d, L, r, lv):
        n, k = (9, 6, 5, 4, 3)[lv], sides[lv]
        pts, rad, seg = [p.copy()], [r], L / n
        for i in range(n):
            wob = (.07, .2, .28, .34, .4)[lv]
            d = (d + Vector([rng.gauss(0, wob) for _ in range(3)]) + Vector((0, 0, (.1, .09, .1, .06, .02)[lv]))).normalized()
            p = p + d * seg
            pts.append(p.copy())
            rad.append(max(.0035, r * (1 - .72 * (i + 1) / n)))
        base = len(V)
        for i, q in enumerate(pts):
            t = (pts[min(i + 1, n)] - pts[max(i - 1, 0)]).normalized()
            a = t.cross(Vector((.3, 1, .1))).normalized()
            b = t.cross(a)
            flare = 1 + (.7 * max(0, 1 - i) if lv == 0 else 0)
            V.extend(q + (a * math.cos(2 * math.pi * j / k) + b * math.sin(2 * math.pi * j / k)) * rad[i] * flare for j in range(k))
            if i:
                F.extend((base + (i - 1) * k + j, base + (i - 1) * k + (j + 1) % k, base + i * k + (j + 1) % k, base + i * k + j) for j in range(k))
        if lv >= levels:
            return
        kids = (11, 7, 6, 5)[lv]
        turn = rng.uniform(0, 6.28)
        for j in range(kids):
            f = (.3 if lv == 0 else .22) + (.7 if lv == 0 else .76) * (j + rng.uniform(.1, .9)) / kids
            x = f * n
            i = min(n - 1, int(x))
            q = pts[i].lerp(pts[i + 1], x - i)
            t = (pts[i + 1] - pts[i]).normalized()
            a = t.cross(Vector((.3, 1, .1))).normalized()
            turn += 2.4
            out = a * math.cos(turn) + t.cross(a) * math.sin(turn)
            tilt = rng.uniform(.55, .95) * spread
            limb(q, (t * math.cos(tilt) + out * math.sin(tilt)).normalized(), L * (.62, .52, .5, .5)[lv] * (1.12 - .55 * f) * rng.uniform(.75, 1.15), max(.004, (rad[i] * .62)), lv + 1)
    limb(Vector((0, 0, -.1)), Vector((rng.uniform(-.06, .06), rng.uniform(-.06, .06), 1)), h * .8, h * .02, 0)
    ob = K.mesh_obj('bare_tree', V, F, mat, c, True)
    return ob


def icicles(a, b, mat, c=None, seed=0, n=30, long=.45):
    """檐口两点之间挂一排冰凌，长短成簇。"""
    rng, a, b, parts = random.Random(seed), Vector(a), Vector(b), []
    for _ in range(n):
        t = rng.random()
        L = long * (.15 + .85 * abs(math.sin(t * 19 + seed)) * rng.random())
        p, r = a.lerp(b, t), .008 + L * .035
        parts.append(K.lathe('icicle', [(0, -L), (r * .35, -L * .7), (r * .75, -L * .3), (r, 0), (0, .01)], 7, mat, c, loc=p, wobble=.25, seed=t * 50))
    return K.join(parts, 'icicles')


def cap(w, s, z, d, size, mat, c=None, seed=0):
    """窗台、线脚上的一条积雪：不平、边不直。"""
    n = max(3, min(14, int(size[0] / .25)))
    return w.box('snow_cap', s, z, d, size, mat=mat, c=c, bev=min(size) * .42, seg=3, cuts=n, wobble=min(size) * .45, seed=seed)


def lump(L, W, thick, mat, c=None, seed=0, loc=(0, 0, 0), rz=0.):
    """落在平面上的一摊雪：边缘不规则、薄到没有，中间鼓。长椅、车顶、台阶上用它，别用倒角方块。"""
    n = K.noise.noise

    def fn(u, v):
        x, y = u * 2 - 1, v * 2 - 1
        q = 1 + .22 * n(K.Vector((x * 1.6, y * 1.6, seed))) + .1 * n(K.Vector((x * 5, y * 5, seed)))
        r = (abs(x) ** 3.2 + abs(y) ** 3.2) ** (1 / 3.2) / q
        k = min(1, 1 / max(r, 1e-6))                             # 多出来的网格收到边线上，不留裙边
        return x * k * L / 2, y * k * W / 2, thick * (max(0, 1 - r ** 3) ** .5 * (.9 + .3 * n(K.Vector((x * 2.2, y * 1.2, seed + 9)))) - .12)
    o = K.grid('snow_lump', L, W, 30, 18, mat, c, fn, tile=2.5)
    return K.place(o, loc, (0, 0, rz)) or o


def shovel(loc, rz, lean, wood, metal, c=None):
    """木柄雪锹，锹头在 loc，柄往 rz 方向倒 lean 弧度。"""
    d = Vector((math.cos(rz) * math.sin(lean), math.sin(rz) * math.sin(lean), math.cos(lean)))
    p = Vector(loc)
    K.tube('shovel_handle', [p + d * .1, p + d * 1.35], .016, wood, c, smooth=False, res=10)
    q = d.to_track_quat('Z', 'Y').to_euler()
    K.box('shovel_blade', (.36, .025, .36), p + d * .16, q, metal, c, bev=.008)
