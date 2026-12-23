"""Exercise the packaged Windows server with a real browser and public test fixture."""
import os
import subprocess
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright, expect

dist = Path('dist').resolve()
with tempfile.TemporaryDirectory() as path, sync_playwright() as playwright:
    folder = Path(path)
    photo = folder / 'portrait.png'
    Image.open('astronaut.png').crop((94, 12, 360, 404)).save(photo)
    browser = playwright.chromium.launch(channel='msedge', headless=True)
    for standalone in (True, False):
        base = 'http://127.0.0.1:' + ('8747' if standalone else '8741')
        server = subprocess.Popen(
            [str(dist/'runtime'/'python.exe'), '-u', 'shop.py'] + (['--photos'] if standalone else []),
            cwd=dist, env=dict(os.environ, SHOP_TEST='1', LOCALAPPDATA=path, SHOP_DATA=str(folder/'Private')))
        try:
            for attempt in range(30):
                if server.poll() is not None:
                    raise RuntimeError('Server stopped')
                try:
                    urllib.request.urlopen(base, timeout=1).close()
                    break
                except OSError:
                    time.sleep(.2)
            page = browser.new_page(viewport={'width':1366,'height':800})
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.on('console', lambda msg: print(msg.text) if msg.type == 'error' else None)
            page.set_default_timeout(15000)
            page.goto(base)
            if not standalone:
                page.locator('aside button', has_text='Passport Photos').click()
            page.locator('#sourcePhoto').set_input_files(photo)
            expect(page.locator('#frameHint')).to_contain_text('Full photo')
            page.click('#removePhoto')
            expect(page.locator('#methodHint')).to_contain_text('Background removed', timeout=30000)
            for size in ['51x51','33x48','30x40','35x45']:
                page.select_option('#size', size)
                expect(page.locator('#frameHint')).to_contain_text('Full photo')
                # Map the source crown through the actual canvas transform and inspect the result.
                assert page.evaluate("""()=>{
                  const p = new DOMPoint(132,18).matrixTransform(viewMatrix)
                  const c = document.querySelector('#photo')
                  return p.y>4 && p.y<c.height && c.getContext('2d').getImageData(p.x,p.y,1,1).data[0]<240
                }"""), size
            page.evaluate("document.querySelector('#zoom').value=250;draw()")
            expect(page.locator('#frameHint')).to_contain_text('outside')
            page.get_by_role('button', name='Fit photo').click()
            expect(page.locator('#frameHint')).to_contain_text('Full photo')
            page.click('#erase')
            page.locator('#photo').scroll_into_view_if_needed()
            x, y = page.evaluate("""()=>{
              const p = new DOMPoint(130,90).matrixTransform(viewMatrix)
              const c = document.querySelector('#photo'), r = c.getBoundingClientRect()
              return [r.x+p.x*r.width/c.width,r.y+p.y*r.height/c.height]
            }""")
            def alpha():
                return page.evaluate("subject.getContext('2d').getImageData(130,90,1,1).data[3]")
            page.mouse.click(x, y)
            assert alpha() < 10, alpha()
            page.click('#include')
            page.mouse.click(x, y)
            assert alpha() > 245, alpha()
            page.get_by_role('button', name='Undo', exact=True).click()
            assert alpha() < 10
            page.get_by_role('button', name='Undo', exact=True).click()
            assert alpha() > 245
            page.locator('#portraitEditor').get_by_role('button', name='API settings').click()
            expect(page.locator('#cutoutStatus')).to_contain_text('No key saved')
            page.fill('#cutoutSecret','test-only')
            page.get_by_role('button',name='Save key').first.click()
            expect(page.locator('#cutoutStatus')).to_contain_text('Key saved')
            assert page.input_value('#cutoutSecret') == ''
            page.locator('aside button', has_text='Passport Photos').click()
            expect(page.locator('#frameHint')).to_contain_text('Full photo')
            page.select_option('#provider', 'cutout')
            page.once('dialog', lambda dialog: dialog.dismiss())
            page.click('#removePhoto')
            expect(page.locator('#removePhoto')).to_be_enabled()
            page.select_option('#provider', 'detail')
            for kind in ('Word','PDF'):
                with page.expect_download() as event:
                    page.get_by_role('button', name='Download '+kind).click()
                result = event.value.path()
                if kind=='Word':
                    with zipfile.ZipFile(result) as doc:
                        assert 'word/media/image1.png' in doc.namelist()
                else:
                    assert result.read_bytes().startswith(b'%PDF')
            page.get_by_role('button', name='Clear photo').click()
            assert page.evaluate('!original && !subject && !strokes.length')
            assert not errors, errors
            print('Passed framing, offline AI, brushes, key entry, cancelled upload and exports', base)
            page.close()
        finally:
            server.terminate()
            server.wait()
    browser.close()
