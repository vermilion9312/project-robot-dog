from pathlib import Path
from playwright.sync_api import sync_playwright
import os
d=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
 ss=sorted((Path(os.getenv('LOCALAPPDATA'))/'ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe'))
 l={'executable_path':str(ss[-1])} if ss else {'channel':'msedge'}
 browser=p.chromium.launch(**l,headless=True,args=['--disable-gpu','--disable-background-networking'])
 for w,h in [(1280,930),(390,860)]:
    page=browser.new_page(offline=True,viewport={'width':w,'height':h},is_mobile=w<600,has_touch=w<600)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((d/'START.html').as_uri(),wait_until='load')
    page.screenshot(path=d/'views'/('START-'+str(w)+'.png'))
    assert page.locator('details').count()==6
    for i in range(6):page.locator('summary').nth(i).click()
    print(w, page.evaluate('document.documentElement.scrollWidth'),errors)
    assert page.evaluate('document.documentElement.scrollWidth')<=w and not errors
    assert page.locator('details[open]').count()==6
    for f in page.locator('a').evaluate_all('els=>els.map(a=>a.getAttribute("href"))'):
        assert (d/f).exists() or f=='README.md',f
    page.close()
 browser.close()