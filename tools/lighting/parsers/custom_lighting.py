"""Export script for Advanced Custom Lighting Presets V1.4 (BZ1 Studios). See custom_lighting.html.

python tools/lighting/parsers/custom_lighting.py [--stage-only | --reuse-previews | --previews-dir <dir>]

Reads source/lighting/Advanced Custom Lighting Presets V1.4 - BZ1 Studios.rbxl via Lune:
  - Exports each of the 21 lighting presets as a clean, script-free .rbxm Folder under
    roblox/lighting/custom_lighting/<name>.rbxm (containing the 14 Lighting Value objects
    plus the Shaders folder with Sky, Atmosphere, and PostEffects).
  - Extracts all Lighting properties, 6-face Skybox asset IDs, Atmosphere, and PostEffect
    parameters into catalog/custom_lighting.json so both humans and AI assistants can search
    and configure Roblox lighting/skyboxes directly.
  - Builds 480x360 preview PNGs under resource/lighting/custom_lighting/previews/ from either
    --previews-dir (raw Studio captures named <name>.png) or --reuse-previews, plus index.html
    and roblox/lighting/custom_lighting/readme.html.
  - Stages everything under tools/work/custom_lighting/stage/ and publishes atomically.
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
SOURCE = ROOT / 'source/lighting/Advanced Custom Lighting Presets V1.4 - BZ1 Studios.rbxl'
PACK = 'custom_lighting'
TITLE = 'Advanced Custom Lighting Presets V1.4 (BZ1 Studios)'
FOLDER = 'Stylized Custom Lighting Presets'
RES_DIR = ROOT / 'resource/lighting' / PACK
RBX_DIR = ROOT / 'roblox/lighting' / PACK
CATALOG = ROOT / 'catalog' / f'{PACK}.json'
WORK = ROOT / 'tools/work' / PACK
STAGE = WORK / 'stage'
S_RES, S_RBX, S_CAT = STAGE / 'resource', STAGE / 'roblox', STAGE / 'catalog.json'

PREVIEW_SIZE = (480, 360)
STAGE_ONLY = '--stage-only' in sys.argv
REUSE_PREVIEWS = '--reuse-previews' in sys.argv
PREVIEWS_DIR = Path(sys.argv[sys.argv.index('--previews-dir') + 1]) if '--previews-dir' in sys.argv else (WORK / 'raw_previews')

# Source Folder name -> (stable name, Chinese name, category, time_of_day, keywords).
# Names never change once published.
PRESETS = {
    'Heavy Fog': (
        'heavy_fog', '浓雾阴天', 'Lighting/Weather', 'day',
        ['浓雾', '迷雾', '大雾', '雾天', '阴沉', '灰白', '低能见度', '神秘', '森林雾', '天气'],
    ),
    'Oblivion - Darkness': (
        'oblivion_darkness', '暗黑虚空', 'Lighting/Fantasy', 'night',
        ['暗黑', '虚空', '黑暗', '深渊', '午夜', '恐怖', '压抑', '黑夜', '地下城', '暗影'],
    ),
    'Stylized Aurora Borealis I': (
        'aurora_borealis_01', '紫红极光夜空 01', 'Lighting/Fantasy', 'night',
        ['极光', '北极光', '紫红', '粉紫', '夜空', '星空', '奇幻', '梦幻', '极地', '天空盒'],
    ),
    'Stylized Aurora Borealis II ': (
        'aurora_borealis_02', '青绿极光夜空 02', 'Lighting/Fantasy', 'night',
        ['极光', '北极光', '绿色', '翠绿', '蓝绿', '夜空', '星空', '奇幻', '雪夜', '天空盒'],
    ),
    'Stylized Cloudy Day': (
        'cloudy_day', '多云阴天', 'Lighting/Weather', 'day',
        ['多云', '阴天', '云层', '厚云', '阴雨', '柔和', '灰蓝', '天气', '白天', '天空盒'],
    ),
    'Stylized Cosmic Mirage': (
        'cosmic_mirage', '紫红宇宙幻境', 'Lighting/Fantasy', 'night',
        ['宇宙', '星云', '幻境', '紫红', '粉紫', '彩虹弧', '科幻', '奇幻', '异世界', '天空盒'],
    ),
    'Stylized Day I': (
        'stylized_day_01', '风格化晴天 01', 'Lighting/Day', 'day',
        ['晴天', '白天', '蓝天', '大白云', '积云', '明亮', '清新', '卡通', '户外', '天空盒'],
    ),
    'Stylized Day II': (
        'stylized_day_02', '风格化晴天 02', 'Lighting/Day', 'day',
        ['晴天', '白天', '上午', '蓝天', '白云', '明快', '通透', '柔和', '户外', '天空盒'],
    ),
    'Stylized Hillside Day': (
        'hillside_day', '山坡青蓝晴天', 'Lighting/Day', 'day',
        ['晴天', '白天', '青蓝', '天蓝', '山坡', '草原', '卡通云', '清新', '明亮', '天空盒'],
    ),
    'Stylized Divine Horizon': (
        'divine_horizon', '圣光星云天际', 'Lighting/Fantasy', 'day',
        ['圣光', '神圣', '天际', '金云', '深蓝', '星空云海', '奇幻', '史诗', '云海', '天空盒'],
    ),
    'Stylized Hillside Sunrise': (
        'hillside_sunrise', '山坡暖金日出', 'Lighting/Sunset', 'sunrise',
        ['日出', '清晨', '朝阳', '黎明', '暖光', '金黄', '粉橙', '明亮', '山坡', '天空盒'],
    ),
    'Stylized Pastel Day': (
        'pastel_day', '粉彩薄荷晴天', 'Lighting/Day', 'day',
        ['粉彩', '薄荷青', '青色', '晴天', '柔和', '马卡龙', '休闲', '卡通', '白天', '天空盒'],
    ),
    'Stylized Starlit Night I': (
        'starlit_night', '深蓝璀璨星夜', 'Lighting/Night', 'night',
        ['星夜', '夜晚', '星空', '夜空', '繁星', '深蓝', '暗蓝', '宁静', '奇幻', '天空盒'],
    ),
    'Stylized Stellar Divide': (
        'stellar_divide', '橙蓝星河裂隙', 'Lighting/Fantasy', 'night',
        ['星河', '银河', '裂隙', '橙蓝对比', '火云', '银河漩涡', '宇宙', '奇幻', '史诗', '天空盒'],
    ),
    'Stylized Stormy Day': (
        'stormy_day', '暴风雨阴天', 'Lighting/Weather', 'day',
        ['暴风雨', '雷雨', '乌云', '风暴', '阴沉', '深灰蓝', '天气', '雷暴', '压抑', '天空盒'],
    ),
    'Stylized Sunset I': (
        'stylized_sunset_01', '金黄夕阳日落 01', 'Lighting/Sunset', 'sunset',
        ['日落', '夕阳', '晚霞', '黄昏', '金黄', '暖黄', '橙黄', '浪漫', '傍晚', '天空盒'],
    ),
    'Stylized Sunset II': (
        'stylized_sunset_02', '火红奇幻日落 02', 'Lighting/Sunset', 'sunset',
        ['日落', '夕阳', '晚霞', '火红', '赤橙', '红云', '深蓝', '奇幻', '黄昏', '天空盒'],
    ),
    'Stylized Twilight Dusk': (
        'twilight_dusk', '深蓝暮光黄昏', 'Lighting/Sunset', 'dusk',
        ['暮光', '黄昏', '傍晚', '薄暮', '深蓝', '暗蓝', '剪影', '暗夜', '神秘', '天空盒'],
    ),
    'Virbant Pop Art Moonlight Sky': (
        'pop_art_moonlight', '波普彩云月夜', 'Lighting/Night', 'night',
        ['月光', '波普', '粉红云', '橙红', '紫黑星空', '霓虹', '夜晚', '卡通', '撞色', '二次元', '天空盒'],
    ),
    'Stylized Heavenly Bloom Evening ': (
        'heavenly_bloom_evening', '圣辉星云傍晚', 'Lighting/Sunset', 'sunset',
        ['傍晚', '圣辉', '泛光', '深蓝', '青蓝星云', '星空', '梦幻', '明亮', '奇幻', '天空盒'],
    ),
    'Stylized Day III': (
        'stylized_day_03', '风格化晴天 03', 'Lighting/Day', 'day',
        ['晴天', '白天', '蓝天', '白云', '明媚', '通透', '卡通', '清爽', '户外', '天空盒'],
    ),
}

assert len({v[0] for v in PRESETS.values()}) == len(PRESETS), 'Duplicate asset names'
assert all(len(v[4]) >= 3 for v in PRESETS.values()), 'At least 3 keywords per preset'

# Per-preset visual/structure caveats surfaced in catalog notes.
PRESET_NOTES = {
    'stylized_day_03': ['与 stylized_day_02 参数与贴图相同，仅 SkyboxOrientation 旋转 -40°'],
    'twilight_dusk': ['天空盒贴图自带写实巨岩剪影'],
    'heavy_fog': ['天空盒 Ft/Lf/Rt 三面共用同一张灰雾贴图'],
}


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
local root = game:GetService("Workspace"):FindFirstChild(job.folder)
assert(root, "Missing folder in Workspace: " .. job.folder)

local function round(n)
    return math.floor(n * 10000 + 0.5) / 10000
end

local function rgb(c)
    return { math.floor(c.R * 255 + 0.5), math.floor(c.G * 255 + 0.5), math.floor(c.B * 255 + 0.5) }
end

local function extractUri(obj, prop)
    local ok, v = pcall(function() return obj[prop] end)
    if not ok or v == nil then return nil end
    local s = tostring(v)
    local uri = string.match(s, "Uri=([^%)%s]+)")
    if uri and #uri > 0 then return uri end
    if string.find(s, "://") then return s end
    return nil
end

local function isDeadPostEffect(inst)
    local cn = inst.ClassName
    if cn ~= "BloomEffect" and cn ~= "ColorCorrectionEffect" and cn ~= "SunRaysEffect"
        and cn ~= "DepthOfFieldEffect" and cn ~= "BlurEffect" then
        return false
    end
    if not inst.Enabled then return true end
    if cn == "DepthOfFieldEffect" and inst.FarIntensity <= 0 and inst.NearIntensity <= 0 then
        return true
    end
    if cn == "BlurEffect" and inst.Size <= 0 then
        return true
    end
    return false
end

local found = {}
local listed = {}
for _, ch in ipairs(root:GetChildren()) do
    assert(ch.ClassName == "Folder", "Expected Folder preset: " .. ch.Name)
    assert(not found[ch.Name], "Duplicate preset name: " .. ch.Name)
    found[ch.Name] = ch
    table.insert(listed, ch.Name)
end
table.sort(listed)

local extracted = {}
for srcName, spec in pairs(job.presets) do
    local folder = found[srcName]
    assert(folder, "Preset missing from source: " .. srcName)

    -- Clone as clean script-free .rbxm Folder named after stable asset name,
    -- stripping disabled or zero-effect PostEffects (e.g. disabled/zero-intensity DoF, Size=0 Blur).
    local copy = folder:Clone()
    copy.Name = spec.name
    local scriptsRemoved = 0
    local cleanedEffects = {}
    for _, d in ipairs(copy:GetDescendants()) do
        if d.ClassName == "Script" or d.ClassName == "LocalScript" or d.ClassName == "ModuleScript" then
            d.Parent = nil
            scriptsRemoved += 1
        elseif isDeadPostEffect(d) then
            table.insert(cleanedEffects, d.ClassName .. ":" .. d.Name)
            d.Parent = nil
        end
    end
    assert(scriptsRemoved == 0, "Unexpected script inside lighting preset: " .. srcName)
    fs.writeFile(spec.out, roblox.serializeModel({ copy }))

    -- Extract structured Lighting properties
    local lighting = {}
    for _, ch in ipairs(copy:GetChildren()) do
        if ch.ClassName == "Color3Value" then
            lighting[ch.Name] = rgb(ch.Value)
        elseif ch.ClassName == "NumberValue" then
            lighting[ch.Name] = round(ch.Value)
        elseif ch.ClassName == "BoolValue" then
            lighting[ch.Name] = ch.Value
        elseif ch.ClassName == "StringValue" then
            lighting[ch.Name] = ch.Value
        end
    end

    -- Extract Sky, Atmosphere, and active PostEffects from cleaned Shaders
    local sky = nil
    local atmosphere = nil
    local effects = {}
    local shaders = copy:FindFirstChild("Shaders")
    if shaders then
        for _, s in ipairs(shaders:GetChildren()) do
            if s.ClassName == "Sky" then
                local okOri, ori = pcall(function() return s.SkyboxOrientation end)
                local oriArr = (okOri and ori) and { round(ori.X), round(ori.Y), round(ori.Z) } or { 0, 0, 0 }
                sky = {
                    name = s.Name,
                    SkyboxBk = extractUri(s, "SkyboxBackContent") or extractUri(s, "SkyboxBk"),
                    SkyboxDn = extractUri(s, "SkyboxDownContent") or extractUri(s, "SkyboxDn"),
                    SkyboxFt = extractUri(s, "SkyboxFrontContent") or extractUri(s, "SkyboxFt"),
                    SkyboxLf = extractUri(s, "SkyboxLeftContent") or extractUri(s, "SkyboxLf"),
                    SkyboxRt = extractUri(s, "SkyboxRightContent") or extractUri(s, "SkyboxRt"),
                    SkyboxUp = extractUri(s, "SkyboxUpContent") or extractUri(s, "SkyboxUp"),
                    SkyboxOrientation = oriArr,
                    SunTextureId = extractUri(s, "SunTextureContent") or extractUri(s, "SunTextureId"),
                    MoonTextureId = extractUri(s, "MoonTextureContent") or extractUri(s, "MoonTextureId"),
                    CelestialBodiesShown = s.CelestialBodiesShown,
                    StarCount = s.StarCount,
                    SunAngularSize = round(s.SunAngularSize),
                    MoonAngularSize = round(s.MoonAngularSize),
                }
            elseif s.ClassName == "Atmosphere" then
                atmosphere = {
                    name = s.Name,
                    Density = round(s.Density),
                    Offset = round(s.Offset),
                    Color = rgb(s.Color),
                    Decay = rgb(s.Decay),
                    Glare = round(s.Glare),
                    Haze = round(s.Haze),
                }
            elseif s.ClassName == "BloomEffect" then
                table.insert(effects, {
                    type = s.ClassName, name = s.Name, enabled = s.Enabled,
                    Intensity = round(s.Intensity), Size = round(s.Size), Threshold = round(s.Threshold),
                })
            elseif s.ClassName == "ColorCorrectionEffect" then
                table.insert(effects, {
                    type = s.ClassName, name = s.Name, enabled = s.Enabled,
                    Brightness = round(s.Brightness), Contrast = round(s.Contrast),
                    Saturation = round(s.Saturation), TintColor = rgb(s.TintColor),
                })
            elseif s.ClassName == "SunRaysEffect" then
                table.insert(effects, {
                    type = s.ClassName, name = s.Name, enabled = s.Enabled,
                    Intensity = round(s.Intensity), Spread = round(s.Spread),
                })
            elseif s.ClassName == "DepthOfFieldEffect" then
                table.insert(effects, {
                    type = s.ClassName, name = s.Name, enabled = s.Enabled,
                    FarIntensity = round(s.FarIntensity), FocusDistance = round(s.FocusDistance),
                    InFocusRadius = round(s.InFocusRadius), NearIntensity = round(s.NearIntensity),
                })
            elseif s.ClassName == "BlurEffect" then
                table.insert(effects, {
                    type = s.ClassName, name = s.Name, enabled = s.Enabled,
                    Size = round(s.Size),
                })
            end
        end
    end

    extracted[srcName] = {
        lighting = lighting,
        sky = sky,
        atmosphere = atmosphere,
        effects = effects,
        cleaned_effects = cleanedEffects,
    }
end

fs.writeFile(job.result, serde.encode("json", { listed = listed, extracted = extracted }))
'''


def fit_preview(src_path, dst_path):
    """Center-crop and resize a Studio capture cleanly to 480x360 PNG."""
    with Image.open(src_path) as im:
        im = im.convert('RGB')
        tw, th = PREVIEW_SIZE
        target_ratio = tw / th
        cur_ratio = im.width / im.height
        if cur_ratio > target_ratio:
            nw = round(im.height * target_ratio)
            x0 = (im.width - nw) // 2
            im = im.crop((x0, 0, x0 + nw, im.height))
        elif cur_ratio < target_ratio:
            nh = round(im.width / target_ratio)
            y0 = (im.height - nh) // 2
            im = im.crop((0, y0, im.width, y0 + nh))
        im = im.resize(PREVIEW_SIZE, Image.Resampling.LANCZOS)
        im.save(dst_path, format='PNG', optimize=True)


def write_readme(path):
    path.write_text('''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Advanced Custom Lighting Presets · Roblox 使用说明</title>
<style>:root{color-scheme:light;--ink:#18312e;--muted:#61736d;--line:#dce5df;--green:#176b51}*{box-sizing:border-box}body{margin:0;background:#f4f6f2;color:var(--ink);font:16px/1.8 system-ui,"Microsoft YaHei",sans-serif}main{max-width:1000px;margin:auto;padding:40px 30px}article{background:white;border:1px solid var(--line);border-radius:16px;padding:28px 32px}h1{font-size:28px;margin:0 0 14px}h2{font-size:20px;margin:24px 0 10px}p{margin:10px 0}a{color:var(--green)}code{font-family:Consolas,monospace;background:#edf2ed;padding:2px 5px;border-radius:4px}pre{background:#f0f4ef;border-radius:10px;padding:14px 18px;overflow-x:auto;font:14px/1.6 Consolas,monospace}pre code{background:none;padding:0}</style>
</head>
<body>
<main>
<a href="../../../conventions.html">资源整理规范</a> · <a href="../../../resource/lighting/custom_lighting/index.html">浏览本包预览</a>
<article>
<h1>Advanced Custom Lighting Presets V1.4 · Roblox 使用说明</h1>
<p>本目录下每个 <code>.rbxm</code> 是一套纯数据光照预设（无脚本），顶层为以素材名命名的 <code>Folder</code>，包含 14 个 <code>Lighting</code> 属性 Value 对象以及 <code>Shaders</code> 子文件夹（<code>Sky</code>、<code>Atmosphere</code>、<code>BloomEffect</code>、<code>ColorCorrectionEffect</code>、<code>SunRaysEffect</code>、<code>DepthOfFieldEffect</code>、<code>BlurEffect</code> 等）。</p>
<h2>方式一：Studio 手动应用</h2>
<ol>
<li>将选中的 <code>&lt;素材名&gt;.rbxm</code> 拖入 Roblox Studio。</li>
<li>将 <code>Lighting.Technology</code> 设为 <code>Future</code>（或按游戏性能选 <code>ShadowMap</code>）。</li>
<li>清空当前 <code>Lighting</code> 下的旧 <code>Sky</code> / <code>Atmosphere</code> / <code>PostEffect</code>，将预设 <code>Shaders</code> 内的所有子对象移入 <code>Lighting</code>。</li>
<li>按预设文件夹内的 14 个 Value 数值（或 <code>catalog/custom_lighting.json</code> 中对应的 <code>lighting</code> 字段）设置 <code>Lighting</code> 属性；也可使用官方/社区插件 <em>Lighting-to-Values</em> 一键加载。</li>
</ol>
<h2>方式二：在游戏工程中通过脚本一键切换（示例，写在游戏工程中）</h2>
<pre><code>local Lighting = game:GetService("Lighting")

local function applyLightingPreset(presetFolder: Folder)
\tfor _, child in Lighting:GetChildren() do
\t\tif child:IsA("Sky") or child:IsA("Atmosphere") or child:IsA("PostEffect") or child:IsA("Clouds") then
\t\t\tchild:Destroy()
\t\tend
\tend
\tfor _, item in presetFolder:GetChildren() do
\t\tif item:IsA("ValueBase") then
\t\t\tpcall(function() (Lighting :: any)[item.Name] = (item :: any).Value end)
\t\tend
\tend
\tlocal shaders = presetFolder:FindFirstChild("Shaders")
\tif shaders then
\t\tfor _, s in shaders:GetChildren() do
\t\t\ts:Clone().Parent = Lighting
\t\tend
\tend
end</code></pre>
<h2>AI 直接读取参数</h2>
<p><code>catalog/custom_lighting.json</code> 已将每套预设的 <code>lighting</code>（RGB 0-255）、<code>sky</code>（含 6 面 <code>Skybox*</code> 的 <code>rbxassetid://</code> 及 <code>SkyboxOrientation</code> 旋转角）、<code>atmosphere</code> 与生效的 <code>effects</code> 完整展开，游戏工程或 AI 助手可直接读 JSON 生成环境配置代码。</p>
<h2>注意事项</h2>
<ul>
<li><strong>已清理无效后期节点</strong>：导出 <code>.rbxm</code> 和 <code>catalog</code> 时已自动移除源包中禁用或强度为 0 的冗余 <code>DepthOfFieldEffect</code> / <code>BlurEffect(Size=0)</code>，不改变任何视觉表现。</li>
<li><strong>常驻全屏模糊</strong>：<code>aurora_borealis_01/02</code>、<code>twilight_dusk</code>（<code>Size=4</code>）、<code>cosmic_mirage</code>、<code>stylized_sunset_01</code>、<code>pop_art_moonlight</code>（<code>Size=2</code>）、<code>stellar_divide</code>（<code>Size=1</code>）默认开启了全屏 <code>BlurEffect</code>，进入玩法场景前建议关闭或删除。</li>
<li><strong>天空盒旋转角</strong>：按 JSON 代码还原 <code>Sky</code> 时，务必一并设置 <code>Sky.SkyboxOrientation = Vector3.new(unpack(sky.SkyboxOrientation))</code>（<code>cloudy_day</code>、<code>stylized_sunset_02</code>、<code>twilight_dusk</code>、<code>stylized_day_03</code> 含非零旋转角）。</li>
<li><strong>夜景 <code>ClockTime</code></strong>：多套夜景（如 <code>starlit_night</code>、<code>aurora_borealis_01/02</code>、<code>stellar_divide</code>、<code>pop_art_moonlight</code>）的 <code>ClockTime</code> 设为白天 12.5~15.9，靠夜空贴图营造夜色；业务代码请勿仅凭 <code>ClockTime</code> 判断昼夜。</li>
<li><strong>外部云端贴图依赖</strong>：除 <code>oblivion_darkness</code> 使用内置路径 <code>rbxasset://textures/sky/sky512_*.tex</code> 外，其余 20 套天空盒贴图归属外部卖家账号（BZ1 Studios，源包无本地原图 PNG）；当前云端可正常加载，正式发版前建议在真机客户端再核查一次。</li>
</ul>
</article>
</main>
</body>
</html>
''', encoding='utf-8')


def write_index(path, assets):
    cards = []
    for a in assets:
        L = a['lighting']
        efx = [e['type'].replace('Effect', '') for e in a['effects'] if e.get('enabled', True)]
        search = ' '.join([a['display_name'], a['name'], a['category'], a['time_of_day'], *a['keywords']])
        img_link = f"previews/{a['name']}.png"
        rbxm_link = Path(os.path.relpath(RBX_DIR / f"{a['name']}.rbxm", RES_DIR)).as_posix()
        tags = ''.join(f'<span class="tag">{html.escape(t)}</span>' for t in ([a['category']] + efx))
        warn_tags = ''.join(f'<span class="tag warn">{html.escape(n)}</span>' for n in a.get('notes', []))
        cards.append(
            f'<article data-search="{html.escape(search)}">'
            f'<img src="{img_link}" loading="lazy" alt="{html.escape(a["display_name"])}">'
            f'<h2>{html.escape(a["display_name"])}</h2>'
            f'<p class="meta">{html.escape(a["name"])} · 时间 {L.get("ClockTime", "-"):.1f} · 亮度 {L.get("Brightness", "-"):.2f}</p>'
            f'<div class="tags">{tags}{warn_tags}</div>'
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
<style>body{{font:15px/1.6 system-ui,"Microsoft YaHei",sans-serif;background:#eef2ee;color:#18312e;margin:28px}}header{{max-width:1160px;margin:0 auto 24px}}input{{padding:10px 14px;width:100%;max-width:520px;border:1px solid #cdd8d0;border-radius:8px;font:inherit}}.grid{{max-width:1160px;margin:0 auto;display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:18px}}article{{background:white;padding:12px;border-radius:12px;border:1px solid #dce5df;display:flex;flex-direction:column}}img{{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:8px;background:#1e2624}}h2{{font-size:17px;margin:8px 0 2px}}.meta{{font-size:12px;color:#61736d;margin:2px 0}}.tags{{margin:6px 0}}.tag{{display:inline-block;font-size:11px;background:#e7f1ea;color:#176b51;border-radius:4px;padding:1px 6px;margin:2px 4px 2px 0}}.tag.warn{{background:#fbf0d9;color:#8a5200}}.links{{margin-top:auto;padding-top:8px;font-size:13px}}a{{color:#176b51}}</style>
</head>
<body>
<header>
<h1>{html.escape(TITLE)}</h1>
<p>{len(assets)} 套环境光与天空盒预设 · 统一参考景观 Future 光照实景渲染 · <a href="{readme_link}">Roblox 使用说明</a> · <a href="../../../browse.html">全库浏览</a></p>
<input id="q" type="search" placeholder="搜索时段、天气、色调、氛围（如：日落、极光、浓雾、星夜）">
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
        'folder': FOLDER,
        'result': str(WORK / 'export_result.json'),
        'presets': {
            src: {'name': spec[0], 'out': str(S_RBX / f'{spec[0]}.rbxm')}
            for src, spec in PRESETS.items()
        },
    }
    job_path = WORK / 'export_job.json'
    luau_path = WORK / 'export.luau'
    job_path.write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding='utf-8')
    luau_path.write_text(EXPORT_LUAU, encoding='utf-8')

    r = subprocess.run([lune, 'run', str(luau_path), str(job_path)], capture_output=True, text=True, encoding='utf-8')
    if r.returncode != 0:
        sys.exit(f'FAILED: Lune export failed:\n{r.stdout}\n{r.stderr}')

    res = json.loads((WORK / 'export_result.json').read_text(encoding='utf-8'))
    listed = set(res['listed'])
    expected = set(PRESETS)
    assert listed == expected, f'Source presets changed: extra={sorted(listed - expected)}, missing={sorted(expected - listed)}'

    extracted = res['extracted']
    assets = []
    missing_previews = []
    for src_name, (name, zh, category, tod, keywords) in PRESETS.items():
        ext = extracted[src_name]
        rbxm_path = S_RBX / f'{name}.rbxm'
        assert rbxm_path.exists() and rbxm_path.stat().st_size > 0, f'Missing rbxm: {rbxm_path}'

        dst_preview = S_RES / 'previews' / f'{name}.png'
        pub_preview = RES_DIR / 'previews' / f'{name}.png'
        raw_preview = next((p for p in (PREVIEWS_DIR / f'{name}.png', PREVIEWS_DIR / f'{name}.jpg') if p.exists()), None)
        if REUSE_PREVIEWS and pub_preview.exists():
            shutil.copy2(pub_preview, dst_preview)
        elif raw_preview is not None:
            fit_preview(raw_preview, dst_preview)
        else:
            missing_previews.append(name)

        notes = []
        if ext['atmosphere'] and ext['atmosphere']['Density'] >= 0.6:
            notes.append('高浓度雾效')
        if ext['lighting'].get('Brightness', 0) <= 1.2:
            notes.append('低亮度暗景')
        if any(
            e['type'] == 'DepthOfFieldEffect' and e.get('enabled', True)
            and (e.get('FarIntensity', 0) > 0 or e.get('NearIntensity', 0) > 0)
            for e in ext['effects']
        ):
            notes.append('含景深')
        for e in ext['effects']:
            if e['type'] == 'BlurEffect' and e.get('enabled', True) and e.get('Size', 0) > 0:
                sz = e['Size']
                sz_s = f'{int(sz)}' if float(sz).is_integer() else f'{sz:g}'
                notes.append(f'默认含常驻全屏模糊(Blur Size={sz_s})，玩法场景建议关闭')
            elif e['type'] == 'ColorCorrectionEffect' and e.get('enabled', True):
                if e.get('Saturation', 0) >= 0.7:
                    notes.append(f'高饱和度(Saturation={e["Saturation"]:g})')
                if e.get('Contrast', 0) >= 0.7:
                    notes.append(f'高对比度(Contrast={e["Contrast"]:g})')
        ct = ext['lighting'].get('ClockTime')
        if tod == 'night' and ct is not None and 6.0 <= ct <= 18.0:
            notes.append(f'夜景但 ClockTime={ct:g}（靠天空盒实现夜色）')
        notes.extend(PRESET_NOTES.get(name, ()))

        assets.append({
            'asset_id': f'{PACK}/{name}',
            'name': name,
            'display_name': zh,
            'keywords': keywords,
            'category': category,
            'time_of_day': tod,
            'source': f'{rel(SOURCE)}#{FOLDER}/{src_name}',
            'lighting': ext['lighting'],
            'sky': ext['sky'],
            'atmosphere': ext['atmosphere'],
            'effects': ext['effects'],
            'notes': notes,
            'output': rel(RBX_DIR / f'{name}.rbxm'),
            'preview': rel(RES_DIR / 'previews' / f'{name}.png'),
        })

    if missing_previews:
        sys.exit(f'FAILED: {len(missing_previews)} previews missing (e.g. {missing_previews[:5]}); capture to {PREVIEWS_DIR} first')

    write_readme(S_RBX / 'readme.html')
    write_index(S_RES / 'index.html', assets)

    catalog = {
        'pack': PACK,
        'kind': 'lighting',
        'title': TITLE,
        'source': rel(SOURCE),
        'source_sha256': sha256(SOURCE),
        'tool': rel(Path(__file__)),
        'origin': {
            'creator': 'BZ1 Studios',
            'platform': 'BuiltByBit',
            'resource_id': 58300,
            'url': 'https://builtbybit.com/resources/advanced-custom-lighting-presets.58300/',
            'version': 'v1.4',
        },
        'license': 'BZ1 Studios Standard Commercial License: use/modify inside your own Roblox experiences (including monetized games); do not redistribute, resell, or reupload as an asset pack.',
        'usage': '每件为纯数据 .rbxm Folder（含 14 项 Lighting Value 和 Shaders 文件夹，无脚本，已清理禁用或零强度冗余后处理），详见 roblox/lighting/custom_lighting/readme.html；也可直接读取本 catalog 中的 lighting/sky（含 SkyboxOrientation）/atmosphere/effects 参数由脚本或 AI 配置。推荐 Lighting.Technology = Future；注意含常驻 BlurEffect 的条目在玩法场景中建议关闭模糊，且非内置天空盒贴图归属外部卖家账号，发版前建议真机核查加载。',
        'processing': {
            'format': 'one script-free .rbxm Folder per preset written from the source place via Lune',
            'cleaned': 'removed disabled PostEffects, zero-intensity DepthOfFieldEffect (FarIntensity=0 & NearIntensity=0), and BlurEffect(Size=0) from exported .rbxm and catalog effects',
            'preview': '480x360 PNG captured in Roblox Studio (Future lighting) over a uniform landscape & reference character',
        },
        'assets': assets,
    }
    S_CAT.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    # Verify stage integrity before publish
    assert len(list(S_RBX.glob('*.rbxm'))) == len(assets)
    assert len(list((S_RES / 'previews').glob('*.png'))) == len(assets)
    for a in assets:
        with Image.open(S_RES / 'previews' / f"{a['name']}.png") as im:
            assert im.size == PREVIEW_SIZE, (a['name'], im.size)

    if STAGE_ONLY:
        print('STAGE_ONLY', PACK, len(assets), 'presets ->', STAGE)
        return

    sys.path.insert(0, str(ROOT / 'tools'))
    from publish import publish
    publish(dirs=[(S_RES, RES_DIR), (S_RBX, RBX_DIR)], files=[(S_CAT, CATALOG)])
    import runpy
    runpy.run_path(str(ROOT / 'tools/build_browse.py'))['build']()
    print('EXPORT_COMPLETE', PACK, len(assets), 'presets')


if __name__ == '__main__':
    main()
