"""Measure cue dynamics on actual decoded AAC, including a small-speaker proxy."""
import argparse
import json
import subprocess
import numpy as np

from engine.lorenz_score import RATE, FPS, loudness, cue_frame
from engine.qa_seams import pcm
from engine.lorenz import DT
from engine.lorenz_timeline import DURATION, frame_state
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
    if not np.isfinite([pre,post]).all() or post<=1e-12:
        raise ValueError('cue window is non-finite or silent after the hit')
    return {'pre_rms':pre,'post_rms':post,'increase_db':20*np.log10(post/max(pre,1e-12))}


def measure_outro(audio, closing_sample, first_frame=0):
    if type(first_frame) is not int or not 0<=first_frame<=43*FPS:
        raise ValueError('need the closing cue and enough adjacent audio')
    offset=first_frame*RATE//FPS
    expected=DURATION*RATE-offset
    if not expected<=len(audio)<=expected+1024 or closing_sample!=44*RATE:
        raise ValueError('outro verification requires the decoded tail of the 45-second score')
    hit=measure_cue(audio,closing_sample-offset)
    tail=audio[round(44.85*RATE)-offset:round(44.99*RATE)-offset]
    rms=float(np.sqrt(np.mean(np.asarray(tail,dtype=np.float64)**2)))
    tail_ratio=rms/max(hit['post_rms'],1e-12)
    if hit['increase_db']<6 or tail_ratio>.12:
        raise ValueError(f'closing accent or decay failed: {hit}, tail ratio={tail_ratio:.4f}')
    return dict(hit,tail_rms=rms,tail_ratio=tail_ratio,ending_sample=DURATION*RATE,excerpt_first_sample=offset)


def audit(path,preset,distance,first_frame=0,full=False):
    if type(first_frame) is not int or not 0<=first_frame<DURATION*FPS:
        raise ValueError('invalid global first frame')
    if full and first_frame!=0:
        raise ValueError('full score must start at frame zero')
    f=cue_frame(distance)
    expected=f*RATE//FPS
    if f!=preset['cue_frame'] or expected!=preset['cue_pcm_sample']:
        raise ValueError('score accent does not match the displayed crossing')
    previous=frame_state(f-1,FPS,DT,len(distance))
    first=first_sample_above_one(distance)
    if crossing_cue(previous[0],previous[2],first):
        raise ValueError('audio accent is not on the first caption frame')
    a=loudness(path)
    if (not np.isfinite([a['lufs_i'],a['dbtp']]).all() or a['dbtp']>-1
            or (full and not -16<=a['lufs_i']<=-14)):
        raise ValueError(f'decoded AAC is outside the project loudness targets: {a}')
    local_sample=(f-first_frame)*RATE//FPS
    stereo=pcm(path,2); mono=proxy_pcm(path)
    hit=measure_cue(stereo,local_sample); proxy=measure_cue(mono,local_sample)
    if min(hit['increase_db'],proxy['increase_db'])<6:
        raise ValueError('accent lost in the actual AAC or in the mono band-limited proxy')
    result=dict(status='PASS_DECODED_SCORE_CUE',decoded_loudness=a,cue_frame=f,cue_pcm_sample=expected,
                source_first_frame=first_frame,local_cue_sample=local_sample,
                program_loudness_gate='PASS' if full else 'NOT_APPLICABLE_TO_EXCERPT',
                stereo=hit,small_speaker_proxy=proxy,proxy_filter='mono, highpass 180 Hz, lowpass 8 kHz',
                physical_phone='NOT_RUN',scope='Level, timing and band-limited proxy, not audience results.')
    if full:
        result['outro']=measure_outro(stereo,preset['closing_pcm_sample'])
        result['outro_proxy']=measure_outro(mono,preset['closing_pcm_sample'])
    return result


def audit_ending(path,preset,first_frame,frames):
    from engine.join_preview import check_audio,check_video
    if first_frame+frames!=DURATION*FPS or preset['closing_frame']!=44*FPS:
        raise ValueError('ending must use the absolute closing cue and reach episode end')
    check_video(path,1080,FPS,frames)
    coded=check_audio(path,frames*RATE//FPS)
    levels=loudness(path)
    if not np.isfinite([levels['lufs_i'],levels['dbtp']]).all() or levels['dbtp']>-1:
        raise ValueError(f'ending excerpt peak gate failed: {levels}')
    return dict(status='PASS_DECODED_OUTRO_EXCERPT',global_frames=[first_frame,DURATION*FPS],
                closing_global_frame=44*FPS,closing_local_frame=44*FPS-first_frame,
                media_audio=coded,decoded_loudness=levels,
                stereo=measure_outro(pcm(path,2),preset['closing_pcm_sample'],first_frame),
                small_speaker_proxy=measure_outro(proxy_pcm(path),preset['closing_pcm_sample'],first_frame),
                scope='Actual decoded ending and band-limited mono proxy; not full program level or a device.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('video')
    p.add_argument('--score-receipt',required=True)
    p.add_argument('--trajectory')
    p.add_argument('--first-frame',type=int,default=0,help='Global frame at the start of the encoded clip')
    p.add_argument('--full',action='store_true',help='Also verify the 45-second score cadence and tail')
    p.add_argument('--ending-excerpt-frames',type=int)
    a=p.parse_args()
    with open(a.score_receipt) as r:
        preset=json.load(r)
    if a.ending_excerpt_frames is not None:
        if a.full:
            p.error('--full and --ending-excerpt-frames are mutually exclusive')
        result=audit_ending(a.video,preset,a.first_frame,a.ending_excerpt_frames)
    else:
        if not a.trajectory:
            p.error('--trajectory is required for crossing-cue measurement')
        with np.load(a.trajectory,allow_pickle=False) as d:
            result=audit(a.video,preset,d['distance'],first_frame=a.first_frame,full=a.full)
    print(json.dumps(result,indent=2))
