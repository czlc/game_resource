"""Blender background entry point for the Platformer 3 Chocolate pack (ithappy). See platformer_chocolate.html.

blender --background --factory-startup --python-exit-code 1 --python tools/model/parsers/platformer_chocolate.py [-- --stage-only]
Reads source/model/Platformer_3_Chocolate/Platformer 3 Chocolate - Low Poly 3D Models Pack unity2021.unitypackage: every
FBX under Meshes/ is one asset (145); scenes, prefabs (wrappers and animated variants), animations and scripts are left
out. Writes resource/model/platformer_chocolate/, roblox/model/platformer_chocolate/ and
catalog/platformer_chocolate.json, built in tools/work/platformer_chocolate/stage/ and published at once (tools/publish.py).
"""
import html, json, math, os, re, shutil, sys, tarfile
from pathlib import Path
import bpy, bmesh
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
REFERENCE = ROOT / 'tools/model/reference.blend'
SOURCE = ROOT / 'source/model/Platformer_3_Chocolate'
PACKAGE = SOURCE / 'Platformer 3 Chocolate - Low Poly 3D Models Pack unity2021.unitypackage'
MESHES = 'Assets/ithappy/Platformer_3_Chocolate/Meshes/'
PALETTE = 'Assets/ithappy/Platformer_3_Chocolate/Textures/Textures3.png'  # the palette all colour materials use
PACK = 'platformer_chocolate'
TITLE = 'Platformer 3 Chocolate - Low Poly 3D Models Pack'
MODEL = ROOT / 'resource/model' / PACK
# --reuse-previews: take the published previews instead of rendering them again (the models must be unchanged)
REUSE_PREVIEWS = '--reuse-previews' in sys.argv
EXPORT = ROOT / 'roblox/model' / PACK
CATALOG = ROOT / 'catalog' / f'{PACK}.json'
SCALE = 1.0  # the pack is built for platforming at stud scale beside the 5.719-stud player: a cupcake ~6.8 studs, the
            # air balloon ~15 studs (giant-sweets theme); same as the studs.blend import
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
 'Environment/chocolate_water_001.fbx': ('chocolate_water_001', '巧克力水面', 'Platformer/Terrain', ['水面', '巧克力', '液体', '河流', '甜品', '巧克力主题']),
 'Environment/ground_001.fbx': ('ground_001', '甜品地面平台 01', 'Platformer/Terrain', ['地面', '平台', '地块', '跑酷', '甜品', '巧克力主题']),
 'Environment/ground_002.fbx': ('ground_002', '甜品地面平台 02', 'Platformer/Terrain', ['地面', '平台', '地块', '跑酷', '甜品', '巧克力主题']),
 'Environment/ground_003.fbx': ('ground_003', '甜品地面平台 03', 'Platformer/Terrain', ['地面', '平台', '地块', '跑酷', '甜品', '巧克力主题']),
 'Environment/ground_004.fbx': ('ground_004', '甜品地面平台 04', 'Platformer/Terrain', ['地面', '平台', '地块', '跑酷', '甜品', '巧克力主题']),
 'Environment/ground_005.fbx': ('ground_005', '甜品地面平台 05', 'Platformer/Terrain', ['地面', '平台', '地块', '跑酷', '甜品', '巧克力主题']),
 'Environment/ground_006.fbx': ('ground_006', '甜品地面平台 06', 'Platformer/Terrain', ['地面', '平台', '地块', '跑酷', '甜品', '巧克力主题']),
 'Environment/ground_007.fbx': ('ground_007', '甜品地面平台 07', 'Platformer/Terrain', ['地面', '平台', '地块', '跑酷', '甜品', '巧克力主题']),
 'Environment/ground_008.fbx': ('ground_008', '甜品地面平台 08', 'Platformer/Terrain', ['地面', '平台', '地块', '跑酷', '甜品', '巧克力主题']),
 'Environment/ground_009.fbx': ('ground_009', '甜品地面平台 09', 'Platformer/Terrain', ['地面', '平台', '地块', '跑酷', '甜品', '巧克力主题']),
 'Environment/ground_010.fbx': ('ground_010', '甜品地面平台 10', 'Platformer/Terrain', ['地面', '平台', '地块', '跑酷', '甜品', '巧克力主题']),
 'Environment/ground_011.fbx': ('ground_011', '甜品地面平台 11', 'Platformer/Terrain', ['地面', '平台', '地块', '跑酷', '甜品', '巧克力主题']),
 'Environment/ground_012.fbx': ('ground_012', '甜品地面平台 12', 'Platformer/Terrain', ['地面', '平台', '地块', '跑酷', '甜品', '巧克力主题']),
 'Environment/sweet_water_001.fbx': ('sweet_water_001', '牛奶水面', 'Platformer/Terrain', ['水面', '牛奶', '液体', '河流', '甜品', '巧克力主题']),
 'Obstacles/obstacle_10_001.fbx': ('obstacle_10_001', '跑酷障碍 10', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_11_001.fbx': ('obstacle_11_001', '跑酷障碍 11-1', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_11_002.fbx': ('obstacle_11_002', '跑酷障碍 11-2', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_12_001.fbx': ('obstacle_12_001', '跑酷障碍 12', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_13_001.fbx': ('obstacle_13_001', '跑酷障碍 13-1', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_13_002.fbx': ('obstacle_13_002', '跑酷障碍 13-2', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_14_001.fbx': ('obstacle_14_001', '跑酷障碍 14-1', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_14_002.fbx': ('obstacle_14_002', '跑酷障碍 14-2', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_15_001.fbx': ('obstacle_15_001', '跑酷障碍 15-1', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_15_002.fbx': ('obstacle_15_002', '跑酷障碍 15-2', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_16_001.fbx': ('obstacle_16_001', '跑酷障碍 16-1', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_16_002.fbx': ('obstacle_16_002', '跑酷障碍 16-2', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_17_001.fbx': ('obstacle_17_001', '跑酷障碍 17-1', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_17_002.fbx': ('obstacle_17_002', '跑酷障碍 17-2', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_18_001.fbx': ('obstacle_18_001', '跑酷障碍 18', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_19_001.fbx': ('obstacle_19_001', '跑酷障碍 19-1', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_19_002.fbx': ('obstacle_19_002', '跑酷障碍 19-2', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_1_001.fbx': ('obstacle_1_001', '跑酷障碍 01-1', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_1_002.fbx': ('obstacle_1_002', '跑酷障碍 01-2', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_20_001.fbx': ('obstacle_20_001', '跑酷障碍 20', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_2_001.fbx': ('obstacle_2_001', '跑酷障碍 02-1', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_2_002.fbx': ('obstacle_2_002', '跑酷障碍 02-2', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_3_001.fbx': ('obstacle_3_001', '跑酷障碍 03-1', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_3_002.fbx': ('obstacle_3_002', '跑酷障碍 03-2', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_4_001.fbx': ('obstacle_4_001', '跑酷障碍 04', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_5_001.fbx': ('obstacle_5_001', '跑酷障碍 05', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_6_002.fbx': ('obstacle_6_002', '跑酷障碍 06-2', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_7_001.fbx': ('obstacle_7_001', '跑酷障碍 07-1', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_7_002.fbx': ('obstacle_7_002', '跑酷障碍 07-2', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_8_001.fbx': ('obstacle_8_001', '跑酷障碍 08-1', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_8_002.fbx': ('obstacle_8_002', '跑酷障碍 08-2', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Obstacles/obstacle_9_001.fbx': ('obstacle_9_001', '跑酷障碍 09', 'Platformer/Obstacle', ['障碍', '机关', '跑酷', '闯关', '甜品']),
 'Other/air_balloon_001.fbx': ('air_balloon_001', '热气球 01', 'Platformer/Prop', ['热气球', '气球', '飞行', '天空', '甜品', '巧克力主题']),
 'Other/air_balloon_002.fbx': ('air_balloon_002', '热气球 02', 'Platformer/Prop', ['热气球', '气球', '飞行', '天空', '甜品', '巧克力主题']),
 'Other/birthday_candle_001.fbx': ('birthday_candle_001', '生日蜡烛 01', 'Platformer/Prop', ['蜡烛', '生日', '派对', '装饰', '甜品', '巧克力主题']),
 'Other/birthday_candle_002.fbx': ('birthday_candle_002', '生日蜡烛 02', 'Platformer/Prop', ['蜡烛', '生日', '派对', '装饰', '甜品', '巧克力主题']),
 'Other/birthday_candle_003.fbx': ('birthday_candle_003', '生日蜡烛 03', 'Platformer/Prop', ['蜡烛', '生日', '派对', '装饰', '甜品', '巧克力主题']),
 'Other/birthday_candle_004.fbx': ('birthday_candle_004', '生日蜡烛 04', 'Platformer/Prop', ['蜡烛', '生日', '派对', '装饰', '甜品', '巧克力主题']),
 'Other/birthday_candle_005.fbx': ('birthday_candle_005', '生日蜡烛 05', 'Platformer/Prop', ['蜡烛', '生日', '派对', '装饰', '甜品', '巧克力主题']),
 'Other/birthday_candle_006.fbx': ('birthday_candle_006', '生日蜡烛 06', 'Platformer/Prop', ['蜡烛', '生日', '派对', '装饰', '甜品', '巧克力主题']),
 'Other/birthday_candle_007.fbx': ('birthday_candle_007', '生日蜡烛 07', 'Platformer/Prop', ['蜡烛', '生日', '派对', '装饰', '甜品', '巧克力主题']),
 'Other/birthday_candle_008.fbx': ('birthday_candle_008', '生日蜡烛 08', 'Platformer/Prop', ['蜡烛', '生日', '派对', '装饰', '甜品', '巧克力主题']),
 'Other/birthday_candle_009.fbx': ('birthday_candle_009', '生日蜡烛 09', 'Platformer/Prop', ['蜡烛', '生日', '派对', '装饰', '甜品', '巧克力主题']),
 'Other/birthday_candle_010.fbx': ('birthday_candle_010', '生日蜡烛 10', 'Platformer/Prop', ['蜡烛', '生日', '派对', '装饰', '甜品', '巧克力主题']),
 'Other/cannon_001.fbx': ('cannon_001', '大炮 01', 'Platformer/Prop', ['大炮', '炮台', '发射', '机关', '甜品', '巧克力主题']),
 'Other/cannon_002.fbx': ('cannon_002', '大炮 02', 'Platformer/Prop', ['大炮', '炮台', '发射', '机关', '甜品', '巧克力主题']),
 'Other/cup_001.fbx': ('cup_001', '杯子 01', 'Platformer/Prop', ['杯子', '茶杯', '餐具', '装饰', '甜品', '巧克力主题']),
 'Other/cup_002.fbx': ('cup_002', '杯子 02', 'Platformer/Prop', ['杯子', '茶杯', '餐具', '装饰', '甜品', '巧克力主题']),
 'Other/cup_003.fbx': ('cup_003', '杯子 03', 'Platformer/Prop', ['杯子', '茶杯', '餐具', '装饰', '甜品', '巧克力主题']),
 'Other/cup_004.fbx': ('cup_004', '杯子 04', 'Platformer/Prop', ['杯子', '茶杯', '餐具', '装饰', '甜品', '巧克力主题']),
 'Other/cup_platform_001.fbx': ('cup_platform_001', '杯子平台', 'Platformer/Prop', ['杯子', '平台', '跑酷', '跳台', '甜品', '巧克力主题']),
 'Other/drone_001.fbx': ('drone_001', '无人机', 'Platformer/Prop', ['无人机', '飞行器', '科技', '机关', '甜品', '巧克力主题']),
 'Other/drone_propeller_001.fbx': ('drone_propeller_001', '无人机螺旋桨', 'Platformer/Prop', ['无人机', '螺旋桨', '零件', '旋转', '甜品', '巧克力主题']),
 'Other/drone_sign_001.fbx': ('drone_sign_001', '无人机标牌 01', 'Platformer/Prop', ['无人机', '标牌', '指示牌', '路牌', '甜品', '巧克力主题']),
 'Other/drone_sign_002.fbx': ('drone_sign_002', '无人机标牌 02', 'Platformer/Prop', ['无人机', '标牌', '指示牌', '路牌', '甜品', '巧克力主题']),
 'Other/drone_sign_003.fbx': ('drone_sign_003', '无人机标牌 03', 'Platformer/Prop', ['无人机', '标牌', '指示牌', '路牌', '甜品', '巧克力主题']),
 'Other/drone_sign_004.fbx': ('drone_sign_004', '无人机标牌 04', 'Platformer/Prop', ['无人机', '标牌', '指示牌', '路牌', '甜品', '巧克力主题']),
 'Other/fork_001.fbx': ('fork_001', '叉子', 'Platformer/Prop', ['叉子', '餐具', '巨大', '装饰', '甜品', '巧克力主题']),
 'Props/apple_001.fbx': ('apple_001', '苹果', 'Platformer/Pickup', ['苹果', '水果', '收集物', '道具', '甜品', '巧克力主题']),
 'Props/berries_001.fbx': ('berries_001', '浆果', 'Platformer/Pickup', ['浆果', '水果', '收集物', '道具', '甜品', '巧克力主题']),
 'Props/bomb_001.fbx': ('bomb_001', '炸弹', 'Platformer/Pickup', ['炸弹', '爆炸', '危险', '道具', '甜品', '巧克力主题']),
 'Props/checkpoint_002.fbx': ('checkpoint_002', '检查点 02', 'Platformer/Pickup', ['检查点', '存档点', '跑酷', '关卡', '甜品', '巧克力主题']),
 'Props/checkpoint_003.fbx': ('checkpoint_003', '检查点 03', 'Platformer/Pickup', ['检查点', '存档点', '跑酷', '关卡', '甜品', '巧克力主题']),
 'Props/chocolate_bomb_001.fbx': ('chocolate_bomb_001', '巧克力炸弹', 'Platformer/Pickup', ['炸弹', '巧克力', '爆炸', '道具', '甜品', '巧克力主题']),
 'Props/coin_001.fbx': ('coin_001', '金币', 'Platformer/Pickup', ['金币', '硬币', '收集物', '奖励', '甜品', '巧克力主题']),
 'Props/dynamite_001.fbx': ('dynamite_001', '炸药 01', 'Platformer/Pickup', ['炸药', '雷管', '爆炸', '危险', '甜品', '巧克力主题']),
 'Props/dynamite_002.fbx': ('dynamite_002', '炸药 02', 'Platformer/Pickup', ['炸药', '雷管', '爆炸', '危险', '甜品', '巧克力主题']),
 'Props/finish_001.fbx': ('finish_001', '终点', 'Platformer/Pickup', ['终点', '终点线', '关卡', '跑酷', '甜品', '巧克力主题']),
 'Props/flag_001.fbx': ('flag_001', '旗子', 'Platformer/Pickup', ['旗子', '旗帜', '标记', '关卡', '甜品', '巧克力主题']),
 'Props/key_001.fbx': ('key_001', '钥匙 01', 'Platformer/Pickup', ['钥匙', '收集物', '开锁', '道具', '甜品', '巧克力主题']),
 'Props/key_002.fbx': ('key_002', '钥匙 02', 'Platformer/Pickup', ['钥匙', '收集物', '开锁', '道具', '甜品', '巧克力主题']),
 'Props/leaderboard_001.fbx': ('leaderboard_001', '排行榜', 'Platformer/Pickup', ['排行榜', '计分板', '榜单', '展示牌', '甜品', '巧克力主题']),
 'Props/ring_001.fbx': ('ring_001', '圆环', 'Platformer/Pickup', ['圆环', '穿越', '收集物', '跑酷', '甜品', '巧克力主题']),
 'Props/star_002.fbx': ('star_002', '星星', 'Platformer/Pickup', ['星星', '收集物', '奖励', '道具', '甜品', '巧克力主题']),
 'Sweets/cake_001.fbx': ('cake_001', '蛋糕', 'Platformer/Sweet', ['蛋糕', '甜点', '糕点']),
 'Sweets/candy_001.fbx': ('candy_001', '糖果 01', 'Platformer/Sweet', ['糖果', '糖', '甜点']),
 'Sweets/candy_002.fbx': ('candy_002', '糖果 02', 'Platformer/Sweet', ['糖果', '糖', '甜点']),
 'Sweets/candy_003.fbx': ('candy_003', '糖果 03', 'Platformer/Sweet', ['糖果', '糖', '甜点']),
 'Sweets/candy_004.fbx': ('candy_004', '糖果 04', 'Platformer/Sweet', ['糖果', '糖', '甜点']),
 'Sweets/candy_005.fbx': ('candy_005', '糖果 05', 'Platformer/Sweet', ['糖果', '糖', '甜点']),
 'Sweets/candy_006.fbx': ('candy_006', '糖果 06', 'Platformer/Sweet', ['糖果', '糖', '甜点']),
 'Sweets/candy_007.fbx': ('candy_007', '糖果 07', 'Platformer/Sweet', ['糖果', '糖', '甜点']),
 'Sweets/candy_008.fbx': ('candy_008', '糖果 08', 'Platformer/Sweet', ['糖果', '糖', '甜点']),
 'Sweets/chocolate_001.fbx': ('chocolate_001', '巧克力 01', 'Platformer/Sweet', ['巧克力', '甜点', '糖果']),
 'Sweets/chocolate_002.fbx': ('chocolate_002', '巧克力 02', 'Platformer/Sweet', ['巧克力', '甜点', '糖果']),
 'Sweets/chocolate_003.fbx': ('chocolate_003', '巧克力 03', 'Platformer/Sweet', ['巧克力', '甜点', '糖果']),
 'Sweets/chocolate_004.fbx': ('chocolate_004', '巧克力 04', 'Platformer/Sweet', ['巧克力', '甜点', '糖果']),
 'Sweets/chocolate_bridge_001.fbx': ('chocolate_bridge_001', '巧克力桥 01', 'Platformer/Sweet', ['巧克力', '桥', '平台', '跑酷', '甜品', '巧克力主题']),
 'Sweets/chocolate_bridge_002.fbx': ('chocolate_bridge_002', '巧克力桥 02', 'Platformer/Sweet', ['巧克力', '桥', '平台', '跑酷', '甜品', '巧克力主题']),
 'Sweets/chocolate_bridge_003.fbx': ('chocolate_bridge_003', '巧克力桥 03', 'Platformer/Sweet', ['巧克力', '桥', '平台', '跑酷', '甜品', '巧克力主题']),
 'Sweets/chocolate_bridge_004.fbx': ('chocolate_bridge_004', '巧克力桥 04', 'Platformer/Sweet', ['巧克力', '桥', '平台', '跑酷', '甜品', '巧克力主题']),
 'Sweets/chocolate_plate_001.fbx': ('chocolate_plate_001', '巧克力板', 'Platformer/Sweet', ['巧克力', '平台', '板子', '跑酷', '甜品', '巧克力主题']),
 'Sweets/cookie_001.fbx': ('cookie_001', '饼干 01', 'Platformer/Sweet', ['饼干', '曲奇', '甜点']),
 'Sweets/cookie_002.fbx': ('cookie_002', '饼干 02', 'Platformer/Sweet', ['饼干', '曲奇', '甜点']),
 'Sweets/cookie_003.fbx': ('cookie_003', '饼干 03', 'Platformer/Sweet', ['饼干', '曲奇', '甜点']),
 'Sweets/cookie_004.fbx': ('cookie_004', '饼干 04', 'Platformer/Sweet', ['饼干', '曲奇', '甜点']),
 'Sweets/cookie_005.fbx': ('cookie_005', '饼干 05', 'Platformer/Sweet', ['饼干', '曲奇', '甜点']),
 'Sweets/cookie_007.fbx': ('cookie_007', '饼干 07', 'Platformer/Sweet', ['饼干', '曲奇', '甜点']),
 'Sweets/cookie_008.fbx': ('cookie_008', '饼干 08', 'Platformer/Sweet', ['饼干', '曲奇', '甜点']),
 'Sweets/cookie_star_001.fbx': ('cookie_star_001', '星形饼干', 'Platformer/Sweet', ['饼干', '曲奇', '星星', '甜点']),
 'Sweets/cupcake_001.fbx': ('cupcake_001', '纸杯蛋糕 01', 'Platformer/Sweet', ['纸杯蛋糕', '蛋糕', '甜点']),
 'Sweets/cupcake_002.fbx': ('cupcake_002', '纸杯蛋糕 02', 'Platformer/Sweet', ['纸杯蛋糕', '蛋糕', '甜点']),
 'Sweets/cupcake_003.fbx': ('cupcake_003', '纸杯蛋糕 03', 'Platformer/Sweet', ['纸杯蛋糕', '蛋糕', '甜点']),
 'Sweets/cupcake_004.fbx': ('cupcake_004', '纸杯蛋糕 04', 'Platformer/Sweet', ['纸杯蛋糕', '蛋糕', '甜点']),
 'Sweets/cupcake_005.fbx': ('cupcake_005', '纸杯蛋糕 05', 'Platformer/Sweet', ['纸杯蛋糕', '蛋糕', '甜点']),
 'Sweets/cupcake_006.fbx': ('cupcake_006', '纸杯蛋糕 06', 'Platformer/Sweet', ['纸杯蛋糕', '蛋糕', '甜点']),
 'Sweets/donut_001.fbx': ('donut_001', '甜甜圈 01', 'Platformer/Sweet', ['甜甜圈', '面包圈', '甜点']),
 'Sweets/donut_002.fbx': ('donut_002', '甜甜圈 02', 'Platformer/Sweet', ['甜甜圈', '面包圈', '甜点']),
 'Sweets/donut_003.fbx': ('donut_003', '甜甜圈 03', 'Platformer/Sweet', ['甜甜圈', '面包圈', '甜点']),
 'Sweets/donut_004.fbx': ('donut_004', '甜甜圈 04', 'Platformer/Sweet', ['甜甜圈', '面包圈', '甜点']),
 'Sweets/donut_005.fbx': ('donut_005', '甜甜圈 05', 'Platformer/Sweet', ['甜甜圈', '面包圈', '甜点']),
 'Sweets/donut_006.fbx': ('donut_006', '甜甜圈 06', 'Platformer/Sweet', ['甜甜圈', '面包圈', '甜点']),
 'Sweets/donut_007.fbx': ('donut_007', '甜甜圈 07', 'Platformer/Sweet', ['甜甜圈', '面包圈', '甜点']),
 'Sweets/donut_008.fbx': ('donut_008', '甜甜圈 08', 'Platformer/Sweet', ['甜甜圈', '面包圈', '甜点']),
 'Sweets/donut_009.fbx': ('donut_009', '甜甜圈 09', 'Platformer/Sweet', ['甜甜圈', '面包圈', '甜点']),
 'Sweets/ice_cream_001.fbx': ('ice_cream_001', '冰淇淋', 'Platformer/Sweet', ['冰淇淋', '雪糕', '甜点']),
 'Sweets/ice_cream_cone_001.fbx': ('ice_cream_cone_001', '甜筒', 'Platformer/Sweet', ['甜筒', '冰淇淋', '甜点']),
 'Sweets/macaron_001.fbx': ('macaron_001', '马卡龙 01', 'Platformer/Sweet', ['马卡龙', '甜点', '糕点']),
 'Sweets/macaron_002.fbx': ('macaron_002', '马卡龙 02', 'Platformer/Sweet', ['马卡龙', '甜点', '糕点']),
 'Sweets/macaron_003.fbx': ('macaron_003', '马卡龙 03', 'Platformer/Sweet', ['马卡龙', '甜点', '糕点']),
 'Sweets/macaron_004.fbx': ('macaron_004', '马卡龙 04', 'Platformer/Sweet', ['马卡龙', '甜点', '糕点']),
 'Sweets/macaron_005.fbx': ('macaron_005', '马卡龙 05', 'Platformer/Sweet', ['马卡龙', '甜点', '糕点']),
 'Sweets/macaron_006.fbx': ('macaron_006', '马卡龙 06', 'Platformer/Sweet', ['马卡龙', '甜点', '糕点']),
 'Sweets/marshmallow_001.fbx': ('marshmallow_001', '棉花糖 01', 'Platformer/Sweet', ['棉花糖', '糖果', '甜点']),
 'Sweets/marshmallow_002.fbx': ('marshmallow_002', '棉花糖 02', 'Platformer/Sweet', ['棉花糖', '糖果', '甜点']),
 'Sweets/marshmallow_003.fbx': ('marshmallow_003', '棉花糖 03', 'Platformer/Sweet', ['棉花糖', '糖果', '甜点']),
 'Sweets/marshmallow_004.fbx': ('marshmallow_004', '棉花糖 04', 'Platformer/Sweet', ['棉花糖', '糖果', '甜点']),
 'Sweets/marshmallow_005.fbx': ('marshmallow_005', '棉花糖 05', 'Platformer/Sweet', ['棉花糖', '糖果', '甜点']),
 'Sweets/marshmallow_006.fbx': ('marshmallow_006', '棉花糖 06', 'Platformer/Sweet', ['棉花糖', '糖果', '甜点']),
 'Sweets/pie_001.fbx': ('pie_001', '派', 'Platformer/Sweet', ['派', '馅饼', '甜点', '糕点']),
 'Sweets/waffle_001.fbx': ('waffle_001', '华夫饼', 'Platformer/Sweet', ['华夫饼', '松饼', '甜点']),
}
assert len({n[0] for n in names.values()}) == len(names), 'Duplicate names'
assert all(len(n[3]) >= 3 for n in names.values()), 'At least 3 keywords per asset'



def wanted(path):
    return path == PALETTE or path.startswith(MESHES) and path.lower().endswith('.fbx')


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
# The source materials collapse into a few shared ones on the palette; the shader-graph water surfaces become plain
# milk and chocolate colours (their motion has to be redone in Roblox).
shared = {'color': palette_material(raw / PALETTE, 'chocolate_palette', material='ChocolateColor', roughness=.78),
          'metal': palette_material(raw / PALETTE, 'chocolate_palette', material='ChocolateMetal', metallic=.58, roughness=.42),
          'emission': palette_material(raw / PALETTE, 'chocolate_palette', material='ChocolateEmission', roughness=.65, emission=.35),
          'glass': palette_material(raw / PALETTE, 'chocolate_palette', material='ChocolateGlass', roughness=.25, alpha=.38)}
for role, rgb in [('sweet_water', (.25, .78, .92)), ('chocolate_water', (.42, .17, .035))]:
    m = bpy.data.materials.new(role.replace('_', ' ').title().replace(' ', ''))
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (*rgb, 1)
    bsdf.inputs['Roughness'].default_value = .3
    shared[role] = m


def role(material, key):
    n = re.sub(r'\.\d{3}$', '', material.name if material else '').lower()
    if 'water' in n:
        return 'chocolate_water' if 'chocolate_water' in key else 'sweet_water'
    return next((r for w, r in [('metal', 'metal'), ('emission', 'emission'), ('glass', 'glass')] if w in n), 'color')


for key in sorted(names):
    parts = import_fbx(raw / (MESHES + key))
    for o in parts:
        o.matrix_world = conversion @ o.matrix_world
        colour_uv(o, 'UVMap')
    select(parts)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if len(parts) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    targets = [shared[role(slot.material, key)] for slot in o.material_slots] or [shared['color']]
    unique = list(dict.fromkeys(targets))
    index = [unique.index(t) for t in targets]
    for poly in o.data.polygons:
        poly.material_index = index[poly.material_index] if poly.material_index < len(index) else 0
    o.data.materials.clear()
    for m in unique:
        o.data.materials.append(m)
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
           'processing': {'scale': SCALE, 'units': 'whole pack x1: already at stud scale, cupcake ~6.8 studs, balloon ~15 studs', 'axis': 'FBX import to Z-up',
                          'pivot': 'bottom 1% support-band center', 'material': 'Textures3.png palette (Closest) shared by colour/metal/emission/glass materials; water surfaces plain milk and chocolate colours'},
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
page = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>巧克力跑酷（Platformer 3 Chocolate）素材库</title>'
        '<style>body{font:16px system-ui;background:#eef2ee;color:#233b32;margin:28px}header{max-width:1000px;margin:0 auto 30px}input{padding:12px;width:90%;max-width:600px}'
        '.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:20px}article{background:white;padding:15px;border-radius:12px}img{width:100%;border-radius:8px}'
        'h2{font-size:20px}p,small{overflow-wrap:anywhere}small{display:block;font-size:11px;color:#65766c;margin-top:12px}a{color:#14684c}</style>'
        f'<header><h1>巧克力跑酷（Platformer 3 Chocolate）素材库</h1><p>{len(assets)} 件 · 来源 巧克力跑酷（Platformer 3 Chocolate）（Unity 包） · 每个 FBX 在自身落脚原点 · 模型库包含人物与单位方块</p>'
        '<p>尺寸顺序：Blender X / Y / Z，按项目 stud 比例（整包 1 倍，源文件已是 stud 比例：纸杯蛋糕约 6.8 stud，热气球约 15 stud）。预览按单件自动取景，不代表相同缩放。导入时 Scale Unit 选择 Stud。</p>'
        f'<p><a href="library.blend">打开模型库 blend</a> · <a href="{readme}">Roblox 导入说明</a></p>'
        '<input id="search" placeholder="搜索中文名、关键词、英文名或类别"></header><div class="grid">' + ''.join(cards) +
        '</div><script>document.getElementById("search").addEventListener("input",e=>{let q=e.target.value.toLowerCase();'
        'document.querySelectorAll("article").forEach(a=>a.hidden=!a.dataset.search.toLowerCase().includes(q))})</script></html>')
(S_MODEL / 'index.html').write_text(page, encoding='utf-8')

tex_items = ''.join(f'<li><code>{t}</code></li>' for t in textures.values())
readme_page = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
               '<title>巧克力跑酷（Platformer 3 Chocolate） · Roblox 导入说明</title><style>body{margin:0;background:#f4f6f2;color:#18312e;font:16px/1.8 system-ui,"Microsoft YaHei",sans-serif}'
               'main{max-width:900px;margin:auto;padding:40px 30px}code{background:#edf2ed;padding:2px 5px;border-radius:4px}</style></head><body><main>'
               f'<h1>巧克力跑酷（Platformer 3 Chocolate） · Roblox 导入说明</h1><p>本目录含 {len(assets)} 个 FBX（每件一个，位于自身落脚原点）和调色板贴图。资产清单见 <code>catalog/{PACK}.json</code>，预览见 <code>resource/model/{PACK}/index.html</code>。</p>'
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
