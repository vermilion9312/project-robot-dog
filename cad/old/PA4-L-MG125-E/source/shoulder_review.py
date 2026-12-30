from playwright.sync_api import sync_playwright
from pathlib import Path
root=Path(__file__).resolve().parents[1]
with sync_playwright()as w:
    b=w.chromium.launch(channel="msedge",headless=True,args=['--disable-gpu','--disable-background-networking'])
    p=b.new_page(viewport={'width':1500,'height':920})
    p.goto((root/'Shoulder.svg').as_uri())
    assert p.locator('svg path[fill-rule]').count()==8
    p.screenshot(path=str(root/'Shoulder.png'))
    b.close()