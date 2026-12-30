"""Check opening assembly directly from file:/// and navigating back from taps."""
import json,os,sys,hashlib
from playwright.sync_api import sync_playwright
from verify_assembly import V,E,verify_assembly
doc=V.parent/'Robot.html'
with doc.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
out={'sha256':digest}
errors=[]
with sync_playwright() as pl:
    from pathlib import Path
    exe=sorted((Path(os.getenv('LOCALAPPDATA','.'))/'ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe'))[-1]
    use_gl='--gl' in sys.argv
    args=['--enable-unsafe-swiftshader'] if use_gl else ['--disable-webgl','--disable-gpu']
    b=pl.chromium.launch(executable_path=str(exe),headless=True,args=args+['--disable-background-networking','--renderer-process-limit=1'])
    for w,h in [(1440,940),(390,850)]:
        p=b.new_page(viewport={'width':w,'height':h},is_mobile=w<600,has_touch=w<600,offline=True,locale='ko-KR')
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('console',lambda e:print(e.text[:400]) if e.type=='error' else None)
        p.goto(doc.as_uri()+'#assembly')
        p.wait_for_function("document.getElementById('loading').hidden",timeout=90000)
        assert p.locator('#assemblyPanel').is_visible() and p.locator('#assemblyPanel').get_attribute('data-stage')=='1'
        mobile=w<600
        prefix='Mobile' if mobile else ''
        if '--full' in sys.argv:result=verify_assembly(p,prefix)
        else:
            p.wait_for_timeout(320)
            p.screenshot(path=V/(prefix+'Direct.png'))
            result={'first':p.locator('#assemblyTitle').text_content()}
        click='tap' if mobile else 'click'
        getattr(p.locator('#stepTaps'),click)()
        p.wait_for_selector('#tapGuide')
        p.wait_for_selector('#tapSpec')
        if (V.parent/'Taps.html').exists():
            with p.expect_popup() as win:getattr(p.locator('#tapGuide'),click)()
            dest=win.value
            dest.wait_for_load_state('load')
            assert dest.url.endswith('/Taps.html') and dest.locator('body').inner_text().strip()
            result['guide']=dest.title()
            dest.close()
        getattr(p.locator('#tapBack'),click)()
        p.wait_for_selector('#assemblyList')
        assert not errors,errors
        p.close()
        print(w,result,flush=True)
        out[str(w)]=result
    b.close()
out['webgl']=use_gl
(V/'assembly-direct.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8')
