"""Blender background entry point for the Vegetation 2 pack (ithappy). See vegetation_2.html.

blender --background --factory-startup --python-exit-code 1 --python tools/model/parsers/vegetation_2.py [-- --stage-only]
Reads source/model/Vegetation_2/Vegetation 2 - Low Poly 3D Models Pack 2.1.unitypackage: every FBX under Meshes/ is one
asset (504; Meshes/frame.fbx, the display frame, and the demonstration scenes are left out; the prefabs only wrap the
same FBX). Writes resource/model/vegetation_2/, roblox/model/vegetation_2/ and catalog/vegetation_2.json, built in
tools/work/vegetation_2/stage/ and published at once (tools/publish.py). --stage-only stops before publishing.
"""
import html, json, math, os, re, shutil, sys, tarfile
from pathlib import Path
import bpy, bmesh
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
REFERENCE = ROOT / 'tools/model/reference.blend'
SOURCE = ROOT / 'source/model/Vegetation_2'
PACKAGE = SOURCE / 'Vegetation 2 - Low Poly 3D Models Pack 2.1.unitypackage'
MESHES = 'Assets/ithappy/Vegetation_2/Meshes/'
PALETTE = 'Assets/ithappy/Vegetation_2/Textures/Texture.png'  # one palette for the whole pack
PACK = 'vegetation_2'
TITLE = 'Vegetation 2 - Low Poly 3D Models Pack 2.1'
MODEL = ROOT / 'resource/model' / PACK
# --reuse-previews: take the published previews instead of rendering them again (the models must be unchanged)
REUSE_PREVIEWS = '--reuse-previews' in sys.argv
EXPORT = ROOT / 'roblox/model' / PACK
CATALOG = ROOT / 'catalog' / f'{PACK}.json'
SCALE = 2.0  # one scale for the whole pack, as in the studs.blend import: ordinary trees come out ~13-25 studs beside
            # the 5.719-stud player, the biggest ~31 studs; saplings, bushes and big trees keep their relative sizes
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
 'acacia/acacia_001.fbx': ('acacia_001', '金合欢树 01', 'Nature/Tree', ['树', '金合欢', '热带', '草原', '树木']),
 'acacia/acacia_002.fbx': ('acacia_002', '金合欢树 02', 'Nature/Tree', ['树', '金合欢', '热带', '草原', '树木']),
 'acacia/acacia_003.fbx': ('acacia_003', '金合欢树 03', 'Nature/Tree', ['树', '金合欢', '热带', '草原', '树木']),
 'acacia/acacia_004.fbx': ('acacia_004', '金合欢树 04', 'Nature/Tree', ['树', '金合欢', '热带', '草原', '树木']),
 'acacia/acacia_005.fbx': ('acacia_005', '金合欢树 05', 'Nature/Tree', ['树', '金合欢', '热带', '草原', '树木']),
 'acacia/acacia_006.fbx': ('acacia_006', '金合欢树 06', 'Nature/Tree', ['树', '金合欢', '热带', '草原', '树木']),
 'acacia/acacia_007.fbx': ('acacia_007', '金合欢树 07', 'Nature/Tree', ['树', '金合欢', '热带', '草原', '树木']),
 'acacia/baobab_001.fbx': ('baobab_001', '猴面包树 01', 'Nature/Tree', ['树', '猴面包树', '热带', '草原', '树木']),
 'bamboo/bamboo_001.fbx': ('bamboo_001', '竹子 01', 'Nature/Plant', ['竹子', '竹林', '植物', '东方']),
 'bamboo/bamboo_002.fbx': ('bamboo_002', '竹子 02', 'Nature/Plant', ['竹子', '竹林', '植物', '东方']),
 'bamboo/bamboo_003.fbx': ('bamboo_003', '竹子 03', 'Nature/Plant', ['竹子', '竹林', '植物', '东方']),
 'bamboo/bamboo_004.fbx': ('bamboo_004', '竹子 04', 'Nature/Plant', ['竹子', '竹林', '植物', '东方']),
 'bamboo/bamboo_005.fbx': ('bamboo_005', '竹子 05', 'Nature/Plant', ['竹子', '竹林', '植物', '东方']),
 'bamboo/bamboo_006.fbx': ('bamboo_006', '竹子 06', 'Nature/Plant', ['竹子', '竹林', '植物', '东方']),
 'bamboo/bamboo_007.fbx': ('bamboo_007', '竹子 07', 'Nature/Plant', ['竹子', '竹林', '植物', '东方']),
 'bamboo/bamboo_009.fbx': ('bamboo_009', '竹子 09', 'Nature/Plant', ['竹子', '竹林', '植物', '东方']),
 'bamboo/bamboo_012.fbx': ('bamboo_012', '竹子 12', 'Nature/Plant', ['竹子', '竹林', '植物', '东方']),
 'bamboo/bamboo_013.fbx': ('bamboo_013', '竹子 13', 'Nature/Plant', ['竹子', '竹林', '植物', '东方']),
 'big_fabulous_tree/big_fabulous_tree_001.fbx': ('big_fabulous_tree_001', '巨型童话树 01', 'Nature/Tree', ['树', '童话树', '巨树', '魔法', '奇幻']),
 'big_fabulous_tree/big_fabulous_tree_002.fbx': ('big_fabulous_tree_002', '巨型童话树 02', 'Nature/Tree', ['树', '童话树', '巨树', '魔法', '奇幻']),
 'big_fabulous_tree/big_fabulous_tree_003.fbx': ('big_fabulous_tree_003', '巨型童话树 03', 'Nature/Tree', ['树', '童话树', '巨树', '魔法', '奇幻']),
 'big_fabulous_tree/big_fabulous_tree_004.fbx': ('big_fabulous_tree_004', '巨型童话树 04', 'Nature/Tree', ['树', '童话树', '巨树', '魔法', '奇幻']),
 'big_fabulous_tree/big_fabulous_tree_005.fbx': ('big_fabulous_tree_005', '巨型童话树 05', 'Nature/Tree', ['树', '童话树', '巨树', '魔法', '奇幻']),
 'big_fabulous_tree/big_fabulous_tree_006.fbx': ('big_fabulous_tree_006', '巨型童话树 06', 'Nature/Tree', ['树', '童话树', '巨树', '魔法', '奇幻']),
 'big_fabulous_tree/big_fabulous_tree_007.fbx': ('big_fabulous_tree_007', '巨型童话树 07', 'Nature/Tree', ['树', '童话树', '巨树', '魔法', '奇幻']),
 'big_fabulous_tree/big_fabulous_tree_008.fbx': ('big_fabulous_tree_008', '巨型童话树 08', 'Nature/Tree', ['树', '童话树', '巨树', '魔法', '奇幻']),
 'big_fabulous_tree/big_fabulous_tree_009.fbx': ('big_fabulous_tree_009', '巨型童话树 09', 'Nature/Tree', ['树', '童话树', '巨树', '魔法', '奇幻']),
 'bush/bush_001.fbx': ('bush_001', '灌木 01', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_002.fbx': ('bush_002', '灌木 02', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_003.fbx': ('bush_003', '灌木 03', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_004.fbx': ('bush_004', '灌木 04', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_005.fbx': ('bush_005', '灌木 05', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_006.fbx': ('bush_006', '灌木 06', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_007.fbx': ('bush_007', '灌木 07', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_008.fbx': ('bush_008', '灌木 08', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_009.fbx': ('bush_009', '灌木 09', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_010.fbx': ('bush_010', '灌木 10', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_011.fbx': ('bush_011', '灌木 11', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_012.fbx': ('bush_012', '灌木 12', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_013.fbx': ('bush_013', '灌木 13', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_014.fbx': ('bush_014', '灌木 14', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_015.fbx': ('bush_015', '灌木 15', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_016.fbx': ('bush_016', '灌木 16', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_017.fbx': ('bush_017', '灌木 17', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_018.fbx': ('bush_018', '灌木 18', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_019.fbx': ('bush_019', '灌木 19', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_020.fbx': ('bush_020', '灌木 20', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_021.fbx': ('bush_021', '灌木 21', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_022.fbx': ('bush_022', '灌木 22', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_023.fbx': ('bush_023', '灌木 23', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_024.fbx': ('bush_024', '灌木 24', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'bush/bush_025.fbx': ('bush_025', '灌木 25', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化']),
 'deadwood/deadwood_001.fbx': ('deadwood_001', '枯树 01', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_002.fbx': ('deadwood_002', '枯树 02', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_003.fbx': ('deadwood_003', '枯树 03', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_004.fbx': ('deadwood_004', '枯树 04', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_005.fbx': ('deadwood_005', '枯树 05', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_006.fbx': ('deadwood_006', '枯树 06', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_007.fbx': ('deadwood_007', '枯树 07', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_008.fbx': ('deadwood_008', '枯树 08', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_009.fbx': ('deadwood_009', '枯树 09', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_010.fbx': ('deadwood_010', '枯树 10', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_011.fbx': ('deadwood_011', '枯树 11', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_012.fbx': ('deadwood_012', '枯树 12', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_013.fbx': ('deadwood_013', '枯树 13', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_014.fbx': ('deadwood_014', '枯树 14', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_015.fbx': ('deadwood_015', '枯树 15', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_016.fbx': ('deadwood_016', '枯树 16', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_017.fbx': ('deadwood_017', '枯树 17', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_018.fbx': ('deadwood_018', '枯树 18', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_019.fbx': ('deadwood_019', '枯树 19', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_020.fbx': ('deadwood_020', '枯树 20', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_021.fbx': ('deadwood_021', '枯树 21', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_022.fbx': ('deadwood_022', '枯树 22', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_023.fbx': ('deadwood_023', '枯树 23', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_024.fbx': ('deadwood_024', '枯树 24', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_025.fbx': ('deadwood_025', '枯树 25', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_026.fbx': ('deadwood_026', '枯树 26', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_027.fbx': ('deadwood_027', '枯树 27', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_028.fbx': ('deadwood_028', '枯树 28', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_029.fbx': ('deadwood_029', '枯树 29', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_030.fbx': ('deadwood_030', '枯树 30', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_031.fbx': ('deadwood_031', '枯树 31', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood/deadwood_032.fbx': ('deadwood_032', '枯树 32', 'Nature/Tree', ['树', '枯树', '死树', '荒野', '枯木']),
 'deadwood_snow/deadwood_snow_001.fbx': ('deadwood_snow_001', '雪地枯树 01', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_002.fbx': ('deadwood_snow_002', '雪地枯树 02', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_003.fbx': ('deadwood_snow_003', '雪地枯树 03', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_004.fbx': ('deadwood_snow_004', '雪地枯树 04', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_005.fbx': ('deadwood_snow_005', '雪地枯树 05', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_006.fbx': ('deadwood_snow_006', '雪地枯树 06', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_007.fbx': ('deadwood_snow_007', '雪地枯树 07', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_008.fbx': ('deadwood_snow_008', '雪地枯树 08', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_009.fbx': ('deadwood_snow_009', '雪地枯树 09', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_010.fbx': ('deadwood_snow_010', '雪地枯树 10', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_011.fbx': ('deadwood_snow_011', '雪地枯树 11', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_012.fbx': ('deadwood_snow_012', '雪地枯树 12', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_013.fbx': ('deadwood_snow_013', '雪地枯树 13', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_014.fbx': ('deadwood_snow_014', '雪地枯树 14', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_015.fbx': ('deadwood_snow_015', '雪地枯树 15', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_016.fbx': ('deadwood_snow_016', '雪地枯树 16', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_017.fbx': ('deadwood_snow_017', '雪地枯树 17', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_018.fbx': ('deadwood_snow_018', '雪地枯树 18', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_019.fbx': ('deadwood_snow_019', '雪地枯树 19', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_020.fbx': ('deadwood_snow_020', '雪地枯树 20', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_021.fbx': ('deadwood_snow_021', '雪地枯树 21', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_022.fbx': ('deadwood_snow_022', '雪地枯树 22', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_023.fbx': ('deadwood_snow_023', '雪地枯树 23', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'deadwood_snow/deadwood_snow_024.fbx': ('deadwood_snow_024', '雪地枯树 24', 'Nature/Tree', ['树', '枯树', '雪', '冬天', '积雪']),
 'fabulous_deadwood/fabulous_deadwood_001.fbx': ('fabulous_deadwood_001', '童话枯树 01', 'Nature/Tree', ['树', '枯树', '童话', '奇幻', '魔法']),
 'fabulous_deadwood/fabulous_deadwood_002.fbx': ('fabulous_deadwood_002', '童话枯树 02', 'Nature/Tree', ['树', '枯树', '童话', '奇幻', '魔法']),
 'fabulous_deadwood/fabulous_deadwood_003.fbx': ('fabulous_deadwood_003', '童话枯树 03', 'Nature/Tree', ['树', '枯树', '童话', '奇幻', '魔法']),
 'fabulous_deadwood/fabulous_deadwood_004.fbx': ('fabulous_deadwood_004', '童话枯树 04', 'Nature/Tree', ['树', '枯树', '童话', '奇幻', '魔法']),
 'fabulous_deadwood/fabulous_deadwood_005.fbx': ('fabulous_deadwood_005', '童话枯树 05', 'Nature/Tree', ['树', '枯树', '童话', '奇幻', '魔法']),
 'fabulous_deadwood/fabulous_deadwood_006.fbx': ('fabulous_deadwood_006', '童话枯树 06', 'Nature/Tree', ['树', '枯树', '童话', '奇幻', '魔法']),
 'fabulous_deadwood/fabulous_deadwood_007.fbx': ('fabulous_deadwood_007', '童话枯树 07', 'Nature/Tree', ['树', '枯树', '童话', '奇幻', '魔法']),
 'fabulous_deadwood/fabulous_deadwood_008.fbx': ('fabulous_deadwood_008', '童话枯树 08', 'Nature/Tree', ['树', '枯树', '童话', '奇幻', '魔法']),
 'fabulous_deadwood/fabulous_deadwood_009.fbx': ('fabulous_deadwood_009', '童话枯树 09', 'Nature/Tree', ['树', '枯树', '童话', '奇幻', '魔法']),
 'fabulous_deadwood/fabulous_deadwood_010.fbx': ('fabulous_deadwood_010', '童话枯树 10', 'Nature/Tree', ['树', '枯树', '童话', '奇幻', '魔法']),
 'fabulous_deadwood/fabulous_deadwood_011.fbx': ('fabulous_deadwood_011', '童话枯树 11', 'Nature/Tree', ['树', '枯树', '童话', '奇幻', '魔法']),
 'fabulous_deadwood/fabulous_deadwood_012.fbx': ('fabulous_deadwood_012', '童话枯树 12', 'Nature/Tree', ['树', '枯树', '童话', '奇幻', '魔法']),
 'fabulous_deadwood/fabulous_deadwood_013.fbx': ('fabulous_deadwood_013', '童话枯树 13', 'Nature/Tree', ['树', '枯树', '童话', '奇幻', '魔法']),
 'fabulous_deadwood/fabulous_deadwood_014.fbx': ('fabulous_deadwood_014', '童话枯树 14', 'Nature/Tree', ['树', '枯树', '童话', '奇幻', '魔法']),
 'fabulous_deadwood/fabulous_deadwood_015.fbx': ('fabulous_deadwood_015', '童话枯树 15', 'Nature/Tree', ['树', '枯树', '童话', '奇幻', '魔法']),
 'fabulous_deadwood/fabulous_deadwood_016.fbx': ('fabulous_deadwood_016', '童话枯树 16', 'Nature/Tree', ['树', '枯树', '童话', '奇幻', '魔法']),
 'fabulous_deadwood/fabulous_deadwood_017.fbx': ('fabulous_deadwood_017', '童话枯树 17', 'Nature/Tree', ['树', '枯树', '童话', '奇幻', '魔法']),
 'fabulous_mushroom/fabulous_mushroom_003.fbx': ('fabulous_mushroom_003', '童话蘑菇 03', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_004.fbx': ('fabulous_mushroom_004', '童话蘑菇 04', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_005.fbx': ('fabulous_mushroom_005', '童话蘑菇 05', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_006.fbx': ('fabulous_mushroom_006', '童话蘑菇 06', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_007.fbx': ('fabulous_mushroom_007', '童话蘑菇 07', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_008.fbx': ('fabulous_mushroom_008', '童话蘑菇 08', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_009.fbx': ('fabulous_mushroom_009', '童话蘑菇 09', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_010.fbx': ('fabulous_mushroom_010', '童话蘑菇 10', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_011.fbx': ('fabulous_mushroom_011', '童话蘑菇 11', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_012.fbx': ('fabulous_mushroom_012', '童话蘑菇 12', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_013.fbx': ('fabulous_mushroom_013', '童话蘑菇 13', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_014.fbx': ('fabulous_mushroom_014', '童话蘑菇 14', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_015.fbx': ('fabulous_mushroom_015', '童话蘑菇 15', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_016.fbx': ('fabulous_mushroom_016', '童话蘑菇 16', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_017.fbx': ('fabulous_mushroom_017', '童话蘑菇 17', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_018.fbx': ('fabulous_mushroom_018', '童话蘑菇 18', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_019.fbx': ('fabulous_mushroom_019', '童话蘑菇 19', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_020.fbx': ('fabulous_mushroom_020', '童话蘑菇 20', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_021.fbx': ('fabulous_mushroom_021', '童话蘑菇 21', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_022.fbx': ('fabulous_mushroom_022', '童话蘑菇 22', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_023.fbx': ('fabulous_mushroom_023', '童话蘑菇 23', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_024.fbx': ('fabulous_mushroom_024', '童话蘑菇 24', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_025.fbx': ('fabulous_mushroom_025', '童话蘑菇 25', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_026.fbx': ('fabulous_mushroom_026', '童话蘑菇 26', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_027.fbx': ('fabulous_mushroom_027', '童话蘑菇 27', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_028.fbx': ('fabulous_mushroom_028', '童话蘑菇 28', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_029.fbx': ('fabulous_mushroom_029', '童话蘑菇 29', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_030.fbx': ('fabulous_mushroom_030', '童话蘑菇 30', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_031.fbx': ('fabulous_mushroom_031', '童话蘑菇 31', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_032.fbx': ('fabulous_mushroom_032', '童话蘑菇 32', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_033.fbx': ('fabulous_mushroom_033', '童话蘑菇 33', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_034.fbx': ('fabulous_mushroom_034', '童话蘑菇 34', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_035.fbx': ('fabulous_mushroom_035', '童话蘑菇 35', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_036.fbx': ('fabulous_mushroom_036', '童话蘑菇 36', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_037.fbx': ('fabulous_mushroom_037', '童话蘑菇 37', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_038.fbx': ('fabulous_mushroom_038', '童话蘑菇 38', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_039.fbx': ('fabulous_mushroom_039', '童话蘑菇 39', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_040.fbx': ('fabulous_mushroom_040', '童话蘑菇 40', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_041.fbx': ('fabulous_mushroom_041', '童话蘑菇 41', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_042.fbx': ('fabulous_mushroom_042', '童话蘑菇 42', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_043.fbx': ('fabulous_mushroom_043', '童话蘑菇 43', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_044.fbx': ('fabulous_mushroom_044', '童话蘑菇 44', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_045.fbx': ('fabulous_mushroom_045', '童话蘑菇 45', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_mushroom/fabulous_mushroom_046.fbx': ('fabulous_mushroom_046', '童话蘑菇 46', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'fabulous_plant/fabulous_plant_001.fbx': ('fabulous_plant_001', '童话植物 01', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_002.fbx': ('fabulous_plant_002', '童话植物 02', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_004.fbx': ('fabulous_plant_004', '童话植物 04', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_005.fbx': ('fabulous_plant_005', '童话植物 05', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_006.fbx': ('fabulous_plant_006', '童话植物 06', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_007.fbx': ('fabulous_plant_007', '童话植物 07', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_008.fbx': ('fabulous_plant_008', '童话植物 08', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_009.fbx': ('fabulous_plant_009', '童话植物 09', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_010.fbx': ('fabulous_plant_010', '童话植物 10', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_011.fbx': ('fabulous_plant_011', '童话植物 11', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_012.fbx': ('fabulous_plant_012', '童话植物 12', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_013.fbx': ('fabulous_plant_013', '童话植物 13', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_014.fbx': ('fabulous_plant_014', '童话植物 14', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_015.fbx': ('fabulous_plant_015', '童话植物 15', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_016.fbx': ('fabulous_plant_016', '童话植物 16', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_017.fbx': ('fabulous_plant_017', '童话植物 17', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_018.fbx': ('fabulous_plant_018', '童话植物 18', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_019.fbx': ('fabulous_plant_019', '童话植物 19', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_020.fbx': ('fabulous_plant_020', '童话植物 20', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_021.fbx': ('fabulous_plant_021', '童话植物 21', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_022.fbx': ('fabulous_plant_022', '童话植物 22', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_023.fbx': ('fabulous_plant_023', '童话植物 23', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_024.fbx': ('fabulous_plant_024', '童话植物 24', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_025.fbx': ('fabulous_plant_025', '童话植物 25', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_026.fbx': ('fabulous_plant_026', '童话植物 26', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_030.fbx': ('fabulous_plant_030', '童话植物 30', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_031.fbx': ('fabulous_plant_031', '童话植物 31', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_032.fbx': ('fabulous_plant_032', '童话植物 32', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_033.fbx': ('fabulous_plant_033', '童话植物 33', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_034.fbx': ('fabulous_plant_034', '童话植物 34', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_035.fbx': ('fabulous_plant_035', '童话植物 35', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_036.fbx': ('fabulous_plant_036', '童话植物 36', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_037.fbx': ('fabulous_plant_037', '童话植物 37', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_038.fbx': ('fabulous_plant_038', '童话植物 38', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_039.fbx': ('fabulous_plant_039', '童话植物 39', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_040.fbx': ('fabulous_plant_040', '童话植物 40', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_041.fbx': ('fabulous_plant_041', '童话植物 41', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_043.fbx': ('fabulous_plant_043', '童话植物 43', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_044.fbx': ('fabulous_plant_044', '童话植物 44', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_plant/fabulous_plant_045.fbx': ('fabulous_plant_045', '童话植物 45', 'Nature/Plant', ['植物', '童话', '奇幻', '魔法', '花草']),
 'fabulous_tree/fabulous_tree_001.fbx': ('fabulous_tree_001', '童话树 01', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_002.fbx': ('fabulous_tree_002', '童话树 02', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_003.fbx': ('fabulous_tree_003', '童话树 03', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_004.fbx': ('fabulous_tree_004', '童话树 04', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_005.fbx': ('fabulous_tree_005', '童话树 05', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_006.fbx': ('fabulous_tree_006', '童话树 06', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_007.fbx': ('fabulous_tree_007', '童话树 07', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_008.fbx': ('fabulous_tree_008', '童话树 08', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_009.fbx': ('fabulous_tree_009', '童话树 09', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_010.fbx': ('fabulous_tree_010', '童话树 10', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_011.fbx': ('fabulous_tree_011', '童话树 11', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_012.fbx': ('fabulous_tree_012', '童话树 12', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_013.fbx': ('fabulous_tree_013', '童话树 13', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_014.fbx': ('fabulous_tree_014', '童话树 14', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_015.fbx': ('fabulous_tree_015', '童话树 15', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_016.fbx': ('fabulous_tree_016', '童话树 16', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_017.fbx': ('fabulous_tree_017', '童话树 17', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_018.fbx': ('fabulous_tree_018', '童话树 18', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_019.fbx': ('fabulous_tree_019', '童话树 19', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_020.fbx': ('fabulous_tree_020', '童话树 20', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_021.fbx': ('fabulous_tree_021', '童话树 21', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_022.fbx': ('fabulous_tree_022', '童话树 22', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_023.fbx': ('fabulous_tree_023', '童话树 23', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_024.fbx': ('fabulous_tree_024', '童话树 24', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_025.fbx': ('fabulous_tree_025', '童话树 25', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_026.fbx': ('fabulous_tree_026', '童话树 26', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_027.fbx': ('fabulous_tree_027', '童话树 27', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_028.fbx': ('fabulous_tree_028', '童话树 28', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_029.fbx': ('fabulous_tree_029', '童话树 29', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_030.fbx': ('fabulous_tree_030', '童话树 30', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_031.fbx': ('fabulous_tree_031', '童话树 31', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_032.fbx': ('fabulous_tree_032', '童话树 32', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_033.fbx': ('fabulous_tree_033', '童话树 33', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_034.fbx': ('fabulous_tree_034', '童话树 34', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_035.fbx': ('fabulous_tree_035', '童话树 35', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_036.fbx': ('fabulous_tree_036', '童话树 36', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_037.fbx': ('fabulous_tree_037', '童话树 37', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_038.fbx': ('fabulous_tree_038', '童话树 38', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_039.fbx': ('fabulous_tree_039', '童话树 39', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_040.fbx': ('fabulous_tree_040', '童话树 40', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_041.fbx': ('fabulous_tree_041', '童话树 41', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_042.fbx': ('fabulous_tree_042', '童话树 42', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_043.fbx': ('fabulous_tree_043', '童话树 43', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_044.fbx': ('fabulous_tree_044', '童话树 44', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_045.fbx': ('fabulous_tree_045', '童话树 45', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_046.fbx': ('fabulous_tree_046', '童话树 46', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_047.fbx': ('fabulous_tree_047', '童话树 47', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_048.fbx': ('fabulous_tree_048', '童话树 48', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_049.fbx': ('fabulous_tree_049', '童话树 49', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_050.fbx': ('fabulous_tree_050', '童话树 50', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_051.fbx': ('fabulous_tree_051', '童话树 51', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_052.fbx': ('fabulous_tree_052', '童话树 52', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_053.fbx': ('fabulous_tree_053', '童话树 53', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_054.fbx': ('fabulous_tree_054', '童话树 54', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_055.fbx': ('fabulous_tree_055', '童话树 55', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_056.fbx': ('fabulous_tree_056', '童话树 56', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_057.fbx': ('fabulous_tree_057', '童话树 57', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_058.fbx': ('fabulous_tree_058', '童话树 58', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_059.fbx': ('fabulous_tree_059', '童话树 59', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_060.fbx': ('fabulous_tree_060', '童话树 60', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_061.fbx': ('fabulous_tree_061', '童话树 61', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_062.fbx': ('fabulous_tree_062', '童话树 62', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_063.fbx': ('fabulous_tree_063', '童话树 63', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_064.fbx': ('fabulous_tree_064', '童话树 64', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_065.fbx': ('fabulous_tree_065', '童话树 65', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_066.fbx': ('fabulous_tree_066', '童话树 66', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_067.fbx': ('fabulous_tree_067', '童话树 67', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_068.fbx': ('fabulous_tree_068', '童话树 68', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_069.fbx': ('fabulous_tree_069', '童话树 69', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_070.fbx': ('fabulous_tree_070', '童话树 70', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fabulous_tree/fabulous_tree_071.fbx': ('fabulous_tree_071', '童话树 71', 'Nature/Tree', ['树', '童话树', '奇幻', '魔法', '树木']),
 'fir/fir_001.fbx': ('fir_001', '冷杉 01', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_002.fbx': ('fir_002', '冷杉 02', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_003.fbx': ('fir_003', '冷杉 03', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_004.fbx': ('fir_004', '冷杉 04', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_005.fbx': ('fir_005', '冷杉 05', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_006.fbx': ('fir_006', '冷杉 06', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_007.fbx': ('fir_007', '冷杉 07', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_008.fbx': ('fir_008', '冷杉 08', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_009.fbx': ('fir_009', '冷杉 09', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_010.fbx': ('fir_010', '冷杉 10', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_011.fbx': ('fir_011', '冷杉 11', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_012.fbx': ('fir_012', '冷杉 12', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_013.fbx': ('fir_013', '冷杉 13', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_014.fbx': ('fir_014', '冷杉 14', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_015.fbx': ('fir_015', '冷杉 15', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_016.fbx': ('fir_016', '冷杉 16', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_017.fbx': ('fir_017', '冷杉 17', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_018.fbx': ('fir_018', '冷杉 18', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_019.fbx': ('fir_019', '冷杉 19', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_020.fbx': ('fir_020', '冷杉 20', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_021.fbx': ('fir_021', '冷杉 21', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_022.fbx': ('fir_022', '冷杉 22', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_023.fbx': ('fir_023', '冷杉 23', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_024.fbx': ('fir_024', '冷杉 24', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_025.fbx': ('fir_025', '冷杉 25', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_026.fbx': ('fir_026', '冷杉 26', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_027.fbx': ('fir_027', '冷杉 27', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_028.fbx': ('fir_028', '冷杉 28', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_029.fbx': ('fir_029', '冷杉 29', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_030.fbx': ('fir_030', '冷杉 30', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_031.fbx': ('fir_031', '冷杉 31', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_032.fbx': ('fir_032', '冷杉 32', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_033.fbx': ('fir_033', '冷杉 33', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_034.fbx': ('fir_034', '冷杉 34', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_035.fbx': ('fir_035', '冷杉 35', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_036.fbx': ('fir_036', '冷杉 36', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_037.fbx': ('fir_037', '冷杉 37', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_038.fbx': ('fir_038', '冷杉 38', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_039.fbx': ('fir_039', '冷杉 39', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_040.fbx': ('fir_040', '冷杉 40', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_041.fbx': ('fir_041', '冷杉 41', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_042.fbx': ('fir_042', '冷杉 42', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_043.fbx': ('fir_043', '冷杉 43', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_044.fbx': ('fir_044', '冷杉 44', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_045.fbx': ('fir_045', '冷杉 45', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_046.fbx': ('fir_046', '冷杉 46', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_047.fbx': ('fir_047', '冷杉 47', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_048.fbx': ('fir_048', '冷杉 48', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_049.fbx': ('fir_049', '冷杉 49', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_050.fbx': ('fir_050', '冷杉 50', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_051.fbx': ('fir_051', '冷杉 51', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_052.fbx': ('fir_052', '冷杉 52', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_053.fbx': ('fir_053', '冷杉 53', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_054.fbx': ('fir_054', '冷杉 54', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_055.fbx': ('fir_055', '冷杉 55', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_056.fbx': ('fir_056', '冷杉 56', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_057.fbx': ('fir_057', '冷杉 57', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_058.fbx': ('fir_058', '冷杉 58', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_059.fbx': ('fir_059', '冷杉 59', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_060.fbx': ('fir_060', '冷杉 60', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_061.fbx': ('fir_061', '冷杉 61', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_062.fbx': ('fir_062', '冷杉 62', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir/fir_063.fbx': ('fir_063', '冷杉 63', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '森林']),
 'fir_snow/fir_snow_001.fbx': ('fir_snow_001', '雪地冷杉 01', 'Nature/Tree', ['树', '冷杉', '针叶树', '雪', '冬天']),
 'fir_snow/fir_snow_002.fbx': ('fir_snow_002', '雪地冷杉 02', 'Nature/Tree', ['树', '冷杉', '针叶树', '雪', '冬天']),
 'fir_snow/fir_snow_003.fbx': ('fir_snow_003', '雪地冷杉 03', 'Nature/Tree', ['树', '冷杉', '针叶树', '雪', '冬天']),
 'fir_snow/fir_snow_004.fbx': ('fir_snow_004', '雪地冷杉 04', 'Nature/Tree', ['树', '冷杉', '针叶树', '雪', '冬天']),
 'fir_snow/fir_snow_005.fbx': ('fir_snow_005', '雪地冷杉 05', 'Nature/Tree', ['树', '冷杉', '针叶树', '雪', '冬天']),
 'fir_snow/fir_snow_006.fbx': ('fir_snow_006', '雪地冷杉 06', 'Nature/Tree', ['树', '冷杉', '针叶树', '雪', '冬天']),
 'fir_snow/fir_snow_007.fbx': ('fir_snow_007', '雪地冷杉 07', 'Nature/Tree', ['树', '冷杉', '针叶树', '雪', '冬天']),
 'fir_snow/fir_snow_008.fbx': ('fir_snow_008', '雪地冷杉 08', 'Nature/Tree', ['树', '冷杉', '针叶树', '雪', '冬天']),
 'fir_snow/fir_snow_009.fbx': ('fir_snow_009', '雪地冷杉 09', 'Nature/Tree', ['树', '冷杉', '针叶树', '雪', '冬天']),
 'fir_snow/fir_snow_010.fbx': ('fir_snow_010', '雪地冷杉 10', 'Nature/Tree', ['树', '冷杉', '针叶树', '雪', '冬天']),
 'fir_snow/fir_snow_011.fbx': ('fir_snow_011', '雪地冷杉 11', 'Nature/Tree', ['树', '冷杉', '针叶树', '雪', '冬天']),
 'fir_snow/fir_snow_012.fbx': ('fir_snow_012', '雪地冷杉 12', 'Nature/Tree', ['树', '冷杉', '针叶树', '雪', '冬天']),
 'fir_snow/fir_snow_013.fbx': ('fir_snow_013', '雪地冷杉 13', 'Nature/Tree', ['树', '冷杉', '针叶树', '雪', '冬天']),
 'fir_snow/fir_snow_014.fbx': ('fir_snow_014', '雪地冷杉 14', 'Nature/Tree', ['树', '冷杉', '针叶树', '雪', '冬天']),
 'fir_snow/fir_snow_015.fbx': ('fir_snow_015', '雪地冷杉 15', 'Nature/Tree', ['树', '冷杉', '针叶树', '雪', '冬天']),
 'fir_snow/fir_snow_016.fbx': ('fir_snow_016', '雪地冷杉 16', 'Nature/Tree', ['树', '冷杉', '针叶树', '雪', '冬天']),
 'palm/palm_001.fbx': ('palm_001', '棕榈树 01', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_002.fbx': ('palm_002', '棕榈树 02', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_003.fbx': ('palm_003', '棕榈树 03', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_004.fbx': ('palm_004', '棕榈树 04', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_005.fbx': ('palm_005', '棕榈树 05', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_006.fbx': ('palm_006', '棕榈树 06', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_007.fbx': ('palm_007', '棕榈树 07', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_008.fbx': ('palm_008', '棕榈树 08', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_009.fbx': ('palm_009', '棕榈树 09', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_010.fbx': ('palm_010', '棕榈树 10', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_011.fbx': ('palm_011', '棕榈树 11', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_012.fbx': ('palm_012', '棕榈树 12', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_013.fbx': ('palm_013', '棕榈树 13', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_014.fbx': ('palm_014', '棕榈树 14', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_015.fbx': ('palm_015', '棕榈树 15', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_016.fbx': ('palm_016', '棕榈树 16', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_017.fbx': ('palm_017', '棕榈树 17', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_018.fbx': ('palm_018', '棕榈树 18', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_019.fbx': ('palm_019', '棕榈树 19', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_020.fbx': ('palm_020', '棕榈树 20', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_021.fbx': ('palm_021', '棕榈树 21', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_022.fbx': ('palm_022', '棕榈树 22', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_023.fbx': ('palm_023', '棕榈树 23', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'palm/palm_024.fbx': ('palm_024', '棕榈树 24', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'pine_tree/pine_tree_001.fbx': ('pine_tree_001', '松树 01', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_002.fbx': ('pine_tree_002', '松树 02', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_003.fbx': ('pine_tree_003', '松树 03', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_004.fbx': ('pine_tree_004', '松树 04', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_005.fbx': ('pine_tree_005', '松树 05', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_006.fbx': ('pine_tree_006', '松树 06', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_007.fbx': ('pine_tree_007', '松树 07', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_008.fbx': ('pine_tree_008', '松树 08', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_009.fbx': ('pine_tree_009', '松树 09', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_010.fbx': ('pine_tree_010', '松树 10', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_011.fbx': ('pine_tree_011', '松树 11', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_012.fbx': ('pine_tree_012', '松树 12', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_013.fbx': ('pine_tree_013', '松树 13', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_014.fbx': ('pine_tree_014', '松树 14', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_015.fbx': ('pine_tree_015', '松树 15', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_016.fbx': ('pine_tree_016', '松树 16', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_017.fbx': ('pine_tree_017', '松树 17', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_018.fbx': ('pine_tree_018', '松树 18', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_019.fbx': ('pine_tree_019', '松树 19', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_020.fbx': ('pine_tree_020', '松树 20', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_021.fbx': ('pine_tree_021', '松树 21', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_022.fbx': ('pine_tree_022', '松树 22', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_023.fbx': ('pine_tree_023', '松树 23', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_024.fbx': ('pine_tree_024', '松树 24', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_025.fbx': ('pine_tree_025', '松树 25', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_026.fbx': ('pine_tree_026', '松树 26', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_027.fbx': ('pine_tree_027', '松树 27', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'pine_tree/pine_tree_028.fbx': ('pine_tree_028', '松树 28', 'Nature/Tree', ['树', '松树', '针叶树', '森林']),
 'plant/cactus_001.fbx': ('cactus_001', '仙人掌 01', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物']),
 'plant/cactus_002.fbx': ('cactus_002', '仙人掌 02', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物']),
 'plant/cactus_003.fbx': ('cactus_003', '仙人掌 03', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物']),
 'plant/cactus_004.fbx': ('cactus_004', '仙人掌 04', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物']),
 'plant/cactus_005.fbx': ('cactus_005', '仙人掌 05', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物']),
 'plant/cactus_006.fbx': ('cactus_006', '仙人掌 06', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物']),
 'plant/cactus_007.fbx': ('cactus_007', '仙人掌 07', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物']),
 'plant/cactus_008.fbx': ('cactus_008', '仙人掌 08', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物']),
 'plant/cactus_009.fbx': ('cactus_009', '仙人掌 09', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物']),
 'plant/cactus_010.fbx': ('cactus_010', '仙人掌 10', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物']),
 'plant/cactus_011.fbx': ('cactus_011', '仙人掌 11', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物']),
 'plant/cactus_012.fbx': ('cactus_012', '仙人掌 12', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物']),
 'plant/cactus_013.fbx': ('cactus_013', '仙人掌 13', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物']),
 'plant/cactus_014.fbx': ('cactus_014', '仙人掌 14', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物']),
 'plant/cactus_015.fbx': ('cactus_015', '仙人掌 15', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物']),
 'plant/fabulous_mushroom_001.fbx': ('fabulous_mushroom_001', '童话蘑菇 01', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'plant/fabulous_mushroom_002.fbx': ('fabulous_mushroom_002', '童话蘑菇 02', 'Nature/Mushroom', ['蘑菇', '童话', '奇幻', '魔法', '菌类']),
 'plant/flower_001.fbx': ('flower_001', '花 01', 'Nature/Flower', ['花', '花朵', '植物', '装饰']),
 'plant/flower_002.fbx': ('flower_002', '花 02', 'Nature/Flower', ['花', '花朵', '植物', '装饰']),
 'plant/flower_003.fbx': ('flower_003', '花 03', 'Nature/Flower', ['花', '花朵', '植物', '装饰']),
 'plant/flower_004.fbx': ('flower_004', '花 04', 'Nature/Flower', ['花', '花朵', '植物', '装饰']),
 'plant/flower_005.fbx': ('flower_005', '花 05', 'Nature/Flower', ['花', '花朵', '植物', '装饰']),
 'plant/flower_006.fbx': ('flower_006', '花 06', 'Nature/Flower', ['花', '花朵', '植物', '装饰']),
 'plant/flower_007.fbx': ('flower_007', '花 07', 'Nature/Flower', ['花', '花朵', '植物', '装饰']),
 'plant/flower_008.fbx': ('flower_008', '花 08', 'Nature/Flower', ['花', '花朵', '植物', '装饰']),
 'plant/flower_009.fbx': ('flower_009', '花 09', 'Nature/Flower', ['花', '花朵', '植物', '装饰']),
 'plant/flower_010.fbx': ('flower_010', '花 10', 'Nature/Flower', ['花', '花朵', '植物', '装饰']),
 'plant/flower_011.fbx': ('flower_011', '花 11', 'Nature/Flower', ['花', '花朵', '植物', '装饰']),
 'plant/grass_001.fbx': ('grass_001', '草丛 01', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'plant/grass_002.fbx': ('grass_002', '草丛 02', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'plant/grass_003.fbx': ('grass_003', '草丛 03', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'plant/grass_004.fbx': ('grass_004', '草丛 04', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'plant/grass_005.fbx': ('grass_005', '草丛 05', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'plant/grass_006.fbx': ('grass_006', '草丛 06', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'plant/grass_007.fbx': ('grass_007', '草丛 07', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'plant/grass_008.fbx': ('grass_008', '草丛 08', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'plant/grass_009.fbx': ('grass_009', '草丛 09', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'plant/grass_010.fbx': ('grass_010', '草丛 10', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'plant/grass_011.fbx': ('grass_011', '草丛 11', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'plant/grass_012.fbx': ('grass_012', '草丛 12', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'plant/grass_013.fbx': ('grass_013', '草丛 13', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'plant/grass_014.fbx': ('grass_014', '草丛 14', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'plant/grass_015.fbx': ('grass_015', '草丛 15', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'plant/grass_016.fbx': ('grass_016', '草丛 16', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'plant/grass_017.fbx': ('grass_017', '草丛 17', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'plant/grass_018.fbx': ('grass_018', '草丛 18', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'plant/grass_019.fbx': ('grass_019', '草丛 19', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'plant/mushroom_001.fbx': ('mushroom_001', '蘑菇 01', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物']),
 'plant/mushroom_002.fbx': ('mushroom_002', '蘑菇 02', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物']),
 'plant/reed_001.fbx': ('reed_001', '芦苇 01', 'Nature/Plant', ['芦苇', '水边', '水生植物', '植物']),
 'plant/reed_002.fbx': ('reed_002', '芦苇 02', 'Nature/Plant', ['芦苇', '水边', '水生植物', '植物']),
 'plant/water_lily_001.fbx': ('water_lily_001', '睡莲 01', 'Nature/Plant', ['睡莲', '荷叶', '水生植物', '池塘']),
 'plant/water_lily_002.fbx': ('water_lily_002', '睡莲 02', 'Nature/Plant', ['睡莲', '荷叶', '水生植物', '池塘']),
 'plant/water_lily_003.fbx': ('water_lily_003', '睡莲 03', 'Nature/Plant', ['睡莲', '荷叶', '水生植物', '池塘']),
 'plant/water_lily_004.fbx': ('water_lily_004', '睡莲 04', 'Nature/Plant', ['睡莲', '荷叶', '水生植物', '池塘']),
 'tree/tree_001.fbx': ('tree_001', '阔叶树 01', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_002.fbx': ('tree_002', '阔叶树 02', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_003.fbx': ('tree_003', '阔叶树 03', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_004.fbx': ('tree_004', '阔叶树 04', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_005.fbx': ('tree_005', '阔叶树 05', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_006.fbx': ('tree_006', '阔叶树 06', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_007.fbx': ('tree_007', '阔叶树 07', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_008.fbx': ('tree_008', '阔叶树 08', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_009.fbx': ('tree_009', '阔叶树 09', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_010.fbx': ('tree_010', '阔叶树 10', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_011.fbx': ('tree_011', '阔叶树 11', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_012.fbx': ('tree_012', '阔叶树 12', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_013.fbx': ('tree_013', '阔叶树 13', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_014.fbx': ('tree_014', '阔叶树 14', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_015.fbx': ('tree_015', '阔叶树 15', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_016.fbx': ('tree_016', '阔叶树 16', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_017.fbx': ('tree_017', '阔叶树 17', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_018.fbx': ('tree_018', '阔叶树 18', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_019.fbx': ('tree_019', '阔叶树 19', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_020.fbx': ('tree_020', '阔叶树 20', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_021.fbx': ('tree_021', '阔叶树 21', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_022.fbx': ('tree_022', '阔叶树 22', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_023.fbx': ('tree_023', '阔叶树 23', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_024.fbx': ('tree_024', '阔叶树 24', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_025.fbx': ('tree_025', '阔叶树 25', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_026.fbx': ('tree_026', '阔叶树 26', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_027.fbx': ('tree_027', '阔叶树 27', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_028.fbx': ('tree_028', '阔叶树 28', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_029.fbx': ('tree_029', '阔叶树 29', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_030.fbx': ('tree_030', '阔叶树 30', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_031.fbx': ('tree_031', '阔叶树 31', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_032.fbx': ('tree_032', '阔叶树 32', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_033.fbx': ('tree_033', '阔叶树 33', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_034.fbx': ('tree_034', '阔叶树 34', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_035.fbx': ('tree_035', '阔叶树 35', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_036.fbx': ('tree_036', '阔叶树 36', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_037.fbx': ('tree_037', '阔叶树 37', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'tree/tree_038.fbx': ('tree_038', '阔叶树 38', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
}
assert len({n[0] for n in names.values()}) == len(names), 'Duplicate names'
assert all(len(n[3]) >= 3 for n in names.values()), 'At least 3 keywords per asset'



def wanted(path):
    return path == PALETTE or path.startswith(MESHES) and path.lower().endswith('.fbx') and path != MESHES + 'frame.fbx'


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
fbx = {p[len(MESHES):] for p in unpacked if p.startswith(MESHES)}
assert fbx == set(names), ('Source entries changed; review the mapping first', sorted(fbx ^ set(names)))
material = palette_material(raw / PALETTE, 'vegetation_palette', roughness=.9)
for key in sorted(names):
    parts = import_fbx(raw / (MESHES + key))
    for o in parts:
        o.matrix_world = conversion @ o.matrix_world
        colour_uv(o, 'UVMap')
        o.data.materials.clear()
        o.data.materials.append(material)
    select(parts)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if len(parts) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    source = f'{rel(PACKAGE)}#{MESHES}{key}'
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
           'processing': {'scale': SCALE, 'units': 'whole pack x2 (studs.blend import): ordinary trees ~13-25 studs', 'axis': 'FBX import to Z-up',
                          'pivot': 'bottom 1% support-band center', 'material': 'one palette material (Textures/Texture.png, Closest), embedded and beside the FBX'},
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
page = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>植物 2（Vegetation 2）素材库</title>'
        '<style>body{font:16px system-ui;background:#eef2ee;color:#233b32;margin:28px}header{max-width:1000px;margin:0 auto 30px}input{padding:12px;width:90%;max-width:600px}'
        '.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:20px}article{background:white;padding:15px;border-radius:12px}img{width:100%;border-radius:8px}'
        'h2{font-size:20px}p,small{overflow-wrap:anywhere}small{display:block;font-size:11px;color:#65766c;margin-top:12px}a{color:#14684c}</style>'
        f'<header><h1>植物 2（Vegetation 2）素材库</h1><p>{len(assets)} 件 · 来源 植物 2（Vegetation 2）（Unity 包） · 每个 FBX 在自身落脚原点 · 模型库包含人物与单位方块</p>'
        '<p>尺寸顺序：Blender X / Y / Z，按项目 stud 比例（整包统一放大 2 倍，与 studs.blend 的导入一致：普通树约 13–25 stud，最大约 31 stud）。预览按单件自动取景，不代表相同缩放。导入时 Scale Unit 选择 Stud。</p>'
        f'<p><a href="library.blend">打开模型库 blend</a> · <a href="{readme}">Roblox 导入说明</a></p>'
        '<input id="search" placeholder="搜索中文名、关键词、英文名或类别"></header><div class="grid">' + ''.join(cards) +
        '</div><script>document.getElementById("search").addEventListener("input",e=>{let q=e.target.value.toLowerCase();'
        'document.querySelectorAll("article").forEach(a=>a.hidden=!a.dataset.search.toLowerCase().includes(q))})</script></html>')
(S_MODEL / 'index.html').write_text(page, encoding='utf-8')

tex_items = ''.join(f'<li><code>{t}</code></li>' for t in textures.values())
readme_page = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
               '<title>植物 2（Vegetation 2） · Roblox 导入说明</title><style>body{margin:0;background:#f4f6f2;color:#18312e;font:16px/1.8 system-ui,"Microsoft YaHei",sans-serif}'
               'main{max-width:900px;margin:auto;padding:40px 30px}code{background:#edf2ed;padding:2px 5px;border-radius:4px}</style></head><body><main>'
               f'<h1>植物 2（Vegetation 2） · Roblox 导入说明</h1><p>本目录含 {len(assets)} 个 FBX（每件一个，位于自身落脚原点）和调色板贴图。资产清单见 <code>catalog/{PACK}.json</code>，预览见 <code>resource/model/{PACK}/index.html</code>。</p>'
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
