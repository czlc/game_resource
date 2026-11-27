"""Blender background entry point. See nature_lite.html."""
import argparse, html, json, math, os, shutil, sys
from pathlib import Path
import bpy, bmesh
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
parser = argparse.ArgumentParser()
# reference player and 1-stud block, kept in the repository (made by tools/model/make_reference.py)
parser.add_argument('--reference', default=str(ROOT / 'tools/model/reference.blend'))
parser.add_argument('--reuse-previews', action='store_true')  # read below as REUSE_PREVIEWS
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
SOURCE = ROOT / 'source/model/LowPolyNaturePackLite'
MODEL = ROOT / 'resource/model/nature_lite'
# --reuse-previews: take the published previews instead of rendering them again (the models must be unchanged)
REUSE_PREVIEWS = '--reuse-previews' in sys.argv
EXPORT = ROOT / 'roblox/model/nature_lite'
CATALOG = ROOT / 'catalog/nature_lite.json'
PACK = 'nature_lite'
# Full re-export, built into a stage folder first; the published outputs are only replaced once the
# whole pack has been built and checked (tools/publish.py), so a failure leaves the last good
# version in place. History is kept by git, not by batch folders.
STAGE = ROOT / 'tools/work' / PACK / 'stage'
S_MODEL, S_EXPORT, S_CATALOG = STAGE / 'resource', STAGE / 'roblox', STAGE / 'catalog.json'
shutil.rmtree(STAGE, ignore_errors=True)
for p in [S_EXPORT, S_MODEL / 'previews']:
    p.mkdir(parents=True)

def rel(p):
    return Path(p).relative_to(ROOT).as_posix()

def write_json(p, value):
    tmp = p.with_suffix(p.suffix + '.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(tmp, p)

def enum(owner, name, value):
    # Check API enums instead of silently selecting a different setting.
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

# Asset ID is PACK/name. Keep a published name unchanged even if the source file is renamed.
# Source stem -> (name, Chinese name, category, keywords).
names = {
 'branch01':           ('branch_001', '树枝', 'Nature/Wood', ['树枝', '枯枝', '木头', '棕色', '森林']),
 'bush_berries_blue':  ('berry_bush_blue', '蓝莓灌木', 'Nature/Bush', ['灌木', '浆果', '蓝莓', '树丛', '绿色', '蓝色']),
 'bush_berries_empty': ('berry_bush_empty', '无果灌木', 'Nature/Bush', ['灌木', '树丛', '草丛', '绿色', '森林']),
 'bush_berries_red':   ('berry_bush_red', '红莓灌木', 'Nature/Bush', ['灌木', '浆果', '红莓', '野果', '绿色', '红色']),
 'dead_tree':          ('dead_tree_001', '枯树 01', 'Nature/Tree', ['枯树', '干树', '死树', '树干', '棕色', '荒野']),
 'tree_dead01':        ('dead_tree_002', '枯树 02', 'Nature/Tree', ['枯树', '干树', '死树', '断枝', '棕色', '荒野']),
 'tree01':             ('leaf_tree_001', '阔叶树', 'Nature/Tree', ['大树', '阔叶树', '绿树', '树冠', '森林', '绿色']),
 'pine01':             ('pine_tree_001', '松树', 'Nature/Tree', ['松树', '针叶树', '冷杉', '大树', '森林', '绿色']),
 'fence':              ('wood_fence_001', '木栅栏', 'Prop/Fence', ['栅栏', '围栏', '篱笆', '木头', '棕色', '护栏']),
 'flower02_orange':    ('flower_orange', '橙花', 'Nature/Flower', ['花', '小花', '花朵', '野花', '橙色', '草地']),
 'flower02_pink':      ('flower_pink', '粉花', 'Nature/Flower', ['花', '小花', '花朵', '野花', '粉色', '草地']),
 'flower02_yellow':    ('flower_yellow', '黄花', 'Nature/Flower', ['花', '小花', '花朵', '野花', '黄色', '草地']),
 'grass01':            ('grass_001', '草丛 01', 'Nature/Grass', ['草', '杂草', '草丛', '青草', '绿色', '草地']),
 'grass03':            ('grass_002', '草丛 02', 'Nature/Grass', ['草', '青草', '小草', '草叶', '绿色', '草地']),
 'grass_array01':      ('grass_patch_001', '成片草丛', 'Nature/Grass', ['草丛', '野草', '茂密', '青草', '绿色', '草地']),
 'hat_mushroom_brown': ('wide_mushroom_brown', '宽帽棕蘑菇', 'Nature/Mushroom', ['蘑菇', '菌子', '香菇', '棕色', '森林']),
 'hat_mushroom_red':   ('wide_mushroom_red', '宽帽红蘑菇', 'Nature/Mushroom', ['蘑菇', '红蘑菇', '毒蘑菇', '菌子', '红色', '森林']),
 'mushrooom01_brown':  ('mushroom_brown', '棕蘑菇', 'Nature/Mushroom', ['蘑菇', '小蘑菇', '菌子', '棕色', '森林']),
 'mushrooom01_red':    ('mushroom_red', '红蘑菇', 'Nature/Mushroom', ['蘑菇', '红蘑菇', '毒蘑菇', '小蘑菇', '红色', '森林']),
 'hills01':            ('hills_001', '丘陵 01', 'Nature/Terrain', ['丘陵', '草地', '地形', '山坡', '绿色', '地表']),
 'hills02':            ('hills_002', '丘陵 02', 'Nature/Terrain', ['草地', '丘陵', '缓坡', '地形', '绿色', '地表']),
 'mountain01':         ('mountain_001', '山体', 'Nature/Terrain', ['山', '山峰', '雪山', '山脉', '地形', '灰色', '白色']),
 'tile_flat':          ('ground_tile_001', '平面地块', 'Nature/Terrain', ['草地', '地块', '坡地', '地形', '绿色', '地表']),
 'log':                ('log_001', '原木', 'Nature/Wood', ['原木', '倒木', '木头', '树干', '空心木', '棕色']),
 'plant02':            ('plant_001', '植物', 'Nature/Plant', ['植物', '绿植', '树苗', '枝叶', '绿色', '森林']),
 'rock':               ('rock_001', '岩石 01', 'Nature/Rock', ['岩石', '石头', '巨石', '石堆', '灰色']),
 'rock_big01':         ('rock_002', '岩石 02', 'Nature/Rock', ['巨石', '大石头', '岩石', '石头', '灰色']),
 'simple_bush':        ('bush_001', '灌木', 'Nature/Bush', ['灌木', '树丛', '圆灌木', '绿色', '森林']),
 'stone01':            ('stone_001', '石块', 'Nature/Rock', ['石块', '石头', '岩石', '石墩', '灰色']),
 'tent_blue':          ('tent_blue', '蓝帐篷', 'Prop/Decor', ['帐篷', '露营', '营地', '野营', '蓝色', '户外']),
 'tent_red':           ('tent_red', '红帐篷', 'Prop/Decor', ['帐篷', '露营', '营地', '野营', '红色', '户外']),
}
files = sorted((SOURCE / 'models').glob('*.fbx'))
assert set(p.stem for p in files) == set(names), 'Source entries changed; review mapping first'
assert len({n[0] for n in names.values()}) == len(names), 'Duplicate names'
assert all(len(n[3]) >= 3 for n in names.values()), 'At least 3 keywords per asset'

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.scale_length = 1
enum(scene.unit_settings, 'system', 'NONE')
ref = collection('Reference')
with bpy.data.libraries.load(args.reference, link=False) as (src, dst):
    assert all(n in src.objects for n in ['player', 'stud'])
    dst.objects = ['player', 'stud']
for o in dst.objects:
    ref.objects.link(o)
    o['exclude_from_export'] = True
    o.location.x = -12 if o.name == 'player' else -7
    o.location.y = -10
    lo, hi = bounds(o)
    o.location.z -= lo.z
    for material in o.data.materials:
        if material and material.use_nodes:
            for node in material.node_tree.nodes:
                if node.type == 'TEX_IMAGE' and node.image and not node.image.packed_file:
                    raise RuntimeError('Reference image not packed (rebuild it with tools/model/make_reference.py): ' + node.image.filepath)
bpy.context.view_layer.update()
assert abs(bpy.data.objects['player'].dimensions.z - 5.719) < .02
assert all(abs(x-1) < .001 for x in bpy.data.objects['stud'].dimensions)

texture = SOURCE / 'colormap.png'
shutil.copy2(texture, S_EXPORT / 'colormap.png')
img = bpy.data.images.load(str(texture), check_existing=True)
img.name = 'NatureLite_Colormap'
img.pack()
mat = bpy.data.materials.new('NatureLite_Colormap')
mat.use_nodes = True
bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
bsdf.inputs['Roughness'].default_value = .85
tex = mat.node_tree.nodes.new('ShaderNodeTexImage')
tex.image = img
enum(tex, 'interpolation', 'Closest')
mat.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
cats = {cat:collection(cat) for cat in sorted(set(n[2] for n in names.values()))}
assets = []
conversion = Matrix.Scale(2, 4)
for path in files:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(path), use_image_search=False)
    bpy.context.view_layer.update()
    imported = list(set(bpy.data.objects) - before)
    meshes = sorted([o for o in imported if o.type == 'MESH'], key=lambda o:o.name)
    for o in meshes:
        world = conversion @ o.matrix_world
        o.parent = None
        o.matrix_world = world
    select(meshes)
    if len(meshes) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    for extra in imported:
        try:
            if extra != o and extra.name in bpy.data.objects:
                bpy.data.objects.remove(extra, do_unlink=True)
        except ReferenceError:
            pass
    mesh = o.data
    bm = bmesh.new(); bm.from_mesh(mesh)
    loose = [v for v in bm.verts if not v.link_edges]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(mesh); bm.free()
    bpy.context.view_layer.update()
    lo, hi = bounds(o)
    # Bottom support band, excluding canopy extremes, determines the root.
    points = [o.matrix_world @ v.co for v in mesh.vertices]
    base = [v for v in points if v.z <= lo.z + max((hi.z-lo.z)*.01, .00001)]
    pivot = Vector([(min(v.x for v in base)+max(v.x for v in base))/2,
                    (min(v.y for v in base)+max(v.y for v in base))/2, lo.z])
    mesh.transform(Matrix.Translation(-pivot) @ o.matrix_world)
    o.matrix_world = Matrix.Identity(4)
    display, chinese, category, keywords = names[path.stem]
    o.name = display; mesh.name = display + '_mesh'
    for c in list(o.users_collection): c.objects.unlink(o)
    cats[category].objects.link(o)
    mesh.materials.clear(); mesh.materials.append(mat)
    for poly in mesh.polygons: poly.material_index = 0
    mesh.calc_loop_triangles()
    lo, hi = bounds(o)
    asset_id = PACK + '/' + display
    o['asset_id'] = asset_id
    o['display_name_zh'] = chinese
    o['source_path'] = rel(path)
    o.asset_mark()
    o.asset_data.description = chinese + ' | ' + category
    for tag in ['low_poly', 'nature', category.split('/')[-1], chinese]: o.asset_data.tags.new(tag)
    uv = mesh.uv_layers.active
    assert uv and len(mesh.vertices) and len(mesh.polygons)
    assert all(math.isfinite(x) for d in uv.data for x in d.uv)
    data = {'asset_id':asset_id,'name':display,'display_name':chinese,'keywords':keywords,'category':category,
      'source':rel(path),'dimensions':[round(v,3) for v in hi-lo],'triangles':len(mesh.loop_triangles)}
    assert data['triangles'] <= 20000
    assets.append((o,data))

# Only export real assets at their own origin; never export Reference.
fbx_options = dict(use_selection=True, object_types={'MESH'}, global_scale=1,
    apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS',
    axis_forward='Z', axis_up='Y', use_mesh_modifiers=True, use_triangles=True,
    mesh_smooth_type='OFF', bake_anim=False, add_leaf_bones=False,
    path_mode='COPY', embed_textures=True, use_custom_props=True)
fbx_props = bpy.ops.export_scene.fbx.get_rna_type().properties
for key in ['apply_scale_options','axis_forward','axis_up','mesh_smooth_type','path_mode']:
    assert fbx_options[key] in {e.identifier for e in fbx_props[key].enum_items}
# Export from the packaged texture path, preserving embedded data in the blend.
img.filepath = str(S_EXPORT / 'colormap.png')
for o,data in assets:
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

# Organize by use, with terrain on separate large display rows.
y = 0
for cat in sorted(cats):
    group = [(o,d) for o,d in assets if d['category']==cat]
    x=0; row_depth=0
    for o,d in group:
        lo, hi = bounds(o); w=hi.x-lo.x; depth=hi.y-lo.y
        if x > 0 and x+w > 140:
            x=0; y+=row_depth+10; row_depth=0
        o.location = (math.ceil(x-lo.x)+.5, math.ceil(y-lo.y)+.5, 0)
        x += math.ceil(w)+8; row_depth=max(row_depth,depth)
    y += math.ceil(row_depth)+15
bpy.context.view_layer.update()  # matrix_world is stale until updated; previews read it

# Render a consistent shaded thumbnail per asset, without changing the model.
preview = collection('Preview_Setup')
cam_data = bpy.data.cameras.new('PreviewCamera')
cam = bpy.data.objects.new('PreviewCamera',cam_data); preview.objects.link(cam)
enum(cam_data,'type','ORTHO'); scene.camera=cam
try: scene.render.engine='CYCLES'
except TypeError: raise RuntimeError('Cycles renderer is required for reproducible CPU previews')
scene.cycles.samples=12
scene.cycles.use_denoising=True
enum(scene.render,'threads_mode','FIXED')
scene.render.threads=4
scene.render.resolution_x=360; scene.render.resolution_y=360; scene.render.resolution_percentage=100
enum(scene.render.image_settings,'file_format','PNG')
scene.render.film_transparent=False
world=bpy.data.worlds.new('PreviewWorld'); scene.world=world; world.use_nodes=True
background=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
background.inputs['Color'].default_value=(.48,.55,.63,1)
background.inputs['Strength'].default_value=.7
sun_data=bpy.data.lights.new('PreviewSun','SUN'); sun_data.energy=2.3; sun_data.angle=.25
sun=bpy.data.objects.new('PreviewSun',sun_data); preview.objects.link(sun)
sun.rotation_euler=(.5,-.4,-.5)
for o in scene.objects:
    if o.type=='MESH': o.hide_render=True
# The reference player stands beside every asset at the same scale, for size comparison.
player=bpy.data.objects['player']; player_home=player.matrix_world.copy()
view=Vector((1,-1.6,1.05)).normalized()
right=Vector((-view.y,view.x,0)).normalized()  # screen-right on the ground plane
cam.rotation_euler=(-view).to_track_quat('-Z','Y').to_euler()
# Invisible ground that only receives shadows; removed before the library is saved.
ground_mesh=bpy.data.meshes.new('PreviewGround')
ground_mesh.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[],[(0,1,2,3)])
ground=bpy.data.objects.new('PreviewGround',ground_mesh); preview.objects.link(ground)
ground.is_shadow_catcher=True
def corners(ob):
    lo,hi=bounds(ob)
    return [Vector((x,y,z)) for x in (lo.x,hi.x) for y in (lo.y,hi.y) for z in (lo.z,hi.z)]
for i,(o,data) in enumerate(assets):
    o.hide_render=False; player.hide_render=False
    lo,hi=bounds(o); center=(lo+hi)/2
    player.matrix_world=player_home
    bpy.context.view_layer.update()
    plo,phi=bounds(player)
    gap=max(1.0,(hi-lo).length*.08)
    player.location+=Vector((center.x-(plo.x+phi.x)/2,center.y-(plo.y+phi.y)/2,lo.z-plo.z))
    bpy.context.view_layer.update()
    shift=min(c.dot(right) for c in corners(o))-gap-max(c.dot(right) for c in corners(player))
    player.location+=right*shift
    bpy.context.view_layer.update()
    # Frame both objects: project all corners onto the camera plane.
    points=corners(o)+corners(player)
    mid=sum(points,Vector())/len(points)
    up=view.cross(right).normalized()
    xs=[(p-mid).dot(right) for p in points]; ys=[(p-mid).dot(-up) for p in points]
    cam_mid=mid+right*(max(xs)+min(xs))/2-up*(max(ys)+min(ys))/2
    extent=max(max(xs)-min(xs),max(ys)-min(ys))
    cam.location=cam_mid+view*extent*3
    cam_data.ortho_scale=extent*1.15
    cam_data.clip_end=max(1000,extent*10)
    ground.location=(mid.x,mid.y,lo.z); ground.scale=(extent*4,extent*4,1)
    path=S_MODEL/'previews'/(o.name+'.png')
    scene.render.filepath=str(path)
    if REUSE_PREVIEWS and (MODEL / 'previews' / path.name).exists():
        shutil.copyfile(MODEL / 'previews' / path.name, path)  # the published preview of the same model
    else:
        bpy.ops.render.render(write_still=True)
    with bpy.context.temp_override(id=o):
        bpy.ops.ed.lib_id_load_custom_preview(filepath=str(path))
    data['preview']=rel(MODEL/'previews'/path.name)
    o.hide_render=True
    print('PREVIEW',i+1,len(assets),o.name,flush=True)
player.matrix_world=player_home
bpy.data.objects.remove(ground,do_unlink=True); bpy.data.meshes.remove(ground_mesh)
for o in scene.objects:
    if o.type=='MESH':o.hide_render=False
preview.hide_viewport=True
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.shading.type='MATERIAL'
            area.spaces.active.region_3d.view_distance=100
            area.spaces.active.region_3d.view_location=(30,40,5)
            area.spaces.active.clip_end=10000
select([assets[0][0]])
img.filepath='//'+os.path.relpath(EXPORT/'colormap.png',MODEL).replace('\\','/')
# Remove unused failed source image references before saving.
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.file.pack_all()
blend=MODEL/'library.blend'
# saved in the stage but keeping relative paths as they will be from MODEL
bpy.ops.wm.save_as_mainfile(filepath=str(S_MODEL/'library.blend'), relative_remap=False)

# One record file per pack. No timestamps or hashes, so git diffs show only real changes.
catalog={'pack':PACK,'kind':'model','title':'Low Poly Nature Pack Lite','source':rel(SOURCE),
 'tool':rel(Path(__file__)),'usage':'FBX 按 roblox/model/nature_lite/readme.html 的设置导入 Studio（Scale Unit = Stud）；'
 '或在 Blender 中打开 resource/model/nature_lite/library.blend，从资产浏览器拖用。',
 'blender':bpy.app.version_string,'reference':rel(args.reference) if Path(args.reference).resolve().is_relative_to(ROOT) else Path(args.reference).name,
 'master':rel(blend),
 'processing':{'scale':2,'axis':'FBX Y-up -> Blender Z-up, no extra rotation',
   'pivot':'bottom 1% support-band center','material':'shared colormap.png, Closest'},
 'studio_import':{'scale_unit':'Stud','world_forward':'Front','world_up':'Top'},
 'assets':[d for o,d in assets]}
write_json(S_CATALOG,catalog)
cards=[]
for o,d in assets:
    img_link=os.path.relpath(ROOT/d['preview'],MODEL).replace('\\','/')
    file_link=os.path.relpath(ROOT/d['output'],MODEL).replace('\\','/')
    cards.append(f'<article data-search="{html.escape(d["display_name"]+" "+" ".join(d["keywords"])+" "+o.name+" "+d["category"])}"><img src="{img_link}" loading="lazy"><h2>{html.escape(d["display_name"])}</h2><p>{o.name} · {d["category"]}</p><p>{d["triangles"]} triangles · '+ ' × '.join(f'{v:.2f}' for v in d['dimensions'])+f'</p><a href="{file_link}">FBX（贴图）</a> · <a href="{file_link[:-4]}_vc.fbx">FBX（顶点色）</a><small>{d["asset_id"]}</small></article>')
page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>自然与露营素材库</title><style>body{font:16px system-ui;background:#eef2ee;color:#233b32;margin:28px}header{max-width:1000px;margin:0 auto 30px}input{padding:12px;width:90%;max-width:600px}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:20px}article{background:white;padding:15px;border-radius:12px}img{width:100%;border-radius:8px}h2{font-size:20px}p,small{overflow-wrap:anywhere}small{display:block;font-size:11px;color:#65766c;margin-top:12px}a{color:#14684c}</style><header><h1>自然与露营素材库</h1><p>'''+str(len(assets))+''' 件 · 来源 LowPolyNaturePackLite · 每个 FBX 在自身落脚原点 · 模型库包含人物与单位方块</p><p>尺寸顺序：Blender X / Y / Z，按项目 stud 比例。预览按单件自动取景，不代表相同缩放。</p><p>已导出本地文件，尚未上传或在 Studio 内验证。导入时 Scale Unit 选择 Stud；细节见交付说明。</p>'''
readme_link=Path(os.path.relpath(EXPORT/'readme.html',MODEL)).as_posix()
page+=f'<p><a href="library.blend">打开模型库 blend</a> · <a href="{readme_link}">Roblox 导入说明</a></p><input id="search" placeholder="搜索中文名、英文名或类别"></header><div class="grid">'+''.join(cards)+'''</div><script>document.getElementById('search').addEventListener('input',e=>{let q=e.target.value.toLowerCase();document.querySelectorAll('article').forEach(a=>a.hidden=!a.dataset.search.toLowerCase().includes(q))})</script></html>'''
(S_MODEL/'index.html').write_text(page,encoding='utf-8')

# Check the stage before anything published is touched.
for o,d in assets:
    for key,folder in (('output',S_EXPORT),('preview',S_MODEL/'previews')):
        assert (folder/Path(d[key]).name).exists(), ('not built', d[key])
assert (S_EXPORT/'colormap.png').exists() and (S_MODEL/'library.blend').exists()
assert len([q for q in S_EXPORT.glob('*.fbx') if not q.stem.endswith('_vc')]) == len(list(S_EXPORT.glob('*_vc.fbx'))) == len(assets) and len(list((S_MODEL/'previews').glob('*.png'))) == len(assets)
sys.path.insert(0,str(ROOT/'tools'))
from publish import publish
# readme.html (Studio import notes) and scale_comparison.png are not built here; keep them
publish(dirs=[(S_EXPORT,EXPORT),(S_MODEL,MODEL)],files=[(S_CATALOG,CATALOG)],carry=('readme.html','scale_comparison.png'))
import runpy
runpy.run_path(str(ROOT/'tools/build_browse.py'))['build']()
print('EXPORT_COMPLETE',len(assets),'assets',flush=True)
