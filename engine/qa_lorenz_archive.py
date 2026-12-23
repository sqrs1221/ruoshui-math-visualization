"""Verify EP021 UHD historical VTK + static TeX edition; no threshold caption in this edition."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import subprocess
from pathlib import Path
import wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from engine.frame_checkpoint import digest
from engine.join_preview import check_audio
from engine.latex import compile_formula
from engine.lorenz_timeline import SHOTS, frame_state
from engine.qa_hopf_archive import hashes, packets
from engine.qa_lorenz_details import decoded_roi, fraction_cover, fraction_reference, match_cue_waveform
from engine.qa_lorenz_episode import numeric_grid
from engine.qa_lorenz_score import audit as score_audit
from engine.qa_portrait import portrait_frames
from engine.qa_seams import pcm

ROI=(28,132,289,190)
HOLDS=[(0,180,'F03'),(180,540,'F01'),(540,900,'F02'),(900,2700,'F03')]
CUTS=[180,540,900,1980,2520]
SAMPLES=[42,222,582,942,1259,1260,1594,2082,2699]
SCORE='8f08241c8fea569d709eb0086d9bbe8a8da6ef4d1d7122b764f3d12d3fb6cf1b'


def glyphs(out):
    refs={}
    for i,formula in enumerate(Path('episodes/EP021/formulas.tex').read_text().splitlines(),1):
        if i==3:formula=r'\begin{gathered}'+formula.replace(r',\qquad',r'\\')+r'\end{gathered}'
        ink=compile_formula(formula,out/f'F{i:02}.png').getchannel('A')
        scale=min(1472/ink.width,332/ink.height)
        layer=ink.resize(tuple(round(v*scale) for v in ink.size),Image.Resampling.LANCZOS)
        page=Image.new('L',(2160,3840));page.paste(layer,(952-layer.width//2,800))
        refs[f'F{i:02}']=np.asarray(page.resize((360,640),Image.Resampling.LANCZOS).crop(ROI))>130
    return refs


def cursor(rgb,f):
    _,_,n=frame_state(f,60,.005,7001)
    # Archived plot axes (x=78..414 in design width 540) and filled vertical gold cursor.
    expect=(78+336*n/7000)*2/3
    pix=rgb[420:452,49:280].astype(int)
    red,green,blue=pix.transpose(2,0,1)
    # The vertical rule is 8 UHD pixels and only 1.33 thumbnail pixels:
    # chroma-subsampling shares it between adjacent columns. Detect the bright
    # warm stroke by its combined R−B contrast, not a fixed narrow hue bin.
    # Demand at least 24 distinct rows in a 2-column strip; the unmarked graph
    # and axis are cool, and neither isolated warm specks nor a white rule pass.
    gold=(red>125)&(red>green+5)&(green>blue+7)&(red>blue+30)
    stripe=gold[:,:-1] | gold[:,1:]
    strength=stripe.sum(axis=0)
    # Break ties by integrated luminance of the detected stroke, not by x target.
    light=np.where(gold,red,0)
    col=int(np.argmax(strength*65536+(light[:,:-1]+light[:,1:]).sum(axis=0)))
    weights=light[:,col:col+2].sum(axis=0)
    x=49+col+(float(weights[1]/weights.sum()) if weights.sum() else 0.)
    if strength[col]<24 or abs(x-expect)>2:
        raise ValueError(f'missing/wrong distance cursor at frame {f}: x={x}, expected {expect}, rows={strength[col]}')
    return dict(frame=f,trajectory_sample=n,expected_proxy_x=expect,observed_column=x,rows=int(strength[col]))



def caption_matches(rgb,j):
    evidence={}
    for key,t,y,size,top,bottom in [
            ('headline',SHOTS[j][5],153,27,100,125),('subtitle',SHOTS[j][6],710,16,471,488),
            ('brand','三千弱水杂谈',735,15,488,500)]:
        ref=Image.new('L',(2160,(bottom-top)*6))
        font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',size*4,index=2)
        ImageDraw.Draw(ref).text((952,y*4-top*6),t,font=font,anchor='mt',fill=255)
        src=np.asarray(ref.resize((360,bottom-top),Image.Resampling.LANCZOS))>130
        pix=rgb[top:bottom].max(2)>120
        score=float((src&pix).sum()/max(1,(src|pix).sum()))
        if score<.60:raise ValueError(f'caption mismatch {key} in shot {j}: {score}')
        evidence[key]=dict(text=t,proxy_mask_iou=score)
    return evidence


def mobile(video,out,seams):
    edges=sorted(set(CUTS+[300,1080]+seams)-{0})
    selected=sorted(set(SAMPLES+[1593,1595])|{p+i for p in edges for i in (-2,-1,0,1)})
    seen=[]
    def inspect(f,rgb):
        row=cursor(rgb,f)
        seen.append((abs(row['observed_column']-row['expected_proxy_x']),row['rows']))
    result=portrait_frames(video,out,frame_count=2700,fps=60,holds=HOLDS,samples=selected,chosen=SAMPLES,formula_roi=ROI,inspect_frame=inspect)
    def im(p):return np.asarray(Image.open(out/f'decoded_mobile_{p:04}.png').convert('RGB'))
    refs=glyphs(out); ids=[]
    for (a,b,name),f in zip(HOLDS,(42,222,582,942)):
        pix=im(f)[ROI[1]:ROI[3],ROI[0]:ROI[2]].max(2)>145
        sims={k:float(np.count_nonzero(v&pix)/max(1,np.count_nonzero(v|pix))) for k,v in refs.items()}
        if max(sims,key=sims.get)!=name or sims[name]<.55: raise ValueError(f'wrong formula at {f}: {sims}')
        ids.append(dict(frame=f,expected=name,template_ious=sims))
    boundaries=[]
    for p in edges:
        ims=[im(i)[192:401,28:289].astype(float) for i in range(p-2,p+2)]
        diffs=[float(np.abs(b-a).mean()) for a,b in zip(ims,ims[1:])]
        if p not in CUTS and diffs[1]>max(.85,3*max(diffs[0],diffs[2])):raise ValueError(f'unexpected geometry jump {p}: {diffs}')
        boundaries.append(dict(frame=p,authored=p in CUTS,local_geometry_rgb_maes=diffs))
    return dict(**result,formula_identity=ids,boundaries=boundaries,all_frame_cursor=dict(frames=len(seen),max_error_proxy_px=max(x[0] for x in seen),min_gold_pixel_rows=min(x[1] for x in seen)),shot_text=[caption_matches(im(f),j) for j,f in enumerate((42,222,582,942,2082,2699))],cursor_checks=[cursor(im(f),f) for f in selected])


def audio(video,wav,d):
    if digest(wav)!=SCORE:raise ValueError('wrong kinetic music source')
    with wave.open(str(wav)) as w:
        if (w.getnframes(),w.getframerate(),w.getnchannels(),w.getsampwidth())!=(2160000,48000,2,2):raise ValueError('PCM format')
        src=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)
    track=check_audio(video,len(src)); decoded=pcm(video,2)
    corr=np.array([[np.corrcoef(x[:,c],y[:,c])[0,1] for c in (0,1)] for x,y in zip(np.split(src,45),np.split(decoded[:len(src)],45))])
    if not np.isfinite(corr).all() or corr.min()<.95:raise ValueError('score waveform mismatch')
    preset=dict(cue_frame=1594,cue_pcm_sample=1275200,closing_pcm_sample=44*48000)
    return dict(**score_audit(video,preset,d,full=True),track=track,source_sha256=SCORE,min_per_second_channel_correlation=float(corr.min()),
                cue_waveform=match_cue_waveform(src,decoded,1275200,1275200),visual_cue='distance plot cursor; no threshold caption')


def native_chart(video,out,d):
    # Seek to an integral second, then select by decoded frame (not rounded 26.57).
    poster=out/'native_1594.png'
    subprocess.run(['ffmpeg','-v','error','-xerror','-y','-threads','2','-ss','26','-i',str(video),
                    '-an','-filter_threads','1','-vf',r'select=eq(n\,34)','-frames:v','1','-threads','1',str(poster)],check=True)
    with Image.open(poster) as image:
        if image.size!=(2160,3840):raise ValueError('native screenshot size')
        rgb=np.array(image.convert('RGB'))
    _,_,n=frame_state(1594,60,.005,len(d))
    graph=np.log10(d);lo=min(-6.,float(graph.min())); hi=2.
    ref=Image.new('L',(1345,225))
    vertices=[(round(1344*i/(len(d)-1)),round(224*(hi-graph[i])/(hi-lo))) for i in range(0,len(d),10)]
    ImageDraw.Draw(ref).line(vertices,fill=255,width=4)
    ink=np.asarray(ref)>0; pixels=rgb[2504:2729,312:1657].max(2)>145
    # Omit the graph box and the moving cursor from the curve-only comparison.
    domain=np.ones_like(ink); domain[:5]=domain[-5:]=False;domain[:,:5]=domain[:,-5:]=False
    x=round(n/(len(d)-1)*1344);domain[:,x-6:x+7]=False
    iou=float((ink&pixels&domain).sum()/((ink|pixels)&domain).sum())
    if iou<.85:raise ValueError(f'decoded graph does not depict the audited Lorenz distances: {iou}')
    # Check the actual model-time label. This is a display rounded to two places,
    # not the sampled threshold time (21.560) or the video time (26.5666...).
    text=f't = {n*.005:05.2f}    log10 distance';lab=Image.new('L',(800,85))
    font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',48,index=2)
    ImageDraw.Draw(lab).text((0,0),text,font=font,fill=255)
    mask=np.asarray(lab)>145; actual=rgb[2416:2501,312:1112].max(2)>145
    clock_iou=float((mask&actual).sum()/(mask|actual).sum())
    if clock_iou<.85:raise ValueError(f'model clock label mismatch: {clock_iou}')
    return dict(frame=1594,plot_vertices=len(vertices),curve_mask_iou=iou,clock_label=text,
                clock_mask_iou=clock_iou,displayed_sample=n,displayed_sample_time=n*.005,
                adjacent_displayed_distances=[float(d[frame_state(f,60,.005,len(d))[2]]) for f in (1593,1594)],
                native_screenshot=poster.name,png_sha256=digest(poster))


def beta(prefix,out):
    # Check all 360 parameter frames against native-pitch ink from the exact
    # archived parameter segment, then authenticate these VCLs in the final film.
    stem=Path('episodes/EP021/formulas.tex').read_text().splitlines()[1]
    if stem!=r'\sigma=10,\quad\rho=28,\quad\beta=\frac83':raise ValueError('unexpected parameter formula')
    png=compile_formula(stem,out/'F02.png')
    ink=np.asarray(png.getchannel('A').resize((1472,270),Image.Resampling.LANCZOS))>=155
    parts=fraction_reference(ink); x0=int(.94*1472); xmin=952-1472//2
    parts={k:mask[:,x0:] for k,mask in parts.items()}
    minima=dict.fromkeys(parts,1.)
    for rgb in decoded_roi(prefix,(xmin+x0,800,xmin+1472,1070),0,360):
        for k,value in fraction_cover(rgb.max(2)>145,parts).items():minima[k]=min(minima[k],float(value))
    return dict(parameter_segment_sha256=digest(prefix),frames=360,global_half_open=[540,900],native_fraction_mask_minimum_coverage=minima)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('video',type=Path);p.add_argument('wav',type=Path);p.add_argument('out',type=Path);p.add_argument('trajectory',type=Path);p.add_argument('parameter_clip',type=Path);p.add_argument('clips',nargs='+',type=Path);a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    (a.out/'results.json').unlink(missing_ok=True)
    m=json.loads(Path('episodes/EP021/manifest.json').read_text())['native_4k_m237']
    if digest(a.clips[0])!=m['joined_preview']['sha256'] or digest(a.trajectory)!=m['trajectory_sha256']:raise ValueError('historical input mismatch')
    if digest(a.parameter_clip)!=json.loads(Path('episodes/EP021/manifest.json').read_text())['native_4k_m235']['sections'][0]['sha256']:
        raise ValueError('unexpected historical parameter clip')
    expected=sorted((540+i,h) for i,h in hashes(a.parameter_clip))
    if len(expected)!=360 or sorted((i,h) for i,h in hashes(a.video) if 540<=i<900)!=expected:
        raise ValueError('native parameter frames not preserved in final film')
    d,n=numeric_grid(a.trajectory);n.pop('badge_half_open');n['trajectory_sha256']=digest(a.trajectory)
    r=dict(video_sha256=digest(a.video),math=n,packets=packets(a.video,a.clips))
    def record(key,value):
        r[key]=value
        (a.out/'results.json').write_text(json.dumps(r,indent=2))
        print(key,'complete',flush=True)
    with ThreadPoolExecutor(max_workers=1) as pool:
        check=pool.submit(mobile,a.video,a.out,[s['first'] for s in r['packets']['segments']])
        record('native_beta',beta(a.parameter_clip,a.out/'native_beta'))
        record('audio',audio(a.video,a.wav,d))
        record('native_chart',native_chart(a.video,a.out,d))
        record('mobile_proxy',check.result())
    r.update(status='PASS_ARCHIVAL_VIDEO_PROXY',physical_device='NOT_RUN',formal_acceptance='NOT_CLAIMED',
             geometry='VTK',formula_backend='static TeX',score_bpm=144,
             limitations=['360×640 decoded proxy, not actual phone playback or platform UI.',
                          'Small tick labels and footer remain fine; automated mask checks do not certify visual artistry.',
                          'No on-screen threshold badge, no full-duration Sculta/Blender/Manim or audience test.'])
    (a.out/'results.json').write_text(json.dumps(r,indent=2))
if __name__=='__main__':main()
