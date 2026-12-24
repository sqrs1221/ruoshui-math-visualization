"""Independent end-to-end EP050 gates for the native Cycles edition (not formal handset acceptance)."""
import argparse
import hashlib
import json
import math
import subprocess
import wave
from functools import lru_cache
from fractions import Fraction
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from engine.color_pipeline import LUT
from engine.frame_checkpoint import atomic_json, digest
from engine.join_preview import check_audio, check_video
from engine.qa_fourier_episode import direct_math, source_formulas, residual_pixels, HOLDS
from engine.qa_lorenz_details import decoded_roi, match_cue_waveform
from engine.qa_lorenz_score import measure_cue, proxy_pcm
from engine.qa_lorenz_blender_release import geometry_match
from engine.lorenz_score import loudness
from engine.qa_mobile_playback import check, compare_frames
from engine.qa_portrait import portrait_frames
from engine.qa_seams import pcm

ROOT=Path(__file__).resolve().parents[1]
CUTS=(0,180,480,840,1320,2220,2520,2700)
TERMS=(64,1,5,20,64,64,64)
MARKERS=(42,240,545,906,1550,1820,2290,2640,2699)
ROI=(28,128,289,193)
# Rectangle exclusively occupied by the mathematical drawing, not the captions.
BOX=(84,585,867,1290)
THUMB=(28,195,289,430)
SIZE=(1080,1920)
N=2700
BPM_REFERENCE=ROOT/'episodes/EP050/manifest.json'
FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'


def independent_samples():
    """Independent periodic cubic solve at knots, then polygonal arc resampling.

    Independent of both scipy.interpolate.CubicSpline and engine.fourier.outline;
    only the original authored points and announced sampling rule are shared.
    """
    from engine.fourier import CONTROL
    v=np.asarray(CONTROL)@np.array([1,1j]); n=len(v)
    i=np.arange(n); a=np.zeros((n,n)); a[i,i]=4
    a[i,(i-1)%n]=1; a[i,(i+1)%n]=1
    m=np.linalg.solve(a,6*(np.roll(v,1)-2*v+np.roll(v,-1)))
    t=np.arange(32769)*n/32768; k=t.astype(int)%n; u=t-np.floor(t)
    b=(k+1)%n; one=1-u
    dense=one*v[k]+u*v[b]+((one**3-one)*m[k]+(u**3-u)*m[b])/6
    arc=np.r_[0.,np.cumsum(np.abs(np.diff(dense)))]
    s=np.arange(1024)*arc[-1]/1024
    q=np.searchsorted(arc,s,side='right')-1
    return dense[q]+(dense[q+1]-dense[q])*(s-arc[q])/(arc[q+1]-arc[q])


def sample_preflight(coefs):
    with np.load(coefs,allow_pickle=False) as a:
        actual=np.asarray(a['outline'])
    manual=independent_samples(); delta=float(np.max(np.abs(manual-actual)))
    if not np.isfinite(delta) or delta>3e-12: raise ValueError(f'wrong original outline: {delta}')
    result=direct_math(coefs)
    result['independent_periodic_spline_sample_max_error']=delta
    return result


def projections(z,h,tilt,mid,scale):
    xx=475.2+(np.real(z)-mid[0])*960/scale
    yy=960-((np.imag(z)-mid[1])*np.cos(tilt)+h*np.sin(tilt))*960/scale
    return np.stack([xx,yy],axis=-1)


def numerical_plates(geometry,coefs,receipt):
    """Check actual Blender coordinates, not merely the modelling function's endpoints."""
    rows=receipt['frames']
    if len(rows)!=N or [r['frame'] for r in rows]!=list(range(N)):raise ValueError('incomplete or disordered full geometry')
    with np.load(coefs,allow_pickle=False) as src:
        z,k,c,dc=src['outline'],src['frequencies'],src['coefficients'],src['center']
    sel=np.arange(0,1024,16); ph=sel[:,None]*k[:64]/1024
    m=dc+(np.cos(2*np.pi*ph)+1j*np.sin(2*np.pi*ph))@c[:64]
    expected=np.stack((m,m+32*(z[sel]-m)),axis=1)
    rfile=geometry/'residual_geometry.npz'
    if digest(rfile)!=receipt['residual_geometry_sha256']:raise ValueError('residual telemetry identity')
    with np.load(rfile,allow_pickle=False) as a:
        np.testing.assert_array_equal(a['indices'],sel)
        xyz=a['xyz']
    want=np.stack([expected.real,expected.imag,np.full_like(expected.real,.003)],axis=-1)
    if xyz.shape!=want.shape:raise ValueError('residual spline dimensions')
    np.testing.assert_allclose(xyz,want,atol=2e-7,rtol=0)
    expected_tips=[]; expected_pixels=[];maxima={'declared_tip':0.,'actual_tip':0.,'actual_trace_end':0.,'actual_arm_end':0.,'camera_pixel':0.}
    mid=receipt['camera_xy'];scale=receipt['camera_scale']
    if len(mid)!=2 or not np.isfinite([*mid,scale]).all() or scale<=0: raise ValueError('invalid camera')
    for j,(a,b,terms) in enumerate(zip(CUTS,CUTS[1:],TERMS)):
        ps=np.arange(b-a)/(b-a-1); ang=2*np.pi*ps[:,None]*k[:terms]
        tips=dc+(np.cos(ang)+1j*np.sin(ang))@c[:terms]
        tilt=.14+.085*np.sin(2*np.pi*np.arange(a,b)/N)
        xy=projections(tips,.02,tilt,mid,scale)
        for ix,r in enumerate(rows[a:b]):
            f=a+ix; tip=tips[ix]
            if (r['frame'],r['shot'],r['terms'],r['model_time'],r['sample'],r['path'])!=(f,j,terms,f/60,f,f'geometry_{f:04}.png'):
                raise ValueError(f'wrong frame / shot binding {f}')
            if not math.isclose(r['phase'],ps[ix],rel_tol=0,abs_tol=1e-14) or not math.isclose(r['tilt'],tilt[ix],rel_tol=0,abs_tol=1e-14):
                raise ValueError('wrong time/tilt')
            end=tip if j in (1,2,3,4) else tips[-1]
            checks=[('declared_tip',r['tip_complex'],[tip.real,tip.imag],1e-12),
                    ('actual_tip',r['mesh_tip_world'],[tip.real,tip.imag,.02],2e-7),
                    ('actual_trace_end',r['trace_end_xyz'],[end.real,end.imag,.001],2e-7),
                    ('camera_pixel',r['tip_xy'],xy[ix],.001)]
            if j<5: checks.append(('actual_arm_end',r['arm_end_xyz'],[tip.real,tip.imag,.0008],2e-7))
            elif r['arm_end_xyz'] is not None:raise ValueError('hidden chain reported as drawn')
            for label,actual,wanted,limit in checks:
                actual=np.array(actual); wanted=np.array(wanted)
                if actual.shape!=wanted.shape:raise ValueError('missing coordinate: '+label)
                err=float(np.max(abs(actual-wanted)))
                if not np.isfinite(err) or err>limit:raise ValueError(f'{label} at {f} differs: {err}')
                maxima[label]=max(maxima[label],err)
        expected_tips.extend(tips);expected_pixels.extend(xy)
    return dict(frames=N,cut_frames=list(CUTS),rms_model_terms=list(TERMS),geometry_errors=maxima,
                residual_world_max_error=float(np.max(abs(xyz-want))),residual_segments=len(sel)),np.asarray(expected_pixels)


def trace_probe(plate,f,model,camera):
    """Look for the trajectory itself, including the *absence* of not-yet-drawn ink."""
    from scipy.spatial import cKDTree
    dc,k,c=model; mid,scale=camera
    j=int(np.searchsorted(CUTS,f,side='right'))-1
    a,b=CUTS[j:j+2]; phase=(f-a)/(b-a-1); m=TERMS[j]
    angles=2*np.pi*np.arange(1025)[:,None]*k[None,:m]/1024
    curve=dc+(np.cos(angles)+1j*np.sin(angles))@c[:m]
    tilt=.14+.085*math.sin(2*np.pi*f/2700)
    xy=projections(curve,.001,tilt,mid,scale)
    tip=dc+np.sum(c[:m]*np.exp(2j*np.pi*k[:m]*phase))
    tip_px=projections(tip,.02,tilt,mid,scale)
    n=int(np.floor(phase*1024))+1 if j in (1,2,3,4) else 1025
    roi=np.asarray(plate.crop(BOX)).astype('int16'); r,g,bl,al=roi.transpose(2,0,1)
    mint=(al>72)&(g>155)&(g-r>35)&(g-bl>8)
    def hits(q):
        u=np.rint(q).astype(int)
        return sum(mint[y-BOX[1]-2:y-BOX[1]+3,x-BOX[0]-2:x-BOX[0]+3].any() for x,y in u)
    # The mesh tip itself obscures a small neighbourhood of genuine linework.
    past=xy[:n:4];past=past[np.linalg.norm(past-tip_px,axis=1)>13.]
    if len(past)<5:raise ValueError('choose a later sample to inspect the growing trace')
    yes=int(hits(past))
    if yes/len(past)<.90:raise ValueError(f'computed trace not actually drawn at {f}: {yes}/{len(past)}')
    future=xy[n::4]
    if len(future):
        # Exclude overlapping past path, near-tip pixels and the prospective final partial chord.
        dist,_=cKDTree(np.vstack((xy[:n],tip_px))).query(future)
        future=future[dist>14]
    no=int(hits(future))
    if no>max(1,len(future)*.05):raise ValueError(f'future trace appears too early at {f}: {no}/{len(future)}')
    return dict(frame=f,past_points=len(past),past_hits=yes,untraced_points=len(future),premature_hits=no)


@lru_cache(maxsize=1)
def bg(box=BOX):
    l,t,r,b=box; yy,xx=np.ogrid[t:b,l:r]
    a=np.exp(-(((xx-420)/436)**2+((yy-916)/556)**2))
    w=np.exp(-(((xx-768)/250)**2+((yy-1048)/500)**2))
    return Image.fromarray(np.stack([6+11*a+8*w,12+20*a+2*w,23+27*a],axis=-1).astype('uint8')).convert('RGBA')


def native_comparison(geometry,rows,model=None,camera=None,positions=None):
    stats={'frames':0,'min_correlation':1.,'max_ink_mae':0.,'sampled_traces':[],'min_projected_pen_pixels':None}
    def inspect(f,rgb):
        row=rows[f]; path=geometry/row['path']
        if positions is not None:
            x,y=np.rint(positions[f]/3).astype(int)
            patch=rgb[y-2:y+3,x-2:x+3]
            if patch.shape!=(5,5,3):raise ValueError('computed point falls off canvas')
            rr,gg,bb=patch.astype(int).transpose(2,0,1)
            hits=int(((rr>95)&(rr-bb>40)&(rr-gg>14)).sum())
            if hits<4:raise ValueError(f'no decoded pen pigment at expected point {f}: {hits}')
            old=stats['min_projected_pen_pixels'];stats['min_projected_pen_pixels']=hits if old is None else min(hits,old)
        if row['sha256']!=digest(path):raise ValueError(f'changed native geometry {f}')
        with Image.open(path) as image:
            if image.size!=SIZE or image.mode!='RGBA' or image.format!='PNG':raise ValueError('wrong plate format')
            if f in MARKERS and model is not None:stats['sampled_traces'].append(trace_probe(image,f,model,camera))
            crop=image.crop(BOX)
        ref=np.asarray(Image.alpha_composite(bg(),crop).convert('RGB'))
        small=np.asarray(Image.fromarray(LUT[ref]).resize((261,235),Image.Resampling.LANCZOS))
        try: corr,err=geometry_match(small,rgb[195:430,28:289])
        except ValueError as ex: raise ValueError(f'changed composited drawing at {f}: {ex}') from ex
        stats['frames']+=1;stats['min_correlation']=min(corr,stats['min_correlation'])
        stats['max_ink_mae']=max(err,stats['max_ink_mae'])
    return inspect,stats


def radical_bar(source,raw):
    """The long radical rule can be antialiased two-toned. Test its local contrast
    independently of the bright-pixel formula ID; use fixed native TeX geometry
    to select the interior columns, without searching the decoded image for a rule."""
    is_ink=source.max(2)>90
    y=int(np.argmax(is_ink.sum(1)))
    x=np.flatnonzero(is_ink[y])
    if len(x)<120 or not np.all(np.diff(x)==1) or y<1 or y+4>=len(raw):
        raise ValueError('expected continuous long F04 radical rule from TeX')
    x=x[2:-2]
    a=raw.astype(float)/255
    linear=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
    lum=linear@np.array([.2126,.7152,.0722])
    ink=lum[y-1:y+2,x].max(0); back=lum[y+3:y+5,x].min(0)
    contrast=(ink+.05)/(back+.05); ratio=float(np.mean(contrast>=4.5))
    if ratio<.95:raise ValueError(f'missing or weak F04 radical rule: {ratio:.3f} of columns at 4.5:1')
    return dict(columns=len(x),readable_fraction=ratio,minimum_contrast=float(contrast.min()),
                scope='Local sRGB display-code contrast estimate in the 360 px reference, not calibrated device luminance.')


def formula_ink(film,rows,out):
    refs=[]; matches=[]
    for i,row in enumerate(rows,1):
        w,h=row['display_size']
        # Alpha is coverage, not brightness. Use the original foreground colour,
        # background, placement and transfer function, then apply the *same* 145
        # decoded RGB threshold on both sides, not an unrelated alpha threshold.
        native_box=tuple(v*3 for v in ROI)
        plate=bg(native_box).copy()
        with Image.open(film/f'F{i:02}-manim.png') as im:
            ink=im.resize((w,h),Image.Resampling.LANCZOS)
        plate.alpha_composite(ink,(round(476-w/2)-native_box[0],390-native_box[1]))
        rgb=LUT[np.asarray(plate.convert('RGB'))]
        small=np.asarray(Image.fromarray(rgb).resize((ROI[2]-ROI[0],ROI[3]-ROI[1]),Image.Resampling.LANCZOS))
        refs.append(small.max(2)>145)
        if i==4:radical_source=small
        logs=(film/f'F{i:02}.log').read_text(errors='replace')
        if any(s in logs for s in ('Missing character','Overfull \\','Fatal error','Undefined control sequence')):
            raise ValueError('LaTeX log contains an unresolved production issue')
    for f,i in ((42,3),(240,1),(545,2),(906,3),(1550,3),(2290,4),(2699,4)):
        with Image.open(out/f'decoded_mobile_{f:04}.png') as im: pix=np.asarray(im.convert('RGB').crop(ROI)).max(2)>145
        sims=[float((m&pix).sum()/max(1,(m|pix).sum())) for m in refs]
        if np.argmax(sims)!=i-1 or sims[i-1]<.55:raise ValueError(f'wrong formula {i} at {f}: {sims}')
        row=dict(frame=f,formula=i,ious=sims)
        if i==4:
            with Image.open(out/f'decoded_mobile_{f:04}.png') as im:
                row['radical_bar']=radical_bar(radical_source,np.asarray(im.convert('RGB').crop(ROI)))
        matches.append(row)
    return matches


def captions(out,report,px):
    from engine.fourier_story import SHOTS
    # Bind the original shot list plus two independently reviewed wording corrections.
    expected=[(s[4],s[5]) for s in SHOTS]
    expected[1]=('一个旋转向量，画出一个圆','半径由振幅决定；频率的正负决定转向')
    expected[4]=(expected[4][0],'转向可以相反，这些向量仍有共同周期')
    if [(r['title'],r['detail']) for r in report['captions']]!=expected:
        raise ValueError('narrative differs from the audited script')
    # These rounded values are printed to five decimals, from independent direct sums.
    printed={1:'0.32895',5:'0.16945',20:'0.02860',64:'0.00211'}
    checks=[]
    for f in MARKERS:
        j=int(np.searchsorted(CUTS,f,side='right'))-1
        title,note=expected[j]
        rms=f'{TERMS[j]} 个旋转项   ·   采样均方根误差 {printed[TERMS[j]]}'
        with Image.open(out/f'decoded_mobile_{f:04}.png') as im:
            rgb=np.asarray(im.convert('RGB')); ink=rgb.max(2)
        for label,s,y,size,h in [('title',title,304,28,74),('rms',rms,1296,18,53),('note',note,1374,20,60),('brand','三千弱水杂谈',1460,16,48)]:
            y0=y//3-1; ht=(h+2)//3; ref=Image.new('L',(1080,3*ht))
            d=ImageDraw.Draw(ref)
            while size:
                font=ImageFont.truetype(FONT,size*2)
                box=d.textbbox((476,y),s,font=font,anchor='mt')
                if 86.4<=box[0] and box[2]<=864:break
                size-=1
            if size<1:raise ValueError('caption does not fit')
            d.text((476,y-3*y0),s,font=font,anchor='mt',fill=255)
            want=np.asarray(ref.resize((360,ht),Image.Resampling.LANCZOS))>130
            actual=ink[y0:y0+ht]>105
            iou=float((actual&want).sum()/max(1,(actual|want).sum()))
            if iou<.60: raise ValueError(f'caption identity {f} {s}: {iou}')
            checks.append(dict(frame=f,kind=label,text=s,mask_iou=iou))
        x,y=np.rint(px[f]/3).astype(int); r,g,b=rgb[y-2:y+3,x-2:x+3].astype(int).transpose(2,0,1)
        count=int(((r>95)&(r-b>40)&(r-g>14)).sum())
        if count<4:raise ValueError(f'no pen pigment at computed location {f}: {count}')
        checks.append(dict(frame=f,kind='pen',gold_pixels=count))
    return checks


def container_gate(video, *, frames_expected=N, fps=60):
    """Read exact presentation timestamps in presentation order and check MP4 fast start."""
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_streams',
         '-show_entries','frame=pts:stream=time_base,start_pts,duration_ts','-of','json',str(video)]))
    stream,=probe['streams']; tick=Fraction(stream['time_base']); frames=probe['frames']
    if not (len(frames)==frames_expected and int(stream['start_pts'])==0 and int(stream['duration_ts'])*tick==Fraction(frames_expected,fps) and
            all('pts' in row and int(row['pts'])*tick==Fraction(i,fps) for i,row in enumerate(frames))):
        raise ValueError('missing, non-monotone or off-grid raw PTS')
    atoms=[]; end=video.stat().st_size
    with video.open('rb') as blob:
        while blob.tell()<end:
            start=blob.tell(); head=blob.read(8)
            if len(head)!=8:raise ValueError('truncated MP4 atom')
            count=int.from_bytes(head[:4],'big'); name=head[4:].decode('ascii')
            if count==1:
                extra=blob.read(8)
                if len(extra)!=8:raise ValueError('truncated extended MP4 atom')
                count=int.from_bytes(extra,'big')
            elif count==0:count=end-start
            if count<blob.tell()-start or start+count>end:raise ValueError('invalid MP4 atom boundary')
            atoms.append(name);blob.seek(start+count)
    if (atoms.count('moov')!=1 or 'mdat' not in atoms or atoms.index('moov')>atoms.index('mdat')):
        raise ValueError('not a fast-start movie')
    return dict(raw_pts_frames=len(frames),time_base=str(tick),fast_start=True,atoms=atoms)


def sound_gate(video,score):
    cmd=['ffprobe','-v','error','-show_streams','-of','json',str(video)]
    types=[s['codec_type'] for s in json.loads(subprocess.check_output(cmd))['streams']]
    if score is None:
        if types!=['video']:raise ValueError('unexpected unbound audio or stream')
        return dict(status='NO_AUDIO',music_acceptance='NOT_RUN')
    timing=check_audio(video,2160000)
    with wave.open(str(score),'rb') as w:
        if (w.getframerate(),w.getnchannels(),w.getsampwidth(),w.getnframes())!=(48000,2,2,2160000):
            raise ValueError('invalid original PCM format')
        src=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)
    dec=pcm(video,2); levels=loudness(video)
    if not -16<=levels['lufs_i']<=-14 or levels['dbtp']>-1:raise ValueError(f'decoded loudness/true peak: {levels}')
    if not len(src)<=len(dec)<=len(src)+1024:raise ValueError('missing or excessive decoded audio samples')
    corr=[float(np.corrcoef(src[t*48000:(t+1)*48000,ch],dec[t*48000:(t+1)*48000,ch])[0,1])
          for t in range(45) for ch in (0,1)]
    if not np.isfinite(corr).all() or min(corr)<.95: raise ValueError('missing, swapped or unrelated audio segment')
    pos=2220*800
    checks=[dict(second=t,**match_cue_waveform(src,dec,48000*t,48000*t)) for t in (1,8,16,24,37,44)]
    before=measure_cue(dec,pos); mono=measure_cue(proxy_pcm(video),pos)
    pinned=json.loads(BPM_REFERENCE.read_text())['native_full_m255']['audio']['original_pcm_sha256']
    if digest(score)==pinned and min(before['increase_db'],mono['increase_db'])<6: raise ValueError('lost original accent')
    return dict(status='PASS_AUDIO',source_sha256=digest(score),pinned_original=(pinned==digest(score)),
                levels=levels,timing=timing,min_second_channel_correlation=min(corr),reveal_sample=pos,accent_stereo=before,accent_mobile_band=mono,waveforms=checks)


def verify(film,geometry,glb,out,chromium=None,score=None):
    out.mkdir(parents=True,exist_ok=True);video=film/'preview.mp4'; rep=film/'report.json'; r=json.loads(rep.read_text())
    jpath=geometry/'job.json';gpath=geometry/'report.json'
    g=json.loads(gpath.read_text());j=json.loads(jpath.read_text());cp=json.loads((geometry/'checkpoint.json').read_text())
    srcs={p.name:digest(p) for p in [glb,*(ROOT/'engine'/s for s in ['blender_fourier.py','fourier.py','fourier_story.py','fourier_scene_data.py'])]}
    if (j['sources']!=srcs or g['job_sha256']!=digest(jpath) or cp['records']!=g['frames'] or cp['job_sha256']!=g['job_sha256'] or
        [j[k] for k in ['engine','alpha','width','height','fps','start','stop']]!=['CYCLES','straight',1080,1920,60,0,N] or
        not g['native'] or g['sculta_sha256']!=digest(glb) or r['sha256']!=digest(video)):
        raise ValueError('source checkpoints or exported file do not match')
    seq=hashlib.sha256(''.join(x['sha256'] for x in g['frames']).encode()).hexdigest()
    if (r['geometry_job_sha256'],r['geometry_receipt_sha256'],r['geometry_frame_hash_sequence_sha256'])!=(digest(jpath),digest(gpath),seq):
        raise ValueError('film does not identify authenticated native episode')
    results=dict(video_sha256=digest(video),physical_handset='NOT_RUN',art_review='NOT_RUN',native_4k_blender='NOT_RUN')
    def save(k,v):
        results[k]=v;atomic_json(out/'acceptance.json',results);print('PASS',k,flush=True)
    coefs=film/'coefficients.npz'
    if digest(coefs)!=r['coefficients_sha256']:raise ValueError('invalid input coefficient identity')
    if (r['score_sha256']!=(None if score is None else digest(score)) or r['residual_indices']!=list(range(0,1024,16)) or
        r['residual_gain']!=32 or r['formula_backend']!='manim'):raise ValueError('source media roles do not match film receipt')
    save('math',sample_preflight(coefs));num,pixels=numerical_plates(geometry,coefs,g);save('geometry_math',num)
    check_video(video,1080,60,N);save('encoded',dict(dimensions=list(SIZE),frames=N,seconds=45,fps=60,**container_gate(video)))
    save('formula_assets',source_formulas(rep,r)); save('audio',sound_gate(video,score))
    with np.load(coefs,allow_pickle=False) as a:model=(a['center'],a['frequencies'],a['coefficients'])
    inspect,stats=native_comparison(geometry,g['frames'],model,(g['camera_xy'],g['camera_scale']),pixels)
    snaps=sorted(set(MARKERS)|{i for f in CUTS if 0<f<N for i in (f-2,f-1,f,f+1)}|{0})
    save('portrait',portrait_frames(video,out,frame_count=N,fps=60,holds=HOLDS,samples=snaps,chosen=MARKERS,formula_roi=ROI,inspect_frame=inspect))
    save('native_to_decoded',stats); save('formula_identity',formula_ink(film,r['formulas'],out))
    save('captions_and_pen',captions(out,r,pixels))
    box=(84,570,870,1290)
    reveal=list(decoded_roi(video,box,2218,4))
    save('residual_pixels',residual_pixels(reveal,coefs,box,dict(width=1080,height=1920,camera_xy=g['camera_xy'],camera_scale=g['camera_scale'])))
    if chromium:
        save('browser',check(video,out/'browser',chromium,fps=60,frames=N,markers=MARKERS,native_width=1080))
        save('paired_viewport',compare_frames(out/'browser',out))
    else:save('browser','NOT_RUN')
    with Image.fromarray(next(decoded_roi(video,(0,0,1080,1920),0,1))) as first:first.save(out/'cover.png')
    save('status','PASS_NATIVE_VISUAL_AND_AUDIO_ENGINEERING' if score else 'PASS_NATIVE_VISUAL_ENGINEERING_NO_AUDIO')
    return results


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ('film','geometry','glb','out'):ap.add_argument(key,type=Path)
    ap.add_argument('--chromium',type=Path);ap.add_argument('--score',type=Path)
    a=ap.parse_args();verify(a.film,a.geometry,a.glb,a.out,a.chromium,a.score)
