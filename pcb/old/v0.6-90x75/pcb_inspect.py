import json
from eda_cli import ROOT,invoke
r=invoke('''const cs=await eda.pcb_PrimitiveComponent.getAll();const result=[];for(const c of cs){const ps=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.getState_PrimitiveId());result.push({id:c.getState_PrimitiveId(),ref:c.getState_Designator(),x:c.getState_X(),y:c.getState_Y(),rotation:c.getState_Rotation(),layer:c.getState_Layer(),pads:ps.map(p=>({id:p.getState_PrimitiveId(),num:p.getState_PadNumber(),net:p.getState_Net(),x:p.getState_X(),y:p.getState_Y(),rotation:p.getState_Rotation(),shape:p.getState_Pad(),hole:p.getState_Hole(),layer:p.getState_Layer()}))});}return {parts:result,stackup:await eda.pcb_Layer.getStackup(),ratlines:await eda.pcb_Document.getRatlines({limit:500}),rules:await eda.pcb_Drc.getCurrentRuleConfiguration()};''','pcb/inspect')
(ROOT/'automation/pcb/geometry.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')
for c in r['parts']:
 if c['ref'] in ['U1','U2','U3','U4','U5','Y1','J1','J5','J9','C1','R1']:
    print(c['ref'],[(p['num'],p['net'],round((p['x']-c['x'])*.0254,3),round((p['y']-c['y'])*.0254,3),p['shape']) for p in c['pads']])
print('stackup',r['stackup'])
