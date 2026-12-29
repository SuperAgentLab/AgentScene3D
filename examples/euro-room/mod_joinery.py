"""木作和石作：大理石壁炉、两侧通高书柜、窗帘。"""
import math
import os
import random
from lib import arch as A, core as K, mat as M, props as P
from mod_shell import BREAST, D, H, W, WIN, mats, stone

FX, FY = 3.6, D - BREAST[2]
TEX = os.environ['AGENTSCENE3D_DIR'] + '/tex/'
CLOTHS = dict(cream='#d9cfba', sand='#b79f7c', rust='#9a5236', ink='#2f3d4c', olive='#5e6248', grey='#8a8780', black='#2b2927', white='#e7e2d6', cream2='#cfc3aa')
REAL = dict(ceramic_vase_01=(.40, .2), ceramic_vase_02=(.31, .22), ceramic_vase_04=(.34, .18), antique_ceramic_vase_01=(.44, .26), ceramic_vase_03=(.41, .11),
            wooden_bowl_02=(.07, .13), Camera_01=(.08, .21), horse_statue_01=(.22, .16), carved_wooden_elephant=(.1, .11), alarm_clock_01=(.17, .13), dutch_ship_medium=(24.7, 26.), potted_plant_04=(.27, .18), mantel_clock_01=(.16, .34), standing_picture_frame_01=(.25, .2))


def cloths(*names):
    return [M.ph('cloth_' + n, 'rough_linen', .22, color=M.hexc(CLOTHS[n]), nor=.5) for n in names or CLOTHS]


def pages():
    return M.plain('pages', M.hexc('#e6dcc6'), .9)


def fireplace(c, brass):
    marble = M.stain(M.picture('marble_fire', TEX + 'marble_white.jpg', .4, 1.3, coat=.15), TEX + 'soot.png', (1.8, 1.1), '#15110e', 'XZ', (FX - .9, 0))
    M.aged(marble, patch=.3, grime=.6, wear=.15, dust=.3, dirt='#5a4c3a')
    soot = M.ph('soot', 'plastered_wall_04', 1.2, tint=(.09, .08, .075))
    A.sweep('firebox', [(FX + .5, FY, 0), (FX + .36, FY + .33, 0), (FX - .36, FY + .33, 0), (FX - .5, FY, 0)], [(0, 0), (0, .82), (-.012, .82), (-.012, 0)], (0, 0, 1), False, soot, c)
    K.box('firebox_floor', (1.0, .33, .02), (FX, FY + .167, .012), mat=soot, c=c, bev=0)
    K.box('hearth', (1.7, .42, .03), (FX, FY - .21, .015), mat=marble, c=c, bev=.006)
    for s in (-1, 1):
        x = FX + s * .62
        K.box('leg_base', (.26, .13, .16), (x, FY - .066, .11), mat=marble, c=c, bev=.006)
        K.box('leg', (.22, .1, .72), (x, FY - .051, .55), mat=marble, c=c, bev=.005)
        K.box('leg_inset', (.12, .012, .54), (x, FY - .103, .54), mat=marble, c=c, bev=.005)
        K.box('leg_cap', (.25, .13, .09), (x, FY - .066, .945), mat=marble, c=c, bev=.012, seg=3)
        K.box('slip', (.03, .06, .77), (FX + s * .495, FY - .031, .415), mat=marble, c=c, bev=.004)
    K.box('lintel', (1.02, .085, .19), (FX, FY - .044, .895), mat=marble, c=c, bev=.005)
    K.box('lintel_inset', (.72, .012, .09), (FX, FY - .089, .895), mat=marble, c=c, bev=.005)
    K.box('mantel_under', (1.54, .19, .03), (FX, FY - .096, 1.004), mat=marble, c=c, bev=.012, seg=4)
    K.box('mantel', (1.66, .25, .04), (FX, FY - .126, 1.038), mat=marble, c=c, bev=.01, seg=4)
    iron = M.plain('iron', .012, .45, .6)
    bark = M.ph('bark', 'plastered_wall_04', .35, tint=(.42, .33, .26), nor=2.)
    cut = M.plain('log_end', M.hexc('#c9a878'), .85)
    for s in (-1, 1):
        x = FX + s * .2
        K.tube('andiron', [(x, FY + .02, .022), (x, FY + .02, .2)], .011, iron, c, smooth=False)
        K.tube('andiron_bar', [(x, FY + .02, .06), (x, FY + .29, .06)], .009, iron, c, smooth=False)
        K.lathe('andiron_ball', [(0, -.022), (.016, -.016), (.022, 0), (.016, .016), (0, .022)], 20, brass, c, loc=(x, FY + .02, .222))
    ash = M.ph('ash', 'white_plaster_02', .3, color=M.hexc('#6d6761'), nor=2.)
    K.grid('ash', .8, .3, 60, 24, ash, c, lambda u, v: (FX + (u - .5) * .84, FY + .165 + (v - .5) * .3, .023 + .055 * (math.sin(math.pi * u) * math.sin(math.pi * v)) ** .8 * (.7 + .8 * K.noise.noise(K.Vector((u * 9, v * 4, 2))))))
    coal, bits = M.plain('coal', .012, .9), random.Random(8)
    for i in range(26):                                    # 炭渣，有几粒崩到炉前石上
        q = bits.uniform(.006, .02)
        K.box('coal', (q * 1.5, q, q), (FX + bits.gauss(0, .2), FY + (.1 if i < 20 else -.12) + bits.uniform(-.08, .08), (.06 if i < 20 else .03) + q * .4), [bits.uniform(0, 3) for _ in 'xyz'], coal, c, bev=.002, seg=1)
    # 炉具架：火钳、铲、刷
    x, y = FX + .98, FY - .12
    K.lathe('tool_foot', [(0, 0), (.1, 0), (.1, .012), (.02, .022), (.008, .04)], 32, iron, c, loc=(x, y, 0))
    K.tube('tool_pole', [(x, y, .02), (x, y, .66)], .007, iron, c, smooth=False)
    K.lathe('tool_knob', [(0, 0), (.014, .01), (.018, .026), (.01, .042), (0, .046)], 20, brass, c, loc=(x, y, .655))
    K.tube('tool_ring', [(x + .065 * math.cos(t), y + .065 * math.sin(t), .56) for t in [k * math.pi / 10 for k in range(20)]], .004, iron, c, cyclic=True, sub=1, res=6)
    for k, a in enumerate((.6, 2.7, 4.6)):
        px, py = x + .075 * math.cos(a), y + .075 * math.sin(a)
        K.tube('tool_rod', [(px, py, .1), (px - .004, py, .6)], .005, iron, c, smooth=False)
        K.lathe('tool_grip', [(0, 0), (.009, .004), (.011, .04), (.007, .07), (0, .074)], 16, brass, c, loc=(px, py, .59))
        if k == 0:
            K.box('tool_shovel', (.09, .004, .12), (px, py, .1), (.1, 0, a), iron, c, bev=.001, cuts=3, wobble=.004)
        elif k == 1:
            K.lathe('tool_brush', [(0, 0), (.03, 0), (.024, .05), (.009, .1), (0, .1)], 24, M.ph('bristle', 'rough_linen', .06, color=M.hexc('#4a3a28'), nor=2.), c, loc=(px, py, .035), wobble=.1)
        else:
            K.tube('tool_hook', [(px, py, .12), (px, py, .07), (px + .03, py, .06)], .005, iron, c)
    # 柴篮
    P.put('wicker_basket_01', (FX - 1.05, FY - .2, 0), 8, (1.25, 1.2, 1.5), c=c)
    for i in range(6):
        r, L = bits.uniform(.03, .045), bits.uniform(.36, .44)
        at = (FX - 1.05 + bits.uniform(-.02, .02), FY - .27 + (i % 3) * .085 + (i // 3) * .03, .09 + (i // 3) * .075)
        rot = (0, math.pi / 2 + bits.uniform(-.07, .07), .14 + bits.uniform(-.1, .1))
        K.lathe('log', [(r, -L / 2), (r * 1.04, -L / 5), (r * .95, L / 4), (r, L / 2)], 22, bark, c, loc=at, rot=rot, wobble=.16, seed=i + 40)
        K.lathe('log_cut', [(0, -L / 2 - .001), (r * .94, -L / 2 - .001), (r * .94, L / 2 + .001), (0, L / 2 + .001)], 22, cut, c, loc=at, rot=rot, wobble=.16, seed=i + 40)
    rng = random.Random(4)
    for k, n in enumerate((3, 2, 1)):
        for i in range(n):
            r, L = rng.uniform(.043, .05), rng.uniform(.46, .54)
            at = (FX + rng.uniform(-.02, .02), FY + .165 + (i - (n - 1) / 2) * .095, .118 + k * .082)
            rot = (0, math.pi / 2, rng.uniform(-.05, .05))
            K.lathe('log', [(r, -L / 2), (r * 1.02, -L / 4), (r * .97, L / 5), (r, L / 2)], 22, bark, c, loc=at, rot=rot, wobble=.12, seed=k * 7 + i)
            K.lathe('log_cut', [(0, -L / 2 - .001), (r * .95, -L / 2 - .001), (r * .95, L / 2 + .001), (0, L / 2 + .001)], 22, cut, c, loc=at, rot=rot, wobble=.12, seed=k * 7 + i)


def bookcase(c, x0, x1, trim, brass):
    """下柜 + 上层开放格。返回每格 (x0, x1, 隔板面 z, 净高)。"""
    dep, y, w, mid = .33, D - .002, x1 - x0, (x0 + x1) / 2
    back = M.ph('shelf_back', 'white_plaster_02', 1.4, color=M.hexc('#b9b7a3'), nor=.08)
    K.box('case_low', (w, dep, .82), (mid, y - dep / 2, .41), mat=trim, c=c, bev=.002)
    K.box('case_top', (w, dep + .035, .032), (mid, y - (dep + .035) / 2, .836), mat=trim, c=c, bev=.008, seg=3)
    front = A.Wall((x1, y - dep), (x0, y - dep), H)
    n = 4
    for i in range(n):
        dw, s = w / n - .008, w * (i + .5) / n
        front.box('case_door', s, .46, .011, (dw, .022, .7), mat=trim, c=c, bev=.003)
        front.rect('case_door_line', s - dw / 2 + .055, s + dw / 2 - .055, .17, .75, A.ogee(.022, .009), trim, c, .022)
        hx = s + (dw / 2 - .03) * (1 if i % 2 == 0 else -1)
        front.knob('case_knob', [(0, 0), (.006, 0), (.005, .012), (.012, .018), (.012, .025), (0, .028)], hx, .62, .022, brass, c, 20)
    top = 2.86
    K.box('case_back', (w, .012, top - .85), (mid, y - .008, (top + .85) / 2), mat=back, c=c, bev=0)
    for x in (x0 + .018, mid, x1 - .018):
        K.box('case_side', (.036, dep - .03, top - .85), (x, y - .014 - (dep - .03) / 2, (top + .85) / 2), mat=trim, c=c, bev=.003)
    zs, cells = [1.22, 1.6, 1.98, 2.36], []
    for a, b in ((x0 + .036, mid - .018), (mid + .018, x1 - .036)):
        for z in zs:
            K.box('case_shelf', (b - a, dep - .04, .028), ((a + b) / 2, y - .014 - (dep - .04) / 2, z - .014), mat=trim, c=c, bev=.003)
        cells += [(a, b, .852, zs[0] - .03 - .852)] + [(a, b, z, (zs + [top])[i + 1] - z - .03) for i, z in enumerate(zs)]
    K.box('case_head', (w, dep, H - top), (mid, y - dep / 2, (H + top) / 2), mat=trim, c=c, bev=.002)
    A.sweep('case_cornice', [(x1, y - dep, H), (x0, y - dep, H)], [(0, 0), (0, -.2), (.015, -.2), (.02, -.17), (.05, -.11), (.1, -.06), (.12, -.03), (.13, 0)], (0, 0, 1), False, trim, c)
    return cells


def thing(c, name, x, z, h, rng, room=9.):
    tall, wide = REAL[name]
    turn = (-90 if 'standing' in name else 0) + rng.uniform(-28, 28)
    P.put(name, (x, D - .16 - rng.uniform(0, .05), z), turn, min(1, (h - .03) / tall, room / wide), c=c)


def fill(c, cells, seed):
    """每层塞满再留几个空位给摆件；两层放成套旧书；书前随手靠着明信片。"""
    rng = random.Random(seed)
    spines = (M.aged(M.picture('spines', TEX + 'spines.jpg', .72), dust=.5), 16, 4)
    page, y = pages(), D - .285
    stock = list(REAL)
    rng.shuffle(stock)
    pick = iter(stock * 4)
    sets = rng.sample(range(len(cells)), 2)
    cards = rng.sample(range(1, 21), 20)
    for i, (a, b, z, h) in enumerate(cells):
        x0 = a
        if i in sets:
            P.put('book_encyclopedia_set_01', (a + .3, D - .17, z), 0, min(1, (h - .02) / .25), c=c)
            x0 = a + .6
        for x, w, zz, hh in A.shelf(f'shelf{seed}_{i}', x0, b, z, h, y, spines, page, c, seed * 41 + i):
            for _ in range(8):
                name = next(pick)
                if min(1, (hh - .03) / REAL[name][0], (w + .03) / REAL[name][1]) > .55 or REAL[name][0] > 5:
                    thing(c, name, x, zz, hh, rng, w + .02)
                    break
        if rng.random() < .55:                             # 靠在书脊上的明信片
            P.put('postcard_set_01', (rng.uniform(a + .12, b - .12), y - .022, z), rng.uniform(-6, 6), .8, f'postcard_{cards.pop():02d}', c=c, tilt=(-11, 0))


def curtains(c, brass):
    linen = M.sheer('SH_linen', M.hexc('#cdbfa6'), .35)
    x, z = .12, 2.98
    voile = M.sheer('SH_voile', M.hexc('#e9e4d8'), .6, .62)
    for i, y in enumerate(WIN):
        K.tube('rod', [(x, y - 1.02, z), (x, y + 1.02, z)], .013, brass, c, smooth=False, res=14)
        A.curtain('voile', (.62, .5)[i], z - .06, voile, c, (.055, y + (.32, -.4)[i], .02), math.pi / 2, 9, .045, i + 20)
        for s in (-1, 1):
            K.lathe('rod_end', [(0, 0), (.013, 0), (.013, .01), (.024, .022), (.026, .036), (.016, .05), (0, .054)], 24, brass, c, loc=(x, y + s * 1.02, z), rot=(-s * math.pi / 2, 0, 0))
            K.tube('rod_arm', [(0, y + s * .98, z), (x, y + s * .98, z)], .008, brass, c, smooth=False)
            wide = (.34, .5, .46, .36)[i * 2 + (s > 0)]                       # 四幅拉得不一样开
            A.curtain('curtain', wide, z - .035, linen, c, (x, y + s * (.94 - wide / 2), .012), math.pi / 2, 6 + (wide > .4), .1, i * 2 + s)
            for k in range(6):
                yy = y + s * (.94 - wide / 2) + (k - 2.5) * wide / 6
                K.tube('rod_ring', [(x + .02 * math.cos(t), yy, z - .006 + .02 * math.sin(t)) for t in [q * math.pi / 6 for q in range(12)]], .0022, brass, c, cyclic=True, sub=1, res=6)


def build():
    c, stuff = K.coll('JOINERY'), K.coll('SHELF_STUFF')
    _, trim, _, brass = mats()
    fireplace(c, brass)
    fill(stuff, bookcase(c, .002, BREAST[0] - .002, trim, brass), 3)
    fill(stuff, bookcase(c, BREAST[1] + .002, W - .002, trim, brass), 8)
    curtains(c, brass)
