"""Top view in mm, Y down. Apply the v0.6 floorplan only to an unrouted board."""
import json
import sys
from eda_cli import ROOT, invoke

# Keep the inertial sensor near the center and the analog filters near PA0, PA1, PA4.
positions = {
    'U1': (41,37,270), 'U2': (45,58.4,0), 'U3': (44,19.5,0),
    'U4': (26,54,180), 'U5': (52.5,37.5,0),
    'Y1': (27.35,35,90), 'C4': (34.1,30.55,180), 'C5': (34.1,40.05,180),
    'C1': (42,59.7,0), 'C2': (42,57.1,0), 'C3': (45,54.6,180), 'R1': (48.55,59.7,0),
    'C6': (34.25,36.5,0), 'R2': (34.25,34.7,180), 'SW1': (20.8,34.5,0),
    'C7': (43.75,43.8,90), 'C8': (47.5,34.25,180), 'C9': (38.25,30,270),
    'C10': (34.25,32.9,0), 'C11': (34.25,38.25,0), 'C12': (31,44,0),
    'R9': (27.2,44,0), 'C22': (47.75,42,180),
    'R3': (40.25,30,270), 'R4': (42.25,30,90), 'R5': (41.55,43.8,90),
    'D1': (22.5,12,0), 'R6': (26.3,12,0), 'R7': (45.2,28.5,90), 'R8': (47.2,28.5,90),
    'C13': (50,15.25,180), 'R10': (50,18.25,0),
    'R23': (24,62.5,90), 'C14': (35.9,58.75,180),
    'R24': (34.95,49.4,90), 'C15': (34.95,43.8,90),
    'R25': (37.05,49.4,90), 'C20': (37.05,43.8,90),
    'R26': (39.15,49.4,90), 'C21': (39.15,43.8,90), 'R27': (51.75,47,90),
    'C16': (56.95,37.15,180), 'C17': (48.1,36.75,180),
    'C18': (56.95,39.05,180), 'C19': (53.75,33.1,270),
    'J9': (45,4.25,0), 'J10': (45,70.75,180), 'J11': (63.3,7.65,270),
}
for i, y in zip((1,5,3,7), (15.5,30.5,45.5,60.5)):
    positions[f'J{i}'] = (4,y,90)
    positions[f'J{i+1}'] = (86,y,270)
for i in range(8):
    positions[f'R{11+i}'] = (36,13.25+1.8*i,180)
for i in range(4):
    positions[f'R{19+i}'] = (52,25.85-1.8*i,0)

holes = [[10,5],[80,5],[10,70],[80,70]]
plan = dict(board=dict(width_mm=90, height_mm=75, thickness_mm=1.6, layers=4,
                       mounting_holes_mm=holes, hole_diameter_mm=3.2),
            coordinates='mm, top view, +X right, +Y rear, rotation CCW',
            placements=[dict(ref=k,x=x,y=round(y,3),rotation=a,layer=1)
                        for k,(x,y,a) in sorted(positions.items())])

if __name__ == '__main__':
    assert len(positions)==68
    if '--apply' in sys.argv:
        result = invoke("""const plan=DATA;
        const parts=await eda.pcb_PrimitiveComponent.getAll();
        const byRef=new Map(parts.map(p=>[p.getState_Designator(),p]));
        if(parts.length!==plan.length || plan.some(o=>!byRef.has(o.ref)) ||
           await eda.pcb_Layer.getTheNumberOfCopperLayers()!==4 ||
           (await eda.pcb_PrimitiveVia.getAll()).length || (await eda.pcb_PrimitivePour.getAll()).length ||
           (await eda.pcb_PrimitiveLine.getAll()).some(l=>[1,2,15,16].includes(l.getState_Layer())))
            throw Error('Expected the unrouted four-layer main board');
        for(const o of plan) {
            const id=byRef.get(o.ref).getState_PrimitiveId();
            await eda.pcb_PrimitiveComponent.modify(id,{x:o.x/.0254,y:-o.y/.0254,rotation:o.rotation,layer:1});
            const c=await eda.pcb_PrimitiveComponent.get(id);
            if(Math.abs(c.getState_X()*.0254-o.x)>.001 || Math.abs(c.getState_Y()*.0254+o.y)>.001 ||
               Math.abs(c.getState_Rotation()-o.rotation+360.001)%360>.002)
                throw Error('Placement mismatch '+o.ref);
        }
        return {saved:await eda.pcb_Document.save(),placed:plan.length};
        """.replace("DATA",json.dumps(plan['placements'])), 'pcb/place')
        print(result)
        assert result['saved']
    (ROOT/'main-pcb-placement.json').write_text(json.dumps(plan,indent=2)+'\n',encoding='utf8')
