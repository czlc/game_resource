"""Blender background entry point for the Lucky Blocks Lv01-18 set (source/model/lucky_blocks). See lucky_blocks.html.

blender --background --factory-startup --python-exit-code 1 --python tools/model/parsers/lucky_blocks.py [-- --stage-only | --sample N | --pick name,name | --reuse-previews]

Reads source/model/lucky_blocks/lucky_blocks.blend (18 rigid-rigged winged lucky block Collections
LuckyBlock_Lv01..Lv18, each with Armature Root->Body->Wing_L/Wing_R, 3 rigid MeshParts sharing
packed PixPal_Palette, and a 24-frame 30fps seamless looping Fly Action) and writes:
  - resource/model/lucky_blocks/: library.blend (all rigs + actions), 360x360 PNG rest previews
    with the 5.719-stud player, 320x320 looping WebP flight previews, and index.html
  - roblox/model/lucky_blocks/: per-tier textured rigged FBX (<name>.fbx), vertex-color rigged
    FBX (<name>_vc.fbx, matching D:/blender_models/scripts/roblox_export.py), rig-only Fly
    animation FBX (<name>_fly.fbx), 512x512 transparent outlined item icon (<name>_icon.png,
    controlled by tools/model/packs/lucky_blocks.json), shared pixpal.png, and readme.html
  - catalog/lucky_blocks.json
Staged under tools/work/lucky_blocks/stage/ and published atomically via tools/publish.py.
"""
import hashlib
import html
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path


def postprocess_icons(raw_dir, output_dir):
    """Turn this package's transparent 1024 px renders into the approved 512 px item icons (§4.2.1)."""
    import cv2
    import numpy as np
    from PIL import Image, ImageEnhance

    raw_dir, output_dir = Path(raw_dir), Path(output_dir)
    raws = sorted(raw_dir.glob('*_raw.png'))
    assert raws, f'No raw icon renders in {raw_dir}'
    output_dir.mkdir(parents=True, exist_ok=True)

    def resize_premultiplied(image, size):
        rgba = np.asarray(image, dtype=np.float32) / 255.0
        rgba[:, :, :3] *= rgba[:, :, 3:4]
        channels = [cv2.resize(rgba[:, :, i], size, interpolation=cv2.INTER_LANCZOS4) for i in range(4)]
        out = np.stack(channels, axis=2)
        alpha = out[:, :, 3:4]
        out[:, :, :3] = np.where(alpha > 1e-5, out[:, :, :3] / np.maximum(alpha, 1e-5), 0)
        return Image.fromarray(np.clip(out * 255, 0, 255).astype(np.uint8), 'RGBA')

    for raw_path in raws:
        source = Image.open(raw_path).convert('RGBA')
        alpha = np.asarray(source.getchannel('A'))
        ys, xs = np.where(alpha > 1)
        assert len(xs), f'Empty icon render: {raw_path}'
        margin = 12
        box = (max(0, xs.min() - margin), max(0, ys.min() - margin),
               min(source.width, xs.max() + margin + 1), min(source.height, ys.max() + margin + 1))
        source = source.crop(box)
        scale = min(418 / source.width, 418 / source.height)
        size = (max(1, round(source.width * scale)), max(1, round(source.height * scale)))
        source = resize_premultiplied(source, size)
        original_alpha = source.getchannel('A')
        colour = ImageEnhance.Color(source.convert('RGB')).enhance(1.10)
        colour = ImageEnhance.Contrast(colour).enhance(1.05).convert('RGBA')
        colour.putalpha(original_alpha)

        alpha = np.asarray(original_alpha)
        outline_width = max(8, min(20, round(min(colour.size) * 0.05)))
        binary = np.where(alpha >= 32, 255, 0).astype(np.uint8)
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE,
                                  cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
        outline_padding = outline_width + 2
        binary = cv2.copyMakeBorder(binary, outline_padding, outline_padding, outline_padding, outline_padding,
                                    cv2.BORDER_CONSTANT, value=0)
        edge = cv2.dilate(binary, cv2.getStructuringElement(
            cv2.MORPH_ELLIPSE, (outline_width * 2 + 1, outline_width * 2 + 1)))
        edge = cv2.GaussianBlur(edge, (0, 0), 0.65)

        padded_size = (colour.width + outline_padding * 2, colour.height + outline_padding * 2)
        x, y = (512 - padded_size[0]) // 2, (512 - padded_size[1]) // 2
        outline = Image.new('RGBA', padded_size, (26, 26, 26, 255))
        outline.putalpha(Image.fromarray(edge))
        canvas = Image.new('RGBA', (512, 512), (0, 0, 0, 0))
        canvas.alpha_composite(outline, (x, y))
        canvas.alpha_composite(colour, (x + outline_padding, y + outline_padding))
        canvas_alpha = np.asarray(canvas.getchannel('A'))
        outer_edge = np.concatenate((canvas_alpha[0], canvas_alpha[-1], canvas_alpha[:, 0], canvas_alpha[:, -1]))
        assert not outer_edge.max(), f'Icon touches canvas edge: {raw_path.name}'
        name = raw_path.name.removesuffix('_raw.png')
        canvas.save(output_dir / f'{name}_icon.png')
        print('ICON', name, outline_width, flush=True)


def postprocess_anims(frames_root, output_dir, fps):
    """Assemble rendered animation frame folders into 320x320 looping WebP previews."""
    from PIL import Image

    frames_root, output_dir = Path(frames_root), Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    duration_ms = round(1000 / float(fps))
    dirs = sorted(p for p in frames_root.iterdir() if p.is_dir())
    assert dirs, f'No rendered animation folders in {frames_root}'
    for d in dirs:
        pngs = sorted(d.glob('frame_*.png'))
        assert len(pngs) >= 2, f'Expected multiple frames in {d}'
        images = [Image.open(p).convert('RGB') for p in pngs]
        out = output_dir / f'{d.name}.webp'
        images[0].save(out, save_all=True, append_images=images[1:], duration=duration_ms,
                       loop=0, quality=78, method=4)
        print('ANIM_WEBP', out.name, len(images), f'{out.stat().st_size // 1024}KB', flush=True)


if '--icon-postprocess' in sys.argv:
    i = sys.argv.index('--icon-postprocess')
    postprocess_icons(sys.argv[i + 1], sys.argv[i + 2])
    sys.exit(0)

if '--anim-postprocess' in sys.argv:
    i = sys.argv.index('--anim-postprocess')
    postprocess_anims(sys.argv[i + 1], sys.argv[i + 2], sys.argv[i + 3])
    sys.exit(0)

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
REFERENCE = ROOT / 'tools/model/reference.blend'
SOURCE = ROOT / 'source/model/lucky_blocks'
BLEND = SOURCE / 'lucky_blocks.blend'
PACK = 'lucky_blocks'
TITLE = 'Lucky Blocks Lv01-18'
CONFIG = ROOT / 'tools/model/packs' / f'{PACK}.json'
MODEL = ROOT / 'resource/model' / PACK
EXPORT = ROOT / 'roblox/model' / PACK
CATALOG = ROOT / 'catalog' / f'{PACK}.json'
SCALE = 1.0  # source is already authored in Roblox studs (3x3x3 cube + wings, 1 unit = 1 stud)
ROBLOX_EXPORT_SCALE = 0.01  # verified in D:/blender_models/scripts/roblox_export.py
ROOTPART_HALF_HEIGHT = 1.0  # Roblox importer generates a 2x2x1 RootPart centered on the rig origin
ANIM_PREVIEW_FPS = 15
ANIM_PREVIEW_FRAMES = list(range(0, 24, 2))  # 12 frames of the 24-frame 30fps loop = 0.80s seamless @ 15fps

REUSE_PREVIEWS = '--reuse-previews' in sys.argv
STAGE_ONLY = '--stage-only' in sys.argv
SAMPLE = int(sys.argv[sys.argv.index('--sample') + 1]) if '--sample' in sys.argv else 0
PICK = sys.argv[sys.argv.index('--pick') + 1].split(',') if '--pick' in sys.argv else []
TRIAL = STAGE_ONLY or SAMPLE or PICK
STAGE = ROOT / 'tools/work' / PACK / 'stage'
S_MODEL, S_EXPORT, S_CATALOG = STAGE / 'resource', STAGE / 'roblox', STAGE / 'catalog.json'
ICON_RAW = STAGE / '_icon_raw'
ANIM_RAW = STAGE / '_anim_raw'

# Source Collection -> (stable name, Chinese display name, category, keywords).
# Names never change once published.
COMMON_KW = ['幸运方块', '盲盒', '方块', '翅膀', '飞翔', '宝箱', '问号', '刚体骨骼']
NAMES = {
    'LuckyBlock_Lv01': ('lucky_block_lv01', '原木幸运方块（1 级）', 'Gameplay/Pickup', COMMON_KW + ['原木', '木头', '棕色', '初级']),
    'LuckyBlock_Lv02': ('lucky_block_lv02', '草地幸运方块（2 级）', 'Gameplay/Pickup', COMMON_KW + ['草地', '草方块', '绿色', '泥土']),
    'LuckyBlock_Lv03': ('lucky_block_lv03', '石砖幸运方块（3 级）', 'Gameplay/Pickup', COMMON_KW + ['石砖', '石头', '灰色']),
    'LuckyBlock_Lv04': ('lucky_block_lv04', '赤铜幸运方块（4 级）', 'Gameplay/Pickup', COMMON_KW + ['赤铜', '红铜', '铜色', '橙棕', '金属']),
    'LuckyBlock_Lv05': ('lucky_block_lv05', '精铁幸运方块（5 级）', 'Gameplay/Pickup', COMMON_KW + ['精铁', '钢铁', '黑灰', '金属', '蓝问号']),
    'LuckyBlock_Lv06': ('lucky_block_lv06', '黄金幸运方块（6 级）', 'Gameplay/Pickup', COMMON_KW + ['黄金', '金色', '黄色', '金块', '白翼']),
    'LuckyBlock_Lv07': ('lucky_block_lv07', '翡翠幸运方块（7 级）', 'Gameplay/Pickup', COMMON_KW + ['翡翠', '绿宝石', '绿色', '宝石']),
    'LuckyBlock_Lv08': ('lucky_block_lv08', '红宝幸运方块（8 级）', 'Gameplay/Pickup', COMMON_KW + ['红宝石', '红色', '红金', '宝石']),
    'LuckyBlock_Lv09': ('lucky_block_lv09', '紫晶幸运方块（9 级）', 'Gameplay/Pickup', COMMON_KW + ['紫晶', '紫水晶', '水晶', '紫色']),
    'LuckyBlock_Lv10': ('lucky_block_lv10', '钻石幸运方块（10 级）', 'Gameplay/Pickup', COMMON_KW + ['钻石', '浅蓝', '冰蓝', '宝石', '白翼']),
    'LuckyBlock_Lv11': ('lucky_block_lv11', '熔岩幸运方块（11 级）', 'Gameplay/Pickup', COMMON_KW + ['熔岩', '岩浆', '火焰', '橙黑', '黑曜石']),
    'LuckyBlock_Lv12': ('lucky_block_lv12', '寒冰幸运方块（12 级）', 'Gameplay/Pickup', COMMON_KW + ['寒冰', '冰霜', '冰雪', '冰刺', '蓝白']),
    'LuckyBlock_Lv13': ('lucky_block_lv13', '雷霆幸运方块（13 级）', 'Gameplay/Pickup', COMMON_KW + ['雷霆', '闪电', '雷电', '深蓝', '金黄']),
    'LuckyBlock_Lv14': ('lucky_block_lv14', '赛博幸运方块（14 级）', 'Gameplay/Pickup', COMMON_KW + ['赛博朋克', '科幻', '黑绿', '霓虹', '荧光绿', '青蓝']),
    'LuckyBlock_Lv15': ('lucky_block_lv15', '彩虹幸运方块（15 级）', 'Gameplay/Pickup', COMMON_KW + ['彩虹', '七彩', '彩色', '白框', '彩翼']),
    'LuckyBlock_Lv16': ('lucky_block_lv16', '暗影魔龙幸运方块（16 级）', 'Gameplay/Pickup', COMMON_KW + ['暗影', '魔龙', '龙角', '蝠翼', '黑紫', '紫红']),
    'LuckyBlock_Lv17': ('lucky_block_lv17', '星河幸运方块（17 级）', 'Gameplay/Pickup', COMMON_KW + ['星河', '银河', '星空', '星环', '星星', '蓝紫', '金星']),
    'LuckyBlock_Lv18': ('lucky_block_lv18', '神话皇冠幸运方块（18 级）', 'Gameplay/Pickup', COMMON_KW + ['神话', '皇冠', '王冠', '白金', '天使翼', '金色', '终极']),
}
assert len({v[0] for v in NAMES.values()}) == len(NAMES), 'Duplicate asset names'
assert all(len(v[3]) >= 3 for v in NAMES.values()), 'At least 3 keywords per asset'

# Validate icon whitelist against the full package map even in trial runs (§8.6)
config = json.loads(CONFIG.read_text(encoding='utf-8')) if CONFIG.exists() else {}
generated_icons = config.get('generated_icons', [])
assert isinstance(generated_icons, list) and all(isinstance(n, str) for n in generated_icons), \
    'generated_icons must be a list of asset names'
assert len(generated_icons) == len(set(generated_icons)), 'Duplicate name in generated_icons'
all_asset_names = {v[0] for v in NAMES.values()}
assert set(generated_icons) <= all_asset_names, \
    ('Unknown name in generated_icons', sorted(set(generated_icons) - all_asset_names))

shutil.rmtree(STAGE, ignore_errors=True)
for p in [S_EXPORT, S_MODEL / 'previews']:
    p.mkdir(parents=True)


def rel(p):
    return Path(p).relative_to(ROOT).as_posix()


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def enum(owner, name, value):
    prop = owner.bl_rna.properties[name]
    assert value in {x.identifier for x in prop.enum_items}, (name, value)
    setattr(owner, name, value)


def select(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        o.select_set(True)
    if objects:
        bpy.context.view_layer.objects.active = objects[0]


def make_collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def obj_bounds(o):
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    return Vector([min(v[i] for v in pts) for i in range(3)]), Vector([max(v[i] for v in pts) for i in range(3)])


def meshes_bounds(meshes, evaluated=False):
    pts = []
    deps = bpy.context.evaluated_depsgraph_get() if evaluated else None
    for o in meshes:
        if evaluated:
            ev = o.evaluated_get(deps)
            me = ev.to_mesh()
            try:
                pts.extend(ev.matrix_world @ v.co for v in me.vertices)
            finally:
                ev.to_mesh_clear()
        else:
            pts.extend(o.matrix_world @ v.co for v in o.data.vertices)
    return Vector([min(v[i] for v in pts) for i in range(3)]), Vector([max(v[i] for v in pts) for i in range(3)])


def set_rig_pose(rig, action=None):
    """Assign an action (or clear to rest pose) on a Blender 4.5 rig."""
    if action is None:
        if rig.animation_data:
            rig.animation_data.action = None
        for pb in rig.pose.bones:
            pb.location = (0.0, 0.0, 0.0)
            pb.rotation_euler = (0.0, 0.0, 0.0)
            pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
            pb.scale = (1.0, 1.0, 1.0)
    else:
        rig.animation_data_create()
        rig.animation_data.action = action
        if hasattr(action, 'slots') and len(action.slots) > 0:
            rig.animation_data.action_slot = action.slots[0]
    bpy.context.view_layer.update()


# --- Verified Roblox rigged FBX export (matches D:/blender_models/scripts/roblox_export.py v2.0.1) ---

def srgb_to_linear(value):
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def bake_vertex_colors(mesh, palette_cache):
    """Bake PixPal UV colors into sRGB-ready FLOAT_COLOR corner attribute 'Col' and strip materials."""
    sources = {}
    for index in {p.material_index for p in mesh.polygons}:
        mat = mesh.materials[index] if index < len(mesh.materials) else None
        assert mat is not None, 'Empty material slot'
        nodes = list(mat.node_tree.nodes) if mat.use_nodes and mat.node_tree else []
        tex = next((n for n in nodes if n.type == 'TEX_IMAGE' and n.image), None)
        assert tex is not None, f'Expected palette image texture on {mat.name}'
        img = tex.image
        if img.name not in palette_cache:
            w, h = img.size
            palette_cache[img.name] = (w, h, tuple(img.pixels))
        sources[index] = palette_cache[img.name]
    assert mesh.uv_layers.active, 'Missing active UV map'
    uv_coords = [tuple(item.vector) for item in mesh.uv_layers.active.uv]
    for attr in list(mesh.color_attributes):
        mesh.color_attributes.remove(attr)
    attr = mesh.color_attributes.new(name='Col', type='FLOAT_COLOR', domain='CORNER')
    mesh.color_attributes.active_color = attr
    mesh.color_attributes.render_color_index = 0
    for poly in mesh.polygons:
        w, h, pixels = sources[poly.material_index]
        for loop in poly.loop_indices:
            u, v = uv_coords[loop]
            x = min(int((u % 1.0) * w), w - 1)
            y = min(int((v % 1.0) * h), h - 1)
            offset = (y * w + x) * 4
            attr.data[loop].color = (
                srgb_to_linear(pixels[offset]),
                srgb_to_linear(pixels[offset + 1]),
                srgb_to_linear(pixels[offset + 2]),
                pixels[offset + 3],
            )
    mesh.materials.clear()
    for poly in mesh.polygons:
        poly.material_index = 0
    mesh.update()


def export_rigged_fbx(filepath, armature, meshes, action, bake_vc, palette_cache):
    """Export temporary copies of armature + optional meshes + optional action with Roblox conventions."""
    scene = bpy.context.scene
    prev_action = armature.animation_data.action if armature.animation_data else None
    prev_slot = armature.animation_data.action_slot if armature.animation_data else None
    prev_range = (scene.frame_start, scene.frame_end)
    prev_scene_name = scene.name

    set_rig_pose(armature, action)
    shift = Matrix.Translation((0.0, 0.0, -ROOTPART_HALF_HEIGHT)) @ Matrix.Translation(-armature.matrix_world.translation)
    originals = [(src, src.name) for src in [armature] + list(meshes)]
    temp_coll = bpy.data.collections.new('_RobloxExportTemp')
    scene.collection.children.link(temp_coll)
    copies, temp_meshes = [], []
    try:
        # Evaluate rest meshes with Armature modifier temporarily disabled
        disabled_mods = []
        try:
            for src in meshes:
                for mod in src.modifiers:
                    if mod.type == 'ARMATURE' and mod.object == armature and mod.show_viewport:
                        mod.show_viewport = False
                        disabled_mods.append(mod)
            bpy.context.view_layer.update()
            deps = bpy.context.evaluated_depsgraph_get()
            for src in meshes:
                me = bpy.data.meshes.new_from_object(
                    src.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps
                )
                temp_meshes.append(me)
        finally:
            for mod in disabled_mods:
                mod.show_viewport = True
            bpy.context.view_layer.update()

        if bake_vc:
            for me in temp_meshes:
                bake_vertex_colors(me, palette_cache)

        arm_copy = armature.copy()
        copies.append(arm_copy)
        temp_coll.objects.link(arm_copy)
        arm_copy.parent = None
        arm_copy.matrix_world = shift @ armature.matrix_world
        if action is not None:
            set_rig_pose(arm_copy, action)

        for src, me in zip(meshes, temp_meshes):
            ob = src.copy()
            ob.data = me
            ob.animation_data_clear()
            for mod in list(ob.modifiers):
                if mod.type == 'ARMATURE' and mod.object == armature:
                    mod.object = arm_copy
                else:
                    ob.modifiers.remove(mod)
            if src.parent == armature:
                ob.parent = arm_copy
                ob.matrix_parent_inverse = src.matrix_parent_inverse
            else:
                ob.parent = None
                ob.matrix_world = shift @ src.matrix_world
            copies.append(ob)
            temp_coll.objects.link(ob)

        # Preserve clean names without _Export suffix
        for idx, (src, _) in enumerate(originals):
            src.name = f'__lb_src_{idx}'
        for cp, (_, orig_name) in zip(copies, originals):
            cp.name = orig_name

        select(copies)
        bpy.context.view_layer.objects.active = arm_copy

        if action is not None:
            start, end = action.frame_range
            scene.frame_start, scene.frame_end = int(start), int(end + 0.999)
            scene.name = action.name
        bpy.context.view_layer.update()

        fbx_kwargs = dict(
            filepath=str(filepath),
            use_selection=True,
            object_types={'ARMATURE', 'MESH'},
            global_scale=ROBLOX_EXPORT_SCALE,
            axis_forward='-Z',
            axis_up='Y',
            use_mesh_modifiers=False,
            add_leaf_bones=False,
            bake_anim=action is not None,
            bake_anim_use_all_bones=True,
            bake_anim_use_nla_strips=False,
            bake_anim_use_all_actions=False,
            bake_anim_force_startend_keying=False,
            bake_anim_step=1.0,
            bake_anim_simplify_factor=0.0,
        )
        if bake_vc:
            fbx_kwargs.update(colors_type='SRGB', prioritize_active_color=True, path_mode='AUTO', embed_textures=False)
        else:
            fbx_kwargs.update(path_mode='COPY', embed_textures=True)
        res = bpy.ops.export_scene.fbx(**fbx_kwargs)
        assert 'FINISHED' in res, f'FBX export failed for {filepath}: {res}'
    finally:
        for ob in copies:
            bpy.data.objects.remove(ob, do_unlink=True)
        for me in temp_meshes:
            if me.users == 0:
                bpy.data.meshes.remove(me)
        bpy.data.collections.remove(temp_coll)
        for src, orig_name in originals:
            src.name = orig_name
        scene.name = prev_scene_name
        scene.frame_start, scene.frame_end = prev_range
        set_rig_pose(armature, prev_action)
        if prev_action is not None and prev_slot is not None and armature.animation_data:
            armature.animation_data.action_slot = prev_slot
        bpy.context.view_layer.update()


# --- Main Blender pipeline ---

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.scale_length = 1
enum(scene.unit_settings, 'system', 'NONE')
scene.render.fps = 30

# Reference player (5.719 studs) and unit stud
ref = make_collection('Reference')
with bpy.data.libraries.load(str(REFERENCE), link=False) as (src, dst):
    assert all(n in src.objects for n in ['player', 'stud'])
    dst.objects = ['player', 'stud']
for o in dst.objects:
    ref.objects.link(o)
    o['exclude_from_export'] = True
    o.location.x = -12 if o.name == 'player' else -7
    o.location.y = -10
    lo, hi = obj_bounds(o)
    o.location.z -= lo.z
bpy.context.view_layer.update()
assert abs(bpy.data.objects['player'].dimensions.z - 5.719) < 0.02

# Load all LuckyBlock collections and actions from source blend
with bpy.data.libraries.load(str(BLEND), link=False) as (lib_src, lib_dst):
    found_colls = [c for c in lib_src.collections if c.startswith('LuckyBlock_')]
    assert set(found_colls) == set(NAMES), (
        'Source collections changed; review NAMES mapping',
        sorted(set(found_colls) ^ set(NAMES)),
    )
    lib_dst.collections = sorted(found_colls)
    lib_dst.actions = [a for a in lib_src.actions if a.startswith('LuckyBlock_')]

everything = sorted(NAMES)
if SAMPLE:
    keep = {everything[round(i * (len(everything) - 1) / max(1, SAMPLE - 1))] for i in range(SAMPLE)}
elif PICK:
    keep = {k for k in everything if NAMES[k][0] in PICK}
    assert len(keep) == len(PICK), f'Unknown name in --pick: {PICK}'
else:
    keep = set(everything)

# Keep only requested collections (trial runs prune unselected ones)
loaded_colls = {}
for coll_name in everything:
    coll = bpy.data.collections[coll_name]
    if coll_name in keep:
        scene.collection.children.link(coll)
        loaded_colls[coll_name] = coll
    else:
        for ob in list(coll.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.collections.remove(coll)
        act = bpy.data.actions.get(f'{coll_name}_Fly')
        if act:
            bpy.data.actions.remove(act)
bpy.context.view_layer.update()

# Extract shared PixPal_Palette PNG next to FBXs
textures = {}
for coll in loaded_colls.values():
    for o in coll.objects:
        if o.type != 'MESH':
            continue
        for m in o.data.materials:
            for node in (m.node_tree.nodes if m and m.use_nodes else []):
                if node.type == 'TEX_IMAGE' and node.image and node.image.name not in textures:
                    img = node.image
                    assert img.packed_file, f'image {img.name} not packed'
                    assert img.packed_file.data[1:4] == b'PNG', f'image {img.name} is not a PNG'
                    path = S_EXPORT / 'pixpal.png'
                    path.write_bytes(img.packed_file.data)
                    textures[img.name] = path.name
                    img.filepath = str(path)

# Organize rigs, rename cleanly to stable lowercase asset names, verify geometry & export FBXs
cats = {cat: make_collection(cat) for cat in sorted({v[2] for v in NAMES.values()})}
palette_cache = {}
assets = []  # list of (coll, rig, meshes, act, data_dict)

for idx, src_name in enumerate(sorted(loaded_colls)):
    coll = loaded_colls[src_name]
    name, chinese, category, keywords = NAMES[src_name]
    rig = next((o for o in coll.objects if o.type == 'ARMATURE'), None)
    meshes = sorted((o for o in coll.objects if o.type == 'MESH'), key=lambda o: o.name)
    act = bpy.data.actions.get(f'{src_name}_Fly')
    assert rig is not None, f'Missing Armature in {src_name}'
    assert len(meshes) == 3, f'Expected 3 rigid parts in {src_name}, got {[m.name for m in meshes]}'
    assert act is not None, f'Missing Fly action for {src_name}'

    # Rename objects & action cleanly to stable asset names while preserving bone names (Root/Body/Wing_L/Wing_R)
    rig.name = f'{name}_rig'
    rig.data.name = f'{name}_armature'
    for m in meshes:
        suffix = m.name.removeprefix(src_name).lower()  # _body, _wing_l, _wing_r
        m.name = f'{name}{suffix}'
        m.data.name = f'{name}{suffix}_mesh'
    act.name = f'{name}_fly'
    act.use_fake_user = True

    # Measure rest-pose dimensions & triangles
    set_rig_pose(rig, None)
    total_tris = 0
    for m in meshes:
        m.data.calc_loop_triangles()
        t = len(m.data.loop_triangles)
        assert t <= 20000, (m.name, t)
        total_tris += t
    lo, hi = meshes_bounds(meshes, evaluated=False)
    assert abs(lo.z) < 0.02, (src_name, 'rest pose not grounded', lo.z)
    dims = [round(v, 3) for v in hi - lo]
    bones = [b.name for b in rig.data.bones]

    # Reparent collection under category collection and mark collection as Blender Asset
    scene.collection.children.unlink(coll)
    coll.name = name
    cats[category].children.link(coll)
    asset_id = f'{PACK}/{name}'
    rig['asset_id'] = asset_id
    rig['display_name_zh'] = chinese
    rig['source_path'] = f'{rel(BLEND)}#{src_name}'
    coll.asset_mark()
    coll.asset_data.description = f'{chinese} | {category} | 刚体骨骼 + 飞翔循环动画'
    for tag in [category.split('/')[-1], chinese] + keywords:
        coll.asset_data.tags.new(tag)

    # Export all 3 Roblox FBX deliverables from this rig
    tex_fbx = S_EXPORT / f'{name}.fbx'
    vc_fbx = S_EXPORT / f'{name}_vc.fbx'
    fly_fbx = S_EXPORT / f'{name}_fly.fbx'
    export_rigged_fbx(tex_fbx, rig, meshes, action=None, bake_vc=False, palette_cache=palette_cache)
    export_rigged_fbx(vc_fbx, rig, meshes, action=None, bake_vc=True, palette_cache=palette_cache)
    export_rigged_fbx(fly_fbx, rig, [], action=act, bake_vc=False, palette_cache=palette_cache)

    start_f, end_f = act.frame_range
    anim_len = round((end_f - start_f) / 30.0, 3)
    keyframes = int(round(end_f - start_f)) + 1

    data = {
        'asset_id': asset_id,
        'name': name,
        'display_name': chinese,
        'keywords': keywords,
        'category': category,
        'source': f'{rel(BLEND)}#{src_name}',
        'dimensions': dims,
        'triangles': total_tris,
        'parts': len(meshes),
        'bones': bones,
        'rig': 'Custom (Root/Body/Wing_L/Wing_R)',
        'output': rel(EXPORT / tex_fbx.name),
        'output_vc': rel(EXPORT / vc_fbx.name),
        'animations': [
            {
                'name': 'fly',
                'display_name': '飞翔循环',
                'output': rel(EXPORT / fly_fbx.name),
                'preview': rel(MODEL / 'previews' / f'{name}_fly.webp'),
                'length': anim_len,
                'fps': 30,
                'keyframes': keyframes,
                'loop': True,
            }
        ],
        'notes': ['刚体分件骨骼（Root→Body→Wing_L/Wing_R），附 30fps 飞翔循环动画 FBX'],
    }
    assets.append((coll, rig, meshes, act, data))
    print('EXPORT_FBX', idx + 1, len(loaded_colls), name, f'{total_tris} tris', dims, flush=True)

# Arrange assets cleanly in rows for library.blend
col_spacing, row_spacing = 12.0, 12.0
for idx, (coll, rig, meshes, act, data) in enumerate(assets):
    set_rig_pose(rig, None)
    rig.location = ((idx % 6) * col_spacing, (idx // 6) * row_spacing, 0.0)
bpy.context.view_layer.update()

# --- Render Previews: 360x360 rest PNG + 320x320 looping Fly WebP ---
preview = make_collection('Preview_Setup')
cam_data = bpy.data.cameras.new('PreviewCamera')
cam = bpy.data.objects.new('PreviewCamera', cam_data)
preview.objects.link(cam)
enum(cam_data, 'type', 'ORTHO')
scene.camera = cam
scene.render.engine = 'CYCLES'
scene.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'CUDA'
    prefs.get_devices()
    gpu_found = False
    for dev in prefs.devices:
        use = (dev.type == 'CUDA')
        dev.use = use
        if use:
            gpu_found = True
    if gpu_found:
        scene.cycles.device = 'GPU'
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    else:
        enum(scene.render, 'threads_mode', 'AUTO')
except Exception:
    enum(scene.render, 'threads_mode', 'AUTO')
scene.render.resolution_percentage = 100
enum(scene.render.image_settings, 'file_format', 'PNG')
world = bpy.data.worlds.new('PreviewWorld')
scene.world = world
world.use_nodes = True
background = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
background.inputs['Color'].default_value = (.48, .55, .63, 1)
background.inputs['Strength'].default_value = .7
sun_data = bpy.data.lights.new('PreviewSun', 'SUN')
sun_data.energy = 2.3
sun_data.angle = .25
sun = bpy.data.objects.new('PreviewSun', sun_data)
preview.objects.link(sun)
sun.rotation_euler = (.5, -.4, -.5)

for o in scene.objects:
    if o.type == 'MESH':
        o.hide_render = True

player = bpy.data.objects['player']
player_home = player.matrix_world.copy()
view = Vector((1, -1.6, 1.05)).normalized()
right = Vector((-view.y, view.x, 0)).normalized()
up = view.cross(right).normalized()
cam.rotation_euler = (-view).to_track_quat('-Z', 'Y').to_euler()

ground_mesh = bpy.data.meshes.new('PreviewGround')
ground_mesh.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
ground = bpy.data.objects.new('PreviewGround', ground_mesh)
preview.objects.link(ground)
ground.is_shadow_catcher = True


def box_corners(lo, hi):
    return [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]


def frame_camera(lo, hi, include_player=True):
    """Position player to the left of (lo, hi) on ground Z=0 and frame orthographic camera."""
    center = (lo + hi) / 2
    pts = box_corners(lo, hi)
    if include_player:
        player.matrix_world = player_home
        bpy.context.view_layer.update()
        plo, phi = obj_bounds(player)
        gap = max(1.0, (hi - lo).length * 0.08)
        player.location += Vector((center.x - (plo.x + phi.x) / 2, center.y - (plo.y + phi.y) / 2, 0.0 - plo.z))
        bpy.context.view_layer.update()
        plo2, phi2 = obj_bounds(player)
        shift = min(c.dot(right) for c in box_corners(lo, hi)) - gap - max(c.dot(right) for c in box_corners(plo2, phi2))
        player.location += right * shift
        bpy.context.view_layer.update()
        plo3, phi3 = obj_bounds(player)
        pts.extend(box_corners(plo3, phi3))
    mid = sum(pts, Vector()) / len(pts)
    xs = [(p - mid).dot(right) for p in pts]
    ys = [(p - mid).dot(-up) for p in pts]
    cam_mid = mid + right * (max(xs) + min(xs)) / 2 - up * (max(ys) + min(ys)) / 2
    extent = max(max(xs) - min(xs), max(ys) - min(ys))
    cam.location = cam_mid + view * extent * 3
    cam_data.ortho_scale = extent * 1.15
    cam_data.clip_end = max(1000, extent * 10)
    ground.location = (mid.x, mid.y, 0.0)
    ground.scale = (extent * 4, extent * 4, 1)


python_exe = shutil.which('python')
assert python_exe, 'System Python is required for icon/animation post-processing (Pillow, NumPy, OpenCV)'

anims_to_pack = False
for idx, (coll, rig, meshes, act, data) in enumerate(assets):
    for m in meshes:
        m.hide_render = False
    player.hide_render = False
    ground.hide_render = False

    # 1. Static rest-pose 360x360 PNG preview
    set_rig_pose(rig, None)
    lo, hi = meshes_bounds(meshes, evaluated=False)
    frame_camera(lo, hi, include_player=True)
    scene.render.resolution_x = 360
    scene.render.resolution_y = 360
    scene.cycles.samples = 12
    png_path = S_MODEL / 'previews' / f"{data['name']}.png"
    scene.render.filepath = str(png_path)
    if REUSE_PREVIEWS and (MODEL / 'previews' / png_path.name).exists():
        shutil.copyfile(MODEL / 'previews' / png_path.name, png_path)
    else:
        bpy.ops.render.render(write_still=True)
    with bpy.context.temp_override(id=coll):
        bpy.ops.ed.lib_id_load_custom_preview(filepath=str(png_path))
    data['preview'] = rel(MODEL / 'previews' / png_path.name)

    # 2. Looping Fly animation 320x320 WebP preview (12 frames @ 15fps = 0.80s)
    webp_name = f"{data['name']}_fly.webp"
    webp_dst = S_MODEL / 'previews' / webp_name
    if REUSE_PREVIEWS and (MODEL / 'previews' / webp_name).exists():
        shutil.copyfile(MODEL / 'previews' / webp_name, webp_dst)
    else:
        set_rig_pose(rig, act)
        # Union bounding box across all sampled frames for rock-steady framing
        u_lo = Vector((1e9, 1e9, 1e9))
        u_hi = Vector((-1e9, -1e9, -1e9))
        for f in ANIM_PREVIEW_FRAMES:
            scene.frame_set(f)
            bpy.context.view_layer.update()
            flo, fhi = meshes_bounds(meshes, evaluated=True)
            for k in range(3):
                u_lo[k] = min(u_lo[k], flo[k])
                u_hi[k] = max(u_hi[k], fhi[k])
        u_lo.z = min(u_lo.z, 0.0)
        frame_camera(u_lo, u_hi, include_player=True)
        scene.render.resolution_x = 320
        scene.render.resolution_y = 320
        scene.cycles.samples = 8
        fdir = ANIM_RAW / f"{data['name']}_fly"
        fdir.mkdir(parents=True, exist_ok=True)
        for fi, frame_num in enumerate(ANIM_PREVIEW_FRAMES):
            scene.frame_set(frame_num)
            bpy.context.view_layer.update()
            scene.render.filepath = str(fdir / f'frame_{fi:03d}.png')
            bpy.ops.render.render(write_still=True)
        anims_to_pack = True
        set_rig_pose(rig, None)

    for m in meshes:
        m.hide_render = True
    print('PREVIEW', idx + 1, len(assets), data['name'], flush=True)

if anims_to_pack:
    subprocess.run([python_exe, str(Path(__file__)), '--anim-postprocess',
                    str(ANIM_RAW), str(S_MODEL / 'previews'), str(ANIM_PREVIEW_FPS)], check=True)
    shutil.rmtree(ANIM_RAW)

# Restore library.blend clean state (keep all actions linked to rigs!)
player.matrix_world = player_home
bpy.data.objects.remove(ground, do_unlink=True)
bpy.data.meshes.remove(ground_mesh)
for o in scene.objects:
    if o.type == 'MESH':
        o.hide_render = False
for coll, rig, meshes, act, data in assets:
    set_rig_pose(rig, act)
scene.frame_set(0)
preview.hide_viewport = True
select([assets[0][1]])
for img in bpy.data.images:
    if img.name in textures:
        img.filepath = '//' + Path(os.path.relpath(EXPORT / textures[img.name], MODEL)).as_posix()
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(S_MODEL / 'library.blend'), relative_remap=False)

# --- Item Icons (512x512 transparent outlined PNGs controlled by tools/model/packs/lucky_blocks.json) ---
icon_assets = [(coll, rig, meshes, act, d) for coll, rig, meshes, act, d in assets if d['name'] in set(generated_icons)]
if icon_assets:
    ICON_RAW.mkdir(parents=True, exist_ok=True)
    icon_setup = make_collection('Icon_Setup')
    icon_cam_data = bpy.data.cameras.new('IconCamera')
    icon_cam_data.type = 'ORTHO'
    icon_cam = bpy.data.objects.new('IconCamera', icon_cam_data)
    icon_setup.objects.link(icon_cam)
    scene.camera = icon_cam
    icon_key_data = bpy.data.lights.new('IconKey', 'AREA')
    icon_key_data.energy = 900
    icon_key_data.shape = 'DISK'
    icon_key_data.size = 8
    icon_key = bpy.data.objects.new('IconKey', icon_key_data)
    icon_setup.objects.link(icon_key)
    icon_rim_data = bpy.data.lights.new('IconRim', 'AREA')
    icon_rim_data.energy = 500
    icon_rim_data.shape = 'DISK'
    icon_rim_data.size = 7
    icon_rim = bpy.data.objects.new('IconRim', icon_rim_data)
    icon_setup.objects.link(icon_rim)

    scene.cycles.samples = 24
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 1024
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    enum(scene.render.image_settings, 'file_format', 'PNG')
    enum(scene.render.image_settings, 'color_mode', 'RGBA')
    scene.render.image_settings.color_depth = '8'
    scene.render.image_settings.compression = 35
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0.25
    background.inputs['Color'].default_value = (.72, .78, .86, 1)
    background.inputs['Strength'].default_value = 0.8
    icon_view = Vector((1, -1.6, 1.05)).normalized()
    icon_cam.rotation_euler = (-icon_view).to_track_quat('-Z', 'Y').to_euler()
    rot_q = icon_cam.rotation_euler.to_quaternion()
    icon_right = rot_q @ Vector((1, 0, 0))
    icon_up = rot_q @ Vector((0, 1, 0))

    for ob in scene.objects:
        if ob.type == 'MESH':
            ob.hide_render = True
    for index, (coll, rig, meshes, act, data) in enumerate(icon_assets):
        set_rig_pose(rig, None)
        for m in meshes:
            m.hide_render = False
        bpy.context.view_layer.update()
        lo, hi = meshes_bounds(meshes, evaluated=False)
        pts = box_corners(lo, hi)
        center = (lo + hi) / 2
        width = max((p - center).dot(icon_right) for p in pts) - min((p - center).dot(icon_right) for p in pts)
        height = max((p - center).dot(icon_up) for p in pts) - min((p - center).dot(icon_up) for p in pts)
        extent = max(width, height)
        distance = max(30.0, (hi - lo).length * 4)
        icon_cam.location = center + icon_view * distance
        icon_cam_data.ortho_scale = extent * 1.18
        icon_cam_data.clip_start = 0.01
        icon_cam_data.clip_end = distance * 3
        icon_key.location = center + Vector((-4, -6, 9))
        icon_key.rotation_euler = (center - icon_key.location).to_track_quat('-Z', 'Y').to_euler()
        icon_rim.location = center + Vector((6, 4, 5))
        icon_rim.rotation_euler = (center - icon_rim.location).to_track_quat('-Z', 'Y').to_euler()
        raw_path = ICON_RAW / f"{data['name']}_raw.png"
        scene.render.filepath = str(raw_path)
        bpy.ops.render.render(write_still=True)
        for m in meshes:
            m.hide_render = True
        print('ICON_RAW', index + 1, len(icon_assets), data['name'], flush=True)

    subprocess.run([python_exe, str(Path(__file__)), '--icon-postprocess', str(ICON_RAW), str(S_EXPORT)], check=True)
    expected_icons = {f"{d['name']}_icon.png" for _, _, _, _, d in icon_assets}
    actual_icons = {p.name for p in S_EXPORT.glob('*_icon.png')}
    assert actual_icons == expected_icons, ('Icon outputs differ', sorted(expected_icons ^ actual_icons))
    for _, _, _, _, d in icon_assets:
        d['icon'] = rel(EXPORT / f"{d['name']}_icon.png")
    shutil.rmtree(ICON_RAW)

# --- Catalog, Index HTML & Roblox Readme HTML ---
catalog = {
    'pack': PACK,
    'kind': 'model',
    'title': TITLE,
    'source': rel(SOURCE),
    'source_sha256': sha256(BLEND),
    'tool': rel(Path(__file__)),
    'usage': (
        f'每级包含静置绑定模型 FBX（贴图版与 _vc 顶点色版，已按 Roblox RootPart 规则下移 1 stud 并以 0.01 导出）、'
        f'配套 30fps 飞翔循环骨架动画 _fly.fbx 与 512×512 透明物品图标 _icon.png；'
        f'详见 roblox/model/{PACK}/readme.html，或在 Blender 打开 resource/model/{PACK}/library.blend。'
    ),
    'blender': bpy.app.version_string,
    'reference': rel(REFERENCE),
    'master': rel(MODEL / 'library.blend'),
    'processing': {
        'scale': SCALE,
        'units': 'source authored in Roblox studs (3x3x3 cube + 3-stage wings); rigged FBX exported with global_scale=0.01, -Z forward, Y up, Z shifted -1 stud for Roblox 2x2x1 RootPart (matching D:/blender_models/scripts/roblox_export.py)',
        'axis': 'Blender Z-up facing -Y -> Roblox Y-up facing -Z',
        'pivot': 'Rig Root at ground contact center (Z=0 in rest pose)',
        'rig': '3 rigid MeshParts (_body, _wing_l, _wing_r) bound 100% rigidly to 4 bones (Root -> Body -> Wing_L / Wing_R)',
        'animations': 'per-tier 24-frame (0.8s @ 30fps) seamless looping Fly action exported as rig-only <name>_fly.fbx + 320x320 15fps WebP preview',
        'material': 'shared PixPal_Palette (pixpal.png); <name>.fbx keeps UV + embedded texture, <name>_vc.fbx bakes palette colour into sRGB vertex colour Col with no materials',
    },
    'studio_import': {'scale_unit': 'Stud', 'world_forward': 'Front', 'world_up': 'Top'},
    'textures': [rel(EXPORT / t) for t in textures.values()],
    'assets': [d for _, _, _, _, d in assets],
}
S_CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

cards = []
for _, _, _, _, d in assets:
    img = Path(os.path.relpath(ROOT / d['preview'], MODEL)).as_posix()
    fbx = Path(os.path.relpath(ROOT / d['output'], MODEL)).as_posix()
    fbx_vc = Path(os.path.relpath(ROOT / d['output_vc'], MODEL)).as_posix()
    anim = d['animations'][0]
    anim_fbx = Path(os.path.relpath(ROOT / anim['output'], MODEL)).as_posix()
    anim_webp = Path(os.path.relpath(ROOT / anim['preview'], MODEL)).as_posix()
    icon = Path(os.path.relpath(ROOT / d['icon'], MODEL)).as_posix() if 'icon' in d else None
    search = html.escape(' '.join([d['display_name'], d['name'], d['category']] + d['keywords']))
    thumbs = (f'<img class="sub" src="{icon}" loading="lazy" alt="物品图标" title="512×512 物品图标">' if icon else '') \
        + f'<img class="sub" src="{anim_webp}" loading="lazy" alt="飞翔动图" title="飞翔循环动画预览（0.8s）">'
    cards.append(
        f'<article data-search="{search}">'
        f'<img src="{img}" loading="lazy" alt="{html.escape(d["display_name"])}">'
        f'<div class="thumbs">{thumbs}</div>'
        f'<h2>{html.escape(d["display_name"])}</h2>'
        f'<p>{d["name"]} · {d["category"]}</p>'
        f'<p>{html.escape("、".join(d["keywords"]))}</p>'
        f'<p>{d["triangles"]} tris · {d["parts"]} 部件 · {len(d["bones"])} 骨骼 · '
        + ' × '.join(f'{v:.2f}' for v in d['dimensions']) + ' studs</p>'
        f'<p class="links"><a href="{fbx}">模型 FBX（贴图）</a> · <a href="{fbx_vc}">模型 FBX（顶点色）</a> · '
        f'<a href="{anim_fbx}">飞翔动画 FBX</a>'
        + (f' · <a href="{icon}" download>图标 PNG</a>' if icon else '')
        + f' · <a href="{anim_webp}">飞翔动图</a></p>'
        f'<small>{d["asset_id"]}</small></article>'
    )
readme = Path(os.path.relpath(EXPORT / 'readme.html', MODEL)).as_posix()
page = (
    '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
    '<title>幸运方块素材库（18 级模型与飞翔动画）</title>'
    '<style>body{font:16px system-ui,"Microsoft YaHei",sans-serif;background:#eef2ee;color:#233b32;margin:28px}'
    'header{max-width:1120px;margin:0 auto 28px}input{padding:12px;width:90%;max-width:600px;border:1px solid #cdd8d0;border-radius:8px;font:inherit}'
    '.grid{max-width:1120px;margin:0 auto;display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:20px}'
    'article{background:white;padding:15px;border-radius:12px;border:1px solid #dce5df}article>img{width:100%;border-radius:8px}'
    '.thumbs{display:flex;gap:8px;margin-top:8px}.thumbs img.sub{width:76px;height:76px;object-fit:contain;background:#35433d;border-radius:6px}'
    'h2{font-size:19px;margin:10px 0 4px}p,small{overflow-wrap:anywhere;font-size:13px;margin:4px 0}small{display:block;font-size:11px;color:#65766c;margin-top:10px}a{color:#14684c}</style>'
    f'<header><h1>幸运方块素材库（Lv01–Lv18）</h1>'
    f'<p>{len(assets)} 级带翼刚体骨骼幸运方块 · 来源 <code>source/model/lucky_blocks/lucky_blocks.blend</code> · 每级含模型 FBX、飞翔循环动画 FBX、320×320 飞翔动图与 512×512 物品图标</p>'
    f'<p><a href="library.blend">打开模型库 blend</a> · <a href="{readme}">Roblox 导入说明</a> · <a href="../../../browse.html">全库浏览</a></p>'
    '<input id="search" placeholder="搜索等级、材质、颜色、元素（如：原木、熔岩、寒冰、彩虹、魔龙、皇冠）"></header>'
    '<div class="grid">' + ''.join(cards) + '</div>'
    '<script>document.getElementById("search").addEventListener("input",e=>{let q=e.target.value.toLowerCase();'
    'document.querySelectorAll("article").forEach(a=>a.hidden=!a.dataset.search.toLowerCase().includes(q))})</script></html>'
)
(S_MODEL / 'index.html').write_text(page, encoding='utf-8')

tex_items = ''.join(f'<li><code>{t}</code></li>' for t in textures.values())
readme_page = (
    '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
    '<title>幸运方块（Lv01–Lv18）· Roblox 导入说明</title>'
    '<style>body{margin:0;background:#f4f6f2;color:#18312e;font:16px/1.8 system-ui,"Microsoft YaHei",sans-serif}'
    'main{max-width:920px;margin:auto;padding:40px 30px}article{background:white;border:1px solid #dce5df;border-radius:16px;padding:28px 32px}'
    'code{background:#edf2ed;padding:2px 5px;border-radius:4px}a{color:#176b51}</style></head><body><main>'
    '<p><a href="../../../conventions.html">资源整理规范</a> · <a href="../../../resource/model/lucky_blocks/index.html">浏览本包预览</a></p>'
    f'<article><h1>幸运方块（Lv01–Lv18）· Roblox 导入说明</h1>'
    f'<p>本目录含 {len(assets)} 级刚体骨骼带翼幸运方块，每级包含 4 类交付物（共 {len(assets)} 套），资产清单见 <code>catalog/{PACK}.json</code>：</p>'
    '<ul>'
    '<li><code>&lt;名字&gt;_vc.fbx</code>：<strong>推荐</strong>，静置姿势绑定模型（4 根骨骼 <code>Root → Body → Wing_L / Wing_R</code> + 3 个刚体分件），颜色烘焙进 sRGB 顶点色 <code>Col</code>，无材质贴图、无需额外上传调色板；按 <code>roblox_export.py</code> 规范导出（<code>global_scale=0.01</code>、Z 下移 1 stud 适配 RootPart、<code>-Z</code> 前 / <code>Y</code> 上）。</li>'
    '<li><code>&lt;名字&gt;.fbx</code>：同结构静置绑定模型，保留 UV 与内嵌 <code>pixpal.png</code> 调色板贴图。</li>'
    '<li><code>&lt;名字&gt;_fly.fbx</code>：仅骨架 + 30 fps 24 帧（0.8 秒）无缝循环飞翔动作（无网格）。</li>'
    '<li><code>&lt;名字&gt;_icon.png</code>：512×512 透明背景描边物品图标，可用于背包、商店或抽奖界面。</li>'
    '</ul>'
    '<h2>Studio 导入模型与动画步骤</h2>'
    '<ol>'
    '<li>用 <strong>3D Importer</strong> 导入 <code>&lt;名字&gt;_vc.fbx</code>（或贴图版 <code>&lt;名字&gt;.fbx</code>），保持默认 <code>Scale Unit = Stud</code>、关闭 Ignore Vertex Colors，得到带 <code>Motor6D</code> 与 <code>AnimationController/Animator</code> 的 Model。</li>'
    '<li>打开 <strong>Animation Editor</strong> 选中刚导入的幸运方块 Model，点菜单 <strong>Import → From FBX Animation</strong>，选择对应的 <code>&lt;名字&gt;_fly.fbx</code>，确认开启 <strong>Loop</strong> 后发布为 Roblox 动画资产 ID（或保存为 KeyframeSequence）。</li>'
    '<li>播放动画前：<code>RootPart</code> 按需锚定，其余 <code>_body</code> / <code>_wing_l</code> / <code>_wing_r</code> 保持 <code>Anchored = false</code>（如全部锚定可能导致旧版行为异常，建议按标准仅锚定 RootPart），运行时通过 <code>Animator:LoadAnimation()</code> 循环播放。</li>'
    '</ol>'
    f'<h2>共享贴图</h2><ul>{tex_items}</ul></article></main></body></html>'
)
(S_EXPORT / 'readme.html').write_text(readme_page, encoding='utf-8')

# --- Stage Integrity Checks ---
for _, _, _, _, d in assets:
    assert (S_EXPORT / Path(d['output']).name).exists(), ('missing output', d['output'])
    assert (S_EXPORT / Path(d['output_vc']).name).exists(), ('missing output_vc', d['output_vc'])
    assert (S_MODEL / 'previews' / Path(d['preview']).name).exists(), ('missing preview', d['preview'])
    for anim in d['animations']:
        assert (S_EXPORT / Path(anim['output']).name).exists(), ('missing anim fbx', anim['output'])
        assert (S_MODEL / 'previews' / Path(anim['preview']).name).exists(), ('missing anim webp', anim['preview'])
    if 'icon' in d:
        assert (S_EXPORT / Path(d['icon']).name).exists(), ('missing icon', d['icon'])
for t in textures.values():
    assert (S_EXPORT / t).exists()
assert (S_MODEL / 'library.blend').exists()
assert len(list(S_EXPORT.glob('*_vc.fbx'))) == len(assets)
assert len(list(S_EXPORT.glob('*_fly.fbx'))) == len(assets)
assert len(list(S_EXPORT.glob('*_icon.png'))) == len(icon_assets)

if TRIAL:
    print('STAGE_ONLY', PACK, len(assets), 'assets ->', STAGE, flush=True)
    sys.exit(0)

sys.path.insert(0, str(ROOT / 'tools'))
from publish import publish
publish(dirs=[(S_EXPORT, EXPORT), (S_MODEL, MODEL)], files=[(S_CATALOG, CATALOG)])
import runpy
runpy.run_path(str(ROOT / 'tools/build_browse.py'))['build']()
print('EXPORT_COMPLETE', PACK, len(assets), 'assets', flush=True)
