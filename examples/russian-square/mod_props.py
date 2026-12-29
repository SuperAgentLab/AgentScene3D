"""方尖碑、路灯、长椅、树、盖雪的车、报亭、电线杆、垃圾桶、木箱、雪铲。东西成堆放、互相挡着。"""
import math
import random
from lib import arch as A, core as K, light as LT, mat as M, props as P, street as S
from mod_shell import TEX, drift, iron, snow, white

LAMPS = [(s * 11, y) for y in (-17, -6, 5) for s in (-1, 1)] + [(s * 22.2, y) for y in (-12, 2, 14) for s in (-1, 1)]


def obelisk(c):
    g = M.aged(M.ph('granite_dark', 'granite_tile', 3.2, sat=.35, tint=(.44, .39, .38), rough=.75), patch=.5, streak=.7, damp=.6, grime=.5, dirt='#8d8c88', snow=.5)
    gold = M.aged(M.plain('gold_dull', M.hexc('#b98b45'), .4, 1.), patch=.6, grime=.7)
    for i, (w, h) in enumerate(((5.2, .2), (4.4, .2), (3.6, .2))):
        K.box('obelisk_step', (w, w, h), (0, -4, .1 + i * .2), mat=g, c=c, bev=.02)
        for q, k in enumerate(A.outer_walls(-w / 2, -4 - w / 2, w / 2, -4 + w / 2, 1)):     # 台阶上的雪踩掉了一段
            S.cap(k, w * (.3 + .13 * q), .24 + i * .2, -.2, (w * .55, .34, .1), snow(), c, i * 7 + q)
    K.box('obelisk_base', (1.9, 1.9, 1.5), (0, -4, 1.35), mat=g, c=c, bev=.03)
    K.box('obelisk_cap', (2.2, 2.2, .24), (0, -4, 2.2), mat=g, c=c, bev=.05)
    K.box('obelisk_cap_snow', (2.1, 2.1, .18), (0, -4, 2.38), mat=snow(), c=c, bev=.06, cuts=8, wobble=.06)
    a, b, h = .62, .4, 7.2
    sq = lambda r, z: [(x * r, y * r - 4, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    K.bevel(K.mesh_obj('obelisk', sq(a, 2.3) + sq(b, 2.3 + h) + [(0, -4, 2.3 + h + .75)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 8), (5, 6, 8), (6, 7, 8), (7, 4, 8)], g, c), .015)
    K.lathe('wreath', [(.36, -.05), (.42, -.02), (.42, .03), (.36, .05), (.32, 0), (.36, -.05)], 40, gold, c, loc=(0, -4.97, 1.4), rot=(math.pi / 2, 0, 0), wobble=.1)
    r, m = 3.7, iron()                                       # 一圈低栏杆，歪了两根
    rng = random.Random(4)
    pts = [(x * r, y * r - 4) for x, y in ((-1, -1), (-.33, -1), (.33, -1), (1, -1), (1, -.33), (1, .33), (1, 1), (.33, 1), (-.33, 1), (-1, 1), (-1, .33), (-1, -.33))]
    tops = []
    for x, y in pts:
        t = K.Vector((x + rng.gauss(0, .03), y + rng.gauss(0, .03), .82))
        K.tube('rail_post', [(x, y, -.1), t], .035, m, c, smooth=False, res=10)
        K.lathe('rail_knob', [(0, -.04), (.05, 0), (.04, .04), (0, .07)], 14, m, c, loc=t)
        tops.append(t)
    for i in range(12):
        if i == 1:
            continue                                         # 开口
        K.tube('rail_chain', K.catenary(tops[i], tops[(i + 1) % 12], .16, 12), .014, m, c, res=6)


def lamp_proto(c):
    m, globe = iron(), M.emit('EM_globe', M.hexc('#ffcf96'), 3.2)
    parts = [K.lathe('p', [(.26, -.1), (.26, .12), (.2, .2), (.17, .5), (.2, .56), (.11, .7), (.075, .95), (.06, 2.9), (.1, 2.95), (.1, 3.05), (.05, 3.12), (.04, 3.75), (0, 3.78)], 24, m, c)]
    for s in (-1, 1):
        parts.append(K.tube('p', [(0, 0, 3.0), (s * .25, 0, 2.95), (s * .5, 0, 3.05), (s * .55, 0, 3.25)], .024, m, c, res=8))
        parts.append(K.tube('p', [(0, 0, 3.4), (s * .16, 0, 3.32), (s * .2, 0, 3.18), (s * .1, 0, 3.12)], .012, m, c, res=6))
    ball = [(.17 * math.sin(t), .17 - .17 * math.cos(t)) for t in [k * math.pi / 14 for k in range(15)]]
    for i, (x, z) in enumerate(((-.55, 3.27), (.55, 3.27), (0, 3.77))):
        parts.append(K.lathe('p', [(.09, 0), (.1, .03), (.07, .05), (0, .05)], 20, m, c, loc=(x, 0, z - .03)))
        parts.append(K.lathe('p', ball, 24, globe, c, loc=(x, 0, z)))
        parts.append(K.lathe('p', [(.155, .24), (.15, .3), (.1, .37), (0, .4)], 20, snow(), c, loc=(x + .012, 0, z), wobble=.35, seed=i))
    return K.join(parts, 'street_lamp')


def kiosk(c, x, y, rz):
    """报亭：绿漆铁皮，掉漆生锈，窗口亮着，屋顶一层厚雪。脸朝局部 -Y。"""
    paint = M.aged(M.ph('kiosk_paint', 'painted_plaster_wall', 2, color=M.hexc('#4f6a5c'), nor=.5, rough=.75), patch=.7, peel=.8, under='#5a3523', damp=.8, streak=.8, high=.9, dirt='#4c3524')
    tin = M.aged(M.plain('kiosk_roof', M.hexc('#5b5f5c'), .5, .6), grime=.6, patch=.7)
    lit = M.picture('PIC_lit3', TEX + 'lit_3.png', .1, glow=1.1)
    a = math.radians(rz)
    R = lambda u, v: (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a))
    hw, hd, h = 1.25, .9, 2.45
    ring = [R(-hw, hd), R(-hw, -hd), R(hw, -hd), R(hw, hd)]
    walls = [A.Wall(ring[(i + 1) % 4], ring[i], h) for i in range(4)]
    for i, w in enumerate(walls):
        front = i == 1
        w.build('kiosk_wall', .06, [(.35, w.len - .35, 1.05, 2.05)] if front else [], paint, c)
        for s in (.03, w.len - .03):
            w.box('kiosk_post', s, h / 2, .015, (.08, .06, h), mat=paint, c=c, bev=.006)
        for z in (.12, .98, 2.12):
            w.box('kiosk_rail', w.len / 2, z, .02, (w.len, .05, .07), mat=paint, c=c, bev=.006)
        S.cap(w, w.len / 2, h + .17, -.15, (w.len + .5, .95, .3), snow(), c, 40 + i)
        S.icicles(w.at(-.2, h + .02, .3), w.at(w.len + .2, h + .02, .3), M.glass('GL_ice', (.93, .97, 1.), .08, 1.31), c, 50 + i, 22, .3)
        if front:
            q = w.box('kiosk_glow', w.len / 2, 1.55, -.3, (w.len - .3, .01, 1.05), mat=lit, c=c, bev=0)
            K.uv_planar(q, 'Y')
            g = M.glass('GL_kiosk', (.95, .98, .97))
            w.box('kiosk_glass', w.len / 2, 1.55, -.03, (w.len - .7, .006, 1.), mat=g, c=c, bev=0)
            for s in (.8, 1.25, 1.7):
                w.box('kiosk_bar', s, 1.55, -.02, (.035, .035, 1.), mat=paint, c=c, bev=.004)
            w.box('kiosk_shelf', w.len / 2, 1.02, .16, (w.len - .5, .34, .035), mat=paint, c=c, bev=.005)
            rng = random.Random(9)
            for k in range(13):                              # 玻璃后面夹的报纸、窗台上的几摞
                col = rng.choice(('#cfc8b6', '#b9b2a2', '#a65c4a', '#c9b27a', '#7d8a94'))
                p = M.ph('paper_' + col[1:], 'painted_plaster_wall', 1, color=M.hexc(col), nor=.3)
                w.box('paper', .5 + (k % 7) * .25 + rng.uniform(-.03, .03), 1.88 - .3 * (k // 7), -.06, (.2, .004, .27), mat=p, c=c, bev=0)
                if k < 5:
                    w.box('paper_stack', .5 + k * .36, 1.04 + .035, .17, (.24, .2, .07), mat=p, c=c, bev=.006, cuts=2, wobble=.012, seed=k)
            S.signboard(w, w.len / 2, h - .13, (2.1, .4), M.picture('PIC_news', TEX + 'sign_news.png', .55), iron(), c, .3)
    K.box('kiosk_roof', (2 * hw + .7, 2 * hd + .7, .06), (x, y, h + .04), (0, 0, a), tin, c, bev=.01)
    K.box('kiosk_roof_snow', (2 * hw + .3, 2 * hd + .3, .4), (x, y, h + .2), (0, 0, a), snow(), c, bev=.15, seg=3, cuts=8, wobble=.08)


def car(c, x, y, rz):
    for o in P.put('covered_car', (x, y, drift(x, y) - .02), rz, c=c):
        for m in o.data.materials:
            if m:
                M.aged(m, snow=.85, damp=.6, high=.5)


def build():
    c, rng = K.coll('PROPS'), random.Random(21)
    obelisk(c)
    proto = lamp_proto(c)
    for x, y in LAMPS:
        K.dup(proto, (x, y, 0), (rng.gauss(0, .012), rng.gauss(0, .012), math.pi / 2 + rng.uniform(-.06, .06)))
        LT.lamp('L_street', (x + .35, y, 3.9), 26, M.hexc('#ffb469'), .2)
    K.bpy.data.objects.remove(proto)

    wood = M.aged(M.ph('bench_wood', 'wood_peeling_paint_weathered', 1.1, sat=.6, tint=(.62, .6, .52)), wear=.7, grime=.7, dust=.4)
    bench = S.park_bench(2.1, wood, iron(), c)
    for i, (x, y) in enumerate([(s * 11.3, y) for y in (-11.6, -.6) for s in (-1, 1)] + [(s * 11.4, y) for y in (-14.1, 1.9) for s in (-1, 1)]):
        a = (math.pi / 2 if x < 0 else -math.pi / 2) + rng.uniform(-.09, .09)
        z = drift(x, y) - .03
        K.dup(bench, (x, y, z), (0, 0, a))
        for k in range(3):                                   # 雪落在两头和靠背根，中间有人坐过
            u = (-.7, .15, .72)[k] + rng.uniform(-.08, .08)
            if k == 1 and i % 2:
                continue
            S.lump(rng.uniform(.5, .95), rng.uniform(.34, .4), rng.uniform(.1, .16), snow(), c, i * 5 + k, (x + u * math.cos(a) + .04 * math.sin(a), y + u * math.sin(a) - .04 * math.cos(a), z + .46), a)
    K.bpy.data.objects.remove(bench)

    bark = M.ph('bark', 'bark_willow', 1., sat=.5, tint=(.5, .46, .44), nor=1.5)
    M.aged(bark, snow=.35)
    trees = [S.bare_tree(h, bark, c, s) for h, s in ((9, 1), (7.5, 2), (10.5, 3))]
    for i, (x, y, s) in enumerate(((-19.5, -7.5, 1), (-20.5, 6, 1.1), (-19.5, 13.5, .9), (18.5, -11, 1.05), (19.5, 0, 1), (18.6, 10.5, 1.1), (13, 19, .9), (20, 20, 1.05), (-23, 23, 1), (-9, 37, 1.15), (12, 38, 1.2), (28, 36, 1.1), (-27, 37, 1.1))):
        K.dup(trees[i % 3], (x, y, 0), (0, 0, rng.uniform(0, 6)), (s, s, s * rng.uniform(.9, 1.1)))
    for t in trees:
        K.bpy.data.objects.remove(t)
    for i, (x, y, s) in enumerate(((11, 27, 1.35), (15.5, 24.5, 1.15), (-20, 19.5, 1.25))):
        P.put('fir_sapling_medium', (x, y, -.05), rng.uniform(0, 360), s, ['_a_', '_b_', '_c_'][i], c=c)

    car(c, 6.8, 10.6, 78)
    car(c, 25.2, 11.5, 2)
    car(c, 25.4, -8, -3)
    car(c, -25.6, 2.5, 4)
    kiosk(c, -16.6, 1.2, 62)

    crate = M.aged(M.ph('crate_wood', 'weathered_planks', 1.2, sat=.6, tint=(.75, .7, .65)), snow=.7, damp=.6, high=.4)
    for n, x, y, z, rz in (('wooden_crate_01', -14.5, 2.9, 0, 20), ('wooden_crate_02', -13.6, 3.3, 0, 65), ('wooden_crate_01', -8.6, -16.4, 0, 33), ('wooden_crate_02', 24, -13.5, 0, 12)):
        for o in P.put(n, (x, y, drift(x, y) - .02), rz, c=c):
            for m in o.data.materials:
                m and M.aged(m, snow=.75, damp=.5, high=.4)
    P.put('hand_truck', (-14.1, 1.5, drift(-14.1, 1.5)), 200, c=c)
    for x, y, rz in ((-11.6, -9.9, 10), (11.7, .7, 80), (-14.8, -.7, 130), (11.6, -13, 200)):
        P.put('metal_trash_can', (x, y, drift(x, y) - .02), rz, c=c)

    pw, por = M.aged(M.ph('pole_wood', 'weathered_planks', 1.4, sat=.4, tint=(.5, .46, .43)), damp=.6), M.plain('porcelain', .6, .2, coat=1.)
    ends = {}
    for i, (x, y) in enumerate(((-23.6, -19.2), (-23.9, -1.5), (-23.5, 16.5), (23.7, -19.4), (23.9, -2), (23.6, 17))):
        ends[i] = S.pole(x, y, 8.6 + rng.uniform(-.3, .4), pw, por, c, i)
    pair = lambda a, b: list(zip(ends[a], ends[b]))
    wire = M.plain('wire', .012, .6)
    S.wires(pair(0, 1) + pair(1, 2) + pair(3, 4) + pair(4, 5) + pair(2, 5)[:3] + pair(0, 3)[:2], wire, c, 3)
    for i, (hx, hy, hz) in enumerate(((-31, -17, 9), (-31, 5, 8), (31, -15, 7), (31, 2, 9), (31, 14, 7.2))):       # 进户线
        S.wires([(ends[(0, 1, 3, 4, 5)[i]][0], (hx, hy, hz)), (ends[(0, 1, 3, 4, 5)[i]][3], (hx, hy + .3, hz))], wire, c, 20 + i)

    P_ = M.aged(M.ph('handle_wood', 'weathered_planks', 1, tint=(.8, .66, .5)), wear=.5)
    S.shovel((-12.35, -10.6, drift(-12.35, -10.6)), .35, .3, P_, M.plain('shovel_tin', .25, .4, .9), c)
    S.shovel((-2.9, 11.9, .1), 1.45, .28, P_, M.plain('shovel_tin', .25, .4, .9), c)
    stone = M.aged(M.ph('bollard', 'granite_tile', 3, sat=.3, tint=(.6, .58, .57)), damp=.6, snow=.6)
    b = K.lathe('bollard', [(.2, -.1), (.2, .55), (.24, .6), (.24, .68), (.15, .78), (0, .82)], 28, stone, c)
    for i in range(13):
        x = -21 + i * 3.5
        if abs(x) > 3.6 and x > -9.5:
            K.dup(b, (x, 12.1, 0), (rng.gauss(0, .025), rng.gauss(0, .025), i))
    K.bpy.data.objects.remove(b)
