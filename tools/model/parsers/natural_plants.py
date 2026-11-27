"""Blender background entry point for the C1832 natural plants pack. See natural_plants.html.

blender --background --factory-startup --python-exit-code 1 --python tools/model/parsers/natural_plants.py
Reads source/model/Natural_Plants/Blend_C1832.blend (821 loose objects named ziran.NNN, laid out in rows;
a tree is a trunk plus a crown) and writes resource/model/natural_plants/, roblox/model/natural_plants/ and
catalog/natural_plants.json, built in tools/work/natural_plants/stage/ and published at once (tools/publish.py).
"""
import html, json, math, os, re, shutil, sys
from pathlib import Path
import bpy, bmesh
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
REFERENCE = ROOT / 'tools/model/reference.blend'
SOURCE = ROOT / 'source/model/Natural_Plants'
BLEND = SOURCE / 'Blend_C1832.blend'
TEXTURE = SOURCE / 'textures/PandaMat.png'
PACK = 'natural_plants'
TITLE = 'C1832 Natural Plants'
MODEL = ROOT / 'resource/model' / PACK
# --reuse-previews: take the published previews instead of rendering them again (the models must be unchanged)
REUSE_PREVIEWS = '--reuse-previews' in sys.argv
EXPORT = ROOT / 'roblox/model' / PACK
CATALOG = ROOT / 'catalog' / f'{PACK}.json'
SCALE = 4.0  # one scale for the whole pack: a 5-unit ground tile becomes 20 studs and its stair steps (0.5) 2 studs,
            # which the 5.719-stud player walks up; trees come out ~10-25 studs, flowers and mushrooms 1-2 studs
STAGE = ROOT / 'tools/work' / PACK / 'stage'
S_MODEL, S_EXPORT, S_CATALOG = STAGE / 'resource', STAGE / 'roblox', STAGE / 'catalog.json'
shutil.rmtree(STAGE, ignore_errors=True)
for p in [S_EXPORT, S_MODEL / 'previews']:
    p.mkdir(parents=True)

# Asset key (first source object of the group, sorted by name) -> (name, Chinese name, category, keywords).
# Names never change once published.
names = {
 'ziran.507': ('shore_tile_001', '岸边地块 01', 'Nature/Terrain', ['地块', '地形', '地面', '岸边', '水', '草地']),
 'ziran.516': ('shore_tile_002', '岸边地块 02', 'Nature/Terrain', ['地块', '地形', '地面', '岸边', '水', '草地']),
 'ziran.136': ('shore_tile_003', '岸边地块 03', 'Nature/Terrain', ['地块', '地形', '地面', '岸边', '水', '草地']),
 'ziran.498': ('canal_tile_001', '水渠地块 01', 'Nature/Terrain', ['地块', '地形', '地面', '水渠', '河道', '水']),
 'ziran.135': ('canal_tile_002', '水渠地块 02', 'Nature/Terrain', ['地块', '地形', '地面', '水渠', '河道', '水']),
 'ziran.134': ('canal_tile_003', '水渠地块 03', 'Nature/Terrain', ['地块', '地形', '地面', '水渠', '河道', '水']),
 'ziran.497': ('canal_tile_004', '水渠地块 04', 'Nature/Terrain', ['地块', '地形', '地面', '水渠', '河道', '水']),
 'ziran.499': ('canal_slope_tile_001', '水渠坡道', 'Nature/Terrain', ['地块', '地形', '地面', '水渠', '坡道', '水']),
 'ziran.159': ('water_tile_001', '水面地块 01', 'Nature/Terrain', ['地块', '地形', '地面', '水面', '水', '湖']),
 'ziran.161': ('water_tile_002', '水面地块 02', 'Nature/Terrain', ['地块', '地形', '地面', '水面', '水', '湖']),
 'ziran.543': ('water_tile_003', '水面地块 03', 'Nature/Terrain', ['地块', '地形', '地面', '水面', '水', '湖']),
 'ziran.158': ('deep_water_tile_001', '深水地块 01', 'Nature/Terrain', ['地块', '地形', '地面', '深水', '水', '湖']),
 'ziran.160': ('deep_water_tile_002', '深水地块 02', 'Nature/Terrain', ['地块', '地形', '地面', '深水', '水', '湖']),
 'ziran.517': ('shore_tile_004', '岸边地块 04', 'Nature/Terrain', ['地块', '地形', '地面', '岸边', '水', '草地']),
 'ziran.139': ('shore_tile_005', '岸边地块 05', 'Nature/Terrain', ['地块', '地形', '地面', '岸边', '水', '草地']),
 'ziran.539': ('shore_tile_006', '岸边地块 06', 'Nature/Terrain', ['地块', '地形', '地面', '岸边', '水', '草地']),
 'ziran.140': ('shore_tile_007', '岸边地块 07', 'Nature/Terrain', ['地块', '地形', '地面', '岸边', '水', '草地']),
 'ziran.538': ('shore_tile_008', '岸边地块 08', 'Nature/Terrain', ['地块', '地形', '地面', '岸边', '水', '草地']),
 'ziran.138': ('shore_tile_009', '岸边地块 09', 'Nature/Terrain', ['地块', '地形', '地面', '岸边', '水', '草地']),
 'ziran.137': ('shore_tile_010', '岸边地块 10', 'Nature/Terrain', ['地块', '地形', '地面', '岸边', '水', '草地']),
 'ziran.525': ('shore_tile_011', '岸边地块 11', 'Nature/Terrain', ['地块', '地形', '地面', '岸边', '水', '草地']),
 'ziran.541': ('shore_tile_012', '岸边地块 12', 'Nature/Terrain', ['地块', '地形', '地面', '岸边', '水', '草地']),
 'ziran.542': ('shore_tile_013', '岸边地块 13', 'Nature/Terrain', ['地块', '地形', '地面', '岸边', '水', '草地']),
 'ziran.522': ('stairs_tile_001', '台阶地块 01', 'Nature/Terrain', ['地块', '地形', '地面', '台阶', '楼梯', '草地']),
 'ziran.513': ('stairs_tile_002', '台阶地块 02', 'Nature/Terrain', ['地块', '地形', '地面', '台阶', '楼梯', '草地']),
 'ziran.512': ('stairs_tile_003', '台阶地块 03', 'Nature/Terrain', ['地块', '地形', '地面', '台阶', '楼梯', '草地']),
 'ziran.511': ('stairs_tile_004', '台阶地块 04', 'Nature/Terrain', ['地块', '地形', '地面', '台阶', '楼梯', '草地']),
 'ziran.514': ('stairs_tile_005', '台阶地块 05', 'Nature/Terrain', ['地块', '地形', '地面', '台阶', '楼梯', '草地']),
 'ziran.524': ('grass_cliff_tile_001', '草地崖块 01', 'Nature/Terrain', ['地块', '地形', '地面', '悬崖', '高台', '草地']),
 'ziran.526': ('grass_cliff_tile_002', '草地崖块 02', 'Nature/Terrain', ['地块', '地形', '地面', '悬崖', '高台', '草地']),
 'ziran.529': ('grass_slope_tile_001', '草坡地块 01', 'Nature/Terrain', ['地块', '地形', '地面', '斜坡', '坡', '草地']),
 'ziran.530': ('grass_slope_tile_002', '草坡地块 02', 'Nature/Terrain', ['地块', '地形', '地面', '斜坡', '坡', '草地']),
 'ziran.528': ('grass_hill_tile_001', '草丘地块 01', 'Nature/Terrain', ['地块', '地形', '地面', '山丘', '起伏', '草地']),
 'ziran.532': ('grass_hill_tile_002', '草丘地块 02', 'Nature/Terrain', ['地块', '地形', '地面', '山丘', '起伏', '草地']),
 'ziran.533': ('grass_hill_tile_003', '草丘地块 03', 'Nature/Terrain', ['地块', '地形', '地面', '山丘', '起伏', '草地']),
 'ziran.531': ('grass_hill_tile_004', '草丘地块 04', 'Nature/Terrain', ['地块', '地形', '地面', '山丘', '起伏', '草地']),
 'ziran.527': ('grass_hill_tile_005', '草丘地块 05', 'Nature/Terrain', ['地块', '地形', '地面', '山丘', '起伏', '草地']),
 'ziran.515': ('grass_slope_tile_003', '草坡地块 03', 'Nature/Terrain', ['地块', '地形', '地面', '斜坡', '坡', '草地']),
 'ziran.521': ('grass_slope_tile_004', '草坡地块 04', 'Nature/Terrain', ['地块', '地形', '地面', '斜坡', '坡', '草地']),
 'ziran.520': ('grass_slope_tile_005', '草坡地块 05', 'Nature/Terrain', ['地块', '地形', '地面', '斜坡', '坡', '草地']),
 'ziran.537': ('path_tile_001', '泥土小路地块 01', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.144': ('path_tile_002', '泥土小路地块 02', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.536': ('path_tile_003', '泥土小路地块 03', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.535': ('path_tile_004', '泥土小路地块 04', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.143': ('path_tile_005', '泥土小路地块 05', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.142': ('path_tile_006', '泥土小路地块 06', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.141': ('path_tile_007', '泥土小路地块 07', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.503': ('path_tile_008', '泥土小路地块 08', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.510': ('path_tile_009', '泥土小路地块 09', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.519': ('path_tile_010', '泥土小路地块 10', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.518': ('path_tile_011', '泥土小路地块 11', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.509': ('path_tile_012', '泥土小路地块 12', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.540': ('path_tile_013', '泥土小路地块 13', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.523': ('grass_hill_tile_006', '草丘地块 06', 'Nature/Terrain', ['地块', '地形', '地面', '山丘', '起伏', '草地']),
 'ziran.155': ('grass_tile_001', '草地地块', 'Nature/Terrain', ['地块', '地形', '地面', '草地', '平地', '绿色']),
 'ziran.544': ('dirt_tile_001', '泥土地块 01', 'Nature/Terrain', ['地块', '地形', '地面', '泥土', '土地', '棕色']),
 'ziran.157': ('dark_soil_tile_001', '深色泥土地块', 'Nature/Terrain', ['地块', '地形', '地面', '泥土', '深色', '土壤']),
 'ziran.534': ('dirt_tile_002', '泥土地块 02', 'Nature/Terrain', ['地块', '地形', '地面', '泥土', '土地', '棕色']),
 'ziran.502': ('dirt_tile_003', '泥土地块 03', 'Nature/Terrain', ['地块', '地形', '地面', '泥土', '土地', '棕色']),
 'ziran.548': ('path_tile_014', '泥土小路地块 14', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.545': ('path_tile_015', '泥土小路地块 15', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.547': ('path_tile_016', '泥土小路地块 16', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.506': ('path_tile_017', '泥土小路地块 17', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.145': ('path_tile_018', '泥土小路地块 18', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.500': ('path_tile_019', '泥土小路地块 19', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.504': ('path_tile_020', '泥土小路地块 20', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.501': ('path_tile_021', '泥土小路地块 21', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.505': ('path_tile_022', '泥土小路地块 22', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.146': ('path_tile_023', '泥土小路地块 23', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.546': ('path_tile_024', '泥土小路地块 24', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.508': ('path_tile_025', '泥土小路地块 25', 'Nature/Terrain', ['地块', '地形', '地面', '小路', '泥土', '道路', '草地']),
 'ziran.156': ('hex_tile_001', '六边形地块 木板 01', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '木板']),
 'ziran.162': ('hex_tile_002', '六边形地块 土堆', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '土堆']),
 'ziran.163': ('hex_tile_003', '六边形地块 土山', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '土山']),
 'ziran.164': ('hex_tile_004', '六边形地块 水岸 泥土 01', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '水岸', '泥土']),
 'ziran.165': ('hex_tile_005', '六边形地块 水岸 泥土 02', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '水岸', '泥土']),
 'ziran.166': ('hex_tile_006', '六边形地块 熔岩', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '熔岩']),
 'ziran.167': ('hex_tile_007', '六边形地块 黑曜石', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '黑曜石']),
 'ziran.168': ('hex_tile_008', '六边形地块 红色碎石', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '红色碎石']),
 'ziran.169': ('hex_tile_009', '六边形地块 深色草地', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '深色草地']),
 'ziran.170': ('hex_tile_010', '六边形地块 泥土 01', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '泥土']),
 'ziran.171': ('hex_tile_011', '六边形地块 冰面 01', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '冰面']),
 'ziran.172': ('hex_tile_012', '六边形地块 石板 01', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '石板']),
 'ziran.173': ('hex_tile_013', '六边形地块 深水', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '深水']),
 'ziran.174': ('hex_tile_014', '六边形地块 水面 01', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '水面']),
 'ziran.175': ('hex_tile_015', '六边形地块 冰面 02', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '冰面']),
 'ziran.176': ('hex_tile_016', '六边形地块 石板 02', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '石板']),
 'ziran.177': ('hex_tile_017', '六边形地块 草地凹坑', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '草地凹坑']),
 'ziran.178': ('hex_tile_018', '六边形地块 草地', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '草地']),
 'ziran.179': ('hex_tile_019', '六边形地块 水环 沙岛', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '水环', '沙岛']),
 'ziran.485': ('hex_tile_020', '六边形地块 木板 02', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '木板']),
 'ziran.486': ('hex_tile_021', '六边形地块 水岸 草地 01', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '水岸', '草地']),
 'ziran.487': ('hex_tile_022', '六边形地块 水环 草岛 01', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '水环', '草岛']),
 'ziran.488': ('hex_tile_023', '六边形地块 水环 草岛 02', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '水环', '草岛']),
 'ziran.489': ('hex_tile_024', '六边形地块 水岸 草地 02', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '水岸', '草地']),
 'ziran.490': ('hex_tile_025', '六边形地块 水面 02', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '水面']),
 'ziran.491': ('hex_tile_026', '六边形地块 草地 泥土边', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '草地', '泥土边']),
 'ziran.492': ('hex_tile_027', '六边形地块 裂纹泥土', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '裂纹泥土']),
 'ziran.493': ('hex_tile_028', '六边形地块 浮冰', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '浮冰']),
 'ziran.494': ('hex_tile_029', '六边形地块 木台阶', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '木台阶']),
 'ziran.495': ('hex_tile_030', '六边形地块 沙地', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '沙地']),
 'ziran.496': ('hex_tile_031', '六边形地块 泥土 02', 'Nature/Terrain', ['地块', '地形', '地面', '六边形', '六角', '泥土']),
 'ziran.015': ('snow_pine_tree_001', '雪地松树 层叠', 'Nature/Tree', ['树', '松树', '针叶树', '森林', '雪', '冬天', '积雪', '雪景', '层叠']),
 'ziran.013': ('snow_pine_tree_002', '雪地松树 细高', 'Nature/Tree', ['树', '松树', '针叶树', '森林', '雪', '冬天', '积雪', '雪景', '细高']),
 'ziran.011': ('snow_pine_tree_003', '雪地松树 宽', 'Nature/Tree', ['树', '松树', '针叶树', '森林', '雪', '冬天', '积雪', '雪景', '宽']),
 'ziran.025': ('snow_leaf_tree_001', '雪地阔叶树 伞冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '雪', '冬天', '积雪', '雪景', '伞冠']),
 'ziran.020': ('snow_leaf_tree_002', '雪地阔叶树 双冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '雪', '冬天', '积雪', '雪景', '双冠']),
 'ziran.019': ('snow_leaf_tree_003', '雪地阔叶树 多冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '雪', '冬天', '积雪', '雪景', '多冠']),
 'ziran.018': ('snow_leaf_tree_004', '雪地阔叶树 分叉双冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '雪', '冬天', '积雪', '雪景', '分叉双冠']),
 'ziran.017': ('snow_leaf_tree_005', '雪地阔叶树 弯干', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '雪', '冬天', '积雪', '雪景', '弯干']),
 'ziran.066': ('snow_block_tree_001', '雪地几何树 方冠', 'Nature/Tree', ['树', '几何', '方块', '造型树', '雪', '冬天', '积雪', '雪景', '方冠']),
 'ziran.065': ('snow_block_tree_002', '雪地几何树 塔形', 'Nature/Tree', ['树', '几何', '方块', '造型树', '雪', '冬天', '积雪', '雪景', '塔形']),
 'ziran.063': ('snow_block_tree_003', '雪地几何树 锥形', 'Nature/Tree', ['树', '几何', '方块', '造型树', '雪', '冬天', '积雪', '雪景', '锥形']),
 'ziran.064': ('snow_block_tree_004', '雪地几何树 宽锥', 'Nature/Tree', ['树', '几何', '方块', '造型树', '雪', '冬天', '积雪', '雪景', '宽锥']),
 'ziran.062': ('snow_block_tree_005', '雪地几何树 柱形', 'Nature/Tree', ['树', '几何', '方块', '造型树', '雪', '冬天', '积雪', '雪景', '柱形']),
 'ziran.061': ('snow_block_tree_006', '雪地几何树 叠方', 'Nature/Tree', ['树', '几何', '方块', '造型树', '雪', '冬天', '积雪', '雪景', '叠方']),
 'ziran.060': ('snow_block_tree_007', '雪地几何树 叠锥', 'Nature/Tree', ['树', '几何', '方块', '造型树', '雪', '冬天', '积雪', '雪景', '叠锥']),
 'ziran.002': ('snow_fir_tree_001', '雪地冷杉 茂密', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '雪', '冬天', '积雪', '雪景', '茂密']),
 'ziran.003': ('snow_fir_tree_002', '雪地冷杉 深色', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '雪', '冬天', '积雪', '雪景', '深色']),
 'ziran.004': ('snow_fir_tree_003', '雪地冷杉 高', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '雪', '冬天', '积雪', '雪景', '高']),
 'ziran.005': ('snow_fir_tree_004', '雪地冷杉 细', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '雪', '冬天', '积雪', '雪景', '细']),
 'ziran.006': ('snow_leaf_tree_006', '雪地阔叶树 扁圆冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '雪', '冬天', '积雪', '雪景', '扁圆冠']),
 'ziran.044': ('snow_palm_tree_001', '雪地棕榈树 直干', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '雪', '冬天', '积雪', '雪景', '直干']),
 'ziran.045': ('snow_palm_tree_002', '雪地棕榈树 弯叶', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '雪', '冬天', '积雪', '雪景', '弯叶']),
 'blender布的-免费下载': ('snow_palm_tree_003', '雪地棕榈树 小 01', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '雪', '冬天', '积雪', '雪景', '小']),
 'ziran.042': ('snow_palm_tree_004', '雪地棕榈树 小 02', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '雪', '冬天', '积雪', '雪景', '小']),
 'ziran.043': ('snow_palm_tree_005', '雪地棕榈树 小 03', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '雪', '冬天', '积雪', '雪景', '小']),
 'ziran.040': ('snow_palm_tree_006', '雪地棕榈树 宽叶', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '雪', '冬天', '积雪', '雪景', '宽叶']),
 'ziran.039': ('snow_palm_tree_007', '雪地棕榈树 垂叶', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '雪', '冬天', '积雪', '雪景', '垂叶']),
 'ziran.038': ('snow_palm_tree_008', '雪地棕榈树 矮', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '雪', '冬天', '积雪', '雪景', '矮']),
 'ziran.007': ('snow_leaf_tree_007', '雪地阔叶树 茂密', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '雪', '冬天', '积雪', '雪景', '茂密']),
 'ziran.008': ('snow_leaf_tree_008', '雪地阔叶树 宽冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '雪', '冬天', '积雪', '雪景', '宽冠']),
 'ziran.037': ('snow_leaf_tree_009', '雪地阔叶树 蘑菇形', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '雪', '冬天', '积雪', '雪景', '蘑菇形']),
 'ziran.035': ('snow_leaf_tree_010', '雪地阔叶树 细干', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '雪', '冬天', '积雪', '雪景', '细干']),
 'ziran.009': ('snow_leaf_tree_011', '雪地阔叶树 云朵冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '雪', '冬天', '积雪', '雪景', '云朵冠']),
 'ziran.010': ('snow_leaf_tree_012', '雪地阔叶树 平冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '雪', '冬天', '积雪', '雪景', '平冠']),
 'ziran.031': ('snow_leaf_tree_013', '雪地阔叶树 大伞冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '雪', '冬天', '积雪', '雪景', '大伞冠']),
 'ziran.029': ('snow_leaf_tree_014', '雪地阔叶树 螺旋冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '雪', '冬天', '积雪', '雪景', '螺旋冠']),
 'ziran.027': ('snow_leaf_tree_015', '雪地阔叶树 垂枝', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '雪', '冬天', '积雪', '雪景', '垂枝']),
 'ziran.082': ('autumn_pine_tree_001', '秋季松树 层叠', 'Nature/Tree', ['树', '松树', '针叶树', '森林', '秋天', '橙色', '落叶', '秋景', '层叠']),
 'ziran.080': ('autumn_pine_tree_002', '秋季松树 细高', 'Nature/Tree', ['树', '松树', '针叶树', '森林', '秋天', '橙色', '落叶', '秋景', '细高']),
 'ziran.078': ('autumn_pine_tree_003', '秋季松树 宽', 'Nature/Tree', ['树', '松树', '针叶树', '森林', '秋天', '橙色', '落叶', '秋景', '宽']),
 'ziran.092': ('autumn_leaf_tree_001', '秋季阔叶树 伞冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '秋天', '橙色', '落叶', '秋景', '伞冠']),
 'ziran.087': ('autumn_leaf_tree_002', '秋季阔叶树 双冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '秋天', '橙色', '落叶', '秋景', '双冠']),
 'ziran.086': ('autumn_leaf_tree_003', '秋季阔叶树 多冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '秋天', '橙色', '落叶', '秋景', '多冠']),
 'ziran.085': ('autumn_leaf_tree_004', '秋季阔叶树 分叉双冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '秋天', '橙色', '落叶', '秋景', '分叉双冠']),
 'ziran.084': ('autumn_leaf_tree_005', '秋季阔叶树 弯干', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '秋天', '橙色', '落叶', '秋景', '弯干']),
 'ziran.133': ('autumn_block_tree_001', '秋季几何树 方冠', 'Nature/Tree', ['树', '几何', '方块', '造型树', '秋天', '橙色', '落叶', '秋景', '方冠']),
 'ziran.132': ('autumn_block_tree_002', '秋季几何树 塔形', 'Nature/Tree', ['树', '几何', '方块', '造型树', '秋天', '橙色', '落叶', '秋景', '塔形']),
 'ziran.130': ('autumn_block_tree_003', '秋季几何树 锥形', 'Nature/Tree', ['树', '几何', '方块', '造型树', '秋天', '橙色', '落叶', '秋景', '锥形']),
 'ziran.131': ('autumn_block_tree_004', '秋季几何树 宽锥', 'Nature/Tree', ['树', '几何', '方块', '造型树', '秋天', '橙色', '落叶', '秋景', '宽锥']),
 'ziran.129': ('autumn_block_tree_005', '秋季几何树 柱形', 'Nature/Tree', ['树', '几何', '方块', '造型树', '秋天', '橙色', '落叶', '秋景', '柱形']),
 'ziran.128': ('autumn_block_tree_006', '秋季几何树 叠方', 'Nature/Tree', ['树', '几何', '方块', '造型树', '秋天', '橙色', '落叶', '秋景', '叠方']),
 'ziran.127': ('autumn_block_tree_007', '秋季几何树 叠锥', 'Nature/Tree', ['树', '几何', '方块', '造型树', '秋天', '橙色', '落叶', '秋景', '叠锥']),
 'ziran.069': ('autumn_fir_tree_001', '秋季冷杉 茂密', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '秋天', '橙色', '落叶', '秋景', '茂密']),
 'ziran.070': ('autumn_fir_tree_002', '秋季冷杉 深色', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '秋天', '橙色', '落叶', '秋景', '深色']),
 'ziran.071': ('autumn_fir_tree_003', '秋季冷杉 高', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '秋天', '橙色', '落叶', '秋景', '高']),
 'ziran.072': ('autumn_fir_tree_004', '秋季冷杉 细', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '秋天', '橙色', '落叶', '秋景', '细']),
 'ziran.073': ('autumn_leaf_tree_006', '秋季阔叶树 扁圆冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '秋天', '橙色', '落叶', '秋景', '扁圆冠']),
 'ziran.111': ('autumn_palm_tree_001', '秋季棕榈树 直干', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '秋天', '橙色', '落叶', '秋景', '直干']),
 'ziran.112': ('autumn_palm_tree_002', '秋季棕榈树 弯叶', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '秋天', '橙色', '落叶', '秋景', '弯叶']),
 'ziran.067': ('autumn_palm_tree_003', '秋季棕榈树 小 01', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '秋天', '橙色', '落叶', '秋景', '小']),
 'ziran.109': ('autumn_palm_tree_004', '秋季棕榈树 小 02', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '秋天', '橙色', '落叶', '秋景', '小']),
 'ziran.110': ('autumn_palm_tree_005', '秋季棕榈树 小 03', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '秋天', '橙色', '落叶', '秋景', '小']),
 'ziran.107': ('autumn_palm_tree_006', '秋季棕榈树 宽叶', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '秋天', '橙色', '落叶', '秋景', '宽叶']),
 'ziran.106': ('autumn_palm_tree_007', '秋季棕榈树 垂叶', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '秋天', '橙色', '落叶', '秋景', '垂叶']),
 'ziran.105': ('autumn_palm_tree_008', '秋季棕榈树 矮', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '秋天', '橙色', '落叶', '秋景', '矮']),
 'ziran.074': ('autumn_leaf_tree_007', '秋季阔叶树 茂密', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '秋天', '橙色', '落叶', '秋景', '茂密']),
 'ziran.075': ('autumn_leaf_tree_008', '秋季阔叶树 宽冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '秋天', '橙色', '落叶', '秋景', '宽冠']),
 'ziran.104': ('autumn_leaf_tree_009', '秋季阔叶树 蘑菇形', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '秋天', '橙色', '落叶', '秋景', '蘑菇形']),
 'ziran.102': ('autumn_leaf_tree_010', '秋季阔叶树 细干', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '秋天', '橙色', '落叶', '秋景', '细干']),
 'ziran.076': ('autumn_leaf_tree_011', '秋季阔叶树 云朵冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '秋天', '橙色', '落叶', '秋景', '云朵冠']),
 'ziran.077': ('autumn_leaf_tree_012', '秋季阔叶树 平冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '秋天', '橙色', '落叶', '秋景', '平冠']),
 'ziran.098': ('autumn_leaf_tree_013', '秋季阔叶树 大伞冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '秋天', '橙色', '落叶', '秋景', '大伞冠']),
 'ziran.096': ('autumn_leaf_tree_014', '秋季阔叶树 螺旋冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '秋天', '橙色', '落叶', '秋景', '螺旋冠']),
 'ziran.094': ('autumn_leaf_tree_015', '秋季阔叶树 垂枝', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '秋天', '橙色', '落叶', '秋景', '垂枝']),
 'ziran.606': ('green_pine_tree_001', '绿色松树 层叠', 'Nature/Tree', ['树', '松树', '针叶树', '森林', '夏天', '绿色', '春天', '层叠']),
 'ziran.604': ('green_pine_tree_002', '绿色松树 细高', 'Nature/Tree', ['树', '松树', '针叶树', '森林', '夏天', '绿色', '春天', '细高']),
 'ziran.602': ('green_pine_tree_003', '绿色松树 宽', 'Nature/Tree', ['树', '松树', '针叶树', '森林', '夏天', '绿色', '春天', '宽']),
 'ziran.616': ('green_leaf_tree_001', '绿色阔叶树 伞冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '夏天', '绿色', '春天', '伞冠']),
 'ziran.611': ('green_leaf_tree_002', '绿色阔叶树 双冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '夏天', '绿色', '春天', '双冠']),
 'ziran.610': ('green_leaf_tree_003', '绿色阔叶树 多冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '夏天', '绿色', '春天', '多冠']),
 'ziran.609': ('green_leaf_tree_004', '绿色阔叶树 分叉双冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '夏天', '绿色', '春天', '分叉双冠']),
 'ziran.608': ('green_leaf_tree_005', '绿色阔叶树 弯干', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '夏天', '绿色', '春天', '弯干']),
 'ziran.714': ('green_block_tree_001', '绿色几何树 方冠', 'Nature/Tree', ['树', '几何', '方块', '造型树', '夏天', '绿色', '春天', '方冠']),
 'ziran.713': ('green_block_tree_002', '绿色几何树 塔形', 'Nature/Tree', ['树', '几何', '方块', '造型树', '夏天', '绿色', '春天', '塔形']),
 'ziran.711': ('green_block_tree_003', '绿色几何树 锥形', 'Nature/Tree', ['树', '几何', '方块', '造型树', '夏天', '绿色', '春天', '锥形']),
 'ziran.712': ('green_block_tree_004', '绿色几何树 宽锥', 'Nature/Tree', ['树', '几何', '方块', '造型树', '夏天', '绿色', '春天', '宽锥']),
 'ziran.710': ('green_block_tree_005', '绿色几何树 柱形', 'Nature/Tree', ['树', '几何', '方块', '造型树', '夏天', '绿色', '春天', '柱形']),
 'ziran.709': ('green_block_tree_006', '绿色几何树 叠方', 'Nature/Tree', ['树', '几何', '方块', '造型树', '夏天', '绿色', '春天', '叠方']),
 'ziran.708': ('green_block_tree_007', '绿色几何树 叠锥', 'Nature/Tree', ['树', '几何', '方块', '造型树', '夏天', '绿色', '春天', '叠锥']),
 'ziran.559': ('green_fir_tree_001', '绿色冷杉 茂密', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '夏天', '绿色', '春天', '茂密']),
 'ziran.560': ('green_fir_tree_002', '绿色冷杉 深色', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '夏天', '绿色', '春天', '深色']),
 'ziran.561': ('green_fir_tree_003', '绿色冷杉 高', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '夏天', '绿色', '春天', '高']),
 'ziran.562': ('green_fir_tree_004', '绿色冷杉 细', 'Nature/Tree', ['树', '冷杉', '针叶树', '圣诞树', '夏天', '绿色', '春天', '细']),
 'ziran.563': ('green_leaf_tree_006', '绿色阔叶树 扁圆冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '夏天', '绿色', '春天', '扁圆冠']),
 'ziran.635': ('green_palm_tree_001', '绿色棕榈树 直干', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '夏天', '绿色', '春天', '直干']),
 'ziran.636': ('green_palm_tree_002', '绿色棕榈树 弯叶', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '夏天', '绿色', '春天', '弯叶']),
 'ziran.180': ('green_palm_tree_003', '绿色棕榈树 小 01', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '夏天', '绿色', '春天', '小']),
 'ziran.633': ('green_palm_tree_004', '绿色棕榈树 小 02', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '夏天', '绿色', '春天', '小']),
 'ziran.634': ('green_palm_tree_005', '绿色棕榈树 小 03', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '夏天', '绿色', '春天', '小']),
 'ziran.631': ('green_palm_tree_006', '绿色棕榈树 宽叶', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '夏天', '绿色', '春天', '宽叶']),
 'ziran.630': ('green_palm_tree_007', '绿色棕榈树 垂叶', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '夏天', '绿色', '春天', '垂叶']),
 'ziran.629': ('green_palm_tree_008', '绿色棕榈树 矮', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '夏天', '绿色', '春天', '矮']),
 'ziran.651': ('dead_tree_001', '枯树 分叉', 'Nature/Tree', ['树', '枯树', '秃树', '枯木', '荒野', '分叉']),
 'ziran.564': ('green_leaf_tree_007', '绿色阔叶树 宽冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '夏天', '绿色', '春天', '宽冠']),
 'ziran.628': ('green_leaf_tree_008', '绿色阔叶树 蘑菇形', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '夏天', '绿色', '春天', '蘑菇形']),
 'ziran.626': ('green_leaf_tree_009', '绿色阔叶树 细干', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '夏天', '绿色', '春天', '细干']),
 'ziran.565': ('green_leaf_tree_010', '绿色阔叶树 云朵冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '夏天', '绿色', '春天', '云朵冠']),
 'ziran.566': ('green_leaf_tree_011', '绿色阔叶树 平冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '夏天', '绿色', '春天', '平冠']),
 'ziran.622': ('green_leaf_tree_012', '绿色阔叶树 大伞冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '夏天', '绿色', '春天', '大伞冠']),
 'ziran.620': ('green_leaf_tree_013', '绿色阔叶树 螺旋冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '夏天', '绿色', '春天', '螺旋冠']),
 'ziran.618': ('green_leaf_tree_014', '绿色阔叶树 垂枝', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '夏天', '绿色', '春天', '垂枝']),
 'ziran.661': ('tree_trunk_001', '树干 01', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.642': ('tree_trunk_002', '树干 02', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.645': ('tree_trunk_003', '树干 03', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.644': ('tree_trunk_004', '树干 04', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.646': ('tree_trunk_005', '树干 05', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.643': ('tree_trunk_006', '树干 06', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.706': ('tree_trunk_007', '树干 07', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.694': ('tree_trunk_008', '树干 08', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.688': ('tree_trunk_009', '树干 09', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.707': ('tree_trunk_010', '树干 10', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.698': ('tree_trunk_011', '树干 11', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.697': ('tree_trunk_012', '树干 12', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.699': ('tree_trunk_013', '树干 13', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.700': ('tree_trunk_014', '树干 14', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.695': ('tree_trunk_015', '树干 15', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.682': ('tree_trunk_016', '树干 16', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.683': ('tree_trunk_017', '树干 17', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.702': ('dead_tree_002', '枯树 白色 01', 'Nature/Tree', ['树', '枯树', '秃树', '枯木', '荒野', '白色']),
 'ziran.696': ('dead_tree_003', '枯树 白色 02', 'Nature/Tree', ['树', '枯树', '秃树', '枯木', '荒野', '白色']),
 'ziran.663': ('dead_tree_004', '枯树 白色 分叉', 'Nature/Tree', ['树', '枯树', '秃树', '枯木', '荒野', '白色', '双株']),
 'ziran.677': ('tree_trunk_018', '树干 18', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.676': ('tree_trunk_019', '树干 19', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.182': ('dead_branch_001', '枯枝 01', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.647': ('dead_branch_002', '枯枝 02', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.183': ('dead_branch_003', '枯枝 03', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.184': ('dead_branch_004', '枯枝 04', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.185': ('dead_branch_005', '枯枝 05', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.186': ('dead_branch_006', '枯枝 06', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.648': ('dead_branch_007', '枯枝 07', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.664': ('dead_branch_008', '枯枝 08', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.665': ('dead_branch_009', '枯枝 09', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.666': ('dead_branch_010', '枯枝 10', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.670': ('dead_branch_011', '枯枝 11', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.671': ('dead_branch_012', '枯枝 12', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.673': ('dead_branch_013', '枯枝 13', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.641': ('tree_trunk_020', '树干 20', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.640': ('tree_trunk_021', '树干 21', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.689': ('tree_trunk_022', '树干 22', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.687': ('dead_tree_005', '枯树 矮', 'Nature/Tree', ['树', '枯树', '秃树', '枯木', '荒野', '矮']),
 'ziran.637': ('dead_tree_006', '枯树 矮 多枝', 'Nature/Tree', ['树', '枯树', '秃树', '枯木', '荒野', '矮', '多枝']),
 'ziran.680': ('palm_trunk_001', '棕榈树干 直 01', 'Nature/Wood', ['棕榈树干', '树干', '热带', '木头', '直']),
 'ziran.681': ('palm_trunk_002', '棕榈树干 弯 01', 'Nature/Wood', ['棕榈树干', '树干', '热带', '木头', '弯']),
 'ziran.679': ('palm_trunk_003', '棕榈树干 直 02', 'Nature/Wood', ['棕榈树干', '树干', '热带', '木头', '直']),
 'ziran.678': ('palm_trunk_004', '棕榈树干 弯 02', 'Nature/Wood', ['棕榈树干', '树干', '热带', '木头', '弯']),
 'ziran.672': ('dead_branch_014', '枯枝 14', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.693': ('tree_trunk_023', '树干 23', 'Nature/Wood', ['树干', '木头', '树', '枯木']),
 'ziran.692': ('egg_stone_001', '蛋形石', 'Nature/Rock', ['石头', '蛋形', '卵石', '岩石']),
 'ziran.716': ('bush_001', '灌木 绿 圆', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化', '绿', '圆']),
 'ziran.203': ('ore_rock_001', '矿石 粉晶', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '粉色', '粉晶']),
 'ziran.717': ('bush_002', '灌木 亮绿', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化', '亮绿']),
 'ziran.202': ('ore_rock_002', '矿石 蓝晶', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '蓝色', '蓝晶']),
 'ziran.718': ('bush_003', '灌木 深绿', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化', '深绿']),
 'ziran.201': ('ore_rock_003', '矿石 青刺', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '青色', '青刺']),
 'ziran.720': ('bush_004', '灌木 亮绿 团', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化', '亮绿', '团']),
 'ziran.198': ('ore_rock_004', '矿石 煤', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '煤', '煤矿', '黑色']),
 'ziran.200': ('ore_rock_005', '矿石 银', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '银矿', '银色', '金属', '银']),
 'ziran.721': ('bush_005', '灌木 深绿 圆', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化', '深绿', '圆']),
 'ziran.199': ('ore_rock_006', '矿石 金', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '金矿', '黄金', '金色', '金']),
 'ziran.722': ('bush_006', '灌木 绿 高', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化', '绿', '高']),
 'ziran.194': ('ore_rock_007', '矿石 青矿', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '青色', '矿物', '青矿']),
 'ziran.723': ('bush_007', '灌木 绿 锥形', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化', '绿', '锥形']),
 'ziran.197': ('ore_rock_008', '矿石 绿晶', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '绿色', '绿晶']),
 'ziran.729': ('bush_008', '灌木 绿 球形', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化', '绿', '球形']),
 'ziran.196': ('ore_rock_009', '矿石 黄矿', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '黄色', '矿物', '黄矿']),
 'ziran.195': ('ore_rock_010', '矿石 青晶', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '青色', '青晶']),
 'ziran.728': ('bush_009', '灌木 亮绿 扁', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化', '亮绿', '扁']),
 'ziran.204': ('ore_rock_011', '矿石 红纹', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '红色', '矿脉', '红纹']),
 'ziran.193': ('ore_rock_012', '矿石 青晶簇', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '青色', '晶簇', '青晶簇']),
 'ziran.727': ('bush_010', '灌木 深绿 扁', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化', '深绿', '扁']),
 'ziran.191': ('ore_rock_013', '矿石 紫矿', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '紫色', '矿物', '紫矿']),
 'ziran.192': ('ore_rock_014', '矿石 青绿晶簇', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '青绿', '晶簇', '青绿晶簇']),
 'ziran.719': ('bush_011', '灌木 绿 圆顶', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化', '绿', '圆顶']),
 'ziran.190': ('ore_rock_015', '矿石 银晶簇', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '银色', '晶簇', '银晶簇']),
 'ziran.726': ('bush_012', '灌木 亮绿 低', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化', '亮绿', '低']),
 'ziran.724': ('bush_013', '灌木 绿 蛋形', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化', '绿', '蛋形']),
 'ziran.725': ('bush_014', '灌木 深绿 扁圆', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化', '深绿', '扁圆']),
 'ziran.715': ('bush_015', '灌木 绿 半球', 'Nature/Bush', ['灌木', '树丛', '植物', '绿化', '绿', '半球']),
 'ziran.148': ('leaf_001', '落叶 01', 'Nature/Plant', ['叶子', '落叶', '树叶', '植物']),
 'ziran.147': ('leaf_002', '落叶 02', 'Nature/Plant', ['叶子', '落叶', '树叶', '植物']),
 'ziran.686': ('tree_root_001', '树根 分叉', 'Nature/Wood', ['树根', '树枝', '木头', '枯木', '分叉']),
 'ziran.685': ('log_001', '原木 粗', 'Nature/Wood', ['原木', '木头', '树干', '倒木', '粗']),
 'ziran.705': ('log_002', '原木 劈开', 'Nature/Wood', ['原木', '木头', '树干', '倒木', '劈开']),
 'ziran.704': ('log_003', '原木 细', 'Nature/Wood', ['原木', '木头', '树干', '倒木', '细']),
 'ziran.703': ('log_004', '原木 带枝', 'Nature/Wood', ['原木', '木头', '树干', '倒木', '带枝']),
 'ziran.691': ('tree_stump_001', '树桩 小', 'Nature/Wood', ['树桩', '木头', '砍伐', '树根', '小']),
 'ziran.675': ('tree_stump_002', '树桩 带根', 'Nature/Wood', ['树桩', '木头', '砍伐', '树根', '带根']),
 'ziran.674': ('tree_stump_003', '树桩 大', 'Nature/Wood', ['树桩', '木头', '砍伐', '树根', '大']),
 'ziran.638': ('tree_root_002', '树根 弯曲', 'Nature/Wood', ['树根', '树枝', '木头', '枯木', '弯曲']),
 'ziran.288': ('crystal_001', '水晶 青蓝', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿物', '青蓝']),
 'ziran.218': ('ore_rock_016', '矿石 粉晶 白石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '粉色', '粉晶', '白石']),
 'ziran.286': ('ore_rock_017', '矿石 粉晶 棕石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '粉色', '粉晶', '棕石']),
 'ziran.289': ('crystal_002', '水晶 黑曜石柱', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿物', '黑曜石柱']),
 'ziran.293': ('gem_001', '宝石 红色方块', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '红色方块']),
 'ziran.217': ('ore_rock_018', '矿石 蓝晶 白石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '蓝色', '蓝晶', '白石']),
 'ziran.285': ('ore_rock_019', '矿石 蓝晶 棕石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '蓝色', '蓝晶', '棕石']),
 'ziran.294': ('gem_002', '宝石 紫水晶 圆', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '紫水晶', '圆']),
 'ziran.296': ('crystal_003', '水晶 青色晶簇', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿物', '青色晶簇']),
 'ziran.216': ('ore_rock_020', '矿石 青刺 白石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '青色', '青刺', '白石']),
 'ziran.284': ('ore_rock_021', '矿石 青刺 棕石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '青色', '青刺', '棕石']),
 'ziran.297': ('crystal_004', '水晶 青色柱', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿物', '青色柱']),
 'ziran.298': ('crystal_005', '水晶 紫色细柱', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿物', '紫色细柱']),
 'ziran.213': ('ore_rock_022', '矿石 煤 白石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '煤', '煤矿', '黑色', '白石']),
 'ziran.281': ('ore_rock_023', '矿石 煤 棕石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '煤', '煤矿', '黑色', '棕石']),
 'ziran.299': ('gem_003', '宝石 红宝石 原石', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '红宝石', '原石']),
 'ziran.215': ('ore_rock_024', '矿石 银 白石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '银矿', '银色', '金属', '银', '白石']),
 'ziran.283': ('ore_rock_025', '矿石 银 棕石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '银矿', '银色', '金属', '银', '棕石']),
 'ziran.300': ('gem_004', '宝石 青绿 扁', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '青绿', '扁']),
 'ziran.302': ('crystal_006', '水晶 紫色柱', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿物', '紫色柱']),
 'ziran.214': ('ore_rock_026', '矿石 金 白石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '金矿', '黄金', '金色', '金', '白石']),
 'ziran.282': ('ore_rock_027', '矿石 金 棕石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '金矿', '黄金', '金色', '金', '棕石']),
 'ziran.301': ('crystal_007', '水晶 紫色', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿物', '紫色']),
 'ziran.303': ('crystal_008', '水晶 紫色尖刺', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿物', '紫色尖刺']),
 'ziran.209': ('ore_rock_028', '矿石 青矿 白石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '青色', '矿物', '青矿', '白石']),
 'ziran.277': ('ore_rock_029', '矿石 青矿 棕石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '青色', '矿物', '青矿', '棕石']),
 'ziran.304': ('crystal_009', '水晶 紫色晶簇', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿物', '紫色晶簇']),
 'ziran.308': ('crystal_010', '水晶 紫色尖', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿物', '紫色尖']),
 'ziran.212': ('ore_rock_030', '矿石 绿晶 白石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '绿色', '绿晶', '白石']),
 'ziran.280': ('ore_rock_031', '矿石 绿晶 棕石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '绿色', '绿晶', '棕石']),
 'ziran.307': ('crystal_011', '水晶 粉色', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿物', '粉色']),
 'ziran.273': ('crystal_012', '水晶 蓝色柱', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿物', '蓝色柱']),
 'ziran.211': ('ore_rock_032', '矿石 黄矿 白石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '黄色', '矿物', '黄矿', '白石']),
 'ziran.279': ('ore_rock_033', '矿石 黄矿 棕石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '黄色', '矿物', '黄矿', '棕石']),
 'ziran.306': ('crystal_013', '水晶 白色', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿物', '白色']),
 'ziran.210': ('ore_rock_034', '矿石 青晶 白石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '青色', '青晶', '白石']),
 'ziran.278': ('ore_rock_035', '矿石 青晶 棕石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '青色', '青晶', '棕石']),
 'ziran.305': ('crystal_014', '水晶 紫色 小', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿物', '紫色', '小']),
 'ziran.309': ('metal_ingot_001', '金属锭 铜块', 'Prop/Decor', ['金属锭', '金属', '财宝', '矿', '铜块']),
 'ziran.219': ('ore_rock_036', '矿石 红纹 白石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '红色', '矿脉', '红纹', '白石']),
 'ziran.287': ('ore_rock_037', '矿石 红纹 棕石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '红色', '矿脉', '红纹', '棕石']),
 'ziran.311': ('crystal_015', '水晶 绿色', 'Nature/Crystal', ['水晶', '晶体', '宝石', '矿物', '绿色']),
 'ziran.208': ('ore_rock_038', '矿石 青晶簇 白石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '青色', '晶簇', '青晶簇', '白石']),
 'ziran.276': ('ore_rock_039', '矿石 青晶簇 棕石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '青色', '晶簇', '青晶簇', '棕石']),
 'ziran.291': ('gem_005', '宝石 钻石', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '钻石']),
 'ziran.292': ('gem_006', '宝石 红宝石', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '红宝石']),
 'ziran.206': ('ore_rock_040', '矿石 紫矿 白石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '紫色', '矿物', '紫矿', '白石']),
 'ziran.274': ('ore_rock_041', '矿石 紫矿 棕石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '紫色', '矿物', '紫矿', '棕石']),
 'ziran.207': ('ore_rock_042', '矿石 青绿晶簇 白石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '青绿', '晶簇', '青绿晶簇', '白石']),
 'ziran.275': ('ore_rock_043', '矿石 青绿晶簇 棕石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '青绿', '晶簇', '青绿晶簇', '棕石']),
 'ziran.205': ('ore_rock_044', '矿石 银晶簇 白石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '银色', '晶簇', '银晶簇', '白石']),
 'ziran.272': ('ore_rock_045', '矿石 银晶簇 棕石', 'Nature/Rock', ['矿石', '矿', '岩石', '采矿', '水晶', '银色', '晶簇', '银晶簇', '棕石']),
 'ziran.223': ('rock_brown_tall_001', '棕色高岩石 01', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '高大']),
 'ziran.442': ('rock_grey_tall_001', '灰色高岩石 01', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '高大']),
 'ziran.313': ('metal_ingot_002', '金属锭 金板', 'Prop/Decor', ['金属锭', '金属', '财宝', '矿', '金板']),
 'ziran.249': ('rock_brown_001', '棕色岩石 01', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.468': ('rock_grey_001', '灰色岩石 01', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.310': ('gem_007', '宝石 红色 平切', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '红色', '平切']),
 'ziran.316': ('gem_008', '宝石 蓝宝石', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '蓝宝石']),
 'ziran.244': ('rock_brown_002', '棕色岩石 02', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.463': ('rock_grey_002', '灰色岩石 02', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.315': ('gem_009', '宝石 绿宝石', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '绿宝石']),
 'ziran.243': ('rock_brown_003', '棕色岩石 03', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.462': ('rock_grey_003', '灰色岩石 03', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.317': ('gem_010', '宝石 绿色 平切', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '绿色', '平切']),
 'ziran.248': ('rock_brown_004', '棕色岩石 04', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.467': ('rock_grey_004', '灰色岩石 04', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.318': ('gem_011', '宝石 深蓝 平切', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '深蓝', '平切']),
 'ziran.319': ('gem_012', '宝石 青色 平切', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '青色', '平切']),
 'ziran.247': ('rock_brown_005', '棕色岩石 05', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.466': ('rock_grey_005', '灰色岩石 05', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.242': ('rock_brown_tall_002', '棕色高岩石 02', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '高大']),
 'ziran.461': ('rock_grey_tall_002', '灰色高岩石 02', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '高大']),
 'ziran.321': ('gem_013', '宝石 黄绿 平切', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '黄绿', '平切']),
 'ziran.320': ('gem_014', '宝石 青绿 平切', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '青绿', '平切']),
 'ziran.240': ('rock_brown_006', '棕色岩石 06', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.459': ('rock_grey_006', '灰色岩石 06', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.322': ('gem_015', '宝石 青色 圆切', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '青色', '圆切']),
 'ziran.239': ('rock_brown_007', '棕色岩石 07', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.458': ('rock_grey_007', '灰色岩石 07', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.323': ('metal_ingot_003', '金属锭 金三角', 'Prop/Decor', ['金属锭', '金属', '财宝', '矿', '金三角']),
 'ziran.324': ('gem_016', '宝石 黄色 平切', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '黄色', '平切']),
 'ziran.224': ('rock_brown_flat_001', '棕色扁岩石 01', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '扁平']),
 'ziran.443': ('rock_grey_flat_001', '灰色扁岩石 01', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '扁平']),
 'ziran.325': ('gem_017', '宝石 绿色 八角', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '绿色', '八角']),
 'ziran.295': ('metal_ingot_004', '金属锭 铜板', 'Prop/Decor', ['金属锭', '金属', '财宝', '矿', '铜板']),
 'ziran.241': ('rock_brown_008', '棕色岩石 08', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.460': ('rock_grey_008', '灰色岩石 08', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.328': ('gem_018', '宝石 青绿 长切', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '青绿', '长切']),
 'ziran.326': ('gem_019', '宝石 紫色 长切', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '紫色', '长切']),
 'ziran.238': ('rock_brown_flat_002', '棕色扁岩石 02', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '扁平']),
 'ziran.457': ('rock_grey_flat_002', '灰色扁岩石 02', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '扁平']),
 'ziran.327': ('gem_slab_001', '宝石板 蓝色', 'Nature/Crystal', ['宝石', '石板', '财宝', '晶体', '蓝色']),
 'ziran.329': ('metal_ingot_005', '金属锭 金板 厚', 'Prop/Decor', ['金属锭', '金属', '财宝', '矿', '金板', '厚']),
 'ziran.237': ('rock_brown_009', '棕色岩石 09', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.456': ('rock_grey_009', '灰色岩石 09', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.290': ('gem_slab_002', '宝石板 紫色', 'Nature/Crystal', ['宝石', '石板', '财宝', '晶体', '紫色']),
 'ziran.330': ('gem_slab_003', '宝石板 红色', 'Nature/Crystal', ['宝石', '石板', '财宝', '晶体', '红色']),
 'ziran.236': ('rock_brown_010', '棕色岩石 10', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.455': ('rock_grey_010', '灰色岩石 10', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.331': ('metal_ingot_006', '金属锭 银板', 'Prop/Decor', ['金属锭', '金属', '财宝', '矿', '银板']),
 'ziran.235': ('rock_brown_011', '棕色岩石 11', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.454': ('rock_grey_011', '灰色岩石 11', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.314': ('gem_020', '宝石 蓝钻', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '蓝钻']),
 'ziran.234': ('rock_brown_012', '棕色岩石 12', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.453': ('rock_grey_012', '灰色岩石 12', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.312': ('gem_021', '宝石 紫宝石', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '紫宝石']),
 'ziran.246': ('rock_brown_013', '棕色岩石 13', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.465': ('rock_grey_013', '灰色岩石 13', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.233': ('rock_brown_tall_003', '棕色高岩石 03', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '高大']),
 'ziran.452': ('rock_grey_tall_003', '灰色高岩石 03', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '高大']),
 'ziran.232': ('rock_brown_tall_004', '棕色高岩石 04', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '高大']),
 'ziran.451': ('rock_grey_tall_004', '灰色高岩石 04', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '高大']),
 'ziran.231': ('rock_brown_tall_005', '棕色高岩石 05', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '高大']),
 'ziran.450': ('rock_grey_tall_005', '灰色高岩石 05', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '高大']),
 'ziran.230': ('rock_brown_tall_006', '棕色高岩石 06', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '高大']),
 'ziran.449': ('rock_grey_tall_006', '灰色高岩石 06', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '高大']),
 'ziran.229': ('rock_brown_014', '棕色岩石 14', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.448': ('rock_grey_014', '灰色岩石 14', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.228': ('rock_brown_flat_003', '棕色扁岩石 03', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '扁平']),
 'ziran.447': ('rock_grey_flat_003', '灰色扁岩石 03', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '扁平']),
 'ziran.227': ('rock_brown_flat_004', '棕色扁岩石 04', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '扁平']),
 'ziran.446': ('rock_grey_flat_004', '灰色扁岩石 04', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '扁平']),
 'ziran.226': ('rock_brown_flat_005', '棕色扁岩石 05', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '扁平']),
 'ziran.445': ('rock_grey_flat_005', '灰色扁岩石 05', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '扁平']),
 'ziran.225': ('rock_brown_flat_006', '棕色扁岩石 06', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '扁平']),
 'ziran.444': ('rock_grey_flat_006', '灰色扁岩石 06', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '扁平']),
 'ziran.222': ('rock_brown_015', '棕色岩石 15', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.441': ('rock_grey_015', '灰色岩石 15', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.221': ('rock_brown_flat_007', '棕色扁岩石 07', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '扁平']),
 'ziran.440': ('rock_grey_flat_007', '灰色扁岩石 07', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '扁平']),
 'ziran.245': ('rock_brown_016', '棕色岩石 16', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.464': ('rock_grey_016', '灰色岩石 16', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.220': ('rock_brown_tall_007', '棕色高岩石 07', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '高大']),
 'ziran.439': ('rock_grey_tall_007', '灰色高岩石 07', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '高大']),
 'ziran.260': ('rock_brown_flat_008', '棕色扁岩石 08', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '扁平']),
 'ziran.479': ('rock_grey_flat_008', '灰色扁岩石 08', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '扁平']),
 'ziran.549': ('shell_001', '海螺 橙色', 'Nature/Sea', ['海螺', '贝壳', '海洋', '海底', '水下', '海边', '橙色']),
 'ziran.589': ('coral_001', '珊瑚 紫色', 'Nature/Sea', ['珊瑚', '海洋', '海底', '水下', '海边', '紫色']),
 'ziran.588': ('coral_002', '珊瑚 紫色 细', 'Nature/Sea', ['珊瑚', '海洋', '海底', '水下', '海边', '紫色', '细']),
 'ziran.550': ('sponge_001', '海绵 橄榄绿', 'Nature/Sea', ['海绵', '海底植物', '海洋', '海底', '水下', '海边', '橄榄绿']),
 'ziran.259': ('rock_brown_tall_008', '棕色高岩石 08', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '高大']),
 'ziran.478': ('rock_grey_tall_008', '灰色高岩石 08', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '高大']),
 'ziran.587': ('coral_003', '珊瑚 紫色 团', 'Nature/Sea', ['珊瑚', '海洋', '海底', '水下', '海边', '紫色', '团']),
 'ziran.590': ('coral_004', '珊瑚 紫色 长', 'Nature/Sea', ['珊瑚', '海洋', '海底', '水下', '海边', '紫色', '长']),
 'ziran.585': ('coral_005', '珊瑚 黄色', 'Nature/Sea', ['珊瑚', '海洋', '海底', '水下', '海边', '黄色']),
 'ziran.263': ('rock_brown_017', '棕色岩石 17', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.482': ('rock_grey_017', '灰色岩石 17', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.553': ('shell_002', '海螺 蓝色 尖塔', 'Nature/Sea', ['海螺', '贝壳', '海洋', '海底', '水下', '海边', '蓝色', '尖塔']),
 'ziran.584': ('coral_006', '珊瑚 黄色 细', 'Nature/Sea', ['珊瑚', '海洋', '海底', '水下', '海边', '黄色', '细']),
 'ziran.583': ('coral_007', '珊瑚 黄色 团', 'Nature/Sea', ['珊瑚', '海洋', '海底', '水下', '海边', '黄色', '团']),
 'ziran.554': ('seaweed_001', '海草 叶片', 'Nature/Sea', ['海草', '水草', '海洋', '海底', '水下', '海边', '叶片']),
 'ziran.586': ('coral_008', '珊瑚 黄色 长', 'Nature/Sea', ['珊瑚', '海洋', '海底', '水下', '海边', '黄色', '长']),
 'ziran.261': ('rock_brown_flat_009', '棕色扁岩石 09', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '扁平']),
 'ziran.480': ('rock_grey_flat_009', '灰色扁岩石 09', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '扁平']),
 'ziran.577': ('sponge_002', '海绵 管状', 'Nature/Sea', ['海绵', '海底植物', '海洋', '海底', '水下', '海边', '管状']),
 'ziran.567': ('clam_001', '贝壳 米色', 'Nature/Sea', ['贝壳', '蚌', '扇贝', '海洋', '海底', '水下', '海边', '米色']),
 'ziran.578': ('sponge_003', '海绵 管状 丛', 'Nature/Sea', ['海绵', '海底植物', '海洋', '海底', '水下', '海边', '管状', '丛']),
 'ziran.557': ('clam_002', '贝壳 橙色 扇贝', 'Nature/Sea', ['贝壳', '蚌', '扇贝', '海洋', '海底', '水下', '海边', '橙色']),
 'ziran.576': ('coral_009', '珊瑚 青色 扇形', 'Nature/Sea', ['珊瑚', '海洋', '海底', '水下', '海边', '青色', '扇形']),
 'ziran.255': ('rock_brown_018', '棕色岩石 18', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.474': ('rock_grey_018', '灰色岩石 18', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.581': ('sea_anemone_001', '海葵 蓝紫 闭合', 'Nature/Sea', ['海葵', '海洋', '海底', '水下', '海边', '蓝紫', '闭合']),
 'ziran.582': ('sea_anemone_002', '海葵 紫色 闭合', 'Nature/Sea', ['海葵', '海洋', '海底', '水下', '海边', '紫色', '闭合']),
 'ziran.580': ('sea_anemone_003', '海葵 黄绿 闭合', 'Nature/Sea', ['海葵', '海洋', '海底', '水下', '海边', '黄绿', '闭合']),
 'ziran.250': ('rock_brown_019', '棕色岩石 19', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.469': ('rock_grey_019', '灰色岩石 19', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.579': ('sea_cucumber_001', '海参', 'Nature/Sea', ['海参', '蓝色', '海洋', '海底', '水下', '海边']),
 'ziran.569': ('sea_anemone_004', '海葵 紫色 张开', 'Nature/Sea', ['海葵', '海洋', '海底', '水下', '海边', '紫色', '张开']),
 'ziran.574': ('seaweed_002', '海草 青色', 'Nature/Sea', ['海草', '水草', '海洋', '海底', '水下', '海边', '青色']),
 'ziran.573': ('seaweed_003', '海草 粉色', 'Nature/Sea', ['海草', '水草', '海洋', '海底', '水下', '海边', '粉色']),
 'ziran.256': ('rock_brown_flat_010', '棕色扁岩石 10', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '扁平']),
 'ziran.475': ('rock_grey_flat_010', '灰色扁岩石 10', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '扁平']),
 'ziran.570': ('sea_anemone_005', '海葵 灰绿 张开', 'Nature/Sea', ['海葵', '海洋', '海底', '水下', '海边', '灰绿', '张开']),
 'ziran.575': ('coral_010', '珊瑚 紫色 枝状', 'Nature/Sea', ['珊瑚', '海洋', '海底', '水下', '海边', '紫色', '枝状']),
 'ziran.572': ('starfish_001', '海星 粉色', 'Nature/Sea', ['海星', '沙滩', '海洋', '海底', '水下', '海边', '粉色']),
 'ziran.571': ('starfish_002', '海星 橙色', 'Nature/Sea', ['海星', '沙滩', '海洋', '海底', '水下', '海边', '橙色']),
 'ziran.253': ('rock_brown_020', '棕色岩石 20', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.472': ('rock_grey_020', '灰色岩石 20', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.251': ('rock_brown_021', '棕色岩石 21', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.470': ('rock_grey_021', '灰色岩石 21', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.254': ('rock_brown_flat_011', '棕色扁岩石 11', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '扁平']),
 'ziran.473': ('rock_grey_flat_011', '灰色扁岩石 11', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '扁平']),
 'ziran.262': ('rock_brown_022', '棕色岩石 22', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.481': ('rock_grey_022', '灰色岩石 22', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.252': ('rock_brown_023', '棕色岩石 23', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.471': ('rock_grey_023', '灰色岩石 23', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.258': ('rock_brown_024', '棕色岩石 24', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.477': ('rock_grey_024', '灰色岩石 24', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.257': ('rock_brown_025', '棕色岩石 25', 'Nature/Rock', ['岩石', '石头', '石块', '棕色']),
 'ziran.476': ('rock_grey_025', '灰色岩石 25', 'Nature/Rock', ['岩石', '石头', '石块', '灰色']),
 'ziran.264': ('rock_brown_tall_009', '棕色高岩石 09', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '高大']),
 'ziran.483': ('rock_grey_tall_009', '灰色高岩石 09', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '高大']),
 'ziran.265': ('rock_brown_flat_012', '棕色扁岩石 12', 'Nature/Rock', ['岩石', '石头', '石块', '棕色', '扁平']),
 'ziran.484': ('rock_grey_flat_012', '灰色扁岩石 12', 'Nature/Rock', ['岩石', '石头', '石块', '灰色', '扁平']),
 'ziran.591': ('cattail_001', '香蒲 丛', 'Nature/Plant', ['香蒲', '芦苇', '水生植物', '池塘', '湖边', '水', '丛']),
 'ziran.271': ('grass_001', '草丛 01', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.592': ('cattail_002', '香蒲 细', 'Nature/Plant', ['香蒲', '芦苇', '水生植物', '池塘', '湖边', '水', '细']),
 'ziran.814': ('lily_pad_001', '荷叶 叶簇', 'Nature/Plant', ['荷叶', '睡莲叶', '水生植物', '池塘', '湖边', '水', '叶簇']),
 'ziran.803': ('grass_002', '草丛 02', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.593': ('cattail_003', '香蒲 单株', 'Nature/Plant', ['香蒲', '芦苇', '水生植物', '池塘', '湖边', '水', '单株']),
 'ziran.551': ('shell_003', '海螺 粉色', 'Nature/Sea', ['海螺', '贝壳', '海洋', '海底', '水下', '海边', '粉色']),
 'ziran.802': ('grass_003', '草丛 03', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.596': ('lily_pad_002', '荷叶 立叶', 'Nature/Plant', ['荷叶', '睡莲叶', '水生植物', '池塘', '湖边', '水', '立叶']),
 'ziran.552': ('shell_004', '海螺 米色 尖顶', 'Nature/Sea', ['海螺', '贝壳', '海洋', '海底', '水下', '海边', '米色', '尖顶']),
 'ziran.800': ('lily_pad_003', '荷叶 叶丛', 'Nature/Plant', ['荷叶', '睡莲叶', '水生植物', '池塘', '湖边', '水', '叶丛']),
 'ziran.793': ('grass_004', '草丛 04', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.599': ('lily_pad_004', '荷叶 小', 'Nature/Plant', ['荷叶', '睡莲叶', '水生植物', '池塘', '湖边', '水', '小']),
 'ziran.801': ('grass_005', '草丛 05', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.598': ('duckweed_001', '浮萍 01', 'Nature/Plant', ['浮萍', '水面', '水生植物', '池塘', '湖边', '水']),
 'ziran.813': ('leaf_plant_001', '叶丛 01', 'Nature/Plant', ['叶丛', '植物', '绿叶', '低矮植物']),
 'ziran.568': ('shell_005', '海螺 粉色 长', 'Nature/Sea', ['海螺', '贝壳', '海洋', '海底', '水下', '海边', '粉色', '长']),
 'ziran.794': ('grass_006', '草丛 06', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.600': ('duckweed_002', '浮萍 02', 'Nature/Plant', ['浮萍', '水面', '水生植物', '池塘', '湖边', '水']),
 'ziran.812': ('leaf_plant_002', '叶丛 02', 'Nature/Plant', ['叶丛', '植物', '绿叶', '低矮植物']),
 'ziran.798': ('block_grass_001', '几何草丛 01', 'Nature/Grass', ['草', '草丛', '杂草', '植物', '方块', '几何']),
 'ziran.597': ('lily_pad_005', '荷叶 大', 'Nature/Plant', ['荷叶', '睡莲叶', '水生植物', '池塘', '湖边', '水', '大']),
 'ziran.558': ('shell_006', '海螺 紫色', 'Nature/Sea', ['海螺', '贝壳', '海洋', '海底', '水下', '海边', '紫色']),
 'ziran.809': ('grass_007', '草丛 07', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.797': ('block_grass_002', '几何草丛 02', 'Nature/Grass', ['草', '草丛', '杂草', '植物', '方块', '几何']),
 'ziran.595': ('lotus_001', '荷花', 'Nature/Flower', ['荷花', '花', '粉色', '水生植物', '池塘', '湖边', '水']),
 'ziran.556': ('shell_007', '海螺 米色', 'Nature/Sea', ['海螺', '贝壳', '海洋', '海底', '水下', '海边', '米色']),
 'ziran.594': ('water_lily_001', '睡莲', 'Nature/Flower', ['睡莲', '花', '紫色', '水生植物', '池塘', '湖边', '水']),
 'ziran.555': ('clam_003', '贝壳 蓝灰', 'Nature/Sea', ['贝壳', '蚌', '扇贝', '海洋', '海底', '水下', '海边', '蓝灰']),
 'ziran.799': ('block_grass_003', '几何草丛 03', 'Nature/Grass', ['草', '草丛', '杂草', '植物', '方块', '几何']),
 'ziran.808': ('grass_008', '草丛 08', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.796': ('block_grass_004', '几何草丛 04', 'Nature/Grass', ['草', '草丛', '杂草', '植物', '方块', '几何']),
 'ziran.791': ('grass_009', '草丛 09', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.795': ('block_grass_005', '几何草丛 05', 'Nature/Grass', ['草', '草丛', '杂草', '植物', '方块', '几何']),
 'ziran.811': ('block_bush_001', '几何灌木 黄绿', 'Nature/Bush', ['灌木', '几何', '圆柱', '植物', '黄绿']),
 'ziran.810': ('block_bush_002', '几何灌木 绿', 'Nature/Bush', ['灌木', '几何', '圆柱', '植物', '绿']),
 'ziran.790': ('agave_001', '龙舌兰', 'Nature/Plant', ['龙舌兰', '沙漠', '多肉', '植物']),
 'ziran.807': ('grass_010', '草丛 10', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.418': ('grass_011', '草丛 11', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.820': ('grass_012', '草丛 12', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.419': ('grass_013', '草丛 13', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.818': ('grass_014', '草丛 14', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.819': ('grass_015', '草丛 15', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.817': ('leaf_plant_003', '叶丛 03', 'Nature/Plant', ['叶丛', '植物', '绿叶', '低矮植物']),
 'ziran.417': ('grass_016', '草丛 16', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.420': ('grass_017', '草丛 17', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.421': ('grass_018', '草丛 18', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.422': ('grass_019', '草丛 19', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.423': ('grass_020', '草丛 20', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.816': ('leaf_plant_004', '叶丛 04', 'Nature/Plant', ['叶丛', '植物', '绿叶', '低矮植物']),
 'ziran.815': ('leaf_plant_005', '叶丛 05', 'Nature/Plant', ['叶丛', '植物', '绿叶', '低矮植物']),
 'ziran.805': ('leaf_plant_006', '叶丛 06', 'Nature/Plant', ['叶丛', '植物', '绿叶', '低矮植物']),
 'ziran.804': ('leaf_plant_007', '叶丛 07', 'Nature/Plant', ['叶丛', '植物', '绿叶', '低矮植物']),
 'ziran.354': ('leaf_plant_008', '叶丛 08', 'Nature/Plant', ['叶丛', '植物', '绿叶', '低矮植物']),
 'ziran.806': ('leaf_plant_009', '叶丛 09', 'Nature/Plant', ['叶丛', '植物', '绿叶', '低矮植物']),
 'ziran.353': ('leaf_plant_010', '叶丛 10', 'Nature/Plant', ['叶丛', '植物', '绿叶', '低矮植物']),
 'ziran.432': ('column_cactus_001', '柱形仙人掌 01', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.389': ('column_cactus_002', '柱形仙人掌 02', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.437': ('column_cactus_003', '柱形仙人掌 03', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.394': ('column_cactus_004', '柱形仙人掌 04', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.438': ('column_cactus_005', '柱形仙人掌 05', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.370': ('column_cactus_006', '柱形仙人掌 06', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.411': ('column_cactus_007', '柱形仙人掌 07', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.369': ('thin_cactus_001', '细茎仙人掌 01', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '细茎']),
 'ziran.410': ('grass_021', '草丛 21', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
 'ziran.371': ('column_cactus_008', '柱形仙人掌 08', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.412': ('column_cactus_009', '柱形仙人掌 09', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.393': ('column_cactus_010', '柱形仙人掌 10', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.436': ('column_cactus_011', '柱形仙人掌 11', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.392': ('column_cactus_012', '柱形仙人掌 12', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.435': ('column_cactus_013', '柱形仙人掌 13', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.433': ('column_cactus_014', '柱形仙人掌 14', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.380': ('column_cactus_015', '柱形仙人掌 15', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.150': ('column_cactus_016', '柱形仙人掌 16', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.391': ('column_cactus_017', '柱形仙人掌 17', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.434': ('column_cactus_018', '柱形仙人掌 18', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.388': ('barrel_cactus_001', '球形仙人掌 01', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.431': ('barrel_cactus_002', '球形仙人掌 02', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.386': ('barrel_cactus_003', '球形仙人掌 03', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.149': ('barrel_cactus_004', '球形仙人掌 04', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.387': ('barrel_cactus_005', '球形仙人掌 05', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.429': ('barrel_cactus_006', '球形仙人掌 06', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.385': ('barrel_cactus_007', '球形仙人掌 07', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.365': ('column_cactus_019', '柱形仙人掌 19', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.406': ('column_cactus_020', '柱形仙人掌 20', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.424': ('saguaro_cactus_001', '树形仙人掌 01', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '树形', '巨柱']),
 'ziran.376': ('saguaro_cactus_002', '树形仙人掌 02', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '树形', '巨柱']),
 'ziran.428': ('column_cactus_021', '柱形仙人掌 21', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.427': ('column_cactus_022', '柱形仙人掌 22', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.383': ('column_cactus_023', '柱形仙人掌 23', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.405': ('barrel_cactus_008', '球形仙人掌 08', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.363': ('barrel_cactus_009', '球形仙人掌 09', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.154': ('barrel_cactus_010', '球形仙人掌 10', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.364': ('barrel_cactus_011', '球形仙人掌 11', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.153': ('barrel_cactus_012', '球形仙人掌 12', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.382': ('barrel_cactus_013', '球形仙人掌 13', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.381': ('barrel_cactus_014', '球形仙人掌 14', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.152': ('barrel_cactus_015', '球形仙人掌 15', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.151': ('barrel_cactus_016', '球形仙人掌 16', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.379': ('barrel_cactus_017', '球形仙人掌 17', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.378': ('barrel_cactus_018', '球形仙人掌 18', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.426': ('barrel_cactus_019', '球形仙人掌 19', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.425': ('barrel_cactus_020', '球形仙人掌 20', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.375': ('prickly_pear_001', '仙人掌掌片 01', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '掌片', '仙人掌果']),
 'ziran.416': ('prickly_pear_002', '仙人掌掌片 02', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '掌片', '仙人掌果']),
 'ziran.374': ('prickly_pear_003', '仙人掌掌片 03', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '掌片', '仙人掌果']),
 'ziran.415': ('prickly_pear_004', '仙人掌掌片 04', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '掌片', '仙人掌果']),
 'ziran.372': ('thin_cactus_002', '细茎仙人掌 02', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '细茎']),
 'ziran.413': ('thin_cactus_003', '细茎仙人掌 03', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '细茎']),
 'ziran.373': ('thin_cactus_004', '细茎仙人掌 04', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '细茎']),
 'ziran.414': ('thin_cactus_005', '细茎仙人掌 05', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '细茎']),
 'ziran.368': ('column_cactus_024', '柱形仙人掌 24', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.409': ('column_cactus_025', '柱形仙人掌 25', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.408': ('column_cactus_026', '柱形仙人掌 26', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.367': ('column_cactus_027', '柱形仙人掌 27', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.366': ('column_cactus_028', '柱形仙人掌 28', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.407': ('column_cactus_029', '柱形仙人掌 29', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.398': ('saguaro_cactus_003', '树形仙人掌 03', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '树形', '巨柱']),
 'ziran.359': ('saguaro_cactus_004', '树形仙人掌 04', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '树形', '巨柱']),
 'ziran.360': ('saguaro_cactus_005', '树形仙人掌 05', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '树形', '巨柱']),
 'ziran.399': ('saguaro_cactus_006', '树形仙人掌 06', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '树形', '巨柱']),
 'ziran.400': ('saguaro_cactus_007', '树形仙人掌 07', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '树形', '巨柱']),
 'ziran.361': ('saguaro_cactus_008', '树形仙人掌 08', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '树形', '巨柱']),
 'ziran.396': ('saguaro_cactus_009', '树形仙人掌 09', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '树形', '巨柱']),
 'ziran.357': ('saguaro_cactus_010', '树形仙人掌 10', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '树形', '巨柱']),
 'ziran.397': ('saguaro_cactus_011', '树形仙人掌 11', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '树形', '巨柱']),
 'ziran.358': ('saguaro_cactus_012', '树形仙人掌 12', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '树形', '巨柱']),
 'ziran.404': ('prickly_pear_005', '仙人掌掌片 05', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '掌片', '仙人掌果']),
 'ziran.362': ('prickly_pear_006', '仙人掌掌片 06', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '掌片', '仙人掌果']),
 'ziran.403': ('flower_001', '大王花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '大王花']),
 'ziran.401': ('berry_bush_001', '浆果', 'Nature/Plant', ['浆果', '果子', '树莓', '植物']),
 'ziran.402': ('gem_022', '宝石 琥珀', 'Nature/Crystal', ['宝石', '珠宝', '财宝', '水晶', '琥珀']),
 'ziran.270': ('plant_stem_001', '绿茎 01', 'Nature/Plant', ['茎', '竹笋', '绿色', '植物']),
 'ziran.748': ('plant_stem_002', '绿茎 02', 'Nature/Plant', ['茎', '竹笋', '绿色', '植物']),
 'ziran.269': ('sprout_001', '幼苗 01', 'Nature/Plant', ['幼苗', '嫩芽', '发芽', '植物']),
 'ziran.749': ('sprout_002', '幼苗 02', 'Nature/Plant', ['幼苗', '嫩芽', '发芽', '植物']),
 'ziran.268': ('flower_002', '橙色平花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '橙色平花']),
 'ziran.750': ('flower_003', '深蓝平花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '深蓝平花']),
 'ziran.753': ('flower_004', '紫色小花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '紫橙小花']),
 'ziran.752': ('flower_005', '白花 高茎', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '白花', '高茎']),
 'ziran.755': ('flower_006', '暗红平花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '暗红平花']),
 'ziran.736': ('flower_007', '浅蓝花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '浅蓝花']),
 'ziran.737': ('flower_008', '白花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '白花']),
 'ziran.738': ('flower_009', '粉花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '粉花']),
 'ziran.759': ('flower_010', '浅蓝雏菊', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '浅蓝雏菊']),
 'ziran.764': ('flower_011', '黄绿平花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '黄绿平花']),
 'ziran.735': ('flower_012', '黄花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '黄花']),
 'ziran.754': ('flower_013', '粉红小花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '紫红小花']),
 'ziran.758': ('flower_014', '红色平花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '红色平花']),
 'ziran.751': ('flower_015', '向日葵花盘', 'Nature/Flower', ['花', '花朵', '植物', '装饰']),
 'ziran.730': ('flower_016', '红花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '红花']),
 'ziran.731': ('flower_017', '粉色雏菊', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '粉色雏菊']),
 'ziran.732': ('flower_018', '深紫花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '深紫花']),
 'ziran.733': ('flower_019', '深蓝花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '深蓝花']),
 'ziran.734': ('flower_020', '白色雏菊', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '白色雏菊']),
 'ziran.761': ('flower_021', '薰衣草 小', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '薰衣草', '小']),
 'ziran.762': ('flower_022', '马蹄莲', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '马蹄莲']),
 'ziran.745': ('flower_023', '紫色花瓣', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '紫色花瓣']),
 'ziran.746': ('flower_024', '深蓝花瓣', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '深蓝花瓣']),
 'ziran.747': ('sprout_003', '幼苗 03', 'Nature/Plant', ['幼苗', '嫩芽', '发芽', '植物']),
 'ziran.740': ('flower_025', '粉色花苞', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '粉色花苞']),
 'ziran.739': ('flower_026', '粉色罂粟', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '粉色罂粟']),
 'ziran.742': ('flower_027', '紫色风铃花', 'Nature/Flower', ['花', '花朵', '植物', '装饰']),
 'ziran.743': ('flower_028', '白色花苞', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '白色花苞']),
 'ziran.741': ('flower_029', '紫色花丛', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '紫色花丛']),
 'ziran.760': ('flower_030', '红色郁金香', 'Nature/Flower', ['花', '花朵', '植物', '装饰']),
 'ziran.601': ('flower_031', '白玫瑰丛', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '白玫瑰丛']),
 'ziran.744': ('flower_032', '薰衣草', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '薰衣草']),
 'ziran.757': ('flower_033', '毛地黄', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '毛地黄']),
 'ziran.767': ('mushroom_001', '蘑菇 蓝色尖帽', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '蓝色尖帽']),
 'ziran.786': ('mushroom_002', '蘑菇 棕色', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '棕色']),
 'ziran.768': ('mushroom_003', '蘑菇 青白', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '青白']),
 'ziran.766': ('mushroom_004', '蘑菇 棕色扁帽', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '棕色扁帽']),
 'ziran.787': ('mushroom_005', '蘑菇 洋红', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '洋红']),
 'ziran.783': ('mushroom_006', '蘑菇 黄褐扁帽', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '黄褐扁帽']),
 'ziran.774': ('mushroom_007', '蘑菇 红色', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '红色']),
 'ziran.776': ('mushroom_008', '蘑菇 橙色层菌', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '橙色层菌']),
 'ziran.267': ('mushroom_009', '蘑菇 蓝色', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '蓝色']),
 'ziran.772': ('mushroom_010', '蘑菇 黄褐', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '黄褐']),
 'ziran.266': ('mushroom_011', '蘑菇 绿色', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '绿色']),
 'ziran.784': ('mushroom_012', '蘑菇 墨绿尖帽', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '墨绿尖帽']),
 'ziran.777': ('mushroom_013', '蘑菇 牛肝菌', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '牛肝菌']),
 'ziran.782': ('mushroom_014', '蘑菇 紫色', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '紫色']),
 'ziran.785': ('mushroom_015', '蘑菇 暗红', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '暗红']),
 'ziran.781': ('mushroom_016', '蘑菇 红色钟形', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '红色钟形']),
 'ziran.775': ('mushroom_017', '蘑菇 深棕', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '深棕']),
 'ziran.770': ('mushroom_018', '蘑菇 粉色尖帽', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '粉色尖帽']),
 'ziran.780': ('mushroom_019', '蘑菇 红色 圆', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '红色', '圆']),
 'ziran.771': ('mushroom_020', '蘑菇 牛肝菌 暗红', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '牛肝菌', '暗红']),
 'ziran.778': ('mushroom_021', '蘑菇 青色', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '青色']),
 'ziran.779': ('mushroom_022', '蘑菇 棕色 圆', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '棕色', '圆']),
 'ziran.765': ('mushroom_023', '蘑菇 深蓝羊肚菌', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物']),
 'ziran.769': ('mushroom_024', '蘑菇 青色尖帽', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '青色尖帽']),
 'ziran.773': ('mushroom_025', '蘑菇 橙色丛生', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '植物', '橙色丛生']),
 'ziran.789': ('dry_shrub_001', '枯灌木 01', 'Nature/Bush', ['枯枝', '枯草', '干枯', '荒漠']),
 'ziran.788': ('dry_shrub_002', '枯灌木 02', 'Nature/Bush', ['枯枝', '枯草', '干枯', '荒漠']),
 'ziran.355': ('dry_shrub_003', '枯灌木 03', 'Nature/Bush', ['枯枝', '枯草', '干枯', '荒漠']),
 'ziran.349': ('dry_shrub_004', '枯灌木 04', 'Nature/Bush', ['枯枝', '枯草', '干枯', '荒漠']),
 'ziran.356': ('dry_shrub_005', '枯灌木 05', 'Nature/Bush', ['枯枝', '枯草', '干枯', '荒漠']),
 'ziran.351': ('dry_shrub_006', '枯灌木 06', 'Nature/Bush', ['枯枝', '枯草', '干枯', '荒漠']),
 'ziran.352': ('dry_shrub_007', '枯灌木 07', 'Nature/Bush', ['枯枝', '枯草', '干枯', '荒漠']),
 'ziran.348': ('dry_shrub_008', '枯灌木 08', 'Nature/Bush', ['枯枝', '枯草', '干枯', '荒漠']),
 'ziran.345': ('dry_shrub_009', '枯灌木 09', 'Nature/Bush', ['枯枝', '枯草', '干枯', '荒漠']),
 'ziran.347': ('dry_shrub_010', '枯灌木 10', 'Nature/Bush', ['枯枝', '枯草', '干枯', '荒漠']),
 'ziran.343': ('dry_shrub_011', '枯灌木 11', 'Nature/Bush', ['枯枝', '枯草', '干枯', '荒漠']),
 'ziran.344': ('dry_shrub_012', '枯灌木 12', 'Nature/Bush', ['枯枝', '枯草', '干枯', '荒漠']),
 'ziran.346': ('dry_shrub_013', '枯灌木 13', 'Nature/Bush', ['枯枝', '枯草', '干枯', '荒漠']),
 'ziran.350': ('dry_shrub_014', '枯灌木 14', 'Nature/Bush', ['枯枝', '枯草', '干枯', '荒漠']),
 'ziran.340': ('skull_001', '动物头骨', 'Nature/Bone', ['骨头', '骸骨', '荒漠', '恐怖', '头骨']),
 'ziran.338': ('skull_002', '动物头骨 鹿角', 'Nature/Bone', ['骨头', '骸骨', '荒漠', '恐怖', '头骨', '鹿角']),
 'ziran.339': ('skull_003', '动物头骨 鹿角 侧', 'Nature/Bone', ['骨头', '骸骨', '荒漠', '恐怖', '头骨', '鹿角', '侧']),
 'ziran.341': ('skull_004', '动物头骨 长嘴', 'Nature/Bone', ['骨头', '骸骨', '荒漠', '恐怖', '头骨', '长嘴']),
 'ziran.342': ('skull_005', '动物头骨 卷角', 'Nature/Bone', ['骨头', '骸骨', '荒漠', '恐怖', '头骨', '卷角']),
 'ziran.336': ('teeth_001', '獠牙', 'Nature/Bone', ['骨头', '骸骨', '荒漠', '恐怖', '牙齿']),
 'ziran.337': ('horn_001', '兽角', 'Nature/Bone', ['骨头', '骸骨', '荒漠', '恐怖', '角']),
 'ziran.335': ('skull_006', '动物头骨 牛角', 'Nature/Bone', ['骨头', '骸骨', '荒漠', '恐怖', '头骨', '牛角']),
 'ziran.333': ('ribcage_001', '肋骨 01', 'Nature/Bone', ['骨头', '骸骨', '荒漠', '恐怖', '肋骨']),
 'ziran.334': ('ribcage_002', '肋骨 02', 'Nature/Bone', ['骨头', '骸骨', '荒漠', '恐怖', '肋骨']),
 'ziran.332': ('ribcage_003', '肋骨 03', 'Nature/Bone', ['骨头', '骸骨', '荒漠', '恐怖', '肋骨']),
 'ziran.189': ('dead_branch_015', '枯枝 15', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.187': ('dead_branch_016', '枯枝 16', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.188': ('dead_branch_017', '枯枝 17', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.395': ('column_cactus_030', '柱形仙人掌 30', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.377': ('barrel_cactus_021', '球形仙人掌 21', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.384': ('column_cactus_031', '柱形仙人掌 31', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.390': ('column_cactus_032', '柱形仙人掌 32', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '柱形']),
 'ziran.430': ('barrel_cactus_022', '球形仙人掌 22', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '球形']),
 'ziran.684': ('dead_tree_007', '枯树 白色 多枝', 'Nature/Tree', ['树', '枯树', '秃树', '枯木', '荒野', '白色', '双株']),
 'ziran.669': ('dead_branch_018', '枯枝 18', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.667': ('dead_branch_019', '枯枝 19', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.668': ('dead_branch_020', '枯枝 20', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.690': ('dead_tree_008', '枯树 矮 粗根', 'Nature/Tree', ['树', '枯树', '秃树', '枯木', '荒野', '矮']),
 'ziran.701': ('dead_branch_021', '枯枝 21', 'Nature/Wood', ['枯枝', '树枝', '木头', '荒野']),
 'ziran.756': ('flower_034', '橙色小花', 'Nature/Flower', ['花', '花朵', '植物', '装饰']),
 'ziran.763': ('flower_035', '深紫小花', 'Nature/Flower', ['花', '花朵', '植物', '装饰']),
 'ziran.792': ('grass_022', '草丛 22', 'Nature/Grass', ['草', '草丛', '杂草', '植物']),
}
assert len({n[0] for n in names.values()}) == len(names), 'Duplicate names'
assert all(len(n[3]) >= 3 for n in names.values()), 'At least 3 keywords per asset'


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

# Import the pack; its loose objects are grouped into assets below.
with bpy.data.libraries.load(str(BLEND), link=False) as (lib_src, lib_dst):
    lib_dst.objects = list(lib_src.objects)
meshes = {}
for o in lib_dst.objects:
    if o is not None and o.type == 'MESH':
        bpy.context.scene.collection.objects.link(o)
        meshes[o.name] = o
bpy.context.view_layer.update()  # library-loaded objects get their world matrix only on update
for img in bpy.data.images:  # the blend links its palette relative to itself
    if Path(img.filepath.replace('\\', '/')).name == TEXTURE.name:
        img.filepath = str(TEXTURE); img.reload()
        assert img.has_data or img.size[0], 'palette texture not readable'
        img.pack()
# Group the loose objects into assets: overlapping XY boxes first (a crown and its trunk). A group of more than two is
# then split where no piece's XY centre lies inside another's box (the row of hex tiles, palms planted side by side).
boxes = {n: bounds(o) for n, o in meshes.items()}
M = .02


def cluster(members, linked):
    parent = {m: m for m in members}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for i, a in enumerate(members):
        for b in members[i + 1:]:
            if linked(a, b):
                parent[find(a)] = find(b)
    out = {}
    for m in members:
        out.setdefault(find(m), []).append(m)
    return [sorted(g) for g in out.values()]


def overlap(a, b):
    (la, ha), (lb, hb) = boxes[a], boxes[b]
    return all(la[i] - M <= hb[i] and lb[i] - M <= ha[i] for i in (0, 1))


def centre_in(a, b):
    c = (boxes[a][0] + boxes[a][1]) / 2
    return all(boxes[b][0][i] - M <= c[i] <= boxes[b][1][i] + M for i in (0, 1))


groups = {}
for g in cluster(sorted(meshes), overlap):
    for part in (cluster(g, lambda a, b: centre_in(a, b) or centre_in(b, a)) if len(g) > 2 else [g]):
        groups[part[0]] = part
# Neighbours whose boxes touch but which are separate models (two cacti side by side, dead branches, small flowers):
# checked against the previews and the studs.blend import, where only standing trees are merged.
SEPARATE = ['ziran.184', 'ziran.185', 'ziran.370', 'ziran.375', 'ziran.376', 'ziran.380', 'ziran.387', 'ziran.663',
            'ziran.664', 'ziran.665', 'ziran.687', 'ziran.695', 'ziran.753', 'ziran.754', 'ziran.791']
for key in SEPARATE:
    for n in groups.pop(key):
        groups[n] = [n]
assert set(groups) == set(names), ('Source groups changed; review the mapping first', sorted(set(groups) ^ set(names)))

# The palette the materials use, written beside the FBX files from its packed data.
textures = {}
for o in meshes.values():
    for m in o.data.materials:
        for node in (m.node_tree.nodes if m and m.use_nodes else []):
            if node.type == 'TEX_IMAGE' and node.image and node.image.name not in textures:
                img = node.image
                assert img.packed_file, f'image {img.name} not packed'
                # named after the pack's own PNG with the same bytes
                same = [p for p in SOURCE.rglob('*.png') if p.read_bytes() == img.packed_file.data]
                stem = re.sub(r'[^a-z0-9]+', '_', (same[0].stem if same else img.name).lower()).strip('_')
                path = S_EXPORT / f'{stem}.png'
                path.write_bytes(img.packed_file.data)
                textures[img.name] = path.name
                img.filepath = str(path)  # FBX export embeds from here; the blend keeps it packed

cats = {cat: collection(cat) for cat in sorted(set(n[2] for n in names.values()))}
assets = []
conversion = Matrix.Scale(SCALE, 4)
for key in sorted(groups):
    parts = [meshes[n] for n in groups[key]]
    for o in parts:
        if o.data.users > 1:
            o.data = o.data.copy()
        world = conversion @ o.matrix_world
        o.parent = None
        o.matrix_world = world
    select(parts)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if len(parts) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    source = f'{rel(BLEND)}#' + '+'.join(groups[key])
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
        if x > 0 and x + w > 400:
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

catalog = {'pack': PACK, 'kind': 'model', 'title': TITLE, 'source': rel(SOURCE), 'tool': rel(Path(__file__)),
           'usage': f'FBX 按 roblox/model/{PACK}/readme.html 的设置导入 Studio（Scale Unit = Stud）；'
                    f'或在 Blender 中打开 resource/model/{PACK}/library.blend，从资产浏览器拖用。',
           'blender': bpy.app.version_string, 'reference': rel(REFERENCE), 'master': rel(MODEL / 'library.blend'),
           'processing': {'scale': SCALE, 'units': 'whole pack x4: 5-unit tiles 20 studs, 2-stud stair steps, trees ~10-25 studs', 'axis': 'Blender source, Z-up, no rotation',
                          'pivot': 'bottom 1% support-band center', 'material': 'source palette PandaMat.png, embedded and beside the FBX'},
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
page = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>自然植物素材库</title>'
        '<style>body{font:16px system-ui;background:#eef2ee;color:#233b32;margin:28px}header{max-width:1000px;margin:0 auto 30px}input{padding:12px;width:90%;max-width:600px}'
        '.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:20px}article{background:white;padding:15px;border-radius:12px}img{width:100%;border-radius:8px}'
        'h2{font-size:20px}p,small{overflow-wrap:anywhere}small{display:block;font-size:11px;color:#65766c;margin-top:12px}a{color:#14684c}</style>'
        f'<header><h1>自然植物素材库</h1><p>{len(assets)} 件 · 来源 Natural_Plants（C1832） · 每个 FBX 在自身落脚原点 · 模型库包含人物与单位方块</p>'
        '<p>尺寸顺序：Blender X / Y / Z，按项目 stud 比例（整包统一放大 4 倍：地块 20 stud，台阶每级 2 stud，树约 10–25 stud，花和蘑菇 1–2 stud）。预览按单件自动取景，不代表相同缩放。导入时 Scale Unit 选择 Stud。</p>'
        f'<p><a href="library.blend">打开模型库 blend</a> · <a href="{readme}">Roblox 导入说明</a></p>'
        '<input id="search" placeholder="搜索中文名、关键词、英文名或类别"></header><div class="grid">' + ''.join(cards) +
        '</div><script>document.getElementById("search").addEventListener("input",e=>{let q=e.target.value.toLowerCase();'
        'document.querySelectorAll("article").forEach(a=>a.hidden=!a.dataset.search.toLowerCase().includes(q))})</script></html>')
(S_MODEL / 'index.html').write_text(page, encoding='utf-8')

tex_items = ''.join(f'<li><code>{t}</code></li>' for t in textures.values())
readme_page = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
               '<title>自然植物 · Roblox 导入说明</title><style>body{margin:0;background:#f4f6f2;color:#18312e;font:16px/1.8 system-ui,"Microsoft YaHei",sans-serif}'
               'main{max-width:900px;margin:auto;padding:40px 30px}code{background:#edf2ed;padding:2px 5px;border-radius:4px}</style></head><body><main>'
               f'<h1>自然植物 · Roblox 导入说明</h1><p>本目录含 {len(assets)} 个 FBX（每件一个，位于自身落脚原点）和调色板贴图。资产清单见 <code>catalog/{PACK}.json</code>，预览见 <code>resource/model/{PACK}/index.html</code>。</p>'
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
assert len(list((S_MODEL / 'previews').glob('*.png'))) == len(assets)
sys.path.insert(0, str(ROOT / 'tools'))
from publish import publish
publish(dirs=[(S_EXPORT, EXPORT), (S_MODEL, MODEL)], files=[(S_CATALOG, CATALOG)])
import runpy
runpy.run_path(str(ROOT / 'tools/build_browse.py'))['build']()
print('EXPORT_COMPLETE', len(assets), 'assets', flush=True)
