"""Print six individually reusable sliders, plus a section of the P03 guide and hole gauges."""
from delivery import *
from zipfile import ZipFile, ZIP_DEFLATED
import xml.etree.ElementTree as ET
def coupon():
    m=CAD()
    for j,d in enumerate((5.1,5.2)):
        for i,w in enumerate((14.,14.1,14.2)):
            n='P18_W'+str(int(round(10*w)))+'_D'+str(int(round(10*d)))
            p=(112+i*22,126+j*23)
            m.plan(n,n,IV,'Z',1,(0,0,0))
            m.shape(n,'Z',0,8.4,rect(p,w,12.5,1.65),ring(p,d/2))
            m.cyl(n,'Z',5.65,9,p,3.8,'cut')
    for n,p,w,h,holes in [
        ('Guide',(180,141),25,32,[rect((180,141),14.30,18.6,1.25)]),
        ('Gauges',(149.5,176),81,24,[ring((124+22*i,176),7) for i in range(3)]+[ring((183,176),2)])]:
        m.plan(n,n,C,'Z',1,(0,0,0))
        m.shape(n,'Z',0,8.75,rect(p,w,h,3),*holes)
    for i,d in enumerate((16.0,16.08,16.16)):m.cyl('Gauges','Z',1,10,(124+22*i,176),d/2,'cut')
    root=D/'fit';root.mkdir(exist_ok=True)
    m.c('document.inspect',measure=True)
    r=sc(m.cmds,'--save',root/'Fit.sc')[-1]
    assert all(v['closed'] for v in r['bodies']) and len(r['bodies'])==8
    assert not any(f.get('warning') or f.get('error') for f in r['timeline'])
    path=OUT/'fit.json'
    subprocess.run(['solidcraft-cli','export-snapshot',str(root/'Fit.sc'),'--tolerance','.007','--out',str(path)],check=True)
    rows=['<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>']
    items=[]
    for i,(n,v,f) in enumerate(meshdata(path),1):
        a=trimesh.Trimesh(v,f,process=True)
        if a.volume<0:a.invert()
        assert a.is_volume and a.body_count==1 and abs(a.bounds[0,2])<1.e-5
        rows.append(f'<object id="{i}" name="{n}" type="model"><mesh><vertices>')
        for x,y,z in a.vertices:rows.append(f'<vertex x="{x:.6f}" y="{y:.6f}" z="{z:.6f}"/>')
        rows.append('</vertices><triangles>')
        for x,y,z in a.faces:rows.append(f'<triangle v1="{x}" v2="{y}" v3="{z}"/>')
        rows.append('</triangles></mesh></object>')
        items.append(f'<item objectid="{i}"/>')
        a.apply_translation(-a.bounds[0]);a.export(root/(n+'.stl'))
    file=root/'PA5-Fit.3mf'
    with ZipFile(file,'w',compression=ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model',''.join(rows+['</resources><build>']+items+['</build></model>']))
    scene=trimesh.load_scene(file)
    assert len(scene.geometry)==8 and all(o.is_volume and o.body_count==1 for o in scene.geometry.values())
    print('PASS',len(scene.geometry),scene.bounds)
if __name__=='__main__':coupon()
