"""Original EP021 pulse-score: oscillator/noise synthesis, no outside sounds."""
import argparse
import json
import re
import subprocess
import tempfile
import wave
from pathlib import Path
import numpy as np

from engine.lorenz_graphics import crossing_cue, first_sample_above_one
from engine.lorenz_timeline import DURATION, frame_state
from engine.lorenz import DT

RATE=48000
FPS=60
BPM=144
BEAT=60/BPM
REF_SECONDS=29
CLOSING_FRAME=44*FPS


def cue_frame(distance):
    earliest=first_sample_above_one(distance)
    for f in range(DURATION*FPS):
        shot,_,sample=frame_state(f,FPS,DT,len(distance))
        if crossing_cue(shot,sample,earliest):
            return f
    raise ValueError('no displayed crossing for the score accent')


def _frequency(midi):
    return 440*2**((midi-69)/12)


def _write(path, signal):
    with wave.open(str(path),'wb') as f:
        f.setparams((2,2,RATE,0,'NONE','not compressed'))
        f.writeframes(np.round(np.clip(signal,-1,1)*32767).astype('<i2').tobytes())


def loudness(path, duration=None):
    limit=['-t',str(duration)] if duration is not None else []
    p=subprocess.run(['ffmpeg','-hide_banner','-i',str(path),*limit,'-vn',
                     '-af','loudnorm=I=-15:TP=-1:LRA=11:print_format=json','-f','null','-'],
                     capture_output=True,text=True,check=True)
    d=json.loads(re.search(r'\{\s*"input_i".*?\}',p.stderr,re.S).group())
    return {'lufs_i':float(d['input_i']),'dbtp':float(d['input_tp'])}


def synthesize(distance):
    """Place the main impact at the first on-screen crossing frame, not rounded time."""
    return synthesize_cued(cue_frame(distance))


def synthesize_cued(f, seed=210249, *, duration_seconds=DURATION, closing_seconds=44):
    """Original theme with a frame-locked reveal and configurable full-episode cadence."""
    if (type(duration_seconds) is not int or type(closing_seconds) is not int
            or not 3 <= duration_seconds <= 60 or not 2 <= closing_seconds < duration_seconds):
        raise ValueError('whole-second duration and closing cue must fit the episode')
    closing_frame=closing_seconds*FPS
    if type(f) is not int or not FPS<=f<closing_frame-FPS:
        raise ValueError('impact needs room for both the build and the closing cadence')
    cue=f*RATE//FPS
    rng=np.random.default_rng(seed)
    stereo=np.zeros((duration_seconds*RATE,2),np.float64)

    def place(at, seconds, shape, volume, pan=0):
        start=round(at*RATE)
        n=min(round(seconds*RATE),len(stereo)-start)
        if n<2: return
        t=np.arange(n)/RATE
        out=shape(t)*volume*np.minimum(t/.004,1)*np.minimum((n/RATE-t)/.018,1)
        stereo[start:start+n,0]+=out*(1-pan)
        stereo[start:start+n,1]+=out*(1+pan)

    def kick(t):
        return (np.sin(2*np.pi*(55*t+3.4*(1-np.exp(-35*t))))+.19*np.sin(2*np.pi*150*t))*np.exp(-18*t)

    def hat(t):
        noise=rng.normal(0,.31,len(t))
        return (noise-.84*np.r_[0,noise[:-1]])*np.exp(-t*47)

    def snare(t):
        noise=rng.normal(0,.35,len(t))
        return (noise-.38*np.r_[0,noise[:-1]]+.31*np.sin(2*np.pi*186*t))*np.exp(-t*24)

    def bass(t,note):
        p=2*np.pi*_frequency(note)*t
        return (.76*np.sin(p)+.27*np.sin(2*p)+.15*np.sin(3*p))*np.exp(-8*t)

    def pluck(t,note):
        p=2*np.pi*_frequency(note)*t
        return (.65*np.sin(p)+.20*np.sin(2*p)+.11*np.sin(3*p+.12)+.05*np.sin(4*p))*np.exp(-9*t)

    chords=((45,57,60,64),(41,57,60,65),(48,55,60,64),(43,55,59,62))
    event=cue/RATE
    for i in range(int(duration_seconds/BEAT)+1):
        at=i*BEAT; chord=chords[(i//4)%len(chords)]
        build=0.65+.35*np.clip((at-10)/15,0,1)
        intensity=(.98 if at<3 or event<=at<33 else .69 if at<9 else .87)*build
        if i%4 in (0,2) or at<3 or 21<=at<33:
            place(at,.27,kick,.48*intensity)
        if i%4 in (1,3):
            place(at,.21,snare,.29*intensity,(-1)**i*.06)
        for swing in (0,.51):
            place(at+swing*BEAT,.10,hat,(.16 if swing else .11)*intensity,(-1)**(i+int(bool(swing)))*.20)
        for j in (0,1):
            note=chord[0]+(12 if (i+j)%4==3 else 0)
            place(at+j*BEAT/2,.27,lambda t,n=note:bass(t,n),.18*intensity)
            lead=chord[1+((i+j*2)%3)]+(12 if at>=event or at<3 else 0)
            place(at+j*BEAT/2,.33,lambda t,n=lead:pluck(t,n),.22*intensity,(j-.5)*.24)

    # Pull back before the visual cue; restore the band at the impact.
    begin=cue-round(.24*RATE); fade=round(.11*RATE)
    stereo[begin:begin+fade]*=np.linspace(1,.13,fade)[:,None]
    stereo[begin+fade:cue]*=.13
    for at,notes,weight in ((0,(57,64,69),.16),(event,(57,64,69,76),.22)):
        place(at,.32,kick,.52)
        place(at,.24,snare,.32)
        for j,note in enumerate(notes):
            place(at+j*.032,.65,lambda t,n=note:pluck(t,n),weight,(j%2-.5)*.14)
    # Resolve the existing motif instead of letting a late kick fight the end.
    ending=closing_frame*RATE//FPS
    duck=ending-round(.23*RATE)
    settle=duck+round(.08*RATE)
    stereo[duck:settle]*=np.linspace(1,.16,settle-duck)[:,None]
    stereo[settle:]*=.16
    for note in (45,57,64,69):
        place(ending/RATE,.86,lambda t,n=note:pluck(t,n),.20)
    place(ending/RATE,.27,kick,.43)
    # Moderate soft compression keeps punch while avoiding peaks that only get louder.
    stereo=np.tanh(stereo*3.7)*.73
    stereo[-24000:]*=np.linspace(1,0,24000)[:,None]
    return stereo,{'bpm':BPM,'cue_frame':f,'cue_pcm_sample':cue,'cue_seconds':cue/RATE,
                   'sample_rate':RATE,'external_samples':False,'voiceover':False,
                   'closing_frame':closing_frame,'closing_pcm_sample':ending}


def make_lorenz_score(path,distance):
    return make_cued_score(path,cue_frame(distance))


def make_cued_score(path, frame, seed=210249, calibration_seconds=REF_SECONDS, *,
                    duration_seconds=DURATION, closing_seconds=44):
    path=Path(path)
    if not 0 < calibration_seconds <= duration_seconds:
        raise ValueError('calibration window exceeds full score')
    stereo,meta=synthesize_cued(frame,seed,duration_seconds=duration_seconds,closing_seconds=closing_seconds)
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        scratch=Path(temp)/'premaster.wav'
        _write(scratch,stereo)
        pre=loudness(scratch,calibration_seconds)
    gain=min(-15.0-pre['lufs_i'],-2.4-pre['dbtp'])
    _write(path,stereo*10**(gain/20))
    result=dict(meta,calibration_seconds=calibration_seconds,gain_db=gain,pcm_reference=loudness(path,calibration_seconds),
                pcm_full=loudness(path))
    path.with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n')
    return path,result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--trajectory',required=True)
    p.add_argument('--out',required=True,type=Path)
    a=p.parse_args()
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with np.load(a.trajectory,allow_pickle=False) as d:
        print(json.dumps(make_lorenz_score(a.out,d['distance'])[1],indent=2))
