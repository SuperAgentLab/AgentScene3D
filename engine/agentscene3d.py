#!/usr/bin/env python3
"""AgentScene3D 统一入口（普通 Python 跑，内部调 Blender）。

  agentscene3d.py new <场景目录>                       建空场景（scene.json、assets.json；模块 mod_*.py 自己写）
  agentscene3d.py find model|tex|hdri 英文词...        搜 Poly Haven 并拼缩略图
  agentscene3d.py get <场景目录>                       下载 assets.json 里的素材
  agentscene3d.py refs <场景目录> 组名 英文词...|"Category:分类"  从 Commons 下同类实拍，只用来量和看
  agentscene3d.py measure <场景目录>                   预览图和实拍逐项比，拼 preview/compare.jpg
  agentscene3d.py inspect <场景目录> [--models a,b]     渲一张图看模型朝向、尺寸、部件名
  agentscene3d.py preview <场景目录> [--clay] [--top 2.4] [--cams a,b|none] [--mods a,b] [--res 960x540] [--spp 48]
  agentscene3d.py pack <场景目录>                      检查无误后打包到 <场景目录>/out/，附 render.py、render.bat、lens.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ENGINE = Path(__file__).resolve().parent
ASSETS = Path(os.environ.get("AGENTSCENE3D_ASSETS") or Path.home() / "AgentScene3D" / "_assets")
KEEP = re.compile(r"^(BUILD|ERROR|PROBLEM|CHECK|SHOT|PACKED|MODEL|   part|NOTE|Traceback|  File|\w*(Error|Exception)\b)")

def blender():
    known = [os.environ.get("BLENDER"), shutil.which("blender")]
    known += sorted(map(str, Path(r"C:\Program Files\Blender Foundation").glob("Blender */blender.exe")), reverse=True)
    found = next((k for k in known if k and Path(k).exists()), None)
    if not found:
        sys.exit("没找到 Blender。装一个（winget install BlenderFoundation.Blender）或设环境变量 BLENDER")
    return found


def stage(args):
    env = dict(os.environ, AGENTSCENE3D_ASSETS=str(ASSETS), PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    began, log = time.time(), Path(args[1]).resolve() / "preview" / "last.log"
    log.parent.mkdir(exist_ok=True)
    cmd = [blender(), "-b", "--factory-startup", "--python-exit-code", "3", "-P", str(ENGINE / "stage.py"), "--", *args]
    with open(log, "w", encoding="utf-8") as f, subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace") as p:
        for line in p.stdout:
            f.write(line)
            if KEEP.match(line):
                print(line.rstrip(), flush=True)
    print(f"{'OK' if p.returncode == 0 else f'FAILED ({p.returncode})'} {time.time() - began:.0f}s  log: {log}")
    return p.returncode


def paint(folder):
    """场景自带的 paint.py（画、地毯、招牌等专属贴图，普通 Python + Pillow/numpy）改过就重跑，输出到 tex/"""
    script, stamp = folder / "paint.py", folder / "tex" / ".stamp"
    if script.exists() and (not stamp.exists() or stamp.stat().st_mtime < script.stat().st_mtime):
        stamp.parent.mkdir(exist_ok=True)
        if subprocess.call([sys.executable, str(script)], cwd=folder, env=dict(os.environ, PYTHONUTF8="1", PYTHONPATH=str(ENGINE))):
            sys.exit("paint.py 出错")
        stamp.touch()


def new(folder):
    folder = Path(folder).resolve()
    if (folder / "scene.json").exists():
        sys.exit(f"{folder} 已经有场景了")
    folder.mkdir(parents=True, exist_ok=True)
    cfg = {"name": folder.name, "mods": ["shell"], "exposure": 0, "look": "AgX - Medium High Contrast",
           "light": {"sun": [220, 35, 4, [1, 0.9, 0.78], 0.6], "sky": {"top": [0.3, 0.5, 0.9], "low": [0.9, 0.95, 1], "see": 1, "fill": 1}},
           "cams": [{"name": "main", "p": [6, -8, 1.6], "look": [0, 0, 1.2], "lens": 28}]}
    (folder / "scene.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    (folder / "assets.json").write_text(json.dumps({"model": {}, "tex": {}, "hdri": {}}, indent=1), encoding="utf-8")
    print("NEW", folder)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("new", "find", "get", "refs", "measure", "inspect", "preview", "pack"):
        sys.exit(__doc__)
    if a[0] == "new":
        return new(a[1])
    if a[0] in ("refs", "measure"):
        sys.exit(subprocess.call([sys.executable, str(ENGINE / "ruler.py"), *a], env=dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")))
    if a[0] in ("find", "get"):
        rest = a[1:] if a[0] == "find" else [str(Path(a[1]) / "assets.json")]
        sys.exit(subprocess.call([sys.executable, str(ENGINE / "ph.py"), a[0], *rest], env=dict(os.environ, AGENTSCENE3D_ASSETS=str(ASSETS), PYTHONUTF8="1")))
    if not Path(a[1]).is_dir():
        sys.exit(f"没有这个目录：{a[1]}")
    paint(Path(a[1]).resolve())
    code = stage(a)
    if a[0] == "pack" and code == 0:
        for f in ("render.py", "render.bat", "lens.py"):
            shutil.copy(ENGINE / f, Path(a[1]) / "out" / f)
    sys.exit(code)


if __name__ == "__main__":
    main()
