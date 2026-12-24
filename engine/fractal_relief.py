"""Renderer-independent EP011 finite escape surface and orthographic shot plan."""
import math
import numpy as np
from engine.fractal import field

RES, LIMIT = 193, 256
END = complex(-.743643887, .131825904)
# Global film intervals. Each has its own camera easing and both draw their endpoints.
SHOTS = ((0,120,0,.008,40,63,-22,6), (1980,2160,4,.06,43,55,-16,9),
         (2160,2400,5,.008,58,40,9,-22))
TOTAL = sum(b-a for a,b,*_ in SHOTS)
PANEL=(140,584,672)


def mesh_arrays(center,span):
    """Same two triangle diagonals, colours and binary64 field as the original relief."""
    count,height=field(center,span,RES,LIMIT)
    x,y=np.meshgrid(np.linspace(-2,2,RES),np.linspace(-2,2,RES))
    xyz=np.column_stack((x.ravel(),y.ravel(),(.75*height).ravel()))
    i=np.arange(RES*RES).reshape(RES,RES)
    a=i[:-1,:-1].ravel(); b=i[:-1,1:].ravel(); c=i[1:,1:].ravel(); d=i[1:,:-1].ravel()
    tri=np.concatenate((np.column_stack((a,b,c)),np.column_stack((a,c,d))))
    assert len(tri)==2*(RES-1)**2 and np.isfinite(xyz).all()
    t=height.ravel(); stops=[0,.28,.45,.62,.8,1]
    palette=np.array([[5,16,33],[8,44,74],[16,111,140],[48,194,182],[248,191,90],[255,238,177]])
    rgb=np.stack([np.interp(t,stops,palette[:,k]) for k in range(3)],axis=1)
    rgb[count.ravel()==0]=[7,18,32]
    meta={'center':[center.real,center.imag],'span':span,'vertices':len(xyz),'triangles':len(tri),
          'escaped':int(np.count_nonzero(count)),'not_escaped_at_limit':int(np.count_nonzero(count==0))}
    return xyz,tri,rgb.astype(np.uint8),meta


def shot(local):
    if not isinstance(local,int) or not 0<=local<TOTAL: raise ValueError('outside relief frame plan')
    remaining=local
    for start,stop,j,span,e0,e1,a0,a1 in SHOTS:
        if remaining < stop-start:
            u=remaining/(stop-start-1)
            q=(1-math.cos(math.pi*u))/2
            return start+remaining,j,span,e0+(e1-e0)*q,a0+(a1-a0)*q
        remaining-=stop-start
    raise AssertionError('bad plan')


def camera(xyz,elev,azimuth):
    e,a=map(math.radians,(elev,azimuth))
    back=np.array([math.cos(e)*math.sin(a),-math.cos(e)*math.cos(a),math.sin(e)])
    right=np.cross([0.,0.,1.],back);right/=np.linalg.norm(right);up=np.cross(back,right)
    h=xyz@right; v=xyz@up
    focal=(h.max()+h.min())/2*right+(v.max()+v.min())/2*up+.35*back
    return focal,np.stack((right,up,back)),max(np.ptp(h),np.ptp(v))/.962
