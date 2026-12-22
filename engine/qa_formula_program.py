"""Check all EP021 formula changes that fit in the actual delivered interval."""
import argparse
import json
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


def audit(path,width,fps,first,count):
    check_video(path,width,fps,count)
    windows=cue_windows(first,count,fps)
    for row in windows:
        if not row['minimum_hold_visible']:
            row['status']='NOT_RUN_CLIP_ENDS_BEFORE_MINIMUM_HOLD'
            continue
        report=audit_motion(path,width,fps,first,row['cue_frame'],row['fade_frames'],row['hold_frames'])
        row.update(report)
    return dict(status='MEASURED_VISIBLE_FORMULA_PROGRAM',window_frames=[first,first+count],
                fps=fps,window_seconds=[str(Fraction(first,fps)),str(Fraction(first+count,fps))],
                cues=windows,scope='Decoded formula switches in this interval, not a full episode art or device gate.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('video')
    for field in ('width','fps','first','count'):
        p.add_argument('--'+field,type=int,required=True)
    a=vars(p.parse_args())
    print(json.dumps(audit(a.pop('video'),**a),indent=2))
