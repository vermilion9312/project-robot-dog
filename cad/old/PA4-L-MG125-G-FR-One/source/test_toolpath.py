from fit_check import *
from PIL import Image,ImageDraw,ImageFont
import csv
def audit():
    g,=list(D.glob('*.gcode'))
    verify=read(D/'checks/verified.json')
    assert sha(g)==verify['sha256']
    b=read(D/'checks/bed.json')
    s=get();a=np.array(list(deposition(g)))
    assert len(a)==verify['extrusion_segments']
    print('toolpath points',len(a),flush=True)
    use=a[a[:,6]==0]
    mid=(use[:,:2]+use[:,2:4])/2
    # Find the original footprint of each model deposition, excluding brim and supports.
    ids=np.full(len(mid),-1,np.int8);layers={}
    for i,p in enumerate(b['items']):
        k=p['id'];t=place(s[k],p['rotation'],p['x'],p['y'])
        shape=t.buffer(.32)
        sh.prepare(shape)
        ok=sh.intersects_xy(shape,mid[:,0],mid[:,1])
        assert (ids[ok]==-1).all()
        ids[ok]=i
        printed=use[ok,4].astype(int)
        levels=np.unique(printed)
        print(k,len(printed),levels[0],levels[-1],p['height'],len(levels),flush=True)
        assert levels[0]==1 and abs(.2*levels[-1]-p['height'])<=.202,(k,levels[-1])
        assert len(levels)==levels[-1]
        layers[k]=[len(printed),len(levels)]
    print('unassigned',int((ids<0).sum()),use[ids<0][:4],flush=True)
    assert min(ids)>=0
    fit(a,read(FR/'checks/parts.json'))
    print('motor checks passed',flush=True)
    from PIL import Image,ImageDraw
    for layer in (1,12,35,85,210,311):
        sample=a[a[:,4]==layer]
        z=6
        im=Image.new('RGB',(300*z,300*z),'white')
        dr=ImageDraw.Draw(im)
        for x,y,u,v,_,w,aux in sample:dr.line((x*z,(300-y)*z,u*z,(300-v)*z),fill='#e7a260' if aux else '#124958',width=max(1,round(w*z)))
        im.resize((1000,1000),Image.Resampling.LANCZOS).save(D/f'views/Layer-{layer}.png')
    store(D/'checks/deposition.json',dict(sha256=sha(g),parts=layers,unmatched=0,lines=len(a),support_lines=int(a[:,6].sum())))
if __name__=='__main__':audit()
