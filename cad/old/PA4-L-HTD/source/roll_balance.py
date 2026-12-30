"""Conditional roll spring study. Coordinates in mm, angle +Rx in local FR.
The CAD solids and baseline viewer data are not changed. Use a mass budget
on both sides of the mechanism and account for lost swing-leg headroom."""
from loads import *
from copy import deepcopy
a=np.array([36.,-26.,37.]);b=np.array([36.,-26.,-4.])
RATE=.964355
SKINS={'F05','F06','F07','F08','F10','F11','F12','F14','F15','F16','F17','F18'}
def lever(deg):
    p=rot(deg,True)@b
    d=p-a;length=np.linalg.norm(d)
    l=np.cross(p,d/length)[0]/1000
    # Check virtual work by differentiating installed length.
    L=lambda q:np.linalg.norm(rot(deg+np.degrees(q),True)@b-a)
    assert abs((L(1.e-5)-L(-1.e-5))/2.e-5/1000-l)<1.e-9
    return float(l),float(41-length)
def build():
    baseline=read(OUT/'loads.json')
    rows=read(OUT/'loads-mass.json')['parts']
    for x in rows:x['center_mm']=np.array(x['center_mm'])
    sole=next(v for n,c,vol,v in native_mesh(OUT/'mesh.json') if n.startswith('P19_'))
    assemblies={}
    for name,reduce,added in [('stock',0,False),('spring',0,True),('light',.25,False),('both',.25,True)]:
        batch=deepcopy(rows)
        if added:
            # 10g per mount including half of the spring mass. Centroid
            # at the seat approximates an evenly distributed spring.
            for group,center in [('Base',a),('Hip',b)]:
                batch.append(dict(g=10.,category='metal',group=group,center_mm=center))
        for x in batch:
            if x.get('id','').split('_')[0] in SKINS and x['category']=='pla':x['g']*=1.-reduce
        assemblies[name]=model(batch)
    info=dict(kg={k:v[0] for k,v in assemblies.items()},k=RATE,massPerLegG=20,skins=sorted(SKINS),A=a,B=b,
              loadsHash=digest(OUT/'loads.json'),modes={})
    run=[]
    for key,fixture,seq in [('neutral',False,[four([0,0,0])]),*inputs()]:
        ref=[baseline['neutral']] if key=='neutral' else baseline['modes'][key]['frames']
        frames=[]
        for f,r in zip(seq,ref,strict=True):
            arm=np.array([lever(f['q'][k][0]) for k in KEYS])
            raw=[];guard=[]
            for name,assembly in assemblies.items():
                v=pose(assembly,sole,f)
                assert fixture or v['balanced']
                t=v['gravity_Nm'] if fixture else v['torque_Nm']
                if name=='stock':assert np.max(abs(t.ravel()-r['torque']))<1e-7
                raw.append(t)
                if name in ('spring','both'):
                    guard.append(v['gravity_Nm'])
                    u=pose(assembly,sole,f,True)
                    guard.append(u['gravity_Nm'] if fixture else u['torque_Nm'])
            frames.append((raw,arm,guard))
        run.append((key,fixture,frames))
    allrows=[x for key,fix,frames in run for x in frames]
    def batch(frames):
        t,z,g=map(np.array,zip(*frames))
        return t,z[:,:,0],z[:,:,1],g
    T,M,Z,G0=batch(allrows)
    def calc(T,M,Z,G0,pre,both=None):
        roll=T[:,:,:,0].copy()
        assist=M*(pre+RATE*Z)
        roll[:,1]-=assist;roll[:,3]-=M*((pre if both is None else both)+RATE*Z)
        return roll
    def values(pre):
        roll=calc(T,M,Z,G0,pre)
        return np.max(abs(roll),axis=(0,2))
    for column in [1,3]:
        best=min((values(pre)[column],pre) for pre in np.arange(24.,37.001,.025))
        print('Minimax',column,best,flush=True)
    for pre in [29.,30.,31.,31.5,32.,32.5,33.]:print('Preload',pre,values(pre),flush=True)
    pre=32.0
    tuned=31.
    info.update(preload=pre,tuned=tuned,atLimit=[dict(q=q,mm=41-z,lever_mm=1000*m,N=pre+RATE*z,Nm=m*(pre+RATE*z),tunedNm=m*(tuned+RATE*z)) for q in [-6,0,6]for m,z in [lever(q)]])
    for key,fix,frames in run:
        t,m,z,g=batch(frames)
        roll=calc(t,m,z,g,pre,tuned)
        item=dict(fixture=fix,count=len(t),options={},samples=[])
        for i,name in enumerate(assemblies):
            sr=roll[:,i]
            row,leg=np.unravel_index(np.argmax(abs(sr)),sr.shape)
            r,s=sr.max(),sr.min()
            hip,knee=np.max(abs(t[:,i,:,1:]),axis=(0,1))
            item['options'][name]=dict(peak=max(r,-s),positive=r,negative=s,rms=np.sqrt(np.mean(sr*sr)),at=int(row),leg=KEYS[leg],hip=hip,knee=knee)
        item['samples']=np.round(np.max(abs(roll),axis=2),6)
        info['modes'][key]=item
    info['summary']={}
    for i,name in enumerate(assemblies):
        worst=max(info['modes'],key=lambda k:info['modes'][k]['options'][name]['peak'])
        info['summary'][name]=dict(kg=assemblies[name][0],key=worst,R=values(tuned if name=='both' else pre)[i],H=np.max(abs(T[:,i,:,1])),K=np.max(abs(T[:,i,:,2])))
    info['sensitivity']={}
    for p in [30,31,32,33,34]:
        spr=M*(p+RATE*Z)
        info['sensitivity'][p]=dict(R=values(p)[1],both=values(p)[3],rigid=np.max(abs(G0[:,1,:,0]-spr)),
          reaction105=np.max(abs(G0[:,0,:,0]+1.05*(T[:,1,:,0]-G0[:,0,:,0])-spr)),
          rigidBoth=np.max(abs(G0[:,3,:,0]-spr)),reaction105Both=np.max(abs(G0[:,2,:,0]+1.05*(T[:,3,:,0]-G0[:,2,:,0])-spr)))
    print(info['summary'],info['sensitivity'][pre],flush=True)
    print('walk',info['modes']['walk']['options'],flush=True)
    save(OUT/'roll-balance.json',info)
    with (OUT/'roll-balance.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f);writer.writerow(['동작','조건','설계 가정','중량 kg','벌림 피크 Nm','벌림 RMS Nm','양의 최대 Nm','음의 최소 Nm','30% 대비 Nm','50% 대비 Nm','허벅지 피크 Nm','크랭크 피크 Nm','벌림 최대 프레임','다리'])
        for key,item in info['modes'].items():
            for n,r in item['options'].items():
                writer.writerow([key,'무부하' if item['fixture'] else '접지',n,assemblies[n][0],r['peak'],r['rms'],r['positive'],r['negative'],LIMIT-r['peak'],.5*STALL-r['peak'],r['hip'],r['knee'],r['at'],r['leg']])
if __name__=='__main__':build()

