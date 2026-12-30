import json,zipfile
from eda_cli import ROOT,invoke
folder=ROOT/'exports/pcb';folder.mkdir(exist_ok=True)
r=invoke('''const base=BASE;const out=[];const gs=await eda.pcb_ManufactureData.getGerberFile('RobotDog_Main_v0.5',false,'mm',{integerNumber:4,decimalNumber:6},{metallicDrillingInformation:true,nonMetallicDrillingInformation:true,drillTable:true,flyingProbeTestingFile:true});if(!gs)throw Error('No Gerber output');out.push({type:'gerber',name:gs.name,size:gs.size,saved:await eda.sys_FileSystem.saveFileToFileSystem(base+'/RobotDog_Main_Gerber.zip',gs)});const pp=await eda.pcb_ManufactureData.getPickAndPlaceFile('RobotDog_Main','csv','mm');if(pp)out.push({type:'pick-place',size:pp.size,saved:await eda.sys_FileSystem.saveFileToFileSystem(base+'/native-pick-place.csv',pp)});const ipc=await eda.pcb_ManufactureData.getIpcD356AFile('RobotDog_Main');if(ipc)out.push({type:'IPC-D-356A',size:ipc.size,saved:await eda.sys_FileSystem.saveFileToFileSystem(base+'/RobotDog_Main.ipc',ipc)});await eda.pcb_Document.save();return out;'''.replace('BASE',json.dumps(folder.as_posix())),'pcb/export-manufacturing')
(folder/'export-status.json').write_text(json.dumps(r,indent=2),encoding='utf8')
print(r)
with zipfile.ZipFile(folder/'RobotDog_Main_Gerber.zip') as z:
 z.extractall(folder/'gerber');print(z.namelist())
