"""Composite native EP008 Cycles plates; no VTK scene or old video is used.

Run from the checkout root:
python -m engine.compose_hopf_blender GEOMETRY OUT [--wait 30]
--wait bounds the wait in minutes for each next durable checkpoint. Full
publication requires all 2700 decoded frames and a matching final receipt.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from engine.hopf_preview import SHOTS, markers_at
from engine.color_pipeline import COLOR_ARGS, LUT, MATRIX_FILTER, assert_metadata
from engine.episode_formula import compile_layer
from engine.frame_checkpoint import atomic_json, digest
from engine.hopf import verify, hopf
from engine.join_preview import check_audio, check_video, video_info
from engine.lorenz_score import make_cued_score
from engine.restore_hopf_film import SCORE, GLB

W,H,FPS,N=1080,1920,60,2700
FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
ROOT=Path(__file__).resolve().parents[1]
# Preserve the canonical cuts, ring counts, and equation IDs. These edition
# captions distinguish intrinsic dimension and finite evidence from proof.
CAPTIONS=(
    ('九个圆环，两两相扣','画面展示九条纤维在三维空间中的投影'),
    ('从三维球面 S³ 出发','S³ 位于四维空间；蓝球表示目标球面 S²'),
    ('球面上的一点，对应一条圆形纤维','蓝球上的九个标记是选取的样点'),
    ('沿同一条纤维移动，映射值不变','两个复坐标同时旋转相同的角度'),
    ('把纤维投影到三维空间','所选纤维不经过投影极点'),
    ('不同纤维互不相交','互不相交的两个圆，也可以彼此相扣'),
    ('九条纤维，两两相扣','这 36 对的数值检验不是一般性证明'),
    ('看见霍普夫纤维化','三维球面由一族互不相交的圆组成'),
)


def shot(f):
    return next(i for i,s in enumerate(SHOTS) if 60*s[0]<=f<60*s[1])


def validate_job(job):
    if (job['engine'],job['alpha'],job['width'],job['height'],job['fps'],
        job['start'],job['stop'])!=('CYCLES','straight',W,H,FPS,0,N):
        raise ValueError('expected the complete native EP008 Cycles job')
    if job['sources'].get('sphere.glb')!=GLB:
        raise ValueError('unexpected Sculta sphere')
    for name in ('hopf.py','hopf_preview.py','blender_hopf.py'):
        if job['sources'].get(name)!=digest(ROOT/'engine'/name):
            raise ValueError('geometry source changed: '+name)


class Plates:
    """Read atomic job-bound receipts; never mistake a visible PNG for a checkpoint."""
    def __init__(self, folder, wait):
        self.folder=Path(folder); self.wait=wait
        self.job=json.loads((self.folder/'job.json').read_bytes())
        validate_job(self.job)
        self.identity=digest(self.folder/'job.json')
        self.rows=[]; self.loaded={}

    def refresh(self):
        cp=json.loads((self.folder/'checkpoint.json').read_bytes())
        rows=cp['records']
        if cp['job_sha256']!=self.identity or rows[:len(self.rows)]!=self.rows:
            raise ValueError('checkpoint identities changed')
        for f,r in enumerate(rows[len(self.rows):],len(self.rows)):
            if (r['frame'],r['shot'],r['model_time'],r['sample'],r['path'])!=(
                    f,shot(f),f/FPS,f,f'geometry_{f:04}.png'):
                raise ValueError('wrong frame state or path')
        self.rows=rows

    def load(self,f):
        deadline=time.monotonic()+60*self.wait
        while len(self.rows)<=f:
            self.refresh()
            if len(self.rows)>f: break
            if time.monotonic()>=deadline: raise ValueError(f'frame {f} not committed')
            time.sleep(2)
        row=self.rows[f]; raw=(self.folder/row['path']).read_bytes()
        h=hashlib.sha256(raw).hexdigest()
        if h!=row['sha256']: raise ValueError(f'plate {f} hash mismatch')
        with Image.open(io.BytesIO(raw)) as im:
            if im.format!='PNG' or im.size!=(W,H) or im.mode!='RGBA' or raw[24:26]!=b'\x08\x06':
                raise ValueError('not native RGBA8 geometry')
            im.load(); im=im.copy()
        box=im.getchannel('A').getbbox()
        if not box or not (86<=box[0]<box[2]<=865 and 580<=box[1]<box[3]<=1321):
            raise ValueError(f'geometry outside safe region: frame={f}, box={box}')
        self.loaded[f]=h
        return im,box

    def seal(self):
        path=self.folder/'report.json'; deadline=time.monotonic()+60*self.wait
        while not path.exists() and time.monotonic()<deadline: time.sleep(1)
        r=json.loads(path.read_bytes()); self.refresh()
        if (r['job_sha256']!=self.identity or digest(self.folder/'job.json')!=self.identity or
            not r['native'] or r['sculta_sha256']!=GLB or r['frames']!=self.rows or
            self.loaded!={i:row['sha256'] for i,row in enumerate(self.rows)} or len(self.loaded)!=N):
            raise ValueError('incomplete or changed geometry release')
        return digest(path)


def graphics(out):
    """Actual EP008 source formulas, shared Manim path animation, native design grid."""
    formulas=[]; assets=[]
    for i,src in enumerate((ROOT/'episodes/EP008/formulas.tex').read_text().splitlines(),1):
        display=src
        if i==1:
            lhs,rhs=src.split(':',1)
            display=r'\begin{gathered}'+lhs+r':\\'+rhs+r'\end{gathered}'
        eq,masks,rec=compile_layer(src,display,out/f'F{i:02}.png',(736,182),'manim',24)
        assert len(masks)==24
        assets.append((eq,masks)); formulas.append(rec)
    assert len(assets)==5
    yy,xx=np.ogrid[:H,:W]
    glow=np.exp(-(((xx-476)/430)**2+((yy-940)/600)**2))
    bg=Image.fromarray(np.stack([5+glow*12,10+glow*18,23+glow*38],-1).astype('uint8')).convert('RGBA')
    layers=[]; ink=[]
    for j,s in enumerate(SHOTS):
        base=bg.copy(); draw=ImageDraw.Draw(base)
        for txt,y,pt,color in [('MATHEMATICAL WONDERS / 008',122,13,(154,184,207)),(CAPTIONS[j][0],153,28,(246,242,229)),
                               (CAPTIONS[j][1],688,21,(219,232,244)),('三千弱水杂谈',729,18,(176,195,216))]:
            while pt:
                font=ImageFont.truetype(FONT,pt*2); pos=(476,y*2)
                box=draw.textbbox(pos,txt,font=font,anchor='mt')
                if 86<=box[0] and box[2]<=864: break
                pt-=1
            if not pt or box[1]<.12*H or box[3]>.78*H: raise ValueError('text not safe')
            draw.text(pos,txt,font=font,anchor='mt',fill=color); ink.append(box)
        eq,masks=assets[s[3]]; pos=(round(476-eq.width/2),390)
        steady=base.copy(); steady.alpha_composite(eq,pos)
        layers.append((steady,base,pos,masks if j and s[3]!=SHOTS[j-1][3] else ()))
    return layers,formulas,ink


def compose(folder,out,first=0,last=N,wait=0):
    if not 0<=first<last<=N: raise ValueError('invalid half-open frame range')
    plates=Plates(folder,wait); out=Path(out); out.mkdir(parents=True,exist_ok=True)
    target=out/'preview.mp4'; pending=out/'preview.pending.mp4'
    if target.exists() or (out/'report.json').exists(): raise FileExistsError('use a new output directory')
    full=(first,last)==(0,N)
    start=time.monotonic()
    _,base,math=verify(); layers,formulas,text=graphics(out)
    score,score_meta=make_cued_score(out/'score.wav',2040,80034,45)
    if digest(score)!=SCORE: raise ValueError('historical 144 BPM mother track did not match')
    cmd=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','60','-i','-',
         '-i',str(score),'-filter_threads','1','-vf',MATRIX_FILTER,'-c:v','libx264','-threads','3','-preset','veryfast',
         '-crf','15','-pix_fmt','yuv420p',*COLOR_ARGS,'-af',f'atrim=start_sample={first*800}:end_sample={last*800},asetpts=PTS-STARTPTS',
         '-c:a','aac','-b:a','320k','-movflags','+faststart',str(pending)]
    enc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    samples={s[0]*60+42 for s in SHOTS}|{last-1}
    marker_error=0.; boxes=[]
    try:
        try:
            for f in range(first,last):
                plate,box=plates.load(f); boxes.append(box)
                j=shot(f); steady,bg,pos,masks=layers[j]
                step=f-SHOTS[j][0]*60
                im=(bg if step<len(masks) else steady).copy()
                if step<len(masks): im.alpha_composite(masks[step],pos)
                im.alpha_composite(plate.crop(box),dest=box[:2])
                rgb=im.convert('RGB')
                if f in samples: rgb.save(out/f'frame_{f:04}.png')
                enc.stdin.write(rgb.point(LUT.tolist()*3).tobytes())
                marker_error=max(marker_error,float(np.abs(hopf(markers_at(f/60)[0])-base).max()))
                if f%120==0: print(f'composited frame {f}; interval [{first},{last})',flush=True)
        finally:
            enc.stdin.close(); code=enc.wait()
        if code: raise RuntimeError('ffmpeg failed')
        if marker_error>=1e-12: raise ValueError('invalid sample maps')
        sealed=plates.seal() if full else None
        metadata=assert_metadata(video_info(pending))
        check_video(pending,W,FPS,last-first)
        audio=check_audio(pending,(last-first)*800)
        record=dict(status='COMPOSITED_PENDING_INDEPENDENT_QA' if full else 'PARTIAL_INTEGRATION_ONLY',
                    width=W,height=H,fps=FPS,frames=last-first,duration=(last-first)/60,
                    source_interval=[first/60,last/60],geometry_job_sha256=plates.identity,
                    captions=[dict(start=s[0],end=s[1],title=c[0],detail=c[1]) for s,c in zip(SHOTS,CAPTIONS)],
                    geometry_receipt_sha256=sealed,geometry_frames_decoded=len(boxes),
                    geometry_frame_hash_sequence_sha256=hashlib.sha256(''.join(plates.loaded.values()).encode()).hexdigest(),
                    alpha_bbox_convention='left, top, right exclusive, bottom exclusive',
                    alpha_bounds_min=np.min(boxes,0).tolist(),alpha_bounds_max=np.max(boxes,0).tolist(),
                    math=math,marker_map_error=marker_error,node_asset={'sculta_sha256':GLB},formula_backend='manim',
                    formulas=formulas,score_preset='kinetic',score=score_meta,score_sha256=SCORE,
                    geometry_backend='Blender Cycles native RGBA8',audio=audio,text_boxes=text,color_metadata=metadata,
                    reference_frames=sorted(f for f in samples if first<=f<last),
                    sha256=digest(pending),elapsed_seconds=round(time.monotonic()-start,2))
        pending.replace(target)
        atomic_json(out/'report.json',record)
        print(target,record['sha256'],flush=True)
    finally:
        pending.unlink(missing_ok=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('geometry'); p.add_argument('out')
    p.add_argument('--first',type=int,default=0); p.add_argument('--last',type=int,default=N)
    p.add_argument('--wait',type=float,default=0)
    a=p.parse_args(); compose(a.geometry,a.out,a.first,a.last,a.wait)
