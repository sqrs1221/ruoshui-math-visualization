"""Resumable lossless native EP011 panel cache keyed by the actual numerical inputs.

This optional cache stores RGB *before* any title, badge, colour conversion or
video encoding. A 672px panel cannot satisfy a 1344px request. A missing panel
is computed; a present but corrupt/stale panel fails closed.
"""
import argparse
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import struct
import tempfile
import zlib

import numpy as np
import numba
from engine import fractal_zoom
from engine.fractal_zoom import native_pixels, native_window, _escape_pixel
from engine.fractal_extended import kernel, pixels as extended_pixels

SENT=((23,57),(141,369),(334,211),(335,335),(429,33),(500,500),(633,608))


def sentinel_pixels(k):
    # Fixed lower-right child of a 1080 reference cell; the new sample lies
    # at its own physical pixel centre, not the centre of the older cell.
    return [(k*x+k-1,k*y+k-1) for x,y in SENT]


@lru_cache(None)
def signature(size, extended=False):
    return {'extended':kernel()[1] if (size==1344 or extended) else None, 'engine_sha256': hashlib.sha256(Path(fractal_zoom.__file__).read_bytes()).hexdigest(),
            'numpy':np.__version__, 'numba':numba.__version__, 'schema':2}


def panel(j,size,cache=None,*,extended=False):
    if size not in (672,1344) or not 0<=j<1080:
        raise ValueError('unsupported native field or time')
    c,span,n,dtype=native_window(j/1079)
    wide=size==1344 or extended
    sent=sentinel_pixels(size//672)
    key=dict(frame=j+900,center=[c.real,c.imag],span=span,limit=n,precision='longdouble' if wide else dtype)
    contract=dict(**key,pixel_size=size,signature=signature(size,extended),xy=[list(pair) for pair in sent])
    target=None if cache is None else Path(cache)/(f'{size}-extended' if extended and size!=1344 else str(size))/f'{j:04}.panel'
    if target is not None and target.is_file():
        with target.open('rb') as f:
            h=struct.unpack('<I',f.read(4))[0]
            if not 0<h<8192: raise ValueError('invalid panel header')
            header=json.loads(f.read(h)); data=zlib.decompress(f.read())
        if header.get('contract')!=contract or len(data)!=size*size*3 or hashlib.sha256(data).hexdigest()!=header.get('rgb_sha256'):
            raise ValueError('panel contract/content mismatch')
        row=header['row']
        if any(key[k]!=row.get(k) for k in key) or not .05<=row['escape_fraction']<=.95 or len(row['sentinels'])!=len(sent):
            raise ValueError('invalid cache trace')
        payload_sha=hashlib.sha256(json.dumps([contract,row,header['rgb_sha256']],sort_keys=True).encode()).hexdigest()
        if payload_sha!=header['payload_sha256']:raise ValueError('panel header trace checksum mismatch')
        return row,np.frombuffer(data,np.uint8).reshape(size,size,3)
    counts,rgb=extended_pixels(c,span,size,n) if wide else native_pixels(c,span,size,n,dtype)
    frac=np.count_nonzero(counts)/counts.size
    if not .05<=frac<=.95: raise ValueError(('empty visual field',j+900,frac))
    row=dict(**key,escape_fraction=frac,sentinels=[int(counts[y,x]) for x,y in sent])
    if wide:
        row['input_precision']='binary64'
        row['baseline_binary64_sentinels']=[int(_escape_pixel(c.real+span*((x+.5)/size-.5),
                         c.imag-span*((y+.5)/size-.5),n)[0]) for x,y in sent]
    if target is not None:
        target.parent.mkdir(parents=True,exist_ok=True)
        sha=hashlib.sha256(memoryview(rgb)).hexdigest()
        sig=hashlib.sha256(json.dumps([contract,row,sha],sort_keys=True).encode()).hexdigest()
        header=json.dumps(dict(contract=contract,row=row,rgb_sha256=sha,payload_sha256=sig),separators=(',',':')).encode()
        with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as f:
            tmp=Path(f.name)
            try:
                f.write(struct.pack('<I',len(header)));f.write(header);f.write(zlib.compress(memoryview(rgb),1))
                f.flush()
                os.replace(tmp,target)
            finally:tmp.unlink(missing_ok=True)
    return row,rgb


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--size',type=int,choices=(672,1344),default=1344)
    p.add_argument('--extended',action='store_true',help='use long-double iteration even on the 672px native field')
    a=p.parse_args()
    for i in range(1080):
        panel(i,a.size,a.out,extended=a.extended)
        if i%60==0 or i==1079:print(f'native zoom fields: {i+1}/1080',flush=True)
