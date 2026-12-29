"""中式园林与植物：小青瓦屋面、起翘屋角、漏窗挂落、太湖石、水面、树竹蕉草。
大量重复的东西都攒成一个网格（每片瓦、每片叶是一个“岛”，用 varied() 按岛变色），不要一片一个物体。"""
import math
import bpy
import bmesh
import numpy as np
from mathutils.geometry import tessellate_polygon
from . import core as K, mat as M

Z = np.array([0, 0, 1.])


# ---------- 批量网格 ----------
class Bag:
    """攒顶点和面，最后一次出网格。add(V, F)：V 是 Nx3，F 是 Mx3 或 Mx4 的整数阵。"""

    def __init__(self):
        self.V, self.F, self.U, self.n = [], [], [], 0

    def add(self, V, F, U=None):
        V = np.asarray(V, 'f8').reshape(-1, 3)
        self.V.append(V)
        self.F.append(np.asarray(F, 'i8') + self.n)
        self.U.append(np.zeros((len(V), 2)) if U is None else np.asarray(U, 'f8').reshape(-1, 2))
        self.n += len(V)

    def make(self, name, mat, c=None, smooth=False, uv=False):
        """uv=False 按米投影贴图；True 用 add 时给的坐标。"""
        if not self.n:
            return None
        V = np.vstack(self.V).astype('f4')
        idx = np.concatenate([f.ravel() for f in self.F]).astype('i4')
        tot = np.concatenate([np.full(len(f), f.shape[1]) for f in self.F])
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(V))
        me.vertices.foreach_set('co', V.ravel())
        me.loops.add(len(idx))
        me.loops.foreach_set('vertex_index', idx)
        me.polygons.add(len(tot))
        me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(tot)[:-1]].astype('i4'))
        me.materials.append(mat)
        me.update(calc_edges=True)
        ob = bpy.data.objects.new(name, me)
        if uv:
            me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.vstack(self.U)[idx].astype('f4').ravel())
        else:
            K.ubox(ob)
        me.shade_smooth() if smooth else me.shade_flat()               # 5.x 的新网格默认是平滑的
        if smooth == 'edge':                                          # 平滑，但 40 度以上的折角保持硬边
            me.set_sharp_from_angle(angle=.7)
        return K.link(ob, c)


def unit(v):
    v = np.asarray(v, 'f8')
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def grid_faces(rows, cols, ring=False):
    i, j = np.mgrid[0:rows - 1, 0:cols if ring else cols - 1]
    i, j, k = i.ravel(), j.ravel(), (j.ravel() + 1) % cols
    return np.stack([i * cols + j, i * cols + k, (i + 1) * cols + k, (i + 1) * cols + j], 1)


def ribbon(bag, path, w, h, taper=None):
    """沿路径扫一根矩形截面的条（椽子、连檐、屋脊、石条），始终竖直朝上。w、h 可以每点一个。"""
    P = np.asarray(path, 'f8')
    n = len(P)
    w, h = np.broadcast_to(np.asarray(w, 'f8'), n).copy(), np.broadcast_to(np.asarray(h, 'f8'), n).copy()
    if taper:
        w *= np.linspace(1, taper, n)
        h *= np.linspace(1, taper, n)
    T = unit(np.gradient(P, axis=0))
    S = np.cross(T, Z)
    S[np.linalg.norm(S, axis=1) < 1e-3] = (1, 0, 0)
    S = unit(S)
    N = np.cross(S, T)
    a, b = S * w[:, None] / 2, N * h[:, None] / 2
    V = np.stack([P - a - b, P + a - b, P + a + b, P - a + b], 1).reshape(-1, 3)
    bag.add(V, np.vstack([grid_faces(n, 4, True), [[3, 2, 1, 0]], [[n * 4 - 4, n * 4 - 3, n * 4 - 2, n * 4 - 1]]]))


def bars(bag, segs, frame, w=.022, d=.045, seed=0):
    """漏窗、挂落、栏杆的细条。segs=[((s,z),(s,z)),...]；frame=(原点, 横向, 法向) 决定立在哪个面。"""
    o, ax, nn = (np.asarray(v, 'f8') for v in frame)
    rng = np.random.default_rng(seed)
    for (a, b) in segs:
        a, b = np.array(a, 'f8'), np.array(b, 'f8')
        L = np.linalg.norm(b - a)
        if L < 1e-3:
            continue
        t = (b - a) / L
        q, e = np.array([-t[1], t[0]]) * w / 2, t * w * .45
        dd = d / 2 * (1 + rng.uniform(-.06, .06))              # 深度略有不同，交叉处不会共面
        c2 = np.array([a - e - q, b + e - q, b + e + q, a - e + q])
        P = o + c2[:, :1] * ax + c2[:, 1:] * Z
        bag.add(np.vstack([P + nn * dd, P - nn * dd]), [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]])


# ---------- 材质 ----------
def varied(m, value=.18, hue=.0, sat=.0):
    """按“岛”随机改明度、色相：每片瓦、每块砖、每片叶都不一样。加在 aged 之前。"""
    if m.get('varied'):
        return m
    m['varied'] = 1
    t, s = m.node_tree, m.node_tree.nodes['Principled BSDF'].inputs['Base Color']
    N, L = t.nodes.new, t.links.new
    geo, wn, sep, hs = N('ShaderNodeNewGeometry'), N('ShaderNodeTexWhiteNoise'), N('ShaderNodeSeparateColor'), N('ShaderNodeHueSaturation')
    wn.noise_dimensions = '1D'
    L(geo.outputs['Random Per Island'], wn.inputs['W'])
    L(wn.outputs['Color'], sep.inputs[0])
    for ch, key, mid, amp in ((0, 'Value', 1., value), (1, 'Hue', .5, hue), (2, 'Saturation', 1., sat)):
        r = N('ShaderNodeMapRange')
        L(sep.outputs[ch], r.inputs[0])
        r.inputs[3].default_value, r.inputs[4].default_value = mid - amp, mid + amp
        L(r.outputs[0], hs.inputs[key])
    if s.links:
        L(s.links[0].from_socket, hs.inputs['Color'])
    else:
        hs.inputs['Color'].default_value = s.default_value
    L(hs.outputs[0], s)
    return m


def leaf(name, colors, through=.42, rough=.42):
    """叶子：每片从 colors（色号列表，越靠前越多）里随机取色，透光。"""
    assert name.startswith('LF_')
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = M.plain(name, M.hexc(colors[0]), rough)
    t, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
    geo, rp = t.nodes.new('ShaderNodeNewGeometry'), t.nodes.new('ShaderNodeValToRGB')
    e = rp.color_ramp.elements
    at = np.linspace(0, 1, len(colors)) ** .8
    for i, h in enumerate(colors):
        x = e[i] if i < 2 else e.new(at[i])
        x.position, x.color = at[i], (*M.hexc(h), 1)
    t.links.new(geo.outputs['Random Per Island'], rp.inputs[0])
    t.links.new(rp.outputs[0], b.inputs['Base Color'])
    m['through'] = through
    return m


def boxmap(m, blend=.35, nor=.7):
    """石头这类不规则体：贴图改成三向投影，看不见接缝。在 aged 之前调用。"""
    t = m.node_tree
    co, mp = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / m['tile'],) * 3
    t.links.new(co.outputs['Object'], mp.inputs[0])
    for n in t.nodes:
        if n.type == 'TEX_IMAGE' and not n.inputs[0].links:
            n.projection, n.projection_blend = 'BOX', blend
            t.links.new(mp.outputs[0], n.inputs[0])
        if n.type == 'NORMAL_MAP':
            n.inputs['Strength'].default_value = nor
    return m


def water(name, deep='#0d1a12', ripple=.0016, film=.35):
    """池水：暗绿不透明底 + 菲涅耳倒影。ripple 是波纹高度（米），一片有风一片没风；film 是水面灰膜。"""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = M.plain(name, M.hexc(deep), .015)
    t, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
    N, L = t.nodes.new, t.links.new
    b.inputs['IOR'].default_value = 1.33
    geo = N('ShaderNodeNewGeometry')

    def noise(sx, sy, detail=2.):
        mp, n = N('ShaderNodeMapping'), N('ShaderNodeTexNoise')
        mp.inputs['Scale'].default_value = (sx, sy, 1)
        mp.inputs['Rotation'].default_value = (0, 0, .35)
        L(geo.outputs['Position'], mp.inputs[0])
        L(mp.outputs[0], n.inputs['Vector'])
        n.inputs['Scale'].default_value, n.inputs['Detail'].default_value = 1., detail
        return n.outputs[0]

    def ramp(x, a, c, lo=0., hi=1.):
        n = N('ShaderNodeMapRange')
        n.interpolation_type = 'SMOOTHSTEP'
        L(x, n.inputs[0])
        for i, v in enumerate((a, c, lo, hi)):
            n.inputs[i + 1].default_value = v
        return n.outputs[0]
    wind = ramp(noise(.22, .3), .4, .62, .22, 1.)
    out = None
    for sx, sy, amp in ((1.3, 2.6, 2.2), (5., 9., 1.)):
        bp = N('ShaderNodeBump')
        bp.inputs['Distance'].default_value = ripple * amp
        L(noise(sx, sy), bp.inputs['Height'])
        L(wind, bp.inputs['Strength'])
        if out:
            L(out, bp.inputs['Normal'])
        out = bp.outputs[0]
    L(out, b.inputs['Normal'])
    if film:
        dust = ramp(noise(.7, .5, 7.), .56, .74, 0., film)
        x = N('ShaderNodeMix')
        x.data_type = 'RGBA'
        x.inputs[6].default_value = (*M.hexc(deep), 1)
        x.inputs[7].default_value = (*M.hexc('#4a4f3a'), 1)
        L(dust, x.inputs[0])
        L(x.outputs[2], b.inputs['Base Color'])
        L(ramp(dust, 0., 1., .012, .2), b.inputs['Roughness'])
    return m


def painted(name, diff, height, tile, rough=.7, depth=.006):
    """自己画的可平铺图 + 自己画的高度图（花街铺地、砖雕）。"""
    m = M.picture(name, diff, rough, tile)
    t, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
    if not b.inputs['Normal'].links:
        im, bp = t.nodes.new('ShaderNodeTexImage'), t.nodes.new('ShaderNodeBump')
        im.image = bpy.data.images.load(height, check_existing=True)
        im.image.colorspace_settings.name = 'Non-Color'
        bp.inputs['Distance'].default_value = depth
        t.links.new(im.outputs[0], bp.inputs['Height'])
        t.links.new(bp.outputs[0], b.inputs['Normal'])
    return m


# ---------- 小青瓦屋面 ----------
def _course(bag, P, side, half, rise, seg, step, lift, rng, sink=0.):
    """一垄瓦：沿 P（檐口到屋脊）一片压一片。rise>0 盖瓦，<0 底瓦。"""
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(1, int(L[-1] / step))
    at = np.linspace(0, L[-1], n + 1)
    Q = np.stack([np.interp(at, L, P[:, i]) for i in range(3)], 1)
    T = unit(Q[1:] - Q[:-1])
    N = unit(np.cross(side, T))
    N *= np.sign(N[:, 2:3])
    a = np.linspace(-1, 1, seg + 1)
    x, y = a * half, rise * (np.sqrt(np.clip(1 - a * a * .92, 0, 1)) if rise > 0 else 1 - a * a)
    jx, jz = rng.normal(0, half * .05, n)[:, None, None], np.abs(rng.normal(0, .0035, n))[:, None, None]
    tw = rng.normal(0, .02, n)[:, None, None]                    # 每片略歪
    lo, hi = Q[:-1][:, None], (Q[1:] + T * step * .25)[:, None]
    S, Nn, xx, yy = side[None, None], N[:, None], x[None, :, None], y[None, :, None] - sink
    low = lo + S * (xx + jx) + Nn * (yy + lift + jz) + T[:, None] * xx * tw
    top = hi + S * (xx * .9 + jx) + Nn * yy
    lip = low - Nn * .011
    V = np.stack([lip, low, top], 1)                             # n,3,seg+1,3
    F = grid_faces(3, seg + 1)
    bag.add(V.reshape(-1, 3), (F[None] + np.arange(n)[:, None, None] * 3 * (seg + 1)).reshape(-1, 4))


def _drip(bag, p, side, out, cover, rng):
    """檐口瓦头：盖瓦头是扇形花边，底瓦头是垂下来的尖舌（滴水）。"""
    if cover:
        a = np.linspace(-.05, math.pi + .05, 9)
        r = np.where(np.arange(9) % 2, .072, .062)
        q = np.c_[np.cos(a) * r, np.sin(a) * r * .8]
        q = np.vstack([q, [[0, -.012]]])
    else:
        q = np.array([(-.085, .005), (-.09, -.03), (-.055, -.055), (-.04, -.085), (0, -.112), (.04, -.085), (.055, -.055), (.09, -.03), (.085, .005), (0, -.028)])
    q = q * rng.uniform(.95, 1.05)
    tilt = out * .35 + Z * .94
    V = p + q[:, :1] * side + q[:, 1:] * tilt + out * .006
    k = len(q) - 1
    bag.add(np.vstack([V, V - out * .01]), np.vstack([[[i, i + 1, k] for i in range(k - 1)], [[i + 1 + len(q), i + len(q), k + len(q)] for i in range(k - 1)]]))


class Roof:
    """攒一座屋顶的瓦、屋脊、望板、椽子。用 face() 加坡面，ridge() 加脊，最后 done()。"""

    def __init__(self, name, tile, wood, board, c, seed=0, pitch=.2):
        self.name, self.mats, self.c, self.pitch = name, (tile, wood, board), c, pitch
        self.tile, self.rid, self.wood, self.board = Bag(), Bag(), Bag(), Bag()
        self.rng = np.random.default_rng(seed)

    def face(self, o, ax, ay, s0, s1, start, end, z, rafters=1.3, drip=True, under=True, step=.11):
        """一个坡面。o 檐口中点（z 填 0），ax 沿檐口，ay 朝屋里（水平单位向量）；s 从 s0 到 s1；
        start(s)、end(s) 是每垄瓦起止的进深；z(s, y) 是瓦面高度。"""
        o, ax, ay = (np.array(v, 'f8') for v in (o, ax, ay))
        n = max(2, round((s1 - s0) / self.pitch))
        S = s0 + (np.arange(n * 2) + .5) * (s1 - s0) / (n * 2)

        def path(s, k=0, up=0., stop=None):
            y0, y1 = start(s), end(s)
            y1 = y1 if stop is None else min(y1, y0 + stop)
            if y1 - y0 < .04:
                return None
            y = np.linspace(y0, y1, k or max(3, int((y1 - y0) / .12) + 2))
            return o + ax * s + ay * y[:, None] + Z * (np.array([z(s, v) for v in y]) + up)[:, None]
        for i, s in enumerate(S):
            P = path(s)
            if P is None:
                continue
            P[1:-1, 2] += self.rng.normal(0, .003)               # 老屋面不平
            side, cover = unit(ax + Z * ((z(s + .01, start(s)) - z(s - .01, start(s))) / .02)), i % 2 == 1
            _course(self.tile, P, side, *((.064, .042, 5) if cover else (.098, -.036, 4)), step, .013, self.rng, 0. if cover else -.004)
            if drip:
                _drip(self.tile, P[0] + (0, 0, .004 if cover else -.024), side, -ay, cover, self.rng)
        if under:
            cs = np.linspace(s0, s1, max(4, int((s1 - s0) / .15)))
            G = []
            for s in cs:
                P = path(s, 9, -.075)
                G.append(P if P is not None else np.repeat((o + ax * s + ay * start(s) + Z * (z(s, start(s)) - .075))[None], 9, 0))
            self.board.add(np.array(G).reshape(-1, 3), grid_faces(len(cs), 9))
            e = np.linspace(s0, s1, 48)
            for d, dz, w, h in ((.015, -.055, .025, .05), (.1, -.105, .05, .05)):
                ribbon(self.wood, [o + ax * s + ay * (start(s) + d) + Z * (z(s, start(s)) + dz) for s in e], w, h)
        if rafters:
            for s in np.arange(s0 + .12, s1 - .05, .23):
                P = path(s, 7, -.112, rafters)
                if P is not None:
                    ribbon(self.wood, P, .058, .062)

    def ridge(self, path, w=.15, h=.12, tip=None, comb=True):
        """屋脊：两层砖线 + 顶上一排立瓦。tip=(外伸, 上翘) 时末端收尖上翘（戗角）。"""
        P = np.asarray(path, 'f8')
        if tip:
            d = unit((P[-1] - P[-2]) * (1, 1, 0))
            t = np.linspace(0, 1, 9)[1:, None]
            P = np.vstack([P, P[-1] + d * tip[0] * t + Z * (tip[1] * t ** 1.7) + Z * (P[-1] - P[-2])[2] / np.linalg.norm(P[-1] - P[-2]) * tip[0] * t * .5])
            k = np.r_[np.ones(len(path)), np.linspace(1, .22, 8)]
        else:
            k = np.ones(len(P))
        ribbon(self.rid, P + Z * h * .3, w * k, h * .75 * k)
        ribbon(self.rid, P + Z * (h * .78 * k[:, None]), (w + .035) * k, .028 * k)
        if comb:                                                 # 立瓦
            L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
            at = np.arange(.02, L[-1] - .03, .034)
            Q, kk = np.stack([np.interp(at, L, P[:, i]) for i in range(3)], 1), np.interp(at, L, k)
            T = unit(np.gradient(Q, axis=0))
            S = unit(np.cross(T, Z))
            for q, t, s, f in zip(Q, T, S, kk):
                hh, a = h * .62 * f * self.rng.uniform(.9, 1.07), self.rng.normal(.1, .05)
                u = Z + t * a
                b = q + Z * h * .85 * f
                c4 = np.array([b - s * w * .42 * f, b + s * w * .42 * f, b + s * w * .36 * f + u * hh, b - s * w * .36 * f + u * hh])
                self.rid.add(np.vstack([c4 - t * .008, c4 + t * .008]), [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
        else:
            ribbon(self.rid, P + Z * (h * 1.05 * k[:, None]), w * .7 * k, h * .5 * k)

    def done(self):
        t, w, b = self.mats
        return [x for x in (self.tile.make(self.name + '_tiles', t, self.c, 'edge'), self.rid.make(self.name + '_ridge', t, self.c, 'edge'), self.wood.make(self.name + '_rafters', w, self.c), self.board.make(self.name + '_boards', b, self.c, True)) if x]


def sag(H, D, k=.5):
    """屋面凹曲线：檐口平、近脊陡。返回 y -> 高度。"""
    return lambda y: H * ((1 - k) * (y / D) + k * (np.clip(y, 0, None) / D) ** 2)


def _corner(lift, out, r, q):
    c = lambda x: float(np.clip(x, 0, 1))
    return (lambda e, y: lift * c(1 - e / r) ** 2.2 * c(1 - y / q) ** 1.3), (lambda e: -out * c(1 - e / r) ** 2)


def pavilion_roof(name, n, a, z0, H, tile, wood, board, c, loc=(0, 0), rot=0., lift=.5, out=.3, tip=(.42, .62), seed=0, k=.55):
    """攒尖亭顶：n 边形，檐口边心距 a，檐口高 z0，起高 H，屋角起翘。返回尖顶高度。"""
    R, prof = Roof(name, tile, wood, board, c, seed), sag(H, a, k)
    tn = math.tan(math.pi / n)
    half = a * tn
    up, flare = _corner(lift, out, half * .85, a * .62)
    for i in range(n):
        t = rot + i * 2 * math.pi / n
        d = np.array([math.cos(t), math.sin(t), 0])
        ax = np.array([-d[1], d[0], 0])
        R.face(np.array([*loc, 0]) + d * a, ax, -d, -half, half, lambda s: flare(half - abs(s)), lambda s: a - abs(s) / tn,
               lambda s, y: z0 + prof(y) + up(half - abs(s), y))
        t += math.pi / n
        d, rc = np.array([math.cos(t), math.sin(t), 0]), a / math.cos(math.pi / n)
        P = []
        for y in np.linspace(a * .97, -out * .8, 26):
            P.append(np.array([*loc, 0]) + d * (rc * (1 - y / a)) + Z * (z0 + prof(y) + up(y * tn, y) + .03))
        R.ridge(P, .12, .11, tip, comb=False)
    R.done()
    return z0 + H


def hip_gable_roof(name, W, D, z0, H, tile, wood, board, plaster, c, loc=(0, 0), g=1.2, lift=.42, out=.25, tip=(.4, .55), seed=0, k=.42):
    """歇山顶：檐口半宽 W、半深 D，屋脊沿 X；g 是山面披檐的进深。返回屋脊高度。"""
    R, prof = Roof(name, tile, wood, board, c, seed), sag(H, D, k)
    up, flare = _corner(lift, out, 1.5, 1.5)
    o = np.array([*loc, 0.])
    for sy in (-1, 1):
        R.face(o + (0, sy * D, 0), (1, 0, 0), (0, -sy, 0), -W, W, lambda s: flare(W - abs(s)), lambda s: D if abs(s) < W - g + .1 else W - abs(s),
               lambda s, y: z0 + prof(y) + up(W - abs(s), y))
    for sx in (-1, 1):
        R.face(o + (sx * W, 0, 0), (0, 1, 0), (-sx, 0, 0), -D, D, lambda s: flare(D - abs(s)), lambda s: min(g + .1, D - abs(s)),
               lambda s, y: z0 + prof(y) + up(D - abs(s), y))
        for sy in (-1, 1):
            P = [o + (sx * (W - g + .02), sy * (D - y), z0 + prof(y) + .03) for y in np.linspace(D * .97, g, 12)]
            P += [o + (sx * (W - y), sy * (D - y), z0 + prof(y) + up(y, y) + .03) for y in np.linspace(g * .9, -out * .7, 16)]
            R.ridge(P, .13, .12, tip, comb=False)
        y = np.linspace(g * .9, D, 9)                            # 山花
        t = np.r_[np.c_[-(D - y), z0 + prof(y) - .07], np.c_[(D - y)[::-1][1:], (z0 + prof(y) - .07)[::-1][1:]]]
        slab(name + '_gable', t, [], .1, (o + (sx * (W - g - .12), 0, 0), (0, 1, 0), (sx, 0, 0)), plaster, c)
        bd = Bag()
        for q in (y, ):
            for sy in (-1, 1):
                ribbon(bd, [o + (sx * (W - g - .01), sy * (D - v), z0 + prof(v) - .13) for v in q], .03, .16)
        bd.make(name + '_bargeboard', wood, c)
    x = np.linspace(-(W - g + .15), W - g + .15, 40)
    R.ridge([o + (v, 0, z0 + H + .02 + .16 * (abs(v) / (W - g)) ** 6) for v in x], .17, .2)
    R.done()
    return z0 + H


def gable_roof(name, p0, p1, D, z0, H, tile, wood, board, c, seed=0, k=.3, comb=True, under=True, D2=None):
    """两坡顶：屋脊从 p0 到 p1（水平直线），两侧檐口各外伸 D（D2 给另一侧）。"""
    R = Roof(name, tile, wood, board, c, seed)
    p0, p1 = np.array([*p0, 0.]), np.array([*p1, 0.])
    L = np.linalg.norm(p1 - p0)
    ax = (p1 - p0) / L
    nn = np.cross(ax, Z)
    for s, d in ((1, D), (-1, D2 or D)):
        prof = sag(H, D, k)
        low = z0 + H - H * d / D
        R.face((p0 + p1) / 2 + nn * s * d, ax, -nn * s, -L / 2, L / 2, lambda s: 0., lambda s: d, lambda s, y, d=d, low=low: (z0 + prof(y) if d == D else low + H * y / D), under=under, rafters=1.3 if under else 0)
    x = np.linspace(0, L, max(6, int(L / .3)))
    R.ridge([p0 + ax * v + Z * (z0 + H + .02 + .1 * max(0, 1 - min(v, L - v) / .7) ** 2) for v in x], .15, .15, comb=comb)
    return R.done()


def wall_cap(name, p0, p1, top, tile, c, th=.32, seed=0, rise=.17):
    """墙头瓦脊：沿墙中线 p0→p1，top(s) 是墙顶高度（可以起伏成云墙）。"""
    R = Roof(name, tile, tile, tile, c, seed)
    p0, p1 = np.array([*p0, 0.]), np.array([*p1, 0.])
    L, hw = np.linalg.norm(p1 - p0), th / 2 + .11
    ax = (p1 - p0) / L
    nn = np.cross(ax, Z)
    for s in (1, -1):
        R.face(p0 + nn * s * hw, ax, -nn * s, 0, L, lambda s: 0., lambda s: hw, lambda s, y: top(s) + rise * y / hw + .03, rafters=0, under=False)
    x = np.linspace(0, L, max(8, int(L / .12)))
    R.ridge([p0 + ax * v + Z * (top(v) + rise + .03) for v in x], .13, .1)
    b = Bag()
    for w, dz, h in ((th + .1, -.02, .05), (th + .05, -.07, .05)):
        ribbon(b, [p0 + ax * v + Z * (top(v) + dz) for v in x], w, h)
    R.done()
    return b.make(name + '_course', tile, c, 'edge')


# ---------- 墙、漏窗、挂落 ----------
def slab(name, outline, holes, th, frame, mat, c=None):
    """任意轮廓带洞的板。outline、holes 是 (s,z) 点列；frame=(原点, 横向, 法向)。"""
    o, ax, nn = (np.asarray(v, 'f8') for v in frame)
    loops = [np.asarray(q, 'f8') for q in [outline, *holes]]
    pts = np.vstack(loops)
    tri = np.array(tessellate_polygon([[(*p, 0) for p in q] for q in loops]))
    P, n = o + pts[:, :1] * ax + pts[:, 1:] * Z, len(pts)
    F, k = [], 0
    for q in loops:
        i = np.arange(len(q))
        j = (i + 1) % len(q)
        F.append(np.stack([i + k, j + k, j + k + n, i + k + n], 1))
        k += len(q)
    b = Bag()
    b.add(np.vstack([P + nn * th / 2, P - nn * th / 2]), tri)
    b.F.append(tri[:, ::-1] + n)
    b.F += F
    ob = b.make(name, mat, c, 'edge')
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.set_sharp_from_angle(angle=.7)
    return K.ubox(ob)


def shape(kind, s, z, w, h=None):
    """窗洞、门洞轮廓：rect、round、oct、hex、fan（扇面）。"""
    h = h or w
    if kind == 'round':
        a = np.linspace(0, 2 * math.pi, 56, endpoint=False)
        return np.c_[s + w / 2 * np.cos(a), z + h / 2 * np.sin(a)]
    if kind == 'oct':
        k = .29
        return np.array([(s + x * w / 2, z + y * h / 2) for x, y in ((1, -1 + 2 * k), (1, 1 - 2 * k), (1 - 2 * k, 1), (-1 + 2 * k, 1), (-1, 1 - 2 * k), (-1, -1 + 2 * k), (-1 + 2 * k, -1), (1 - 2 * k, -1))])
    if kind == 'hex':
        return np.array([(s + x * w / 2, z + y * h / 2) for x, y in ((1, 0), (.5, 1), (-.5, 1), (-1, 0), (-.5, -1), (.5, -1))])
    return np.array([(s - w / 2, z - h / 2), (s + w / 2, z - h / 2), (s + w / 2, z + h / 2), (s - w / 2, z + h / 2)])


def _clip(seg, poly):
    a, b = np.array(seg[0], 'f8'), np.array(seg[1], 'f8')
    q = np.asarray(poly)
    if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]) < 0:
        q = q[::-1]
    t0, t1, d = 0., 1., b - a
    for p, e in zip(q, np.roll(q, -1, 0) - q):
        n = np.array([-e[1], e[0]])
        num, den = n @ (a - p), n @ d
        if abs(den) < 1e-12:
            if num < 0:
                return None
        elif den > 0:
            t0 = max(t0, -num / den)
        else:
            t1 = min(t1, -num / den)
    return (a + d * t0, a + d * t1) if t1 - t0 > 1e-4 else None


def lattice(kind, poly, cell=.17, seed=0):
    """漏窗花样，返回裁进 poly 的线段。kind：ice 冰裂纹、octa 八角海棠、scale 鱼鳞、coin 套钱、step 步步锦、rhomb 菱花。"""
    rng, poly = np.random.default_rng(seed), np.asarray(poly, 'f8')
    (x0, y0), (x1, y1) = poly.min(0), poly.max(0)
    G = []
    nx, ny = max(1, round((x1 - x0) / cell)), max(1, round((y1 - y0) / cell))
    cx, cy = (x1 - x0) / nx, (y1 - y0) / ny
    arc = lambda x, y, r, a0, a1, n=8: [((x + r * math.cos(a), y + r * math.sin(a)), (x + r * math.cos(b), y + r * math.sin(b))) for a, b in zip(np.linspace(a0, a1, n + 1), np.linspace(a0, a1, n + 1)[1:])]
    if kind == 'ice':
        todo = [poly]
        while todo:
            q = todo.pop()
            e = np.roll(q, -1, 0) - q
            area = abs(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])) / 2
            if area < cell * cell * rng.uniform(.5, 1.6):
                continue
            le = np.linalg.norm(e, axis=1)
            i = int(le.argmax())
            others = [k for k in range(len(q)) if k != i]
            w = le[others] * np.array([.2 if abs(k - i) in (1, len(q) - 1) and len(q) > 3 else 1. for k in others])
            j = int(rng.choice(others, p=w / w.sum()))
            a, b = q[i] + e[i] * rng.uniform(.35, .65), q[j] + e[j] * rng.uniform(.3, .7)
            G.append((a, b))
            if i > j:
                i, j, a, b = j, i, b, a
            todo += [np.vstack([[a], q[i + 1:j + 1], [b]]), np.vstack([[b], q[j + 1:], q[:i + 1], [a]])]
        return G
    for i in range(-1, nx + 1):
        for j in range(-1, ny + 1):
            x, y = x0 + i * cx, y0 + j * cy
            if kind == 'octa':
                k = .28
                G += [((x + cx * k, y), (x, y + cy * k)), ((x + cx * (1 - k), y), (x + cx, y + cy * k)), ((x + cx, y + cy * (1 - k)), (x + cx * (1 - k), y + cy)), ((x, y + cy * (1 - k)), (x + cx * k, y + cy)),
                      ((x + cx * k, y), (x + cx * (1 - k), y)), ((x, y + cy * k), (x, y + cy * (1 - k)))]
            elif kind == 'scale':
                G += arc(x + (cx / 2 if j % 2 else 0) + cx / 2, y, cx / 2, 0, math.pi)
            elif kind == 'coin':
                G += arc(x + cx / 2, y + cy / 2, cx * .7, 0, 2 * math.pi, 16)
            elif kind == 'step':
                m = (i + j) % 2
                G += [((x, y), (x + cx, y)), ((x + cx / 2, y), (x + cx / 2, y + cy))] if m else [((x, y), (x, y + cy)), ((x, y + cy / 2), (x + cx, y + cy / 2))]
            elif kind == 'rhomb':
                G += [((x, y), (x + cx, y + cy)), ((x + cx, y), (x, y + cy))]
                if (i + j) % 2:
                    G += [((x + cx * .5, y), (x + cx, y + cy * .5)), ((x + cx * .5, y), (x, y + cy * .5))]
    return [s for s in (_clip(g, poly) for g in G) if s]


def fret(w, h, cell=.13, drop=.45):
    """挂落：柱间上部的木花格，两端垂得低、中间高。返回线段，原点在左上角，z 往下是负的。"""
    n = max(4, round(w / cell))
    c, k = w / n, max(1, round(drop / cell))
    rows, G = max(2, round(h / cell)), []
    deep = lambda i: rows + (2 if i < k - 1 or i > n - k else 1 if i < k or i > n - k - 1 else 0)
    r = h / rows
    for i in range(n):
        m = deep(i)
        G += [((i * c, 0), (i * c + c, 0)), ((i * c, -m * r), (i * c + c, -m * r))]
        for j in range(m):
            if (i + j) % 2:
                G.append(((i * c, -(j + 1) * r), (i * c + c, -(j + 1) * r)))
            if (i + j * 2) % 3:
                G.append(((i * c, -j * r), (i * c, -(j + 1) * r)))
    for i in range(1, n):
        if deep(i) != deep(i - 1):
            a, b = sorted((deep(i), deep(i - 1)))
            G.append(((i * c, -a * r), (i * c, -b * r)))
    G += [((0, 0), (0, -deep(0) * r)), ((w, 0), (w, -deep(n - 1) * r))]
    return G


def rail(w, h, cell=.2):
    """栏杆花格：上下横档 + 回纹。原点在左下角。"""
    n = max(2, round(w / cell))
    c, G = w / n, [((0, 0), (w, 0)), ((0, h), (w, h)), ((0, h * .78), (w, h * .78))]
    for i in range(n + 1):
        G.append(((i * c, 0), (i * c, h * .78)) if i % 2 == 0 else ((i * c, h * .2), (i * c, h * .58)))
        if i < n:
            z = .2 if i % 4 in (0, 3) else .58
            G += [((i * c, h * z), (i * c + c, h * z)), ((i * c, h * .39), (i * c + c, h * .39))] if i % 2 else [((i * c, h * z), (i * c + c, h * z))]
    return G


def beauty_rest(bag, a, b, out, z, h=.5, gap=.11):
    """吴王靠（美人靠）：坐凳外侧往外弯的靠背。a、b 是凳外沿两端 (x,y)，out 朝外的单位向量，z 坐面高。"""
    a, b, out = np.array([*a, z], 'f8'), np.array([*b, z], 'f8'), np.array([*out, 0.], 'f8')
    L = np.linalg.norm(b - a)
    prof = [(0, 0), (.06, .1), (.15, .24), (.2, .36), (.19, h)]
    for t in np.linspace(.04, L - .04, max(3, int(L / gap))) / L:
        p = a + (b - a) * t
        ribbon(bag, [p + out * d + Z * v for d, v in prof], .026, .032)
    for (d, v), w, hh in ((prof[-1], .075, .05), (prof[2], .035, .03)):
        ribbon(bag, [a + out * d + Z * v, (a + b) / 2 + out * d + Z * v, b + out * d + Z * v], w, hh)


# ---------- 石头 ----------
def vnoise(P, seed=0):
    """三维值噪声，约 -1..1。P 任意形状 (...,3)。"""
    T = np.random.default_rng(seed).uniform(-1, 1, (32, 32, 32)).astype('f4')
    i = np.floor(P).astype('i4')
    f = (P - i).astype('f4')
    f = f * f * (3 - 2 * f)
    out = 0.
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * T[(i[..., 0] + dx) & 31, (i[..., 1] + dy) & 31, (i[..., 2] + dz) & 31]
    return out


def taihu(name, w, d, h, mat, c=None, seed=0, holes=26, res=84, lobes=6, flat=0., rough=1.):
    """太湖石：瘦、皱、漏、透。体素里堆几团石头，扭曲后挖穿孔洞再转网格，原点在底面中心。
    holes 孔洞数；flat 0–1 压成矮石（驳岸用，配 holes 少一点）。"""
    import openvdb
    rng = np.random.default_rng(seed)
    vox = max(w, d, h) / res
    pad = 5 * vox + .12 * h
    n = [int((v + 2 * pad) / vox) for v in (w, d, h)]
    X = np.stack(np.meshgrid(*[np.arange(k, dtype='f4') * vox for k in n], indexing='ij'), -1) - np.array([w / 2 + pad, d / 2 + pad, pad], 'f4')
    u = min(w, d)
    off = rng.uniform(0, 20, 3).astype('f4')
    W = np.stack([vnoise(X * 2.2 / u + off + k * 7, seed + k) for k in range(3)], -1)
    Y = X + W * u * .13 * rough
    f = np.full(n, 9., 'f4')
    for i in range(lobes):                                       # 上大下小、左右错开的几团
        t = (i + .5) / lobes
        cz = h * (t * .82 + .1)
        k = 1. - flat * t * .5
        r = np.array([w * rng.uniform(.3, .46) * k, d * rng.uniform(.32, .48) * k, h * rng.uniform(.13, .2) * (1 + flat)])
        if not flat and i in (1, 2):
            r[:2] *= .8
        cxy = rng.uniform(-1, 1, 2) * (np.array([w, d]) / 2 - r[:2]).clip(0)
        q = (Y - np.array([*cxy, cz], 'f4')) / r.astype('f4')
        g = (np.linalg.norm(q, axis=-1) - 1) * float(r.min())
        m = u * .1
        kk = np.clip(.5 + .5 * (f - g) / m, 0, 1)
        f = f * (1 - kk) + g * kk - m * kk * (1 - kk)
    ridge = 1 - np.abs(vnoise(Y * np.array([5, 5, 2.6], 'f4') / u + off, seed + 9))
    f += (.62 - ridge) * u * .085 * rough + vnoise(Y * 11 / u, seed + 5) * u * .018 * rough
    for i in range(holes):                                       # 斜着穿过去的孔，有大有小
        a, e = rng.uniform(0, 2 * math.pi), rng.normal(0, .5)
        dr = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)], 'f4')
        p = np.array([rng.uniform(-.36, .36) * w, rng.uniform(-.36, .36) * d, rng.uniform(.12, .95) * h], 'f4')
        r = u * rng.choice([.05, .08, .12], p=[.45, .38, .17]) * rng.uniform(.8, 1.25)
        q = Y - p
        t = np.clip(q @ dr, -u * .1, u * .6)
        q = (q - t[..., None] * dr) * np.array([1, 1, .72], 'f4')
        g = r - np.linalg.norm(q, axis=-1)
        m = r * .5
        kk = np.clip(.5 + .5 * (g - f) / m, 0, 1)
        f = f * (1 - kk) + g * kk + m * kk * (1 - kk)
    f = np.maximum(f, -(X[..., 2]) + .0)
    f = np.clip(f, -3 * vox, 3 * vox).astype('f4')
    for ax, k in ((0, n[0]), (1, n[1]), (2, n[2])):              # 封边
        s = [slice(None)] * 3
        for e in (0, k - 1):
            s[ax] = e
            f[tuple(s)] = 3 * vox
    g = openvdb.FloatGrid(3 * vox)
    g.copyFromArray(f)
    V, Q = g.convertToQuads(0.)
    V = V * vox - np.array([w / 2 + pad, d / 2 + pad, pad])
    b = Bag()
    b.add(V, Q[:, ::-1])
    ob = b.make(name, mat, c, True)
    bm = bmesh.new()                                             # 只留最大的一块，去掉悬空碎屑
    bm.from_mesh(ob.data)
    seen, best = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        st, got = [v], []
        seen.add(v.index)
        while st:
            x = st.pop()
            got.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen:
                    seen.add(y.index)
                    st.append(y)
        if len(got) > len(best):
            best = got
    keep = set(best)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in keep], context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


# ---------- 叶子 ----------
LEAF = {
    'oval': (np.array([(0, 0, 0), (.24, .42, .07), (0, 1, -.06), (-.24, .42, .07), (0, .45, 0)]), np.array([(0, 1, 4), (1, 2, 4), (0, 4, 3), (4, 2, 3)])),
    'small': (np.array([(0, 0, 0), (.27, .45, .08), (0, 1, 0), (-.27, .45, .08)]), np.array([(0, 1, 2), (0, 2, 3)])),
    'lance': (np.array([(0, 0, 0), (.065, .3, .02), (.05, .65, -.05), (0, 1, -.16), (-.05, .65, -.05), (-.065, .3, .02)]), np.array([(0, 1, 5, 5), (1, 2, 4, 5), (2, 3, 4, 4)])[:, [0, 1, 2]]),
}
LEAF['lance'] = (LEAF['lance'][0], np.array([(0, 1, 5), (1, 2, 4), (1, 4, 5), (2, 3, 4)]))


def _maple():
    V, F = [(0, 0, 0)], []
    for a, L in ((0, 1.), (.75, .92), (-.75, .92), (1.55, .6), (-1.55, .6)):
        k = len(V)
        for da, r, z in ((-.2, .42 * L, .03), (0, L, -.1), (.2, .42 * L, .03)):
            V.append((math.sin(a + da) * r, math.cos(a + da) * r, z))
        F += [(0, k + 1, k), (0, k + 2, k + 1)]
    return np.array(V), np.array(F)


LEAF['maple'] = _maple()


def _needles():
    r = np.random.default_rng(1)
    V, F = [], []
    for i in range(18):
        a, t = r.uniform(0, 6.28), r.uniform(.15, 1.15)
        d = np.array([math.cos(a) * math.sin(t), math.cos(t), math.sin(a) * math.sin(t)])
        s = unit(np.cross(d, r.normal(size=3))) * .02
        V += [s, -s, d * r.uniform(.75, 1)]
        F.append((i * 3, i * 3 + 1, i * 3 + 2))
    return np.array(V), np.array(F)


LEAF['needle'] = _needles()


def leaves(bag, P, D, kind, size, seed=0, up=.6, spread=.8, droop=0., vary=.3):
    """在点 P（Nx3）沿方向 D 长叶子。up 越大叶面越朝天；droop 往下垂；size 米。"""
    rng = np.random.default_rng(seed)
    T, F = LEAF[kind]
    n = len(P)
    y = unit(unit(D) + rng.normal(0, spread, (n, 3)) - Z * droop)
    z = unit(Z * up + rng.normal(0, .5, (n, 3)))
    x = unit(np.cross(y, z))
    z = np.cross(x, y)
    s = size * np.clip(rng.normal(1, vary, n), .45, 1.7)[:, None, None]
    V = P[:, None] + s * (T[None, :, :1] * x[:, None] + T[None, :, 1:2] * y[:, None] + T[None, :, 2:] * z[:, None])
    bag.add(V.reshape(-1, 3), (F[None] + np.arange(n)[:, None, None] * len(T)).reshape(-1, F.shape[1]))


def litter(name, P, kind, size, mat, c=None, seed=0, tilt=.25):
    """落叶：平躺在 P 上，略微翘起。"""
    rng, b = np.random.default_rng(seed), Bag()
    T, F = LEAF[kind]
    n, a = len(P), rng.uniform(0, 6.283, len(P))
    z = unit(Z + rng.normal(0, tilt, (n, 3)))
    y = unit(np.cross(z, np.c_[np.cos(a), np.sin(a), a * 0]))
    x = np.cross(y, z)
    s = size * rng.uniform(.6, 1.3, n)[:, None, None]
    T = T * (1, 1, 2.2)
    V = P[:, None] + s * (T[None, :, :1] * x[:, None] + T[None, :, 1:2] * y[:, None] + T[None, :, 2:] * z[:, None])
    V[..., 2] += (P[:, 2] - V[..., 2].min(1)).clip(0)[:, None] + .003
    b.add(V.reshape(-1, 3), (F[None] + np.arange(n)[:, None, None] * len(T)).reshape(-1, F.shape[1]))
    return b.make(name, mat, c)


# ---------- 树 ----------
def round_tube(bag, P, R, res, tile=1.):
    """一根圆枝，攒进 bag（带 UV）。"""
    P, R = np.asarray(P, 'f8'), np.asarray(R, 'f8')
    T = unit(np.gradient(P, axis=0))
    a = unit(np.cross(T[0], (.3, .9, .2)))
    A = [a]
    for t in T[1:]:
        a = unit(a - t * (a @ t))
        A.append(a)
    A = np.array(A)
    B = np.cross(T, A)
    k = np.linspace(0, 2 * math.pi, res + 1)
    V = P[:, None] + R[:, None, None] * (np.cos(k)[None, :, None] * A[:, None] + np.sin(k)[None, :, None] * B[:, None])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))] / tile
    cu = max(1, round(2 * math.pi * R.max() / tile))
    U = np.stack(np.broadcast_arrays(k[None] / (2 * math.pi) * cu, L[:, None]), -1)
    bag.add(V.reshape(-1, 3), grid_faces(len(P), res + 1), U)


def grow(attr, trunk, step=.13, kill=.22, reach=1.2, tropism=(0, 0, .05), seed=0, iters=260, tip=.0035, power=2.3):
    """空间殖民：枝条追着 attr（树冠里的点）长。trunk 是主干折线。返回 (节点, 父节点, 半径)。"""
    rng = np.random.default_rng(seed)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(trunk, axis=0), axis=1))]
    at = np.arange(0, L[-1], step)
    N = np.stack([np.interp(at, L, np.asarray(trunk)[:, i]) for i in range(3)], 1)
    par, A = np.arange(-1, len(N) - 1), np.asarray(attr, 'f8')
    near, dist = np.zeros(len(A), int), np.full(len(A), 1e9)
    new, base, tro = N, 0, np.array(tropism)
    for it in range(iters):
        d = np.linalg.norm(A[:, None] - new[None], axis=2)
        j = d.argmin(1)
        v = d[np.arange(len(A)), j]
        m = v < dist
        near[m], dist[m] = j[m] + base, v[m]
        keep = dist > kill
        A, near, dist = A[keep], near[keep], dist[keep]
        if not len(A):
            break
        w = dist < reach
        if not w.any():
            w = dist <= dist.min() + .05
        S = np.zeros((len(N), 3))
        np.add.at(S, near[w], unit(A[w] - N[near[w]]))
        k = np.flatnonzero(np.linalg.norm(S, axis=1) > 1e-6)
        q = N[k] + step * unit(unit(S[k]) + tro + rng.normal(0, .18, (len(k), 3)))
        ok = np.array([np.min(np.linalg.norm(N[-4000:] - p, axis=1)) > step * .45 for p in q], bool)
        if not ok.any():
            if it > 60:
                break
            A = A + rng.normal(0, .05, A.shape)
            new, base = N[-1:], len(N) - 1
            continue
        new, base = q[ok], len(N)
        N, par = np.vstack([N, new]), np.r_[par, k[ok]]
    r = np.zeros(len(N))
    kids = np.bincount(par[par >= 0], minlength=len(N))
    for i in range(len(N) - 1, -1, -1):
        r[i] = tip ** power if kids[i] == 0 else r[i]
        if par[i] >= 0:
            r[par[i]] += r[i]
    return N, par, r ** (1 / power)


def limbs(bag, N, par, r, flare=1.35, tile=1., thin=.0045):
    """把 grow 的结果做成枝干网格。"""
    kids = [[] for _ in N]
    for i, p in enumerate(par):
        if p >= 0:
            kids[p].append(i)
    todo = [(0, -1)]
    while todo:
        i, p = todo.pop()
        ch = [p] if p >= 0 else []
        while True:
            ch.append(i)
            if not kids[i]:
                break
            k = sorted(kids[i], key=lambda q: -r[q])
            todo += [(q, i) for q in k[1:]]
            i = k[0]
        if len(ch) < 2:
            continue
        P, R = N[ch].copy(), r[ch].copy()
        if p >= 0:
            R[0] = min(R[0], R[1] * 1.15)
        else:
            z = P[:, 2] - P[0, 2]
            R *= 1 + (flare - 1) * np.exp(-z / .25)
        if R.max() < thin:
            continue
        P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
        round_tube(bag, P, R, 14 if R.max() > .07 else 8 if R.max() > .025 else 5 if R.max() > .01 else 3, tile)


def blobs(cs, n, seed=0, shell=.35):
    """树冠吸引点。cs=[(x,y,z,rx,ry,rz),...]；shell 越小越集中在表面。"""
    rng = np.random.default_rng(seed)
    cs = np.asarray(cs, 'f8')
    vol = cs[:, 3] * cs[:, 4] * cs[:, 5]
    k = rng.choice(len(cs), n, p=vol / vol.sum())
    return cs[k, :3] + unit(rng.normal(size=(n, 3))) * rng.uniform(0, 1, (n, 1)) ** shell * cs[k, 3:]


def tree(name, trunk, crown, bark, leafmat, kind='small', size=.06, per=9, n=900, c=None, seed=0, up=.6, droop=0., spread=.8, step=.13, kill=.22, trop=(0, 0, .05), gap=.09, tip=.0035, keep=1.):
    """一棵树 = 枝干 + 叶。返回 [枝干, 叶]。per 每个末梢节点几片叶。"""
    N, par, r = grow(blobs(crown, n, seed), trunk, step, kill, tropism=trop, seed=seed, tip=tip)
    b, l = Bag(), Bag()
    limbs(b, N, par, r, tile=bark.get('tile', 1.))
    rng = np.random.default_rng(seed + 1)
    end = np.flatnonzero((r < tip * 2.3) & (par >= 0))
    if keep < 1:
        end = end[rng.uniform(size=len(end)) < keep]
    d = N[end] - N[par[end]]
    P = np.repeat(N[end], per, 0) - np.repeat(d, per, 0) * rng.uniform(0, 1, (len(end) * per, 1)) + rng.normal(0, gap, (len(end) * per, 3))
    leaves(l, P, np.repeat(unit(d), per, 0), kind, size, seed, up, spread, droop)
    out = [b.make(name + '_wood', bark, c, True, True), l.make(name + '_leaves', leafmat, c)]
    return out


def shrub(name, size, mat, core, c=None, seed=0, kind='small', leaf_size=.035, n=9000, loc=(0, 0, 0), lumps=5):
    """修剪过的圆灌木（杜鹃、黄杨）：表面起伏、叶子朝外，里面是暗色枝团。"""
    rng = np.random.default_rng(seed)
    s = np.array(size) / 2
    d = unit(rng.normal(size=(n, 3)))
    d[:, 2] = np.abs(d[:, 2]) * 1.05 - .05
    bump = lambda q: 1 + .2 * vnoise(q * 1.7 + seed, seed) + .1 * vnoise(q * 4.5 + seed, seed + 1)
    P = d * bump(d)[:, None] * rng.uniform(.84, 1.03, (n, 1)) * s * (1, 1, 2)
    b = Bag()
    leaves(b, P, d + Z * .3, kind, leaf_size, seed, .5, .6)
    ob = b.make(name, mat, c)
    in_ = K.lathe(name + '_core', [(max(.001, math.cos(t)), math.sin(t)) for t in np.linspace(-.1, math.pi / 2, 12)], 24, core, c)
    for v in in_.data.vertices:
        q = np.array(v.co)
        v.co = q * float(bump(unit(q)[None])[0]) * .86 * s * (1, 1, 2)
    K.place(in_, loc)
    return [K.place(ob, loc), in_]


def cascade(name, mat, stem, c=None, seed=0, n=130, reach=1.1, fall=1.2, leaf_size=.03, spread=2.4, face=-math.pi / 2):
    """云南黄馨：一大丛枝条拱起来再垂到水面。原点在根部，朝 face 方向垂。"""
    rng, b, l = np.random.default_rng(seed), Bag(), Bag()
    for i in range(n):
        a, L = face + rng.normal(0, spread / 3), rng.uniform(.45, 1.) * reach
        d = np.array([math.cos(a), math.sin(a), 0])
        o = np.array([rng.normal(0, .3), rng.normal(0, .12), 0]) @ np.array([[math.cos(face + 1.57), math.sin(face + 1.57), 0], [math.cos(face), math.sin(face), 0], [0, 0, 1]])
        t = np.linspace(0, 1, 11)[:, None]
        P = o + d * L * (1 - (1 - t) ** 1.8) + Z * (rng.uniform(.25, .55) * np.sin(t * 2.2) - rng.uniform(.45, 1.) * fall * t ** 2.4) + np.cumsum(rng.normal(0, .012, (11, 3)), 0)
        round_tube(b, P, np.linspace(.004, .0012, 11), 3)
        k = rng.uniform(.12, 1, 62)
        Q = np.stack([np.interp(k, t[:, 0], P[:, q]) for q in range(3)], 1) + rng.normal(0, .012, (62, 3))
        leaves(l, Q, rng.normal(size=(62, 3)) + d * .4 - Z * .4, 'small', leaf_size, seed * 999 + i, .5, .6)
    return [b.make(name + '_stems', stem, c), l.make(name + '_leaves', mat, c)]


def tuft(name, mat, c=None, seed=0, n=130, L=.32, w=.0055, r=.05, stiff=1.):
    """一丛草（书带草、菖蒲）。"""
    rng, b = np.random.default_rng(seed), Bag()
    t = np.linspace(0, 1, 6)[:, None]
    for i in range(n):
        a, l = rng.uniform(0, 6.283), L * rng.uniform(.55, 1.15)
        d = np.array([math.cos(a), math.sin(a), 0])
        e = rng.uniform(.3, 1.) / stiff
        P = d * rng.uniform(0, r) + d * l * e * t ** 1.4 + Z * l * (1.05 * t - .75 * e * t ** 2.3)
        s = unit(np.cross(d, Z) + rng.normal(0, .2, 3)) * w * (1 - t ** 3 * .93)
        b.add(np.stack([P - s / 2, P + s / 2], 1).reshape(-1, 3), grid_faces(6, 2))
    return b.make(name, mat, c)


def bamboo(name, h, r, culm, leafmat, c=None, seed=0, lean=.35, n=16):
    """一竿竹：有节、梢头弯，上部分枝长叶。返回 [竿, 叶]。"""
    rng, b, l = np.random.default_rng(seed), Bag(), Bag()
    a = rng.uniform(0, 6.283)
    d = np.array([math.cos(a), math.sin(a), 0])
    f = lambda t: d * lean * h * .4 * t ** 2.6 + Z * h * (t - .05 * t ** 4)
    t, zs, rs = np.linspace(0, 1, n + 1), [], []
    for t0, t1 in zip(t[:-1], t[1:]):                            # 每节：节环鼓一圈
        for k, q in ((0., 1.1), (.05, 1.16), (.09, .98), (.5, .97), (.95, 1.)):
            zs.append(t0 + (t1 - t0) * k)
            rs.append(r * q * (1 - .82 * zs[-1] ** 1.6))
    round_tube(b, np.array([f(q) for q in zs]), rs, 9)
    for i in range(int(n * .3), n + 1):
        for k in range(rng.integers(2, 4)):
            a = rng.uniform(0, 6.283)
            e = unit(np.array([math.cos(a), math.sin(a), rng.uniform(.3, .9)]))
            L = rng.uniform(.4, 1.) * h * .17
            u = np.linspace(0, 1, 7)[:, None]
            P = f(t[i]) + e * L * u - Z * L * .55 * u ** 2.2
            round_tube(b, P, np.linspace(.0035, .001, 7), 3)
            m = rng.integers(16, 30)
            j = np.clip(rng.normal(.72, .25, m), .15, 1)
            Q = np.stack([np.interp(j, u[:, 0], P[:, q]) for q in range(3)], 1) + rng.normal(0, .035, (m, 3))
            leaves(l, Q, np.tile(e - Z * .5, (m, 1)), 'lance', .135, int(rng.integers(1e9)), .5, .5, .45)
    return [b.make(name + '_culm', culm, c, True), l.make(name + '_leaves', leafmat, c)]


def plantain(name, h, stem, leafmat, c=None, seed=0, n=8):
    """芭蕉：大叶子从中肋裂成一条条，边缘被风撕开。"""
    rng, b, l = np.random.default_rng(seed), Bag(), Bag()
    round_tube(b, [(0, 0, 0), (.01, 0, h * .3), (0, .02, h * .55)], [.085, .07, .045], 12)
    for i in range(n):
        a = i * 2.4 + rng.normal(0, .3)
        d, L = np.array([math.cos(a), math.sin(a), 0]), h * rng.uniform(.55, .78)
        el, t = rng.uniform(.75, 1.35) if i < n - 2 else 1.5, np.linspace(0, 1, 27)
        bend = rng.uniform(.9, 1.7)
        th = el - bend * t ** 1.6
        P = np.array([0, 0, h * .5]) + np.cumsum(np.c_[np.cos(th)[:, None] * d[:2], np.sin(th)] * L / 26, 0)
        round_tube(b, P, np.linspace(.024, .004, 27), 5)
        side, wide = np.cross(d, Z), h * .105 * np.sin(np.clip((t - .16) / .84, 0, 1) ** .6 * math.pi) ** .75
        for sg in (-1, 1):
            k = 5
            while k < 26:
                m = min(26, k + int(rng.integers(1, 6)))         # 一片裂条
                dr, V = rng.uniform(.05, .75), []
                for q in range(k, m + 1):
                    w = max(wide[q], .004)
                    sh = .012 * (q - k) if q == m else 0.
                    for u in np.linspace(0, 1, 5):
                        V.append(P[q] + side * sg * w * u * math.cos(dr * u) + unit(P[min(q + 1, 26)] - P[q - 1]) * (w * .25 * u - sh * u) + Z * (w * .18 * math.sin(u * 2.4) - w * dr * u * u))
                l.add(V, grid_faces(m - k + 1, 5))
                k = m
    return [b.make(name + '_stem', stem, c, True), l.make(name + '_leaves', leafmat, c, True)]


def lily_pads(name, P, R, mat, c=None, seed=0):
    """睡莲叶：带缺口的圆叶，边缘微卷，互相压着。P 是 Nx2 中心，R 半径。"""
    rng, b = np.random.default_rng(seed), Bag()
    for (x, y), r in zip(P, R):
        a0, a = rng.uniform(0, 6.283), np.linspace(.13, 2 * math.pi - .13, 17)
        z, curl = rng.uniform(.006, .02), rng.uniform(0, .16) if rng.uniform() < .8 else rng.uniform(.2, .6)
        V = [(x, y, z)]
        for f in (.55, 1.):
            q = r * f * (1 + .03 * np.sin(a * 5 + a0))
            V += list(np.c_[x + q * np.cos(a + a0), y + q * np.sin(a + a0), z + r * f * f * curl * (.5 + .5 * np.sin(a * 2 + a0)) + rng.normal(0, .0015, 17)])
        F = [(0, i + 1, i + 2) for i in range(16)]
        b.add(V, F)
        b.F.append(grid_faces(2, 17)[:, [1, 0, 3, 2]] + 1 + b.n - len(V))
    return b.make(name, mat, c, True)


def creeper(name, frame, w, h, mat, stem, c=None, seed=0, roots=9, size=.055, out=.02, dense=3):
    """爬墙的藤：从墙脚往上乱爬，叶子平贴、往下垂。frame=(左下角, 横向, 法向)。"""
    o, ax, nn = (np.asarray(v, 'f8') for v in frame)
    rng, b, l = np.random.default_rng(seed), Bag(), Bag()
    todo = [(rng.uniform(0, w), 0., math.pi / 2, h * rng.uniform(.5, 1.)) for _ in range(roots)]
    while todo:
        s, z, a, L = todo.pop()
        P = [(s, z)]
        while L > 0 and 0 <= P[-1][0] <= w and P[-1][1] < h:
            a += rng.normal(0, .3) + (math.pi / 2 - a) * .06
            P.append((P[-1][0] + .07 * math.cos(a), max(0, P[-1][1] + .07 * math.sin(a))))
            L -= .07
            if rng.uniform() < .1 and L > .3:
                todo.append((*P[-1], a + rng.choice([-1, 1]) * rng.uniform(.5, 1.2), L * .6))
        if len(P) < 3:
            continue
        P = np.array(P)
        Q = o + P[:, :1] * ax + P[:, 1:] * Z + nn * .006
        round_tube(b, Q, np.linspace(.006, .002, len(Q)), 4)
        q = np.repeat(Q, dense, 0) + rng.normal(0, .035, (len(Q) * dense, 1)) * ax + rng.normal(0, .035, (len(Q) * dense, 1)) * Z + nn * rng.uniform(.3, 1.6, (len(Q) * dense, 1)) * out
        T, F = LEAF['maple']
        k = len(q)
        y = unit(-Z + rng.normal(0, .45, (k, 1)) * ax + nn * .25)
        zz = unit(nn + rng.normal(0, .2, (k, 3)))
        x = np.cross(y, zz)
        sz = size * rng.uniform(.5, 1.25, k)[:, None, None]
        V = q[:, None] + sz * (T[None, :, :1] * x[:, None] + T[None, :, 1:2] * y[:, None] + T[None, :, 2:] * zz[:, None])
        l.add(V.reshape(-1, 3), (F[None] + np.arange(k)[:, None, None] * len(T)).reshape(-1, 3))
    return [b.make(name + '_stems', stem, c), l.make(name + '_leaves', mat, c)]


def moved(obs, loc=(0, 0, 0), rz=0., scale=1., c=None, first=False):
    """把一组物体（树干+叶）复制到别处，共享网格。first=True 直接挪原件。"""
    r = []
    for o in obs:
        if o is None:
            continue
        q = o if first else K.dup(o, c=c)
        r.append(K.place(q, loc, (0, 0, rz), scale))
    return r
