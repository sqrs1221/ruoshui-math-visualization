"""Archive a sealed contiguous Blender job as pixel-verified FFV1 portrait chunks."""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from engine.frame_checkpoint import digest


def frame_hashes(inputs, count, size, fps):
    cmd=['ffmpeg','-v','error','-xerror','-threads','1',*inputs,'-map','0:v:0',
         '-pix_fmt','bgra','-threads','1','-f','framemd5','-']
    rows=subprocess.check_output(cmd,text=True).splitlines()
    if f'#tb 0: 1/{fps}' not in rows or f'#dimensions 0: {size[0]}x{size[1]}' not in rows:
        raise ValueError('unexpected frame hash grid')
    values=[]
    for row in rows:
        if row.startswith('#'):
            continue
        fields=[x.strip() for x in row.split(',')]
        i=len(values)
        if list(map(int,fields[:5]))!=[0,i,i,1,size[0]*size[1]*4]:
            raise ValueError('unexpected geometry frame timestamp or size')
        values.append(fields[5])
    if len(values)!=count:
        raise ValueError('unexpected geometry frame count')
    return values


def archive(root,out,part_frames=24,max_bytes=20*1024**2):
    root,out=Path(root),Path(out)
    if not 0<part_frames or not 0<max_bytes<=(20*1024**2):
        raise ValueError('invalid part limits')
    r=json.loads((root/'report.json').read_text())
    if r['status']!='GEOMETRY_ONLY' or (r['width'],r['height']) not in (
            (540,960),(720,1280),(1080,1920),(2160,3840)) or r['fps'] not in (30,60):
        raise ValueError('expected sealed native geometry')
    if r['job_sha256']!=digest(root/'job.json'):
        raise ValueError('job digest mismatch')
    frames=[x['frame'] for x in r['frames']]
    if not frames or frames!=list(range(frames[0],frames[-1]+1)):
        raise ValueError('expected consecutive geometry frames')
    for item in r['frames']:
        name=f'geometry_{item["frame"]:04}.png'
        if item['path']!=name or digest(root/name)!=item['sha256']:
            raise ValueError('original PNG does not match the sealed receipt')
    out.mkdir(parents=True,exist_ok=False)
    size=(r['width'],r['height']); fps=r['fps']
    hashes=[]; parts=[]
    def pack(first,last):
        number=len(parts)+1
        count=last-first
        src=['-framerate',str(fps),'-start_number',str(first),'-i',str(root/'geometry_%04d.png'),'-frames:v',str(count)]
        pending=out/f'geometry-{number:02}.pending.mkv'
        subprocess.run(['ffmpeg','-v','error','-xerror','-threads','1',*src,'-an',
                        '-c:v','ffv1','-pix_fmt','bgra','-level','3','-coder','1','-context','1','-g','1',
                        '-slices','4','-slicecrc','1','-threads','1',str(pending)],check=True)
        if pending.stat().st_size>max_bytes:
            pending.unlink()
            if count==1:
                raise ValueError('one geometry frame exceeds the part limit')
            middle=(first+last)//2
            pack(first,middle)
            pack(middle,last)
            return
        original=frame_hashes(src,count,size,fps)
        if frame_hashes(['-i',str(pending)],count,size,fps)!=original:
            raise ValueError('FFV1 does not reproduce the source BGRA pixels')
        path=out/f'geometry-{number:02}.mkv'
        pending.replace(path)
        parts.append(dict(file=path.name,bytes=path.stat().st_size,sha256=digest(path),frames=count,global_frames=[first,last]))
        hashes.extend(original)
    for first in range(frames[0],frames[-1]+1,part_frames):
        pack(first,min(first+part_frames,frames[-1]+1))
    timeline='\n'.join([f'#tb 0: 1/{fps}','#hash: MD5'] + [
        f'0,{i},{i},1,{size[0]*size[1]*4},{h}' for i,h in enumerate(hashes)])+'\n'
    (out/'source-alpha.md5').write_text(timeline)
    result=dict(kind='FFV1_BGRA_PIXEL_EXACT',width=size[0],height=size[1],fps=fps,frames=len(hashes),
                global_frames=[frames[0],frames[-1]+1],parts=parts)
    (out/'parts.json').write_text(json.dumps(result,indent=2)+'\n')
    return result



def seal_recovery(root, archived, evidence):
    """Package a verified archive's original job, receipt and BGRA witnesses.

    Run after archive() has decoded/compared each volume. Recheck its recorded
    byte hashes without rendering or re-encoding; the resulting entry can be
    added to the episode manifest consumed by recover_lorenz_geometry.
    """
    from engine.recover_lorenz_geometry import read_evidence

    root, archived, evidence = map(Path, (root, archived, evidence))
    r = json.loads((root/'report.json').read_bytes())
    a = json.loads((archived/'parts.json').read_bytes())
    if (r['status'] != 'GEOMETRY_ONLY' or a['kind'] != 'FFV1_BGRA_PIXEL_EXACT'
            or r['job_sha256'] != digest(root/'job.json')
            or any(a[k] != r[k] for k in ('width', 'height', 'fps'))):
        raise ValueError('archive is not bound to this sealed native job')
    first, last = a['global_frames']
    fps = a['fps']
    if (not 0 <= first < last or a['frames'] != last-first
            or [x['frame'] for x in r['frames']] != list(range(first,last))):
        raise ValueError('archive coverage differs from the sealed native job')
    cursor = first
    for i, part in enumerate(a['parts'], 1):
        name = f'geometry-{i:02}.mkv'
        start, stop = part['global_frames']
        src = archived / name
        if (part['file'] != name or start != cursor or not start < stop <= last
                or part['frames'] != stop-start or part['bytes'] != src.stat().st_size
                or part['sha256'] != digest(src)):
            raise ValueError('archived FFV1 volume hash, order or span differs')
        cursor = stop
    if cursor != last:
        raise ValueError('archived FFV1 coverage has a gap')
    evidence.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=evidence.parent, prefix='.seal-') as folder:
        tmp = Path(folder)
        pending = tmp/'evidence.zip'
        with ZipFile(pending,'w') as z:
            files = {'geometry/job.json':root/'job.json','geometry/report.json':root/'report.json',
                     'source-alpha.md5':archived/'source-alpha.md5'}
            for name,path in files.items():
                info = ZipInfo(name)
                info.compress_type = ZIP_DEFLATED
                z.writestr(info,path.read_bytes())
        entry = dict(status='PIXEL_EXACT_NATIVE_GEOMETRY_ARCHIVED',
                     width=a['width'], height=a['height'], fps=fps, frames=a['frames'],
                     source_interval=[first/fps,last/fps],
                     evidence=dict(filename=evidence.name, bytes=pending.stat().st_size, sha256=digest(pending)),
                     lossless_geometry=dict(parts=a['parts'], canonical_pixel_format='BGRA',
                                            original_png_bytes_restored=False))
        manifest = tmp/'manifest.json'
        manifest.write_text(json.dumps({'check':entry}))
        read_evidence(pending,'check',manifest)
        if evidence.exists():
            if digest(evidence) != entry['evidence']['sha256']:
                raise ValueError('refusing to overwrite different recovery evidence')
        else:
            pending.replace(evidence)
    return entry


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--geometry',required=True)
    p.add_argument('--out',required=True)
    p.add_argument('--part-frames',type=int,default=24)
    p.add_argument('--seal-evidence',type=Path,help='seal an existing --out archive; no re-encoding')
    a=p.parse_args()
    result=seal_recovery(a.geometry,a.out,a.seal_evidence) if a.seal_evidence else archive(a.geometry,a.out,a.part_frames)
    print(json.dumps(result,indent=2))
