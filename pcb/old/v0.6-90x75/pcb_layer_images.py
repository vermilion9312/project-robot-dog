"""Capture each side after the native view has redrawn, and restore layer visibility."""
import json, time
from eda_cli import ROOT,invoke
folder=ROOT/'exports/pcb'
old=invoke('return (await eda.pcb_Layer.getAllLayers()).filter(l=>l.layerStatus===1).map(l=>l.id);','pcb/layers-before')
try:
    for layer in (1,2):
        code="""const n=LAYER;await eda.pcb_Layer.selectLayer(n);
        await eda.pcb_Layer.setLayerVisible([n,n+2,11,12],true);
        await eda.pcb_Document.zoomToBoardOutline();
        return (await eda.pcb_Layer.getAllLayers()).filter(l=>l.layerStatus===1).map(l=>l.id);""".replace('LAYER',str(layer))
        print(invoke(code,f'pcb/show-{layer}'))
        time.sleep(1)
        file=folder/f'native-layer-{layer}.png'
        saved=invoke("const f=await eda.dmt_EditorControl.getCurrentRenderedAreaImage();return await eda.sys_FileSystem.saveFileToFileSystem("+json.dumps(file.as_posix())+",f);",f'pcb/render-{layer}')
        assert saved
finally:
    invoke('await eda.pcb_Layer.setLayerVisible('+json.dumps(old or [1,2,3,4,11,12])+',true);await eda.pcb_Layer.selectLayer(1);return true;','pcb/restore-layers')
if (folder/'native-layer-1.png').read_bytes()==(folder/'native-layer-2.png').read_bytes():raise SystemExit('Layer previews did not refresh')
