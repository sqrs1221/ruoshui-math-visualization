"""Shared strict decoded portrait proxy used by native-episode acceptance checks."""
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine.qa_story import bright_mask

def portrait_frames(video, out, *, frame_count, fps, holds, samples, chosen, formula_roi, inspect_frame=None):
    """Decode at actual 360px proxy; optionally inspect each zero-indexed RGB frame."""
    w, h = 360, 640
    command = ['ffmpeg', '-v', 'error', '-xerror', '-threads', '2', '-i', str(video),
               '-map','0:v:0','-an','-filter_threads','1','-vf','scale=360:640:flags=lanczos',
               '-fps_mode','passthrough','-pix_fmt','rgb24','-threads','1','-f','rawvideo','-']
    count, unsafe = 0, 0
    hold_ref, hold_results, snapshots, frames = {}, {}, {}, {}
    x0,y0,x1,y1 = formula_roi
    if (not holds or len(chosen)!=9 or not set(chosen)<=set(samples)
            or not (0<=x0<x1<=w and 0<=y0<y1<=h)
            or any(not 0<=a<z<=frame_count or z-a<2*fps for a,z,_ in holds)):
        raise ValueError('invalid portrait frame and formula audit plan')
    with subprocess.Popen(command, stdout=subprocess.PIPE) as p:
        while b := p.stdout.read(w*h*3):
            if len(b) != w*h*3:
                raise ValueError('truncated mobile-size image')
            rgb = np.frombuffer(b, np.uint8).reshape(h,w,3)
            if inspect_frame is not None:
                inspect_frame(count, rgb)
            bright = bright_mask(rgb,145)
            unsafe += int(bright[:, :28].any() or bright[:, 289:].any()
                          or bright[:76].any() or bright[500:].any())
            roi = bright[y0:y1, x0:x1]
            for i,(a,z,f) in enumerate(holds):
                if a <= count < z:
                    if i not in hold_ref:
                        if roi.sum() < 20:
                            raise ValueError(f'{f} has no readable contrast on hold frame {a}')
                        hold_ref[i]=roi.copy()
                        hold_results[i]=dict(id=f,first=a,stop=z,seconds=(z-a)/fps,
                                             min_iou=1.,min_pixels=int(roi.sum()))
                    rec = hold_results[i]
                    ref = hold_ref[i]
                    rec['min_iou']=min(rec['min_iou'],float((roi&ref).sum()/(roi|ref).sum()))
                    rec['min_pixels']=min(rec['min_pixels'],int(roi.sum()))
                    break
            if count in samples:
                im=Image.fromarray(rgb)
                name=f'decoded_mobile_{count:04d}.png'
                im.save(out/name)
                snapshots[count]=name
                frames[count]=im
            count+=1
        if p.wait() or count != frame_count:
            raise ValueError(f'expected {frame_count} RGB frames, decoded {count}')
    if unsafe or len(hold_results)!=len(holds) or min(r['min_iou'] for r in hold_results.values())<.93:
        raise ValueError(f'unsafe {unsafe} or unstable decoded formulas: {hold_results}')
    for old,new in zip(range(len(holds)-1),range(1,len(holds))):
        a,b=hold_ref[old],hold_ref[new]
        if (a&b).sum()/(a|b).sum()>.85:
            raise ValueError('adjacent formula states did not visibly change')
    board=Image.new('RGB',(1072, 1180),(10,16,28))
    d=ImageDraw.Draw(board)
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',17)
    for i,j in enumerate(chosen):
        xx=16+355*(i%3); yy=10+390*(i//3)
        board.paste(frames[j].resize((200,356),Image.Resampling.LANCZOS),(xx+70,yy))
        d.text((xx+70, yy+358),f'{j/fps:05.2f}s | frame {j}',font=font,fill='white')
    board.save(out/'mobile-contact.png')
    return {'checked_frames':count,'unsafe_frames':unsafe,'ink_threshold_max_rgb':145,
            'target': [360,640], 'formula_roi_xyxy': [x0,y0,x1,y1],
            'formula_holds':list(hold_results.values()),'snapshots':snapshots}

