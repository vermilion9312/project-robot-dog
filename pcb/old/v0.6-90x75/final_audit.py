import json,hashlib,sys,re,zipfile
from collections import defaultdict
from itertools import chain
from pathlib import Path
from html.parser import HTMLParser
ROOT=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text(encoding='utf8'))
m=read(ROOT/'main-manifest.json');lib=read(ROOT/'main-library.json');n=read(ROOT/'exports/native-netlist.json')
native={v['props']['Designator']:v for v in n['components'].values()}
report=read(ROOT/'exports/connectivity-audit.json')
pcb=ROOT/'RobotDog_Main/pcb/PCB1.epcb2'
previous=ROOT/'old/v0.5-Molex'
protected=read(previous/'native-source-sha256.json')

def check_layout():
    """Check the saved PCB before publishing a placement-only v0.6 project."""
    # EasyEDA stores library documents before the PCB. Only the PCB's last
    # record for each object counts, and an empty record deletes that object.
    objects=defaultdict(dict)
    in_board=False
    for line in pcb.read_text(encoding='utf-8-sig').splitlines():
        if not line.strip():continue
        header,data=line.split('||',1)
        header=json.loads(header)
        kind=header['type']
        data=data.removesuffix('|')
        if kind=='DOCHEAD':
            in_board=json.loads(data)['docType']=='PCB'
            continue
        if not in_board:continue
        key=header.get('id')
        if data:objects[kind][key]=json.loads(data)
        else:objects[kind].pop(key,None)

    stack=sorted(objects['LAYER_PHYS'].items(),key=lambda item:item[1]['zIndex'])
    layers={v['layerId']:v for v in objects['LAYER'].values()}
    physical=[json.loads(key)[1] for key,_ in stack]
    copper=[k for k in physical if layers[k]['layerType'] in ('TOP','BOTTOM','SIGNAL','PLANE')]
    if copper!=[1,15,16,2] or not all(layers[k]['use'] for k in copper):
        raise SystemExit(f'PCB v0.6의 동박층 순서를 확인하세요. 현재 값은 {copper}입니다.')
    if any(objects[k] for k in ('VIA','POUR','POURED')) or any(
            v.get('layerId') in copper for kind in ('LINE','ARC','POLY','FILL')
            for v in objects[kind].values()):
        raise SystemExit('배선 또는 구리면이 있습니다. 미배선 검토본으로 내보낼 수 없습니다.')
    if not any(v['layerId'] in (3,4) and v['text'].strip() for v in objects['STRING'].values()):
        raise SystemExit('PCB 실크 문구를 확인하세요.')

    attrs=defaultdict(dict)
    for a in objects['ATTR'].values():
        attrs[a['parentId']][a['key']]=a['value']
    refs={k:attrs[k].get('Designator') for k in objects['COMPONENT']}
    if len(refs)!=68 or set(refs.values())!=set(native):
        raise SystemExit('PCB 부품 68개의 참조 번호를 회로도와 대조하세요.')
    j11=next(key for key,ref in refs.items() if ref=='J11')
    if attrs[j11].get('Footprint')!=lib['C5563894']['footprintUuid']:
        raise SystemExit('J11에 STDC14 풋프린트가 필요합니다.')
    expected={(ref,num):pin['net'] or '' for ref,c in native.items() for num,pin in c['pinInfoMap'].items()}
    pads={}
    for key,v in objects['PAD_NET'].items():
        _,component,num,_=json.loads(key)
        pads[refs[component],num]=v['padNet'] or ''
    if len(objects['PAD_NET'])!=296 or pads!=expected:
        raise SystemExit('PCB 패드와 회로도 핀의 넷 배정이 다릅니다. NC 핀도 확인하세요.')

    for path in chain((ROOT/'exports').rglob('*'),(ROOT/'RobotDog_Main').rglob('*')):
        if not path.is_file():continue
        name=path.name.lower()
        if ('gerber' in name or 'pick-place' in name or name in ('smt-bom.csv','tht-bom.csv')
                or path.suffix.lower() in ('.ipc','.drl','.gbr','.gtl','.gbl','.gko')):
            raise SystemExit(f'이전 제조 파일을 old/ 아래로 옮기세요. {path.relative_to(ROOT)}')
    return dict(revision='0.6',copper_layers=copper,components=len(refs),pads=len(pads),
                routing='unrouted',fabrication_ready=False,sha256=hashlib.sha256(pcb.read_bytes()).hexdigest())

if (report['failures'] or report['unnamed_nets'] or report['erc_counts'] or not report['bom_matches']
        or read(ROOT/'exports/native-erc.json') != [] or report['pins'] != report['planned_pins']
        or report['pins'] != sum(len(c['pinInfoMap']) for c in native.values())):
    raise SystemExit("Fix the native ERC, BOM or pin audit before packaging. Run audit_main.py after export.")
layout=check_layout()
if '--check-layout-only' in sys.argv:
    print('PCB v0.6의 4층 구성과 미배선 상태, 부품 68개와 패드 296개의 넷 배정을 확인했습니다.')
    raise SystemExit(0)
project={p.relative_to(ROOT).as_posix():p for p in (ROOT/'RobotDog_Main').rglob('*') if p.is_file()}
with zipfile.ZipFile(ROOT/'RobotDog_Main_EasyEDA_Pro.zip') as z:
    if sorted(z.namelist())!=sorted(project) or any(z.read(k)!=p.read_bytes() for k,p in project.items()):
        raise SystemExit('EasyEDA 원본과 ZIP이 다릅니다. build_review.py로 다시 생성하세요.')
for variant in ['expected','actual']:
    components=[];nets=defaultdict(list)
    for c in m['components']:
        p=lib[c['code']]['otherProperty'] if variant=='expected' else native[c['ref']]['props']
        components.append(dict(ref=c['ref'],value=p['Manufacturer Part'],footprint=p['Supplier Footprint'],device=p['Supplier Part']))
        pins=c['nets'] if variant=='expected' else {k:v['net'] for k,v in native[c['ref']]['pinInfoMap'].items()}
        for pin,net in pins.items():
            if net:nets[net].append(dict(ref=c['ref'],pin=pin))
    obj=dict(schema='schematic-connectivity-v1',components=components,nets=[dict(name=k,pins=sorted(v,key=lambda a:(a['ref'],a['pin']))) for k,v in sorted(nets.items())])
    (ROOT/'exports'/f'{variant}-connectivity.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
expected=ROOT/'exports/expected-connectivity.json'
actual=ROOT/'exports/actual-connectivity.json'
if read(expected)!=read(actual):
    raise SystemExit('The native netlist does not match the component and connection manifest.')
result=dict(status='PASS',tool='final_audit.py',
            output=f"Canonical component and net records match exactly ({report['connected_pins']} connected pins).")
(ROOT/'exports/connectivity-comparison.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
print(result['output'])
class Links(HTMLParser):
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        for k in ['href','src']:
            s=a.get(k,'')
            if s and not s.startswith(('https:','#')):assert (ROOT/s).exists(),s
text=(ROOT/'main-board.html').read_text(encoding='utf8');Links().feed(text)
if '미배선' not in text or '4층 PCB' not in text:
    raise SystemExit('build_review.py로 최신 미배선 상태가 표시된 검토 페이지를 생성하세요.')
script=re.search(r'<script>(.*?)</script>',text,re.S)[1]
(ROOT/'automation').mkdir(exist_ok=True)
(ROOT/'automation/review-script.js').write_text(script,encoding='utf8')
unchanged=['RobotDog_Main/panel/Panel1.epan2','RobotDog_Main/sch/Main/Main.ecfg']
for path in unchanged:
    if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=protected[path]:
        raise SystemExit(f'Unexpected change in protected file {path}.')
# Independently constrain the actual v0.5 -> v0.6 delta, including NC positions.
import csv
def hookup(file):
    with file.open(encoding='utf-8-sig', newline='') as f:
        return {(r['reference'],int(r['pin'])):r['net'] for r in csv.DictReader(f)}
before=hookup(previous/'main-pin-net.csv')
target={k:v for k,v in before.items() if k[0]!='J11'}
for pin,net in [(12,'USART2_TX'),(13,'USART2_RX'),(14,'CURRENT_ADC'),(39,'SWO')]:
    target['U1',pin]=net
for pin,net in enumerate(['','','MAIN_3V3','SWDIO','GND','SWCLK','GND','SWO','','','','NRST','USART2_RX','USART2_TX'],1):
    target['J11',pin]=net
if target!=hookup(ROOT/'exports/main-pin-net.csv'):
    raise SystemExit('Pin changes outside the approved J11 / U1 mapping.')
if read(previous/'native-erc.json')!=[]:
    raise SystemExit('Check the baseline ERC.')
other_parts=lambda obj:{c['ref']:c for c in obj['components'] if c['ref']!='J11'}
if other_parts(read(previous/'actual-connectivity.json'))!=other_parts(read(actual)):
    raise SystemExit('Unexpected BOM change outside J11.')
# Exporting images checks their presence only. A visual PASS is recorded after review.
visual_status='PASS' if '--visual-reviewed' in sys.argv else 'REVIEW_REQUIRED'
sheets=[]
for i, pg in enumerate(m['pages'], 1):
    images=[img for img in (ROOT/'exports/pages').glob(f"*{pg['name']}*.png") if img.name in text]
    pdf=ROOT/'exports/pdf-check'/f'sheet-{i}.png'
    if len(images)!=1 or not pdf.is_file():
        raise SystemExit(f"Missing or ambiguous rendered sheet {pg['name']}")
    sheets.append(dict(name=pg['name'],full_page_render=f'pcb/exports/pages/{images[0].name}',
                       pdf_render=f'pcb/exports/pdf-check/{pdf.name}',status=visual_status))
crops=[dict(region=p.stem,render='pcb/exports/dense-crops/'+p.name,status=visual_status)
       for p in sorted((ROOT/'exports/dense-crops').glob('*.png'))]
if not crops:
    raise SystemExit('Run build_review.py to generate schematic detail images.')
audit=dict(
    schema='schematic-visual-audit-v1', status=visual_status,
    source_type='Native EasyEDA Pro schematic v0.6, STDC14 with SWO and USART2, PA4 current sense',
    adapter='EasyEDA Pro CLI and eprj3. Native JLCEDA netlist normalized to schematic-connectivity-v1.',
    authoritative_sources=['pcb/RobotDog_Main/RobotDog_Main.eprj3','pcb/RobotDog_Main/sch/Main/*.esch2'],
    baseline_connectivity='pcb/old/v0.5-Molex/actual-connectivity.json',
    expected_connectivity='pcb/exports/expected-connectivity.json',
    approved_changes='J11 and MCU pins 12, 13, 14 and 39 only. All other pin assignments and parts match v0.5.',
    final_connectivity='pcb/exports/actual-connectivity.json', connectivity_result=result['status'],
    erc_or_lint=dict(before='v0.5 native strict ERC passed with zero issues.',after=f"Native strict ERC passed with zero issues. Verified {report['component_count']} components, "
                           f"{report['named_nets']} nets and all {report['pins']} pins."),
    protected_artifacts_unchanged=True,
    protected_artifacts_evidence=dict(hashes={path:protected[path] for path in unchanged},
        evidence='패널과 회로도 설정 파일의 해시가 v0.5 보관본과 일치합니다.'),
    pcb_layout=layout,
    sheets=sheets, dense_crops=crops,
    remaining_limitations=['4층 PCB의 부품 배치와 실크 작업을 마쳤습니다. 미배선 상태이며 제조 파일은 없습니다. 배선 후 DRC와 제조 검토가 필요합니다.',
        'Confirm harness fit, pin 1 and enclosure clearance on the assembled board.',
        'Measure ADC settling, 3.3 V servo input recognition, HSE load capacitance and LDO temperature.'],
    final_snapshot='pcb/main-board.html')
(ROOT/'exports/schematic-visual-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf8',newline='\n')
(ROOT/'.pcba-workflow').mkdir(exist_ok=True)
(ROOT/'.pcba-workflow/schematic-visual-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf8',newline='\n')
hashes={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'RobotDog_Main').rglob('*') if p.is_file()}
(ROOT/'exports/native-source-sha256.json').write_text(json.dumps(hashes,indent=2),encoding='utf8',newline='\n')
print('HTML local links verified; visual audit saved; native source hashes saved.')
