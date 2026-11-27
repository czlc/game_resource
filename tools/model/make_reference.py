"""Blender background entry point: build tools/model/reference.blend, the size reference every model
parser puts next to its assets (the player, 5.719 studs tall, and a 1-stud block).

usage: blender --background --factory-startup --python-exit-code 1 --python tools/model/make_reference.py -- STUDS_BLEND

STUDS_BLEND is the project's studs.blend (outside this repository); only its objects "player" and
"stud" and what they need are taken. Images it links from 00_Project_Palettes next to it are packed,
so the result stands alone and the repository can rebuild every model pack without outside files.
Run once, or again when the reference changes; commit the result.
"""
import sys
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parents[2]
studs = Path(sys.argv[sys.argv.index('--') + 1])
out = ROOT / 'tools/model/reference.blend'

bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(studs), link=False) as (src, dst):
    assert all(n in src.objects for n in ['player', 'stud']), 'studs.blend lacks player or stud'
    dst.objects = ['player', 'stud']
for o in dst.objects:
    bpy.context.scene.collection.objects.link(o)
    for material in o.data.materials:
        if material and material.use_nodes:
            for node in material.node_tree.nodes:
                if node.type == 'TEX_IMAGE' and node.image and not node.image.packed_file:
                    candidate = studs.parent / '00_Project_Palettes' / Path(node.image.filepath).name
                    if not candidate.exists():
                        raise RuntimeError('Missing reference image: ' + node.image.filepath)
                    node.image.filepath = str(candidate)
                    node.image.reload()
                    node.image.pack()
bpy.context.view_layer.update()
assert abs(bpy.data.objects['player'].dimensions.z - 5.719) < .02
assert all(abs(x - 1) < .001 for x in bpy.data.objects['stud'].dimensions)
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(out))
print('REFERENCE_SAVED', out)
