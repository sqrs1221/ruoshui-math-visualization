"""Independent EP001 checks, on native 1080p and 2160p Blender engineering editions."""
import argparse
import json
import math
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image
from engine.construction import construction
from engine.geometry import hypercube


def analytic_frame(f):
    if not 0 <= f < 2700:
        raise ValueError('frame outside episode')
    t = f / 60
    b = np.arange(16)[:, None] >> np.array([3, 2, 1, 0])
    v = (2 * (b % 2) - 1).astype(float)
    growth = next(((k, a) for k, (a, z) in enumerate(
        [(4.5, 6), (6, 7.5), (7.5, 9), (9, 12)]) if a <= t < z), None)
    n = 0 if 3 <= t < 4.5 else 4
    if growth is not None:
        k, a = growth
        h = min((f-int(60*a))/48, 1.)
        v[:, k] = np.where(v[:, k] > 0, -1 + 2*h*h*(3-2*h), -1.)
        n = k + int(h > 0)
    u = (t-16)/26
    phase = (.1+.06*t if t < 3 else 0. if t < 16 else
             1.1*u*u*(3-2*u) if t < 42 else 1.1)
    c, s = math.cos(2*math.pi*phase), math.sin(2*math.pi*phase)
    x,y,z,w = v.T
    r = np.column_stack([c*x-s*w,c*y-s*z,s*y+c*z,s*x+c*w])
    visible = [i for i in range(16) if i % (1 << (4-n)) == 0]
    # Coordinates where the camera-to-vertex line crosses the w=0 plane.
    lam = 4/(4-r[:,3])
    return r[:,:3]*lam[:,None], visible, n, float(np.min(4-r[:,3]))


def math_audit():
    _, actual_edges = hypercube()
    edges = {(a, a^(1<<k), 3-k) for a in range(16) for k in range(4)
             if not a & (1<<k)}
    if set(actual_edges)!=edges: raise ValueError('labeled edge mismatch')
    maximum, minimum = 0., 4.
    for f in range(2700):
        ref, vis, n, denom = analytic_frame(f)
        actual, ids, _ = construction(f/60)
        error = np.max(abs(actual-ref))
        if ids!=set(vis) or not error<3e-13:raise ValueError(f'wrong projection/IDs at {f}')
        ec = sum(a in ids and b in ids for a,b,k in edges)
        if len(ids)!=2**n or ec!=n*2**n//2:raise ValueError(f'wrong face at {f}')
        minimum=min(minimum,denom); maximum=max(maximum,float(error))
    return dict(frames=2700,projected_vertices_compared=2700*16,
                max_abs_component_error=maximum,min_camera_denominator=minimum,
                vertices=16,edges=len(edges),orthogonal_planes=['xw','yz'],
                scope='Independent coordinate oracle versus production construction; pixel evidence separately.')


def camera_pixels(f):
    """Derive camera axes via vector products, independently of Blender's Euler basis."""
    p,ids,n,_=analytic_frame(f)
    t=f/60; u=(t-16)/26
    phase=.1+.06*t if t<3 else 0. if t<16 else 1.1*u*u*(3-2*u) if t<42 else 1.1
    a=.6+.4*math.sin(2*math.pi*phase)
    backward=np.array([math.cos(a),math.sin(a),.52]); backward/=np.linalg.norm(backward)
    right=np.cross([0.,0.,1.],backward); right/=np.linalg.norm(right)
    xy=p@np.column_stack([right,np.cross(backward,right)])
    lo,hi=xy[ids].min(axis=0)-.085,xy[ids].max(axis=0)+.085
    extent=max(.72,(hi[0]-lo[0])/.66,(hi[1]-lo[1])/(.355*1920/1080))
    return (xy-(hi+lo)/2)*[1080/extent,-1080/extent]+[475.2,936.24],ids


def projected_probes(f):
    xy,ids=camera_pixels(f)
    # Midpoints below refer to the straight 3D segments after 4D projection.
    probes=[xy[i] for i in ids]
    probes += [(xy[i]+xy[i^(1<<axis)])/2 for i in ids for axis in range(4)
               if not i & (1<<axis) and i^(1<<axis) in ids]
    return np.asarray(probes)


def projected_edge_colors(frame, rgb):
    """Decode color semantics only on isolated edge interiors, not at occlusions."""
    p,ids=camera_pixels(frame); p/=3
    edges=[(i,i^(1<<k),k) for i in ids for k in range(4)
           if not i&(1<<k) and i^(1<<k) in ids]
    result={'fourth_axis':[0,0],'other_axes':[0,0]}
    for i,j,k in edges:
        for t in (.25,.5,.75):
            q=(1-t)*p[i]+t*p[j]
            def distance(a,b):
                delta=b-a
                h=np.clip((q-a)@delta/max(1e-12,delta@delta),0,1)
                return np.linalg.norm(q-a-h*delta)
            if min((distance(p[a],p[b]) for a,b,_ in edges if (a,b)!=(i,j)),default=0)<7:
                continue
            x,y=q.round().astype(int)
            patch=rgb[y-1:y+2,x-1:x+2].astype(float)
            chroma=np.median(patch[:,:,0]-patch[:,:,2])
            row=result['fourth_axis' if k==0 else 'other_axes']
            row[0]+=int(chroma>10 if k==0 else chroma< -10);row[1]+=1
    return result


def native_scale(width):
    if width not in (1080, 2160):
        raise ValueError('expected a native EP001 1080 or 2160 canvas')
    return width//1080


def independent_holds():
    """Same camera phase and bit-identical projected visible geometry, not merely same bounding box."""
    seen={}; sequence=[]
    for f in range(2700):
        coords,vis,_,_=analytic_frame(f)
        t=f/60; u=(t-16)/26
        phase=.1+.06*t if t<3 else 0. if t<16 else 1.1*u*u*(3-2*u) if t<42 else 1.1
        key=(tuple(vis),coords[vis].astype('<f8').tobytes(),phase)
        sequence.append(seen.setdefault(key,f))
    return sequence


def verify_profile(width,composition,render,provenance):
    """Reject resized inputs, mixed source jobs and re-labelled exact holds."""
    s=native_scale(width); h=1920*s
    for report in (render,composition):
        if (report.get('width'),report.get('height'),report.get('fps'),report.get('frames'),
                report.get('source_interval'))!=(width,h,60,2700,[0,45]):
            raise ValueError('incompatible geometry or composite profile')
    crop=[84*s,556*s,780*s,756*s]
    if (render.get('native_crop')!=crop or provenance.get('crop_native_xywh')!=crop
            or not render.get('growth') or render.get('alpha_mode')!='straight'
            or render.get('decoded_full_canvas_rgba_checks')!=2700 or render.get('decoded_pts_checks')!=2700
            or composition.get('source_width')!=width or composition.get('source_height')!=h
            or composition.get('downsample_premultiplied') is not False
            or composition.get('transport_crop')!=[0,556*s,width,1312*s]):
        raise ValueError('geometry is resized, clipped, or not independently archived')
    if width==2160:
        job=render.get('render_job_sha256')
        if (not isinstance(job,str) or not re.fullmatch('[a-f0-9]{64}',job)
                or provenance.get('render_job_sha256')!=job
                or composition.get('render_job_sha256')!=job or composition.get('native_crop')!=crop
                or composition.get('geometry_provenance_sha256')!=render.get('provenance_sha256')
                or composition.get('native_formula_box')!=[1460,332]
                or composition.get('status')!='NATIVE_4K_ENGINEERING_ENCODE_QA_PENDING'):
            raise ValueError('4K job signature, archive evidence or native formula profile mismatch')
    raw=provenance.get('frame_sources',[])
    png=provenance.get('unique_png_sha256',{})
    expected=independent_holds(); unique=set(expected)
    if (len(raw)!=2700 or len(unique)!=1933 or set(png)!={str(i) for i in unique}
            or any(not isinstance(v,str) or not re.fullmatch('[a-f0-9]{64}',v) for v in png.values())
            or render.get('unique_states_rendered')!=1933 or render.get('reused_identical_geometry_frames')!=767):
        raise ValueError('incomplete or unexpected cube source states')
    for f,(row,src) in enumerate(zip(raw,expected)):
        if (len(row)!=4 or row[:2]!=[f,src] or row[2:]!=raw[src][2:]
                or any(not isinstance(d,str) or not re.fullmatch('[a-f0-9]{32}',d) for d in row[2:])):
            raise ValueError(f'geometry hold or ordinal mismatch at {f}')
    return dict(canvas=[width,h],crop_native_xywh=crop,verified_source_rows=len(raw),
                unique_states=len(unique),exact_holds=2700-len(unique),
                render_job_sha256=render.get('render_job_sha256'))


def native_sample_audit(folder, frames):
    """Check actual RGBA geometry before archive/encoding. Never a full media pass."""
    from engine.frame_checkpoint import digest
    jobpath=folder/'job.json'; job=json.loads(jobpath.read_text())
    width=2160; height=3840; crop=[168,1112,1560,1512]; x0,y0,cw,ch=crop
    if (job.get('native_canvas')!=[width,height] or job.get('crop_xywh')!=crop
            or job.get('global_frames')!=[0,2700] or job.get('fps')!=60
            or job.get('samples')!=4 or not job.get('transparent')):
        raise ValueError('not the specified native 4K source job')
    if not frames or len(set(frames))!=len(frames) or any(not 0<=f<2700 for f in frames):
        raise ValueError('distinct global frames in [0,2700) required')
    signature=digest(jobpath); holds=independent_holds(); measurements=[]
    for f in frames:
        src=holds[f]; path=folder/f'f{src:04}.png'
        row=json.loads((folder/'receipts'/f'f{src:04}.json').read_text())
        if row.get('frame')!=src or row.get('job_sha256')!=signature or row.get('png_sha256')!=digest(path):
            raise ValueError(f'frame/job/file binding failed at {f}')
        with Image.open(path) as im:
            if im.size!=(cw,ch) or im.mode!='RGBA':raise ValueError(f'not a native frame at {f}')
            alpha=im.getchannel('A'); box=alpha.getbbox()
            if not box or not (0<box[0]<box[2]<cw and 0<box[1]<box[3]<ch):
                raise ValueError(f'clipped native geometry at {f}')
            if [box[0]+x0,box[1]+y0,box[2]+x0,box[3]+y0]!=row.get('alpha_bbox_xyxy'):
                raise ValueError(f'alpha receipt differs at {f}')
            probes=np.rint(projected_probes(f)*2-[x0,y0]).astype(int)
            pixels=np.asarray(alpha)
            strengths=[]
            for x,y in probes:
                if not 3<=x<cw-3 or not 3<=y<ch-3:raise ValueError(f'projected node/edge outside crop at {f}')
                strengths.append(int(pixels[y-3:y+4,x-3:x+4].max()))
            if min(strengths)<200:raise ValueError(f'native alpha does not cover analytic probes at {f}')
            bg=Image.new('RGB',(width,height),(8,14,24));bg.paste(im,(x0,y0),alpha)
            color=projected_edge_colors(f,np.asarray(bg.resize((360,640),Image.Resampling.LANCZOS)))
        measurements.append(dict(frame=f,first_rendered_frame=src,checked_probes=len(probes),
                                 minimum_peak_alpha=min(strengths),isolated_edge_color_hits_and_probes=color,
                                 png_sha256=row['png_sha256']))
    for label in ('fourth_axis','other_axes'):
        hits,total=np.sum([a['isolated_edge_color_hits_and_probes'][label] for a in measurements],axis=0)
        if total and hits<.95*total:raise ValueError(f'wrong projected edge colors: {label}, {hits}/{total}')
    return dict(status='PASS_SELECTED_NATIVE_GEOMETRY_ONLY',render_job_sha256=signature,samples=measurements,
                scope='Selected frames, not acceptance of other frames, composited typography, music or mobile playback.')


def _source_proxy(geometry, width=1080):
    s=native_scale(width)
    return subprocess.Popen(['ffmpeg','-v','error','-xerror','-threads','2','-i',str(geometry),
        '-map','0:v:0','-an','-filter_threads','1','-vf',
        f'alphaextract,crop={width}:{756*s}:0:{556*s},scale=360:252:flags=area,format=gray',
        '-fps_mode','passthrough','-pix_fmt','gray','-threads','1','-f','rawvideo','-'],stdout=subprocess.PIPE)


def media_audit(video, geometry, assets, out, width=1080):
    from engine.frame_checkpoint import digest
    from engine.join_preview import check_audio,check_video
    from engine.lorenz_score import loudness
    from engine.qa_lorenz_details import match_cue_waveform
    from engine.qa_portrait import portrait_frames
    from engine.qa_lorenz_score import measure_cue,measure_outro,proxy_pcm
    from engine.qa_seams import pcm
    from engine.qa_story import bright_mask
    from engine.tesseract_assets import load,source_formulas
    import cv2
    out.mkdir(exist_ok=True,parents=True)
    scale_factor=native_scale(width); height=1920*scale_factor
    check_video(video,width,60,2700)
    atrack=check_audio(video,2160000)
    masks,receipt=load(assets,source_formulas(),width=width)
    composition=json.loads((video.parent/'composite.json').read_text())
    render=json.loads((geometry.parent/'report.json').read_text())
    provenance_path=geometry.parent/'geometry-provenance.json'
    if digest(provenance_path)!=render.get('provenance_sha256'):
        raise ValueError('geometry provenance file changed')
    profile=verify_profile(width,composition,render,json.loads(provenance_path.read_text()))
    video_hash=digest(video); geom_hash=digest(geometry); score_hash=digest(assets/'score.wav')
    if (composition['output_sha256']!=video_hash or composition['geometry_sha256']!=geom_hash
            or render['geometry_sha256']!=geom_hash or composition['score_sha256']!=score_hash
            or composition['formula_assets']!=receipt['formulas']):
        raise ValueError('compositor, geometry, formulas or music provenance mismatch')
    ref=pcm(assets/'score.wav',2); decoded=pcm(video,2)
    if len(ref)!=2160000 or receipt['cue_frame']!=588:raise ValueError('EP001 cue or duration changed')
    if width==2160 and score_hash!='876f44de6daccfcfd7a29375ada658e279d0267af4b6a3cda2c379bf4f5db549':
        raise ValueError('4K edition must retain the verified EP001 original score')
    audio=[dict(frame=f,**match_cue_waveform(ref,decoded,f*800,f*800)) for f in [45,588,960,1500,1920,2520,2640]]
    if width==2160 and any(w['lag_samples'] for w in audio):
        raise ValueError('EP001 4K score not sample-aligned at verification windows')
    # Cover the intervals between the independently searched cue windows, and
    # detect a swapped stereo pair, substituted second, unexpected gain or mute.
    second_correlations=[]; second_gain_db=[]
    for second in range(45):
        a=ref[second*48000:(second+1)*48000].astype(float)
        b=decoded[second*48000:(second+1)*48000].astype(float)
        a-=a.mean(axis=0);b-=b.mean(axis=0)
        norm_a=np.linalg.norm(a,axis=0); norm_b=np.linalg.norm(b,axis=0)
        corr=(a*b).sum(axis=0)/(norm_a*norm_b)
        gain=20*np.log10(norm_b/norm_a)
        if (not np.isfinite(corr).all() or corr.min()<.95 or np.max(abs(gain))>1.):
            raise ValueError(f'score changed in AAC at second {second}: {corr}, {gain}')
        second_correlations.extend(corr.tolist()); second_gain_db.extend(gain.tolist())
    mono=proxy_pcm(video)
    cue={label:measure_cue(signal,470400) for label,signal in [('stereo',decoded),('mono_180_8000Hz',mono)]}
    if min(row['increase_db'] for row in cue.values())<6:raise ValueError('fourth-dimension accent lost')
    outro={label:measure_outro(signal,2112000) for label,signal in [('stereo',decoded),('mono_180_8000Hz',mono)]}
    levels=loudness(video)
    if not -16<=levels['lufs_i']<=-14 or levels['dbtp']>-1:raise ValueError(f'failed delivery loudness: {levels}')
    holds=[(594,714,'F01'),(741,945,'F02'),(981,1485,'F03'),(1521,2505,'F04')]
    masks_native=[]; predicted_ink=[]
    for m in masks:
        src=np.array(m); h,w=src.shape; scale=min(730*scale_factor/w,166*scale_factor/h)
        mask=cv2.resize(src,(round(w*scale),round(h*scale)),interpolation=cv2.INTER_AREA)
        h,w=mask.shape; x,y=476*scale_factor-w//2,384*scale_factor+(166*scale_factor-h)//2
        patch=np.zeros((height,width),np.uint8); patch[y:y+h,x:x+w]=mask
        masks_native.append(cv2.resize(patch,(360,640),interpolation=cv2.INTER_AREA)[126:185,28:289])
        # Estimate cream glyph over dark field; apply sRGB → BT.709 before the
        # same 3:1 Lanczos pixel integration as the decoded proxy. Averaging
        # raw alpha and thresholding it is inaccurate for thin fraction bars.
        srgb=(18+(246-18)*np.arange(256,dtype=float)/255)/255
        linear=np.where(srgb<=.04045,srgb/12.92,((srgb+.055)/1.055)**2.4)
        code=np.where(linear<.018,4.5*linear,1.099*linear**.45-.099)
        raw=subprocess.check_output(['ffmpeg','-v','error','-filter_threads','1',
            '-f','rawvideo','-pix_fmt','gray','-s',f'{width}x{height}','-i','-','-vf',
            'scale=360:640:flags=lanczos','-pix_fmt','gray','-frames:v','1',
            '-threads','1','-f','rawvideo','-'],input=np.rint(255*code).astype(np.uint8)[patch].tobytes())
        predicted_ink.append(np.frombuffer(raw,np.uint8).reshape(640,360)[126:185,28:289]>145)
    # Pixel-safe support, not merely a comparison against another delivery frame.
    # The true compositing box may hold fractional coverage; tolerate two proxy pixels.
    envelopes=[cv2.dilate((x>12).astype('uint8'),np.ones((5,5),np.uint8)).astype(bool)
               for x in masks_native]
    # Locate the long, contiguous fraction rule from the F04 mask instead
    # of hardcoding its y coordinate. Interior columns avoid rounded ends.
    candidates=[]
    for y,row in enumerate(masks_native[3][:,140:]>28):
        z=np.r_[False,row,False].astype(np.int8)
        for left,right in zip(np.flatnonzero(np.diff(z)==1),np.flatnonzero(np.diff(z)==-1)):
            candidates.append((right-left,y,left+140,right+140))
    length,ybar,xl,xr=max(candidates)
    if length<50:raise ValueError('missing fraction rule in F04 display asset')
    fraction_darkest=255; color_samples={}
    formula_lifetimes=[(588,720),(720,960),(960,1500),(1500,2520)]
    formula_active_count=0
    samples=[0,180,303,414,541,630,870,1260,1615,2400,2699]
    min_recall, max_void_rate, min_glyph, probes, alpha_count = 1.,0.,1.,0,0
    chosen=[0,180,303,414,630,870,1260,1615,2699]
    with _source_proxy(geometry,width) as proc:
        def inspect(f,rgb):
            nonlocal min_recall,max_void_rate,min_glyph,probes,alpha_count,formula_active_count,fraction_darkest
            raw=proc.stdout.read(360*252)
            if len(raw)!=360*252:raise ValueError(f'missing alpha decoding at {f}')
            alpha=np.frombuffer(raw,np.uint8).reshape(252,360)
            # Source crop starts at 556, not divisible by 3; compare against y=185
            # with tolerance of two proxy pixels for interpolation and H.264 chroma.
            band=rgb[185:437].max(axis=2)
            interior=alpha>216; a_support=alpha>32; bright=band>92
            if not interior.any() or not bright.any():raise ValueError(f'blank geometry at {f}')
            near_bright=cv2.dilate(bright.astype('uint8'),np.ones((5,5),np.uint8)).astype(bool)
            near_alpha=cv2.dilate(a_support.astype('uint8'),np.ones((5,5),np.uint8)).astype(bool)
            recall=np.count_nonzero(interior&near_bright)/interior.sum()
            # Glow is intentionally derived from the source but can extend beyond its
            # silhouette. Separately test high-contrast cores (same 145 as
            # the mobile safety gate) against alpha, and dim edges for recall.
            core=band>145
            if not core.any():raise ValueError(f'no high-contrast object at {f}')
            void=np.count_nonzero(core&~near_alpha)/core.sum()
            if recall<.97 or void>.02:raise ValueError(f'wrong decoded geometry at {f}: recall={recall}, void={void}')
            min_recall=min(min_recall,float(recall));max_void_rate=max(max_void_rate,float(void))
            if f in (0,870,1260,1615,2400,2699):
                color_samples[f]=projected_edge_colors(f,rgb)
            pp=projected_probes(f)/3
            pp[:,1]-=185
            ij=np.rint(pp).astype(int)
            if not ((ij[:,0]>=0)&(ij[:,0]<360)&(ij[:,1]>=0)&(ij[:,1]<252)).all():raise ValueError('projection outside geometry region')
            if not (near_alpha[ij[:,1],ij[:,0]].all() and near_bright[ij[:,1],ij[:,0]].all()):raise ValueError(f'analytic vertices/edges missed at {f}')
            probes+=len(ij);alpha_count+=int(interior.sum())
            actual_ink=bright_mask(rgb[126:185,28:289],145)
            idx=next((i for i,(a,b) in enumerate(formula_lifetimes) if a<f<b),None)
            if idx is None:
                if actual_ink.any():raise ValueError(f'formula ink outside declared time at {f}')
            else:
                if (actual_ink & ~envelopes[idx]).any():raise ValueError(f'stray formula ink at {f}')
                if actual_ink.any():formula_active_count+=1
            if holds[3][0]<=f<holds[3][1]:
                patch=rgb[126:185,28:289]
                line=patch[max(0,ybar-1):ybar+2,xl+3:xr-3].max(axis=(0,2))
                if line.min()<145:raise ValueError(f'F04 mobile-size rule breaks at frame {f}')
                fraction_darkest=min(fraction_darkest,int(line.min()))
            for i,(start,stop,name) in enumerate(holds):
                if f==start+(stop-start)//2:
                    prediction=predicted_ink[i]
                    actual=bright_mask(rgb[126:185,28:289],145)
                    iou=np.count_nonzero(actual&prediction)/np.count_nonzero(actual|prediction)
                    if iou<.78:raise ValueError(f'{name} glyph mismatch: {iou}')
                    min_glyph=min(min_glyph,float(iou))
        portrait=portrait_frames(video,out,frame_count=2700,fps=60,holds=holds,samples=samples,
            chosen=chosen,formula_roi=(28,126,289,185),inspect_frame=inspect)
        if proc.stdout.read(1) or proc.wait():raise ValueError('extra geometry frames or decode failed')
    if probes!=115153 or len(color_samples)!=6:raise ValueError('independent probe coverage incomplete')
    for key in ('fourth_axis','other_axes'):
        good,total=np.sum([r[key] for r in color_samples.values()],axis=0)
        if total<20 or good<.95*total:raise ValueError(f'wrong edge coordinate colors: {key}, {good}/{total}')
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(video),'-map','0:v:0',
        '-frames:v','1','-threads','1',str(out/'cover-native-frame0000.png')],check=True)
    return dict(math=math_audit(),native_profile=profile,physical_handset='NOT_RUN',artistic_signoff='NOT_RUN',official_master_acceptance='NOT_RUN',exact_video_pts_verified=2700,audio_track=atrack,
        audio_correlation=audio,per_second_channel_windows=90,
        minimum_zero_lag_second_correlation=min(second_correlations),
        per_second_gain_db_range=[min(second_gain_db),max(second_gain_db)],cue_dynamics=cue,outro_dynamics=outro,loudness=levels,source_score_sha256=score_hash,
        geometry_proxy=dict(analytic_vertex_and_mid_edge_probes=probes,frame_count=2700,
            source_alpha_interior_pixels=alpha_count,minimum_bright_recall=min_recall,
            isolated_edge_color_hits_and_probes_by_frame=color_samples,
            maximum_bright_outside_source_fraction=max_void_rate,recall_max_rgb_threshold=92,core_max_rgb_threshold=145,tolerance_proxy_px=2),
        formula_support_checked_frames=2700,frames_with_formula_ink=formula_active_count,
        f04_rule=dict(stable_frames=holds[3][1]-holds[3][0],interior_columns=int(length)-6,
                      min_decoded_column_brightness=fraction_darkest,required_minimum=145),
        minimum_glyph_reference_iou=min_glyph,portrait=portrait,video_sha256=video_hash,
        geometry_sha256=geom_hash,scope='Native engineering encode; decoded at mobile size. No physical handset or artistic certification.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--media',nargs=4,type=Path,metavar=('MP4','RGBA','ASSETS','OUT'))
    p.add_argument('--native-width',type=int,choices=(1080,2160),default=1080)
    p.add_argument('--sample-input',type=Path)
    p.add_argument('--sample-frames',type=int,nargs='+')
    p.add_argument('--sample-report',type=Path)
    opt=p.parse_args()
    if opt.sample_input is not None:
        if opt.media or not opt.sample_frames or not opt.sample_report:
            p.error('specify --sample-frames and --sample-report without --media')
        result=native_sample_audit(opt.sample_input,opt.sample_frames)
        opt.sample_report.write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result,indent=2));p.exit()
    if opt.sample_frames or opt.sample_report:p.error('--sample-input is required')
    if opt.media:
        result=media_audit(*opt.media,width=opt.native_width); (opt.media[-1]/'independent.json').write_text(json.dumps(result,indent=2))
    else:print(json.dumps(math_audit(),indent=2))
