"""Native EP050 Cycles plates: all epicycles, vectors, trace and Sculta tip.

From the repository root:
blender -b -t 6 --python-exit-code 1 -P engine/blender_fourier.py -- \
    --glb renders/sculta_smoke/sphere.glb --out renders/EP050_geometry
"""
import argparse
import math
import os
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.fourier import verify
from engine.fourier_scene_data import scene_data
from engine.fourier_story import DURATION, chain_at, growing_trace, state
from engine.frame_checkpoint import FrameCheckpoint, digest


def run(args):
    out, glb = Path(args.out).resolve(), Path(args.glb).resolve()
    w, h, fps = args.width, args.width*16//9, 60
    if w not in (540, 1080, 2160) or not 0 <= args.first < args.last <= DURATION*fps:
        raise ValueError('invalid native dimensions or half-open interval')
    z, dc, k, c, audit = verify()
    curves, residuals, mid, scale = scene_data(z, dc, k, c, audit['terms'], w, h, fps)
    files = [Path(__file__), ROOT/'engine/fourier.py', ROOT/'engine/fourier_story.py',
             ROOT/'engine/fourier_scene_data.py', glb]
    states = {f: (state(f, fps)[0], f/fps, f) for f in range(args.first, args.last)}
    cp = FrameCheckpoint(out, dict(width=w, height=h, fps=fps, start=args.first, stop=args.last,
                         engine='CYCLES', samples=args.samples, blender=bpy.app.version_string,
                         sources={p.name:digest(p) for p in files}, alpha='straight'), states)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = args.samples
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 2
    scene.cycles.seed = 37
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.film_transparent = True
    # Empty margins are not raytraced; the camera and the stored canvas remain full-size.
    scene.render.use_border = True
    scene.render.use_crop_to_border = False
    scene.render.border_min_x, scene.render.border_max_x = .073, .808
    scene.render.border_min_y, scene.render.border_max_y = .32, .702
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.color_depth = '8'
    scene.render.image_settings.compression = 65
    scene.view_settings.view_transform = 'Standard'
    world = bpy.data.worlds.new('Ink studio')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (.18, .23, .32, 1.)
    world.node_tree.nodes['Background'].inputs[1].default_value = .5
    scene.world = world

    def ink(name, rgb):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        em = nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = (*rgb, 1)
        mat.node_tree.links.new(em.outputs[0], nodes['Material Output'].inputs['Surface'])
        return mat

    soft, halo, vector, trace, error = [ink(name, rgb) for name, rgb in [
        ('Sampled outline', (.125,.215,.29)), ('Epicycle', (.055,.235,.32)),
        ('Rotating vector', (.97,.405,.063)), ('Drawing', (.155,.87,.62)),
        ('32x discrepancy', (.99,.475,.038))]]

    def make_lines(name, lines, radius, mat, elevation=0, cyclic=False):
        path = bpy.data.curves.new(name, 'CURVE')
        path.dimensions = '3D'
        path.resolution_u = 1
        path.bevel_depth = float(radius)
        path.bevel_resolution = 1
        path.materials.append(mat)
        for line in lines:
            sp = path.splines.new('POLY')
            sp.points.add(len(line)-1)
            put(sp, line, elevation)
            sp.use_cyclic_u = cyclic
        obj = bpy.data.objects.new(name, path)
        scene.collection.objects.link(obj)
        return obj

    def put(sp, coords, elev):
        n = len(sp.points)
        if len(coords) > n or len(coords) == 0:
            raise ValueError('invalid spline capacity')
        # Degenerate padding contributes no extra segment; it avoids reallocating
        # a different Blender curve topology every frame of a growing line.
        buf = np.empty((n,4), dtype=np.float32)
        buf[:len(coords),0] = coords.real
        buf[:len(coords),1] = coords.imag
        buf[len(coords):,:2] = buf[len(coords)-1,:2]
        buf[:,2] = elev
        buf[:,3] = 1
        sp.points.foreach_set('co',buf.ravel())

    original = make_lines('1024 original samples', [z], .006, soft, -.001, cyclic=True)
    marks = make_lines('Sampled residuals, scale x32', residuals, .009, error, .003)
    circle = np.exp(2j*np.pi*np.arange(128)/128)
    rings = [make_lines('Harmonic %+d'%int(freq), [abs(coef)*circle],
                        min(.006, .23*abs(coef)), halo, cyclic=True)
             for coef, freq in zip(c[:64], k[:64])]
    arm = make_lines('Directed sum', [np.zeros(65,complex)], .008, vector, .0008)
    line = make_lines('Running trace', [np.zeros(len(z)+2,complex)], .0125, trace, .001)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    meshes = [o for o in bpy.context.selected_objects if o.type=='MESH']
    if len(meshes)!=1:
        raise ValueError('expected one strict Sculta pen mesh')
    source = meshes[0]
    mesh = source.data.copy()
    mesh.transform(source.matrix_world)
    vertices = np.array([v.co[:] for v in mesh.vertices])
    np.testing.assert_allclose([vertices.min(0),vertices.max(0)],[[-.5]*3,[.5]*3],atol=.03)
    for obj in list(bpy.context.selected_objects):
        bpy.data.objects.remove(obj,do_unlink=True)
    mesh.materials.clear()
    for face in mesh.polygons:
        face.use_smooth=True
    metal=bpy.data.materials.new('Polished brass pen')
    metal.use_nodes=True
    bsdf=metal.node_tree.nodes['Principled BSDF']
    for key, val in [('Base Color',(1,.59,.13,1)),('Metallic',.44),('Roughness',.26),
                     ('Emission Color',(.65,.29,.043,1)),('Emission Strength',.45)]:
        bsdf.inputs[key].default_value=val
    mesh.materials.append(metal)
    tip = bpy.data.objects.new('Sculta nib',mesh)
    scene.collection.objects.link(tip)
    tip.scale=(.094,)*3
    for loc, rgb, energy in [((-2,2,5),(.95,.95,1),240),((3,-3,4),(1,.75,.49),155)]:
        lamp=bpy.data.lights.new('Softbox','AREA')
        lamp.energy=energy; lamp.color=rgb; lamp.shape='DISK'; lamp.size=3
        obj=bpy.data.objects.new('Softbox',lamp); scene.collection.objects.link(obj)
        obj.location=loc; obj.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler()

    camera=bpy.data.cameras.new('Drawing plane')
    cam=bpy.data.objects.new('Camera',camera); scene.collection.objects.link(cam); scene.camera=cam
    camera.type='ORTHO'; camera.sensor_fit='VERTICAL'
    camera.ortho_scale=2*scale
    camera.shift_x=.06*w/h
    # Capture residual endpoints back out of the actual Blender spline arrays,
    # not just out of the high-precision model used to populate them.
    residual_xyz=np.array([[tuple(p.co)[:3] for p in sp.points] for sp in marks.data.splines])
    residual_path=out/'residual_geometry.npz'
    np.savez_compressed(residual_path,xyz=residual_xyz,indices=np.arange(0,len(z),16,dtype=int))
    old=None; start=time.monotonic()
    for f,(j,t,_) in states.items():
        if f in cp.records: continue
        _,shot,u=state(f,fps); m=shot[2]
        chain=chain_at(dc,k,c,m,u)
        if j!=old:
            original.hide_render=j not in (0,5)
            marks.hide_render=j!=5
            arm.hide_render=j>=5
            for i,obj in enumerate(rings):
                obj.hide_render=j>=5 or i>=m
        if j<5:
            for i,p in enumerate(chain[:-1]):
                rings[i].location=(p.real,p.imag,0)
            put(arm.data.splines[0],chain,.0008)
        if j in (1,2,3,4):
            put(line.data.splines[0],growing_trace(curves[m],u,chain[-1]),.001)
        elif j!=old:
            put(line.data.splines[0],curves[m],.001)
        # At the hooks and reveal the entire closed trace is already present;
        # intermediate shots end at the pen, including the shared closed endpoint.
        last_trace=line.data.splines[0].points[-1].co
        last_arm=arm.data.splines[0].points[-1].co
        old=j
        tip.location=(chain[-1].real,chain[-1].imag,.02)
        tilt=.14+.085*math.sin(2*math.pi*f/(fps*DURATION))
        cam.location=(mid[0],mid[1]-12*math.sin(tilt),12*math.cos(tilt))
        cam.rotation_euler=(tilt,0,0)
        bpy.context.view_layer.update()
        pt=world_to_camera_view(scene,cam,tip.matrix_world.translation)
        px,py=pt.x*w,(1-pt.y)*h
        expx=.44*w+(chain[-1].real-mid[0])*h/(2*scale)
        expy=.5*h-((chain[-1].imag-mid[1])*math.cos(tilt)+.02*math.sin(tilt))*h/(2*scale)
        if max(abs(px-expx),abs(py-expy))>.001:
            raise ValueError(f'Blender tip projection drift at {f}: {(px,py)} vs {(expx,expy)}')
        path=cp.path(f); pending=path.with_suffix('.pending.png')
        scene.render.filepath=str(pending)
        bpy.ops.render.render(write_still=True)
        os.replace(pending,path)
        cp.add(dict(frame=f,shot=j,model_time=t,sample=f,path=path.name,sha256=digest(path),
                    tip_complex=[float(chain[-1].real),float(chain[-1].imag)],
                    tip_xy=[px,py],tilt=tilt,terms=m,phase=u,
                    mesh_tip_world=list(tip.matrix_world.translation),
                    trace_end_xyz=list(last_trace)[:3],
                    arm_end_xyz=None if arm.hide_render else list(last_arm)[:3]))
        if len(cp.records)%30==0 or len(cp.records)==1:
            print('FOURIER_CHECKPOINT', f, len(cp.records),time.monotonic()-start,flush=True)
    cp.finish(dict(native=True,math=audit,elapsed_seconds=time.monotonic()-start,
                   camera_xy=mid.tolist(),camera_scale=scale,samples=args.samples,
                   residual_geometry_sha256=digest(residual_path),
                   renderer='Blender Cycles CPU',sculta_sha256=digest(glb)))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--glb',required=True); parser.add_argument('--out',required=True)
    parser.add_argument('--first',type=int,default=0); parser.add_argument('--last',type=int,default=2700)
    parser.add_argument('--width',type=int,default=1080); parser.add_argument('--samples',type=int,default=8)
    run(parser.parse_args(sys.argv[sys.argv.index('--')+1:]))
