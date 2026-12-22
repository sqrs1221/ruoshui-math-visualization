"""Measure cue dynamics on actual decoded AAC, including a small-speaker proxy."""
import argparse
import json
import subprocess
import numpy as np

from engine.lorenz_score import RATE, FPS, loudness, cue_frame
from engine.qa_seams import pcm
from engine.lorenz import DT
from engine.lorenz_timeline import frame_state
from engine.lorenz_graphics import crossing_cue, first_sample_above_one


def proxy_pcm(path):
    raw=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(path),'-map','0:a:0',
        '-af','pan=mono|c0=0.5*c0+0.5*c1,highpass=f=180,lowpass=f=8000',
        '-c:a','pcm_f32le','-f','f32le','-'])
    return np.frombuffer(raw,'<f4')


def measure_cue(audio, sample):
    if sample<round(.14*RATE) or sample+round(.14*RATE)>len(audio):
        raise ValueError('cue pre/post windows are outside the decoded master')
    before=audio[sample-round(.13*RATE):sample-round(.015*RATE)]
    after=audio[sample+round(.012*RATE):sample+round(.13*RATE)]
    rms=lambda part:float(np.sqrt(np.mean(np.asarray(part,dtype=np.float64)**2)))
    pre,post=rms(before),rms(after)
    return {'pre_rms':pre,'post_rms':post,'increase_db':20*np.log10(post/max(pre,1e-12))}


def audit(path,preset,distance,first_frame=0):
    f=cue_frame(distance)
    expected=f*RATE//FPS
    if f!=preset['cue_frame'] or expected!=preset['cue_pcm_sample']:
        raise ValueError('score accent does not match the displayed crossing')
    previous=frame_state(f-1,FPS,DT,len(distance))
    first=first_sample_above_one(distance)
    if crossing_cue(previous[0],previous[2],first):
        raise ValueError('audio accent is not on the first caption frame')
    a=loudness(path)
    if not -16<=a['lufs_i']<=-14 or a['dbtp']>-1:
        raise ValueError(f'decoded AAC is outside the project loudness targets: {a}')
    local_sample=(f-first_frame)*RATE//FPS
    stereo=pcm(path,2); mono=proxy_pcm(path)
    full=measure_cue(stereo,local_sample); proxy=measure_cue(mono,local_sample)
    if min(full['increase_db'],proxy['increase_db'])<6:
        raise ValueError('accent lost in the actual AAC or in the mono band-limited proxy')
    return dict(status='PASS_DECODED_SCORE_CUE',decoded_loudness=a,cue_frame=f,cue_pcm_sample=expected,
                stereo=full,small_speaker_proxy=proxy,proxy_filter='mono, highpass 180 Hz, lowpass 8 kHz',
                physical_phone='NOT_RUN',scope='Level, timing and band-limited proxy, not audience results.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('video')
    p.add_argument('--score-receipt',required=True)
    p.add_argument('--trajectory',required=True)
    a=p.parse_args()
    with open(a.score_receipt) as r, np.load(a.trajectory,allow_pickle=False) as d:
        print(json.dumps(audit(a.video,json.load(r),d['distance']),indent=2))
