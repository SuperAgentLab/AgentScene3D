"""家具：沙发、茶几、扶手椅、地毯、吊灯、落地灯、玄关桌、大画。"""
import math
import os
import random
from lib import arch as A, core as K, light as LT, mat as M, props as P
from mod_shell import D, H, W, mats, stone

TEX = os.environ['AGENTSCENE3D_DIR'] + '/tex/'
SX, SY = 3.5, 1.2                       # 沙发中心
TABLE = (3.3, 2.72, .36, .5)            # 大茶几 x y 高 半径
TABLE2 = (3.98, 3.12, .46, .3)          # 小茶几


def oak():
    return M.ph('oak', 'diagonal_parquet', 2.2, tint=(.95, .85, .72))


def rug(c):
    m = M.picture('rug', TEX + 'rug.jpg', .95, nor_tex=('poly_wool_herringbone', 9))
    w, h = 3.8, 2.75

    def lie(u, v):
        z = .013 + .002 * K.noise.noise(K.Vector((u * 9, v * 7, 0)))
        z += .02 * math.exp(-((u - .8 + (v - .5) * .12) / .011) ** 2) * max(0, math.sin(math.pi * min(1, v / .55))) ** .7     # 被脚蹭起来的一道褶
        curl = max(0, (u - .93) / .07 + (.09 - v) / .09 - .75)                                                         # 右前角卷起
        return (u - .5) * w - .03 * curl, (v - .5) * h + .03 * curl, z + .045 * curl ** 1.6
    r = K.grid('rug', w, h, 240, 160, m, c, lie)
    K.solidify(r, .0105, -1)
    K.place(r, (3.55, 2.55, 0), (0, 0, .012))
    A.pile('rug_pile', lie, w, h, TEX + 'rug.jpg', c, (3.55, 2.55, 0), .012)
    wool, rng = M.plain('rug_fringe', M.hexc('#d8ccb4'), .95), random.Random(3)
    for s in (-1, 1):
        for i in range(130):
            y = (i + .5) / 130 * h - h / 2
            if s > 0 and y < -h * .4:
                continue
            f = K.tube('fringe', [(s * w / 2, y, .009), (s * (w / 2 + .03), y + rng.uniform(-.006, .006), .005), (s * (w / 2 + .06), y + rng.uniform(-.014, .014), .003)], .0028, wool, c, res=5, sub=2)
            K.parent(f, r)


def sofa(c):
    cloth = M.ph('sofa_cloth', 'poly_wool_herringbone', .4, sat=.25, tint=(3.5, 3.4, 3.15), nor=2, sheen=.25)
    w, d = 2.55, 1.0
    y0 = SY - d / 2
    seats = []
    A.cushion('sofa_base', (w, d, .2), .05, .0, cloth, c, (SX, SY, .22), wrinkle=.002)
    sw = (w - .4) / 2
    for s in (-1, 1):
        seats.append(A.cushion('sofa_arm', (.2, d, .44), .06, .008, cloth, c, (SX + s * (w / 2 - .1), SY, .37), seed=s + 5, n=44, crease=.012))
        for y in (y0 + .1, y0 + d - .1):
            K.box('sofa_foot', (.05, .05, .12), (SX + s * (w / 2 - .12), y, .073), mat=oak(), c=c, bev=.006)
        seats.append(A.cushion('sofa_seat', (sw - .008, d - .27, .17), .05, .018, cloth, c, (SX + s * sw / 2, SY + .125 + .012 * s, .395), (0, 0, .008 * s), .008, s + 9, 56, .045 if s > 0 else .032, .016))
        A.cushion('sofa_back_cushion', (sw - .012, .2, .43), .08, .035, cloth, c, (SX + s * sw / 2, y0 + .30, .655 - .012 * s), (.2 + .05 * s, .025 * s, .02 * s), .013, s + 14, 50, .035, .022)
    A.cushion('sofa_back', (w - .3, .2, .6), .07, .0, cloth, c, (SX, y0 + .1, .45), seed=2)
    p = {n: M.ph('pillow_' + n, t, .25, color=M.hexc(h), sheen=.6 if t == 'velour_velvet' else .1) for n, h, t in
         (('rust', '#a25a3c', 'velour_velvet'), ('olive', '#636849', 'velour_velvet'), ('cream', '#ddd3bf', 'rough_linen'), ('ink', '#33424f', 'rough_linen'))}
    for x, dy, size, m, lean, rz in ((-.86, .58, .5, 'ink', .42, .2), (-.52, .74, .44, 'cream', .86, -.35), (.86, .58, .5, 'rust', .4, -.22), (.42, .66, .42, 'olive', .62, .3)):
        A.pillow('pillow', size, size, .17, p[m], c, (SX + x, y0 + dy, .47), (lean, .06 * math.sin(x * 9), rz), .075, seed=x * 9)
    # 毯子随手扔在右扶手上，布料模拟落稳
    throw = M.ph('throw', 'fabric_pattern_07', .3, color=M.hexc('#8d4d33'), sheen=.3)
    A.toss('throw', 1.5, 1.15, throw, seats, (SX + w / 2 - .22, SY + .22, .78), .35, .6, c, 3)


def tables(c, brass):
    marble = M.stain(M.picture('marble_table', TEX + 'marble_white.jpg', .34, 1.3, coat=.25), TEX + 'rings.png', (1, 1), '#6e4a2a', 'XY', (TABLE[0] - .5, TABLE[1] - .5))
    dark = M.aged(stone('dark'), dust=.4)
    for (x, y, h, r), m in ((TABLE, marble), (TABLE2, dark)):
        t = .032
        K.lathe('table_top', [(0, h - t), (r - .012, h - t), (r - .003, h - t + .004), (r, h - t + .012), (r, h - .01), (r - .003, h - .003), (r - .01, h), (0, h)], 96, m, c, loc=(x, y, 0))
        if r > .4:
            for k in range(3):
                a = k * 2 * math.pi / 3 + .5
                K.lathe('table_leg', [(0, .013), (.075, .013), (.08, .018), (.08, h - t), (0, h - t)], 48, m, c, loc=(x + math.cos(a) * r * .56, y + math.sin(a) * r * .56, 0))
        else:
            K.lathe('table_foot', [(0, .013), (.2, .013), (.2, .022), (.03, .03), (.022, .05), (.022, h - t)], 48, brass, c, loc=(x, y, 0))


def globe_lamp(c, brass):
    """六球黄铜吊灯。"""
    x, y, z = 3.5, 2.7, 2.42
    glow = M.emit('EM_globe', M.hexc('#ffe0b8'), 1.5)
    K.lathe('canopy', [(0, -.03), (.02, -.03), (.055, -.012), (.055, 0), (0, 0)], 40, brass, c, loc=(x, y, H - .05))
    K.tube('stem', [(x, y, H - .06), (x, y, z - .02)], .009, brass, c, smooth=False, res=12)
    K.lathe('hub', [(0, -.05), (.018, -.045), (.03, -.02), (.03, .02), (.018, .045), (0, .05)], 32, brass, c, loc=(x, y, z))
    ball = [(.075 * math.sin(t), .075 - .075 * math.cos(t)) for t in [k * math.pi / 16 for k in range(17)]]
    for i in range(6):
        a = i * math.pi / 3 + .2
        r, dz = (.52, .06) if i % 2 else (.4, -.1)
        ex, ey, ez = x + r * math.cos(a), y + r * math.sin(a), z + dz
        K.tube('arm', [(x, y, z), (x + r * .5 * math.cos(a), y + r * .5 * math.sin(a), ez - .05), (x + r * .85 * math.cos(a), y + r * .85 * math.sin(a), ez - .045), (ex, ey, ez), (ex, ey, ez + .03)], .006, brass, c, res=10, sub=8)
        K.lathe('cup', [(0, 0), (.03, 0), (.034, .012), (.026, .02), (0, .02)], 28, brass, c, loc=(ex, ey, ez + .022))
        K.lathe('globe', ball, 40, glow, c, loc=(ex, ey, ez + .038)).visible_shadow = False
        LT.lamp('L_globe', (ex, ey, ez + .113), 1.6, M.hexc('#ffd9ae'), .07)


def floor_lamp(c, brass, x, y):
    shade = M.sheer('SH_shade', M.hexc('#efe3cc'), .5)
    K.lathe('lamp_foot', [(0, 0), (.15, 0), (.152, .008), (.148, .018), (.02, .026), (.01, .04)], 56, brass, c, loc=(x, y, 0))
    K.tube('lamp_pole', [(x, y, .03), (x, y, 1.42)], .009, brass, c, smooth=False, res=12)
    K.lathe('lamp_shade', [(.235, 0), (.175, .3), (.173, .3), (.233, 0), (.235, 0)], 72, shade, c, loc=(x, y, 1.36))
    for r, z in ((.235, 1.36), (.175, 1.66)):
        K.tube('lamp_rim', [(x + r * math.cos(t), y + r * math.sin(t), z) for t in [k * math.pi / 24 for k in range(48)]], .0028, brass, c, cyclic=True, sub=1, res=6)
    for k in range(3):
        t = k * 2.094
        K.tube('lamp_spider', [(x, y, 1.42), (x + .223 * math.cos(t), y + .223 * math.sin(t), 1.42)], .002, brass, c, smooth=False, res=6)
    K.lathe('bulb', [(0, 0), (.02, .01), (.03, .04), (.02, .07), (0, .08)], 20, M.emit('EM_bulb', M.hexc('#ffd9a8'), 14), c, loc=(x, y, 1.43)).visible_shadow = False
    LT.lamp('L_floor', (x, y, 1.5), 8, M.hexc('#ffc98f'), .04)


def big_art(c):
    east = A.Wall((W, 0), (W, D), H)
    s, z, w, h, f = 1.75, 1.93, 1.18, 1.5, .022
    pic = east.box('art_big', s, z, .03, (w, .03, h), mat=M.picture('art_big', TEX + 'art_big.jpg', .75, nor_tex=('rough_linen', 5)), c=c, bev=0)
    K.uv_planar(pic, 'Y')
    for ds, dz, size in ((-w / 2 - f / 2, 0, (f, .05, h + 2 * f)), (w / 2 + f / 2, 0, (f, .05, h + 2 * f)), (0, -h / 2 - f / 2, (w, .05, f)), (0, h / 2 + f / 2, (w, .05, f))):
        east.box('art_frame', s + ds, z + dz, .027, size, mat=oak(), c=c, bev=.002)


def build():
    c = K.coll('FURNITURE')
    brass = mats()[3]
    rug(c)
    sofa(c)
    tables(c, brass)
    globe_lamp(c, brass)
    floor_lamp(c, brass, 1.72, .72)
    for o in P.put('ArmChair_01', (1.75, 3.2, .001), 64, c=c) + P.put('ArmChair_01', (5.32, 3.36, .001), -112, c=c):
        for m in o.data.materials:
            M.aged(m, patch=.5, wear=.5, dust=.35, worn='#7b5a3c')
    # 落地灯的电线：绕过沙发背后，拖到南墙插座
    K.tube('cord', [(1.72, .60, .012), (1.62, .46, .005), (1.4, .52, .004), (1.22, .36, .004), (1.3, .2, .004), (1.17, .08, .006), (1.15, .035, .12), (1.15, .03, .29)], .0035, M.plain('cord', .02, .5), c, res=8, sub=10)
    K.box('plug', (.04, .034, .04), (1.15, .028, .3), mat=M.plain('cord', .02, .5), c=c, bev=.008)
    P.put('side_table_tall_01', (5.12, 1.05, 0), 20, .78, c=c)
    P.put('ClassicConsole_01', (W - .33, 1.75, 0), -90, (1, .95, .95), c=c)
    big_art(c)
