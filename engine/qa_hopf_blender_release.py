"""EP008 native Blender release gates. No upstream VTK receipt substitutes for a Blender plate."""
import argparse
import hashlib
from functools import lru_cache
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont

from engine.color_pipeline import LUT
from engine.frame_checkpoint import digest, atomic_json
from engine.qa_hopf_archive import HOLDS,ROI,audio
from engine.qa_hopf_blender_math import audit as topology, projection_hits
from engine.hopf import BASES,fiber,project
from engine.qa_lorenz_blender_release import geometry_match
from engine.qa_portrait import portrait_frames
from engine.qa_mobile_playback import check,compare_frames

CHAPTERS=(0,180,540,900,1260,1620,2040,2520,2700)
SAMPLES=(42,222,582,942,1302,1662,2082,2562,2699)
# Crop covers main subject across shots and excludes titles, formulas and footer.
BOX=(84,585,867,1344)
THUMB=(28,195,289,448)


def plate_index(root,glb,m):
    jobfile=root/'job.json'
    job=json.loads(jobfile.read_text())
    if [job[k] for k in ('engine','width','height','fps','start','stop','alpha')]!=['CYCLES',1080,1920,60,0,2700,'straight']:
        raise ValueError('not full native episode Cycles source')
    expected={p.name:digest(p) for p in (Path('engine/blender_hopf.py'),Path('engine/hopf.py'),Path('engine/hopf_preview.py'),glb)}
    if job['sources']!=expected:raise ValueError('geometry production source/version changed')
    final=json.loads((root/'report.json').read_text()); cp=json.loads((root/'checkpoint.json').read_text())
    if not (final['native'] is True and final['renderer']=='Blender Cycles CPU' and
            final['sculta_sha256']==digest(glb) and final['job_sha256']==cp['job_sha256']==digest(jobfile)
            and final['frames']==cp['records'] and len(final['frames'])==2700):
        raise ValueError('missing, incomplete or mismatched geometry receipt')
    reused=[r for r in cp['records'] if 'reused_job_sha256' in r]
    if reused:
        proof=json.loads((root/'codec_reuse.json').read_text())
        if (proof['new_job_sha256']!=digest(jobfile) or proof['reused']!=len(reused) or
                {r['reused_job_sha256'] for r in reused}!={proof['old_job_sha256']}):
            raise ValueError('geometry predecessor receipt not bound to current source')
    np.testing.assert_allclose(final['math']['links'],m['gauss']['links'],atol=1e-11,rtol=0)
    return final['frames']


@lru_cache(maxsize=1)
def reference_background():
    left,top,right,bottom=BOX
    Y,X=np.ogrid[top:bottom,left:right]
    glow=np.exp(-(((X-476)/430)**2+((Y-940)/600)**2))
    return Image.fromarray(np.stack([5+glow*12,10+glow*18,23+glow*38],axis=-1).astype('uint8')).convert('RGBA')


def expected_rgb(plate):
    bg=reference_background()
    ref=np.asarray(Image.alpha_composite(bg,plate.crop(BOX)).convert('RGB'))
    return np.asarray(Image.fromarray(LUT[ref]).resize((261,253),Image.Resampling.LANCZOS))


def inspector(geometry,rows):
    stats=dict(checked=0,min_correlation=1.,max_ink_mae=0.)
    curves=np.asarray([project(fiber(*p)) for p in BASES])
    stats['native_centerline_samples']=[]
    def inspect(f,rgb):
        row=rows[f]; p=geometry/f'geometry_{f:04}.png'
        if (row['frame'],row['shot'],row['sample'],row['model_time'],row['path'],row['sha256'])!=(
                f,int(np.searchsorted(CHAPTERS,f,side='right'))-1,f,f/60,p.name,digest(p)):
            raise ValueError(f'geometry receipt mismatch at frame {f}')
        with Image.open(p) as plate:
            if plate.size!=(1080,1920) or plate.mode!='RGBA':raise ValueError(f'wrong geometry format: {f}')
            if f in SAMPLES:
                result=projection_hits(plate.getchannel('A'),f,curves)
                if result:stats['native_centerline_samples'].append(result)
            small=expected_rgb(plate)
        x,y,z,t=THUMB
        try: corr,err=geometry_match(small,rgb[y:t,x:z])
        except ValueError as e: raise ValueError(f'geometry mismatch at frame {f}: {e}') from e
        stats.update(checked=f+1,min_correlation=min(corr,stats['min_correlation']),max_ink_mae=max(err,stats['max_ink_mae']))
    return inspect,stats


def formula_ids(film,rows,out):
    src=Path('episodes/EP008/formulas.tex').read_text().splitlines()
    if len(rows)!=5 or [r['tex'] for r in rows]!=src:raise ValueError('wrong source TeX')
    refs=[]
    for i,row in enumerate(rows,1):
        name=f'F{i:02}'
        for suffix,key in [('.pdf','pdf_sha256'),('.png','png_sha256'),('-manim.png','manim_sha256'),('-manim.svg','svg_sha256')]:
            if digest(film/(name+suffix))!=row[key]:raise ValueError('formula asset mismatch: '+name+suffix)
        w,h=row['display_size']
        with Image.open(film/(name+'-manim.png')) as im:
            mask=im.getchannel('A').resize((w,h),Image.Resampling.LANCZOS)
        native=Image.new('L',(1080,1920));native.paste(mask,(round(476-w/2),390))
        refs.append(np.asarray(native.resize((360,640),Image.Resampling.LANCZOS).crop(ROI))>130)
    matches=[]
    for a,_,fid in HOLDS:
        with Image.open(out/f'decoded_mobile_{a+42:04}.png') as im:
            pix=np.asarray(im.convert('RGB').crop(ROI)).max(2)>145
        sims=[float((v&pix).sum()/max(1,(v|pix).sum())) for v in refs]
        ix=int(fid[1:])-1
        if np.argmax(sims)!=ix or sims[ix]<.55:raise ValueError(f'formula {fid} mismatch {sims}')
        matches.append(dict(frame=a+42,id=fid,iou=sims[ix]))
    return matches


def caption_checks(out):
    """Read the independently decoded glyph silhouettes, not just a text manifest."""
    from engine.compose_hopf_blender import CAPTIONS
    fontfile='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
    checks=[]
    for f in SAMPLES:
        j=int(np.searchsorted(CHAPTERS,f,side='right'))-1
        with Image.open(out/f'decoded_mobile_{f:04}.png') as im:
            pixels=np.asarray(im.convert('RGB')).max(2)
        for label,text,y,size in [('title',CAPTIONS[j][0],306,28),('subtitle',CAPTIONS[j][1],1376,21),
                                  ('brand','三千弱水杂谈',1458,18)]:
            top=y//3-1
            h=27 if label=='title' else 21
            ref=Image.new('L',(1080,3*h));draw=ImageDraw.Draw(ref)
            while size:
                font=ImageFont.truetype(fontfile,size*2)
                box=draw.textbbox((476,y-3*top),text,font=font,anchor='mt')
                if 86<=box[0] and box[2]<=864:break
                size-=1
            if not size:raise ValueError('caption does not fit')
            draw.text((476,y-3*top),text,fill=255,font=font,anchor='mt')
            mask=np.asarray(ref.resize((360,h),Image.Resampling.LANCZOS))>130
            ink=pixels[top:top+h]>105
            iou=float((mask&ink).sum()/max(1,(mask|ink).sum()))
            if iou<.60:raise ValueError(f'caption glyph mismatch: {f} {text} IoU {iou}')
            checks.append(dict(frame=f,kind=label,text=text,mask_iou=iou))
    return checks


def run(film,geometry,glb,out,chromium):
    from engine.qa_hopf_episode import audit as episode_checks
    out.mkdir(exist_ok=True,parents=True)
    v=film/'preview.mp4'; rfile=film/'report.json'; report=json.loads(rfile.read_text())
    result=dict(video_sha256=digest(v),physical_phone='NOT_RUN',native_4k_blender='NOT_RUN',artistic_panel='NOT_RUN')
    def save(k,value):
        result[k]=value;atomic_json(out/'qa-progress.json',result);print('QA passed:',k,flush=True)
    m=topology(); save('topology',m)
    rows=plate_index(geometry,glb,m)
    seq=hashlib.sha256(''.join(r['sha256'] for r in rows).encode()).hexdigest()
    if (report['geometry_job_sha256'],report['geometry_receipt_sha256'],report['geometry_frame_hash_sequence_sha256'])!=(
            digest(geometry/'job.json'),digest(geometry/'report.json'),seq):
        raise ValueError('encoded film receipt not tied to these native Blender sources')
    inspect,stats=inspector(geometry,rows)
    stable=[(a+(24 if a else 0),b,f) for a,b,f in HOLDS]
    save('portrait',portrait_frames(v,out,frame_count=2700,fps=60,holds=stable,samples=SAMPLES,chosen=SAMPLES,formula_roi=ROI,inspect_frame=inspect))
    save('geometry',stats)
    save('formula_identity',formula_ids(film,report['formulas'],out))
    from engine.compose_hopf_blender import CAPTIONS
    if [(c['title'],c['detail']) for c in report['captions']]!=list(CAPTIONS):
        raise ValueError('delivery receipt does not use the revised scientific captions')
    save('captions',caption_checks(out))
    save('episode',episode_checks(v,rfile,film/'score.wav'))
    if (report['score']['bpm'],report['score']['cue_frame'],report['score']['cue_pcm_sample'])!=(144,2040,1632000):
        raise ValueError('wrong original tempo or score cue')
    save('score',audio(v,film/'score.wav'))
    if chromium:
        save('browser',check(v,out/'browser',chromium,fps=60,frames=2700,markers=SAMPLES,native_width=1080))
        save('paired_viewport',compare_frames(out/'browser',out))
    else: save('browser','NOT_RUN')
    save('status','PASS_NATIVE_BLENDER_FULL_MEDIA_QA' if chromium else 'PASS_NATIVE_BLENDER_DECODE_ONLY')
    return result


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('film','geometry','glb','out'):ap.add_argument(arg,type=Path)
    ap.add_argument('--chromium',type=Path)
    a=ap.parse_args();run(a.film,a.geometry,a.glb,a.out,a.chromium)
