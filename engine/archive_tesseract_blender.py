"""Verify distinct Cycles frames, encode complete native canvas and verify decoded RGBA."""
import argparse,hashlib,io,json,subprocess,time
from pathlib import Path
import numpy as np
from PIL import Image
from engine.construction import construction
from engine.timeline import phase_at

def frame_key(f):
    pts,vis,_=construction(f/60);vis=sorted(vis)
    return hashlib.sha256(np.asarray(vis,dtype='<i2').tobytes()+np.round(pts[vis],12).astype('<f8').tobytes()+np.round(phase_at(f/60),12).tobytes()).hexdigest()

NATIVE_PROFILES={1080: (1920, (84,556,780,756)), 2160: (3840, (168,1112,1560,1512))}


def load_native_job(folder,width,crop):
    """Bind high-resolution receipts to the exact renderer and scene sources."""
    data=(folder/'job.json').read_bytes()
    job=json.loads(data)
    if (job.get('schema'),job.get('native_canvas'),job.get('crop_xywh'),job.get('fps'),
        job.get('global_frames'),job.get('samples'),job.get('format'),job.get('transparent')) != (
          'ep001-native-cycles-v1',[width,NATIVE_PROFILES[width][0]],list(crop),60,[0,2700],4,'RGBA8',True):
        raise ValueError('native render job profile does not match archive profile')
    expected=('blender_full_episode.py','blender_scene.py','construction.py','geometry.py','scene_data.py','timeline.py')
    sources=job.get('source_sha256',{})
    if set(sources)!=set(expected):
        raise ValueError('missing renderer/source binding')
    for name,digest in sources.items():
        if hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()!=digest:
            raise ValueError(f'native job source mismatch: {name}')
    return job,hashlib.sha256(data).hexdigest()


def verify_native_receipt(folder,frame,state_key,box,png_sha,job_sha):
    r=json.loads((folder/'receipts'/f'f{frame:04}.json').read_text())
    if (r.get('frame'),r.get('state_key'),r.get('alpha_bbox_xyxy'),r.get('png_sha256'),r.get('job_sha256')) != (
          frame,state_key,box,png_sha,job_sha):
        raise ValueError(f'wrong job, state, box or PNG identity at native frame {frame}')
    return r


def assemble(folder,out,wait_seconds=0,width=1080):
    folder=Path(folder);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    height,crop=NATIVE_PROFILES[width]
    x,y,cw,ch=crop
    job,job_sha=load_native_job(folder,width,crop) if width==2160 else (None,None)
    # Work may overlap the render, but publication requires every final checked receipt.
    keys=[frame_key(f) for f in range(2700)]
    first={};seq=[first.setdefault(key,f) for f,key in enumerate(keys)]
    # Hash quantization is an index only, never grounds to reuse different pixels.
    # Recheck *exact* visible coordinates and camera phase for each alias.
    for f,src in enumerate(seq):
        if f!=src:
            a,va,_=construction(f/60);b,vb,_=construction(src/60)
            ids=sorted(va)
            if va!=vb or phase_at(f/60)!=phase_at(src/60) or not np.array_equal(a[ids],b[ids]):
                raise ValueError(f'inexact hold {f} versus {src}')
    # The timeline has genuine holds; manifest spells out every geometry source.
    manifest=[];hashes={};full_hashes={};boxes={};originals={}
    target=out/'geometry.pending.mkv'
    cmd=['ffmpeg','-y','-hide_banner','-loglevel','error','-xerror','-f','image2pipe','-framerate','60','-vcodec','png','-threads','2','-i','-','-filter_threads','2','-vf',f'format=rgba,pad={width}:{height}:{x}:{y}:color=black@0','-an','-c:v','ffv1','-level','3','-coder','0','-context','0','-slices','6','-threads','3','-pix_fmt','bgra',str(target)]
    enc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    last=None
    try:
        for f,src in enumerate(seq):
            p=folder/f'f{src:04}.png'
            if src!=last:
                deadline=time.monotonic()+wait_seconds
                while True:
                    data=p.read_bytes() if p.exists() else b''
                    if data.endswith(bytes.fromhex('0000000049454e44ae426082')):break
                    if time.monotonic()>=deadline:raise ValueError(f'missing or incomplete native frame {src}')
                    time.sleep(.35)
                if src not in hashes:
                    with Image.open(io.BytesIO(data)) as im:
                        if im.mode!='RGBA' or im.size!=(cw,ch):raise ValueError(f'bad native PNG {p}')
                        b=im.getchannel('A').getbbox()
                        if not b or min(b[:2])<=0 or b[2]>=cw or b[3]>=ch:raise ValueError(f'clipped native render {src}')
                        box=[b[0]+x,b[1]+y,b[2]+x,b[3]+y]
                        boxes[src]=box;hashes[src]=hashlib.md5(im.tobytes()).hexdigest()
                        canvas=Image.new('RGBA',(width,height),(0,0,0,0));canvas.paste(im,(x,y))
                        full_hashes[src]=hashlib.md5(canvas.tobytes()).hexdigest()
                    originals[src]=hashlib.sha256(data).hexdigest()
                    if job:
                        receipt=folder/'receipts'/f'f{src:04}.json'
                        while not receipt.is_file() and time.monotonic()<deadline:time.sleep(.1)
                        verify_native_receipt(folder,src,keys[src],box,originals[src],job_sha)
                last=src
            enc.stdin.write(data);manifest.append([f,src,hashes[src],full_hashes[src]])
            if (f+1)%180==0:print('Encoded native frames:',f+1,flush=True)
    finally:
        enc.stdin.close()
        if enc.wait():raise RuntimeError('geometry encoding failed')
    reports=[json.loads(x.read_text()) for x in sorted(folder.glob('chunk_*.json'))]
    if not reports:raise ValueError('missing Blender chunk reports')
    assets={r['asset']['sha256'] for r in reports}
    if len(assets)!=1 or job and assets!={job['glb_sha256']}:
        raise ValueError('inconsistent Sculta asset in render receipts')
    unique=set()
    for r in reports:
        if job and (r.get('job_sha256')!=job_sha or r.get('native_canvas')!=[width,height] or
                    r.get('crop_xywh')!=list(crop)):
            raise ValueError('wrong chunk render profile')
        for f,key,box,seconds in r['frames']:
            if job and r.get('png_sha256',{}).get(str(f))!=originals.get(f):
                raise ValueError(f'chunk does not bind native PNG {f}')
            if f in unique or f!=seq[f] or key!=keys[f] or box!=boxes[f]:
                raise ValueError(f'incorrect Blender receipt for {f}')
            unique.add(f)
    assert unique==set(seq), 'not all frames signed off by completed renders'
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,r_frame_rate,pix_fmt:packet=pts_time','-show_packets','-of','json',str(target)]))
    v=probe['streams'][0];assert (v['width'],v['height'],v['r_frame_rate'],v['pix_fmt'])==(width,height,'60/1','bgra')
    pts=[float(row['pts_time']) for row in probe['packets']]
    assert len(pts)==2700 and max(abs(t-f/60) for f,t in enumerate(pts))<=.00051
    decoded=subprocess.check_output(['ffmpeg','-v','error','-xerror','-threads','3','-i',str(target),'-filter_threads','2','-vf','format=rgba','-c:v','rawvideo','-threads','2','-f','framemd5','-'],text=True)
    rows=[x.split(',') for x in decoded.splitlines() if x and not x.startswith('#')]
    assert [int(x[2]) for x in rows]==list(range(2700)), 'decoded frame presentation time/order'
    got=[x[-1].strip() for x in rows]
    assert got==[m[3] for m in manifest], 'RGBA pixels changed'
    target.replace(out/'geometry.mkv');target=out/'geometry.mkv'
    with target.open('rb') as source:digest=hashlib.file_digest(source,'sha256').hexdigest()
    union=[min(b[0] for b in boxes.values()),min(b[1] for b in boxes.values()),max(b[2] for b in boxes.values()),max(b[3] for b in boxes.values())]
    provenance={'frame_columns':['global_frame','first_rendered_frame','crop_rgba_md5','full_rgba_md5'],'frame_sources':manifest,'unique_png_sha256':originals,'crop_native_xywh':list(crop)}
    if job:provenance['render_job_sha256']=job_sha
    (out/'geometry-provenance.json').write_text(json.dumps(provenance,separators=(',',':'))+'\n')
    report=dict(status='PASS_NATIVE_BLENDER_GEOMETRY',width=width,height=height,fps=60,source_interval=[0,45],frames=2700,growth=True,alpha_mode='straight',alpha_union=union,geometry_sha256=digest,geometry_backend='Sculta GLB and native Blender Cycles; 4 deterministic AA samples, analytical studio surfaces; no VTK or upscaling',unique_states_rendered=len(unique),reused_identical_geometry_frames=2700-len(unique),native_crop=list(crop),sculta_glb_sha256=assets.pop(),decoded_full_canvas_rgba_checks=2700,decoded_pts_checks=2700,blender_build=subprocess.check_output(['blender','--version'],text=True).splitlines()[0], renderer_source_sha256=hashlib.sha256(Path(__file__).with_name('blender_full_episode.py').read_bytes()).hexdigest(), provenance_sha256=hashlib.sha256((out/'geometry-provenance.json').read_bytes()).hexdigest())
    if job:
        # Copy canonical bytes; independently authenticate in compositor/QA.
        (out/'render-job.json').write_bytes((folder/'job.json').read_bytes())
        report['render_job_sha256']=job_sha
    (out/'report.pending.json').write_text(json.dumps(report,indent=2)+'\n');(out/'report.pending.json').replace(out/'report.json');print(report,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder');p.add_argument('out');p.add_argument('--native-width',type=int,choices=tuple(NATIVE_PROFILES),default=1080);p.add_argument('--wait-seconds',type=int,default=0,help='maximum time to wait per pending native frame');a=p.parse_args();assemble(a.folder,a.out,a.wait_seconds,a.native_width)
