"""材质：全部是标准 Principled BSDF，可导出 glTF。同名只建一次。
名字前缀：GL_ 玻璃（影子放行） SH_ 薄纱/灯罩/纸（透光） LF_ 叶子（透光）；渲染前 render_fix() 自动处理。
思路和 render_fix() 改自 garycaogan/gary-hometown-3d 的 pbr.py（MIT，见 LICENSE-gary-hometown-3d）。"""
import os
import bpy
from .core import ASSETS

_mats = {}


def reset():
    _mats.clear()


def _new(name, tile):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m['tile'] = tile
    return m, m.node_tree, m.node_tree.nodes['Principled BSDF']


def _rgb(c):
    c = hexc(c) if isinstance(c, str) else c
    return (*c[:3], 1.) if hasattr(c, '__len__') else (c, c, c, 1.)


def hexc(h):
    """'#e8e2d6' 这种 sRGB 色号转线性值；写颜色优先用它，直接写线性小数容易偏亮。"""
    v = [int(h.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v)


def _image(path, data):
    im = bpy.data.images.load(path, check_existing=True)
    im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
    return im


def _file(folder, kind):
    return next((f'{folder}/{kind}.{e}' for e in ('jpg', 'png') if os.path.exists(f'{folder}/{kind}.{e}')), None)


def _tex(t, path, data=False):
    n = t.nodes.new('ShaderNodeTexImage')
    n.image = _image(path, data)
    return n


def _mult(t, a, color):
    x = t.nodes.new('ShaderNodeMix')
    x.data_type, x.blend_type = 'RGBA', 'MULTIPLY'
    x.inputs[0].default_value = 1.
    x.inputs[7].default_value = _rgb(color)
    t.links.new(a, x.inputs[6])
    return x.outputs[2]


def _extras(b, coat, sheen, spec):
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = .15
    b.inputs['Sheen Weight'].default_value = sheen
    b.inputs['Sheen Roughness'].default_value = .5
    b.inputs['Specular IOR Level'].default_value = spec


def ph(name, tex, tile=1., tint=None, color=None, rough=1., metal=None, nor=1., coat=0., sheen=0., spec=.5, sat=None):
    """Poly Haven 贴图材质。tile：一张图铺几米。tint：乘在贴图颜色上。
    color：丢掉贴图颜色改用纯色，只借它的凹凸和粗糙度（刷漆墙、染色布都用这个）。sat：贴图饱和度倍率，
    贴图偏黄偏红时用它压下来，纹理还在。rough：粗糙度倍率。"""
    if name in _mats:
        return _mats[name]
    m, t, b = _new(name, tile)
    d, link = f'{ASSETS}/tex/{tex}', t.links.new
    if not os.path.isdir(d):
        raise FileNotFoundError(f'贴图没下载：{tex}，加进 assets.json')
    if color is not None:
        b.inputs['Base Color'].default_value = _rgb(color)
    else:
        out = _tex(t, _file(d, 'diff')).outputs[0]
        if sat is not None:
            hs = t.nodes.new('ShaderNodeHueSaturation')
            hs.inputs['Saturation'].default_value = sat
            link(out, hs.inputs['Color'])
            out = hs.outputs[0]
        link(_mult(t, out, tint) if tint is not None else out, b.inputs['Base Color'])
    r = _file(d, 'rough')
    if r:
        q = t.nodes.new('ShaderNodeMath')
        q.operation, q.use_clamp = 'MULTIPLY', True
        q.inputs[1].default_value = rough
        link(_tex(t, r, True).outputs[0], q.inputs[0])
        link(q.outputs[0], b.inputs['Roughness'])
    else:
        b.inputs['Roughness'].default_value = min(1., .6 * rough)
    n = _file(d, 'nor')
    if n and nor:
        nm = t.nodes.new('ShaderNodeNormalMap')
        nm.inputs['Strength'].default_value = nor
        link(_tex(t, n, True).outputs[0], nm.inputs['Color'])
        link(nm.outputs[0], b.inputs['Normal'])
    mt = _file(d, 'metal')
    if metal is not None:
        b.inputs['Metallic'].default_value = metal
    elif mt:
        link(_tex(t, mt, True).outputs[0], b.inputs['Metallic'])
    _extras(b, coat, sheen, spec)
    _mats[name] = m
    return m


def plain(name, color, rough=.5, metal=0., coat=0., sheen=0., spec=.5):
    """纯色。只用于小件（黄铜、把手、烛台）；大面一律用 ph(color=...)，纯平的大面一眼假。"""
    if name in _mats:
        return _mats[name]
    m, _, b = _new(name, 1.)
    b.inputs['Base Color'].default_value = _rgb(color)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    _extras(b, coat, sheen, spec)
    _mats[name] = m
    return m


def picture(name, path, rough=.6, tile=1., nor_tex=None, coat=0., glow=0.):
    """整张图（画、招牌、海报、自己画的地毯）；物体的 UV 用 0–1。
    自己画的可平铺石材也走这里，tile 写一张图铺几米。glow>0 时图自己发光（亮灯的窗）。"""
    if name in _mats:
        return _mats[name]
    m, t, b = _new(name, tile)
    pic = _tex(t, path).outputs[0]
    t.links.new(pic, b.inputs['Base Color'])
    if glow:
        t.links.new(pic, b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = glow
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = .1
    if nor_tex:
        co, mp = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (nor_tex[1],) * 3
        t.links.new(co.outputs['UV'], mp.inputs[0])
        im = _tex(t, _file(f'{ASSETS}/tex/{nor_tex[0]}', 'nor'), True)
        t.links.new(mp.outputs[0], im.inputs[0])
        nm = t.nodes.new('ShaderNodeNormalMap')
        t.links.new(im.outputs[0], nm.inputs['Color'])
        t.links.new(nm.outputs[0], b.inputs['Normal'])
    _mats[name] = m
    return m


def glass(name='GL_clear', tint=(.97, .985, .975), rough=0., ior=1.45):
    """玻璃要有厚度：用 box 或双壁 lathe，别用单面片。"""
    assert name.startswith('GL_')
    if name in _mats:
        return _mats[name]
    m, _, b = _new(name, 1.)
    b.inputs['Base Color'].default_value = _rgb(tint)
    b.inputs['Roughness'].default_value = rough
    b.inputs['IOR'].default_value = ior
    b.inputs['Transmission Weight'].default_value = 1.
    _mats[name] = m
    return m


def sheer(name, color, through=.5, alpha=1., rough=.9):
    """透光薄料：纱帘 alpha≈.55，灯罩 alpha=1。"""
    assert name.startswith('SH_')
    if name in _mats:
        return _mats[name]
    m, _, b = _new(name, 1.)
    b.inputs['Base Color'].default_value = _rgb(color)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Alpha'].default_value = alpha
    m['through'] = through
    _mats[name] = m
    return m


def emit(name, color=(1, 1, 1), strength=5.):
    """发光面，只管“看起来亮”；真正照亮环境另外放 LT.lamp。"""
    if name in _mats:
        return _mats[name]
    m, _, b = _new(name, 1.)
    b.inputs['Base Color'].default_value = (.02, .02, .02, 1)
    b.inputs['Emission Color'].default_value = _rgb(color)
    b.inputs['Emission Strength'].default_value = strength
    _mats[name] = m
    return m


def ground(name, layers, mask, size, bump=None, depth=.08):
    """一块地面叠几层料：layers[0] 打底，后面依次盖上 mask 图的 R、G 通道；B 通道是泥水脏色。
    layers=[(贴图名, 一张图铺几米, tint, 粗糙度倍率), ...] 最多三层；size=(宽, 深) 米，图铺满以原点为中心的这块地。
    bump：16 位灰度的细节高度图（脚印、车辙），0–1 对应 ±depth 米；大起伏请直接做进网格。"""
    if name in _mats:
        return _mats[name]
    m, t, b = _new(name, 1.)
    N, L = t.nodes.new, t.links.new
    geo = N('ShaderNodeNewGeometry')

    def at(sx, sy, turn=0., shift=0.):
        mp = N('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1 / sx, 1 / sy, 1)
        mp.inputs['Location'].default_value = (shift, shift, 0)
        mp.inputs['Rotation'].default_value = (0, 0, turn)
        L(geo.outputs['Position'], mp.inputs[0])
        return mp.outputs[0]

    def img(path, where, data):
        n = _tex(t, path, data)
        L(where, n.inputs[0])
        return n.outputs[0]

    def mix(a, c, f, mode='MIX'):
        x = N('ShaderNodeMix')
        x.data_type, x.blend_type = 'RGBA', mode
        L(a, x.inputs[6])
        if hasattr(c, 'links'):
            L(c, x.inputs[7])
        else:
            x.inputs[7].default_value = _rgb(c)
        L(f, x.inputs[0]) if hasattr(f, 'links') else setattr(x.inputs[0], 'default_value', f)
        return x.outputs[2]
    whole = at(*size, shift=.5)
    sep = N('ShaderNodeSeparateColor')
    L(img(mask, whole, True), sep.inputs[0])
    got = None
    for i, (tex, tile, tint, rough) in enumerate(layers):
        d, uv = f'{ASSETS}/tex/{tex}', at(tile, tile, i * .6)
        col = mix(img(_file(d, 'diff'), uv, False), tint, 1., 'MULTIPLY')
        rg = mix(img(_file(d, 'rough'), uv, True), rough, 1., 'MULTIPLY')
        no = img(_file(d, 'nor'), uv, True)
        got = [col, rg, no] if got is None else [mix(a, c, sep.outputs[i - 1]) for a, c in zip(got, (col, rg, no))]
    L(mix(got[0], (.2, .165, .13), sep.outputs[2]), b.inputs['Base Color'])
    L(got[1], b.inputs['Roughness'])
    nm = N('ShaderNodeNormalMap')
    L(got[2], nm.inputs['Color'])
    out = nm.outputs[0]
    if bump:
        bp = N('ShaderNodeBump')
        bp.inputs['Distance'].default_value = depth * 2
        L(img(bump, whole, True), bp.inputs['Height'])
        L(out, bp.inputs['Normal'])
        out = bp.outputs[0]
    L(out, b.inputs['Normal'])
    _mats[name] = m
    return m


def stain(m, path, size, dirt='#3a2f26', plane='XY', origin=(0, 0), wear=1.35):
    """按一张图决定哪里脏、哪里磨：R 通道是污渍（染 dirt 色），G 通道是磨损（颜色乘 wear、失去光泽）。
    图按世界坐标铺：左下角在 origin，盖 size=(宽, 高) 米；plane='XZ' 用于朝南北的竖面。门口到沙发的走道、椅脚划痕、炉口熏黑都靠它。"""
    if m.get('stain'):
        return m
    m['stain'] = 1
    t, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
    N, L = t.nodes.new, t.links.new
    geo, xyz, uv, sep = N('ShaderNodeNewGeometry'), N('ShaderNodeSeparateXYZ'), N('ShaderNodeCombineXYZ'), N('ShaderNodeSeparateColor')
    L(geo.outputs['Position'], xyz.inputs[0])
    for i, axis in enumerate(plane):
        k = N('ShaderNodeMapRange')
        k.inputs[1].default_value, k.inputs[2].default_value = origin[i], origin[i] + size[i]
        L(xyz.outputs[axis], k.inputs[0])
        L(k.outputs[0], uv.inputs[i])
    im = _tex(t, path, True)
    im.extension = 'EXTEND'
    L(uv.outputs[0], im.inputs[0])
    L(im.outputs[0], sep.inputs[0])
    for ch, color, mode in ((1, (wear,) * 3, 'MULTIPLY'), (0, hexc(dirt), 'MIX')):
        x, s = N('ShaderNodeMix'), b.inputs['Base Color']
        x.data_type, x.blend_type = 'RGBA', mode
        if s.links:
            L(s.links[0].from_socket, x.inputs[6])
        else:
            x.inputs[6].default_value = s.default_value
        x.inputs[7].default_value = _rgb(color)
        L(sep.outputs[ch], x.inputs[0])
        L(x.outputs[2], s)
    x, top, s = N('ShaderNodeMix'), N('ShaderNodeMath'), b.inputs['Roughness']
    x.data_type, top.operation = 'FLOAT', 'MAXIMUM'
    L(sep.outputs[0], top.inputs[0])
    L(sep.outputs[1], top.inputs[1])
    if s.links:
        L(s.links[0].from_socket, x.inputs[2])
    else:
        x.inputs[2].default_value = s.default_value
    x.inputs[3].default_value = .72
    L(top.outputs[0], x.inputs[0])
    L(x.outputs[0], s)
    return m


def aged(m, damp=0., streak=0., grime=0., wear=0., patch=0., peel=0., dust=0., snow=0., z0=0., high=1.3, dirt='#4a4238', under='#8d5f4b', worn='#c9bfae', top='#cfc9bd'):
    """给 ph/plain/picture 材质加岁月层，返回同一个材质。每种脏都有来路，强度 0–1：
    damp 从 z0 往上爬 high 米的返潮和溅泥；streak 檐口、窗台下的竖向水痕（自动找头顶有遮挡的地方）；grime 缝和阴角积灰；
    wear 凸角磨出 worn 色；patch 大面深浅不匀；peel 掉皮露出 under（色号或 Poly Haven 贴图名，多在下部）；dust 朝上的面落灰（top 色）；snow 朝上的面积雪。
    streak、grime 用 AO、wear 用 Bevel 节点，会拖慢渲染；整屋都用时只给大面和主角开。"""
    if m.get('aged'):
        return m
    m['aged'] = 1
    t, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
    N, L = t.nodes.new, t.links.new
    geo = N('ShaderNodeNewGeometry')
    pos = N('ShaderNodeSeparateXYZ')
    L(geo.outputs['Position'], pos.inputs[0])

    def math(op, x, y=0., z=0., clamp=False):
        n = N('ShaderNodeMath')
        n.operation, n.use_clamp = op, clamp
        for i, v in enumerate((x, y, z)):
            if hasattr(v, 'links'):
                L(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]

    def ramp(x, lo, hi):
        n = N('ShaderNodeMapRange')
        n.interpolation_type = 'SMOOTHSTEP'
        L(x, n.inputs[0])
        n.inputs[1].default_value, n.inputs[2].default_value = min(lo, hi), max(lo, hi)
        n.inputs[3].default_value, n.inputs[4].default_value = (0, 1) if hi > lo else (1, 0)
        return n.outputs[0]

    def noise(scale, squash=1., detail=5., rough=.6):
        mp, n = N('ShaderNodeMapping'), N('ShaderNodeTexNoise')
        mp.inputs['Scale'].default_value = (scale, scale, scale * squash)
        L(geo.outputs['Position'], mp.inputs[0])
        L(mp.outputs[0], n.inputs['Vector'])
        n.inputs['Scale'].default_value, n.inputs['Detail'].default_value, n.inputs['Roughness'].default_value = 1, detail, rough
        return n.outputs[0]

    def ao(dist, up=False):
        n = N('ShaderNodeAmbientOcclusion')
        n.samples = 6
        n.inputs['Distance'].default_value = dist
        if up:
            n.inputs['Normal'].default_value = (0, 0, 1)
        return n.outputs['AO']

    def lay(color, fac, mode='MIX'):
        x, s = N('ShaderNodeMix'), b.inputs['Base Color']
        x.data_type, x.blend_type = 'RGBA', mode
        if s.links:
            L(s.links[0].from_socket, x.inputs[6])
        else:
            x.inputs[6].default_value = s.default_value
        x.inputs[7].default_value = _rgb(hexc(color) if isinstance(color, str) else color)
        L(fac, x.inputs[0])
        L(x.outputs[2], s)

    def dull(fac, to=.95):
        x, s = N('ShaderNodeMix'), b.inputs['Roughness']
        x.data_type = 'FLOAT'
        if s.links:
            L(s.links[0].from_socket, x.inputs[2])
        else:
            x.inputs[2].default_value = s.default_value
        x.inputs[3].default_value = to
        L(fac, x.inputs[0])
        L(x.outputs[0], s)

    side = ramp(math('ABSOLUTE', _up(t, geo)), .7, .3)          # 只在竖面
    height = math('SUBTRACT', pos.outputs[2], z0)
    if patch:
        lay((.62, .6, .57), math('MULTIPLY', ramp(noise(.55, 1.3, 7), .42, .72), patch * .8), 'MULTIPLY')
        lay((1.12, 1.1, 1.06), math('MULTIPLY', ramp(noise(1.7, .8, 6), .5, .7), patch * .6), 'MULTIPLY')
    if peel:
        low = math('ADD', .055, math('MULTIPLY', ramp(height, 3.2, .3), .1 * peel))
        edge = noise(2.1, 1., 9, .62)
        f = ramp(math('ADD', edge, low), .735 - .05 * peel, .75 - .05 * peel)
        f = math('MULTIPLY', f, side)
        if under.startswith('#'):
            lay(under, f)
        else:                                                    # under 写贴图名：露出真的砖和底灰
            co, mp, im, mx = N('ShaderNodeTexCoord'), N('ShaderNodeMapping'), _tex(t, _file(f'{ASSETS}/tex/{under}', 'diff')), N('ShaderNodeMix')
            mp.inputs['Scale'].default_value = (m['tile'] / 1.6,) * 3
            L(co.outputs['UV'], mp.inputs[0])
            L(mp.outputs[0], im.inputs[0])
            mx.data_type, s = 'RGBA', b.inputs['Base Color']
            if s.links:
                L(s.links[0].from_socket, mx.inputs[6])
            else:
                mx.inputs[6].default_value = s.default_value
            L(im.outputs[0], mx.inputs[7])
            L(f, mx.inputs[0])
            L(mx.outputs[2], s)
        dent, s = N('ShaderNodeBump'), b.inputs['Normal']        # 掉皮处凹进去一点，边上才有厚度
        dent.invert = True
        dent.inputs['Distance'].default_value = .012
        L(f, dent.inputs['Height'])
        if s.links:
            L(s.links[0].from_socket, dent.inputs['Normal'])
        L(dent.outputs[0], s)
        dull(f)
    if damp:
        reach = math('ADD', height, math('MULTIPLY', noise(1.1, .5, 6), -high * 1.1))
        f = math('MULTIPLY', math('MULTIPLY', ramp(reach, high * .45, -high * .5), side), damp)
        lay(dirt, math('MULTIPLY', f, ramp(noise(5, 1, 6, .7), .2, .75)))
        lay((.55, .5, .45), math('MULTIPLY', f, .8), 'MULTIPLY')
    if streak:
        roof = ramp(ao(1.3, True), .5, .12)                      # 竖墙自己挡掉一半天，再少说明头顶有檐
        run = math('MULTIPLY', ramp(noise(7, .035, 4, .6), .5, .66), ramp(noise(.9, .7, 3), .38, .6))
        lay(dirt, math('MULTIPLY', math('MULTIPLY', math('MULTIPLY', roof, run), side), streak * .85))
    if grime:
        f = math('MULTIPLY', ramp(ao(.16), .8, .25), grime)
        lay(dirt, math('MULTIPLY', f, ramp(noise(6, 1, 5), .25, .6)))
        dull(f)
    if wear:
        n, d = N('ShaderNodeBevel'), N('ShaderNodeVectorMath')
        n.samples = 4
        n.inputs['Radius'].default_value = .012
        d.operation = 'DOT_PRODUCT'
        L(n.outputs[0], d.inputs[0])
        L(geo.outputs['Normal'], d.inputs[1])
        f = math('MULTIPLY', ramp(math('ADD', d.outputs['Value'], math('MULTIPLY', noise(14, 1, 5), .22)), 1.07, .98), wear)
        lay(worn, f)
        dull(f, .7)
    if dust or snow:
        up = _up(t, geo)
        if dust:
            f = math('MULTIPLY', math('MULTIPLY', ramp(up, .6, .95), ramp(noise(4, 1, 5), .25, .7)), dust * .6)
            lay(top, f)
            dull(f)
        if snow:
            f = math('MULTIPLY', ramp(math('ADD', up, math('MULTIPLY', noise(2.2, 1, 6), .6)), 1.12 - .5 * snow, 1.24 - .5 * snow), ramp(up, .12, .3))
            lay((.78, .82, .88), f)
            dull(f)
    return m


def _up(t, geo):
    n = t.nodes.new('ShaderNodeSeparateXYZ')
    t.links.new(geo.outputs['Normal'], n.inputs[0])
    return n.outputs[2]


def render_fix():
    for m in bpy.data.materials:
        if not m.use_nodes or m.get('fixed') or not m.name.startswith(('GL_', 'SH_', 'LF_')):
            continue
        t = m.node_tree
        N, L = t.nodes.new, t.links.new
        b = t.nodes.get('Principled BSDF')
        o = next((n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if not b or not o:
            continue
        base = b.inputs['Base Color']
        if m.name.startswith('GL_'):
            lp, clear, mx, either = N('ShaderNodeLightPath'), N('ShaderNodeBsdfTransparent'), N('ShaderNodeMixShader'), N('ShaderNodeMath')
            clear.inputs[0].default_value = tuple(x * .95 for x in base.default_value[:3]) + (1,)
            either.operation = 'MAXIMUM'
            L(lp.outputs['Is Shadow Ray'], either.inputs[0])
            L(lp.outputs['Is Diffuse Ray'], either.inputs[1])
            L(either.outputs[0], mx.inputs[0])
            L(b.outputs[0], mx.inputs[1])
            L(clear.outputs[0], mx.inputs[2])
            L(mx.outputs[0], o.inputs[0])
        else:
            tl, mx, clear, m2 = N('ShaderNodeBsdfTranslucent'), N('ShaderNodeMixShader'), N('ShaderNodeBsdfTransparent'), N('ShaderNodeMixShader')
            if base.is_linked:
                L(base.links[0].from_socket, tl.inputs[0])
            else:
                tl.inputs[0].default_value = base.default_value
            mx.inputs[0].default_value = m.get('through', .45)
            L(b.outputs[0], mx.inputs[1])
            L(tl.outputs[0], mx.inputs[2])
            a = b.inputs['Alpha']
            if a.is_linked:
                L(a.links[0].from_socket, m2.inputs[0])
                t.links.remove(a.links[0])
            else:
                m2.inputs[0].default_value = a.default_value
            a.default_value = 1.
            L(clear.outputs[0], m2.inputs[1])
            L(mx.outputs[0], m2.inputs[2])
            L(m2.outputs[0], o.inputs[0])
        m['fixed'] = 1
