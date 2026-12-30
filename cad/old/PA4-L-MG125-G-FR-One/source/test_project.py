from outlines import *
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from pathlib import Path
def verify():
    p=D/'MG125-G-FR-24-K1.3mf'
    ref=read(D/'checks/overrides.json')
    with ZipFile(p)as z:
        assert z.testzip() is None
        xml=ET.fromstring(z.read('Metadata/model_settings.config'))
        assert len(xml.findall('plate'))==1 and len(xml.findall('plate/model_instance'))==24
        inst={o.attrib['id']:{f.attrib['key']:f.attrib['value']for f in o.findall('metadata')}for o in xml.findall('object')}
        assert len(inst)==24 and set(u['name']for u in inst.values())==set(keys)
        for q in inst.values():
            assert q['extruder']=='1'
            n=q['name']
            base=read(FR/'profiles'/('MG125-G-'+src[n]['plate']+'.json'))
            for k,v in ref[n].items():assert q[k]==v
            for k in ['sparse_infill_density','bottom_shell_layers','top_shell_layers','wall_loops']:assert q[k]==base[k]
        settings=json.loads(z.read('Metadata/project_settings.config'))
        print('printer',settings.get('printer_settings_id'),settings.get('filament_settings_id'),settings.get('curr_bed_type'),flush=True)
    actual=tm.load_scene(p).to_geometry()
    assert actual.is_volume and actual.body_count==24
    bed=read(D/'checks/bed.json')
    assert abs(bed['volume']-actual.volume)<.25 and np.max(np.abs(actual.bounds-bed['bounds']))<.003
    for piece in actual.split(only_watertight=False):
        x,y=piece.bounds[0,:2]
        record,=[q for q in bed['items'] if math.hypot(q['x']-x,q['y']-y)<.003]
        key=record['id']
        assert abs(piece.volume-src[key]['volume_mm3'])<.03 and abs(record['height']-piece.extents[2])<.002
    print('24 individual settings and 24 solids passed')
    store(D/'checks/project.json',dict(sha256=sha(p),solids=24,plates=1,size=actual.extents.tolist(),minimum_gap=bed['min_mm'],motor_gap=bed['nearest_motor'],objects=inst))
if __name__=='__main__':verify()
