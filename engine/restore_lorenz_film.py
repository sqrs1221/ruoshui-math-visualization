"""Restore EP021's SHA-pinned native VTK 0–21s; render only the missing 21–45s.

Requires the original M237 evidence zip (not included), repository dependencies
and the archive's rendering/TeX environment. No Blender or Manim credits here.
The new continuous score is the same PCM used for the M257 kinetic edition.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

import numpy as np
from engine.join_alpha import frame_hashes, sequence_digest
from engine.join_preview import check_audio
from engine.lorenz_score import make_lorenz_score
from engine.qa_hopf_archive import packets
from engine.restore_hopf_film import codec_signature

ZIP='4b99a7eb8a5003bd6a7bb3bd5d34bd02819b4b134826ccbd3932d87bfc527c30'
HEAD='5bf04aec7bdc628fd0229c2a35f6e88337d8144759bc53050c6bcf99a4ea1fbd'
TRAJECTORY='ed3ec7e1a6982ff1a0a136c32d133d7a57a43dcffead9f0b071e720bad833437'
SCORE='8f08241c8fea569d709eb0086d9bbe8a8da6ef4d1d7122b764f3d12d3fb6cf1b'
TAIL=((21,29),(29,37),(37,45))
FORMULAS=('1a43c3989f6b2080d1d42fae681a4e560a973c550cbce74d000088e5c436f9db',
          '2cbbc030ae6f5c88c9017efc1ab5c2c3ca4ef95d1efd40ecf61c8596005cfb2b',
          '45e8560bb2e2fcb42abfc3fddcf944f8bc5004cba152d182e07683fe67923880')
FOLDER='EP021_M237/4k00-21'
BETA_REFERENCE='EP021_M235/4k09-15/preview.mp4'
BETA_HASH='b273b0d7709a4e3db92436ffc33dc02fe10cce5bcd56380d6d8249620838758a'
RENDERER='5633aabb02a05b9f5e91caec92cb21498e7abf1bb72095e814ce8628d3f63946'
BLOB='b2236037b31bcec8dafebc4342c84d8c2b0162ff'
COLOR_ORIGINAL='469e53ad45b286ea0ba3fcb4b8cb5b20da8d98fff26cd08d2238505c0489d45b'
COLOR_LOCAL='a09e00652fbe50f0fc71c1284fffd3d72332d8859c872addd17e73dae5910b9b'

def digest(path):
    with Path(path).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def check(path, expected):
    if digest(path)!=expected: raise ValueError(f'wrong SHA-256: {path}')

def prepare(root,archive):
    check(archive,ZIP)
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if not (name.startswith(('source/',FOLDER+'/')) or
                    name in ('EP021_M237/4k18-21/trajectory.npz',BETA_REFERENCE)): continue
            target=root/name
            data=z.read(name)
            if name=='source/engine/color_pipeline.py':
                # Identical per-channel byte lookup; avoid optional OpenCV dependency.
                if hashlib.sha256(data).hexdigest()!=COLOR_ORIGINAL: raise ValueError('unexpected archival color helper')
                data=data.replace(b'import cv2\n',b'# Pillow applies the identical LUT to the three 8-bit planes.\n').replace(b'return cv2.LUT(rgb,LUT)',
                    b'from PIL import Image\n    return np.asarray(Image.fromarray(rgb).point(LUT.tolist()*3))')
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(data)
    check(root/FOLDER/'preview.mp4',HEAD)
    check(root/BETA_REFERENCE,BETA_HASH)
    check(root/'EP021_M237/4k18-21/trajectory.npz',TRAJECTORY)

def lut_proof(root):
    source=root/'source/engine/color_pipeline.py'; check(source,COLOR_LOCAL)
    check(root/'source/engine/lorenz_preview.py',RENDERER)
    spec=importlib.util.spec_from_file_location('lorenz_archive_color',source)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    v=np.arange(256,dtype=np.uint8)
    pixels=np.stack((v,np.roll(v,91),v[::-1]),axis=-1)[None,:,:]
    expected=module.LUT[pixels]; got=module.encode_rgb709(pixels)
    if not np.array_equal(got,expected): raise ValueError('RGB LUT mismatch')
    return dict(rgb_bytes_tested=768,values_per_plane=256,sha256=hashlib.sha256(got.tobytes()).hexdigest(),
                rendering_source_sha256=RENDERER,rendering_source_git_blob=BLOB,
                archival_color_helper_sha256=COLOR_ORIGINAL,local_color_helper_sha256=COLOR_LOCAL)


def render(root,span):
    a,b=span
    folder=root/f'tail{a}-{b}'
    if not (folder/'report.json').is_file():
        env=dict(os.environ,LP_NUM_THREADS='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
        subprocess.run([sys.executable,'-m','engine.lorenz_preview','--width','2160','--fps','60',
                        '--start',str(a),'--end',str(b),'--out',str(folder)],
                       cwd=root/'source',env=env,check=True)
    r=json.loads((folder/'report.json').read_bytes())
    if (r['source_interval'],r['width'],r['height'],r['fps'],r['frames'])!=([a,b],2160,3840,60,(b-a)*60):
        raise ValueError(f'invalid tail receipt: {span}')
    check(folder/'preview.mp4',r['sha256'])
    check(folder/'trajectory.npz',TRAJECTORY)
    if [f['png_sha256'] for f in r['formulas']]!=list(FORMULAS): raise ValueError('formula layer receipt differs')
    for i,sha in enumerate(FORMULAS,1): check(folder/f'F{i:02}.png',sha)
    return folder/'preview.mp4'

def join(root,clips):
    score=root/'score.wav'
    if not score.is_file():
        with np.load(root/'EP021_M237/4k18-21/trajectory.npz') as n: make_lorenz_score(score,n['distance'])
    check(score,SCORE)
    signature=codec_signature(clips[0])
    if any(codec_signature(p)!=signature for p in clips[1:]): raise ValueError('mismatched AVC configuration')
    out=root/'full'; out.mkdir(exist_ok=True)
    spans=[(0,21),*TAIL]
    with tempfile.TemporaryDirectory(dir=out) as td:
        temp=Path(td); files=[]
        for i,(clip,(a,b)) in enumerate(zip(clips,spans,strict=True)):
            subprocess.run(['ffmpeg','-y','-v','error','-xerror','-i',str(clip),'-map','0:v:0','-c','copy',str(temp/f'{i}.mp4')],check=True)
            files.append(f"file '{i}.mp4'\nduration {b-a}\n")
        playlist=temp/'concat.txt'; playlist.write_text(''.join(files))
        video=temp/'preview.mp4'
        subprocess.run(['ffmpeg','-y','-v','error','-xerror','-f','concat','-safe','0','-i',str(playlist),
                        '-i',str(score),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','320k',
                        '-movflags','+faststart',str(video)],check=True)
        if codec_signature(video)!=signature: raise ValueError('joined AVC configuration changed')
        coded=packets(video,clips) # full VCL identity on the exact presentation grid
        audio=check_audio(video,2160000)
        report={'episode':'EP021','edition':'historical VTK native engineering film','width':2160,'height':3840,'fps':60,
                'frames':2700,'duration':45,'source_interval':[0,45],'sha256':digest(video),'trajectory_sha256':TRAJECTORY,
                'score_sha256':SCORE,'archive_sha256':ZIP,'restored_frames':1260,'new_frames':1440,
                'segments':[dict(interval=s,sha256=digest(p)) for s,p in zip(spans,clips,strict=True)],
                'lut_proof':lut_proof(root),'video_reencoded':False,'continuous_audio_encoded_once':True,'aac_target_kbps':320,'coded_video':coded,'avc_signature':signature,'audio_timing':audio,
                'physical_mobile_playback':'NOT_RUN','formal_master':'NOT_RUN'}
        video.replace(out/'preview.mp4')
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    return report

def decoded_proof(root):
    """Optional slower, second audit: compare the decoded YUV for all 2,700 frames.
    
    Cache only the manifest-pinned head hash list. The other sources and output
    are decoded directly. This does not substitute a picture for a packet.
    """
    head=root/FOLDER
    check(head/'preview.mp4',HEAD)
    cached=root/'verified-head-framemd5.txt'
    expected=(cached.read_text().splitlines() if cached.is_file() else
              frame_hashes(head/'preview.mp4','yuv420p'))
    if len(expected)!=1260 or sequence_digest(expected)!='fb1c8628acfced9ba32b81be3e13b7db8ad25225e9409709228deb85b952fa80':
        raise ValueError('recovered head decoded hash sequence differs')
    # Decode the new final output and the independent inputs concurrently.
    with ThreadPoolExecutor(max_workers=3) as pool:
        final=pool.submit(frame_hashes,root/'full/preview.mp4','yuv420p')
        jobs=[(a,b,pool.submit(frame_hashes,root/f'tail{a}-{b}'/'preview.mp4','yuv420p')) for a,b in TAIL]
        for a,b,job in jobs:
            decoded=job.result()
            if len(decoded)!=(b-a)*60: raise ValueError('tail decode count mismatch')
            expected.extend(decoded)
        actual=final.result()
    if actual!=expected or len(actual)!=2700: raise ValueError('decoded full frame differences')
    proof=dict(frames=2700,pixel_format='yuv420p',method='MD5 per decoded frame, SHA-256 of ordered list',
               decoded_sequence_sha256=sequence_digest(actual),video_sha256=digest(root/'full/preview.mp4'))
    (root/'full/decoded-proof.json').write_text(json.dumps(proof,indent=2)+'\n')
    return proof


def run(archive,root,jobs=1):
    if jobs not in (1,2,3): raise ValueError('jobs must be 1, 2 or 3')
    root=root.resolve();prepare(root,archive)
    with ThreadPoolExecutor(max_workers=jobs) as pool: tails=list(pool.map(lambda s:render(root,s),TAIL))
    return join(root,[root/FOLDER/'preview.mp4',*tails])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--jobs',type=int,default=1)
    p.add_argument('--decoded-proof',action='store_true',help='also compare all decoded video frames')
    a=p.parse_args();print(run(a.archive,a.out,a.jobs)['sha256'])
    if a.decoded_proof: print(decoded_proof(a.out))
