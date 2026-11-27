"""Blender background entry point for the barbell set (source/model/杠铃). See barbells.html.

blender --background --factory-startup --python-exit-code 1 --python tools/model/parsers/barbells.py [-- --stage-only | --sample N | --pick name,name | --reuse-previews]
Reads source/model/杠铃/barbells.blend (12 objects, one per asset: barbells of levels 1 to 12, sharing one palette packed in
the blend as PixPal_Palette, with no file of its own in the source folder) and writes resource/model/barbells/,
roblox/model/barbells/ and catalog/barbells.json, built in tools/work/barbells/stage/ and published at once
(tools/publish.py). --stage-only, --sample and --pick build the stage only (a trial), --sample N on N assets spread
through the pack, --pick on the named ones.
"""
import html, json, math, os, re, shutil, subprocess, sys
from pathlib import Path


def postprocess_icons(raw_dir, output_dir):
    """Turn this package's transparent 1024 px renders into the approved 512 px item icons."""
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


if '--icon-postprocess' in sys.argv:
    i = sys.argv.index('--icon-postprocess')
    postprocess_icons(sys.argv[i + 1], sys.argv[i + 2])
    sys.exit(0)

import bpy, bmesh
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
REFERENCE = ROOT / 'tools/model/reference.blend'
SOURCE = ROOT / 'source/model/杠铃'
BLEND = SOURCE / 'barbells.blend'
PACK = 'barbells'
TITLE = 'Barbells Lv01-12'
CONFIG = ROOT / 'tools/model/packs' / f'{PACK}.json'
MODEL = ROOT / 'resource/model' / PACK
# --reuse-previews: take the published previews instead of rendering them again (the models must be unchanged)
REUSE_PREVIEWS = '--reuse-previews' in sys.argv
EXPORT = ROOT / 'roblox/model' / PACK
CATALOG = ROOT / 'catalog' / f'{PACK}.json'
SCALE = 1.0  # one scale for the whole pack: the source's own size, bars ~10 studs long against the 5.719-stud player
STAGE_ONLY = '--stage-only' in sys.argv
SAMPLE = int(sys.argv[sys.argv.index('--sample') + 1]) if '--sample' in sys.argv else 0
PICK = sys.argv[sys.argv.index('--pick') + 1].split(',') if '--pick' in sys.argv else []
TRIAL = STAGE_ONLY or SAMPLE or PICK  # build the stage only, publish nothing
STAGE = ROOT / 'tools/work' / PACK / 'stage'
S_MODEL, S_EXPORT, S_CATALOG = STAGE / 'resource', STAGE / 'roblox', STAGE / 'catalog.json'
ICON_RAW = STAGE / '_icon_raw'
shutil.rmtree(STAGE, ignore_errors=True)
for p in [S_EXPORT, S_MODEL / 'previews']:
    p.mkdir(parents=True)

# Source object -> (name, Chinese name, category, keywords). Names never change once published.
names = {
 'Barbell_Lv01': ('barbell_lv01', '面包杠铃（1 级）', 'Prop/Training', ['杠铃', '举重', '健身', '力量训练', '器械', '面包', '食物', '橙色']),
 'Barbell_Lv02': ('barbell_lv02', '西瓜杠铃（2 级）', 'Prop/Training', ['杠铃', '举重', '健身', '力量训练', '器械', '西瓜', '水果', '绿色']),
 'Barbell_Lv03': ('barbell_lv03', '纸杯蛋糕杠铃（3 级）', 'Prop/Training', ['杠铃', '举重', '健身', '力量训练', '器械', '纸杯蛋糕', '甜品', '紫色']),
 'Barbell_Lv04': ('barbell_lv04', '汉堡杠铃（4 级）', 'Prop/Training', ['杠铃', '举重', '健身', '力量训练', '器械', '汉堡', '食物', '快餐']),
 'Barbell_Lv05': ('barbell_lv05', '小黄鸭杠铃（5 级）', 'Prop/Training', ['杠铃', '举重', '健身', '力量训练', '器械', '小黄鸭', '鸭子', '黄色']),
 'Barbell_Lv06': ('barbell_lv06', '蘑菇杠铃（6 级）', 'Prop/Training', ['杠铃', '举重', '健身', '力量训练', '器械', '蘑菇', '红色', '植物']),
 'Barbell_Lv07': ('barbell_lv07', '鲨鱼杠铃（7 级）', 'Prop/Training', ['杠铃', '举重', '健身', '力量训练', '器械', '鲨鱼', '海洋', '蓝色']),
 'Barbell_Lv08': ('barbell_lv08', '章鱼杠铃（8 级）', 'Prop/Training', ['杠铃', '举重', '健身', '力量训练', '器械', '章鱼', '海洋', '紫色']),
 'Barbell_Lv09': ('barbell_lv09', '日月杠铃（9 级）', 'Prop/Training', ['杠铃', '举重', '健身', '力量训练', '器械', '太阳', '月亮', '星空']),
 'Barbell_Lv10': ('barbell_lv10', '行星杠铃（10 级）', 'Prop/Training', ['杠铃', '举重', '健身', '力量训练', '器械', '行星', '土星', '火箭', '太空']),
 'Barbell_Lv11': ('barbell_lv11', '宝箱杠铃（11 级）', 'Prop/Training', ['杠铃', '举重', '健身', '力量训练', '器械', '宝箱', '宝藏', '金色']),
 'Barbell_Lv12': ('barbell_lv12', '恐龙蛋杠铃（12 级）', 'Prop/Training', ['杠铃', '举重', '健身', '力量训练', '器械', '恐龙', '恐龙蛋', '破壳', '紫色']),
}
assert len({n[0] for n in names.values()}) == len(names), 'Duplicate names'
assert all(len(n[3]) >= 3 for n in names.values()), 'At least 3 keywords per asset'
config = json.loads(CONFIG.read_text(encoding='utf-8')) if CONFIG.exists() else {}
generated_icons = config.get('generated_icons', [])
assert isinstance(generated_icons, list) and all(isinstance(n, str) for n in generated_icons), \
    'generated_icons must be a list of asset names'
assert len(generated_icons) == len(set(generated_icons)), 'Duplicate name in generated_icons'
all_asset_names = {n[0] for n in names.values()}
assert set(generated_icons) <= all_asset_names, ('Unknown name in generated_icons', sorted(set(generated_icons) - all_asset_names))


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
                assert img.packed_file.data[1:4] == b'PNG', f'image {img.name} is not a PNG'
                path = S_EXPORT / 'pixpal.png'  # the blend's own name for it; the source folder has no such file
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

# Item icons selected by tools/model/packs/barbells.json. Render large and transparent in Blender; this same package
# parser then invokes system Python for the approved premultiplied resize and rounded silhouette outline.
icon_assets = [(o, d) for o, d in assets if o.name in set(generated_icons)]
if icon_assets:
    ICON_RAW.mkdir(parents=True, exist_ok=True)
    icon_setup = collection('Icon_Setup')
    icon_cam_data = bpy.data.cameras.new('IconCamera'); icon_cam_data.type = 'ORTHO'
    icon_cam = bpy.data.objects.new('IconCamera', icon_cam_data); icon_setup.objects.link(icon_cam)
    scene.camera = icon_cam
    icon_key_data = bpy.data.lights.new('IconKey', 'AREA'); icon_key_data.energy = 900
    icon_key_data.shape = 'DISK'; icon_key_data.size = 8
    icon_key = bpy.data.objects.new('IconKey', icon_key_data); icon_setup.objects.link(icon_key)
    icon_rim_data = bpy.data.lights.new('IconRim', 'AREA'); icon_rim_data.energy = 500
    icon_rim_data.shape = 'DISK'; icon_rim_data.size = 7
    icon_rim = bpy.data.objects.new('IconRim', icon_rim_data); icon_setup.objects.link(icon_rim)
    scene.cycles.samples = 24
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1024; scene.render.resolution_y = 1024
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    enum(scene.render.image_settings, 'file_format', 'PNG')
    enum(scene.render.image_settings, 'color_mode', 'RGBA')
    scene.render.image_settings.color_depth = '8'
    scene.render.image_settings.compression = 35
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = .25
    background.inputs['Color'].default_value = (.72, .78, .86, 1)
    background.inputs['Strength'].default_value = .8
    icon_view = Vector((1, -1.6, 1.05)).normalized()
    icon_cam.rotation_euler = (-icon_view).to_track_quat('-Z', 'Y').to_euler()
    for ob in scene.objects:
        if ob.type == 'MESH':
            ob.hide_render = True
    for index, (o, data) in enumerate(icon_assets):
        o.hide_render = False
        bpy.context.view_layer.update()
        points = corners(o)
        center = sum(points, Vector()) / len(points)
        rotation = icon_cam.rotation_euler.to_quaternion()
        icon_right = rotation @ Vector((1, 0, 0))
        icon_up = rotation @ Vector((0, 1, 0))
        width = max((p - center).dot(icon_right) for p in points) - min((p - center).dot(icon_right) for p in points)
        height = max((p - center).dot(icon_up) for p in points) - min((p - center).dot(icon_up) for p in points)
        extent = max(width, height)
        lo, hi = bounds(o)
        distance = max(30.0, (hi - lo).length * 4)
        icon_cam.location = center + icon_view * distance
        icon_cam_data.ortho_scale = extent * 1.18
        icon_cam_data.clip_start = .01; icon_cam_data.clip_end = distance * 3
        icon_key.location = center + Vector((-4, -6, 9))
        icon_key.rotation_euler = (center - icon_key.location).to_track_quat('-Z', 'Y').to_euler()
        icon_rim.location = center + Vector((6, 4, 5))
        icon_rim.rotation_euler = (center - icon_rim.location).to_track_quat('-Z', 'Y').to_euler()
        raw_path = ICON_RAW / f'{o.name}_raw.png'
        scene.render.filepath = str(raw_path)
        bpy.ops.render.render(write_still=True)
        o.hide_render = True
        print('ICON_RAW', index + 1, len(icon_assets), o.name, flush=True)

    python = shutil.which('python')
    assert python, 'System Python is required to post-process item icons (Pillow, NumPy and OpenCV)'
    subprocess.run([python, str(Path(__file__)), '--icon-postprocess', str(ICON_RAW), str(S_EXPORT)], check=True)
    expected_icons = {f'{o.name}_icon.png' for o, d in icon_assets}
    actual_icons = {p.name for p in S_EXPORT.glob('*_icon.png')}
    assert actual_icons == expected_icons, ('Icon outputs differ', sorted(expected_icons ^ actual_icons))
    for o, data in icon_assets:
        data['icon'] = rel(EXPORT / f'{o.name}_icon.png')
    shutil.rmtree(ICON_RAW)

catalog = {'pack': PACK, 'kind': 'model', 'title': TITLE, 'source': rel(SOURCE), 'tool': rel(Path(__file__)),
           'usage': f'FBX 按 roblox/model/{PACK}/readme.html 的设置导入 Studio（Scale Unit = Stud）；'
                    f'或在 Blender 中打开 resource/model/{PACK}/library.blend，从资产浏览器拖用。',
           'blender': bpy.app.version_string, 'reference': rel(REFERENCE), 'master': rel(MODEL / 'library.blend'),
           'processing': {'scale': SCALE, 'units': 'whole pack x1: the source size, bars ~10 studs long', 'axis': 'Blender source, Z-up, no rotation',
                          'pivot': 'bottom 1% support-band center', 'material': 'palette pixpal.png from the blend, embedded and beside the FBX; the _vc.fbx takes the palette colour per face corner'},
           'studio_import': {'scale_unit': 'Stud', 'world_forward': 'Front', 'world_up': 'Top'},
           'textures': [rel(EXPORT / t) for t in textures.values()],
           'assets': [d for o, d in assets]}
S_CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding='utf-8')

cards = []
for o, d in assets:
    img = Path(os.path.relpath(ROOT / d['preview'], MODEL)).as_posix()
    fbx = Path(os.path.relpath(ROOT / d['output'], MODEL)).as_posix()
    icon = Path(os.path.relpath(ROOT / d['icon'], MODEL)).as_posix() if 'icon' in d else None
    search = html.escape(' '.join([d['display_name'], o.name, d['category']] + d['keywords']))
    cards.append(f'<article data-search="{search}"><img src="{img}" loading="lazy">'
                 + (f'<img class="item-icon" src="{icon}" loading="lazy" alt="物品图标">' if icon else '')
                 + f'<h2>{html.escape(d["display_name"])}</h2>'
                 f'<p>{o.name} · {d["category"]}</p><p>{html.escape("、".join(d["keywords"]))}</p><p>{d["triangles"]} triangles · '
                 + ' × '.join(f'{v:.2f}' for v in d['dimensions']) + f'</p><a href="{fbx}">FBX（贴图）</a> · <a href="{fbx[:-4]}_vc.fbx">FBX（顶点色）</a>'
                 + (f' · <a href="{icon}" download>图标 PNG</a>' if icon else '')
                 + f'<small>{d["asset_id"]}</small></article>')
readme = Path(os.path.relpath(EXPORT / 'readme.html', MODEL)).as_posix()
page = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>杠铃素材库</title>'
        '<style>body{font:16px system-ui;background:#eef2ee;color:#233b32;margin:28px}header{max-width:1000px;margin:0 auto 30px}input{padding:12px;width:90%;max-width:600px}'
        '.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:20px}article{background:white;padding:15px;border-radius:12px}img{width:100%;border-radius:8px}'
        'img.item-icon{width:72px;height:72px;object-fit:contain;background:#35433d;margin-top:7px}'
        'h2{font-size:20px}p,small{overflow-wrap:anywhere}small{display:block;font-size:11px;color:#65766c;margin-top:12px}a{color:#14684c}</style>'
        f'<header><h1>杠铃素材库</h1><p>{len(assets)} 件 · 来源 source/model/杠铃（barbells.blend） · 每个 FBX 在自身落脚原点 · 模型库包含人物与单位方块</p>'
        '<p>尺寸顺序：Blender X / Y / Z，按项目 stud 比例（整包保持源尺寸：长约 10 stud，比人物长不少）。预览按单件自动取景，不代表相同缩放。导入时 Scale Unit 选择 Stud。</p>'
        f'<p><a href="library.blend">打开模型库 blend</a> · <a href="{readme}">Roblox 导入说明</a></p>'
        '<input id="search" placeholder="搜索中文名、关键词、英文名或类别"></header><div class="grid">' + ''.join(cards) +
        '</div><script>document.getElementById("search").addEventListener("input",e=>{let q=e.target.value.toLowerCase();'
        'document.querySelectorAll("article").forEach(a=>a.hidden=!a.dataset.search.toLowerCase().includes(q))})</script></html>')
(S_MODEL / 'index.html').write_text(page, encoding='utf-8')

tex_items = ''.join(f'<li><code>{t}</code></li>' for t in textures.values())
readme_page = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
               '<title>杠铃 · Roblox 导入说明</title><style>body{margin:0;background:#f4f6f2;color:#18312e;font:16px/1.8 system-ui,"Microsoft YaHei",sans-serif}'
               'main{max-width:900px;margin:auto;padding:40px 30px}code{background:#edf2ed;padding:2px 5px;border-radius:4px}</style></head><body><main>'
               f'<h1>杠铃 · Roblox 导入说明</h1><p>本目录含 {len(assets)} 件杠铃，每件有两个 FBX、一个 512×512 透明背景物品图标，另有共用调色板贴图。资产清单见 <code>catalog/{PACK}.json</code>，预览见 <code>resource/model/{PACK}/index.html</code>。</p>'
               '<p>资源库只负责整理和查找，不上传。上传和 ID 管理由游戏工程负责。</p>'
               '<p>每件有两个 FBX，颜色相同：<code>&lt;名字&gt;.fbx</code> 带 UV 和调色板贴图；<code>&lt;名字&gt;_vc.fbx</code> 把颜色烘焙进顶点色，不带材质和贴图，导入后不用再上传或绑定贴图。物品图标为同名 <code>&lt;名字&gt;_icon.png</code>，与模型一起复制到游戏工程。</p><h2>Studio 导入</h2><ol><li>用 3D 导入器导入需要的 FBX。</li><li>Scale Unit 选 <strong>Stud</strong>，World Forward 选 <strong>Front</strong>，World Up 选 <strong>Top</strong>。</li>'
               '<li>FBX 已内嵌贴图；如未识别颜色，用本目录的贴图作为基础色。</li><li>检查尺寸、颜色、底部位置和朝向，再按需要设置 Anchored 和碰撞。</li></ol>'
               f'<h2>贴图</h2><ul>{tex_items}</ul></main></body></html>')
(S_EXPORT / 'readme.html').write_text(readme_page, encoding='utf-8')

# Check the stage before anything published is touched.
for o, d in assets:
    for key, folder in (('output', S_EXPORT), ('preview', S_MODEL / 'previews')):
        assert (folder / Path(d[key]).name).exists(), ('not built', d[key])
    if 'icon' in d:
        assert (S_EXPORT / Path(d['icon']).name).exists(), ('not built', d['icon'])
for t in textures.values():
    assert (S_EXPORT / t).exists()
assert (S_MODEL / 'library.blend').exists()
assert len([q for q in S_EXPORT.glob('*.fbx') if not q.stem.endswith('_vc')]) == len(list(S_EXPORT.glob('*_vc.fbx'))) == len(assets) == len(keep)
assert len(list(S_EXPORT.glob('*_icon.png'))) == len(icon_assets)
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
