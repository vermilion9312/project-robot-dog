"""Check the extension-spring torque signs by -dU/dq along both independent axes."""
from loads import *
def run():
    report={}; W=[]
    for k,fixture,seq in inputs():
        allq=np.array([[f['q'][j] for j in KEYS] for f in seq])
        p=allq.reshape(-1,3)
        H,K=p[:,1:].T
        # K shaft hard travel and inward clearance envelope.
        low= -24+np.maximum(H-10,0)*.4
        status=(K>=low-1e-7)&(K<=39.2+1e-7)
        def distance(h,knee):
            A=np.array([rot(v)@[-23.,-37.35,-46.] for v in h])
            B=np.array([rot(v)@[5.5,-37.35,-26.1]+[43.,0.,0.] for v in knee])
            return np.linalg.norm(A-B,axis=1)+6.
        L=distance(H,K)
        def U(h,knee):
            x=distance(h,knee)-65.3
            return (.5*.6527*x**2+8.82*x)/1000.
        dr=1e-5;e=np.degrees(dr)
        tH=(U(H-e,K)-U(H+e,K))/(2.*dr)
        tK=(U(H,K-e)-U(H,K+e))/(2.*dr)
        b=[biarticular(f['q']) for f in seq]
        err=max(np.max(abs(v-np.concatenate([z[key] for z in b]))) for key,v in [('hkH',tH),('hkK',tK)])
        report[k]=dict(min=float(L.min()),max=float(L.max()),samples=len(L),error=float(err),limit_violations=int((~status).sum()))
        if not status.all():print(k,'exceeds coupled angle range',p[~status][:2],flush=True)
        assert err<1e-7 and L.min()>=66.1 and L.max()<=100.
        W.extend(L.tolist())
    result=dict(gait=digest(OUT/'routines.json'),walk=digest(OUT/'torque-paths.json'),legs=len(W),min=min(W),max=max(W),peak_error=max(r['error'] for r in report.values()),violations=sum(r['limit_violations'] for r in report.values()))
    print(result)
    save(OUT/'virtual-work.json',dict(**result,peaks=report))
    assert result['violations']==0
if __name__=='__main__':run()

