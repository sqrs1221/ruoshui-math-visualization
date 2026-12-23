"""Independent inverse projection and oriented topology checks on EP008's nine fibers."""
import json
import numpy as np
from engine.hopf import verify
from engine.qa_hopf_topology import audit as disk_audit


def inverse_audit(curves, bases):
    c=np.asarray(curves); b=np.asarray(bases)
    if c.shape!=(9,256,3) or b.shape!=(9,3): raise ValueError('need nine ordered 256-point fibers')
    # Invert stereographic projection from e4 independently of the producer.
    r2=(c*c).sum(-1); den=1+r2
    x,y,z=(2*c/den[...,None]).transpose(2,0,1); w=(r2-1)/den
    recovered=np.stack((2*(x*z+y*w),2*(y*z-x*w),x*x+y*y-z*z-w*w),axis=-1)
    expected=np.array([(np.sin(t)*np.cos(p),np.sin(t)*np.sin(p),np.cos(t))
                       for t in (.45,.95,1.45) for p in (0,2*np.pi/3,4*np.pi/3)])
    np.testing.assert_allclose(b,expected,atol=2e-13,rtol=0)
    residual=float(np.abs(recovered-expected[:,None,:]).max())
    # Check order and orientation: each step multiplies both complex coordinates by the same phase.
    step=np.exp(2j*np.pi/256)
    phase_error=max(float(np.abs(np.roll(v,-1,axis=1)-step*v).max()) for v in (x+1j*y,z+1j*w))
    if not max(residual,phase_error)<2e-13: raise ValueError('wrong base point, phase, orientation or sample order')
    d=disk_audit(c)
    if (d['pairs'],d['disk_tests'])!=(36,72): raise ValueError('incomplete linking matrix')
    return dict(inverse_hopf_linf=residual,phase_recurrence_linf=phase_error,
                checked_samples=9*256,disk=d)


def phase_clock_audit():
    """Closed-form real coordinates vs. the producer's complex Hopf marker path at every PTS."""
    from engine.hopf import BASES,project
    t=np.arange(2700,dtype=np.float64)[:,None]*2*np.pi/(4*60)
    th,ph=BASES.T; a=np.cos(th/2); b=np.sin(th/2)
    u=np.stack((a*np.cos(ph),a*np.sin(ph),b),axis=-1)
    e=np.stack((-np.sin(ph),np.cos(ph),np.zeros_like(ph)),axis=-1)
    expected=(u*np.cos(t)[:,:,None]+(a[:,None]*e)*np.sin(t)[:,:,None])/(1-b*np.sin(t))[:,:,None]
    # Actual render evaluates the two complex phases from model time f/60.
    p=(np.arange(2700,dtype=np.float64)/60*2*np.pi/4)[:,None]
    production=project(np.stack((a*np.exp(1j*(p+ph)),b*np.exp(1j*p)),axis=-1))
    err=float(np.abs(expected-production).max())
    if err>1e-12:raise ValueError('marker phase or stereographic projection differs')
    return dict(frames=2700,first_frame=0,last_frame=2699,computed_markers=2700*9,
                max_coordinate_error=err,scope='All 9 theoretical marker positions at each video timestamp, not a count of visible markers.')


def audit():
    curves,bases,m=verify()
    return dict(independent=inverse_audit(curves,bases),gauss=m,phase_clock=phase_clock_audit())


if __name__=='__main__':
    print(json.dumps(audit(),indent=2))


def projection_hits(alpha,frame,curves):
    """Check actual unoccluded union alpha at mathematically projected ring centerlines.

    Alpha cannot identify which ring occludes another; topology is audited separately.
    """
    from scipy.ndimage import maximum_filter
    counts=(9,0,0,1,2,5,9,9)
    j=int(np.searchsorted([180,540,900,1260,1620,2040,2520],frame,side='right'))
    n=counts[j]
    t=frame/60
    az=.65+.42*np.sin(2*np.pi*t/45)
    back=np.array([np.cos(az),np.sin(az),.6]);back/=np.linalg.norm(back)
    right=np.array([-np.sin(az),np.cos(az),0]); up=np.cross(back,right)
    if np.shape(alpha)!=(1920,1080):
        raise ValueError('wrong native alpha dimensions')
    # Between 3s and 15s the object is the target S², not an empty fiber scene.
    if not n:
        corners=np.array([(a,b,c) for a in (-1.1,1.1) for b in (-1.1,1.1) for c in (-1.1,1.1)])
        scale=2*max((np.ptp(corners@right)/2+.09)/(1080/1920*.64),(np.ptp(corners@up)/2+.09)/.33)
        rr,cc=np.ogrid[:1920,:1080]
        radius=np.hypot(rr+0.5-960,cc+0.5-(540-.06*1080))/(1920/scale)
        mask=np.asarray(alpha)>127
        core=float(mask[radius<.88].mean())
        outside=int(mask[radius>1.13].sum())
        if core<.99 or outside: raise ValueError(f'target sphere silhouette inconsistent {frame} {core} {outside}')
        return dict(frame=frame,fibers=0,target_sphere_core_coverage=core,outside_subject_pixels=outside)
    x=curves[:n]@right; y=curves[:n]@up
    scale=2*max((np.ptp(x)/2+.09)/(1080/1920*.64),(np.ptp(y)/2+.09)/.33)
    cols=np.rint((x-(x.min()+x.max())/2)*1920/scale+540-.06*1080-.5).astype(int)
    lines=np.rint(960-(y-(y.min()+y.max())/2)*1920/scale-.5).astype(int)
    # Native tube radius > a pixel; search 1px around the rounded center sample.
    mask=maximum_filter(np.asarray(alpha)>127,3)
    if mask.shape!=(1920,1080) or cols.min()<0 or cols.max()>=1080 or lines.min()<0 or lines.max()>=1920:
        raise ValueError('unexpected projected bounds')
    fractions=mask[lines,cols].mean(axis=1)
    if min(fractions)<.97:raise ValueError(f'projected mathematical path missing at {frame}: {fractions}')
    return dict(frame=frame,fibers=n,centerline_coverage=fractions.tolist())
