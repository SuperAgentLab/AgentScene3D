"""外壳：地形、水池、白墙（漏窗、云墙、月洞门）、铺地、墙外的房子。共用尺寸和材质都在这里。"""
import functools
import math
import os
import numpy as np
from lib import core as K, garden as G, mat as M

TEX = os.environ['AGENTSCENE3D_DIR'].replace('\\', '/') + '/tex'
LAND = .6                                        # 岸面高度，水面是 0
NY, NY2 = 12.4, 17.2                             # 云墙、竹院后墙
WX, EX, SY = -12.7, 15., -14.                    # 西墙、东墙、南墙中线
GATE = 1.7                                       # 月洞门中心 x
PAV = (5.6, 2.)
HALL = (-4.2, 8.4)
POND = [(-8.8, -6.3), (-9.5, -2), (-9.1, 3), (-8, 6), (-4, 6.7), (0, 7.1), (3.2, 7.9), (7.6, 6.9), (9.7, 3.5), (9.3, -1), (8.8, -4.9), (6, -7.1), (1, -7.8), (-4, -7.3)]


def _curve(pts, n=14):
    p, q = np.array(pts, float), []
    for i in range(len(p)):
        a, b, c, d = (p[(i + k) % len(p)] for k in (-1, 0, 1, 2))
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        q.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(q)


SHORE = _curve(POND)


def shore_dist(x, y):
    """到池边的距离，岸上为正。"""
    p = np.stack(np.broadcast_arrays(x, y), -1).reshape(-1, 2).astype(float)
    a, b = SHORE, np.roll(SHORE, -1, 0)
    e = b - a
    best, inside = np.full(len(p), 1e9), np.zeros(len(p), bool)
    for q, d in zip(a, e):
        r = p - q
        t = np.clip(r @ d / (d @ d), 0, 1)[:, None]
        best = np.minimum(best, np.linalg.norm(r - t * d, axis=1))
        inside ^= ((q[1] > p[:, 1]) != (q[1] + d[1] > p[:, 1])) & (p[:, 0] < q[0] + (p[:, 1] - q[1]) / (d[1] if d[1] else 1e-9) * d[0])
    return np.where(inside, -best, best).reshape(np.broadcast(x, y).shape)


def gz(x, y):
    """地面高度：岸平、池底深，东北角堆土。"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    d = shore_dist(x, y)
    t = np.clip((d + .75) / .9, 0, 1)
    z = -1. + (LAND + 1.) * t * t * (3 - 2 * t)
    n = G.vnoise(np.stack([x * .7, y * .7, x * 0], -1), 3) * .05 + G.vnoise(np.stack([x * 2.3, y * 2.3, x * 0], -1), 4) * .018
    bank = np.clip((d - .1) / .8, 0, 1)
    flat = ((x > -1.6) & (x < 6) & (y > 9.6)) | ((x < -10.2) & (y > -8.6))      # 铺地和廊子下面压平
    mound = .9 * np.exp(-(((x - 11.6) / 2.4) ** 2 + ((y - 8.8) / 2.6) ** 2)) + .35 * np.exp(-(((x - 12.5) / 2) ** 2 + ((y + 6) / 4) ** 2)) + .3 * np.exp(-(((x + 6) / 4) ** 2 + ((y + 11.5) / 1.6) ** 2))
    z = z + np.where(flat, -.03, n + .03) * bank + mound * bank
    return np.where((x > -7.6) & (x < -.8) & (y > 5) & (y < 7.5), np.minimum(z, -1.), z)      # 水榭前半截悬在水上


@functools.cache
def mats():
    """全场共用材质。先 varied/boxmap 再 aged。"""
    o = {}
    o['tile'] = M.aged(G.varied(M.ph('tile', 'rock_boulder_dry', 1.1, sat=.12, tint=(.17, .176, .185), rough=.95), .3, .012, .3), patch=.6, dust=.5, top='#4d5240')
    o['wall'] = M.aged(M.ph('wall', 'painted_plaster_wall', 2.6, sat=.35, tint=(1.12, 1.1, 1.04)), damp=.85, streak=1., patch=.7, peel=1.15, grime=.6, z0=LAND, high=1.1, dirt='#3f4238', under='#8f897b')
    for k, pl, og, L in (('n', 'XZ', WX, 27.7), ('e', 'YZ', SY, 31.2), ('s', 'XZ', WX, 31.2)):       # 各面墙自己的水痕
        w = M.ph('wall_' + k, 'painted_plaster_wall', 2.6, sat=.35, tint=(1.12, 1.1, 1.04))
        o['wall_' + k] = M.aged(M.stain(w, f'{TEX}/stain_{k}.png', (L, 4.6), '#34362f', pl, (og, 0)), damp=.5, patch=.7, peel=.72, grime=.4, z0=LAND, high=.9, dirt='#454a3a', under='#7f7b70')
    o['wall_in'] = M.aged(M.ph('wall_in', 'painted_plaster_wall', 2.6, sat=.35, tint=(1.05, 1.03, .97)), damp=.6, patch=.5, grime=.5, z0=LAND + .2, high=.7, dirt='#54503f')
    o['far'] = M.aged(M.ph('far', 'worn_mossy_plasterwall', 3.4, sat=.4, tint=(1.35, 1.33, 1.28)), streak=.9, patch=.6, z0=4, dirt='#3f4238')
    o['wood'] = M.aged(M.ph('wood', 'wood_table_worn', 1.1, sat=.38, tint=(.4, .285, .23), rough=.8), wear=.45, dust=.35, grime=.4, damp=.35, z0=.85, high=.5, worn='#7a5138', dirt='#2c211b', top='#7d756a')
    o['wood_s'] = M.aged(M.ph('wood_s', 'wood_table_worn', .9, sat=.38, tint=(.36, .255, .21), rough=.8), dust=.3, top='#7d756a')
    o['board'] = M.ph('board', 'weathered_planks', 1.2, tint=(.62, .5, .42))
    o['brick'] = M.aged(M.ph('brick', 'concrete_pavement', 1.7, sat=.2, tint=(.55, .56, .56), nor=.5), grime=.7, wear=.3, patch=.4, worn='#a5a49d', dirt='#33362f')
    o['stone'] = M.aged(M.ph('stone', 'rock_boulder_dry', 1.5, sat=.35, tint=(.55, .545, .51), nor=.7), damp=.9, grime=.5, wear=.35, dust=.4, patch=.5, z0=-.1, high=.55, dirt='#20251c', worn='#bdb7aa', top='#6c7054')
    o['pave'] = M.aged(G.painted('pave', f'{TEX}/paving.jpg', f'{TEX}/paving_h.png', 1.6, .55, .007), patch=.7, grime=.4, dirt='#3c4028')
    return o


def windows(name, wins, o, ax, nn, m, c, seed=0):
    """漏窗：磨砖框 + 白灰花格。wins=[(s, z, 形状, 宽, 高, 花样, 格子大小)]。返回墙上要开的洞。"""
    holes, bag = [], G.Bag()
    for i, (s, z, kind, w, h, pat, cell) in enumerate(wins):
        h = h or w
        q = G.shape(kind, s, z, w, h)
        holes.append(q)
        G.slab(f'{name}_frame{i}', G.shape(kind, s, z, w + .15, h + .15), [G.shape(kind, s, z, w - .02, h - .02)], .36, (o, ax, nn), m['brick'], c)
        G.bars(bag, G.lattice(pat, q, cell, seed + i), (o, ax, nn), .026, .07, i)
    bag.make(name + '_lattice', m['wall_in'], c)
    return holes


def wall(name, o, ax, nn, L, top, m, c, wins=(), extra=(), cap=True, th=.3, seed=0, mat='wall'):
    """一面白墙。top(s) 墙顶高度；extra 另外的洞（月洞门）。"""
    s = np.linspace(L, 0, max(2, int(L / .2)))
    out = np.vstack([[(0, -.3), (L, -.3)], np.c_[s, [top(v) for v in s]]])
    holes = windows(name, wins, o, ax, nn, m, c, seed) + list(extra)
    G.slab(name, out, holes, th, (o, ax, nn), m[mat], c)
    if cap:
        p = np.array(o[:2], float)
        G.wall_cap(name + '_cap', p, p + np.array(ax[:2]) * L, top, m['tile'], c, th, seed)


def cloud(s):
    """云墙：x>4 以后起伏，门洞上方拱起。"""
    x = s + WX
    wave = .34 * math.sin((x - 4.2) * 2 * math.pi / 5.4) * min(1, max(0, (x - 3.6) / 1.5))
    return 3.55 + wave + .42 * math.exp(-((x - GATE) / 1.35) ** 2)


def build():
    c, m = K.coll('SHELL'), mats()
    # 地形
    n = 210
    xs, ys = np.linspace(-24, 24, n), np.linspace(-22, 24, n)
    X, Y = np.meshgrid(xs, ys)
    b = G.Bag()
    b.add(np.stack([X, Y, gz(X, Y)], -1).reshape(-1, 3), G.grid_faces(n, n))
    b.make('terrain', M.ground('soil', [('brown_mud_rocks_01', 1.6, (.42, .41, .37), 1.), ('rocky_terrain_02', 1.9, (.42, .5, .34), 1.), ('forest_ground_04', 1.5, (.62, .57, .5), 1.)], f'{TEX}/ground_mask.png', (48, 48)), c, True)
    # 水
    b = G.Bag()
    b.add([(-11, -10, 0), (11.5, -10, 0), (11.5, 9.5, 0), (-11, 9.5, 0)], [[0, 1, 2, 3]])
    b.make('pond_water', G.water('water'), c)
    # 云墙 + 月洞门
    wins = [(-.95 - WX, 2.25, 'hex', .95, .95, 'octa', .16), (4.75 - WX, 2.3, 'oct', 1., 1., 'ice', .17), (7.7 - WX, 2.25, 'rect', 1.15, .9, 'scale', .19),
            (10.6 - WX, 2.3, 'round', 1.05, None, 'coin', .2), (13.3 - WX, 2.25, 'rect', 1., .95, 'rhomb', .22)]
    gate = G.shape('round', GATE - WX, 1.62, 2.16)
    o, ax, nn = (WX, NY, 0), (1, 0, 0), (0, -1, 0)
    wall('northwall', o, ax, nn, EX - WX, cloud, m, c, wins, [gate], seed=1, mat='wall_n')
    G.slab('gate_ring', G.shape('round', GATE - WX, 1.62, 2.44), [G.shape('round', GATE - WX, 1.62, 2.12)], .37, (o, ax, nn), m['brick'], c)
    K.box('gate_sill', (1.9, .46, .2), (GATE, NY, LAND - .035), mat=m['stone'], c=c, bev=.012)
    K.box('gate_plaque_rim', (.98, .06, .5), (GATE, NY - .16, 3.13), mat=m['brick'], c=c, bev=.01)
    q = K.box('gate_plaque', (.84, .02, .37), (GATE, NY - .2, 3.13), mat=M.picture('bian_gate', f'{TEX}/bian_gate.png', .85), c=c, bev=.002)
    K.uv_planar(q, 'Y')
    # 其余三面 + 竹院后墙
    flat = lambda h: (lambda s: h)
    ns = (0, 1, 0)
    wall('west_s', (WX, SY, 0), ns, (1, 0, 0), 5.7, flat(3.5), m, c, seed=2)
    kinds = [('rect', 1.1, .95, 'octa', .17), ('oct', 1.05, 1.05, 'coin', .21), ('rect', 1.1, .95, 'ice', .19), ('round', 1.1, None, 'rhomb', .22), ('rect', 1.1, .95, 'scale', .19), ('hex', 1.15, 1.05, 'step', .2)]
    wall('west_mid', (WX, SY + 5.7, 0), ns, (1, 0, 0), 18.4, flat(3.2), m, c, [(1.78 + i * 2.833, 2.2, *k) for i, k in enumerate(kinds)], cap=False, seed=11)
    wall('west_n', (WX, SY + 24.1, 0), ns, (1, 0, 0), NY2 - SY - 24.1, flat(3.6), m, c, seed=3)
    wall('east', (EX, SY, 0), ns, (-1, 0, 0), NY2 - SY, flat(3.7), m, c, [(s, 2.25, *k) for s, k in ((6.5, kinds[2]), (11, kinds[4]), (15.6, kinds[1]))], seed=4, mat='wall_e')
    wall('south', (WX, SY, 0), ax, (0, 1, 0), EX - WX, flat(3.5), m, c, [(s, 2.2, *k) for s, k in ((5, kinds[0]), (12, kinds[5]), (20, kinds[3]))], seed=5, mat='wall_s')
    wall('backwall', (WX, NY2, 0), ax, nn, EX - WX, flat(4.1), m, c, seed=6)
    paving(c, m)
    outside(c, m)


def paving(c, m):
    """月洞门前的花街铺地、通往水榭和东北岸的路、廊子地面。"""
    rng = np.random.default_rng(5)

    def path(name, pts, w, border=True, z=LAND + .012):
        P = np.array(pts, float)
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        s = np.linspace(0, L[-1], max(4, int(L[-1] / .25)))
        Q = np.c_[np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])]
        for _ in range(4):
            Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
        T = G.unit(np.gradient(Q, axis=0))
        S = np.c_[-T[:, 1], T[:, 0]]
        t = np.linspace(-.5, .5, 9)
        V = Q[:, None] + S[:, None] * t[None, :, None] * w
        zz = np.maximum(z, gz(V[..., 0], V[..., 1]) + .012) + (.25 - t ** 2)[None] * .05 if border else np.full(V.shape[:2], z)
        b = G.Bag()
        b.add(np.concatenate([V, zz[..., None]], -1).reshape(-1, 3), G.grid_faces(len(Q), 9))
        b.make(name, m['pave'], c, True)
        if border:                                           # 路边立砖
            b, at = G.Bag(), np.arange(.05, L[-1], .235)
            for sg in (-1, 1):
                for v in at:
                    p = [np.interp(v, s, Q[:, k] + S[:, k] * sg * (w / 2 + .03)) for k in (0, 1)]
                    d = np.array([np.interp(v, s, T[:, k]) for k in (0, 1)])
                    h = float(gz(*p)) + rng.normal(.02, .008)
                    a, e = np.array([*p, max(h, z)]), np.array([*d, rng.normal(0, .02)]) * .112
                    G.ribbon(b, [a - e, a + e], .055, .1)
            b.make(name + '_edge', m['brick_v'], c)
    m['brick_v'] = M.aged(G.varied(M.ph('brick_v', 'rock_boulder_dry', 1.2, sat=.15, tint=(.3, .31, .31)), .25), dust=.6, top='#59603f')
    path('court', [(-1.1, 11.05), (2, 11.05), (5.2, 11.05)], 2.35)
    path('to_shore', [(3.4, 9.85), (4.6, 9.0), (6.1, 8.25), (8.4, 8.3), (10.2, 6.5), (11., 3.), (11.2, -2), (10.4, -6.2), (7, -9), (4.2, -9.1), (-1, -10), (-6.5, -9.4), (-10, -8.2), (-11, -8.1)], 1.15)
    path('behind_gate', [(GATE, NY + .2), (GATE + .1, NY + 2), (GATE - .8, NY2 - .4)], 1.5, z=LAND + .02)


def outside(c, m):
    """墙外：两层楼的屋脊、观音兜山墙，只看得见上半截。"""
    t, w, bd = m['tile'], m['wood_s'], m['board']
    # 西北：两层楼，长边朝南，二层一排木格窗
    x0, x1, y0, y1 = -12., -1.2, 19.4, 25.
    K.box('far_a', (x1 - x0, y1 - y0, 6.6), ((x0 + x1) / 2, (y0 + y1) / 2, 3.3), mat=m['far'], c=c, bev=.02)
    G.gable_roof('far_a_roof', (x0 - .15, (y0 + y1) / 2), (x1 + .15, (y0 + y1) / 2), 3.4, 6.45, 2.1, t, w, bd, c, 21)
    b, gl = G.Bag(), G.Bag()
    for i in range(9):
        cx = x0 + 1.1 + i * 1.08
        G.bars(b, [((cx - .48, 4.7), (cx + .48, 4.7)), ((cx - .48, 6.05), (cx + .48, 6.05)), ((cx - .48, 4.7), (cx - .48, 6.05)), ((cx + .48, 4.7), (cx + .48, 6.05)), ((cx, 4.7), (cx, 6.05))], ((0, y0 - .06, 0), (1, 0, 0), (0, 1, 0)), .07, .08, i)
        G.bars(b, G.lattice('step', [(cx - .46, 4.72), (cx + .46, 4.72), (cx + .46, 6.03), (cx - .46, 6.03)], .16, i), ((0, y0 - .05, 0), (1, 0, 0), (0, 1, 0)), .025, .03, i)
    b.make('far_a_windows', w, c)
    gl.add([(x0 + .5, y0 - .02, 4.7), (x0 + 10.3, y0 - .02, 4.7), (x0 + 10.3, y0 - .02, 6.05), (x0 + .5, y0 - .02, 6.05)], [[0, 1, 2, 3]])
    gl.make('far_a_glass', M.plain('far_glass', (.03, .032, .035), .12), c)
    # 东北：观音兜山墙朝南
    cx, W2, h0, y = 10.4, 4.6, 5.2, 19.6
    s = np.linspace(-1, 1, 61)
    prof = h0 + 2.7 * np.exp(-(s / .34) ** 2) + 1.15 * (1 - np.abs(s))
    G.slab('far_b_gable', np.vstack([[(cx - W2, 0), (cx + W2, 0)], np.c_[(cx + s * W2)[::-1], prof[::-1]]]), [], .32, ((0, y, 0), (1, 0, 0), (0, -1, 0)), m['far'], c)
    G.wall_cap('far_b_cap', (cx - W2, y), (cx + W2, y), lambda q: float(np.interp(q / W2 - 1, s, prof)), t, c, .32, 23, .12)
    K.box('far_b', (W2 * 2 - .1, 6, 5.1), (cx, y + 3.2, 2.55), mat=m['far'], c=c, bev=.02)
    G.gable_roof('far_b_roof', (cx, y + .2), (cx, y + 7), W2 + .3, 5., 2.6, t, w, bd, c, 24)
    # 西墙外一条矮屋脊，补 reverse 的天际线
    K.box('far_c', (5, 12, 4.2), (-17.6, 0, 2.1), mat=m['far'], c=c, bev=.02)
    G.gable_roof('far_c_roof', (-17.6, -6.4), (-17.6, 6.4), 3.1, 4.2, 1.8, t, w, bd, c, 25)
