"""画挂画、地毯、报刊、书脊图集，和“哪里磨、哪里脏”的遮罩。书名都是公版经典，报刊名是自拟的。"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from paintlib import marble, noise

rng = np.random.default_rng(7)


def grain(im, amount, scale):
    w, h = im.size
    small = rng.normal(0, 1, (h // scale + 1, w // scale + 1)).astype('f4')
    n = np.asarray(Image.fromarray(small).resize((w, h), Image.BICUBIC))
    return Image.fromarray(np.clip(np.asarray(im).astype('f4') + (n * amount)[..., None], 0, 255).astype('u1'))


def blob(draw, cx, cy, rx, ry, color, wob=.08, turn=0., k=160):
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    r = 1 + sum(wob / (i + 1) * np.sin(a * (i + 2) + rng.uniform(0, 6)) for i in range(4))
    x, y = np.cos(a) * rx * r, np.sin(a) * ry * r
    draw.polygon(list(zip(cx + x * np.cos(turn) - y * np.sin(turn), cy + x * np.sin(turn) + y * np.cos(turn))), fill=color)


def art(path, size, back, shapes, lines):
    """shapes=[(cx, cy, rx, ry, 颜色, 抖动, 转角)]，lines=[(四个控制点, 粗细)]，坐标 0–1。"""
    im = grain(Image.new('RGB', size, back), 5, 60)
    for cx, cy, rx, ry, color, wob, turn in shapes:
        layer = Image.new('L', size, 0)
        blob(ImageDraw.Draw(layer), cx * size[0], cy * size[1], rx * size[0], ry * size[1], 255, wob, turn)
        cover = np.asarray(layer.filter(ImageFilter.GaussianBlur(1.5))).astype('f4') / 255
        streak = rng.normal(0, 1, (size[1], size[0] // 90 + 1)).astype('f4')
        streak = np.asarray(Image.fromarray(streak).resize(size, Image.BICUBIC))
        im = Image.composite(grain(Image.new('RGB', size, color), 7, 9), im, Image.fromarray(np.clip(cover * (240 + streak * 26), 0, 255).astype('u1')))
    d = ImageDraw.Draw(im)
    for pts, w in lines:
        p, t = np.array(pts) * size, np.linspace(0, 1, 400)[:, None]
        q = (1 - t) ** 3 * p[0] + 3 * (1 - t) ** 2 * t * p[1] + 3 * (1 - t) * t ** 2 * p[2] + t ** 3 * p[3]
        for (x, y), r in zip(q, w * (.7 + .35 * np.sin(np.linspace(0, 5, 400)))):
            d.ellipse((x - r, y - r, x + r, y + r), fill=(38, 36, 34))
    grain(grain(im, 4, 2), 3, 4).save(path, quality=93)


art('tex/art_big.jpg', (1500, 1900), (226, 214, 194),
    [(.36, .33, .27, .2, (178, 88, 54), .1, .3), (.63, .57, .25, .22, (74, 82, 60), .12, -.4),
     (.34, .73, .23, .13, (206, 160, 98), .1, .1), (.72, .25, .1, .078, (40, 56, 74), .07, 0)],
    [([(.12, .9), (.4, .6), (.45, .35), (.86, .1)], 6), ([(.2, .52), (.5, .45), (.7, .85), (.9, .78)], 4)])
art('tex/art_small.jpg', (900, 1200), (233, 226, 212),
    [(.5, .4, .28, .2, (40, 56, 74), .06, .2), (.5, .7, .33, .1, (190, 112, 74), .1, 0)], [([(.2, .85), (.3, .3), (.7, .3), (.8, .85)], 5)])

W, H = 2048, 1500
y, x = np.mgrid[0:H, 0:W].astype('f4')
im = grain(Image.new('RGB', (W, H), (222, 212, 194)), 5, 60)
d = ImageDraw.Draw(im)
cols, rows = 6, 4
for i in range(-1, cols + 1):
    for j in range(-1, rows + 1):
        cx, cy = (i + .5) * W / cols, (j + .5) * H / rows
        ring = [(cx, cy - H / rows / 2), (cx + W / cols / 2, cy), (cx, cy + H / rows / 2), (cx - W / cols / 2, cy)]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            t = np.linspace(0, 1, 26)[:, None]
            p = np.array(a) * (1 - t) + np.array(b) * t + rng.normal(0, 2.2, (26, 2))
            p[0], p[-1] = a, b
            d.line([tuple(q) for q in p], fill=(82, 72, 64), width=9)
im = im.filter(ImageFilter.GaussianBlur(1.6))
spots = np.asarray(Image.fromarray(noise(1024, 3, 41)).resize((W, H), Image.BICUBIC))          # 踩旧：中间走动处发灰，零星水渍
im = Image.fromarray(np.clip(np.asarray(im) * (1 - .16 * np.clip(spots * 1.3 + .25, 0, 1))[..., None] * (1, .985, .955), 0, 255).astype('u1'))
arr = np.asarray(im).astype('f4') + (np.sin(y * 2 * np.pi / 6) * 5 + rng.normal(0, 7, (H, W)))[..., None]
Image.fromarray(np.clip(arr, 0, 255).astype('u1')).save('tex/rug.jpg', quality=92)

im = Image.new('RGB', (1400, 1000), (240, 235, 224))
d = ImageDraw.Draw(im)
for page in (0, 700):
    for k in range(27):
        yy, xx, end = 120 + k * 29, page + 90, page + (610 if k % 9 != 8 else 380)
        while xx < end:
            w = int(rng.integers(18, 70))
            d.rectangle((xx, yy, min(xx + w, end + 5), yy + 9), fill=(110, 106, 100))
            xx += w + 11
d.rectangle((790, 120, 1310, 480), fill=(150, 128, 104))
blob(d, 1050, 310, 150, 100, (196, 178, 150))
im.save('tex/open_book.jpg', quality=92)
marble('tex/marble_white.jpg')
marble('tex/marble_dark.jpg', '#24211f', '#34302d', '#a59c90', 9)


def font(name, size):
    return ImageFont.truetype(f'C:/Windows/Fonts/{name}.ttf', size)


# ---- 书脊图集：16 列 × 4 行，每格左 1/8 是封面底色 ----
BOOKS = ('FAUST|GOETHE', 'EMMA|JANE AUSTEN', 'WALDEN|THOREAU', 'CANDIDE|VOLTAIRE', 'ULYSSES|JOYCE', 'DRACULA|STOKER', 'GERMINAL|ZOLA', 'NANA|ZOLA', 'ESSAIS|MONTAIGNE', 'DON QUIXOTE|CERVANTES',
         'THE ODYSSEY|HOMER', 'MIDDLEMARCH|GEORGE ELIOT', 'INFERNO|DANTE', 'HAMLET|SHAKESPEARE', 'WAR AND PEACE|TOLSTOY', 'THE IDIOT|DOSTOEVSKY', 'MADAME BOVARY|FLAUBERT', 'LE ROUGE ET LE NOIR|STENDHAL',
         'POEMS|KEATS', 'ITALIAN VILLAS|WHARTON', 'WALKING|THOREAU', 'BLEAK HOUSE|DICKENS', 'JANE EYRE|C. BRONTE', 'LES FLEURS DU MAL|BAUDELAIRE', 'ATLAS', 'GARDENS', 'PERSUASION|JANE AUSTEN', 'THE PRINCE|MACHIAVELLI',
         'MOBY DICK|MELVILLE', 'LETTERS|SENECA', 'MEDITATIONS|M. AURELIUS', 'SWANN|PROUST')
INKS = [(228, 220, 203)] * 5 + [(212, 200, 176)] * 4 + [(236, 233, 226)] * 4 + [(34, 33, 32)] * 3 + [(52, 58, 68)] * 3 + [(104, 42, 36)] * 2 + [(150, 84, 48)] * 2 + [(74, 80, 66)] * 2 + [(172, 144, 92)] * 2 + [(116, 110, 102)] * 2 + [(132, 144, 148), (86, 62, 46), (60, 84, 86)]
CW, CH, order = 128, 640, rng.permutation(64)
sheet = Image.new('RGB', (CW * 16, CH * 4))
for k in range(64):
    ink = np.array(INKS[order[k] % len(INKS)]) + rng.integers(-12, 13) + rng.integers(-3, 4, 3)
    light = ink.mean() > 130
    cell = Image.new('RGB', (CW, CH), tuple(int(v) for v in np.clip(ink, 8, 245)))
    d, x0 = ImageDraw.Draw(cell), 16
    title, *who = BOOKS[k % len(BOOKS)].split('|')
    pen = tuple(int(v) for v in ((ink * .22) if light else np.array((206, 178, 118)) if k % 3 else np.array((228, 222, 210))))
    f, style = ('georgia', 'times', 'arialbd', 'pala', 'gara', 'georgiab')[k % 6], k % 5
    try:
        big, small = font(f, 50), font(f, 26)
    except OSError:
        big, small = font('georgia', 50), font('georgia', 26)
    if style == 0:                                               # 上下烫线
        for y0 in (40, 52, CH - 60, CH - 48):
            d.rectangle((x0, y0, CW, y0 + 3), fill=pen)
    elif style == 1:                                             # 色块标签
        d.rectangle((x0, 90, CW, 400), fill=tuple(int(v * .55) for v in ink) if light else (196, 184, 160))
        pen = (232, 224, 206) if light else (40, 34, 30)
    elif style == 2:                                             # 竹节
        for y0 in range(50, CH, 118):
            d.rectangle((x0, y0, CW, y0 + 10), fill=tuple(int(v * .7) for v in ink))
    room = 300
    strip = Image.new('L', (room, CW - x0), 0)
    e = ImageDraw.Draw(strip)
    while e.textlength(title, big) > room - 14 and big.size > 16:
        big = big.font_variant(size=big.size - 2)
    e.text((room / 2, (CW - x0) / 2), title, 255, big, 'mm')
    turned = strip.rotate(-90, expand=True)
    cell.paste(pen, (x0, 95), turned)
    if who:
        strip = Image.new('L', (170, CW - x0), 0)
        ImageDraw.Draw(strip).text((85, (CW - x0) / 2), who[0], 230, small if len(who[0]) < 10 else small.font_variant(size=19), 'mm')
        cell.paste(pen, (x0, 425), strip.rotate(-90, expand=True))
    a = np.asarray(cell).astype('f4')
    yy, xx = np.mgrid[0:CH, 0:CW]
    rub = np.clip(1 - np.minimum(yy, CH - 1 - yy) / 26, 0, 1) + .55 * np.clip(1 - np.minimum(abs(xx - x0), CW - 1 - xx) / 9, 0, 1) * (xx > x0 - 9)
    n = np.asarray(Image.fromarray(noise(512, 8, 100 + k)).resize((CW, CH)))
    rub = np.clip(rub * (.55 + n * .9), 0, 1)[..., None] * rng.uniform(.25, .8)
    a = a * (1 - rub) + (np.array((198, 184, 160)) if not light else ink * .8) * rub
    sun = 1 + rng.uniform(-.07, .05) + n[..., None] * .05                    # 晒褪色、手汗
    sheet.paste(Image.fromarray(np.clip(a * sun + rng.normal(0, 3, (CH, CW, 1)), 0, 255).astype('u1')), ((k % 16) * CW, (3 - k // 16) * CH))
sheet.save('tex/spines.jpg', quality=92)


# ---- 报纸、两本杂志封面 ----
def page_of_print(path, name, size=(1000, 1400), cols=5, paper=(222, 214, 196)):
    im = grain(Image.new('RGB', size, paper), 4, 40)
    d = ImageDraw.Draw(im)
    w, h = size
    d.text((w / 2, 80), name, (30, 28, 26), font('georgiab', 92), 'mm')
    d.line((50, 145, w - 50, 145), (50, 46, 42), 3)
    d.text((w / 2, 200), 'La lumiere du matin sur la ville', (36, 34, 32), font('georgiab', 46), 'mm')
    cw = (w - 100) / cols
    for c in range(cols):
        for k in range(int((h - 330) / 13)):
            y0 = 260 + k * 13
            if 1 <= c <= 2 and y0 < 640:
                continue
            if k % 17 == 16:
                continue
            d.rectangle((50 + c * cw, y0, 50 + c * cw + (cw - 16) * (1 if k % 17 != 15 else rng.uniform(.3, .9)), y0 + 5), fill=(118, 112, 104))
    tone = np.asarray(Image.fromarray(noise(512, 3, 77)).resize((int(cw * 2 - 16), 370)))
    im.paste(Image.fromarray(np.clip(120 + tone * 90 + np.linspace(60, -50, 370)[:, None], 25, 215).astype('u1')).convert('RGB'), (int(50 + cw), 262))
    im.save(path, quality=92)


page_of_print('tex/news.jpg', 'LE COURRIER')
for i, (name, back, ink) in enumerate((('MAISON', (196, 188, 172), (40, 38, 36)), ('Jardins', (92, 104, 88), (232, 226, 210)))):
    im = Image.new('RGB', (840, 1100), back)
    tone = np.asarray(Image.fromarray(noise(512, 2, 60 + i, 4)).resize((720, 760)))
    ph = np.stack([np.clip(v + tone * 60 + np.linspace(35, -45, 760)[:, None], 10, 240) for v in ((150, 138, 120), (84, 104, 74))[i]], -1)
    im.paste(Image.fromarray(ph.astype('u1')), (60, 250))
    ImageDraw.Draw(im).text((420, 135), name, ink, font('georgiab', 150), 'mm')
    grain(im, 3, 3).save(f'tex/mag{i}.jpg', quality=92)

# ---- 植物标本画、海景旧画 ----
im = grain(Image.new('RGB', (900, 1200), (224, 214, 190)), 6, 70)
d = ImageDraw.Draw(im)
for k in range(7):
    x0, y0, a, L = 450, 1010 - k * 105, (-1) ** k * (.95 - k * .07), 300 - k * 26
    for t in np.linspace(0, 1, 60):
        x1, y1 = x0 + np.sin(a) * L * t, y0 - np.cos(a) * L * t
        d.ellipse((x1 - 2, y1 - 2, x1 + 2, y1 + 2), fill=(96, 84, 58))
        if t > .25 and int(t * 60) % 9 == 0:
            for sd in (-1, 1):
                blob(d, x1 + sd * 26 * np.cos(a), y1 + sd * 26 * np.sin(a) - 10, 34, 12, (106 + k * 5, 112, 72), .1, a + sd * .8 - 1.57)
d.line((450, 1080, 450, 250), (92, 78, 54), 6)
d.text((450, 1140), 'Fraxinus excelsior', (84, 74, 60), font('georgiai', 38), 'mm')
grain(im, 5, 5).save('tex/botanic.jpg', quality=92)

W2, H2 = 1400, 900
y, x = np.mgrid[0:H2, 0:W2].astype('f4')
f = lambda c, sd: np.asarray(Image.fromarray(noise(1024, c, sd)).resize((W2, H2), Image.BICUBIC))
sky, brush = f(3, 11), np.asarray(Image.fromarray(noise(1024, 40, 12, 3)).resize((W2 * 3, H2)))[:, W2:W2 * 2]
v = y / H2
col = np.array((112, 122, 126))[None, None] * (1 - v)[..., None] + np.array((206, 186, 150))[None, None] * v[..., None]
col = col + (np.clip(sky * 1.5, -1, 1) * 40)[..., None]
sea = np.clip((v - .62) * 260, 0, 1)[..., None]
col = col * (1 - sea) + (np.array((74, 86, 84)) + (brush * 34 + (1 - abs(x / W2 - .6) * 2).clip(0, 1) * 50)[..., None]) * sea
ridge = .53 + .1 * noise(1024, 3, 15, 4)[200][(x[0] / W2 * 1023).astype(int)] + .3 * np.clip(x[0] / W2 - .22, 0, 1)
hill = np.clip((v - ridge)[..., None] * 200, 0, 1) * (1 - sea)
col = col * (1 - hill) + np.array((70, 72, 62)) * hill
col = (col + brush[..., None] * 14) * (.82, .76, .6) * (1 - .35 * ((x / W2 - .5) ** 2 + (v - .5) ** 2) * 2)[..., None]
Image.fromarray(np.clip(col, 0, 255).astype('u1')).save('tex/sea.jpg', quality=93)

# ---- 地板遮罩：R 脏，G 磨。200 像素/米，图左下角是房间 (0,0) ----
RW, RD, PX = 7.2, 5.6, 200
N = lambda c, sd, o=6: np.asarray(Image.fromarray(noise(1024, c, sd, o)).resize((int(RW * PX), int(RD * PX)), Image.BICUBIC))
gy, gx = np.mgrid[0:int(RD * PX), 0:int(RW * PX)].astype('f4') / PX
walk = Image.new('L', (int(RW * PX), int(RD * PX)), 0)
d = ImageDraw.Draw(walk)
at = lambda *p: [(a * PX, b * PX) for a, b in p]                 # 先按 y 向上画，存盘时翻
d.line(at((7.2, 4.0), (5.9, 4.3), (4.6, 4.6), (2.6, 4.5), (.6, 4.0)), 255, 130, 'curve')
d.line(at((5.9, 4.3), (6.1, 2.6), (6.0, .8)), 230, 110, 'curve')
walk = np.asarray(walk.filter(ImageFilter.GaussianBlur(34))).astype('f4') / 255
wall_d = np.minimum(np.minimum(gx, RW - gx), np.minimum(gy, RD - gy))
scr = Image.new('L', walk.shape[::-1], 0)
d = ImageDraw.Draw(scr)
for cx, cy, r, k in ((5.3, 3.3, .42, 26), (1.75, 3.2, .42, 26), (5.6, 4.4, .9, 60), (6.2, 2.3, .8, 40)):
    for _ in range(k):
        a, b, t = rng.normal(cx, r), rng.normal(cy, r), rng.uniform(0, 6.28)
        L = rng.uniform(.03, .28)
        d.line(at((a, b), (a + np.cos(t) * L * .5 + .01, b + np.sin(t) * L * .5), (a + np.cos(t + .15) * L, b + np.sin(t + .15) * L)), int(rng.uniform(90, 230)), 1)
scr = np.asarray(scr.filter(ImageFilter.GaussianBlur(.5))).astype('f4') / 255
wear = np.clip(walk * (.5 + N(6, 21) * .6) * .75 + scr * .8 + np.clip(N(3, 22) - .35, 0, 1) * .4, 0, 1)
dirt = np.clip(np.exp(-wall_d / .07) * (.55 + N(9, 23) * .5) + np.clip(N(5, 24) - .45, 0, 1) * .5, 0, .8)
for cx, cy, r in ((.5, 2.55, .2), (.62, .92, .19)):              # 花盆浇水的水圈
    q = np.hypot(gx - cx, gy - cy)
    dirt = np.maximum(dirt, np.exp(-((q - r) / .008) ** 2) * .5 + (q < r) * .12)
soot = np.exp(-(((gx - 3.6) / .62) ** 2 + ((gy - 5.0) / .16) ** 2)) * (.45 + N(8, 25) * .4)
dirt = np.clip(np.maximum(dirt, soot), 0, .85)
Image.fromarray((np.stack([dirt, wear, wear * 0], -1)[::-1] * 255).astype('u1')).save('tex/floor.png')

# ---- 壁炉口熏黑（1.8 × 1.1 米，XZ）、茶几台面杯印（1 × 1 米，XY） ----
gy, gx = np.mgrid[0:660, 0:1080].astype('f4') / 600
n = np.asarray(Image.fromarray(noise(1024, 6, 31)).resize((1080, 660)))
out = np.maximum(abs(gx - .9) - .47, gy - .8)
soot = np.clip(np.exp(-np.maximum(out, 0) / (.045 + .05 * np.clip(gy, 0, 1))) * (.62 + n * .5) * np.clip(gy * 1.3 + .1, 0, 1), 0, .92)
Image.fromarray((np.stack([soot, soot * 0, soot * 0], -1)[::-1] * 255).astype('u1')).save('tex/soot.png')
gy, gx = np.mgrid[0:1000, 0:1000].astype('f4') / 1000
ring = sum(np.exp(-((np.hypot(gx - a, gy - b) - r) / .0016) ** 2) * k * np.clip(.7 + noise(1000, 4, 50 + i) * .8, 0, 1) for i, (a, b, r, k) in enumerate(((.7, .3, .036, .5), (.32, .7, .04, .35), (.75, .33, .036, .28), (.45, .2, .03, .4))))
Image.fromarray((np.stack([np.clip(ring * 1.5 + np.clip(noise(1000, 7, 57) - .5, 0, 1) * .45, 0, .7), ring * 0, ring * 0], -1)[::-1] * 255).astype('u1')).save('tex/rings.png')
