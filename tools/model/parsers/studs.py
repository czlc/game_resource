"""Export script for the Studs models (source/model/Studs). See studs.html.

python tools/model/parsers/studs.py [--stage-only | --sample N | --pick name,name | --reuse-previews]
Reads every .rbxm in source/model/Studs: each holds one Model built from plain Roblox parts (no meshes, no textures,
no scripts), one asset per file. They stay Roblox models: Lune (~/bin/lune/lune.exe, or LUNE) moves each model so the
centre of its bottom sits at the world origin, sets its WorldPivot there (rotation unchanged) and writes one .rbxm per
asset; it also builds tools/work/studs/studs.rbxl with every model under Workspace/Studs. The previews are grabbed from
a separate Studio window that has that place open and runs tools/work/studs/stager.luau (written by this script; the
script waits for its magenta flash). Writes resource/model/studs/, roblox/model/studs/ and catalog/studs.json, built in
tools/work/studs/stage/ and published at once (tools/publish.py). --stage-only, --sample and --pick stop before publishing.
"""
import ctypes, hashlib, html, json, os, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageGrab

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / 'source/model/Studs'
PACK = 'studs'
TITLE = 'Studs Models'
FOLDER = 'Studs'  # the folder under Workspace in the built place; the assets are the Models in it, named after their file
LEAVE_OUT = []  # child names inside an asset that are not part of it
FLIP = []  # assets authored facing the other way from the rest, turned 180 degrees about their centre
MODEL = ROOT / 'resource/model' / PACK
EXPORT = ROOT / 'roblox/model' / PACK
CATALOG = ROOT / 'catalog' / f'{PACK}.json'
WORK = ROOT / 'tools/work' / PACK
PLACE = WORK / f'{PACK}.rbxl'  # built from the source rbxm files for Studio to open; the source is never opened
STAGE = WORK / 'stage'
S_MODEL, S_EXPORT, S_CATALOG = STAGE / 'resource', STAGE / 'roblox', STAGE / 'catalog.json'
PLAYER = 5.719  # reference player height (tools/model/reference.blend), built as a block figure in Studio
SETTLE = 1.0  # seconds an asset stays on screen after its meshes have loaded, before the grab tab lights
STAGE_ONLY = '--stage-only' in sys.argv
# --reuse-previews: take the published previews instead of grabbing them again in Studio (the models must be unchanged)
REUSE_PREVIEWS = '--reuse-previews' in sys.argv
# --sample N: a trial run on N assets spread through the pack, staged only, to check the previews before a full run
SAMPLE = int(sys.argv[sys.argv.index('--sample') + 1]) if '--sample' in sys.argv else 0
PICK = sys.argv[sys.argv.index('--pick') + 1].split(',') if '--pick' in sys.argv else []

# Source file stem -> (name, Chinese name, category, keywords). Names never change once published.
names = {
 'MarketStall': ('market_stall', '集市摊位 绿白条纹（GEAR 招牌）', 'Prop/Market',
                 ['摊位', '集市', '市场', '小摊', '遮阳棚', '条纹', '柜台', '招牌', '装备', '商店']),
}
assert len({n[0] for n in names.values()}) == len(names), 'Duplicate names'
assert all(len(n[3]) >= 3 for n in names.values()), 'At least 3 keywords per asset'


def rel(p):
    return Path(p).relative_to(ROOT).as_posix()


def lune():
    for c in (os.environ.get('LUNE'), str(Path.home() / 'bin/lune/lune.exe'), shutil.which('lune')):
        if c and Path(c).exists():
            return c
    sys.exit('FAILED: Lune not found (set LUNE or put lune on PATH)')


# Lune: move each source model to the origin (centre of its bottom), write it as its own .rbxm (without LEAVE_OUT
# children), measure it from its parts' boxes, and build the place Studio opens for the previews.
EXPORT_LUAU = r'''
local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")
local Vector3, CFrame, Instance = roblox.Vector3, roblox.CFrame, roblox.Instance
local job = serde.decode("json", fs.readFile(process.args[1]))
local game = Instance.new("DataModel")
local folder = Instance.new("Folder"); folder.Name = job.folder; folder.Parent = game:GetService("Workspace")
local function box(model)
	local lo, hi, parts = nil, nil, 0
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			parts += 1
			local s = d.Size / 2
			for _, sx in { -1, 1 } do for _, sy in { -1, 1 } do for _, sz in { -1, 1 } do
				local p = d.CFrame * Vector3.new(s.X * sx, s.Y * sy, s.Z * sz)
				lo = lo and Vector3.new(math.min(lo.X, p.X), math.min(lo.Y, p.Y), math.min(lo.Z, p.Z)) or p
				hi = hi and Vector3.new(math.max(hi.X, p.X), math.max(hi.Y, p.Y), math.max(hi.Z, p.Z)) or p
			end end end
		end
	end
	return lo, hi, parts
end
local refs = {}
for ref in job.sources do table.insert(refs, ref) end
table.sort(refs)
local metrics = {}
for _, ref in refs do
	local top = roblox.deserializeModel(fs.readFile(job.sources[ref]))
	assert(#top == 1 and top[1].ClassName == "Model", ref .. ": expected one Model")
	local model = top[1]
	for _, d in model:GetDescendants() do
		assert(not d:IsA("LuaSourceContainer"), ref .. ": has a script " .. d:GetFullName())
		assert(not d:IsA("MeshPart") and not d:IsA("DataModelMesh"), ref .. ": has a mesh " .. d:GetFullName())
	end
	for _, name in job.leave_out do
		local x = model:FindFirstChild(name)
		if x then x.Parent = nil end
	end
	local lo, hi, parts = box(model)
	assert(parts > 0, "no parts in " .. ref)
	local c = (lo + hi) / 2
	local move = CFrame.new(-c.X, -lo.Y, -c.Z) -- bottom centre to the origin
	if table.find(job.flip, ref) then move = CFrame.Angles(0, math.pi, 0) * move end
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then d.CFrame = move * d.CFrame end
	end
	model.WorldPivot = CFrame.new()
	model.Name = ref
	lo, hi = box(model)
	assert(math.abs(lo.Y) < 1e-3 and math.abs(lo.X + hi.X) < 1e-3 and math.abs(lo.Z + hi.Z) < 1e-3, ref .. ": not at the origin")
	metrics[ref] = { size = { hi.X - lo.X, hi.Y - lo.Y, hi.Z - lo.Z }, parts = parts }
	if job.assets[ref] then fs.writeFile(job.assets[ref], roblox.serializeModel({ model })) end
	model.Parent = folder
end
fs.writeFile(job.place, roblox.serializePlace(game))
print(serde.encode("json", { listed = refs, metrics = metrics }))
'''

# Studio: show each asset with a block figure of the reference player's height, one per SLOT, after a magenta flash.
STAGER_LUAU = r'''-- Paste into the command bar of a separate Studio window that has tools/work/__PACK__/__PACK__.rbxl open (never save it).
-- __PACK__.py waits for the magenta flash, then grabs one frame per asset. Keep the viewport visible.
local COUNT = __COUNT__
local LEAVE_OUT = __LEAVE_OUT__
local SETTLE, PLAYER = __SETTLE__, __PLAYER__
-- a second run first puts back what the first one moved aside
local old = game:GetService("ServerStorage"):FindFirstChild("_PreviewHidden")
if old then
	if workspace:FindFirstChild("_PreviewStage") then workspace._PreviewStage:Destroy() end
	for _, c in old:GetChildren() do c.Parent = (c:IsA("PostEffect") or c:IsA("Sky") or c:IsA("Atmosphere")) and game:GetService("Lighting") or workspace end
	old:Destroy()
end
local root = workspace
for _, n in string.split("__FOLDER__", "/") do root = root:FindFirstChild(n) end
-- every asset under the folder, sorted by path as the export script sorts them (it checks the count)
local refs, byRef = {}, {}
local function walk(node, path)
	for _, c in node:GetChildren() do
		local ref = path == "" and c.Name or path .. "/" .. c.Name
		if c:IsA("Folder") then walk(c, ref) else table.insert(refs, ref); byRef[ref] = c end
	end
end
walk(root, "")
table.sort(refs)
assert(#refs == COUNT, "expected " .. COUNT .. " assets, found " .. #refs)
local PICK = __PICK__ -- a trial run shows only these (positions in the sorted list); empty: all
local FLIP = __FLIP__ -- turned 180 degrees about their centre, as in their rbxm
local items, flips = {}, {}
for i, ref in refs do
	if #PICK == 0 or table.find(PICK, i) then table.insert(items, byRef[ref]); flips[#items] = table.find(FLIP, ref) ~= nil end
end
local hidden = Instance.new("Folder"); hidden.Name = "_PreviewHidden"; hidden.Parent = game:GetService("ServerStorage")
for _, c in workspace:GetChildren() do
	if not c:IsA("Camera") and not c:IsA("Terrain") then c.Parent = hidden end
end
for _, e in game:GetService("Lighting"):GetChildren() do
	if e:IsA("PostEffect") or e:IsA("Sky") or e:IsA("Atmosphere") then e.Parent = hidden end
end
local L = game:GetService("Lighting")
L.ClockTime, L.Brightness, L.Ambient, L.OutdoorAmbient = 14, 2.5, Color3.fromRGB(170, 170, 170), Color3.fromRGB(170, 170, 170)
L.GlobalShadows = true
L.EnvironmentDiffuseScale, L.EnvironmentSpecularScale = 0, 0 -- no sky tint on the models
local stage = Instance.new("Folder"); stage.Name = "_PreviewStage"; stage.Parent = workspace
local floor = Instance.new("Part"); floor.Anchored = true; floor.Size = Vector3.new(2048, 1, 2048)
floor.CFrame = CFrame.new(0, -0.5, 0); floor.Color = Color3.fromRGB(205, 205, 200); floor.Material = Enum.Material.SmoothPlastic
floor.Parent = stage
-- block figure, PLAYER studs tall, standing on y = 0
local figure = Instance.new("Model"); figure.Name = "_Player"
local function block(size, y, x)
	local p = Instance.new("Part"); p.Anchored = true; p.Size = size; p.CFrame = CFrame.new(x or 0, y, 0)
	p.Color = Color3.fromRGB(235, 235, 235); p.Material = Enum.Material.SmoothPlastic; p.Parent = figure
end
local k = PLAYER / 5.719
block(Vector3.new(0.9, 2.2, 0.9) * k, 1.1 * k, -0.5 * k); block(Vector3.new(0.9, 2.2, 0.9) * k, 1.1 * k, 0.5 * k)
block(Vector3.new(2, 2.3, 1) * k, 3.35 * k); block(Vector3.new(0.8, 2.2, 0.8) * k, 3.4 * k, -1.45 * k)
block(Vector3.new(0.8, 2.2, 0.8) * k, 3.4 * k, 1.45 * k); block(Vector3.new(1.2, 1.2, 1.2) * k, 5.119 * k)
figure.WorldPivot = CFrame.new() -- at its feet, so placing it keeps it standing on the floor
figure.Parent = stage
local cam = workspace.CurrentCamera
cam.CameraType = Enum.CameraType.Scriptable; cam.FieldOfView = 25
game:GetService("Selection"):Set({})
local view = Vector3.new(1, 1.05, 1.6).Unit -- the model previews' view, Z-up (1, -1.6, 1.05) in Roblox axes
local right = Vector3.new(view.Z, 0, -view.X).Unit
local flash = Instance.new("Part"); flash.Anchored = true; flash.Size = Vector3.new(400, 400, 1)
flash.Color = Color3.fromRGB(255, 0, 255); flash.Material = Enum.Material.Neon; flash.CastShadow = false
local current
local function show(i)
	if current then current:Destroy() end
	current = items[i]:Clone()
	for _, n in LEAVE_OUT do local x = current:FindFirstChild(n); if x then x:Destroy() end end
	if current:IsA("BasePart") then local m = Instance.new("Model"); current.Parent = m; current = m end
	-- full detail at any distance (Automatic drops whole parts when the camera is far)
	for _, d in current:GetDescendants() do
		if d:IsA("MeshPart") then pcall(function() d.RenderFidelity = Enum.RenderFidelity.Precise end) end
	end
	local cf, size = current:GetBoundingBox()
	if flips[i] then
		current:PivotTo(CFrame.new(cf.Position) * CFrame.Angles(0, math.pi, 0) * CFrame.new(-cf.Position) * current:GetPivot())
		cf, size = current:GetBoundingBox()
	end
	current:PivotTo(current:GetPivot() - cf.Position + Vector3.new(0, size.Y / 2, 0))
	current.Parent = stage
	cf, size = current:GetBoundingBox()
	local gap = math.max(1, size.Magnitude * 0.08)
	local reach = math.abs(right:Dot(cf.RightVector)) * size.X + math.abs(right:Dot(cf.UpVector)) * size.Y + math.abs(right:Dot(cf.LookVector)) * size.Z
	figure:PivotTo(CFrame.new(-right * (reach / 2 + gap + 1.6)) * CFrame.Angles(0, math.atan2(view.X, view.Z), 0))
	-- frame every part corner of the asset and the figure, measured across and up the view
	local up = right:Cross(view).Unit
	local pts = {}
	for _, holder in { current, figure } do
		for _, p in holder:GetDescendants() do
			if p:IsA("BasePart") then
				local s = p.Size / 2
				for _, c in { Vector3.new(-1, -1, -1), Vector3.new(-1, -1, 1), Vector3.new(-1, 1, -1), Vector3.new(-1, 1, 1),
					Vector3.new(1, -1, -1), Vector3.new(1, -1, 1), Vector3.new(1, 1, -1), Vector3.new(1, 1, 1) } do
					table.insert(pts, p.CFrame * (s * c))
				end
			end
		end
	end
	local x0, x1, y0, y1, centre = math.huge, -math.huge, math.huge, -math.huge, Vector3.zero
	for _, p in pts do
		x0, x1 = math.min(x0, p:Dot(right)), math.max(x1, p:Dot(right))
		y0, y1 = math.min(y0, p:Dot(up)), math.max(y1, p:Dot(up))
		centre += p / #pts
	end
	local mid = right * ((x0 + x1) / 2) + up * ((y0 + y1) / 2) + view * centre:Dot(view)
	-- the preview is the square in the middle of the viewport, as tall as the viewport (FieldOfView is vertical)
	local half = math.max(y1 - y0, x1 - x0) / 2 * 1.12
	local dist = half / math.tan(math.rad(cam.FieldOfView / 2))
	cam.CFrame = CFrame.lookAt(mid + view * dist, mid)
	cam.Focus = CFrame.new(mid) -- Studio's edit camera turns back to its Focus otherwise
end
-- Meshes come from Roblox and are fetched when needed, so no fixed timing: each asset waits until its meshes and
-- textures are in, then a magenta tab lights at the left edge of the view (outside the square that becomes the
-- preview) and the export script grabs the frame while it is lit.
local CP = game:GetService("ContentProvider")
local function ready(model)
	for _, d in model:GetDescendants() do
		for _, id in { d:IsA("MeshPart") and d.MeshId or "", d:IsA("MeshPart") and d.TextureID or "" } do
			if id ~= "" and CP:GetAssetFetchStatus(id) ~= Enum.AssetFetchStatus.Success then return false end
		end
	end
	return true
end
local tab = flash:Clone(); tab.Size = Vector3.new(0.4, 3, 0.05)
task.spawn(function()
	show(1); CP:PreloadAsync({ current }); task.wait(2) -- the first draw after setting up the stage is slow
	flash.CFrame = cam.CFrame * CFrame.new(0, 0, -5); flash.Parent = workspace
	task.wait(1)
	flash.Parent = nil
	task.wait(0.5)
	for i = 1, #items do
		show(i)
		CP:PreloadAsync({ current })
		local t = os.clock()
		while not ready(current) and os.clock() - t < 20 do task.wait(0.1) end
		task.wait(SETTLE)
		local h = 5 * math.tan(math.rad(cam.FieldOfView / 2))
		tab.CFrame = cam.CFrame * CFrame.new(-h * cam.ViewportSize.X / cam.ViewportSize.Y * 0.92, 0, -5)
		tab.Parent = workspace
		task.wait(0.5)
		tab.Parent = nil
		task.wait(0.25)
	end
	if current then current:Destroy() end
	print("PREVIEW_STAGE_DONE", #items)
end)
'''


def grab_previews(refs, out_dir):
    """Find the Studio viewport by its magenta flash, then grab each asset while Studio lights the magenta tab at the
    left edge of the view (it lights only once that asset's meshes have loaded)."""
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
    print('WAITING for the stager in Studio:', rel(WORK / 'stager.luau'), flush=True)
    deadline = time.time() + 900

    def magenta(img, step=4):
        a = np.asarray(img.convert('RGB'))[::step, ::step]
        return (a[..., 0] > 200) & (a[..., 2] > 200) & (a[..., 1] < 90)
    before = magenta(ImageGrab.grab(all_screens=True))  # pink already on screen (another window) is not the flash
    while True:
        mask = magenta(ImageGrab.grab(all_screens=True)) & ~before
        if mask.sum() > 20000:
            ys, xs = np.nonzero(mask)
            box = (xs.min() * 4 + 8, ys.min() * 4 + 8, xs.max() * 4 - 8, ys.max() * 4 - 8)
            break
        assert time.time() < deadline, 'no magenta flash from Studio'
        time.sleep(.05)
    w, h = box[2] - box[0], box[3] - box[1]
    side = min(w, h)
    crop = (box[0] + (w - side) // 2, box[1] + (h - side) // 2, box[0] + (w + side) // 2, box[1] + (h + side) // 2)
    strip = (box[0], box[1], crop[0], box[3])  # left of the preview square, where the tab lights
    print('FLASH', box, flush=True)

    def tab_lit():
        return magenta(ImageGrab.grab(bbox=None, all_screens=True).crop(strip), 2).sum() > 30
    time.sleep(1.2)  # the flash itself also covers the strip
    for i, ref in enumerate(refs, 1):
        t = time.time()
        while not tab_lit():
            assert time.time() - t < 60, ('Studio stopped before', ref)
            time.sleep(.03)
        # crop the whole-desktop grab ourselves: its pixels share the flash search's origin
        img = ImageGrab.grab(all_screens=True).crop(crop).convert('RGB').resize((360, 360), Image.LANCZOS)
        img.save(out_dir / (names[ref][0] + '.png'))
        print('PREVIEW', i, len(refs), names[ref][0], flush=True)
        while tab_lit():
            time.sleep(.03)


def source_sha(files):
    h = hashlib.sha256()
    for stem, f in sorted(files.items()):
        h.update(stem.encode() + b'\0' + hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


def main():
    files = {f.stem: f for f in sorted(SOURCE.glob('*.rbxm'))}
    assert files, SOURCE
    WORK.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(STAGE, ignore_errors=True)
    for p in [S_EXPORT, S_MODEL / 'previews']:
        p.mkdir(parents=True)
    every = sorted(names)
    pick = sorted({round(i * (len(every) - 1) / max(1, SAMPLE - 1)) for i in range(SAMPLE)}) if SAMPLE else []
    if PICK:  # --pick name,name: a trial on exactly these assets
        pick = sorted(i for i, r in enumerate(every) if names[r][0] in PICK)
        assert len(pick) == len(PICK), 'unknown name in --pick'
    refs = [every[i] for i in pick] if pick else every
    job = WORK / 'export_job.json'
    job.write_text(json.dumps({'place': str(PLACE), 'folder': FOLDER, 'leave_out': LEAVE_OUT, 'flip': FLIP,
                               'sources': {k: str(v) for k, v in files.items()},
                               'assets': {r: str(S_EXPORT / (names[r][0] + '.rbxm')) for r in refs}}), encoding='utf-8')
    (WORK / 'export.luau').write_text(EXPORT_LUAU, encoding='utf-8')
    r = subprocess.run([lune(), 'run', str(WORK / 'export.luau'), str(job)], capture_output=True, text=True, encoding='utf-8')
    assert r.returncode == 0, r.stdout + r.stderr
    result = json.loads(r.stdout.strip().splitlines()[-1])
    assert sorted(result['listed']) == every, ('Source entries changed; review the mapping first', sorted(set(result['listed']) ^ set(every)))
    stager = (STAGER_LUAU.replace('__PACK__', PACK).replace('__FOLDER__', FOLDER).replace('__SETTLE__', str(SETTLE))
              .replace('__PLAYER__', str(PLAYER)).replace('__COUNT__', str(len(every))).replace('__FLIP__', '{' + ', '.join(json.dumps(r) for r in FLIP) + '}').replace('__PICK__', '{' + ', '.join(str(i + 1) for i in pick) + '}')
              .replace('__LEAVE_OUT__', '{' + ', '.join(json.dumps(n) for n in LEAVE_OUT) + '}'))
    (WORK / 'stager.luau').write_text(stager, encoding='utf-8')
    if REUSE_PREVIEWS:
        published = json.loads(CATALOG.read_text(encoding='utf-8'))
        assert published['source_sha256'] == source_sha(files), 'source changed: grab new previews'
        for ref in refs:
            shutil.copyfile(MODEL / 'previews' / (names[ref][0] + '.png'), S_MODEL / 'previews' / (names[ref][0] + '.png'))
    else:
        grab_previews(refs, S_MODEL / 'previews')

    assets = []
    for ref in refs:
        name, chinese, category, keywords = names[ref]
        m = result['metrics'][ref]
        x, y, z = m['size']
        assets.append({'asset_id': f'{PACK}/{name}', 'name': name, 'display_name': chinese, 'keywords': keywords,
                       'category': category, 'source': rel(files[ref]),
                       'dimensions': [round(x, 3), round(z, 3), round(y, 3)], 'parts': m['parts'],
                       'output': rel(EXPORT / f'{name}.rbxm'), 'preview': rel(MODEL / 'previews' / f'{name}.png')})
    catalog = {'pack': PACK, 'kind': 'model', 'title': TITLE, 'source': rel(SOURCE), 'tool': rel(Path(__file__)),
               'source_sha256': source_sha(files),
               'usage': f'把 roblox/model/{PACK}/ 中的 .rbxm 拖进 Studio（或 插入 → 从文件插入），得到由普通 Part 拼成的 Model，颜色就在 Part 上，不需要上传任何东西。',
               'reference': 'block figure of the 5.719-stud reference player, in the Studio previews',
               'processing': {'scale': 1.0, 'units': 'Roblox studs, as in the source',
                              'format': 'one .rbxm per source file, written by Lune; parts unchanged except moved together so the bottom centre is at the origin, WorldPivot there'},
               'assets': assets}
    S_CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding='utf-8')

    cards = ''.join(f'<article data-search="{html.escape(" ".join([a["display_name"], a["name"]] + a["keywords"]))}"><img src="previews/{a["name"]}.png" loading="lazy">'
                    f'<h2>{html.escape(a["display_name"])}</h2><p>{a["name"]} · {a["category"]}</p><p>{html.escape("、".join(a["keywords"]))}</p>'
                    f'<p>{a["parts"]} 个部件 · ' + ' × '.join(f'{v:.2f}' for v in a['dimensions']) +
                    f'</p><a href="{Path(os.path.relpath(ROOT / a["output"], MODEL)).as_posix()}">RBXM</a><small>{a["asset_id"]}</small></article>' for a in assets)
    page = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Studs 积木模型</title>'
            '<style>body{font:16px system-ui;background:#eef2ee;color:#233b32;margin:28px}header{max-width:1000px;margin:0 auto 30px}input{padding:12px;width:90%;max-width:600px}'
            '.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:20px}article{background:white;padding:15px;border-radius:12px}img{width:100%;border-radius:8px}'
            'h2{font-size:20px}p,small{overflow-wrap:anywhere}small{display:block;font-size:11px;color:#65766c;margin-top:12px}a{color:#14684c}</style>'
            f'<header><h1>Studs 积木模型</h1><p>{len(assets)} 件 · 来源 source/model/Studs · 每件一个 .rbxm，用普通 Part 拼成 · 预览旁的白色方块人是 5.719 stud 的参考人物</p>'
            '<p>尺寸顺序：X / 深度 / 高度（stud）。</p><input id="search" placeholder="搜索中文名、关键词或英文名"></header><div class="grid">' + cards +
            '</div><script>document.getElementById("search").addEventListener("input",e=>{let q=e.target.value.toLowerCase();'
            'document.querySelectorAll("article").forEach(a=>a.hidden=!a.dataset.search.toLowerCase().includes(q))})</script></html>')
    (S_MODEL / 'index.html').write_text(page, encoding='utf-8')
    (S_EXPORT / 'readme.html').write_text(
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Studs 积木模型 · Roblox 导入说明</title>'
        '<style>body{margin:0;background:#f4f6f2;color:#18312e;font:16px/1.8 system-ui,"Microsoft YaHei",sans-serif}main{max-width:900px;margin:auto;padding:40px 30px}code{background:#edf2ed;padding:2px 5px;border-radius:4px}</style></head><body><main>'
        f'<h1>Studs 积木模型 · Roblox 导入说明</h1><p>本目录含 {len(assets)} 个 <code>.rbxm</code>，每个是一个用普通 Part 拼成的 Model（没有网格、贴图和脚本）。底部中心在原点，WorldPivot 也在那里，<code>PivotTo</code> 到地面上的一点就是落地摆放。资产清单见 <code>catalog/{PACK}.json</code>，预览见 <code>resource/model/{PACK}/index.html</code>。</p>'
        '<p>资源库只负责整理和查找，不上传。</p><h2>Studio 导入</h2><ol><li>把 .rbxm 拖进 Studio 视口，或用 插入 → 从文件插入。</li>'
        '<li>Part 都是 Anchored；按需要调整碰撞，或改 Part 颜色、招牌文字（SurfaceGui）。</li></ol></main></body></html>', encoding='utf-8')

    for a in assets:
        assert (S_EXPORT / f'{a["name"]}.rbxm').exists() and (S_MODEL / 'previews' / f'{a["name"]}.png').exists(), a['name']
    assert len(list(S_EXPORT.glob('*.rbxm'))) == len(assets) == len(refs)
    if STAGE_ONLY or SAMPLE or PICK:
        print('STAGE_ONLY', len(assets), 'assets', flush=True)
        return
    sys.path.insert(0, str(ROOT / 'tools'))
    from publish import publish
    publish(dirs=[(S_EXPORT, EXPORT), (S_MODEL, MODEL)], files=[(S_CATALOG, CATALOG)])
    import runpy
    runpy.run_path(str(ROOT / 'tools/build_browse.py'))['build']()
    print('EXPORT_COMPLETE', len(assets), 'assets', flush=True)


if __name__ == '__main__':
    main()
