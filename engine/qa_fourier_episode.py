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
    if (n!=1024 or len(fitted)!=n-1 or len(recorded)!=n-1 or set(recorded)!=(set(range(-n//2,n//2))-{0}) or not np.isfinite([dc,*outline,*fitted]).all()):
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


def source_formulas(receipt, r):
    sources=Path('episodes/EP050/formulas.tex').read_text().splitlines()
    if len(sources)!=4 or [f['tex'] for f in r['formulas']]!=sources:
        raise ValueError('four formula sources do not match canonical episode TeX')
    for i,formula in enumerate(r['formulas'],1):
        w,h=formula['display_size']
        with Image.open(receipt.parent/f'F{i:02d}-manim.png') as im:
            if w>im.width or h>im.height or w>.95*(.8-.08)*r['width']:
                raise ValueError(f'formula F{i:02d} enlarged beyond its source or safe width')
        for ext,key in [('.pdf','pdf_sha256'),('.png','png_sha256'),('-manim.svg','svg_sha256'),('-manim.png','manim_sha256')]:
            if digest(receipt.parent/f'F{i:02d}{ext}')!=formula[key]:
                raise ValueError(f'formula asset mismatch: F{i:02d}{ext}')
    return [f['pdf_sha256'] for f in r['formulas']]


def frame_geometry(base, r):
    """Reconstruct 2,700 independent painter positions and verify native-pixel projection."""
    track=base/'frame_geometry.npz'
    with np.load(base/'coefficients.npz',allow_pickle=False) as src:
        dc=complex(src['center']); k=src['frequencies']; coeff=src['coefficients']
    cuts=[0,180,480,840,1320,2220,2520,2700]; terms=[64,1,5,20,64,64,64]
    frame=np.arange(FRAMES)
    scene=np.searchsorted(cuts[1:],frame,side='right')
    tips=np.empty(FRAMES,np.complex128)
    for j,(a,b,m) in enumerate(zip(cuts,cuts[1:],terms)):
        # Inclusive endpoint in every shot; direct signed sin/cos sum, independent of scene-chain accumulation.
        phase=np.arange(b-a)/(b-a-1); angle=(2*np.pi*phase[:,None])*k[None,:m]
        tips[a:b]=dc+((np.cos(angle)+1j*np.sin(angle))*coeff[None,:m]).sum(axis=1)
    if digest(track)!=r['frame_geometry_sha256']: raise ValueError('changed frame telemetry')
    with np.load(track,allow_pickle=False) as stored:
        np.testing.assert_array_equal(stored['frame'],frame)
        np.testing.assert_array_equal(stored['shot'],scene)
        tip_error=float(np.max(np.abs(stored['tip_complex']-tips)))
        if not np.isfinite(tip_error) or tip_error>1e-12: raise ValueError('drawing pen misses the computed endpoint')
        xy=stored['tip_xy']; bead=stored['bead_center_xy']; box=stored['alpha_bbox']; tilt=stored['tilt']
    if xy.shape!=(FRAMES,2) or bead.shape!=xy.shape or box.shape!=(FRAMES,4) or tilt.shape!=(FRAMES,):
        raise ValueError('missing native source geometry')
    w,h=r['width'],r['height']
    if not np.all(np.isfinite(xy)) or not np.all((box[:,0]>=.08*w)&(box[:,2]<=.8*w)&
            (box[:,1]>=.305*h)&(box[:,3]<=.67*h)&(box[:,0]<box[:,2])&(box[:,1]<box[:,3])):
        raise ValueError('native source geometry outside design bounds')
    if not np.all((box[:,:2]<=bead)&(bead<box[:,2:])):
        raise ValueError('projected pen outside native alpha box')
    # Same interval and inclusive endpoint contract as the storyboard, independently recovered above.
    np.testing.assert_allclose(tilt,.14+.085*np.sin(2*np.pi*frame/2700),rtol=0,atol=5e-15)
    midx,midy=map(float,r['camera_xy']); scale=float(r['camera_scale'])
    if not np.isfinite([midx,midy,scale]).all() or scale<=0: raise ValueError('invalid portrait camera')
    gain=h/(2*scale)
    projected=np.column_stack((.44*w+(tips.real-midx)*gain,
             .5*h-((tips.imag-midy)*np.cos(tilt)+.02*np.sin(tilt))*gain))
    pixel_error=float(np.max(np.abs(projected-xy)))
    if pixel_error>1e-7 or np.max(np.abs(projected-bead))>.500001:
        raise ValueError(f'camera projection does not recover the measured VTK pen position: {pixel_error}')
    l,t,rgt,b=r['native_viewport_xyxy']
    margin=int(np.min(np.column_stack((box[:,0]-l,box[:,1]-t,rgt-box[:,2],b-box[:,3]))))
    if margin<=0: raise ValueError('geometry clipped by native-pitch subfrustum')
    return dict(checked_frames=FRAMES,tip_complex_max_error=tip_error,projection_max_error_px=pixel_error,
                min_viewport_margin_px=margin,
                sha256=digest(track),source_bounds_safe=True,shot_frames=cuts)


def residual_pixels(images, source, box, r):
    """At the cut, seek the 12 longest amplified arrows at their predicted positions.

    Recompute those probes from the samples, independently of the screen marks.
    Use the last 15% of each arrow, not its almost coincident base on the outline.
    """
    with np.load(source,allow_pickle=False) as a:
        z=a['outline']; c=a['coefficients']; dc=a['center']; k=a['frequencies']
    sel=np.arange(0,1024,16)
    q=dc+np.exp(2j*np.pi*sel[:,None]*k[None,:64]/1024)@c[:64]
    delta=32*(z[sel]-q); ids=np.argsort(-np.abs(delta))[:12]
    points=q[ids]+.85*delta[ids]
    w,h=r['width'],r['height']; gain=h/(2*r['camera_scale']); x,y=r['camera_xy']
    counts=[]
    for f,img in zip(range(REVEAL-2,REVEAL+2),images):
        tilt=.14+.085*np.sin(2*np.pi*f/FRAMES)
        xx=np.rint(.44*w+(points.real-x)*gain).astype(int)-box[0]
        yy=np.rint(.5*h-(points.imag-y)*np.cos(tilt)*gain).astype(int)-box[1]
        ink=[]
        for px,py in zip(xx,yy):
            roi=img[py-2:py+3,px-2:px+3]
            if roi.shape!=(5,5,3): raise ValueError('predicted error vector clipped')
            a,b,c=roi.astype(np.int16).transpose(2,0,1)
            ink.append(int(np.count_nonzero((a>120)&(a-c>60)&(a-b>15))))
        counts.append(ink)
    visible=np.count_nonzero(np.array(counts)>=4,axis=1)
    if max(visible[:2])>2 or min(visible[2:])<10:
        raise ValueError(f'expected 32x discrepancies did not appear at the 37s reveal: {visible}')
    return dict(sample_indices=sel[ids].tolist(),magnification=32,placement_fraction=.85,
                frame_interval=[REVEAL-2,REVEAL+2],gold_core_pixel_counts=counts,
                visible_counts=visible.tolist(),scope='12 largest of the 64 strided sample discrepancies')


def mobile_pen(out, track):
    """Look for decoded warm-gold pen pigment at the predicted native coordinates."""
    with np.load(track,allow_pickle=False) as data:
        centers=data['bead_center_xy']
    counts=[]
    for f in SAMPLES:
        x,y=np.floor(centers[f]/6).astype(int)
        with Image.open(out/f'decoded_mobile_{f:04d}.png') as im:
            im=np.asarray(im.convert('RGB'),dtype=np.int16)
        a,b,c=im[y-2:y+3,x-2:x+3].transpose(2,0,1)
        counts.append(int(np.count_nonzero((a>90)&(a-c>40)&(a-b>15))))
    if min(counts)<4:
        raise ValueError(f'missing native projected pen in mobile-size snapshots: {counts}')
    return dict(frames=SAMPLES,warm_pixels_in_5x5=counts,min_warm_pixels=min(counts))


def audit(video, receipt, score, out):
    r=json.loads(receipt.read_text())
    width=r['width']; height=r['height']
    if width not in (1080,2160) or (height,r['fps'],r['frames']) != (width*16//9,FPS,FRAMES):
        raise ValueError('render receipt is not native full EP050')
    if digest(video)!=r['sha256'] or r.get('formula_backend')!='manim':
        raise ValueError('video identity or formula backend does not match receipt')
    source=receipt.parent/'coefficients.npz'
    pinned=json.loads(Path('episodes/EP050/manifest.json').read_text())['native_full_m255']['audio']['original_pcm_sha256']
    if digest(source)!=r['coefficients_sha256'] or digest(score)!=pinned:
        raise ValueError('coefficient package or the original 144 BPM score identity differs')
    formulas=source_formulas(receipt,r)
    math_receipt=direct_math(source)
    if r['residual_gain']!=32 or r['residual_indices']!=list(range(0,1024,16)):
        raise ValueError('residual magnification or selected sample set differs')
    np.testing.assert_allclose(r['math']['rms_errors'],[v['rms'] for v in math_receipt['cutoffs']],atol=5e-14,rtol=0)
    geometry=frame_geometry(receipt.parent,r) if width==2160 else None
    check_video(video,width,FPS,FRAMES)
    sound=check_audio(video,45*RATE)
    out.mkdir(parents=True,exist_ok=True)
    mobile=mobile_frames(video,out)
    pigment=mobile_pen(out,receipt.parent/'frame_geometry.npz') if width==2160 else None
    levels=loudness(video)
    if not -16<=levels['lufs_i']<=-14 or levels['dbtp']>-1:
        raise ValueError(f'decoded delivery violates loudness/peak gate: {levels}')
    sample=REVEAL*RATE//FPS
    stereo=pcm(video,2)
    proxy=proxy_pcm(video)
    with wave.open(str(score),'rb') as w:
        if (w.getframerate(),w.getnchannels(),w.getsampwidth(),w.getnframes())!=(RATE,2,2,45*RATE):
            raise ValueError('incorrect original score PCM format')
        score_pcm=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)
    factor=width//1080
    reveal_box=tuple(factor*x for x in (90,575,862,1295))
    left=[im.astype(np.int16) for im in decoded_roi(video,reveal_box,REVEAL-2,4)]
    residual=residual_pixels(left,source,reveal_box,r) if width==2160 else None
    change=[float(np.abs(b-a).mean()) for a,b in zip(left,left[1:])]
    before_at_after=tuple(change)
    if change[1]<=max(.25,2*max(change[0],change[2])):
        raise ValueError(f'comparison appearance is not verified at the original score cue: {change}')
    sharp,mono=measure_cue(stereo,sample),measure_cue(proxy,sample)
    if min(sharp['increase_db'],mono['increase_db'])<6:
        raise ValueError(f'sound cue did not survive encoding: {sharp} / {mono}')
    cover=next(decoded_roi(video,(0,0,width,height),0,1))
    Image.fromarray(cover).save(out/'cover.png')
    return dict(status=f'PASS_FULL_{width}_DECODE',sha256=digest(video),score_sha256=digest(score),
                independent_math=math_receipt,formula_pdfs=formulas,source_geometry=geometry,
                decoded_residual_vectors=residual,decoded_pen_samples=pigment,
                video={'width':width,'height':height,'fps':60,'frames':2700,'exact_pts_grid':True},
                audio=sound,levels=levels, mobile_proxy=mobile, reveal_frame=REVEAL,
                reveal_pcm_sample=sample,compare_cut_rgb_mae=before_at_after,
                stereo_reveal=sharp, band_limited_mono_reveal=mono,
                waveform_alignment=match_cue_waveform(score_pcm,stereo,sample,sample),
                outro=measure_outro(stereo,44*RATE),physical_phone='NOT_RUN',
                formal_master='NOT_RUN',art_review='NOT_RUN',
                scope='Native coded dimensions and decoded mobile-size/band-limited proxies, not physical playback, final master archival or an artistic score.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for x in ('video','receipt','score','out'):
        p.add_argument('--'+x,type=Path,required=True)
    a=p.parse_args()
    result=audit(a.video,a.receipt,a.score,a.out)
    payload=json.dumps(result,indent=2)+'\n'
    (a.out/'acceptance.json').write_text(payload)
    print(payload)
