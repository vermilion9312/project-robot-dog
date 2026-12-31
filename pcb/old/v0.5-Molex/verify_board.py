"""Rebuild copper and run native checks. Only run in the working main project."""
import json, sys
from pathlib import Path
from eda_cli import ROOT,invoke
session=json.loads((ROOT/'session.json').read_text(encoding='utf8'))
if (ROOT/'RobotDog_Main/RobotDog_Main.eprj3').resolve()!=Path(session['path']).resolve():
    raise SystemExit('Select the current RobotDog_Main project')
code="""const project=await eda.dmt_Project.getCurrentProjectInfo();
const id=project.data[0].pcb.uuid;
if (id!=='3da5b69396742efa')throw Error('Unexpected PCB');
const t=await eda.dmt_EditorControl.openDocument(id);
if (!t || !await eda.dmt_EditorControl.activateDocument(t) || !await eda.dmt_EditorControl.waitForDocumentReady(t,25000))throw Error('PCB unavailable');
if(SYNC_CHANGES && !await eda.pcb_Document.importChanges(project.data[0].schematic.uuid,true))throw Error('Schematic transfer failed');
const cs=await eda.pcb_PrimitiveComponent.getAll();
const js=cs.filter(c=>c.getState_Designator().startsWith('J'));
if(cs.length!==68||js.length!==11)throw Error('Unexpected component count: '+cs.length+' / '+js.length);
const pins=[];
for(const c of js) {
 const ref=c.getState_Designator();const ids=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.getState_PrimitiveId());
 const n=['J9','J10'].includes(ref)?6:['J1','J2','J3','J4'].includes(ref)?4:5;
 if (ids.length!==n)throw Error(ref+' pin count '+ids.length);
 for (const p of ids)pins.push({ref,pin:p.getState_PadNumber(),net:p.getState_Net(),layer:p.getState_Layer(),hole:p.getState_Hole(),xy:[p.getState_X()*.0254,-p.getState_Y()*.0254]});
}
const rebuilt=[];
if (REBUILD){
 const pours=await eda.pcb_PrimitivePour.getAll();
 if(pours.length!==2)throw Error('Unexpected copper layer count');
 for(const p of pours) {
  const fill=await p.rebuildCopperRegion();
  rebuilt.push({layer:p.getState_Layer(),id:fill?.getState_PrimitiveId(),count:fill?.getState_PourFills()?.length});
 }
 if (!await eda.pcb_Document.save())throw Error('Save failed');
}
const drc=await eda.pcb_Drc.checkDetailed({includeGroups:true});
const ratlines=await eda.pcb_Document.getRatlines({limit:1000});
return {drc,ratlines,rebuilt,pins};""".replace('REBUILD','true' if '--rebuild' in sys.argv else 'false').replace('SYNC_CHANGES','true' if '--sync' in sys.argv and '--rebuild' in sys.argv else 'false')
mode='rebuilt' if '--rebuild' in sys.argv else 'reopened'
r=invoke(code,'pcb/verify-'+mode)
(ROOT/f'exports/pcb/{mode}.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')
print(r['rebuilt'],len(r['pins']),r['pins'][0])
print('DRC',r['drc']['state'],r['drc']['totalCount'],'ratlines',r['ratlines']['total'])
print(json.dumps(r['drc']['violations'],ensure_ascii=True)[:2000])
print(str(r['ratlines']['items'])[:500])
if r['drc']['state']!='passed' or r['ratlines']['total'] or r['drc']['totalCount']:raise SystemExit(1)
