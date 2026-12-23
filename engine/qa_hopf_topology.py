"""Independent geometric cross-check of the Hopf Gauss quadrature.

Fit the exact circles represented by the dense projected samples, then count
oriented intersections of each circle with the other's spanning disk.
This is a floating-point cross-check, not a substitute for the proof.
"""
import argparse
import json

import numpy as np


def fitted_circle(points):
    points=np.asarray(points,dtype=np.float64)
    if points.ndim!=2 or points.shape[1]!=3 or len(points)<8 or not np.isfinite(points).all():
        raise ValueError('expected finite projected circle samples')
    mean=points.mean(axis=0)
    q=points-mean
    _,_,v=np.linalg.svd(q,full_matrices=False)
    xy=q@v[:2].T
    center=np.linalg.lstsq(np.column_stack((2*xy,np.ones(len(xy)))),np.sum(xy**2,axis=1),rcond=None)[0][:2]
    distances=np.linalg.norm(xy-center,axis=1)
    if max(float(np.max(np.abs(q@v[2]))),float(np.ptp(distances)))>1e-10 or distances.min()<1e-8:
        raise ValueError('samples do not represent a nondegenerate circle')
    return mean+center@v[:2],float(distances.mean()),v[:2],v[2]


def disk_intersections(disk,circle,eps=1e-8):
    c,r,_,n=disk
    d,s,b,_=circle
    u,v=b
    # Signed distance from a circle point to the disk plane:
    # n·(d-c) + s (n·u cos(theta) + n·v sin(theta)).
    alpha,beta=s*np.array([n@u,n@v])
    bias=float(n@(d-c)); amp=float(np.hypot(alpha,beta))
    if amp<eps:
        if abs(bias)<eps:
            raise ValueError('coplanar disk crossing is degenerate for this audit')
        return 0,abs(bias)
    ratio=-bias/amp
    if abs(abs(ratio)-1)<eps:
        raise ValueError('tangent disk crossing makes orientation ambiguous')
    if abs(ratio)>1:
        return 0,abs(bias)-amp
    offset=np.arctan2(beta,alpha); angle=np.arccos(ratio)
    total=0; margins=[]
    for t in (offset+angle,offset-angle):
        point=d+s*(u*np.cos(t)+v*np.sin(t))
        edge=float(np.linalg.norm(point-c))-r
        derivative=-alpha*np.sin(t)+beta*np.cos(t)
        if min(abs(edge),abs(derivative))<=eps:
            raise ValueError('curve reaches disk boundary or loses transversality')
        margins.append(min(abs(edge),abs(derivative)))
        if edge<0:
            total+=int(np.sign(derivative))
    return total,min(margins)


def audit(curves):
    fits=[fitted_circle(c) for c in curves]
    values=[]; margins=[]
    for i,first in enumerate(fits):
        for second in fits[:i]:
            v,m=disk_intersections(first,second)
            w,n=disk_intersections(second,first)
            if abs(v)!=1 or abs(w)!=1:
                raise ValueError('the two disk tests do not confirm a single link')
            values.append(abs(v))
            margins.extend((m,n))
    q=np.linspace(0,2*np.pi,256,endpoint=False)
    control=np.column_stack((np.cos(q),np.sin(q),np.zeros_like(q)))
    if abs(disk_intersections(fitted_circle(control),fitted_circle(control+[0,0,3]))[0])!=0:
        raise ValueError('unlinked disk control should be zero')
    return dict(status='PASS_PROJECTED_DISK_CROSSCHECK',curves=len(fits),pairs=len(values),
                disk_tests=2*len(values),absolute_link_counts=values,minimum_margin=min(margins),
                unlinked_control=0,scope='Numerical circle fit and transversality; proof is in math.md.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('fibers')
    a=p.parse_args()
    with np.load(a.fibers,allow_pickle=False) as f:
        print(json.dumps(audit(f['curves']),indent=2))
