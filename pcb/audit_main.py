import json
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text(encoding='utf8'))
m=read(ROOT/'main-manifest.json');native=read(ROOT/'exports'/'native-netlist.json')
library=read(ROOT/'main-library.json');geometry=read(ROOT/'symbol-geometry.json')
parts={c['props']['Designator']:c for c in native['components'].values()}
expected={};actual={};fail=[];unnamed=[]
for ref, count in Counter(c['props']['Designator'] for c in native['components'].values()).items():
    if count!=1:fail.append([ref,'DUPLICATE_COMPONENT',count])
for ref in sorted(set(parts)-{c['ref'] for c in m['components']}):
    fail.append([ref,'UNEXPECTED_COMPONENT'])
for c in m['components']:
    ref=c['ref'];v=parts.get(ref)
    dev=library[c['code']]
    pins={str(p['pinNumber']) for p in geometry[c['code']]['pins']}
    for n in pins:expected[ref,n]=c['nets'].get(n,'')
    for n in sorted(set(c['nets'])-pins):fail.append([ref,'UNKNOWN_CONTRACT_PIN',n])
    if not v:fail.append([ref,'MISSING_COMPONENT']);continue
    for key in ['Footprint','Device','Symbol']:
        if not v['props'].get(key):fail.append([ref,'MISSING_BINDING',key])
    for key in ['Manufacturer','Manufacturer Part','Supplier Footprint','Supplier Part']:
        want=dev['otherProperty'][key]
        if v['props'].get(key)!=want:fail.append([ref,'PART_PROPERTY',key,v['props'].get(key),want])
    if not dev['libraryUuid'] and v['props'].get('FootprintName')!=dev['footprint']['name']:
        fail.append([ref,'FOOTPRINT_NAME',v['props'].get('FootprintName'),dev['footprint']['name']])
    # Include NC positions. An omitted J9.6 or obsolete mechanical tab must fail.
    for n in sorted(pins-set(v['pinInfoMap'])):fail.append([ref,'MISSING_PIN',n])
    for n in sorted(set(v['pinInfoMap'])-pins):fail.append([ref,'UNEXPECTED_PIN',n])
    for n,p in v['pinInfoMap'].items():
        key=(ref,n);want=expected.get(key,'');got=p['net'];actual[key]=got
        if got!=want:
            (unnamed if got.startswith('$') else fail).append([ref,n,want,got])
eg=defaultdict(list);ag=defaultdict(list)
for k,v in expected.items():
    if v:eg[v].append(k)
for k,v in actual.items():
    if v:ag[v].append(k)
for net,pins in eg.items():
    names={actual.get(p,'') for p in pins}
    if len(names)!=1:fail.append(['SPLIT_NET',net,sorted(names)])
for net,pins in ag.items():
    wants={expected.get(p,'') for p in pins}
    if len(wants)!=1:fail.append(['SHORT_NET',net,sorted(wants)])
requested=Counter(c['code'] for c in m['components'])
codes=Counter(c['props'].get('Supplier Part','') for c in native['components'].values())
report=dict(component_count=len(parts),planned_components=len(m['components']),unique_parts=len(codes),named_nets=len(eg),pins=len(actual),failures=fail,unnamed_nets=unnamed,bom_matches=codes==requested,bom_delta=dict(codes-requested),erc_counts=dict(Counter(v['type']+':'+v['rule'] for v in read(ROOT/'exports'/'native-erc.json'))))
report.update(planned_pins=len(expected),connected_pins=sum(bool(net) for net in actual.values()),bom_missing=dict(requested-codes))
(ROOT/'exports'/'connectivity-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(report,ensure_ascii=True,indent=2))
