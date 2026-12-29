"""画专属贴图的通用工具，给场景目录里的 paint.py 用：from paintlib import marble"""
import numpy as np
from PIL import Image


def noise(n, cells, seed, octaves=6, gain=.5):
    """可平铺的分形噪声，约 -1…1。"""
    rng, out, amp, total = np.random.default_rng(seed), np.zeros((n, n), 'f4'), 1., 0.
    for o in range(octaves):
        k = cells * 2 ** o
        if k > n // 2:
            break
        g = rng.uniform(-1, 1, (k, k)).astype('f4')
        t = np.arange(n) * k / n
        i, f = t.astype(int), (t % 1).astype('f4')
        f = f * f * f * (f * (f * 6 - 15) + 10)
        j = (i + 1) % k
        a = g[i][:, i] * (1 - f) + g[i][:, j] * f
        b = g[j][:, i] * (1 - f) + g[j][:, j] * f
        out += amp * (a * (1 - f[:, None]) + b * f[:, None])
        total += amp
        amp *= gain
    return out / total * 1.8


def marble(path, base='#e6e2da', cloud='#cfcac0', vein='#8b8680', seed=1, n=2048, amount=1.):
    """整块石材：云絮打底，两级细脉。可平铺，不带砖缝。"""
    rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], 'f4')
    u, v = np.meshgrid(np.arange(n) / n, np.arange(n) / n)
    wx, wy = noise(n, 3, seed), noise(n, 3, seed + 1)
    ix = ((u + .1 * wx) * n).astype(int) % n
    iy = ((v + .1 * wy) * n).astype(int) % n
    clouds = np.clip(noise(n, 3, seed + 2)[iy, ix] * .7 + .45, 0, 1)
    main = np.exp(-np.abs(noise(n, 2, seed + 3, 5)[iy, ix]) / .016) * np.clip(noise(n, 3, seed + 4, 3) * 1.6 + .35, 0, 1)
    fine = np.exp(-np.abs(noise(n, 5, seed + 5, 5)[iy, ix]) / .012) * np.clip(noise(n, 4, seed + 6, 3) * 1.4 + .1, 0, 1) * .45
    veins = np.clip(main + fine, 0, 1)[..., None] * amount
    im = rgb(base) * (1 - clouds[..., None] * .8) + rgb(cloud) * clouds[..., None] * .8
    im = im * (1 - veins * .8) + rgb(vein) * veins * .8
    Image.fromarray(np.clip(im + noise(n, 256, seed + 7, 2)[..., None] * 2, 0, 255).astype('u1')).save(path, quality=93)
