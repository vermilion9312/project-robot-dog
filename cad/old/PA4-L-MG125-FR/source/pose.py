from elastic import *
def fk125(q):
 t=fk(q);rx=t['Hip'][:,:3]
 center=np.array([0.,-72.,0.])
 off=center-rx@center
 for g in t:
  if g!='Base':t[g][:,3]+=off
 for i,tag in enumerate('RHK'):
  p=np.array(pos('X' if i==0 else 'Y',0,CENT[tag]))
  mat=t['Base' if i==0 else 'Hip']
  M=mat[:,:3]@rot(-RAT[tag]*q[i],i==0)
  t[tag+'Input']=aff(M,move(mat,p)-M@p)
 for label,ax,a,b,level,g0,g1 in springs:
  v=np.array(pos(ax,level,a));w=np.array(pos(ax,level,b))
  v1=move(t[g0],v);w1=move(t[g1],w)
  t[label+'_Eye0']=t[g0];t[label+'_Eye1']=t[g1]
  def basis(vec):
   i=vec/np.linalg.norm(vec);j=np.array(unit(ax,1))
   return np.array([i,j,np.cross(i,j)]).T
  left=t[g0][:,:3]
  mat=left@basis(left.T@(w1-v1))@np.diag([(np.linalg.norm(w1-v1)-12)/(np.linalg.norm(w-v)-12),1.,1.])@basis(w-v).T
  s0=(w-v)/np.linalg.norm(w-v);s1=(w1-v1)/np.linalg.norm(w1-v1)
  t[label+'_Spring']=aff(mat,v1+6*s1-mat@(v+6*s0))
  U=left@basis(left.T@(w1-v1))@basis(w-v).T
  for j,(old,new) in enumerate([(v,v1),(w,w1)]):t[label+'_SpringEnd'+str(j)]=aff(U,new-U@old)
 return t
def joints125(m):
 joints(m)
 for cmd in m.cmds:
  if cmd['command']!='joint.create':continue
  p=cmd['params']
  if p['name']=='HAA':
   for k in 'ab':p[k]['point']=[0,-72.,0.]
  if p['name']=='KFE':p['limits']=[[-24,39.2]]
 for i,k in enumerate('RHK'):
  pin=dict(point=pos('X' if i==0 else 'Y',69 if i==0 else -93.6,CENT[k]),z=unit('X' if i==0 else 'Y',1))
  m.c('joint.create',name=k+'Motor',type='revolute',flip=True,a=dict(occurrence='Hip' if i else 'Base',**pin),b=dict(occurrence=k+'Input',**pin))
  m.c('joint.motion_link',a=['HAA','HFE','KFE'][i],b=k+'Motor',ratio=-RAT[k])
 for kind,seq in read('evidence/poses.json').items():
  if kind in ('walk','crawl','sit'):
   m.c('motion.study',name=kind.title(),steps=len(seq)-1,keys=[dict(joint=n,points=[[j,v[i]] for j,v in enumerate(seq)]) for i,n in enumerate(['HAA','HFE','KFE'])])
def publish():
 poses=read('evidence/poses.json')
 out={}
 for k,seq in poses.items():
  if k not in ('walk','crawl','sit','wave','turnleft'):continue
  out['turn' if k=='turnleft' else k]=dict(seconds=3.8 if k=='turnleft' else 4,frames=[{g:M.round(10).tolist() for g,M in fk125(q).items()} for q in seq])
 dump("evidence/motion.json",out)
 dump("evidence/ratios.json",RAT)
if __name__=='__main__':
 publish()
 m=CAD()
 for i,k in enumerate(groups+[a+'Input'for a in 'RHK']):
  n='Dry'+k;m.group=k;m.register(n,k,C,'test',(0,0,0));m.cyl(n,'Y',0,2,(i*10,0),2)
 m.finish();joints125(m)
 m.c('joint.list');m.c('motion.export',study='Walk',samples=97)
 r=sc(m.cmds);print(str(r[-2])[:260])
 err=0
 for q,row in zip(read('evidence/poses.json')['walk'],r[-1]['samples']):
  sol=state({p['occurrence'].split(':')[0]:p['pose'] for p in row['positions']})
  truth=fk125(q)
  err=max(err,max(np.abs(truth[g]-sol[g]).max() for g in sol))
 print('kinematics error',err)

