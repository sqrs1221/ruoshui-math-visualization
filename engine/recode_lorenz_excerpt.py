"""Adjust excerpt audio from the source WAV without changing the verified H.264."""
import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile

from engine.frame_checkpoint import digest
from engine.join_preview import check_audio, check_video
from engine.lorenz_score import RATE, loudness


def video_hash(path):
    return subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(path),'-map','0:v:0',
                                    '-c:v','copy','-f','hash','-hash','sha256','-'],text=True).strip()


def recode(source,out,gain_db):
    source,out=Path(source),Path(out)
    if out.exists() or not math.isfinite(gain_db) or not -12<=gain_db<0:
        raise ValueError('use a new output directory and an attenuation between -12 and 0 dB')
    vid=source/'preview.mp4'; score=source/'score.wav'
    receipt=json.loads((source/'report.json').read_text())
    if digest(vid)!=receipt['sha256'] or digest(score)!=receipt['render_identity']['score_sha256']:
        raise ValueError('video or original source PCM does not match the composition')
    width,fps,count=(receipt[k] for k in ('width','fps','frames'))
    rows=receipt['frame_records']
    first=rows[0]['frame']; last=first+count
    if not 0<count<45*fps or [r['frame'] for r in rows]!=list(range(first,last)):
        raise ValueError('expected a contiguous excerpt, not a full master')
    check_video(vid,width,fps,count)
    start,end=first*RATE//fps,last*RATE//fps
    fade=receipt.get('audio_tail_seconds',0)
    af=f'atrim=start_sample={start}:end_sample={end},asetpts=PTS-STARTPTS,volume={gain_db}dB'
    if fade:
        af+=f',afade=t=out:st={count/fps-fade:.9f}:d={fade:.9f}'
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent,prefix='excerpt-remux-') as tmp:
        work=Path(tmp)/'verified'
        work.mkdir()
        dest=work/'preview.mp4'
        subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(vid),'-i',str(score),'-map','0:v:0',
                        '-map','1:a:0','-c:v','copy','-af',af,'-c:a','aac','-b:a','192k',
                        '-movflags','+faststart',str(dest)],check=True)
        check_video(dest,width,fps,count)
        old_hash=video_hash(vid)
        if video_hash(dest)!=old_hash:
            raise ValueError('stream-copy altered H.264 payload')
        levels=loudness(dest)
        if not math.isfinite(levels['dbtp']) or levels['dbtp']>-1:
            raise ValueError(f'adjusted excerpt violates the unmodified peak limit: {levels}')
        receipt['audio']=check_audio(dest,end-start)
        receipt['excerpt_audio_adjustment']=dict(gain_db=gain_db,parent_sha256=receipt['sha256'],
                                                  video_packet_hash=old_hash,video_stream_copied=True,
                                                  final_decoded_levels=levels,source_pcm_start=start,source_pcm_end=end)
        receipt['sha256']=digest(dest)
        for path in source.iterdir():
            if path.is_file() and (path.name in ('score.wav','score.json')
                    or path.name.startswith(('F0','frame_'))):
                shutil.copy2(path,work/path.name)
        (work/'report.json').write_text(json.dumps(receipt,indent=2)+'\n')
        work.rename(out)
    return receipt['excerpt_audio_adjustment']


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',required=True)
    p.add_argument('--out',required=True)
    p.add_argument('--gain-db',required=True,type=float)
    a=p.parse_args()
    print(json.dumps(recode(a.source,a.out,a.gain_db),indent=2))
