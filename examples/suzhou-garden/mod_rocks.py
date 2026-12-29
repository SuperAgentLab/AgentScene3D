"""湖石驳岸、石峰、假山。"""
import math
import numpy as np
from lib import core as K, garden as G, mat as M
from mod_shell import LAND, PAV, SHORE, gz, shore_dist


def rockmat(name='taihu', tint=(.33, .335, .33), moss=.8):
    return M.aged(G.boxmap(M.ph(name, 'rock_boulder_dry', 1.4, sat=.4, tint=tint)), damp=1., grime=.9, patch=.9, dust=moss, z0=-.12, high=.42, dirt='#1b1f18', top='#5a6338')


def free(x, y):
    """驳岸石让开：水榭前沿、桥头。"""
    hall = -7.6 < x < -.9 and y > 5
    return not hall and math.hypot(x - 4.5, y + 7.6) > .95 and math.hypot(x - 6.2, y - 7.4) > .8


def build():
    c, rng, m = K.coll('ROCKS'), np.random.default_rng(12), rockmat()
    low = [G.taihu(f'bank{i}', *s, m, c, 40 + i, holes=h, res=88, lobes=4, flat=.8, rough=1.5) for i, (s, h) in enumerate([((1.35, .95, 1.), 5), ((1.1, .9, 1.15), 7), ((1.6, 1., .8), 4), ((.9, .8, .9), 6), ((1.25, .85, .7), 3), ((.8, .7, 1.25), 7), ((1.7, .9, 1.), 8), ((1., 1., .75), 4)])]

    def lay(x, y, z, s, k=None, tilt=.12):
        K.dup(low[k if k is not None else rng.integers(len(low))], (x, y, z), (rng.normal(0, tilt), rng.normal(0, tilt), rng.uniform(0, 6.283)), s)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([SHORE, SHORE[:1]]), axis=0), axis=1))]
    P = np.vstack([SHORE, SHORE[:1]])
    s = 0.
    while s < d[-1]:
        x, y = (np.interp(s, d, P[:, k]) for k in (0, 1))
        if free(x, y):
            lay(x + rng.normal(0, .1), y + rng.normal(0, .1), -.5 + rng.normal(0, .1), rng.uniform(.85, 1.35) * (.72 if y < -7 and -3.6 < x < 2 else 1), tilt=.05 if y < -7 else .12)
            up, front = rng.uniform() < .5, y < -7 and -3.6 < x < 2       # hero 脚边只留矮石头
            if up and not front:                             # 岸上再垒一块
                q = np.array([x, y]) * (1 + rng.uniform(.03, .08))
                lay(*q, LAND - .32 + rng.normal(0, .08), rng.uniform(.45, .85))
            if rng.uniform() < .22:                          # 水里探出来的
                q = np.array([x, y]) * (1 - rng.uniform(.06, .11))
                lay(*q, -.75, rng.uniform(.7, .95))
        s += rng.uniform(.42, .8)
    for x in np.arange(-7.5, -.9, .62):                      # 水榭底下，挡住土坡
        lay(x, 7.05 + rng.normal(0, .12), -.62 + rng.normal(0, .06), rng.uniform(.8, 1.1))
    for k in range(13):                                      # 亭子石台下一圈
        a = k * 2 * math.pi / 13 + rng.normal(0, .1)
        if abs(math.cos(a)) > .3:
            lay(PAV[0] + 2.2 * math.cos(a), PAV[1] + 2.15 * math.sin(a), -.66 + rng.normal(0, .08), rng.uniform(.75, 1.05))
    # 石峰：一主两辅
    pm = rockmat('taihu_peak', (.45, .455, .45), .35)
    K.place(G.taihu('peak', 1.35, .95, 3.35, pm, c, 5, holes=46, res=150, lobes=8, rough=1.1), (4.75, 9.5, LAND - .1), (0, .03, .3))
    K.place(G.taihu('peak_b', .8, .65, 1.9, pm, c, 6, holes=24, res=96, lobes=6), (6., 9.75, LAND - .1), (.03, -.05, 1.2))
    K.place(G.taihu('peak_c', .75, .6, 1.35, pm, c, 9, holes=16, res=80, lobes=5), (3.72, 9.2, LAND - .08), (0, .04, 2.))
    for x, y, q in ((4.2, 9.05, .55), (5.3, 9.1, .6), (5.6, 9.95, .5), (6.6, 9.4, .5), (4.9, 10.0, .45), (3.3, 9.45, .4)):
        lay(x, y, LAND - .22, q)
    # 东北假山：层层往上收
    for r, n, z, q in ((2.4, 11, .35, 1.25), (1.7, 8, 1.0, 1.15), (.95, 6, 1.75, 1.05), (.3, 2, 2.45, 1.0)):
        for k in range(n):
            a = k * 2 * math.pi / n + rng.normal(0, .2)
            lay(11.9 + r * math.cos(a) * rng.uniform(.85, 1.1), 8.9 + r * math.sin(a) * rng.uniform(.85, 1.1), z + rng.normal(0, .12), q * rng.uniform(.8, 1.2), tilt=.2)
    # 散石：草里、路边
    n = 0
    while n < 34:
        x, y = rng.uniform(-10, 14), rng.uniform(-13, 11.5)
        if .5 < shore_dist(np.array(x), np.array(y)) < 2.6 and not (-8 < x < 5.5 and y > 5) and abs(x - 11) > .9 and not -10.6 < y < -8:
            lay(x, y, float(gz(x, y)) - .3, rng.uniform(.3, .6))
            n += 1
    for o in low:
        o.location = (0, 0, -30)                             # 原型藏到地下
