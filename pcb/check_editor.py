"""Read back native files in an isolated EasyEDA session. Never route or edit the original."""
import sys,time,json,zipfile
from pathlib import Path
from eda_cli import ROOT,call
from audit_integrated import audit

def run(folder,s,code,name,timeout=90000):
    file=folder/(name+'.js')
    file.write_text(code,encoding='utf8')
    v=call(['invoke','--session',s,'--code-file',file.as_posix(),'--timeout',str(timeout)],timeout/1000+25)['value']
    (folder/(name+'.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
    return v

def inspect(folder,sync=False,step=False,rebuild=False,gerber=False):
    project=folder/'RobotDog_Main/RobotDog_Main.eprj3'
    session=call(['open','--path',project.as_posix(),'--headless','true'])['value']
    if not session['headless'] or Path(session['path']).resolve()!=project.resolve():
        raise RuntimeError('Use a new headless work copy')
    sid=session['sessionId']
    def capture(js,name,timeout=90000):return run(folder,sid,js,name,timeout)
    def tab(k):
        v=capture("""const p=await eda.dmt_Project.getCurrentProjectInfo();const api=eda.dmt_EditorControl;
        const id=IDX===0?p.data[0].pcb.uuid:p.data[0].schematic.page[IDX-1].uuid;
        const t=await api.openDocument(id);if(!t)throw Error('No tab '+id);await api.activateDocument(t);
        return [await api.waitForDocumentReady(t,30000),p.data[0].schematic.page.length];""".replace("IDX",str(k)),'tab')
        if v!=[True,9]:raise ValueError(v)
    try:
        for i in range(12):
            try:
                if capture("return (await eda.dmt_Project.getCurrentProjectInfo())?.data?.[0]?.pcb?.uuid || null;","ready",15000):break
            except RuntimeError:
                if i==11:raise
            time.sleep(1)
        tab(5)
        capture("""const n=await eda.sch_Netlist.getNetlist('JLCEDA');
            const erc=await eda.sch_Drc.check(true,false,true);return {n,erc};""",'netlist')
        tab(0)
        if sync:
            r=capture("""const p=await eda.dmt_Project.getCurrentProjectInfo();
              const imp=await eda.pcb_Document.importChanges(p.data[0].schematic.uuid,true);
              return [imp,(await eda.pcb_PrimitiveComponent.getAll()).length,await eda.pcb_Document.save()];""",'sync')
            if r!=[True,221,True]:raise ValueError(r)
            return
        if rebuild:
            poured=capture("""const result=[];
                for(const pour of await eda.pcb_PrimitivePour.getAll()){
                  result.push(!!(await pour.rebuildCopperRegion()));
                }
                return [result,await eda.pcb_Document.save()];""","poured",180000)
            if poured!=[[True]*6,True]:raise ValueError('Copper rebuild failed')
        capture("""const parts=[];
            for(const c of await eda.pcb_PrimitiveComponent.getAll()){
              const id=c.getState_PrimitiveId(),ps=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id);
              parts.push({id,ref:c.getState_Designator(),x:c.getState_X(),y:c.getState_Y(),rotation:c.getState_Rotation(),
                layer:c.getState_Layer(),pads:ps.map(p=>({id:p.getState_PrimitiveId(),num:p.getState_PadNumber(),
                net:p.getState_Net(),x:p.getState_X(),y:p.getState_Y(),rotation:p.getState_Rotation(),shape:p.getState_Pad(),
                hole:p.getState_Hole(),layer:p.getState_Layer()}))});
            }
            return {parts,stackup:await eda.pcb_Layer.getStackup(),ratlines:await eda.pcb_Document.getRatlines({limit:1000}),
                    rules:await eda.pcb_Drc.getCurrentRuleConfiguration()};""",'geometry')
        capture("return await eda.pcb_Drc.checkDetailed({includeGroups:true});","drc")
        capture("""const models={};
            for(const c of await eda.pcb_PrimitiveComponent.getAll()){
              models[c.getState_Designator()]=c.getState_Model3D() || null;
            }
            return models;""","models")
        if gerber:
            dest=json.dumps((folder/'Gerber.zip').as_posix())
            result=capture("""const f=await eda.pcb_ManufactureData.getGerberFile(
                'RobotDog_Main',false,'mm',{integerNumber:4,decimalNumber:6},
                {metallicDrillingInformation:true,nonMetallicDrillingInformation:true,
                 drillTable:true,flyingProbeTestingFile:true});
                if (!f) return false;
                return await eda.sys_FileSystem.saveFileToFileSystem(DEST,f);""".replace('DEST',dest),
                'gerber',210000)
            if not result or not (folder/'Gerber.zip').is_file():
                raise ValueError('Gerber export failed')
            print('CAM check directory',folder)
        if step:
            # Verify real model files. Don't let automatic height boxes mask missing links.
            dest=json.dumps((folder/'Board.step').as_posix())
            result=capture("""const f=await eda.pcb_ManufactureData.get3DFile(
                'Board','step',['Component Model'],'Outfit',false);
                if (!f) return false;
                return await eda.sys_FileSystem.saveFileToFileSystem(DEST,f);""".replace('DEST',dest),
                "step_export",360000)
            if not result or not (folder/'Board.step').is_file():
                raise ValueError('3D export failed')
        audit(project.parent,folder)
    finally:
        call(['session','close','--session',sid])

if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1] in ('--sync','--rebuild'):
        folder=ROOT/'automation'/sys.argv[2]
        if folder.resolve().parent!=(ROOT/'automation').resolve():raise ValueError('Invalid work copy')
        inspect(folder,sync=sys.argv[1]=='--sync',rebuild=sys.argv[1]=='--rebuild')
    else:
        folder=ROOT/'automation'/('verify-'+str(time.time_ns()))
        with zipfile.ZipFile(ROOT/'RobotDog_Main_EasyEDA_Pro.zip') as z:
            files={p.relative_to(ROOT).as_posix():p for p in (ROOT/'RobotDog_Main').rglob('*') if p.is_file()}
            if sorted(z.namelist())!=sorted(files) or not all(z.read(n)==p.read_bytes() for n,p in files.items()):
                raise ValueError('Working tree and EasyEDA ZIP differ')
            z.extractall(folder)
        inspect(folder,step='--step' in sys.argv,gerber='--gerber' in sys.argv)
