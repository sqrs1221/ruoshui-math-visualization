"""Certify stored Blender vertex heights using the existing dyadic squared-radius oracle."""
import argparse
from decimal import Decimal as D, Context, ROUND_FLOOR, ROUND_CEILING, ROUND_HALF_EVEN
import hashlib
import math
from pathlib import Path
import numpy as np
from engine.fractal_dyadic_witness import dyadic_radius
from engine.fractal_relief import END, LIMIT, RES, mesh_arrays
from engine.frame_checkpoint import atomic_json

TOLERANCE=5e-6  # world coordinates
dn,up,near=(Context(prec=75,rounding=r) for r in (ROUND_FLOOR, ROUND_CEILING, ROUND_HALF_EVEN))

def logs(lo,hi):
    # Standard-library Decimal.ln is correctly rounded (half even). Widen one ulp.
    return near.next_minus(near.ln(lo)),near.next_plus(near.ln(hi))


def height_interval(result,bits,limit=LIMIT):
    """Given an outward squared-radius numerator over 2^(2*bits), enclose world z."""
    n,lo,hi=result
    if not n:return D('.75'),D('.75')
    unit=D(1<<(2*bits))
    l,L=logs(dn.divide(D(lo),unit),up.divide(D(hi),unit))
    l,L=logs(dn.divide(l,2),up.divide(L,2)); t,T=logs(D(2),D(2))
    # ln(ln|z|) may be negative, so both denominator endpoints matter.
    low=min(dn.divide(l,t),dn.divide(l,T)); high=max(up.divide(L,t),up.divide(L,T))
    nu=max(D(0),dn.subtract(n+1,high)); Nu=max(D(0),up.subtract(n+1,low))
    l,L=logs(dn.add(1,nu),up.add(1,Nu));t,T=logs(D(1+limit),D(1+limit))
    return dn.multiply(D('.75'),min(1,dn.divide(l,T))),up.multiply(D('.75'),min(1,up.divide(L,t)))


def audit():
    tables=[]
    for span in (.06,.008):
        xyz,_,_,_=mesh_arrays(END,span); xyz=xyz.astype('<f4')
        axis=np.linspace(-span/2,span/2,RES); used={}
        worst=-1.;mods=0;loc=None
        for i,z in enumerate(xyz[:,2]):
            y,x=divmod(i,RES)
            a,b=float(END.real+axis[x]),float(END.imag+axis[y])
            stored=D.from_float(float(z))
            for bits in (256,512,1024,2048):
                result=dyadic_radius(a,b,LIMIT,bits)
                if result is None:continue
                l,h=height_interval(result,bits)
                upper=math.nextafter(float(max(up.subtract(h,stored),up.subtract(stored,l))),math.inf)
                if upper<=TOLERANCE:break
            else:raise ValueError(('stored height not certified',span,y,x))
            used[bits]=used.get(bits,0)+1;mods+=result[0] or LIMIT
            if upper>worst:worst,loc=upper,[y,x]
        tables.append(dict(span=span,vertices=len(xyz),checked_moduli=mods,precision_bits=used,
                           max_abs_height_error_upper=worst,worst_row_col=loc,
                           xyz_float32_sha256=hashlib.sha256(xyz.tobytes()).hexdigest()))
        print(tables[-1],flush=True)
    return dict(method='Exact binary64 mesh inputs, shared outward dyadic orbit rectangles, outward Decimal logarithms; .75*clamp(log1p(smoothing)/log(257),0,1). Error in world units at stored float32 vertices only, not triangle interiors or infinite-set membership.',
                height_tolerance=TOLERANCE,surfaces=tables)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    atomic_json(p.parse_args().out,audit())
