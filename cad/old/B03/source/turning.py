"""Export and verify the three nominal C3604 parts. Z=0 is the flat face."""
from math import pi, dist
from cad import CAD, D, sc, dump

DRAWINGS = [
    # ID, Korean name, OD, bore, length, count
    ('Sleeve', '625ZZ 슬리브', 4.98, 3.20, 4.90, 4),
    ('Collar', '625ZZ 칼라', 7.00, 3.20, 1.50, 4),
    ('Mini', '623ZZ 미니 칼라', 4.20, 3.20, 1.50, 4),
]

def check(results, outer, bore, length):
    (body,)=results['bodies']
    expected=pi*(outer**2-bore**2)*length/4
    r=outer/2
    assert body['closed'] and body['face_types']=={'plane':2,'cylinder':2}
    assert dist(body['bbox']['min'],[-r,-r,0])<1e-5
    assert dist(body['bbox']['max'],[r,r,length])<1e-5
    assert dist(body['center_of_mass'],[0,0,length/2])<1e-5
    assert abs(body['volume_mm3']-expected)<1e-4
    return body['volume_mm3']

def parts():
    folder=D/'buy'
    folder.mkdir(exist_ok=True)
    inspect=dict(command='document.inspect',params=dict(measure=True))
    report=[]
    for part,name,outer,bore,length,qty in DRAWINGS:
        path=folder/f'B03-{part}.step'
        geom=CAD()
        geom.sleeve(part,'Z',0,length,(0,0),outer/2,bore/2)
        built=sc([*geom.cmds,inspect],'--out',path)[-1]
        volume=check(built,outer,bore,length)
        opened=sc([inspect],'--in',path,'--fail-on-import-warnings')[0]
        imported=check(opened,outer,bore,length)
        report.append(dict(file=path.name,name=name,qty=qty,OD=outer,ID=bore,L=length,
                           native_volume=volume,import_volume=imported,closed=True))
    dump('evidence/turning.json',report)
    print(report)

if __name__=='__main__':
    parts()
