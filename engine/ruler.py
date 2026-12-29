#!/usr/bin/env python3
"""真照片尺子：找同类实拍，量明暗、颜色、杂乱程度，和渲图逐项比。由 agentscene3d.py 调用。

  ruler.py refs <场景目录> 组名 英文搜索词...    从 Wikimedia Commons 下照片（词可以写成 "Category:分类名"）到 refs/<组名>/，出处写进 refs/credits.csv，拼图 refs/<组名>.jpg
  ruler.py measure <场景目录>                   refs/ 对 preview/ 逐项比；机位用 scene.json 里的 "ref": "组名" 指定跟哪组比（缺省跟全部比）

照片只用来量和看，各有各的许可：不打包、不当贴图。下完先看拼图，把跑题的（室内外不对、季节不对、航拍、黑白、绘画）删掉再量。
指标定义沿用 garycaogan/gary-hometown-3d 的 review/真照片尺子.md。
"""
import csv
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps

AGENT = {"User-Agent": "AgentScene3D-ruler/1.0 (reference photo measuring; Python-urllib)"}
NAMES = dict(blown="死白%", black="近黑%", mid="中位亮度", spread="明暗跨度", sat="饱和中位%", sat90="饱和90分位%", edge="边缘密度%", blank="空白面积%")
HINT = dict(blown=("高光不够亮，画面发闷", "过曝：降曝光或压太阳"), black=("暗处不够黑，光太平：降天光 fill", "太黑：加天光 fill"),
            mid=("整体偏暗", "整体偏亮"), spread=("对比弱：压天光、加强主光", "对比过强"), sat=("颜色偏灰", "颜色太艳：贴图用 sat= 压"),
            sat90=("没有一处鲜艳的小东西", "鲜艳的面积太大"), edge=("东西少、质地弱：加杂物、加做旧", "细碎过头"), blank=("没有歇眼的地方", "大面太干净：加做旧、加东西"))


def fetch(url):
    for attempt in range(5):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=60).read()
        except OSError:
            if attempt == 4:
                raise
            time.sleep(3 * (attempt + 1))


def sheet(files, out, cols=4, cell=420, labels=None):
    rows = -(-len(files) // cols)
    h = int(cell * .68)
    im = Image.new("RGB", (cols * cell, rows * (h + 18)), "white")
    d = ImageDraw.Draw(im)
    for i, f in enumerate(files):
        t = ImageOps.contain(Image.open(f).convert("RGB"), (cell - 6, h - 4))
        x, y = i % cols * cell, i // cols * (h + 18)
        im.paste(t, (x + 3, y + 2))
        d.text((x + 4, y + h), (labels[i] if labels else Path(f).name)[:62], fill="black")
    im.save(out, quality=88)
    print("SHEET", out)


def refs(folder, group, words, limit=12):
    where = folder / "refs" / group
    where.mkdir(parents=True, exist_ok=True)
    text = " ".join(words)
    pick = (dict(generator="categorymembers", gcmtitle=text, gcmtype="file", gcmlimit=limit) if text.startswith("Category:")
            else dict(generator="search", gsrnamespace=6, gsrlimit=limit, gsrsearch=text + " filetype:bitmap"))
    q = urllib.parse.urlencode(dict(action="query", format="json", prop="imageinfo", iiprop="url|extmetadata|size|mime", iiurlwidth=1280, **pick))
    for wait in (4, 10, 20, 30, 0):
        data = json.loads(fetch("https://commons.wikimedia.org/w/api.php?" + q))
        if "error" not in data:
            break
        print("BUSY", data["error"].get("code"))
        time.sleep(wait)
    else:
        sys.exit("Commons 搜索一直忙：过会儿再试，或改用 Category:分类名（不走搜索）")
    pages = data.get("query", {}).get("pages", {})
    credits, new = folder / "refs" / "credits.csv", []
    for p in sorted(pages.values(), key=lambda p: p.get("index", 0)):
        info = p["imageinfo"][0]
        if info.get("mime") != "image/jpeg" or min(info["width"], info["height"]) < 700:
            continue
        name = re.sub(r"[^\w-]+", "_", p["title"][5:].rsplit(".", 1)[0])[:60] + ".jpg"
        if (where / name).exists():
            continue
        try:
            (where / name).write_bytes(fetch(info.get("thumburl") or info["url"]))
        except OSError as e:
            print("SKIP", name, e)
            continue
        meta = info.get("extmetadata", {})
        plain = lambda k: re.sub("<[^>]+>", "", meta.get(k, {}).get("value", "")).strip()
        new.append([group + "/" + name, plain("Artist"), plain("LicenseShortName"), info["descriptionurl"]])
        time.sleep(.4)
    first = not credits.exists()
    with open(credits, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        if first:
            w.writerow(["file", "author", "license", "url"])
        w.writerows(new)
    files = sorted(where.glob("*.jpg"))
    print(f"{group}: 新下 {len(new)} 张，共 {len(files)} 张")
    if files:
        sheet(files, folder / "refs" / (group + ".jpg"))


def stats(path):
    im = Image.open(path).convert("RGB")
    im.thumbnail((960, 960), Image.LANCZOS)
    a = np.asarray(im, "f4")
    y = a @ np.array([.2126, .7152, .0722], "f4")
    hi, lo = a.max(2), a.min(2)
    s = np.where(hi > 8, (hi - lo) / np.maximum(hi, 1), 0) * 100
    g = np.hypot(np.diff(y, axis=1)[:-1], np.diff(y, axis=0)[:, :-1])
    h, w = (n // 16 * 16 for n in y.shape)
    tiles = y[:h, :w].reshape(h // 16, 16, w // 16, 16).std((1, 3))
    return dict(blown=(hi >= 250).mean() * 100, black=(y < 40).mean() * 100, mid=float(np.median(y)), spread=float(np.percentile(y, 95) - np.percentile(y, 5)),
                sat=float(np.median(s)), sat90=float(np.percentile(s, 90)), edge=(g > 18).mean() * 100, blank=(tiles < 2).mean() * 100)


def measure(folder):
    cfg = json.loads((folder / "scene.json").read_text("utf-8"))
    groups = {d.name: [stats(f) for f in sorted(d.glob("*.jpg"))] for d in sorted((folder / "refs").iterdir()) if d.is_dir()}
    groups = {k: v for k, v in groups.items() if v}
    if not groups:
        sys.exit("refs/ 里没有照片，先跑 refs")
    bad, files = 0, []
    for cam in cfg["cams"]:
        shot = folder / "preview" / (cam["name"] + ".png")
        if not shot.exists():
            continue
        pool = groups.get(cam.get("ref")) or [s for v in groups.values() for s in v]
        mine = stats(shot)
        print(f"\n{cam['name']}  对比 {cam.get('ref', '全部')}（{len(pool)} 张）")
        for k, label in NAMES.items():
            v = np.array([p[k] for p in pool])
            lo, mid, hi = np.percentile(v, 10), np.median(v), np.percentile(v, 90)
            side = 0 if mine[k] < lo - .5 else 1 if mine[k] > hi + .5 else None
            bad += side is not None
            print(f"  {'  ' if side is None else '✗ '}{label:　<7}{mine[k]:7.1f}   真 {lo:6.1f} / {mid:6.1f} / {hi:6.1f}   {HINT[k][side] if side is not None else ''}")
        near = sorted((folder / "refs" / cam["ref"]).glob("*.jpg"))[:3] if cam.get("ref") in groups else []
        files += [shot, *near] + [shot] * (3 - len(near))
    sheet(files, folder / "preview" / "compare.jpg")
    print(f"\n{bad} 项超出真照片范围（10–90 分位）。这是体检表不是考卷：✗ 要么改掉，要么说得出为什么这个场景就该这样。")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) >= 5 and sys.argv[1] == "refs":
        refs(Path(sys.argv[2]).resolve(), sys.argv[3], sys.argv[4:])
    elif len(sys.argv) == 3 and sys.argv[1] == "measure":
        measure(Path(sys.argv[2]).resolve())
    else:
        sys.exit(__doc__)
