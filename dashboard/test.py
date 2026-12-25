from playwright.sync_api import sync_playwright
from pathlib import Path
import os
base=Path(__file__).parent.resolve()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROME_BIN'),args=['--no-sandbox'])
 p=b.new_page(viewport={'width':1440,'height':1050})
 errors=[]
 p.on('pageerror',lambda ex:errors.append(str(ex)))
 p.goto((base/'Alberta-Production.html').as_uri())
 assert '#6' in p.inner_text('body'),errors
 for i,name in enumerate(['Overview','Operations','Quality']):
    p.locator('nav button').nth(i).click()
    p.screenshot(path=base/(name+'.png'),full_page=True)
    with p.expect_download() as d: p.locator('#export').click()
    assert d.value.path().stat().st_size>50
    if i==1:
        p.select_option('#direction','drop')
        p.select_option('#op','')
    p.locator('.seg button').last.click()
    p.select_option('#month','2024-11-01')
    p.select_option('#month','2026-10-01')
    p.locator('.seg button').first.click()
 p.locator('[data-month]').first.click()
 assert p.input_value('#month')=='2024-11-01'
 p.set_viewport_size({'width':390,'height':844})
 for i in range(3):
    p.locator('nav button').nth(i).click()
    assert p.evaluate('document.body.scrollWidth<=innerWidth'),i
 assert not errors,errors
 print('Preview checks passed')
