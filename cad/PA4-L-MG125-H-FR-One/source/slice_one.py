from outlines import *
from project import make_project
from native_cli import run_embedded
import check_k1
from pathlib import Path
bed=read(D/'checks/bed.json')
label='MG125-H-FR-24'
target=D/(label+'_K1Max_04_HyperPLA_HT.gcode')
def run():
 exe,=Path(os.environ['ProgramFiles']).glob('Creality/Creality Print 7*/CrealityPrint.exe')
 srcfile=D/'checks'/(label+'.3mf')
 assert sha(srcfile)==bed['archive_sha256']
 with tempfile.TemporaryDirectory(prefix='K1one_') as td:
    w=Path(td)
    f,c=profiles(exe,w,{'kind':'structure'},(4,4,15),True)
    c.update(name=label,print_settings_id=label,independent_support_layer_height='0',tree_support_adaptive_layer_height='0',
             outer_wall_speed='40',inner_wall_speed='75',outer_wall_acceleration='1200',brim_type='no_brim',brim_width='2.6',brim_object_gap='0.15',support_speed='85',bridge_no_support='1',
             max_bridge_length='6',minimum_support_area='12',support_object_xy_distance='0.55',support_top_z_distance='0.2',
             support_interface_spacing='0.32',support_interface_speed='55')
    store(w/'process.json',c)
    shutil.copyfile(w/'process.json',D/'profiles'/f'{label}.json')
    print('preparing',flush=True)
    scene=tm.load_scene(srcfile)
    trio=[];opts={}
    for itm in bed['items']:
        n=itm['id']
        cfg=read(FR/'profiles'/('MG125-G-'+itm['group']+'.json'))
        props={k:cfg[k]for k in ['wall_loops','top_shell_layers','bottom_shell_layers','top_shell_thickness','bottom_shell_thickness','sparse_infill_density']}
        if itm['group']=='FR02':
            props.update(outer_wall_speed='36',inner_wall_speed='60',outer_wall_acceleration='1000')
        if n.startswith(('P01','P02','P03','P07','P08','P16')):props.update(brim_type='outer_only',brim_width='3',brim_object_gap='0.15')
        trio.append((n,scene.geometry[n],props))
        opts[n]=props
    store(D/'checks/overrides.json',opts)
    make_project(exe,w,trio)
    shutil.copyfile(w/'plate.3mf',D/(label+'-K1.3mf'))
    print('Slicing the embedded build',flush=True)
    try:file=run_embedded(exe,w)
    finally:
        if (w/'job.log').is_file():shutil.copyfile(w/'job.log',D/'checks/native.log')
    print('exported',file.stat().st_size,flush=True)
    with file.open('r',encoding='utf8',errors='replace')as r:
        head=r.read(1300);print(head[:650])
        r.seek(file.stat().st_size-160000)
        tail=r.read()
    keys='wall_loops top_shell_layers bottom_shell_layers sparse_infill_density layer_height enable_support independent_support_layer_height outer_wall_speed brim_width support_object_xy_distance'.split()
    actual=dict(re.findall(r'^; (\w+) = ([^\r\n]+)',tail,re.M))
    print({n:actual[n]for n in keys})
    for n in keys: assert float(c[n].rstrip('%'))==float(actual[n].rstrip('%')),(n,c[n],actual[n])
    report={'status':'hold','scope':'File validation only. Firmware macros and physical print not tested.'}
    check_k1.check(file,[],report,w/'first.svg')
    assert sha(file)==report['sha256'] and abs(report['layers']*.2-max(i['height']for i in bed['items']))<=.201
    print('Passed file validation',report,flush=True)
    shutil.copyfile(w/'first.svg',D/'checks/first.svg')
    report.update(status='file_checks_passed',model_3mf=sha(D/(label+'-K1.3mf')),process=sha(w/'process.json'),slicer=head.splitlines()[1].split(' on ')[0],settings={n:actual[n]for n in keys})
    store(D/'checks/verified.json',report)
    shutil.copyfile(file,target)
    assert sha(target)==report['sha256']
if __name__=='__main__':run()
