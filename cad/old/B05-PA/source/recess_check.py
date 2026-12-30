"""Measure screw head setback at 24 azimuths on each counterbore rim.
Use CAD snapshot geometry. Positive means the head lies below the local lip."""
from delivery import meshdata, D, read, dump
from collections import Counter
import csv, re, numpy as np
def support(n,x):
    if n.startswith(('Foot','End','Splice')):return ('F01' if x>0 else 'F02',4.7)
    if n.startswith('Post'):return ('F13' if n[-1] in '12' else ('F14' if n[4]=='F' else 'F15'),4.43)
    if n.startswith('Hatch'):return ('F16',4.5)
    if n.startswith('Roof'):return ('P11',4.5)
    if n.startswith('Shield'):return ('P23' if n[-1]=='H' else 'P24',4.4)
    if n.startswith('Back'):return ('P10',4.4)
    if re.match('R[DS][12]$',n):return ('P03' if n[1]=='D' else 'P04',4.37)
    if n=='Toe':return ('P19',4.25)
    if n in ('AAxle','BAxle'):return ('P16',5.77)
    if n in ('UAxle','LAxle'):return ('P08',8.92)
    if n=='NAxle':return ('P12',9.2)
def measure(vertices,facets,head,s,r,back=2):
    i=int(np.argmax(np.abs(s)));a,b=(i+1)%3,(i+2)%3
    p=vertices-head
    t=p[facets]
    z=-s[i]*t[:,:,i]
    use=(t[:,:,a].min(1)<r)&(t[:,:,a].max(1)>-r)&(t[:,:,b].min(1)<r)&(t[:,:,b].max(1)>-r)&(z.max(1)>-back)&(z.min(1)<3)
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
            hs=h[ok&(h<3)]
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
        values=measure(p,t,h,axis,r)
        rows.append([id,n,r,len(values),min(values,default=None),max(values,default=None)])
    with (D/'evidence/recess.csv').open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f);out.writerow(['볼트','주변 부품','측정 반경 mm','림 검출 방향 수 /24','최소 매립 mm','최대 매립 mm']);out.writerows(rows)
    bad=[x for x in rows if x[3]!=24 or x[4] is None or x[4]<=0]
    print('recesses',len(rows),'check',len(bad),bad[:12],flush=True)
    print('rim minimum',min([x[4] for x in rows if x[4] is not None],default=None))
    dump('evidence/recess.json',dict(measured=len(rows),mask_exclusions=exceptions,partial_or_proud=bad))
    assert len(rows)==114
if __name__=='__main__':report()
