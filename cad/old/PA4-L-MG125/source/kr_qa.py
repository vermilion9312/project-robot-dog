"""Offline regression test for two real catalog pairs and every motion, using the same Chromium fixture as viewer/verify.py."""
from pathlib import Path
import os,sys,json,hashlib
from playwright.sync_api import sync_playwright
D=Path(__file__).resolve().parents[1]
V=D/'viewer'
dest=D/'Robot-KR.html'
out=D/'evidence/stock'
def verify():
 results={}
 with sync_playwright() as pl:
    shells=sorted((Path(os.getenv("LOCALAPPDATA","."))/"ms-playwright").glob("chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe"))
    launch={"executable_path":str(shells[-1])} if shells else {"channel":"msedge"} if os.name=="nt" else {}
    browser=pl.chromium.launch(**launch,headless=True,args=["--enable-unsafe-swiftshader","--disable-background-networking","--disable-component-update","--disable-sync","--disable-extensions"])
    for w,h in [(1440,940),(390,850)]:
        errors=[]
        p=browser.new_page(offline=True,viewport={'width':w,'height':h},locale='ko-KR',has_touch=w<600,is_mobile=w<600)
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(dest.as_uri())
        for vendor,dir in [('MISUMI',out),('KSSC',out/'KSSC-6676_KSSC-6678')]:
            if vendor=='KSSC':
                with p.expect_navigation():p.select_option('#krPick','KSSC')
            try:p.wait_for_function("document.querySelector('#loading').hidden",timeout=30000)
            except Exception:print(errors);raise
            p.wait_for_timeout(500)
            dataset=json.loads((dir/'loads.json').read_text('utf8'))
            key=vendor+str(w)
            live=p.evaluate("""()=>{let q=i=>document.getElementById(i);return [q('massEstimate').textContent,q('worstBalance').textContent,q('limitNote').textContent,q('krPick').value,document.documentElement.scrollWidth,document.body.dataset.motion]}""")
            print(key,live,errors,flush=True)
            assert live[3]==vendor and live[4]<=w and live[5]=='walk'
            assert f"{dataset['kg']:.3f}" in live[0]
            assert f"{dataset['modes']['walk']['edge']['gap']:.3f}" in live[1]
            assert not errors
            p.screenshot(path=out/(key+'.png'))
            if w==1440:
                p.evaluate("()=>{let b=document.getElementById('play');if(b.textContent.includes('일시'))b.click()}")
                for button in ['massDetails','openDetails','openCompare','openBalance']:
                    p.evaluate('id=>document.getElementById(id).click()',button)
                    assert p.locator('#loadSheet tr').count()>3
                    p.evaluate("()=>document.getElementById('dismissAnalysis').click()")
                a=p.evaluate("""()=>{
                  const el=id=>document.getElementById(id),r=el('routine'),e=el('dynamics'),res={};
                  for(const o of r.options){
                    r.value=o.value;r.dispatchEvent(new Event('change'));
                    if(!el('jumpWorst').disabled)el('jumpWorst').click();
                    res[o.value]=[e.dataset.mode,el('worstBalance').textContent,el('limitNote').textContent];
                  }return res
                }""")
                assert len(a)==28 and not errors,errors
                for m,t in a.items():
                    if dataset['modes'][m]['edge']:
                        assert f"{abs(dataset['modes'][m]['edge']['gap']):.3f}" in t[1],(m,t)
                if vendor=='MISUMI':assert '초과' in a['crawl'][2] and '초과' not in a['walk'][2]
                results[vendor]=a
                p.select_option('#routine','walk')
            results[key]=live
        p.close()
    browser.close()
 results['sha256']=hashlib.sha256(dest.read_bytes()).hexdigest()
 (out/'stock-qa.json').write_text(json.dumps(results,indent=1,ensure_ascii=False),'utf8')
if __name__=='__main__':verify()