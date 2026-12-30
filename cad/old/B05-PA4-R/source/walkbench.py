from pathlib import Path
import json
d=Path(__file__).resolve().parents[1]
data=json.loads((d/'evidence/torque.json').read_text('utf8'))
r=data['paths']['walk']
frames=[]
for a,b in zip(r['frames'],r['rigid']):
    assert b['balanced'] and a['balanced']
    frames.append([a['sole_mm'],a['cg_mm'],b['forces_N'],b['torque_Nm'],b['support_margin_mm'],[i for i,k in enumerate(data['order']) if k in a['contacts']]])
file=(d/'viewer/bench.in.html').read_text('utf8')
for tag,v in [('ROWS',frames),('MASS',data['profiles']['base']['kg']),('PEAK',data['cycle']['allowance_10pct_Nm']),('LIMIT',data['stall_Nm']['6V']/2)]:
    file=file.replace('@@'+tag+'@@',json.dumps(v,separators=(',',':')))
(d/'WalkBench.html').write_text(file,encoding='utf8')

