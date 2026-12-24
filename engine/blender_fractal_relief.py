"""EP011 Cycles surface plates only; annotation probe and planar math are separate.

blender -b -t 6 --python-exit-code 1 -P engine/blender_fractal_relief.py -- \
    --probe renders/sculta_smoke/probe.png --glb renders/sculta_smoke/sphere.glb --out renders/EP011_relief_blender
Local sequence 0..539 maps to the three disjoint global relief shots; see frame receipts.
"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from engine.fractal_relief import END, PANEL, SHOTS, TOTAL, camera, mesh_arrays, shot
from engine.frame_checkpoint import FrameCheckpoint, digest


def ink_mesh(name,xyz,tri,rgb,material):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(xyz.tolist(),[],tri.tolist())
    if mesh.validate(): raise ValueError('invalid triangles in numerical mesh')
    mesh.update()
    colour=mesh.color_attributes.new(name='escape',type='FLOAT_COLOR',domain='POINT')
    c=rgb.astype(float)/255
    rgba=np.ones((len(rgb),4),np.float32)
    rgba[:,:3]=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
    colour.data.foreach_set('color',rgba.ravel())
    mesh.polygons.foreach_set('use_smooth',np.ones(len(tri),dtype=np.bool_))
    mesh.materials.append(material)
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
    # Read Blender positions/indices back out rather than merely hashing inputs.
    from_mesh=np.empty(xyz.shape,np.float32); mesh.vertices.foreach_get('co',from_mesh.ravel())
    actual=np.empty(3*len(tri),np.int32)
    mesh.loops.foreach_get('vertex_index',actual)
    np.testing.assert_array_equal(from_mesh,xyz.astype(np.float32))
    np.testing.assert_array_equal(actual.reshape(tri.shape),tri)
    actual_color=np.empty_like(rgba);colour.data.foreach_get('color',actual_color.ravel())
    np.testing.assert_array_equal(actual_color,rgba)
    return obj,dict(xyz_float32_sha256=hashlib.sha256(from_mesh.tobytes()).hexdigest(),
                    triangles_int32_sha256=hashlib.sha256(actual.tobytes()).hexdigest(),
                    rgb8_sha256=hashlib.sha256(rgb.tobytes()).hexdigest(),
                    linear_rgba_float32_sha256=hashlib.sha256(actual_color.tobytes()).hexdigest())


def run(args):
    w,h,fps=1080,1920,60; left,top,size=PANEL
    if not 0<=args.first<args.last<=TOTAL or not 1<=args.samples<=128: raise ValueError('invalid native plan')
    glb,probe,out=[Path(x).resolve() for x in (args.glb,args.probe,args.out)]
    info=json.loads(probe.with_suffix('.json').read_text())
    if info['source_glb_sha256']!=digest(glb) or info['probe_png_sha256']!=digest(probe): raise ValueError('invalid Blender annotation asset receipt')
    sources=[Path(__file__),ROOT/'engine/fractal.py',ROOT/'engine/fractal_relief.py',glb,probe,probe.with_suffix('.json')]
    job=dict(width=w,height=h,fps=fps,start=args.first,stop=args.last,alpha='straight',engine='CYCLES',samples=args.samples,
             blender=bpy.app.version_string,global_intervals=[[s[0],s[1]] for s in SHOTS],
             sources={p.name:digest(p) for p in sources})
    states={k:(shot(k)[1],k/fps,k) for k in range(args.first,args.last)}
    cp=FrameCheckpoint(out,job,states)
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
    sc.render.engine='CYCLES';sc.cycles.samples=args.samples;sc.cycles.use_denoising=False
    sc.cycles.use_adaptive_sampling=False;sc.cycles.max_bounces=2;sc.cycles.seed=11033
    sc.render.resolution_percentage=100;sc.render.resolution_x=w;sc.render.resolution_y=h
    sc.render.fps=fps;sc.render.film_transparent=True;sc.render.use_persistent_data=True
    sc.render.use_border=True;sc.render.use_crop_to_border=False
    sc.render.border_min_x=left/w;sc.render.border_max_x=(left+size)/w
    sc.render.border_min_y=1-(top+size)/h;sc.render.border_max_y=1-top/h
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
    sc.render.image_settings.color_depth='8';sc.render.image_settings.compression=65
    sc.view_settings.view_transform='Standard'
    mat=bpy.data.materials.new('Finite escape field | enamel');mat.use_nodes=True
    g=mat.node_tree; attr=g.nodes.new('ShaderNodeVertexColor');attr.layer_name='escape'
    bs=g.nodes.get('Principled BSDF')
    for k,v in [('Metallic',.22),('Roughness',.42),('Specular IOR Level',.39),('Emission Strength',.28)]:
        bs.inputs[k].default_value=v
    for k in ('Base Color','Emission Color'):g.links.new(attr.outputs['Color'],bs.inputs[k])
    world=bpy.data.worlds.new('Petrol studio');world.use_nodes=True
    world.node_tree.nodes['Background'].inputs[0].default_value=(.38,.57,.67,1)
    world.node_tree.nodes['Background'].inputs[1].default_value=.42;sc.world=world
    for name,pos,color,energy,sz in [('Cool softbox',(-3,-4,7),(.76,.92,1),630,4),('Amber rim',(3,2,4),(1,.76,.47),480,2.4)]:
        light=bpy.data.lights.new(name,'AREA');light.shape='DISK';light.size=sz
        light.energy=energy;light.color=color;obj=bpy.data.objects.new(name,light)
        sc.collection.objects.link(obj);obj.location=pos;obj.rotation_euler=(Vector((0,0,.4))-obj.location).to_track_quat('-Z','Y').to_euler()
    cam=bpy.data.objects.new('Relief orthographic',bpy.data.cameras.new('Relief camera'))
    sc.collection.objects.link(cam);sc.camera=cam;cam.data.type='ORTHO';cam.data.sensor_fit='VERTICAL'
    cam.data.shift_x=(w/2-left-size/2)/h;cam.data.shift_y=(top+size/2-h/2)/h
    surfaces={};meshes=[]
    for span in (.06,.008):
        xyz,tri,rgb,meta=mesh_arrays(END,span)
        obj,binding=ink_mesh(f'Finite escape | span {span}',xyz,tri,rgb,mat)
        surfaces[span]=(obj,xyz);meshes.append({**meta,**binding})
    t0=time.monotonic();old=None
    for f,(j,t,idx) in states.items():
        if f in cp.records:continue
        gf,_,span,e,a=shot(f)
        if old!=span:
            for sp,(obj,_) in surfaces.items():obj.hide_render=sp!=span
            old=span
        _,xyz=surfaces[span]
        focal,basis,pane=camera(xyz,e,a)
        cam.location=focal+12*basis[2];cam.rotation_euler=Matrix(basis.T.tolist()).to_euler()
        cam.data.ortho_scale=pane*h/size
        p=cp.path(f);pending=p.with_suffix('.pending.png')
        sc.render.filepath=str(pending);bpy.ops.render.render(write_still=True);os.replace(pending,p)
        cp.add(dict(frame=f,global_frame=gf,shot=j,model_time=t,sample=idx,path=p.name,sha256=digest(p),
                    world_span=span,elevation_deg=e,azimuth_deg=a,focal=focal.tolist(),panel_ortho_scale=pane))
        if f%30==0:print('RELIEF_CHECKPOINT',f,gf,len(cp.records),flush=True)
    cp.finish(dict(native=True,renderer='Blender Cycles CPU',sculta_sha256=digest(glb),
                   sculta_role='Separate Blender-rendered annotation marker, not the relief mesh.',
                   probe_sha256=digest(probe),meshes=meshes,elapsed_seconds=time.monotonic()-t0,
                   panel_xywh=[left,top,size,size]))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('glb','probe','out'):p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--first',type=int,default=0);p.add_argument('--last',type=int,default=TOTAL)
    p.add_argument('--samples',type=int,default=8)
    run(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
