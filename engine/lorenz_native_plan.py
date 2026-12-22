"""Inspect or continue EP021 native vertical production without duplicate geometry."""
import argparse
import json
from pathlib import Path
import subprocess

from PIL import Image

from engine.compose_lorenz_blender import border_clearance, compose, geometry_spans
from engine.recover_lorenz_geometry import pixel_md5_bgra
from engine.frame_checkpoint import digest

# Existing job boundaries. Render diagnostic intervals first; compose in timeline order.
PLAN=(('intro',0,180),('bodyA',180,525),('parameters',525,690),('bodyB',690,1530),
      ('crossing',1530,1680),('bodyC',1680,2580),('ending',2580,2700))
PRIORITY=('intro','parameters','crossing','ending','bodyA','bodyB','bodyC')
FPS=60
WIDTHS=(1080,2160)
SAMPLE_COUNT=7001


def verify_pixels(items, width, height):
    for root,row,border,recovered_hash in items:
        path=root/row['path']
        if recovered_hash is None and digest(path)!=row['sha256']:
            raise ValueError(f'PNG digest mismatch at frame {row["frame"]}')
        with Image.open(path) as frame:
            if frame.size!=(width,height) or frame.mode!='RGBA':
                raise ValueError(f'invalid native frame at {row["frame"]}')
            if recovered_hash is not None and pixel_md5_bgra(frame.tobytes('raw','BGRA'))!=recovered_hash:
                raise ValueError(f'recovered BGRA digest mismatch at frame {row["frame"]}')
            bounds=frame.getchannel('A').getbbox()
            if not bounds or bounds==(0,0,width,height):
                raise ValueError(f'expected native transparent geometry at {row["frame"]}')
            if border:
                border_clearance(bounds,row['render_border_pixels'],width,height)
    return len(items)


def state(root,trajectory,width,verify=False):
    root=Path(root)
    track_sha=digest(Path(trajectory))
    out=[]
    for name,first,last in PLAN:
        place=root/name
        seal=place/'report.json'
        planned=list(range(first,last))
        completed=0
        seconds=0.
        origin=None
        pixel_count=None
        sealed=seal.is_file()
        if sealed:
            r=json.loads(seal.read_text())
            (w,h,f,identity),sources,items=geometry_spans(place,track_sha,SAMPLE_COUNT,video=True)
            frames=[x[1]['frame'] for x in items]
            if (w,h,f,frames)!=(width,width*16//9,FPS,planned):
                raise ValueError(f'{name}: sealed geometry differs from the plan')
            if identity is None:
                raise ValueError(f'{name}: sealed geometry needs full job provenance')
            origin=sources[0]['origin']
            if verify:
                pixel_count=verify_pixels(items,w,h)
            completed=len(frames)
            seconds=float(r['elapsed_seconds'])
        elif (place/'checkpoint.json').is_file():
            d=json.loads((place/'checkpoint.json').read_text())
            job=json.loads((place/'job.json').read_text())
            if digest(place/'job.json')!=d['job_sha256']:
                raise ValueError(f'{name}: checkpoint does not bind to its job')
            if (job['width'],job['height'],job['fps'],job['frames'],job['trajectory_sha256'])!=(
                    width,width*16//9,FPS,planned,track_sha):
                raise ValueError(f'{name}: resume would mix incompatible native jobs')
            records=d['records']
            seen=[row['frame'] for row in records]
            if len(seen)!=len(set(seen)) or not set(seen)<=set(planned):
                raise ValueError(f'{name}: invalid checkpoint frame list')
            # Partial counts are informational. Blender itself validates every cached PNG before reuse.
            completed=len(seen)
            seconds=sum(row['seconds'] for row in records)
        out.append(dict(name=name,global_frames=[first,last],frames=last-first,
                        checkpoint_records=completed,sealed=sealed,origin=origin,
                        pixel_verified=pixel_count,frame_render_seconds=seconds))
    return out


def reuse_composite(root,trajectory,width):
    out=root/'full-native'
    seal=out/'report.json'; video=out/'preview.mp4'
    if not seal.exists() and not video.exists():
        return None
    if not seal.is_file() or not video.is_file():
        raise ValueError('incomplete existing composite; preserve it before retrying')
    r=json.loads(seal.read_text())
    expected=[digest(root/x[0]/'report.json') for x in PLAN]
    actual=[item['receipt_sha256'] for item in r['geometry_sources']]
    if ((r['width'],r['height'],r['fps'],r['frames'])!=(width,width*16//9,FPS,2700)
            or actual!=expected or r['trajectory_sha256']!=digest(trajectory)
            or r['sha256']!=digest(video)):
        raise ValueError('existing composite is not compatible; preserve it before retrying')
    identity=r['render_identity']
    if (identity['formula_backend'],identity['formula_motion'],identity['h264_crf'],
            identity['score_preset'],identity['audio_tail_seconds'])!=('manim','fade',14,'kinetic',0):
        raise ValueError('existing composite settings differ from the native plan')
    return r


def run(root,trajectory,width,blender,threads,samples):
    root,trajectory=Path(root),Path(trajectory)
    for name in PRIORITY:
        jobs={x['name']:x for x in state(root,trajectory,width)}
        job=jobs[name]
        if job['sealed']:
            continue
        start,end=job['global_frames']
        subprocess.run([blender,'-b','-t',str(threads),'--python-exit-code','1',
                        '-P','engine/blender_lorenz.py','--','--trajectory',str(trajectory),
                        '--out',str(root/name),'--width',str(width),'--fps',str(FPS),'--samples',str(samples),
                        '--interval',str(start/FPS),str(end/FPS),'--border'],check=True)
    if not all(j['sealed'] for j in state(root,trajectory,width)):
        raise RuntimeError('full timeline is not sealed')
    if report:=reuse_composite(root,trajectory,width):
        return report
    # Compose validates source pixel hashes and checks homogeneous job identities.
    return compose([root/x[0] for x in PLAN],trajectory,root/'full-native',video=True,
                   formula_backend='manim',formula_motion='fade',crf=14,score_preset='kinetic')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',required=True)
    p.add_argument('--trajectory',required=True)
    p.add_argument('--width',type=int,choices=WIDTHS,default=1080)
    p.add_argument('--blender',default='blender')
    p.add_argument('--threads',type=int,default=8)
    p.add_argument('--samples',type=int,default=16)
    p.add_argument('--verify',action='store_true',help='Reopen every sealed PNG and verify source pixels')
    p.add_argument('--run',action='store_true',help='Actively resume then assemble. Do not run alongside another writer.')
    a=p.parse_args()
    if a.threads<1 or a.samples<1:
        p.error('threads and samples must be positive')
    if a.run:
        run(a.root,a.trajectory,a.width,a.blender,a.threads,a.samples)
    jobs=state(a.root,a.trajectory,a.width,a.verify)
    print(json.dumps({'width':a.width,'fps':FPS,'sealed_geometry_frames':sum(j['frames'] for j in jobs if j['sealed']),
                      'episode_frames':PLAN[-1][-1],'jobs':jobs},indent=2))
