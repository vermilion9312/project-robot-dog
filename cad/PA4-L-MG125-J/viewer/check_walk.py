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
    assert p.locator('#title').inner_text()=='Level Walk · 수평 직진'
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
          const select=el('routine'),sample=select.cloneNode(false);
          sample.append(select.selectedOptions[0].cloneNode(true));
          sample.style.cssText="position:absolute;visibility:hidden;width:auto";
          select.after(sample);
          const clipped=select.offsetWidth<sample.offsetWidth;
          sample.remove();
          const badge=el('motionLoad').getBoundingClientRect(),camera=el('camera').getBoundingClientRect();
          const fits=n=>n.scrollWidth<=n.clientWidth+1;
          return [document.documentElement,el('gaitPane'),gait,b,el('motionLoad')].every(fits)
            && !clipped && (badge.right<=camera.left || badge.top>=camera.bottom)
            && b.dataset.gait==='levelWalk' && b.getBoundingClientRect().right<=innerWidth
            && el('title').getBoundingClientRect().right<=camera.left
        }""")
        assert good,('walk controls overflow',width)
        sizes.append(width)
    # Compare the same time in the two walks, even when their footfall times differ.
    prefix='Mobile' if mobile else ''
    snapshot={}
    for key,shot in [('levelWalk','LevelWalk'),('walk','Walk')]:
        if key=='walk':click('[data-gait=walk]')
        gait(key)
        p.evaluate("""()=>{const q=document.getElementById('phaseSeek');q.value=30;q.dispatchEvent(new Event('input'))}""")
        assert p.locator('#clock').inner_text()=='1.25 s'
        assert abs(float(p.locator('#live').get_attribute('data-distance'))-16.25)<1.e-6
        assert p.locator('#phaseRows [data-leg=FR][data-planted=false]').count()==1
        assert p.locator('#walkAttitude').is_visible()
        assert p.locator('#walkLateral').is_visible()
        snapshot[key]=pose=p.locator('#walkAttitude').evaluate("e=>Object.fromEntries(Object.entries(e.dataset).map(([k,v])=>[k,+v]))")
        if key=='levelWalk':
            assert max(abs(pose[k]) for k in ('roll','pitch','yaw','lateral'))<1.e-6 and abs(pose['height']-168)<1.e-6
            assert p.locator('#walkLateral').inner_text()=='좌우 0.0 mm'
        else:
            assert pose['roll']<-5 and pose['pitch']>1 and pose['height']<167 and pose['lateral']>16.9
            assert p.locator('#walkLateral').inner_text()=='좌우 +17.0 mm'
        p.wait_for_timeout(400)
        p.screenshot(path=V/(prefix+shot+'.png'))
    # The gait buttons keep the running state. Cross the seam at 52 mm.
    click('#play')
    click('[data-gait=levelWalk]')
    gait('levelWalk')
    p.wait_for_function("""()=>{
        const el=id=>document.getElementById(id);
        if(Number(el('live').dataset.distance)<=52||!el('play').textContent.includes('일시'))return false;
        el('play').click();
        return true
    }""")
    assert p.locator('#walkLateral').inner_text()=='좌우 0.0 mm'
    distance=float(p.locator('#live').get_attribute('data-distance'))
    assert distance>52 and int(p.locator('#live').get_attribute('data-laps'))>0
    click('#openBalance')
    assert p.locator('#balanceMotion').input_value()=='levelWalk'
    assert '수평 직진은 접지 전환 시' in p.locator('#loadSheet').inner_text()
    assert p.locator('[data-reactions=levelWalk]').count()==1
    click('#dismissAnalysis')
    p.locator('#face').select_option('happy')
    p.wait_for_selector('#face[data-expression=happy]')
    p.locator('#routine').select_option('walk')
    gait('walk')
    assert p.locator('#trace').get_attribute('aria-pressed')=='false'
    assert not errors,errors
    p.close()
    return dict(hashRoute='levelWalk',widths=sizes,at1_25s=snapshot,loopMm=distance,errors=errors)

with sync_playwright() as pl:
    shells=sorted((Path(os.getenv('LOCALAPPDATA','.'))/'ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe'))
    opts={'executable_path':str(shells[-1])} if shells else {'channel':'msedge'} if os.name=='nt' else {}
    b=pl.chromium.launch(**opts,headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--renderer-process-limit=1'])
    for w,h in [(1440,940),(390,850)]:
        result[str(w)]=check(b,w,h)
        print(w,result[str(w)],flush=True)
    b.close()
(V/'walk-direct.json').write_text(json.dumps(result,indent=2),'utf8')
