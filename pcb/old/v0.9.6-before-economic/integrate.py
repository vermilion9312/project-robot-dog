"""Shared EasyEDA Pro project I/O. For v0.9 generation see direct_schematic.py."""
from pathlib import Path
import hashlib,time,json,csv
ROOT=Path(__file__).resolve().parent
OLD=ROOT/'old/v0.6-90x75'
OUT=ROOT/'exports/pcb'
MM=.0254
stamp=int(time.time()*1000)
def uid(name):
    return hashlib.sha256(('robotdog-J-'+name).encode()).hexdigest()[:16]
def dump(v):
    return json.dumps(v,ensure_ascii=False,separators=(',',':'))
def read(p):
    docs=[]
    for line in p.read_text(encoding='utf8').splitlines():
        if not line:continue
        h,d=line.split('||',1)
        h=json.loads(h)
        if h['type']=='DOCHEAD':docs.append([])
        docs[-1].append([h,json.loads(d.rstrip('|')) if d.rstrip('|') else None])
    return docs
def write(p,docs):
    lines=[]
    for doc in docs:
        for h,d in doc:lines.append(dump(h)+'||'+(dump(d) if d is not None else ''))
    p.write_bytes('|\n'.join(lines).encode())
def rec(kind,ident,d):
    return [dict(type=kind,id=ident),d]
def tick(doc):
    for i,(h,d) in enumerate(doc):h['ticket']=i+1
    return doc
def get(doc,kind,field=None,value=None):
    return next(d for h,d in doc if h['type']==kind and d and (not field or d.get(field)==value))
def attr(doc,key):return get(doc,'ATTR','key',key)
def docid(doc):return doc[0][1]['uuid']
def title(doc):return doc[1][1]['title']
def update(doc):
    doc[0][1].update(version=str(stamp),updateTime=stamp)
def collect(doc,kind):return [(h,d) for h,d in doc if h['type']==kind and d]
