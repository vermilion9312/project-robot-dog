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
        revs=json.loads((root/'evidence/compare.json').read_text('utf8'))
        diff=revs[-1]['reinforcement']
        assert p.locator('nav button[aria-pressed=true]').inner_text()=='MG125-G'
        assert p.locator('#increment').inner_text().endswith(f"+{diff['added_g']:.2f} g")
        assert p.locator('#floorView path').count()==2
        for tab,profiles in [('F',1),('G',2)]:
            p.locator('#toggleFloor').click()
            assert p.locator('nav button[aria-pressed=true]').inner_text()=='MG125-'+tab
            assert p.locator('#floorView path').count()==profiles
            assert p.locator('#sectionLabel').inner_text().startswith(tab+' ·')
            assert p.locator('#kept').inner_text().endswith('13.0 mm/s')
        for k,dim in [(0,'444.6'),(1,'432.6'),(2,'405.1'),(3,'405.1'),(4,'405.1')]:
            p.locator('nav button').nth(k).click()
            assert p.locator("#extent").inner_text().startswith(dim)
            assert p.locator('#side rect').count()==7
            for v in [-7,0,32]:
                p.locator('#hq').evaluate('(e,v)=>{e.value=v;e.dispatchEvent(new Event("input"))}',v)
                assert p.locator('#gearArt path').count()==4
                assert f'H {v*(3.6 if k>=2 else -3.6):.1f}°' in p.locator('#turnText').inner_text() or v==0
            p.locator('#gearHide').check()
            assert p.locator('#gearArt path[fill-rule]').count()==0
            p.locator('#resetG').click()
            assert p.locator('#top text').count() >=14
            expected=['0.00','2.40','5.26','0.00','0.00'][k]
            assert expected+' mm' in p.locator('#heightDiff').inner_text()
            assert p.locator('#alignTable tbody tr').count()==4
        for n,x in enumerate(['25.59','35.59','42.14']):
            cells=p.locator('#alignTable tbody tr').nth(n).locator('td').all_inner_texts()
            assert cells[1:]==[x,x],cells
        assert p.locator('#gap').inner_text().endswith('15.00 mm')
        assert '55.00' in p.locator('#side').text_content()
        for pos in (0,1):
            p.locator('#part').select_option(index=pos)
            for val in range(35,70,5):
                p.locator('#station').evaluate('(e,v)=>{e.value=v;e.dispatchEvent(new Event("input"))}',val)
                assert p.locator('#sliceView path').count()==2
                assert p.locator('#percent').inner_text()==str(val)+'%'
                assert ('+41%' if pos else '+43%') in p.locator('#gain').inner_text()
        p.locator('#part').select_option(index=0)
        p.locator('#station').evaluate('(e,v)=>{e.value=v;e.dispatchEvent(new Event("input"))}',45)
        positions=json.loads((root/'evidence/inboard.json').read_text('utf8'))['first']
        bounds=[min(positions[n+side+'_'+axis]['first_mm'] for side in 'RL') for n in 'FR' for axis in 'XY']
        for delta in [0,1,1.85,2.5,3.2,4,2]:
            p.locator('#delta').evaluate('(e,v)=>{e.value=v;e.dispatchEvent(new Event("input"))}',delta)
            assert p.locator('#stops').inner_text().count('한계 초과')==sum(t<delta-.0005 for t in bounds)
        p.evaluate('scrollTo(0,0)')
        extent=p.evaluate('document.documentElement.scrollWidth')
        assert extent<=width and not err,(extent,err)
        oversize=p.evaluate('''[...document.querySelectorAll(".diagram, #travelBox, #alignment, #reinforce, #reinforce .split")].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>[e.id || e.firstElementChild.id,e.scrollWidth,e.clientWidth])''')
        assert not oversize,oversize
        p.screenshot(path=str(root/'evidence'/f'layout-{width}.png'),full_page=True)
        sizes.append(dict(width=width,page_extent=extent,errors=err,revisions=5,floorSections=2,added_g=diff["added_g"],cutViews=14,translationTests=7))
        p.close()
    b.close()
    (root/'evidence/layout-qa.json').write_text(json.dumps(sizes,indent=2))
    print(sizes)
