"""Local, offline smoke tests. Memory bound covers our own subprocess tree."""
from pathlib import Path
import sys,subprocess,time,ctypes,os
import psutil
base=Path(__file__).resolve().parents[1]
if __name__=='__main__' and '--child' not in sys.argv:
    a=(ctypes.c_uint64*8)();a[0]=64
    sub=psutil.Popen([sys.executable,'-B','-u',__file__,'--child'])
    peak=0
    while sub.poll() is None:
        try:
            tree=[sub,*sub.children(recursive=True)]
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(a))
            use=sum(p.memory_info().private for p in tree)/1e6
            peak=max(peak,use)
            if use>760 or a[4]<175e6:
                for p in reversed(tree):
                    try:p.terminate()
                    except psutil.NoSuchProcess:pass
                raise SystemExit('Insufficient free memory')
        except psutil.NoSuchProcess:pass
        time.sleep(.09)
    print('peak MB',round(peak));sys.exit(sub.returncode)
from playwright.sync_api import sync_playwright
with sync_playwright() as pl:
    exe=sorted((Path(os.environ['LOCALAPPDATA'])/'ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe'))[-1]
    b=pl.chromium.launch(executable_path=str(exe),args=['--enable-unsafe-swiftshader','--disable-background-networking','--renderer-process-limit=1'])
    p=b.new_page(viewport={'width':1280,'height':840},offline=True)
    errors=[]
    p.on('console',lambda e:print(e.text[:200]) if e.type=='error' else None)
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto((base/'Motor-Fit.html').as_uri())
    p.wait_for_function("document.body.dataset.stage==='0-0'",timeout=16000)
    out=base/'views'/'Motor-Fit.png'
    p.screenshot(path=out)
    for w,h in [(1280,840),(390,850)]:
        p.set_viewport_size(dict(width=w,height=h))
        for k in (0,1):
            p.locator('#hk' if k else '#r').click()
            for i in range(4 if k else 5):
                if i:p.locator('#next').click()
                names=p.locator('body').get_attribute('data-visible').split()
                assert ('P02_Cradle' in names)==bool(k)
                assert ('P03_Flank' in names)==(not k and i>=2)
                assert ('R_Horn' in names)==(not k and i==4)
                assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
                assert p.locator('#marks span').count()>=2
                if i==2 and not k:assert names==['P03_Flank']
                if i==3 and k:assert len([n for n in names if n.startswith('N_')])==8
        p.locator('#r').click()
        start=p.locator('#scene').bounding_box();x=start['x']+160;y=start['y']+150
        p.mouse.move(x,y);p.mouse.down();p.mouse.move(x+38,y+17,steps=2);p.mouse.up()
        assert p.locator('#marks span').count()==0
        p.locator('#reset').click()
        assert p.locator('#marks span').count()==3
        print(w,'nine stages + orbit/reset passed')
    assert not errors,errors
    b.close()
