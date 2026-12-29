"""画花街铺地（颜色+高度）、匾额楹联、地面青苔遮罩。输出到 tex/。"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex')
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)


def srgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], 'f4')


def noise(n, size, seed, power=1.7):
    """可平铺的频谱噪声，约 -1..1。size：主要起伏占几个像素。"""
    f = np.fft.rfft2(np.random.default_rng(seed).standard_normal((n, n)).astype('f4'))
    k = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None])
    a = np.fft.irfft2(f / (k ** 2 + (1 / size) ** 2) ** (power / 2), (n, n)).astype('f4')
    return (a - a.mean()) / a.std() / 2


# ---------- 花街铺地：1.6 米一张，2×2 朵海棠 ----------
N = 2048
CELL = 32                                        # 卵石间距（像素），约 2.5 厘米
yy, xx = np.mgrid[0:N, 0:N].astype('f4')
u, v = (xx % (N / 2)) / (N / 2) * 2 - 1, (yy % (N / 2)) / (N / 2) * 2 - 1
lobes = np.min([np.hypot(u - a, v - b) for a, b in ((.36, 0), (-.36, 0), (0, .36), (0, -.36))], 0)
flower = lobes < .4                              # 四瓣海棠
heart = np.abs(u) + np.abs(v) < .3               # 花心菱形
edge = np.minimum(np.abs(lobes - .4), np.where(flower, np.abs(np.abs(u) + np.abs(v) - .3) * .7, 9))
corner = np.hypot(np.abs(u) - 1, np.abs(v) - 1)
edge = np.minimum(edge, np.abs(corner - .3))
edge = np.where((edge == np.abs(lobes - .4)) & (lobes < .4) & (np.abs(u) + np.abs(v) < .3), 9, edge)
zone = np.where(heart, 3, np.where(flower, 1, np.where(corner < .3, 2, 0)))

g = N // CELL
jx, jy = rng.uniform(.18, .82, (g, g)), rng.uniform(.18, .82, (g, g))
ang, asp, sz, tone = rng.uniform(0, 3.14, (g, g)), rng.uniform(.68, 1., (g, g)), rng.uniform(.4, .56, (g, g)), rng.normal(0, 1, (g, g, 3))
ci, cj = (yy // CELL).astype(int), (xx // CELL).astype(int)
best, own = np.full((N, N), 9., 'f4'), np.zeros((N, N, 2), int)
for di in (-1, 0, 1):
    for dj in (-1, 0, 1):
        i, j = (ci + di) % g, (cj + dj) % g
        dx, dy = xx / CELL - (cj + dj) - jx[i, j], yy / CELL - (ci + di) - jy[i, j]
        c, s = np.cos(ang[i, j]), np.sin(ang[i, j])
        d = np.hypot(dx * c + dy * s, (-dx * s + dy * c) / asp[i, j]) / sz[i, j]
        m = d < best
        best[m] = d[m]
        own[m] = np.stack([i, j], -1)[m]
top = np.sqrt(np.clip(1 - best ** 2, 0, 1))
centre = zone[(own[..., 0] * CELL + CELL // 2) % N, (own[..., 1] * CELL + CELL // 2) % N]
pal = np.stack([srgb('#4d4c49'), srgb('#8b867c'), srgb('#77634b'), srgb('#5f463a')])
col = pal[centre] * (1 + .15 * tone[own[..., 0], own[..., 1], :1] + .035 * tone[own[..., 0], own[..., 1]])
col *= (.62 + .4 * top)[..., None]
grout = srgb('#4a463c') * (1 + .25 * noise(N, 60, 1))[..., None]
moss = np.clip(noise(N, 500, 2) * 1.6 + .45, 0, 1)[..., None]
grout = grout * (1 - moss) + srgb('#4a5230') * moss
a = np.clip(top * 5, 0, 1)[..., None]
col = grout * (1 - a) + col * a
hi = .12 + .8 * top
line = np.clip((.034 - edge) / .008, 0, 1)       # 立铺的瓦片：一条灰线，带断口
seg = (np.sin(np.arctan2(v, u) * 9 + zone) > .985)
line = line * (1 - .8 * seg)
col = col * (1 - line[..., None]) + srgb('#5d5f5e') * (1 + .12 * noise(N, 30, 3))[..., None] * line[..., None]
hi = np.maximum(hi * (1 - line), line * .95)
col *= (1 + .12 * noise(N, 700, 4))[..., None]
Image.fromarray(np.clip(col, 0, 255).astype('u1')).save(f'{OUT}/paving.jpg', quality=94)
Image.fromarray((np.clip(hi, 0, 1) * 255).astype('u1')).filter(ImageFilter.GaussianBlur(.8)).save(f'{OUT}/paving_h.png')

# ---------- 地面遮罩：R 青苔，G 碎叶泥，B 湿 ----------
W = 2048
R = np.clip(noise(W, 260, 5) * 1.5 + noise(W, 40, 6) * .6 + .85, 0, 1)
G = np.clip(noise(W, 180, 8) * 1.8 + noise(W, 30, 9) * .7 - .1, 0, 1)
B = np.clip(noise(W, 300, 10) * 1.2 - .25, 0, .6)
Image.fromarray((np.stack([R, G, B], -1) * 255).astype('u1')).save(f'{OUT}/ground_mask.png')

# ---------- 白墙的水痕：瓦檐滴水、窗角挂灰、墙脚返潮 ----------
def wall_stain(name, L, top, wins=(), seed=0, H=4.6, z0=.6):
    """R 是脏。L 墙长，top(s) 墙顶高，wins=[(s, 窗下沿 z, 半宽)]。整张图盖 L×H 米。"""
    w, h = 2048, 512
    r = np.random.default_rng(seed)
    s, z = np.linspace(0, L, w), np.linspace(H, 0, h)[:, None]

    def row(cm, sd):                              # 沿墙的一维噪声，0..1
        k = max(1, int(cm / 100 / L * w))
        a = np.random.default_rng(sd).uniform(0, 1, w // k + 3)
        return np.interp(np.arange(w) / k, np.arange(len(a)), a)
    t = np.array([top(v) for v in s])
    down = np.clip(t - z, 0, 9)
    thin = row(3, seed + 1) * .6 + row(9, seed + 2) * .4
    big = row(70, seed + 3) * .6 + row(190, seed + 4) * .4
    run = .1 + 1.5 * thin ** 3 * big + .22 * big
    a = np.exp(-(down / run) ** 1.3) * (.35 + .6 * thin) * (.35 + .9 * big)
    a = a + .5 * np.exp(-down / .1)
    for c, zb, half in wins:
        for q in (c - half, c + half, c + half * r.uniform(-.5, .5)):
            wd = r.uniform(.02, .05)
            a = a + np.exp(-((s - q) / wd) ** 2) * np.exp(-np.clip(zb - z, 0, 9) / r.uniform(.2, .55)) * (z < zb) * r.uniform(.3, .6)
    foot = .12 + .55 * (row(45, seed + 5) * .55 + row(130, seed + 6) * .45) ** 1.6
    a = a + .75 * np.exp(-(np.clip(z - z0, 0, 9) / foot) ** 2)
    cloud = np.asarray(Image.fromarray(noise(512, 60, seed + 9)).resize((w, h), Image.BICUBIC))
    a = a * 1.5 * (1 + .5 * cloud) + np.clip(cloud - .3, 0, 1) * .22
    Image.fromarray((np.stack([np.clip(a, 0, .86), a * 0, a * 0], -1) * 255).astype('u1')).save(f'{OUT}/{name}.png')


def cloudtop(s):
    x = s - 12.7
    return 3.55 + .34 * np.sin((x - 4.2) * 2 * np.pi / 5.4) * min(1, max(0, (x - 3.6) / 1.5)) + .42 * np.exp(-((x - 1.7) / 1.35) ** 2)


wall_stain('stain_n', 27.7, cloudtop, [(11.75, 1.75, .3), (17.45, 1.78, .3), (20.4, 1.78, .55), (23.3, 1.75, .2), (26., 1.75, .5)], 1)
wall_stain('stain_e', 31.2, lambda s: 3.7, [(6.5, 1.75, .55), (11, 1.75, .5), (15.6, 1.75, .3)], 20)
wall_stain('stain_s', 31.2, lambda s: 3.5, [(5, 1.7, .5), (12, 1.7, .3), (20, 1.7, .2)], 40)

# ---------- 匾额、楹联（文字自拟） ----------
FONT = next(p for p in (r'C:\Windows\Fonts\STXINGKA.TTF', r'C:\Windows\Fonts\simkai.ttf', r'C:\Windows\Fonts\simsun.ttc') if os.path.exists(p))


def board(name, text, size, bg, fg, vertical=False, worn=.35):
    w, h = size
    im = Image.new('RGB', size, bg)
    d = ImageDraw.Draw(im)
    n = len(text)
    f = ImageFont.truetype(FONT, int(min(w * .74, h / (n + .6)) if vertical else min(h * .74, w / (n + .7))))
    for i, ch in enumerate(text if vertical else text[::-1]):    # 横匾从右往左读
        p = (w / 2, h * (i + .8) / (n + .6)) if vertical else (w * (i + .85) / (n + .7), h / 2)
        d.text(p, ch, fg, f, 'mm')
    x = np.asarray(im, 'f4')
    q = np.asarray(Image.fromarray(noise(512, 90, len(name) + 11, 1.2)).resize(size, Image.BICUBIC))
    grain = np.asarray(Image.fromarray(np.random.default_rng(3).uniform(0, 1, (8, 300) if not vertical else (300, 8)).astype('f4')).resize(size, Image.BICUBIC))
    x = x * (1 + .25 * q + .16 * (grain - .5))[..., None]
    rub = np.clip(q * 2 - 1 + worn, 0, 1)[..., None] * .55
    Image.fromarray(np.clip(x * (1 - rub) + np.array(srgb('#6b5a48')) * rub, 0, 255).astype('u1')).save(f'{OUT}/{name}.png')


board('bian_hall', '枕漪', (1024, 420), '#2c1d16', '#b59a5a')
board('bian_pav', '摇碧', (768, 320), '#26332b', '#c2b48c')
board('bian_gate', '涵秋', (640, 300), '#8c8a83', '#33403a', worn=.5)
board('lian_a', '一池秋水浮云影', (220, 1500), '#d3c9ad', '#2a2c28', True)
board('lian_b', '半壁修篁送月声', (220, 1500), '#d3c9ad', '#2a2c28', True)
board('sign', '小心池深', (400, 170), '#6e5236', '#e3dcc4', worn=.5)
print('OK paint')
