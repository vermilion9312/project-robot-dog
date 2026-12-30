"""Local browser regression of the inboard calculator and revision tabs."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]
with sync_playwright() as w:
    b=w.chromium.launch(channel="msedge",headless=True,args=['--disable-gpu','--disable-background-networking'])
    sizes=[]
    for width,height in [(1420,972),(390,860)]:
        p=b.new_page(viewport={'width':width,'height':height})
        err=[];p.on('pageerror',lambda e:err.append(str(e)))
        p.goto((root/'Layout.html').as_uri())
        assert not err,err
        for k,dim in [(0,'458.0'),(1,'468.6'),(2,'444.6')]:
            p.locator('nav button').nth(k).click()
            assert p.locator("#extent").inner_text().startswith(dim)
            assert p.locator("#travelBox").is_visible()==(k==2)
        assert p.locator('#stops td').count()==16
        for val,count in [(0,0),(2,0),(2.2,1),(2.5,2),(3.2,3),(4,4)]:
            p.locator('#delta').evaluate('(e,v)=>{e.value=v;e.dispatchEvent(new Event("input"))}',val)
            assert p.locator('#stops').inner_text().count('한계 초과')==count
        p.locator('#delta').evaluate('(e)=>{e.value=2;e.dispatchEvent(new Event("input"))}')
        assert '4.96' in p.locator('#inside').inner_text()
        extent=p.evaluate('document.documentElement.scrollWidth')
        assert extent<=width and not err,(extent,err)
        p.screenshot(path=str(root/'evidence'/f'layout-{width}.png'),full_page=True)
        sizes.append(dict(width=width,page_extent=extent,errors=err,checked=6))
        p.close()
    b.close()
    (root/'evidence/layout-qa.json').write_text(json.dumps(sizes,indent=2))
    print(sizes)
