"""Re-run unilateral corner equilibria with independent force errors. N, m, s."""
from load_math import *
from mass import model
from motions import inputs
from edge import sweep
from loads import save
import elastic_load as el

def analyse():
 details=read(OUT/'loads-mass.json')
 for source,expected in details['source'].items():
    assert digest(OUT/source)==expected,source
 rows=details['parts']
 M=model(rows); sole=next(np.unique(pts,axis=0) for n,c,v,pts in native_mesh(OUT/'leg.json') if n=='P19_Sole')
 block=[]; gaitnames=[];report={}; gait=read(OUT/'gait-report.json')['motions']
 for name,fixture,frames in inputs():
    if gait.get(name,{}).get('dynamic'):continue
    if not fixture:gaitnames.append(name)
    results={};samples=0;maxLoad=0
    for i,fr in enumerate(frames):
       v=pose(M,sole,fr)
       raw=v['gravity_Nm']/DRIVE
       assist=raw-v['fixture_Nm']
       if not fixture:
         choices,pts,perN,f,margin,valid,extreme,spread=sweep(M,sole,fr,v)
         assert valid.all(),(name,i)
         react=perN[valid,None]*extreme[valid,:,:,None]
         maxLoad=max(maxLoad,float(extreme[valid].max()))
         samples+=valid.sum()*2
       else:react=np.zeros((1,1,4,3));samples+=1
       if not fixture:
          for ix in range(4):
             for a in range(3):
                tag='forceN' if a==0 else 'hkForce'
                l='springLength' if a==0 else 'hkLength'
                w=react[:,:,ix,a]
                block.append([len(gaitnames)-1,i,ix,a,round(float(v[l][ix]),7),
                         round(float(raw[ix,a]),10),round(float(w.min()),10),round(float(w.max()),10),
                         round(float(assist[ix,a]/v[tag][ix]),11)])
       for key,mult,err in [('nom',1,0),('5pct',1,.05),('10pct',1,.10),('bump',1.05,0),('bump_5pct',1.05,.05),('bump_10pct',1.05,.10)]:
          # Absolute max over independent ± force scale for each axis; convex over reaction interval.
          tau=raw+mult*react-assist
          env=abs(tau)+err*abs(assist)
          p,t,j,k=np.unravel_index(env.argmax(),env.shape);peak=float(env[p,t,j,k])
          if key not in results or peak>results[key]['peak']:
             results[key]=dict(peak=peak,margin=LIMIT-peak,leg=KEYS[j],axis=AXIS[k],frame=i,
                 signed=tau[p,t,j,k],loadN=float(extreme[valid][p,t,j])*mult if not fixture else 0,
                 contacts=[] if fixture else choices[valid][p],q=fr['q'][KEYS[j]])
    report[name]=dict(results=results,samples=int(samples),fixture=fixture,maxLoad=maxLoad)
 for fixture in (False,True):
    for key in results:
       a,b=max(((n,d['results'][key]) for n,d in report.items() if d['fixture']==fixture),key=lambda v:v[1]['peak'])
       print(fixture,key,a,round(b['peak'],6),b['leg'],b['axis'],b['frame'])
 print('total endpoints',sum(d['samples'] for d in report.values()))
 save(OUT/'force-m.json',dict(kg=M[0],limit=LIMIT,modes=gaitnames,rows=block))
 save(OUT/'robust-m.json',dict(kg=M[0],limit=LIMIT,results=report))
if __name__=='__main__':analyse()
