"""Check mounting relief and unconnected moving rims. min_gap reports the search radius when farther apart."""
from verify import *
from kin import groups
def main():
    B={n:obj(p,f) for n,p,f in meshdata() if n[:1]=='P'}
    def gap(a,b,limit=2):
        return B[a].min_gap(B[b],limit)
    out=dict(back_drive=gap('P02_Cradle','P03_Drive'),back_idler=gap('P02_Cradle','P04_Idler'),
        inlay=gap('P06_Shin','P13_Inlay',1),seat=gap('P06_Shin','P12_Bezel',1),search_cap=3,rocker_thigh=[],cowl_crank=[],rocker_crank=[],coupler_thigh=[],caps=[],journal=gap("P07_Rocker","P14_Hub"),toe_relief=gap("P19_Sole","P13_Inlay"))
    angles=[sample(i) for i in range(33)]+[[0,h,k] for h,k in product(*LIMITS[1:])]
    for q in angles:
        t=fk(q)
        v=B['P05_Thigh'].transform(t['Thigh']).min_gap(B['P07_Rocker'].transform(t['Rocker']),3)
        out['rocker_thigh'].append([q,v])
        for key,a,b in [('cowl_crank','P17_Cowl','P15_Crank'),('rocker_crank','P07_Rocker','P15_Crank'),('coupler_thigh','P16_Coupler','P05_Thigh'),('caps','P21_KCover','P16_Coupler')]:
            g={'P17':'Hip','P15':'Crank','P07':'Rocker','P16':'Coupler','P05':'Thigh','P21':'Crank'}
            val=B[a].transform(t[g[a[:3]]]).min_gap(B[b].transform(t[g[b[:3]]]),3)
            out[key].append([q,val])
    print({k:min(x[1] for x in v) if isinstance(v,list) else v for k,v in out.items()})
    print(min(out['rocker_thigh'],key=lambda t:t[1]))
    assert min(t[1] for t in out['rocker_thigh'])>0
    dump('evidence/clearances.json',out)
if __name__=='__main__':main()
