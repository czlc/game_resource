"""Blender background entry point for the r001 game props (source/model/r001). See r001_props.html.

blender --background --factory-startup --python-exit-code 1 --python tools/model/parsers/r001_props.py [-- --stage-only | --sample N | --pick name,name | --reuse-previews]
Reads every FBX in source/model/r001: finished models made for the r001 game in D:/blender_models, one mesh per file, with
their colour already baked into vertex colours and no material. They are published as they are, byte for byte, as
<name>_vc.fbx: their axes (-Z forward, Y up), 0.01 scale and origin are the ones checked in Studio for the game (the
library's own exporter uses other axes and would turn them round). The FBX is only read here to measure it, render the
preview and keep it in library.blend. Some come with a texture the game lays over them (COMPANIONS), published beside
them. Writes resource/model/r001_props/, roblox/model/r001_props/ and catalog/r001_props.json, built in
tools/work/r001_props/stage/ and published at once (tools/publish.py). --stage-only, --sample and --pick build the stage
only (a trial).
"""
import html, json, math, os, re, shutil, sys
from pathlib import Path
import bpy, bmesh
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
REFERENCE = ROOT / 'tools/model/reference.blend'
SOURCE = ROOT / 'source/model/r001'
PACK = 'r001_props'
TITLE = 'R001 Game Props'
MODEL = ROOT / 'resource/model' / PACK
# --reuse-previews: take the published previews instead of rendering them again (the models must be unchanged)
REUSE_PREVIEWS = '--reuse-previews' in sys.argv
EXPORT = ROOT / 'roblox/model' / PACK
CATALOG = ROOT / 'catalog' / f'{PACK}.json'
SCALE = 100  # one scale for the whole pack: these FBX are written with global_scale=0.01 (D:/blender_models
             # scripts/roblox_export.py), so x100 gives back the size they were modelled at, 1 unit = 1 stud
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
 'RunStartPad_Export': ('run_start_pad', '圆形起跑台', 'Gameplay/Interactive', ['起跑台', '圆柱', '草地', '赛道', '跑门', '红色包边', '圆形平台']),
 'Wave_Export': ('wave_wall', '巨浪墙', 'Gameplay/Obstacle', ['巨浪', '海浪', '浪墙', '大浪', '水', '跑酷', '障碍', '跑门', '弧形墙']),
 'PetFollowerSelector_Export': ('pet_follower_selector', '跟随宠物选择台', 'Gameplay/Interactive', ['宠物', '跟随宠物', '选择台', '宠物选择', '入口', '告示牌', '爪印', '坡道', '草地平台', '鲨鱼', '小猫', '小龙']),
}
# Textures the game lays over an asset (not bound to its mesh): source object -> {file in the source folder: published name}
COMPANIONS = {'Wave_Export': {'WaveCaustics.png': 'wave_wall_caustics.png'}}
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

# Import the pack; every FBX holds one mesh, one asset.
meshes, files = {}, {}
for path in sorted(SOURCE.glob('*.fbx')):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    assert len(new) == 1 and new[0].type == 'MESH', (path.name, 'expected one mesh', [o.name for o in new])
    assert len(new[0].data.color_attributes) == 1, (path.name, 'expected its colour in one vertex colour attribute')
    meshes[new[0].name] = new[0]
    files[new[0].name] = path
bpy.context.view_layer.update()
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

textures = {}  # published names of the companion textures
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
    # keep the source origin: it is the published FBX's (designed for the game), on the ground
    mesh.transform(o.matrix_world)
    o.matrix_world = Matrix.Identity(4)
    lo, hi = bounds(o)
    assert abs(lo.z) < .01, (source_name, 'origin not on the ground', lo.z)
    name, chinese, category, keywords = names[source_name]
    o.name = name; mesh.name = name + '_mesh'
    for c in list(o.users_collection): c.objects.unlink(o)
    cats[category].objects.link(o)
    mesh.calc_loop_triangles()
    lo, hi = bounds(o)
    asset_id = f'{PACK}/{name}'
    o['asset_id'] = asset_id
    o['display_name_zh'] = chinese
    o['source_path'] = rel(files[source_name])
    o.asset_mark()
    o.asset_data.description = chinese + ' | ' + category
    for tag in [category.split('/')[-1], chinese] + keywords: o.asset_data.tags.new(tag)
    assert len(mesh.vertices) and len(mesh.polygons)
    data = {'asset_id': asset_id, 'name': name, 'display_name': chinese, 'keywords': keywords, 'category': category,
            'source': rel(files[source_name]), 'dimensions': [round(v, 3) for v in hi - lo],
            'triangles': len(mesh.loop_triangles)}
    assert data['triangles'] <= 20000
    assets.append((o, data))

for o, data in assets:  # the source FBX as it is: the only FBX of each asset, colour in the vertices
    assert not o.data.materials, (o.name, 'expected no material')
    source = Path(ROOT / data['source'])
    path = S_EXPORT / (o.name + '_vc.fbx')
    shutil.copyfile(source, path)
    assert path.read_bytes() == source.read_bytes()
    data['output'] = rel(EXPORT / path.name)
    data['vc_note'] = '源文件只有顶点色，没有贴图，所以只有顶点色版'
    for src_name, out_name in COMPANIONS.get(next(k for k, v in names.items() if v[0] == o.name), {}).items():
        shutil.copyfile(SOURCE / src_name, S_EXPORT / out_name)
        textures[out_name] = out_name
        data.setdefault('companions', []).append(rel(EXPORT / out_name))

# The previews and the library show the vertex colours through one shared material (not exported).
shared = bpy.data.materials.new('VertexColour')
shared.use_nodes = True
vc_bsdf = next(n for n in shared.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
vc_node = shared.node_tree.nodes.new('ShaderNodeVertexColor')
shared.node_tree.links.new(vc_node.outputs['Color'], vc_bsdf.inputs['Base Color'])
vc_bsdf.inputs['Roughness'].default_value = .7
for o, data in assets:
    vc_node.layer_name = o.data.color_attributes[0].name  # the same name in every asset: checked below
    assert o.data.color_attributes[0].name == vc_node.layer_name
    o.data.materials.append(shared)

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


# The preview looks at the side the player sees: from -Y as usual, but from +Y for the wave, whose hollow faces +Y
VIEW_FROM_PLUS_Y = {'wave_wall'}
for i, (o, data) in enumerate(assets):
    view = Vector((1, 1.6 if o.name in VIEW_FROM_PLUS_Y else -1.6, 1.05)).normalized()
    right = Vector((-view.y, view.x, 0)).normalized()
    cam.rotation_euler = (-view).to_track_quat('-Z', 'Y').to_euler()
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
           'processing': {'scale': SCALE, 'units': 'source FBX published unchanged (global_scale 0.01, -Z forward, Y up, checked in Studio); x100 in library.blend gives 1 unit = 1 stud', 'axis': 'as exported by D:/blender_models scripts/roblox_export.py',
                          'pivot': 'the source origin (on the ground, placed by the modeller)', 'material': 'none: the colour is baked into vertex colours in the source; only the _vc.fbx exists; companion textures (laid over by the game) beside it'},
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
                 + ' × '.join(f'{v:.2f}' for v in d['dimensions']) + f'</p><a href="{fbx}">FBX（顶点色）</a>' + ''.join(f' · <a href="{Path(os.path.relpath(ROOT / t, MODEL)).as_posix()}">配套贴图</a>' for t in d.get('companions', [])) + f'<small>{d["asset_id"]}</small></article>')
readme = Path(os.path.relpath(EXPORT / 'readme.html', MODEL)).as_posix()
page = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>r001 游戏摆件</title>'
        '<style>body{font:16px system-ui;background:#eef2ee;color:#233b32;margin:28px}header{max-width:1000px;margin:0 auto 30px}input{padding:12px;width:90%;max-width:600px}'
        '.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:20px}article{background:white;padding:15px;border-radius:12px}img{width:100%;border-radius:8px}'
        'h2{font-size:20px}p,small{overflow-wrap:anywhere}small{display:block;font-size:11px;color:#65766c;margin-top:12px}a{color:#14684c}</style>'
        f'<header><h1>r001 游戏摆件</h1><p>{len(assets)} 件 · 来源 source/model/r001 · 颜色在顶点色里，没有贴图 · 每个 FBX 在自身落脚原点 · 模型库包含人物与单位方块</p>'
        '<p>尺寸顺序：Blender X / Y / Z，单位 stud。预览按单件自动取景，不代表相同缩放。</p>'
        f'<p><a href="library.blend">打开模型库 blend</a> · <a href="{readme}">Roblox 导入说明</a></p>'
        '<input id="search" placeholder="搜索中文名、关键词、英文名或类别"></header><div class="grid">' + ''.join(cards) +
        '</div><script>document.getElementById("search").addEventListener("input",e=>{let q=e.target.value.toLowerCase();'
        'document.querySelectorAll("article").forEach(a=>a.hidden=!a.dataset.search.toLowerCase().includes(q))})</script></html>')
(S_MODEL / 'index.html').write_text(page, encoding='utf-8')

readme_page = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
               '<title>r001 游戏摆件 · Roblox 导入说明</title><style>body{margin:0;background:#f4f6f2;color:#18312e;font:16px/1.8 system-ui,"Microsoft YaHei",sans-serif}'
               'main{max-width:900px;margin:auto;padding:40px 30px}code{background:#edf2ed;padding:2px 5px;border-radius:4px}</style></head><body><main>'
               f'<h1>r001 游戏摆件 · Roblox 导入说明</h1><p>本目录含 {len(assets)} 个 <code>&lt;名字&gt;_vc.fbx</code>（每件一个，位于自身落脚原点），颜色烘焙在顶点色里，不带材质和贴图，导入后不用再上传或绑定贴图。资产清单见 <code>catalog/{PACK}.json</code>，预览见 <code>resource/model/{PACK}/index.html</code>。</p>'
               '<p>资源库只负责整理和查找，不上传。上传和 ID 管理由游戏工程负责。</p>'
               '<p>这些 FBX 是 <code>D:/blender_models</code> 导出的成品原件，轴向、缩放和原点已按游戏在 Studio 里验证过，资源库没有重新导出。<code>&lt;名字&gt;_caustics.png</code> 之类的配套贴图不绑在模型上，由游戏程序叠加。</p>'
               '<h2>Studio 导入</h2><ol><li>File → Import，选 FBX，用导入器的默认设置。</li>'
               '<li>保持 Ignore Vertex Colors 关闭，否则颜色会丢。</li><li>检查尺寸、颜色、底部位置和朝向，再按需要设置 Anchored 和碰撞。</li></ol></main></body></html>')
(S_EXPORT / 'readme.html').write_text(readme_page, encoding='utf-8')

# Check the stage before anything published is touched.
for o, d in assets:
    for key, folder in (('output', S_EXPORT), ('preview', S_MODEL / 'previews')):
        assert (folder / Path(d[key]).name).exists(), ('not built', d[key])
for t in textures.values():
    assert (S_EXPORT / t).exists()
assert (S_MODEL / 'library.blend').exists()
assert len(list(S_EXPORT.glob('*_vc.fbx'))) == len(list(S_EXPORT.glob('*.fbx'))) == len(assets) == len(keep)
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
