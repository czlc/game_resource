"""Blender background entry point for the C1871 low poly trees pack. See lowpoly_trees.html.

blender --background --factory-startup --python-exit-code 1 --python tools/model/parsers/lowpoly_trees.py
Reads source/model/C1871_Blend_S060/Blend_C1871/Blend_S060.blend (74 objects, one per asset, named
tree.NNN) and writes resource/model/lowpoly_trees/, roblox/model/lowpoly_trees/ and
catalog/lowpoly_trees.json, built in tools/work/lowpoly_trees/stage/ and published at once (tools/publish.py).
"""
import html, json, math, os, re, shutil, sys
from pathlib import Path
import bpy, bmesh
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
REFERENCE = ROOT / 'tools/model/reference.blend'
SOURCE = ROOT / 'source/model/C1871_Blend_S060'
BLEND = SOURCE / 'Blend_C1871/Blend_S060.blend'
TEXTURE = SOURCE / 'Blend_C1871/textures/world001.png'
PACK = 'lowpoly_trees'
TITLE = 'C1871 Low Poly Trees'
MODEL = ROOT / 'resource/model' / PACK
# --reuse-previews: take the published previews instead of rendering them again (the models must be unchanged)
REUSE_PREVIEWS = '--reuse-previews' in sys.argv
EXPORT = ROOT / 'roblox/model' / PACK
CATALOG = ROOT / 'catalog' / f'{PACK}.json'
SCALE = 30.0  # one scale for the whole pack: a big tree (~1 unit) becomes ~30 studs (~10 m); its flowers and mushrooms
             # (~0.03) then come out ~1 stud beside the 5.719-stud player, so the pack is roughly to real proportions
STAGE = ROOT / 'tools/work' / PACK / 'stage'
S_MODEL, S_EXPORT, S_CATALOG = STAGE / 'resource', STAGE / 'roblox', STAGE / 'catalog.json'
shutil.rmtree(STAGE, ignore_errors=True)
for p in [S_EXPORT, S_MODEL / 'previews']:
    p.mkdir(parents=True)

# Source object -> (name, Chinese name, category, keywords). Names never change once published.
names = {
 'tree': ('leaf_tree_001', '阔叶树 黄绿 宽冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '黄绿', '宽冠']),
 'tree.001': ('leaf_tree_002', '阔叶树 浅绿 圆冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '浅绿', '圆冠']),
 'tree.002': ('thin_tree_001', '细枝小树', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '细枝', '稀疏', '小树']),
 'tree.003': ('leaf_tree_003', '阔叶树 绿 圆冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '绿色', '圆冠']),
 'tree.004': ('leaf_tree_004', '阔叶树 深绿 圆冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '深绿', '圆冠']),
 'tree.005': ('leaf_tree_005', '阔叶树 黄绿 伞冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '黄绿', '伞形']),
 'tree.006': ('leaf_tree_006', '黄叶树', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '黄色', '秋天', '金黄']),
 'tree.007': ('leaf_tree_007', '阔叶树 绿 细高', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '绿色', '细高']),
 'tree.008': ('leaf_tree_008', '阔叶树 绿 茂密', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '绿色', '茂密']),
 'tree.009': ('leaf_tree_009', '阔叶树 绿 平顶', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '绿色', '平顶', '宽冠']),
 'tree.010': ('leaf_tree_010', '阔叶树 深绿 高', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '深绿', '高大']),
 'tree.011': ('leaf_tree_011', '阔叶树 黄绿 不规则', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '黄绿', '茂密']),
 'tree.012': ('leaf_tree_012', '阔叶树 黄绿 锥形', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '黄绿', '锥形']),
 'tree.013': ('leaf_tree_013', '阔叶树 深绿 宽冠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '深绿', '宽冠', '大树']),
 'tree.015': ('leaf_tree_014', '阔叶树 绿 层叠', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '绿色', '层叠']),
 'tree.016': ('leaf_tree_015', '阔叶树 深绿 圆冠 高', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '深绿', '圆冠']),
 'tree.017': ('mushroom_red_001', '红蘑菇 01', 'Nature/Mushroom', ['蘑菇', '红蘑菇', '菌类', '森林', '植物']),
 'tree.018': ('mushroom_red_002', '红蘑菇 02', 'Nature/Mushroom', ['蘑菇', '红蘑菇', '菌类', '森林', '植物']),
 'tree.019': ('leaf_tree_016', '阔叶树 黄绿 高', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '黄绿', '高大']),
 'tree.020': ('thin_tree_002', '细枝高树', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '细枝', '稀疏', '细高']),
 'tree.021': ('dead_tree_001', '枯树', 'Nature/Tree', ['树', '枯树', '死树', '秃树', '荒野']),
 'tree.022': ('tree_stump_001', '树桩 大', 'Nature/Wood', ['树桩', '木头', '砍伐', '森林', '树根']),
 'tree.023': ('pine_tree_001', '针叶树 黄绿 矮', 'Nature/Tree', ['树', '针叶树', '松树', '杉树', '森林', '黄绿', '矮']),
 'tree.024': ('pine_tree_002', '针叶灌木 黄绿', 'Nature/Tree', ['树', '针叶树', '松树', '杉树', '森林', '黄绿', '灌木', '锥形']),
 'tree.025': ('leaf_tree_017', '阔叶树 绿 圆冠 粗干', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '绿色', '圆冠', '粗壮']),
 'tree.026': ('leaf_tree_018', '阔叶树 浅绿 稀疏', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '浅绿', '稀疏']),
 'tree.027': ('leaf_tree_019', '阔叶树 绿 稀疏', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '绿色', '稀疏']),
 'tree.028': ('leaf_tree_020', '小阔叶树 绿', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '绿色', '小树', '矮']),
 'tree.029': ('leaf_tree_021', '阔叶树 黄绿 中', 'Nature/Tree', ['树', '阔叶树', '树木', '森林', '植物', '黄绿', '中等']),
 'tree.030': ('mushroom_brown_001', '棕蘑菇', 'Nature/Mushroom', ['蘑菇', '棕蘑菇', '菌类', '森林', '植物']),
 'tree.031': ('flower_yellow_tall', '黄花 高茎', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '黄色', '高茎']),
 'tree.032': ('flower_group_001', '花丛（黄红蓝）', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '花丛', '多色', '黄色', '红色']),
 'tree.033': ('log_001', '原木 粗', 'Nature/Wood', ['原木', '木头', '树干', '倒木', '森林']),
 'tree.034': ('flower_blue_001', '蓝花', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '蓝色']),
 'tree.035': ('tree_stump_002', '树桩 小', 'Nature/Wood', ['树桩', '木头', '砍伐', '森林', '树根']),
 'tree.036': ('mushroom_red_003', '红蘑菇 03', 'Nature/Mushroom', ['蘑菇', '红蘑菇', '菌类', '森林', '植物']),
 'tree.037': ('flower_red_001', '红花', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '红色']),
 'tree.038': ('flower_purple_001', '紫花', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '紫色']),
 'tree.039': ('flower_red_tall', '红花 高茎', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '红色', '高茎']),
 'tree.040': ('flower_blue_tall', '蓝花 高茎', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '蓝色', '高茎']),
 'tree.041': ('palm_tree_001', '棕榈树', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '海边']),
 'tree.042': ('palm_tree_002', '弯曲棕榈树', 'Nature/Tree', ['树', '棕榈树', '椰子树', '热带', '弯曲']),
 'tree.043': ('cactus_001', '仙人掌 高', 'Nature/Plant', ['仙人掌', '沙漠', '多肉', '植物', '刺']),
 'tree.044': ('cactus_002', '仙人掌 开花', 'Nature/Plant', ['仙人掌', '沙漠', '开花', '植物', '刺']),
 'tree.045': ('cactus_003', '团状仙人掌 开花', 'Nature/Plant', ['仙人掌', '沙漠', '开花', '多肉', '植物']),
 'tree.046': ('pine_tree_003', '针叶树 浅绿 塔形', 'Nature/Tree', ['树', '针叶树', '松树', '杉树', '森林', '浅绿', '塔形']),
 'tree.047': ('pine_tree_004', '云杉 绿', 'Nature/Tree', ['树', '针叶树', '松树', '杉树', '森林', '云杉', '绿色']),
 'tree.048': ('pine_tree_005', '针叶树 半秃', 'Nature/Tree', ['树', '针叶树', '松树', '杉树', '森林', '稀疏', '枯枝']),
 'tree.049': ('pine_tree_006', '针叶树 黄绿 高', 'Nature/Tree', ['树', '针叶树', '松树', '杉树', '森林', '黄绿', '高']),
 'tree.050': ('pine_tree_007', '针叶树 浅绿', 'Nature/Tree', ['树', '针叶树', '松树', '杉树', '森林', '浅绿']),
 'tree.051': ('pine_tree_008', '针叶灌木 黄绿 圆锥', 'Nature/Tree', ['树', '针叶树', '松树', '杉树', '森林', '黄绿', '灌木', '圆锥']),
 'tree.052': ('pine_tree_009', '云杉 绿 矮', 'Nature/Tree', ['树', '针叶树', '松树', '杉树', '森林', '云杉', '绿色', '矮']),
 'tree.053': ('log_002', '原木 细长', 'Nature/Wood', ['原木', '木头', '树干', '倒木', '细长']),
 'tree.054': ('grass_001', '草丛 01', 'Nature/Grass', ['草', '草丛', '杂草', '植物', '地面']),
 'tree.055': ('grass_002', '草丛 02', 'Nature/Grass', ['草', '草丛', '杂草', '植物', '地面']),
 'tree.056': ('grass_003', '草丛 03', 'Nature/Grass', ['草', '草丛', '杂草', '植物', '地面']),
 'tree.057': ('grass_004', '草丛 04', 'Nature/Grass', ['草', '草丛', '杂草', '植物', '地面']),
 'tree.058': ('flower_white_cup_001', '白色杯形花 01', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '白色', '杯形']),
 'tree.059': ('flower_red_cup', '红色杯形花', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '红色', '杯形']),
 'tree.060': ('flower_purple_cup_001', '紫色杯形花 01', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '紫色', '杯形']),
 'tree.061': ('flower_teal_cup_001', '青色杯形花 01', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '青色', '杯形']),
 'tree.062': ('flower_white_cup_002', '白色杯形花 02', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '白色', '杯形']),
 'tree.063': ('flower_blue_cup', '蓝色杯形花', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '蓝色', '杯形']),
 'tree.064': ('flower_yellow_cup_001', '淡黄杯形花 01', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '淡黄', '杯形']),
 'tree.065': ('flower_crimson_cup', '深红杯形花', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '红色', '深红', '杯形']),
 'tree.066': ('flower_purple_cup_002', '紫色杯形花 02', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '紫色', '杯形']),
 'tree.067': ('flower_pink_cup', '粉白杯形花', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '粉色', '粉白', '杯形']),
 'tree.068': ('flower_white_cup_003', '白色杯形花 03', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '白色', '杯形']),
 'tree.069': ('flower_lightblue_cup', '浅蓝杯形花', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '浅蓝', '杯形']),
 'tree.070': ('flower_white_cup_004', '白色杯形花 04', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '白色', '灰白', '杯形']),
 'tree.071': ('flower_teal_cup_002', '青色杯形花 02', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '青色', '杯形']),
 'tree.072': ('flower_yellow_cup_002', '淡黄杯形花 02', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '淡黄', '杯形']),
 'tree.073': ('grass_005', '草丛 05', 'Nature/Grass', ['草', '草丛', '杂草', '植物', '茂密']),
 'tree.074': ('flower_white_cup_005', '白色杯形花 05', 'Nature/Flower', ['花', '花朵', '植物', '小花', '装饰', '白色', '杯形']),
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
           'processing': {'scale': SCALE, 'units': 'whole pack x30: big trees ~30 studs, flowers ~1 stud', 'axis': 'Blender source, Z-up, no rotation',
                          'pivot': 'bottom 1% support-band center', 'material': 'source palette world001.png, embedded and beside the FBX'},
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
page = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>低多边形树木素材库</title>'
        '<style>body{font:16px system-ui;background:#eef2ee;color:#233b32;margin:28px}header{max-width:1000px;margin:0 auto 30px}input{padding:12px;width:90%;max-width:600px}'
        '.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:20px}article{background:white;padding:15px;border-radius:12px}img{width:100%;border-radius:8px}'
        'h2{font-size:20px}p,small{overflow-wrap:anywhere}small{display:block;font-size:11px;color:#65766c;margin-top:12px}a{color:#14684c}</style>'
        f'<header><h1>低多边形树木素材库</h1><p>{len(assets)} 件 · 来源 C1871_Blend_S060 · 每个 FBX 在自身落脚原点 · 模型库包含人物与单位方块</p>'
        '<p>尺寸顺序：Blender X / Y / Z，按项目 stud 比例（整包统一放大 30 倍：大树约 30 stud，花草约 1 stud，接近现实比例）。预览按单件自动取景，不代表相同缩放。导入时 Scale Unit 选择 Stud。</p>'
        f'<p><a href="library.blend">打开模型库 blend</a> · <a href="{readme}">Roblox 导入说明</a></p>'
        '<input id="search" placeholder="搜索中文名、关键词、英文名或类别"></header><div class="grid">' + ''.join(cards) +
        '</div><script>document.getElementById("search").addEventListener("input",e=>{let q=e.target.value.toLowerCase();'
        'document.querySelectorAll("article").forEach(a=>a.hidden=!a.dataset.search.toLowerCase().includes(q))})</script></html>')
(S_MODEL / 'index.html').write_text(page, encoding='utf-8')

tex_items = ''.join(f'<li><code>{t}</code></li>' for t in textures.values())
readme_page = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
               '<title>低多边形树木 · Roblox 导入说明</title><style>body{margin:0;background:#f4f6f2;color:#18312e;font:16px/1.8 system-ui,"Microsoft YaHei",sans-serif}'
               'main{max-width:900px;margin:auto;padding:40px 30px}code{background:#edf2ed;padding:2px 5px;border-radius:4px}</style></head><body><main>'
               f'<h1>低多边形树木 · Roblox 导入说明</h1><p>本目录含 {len(assets)} 个 FBX（每件一个，位于自身落脚原点）和调色板贴图。资产清单见 <code>catalog/{PACK}.json</code>，预览见 <code>resource/model/{PACK}/index.html</code>。</p>'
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
