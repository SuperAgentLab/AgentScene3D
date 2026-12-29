"""匾额楹联、竹帘、桌椅、茶具、宫灯、菊花盆、盆景、水缸、扫帚簸箕。"""
import math
import numpy as np
from lib import core as K, garden as G, mat as M
from mod_shell import HALL, LAND, NY, PAV, TEX, mats
from mod_build import CF, HF, PF

rng = np.random.default_rng(8)


def panel(name, w, h, loc, rz, tex, frame, c, tilt=0., t=.035):
    """带边框的字板，正面朝 rz（0 = 朝 -Y）。"""
    K.box(name + '_rim', (w + .09, t, h + .09), loc, (tilt, 0, rz), frame, c, bev=.008)
    d = np.array([math.sin(rz), -math.cos(rz)]) * (t / 2 + .004)
    K.uv_planar(K.box(name, (w, .012, h), (loc[0] + d[0], loc[1] + d[1], loc[2] - tilt * .01), (tilt, 0, rz), M.picture(tex, f'{TEX}/{tex}.png', .7), c, bev=.002), 'Y')


def blind(name, w, drop, loc, rz, c, m):
    """竹帘：放下 drop 米，底下卷成一筒。原点在上沿中点。"""
    b = G.Bag()
    for z in np.arange(0, drop, .009):
        e = .004 * math.sin(z * 9)
        G.ribbon(b, [(-w / 2, e, -z), (0, e + rng.normal(0, .001), -z - .002), (w / 2, e, -z)], .004, .0062)
    r = .05
    for a in np.linspace(0, 6.283, 34):
        G.ribbon(b, [(-w / 2, -r + r * math.cos(a), -drop - r + r * math.sin(a) - .01), (0, -r + r * math.cos(a), -drop - r + r * math.sin(a) - .016), (w / 2, -r + r * math.cos(a), -drop - r + r * math.sin(a) - .01)], .008, .008)
    for x in (-w * .3, w * .3):
        G.ribbon(b, [(x, -.008, 0), (x, -.01, -drop / 2), (x, -.008, -drop)], .004, .004)
    return K.place(b.make(name, m, c), loc, (0, 0, rz))


def table(name, w, d, h, loc, rz, m, c):
    b = G.Bag()
    for x in (-w / 2 + .05, w / 2 - .05):
        for y in (-d / 2 + .05, d / 2 - .05):
            G.ribbon(b, [(x, y, 0), (x, y, h / 2), (x, y, h - .03)], .05, .05)
    for y in (-d / 2 + .05, d / 2 - .05):
        G.ribbon(b, [(-w / 2 + .05, y, h - .12), (0, y, h - .12), (w / 2 - .05, y, h - .12)], .025, .1)
    for x in (-w / 2 + .05, w / 2 - .05):
        G.ribbon(b, [(x, -d / 2 + .05, h - .12), (x, 0, h - .12), (x, d / 2 - .05, h - .12)], .025, .1)
        G.ribbon(b, [(x, -d / 2 + .05, .14), (x, 0, .14), (x, d / 2 - .05, .14)], .028, .03)
    K.place(b.make(name, m, c), loc, (0, 0, rz))
    K.box(name + '_top', (w, d, .035), (loc[0], loc[1], loc[2] + h - .015), (0, 0, rz), m, c, bev=.008)


def chair(name, loc, rz, m, c):
    """官帽椅。正面朝 -Y。"""
    b = G.Bag()
    for x in (-.26, .26):
        G.round_tube(b, [(x, -.21, 0), (x, -.21, .45), (x, -.2, .68)], [.017] * 3, 8)
        G.round_tube(b, [(x, .21, 0), (x, .21, .5), (x * .96, .25, 1.02)], [.018] * 3, 8)
        G.round_tube(b, [(x, -.26, .68), (x * 1.04, 0, .7), (x, .22, .72)], [.015] * 3, 8)
        G.round_tube(b, [(x, -.21, .13), (x, 0, .13), (x, .21, .13)], [.011] * 3, 6)
    G.round_tube(b, [(-.33, .25, 1.01), (-.15, .26, 1.03), (0, .27, 1.055), (.15, .26, 1.03), (.33, .25, 1.01)], [.016, .017, .02, .017, .016], 8)
    G.round_tube(b, [(-.26, -.21, .09), (0, -.21, .09), (.26, -.21, .09)], [.014] * 3, 6)
    G.ribbon(b, [(0, .215, .48), (0, .2, .7), (0, .25, 1.03)], .14, .012)
    K.place(b.make(name, m, c, True), loc, (0, 0, rz))
    K.place(K.box(name + '_seat', (.58, .47, .035), (0, 0, 0), mat=m, c=c, bev=.01), (*loc[:2], loc[2] + .455), (0, 0, rz))


def tea(loc, c, up=True):
    """紫砂壶一把、杯子两只（一只倒扣）。"""
    x, y, z = loc
    clay = M.aged(M.ph('zisha', 'rock_boulder_dry', .5, sat=.1, tint=(.34, .2, .15), nor=.12, rough=.55), patch=.3)
    white = M.plain('porcelain', (.72, .74, .7), .16, coat=.4)
    K.lathe('teapot', [(0, 0), (.04, 0), (.044, .006), (.062, .03), (.066, .05), (.055, .075), (.035, .084), (.033, .088), (.022, .095), (.006, .1), (.007, .106), (.011, .112), (.007, .12), (0, .121)], 40, clay, c, loc=loc)
    K.tube('teapot_spout', [(x + .012, y + .054, z + .035), (x + .018, y + .083, z + .05), (x + .021, y + .098, z + .078)], .009, clay, c, taper=.6)
    K.tube('teapot_handle', [(x - .011, y - .051, z + .07), (x - .018, y - .083, z + .072), (x - .02, y - .09, z + .045), (x - .012, y - .057, z + .028)], .006, clay, c)
    cup = [(0, .004), (.016, .004), (.018, 0), (.02, .004), (.033, .032), (.036, .042), (.034, .042), (.03, .032), (.015, .009), (0, .008)]
    K.lathe('cup_a', cup, 32, white, c, loc=(x + .17, y - .09, z))
    K.lathe('cup_tea', [(0, .03), (.029, .03)], 24, M.plain('tea', (.16, .07, .012), .05), c, loc=(x + .17, y - .09, z))
    K.lathe('cup_b', cup, 32, white, c, loc=(x - .03, y + .2, z + .042), rot=(math.pi, 0, 0))


def lantern(loc, c, m):
    """六角宫灯。"""
    x, y, z = loc
    b, s = G.Bag(), G.Bag()
    p = [np.array([.15 * math.cos(k * math.pi / 3), .15 * math.sin(k * math.pi / 3), 0]) for k in range(7)]
    for a, q in zip(p, p[1:]):
        for h in (0, .05, .33, .38):
            G.ribbon(b, [a + (0, 0, h), (a + q) / 2 + (0, 0, h), q + (0, 0, h)], .014, .014)
        G.ribbon(b, [a, a + (0, 0, .19), a + (0, 0, .38)], .016, .016)
        G.round_tube(b, [a + (0, 0, .38), a * 1.15 + (0, 0, .42), a * 1.4 + (0, 0, .47)], [.007] * 3, 5)
        k = [a * .97 + (0, 0, .05), q * .97 + (0, 0, .05), q * .97 + (0, 0, .33), a * .97 + (0, 0, .33)]
        s.add(k, [[0, 1, 2, 3]])
    K.place(b.make('lantern', m, c), loc)
    K.place(s.make('lantern_silk', M.sheer('SH_silk', '#c9b98c', .5), c), loc)
    K.tube('lantern_rope', [(x, y, z + .38), (x, y, z + .75)], .004, m, c, smooth=False)
    K.lathe('lantern_tassel', [(0, -.02), (.012, -.03), (.016, -.05), (.013, -.2), (0, -.2)], 12, M.plain('tassel', (.3, .03, .02), .9), c, loc=loc)


def pot(name, r, h, m, c, loc):
    K.lathe(name, [(0, .01), (r * .66, .01), (r * .68, 0), (r * .72, .01), (r * .95, h * .8), (r * .97, h * .86), (r * 1.08, h * .88), (r * 1.1, h), (r * .98, h), (r * .92, h * .86), (0, h * .86)], 40, m, c, loc=loc, wobble=.0015)


def mums(c, terra):
    """黄菊：一盆二十来朵。三盆共用一份花。"""
    green = G.leaf('LF_mum', ['#22331a', '#34491f', '#4a5c2a', '#6d6a33'], .3)
    f, l, s = G.Bag(), G.Bag(), G.Bag()
    for i in range(24):
        a, t = i * 2.4, math.sqrt((i + .5) / 24)
        top = np.array([math.cos(a) * t * .2, math.sin(a) * t * .2, .5 - .13 * t * t + rng.normal(0, .02)])
        G.round_tube(s, [(top[0] * .2, top[1] * .2, .0), top * (.7, .7, .5), top], [.003, .0025, .002], 4)
        r = rng.uniform(.026, .037)
        d = G.unit(rng.normal(size=(130, 3)) + (0, 0, .75) + top * (1.5, 1.5, 0))
        G.leaves(f, top + d * r * .35, d, 'lance', r * .8, i, .2, .15, 0, .12)
        q = np.linspace(.1, .85, 16)[:, None] * top + rng.normal(0, .02, (16, 3))
        G.leaves(l, q, rng.normal(size=(16, 3)) + (0, 0, .2), 'oval', .055, 100 + i, .7, .6)
    fl = f.make('mum_flowers', M.sheer('SH_mum', '#c4a22a', .3), c), f.make('mum_flowers2', M.sheer('SH_mum_w', '#cfc6b2', .3), c)
    rest = [l.make('mum_leaves', green, c), s.make('mum_stems', green, c)]
    for i, (x, y, k, q) in enumerate(((.18, 11.85, 0, 1.), (-.2, 11.55, 0, .85), (3.25, 11.88, 1, .95), (3.68, 11.72, 0, .8), (-1.05, 10.75, 0, .9))):
        pot(f'mum_pot{i}', .135 * q, .2 * q, terra, c, (x, y, LAND + .02))
        G.moved([fl[k], *rest], (x, y, LAND + .02 + .16 * q), rng.uniform(0, 6), q, c)
    for o in (*fl, *rest):
        o.location = (0, 0, -40)


def clean(c):
    """扫到一半：扫帚靠墙、簸箕半筐叶子、一小堆落叶。"""
    bam = M.aged(G.varied(M.plain('bam_dry', (.36, .25, .11), .6), .3, .02, .15), patch=.4)
    lit = G.varied(M.plain('litter', (.2, .1, .03), .65), .5, .06, .25)
    foot, top = np.array([3.0, 11.55, LAND + .02]), np.array([3.16, NY - .17, LAND + 1.62])
    d = G.unit(top - foot)
    b = G.Bag()
    G.round_tube(b, [foot + d * .45, foot + d * 1., top], [.013, .012, .011], 8)
    for i in range(210):                                      # 竹枝扎的头
        a, r = rng.uniform(0, 6.283), math.sqrt(rng.uniform())
        o = np.array([math.cos(a) * r, math.sin(a) * r * .5, 0])
        G.round_tube(b, [foot + d * .56 + o * .016, foot + d * .3 + o * .06, foot + d * rng.uniform(0, .06) + o * .17 + (0, 0, .01)], [.0022, .0018, .001], 3)
    for k in (.42, .48, .54):
        G.round_tube(b, [foot + d * k + np.array([math.cos(a) * .024, math.sin(a) * .022, 0]) for a in np.linspace(0, 6.4, 14)], [.004] * 14, 4)
    b.make('broom', bam, c, True)
    # 竹簸箕：三面有帮
    b, w = G.Bag(), .46
    for i in range(26):
        t = i / 25
        x = (t - .5) * w
        G.ribbon(b, [(x * 1.12, -.24, .004), (x, .05, .008 + .003 * (i % 2)), (x * .96, .2, .035), (x * .92, .25, .15)], .017, .003)
    for j in range(17):
        y = -.23 + j * .027
        e = (w / 2) * (1.1 - .25 * (y + .23))
        G.ribbon(b, [(-e - .02, y, .13 * min(1, (y + .26) * 3.2)), (-e + .02, y, .02), (0, y, .012), (e - .02, y, .02), (e + .02, y, .13 * min(1, (y + .26) * 3.2))], .02, .003)
    G.round_tube(b, [(-.28, -.24, .01), (-.27, 0, .13), (-.22, .24, .155), (0, .27, .16), (.22, .24, .155), (.27, 0, .13), (.28, -.24, .01)], [.009] * 7, 6)
    K.place(b.make('dustpan', bam, c), (2.55, 11.1, LAND + .025), (0, 0, 2.4))
    n = 260
    q = rng.normal(0, 1, (n, 2)) * (.09, .07)
    G.litter('dustpan_leaves', np.c_[2.55 + q[:, 0], 11.05 + q[:, 1], LAND + .05 + .08 * np.exp(-(q ** 2).sum(1) / .008) * rng.uniform(.3, 1, n)], 'oval', .055, lit, c, 5, .6)
    q = rng.normal(0, 1, (520, 2)) * (.3, .2)
    G.litter('leaf_heap', np.c_[1.95 + q[:, 0], 10.6 + q[:, 1], LAND + .025 + .1 * np.exp(-(q ** 2).sum(1) / .06) * rng.uniform(.2, 1, 520)], 'oval', .06, lit, c, 6, .5)


def build():
    c, m = K.coll('PROPS'), mats()
    terra = M.aged(M.ph('terra', 'rock_boulder_dry', .6, sat=.2, tint=(.62, .33, .22), nor=.25), damp=.8, patch=.6, wear=.3, z0=LAND, high=.25, dirt='#4c4a38')
    lac = M.aged(M.ph('lacquer', 'wood_table_worn', .8, tint=(.36, .18, .13), rough=.6), wear=.4, dust=.3)
    X = [-7.1, -5.2, -3.2, -1.3]
    # 匾、楹联
    panel('bian_hall', 1.3, .52, (HALL[0], 6.29, 3.47), 0, 'bian_hall', lac, c, -.14)
    for x, t in ((X[1], 'lian_b'), (X[2], 'lian_a')):         # 上联在右（从屋里往外为左）
        panel(t, .16, 1.15, (x, 6.33, 2.32), 0, t, lac, c, 0, .02)
    k = math.radians(-120 + 90)
    panel('bian_pav', .72, .3, (PAV[0] - 1.5 * math.sin(math.radians(30)) * 1.02, PAV[1] - 1.5 * math.cos(math.radians(30)) * 1.02, 3.2), -math.radians(30), 'bian_pav', lac, c, -.1)
    # 竹帘：水榭两幅卷了一半，廊子一幅忘了卷
    bl = M.aged(G.varied(M.plain('blind', (.13, .098, .058), .8), .3, .02, .1), patch=.4, dust=.2)
    blind('blind_a', 1.72, .72, ((X[0] + X[1]) / 2, 6.6, 3.45), 0, c, bl)
    blind('blind_b', 1.72, .5, ((X[2] + X[3]) / 2, 6.6, 3.45), 0, c, bl)
    blind('blind_c', 2.5, 1.55, (-10.92, -7.9 + 2.833 * 5.5, 2.78), math.pi / 2, c, bl)
    blind('blind_d', 2.5, .55, (-10.92, -7.9 + 2.833 * 1.5, 2.78), math.pi / 2, c, bl)
    # 水榭里的桌椅
    table('hall_table', 1.7, .55, .84, (HALL[0], 9.75, HF + .02), 0, lac, c)
    chair('chair_a', (HALL[0] - 1.35, 9.6, HF + .02), .12, lac, c)
    chair('chair_b', (HALL[0] + 1.32, 9.55, HF + .02), -.2, lac, c)
    table('hall_square', .92, .92, .8, (HALL[0] + .15, 8., HF + .02), .03, lac, c)
    chair('chair_c', (HALL[0] - .72, 8.05, HF + .02), 1.75, lac, c)
    chair('chair_d', (HALL[0] + 1.1, 7.8, HF + .02), -1.35, lac, c)
    vase = M.plain('celadon', (.3, .38, .33), .2, coat=.4)
    K.lathe('vase', [(0, 0), (.06, 0), (.095, .1), (.1, .18), (.06, .27), (.035, .32), (.04, .37), (.034, .37), (.03, .32), (0, .3)], 40, vase, c, loc=(HALL[0] - .6, 9.75, HF + .86))
    for x in (X[0] + .95, HALL[0], X[3] - .95):
        lantern((x, 7.5, 2.95), c, m['wood_s'])
    # 亭子里的石桌鼓凳
    x, y = PAV[0] - .1, PAV[1] + .1
    K.lathe('st_table', [(0, 0), (.24, 0), (.25, .06), (.17, .14), (.15, .4), (.2, .58), (.24, .62), (.42, .63), (.44, .65), (.44, .69), (.42, .705), (0, .705)], 48, m['stone'], c, loc=(x, y, PF + .016), wobble=.002)
    for a in (.5, 2.0, 3.7, 5.2):
        K.lathe('st_stool', [(0, 0), (.13, 0), (.14, .03), (.185, .16), (.19, .22), (.185, .28), (.145, .4), (.135, .42), (0, .425)], 36, m['stone'], c, loc=(x + .74 * math.cos(a), y + .74 * math.sin(a), PF + .016), wobble=.0015)
    tea((x - .17, y - .04, PF + .016 + .706), c)
    mums(c, terra)
    clean(c)
    # 水缸、石凳上的盆景
    vat = M.aged(M.ph('vat', 'rock_boulder_dry', .8, sat=.25, tint=(.32, .27, .21), nor=.3, rough=.6), damp=.6, patch=.5, z0=LAND, high=.4, dirt='#2e3323')
    K.lathe('vat', [(0, 0), (.24, 0), (.27, .05), (.4, .34), (.42, .5), (.38, .62), (.41, .64), (.41, .68), (.36, .68), (.34, .62), (0, .6)], 56, vat, c, loc=(4.75, 11.7, LAND + .01), wobble=.004)
    K.lathe('vat_water', [(0, .635), (.35, .635)], 40, M.plain('vat_water', (.008, .013, .008), .03), c, loc=(4.75, 11.7, LAND + .01))
    G.lily_pads('vat_pads', np.array([(4.6, 11.6), (4.9, 11.78), (4.72, 11.86), (4.85, 11.52)]), np.array([.09, .075, .06, .065]), M.plain('pad2', (.05, .09, .025), .35), c, 8).location.z = LAND + .647
    K.box('bonsai_stand', (.5, .34, .56), (-.72, 12.0, LAND + .28), mat=m['stone'], c=c, bev=.015, wobble=.004, cuts=3)
    K.box('bonsai_tray', (.46, .28, .075), (-.72, 12.0, LAND + .6), mat=terra, c=c, bev=.012)
    from mod_rocks import rockmat                             # 供石：盆里一块小湖石，脚下种书带草
    K.place(G.taihu('bonsai_rock', .24, .16, .36, rockmat('taihu_mini', (.4, .405, .4), .4), c, 15, holes=12, res=80, lobes=5), (-.74, 12.0, LAND + .625), (0, .05, .4))
    grass = G.leaf('LF_ophiopogon', ['#15220f', '#223217', '#33451f', '#55592c'], .25)
    for i, (x, y) in enumerate(((-.9, 11.95), (-.58, 11.97), (-.62, 12.07), (-.88, 12.06))):
        G.moved([G.tuft('bonsai_grass', grass, c, i, 45, .11, .0028, .02)], (x, y, LAND + .635), 0, 1, c, True)
    # 池边小木牌
    K.box('sign_post', (.035, .035, .5), (-2.9, -8.35, LAND + .2), (0, .04, .1), lac, c, bev=.004)
    K.uv_planar(K.box('sign', (.34, .016, .15), (-2.89, -8.37, LAND + .43), (0, .04, math.pi + .1), M.picture('sign', f'{TEX}/sign.png', .8), c, bev=.003), 'Y')
