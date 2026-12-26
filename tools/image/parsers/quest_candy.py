"""Build quest_candy (Python 3.10+, ImageMagick 7, Pillow); see quest_candy.html."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from build_browse import build
from publish import publish

PACK = "quest_candy"
SOURCE = f"source/image/{PACK}"
STAGE = ROOT / "tools/work" / PACK / "stage"
ASSETS = {
    "ranger_offer": ("森林守卫招手", "Graphic/Illustration", "森林 守卫 绿色 探险家 接任务 招手", 768),
    "ranger_complete": ("森林守卫点赞", "Graphic/Illustration", "森林 守卫 绿色 探险家 交任务 眨眼 点赞", 768),
    "quest_flag": ("金星任务旗", "Icon/Flag", "任务 蓝色 金色 星星 旗帜 追踪", 256),
    "auto_run": ("解锁自动跑", "Icon/General", "任务 奖励 红色 跑鞋 飞翼 解锁 循环 自动跑", 256),
    "first_run": ("幸运方块冲浪", "Graphic/Illustration", "任务 跑门 方块 海浪 首跑 插画", 512),
    "gate_valley": ("跑道山谷", "Graphic/Illustration", "任务 跑门 跑道 山谷 幸运方块 背景 插画", 512),
}


def export(name, folder):
    title, category, tags, limit = ASSETS[name]
    file = name + ".png"
    source = ROOT / SOURCE / file
    preview = folder / "resource" / file
    output = folder / "roblox" / file
    with Image.open(source) as original:
        size = original.size
        if "A" not in original.getbands():
            raise ValueError(f"Expected transparent PNG: {source}")
    # The valley's soft fade peaks at 253 after downsampling. Normalize opacity only.
    alpha = ["-channel", "A", "-level", "0%,99%", "+channel"] if name == "gate_valley" else []
    subprocess.run(["magick", str(source), "-colorspace", "sRGB", "-resize", f"{limit}x{limit}>", *alpha,
                    "-strip", "-set", "colorspace", "sRGB", "PNG32:" + str(preview)], check=True)
    shutil.copyfile(preview, output)
    with Image.open(output) as final:
        if final.mode != "RGBA" or final.getchannel("A").getextrema() != (0, 255):
            raise ValueError(f"Invalid alpha: {name}")
        if max(final.size) > limit or abs(final.width * size[1] - final.height * size[0]) > max(size):
            raise ValueError(f"Bad dimensions: {name}")
        dimensions = final.size
    return dict(asset_id=f"{PACK}/{name}", name=name, display_name=title, category=category,
                keywords=tags.split(), source=f"{SOURCE}/{file}", source_dimensions=size,
                source_sha256=sha256(source.read_bytes()).hexdigest(), dimensions=dimensions,
                color_space="sRGB", preview=f"resource/image/{PACK}/{file}",
                output=f"roblox/image/{PACK}/{file}", output_sha256=sha256(output.read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pick", choices=ASSETS)
    parser.add_argument("--stage-only", action="store_true")
    args = parser.parse_args()
    if args.pick and not args.stage_only:
        parser.error("--pick requires --stage-only")
    STAGE.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=STAGE) as scratch:
        folder = Path(scratch)
        for kind in ("resource", "roblox"):
            (folder / kind).mkdir()
        assets = [export(name, folder) for name in ASSETS if not args.pick or args.pick == name]
        catalog = dict(pack=PACK, kind="image", title="糖果任务立绘与星旗", source=SOURCE,
                       tool="tools/image/parsers/quest_candy.py", usage="彩色透明 PNG，Fit 等比显示，保持白色着色。",
                       assets=assets)
        (folder / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        base = STAGE if args.stage_only else ROOT
        suffix = "" if args.stage_only else f"/image/{PACK}"
        target = STAGE / "catalog.json" if args.stage_only else ROOT / f"catalog/{PACK}.json"
        publish(dirs=[(folder / kind, base / (kind + suffix)) for kind in ("resource", "roblox")],
                files=[(folder / "catalog.json", target)])
    if not args.stage_only:
        build()
    print(target, len(assets))


if __name__ == "__main__":
    main()
