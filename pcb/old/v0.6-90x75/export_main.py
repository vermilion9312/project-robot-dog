"""Render/inspect the actual editor documents; never reconstruct the circuit as an image."""
import json,sys,zipfile
from eda_cli import ROOT,invoke
m=json.loads((ROOT/'main-manifest.json').read_text(encoding='utf8'))
(ROOT/'exports').mkdir(exist_ok=True)
# The project already contains the sheet notes. A fresh checkout has no automation markers.
if '--add-notes' in sys.argv and not (ROOT/'automation'/'notes-created.json').exists():
    for index,pg in enumerate(m['pages']):
        page=ROOT/'RobotDog_Main'/'sch'/'Main'/f'{pg["name"]}.esch2'
        source=page.read_text(encoding='utf8')
        if any(n['text'] in source for n in m['notes'] if n['page']==index):
            raise SystemExit(f"{pg['name']} already has schematic notes. Export without --add-notes.")
    code='''const m=DATA;const out=[];for(let p=0;p<m.pages.length;p++){
    const tab=await eda.dmt_EditorControl.openDocument(m.pages[p].uuid);if(!await eda.dmt_EditorControl.activateDocument(tab))throw Error('Activation failed');if(!await eda.dmt_EditorControl.waitForDocumentReady(tab,15000))throw Error('Page unavailable');
    await eda.dmt_Schematic.modifySchematicPageTitleBlock(true,{'Company':{showTitle:false,showValue:false,value:'RobotDog'},'Version':{showTitle:false,showValue:false,value:'v0.6'},'Page Size':{showTitle:false,showValue:false,value:'A3'},'Size':{showTitle:false,showValue:false,value:'A3'},'Width':{showTitle:false,showValue:false,value:1654},'Height':{showTitle:false,showValue:false,value:1169}});
    for(const n of m.notes.filter(n=>n.page===p)){const t=await eda.sch_SourcePrimitiveText.add({projectId:m.project,schematicName:'Main',pageName:m.pages[p].name,x:n.x,y:n.y,text:n.text});if(!t.ok)throw Error(JSON.stringify(t));out.push(t.value);}
    if(!await eda.sch_Document.save())throw Error('Save failed');}
    return out;'''.replace('DATA',json.dumps(m))
    result=invoke(code,'add-notes');(ROOT/'automation'/'notes-created.json').write_text(json.dumps(result),encoding='utf8')
result=invoke('''const sync=await eda.sch_Document.waitForAllDocsConsistent({timeoutMs:30000});if(!sync.ok)throw Error(JSON.stringify(sync));const netlist=await eda.sch_Netlist.getNetlist('JLCEDA');const erc=await eda.sch_Drc.check(true,false,true);const png=await eda.sch_ManufactureData.getPngFile('RobotDog_Main',{width:4096});if(!png)throw Error('No PNG');const saved=await eda.sys_FileSystem.saveFileToFileSystem(IMGFILE,png);const persist=await eda.sch_SourceDocument.waitForPersistReady({projectId:PROJECT,timeoutMs:30000});return {sync,netlist,erc,png:{name:png.name,size:png.size,saved},persist};'''.replace('PROJECT',json.dumps(m['project'])).replace('IMGFILE',json.dumps((ROOT/'exports/native-pages.zip').resolve().as_posix())),'export-native')
if not result['png']['saved'] or not result['persist']['ok']:
    raise RuntimeError('Native schematic PNG export or source persistence failed.')
(ROOT/'exports'/'native-netlist.json').write_text(result.pop('netlist'),encoding='utf8')
(ROOT/'exports'/'native-erc.json').write_text(json.dumps(result['erc'],ensure_ascii=False,indent=2),encoding='utf8')
(ROOT/'exports'/'export-status.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
with zipfile.ZipFile(ROOT/'exports'/'native-pages.zip') as z:z.extractall(ROOT/'exports'/'pages')
print(json.dumps(result,ensure_ascii=True)[:6000])
