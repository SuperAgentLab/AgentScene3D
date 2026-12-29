"""水榭、六角亭、西廊、曲桥。"""
import math
import numpy as np
from lib import core as K, garden as G, mat as M
from mod_shell import HALL, LAND, PAV, TEX, WX, mats

HF, PF, CF = .95, .86, .74                       # 水榭、亭子、廊子的地面高度


def column(name, x, y, z0, z1, m, c, r=.095):
    """木柱 + 石础。"""
    K.lathe(name + '_base', [(0, z0 - .01), (r * 1.55, z0 - .01), (r * 1.75, z0 + .05), (r * 1.6, z0 + .1), (r * 1.15, z0 + .13), (0, z0 + .13)], 24, m['stone'], c, loc=(x, y, 0))
    K.lathe(name, [(r * 1.02, z0 + .12), (r, z0 + .8), (r * .98, z1)], 20, m['wood'], c, loc=(x, y, 0))


def bay(bag, a, b, z1, h=.34, cell=.14, drop=.5, out=None):
    """两柱之间的挂落。"""
    a, b = np.array(a, float), np.array(b, float)
    L = np.linalg.norm(b - a)
    ax = np.array([*(b - a) / L, 0])
    nn = np.array([-ax[1], ax[0], 0])
    G.bars(bag, G.fret(L - .2, h, cell, drop), (np.array([*a, z1]) + ax * .1, ax, nn), .024, .04, int(L * 100))


def beam(bag, a, b, z, w=.11, h=.2):
    G.ribbon(bag, [(*a, z), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z), (*b, z)], w, h)


def seat(m, c, name, a, b, z, bag, out=None, h=.42, d=.34, rest=True):
    """坐凳：石/木墩 + 坐板，外侧吴王靠。"""
    a, b = np.array(a, float), np.array(b, float)
    L = np.linalg.norm(b - a)
    t = (b - a) / L
    rz = math.atan2(t[1], t[0])
    K.box(name, (L, d, .055), (*(a + b) / 2, z + h), (0, 0, rz), m['wood'], c, bev=.012)
    G.bars(bag, G.rail(L, h - .06, .2), (np.array([*a, z + .01]), np.array([*t, 0]), np.array([-t[1], t[0], 0])), .026, .036, int(L * 77))
    if rest:
        o = np.array(out, float)
        G.beauty_rest(bag, a + o * d * .42, b + o * d * .42, o, z + h + .02, .46)


def hall(c, m):
    X, Y = [-7.1, -5.2, -3.2, -1.3], [6.45, 10.35]
    cx, cy = HALL
    K.box('hall_floor', (6.5, 4.6, .2), (cx, cy, HF - .1), mat=m['stone'], c=c, bev=.015)
    K.box('hall_tiles', (6.2, 4.3, .02), (cx, cy, HF + .006), mat=M.aged(M.ph('floor_brick', 'granite_tile', 2., sat=.4, tint=(.95, .95, .93), rough=.75), patch=.5, grime=.5), c=c, bev=.002)
    for i, x in enumerate((-7.2, -5.2, -3.2, -1.2)):
        K.box(f'hall_pier{i}', (.34, .34, 1.7), (x, 6.35, .0), mat=m['stone'], c=c, bev=.02, wobble=.008, cuts=3)
    K.box('hall_underbeam', (6.5, .3, .18), (cx, 6.35, HF - .29), mat=m['stone'], c=c, bev=.015)
    K.box('hall_void', (6.6, .1, 1.7), (cx, 7.4, -.1), mat=m['brick_v'], c=c)
    top = 3.95
    for i, x in enumerate(X):
        for j, y in enumerate(Y):
            column(f'hall_col{i}{j}', x, y, HF, top, m, c)
    b, f = G.Bag(), G.Bag()
    for y in Y:
        beam(b, (X[0] - .2, y), (X[-1] + .2, y), top - .12)
        beam(b, (X[0] - .2, y), (X[-1] + .2, y), top - .4, .07, .1)
    for x in X:
        beam(b, (x, Y[0] - .25), (x, Y[1] + .25), top - .05)
    for (x0, x1) in zip(X, X[1:]):
        bay(f, (x0, Y[0]), (x1, Y[0]), top - .45)
        seat(m, c, 'hall_seat', (x0 + .1, Y[0]), (x1 - .1, Y[0]), HF, f, (0, -1))
    for x, o in ((X[-1], (1, 0)), ):
        bay(f, (x, Y[0]), (x, 8.4), top - .45)
        seat(m, c, 'hall_seat_e', (x, Y[0] + .1), (x, 8.3), HF, f, o)
    bay(f, (X[0], Y[0]), (X[0], 8.4), top - .45)
    seat(m, c, 'hall_seat_w', (X[0], 8.3), (X[0], Y[0] + .1), HF, f, (-1, 0))
    b.make('hall_beams', m['wood'], c)
    f.make('hall_fret', m['wood_s'], c)
    # 北墙开大圆窗；东墙半堵，开八角窗
    o, ax, nn = (0, Y[1], 0), (1, 0, 0), (0, -1, 0)
    q = G.shape('round', cx, 2.45, 1.7)
    G.slab('hall_backwall', [(X[0], LAND - .2), (X[-1], LAND - .2), (X[-1], top - .2), (X[0], top - .2)], [q], .2, (o, ax, nn), m['wall_in'], c)
    G.slab('hall_round', G.shape('round', cx, 2.45, 1.88), [G.shape('round', cx, 2.45, 1.68)], .26, (o, ax, nn), m['wood'], c)
    l = G.Bag()
    G.bars(l, G.lattice('ice', G.shape('round', cx, 2.45, 1.7), .3, 5), (o, ax, nn), .03, .05)
    l.make('hall_ice', m['wood_s'], c)
    o, ax, nn = (X[-1], 0, 0), (0, 1, 0), (1, 0, 0)
    G.slab('hall_eastwall', [(8.4, LAND - .2), (Y[1], LAND - .2), (Y[1], top - .2), (8.4, top - .2)], [G.shape('oct', 9.4, 2.4, .95)], .2, (o, ax, nn), m['wall'], c)
    G.slab('hall_oct', G.shape('oct', 9.4, 2.4, 1.1), [G.shape('oct', 9.4, 2.4, .93)], .26, (o, ax, nn), m['brick'], c)
    l = G.Bag()
    G.bars(l, G.lattice('rhomb', G.shape('oct', 9.4, 2.4, .95), .24), (o, ax, nn), .026, .05)
    l.make('hall_oct_lattice', m['wall_in'], c)
    G.hip_gable_roof('hall_roof', 4.05, 3.05, 3.98, 1.95, m['tile'], m['wood_s'], m['board'], m['wall'], c, (cx, cy), g=1.25, seed=2)


def pavilion(c, m):
    cx, cy = PAV
    hexa = lambda r, k: (cx + r * math.cos(math.radians(60 * k)), cy + r * math.sin(math.radians(60 * k)))
    H, top = np.array([0, 0, 0]), 3.45
    flat = lambda r, z, h, name, mat: G.slab(name, [(r * math.cos(a), r * math.sin(a)) for a in np.radians(np.arange(6) * 60)], [], h, ((0, 0, 0), (1, 0, 0), (0, 1, 0)), mat, c)
    for name, r, z, h in (('pav_plinth', 2.02, PF - .1, .2), ('pav_step', 2.2, PF - .36, .34)):       # 平放的六边形板
        ob = flat(r, 0, h, name, m['stone'])
        K.place(ob, (cx, cy, z), (math.pi / 2, 0, 0))
    ob = flat(1.8, 0, .02, 'pav_floor', M.aged(M.ph('floor_brick', 'granite_tile', 2.), patch=.5, grime=.5))
    K.place(ob, (cx, cy, PF + .006), (math.pi / 2, 0, 0))
    for k in range(6):
        column(f'pav_col{k}', *hexa(1.62, k), PF, top, m, c, .085)
        K.box(f'pav_pier{k}', (.4, .4, 1.6), (*hexa(1.75, k), -.2), (0, 0, k), m['stone'], c, bev=.02)
    b, f = G.Bag(), G.Bag()
    for k in range(6):
        p, q = np.array(hexa(1.62, k)), np.array(hexa(1.62, k + 1))
        beam(b, p - (q - p) * .06, q + (q - p) * .06, top - .1, .1, .18)
        beam(b, p, q, top - .34, .06, .08)
        bay(f, p, q, top - .38, .3, .13, .4)
        out = G.unit((p + q) / 2 - np.array(PAV))
        if k not in (1, 4):                                  # 南北两面通桥
            t = G.unit(q - p) * .1
            seat(m, c, f'pav_seat{k}', p + t, q - t, PF, f, out, .42, .32)
    # 顶下的抬梁
    for k in range(3):
        p, q = hexa(1.3, k + .5), hexa(1.3, k + 3.5)
        beam(b, p, q, top + .35, .09, .13)
    b.make('pav_beams', m['wood'], c)
    f.make('pav_fret', m['wood_s'], c)
    z = G.pavilion_roof('pav_roof', 6, 2.18, 3.44, 2.25, m['tile'], m['wood_s'], m['board'], c, PAV, math.radians(30), lift=.55, out=.3, tip=(.45, .72), seed=3)
    K.lathe('pav_finial', [(.0, -.25), (.24, -.2), (.2, .02), (.12, .08), (.17, .16), (.19, .26), (.13, .38), (.06, .44), (.09, .5), (.1, .57), (.05, .67), (.02, .76), (0, .8)], 32, m['tile'], c, loc=(cx, cy, z))


def corridor(c, m):
    y0, n, step, x, xr, top = -7.9, 6, 2.833, -10.85, -11.75, 3.1
    ys = [y0 + i * step for i in range(n + 1)]
    K.box('cor_floor', (1.95, 18.3, .16), (-11.62, .7, CF - .08), mat=m['stone'], c=c, bev=.015)
    K.box('cor_tiles', (1.6, 18.1, .02), (-11.68, .7, CF + .006), mat=M.ph('floor_brick', 'granite_tile', 2.), c=c, bev=.002)
    b, f = G.Bag(), G.Bag()
    for i, y in enumerate(ys):
        column(f'cor_col{i}', x, y, CF, top, m, c, .075)
        beam(b, (x + .15, y), (WX + .1, y), top - .1, .08, .14)
    beam(b, (x, ys[0] - .3), (x, ys[-1] + .3), top - .09, .09, .16)
    for i, (p, q) in enumerate(zip(ys, ys[1:])):
        bay(f, (x, p), (x, q), top - .2, .3, .15, .5)
        if i != 2:                                           # 留一个口下到岸边
            seat(m, c, f'cor_seat{i}', (x, q - .08), (x, p + .08), CF, f, (1, 0), .42, .3, rest=i in (3, 4))
    b.make('cor_beams', m['wood'], c)
    f.make('cor_fret', m['wood_s'], c)
    G.gable_roof('cor_roof', (xr, -8.55), (xr, 9.85), 1.28, 3.08, .78, m['tile'], m['wood_s'], m['board'], c, 7, comb=True)
    # 拐向水榭的一小段
    K.box('cor2_floor', (4.2, 1.8, .16), (-9.3, 9.35, CF - .075), mat=m['stone'], c=c, bev=.015)
    b, f = G.Bag(), G.Bag()
    for i, xx in enumerate((-10.85, -9.1, -7.45)):
        column(f'cor2_col{i}', xx, 8.6, CF, top, m, c, .07)
    beam(b, (-10.85, 8.6), (-7.3, 8.6), top - .09, .09, .16)
    for p, q in ((-10.85, -9.1), (-9.1, -7.45)):
        bay(f, (p, 8.6), (q, 8.6), top - .2, .3, .15, .4)
        seat(m, c, 'cor2_seat', (p + .08, 8.6), (q - .08, 8.6), CF, f, (0, -1), .42, .3, rest=False)
    b.make('cor2_beams', m['wood'], c)
    f.make('cor2_fret', m['wood_s'], c)
    G.slab('cor2_wall', [(-12.6, .3), (-7.1, .3), (-7.1, 3.2), (-12.6, 3.2)], [G.shape('round', -9.2, 2.15, 1.)], .22, ((0, 10.2, 0), (1, 0, 0), (0, -1, 0)), m['wall_in'], c)
    l = G.Bag()
    G.bars(l, G.lattice('coin', G.shape('round', -9.2, 2.15, 1.), .2), ((0, 10.2, 0), (1, 0, 0), (0, -1, 0)), .026, .06)
    l.make('cor2_lattice', m['wall_in'], c)
    G.gable_roof('cor2_roof', (-12.2, 9.4), (-7.35, 9.4), 1.22, 3.04, .72, m['tile'], m['wood_s'], m['board'], c, 8)


def bridge(c, m):
    """三折石板桥，栏杆低到只够坐。"""
    rng, legs = np.random.default_rng(9), [[(4.5, -8.3), (3.3, -5.7), (5.9, -3.1), (5.6, .25)], [(5.6, 3.75), (6.7, 5.7), (6., 8.1)]]
    r, w = G.Bag(), 1.25
    for li, pts in enumerate(legs):
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            a, b = np.array(a), np.array(b)
            d = G.unit(b - a)
            n = np.array([-d[1], d[0]])
            L, rz = np.linalg.norm(b - a) + .34, math.atan2(d[1], d[0])
            for k in (-1, 0, 1):                             # 三条长石并排，缝和高低都有一点出入
                p = (a + b) / 2 + n * k * w / 3
                K.box(f'bridge{li}{i}{k}', (L + rng.uniform(-.05, .05), w / 3 - .012, .17), (*p, .665 + i * .003 + rng.uniform(-.004, .004)), (0, rng.uniform(-.003, .003), rz), m['stone'], c, bev=.014, cuts=4, wobble=.007, seed=int(rng.integers(99)))
            for sg in (-1, 1):
                q0, q1 = a + n * sg * (w / 2 - .05), b + n * sg * (w / 2 - .05)
                m_ = max(1, round(np.linalg.norm(q1 - q0) / 1.35))
                for t in np.linspace(0.04, .96, m_ + 1):
                    K.box('bridge_post', (.13, .13, .42), (*(q0 + (q1 - q0) * t), .95), (0, 0, rz), m['stone'], c, bev=.015)
                e = (q1 - q0) * .02
                G.ribbon(r, [(*(q0 - e), 1.12), (*(q0 + q1) / 2, 1.115), (*(q1 + e), 1.12)], .12, .09)
            if i:
                for sg in (-1, 1):
                    K.box('bridge_pier', (.26, .26, 1.7), (*(a + n * sg * .4), -.26), (0, 0, rz), m['stone'], c, bev=.02)
                K.box('bridge_bent', (.28, 1.3, .16), (*a, .5), (0, 0, rz), m['stone'], c, bev=.02)
    ob = r.make('bridge_rail', m['stone'], c)
    K.bevel(ob, .012)


def build():
    c, m = K.coll('BUILDINGS'), mats()
    hall(c, m)
    pavilion(c, m)
    corridor(c, m)
    bridge(c, m)
