"""Bind actual EP011 output to mathematical trace, motion, and original score."""
import argparse
import json
import math
import subprocess
from pathlib import Path
import wave
from decimal import Decimal, localcontext
from fractions import Fraction
from functools import lru_cache
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from engine.frame_checkpoint import digest
from engine.join_preview import check_audio, check_video
from engine.lorenz_score import RATE, loudness
from engine.qa_lorenz_details import decoded_roi, match_cue_waveform
from engine.qa_lorenz_score import measure_cue, proxy_pcm
from engine.qa_portrait import portrait_frames
from engine.qa_seams import pcm

FPS, FRAMES, REVEAL = 60, 2400, 1980
HOLDS = [(0,120,'F03'), (144,1980,'F01'), (2004,2160,'F02'), (2184,2400,'F03')]
CHOSEN=[0,240,690,900,1200,1500,1950,2060,2310]
SAMPLES=sorted(set(CHOSEN + [118,120,144,478,480,898,1978,1979,1980,1981,2159,2160,2340,2399]))


def exact_input_escape(a, b, limit):
    """Independent decimal check of the same exact stored binary64 parameter."""
    u=v=Decimal(0)
    for n in range(1,limit+1):
        u,v=u*u-v*v+a,2*u*v+b
        if u*u+v*v>4:
            return n
    return 0


def native_layout(receipt):
    width=receipt['width']
    if width not in (1080,2160) or tuple(receipt[k] for k in ('height','fps','frames','duration'))!=(width*16//9,FPS,FRAMES,40):
        raise ValueError('render receipt is not a supported full native EP011')
    scale=width//1080
    if receipt.get('panel_xywh')!=[v*scale for v in (140,584,672,672)]:
        raise ValueError('native viewport size or placement differs')
    return scale

def trace_audit(path, expected_size=672, enclosure_table=None, *, extended=False):
    wide=expected_size==1344 or extended
    source=json.loads(path.read_text()); rows=source['rows']; size=source['size']; xy=source['sentinel_xy']
    if (size,len(rows),len(xy))!=(expected_size,1080,7) or [r['frame'] for r in rows]!=list(range(900,1980)):
        raise ValueError('zoom parameters must bind to each displayed frame in [900,1980)')
    if not all(0.05<=r['escape_fraction']<=.95 and r['precision']==('longdouble' if wide else 'float64')
               and 256<=r['limit']<=512 and math.isfinite(r['span']) for r in rows):
        raise ValueError('zoom source parameters outside declared mathematical bounds')
    if not (rows[0]['span']==3.25 and abs(rows[-1]['span']-.008)<1e-15
            and rows[0]['limit']==256 and rows[-1]['limit']==512
            and all(r['span']>s['span'] and r['limit']<=s['limit'] for r,s in zip(rows,rows[1:]))):
        raise ValueError('zoom does not continuously narrow its field / increase iteration cap')
    if len(set(map(tuple,xy)))!=7 or any(not (0<=x<size and 0<=y<size) for x,y in xy): raise ValueError('invalid sentinel pixel')
    scale=size//672
    fixed=[(23,57),(141,369),(334,211),(335,335),(429,33),(500,500),(633,608)]
    if xy!=[[scale*x+scale-1,scale*y+scale-1] for x,y in fixed]:raise ValueError('fixed audit pixels changed')
    certified=None
    if enclosure_table is not None:
        if not wide or digest(enclosure_table)!=INTERVAL_HASHES.get(size):raise ValueError('wrong independent enclosure-table digest')
        certified=json.loads(enclosure_table.read_text());cert_rows=certified['rows']
        if certified['xy']!=xy or len(cert_rows)!=1080:raise ValueError('enclosure table dimensions')
    for i,r in enumerate(rows):
        t=i/1079; v=t*t*(3-2*t); k=min(1.,t/.22); q=k*k*(3-2*k)
        center=(1-q)*complex(-.55,0.)+q*complex(-.743643887,.131825904)
        if r['center']!=[center.real,center.imag] or r['span']!=3.25*(.008/3.25)**v or r['limit']!=256+int(256*v):
            raise ValueError(f'field path differs from shot specification at frame {i+900}')
    failures=[]; interval_checks=0; interval_retries=0
    with localcontext() as ctx:
        ctx.prec=80
        late=exact_input_escape(Decimal('0.2501'),Decimal(0),512)
        radius_boundary=exact_input_escape(Decimal('-2'),Decimal(0),512)
        if late!=312 or radius_boundary!=0:
            raise ValueError('late escape and strict radius controls differ')
        for r in rows:
            a,b=r['center']; span=r['span']; cap=r['limit']
            if not math.isfinite(a) or not math.isfinite(b) or len(r['sentinels'])!=len(xy):
                raise ValueError('bad sampled parameter or count receipt')
            for k,(x,y) in enumerate(xy):
                cr=Decimal.from_float(a+span*((x+.5)/size-.5))
                ci=Decimal.from_float(b-span*((y+.5)/size-.5))
                c=exact_input_escape(cr,ci,cap)
                if wide:
                    if certified is None:
                        try:cert=interval_pixel(r,size,x,y,160)
                        except ValueError:
                            interval_retries+=1;cert=interval_pixel(r,size,x,y,320)
                    else:
                        witness=cert_rows[r['frame']-900]
                        if witness[:5]!=[r['frame'],a.hex(),b.hex(),r['span'].hex(),r['limit']]:raise ValueError('numerical input differs from enclosure table')
                        cert=witness[5][k]
                    interval_checks+=1
                    if cert!=c:raise ValueError(f'point estimate contradicts directed enclosure at {r["frame"],x,y,c,cert}')
                if c!=r['sentinels'][k]:
                    failures.append((r['frame'],x,y,r['sentinels'][k],c))
    if failures:
        raise ValueError(f'decimal escape countercheck disagrees at {len(failures)} sampled pixels: {failures[:15]}')
    rates=[r['escape_fraction'] for r in rows]
    return {'span_endpoints':[rows[0]['span'],rows[-1]['span']],'zoom_ratio':rows[0]['span']/rows[-1]['span'],
            'frame_count':len(rows),'computed_pixel_samples':len(rows)*size**2,'lattice_precision':'binary64','orbit_precision':rows[0]['precision'],
            'sentinels_checked_with_directed_intervals':interval_checks,'interval_320_digit_retries':interval_retries if certified is None else certified['retries'],
            'enclosure_table_sha256':INTERVAL_HASHES[size] if certified is not None else None,
            'sentinels_checked_with_80_decimal_digits':len(rows)*len(xy),'disagreements':len(failures),
            'min_max_escaped_fraction':[min(rates),max(rates)],'escape_of_c_0_2501':late,
            'scope':'All frames sampled at seven fixed pixels; not an enclosure of all raster points or a proof for dark areas.'}


def interval_pixel(row,size,x,y,dps=160):
    """Enclose the exact stored binary64 input; certify strict threshold counts, not membership."""
    import mpmath as mp
    old=mp.iv.dps
    try:
        mp.iv.dps=dps
        limit=row['limit']; a,b=row['center']; span=row['span']
        a=a+span*((x+.5)/size-.5); b=b-span*((y+.5)/size-.5)
        c=mp.iv.mpc(mp.iv.mpf(a),mp.iv.mpf(b)); z=mp.iv.mpc(0)
        for n in range(1,limit+1):
            z=z*z+c; norm=z.real*z.real+z.imag*z.imag
            if bool(norm<=4):continue
            if not bool(norm>4):raise ValueError(f'interval straddles strict escape threshold at {row["frame"]}/{x}/{y}, n={n}')
            return n
        return 0
    finally:mp.iv.dps=old


# SHA-256 of canonical independently computed directed-interval certificate table.
INTERVAL_SHA='af49cff1260f656dac64c32383f9f98d95e16ea44670dc2f8bdfe6296cd2cb74'

INTERVAL_HASHES={1344:INTERVAL_SHA,672:'7e84a7c69a7cb3fcd6ffd7cfb94224f4f2058490b00a219ac2c76bd071c7d6de'}

def prepare_intervals(path, size=1344):
    """Generate a portable certificate table before video production; no renderer dependencies."""
    if size not in (672,1344):raise ValueError("unsupported certificate grid")
    scale=size//672
    xy=[(scale*x+scale-1,scale*y+scale-1) for x,y in [(23,57),(141,369),(334,211),(335,335),(429,33),(500,500),(633,608)]]
    records=[];retries=0
    for i in range(1080):
        t=i/1079;v=t*t*(3-2*t);k=min(1.,t/.22);q=k*k*(3-2*k)
        a,b=((1-q)*complex(-.55,0.)+q*complex(-.743643887,.131825904)).real,q*.131825904
        s=3.25*(.008/3.25)**v;n=256+int(256*v);counts=[]
        row=dict(frame=900+i,center=[a,b],span=s,limit=n)
        for x,y in xy:
            try: counts.append(interval_pixel(row,size,x,y,160))
            except ValueError:
                retries+=1;counts.append(interval_pixel(row,size,x,y,320))
        records.append([i+900,a.hex(),b.hex(),s.hex(),n,counts])
    data=dict(xy=xy,rows=records,retries=retries,method='mpmath outward interval, 160 digits then 320 on ambiguity; exact binary64 inputs')
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,separators=(',',':'))+'\n')
    return digest(path)


@lru_cache(None)
def stream_tick(video):
    value=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries',
                                   'stream=time_base','-of','default=nw=1:nk=1',str(video)],text=True)
    return Fraction(value.strip())


def exact_native_crop(video,f,x,y,w,h,fmt='gray',count=1,fps=FPS):
    """Select original PTS after seeking; verify which frames the filter actually saw."""
    tick=stream_tick(video); pts=[Fraction(j,fps)/tick for j in range(f,f+count)]
    if not pts or fmt not in ('gray','rgb24') or any(t.denominator!=1 for t in pts):
        raise ValueError('invalid native frame request or timebase')
    stamps=[int(t) for t in pts]
    filt=f"select=between(pts\\,{stamps[0]}\\,{stamps[-1]}),crop={w}:{h}:{x}:{y}:exact=1,format={fmt},showinfo"
    cmd=['ffmpeg','-hide_banner','-loglevel','info','-xerror','-copyts','-ss',f'{max(0.,f/fps-.05):.8f}',
         '-threads','2','-i',str(video),'-an','-filter_threads','1','-vf',filt,'-frames:v',str(count),
         '-fps_mode','passthrough','-pix_fmt',fmt,'-threads','1','-f','rawvideo','-']
    res=subprocess.run(cmd,capture_output=True,check=True)
    observed=[int(v) for v in re.findall(rb'\bn:\s*\d+\s+pts:\s*(-?\d+)',res.stderr)]
    channels=3 if fmt=='rgb24' else 1
    if len(res.stdout)!=count*w*h*channels or observed!=stamps:raise ValueError(f'could not authenticate decoded PTS {stamps}, observed {observed}')
    shape=(count,h,w,3) if fmt=='rgb24' else (count,h,w)
    return np.frombuffer(res.stdout,np.uint8).reshape(shape)


def exact_luma_crop(video,f,x,y,w,h,fps=FPS):
    return exact_native_crop(video,f,x,y,w,h,fps=fps)[0]


def audited_escape_pixels(video,folder,receipt,z):
    """Regress three observed binary64 disagreements; authenticate the visible source pixels."""
    if receipt['width']!=2160:return []
    import mpmath as mp
    cases=[(1573,859,67,0,378),(1791,859,67,437,438),(1876,669,423,0,504)]
    trace=json.loads(z.read_text());rows={r['frame']:r for r in trace['rows']};size=trace['size'];px,py,_,_=receipt['panel_xywh']
    marks=[]; xy=trace['sentinel_xy']
    knots=[0,.24,.41,.56,.72,.87,1];rgb=[[7,20,40],[16,49,77],[11,104,134],[37,163,164],[211,187,111],[249,171,78],[255,236,190]]
    for f,x,y,raw,correct in cases:
        row=rows[f];a,b=row['center'];s=row['span'];cap=row['limit']
        a+=s*((x+.5)/size-.5);b-=s*((y+.5)/size-.5);u=v=0.;plain=0
        for n in range(1,cap+1):
            uv=u*v;u,v=u*u-v*v+a,uv+uv+b
            if u*u+v*v>4:plain=n;break
        cert=interval_pixel(row,size,x,y)
        if (plain,cert)!=(raw,correct) or row['sentinels'][xy.index([x,y])]!=correct:
            raise ValueError('certified correction missing for sentinel '+str((f,x,y,plain,cert)))
        with mp.workdps(120):
            c=mp.mpc(a,b);val=0
            for _ in range(cert):val=val*val+c
            mass=cert+1-mp.log(mp.log(abs(val)),2)
            code=min(4095,max(0,int(mp.floor(4095*mp.log1p(max(0,mass))/mp.log(513)+mp.mpf('.5')))))
        expected=tuple(int(np.interp(code/4095,knots,channel)) for channel in zip(*rgb))
        with Image.open(folder/f'frame_{f:04}.png') as im:
            actual=im.convert('RGB').getpixel((px+x,py+y))
        if actual!=expected:raise ValueError(f'corrected count not painted at {f,x,y}: {actual} vs {expected}')
        # H.264 chroma is shared with neighbours: report actual decoded Rec.709 Y,
        # do not demand 4:2:0 single-pixel RGB equals the source RGB.
        value=exact_luma_crop(video,f,px+x,py+y,1,1)
        marks.append(dict(frame=f,decoded_luma_full_range=int(value[0,0]),field_xy=[x,y],binary64_count=plain,certified_count=cert,interval_digits=160,
                          colour_index=code,preencode_rgb=list(actual)))
    return marks


def independent_rgb(row,size,x0,y0,side):
    """Independent small vectorized recurrence and palette, without the production kernel."""
    a,b=row['center']; span=row['span']; limit=row['limit']
    cx=a+span*((np.arange(x0,x0+side)+.5)/size-.5)
    cy=b-span*((np.arange(y0,y0+side)+.5)/size-.5)
    a,b=np.meshgrid(cx,cy)
    if row.get('precision')=='longdouble':
        if np.finfo(np.longdouble).nmant<63:raise ValueError('not enough precision in independent extended replay')
        a=a.astype(np.longdouble);b=b.astype(np.longdouble)
    u=np.zeros_like(a);v=np.zeros_like(a)
    alive=np.ones_like(a,dtype=bool);colour=np.empty((side,side,3),np.uint8);colour[:]=[7,17,34]
    knots=[0,.24,.41,.56,.72,.87,1.]
    colours=[[7,20,40],[16,49,77],[11,104,134],[37,163,164],[211,187,111],[249,171,78],[255,236,190]]
    pal=np.array([np.interp(np.linspace(0,1,4096),knots,component) for component in zip(*colours)]).T.astype(np.uint8)
    for j in range(1,limit+1):
        uv=u*v;u,v=u*u-v*v+a,uv+uv+b
        norm=u*u+v*v; passed=alive & (norm>4)
        if passed.any():
            nu=j+1-np.log2(.5*np.log(norm[passed].astype(np.float64)))
            ix=np.floor(np.clip(np.log1p(np.maximum(nu,0))/math.log1p(512.),0,1)*4095+.5).astype(int)
            colour[passed]=pal[ix]
            alive[passed]=False
        u[~alive]=0;v[~alive]=0
        if not np.any(alive): break
    return colour


def panel_samples(video,folder,receipt,z,*,corrected=None):
    """Compare native computed samples to both pre-encode canvas and H.264 luma.

    Near-target seek followed by original-PTS selection and showinfo verification.
    Retain all colour differences before encoding; after encoding compare luma rather
    than demand lossless RGB through H.264 4:2:0 chroma subsampling.
    """
    frames=[900,1180,1450,1720,1979]
    rows={r['frame']:r for r in json.loads(z.read_text())['rows']}
    x,y,p,_=receipt['panel_xywh']; side=128; mid=(p-side)//2
    # Include both sides and the centre; e.g. the centre of the initial
    # Mandelbrot viewport is dark, so never use the centre as the only probe.
    patches=[(p//4-side//2,mid),(mid,mid),(3*p//4-side//2,mid)]
    luma=np.array([.2126,.7152,.0722])
    # Exact 8-bit IEC sRGB -> BT.709 transfer, independent of the producer LUT.
    s=np.arange(256)/255.; lin=np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4)
    bt=np.rint(255*np.where(lin<.018,4.5*lin,1.099*lin**.45-.099))
    records=[]
    for f in frames:
        with Image.open(folder/f'frame_{f:04}.png') as image:
            if image.size!=(receipt['width'],receipt['height']):raise ValueError('source reference not native')
            source=image.convert('RGB').crop((x,y,x+p,y+p))
        decoded=exact_luma_crop(video,f,x,y,p,p)
        for i,j in patches:
            expected=independent_rgb(rows[f],p,i,j,side)
            if corrected:
                for x0,y0,rgb in corrected.get(f,[]):
                    if i<=x0<i+side and j<=y0<j+side:expected[y0-j,x0-i]=rgb
            sample=np.asarray(source.crop((i,j,i+side,j+side)))
            bad=int(np.any(sample!=expected,axis=-1).sum())
            if bad:raise ValueError(f'pre-encode {f}: {bad} sampled native pixel colours differ from independent recurrence')
            error=np.abs(decoded[j:j+side,i:i+side]-bt[expected]@luma)
            mae=float(error.mean());p95=float(np.percentile(error,95))
            if mae>6 or p95>18:raise ValueError(f'decoded luma mismatch on frame {f}: {mae}, {p95}')
            records.append(dict(frame=f,crop_xywh_in_panel=[i,j,side,side],preencode_rgb_mismatches=bad,
                                decoded_luma_mae=mae,decoded_luma_p95=p95,distinct_colours=len(np.unique(expected.reshape(-1,3),axis=0))))
    if max(q['distinct_colours'] for q in records)<16:raise ValueError('selected panel probes lack numerical colour variation')
    return dict(native_panel_size=p,sampled_native_pixels=len(records)*side**2,records=records,
                scope='Three fixed native crops per frame on five frames; not full-grid proof or lossless H.264.')



def template_matches(receipt, folder, decoded, scale):
    """Identify each decoded glyph state against the TeX raster (not its self-reference)."""
    roi=(28,128,289,188); refs={}; results=[]
    tex=Path('episodes/EP011/formulas.tex').read_text().splitlines()
    if len(tex)!=3 or [rec['tex'] for rec in receipt['formulas']]!=tex:raise ValueError('unexpected formula sources')
    for i,rec in enumerate(receipt['formulas']):
        key=f'F{i+1:02}'; p=folder/(key+'.png')
        for suffix,field in [('.png','png_sha256'),('.pdf','pdf_sha256'),('-manim.png','manim_sha256'),('-manim.svg','svg_sha256')]:
            if digest(folder/(key+suffix))!=rec[field]:raise ValueError('formula proof chain disagrees for '+key)
        if rec['display_tex']!=tex[i] or tex[i] not in (folder/(key+'.tex')).read_text():raise ValueError('compiled TeX content mismatch')
        if 'Missing character:' in (folder/(key+'.log')).read_text():raise ValueError('missing TeX glyph')
        w,h=rec['display_size']
        im=Image.new('L',(1080*scale,1920*scale))
        with Image.open(p) as eq:im.paste(eq.getchannel('A').resize((w,h),Image.Resampling.LANCZOS),(476*scale-w//2,389*scale))
        refs[key]=np.asarray(im.resize((360,640),Image.Resampling.LANCZOS).crop(roi))>137
    for f,key in [(0,'F03'),(240,'F01'),(2060,'F02'),(2310,'F03')]:
        with Image.open(decoded/f'decoded_mobile_{f:04}.png') as im:
            ink=np.asarray(im.convert('RGB').crop(roi)).max(2)>145
        scores={k:float(np.count_nonzero(v&ink)/max(1,np.count_nonzero(v|ink))) for k,v in refs.items()}
        if max(scores,key=scores.get)!=key or scores[key]<.55:raise ValueError(f'formula identity at {f}: {key} vs {scores}')
        results.append(dict(frame=f,expected=key,tex_to_decoded_ious=scores))
    return results


def caption_masks(scale):
    """Expected title, explanatory line and brand glyphs at native-to-phone scale."""
    from engine.fractal_layers import SHOTS
    face='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
    masks=[]
    for j,shot in enumerate(SHOTS):
        items=[]
        for key,t,y,sz,top,bot in [('title',shot[3],299,51,98,122),('caption',shot[4],1380,38,456,481),
                                  ('brand','三千弱水杂谈',1463,29,485,500)]:
            w=1080*scale;ratio=3*scale
            im=Image.new('L',(w,(bot-top)*ratio));d=ImageDraw.Draw(im);at=(476*scale,y*scale-top*ratio)
            size=sz*scale
            while True:
                font=ImageFont.truetype(face,size)
                b=d.textbbox(at,t,font=font,anchor='mt')
                if b[2]-b[0]<=750*scale:break
                size-=1
            d.text(at,t,font=font,anchor='mt',fill=255)
            expected=np.asarray(im.resize((360,bot-top),Image.Resampling.LANCZOS))>125
            if expected.sum()<20:raise ValueError('reference caption has too little ink')
            items.append((key,t,top,bot,size/ratio,expected))
        masks.append(items)
    return masks

def caption_scores(rgb,masks):
    out={}
    for key,t,top,bot,em,expected in masks:
        actual=rgb[top:bot].max(2)>115
        iou=float(np.count_nonzero(expected&actual)/np.count_nonzero(expected|actual))
        if iou<.60:raise ValueError(f'Chinese text template mismatch: {key}, {t}, IoU {iou}')
        out[key]=dict(text=t,decoded_mask_iou=iou,proxy_font_em_pixels=em)
    return out

def text_templates(decoded, scale):
    """Check actual Chinese titles, explanatory line and public-account mark in all six shots."""
    masks=caption_masks(scale);output=[]
    for j,f in enumerate((0,240,690,1500,2060,2310)):
        with Image.open(decoded/f'decoded_mobile_{f:04}.png') as im:
            output.append(dict(frame=f,**caption_scores(np.asarray(im.convert('RGB')),masks[j])))
    return output


def audit(video, receipt, score, out, enclosure_table=None, *, extended=False, inspect_frame=None, corrected=None):
    r=json.loads(receipt.read_text())
    scale=native_layout(r); width=r['width']; height=r['height']
    adjacent=receipt.parent/'enclosures.json'
    if enclosure_table is None and width==2160 and adjacent.exists():enclosure_table=adjacent
    if digest(video)!=r['sha256'] or digest(score)!=r['score_sha256'] or r.get('formula_backend')!='manim':
        raise ValueError('video/PCM identity or source formula backend does not match receipt')
    if r['score_sha256']!='3e867c943d4c93d22e55206f230abd68b1ced23f799f445a8ed62bec18a378b5' or r['score']['bpm']!=144 or r['score']['external_samples'] is not False:
        raise ValueError('score differs from original EP011 144 BPM PCM')
    if scale==2 or extended:
        k=r['field_kernel']
        if (k['source_sha256']!=digest(Path('engine/fractal_extended.c')) or k['significand_bits']<64 or
                k['coordinate_inputs']!='binary64' or k['recurrence']!='C long double' or '-ffp-contract=off' not in k['flags'] or '-fno-fast-math' not in k['flags']):
            raise ValueError('unexpected extended-precision kernel provenance')
    z=receipt.parent/'zoom.json'
    if digest(z)!=r['zoom_trace_sha256']:
        raise ValueError('zoom trace bytes do not match render intake')
    math_qc=trace_audit(z,672*scale,enclosure_table,extended=extended)
    check_video(video,width,FPS,FRAMES)
    math_qc['certified_boundary_corrections']=audited_escape_pixels(video,receipt.parent,r,z)
    math_qc['native_visible_pixel_check']=panel_samples(video,receipt.parent,r,z,corrected=corrected)
    sound=check_audio(video,40*RATE)
    levels=loudness(video)
    if not -16<=levels['lufs_i']<=-14 or levels['dbtp']>-1:
        raise ValueError(f'decoded audio violates limits: {levels}')
    out.mkdir(parents=True,exist_ok=True)
    mobile=portrait_frames(video,out,frame_count=FRAMES,fps=FPS,holds=HOLDS,samples=SAMPLES,chosen=CHOSEN,formula_roi=(28,128,289,188),inspect_frame=inspect_frame)
    mobile['glyph_identity']=template_matches(r,receipt.parent,out,scale)
    mobile['text_identity']=text_templates(out,scale)
    sample=REVEAL*RATE//FPS
    if (r['score']['cue_frame'],r['score']['cue_pcm_sample'],r['score']['closing_frame'],r['score']['closing_pcm_sample'])!=(REVEAL,sample,39*FPS,39*RATE):
        raise ValueError('unverified score cue and closing time')
    stereo=pcm(video,2)
    proxy=proxy_pcm(video)
    with wave.open(str(score),'rb') as w:
        if (w.getframerate(),w.getnchannels(),w.getsampwidth(),w.getnframes())!=(RATE,2,2,40*RATE):
            raise ValueError('expected full original 40s 48kHz stereo PCM')
        source=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)
    correlations=[float(np.corrcoef(source[i*RATE:(i+1)*RATE,j],stereo[i*RATE:(i+1)*RATE,j])[0,1]) for i in range(40) for j in (0,1)]
    if not np.all(np.isfinite(correlations)) or min(correlations)<.95:raise ValueError('bad decoded stereo score region')
    x,y,w,h=r['panel_xywh']
    four=exact_native_crop(video,REVEAL-2,x,y,w,h,'rgb24',4).astype(np.int16)
    change=[float(np.abs(b-a).mean()) for a,b in zip(four,four[1:])]
    if change[1]<=max(.5,2*max(change[0],change[2])):
        raise ValueError(f'33s orbital boundary-to-relief cut not present: {change}')
    hit,mono=measure_cue(stereo,sample),measure_cue(proxy,sample)
    closing=measure_cue(stereo,39*RATE); tail=stereo[int(39.85*RATE):int(39.99*RATE)]
    tail_ratio=float(np.sqrt(np.mean(tail.astype(float)**2)))/closing['post_rms']
    if min(hit['increase_db'],mono['increase_db'],closing['increase_db'])<6 or tail_ratio>.12:
        raise ValueError('musical reveals or natural closing decay missing')
    cover=list(decoded_roi(video,(0,0,width,height),0,1))[0]
    Image.fromarray(cover).save(out/'cover.png')
    return dict(status=f'PASS_FULL_{width}_DECODE',sha256=digest(video),score_sha256=digest(score), math=math_qc,
                video=dict(width=width,height=height,fps=60,frames=FRAMES,exact_pts_grid=True),
                audio=sound,minimum_one_second_stereo_correlation=min(correlations),levels=levels,mobile_proxy=mobile,reveal_frame=REVEAL,
                reveal_pcm_sample=sample,scene_cut_rgb_mae=change,
                stereo_reveal=hit,band_limited_mono_reveal=mono,
                waveform_alignment=match_cue_waveform(source,stereo,sample,sample),
                closing=closing,tail_ratio=tail_ratio,physical_phone='NOT_RUN')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('video','receipt','score','out'):
        p.add_argument('--'+k,type=Path)
    p.add_argument('--prepare-intervals',type=Path,help='generate canonical numerical witness table independently of a film')
    p.add_argument('--interval-size',type=int,choices=(672,1344),default=1344,help='panel pixel width for --prepare-intervals')
    p.add_argument('--intervals',type=Path,help='reuse a digest-pinned table; defaults to adjacent enclosures.json if present, otherwise recomputes')
    a=p.parse_args()
    if a.prepare_intervals:print(prepare_intervals(a.prepare_intervals,a.interval_size))
    elif not all((a.video,a.receipt,a.score,a.out)):p.error('supply --video --receipt --score --out for a film audit')
    else:print(json.dumps(audit(a.video,a.receipt,a.score,a.out,a.intervals),indent=2))
