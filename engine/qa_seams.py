"""Measure decoded video and PCM continuity at adjacent render boundaries."""
import argparse
import json
import subprocess
from fractions import Fraction
from pathlib import Path

import numpy as np


def probe(path):
    data = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(path)]))
    video = next(s for s in data['streams'] if s['codec_type'] == 'video')
    audio = next(s for s in data['streams'] if s['codec_type'] == 'audio')
    fps = Fraction(video['avg_frame_rate'])
    if fps <= 0 or Fraction(video['r_frame_rate']) != fps:
        raise ValueError('inconsistent frame rate')
    return video, audio, fps, int(video['nb_frames'])


def edge_frames(path, index, fps, count=3):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-xerror', '-threads', '1',
        '-ss', f'{float(index/fps):.9f}', '-i', str(path), '-map', '0:v:0', '-an',
        '-filter_threads', '1', '-vf', 'scale=360:640,format=rgb24', '-frames:v', str(count),
        '-c:v', 'rawvideo', '-threads', '1', '-f', 'rawvideo', '-'])
    a = np.frombuffer(raw, np.uint8)
    if a.size != count*360*640*3:
        raise ValueError('incomplete edge-frame decode')
    return a.reshape(count,640,360,3)


def pcm(path, channels):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-xerror', '-i', str(path),
        '-map', '0:a:0', '-vn', '-c:a', 'pcm_f32le', '-f', 'f32le', '-'])
    a = np.frombuffer(raw, '<f4').reshape(-1, channels)
    if not np.isfinite(a).all():
        raise ValueError('nonfinite decoded PCM')
    return a


def audit(left, right, window=480):
    lv, la, fps, nl = probe(left)
    rv, ra, rfps, nr = probe(right)
    if fps != rfps or min(nl,nr) < 3 or any(lv[k] != rv[k] for k in ('width','height','pix_fmt','codec_name')):
        raise ValueError('incompatible video sections')
    if any(la[k] != ra[k] for k in ('sample_rate','channels','codec_name')):
        raise ValueError('incompatible audio sections')
    rate, channels = int(la['sample_rate']), int(la['channels'])
    expected = [Fraction(n*rate,1)/fps for n in (nl,nr)]
    if any(x.denominator != 1 for x in expected):
        raise ValueError('video boundary is not on the PCM sample grid')
    expected = [int(x) for x in expected]
    a,b = pcm(left,channels),pcm(right,channels)
    lengths = [len(a),len(b)]
    # AAC decoding may include trailing padding. Do not silently accept a short track.
    if any(not 0 <= n-e <= 1024 for n,e in zip(lengths,expected)):
        raise ValueError(f'unexpected decoded sample counts: {lengths}, expected {expected}')
    if not 2 <= window <= min(expected):
        raise ValueError('invalid PCM window')
    a,b = a[:expected[0]],b[:expected[1]]
    samples = np.concatenate((a[-window:],b[:window])).astype(np.float64)
    diffs = np.max(np.abs(np.diff(samples,axis=0)),axis=1)
    jump = float(diffs[window-1]); nearby = np.delete(diffs,window-1)
    rgb = np.concatenate((edge_frames(left,nl-3,fps),edge_frames(right,0,fps))).astype(np.int16)
    mae = np.mean(np.abs(np.diff(rgb,axis=0)),axis=(1,2,3)).tolist()
    return {'status':'MEASURED_NOT_FINAL_APPROVAL','video_frames':[nl,nr],
            'fps':str(fps),'video_boundary_mae':mae[2],'nearby_video_mae':mae[:2]+mae[3:],
            'rgb_proxy_size':[360,640],'audio_sample_rate':rate,'audio_channels':channels,
            'decoded_audio_samples':lengths,'expected_audio_samples':expected,
            'trimmed_trailing_samples':[n-e for n,e in zip(lengths,expected)],
            'audio_window_samples':window,'audio_boundary_jump':jump,
            'nearby_audio_jump_p95':float(np.percentile(nearby,95)),
            'nearby_audio_jump_max':float(nearby.max()),
            'scope':'Decoded RGB and PCM edge measurements, not a guarantee of gapless muxing, artistic continuity, or physical phone playback.'}


def audit_joined(path, boundaries, window=480, region=None):
    """Measure boundaries after the score has been encoded once on the joined track."""
    if region is None:
        region=(0,0,360,640)
    x,y,w,h=region
    if min(x,y)<0 or min(w,h)<1 or x+w>360 or y+h>640:
        raise ValueError('RGB proxy region must fit the 360x640 decoded proxy')
    _,audio,fps,frames=probe(path)
    rate,channels=int(audio['sample_rate']),int(audio['channels'])
    if not boundaries or boundaries != sorted(set(boundaries)) or window<2:
        raise ValueError('need ordered unique seam frames and a PCM window')
    decoded=pcm(path,channels)
    expected=Fraction(frames*rate,1)/fps
    if expected.denominator!=1 or not 0<=len(decoded)-expected<=1024:
        raise ValueError('joined decoded PCM length is outside AAC padding allowance')
    results=[]
    for boundary in boundaries:
        sample=Fraction(boundary*rate,1)/fps
        if (not 3<=boundary<=frames-3 or sample.denominator!=1
                or not window<=sample<=expected-window):
            raise ValueError('joined seam outside the frame or PCM evidence window')
        j=int(sample)
        edge=edge_frames(path,boundary-3,fps,count=6)[:,y:y+h,x:x+w,:].astype(np.int16)
        mae=np.abs(np.diff(edge,axis=0)).mean(axis=(1,2,3)).tolist()
        diffs=np.max(np.abs(np.diff(decoded[j-window:j+window].astype(np.float64),axis=0)),axis=1)
        jump=float(diffs[window-1])
        nearby=np.delete(diffs,window-1)
        results.append({'local_frame':boundary,'local_pcm_sample':j,
                        'video_boundary_mae':mae[2],'nearby_video_mae':mae[:2]+mae[3:],
                        'joined_audio_jump':jump,'nearby_audio_jump_p95':float(np.percentile(nearby,95))})
    return {'status':'MEASURED_JOINED_BOUNDARIES','frames':frames,'expected_pcm_samples':int(expected),
            'audio_sample_rate':rate,'decoded_trailing_samples':len(decoded)-int(expected),
            'boundaries':results,'rgb_proxy_region_xywh':list(region),'scope':'Decoded adjacent-frame and PCM diagnostics, not an art gate.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('left',type=Path); p.add_argument('right',type=Path,nargs='?')
    p.add_argument('--joined-at',type=int,nargs='+',help='Local boundary frame IDs in the joined video')
    p.add_argument('--window',type=int,default=480)
    p.add_argument('--region',type=int,nargs=4,help='Joined-video RGB proxy region x y width height')
    a=p.parse_args()
    if (a.right is None)==(a.joined_at is None):
        p.error('provide either a right segment or --joined-at with one video')
    if a.region and not a.joined_at:
        p.error('--region requires --joined-at')
    result=audit_joined(a.left,a.joined_at,a.window,a.region) if a.joined_at else audit(a.left,a.right,a.window)
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
