"""Run the native source overlay compositor over the complete EP021 clock."""
import argparse
from contextlib import redirect_stdout
import gzip
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

from engine.lorenz import DT, verify
from engine.lorenz_graphics import LorenzGraphics
from engine.lorenz_timeline import DURATION, SHOTS, frame_state


def preflight(trajectory, out, width, fps):
    if width not in (1080,2160) or fps not in (30,60):
        raise ValueError('expected 1080 or 2160 native portrait, at 30 or 60 fps')
    out=Path(out)
    paths,dist,_=verify()
    with np.load(trajectory,allow_pickle=False) as candidate:
        if not (np.array_equal(paths,candidate['paths']) and np.array_equal(dist,candidate['distance'])
                and np.array_equal(np.arange(len(paths))*DT,candidate['t'])):
            raise ValueError('trajectory does not match the verified model')
    graphics=LorenzGraphics(width,out,dist,'manim','fade',fps)
    blank=np.zeros((width*16//9,width,4),np.uint8)
    totals={}
    safe=None
    path=out/'overlay-trace.jsonl.gz'
    pending=path.with_suffix('.pending')
    # Preserve a per-frame record without retaining 4K pixels or JSON rows in memory.
    with pending.open('wb') as raw, gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as trace:
        for f in range(DURATION*fps):
            shot,_,sample=frame_state(f,fps,DT,len(dist))
            graphics.compose(blank,shot,sample,f)
            layout=graphics.last_layout
            safe=layout['safe_xyxy']
            for name,box in layout['ink_xyxy'].items():
                old=totals.get(name,box)
                totals[name]=[min(old[0],box[0]),min(old[1],box[1]),max(old[2],box[2]),max(old[3],box[3])]
            row=dict(frame=f,shot=shot,sample=sample,formula_id=f'F{SHOTS[shot][4]+1:02}',**layout)
            trace.write((json.dumps(row,separators=(',',':'))+'\n').encode())
    pending.replace(path)
    with path.open('rb') as source:
        trace_sha=hashlib.file_digest(source,'sha256').hexdigest()
    return dict(status='PASS_SOURCE_OVERLAY_ONLY',width=width,height=blank.shape[0],fps=fps,frames=DURATION*fps,
                safe_xyxy=safe,element_union_xyxy=totals,trace_sha256=trace_sha,
                formulas=graphics.formulas,scope='Actual source text and formula masks; no geometry, codec or physical display.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--trajectory',required=True)
    parser.add_argument('--out',required=True)
    parser.add_argument('--width',type=int,default=1080)
    parser.add_argument('--fps',type=int,default=60)
    args=parser.parse_args()
    with redirect_stdout(sys.stderr):
        result=preflight(args.trajectory,args.out,args.width,args.fps)
    print(json.dumps(result,indent=2))
