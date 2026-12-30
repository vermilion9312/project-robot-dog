"""Measure every exposed head against a continuous exterior, plus a global
upper bound on each housing so a raised ring cannot pass as a flush surface."""
from delivery import meshdata, D, read, dump
from collections import Counter
import csv, re, numpy as np
def support(n,x):
    if n.startswith(('Foot','End','Splice')):return ('F01' if x>0 else 'F02',4.7)
    if n.startswith('Post'):return ('F13' if n[-1] in '12' else ('F14' if n[4]=='F' else 'F15'),4.43)
    if n.startswith('Hatch'):return ('F16',4.5)
    if n.startswith('Roof'):return ('P11',4.5)
    if n.startswith('Shield'):return ('P17',4.4)
    if n=='RAxle':return ('P04',9.45)
    if 'Disc' in n:return ({'R':'P03','H':'P05','K':'P15'}[n[0]],12.05)
    if n.startswith('Back'):return ('P10',4.4)
    if re.match('R[DS][12]$',n):return ('P03' if n[1]=='D' else 'P04',4.37)
    if n=='Toe':return ('P19',4.25)
    if n in ('AAxle','BAxle'):return ('P16',5.77)
    if n in ('UAxle','LAxle'):return ('P08',8.92)
    if n=='NAxle':return ('P12',9.5)
def measure(vertices,facets,head,s,r,back=2,limit=14):
    i=int(np.argmax(np.abs(s)));a,b=(i+1)%3,(i+2)%3
    p=vertices-head
    t=p[facets]
    z=-s[i]*t[:,:,i]
    use=(t[:,:,a].min(1)<r)&(t[:,:,a].max(1)>-r)&(t[:,:,b].min(1)<r)&(t[:,:,b].max(1)>-r)&(z.max(1)>-back)&(z.min(1)<limit)
    z=z[use];t=t[use]
    x=t[:,:,a];y=t[:,:,b]
    a,b,c=x.T;d,e,f=y.T
    den=(e-f)*(a-c)+(c-b)*(d-f)
    res=[]
    for angle in np.arange(24)*np.pi/12+.047:
        u,v=r*np.cos(angle),r*np.sin(angle)
        with np.errstate(divide='ignore',invalid='ignore'):
            m=((e-f)*(u-c)+(c-b)*(v-f))/den
            n=((f-d)*(u-c)+(a-c)*(v-f))/den
            ok=(m>=-1e-6)&(n>=-1e-6)&(m+n<=1.000001)&(abs(den)>1e-10)
            h=m*z[:,0]+n*z[:,1]+(1-m-n)*z[:,2]
            hs=h[ok&(h<limit)]
            if len(hs):res.append(round(float(hs.max()),4))
    return res
def report():
    bolts=read('evidence/fastening.json')['bolts']
    geo=read('evidence/geometry.json')
    rows=[];exceptions=[]
    mesh={}
    for src in ['unit','frame']:
        for n,p,t in meshdata(D/(src+'.json')):
            if re.match(r'^[PF]\d\d_',n):mesh[n[:3]]=(n,p,t)
    limits={}
    for k,(i,d,datum) in dict(P03=(0,1,61.65),P04=(0,-1,-10.15),P05=(1,-1,-123.6),
                P08=(1,-1,-141.2),P12=(1,-1,-132.3),P15=(1,-1,-113.1),
                P16=(1,-1,-122.2),P17=(1,-1,-100.6),P20=(1,-1,-123.6),P21=(1,-1,-113.1)).items():
        n,v,f=mesh[k]
        dz=d*(v[:,i]-datum)
        assert dz.max()<.0001,(k,dz.max())
        tri=v[f[(abs(dz[f])<.0001).all(1)]]
        area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1).sum()/2
        if k not in ('P20','P21'):assert area>50,(n,area)
        limits[n]=dict(axis='XYZ'[i],datum_mm=datum,peak_mm=round(float(dz.max()),5),surface_mm2=round(float(area),2))
    for k,cy,cz,radius in [('F14',0,-263.15,320),('F15',0,-263.15,320),('P11',-87,-19.85,76.2)]:
        n,v,_=mesh[k]
        radial=np.hypot(v[:,1]-cy,v[:,2]-cz)
        assert abs(float(radial.max())-radius)<.0001,(k,radial.max())
        limits[n]=dict(axis='X',radius_mm=radius,center_yz=[cy,cz],peak_mm=round(float(radial.max())-radius,5))
    dump('evidence/skin.json',limits)
    for v in bolts:
        id=v['id'];leg=id[2]=='_';key=id[5:] if leg else id[2:]
        h=np.array(v['top'],dtype=float);axis=np.array(v['axis'])
        spec=support(key,h[0])
        if not spec:exceptions.append(id);continue
        prefix,r=spec
        n,p,t=mesh[prefix]
        box=geo[id]['box']
        d=axis.nonzero()[0][0]
        assert abs(h[d]-box['min' if axis[d]>0 else 'max'][d])<1e-4,(id,h,axis,box)
        if prefix.startswith('P'):
            sign=1 if id[1]=='R' else -1
            h=(h-[140 if id[0]=='F' else -140,-18*sign,0])*[1,sign,1]
            axis=axis*[1,sign,1]
            n=id[:3]+n
        if 'Disc' in key:
            # The four horn heads share one coaxial recess. Inspect that surface
            # with the covers removed. Each head gets the height of its own face.
            if key[0]=='R':h[1:]=0
            else:h[0],h[2]=(0 if key[0]=='H' else 43),0
        values=measure(p,t,h,axis,r)
        rows.append([id,n,r,len(values),min(values,default=None),max(values,default=None)])
    with (D/'evidence/recess.csv').open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f);out.writerow(['볼트','외장 부품','측정 반경 mm','표면 검출 방향 수 /24','최소 매립 mm','최대 매립 mm']);out.writerows(rows)
    bad=[x for x in rows if x[3]!=24 or x[4] is None or x[4]<=0]
    print('recesses',len(rows),'check',len(bad),bad[:12],flush=True)
    print('rim minimum',min([x[4] for x in rows if x[4] is not None],default=None))
    dump('evidence/recess.json',dict(measured=len(rows),mask_exclusions=exceptions,partial_or_proud=bad))
    assert len(rows)==166 and len(exceptions)==60 and not bad
    assert all(('Ear' in s or s.startswith(('B_Main','B_Head','B_Power'))) for s in exceptions),exceptions
if __name__=='__main__':report()
