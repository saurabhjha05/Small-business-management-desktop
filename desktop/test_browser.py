"""Exercise the packaged Windows server with a real browser and public test fixture."""
import os
import json
import sqlite3
import subprocess
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright, expect

dist = Path(os.environ['TEST_APP']).resolve()
with tempfile.TemporaryDirectory() as path, sync_playwright() as playwright:
    folder = Path(path)
    photo = folder / 'portrait.png'
    Image.open('astronaut.png').crop((94, 12, 360, 404)).save(photo)
    browser = playwright.chromium.launch(channel='msedge', headless=True)
    ledger = folder/'Saurabh Stationery'/'Data'/'shop.db'
    ledger.parent.mkdir(parents=True)
    with sqlite3.connect(ledger) as old:
        old.execute("CREATE TABLE config(k TEXT PRIMARY KEY,v TEXT)")
        old.execute("INSERT INTO config VALUES('rates',?)", (json.dumps({'8 photos': 79}),))
        old.execute("CREATE TABLE ledger(id TEXT PRIMARY KEY,stamp TEXT,kind TEXT,category TEXT,description TEXT,qty INT,amount INT,method TEXT,principal INT,void INT DEFAULT 0)")
        old.execute("INSERT INTO ledger VALUES('legacy','2026-01-01','Sale','Other','sample',1,1500,'Cash',0,0)")
    old.close()
    for standalone in (True, False):
        base = 'http://127.0.0.1:' + ('8747' if standalone else '8741')
        env = dict(os.environ, SHOP_TEST='1', LOCALAPPDATA=path)
        command = [str(dist/'runtime'/'python.exe'), '-u']
        server = subprocess.Popen(command + (['shop.py','--photos'] if standalone else ['launcher.pyw']),
                                  cwd=dist, env=env)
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
                expect(page.locator('#istClock')).to_contain_text('IST')
                expect(page.locator('.brand img')).to_be_visible()
                assert page.evaluate("document.querySelector('.brand img').naturalWidth>0")
                assert page.evaluate("""['00:30','06:29','06:30','11:29','11:30','16:00'].map(t=>greeting(new Date('2026-12-24T'+t+':00Z')))""")==[
                    'Good morning','Good morning','Good afternoon','Good afternoon','Good evening','Good evening']
                assert page.evaluate("""['04:59','05:00','11:59','12:00','16:59','17:00','21:59','22:00','23:59','00:00','02:20'].map(t=>greeting(new Date('2026-12-24T'+t+':00+05:30')))""")==[
                    'Good night','Good morning','Good morning','Good afternoon','Good afternoon','Good evening',
                    'Good evening','Good night','Good night','Good night','Good night']
                assert page.evaluate("""() => {
                    const simulate=t=>{tickClock(new Date('2026-12-24T'+t+':00+05:30'));return document.querySelector('#welcome').textContent}
                    const states=['21:59','22:00','02:20','05:00'].map(simulate)
                    tickClock()
                    return states
                }""")==['Good evening!','Good night!','Good night!','Good morning!']
                assert (dist/'stationery.ico').read_bytes()==Path('Saurabh-Stationery.ico').read_bytes()
                resp=page.request.get(base+'/stationery.ico')
                assert resp.ok and resp.body()==(dist/'stationery.ico').read_bytes()
                assert page.locator('link[rel="icon"]').get_attribute('href')=='stationery.ico?v=063'
                assert (dist/'stationery-063.ico').read_bytes()==resp.body()
                assert page.locator('.brand img').get_attribute('src')=='stationery.ico?v=063'
                # Check a live dashboard in another timezone. No calls to tickClock, reload or focus.
                probe=browser.new_page(timezone_id='America/New_York')
                probe.clock.install(time='2026-12-24T21:59:00+05:30')
                probe.clock.pause_at('2026-12-24T21:59:55+05:30')
                probe.goto(base)
                expect(probe.locator('#welcome')).to_have_text('Good evening!')
                for delta, expected in [(6000,'night'),(15600000,'night'),(9600000,'morning'),
                                       (25200000,'afternoon'),(18000000,'evening')]:
                    probe.clock.fast_forward(delta)
                    expect(probe.locator('#welcome')).to_have_text('Good '+expected+'!')
                    if delta==15600000:
                        expect(probe.locator('#istClock')).to_contain_text('2:20 AM IST')
                probe.close()
                print('Passed live greeting rollover at night, 02:20, 05:00, noon and 17:00 IST in another timezone')
                print('Passed original icon route, favicon and greeting at 02:20 and all IST boundaries')
                expect(page.get_by_text('Ask MEENA')).to_have_count(0)
                expect(page.locator('.quick button',has_text='BSES')).to_have_count(0)
                page.locator('.quick button',has_text='Stationery').click()
                assert page.input_value('#cat')=='Stationery'
                page.select_option('#cat','BSES')
                expect(page.locator('#principal')).to_be_visible()
                page.keyboard.press('Escape')
                page.locator('.growButton').click()
                expect(page.locator('.growthIdea')).to_contain_text('Uttam Nagar')
                idea=page.inner_text('#ideaText')
                page.get_by_role('button', name='Next tip').click()
                expect(page.locator('#ideaText')).not_to_have_text(idea)
                page.get_by_role('button', name='Remind me').click()
                assert page.input_value('#title')
                page.keyboard.press('Escape')
                page.evaluate('checkCash()')
                page.route('**/cashCheck',lambda route:route.fulfill(json={'enabled':True,'due':123,'next':456}))
                page.evaluate('checkCash()')
                expect(page.locator('#cashAlert')).to_be_visible()
                page.get_by_role('button',name='Enter cash').click()
                assert page.input_value('#method')=='Cash'
                page.keyboard.press('Escape')
                expect(page.locator('#cashAlert')).to_be_visible()
                page.unroute('**/cashCheck')
                page.evaluate("checkCash()")
                if not page.locator('#cashAlert').is_visible():
                    page.route('**/cashCheck',lambda route:route.fulfill(json={'enabled':True,'due':123,'next':456}),times=1)
                    page.evaluate("checkCash()")
                page.get_by_role('button',name='All recorded').click()
                expect(page.locator('#cashAlert')).not_to_be_visible()
                page.locator('aside button',has_text='Reminders').click()
                expect(page.locator('#cashPanel')).to_contain_text('Next check')
                page.get_by_role('button',name='Pause reminders').click()
                expect(page.locator('#cashPanel')).to_contain_text('Paused')
                page.get_by_role('button',name='Resume reminders').click()
                expect(page.locator('#cashPanel')).to_contain_text('Next check')
                print('Passed IST, Stationery, BSES billing, growth tips and cash reminder UI')
                page.locator('aside button', has_text='Passport Photos').click()
                # Launching a second shortcut must reuse the existing service.
                subprocess.run(command+['launcher.pyw'],cwd=dist,env=env,check=True,timeout=10)
                assert page.evaluate("R['8 photos']") == 79
                assert (ledger.parent/'Backups'/'before-0.6.3.db').exists()
                assert page.evaluate("api('photoKeys').then(k=>k.cutout)") == 'saved'
                expect(page.locator('.brand')).to_contain_text('v0.6.3')
            page.locator('#sourcePhoto').set_input_files(photo)
            expect(page.locator('#frameHint')).to_contain_text('Full photo')
            expect(page.locator('.photoMethods button')).to_have_count(2)
            expect(page.locator('#provider')).to_have_count(0)
            if standalone:
                page.once('dialog',lambda dialog: dialog.accept())
                page.click('#onlinePhoto')
                expect(page.locator('#cutoutStatus')).to_contain_text('No key saved')
                page.get_by_role('button', name='Back to photos').first.click()
                expect(page.locator('#frameHint')).to_contain_text('Full photo')
            with page.expect_request('**/remove') as offline:
                page.click('#offlinePhoto')
            assert offline.value.post_data_json['provider']=='detail'
            assert offline.value.post_data_json['consent'] is False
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
            if standalone:
                expect(page.locator('#cutoutStatus')).to_contain_text('No key saved')
                page.fill('#cutoutSecret','test-only')
                page.get_by_role('button',name='Save key').first.click()
                expect(page.locator('#cutoutStatus')).to_contain_text('Key saved')
            else:
                expect(page.locator('#cutoutStatus')).to_contain_text('Key saved')
            assert page.input_value('#cutoutSecret') == ''
            page.locator('aside button', has_text='Passport Photos').click()
            expect(page.locator('#frameHint')).to_contain_text('Full photo')
            requests = []
            mask = page.evaluate("""()=>{
              const c=photoCanvas(original.width,original.height),ctx=c.getContext('2d')
              ctx.fillStyle='#fff';ctx.fillRect(2,0,c.width-4,c.height)
              return c.toDataURL().split(',')[1]
            }""")
            def simulate(route):
                requests.append(route.request.post_data_json)
                route.fulfill(json={'mask':mask})
            page.route('**/remove', simulate)
            page.once('dialog', lambda dialog: dialog.dismiss())
            page.click('#onlinePhoto')
            expect(page.locator('#methodHint')).to_contain_text('cancelled')
            assert not requests
            page.once('dialog', lambda dialog: dialog.accept())
            page.click('#onlinePhoto')
            expect(page.locator('#methodHint')).to_contain_text('Background removed · Cutout Labs')
            assert len(requests)==1 and requests[0]['provider']=='cutout' and requests[0]['consent'] is True
            assert 'key' not in requests[0]
            page.unroute('**/remove')
            expect(page.locator('#offlinePhoto')).to_be_enabled()
            if not standalone:
                page.get_by_role('button',name='Record photo sale').click()
                assert float(page.input_value('#amount'))==79
                page.get_by_role('button',name='Save sale').click()
                expect(page.locator('dialog')).not_to_be_visible()
                with sqlite3.connect(ledger) as db:
                    assert db.execute("select amount from ledger where id='legacy'").fetchone()==(1500,)
                    assert db.execute("select amount from ledger where category='Passport Photos'").fetchone()==(7900,)
                db.close()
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
            if not standalone and server.poll() is None:
                subprocess.run(command+['launcher.pyw','--stop'],cwd=dist,env=env,check=True,timeout=12)
                try:
                    assert server.wait(timeout=10)==0
                finally:
                    if server.poll() is None:
                        server.terminate()
                        server.wait()
            else:
                server.terminate()
                server.wait()
    practice = subprocess.Popen(command+['launcher.pyw','--practice'],cwd=dist,env=env)
    try:
        for attempt in range(40):
            try:
                urllib.request.urlopen('http://127.0.0.1:8745/version',timeout=1).close()
                break
            except OSError:
                time.sleep(.2)
        page=browser.new_page()
        page.goto('http://127.0.0.1:8745')
        expect(page.locator('.tag')).to_have_text('Practice')
        assert page.evaluate('S.items.length')==0
        assert page.evaluate("api('photoKeys').then(k=>k.cutout)")==''
        assert (ledger.parent.parent/'Practice'/'shop.db').is_file()
        page.close()
    finally:
        try:
            subprocess.run(command+['launcher.pyw','--practice','--stop'],cwd=dist,env=env,check=True,timeout=12)
            assert practice.wait(timeout=10)==0
        finally:
            if practice.poll() is None:
                practice.terminate()
                practice.wait()
    browser.close()
    print('Verified desktop upgrade, saved key import, billing and separate practice ledger.')
