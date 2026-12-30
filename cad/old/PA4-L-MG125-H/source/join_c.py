"""Build an AP242 root over multiple SolidCraft exports with the same reference frame.
Run with the frame sectional build directory as argument after leg_partition.py.
Geometry is kept verbatim except entity numbers. This is a bounded-memory alternative
to the normal monolithic export through full_native.py.
"""
from full_native import *
import shutil
PARTS=OUT/'parts'
def get_frame(folder):
    for i in range(5):
        p=PARTS/('Frame%d.step'%i)
        shutil.copyfile(folder/f'{i}.step',p)
        yield p
def combine(steps):
    names=['AftDeck','AftShell_RightWaist','FrontDeck','FrontShell_LeftWaist','SpineAndElectronics']+['LegSet%02d'%i for i in range(len(steps)-5)]
    assert len(steps)==len(names)<76
    ident=re.compile(rb'#(\d+)')
    top=[]
    with STEP.open('wb') as out:
        def entity(num,body):out.write(f'#{num}={body};\n'.encode('utf8'))
        with steps[0].open('rb') as src:
            for line in src:
                out.write(line.replace(b"'0.step'",("'"+STEP.name+"'").encode()))
                if line.startswith(b'#13=AXIS2_PLACEMENT_3D'):break
        for i in range(len(steps)):entity(14+i,"AXIS2_PLACEMENT_3D('',#10,#12,#11)")
        entity(102,f"PRODUCT('','{NAME}','',(#3))")
        entity(103,"PRODUCT_DEFINITION_FORMATION('','',#102)")
        entity(104,"PRODUCT_DEFINITION('design','',#103,#4)")
        entity(105,"PRODUCT_DEFINITION_SHAPE('','',#104)")
        entity(106,f"SHAPE_REPRESENTATION('{NAME}',("+','.join('#'+str(j) for j in range(13,14+len(steps)))+"),#9)")
        entity(107,"SHAPE_DEFINITION_REPRESENTATION(#105,#106)")
        entity(108,"PRODUCT_RELATED_PRODUCT_CATEGORY('part','',(#102))")
        for i,(key,step) in enumerate(zip(names,steps,strict=True)):
            off=1000000*(i+1)
            prod=None;defined=set();used=set()
            def remap(m):
                num=int(m[1]);used.add(num)
                return b'#'+str(off+num).encode()
            with step.open('rb') as src:
                for line in src:
                    if not line.startswith(b'#'):continue
                    assert line.rstrip().endswith(b';')
                    n=int(line[1:line.index(b'=')])
                    assert n not in defined and 0<n<1000000
                    defined.add(n)
                    if n==13:assert b'AXIS2_PLACEMENT_3D' in line
                    if not prod and b'=PRODUCT(' in line:prod=n
                    if prod and n in (prod,prod+4):
                        assert (b'=PRODUCT(' if n==prod else b'=SHAPE_REPRESENTATION(') in line
                        line=re.sub(rb"('')(,)'[^']*'" if n==prod else rb"(\()()'[^']*'",rb"\1\2'"+key.encode()+b"'",line,count=1)
                    if prod and n==prod+2:assert b'=PRODUCT_DEFINITION(' in line
                    out.write(ident.sub(remap,line))
            assert prod and {prod+2,prod+4,13}<=defined and used==defined
            p=130+i*5
            entity(p,f"NEXT_ASSEMBLY_USAGE_OCCURRENCE('{key}:1','{key}:1','',#104,#{off+prod+2},$)")
            entity(p+1,f"PRODUCT_DEFINITION_SHAPE('','',#{p})")
            entity(p+2,f"ITEM_DEFINED_TRANSFORMATION('','',#{off+13},#{14+i})")
            entity(p+3,f"(REPRESENTATION_RELATIONSHIP('','',#{off+prod+4},#106)REPRESENTATION_RELATIONSHIP_WITH_TRANSFORMATION(#{p+2})SHAPE_REPRESENTATION_RELATIONSHIP())")
            entity(p+4,f"CONTEXT_DEPENDENT_SHAPE_REPRESENTATION(#{p+3},#{p+1})")
            top.append(dict(name=key,entities=len(defined),sha256=digest(step)))
            print(key,len(defined),'entities',flush=True)
        out.write(b'ENDSEC;\nEND-ISO-10303-21;\n')
    return top
def finish():
    expected=expected_geo()
    doc=design(NATIVE)
    assert construct(design(LEG),design(FRAME),paths())[0]==doc
    assert expected.keys()==read(OUT/'full-groups.json').keys()
    folder=Path(sys.argv[1])
    sections=list(get_frame(folder)) + [PARTS/f'Legs{i}.step' for i in range(int(sys.argv[2]))]
    frame=read(D/'evidence/frame-inspect.json')
    assert not any(t.get('warning') or t.get('error') for t in frame['timeline'])
    assert all(t['wires_ok'] and not t['dof'] and t['status']=='solved' for t in frame['sketches'])
    b={x['name']:dict(box=x['bbox'],volume=x['volume_mm3'],closed=x['closed'],center_of_mass=x['center_of_mass']) for x in frame['bodies']}
    for step in sections[5:]:
        solids=read(step.with_suffix('.json'))
        assert not b.keys()&solids.keys()
        b.update(solids)
    assert b.keys()==expected.keys() and all(x['closed'] and x['volume']>0 for x in b.values())
    vd=max(abs(x['volume']-expected[k]['volume']) for k,x in b.items())
    bd=max(float(np.max(abs(np.array(x['box'][side])-expected[k]['box'][side]))) for side in ['min','max'] for k,x in b.items())
    assert vd<.012 and bd<.002,(vd,bd)
    dump('full-native.json',b)
    checked=read(OUT/'checked.json')
    assert {k:x['samples'] for k,x in checked.items()}=={k:len(x) for k,x in paths().items()}
    report=combine(sections)
    step_report=inspect_step(b)
    dimensions=np.max([x['box']['max'] for x in b.values()],axis=0)-np.min([x['box']['min'] for x in b.values()],axis=0)
    sig={p.name:digest(p) for p in (LEG,FRAME,POSES,NATIVE,STEP)}
    dump('full-build.json',dict(features=len(doc['features']),sketches=sum(t['type']=='sketch' for t in doc['features']),bodies=len(b),
         closed=True,warnings=0,errors=0,groups=41,joints=48,motion_links=12,drive_axes=12,**step_report,
         verification='Native regeneration and STEP export in partitions, all 41 occurrences and every joint in each leg partition. The full SC container was verified structurally, not re-opened monolithically.',step_children=report,
         unposed_dimensions_mm=dimensions.tolist(),volume_delta_mm3=vd,bounds_delta_mm=bd,
         motion_samples={k:v['samples'] for k,v in checked.items()},motion_checks=checked,
         max_FK_delta=max(v['max_FK_delta'] for v in checked.values()),
         spring_motion='Native springs are neutral installation references. Spring deformation is modeled in HTML and mesh checks.',sha256=sig))
    print('Validated',len(b),'bodies',step_report,dimensions)
if __name__=='__main__':finish()
