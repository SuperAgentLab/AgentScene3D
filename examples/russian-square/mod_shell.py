"""地面、东西两排旧楼、北侧和南侧背景楼。做旧分工：大墙 patch+peel+damp+streak，白线脚 streak+grime+积雪。"""
import os
import random
import numpy as np
from lib import arch as A, core as K, mat as M, street as S

X, Y = 31, 26                           # 广场半宽、半深
W, H = 74., 66.                         # 雪地图铺满的范围，和 paint.py 一致
TEX = os.environ['AGENTSCENE3D_DIR'] + '/tex/'
_h = np.load(TEX + 'height.npy')


def white():
    return M.aged(M.ph('trim_white', 'painted_plaster_wall', 2.2, color=M.hexc('#cfcabd'), rough=1., nor=.8), patch=.7, damp=.9, streak=.95, grime=.7, peel=.75, under='#a39a8b', high=2., dirt='#5c5449')


def snow():
    return M.ph('snow', 'snow_02', 2.5, tint=(.93, .96, 1.), nor=1.)


def iron():
    return M.aged(M.plain('iron', .018, .5, .4), wear=.35, worn='#5a4a3c', dust=.5, top='#9aa0a8')


def drift(x, y):
    """雪面高度，读 paint.py 算好的高度图。"""
    n, m = _h.shape
    u, v = min(max((x + W / 2) / W * m - .5, 0), m - 1.001), min(max((y + H / 2) / H * n - .5, 0), n - 1.001)
    i, j = int(v), int(u)
    a, b = v - i, u - j
    return float((_h[i, j] * (1 - b) + _h[i, j + 1] * b) * (1 - a) + (_h[i + 1, j] * (1 - b) + _h[i + 1, j + 1] * b) * a)


def ground(c):
    g = M.ground('square', [('cobblestone_floor_08', 2.6, (.62, .62, .66), .9), ('snow_02', 1.7, (.72, .69, .66), 1.), ('snow_02', 2.5, (1., 1.02, 1.04), 1.)],
                 TEX + 'ground_mask.png', (W, H), TEX + 'ground_bump.png', .08)
    K.grid('ground', W, H, 560, 500, g, c, lambda u, v: ((u - .5) * W, (v - .5) * H, drift((u - .5) * W, (v - .5) * H)), tile=1)
    K.box('far_ground', (400, 400, .2), (0, 0, -.16), mat=snow(), c=c, bev=0)
    rng = random.Random(3)
    for i in range(150):                                    # 铲雪时翻出来的雪块，扎堆在路边
        s, y = rng.choice((-1, 1)), rng.gauss(rng.choice((-14, -3, 9, 15)), 2.2)
        x, r = s * rng.gauss(23.1, .45), rng.uniform(.04, .17)
        if y < -18.5:
            x, y = y, -18.7 + rng.gauss(0, .3)
        K.box('snow_clod', (r * 2, r * 1.5, r * 1.2), (x, y, drift(x, y) + r * .3), [rng.uniform(-.7, .7) for _ in range(3)], snow(), c, bev=r * .3, cuts=2, wobble=r * .5, seed=i)


def window_proto(c, name, trim, pane, wide=1.15, sash=None):
    """一扇窗，局部墙坐标，s=0 居中，z=0 为窗台。旧木窗：六格、漆发灰、窗台积雪不平。"""
    w, W_, H_ = A.Wall((0, 0), (1, 0), 3), wide, 1.9
    sash = sash or trim
    parts = [w.box('w', x, H_ / 2, -.14, (.06, .07, H_), mat=sash, c=c, bev=.006) for x in (-W_ / 2 + .03, W_ / 2 - .03, 0)]
    parts += [w.box('w', 0, z, -.14, (W_, .06, t), mat=sash, c=c, bev=.006) for z, t in ((.04, .08), (H_ * .66, .06), (H_ - .03, .06))]
    parts += [w.box('w', s * W_ / 4, H_ * .34, -.14, (W_ / 2, .035, .03), mat=sash, c=c, bev=0) for s in (-1, 1)]
    p = w.box('w', 0, H_ / 2, -.165, (W_, .012, H_), mat=pane, c=c, bev=0)
    K.uv_planar(p, 'Y', (1, 0, 0, 1))
    parts.append(p)
    parts += [w.box('w', s * (W_ / 2 + .09), H_ / 2, .03, (.18, .08, H_ + .1), mat=trim, c=c, bev=.01) for s in (-1, 1)]
    parts += [w.box('w', 0, -.09, .08, (W_ + .5, .22, .1), mat=trim, c=c, bev=.012), w.box('w', 0, H_ + .13, .045, (W_ + .42, .11, .2), mat=trim, c=c, bev=.01), w.box('w', 0, H_ + .27, .1, (W_ + .64, .24, .08), mat=trim, c=c, bev=.012)]
    k = K.hash_(name)
    parts += [S.cap(w, .02, .0, .1, (W_ + .36, .17, .09), snow(), c, k), S.cap(w, -.03, H_ + .35, .1, (W_ + .56, .2, .1), snow(), c, k + 1)]
    return K.join(parts, 'window_' + name)


def door(w, s, c, trim, rng, sign):
    """临街的木门：双扇、上亮子、两级石阶、铁皮雨棚、招牌。"""
    wood = M.aged(M.ph('door_paint', 'wood_peeling_paint_weathered', 1.2, sat=.6, tint=(.62, .55, .5)), damp=.8, grime=.7, wear=.6, high=.8)
    lit = M.picture('PIC_lit1', TEX + 'lit_1.png', .1, glow=1.1)
    for k in (-1, 1):
        w.box('door_leaf', s + k * .31, 1.32, -.16, (.6, .06, 2.2), mat=wood, c=c, bev=.006)
        for z, h in ((.75, .7), (1.75, .95)):
            w.rect('door_panel', s + k * .31 - .21, s + k * .31 + .21, z - h / 2, z + h / 2, A.ogee(.06, .025), wood, c, -.13)
    w.box('door_mid', s, 2.46, -.15, (1.24, .09, .08), mat=trim, c=c, bev=.008)
    q = w.box('door_light', s, 2.72, -.17, (1.24, .012, .46), mat=lit, c=c, bev=0)
    K.uv_planar(q, 'Y')
    w.box('door_pull', s + .06, 1.3, -.1, (.025, .05, .3), mat=iron(), c=c, bev=.008)
    stone = M.ph('plinth_stone', 'granite_tile', 1.6, sat=.3, tint=(.6, .58, .56))
    for i, (d, z) in enumerate(((.36, .1), (.72, .02))):
        w.box('door_step', s, z, d / 2 + .02, (1.9 + .3 * i, d, .2), mat=stone, c=c, bev=.025)
    S.cap(w, s + .6, .2, .22, (.55, .26, .08), snow(), c, int(s * 9))
    for k in (-1, 1):
        w.box('door_case', s + k * .72, 1.55, .035, (.2, .09, 2.8), mat=trim, c=c, bev=.012)
        K.tube('hood_stay', [w.at(s + k * .85, 3.02, .02), w.at(s + k * .85, 3.16, .85)], .015, iron(), c, smooth=False)
    tin = M.aged(M.plain('tin_roof', M.hexc('#5d6361'), .55, .6), patch=.8, streak=.4, grime=.5)
    b = w.box('door_hood', s, 3.22, .48, (2.1, .98, .035), mat=tin, c=c, bev=.004)
    b.rotation_euler.x = -.14
    S.cap(w, s, 3.32, .48, (2., .92, .19), snow(), c, int(s * 13) + 3).rotation_euler.x = -.14
    S.icicles(w.at(s - .95, 3.14, .97), w.at(s + .95, 3.14, .97), M.glass('GL_ice', (.93, .97, 1.), .08, 1.31), c, int(s * 7), 16, .3)
    if sign:
        S.signboard(w, s + rng.uniform(-.15, .15), 3.86, (2.5, .75), M.picture('PIC_' + sign, TEX + f'sign_{sign}.png', .55), iron(), c, .12, rng.uniform(-.012, .012))


def house(c, x0, y0, x1, y1, floors, color, protos, rng, faces, sign=None, rich=True):
    """古典旧楼。faces：哪几面开窗（0 南 1 西 2 北 3 东）；rich 只给看得清的临街面。"""
    fh, base = 3.7, 1.0
    Ht = base + floors * fh + .5
    wall = M.aged(M.ph('wall_' + color[1:], 'painted_plaster_wall', 3, color=M.hexc(color), nor=1.2, rough=1.), patch=.8, peel=rng.uniform(1.1, 1.7), damp=1., streak=1., high=2.8, dirt='#453e36', under='rough_plaster_brick_02' if rng.random() < .6 else '#9c9080')
    stone, trim = M.aged(M.ph('plinth', 'granite_tile', 1.6, sat=.3, tint=(.55, .53, .52)), damp=.7, grime=.5), white()
    for k, w in enumerate(A.outer_walls(x0, y0, x1, y1, Ht)):
        holes, n, gate = [], max(2, int((w.len - 1.6) / 2.75)), None
        if k in faces:
            for f in range(floors):
                for i in range(n):
                    s, z = w.len * (i + .5) / n, base + f * fh + 1.0
                    if rich and f == 0 and i == n // 2:
                        gate = s
                        holes.append((s - .62, s + .62, .2, 2.95))
                        door(w, s, c, trim, rng, sign)
                        continue
                    holes.append((s - .575, s + .575, z, z + 1.9))
                    p = protos[rng.choice(('lit0', 'lit1', 'lit2', 'lit3')) if rng.random() < .24 else rng.choice(('dark', 'dark', 'curtain', 'brown'))]
                    K.dup(p, w.at(s, z), (0, 0, w.rot), c=c)
        w.build('house_wall', .35, holes, wall, c)
        for a, b in (((0, gate - .85), (gate + .85, w.len)) if gate else ((0, w.len),)):
            w.box('plinth', (a + b) / 2, .45, .04, (b - a + .1, .1, 1.1), mat=stone, c=c, bev=.02)
        for z, hh, out in ((base + fh + .05, .22, .1), (Ht - .55, .16, .07), (Ht - .1, .34, .3)):
            w.box('band', w.len / 2, z, out / 2, (w.len + 2 * out, out, hh), mat=trim, c=c, bev=.02)
        S.cap(w, w.len / 2, base + fh + .19, .05, (w.len, .1, .07), snow(), c, k + int(x0))
        for s in (.35, w.len - .35):
            for i in range(int((Ht - 1.6) / .55)):
                w.box('quoin', s, base + .35 + i * .55, .03, (.62 if i % 2 else .46, .07, .48), mat=trim, c=c, bev=.015)
        if k in faces:
            for i in range(int(w.len * 1.6)):
                w.box('dentil', (i + .5) / 1.6, Ht - .36, .08, (.18, .16, .18), mat=trim, c=c, bev=.01)
        if k in faces and rich:
            tin = M.aged(M.plain('tin_pipe', M.hexc('#7d807c'), .5, .7), patch=.8, damp=.5, grime=.4, dirt='#5f4632')
            for s in (.95, w.len - .95):
                S.downpipe(w, s, Ht - .3, tin, c)
            ice = M.glass('GL_ice', (.93, .97, 1.), .08, 1.31)
            for q in range(2):
                a = rng.uniform(1, w.len - 4)
                S.icicles(w.at(a, Ht - .02, .36), w.at(a + rng.uniform(1.5, 3), Ht - .02, .36), ice, c, rng.randrange(999), 26, .55)
    dx, dy = (x1 - x0) / 2 + .32, (y1 - y0) / 2 + .32
    mx, my, r = (x0 + x1) / 2, (y0 + y1) / 2, min(dx, dy)
    ridge, (a, b) = 2.4, (dx - r, dy - r)
    V = [(-dx, -dy, 0), (dx, -dy, 0), (dx, dy, 0), (-dx, dy, 0), (-a, -b, ridge), (a, -b, ridge), (a, b, ridge), (-a, b, ridge)]
    F = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
    K.place(K.mesh_obj('roof_snow', V, F, snow(), c), (mx, my, Ht + .14))
    for w in A.outer_walls(x0 - .32, y0 - .32, x1 + .32, y1 + .32, 1):     # 檐口的雪：分段、厚薄不一、有的已经滑掉
        s = 0.
        while s < w.len - .4:
            L = min(rng.uniform(1.4, 4.2), w.len - s)
            if rng.random() > .13:
                S.cap(w, s + L / 2, Ht + .14, -.3, (L + .1, rng.uniform(.62, .82), rng.uniform(.14, .32)), snow(), c, rng.randrange(9999))
            s += L
    brick = M.aged(M.ph('brick_old', 'red_brick_03', 1.6, sat=.7, tint=(.82, .74, .7)), patch=.6, streak=.4, grime=.4)
    for i in range(3):
        q = (mx + (i - 1) * .55 * dx + rng.uniform(-.8, .8), my + rng.uniform(-.7, .7) * dy, Ht + 1.6)
        K.box('chimney', (.8, .6, 2.2), q, mat=brick, c=c, bev=.02)
        K.box('chimney_top', (.96, .76, .14), (q[0], q[1], q[2] + 1.1), mat=brick, c=c, bev=.02)
        K.box('chimney_snow', (.86, .66, .16), (q[0], q[1], q[2] + 1.24), mat=snow(), c=c, bev=.06, seg=3, cuts=3, wobble=.05, seed=i)


def build():
    c = K.coll('SHELL')
    ground(c)
    trim = white()
    dark = M.plain('pane_dark', M.hexc('#1a222c'), .05, spec=.8)
    curtain = M.plain('pane_curtain', M.hexc('#6f7072'), .08, coat=1.)
    brown = M.aged(M.ph('sash_brown', 'wood_peeling_paint_weathered', 1.2, sat=.5, tint=(.5, .4, .34)), grime=.6)
    protos = {'dark': window_proto(c, 'dark', trim, dark), 'curtain': window_proto(c, 'curtain', trim, curtain), 'brown': window_proto(c, 'brown', trim, dark, sash=brown)}
    for k in range(4):
        protos[f'lit{k}'] = window_proto(c, f'lit{k}', trim, M.picture(f'PIC_lit{k}', TEX + f'lit_{k}.png', .1, glow=1.1))
    rng, h = random.Random(11), K.coll('HOUSES')
    west = ((-27, -13.5, 3, '#b5a78b', 'books'), (-13, 1, 2, '#989f99', 'pharm'), (1.5, 14, 3, '#a99890', 'tea'), (14.5, 28, 2, '#b9b1a0', None))
    east = ((-27, -11, 2, '#adb0b1', 'post'), (-10.5, 5, 3, '#b6a788', 'bread'), (5.5, 17, 2, '#9f8a82', None), (17.5, 30, 3, '#9da39b', 'books'))
    for a, b, f, col, sg in west:
        house(h, -X - 11, a, -X, b, f, col, protos, rng, (3,), sg)
    for a, b, f, col, sg in east:
        house(h, X, a, X + 11, b, f, col, protos, rng, (1,), sg)
    for a, b, f, col in ((-29, -13, 3, '#b1a693'), (-12, 6, 3, '#a69f9c'), (7, 29, 3, '#b4aa91')):
        house(h, a, 42, b, 52, f, col, protos, rng, (0,), rich=False)
    for a, b, f, col, sg in ((-29, -12, 3, '#aea088', 'tea'), (-11.5, 8, 2, '#9da4a2', 'post'), (8.5, 29, 3, '#a79891', 'bread')):
        house(h, a, -Y - 14, b, -Y - 4, f, col, protos, rng, (2,), sg)
    for p in protos.values():
        K.bpy.data.objects.remove(p)
