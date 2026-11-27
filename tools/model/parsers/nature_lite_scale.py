"""Render a temporary size comparison; does not resave the library."""
import bpy
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[3]
MASTER=ROOT/'resource/model/nature_lite/library.blend'
bpy.ops.wm.open_mainfile(filepath=str(MASTER))
scene=bpy.context.scene
targets=['player','stud','pine_tree_001','leaf_tree_001','tent_blue']
for o in scene.objects:
    if o.type=='MESH':o.hide_render=o.name not in targets
x=0
points=[]
for name in targets:
    o=bpy.data.objects[name]
    p=[o.matrix_world@v.co for v in o.data.vertices]
    lo=Vector([min(v[i] for v in p) for i in range(3)])
    hi=Vector([max(v[i] for v in p) for i in range(3)])
    o.location+=Vector((x-lo.x,-(lo.y+hi.y)/2,-lo.z))
    x+=hi.x-lo.x+3
    bpy.context.view_layer.update()
    points.extend(o.matrix_world@v.co for v in o.data.vertices)
lo=Vector([min(v[i] for v in points) for i in range(3)])
hi=Vector([max(v[i] for v in points) for i in range(3)])
center=(lo+hi)/2
cam=scene.camera
cam.location=center+Vector((0,-90,32))
cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.ortho_scale=(hi.x-lo.x)*1.16
scene.render.resolution_x=1400
scene.render.resolution_y=700
scene.render.filepath=str(MASTER.parent/'scale_comparison.png')
bpy.ops.render.render(write_still=True)
print('SCALE_PREVIEW',scene.render.filepath)
