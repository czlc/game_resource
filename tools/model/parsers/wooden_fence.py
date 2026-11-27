"""Blender background entry point for the wooden fence kit (source/model/栅栏). See wooden_fence.html.

blender --background --factory-startup --python-exit-code 1 --python tools/model/parsers/wooden_fence.py [-- --stage-only | --sample N | --pick name,name | --reuse-previews]
Reads source/model/栅栏/Wooden.blend (102 objects, one per asset: fences, gates, posts, rails and small parts, sharing one
hand-painted wood atlas texture/03617c0fe7b1420a9976d5345185ad84.jpg; the empty named after the shop is skipped) and
writes resource/model/wooden_fence/, roblox/model/wooden_fence/ and catalog/wooden_fence.json, built in
tools/work/wooden_fence/stage/ and published at once (tools/publish.py). --stage-only, --sample and --pick build the
stage only (a trial), --sample N on N assets spread through the pack, --pick on the named ones.
"""
import html, json, math, os, re, shutil, sys
from pathlib import Path
import bpy, bmesh
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
REFERENCE = ROOT / 'tools/model/reference.blend'
SOURCE = ROOT / 'source/model/栅栏'
BLEND = SOURCE / 'Wooden.blend'
TEXTURE = SOURCE / 'texture/03617c0fe7b1420a9976d5345185ad84.jpg'  # the blend links it as //texture\\<same name>
PACK = 'wooden_fence'
TITLE = 'Wooden Fence Kit'
MODEL = ROOT / 'resource/model' / PACK
# --reuse-previews: take the published previews instead of rendering them again (the models must be unchanged)
REUSE_PREVIEWS = '--reuse-previews' in sys.argv
EXPORT = ROOT / 'roblox/model' / PACK
CATALOG = ROOT / 'catalog' / f'{PACK}.json'
SCALE = 0.45  # one scale for the whole pack (source units are not metres): an ordinary fence (7.5 units) comes out
             # ~3.4 studs, waist-high on the 5.719-stud player, the tall gate arches ~9 studs
STAGE_ONLY = '--stage-only' in sys.argv
SAMPLE = int(sys.argv[sys.argv.index('--sample') + 1]) if '--sample' in sys.argv else 0
PICK = sys.argv[sys.argv.index('--pick') + 1].split(',') if '--pick' in sys.argv else []
TRIAL = STAGE_ONLY or SAMPLE or PICK  # build the stage only, publish nothing
STAGE = ROOT / 'tools/work' / PACK / 'stage'
S_MODEL, S_EXPORT, S_CATALOG = STAGE / 'resource', STAGE / 'roblox', STAGE / 'catalog.json'
shutil.rmtree(STAGE, ignore_errors=True)
for p in [S_EXPORT, S_MODEL / 'previews']:
    p.mkdir(parents=True)

# Source object -> (name, Chinese name, category, keywords). Names never change once published.
names = {
 '001_0_1': ('pointed_001', '尖头木栅栏 01', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '尖头', '尖桩']),
 '002_0_2': ('pointed_002', '尖头木栅栏 02', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '尖头', '尖桩']),
 '003_0_3': ('pointed_003', '尖头木栅栏 03', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '尖头', '尖桩']),
 '004_0_4': ('pointed_004', '尖头木栅栏 04', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '尖头', '尖桩']),
 '005_0_5': ('rail_fence_001', '横杆木栅栏 01', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '006_0_6': ('rail_fence_002', '横杆木栅栏 02', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '007_0_7': ('rail_fence_003', '横杆木栅栏 03', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '008_0_8': ('rail_fence_004', '横杆木栅栏 04', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '009_0_9': ('rail_fence_005', '横杆木栅栏 05', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '010_0_10': ('plank_wall_001', '木板墙 01', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '木板', '围墙']),
 '011_0_11': ('rail_fence_006', '横杆木栅栏 06', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '012_0_12': ('rail_fence_007', '横杆木栅栏 07', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '013_0_13': ('rail_fence_008', '横杆木栅栏 08', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '014_0_14': ('rail_fence_009', '横杆木栅栏 09', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '015_0_15': ('rail_fence_010', '横杆木栅栏 10', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '016_0_16': ('rail_fence_011', '横杆木栅栏 11', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '017_0_17': ('rail_fence_012', '横杆木栅栏 12', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '018_0_18': ('rail_fence_013', '横杆木栅栏 13', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '019_0_19': ('rail_fence_014', '横杆木栅栏 14', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '020_0_20': ('rail_fence_015', '横杆木栅栏 15', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '021_0_21': ('rail_fence_016', '横杆木栅栏 16', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '022_0_22': ('rail_fence_017', '横杆木栅栏 17', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '023_0_23': ('rail_fence_018', '横杆木栅栏 18', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '024_0_24': ('rail_fence_019', '横杆木栅栏 19', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '025_0_25': ('rail_fence_020', '横杆木栅栏 20', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '026_0_26': ('pointed_005', '尖头木栅栏 05', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '尖头', '尖桩']),
 '027_0_27': ('rail_fence_021', '横杆木栅栏 21', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '028_0_28': ('rail_fence_022', '横杆木栅栏 22', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '029_0_29': ('gate_001', '木门 01', 'Prop/Fence', ['木门', '大门', '栅栏门', '院门', '木头']),
 '030_0_30': ('gate_002', '木门 02', 'Prop/Fence', ['木门', '大门', '栅栏门', '院门', '木头']),
 '031_0_31': ('gate_003', '木门 03', 'Prop/Fence', ['木门', '大门', '栅栏门', '院门', '木头']),
 '032_0_32': ('gate_004', '木门 04', 'Prop/Fence', ['木门', '大门', '栅栏门', '院门', '木头']),
 '033_0_33': ('gate_005', '木门 05', 'Prop/Fence', ['木门', '大门', '栅栏门', '院门', '木头']),
 '034_0_34': ('gate_006', '木门 06', 'Prop/Fence', ['木门', '大门', '栅栏门', '院门', '木头']),
 '035_0_35': ('pointed_006', '尖头木栅栏 06', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '尖头', '尖桩']),
 '036_0_36': ('pointed_007', '尖头木栅栏 07', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '尖头', '尖桩']),
 '037_0_37': ('rail_fence_023', '横杆木栅栏 23', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '038_0_38': ('rail_fence_024', '横杆木栅栏 24', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '039_0_39': ('pointed_008', '尖头木栅栏 08', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '尖头', '尖桩']),
 '040_0_40': ('pointed_009', '尖头木栅栏 09', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '尖头', '尖桩']),
 '041_0_41': ('post_001', '木桩 01', 'Prop/Fence', ['木桩', '柱子', '栅栏柱', '木头']),
 '042_0_42': ('spike_barrier_001', '拒马 01', 'Prop/Fence', ['拒马', '路障', '防御', '尖桩', '木头']),
 '043_0_43': ('spike_barrier_002', '拒马 02', 'Prop/Fence', ['拒马', '路障', '防御', '尖桩', '木头']),
 '044_0_44': ('pointed_010', '尖头木栅栏 10', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '尖头', '尖桩']),
 '045_0_45': ('rail_fence_025', '横杆木栅栏 25', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '046_0_46': ('rail_fence_026', '横杆木栅栏 26', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '047_0_47': ('rail_fence_027', '横杆木栅栏 27', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '048_0_48': ('rail_fence_028', '横杆木栅栏 28', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '049_0_49': ('rail_fence_029', '横杆木栅栏 29', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '050_0_50': ('rail_fence_030', '横杆木栅栏 30', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '051_0_51': ('pointed_011', '尖头木栅栏 11', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '尖头', '尖桩']),
 '052_0_52': ('pointed_012', '尖头木栅栏 12', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '尖头', '尖桩']),
 '053_0_53': ('pointed_013', '尖头木栅栏 13', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '尖头', '尖桩']),
 '054_0_54': ('palisade_001', '尖木桩墙 01', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '尖桩', '木桩墙', '防御']),
 '055_0_55': ('pointed_014', '尖头木栅栏 14', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '尖头', '尖桩']),
 '056_0_56': ('pointed_015', '尖头木栅栏 15', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '尖头', '尖桩']),
 '057_0_57': ('pointed_016', '尖头木栅栏 16', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '尖头', '尖桩']),
 '058_0_58': ('rail_fence_031', '横杆木栅栏 31', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '059_0_59': ('rail_fence_032', '横杆木栅栏 32', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '060_0_60': ('rail_fence_033', '横杆木栅栏 33', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '061_0_61': ('rail_fence_034', '横杆木栅栏 34', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '062_0_62': ('rail_fence_035', '横杆木栅栏 35', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '063_0_63': ('rail_fence_036', '横杆木栅栏 36', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '064_0_64': ('rail_fence_037', '横杆木栅栏 37', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '065_0_65': ('rail_fence_038', '横杆木栅栏 38', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '066_0_66': ('rail_fence_039', '横杆木栅栏 39', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '067_0_67': ('rail_fence_040', '横杆木栅栏 40', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '068_0_68': ('plank_wall_002', '木板墙 02', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '木板', '围墙']),
 '069_0_69': ('rail_fence_041', '横杆木栅栏 41', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '070_0_70': ('rail_fence_042', '横杆木栅栏 42', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '071_0_71': ('rail_fence_043', '横杆木栅栏 43', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '072_0_72': ('post_002', '木桩 02', 'Prop/Fence', ['木桩', '柱子', '栅栏柱', '木头']),
 '073_0_73': ('rail_fence_044', '横杆木栅栏 44', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '横杆', '栏杆']),
 '074_0_74': ('post_003', '木桩 03', 'Prop/Fence', ['木桩', '柱子', '栅栏柱', '木头']),
 '075_0_75': ('post_004', '木桩 04', 'Prop/Fence', ['木桩', '柱子', '栅栏柱', '木头']),
 '076_0_76': ('rail_001', '横木 01', 'Prop/Fence', ['横木', '木条', '栏杆', '木头', '栅栏零件']),
 '077_0_77': ('rail_002', '横木 02', 'Prop/Fence', ['横木', '木条', '栏杆', '木头', '栅栏零件']),
 '078_0_78': ('rail_003', '横木 03', 'Prop/Fence', ['横木', '木条', '栏杆', '木头', '栅栏零件']),
 '079_0_79': ('rail_004', '横木 04', 'Prop/Fence', ['横木', '木条', '栏杆', '木头', '栅栏零件']),
 '080_0_80': ('rail_005', '横木 05', 'Prop/Fence', ['横木', '木条', '栏杆', '木头', '栅栏零件']),
 '081_0_81': ('rail_006', '横木 06', 'Prop/Fence', ['横木', '木条', '栏杆', '木头', '栅栏零件']),
 '082_0_82': ('rail_007', '横木 07', 'Prop/Fence', ['横木', '木条', '栏杆', '木头', '栅栏零件']),
 '083_0_83': ('rail_008', '横木 08', 'Prop/Fence', ['横木', '木条', '栏杆', '木头', '栅栏零件']),
 '084_0_84': ('rail_009', '横木 09', 'Prop/Fence', ['横木', '木条', '栏杆', '木头', '栅栏零件']),
 '085_0_85': ('rail_010', '横木 10', 'Prop/Fence', ['横木', '木条', '栏杆', '木头', '栅栏零件']),
 '086_0_86': ('rail_011', '横木 11', 'Prop/Fence', ['横木', '木条', '栏杆', '木头', '栅栏零件']),
 '087_0_87': ('rail_012', '横木 12', 'Prop/Fence', ['横木', '木条', '栏杆', '木头', '栅栏零件']),
 '088_0_88': ('rail_013', '横木 13', 'Prop/Fence', ['横木', '木条', '栏杆', '木头', '栅栏零件']),
 '089_0_89': ('post_005', '木桩 05', 'Prop/Fence', ['木桩', '柱子', '栅栏柱', '木头']),
 '090_0_90': ('post_006', '木桩 06', 'Prop/Fence', ['木桩', '柱子', '栅栏柱', '木头']),
 '091_0_91': ('post_007', '木桩 07', 'Prop/Fence', ['木桩', '柱子', '栅栏柱', '木头']),
 '092_0_92': ('post_008', '木桩 08', 'Prop/Fence', ['木桩', '柱子', '栅栏柱', '木头']),
 '093_0_93': ('post_009', '木桩 09', 'Prop/Fence', ['木桩', '柱子', '栅栏柱', '木头']),
 '094_0_94': ('rail_014', '横木 14', 'Prop/Fence', ['横木', '木条', '栏杆', '木头', '栅栏零件']),
 '095_0_95': ('rail_015', '横木 15', 'Prop/Fence', ['横木', '木条', '栏杆', '木头', '栅栏零件']),
 '096_0_96': ('post_cap_001', '柱顶盖板', 'Prop/Fence', ['柱顶', '盖板', '栅栏零件', '木头']),
 '097_0_97': ('post_base_001', '柱座', 'Prop/Fence', ['柱座', '底座', '栅栏零件', '木头']),
 '098_0_98': ('rail_016', '横木 16', 'Prop/Fence', ['横木', '木条', '栏杆', '木头', '栅栏零件']),
 '099_0_99': ('pyramid_cap_001', '尖顶盖', 'Prop/Fence', ['尖顶', '柱顶', '栅栏零件', '木头']),
 '100_0_100': ('nail_001', '铁钉', 'Prop/Fence', ['铁钉', '钉子', '栅栏零件', '金属']),
 '101_0_101': ('post_010', '木桩 10', 'Prop/Fence', ['木桩', '柱子', '栅栏柱', '木头']),
 'blender布的-免费下载': ('palisade_002', '尖木桩墙 02', 'Prop/Fence', ['栅栏', '篱笆', '围栏', '木头', '尖桩', '木桩墙', '防御']),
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
# a trial run keeps only some assets (checked against the full mapping first, below)
bpy.context.view_layer.update()  # library-loaded objects get their world matrix (here a 0.001 scale) only on update
for img in bpy.data.images:  # the blend links its palette relative to itself
    if Path(img.filepath.replace('\\', '/')).name == TEXTURE.name:
        img.filepath = str(TEXTURE); img.reload()
        assert img.has_data or img.size[0], 'palette texture not readable'
        img.pack()
assert set(meshes) == set(names), ('Source entries changed; review the mapping first', sorted(set(meshes) ^ set(names)))
everything = sorted(meshes)
if SAMPLE:
    keep = {everything[round(i * (len(everything) - 1) / max(1, SAMPLE - 1))] for i in range(SAMPLE)}
elif PICK:
    keep = {k for k in everything if names[k][0] in PICK}
    assert len(keep) == len(PICK), 'unknown name in --pick'
else:
    keep = set(everything)
for k in everything:
    if k not in keep:
        bpy.data.objects.remove(meshes.pop(k), do_unlink=True)

# The palette the materials use, written beside the FBX files from its packed data.
textures = {}
for o in meshes.values():
    for m in o.data.materials:
        for node in (m.node_tree.nodes if m and m.use_nodes else []):
            if node.type == 'TEX_IMAGE' and node.image and node.image.name not in textures:
                img = node.image
                assert img.packed_file, f'image {img.name} not packed'
                # named after the pack's own PNG with the same bytes
                same = [p for p in SOURCE.rglob('*') if p.is_file() and p.read_bytes() == img.packed_file.data]
                assert same, f'image {img.name} matches no file of the pack'
                path = S_EXPORT / ('wood_atlas' + same[0].suffix.lower())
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
# colours meshes by vertex colour (nothing to upload or bind). The atlas is a hand-painted wood texture, not a palette
# (conventions.html §4.2): a single pixel under a face corner would catch a dark or light streak of the grain, so each
# face takes the average of the texture over its own UV area and the whole face gets that one colour. The grain itself
# is lost: the catalog says so (vc_note).
def srgb_to_linear(c):
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4


atlas_pixels = {}  # image name -> (width, height, pixels): read once, the atlas is shared


def face_colours(mesh):
    sources = {}
    for index, m in enumerate(mesh.materials):
        nodes = m.node_tree.nodes if m and m.use_nodes else []
        tex = next((n for n in nodes if n.type == 'TEX_IMAGE' and n.image), None)
        if tex:
            img = tex.image
            if img.name not in atlas_pixels:
                atlas_pixels[img.name] = (img.size[0], img.size[1], img.pixels[:])
            sources[index] = atlas_pixels[img.name]
        else:
            bsdf = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
            sources[index] = tuple(bsdf.inputs['Base Color'].default_value) if bsdf else (.8, .8, .8, 1)
    uv = mesh.uv_layers.active.uv
    out = [0.0] * (len(mesh.loops) * 4)
    for poly in mesh.polygons:
        source = sources.get(poly.material_index, (.8, .8, .8, 1))
        loops = list(poly.loop_indices)
        if len(source) == 4:
            colour = list(source)
        else:  # even grid of points over each triangle of the face's fan, in UV space
            w, h, px = source
            acc, n = [0.0, 0.0, 0.0], 0
            for t in range(1, len(loops) - 1):
                a, b, c = uv[loops[0]].vector, uv[loops[t]].vector, uv[loops[t + 1]].vector
                for i in range(6):
                    for j in range(6 - i):
                        s, r = (i + 1 / 3) / 6, (j + 1 / 3) / 6
                        p = a + (b - a) * s + (c - a) * r
                        k = (min(int(p.y % 1 * h), h - 1) * w + min(int(p.x % 1 * w), w - 1)) * 4
                        for q in range(3):
                            acc[q] += srgb_to_linear(px[k + q])
                        n += 1
            colour = [acc[0] / n, acc[1] / n, acc[2] / n, 1.0]
        for li in loops:
            out[li * 4:li * 4 + 4] = colour
    return out


vc_options = dict(fbx_options, colors_type='SRGB', prioritize_active_color=True, path_mode='AUTO', embed_textures=False)
for o, data in assets:
    mesh = o.data.copy()
    colours = face_colours(mesh)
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
    data['vc_note'] = '顶点色版没有纹理细节（木纹），每个面一种颜色；要木纹用贴图版'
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
           'processing': {'scale': SCALE, 'units': 'whole pack x0.45: ordinary fences ~3.4 studs, gate arches ~9 studs', 'axis': 'Blender source, Z-up, no rotation',
                          'pivot': 'bottom 1% support-band center', 'material': 'hand-painted wood atlas (jpg), embedded and beside the FBX; the _vc.fbx has one averaged colour per face'},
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
page = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>木栅栏素材库</title>'
        '<style>body{font:16px system-ui;background:#eef2ee;color:#233b32;margin:28px}header{max-width:1000px;margin:0 auto 30px}input{padding:12px;width:90%;max-width:600px}'
        '.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:20px}article{background:white;padding:15px;border-radius:12px}img{width:100%;border-radius:8px}'
        'h2{font-size:20px}p,small{overflow-wrap:anywhere}small{display:block;font-size:11px;color:#65766c;margin-top:12px}a{color:#14684c}</style>'
        f'<header><h1>木栅栏素材库</h1><p>{len(assets)} 件 · 来源 source/model/栅栏（Wooden.blend） · 每个 FBX 在自身落脚原点 · 模型库包含人物与单位方块</p>'
        '<p>尺寸顺序：Blender X / Y / Z，按项目 stud 比例（整包统一缩放 0.45：普通栅栏约 3.4 stud，到人物腰部；拱门约 9 stud）。预览按单件自动取景，不代表相同缩放。导入时 Scale Unit 选择 Stud。</p>'
        f'<p><a href="library.blend">打开模型库 blend</a> · <a href="{readme}">Roblox 导入说明</a></p>'
        '<input id="search" placeholder="搜索中文名、关键词、英文名或类别"></header><div class="grid">' + ''.join(cards) +
        '</div><script>document.getElementById("search").addEventListener("input",e=>{let q=e.target.value.toLowerCase();'
        'document.querySelectorAll("article").forEach(a=>a.hidden=!a.dataset.search.toLowerCase().includes(q))})</script></html>')
(S_MODEL / 'index.html').write_text(page, encoding='utf-8')

tex_items = ''.join(f'<li><code>{t}</code></li>' for t in textures.values())
readme_page = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
               '<title>木栅栏 · Roblox 导入说明</title><style>body{margin:0;background:#f4f6f2;color:#18312e;font:16px/1.8 system-ui,"Microsoft YaHei",sans-serif}'
               'main{max-width:900px;margin:auto;padding:40px 30px}code{background:#edf2ed;padding:2px 5px;border-radius:4px}</style></head><body><main>'
               f'<h1>木栅栏 · Roblox 导入说明</h1><p>本目录含 {len(assets)} 个 FBX（每件一个，位于自身落脚原点）和调色板贴图。资产清单见 <code>catalog/{PACK}.json</code>，预览见 <code>resource/model/{PACK}/index.html</code>。</p>'
               '<p>资源库只负责整理和查找，不上传。上传和 ID 管理由游戏工程负责。</p>'
               '<p>每件有两个 FBX，颜色相同：<code>&lt;名字&gt;.fbx</code> 带 UV 和调色板贴图；<code>&lt;名字&gt;_vc.fbx</code> 把颜色烘焙进顶点色，不带材质和贴图，导入后不用再上传或绑定贴图。本包的贴图是手绘木纹，顶点色版每个面只有一种颜色（取该面木纹的平均色），没有木纹细节；要木纹用贴图版。</p><h2>Studio 导入</h2><ol><li>用 3D 导入器导入需要的 FBX。</li><li>Scale Unit 选 <strong>Stud</strong>，World Forward 选 <strong>Front</strong>，World Up 选 <strong>Top</strong>。</li>'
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
assert len([q for q in S_EXPORT.glob('*.fbx') if not q.stem.endswith('_vc')]) == len(list(S_EXPORT.glob('*_vc.fbx'))) == len(assets) == len(keep)
if TRIAL:
    print('STAGE_ONLY', len(assets), 'assets', flush=True)
    sys.exit(0)
assert len(list((S_MODEL / 'previews').glob('*.png'))) == len(assets)
sys.path.insert(0, str(ROOT / 'tools'))
from publish import publish
publish(dirs=[(S_EXPORT, EXPORT), (S_MODEL, MODEL)], files=[(S_CATALOG, CATALOG)])
import runpy
runpy.run_path(str(ROOT / 'tools/build_browse.py'))['build']()
print('EXPORT_COMPLETE', len(assets), 'assets', flush=True)
