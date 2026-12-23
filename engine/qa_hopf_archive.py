"""Independent audit of native EP008 H.264 archival joins (never a Blender claim)."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess
import wave
import numpy as np
from PIL import Image
from engine.color_pipeline import assert_metadata
from engine.frame_checkpoint import digest
from engine.join_preview import check_audio, video_info
from engine.lorenz_score import RATE,loudness
from engine.qa_lorenz_details import match_cue_waveform
from engine.qa_lorenz_score import measure_cue,proxy_pcm
from engine.qa_seams import pcm
from engine.qa_portrait import portrait_frames
from engine.episode_formula import compile_layer
from engine.qa_hopf_topology import audit as disk_audit
from engine.hopf import verify

CUTS=[180,540,900,1260,1620,2040,2520]
HOLDS=[(0,180,'F05'),(180,540,'F01'),(540,900,'F02'),(900,1260,'F03'),(1260,1620,'F04'),(1620,2700,'F05')]
ROI=(28,126,286,193)
SCORE='a894bbdec552e7b103e5ee10545b288f87879e09db6a1952c0be0aa09988190c'

def hashes(path):
    """Hash all length-prefixed VCL NALs per packet; container SPS/PPS insertion is harmless."""
    s=video_info(path)
    if (s['width'],s['height'],s['codec_name'],s['pix_fmt'])!=(2160,3840,'h264','yuv420p'):
        raise ValueError('not native portrait UHD AVC')
    assert_metadata(s)
    nb=int(s['nal_length_size'])
    rows=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_packets','-show_entries','packet=pts,duration,pos,size','-of','json',str(path)]))['packets']
    tick=Fraction(s['time_base'])
    if sorted(int(p['pts'])*tick for p in rows)!=[Fraction(i,60) for i in range(len(rows))] or any(int(p['duration'])*tick!=Fraction(1,60) for p in rows):
        raise ValueError('packet PTS or durations not on expected grid')
    result=[]
    with open(path,'rb') as f:
        for p in rows:
            f.seek(int(p['pos'])); data=f.read(int(p['size'])); offset=0; acc=hashlib.sha256(); slices=0
            while offset<len(data):
                n=int.from_bytes(data[offset:offset+nb],'big'); offset+=nb
                if n==0 or offset+n>len(data): raise ValueError('malformed AVCC length')
                if 1 <= (data[offset] & 31) <= 5:
                    acc.update(n.to_bytes(4,'big'));acc.update(data[offset:offset+n]);slices+=1
                offset+=n
            if not slices:raise ValueError('packet contains no coded slice')
            result.append((int(int(p['pts'])*tick*60),acc.hexdigest()))
    return result

def packets(video,clips):
    entries=[]; seq=[]; cursor=0
    for clip in clips:
        rows=hashes(clip); seq.extend((i+cursor,h) for i,h in rows)
        entries.append(dict(first=cursor,stop=cursor+len(rows),sha256=digest(clip)));cursor+=len(rows)
    if cursor!=2700 or seq!=hashes(video):raise ValueError('archival H.264 slice sequence mismatch')
    return dict(segments=entries,coded_pictures=cursor,vcl_digest=hashlib.sha256(bytes.fromhex(''.join(h for _,h in seq))).hexdigest())

def math_receipts(clips):
    c,b,m=verify()
    src=Path('episodes/EP008/formulas.tex').read_text().splitlines()
    manifest=json.loads(Path('episodes/EP008/manifest.json').read_text())
    pinned={s['sha256']:s for k,g in manifest.items() if k.startswith('native_4k_') for s in g.get('sections',[])}
    geometry='9edb854c221eb3b45c2e7883e65a018cf54d155f3a0ab4a5c49f327a22332d4a'
    cursor=0; archives=0; direct=0; geometry_hash_missing=[]
    for clip in clips:
        # Prefer unchanged original receipt, where the reconstructed folder has one.
        rfile=clip.parent/'original-report.json'
        if rfile.exists():archives+=1
        else:rfile=clip.parent/'report.json'
        r=json.loads(rfile.read_text())
        start,end=map(Fraction,map(str,r.get('source_interval') or r['interval']))
        if (start*60!=cursor or (end-start)*60!=r['frames'] or r['sha256']!=digest(clip)
            or ('fibers_sha256' in r and r['fibers_sha256']!=geometry) or [x['tex'] for x in r['formulas']]!=src):
            raise ValueError('source receipt does not authenticate the interval, math data or formulas')
        if rfile.name=='original-report.json':
            pin=pinned.get(r['sha256'],{})
            if (pin.get('report_sha256')!=digest(rfile) or pin.get('interval')!=[float(start),float(end)]
                    or pin.get('frames')!=r['frames'] or pin.get('bytes')!=clip.stat().st_size):
                raise ValueError('historical clip/receipt not identified at this interval by repository manifest')
        if 'fibers_sha256' not in r:geometry_hash_missing.append([float(start),float(end)])
        np.testing.assert_allclose(r['math']['links'],m['links'],rtol=0,atol=1e-11)
        cursor+=r['frames']
        asset=clip.parent/'fibers.npz'
        if asset.is_file():
            if digest(asset)!=geometry:raise ValueError('geometry not from recorded source')
            with np.load(asset,allow_pickle=False) as f:
                np.testing.assert_allclose(f['curves'],c,rtol=0,atol=1e-13)
                np.testing.assert_allclose(f['base'],b,rtol=0,atol=1e-13)
            direct+=1
    if cursor!=2700 or not direct:raise ValueError('incomplete geometry provenance')
    return dict(gauss=m,disk=disk_audit(c),geometry_sha256=geometry,archived_original_receipts=archives,
                receipts_compared=len(clips),geometry_assets_read=direct,original_geometry_hash_unrecorded_intervals=geometry_hash_missing)

def audio(video,wav):
    if digest(wav)!=SCORE:raise ValueError('source is not original EP008 kinetic master')
    with wave.open(str(wav)) as w:
        if (w.getframerate(),w.getnframes(),w.getnchannels(),w.getsampwidth())!=(48000,2160000,2,2):raise ValueError('PCM format')
        src=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)
    decoded=pcm(video,2); mono=proxy_pcm(video); levels=loudness(video)
    cue=34*RATE
    changes=[measure_cue(stream,cue) for stream in (decoded,mono)]
    if min(x['increase_db'] for x in changes)<6 or not -16<=levels['lufs_i']<=-14 or levels['dbtp']>-1:raise ValueError(f'score gate {levels} {changes}')
    # Compare every second, separately for left/right; six transient windows also test lag.
    corr=[]
    for t in range(45):
        y=slice(t*RATE,(t+1)*RATE)
        corr.append([float(np.corrcoef(src[y,j],decoded[y,j])[0,1]) for j in (0,1)])
    if not np.isfinite(corr).all() or np.min(corr)<.95: raise ValueError('missing, swapped or unrelated score region')
    return dict(track=check_audio(video,len(src)),sha256=SCORE,levels=levels,accent=changes,
                min_per_second_stereo_correlation=float(np.min(corr)),
                waveform=[dict(second=t,**match_cue_waveform(src,decoded,t*RATE,t*RATE)) for t in (1,8,16,24,34,44)])

def reference(out):
    tex=Path('episodes/EP008/formulas.tex').read_text().splitlines()
    refs={}
    for j,s in enumerate(tex):
        d=s if j else r'\begin{gathered}'+s.split(':')[0]+':'+r'\\'+s.split(':',1)[1]+r'\end{gathered}'
        path=out/f'F{j+1:02}.png'
        eq,_,_=compile_layer(s,d,path,(1472,364),'latex',24)
        im=Image.new('L',(2160,3840)); im.paste(eq.getchannel('A'),(round(952-eq.width/2),780))
        refs[f'F{j+1:02}']=np.asarray(im.resize((360,640),Image.Resampling.LANCZOS).crop(ROI))>130
    return refs

def mobile(video,out,seams):
    samples=[42,222,582,942,1302,1662,2082,2562,2699]
    selected=set(samples)|{p+i for p in set(CUTS+seams) if 2<=p<=2698 for i in (-2,-1,0,1)}
    r=portrait_frames(video,out,frame_count=2700,fps=60,holds=HOLDS,samples=sorted(selected),chosen=samples,formula_roi=ROI)
    refs=reference(out); matches=[]
    def im(p):return np.array(Image.open(out/f'decoded_mobile_{p:04d}.png').convert('RGB'))
    for a,_,fid in HOLDS:
        pix=np.array(Image.fromarray(im(a+42)).crop(ROI)).max(2)>145
        sims={k:float((v&pix).sum()/max(1,(v|pix).sum())) for k,v in refs.items()}
        if max(sims,key=sims.get)!=fid or sims[fid]<.55: raise ValueError(f'wrong or unreadable glyphs at {a}: {sims}')
        matches.append(dict(frame=a+42,expected=fid,template_ious=sims))
    edges=[]
    for p in sorted(set(CUTS+seams)):
        if not 2<=p<=2698:continue
        ims=[im(k)[195:450,28:288].astype(float) for k in range(p-2,p+2)]
        diffs=[float(abs(b-a).mean()) for a,b in zip(ims,ims[1:])]
        if p not in CUTS and diffs[1]>max(.85,3*max(diffs[0],diffs[2])):raise ValueError(f'unexpected visible seam {p}: {diffs}')
        if p==2040 and diffs[1]<=max(.5,2*max(diffs[0],diffs[2])):raise ValueError('missing nine-ring reveal')
        edges.append(dict(frame=p,intended_shot_boundary=p in CUTS,local_geometry_rgb_maes=diffs))
    return dict(**r,formula_identity=matches,boundaries=edges)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('video',type=Path);p.add_argument('wav',type=Path);p.add_argument('out',type=Path);p.add_argument('clips',type=Path,nargs='+');a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    out=dict(video_sha256=digest(a.video))
    for key,fn in [('packets',lambda:packets(a.video,a.clips)),('audio',lambda:audio(a.video,a.wav)),('math',lambda:math_receipts(a.clips)),('mobile_proxy',lambda:mobile(a.video,a.out,[s['first'] for s in out['packets']['segments']]))]:
        out[key]=fn(); (a.out/'results.json').write_text(json.dumps(out,indent=2)); print(key,'complete',flush=True)
    out.update(status='PASS_ARCHIVAL_VIDEO_PROXY',physical_device='NOT_RUN',official_acceptance='NOT_CLAIMED',full_blender='NOT_CLAIMED',formula_backend='archival/static TeX; not full-duration Manim')
    (a.out/'results.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':main()
