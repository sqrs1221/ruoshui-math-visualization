"""EP008: render native transparent Cycles plates in absolute frame order.

blender -b -t 6 -P engine/blender_hopf.py -- --glb file.glb --out directory
"""
import argparse
import ast
import math
import os
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.frame_checkpoint import FrameCheckpoint, digest
from engine.hopf import BASES, hopf, project, verify


def storyboard():
    """Read the existing literal without importing VTK into Blender."""
    for node in ast.parse((ROOT/'engine/hopf_preview.py').read_text()).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', '') == 'SHOTS':
            return ast.literal_eval(node.value)
    raise ValueError('missing storyboard')


def material(name, color, metal):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    for key, value in [('Base Color', (*color, 1)), ('Roughness', .29),
                       ('Metallic', metal), ('Emission Color', (*color, 1)), ('Emission Strength', .17)]:
        shader.inputs[key].default_value = value
    return mat


def run(args):
    out = Path(args.out).resolve()
    glb = Path(args.glb).resolve()
    shots = storyboard()
    curves, base, audit = verify()
    w, h = args.width, args.width * 16 // 9
    fps = 60
    if not (args.width % 9 == 0 and 0 <= args.first < args.last <= 2700):
        raise ValueError('invalid native frame range or aspect')
    states = {}
    for f in range(args.first, args.last):
        j = next(i for i,s in enumerate(shots) if s[0]*fps <= f < s[1]*fps)
        states[f] = (j, f/fps, f)
    job = dict(width=w,height=h,fps=fps,start=args.first,stop=args.last,
               engine='CYCLES',samples=args.samples,blender=bpy.app.version_string,
               sources={p.name:digest(p) for p in [Path(__file__), ROOT/'engine/hopf.py',
                                ROOT/'engine/hopf_preview.py', glb]}, alpha='straight')
    cp = FrameCheckpoint(out,job,states)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine='CYCLES'
    scene.cycles.samples=args.samples
    scene.cycles.use_denoising=False
    scene.cycles.max_bounces=2
    scene.render.use_persistent_data=True
    scene.render.resolution_x=w
    scene.render.resolution_y=h
    scene.render.resolution_percentage=100
    scene.render.fps=fps
    scene.render.film_transparent=True
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA'
    scene.render.image_settings.color_depth='8'
    scene.render.image_settings.compression=65
    scene.view_settings.view_transform='AgX'
    world=bpy.data.worlds.new('Soft fill')
    world.use_nodes=True
    world.node_tree.nodes['Background'].inputs[0].default_value=(.42,.49,.64,1)
    world.node_tree.nodes['Background'].inputs[1].default_value=.45
    scene.world=world
    palette=[material(n,c,.4) for n,c in [('Cyan',(.018,.65,1.)),('Amber',(1.,.38,.027)),('Violet',(.52,.12,1.))]]
    bpy.ops.import_scene.gltf(filepath=str(glb))
    meshes=[o for o in bpy.context.selected_objects if o.type=='MESH']
    if len(meshes)!=1:
        raise ValueError('expected one Sculta sphere mesh')
    src=meshes[0]
    mesh=src.data.copy()
    mesh.transform(src.matrix_world)
    vertices=np.array([v.co[:] for v in mesh.vertices])
    np.testing.assert_allclose([vertices.min(0),vertices.max(0)],[[-.5]*3,[.5]*3],atol=.03)
    for o in list(bpy.context.selected_objects):
        bpy.data.objects.remove(o,do_unlink=True)
    for p in mesh.polygons: p.use_smooth=True
    mesh.materials.clear()
    mesh.materials.append(palette[0])
    def node(name, radius, mat):
        obj=bpy.data.objects.new(name,mesh)
        scene.collection.objects.link(obj)
        obj.scale=(2*radius,)*3
        obj.material_slots[0].link='OBJECT'
        obj.material_slots[0].material=mat
        return obj
    rings=[]; marks=[]; dots=[]
    for i,c in enumerate(curves):
        mat=palette[i%3]
        line=bpy.data.curves.new('Projected fiber','CURVE')
        line.dimensions='3D'
        line.bevel_depth=.038
        line.bevel_resolution=3
        sp=line.splines.new('POLY')
        sp.points.add(len(c)-1)
        sp.points.foreach_set('co', np.column_stack((c,np.ones(len(c)))).ravel())
        sp.use_cyclic_u=True
        sp.use_smooth=True
        obj=bpy.data.objects.new('Fiber %d'%i,line)
        scene.collection.objects.link(obj)
        line.materials.append(mat)
        rings.append(obj)
        marks.append(node('Moving sample %d'%i,.055,mat))
        dot=node('Base sample %d'%i,.055,mat)
        dot.location=base[i]*1.04
        dots.append(dot)
    sphere=node('Target sphere',1,material('Target blue',(.025,.105,.22),.19))
    cam=bpy.data.cameras.new('Hopf orthographic')
    obj=bpy.data.objects.new('Camera',cam)
    scene.collection.objects.link(obj)
    scene.camera=obj
    cam.type='ORTHO'
    cam.sensor_fit='VERTICAL'
    cam.shift_x=.06*w/h
    for loc,color,energy in [((4,-5,7),(.78,.9,1),1100),((-5,3,2),(.55,.35,1),850),((2,4,-3),(1,.66,.3),800)]:
        light=bpy.data.lights.new('Studio softbox','AREA'); light.energy=energy
        light.color=color; light.shape='DISK'; light.size=4
        lamp=bpy.data.objects.new('Softbox',light); scene.collection.objects.link(lamp)
        lamp.location=loc; lamp.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    start=time.monotonic()
    for f,(j,t,_) in states.items():
        if f in cp.records: continue
        count=shots[j][2]
        phase=2*np.pi*t/4
        th,ph=BASES.T
        z=np.column_stack((np.cos(th/2)*np.exp(1j*(phase+ph)),np.sin(th/2)*np.exp(1j*phase)))
        np.testing.assert_allclose(hopf(z),base,atol=1e-12)
        for i,p in enumerate(project(z)):
            rings[i].hide_render=marks[i].hide_render=i>=count
            marks[i].location=p
            dots[i].hide_render=not(count==0 and (j==2 or i==0))
        sphere.hide_render=count!=0
        a=.65+.42*np.sin(2*np.pi*t/45)
        back=np.array([np.cos(a),np.sin(a),.6]); back/=np.linalg.norm(back)
        right=np.cross([0,0,1],back); right/=np.linalg.norm(right)
        up=np.cross(back,right)
        pts=curves[:count].reshape(-1,3) if count else np.array([(a,b,c) for a in (-1.1,1.1) for b in (-1.1,1.1) for c in (-1.1,1.1)])
        x,y=pts@right,pts@up
        focus=.5*((x.max()+x.min())*right+(y.max()+y.min())*up)
        cam.ortho_scale=2*max((np.ptp(x)/2+.09)/(w/h*.64),(np.ptp(y)/2+.09)/.33)
        obj.location=focus+12*back
        obj.rotation_euler=Vector(-back).to_track_quat('-Z','Y').to_euler()
        path=cp.path(f)
        pending=path.with_suffix('.pending.png')
        scene.render.filepath=str(pending)
        bpy.ops.render.render(write_still=True)
        os.replace(pending,path)
        cp.add(dict(frame=f,shot=j,model_time=t,sample=f,path=path.name,sha256=digest(path)))
        if len(cp.records)%30==0 or len(cp.records)==1:
            print('HOPF_CHECKPOINT', f, len(cp.records), time.monotonic()-start, flush=True)
    cp.finish(dict(native=True,math=audit,elapsed_seconds=time.monotonic()-start,
                   samples=args.samples,renderer='Blender Cycles CPU',sculta_sha256=digest(glb)))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--glb',required=True); ap.add_argument('--out',required=True)
    ap.add_argument('--first',type=int,default=0); ap.add_argument('--last',type=int,default=2700)
    ap.add_argument('--width',type=int,default=1080); ap.add_argument('--samples',type=int,default=4)
    run(ap.parse_args(sys.argv[sys.argv.index('--')+1:]))
