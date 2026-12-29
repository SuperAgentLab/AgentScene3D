"""跨场景都会用到的构件：线脚、带门窗洞的墙、软垫、抱枕、窗帘、书、搭毯。都带按米算的 UV。"""
import math
import random
import bmesh
import bpy
import numpy as np
from mathutils import Vector, noise
from . import core as K


def sweep(name, pts, prof, normal=(0, 0, 1), closed=False, mat=None, c=None, smooth=False):
    """沿平面折线扫出线脚，拐角自动 45° 对接。
    prof=[(a, b), ...]：a 沿前进方向的左手边（从 normal 正面看），b 沿 normal；按顺序围成封闭截面。"""
    P, n, N = [Vector(p) for p in pts], len(pts), Vector(normal).normalized()
    seg = [(P[(i + 1) % n] - P[i]).normalized() for i in range(n if closed else n - 1)]
    V, F, m = [], [], len(prof)
    for i in range(n):
        d1 = seg[i - 1] if closed or i else seg[0]
        d2 = seg[i % len(seg)] if closed or i < n - 1 else seg[-1]
        l1, l2 = N.cross(d1), N.cross(d2)
        miter = (l1 + l2) / max(.2, 1 + l1.dot(l2))
        V += [P[i] + miter * a + N * b for a, b in prof]
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        F += [(i * m + k, i * m + (k + 1) % m, j * m + (k + 1) % m, j * m + k) for k in range(m)]
    if not closed:
        F += [tuple(range(m - 1, -1, -1)), tuple((n - 1) * m + k for k in range(m))]
    ob = K.mesh_obj(name, V, F, mat, c)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    if smooth:
        ob.data.shade_smooth()
    return ob


def ogee(w, h, steps=6):
    """常用线脚截面：宽 w（贴墙方向）、凸出 h，带一条 S 形曲面和两道小台阶。"""
    curve = [(w * (.18 + .5 * t), h * (.95 - .55 * (t - math.sin(2 * math.pi * t) / (2 * math.pi) * .9))) for t in np.linspace(0, 1, steps)]
    return [(0, 0), (0, h * .8), (w * .06, h), (w * .16, h), *curve, (w * .74, h * .3), (w * .8, h * .5), (w * .92, h * .5), (w, h * .25), (w, 0)]


class Wall:
    """墙的局部坐标：s 沿墙、z 向上、d 从墙面往屋里。p0→p1 前进时屋里在左手边。"""

    def __init__(self, p0, p1, height, eps=0.):
        self.a, self.h, self.eps = Vector((*p0, 0)), height, eps
        d = Vector((*p1, 0)) - self.a
        self.len, self.u = d.length, d.normalized()
        self.n = Vector((-self.u.y, self.u.x, 0))
        self.rot = math.atan2(self.u.y, self.u.x)

    def at(self, s, z=0., d=0.):
        return self.a + self.u * s + self.n * (d + self.eps) + Vector((0, 0, z + self.eps))

    def build(self, name, thick, holes=(), mat=None, c=None):
        """holes=[(s0, s1, z0, z1), ...]，洞口侧壁自动封好。"""
        S = sorted({0., self.len, *(x for h in holes for x in h[:2])})
        Z = sorted({0., self.h, *(x for h in holes for x in h[2:])})
        e = 1e-6
        solid = {(i, j) for i in range(len(S) - 1) for j in range(len(Z) - 1)
                 if not any(h[0] - e <= S[i] and S[i + 1] <= h[1] + e and h[2] - e <= Z[j] and Z[j + 1] <= h[3] + e for h in holes)}
        V, F = [], []

        def quad(*q):
            F.append(tuple(range(len(V), len(V) + 4)))
            V.extend(self.at(*p) for p in q)
        for i, j in solid:
            a, b, lo, hi = S[i], S[i + 1], Z[j], Z[j + 1]
            quad((b, lo, 0), (a, lo, 0), (a, hi, 0), (b, hi, 0))
            quad((a, lo, -thick), (b, lo, -thick), (b, hi, -thick), (a, hi, -thick))
            for near, q in (((i - 1, j), ((a, lo, 0), (a, lo, -thick), (a, hi, -thick), (a, hi, 0))),
                            ((i + 1, j), ((b, lo, -thick), (b, lo, 0), (b, hi, 0), (b, hi, -thick))),
                            ((i, j - 1), ((a, lo, 0), (b, lo, 0), (b, lo, -thick), (a, lo, -thick))),
                            ((i, j + 1), ((a, hi, -thick), (b, hi, -thick), (b, hi, 0), (a, hi, 0)))):
                if near not in solid:
                    quad(*q)
        return K.mesh_obj(name, V, F, mat, c)

    def rect(self, name, s0, s1, z0, z1, prof, mat, c=None, d=0.):
        """墙上一圈矩形线框（护墙板、门板线）；截面的 a 朝框内。"""
        return sweep(name, [self.at(s1, z0, d), self.at(s0, z0, d), self.at(s0, z1, d), self.at(s1, z1, d)], prof, self.n, True, mat, c)

    def run(self, name, s0, s1, z, prof, mat, c=None):
        """水平线（踢脚、腰线）：截面 a 朝上，b 朝屋里。"""
        return sweep(name, [self.at(s1, z), self.at(s0, z)], prof, self.n, False, mat, c)

    def casing(self, name, s0, s1, top, prof, mat, c=None):
        """门窗套：落地的倒 U 形，截面的 a 朝洞外。"""
        return sweep(name, [self.at(s1, 0), self.at(s1, top), self.at(s0, top), self.at(s0, 0)], prof, self.n, False, mat, c)

    def box(self, name, s, z, d, size, **k):
        """贴墙的方块：size=(沿墙, 离墙厚度, 高)，(s, z, d) 是中心。"""
        return K.box(name, size, self.at(s, z, d), (0, 0, self.rot), **k)

    def knob(self, name, prof, s, z, d, mat, c=None, seg=24):
        """从墙面/门面往屋里长出来的车削件（拉手、插销钮）。"""
        q = self.n.to_track_quat('Z', 'Y').to_euler()
        return K.lathe(name, prof, seg, mat, c, loc=self.at(s, z, d), rot=q)

    def arch(self, name, s, z0, w, h, prof, mat, c=None, d=0., seg=14):
        """圆拱窗套/门套：洞宽 w、总高 h（含半圆），底在 z0；截面 a 朝洞外、b 朝外凸。"""
        r, y = w / 2, z0 + h - w / 2
        pts = [self.at(s + r, z0, d)] + [self.at(s + r * math.cos(k * math.pi / seg), y + r * math.sin(k * math.pi / seg), d) for k in range(seg + 1)] + [self.at(s - r, z0, d)]
        return sweep(name, pts, prof, self.n, False, mat, c)

    def plate(self, name, pts, thick, mat, c=None, d=0.):
        """墙上一块任意轮廓的板：pts=[(s, z), ...]，从 d 往外凸 thick。拱形窗芯、山花、盾形板都用它。"""
        n = len(pts)
        V = [self.at(s, z, d) for s, z in pts] + [self.at(s, z, d + thick) for s, z in pts]
        F = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
        ob = K.mesh_obj(name, V, F, mat, c)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(ob.data)
        bm.free()
        K.ubox(ob)
        return ob


def outer_walls(x0, y0, x1, y1, h):
    """长方形建筑的四面外墙，d 朝外。返回 南 西 北 东。
    每面错开一两毫米：外转角上相邻两面的零件会完全重合，Cycles 会把重合面渲成黑块。"""
    c = ((x1, y0), (x0, y0)), ((x0, y0), (x0, y1)), ((x0, y1), (x1, y1)), ((x1, y1), (x1, y0))
    return [Wall(p, q, h, .0015 * (k + 1)) for k, (p, q) in enumerate(c)]


def arch_pts(s, z0, w, h, seg=14, tip=0.):
    """圆拱轮廓点（给 Wall.plate）；tip>0 时顶上带尖，像俄式的 kokoshnik。"""
    r, y = w / 2, z0 + h - w / 2
    top = [(s + r * math.cos(k * math.pi / seg), y + r * math.sin(k * math.pi / seg) + tip * max(0, 1 - abs(k / seg - .5) * 5) ** 1.6) for k in range(seg + 1)]
    return ([(s + r, z0)] if h > r else []) + top + ([(s - r, z0)] if h > r else [])


def onion(name, r, mat, c=None, loc=(0, 0, 0), ribs=0, seg=72, twist=0.):
    """洋葱顶：r 是最宽处半径，脚在 loc，高约 2.75r。ribs>0 带瓜棱，twist 让棱拧着走。返回尖顶高度。"""
    prof = [(.72, 0), (.80, .06), (.92, .22), (.99, .42), (1, .6), (.96, .82), (.86, 1.06), (.7, 1.3), (.5, 1.54), (.32, 1.78), (.19, 2.02), (.1, 2.3), (.05, 2.55), (.03, 2.75)]
    P = []
    for i in range(len(prof) - 1):
        p = [prof[max(0, min(len(prof) - 1, i + k))] for k in (-1, 0, 1, 2)]
        for t in (0, .25, .5, .75):
            P.append(tuple(.5 * (2 * p[1][k] + (p[2][k] - p[0][k]) * t + (2 * p[0][k] - 5 * p[1][k] + 4 * p[2][k] - p[3][k]) * t * t + (3 * p[1][k] - p[0][k] - 3 * p[2][k] + p[3][k]) * t ** 3) for k in (0, 1)))
    ob = K.lathe(name, [(a * r, z * r) for a, z in P] + [(0, 2.76 * r)], seg, mat, c, loc=loc)
    if ribs:
        for v in ob.data.vertices:
            a, q = math.atan2(v.co.y, v.co.x), math.hypot(v.co.x, v.co.y)
            k = 1 + .07 * (abs(math.cos((a + twist * v.co.z / r) * ribs / 2)) - .6)
            v.co.x, v.co.y = v.co.x * k, v.co.y * k
    return loc[2] + 2.75 * r


def orthodox_cross(name, h, mat, c=None, loc=(0, 0, 0), rz=0.):
    """东正教十字：上短横、中长横、下斜横。"""
    t, u = h * .045, Vector((math.cos(rz), math.sin(rz), 0))
    K.box(name, (t, t, h), Vector(loc) + Vector((0, 0, h / 2)), (0, 0, rz), mat, c, bev=t * .2)
    for z, w, tilt in ((.86, .24, 0), (.68, .54, 0), (.34, .32, .42)):
        K.box(name, (h * w, t * .9, t), Vector(loc) + Vector((0, 0, h * z)), (0, tilt, rz), mat, c, bev=t * .2)


def cushion(name, size, r=.06, puff=.03, mat=None, c=None, loc=(0, 0, 0), rot=(0, 0, 0), wrinkle=.004, seed=0, n=18, sag=0., crease=0.):
    """圆角软垫（沙发坐垫、靠垫、床垫）。r 圆角半径，puff 正反面鼓起多少。
    sag：坐出来的凹陷深度；crease：布面折痕深度（两者要 n≥40 才细得下来）。没有坐痕的沙发一眼就是新的。"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=n, use_grid_fill=True)
    h = [x / 2 for x in size]
    r = min(r, *(x * .98 for x in h))
    flat = min(range(3), key=lambda i: size[i])
    off = Vector((seed * 3.1, seed * 5.7, seed * 1.3))
    # 把网格线往圆角处挤，否则大垫子的圆角只分到一两格
    knee = [1 - min(.45, 1.2 * r / x) for x in h]
    for v in bm.verts:
        u = v.co.copy()
        p = Vector()
        for i in range(3):
            t, k0 = abs(u[i]), .62
            t = t / k0 * knee[i] if t < k0 else knee[i] + (t - k0) / (1 - k0) * (1 - knee[i])
            p[i] = math.copysign(t, u[i]) * h[i]
        q = Vector([max(-(h[i] - r), min(h[i] - r, p[i])) for i in range(3)])
        e = p - q
        if e.length > 1e-9:
            p = q + e.normalized() * r
        a, b = [i for i in range(3) if i != flat]
        p[flat] += u[flat] * puff * (1 - u[a] ** 2) * (1 - u[b] ** 2)
        if sag and u[flat] > 0:
            ca, cb = .25 * math.sin(seed * 2.1), .12 * math.cos(seed * 3.3)
            p[flat] -= sag * u[flat] * math.exp(-((u[a] - ca) ** 2 * 2.2 + (u[b] - cb) ** 2 * 2.6))
        if crease:
            q = p * 3.2 + off
            fold = abs(noise.noise(Vector((q.x * 1.6, q.y * .8, q.z)) + noise.noise_vector(q) * .9))
            p[flat] -= math.copysign(crease * max(0, 1 - fold * 7) ** 1.5 * (.3 + .7 * max(abs(u[a]), abs(u[b]))), u[flat]) * min(1, abs(u[flat]) * 1.5)
        k = p * 5 + off
        v.co = p + Vector((noise.noise(k), noise.noise(k + Vector((9, 0, 0))), noise.noise(k + Vector((0, 9, 0))))) * wrinkle
    return K.place(K.from_bm(name, bm, mat, c, smooth=True), loc, rot)


def pillow(name, w, h, t, mat=None, c=None, loc=(0, 0, 0), rot=(0, 0, 0), chop=.06, seed=0, n=28):
    """抱枕：四角尖、边中间内收；chop 是顶边中间凹下去多少。立在 XZ 平面，底边中点在 loc。"""
    V, F = [], []
    off = Vector((seed * 4.7, seed * 2.9, 0))
    for side in (1, -1):
        base = len(V)
        for j in range(n + 1):
            for i in range(n + 1):
                u, v = i / n * 2 - 1, j / n * 2 - 1
                x = u * w / 2 * (1 - .07 * (1 - v * v))
                z = v * h / 2 * (1 - .07 * (1 - u * u))
                y = side * t / 2 * ((1 - abs(u) ** 2.6) * (1 - abs(v) ** 2.6)) ** .55
                if v > 0:
                    z -= chop * v ** 2 * math.exp(-(u * 2.6) ** 2)
                y += noise.noise(Vector((u * 2.2, v * 2.2, side * 3)) + off) * .016 * ((1 - u * u) * (1 - v * v)) ** .5
                V.append((x, y, z + h / 2))
        for j in range(n):
            for i in range(n):
                q = (base + j * (n + 1) + i, base + j * (n + 1) + i + 1, base + (j + 1) * (n + 1) + i + 1, base + (j + 1) * (n + 1) + i)
                F.append(q if side < 0 else q[::-1])
    ob = K.mesh_obj(name, V, F, mat, c, smooth=True)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(ob.data)
    bm.free()
    return K.place(ob, loc, rot)


def curtain(name, width, height, mat, c=None, loc=(0, 0, 0), rot=0., folds=7, depth=.07, seed=0):
    """一幅垂帘，沿局部 X 展开，loc 是底边中点；上紧下松，褶子不等宽。"""
    rng = random.Random(seed)
    phase, f2 = rng.uniform(0, 6), rng.uniform(1.4, 2.1)

    def fn(u, v):
        w = folds * 2 * math.pi * (u + .035 * math.sin(2 * math.pi * f2 * u + phase))
        amp = depth * (.45 + .55 * (1 - v) ** .6) * (.8 + .3 * math.sin(5 * u + phase))
        x = (u - .5) * width * (1 + .06 * (1 - v)) + .012 * math.sin(w * 2 + phase)
        y = amp / 2 * math.sin(w) + .012 * noise.noise(Vector((u * 6, v * 3, seed)))
        return x, y, v * height
    ob = K.grid(name, width * 1.8, height, folds * 14, 36, mat, c, fn, True, tile=mat.get('tile', 1.))
    K.solidify(ob, .0025)
    return K.place(ob, loc, (0, 0, rot))


def books(name, length, mats, page, c=None, loc=(0, 0, 0), rz=0., height=(.19, .27), depth=(.13, .18), seed=0, lean=True):
    """一排竖立的书，沿局部 +X 从 loc 排开，书脊朝 -Y 并对齐在 y=0。返回实际长度。"""
    rng, x = random.Random(seed), 0.
    base = K.empty(name, loc, (0, 0, rz), c)
    while True:
        t, h, d = rng.uniform(.014, .042), rng.uniform(*height), rng.uniform(*depth)
        if x + t > length:
            break
        # 最后一本靠在前一本上
        tip = lean and x + t + .06 > length and x > .1
        ang = -.16 if tip else 0
        turn = K.Euler((0, ang, 0)).to_matrix()
        foot = Vector((x + (h * .16 if tip else 0), 0, 0))
        for part, size, y, m in (('cover', (t, d, h), d / 2, rng.choice(mats)), ('pages', (t - .005, d - .006, h - .003), d / 2 + .0045, page)):
            o = K.box(f'{name}_{part}', size, mat=m, c=c, bev=.002 if part == 'cover' else 0, seg=1)
            K.parent(o, base)
            o.location = foot + turn @ Vector((t / 2, y, h / 2 + (.003 if part == 'pages' else 0)))
            o.rotation_euler = (0, ang, 0)
        x += t + rng.uniform(0, .0015) + (h * .16 if tip else 0)
        if tip:
            break
    return x


def flat_books(name, loc, mats, page, c=None, rz=0., count=3, size=(.24, .31), seed=0):
    """一摞平放的大开本，底在 loc。返回顶面高度。"""
    rng, z = random.Random(seed), loc[2]
    for i in range(count):
        t, a, s = rng.uniform(.018, .035), rz + rng.uniform(-.14, .14), 1 - i * .07
        w, d, m = size[1] * s, size[0] * s, mats[i % len(mats)]
        for zz in (z + .0015, z + t - .0015):
            K.box(f'{name}_board', (w, d, .003), (loc[0], loc[1], zz), (0, 0, a), m, c, bev=.001, seg=1)
        K.box(f'{name}_spine', (w, .003, t), (loc[0] + math.sin(a) * d / 2, loc[1] - math.cos(a) * d / 2, z + t / 2), (0, 0, a), m, c, bev=.001, seg=1)
        K.box(f'{name}_pages', (w - .008, d - .008, t - .006), (loc[0], loc[1], z + t / 2), (0, 0, a), page, c, bev=0)
        z += t
    return z


def shelf(name, x0, x1, z, h, y, covers, page, c=None, seed=0, depth=.26):
    """住过人的一层书：高低成组、成套的、歪着靠的、横插在顶上的、躺成一摞的，都塞在 x0–x1、净高 h 里，书脊朝 -Y、对齐 y。
    covers=(材质, 列, 行)：书脊图集，每格左 1/8 是封面底色，其余是书脊。整层一个物体。返回留给摆件的空位 [(x, 宽, z, 净高)]。"""
    mat, cols, rows = covers
    rng = random.Random(seed)
    V, F, UV, MI, spots = [], [], [], [], []

    def quad(M4, pts, uv, mi):
        F.append(tuple(range(len(V), len(V) + 4)))
        V.extend(M4 @ Vector(p) for p in pts)
        UV.extend(uv)
        MI.append(mi)

    def block(M4, a, b, mi, uv):
        X, Y, Z = zip(a, b)
        for q in (((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)), ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)),
                  ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)), ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0))):
            quad(M4, [(X[i], Y[j], Z[k]) for i, j, k in q], [(uv[0] + uv[2] * j, uv[1] + uv[3] * k) for i, j, k in q], mi)

    def book(M4, t, hh, d, cell):
        cu, cv = (cell % cols) / cols, (cell // cols) / rows
        edge = (cu + .01 / cols, cv + .02 / rows, .1 / cols, .96 / rows)
        round_, n = min(.006, t * .22), 6
        for i in range(n):
            a, b = i / n, (i + 1) / n
            ya, yb = (-round_ * (1 - (2 * k - 1) ** 2) for k in (a, b))
            U = [cu + (.125 + .875 * k) / cols for k in (a, b)]
            quad(M4, [(a * t, ya, 0), (b * t, yb, 0), (b * t, yb, hh), (a * t, ya, hh)], [(U[0], cv), (U[1], cv), (U[1], cv + 1 / rows), (U[0], cv + 1 / rows)], 0)
        for a, b in ((0, .0022), (t - .0022, t)):
            block(M4, (a, 0, 0), (b, d, hh), 0, edge)
        block(M4, (.0022, .001, .003), (t - .0022, d - .005, hh - .003), 1, (0, 0, 1, 1))

    size = lambda hb: (rng.uniform(.011, .045), hb * rng.uniform(.82, 1.), min(depth, rng.uniform(.12, .2)))
    move = K.Matrix.Translation
    x, was_gap = x0 + .004, True
    while x < x1 - .02:
        kind = rng.random()
        room = x1 - x
        if not was_gap and kind < .24 and room > .13:
            w = min(room, rng.uniform(.13, .23))
            spots.append((x + w / 2, w, z, h))
            x, was_gap = x + w, True
            continue
        if kind > .84 and room > .24:
            w, zz = min(room, rng.uniform(.22, .29)), z
            for _ in range(rng.randint(3, 7)):
                t, hh, d = rng.uniform(.013, .04), w * rng.uniform(.75, .97), rng.uniform(.14, .2)
                if zz + t > z + h * .72:
                    break
                book(move((x + (w - hh) * rng.random(), y + rng.uniform(0, .03), zz + t)) @ K.Matrix.Rotation(rng.uniform(-.06, .06), 4, 'Z') @ K.Matrix.Rotation(math.pi / 2, 4, 'Y'), t, hh, d, rng.randrange(cols * rows))
                zz += t
            if z + h - zz > .09:
                spots.append((x + w / 2, w * .6, zz, z + h - zz))
            x, was_gap = x + w + .006, False
            continue
        end, hb, start, tall = min(x1, x + rng.uniform(.2, .55)), min(h - .015, rng.uniform(.185, .29)), x, 0.
        series = [rng.randrange(cols * rows), *size(hb)] if rng.random() < .22 else None
        left = rng.randint(4, 8)
        while True:
            t, hh, d = series[1:] if series and left > 0 else size(hb)
            cell = series[0] if series and left > 0 else rng.randrange(cols * rows)
            left -= 1
            if x + t > end:
                break
            book(move((x, y + rng.uniform(0, .022) + (.03 if rng.random() < .06 else 0), z)), t, hh, d, cell)
            x, tall = x + t + rng.uniform(0, .0012), max(tall, hh)
        if x1 - x > .1 and rng.random() < .75:                    # 末尾一两本歪着靠过来
            for _ in range(rng.randint(1, 2)):
                t, hh, d = size(hb)
                a = rng.uniform(.1, .24)
                if x + hh * math.sin(a) + t > x1:
                    break
                book(move((x + hh * math.sin(a) + .001, y + rng.uniform(0, .02), z)) @ K.Matrix.Rotation(-a, 4, 'Y'), t, hh, d, rng.randrange(cols * rows))
                x += hh * math.sin(a) * .25 + t / math.cos(a)
            x += hh * math.sin(a) * .8
        if h - tall > .045 and x - start > .24 and rng.random() < .5:
            zz = z + tall
            for _ in range(rng.randint(1, 3)):
                t, hh, d = rng.uniform(.012, .028), rng.uniform(.17, .23), rng.uniform(.12, .17)
                if zz + t > z + h - .008:
                    break
                book(move((start + .01 + (x - start - .02 - hh) * rng.random() * .6, y + rng.uniform(.005, .03), zz + t)) @ K.Matrix.Rotation(math.pi / 2, 4, 'Y'), t, hh, d, rng.randrange(cols * rows))
                zz += t
        was_gap = False
        x += .002
    ob = K.mesh_obj(name, V, F, mat, c, uvs=UV)
    ob.data.materials.append(page)
    ob.data.polygons.foreach_set('material_index', MI)
    return spots


def toss(name, w, h, mat, over, loc, rot=0., bunch=.7, c=None, seed=0, frames=60, thick=.006, stiff=.6, n=70):
    """随手一扔的毯子、毛巾、外套：真跑一遍布料模拟，落在 over 这些物体上。loc 是布中心的起落高度，要高过下面的东西；
    bunch 越小，落下前收得越拢，褶子越多。60 帧约 10–30 秒。"""
    scene = K.bpy.context.scene
    K.bpy.context.view_layer.update()
    ny = max(8, int(n * h / w))

    def fn(u, v):
        x, y = (u - .5) * w * bunch, (v - .5) * h * (.55 + .45 * bunch)
        wav = noise.noise(Vector((u * 3.1, v * 1.4, seed * 3.7)))
        return x + .03 * noise.noise(Vector((v * 3, u, seed))), y, (1 - bunch) * .16 * math.sin(u * 17 + wav * 5) + .05 * noise.noise(Vector((u * 2, v * 3, seed + 9)))
    ob = K.place(K.grid(name, w, h, n, ny, mat, c, fn, True, tile=mat.get('tile', 1.)), loc, (0, 0, rot))
    hit = [o.copy() for o in over]
    for o in hit:
        o.data = o.data.copy()
        scene.collection.objects.link(o)
        o.modifiers.new('hit', 'COLLISION')
        o.collision.thickness_outer, o.collision.cloth_friction = .006, 25
    m = ob.modifiers.new('cloth', 'CLOTH')
    m.settings.quality, m.settings.mass, m.settings.air_damping = 8, .35, 2
    m.settings.bending_stiffness = stiff
    m.collision_settings.distance_min, m.collision_settings.collision_quality = .006, 3
    m.collision_settings.use_self_collision, m.collision_settings.self_distance_min = True, .005
    m.point_cache.frame_end = frames
    was = scene.frame_current
    for f in range(1, frames + 1):
        scene.frame_set(f)
    me = K.bpy.data.meshes.new_from_object(ob.evaluated_get(K.bpy.context.evaluated_depsgraph_get()))
    ob.modifiers.clear()
    ob.data = me
    for o in hit:
        K.bpy.data.objects.remove(o)
    scene.frame_set(was)
    me.shade_smooth()
    K.solidify(ob, thick, 1)
    K.subsurf(ob, 1)
    return ob


def drape(name, path, width, mat, c=None, loc=(0, 0, 0), rot=0., thick=.006, fringe=0., seed=0):
    """搭在扶手、椅背上的毯子。path=[(y, z), ...] 是它贴着走的侧面轮廓（局部 YZ），宽度沿局部 X；
    点按 y 从小到大写（外侧下端 → 翻过顶 → 里侧），布总在行进方向的左边。"""
    P = [Vector((0, *p)) for p in path]
    L = [0.]
    for a, b in zip(P, P[1:]):
        L.append(L[-1] + (b - a).length)

    def along(t):
        s = t * L[-1]
        i = next((k for k in range(1, len(L)) if s <= L[k]), len(L) - 1)
        return P[i - 1].lerp(P[i], (s - L[i - 1]) / max(1e-9, L[i] - L[i - 1]))

    def fn(u, v):
        # 取前后几点平均，折线变圆弧
        p = sum((along(max(0, min(1, v + k * .012))) for k in (-2, -1, 0, 1, 2)), Vector()) / 5
        q = along(max(0, v - .01)) - along(min(1, v + .01))
        out = Vector((0, q.z, -q.y)).normalized()
        wave = .007 + .006 * math.sin(u * 19 + seed + v * 2) + .005 * noise.noise(Vector((u * 5, v * 7, seed)))
        x = (u - .5) * width * (1 + .06 * noise.noise(Vector((v * 3, seed, 0))))
        return Vector((x, 0, 0)) + p + out * (thick + wave)
    ob = K.grid(name, width, L[-1], 40, 80, mat, c, fn, True, tile=mat.get('tile', 1.))
    K.solidify(ob, thick)
    K.place(ob, loc, (0, 0, rot))
    if fringe:
        rng, n = random.Random(seed), int(width / .012)
        for i in range(n):
            p = fn((i + .5) / n, 0.)
            q = K.tube(f'{name}_fringe', [p, p + Vector((rng.uniform(-.004, .004), rng.uniform(-.003, .003), -fringe * .5)), p + Vector((rng.uniform(-.01, .01), rng.uniform(-.006, .006), -fringe))], .0016, mat, c, res=4, sub=2)
            K.parent(q, ob)
    return ob


def pile(name, lie, w, h, tex, c, loc=(0, 0, 0), rz=0., length=.009, gap=.0052, radius=.0013, lean=.6, seed=0, vary=.16, lift=.62):
    """地毯的真绒：毛发曲线，一根一根按图案取色，几十万根也只占一个物体。
    lie(u, v) 和铺地毯用的 K.grid 是同一个函数；tex 是地毯图案的路径。放在绒上的东西要比毯面高出约 length。"""
    rng = np.random.default_rng(seed)
    nx, ny = int(w / gap), int(h / gap)
    n = nx * ny
    u = ((np.arange(n) % nx + rng.uniform(0, 1, n)) / nx).clip(.002, .998)
    v = ((np.arange(n) // nx + rng.uniform(0, 1, n)) / ny).clip(.002, .998)
    root = np.array([lie(a, b) for a, b in zip(u.tolist(), v.tolist())], 'f4')
    im = bpy.data.images.load(tex, check_existing=True)
    iw, ih = im.size
    px = np.empty(iw * ih * 4, 'f4')
    im.pixels.foreach_get(px)
    col = px.reshape(ih, iw, 4)[(v * ih).astype(int), (u * iw).astype(int), :3]
    col = np.where(col <= .04045, col / 12.92, ((col + .055) / 1.055) ** 2.4)
    col = col.clip(0, 1) ** lift                            # 绒根互相遮挡会变暗，先提亮补回来
    col = col * (1 + rng.uniform(-vary, vary, (n, 1)))
    # 倒向成片变化：吸过尘、踩过的地方朝不同方向倒
    way = 2.2 * np.sin(u * 7.1 + 1.3 * np.sin(v * 5.3)) + 1.7 * np.cos(v * 6.7 + seed) + rng.normal(0, .8, n)
    k = length * rng.uniform(.75, 1.15, n)
    off = np.stack([np.cos(way) * lean, np.sin(way) * lean, np.ones(n)], 1) * k[:, None]
    pts = np.stack([root, root + off * (.35, .35, .6), root + off * (1, 1, .92)], 1).astype('f4')
    hc = bpy.data.hair_curves.new(name)
    hc.add_curves([3] * n)
    hc.points.foreach_set('position', pts.ravel())
    hc.points.foreach_set('radius', np.tile(np.array([1, 1, .55], 'f4') * radius, n))
    at = hc.attributes.new('tint', 'FLOAT_COLOR', 'CURVE')
    at.data.foreach_set('color', np.concatenate([col, np.ones((n, 1))], 1).astype('f4').ravel())
    m = bpy.data.materials.new('PILE_' + name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED')
    b.inputs['Roughness'].default_value = .95
    b.inputs['Specular IOR Level'].default_value = .15
    a = nt.nodes.new('ShaderNodeAttribute')
    a.attribute_name = 'tint'
    nt.links.new(a.outputs['Color'], b.inputs['Base Color'])
    hc.materials.append(m)
    o = bpy.data.objects.new(name, hc)
    c.objects.link(o)
    o.location, o.rotation_euler = loc, (0, 0, rz)
    bpy.context.scene.cycles_curves.shape = 'RIBBONS'
    return o
