"""Optional local Chromium smoke test; pip install playwright, then install Chromium or supply CHROMIUM_PATH."""
import os, json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=(ROOT/'site/index.html').read_text()
with sync_playwright() as p:
    options={'args':['--no-sandbox']}
    if os.environ.get('CHROMIUM_PATH'): options['executable_path']=os.environ['CHROMIUM_PATH']
    browser=p.chromium.launch(**options)
    expected=len(json.loads((ROOT/'data/entities.json').read_text()))
    for name,w,h in [('desktop',1440,1000),('mobile',390,844)]:
        page=browser.new_page(viewport={'width':w,'height':h})
        page.route('https://**/*',lambda r:r.abort())
        page.set_content(html,wait_until='load')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),name+' overflow'
        assert page.locator('.entry:visible').count()==expected
        if name=='desktop':
            page.locator('#q').fill('Future Sound');assert page.locator('.entry:visible').count()==1
            assert page.locator('.entry:visible h3').inner_text()=='Future Music'
            page.locator('#reset').click();assert page.locator('.entry:visible').count()==expected
            page.locator('#filter-section').select_option('scenes');assert 5<page.locator('.entry:visible').count()<expected
            page.locator('#reset').click()
        watch_links=page.locator('#watch .media-item a[href^="https://www.youtube.com/"]')
        expected_videos=sum(m['display']=='video' for m in json.loads((ROOT/'data/media.json').read_text()))
        assert watch_links.count()==expected_videos
        assert page.locator('iframe').count()==0
        page.close()
    page=browser.new_page(java_script_enabled=False,viewport={'width':800,'height':900})
    page.route('https://**/*',lambda r:r.abort());page.set_content(html)
    assert page.locator('.entry').count()==expected and page.locator('#filters').is_hidden()
    browser.close()
print('Browser smoke tests passed; publisher video playback not assessed.')
