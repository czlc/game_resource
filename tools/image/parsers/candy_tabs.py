"""导出糖果页签，详见 candy_tabs.html。"""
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

PACK = "candy_tabs"
SOURCE = f"source/image/{PACK}"
STAGE = ROOT / "tools/work" / PACK / "stage"
ASSETS = {"ribbon_tab": ("白色右凹书签", "书签 标签页 页签 缎带 右侧 燕尾 图鉴 白色 染色 导航")}


def export(name, folder):
    title, tags = ASSETS[name]
    file = name + ".png"
    source = ROOT / SOURCE / file
    preview = folder / "resource" / file
    output = folder / "roblox" / file
    with Image.open(source) as original:
        size = original.size
        if "A" not in original.getbands():
            raise ValueError("原图缺少透明通道")
    # 忽略透明边缘的极低 Alpha 噪点，主体等比缩小，保留一像素采样安全边。
    bounds = subprocess.check_output(["magick", str(source), "-alpha", "extract", "-threshold", "20%",
                                      "-format", "%@", "info:"], text=True).strip()
    subprocess.run(["magick", str(source), "-colorspace", "sRGB", "-crop", bounds, "+repage",
                    "-resize", "254x254>", "-bordercolor", "none", "-border", "1",
                    "-strip", "-set", "colorspace", "sRGB", "PNG32:" + str(preview)], check=True)
    shutil.copyfile(preview, output)
    with Image.open(output) as final:
        dimensions = final.size
        if final.mode != "RGBA" or final.width != 256 or not 85 <= final.height <= 105:
            raise ValueError(f"请核对导出比例：{dimensions}")
        alpha = final.getchannel("A")
        if alpha.getextrema() != (0, 255) or alpha.getbbox() != (1, 1, final.width - 1, final.height - 1):
            raise ValueError("请核对透明边缘")
    return dict(asset_id=f"{PACK}/{name}", name=name, display_name=title, category="UI/Button",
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
        catalog = dict(pack=PACK, kind="image", title="糖果页签", source=SOURCE,
                       tool="tools/image/parsers/candy_tabs.py", usage="横向九切片，ImageColor3 染色，文字由界面叠加。",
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
