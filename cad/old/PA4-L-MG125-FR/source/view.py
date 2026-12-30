"""Offline SolidCraft leg review. python -B source/view.py [--still] [--check].
The deliverable only needs Robot.html. No network or development server is used.
"""
from __future__ import annotations
import argparse, json, sys, os, re
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
VIS = ROOT / "viewer"
sys.path.insert(0, str(VIS))
from pack import decode, pack

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def build(src, dst, preview=False):
    meta=load(src/"meta.json")
    if isinstance(meta,list):
        meta={m["id"]:m for m in meta}
    bodies=[dict(m,id=i,group=m.get('anim',m['group'])) for i,m in meta.items()]
    groups=sorted(set(p["group"] for p in bodies))
    for p in bodies:
        p.setdefault("name",p["id"])
        p.setdefault("color","#34363B")
        p.setdefault("explode",[0.,0.,0.])
        p.setdefault("category","solid")
        assert len(p['explode'])==3 and np.isfinite(p['explode']).all()
    motions={}
    if preview:
        # Smoke fixture only. This geometry never enters the packaged page.
        z=np.eye(4)[:3].tolist()
        frames=[{g:z for g in groups} for _ in range(4)]
        frames[1][groups[-1]]=[[1,0,0,0],[0,1,0,0],[0,0,1,4]]
        motions={name:{"seconds":4.,"frames":frames} for name in ("walk","crawl","sit")}
    elif (src/"motion.json").exists():
        motions=load(src/"motion.json")
    routes={}
    for name,m in motions.items():
        if name not in ('walk','crawl','sit','lift','back','wave','turn','stand'):
            continue
        samples=m['frames']
        if not samples: continue
        frames=[]
        for pose in samples:
            values=pose.get("poses",pose)
            out=[]
            for g in groups:
                if g=="Base" and g not in values:
                    out.append(np.eye(4)[:3].reshape(-1).tolist())
                    continue
                mat=np.array(values[g],dtype=float)
                if mat.shape==(4,4):mat=mat[:3]
                assert mat.size==12 and np.isfinite(mat).all(),(name,g)
                out.append(mat.reshape(-1).round(9).tolist())
            frames.append(out)
        assert float(m['seconds'])>0
        routes[name]=dict(seconds=float(m['seconds']),frames=frames)
    ratios=load(src/'ratios.json') if (src/'ratios.json').exists() else {}
    for k in "RHK":
        tooth=[re.search(r"(\d+)T",meta.get('G_'+k+suffix,{}).get('name','')) for suffix in ('Pinion','Sector')]
        if all(tooth):
            ratios[k]=round(int(tooth[1][1])/int(tooth[0][1]),3)
    model=dict(bodies=bodies,groups=groups,routes=routes,ratios=ratios)
    blob=pack(model, decode(src/"mesh.json"), geometry_only=True)
    html=(VIS/'template.html').read_text('utf8')
    for k,f in dict(CSS="style.css",LICENSE="vendor/LICENSE",THREE="vendor/three.min.js",LIGHTS="lighting.js",
                    CAD="cad-render.js",SOFTWARE="software.js",VIEW="app.js").items():
        html=html.replace('@'+k+'@',(VIS/f).read_text('utf8'))
    data=json.dumps(model,separators=(',',':'),allow_nan=False,ensure_ascii=False).replace('</','<\\/')
    html=html.replace('@DATA@',data).replace('@MESH@',blob)
    dst.write_text(html,'utf8')
    print(f'{dst.name}  {dst.stat().st_size/1e6:.2f} MB  {len(routes)} motion studies',flush=True)

def render(dst, still, check, out):
    from playwright.sync_api import sync_playwright
    errors=[]
    def page(width,height,suffix=""):
        p=browser.new_page(offline=True,viewport={'width':width,'height':height},locale="ko-KR",
                           is_mobile=width<600,has_touch=width<600)
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.set_default_timeout(40000)
        p.goto(dst.as_uri()+suffix,wait_until='load')
        p.wait_for_function("document.body.dataset.ready || document.body.dataset.fail")
        assert not errors and not p.evaluate("document.body.dataset.fail"),(errors,p.locator("#loading").inner_text())
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        print("renderer",p.evaluate("document.body.dataset.ready"),width,height,flush=True)
        return p
    with sync_playwright() as pl:
        shells=sorted((Path(os.getenv("LOCALAPPDATA","."))/"ms-playwright").glob("chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe"))
        launch={"executable_path":str(shells[-1])} if shells else {"channel":"msedge"} if os.name=="nt" else {}
        browser=pl.chromium.launch(**launch,headless=True,args=["--enable-unsafe-swiftshader","--disable-background-networking","--disable-component-update","--disable-sync","--disable-extensions","--disable-component-extensions-with-background-pages"])
        if still:
            p=page(1120,1120,"?photo")
            p.screenshot(path=out/'Front.png')
            p.close()
        if check:
            p=page(1260,820)
            p.screenshot(path=out/'Preview.png')
            for mode in ['drive','parts','all']:
                p.click('[data-mode="'+mode+'"]')
                if mode=='drive':
                    p.screenshot(path=out/'Drive.png')
            if p.locator('[data-route="walk"]').count():
                p.click('[data-route="walk"]')
                p.wait_for_function('Number(document.querySelector("#time").value)>0')
                p.click('#play')
                p.click('#reset')
                assert p.evaluate('Number(document.querySelector("#time").value)===0')
            p.close()
            p=page(390,844,"?software")
            p.screenshot(path=out/'Mobile.png')
            p.close()
        browser.close()
        assert not errors,errors

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--still',action='store_true')
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    dst=ROOT/'Robot.html'
    build(ROOT/'evidence',dst)
    if args.still or args.check:
        render(dst,args.still,args.check,VIS)
