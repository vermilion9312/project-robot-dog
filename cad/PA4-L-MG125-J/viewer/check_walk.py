"""Exercise both Walk variants in the finished viewer, offline, on desktop and touch."""
from pathlib import Path
import hashlib, json, os
from playwright.sync_api import sync_playwright

V=Path(__file__).resolve().parent
doc=V.parent/'Robot.html'
with doc.open('rb') as fp:
    result={'sha256':hashlib.file_digest(fp,'sha256').hexdigest()}

def check(browser,w,h):
    mobile=w<600
    p=browser.new_page(offline=True,viewport={'width':w,'height':h},is_mobile=mobile,has_touch=mobile,locale='ko-KR')
    p.set_default_timeout(60000)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto(doc.as_uri()+'#levelWalk')
    p.wait_for_function("document.getElementById('loading').hidden")
    p.wait_for_selector('#face[data-visible=true][data-expression=neutral]')
    assert p.locator('#title').inner_text()=='Level Walk · 수평 걷기'
    assert p.locator('#routine').input_value()=='levelWalk'
    assert p.locator('#repeat').get_attribute('aria-pressed')=='true'
    assert p.locator('#trace').get_attribute('aria-pressed')=='false'
    def click(key):
        button=p.locator(key)
        if mobile:button.tap()
        else:button.click()
    def gait(name):
        assert p.locator('body').get_attribute('data-motion')==name
        assert p.locator('#dynamics').get_attribute('data-mode')==name
        assert p.locator(f'[data-gait="{name}"]').get_attribute('aria-pressed')=='true'
        assert p.url.endswith('#'+name)
    gait('levelWalk')
    sizes=[]
    for width in ([320,360,w] if mobile else [921,1024,1150,w]):
        p.set_viewport_size({'width':width,'height':h})
        p.wait_for_timeout(160)
        good=p.evaluate("""()=>{
          const el=id=>document.getElementById(id);
          const gait=el('gaitKeys'),a=gait.querySelector('[data-gait=walk]'),b=a.nextElementSibling;
          const fits=n=>n.scrollWidth<=n.clientWidth+1;
          return [document.documentElement,el('gaitPane'),gait,b,el('motionLoad')].every(fits)
            && b.dataset.gait==='levelWalk' && b.getBoundingClientRect().right<=innerWidth
            && el('title').getBoundingClientRect().right<=el('camera').getBoundingClientRect().left
        }""")
        assert good,('walk controls overflow',width)
        sizes.append(width)
    # Both screenshots show the same phase, with the approaching front foot lifted.
    prefix='Mobile' if mobile else ''
    for key,shot in [('levelWalk','LevelWalk'),('walk','Walk')]:
        if key=='walk':click('[data-gait=walk]')
        gait(key)
        p.evaluate("""()=>{const q=document.getElementById('phaseSeek');q.value=36;q.dispatchEvent(new Event('input'))}""")
        assert p.locator('#clock').inner_text()=='1.50 s'
        assert abs(float(p.locator('#live').get_attribute('data-distance'))-19.5)<1.e-6
        assert p.locator('#walkAttitude').is_visible()
        p.wait_for_timeout(400)
        p.screenshot(path=V/(prefix+shot+'.png'))
    # The gait buttons keep the running state. Cross the seam at 52 mm.
    click('#play')
    click('[data-gait=levelWalk]')
    gait('levelWalk')
    p.wait_for_function("Number(document.getElementById('live').dataset.distance)>52")
    assert '일시' in p.locator('#play').inner_text()
    click('#play')
    distance=float(p.locator('#live').get_attribute('data-distance'))
    assert distance>52 and int(p.locator('#live').get_attribute('data-laps'))>0
    click('#openBalance')
    assert p.locator('#balanceMotion').input_value()=='levelWalk'
    assert p.locator('[data-reactions=levelWalk]').count()==1
    click('#dismissAnalysis')
    p.locator('#face').select_option('happy')
    p.wait_for_selector('#face[data-expression=happy]')
    p.locator('#routine').select_option('walk')
    gait('walk')
    assert p.locator('#trace').get_attribute('aria-pressed')=='false'
    assert not errors,errors
    p.close()
    return dict(hashRoute='levelWalk',widths=sizes,loopMm=distance,errors=errors)

with sync_playwright() as pl:
    shells=sorted((Path(os.getenv('LOCALAPPDATA','.'))/'ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe'))
    opts={'executable_path':str(shells[-1])} if shells else {'channel':'msedge'} if os.name=='nt' else {}
    b=pl.chromium.launch(**opts,headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--renderer-process-limit=1'])
    for w,h in [(1440,940),(390,850)]:
        result[str(w)]=check(b,w,h)
        print(w,result[str(w)],flush=True)
    b.close()
(V/'walk-direct.json').write_text(json.dumps(result,indent=2),'utf8')
