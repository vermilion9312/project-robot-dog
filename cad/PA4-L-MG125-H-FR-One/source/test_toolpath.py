"""Verify actual Creality G-code and apportion material by bed footprint and extrusion."""
from fit_check import *
from PIL import Image, ImageDraw

def audit():
    g,=list(D.glob('*.gcode'))
    verify=read(D/'checks/verified.json')
    assert sha(g)==verify['sha256']
    b=read(D/'checks/bed.json')
    s=get()
    remain=iter(deposition(g))
    # Stream into compact numeric rows so a million moves need no Python object list.
    a=np.fromiter(remain,dtype=np.dtype((np.float64,8)),count=verify['extrusion_segments'])
    assert len(a)==verify['extrusion_segments'] and next(remain,None) is None
    print('toolpath points',len(a),flush=True)
    mask=a[:,6]==0
    use=a[mask]
    mid=(use[:,:2]+use[:,2:4])/2
    ids=np.full(len(mid),-1,np.int8)
    layers={};weights={};lengths={}
    total=float(a[:,7].sum())
    assert abs(total-verify['filament_mm'])<max(.2,.0005*total),(total,verify['filament_mm'])
    grams=float(verify['filament_g'])
    for i,p in enumerate(b['items']):
        k=p['id']
        t=place(s[k],p['rotation'],p['x'],p['y'])
        shape=t.buffer(.32)
        sh.prepare(shape)
        ok=sh.intersects_xy(shape,mid[:,0],mid[:,1])
        assert (ids[ok]==-1).all()
        ids[ok]=i
        printed=use[ok,4].astype(int)
        levels=np.unique(printed)
        lengths[k]=float(use[ok,7].sum())
        weights[k]=round(lengths[k]*grams/total,6)
        print(k,len(printed),levels[0],levels[-1],p['height'],len(levels),weights[k],flush=True)
        assert levels[0]==1 and abs(.2*levels[-1]-p['height'])<=.202,(k,levels[-1])
        assert len(levels)==levels[-1] and weights[k]>0
        layers[k]=[len(printed),len(levels)]
    print('unassigned',int((ids<0).sum()),use[ids<0][:4],flush=True)
    assert min(ids)>=0 and len(weights)==24
    aux=float(a[~mask,7].sum())
    assert abs(aux+sum(lengths.values())-total)<.0001
    del ids,mid,use
    net=sum(weights.values())
    assert abs(net+aux*grams/total-grams)<.00005
    mass=dict(kg=None,net_g=round(net,6),aux_g=round(aux*grams/total,6),gross_g=grams,
        total_filament_mm=total,model_extrusion_mm=sum(lengths.values()),support_brim_mm=aux,
        layer_count=verify['layers'],estimated_time=verify['estimated_time'],n_pla=24,
        source=sha(g),per_part_g=weights,per_part_filament_mm=lengths,
        method='Creality reported mass allocated by positive XY extrusion length in each of the 24 disjoint bed footprints. Net excludes brim and supports. No TPU or fasteners included.')
    mass.pop('kg')
    print(mass['net_g'],mass['aux_g'],mass['gross_g'],mass['estimated_time'],flush=True)
    store(D/'checks/net-grams.json',weights)
    store(D/'checks/mass-summary.json',mass)
    fit(a,b)
    print('All pilot bores and motor seating areas checked.',flush=True)
    for layer in (1,12,35,85,210,verify['layers']):
        sample=a[a[:,4]==layer]
        z=6
        im=Image.new('RGB',(300*z,300*z),'white')
        dr=ImageDraw.Draw(im)
        for x,y,u,v,_,w,aux,_ in sample:
            dr.line((x*z,(300-y)*z,u*z,(300-v)*z),fill='#e7a260' if aux else '#124958',width=max(1,round(w*z)))
        im.resize((1000,1000),Image.Resampling.LANCZOS).save(D/f'views/Layer-{layer}.png')
    store(D/'checks/deposition.json',dict(sha256=sha(g),parts=layers,unmatched=0,lines=len(a),support_lines=int(a[:,6].sum()),net_g=mass['net_g'],aux_g=mass['aux_g']))
if __name__=='__main__':audit()
