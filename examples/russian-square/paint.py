"""画广场地面（雪、泥、车辙、脚印）、招牌、亮灯的窗。输出到 tex/。"""
import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex')
os.makedirs(OUT, exist_ok=True)
W, H, NX = 74., 66., 4096                       # 图铺满的范围（米）、宽像素
NY = int(NX * H / W)
PX = NX / W
rng = np.random.default_rng(4)
yy, xx = np.mgrid[0:NY, 0:NX].astype('f4')
xx, yy = xx / PX - W / 2, H / 2 - yy / PX        # 世界坐标，图上边是北


def fbm(size, power=1.6, seed=0):
    """频谱噪声：size 米以上的起伏被压掉，越细越弱。约 -1..1。"""
    r = np.random.default_rng(seed)
    n = (NY // 2, NX // 2)
    f = np.fft.rfft2(r.standard_normal(n).astype('f4'))
    ky, kx = np.fft.fftfreq(n[0], 2 / PX)[:, None], np.fft.rfftfreq(n[1], 2 / PX)[None]
    k = np.hypot(kx, ky)
    a = np.fft.irfft2(f / (k ** 2 + (1 / size) ** 2) ** (power / 2), n).astype('f4')
    a = (a - a.mean()) / a.std() / 2
    return np.asarray(Image.fromarray(a).resize((NX, NY), Image.BICUBIC))


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def line(pts, n=60):
    """过各点的平滑折线（Catmull-Rom），按 5 厘米重采样。"""
    p = np.array([pts[0], *pts, pts[-1]], float)
    q = []
    for i in range(1, len(p) - 2):
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        a, b, c, d = p[i - 1:i + 3]
        q.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    q = np.vstack(q + [p[-2:-1]])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    u = np.arange(0, s[-1], .05)
    return np.c_[np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1])]


def pix(p):
    return [((x + W / 2) * PX, (H / 2 - y) * PX) for x, y in p]


def stroke(lines, width, blur):
    im = Image.new('L', (NX, NY))
    d = ImageDraw.Draw(im)
    for l in lines:
        d.line(pix(l), fill=255, width=max(1, int(width * PX)), joint='curve')
    return np.asarray(im.filter(ImageFilter.GaussianBlur(blur * PX)), 'f4') / 255


def side(l, off):
    t = np.gradient(l, axis=0)
    t /= np.hypot(*t.T)[:, None] + 1e-9
    return l + np.c_[-t[:, 1], t[:, 0]] * off


CARS = [line(p) for p in (
    [(-27.6, -33), (-27.2, -12), (-27.5, 6), (-27, 33)], [(-25.6, -33), (-25.9, -8), (-25.3, 12), (-25.8, 33)],
    [(27.4, -33), (27, -5), (27.6, 14), (27.1, 33)], [(25.3, -33), (25.7, 2), (25.2, 33)],
    [(-37, -21), (-10, -21.6), (14, -20.8), (37, -21.4)], [(-37, -23), (0, -23.4), (37, -22.8)],
    [(-26, -15), (-17, -9.5), (-6, 2), (2, 8), (13, 8.6), (26, 3)], [(-25.8, -12), (-14, -6.2), (-5, 4.4), (6.4, 9.4)], [(26, 14), (18, 9.5), (8.6, 9.2)])]
WALKS = [line(p) for p in (
    [(-17, -21), (-9, -10), (-3.6, 2), (0, 11.5)], [(0, -21), (3.4, -9), (3.2, 2), (.4, 11.5)], [(17, -19), (9, -6), (3, 5), (.6, 11.5)],
    [(-30.5, -6), (-17, -1), (-11, 6), (-1, 11.5)], [(30.5, -3), (17, 2), (7, 7), (1, 11.5)], [(-11.8, -20), (-12, 0), (-12.6, 12)], [(11.8, -20), (12, 0), (11.5, 12)],
    [(-30, -26), (-29.4, 0), (-29.8, 26)], [(30, -26), (29.4, 0), (29.8, 26)])]
TREES = [(-19.5, -7.5), (-20.5, 6), (-19.5, 13.5), (18.5, -11), (19.5, 0), (18.6, 10.5), (13, 19), (20, 20), (-23, 23)]

n1, n2, n3, n4 = fbm(9, 1.7, 1), fbm(2.2, 1.6, 2), fbm(.7, 1.5, 3), fbm(5, 1.3, 9)
ruts = stroke([side(l, o) for l in CARS for o in (-.76, .76)], .23, .035)
berm = stroke([side(l, o) for l in CARS for o in (-.96, -.56, .56, .96)], .1, .06)
road = stroke(CARS, 2.6, .55)
walk = stroke(WALKS, 1.3, .5)
traffic = np.clip(np.maximum(road * .95, walk) + .1 * n2, 0, 1.2)

# 大起伏：路边铲出来的乱雪堆、墙根积雪、树根一圈
edge = np.exp(-((np.abs(xx) - 23.2 - .5 * n4) / .75) ** 2) * (yy > -19.5) + np.exp(-((yy + 18.7 + .5 * n4) / .7) ** 2) * (np.abs(xx) < 23)
gaps = 1 - np.clip(stroke(CARS + WALKS, 2.4, .35) * 1.5, 0, 1)
lump = np.clip(.62 + .5 * n1 + .35 * n2 + .3 * n3, 0, 1.6)
heap = edge * gaps * lump * .55
wall = step(np.abs(xx), 29.8, 31) * .22 * lump
mound = sum(np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / 1.1) for x, y in TREES) * .2 * lump
big = .012 + .035 * n1 + .012 * n2 + heap + wall + mound - .035 * np.clip(traffic, 0, 1)
fresh = np.clip((1 - traffic) * .72 - .2 + .5 * n1 + .3 * n2 + heap * 3 + mound * 4 + wall * 3, 0, 1)

# 小起伏：车辙、轮胎花、脚印
fine = -.045 * ruts + .02 * berm * (1 - ruts) + .012 * n3 * (1 - .5 * walk)
feet, rim = Image.new('L', (NX, NY)), Image.new('L', (NX, NY))
df, dr = ImageDraw.Draw(feet), ImageDraw.Draw(rim)
r = random.Random(8)


def shoe(d, x, y, a, grow):
    ca, sa = np.cos(a), np.sin(a)
    for off, rl, rw in ((.055, .085, .05), (-.085, .052, .037)):
        t = np.linspace(0, 6.283, 14)
        ex, ey = off + np.cos(t) * (rl + grow), np.sin(t) * (rw + grow)
        d.polygon(pix(np.c_[x + ex * ca - ey * sa, y + ex * sa + ey * ca]), fill=255)


def tread(l, gait, wander):
    s, k, o = r.uniform(0, 1), 0, r.uniform(-wander, wander)
    t = np.gradient(l, axis=0)
    while s / .05 < len(l) - 1:
        i = int(s / .05)
        a = np.arctan2(t[i, 1], t[i, 0])
        o += r.gauss(0, .03)
        e = o + (.095 if k % 2 else -.095)
        x, y = l[i] + np.array([-np.sin(a), np.cos(a)]) * e
        a += (.14 if k % 2 else -.14) + r.gauss(0, .08)
        shoe(dr, x, y, a, .025)
        shoe(df, x, y, a, 0)
        s, k = s + gait * r.uniform(.9, 1.1), k + 1


for l in WALKS:
    for _ in range(9):
        tread(l if r.random() < .5 else l[::-1], r.uniform(.6, .76), .75)
for _ in range(26):                                 # 抄近路的零散脚印
    a, b = (r.uniform(-24, 24), r.uniform(-19, 10)), (r.uniform(-24, 24), r.uniform(-19, 10))
    mid = ((a[0] + b[0]) / 2 + r.uniform(-4, 4), (a[1] + b[1]) / 2 + r.uniform(-4, 4))
    tread(line([a, mid, b]), r.uniform(.6, .76), .1)
soft = lambda im, s: np.asarray(im.filter(ImageFilter.GaussianBlur(s * PX)), 'f4') / 255
feet, rim = soft(feet, .012), soft(rim, .03)
fine += (.014 * rim - .05 * feet) * (.35 + .65 * fresh)

bare = step(traffic * .55 + .42 * n2 + .3 * n1 + .25 * n3 - heap * 4 - fresh * .5, .5, .72)   # 磨到露出石头
packed = 1 - bare * .92
clean = step(fresh + .25 * n3, .42, .72) * (1 - .55 * feet) * (1 - .8 * ruts)
mud = np.clip(ruts * (.45 + .5 * n1 + .2 * n3) + .28 * road * (.6 + n2) + .16 * walk + .1 * np.clip(n1, 0, 1) + .3 * edge * step(n2 + n3, .2, .9), 0, .8) * (1 - .75 * clean)
Image.fromarray((np.dstack([packed, clean, mud]) * 255).clip(0, 255).astype('u1')).save(f'{OUT}/ground_mask.png')
Image.fromarray(((fine / .16 + .5).clip(0, 1) * 65535).astype('u2')).save(f'{OUT}/ground_bump.png')
small = Image.fromarray((big + fine * .55).astype('f4')).resize((NX // 5, NY // 5), Image.BOX)
np.save(f'{OUT}/height.npy', np.asarray(small)[::-1])          # 行 0 = 南


# 招牌：自拟，不用真实商标
def sign(name, text, bg, fg, size, border=True):
    w, h = size
    im = Image.new('RGB', size, bg)
    d = ImageDraw.Draw(im)
    f = 10
    while True:
        font = ImageFont.truetype('C:/Windows/Fonts/georgiab.ttf', f + 4)
        b = d.textbbox((0, 0), text, font=font)
        if b[2] - b[0] > w * .8 or b[3] - b[1] > h * .52:
            break
        f += 4
    d.text(((w - b[2] - b[0]) / 2, (h - b[3] - b[1]) / 2), text, font=font, fill=fg)
    if border:
        d.rectangle((h * .07, h * .07, w - h * .07, h - h * .07), outline=fg, width=max(2, h // 60))
    a = np.asarray(im, 'f4') / 255
    g = np.random.default_rng(len(text) * 7 + w)
    n = sum(np.asarray(Image.fromarray(g.random((max(2, h // s), max(2, w // s))).astype('f4')).resize(size, Image.BICUBIC)) * q for s, q in ((120, .4), (30, .3), (8, .2), (3, .1)))
    run = np.asarray(Image.fromarray(g.random((3, w // 9)).astype('f4')).resize(size, Image.BICUBIC))
    grey = a.mean(2, keepdims=True)
    a = a * .8 + grey * .2 + .05                                     # 晒褪色
    a *= (1 - .4 * step(run, .6, .95) * np.linspace(1, .2, h)[:, None])[..., None] * (.8 + .4 * n)[..., None]
    chip = step(n, .71, .74)[..., None]
    a = a * (1 - chip) + np.array([.3, .2, .14]) * chip              # 掉漆露锈
    Image.fromarray((a.clip(0, 1) * 255).astype('u1')).save(f'{OUT}/sign_{name}.png')


for a in (('bread', 'ХЛЕБ', '#7c2f26', '#e6d9b8', (1000, 300)), ('pharm', 'АПТЕКА', '#2f5a48', '#e4e0cf', (1200, 300)), ('books', 'КНИГИ', '#27405c', '#dfcf9e', (1000, 300)),
          ('post', 'ПОЧТА', '#28456a', '#e8e6dc', (1000, 300)), ('tea', 'ЧАЙ', '#5c3a22', '#e2c78f', (700, 420)), ('news', 'ГАЗЕТЫ', '#39544a', '#e5dfca', (1300, 260))):
    sign(*a)

# 亮着的窗：看得见窗帘、窗台上的东西，四扇不一样
for k in range(4):
    g = random.Random(k)
    im = Image.new('RGB', (300, 500), (232, 160, 84))
    d = ImageDraw.Draw(im)
    for y in range(500):
        t = 1 - abs(y - 170) / 420
        d.line((0, y, 300, y), fill=tuple(int(v * (.35 + .65 * t)) for v in (242, 176, 98)))
    d.rectangle((40 + 30 * k, 250, 130 + 30 * k, 440), fill=(92, 52, 26))                   # 柜子
    if k % 2:
        d.ellipse((165, 60, 215, 105), fill=(255, 232, 178))                              # 吊灯
        d.line((190, 0, 190, 62), fill=(80, 50, 30), width=3)
    im = im.filter(ImageFilter.GaussianBlur(7))
    d = ImageDraw.Draw(im)
    wide = g.randint(45, 120)
    for x0, x1 in ((0, wide), (300 - g.randint(40, 110), 300)):
        for x in range(x0, x1):
            v = .55 + .3 * np.sin(x * .33 + k) + .1 * np.sin(x * .9)
            d.line((x, 0, x, 500), fill=(int(214 * v), int(160 * v), int(104 * v)))
    if k != 2:
        for _ in range(26):
            x, y, s = g.randint(110, 200), g.randint(375, 455), g.randint(8, 22)
            d.ellipse((x - s, y - s, x + s, y + s), fill=(34, 40, 20))                      # 窗台花
        d.rectangle((130, 450, 180, 500), fill=(110, 54, 34))
    im.filter(ImageFilter.GaussianBlur(2.2)).save(f'{OUT}/lit_{k}.png')
print('painted')
