"""Blender background entry point for the Marketplace Cute Series pack. See cute_marketplace.html.

blender --background --factory-startup --python-exit-code 1 --python tools/model/parsers/cute_marketplace.py [-- --stage-only]
Reads source/model/Marketplace_Cute_Series/Marketplace Cute Series [1.0].unitypackage: its 174 "CT" arrangements
(dressed stalls and tables, filled crates and baskets..., nested prefabs resolved) and the 5 tents each become one merged
model, 179 in all; the 65 single models the arrangements are built from are not exported. Writes resource/model/cute_marketplace/, roblox/model/cute_marketplace/ and
catalog/cute_marketplace.json, built in tools/work/cute_marketplace/stage/ and published at once (tools/publish.py).
--stage-only builds the stage and stops before publishing, for review.
"""
import html, json, math, os, re, shutil, sys, tarfile
from pathlib import Path
import bpy, bmesh
from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parents[3]
REFERENCE = ROOT / 'tools/model/reference.blend'
SOURCE = ROOT / 'source/model/Marketplace_Cute_Series'
PACKAGE = SOURCE / 'Marketplace Cute Series [1.0].unitypackage'
PREFIX = 'Assets/Marketplace Cute Series/'
PREFABS = PREFIX + 'Prefabs/'  # the demo ground prefabs live elsewhere and are left out
FBX_DIR = PREFIX + 'FBX/'
PALETTE = PREFIX + 'Textures/Marketplace Color.psd'  # the only texture; every model uses it through Marketplace Color.mat
PACK = 'cute_marketplace'
TITLE = 'Marketplace Cute Series'
MODEL = ROOT / 'resource/model' / PACK
# --reuse-previews: take the published previews instead of rendering them again (the models must be unchanged)
REUSE_PREVIEWS = '--reuse-previews' in sys.argv
EXPORT = ROOT / 'roblox/model' / PACK
CATALOG = ROOT / 'catalog' / f'{PACK}.json'
SCALE = 3.2  # one scale for the whole pack: Unity metres at 1.8 m = the 5.719-stud player (3.2 studs/m); stalls come
             # out ~10 studs and the biggest tent ~15 studs tall, tables ~2.5 studs
STAGE_ONLY = '--stage-only' in sys.argv
WORK = ROOT / 'tools/work' / PACK
STAGE = WORK / 'stage'
S_MODEL, S_EXPORT, S_CATALOG = STAGE / 'resource', STAGE / 'roblox', STAGE / 'catalog.json'
shutil.rmtree(STAGE, ignore_errors=True)
for p in [S_EXPORT, S_MODEL / 'previews']:
    p.mkdir(parents=True)

# Prefab (under Prefabs/) -> (name, Chinese name, category, keywords). Names never change once published.
# Only arrangements and the tents; the single models they are built from are not exported.
# Arrangement keywords list what is on them.
names = {
 'Baskets and Pails/Basket CT 01.prefab': ('basket_set_01', '装货篮子 面包 01', 'Prop/Container', ['篮子', '筐', '装货', '集市', '面包', '组合']),
 'Baskets and Pails/Basket CT 02.prefab': ('basket_set_02', '装货篮子 凿子、锤子 02', 'Prop/Container', ['篮子', '筐', '装货', '集市', '凿子', '锤子', '组合']),
 'Baskets and Pails/Basket CT 03.prefab': ('basket_set_03', '装货篮子 面包 03', 'Prop/Container', ['篮子', '筐', '装货', '集市', '面包', '组合']),
 'Baskets and Pails/Basket CT 04.prefab': ('basket_set_04', '装货篮子 甜瓜 04', 'Prop/Container', ['篮子', '筐', '装货', '集市', '甜瓜', '组合']),
 'Baskets and Pails/Basket CT 05.prefab': ('basket_set_05', '装货篮子 苹果 05', 'Prop/Container', ['篮子', '筐', '装货', '集市', '苹果', '组合']),
 'Baskets and Pails/Basket CT 06.prefab': ('basket_set_06', '装货篮子 鱼 06', 'Prop/Container', ['篮子', '筐', '装货', '集市', '鱼', '组合']),
 'Baskets and Pails/Basket CT 07.prefab': ('basket_set_07', '装货篮子 鱼 07', 'Prop/Container', ['篮子', '筐', '装货', '集市', '鱼', '组合']),
 'Baskets and Pails/Basket CT 08.prefab': ('basket_set_08', '装货篮子 鱼 08', 'Prop/Container', ['篮子', '筐', '装货', '集市', '鱼', '组合']),
 'Baskets and Pails/Basket CT 09.prefab': ('basket_set_09', '装货篮子 胡萝卜 09', 'Prop/Container', ['篮子', '筐', '装货', '集市', '胡萝卜', '组合']),
 'Baskets and Pails/Basket CT 10.prefab': ('basket_set_10', '装货篮子 绿瓜 10', 'Prop/Container', ['篮子', '筐', '装货', '集市', '绿瓜', '组合']),
 'Baskets and Pails/Basket CT 11.prefab': ('basket_set_11', '装货篮子 绿瓜 11', 'Prop/Container', ['篮子', '筐', '装货', '集市', '绿瓜', '组合']),
 'Baskets and Pails/Basket CT 12.prefab': ('basket_set_12', '装货篮子 南瓜 12', 'Prop/Container', ['篮子', '筐', '装货', '集市', '南瓜', '组合']),
 'Baskets and Pails/Basket CT 13.prefab': ('basket_set_13', '装货篮子 苹果 13', 'Prop/Container', ['篮子', '筐', '装货', '集市', '苹果', '组合']),
 'Baskets and Pails/Basket CT 14.prefab': ('basket_set_14', '装货篮子 面包 14', 'Prop/Container', ['篮子', '筐', '装货', '集市', '面包', '组合']),
 'Baskets and Pails/Basket CT 15.prefab': ('basket_set_15', '装货篮子 剑 15', 'Prop/Container', ['篮子', '筐', '装货', '集市', '剑', '组合']),
 'Baskets and Pails/Basket CT 16.prefab': ('basket_set_16', '装货篮子 剪刀 16', 'Prop/Container', ['篮子', '筐', '装货', '集市', '剪刀', '组合']),
 'Baskets and Pails/Basket CT 17.prefab': ('basket_set_17', '装货篮子 凿子、剪刀 17', 'Prop/Container', ['篮子', '筐', '装货', '集市', '凿子', '剪刀', '锤子', '组合']),
 'Baskets and Pails/Basket CT 18.prefab': ('basket_set_18', '装货篮子 鱼 18', 'Prop/Container', ['篮子', '筐', '装货', '集市', '鱼', '组合']),
 'Baskets and Pails/Basket CT 19.prefab': ('basket_set_19', '装货篮子 鱼 19', 'Prop/Container', ['篮子', '筐', '装货', '集市', '鱼', '组合']),
 'Baskets and Pails/Basket CT 20.prefab': ('basket_set_20', '装货篮子 鱼 20', 'Prop/Container', ['篮子', '筐', '装货', '集市', '鱼', '组合']),
 'Crates/Crate CT 01.prefab': ('crate_set_01', '装货木箱 剑、盾牌 01', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '剑', '盾牌', '锤子', '组合']),
 'Crates/Crate CT 02.prefab': ('crate_set_02', '装货木箱 胡萝卜 02', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '胡萝卜', '组合']),
 'Crates/Crate CT 03.prefab': ('crate_set_03', '装货木箱 苹果 03', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '苹果', '组合']),
 'Crates/Crate CT 04.prefab': ('crate_set_04', '装货木箱 苹果 04', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '苹果', '组合']),
 'Crates/Crate CT 05.prefab': ('crate_set_05', '装货木箱 甜瓜 05', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '甜瓜', '组合']),
 'Crates/Crate CT 06.prefab': ('crate_set_06', '装货木箱 土豆 06', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '土豆', '组合']),
 'Crates/Crate CT 07.prefab': ('crate_set_07', '装货木箱 绿瓜 07', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '绿瓜', '组合']),
 'Crates/Crate CT 08.prefab': ('crate_set_08', '装货木箱 南瓜 08', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '南瓜', '组合']),
 'Crates/Crate CT 09.prefab': ('crate_set_09', '装货木箱 苹果、梨 09', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '苹果', '梨', '组合']),
 'Crates/Crate CT 10.prefab': ('crate_set_10', '装货木箱 番茄 10', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '番茄', '组合']),
 'Crates/Crate CT 11.prefab': ('crate_set_11', '装货木箱 鱼 11', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '鱼', '组合']),
 'Crates/Crate CT 12.prefab': ('crate_set_12', '装货木箱 鱼 12', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '鱼', '组合']),
 'Crates/Crate CT 13.prefab': ('crate_set_13', '装货木箱 鱼 13', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '鱼', '组合']),
 'Crates/Crate CT 14.prefab': ('crate_set_14', '装货木箱 胡萝卜、甜瓜 14', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '胡萝卜', '甜瓜', '组合']),
 'Crates/Crate CT 15.prefab': ('crate_set_15', '装货木箱 肉、鱼 15', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '肉', '鱼', '组合']),
 'Crates/Crate CT 16.prefab': ('crate_set_16', '装货木箱 甜瓜 16', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '甜瓜', '组合']),
 'Crates/Crate CT 17.prefab': ('crate_set_17', '装货木箱 肉 17', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '肉', '组合']),
 'Crates/Crate CT 18.prefab': ('crate_set_18', '装货木箱 面包 18', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '面包', '组合']),
 'Crates/Crate CT 19.prefab': ('crate_set_19', '装货木箱 面包 19', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '面包', '组合']),
 'Crates/Crate CT 20.prefab': ('crate_set_20', '装货木箱 面包 20', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '面包', '组合']),
 'Crates/Crate CT 21.prefab': ('crate_set_21', '装货木箱 剑 21', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '剑', '组合']),
 'Crates/Crate CT 22.prefab': ('crate_set_22', '装货木箱 剑 22', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '剑', '组合']),
 'Crates/Crate CT 23.prefab': ('crate_set_23', '装货木箱 绿瓜 23', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '绿瓜', '组合']),
 'Crates/Crate CT 24.prefab': ('crate_set_24', '装货木箱 肉 24', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '肉', '组合']),
 'Crates/Crate CT 25.prefab': ('crate_set_25', '装货木箱 盾牌、火钳 25', 'Prop/Container', ['木箱', '货箱', '装货', '集市', '盾牌', '火钳', '组合']),
 'Food/Food CT 01.prefab': ('food_set_01', '食物堆 肉 01', 'Prop/Food', ['食物', '食材', '一堆', '集市', '肉', '组合']),
 'Food/Food CT 02.prefab': ('food_set_02', '食物堆 肉 02', 'Prop/Food', ['食物', '食材', '一堆', '集市', '肉', '组合']),
 'Food/Food CT 03.prefab': ('food_set_03', '食物堆 肉 03', 'Prop/Food', ['食物', '食材', '一堆', '集市', '肉', '组合']),
 'Food/Food CT 04.prefab': ('food_set_04', '食物堆 鱼 04', 'Prop/Food', ['食物', '食材', '一堆', '集市', '鱼', '组合']),
 'Food/Food CT 05.prefab': ('food_set_05', '食物堆 鱼 05', 'Prop/Food', ['食物', '食材', '一堆', '集市', '鱼', '组合']),
 'Food/Food CT 06.prefab': ('food_set_06', '食物堆 鱼 06', 'Prop/Food', ['食物', '食材', '一堆', '集市', '鱼', '组合']),
 'Food/Food CT 07.prefab': ('food_set_07', '食物堆 鱼 07', 'Prop/Food', ['食物', '食材', '一堆', '集市', '鱼', '组合']),
 'Food/Food CT 08.prefab': ('food_set_08', '食物堆 苹果 08', 'Prop/Food', ['食物', '食材', '一堆', '集市', '苹果', '组合']),
 'Food/Food CT 09.prefab': ('food_set_09', '食物堆 苹果 09', 'Prop/Food', ['食物', '食材', '一堆', '集市', '苹果', '组合']),
 'Food/Food CT 10.prefab': ('food_set_10', '食物堆 苹果 10', 'Prop/Food', ['食物', '食材', '一堆', '集市', '苹果', '组合']),
 'Food/Food CT 11.prefab': ('food_set_11', '食物堆 面包 11', 'Prop/Food', ['食物', '食材', '一堆', '集市', '面包', '组合']),
 'Food/Food CT 12.prefab': ('food_set_12', '食物堆 面包 12', 'Prop/Food', ['食物', '食材', '一堆', '集市', '面包', '组合']),
 'Food/Food CT 13.prefab': ('food_set_13', '食物堆 面包 13', 'Prop/Food', ['食物', '食材', '一堆', '集市', '面包', '组合']),
 'Food/Food CT 14.prefab': ('food_set_14', '食物堆 面包 14', 'Prop/Food', ['食物', '食材', '一堆', '集市', '面包', '组合']),
 'Food/Food CT 15.prefab': ('food_set_15', '食物堆 面包 15', 'Prop/Food', ['食物', '食材', '一堆', '集市', '面包', '组合']),
 'Food/Food CT 16.prefab': ('food_set_16', '食物堆 胡萝卜 16', 'Prop/Food', ['食物', '食材', '一堆', '集市', '胡萝卜', '组合']),
 'Food/Food CT 17.prefab': ('food_set_17', '食物堆 胡萝卜 17', 'Prop/Food', ['食物', '食材', '一堆', '集市', '胡萝卜', '组合']),
 'Food/Food CT 18.prefab': ('food_set_18', '食物堆 甜瓜 18', 'Prop/Food', ['食物', '食材', '一堆', '集市', '甜瓜', '组合']),
 'Food/Food CT 19.prefab': ('food_set_19', '食物堆 甜瓜 19', 'Prop/Food', ['食物', '食材', '一堆', '集市', '甜瓜', '组合']),
 'Food/Food CT 20.prefab': ('food_set_20', '食物堆 南瓜、甜瓜 20', 'Prop/Food', ['食物', '食材', '一堆', '集市', '南瓜', '甜瓜', '组合']),
 'Food/Food CT 21.prefab': ('food_set_21', '食物堆 绿瓜 21', 'Prop/Food', ['食物', '食材', '一堆', '集市', '绿瓜', '组合']),
 'Food/Food CT 22.prefab': ('food_set_22', '食物堆 绿瓜 22', 'Prop/Food', ['食物', '食材', '一堆', '集市', '绿瓜', '组合']),
 'Food/Food CT 23.prefab': ('food_set_23', '食物堆 梨 23', 'Prop/Food', ['食物', '食材', '一堆', '集市', '梨', '组合']),
 'Food/Food CT 24.prefab': ('food_set_24', '食物堆 土豆 24', 'Prop/Food', ['食物', '食材', '一堆', '集市', '土豆', '组合']),
 'Food/Food CT 25.prefab': ('food_set_25', '食物堆 南瓜 25', 'Prop/Food', ['食物', '食材', '一堆', '集市', '南瓜', '组合']),
 'Food/Food CT 26.prefab': ('food_set_26', '食物堆 番茄 26', 'Prop/Food', ['食物', '食材', '一堆', '集市', '番茄', '组合']),
 'Food/Food CT 27.prefab': ('food_set_27', '食物堆 胡萝卜、土豆 27', 'Prop/Food', ['食物', '食材', '一堆', '集市', '胡萝卜', '土豆', '甜瓜', '番茄', '组合']),
 'Food/Food CT 28.prefab': ('food_set_28', '食物堆 番茄、南瓜 28', 'Prop/Food', ['食物', '食材', '一堆', '集市', '番茄', '南瓜', '组合']),
 'Food/Food CT 29.prefab': ('food_set_29', '食物堆 苹果 29', 'Prop/Food', ['食物', '食材', '一堆', '集市', '苹果', '组合']),
 'Food/Food CT 30.prefab': ('food_set_30', '食物堆 面包 30', 'Prop/Food', ['食物', '食材', '一堆', '集市', '面包', '组合']),
 'Food/Food CT 31.prefab': ('food_set_31', '食物堆 番茄 31', 'Prop/Food', ['食物', '食材', '一堆', '集市', '番茄', '组合']),
 'Food/Food CT 32.prefab': ('food_set_32', '食物堆 土豆、番茄 32', 'Prop/Food', ['食物', '食材', '一堆', '集市', '土豆', '番茄', '绿瓜', '组合']),
 'Hay/Hay CT 01.prefab': ('hay_set_01', '干草堆 干草捆 01', 'Prop/Decor', ['干草', '草垛', '农场', '稻草', '干草捆', '组合']),
 'Hay/Hay CT 02.prefab': ('hay_set_02', '干草堆 干草捆 02', 'Prop/Decor', ['干草', '草垛', '农场', '稻草', '干草捆', '组合']),
 'Hay/Hay CT 03.prefab': ('hay_set_03', '干草堆 干草捆 03', 'Prop/Decor', ['干草', '草垛', '农场', '稻草', '干草捆', '组合']),
 'Hay/Hay CT 04.prefab': ('hay_set_04', '干草堆 干草捆 04', 'Prop/Decor', ['干草', '草垛', '农场', '稻草', '干草捆', '组合']),
 'Stalls/Stall 01 CT 01.prefab': ('market_stall_001_set_01', '集市摊位 米红条纹 陈列 01', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '剑', '水桶', '盾牌', '铁砧', '组合']),
 'Stalls/Stall 01 CT 02.prefab': ('market_stall_001_set_02', '集市摊位 米红条纹 陈列 02', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '面包', '干草捆', '组合']),
 'Stalls/Stall 01 CT 03.prefab': ('market_stall_001_set_03', '集市摊位 米红条纹 陈列 03', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '绿瓜', '干草捆', '甜瓜', '番茄', '苹果', '南瓜', '组合']),
 'Stalls/Stall 01 CT 04.prefab': ('market_stall_001_set_04', '集市摊位 米红条纹 陈列 04', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '肉', '货车', '鱼', '组合']),
 'Stalls/Stall 01 CT 05.prefab': ('market_stall_001_set_05', '集市摊位 米红条纹 陈列 05', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '胡萝卜', '苹果', '南瓜', '绿瓜', '水桶', '货车', '组合']),
 'Stalls/Stall 02 CT 01.prefab': ('market_stall_002_set_01', '集市摊位 红白条纹 陈列 01', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '剑', '盾牌', '水桶', '树桩', '火钳', '货车', '铁砧', '锤子', '组合']),
 'Stalls/Stall 02 CT 02.prefab': ('market_stall_002_set_02', '集市摊位 红白条纹 陈列 02', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '剑', '盾牌', '货车', '锤子', '组合']),
 'Stalls/Stall 02 CT 03.prefab': ('market_stall_002_set_03', '集市摊位 红白条纹 陈列 03', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '鱼', '水桶', '组合']),
 'Stalls/Stall 02 CT 04.prefab': ('market_stall_002_set_04', '集市摊位 红白条纹 陈列 04', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '肉', '干草捆', '组合']),
 'Stalls/Stall 02 CT 05.prefab': ('market_stall_002_set_05', '集市摊位 红白条纹 陈列 05', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '面包', '干草捆', '组合']),
 'Stalls/Stall 03 CT 01.prefab': ('market_stall_003_set_01', '集市摊位 蓝紫条纹 陈列 01', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '土豆', '苹果', '番茄', '梨', '甜瓜', '组合']),
 'Stalls/Stall 03 CT 02.prefab': ('market_stall_003_set_02', '集市摊位 蓝紫条纹 陈列 02', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '鱼', '水桶', '组合']),
 'Stalls/Stall 03 CT 03.prefab': ('market_stall_003_set_03', '集市摊位 蓝紫条纹 陈列 03', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '剑', '火钳', '盾牌', '锤子', '凿子', '剪刀', '树桩', '货车', '组合']),
 'Stalls/Stall 03 CT 04.prefab': ('market_stall_003_set_04', '集市摊位 蓝紫条纹 陈列 04', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '土豆', '甜瓜', '胡萝卜', '组合']),
 'Stalls/Stall 03 CT 05.prefab': ('market_stall_003_set_05', '集市摊位 蓝紫条纹 陈列 05', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '干草捆', '组合']),
 'Stalls/Stall 04 CT 01.prefab': ('market_stall_004_set_01', '集市摊位 黄绿条纹 陈列 01', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '干草捆', '组合']),
 'Stalls/Stall 04 CT 02.prefab': ('market_stall_004_set_02', '集市摊位 黄绿条纹 陈列 02', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '绿瓜', '南瓜', '水桶', '货车', '组合']),
 'Stalls/Stall 04 CT 03.prefab': ('market_stall_004_set_03', '集市摊位 黄绿条纹 陈列 03', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '剪刀', '盾牌', '剑', '锤子', '凿子', '火钳', '组合']),
 'Stalls/Stall 04 CT 04.prefab': ('market_stall_004_set_04', '集市摊位 黄绿条纹 陈列 04', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '面包', '组合']),
 'Stalls/Stall 04 CT 05.prefab': ('market_stall_004_set_05', '集市摊位 黄绿条纹 陈列 05', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '剑', '水桶', '铁砧', '组合']),
 'Stalls/Stall 05 CT 01.prefab': ('market_stall_005_set_01', '集市摊位 橙粉条纹 陈列 01', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '鱼', '水桶', '组合']),
 'Stalls/Stall 05 CT 02.prefab': ('market_stall_005_set_02', '集市摊位 橙粉条纹 陈列 02', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '鱼', '肉', '组合']),
 'Stalls/Stall 05 CT 03.prefab': ('market_stall_005_set_03', '集市摊位 橙粉条纹 陈列 03', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '苹果', '番茄', '土豆', '绿瓜', '组合']),
 'Stalls/Stall 05 CT 04.prefab': ('market_stall_005_set_04', '集市摊位 橙粉条纹 陈列 04', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '鱼', '组合']),
 'Stalls/Stall 05 CT 05.prefab': ('market_stall_005_set_05', '集市摊位 橙粉条纹 陈列 05', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '水桶', '组合']),
 'Stalls/Stall 06 CT 01.prefab': ('market_stall_006_set_01', '集市摊位 米色 陈列 01', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '干草捆', '组合']),
 'Stalls/Stall 06 CT 02.prefab': ('market_stall_006_set_02', '集市摊位 米色 陈列 02', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '剑', '凿子', '剪刀', '锤子', '组合']),
 'Stalls/Stall 06 CT 03.prefab': ('market_stall_006_set_03', '集市摊位 米色 陈列 03', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '鱼', '货车', '组合']),
 'Stalls/Stall 06 CT 04.prefab': ('market_stall_006_set_04', '集市摊位 米色 陈列 04', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '绿瓜', '胡萝卜', '南瓜', '组合']),
 'Stalls/Stall 06 CT 05.prefab': ('market_stall_006_set_05', '集市摊位 米色 陈列 05', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '肉', '组合']),
 'Stalls/Stall 07 CT 01.prefab': ('market_stall_007_set_01', '集市摊位 白色 陈列 01', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '干草捆', '组合']),
 'Stalls/Stall 07 CT 02.prefab': ('market_stall_007_set_02', '集市摊位 白色 陈列 02', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '面包', '组合']),
 'Stalls/Stall 07 CT 03.prefab': ('market_stall_007_set_03', '集市摊位 白色 陈列 03', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '南瓜', '绿瓜', '水桶', '货车', '组合']),
 'Stalls/Stall 07 CT 04.prefab': ('market_stall_007_set_04', '集市摊位 白色 陈列 04', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '货车', '肉', '鱼', '组合']),
 'Stalls/Stall 07 CT 05.prefab': ('market_stall_007_set_05', '集市摊位 白色 陈列 05', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '苹果', '胡萝卜', '梨', '甜瓜', '组合']),
 'Stalls/Stall 08 CT 01.prefab': ('market_stall_008_set_01', '集市摊位 粉色拱顶 陈列 01', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '鱼', '剪刀', '组合']),
 'Stalls/Stall 08 CT 02.prefab': ('market_stall_008_set_02', '集市摊位 粉色拱顶 陈列 02', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '盾牌', '火钳', '剑', '剪刀', '组合']),
 'Stalls/Stall 08 CT 03.prefab': ('market_stall_008_set_03', '集市摊位 粉色拱顶 陈列 03', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '面包', '组合']),
 'Stalls/Stall 08 CT 04.prefab': ('market_stall_008_set_04', '集市摊位 粉色拱顶 陈列 04', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '土豆', '苹果', '番茄', '南瓜', '梨', '甜瓜', '组合']),
 'Stalls/Stall 08 CT 05.prefab': ('market_stall_008_set_05', '集市摊位 粉色拱顶 陈列 05', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '剑', '盾牌', '火钳', '组合']),
 'Stalls/Stall 09 CT 01.prefab': ('market_stall_009_set_01', '集市摊位 灰色 陈列 01', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '组合']),
 'Stalls/Stall 09 CT 02.prefab': ('market_stall_009_set_02', '集市摊位 灰色 陈列 02', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '干草捆', '货车', '组合']),
 'Stalls/Stall 09 CT 03.prefab': ('market_stall_009_set_03', '集市摊位 灰色 陈列 03', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '鱼', '肉', '组合']),
 'Stalls/Stall 09 CT 04.prefab': ('market_stall_009_set_04', '集市摊位 灰色 陈列 04', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '干草捆', '组合']),
 'Stalls/Stall 09 CT 05.prefab': ('market_stall_009_set_05', '集市摊位 灰色 陈列 05', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '苹果', '南瓜', '梨', '甜瓜', '组合']),
 'Stalls/Stall 10 CT 01.prefab': ('market_stall_010_set_01', '集市摊位 蓝色 陈列 01', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '水桶', '凿子', '剑', '剪刀', '盾牌', '锤子', '组合']),
 'Stalls/Stall 10 CT 02.prefab': ('market_stall_010_set_02', '集市摊位 蓝色 陈列 02', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '鱼', '水桶', '肉', '货车', '组合']),
 'Stalls/Stall 10 CT 03.prefab': ('market_stall_010_set_03', '集市摊位 蓝色 陈列 03', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '树桩', '盾牌', '火钳', '铁砧', '组合']),
 'Stalls/Stall 10 CT 04.prefab': ('market_stall_010_set_04', '集市摊位 蓝色 陈列 04', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '番茄', '绿瓜', '南瓜', '凿子', '剪刀', '甜瓜', '锤子', '组合']),
 'Stalls/Stall 10 CT 05.prefab': ('market_stall_010_set_05', '集市摊位 蓝色 陈列 05', 'Prop/Market', ['摊位', '集市', '市场', '商店', '小摊', '陈列', '摆货', '干草捆', '面包', '组合']),
 'Tables/Table 01 CT 01.prefab': ('table_001_set_01', '深色长桌 陈列 01', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '剑', '盾牌', '组合']),
 'Tables/Table 01 CT 02.prefab': ('table_001_set_02', '深色长桌 陈列 02', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '凿子', '剑', '火钳', '锤子', '组合']),
 'Tables/Table 01 CT 03.prefab': ('table_001_set_03', '深色长桌 陈列 03', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '剑', '剪刀', '火钳', '盾牌', '组合']),
 'Tables/Table 01 CT 04.prefab': ('table_001_set_04', '深色长桌 陈列 04', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '苹果', '番茄', '土豆', '绿瓜', '组合']),
 'Tables/Table 01 CT 05.prefab': ('table_001_set_05', '深色长桌 陈列 05', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '鱼', '组合']),
 'Tables/Table 02 CT 01.prefab': ('table_002_set_01', '木板桌 陈列 01', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '绿瓜', '组合']),
 'Tables/Table 02 CT 02.prefab': ('table_002_set_02', '木板桌 陈列 02', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '盾牌', '剑', '组合']),
 'Tables/Table 02 CT 03.prefab': ('table_002_set_03', '木板桌 陈列 03', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '番茄', '南瓜', '甜瓜', '组合']),
 'Tables/Table 02 CT 04.prefab': ('table_002_set_04', '木板桌 陈列 04', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '干草捆', '组合']),
 'Tables/Table 02 CT 05.prefab': ('table_002_set_05', '木板桌 陈列 05', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '鱼', '水桶', '组合']),
 'Tables/Table 03 CT 01.prefab': ('table_003_set_01', '窄木桌 陈列 01', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '水桶', '凿子', '剪刀', '锤子', '组合']),
 'Tables/Table 03 CT 02.prefab': ('table_003_set_02', '窄木桌 陈列 02', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '胡萝卜', '剪刀', '土豆', '甜瓜', '番茄', '组合']),
 'Tables/Table 03 CT 03.prefab': ('table_003_set_03', '窄木桌 陈列 03', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '鱼', '水桶', '组合']),
 'Tables/Table 03 CT 04.prefab': ('table_003_set_04', '窄木桌 陈列 04', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '面包', '组合']),
 'Tables/Table 03 CT 05.prefab': ('table_003_set_05', '窄木桌 陈列 05', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '绿瓜', '组合']),
 'Tables/Table 04 CT 01.prefab': ('table_004_set_01', '木板长桌 陈列 01', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '苹果', '甜瓜', '组合']),
 'Tables/Table 04 CT 02.prefab': ('table_004_set_02', '木板长桌 陈列 02', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '锤子', '番茄', '组合']),
 'Tables/Table 04 CT 03.prefab': ('table_004_set_03', '木板长桌 陈列 03', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '鱼', '组合']),
 'Tables/Table 04 CT 04.prefab': ('table_004_set_04', '木板长桌 陈列 04', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '胡萝卜', '南瓜', '组合']),
 'Tables/Table 04 CT 05.prefab': ('table_004_set_05', '木板长桌 陈列 05', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '凿子', '剪刀', '锤子', '组合']),
 'Tables/Table 05 CT 01.prefab': ('table_005_set_01', '带隔层木桌 陈列 01', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '面包', '组合']),
 'Tables/Table 05 CT 02.prefab': ('table_005_set_02', '带隔层木桌 陈列 02', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '鱼', '组合']),
 'Tables/Table 05 CT 03.prefab': ('table_005_set_03', '带隔层木桌 陈列 03', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '剑', '组合']),
 'Tables/Table 05 CT 04.prefab': ('table_005_set_04', '带隔层木桌 陈列 04', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '肉', '组合']),
 'Tables/Table 05 CT 05.prefab': ('table_005_set_05', '带隔层木桌 陈列 05', 'Prop/Furniture', ['桌子', '木桌', '家具', '集市', '陈列', '摆货', '肉', '组合']),
 'Tents/Tent 01.prefab': ('tent_001', '圆帐篷 蓝紫', 'Prop/Market', ['帐篷', '集市', '营地', '大帐']),
 'Tents/Tent 02.prefab': ('tent_002', '尖顶帐篷 橙色条纹', 'Prop/Market', ['帐篷', '集市', '营地', '大帐']),
 'Tents/Tent 03.prefab': ('tent_003', '圆帐篷 红绿', 'Prop/Market', ['帐篷', '集市', '营地', '大帐']),
 'Tents/Tent 04.prefab': ('tent_004', '大帐篷 紫橙', 'Prop/Market', ['帐篷', '集市', '营地', '大帐']),
 'Tents/Tent 05.prefab': ('tent_005', '大圆帐篷 蓝红', 'Prop/Market', ['帐篷', '集市', '营地', '大帐']),
 'Tools/Tools CT 01.prefab': ('tool_set_01', '工具组合 剪刀、火钳 01', 'Prop/Tool', ['工具', '铁匠', '手工', '一套', '剪刀', '火钳', '组合']),
 'Tools/Tools CT 02.prefab': ('tool_set_02', '工具组合 凿子、剪刀 02', 'Prop/Tool', ['工具', '铁匠', '手工', '一套', '凿子', '剪刀', '锤子', '组合']),
 'Tools/Tools CT 03.prefab': ('tool_set_03', '工具组合 锤子 03', 'Prop/Tool', ['工具', '铁匠', '手工', '一套', '锤子', '组合']),
 'Tools/Tools CT 04.prefab': ('tool_set_04', '工具组合 凿子、火钳 04', 'Prop/Tool', ['工具', '铁匠', '手工', '一套', '凿子', '火钳', '锤子', '组合']),
 'Tools/Tools CT 05.prefab': ('tool_set_05', '工具组合 锤子 05', 'Prop/Tool', ['工具', '铁匠', '手工', '一套', '锤子', '组合']),
 'Wagons/Wagon CT 01.prefab': ('wagon_set_01', '装货货车 水桶、番茄 01', 'Prop/Vehicle', ['货车', '马车', '推车', '装货', '水桶', '番茄', '组合']),
 'Wagons/Wagon CT 02.prefab': ('wagon_set_02', '装货货车 干草捆、货车 02', 'Prop/Vehicle', ['货车', '马车', '推车', '装货', '干草捆', '组合']),
 'Wagons/Wagon CT 03.prefab': ('wagon_set_03', '装货货车 剑、盾牌 03', 'Prop/Vehicle', ['货车', '马车', '推车', '装货', '剑', '盾牌', '锤子', '组合']),
 'Wagons/Wagon CT 04.prefab': ('wagon_set_04', '装货货车 肉、货车 04', 'Prop/Vehicle', ['货车', '马车', '推车', '装货', '肉', '鱼', '组合']),
 'Wagons/Wagon CT 05.prefab': ('wagon_set_05', '装货货车 南瓜、绿瓜 05', 'Prop/Vehicle', ['货车', '马车', '推车', '装货', '南瓜', '绿瓜', '组合']),
 'Weapons/Weapons CT 01.prefab': ('weapon_set_01', '武器组合 剑 01', 'Prop/Weapon', ['武器', '兵器', '一套', '铁匠铺', '剑', '组合']),
 'Weapons/Weapons CT 02.prefab': ('weapon_set_02', '武器组合 剑 02', 'Prop/Weapon', ['武器', '兵器', '一套', '铁匠铺', '剑', '组合']),
 'Weapons/Weapons CT 03.prefab': ('weapon_set_03', '武器组合 剑 03', 'Prop/Weapon', ['武器', '兵器', '一套', '铁匠铺', '剑', '组合']),
 'Weapons/Weapons CT 04.prefab': ('weapon_set_04', '武器组合 剑 04', 'Prop/Weapon', ['武器', '兵器', '一套', '铁匠铺', '剑', '组合']),
 'Weapons/Weapons CT 05.prefab': ('weapon_set_05', '武器组合 剑、盾牌 05', 'Prop/Weapon', ['武器', '兵器', '一套', '铁匠铺', '剑', '盾牌', '组合']),
 'Weapons/Weapons CT 06.prefab': ('weapon_set_06', '武器组合 剑、盾牌 06', 'Prop/Weapon', ['武器', '兵器', '一套', '铁匠铺', '剑', '盾牌', '组合']),
 'Weapons/Weapons CT 07.prefab': ('weapon_set_07', '武器组合 剑、盾牌 07', 'Prop/Weapon', ['武器', '兵器', '一套', '铁匠铺', '剑', '盾牌', '组合']),
 'Weapons/Weapons CT 08.prefab': ('weapon_set_08', '武器组合 盾牌 08', 'Prop/Weapon', ['武器', '兵器', '一套', '铁匠铺', '盾牌', '组合']),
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


# Unpack the FBX files, prefabs and palette under their Unity paths.
raw = WORK / 'raw'
shutil.rmtree(raw, ignore_errors=True)
paths = {}  # Unity GUID -> asset path
with tarfile.open(PACKAGE) as tar:
    members = {m.name.lstrip('./'): m for m in tar.getmembers() if m.isfile()}
    for key, m in members.items():
        if key.endswith('/pathname'):
            path = tar.extractfile(m).read().decode('utf-8').splitlines()[0].strip()
            asset = members.get(key[:-len('pathname')] + 'asset')
            if asset and (path.startswith(FBX_DIR) or path.startswith(PREFABS) and path.endswith('.prefab') or path == PALETTE):
                out = raw / path
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(tar.extractfile(asset).read())
                paths[key.split('/')[0]] = path
fbx_files = {Path(v).stem.lower(): raw / v for v in paths.values() if v.startswith(FBX_DIR)}

# Prefabs: a single model's prefab holds its mesh; an arrangement nests other prefabs, each placed by the
# modifications of its root transform.
SECTION = re.compile(r'^--- !u!(\d+) &(-?\d+)(?: stripped)?\s*$', re.MULTILINE)
SOURCE_PREFAB = re.compile(r'm_SourcePrefab:\s*\{fileID:\s*[^,]+,\s*guid:\s*([0-9a-f]+),\s*type:\s*3\}')
MODIFICATION = re.compile(r'- target:\s*\{fileID:\s*(-?\d+),\s*guid:\s*([0-9a-f]+),\s*(?:\r?\n\s*)?type:\s*3\}\s*'
                          r'propertyPath:\s*([^\r\n]+)\s*value:\s*([^\r\n]*)', re.MULTILINE)


def sections(text):
    found = list(SECTION.finditer(text))
    return [(int(m.group(1)), m.group(2), text[m.end():found[i + 1].start() if i + 1 < len(found) else len(text)])
            for i, m in enumerate(found)]


def vector(body, field, default):
    m = re.search(rf'{field}:\s*\{{x:\s*([^,]+),\s*y:\s*([^,]+),\s*z:\s*([^}}]+)\}}', body)
    return Vector([float(m.group(i)) for i in (1, 2, 3)]) if m else Vector(default)


def quaternion(body):
    m = re.search(r'm_LocalRotation:\s*\{x:\s*([^,]+),\s*y:\s*([^,]+),\s*z:\s*([^,]+),\s*w:\s*([^}]+)\}', body)
    return Quaternion([float(m.group(i)) for i in (4, 1, 2, 3)]) if m else Quaternion()


prefabs = {}
for guid, path in paths.items():
    if not path.startswith(PREFABS):
        continue
    parts = sections((raw / path).read_text(encoding='utf-8-sig'))
    root = next(fid for cid, fid, body in parts if cid == 4 and re.search(r'm_Father:\s*\{fileID:\s*0\}', body) and 'm_GameObject:' in body)
    body = next(b for cid, fid, b in parts if cid == 4 and fid == root)
    prefabs[guid] = {'path': path, 'sections': parts, 'root': root,
                     'transform': (vector(body, 'm_LocalPosition', (0, 0, 0)), quaternion(body), vector(body, 'm_LocalScale', (1, 1, 1)))}
key_of = {guid: r['path'][len(PREFABS):] for guid, r in prefabs.items()}
UNITY_TO_BLENDER = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # Unity Y up -> Blender Z up


def placement(body):
    source = SOURCE_PREFAB.search(body).group(1)
    record = prefabs[source]
    pos, rot, scale = (x.copy() for x in record['transform'])
    values = {path.strip(): value.strip() for fid, guid, path, value in MODIFICATION.findall(body)
              if guid == source and fid == record['root']}

    def number(field, default):
        return float(values[field]) if values.get(field, '') != '' else default
    pos = Vector([number(f'm_LocalPosition.{a}', pos[i]) for i, a in enumerate('xyz')])
    scale = Vector([number(f'm_LocalScale.{a}', scale[i]) for i, a in enumerate('xyz')])
    rot = Quaternion([number(f'm_LocalRotation.{a}', getattr(rot, a)) for a in 'wxyz'])
    rot = rot.normalized() if rot.magnitude > 1e-9 else Quaternion()
    unity = Matrix.Translation(pos) @ rot.to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))
    return source, UNITY_TO_BLENDER @ unity @ UNITY_TO_BLENDER.inverted()


components = {}


def resolve(guid):
    """[(FBX stem, matrix)] of a prefab, nested arrangements flattened."""
    if guid not in components:
        nested = [placement(body) for cid, fid, body in prefabs[guid]['sections'] if cid == 1001 and SOURCE_PREFAB.search(body)]
        if not nested:
            components[guid] = [(Path(prefabs[guid]['path']).stem.lower(), Matrix.Identity(4))]
        else:
            components[guid] = [(stem, m @ child) for source, m in nested for stem, child in resolve(source)]
    return components[guid]


for guid in prefabs:
    resolve(guid)
assert {stem for parts in components.values() for stem, m in parts} <= set(fbx_files), 'prefab uses a missing FBX'
# Single models that the arrangements are built from (fruit, baskets, empty stalls...) are left out: the library keeps the
# finished arrangements, plus the tents, which no arrangement uses.
parts_used = {stem for guid, parts in components.items() if len(parts) > 1 or parts[0][0] != Path(prefabs[guid]['path']).stem.lower()
              for stem, m in parts}
exported = sorted((g for g in prefabs if not (len(components[g]) == 1 and Path(prefabs[g]['path']).stem.lower() in parts_used
                   and components[g][0][0] == Path(prefabs[g]['path']).stem.lower())), key=lambda g: key_of[g])
assert {key_of[g] for g in exported} == set(names), ('Source prefabs changed; review the mapping first',
                                                      sorted({key_of[g] for g in exported} ^ set(names)))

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

# The palette, converted losslessly to PNG beside the FBX files and packed in the library; sampled Closest so the
# colour bands stay crisp.
palette = bpy.data.images.load(str(raw / PALETTE))
assert palette.size[0] >= 1024, 'palette not readable'
palette.name = 'marketplace_color'
palette.filepath_raw = str(S_EXPORT / 'marketplace_color.png')
palette.file_format = 'PNG'
palette.save()
palette.pack()
textures = {palette.name: 'marketplace_color.png'}
material = bpy.data.materials.new('MarketplaceColor')
material.use_nodes = True
bsdf = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
bsdf.inputs['Roughness'].default_value = .78
tex = material.node_tree.nodes.new('ShaderNodeTexImage')
tex.image = palette
tex.interpolation = 'Closest'
material.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])


def read_ascii_fbx(path, name):
    """Blender reads only binary FBX; seven crates are ASCII. Each holds one mesh with UVs (centimetres, Y up)."""
    text = path.read_text(encoding='utf-8-sig', errors='replace')
    assert text.count('Geometry: ') == 1 and text.count('"Model::') == 1, ('one mesh per ASCII file', path.name)

    def array(label, start=0):
        m = re.compile(r'\b' + label + r': \*\d+ \{\s*a: ([^}]*)\}').search(text, start)
        return [float(x) for x in m.group(1).split(',')]
    verts = array('Vertices')
    faces, face = [], []
    for i in map(int, array('PolygonVertexIndex')):
        if i < 0:
            faces.append(face + [-i - 1]); face = []
        else:
            face.append(i)
    uv_at = text.index('LayerElementUV:')
    assert '"ByPolygonVertex"' in text[uv_at:uv_at + 400] and '"IndexToDirect"' in text[uv_at:uv_at + 400]
    uvs, uv_index = array('UV', uv_at), array('UVIndex', uv_at)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x * .01, -z * .01, y * .01) for x, y, z in zip(verts[0::3], verts[1::3], verts[2::3])], [], faces)
    layer = mesh.uv_layers.new(name='map1')
    assert len(layer.data) == len(uv_index)
    for loop, k in zip(layer.data, map(int, uv_index)):
        loop.uv = uvs[2 * k:2 * k + 2]
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    return [o]


def palette_uv(o):
    """Every source mesh's colour UV is called map1 before parts are joined; a mesh whose only UV has another name
    (UVChannel_1) would otherwise get an empty map1 and sample white."""
    layers = o.data.uv_layers
    uv = layers.get('map1')
    if uv is None:
        uv = layers.active or layers[0]
        uv.name = 'map1'
    layers.active = uv
    uv.active_render = True
    for other in [l for l in layers if l.name != 'map1']:
        layers.remove(other)


# Baskets 02-05 are authored with another up axis: Blender brings their openings in facing -Y while Unity shows them
# upright, so their template turns upright and every arrangement inherits it.
UPRIGHT = {'basket 02', 'basket 03', 'basket 04', 'basket 05'}
templates = {}
for stem, path in sorted(fbx_files.items()):
    before = set(bpy.data.objects)
    if path.read_bytes()[:18] == b'Kaydara FBX Binary':
        bpy.ops.import_scene.fbx(filepath=str(path), use_image_search=False)
        parts = [o for o in bpy.data.objects if o not in before]
    else:
        parts = read_ascii_fbx(path, stem)
    bpy.context.view_layer.update()
    for o in [o for o in parts if o.type != 'MESH']:
        parts.remove(o); bpy.data.objects.remove(o, do_unlink=True)
    for o in parts:
        world = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = world
        palette_uv(o)
        o.data.materials.clear()
        o.data.materials.append(material)
    select(parts)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if len(parts) > 1:  # tents keep their interior, the wagon its wheels, as child meshes
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    if stem in UPRIGHT:
        o.data.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
    for c in list(o.users_collection): c.objects.unlink(o)
    templates[stem] = o

# Two stall canopies are a pale neutral in the palette; they get vivid bands (palette U) instead.
CANOPY = {'Stalls/Stall 07': (.615, .646, .030), 'Stalls/Stall 09': (.477, .516, .565)}
cats = {cat: collection(cat) for cat in sorted(set(n[2] for n in names.values()))}
assets = []
conversion = Matrix.Scale(SCALE, 4)
for guid in exported:
    prefab = key_of[guid]
    parts = []
    for stem, m in components[guid]:
        part = templates[stem].copy(); part.data = templates[stem].data.copy()
        bpy.context.scene.collection.objects.link(part)
        part.matrix_world = conversion @ m
        parts.append(part)
    select(parts)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if len(parts) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    source = f'{rel(PACKAGE)}#{PREFABS}{prefab}'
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
    for owner, (u_min, u_max, u_new) in CANOPY.items():
        if prefab.startswith(owner):
            uv = mesh.uv_layers['map1'].data
            for poly in mesh.polygons:
                loops = list(poly.loop_indices)
                if poly.center.z > 6 and u_min <= sum(uv[i].uv.x for i in loops) / len(loops) <= u_max:
                    for i in loops:
                        uv[i].uv.x = u_new
    name, chinese, category, keywords = names[prefab]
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
palette.filepath = '//' + Path(os.path.relpath(EXPORT / textures[palette.name], MODEL)).as_posix()  # as seen from the library
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(S_MODEL / 'library.blend'), relative_remap=False)

catalog = {'pack': PACK, 'kind': 'model', 'title': TITLE, 'source': rel(PACKAGE), 'tool': rel(Path(__file__)),
           'usage': f'FBX 按 roblox/model/{PACK}/readme.html 的设置导入 Studio（Scale Unit = Stud）；'
                    f'或在 Blender 中打开 resource/model/{PACK}/library.blend，从资产浏览器拖用。',
           'blender': bpy.app.version_string, 'reference': rel(REFERENCE), 'master': rel(MODEL / 'library.blend'),
           'processing': {'scale': SCALE, 'units': 'Unity metres x3.2 (1.8 m = player): stalls ~10 studs, biggest tent ~15 studs', 'axis': 'FBX import to Z-up; prefab transforms Unity Y-up to Z-up; baskets 02-05 turned upright',
                          'pivot': 'bottom 1% support-band center', 'material': 'one palette material (Marketplace Color.psd as lossless PNG, Closest), embedded and beside the FBX; Stall 07/09 canopies vivid'},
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
page = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>集市素材库</title>'
        '<style>body{font:16px system-ui;background:#eef2ee;color:#233b32;margin:28px}header{max-width:1000px;margin:0 auto 30px}input{padding:12px;width:90%;max-width:600px}'
        '.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:20px}article{background:white;padding:15px;border-radius:12px}img{width:100%;border-radius:8px}'
        'h2{font-size:20px}p,small{overflow-wrap:anywhere}small{display:block;font-size:11px;color:#65766c;margin-top:12px}a{color:#14684c}</style>'
        f'<header><h1>集市素材库</h1><p>{len(assets)} 件 · 来源 Marketplace Cute Series（Unity 包） · 每个 FBX 在自身落脚原点 · 模型库包含人物与单位方块</p>'
        '<p>尺寸顺序：Blender X / Y / Z，按项目 stud 比例（整包统一放大 3.2 倍，1.8 米 = 人物高度：摊位约 10 stud，最大帐篷约 15 stud）。预览按单件自动取景，不代表相同缩放。导入时 Scale Unit 选择 Stud。</p>'
        f'<p><a href="library.blend">打开模型库 blend</a> · <a href="{readme}">Roblox 导入说明</a></p>'
        '<input id="search" placeholder="搜索中文名、关键词、英文名或类别"></header><div class="grid">' + ''.join(cards) +
        '</div><script>document.getElementById("search").addEventListener("input",e=>{let q=e.target.value.toLowerCase();'
        'document.querySelectorAll("article").forEach(a=>a.hidden=!a.dataset.search.toLowerCase().includes(q))})</script></html>')
(S_MODEL / 'index.html').write_text(page, encoding='utf-8')

tex_items = ''.join(f'<li><code>{t}</code></li>' for t in textures.values())
readme_page = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
               '<title>集市 · Roblox 导入说明</title><style>body{margin:0;background:#f4f6f2;color:#18312e;font:16px/1.8 system-ui,"Microsoft YaHei",sans-serif}'
               'main{max-width:900px;margin:auto;padding:40px 30px}code{background:#edf2ed;padding:2px 5px;border-radius:4px}</style></head><body><main>'
               f'<h1>集市 · Roblox 导入说明</h1><p>本目录含 {len(assets)} 个 FBX（每件一个，位于自身落脚原点）和调色板贴图。资产清单见 <code>catalog/{PACK}.json</code>，预览见 <code>resource/model/{PACK}/index.html</code>。</p>'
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
