"""Export script for the Pickaxe Pack BBB place (Roblox models). See pickaxe_pack.html.

python tools/model/parsers/pickaxe_pack.py [--stage-only | --sample N | --pick name,name]
Reads source/model/Pickaxe Pack BBB.rbxl (copied to tools/work/pickaxe_pack/pickaxe_pack.rbxl): its 100 pickaxes, each a
Model (one textured MeshPart) under Fantasy Pickaxes/, are the assets; each model's IconDisplay (a 2D icon board) is
left out. The meshes live on Roblox, so the models stay Roblox models: Lune (~/bin/lune/lune.exe, or LUNE) writes one
.rbxm per axe, and the previews are grabbed from a Studio window that has the working copy open and runs
tools/work/pickaxe_pack/stager.luau (written by this script; the script waits for its magenta flash). Writes
resource/model/pickaxe_pack/, roblox/model/pickaxe_pack/ and catalog/pickaxe_pack.json, built in tools/work/pickaxe_pack/stage/ and
published at once (tools/publish.py). --stage-only stops before publishing.
"""
import ctypes, hashlib, html, json, os, shutil, subprocess, sys, time, urllib.request
from pathlib import Path
import numpy as np
from PIL import Image, ImageGrab

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / 'source/model/Pickaxe Pack BBB.rbxl/Pickaxe Pack BBB.rbxl'
PACK = 'pickaxe_pack'
TITLE = 'Pickaxe Pack BBB'
FOLDER = 'Fantasy Pickaxes'  # under Workspace; the assets are the Models in it
LEAVE_OUT = ['IconDisplay']  # child names inside an asset that are not part of it (a 2D icon board)
# Each pickaxe's 2D icon (an ImageLabel on its IconDisplay board). The image lives on Roblox; it is fetched as a PNG
# (public thumbnail API, 420 px) and published beside the model as <name>_icon.png.
ICON = {'child': 'IconDisplay'}
# Authored facing the other way from the rest of the pack: turned 180 degrees about their centre (rbxm and preview)
FLIP = []
MODEL = ROOT / 'resource/model' / PACK
EXPORT = ROOT / 'roblox/model' / PACK
CATALOG = ROOT / 'catalog' / f'{PACK}.json'
WORK = ROOT / 'tools/work' / PACK
PLACE = WORK / f'{PACK}.rbxl'  # the copy Studio opens; the source is never opened or saved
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

RARITY = {'Common': ('普通', 'common'), 'Uncommon': ('优秀', 'uncommon'), 'Rare': ('稀有', 'rare'), 'Epic': ('史诗', 'epic'),
          'Legendary': ('传说', 'legendary'), 'Secret': ('秘密', 'secret')}
# Model (under FOLDER) -> Chinese name; English name, category and keywords follow from it. Names never change once published.
zh = {
 'Common Bronze Ridge Pick Pickaxe': '青铜岭镐',
 'Common Claybank Stonepick Pickaxe': '黏土岸石镐',
 'Common Coalfield Breaker Pickaxe': '煤田破碎镐',
 'Common Coppervein Prospector Pickaxe': '铜脉勘探镐',
 'Common Deepmine Crosspick Pickaxe': '深矿十字镐',
 'Common Flint Tooth Pick Pickaxe': '燧齿镐',
 'Common Frontier Hookpick Pickaxe': '边境钩镐',
 'Common Iron Truss Pick Pickaxe': '铁桁镐',
 'Common Narrowshaft Delver Pickaxe': '窄井探掘镐',
 'Common Old Oak Tunnelpick Pickaxe': '老橡木隧道镐',
 'Common Orehand Stubpick Pickaxe': '矿手短镐',
 'Common Quarry Steel Wedge Pickaxe': '采石钢楔镐',
 'Common Ridgewalker Steel Pick Pickaxe': '行岭钢镐',
 'Common Riveted Iron Delver Pickaxe': '铆铁探掘镐',
 'Common Roughhewn Granite Pick Pickaxe': '粗凿花岗镐',
 'Common Saltpan Longpick Pickaxe': '盐田长镐',
 'Common Slate Seam Pick Pickaxe': '板岩缝镐',
 'Common Splitstone Handpick Pickaxe': '裂石手镐',
 'Epic Astral Wingspire Pickaxe': '星界翼尖镐',
 'Epic Aurora Crystal Crown Pickaxe': '极光水晶冠镐',
 'Epic Dreadwyrm Jawbreaker Pickaxe': '恐龙碎颚镐',
 'Epic Eclipse Orbitbreaker Pickaxe': '日蚀破轨镐',
 'Epic Gravekeeper Bonepick Pickaxe': '守墓人骨镐',
 'Epic Hydra Venomfang Pickaxe': '九头蛇毒牙镐',
 'Epic Infernal Triplefang Pickaxe': '炼狱三牙镐',
 'Epic Kraken Shellreaver Pickaxe': '海妖碎壳镐',
 'Epic Magma Breaker Pickaxe': '熔岩破碎镐',
 'Epic Nightshade Crescent Pickaxe': '夜影月牙镐',
 'Epic Phoenix Emberwing Pickaxe': '凤凰烬翼镐',
 'Epic Prismatic Hexweaver Pickaxe': '棱彩咒织镐',
 'Epic Royal Diamond Talon Pickaxe': '皇家钻石爪镐',
 'Epic Sanguine Cathedral Pick Pickaxe': '血色圣堂镐',
 'Epic Sunken Relic Pick Pickaxe': '沉没遗物镐',
 'Epic Thunderbird Excavator Pickaxe': '雷鸟挖掘镐',
 'Epic Volcanic Riftbreaker Pickaxe': '火山裂隙镐',
 'Epic Worldroot Crystal Pick Pickaxe': '世界根水晶镐',
 'Legendary Amethyst Archon Lattice Pickaxe': '紫晶执政晶格镐',
 'Legendary Ancient Titan Excavator Pickaxe': '远古泰坦挖掘镐',
 'Legendary Arcane Grand Orrery Pickaxe': '奥术天体仪镐',
 'Legendary Celestial Starforge Pickaxe': '天界星铸镐',
 'Legendary Crimson Bloodmoon Pick Pickaxe': '赤红血月镐',
 'Legendary Diamond Regent Talon Pickaxe': '钻石摄政爪镐',
 'Legendary Drag...mperor Worldpick Pickaxe': '龙帝世界镐',
 'Legendary Frost Sovereign Crown Pickaxe': '冰霜君主冠镐',
 'Legendary Leviathan Trenchbreaker Pickaxe': '利维坦破渊镐',
 'Legendary Necromancer Spinepick Pickaxe': '死灵法师脊骨镐',
 'Legendary Obsidian Sun Crucible Pickaxe': '黑曜太阳熔炉镐',
 'Legendary Pharaohs Gilded Scarab Pickaxe': '法老鎏金圣甲虫镐',
 'Legendary Sacred Worldtree Pick Pickaxe': '神圣世界树镐',
 'Legendary Solstice Seraph Pick Pickaxe': '至日炽天使镐',
 'Legendary Tempest God Forkpick Pickaxe': '风暴之神叉镐',
 'Legendary Void Kings Fracture Pickaxe': '虚空之王裂隙镐',
 'Rare Amethyst Prismhook Pickaxe': '紫晶棱钩镐',
 'Rare Ancient Jade Mechanism Pickaxe': '远古翡翠机关镐',
 'Rare Bloodstone Quarrylord Pickaxe': '血石采石王镐',
 'Rare Cobalt Arcane Pick Pickaxe': '钴蓝奥术镐',
 'Rare Dragonhide Talon Pickaxe': '龙皮爪镐',
 'Rare Fossil Drake Pick Pickaxe': '化石飞龙镐',
 'Rare Frost Crystal Pickaxe': '霜晶镐',
 'Rare Gilded Monarch Pick Pickaxe': '鎏金君王镐',
 'Rare Glacier Ribcage Pick Pickaxe': '冰川肋骨镐',
 'Rare Moonstone Crescent Pickaxe': '月光石月牙镐',
 'Rare Ruby Geode Splitter Pickaxe': '红宝石晶洞裂镐',
 'Rare Sand Wyrm Pick Pickaxe': '沙龙镐',
 'Rare Shadow Serpent Pick Pickaxe': '暗影巨蛇镐',
 'Rare Stormglass Forkpick Pickaxe': '风暴玻璃叉镐',
 'Rare Sun Temple Pick Pickaxe': '太阳神殿镐',
 'Rare Tidal Shellpiercer Pickaxe': '潮汐穿壳镐',
 'Rare Venomthorn Splitter Pickaxe': '毒刺裂镐',
 'Rare Verdant Stag Pick Pickaxe': '翠绿雄鹿镐',
 'Secret Abyssal Thronebreaker Pickaxe': '深渊碎王座镐',
 'Secret Chronicle of Ruin Pickaxe': '毁灭编年镐',
 'Secret Cosmic Event Horizon Pickaxe': '宇宙视界镐',
 'Secret Demon Kings Soulforge Pickaxe': '魔王魂铸镐',
 'Secret Genesis Crystal Engine Pickaxe': '创世水晶引擎镐',
 'Secret Heart of the First Flame Pickaxe': '初火之心镐',
 'Secret Heavens Final Verdict Pickaxe': '天堂终裁镐',
 'Secret Ouroboros Worldpiercer Pickaxe': '衔尾蛇穿世镐',
 'Secret Singularity Rift Crown Pickaxe': '奇点裂隙冠镐',
 'Secret Void Titan Pickaxe': '虚空泰坦镐',
 'Secret Winter Eternity Requiem Pickaxe': '永冬安魂镐',
 'Secret Worldroot Primeval Heart Pickaxe': '世界根太古之心镐',
 'Uncommon Amber Quarry Pick Pickaxe': '琥珀采石镐',
 'Uncommon Ancient Bronze Pick Pickaxe': '远古青铜镐',
 'Uncommon Bonehook Delver Pickaxe': '骨钩探掘镐',
 'Uncommon Brambled Iron Pick Pickaxe': '荆棘铁镐',
 'Uncommon Cinderclaw Prospector Pickaxe': '烬爪勘探镐',
 'Uncommon Copper Coil Excavator Pickaxe': '铜卷挖掘镐',
 'Uncommon Dune Scorpion Pick Pickaxe': '沙丘蝎镐',
 'Uncommon Duskglass Hookpick Pickaxe': '暮光玻璃钩镐',
 'Uncommon Embercoal Pick Pickaxe': '烬煤镐',
 'Uncommon Frosted Ridge Pick Pickaxe': '霜岭镐',
 'Uncommon Ironbound Miner Pickaxe': '铁箍矿工镐',
 'Uncommon Jade Hollow Pick Pickaxe': '翡翠空谷镐',
 'Uncommon Moonlit Silver Pick Pickaxe': '月光银镐',
 'Uncommon Mossbound Rootpick Pickaxe': '苔缚根镐',
 'Uncommon Royal Surveyor Pick Pickaxe': '皇家测绘镐',
 'Uncommon Seafarer Coral Pick Pickaxe': '航海珊瑚镐',
 'Uncommon Thunderplate Pick Pickaxe': '雷板镐',
 'Uncommon Viper Fang Pick Pickaxe': '蝰蛇牙镐',
}
names = {}
for ref, chinese in zh.items():
    rarity, rest = ref.split(' ', 1)
    rzh, ren = RARITY[rarity]
    english = rest.removesuffix(' Pickaxe').replace('...', ' ').lower()
    english = '_'.join(w for w in english.replace("'", '').split())
    english = english.replace('drag_mperor', 'dragon_emperor')  # the source name is cut to "Drag...mperor"
    names[ref] = (f'{ren}_{english}', f'{chinese}（{rzh}）', 'Prop/Tool',
                  ['镐子', '十字镐', '挖矿', '采矿', '工具', rzh, f'{rzh}工具'])
assert len({n[0] for n in names.values()}) == len(names), 'Duplicate names'
assert all(len(n[3]) >= 3 for n in names.values()), 'At least 3 keywords per asset'


def rel(p):
    return Path(p).relative_to(ROOT).as_posix()


def lune():
    for c in (os.environ.get('LUNE'), str(Path.home() / 'bin/lune/lune.exe'), shutil.which('lune')):
        if c and Path(c).exists():
            return c
    sys.exit('FAILED: Lune not found (set LUNE or put lune on PATH)')


# Lune: write each asset as its own .rbxm (without LEAVE_OUT children) and measure it from its parts' boxes.
EXPORT_LUAU = r'''
local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")
local Vector3 = roblox.Vector3
local job = serde.decode("json", fs.readFile(process.args[1]))
local game = roblox.deserializePlace(fs.readFile(job.place))
local root = game:GetService("Workspace")
for _, n in string.split(job.folder, "/") do root = root:FindFirstChild(n) end
assert(root, "folder not found: " .. job.folder)
local found, metrics = {}, {}
local function walk(node, path)
	for _, c in node:GetChildren() do
		local ref = path == "" and c.Name or path .. "/" .. c.Name
		if c.ClassName == "Folder" then walk(c, ref) else
			assert(not found[ref], "two assets at " .. ref)
			found[ref] = c
		end
	end
end
walk(root, "")
local listed = {}
for ref in found do table.insert(listed, ref) end
table.sort(listed)
for ref, out in job.assets do
	local inst = found[ref]
	assert(inst, "missing in place: " .. ref)
	local copy = inst:Clone()
	for _, name in job.leave_out do
		local x = copy:FindFirstChild(name)
		if x then x.Parent = nil end
	end
	if table.find(job.flip, ref) then
		local a, b = nil, nil
		for _, d in copy:GetDescendants() do
			if d:IsA("BasePart") then
				local p = d.CFrame.Position
				a = a and Vector3.new(math.min(a.X, p.X), math.min(a.Y, p.Y), math.min(a.Z, p.Z)) or p
				b = b and Vector3.new(math.max(b.X, p.X), math.max(b.Y, p.Y), math.max(b.Z, p.Z)) or p
			end
		end
		local c = (a + b) / 2
		local turn = roblox.CFrame.new(c) * roblox.CFrame.Angles(0, math.pi, 0) * roblox.CFrame.new(-c)
		for _, d in copy:GetDescendants() do
			if d:IsA("BasePart") then d.CFrame = turn * d.CFrame end
		end
		pcall(function() copy.WorldPivot = turn * copy.WorldPivot end)
	end
	local lo, hi, parts = nil, nil, 0
	for _, d in copy:GetDescendants() do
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
	assert(parts > 0, "no parts in " .. ref)
	fs.writeFile(out, roblox.serializeModel({ copy }))
	-- the asset's icon: a board in a separate folder (icon.folder + ref + icon.suffix) or a child of the asset
	local board = inst
	if job.icon.folder then
		board = game:GetService("Workspace")
		for _, n in string.split(job.icon.folder .. "/" .. ref .. job.icon.suffix, "/") do board = board and board:FindFirstChild(n) end
	else
		board = inst:FindFirstChild(job.icon.child)
	end
	assert(board, "no icon board for " .. ref)
	local icon
	for _, d in board:GetDescendants() do
		if d.ClassName == "ImageLabel" then icon = string.match(tostring(d.ImageContent), "rbxassetid://(%d+)") end
	end
	assert(icon, "no icon image for " .. ref)
	metrics[ref] = { size = { hi.X - lo.X, hi.Y - lo.Y, hi.Z - lo.Z }, parts = parts, icon = icon }
end
print(serde.encode("json", { listed = listed, metrics = metrics }))
'''

# Studio: show each asset with a block figure of the reference player's height, one per SLOT, after a magenta flash.
STAGER_LUAU = r'''-- Paste into the command bar of the Studio window that has tools/work/__PACK__/__PACK__.rbxl open (never save it).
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


def fetch_icons(ids):
    """PNG of each Roblox image id, through the public thumbnail API (420 px), cached in tools/work/<pack>/icons/."""
    cache = WORK / 'icons'
    cache.mkdir(exist_ok=True)
    todo = sorted({i for i in ids if not (cache / f'{i}.png').exists()})
    for k in range(0, len(todo), 30):  # bigger batches get server errors
        batch = todo[k:k + 30]
        for attempt in range(30):
            url = ('https://thumbnails.roblox.com/v1/assets?assetIds=' + ','.join(batch) +
                   '&returnPolicy=PlaceHolder&size=420x420&format=Png&isCircular=false')
            try:
                data = json.loads(urllib.request.urlopen(url, timeout=30).read())['data']
            except OSError as e:  # transient server errors and rate limits: wait and ask again
                print('ICONS retry', e, flush=True)
                time.sleep(3)
                continue
            if all(d['state'] == 'Completed' for d in data):
                break
            time.sleep(2)  # thumbnails not made yet come back Pending
        assert all(d['state'] == 'Completed' for d in data), [d for d in data if d['state'] != 'Completed'][:3]
        for d in data:
            (cache / f"{d['targetId']}.png").write_bytes(urllib.request.urlopen(d['imageUrl'], timeout=30).read())
        print('ICONS', min(k + 30, len(todo)), len(todo), flush=True)
    return {i: cache / f'{i}.png' for i in ids}


def main():
    assert SOURCE.exists(), SOURCE
    WORK.mkdir(parents=True, exist_ok=True)
    if not PLACE.exists() or PLACE.read_bytes() != SOURCE.read_bytes():
        shutil.copyfile(SOURCE, PLACE)  # Studio must reopen the fresh copy before the stager runs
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
    job.write_text(json.dumps({'place': str(PLACE), 'folder': FOLDER, 'leave_out': LEAVE_OUT, 'flip': FLIP, 'icon': ICON,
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
        assert published['source_sha256'] == hashlib.sha256(SOURCE.read_bytes()).hexdigest(), 'source changed: grab new previews'
        for ref in refs:
            shutil.copyfile(MODEL / 'previews' / (names[ref][0] + '.png'), S_MODEL / 'previews' / (names[ref][0] + '.png'))
    else:
        grab_previews(refs, S_MODEL / 'previews')
    icons = fetch_icons([result['metrics'][r]['icon'] for r in refs])
    for ref in refs:
        shutil.copyfile(icons[result['metrics'][ref]['icon']], S_EXPORT / (names[ref][0] + '_icon.png'))

    assets = []
    for ref in refs:
        name, chinese, category, keywords = names[ref]
        m = result['metrics'][ref]
        x, y, z = m['size']
        assets.append({'asset_id': f'{PACK}/{name}', 'name': name, 'display_name': chinese, 'keywords': keywords,
                       'category': category, 'source': f'{rel(SOURCE)}#Workspace/{FOLDER}/{ref}',
                       'dimensions': [round(x, 3), round(z, 3), round(y, 3)], 'parts': m['parts'],
                       'output': rel(EXPORT / f'{name}.rbxm'), 'preview': rel(MODEL / 'previews' / f'{name}.png'),
                       'icon': rel(EXPORT / f'{name}_icon.png'), 'icon_source': f'rbxassetid://{m["icon"]}'})
    catalog = {'pack': PACK, 'kind': 'model', 'title': TITLE, 'source': rel(SOURCE), 'tool': rel(Path(__file__)),
               'source_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
               'usage': f'把 roblox/model/{PACK}/ 中的 .rbxm 拖进 Studio（或 插入 → 从文件插入），得到原样的 Model；网格和颜色已在 Roblox 上。',
               'reference': 'block figure of the 5.719-stud reference player, in the Studio previews',
               'processing': {'scale': 1.0, 'units': 'Roblox studs, as in the source place',
                              'format': 'one .rbxm per model, written from the place file by Lune; models unchanged',
                              'left_out': 'IconDisplay in each model (2D icon board)'},
               'assets': assets}
    S_CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding='utf-8')

    cards = ''.join(f'<article data-search="{html.escape(" ".join([a["display_name"], a["name"]] + a["keywords"]))}"><img src="previews/{a["name"]}.png" loading="lazy">'
                    f'<h2>{html.escape(a["display_name"])}</h2><p>{a["name"]} · {a["category"]}</p><p>{html.escape("、".join(a["keywords"]))}</p>'
                    f'<p>{a["parts"]} 个部件 · ' + ' × '.join(f'{v:.2f}' for v in a['dimensions']) +
                    f'</p><img class="icon" src="{Path(os.path.relpath(ROOT / a["icon"], MODEL)).as_posix()}" alt="图标"><a href="{Path(os.path.relpath(ROOT / a["output"], MODEL)).as_posix()}">RBXM</a> · <a href="{Path(os.path.relpath(ROOT / a["icon"], MODEL)).as_posix()}">图标 PNG</a><small>{a["asset_id"]}</small></article>' for a in assets)
    page = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>镐子素材库</title>'
            '<style>body{font:16px system-ui;background:#eef2ee;color:#233b32;margin:28px}header{max-width:1000px;margin:0 auto 30px}input{padding:12px;width:90%;max-width:600px}'
            '.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:20px}article{background:white;padding:15px;border-radius:12px}img{width:100%;border-radius:8px}img.icon{width:72px;height:72px;display:block;margin:6px 0;background:#e3e8e3}'
            'h2{font-size:20px}p,small{overflow-wrap:anywhere}small{display:block;font-size:11px;color:#65766c;margin-top:12px}a{color:#14684c}</style>'
            f'<header><h1>镐子素材库</h1><p>{len(assets)} 件 · 来源 Pickaxe Pack BBB（Roblox place）· 每件一个 .rbxm，Roblox 原生模型 · 预览旁的白色方块人是 5.719 stud 的参考人物</p>'
            '<p>尺寸顺序：X / 深度 / 高度（stud）。</p><input id="search" placeholder="搜索中文名、关键词或英文名"></header><div class="grid">' + cards +
            '</div><script>document.getElementById("search").addEventListener("input",e=>{let q=e.target.value.toLowerCase();'
            'document.querySelectorAll("article").forEach(a=>a.hidden=!a.dataset.search.toLowerCase().includes(q))})</script></html>')
    (S_MODEL / 'index.html').write_text(page, encoding='utf-8')
    (S_EXPORT / 'readme.html').write_text(
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>镐子 · Roblox 导入说明</title>'
        '<style>body{margin:0;background:#f4f6f2;color:#18312e;font:16px/1.8 system-ui,"Microsoft YaHei",sans-serif}main{max-width:900px;margin:auto;padding:40px 30px}code{background:#edf2ed;padding:2px 5px;border-radius:4px}</style></head><body><main>'
        f'<h1>镐子 · Roblox 导入说明</h1><p>本目录含 {len(assets)} 个 <code>.rbxm</code>和同名的 <code>&lt;名字&gt;_icon.png</code> 图标（游戏里的物品图标，与模型按名字配对；从源 place 里的图标图片下载，420×420），每个 .rbxm 是源 place 里的一个原样 Model（一个带贴图的 MeshPart）。资产清单见 <code>catalog/{PACK}.json</code>，预览见 <code>resource/model/{PACK}/index.html</code>。</p>'
        '<p>资源库只负责整理和查找，不上传。上传和 ID 管理由游戏工程负责。</p><h2>Studio 导入</h2><ol><li>把 .rbxm 拖进 Studio 视口，或用 插入 → 从文件插入。</li>'
        '<li>网格已在 Roblox 上，不需要再导入网格；按需要设置 Anchored、碰撞和 PrimaryPart。</li><li>物品图标：把同名的 <code>&lt;名字&gt;_icon.png</code> 和模型一起复制到游戏工程上传，按名字配对。catalog 里的 <code>icon_source</code> 是作者原图的 ID，只用来追溯来源，游戏里不要直接引用（作者下架就会失效）。</li></ol></main></body></html>', encoding='utf-8')

    for a in assets:
        assert (S_EXPORT / f'{a["name"]}.rbxm').exists() and (S_MODEL / 'previews' / f'{a["name"]}.png').exists(), a['name']
    assert len(list(S_EXPORT.glob('*.rbxm'))) == len(assets) == len(refs) == len(list(S_EXPORT.glob('*_icon.png')))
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
