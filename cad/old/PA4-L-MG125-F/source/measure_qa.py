from pathlib import Path
from playwright.sync_api import sync_playwright
from json import dumps,loads
with sync_playwright() as w:
 b=w.chromium.launch(channel="msedge",headless=True,args=['--disable-gpu','--disable-background-networking'])
 p=b.new_page(viewport={'width':1010,'height':870});errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto(Path("Spring-Test.html").resolve().as_uri())
 text=p.locator('#stats').inner_text();print(text)
 m=loads(Path('evidence/robust-m.json').read_text('utf8'))
 req=[max(x['results'][case]['peak'] for x in m['results'].values() if not x['fixture']) for case in ['nom','bump']]
 assert f'{req[0]:.4f}' in text and all(f"{m['limit']-x:+.4f}" in text for x in req)
 p.screenshot(path='evidence/force-qa.png')
 p.locator('summary').click()
 assert p.locator('table tr').count()==19
 p.set_viewport_size({'width':390,'height':850})
 assert p.evaluate('document.documentElement.scrollWidth')==390
 p.locator('#v12').fill('15')
 assert '목표 초과' in p.locator('#msg').inner_text()
 p.locator('#v00').fill('45');assert '확인하세요' in p.locator('#msg').inner_text()
 p.locator('#reset').click();assert p.locator('#stats').inner_text()==text
 assert not errors,errors
 Path('evidence/force-qa.json').write_text(dumps(dict(nominal=text,rows=18,overflow=False,weakTest=True,travelStop=True,reset=True),ensure_ascii=False),'utf8')
 b.close()
