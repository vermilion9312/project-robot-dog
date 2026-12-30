"""Desktop stills of the viewer's full-resolution lower deck and CAD section."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
V=Path(__file__).resolve().parent
errors=[]
with sync_playwright() as pw:
    shells=sorted((Path(os.environ["LOCALAPPDATA"])/"ms-playwright").glob("chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe"))
    opts=dict(executable_path=str(shells[-1])) if shells else dict(channel="msedge")
    b=pw.chromium.launch(**opts,headless=True,args=["--enable-unsafe-swiftshader","--disable-background-networking","--renderer-process-limit=1"])
    p=b.new_page(viewport={"width":1360,"height":824},device_scale_factor=1.5,offline=True,locale="ko-KR")
    p.on("pageerror",lambda e:errors.append(str(e)))
    p.goto((V.parent/"Robot.html").as_uri()+"?photo=hero#underbody")
    p.wait_for_function("document.getElementById('loading').hidden")
    p.add_style_tag(content="""
        .studio #annotations,.studio #heading{display:block}
        .studio #heading{left:52px;top:35px}
        .studio #eyebrow{font-size:13px;letter-spacing:1.1px}
        .studio #title{font-size:28px}
        .studio #footnote{display:flex;bottom:32px;left:52px;padding-top:13px;right:52px;
            border-top:1px solid #c4c2bd;font-size:15px;color:#3e4242}
        .studio #footnote:after{content:'KANGAL     /     PA4-L';white-space:pre;
            font:700 14px Arial,sans-serif;color:#ab2626;letter-spacing:1.85px}
        #floorClose{display:none}
        #floorDialog{outline:none;border:0;border-radius:0;box-shadow:none}
        """)
    p.evaluate("document.getElementById('belly-underbody').click()")
    p.wait_for_function("document.getElementById('annotations').dataset.headCount==='32'")
    p.wait_for_function("!!document.getElementById('mount').querySelector('canvas').getContext('webgl2')")
    p.wait_for_timeout(350)
    assert not errors,errors
    p.screenshot(path=V/"FlatBottom.png")
    p.evaluate("document.getElementById('deckCut').click()")
    p.wait_for_function("document.getElementById('floorGraph').dataset.cuts==='5'")
    assert not errors,errors
    p.locator('#floorDialog').screenshot(path=V/"FloorSection.png")
    print("FlatBottom.png, FloorSection.png",p.locator("#count").text_content(),flush=True)
    b.close()
