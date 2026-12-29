"""镜头后期：泛光、柔化、色差、暗角、噪点、轻锐化。只用 numpy 和 Blender 自带的图像读写，随 render.py 一起交付。
参数写在 scene.json 的 "lens" 里（"lens": false 关掉）；思路来自 gary-hometown-3d 的 post/phone.py（MIT）。"""
import numpy as np

DEFAULT = dict(bloom=.05, soft=.45, chroma=.4, vignette=.25, grain=.007, sharpen=.25)


def blur(a, sigma):
    h, w = a.shape[:2]
    n = int(sigma // 4)
    if n > 1:                                           # 大半径先缩小再糊，快几十倍
        H, W = -(-h // n), -(-w // n)
        b = np.pad(a, ((0, H * n - h), (0, W * n - w)) + ((0, 0),) * (a.ndim - 2), 'edge').reshape(H, n, W, n, *a.shape[2:]).mean((1, 3))
        b = blur(b, sigma / n)
        y, x = np.clip((np.arange(h) + .5) / n - .5, 0, H - 1.001), np.clip((np.arange(w) + .5) / n - .5, 0, W - 1.001)
        i, j = y.astype(int), x.astype(int)
        v, u = ((y - i).reshape(-1, 1, *(1,) * (a.ndim - 2)).astype('f4'), (x - j).reshape(1, -1, *(1,) * (a.ndim - 2)).astype('f4'))
        top, low = b[i][:, j] * (1 - u) + b[i][:, j + 1] * u, b[i + 1][:, j] * (1 - u) + b[i + 1][:, j + 1] * u
        return (top * (1 - v) + low * v).astype('f4')
    pad = min(int(sigma * 3) + 1, h - 1, w - 1)
    even = [(pad, pad + -(n + 2 * pad) % 60) for n in (h, w)]    # 凑成好分解的长度，FFT 才快
    b = np.pad(a, even + [(0, 0)] * (a.ndim - 2), 'symmetric')
    fy, fx = np.fft.fftfreq(b.shape[0])[:, None], np.fft.rfftfreq(b.shape[1])[None]
    k = np.exp(-2 * (np.pi * sigma) ** 2 * (fx ** 2 + fy ** 2))
    b = np.fft.irfft2(np.fft.rfft2(b, axes=(0, 1)) * (k[..., None] if a.ndim == 3 else k), s=b.shape[:2], axes=(0, 1))
    return b[pad:pad + h, pad:pad + w].astype('f4')


def stretch(ch, f):
    """绕中心缩放一个通道（横向色差）。"""
    h, w = ch.shape
    y, x = np.mgrid[0:h, 0:w].astype('f4')
    y, x = np.clip((y - h / 2) * f + h / 2, 0, h - 1.001), np.clip((x - w / 2) * f + w / 2, 0, w - 1.001)
    i, j = y.astype(int), x.astype(int)
    v, u = y - i, x - j
    return ch[i, j] * (1 - v) * (1 - u) + ch[i, j + 1] * (1 - v) * u + ch[i + 1, j] * v * (1 - u) + ch[i + 1, j + 1] * v * u


def apply(a, seed=0, **k):
    """a：高×宽×3，显示值 0–1。尺寸相关的量按 1600 宽标定。"""
    p = {**DEFAULT, **k}
    h, w = a.shape[:2]
    s = w / 1600
    lin = np.power(np.clip(a, 0, 1), 2.2)
    if p['bloom']:
        hot = lin * np.clip((lin.max(2, keepdims=True) - .55) / .45, 0, 1)
        lin = lin + p['bloom'] * (.6 * blur(hot, 6 * s) + .3 * blur(hot, 24 * s) + .25 * blur(hot, 80 * s))
    y, x = np.mgrid[0:h, 0:w].astype('f4')
    r2 = (((x - w / 2) ** 2 + (y - h / 2) ** 2) / ((w / 2) ** 2 + (h / 2) ** 2))[..., None]
    lin *= 2 ** (-p['vignette'] * r2 * 1.4)
    a = np.power(np.clip(lin, 0, 1), 1 / 2.2)
    if p['chroma']:
        f = p['chroma'] * s / (w / 2)
        a = np.stack([stretch(a[..., 0], 1 - f), a[..., 1], stretch(a[..., 2], 1 + f)], 2)
    if p['soft']:
        a = a * (1 - r2) + blur(a, p['soft'] * s * 1.7) * r2
        a = blur(a, max(.3, p['soft'] * s))
    if p['sharpen']:
        a = a + p['sharpen'] * (a - blur(a, 1.4 * s))
    if p['grain']:
        rng = np.random.default_rng(seed)
        n = blur(rng.normal(0, 1, (h, w, 1)).astype('f4') + .45 * rng.normal(0, 1, (h, w, 3)).astype('f4'), max(.45, .6 * s))
        n /= n.std()
        y1 = a.mean(2, keepdims=True)
        a = a + n * p['grain'] * (.45 + 1.1 * np.clip(1 - y1, 0, 1) * np.clip(y1 * 6, 0, 1))
    return np.clip(a, 0, 1)


def finish(path, cfg, seed=0):
    """就地处理一张 PNG。"""
    import bpy
    im = bpy.data.images.load(str(path), check_existing=False)
    w, h = im.size
    px = np.empty(w * h * 4, 'f4')
    im.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    px[..., :3] = apply(px[..., :3], seed, **(cfg if isinstance(cfg, dict) else {}))
    im.pixels.foreach_set(px.ravel())
    im.file_format = 'PNG'
    im.filepath_raw = str(path)
    im.save()
    bpy.data.images.remove(im)
