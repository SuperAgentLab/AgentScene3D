"""摆件：壁炉台、茶几、边几、玄关桌、绿植、南墙的小画。"""
import math
import random
from lib import arch as A, core as K, mat as M, props as P
from mod_furniture import TABLE, TABLE2, TEX
from mod_joinery import FX, FY, cloths, pages
from mod_shell import H, W


def branches(c, x, y, z, seed, n=6, h=.75):
    """花瓶里的枝条：弯枝加小叶。z 是瓶口高度。"""
    rng = random.Random(seed)
    wood, leaf = M.plain('twig', M.hexc('#5a4433'), .8), M.sheer('SH_leaf', M.hexc('#7d8450'), .4)
    proto = K.grid('leaf', .022, .05, 4, 6, leaf, c, lambda u, v: ((u - .5) * .03 * math.sin(math.pi * min(1, v * .96 + .04)), .004 * math.cos(u * 6), v * .055))
    for _ in range(n):
        a, lean, L = rng.uniform(0, 6.28), rng.uniform(.12, .42), h * rng.uniform(.7, 1.05)
        pts = [(x + math.cos(a) * lean * L * t ** 1.5, y + math.sin(a) * lean * L * t ** 1.5, z - .2 + (L + .2) * t) for t in (0, .3, .5, .7, .85, 1)]
        K.tube('twig', pts, .0026, wood, c, res=6, taper=.35)
        for _ in range(20):
            j = rng.randrange(2, 5)
            p = K.Vector(pts[j]).lerp(K.Vector(pts[j + 1]), rng.random())
            if p.z > z + .06:
                K.dup(proto, p, (rng.uniform(.4, 1.5), rng.uniform(-.4, .4), rng.uniform(0, 6.28)), rng.uniform(.7, 1.25))
    K.bpy.data.objects.remove(proto)


def cup(c, x, y, z):
    m = M.plain('china', M.hexc('#eee9df'), .22, coat=.4)
    K.lathe('saucer', [(0, .001), (.04, .001), (.07, .009), (.071, .012), (.04, .005), (0, .005)], 48, m, c, loc=(x, y, z))
    K.lathe('cup', [(0, .006), (.024, .006), (.036, .03), (.04, .062), (.037, .062), (.033, .03), (.022, .011), (0, .011)], 48, m, c, loc=(x, y, z))
    K.lathe('coffee', [(0, .042), (.0345, .042)], 40, M.plain('coffee', M.hexc('#2a1709'), .08), c, loc=(x, y, z))
    K.tube('cup_ear', [(x + .037, y, z + .052), (x + .06, y, z + .05), (x + .06, y, z + .028), (x + .034, y, z + .022)], .0035, m, c, res=8, sub=6)


def framed(c, wall, s, z, w, h, tex, wood, mount=.07, tilt=0.):
    """一幅带卡纸的画；tilt 是挂歪的角度（弧度）。"""
    paper = M.plain('mount', M.hexc('#d9d2c0'), .9)
    for name, off, size, m in (('frame', .016, (w, .03, h), wood), ('mount', .0325, (w - .04, .004, h - .04), paper), ('art', .0355, (w - .04 - 2 * mount, .003, h - .04 - 2 * mount), M.picture(tex[:-4] + '_s', TEX + tex, .7))):
        o = wall.box('hung_' + name, s, z, off, size, mat=m, c=c, bev=.004 if name == 'frame' else 0)
        o.rotation_euler.rotate_axis('Y', tilt)
        if name == 'art':
            K.uv_planar(o, 'Y')


def gallery(c):
    """沙发上方一墙大小不一的画：两幅镀金老画、一张圆照片、几幅自己画的，挂得不太正。"""
    south, black, oakish = A.Wall((0, 0), (W, 0), H), M.plain('frame_black', .025, .45), M.ph('oak', 'diagonal_parquet', 2.2, tint=(.95, .85, .72))
    P.put('fancy_picture_frame_02', (3.05, .045, 1.95), 180, 1.05, c=c, tilt=(0, .7), center=True)
    P.put('fancy_picture_frame_01', (4.02, .015, 2.17), 180, 1.05, c=c, tilt=(0, -.8), center=True)
    P.put('hanging_picture_frame_03', (2.4, .018, 1.72), 180, .85, c=c, tilt=(0, 1.2), center=True)
    framed(c, south, 3.68, 1.62, .34, .44, 'botanic.jpg', black, .045, .012)
    framed(c, south, 4.22, 1.58, .5, .36, 'sea.jpg', oakish, .03, -.01)
    framed(c, south, 4.78, 1.95, .5, .66, 'art_small.jpg', black, .08, .008)
    framed(c, south, 2.38, 2.28, .36, .46, 'art_big.jpg', oakish, .05, -.014)
    framed(c, south, 6.2, 1.8, .62, .46, 'sea.jpg', M.plain('gilt', M.hexc('#8a6a38'), .45, .8), .0, .01)


def magazine(c, tex, loc, rz, seed=0):
    """软封面杂志：中间微鼓、一角翘起。"""
    m = M.picture(tex[:-4], TEX + tex, .35, coat=.2)
    o = K.grid('magazine', .21, .28, 16, 20, m, c, lambda u, v: ((u - .5) * .21, (v - .5) * .28, .009 + .003 * math.sin(u * 3) + .022 * max(0, u + v - 1.55) ** 1.5 * (1 if seed % 2 else .3)))
    K.solidify(o, .007, -1)
    return K.place(o, loc, (0, 0, rz))


def slipper(c, x, y, rz, side):
    felt, sole = M.ph('felt', 'poly_wool_herringbone', .2, color=M.hexc('#59534a'), sheen=.4), M.plain('sole', M.hexc('#2e2822'), .8)
    out = lambda t: .046 * (1 - .22 * math.sin(math.pi * min(1, max(0, (t - .15) / .5)))) * min(1, (math.sin(math.pi * min(1, max(0, t))) * 2.6)) ** .5
    for name, m, z, k in (('slipper_sole', sole, .0, 1.), ('slipper_bed', felt, .012, .93)):
        o = K.grid(name, .1, .27, 10, 30, m, c, lambda u, v, z=z, k=k: ((u - .5) * 2 * out(v) * k, (v - .5) * .27 * k, z + .012 + .006 * (1 - v) ** 2), tile=.2)
        K.solidify(o, .012, -1)
        K.place(o, (x, y, .016), (0, 0, rz))
    top = K.grid('slipper_top', .1, .15, 18, 18, felt, c, lambda u, v: (-math.cos(math.pi * u) * out(.45 + .54 * v) * 1.02, (.45 + .54 * v - .5) * .27 + .012 * math.sin(math.pi * u) * (1 - v) * -1, .02 + math.sin(math.pi * u) ** .8 * (.058 * (1 - v ** 2.4) + .004)), tile=.2)
    K.solidify(top, .005, -1)
    K.place(top, (x, y, .016), (0, 0, rz))


def build():
    c = K.coll('PROPS')
    page = pages()
    # 壁炉台
    top = 1.058
    P.put('ornate_mirror_01', (FX, FY - .06, top), 0, (1.9, 1.6, 1.9), c=c, tilt=(-2.2, 0))
    P.put('brass_candleholders', (FX - .68, FY - .15, top), 10, .9, 'holder_01', c=c)
    P.put('brass_candleholders', (FX - .56, FY - .1, top), 40, .72, 'holder_01', c=c)
    P.put('marble_bust_01', (FX + .66, FY - .13, top), 18, .72, c=c)
    # 大茶几
    x, y, h, _ = TABLE
    t = A.flat_books('coffee_books', (x - .2, y + .14, h), cloths('rust', 'cream', 'ink'), page, c, .35, 2, (.24, .32), 4)
    P.put('wooden_bowl_02', (x - .2, y + .14, t), 0, 1.15, c=c)
    P.put('ceramic_vase_02', (x + .16, y + .2, h), 0, .85, c=c)
    branches(c, x + .16, y + .2, h + .26, 5)
    P.put('tea_set_01', (x + .26, y - .14, h), 0, .8, 'saucer_circular_03', c=c)
    P.put('tea_set_01', (x + .262, y - .142, h + .009), 50, .8, 'cup_small_01', c=c)
    K.lathe('coffee', [(0, 0), (.028, 0)], 32, M.plain('coffee', M.hexc('#2a1709'), .08), c, loc=(x + .26, y - .135, h + .043))
    P.put('tea_set_01', (x + .06, y - .36, h), 200, .8, 'cup_small_02', c=c)
    book = M.picture('open_book', TEX + 'open_book.jpg', .85)
    o = K.grid('open_book', .36, .25, 40, 4, book, c, lambda u, v: ((u - .5) * .36, (v - .5) * .25, .008 + .02 * abs(math.sin(u * 2 * math.pi)) ** .7 * (1 - .35 * abs(2 * u - 1))))
    K.solidify(o, .006, -1)
    K.place(o, (x - .12, y - .24, h), (0, 0, .28))
    # 小茶几
    x, y, h, _ = TABLE2
    P.put('brass_candleholders', (x + .05, y + .06, h), 0, .8, 'holder_02', c=c)
    magazine(c, 'mag1.jpg', (x - .08, y - .08, h), .5, 1)
    P.put('tea_set_01', (x - .1, y - .1, h + .012), 130, .8, ('sugar_cup_01',), c=c)
    P.put('ceramic_vase_01', (5.12, 1.05, 1.2), 0, .8, c=c, drop=True)
    pot = {'_01_pot': M.ph('pot_glaze', 'white_plaster_02', .6, color=M.hexc('#8f8c80'), rough=.7, nor=.5)}
    # 玄关桌
    z = P.floor_under((W - .3, 1.75, 1.15))
    P.put('antique_ceramic_vase_01', (W - .3, 1.2, z), 0, .9, c=c)
    t = A.flat_books('console_books', (W - .32, 2.2, z), cloths('ink', 'cream', 'rust'), page, c, 1.5, 3, (.22, .3), 9)
    P.put('brass_vase_02', (W - .32, 2.2, t), 200, .55, c=c)
    P.put('potted_plant_01', (.5, 2.6, 0), 30, 1.15, c=c, mats=pot)
    P.put('potted_plant_01', (.55, .9, 0), 200, .95, c=c, mats=pot)
    gallery(c)
    clutter(c, page)


def clutter(c, page):
    """人刚起身的样子：地上的书、拖鞋、报纸，桌上的杂志和眼镜。"""
    x, y, h, _ = TABLE
    magazine(c, 'mag0.jpg', (x + .02, y + .02, h), -.5)
    magazine(c, 'mag1.jpg', (x + .035, y - .01, h + .012), -.2, 1)
    P.put('round_spectacles', (x - .15, y - .22, h + .034), 25, 1, c=c)
    # 拆开的信、铅笔；小茶几上的火柴盒和两根用过的火柴
    for k, (dx, dy, rz, tone) in enumerate(((.33, .06, .5, '#d8cdb4'), (.3, .1, .95, '#e6e1d4'))):
        K.box('letter', (.22, .11, .0016), (x + dx, y + dy, h + .001 + .0018 * k), (0, 0, rz), M.plain('letter%d' % k, M.hexc(tone), .85), c, bev=0)
    K.tube('pencil', [(x + .22, y + .1, h + .0075), (x + .36, y + .16, h + .0075)], .0035, M.plain('pencil', M.hexc('#a8792c'), .4), c, smooth=False, res=6)
    a, b, z = TABLE2[0] + .16, TABLE2[1] - .03, TABLE2[2]
    K.box('matchbox', (.053, .036, .014), (a, b, z + .007), (0, 0, .7), M.plain('matchbox', M.hexc('#4a3a30'), .8), c, bev=.0008)
    K.box('match_label', (.05, .033, .0006), (a, b, z + .0143), (0, 0, .7), M.plain('match_label', M.hexc('#c9b98f'), .8), c, bev=0)
    K.box('match_mark', (.024, .02, .0006), (a, b, z + .0148), (0, 0, .7), M.plain('match_mark', M.hexc('#8a3f2c'), .8), c, bev=0)
    for k, r in enumerate((.3, 1.5)):
        q = K.Vector((a - .02 + .015 * k, b + .06 + .03 * k, z + .0016))
        K.tube('match', [q, q + K.Vector((math.cos(r), math.sin(r), 0)) * .042], .0012, M.plain('match', M.hexc('#b89a6c'), .8), c, smooth=False, res=5)
    # 沙发上摊着报纸
    news = M.picture('news', TEX + 'news.jpg', .9)
    o = K.grid('news', .4, .56, 40, 50, news, c, lambda u, v: ((u - .5) * .4, (v - .5) * .56, .012 + .018 * abs(math.sin(u * 6.5 + v * 2)) ** 1.5 + .014 * K.noise.noise(K.Vector((u * 3, v * 4, 1)))))
    K.solidify(o, .003, -1)
    K.place(o, (3.2, 1.42, .465), (.0, .03, 1.2))
    # 地毯边的拖鞋，一正一歪
    slipper(c, 4.75, 1.98, 2.5, 1)
    slipper(c, 4.9, 2.12, 1.7, -1)
    # 右侧书柜前：地上一摞书、靠着的尤克里里、行李箱
    t = A.flat_books('floor_books', (5.72, 5.03, 0), cloths('sand', 'ink', 'olive', 'white', 'rust'), page, c, .2, 6, (.22, .3), 12)
    P.put('Camera_01', (5.72, 5.03, t), 30, 1, c=c)
    P.put('Ukulele_01', (6.2, 5.17, .0), 8, 1.25, c=c, tilt=(-13, 4))
    P.put('vintage_suitcase', (6.95, .55, 0), -84, .95, 'suitcase_01', c=c)
    P.put('fishermans_hat', (6.95, .55, .56), 40, .95, c=c, drop=False)
    # 扶手椅旁：报纸篮和一摞书
    P.put('wicker_basket_01', (1.05, 3.55, 0), 70, (1.05, 1, 1.4), c=c)
    for k in range(4):
        r = K.grid('rolled_news', .3, .4, 20, 6, news, c, lambda u, v, k=k: (.026 * math.cos(u * 9) * (1 + u * .3), (v - .5) * .4, .026 * math.sin(u * 9) * (1 + u * .3)))
        K.solidify(r, .002)
        K.place(r, (1.0 + .04 * k, 3.45 + .06 * k, .1 + .02 * (k % 2)), (.06 * k, 0, 1.2 + .1 * k))
    A.flat_books('chair_books', (1.98, 2.35, .024), cloths('white', 'rust', 'grey'), page, c, .8, 4, (.2, .27), 22)
    # 壁炉台：钟、靠墙的小画、散放的明信片、半瓶酒
    P.put('mantel_clock_01', (FX + .36, FY - .13, 1.058), -6, .8, c=c)
    P.put('postcard_set_01', (FX - .3, FY - .04, 1.058), 0, .9, 'postcard_07', c=c, tilt=(-9, 0))
    P.put('postcard_set_01', (FX - .19, FY - .055, 1.058), 7, .85, 'postcard_12', c=c, tilt=(-12, 0))
    P.put('wine_bottles_01', (FX - .43, FY - .12, 1.058), 30, 1, 'bordeaux', c=c)
