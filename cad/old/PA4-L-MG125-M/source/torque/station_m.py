from load_math import *
from mass import model
from motions import inputs
from edge import sweep
from loads import save
gaits=read(OUT/'gait-report.json')['motions']
M=model(read(OUT/'loads-mass.json')['parts'])
sole=next(np.unique(pts,axis=0) for n,c,v,pts in native_mesh(OUT/'leg.json') if n=='P19_Sole')
delta={k:np.array([-12. if k[0]=='F' else 12., 6. if k[1]=='R' else -6.,0]) for k in KEYS}
for k in KEYS:stations[k][0][:]+=delta[k].astype(int)
res={}
for name,fixture,frames in inputs():
 if fixture or gaits.get(name,{}).get('dynamic'):continue
 support=1.e9;peak=0.;invalid=0
 for frame in frames:
    r=rot(frame.get('pitch_deg',0))@rot(frame.get('roll_deg',0),True)
    frame['feet']={k:p+r@delta[k] for k,p in frame['feet'].items()}
    v=pose(M,sole,frame)
    choices,pts,perN,f,margin,valid,extreme,spread=sweep(M,sole,frame,v)
    support=min(support,margin.min())
    invalid+=(~valid).sum()
    if valid.any():peak=max(peak,float(abs(v['fixture_Nm']+perN[valid,None]*extreme[valid,:,:,None]).max()))
 res[name]=dict(peak=peak,gap=LIMIT-peak,worstCornerSupportMm=support,invalid=int(invalid))
 print(name,round(peak,4),round(support,2),invalid,flush=True)
save(OUT/'compact-loads.json',dict(kg=M[0],assumption="Station change only. Same angles and mass moments. Uncorrected height differences, slip and chassis changes omitted. No release for printing.",modes=res))
