-- Parser for SoulShroud Ultimate VFX Pack V1.9 (rbxl). Paste into a ModuleScript "Parser" under
-- Workspace._PreviewStage, next to "Stager" (tools/vfx/stager.lua). See tools/vfx/readme.html.
--
-- Returns a function giving the pack's logical effects in a fixed order:
--   inst    the effect root: every non-Folder child of the pack folders below
--   ref     its path, folders/name#n, n counting same-name siblings in order (stable across opens)
--   ground  Y of the pack's own floor (Workspace.Terrain.MAP) under the effect, so the stage keeps
--           the author's height above the ground
--   view    direction from the effect towards the nearest of the pack's grid walls' open side, the
--           side the author laid the effect out to be seen from
local FOLDERS = {"SoulShroud VFX Packs", "Bonus VFX Pack SS V1.7 Update", "Weather VFX",
	"Impact Structures + Larger VFX", "Force Field", "Custom Characters", "Auras"}
local WALL_RANGE = 250  -- studs; further from every wall than this, no preferred view

local function center(x)
	if x:IsA("Model") then return (x:GetBoundingBox()).Position end
	if x:IsA("BasePart") then return x.Position end
	return Vector3.zero
end

local function groundBelow(p)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = {workspace.Terrain}
	local hit = workspace:Raycast(p + Vector3.yAxis * 5, Vector3.yAxis * -500, params)
	return hit and hit.Position.Y or nil
end

-- The MAP's tall thin parts are the grid walls; their thin axis is the wall normal.
local function wallView(p)
	local best, bestDist
	for _, b in workspace.Terrain.MAP:GetChildren() do
		if b:IsA("BasePart") and b.Size.Y > 20 then
			local cf, s = b.CFrame, b.Size
			local axis = s.X < s.Z and cf.RightVector or cf.LookVector
			local half = s.X < s.Z and s.Z / 2 or s.X / 2
			local along = s.X < s.Z and cf.LookVector or cf.RightVector
			local rel = p - cf.Position
			local dist = rel:Dot(axis)
			if math.abs(rel:Dot(along)) <= half and math.abs(dist) <= WALL_RANGE and (not bestDist or math.abs(dist) < bestDist) then
				best, bestDist = axis * math.sign(dist), math.abs(dist)
			end
		end
	end
	return best
end

return function()
	local list = {}
	local function walk(folder, path)
		local seen = {}
		for _, c in folder:GetChildren() do
			if c:IsA("Folder") then
				walk(c, path .. "/" .. c.Name)
			else
				seen[c.Name] = (seen[c.Name] or 0) + 1
				local p = center(c)
				table.insert(list, {inst = c, ref = path .. "/" .. c.Name .. "#" .. seen[c.Name],
					ground = groundBelow(p), view = wallView(p)})
			end
		end
	end
	for _, name in FOLDERS do walk(workspace[name], name) end
	return list
end
