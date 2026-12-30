"""Kinematic targets for a single cycle. Not calibrated pulses."""
from kin import *
from gait import desired,WIDTH,SECONDS,STRIDE,verify,LEGS
import csv
def create():
    source=D.parents[1]/'docs'/'servo-channels.csv'
    rows=list(csv.DictReader(source.open(encoding='utf-8-sig')))
    assert [int(r['channel']) for r in rows]==list(range(12))
    path=D/'Walk-50Hz.csv'
    hz=50;periods=int(hz*SECONDS)
    frames=[desired(i*4*WIDTH/periods) for i in range(periods+1)]
    verify(frames)
    ref=read('evidence/gait.json')['walk']
    assert all(f['q']==desired(i)['q'] for i,f in enumerate(ref))
    values=[];rout=[];eff=[];pin=[];tip=[];ranges=[]
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['ms']+['CH%02d_'%int(row['channel'])+row['leg']+'_'+row['joint']+'_motor_deg' for row in rows]+[k+'_out_R_deg' for k in LEGS]+['stance','body_X_mm','body_Y_mm','body_Z_mm'])
        for i,f in enumerate(frames):
            a=f['q']
            motor=[]
            for row in rows:
                r,h,k=a[row['leg']]
                motor.append(dict(HAA=driver(r),HFE=h,KFE=k)[row['joint']])
            values.append(motor)
            out=[a[k][0] for k in LEGS]
            rout.extend(out)
            for key,q in a.items():
                tx=fk(q)
                center=np.array([0,0,D_ZERO+ECC])
                d,s=move(tx['Driver'],center),move(tx['Slider'],center)
                assert np.linalg.norm(d-s)<1.e-7
                local=tx['Hip'][:,:3].T@(s-tx['Hip'][:,3])
                assert abs(local[1])<1.e-8
                pin.append(local[2])
                eff.append(ratio(q[0]))
            w.writerow([i*20]+[round(t,6) for t in motor+out]+['+'.join(f['contacts'])]+[round(t,5) for t in f['shift']])
    assert np.max(abs(np.array(values)[[0,-1]]))<1.e-8
    summary=dict(rate_hz=hz,frames=len(values),duration_s=SECONDS,stride_mm=STRIDE,
       output_deg=[min(rout),max(rout)],ratio=[min(eff),max(eff)],
       axial_slide_mm=max(pin)-min(pin),end_gaps_mm=[min(pin)-6.25-21.5,40.1-max(pin)-6.25],
       axes=[dict(channel=i,leg=row['leg'],joint=row['joint'],min_deg=min(x[i] for x in values),max_deg=max(x[i] for x in values),max_dps=float(max(abs(np.diff(np.array(values)[:,i])))*hz)) for i,row in enumerate(rows)])
    print(str(summary)[:300]);dump('evidence/control.json',summary)
if __name__=='__main__':create()
