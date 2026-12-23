"""Checked extended-precision escape kernel. No -ffast-math or fused operations."""
import ctypes as ct
from functools import lru_cache
import hashlib
import math
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import numpy as np
from engine.fractal_zoom import PALETTE

FLAGS=('-O3','-std=c11','-fPIC','-shared','-fopenmp','-fno-fast-math','-ffp-contract=off','-fexcess-precision=standard')
SOURCE=Path(__file__).with_suffix('.c')


@lru_cache(None)
def kernel():
    cc=os.environ.get('EP011_CC','gcc')
    compiler=subprocess.check_output([cc,'--version'],text=True).splitlines()[0]
    with TemporaryDirectory(prefix='ep011-wider-') as t:
        so=Path(t)/'fractal.so'
        subprocess.run([cc,*FLAGS,str(SOURCE),'-lm','-o',str(so)],check=True)
        lib=ct.CDLL(str(so))
    bits=lib.ep_mantissa()
    if bits<64: raise RuntimeError('EP011 4K recurrence requires at least 64 significand bits')
    ptr=ct.c_void_p; num=ct.c_int
    lib.ep_pixels.argtypes=[num,num,num,ptr,ptr,ptr,num,ptr,ptr]
    lib.ep_pixels.restype=None
    lib.ep_points.argtypes=[num,ptr,ptr,ptr,ptr]
    lib.ep_points.restype=None
    return lib,dict(source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),compiler=compiler,
                    flags=list(FLAGS),significand_bits=bits,coordinate_inputs='binary64',
                    recurrence='C long double',strict_test='x*x+y*y > 4 in long double',
                    palette='binary64 after escape',table_sha256=hashlib.sha256(memoryview(PALETTE)).hexdigest())


def sample_points(a,b,caps):
    a=np.ascontiguousarray(a,np.float64); b=np.ascontiguousarray(b,np.float64)
    caps=np.ascontiguousarray(caps,np.int32)
    if not (a.ndim==1 and a.shape==b.shape==caps.shape and 0<len(a)<=2**31-1
            and np.isfinite(a).all() and np.isfinite(b).all() and np.all((1<=caps)&(caps<=512))):
        raise ValueError('incompatible point arrays')
    o=np.empty(len(a),np.uint16); kernel()[0].ep_points(len(a),a.ctypes.data,b.ctypes.data,caps.ctypes.data,o.ctypes.data)
    return o


def pixels(center,span,size,cap):
    if (not isinstance(size,int) or not isinstance(cap,int) or not 2<=size<=1344
            or not 0<span<=3.25 or not 1<=cap<=512
            or not math.isfinite(center.real) or not math.isfinite(center.imag)):
        raise ValueError('invalid native input')
    unit=(np.arange(size,dtype=np.float64)+.5)/size-.5
    xs=center.real+span*unit;ys=center.imag-span*unit
    c=np.empty((size,size),np.uint16);rgb=np.empty((size,size,3),np.uint8)
    threads=int(os.getenv('NUMBA_NUM_THREADS','2'))
    if not 1<=threads<=256:raise ValueError('invalid OpenMP thread count')
    kernel()[0].ep_pixels(size,cap,threads,xs.ctypes.data,ys.ctypes.data,PALETTE.ctypes.data,
                          len(PALETTE),c.ctypes.data,rgb.ctypes.data)
    return c,rgb
