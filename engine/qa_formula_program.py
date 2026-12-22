"""Check all EP021 formula changes that fit in the actual delivered interval."""
import argparse
import json
import subprocess
import numpy as np
from fractions import Fraction

from engine.join_preview import check_video
from engine.lorenz_formula_timeline import FORMULA_FADE_SECONDS
from engine.lorenz_timeline import DURATION, SHOTS
from engine.qa_formula_motion import audit as audit_motion


def cue_windows(first, count, fps):
    if type(first) is not int or type(count) is not int or type(fps) is not int or fps not in (30,60):
        raise ValueError('invalid episode frame grid')
    last=first+count
    if not 0<=first<last<=DURATION*fps:
        raise ValueError('preview interval lies outside the episode')
    changes=[(shot[0]*fps,shot[4]) for i,shot in enumerate(SHOTS)
             if i and shot[4]!=SHOTS[i-1][4]]
    windows=[]
    fade=round(FORMULA_FADE_SECONDS*fps)
    for index,(cue,formula) in enumerate(changes):
        if not first<=cue<last:
            continue
        next_cue=changes[index+1][0] if index+1<len(changes) else DURATION*fps
        end=min(last,next_cue)
        hold=max(0,end-cue-fade)
        windows.append(dict(formula_id=f'F{formula+1:02d}',cue_frame=cue,
                            fade_frames=fade,available_hold_through_frame=end,next_formula_change_frame=next_cue,hold_frames=hold,
                            minimum_hold_visible=end>=cue+fade and hold>=2*fps))
    return windows


def opening_hold(path,width,fps,count):
    """Verify the unchanged opening F03 in the actual encoded formula band."""
    size=width/540
    x,y,w,h=[round(i*size) for i in (43,200,389,84)]
    cmd=['ffmpeg','-v','error','-xerror','-threads','2','-i',str(path),'-an',
         '-filter_threads','1','-vf',f'format=rgb24,crop={w}:{h}:{x}:{y}:exact=1',
         '-frames:v',str(count),'-pix_fmt','rgb24','-threads','1','-f','rawvideo','-']
    ref=None
    agreement=1.
    measured=0
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        while data:=proc.stdout.read(w*h*3):
            if len(data)!=w*h*3:
                raise ValueError('incomplete opening formula frame')
            mask=np.frombuffer(data,np.uint8).reshape(-1,3).max(axis=1)>145
            if not mask.any():
                raise ValueError('opening formula ink is missing')
            if ref is None:
                ref=mask
            agreement=min(agreement,np.count_nonzero(mask & ref)/np.count_nonzero(mask | ref))
            measured+=1
        if proc.wait() or measured!=count or agreement<.95:
            raise ValueError(f'opening formula hold failed: {measured}/{count}, IoU={agreement:.5f}')
    return dict(status='PASS_DECODED_OPENING_HOLD',formula_id='F03',hold_frames=count,
                hold_seconds=count/fps,hold_shape_min_iou=agreement,roi_xywh=[x,y,w,h])


def audit(path,width,fps,first,count):
    check_video(path,width,fps,count)
    windows=cue_windows(first,count,fps)
    for row in windows:
        if not row['minimum_hold_visible']:
            row['status']='NOT_RUN_CLIP_ENDS_BEFORE_MINIMUM_HOLD'
            continue
        report=audit_motion(path,width,fps,first,row['cue_frame'],row['fade_frames'],row['hold_frames'])
        row.update(report)
    opening=None
    if first==0:
        frames=min(SHOTS[1][0]*fps,count)
        opening=(opening_hold(path,width,fps,frames) if frames>=2*fps
                 else dict(status='NOT_RUN_CLIP_ENDS_BEFORE_MINIMUM_HOLD',hold_frames=frames))
    return dict(status='MEASURED_VISIBLE_FORMULA_PROGRAM',opening=opening,window_frames=[first,first+count],
                fps=fps,window_seconds=[str(Fraction(first,fps)),str(Fraction(first+count,fps))],
                cues=windows,scope='Decoded formula switches in this interval, not a full episode art or device gate.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('video')
    for field in ('width','fps','first','count'):
        p.add_argument('--'+field,type=int,required=True)
    a=vars(p.parse_args())
    print(json.dumps(audit(a.pop('video'),**a),indent=2))
