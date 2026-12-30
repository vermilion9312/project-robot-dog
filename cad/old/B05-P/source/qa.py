from playwright.sync_api import sync_playwright
from pathlib import Path
import tempfile,sys
base=Path(sys.argv[1] if len(sys.argv)>1 else '.').resolve()
with sync_playwright() as p:
 b=p.chromium.launch(channel="chrome",headless=True, args=["--disable-gpu"])
 a=b.new_page(viewport={'width':1180,'height':800})
 a.set_default_timeout(3600)
 errors=[]
 a.on("pageerror",lambda e:errors.append(str(e)))
 a.goto((base/'Start.html').as_uri())
 a.screenshot(path=str(Path(tempfile.gettempdir())/'b05-p-qa.png'))
 print(a.title(), a.locator('#bed tbody tr').count(),a.locator('input[data-k]').count(),a.locator('#cost details').count(),flush=True)
 assert a.locator('#bed tbody tr').count()==19 and a.locator('input[data-k]').count()==31
 assert a.locator('#amount').inner_text()=='151,857원'
 a.locator('#wash-price').fill('0')
 a.locator('#ship-price').fill('0')
 assert a.locator('#amount').inner_text()=='136,137원'
 a.locator('#ship-price').fill('4500')
 a.locator('#wash-price').fill('11220')
 a.locator('#bench').check()
 a.locator('#main').check()
 assert a.locator('#amount').inner_text()=='343,027원'
 a.locator('#expand').click()
 assert a.locator('#cost details[open]').count()==8
 a.locator('button[data-v="R"]').click()
 assert a.locator('#bed tbody tr:visible').count()==6
 a.locator('input[data-k]').first.check()
 assert a.locator('#count').inner_text()=='1 / 31회'
 for w in [1180,390]:
  a.set_viewport_size({'width':w,'height':800})
  print('page size',w, a.evaluate('document.documentElement.scrollWidth'))
  assert a.evaluate('Array.from(document.images).every(x=>x.complete && x.naturalWidth>0)')
 a.goto((base/'buy/order_plan.html').as_uri())
 print('orders',a.locator('#total').inner_text(),flush=True)
 assert '151,857' in a.locator('#total').inner_text()
 for f in ['buy/boards.html','print/gauges/fit/guide.html']:
  a.goto((base/f).as_uri())
  print(a.title(),flush=True)
 a.set_viewport_size({'width':1000,'height':630})
 a.goto((base/'hardware/Stack.svg').as_uri())
 a.screenshot(path=str(Path(tempfile.gettempdir())/'b05-p-stack.png'))
 print(errors)
 assert not errors
 b.close()
