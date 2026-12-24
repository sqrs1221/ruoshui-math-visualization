"""Independent outward fixed-point oracle for EP011 correction records.

Each endpoint is a Python integer divided by 2**bits. Products are exact;
floor/ceiling divisions make the next iterate an enclosure. Neither the
production long-double recurrence nor mpmath complex interval multiplication
is reused. The smooth palette's transcendentals still use mpmath intervals.
"""
import argparse
import hashlib
import json
from pathlib import Path
import mpmath as mp
from engine.frame_checkpoint import atomic_json
from engine.fractal_zoom import PALETTE


def square(l,h):
    a=l*l;b=h*h
    return (0 if l<=0<=h else min(a,b)),max(a,b)


def dyadic_radius(a,b,cap,bits=256):
    """(count,low,high) for exact squared radius / 2**(2*bits), or None on straddle."""
    D=1<<bits; threshold=4*D*D
    ar=a.as_integer_ratio();ai=b.as_integer_ratio()
    if D%ar[1] or D%ai[1]:raise ValueError('precision insufficient for exact input')
    a=ar[0]*(D//ar[1]); b=ai[0]*(D//ai[1])
    l=h=p=q=A=B=C=E=0
    for k in range(1,cap+1):
        products=l*p,l*q,h*p,h*q
        l,h=((A-E)>>bits)+a,-((C-B)>>bits)+a
        p,q=((2*min(products))>>bits)+b,-((-2*max(products))>>bits)+b
        A,B=square(l,h);C,E=square(p,q)
        if B+E<=threshold:continue
        if A+C<=threshold:return None
        return k,A+C,B+E
    return 0,None,None


def dyadic_escape(a,b,cap,bits=256):
    result=dyadic_radius(a,b,cap,bits)
    return None if result is None else result[0]


def enclose_pixel(row,x,y,size=672,bits=544):
    if not 0<=x<size or not 0<=y<size or bits<64:raise ValueError('invalid fixed-point input')
    a=row['center'][0]+row['span']*((x+.5)/size-.5)
    b=row['center'][1]-row['span']*((y+.5)/size-.5)
    result=dyadic_radius(a,b,row['limit'],bits)
    if result is None:raise ArithmeticError('radius straddles strict threshold')
    k,lo,hi=result
    if not k:return 0,None,[7,17,34]
    iv=mp.iv; old=iv.prec;iv.prec=bits
    try:
        # Convert both exact endpoints outward before any logarithm.
        rr=iv.mpf([lo,hi])/(1<<(2*bits))
        nu=k+1-iv.ln(iv.ln(rr)/2)/iv.ln(2)
        if not bool(nu>0):raise ArithmeticError('unresolved smoothing input')
        v=4095*iv.ln(1+nu)/iv.ln(513)+iv.mpf('.5')
        i=min(4095,int(float(v.a)))
        if not bool(v>=i) or (i<4095 and not bool(v<i+1)):
            raise ArithmeticError('palette index straddles threshold')
        return k,i,PALETTE[i].tolist()
    finally:iv.prec=old


def check(trace,manifest,out):
    mraw=manifest.read_bytes();m=json.loads(mraw);rows={r['frame']:r for r in json.loads(trace.read_text())['rows']}
    fits={};n=0
    for frame in m['frames']:
        for c in frame['corrections']:
            for bits in (544,1088,2176,4352):
                try:got=enclose_pixel(rows[frame['frame']],c['x'],c['y'],bits=bits);break
                except ArithmeticError:
                    if bits==4352:raise
            if list(got)!=[c['count'],c['palette_index'],c['rgb']]:raise ValueError(('dyadic disagrees',c,got))
            fits[bits]=fits.get(bits,0)+1;n+=1
    obj=dict(scope='all published repairs checked with independent exact-integer outward orbit rectangles',
             shared='same exact binary64 pixel coordinate and declared RGB table; palette logarithms still outward mpmath intervals',
             manifest_sha256=hashlib.sha256(mraw).hexdigest(),rows=n,successful_precision_bits=fits)
    atomic_json(out,obj);return obj

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('trace',type=Path);p.add_argument('manifest',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();print(check(a.trace,a.manifest,a.out))
