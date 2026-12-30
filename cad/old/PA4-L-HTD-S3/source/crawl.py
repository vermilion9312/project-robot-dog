"""Low closed-loop crawl, with the walk cycle's original travelled distance and timing."""
from gait_s3 import *
def sequence(ref,drop=26.,bias=9.,narrow=3.,lift=8.,scale=1.05,tilt=1.26,pitch=0.,stride=5.5,extra=.48,tip=0.):
    seq=[]
    for f in ref:
        old=np.array(f['shift'])
        a=old[0]*4*pi/52.
        bend=tanh(2.5*sin(a))
        dy=scale+max(0,bend)*extra
        shift=np.array([old[0]+stride*bend,old[1]*dy,-drop])
        goal={}
        for k in keys:
            pp=old+f['feet'][k]
            pp[0]+=bias
            pp[1]+=(narrow-10.)*stations[k][1][1]
            pp[2]=floor+(pp[2]-floor)*lift/16
            goal[k]=pp
        g=frame(goal,shift,pitch=pitch+tip*bend,roll=(tilt+max(0,bend)*extra)*f['roll_deg'])
        seq.append(g)
    return seq

def publish():
    ev=D/'evidence'
    ref=json.loads((ev/'torque-paths.json').read_text())['walk']
    seq=sequence(ref)
    rec=check('crawl',seq,seq)
    assert abs(rec['travel_mm'][0]-52)<1e-6 and len(seq)==len(ref)
    assert all(f['contacts']==g['contacts'] for f,g in zip(ref,seq))
    rec.update(seconds=4.,cycles=1,drop_mm=-seq[0]['shift'][2],lift_mm=max(z[2]+f['shift'][2]-floor for f in seq for z in f['feet'].values()))
    print(rec,flush=True)
    moves=json.loads((ev/'routines.json').read_text())
    moves['crawl']=dict(seconds=4.,cycles=1,frames=seq)
    save('routines.json',moves)
    report=json.loads((ev/'gait-report.json').read_text())
    report['motions']['crawl']=rec
    report.update(samples=sum(x['samples'] for x in report['motions'].values()))
    report['path_sha256']['routines.json']=digest(ev/'routines.json')
    for key in ['xyz_error_mm','height_error_mm','projected_contact_slip_mm']:
        spec='max_'+key.replace('height_error','height_change')
        report[spec]=max(rec[key],report[spec])
    save('gait-report.json',report)
if __name__=='__main__':publish()
