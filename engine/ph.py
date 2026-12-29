#!/usr/bin/env python3
"""Poly Haven（全部 CC0）素材：搜索、看缩略图、下载到共用缓存。

  python ph.py find model sofa chair          按名字/标签/分类搜索，列尺寸，并把缩略图拼成 <缓存>/_find_model.jpg
  python ph.py find tex marble parquet
  python ph.py find hdri sunset
  python ph.py get <场景目录>/assets.json      下载清单里的素材，已有的跳过
  python ph.py info sofa_02                    包围盒（米）和朝向提示

assets.json: {"model": {"sofa_02": "2k"}, "tex": {"marble_01": "2k"}, "hdri": {"lebombo": "4k"}}
缓存目录取环境变量 AGENTSCENE3D_ASSETS，默认 ~/AgentScene3D/_assets。改自 garycaogan/gary-hometown-3d 的 tools/ph.py（MIT）。
"""
import io
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ASSETS = Path(os.environ.get("AGENTSCENE3D_ASSETS") or Path.home() / "AgentScene3D" / "_assets")
TYPES = {"model": "models", "tex": "textures", "hdri": "hdris"}
MAPS = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough", "AO": "ao", "Metal": "metal", "Alpha": "alpha", "Displacement": "disp"}


def get(url):
    for attempt in range(4):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "AgentScene3D-fetch/1.0"})
            return urllib.request.urlopen(request, timeout=180).read()
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2 + 3 * attempt)


def closest(options, wanted):
    return wanted if wanted in options else sorted(options, key=lambda s: int(s.rstrip("k")))[0]


def links(kind, name, size):
    files, folder = json.loads(get(f"https://api.polyhaven.com/files/{name}")), ASSETS / kind
    if kind == "hdri":
        size = closest(files["hdri"], size)
        choice = files["hdri"][size]
        ext = "exr" if "exr" in choice else "hdr"
        return [(choice[ext]["url"], folder / f"{name}_{size}.{ext}")]
    if kind == "model":
        gltf = files["gltf"][closest(files["gltf"], size)]["gltf"]
        rest = [(part["url"], folder / name / where) for where, part in gltf.get("include", {}).items()]
        return rest + [(gltf["url"], folder / name / f"{name}.gltf")]
    found = []
    for theirs, ours in MAPS.items():
        if theirs in files:
            choice = files[theirs][closest(files[theirs], size)]
            ext = next((e for e in ("jpg", "png") if e in choice), next(iter(choice)))
            found.append((choice[ext]["url"], folder / name / f"{ours}.{ext}"))
    return found


def fetch(job):
    kind, name, size = job
    try:
        total = 0
        for url, target in links(kind, name, size):
            if not target.exists() or target.stat().st_size == 0:
                target.parent.mkdir(parents=True, exist_ok=True)
                part = target.with_name(target.name + ".part")
                part.write_bytes(get(url))
                part.replace(target)
            total += target.stat().st_size
        return job, f"{total / 1e6:.1f} MB"
    except Exception as error:
        return job, f"FAILED {error!r}"


def catalog(kind):
    cache = ASSETS / f"_catalog_{kind}.json"
    if not cache.exists() or time.time() - cache.stat().st_mtime > 7 * 86400:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(get(f"https://api.polyhaven.com/assets?type={TYPES[kind]}"))
    return json.loads(cache.read_text(encoding="utf-8"))


def size_of(entry):
    d = entry.get("dimensions")
    return " x ".join(f"{v / 1000:.2f}" for v in d) + " m" if d else ""


def find(kind, words):
    rows = []
    for name, e in catalog(kind).items():
        text = " ".join([name, e.get("name", ""), *e.get("tags", []), *e.get("categories", [])]).lower()
        score = sum(w.lower() in text for w in words) + sum(w.lower() in name.lower() for w in words)
        if score:
            rows.append((-score, -e.get("download_count", 0), name, e))
    rows = [(n, e) for _, _, n, e in sorted(rows, key=lambda r: r[:3])[:48]]
    for n, e in rows:
        print(f"{n:36s}{size_of(e):24s}{','.join(e.get('categories', []))}")
    if not rows:
        print("没找到，换个英文词")
        return
    from PIL import Image, ImageDraw
    cols, cell = 8, 200
    sheet = Image.new("RGB", (cols * cell, -(-len(rows) // cols) * (cell + 16)), "white")
    draw = ImageDraw.Draw(sheet)

    def thumb(n):
        try:
            return Image.open(io.BytesIO(get(f"https://cdn.polyhaven.com/asset_img/thumbs/{n}.png?width={cell}&height={cell}"))).convert("RGBA")
        except Exception:
            return None
    with ThreadPoolExecutor(8) as pool:
        for i, (im, (n, _)) in enumerate(zip(pool.map(thumb, [r[0] for r in rows]), rows)):
            x, y = i % cols * cell, i // cols * (cell + 16)
            if im:
                im.thumbnail((cell, cell))
                sheet.paste(im, (x + (cell - im.width) // 2, y), im)
            draw.text((x + 3, y + cell + 2), n[:32], fill="black")
    out = ASSETS / f"_find_{kind}.jpg"
    sheet.save(out, quality=88)
    print("SHEET", out)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 3 or sys.argv[1] not in ("find", "get", "info"):
        sys.exit(__doc__)
    if sys.argv[1] == "find":
        return find(sys.argv[2], sys.argv[3:])
    if sys.argv[1] == "info":
        everything = catalog("model")
        for n in sys.argv[2:]:
            print(n, size_of(everything[n]) if n in everything else "没有这个模型")
        return
    wanted = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    jobs = [(kind, name, size) for kind in TYPES for name, size in wanted.get(kind, {}).items()]
    failed = 0
    with ThreadPoolExecutor(6) as pool:
        for (kind, name, _), result in pool.map(fetch, jobs):
            print(f"{kind:6s}{name:42s}{result}", flush=True)
            failed += result.startswith("FAILED")
    print(f"{len(jobs) - failed}/{len(jobs)} OK")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
