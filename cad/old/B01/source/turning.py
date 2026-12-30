"""Individual exchange parts for the two turned brass items. Dimensions in mm."""
from cad import *
def parts():
    result=[]
    for k,outer,length in [('Sleeve',4.98,4.90),('Collar',6.00,1.50)]:
        m=CAD();m.sleeve(k,'Z',0,length,(0,0),outer/2,1.60)
        path=D/'buy'/('B01-'+k+'.step')
        sc(m.cmds,'--out',path)
        v=sc([dict(command='document.inspect',params=dict(measure=True))],'--in',path,'--fail-on-import-warnings')[0]['bodies']
        assert len(v)==1 and v[0]['closed'] and abs(v[0]['volume_mm3']-m.known[k])<.0001
        result.append(dict(file=path.name,qty=4,OD=outer,ID=3.2,L=length,import_volume=v[0]['volume_mm3'],closed=True))
    print(result)
    dump('evidence/turning.json',result)
if __name__=='__main__':parts()
