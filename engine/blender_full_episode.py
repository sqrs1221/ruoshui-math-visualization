"""Render EP001 natively with Blender Cycles, using the established mathematical scene.
Stream the unique evaluated states; hold frames refer to those same pixels. Camera
fits the projected sphere/rod extents analytically. No image upscaling or VTK.
Run inside blender -b -t N -P engine/blender_full_episode.py -- GLB OUT LO HI.
"""
import sys, pathlib, math, json, hashlib, time, argparse, fcntl
import numpy as np
from PIL import Image
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from engine.frame_checkpoint import atomic_json, digest, png_header
from engine.geometry import hypercube
from engine.timeline import phase_at
from engine.construction import construction

W,H=1080,1920
# Integer-pixel native render borders (no resampling). Both margins fit the
# existing alpha compositor's [556,1312) vertical image-space transport band.
X0,X1,Y0,Y1=84,864,556,1312

def geometry(f):
    p,vis,u=construction(f/60); vis=sorted(vis); phase=phase_at(f/60)
    key=hashlib.sha256(np.asarray(vis,dtype='<i2').tobytes()+np.round(p[vis],12).astype('<f8').tobytes()+np.round(phase,12).tobytes()).hexdigest()
    return key,p,vis,phase

def frame_map():
    first={}; result=[]
    for f in range(2700):
        k=geometry(f)[0];result.append(first.setdefault(k,f))
    return result

def studio(mat,col):
    """Noise-free virtual studio: actual Cycles primary hits, interpolated
    surface normals, two diffuse lobes, colored grazing rim and a specular strip.
    Analytic lighting intentionally does not imply multiple-bounce illumination."""
    tr=mat.node_tree;tr.nodes.clear()
    def node(k):return tr.nodes.new(k)
    def link(a,b):tr.links.new(a,b)
    normal=node('ShaderNodeNewGeometry').outputs['Normal']
    def lobe(v,p):
        d=node('ShaderNodeVectorMath');d.operation='DOT_PRODUCT';link(normal,d.inputs[0]);d.inputs[1].default_value=v
        m=node('ShaderNodeMath');m.operation='MAXIMUM';link(d.outputs['Value'],m.inputs[0]);m.inputs[1].default_value=0
        e=node('ShaderNodeMath');e.operation='POWER';link(m.outputs[0],e.inputs[0]);e.inputs[1].default_value=p;return e.outputs[0]
    def tint(sig,c):
        v=node('ShaderNodeVectorMath');v.operation='SCALE';v.inputs[0].default_value=c;link(sig,v.inputs['Scale']);return v.outputs[0]
    def add(a,b):
        v=node('ShaderNodeVectorMath');v.operation='ADD';link(a,v.inputs[0]);link(b,v.inputs[1]);return v.outputs[0]
    base=node('ShaderNodeRGB');base.outputs[0].default_value=(*[v*.32 for v in col],1)
    v=add(base.outputs[0],tint(lobe((.52,-.38,.764),1.3),tuple(x*2.4 for x in col)))
    v=add(v,tint(lobe((-.65,.68,.34),1.5),tuple(x*.85 for x in col)))
    v=add(v,tint(lobe((.74,.31,.596),14),(.76,.86,1.05)))
    emit=node('ShaderNodeEmission');link(v,emit.inputs[0]);link(emit.outputs[0],node('ShaderNodeOutputMaterial').inputs['Surface'])

def native_extent(width):
    if width not in (1080,2160): raise ValueError('native portrait widths: 1080 or 2160')
    s=width//1080
    return width,1920*s,84*s,864*s,556*s,1312*s


def native_job(glb,width,height,crop,blender,threads):
    """Pixel job identity is independent of chunk boundaries or completion order."""
    files=('blender_full_episode.py','blender_scene.py','construction.py','geometry.py',
           'scene_data.py','timeline.py')
    return dict(schema='ep001-native-cycles-v1',native_canvas=[width,height],
                crop_xywh=list(crop),fps=60,global_frames=[0,2700],glb_sha256=digest(glb),
                source_sha256={name:digest(ROOT/'engine'/name) for name in files},
                blender_version=blender[0],blender_build=blender[1],threads=threads,
                samples=4,seed=0,device='CPU',adaptive_sampling=False,bounces=0,
                color_transform='AgX',dither=0,transparent=True,format='RGBA8')


def verify_native_row(folder,row,f,key,job_sha,crop):
    """Check a crash-safe per-frame record against the current job and its PNG."""
    if row['job_sha256']!=job_sha or row['frame']!=f or row['state_key']!=key:
        raise ValueError(f'wrong job/frame/state for {f}')
    path=folder/f'f{f:04}.png'
    if row['png_sha256']!=digest(path): raise ValueError(f'PNG digest mismatch at {f}')
    x,y,w,h=crop
    png_header(path,w,h)
    a,b,c,d=row['alpha_bbox_xyxy']
    if not(x<a<c<x+w and y<b<d<y+h):raise ValueError(f'clipped alpha bounds at {f}')
    return [f,key,[a,b,c,d],row['render_seconds']]


def render(glb,out,lo,hi,width=1080,priority=()):
    import bpy
    from mathutils import Vector
    from engine.blender_scene import make_scene,look_at
    W,H,X0,X1,Y0,Y1=native_extent(width)
    strict=width==2160
    crop=(X0,Y0,X1-X0,Y1-Y0)
    if not 0<=lo<hi<=2700: raise ValueError('invalid half-open interval')
    if any(not lo<=f<hi for f in priority): raise ValueError('priority outside interval')
    out.mkdir(parents=True,exist_ok=True)
    fmap=frame_map()
    scene,base=make_scene(W,H,60,45,glb,True,[1],4,True,True)
    # Single keyed starter frame built using existing Sculta import and rod geometry.
    for db in (*scene.objects,*bpy.data.curves,*bpy.data.cameras):
        db.animation_data_clear()
    for mat,col in [('cyan',(.028,.43,.83)),('violet',(.41,.095,.70)),('fourth_dimension',(.98,.41,.052)),('node',(.60,.77,.95))]:
        studio(bpy.data.materials[mat],col)
    scene.render.use_persistent_data=True
    scene.cycles.use_adaptive_sampling=False
    scene.cycles.samples=4
    if strict:
        scene.cycles.seed=0;scene.cycles.device='CPU'
    scene.cycles.max_bounces=0
    scene.view_settings.view_transform='AgX'
    scene.render.use_border=scene.render.use_crop_to_border=True
    # Tiny interior epsilon guards Blender's integer truncation and rounding.
    scene.render.border_min_x=(X0+.01)/W;scene.render.border_max_x=(X1+.01)/W
    scene.render.border_min_y=(H-Y1+.01)/H;scene.render.border_max_y=(H-Y0+.01)/H
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_depth='8';scene.render.image_settings.color_mode='RGBA';scene.render.image_settings.compression=15
    scene.render.dither_intensity=0
    cam=scene.camera
    _,edges=hypercube()
    records=[]; frame_hashes={}
    if strict:
        # Never share a single output directory between simultaneous jobs.
        lock=(out/'.native-render.lock').open('a')
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        threads=scene.render.threads if scene.render.threads_mode=='FIXED' else 'auto'
        if '-t' in sys.argv: threads=int(sys.argv[sys.argv.index('-t')+1])
        job=native_job(glb,W,H,crop,(bpy.app.version_string,bpy.app.build_hash.decode()),threads)
        jobpath=out/'job.json'
        if jobpath.exists():
            if json.loads(jobpath.read_text())!=job:raise ValueError('different native render job')
        else:
            if any(out.glob('f*.png')) or any(out.glob('chunk_*.json')) or (out/'receipts').exists():
                raise ValueError('unbound native output; use a clean directory')
            atomic_json(jobpath, job)
        job_sha=digest(jobpath)
        (out/'receipts').mkdir(exist_ok=True)
        # Resolve hold priorities to their actual source states within the chunk.
        priority=[fmap[f] for f in priority if lo<=fmap[f]<hi]
    order=dict.fromkeys([*priority,*range(lo,hi)])
    for f in order:
        if fmap[f]!=f:continue
        key,pts,vis,phase=geometry(f)
        if strict:
            receipt=out/'receipts'/f'f{f:04}.json'
            png=out/f'f{f:04}.png'
            if receipt.exists():
                row=json.loads(receipt.read_text())
                records.append(verify_native_row(out,row,f,key,job_sha,crop))
                frame_hashes[str(f)]=row['png_sha256']
                continue
            if png.exists():
                i=0
                while (orphan:=png.with_suffix(f'.orphan-{i}.png')).exists(): i+=1
                png.replace(orphan)
        angle=.6+.4*math.sin(2*math.pi*phase)
        center=Vector(pts[vis].mean(axis=0))
        cam.location=center+Vector((10*math.cos(angle),10*math.sin(angle),5.2))
        look_at(cam,center)
        basis=np.asarray(cam.rotation_euler.to_matrix())
        xy=pts[vis]@basis[:,:2]
        lower,upper=xy.min(0)-.085,xy.max(0)+.085
        cam.location+=Vector(basis[:,:2]@((lower+upper)*.5-np.asarray(center)@basis[:,:2]))
        cam.data.ortho_scale=max(.72,(upper[0]-lower[0])/.66,(upper[1]-lower[1])/(.355*H/W))
        cam.data.shift_x=.06;cam.data.shift_y=-.022
        for i in range(16):
            obj=scene.objects[f'vertex_{i}'];obj.hide_render=i not in vis;obj.location=pts[i]
        for i,j,axis in edges:
            obj=scene.objects[f'edge_{i}_{j}'];obj.hide_render=not(i in vis and j in vis)
            for point,n in zip(obj.data.splines[0].points,(i,j)):point.co=(*pts[n],1)
        bpy.context.view_layer.update()
        p=out/f'f{f:04}.png'; pending=p.with_suffix('.pending.png') if strict else p
        scene.render.filepath=str(pending);start=time.monotonic()
        bpy.ops.render.render(write_still=True)
        with Image.open(pending) as im:
            assert im.size==(X1-X0,Y1-Y0),(im.size,X1-X0,Y1-Y0)
            b=im.getchannel('A').getbbox()
            assert b and b[0]>0 and b[1]>0 and b[2]<im.width and b[3]<im.height,(f,b)
        records.append([f,key,[b[0]+X0,b[1]+Y0,b[2]+X0,b[3]+Y0],round(time.monotonic()-start,3)])
        if strict:
            pending.replace(p)
            row=dict(job_sha256=job_sha,frame=f,state_key=key,png_sha256=digest(p),
                     alpha_bbox_xyxy=records[-1][2],render_seconds=records[-1][3])
            atomic_json(receipt,row)
            frame_hashes[str(f)]=row['png_sha256']
        if f in priority or len(records)%40==0: print('PROGRESS',f,len(records),flush=True)
    result=dict(frames=sorted(records,key=lambda row:row[0]),asset=base['asset'],
                renderer='Blender Cycles deterministic studio materials, native 4 subpixel samples')
    if strict:
        assert sorted(row[0] for row in records)==[f for f in range(lo,hi) if fmap[f]==f]
        result.update(job_sha256=job_sha,png_sha256=frame_hashes,crop_xywh=crop,
                      native_canvas=[W,H],global_interval=[lo,hi])
    atomic_json(out/f'chunk_{lo}_{hi}.json',result)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('glb',type=pathlib.Path);ap.add_argument('out',type=pathlib.Path)
    ap.add_argument('lo',type=int);ap.add_argument('hi',type=int)
    ap.add_argument('--native-width',type=int,choices=(1080,2160),default=1080)
    ap.add_argument('--priority-frames',type=int,nargs='+',default=[])
    arg=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    render(arg.glb.resolve(),arg.out.resolve(),arg.lo,arg.hi,arg.native_width,arg.priority_frames)
