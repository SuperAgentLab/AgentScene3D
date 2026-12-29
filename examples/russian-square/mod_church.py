"""红砖白线脚的五顶教堂、帐篷顶门廊、独立钟楼。"""
import math
from lib import arch as A, core as K, mat as M, street as S
from mod_shell import snow, white

CX, CY, HW, BH = 0, 24, 7, 11          # 主体中心、半宽、墙高
TX, TY = -13.5, 17                     # 钟楼中心
FRAME = [(0, 0), (0, .16), (.1, .2), (.2, .2), (.26, .1), (.34, .1), (.36, 0)]
SLIM = [(0, 0), (0, .1), (.06, .13), (.13, .13), (.17, .05), (.2, 0)]


def mats():
    """旧教堂：砖面反碱掉色，白线脚檐下有水痕，圆顶褪色，金顶有接缝和氧化斑。"""
    brick = M.aged(M.ph('brick_church', 'red_brick_03', 1.6, sat=.62, tint=(.86, .76, .72)), patch=.8, peel=1.1, under='#b3aa9c', damp=.8, streak=.7, high=2.4)
    gold = M.aged(M.ph('gold', 'granite_tile', 1.1, color=M.hexc('#bd9450'), metal=1., nor=.6, rough=.62), patch=.7, streak=.5, dirt='#5d4a2c')
    dome = lambda n, h: M.aged(M.ph(n, 'white_rough_plaster', 1.5, color=M.hexc(h), nor=.4, rough=.8, coat=.12), patch=.9, streak=.5, snow=.32, dirt='#6d7674')
    return dict(brick=brick, white=white(), gold=gold, dark=M.plain('pane_dark', M.hexc('#1a222c'), .05, spec=.8), blue=dome('dome_blue', '#3a4d5e'), green=dome('dome_green', '#465a51'),
                shell=M.aged(M.ph('niche_plaster', 'worn_cracked_plaster', 1.6, sat=.4, tint=(.8, .77, .72)), patch=.6, streak=.7),
                wood=M.aged(M.ph('door_wood', 'weathered_planks', 1.4, sat=.7, tint=(.42, .32, .26)), damp=.7, wear=.5), snow=snow())


def arched_window(w, s, z, ww, h, m, c, prof=FRAME, d=0.):
    w.plate('pane', A.arch_pts(s, z, ww, h), .03, m['dark'], c, d)
    w.arch('window_frame', s, z, ww, h, prof, m['white'], c, d)
    w.box('window_bar', s, z + h / 2, d + .04, (.05, .04, h), mat=m['white'], c=c, bev=0)
    for k in range(1, 4):
        w.box('window_bar', s, z + h * k / 4, d + .04, (ww, .035, .045), mat=m['white'], c=c, bev=0)
    w.box('window_sill', s, z - .1, d + .14, (ww + .9, .32, .18), mat=m['white'], c=c, bev=.02)
    S.cap(w, s, z + .03, d + .16, (ww + .7, .24, .11), m['snow'], c, int(s * 9 + z * 5))


def ring(name, x, y, z, r, h, out, mat, c):
    """绕鼓座一圈的线脚。"""
    K.lathe(name, [(r - .05, 0), (r + out * .5, 0), (r + out, h * .35), (r + out, h * .75), (r + out * .6, h), (r - .05, h)], 64, mat, c, loc=(x, y, z), smooth=False)


def drum(x, y, z, r, h, dome, m, c, windows=8, ribs=0, twist=0.):
    """带拱窗的圆鼓座加洋葱顶和十字。"""
    K.lathe('drum', [(r, 0), (r, h)], 64, m['white'], c, loc=(x, y, z))
    ring('drum_base', x, y, z, r, .3, .16, m['white'], c)
    ring('drum_top', x, y, z + h - .38, r, .42, .28, m['white'], c)
    for i in range(windows):
        a = 2 * math.pi * (i + .5) / windows
        n = K.Vector((math.cos(a), math.sin(a)))
        t = K.Vector((n.y, -n.x))                           # 前进方向，左手边 = 朝外
        p = K.Vector((x, y)) + n * (r - .02)
        w = A.Wall(p - t, p + t, 1)
        ww = min(.8, r * .42)
        w.plate('pane', A.arch_pts(1, z + .75, ww, h - 1.6), .05, m['dark'], c)
        w.arch('drum_window', 1, z + .75, ww, h - 1.6, SLIM, m['white'], c, .0)
        b = a + math.pi / windows
        K.tube('drum_column', [(x + (r + .05) * math.cos(b), y + (r + .05) * math.sin(b), z + .3), (x + (r + .05) * math.cos(b), y + (r + .05) * math.sin(b), z + h - .38)], r * .055, m['white'], c, res=12, smooth=False)
    R = r * 1.32
    ring('dome_foot', x, y, z + h + .02, r * .98, .22, .06, m['gold'], c)
    top = A.onion('dome', R, dome, c, (x, y, z + h + .2), ribs, 96 if ribs else 72, twist)
    K.lathe('ball', [(0, -R * .1), (R * .07, -R * .07), (R * .1, 0), (R * .07, R * .07), (0, R * .1)], 20, m['gold'], c, loc=(x, y, top))
    A.orthodox_cross('cross', R * .95, m['gold'], c, (x, y, top + R * .05))


def body(m, c):
    x0, x1, y0, y1 = CX - HW, CX + HW, CY - HW, CY + HW
    K.box('podium', (2 * HW + 3, 2 * HW + 3, .9), (CX, CY, .45), mat=m['white'], c=c, bev=.04)
    K.box('podium_snow', (2 * HW + 2.8, 2 * HW + 2.8, .16), (CX, CY, .93), mat=m['snow'], c=c, bev=.05, cuts=40, wobble=.05)
    K.box('core', (2 * HW - .3, 2 * HW - .3, BH + 1.6), (CX, CY, (BH + 1.6) / 2 + .2), mat=m['brick'], c=c, bev=0)
    bay = 2 * HW / 3
    for w in A.outer_walls(x0, y0, x1, y1, BH):
        w.build('church_wall', .2, mat=m['brick'], c=c)
        for z, h, out in ((1.15, .5, .28), (5.6, .22, .16), (5.95, .1, .24), (BH - .75, .18, .18), (BH - .25, .42, .42)):
            w.box('belt', w.len / 2, z, out / 2, (w.len + 2 * out, out, h), mat=m['white'], c=c, bev=.03)
        S.cap(w, w.len / 2, 6.04, .14, (w.len, .2, .1), m['snow'], c, int(w.rot * 5))
        S.cap(w, w.len / 2, BH + .02, .24, (w.len + .6, .34, .16), m['snow'], c, int(w.rot * 7) + 2)
        for i in range(30):                                  # 檐下齿块
            w.box('dentil', w.len * (i + .5) / 30, BH - .54, .13, (.24, .24, .2), mat=m['white'], c=c, bev=.015)
        for i in range(4):                                   # 壁柱
            s = min(max(bay * i, .38), w.len - .38)
            w.box('pilaster', s, 3.5, .12, (.72, .24, 4.3), mat=m['white'], c=c, bev=.03)
            w.box('pilaster', s, 8.1, .12, (.6, .24, 4.1), mat=m['white'], c=c, bev=.03)
        for i in range(3):
            s = bay * (i + .5)
            arched_window(w, s, 6.9, 1.1, 2.7, m, c)
            if not (w.n.y < -.5 and i == 1):
                arched_window(w, s, 2.35, 1.2, 2.6, m, c)
            tip = .5                                         # 檐口上的拱形山花
            out = A.arch_pts(s, BH - .02, bay - .12, bay / 2 + .05, 20, tip)
            w.plate('zakomara', out, .16, m['brick'], c, -.1)
            w.arch('zakomara_rim', s, BH - .02, bay - .95, bay / 2 - .4, [(0, 0), (0, .16), (.12, .26), (.3, .26), (.4, .12), (.42, 0)], m['white'], c, .05, 20)
            w.plate('shell', A.arch_pts(s, BH + .3, bay - 2., bay / 2 - 1.05, 14, .2), .1, m['shell'], c, .04)
    K.box('roof', (2 * HW - .2, 2 * HW - .2, .3), (CX, CY, BH + 1.9), mat=m['snow'], c=c, bev=.1)
    for k, (half, z, n) in enumerate(((5.2, BH + 1.9, 4), (4.0, BH + 3.1, 3))):   # 中央鼓座下收进的两层尖拱
        for w in A.outer_walls(CX - half, CY - half, CX + half, CY + half, 1):
            for i in range(n):
                bw = 2 * half / n
                w.plate('kokoshnik', A.arch_pts(bw * (i + .5), z, bw - .06, bw * .5 + .25, 14, .4), .3, m['white'], c, -.3)
                w.plate('kokoshnik_in', A.arch_pts(bw * (i + .5), z, bw - .75, bw * .5 - .1, 14, .3), .06, m['brick'], c, 0)
        K.box('tier', (2 * half - .5, 2 * half - .5, 1.3), (CX, CY, z + .65), mat=m['snow'], c=c, bev=.1)
    drum(CX, CY, BH + 4.3, 2.3, 5.2, m['gold'], m, c, 10)
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        drum(CX + sx * 5.1, CY + sy * 5.1, BH + 1.9, 1.15, 3.7, m['blue'] if i % 3 else m['green'], m, c, 8, 14, (.35, -.35)[i % 2])


def octagon(r):
    return [(r / math.cos(math.pi / 8) * math.cos(math.pi / 8 + k * math.pi / 4), r / math.cos(math.pi / 8) * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]


def tent(x, y, z, r, h, mat, m, c):
    """八角帐篷顶，棱上压白线，檐口出挑。"""
    lo, hi = octagon(r), octagon(r * .11)
    K.mesh_obj('tent', [(x + a, y + b, z) for a, b in lo] + [(x + a, y + b, z + h) for a, b in hi], [(k, (k + 1) % 8, 8 + (k + 1) % 8, 8 + k) for k in range(8)] + [tuple(range(7, -1, -1))], mat, c)
    for (a, b), (d, e) in zip(lo, hi):
        K.tube('tent_rib', [(x + a, y + b, z), (x + d, y + e, z + h)], .07, m['white'], c, smooth=False)
    pts = [(x + a, y + b, z) for a, b in lo]
    A.sweep('tent_eave', pts, [(-.25, -.3), (.1, -.3), (.1, .12), (-.25, .02)], (0, 0, 1), True, m['white'], c)
    A.onion('tent_dome', r * .32, m['gold'], c, (x, y, z + h))
    A.orthodox_cross('cross', r * .55, m['gold'], c, (x, y, z + h + r * .86))


def porch(m, c):
    y0 = CY - HW - 4.2
    for i in range(6):
        K.box('step', (5.2 + .1, .36, .15 * (6 - i)), (CX, y0 - .2 - .34 * i, .075 * (6 - i)), mat=m['white'], c=c, bev=.015)
    K.box('porch_floor', (5.4, 4.4, .9), (CX, y0 + 2.1, .45), mat=m['white'], c=c, bev=.03)
    top = 4.6
    for w in A.outer_walls(CX - 2.4, y0 + .15, CX + 2.4, CY - HW - .05, top):
        if w.n.y > .5:
            continue
        s = w.len / 2
        ww = 2.3
        pts = A.arch_pts(s, .9, ww, 2.95, 16)
        full = [(0, .9), (s - ww / 2, .9)] + pts[1:-1][::-1] + [(s + ww / 2, .9), (w.len, .9), (w.len, top), (0, top)]
        w.plate('porch_wall', full, .5, m['brick'], c, -.5)
        w.arch('porch_arch', s, .9, ww, 2.95, FRAME, m['white'], c)
        w.box('porch_cornice', s, top + .1, .1, (w.len + .7, .7, .3), mat=m['white'], c=c, bev=.03)
        w.plate('porch_gable', A.arch_pts(s, top + .25, 3.2, 1.6, 16, .5), .3, m['white'], c, -.2)
        w.plate('porch_gable_in', A.arch_pts(s, top + .3, 2.3, 1.15, 16, .3), .05, m['shell'], c, .1)
        for e in (.3, w.len - .3):
            K.lathe('porch_column', [(.24, .9), (.24, 1.15), (.17, 1.25), (.21, 1.9), (.26, 2.2), (.19, 2.6), (.16, 3.3), (.26, 3.5), (.26, 3.7)], 24, m['white'], c, loc=w.at(e, 0, .18))
    back = A.Wall((CX + 2, CY - HW - .02), (CX - 2, CY - HW - .02), 5)
    back.plate('door', A.arch_pts(2, .95, 1.9, 3.1), .08, m['wood'], c)
    back.arch('door_frame', 2, .95, 1.9, 3.1, FRAME, m['white'], c)
    back.box('door_gap', 2, 2.4, .085, (.03, .02, 2.9), mat=m['dark'], c=c, bev=0)
    K.box('porch_loft', (4.2, 3.7, 1.2), (CX, y0 + 2.1, top + .75), mat=m['white'], c=c, bev=.03)
    tent(CX, y0 + 2.1, top + 1.3, 2.3, 3.8, m['green'], m, c)


def tower(m, c):
    h1, half = 9.5, 2.7
    K.box('tower_base', (2 * half + .8, 2 * half + .8, .8), (TX, TY, .4), mat=m['white'], c=c, bev=.04)
    K.box('tower_core', (2 * half - .3, 2 * half - .3, h1), (TX, TY, h1 / 2), mat=m['brick'], c=c, bev=0)
    for w in A.outer_walls(TX - half, TY - half, TX + half, TY + half, h1):
        w.build('tower_wall', .15, mat=m['brick'], c=c)
        for z, h, out in ((4.7, .25, .27), (h1 - .2, .45, .4)):
            w.box('belt', half, z, out / 2, (2 * half + 2 * out, out, h), mat=m['white'], c=c, bev=.03)
        for s in (.4, 2 * half - .4):
            w.box('pilaster', s, 4.9, .1, (.7, .2, 8.4), mat=m['white'], c=c, bev=.03)
        arched_window(w, half, 5.6, 1.1, 2.7, m, c)
        arched_window(w, half, 1.7, 1.2, 2.3, m, c)
    K.box('tower_snow', (2 * half + .6, 2 * half + .6, .2), (TX, TY, h1 + .1), mat=m['snow'], c=c, bev=.07, cuts=16, wobble=.07)
    r, h2 = 2.35, 4.4                                         # 八角钟室：八面透空拱
    o = octagon(r)
    for k in range(8):
        p, q = o[(k + 1) % 8], o[k]
        w = A.Wall((TX + p[0], TY + p[1]), (TX + q[0], TY + q[1]), h2)
        s, ww, z = w.len / 2, 1.05, h1 + .1
        pts = A.arch_pts(s, z + .9, ww, 2.7, 12)
        full = [(0, z), (w.len, z), (w.len, z + h2), (0, z + h2)]
        w.plate('belfry_low', [(0, z), (w.len, z), (w.len, z + .9), (0, z + .9)], .3, m['white'], c, -.3)
        ring_pts = [(0, z + .9), (s - ww / 2, z + .9)] + pts[1:-1][::-1] + [(s + ww / 2, z + .9), (w.len, z + .9), full[2], full[3]]
        w.plate('belfry_arch', ring_pts, .3, m['brick'], c, -.3)
        w.arch('belfry_trim', s, z + .9, ww, 2.7, SLIM, m['white'], c)
    bronze = M.plain('bronze', M.hexc('#6b5638'), .4, 1.)
    K.lathe('bell', [(.0, .95), (.28, .92), (.36, .7), (.42, .4), (.62, .05), (.66, 0), (.6, 0), (.36, .4), (0, .8)], 40, bronze, c, loc=(TX, TY, h1 + 2.2))
    K.box('bell_beam', (4.2, .2, .22), (TX, TY, h1 + 3.3), mat=m['wood'], c=c)
    K.box('belfry_floor', (4, 4, .1), (TX, TY, h1 + .25), mat=m['wood'], c=c, bev=0)
    tent(TX, TY, h1 + h2 + .4, 2.75, 6.6, m['green'], m, c)


def build():
    c, m = K.coll('CHURCH'), mats()
    body(m, c)
    porch(m, c)
    tower(m, c)
