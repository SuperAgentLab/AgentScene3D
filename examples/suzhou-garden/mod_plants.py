"""树、灌木、竹、芭蕉、睡莲、草、落叶、爬藤。原型藏在地下，场上都是共享网格的复制品。"""
import math
import numpy as np
from lib import core as K, garden as G, mat as M, props as P
from mod_shell import EX, GATE, LAND, NY, PAV, SHORE, gz, shore_dist

rng = np.random.default_rng(21)


def shore(f):
    """池边第 f（0..1）处的点和朝水里的方向角。"""
    n = len(SHORE)
    i = int(f * n) % n
    t = SHORE[(i + 1) % n] - SHORE[i - 1]
    return SHORE[i], math.atan2(-t[0], t[1])


def near(x, y):
    """离 (x,y) 最近的池边比例。"""
    return np.linalg.norm(SHORE - (x, y), axis=1).argmin() / len(SHORE)


def hide(obs):
    for o in obs:
        o.location = (0, 0, -40)
    return obs


def trees(c):
    camphor = M.ph('bark_c', 'japanese_camphor_bark', .9, sat=.6, tint=(.8, .78, .72))
    pineb = M.ph('bark_p', 'pine_bark', .8, tint=(.75, .7, .65))
    mapleb = M.ph('bark_m', 'trident_maple_bark', .7, sat=.5, tint=(.75, .74, .7))
    green = G.leaf('LF_camphor', ['#1d2c12', '#2f431a', '#475a22', '#6d7430'], .35)
    red = G.leaf('LF_maple', ['#43160f', '#6e2314', '#8a3b1b', '#7d6a2c'], .4)
    hack = G.leaf('LF_hack', ['#4a5a20', '#6c7228', '#978333', '#a8842f'], .5)
    pine = G.leaf('LF_pine', ['#15231a', '#22351f', '#324425', '#5c5a30'], .15)
    osm = G.leaf('LF_osm', ['#16260f', '#263a16', '#3a4d1e', '#4d5a28'], .22)
    # 墙外大树：两棵原型，围着园子摆
    a = G.tree('camphor_a', [(0, 0, 0), (.15, .1, 1.8), (-.1, .3, 3.6), (.3, .2, 5.2)], [(0, 0, 7.6, 2.6, 2.4, 1.7), (-2, .6, 6.3, 1.8, 1.7, 1.2), (2.2, -.4, 6.5, 1.8, 1.8, 1.2), (.3, 1.8, 6., 1.7, 1.5, 1.1), (.2, -1.9, 6.1, 1.6, 1.6, 1.1)], camphor, green, 'oval', .105, 34, 2500, c, 31, droop=.15, step=.17, kill=.27)
    b = G.tree('camphor_b', [(0, 0, 0), (-.2, .1, 1.5), (.2, -.1, 3.2), (-.1, .1, 4.6)], [(.2, 0, 6.6, 2., 2., 1.6), (-1.5, -.8, 5.4, 1.5, 1.6, 1.1), (1.7, .6, 5.7, 1.6, 1.5, 1.1), (-.4, 1.6, 5.1, 1.4, 1.3, .9)], mapleb, hack, 'oval', .095, 28, 1900, c, 32, droop=.2, step=.16, kill=.26, keep=.85)
    for k, x, y, s in ((0, .8, 21.6, 1.15), (1, 4.2, 20.2, 1.), (0, 17.6, 17.5, 1.2), (0, -15.2, 14.6, 1.), (0, 18.6, 5.2, 1.05), (1, 18.2, 10.6, 1.1), (1, 18.4, -1.6, 1.), (0, 18.8, -8., 1.15), (0, -20.5, 9.5, 1.1),
                       (1, -15.8, -9.5, 1.), (0, -21.5, -7.5, 1.2), (1, 6, -18.5, 1.1), (0, -4, -19.5, 1.1), (0, 14, 25, 1.2), (0, -7, 28, 1.2), (1, 23, 1, 1.2), (0, 23, 14, 1.3), (0, -3.2, 27.5, 1.5), (0, 3.2, 26, 1.45), (0, 9, 30, 1.6), (0, -13.5, 28, 1.5), (0, 20, 20, 1.45), (0, 22.5, 8, 1.5), (0, 22.5, -4.5, 1.45), (0, -19, 17, 1.4), (0, -23, 2, 1.5), (0, -17, -15, 1.3), (0, 17.5, -14, 1.3)):
        G.moved((a, b)[k], (x, y, -.2), rng.uniform(0, 6.28), s, c)
    hide(a + b)
    # 南岸朴树，枝条伸进 hero 画面左上角
    G.moved(G.tree('hackberry', [(0, 0, 0), (.1, .5, 1.3), (.35, 1.6, 2.6), (.9, 3.2, 3.5), (1.3, 4.6, 3.9)], [(1.6, 5.6, 4.15, 1.5, 1.4, .5), (-.8, 1.4, 5.0, 1.7, 1.5, .8), (.2, 6.8, 3.9, 1.3, 1.2, .42), (.3, 3.6, 4.9, 1.6, 1.4, .6), (2.4, 7.4, 3.75, .8, .9, .3)], mapleb, hack, 'oval', .068, 30, 1900, c, 33, droop=.35, step=.13, kill=.21, keep=.8), (-5.6, -11.6, .5), 0, 1, c, True)
    # 红枫：石峰东侧，斜向水面
    G.moved(G.tree('maple', [(0, 0, 0), (-.1, -.12, .7), (-.28, -.4, 1.5), (-.4, -.85, 2.1)], [(-.5, -1.1, 3.1, 1.35, 1.3, .5), (.6, -.3, 3.5, 1.2, 1.1, .55), (-1.5, -.6, 2.6, .85, .9, .32), (-.1, -2., 2.5, .9, .85, .3), (.1, .6, 2.9, .9, .8, .4)], mapleb, red, 'maple', .047, 24, 1700, c, 34, up=1.1, droop=.25, step=.1, kill=.17, tip=.003), (7.7, 9.5, .55), 0, 1.12, c, True)
    # 黑松：东岸，树冠一层一层
    G.moved(G.tree('pine', [(0, 0, 0), (-.25, .05, .8), (-.1, -.15, 1.7), (-.75, -.1, 2.6), (-.65, .05, 3.5), (-1., .1, 4.1)], [(-1., 0, 4.35, 1.1, 1.05, .22), (-2., -.5, 3.45, 1., .9, .18), (.35, .5, 3.2, 1., .9, .18), (-1.5, .8, 2.75, .85, .8, .16), (.3, -.7, 2.4, .85, .75, .15)], pineb, pine, 'needle', .12, 15, 1200, c, 35, up=.9, step=.11, kill=.19, tip=.004), (10.5, 1.2, .5), .5, 1.08, c, True)
    # 桂花：水榭东北角
    o = G.tree('osmanthus', [(0, 0, 0), (.05, .02, .6), (.1, .05, 1.3)], [(.1, 0, 2.6, 1.05, .95, 1.15), (-.5, .2, 2., .7, .7, .7), (.6, -.1, 2.1, .7, .7, .7)], camphor, osm, 'oval', .08, 26, 1000, c, 36, step=.12, kill=.2)
    G.moved(o, (9.6, 11.3, .55), .7, 1.05, c)
    G.moved(o, (-2.2, 11.5, .55), 2.6, .95, c)
    G.moved(o, (12.8, -3.5, .7), 4., 1.1, c)
    G.moved(o, (13.4, 4.2, .7), 1.4, 1.35, c)
    G.moved(o, (12.2, -7.6, .7), 5.4, 1.2, c)
    G.moved(o, (-11.6, 11.4, .6), 3., 1.25, c)
    G.moved(o, (-9.2, -12.3, .7), 2.2, .8, c)
    G.moved(o, (-11.3, -10.2, .7), 4.4, .75, c)
    G.moved(o, (-10.2, -11.4, .7), 1., 1., c, True)


def bamboos(c):
    culm = M.aged(G.varied(M.plain('culm', (.085, .11, .04), .42), .3, .03, .2), patch=.5, dust=.2)
    lf = G.leaf('LF_bamboo', ['#33471c', '#4e6427', '#75803a', '#a59a50'], .5)
    pro = [G.bamboo(f'bamboo{i}', h, .024, culm, lf, c, 50 + i, l) for i, (h, l) in enumerate(((5.6, .3), (6.3, .42), (4.9, .25), (6.9, .5)))]
    spots = [(x, y) for x, y in zip(rng.uniform(-4, 8, 46), rng.uniform(14.4, 16.7, 46)) if not 0 < x < 2.4 or y > 15.9]
    spots += [(rng.normal(11.2, .5), rng.uniform(11.4, 12.)) for _ in range(9)] + [(rng.normal(-11.9, .3), rng.uniform(13.2, 16)) for _ in range(7)] + [(rng.uniform(12.6, 14.3), rng.normal(-9, 1.2)) for _ in range(14)]
    for x, y in spots:
        G.moved(pro[rng.integers(4)], (x, y, .5), rng.uniform(0, 6.28), rng.uniform(.72, 1.08), c)
    for p in pro:
        hide(p)


def low(c):
    green = G.leaf('LF_azalea', ['#1c2a12', '#2d3f1a', '#435325', '#6a5a2c'], .25)
    jas = G.leaf('LF_jasmine', ['#2b3f18', '#415a21', '#5f7430', '#8a8a3c'], .4)
    grass = G.leaf('LF_ophiopogon', ['#15220f', '#223217', '#33451f', '#55592c'], .25)
    reed = G.leaf('LF_reed', ['#3c4d20', '#5b6a2c', '#8a8440', '#a08a4c'], .4)
    ban = G.leaf('LF_plantain', ['#33501c', '#4b6b25', '#6c8433', '#94903f'], .5)
    stem, dark = M.plain('stem', (.07, .06, .03), .8), M.plain('core', (.012, .016, .008), .95)
    # 云南黄馨：成片垂到水面，盖掉石头
    cas = [G.cascade(f'jasmine{i}', jas, stem, c, 60 + i, 105, r, f) for i, (r, f) in enumerate(((1.1, 1.05), (.85, .95), (1.25, .85)))]
    for x, y, n in ((-9.3, -3.6, 3), (-9.1, 2.2, 2), (-6.2, -7., 3), (.4, -7.8, 2), (7.5, -6., 2), (9.4, -1.6, 3), (9.4, 4.4, 2), (1.3, 7.4, 2), (8.1, 6.7, 2), (-9.5, -.2, 2), (-2.2, -7.6, 3), (-8.4, 5.4, 2), (2.6, 7.7, 2), (9.7, 1.4, 2), (9., -4.2, 2), (3.4, -7.8, 1)):
        f0 = near(x, y)
        for i in range(n):
            p, a = shore(f0 + (i - (n - 1) / 2) * .021 + rng.normal(0, .003))
            q = p - np.array([math.cos(a), math.sin(a)]) * rng.uniform(.0, .3)
            G.moved(cas[rng.integers(3)], (*q, LAND + rng.uniform(.0, .25)), a + math.pi / 2, rng.uniform(.75, 1.1), c)
    for p in cas:
        hide(p)
    # 修剪过的杜鹃、黄杨
    sh = [G.shrub(f'azalea{i}', s, green, dark, c, 70 + i, 'small', .03, 9500) for i, s in enumerate(((1.1, 1., .75), (1.4, 1.1, .7), (.8, .85, .65)))]
    for x, y, s in ((-9.6, -5.4, 1), (-9.95, -.4, .9), (-9.9, .6, .7), (-2.4, -8.4, .8), (-3.4, -8.5, .95), (2.4, -8.7, .85), (6.6, -7.9, 1.), (8.6, -6.4, 1.1), (10.1, -3.2, .9), (10.3, 3.2, .9), (9.6, 6.1, .8), (2.4, 8.4, .8), (7.0, 8.9, .75), (-.7, 9.1, .6),
                    (12.6, 5.9, 1.1), (13.3, 2.2, 1.2), (13.4, -1, 1.), (13.2, -6, 1.2), (8.9, -11.3, 1.2), (5.8, -11.9, 1.1), (1.8, -11.9, 1.2), (-2.6, -12.2, 1.1), (-7.6, -12.1, 1.2), (10.6, -.6, .9), (11.8, 1.2, 1.), (10.2, 4.8, .8), (9.4, -5.4, .9), (-10.0, 2.6, .8), (-9.8, 4.4, .75), (-10, -2.4, .8), (-.2, -8.9, .8), (4.3, 11.95, .55), (8.5, 11.7, .9), (13.6, 11.5, 1.1), (6.8, 11.4, .7)):
        z = float(gz(x, y))
        G.moved(sh[rng.integers(3)], (x, y, z - .06), rng.uniform(0, 6.28), s, c)
    for p in sh:
        hide(p)
    # 芭蕉
    pl = [G.plantain(f'plantain{i}', h, M.plain('pl_stem', (.16, .17, .07), .6), ban, c, 80 + i, 8) for i, h in enumerate((2.9, 2.3))]
    for x, y, k, s in ((7.6, 11.6, 0, 1.), (8.3, 11.9, 1, 1.), (-10.0, 6.4, 1, .85), (12.9, -11.6, 0, 1.1), (4.9, 13.6, 0, 1.), (-9.7, 10.95, 0, .9), (-1.6, 13.5, 1, 1.)):
        G.moved(pl[k], (x, y, .56), rng.uniform(0, 6.28), s, c)
    for p in pl:
        hide(p)
    # 书带草：路边、石脚
    tf = [G.tuft(f'tuft{i}', grass, c, 90 + i, 120, l) for i, l in enumerate((.3, .24, .36, .2))]
    rd = [G.tuft(f'reed{i}', reed, c, 95 + i, 60, l, .011, .1, 2.2) for i, l in enumerate((.9, .7))]
    spots = []
    for x in np.arange(-.9, 5.2, .23):
        if abs(x - GATE) > 1.15:
            spots.append((x, 12.2 + rng.normal(0, .03)))
        spots.append((x, 9.72 + rng.normal(0, .05)))
    for f in np.arange(0, 1, .0055):
        p, a = shore(f)
        d = rng.uniform(.35, 1.1)
        spots.append((p[0] - math.cos(a) * d, p[1] - math.sin(a) * d))
    road = np.array([(6.1, 8.25), (8.4, 8.3), (10.2, 6.5), (11., 3.), (11.2, -2), (10.4, -6.2), (7, -9), (4.2, -9.1), (-1, -10), (-6.5, -9.4), (-10, -8.2)])
    for p, q in zip(road, road[1:]):
        L = np.linalg.norm(q - p)
        n = np.array([p[1] - q[1], q[0] - p[0]]) / L
        for t in np.arange(0, 1, .24 / L):
            for sg in (-1, 1):
                if rng.uniform() < .8:
                    spots.append(tuple(p + (q - p) * t + n * sg * rng.uniform(.72, .95)))
    for _ in range(1300):
        spots.append((rng.uniform(-10, 14.7), rng.choice([rng.uniform(-13.7, -9.8), rng.uniform(9.5, 12.1), rng.uniform(-9, 9)])))
    for _ in range(260):
        spots.append((rng.uniform(-6, 9), rng.uniform(12.75, 16.9)))
    for x, y in spots:
        d = float(shore_dist(np.array(x), np.array(y)))
        if d < .15 or NY < y and abs(x - GATE + .2 + max(0, y - 14.4) * .35) < 1.05 or -8 < x < -.9 and 5 < y < 10.6 or x < -10.2 and y > -8.8 or -1.3 < x < 5.3 and 9.85 < y < 12.1:
            continue
        K.dup(tf[rng.integers(4)], (x, y, float(gz(x, y)) - .01), (rng.normal(0, .08), rng.normal(0, .08), rng.uniform(0, 6.28)), rng.uniform(.65, 1.2))
    for x, y, n in ((-8.7, 4.6, 7), (6.9, -6.3, 6), (-7.8, -6.6, 5), (9., 2.4, 5)):
        for _ in range(n):
            f, a = shore(near(x, y) + rng.normal(0, .012))
            K.dup(rd[rng.integers(2)], (*(f + np.array([math.cos(a), math.sin(a)]) * rng.uniform(.3, .8)), -.12), (0, 0, rng.uniform(0, 6)), rng.uniform(.8, 1.25))
    hide(tf + rd)
    for i, (x, y, z) in enumerate(((3.55, 8.75, .6), (5.45, 8.9, .62), (6.5, 9.0, .6), (-8.9, -6.9, .6), (10.4, 7.2, .8), (1.9, -8.5, .6), (-1.6, -8.35, .6), (7.7, -7.3, .6), (12.4, 7., 1.0))):
        P.put('fern_02', (x, y, z), rng.uniform(0, 6), rng.uniform(.7, 1.1))


def water_things(c):
    pad = M.aged(G.varied(M.plain('pad', (.045, .085, .025), .34, coat=.25), .45, .05, .2), patch=.8, dirt='#5a4a1e')
    pts, R = [], []
    for x, y, n, s in ((-6.4, -4.2, 46, 1.1), (-7.3, .9, 26, .8), (.9, -5.9, 30, .8), (-3.2, -6.1, 16, .55), (7.6, -3.6, 16, .6), (2.3, 5.4, 18, .7)):
        k = 0
        while k < n:
            p = np.array([x, y]) + rng.normal(0, s, 2) * (1.25, .7)
            r = rng.uniform(.07, .165)
            if float(shore_dist(*p)) < -.55 and all(np.linalg.norm(p - q) > (r + w) * .8 for q, w in zip(pts, R)) and abs(p[0] - 4.6) > 1.0:
                pts.append(p)
                R.append(r)
                k += 1
            elif rng.uniform() < .02:
                k += 1
    G.lily_pads('lily', np.array(pts), np.array(R), pad, c, 3)
    # 一朵开着的睡莲，两个花苞
    petal = M.sheer('SH_lily_petal', '#e6c9cb', .35)
    for x, y, s in ((-5.9, -4.5, 1.), (.7, -5.6, .85)):
        b = G.Bag()
        for ring, (n, tilt, L) in enumerate(((9, .35, .085), (8, .75, .078), (6, 1.15, .065))):
            for i in range(n):
                a = i * 6.283 / n + ring * .3
                d, sd = np.array([math.cos(a) * math.cos(tilt), math.sin(a) * math.cos(tilt), math.sin(tilt)]), np.array([-math.sin(a), math.cos(a), 0])
                t = np.linspace(0, 1, 5)
                w = .018 * np.sin(np.clip(t * .9 + .1, 0, 1) * math.pi) ** .7
                q = d * L * t[:, None]
                b.add(np.stack([q - sd * w[:, None], q - np.array([0, 0, .006]), q + sd * w[:, None]], 1), G.grid_faces(5, 3))
        K.place(b.make('lily_flower', petal, c, True), (x, y, .04), scale=s)
    # 落叶：水面聚在背风的角落
    lit = G.varied(M.plain('litter', (.2, .1, .03), .65), .5, .06, .25)
    redl = G.varied(M.plain('litter_red', (.2, .035, .015), .6), .4, .03, .2)
    q = np.r_[rng.uniform((-9, -7.5), (9, 7.5), (420, 2)), rng.normal((6.8, 6.3), (1.4, .8), (260, 2)), rng.normal((-2.5, -6.4), (2.2, .5), (260, 2))]
    q = q[shore_dist(q[:, 0], q[:, 1]) < -.35]
    G.litter('float_oval', np.c_[q[::2], np.full(len(q[::2]), .003)], 'oval', .055, lit, c, 1, .06)
    G.litter('float_maple', np.c_[q[1::2], np.full(len(q[1::2]), .003)], 'maple', .04, redl, c, 2, .06)


def fallen(c):
    lit = G.varied(M.plain('litter', (.2, .1, .03), .65), .5, .06, .25)
    redl = G.varied(M.plain('litter_red', (.2, .035, .015), .6), .4, .03, .2)
    q = np.r_[rng.uniform((-10, -13.7), (14.7, 12.2), (9000, 2)), np.c_[rng.uniform(-1.3, 14, 900), 12.2 - np.abs(rng.normal(0, .16, 900))], rng.normal((6.9, 8.6), 1.2, (1200, 2)), rng.normal((-4.5, -10), (2.2, 1.3), (1800, 2))]
    ok = (shore_dist(q[:, 0], q[:, 1]) > .25) & ~((q[:, 0] > -8) & (q[:, 0] < -.9) & (q[:, 1] > 5) & (q[:, 1] < 10.7)) & ((q[:, 0] > -10.3) | (q[:, 1] < -9)) & (q[:, 1] < 12.23) & (q[:, 1] > -13.8)
    court = (q[:, 0] > -1.1) & (q[:, 0] < 5.2) & (q[:, 1] > 9.95) & (q[:, 1] < 11.95)
    q = q[ok & (~court | (rng.uniform(size=len(q)) < .28))]            # 早上刚扫过，门前少
    z = gz(q[:, 0], q[:, 1]) + .012
    z = np.where((q[:, 0] > -1.2) & (q[:, 0] < 5.3) & (q[:, 1] > 9.8), LAND + .02, z)
    k = rng.uniform(size=len(q)) < .3 + .5 * (np.hypot(q[:, 0] - 6.9, q[:, 1] - 8.6) < 2.5)
    p = np.c_[q, z]
    G.litter('leaf_oval', p[~k], 'oval', .06, lit, c, 3)
    G.litter('leaf_maple', p[k], 'maple', .042, redl, c, 4)
    t = np.array([-12, 13.4, .52]) + rng.uniform(0, 1, (2600, 3)) * (26, 3.5, 0)
    G.litter('leaf_bamboo', t, 'lance', .12, lit, c, 5)
    # 桥面、亭子台阶上几片
    s = np.c_[rng.uniform(3.4, 5.8, 60), rng.uniform(-8, 0, 60)]
    ax = np.interp(s[:, 1], [-8.3, -5.7, -3.1, .25], [4.5, 3.3, 5.9, 5.6])
    G.litter('leaf_bridge', np.c_[ax + rng.uniform(-.5, .5, 60), s[:, 1], np.full(60, .757)], 'oval', .055, lit, c, 6)


def vines(c):
    ivy = G.leaf('LF_ivy', ['#1c2b12', '#2f4119', '#4a4f20', '#74301a'], .35)
    st = M.plain('stem', (.07, .06, .03), .8)
    G.creeper('ivy_n', ((9.3, NY - .15, .6), (1, 0, 0), (0, -1, 0)), 4.6, 2.9, ivy, st, c, 5, 17, .07, .03, 8)
    G.creeper('ivy_e', ((EX - .15, 1.5, .6), (0, 1, 0), (-1, 0, 0)), 5., 3., ivy, st, c, 6, 18, .07, .03, 8)
    G.creeper('ivy_e2', ((EX - .15, -7.2, .6), (0, 1, 0), (-1, 0, 0)), 3.2, 2.5, ivy, st, c, 7, 10, .07, .03, 8)


def build():
    c = K.coll('PLANTS')
    trees(c)
    bamboos(c)
    low(c)
    water_things(c)
    fallen(c)
    vines(c)
