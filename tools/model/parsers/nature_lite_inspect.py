import bpy, json
from pathlib import Path

root = Path(__file__).resolve().parents[3]
result = []
for path in sorted((root / 'source/model/LowPolyNaturePackLite/models').glob('*.fbx')):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.fbx(filepath=str(path), use_image_search=False)
    result.append({'file': path.name, 'objects': [{'name':o.name, 'size':list(o.dimensions), 'scale':list(o.scale), 'uv':[u.name for u in o.data.uv_layers], 'vertices':len(o.data.vertices), 'materials':[m.name if m else None for m in o.data.materials]} for o in bpy.context.scene.objects if o.type == 'MESH']})
print('SOURCE_INSPECTION=' + json.dumps(result))
