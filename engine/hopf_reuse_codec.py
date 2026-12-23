"""Rebind unchanged native plates after a PNG-compression-only renderer update.

The old and new code must differ only at the PNG compression assignment. A
fresh Cycles render of frame zero must decode identically in all channels.
Keep the original source frames and hashes (hardlink, never modify bytes).
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

from PIL import Image
from engine.frame_checkpoint import FrameCheckpoint, atomic_json, digest


def reuse(old, smoke, target, renderer):
    old,smoke,target,renderer=map(Path,(old,smoke,target,renderer))
    meta=json.loads((old/'job.json').read_text())
    measured=json.loads((smoke/'job.json').read_text())
    source=renderer.read_bytes()
    before=source.replace(b'compression=65',b'compression=10')
    if before==source or hashlib.sha256(before).hexdigest()!=meta['sources']['blender_hopf.py']:
        raise ValueError('renderer differences are not compression only')
    new=json.loads(json.dumps(meta))
    new['sources']['blender_hopf.py']=digest(renderer)
    if dict(new,start=0,stop=1)!=measured:
        raise ValueError('smoke render did not use the identical scene job')
    smoke_report=json.loads((smoke/'report.json').read_text())
    if smoke_report['job_sha256']!=digest(smoke/'job.json') or len(smoke_report['frames'])!=1:
        raise ValueError('smoke report mismatch')
    first=smoke_report['frames'][0]
    if first['frame']!=0 or digest(smoke/first['path'])!=first['sha256']:
        raise ValueError('corrupt or wrong smoke plate')
    states={}
    import ast
    preview=renderer.with_name('hopf_preview.py')
    if digest(preview)!=meta['sources']['hopf_preview.py']:
        raise ValueError('storyboard drift')
    shots=next(ast.literal_eval(n.value) for n in ast.parse(preview.read_text()).body
               if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='SHOTS')
    for f in range(meta['start'],meta['stop']):
        j=next(i for i,s in enumerate(shots) if s[0]*meta['fps']<=f<s[1]*meta['fps'])
        states[f]=(j,f/meta['fps'],f)
    a=FrameCheckpoint(old,meta,states)
    b=FrameCheckpoint(target,new,states)
    with Image.open(a.path(0)) as im, Image.open(smoke/first['path']) as sample:
        if im.mode!='RGBA' or sample.mode!='RGBA' or im.tobytes()!=sample.tobytes():
            raise ValueError('independently rerendered reference RGBA differs')
        decoded=hashlib.sha256(im.tobytes()).hexdigest()
    for f,row in a.records.items():
        if f not in b.records:
            os.link(a.path(f),b.path(f))
            b.add(dict(row,reused_job_sha256=a.job_hash))
    atomic_json(target/'codec_reuse.json',dict(old_job_sha256=a.job_hash,new_job_sha256=b.job_hash,
                old_png_sha256=a.records[0]['sha256'],new_png_sha256=first['sha256'],
                reference_rgba_sha256=decoded,compression_before=10,compression_after=65,
                reused=len(a.records),reencoded_reused=0))
    print('Verified and rebound',len(a.records),'unchanged original PNGs')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ('old','smoke','target','renderer'): parser.add_argument(name)
    a=parser.parse_args()
    reuse(a.old,a.smoke,a.target,a.renderer)
