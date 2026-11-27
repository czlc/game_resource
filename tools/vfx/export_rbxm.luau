-- Saves catalogued effects of a pack as their own .rbxm, straight from the source place file.
-- Run with Lune (https://github.com/lune-org/lune):
--   lune run tools/vfx/export_rbxm.luau <place.rbxl> <catalog.json> <out dir> [<asset name>]
-- build_catalog.py exports all of them to check every effect resolves; the browse page server
-- exports one (the 4th argument) when it is downloaded.
-- Each asset's "source" is a ref as the pack's parser writes it: folder names from Workspace down,
-- then the effect's name and #n, its n-th same-name sibling in file order (the order Studio loads).
local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local placePath, catalogPath, outDir, only = process.args[1], process.args[2], process.args[3], process.args[4]
local game = roblox.deserializePlace(fs.readFile(placePath))
local catalog = serde.decode("json", fs.readFile(catalogPath))

-- names may contain "/" themselves (e.g. "Ice Splash / Impact"), so try every split point
local function resolve(ref)
	local parts = string.split(ref, "/")
	for cut = #parts - 1, 1, -1 do
		local node = game:GetService("Workspace")
		for k = 1, cut do
			node = node and node:FindFirstChild(parts[k])
		end
		local name, n = string.match(table.concat(parts, "/", cut + 1), "^(.*)#(%d+)$")
		if node and name then
			local seen = 0
			for _, c in node:GetChildren() do
				if c.Name == name then
					seen += 1
					if seen == tonumber(n) then return c end
				end
			end
		end
	end
	return nil
end

if not fs.isDir(outDir) then fs.writeDir(outDir) end
-- the emitter counts must agree with the catalog's (taken in Studio), or the ref found another root
local function count(inst)
	local n = { particles = 0, beams = 0, trails = 0 }
	for _, d in inst:GetDescendants() do
		if d.ClassName == "ParticleEmitter" then n.particles += 1
		elseif d.ClassName == "Beam" then n.beams += 1
		elseif d.ClassName == "Trail" then n.trails += 1 end
	end
	return n
end

-- how each effect blends: LightEmission of its emitters, Beams and Trails. 1 is additive (black
-- texture backgrounds vanish), 0 normal alpha; build_catalog.py records the summary per effect.
local function blend(inst)
	local values = {}
	for _, d in inst:GetDescendants() do
		if d.ClassName == "ParticleEmitter" or d.ClassName == "Beam" or d.ClassName == "Trail" then
			table.insert(values, d.LightEmission)
		end
	end
	return values
end

local written, missing, differ, blends = 0, {}, {}, {}
for _, a in catalog.assets do
	if only and a.name ~= only then continue end
	local inst = resolve(a.source)
	if inst then
		local n, want = count(inst), a.components
		if n.particles ~= want.particles or n.beams ~= want.beams or n.trails ~= want.trails then
			table.insert(differ, a.name .. " " .. a.source)
		end
		fs.writeFile(outDir .. "/" .. a.name .. ".rbxm", roblox.serializeModel({ inst }))
		blends[a.name] = blend(inst)
		written += 1
	else
		table.insert(missing, a.source)
	end
end
fs.writeFile(outDir .. "/_blend.json", serde.encode("json", blends))
print("RBXM", written, "written", #missing, "not found", #differ, "with other emitter counts")
for _, ref in missing do print("  missing", ref) end
for _, ref in differ do print("  differs", ref) end
-- a missing or mismatched effect fails the build, so build_catalog.py publishes nothing
if #missing > 0 or #differ > 0 or written == 0 then process.exit(1) end
