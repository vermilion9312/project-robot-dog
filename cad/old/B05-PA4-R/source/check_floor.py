"""Reopen the exact edited floor history from final assembly, including original ids and targets."""
from history import *
p=D/'B05-PA4-L.sc'
before=design(OUT/'assembly-draft.sc');after=design(p)
diff=[x['id'] for x,y in zip(before['features'],after['features'],strict=True) if x!=y]
assert diff==[3562,3566]
assert all(before[k]==after[k] for k in after if k!='features')
for x,y in zip(before['features'],after['features']):
    if x['id'] in diff:
        assert [a for a in x if x[a]!=y[a]]==['sketch']
        for a,b in zip(x['sketch']['points'],y['sketch']['points']):
            assert abs(a['pos'][0]-b['pos'][0]-(0 if a['id']=='origin' else 8))<1e-7 and a['pos'][1]==b['pos'][1]
sample=design(D/'rearFix.sc')
sample['features']=[q for q in after['features'] if 3491<=q['id']<=3567]
assert sample['features'][1]['name']=='F02_Rear'
sample['params']=after['params'];sample['next_id']=after['next_id']
part=OUT/'assembly-rear.sc'
with ZipFile(part,'w',compression=ZIP_DEFLATED) as z:
    z.writestr('document.json',json.dumps(sample,ensure_ascii=False,separators=(',',':')))
    z.writestr('container.json','{"format":"solidcraft-container/1"}')
doc=sc([dict(command='document.inspect',params={'measure':True})],'--in',part)[0]
assert not [f for f in doc['timeline'] if f.get('warning') or f.get('error')]
base=read('evidence/subRear.json')
assert len(doc['bodies'])==len(base)==11 and all(b['closed'] for b in doc['bodies'])
err=max(abs(base[b['name']]['volume']-b['volume_mm3']) for b in doc['bodies'])
assert err<.001
report=dict(changed_feature_ids=diff,other_elements_identical=True,reopened_rear_features=len(sample['features']),bodies=11,closed=True,max_volume_error_mm3=err,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
print(report);dump('evidence/assembly-recheck.json',report)
