"""Measure the centerline interval occupied by any auxiliary paths inside full cylindrical drill routes."""
from fit_check import *

def farcheck():
    report=read(D/'checks/verified.json')
    g,=D.glob('*.gcode')
    assert sha(g)==report['sha256']
    taps=read(D/'checks/clearance.json')
    a=np.fromiter(deposition(g),dtype=np.dtype((np.float64,8)),count=report['extrusion_segments'])
    iq=PathQueries(a)
    findings={}
    for key,q in taps.items():
        if 'start' not in q:continue
        depth=q['cut_mm'];R=q['diameter_mm']/2
        axis=np.asarray(q['axis']);p=np.asarray(q['start']);e=p+axis*depth
        keep=iq.xy(np.minimum(p,e)-R,np.maximum(p,e)+R)
        b=a[keep]
        t0=np.column_stack((b[:,:2],iq.z[keep]))-p
        dt=np.column_stack((b[:,2:4]-b[:,:2],np.zeros(len(b))))
        h0=t0@axis;dh=dt@axis
        m0=t0-h0[:,None]*axis
        dm=dt-dh[:,None]*axis
        # Exact interval per linear toolpath crossing each cylindrical envelope.
        def crossing(r):
            A=(dm**2).sum(axis=1);B=(dm*m0).sum(axis=1);C=(m0**2).sum(axis=1)-r*r
            discriminant=B*B-A*C
            d=np.sqrt(np.maximum(0,discriminant));flat=A<1.e-12
            ta=(-B-d)/np.maximum(A,1.e-15)
            tb=(-B+d)/np.maximum(A,1.e-15)
            sa=h0+np.where(flat,0.,np.clip(ta,0,1))*dh
            sb=h0+np.where(flat,1.,np.clip(tb,0,1))*dh
            lo=np.maximum(.16,np.minimum(sa,sb));hi=np.minimum(depth-.16,np.maximum(sa,sb))
            ok=(((~flat)&(discriminant>=0)&(ta<=1)&(tb>=0))|(flat&(C<=0)))&(lo<=hi)
            support=ok&(b[:,6]!=0)
            return dict(model=int(np.sum(ok&~support)),removable=int(support.sum()),
                support_range_mm=[round(float(np.min(lo[support])),4),round(float(np.max(hi[support])),4)] if np.any(support) else [])
        center=crossing(.5*R);nominal=crossing(R)
        assert not center['model'],(key,center)
        findings[key]=dict(part=q['part'],through=q['through'],cut_mm=q['cut_mm'],depth=q['depth'],core=center,nominal=nominal)
        if nominal['removable']:print(key,findings[key],flush=True)
    store(D/'checks/through-support.json',dict(sha256=sha(g),method='Distance along drill path from modeled entry to any auxiliary road centerline. End planes inset 0.16 mm. Nominal diameter and half-diameter central cylinder. RD1 includes 4 mm rib runout. Support includes brim.',bores=findings))
if __name__=='__main__':farcheck()
