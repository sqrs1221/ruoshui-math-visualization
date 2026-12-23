"""Audit EP050's decoded native delivery, without conflating it with device QA."""
import argparse
import cmath
import math
import json
from pathlib import Path
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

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
    """Decode every native frame at 360px wide for the portrait layout proxy."""
    w, h = 360, 640
    command = ['ffmpeg', '-v', 'error', '-xerror', '-threads', '2', '-i', str(video),
               '-map','0:v:0','-an','-filter_threads','1','-vf','scale=360:640:flags=lanczos',
               '-fps_mode','passthrough','-pix_fmt','rgb24','-threads','1','-f','rawvideo','-']
    count, unsafe = 0, 0
    hold_ref, hold_results, snapshots, frames = {}, {}, {}, {}
    x0,x1,y0,y1 = 28,289,128,193
    with subprocess.Popen(command, stdout=subprocess.PIPE) as p:
        while b := p.stdout.read(w*h*3):
            if len(b) != w*h*3:
                raise ValueError('truncated mobile-size image')
            rgb = np.frombuffer(b, np.uint8).reshape(h,w,3)
            bright = rgb.max(2)>145
            unsafe += int(bright[:, :28].any() or bright[:, 289:].any()
                          or bright[:76].any() or bright[500:].any())
            roi = bright[y0:y1, x0:x1]
            for i,(a,z,f) in enumerate(HOLDS):
                if a <= count < z:
                    if i not in hold_ref:
                        if roi.sum() < 20:
                            raise ValueError(f'{f} has no readable contrast on hold frame {a}')
                        hold_ref[i]=roi.copy()
                        hold_results[i]=dict(id=f,first=a,stop=z,seconds=(z-a)/FPS,
                                             min_iou=1.,min_pixels=int(roi.sum()))
                    rec = hold_results[i]
                    ref = hold_ref[i]
                    rec['min_iou']=min(rec['min_iou'],float((roi&ref).sum()/(roi|ref).sum()))
                    rec['min_pixels']=min(rec['min_pixels'],int(roi.sum()))
                    break
            if count in SAMPLES:
                im=Image.fromarray(rgb)
                name=f'decoded_mobile_{count:04d}.png'
                im.save(out/name)
                snapshots[count]=name
                frames[count]=im
            count+=1
        if p.wait() or count != FRAMES:
            raise ValueError(f'expected {FRAMES} RGB frames, decoded {count}')
    if unsafe or len(hold_results)!=len(HOLDS) or min(r['min_iou'] for r in hold_results.values())<.93:
        raise ValueError(f'unsafe {unsafe} or unstable decoded formulas: {hold_results}')
    for old,new in zip(range(4),range(1,5)):
        a,b=hold_ref[old],hold_ref[new]
        if (a&b).sum()/(a|b).sum()>.85:
            raise ValueError('adjacent formula states did not visibly change')
    board=Image.new('RGB',(1072, 1180),(10,16,28))
    d=ImageDraw.Draw(board)
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',17)
    chosen=[0,240,545,906,1550,1820,2290,2640,2699]
    for i,j in enumerate(chosen):
        xx=16+355*(i%3); yy=10+390*(i//3)
        board.paste(frames[j].resize((200,356),Image.Resampling.LANCZOS),(xx+70,yy))
        d.text((xx+70, yy+358),f'{j/FPS:05.2f}s | frame {j}',font=font,fill='white')
    board.save(out/'mobile-contact.png')
    return {'checked_frames':count,'unsafe_frames':unsafe,'ink_threshold_max_rgb':145,
            'target': [360,640], 'formula_roi_xyxy': [x0,y0,x1,y1],
            'formula_holds':list(hold_results.values()),'snapshots':snapshots}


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
