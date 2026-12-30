from drive import *
# Tension spring eyes run between large washers on solid spacers.
springs=[('Roll', 'X',(-14,-12),(-72,-22),-85.,'Base','Hip'),('Knee','Y',(-23,-46),(48.5,-26.1),-87.,'Thigh','Crank')]
def add_springs(m):
 for label,ax,a,b,level,g0,g1 in springs:
  s=-1 if ax=='X' else 1
  anchors=[('RTie',-72.5,18),('RLever',-80.45,10)] if s<0 else [('HTie',-93.1,12),('KTie',-93.1,12)]
  for pt,grp,(key,face,L) in zip([a,b],[g0,g1],anchors):
   m.group=grp
   def sleeve(k,na,i,j,r,ir=1.53,cat='washer'):
    m.tube(key+'_'+k,na,cat,AL,ax,pt,i,j,r,ir,m.axisex(ax,s*32))
   sleeve('Lift','높이 조절 부싱',face,level-s*1.5,3)
   sleeve('Lower','스프링 이탈 방지 와셔',level-s*1.5,level-s,5)
   sleeve('Pin','스프링 걸이 부싱',level-s,level+s,3)
   sleeve('Upper','스프링 이탈 방지 와셔',level+s,level+s*1.5,5)
   m.button(key,'탄성 보조 핀',ax,pt,level+s*1.5,-s,L,False)
  m.group=g0
  for j,p in enumerate((a,b)):
   tag=label+'_Eye'+str(j)
   m.tube(tag,'인장 스프링 고리','spring',AL,ax,p,level-.57,level+.57,4.28,3.15,m.axisex(ax,30*s))
   m.meta[tag]['anim']=tag
  t=label+'_Spring'
  m.register(t,'인장 스프링 · 외경 10 공간 한계',AL,'spring',m.axisex(ax,35*s),anim=t)
  v=np.array(pos(ax,level,a));w=np.array(pos(ax,level,b));u=(w-v)/np.linalg.norm(w-v)
  m.rod(t,(v+6*u).tolist(),(w-6*u).tolist(),5.)
  m.rod(t,(v+5*u).tolist(),(w-5*u).tolist(),3.84,'cut')
  for j,(o,i) in enumerate([(v,1),(w,-1)]):
   tag=t+'End'+str(j)
   m.register(tag,'인장 스프링 후크 목',AL,'spring',m.axisex(ax,35*s),anim=tag)
   m.rod(tag,(o+4.28*u*i).tolist(),(o+6*u*i).tolist(),.56)

