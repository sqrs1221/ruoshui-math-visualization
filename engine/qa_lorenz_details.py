"""Verify small fraction strokes and the crossing label in decoded EP021 footage."""
import argparse
import json
from pathlib import Path
import subprocess
import wave

import numpy as np
from PIL import Image
from scipy.signal import correlate

from engine.frame_checkpoint import digest
from engine.join_preview import check_video
from engine.lorenz import DT, PARAMS
from engine.lorenz_formula_timeline import FORMULA_FADE_SECONDS
from engine.lorenz_score import RATE, cue_frame
from engine.qa_seams import pcm
from engine.lorenz_timeline import SHOTS, frame_state


def decoded_roi(video, box, first, count):
    x0,y0,x1,y1=box
    w,h=x1-x0,y1-y0
    if first<0 or count<1 or min(w,h)<1:
        raise ValueError('invalid decode region')
    filters=(f'trim=start_frame={first}:end_frame={first+count},format=rgb24,'
             f'crop={w}:{h}:{x0}:{y0}:exact=1')
    cmd=['ffmpeg','-v','error','-xerror','-threads','2','-i',str(video),'-filter_threads','1',
         '-an','-vf',filters,'-fps_mode','passthrough','-pix_fmt','rgb24','-threads','1','-f','rawvideo','-']
    decoded=0
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        while data:=proc.stdout.read(w*h*3):
            if len(data)!=w*h*3:
                raise ValueError('partial RGB frame in detail region')
            yield np.frombuffer(data,np.uint8).reshape(h,w,3)
            decoded+=1
        if proc.wait() or decoded!=count:
            raise ValueError(f'detail decode yielded {decoded}, expected {count}')


def fraction_reference(ink):
    """Isolate the numerator, bar and denominator of EP021 F02's rightmost fraction."""
    h,w=ink.shape
    local=ink[:,int(.94*w):]
    ys=np.flatnonzero(local.any(axis=1))
    groups=np.split(ys,np.where(np.diff(ys)>1)[0]+1)
    if len(groups)!=3 or any(not len(part) for part in groups):
        raise ValueError('required three nonempty separate fraction groups in F02')
    top,bar,bottom=groups
    if not (top[-1]<.4*h and .4*h<bar[0]<=bar[-1]<.6*h and bottom[0]>.6*h
            and len(bar)<=.08*h and local[bar,:].sum(axis=1).max()>=.035*w):
        raise ValueError('fraction reference lacks a distinct thin horizontal rule')
    regions={}
    for name,part in zip(('numerator','rule','denominator'),groups):
        yy=np.zeros(h,bool); yy[part]=True
        mask=np.zeros((h,w),bool); mask[:,int(.94*w):]=local & yy[:,None]
        regions[name]=mask
    return regions


def fraction_cover(mask,parts):
    values={k:np.count_nonzero(mask & src)/np.count_nonzero(src) for k,src in parts.items()}
    if min(values.values())<.90:
        raise ValueError(f'fraction stroke loss in decoded frame: {values}')
    return values


def verify_cue_coverage(counts, expected):
    if not 0<expected<len(counts) or max(counts[:expected])>12 or min(counts[expected:])<100:
        raise ValueError('decoded gold crossing label missing, too early, or does not persist')


def match_cue_waveform(source, decoded, global_sample, local_sample):
    """Compare the actual AAC waveform with the original PCM across the drum transient."""
    left,right,search=1920,3840,960
    if (global_sample<left or global_sample+right>len(source) or local_sample<left+search
            or local_sample+right+search>len(decoded)):
        raise ValueError('not enough sound around the crossing cue')
    a=np.asarray(source[global_sample-left:global_sample+right],np.float64).mean(axis=1)
    b=np.asarray(decoded[local_sample-left-search:local_sample+right+search],np.float64).mean(axis=1)
    a-=a.mean()
    dot=correlate(b,a,mode='valid',method='fft')
    n=len(a)
    cs=np.r_[0.,np.cumsum(b)]; cs2=np.r_[0.,np.cumsum(b*b)]
    power=(cs2[n:]-cs2[:-n])-(cs[n:]-cs[:-n])**2/n
    corr=dot/np.maximum(np.linalg.norm(a)*np.sqrt(np.maximum(power,0)),1e-12)
    best=int(np.argmax(corr))
    lag=best-search
    if corr[best]<.95 or abs(lag)>48:
        raise ValueError(f'decoded score waveform is mismatched or late: lag={lag}, r={corr[best]:.4f}')
    return dict(lag_samples=lag,lag_ms=1000*lag/RATE,correlation=float(corr[best]),
                search_radius_samples=search,maximum_allowed_abs_lag_samples=48)


def audit(video, receipt_path, detail, distance=None):
    receipt_path=Path(receipt_path)
    r=json.loads(receipt_path.read_text())
    w,h,fps,count=(r[k] for k in ('width','height','fps','frames'))
    rows=r['frame_records']
    first=rows[0]['frame']
    if (w,h,fps)!=(1080,1920,60) or len(rows)!=count or digest(Path(video))!=r['sha256']:
        raise ValueError('expected receipt-bound native 1080p60 video')
    if [row['frame'] for row in rows]!=list(range(first,first+count)):
        raise ValueError('receipt frames are not consecutive')
    check_video(video,w,fps,count)
    base=dict(width=w,height=h,fps=fps,clip_global_frames=[first,first+count])
    if detail=='beta':
        start=SHOTS[2][0]*fps
        stable=start+round(FORMULA_FADE_SECONDS*fps)
        end=min(first+count,SHOTS[3][0]*fps)
        if not first<=start<stable<end or end-stable<2*fps:
            raise ValueError('missing F02 and two seconds of its fully opaque interval')
        f=r['formulas'][1]
        if PARAMS!=(10.,28.,8/3) or f['tex']!=r'\sigma=10,\quad\rho=28,\quad\beta=\frac83':
            raise ValueError('unexpected F02 mathematical source')
        path=receipt_path.parent/'F02-manim.png'
        if digest(path)!=f['manim_png_sha256']:
            raise ValueError('wrong archived formula raster')
        width,height=f['display_size']
        x=476-width//2; y=400
        box=(x,y,x+width,y+height)
        if any(row['overlay_ink']['ink_xyxy']['formula']!=list(box)
               for row in rows[stable-first:end-first]):
            raise ValueError('stable F02 report does not match the audited formula location')
        with Image.open(path) as image:
            ink=np.asarray(image.resize((width,height),Image.Resampling.LANCZOS).getchannel('A'))>=155
        regions=fraction_reference(ink)
        minimum={k:1. for k in regions}
        for rgb in decoded_roi(video,box,stable-first,end-stable):
            for k,v in fraction_cover(rgb.max(axis=2)>145,regions).items():
                minimum[k]=min(v,minimum[k])
        return dict(base,status='PASS_DECODED_BETA_FRACTION',formula='F02',stable_global_frames=[stable,end],
                    fraction_coverage_min=minimum,ink_reference_pixels={k:int(m.sum()) for k,m in regions.items()},roi=box)
    if detail!='crossing' or distance is None:
        raise ValueError('crossing audit needs the numerical distance trajectory')
    cue=cue_frame(distance)
    if not first<cue<first+count<=cue+2*fps:
        raise ValueError('crossing clip must span the cue within its two-second hold')
    local=cue-first
    # Pixels inside the highlighted note, not the chart cursor or scene material.
    box=rows[local]['overlay_ink']['ink_xyxy']['note']
    counts=[]
    for rgb in decoded_roi(video,box,0,count):
        red,green,blue=np.moveaxis(rgb.astype(np.int16),-1,0)
        counts.append(int(np.count_nonzero((red>156)&(red-green>18)&(green-blue>23))))
    verify_cue_coverage(counts,local)
    model_indices=[frame_state(i,fps,DT,len(distance))[2] for i in (cue-1,cue)]
    prior,current=map(float,distance[model_indices])
    if not prior<=1<current:
        raise ValueError('render samples do not bracket the strict numerical crossing')
    wavefile=receipt_path.parent/'score.wav'
    if digest(wavefile)!=r['render_identity']['score_sha256']:
        raise ValueError('crossing source PCM does not match the composite')
    with wave.open(str(wavefile),'rb') as original:
        if (original.getframerate(),original.getnchannels(),original.getsampwidth())!=(RATE,2,2):
            raise ValueError('expected 48-kHz signed 16-bit stereo source PCM')
        source=np.frombuffer(original.readframes(original.getnframes()),'<i2').reshape(-1,2)
    waveform=match_cue_waveform(source,pcm(video,2),cue*800,local*800)
    return dict(base,status='PASS_DECODED_CROSSING_LABEL',global_frame=cue,local_frame=local,
                decoded_waveform=waveform,
                global_pcm_sample=cue*800,local_pcm_sample=local*800,
                model_indices=model_indices,model_distances=[prior,current],
                max_gold_pixels_before=max(counts[:local]),min_gold_pixels_after=min(counts[local:]),roi=box)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('video')
    p.add_argument('--receipt',required=True)
    p.add_argument('--detail',required=True,choices=['beta','crossing'])
    p.add_argument('--trajectory',help='verified NPZ required by the crossing detail')
    a=p.parse_args()
    dist=None
    if a.trajectory:
        receipt=json.loads(Path(a.receipt).read_text())
        if digest(Path(a.trajectory))!=receipt['trajectory_sha256']:
            p.error('trajectory differs from the native clip receipt')
        with np.load(a.trajectory,allow_pickle=False) as data:
            dist=data['distance']
    print(json.dumps(audit(a.video,a.receipt,a.detail,dist),indent=2))
