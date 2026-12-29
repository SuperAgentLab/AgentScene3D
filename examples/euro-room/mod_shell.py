"""房间外壳：地、墙、护墙板、石膏线、窗、门、壁炉胸墙。"""
import math
import os
from lib import arch as A, core as K, mat as M

W, D, H = 7.2, 5.6, 3.3
T = .35
WIN = (1.55, 4.0)                      # 两扇窗中心 y
WW, WZ0, WZ1 = 1.2, .12, 2.75
DOOR = (4.0, 1.5, 2.45)                # 中心 y、宽、高
BREAST = (2.5, 4.7, .35)               # 壁炉胸墙 x0 x1 凸出

SKIRT = [(0, 0), (0, .022), (.12, .022), (.13, .017), (.145, .016), (.158, .006), (.165, 0)]
DADO = [(0, 0), (.006, .012), (.018, .016), (.024, .028), (.04, .03), (.046, .02), (.05, 0)]
CORNICE = [(0, 0), (0, -.17), (.012, -.17), (.016, -.155), (.03, -.15), (.034, -.13), (.05, -.095), (.08, -.065), (.115, -.05), (.12, -.036), (.145, -.03), (.15, -.014), (.17, -.012), (.17, 0)]


def mats():
    wall = M.aged(M.ph('wall_paint', 'white_plaster_02', 1.6, color=M.hexc('#c9c6b8'), nor=.35, rough=.85), patch=.22, grime=.3, damp=.25, high=.5, dirt='#6b6050')
    trim = M.aged(M.ph('trim_paint', 'white_plaster_02', 1.2, color=M.hexc('#dcd8cc'), nor=.22, rough=.6), patch=.14, grime=.55, wear=.22, damp=.2, high=.35, dirt='#6a5d4b', worn='#a89a84')
    ceil = M.aged(M.ph('ceiling_paint', 'white_plaster_02', 2., color=M.hexc('#dedad0'), nor=.25), patch=.25)
    return wall, trim, ceil, M.aged(M.ph('brass', 'marble_01', .5, color=M.hexc('#94713f'), rough=1.1, metal=1., nor=.1), patch=.6, grime=.5, dirt='#3a2c1a')


def stone(kind):
    return M.picture('marble_' + kind, os.environ['AGENTSCENE3D_DIR'] + f'/tex/marble_{kind}.jpg', .32, 1.3, coat=.3)


def panels(w, spans, trim, c, dado=.92, top=2.96):
    """每段墙上下各一块线框。"""
    for a, b in spans:
        w.rect('panel_low', a, b, .27, dado - .1, A.ogee(.045, .018), trim, c)
        w.rect('panel_up', a, b, dado + .1, top, A.ogee(.05, .022), trim, c)


def base_and_dado(w, spans, trim, c):
    for a, b in spans:
        w.run('skirting', a, b, 0, SKIRT, trim, c)
        w.run('dado', a, b, .9, DADO, trim, c)


def window(w, s, trim, glassm, brass, iron, c):
    """老式内开落地窗：两扇，每扇四格玻璃，中间插销杆；窗洞外一道铁栏。"""
    a, b, z0, z1, d = s - WW / 2, s + WW / 2, WZ0, WZ1, -.17
    f = .05
    for x in (a + f / 2, b - f / 2):
        w.box('win_jamb', x, (z0 + z1) / 2, d, (f, .09, z1 - z0), mat=trim, c=c)
    for z in (z0 + f / 2, z1 - f / 2):
        w.box('win_head', s, z, d, (WW, .088, f), mat=trim, c=c)
    lw = (WW - 2 * f) / 2
    lo, hi, st, kick = z0 + f + .004, z1 - f - .004, .055, .42
    for side in (-1, 1):
        m = s + side * lw / 2
        for x in (m - lw / 2 + st / 2 + .002, m + lw / 2 - st / 2 - .002):
            w.box('win_stile', x, (lo + hi) / 2, d + .012, (st, .05, hi - lo), mat=trim, c=c, bev=.006)
        w.box('win_bottom', m, lo + kick / 2, d + .012, (lw - .1, .035, kick), mat=trim, c=c, bev=.003)
        w.rect('win_kick', m - lw / 2 + st + .03, m + lw / 2 - st - .03, lo + .09, lo + kick - .07, A.ogee(.03, .012), trim, c, d + .029)
        w.box('win_top', m, hi - st / 2, d + .012, (lw - .1, .048, st), mat=trim, c=c, bev=.006)
        g0, g1 = lo + kick, hi - st
        for k in range(1, 4):
            w.box('win_bar', m, g0 + (g1 - g0) * k / 4, d + .012, (lw - .1, .035, .024), mat=trim, c=c, bev=.005)
        w.box('win_glass', m, (g0 + g1) / 2, d + .012, (lw - .1, .005, g1 - g0), mat=glassm, c=c, bev=0)
    w.box('win_meet', s, (z0 + z1) / 2, d + .045, (.04, .018, z1 - z0 - .13), mat=trim, c=c, bev=.007)
    K.tube('cremone', [w.at(s, z0 + .16, d + .066), w.at(s, z1 - .16, d + .066)], .006, brass, c, smooth=False)
    for z in (z0 + .2, z0 + .98, z1 - .2):
        w.box('cremone_guide', s, z, d + .06, (.026, .018, .045), mat=brass, c=c, bev=.004)
    w.knob('cremone_knob', [(0, 0), (.011, 0), (.009, .018), (.017, .03), (.017, .042), (0, .05)], s, z0 + .98, d + .068, brass, c)
    w.box('win_sill', s, z0 - .012, -.06, (WW + .02, .2, .03), mat=trim, c=c)
    w.casing('win_casing', a, b, z1, A.ogee(.11, .035), trim, c)
    for z, r in ((z0 + .95, .014), (z0 + .8, .007), (z0 + .1, .009)):
        K.tube('rail', [w.at(a, z, -.31), w.at(b, z, -.31)], r, iron, c, smooth=False)
    for i in range(11):
        x = a + (i + .5) * WW / 11
        K.tube('baluster', [w.at(x, z0 + .1, -.31), w.at(x, z0 + .8, -.31)], .006, iron, c, smooth=False)
    for i in range(6):
        ring = [w.at(a + (i + .5) * WW / 6 + .058 * math.cos(t), z0 + .875 + .058 * math.sin(t), -.31) for t in [k * math.pi / 8 for k in range(16)]]
        K.tube('rail_ring', ring, .005, iron, c, cyclic=True, sub=1, res=6)


def build():
    c = K.coll('SHELL')
    wall, trim, ceil, brass = mats()
    oak = M.ph('floor_oak', 'herringbone_parquet', 3.0, sat=.62, tint=(1.25, 1.2, 1.12), rough=1., coat=.1)
    M.stain(oak, os.environ['AGENTSCENE3D_DIR'] + '/tex/floor.png', (W, D), '#2c2119', wear=1.45)
    K.box('floor', (W + .8, D + .8, .1), (W / 2, D / 2, -.05), mat=oak, c=c, bev=0)
    K.box('ceiling', (W + .7, D + .7, .1), (W / 2, D / 2, H + .05), mat=ceil, c=c, bev=0)

    south = A.Wall((0, 0), (W, 0), H)
    east = A.Wall((W, 0), (W, D), H)
    north = A.Wall((W, D), (0, D), H)
    west = A.Wall((0, D), (0, 0), H)
    dy, dw, dh = DOOR
    south.build('wall_s', T, mat=wall, c=c)
    east.build('wall_e', T, [(dy - dw / 2, dy + dw / 2, 0, dh)], wall, c)
    north.build('wall_n', T, mat=wall, c=c)
    west.build('wall_w', T, [(D - y - WW / 2, D - y + WW / 2, WZ0, WZ1) for y in WIN], wall, c)
    x0, x1, out = BREAST
    front = A.Wall((x1, D - out), (x0, D - out), H)
    front.build('breast', out - .001, [(.6, 1.6, 0, .82)], wall, c)      # 炉口留洞，壁炉模块填

    # 天花石膏线沿整个房间含胸墙转一圈，内侧再一道细线
    loop = [(0, 0), (W, 0), (W, D), (x1, D), (x1, D - out), (x0, D - out), (x0, D), (0, D)]
    A.sweep('cornice', [(x, y, H) for x, y in loop], CORNICE, (0, 0, 1), True, trim, c)
    ring = [(.55, .55), (W - .55, .55), (W - .55, D - .9), (.55, D - .9)]
    A.sweep('ceiling_line', [(x, y, H) for x, y in ring], [(a, -b) for a, b in A.ogee(.06, .02)], (0, 0, 1), True, trim, c)
    K.lathe('rose', [(0, -.05), (.05, -.05), (.07, -.035), (.12, -.03), (.15, -.045), (.18, -.045), (.2, -.022), (.27, -.018), (.3, -.034), (.33, -.03), (.35, -.008), (.36, 0)], 72, trim, c, loc=(3.5, 2.7, H))
    petal = A.cushion('rose_petal', (.085, .034, .018), .0088, .004, trim, c, wrinkle=0, n=5)
    for i in range(24):
        t = i * math.pi / 12
        K.dup(petal, (3.5 + .235 * math.cos(t), 2.7 + .235 * math.sin(t), H - .024), (0, 0, t))
    K.bpy.data.objects.remove(petal)

    base_and_dado(south, [(0, W)], trim, c)
    panels(south, [(.25, 1.75), (1.95, 5.25), (5.45, 6.95)], trim, c)
    e0, e1 = dy - dw / 2 - .13, dy + dw / 2 + .13
    base_and_dado(east, [(0, e0), (e1, D)], trim, c)
    panels(east, [(.2, .62), (.8, 2.7)], trim, c)
    cut = [0]
    for y in sorted(D - v for v in WIN):
        cut += [y - WW / 2 - .11, y + WW / 2 + .11]
    cut.append(D)
    spans = list(zip(cut[::2], cut[1::2]))
    base_and_dado(west, spans, trim, c)
    panels(west, [(a + .12, b - .12) for a, b in spans if a > .3], trim, c)
    front.rect('breast_panel', .16, 2.04, 1.36, 2.98, A.ogee(.055, .024), trim, c)
    front.run('skirting', 0, .33, 0, SKIRT, trim, c)
    front.run('skirting', 1.87, 2.2, 0, SKIRT, trim, c)

    glassm, iron = M.glass(), M.plain('iron', .012, .45, .6)
    for y in WIN:
        window(west, D - y, trim, glassm, brass, iron, c)

    a, b = dy - dw / 2, dy + dw / 2
    east.casing('door_casing', a, b, dh, A.ogee(.13, .04), trim, c)
    for s in (dy - dw / 4, dy + dw / 4):
        w = dw / 2 - .006
        east.box('door_leaf', s, dh / 2, -.12, (w, .045, dh - .012), mat=trim, c=c, bev=.004)
        for z0, z1 in ((.16, .72), (.86, 1.02), (1.16, 2.3)):
            east.rect('door_panel', s - w / 2 + .11, s + w / 2 - .11, z0, z1, A.ogee(.04, .016), trim, c, -.0975)
    for s in (dy - .055, dy + .055):
        east.box('door_plate', s, 1.0, -.095, (.034, .005, .19), mat=brass, c=c, bev=.002)
        east.knob('door_knob', [(0, 0), (.012, 0), (.01, .025), (.024, .036), (.028, .05), (.02, .064), (0, .068)], s, 1.03, -.093, brass, c)
    for w, s, z in ((south, 1.15, .3), (east, .45, .3), (west, D - 5.1, .3)):              # 插座，孔朝外
        w.box('socket', s, z, .005, (.082, .01, .082), mat=trim, c=c, bev=.004)
        w.box('socket_well', s, z, .0105, (.046, .002, .046), mat=M.plain('socket_dark', .03, .6), c=c, bev=.001)
    for w, s, z in ((east, 2.95, 1.12), (south, 5.35, .36), (west, D - 2.55, .36)):
        w.box('switch', s, z, .005, (.082, .01, .082), mat=trim, c=c, bev=.004)
        w.box('switch_key', s, z, .011, (.05, .006, .05), mat=trim, c=c, bev=.003)
