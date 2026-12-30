"""Assembly operating mass. One local leg and one whole world chassis in millimetres."""
from load_math import *
from elastic_load import ANCHORS,ALLOW_G

def hardware(name,V,m):
    tag=name.split('_')[-1]
    kind=m['category']
    if kind=='spring':
        part=name.split('_')[0]
        return ('spring' if part=='Roll' else 'tension'),ALLOW_G[part] if tag=='Spring' else 0.
    if 'g' in m:
        return (kind if kind in ('nut','bearing','servo','misc','electric') else 'metal'),m['g']
    if kind=='servo':return ('servo',55.) if tag=='Servo' else ('included',0.)
    if kind=='horn':
        if tag=='Spline':return 'included',0.
        return 'metal',V*(.00785 if tag=='OEM' else .00270)
    if kind=='bearing':
        if tag=='Sleeve':return 'metal',V*.0085
        assert tag.startswith(('Outer','Inner'))
        small=name.split('_')[0] in {'H','K','A','B','U','L'}
        frac=.835 if small else .86
        return 'bearing',(1.23 if small else 4.53)*(frac if tag.startswith('Outer') else 1-frac)
    if kind in ('washer','bolt','oem','screw'):
        return 'metal',V*(.0027 if tag in ('Thin1','Thin2') else .00785)
    raise ValueError((name,m))

def parts(folder):
    src={}
    rows=[]
    def ref(name):
        source=folder/name
        src[name]=digest(source)
        return source
    for part in ['leg','frame']:
        meta=read(ref(part+'-meta.json'))
        weights=read(ref(part+'-grams.json'))
        if part=='leg':
            left=read(ref('left-grams.json'))
            assert left.keys()==weights.keys()
        assert set(weights)=={n for n,x in meta.items() if x['category']=='print'}
        seen=set()
        for n,c,v,points in native_mesh(ref(part+'.json')):
            assert n not in seen and v>0 and n in meta,(n,v)
            seen.add(n)
            m=meta[n];frame=part=='frame'
            if n in weights:
                cat='tpu' if n=='P19_Sole' or 'TPU' in m.get('material','') else 'pla'
                g=weights[n] if frame else (weights[n]+left[n])/2.
            elif frame:
                kind=m['category']
                categories={'spacer':'misc','nut':'nut','metal':'metal','misc':'misc','electric':'electric',
                            'bearing':'bearing','bolt':'metal','washer':'metal','screw':'metal','horn':'metal',
                            'pcb':'electric','battery':'electric'}
                cat=categories[kind]
                g=m['g']
            else:cat,g=hardware(n,v,m)
            assert 0<=g<2000,(n,g)
            rows.append(dict(id=n,name=m['name'],group='Chassis' if frame else m['group'],category=cat,g=g,center_mm=c,volume_mm3=v))
            if not frame and n in weights:rows[-1].update(right_g=weights[n],left_g=left[n])
            if n=='P19_Sole':sole=np.unique(points,axis=0)
        assert seen==set(meta),(seen-set(meta),set(meta)-seen)
    # Residual trim tape, adhesive and gear lubricant. Motor leads are included
    # in each servo's 55 g allowance, all additional wiring belongs to chassis.
    rows.append(dict(id='legFinish',name='마감 테이프와 윤활제 가정',group='Hip',category='misc',g=1.0,center_mm=np.array([0.,-95.,0.]),volume_mm3=None))
    assert sum(1 for x in rows if x['category']=='servo')==3
    assert sum(1 for x in rows if x['category']=='bearing')==22
    return rows,sole,src

def model(rows,scale=0):
    masses=defaultdict(float)
    mom={k:np.zeros(4) for k in groups+['Chassis']}
    for x in rows:
        cat=x['category'];group=x['group']
        mult=.20 if cat in ('pla','tpu') else .40 if cat=='electric' else 0
        g=x['g']*(1+scale*mult)
        if g==0:continue
        masses[cat]+=g*(1 if group=='Chassis' else 4)
        if cat in ('tension','spring'):
            # Exact centroid and virtual work of a symmetric spring of fixed mass.
            for key,point in ANCHORS[x['id'].split('_')[0]]:mom[key]+=g*np.r_[point,1.]/2000
        else:mom[group]+=g*np.r_[x['center_mm'],1.]/1000.
    k=sum(masses.values())/1000.
    assert abs(masses['servo']-660)<1e-7
    assert abs(k-mom['Chassis'][3]-4*sum(mom[x][3] for x in groups))<1e-8
    return k,dict(masses),mom

def breakdown(rows):
    parts={side+'PrintG':sum(x.get(side+'_g',0) for x in rows) for side in ['left','right']}
    for label,frame in [('frame',True),('leg',False)]:
        sums=defaultdict(float)
        for x in rows:
            if (x['group']=='Chassis')==frame:sums[x['category']]+=x['g']
        parts[label+'PartsG']=dict(sums)
        parts[label+'G']=sum(sums.values())
        parts[label+'PrintG']=sums['pla']+sums['tpu']
    return parts

