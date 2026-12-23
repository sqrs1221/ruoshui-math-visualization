"""Read a local encoded film in Chromium's touch/mobile viewport; not physical-device QA.

Requires Playwright plus an installed Chromium binary, supplied by the caller.
No hosted player, external requests or publication. Screenshots contain only media.
"""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from PIL import Image
import numpy as np


def check(video, out, chromium, *, fps, frames, markers, native_width):
    from playwright.sync_api import sync_playwright
    video=video.resolve();out.mkdir(parents=True,exist_ok=True)
    if not markers or any(not 0<=i<frames for i in markers):raise ValueError('invalid chapter markers')
    snaps=[];external=[]
    html='''<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1">
<style>*{margin:0}body,html{overflow:hidden;background:black}video{display:block;width:100vw;height:100vh;object-fit:contain}</style>
<video id="v" preload="auto" playsinline muted src="./film.mp4"></video>'''
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        root=Path(tmp);(root/'film.mp4').symlink_to(video);pagefile=root/'test.html';pagefile.write_text(html)
        browser=pw.chromium.launch(executable_path=str(chromium),headless=True,args=[
            '--disable-background-networking','--disable-component-update','--disable-sync',
            '--no-first-run','--autoplay-policy=no-user-gesture-required'])
        try:
            context=browser.new_context(viewport=dict(width=360,height=640),device_scale_factor=1,is_mobile=True,has_touch=True)
            page=context.new_page()
            def local_only(route):
                if route.request.url.startswith(('file:','data:','about:')):route.continue_()
                else:external.append(route.request.url.split(':')[0]);route.abort()
            page.route('**/*',local_only)
            page.goto(pagefile.as_uri())
            version=browser.version
            header=page.evaluate('''async()=>{const v=document.querySelector('video');
                await Promise.race([new Promise(r=>v.readyState>=2?r():v.addEventListener('loadeddata',r,{once:true})),
                 new Promise((_,j)=>setTimeout(()=>j(Error('no local MP4 decode: '+v.error)),15000))]);
                const b=v.getBoundingClientRect();return {native:[v.videoWidth,v.videoHeight],duration:v.duration,
                viewport:[innerWidth,innerHeight],video_box:[b.x,b.y,b.width,b.height],touch_points:navigator.maxTouchPoints,
                dpr:devicePixelRatio,muted:v.muted}}''')
            if header['native']!=[native_width,native_width*16//9] or abs(header['duration']-frames/fps)>.001 or header['viewport']!=[360,640] or header['video_box']!=[0,0,360,640] or header['touch_points']<1:
                raise ValueError(f'unsupported geometry/duration {header}')
            seek='''async({f,fps})=>{const v=document.querySelector('video');v.pause();
                let until=(target)=>new Promise((res,rej)=>{const timer=setTimeout(()=>rej(Error('frame not presented: '+f)),15000);
                  const inspect=(now,m)=>{if(Math.abs(m.mediaTime-target)<.001){clearTimeout(timer);res(m.mediaTime);}
                                          else v.requestVideoFrameCallback(inspect);};v.requestVideoFrameCallback(inspect);});
                let target=f/fps;const pending=until(target);v.currentTime=(f+.25)/fps;return await pending;}'''
            # Initial frame normally already presented and no callback issued on no-op seek.
            if markers[0]==0:page.evaluate(seek,dict(f=1,fps=fps))
            for f in markers:
                at=page.evaluate(seek,dict(f=f,fps=fps));name=f'chromium_mobile_{f:04}.png'
                # requestVideoFrameCallback reports handoff, not completion of compositor paint.
                # A large seek can otherwise capture the previous image despite correct mediaTime.
                page.evaluate('() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))')
                png=page.screenshot(path=str(out/name),animations='disabled')
                with Image.open(out/name) as im:
                    if im.size!=(360,640) or np.std(np.asarray(im.convert('RGB')))<5:raise ValueError('empty or wrong mobile screenshot')
                snaps.append(dict(frame=f,presented_media_time=at,screenshot=name,screenshot_sha256=hashlib.sha256(png).hexdigest()))
            page.evaluate(seek,dict(f=0,fps=fps))
            playback=page.evaluate('''async()=>{const v=document.querySelector('video');const start=v.currentTime;
              let shown=0,first=null,last=null;
              const each=(now,m)=>{shown++;first??=m.mediaTime;last=m.mediaTime;if(last<1.05)v.requestVideoFrameCallback(each);};
              v.requestVideoFrameCallback(each);const b=v.getVideoPlaybackQuality();let wall=performance.now();
              await v.play(); await new Promise((res,rej)=>{let i=setInterval(()=>{if(v.currentTime>=1.05){clearInterval(i);res();}
                else if(performance.now()-wall>10000){clearInterval(i);rej(Error('playback stalled'));}},30);});
              v.pause();const a=v.getVideoPlaybackQuality();return {from:start,to:v.currentTime,elapsed_wall_seconds:(performance.now()-wall)/1000,
              presented_callbacks:shown,first_media_time:first,last_media_time:last,
              total_video_frames_delta:a.totalVideoFrames-b.totalVideoFrames,dropped_frames_delta:a.droppedVideoFrames-b.droppedVideoFrames};}''')
            if external or playback['to']-playback['from']<1 or playback['presented_callbacks']<2:
                raise ValueError(f'local playback/connection failed {playback} {external}')
        finally:browser.close()
    with video.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    report=dict(status='PASS_LOCAL_CHROMIUM_MOBILE_VIEWPORT',video_sha256=sha,browser_version=version,
                header=header,frames=snaps,short_playback=playback,external_resource_requests=len(external),
                scope='Isolated desktop Chromium touch/mobile layout, muted; not physical-phone, real-time 60fps/audio, art or platform acceptance.')
    (out/'browser-playback.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


def compare_frames(out, decoded):
    """Verify the viewport really presented the corresponding independently decoded frames."""
    report=json.loads((out/'browser-playback.json').read_text());matches=[]
    for item in report['frames']:
        f=item['frame']
        with Image.open(out/item['screenshot']) as a,Image.open(decoded/f'decoded_mobile_{f:04}.png') as b:
            if a.size!=b.size or b.size!=(360,640):raise ValueError('mobile dimensions differ')
            a=np.asarray(a.convert('RGB')).max(2);b=np.asarray(b.convert('RGB')).max(2)
        # Browser and reference use different scaling filters/colour management. Use
        # separate artwork and overlay ROIs, so identical black margins cannot pass.
        row=dict(frame=f)
        for name,ys in [('artwork',slice(195,420)),('formula',slice(128,188))]:
            aa=a[ys,28:289].astype(float);bb=b[ys,28:289].astype(float)
            if min(aa.std(),bb.std())<3:raise ValueError('empty comparison field')
            corr=float(np.corrcoef(aa.ravel(),bb.ravel())[0,1])
            if not np.isfinite(corr) or corr<.80:raise ValueError(f'wrong browser frame content {f},{name},{corr}')
            row[name+'_correlation']=corr
        matches.append(row)
    result=dict(video_sha256=report['video_sha256'],scores=matches,scope='Correlations on two decoded crops; not identical resampling or physical-device playback.')
    (out/'browser-comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('video',type=Path);ap.add_argument('out',type=Path)
    ap.add_argument('--chromium',type=Path,required=True);ap.add_argument('--native-width',type=int,required=True)
    ap.add_argument('--fps',type=int,required=True);ap.add_argument('--frames',type=int,required=True)
    ap.add_argument('--markers',type=int,nargs='+',required=True);a=ap.parse_args()
    print(json.dumps(check(a.video,a.out,a.chromium,fps=a.fps,frames=a.frames,markers=a.markers,native_width=a.native_width),indent=2))
