"""Smoke-test the actual WebGL2 path of the final self-contained viewer."""
from pathlib import Path
import json, hashlib, os, sys
from playwright.sync_api import sync_playwright
V=Path(__file__).resolve().parent
D=V.parent
pagefile=D/'Robot.html'
w=int(sys.argv[1]) if len(sys.argv)>1 else 390
h=840 if w<600 else 740
expected=sum(len(json.loads((D/'evidence'/(unit+'-meta.json')).read_text('utf8')))*count for unit,count in [('frame',1),('leg',4)])
err=[]
samples={}
def capture(p,key):
    p.wait_for_function("key=>document.getElementById('annotations').dataset.underside===key",arg=key,timeout=25000)
    p.wait_for_timeout(270)
    assert p.locator('#belly-'+key).get_attribute('aria-pressed')=='true'
    details=p.evaluate("""()=>{
       const surface=document.querySelector('#mount canvas'),gl=surface.getContext('webgl2');
       return {solids:document.body.dataset.solids,mesh:surface.dataset.mesh,
        triangles:surface.dataset.triangles,renderer:gl?.getParameter(gl.VERSION),ok:!!gl&&!gl.isContextLost(),
        count:document.querySelector('#count').textContent,overflow:document.documentElement.scrollWidth>innerWidth}
    }""")
    print(key,details,flush=True)
    assert details['ok'] and int(details['solids'])==expected==954 and not details['overflow'] and 'H 대비' in details['count']
    samples[key]=details
    if key=='underbody':
        p.screenshot(path=V/f'J-WebGL-{w}.png')
        details['heads']=int(p.locator('#annotations').get_attribute('data-head-count'))
        assert details['heads']==32
        click='tap' if w<600 else 'click'
        getattr(p.locator('#deckCut'),click)(timeout=5000)
        assert not err,err
        p.wait_for_selector('#floorDialog[open]',timeout=5000)
        p.wait_for_function("document.getElementById('floorGraph').dataset.cuts==='5'",timeout=5000)
        section=p.evaluate("({...document.getElementById('floorGraph').dataset})")
        assert abs(float(section['recess'])-.85)<.002 and float(section['diameter'])==7.72
        assert abs(float(section['faceZ'])+28)<.002 and section['insert']=='FR_I_MountL2'
        details['section']=section
        p.screenshot(path=V/('MobileBellySection.png' if w<600 else 'BellySection.png'))
        getattr(p.locator('#floorClose'),click)()
with sync_playwright() as pl:
    shells=sorted((Path(os.getenv('LOCALAPPDATA','.'))/'ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe'))
    choose={"executable_path":str(shells[-1])} if shells else {"channel":"msedge"}
    flags=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-component-update','--disable-sync','--disable-extensions','--disable-dev-shm-usage','--renderer-process-limit=1']
    b=pl.chromium.launch(**choose,headless=True,args=flags)
    p=b.new_page(offline=True,viewport={'width':w,'height':h},locale='ko-KR',is_mobile=w<600,has_touch=w<600)
    p.on('pageerror',lambda e:err.append(str(e)))
    p.goto(pagefile.as_uri()+'#underbody',wait_until='load')
    for key in ('underbody','splice','motorMounts'):
        if key!='underbody':p.locator('#belly-'+key).click(timeout=12000)
        capture(p,key)
    assert not err,err
    b.close()
with pagefile.open('rb') as fp:sha=hashlib.file_digest(fp,'sha256').hexdigest()
(V/f'webgl-{w}.json').write_text(json.dumps(dict(width=w,height=h,samples=samples,errors=err,sha256=sha),ensure_ascii=False,indent=2),encoding='utf8')
