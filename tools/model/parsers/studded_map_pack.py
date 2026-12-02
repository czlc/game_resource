"""Blender background entry point for the 1000+ Studded Map Pack (source/model/StuddedMapPack).

Run from D:/game_resource:
  blender --background --factory-startup --python-exit-code 1 --python tools/model/parsers/studded_map_pack.py
  blender --background --factory-startup --python-exit-code 1 --python tools/model/parsers/studded_map_pack.py -- --stage-only
  blender --background --factory-startup --python-exit-code 1 --python tools/model/parsers/studded_map_pack.py -- --sample 12
  blender --background --factory-startup --python-exit-code 1 --python tools/model/parsers/studded_map_pack.py -- --pick beach_lighthouse,crystal_mega_crystal
  blender --background --factory-startup --python-exit-code 1 --python tools/model/parsers/studded_map_pack.py -- --reuse-previews
  blender --background --factory-startup --python-exit-code 1 --python tools/model/parsers/studded_map_pack.py -- --pick ... --verify-fbx

Pipeline:
  1. Lune reads every .rbxl under source/model/StuddedMapPack/ and extracts all pieces under
     Workspace/StuddedMapPack/<zone>/Pieces/<model> (pure native Roblox Parts: Block/Wedge/Ball/Cylinder,
     Plastic/Neon, optional Transparency), computing a deterministic SHA-256 content hash per piece.
  2. Permanent source-key -> asset name mapping is kept in tools/model/packs/studded_map_pack.json so
     existing asset IDs never change when the .rbxl expands later; new pieces are appended automatically.
  3. Each piece is converted in Blender 4.5 LTS to smooth vertex-colored geometry at 1 unit = 1 stud
     (bottom-center pivot at origin, Z up) using FLOAT_COLOR 'Col' (scene-linear -> sRGB on FBX export).
  4. Exports roblox/model/studded_map_pack/<name>_vc.fbx using D:/blender_models/scripts/roblox_export.py
     settings (global_scale=0.01, -Z forward, Y up, sRGB vertex colors, no materials/textures) so both
     Roblox Studio 3D Importer (default settings) and Asphalt import at exact 1:1 stud scale.
     Multi-material/transparent pieces split cleanly into sibling sub-meshes (Body, Neon, Plastic_T50...).
  5. Renders 360x360 Cycles previews beside the 5.719-stud reference player (tools/model/reference.blend),
     skipping unchanged pieces when --reuse-previews is set (matched by per-piece content SHA-256).
  6. Builds library.blend, index.html, readme.html, and catalog/studded_map_pack.json in
     tools/work/studded_map_pack/stage/, then atomically publishes via tools/publish.py (unless trial).
"""
import hashlib
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import bmesh
import bpy
from bpy_extras.io_utils import axis_conversion
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
REFERENCE = ROOT / 'tools/model/reference.blend'
SOURCE = ROOT / 'source/model/StuddedMapPack'
PACK = 'studded_map_pack'
TITLE = 'Studded Map Pack (Smooth Vertex-Color)'
PACK_CONFIG = ROOT / 'tools/model/packs' / f'{PACK}.json'
MODEL = ROOT / 'resource/model' / PACK
EXPORT = ROOT / 'roblox/model' / PACK
CATALOG = ROOT / 'catalog' / f'{PACK}.json'
WORK = ROOT / 'tools/work' / PACK
STAGE = WORK / 'stage'
S_MODEL, S_EXPORT, S_CATALOG = STAGE / 'resource', STAGE / 'roblox', STAGE / 'catalog.json'
PREVIEW_HASH_CACHE = WORK / 'preview_hashes.json'
FBX_CHECK_DIR = WORK / 'fbx_check'

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
STAGE_ONLY = '--stage-only' in argv
REUSE_PREVIEWS = '--reuse-previews' in argv
VERIFY_FBX = '--verify-fbx' in argv
SAMPLE = int(argv[argv.index('--sample') + 1]) if '--sample' in argv else 0
PICK = [x.strip() for x in argv[argv.index('--pick') + 1].split(',') if x.strip()] if '--pick' in argv else []
SAMPLES_CYCLES = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 12
TRIAL = STAGE_ONLY or bool(SAMPLE) or bool(PICK)

# Exact inverse of D:/blender_models/scripts/roblox_export.py axis transform:
# Blender (-Y forward, +Z up) <-> Roblox (-Z forward, +Y up)
M_TO_ROBLOX = axis_conversion(from_forward='-Y', from_up='Z', to_forward='-Z', to_up='Y').to_4x4()
M_TO_BLENDER = M_TO_ROBLOX.inverted()

# Zone folder prefix -> (short slug prefix, Chinese zone theme name, theme keywords)
ZONE_META = {
    'grassland': ('grassland', '草地', ['草地', '草原', '村庄']),
    'deep_forest': ('forest', '幽暗森林', ['森林', '密林', '林地']),
    'sunny_desert': ('desert', '阳光沙漠', ['沙漠', '沙丘', '绿洲']),
    'frozen_tundra': ('snow', '冰封苔原', ['雪地', '冰雪', '寒带']),
    'tropical_beach': ('beach', '热带海滩', ['海滩', '沙滩', '热带', '海岛']),
    'volcano_lands': ('volcano', '火山地带', ['火山', '熔岩', '岩浆']),
    'candy_kingdom': ('candy', '糖果王国', ['糖果', '甜品', '卡通']),
    'mushroom_grove': ('mushroom', '蘑菇林地', ['蘑菇', '菌林', '奇幻']),
    'crystal_cavern': ('crystal', '水晶洞窟', ['水晶', '矿洞', '宝石']),
    'murky_swamp': ('swamp', '幽暗沼泽', ['沼泽', '湿地', '泥潭']),
    'sakura_garden': ('sakura', '樱花庭院', ['樱花', '和风', '日式', '庭院']),
    'jungle_ruins': ('jungle', '丛林遗迹', ['丛林', '遗迹', '古迹']),
    'coral_reef': ('coral', '珊瑚礁', ['珊瑚', '海底', '海洋']),
    'sky_kingdom': ('sky', '天空王国', ['天空', '浮空', '云端']),
    'moon_base': ('moon', '月球基地', ['月球', '太空', '科幻']),
    'toxic_wasteland': ('toxic', '剧毒废土', ['废土', '剧毒', '核能']),
    'haunted_hollow': ('haunted', '幽灵山谷', ['幽灵', '万圣', '古堡']),
    'sunny_farm': ('farm', '阳光农场', ['农场', '田园', '乡村']),
    'cyber_city': ('cyber', '赛博都市', ['赛博', '霓虹', '科幻', '都市']),
    'heavenly_realm': ('heaven', '天堂圣域', ['天堂', '圣域', '神圣', '云端']),
}

# Multi-word English phrases translated before token-by-token fallback (longest first)
PHRASES_ZH = [
    ('Island Corner', '海岛拐角'), ('Island Edge', '海岛边缘'), ('Plateau Block', '高台方块'),
    ('Cliff Corner Outer', '悬崖外拐角'), ('Cliff Corner Inner', '悬崖内拐角'), ('Cliff Wall', '悬崖壁'),
    ('Waterfall Cliff', '瀑布悬崖'), ('Floating Island', '浮空岛'),
    ('Path T Junction', '丁字路口'), ('Path Straight', '直路'), ('Path Corner', '弯道'),
    ('Path Cross', '十字路口'), ('Paved Path', '石板路'), ('Cobble Path', '鹅卵石路'), ('Dirt Path', '泥土路'),
    ('Pond Tile', '池塘地块'), ('River Straight', '直河道'), ('River Corner', '弯河道'),
    ('Plank Bridge', '木板桥'), ('Stone Arch Bridge', '石拱桥'), ('Stone Bridge', '石桥'),
    ('Wooden Bridge', '木桥'), ('Rope Bridge', '吊桥'), ('Light Bridge', '光桥'),
    ('Fence Corner', '栅栏拐角'), ('Fence Gate', '栅栏门'), ('Picket Hedge', '白色围栏树篱'),
    ('Pillar Lantern', '灯柱'), ('Pillar Lamp', '灯柱'), ('Lamp Post', '路灯柱'), ('Lantern Post', '灯笼柱'),
    ('Paper Lantern Arch', '纸灯笼拱门'), ('Rock Arch Gate', '石拱门'), ('Rock Arch', '天然石拱'),
    ('Zone Portal', '区域传送门'), ('Zone Gate Wooden', '木质区域大门'), ('Zone Gate', '区域大门'),
    ('Zone Sign Board', '区域告示牌'), ('Zone Sign', '区域指示牌'), ('Sign Board', '告示牌'),
    ('Thatched Cottage', '茅草小屋'), ('Market Stall', '集市摊位'), ('Stone Well', '石砌水井'),
    ('Hand Pump Well', '压水井'), ('Oasis Well', '绿洲水井'), ('Lava Well', '熔岩井'), ('Ghost Well', '幽灵井'),
    ('Park Bench', '公园长椅'), ('Wooden Signpost', '木质路标'),
    ('Giant Redwood', '巨型红杉树'), ('Oak Tree', '橡树'), ('Apple Tree', '苹果树'),
    ('Birch Tree', '白桦树'), ('Pear Tree', '梨树'), ('Kapok Tree', '木棉树'),
    ('Coconut Palm', '椰子树'), ('Leaning Palm', '斜倾棕榈树'), ('Twin Palms', '双生棕榈树'),
    ('Snowy Pine', '雪松'), ('Frosted Tall Pine', '高大霜松'), ('Frozen Ice Tree', '冰晶树'),
    ('Cherry Blossom Tree', '樱花树'), ('Weeping Cherry', '垂枝樱花树'), ('Bamboo Grove', '竹林'),
    ('Bamboo Shoots', '竹笋'), ('Bamboo Screen', '竹屏风'),
    ('Lollipop Tree', '棒棒糖树'), ('Candy Cane Tree', '拐杖糖树'), ('Cotton Candy Tree', '棉花糖树'),
    ('Cotton Candy Puff', '棉花糖云团'), ('Gumdrop Bush', '软糖灌木'), ('Sprinkle Grass', '糖针草'),
    ('Gingerbread House', '姜饼屋'), ('Ice Cream Stand', '冰淇淋摊位'), ('Giant Cupcake', '巨型纸杯蛋糕'),
    ('Chocolate Fountain', '巧克力喷泉'), ('Chocolate Bar', '巧克力棒'), ('Giant Donut', '巨型甜甜圈'),
    ('Marshmallow Wall', '棉花糖墙'), ('Jelly Bean Pile', '糖豆堆'),
    ('Beach Umbrella', '沙滩遮阳伞'), ('Beach Loungers', '沙滩躺椅'), ('Surfboard Fence', '冲浪板围栏'),
    ('Surf Shack', '冲浪小屋'), ('Tiki Juice Bar', '提基果汁吧'), ('Lifeguard Chair', '救生员高椅'),
    ('Shells & Starfish', '贝壳与海星'),
    ('Hot Cocoa Stand', '热可可摊位'), ('Ice Castle Tower', '冰霜城堡塔'), ('Ice Fishing Hole', '冰钓洞'),
    ('Ice Crystal Cluster', '冰晶簇'), ('Snow Block Wall', '雪砖墙'), ('Snow Fort', '雪堡'),
    ('Wooden Sled', '木质雪橇'), ('Frozen Reeds', '冰冻芦苇'), ('Snowdrop Patch', '雪花莲花丛'),
    ('Mega Crystal', '巨型水晶簇'), ('Crystal Cluster', '水晶簇'),
    ('Three Tier Pagoda', '三层宝塔'), ('Torii Shrine', '鸟居神社'), ('Tea House', '茶室'),
    ('Dango Stall', '团子摊位'), ('Stone Lantern', '石灯笼'), ('Zen Rock Garden', '枯山水庭院'),
    ('Bonsai Rock', '盆景假山'), ('Azalea Bush', '杜鹃花丛'), ('Peony Patch', '牡丹花丛'),
    ('Red Barn & Silo', '红色谷仓与筒仓'), ('Produce Stand', '农产品摊位'), ('Orchard Apple Tree', '果园苹果树'),
    ('Corn Field Block', '玉米田'), ('Pumpkin Vines', '南瓜藤'), ('Sunflower Row', '向日葵排'),
    ('Wheat Patch', '麦田'), ('Hay Bale Stack', '干草垛'), ('Water Trough', '饮水槽'),
    ('Scarecrow Post', '稻草人'),
    ('Holo Tree', '全息树'), ('Neon Palm', '霓虹棕榈树'), ('Data Tower', '数据塔'),
    ('Neon Shrub', '霓虹灌木'), ('Server Rack Cluster', '服务器机柜群'), ('Holo Flowers', '全息花朵'),
    ('Fiber Optic Grass', '光纤草'), ('Service Robot', '服务机器人'), ('Hover Bike', '悬浮摩托'),
    ('Cargo Container Row', '集装箱排'), ('Capsule Apartment', '胶囊公寓'), ('Vending Kiosk', '自动售货亭'),
    ('Neon Skyscraper', '霓虹摩天楼'), ('Holo Fountain', '全息喷泉'), ('Arcade Cabinet', '街机机台'),
    ('Golden Fruit Tree', '黄金果树'), ('Pearl Willow', '珍珠垂柳'), ('Halo Cypress', '光环柏树'),
    ('Lily Bush', '百合花丛'), ('Golden Harp', '黄金竖琴'), ('Halo Flowers', '光环花朵'),
    ('Light Pillars', '圣光石柱'), ('Angel Statue', '天使雕像'), ('Cloud Bench', '云朵长椅'),
    ('Marble Balustrade', '大理石栏杆'), ('Marble Chapel', '大理石礼拜堂'), ('Blessing Stand', '祝福摊位'),
    ('Pearly Gates', '珍珠天门'), ('Fountain of Light', '圣光喷泉'), ('Golden Bell Stand', '金钟架'),
    ('Flower Bush', '花灌木'), ('Flower Patch', '花丛'), ('Round Bush', '圆灌木'),
    ('Tall Grass Clump', '高草丛'), ('Tree Stump', '树桩'), ('Fallen Log', '倒木'),
    ('Mossy Boulder', '苔藓巨石'), ('Adobe House', '土坯房'), ('Sandcastle', '沙堡'),
    ('Wishing Well', '许愿井'), ('Fortune Teller', '占卜摊'), ('Watchtower', '瞭望塔'),
]

TOKENS_ZH = {
    'Adobe': '土坯', 'Airship': '飞艇', 'Alien': '外星', 'Anchor': '船锚', 'Anemone': '海葵',
    'Angel': '天使', 'Antenna': '天线', 'Apartment': '公寓', 'Apple': '苹果', 'Arcade': '街机',
    'Arch': '拱门', 'Ash': '灰烬', 'Autumn': '秋日', 'Azalea': '杜鹃', 'Bale': '草捆',
    'Balloon': '气球', 'Balustrade': '栏杆', 'Bamboo': '竹子', 'Banana': '香蕉', 'Bar': '吧台',
    'Barn': '谷仓', 'Barrel': '木桶', 'Barrier': '路障', 'Bazaar': '集市', 'Beach': '海滩',
    'Bean': '糖豆', 'Bed': '花床', 'Bell': '钟', 'Bench': '长椅', 'Berry': '浆果',
    'Bike': '摩托', 'Birch': '白桦', 'Blacksmith': '铁匠铺', 'Blessing': '祝福', 'Block': '方块',
    'Bloom': '花朵', 'Blossom': '樱花', 'Blue': '蓝色', 'Board': '木牌', 'Bog': '泥沼',
    'Bones': '骸骨', 'Bonsai': '盆景', 'Boulder': '巨石', 'Brain': '脑状', 'Bramble': '荆棘',
    'Branch': '树枝', 'Brew': '药锅', 'Bridge': '桥', 'Broken': '破损', 'Bubble': '气泡',
    'Bubbling': '冒泡', 'Bulb': '球茎', 'Bunker': '地堡', 'Bush': '灌木', 'Cabin': '木屋',
    'Cabinet': '机柜', 'Cactus': '仙人掌', 'Camp': '营地', 'Campfire': '篝火', 'Candy': '糖果',
    'Cane': '拐杖糖', 'Capsule': '胶囊', 'Cargo': '货柜', 'Cart': '推车', 'Carved': '雕刻',
    'Castle': '城堡', 'Cattail': '香蒲', 'Chair': '椅子', 'Chapel': '礼拜堂', 'Charred': '焦黑',
    'Cherry': '樱花', 'Chest': '宝箱', 'Chime': '风铃', 'Chocolate': '巧克力', 'Clam': '巨蚌',
    'Clay': '陶土', 'Cliff': '悬崖', 'Cloud': '云朵', 'Clump': '草丛', 'Cluster': '簇',
    'Cobble': '鹅卵石', 'Cocoa': '可可', 'Coconut': '椰子', 'Coffin': '棺材', 'Column': '石柱',
    'Concrete': '混凝土', 'Cone': '锥筒', 'Container': '集装箱', 'Cooling': '冷却', 'Coral': '珊瑚',
    'Core': '核心', 'Corn': '玉米', 'Corner': '拐角', 'Cottage': '小屋', 'Cotton': '棉花',
    'Crashed': '坠毁', 'Crater': '陨石坑', 'Crates': '木箱', 'Cream': '奶油', 'Crooked': '歪斜',
    'Cross': '十字', 'Crypt': '地穴', 'Crystal': '水晶', 'Cupcake': '蛋糕', 'Cyber': '赛博',
    'Cypress': '柏树', 'Dango': '团子', 'Data': '数据', 'Dead': '枯死', 'Desert': '沙漠',
    'Dial': '日晷', 'Dirt': '泥土', 'Dome': '穹顶', 'Donut': '甜甜圈', 'Dragon': '巨龙',
    'Driftwood': '浮木', 'Drill': '钻机', 'Edge': '边缘', 'Elder': '古树', 'Elephant': '巨象',
    'Ember': '余烬', 'Energy': '能量', 'Entrance': '入口', 'Face': '面雕', 'Fairy': '仙灵',
    'Fallen': '倒伏', 'Fallout': '辐射', 'Farm': '农场', 'Farmhouse': '农舍', 'Feather': '羽毛',
    'Fence': '栅栏', 'Fern': '蕨类', 'Fiber': '光纤', 'Field': '田地', 'Fire': '火焰',
    'Firewood': '木柴', 'Fishing': '钓鱼', 'Floating': '浮空', 'Flower': '花', 'Flowers': '花朵',
    'Forest': '森林', 'Forge': '熔炉', 'Fort': '堡垒', 'Fortune': '占卜', 'Fountain': '喷泉',
    'Frog': '青蛙', 'Frosted': '覆霜', 'Frozen': '冰封', 'Fruit': '果实', 'Fungus': '真菌',
    'Garden': '庭院', 'Gate': '大门', 'Gates': '大门', 'Gem': '宝石', 'Geode': '晶洞',
    'Geyser': '间歇泉', 'Ghost': '幽灵', 'Giant': '巨型', 'Gingerbread': '姜饼', 'Glow': '荧光',
    'Golden': '黄金', 'Grass': '草地', 'Grassy': '青草', 'Grave': '坟墓', 'Graveyard': '墓园',
    'Grove': '树林', 'Gumdrop': '软糖', 'Habitat': '居住舱', 'Halo': '光环', 'Hand': '手动',
    'Harp': '竖琴', 'Haunted': '幽灵', 'Hay': '干草', 'Hazard': '警示', 'Head': '石像头',
    'Heaven': '天堂', 'Hedge': '树篱', 'Hibiscus': '扶桑', 'Hill': '山丘', 'Hole': '冰洞',
    'Hollow': '幽谷', 'Holo': '全息', 'Hot': '热', 'House': '房屋', 'Hover': '悬浮',
    'Hut': '茅屋', 'Ice': '冰雪', 'Idol': '神像', 'Igloo': '冰屋', 'Impact': '撞击',
    'Inner': '内侧', 'Island': '海岛', 'Jelly': '果冻', 'Juice': '果汁', 'Junction': '路口',
    'Jungle': '丛林', 'Kapok': '木棉', 'Kelp': '海带', 'Kiosk': '售货亭', 'Lamp': '灯',
    'Lander': '着陆器', 'Lantern': '灯笼', 'Lava': '熔岩', 'Leaf': '叶片', 'Leaking': '泄漏',
    'Leaning': '斜倾', 'Lifeguard': '救生员', 'Light': '圣光', 'Lighthouse': '灯塔', 'Lily': '百合',
    'Log': '原木', 'Lollipop': '棒棒糖', 'Loungers': '躺椅', 'Mangrove': '红树林', 'Maple': '枫树',
    'Marble': '大理石', 'Market': '集市', 'Marshmallow': '棉花糖', 'Mausoleum': '陵墓', 'Mega': '巨型',
    'Mine': '矿井', 'Miner': '矿工', 'Moon': '月球', 'Mossy': '苔藓', 'Mushroom': '蘑菇',
    'Mutant': '变异', 'Neon': '霓虹', 'Oak': '橡树', 'Oasis': '绿洲', 'Obsidian': '黑曜石',
    'Open': '敞开', 'Optic': '光学', 'Orchard': '果园', 'Orchid': '兰花', 'Ore': '矿石',
    'Outer': '外侧', 'Pad': '起降坪', 'Pagoda': '宝塔', 'Palm': '棕榈', 'Palms': '棕榈',
    'Paper': '纸灯', 'Park': '公园', 'Patch': '丛', 'Path': '小路', 'Paved': '石板',
    'Pear': '梨树', 'Pearl': '珍珠', 'Pearly': '珍珠', 'Peony': '牡丹', 'Pickaxe': '矿镐',
    'Picket': '木桩', 'Pile': '堆', 'Pillar': '柱子', 'Pillars': '石柱', 'Pine': '松树',
    'Pink': '粉色', 'Pipe': '管道', 'Pit': '坑洞', 'Plank': '木板', 'Plant': '植物',
    'Plateau': '高台', 'Pole': '柱杆', 'Pond': '池塘', 'Pool': '水池', 'Portal': '传送门',
    'Post': '木柱', 'Potion': '药水', 'Pots': '陶罐', 'Prickly': '多刺', 'Probe': '探测器',
    'Produce': '农产品', 'Puddle': '水洼', 'Puff': '蓬松团', 'Pump': '水泵', 'Pumpkin': '南瓜',
    'Purple': '紫色', 'Pyramid': '金字塔', 'Rack': '货架', 'Rainbow': '彩虹', 'Ramp': '斜坡',
    'Ranger': '游侠', 'Reactor': '反应堆', 'Rebar': '钢筋', 'Red': '红色', 'Redwood': '红杉',
    'Reed': '芦苇', 'Reeds': '芦苇', 'Reef': '礁石', 'Ring': '圆环', 'River': '河流',
    'Robot': '机器人', 'Rock': '岩石', 'Rope': '绳索', 'Round': '圆形', 'Rover': '月球车',
    'Row': '排', 'Rowboat': '划艇', 'Rubble': '碎石', 'Ruin': '废墟', 'Ruined': '残破',
    'Ruins': '遗迹', 'Saguaro': '仙人柱', 'Sakura': '樱花', 'Sand': '沙地', 'Sandcastle': '沙堡',
    'Sandstone': '砂岩', 'Saplings': '树苗', 'Scarecrow': '稻草人', 'Scrap': '废铁', 'Screen': '屏风',
    'Sea': '海洋', 'Server': '服务器', 'Service': '服务', 'Set': '套装', 'Sewer': '下水道',
    'Shack': '棚屋', 'Shaft': '矿井', 'Shelf': '架子', 'Shell': '贝壳', 'Shells': '贝壳',
    'Ship': '船', 'Shoots': '嫩芽', 'Shop': '商店', 'Shrine': '神社', 'Shrub': '灌木',
    'Sign': '标牌', 'Signpost': '路标', 'Silo': '筒仓', 'Skull': '骷髅', 'Sky': '天空',
    'Skyscraper': '摩天楼', 'Sled': '雪橇', 'Slime': '史莱姆', 'Smokestack': '烟囱', 'Snow': '雪地',
    'Snowdrop': '雪花莲', 'Snowman': '雪人', 'Snowy': '积雪', 'Spike': '尖刺', 'Spire': '尖塔',
    'Spooky': '诡异', 'Spore': '孢子', 'Sprinkle': '彩糖', 'Sprout': '嫩芽', 'Sprouts': '嫩芽',
    'Stack': '堆叠', 'Stairs': '台阶', 'Stalks': '茎干', 'Stall': '摊位', 'Stand': '摊位',
    'Star': '星形', 'Starfish': '海星', 'Statue': '雕像', 'Steam': '蒸汽', 'Step': '台阶',
    'Stilt': '高脚', 'Stone': '石质', 'Straight': '直段', 'Stump': '树桩', 'Sun': '太阳',
    'Sunflower': '向日葵', 'Sunken': '沉没', 'Supply': '补给', 'Surf': '冲浪', 'Surfboard': '冲浪板',
    'Swamp': '沼泽', 'T': 'T形', 'Table': '桌子', 'Tall': '高大', 'Tea': '茶室',
    'Teller': '占卜', 'Temple': '神庙', 'Tendril': '触须', 'Tent': '帐篷', 'Thatched': '茅草',
    'Thorn': '荆棘', 'Three': '三', 'Tier': '层', 'Tiki': '提基', 'Tile': '地块',
    'Toadstool': '毒蘑菇', 'Tombstone': '墓碑', 'Torches': '火把', 'Torii': '鸟居', 'Totem': '图腾',
    'Tower': '高塔', 'Toxic': '剧毒', 'Trader': '商贩', 'Treasure': '宝藏', 'Tree': '树',
    'Tropical': '热带', 'Trough': '水槽', 'Tube': '管道', 'Tumbleweed': '风滚草', 'Twin': '双生',
    'Umbrella': '遮阳伞', 'Urchins': '海胆', 'Vending': '售货机', 'Vent': '排气口', 'Vents': '喷气口',
    'Vine': '藤蔓', 'Vines': '藤蔓', 'Volcano': '火山', 'Wall': '围墙', 'Watchtower': '瞭望塔',
    'Water': '水', 'Waterfall': '瀑布', 'Weeping': '垂枝', 'Well': '水井', 'Wheat': '小麦',
    'White': '白色', 'Willow': '柳树', 'Wind': '风', 'Windmill': '风车', 'Wishing': '许愿',
    'Witch': '女巫', 'Withered': '枯萎', 'Wood': '木质', 'Wooden': '木质', 'Zen': '禅意',
    'Zone': '区域', '&': '与', 'of': '',
}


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


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def bucket_transparency(tr):
    if tr <= 0.02:
        return 0
    return int(round(tr * 20) * 5)


def slugify(text):
    s = re.sub(r'[^a-z0-9]+', '_', text.lower()).strip('_')
    return re.sub(r'_+', '_', s)


def zone_key_from_name(zone_name):
    stripped = re.sub(r'^\d+\s*', '', zone_name).strip()
    return slugify(stripped)


def derive_asset_name(zone_name, piece_name, used_names):
    zk = zone_key_from_name(zone_name)
    prefix = ZONE_META[zk][0] if zk in ZONE_META else zk
    pslug = slugify(piece_name)
    if pslug == prefix or pslug.startswith(prefix + '_'):
        base = pslug
    else:
        base = f'{prefix}_{pslug}'
    if base not in used_names:
        return base
    i = 2
    while f'{base}_{i:02d}' in used_names:
        i += 1
    return f'{base}_{i:02d}'


def classify_piece(piece_name):
    """Map piece name to a valid CATEGORY_ZH 'Group/Sub' category."""
    low = piece_name.lower()
    words = set(re.findall(r'[a-z]+', low))

    # Gameplay / Portals
    if 'portal' in words:
        return 'Gameplay/Interactive'

    # Market stalls & stands
    if words & {'stall', 'stand', 'bazaar', 'kiosk', 'shop', 'trader'} or 'juice bar' in low or 'fortune teller' in low:
        return 'Prop/Market'

    # Vehicles
    if words & {'sled', 'rowboat', 'airship', 'rover', 'bike', 'lander', 'ship', 'cart'}:
        return 'Prop/Vehicle'

    # Fences & barriers
    if words & {'fence', 'balustrade', 'barrier', 'screen', 'hedge'} or 'block wall' in low or 'marshmallow wall' in low or 'wall 16' in low:
        if 'cliff' not in words:
            return 'Prop/Fence'

    # Food props
    if words & {'donut', 'cupcake', 'chocolate', 'bean'} and 'fountain' not in words:
        return 'Prop/Food'

    # Containers
    if words & {'chest', 'barrel', 'crates', 'container', 'pots', 'supply'}:
        return 'Prop/Container'

    # Furniture
    if words & {'bench', 'chair', 'loungers', 'table', 'bed', 'trough'}:
        return 'Prop/Furniture'

    # Tools / Weapons
    if words & {'pickaxe', 'drill'}:
        return 'Prop/Tool'

    # Buildings (Houses)
    if words & {'cottage', 'house', 'cabin', 'hut', 'igloo', 'shack', 'apartment', 'farmhouse',
                'barn', 'chapel', 'pagoda', 'temple', 'shrine', 'castle', 'skyscraper', 'fort',
                'bunker', 'mausoleum', 'crypt', 'blacksmith', 'habitat', 'pyramid', 'tent'}:
        return 'Building/House'

    # Facilities & Structures
    if words & {'bridge', 'gate', 'gates', 'arch', 'tower', 'watchtower', 'lighthouse', 'windmill',
                'well', 'fountain', 'reactor', 'forge', 'mine', 'shaft', 'pad', 'smokestack',
                'pillar', 'pillars', 'column', 'spire', 'ruin', 'ruins', 'sewer', 'pipe',
                'sandcastle', 'torii', 'dock', 'entrance', 'stairs', 'ramp', 'path', 'paved'}:
        if words & {'rock'} and 'arch' in words:
            return 'Nature/Rock'
        if words & {'windmill', 'well', 'fountain', 'reactor', 'forge', 'mine', 'shaft', 'pad', 'smokestack', 'sewer'}:
            return 'Building/Facility'
        return 'Building/Structure'

    # Nature: Crystals
    if words & {'crystal', 'geode', 'gem', 'ore'}:
        return 'Nature/Crystal'

    # Nature: Bones
    if words & {'bones', 'skull'}:
        return 'Nature/Bone'

    # Nature: Sea life
    if words & {'coral', 'kelp', 'anemone', 'clam', 'starfish', 'shell', 'shells', 'urchins'}:
        return 'Nature/Sea'

    # Nature: Mushrooms
    if words & {'mushroom', 'toadstool', 'fungus', 'spore'}:
        return 'Nature/Mushroom'

    # Nature: Wood
    if words & {'stump', 'log', 'driftwood', 'firewood', 'branch'}:
        return 'Nature/Wood'

    # Nature: Trees
    if words & {'tree', 'palm', 'palms', 'pine', 'redwood', 'willow', 'cypress', 'bamboo',
                'cactus', 'saguaro', 'kapok', 'mangrove', 'maple', 'cherry', 'oak', 'birch',
                'apple', 'pear', 'saplings'} and 'shoots' not in words and 'screen' not in words:
        return 'Nature/Tree'

    # Nature: Flowers
    if words & {'flower', 'flowers', 'bloom', 'blossom', 'peony', 'lily', 'orchid', 'snowdrop', 'sunflower', 'hibiscus'}:
        return 'Nature/Flower'

    # Nature: Bushes
    if words & {'bush', 'shrub', 'bramble', 'azalea', 'tumbleweed'}:
        return 'Nature/Bush'

    # Nature: Grass & Crops & Plants
    if words & {'grass', 'reed', 'reeds', 'cattail', 'fern', 'wheat', 'corn', 'vine', 'vines',
                'pumpkin', 'sprout', 'sprouts', 'shoots', 'plant', 'stalks', 'tendril', 'leaf', 'bulb'}:
        if words & {'grass', 'reed', 'reeds', 'cattail', 'wheat'}:
            return 'Nature/Grass'
        return 'Nature/Plant'

    # Nature: Rocks & Terrain
    if words & {'boulder', 'rock', 'rubble', 'obsidian', 'sandstone', 'bonsai'}:
        return 'Nature/Rock'
    if words & {'tile', 'island', 'plateau', 'cliff', 'hill', 'pond', 'river', 'waterfall',
                'pool', 'puddle', 'crater', 'geyser', 'pit', 'bog', 'hole', 'field', 'garden', 'reef', 'vent', 'vents'}:
        return 'Nature/Terrain'

    # Default props & decor (lamps, signs, umbrellas, statues, totems, snowmen, tombstones, arcade, robots...)
    return 'Prop/Decor'


def translate_piece_zh(zone_name, piece_name, category, has_neon, has_trans):
    """Generate a natural Chinese display_name and >=3 distinct search keywords."""
    zk = zone_key_from_name(zone_name)
    z_prefix, z_zh, z_kws = ZONE_META.get(zk, (zk, zone_name, [zone_name]))

    # Strip leading zone word from piece_name if duplicated, then apply phrase replacement
    work = piece_name.strip()
    size_suffix = ''
    m_num = re.search(r'\s+(16|32)$', work)
    if m_num:
        size_suffix = f' {m_num.group(1)}'
        work = work[:m_num.start()].strip()

    # Phrase pass
    zh = work
    for en, cn in sorted(PHRASES_ZH, key=lambda kv: -len(kv[0])):
        zh = re.sub(r'\b' + re.escape(en) + r'\b', cn, zh, flags=re.IGNORECASE)

    # Token fallback for remaining ASCII words
    def repl_tok(m):
        tok = m.group(0)
        return TOKENS_ZH.get(tok, TOKENS_ZH.get(tok.capitalize(), tok))

    zh = re.sub(r'[A-Za-z&]+', repl_tok, zh)
    zh = re.sub(r'\s+', '', zh)
    if size_suffix:
        zh += size_suffix

    # Prefix with zone theme if not already clearly themed
    theme_hint_words = {z_zh[:2], z_zh} | set(z_kws)
    if not any(h in zh for h in theme_hint_words if len(h) >= 2):
        display_name = f'{z_zh} {zh}'
    else:
        display_name = zh

    # Build rich distinct keywords (>= 3 guaranteed)
    kws = []
    def add_kw(w):
        w = w.strip()
        if w and len(w) >= 1 and w not in kws and w not in ('模型', '素材'):
            kws.append(w)

    for kw in z_kws:
        add_kw(kw)
    # Add translated words from piece name
    for en, cn in PHRASES_ZH:
        if re.search(r'\b' + re.escape(en) + r'\b', piece_name, flags=re.IGNORECASE):
            add_kw(cn)
    for tok in re.findall(r'[A-Za-z]+', piece_name):
        cn = TOKENS_ZH.get(tok, TOKENS_ZH.get(tok.capitalize(), ''))
        if cn and len(cn) >= 2:
            add_kw(cn)

    cat_extras = {
        'Building/House': ['建筑', '房屋', '场景建筑'],
        'Building/Structure': ['构筑物', '场景建筑', '地标'],
        'Building/Facility': ['设施', '互动建筑', '地标'],
        'Gameplay/Interactive': ['传送门', '入口', '区域门'],
        'Nature/Terrain': ['地形', '地砖', '模块化'],
        'Nature/Tree': ['树木', '植被', '自然'],
        'Nature/Bush': ['灌木', '植被', '自然'],
        'Nature/Flower': ['花卉', '植物', '装饰'],
        'Nature/Grass': ['草丛', '植被', '自然'],
        'Nature/Plant': ['植物', '植被', '自然'],
        'Nature/Rock': ['岩石', '石头', '自然'],
        'Nature/Crystal': ['水晶', '矿石', '宝石'],
        'Nature/Mushroom': ['蘑菇', '奇幻', '植物'],
        'Nature/Wood': ['木头', '木材', '自然'],
        'Nature/Sea': ['海洋', '海底', '自然'],
        'Nature/Bone': ['骨头', '遗骸', '装饰'],
        'Prop/Market': ['摊位', '商店', '集市'],
        'Prop/Fence': ['栅栏', '围栏', '边界'],
        'Prop/Decor': ['摆件', '装饰', '场景道具'],
        'Prop/Furniture': ['家具', '座椅', '摆件'],
        'Prop/Container': ['箱子', '容器', '道具'],
        'Prop/Vehicle': ['载具', '交通工具', '道具'],
        'Prop/Food': ['食物', '甜品', '装饰'],
        'Prop/Tool': ['工具', '道具', '装备'],
    }
    for extra in cat_extras.get(category, ['摆件', '场景道具', '方块风格']):
        add_kw(extra)

    if has_neon:
        add_kw('发光')
        add_kw('霓虹')
    if has_trans:
        add_kw('半透明')
    add_kw('平滑顶点色')

    return display_name, kws[:12]


def find_lune():
    for c in (os.environ.get('LUNE'), str(Path.home() / 'bin/lune/lune.exe'), shutil.which('lune')):
        if c and Path(c).exists():
            return c
    sys.exit('FAILED: Lune not found (set LUNE or install ~/bin/lune/lune.exe)')


EXTRACT_LUAU = r'''
local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local jobPath = process.args[1]
local job = serde.decode("json", fs.readFile(jobPath))

local function round4(n)
	return math.floor(n * 10000 + 0.5) / 10000
end

local function partShape(p)
	if p.ClassName == "WedgePart" then return "Wedge" end
	local ok, shape = pcall(function() return p.Shape end)
	if ok and shape then
		local s = tostring(shape)
		if string.find(s, "Ball", 1, true) then return "Ball" end
		if string.find(s, "Cylinder", 1, true) then return "Cylinder" end
		if string.find(s, "Wedge", 1, true) then return "Wedge" end
	end
	return "Block"
end

local results = {}
for _, rbxlInfo in job.files do
	local game = roblox.deserializePlace(fs.readFile(rbxlInfo.abs))
	local ws = game:GetService("Workspace")
	local packRoot = ws:FindFirstChild("StuddedMapPack") or ws
	local zones = packRoot:GetChildren()
	table.sort(zones, function(a, b) return a.Name < b.Name end)
	for _, zf in zones do
		local piecesFolder = zf:FindFirstChild("Pieces")
		if piecesFolder then
			local children = piecesFolder:GetChildren()
			local pieceOrder = 0
			for _, model in children do
				if model:IsA("Model") or model:IsA("BasePart") then
					pieceOrder += 1
					local parts = {}
					local desc = model:GetDescendants()
					if model:IsA("BasePart") then
						table.insert(desc, 1, model)
					end
					for _, d in desc do
						assert(not d:IsA("LuaSourceContainer"), rbxlInfo.rel .. "#" .. zf.Name .. "/" .. model.Name .. ": script not allowed")
						assert(not d:IsA("MeshPart") and not d:IsA("UnionOperation"), rbxlInfo.rel .. "#" .. zf.Name .. "/" .. model.Name .. ": unexpected mesh/union")
						if d:IsA("BasePart") then
							local s = d.Size
							local cf = d.CFrame
							local comps = { cf:GetComponents() }
							local rcf = {}
							for i = 1, 12 do rcf[i] = round4(comps[i]) end
							local c = d.Color
							local mat = "Plastic"
							local okM, mv = pcall(function() return tostring(d.Material) end)
							if okM and mv and string.find(mv, "Neon", 1, true) then mat = "Neon" end
							local tr = 0
							local okT, tv = pcall(function() return d.Transparency end)
							if okT and type(tv) == "number" then tr = round4(tv) end
							table.insert(parts, {
								shape = partShape(d),
								size = { round4(s.X), round4(s.Y), round4(s.Z) },
								cf = rcf,
								color = { round4(c.R), round4(c.G), round4(c.B) },
								mat = mat,
								tr = tr,
							})
						end
					end
					if #parts > 0 then
						table.insert(results, {
							source_file = rbxlInfo.rel,
							zone = zf.Name,
							piece = model.Name,
							piece_order = pieceOrder,
							source_key = zf.Name .. "/" .. model.Name,
							parts = parts,
						})
					end
				end
			end
		end
	end
end

fs.writeFile(job.output, serde.encode("json", results))
print("LUNE_EXTRACTED", #results)
'''


def extract_from_rbxl():
    rbxl_files = sorted(SOURCE.glob('*.rbxl'))
    if not rbxl_files:
        sys.exit(f'FAILED: No .rbxl files found in {SOURCE}')
    WORK.mkdir(parents=True, exist_ok=True)
    luau_path = WORK / 'extract.luau'
    job_path = WORK / 'extract_job.json'
    out_path = WORK / 'extracted.json'
    luau_path.write_text(EXTRACT_LUAU, encoding='utf-8')
    job = {
        'files': [{'abs': str(p), 'rel': rel(p)} for p in rbxl_files],
        'output': str(out_path),
    }
    job_path.write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding='utf-8')
    res = subprocess.run([find_lune(), 'run', str(luau_path), str(job_path)], check=False)
    if res.returncode != 0 or not out_path.exists():
        sys.exit(f'FAILED: Lune extraction failed (rc={res.returncode})')
    entries = json.loads(out_path.read_text(encoding='utf-8'))
    for e in entries:
        # Canonical content hash (independent of part traversal order)
        canonical = json.dumps(e['parts'], separators=(',', ':'), sort_keys=True).encode('utf-8')
        e['content_sha256'] = hashlib.sha256(canonical).hexdigest()[:16]
    return entries, rbxl_files


def load_or_update_pack_config(entries):
    if PACK_CONFIG.exists():
        cfg = json.loads(PACK_CONFIG.read_text(encoding='utf-8'))
    else:
        cfg = {'names': {}, 'overrides': {}, 'exclude': []}
    names_map = cfg.setdefault('names', {})
    overrides = cfg.setdefault('overrides', {})
    exclude = set(cfg.get('exclude', []))

    used_names = set(names_map.values())
    changed = False
    for e in entries:
        sk = e['source_key']
        if sk in exclude:
            continue
        if sk not in names_map:
            name = derive_asset_name(e['zone'], e['piece'], used_names)
            assert re.fullmatch(r'[a-z0-9_]+', name), f'Invalid generated name: {name}'
            names_map[sk] = name
            used_names.add(name)
            changed = True

    if changed or not PACK_CONFIG.exists():
        PACK_CONFIG.parent.mkdir(parents=True, exist_ok=True)
        PACK_CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(f'UPDATED {rel(PACK_CONFIG)} ({len(names_map)} permanent names)', flush=True)
    return cfg


def cframe_to_mat(cf):
    x, y, z, r00, r01, r02, r10, r11, r12, r20, r21, r22 = cf
    return Matrix((
        (r00, r01, r02, x),
        (r10, r11, r12, y),
        (r20, r21, r22, z),
        (0.0, 0.0, 0.0, 1.0),
    ))


def add_primitive_to_bmesh(bm, shape, size, mat4_bl, color_lin, color_layer, mat_index):
    sx, sy, sz = size
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    created_faces = []

    if shape == 'Block':
        local_verts = [
            Vector((-hx, -hy, -hz)), Vector(( hx, -hy, -hz)),
            Vector(( hx,  hy, -hz)), Vector((-hx,  hy, -hz)),
            Vector((-hx, -hy,  hz)), Vector(( hx, -hy,  hz)),
            Vector(( hx,  hy,  hz)), Vector((-hx,  hy,  hz)),
        ]
        faces_idx = [
            (0, 3, 2, 1),  # -Z
            (4, 5, 6, 7),  # +Z
            (0, 1, 5, 4),  # -Y
            (2, 3, 7, 6),  # +Y
            (0, 4, 7, 3),  # -X
            (1, 2, 6, 5),  # +X
        ]
        verts = [bm.verts.new(mat4_bl @ v) for v in local_verts]
        for fi in faces_idx:
            created_faces.append(bm.faces.new([verts[i] for i in fi]))

    elif shape == 'Wedge':
        # Roblox WedgePart: slope faces -Z, rising from (-hy, -hz) to (+hy, +hz)
        local_verts = [
            Vector((-hx, -hy, -hz)),
            Vector(( hx, -hy, -hz)),
            Vector(( hx, -hy,  hz)),
            Vector((-hx, -hy,  hz)),
            Vector((-hx,  hy,  hz)),
            Vector(( hx,  hy,  hz)),
        ]
        faces_idx = [
            (0, 1, 2, 3),  # Bottom (-Y)
            (3, 2, 5, 4),  # Back (+Z)
            (0, 4, 5, 1),  # Slope (-Z/+Y)
            (0, 3, 4),     # Left (-X)
            (1, 5, 2),     # Right (+X)
        ]
        verts = [bm.verts.new(mat4_bl @ v) for v in local_verts]
        for fi in faces_idx:
            created_faces.append(bm.faces.new([verts[i] for i in fi]))

    elif shape == 'Ball':
        r = min(sx, sy, sz) * 0.5
        tmp = bmesh.new()
        bmesh.ops.create_uvsphere(tmp, u_segments=12, v_segments=8, radius=r)
        bmesh.ops.transform(tmp, matrix=mat4_bl, verts=tmp.verts)
        vmap = {v.index: bm.verts.new(v.co) for v in tmp.verts}
        for f in tmp.faces:
            created_faces.append(bm.faces.new([vmap[v.index] for v in f.verts]))
        tmp.free()

    elif shape == 'Cylinder':
        # Roblox Cylinder axis is local X (length = sx, diameter = min(sy, sz))
        r = min(sy, sz) * 0.5
        tmp = bmesh.new()
        bmesh.ops.create_cone(tmp, cap_ends=True, cap_tris=False, segments=16, radius1=r, radius2=r, depth=sx)
        rot_z_to_x = Matrix.Rotation(math.pi * 0.5, 4, 'Y')
        bmesh.ops.transform(tmp, matrix=mat4_bl @ rot_z_to_x, verts=tmp.verts)
        vmap = {v.index: bm.verts.new(v.co) for v in tmp.verts}
        for f in tmp.faces:
            created_faces.append(bm.faces.new([vmap[v.index] for v in f.verts]))
        tmp.free()

    else:
        raise ValueError(f'Unsupported Roblox shape: {shape}')

    for f in created_faces:
        f.material_index = mat_index
        for loop in f.loops:
            loop[color_layer] = color_lin


def submesh_name(mat_name, tb, single_bucket, asset_name):
    if single_bucket and mat_name == 'Plastic' and tb == 0:
        return asset_name
    if mat_name == 'Plastic' and tb == 0:
        return 'Body'
    if mat_name == 'Neon' and tb == 0:
        return 'Neon'
    return f'{mat_name}_T{tb:02d}'


def get_preview_material(mat_cache, mat_name, tb):
    key = (mat_name, tb)
    if key in mat_cache:
        return mat_cache[key]
    m = bpy.data.materials.new(f'VC_{mat_name}_T{tb:02d}')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    vcol = nt.nodes.new('ShaderNodeVertexColor')
    vcol.layer_name = 'Col'
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.55
    nt.links.new(vcol.outputs['Color'], bsdf.inputs['Base Color'])
    if mat_name == 'Neon':
        nt.links.new(vcol.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = 2.0
    if tb > 0:
        bsdf.inputs['Alpha'].default_value = max(0.12, 1.0 - tb / 100.0)
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    mat_cache[key] = m
    return m


def build_asset_mesh(name, parts, mat_cache):
    """Build one Blender mesh (1 unit = 1 stud, bottom-center at origin, FLOAT_COLOR 'Col')."""
    rb_lo = Vector((1e9, 1e9, 1e9))
    rb_hi = Vector((-1e9, -1e9, -1e9))
    for p in parts:
        m = cframe_to_mat(p['cf'])
        hx, hy, hz = p['size'][0] * 0.5, p['size'][1] * 0.5, p['size'][2] * 0.5
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    pt = m @ Vector((hx * sx, hy * sy, hz * sz))
                    rb_lo.x = min(rb_lo.x, pt.x); rb_lo.y = min(rb_lo.y, pt.y); rb_lo.z = min(rb_lo.z, pt.z)
                    rb_hi.x = max(rb_hi.x, pt.x); rb_hi.y = max(rb_hi.y, pt.y); rb_hi.z = max(rb_hi.z, pt.z)

    rb_pivot = Vector(((rb_lo.x + rb_hi.x) * 0.5, rb_lo.y, (rb_lo.z + rb_hi.z) * 0.5))
    m_shift_rb = Matrix.Translation(-rb_pivot)

    groups = {}
    for p in parts:
        key = (p['mat'], bucket_transparency(p['tr']))
        groups.setdefault(key, []).append(p)
    ordered_keys = sorted(groups.keys(), key=lambda k: (0 if k == ('Plastic', 0) else 1, k[0], k[1]))

    # Build combined bmesh for library.blend (1 Object = 1 Asset) + separate clean bmeshes for FBX export
    bm_all = bmesh.new()
    col_all = bm_all.loops.layers.float_color.new('Col')

    sub_meshes_build = []  # (sub_obj_name, mat_name, tb, mesh_data_no_mat, part_count)
    single_bucket = (len(ordered_keys) == 1)

    for mat_idx, key in enumerate(ordered_keys):
        mat_name, tb = key
        gparts = groups[key]
        bm_sub = bmesh.new()
        col_sub = bm_sub.loops.layers.float_color.new('Col')

        for p in gparts:
            m_rb = m_shift_rb @ cframe_to_mat(p['cf'])
            m_bl = M_TO_BLENDER @ m_rb
            r, g, b = p['color']
            col_lin = (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), 1.0)
            add_primitive_to_bmesh(bm_all, p['shape'], p['size'], m_bl, col_lin, col_all, mat_idx)
            add_primitive_to_bmesh(bm_sub, p['shape'], p['size'], m_bl, col_lin, col_sub, 0)

        bmesh.ops.recalc_face_normals(bm_sub, faces=bm_sub.faces)
        smesh = bpy.data.meshes.new(f'__exp_{name}_{mat_name}_{tb}')
        bm_sub.to_mesh(smesh)
        bm_sub.free()
        smesh.color_attributes.active_color = smesh.color_attributes['Col']
        smesh.color_attributes.render_color_index = 0
        smesh.materials.clear()
        smesh.calc_loop_triangles()

        sname = submesh_name(mat_name, tb, single_bucket, name)
        sub_meshes_build.append((sname, mat_name, tb, smesh, len(gparts)))

    bmesh.ops.recalc_face_normals(bm_all, faces=bm_all.faces)
    mesh = bpy.data.meshes.new(name + '_mesh')
    bm_all.to_mesh(mesh)
    bm_all.free()
    mesh.color_attributes.active_color = mesh.color_attributes['Col']
    mesh.color_attributes.render_color_index = 0
    for mat_name, tb in ordered_keys:
        mesh.materials.append(get_preview_material(mat_cache, mat_name, tb))
    mesh.calc_loop_triangles()

    return mesh, sub_meshes_build


def export_vc_fbx(fbx_path, sub_meshes_build, fbx_options):
    temp_objs = []
    sub_meta = []
    try:
        for sname, mat_name, tb, smesh, pcount in sub_meshes_build:
            so = bpy.data.objects.new(sname, smesh)
            bpy.context.scene.collection.objects.link(so)
            temp_objs.append(so)
            sub_meta.append({
                'name': sname,
                'material': mat_name,
                'transparency': round(tb / 100.0, 2),
                'source_parts': pcount,
                'triangles': len(smesh.loop_triangles),
            })
        select(temp_objs)
        bpy.ops.export_scene.fbx(filepath=str(fbx_path), **fbx_options)
    finally:
        for so in temp_objs:
            m = so.data
            bpy.data.objects.remove(so, do_unlink=True)
            if m and m.users == 0:
                bpy.data.meshes.remove(m)
    return sub_meta


def verify_exported_fbx_files(assets_meta):
    """Re-import each staged _vc.fbx into a fresh Blender scene to verify scale/colors/meshes & render proof."""
    FBX_CHECK_DIR.mkdir(parents=True, exist_ok=True)
    report = []
    for d in assets_meta:
        name = d['name']
        fbx_path = S_EXPORT / f'{name}_vc.fbx'
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.unit_settings.scale_length = 1
        enum(scene.unit_settings, 'system', 'NONE')

        # Load reference player
        with bpy.data.libraries.load(str(REFERENCE), link=False) as (src, dst):
            dst.objects = ['player']
        player = dst.objects[0]
        scene.collection.objects.link(player)
        plo, phi = bounds(player)
        player.location.z -= plo.z

        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=str(fbx_path))
        imported = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
        assert len(imported) == len(d['sub_meshes']), (name, 'sub-mesh count mismatch', len(imported), len(d['sub_meshes']))

        # Scale imported FBX x100 to stud space (just like r001_props.py verifies global_scale=0.01)
        scale100 = Matrix.Scale(100.0, 4)
        total_tris = 0
        shared_vc = bpy.data.materials.new('ReimportedVC')
        shared_vc.use_nodes = True
        bsdf = next(n for n in shared_vc.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        vcol = shared_vc.node_tree.nodes.new('ShaderNodeVertexColor')
        vcol.layer_name = 'Col'
        shared_vc.node_tree.links.new(vcol.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = 0.55

        for o in imported:
            assert len(o.data.materials) == 0, (name, o.name, 'exported FBX must have 0 materials')
            assert len(o.data.color_attributes) == 1 and o.data.color_attributes[0].name == 'Col', (name, o.name, 'missing Col')
            o.matrix_world = scale100 @ o.matrix_world
            o.data.calc_loop_triangles()
            total_tris += len(o.data.loop_triangles)
            # Attach pure vertex-color preview shader ONLY to visualize what is stored inside the FBX
            # (Neon/Transparency intentionally shown via raw vertex color or restored by child name)
            o.data.materials.append(shared_vc)

        bpy.context.view_layer.update()
        # Check reconstructed bounds vs original
        pts = [o.matrix_world @ v.co for o in imported for v in o.data.vertices]
        lo = Vector([min(p[i] for p in pts) for i in range(3)])
        hi = Vector([max(p[i] for p in pts) for i in range(3)])
        dims = [round(hi[i] - lo[i], 2) for i in range(3)]
        for i in range(3):
            assert abs(dims[i] - d['dimensions'][i]) < 0.08, (name, 'FBX dimension mismatch', dims, d['dimensions'])

        # Render raw re-imported FBX proof image (480x480) beside player
        cam_data = bpy.data.cameras.new('Cam')
        cam = bpy.data.objects.new('Cam', cam_data)
        scene.collection.objects.link(cam)
        enum(cam_data, 'type', 'ORTHO'); scene.camera = cam
        scene.render.engine = 'CYCLES'
        scene.cycles.samples = 12
        scene.cycles.use_denoising = True
        enum(scene.render, 'threads_mode', 'FIXED')
        scene.render.threads = 4
        scene.render.resolution_x = 420; scene.render.resolution_y = 420; scene.render.resolution_percentage = 100
        enum(scene.render.image_settings, 'file_format', 'PNG')
        world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
        bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
        bg.inputs['Color'].default_value = (0.48, 0.55, 0.63, 1)
        bg.inputs['Strength'].default_value = 0.75
        sun_d = bpy.data.lights.new('Sun', 'SUN'); sun_d.energy = 2.4; sun_d.angle = 0.25
        sun = bpy.data.objects.new('Sun', sun_d); scene.collection.objects.link(sun)
        sun.rotation_euler = (0.5, -0.4, -0.5)

        view = Vector((1, -1.6, 1.05)).normalized()
        right = Vector((-view.y, view.x, 0)).normalized()
        cam.rotation_euler = (-view).to_track_quat('-Z', 'Y').to_euler()
        center = (lo + hi) * 0.5
        plo, phi = bounds(player)
        gap = max(1.0, (hi - lo).length * 0.08)
        player.location += Vector((center.x - (plo.x + phi.x) / 2, center.y - (plo.y + phi.y) / 2, lo.z - plo.z))
        bpy.context.view_layer.update()
        p_corners = [Vector((x, y, z)) for x in (bounds(player)[0].x, bounds(player)[1].x)
                     for y in (bounds(player)[0].y, bounds(player)[1].y)
                     for z in (bounds(player)[0].z, bounds(player)[1].z)]
        m_corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
        shift = min(c.dot(right) for c in m_corners) - gap - max(c.dot(right) for c in p_corners)
        player.location += right * shift
        bpy.context.view_layer.update()
        p_corners = [Vector((x, y, z)) for x in (bounds(player)[0].x, bounds(player)[1].x)
                     for y in (bounds(player)[0].y, bounds(player)[1].y)
                     for z in (bounds(player)[0].z, bounds(player)[1].z)]
        all_pts = m_corners + p_corners
        mid = sum(all_pts, Vector()) / len(all_pts)
        up = view.cross(right).normalized()
        xs = [(p - mid).dot(right) for p in all_pts]
        ys = [(p - mid).dot(-up) for p in all_pts]
        cam_mid = mid + right * (max(xs) + min(xs)) / 2 - up * (max(ys) + min(ys)) / 2
        extent = max(max(xs) - min(xs), max(ys) - min(ys))
        cam.location = cam_mid + view * extent * 3
        cam_data.ortho_scale = extent * 1.15
        cam_data.clip_end = max(1000, extent * 10)

        gmesh = bpy.data.meshes.new('G')
        gmesh.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
        ground = bpy.data.objects.new('G', gmesh); scene.collection.objects.link(ground)
        ground.is_shadow_catcher = True
        ground.location = (mid.x, mid.y, lo.z); ground.scale = (extent * 4, extent * 4, 1)

        out_png = FBX_CHECK_DIR / f'{name}_fbx_reimport.png'
        scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)

        report.append({
            'name': name,
            'display_name': d['display_name'],
            'fbx_bytes': fbx_path.stat().st_size,
            'imported_meshes': [o.name for o in imported],
            'reimported_dims': dims,
            'reimported_tris': total_tris,
            'png': str(out_png),
        })
        print(f'FBX_VERIFIED {name}: meshes={[o.name for o in imported]} dims={dims} tris={total_tris} bytes={fbx_path.stat().st_size}', flush=True)

    (FBX_CHECK_DIR / 'verify_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    return report


def main():
    entries, rbxl_files = extract_from_rbxl()
    cfg = load_or_update_pack_config(entries)
    names_map = cfg['names']
    overrides = cfg.get('overrides', {})
    exclude = set(cfg.get('exclude', []))

    active_entries = [e for e in entries if e['source_key'] not in exclude]
    active_entries.sort(key=lambda e: names_map[e['source_key']])

    if SAMPLE:
        step_indices = sorted({round(i * (len(active_entries) - 1) / max(1, SAMPLE - 1)) for i in range(SAMPLE)})
        selected = [active_entries[i] for i in step_indices]
    elif PICK:
        pick_set = set(PICK)
        selected = [e for e in active_entries if names_map[e['source_key']] in pick_set or e['source_key'] in pick_set]
        if len(selected) != len(pick_set):
            found = {names_map[e['source_key']] for e in selected} | {e['source_key'] for e in selected}
            missing = sorted(pick_set - found)
            sys.exit(f'FAILED: unknown name(s) in --pick: {missing}')
    else:
        selected = active_entries

    shutil.rmtree(STAGE, ignore_errors=True)
    for p in (S_EXPORT, S_MODEL / 'previews'):
        p.mkdir(parents=True)

    # Load previous preview hash cache for incremental preview reuse
    old_hashes = json.loads(PREVIEW_HASH_CACHE.read_text(encoding='utf-8')) if PREVIEW_HASH_CACHE.exists() else {}
    new_hashes = dict(old_hashes)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.scale_length = 1
    enum(scene.unit_settings, 'system', 'NONE')

    ref = collection('Reference')
    with bpy.data.libraries.load(str(REFERENCE), link=False) as (src, dst):
        assert all(n in src.objects for n in ('player', 'stud'))
        dst.objects = ['player', 'stud']
    for o in dst.objects:
        ref.objects.link(o)
        o['exclude_from_export'] = True
        o.location.x = -12 if o.name == 'player' else -7
        o.location.y = -10
        lo, hi = bounds(o)
        o.location.z -= lo.z
    bpy.context.view_layer.update()
    assert abs(bpy.data.objects['player'].dimensions.z - 5.719) < 0.02

    # Exact D:/blender_models/scripts/roblox_export.py FBX settings (verified 1:1 stud scale in Studio & Asphalt)
    fbx_options = dict(
        use_selection=True, object_types={'MESH'}, global_scale=0.01,
        axis_forward='-Z', axis_up='Y', use_mesh_modifiers=False, use_triangles=True,
        mesh_smooth_type='OFF', bake_anim=False, add_leaf_bones=False,
        colors_type='SRGB', prioritize_active_color=True,
        path_mode='AUTO', embed_textures=False, use_custom_props=True,
    )

    mat_cache = {}
    zone_cols = {}
    assets = []

    def zone_sort_key(zname):
        m = re.match(r'^(\d+)\s*(.*)$', zname)
        return (int(m.group(1)), m.group(2)) if m else (9999, zname)

    # Create 20 zone Collections in numeric order (01 Grassland -> 20 Heavenly Realm)
    for zname in sorted({e['zone'] for e in selected}, key=zone_sort_key):
        zone_cols[zname] = collection(zname)

    for idx, e in enumerate(selected, 1):
        sk = e['source_key']
        name = names_map[sk]
        ov = overrides.get(sk, {})
        parts = e['parts']
        has_neon = any(p['mat'] == 'Neon' for p in parts)
        has_trans = any(bucket_transparency(p['tr']) > 0 for p in parts)

        category = ov.get('category') or classify_piece(e['piece'])
        auto_zh, auto_kws = translate_piece_zh(e['zone'], e['piece'], category, has_neon, has_trans)
        chinese = ov.get('display_name') or auto_zh
        keywords = ov.get('keywords') or auto_kws
        assert len(keywords) >= 3, (name, 'fewer than 3 keywords', keywords)

        mesh, sub_meshes_build = build_asset_mesh(name, parts, mat_cache)

        # Export _vc.fbx right at world origin (0, 0, 0) BEFORE laying out library.blend grid
        fbx_path = S_EXPORT / f'{name}_vc.fbx'
        sub_meta = export_vc_fbx(fbx_path, sub_meshes_build, fbx_options)

        o = bpy.data.objects.new(name, mesh)
        zone_cols[e['zone']].objects.link(o)
        lo, hi = bounds(o)
        asset_id = f'{PACK}/{name}'
        source_ref = f"{e['source_file']}#{e['zone']}/Pieces/{e['piece']}"
        o['asset_id'] = asset_id
        o['display_name_zh'] = chinese
        o['source_path'] = source_ref
        o['zone'] = e['zone']
        o['piece_order'] = e.get('piece_order', idx)
        o.asset_mark()
        o.asset_data.description = f"{chinese} | {e['zone']} | {category}"
        for tag in [e['zone'], category.split('/')[-1], chinese] + keywords:
            o.asset_data.tags.new(tag)

        tris = len(mesh.loop_triangles)
        assert tris <= 20000, (name, 'exceeds 20k tri limit', tris)

        data = {
            'asset_id': asset_id,
            'name': name,
            'display_name': chinese,
            'keywords': keywords,
            'category': category,
            'source': source_ref,
            'zone': e['zone'],
            'source_parts': len(parts),
            'content_sha256': e['content_sha256'],
            'dimensions': [round(v, 3) for v in (hi - lo)],
            'triangles': tris,
            'sub_meshes': sub_meta,
            'output': rel(EXPORT / fbx_path.name),
            'vc_note': '源素材为纯色 Roblox Part，颜色已烘焙进 sRGB 顶点色，无外部贴图；含 Neon 或半透明子网格的资产按子网格名（Neon / *_T50）在 Studio 恢复材质',
        }
        assets.append((o, data))
        if idx % 100 == 0 or idx == len(selected):
            print(f'BUILD {idx}/{len(selected)} {name} ({len(parts)}p -> {len(sub_meta)}m, {tris} tris)', flush=True)

    # Layout in library.blend by 20 themed zones (4-column x 5-row zone islands, preserving piece order within each zone)
    zone_list = sorted(zone_cols.keys(), key=zone_sort_key)
    zone_layouts = {}  # zname -> (width, depth, [(o, local_x, local_y)])
    for zname in zone_list:
        items = [(o, d) for o, d in assets if d['zone'] == zname]
        items.sort(key=lambda pair: (pair[0].get('piece_order', 0), pair[1]['name']))
        x = 0.0; y = 0.0; row_depth = 0.0; max_x = 0.0
        placed = []
        for o, d in items:
            lo, hi = bounds(o); w = hi.x - lo.x; depth = hi.y - lo.y
            if x > 0 and x + w > 280:
                x = 0.0; y += math.ceil(row_depth) + 10.0; row_depth = 0.0
            px = math.ceil(x - lo.x) + 0.5
            py = math.ceil(y - lo.y) + 0.5
            placed.append((o, px, py))
            x += math.ceil(w) + 8.0
            max_x = max(max_x, x)
            row_depth = max(row_depth, depth)
        zone_layouts[zname] = (max_x, y + math.ceil(row_depth), placed)

    grid_cols = 4 if len(zone_list) >= 4 else max(1, len(zone_list))
    zone_gap = 48.0
    # Compute column widths and row heights so every zone island sits cleanly aligned
    col_widths = [0.0] * grid_cols
    num_rows = math.ceil(len(zone_list) / grid_cols)
    row_heights = [0.0] * num_rows
    for zi, zname in enumerate(zone_list):
        r, c = divmod(zi, grid_cols)
        zw, zd, _ = zone_layouts[zname]
        col_widths[c] = max(col_widths[c], zw)
        row_heights[r] = max(row_heights[r], zd)

    col_offsets = [0.0] * grid_cols
    for c in range(1, grid_cols):
        col_offsets[c] = col_offsets[c - 1] + col_widths[c - 1] + zone_gap
    row_offsets = [0.0] * num_rows
    for r in range(1, num_rows):
        row_offsets[r] = row_offsets[r - 1] + row_heights[r - 1] + zone_gap

    for zi, zname in enumerate(zone_list):
        r, c = divmod(zi, grid_cols)
        ox, oy = col_offsets[c], row_offsets[r]
        for o, px, py in zone_layouts[zname][2]:
            o.location = (ox + px, oy + py, 0.0)
    bpy.context.view_layer.update()

    # Render 360x360 Cycles previews beside the 5.719-stud reference player (prefer OptiX GPU + OptiX denoiser)
    preview = collection('Preview_Setup')
    cam_data = bpy.data.cameras.new('PreviewCamera')
    cam = bpy.data.objects.new('PreviewCamera', cam_data); preview.objects.link(cam)
    enum(cam_data, 'type', 'ORTHO'); scene.camera = cam
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = SAMPLES_CYCLES
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2

    gpu_configured = False
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for dev_type in ('OPTIX', 'CUDA'):
            devs = prefs.get_devices_for_type(dev_type)
            gpu_devs = [d for d in devs if d.type == dev_type]
            if gpu_devs:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                for d in prefs.devices:
                    d.use = (d.type == dev_type)
                scene.cycles.device = 'GPU'
                if dev_type == 'OPTIX':
                    scene.cycles.denoiser = 'OPTIX'
                gpu_configured = True
                print(f'CYCLES_DEVICE GPU ({dev_type}: {[d.name for d in gpu_devs]})', flush=True)
                break
    except Exception as exc:
        print(f'CYCLES_DEVICE GPU init skipped ({exc}); using CPU', flush=True)
    if not gpu_configured:
        scene.cycles.device = 'CPU'
        enum(scene.render, 'threads_mode', 'AUTO')
        print('CYCLES_DEVICE CPU (AUTO threads)', flush=True)

    scene.render.resolution_x = 360; scene.render.resolution_y = 360; scene.render.resolution_percentage = 100
    enum(scene.render.image_settings, 'file_format', 'PNG')
    world = bpy.data.worlds.new('PreviewWorld'); scene.world = world; world.use_nodes = True
    background = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
    background.inputs['Color'].default_value = (0.48, 0.55, 0.63, 1)
    background.inputs['Strength'].default_value = 0.72
    sun_data = bpy.data.lights.new('PreviewSun', 'SUN'); sun_data.energy = 2.3; sun_data.angle = 0.25
    sun = bpy.data.objects.new('PreviewSun', sun_data); preview.objects.link(sun)
    sun.rotation_euler = (0.5, -0.4, -0.5)

    for o in scene.objects:
        if o.type == 'MESH':
            o.hide_render = True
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

    preview_cache_dir = WORK / 'preview_cache'
    preview_cache_dir.mkdir(parents=True, exist_ok=True)
    reused_count = 0
    for i, (o, data) in enumerate(assets, 1):
        path = S_MODEL / 'previews' / (o.name + '.png')
        pub_preview = MODEL / 'previews' / path.name
        cached_preview = preview_cache_dir / path.name
        reuse_src = None
        if REUSE_PREVIEWS and old_hashes.get(o.name) == data['content_sha256']:
            if pub_preview.exists():
                reuse_src = pub_preview
            elif cached_preview.exists():
                reuse_src = cached_preview
        if reuse_src is not None:
            shutil.copyfile(reuse_src, path)
            reused_count += 1
        else:
            o.hide_render = False; player.hide_render = False
            lo, hi = bounds(o); center = (lo + hi) / 2
            player.matrix_world = player_home
            bpy.context.view_layer.update()
            plo, phi = bounds(player)
            gap = max(1.0, (hi - lo).length * 0.08)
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
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            o.hide_render = True
            shutil.copyfile(path, cached_preview)
            new_hashes[o.name] = data['content_sha256']

        with bpy.context.temp_override(id=o):
            bpy.ops.ed.lib_id_load_custom_preview(filepath=str(path))
        data['preview'] = rel(MODEL / 'previews' / path.name)
        if i % 25 == 0 or i == len(assets):
            PREVIEW_HASH_CACHE.write_text(json.dumps(new_hashes, ensure_ascii=False, indent=2), encoding='utf-8')
            print(f'PREVIEW {i}/{len(assets)} {o.name} (reused={reused_count})', flush=True)

    player.matrix_world = player_home
    bpy.data.objects.remove(ground, do_unlink=True); bpy.data.meshes.remove(ground_mesh)
    for o in scene.objects:
        if o.type == 'MESH':
            o.hide_render = False
    preview.hide_viewport = True
    select([assets[0][0]])
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(S_MODEL / 'library.blend'), relative_remap=False)

    catalog = {
        'pack': PACK,
        'kind': 'model',
        'title': TITLE,
        'source': rel(SOURCE),
        'tool': rel(Path(__file__)),
        'usage': (
            f'FBX 按 roblox/model/{PACK}/readme.html 的默认设置导入 Studio（或直接用 Asphalt 上传），'
            f'纯 sRGB 顶点色无需贴图；含 Neon / 半透明子网格的模型可按子网格名（Neon、Plastic_T50 等）恢复材质。'
            f'也可在 Blender 中打开 resource/model/{PACK}/library.blend。'
        ),
        'blender': bpy.app.version_string,
        'reference': rel(REFERENCE),
        'master': rel(MODEL / 'library.blend'),
        'processing': {
            'scale': 1.0,
            'units': '1 Blender unit = 1 stud in library.blend; exported FBX uses global_scale=0.01, -Z forward, Y up (matching D:/blender_models/scripts/roblox_export.py)',
            'axis': '-Z forward, Y up (Roblox native)',
            'pivot': 'bottom-center of each model at (0, 0, 0)',
            'material': 'none in FBX: pure FLOAT_COLOR -> sRGB vertex colors (Col); multi-material/transparent pieces split into Body / Neon / Plastic_Txx sibling meshes',
        },
        'studio_import': {'scale_unit': 'Default (cm -> 1:1 stud via global_scale 0.01)', 'world_forward': 'Front', 'world_up': 'Top'},
        'assets': [d for _, d in assets],
    }
    S_CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding='utf-8')

    # Package index.html & readme.html
    cards = []
    for o, d in assets:
        img = 'previews/' + Path(d['preview']).name
        fbx = Path(os.path.relpath(EXPORT / Path(d['output']).name, MODEL)).as_posix()
        sub_desc = ' / '.join(f"{s['name']}({s['triangles']}面)" for s in d['sub_meshes'])
        search = html.escape(' '.join([d['display_name'], o.name, d['category'], d['zone']] + d['keywords']))
        cards.append(
            f'<article data-search="{search}"><img src="{img}" loading="lazy">'
            f'<h2>{html.escape(d["display_name"])}</h2>'
            f'<p>{o.name} · {d["category"]} · {html.escape(d["zone"])}</p>'
            f'<p>{html.escape("、".join(d["keywords"]))}</p>'
            f'<p>{d["source_parts"]} Parts → {len(d["sub_meshes"])} MeshPart · {d["triangles"]} triangles · '
            + ' × '.join(f'{v:.1f}' for v in d['dimensions']) + f'</p>'
            f'<p><small>{html.escape(sub_desc)}</small></p>'
            f'<a href="{fbx}">FBX（顶点色）</a><small>{d["asset_id"]}</small></article>'
        )
    readme = Path(os.path.relpath(EXPORT / 'readme.html', MODEL)).as_posix()
    page = (
        '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{html.escape(TITLE)}</title>'
        '<style>body{font:16px system-ui;background:#eef2ee;color:#233b32;margin:28px}header{max-width:1100px;margin:0 auto 24px}'
        'input{padding:12px;width:90%;max-width:600px}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:18px}'
        'article{background:white;padding:14px;border-radius:12px}img{width:100%;border-radius:8px}h2{font-size:18px;margin:8px 0 4px}'
        'p,small{overflow-wrap:anywhere;margin:4px 0}small{display:block;font-size:11px;color:#65766c}a{color:#14684c}</style>'
        f'<header><h1>{html.escape(TITLE)}</h1>'
        f'<p>{len(assets)} 件 · 来源 {rel(SOURCE)} · 纯 sRGB 顶点色（无贴图）· 底部中心归零 · 1:1 Stud 比例</p>'
        f'<p><a href="library.blend">打开模型库 blend</a> · <a href="{readme}">Roblox 导入说明</a></p>'
        '<input id="search" placeholder="搜索中文名、主题区、关键词、英文名或类别"></header><div class="grid">'
        + ''.join(cards)
        + '</div><script>document.getElementById("search").addEventListener("input",e=>{let q=e.target.value.toLowerCase();'
          'document.querySelectorAll("article").forEach(a=>a.hidden=!a.dataset.search.toLowerCase().includes(q))})</script></html>'
    )
    (S_MODEL / 'index.html').write_text(page, encoding='utf-8')

    readme_page = (
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{html.escape(TITLE)} · Roblox 导入说明</title>'
        '<style>body{margin:0;background:#f4f6f2;color:#18312e;font:16px/1.8 system-ui,"Microsoft YaHei",sans-serif}'
        'main{max-width:900px;margin:auto;padding:40px 30px}code{background:#edf2ed;padding:2px 5px;border-radius:4px}'
        'pre{background:#eef3ee;padding:14px 18px;border-radius:8px;overflow-x:auto}</style></head><body><main>'
        f'<h1>{html.escape(TITLE)} · Roblox 导入说明</h1>'
        f'<p>本目录含 {len(assets)} 个 <code>&lt;名字&gt;_vc.fbx</code>（本地生成，不提交 Git）。'
        '由原始多 Part 模型经 Blender 合并为平滑顶点色 MeshPart，导出参数与 <code>D:/blender_models/scripts/roblox_export.py</code> 完全一致'
        '（<code>global_scale=0.01</code>、<code>-Z</code> 前、<code>Y</code> 上、sRGB 顶点色 <code>Col</code>、无材质贴图）。</p>'
        '<h2>导入方法</h2><ol>'
        '<li><strong>Studio 3D Importer</strong>：使用默认导入设置，保持 <code>Ignore Vertex Colors</code> 关闭，即得 1:1 Stud 比例与原始顶点颜色。</li>'
        '<li><strong>Asphalt 上传</strong>：直接将 <code>*_vc.fbx</code> 复制到游戏工程 <code>core/res/assets/models/</code> 并运行 <code>asphalt sync cloud</code>，自动按 1:1 Stud 导入。</li>'
        '<li><strong>恢复发光 / 半透明子网格</strong>：单材质模型为单个 MeshPart；含 <code>Neon</code> 或半透明件的模型含 2–3 个子网格（<code>Body</code> / <code>Neon</code> / <code>Plastic_T50</code> 等），导入后可按子网格名自动还原材质：</li>'
        '</ol><pre>for _, d in model:GetDescendants() do\n'
        '    if d:IsA("MeshPart") then\n'
        '        if d.Name == "Neon" or string.sub(d.Name, 1, 5) == "Neon_" then\n'
        '            d.Material = Enum.Material.Neon\n'
        '        end\n'
        '        local pct = string.match(d.Name, "_T(%d+)$")\n'
        '        if pct then d.Transparency = tonumber(pct) / 100 end\n'
        '    end\n'
        'end</pre></main></body></html>'
    )
    (S_EXPORT / 'readme.html').write_text(readme_page, encoding='utf-8')

    # Stage completeness checks
    assets_meta = [d for _, d in assets]
    for d in assets_meta:
        assert (S_EXPORT / Path(d['output']).name).exists(), ('missing fbx', d['output'])
        assert (S_MODEL / 'previews' / Path(d['preview']).name).exists(), ('missing preview', d['preview'])
    assert (S_MODEL / 'library.blend').exists()
    assert len(list(S_EXPORT.glob('*_vc.fbx'))) == len(assets_meta)

    if VERIFY_FBX:
        verify_exported_fbx_files(assets_meta)

    if TRIAL:
        print(f'STAGE_ONLY {len(assets_meta)} assets -> {STAGE}', flush=True)
        return

    # Full publish
    PREVIEW_HASH_CACHE.write_text(json.dumps(new_hashes, ensure_ascii=False, indent=2), encoding='utf-8')
    sys.path.insert(0, str(ROOT / 'tools'))
    from publish import publish
    publish(dirs=[(S_EXPORT, EXPORT), (S_MODEL, MODEL)], files=[(S_CATALOG, CATALOG)])
    import runpy
    runpy.run_path(str(ROOT / 'tools/build_browse.py'))['build']()
    print(f'EXPORT_COMPLETE {len(assets_meta)} assets', flush=True)


if __name__ == '__main__':
    main()
