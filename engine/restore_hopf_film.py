"""Prepare the manifest-pinned EP008 UHD archives, render only gaps, then join without resizing.

Start in the checkout root. Accept only the M225 renderer with its original Git
blob identity. Preserve historical receipt bytes, including the M229C spelling
'interval'; record replacements as new inputs, never as recovered originals.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

from engine.join_alpha import digest
from engine.join_preview import join
from engine.recover_archive import candidates, place

MANIFEST = Path('episodes/EP008/manifest.json')
BLOB = '5d2820b53b77e92d3bffae8a0fd1ca0ece302242'
RENDERER_SHA256 = 'de206478abc9158295b9b805c7c41106193924ddbf8d84e971b42061697bd039'
GLB = 'ab27c5dc1c487249b2827723bb8d1b5e35657cdce0afb44f879beb327f42ef99'
SCORE = 'a894bbdec552e7b103e5ee10545b288f87879e09db6a1952c0be0aa09988190c'


def gaps(intervals):
    cursor = 0
    for a,b in sorted(intervals):
        if not cursor <= a < b <=45:
            raise ValueError('overlap or invalid section')
        if cursor < a:
            # At the cut at 3 seconds, the scene changes object and projection framing.
            for x,y in zip([cursor]+[c for c in (3,) if cursor<c<a],
                           [c for c in (3,) if cursor<c<a]+[a]):
                yield x,y
        cursor = b
    if cursor <45:
        yield cursor,45


def checked_place(root, dest, data):
    status = place(root, dest, data, True)
    if status not in ('RESTORED','ALREADY_MATCHED'):
        raise ValueError(f'{status}: {dest}')


def prepare(root, sources):
    manifest=json.loads(MANIFEST.read_bytes())
    sections={s['sha256']:s for k,g in manifest.items() if k.startswith('native_4k_')
              for s in g['sections']}
    bundles={g['receipt_bundle_sha256']:k for k,g in manifest.items()
             if k.startswith('native_4k_') and 'receipt_bundle_sha256' in g}
    sizes={s['bytes'] for s in sections.values()}
    found={}
    for src in sources:
        package_hash=digest(src)
        with zipfile.ZipFile(src) as z:
            member='source/engine/hopf_preview.py'
            if member in z.namelist() and z.getinfo(member).file_size==9588:
                raw=z.read(member)
                obj=b'blob '+str(len(raw)).encode()+b'\0'+raw
                if hashlib.sha1(obj).hexdigest()==BLOB:
                    checked_place(root,'historical.py',raw)
        for _, media, report in candidates(src, sizes):
            s=sections.get(hashlib.sha256(media).hexdigest())
            if not s: continue
            if not report or hashlib.sha256(report).hexdigest()!=s['report_sha256']:
                raise ValueError(f'original report hash mismatch: {s["path"]}')
            r=json.loads(report)
            iv=tuple(s['interval'])
            if (tuple(r.get('source_interval',r.get('interval',[])))!=iv or
                  (r['width'],r['height'],r['fps'],r['frames'],r['sha256']) !=
                  (2160,3840,60,(iv[1]-iv[0])*60,s['sha256'])):
                raise ValueError('archive disagrees with manifest')
            f=Path('archived')/Path(s['path']).parent
            checked_place(root,f/'preview.mp4',media)
            checked_place(root,f/'original-report.json',report)
            r['source_interval']=list(iv)
            checked_place(root,f/'report.json',json.dumps(r,indent=2).encode()+b'\n')
            found[iv]={'folder':str(f),'mode':'manifest-hash-matched','sha256':s['sha256'],
                       'report_sha256':s['report_sha256'],'package_sha256':package_hash,
                       'manifest_package_group':bundles.get(package_hash)}
    if not found:
        raise ValueError('provide EP008 historical receipt ZIPs; not rerendering from scratch')
    missing=list(gaps(found))
    for a,b in missing:
        found[(a,b)]={'folder':f'new{a}-{b}','mode':'rerender','source_blob':BLOB}
    timeline=[dict(interval=list(iv),**r) for iv,r in sorted(found.items())]
    (root/'timeline.json').write_text(json.dumps(timeline,indent=2)+'\n')
    return timeline


def codec_signature(path):
    raw=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
        '-show_data_hash','sha256','-show_entries',
        'stream=codec_name,profile,level,width,height,pix_fmt,color_range,color_space,color_transfer,color_primaries,extradata_hash',
        '-of','json',str(path)])
    sig=json.loads(raw)['streams'][0]
    if not sig.get('extradata_hash','').startswith('SHA256:'):
        raise ValueError('H.264 codec configuration not verified')
    return sig


def run(root, sources, glb, prepare_only=False):
    root=root.resolve();root.mkdir(parents=True,exist_ok=True)
    timeline=prepare(root,sources)
    if prepare_only: return
    if any(r['mode']=='rerender' for r in timeline) and digest(root/'historical.py')!=RENDERER_SHA256:
        raise ValueError('historical renderer not authenticated')
    if digest(glb)!=GLB: raise ValueError('wrong Sculta asset')
    for s in timeline:
        folder=root/s['folder']
        if s['mode']=='rerender':
            if not (folder/'report.json').is_file():
                a,b=s['interval']
                env=dict(os.environ);env['PYTHONPATH']=str(Path.cwd())+os.pathsep+env.get('PYTHONPATH','')
                subprocess.run([sys.executable,str(root/'historical.py'),'--width','2160','--fps','60',
                    '--glb',str(glb),'--out',str(folder),'--start',str(a),'--end',str(b)],env=env,check=True)
            r=json.loads((folder/'report.json').read_bytes())
            if (r['source_interval']!=s['interval'] or r['node_asset']['sha256']!=GLB or
                r['sha256']!=digest(folder/'preview.mp4')): raise ValueError('bad regenerated segment')
            s['sha256']=r['sha256']
    signatures=[codec_signature(root/s['folder']/'preview.mp4') for s in timeline]
    if any(sig!=signatures[0] for sig in signatures):
        raise ValueError('incompatible stream or AVC SPS/PPS; do not splice')
    score=root/'score.wav'
    if not score.exists():
        from engine.lorenz_score import make_cued_score
        make_cued_score(score,2040,80034,45)
    if digest(score)!=SCORE: raise ValueError('kinetic score differs from original')
    (root/'timeline.json').write_text(json.dumps(timeline,indent=2)+'\n')
    return join([root/s['folder'] for s in timeline],score,root/'full',gain_db=0,
                provenance={'episode':'EP008','historical_manifest_sha256':digest(MANIFEST),
                            'sections':timeline,'codec_signature':signatures[0]},audio_kbps=320)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--glb',type=Path,default=Path('renders/sculta_smoke/sphere.glb'))
    p.add_argument('--prepare-only',action='store_true')
    p.add_argument('receipt_zips',nargs='+',type=Path)
    a=p.parse_args();run(a.out,a.receipt_zips,a.glb,a.prepare_only)
