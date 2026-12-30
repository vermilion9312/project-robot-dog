import json, zipfile
def make_project(exe,w,triplets,embed=True):
    res=['<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021"><metadata name="Application">Creality_Print V7.3.2</metadata><metadata name="BambuStudio:3mfVersion">1</metadata><resources>']
    meta=['<?xml version="1.0" encoding="UTF-8"?><config>']
    plate=['<plate><metadata key="plater_id" value="1"/><metadata key="plater_name" value="MG125 H - Front Right PLA"/><metadata key="locked" value="true"/>']
    build=['<build>']
    for j,(name,m,settings) in enumerate(triplets):
     i=2*j+1; k=i+1
     m=m.copy()
     ox,oy,oz=m.bounds.mean(axis=0)
     m.apply_translation([-ox,-oy,-oz])
     obj_opts=''.join(f'<metadata key="{k1}" value="{v1}"/>' for k1,v1 in settings.items())
     v=''.join('<vertex x="%.12g" y="%.12g" z="%.12g"/>'%tuple(pt) for pt in m.vertices)
     t=''.join('<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(pt) for pt in m.faces)
     res.append(f'<object id="{i}" type="model"><mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh></object><object id="{k}" type="model"><components><component objectid="{i}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/></components></object>')
     build.append(f'<item objectid="{k}" transform="1 0 0 0 1 0 0 0 1 {ox} {oy} {oz}" printable="1"/>')
     meta.append(f'<object id="{k}"><metadata key="name" value="{name}"/><metadata key="extruder" value="1"/>{obj_opts}<part id="{i}" subtype="normal_part"><metadata key="name" value="{name}"/><metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/><mesh_stat edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/></part></object>')
     plate.append(f'<model_instance><metadata key="object_id" value="{k}"/><metadata key="instance_id" value="0"/><metadata key="identify_id" value="{k}"/></model_instance>')
    res+=['</resources>']+build+['</build></model>']
    meta+=plate+['</plate></config>']
    f=json.loads((w/'material.json').read_bytes());cfg=json.loads((w/'process.json').read_bytes())
    with zipfile.ZipFile(w/'plate.3mf','w',zipfile.ZIP_DEFLATED,compresslevel=3)as a:
     a.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
     a.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
     a.writestr('3D/3dmodel.model','\n'.join(res))
     a.writestr('Metadata/model_settings.config','\n'.join(meta))
     if True:a.writestr('Metadata/creality.config','<config><metadata key="Company" value="Creality"/><metadata key="Application" value="Creality_Print"/><metadata key="AppVersion" value="7.3.2"/><metadata key="AppStage" value="Release"/><metadata key="FileVersion" value="1.0"/></config>')
     if True:
      fields=('machine','filament','process')
      p=json.loads((w/'printer.json').read_bytes())
      m=next(exe.parent.rglob('CrealityToleranceTest.3mf'))
      x={}
      with zipfile.ZipFile(m)as z:
       ref=json.loads(z.read('Metadata/project_settings.config'))
       for label,r in zip(fields,[p,f,cfg]):
        dest=label+'_settings_1.config'
        model=json.loads(z.read('Metadata/'+dest))
        val={}
        for key,v in r.items():
         if key in ('inherits','type','from','instantiation','is_custom_defined','compatible_printers','compatible_prints','setting_id'):continue
         if isinstance(ref.get(key,model.get(key)),list) and not isinstance(v,list):v=v.split(',') if key in ('printable_area','bed_exclude_area') else [v]
         val[key]=v
        val.update({'from':'project','version':'7.3.2'})
        val[{'machine':'printer_settings_id','process':'print_settings_id','filament':'filament_settings_id'}[label]]=val['name'] if label!='filament' else [val['name']]
        if label=='filament':val['filament_z_hop_types']=['Normal Lift']
        x.update(val)
        if embed:a.writestr('Metadata/'+dest,json.dumps(val))
      x.update(name='project_settings',filament_colour=['#151515'],curr_bed_type='High Temp Plate',filament_is_support=['0'])
      a.writestr('Metadata/project_settings.config',json.dumps(x))
