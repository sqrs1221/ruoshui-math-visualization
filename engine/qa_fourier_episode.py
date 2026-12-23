"""Audit EP050's decoded native delivery, without conflating it with device QA."""
import argparse
import cmath
import math
import json
from pathlib import Path
import wave

import numpy as np
from PIL import Image
from engine.qa_portrait import portrait_frames

from engine.frame_checkpoint import digest
from engine.join_preview import check_audio, check_video
from engine.lorenz_score import RATE, loudness
from engine.qa_lorenz_details import decoded_roi, match_cue_waveform
from engine.qa_lorenz_score import measure_cue, measure_outro, proxy_pcm
from engine.qa_seams import pcm

FPS, FRAMES, REVEAL = 60, 2700, 2220
HOLDS = [(0, 180, "F03"), (204, 480, "F01"), (504, 840, "F02"),
         (864, 2220, "F03"), (2244, 2700, "F04")]
SAMPLES = [0, 178, 180, 240, 477, 480, 545, 837, 840, 906, 1318, 1320,
           1550, 1820, 2218, 2220, 2290, 2518, 2520, 2640, 2699]


def mobile_frames(video, out):
    return portrait_frames(video,out,frame_count=FRAMES,fps=FPS,holds=HOLDS,samples=SAMPLES,
                           chosen=[0,240,545,906,1550,1820,2290,2640,2699],formula_roi=(28,128,289,193))


def direct_math(samples):
    """Independent O(N²) standard-library DFT, not numpy.fft or the story model."""
    with np.load(samples,allow_pickle=False) as data:
        outline=[complex(z) for z in data['outline']]
        fitted=[complex(z) for z in data['coefficients']]
        recorded=[int(k) for k in data['frequencies']]
        dc=complex(data['center'])
    n=len(outline)
    if n!=1024 or len(fitted)!=n-1 or len(recorded)!=n-1:
        raise ValueError('missing original sampled contour or DFT arrays')
    roots=[cmath.exp(-2j*math.pi*j/n) for j in range(n)]
    def csum(values):
        terms=list(values)
        return complex(math.fsum(x.real for x in terms),math.fsum(x.imag for x in terms))
    c={k:csum(z*roots[k*j%n] for j,z in enumerate(outline))/n
       for k in range(-n//2,n//2)}
    order=sorted((k for k in c if k),key=lambda k:abs(c[k]),reverse=True)
    if order[:64]!=recorded[:64]:
        raise ValueError('the first 64 chosen frequencies do not match independent amplitude ranking')
    coefficient_error=max(abs(dc-c[0]),max(abs(a-c[k]) for a,k in zip(fitted,recorded)))
    inversion=max(abs(z-csum(a*roots[-k*j%n] for k,a in c.items()))
                  for j,z in enumerate(outline))
    if max(coefficient_error,inversion)>1e-12:
        raise ValueError('independent DFT coefficients or full inverse do not match')
    rows=[]; previous=None
    for m in (1,5,20,64):
        errors=[abs(z-c[0]-csum(c[k]*roots[-k*j%n] for k in order[:m]))
                for j,z in enumerate(outline)]
        rms=math.sqrt(math.fsum(x*x for x in errors)/n)
        tail=math.sqrt(math.fsum(abs(c[k])**2 for k in order[m:]))
        if abs(rms-tail)>1e-12 or (previous is not None and rms>rows[-1]['rms']):
            raise ValueError('sample RMS fails independent omitted-energy identity')
        rows.append({'terms':m,'rms':rms,'discarded_energy_root':tail,'maximum_point_error':max(errors),
                    'points_worse_than_previous':None if previous is None else sum(x>y for x,y in zip(errors,previous))})
        previous=errors
    return {'method':'All 1024 independent direct complex sums; Python cmath and math.fsum; no FFT.',
            'coefficient_max_error':coefficient_error,'full_inverse_max_error':inversion,
            'cutoffs':rows,'scope':'Original sample grid only, not continuous-function convergence.'}


def audit(video, receipt, score, out):
    r=json.loads(receipt.read_text())
    if tuple(r[k] for k in ('width','height','fps','frames')) != (1080,1920,FPS,FRAMES):
        raise ValueError('render receipt is not native full EP050')
    if digest(video)!=r['sha256'] or r.get('formula_backend')!='manim':
        raise ValueError('video identity or formula backend does not match receipt')
    check_video(video,1080,FPS,FRAMES)
    sound=check_audio(video,45*RATE)
    out.mkdir(parents=True,exist_ok=True)
    mobile=mobile_frames(video,out)
    levels=loudness(video)
    if not -16<=levels['lufs_i']<=-14 or levels['dbtp']>-1:
        raise ValueError(f'decoded delivery violates loudness/peak gate: {levels}')
    sample=REVEAL*RATE//FPS
    stereo=pcm(video,2)
    proxy=proxy_pcm(video)
    with wave.open(str(score),'rb') as w:
        if (w.getframerate(),w.getnchannels(),w.getsampwidth(),w.getnframes())!=(RATE,2,2,45*RATE):
            raise ValueError('incorrect original score PCM format')
        source=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)
    left=[im.astype(np.int16) for im in decoded_roi(video,(90,575,862,1295),REVEAL-2,4)]
    change=[float(np.abs(b-a).mean()) for a,b in zip(left,left[1:])]
    before_at_after=tuple(change)
    if change[1]<=max(.25,2*max(change[0],change[2])):
        raise ValueError(f'comparison appearance is not verified at the original score cue: {change}')
    sharp,mono=measure_cue(stereo,sample),measure_cue(proxy,sample)
    if min(sharp['increase_db'],mono['increase_db'])<6:
        raise ValueError(f'sound cue did not survive encoding: {sharp} / {mono}')
    cover=next(decoded_roi(video,(0,0,1080,1920),0,1))
    Image.fromarray(cover).save(out/'cover.png')
    return dict(status='PASS_FULL_1080_DECODE',sha256=digest(video),score_sha256=digest(score),
                independent_math=direct_math(receipt.parent/'coefficients.npz'),
                video={'width':1080,'height':1920,'fps':60,'frames':2700,'exact_pts_grid':True},
                audio=sound,levels=levels, mobile_proxy=mobile, reveal_frame=REVEAL,
                reveal_pcm_sample=sample,compare_cut_rgb_mae=before_at_after,
                stereo_reveal=sharp, band_limited_mono_reveal=mono,
                waveform_alignment=match_cue_waveform(source,stereo,sample,sample),
                outro=measure_outro(stereo,44*RATE),physical_phone='NOT_RUN',
                scope='A decoded screen-size/mono-bandwidth proxy, not a phone, native 4K master, or artistic score.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for x in ('video','receipt','score','out'):
        p.add_argument('--'+x,type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(audit(a.video,a.receipt,a.score,a.out),indent=2))
