"""Bind EP011's three native relief shots and all numerical panels to the decoded film.

Execute from the repository root. Inputs are local (including the original PCM);
nothing here synthesizes music, writes to the production cache or re-renders a shot.
"""
import argparse
from decimal import Decimal, localcontext, ROUND_FLOOR, ROUND_CEILING
import hashlib
import gzip
import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path
import struct
import subprocess
import zlib

import numpy as np
from PIL import Image
from engine.frame_checkpoint import atomic_json, digest
from engine.fractal_dyadic_witness import dyadic_escape
from engine.qa_fourier_blender import container_gate
from engine.qa_fractal_episode import stream_tick,audit, CHOSEN, INTERVAL_HASHES, caption_masks, caption_scores
from engine.qa_lorenz_blender_release import geometry_match
from engine.qa_mobile_playback import check, compare_frames

N=193
CENTER=(-.743643887,.131825904)
# Physical source rectangle divisible by three; separate from lower-third and equations.
BOX=(132,576,822,1266)
FIELD=(150,660,804,1242)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def read(p):
    return json.loads(p.read_text())

def finite_controls():
    lo=hi=Decimal(0); c=Decimal('.2501'); bounds={}
    for n in range(1,313):
        with localcontext() as ctx:
            ctx.prec=75; ctx.rounding=ROUND_FLOOR;lo=lo*lo+c
            ctx.rounding=ROUND_CEILING;hi=hi*hi+c
        if n<=311 and not hi<2:raise ValueError('late-escape upper enclosure failed')
        if n in (256,311,312):bounds[n]=[str(lo),str(hi)]
    if not lo>2:raise ValueError('late-escape lower enclosure failed')
    orbits={}
    for c in [-2,-1,1j,1+1j]:
        z=0j; track=[z]
        for _ in range(6):
            z=z*z+c;track.append(z)
            if z.real*z.real+z.imag*z.imag>4:break
        orbits[str(c)]=[[int(z.real),int(z.imag)] for z in track]
    controls={'-2':[[0,0],[-2,0]]+[[2,0]]*5,
              '-1':[[0,0],[-1,0],[0,0],[-1,0],[0,0],[-1,0],[0,0]],
              '1j':[[0,0],[0,1],[-1,1],[0,-1],[-1,1],[0,-1],[-1,1]],
              '(1+1j)':[[0,0],[1,1],[1,3]]}
    if orbits!=controls:raise ValueError('integer orbit controls differ')
    return dict(exact_gaussian_integer_orbits=orbits,c_0_2501_first_strict_escape=312,
                directed_decimal_enclosures=bounds,interval_precision_digits=75)

def surface_certificates(out):
    from engine.fractal import field
    result=[]
    for span in (.06,.008):
        counts,_=field(complex(*CENTER),span,N,256); axis=np.linspace(-span/2,span/2,N); used={};ref=[]
        for y in range(N):
            for x in range(N):
                ca=float(CENTER[0]+axis[x]); cb=float(CENTER[1]+axis[y]); actual=None
                for bits in (256,512,1024,2048):
                    actual=dyadic_escape(ca,cb,256,bits)
                    if actual is not None:break
                if actual is None or actual!=counts[y,x]:raise ValueError(('surface strict escape not proved',span,x,y,actual,counts[y,x]))
                used[bits]=used.get(bits,0)+1;ref.append(actual)
        result.append(dict(span=span,certified_counts=len(ref),outward_dyadic_bits=used,
                           u16_le_row_major_count_sha256=sha(np.asarray(ref,'<u2').tobytes()),limit=256))
    atomic_json(out/'surface-intervals.json',result);return result

def mesh_math():
    """Independent scalar Python complex recursion at every relief vertex vs producer.

    Hash the *actual* producer buffer for subsequent exact comparison with Blender's
    own vertex/colour/loop readback. The independent scalar numerical check compares
    heights with a tolerance, not unsuitable byte equality across arithmetic paths.
    """
    from engine.fractal import field
    from engine.fractal_relief import mesh_arrays
    reports=[]
    for span in [.06,.008]:
        xyz,tri,rgb,meta=mesh_arrays(complex(*CENTER),span)
        counts,_=field(complex(*CENTER),span,N,256)
        a=np.linspace(-span/2,span/2,N);axis=np.linspace(-2,2,N)
        vals=np.empty(N*N); cnt=np.empty(N*N,int)
        for i in range(N*N):
            c=complex(CENTER[0]+a[i%N],CENTER[1]+a[i//N]);z=0j;n0=0;s=256
            for n in range(1,257):
                z=z*z+c
                if abs(z)>2:
                    n0=n;s=n+1-math.log2(math.log(abs(z)));break
            vals[i]=.75*min(1,math.log1p(max(0,s))/math.log1p(256))
            cnt[i]=n0
        err=float(np.max(abs(vals-xyz[:,2])))
        if err>4e-6 or np.any(cnt!=counts.ravel()) or np.any(xyz[:,0]!=np.tile(axis,N)) or np.any(xyz[:,1]!=np.repeat(axis,N)):
            raise ValueError(('surface height / grid / first strict escape disagreement',span,err))
        a0=np.array([i for i in range(N*N) if i//N<N-1 and i%N<N-1])
        tri_ref=np.vstack([np.stack([a0,a0+1,a0+N+1],1),np.stack([a0,a0+N+1,a0+N],1)])
        if not np.array_equal(tri,tri_ref):raise ValueError('triangle winding / lattice topology differs')
        levels=[0,.28,.45,.62,.8,1];pal=[[5,16,33],[8,44,74],[16,111,140],[48,194,182],[248,191,90],[255,238,177]]
        expected=np.stack([np.interp(vals/.75,levels,[p[k] for p in pal]) for k in range(3)],1)
        expected[cnt==0]=[7,18,32]
        if np.max(abs(expected.astype(int)-rgb))>1:raise ValueError('escape-time palette mismatch')
        norm=rgb.astype(float)/255; rgba=np.ones((len(rgb),4),'<f4')
        rgba[:,:3]=np.where(norm<=.04045,norm/12.92,((norm+.055)/1.055)**2.4)
        reports.append(dict(**meta,first_escape_comparisons=len(cnt),height_max_absolute_error=err,
                   u16_le_row_major_count_sha256=sha(np.asarray(cnt,"<u2").tobytes()),
                   xyz_float32_sha256=sha(xyz.astype('<f4').tobytes()),triangles_int32_sha256=sha(tri_ref.astype('<i4').tobytes()),
                   rgb8_sha256=sha(rgb.tobytes()),linear_rgba_float32_sha256=sha(rgba.tobytes())))
    return reports

def preflight(out,intervals):
    if digest(intervals)!=INTERVAL_HASHES[672]:raise ValueError('certificate table does not describe this 672px grid')
    table=read(intervals)
    out.mkdir(exist_ok=True,parents=True)
    result=dict(strict_controls=finite_controls(),mesh_math=mesh_math(),certificate_table=dict(sha256=digest(intervals),
             rows=len(table['rows']),points=sum(len(row[-1]) for row in table['rows']),retries=table['retries']))
    atomic_json(out/'mathematical-preflight.json',result);return result

def coded_table():
    s=np.arange(256)/255;lin=np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4)
    return np.rint(255*np.where(lin<.018,4.5*lin,1.099*lin**.45-.099)).astype('uint8')

def proxy(image):
    return np.asarray(Image.fromarray(coded_table()[np.asarray(image.convert('RGB'))]).resize(
        (image.width//3,image.height//3),Image.Resampling.LANCZOS))

def expected_markers(f):
    if 120<=f<480:
        return [(140+round((.5+(r+.55)/3.25)*672-.5),584+round((.5-i/3.25)*672-.5)) for r,i in [(-1,0),(0,1),(1,1)]]
    if not 480<=f<900:raise ValueError('not a marker shot')
    result=[]
    for k,c in enumerate([complex(-1,0),1j,1+1j]):
        z=0j
        for _ in range(min((f-480)//47,6)):
            z=z*z+c
            if abs(z)>2:break
        result.append((140+422+int(35*z.real),584+146+224*k-int(35*z.imag)))
    return result

def decimal_pigment(row,x,y,*,precision=120):
    """Independent, high-precision scalar recurrence and palette evaluation.

    This is a second implementation for the sparse corrected inputs, not a substitute
    for the outward enclosure certificates. Recompute the point's stored binary64
    coordinate before entering Decimal, just as the native lattice is specified.
    """
    a,b=row['center']; span=row['span'];s=672
    c=Decimal.from_float(a+span*((x+.5)/s-.5))
    d=Decimal.from_float(b-span*((y+.5)/s-.5))
    with localcontext() as ctx:
        ctx.prec=precision
        u=v=Decimal(0)
        for n in range(1,row['limit']+1):
            u,v=u*u-v*v+c,2*u*v+d
            norm=u*u+v*v
            if norm<=4:continue
            nu=n+1-(norm.ln()/2).ln()/Decimal(2).ln()
            idx=min(4095,max(0,int((4095*(1+max(0,nu)).ln()/Decimal(513).ln()+Decimal('.5')).to_integral_value(rounding=ROUND_FLOOR))))
            # Palette is defined by a separate binary64 LUT on 4096 equally spaced stops.
            xx=np.linspace(0,1,4096)[idx]
            xk=[0,.24,.41,.56,.72,.87,1]
            palette=[[7,20,40],[16,49,77],[11,104,134],[37,163,164],[211,187,111],[249,171,78],[255,236,190]]
            return n,idx,[int(np.interp(xx,xk,ys)) for ys in zip(*palette)]
        return 0,None,[7,17,34]

def witness_decimal_check(trace_path,precision_folder,out,*,wait=False):
    """Independent decimal replay of every candidate, not just repaired fields.

    Can read the separate append-only witnesses as production advances or replay
    the portable compressed archive after delivery. Hash the canonical original
    JSON bytes in order to bind this pass to the final precision manifest.
    """
    import time
    rows=read(trace_path)['rows'];chain=hashlib.sha256();n=0;retried=0;matches=0
    packed=precision_folder/'witnesses.jsonl.gz'
    unpacked=precision_folder/'witnesses'
    stream=gzip.open(packed,'rt',encoding='utf-8') if not unpacked.exists() else None
    try:
        for row in rows:
            f=row['frame']
            if stream is None:
                p=unpacked/f'{f-900:04}.json';deadline=time.monotonic()+1800
                while wait and not p.exists() and time.monotonic()<deadline:time.sleep(1)
                raw=p.read_bytes(); cases=json.loads(raw)
            else:
                stored,cases=json.loads(next(stream))
                if stored!=f:raise ValueError('unordered precision-witness archive')
                raw=(json.dumps(cases,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
            chain.update(hashlib.sha256(raw).digest())
            for q in cases:
                if q['frame']!=f:raise ValueError('wrong witness frame')
                expected=q['count'],q['palette_index'],q['rgb']
                if decimal_pigment(row,q['x'],q['y'])!=expected:
                    retried+=1
                    if decimal_pigment(row,q['x'],q['y'],precision=320)!=expected:raise ValueError(('independent 320-digit candidate mismatch',f,q))
                n+=1
                if q['old_count']==q['count'] and q['old_rgb']==q['rgb']:matches+=1
        if stream is not None and stream.readline():raise ValueError('extra precision witness rows')
    finally:
        if stream is not None:stream.close()
    result=dict(frames=len(rows),compared=n,required_no_change=matches,corrections=n-matches,
                decimal_digits=120,retries_320_digits=retried,ordered_witness_files_sha256=chain.hexdigest())
    atomic_json(out/'all-candidate-independent.json',result);return result

def panel_data(p,f):
    with p.open('rb') as b:
        hl,=struct.unpack('<I',b.read(4))
        if not 0<hl<8192:raise ValueError('bad cached panel header')
        h=json.loads(b.read(hl)); pixels=zlib.decompress(b.read())
    r=h['row'];c=h['contract'];key=h['rgb_sha256']
    if len(pixels)!=672**2*3 or sha(pixels)!=key or c['frame']!=f or c['pixel_size']!=672 or c['precision']!='longdouble':
        raise ValueError('not actual native long-double panel '+str(f))
    if sha(json.dumps([c,r,key],sort_keys=True).encode())!=h['payload_sha256']:raise ValueError('panel payload mismatch')
    return h,np.frombuffer(pixels,'uint8').reshape((672,672,3))

def read_panel(p,f,row):
    h,arr=panel_data(p,f);r=h['row'];key=h['rgb_sha256']
    if row.get('rgb_sha256')!=key or any(row[k]!=v for k,v in r.items()):
        raise ValueError('cache vs final trace mismatch '+str(f))
    return key,arr

def audited_repairs(source,patched,manifest,trace,folder,refs):
    """Reconstruct every final raw raster from the immutable original and manifest.

    A separate 120-decimal-digit implementation evaluates every correction. Prove
    the threshold and colour again at all colour-changing / membership-changing
    points in the archived native reference frames. Do not assume that agreement
    between the two screening lanes rules out error everywhere else.
    """
    from engine.fractal_precision_audit import certified_pixel
    info=read(manifest);entries=info['frames']
    if [q['frame'] for q in entries]!=list(range(900,1980)):raise ValueError('precision survey has incomplete coverage')
    changed={};repairs=0;colour=0;classification=0;checks=0;raw_proofs=0;ref_hits=0;comparisons=0
    known={(1720,410,240):(0,431),(1791,494,285):(0,481),(1791,272,449):(0,487)}
    found=set()
    for record,row in zip(entries,trace):
        f=record['frame'];name=f'{f-900:04}.panel';head,original=panel_data(source/name,f)
        if digest(source/name)!=record['base_panel_sha256'] or digest(patched/name)!=record['panel_sha256']:raise ValueError('container identity changed '+str(f))
        if head['rgb_sha256']!=record['base_rgb_sha256']:raise ValueError('base colour identity changed '+str(f))
        if row['rgb_sha256']!=record['rgb_sha256']:raise ValueError('corrected colour identity differs '+str(f))
        if not isinstance(record['checked'],int) or record['checked']<len(record['corrections']):raise ValueError('invalid sensitivity coverage')
        checks+=record['checked'];base_count=round(head['row']['escape_fraction']*672**2); seen=set()
        signed_sentinels=head['row']['sentinels'].copy(); sent=head['contract']['xy']
        buf=original.copy() if record['corrections'] else original
        ref=None
        if f in refs:
            with Image.open(folder/f'frame_{f:04}.png') as im:ref=np.array(im.convert('RGB').crop((140,584,812,1256)))
        edits=record['corrections']
        if edits:
            from engine.fractal_extended import sample_points
            aa=[row['center'][0]+row['span']*((q['x']+.5)/672-.5) for q in edits]
            bb=[row['center'][1]-row['span']*((q['y']+.5)/672-.5) for q in edits]
            actual_old=sample_points(aa,bb,[row['limit']]*len(edits)).tolist()
            if actual_old!=[q['old_count'] for q in edits]:raise ValueError('old counts not from actual long-double recurrence')
        for q in edits:
            if q['frame']!=f:raise ValueError('correction identifies another window')
            x=q['x'];y=q['y'];n=q['count'];old=q['old_count'];rgb=q['rgb']
            if (x,y) in seen or not (0<=x<672 and 0<=y<672 and 0<=n<=row['limit']):raise ValueError('invalid/duplicate patch position')
            seen.add((x,y));old_rgb=buf[y,x].tolist()
            if old_rgb!=q['old_rgb'] or decimal_pigment(row,x,y)!=(n,q['palette_index'],rgb):raise ValueError(('precision result not independently reproduced',f,x,y))
            if (f,x,y) in known:
                if known[f,x,y]!=(old,n):raise ValueError('known false dark pixel not repaired')
                found.add((f,x,y))
            colour+=int(rgb!=old_rgb);classification+=int(bool(n)!=bool(old));repairs+=1
            if [x,y] in sent:signed_sentinels[sent.index([x,y])]=n
            base_count+=int(n!=0)-int(old!=0);buf[y,x]=rgb
            changed.setdefault(f,[]).append((x,y,rgb))
            if ref is not None and (rgb!=old_rgb or bool(n)!=bool(old)):
                if certified_pixel(row,x,y,dps=q.get('digits',160))!=(n,q['palette_index'],rgb):raise ValueError('reference point directed enclosure did not reproduce')
                raw_proofs+=1
                # Badge and its rounded corners occupy x<=385,y<=59; it is a display overlay.
                if x>385 or y>59:
                    ref_hits+=1
                    if ref[y,x].tolist()!=rgb:raise ValueError('corrected pixel not actually present in native video input')
        if row['sentinels']!=signed_sentinels or int(round(row['escape_fraction']*672**2))!=base_count:
            raise ValueError('corrected sample/fraction inconsistent')
        if sha(buf.tobytes())!=row['rgb_sha256']:raise ValueError('sparse-replayed RGB differs from complete final raster')
        comparisons+=1
    if found!=set(known):raise ValueError('did not independently identify all three known classification repairs')
    return changed,dict(manifest_sha256=digest(manifest),screened_frames=comparisons,screened_lattice_samples=comparisons*672**2,
                        sensitive_candidates=checks,independently_checked_corrections=repairs,colour_changes=colour,classification_changes=classification,
                        reference_pixels_repeated_with_outward_intervals=raw_proofs,visible_native_reference_hits=ref_hits,
                        known_false_unescaped_points_repaired=len(found),scope='Finite precision screen only. Agreement of the two lanes is not a proof of every pixel.')
def source_contract(geom,probe,glb,checks):
    job=read(geom/'job.json');rr=read(geom/'report.json');pr=read(probe.with_suffix('.json'))
    files=[Path('engine')/n for n in ('fractal.py','fractal_relief.py','blender_fractal_relief.py')]+[probe,probe.with_suffix('.json'),glb]
    if job['sources']!={p.name:digest(p) for p in files} or (job['start'],job['stop'],job['width'],job['height'],job['fps'],job['engine'])!=(0,540,1080,1920,60,'CYCLES'):raise ValueError('Blender render identification')
    if not rr['native'] or rr['job_sha256']!=digest(geom/'job.json') or rr['renderer']!='Blender Cycles CPU' or rr['panel_xywh']!=[140,584,672,672]:raise ValueError('Blender geometry report not native')
    if pr['source_glb_sha256']!=digest(glb) or rr['sculta_sha256']!=digest(glb) or pr['probe_png_sha256']!=digest(probe) or rr['probe_sha256']!=digest(probe) or (pr['vertices'],pr['faces'])!=(482,960):raise ValueError('unbound Sculta sphere mesh')
    if len(rr['meshes'])!=2:raise ValueError('missing surface')
    for old,new in zip(rr['meshes'],checks):
        for k,v in old.items():
            if k not in new or v!=new[k]:raise ValueError(('numeric Blender readback did not bind',k))
        if not all(k in old for k in ['xyz_float32_sha256','triangles_int32_sha256','linear_rgba_float32_sha256','rgb8_sha256']):raise ValueError('missing surface readback')
    rows=rr['frames']
    if len(rows)!=540 or [r['global_frame'] for r in rows]!=list(range(120))+list(range(1980,2400)):raise ValueError('f0–119/1980–2399 required')
    return rows

def inspectors(geom,probe,cache,rows,trace):
    out=dict(relief=[],field=[],markers=[],parameter_canvas=[],silhouette=[],highlights=[],captions=[])
    masks=caption_masks(1)
    keys={}; hash_seq=hashlib.sha256(); dynamics={'last':None,'first':None,'max_change_area':0.,'max_mean':0.,'loop':None}
    x0,y0,x1,y1=BOX
    Y,X=np.ogrid[y0:y1,x0:x1]; g=np.exp(-(((X-445)/445)**2+((Y-947)/640)**2))
    bg=Image.fromarray(np.stack([6+9*g,13+18*g,26+26*g],axis=-1).astype('uint8')).convert('RGBA')
    with Image.open(probe) as im:marker=im.crop(im.getchannel('A').getbbox()).resize((22,22),Image.Resampling.LANCZOS)
    # Probe-recognition interior only; arbitrary unknown text/terrain behind sprite is not part of it.
    rr=np.asarray(marker);alpha=rr[:,:,3]
    if marker.mode!='RGBA' or np.sum(alpha>=250)<180:raise ValueError('empty Sculta marker')
    from engine.fractal_relief import mesh_arrays
    meshes={span:mesh_arrays(complex(*CENTER),span)[0] for span in (.06,.008)}
    def frame(f,img):
        # Engineering signal statistic, not a clinical flashing-safety certification.
        lum=(img[:,:,0].astype(np.int32)*54+img[:,:,1].astype(np.int32)*183+img[:,:,2].astype(np.int32)*19)>>8
        if f:
            delta=np.abs(lum-dynamics['last'])
            dynamics['max_change_area']=max(dynamics['max_change_area'],float(np.mean(delta>=64)))
            dynamics['max_mean']=max(dynamics['max_mean'],float(np.mean(delta)))
        dynamics['last']=lum
        if f==0:dynamics['first']=img[192:422,44:274].copy()
        if f==2399:dynamics['loop']=geometry_match(dynamics['first'],img[192:422,44:274])
        shot_ix=int(np.searchsorted([120,480,900,1980,2160],f,side='right'))
        glyphs=caption_scores(img,masks[shot_ix])
        out['captions'].extend([v['decoded_mask_iou'] for v in glyphs.values()])
        if f<120 or f>=1980:
            i=f if f<120 else f-1860;r=rows[i];p=geom/r['path']
            start,end,shot,span,e0,e1,a0,a1=(0,119,0,.008,40,63,-22,6) if f<120 else ((1980,2159,4,.06,43,55,-16,9) if f<2160 else (2160,2399,5,.008,58,40,9,-22))
            q=(1-math.cos(math.pi*(f-start)/(end-start)))/2
            if (r['frame'],r['global_frame'],r['sample'],r['model_time'],r['shot'],r['world_span'],r['path'])!=(i,f,i,i/60,shot,span,f'geometry_{i:04}.png') or max(abs(r['elevation_deg']-e0-(e1-e0)*q),abs(r['azimuth_deg']-a0-(a1-a0)*q))>1e-10 or digest(p)!=r['sha256']:raise ValueError(('geometry input / state differs',f))
            with Image.open(p) as im:
                if im.mode!='RGBA' or im.size!=(1080,1920):raise ValueError('not native transparent source')
                al=im.getchannel('A');b=al.getbbox()
                if not b or not (140<b[0]<b[2]<812 and 584<b[1]<b[3]<1256):raise ValueError(('alpha outside panel or clipped',f,b))
                # Orthographic silhouette extrema given the independently projected mathematical mesh.
                e=math.radians(r['elevation_deg']);a=math.radians(r['azimuth_deg']);xyz=meshes[span]-np.asarray(r['focal'])
                h=xyz[:,0]*math.cos(a)+xyz[:,1]*math.sin(a)
                v=-xyz[:,0]*math.sin(e)*math.sin(a)+xyz[:,1]*math.sin(e)*math.cos(a)+xyz[:,2]*math.cos(e)
                pix=672/r['panel_ortho_scale']; bb=[476+pix*h.min(),920-pix*v.max(),476+pix*h.max(),920-pix*v.min()]
                silhouette=max(abs(bb[k]-b[k]) for k in range(4));out['silhouette'].append(float(silhouette))
                if silhouette>2.5:raise ValueError(('mesh extrema miss Blender silhouette',f,b,bb))
                base=bg.copy();base.alpha_composite(im.crop(BOX),(0,0));expected=proxy(base)
            actual=img[y0//3:y1//3,x0//3:x1//3]
            out['relief'].append(geometry_match(expected,actual))
            # Report (do not infer material or mathematical height from clipped colours).
            opaque=np.asarray(al.crop(BOX).resize((230,230),Image.Resampling.BILINEAR))>245
            painted=actual[opaque]
            out['highlights'].append([np.mean(painted.max(1)>=253),np.mean(painted.min(1)>=250),
                           len(np.unique((painted@np.array([.2126,.7152,.0722])).astype('uint8')))])
        elif f>=900:
            key,panel=read_panel(cache/f'{f-900:04}.panel',f,trace[f-900]);hash_seq.update(bytes.fromhex(key))
            x,y,X,Y=FIELD;exp=proxy(Image.fromarray(panel[y-584:Y-584,x-140:X-140]))
            out['field'].append(geometry_match(exp,img[y//3:Y//3,x//3:X//3]))
        else:
            if f<480:
                # Fixed unexplained terrain on a diagram would still pass a valid marker;
                # check its numerical window too, away from the axes/labels and gold markers.
                if 'map' not in keys:
                    _,raw=read_panel(cache/'0000.panel',900,trace[0])
                    x,y,X,Y=(210,780,330,900)
                    keys['map']=proxy(Image.fromarray(raw[y-584:Y-584,x-140:X-140]))
                out['parameter_canvas'].append(geometry_match(keys['map'],img[260:300,70:110]))
            for x,y in expected_markers(f):
                # Generate a coded, phase-correct 3:1 reference on a neutral backing; only compare opaque interior.
                left=(x-18)//3*3;top=(y-18)//3*3
                tag=(x-left,y-top)
                if tag not in keys:
                    tile=Image.new('RGBA',(39,39),(11,25,40,255));tile.alpha_composite(marker,(tag[0]-11,tag[1]-11))
                    mask=Image.new('L',(39,39));mask.paste(marker.getchannel('A'),(tag[0]-11,tag[1]-11))
                    keys[tag]=(proxy(tile), np.asarray(mask.resize((13,13),Image.Resampling.LANCZOS))>=250)
                exp,mask=keys[tag]; obs=img[top//3:top//3+13,left//3:left//3+13];coef=np.array([.2126,.7152,.0722])
                ref=exp[mask]@coef;got=obs[mask]@coef;corr=float(np.corrcoef(ref,got)[0,1]);mae=float(abs(ref-got).mean())
                if len(ref)<15 or not math.isfinite(corr) or corr<.75 or mae>19:raise ValueError(('decoded Sculta sphere interior does not match',f,(x,y),corr,mae))
                out['markers'].append((corr,mae))
    def summary():
        stats={}
        for key,n in [('relief',540),('field',1080),('markers',2340),('parameter_canvas',360)]:
            scores=np.array(out[key])
            if len(scores)!=n:raise ValueError((key,n,len(scores)))
            stats[key]=dict(comparisons=n,correlation_min=float(scores[:,0].min()),mae_max=float(scores[:,1].max()))
        clips=np.array(out['highlights'])
        stats.update(decoded_motion=dict(maximum_canvas_fraction_luma_delta_ge_64=dynamics['max_change_area'],
              largest_frame_to_frame_mean_abs_luma_change_8bit=dynamics['max_mean'],closing_to_opening_artwork_corr_mae=dynamics['loop'],
              scope='Whole-canvas frame-to-frame engineering signal only; no medical or platform flash-safety certification.'),
                     checked_title_caption_brand_masks=len(out['captions']),minimum_decoded_caption_ink_iou=min(out['captions']),
                     minimum_caption_font_em_at_360=min(entry[4] for shot in masks for entry in shot),
                     relief_silhouette_sides=540*4,max_silhouette_difference_px=max(out['silhouette']),
                     relief_opaque_decoded_pixels=dict(worst_fraction_one_or_more_channels_ge_253=float(clips[:,0].max()),
                         worst_fraction_all_channels_ge_250=float(clips[:,1].max()),minimum_distinct_8bit_lumas=int(clips[:,2].min())),
                     ordered_cached_raw_rgb_hashes_sha256=hash_seq.hexdigest(),
                     scope='Cycles illuminated 193×193 finite-escape fields in 3 relief shots. Source luma confirms same image, not exact hue-height calibration. 672×672 panels native; 780 marker frames use separate Sculta/Cycles annotation. Full geometry-source checks do not imply formal art acceptance.')
        return stats
    return frame,summary

def decoded_repairs(film,manifest,out):
    """Directly observe every unmasked corrected RGB at its native decoded pixel/PTS.

    Small colour-bin differences can vanish in lossy coding; for large changes,
    including false-dark/false-bright flips, the movie must retain their direction.
    It is not enough for a frame to have a generally similar Mandelbrot texture.
    """
    from fractions import Fraction
    frames=read(manifest)['frames'];tick=stream_tick(film)
    stamps=[Fraction(f,60)/tick for f in range(900,1980)]
    if any(p.denominator!=1 for p in stamps):raise ValueError('off-grid zoom expected PTS')
    pts=[int(p) for p in stamps]; log=out/'corrected-luma.showinfo'
    vf=f'select=between(pts\\,{pts[0]}\\,{pts[-1]}),crop=672:672:140:584:exact=1,format=gray,showinfo'
    cmd=['ffmpeg','-v','info','-xerror','-copyts','-ss','14.95','-threads','2','-i',str(film),'-an',
         '-filter_threads','1','-vf',vf,'-frames:v','1080','-fps_mode','passthrough','-pix_fmt','gray','-threads','1','-f','rawvideo','-']
    records=[];hidden=0;strong=0;lut=coded_table();coef=np.array([.2126,.7152,.0722])
    with log.open('wb') as err,subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=err) as dec:
        for record in frames:
            f=record['frame'];native=dec.stdout.read(672*672)
            if len(native)!=672*672:raise ValueError('truncated full-resolution luma plane')
            actual=np.frombuffer(native,np.uint8).reshape(672,672)
            for q in record['corrections']:
                x,y=q['x'],q['y']
                if q['old_rgb']==q['rgb']:continue
                if 7<=x<=385 and 7<=y<=59:hidden+=1;continue # conservatively omit entire rounded badge bbox
                old=float(lut[q['old_rgb']]@coef);new=float(lut[q['rgb']]@coef);v=int(actual[y,x])
                if abs(new-old)>=50:
                    strong+=1
                    if abs(v-new)>=abs(v-old):raise ValueError(('actual MP4 still shows the old high-contrast state',f,x,y,v,old,new))
                records.append(dict(frame=f,x=x,y=y,decoded_luma=v,base_luma=old,repaired_luma=new))
        if dec.stdout.read(1) or dec.wait():raise ValueError('extra / failed full-resolution luma decode')
    observed=[int(v) for v in re.findall(rb'\bn:\s*\d+\s+pts:\s*(-?\d+)',log.read_bytes())]
    if observed!=pts:raise ValueError('native correction inspection did not observe all exact PTS')
    err=np.array([abs(r['decoded_luma']-r['repaired_luma']) for r in records]); wanted={(1720,410,240),(1791,494,285),(1791,272,449)}
    examples=[r for r in records if (r['frame'],r['x'],r['y']) in wanted]
    if len(examples)!=3 or not strong:raise ValueError('all three false-dark exemplars must be visible')
    full=out/'decoded-corrected-samples.json';atomic_json(full,records)
    return dict(frames=1080,visible_corrected_pixels=len(records),conservatively_badge_masked=hidden,
                contrast_swings_ge_50_correct=strong,maximum_abs_luma_error=float(err.max()),mean_abs_luma_error=float(err.mean()),
                p95_abs_luma_error=float(np.percentile(err,95)),false_dark_demonstrations=examples,
                all_measurements_sha256=digest(full),scope='Decoded native luma, not exact RGB. Small bin differences may disappear in AVC; all large visible swings must remain on the corrected side.')

def publication_formulas(folder,info):
    """Inspect emitted vectors, embedded fonts and native glyph layout, not just successful logs."""
    expected=[r'z_0=0,\qquad z_{n+1}=z_n^2+c',
              r'|z_n|>2\ \Longrightarrow\ |z_k|\to\infty\quad(k\to\infty)',
              r'\mathcal M=\{c\in\mathbb C:\sup_{n\geq0}|z_n|<\infty\}']
    if [r['tex'] for r in info]!=expected:raise ValueError('audited defining equations changed')
    proofs=[]
    for i,record in enumerate(info,1):
        key=f'F{i:02}';pdf=folder/(key+'.pdf')
        details=subprocess.check_output(['pdfinfo',str(pdf)],text=True)
        fonts=subprocess.check_output(['pdffonts',str(pdf)],text=True).splitlines()[2:]
        if not re.search(r'^Pages:\s+1\s*$',details,re.MULTILINE) or not fonts:
            raise ValueError('equation must be an actual one-page PDF with fonts')
        if any(line.split()[-5]!='yes' for line in fonts):raise ValueError('equation PDF font is not embedded')
        svg=ET.parse(folder/(key+'-manim.svg')).getroot()
        paths=sum(n.tag.rsplit('}',1)[-1]=='path' and bool(n.get('d')) for n in svg.iter())
        if paths<3:raise ValueError('no substantial vector formula')
        dw,dh=record['display_size']
        with Image.open(folder/(key+'-manim.png')) as im:
            mask=im.getchannel('A').resize((dw,dh),Image.Resampling.LANCZOS).point(lambda x:255 if x>=100 else 0)
            box=mask.getbbox()
        lo=box[3]-box[1] if box else 0
        if not box or lo<45 or dw>.95*1080*(.8-.08):raise ValueError('native formula too small, too wide or empty')
        proofs.append(dict(formula=key,source=expected[i-1],embedded_fonts=len(fonts),vector_paths=paths,
                         native_display_px=[dw,dh],glyph_ink_bbox_local_px=box,ink_height_px=lo))
    return proofs

def verify(film,geom,cache,probe,glb,score,out,intervals,chromium,base_cache,manifest):
    receipt=film.parent/'report.json';r=read(receipt)
    if not manifest or not base_cache or r.get('precision_screen',{}).get('manifest_sha256')!=digest(manifest):
        raise ValueError('final film must identify the complete independently screened correction manifest')
    math_result=preflight(out,intervals)
    table=out/'surface-intervals.json'
    certs=surface_certificates(out) if not table.exists() else read(table)
    if digest(table)!='1a7dd0cfdfe89b41afc5566cc2df90c6f7b7773b5813ae0410682865aeb3c87e' or len(certs)!=2 or any(a['span']!=b['span'] or a['certified_counts']!=N*N or sum(a['outward_dyadic_bits'].values())!=N*N or a['u16_le_row_major_count_sha256']!=b['u16_le_row_major_count_sha256'] for a,b in zip(certs,math_result['mesh_math'])):
        raise ValueError('all terrain-vertex escape counts must match the outward certificate table')
    math_result['terrain_all_vertex_dyadic_certificates']=certs
    hp=out/'relief-height-certificate.json'
    if not hp.exists():
        from engine.qa_fractal_relief_heights import audit as terrain_height_audit
        atomic_json(hp,terrain_height_audit())
    if digest(hp)!='8046625929d8ea28050c93d3a1ac63dac570c6c95732e7bb64c2c74458531155':
        raise ValueError('height enclosure table differs from canonical result')
    heights=read(hp)
    if heights['height_tolerance']!=5e-6 or len(heights['surfaces'])!=2 or any(row['vertices']!=N*N or row['xyz_float32_sha256']!=mesh['xyz_float32_sha256'] or row['max_abs_height_error_upper']>5e-6 for row,mesh in zip(heights['surfaces'],math_result['mesh_math'])):
        raise ValueError('not all 74,498 stored Blender surface heights bound to their enclosures')
    math_result['terrain_height_enclosures']=heights
    rows=source_contract(geom,probe,glb,math_result['mesh_math'])
    from engine.sculta_asset import load_node
    _,topology=load_node(glb)
    if (topology['vertices'],topology['triangles'],topology['watertight'],topology['sha256'])!=(482,960,True,'ab27c5dc1c487249b2827723bb8d1b5e35657cdce0afb44f879beb327f42ef99'):
        raise ValueError('Sculta marker topology/identity differs')
    topology.pop('radius_scene',None)  # diagnostic VTK display size is not part of this film
    math_result['sculta_marker_topology']=topology
    binding=r['geometry']
    if binding['job_sha256']!=digest(geom/'job.json') or binding['report_sha256']!=digest(geom/'report.json') or binding['sha256_sequence']!=sha(''.join(row['sha256'] for row in rows).encode('ascii')) or binding['scale']!=1:
        raise ValueError('composition is not signed to these exact native plates')
    if r['meshes']!=read(geom/'report.json')['meshes'] or r['probe']!=read(probe.with_suffix('.json')):
        raise ValueError('captioned compositor did not bind the inspected mesh or marker')
    for f in r['reference_frames']:
        if r['reference_sha256'][str(f)]!=digest(film.parent/f'frame_{f:04}.png'):raise ValueError('raw reference altered: '+str(f))
    trace=read(film.parent/'zoom.json')['rows']
    changed,repair_report=audited_repairs(base_cache,cache,manifest,trace,film.parent,set(r['reference_frames']))
    casefile=out/'all-candidate-independent.json'
    whole=read(casefile) if casefile.exists() else witness_decimal_check(film.parent/'zoom.json',manifest.parent,out)
    m=read(manifest)
    if (whole['frames'],whole['compared'],whole['corrections'],whole['ordered_witness_files_sha256'])!=(1080,m['totals']['candidates'],m['totals']['corrections'],m['ordered_witness_files_sha256']):
        raise ValueError('independent all-candidate check does not bind to the final precision manifest')
    repair_report['whole_witness_independent_recurrence']=whole
    dp=manifest.parent/'dyadic-confirmation.json'
    if dp.exists():oracle=read(dp)
    else:
        from engine.fractal_dyadic_witness import check as check_dyadic
        oracle=check_dyadic(film.parent/'zoom.json',manifest,out/'dyadic-confirmation.json')
    if oracle['manifest_sha256']!=digest(manifest) or oracle['rows']!=whole['corrections'] or sum(oracle['successful_precision_bits'].values())!=whole['corrections']:
        raise ValueError('fixed-point proof must bind every correction to the manifested coordinates')
    repair_report['every_correction_second_outward_proof']=oracle
    inspect,summary=inspectors(geom,probe,cache,rows,trace)
    result=audit(film,receipt,score,out,intervals,extended=True,inspect_frame=inspect,corrected=changed)
    repair_report['actual_encoded_native_correction_pixels']=decoded_repairs(film,manifest,out)
    result.update(adaptive_precision=repair_report,container=container_gate(film,frames_expected=2400),source_to_decode=summary(),mesh_preflight=math_result,
                  browser=check(film,out/'browser',chromium.resolve(),fps=60,frames=2400,markers=CHOSEN,native_width=1080),
                  formal_art_acceptance='NOT_RUN',physical_device='NOT_RUN')
    result['formula_publication']=publication_formulas(film.parent,r['formulas'])
    result['browser_comparison']=compare_frames(out/'browser',out)
    stream,=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0','-show_entries',
                   'stream=codec_name,profile,sample_rate,channels,channel_layout','-of','json',str(film)]))['streams']
    if (stream['codec_name'],stream['profile'],stream['sample_rate'],stream['channels'],stream['channel_layout'])!=('aac','LC','48000',2,'stereo'):
        raise ValueError('distribution audio must be AAC-LC, 48 kHz, two-channel stereo')
    result['audio']['codec']=stream
    import wave
    from engine.qa_seams import pcm
    from engine.qa_lorenz_details import match_cue_waveform
    with wave.open(str(score),'rb') as wavefile:
        original=np.frombuffer(wavefile.readframes(wavefile.getnframes()),'<i2').reshape(-1,2)
    encoded=pcm(film,2)
    result['six_audio_windows']={str(t):match_cue_waveform(original,encoded,t*48000,t*48000) for t in (1,8,16,24,33,39)}
    atomic_json(out/'qa.json',result)
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ['film','geom','cache','probe','glb','score','out','intervals','chromium','base-cache','manifest']:ap.add_argument('--'+name,type=Path)
    ap.add_argument('--preflight',action='store_true');ap.add_argument('--surface-certificates',action='store_true');a=ap.parse_args()
    if a.surface_certificates:
        print(surface_certificates(a.out))
    elif a.preflight:
        print(preflight(a.out,a.intervals))
    else:
        verify(a.film,a.geom,a.cache,a.probe,a.glb,a.score,a.out,a.intervals,a.chromium,a.base_cache,a.manifest)
