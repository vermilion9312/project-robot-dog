"""Domestic purchase study. Do not edit the CAD, nominal viewer or original solver inputs.
Run from the PA4-L-MG125 folder via python source/torque/korean_stock.py.
"""
import sys,math,csv,json
from pathlib import Path
import numpy as np
import loads,elastic_load as el,edge,verify
from load_math import OUT,ROOT,LIMIT,DRIVE,read,digest
from dataclasses import dataclass,asdict
from tempfile import TemporaryDirectory
from shutil import copyfile
DEST=OUT/'stock'
DEST.mkdir(exist_ok=True)
@dataclass
class Product:
    code:str
    D:float
    d:float
    L:float
    P:float
    k:float
    xmax:float
    maxN:float
    turns:float=None
    density:float=.00785
    def force(self,c):return self.P+self.k*(np.array(c)+6-self.L)
    def grams(self):
        # Closed winding plus an allowance for two end loops, not a measured mass.
        n=(self.L-2*(self.D-2*self.d))/self.d if self.turns is None else self.turns
        return round(self.d**2*math.pi/4*(n*math.hypot(math.pi*(self.D-self.d),self.d)+2*math.pi*(self.D-self.d))*self.density,4)
    def describe(self,c0,rng):
        lo,hi=rng
        return dict(**asdict(self),g=self.grams(),pin=6.0,neutralN=float(self.force(c0)),extension=[lo+6-self.L,hi+6-self.L],
                    minN=float(self.force(lo)),peakN=float(self.force(hi)),spare=self.L+self.xmax-hi-6,headroom=self.maxN-float(self.force(hi)))
items={x.code:x for x in [
    Product('AWU10-50',10,1.1,50,4.71,.71,26.3,23.24),
    Product('AWU10-65',10,1.1,65,4.71,.48,38.6,23.24),
    Product('AWS10-55',10,1.2,55,5.49,.88,28.2,30.99),
    Product('AWS10-65',10,1.2,65,5.49,.76,34.2,30.99),
    Product('AWU10-60',10,1.1,60,4.71,.52,35.7,23.24),
    Product('KSSC-6676',9,1,47.9,6.252,.6076,81.2-47.9,26.46,31.5),
    Product('KSSC-6678',9,1,65.9,6.252,.3822,118.8-65.9,26.46,49.5),
    Product('SAMINI-22-1043',10,1.2,65,5.8,.660,45.3*.8,35.7*.8,None,.00793),
    Product('SAMINI-21-1043',10,1.2,65,3.77,.756,43.6*.8,36.8*.8),
    Product('KSSC-2167',10,1.2,65.3,8.82,.6527,104.6-65.3,34.496,39.5,.00793),
]}
R='AWU10-50'
HK='AWU10-65'
def main(r=R,h=HK,folder=DEST):
    a,b=items[r],items[h]
    orig=read(OUT/'loads.json')
    ranges=read(OUT/'loads-mass.json')['elasticRange']
    info={n:x.describe(c0,ranges[k]) for n,x,c0,k in [('spring',a,el.R_REF,'springLength'),('tension',b,el.HK_REF,'hkLength')]}
    for s in info.values():
        assert min(s['spare'],s['headroom'],s['extension'][0])>0 and s['D']<=10 and s['D']-2*s['d']>6
    el.R_PRE,el.R_RATE=float(a.force(el.R_REF)),a.k
    el.HK_PRE,el.HK_RATE=float(b.force(el.HK_REF)),b.k
    el.ALLOW_G.update(Roll=a.grams(),Knee=b.grams())
    # The comparison is the old H-K law at the same R spring and revised mass.
    el.HK_PREVIOUS=orig['tension']['preload']
    def prior(v,drive):
        F=v['hkForce']
        delta=F-(el.HK_PREVIOUS+orig['tension']['rate']*(v['hkLength']-el.HK_REF))
        return delta[:,None]*np.column_stack([np.zeros_like(F),v['hkH']/F,v['hkK']/F])/drive
    edge.prior_delta=el.prior_delta=prior
    folder.mkdir(exist_ok=True,parents=True)
    # Keep all reference files immutable and run the existing verification on the same inputs.
    with TemporaryDirectory(dir=folder) as tmp:
        tmp=Path(tmp)
        for f in orig['source']:
            if f not in ('torque-paths.json','routines.json'):copyfile(OUT/f,tmp/f)
        d,detail=loads.report(tmp)
        val=verify.validate(tmp)
    for n,s in info.items():
        d[n].update(s)
    d['tension']['previousRate']=orig['tension']['rate']
    sp=detail['elasticRange']
    for tag,force,key in [('spring','forceN','springLength'),('tension','hkForce','hkLength')]:
        assert np.allclose([info[tag]['minN'],info[tag]['peakN']],sp[force],atol=1e-9)
    if r==R and h==HK:
        for nm,v in d['modes'].items():
            for i,row in enumerate(v['frames']):
                old=orig['modes'][nm]['frames'][i]
                for k in ('springLength','hkLength','Rangle'):assert np.allclose(old[k],row[k])
                assert np.allclose(a.force(row['springLength']),row['forceN'])
                assert np.allclose(b.force(row['hkLength']),row['hkForce'])
    loads.save(folder/'loads.json',d)
    loads.save(folder/'loads-mass.json',detail)
    loads.save(folder/'validation.json',val)
    loads.save(folder/'spec.json',info)
    print('final',d['kg'],info)
    return d
if __name__=='__main__':
    if len(sys.argv)>1:main(sys.argv[1],sys.argv[2],DEST/(sys.argv[1]+'_'+sys.argv[2]))
    else:main()
