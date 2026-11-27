"""Reopen the saved library and round-trip every exported FBX in Blender. Prints results only."""
import bpy, json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
catalog=json.loads((ROOT/'catalog/nature_lite.json').read_text(encoding='utf-8'))
bpy.ops.wm.open_mainfile(filepath=str(ROOT/catalog['master']))
scene=bpy.context.scene
assert len([o for o in scene.objects if o.get('asset_id')])==len(catalog['assets'])
assert set(o.name for o in bpy.data.collections['Reference'].objects)=={'player','stud'}
assert abs(bpy.data.objects['player'].dimensions.z-5.719)<.02
assert all(abs(v-1)<.001 for v in bpy.data.objects['stud'].dimensions)
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE' and i.users)

def import_points(path):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(path),use_image_search=False)
    bpy.context.view_layer.update()
    return list(set(bpy.data.objects)-before)

def size_of(points):
    lo=[min(v[i] for v in points) for i in range(3)]
    hi=[max(v[i] for v in points) for i in range(3)]
    return lo,[hi[i]-lo[i] for i in range(3)]

triangles=0
for a in catalog['assets']:
    original=bpy.data.objects[a['name']]
    assert original.get('asset_id')==a['asset_id'] and original.asset_data
    assert original.preview and original.preview.image_size[0]>0
    expected=a['dimensions']
    added=import_points(ROOT/a['output'])
    meshes=[o for o in added if o.type=='MESH']
    assert len(meshes)==1,(a['name'],len(meshes))
    o=meshes[0]
    lo,size=size_of([o.matrix_world @ v.co for v in o.data.vertices])
    assert max(abs(size[i]-expected[i]) for i in range(3))<.003,(a['name'],size,expected)
    assert abs(lo[2])<.003,(a['name'],'not grounded',lo)
    assert o.location.length<.003,(a['name'],'display translation leaked')
    assert o.data.uv_layers.active
    o.data.calc_loop_triangles()
    assert len(o.data.loop_triangles)==a['triangles']
    assert all(len(p.vertices)==3 for p in o.data.polygons)
    triangles+=a['triangles']
    for ob in added:bpy.data.objects.remove(ob,do_unlink=True)
    # Source x2 must match the exported size: catches axis or scale mistakes.
    added=import_points(ROOT/a['source'])
    points=[]
    for ob in added:
        if ob.type=='MESH':
            used={i for p in ob.data.polygons for i in p.vertices}
            points.extend(ob.matrix_world @ ob.data.vertices[i].co for i in used)
    _,source_size=size_of(points)
    assert max(abs(2*source_size[i]-expected[i]) for i in range(3))<.003,(a['name'],'source shape / axis mismatch')
    for ob in added:bpy.data.objects.remove(ob,do_unlink=True)
print('VALIDATION_OK',len(catalog['assets']),'triangles',triangles)
