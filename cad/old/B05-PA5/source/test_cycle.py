"""Check every angle in the 50 Hz reference against the native module, report signed torque."""
from kin import *
from gait import desired,WIDTH,SECONDS
import torque as tq
import csv
def run():
    records,sole,info=tq.records(D)
    model=tq.scaled(records,(1.,1.))
    channels=list(csv.DictReader((D/'Walk-50Hz.csv').open(encoding='utf-8-sig')))
    assert len(channels)==1+SECONDS*50
    axes=list(channels[0])[1:13]
    tau=[];forces=[];loads=[]
    with (OUT/'walk-loads-50Hz.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['ms']+[k+'_normal_N' for k in tq.KEYS]+[s.replace('motor_deg','input_Nm') for s in axes])
        for i,row in enumerate(channels):
            frame=desired(i*4*WIDTH/(SECONDS*50))
            assert int(row['ms'])==i*20
            assert row['stance']=='+'.join(frame['contacts'])
            p=tq.pose(model,sole,frame,True)
            assert p['balanced']
            t=[]
            for s in axes:
                _,leg,axis,*_=s.split('_')
                j=['HAA','HFE','KFE'].index(axis)
                a=frame['q'][leg][j]
                assert abs(float(row[s])-(driver(a) if j==0 else a))<1.e-6
                t.append(p['torque_Nm'][tq.KEYS.index(leg),j])
            tau.append(p['torque_Nm'])
            forces.append(p['forces_N'])
            loads.append((p['torque_Nm'][:,0]-p['driver_gravity_Nm'])*p['roll_ratio']*tq.ETA*1000/p['eccentric_arm_mm'])
            w.writerow([i*20]+[round(float(x),6) for x in [*p['forces_N'],*t]])
    tau=np.asarray(tau);pin=float(np.max(np.abs(loads)))
    peak=np.max(np.abs(tau),axis=(0,1))
    worst=np.unravel_index(np.argmax(np.abs(tau)),tau.shape)
    mroot=pin*((57.25+62.9)/2-53.55)
    report=dict(samples=len(axes)*len(channels),frames=len(channels),peak_RHK_Nm=peak.tolist(),
                worst_time_s=float(worst[0]/50),leg=tq.KEYS[worst[1]],axis=['R','H','K'][worst[2]],
                max_foot_N=float(np.max(forces)),max_pin_N=pin,
                nominal_pin_bending_Nmm=mroot,bushing_projected_MPa=pin/(4.95*5.65),
                avg_slot_pressure_MPa=pin/(8.4*(12.5-2*1.65)),model='quasi-static, nominal load on flat slider wall and projected sleeve area. Uniform loading assumed. No stress concentration, heat, shock or fatigue model.')
    print(report);dump('evidence/cycle.json',report)
if __name__=='__main__':run()
