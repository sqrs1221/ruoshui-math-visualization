"""Restore EP021 RGBA pixels from manifest-bound FFV1, not original PNG bytes."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

from engine.frame_checkpoint import digest

DEFAULT_MANIFEST=Path(__file__).resolve().parents[1]/'episodes/EP021/manifest.json'
ORIGIN='ffv1_bgra_verified'


def read_evidence(path, entry, manifest=DEFAULT_MANIFEST):
    source=json.loads(Path(manifest).read_text())[entry]
    path=Path(path)
    expected=source['evidence']
    if path.stat().st_size!=expected['bytes'] or digest(path)!=expected['sha256']:
        raise ValueError('recovery evidence ZIP differs from the pinned manifest')
    with ZipFile(path) as z:
        job=z.read('geometry/job.json')
        report=z.read('geometry/report.json')
        checksum=z.read('source-alpha.md5').decode('ascii')
    frame_bytes=source['width']*source['height']*4
    fps=source['fps']
    if f'#tb 0: 1/{fps}' not in checksum.splitlines() or '#hash: MD5' not in checksum.splitlines():
        raise ValueError('invalid pinned BGRA checksum grid')
    hashes=[]
    for row in checksum.splitlines():
        if row.startswith('#'):
            continue
        fields=[x.strip() for x in row.split(',')]
        i=len(hashes)
        if (len(fields)!=6 or list(map(int,fields[:5]))!=[0,i,i,1,frame_bytes]
                or not re.fullmatch(r'[0-9a-f]{32}',fields[5])):
            raise ValueError('invalid BGRA frame checksum row')
        hashes.append(fields[5])
    first,last=(round(t*fps) for t in source['source_interval'])
    records=json.loads(report)['frames']
    if (len(hashes)!=source['frames'] or [x['frame'] for x in records]!=list(range(first,last))
            or len(hashes)!=len(records)):
        raise ValueError('pinned geometry coverage disagrees with the pixel checksums')
    return source,job,report,dict(zip(range(first,last),hashes))


def pixel_md5_bgra(data):
    # framemd5 from FFmpeg is an integrity comparison against the SHA-256
    # pinned evidence ZIP, not used as an authentication primitive.
    return hashlib.md5(data,usedforsecurity=False).hexdigest()


def restore(parts, evidence, out, entry):
    source,job,report,expected=read_evidence(evidence,entry)
    specs=source['lossless_geometry']['parts']
    out=Path(out).resolve()
    if out.exists() or len(parts)!=len(specs):
        raise ValueError('need all ordered FFV1 parts and a new output directory')
    out.parent.mkdir(parents=True,exist_ok=True)
    size=(source['width'],source['height'])
    fps=source['fps']
    first=next(iter(expected))
    with tempfile.TemporaryDirectory(dir=out.parent,prefix='rgba-restore-') as t:
        stage=Path(t)/'verified'
        stage.mkdir()
        for p,spec in zip(map(Path,parts),specs):
            if p.stat().st_size!=spec['bytes'] or digest(p)!=spec['sha256']:
                raise ValueError('FFV1 part differs from its pinned digest or order')
            info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(p)]))
            streams=info['streams']
            if len(streams)!=1:
                raise ValueError('expected one FFV1 geometry stream')
            v=streams[0]
            if (v['codec_name'],v['pix_fmt'],(v['width'],v['height']),Fraction(v['r_frame_rate']))!=('ffv1','bgra',size,fps):
                raise ValueError('FFV1 geometry specification mismatch')
            cmd=['ffmpeg','-v','error','-xerror','-threads','2','-i',str(p),'-map','0:v:0',
                 '-pix_fmt','bgra','-fps_mode','passthrough','-threads','1','-f','rawvideo','-']
            with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
                for i in range(spec['frames']):
                    raw=proc.stdout.read(size[0]*size[1]*4)
                    f=first+i
                    if len(raw)!=size[0]*size[1]*4 or pixel_md5_bgra(raw)!=expected[f]:
                        proc.kill()
                        raise ValueError(f'BGRA pixels do not match the pinned geometry at frame {f}')
                    Image.frombytes('RGBA',size,raw,'raw','BGRA').save(stage/f'geometry_{f:04}.png')
                if proc.stdout.read(1):
                    proc.kill()
                    raise ValueError('FFV1 part decoded excess frames')
                if proc.wait():
                    raise ValueError('FFV1 strict decode failed')
            first+=spec['frames']
        if first!=max(expected)+1:
            raise ValueError('FFV1 coverage mismatch')
        (stage/'job.json').write_bytes(job)
        (stage/'report.json').write_bytes(report)
        shutil.copyfile(evidence,stage/'source-evidence.zip')
        (stage/'geometry-origin.json').write_text(json.dumps(dict(kind=ORIGIN,entry=entry),indent=2)+'\n')
        stage.rename(out)
    return dict(origin=ORIGIN,frames=len(expected),source_entry=entry)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--entry',required=True)
    p.add_argument('--evidence',required=True)
    p.add_argument('--out',required=True)
    p.add_argument('parts',nargs='+')
    a=p.parse_args()
    print(json.dumps(restore(a.parts,a.evidence,a.out,a.entry),indent=2))
