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

def assemble(folder,out,wait_seconds=0):
    folder=Path(folder);out=Path(out);out.mkdir(parents=True,exist_ok=True)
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
    cmd=['ffmpeg','-y','-hide_banner','-loglevel','error','-xerror','-f','image2pipe','-framerate','60','-vcodec','png','-threads','2','-i','-','-filter_threads','2','-vf','format=rgba,pad=1080:1920:84:556:color=black@0','-an','-c:v','ffv1','-level','3','-coder','0','-context','0','-slices','6','-threads','3','-pix_fmt','bgra',str(target)]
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
                        if im.mode!='RGBA' or im.size!=(780,756):raise ValueError(f'bad native PNG {p}')
                        b=im.getchannel('A').getbbox()
                        if not b or min(b[:2])<=0 or b[2]>=780 or b[3]>=756:raise ValueError(f'clipped native render {src}')
                        box=[b[0]+84,b[1]+556,b[2]+84,b[3]+556]
                        boxes[src]=box;hashes[src]=hashlib.md5(im.tobytes()).hexdigest()
                        canvas=Image.new('RGBA',(1080,1920),(0,0,0,0));canvas.paste(im,(84,556))
                        full_hashes[src]=hashlib.md5(canvas.tobytes()).hexdigest()
                    originals[src]=hashlib.sha256(data).hexdigest()
                last=src
            enc.stdin.write(data);manifest.append([f,src,hashes[src],full_hashes[src]])
            if (f+1)%180==0:print('Encoded native frames:',f+1,flush=True)
    finally:
        enc.stdin.close()
        if enc.wait():raise RuntimeError('geometry encoding failed')
    reports=[json.loads(x.read_text()) for x in sorted(folder.glob('chunk_*.json'))]
    if not reports:raise ValueError('missing Blender chunk reports')
    assets={r['asset']['sha256'] for r in reports}; assert len(assets)==1
    unique=set()
    for r in reports:
        for f,key,box,seconds in r['frames']:
            if f in unique or f!=seq[f] or key!=keys[f] or box!=boxes[f]:
                raise ValueError(f'incorrect Blender receipt for {f}')
            unique.add(f)
    assert unique==set(seq), 'not all frames signed off by completed renders'
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,r_frame_rate,pix_fmt:packet=pts_time','-show_packets','-of','json',str(target)]))
    v=probe['streams'][0];assert (v['width'],v['height'],v['r_frame_rate'],v['pix_fmt'])==(1080,1920,'60/1','bgra')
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
    provenance={'frame_columns':['global_frame','first_rendered_frame','crop_rgba_md5','full_rgba_md5'],'frame_sources':manifest,'unique_png_sha256':originals,'crop_native_xywh':[84,556,780,756]}
    (out/'geometry-provenance.json').write_text(json.dumps(provenance,separators=(',',':'))+'\n')
    report=dict(status='PASS_NATIVE_BLENDER_GEOMETRY',width=1080,height=1920,fps=60,source_interval=[0,45],frames=2700,growth=True,alpha_mode='straight',alpha_union=union,geometry_sha256=digest,geometry_backend='Sculta GLB and native Blender Cycles; 4 deterministic AA samples, analytical studio surfaces; no VTK or upscaling',unique_states_rendered=len(unique),reused_identical_geometry_frames=2700-len(unique),native_crop=[84,556,780,756],sculta_glb_sha256=assets.pop(),decoded_full_canvas_rgba_checks=2700,decoded_pts_checks=2700,blender_build=subprocess.check_output(['blender','--version'],text=True).splitlines()[0], renderer_source_sha256=hashlib.sha256(Path(__file__).with_name('blender_full_episode.py').read_bytes()).hexdigest(), provenance_sha256=hashlib.sha256((out/'geometry-provenance.json').read_bytes()).hexdigest())
    (out/'report.pending.json').write_text(json.dumps(report,indent=2)+'\n');(out/'report.pending.json').replace(out/'report.json');print(report,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder');p.add_argument('out');p.add_argument('--wait-seconds',type=int,default=0,help='maximum time to wait per pending native frame');a=p.parse_args();assemble(a.folder,a.out,a.wait_seconds)
