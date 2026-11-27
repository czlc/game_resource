"""Export script for the Training Animation Pack (R15 KeyframeSequences). See training_anims.html.

python tools/animation/parsers/training_anims.py [--stage-only | --pick name,name | --reuse-previews]
Reads source/animation/r15/Training Pack.rbxm: a Folder of 17 R15 KeyframeSequences (fitness moves, some with an idle
pose between reps) a _WeaponBindings note, a .README script (licence) and an RA_ProvenanceManifest record, which are left out. Every attribute on the sequences and their Poses
(the author's RA_*, Retargeted* and RetargetV2* bookkeeping) is taken off, and each sequence is brought to the library's
animation rules (conventions.html §4.3): it is named after its asset, its held-item joints are renamed to held slots
(RightHeld, LeftHeld) and their channel is zeroed at its first keyframe; body keyframes are unchanged. Lune (~/bin/lune/lune.exe, or LUNE) writes
one .rbxm per sequence; the animated previews are grabbed from a Studio window that has tools/work/training_anims/
training_anims.rbxl open (a place this script builds with the pack in ReplicatedStorage) and runs
tools/work/training_anims/stager.luau (written by this script; the script waits for its magenta flash). Writes
resource/animation/training_anims/, roblox/animation/training_anims/ and catalog/training_anims.json, built in
tools/work/training_anims/stage/ and published at once (tools/publish.py). --stage-only and --pick build the stage
only (a trial), --pick on the named animations.
"""
import ctypes, hashlib, html, json, math, os, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageGrab

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / 'source/animation/r15/Training Pack.rbxm'
PACK = 'training_anims'
TITLE = 'Training Animation Pack (R15)'
FOLDER = 'Training Animation Pack (R15)'  # the root Folder of the rbxm; the assets are its KeyframeSequences
# not animations: the author's held-item setup note, readme script (licence below) and pack-level provenance record
LEAVE_OUT = ['_WeaponBindings', '.README', 'RA_ProvenanceManifest']
MODEL = ROOT / 'resource/animation' / PACK
EXPORT = ROOT / 'roblox/animation' / PACK
CATALOG = ROOT / 'catalog' / f'{PACK}.json'
WORK = ROOT / 'tools/work' / PACK
PLACE = WORK / f'{PACK}.rbxl'  # built from the source rbxm; Studio opens this, never the source
STAGE = WORK / 'stage'
S_MODEL, S_EXPORT, S_CATALOG = STAGE / 'resource', STAGE / 'roblox', STAGE / 'catalog.json'
FPS = 15  # preview frame rate
MIN_LOOP = 1.0  # a preview shorter than this repeats the animation until it is at least this long
SIZE = 320  # preview side, px
STAGE_ONLY = '--stage-only' in sys.argv
REUSE_PREVIEWS = '--reuse-previews' in sys.argv
PICK = sys.argv[sys.argv.index('--pick') + 1].split(',') if '--pick' in sys.argv else []
TRIAL = STAGE_ONLY or PICK  # build the stage only, publish nothing

# Joints that are not R15 body joints drive held items ("Held", not Prop: see conventions.html §4.3). Each is renamed to a held slot (conventions.html §4.3): source joint
# -> (slot, the limb it must hang from, what the item is). Any other non-body joint stops the export.
HELD = {'Cylinder': ('RightHeld', 'RightHand', '杠铃'), 'Weight': ('RightHeld', 'RightHand', '负重物'),
         'Left': ('LeftHeld', 'LeftHand', '跳绳左手柄'), 'Right': ('RightHeld', 'RightHand', '跳绳右手柄')}
SLOTS = {'RightHeld': 'RightHand', 'LeftHeld': 'LeftHand'}  # the slot table of conventions.html §4.3
assert all(SLOTS[slot] == limb for slot, limb, _ in HELD.values())
ROOT_MOTION = 1.0  # studs: the LowerTorso travelling further than this during the animation is root motion (a pose
                  # held away from the root, such as lying down, is not)
R15 = {'HumanoidRootPart', 'LowerTorso', 'UpperTorso', 'Head', 'LeftUpperArm', 'LeftLowerArm', 'LeftHand',
       'RightUpperArm', 'RightLowerArm', 'RightHand', 'LeftUpperLeg', 'LeftLowerLeg', 'LeftFoot', 'RightUpperLeg',
       'RightLowerLeg', 'RightFoot'}
FIT = ['健身', '训练', '锻炼', '运动']
# KeyframeSequence -> (name, Chinese name, category, keywords). Names never change once published.
names = {
 'Barbell Squat Idle_KeyframeSequence': ('barbell_squat_idle', '杠铃深蹲·待机', 'Animation/Training', FIT + ['杠铃', '深蹲', '举重', '待机', '力量']),
 'Barbell Squat_KeyframeSequence': ('barbell_squat', '杠铃深蹲', 'Animation/Training', FIT + ['杠铃', '深蹲', '举重', '腿部', '力量']),
 'Benchpress Idle_KeyframeSequence': ('bench_press_idle', '卧推·待机', 'Animation/Training', FIT + ['卧推', '杠铃', '举重', '躺', '待机', '力量']),
 'Benchpress_KeyframeSequence': ('bench_press', '卧推', 'Animation/Training', FIT + ['卧推', '杠铃', '举重', '躺', '胸肌', '力量']),
 'Durability Training_KeyframeSequence': ('durability_training', '耐力训练姿势（倒立）', 'Animation/Training', FIT + ['耐力', '倒立', '静止姿势', '姿势']),
 'Handstand Pushup_KeyframeSequence': ('handstand_pushup', '倒立俯卧撑', 'Animation/Training', FIT + ['倒立', '俯卧撑', '手臂', '力量']),
 'Jumping Jacks_KeyframeSequence': ('jumping_jacks', '开合跳', 'Animation/Training', FIT + ['开合跳', '跳跃', '热身', '有氧']),
 'Jumping Rope_KeyframeSequence': ('jumping_rope', '跳绳', 'Animation/Training', FIT + ['跳绳', '跳跃', '有氧', '热身']),
 'One Hand Pushups_KeyframeSequence': ('one_hand_pushup', '单手俯卧撑', 'Animation/Training', FIT + ['单手', '俯卧撑', '手臂', '力量']),
 'Pullup Idle_KeyframeSequence': ('pullup_idle', '引体向上·待机', 'Animation/Training', FIT + ['引体向上', '单杠', '悬挂', '待机', '力量']),
 'Pullup_KeyframeSequence': ('pullup', '引体向上', 'Animation/Training', FIT + ['引体向上', '单杠', '悬挂', '背部', '力量']),
 'Pushup Loop_KeyframeSequence': ('pushup_hold', '俯卧撑姿势', 'Animation/Training', FIT + ['俯卧撑', '静止姿势', '姿势', '平板支撑']),
 'Pushup_KeyframeSequence': ('pushup', '俯卧撑', 'Animation/Training', FIT + ['俯卧撑', '手臂', '胸肌', '力量']),
 'Situp_KeyframeSequence': ('situp', '仰卧起坐', 'Animation/Training', FIT + ['仰卧起坐', '腹肌', '躺', '核心']),
 'Squat_KeyframeSequence': ('squat', '深蹲', 'Animation/Training', FIT + ['深蹲', '徒手', '腿部', '力量']),
 'Weight Twist Idle_KeyframeSequence': ('weight_twist_idle', '负重转体·待机', 'Animation/Training', FIT + ['负重', '转体', '腹肌', '待机', '核心']),
 'Weight Twist_KeyframeSequence': ('weight_twist', '负重转体', 'Animation/Training', FIT + ['负重', '转体', '腹肌', '核心']),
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


# Lune: build the Studio place (the pack under ReplicatedStorage), and write each sequence as its own .rbxm with every
# attribute removed, read back to check; report what each sequence holds.
EXPORT_LUAU = r'''
local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")
local job = serde.decode("json", fs.readFile(process.args[1]))
local roots = roblox.deserializeModel(fs.readFile(job.source))
assert(#roots == 1 and roots[1].Name == job.folder, "expected one root named " .. job.folder)
local root = roots[1]
if job.place then
	local game = roblox.Instance.new("DataModel")
	root:Clone().Parent = game:GetService("ReplicatedStorage")
	fs.writeFile(job.place, roblox.serializePlace(game))
end
local listed, found = {}, {}
for _, c in root:GetChildren() do
	if not table.find(job.leave_out, c.Name) then
		assert(c.ClassName == "KeyframeSequence", "not a KeyframeSequence: " .. c.Name)
		assert(not found[c.Name], "two sequences named " .. c.Name)
		found[c.Name] = c
		table.insert(listed, c.Name)
	end
end
table.sort(listed)
local function attributes(inst)
	local n = 0
	for _, d in { inst, table.unpack(inst:GetDescendants()) } do
		for _ in d:GetAttributes() do n += 1 end
	end
	return n
end
-- every body pose of a sequence (time, parent, name, CFrame, easing, weight): must come out exactly as it went in
local function bodySignature(kfs)
	local out = {}
	for _, k in kfs:GetChildren() do
		if k.ClassName == "Keyframe" then
			for _, p in k:GetDescendants() do
				if p:IsA("Pose") and job.body[p.Name] then
					table.insert(out, string.format("%.5f|%s|%s|%s|%s|%s|%s", k.Time, p.Parent.Name, p.Name, tostring(p.CFrame),
						p.EasingStyle.Name, p.EasingDirection.Name, tostring(p.Weight)))
				end
			end
		end
	end
	table.sort(out)
	return table.concat(out, "\n")
end
local metrics = {}
for ref, a in job.assets do
	local kfs = found[ref]
	assert(kfs, "missing in source: " .. ref)
	local copy = kfs:Clone()
	local before = attributes(copy)
	for _, d in { copy, table.unpack(copy:GetDescendants()) } do
		for k in d:GetAttributes() do d:SetAttribute(k, nil) end
	end
	copy.Name = a.name
	local keyframes = {}
	for _, k in copy:GetChildren() do
		if k.ClassName == "Keyframe" then table.insert(keyframes, k) end
	end
	table.sort(keyframes, function(x, y) return x.Time < y.Time end)
	-- held-item joints: rename to their slot and zero the channel at its first keyframe (T' = first^-1 * T), so that how a
	-- item is held depends on the item alone; the poses keep their motion relative to that first keyframe
	local first, held, slotOf = {}, {}, {}
	local length, markers, lo, hi = 0, {}, nil, nil
	for _, k in keyframes do
		length = math.max(length, k.Time)
		for _, p in k:GetDescendants() do
			if p.ClassName == "KeyframeMarker" then markers[p.Name] = true end
			if p:IsA("Pose") and not job.body[p.Name] then
				local map = job.held[p.Name]
				assert(map, ref .. ": joint " .. p.Name .. " is neither an R15 body part nor a known held item: add it first")
				assert(p.Parent.Name == map.limb, ref .. ": " .. p.Name .. " hangs from " .. p.Parent.Name .. ", not " .. map.limb)
				assert(not slotOf[map.slot] or slotOf[map.slot] == p.Name, ref .. ": two held items in slot " .. map.slot)
				slotOf[map.slot] = p.Name
				for _, q in p.Parent:GetChildren() do
					assert(q == p or q.Name ~= map.slot, ref .. ": " .. map.limb .. " already has a pose named " .. map.slot)
				end
				first[p.Name] = first[p.Name] or p.CFrame
				local e = held[p.Name] or { slot = map.slot, limb = map.limb, keys = 0, distinct = {} }
				e.keys += 1; e.distinct[tostring(p.CFrame)] = true
				held[p.Name] = e
				p.CFrame = first[p.Name]:Inverse() * p.CFrame
				p.Name = map.slot
			end
			if p:IsA("Pose") and p.Name == "LowerTorso" and p.Parent.Name == "HumanoidRootPart" then
				local q = p.CFrame.Position
				lo = lo and lo:Min(q) or q
				hi = hi and hi:Max(q) or q
			end
		end
	end
	fs.writeFile(a.out, roblox.serializeModel({ copy }))
	local back = roblox.deserializeModel(fs.readFile(a.out))
	assert(#back == 1 and attributes(back[1]) == 0, "attributes left in " .. a.out)
	assert(back[1].Name == a.name, "name not kept in " .. a.out)
	assert(bodySignature(back[1]) == bodySignature(kfs), "body keyframes changed in " .. a.out)
	local pl, ml = {}, {}
	for j, e in held do
		local n = 0
		for _ in e.distinct do n += 1 end
		table.insert(pl, { source_joint = j, slot = e.slot, limb = e.limb, animated = n > 1, keyframes = e.keys,
			zeroed_offset = { first[j].Position.X, first[j].Position.Y, first[j].Position.Z } })
	end
	for m in markers do table.insert(ml, m) end
	table.sort(pl, function(x, y) return x.slot < y.slot end); table.sort(ml)
	metrics[ref] = { length = length, keyframes = #keyframes, loop = copy.Loop, priority = copy.Priority.Name,
		held = pl, markers = ml, attributes_removed = before, root_travel = lo and (hi - lo).Magnitude or 0 }
end
print(serde.encode("json", { listed = listed, metrics = metrics }))
'''

# Studio: an R15 figure plays each sequence frame by frame (Animator:StepAnimations, which works in edit mode), one
# camera per animation that fits every frame. A magenta tab at the left edge of the view says which frame is drawn: frame k
# (counted through all animations) puts it in slot k mod 3 (top, middle, bottom), so a frame the export script missed
# shows as a skipped slot instead of a shorter preview (Studio draws only ~15 times a second when not in focus).
STAGER_LUAU = r'''-- Paste into the command bar of the Studio window that has tools/work/__PACK__/__PACK__.rbxl open (never save it).
-- __PACK__.py waits for the magenta flash, then grabs each frame when the magenta tab at the left moves to the next slot.
local JOBS = __JOBS__ -- { sequence name, { frame times } } in grab order
local HOLD = 0.25
local root = game:GetService("ReplicatedStorage"):FindFirstChild("__FOLDER__")
assert(root, "pack not in ReplicatedStorage: reopen the place this script built")
if workspace:FindFirstChild("_PreviewStage") then workspace._PreviewStage:Destroy() end
local L = game:GetService("Lighting")
for _, e in L:GetChildren() do if e:IsA("PostEffect") or e:IsA("Atmosphere") then e:Destroy() end end
L.ClockTime, L.Brightness, L.Ambient, L.OutdoorAmbient = 14, 2.5, Color3.fromRGB(150, 150, 150), Color3.fromRGB(150, 150, 150)
L.GlobalShadows = true
L.EnvironmentDiffuseScale, L.EnvironmentSpecularScale = 0, 0
local stage = Instance.new("Folder"); stage.Name = "_PreviewStage"; stage.Parent = workspace
local floor = Instance.new("Part"); floor.Anchored = true; floor.Size = Vector3.new(2048, 1, 2048)
floor.CFrame = CFrame.new(0, -0.5, 0); floor.Color = Color3.fromRGB(205, 205, 200); floor.Material = Enum.Material.SmoothPlastic
floor.Parent = stage
-- the figure: default R15 body, light limbs, blue torso and darker legs so front, back and sides read
local d = Instance.new("HumanoidDescription")
d.HeadColor, d.LeftArmColor, d.RightArmColor = Color3.fromRGB(240, 214, 180), Color3.fromRGB(240, 214, 180), Color3.fromRGB(240, 214, 180)
d.TorsoColor, d.LeftLegColor, d.RightLegColor = Color3.fromRGB(70, 125, 200), Color3.fromRGB(60, 70, 90), Color3.fromRGB(60, 70, 90)
local rig = game:GetService("Players"):CreateHumanoidModelFromDescription(d, Enum.HumanoidRigType.R15)
rig.Name = "_Figure"
rig.Humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None -- no name over the head
local hrp = rig.HumanoidRootPart
hrp.Anchored = true
rig:PivotTo(CFrame.new(0, rig.Humanoid.HipHeight + hrp.Size.Y / 2, 0))
rig.Parent = stage
local animator = rig.Humanoid:FindFirstChildOfClass("Animator") or Instance.new("Animator", rig.Humanoid)
local KSP = game:GetService("KeyframeSequenceProvider")
local cam = workspace.CurrentCamera
cam.CameraType = Enum.CameraType.Scriptable; cam.FieldOfView = 25
game:GetService("Selection"):Set({})
local view = Vector3.new(1.6, 0.5, 1).Unit -- mostly from the figure's left side, a little in front and above: exercises read best side on
local right = Vector3.new(view.Z, 0, -view.X).Unit
local up = right:Cross(view).Unit
local flash = Instance.new("Part"); flash.Anchored = true; flash.Size = Vector3.new(400, 400, 1)
flash.Color = Color3.fromRGB(255, 0, 255); flash.Material = Enum.Material.Neon; flash.CastShadow = false
local tab = flash:Clone(); tab.Size = Vector3.new(0.4, 0.5, 0.05)
local function pose(track, t)
	track.TimePosition = t
	animator:StepAnimations(0)
end
local function load(name)
	for _, tr in animator:GetPlayingAnimationTracks() do tr:Stop(0); tr:Destroy() end
	local kfs = root:FindFirstChild(name)
	assert(kfs, "missing " .. name)
	local anim = Instance.new("Animation"); anim.AnimationId = KSP:RegisterKeyframeSequence(kfs)
	local track = animator:LoadAnimation(anim)
	track.Looped = true
	track:Play(0, 1, 0) -- speed 0: only StepAnimations moves it
	local t0 = os.clock()
	while track.Length == 0 and os.clock() - t0 < 3 do task.wait(0.1) end -- a single pose stays at Length 0
	return track
end
-- frame every body part corner over all the frames, measured across and up the view, and put the floor under the
-- lowest one (a move made on a bench or a bar takes the body below the standing figure's feet)
local function frame(track, times)
	local x0, x1, y0, y1, depth, n, low = math.huge, -math.huge, math.huge, -math.huge, 0, 0, math.huge
	for _, t in times do
		pose(track, t)
		for _, p in rig:GetDescendants() do
			if p:IsA("BasePart") and p ~= hrp then
				local s = p.Size / 2
				for _, c in { Vector3.new(-1, -1, -1), Vector3.new(-1, -1, 1), Vector3.new(-1, 1, -1), Vector3.new(-1, 1, 1),
					Vector3.new(1, -1, -1), Vector3.new(1, -1, 1), Vector3.new(1, 1, -1), Vector3.new(1, 1, 1) } do
					local q = p.CFrame * (s * c)
					x0, x1 = math.min(x0, q:Dot(right)), math.max(x1, q:Dot(right))
					y0, y1 = math.min(y0, q:Dot(up)), math.max(y1, q:Dot(up))
					depth += q:Dot(view); n += 1
					low = math.min(low, q.Y)
				end
			end
		end
	end
	floor.CFrame = CFrame.new(0, low - 0.5, 0)
	local mid = right * ((x0 + x1) / 2) + up * ((y0 + y1) / 2) + view * (depth / n)
	local half = math.max(y1 - y0, x1 - x0) / 2 * 1.15
	local dist = half / math.tan(math.rad(cam.FieldOfView / 2))
	cam.CFrame = CFrame.lookAt(mid + view * dist, mid)
	cam.Focus = CFrame.new(mid) -- Studio's edit camera turns back to its Focus otherwise
end
task.spawn(function()
	local first = load(JOBS[1][1]); frame(first, JOBS[1][2])
	game:GetService("ContentProvider"):PreloadAsync({ rig }); task.wait(2) -- body meshes come from Roblox
	flash.CFrame = cam.CFrame * CFrame.new(0, 0, -5); flash.Parent = workspace
	task.wait(1)
	flash.Parent = nil
	task.wait(0.5)
	local k = 0
	for _, job in JOBS do
		tab.Parent = nil -- the new camera would show the last tab somewhere else, maybe in another slot
		local track = load(job[1])
		frame(track, job[2])
		for _, t in job[2] do
			pose(track, t)
			task.wait(); task.wait() -- the pose is in place before the tab moves, so a drawing with the new slot shows it
			local h = 5 * math.tan(math.rad(cam.FieldOfView / 2))
			tab.CFrame = cam.CFrame * CFrame.new(-h * cam.ViewportSize.X / cam.ViewportSize.Y * 0.92, (1 - k % 3) * h * 0.6, -5)
			tab.Parent = workspace
			task.wait(HOLD)
			k += 1
		end
	end
	tab.Parent = nil
	for _, tr in animator:GetPlayingAnimationTracks() do tr:Stop(0) end
	print("PREVIEW_STAGE_DONE", #JOBS)
end)
'''


def frame_times(length):
    """Times grabbed for one animation: FPS frames over one play (several, if it is shorter than MIN_LOOP), so the
    looping preview runs at the animation's own speed. A single pose (length 0) is one frame."""
    if length <= 0:
        return [0.0]
    plays = math.ceil(MIN_LOOP / length - 1e-6)
    n = max(2, round(length * plays * FPS))
    return [round((k * length * plays / n) % length, 4) for k in range(n)]


def grab_previews(jobs, out_dir):
    """Find the Studio viewport by its magenta flash, then grab every frame as Studio moves the magenta tab at the left
    edge of the view to the next slot, and write one looping webp per animation."""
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
            box = tuple(int(v) for v in (xs.min() * 4 + 8, ys.min() * 4 + 8, xs.max() * 4 - 8, ys.max() * 4 - 8))
            break
        assert time.time() < deadline, 'no magenta flash from Studio'
        time.sleep(.05)
    w, h = box[2] - box[0], box[3] - box[1]
    side = min(w, h)
    crop = (box[0] + (w - side) // 2, box[1] + (h - side) // 2, box[0] + (w + side) // 2, box[1] + (h + side) // 2)
    print('FLASH', box, flush=True)

    # From here on only the viewport is grabbed, by GDI (a few ms; a whole-desktop grab is too slow to see every tab).
    # The whole-desktop grabs above start at the virtual screen's corner, so the box is offset by it.
    user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
    vx, vy = user32.GetSystemMetrics(76), user32.GetSystemMetrics(77)  # SM_XVIRTUALSCREEN, SM_YVIRTUALSCREEN
    bw, bh = w, h
    screen = user32.GetDC(0)
    mem = gdi32.CreateCompatibleDC(screen)
    bmp = gdi32.CreateCompatibleBitmap(screen, bw, bh)
    gdi32.SelectObject(mem, bmp)
    info = (ctypes.c_int32 * 10)(40, bw, -bh, 1 | (32 << 16), 0, 0, 0, 0, 0, 0)  # BITMAPINFOHEADER, 32-bit top-down
    buf = ctypes.create_string_buffer(bw * bh * 4)

    def grab():
        gdi32.BitBlt(mem, 0, 0, bw, bh, screen, vx + box[0], vy + box[1], 0x00CC0020)  # SRCCOPY
        gdi32.GetDIBits(mem, bmp, 0, bh, buf, info, 0)
        return np.frombuffer(buf.raw, np.uint8).reshape(bh, bw, 4)[:, :, 2::-1].copy()
    sx0, sx1 = 0, crop[0] - box[0]  # left of the preview square, where the tab lights
    cx0, cy0 = crop[0] - box[0], crop[1] - box[1]

    def slot(a):
        """Which third of the strip (0 top, 1 middle, 2 bottom) the tab is lit in, or None."""
        s = a[::2, sx0:sx1:2]
        lit = ((s[..., 0] > 200) & (s[..., 2] > 200) & (s[..., 1] < 90)).sum(axis=1)
        bands = [lit[b * len(lit) // 3:(b + 1) * len(lit) // 3].sum() for b in range(3)]
        return int(np.argmax(bands)) if max(bands) > 30 else None
    time.sleep(1.2)  # the flash itself also covers the strip
    k, grabbed = 0, []
    for i, (ref, times) in enumerate(jobs, 1):
        frames = []
        for _ in times:
            t = time.time()
            while (s := slot(a := grab())) != k % 3:
                assert s != (k + 1) % 3, ('missed a frame', ref, len(frames))
                assert time.time() - t < 60, ('Studio stopped before', ref, len(frames), 'frames')
                time.sleep(.005)
            # a whole round of slots missed (three frames) would not show as a skipped slot, but as a long wait
            assert not frames or time.time() - t < 0.9, ('missed frames', ref, len(frames))
            frames.append(Image.fromarray(a[cy0:cy0 + side, cx0:cx0 + side]).resize((SIZE, SIZE), Image.LANCZOS))
            k += 1
        grabbed.append((ref, frames))
        print('GRABBED', i, len(jobs), names[ref][0], len(frames), 'frames', flush=True)
    for ref, frames in grabbed:  # encoding takes a second or so: done after the grabs, never between them
        path = out_dir / (names[ref][0] + '.webp')
        frames[0].save(path, save_all=True, append_images=frames[1:], duration=round(1000 / FPS), loop=0, quality=85, method=4)


def main():
    assert SOURCE.exists(), SOURCE
    WORK.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(STAGE, ignore_errors=True)
    for p in [S_EXPORT, S_MODEL / 'previews']:
        p.mkdir(parents=True)
    every = sorted(names)
    refs = [r for r in every if names[r][0] in PICK] if PICK else every
    assert len(refs) == (len(PICK) if PICK else len(every)), 'unknown name in --pick'
    job = WORK / 'export_job.json'
    sha = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    assert sha == '1e1227c5a5e1687dbd093e80302583d35de266d43c4182bb6e4244a48e50c544', 'source differs from the v1.1 download (ASSET-MANIFEST.json): review first'
    built = WORK / 'place_source.sha256'  # the place is rebuilt only when the source changes (Studio has it open)
    rebuild = not PLACE.exists() or not built.exists() or built.read_text() != sha
    job.write_text(json.dumps({'source': str(SOURCE), 'folder': FOLDER, 'leave_out': LEAVE_OUT,
                               'place': str(PLACE) if rebuild else None,
                               'body': {b: True for b in R15},
                               'held': {j: {'slot': s, 'limb': l} for j, (s, l, _) in HELD.items()},
                               'assets': {r: {'out': str(S_EXPORT / (names[r][0] + '.rbxm')), 'name': names[r][0]} for r in refs}}), encoding='utf-8')
    (WORK / 'export.luau').write_text(EXPORT_LUAU, encoding='utf-8')
    r = subprocess.run([lune(), 'run', str(WORK / 'export.luau'), str(job)], capture_output=True, text=True, encoding='utf-8')
    assert r.returncode == 0, r.stdout + r.stderr
    result = json.loads(r.stdout.strip().splitlines()[-1])
    if rebuild:
        built.write_text(sha)
        print('PLACE rebuilt: (re)open', rel(PLACE), 'in Studio before running the stager', flush=True)
    assert result['listed'] == every, ('Source entries changed; review the mapping first', sorted(set(result['listed']) ^ set(every)))
    metrics = result['metrics']

    jobs = [(ref, frame_times(metrics[ref]['length'])) for ref in refs]
    stager = STAGER_LUAU.replace('__PACK__', PACK).replace('__FOLDER__', FOLDER).replace(
        '__JOBS__', '{' + ', '.join('{%s, {%s}}' % (json.dumps(ref), ', '.join(str(t) for t in times)) for ref, times in jobs) + '}')
    (WORK / 'stager.luau').write_text(stager, encoding='utf-8')
    if REUSE_PREVIEWS:
        published = json.loads(CATALOG.read_text(encoding='utf-8'))
        assert published['source_sha256'] == sha, 'source changed: grab new previews'
        for ref in refs:
            shutil.copyfile(MODEL / 'previews' / (names[ref][0] + '.webp'), S_MODEL / 'previews' / (names[ref][0] + '.webp'))
    else:
        grab_previews(jobs, S_MODEL / 'previews')

    assets = []
    for ref in refs:
        name, chinese, category, keywords = names[ref]
        m = metrics[ref]
        held = [dict(p, item=HELD[p['source_joint']][2], zeroed_offset=[round(v, 4) for v in p['zeroed_offset']]) for p in m['held']]
        root_motion = m['root_travel'] > ROOT_MOTION
        notes = (['单帧姿势'] if m['length'] == 0 else []) + (['根部位移'] if root_motion else []) + \
                (['需要手持物：' + '、'.join(f'{p["item"]}（{p["slot"]}）' for p in held)] if held else [])
        assets.append({'asset_id': f'{PACK}/{name}', 'name': name, 'display_name': chinese, 'keywords': keywords + [p['item'] for p in held],
                       'category': category, 'source': f'{rel(SOURCE)}#{FOLDER}/{ref}', 'rig': 'R15',
                       'length': round(m['length'], 3), 'keyframes': m['keyframes'], 'loop': m['loop'], 'priority': m['priority'],
                       'held': held, 'root_motion': root_motion, 'root_travel': round(m['root_travel'], 3),
                       'markers': m['markers'], 'notes': notes,
                       'attributes_removed': m['attributes_removed'],
                       'output': rel(EXPORT / f'{name}.rbxm'), 'preview': rel(MODEL / 'previews' / f'{name}.webp')})
    catalog = {'pack': PACK, 'kind': 'animation', 'title': TITLE, 'source': rel(SOURCE), 'tool': rel(Path(__file__)),
               'source_sha256': sha,
               # from the download's README.txt, LICENSE-NOTICE.txt and ASSET-MANIFEST.json (not kept in source/: the download
               # record beside them names the buyer); the manifest's sha256 for the R15 rbxm is the source's
               'origin': {'creator': 'robloxanimations.com', 'platform': 'BuiltByBit', 'resource_id': 112770, 'version': 'v1.1',
                          'product_id': 'training-animation-pack', 'manifest_sha256': '1e1227c5a5e1687dbd093e80302583d35de266d43c4182bb6e4244a48e50c544'},
               'license': 'BuiltByBit resource EULA of resource 112770 (LICENSE-NOTICE.txt); the pack .README and https://robloxanimations.com/license: use inside your own Roblox experiences; do not resell, redistribute, reupload or repackage the RBXM or animations as an asset pack',
               'usage': f'把 roblox/animation/{PACK}/ 中的 .rbxm 拖进 Studio 得到 KeyframeSequence，用动画编辑器打开或右键“保存到 Roblox”发布成动画后，在游戏里用 Animator:LoadAnimation 播放；只适用于 R15 角色。',
               'processing': {'format': 'one .rbxm per KeyframeSequence named after its asset, written from the source rbxm by Lune; body keyframes unchanged',
                              'held': 'held-item joints renamed to held slots and zeroed at their first keyframe (conventions.html §4.3); the source joint and the zeroed offset are in each asset\'s held',
                              'attributes': 'all attributes on the sequences and their poses removed (author retargeting data)',
                              'left_out': '_WeaponBindings (held-item setup note), .README (readme script with the licence), RA_ProvenanceManifest (pack provenance record)',
                              'preview': f'{SIZE}x{SIZE} looping webp, {FPS} fps, default R15 body in Studio; held items are not shown'},
               'assets': assets}
    S_CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding='utf-8')

    cards = ''.join(f'<article data-search="{html.escape(" ".join([a["display_name"], a["name"]] + a["keywords"]))}"><img src="previews/{a["name"]}.webp" loading="lazy">'
                    f'<h2>{html.escape(a["display_name"])}</h2><p>{a["name"]} · {a["length"]:.2f} 秒 · {a["keyframes"]} 个关键帧 · {"循环" if a["loop"] else "不循环"} · {a["priority"]}</p>'
                    f'<p>{html.escape("、".join(a["keywords"]))}</p>' + ''.join(f'<p class="note">{html.escape(n)}</p>' for n in a['notes']) +
                    f'<a href="{Path(os.path.relpath(ROOT / a["output"], MODEL)).as_posix()}">RBXM</a><small>{a["asset_id"]}</small></article>' for a in assets)
    page = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>训练动作素材库</title>'
            '<style>body{font:16px system-ui;background:#eef2ee;color:#233b32;margin:28px}header{max-width:1000px;margin:0 auto 30px}input{padding:12px;width:90%;max-width:600px}'
            '.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:20px}article{background:white;padding:15px;border-radius:12px}img{width:100%;border-radius:8px}'
            'h2{font-size:20px}p,small{overflow-wrap:anywhere}p.note{color:#8a5a00}small{display:block;font-size:11px;color:#65766c;margin-top:12px}a{color:#14684c}</style>'
            f'<header><h1>训练动作素材库</h1><p>{len(assets)} 段 · 来源 Training Animation Pack（R15 KeyframeSequence）· 每段一个 .rbxm · 预览用默认 R15 身体，不显示手持物</p>'
            '<input id="search" placeholder="搜索中文名、关键词或英文名"></header><div class="grid">' + cards +
            '</div><script>document.getElementById("search").addEventListener("input",e=>{let q=e.target.value.toLowerCase();'
            'document.querySelectorAll("article").forEach(a=>a.hidden=!a.dataset.search.toLowerCase().includes(q))})</script></html>')
    (S_MODEL / 'index.html').write_text(page, encoding='utf-8')
    (S_EXPORT / 'readme.html').write_text(
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>训练动作 · Roblox 导入说明</title>'
        '<style>body{margin:0;background:#f4f6f2;color:#18312e;font:16px/1.8 system-ui,"Microsoft YaHei",sans-serif}main{max-width:900px;margin:auto;padding:40px 30px}code{background:#edf2ed;padding:2px 5px;border-radius:4px}</style></head><body><main>'
        f'<h1>训练动作 · Roblox 导入说明</h1><p>本目录含 {len(assets)} 个 <code>.rbxm</code>，每个是一段 R15 动作的 KeyframeSequence，关键帧与源文件相同，作者留下的属性（RA_*、Retargeted*、RetargetV2*）已全部去掉。资产清单见 <code>catalog/{PACK}.json</code>，预览见 <code>resource/animation/{PACK}/index.html</code>。</p>'
        '<p>资源库只负责整理和查找，不上传。上传和 ID 管理由游戏工程负责。</p><h2>用法</h2><ol><li>把 .rbxm 拖进 Studio，得到 KeyframeSequence。</li>'
        '<li>发布成动画（动画编辑器里打开后发布，或右键“保存到 Roblox”），得到动画 ID，记在游戏工程里。</li>'
        '<li>游戏里用 <code>Animator:LoadAnimation</code> 播放。只适用于 R15 角色。</li>'
        '<li>带“·待机”的是两次动作之间停住的姿势；“单帧姿势”只有一个关键帧，是静止姿势。</li>'
        '<li>需要手持物的动作（catalog 的 <code>held</code>）：手持物挂在挂点 <code>RightHeld</code> / <code>LeftHeld</code> 上（杠铃、负重物、跳绳右手柄挂右手，跳绳左手柄挂左手）。挂法按资源库规范（conventions.html §4.3）：手持物的根部件改名为挂点名，加一个 Motor6D，Part0 = 对应的手，C0 = 单位矩阵，C1 = 手持物的 <code>GripAttachment.CFrame</code>，挂在哪个挂点记在 <code>GripAttachment</code> 的属性 <code>HeldSlot</code>。手持物通道已归零，同一件手持物在所有用这个挂点的动画里握法相同；没有手持物时身体照常播放。</li></ol></main></body></html>', encoding='utf-8')

    for a in assets:
        assert (S_EXPORT / f'{a["name"]}.rbxm').exists() and (S_MODEL / 'previews' / f'{a["name"]}.webp').exists(), a['name']
    assert len(list(S_EXPORT.glob('*.rbxm'))) == len(assets) == len(refs)
    if TRIAL:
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
