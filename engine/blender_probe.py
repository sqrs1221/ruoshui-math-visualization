"""Render a reusable transparent Sculta probe for mathematical annotations in Blender.

blender -b -t 5 --python-exit-code 1 -P engine/blender_probe.py -- sphere.glb probe.png
"""
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

size=128
args=sys.argv[sys.argv.index('--')+1:]
if len(args)!=2:
    raise ValueError('expected Sculta GLB and output PNG')
source,out=map(lambda p: Path(p).resolve(),args)
out.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(source))
objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
if len(objects)!=1:
    raise ValueError('probe must be one mesh')
obj=objects[0]
vertices=[obj.matrix_world@v.co for v in obj.data.vertices]
if len(vertices)<32 or not all(-.53<=u<=.53 for v in vertices for u in v):
    raise ValueError('unexpected source extent, expected a unit marker centred at origin')
mat=bpy.data.materials.new('EP accent | warm metallic gold')
mat.use_nodes=True
node=mat.node_tree.nodes.get('Principled BSDF')
node.inputs['Base Color'].default_value=(.82,.33,.057,1)
node.inputs['Metallic'].default_value=.67
node.inputs['Roughness'].default_value=.26
node.inputs['Coat Weight'].default_value=.28
obj.data.materials.clear()
obj.data.materials.append(mat)
for p in obj.data.polygons:
    p.use_smooth=True

def point(o):
    o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
def area(name,location,energy,color,width):
    lamp=bpy.data.lights.new(name,type='AREA')
    lamp.energy=energy
    lamp.size=width
    lamp.color=color
    item=bpy.data.objects.new(name,lamp)
    bpy.context.collection.objects.link(item)
    item.location=location
    point(item)
area('warm key',(-2,-3,3),470,(1,.78,.53),3)
area('cool rim',(2.6,1,1.6),400,(.52,.84,1),1.4)
area('soft fill',(-1,1.5,-1),145,(1,.48,.2),2)
camera=bpy.data.objects.new('orthographic probe',bpy.data.cameras.new('orthographic probe'))
bpy.context.collection.objects.link(camera)
camera.location=(0,-3,1)
point(camera)
camera.data.type='ORTHO'
camera.data.ortho_scale=1.16
s=bpy.context.scene
s.camera=camera
s.render.engine='CYCLES'
s.cycles.samples=48
s.cycles.use_denoising=False
s.cycles.seed=11033
s.render.film_transparent=True
s.render.resolution_x=size
s.render.resolution_y=size
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.image_settings.color_depth='8'
s.render.filepath=str(out)
bpy.ops.render.render(write_still=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
info={'blender':bpy.app.version_string,'backend':'Cycles CPU','method':'true rendered transparent sphere',
      'width':size,'height':size,'vertices':len(vertices),'faces':len(obj.data.polygons),
      'source_glb_sha256':sha(source),'probe_png_sha256':sha(out),'samples':int(s.cycles.samples)}
out.with_suffix('.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
print(info)
