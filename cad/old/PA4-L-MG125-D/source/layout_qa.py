"""Local browser regression of the shoulder diagrams and revision tabs."""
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
        for k,dim in [(0,'458.0'),(1,'444.6'),(2,'432.6')]:
            p.locator('nav button').nth(k).click()
            assert p.locator("#extent").inner_text().startswith(dim)
            assert p.locator('#side rect').count()==7
            assert p.locator('#top text').count() >=14
        assert p.locator('#gap').inner_text().endswith('38.60 mm')
        assert '78.60' in p.locator('#side').text_content()
        for pos in (0,1):
            p.locator('#part').select_option(index=pos)
            for val in range(35,70,5):
                p.locator('#station').evaluate('(e,v)=>{e.value=v;e.dispatchEvent(new Event("input"))}',val)
                assert p.locator('#sliceView path').count()==2
                assert p.locator('#percent').inner_text()==str(val)+'%'
                assert ('+41%' if pos else '+43%') in p.locator('#gain').inner_text()
        p.locator('#part').select_option(index=0)
        p.locator('#station').evaluate('(e,v)=>{e.value=v;e.dispatchEvent(new Event("input"))}',45)
        for delta,count in [(0,0),(2,0),(2.2,1),(2.5,2),(3.2,3),(4,4),(2,0)]:
            p.locator('#delta').evaluate('(e,v)=>{e.value=v;e.dispatchEvent(new Event("input"))}',delta)
            assert p.locator('#stops').inner_text().count('한계 초과')==count
        extent=p.evaluate('document.documentElement.scrollWidth')
        assert extent<=width and not err,(extent,err)
        p.screenshot(path=str(root/'evidence'/f'layout-{width}.png'),full_page=True)
        sizes.append(dict(width=width,page_extent=extent,errors=err,revisions=3,cutViews=14,translationTests=7))
        p.close()
    b.close()
    (root/'evidence/layout-qa.json').write_text(json.dumps(sizes,indent=2))
    print(sizes)
