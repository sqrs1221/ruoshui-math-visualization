"""Check decoded full EP008 formula holds, dynamic score, and exact media clocks."""
import argparse
import json
from pathlib import Path
import wave

import numpy as np

from engine.frame_checkpoint import digest
from engine.hopf_preview import FADE_SECONDS, SHOTS
from engine.join_preview import check_audio, check_video
from engine.lorenz_score import RATE, loudness
from engine.qa_formula_motion import audit as formula_audit
from engine.qa_lorenz_details import decoded_roi, match_cue_waveform
from engine.qa_lorenz_score import measure_cue, measure_outro, proxy_pcm
from engine.qa_seams import pcm


def cue_windows(fps):
    changes=[(s[0]*fps,s[3]+1) for j,s in enumerate(SHOTS) if not j or s[3]!=SHOTS[j-1][3]]
    return [(f,form,changes[j+1][0] if j+1<len(changes) else 45*fps)
            for j,(f,form) in enumerate(changes)]


def audit(video, report_path, score_path):
    report=json.loads(Path(report_path).read_text())
    score_path=Path(score_path)
    v=Path(video)
    if (report['width'],report['height'],report['fps'],report['frames'],report['source_interval'])!=(1080,1920,60,2700,[0,45]):
        raise ValueError('need the full native EP008 episode')
    if report['sha256']!=digest(v) or report['formula_backend']!='manim' or report['score_preset']!='kinetic':
        raise ValueError('full EP008 delivery does not match the render receipt')
    audio=check_audio(v,45*RATE)
    check_video(v,1080,60,2700)
    roi=(87,387,778,190)
    initial=[]
    for rgb in decoded_roi(v,(roi[0],roi[1],roi[0]+roi[2],roi[1]+roi[3]),0,3*60):
        mask=rgb.max(axis=2)>145
        if not initial:
            anchor=mask
        initial.append(float(np.count_nonzero(anchor&mask)/max(1,np.count_nonzero(anchor|mask))))
    if min(initial)<.95:
        raise ValueError('opening formula does not hold in the source decode')
    cues=[dict(formula_id='F05',first=0,stop=180,min_iou=min(initial),hold_seconds=3.)]
    fade=round(FADE_SECONDS*60)
    for f,form,stop in cue_windows(60)[1:]:
        cues.append(dict(formula_audit(v,1080,60,0,f,fade,stop-f-fade,roi=roi),
                         formula_id=f'F{form:02}',first=f,stop=stop))
    levels=loudness(v)
    if not -16<=levels['lufs_i']<=-14 or levels['dbtp']>-1:
        raise ValueError(f'full episode peak/loudness gate failed: {levels}')
    expected=34*RATE
    if (report['score']['cue_frame'],report['score']['cue_pcm_sample'])!=(34*60,expected):
        raise ValueError('incorrect reveal time in score report')
    with wave.open(str(score_path),'rb') as wav:
        if (wav.getframerate(),wav.getnchannels(),wav.getsampwidth())!=(RATE,2,2):
            raise ValueError('unexpected production PCM')
        source=np.frombuffer(wav.readframes(wav.getnframes()),'<i2').reshape(-1,2)
    stereo=pcm(v,2)
    mono=proxy_pcm(v)
    reveal=measure_cue(stereo,expected)
    small=measure_cue(mono,expected)
    if min(reveal['increase_db'],small['increase_db'])<6:
        raise ValueError('accent disappeared in decoded audio or band-limited proxy')
    four=[im.astype(np.int16) for im in decoded_roi(v,(110,580,848,1320),2038,4)]
    change=[float(np.abs(b-a).mean()) for a,b in zip(four,four[1:])]
    if change[1]<=max(.5,2*max(change[0],change[2])):
        raise ValueError(f'34-second cue is not an observed reveal in the rendered region: {change}')
    return dict(status='PASS_FULL_DURATION_DECODE',audio=audio,original_score_sha256=digest(score_path),formula_windows=cues,levels=levels,
                cue_frame=34*60,cue_sample=expected,geometry_cut_rgb_mae=change,stereo_reveal=reveal,mono_speaker_reveal=small,
                decoded_alignment=match_cue_waveform(source,stereo,expected,expected),
                closing=measure_outro(stereo,44*RATE),scope='Mobile-sized rendering is not physical device acceptance.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('video')
    p.add_argument('--report',required=True)
    p.add_argument('--score',required=True)
    a=p.parse_args()
    print(json.dumps(audit(a.video,a.report,a.score),indent=2))
