"""Certify disagreements between two native escape/colour kernels on the EP011 window.

Screening is exhaustive over raster cells, not exhaustive over integration
errors: matching finite-precision computations may both be wrong.
"""
import argparse, gzip, hashlib, json, os, struct, tempfile, zlib
from pathlib import Path
import numpy as np
from engine.fractal_panel_cache import panel, sentinel_pixels
from engine.fractal_extended import pixels
from engine.fractal_zoom import native_pixels
from engine.fractal_precision_audit import certified_pixel
from engine.frame_checkpoint import atomic_json

N=672
def sha(x):return hashlib.sha256(x).hexdigest()
def scan(base,out,start=0,stop=1080):
    out.mkdir(exist_ok=True,parents=True)
    for j in range(start,stop):
        source=base/'672-extended'/f'{j:04}.panel'
        if not source.is_file():raise FileNotFoundError(source)
        row,original=panel(j,N,base,extended=True)
        key=(complex(*row['center']),row['span'],N,row['limit'])
        a,r=native_pixels(*key,'float64'); b,s=pixels(*key)
        if not np.array_equal(original,s):raise ValueError(('base not reproduced',j))
        loc=np.argwhere((a!=b)|np.any(r!=s,axis=2))
        cases=[[int(x),int(y),int(a[y,x]),int(b[y,x]),s[y,x].tolist()] for y,x in loc]
        atomic_json(out/f'{j:04}.json',dict(frame=j+900,base_panel_sha256=sha(source.read_bytes()),
            base_rgb_sha256=sha(memoryview(original)),checked=len(cases),cases=cases))
        if j%30==0:print('screened',j,flush=True)

def repair_one(j,base,out,repaired):
    src=base/'672-extended'/f'{j:04}.panel'
    dst=repaired/'672-extended'/f'{j:04}.panel'
    dst.parent.mkdir(parents=True,exist_ok=True)
    if base.resolve()==repaired.resolve():raise ValueError('refusing in-place cache repair')
    record=json.loads((out/'screen'/f'{j:04}.json').read_text())
    raw=src.read_bytes()
    if record['frame']!=900+j or sha(raw)!=record['base_panel_sha256']:raise ValueError('base source changed')
    row,original=panel(j,N,base,extended=True)
    if sha(memoryview(original))!=record['base_rgb_sha256']:raise ValueError('source RGB changed')
    coords=[(v[0],v[1]) for v in record['cases']]
    if record['checked']!=len(coords) or len(coords)!=len(set(coords)) or any(not(0<=x<N and 0<=y<N) for x,y in coords):
        raise ValueError('invalid recorded candidate set')
    field=original.copy(); fixes=[]; proofs=[];delta=0; anchors=sentinel_pixels(1)
    for x,y,binary,old,oldrgb in record.pop('cases'):
        for d in [160,320,640,1280]:
            try: k,index,rgb=certified_pixel(row,x,y,size=N,dps=d);break
            except ValueError:
                if d==1280:raise
        if oldrgb!=original[y,x].tolist():raise ValueError('old pixel changed')
        item=dict(frame=j+900,x=x,y=y,binary64_count=binary,old_count=old,count=k,
                  palette_index=index,old_rgb=oldrgb,rgb=rgb,digits=d)
        proofs.append(item)
        if old==k and rgb==oldrgb:continue
        fixes.append(item);field[y,x]=rgb
        delta+=int(bool(k))-int(bool(old))
        if (x,y) in anchors:row['sentinels'][anchors.index((x,y))]=k
    if fixes:
        size=struct.unpack('<I',raw[:4])[0]
        header=json.loads(raw[4:4+size]);rgb_sha=sha(memoryview(field))
        row['escape_fraction']=(round(row['escape_fraction']*N*N)+delta)/(N*N)
        row['certified_corrections']=len(fixes)
        row['basis_panel_sha256']=record['base_panel_sha256']
        header.update(row=row,rgb_sha256=rgb_sha,
            payload_sha256=sha(json.dumps([header['contract'],row,rgb_sha],sort_keys=True).encode()))
        enc=json.dumps(header,separators=(',',':')).encode()
        tmp=dst.with_suffix('.tmp')
        tmp.write_bytes(struct.pack('<I',len(enc))+enc+zlib.compress(memoryview(field),1))
        os.replace(tmp,dst)
    elif not dst.exists():
        os.link(src,dst)
    replay,read=panel(j,N,repaired,extended=True)
    if replay!=row or not np.array_equal(field,read):raise ValueError('corrected readback failed')
    obj=dict(**record,panel_sha256=sha(dst.read_bytes()),rgb_sha256=sha(memoryview(field)),corrections=fixes)
    (out/'witnesses').mkdir(exist_ok=True);(out/'records').mkdir(exist_ok=True)
    atomic_json(out/'witnesses'/f'{j:04}.json',proofs)
    atomic_json(out/'records'/f'{j:04}.json',obj)

def repair_stream(base,out,repaired,start,stop,step):
    import time
    for j in range(start,stop,step):
        path=out/'screen'/f'{j:04}.json'
        while not path.is_file(): time.sleep(.15)
        repair_one(j,base,out,repaired)
        if j%32==0:print('certified',j,flush=True)

def replay_manifest(base,out,repaired,expected_sha256):
    """Restore a checksum-pinned cache from its unchanged base and compact manifest.

    Re-certifies every published correction, and checks the entire restored
    file and RGB hashes. This restores the product; it does not repeat the
    all-pixel sensitivity screen or substitute for that independent audit.
    """
    if base.resolve()==repaired.resolve():raise ValueError('refusing in-place replay')
    raw=out.read_bytes()
    if not expected_sha256 or sha(raw)!=expected_sha256:raise ValueError('expected manifest hash mismatch')
    m=json.loads(raw)
    if m.get('schema')!='ep011-sensitive-pixel-repairs-v1' or m.get('size')!=N or len(m['frames'])!=1080:
        raise ValueError('invalid precision manifest')
    with tempfile.TemporaryDirectory(prefix='ep011-replay-') as t:
        audit=Path(t); (audit/'screen').mkdir()
        for j,entry in enumerate(m['frames']):
            if entry['frame']!=900+j:raise ValueError('wrong ordered frame')
            cf=entry['corrections']
            record={k:entry[k] for k in ('frame','base_panel_sha256','base_rgb_sha256')}
            record.update(checked=len(cf),cases=[[c[k] for k in ('x','y','binary64_count','old_count','old_rgb')] for c in cf])
            atomic_json(audit/'screen'/f'{j:04}.json',record)
            repair_one(j,base,audit,repaired)
            actual=json.loads((audit/'records'/f'{j:04}.json').read_text())
            for key in ('base_panel_sha256','base_rgb_sha256','panel_sha256','rgb_sha256','corrections'):
                if entry[key]!=actual[key]:raise ValueError(('replay mismatch',j,key))

def finish(base,out,repaired):
    rows=[json.loads((out/'records'/f'{j:04}.json').read_text()) for j in range(1080)]
    allfix=[c for r in rows for c in r['corrections']]
    if not all(r['frame']==j+900 for j,r in enumerate(rows)):raise ValueError('incomplete or disordered frame evidence')
    # Hash all witness files, including unmodified candidates, in ordered frame order.
    dig=hashlib.sha256()
    for j,r in enumerate(rows):
        witness=(out/'witnesses'/f'{j:04}.json').read_bytes()
        cases=json.loads(witness)
        fixes=[q for q in cases if q['count']!=q['old_count'] or q['old_rgb']!=q['rgb']]
        if len(cases)!=r['checked'] or fixes!=r['corrections']:raise ValueError(('candidate proof set mismatch',j))
        dig.update(hashlib.sha256(witness).digest())
        for root,key in [(base,'base_panel_sha256'),(repaired,'panel_sha256')]:
            if sha((root/'672-extended'/f'{j:04}.panel').read_bytes())!=r[key]:raise ValueError(('recorded file changed',j,key))
    totals=dict(screened=N*N*1080,candidates=sum(r['checked'] for r in rows),corrections=len(allfix),
                count=sum(c['count']!=c['old_count'] for c in allfix),rgb=sum(c['rgb']!=c['old_rgb'] for c in allfix),
                escape_status_at_cap=sum(bool(c['count'])!=bool(c['old_count']) for c in allfix),
                corrected_frames=sum(bool(r['corrections']) for r in rows))
    # Preserve the full decision trail compactly, including certified candidates
    # whose base pixel needed no change, without adding 1080 files to Git.
    trail=out/'witnesses.jsonl.gz'
    with trail.open('wb') as f, gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as z:
        for j in range(1080):
            cases=json.loads((out/'witnesses'/f'{j:04}.json').read_text())
            z.write(json.dumps([900+j,cases],sort_keys=True,separators=(',',':')).encode()+b'\n')
    obj=dict(witnesses_jsonl_gz_sha256=sha(trail.read_bytes()),schema='ep011-sensitive-pixel-repairs-v1' ,size=N,scope='every binary64 vs long-double escape-count OR displayed RGB disagreement at the exact binary64 pixel coordinates; matching cells not certified',
             totals=totals,ordered_witness_files_sha256=dig.hexdigest(),frames=rows)
    atomic_json(out/'manifest.json',obj);print(totals,'manifest',sha((out/'manifest.json').read_bytes()),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('base',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--start',type=int,default=0);p.add_argument('--stop',type=int,default=1080);p.add_argument('--step',type=int,default=1)
    p.add_argument('--repaired',type=Path);p.add_argument('--mode',choices=('scan','repair','finish','replay'),default='scan')
    p.add_argument('--manifest-sha256',help='required trusted manifest hash for replay; OUT then names the manifest file')
    a=p.parse_args()
    if a.mode=='scan':scan(a.base,a.out/'screen',a.start,a.stop)
    elif a.mode=='repair':repair_stream(a.base,a.out,a.repaired,a.start,a.stop,a.step)
    elif a.mode=='replay':replay_manifest(a.base,a.out,a.repaired,a.manifest_sha256)
    else:finish(a.base,a.out,a.repaired)
