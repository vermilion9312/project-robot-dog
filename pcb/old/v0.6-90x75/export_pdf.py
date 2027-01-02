import json
from eda_cli import ROOT,invoke
(ROOT/'exports').mkdir(exist_ok=True)
folder=json.dumps((ROOT/'exports').resolve().as_posix())
result=invoke('''const out={};try{const f=await eda.sch_ManufactureData.getExportDocumentFile('RobotDog_Main','PDF',{theme:'Black on White',exportWithinFrameOnly:true},'Current Schematic',{range:'All',outputMethod:'Merged sheet'});if(f)out.pdf={size:f.size,name:f.name,saved:await eda.sys_FileSystem.saveFileToFileSystem(FOLDER+'/RobotDog_Main.pdf',f)};else out.pdf={available:false};}catch(e){out.pdf={error:String(e)}}const svg=await eda.sch_ManufactureData.getSvgFile('RobotDog_Main');if(svg)out.svg={size:svg.size,saved:await eda.sys_FileSystem.saveFileToFileSystem(FOLDER+'/native-svg.zip',svg)};return out;'''.replace('FOLDER',folder),'export-pdf-svg')
print(json.dumps(result,ensure_ascii=True))
if not result['pdf'].get('saved'):
    raise SystemExit('EasyEDA could not export the merged schematic PDF.')
