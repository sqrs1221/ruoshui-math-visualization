"""Adaptive EP011 numerical QA: certify pixel-centre count AND smooth palette index.

Only audited points receive corrections; a successful audit is never a universal
certificate of the whole Mandelbrot plane or even of the entire raster.
"""
from functools import lru_cache

import mpmath as mp
import numpy as np



@lru_cache(None)
def palette():
    stops=[0,.24,.41,.56,.72,.87,1];cols=[[7,20,40],[16,49,77],[11,104,134],[37,163,164],[211,187,111],[249,171,78],[255,236,190]]
    return np.array([[np.interp(q,stops,col) for col in zip(*cols)] for q in np.linspace(0,1,4096)]).astype('uint8')


def certified_pixel(row,x,y,size=672,dps=160):
    """All comparisons use outward rectangles, including rounding to a palette index."""
    if not 0<=x<size or not 0<=y<size:raise ValueError('bad pixel')
    a=row['center'][0]+row['span']*((x+.5)/size-.5)
    b=row['center'][1]-row['span']*((y+.5)/size-.5)
    iv=mp.iv; old=iv.dps;iv.dps=dps
    try:
        z=iv.mpc(0); c=iv.mpc(iv.mpf(a),iv.mpf(b))
        for j in range(1,row['limit']+1):
            z=z*z+c;r=z.real*z.real+z.imag*z.imag
            if bool(r<=4):continue
            if not bool(r>4):raise ValueError('uncertain escape')
            nu=j+1-iv.ln(iv.ln(r)/2)/iv.ln(2)
            if not bool(nu>0):raise ValueError('uncertain log smoothing')
            q=4095*iv.ln(1+nu)/iv.ln(513)+iv.mpf('.5')
            ix=min(4095,int(float(q.a)))
            if not bool(q>=ix) or (ix<4095 and not bool(q<ix+1)):raise ValueError('uncertain palette index')
            return j,ix,palette()[ix].tolist()
        return 0,None,[7,17,34]
    finally:iv.dps=old
