"""Blender background entry point for the Low-Poly Forest Nature Set (J280). See forest_nature.html.

blender --background --factory-startup --python-exit-code 1 --python tools/model/parsers/forest_nature.py
Reads source/model/Low_Poly_Forest_Nature_Set/forest_nature_set_all_in.blend (167 objects, one per asset, in ten
collections; the display ground SimpleGround is left out) with its palette tex/texture_gradient.png, and writes
resource/model/forest_nature/, roblox/model/forest_nature/ and catalog/forest_nature.json, built in
tools/work/forest_nature/stage/ and published at once (tools/publish.py).
"""
import html, json, math, os, re, shutil, sys
from pathlib import Path
import bpy, bmesh
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
REFERENCE = ROOT / 'tools/model/reference.blend'
SOURCE = ROOT / 'source/model/Low_Poly_Forest_Nature_Set'
BLEND = SOURCE / 'forest_nature_set_all_in.blend'
TEXTURE = SOURCE / 'tex/texture_gradient.png'  # the blend links it as //tex\texture_gradient.png
GROUND = 'SimpleGround'  # the display ground under the whole set, not an asset
PACK = 'forest_nature'
TITLE = 'Low-Poly Forest Nature Set (J280)'
MODEL = ROOT / 'resource/model' / PACK
# --reuse-previews: take the published previews instead of rendering them again (the models must be unchanged)
REUSE_PREVIEWS = '--reuse-previews' in sys.argv
EXPORT = ROOT / 'roblox/model' / PACK
CATALOG = ROOT / 'catalog' / f'{PACK}.json'
SCALE = 1.0  # the set is already at stud scale beside the 5.719-stud player: trees 4-46 studs, bushes 1-7, mushrooms
            # ~0.3; same as the studs.blend import
STAGE = ROOT / 'tools/work' / PACK / 'stage'
S_MODEL, S_EXPORT, S_CATALOG = STAGE / 'resource', STAGE / 'roblox', STAGE / 'catalog.json'
shutil.rmtree(STAGE, ignore_errors=True)
for p in [S_EXPORT, S_MODEL / 'previews']:
    p.mkdir(parents=True)

# Source object -> (name, Chinese name, category, keywords). Names never change once published.
names = {
 'Amanita_group_red': ('amanita_group_red', '毒蝇伞 一丛', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '毒蝇伞', '毒蘑菇', '红色', '一丛', '蘑菇丛']),
 'Amanita_red': ('amanita_red', '毒蝇伞', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '毒蝇伞', '毒蘑菇', '红色']),
 'Branch_average_bare': ('branch_average_bare', '中型树枝 光秃', 'Nature/Wood', ['树枝', '枯枝', '木头', '森林', '光秃']),
 'Branch_average_leaves': ('branch_average_leaves', '中型树枝 带叶', 'Nature/Wood', ['树枝', '枯枝', '木头', '森林', '带叶']),
 'Branch_big_bare': ('branch_big_bare', '大树枝 光秃', 'Nature/Wood', ['树枝', '枯枝', '木头', '森林', '光秃']),
 'Branch_big_leaves': ('branch_big_leaves', '大树枝 带叶', 'Nature/Wood', ['树枝', '枯枝', '木头', '森林', '带叶']),
 'Branch_small_bare': ('branch_small_bare', '小树枝 光秃', 'Nature/Wood', ['树枝', '枯枝', '木头', '森林', '光秃']),
 'Branch_small_leaves': ('branch_small_leaves', '小树枝 带叶', 'Nature/Wood', ['树枝', '枯枝', '木头', '森林', '带叶']),
 'Bush_average': ('bush_average', '中型灌木', 'Nature/Bush', ['灌木', '树丛', '植物', '森林']),
 'Bush_average_bare': ('bush_average_bare', '中型灌木 光秃', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '光秃']),
 'Bush_average_blueberry': ('bush_average_blueberry', '中型灌木 蓝莓', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '蓝莓', '浆果']),
 'Bush_average_cowberry': ('bush_average_cowberry', '中型灌木 越橘', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '越橘', '浆果']),
 'Bush_average_flowers': ('bush_average_flowers', '中型灌木 开花', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '开花']),
 'Bush_big': ('bush_big', '大灌木', 'Nature/Bush', ['灌木', '树丛', '植物', '森林']),
 'Bush_big_bare': ('bush_big_bare', '大灌木 光秃', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '光秃']),
 'Bush_big_blueberry': ('bush_big_blueberry', '大灌木 蓝莓', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '蓝莓', '浆果']),
 'Bush_big_cowberry': ('bush_big_cowberry', '大灌木 越橘', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '越橘', '浆果']),
 'Bush_big_flowers': ('bush_big_flowers', '大灌木 开花', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '开花']),
 'Bush_fern_average': ('bush_fern_average', '中型蕨丛', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '蕨类', '蕨']),
 'Bush_fern_big': ('bush_fern_big', '大蕨丛', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '蕨类', '蕨']),
 'Bush_fern_small': ('bush_fern_small', '小蕨丛', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '蕨类', '蕨']),
 'Bush_group_average': ('bush_group_average', '中型灌木丛', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '一丛']),
 'Bush_group_big': ('bush_group_big', '大灌木丛', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '一丛']),
 'Bush_group_small': ('bush_group_small', '小灌木丛', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '一丛']),
 'Bush_plain_average': ('bush_plain_average', '中型低矮灌木', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '低矮']),
 'Bush_plain_big': ('bush_plain_big', '大低矮灌木', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '低矮']),
 'Bush_plain_small': ('bush_plain_small', '小低矮灌木', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '低矮']),
 'Bush_raspberries': ('bush_raspberries', '树莓丛', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '树莓', '浆果']),
 'Bush_raspberries_bare': ('bush_raspberries_bare', '树莓丛 光秃', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '树莓', '浆果', '光秃']),
 'Bush_raspberries_berry': ('bush_raspberries_berry', '树莓丛 结果', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '树莓', '浆果', '结果']),
 'Bush_raspberries_flowers': ('bush_raspberries_flowers', '树莓丛 开花', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '树莓', '浆果', '开花']),
 'Bush_small': ('bush_small', '小灌木', 'Nature/Bush', ['灌木', '树丛', '植物', '森林']),
 'Bush_small_bare': ('bush_small_bare', '小灌木 光秃', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '光秃']),
 'Bush_small_blueberry': ('bush_small_blueberry', '小灌木 蓝莓', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '蓝莓', '浆果']),
 'Bush_small_cowberry': ('bush_small_cowberry', '小灌木 越橘', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '越橘', '浆果']),
 'Bush_small_flowers': ('bush_small_flowers', '小灌木 开花', 'Nature/Bush', ['灌木', '树丛', '植物', '森林', '开花']),
 'Flower_bush_blue': ('flower_bush_blue', '蓝色花丛', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '蓝色', '花丛']),
 'Flower_bush_purple': ('flower_bush_purple', '紫色花丛', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '紫色', '花丛']),
 'Flower_bush_red': ('flower_bush_red', '红色花丛', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '红色', '花丛']),
 'Flower_bush_white': ('flower_bush_white', '白色花丛', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '白色', '花丛']),
 'Flower_bush_yellow': ('flower_bush_yellow', '黄色花丛', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '黄色', '花丛']),
 'Flower_high_blue': ('flower_high_blue', '蓝色高茎花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '蓝色', '高茎花']),
 'Flower_high_purple': ('flower_high_purple', '紫色高茎花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '紫色', '高茎花']),
 'Flower_high_red': ('flower_high_red', '红色高茎花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '红色', '高茎花']),
 'Flower_high_white': ('flower_high_white', '白色高茎花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '白色', '高茎花']),
 'Flower_high_yellow': ('flower_high_yellow', '黄色高茎花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '黄色', '高茎花']),
 'Flower_small_blue': ('flower_small_blue', '蓝色小花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '蓝色', '小花']),
 'Flower_small_purple': ('flower_small_purple', '紫色小花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '紫色', '小花']),
 'Flower_small_red': ('flower_small_red', '红色小花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '红色', '小花']),
 'Flower_small_white': ('flower_small_white', '白色小花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '白色', '小花']),
 'Flower_small_yellow': ('flower_small_yellow', '黄色小花', 'Nature/Flower', ['花', '花朵', '植物', '装饰', '黄色', '小花']),
 'Grass_bush_high_01': ('grass_bush_high_01', '草丛 高 01', 'Nature/Grass', ['草', '草丛', '杂草', '植物', '高草']),
 'Grass_bush_high_02': ('grass_bush_high_02', '草丛 高 02', 'Nature/Grass', ['草', '草丛', '杂草', '植物', '高草']),
 'Grass_bush_low_01': ('grass_bush_low_01', '草丛 矮 01', 'Nature/Grass', ['草', '草丛', '杂草', '植物', '矮草']),
 'Grass_bush_low_02': ('grass_bush_low_02', '草丛 矮 02', 'Nature/Grass', ['草', '草丛', '杂草', '植物', '矮草']),
 'Grass_plain_high_01': ('grass_plain_high_01', '草 高 01', 'Nature/Grass', ['草', '草丛', '杂草', '植物', '高草']),
 'Grass_plain_high_02': ('grass_plain_high_02', '草 高 02', 'Nature/Grass', ['草', '草丛', '杂草', '植物', '高草']),
 'Grass_plain_low_01': ('grass_plain_low_01', '草 矮 01', 'Nature/Grass', ['草', '草丛', '杂草', '植物', '矮草']),
 'Grass_plain_low_02': ('grass_plain_low_02', '草 矮 02', 'Nature/Grass', ['草', '草丛', '杂草', '植物', '矮草']),
 'Log_big_hollow': ('log_big_hollow', '大原木 空心', 'Nature/Wood', ['原木', '木头', '树干', '倒木', '空心']),
 'Log_big_knotty': ('log_big_knotty', '大原木 多节', 'Nature/Wood', ['原木', '木头', '树干', '倒木', '多节']),
 'Log_big_regular': ('log_big_regular', '大原木', 'Nature/Wood', ['原木', '木头', '树干', '倒木']),
 'Log_small_hollow': ('log_small_hollow', '小原木 空心', 'Nature/Wood', ['原木', '木头', '树干', '倒木', '空心']),
 'Log_small_knotty': ('log_small_knotty', '小原木 多节', 'Nature/Wood', ['原木', '木头', '树干', '倒木', '多节']),
 'Log_small_regular': ('log_small_regular', '小原木', 'Nature/Wood', ['原木', '木头', '树干', '倒木']),
 'Mushroom_big_brown': ('mushroom_big_brown', '棕色大蘑菇', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '棕色', '大蘑菇']),
 'Mushroom_big_group_brown': ('mushroom_big_group_brown', '棕色大蘑菇 一丛', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '棕色', '大蘑菇', '一丛', '蘑菇丛']),
 'Mushroom_big_group_red': ('mushroom_big_group_red', '红色大蘑菇 一丛', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '红色', '大蘑菇', '一丛', '蘑菇丛']),
 'Mushroom_big_group_white': ('mushroom_big_group_white', '白色大蘑菇 一丛', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '白色', '大蘑菇', '一丛', '蘑菇丛']),
 'Mushroom_big_group_yellow': ('mushroom_big_group_yellow', '黄色大蘑菇 一丛', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '黄色', '大蘑菇', '一丛', '蘑菇丛']),
 'Mushroom_big_red': ('mushroom_big_red', '红色大蘑菇', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '红色', '大蘑菇']),
 'Mushroom_big_white': ('mushroom_big_white', '白色大蘑菇', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '白色', '大蘑菇']),
 'Mushroom_big_yellow': ('mushroom_big_yellow', '黄色大蘑菇', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '黄色', '大蘑菇']),
 'Mushroom_flat_brown': ('mushroom_flat_brown', '棕色扁蘑菇', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '棕色', '扁蘑菇']),
 'Mushroom_flat_group_brown': ('mushroom_flat_group_brown', '棕色扁蘑菇 一丛', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '棕色', '扁蘑菇', '一丛', '蘑菇丛']),
 'Mushroom_flat_group_red': ('mushroom_flat_group_red', '红色扁蘑菇 一丛', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '红色', '扁蘑菇', '一丛', '蘑菇丛']),
 'Mushroom_flat_group_white': ('mushroom_flat_group_white', '白色扁蘑菇 一丛', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '白色', '扁蘑菇', '一丛', '蘑菇丛']),
 'Mushroom_flat_group_yellow': ('mushroom_flat_group_yellow', '黄色扁蘑菇 一丛', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '黄色', '扁蘑菇', '一丛', '蘑菇丛']),
 'Mushroom_flat_red': ('mushroom_flat_red', '红色扁蘑菇', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '红色', '扁蘑菇']),
 'Mushroom_flat_white': ('mushroom_flat_white', '白色扁蘑菇', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '白色', '扁蘑菇']),
 'Mushroom_flat_yellow': ('mushroom_flat_yellow', '黄色扁蘑菇', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '黄色', '扁蘑菇']),
 'Mushroom_high_brown': ('mushroom_high_brown', '棕色高蘑菇', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '棕色', '高蘑菇']),
 'Mushroom_high_group_brown': ('mushroom_high_group_brown', '棕色高蘑菇 一丛', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '棕色', '高蘑菇', '一丛', '蘑菇丛']),
 'Mushroom_high_group_red': ('mushroom_high_group_red', '红色高蘑菇 一丛', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '红色', '高蘑菇', '一丛', '蘑菇丛']),
 'Mushroom_high_group_white': ('mushroom_high_group_white', '白色高蘑菇 一丛', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '白色', '高蘑菇', '一丛', '蘑菇丛']),
 'Mushroom_high_group_yellow': ('mushroom_high_group_yellow', '黄色高蘑菇 一丛', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '黄色', '高蘑菇', '一丛', '蘑菇丛']),
 'Mushroom_high_red': ('mushroom_high_red', '红色高蘑菇', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '红色', '高蘑菇']),
 'Mushroom_high_white': ('mushroom_high_white', '白色高蘑菇', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '白色', '高蘑菇']),
 'Mushroom_high_yellow': ('mushroom_high_yellow', '黄色高蘑菇', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '黄色', '高蘑菇']),
 'Mushroom_wide_brown': ('mushroom_wide_brown', '棕色宽蘑菇', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '棕色', '宽蘑菇']),
 'Mushroom_wide_group_brown': ('mushroom_wide_group_brown', '棕色宽蘑菇 一丛', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '棕色', '宽蘑菇', '一丛', '蘑菇丛']),
 'Mushroom_wide_group_red': ('mushroom_wide_group_red', '红色宽蘑菇 一丛', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '红色', '宽蘑菇', '一丛', '蘑菇丛']),
 'Mushroom_wide_group_white': ('mushroom_wide_group_white', '白色宽蘑菇 一丛', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '白色', '宽蘑菇', '一丛', '蘑菇丛']),
 'Mushroom_wide_group_yellow': ('mushroom_wide_group_yellow', '黄色宽蘑菇 一丛', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '黄色', '宽蘑菇', '一丛', '蘑菇丛']),
 'Mushroom_wide_red': ('mushroom_wide_red', '红色宽蘑菇', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '红色', '宽蘑菇']),
 'Mushroom_wide_white': ('mushroom_wide_white', '白色宽蘑菇', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '白色', '宽蘑菇']),
 'Mushroom_wide_yellow': ('mushroom_wide_yellow', '黄色宽蘑菇', 'Nature/Mushroom', ['蘑菇', '菌类', '森林', '黄色', '宽蘑菇']),
 'Stone_average_01': ('stone_average_01', '中型石头 01', 'Nature/Rock', ['石头', '岩石', '石块', '森林']),
 'Stone_average_01_mossy': ('stone_average_01_mossy', '中型石头 01 长苔', 'Nature/Rock', ['石头', '岩石', '石块', '森林', '青苔', '苔藓']),
 'Stone_average_02': ('stone_average_02', '中型石头 02', 'Nature/Rock', ['石头', '岩石', '石块', '森林']),
 'Stone_average_02_mossy': ('stone_average_02_mossy', '中型石头 02 长苔', 'Nature/Rock', ['石头', '岩石', '石块', '森林', '青苔', '苔藓']),
 'Stone_average_03': ('stone_average_03', '中型石头 03', 'Nature/Rock', ['石头', '岩石', '石块', '森林']),
 'Stone_average_03_mossy': ('stone_average_03_mossy', '中型石头 03 长苔', 'Nature/Rock', ['石头', '岩石', '石块', '森林', '青苔', '苔藓']),
 'Stone_big_01': ('stone_big_01', '大石头 01', 'Nature/Rock', ['石头', '岩石', '石块', '森林']),
 'Stone_big_01_mossy': ('stone_big_01_mossy', '大石头 01 长苔', 'Nature/Rock', ['石头', '岩石', '石块', '森林', '青苔', '苔藓']),
 'Stone_big_02': ('stone_big_02', '大石头 02', 'Nature/Rock', ['石头', '岩石', '石块', '森林']),
 'Stone_big_02_mossy': ('stone_big_02_mossy', '大石头 02 长苔', 'Nature/Rock', ['石头', '岩石', '石块', '森林', '青苔', '苔藓']),
 'Stone_big_03': ('stone_big_03', '大石头 03', 'Nature/Rock', ['石头', '岩石', '石块', '森林']),
 'Stone_big_03_mossy': ('stone_big_03_mossy', '大石头 03 长苔', 'Nature/Rock', ['石头', '岩石', '石块', '森林', '青苔', '苔藓']),
 'Stone_group_average': ('stone_group_average', '中型碎石堆', 'Nature/Rock', ['石头', '岩石', '石块', '森林', '碎石', '一堆']),
 'Stone_group_average_mossy': ('stone_group_average_mossy', '中型碎石堆 长苔', 'Nature/Rock', ['石头', '岩石', '石块', '森林', '碎石', '一堆', '青苔', '苔藓']),
 'Stone_group_big': ('stone_group_big', '大碎石堆', 'Nature/Rock', ['石头', '岩石', '石块', '森林', '碎石', '一堆']),
 'Stone_group_big_mossy': ('stone_group_big_mossy', '大碎石堆 长苔', 'Nature/Rock', ['石头', '岩石', '石块', '森林', '碎石', '一堆', '青苔', '苔藓']),
 'Stone_group_small': ('stone_group_small', '小碎石堆', 'Nature/Rock', ['石头', '岩石', '石块', '森林', '碎石', '一堆']),
 'Stone_group_small_mossy': ('stone_group_small_mossy', '小碎石堆 长苔', 'Nature/Rock', ['石头', '岩石', '石块', '森林', '碎石', '一堆', '青苔', '苔藓']),
 'Stone_small_01': ('stone_small_01', '小石头 01', 'Nature/Rock', ['石头', '岩石', '石块', '森林']),
 'Stone_small_01_mossy': ('stone_small_01_mossy', '小石头 01 长苔', 'Nature/Rock', ['石头', '岩石', '石块', '森林', '青苔', '苔藓']),
 'Stone_small_02': ('stone_small_02', '小石头 02', 'Nature/Rock', ['石头', '岩石', '石块', '森林']),
 'Stone_small_02_mossy': ('stone_small_02_mossy', '小石头 02 长苔', 'Nature/Rock', ['石头', '岩石', '石块', '森林', '青苔', '苔藓']),
 'Stone_small_03': ('stone_small_03', '小石头 03', 'Nature/Rock', ['石头', '岩石', '石块', '森林']),
 'Stone_small_03_mossy': ('stone_small_03_mossy', '小石头 03 长苔', 'Nature/Rock', ['石头', '岩石', '石块', '森林', '青苔', '苔藓']),
 'Stump_average_flat': ('stump_average_flat', '中型树桩 平', 'Nature/Wood', ['树桩', '木头', '砍伐', '树根', '森林']),
 'Stump_average_high': ('stump_average_high', '中型树桩 高', 'Nature/Wood', ['树桩', '木头', '砍伐', '树根', '森林']),
 'Stump_average_hollow': ('stump_average_hollow', '中型树桩 空心', 'Nature/Wood', ['树桩', '木头', '砍伐', '树根', '森林']),
 'Stump_average_low': ('stump_average_low', '中型树桩 矮', 'Nature/Wood', ['树桩', '木头', '砍伐', '树根', '森林']),
 'Stump_big_flat': ('stump_big_flat', '大树桩 平', 'Nature/Wood', ['树桩', '木头', '砍伐', '树根', '森林']),
 'Stump_big_high': ('stump_big_high', '大树桩 高', 'Nature/Wood', ['树桩', '木头', '砍伐', '树根', '森林']),
 'Stump_big_hollow': ('stump_big_hollow', '大树桩 空心', 'Nature/Wood', ['树桩', '木头', '砍伐', '树根', '森林']),
 'Stump_big_low': ('stump_big_low', '大树桩 矮', 'Nature/Wood', ['树桩', '木头', '砍伐', '树根', '森林']),
 'Stump_small_flat': ('stump_small_flat', '小树桩 平', 'Nature/Wood', ['树桩', '木头', '砍伐', '树根', '森林']),
 'Stump_small_high': ('stump_small_high', '小树桩 高', 'Nature/Wood', ['树桩', '木头', '砍伐', '树根', '森林']),
 'Stump_small_hollow': ('stump_small_hollow', '小树桩 空心', 'Nature/Wood', ['树桩', '木头', '砍伐', '树根', '森林']),
 'Stump_small_low': ('stump_small_low', '小树桩 矮', 'Nature/Wood', ['树桩', '木头', '砍伐', '树根', '森林']),
 'Tree_Birch_bare': ('tree_birch_bare', '白桦 光秃', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '白桦', '光秃', '枯树', '冬天']),
 'Tree_Birch_regular': ('tree_birch_regular', '白桦', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '白桦']),
 'Tree_Fir_average': ('tree_fir_average', '中型冷杉', 'Nature/Tree', ['树', '针叶树', '冷杉', '森林', '圣诞树']),
 'Tree_Fir_low_less_foliage': ('tree_fir_low_less_foliage', '矮冷杉 稀疏', 'Nature/Tree', ['树', '针叶树', '冷杉', '森林', '圣诞树']),
 'Tree_Fir_small': ('tree_fir_small', '小冷杉', 'Nature/Tree', ['树', '针叶树', '冷杉', '森林', '圣诞树']),
 'Tree_Oak_bare': ('tree_oak_bare', '橡树 光秃', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '橡树', '光秃', '枯树', '冬天']),
 'Tree_Oak_regular': ('tree_oak_regular', '橡树', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '橡树']),
 'Tree_Pine_average': ('tree_pine_average', '中型松树', 'Nature/Tree', ['树', '针叶树', '松树', '森林', '松林']),
 'Tree_Pine_small': ('tree_pine_small', '小松树', 'Nature/Tree', ['树', '针叶树', '松树', '森林', '松林']),
 'Tree_Spruce_average_01': ('tree_spruce_average_01', '中型云杉 01', 'Nature/Tree', ['树', '针叶树', '云杉', '森林', '圣诞树']),
 'Tree_Spruce_average_02': ('tree_spruce_average_02', '中型云杉 02', 'Nature/Tree', ['树', '针叶树', '云杉', '森林', '圣诞树']),
 'Tree_Spruce_small_01': ('tree_spruce_small_01', '小云杉 01', 'Nature/Tree', ['树', '针叶树', '云杉', '森林', '圣诞树']),
 'Tree_Spruce_small_02': ('tree_spruce_small_02', '小云杉 02', 'Nature/Tree', ['树', '针叶树', '云杉', '森林', '圣诞树']),
 'Tree_Spruce_tiny_01': ('tree_spruce_tiny_01', '极小云杉 01', 'Nature/Tree', ['树', '针叶树', '云杉', '森林', '圣诞树']),
 'Tree_Spruce_tiny_02': ('tree_spruce_tiny_02', '极小云杉 02', 'Nature/Tree', ['树', '针叶树', '云杉', '森林', '圣诞树']),
 'Tree_average_bare': ('tree_average_bare', '中等阔叶树 光秃', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '光秃', '枯树', '冬天']),
 'Tree_average_lush': ('tree_average_lush', '中等阔叶树 茂密', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '茂密']),
 'Tree_average_regular': ('tree_average_regular', '中等阔叶树', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'Tree_double_bare': ('tree_double_bare', '双干阔叶树 光秃', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '光秃', '枯树', '冬天']),
 'Tree_double_lush': ('tree_double_lush', '双干阔叶树 茂密', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '茂密']),
 'Tree_double_regular': ('tree_double_regular', '双干阔叶树', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'Tree_giant_bare': ('tree_giant_bare', '巨型阔叶树 光秃', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '光秃', '枯树', '冬天']),
 'Tree_giant_lush': ('tree_giant_lush', '巨型阔叶树 茂密', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '茂密']),
 'Tree_giant_regular': ('tree_giant_regular', '巨型阔叶树', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'Tree_high_bare': ('tree_high_bare', '高阔叶树 光秃', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '光秃', '枯树', '冬天']),
 'Tree_high_lush': ('tree_high_lush', '高阔叶树 茂密', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '茂密']),
 'Tree_high_regular': ('tree_high_regular', '高阔叶树', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'Tree_low_bare': ('tree_low_bare', '矮阔叶树 光秃', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '光秃', '枯树', '冬天']),
 'Tree_low_lush': ('tree_low_lush', '矮阔叶树 茂密', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '茂密']),
 'Tree_low_regular': ('tree_low_regular', '矮阔叶树', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'Tree_small_bare': ('tree_small_bare', '小阔叶树 光秃', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '光秃', '枯树', '冬天']),
 'Tree_small_regular': ('tree_small_regular', '小阔叶树', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
 'Tree_tiny_bare': ('tree_tiny_bare', '极小阔叶树 光秃', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '光秃', '枯树', '冬天']),
 'Tree_tiny_regular': ('tree_tiny_regular', '极小阔叶树', 'Nature/Tree', ['树', '阔叶树', '树木', '森林']),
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

# Import the pack; every top-level mesh is one asset.
with bpy.data.libraries.load(str(BLEND), link=False) as (lib_src, lib_dst):
    lib_dst.objects = list(lib_src.objects)
meshes = {}
for o in lib_dst.objects:
    if o is not None and o.type == 'MESH':
        bpy.context.scene.collection.objects.link(o)
        meshes[o.name] = o
bpy.data.objects.remove(meshes.pop(GROUND), do_unlink=True)
bpy.context.view_layer.update()  # library-loaded objects get their world matrix (here a 0.001 scale) only on update
for img in bpy.data.images:  # the blend links its palette relative to itself
    if Path(img.filepath.replace('\\', '/')).name == TEXTURE.name:
        img.filepath = str(TEXTURE); img.reload()
        assert img.has_data or img.size[0], 'palette texture not readable'
        img.pack()
assert set(meshes) == set(names), ('Source entries changed; review the mapping first', sorted(set(meshes) ^ set(names)))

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
for source_name in sorted(meshes):
    o = meshes[source_name]
    world = conversion @ o.matrix_world
    o.parent = None
    o.matrix_world = world
    select([o])
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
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
    name, chinese, category, keywords = names[source_name]
    o.name = name; mesh.name = name + '_mesh'
    for c in list(o.users_collection): c.objects.unlink(o)
    cats[category].objects.link(o)
    mesh.calc_loop_triangles()
    lo, hi = bounds(o)
    asset_id = f'{PACK}/{name}'
    o['asset_id'] = asset_id
    o['display_name_zh'] = chinese
    o['source_path'] = f'{rel(BLEND)}#{source_name}'
    o.asset_mark()
    o.asset_data.description = chinese + ' | ' + category
    for tag in [category.split('/')[-1], chinese] + keywords: o.asset_data.tags.new(tag)
    assert len(mesh.vertices) and len(mesh.polygons)
    data = {'asset_id': asset_id, 'name': name, 'display_name': chinese, 'keywords': keywords, 'category': category,
            'source': f'{rel(BLEND)}#{source_name}', 'dimensions': [round(v, 3) for v in hi - lo],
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

catalog = {'pack': PACK, 'kind': 'model', 'title': TITLE, 'source': rel(SOURCE), 'tool': rel(Path(__file__)),
           'usage': f'FBX 按 roblox/model/{PACK}/readme.html 的设置导入 Studio（Scale Unit = Stud）；'
                    f'或在 Blender 中打开 resource/model/{PACK}/library.blend，从资产浏览器拖用。',
           'blender': bpy.app.version_string, 'reference': rel(REFERENCE), 'master': rel(MODEL / 'library.blend'),
           'processing': {'scale': SCALE, 'units': 'whole pack x1: already at stud scale, trees 4-46 studs', 'axis': 'Blender source, Z-up, no rotation',
                          'pivot': 'bottom 1% support-band center', 'material': 'source palette tex/texture_gradient.png, embedded and beside the FBX'},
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
page = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>森林自然素材库</title>'
        '<style>body{font:16px system-ui;background:#eef2ee;color:#233b32;margin:28px}header{max-width:1000px;margin:0 auto 30px}input{padding:12px;width:90%;max-width:600px}'
        '.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:20px}article{background:white;padding:15px;border-radius:12px}img{width:100%;border-radius:8px}'
        'h2{font-size:20px}p,small{overflow-wrap:anywhere}small{display:block;font-size:11px;color:#65766c;margin-top:12px}a{color:#14684c}</style>'
        f'<header><h1>森林自然素材库</h1><p>{len(assets)} 件 · 来源 Low-Poly Forest Nature Set（J280） · 每个 FBX 在自身落脚原点 · 模型库包含人物与单位方块</p>'
        '<p>尺寸顺序：Blender X / Y / Z，按项目 stud 比例（整包 1 倍，源文件已是 stud 比例：树 4–46 stud，灌木 1–7 stud，蘑菇约 0.3 stud）。预览按单件自动取景，不代表相同缩放。导入时 Scale Unit 选择 Stud。</p>'
        f'<p><a href="library.blend">打开模型库 blend</a> · <a href="{readme}">Roblox 导入说明</a></p>'
        '<input id="search" placeholder="搜索中文名、关键词、英文名或类别"></header><div class="grid">' + ''.join(cards) +
        '</div><script>document.getElementById("search").addEventListener("input",e=>{let q=e.target.value.toLowerCase();'
        'document.querySelectorAll("article").forEach(a=>a.hidden=!a.dataset.search.toLowerCase().includes(q))})</script></html>')
(S_MODEL / 'index.html').write_text(page, encoding='utf-8')

tex_items = ''.join(f'<li><code>{t}</code></li>' for t in textures.values())
readme_page = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
               '<title>森林自然 · Roblox 导入说明</title><style>body{margin:0;background:#f4f6f2;color:#18312e;font:16px/1.8 system-ui,"Microsoft YaHei",sans-serif}'
               'main{max-width:900px;margin:auto;padding:40px 30px}code{background:#edf2ed;padding:2px 5px;border-radius:4px}</style></head><body><main>'
               f'<h1>森林自然 · Roblox 导入说明</h1><p>本目录含 {len(assets)} 个 FBX（每件一个，位于自身落脚原点）和调色板贴图。资产清单见 <code>catalog/{PACK}.json</code>，预览见 <code>resource/model/{PACK}/index.html</code>。</p>'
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
