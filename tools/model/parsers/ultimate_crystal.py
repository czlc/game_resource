"""Blender background entry point for the Ultimate Crystal Pack. See ultimate_crystal.html.

blender --background --factory-startup --python-exit-code 1 --python tools/model/parsers/ultimate_crystal.py [-- --stage-only]
Reads source/model/Ultimate_Crystal_Pack/Ultimate Crystal Pack 1.0.2.unitypackage: its 88 static crystal prefabs
(Prefabs/Crystals/<colour>/, 11 FBX shapes in 8 colours) are the assets; the 41 VFX prefabs need Unity particles and
shaders and are left out. Writes resource/model/ultimate_crystal/, roblox/model/ultimate_crystal/ and
catalog/ultimate_crystal.json, built in tools/work/ultimate_crystal/stage/ and published at once (tools/publish.py).
"""
import html, json, math, os, re, shutil, sys, tarfile
from pathlib import Path
import bpy, bmesh
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
REFERENCE = ROOT / 'tools/model/reference.blend'
SOURCE = ROOT / 'source/model/Ultimate_Crystal_Pack'
PACKAGE = SOURCE / 'Ultimate Crystal Pack 1.0.2.unitypackage'
MODELS = 'Assets/AdventureAssets/Ultimate Crystal Pack/Models/'
PREFABS = 'Assets/AdventureAssets/Ultimate Crystal Pack/Prefabs/Crystals/'
PACK = 'ultimate_crystal'
TITLE = 'Ultimate Crystal Pack 1.0.2'
MODEL = ROOT / 'resource/model' / PACK
# --reuse-previews: take the published previews instead of rendering them again (the models must be unchanged)
REUSE_PREVIEWS = '--reuse-previews' in sys.argv
EXPORT = ROOT / 'roblox/model' / PACK
CATALOG = ROOT / 'catalog' / f'{PACK}.json'
SCALE = 1.0  # the shapes are already at stud scale beside the 5.719-stud player: 0.1-3.3 studs tall, ground crystal
            # clusters and mineral props; same as the studs.blend import
STAGE_ONLY = '--stage-only' in sys.argv
WORK = ROOT / 'tools/work' / PACK
STAGE = WORK / 'stage'
S_MODEL, S_EXPORT, S_CATALOG = STAGE / 'resource', STAGE / 'roblox', STAGE / 'catalog.json'
shutil.rmtree(STAGE, ignore_errors=True)
for p in [S_EXPORT, S_MODEL / 'previews']:
    p.mkdir(parents=True)

# Source key (path under the package folder) -> (name, Chinese name, category, keywords).
# Names never change once published.
names = {
 'Aqua/CrystalCluster_01_Aqua.prefab': ('crystal_cluster_01_aqua', '青色水晶簇 01', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '青色', '晶簇']),
 'Aqua/CrystalCluster_02_Aqua.prefab': ('crystal_cluster_02_aqua', '青色水晶簇 02', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '青色', '晶簇']),
 'Aqua/CrystalCluster_03_Aqua.prefab': ('crystal_cluster_03_aqua', '青色水晶簇 03', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '青色', '晶簇']),
 'Aqua/CrystalCluster_04_Aqua.prefab': ('crystal_cluster_04_aqua', '青色水晶簇 04', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '青色', '晶簇']),
 'Aqua/CrystalCluster_05_Aqua.prefab': ('crystal_cluster_05_aqua', '青色水晶簇 05', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '青色', '晶簇']),
 'Aqua/CrystalCluster_06_Aqua.prefab': ('crystal_cluster_06_aqua', '青色水晶簇 06', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '青色', '晶簇']),
 'Aqua/CrystalCluster_07_Aqua.prefab': ('crystal_cluster_07_aqua', '青色水晶簇 07', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '青色', '晶簇']),
 'Aqua/CrystalCluster_08_Aqua.prefab': ('crystal_cluster_08_aqua', '青色水晶簇 08', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '青色', '晶簇']),
 'Aqua/HexCrystal_01_Aqua.prefab': ('hex_crystal_01_aqua', '青色六棱水晶 01', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '青色', '六棱柱', '岩石底座']),
 'Aqua/HexCrystal_02_Aqua.prefab': ('hex_crystal_02_aqua', '青色六棱水晶 02', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '青色', '六棱柱', '岩石底座']),
 'Aqua/HexCrystal_03_Aqua.prefab': ('hex_crystal_03_aqua', '青色六棱水晶 03', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '青色', '六棱柱', '岩石底座']),
 'Blue/CrystalCluster_01_Blue.prefab': ('crystal_cluster_01_blue', '蓝色水晶簇 01', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '蓝色', '晶簇']),
 'Blue/CrystalCluster_02_Blue.prefab': ('crystal_cluster_02_blue', '蓝色水晶簇 02', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '蓝色', '晶簇']),
 'Blue/CrystalCluster_03_Blue.prefab': ('crystal_cluster_03_blue', '蓝色水晶簇 03', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '蓝色', '晶簇']),
 'Blue/CrystalCluster_04_Blue.prefab': ('crystal_cluster_04_blue', '蓝色水晶簇 04', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '蓝色', '晶簇']),
 'Blue/CrystalCluster_05_Blue.prefab': ('crystal_cluster_05_blue', '蓝色水晶簇 05', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '蓝色', '晶簇']),
 'Blue/CrystalCluster_06_Blue.prefab': ('crystal_cluster_06_blue', '蓝色水晶簇 06', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '蓝色', '晶簇']),
 'Blue/CrystalCluster_07_Blue.prefab': ('crystal_cluster_07_blue', '蓝色水晶簇 07', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '蓝色', '晶簇']),
 'Blue/CrystalCluster_08_Blue.prefab': ('crystal_cluster_08_blue', '蓝色水晶簇 08', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '蓝色', '晶簇']),
 'Blue/HexCrystal_01_Blue.prefab': ('hex_crystal_01_blue', '蓝色六棱水晶 01', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '蓝色', '六棱柱', '岩石底座']),
 'Blue/HexCrystal_02_Blue.prefab': ('hex_crystal_02_blue', '蓝色六棱水晶 02', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '蓝色', '六棱柱', '岩石底座']),
 'Blue/HexCrystal_03_Blue.prefab': ('hex_crystal_03_blue', '蓝色六棱水晶 03', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '蓝色', '六棱柱', '岩石底座']),
 'Fire/CrystalCluster_01_Fire.prefab': ('crystal_cluster_01_fire', '火焰橙水晶簇 01', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '火焰橙', '晶簇', '发光', '魔法']),
 'Fire/CrystalCluster_02_Fire.prefab': ('crystal_cluster_02_fire', '火焰橙水晶簇 02', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '火焰橙', '晶簇', '发光', '魔法']),
 'Fire/CrystalCluster_03_Fire.prefab': ('crystal_cluster_03_fire', '火焰橙水晶簇 03', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '火焰橙', '晶簇', '发光', '魔法']),
 'Fire/CrystalCluster_04_Fire.prefab': ('crystal_cluster_04_fire', '火焰橙水晶簇 04', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '火焰橙', '晶簇', '发光', '魔法']),
 'Fire/CrystalCluster_05_Fire.prefab': ('crystal_cluster_05_fire', '火焰橙水晶簇 05', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '火焰橙', '晶簇', '发光', '魔法']),
 'Fire/CrystalCluster_06_Fire.prefab': ('crystal_cluster_06_fire', '火焰橙水晶簇 06', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '火焰橙', '晶簇', '发光', '魔法']),
 'Fire/CrystalCluster_07_Fire.prefab': ('crystal_cluster_07_fire', '火焰橙水晶簇 07', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '火焰橙', '晶簇', '发光', '魔法']),
 'Fire/CrystalCluster_08_Fire.prefab': ('crystal_cluster_08_fire', '火焰橙水晶簇 08', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '火焰橙', '晶簇', '发光', '魔法']),
 'Fire/HexCrystal_01_Fire.prefab': ('hex_crystal_01_fire', '火焰橙六棱水晶 01', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '火焰橙', '六棱柱', '岩石底座', '发光', '魔法']),
 'Fire/HexCrystal_02_Fire.prefab': ('hex_crystal_02_fire', '火焰橙六棱水晶 02', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '火焰橙', '六棱柱', '岩石底座', '发光', '魔法']),
 'Fire/HexCrystal_03_Fire.prefab': ('hex_crystal_03_fire', '火焰橙六棱水晶 03', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '火焰橙', '六棱柱', '岩石底座', '发光', '魔法']),
 'Green/CrystalCluster_01_Green.prefab': ('crystal_cluster_01_green', '绿色水晶簇 01', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '绿色', '晶簇']),
 'Green/CrystalCluster_02_Green.prefab': ('crystal_cluster_02_green', '绿色水晶簇 02', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '绿色', '晶簇']),
 'Green/CrystalCluster_03_Green.prefab': ('crystal_cluster_03_green', '绿色水晶簇 03', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '绿色', '晶簇']),
 'Green/CrystalCluster_04_Green.prefab': ('crystal_cluster_04_green', '绿色水晶簇 04', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '绿色', '晶簇']),
 'Green/CrystalCluster_05_Green.prefab': ('crystal_cluster_05_green', '绿色水晶簇 05', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '绿色', '晶簇']),
 'Green/CrystalCluster_06_Green.prefab': ('crystal_cluster_06_green', '绿色水晶簇 06', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '绿色', '晶簇']),
 'Green/CrystalCluster_07_Green.prefab': ('crystal_cluster_07_green', '绿色水晶簇 07', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '绿色', '晶簇']),
 'Green/CrystalCluster_08_Green.prefab': ('crystal_cluster_08_green', '绿色水晶簇 08', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '绿色', '晶簇']),
 'Green/HexCrystal_01_Green.prefab': ('hex_crystal_01_green', '绿色六棱水晶 01', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '绿色', '六棱柱', '岩石底座']),
 'Green/HexCrystal_02_Green.prefab': ('hex_crystal_02_green', '绿色六棱水晶 02', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '绿色', '六棱柱', '岩石底座']),
 'Green/HexCrystal_03_Green.prefab': ('hex_crystal_03_green', '绿色六棱水晶 03', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '绿色', '六棱柱', '岩石底座']),
 'Light/CrystalCluster_01_Light.prefab': ('crystal_cluster_01_light', '冰蓝水晶簇 01', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '冰蓝', '晶簇', '发光', '魔法']),
 'Light/CrystalCluster_02_Light.prefab': ('crystal_cluster_02_light', '冰蓝水晶簇 02', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '冰蓝', '晶簇', '发光', '魔法']),
 'Light/CrystalCluster_03_Light.prefab': ('crystal_cluster_03_light', '冰蓝水晶簇 03', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '冰蓝', '晶簇', '发光', '魔法']),
 'Light/CrystalCluster_04_Light.prefab': ('crystal_cluster_04_light', '冰蓝水晶簇 04', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '冰蓝', '晶簇', '发光', '魔法']),
 'Light/CrystalCluster_05_Light.prefab': ('crystal_cluster_05_light', '冰蓝水晶簇 05', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '冰蓝', '晶簇', '发光', '魔法']),
 'Light/CrystalCluster_06_Light.prefab': ('crystal_cluster_06_light', '冰蓝水晶簇 06', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '冰蓝', '晶簇', '发光', '魔法']),
 'Light/CrystalCluster_07_Light.prefab': ('crystal_cluster_07_light', '冰蓝水晶簇 07', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '冰蓝', '晶簇', '发光', '魔法']),
 'Light/CrystalCluster_08_Light.prefab': ('crystal_cluster_08_light', '冰蓝水晶簇 08', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '冰蓝', '晶簇', '发光', '魔法']),
 'Light/HexCrystal_01_Light.prefab': ('hex_crystal_01_light', '冰蓝六棱水晶 01', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '冰蓝', '六棱柱', '岩石底座', '发光', '魔法']),
 'Light/HexCrystal_02_Light.prefab': ('hex_crystal_02_light', '冰蓝六棱水晶 02', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '冰蓝', '六棱柱', '岩石底座', '发光', '魔法']),
 'Light/HexCrystal_03_Light.prefab': ('hex_crystal_03_light', '冰蓝六棱水晶 03', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '冰蓝', '六棱柱', '岩石底座', '发光', '魔法']),
 'Purple/CrystalCluster_01_Purple.prefab': ('crystal_cluster_01_purple', '紫色水晶簇 01', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '紫色', '晶簇']),
 'Purple/CrystalCluster_02_Purple.prefab': ('crystal_cluster_02_purple', '紫色水晶簇 02', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '紫色', '晶簇']),
 'Purple/CrystalCluster_03_Purple.prefab': ('crystal_cluster_03_purple', '紫色水晶簇 03', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '紫色', '晶簇']),
 'Purple/CrystalCluster_04_Purple.prefab': ('crystal_cluster_04_purple', '紫色水晶簇 04', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '紫色', '晶簇']),
 'Purple/CrystalCluster_05_Purple.prefab': ('crystal_cluster_05_purple', '紫色水晶簇 05', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '紫色', '晶簇']),
 'Purple/CrystalCluster_06_Purple.prefab': ('crystal_cluster_06_purple', '紫色水晶簇 06', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '紫色', '晶簇']),
 'Purple/CrystalCluster_07_Purple.prefab': ('crystal_cluster_07_purple', '紫色水晶簇 07', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '紫色', '晶簇']),
 'Purple/CrystalCluster_08_Purple.prefab': ('crystal_cluster_08_purple', '紫色水晶簇 08', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '紫色', '晶簇']),
 'Purple/HexCrystal_01_Purple.prefab': ('hex_crystal_01_purple', '紫色六棱水晶 01', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '紫色', '六棱柱', '岩石底座']),
 'Purple/HexCrystal_02_Purple.prefab': ('hex_crystal_02_purple', '紫色六棱水晶 02', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '紫色', '六棱柱', '岩石底座']),
 'Purple/HexCrystal_03_Purple.prefab': ('hex_crystal_03_purple', '紫色六棱水晶 03', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '紫色', '六棱柱', '岩石底座']),
 'Red/CrystalCluster_01_Red.prefab': ('crystal_cluster_01_red', '红色水晶簇 01', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '红色', '晶簇']),
 'Red/CrystalCluster_02_Red.prefab': ('crystal_cluster_02_red', '红色水晶簇 02', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '红色', '晶簇']),
 'Red/CrystalCluster_03_Red.prefab': ('crystal_cluster_03_red', '红色水晶簇 03', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '红色', '晶簇']),
 'Red/CrystalCluster_04_Red.prefab': ('crystal_cluster_04_red', '红色水晶簇 04', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '红色', '晶簇']),
 'Red/CrystalCluster_05_Red.prefab': ('crystal_cluster_05_red', '红色水晶簇 05', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '红色', '晶簇']),
 'Red/CrystalCluster_06_Red.prefab': ('crystal_cluster_06_red', '红色水晶簇 06', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '红色', '晶簇']),
 'Red/CrystalCluster_07_Red.prefab': ('crystal_cluster_07_red', '红色水晶簇 07', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '红色', '晶簇']),
 'Red/CrystalCluster_08_Red.prefab': ('crystal_cluster_08_red', '红色水晶簇 08', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '红色', '晶簇']),
 'Red/HexCrystal_01_Red.prefab': ('hex_crystal_01_red', '红色六棱水晶 01', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '红色', '六棱柱', '岩石底座']),
 'Red/HexCrystal_02_Red.prefab': ('hex_crystal_02_red', '红色六棱水晶 02', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '红色', '六棱柱', '岩石底座']),
 'Red/HexCrystal_03_Red.prefab': ('hex_crystal_03_red', '红色六棱水晶 03', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '红色', '六棱柱', '岩石底座']),
 'Yellow/CrystalCluster_01_Yellow.prefab': ('crystal_cluster_01_yellow', '黄色水晶簇 01', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '黄色', '晶簇']),
 'Yellow/CrystalCluster_02_Yellow.prefab': ('crystal_cluster_02_yellow', '黄色水晶簇 02', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '黄色', '晶簇']),
 'Yellow/CrystalCluster_03_Yellow.prefab': ('crystal_cluster_03_yellow', '黄色水晶簇 03', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '黄色', '晶簇']),
 'Yellow/CrystalCluster_04_Yellow.prefab': ('crystal_cluster_04_yellow', '黄色水晶簇 04', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '黄色', '晶簇']),
 'Yellow/CrystalCluster_05_Yellow.prefab': ('crystal_cluster_05_yellow', '黄色水晶簇 05', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '黄色', '晶簇']),
 'Yellow/CrystalCluster_06_Yellow.prefab': ('crystal_cluster_06_yellow', '黄色水晶簇 06', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '黄色', '晶簇']),
 'Yellow/CrystalCluster_07_Yellow.prefab': ('crystal_cluster_07_yellow', '黄色水晶簇 07', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '黄色', '晶簇']),
 'Yellow/CrystalCluster_08_Yellow.prefab': ('crystal_cluster_08_yellow', '黄色水晶簇 08', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '黄色', '晶簇']),
 'Yellow/HexCrystal_01_Yellow.prefab': ('hex_crystal_01_yellow', '黄色六棱水晶 01', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '黄色', '六棱柱', '岩石底座']),
 'Yellow/HexCrystal_02_Yellow.prefab': ('hex_crystal_02_yellow', '黄色六棱水晶 02', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '黄色', '六棱柱', '岩石底座']),
 'Yellow/HexCrystal_03_Yellow.prefab': ('hex_crystal_03_yellow', '黄色六棱水晶 03', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿石', '黄色', '六棱柱', '岩石底座']),
}
assert len({n[0] for n in names.values()}) == len(names), 'Duplicate names'
assert all(len(n[3]) >= 3 for n in names.values()), 'At least 3 keywords per asset'



def wanted(path):
    return path.startswith(MODELS) and path.lower().endswith('.fbx')


def rel(p):
    return Path(p).relative_to(ROOT).as_posix()


def enum(owner, name, value):
    prop = owner.bl_rna.properties[name]
    assert value in {x.identifier for x in prop.enum_items}, (name, value)
    setattr(owner, name, value)


def select(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def bounds(o):
    points = [o.matrix_world @ v.co for v in o.data.vertices]
    return Vector([min(v[i] for v in points) for i in range(3)]), Vector([max(v[i] for v in points) for i in range(3)])


def collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.scale_length = 1
enum(scene.unit_settings, 'system', 'NONE')
ref = collection('Reference')
with bpy.data.libraries.load(str(REFERENCE), link=False) as (src, dst):
    assert all(n in src.objects for n in ['player', 'stud'])
    dst.objects = ['player', 'stud']
for o in dst.objects:
    ref.objects.link(o)
    o['exclude_from_export'] = True
    o.location.x = -12 if o.name == 'player' else -7
    o.location.y = -10
    lo, hi = bounds(o)
    o.location.z -= lo.z
bpy.context.view_layer.update()
assert abs(bpy.data.objects['player'].dimensions.z - 5.719) < .02

# Unpack only what this script reads, under its Unity path.
raw = WORK / 'raw'
shutil.rmtree(raw, ignore_errors=True)
listed, unpacked = [], []
with tarfile.open(PACKAGE) as tar:
    members = {m.name.lstrip('./'): m for m in tar.getmembers() if m.isfile()}
    for member_key, m in members.items():
        if member_key.endswith('/pathname'):
            path = tar.extractfile(m).read().decode('utf-8').splitlines()[0].strip()
            listed.append(path)
            asset = members.get(member_key[:-len('pathname')] + 'asset')
            if asset and wanted(path):
                out = raw / path
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(tar.extractfile(asset).read())
                unpacked.append(path)


def import_fbx(path):
    """The mesh objects of one FBX at their world placement, unparented; empties and other helpers removed."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(path), use_image_search=False)
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    meshes = [o for o in new if o.type == 'MESH']
    for o in meshes:
        world = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = world
        o.data = o.data.copy()
    for o in new:
        if o.type != 'MESH':
            bpy.data.objects.remove(o, do_unlink=True)
    assert meshes, ('no mesh in', path)
    return meshes


def colour_uv(o, name):
    """One colour UV per mesh under one name, so joined parts do not get an empty (0,0) layer."""
    layers = o.data.uv_layers
    uv = layers.get(name) or layers.active or (layers[0] if len(layers) else layers.new(name=name))
    uv.name = name
    layers.active = uv
    uv.active_render = True
    for other in [l for l in layers if l.name != name]:
        layers.remove(other)


def palette_material(png, name, **settings):
    """A material on a packed source palette, sampled Closest so the colour cells stay crisp."""
    image = bpy.data.images.get(name)
    if image is None:
        image = bpy.data.images.load(str(png))
        image.name = name
        image.pack()
        shutil.copyfile(png, S_EXPORT / f'{name}.png')
        textures[image.name] = f'{name}.png'
    material = bpy.data.materials.new(settings.pop('material', name))
    material.use_nodes = True
    bsdf = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    tex = material.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image = image
    tex.interpolation = 'Closest'
    material.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = settings.get('roughness', .85)
    bsdf.inputs['Metallic'].default_value = settings.get('metallic', 0)
    if settings.get('emission'):
        material.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = settings['emission']
    if settings.get('alpha'):
        bsdf.inputs['Alpha'].default_value = settings['alpha']
    return material


textures = {}
cats = {cat: collection(cat) for cat in sorted(set(n[2] for n in names.values()))}
assets = []
conversion = Matrix.Scale(SCALE, 4)
# The pack colours its prefabs with Unity shader graphs. Each colour is rebuilt as a bright crystal colour and a darker
# rock colour (as in the studs.blend import), written into a 16-cell palette so the colour travels with the FBX.
COLOURS = {'Aqua': (.08, .88, .95), 'Blue': (.06, .34, 1), 'Green': (.16, .92, .24), 'Yellow': (1, .72, .05),
           'Fire': (1, .24, .025), 'Red': (1, .045, .09), 'Purple': (.62, .12, 1), 'Light': (.72, .90, 1)}  # linear RGB
prefabs = {p[len(PREFABS):] for p in listed if p.startswith(PREFABS) and p.endswith('.prefab')}
assert prefabs == set(names), ('Source entries changed; review the mapping first', sorted(prefabs ^ set(names)))


def srgb(c):
    return 12.92 * c if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055


cells = []
for rgb in COLOURS.values():
    cells += [rgb, tuple(.10 + .10 * c for c in rgb)]  # crystal, rock
palette_png = raw / 'crystal_palette.png'
image = bpy.data.images.new('crystal_palette', len(cells), 1)
image.pixels = [v for rgb in cells for v in (*map(srgb, rgb), 1)]
image.filepath_raw = str(palette_png)
image.file_format = 'PNG'
image.save()
bpy.data.images.remove(image)
material = palette_material(palette_png, 'crystal_palette', roughness=.3)

# One template per shape: its parts joined, each face remembering whether it is crystal or rock.
templates = {}
for path in sorted(p for p in unpacked if p.startswith(MODELS)):
    parts = import_fbx(raw / path)
    for o in parts:
        attr = o.data.attributes.new('rock', 'INT', 'FACE')
        attr.data.foreach_set('value', [int('rock' in o.name.lower())] * len(o.data.polygons))
        colour_uv(o, 'UVMap')
        o.data.materials.clear()
        o.data.materials.append(material)
    select(parts)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if len(parts) > 1:
        bpy.ops.object.join()
    t = bpy.context.view_layer.objects.active
    for c in list(t.users_collection): c.objects.unlink(t)
    templates[Path(path).stem] = t
for key in sorted(names):
    colour = key.split('/')[0]
    shape = Path(key).stem.rsplit('_', 1)[0]
    o = templates[shape].copy(); o.data = templates[shape].data.copy()
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = conversion
    rock = [0] * len(o.data.polygons); o.data.attributes['rock'].data.foreach_get('value', rock)
    first = list(COLOURS).index(colour) * 2
    uv = o.data.uv_layers['UVMap'].data
    for poly, r in zip(o.data.polygons, rock):
        for i in poly.loop_indices:
            uv[i].uv = ((first + r + .5) / len(cells), .5)
    o.data.attributes.remove(o.data.attributes['rock'])
    select([o])
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    source = f'{rel(PACKAGE)}#{PREFABS}{key}'
    mesh = o.data
    bm = bmesh.new(); bm.from_mesh(mesh)
    loose = [v for v in bm.verts if not v.link_edges]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(mesh); bm.free()
    bpy.context.view_layer.update()
    lo, hi = bounds(o)
    # Bottom support band determines the root.
    points = [o.matrix_world @ v.co for v in mesh.vertices]
    base = [v for v in points if v.z <= lo.z + max((hi.z - lo.z) * .01, .00001)]
    pivot = Vector([(min(v.x for v in base) + max(v.x for v in base)) / 2,
                    (min(v.y for v in base) + max(v.y for v in base)) / 2, lo.z])
    mesh.transform(Matrix.Translation(-pivot) @ o.matrix_world)
    o.matrix_world = Matrix.Identity(4)
    name, chinese, category, keywords = names[key]
    o.name = name; mesh.name = name + '_mesh'
    for c in list(o.users_collection): c.objects.unlink(o)
    cats[category].objects.link(o)
    mesh.calc_loop_triangles()
    lo, hi = bounds(o)
    asset_id = f'{PACK}/{name}'
    o['asset_id'] = asset_id
    o['display_name_zh'] = chinese
    o['source_path'] = source
    o.asset_mark()
    o.asset_data.description = chinese + ' | ' + category
    for tag in [category.split('/')[-1], chinese] + keywords: o.asset_data.tags.new(tag)
    assert len(mesh.vertices) and len(mesh.polygons)
    data = {'asset_id': asset_id, 'name': name, 'display_name': chinese, 'keywords': keywords, 'category': category,
            'source': source, 'dimensions': [round(v, 3) for v in hi - lo],
            'triangles': len(mesh.loop_triangles)}
    assert data['triangles'] <= 20000
    assets.append((o, data))

fbx_options = dict(use_selection=True, object_types={'MESH'}, global_scale=1,
    apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS',
    axis_forward='Z', axis_up='Y', use_mesh_modifiers=True, use_triangles=True,
    mesh_smooth_type='OFF', bake_anim=False, add_leaf_bones=False,
    path_mode='COPY', embed_textures=True, use_custom_props=True)
for o, data in assets:
    select([o]); path = S_EXPORT / (o.name + '.fbx')
    bpy.ops.export_scene.fbx(filepath=str(path), **fbx_options)
    data['output'] = rel(EXPORT / path.name)


# The same model with its colour baked into vertex colours and no material or texture: <name>_vc.fbx, for a game that
# colours meshes by vertex colour (nothing to upload or bind). Each face corner takes the palette pixel under its UV
# (nearest, as the Closest sampling shows it), or its material's flat colour.
def srgb_to_linear(c):
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4


palette_pixels = {}  # image name -> (width, height, pixels): read once, the palettes are shared


def corner_colours(mesh):
    sources = {}
    for index, m in enumerate(mesh.materials):
        nodes = m.node_tree.nodes if m and m.use_nodes else []
        bsdf = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
        tex = next((n for n in nodes if n.type == 'TEX_IMAGE' and n.image), None)
        if bsdf and bsdf.inputs['Base Color'].is_linked:
            tex = next((l.from_node for l in bsdf.inputs['Base Color'].links if l.from_node.type == 'TEX_IMAGE'), tex)
        if bsdf and not bsdf.inputs['Base Color'].is_linked:
            tex = None
        if tex:
            img = tex.image
            if img.name not in palette_pixels:
                palette_pixels[img.name] = (img.size[0], img.size[1], img.pixels[:])
            sources[index] = palette_pixels[img.name]
        else:
            sources[index] = tuple(bsdf.inputs['Base Color'].default_value) if bsdf else tuple(m.diffuse_color if m else (.8, .8, .8, 1))
    uv = mesh.uv_layers.active.uv if mesh.uv_layers.active else None
    out = []
    for poly in mesh.polygons:
        source = sources.get(poly.material_index, (.8, .8, .8, 1))
        for li in poly.loop_indices:
            if len(source) == 4:
                out.extend(source)
            else:
                w, h, px = source
                u, v = uv[li].vector
                k = (min(int(v % 1 * h), h - 1) * w + min(int(u % 1 * w), w - 1)) * 4
                out.extend([srgb_to_linear(px[k]), srgb_to_linear(px[k + 1]), srgb_to_linear(px[k + 2]), px[k + 3]])
    return out


vc_options = dict(fbx_options, colors_type='SRGB', prioritize_active_color=True, path_mode='AUTO', embed_textures=False)
for o, data in assets:
    mesh = o.data.copy()
    colours = corner_colours(mesh)
    for a in list(mesh.color_attributes):
        mesh.color_attributes.remove(a)
    attr = mesh.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    attr.data.foreach_set('color', colours)
    mesh.color_attributes.active_color = attr
    mesh.materials.clear()
    name = o.name
    o.name = name + '__textured'  # the exported object keeps the asset's name
    copy = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(copy)
    copy.matrix_world = o.matrix_world
    for key in o.keys():
        copy[key] = o[key]
    select([copy]); path = S_EXPORT / (name + '_vc.fbx')
    bpy.ops.export_scene.fbx(filepath=str(path), **vc_options)
    data['output_vc'] = rel(EXPORT / path.name)
    bpy.data.objects.remove(copy, do_unlink=True); bpy.data.meshes.remove(mesh)
    o.name = name

# Organize by use: one row band per category.
y = 0
for cat in sorted(cats):
    x = 0; row_depth = 0
    for o, d in [(o, d) for o, d in assets if d['category'] == cat]:
        lo, hi = bounds(o); w = hi.x - lo.x; depth = hi.y - lo.y
        if x > 0 and x + w > 140:
            x = 0; y += row_depth + 10; row_depth = 0
        o.location = (math.ceil(x - lo.x) + .5, math.ceil(y - lo.y) + .5, 0)
        x += math.ceil(w) + 8; row_depth = max(row_depth, depth)
    y += math.ceil(row_depth) + 15
bpy.context.view_layer.update()

# Previews: the reference player beside every asset at the same scale.
preview = collection('Preview_Setup')
cam_data = bpy.data.cameras.new('PreviewCamera')
cam = bpy.data.objects.new('PreviewCamera', cam_data); preview.objects.link(cam)
enum(cam_data, 'type', 'ORTHO'); scene.camera = cam
scene.render.engine = 'CYCLES'
scene.cycles.samples = 12
scene.cycles.use_denoising = True
enum(scene.render, 'threads_mode', 'FIXED')
scene.render.threads = 4
scene.render.resolution_x = 360; scene.render.resolution_y = 360; scene.render.resolution_percentage = 100
enum(scene.render.image_settings, 'file_format', 'PNG')
world = bpy.data.worlds.new('PreviewWorld'); scene.world = world; world.use_nodes = True
background = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
background.inputs['Color'].default_value = (.48, .55, .63, 1)
background.inputs['Strength'].default_value = .7
sun_data = bpy.data.lights.new('PreviewSun', 'SUN'); sun_data.energy = 2.3; sun_data.angle = .25
sun = bpy.data.objects.new('PreviewSun', sun_data); preview.objects.link(sun)
sun.rotation_euler = (.5, -.4, -.5)
for o in scene.objects:
    if o.type == 'MESH': o.hide_render = True
player = bpy.data.objects['player']; player_home = player.matrix_world.copy()
view = Vector((1, -1.6, 1.05)).normalized()
right = Vector((-view.y, view.x, 0)).normalized()
cam.rotation_euler = (-view).to_track_quat('-Z', 'Y').to_euler()
ground_mesh = bpy.data.meshes.new('PreviewGround')
ground_mesh.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
ground = bpy.data.objects.new('PreviewGround', ground_mesh); preview.objects.link(ground)
ground.is_shadow_catcher = True


def corners(ob):
    lo, hi = bounds(ob)
    return [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]


for i, (o, data) in enumerate(assets):
    o.hide_render = False; player.hide_render = False
    lo, hi = bounds(o); center = (lo + hi) / 2
    player.matrix_world = player_home
    bpy.context.view_layer.update()
    plo, phi = bounds(player)
    gap = max(1.0, (hi - lo).length * .08)
    player.location += Vector((center.x - (plo.x + phi.x) / 2, center.y - (plo.y + phi.y) / 2, lo.z - plo.z))
    bpy.context.view_layer.update()
    shift = min(c.dot(right) for c in corners(o)) - gap - max(c.dot(right) for c in corners(player))
    player.location += right * shift
    bpy.context.view_layer.update()
    points = corners(o) + corners(player)
    mid = sum(points, Vector()) / len(points)
    up = view.cross(right).normalized()
    xs = [(p - mid).dot(right) for p in points]; ys = [(p - mid).dot(-up) for p in points]
    cam_mid = mid + right * (max(xs) + min(xs)) / 2 - up * (max(ys) + min(ys)) / 2
    extent = max(max(xs) - min(xs), max(ys) - min(ys))
    cam.location = cam_mid + view * extent * 3
    cam_data.ortho_scale = extent * 1.15
    cam_data.clip_end = max(1000, extent * 10)
    ground.location = (mid.x, mid.y, lo.z); ground.scale = (extent * 4, extent * 4, 1)
    path = S_MODEL / 'previews' / (o.name + '.png')
    scene.render.filepath = str(path)
    if REUSE_PREVIEWS and (MODEL / 'previews' / path.name).exists():
        shutil.copyfile(MODEL / 'previews' / path.name, path)  # the published preview of the same model
    else:
        bpy.ops.render.render(write_still=True)
    with bpy.context.temp_override(id=o):
        bpy.ops.ed.lib_id_load_custom_preview(filepath=str(path))
    data['preview'] = rel(MODEL / 'previews' / path.name)
    o.hide_render = True
    print('PREVIEW', i + 1, len(assets), o.name, flush=True)
player.matrix_world = player_home
bpy.data.objects.remove(ground, do_unlink=True); bpy.data.meshes.remove(ground_mesh)
for o in scene.objects:
    if o.type == 'MESH': o.hide_render = False
preview.hide_viewport = True
select([assets[0][0]])
for img in bpy.data.images:  # textures as seen from the published library
    if img.name in textures:
        img.filepath = '//' + Path(os.path.relpath(EXPORT / textures[img.name], MODEL)).as_posix()
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(S_MODEL / 'library.blend'), relative_remap=False)

catalog = {'pack': PACK, 'kind': 'model', 'title': TITLE, 'source': rel(PACKAGE), 'tool': rel(Path(__file__)),
           'usage': f'FBX 按 roblox/model/{PACK}/readme.html 的设置导入 Studio（Scale Unit = Stud）；'
                    f'或在 Blender 中打开 resource/model/{PACK}/library.blend，从资产浏览器拖用。',
           'blender': bpy.app.version_string, 'reference': rel(REFERENCE), 'master': rel(MODEL / 'library.blend'),
           'processing': {'scale': SCALE, 'units': 'whole pack x1: already at stud scale, 0.1-3.3 studs tall', 'axis': 'FBX import to Z-up',
                          'pivot': 'bottom 1% support-band center', 'material': '16-cell palette (8 colours x crystal/rock, rebuilt from the prefab colours), Closest, embedded and beside the FBX'},
           'studio_import': {'scale_unit': 'Stud', 'world_forward': 'Front', 'world_up': 'Top'},
           'textures': [rel(EXPORT / t) for t in textures.values()],
           'assets': [d for o, d in assets]}
S_CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding='utf-8')

cards = []
for o, d in assets:
    img = Path(os.path.relpath(ROOT / d['preview'], MODEL)).as_posix()
    fbx = Path(os.path.relpath(ROOT / d['output'], MODEL)).as_posix()
    search = html.escape(' '.join([d['display_name'], o.name, d['category']] + d['keywords']))
    cards.append(f'<article data-search="{search}"><img src="{img}" loading="lazy"><h2>{html.escape(d["display_name"])}</h2>'
                 f'<p>{o.name} · {d["category"]}</p><p>{html.escape("、".join(d["keywords"]))}</p><p>{d["triangles"]} triangles · '
                 + ' × '.join(f'{v:.2f}' for v in d['dimensions']) + f'</p><a href="{fbx}">FBX（贴图）</a> · <a href="{fbx[:-4]}_vc.fbx">FBX（顶点色）</a><small>{d["asset_id"]}</small></article>')
readme = Path(os.path.relpath(EXPORT / 'readme.html', MODEL)).as_posix()
page = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>终极水晶（Ultimate Crystal Pack）素材库</title>'
        '<style>body{font:16px system-ui;background:#eef2ee;color:#233b32;margin:28px}header{max-width:1000px;margin:0 auto 30px}input{padding:12px;width:90%;max-width:600px}'
        '.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:20px}article{background:white;padding:15px;border-radius:12px}img{width:100%;border-radius:8px}'
        'h2{font-size:20px}p,small{overflow-wrap:anywhere}small{display:block;font-size:11px;color:#65766c;margin-top:12px}a{color:#14684c}</style>'
        f'<header><h1>终极水晶（Ultimate Crystal Pack）素材库</h1><p>{len(assets)} 件 · 来源 终极水晶（Ultimate Crystal Pack）（Unity 包） · 每个 FBX 在自身落脚原点 · 模型库包含人物与单位方块</p>'
        '<p>尺寸顺序：Blender X / Y / Z，按项目 stud 比例（整包 1 倍，源文件已是 stud 比例：高 0.1–3.3 stud）。预览按单件自动取景，不代表相同缩放。导入时 Scale Unit 选择 Stud。</p>'
        f'<p><a href="library.blend">打开模型库 blend</a> · <a href="{readme}">Roblox 导入说明</a></p>'
        '<input id="search" placeholder="搜索中文名、关键词、英文名或类别"></header><div class="grid">' + ''.join(cards) +
        '</div><script>document.getElementById("search").addEventListener("input",e=>{let q=e.target.value.toLowerCase();'
        'document.querySelectorAll("article").forEach(a=>a.hidden=!a.dataset.search.toLowerCase().includes(q))})</script></html>')
(S_MODEL / 'index.html').write_text(page, encoding='utf-8')

tex_items = ''.join(f'<li><code>{t}</code></li>' for t in textures.values())
readme_page = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
               '<title>终极水晶（Ultimate Crystal Pack） · Roblox 导入说明</title><style>body{margin:0;background:#f4f6f2;color:#18312e;font:16px/1.8 system-ui,"Microsoft YaHei",sans-serif}'
               'main{max-width:900px;margin:auto;padding:40px 30px}code{background:#edf2ed;padding:2px 5px;border-radius:4px}</style></head><body><main>'
               f'<h1>终极水晶（Ultimate Crystal Pack） · Roblox 导入说明</h1><p>本目录含 {len(assets)} 个 FBX（每件一个，位于自身落脚原点）和调色板贴图。资产清单见 <code>catalog/{PACK}.json</code>，预览见 <code>resource/model/{PACK}/index.html</code>。</p>'
               '<p>资源库只负责整理和查找，不上传。上传和 ID 管理由游戏工程负责。</p>'
               '<p>每件有两个 FBX，颜色相同：<code>&lt;名字&gt;.fbx</code> 带 UV 和调色板贴图；<code>&lt;名字&gt;_vc.fbx</code> 把颜色烘焙进顶点色，不带材质和贴图，导入后不用再上传或绑定贴图。</p><h2>Studio 导入</h2><ol><li>用 3D 导入器导入需要的 FBX。</li><li>Scale Unit 选 <strong>Stud</strong>，World Forward 选 <strong>Front</strong>，World Up 选 <strong>Top</strong>。</li>'
               '<li>FBX 已内嵌贴图；如未识别颜色，用本目录的贴图作为基础色。</li><li>检查尺寸、颜色、底部位置和朝向，再按需要设置 Anchored 和碰撞。</li></ol>'
               f'<h2>贴图</h2><ul>{tex_items}</ul></main></body></html>')
(S_EXPORT / 'readme.html').write_text(readme_page, encoding='utf-8')

# Check the stage before anything published is touched.
for o, d in assets:
    for key, folder in (('output', S_EXPORT), ('preview', S_MODEL / 'previews')):
        assert (folder / Path(d[key]).name).exists(), ('not built', d[key])
for t in textures.values():
    assert (S_EXPORT / t).exists()
assert (S_MODEL / 'library.blend').exists()
assert len([q for q in S_EXPORT.glob('*.fbx') if not q.stem.endswith('_vc')]) == len(list(S_EXPORT.glob('*_vc.fbx'))) == len(assets) == len(names)
if STAGE_ONLY:
    print('STAGE_ONLY', len(assets), 'assets', flush=True)
    sys.exit(0)
assert len(list((S_MODEL / 'previews').glob('*.png'))) == len(assets)
sys.path.insert(0, str(ROOT / 'tools'))
from publish import publish
publish(dirs=[(S_EXPORT, EXPORT), (S_MODEL, MODEL)], files=[(S_CATALOG, CATALOG)])
import runpy
runpy.run_path(str(ROOT / 'tools/build_browse.py'))['build']()
print('EXPORT_COMPLETE', len(assets), 'assets', flush=True)
