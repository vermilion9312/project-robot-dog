"""Offline only. Stock K1 Max 0.4 mm, Hyper PLA and High Temp Plate."""
from platecore import *
import check_k1
exe,=Path(os.environ['ProgramFiles']).glob('Creality/Creality Print 7*/CrealityPrint.exe')
plates=read(ROOT/'checks/parts.json')['plates']
def make(pid):
    p=plates[pid]
    assert sha(ROOT/p['file'])==p['sha256']
    scene=tm.load_scene(ROOT/p['file'])
    mesh=scene.to_geometry()
    assert mesh.is_volume and mesh.body_count==len(p['items']) and abs(mesh.volume-p['volume_mm3'])<.02
    with tempfile.TemporaryDirectory(prefix='G_FR_') as td:
        w=Path(td)
        f,cfg=profiles(exe,w,p,p['preset'],p['support'])
        label='MG125-G-'+pid
        cfg.update(name=label,print_settings_id=label)
        if pid in ('FR01','FR02','FR03','FR04'):cfg.update(independent_support_layer_height='0',tree_support_adaptive_layer_height='0')
        if pid in ('FR01','FR04'):cfg.update(brim_type='outer_only',brim_width='4',brim_object_gap='0.15')
        if pid=='FR01':
            cfg.update(outer_wall_speed='40',inner_wall_speed='75',outer_wall_acceleration='1200',
                bridge_no_support='1',max_bridge_length='6',minimum_support_area='12',support_object_xy_distance='0.55',
                support_top_z_distance='0.2',support_interface_spacing='0.32',support_interface_speed='55')
        if pid in ('FR01','FR02','FR04'):cfg.update(support_speed='85')
        store(w/'process.json',cfg)
        store(ROOT/'profiles'/(label+'.json'),cfg)
        mesh.export(w/'plate.stl')
        print('slicing',pid,flush=True)
        job=run_cli(exe,w)
        print('finished CLI',job.stat().st_size,flush=True)
        if pid!='FR06':
            with job.open('r',encoding='utf8',errors='replace') as f0:
                lines=f0.read(65536)
            print([z for z in lines.splitlines()if 'max_z_height' in z or 'total layer number' in z],flush=True)
        audit=estimate(w,job,p,mesh,f,cfg)
        audit.update(plate=p['sha256'],process=sha(w/'process.json'),printer=sha(w/'printer.json'),material=sha(w/'material.json'))
        store(ROOT/'slices'/(pid+'.json'),audit)
        print(pid,audit['filament_g'],audit['net_g'],audit['layers'],audit['estimated_time'],flush=True)
        if pid=='FR06':
            assert p['kind']=='tpu'
            return
        assert f['name']==tool.FILAMENT
        first=w/'first.svg'
        report={'status':'hold','scope':'File checks. Printer macros, physical fit and machine are untested.'}
        try:
            check_k1.check(job,[],report,first)
            assert audit['gcode_sha256']==report['sha256'] and audit['layers']==report['layers']
            report['status']='file_checks_passed'
        except Exception as ex:
            report['reason']=str(ex)
            store(ROOT/'checks'/(pid+'.json'),report)
            raise
        store(ROOT/'checks'/(pid+'.json'),report)
        shutil.copyfile(first,ROOT/'checks'/(pid+'-first.svg'))
        dest=ROOT/'Gcode'/(pid+'_G_K1Max_04_HyperPLA_HT.gcode')
        shutil.copyfile(job,dest)
        assert sha(dest)==report['sha256']
        print(pid,'PASS',flush=True)
if __name__=='__main__':
    failed=[]
    for k in sys.argv[1:] or plates:
        try:make(k)
        except Exception:
            import traceback
            traceback.print_exc()
            failed.append(k)
        gc.collect()
    if failed:raise ValueError(failed)
