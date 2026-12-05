"""Export script for Dragon Wings (20 animated skinned-mesh wing pairs). See dragon_wings.html.

python tools/model/parsers/dragon_wings.py [--stage-only | --reuse-previews | --previews-dir <dir>]

Reads source/model/Dragon_Wings/Dragon_Wings.rbxl via Lune:
  - Exports each of the 20 wing Model templates from ReplicatedStorage/DragonWings/Templates
    as its own script-free .rbxm under roblox/model/dragon_wings/<name>.rbxm (keeping all
    skinned MeshParts, 29-57 Bones, painted textures, and HolderRel attachment offset).
  - Builds 360x360 preview PNGs under resource/model/dragon_wings/previews/ from --previews-dir
    (raw Studio captures named <name>.png) or --reuse-previews, plus index.html and
    roblox/model/dragon_wings/readme.html.
  - Stages under tools/work/dragon_wings/stage/ and publishes atomically via tools/publish.py.
"""
import hashlib
import html
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / 'source/model/Dragon_Wings/Dragon_Wings.rbxl'
PACK = 'dragon_wings'
TITLE = 'Dragon Wings - 20 Skinned Wings'
RES_DIR = ROOT / 'resource/model' / PACK
RBX_DIR = ROOT / 'roblox/model' / PACK
CATALOG = ROOT / 'catalog' / f'{PACK}.json'
WORK = ROOT / 'tools/work' / PACK
STAGE = WORK / 'stage'
S_RES, S_RBX, S_CAT = STAGE / 'resource', STAGE / 'roblox', STAGE / 'catalog.json'

PREVIEW_SIZE = (360, 360)
STAGE_ONLY = '--stage-only' in sys.argv
REUSE_PREVIEWS = '--reuse-previews' in sys.argv
PREVIEWS_DIR = Path(sys.argv[sys.argv.index('--previews-dir') + 1]) if '--previews-dir' in sys.argv else (WORK / 'raw_previews')

# ReplicatedStorage/DragonWings/Templates/<Prefix> -> (name, Chinese name, category, keywords).
# Names never change once published.
WINGS = {
    'Dragon':    ('wing_cosmic_dragon', '宇宙巨龙翼', 'Character/Accessory', ['龙翼', '翅膀', '背饰', '巨龙', '宇宙', '星空', '紫色', '黑紫', '紫红', '蒙皮骨骼', '飞行']),
    'Inferno':   ('wing_inferno', '炼狱烈焰翼', 'Character/Accessory', ['龙翼', '翅膀', '背饰', '火焰', '烈焰', '炼狱', '岩浆', '熔岩', '黑橙', '橙色']),
    'Frost':     ('wing_frost_wyvern', '寒霜飞龙翼', 'Character/Accessory', ['龙翼', '翅膀', '背饰', '冰霜', '寒冰', '冰龙', '冰晶', '雪花', '蓝色', '青色']),
    'Bone':      ('wing_bone_reaper', '骸骨死神翼', 'Character/Accessory', ['龙翼', '翅膀', '背饰', '骸骨', '骨翼', '死神', '亡灵', '骷髅', '青绿', '黑绿', '幽灵']),
    'Storm':     ('wing_storm_dragon', '风暴雷龙翼', 'Character/Accessory', ['龙翼', '翅膀', '背饰', '风暴', '雷电', '闪电', '雷龙', '蓝金', '蓝黄', '电光']),
    'Kraken':    ('wing_abyss_kraken', '深渊海怪翼', 'Character/Accessory', ['龙翼', '翅膀', '背饰', '海怪', '触手', '章鱼', '深渊', '海洋', '深蓝', '荧光蓝', '克苏鲁']),
    'Venom':     ('wing_venom_slime', '剧毒史莱姆翼', 'Character/Accessory', ['龙翼', '翅膀', '背饰', '剧毒', '毒液', '史莱姆', '绿色', '荧光绿', '酸液', '生化']),
    'Nightmare': ('wing_nightmare_eyes', '噩梦魔眼翼', 'Character/Accessory', ['龙翼', '翅膀', '背饰', '噩梦', '魔眼', '眼球', '暗黑', '暗红', '黑红', '恐怖']),
    'Chrono':    ('wing_chrono_gears', '时空齿轮翼', 'Character/Accessory', ['龙翼', '翅膀', '背饰', '时空', '齿轮', '机械', '蒸汽朋克', '蓝金', '蓝色', '星盘', '钟表']),
    'Pharaoh':   ('wing_pharaoh_sun', '法老烈日翼', 'Character/Accessory', ['龙翼', '翅膀', '背饰', '法老', '太阳', '埃及', '黄金', '荷鲁斯之眼', '彩色', '金色']),
    'Sakura':    ('wing_sakura_spirit', '樱花灵翼', 'Character/Accessory', ['龙翼', '翅膀', '背饰', '樱花', '粉色', '玫红', '花瓣', '仙气', '国风', '精灵']),
    'Cyber':     ('wing_cyber_glitch', '赛博故障翼', 'Character/Accessory', ['龙翼', '翅膀', '背饰', '赛博朋克', '科幻', '电路', '故障风', '黑蓝', '青色', '霓虹']),
    'BlackHole': ('wing_black_hole', '黑洞虚空翼', 'Character/Accessory', ['龙翼', '翅膀', '背饰', '黑洞', '虚空', '吸积盘', '宇宙', '黑金', '橙黑', '重力']),
    'Emperor':   ('wing_shadow_emperor', '暗影君王翼', 'Character/Accessory', ['龙翼', '翅膀', '背饰', '暗影', '君王', '星尘', '黑金', '黑紫', '霸气', '帝王']),
    'Prism':     ('wing_prism', '棱镜彩虹翼', 'Character/Accessory', ['龙翼', '翅膀', '背饰', '棱镜', '水晶', '彩虹', '七彩', '绿紫', '折射', '宝石']),
    'Jungle':    ('wing_jungle_vine', '丛林藤蔓翼', 'Character/Accessory', ['龙翼', '翅膀', '背饰', '丛林', '藤蔓', '植物', '树叶', '红花', '翠绿', '森林']),
    'Arachne':   ('wing_arachne', '蛛后蛛网翼', 'Character/Accessory', ['龙翼', '翅膀', '背饰', '蜘蛛', '蛛网', '蛛后', '紫色', '紫黑', '暗黑', '虫族']),
    'Hive':      ('wing_hive_queen', '蜂后蜂巢翼', 'Character/Accessory', ['龙翼', '翅膀', '背饰', '蜂后', '蜂巢', '蜜蜂', '虫翼', '金黄', '六边形']),
    'BloodMoon': ('wing_blood_moon', '血月魔翼', 'Character/Accessory', ['龙翼', '翅膀', '背饰', '血月', '恶魔', '吸血鬼', '红黑', '暗红', '魔翼']),
    'ShadowKoi': ('wing_shadow_koi', '影锦鲤翼', 'Character/Accessory', ['龙翼', '翅膀', '背饰', '锦鲤', '鱼尾', '黑金', '金红', '国风', '东方', '飘带']),
}

assert len({v[0] for v in WINGS.values()}) == len(WINGS), 'Duplicate wing names'
assert all(len(v[3]) >= 3 for v in WINGS.values()), 'At least 3 keywords per wing'


def rel(p):
    return Path(p).relative_to(ROOT).as_posix()


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def find_lune():
    for c in (os.environ.get('LUNE'), str(Path.home() / 'bin/lune/lune.exe'), shutil.which('lune')):
        if c and Path(c).exists():
            return c
    sys.exit('FAILED: Lune not found (set LUNE or put lune on PATH)')


EXPORT_LUAU = r'''
local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local job = serde.decode("json", fs.readFile(process.args[1]))
local game = roblox.deserializePlace(fs.readFile(job.source))
local tpls = game:GetService("ReplicatedStorage"):FindFirstChild("DragonWings")
tpls = tpls and tpls:FindFirstChild("Templates")
assert(tpls, "Missing ReplicatedStorage/DragonWings/Templates")

local V3 = roblox.Vector3
local found, listed = {}, {}
for _, ch in ipairs(tpls:GetChildren()) do
    assert(ch.ClassName == "Model", "Expected Model template: " .. ch.Name)
    assert(not found[ch.Name], "Duplicate template: " .. ch.Name)
    found[ch.Name] = ch
    table.insert(listed, ch.Name)
end
table.sort(listed)

local metrics = {}
for prefix, spec in pairs(job.wings) do
    local inst = found[prefix]
    assert(inst, "Missing template: " .. prefix)
    local copy = inst:Clone()
    copy.Name = spec.name
    local parts, bones, scripts = 0, 0, 0
    local lo, hi = nil, nil
    for _, d in ipairs(copy:GetDescendants()) do
        if d:IsA("BasePart") then
            parts += 1
            local s = d.Size / 2
            for _, sx in { -1, 1 } do for _, sy in { -1, 1 } do for _, sz in { -1, 1 } do
                local p = d.CFrame * V3.new(s.X * sx, s.Y * sy, s.Z * sz)
                lo = lo and V3.new(math.min(lo.X, p.X), math.min(lo.Y, p.Y), math.min(lo.Z, p.Z)) or p
                hi = hi and V3.new(math.max(hi.X, p.X), math.max(hi.Y, p.Y), math.max(hi.Z, p.Z)) or p
            end end end
        elseif d.ClassName == "Bone" then
            bones += 1
        elseif d.ClassName == "Script" or d.ClassName == "LocalScript" or d.ClassName == "ModuleScript" then
            d.Parent = nil
            scripts += 1
        end
    end
    assert(parts > 0, "No parts in " .. prefix)
    assert(scripts == 0, "Unexpected script inside wing template: " .. prefix)
    fs.writeFile(spec.out, roblox.serializeModel({ copy }))
    -- Store dimensions in [X, Z, Y] order so dimensions[2] is vertical height (matches browse.html)
    metrics[prefix] = {
        dimensions = {
            math.floor((hi.X - lo.X) * 1000 + 0.5) / 1000,
            math.floor((hi.Z - lo.Z) * 1000 + 0.5) / 1000,
            math.floor((hi.Y - lo.Y) * 1000 + 0.5) / 1000,
        },
        parts = parts,
        bones = bones,
        primary = copy.PrimaryPart and copy.PrimaryPart.Name or nil,
    }
end

fs.writeFile(job.result, serde.encode("json", { listed = listed, metrics = metrics }))
'''


def fit_preview(src_path, dst_path):
    with Image.open(src_path) as im:
        im = im.convert('RGB')
        side = min(im.width, im.height)
        x0 = (im.width - side) // 2
        y0 = (im.height - side) // 2
        im = im.crop((x0, y0, x0 + side, y0 + side)).resize(PREVIEW_SIZE, Image.Resampling.LANCZOS)
        im.save(dst_path, format='PNG', optimize=True)


def write_readme(path):
    path.write_text('''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dragon Wings · Roblox 使用说明</title>
<style>:root{color-scheme:light;--ink:#18312e;--muted:#61736d;--line:#dce5df;--green:#176b51}*{box-sizing:border-box}body{margin:0;background:#f4f6f2;color:var(--ink);font:16px/1.8 system-ui,"Microsoft YaHei",sans-serif}main{max-width:1000px;margin:auto;padding:40px 30px}article{background:white;border:1px solid var(--line);border-radius:16px;padding:28px 32px}h1{font-size:28px;margin:0 0 14px}h2{font-size:20px;margin:24px 0 10px}p{margin:10px 0}a{color:var(--green)}code{font-family:Consolas,monospace;background:#edf2ed;padding:2px 5px;border-radius:4px}ul{padding-left:24px}</style>
</head>
<body>
<main>
<a href="../../../conventions.html">资源整理规范</a> · <a href="../../../resource/model/dragon_wings/index.html">浏览本包预览</a>
<article>
<h1>Dragon Wings · Roblox 使用说明</h1>
<p>本目录下每个 <code>.rbxm</code> 是一对纯净的蒙皮骨骼龙翼 <code>Model</code>（无脚本），网格和贴图位于 Roblox 云端，直接拖入 Studio 即可使用。</p>
<ul>
<li><strong>挂接方式</strong>：<code>PrimaryPart</code> 为 <code>WingRoot</code>，用 <code>Weld</code> 绑到角色的 <code>UpperTorso</code>（R15）或 <code>Torso</code>（R6）背部；模型自带 <code>HolderRel</code> 属性记录相对偏移。</li>
<li><strong>骨骼动画</strong>：20 对龙翼共享同一套 29 根主翼骨骼（部分款额外含触手/齿轮/眼珠/锦鲤副骨）。本目录不放脚本；若游戏工程需要作者原版的程序化拍翼、飞行、收拢与粒子效果驱动，可到 <code>source/model/Dragon_Wings/Dragon_Wings.rbxl</code> 参考 <code>ReplicatedStorage/DragonWings/Engine</code> 与 <code>Config</code>。</li>
</ul>
</article>
</main>
</body>
</html>
''', encoding='utf-8')


def write_index(path, assets):
    cards = []
    for a in assets:
        search = ' '.join([a['display_name'], a['name'], a['category'], *a['keywords']])
        img_link = f"previews/{a['name']}.png"
        rbxm_link = Path(os.path.relpath(RBX_DIR / f"{a['name']}.rbxm", RES_DIR)).as_posix()
        sz = ' × '.join(f'{v:.1f}' for v in a['dimensions'])
        cards.append(
            f'<article data-search="{html.escape(search)}">'
            f'<img src="{img_link}" loading="lazy" alt="{html.escape(a["display_name"])}">'
            f'<h2>{html.escape(a["display_name"])}</h2>'
            f'<p class="meta">{html.escape(a["name"])} · {a["parts"]} 部件 · {a["bones"]} 骨骼</p>'
            f'<p class="meta">{sz} stud</p>'
            f'<p class="links"><a href="{rbxm_link}" download>下载 RBXM</a> · <a href="{img_link}">大图</a></p>'
            f'</article>'
        )
    readme_link = Path(os.path.relpath(RBX_DIR / 'readme.html', RES_DIR)).as_posix()
    page = f'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(TITLE)} · 预览</title>
<style>body{{font:15px/1.6 system-ui,"Microsoft YaHei",sans-serif;background:#eef2ee;color:#18312e;margin:28px}}header{{max-width:1160px;margin:0 auto 24px}}input{{padding:10px 14px;width:100%;max-width:520px;border:1px solid #cdd8d0;border-radius:8px;font:inherit}}.grid{{max-width:1160px;margin:0 auto;display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:18px}}article{{background:white;padding:12px;border-radius:12px;border:1px solid #dce5df;display:flex;flex-direction:column}}img{{width:100%;aspect-ratio:1;object-fit:cover;border-radius:8px;background:#2a3036}}h2{{font-size:17px;margin:8px 0 2px}}.meta{{font-size:12px;color:#61736d;margin:2px 0}}.links{{margin-top:auto;padding-top:8px;font-size:13px}}a{{color:#176b51}}</style>
</head>
<body>
<header>
<h1>{html.escape(TITLE)}</h1>
<p>{len(assets)} 对蒙皮骨骼龙翼 · 左侧附 5.719 stud 参考人物 · <a href="{readme_link}">Roblox 使用说明</a> · <a href="../../../browse.html">全库浏览</a></p>
<input id="q" type="search" placeholder="搜索主题、颜色、元素（如：烈焰、寒霜、樱花、赛博、齿轮）">
</header>
<div class="grid">{"".join(cards)}</div>
<script>document.getElementById('q').addEventListener('input',e=>{{const terms=e.target.value.trim().toLowerCase().split(/\\s+/).filter(Boolean);document.querySelectorAll('article').forEach(a=>{{const t=a.dataset.search.toLowerCase();a.hidden=!terms.every(w=>t.includes(w))}})}});</script>
</body>
</html>
'''
    path.write_text(page, encoding='utf-8')


def main():
    assert SOURCE.exists(), f'Missing source place: {SOURCE}'
    lune = find_lune()
    WORK.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(STAGE, ignore_errors=True)
    (S_RES / 'previews').mkdir(parents=True)
    S_RBX.mkdir(parents=True)

    job = {
        'source': str(SOURCE),
        'result': str(WORK / 'export_result.json'),
        'wings': {prefix: {'name': spec[0], 'out': str(S_RBX / f'{spec[0]}.rbxm')} for prefix, spec in WINGS.items()},
    }
    (WORK / 'export_job.json').write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding='utf-8')
    (WORK / 'export.luau').write_text(EXPORT_LUAU, encoding='utf-8')

    r = subprocess.run([lune, 'run', str(WORK / 'export.luau'), str(WORK / 'export_job.json')],
                       capture_output=True, text=True, encoding='utf-8')
    if r.returncode != 0:
        sys.exit(f'FAILED: Lune export failed:\n{r.stdout}\n{r.stderr}')

    res = json.loads((WORK / 'export_result.json').read_text(encoding='utf-8'))
    listed, expected = set(res['listed']), set(WINGS)
    assert listed == expected, f'Templates changed: extra={sorted(listed - expected)}, missing={sorted(expected - listed)}'

    assets, missing_previews = [], []
    for prefix, (name, zh, category, keywords) in WINGS.items():
        m = res['metrics'][prefix]
        rbxm_path = S_RBX / f'{name}.rbxm'
        assert rbxm_path.exists() and rbxm_path.stat().st_size > 0

        dst_preview = S_RES / 'previews' / f'{name}.png'
        pub_preview = RES_DIR / 'previews' / f'{name}.png'
        raw_preview = next((PREVIEWS_DIR / f'{name}{ext}' for ext in ('.png', '.jpg', '.jpeg')
                            if (PREVIEWS_DIR / f'{name}{ext}').exists()), None)
        if REUSE_PREVIEWS and pub_preview.exists():
            shutil.copy2(pub_preview, dst_preview)
        elif raw_preview is not None:
            fit_preview(raw_preview, dst_preview)
        else:
            missing_previews.append(name)

        assets.append({
            'asset_id': f'{PACK}/{name}',
            'name': name,
            'display_name': zh,
            'keywords': keywords,
            'category': category,
            'source': f'{rel(SOURCE)}#ReplicatedStorage/DragonWings/Templates/{prefix}',
            'dimensions': m['dimensions'],
            'parts': m['parts'],
            'bones': m['bones'],
            'output': rel(RBX_DIR / f'{name}.rbxm'),
            'preview': rel(RES_DIR / 'previews' / f'{name}.png'),
        })

    if missing_previews:
        sys.exit(f'FAILED: {len(missing_previews)} previews missing (e.g. {missing_previews[:5]}); capture to {PREVIEWS_DIR} first')

    write_readme(S_RBX / 'readme.html')
    write_index(S_RES / 'index.html', assets)

    catalog = {
        'pack': PACK,
        'kind': 'model',
        'title': TITLE,
        'source': rel(SOURCE),
        'source_sha256': sha256(SOURCE),
        'tool': rel(Path(__file__)),
        'usage': '把 roblox/model/dragon_wings/ 中的 .rbxm 拖进 Studio 得到蒙皮骨骼龙翼 Model（PrimaryPart = WingRoot，0 脚本），挂在角色背部；网格与贴图在 Roblox 云端。如需原版飞行/拍翼脚本引擎，见源 .rbxl 的 ReplicatedStorage/DragonWings。',
        'reference': 'block figure of the 5.719-stud reference player, in the Studio previews',
        'processing': {
            'scale': 1.0,
            'units': 'Roblox studs, as in the source place',
            'format': 'one script-free .rbxm per wing template written from ReplicatedStorage/DragonWings/Templates via Lune',
            'left_out': 'DragonWingsServer, DragonWingsClient, Config, Engine, showcase pedestals and backup copies',
        },
        'assets': assets,
    }
    S_CAT.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    assert len(list(S_RBX.glob('*.rbxm'))) == len(assets)
    assert len(list((S_RES / 'previews').glob('*.png'))) == len(assets)
    for a in assets:
        with Image.open(S_RES / 'previews' / f"{a['name']}.png") as im:
            assert im.size == PREVIEW_SIZE, (a['name'], im.size)

    if STAGE_ONLY:
        print('STAGE_ONLY', PACK, len(assets), 'wings ->', STAGE)
        return

    sys.path.insert(0, str(ROOT / 'tools'))
    from publish import publish
    publish(dirs=[(S_RES, RES_DIR), (S_RBX, RBX_DIR)], files=[(S_CAT, CATALOG)])
    import runpy
    runpy.run_path(str(ROOT / 'tools/build_browse.py'))['build']()
    print('EXPORT_COMPLETE', PACK, len(assets), 'wings')


if __name__ == '__main__':
    main()
