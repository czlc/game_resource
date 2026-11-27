-- Generic VFX preview stager. Paste into a ModuleScript "Stager" under Workspace._PreviewStage in the
-- opened place, next to a ModuleScript "Parser" holding the pack's parser (tools/vfx/parsers/).
-- See tools/vfx/readme.html. Never save the place after using this.
--
-- Every pack is recorded the same way: each effect is moved onto one standard stage (dark grid floor
-- and grid wall, fixed lighting), far above the pack's own content, so nothing about the pack's own
-- scene changes how a preview looks. How an effect is shown follows only from how it emits:
--   point   emitters and Beams on Attachments gathered within POINT_SPREAD: a default R15 dummy
--           stands under it; the effect sits at the dummy's feet when the author placed it on the
--           ground or it is flat, else at its chest, never below the floor.
--   area    emitters directly on a Part, or Attachments spread across a Part that lays them out:
--           no dummy; an invisible or semi-transparent carrier is replaced by a translucent box
--           outlined like a Studio selection; visible geometry shows its own extent.
--   beam    a Beam over LONG_BEAM studs joins two points: a dummy at each end, a floating lower end
--           brought down to chest height.
--   object  nothing emits (bare meshes or decals); recorded only if a pack asks for it.
-- Effects that wear a character (contain a Humanoid) stand still, without a dummy. Effects with
-- Trails move to and fro so the trails draw. Disabled emitters are bursts the pack fires with
-- :Emit(); they are emitted twice per recording window, EmitCount attribute first.
--
-- Letters after an item index in run(): e environment (wider shot), l light backdrop and level
-- camera (dark effects), w long warm-up (long-lived particles). record.py reads the same
-- letters and derives the same slot lengths.
local S = {}
S.PLATE, S.WARMUP, S.WARMUP_LONG, S.RECORD, S.TAIL = 1000, 1600, 4000, 2000, 400  -- ms
local LONG_BEAM = 40      -- studs
local POINT_SPREAD = 3    -- studs; attachments further apart than this form a layout, not a point
local GROUND_GAP = 1.5    -- studs; closer to the ground than this counts as placed on the ground
local DUMMY_HEIGHT = 5.2
local STAGE = Vector3.new(0, 5000, 0)  -- floor centre, far above any pack content
local CAMERA_DIR = Vector3.new(0, 0, -1)  -- from the effect towards the camera; the wall is at +Z

-- Lighting preset: the night look the first pack was approved with, by value only (no pack assets).
local LIGHTING = {
	ClockTime = 0, Brightness = 1.92, Ambient = Color3.new(0.329, 0.247, 0.557),
	OutdoorAmbient = Color3.new(0.855, 0.855, 0.855), EnvironmentDiffuseScale = 1,
	EnvironmentSpecularScale = 0, GlobalShadows = false, ExposureCompensation = 0.08,
	FogEnd = 100000, FogStart = 0, GeographicLatitude = 22,
	ColorShift_Top = Color3.new(0.749, 0.749, 0.749), ColorShift_Bottom = Color3.new(1, 1, 1),
}
local function lightingEffects()
	local bloom = Instance.new("BloomEffect"); bloom.Intensity, bloom.Size, bloom.Threshold = 0.3, 4, 3.19
	local cc = Instance.new("ColorCorrectionEffect")
	cc.Brightness, cc.Contrast, cc.Saturation, cc.TintColor = 0.2, 0.7, 0.4, Color3.new(0.78, 0.753, 0.753)
	local rays = Instance.new("SunRaysEffect"); rays.Intensity, rays.Spread = 0.125, 1
	local atmo = Instance.new("Atmosphere")
	atmo.Density, atmo.Offset, atmo.Glare, atmo.Haze = 0.262, 1, 0, 0.36
	atmo.Color, atmo.Decay = Color3.new(0.365, 0.62, 0.78), Color3.new(0.361, 0.235, 0.055)
	local sky = Instance.new("Sky"); sky.StarCount, sky.CelestialBodiesShown = 3000, false
	return {bloom, cc, rays, atmo, sky}
end

---------------------------------------------------------------------------------------------------
-- Entries come from the pack's parser: {inst, ref, ground = Y or nil, view = Vector3 or nil}.
-- ground: the author's ground under the effect; view: direction from the effect to the viewer the
-- author arranged it for. Both optional.
function S.load(parser)
	S.list = parser()
	for _, e in S.list do e.parent = e.inst.Parent end
	return S.list
end

local function hold()
	local h = game.ServerStorage:FindFirstChild("_HiddenVFX") or Instance.new("Folder")
	h.Name = "_HiddenVFX"; h.Parent = game.ServerStorage
	return h
end

function S.hideAll()
	local h = hold()
	for i, e in S.list do
		e.inst.Parent = h
		if i % 50 == 0 then task.wait() end
	end
end

local dummies, board, box = {}  -- preview props, made once and reused

function S.restoreAll()
	-- re-adding in list order keeps same-name sibling order, so the parser's refs stay valid
	for i, e in S.list do
		e.inst.Parent = e.parent
		if i % 50 == 0 then task.wait() end
	end
	local h = game.ServerStorage:FindFirstChild("_HiddenVFX")
	if h and #h:GetChildren() == 0 then h:Destroy() end
	S.restoreLighting()
	local stage = workspace:FindFirstChild("_VFXStage")
	if stage then stage:Destroy() end
	for _, d in dummies do d:Destroy() end
	if box then box:Destroy() end
	if board then board:Destroy() end
	dummies, board, box = {}, nil, nil
end

---------------------------------------------------------------------------------------------------
-- Standard stage and lighting.
local saved
function S.applyLighting()
	if saved then return end
	local L = game.Lighting
	saved = {props = {}, children = {}}
	for k, v in LIGHTING do saved.props[k] = L[k]; L[k] = v end
	local stash = Instance.new("Folder"); stash.Name = "_LightingStash"; stash.Parent = game.ServerStorage
	for _, c in L:GetChildren() do table.insert(saved.children, c); c.Parent = stash end
	for _, c in lightingEffects() do c.Name = "_Preview" .. c.ClassName; c.Parent = L end
end

function S.restoreLighting()
	if not saved then return end
	local L = game.Lighting
	for _, c in L:GetChildren() do if c.Name:sub(1, 8) == "_Preview" then c:Destroy() end end
	for k, v in saved.props do L[k] = v end
	for _, c in saved.children do c.Parent = L end
	local stash = game.ServerStorage:FindFirstChild("_LightingStash")
	if stash then stash:Destroy() end
	saved = nil
end

local function block(parent, size, cf, color, material)
	local p = Instance.new("Part")
	p.Anchored, p.CanCollide, p.CastShadow = true, false, false
	p.Size, p.CFrame, p.Color, p.Material = size, cf, color, material or Enum.Material.SmoothPlastic
	p.Parent = parent
	return p
end

-- Dark floor and wall with a light 4-stud grid, built from parts so no texture asset is needed.
function S.buildStage()
	local old = workspace:FindFirstChild("_VFXStage")
	if old then old:Destroy() end
	local stage = Instance.new("Folder"); stage.Name = "_VFXStage"
	local dark, line = Color3.fromRGB(22, 25, 34), Color3.fromRGB(120, 132, 158)
	local floor = Instance.new("Model"); floor.Name = "Floor"; floor.Parent = stage
	block(floor, Vector3.new(2048, 1, 2048), CFrame.new(STAGE - Vector3.yAxis * 0.5), dark)
	for k = -64, 64 do
		block(floor, Vector3.new(0.08, 0.02, 512), CFrame.new(STAGE + Vector3.new(k * 4, 0.01, 0)), line, Enum.Material.Neon)
		block(floor, Vector3.new(512, 0.02, 0.08), CFrame.new(STAGE + Vector3.new(0, 0.01, k * 4)), line, Enum.Material.Neon)
	end
	local wall = Instance.new("Model"); wall.Name = "Wall"; wall.Parent = stage
	block(wall, Vector3.new(2048, 700, 1), CFrame.new(STAGE + Vector3.new(0, 350, 0.5)), dark)
	for k = -64, 64 do
		block(wall, Vector3.new(0.08, 300, 0.02), CFrame.new(STAGE + Vector3.new(k * 4, 150, -0.01)), line, Enum.Material.Neon)
	end
	for k = 0, 75 do
		block(wall, Vector3.new(512, 0.08, 0.02), CFrame.new(STAGE + Vector3.new(0, k * 4, -0.01)), line, Enum.Material.Neon)
	end
	wall.PrimaryPart = wall:FindFirstChildWhichIsA("Part")
	stage.Parent = workspace
	S.stage = stage
	return stage
end

local function placeWall(z)
	local wall = S.stage.Wall
	wall:PivotTo(CFrame.new(STAGE.X, STAGE.Y + 350, z + 0.5))
end

---------------------------------------------------------------------------------------------------
-- Structure helpers.
local function allParts(x)
	local parts = x:IsA("BasePart") and {x} or {}
	for _, d in x:GetDescendants() do if d:IsA("BasePart") then table.insert(parts, d) end end
	return parts
end

local function hasLook(p)
	return p:FindFirstChildWhichIsA("Decal") or p:FindFirstChildWhichIsA("SpecialMesh") or p:FindFirstChildWhichIsA("Texture")
end

-- A plain block left semi-transparent by the author to mark where emitters sit.
local function isCarrier(p)
	return p.ClassName == "Part" and p.Transparency >= 0.3 and not hasLook(p)
end

-- Geometry that is part of the effect's look: meshes, decals, and solid parts that are not just
-- holding emitters.
local function isGeometry(p)
	if p:IsA("MeshPart") or hasLook(p) then return true end
	return p.ClassName == "Part" and p.Transparency < 0.3 and p.Size.Magnitude > 0.5
		and not p:FindFirstChildWhichIsA("ParticleEmitter")
end

-- Attachments the effect emits from: emitters' parents and both ends of every Beam or Trail.
local function anchors(x)
	local list, seen = {}, {}
	local function add(a)
		if a and a:IsA("Attachment") and not seen[a] then seen[a] = true; table.insert(list, a) end
	end
	for _, d in x:GetDescendants() do
		if d:IsA("ParticleEmitter") then add(d.Parent)
		elseif d:IsA("Beam") or d:IsA("Trail") then add(d.Attachment0); add(d.Attachment1) end
	end
	return list
end

local function longestBeam(x)
	local best, a0, a1 = LONG_BEAM
	for _, d in x:GetDescendants() do
		if d:IsA("Beam") and d.Attachment0 and d.Attachment1 then
			local len = (d.Attachment0.WorldPosition - d.Attachment1.WorldPosition).Magnitude
			if len > best then best, a0, a1 = len, d.Attachment0.WorldPosition, d.Attachment1.WorldPosition end
		end
	end
	return a0, a1
end

-- Visual extent: visible parts plus emitter points padded by how far particles may travel.
-- Deliberately generous; the recorder crops to what actually appears.
function S.content(x)
	local lo, hi = Vector3.one * math.huge, -Vector3.one * math.huge
	local function add(p, r)
		lo = lo:Min(p - Vector3.one * r); hi = hi:Max(p + Vector3.one * r)
	end
	for _, p in allParts(x) do
		if p.Transparency < 0.99 and not isCarrier(p) then
			local h = p.Size / 2
			for _, sx in {-1, 1} do for _, sy in {-1, 1} do for _, sz in {-1, 1} do
				add((p.CFrame * CFrame.new(h.X * sx, h.Y * sy, h.Z * sz)).Position, 0)
			end end end
		end
	end
	for _, d in x:GetDescendants() do
		if d:IsA("ParticleEmitter") then
			local size = 0
			for _, k in d.Size.Keypoints do size = math.max(size, k.Value + k.Envelope) end
			local travel = math.max(math.abs(d.Speed.Max), math.abs(d.Speed.Min)) * d.Lifetime.Max
			local r = math.clamp(size / 2 + travel * 0.2, 0.5, 20)
			local at = d.Parent:IsA("Attachment") and d.Parent.WorldPosition or d.Parent:IsA("BasePart") and d.Parent.Position
			if at then
				add(at, r)
				if d.Parent:IsA("BasePart") and d.Shape == Enum.ParticleEmitterShape.Box then
					local h = d.Parent.Size / 2
					add(at + h, r); add(at - h, r)
				end
			end
		elseif (d:IsA("Beam") or d:IsA("Trail")) and d.Attachment0 and d.Attachment1 then
			local w = d:IsA("Beam") and math.max(d.Width0, d.Width1) / 2 or 1
			add(d.Attachment0.WorldPosition, w); add(d.Attachment1.WorldPosition, w)
		elseif d:IsA("Attachment") then
			add(d.WorldPosition, 0.5)
		end
	end
	if lo.X == math.huge then
		local cf, s
		if x:IsA("Model") then cf, s = x:GetBoundingBox() else cf, s = x.CFrame, x.Size end
		lo, hi = cf.Position - s / 2, cf.Position + s / 2
	end
	return lo, hi
end

-- How the effect emits, which decides how it is shown and its catalog category.
function S.classify(x)
	if longestBeam(x) then return "beam" end
	local host, volume = nil, 0
	for _, d in x:GetDescendants() do
		if d:IsA("ParticleEmitter") and d.Parent:IsA("BasePart") then
			local v = d.Parent.Size.X * d.Parent.Size.Y * d.Parent.Size.Z
			if v >= volume then host, volume = d.Parent, v end
		end
	end
	if host then return "area", host end
	local points, parts = {}, {}
	for _, a in anchors(x) do
		table.insert(points, a.WorldPosition)
		if a.Parent:IsA("BasePart") then parts[a.Parent] = true end
	end
	if #points == 0 then return "object" end
	local sum = Vector3.zero
	for _, v in points do sum += v end
	local mean = sum / #points
	local spread = 0
	for _, v in points do spread = math.max(spread, (v - mean).Magnitude) end
	if spread * 2 > POINT_SPREAD then
		for p in parts do
			local v = p.Size.X * p.Size.Y * p.Size.Z
			if v >= volume then host, volume = p, v end
		end
		return "area", host  -- host may be nil when the attachments sit in a Model's parts
	end
	return "point"
end

local function assetId(s) return s and s:match("%d+") end

-- Facts about an effect read from its emitters, the same for every pack (see vfx_dump in README).
function S.metrics(x)
	local m = {particles = 0, beams = 0, trails = 0, meshes = 0, decals = 0, scripts = 0,
		bursts = 0, maxLifetime = 0, maxRate = 0, maxSize = 0, maxTravel = 0, liveParticles = 0,
		followsHost = false, staysInWorld = false, longestBeam = 0, textures = {}}
	local tex = {}
	local r, g, b, w = 0, 0, 0, 0
	for _, d in x:GetDescendants() do
		if d:IsA("ParticleEmitter") then
			m.particles += 1
			if not d.Enabled then m.bursts += 1 end
			if d.LockedToPart then m.followsHost = true else m.staysInWorld = true end
			m.maxLifetime = math.max(m.maxLifetime, d.Lifetime.Max)
			m.maxRate = math.max(m.maxRate, d.Rate)
			for _, k in d.Size.Keypoints do m.maxSize = math.max(m.maxSize, k.Value + k.Envelope) end
			m.maxTravel = math.max(m.maxTravel, math.max(math.abs(d.Speed.Max), math.abs(d.Speed.Min)) * d.Lifetime.Max)
			if d.Enabled then m.liveParticles += d.Rate * (d.Lifetime.Min + d.Lifetime.Max) / 2 end
			local c = d.Color.Keypoints[1].Value
			local weight = math.clamp(d.Rate, 1, 200) * (1 - d.Transparency.Keypoints[1].Value * 0.8)
			r += c.R * weight; g += c.G * weight; b += c.B * weight; w += weight
			tex[assetId(d.Texture) or ""] = true
		elseif d:IsA("Beam") then
			m.beams += 1
			if d.Attachment0 and d.Attachment1 then
				m.longestBeam = math.max(m.longestBeam, (d.Attachment0.WorldPosition - d.Attachment1.WorldPosition).Magnitude)
			end
			local c = d.Color.Keypoints[1].Value; r += c.R * 20; g += c.G * 20; b += c.B * 20; w += 20
			tex[assetId(d.Texture) or ""] = true
		elseif d:IsA("Trail") then
			m.trails += 1; tex[assetId(d.Texture) or ""] = true
		elseif d:IsA("MeshPart") or d:IsA("SpecialMesh") then m.meshes += 1
		elseif d:IsA("Decal") or d:IsA("Texture") then m.decals += 1
		elseif d:IsA("LuaSourceContainer") then m.scripts += 1 end
	end
	tex[""] = nil
	for id in tex do table.insert(m.textures, id) end
	table.sort(m.textures)
	m.emitterColor = w > 0 and {math.floor(r / w * 255), math.floor(g / w * 255), math.floor(b / w * 255)} or nil
	m.humanoid = x:FindFirstChildWhichIsA("Humanoid", true) ~= nil
	local kind, host = S.classify(x)
	m.kind = kind
	if host then m.hostSize = {host.Size.X, host.Size.Y, host.Size.Z} end
	m.longestBeam = math.floor(m.longestBeam * 10) / 10
	m.liveParticles = math.floor(m.liveParticles)
	return m
end

---------------------------------------------------------------------------------------------------
-- Props are created once and moved between ServerStorage and Workspace.
local function dummy(n)
	if dummies[n] then return dummies[n] end
	local d = game.Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	d.Name = "_PreviewDummy" .. n
	d.Humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	local colors = d:FindFirstChildWhichIsA("BodyColors")
	if colors then colors:Destroy() end
	for _, p in d:GetDescendants() do
		if p:IsA("BasePart") then
			p.Anchored = true
			if p.Name ~= "HumanoidRootPart" then p.Color = Color3.fromRGB(200, 204, 212) end
		end
	end
	-- the stage is lit for night; a small light keeps the dummy readable
	local light = Instance.new("PointLight")
	light.Brightness, light.Range, light.Color = 1, 8, Color3.fromRGB(220, 225, 235)
	light.Parent = d:FindFirstChild("UpperTorso")
	d.Parent = game.ServerStorage
	dummies[n] = d
	return d
end

local function areaBox()
	if box then return box end
	box = Instance.new("Part")
	box.Name = "_PreviewAreaBox"; box.Anchored = true; box.CanCollide = false
	box.Material = Enum.Material.SmoothPlastic; box.Color = Color3.fromRGB(225, 230, 240); box.Transparency = 0.78
	-- an outline like Studio's selection box marks the edges against the grid and bright particles
	local outline = Instance.new("SelectionBox")
	outline.Adornee = box; outline.Color3 = Color3.fromRGB(0, 170, 255); outline.LineThickness = 0.08
	outline.SurfaceTransparency = 1; outline.Parent = box
	box.Parent = game.ServerStorage
	return box
end

-- Light board for dark effects, lit from the camera side so it reads as light grey at night.
local function backdrop()
	if board then return board end
	board = Instance.new("Part")
	board.Name = "_PreviewBackdrop"; board.Anchored = true; board.CanCollide = false
	board.Material = Enum.Material.SmoothPlastic; board.Color = Color3.fromRGB(205, 208, 214)
	local light = Instance.new("SurfaceLight")
	light.Face = Enum.NormalId.Front; light.Brightness = 3; light.Range = 60; light.Angle = 180
	light.Parent = board
	board.Parent = game.ServerStorage
	return board
end

local function getPivot(x) return x:IsA("Model") and x:GetPivot() or x.CFrame end
-- a Part root carries the Parts nested under it (anchored, unwelded: they would stay behind)
local function setPivot(x, cf)
	if x:IsA("Model") then x:PivotTo(cf) return end
	local delta = cf * x.CFrame:Inverse()
	for _, p in x:GetDescendants() do
		if p:IsA("BasePart") then p.CFrame = delta * p.CFrame end
	end
	x.CFrame = cf
end

local current, plan
local function setVisible(entry, visible)
	-- Semi-transparent carriers are hidden while shown (an area box takes their place).
	-- LocalTransparencyModifier is render-only and never saved, so the pack stays untouched.
	local humanoid = entry.inst:FindFirstChildWhichIsA("Humanoid", true) ~= nil
	for _, p in allParts(entry.inst) do
		if not humanoid and isCarrier(p) then p.LocalTransparencyModifier = visible and 1 or 0 end
	end
	entry.inst.Parent = visible and entry.parent or hold()
end

local function hideCurrent()
	if not current then return end
	if plan then
		plan.stop = true
		setPivot(current.inst, plan.original)  -- originals are live: always put them back
		for _, d in dummies do d.Parent = game.ServerStorage end
		if board then board.Parent = game.ServerStorage end
		if box then box.Parent = game.ServerStorage end
	end
	setVisible(current, false)
	current, plan = nil, nil
end

-- The side to show: an area effect on a flat upright part (thinnest side under FLAT of the next)
-- shows its broad face, whatever the pack says; the pack's view only picks front or back.
local FLAT = 0.25
function S.facing(entry)
	local kind, host = S.classify(entry.inst)
	if kind == "area" and host then
		local s, cf = host.Size, host.CFrame
		local axes = {{s.X, cf.RightVector}, {s.Y, cf.UpVector}, {s.Z, cf.LookVector}}
		table.sort(axes, function(a, b) return a[1] < b[1] end)
		local n = axes[1][2]
		if axes[1][1] < axes[2][1] * FLAT and math.abs(n.Y) < 0.5 then
			if entry.view and n:Dot(entry.view) < 0 then n = -n end
			return n
		end
	end
	return entry.view
end

-- Moves the effect onto the stage (hidden), frames the camera on the empty stage: the recorder
-- grabs this as the plate.
function S.prepare(entry, env, light)
	hideCurrent()
	current = entry
	local x = entry.inst
	local original = getPivot(x)
	plan = {original = original, offset = Vector3.zero, dummies = {}}
	-- onto the stage: the author's viewing side turned to the camera, the author's ground on the floor
	local lo, hi = S.content(x)
	local c = (lo + hi) / 2
	local ground = entry.ground or lo.Y
	local yaw = 0
	local view = S.facing(entry)
	if view then
		local v = Vector3.new(view.X, 0, view.Z)
		if v.Magnitude > 0.1 then
			v = v.Unit
			yaw = math.atan2(v.X, v.Z) - math.atan2(CAMERA_DIR.X, CAMERA_DIR.Z)
		end
	end
	local move = CFrame.new(STAGE) * CFrame.Angles(0, -yaw, 0) * CFrame.new(-Vector3.new(c.X, ground, c.Z))
	plan.base = move * original
	setPivot(x, plan.base)
	lo, hi = S.content(x)
	local center = (lo + hi) / 2
	local size = hi - lo
	local floorY = STAGE.Y
	local dir = (CAMERA_DIR + Vector3.yAxis * (light and 0 or 0.12)).Unit
	local right = Vector3.yAxis:Cross(dir).Unit
	local facing = Vector3.new(dir.X, 0, dir.Z).Unit
	local function foot(p) return Vector3.new(p.X, floorY, p.Z) end
	local function stand(n, at, face)
		local mid = at + Vector3.yAxis * DUMMY_HEIGHT / 2
		table.insert(plan.dummies, {dummy(n), CFrame.lookAt(mid, mid + face)})
		lo = lo:Min(at - Vector3.new(2, 0, 2)); hi = hi:Max(at + Vector3.new(2, DUMMY_HEIGHT, 2))
	end
	local humanoid = x:FindFirstChildWhichIsA("Humanoid", true) ~= nil
	local kind, host = S.classify(x)
	if humanoid then kind = "worn" end
	plan.kind = kind
	plan.trails = x:FindFirstChildWhichIsA("Trail", true) ~= nil
	if kind == "point" then
		local sum, n, lowest = Vector3.zero, 0, math.huge
		for _, a in anchors(x) do
			sum += a.WorldPosition; n += 1
			lowest = math.min(lowest, a.WorldPosition.Y)
		end
		local origin = n > 0 and sum / n or center
		local onGround = origin.Y - floorY <= GROUND_GAP or size.Y < math.max(size.X, size.Z) * 0.4
		local target = foot(origin) + (onGround and Vector3.zero or Vector3.yAxis * DUMMY_HEIGHT * 0.6)
		plan.offset = target - origin
		-- never push an attachment below the floor (the padded estimate in lo would overshoot)
		local sink = floorY - (lowest + plan.offset.Y)
		if n > 0 and sink > 0 then plan.offset += Vector3.yAxis * sink end
		lo, hi = lo + plan.offset, hi + plan.offset
		stand(1, foot(origin), facing)
	elseif kind == "area" and host then
		if not isGeometry(host) then plan.box = {host.CFrame, host.Size} end
		lo = lo:Min(host.Position - host.Size / 2); hi = hi:Max(host.Position + host.Size / 2)
	elseif kind == "beam" then
		local a0, a1 = longestBeam(x)
		local low = a0.Y < a1.Y and a0 or a1
		if low.Y - floorY > GROUND_GAP then
			plan.offset = Vector3.yAxis * (floorY + DUMMY_HEIGHT * 0.6 - low.Y)
			lo, hi = lo + plan.offset, hi + plan.offset
		end
		local along = (a1 - a0) * Vector3.new(1, 0, 1)
		if along.Magnitude > 4 then
			stand(1, foot(a0) - along.Unit * 2, along.Unit)
			stand(2, foot(a1) + along.Unit * 2, -along.Unit)
			-- look across the beam so both ends are in view
			dir = (along.Unit:Cross(Vector3.yAxis) + Vector3.yAxis * 0.25).Unit
			if dir:Dot(CAMERA_DIR) < 0 then dir = (-along.Unit:Cross(Vector3.yAxis) + Vector3.yAxis * 0.25).Unit end
		else
			stand(1, foot(low) + right * 3, facing)
		end
	end
	if plan.trails then
		plan.swing = math.max(size.X, size.Z, 6)  -- trails draw only while moving
		lo -= Vector3.new(plan.swing, 0, 0); hi += Vector3.new(plan.swing, 0, 0)
	end
	lo = lo:Max(Vector3.new(-math.huge, floorY - 1, -math.huge))
	size = hi - lo
	local extent = math.max(size.X, size.Y, size.Z, 6) * (env and 1.25 or 1.1)
	local cam = workspace.CurrentCamera
	cam.CameraType = Enum.CameraType.Scriptable
	cam.FieldOfView = 40
	local dist = (extent / 2) / math.tan(math.rad(20)) + math.max(size.X, size.Z) / 2
	local look = (lo + hi) / 2
	cam.CFrame = CFrame.lookAt(look + dir * dist, look)
	-- the grid wall stands just behind the effect
	placeWall(hi.Z + 10)
	if light then
		local b = backdrop()
		local depth = extent * 0.75
		local w = (dist + depth) * math.tan(math.rad(20)) * 2 * 2.2
		b.Size = Vector3.new(w, w, 0.2)
		b.CFrame = CFrame.lookAt(look - dir * depth, look - dir * depth + dir)
		b.Parent = workspace
	end
end

function S.show(entry)
	local p = plan
	-- props appear with the effect, so the recorder's crop (difference from the plate) keeps them
	for _, d in p.dummies do d[1]:PivotTo(d[2]); d[1].Parent = workspace end
	if p.box then
		local b = areaBox()
		b.CFrame, b.Size = p.box[1] + p.offset, p.box[2]
		b.Parent = workspace
	end
	setPivot(entry.inst, p.base + p.offset)
	setVisible(entry, true)
	local bursts = {}
	for _, d in entry.inst:GetDescendants() do
		if d:IsA("ParticleEmitter") and not d.Enabled then table.insert(bursts, d) end
	end
	if #bursts == 0 and not p.trails then return end
	local start = os.clock()
	local fired = -1
	local warm = (p.warmup or S.WARMUP) / 1000
	task.spawn(function()
		while not p.stop do
			local t = os.clock() - start
			-- fire bursts at the start of each half window, lined up with the loop
			local n = math.floor((t - warm) / (S.RECORD / 2000))
			if #bursts > 0 and n ~= fired then
				fired = n
				for _, d in bursts do
					local count = d:GetAttribute("EmitCount")
					d:Emit(typeof(count) == "number" and count or math.clamp(math.floor(d.Rate * 0.3), 3, 40))
				end
			end
			if p.trails then
				local cf = p.base + p.offset
				setPivot(entry.inst, cf + Vector3.xAxis * p.swing * math.sin((t - warm) / (S.RECORD / 2000) * 2 * math.pi))
			end
			task.wait()
		end
	end)
end

---------------------------------------------------------------------------------------------------
-- "1-5,40e,41l,42w" -> {{1},...,{40, env},{41, light},{42, long warm-up}}
local function parseItems(text)
	local items = {}
	for part in text:gmatch("[^,]+") do
		local lo, hi = part:match("^(%d+)%-(%d+)$")
		if lo then
			for i = tonumber(lo), tonumber(hi) do table.insert(items, {i = i, codes = ""}) end
		else
			local i, codes = part:match("^(%d+)(%a*)$")
			table.insert(items, {i = tonumber(i), codes = codes})
		end
	end
	return items
end

function S.slotLength(codes)
	local warm = codes:find("w") and S.WARMUP_LONG or S.WARMUP
	return S.PLATE + warm + S.RECORD + S.TAIL, warm
end

-- Slot k starts where slot k-1 ended (lengths from slotLength); prepare at the start, show after
-- PLATE ms. Studio's clock can drift from Windows, so a magenta flash fills the view from
-- t0 - 6000 for one second; record.py times its onset and shifts its schedule by the difference.
-- Expects load(), hideAll(), applyLighting() and buildStage() to have run.
function S.run(itemsText, t0)
	local items = parseItems(itemsText)
	S.cancel, S.done = false, false
	task.spawn(function()
		local function waitUntil(at)
			while DateTime.now().UnixTimestampMillis < at do
				if S.cancel then return false end
				task.wait(0.01)
			end
			return true
		end
		local cam = workspace.CurrentCamera
		local flash = Instance.new("Part")
		flash.Name = "_PreviewSyncFlash"; flash.Anchored = true; flash.CanCollide = false
		flash.Size = Vector3.new(400, 400, 1); flash.Color = Color3.fromRGB(255, 0, 255); flash.Material = Enum.Material.Neon
		if not waitUntil(t0 - 6000) then return end
		flash.CFrame = cam.CFrame * CFrame.new(0, 0, -5)
		flash.Parent = workspace
		waitUntil(t0 - 5000)
		flash:Destroy()
		local at = t0
		for _, item in items do
			if not waitUntil(at) then break end
			local length = S.slotLength(item.codes)
			local ok, err = pcall(S.prepare, S.list[item.i], item.codes:find("e") ~= nil, item.codes:find("l") ~= nil)
			if not ok then warn("prepare", item.i, err) end
			if not waitUntil(at + S.PLATE) then break end
			ok, err = pcall(S.show, S.list[item.i])
			if not ok then warn("show", item.i, err) end
			S.current = item.i
			at += length
		end
		waitUntil(at)  -- the last item stays up until its slot ends
		hideCurrent()
		S.done = true
	end)
end

return S
