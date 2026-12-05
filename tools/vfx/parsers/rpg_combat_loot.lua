-- Parser for Ultimate RPG Combat & Loot VFX Pack V1.5 (rbxl). Paste into a ModuleScript "Parser"
-- under Workspace._PreviewStage, next to "Stager" (tools/vfx/stager.lua). See tools/vfx/readme.html.
local FOLDERS = { "Combat VFX", "Loot VFX" }
local SKIP_FOLDERS = { ["Wooden Props"] = true }

local function center(x)
	if x:IsA("Model") then return (x:GetBoundingBox()).Position end
	if x:IsA("BasePart") then return x.Position end
	return Vector3.zero
end

local function groundBelow(p)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	local floors = {}
	local md = workspace:FindFirstChild("Map Detailing")
	if md then table.insert(floors, md) end
	if workspace:FindFirstChild("Terrain") then table.insert(floors, workspace.Terrain) end
	params.FilterDescendantsInstances = floors
	local hit = workspace:Raycast(p + Vector3.yAxis * 5, Vector3.yAxis * -35, params)
	return hit and hit.Position.Y or nil
end

local function preferredView(inst, topFolder)
	if inst:FindFirstChildWhichIsA("Humanoid", true) then
		local hrp = inst:FindFirstChild("HumanoidRootPart") or inst:FindFirstChild("Torso")
		if hrp and hrp:IsA("BasePart") then return hrp.CFrame.LookVector end
	end
	if topFolder == "Combat VFX" then return Vector3.new(0, 0, -1) end
	return nil
end

return function()
	local list = {}
	local function walk(folder, path, topFolder)
		local seen = {}
		for _, c in folder:GetChildren() do
			seen[c.Name] = (seen[c.Name] or 0) + 1
			if c:IsA("Folder") then
				if not SKIP_FOLDERS[c.Name] then
					walk(c, path .. "/" .. c.Name, topFolder)
				end
			elseif not c:IsA("LuaSourceContainer") then
				local p = center(c)
				table.insert(list, {
					inst = c,
					ref = path .. "/" .. c.Name .. "#" .. seen[c.Name],
					ground = topFolder == "Loot VFX" and groundBelow(p) or nil,
					view = preferredView(c, topFolder),
				})
			end
		end
	end
	for _, name in FOLDERS do
		local f = workspace:FindFirstChild(name)
		if f then walk(f, name, name) end
	end
	return list
end
