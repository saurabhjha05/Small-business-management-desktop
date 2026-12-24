"""Run with the installed Python in a temporary Windows profile."""
from datetime import datetime, timedelta, timezone
import hashlib
import http.client
import json
from pathlib import Path
import ssl
import tempfile
from unittest import mock
import os
import sqlite3
import time
import counter

with tempfile.TemporaryDirectory() as profile:
    os.environ['SHOP_DATA'] = profile
    import shop
    t = datetime(2026,12,24,9,15,tzinfo=timezone(timedelta(hours=5,minutes=30)))
    with shop.db() as c:
        counter.store_setting(c,'cash-check',{'next':1})
        day=t.replace(hour=13,minute=0)
        eve=day.replace(hour=20)
        assert counter.cash(c,t)['next']==int(day.timestamp())
        assert not counter.cash(c,day-timedelta(seconds=1))['due']
        check=counter.cash(c,day.astimezone(timezone.utc),notify=True)
        assert check['announce'] and check['next']==int(eve.timestamp())
    c.close()
    with shop.db() as c:
        assert not counter.cash(c,day,notify=True)['announce']
        assert not counter.cash(c,day,'done',check['due'])['due']
        assert not counter.cash(c,day+timedelta(minutes=20))['due']
        evening=counter.cash(c,eve,'done',check['due'],notify=True)
        assert evening['announce'] and evening['due']==int(eve.timestamp())
        assert not counter.cash(c,eve,notify=True)['announce']
        assert not counter.cash(c,eve+timedelta(hours=1))['due']
        tomorrow=day+timedelta(days=1)
        c.execute("insert into closing (day) values(?)",(tomorrow.date().isoformat(),))
        assert not counter.cash(c,tomorrow)['due']
        future=day+timedelta(days=2)
        assert not counter.cash(c,future,'disable')['enabled']
        assert not counter.cash(c,future)['enabled']
        assert counter.cash(c,future,'enable')['next']==int((eve+timedelta(days=2)).timestamp())
        calls=[counter.cash(c,future+timedelta(days=1,minutes=m),notify=True)['announce'] for m in range(-780,660)]
        assert sum(calls)==2
        assert c.execute('select count(*) from ledger').fetchone()[0]==0
        c.execute("insert into ledger(id,stamp,kind,category) values('a',?,'Sale','Lamination')",(t.isoformat(),))
        a=counter.next_tip(c,t)
        assert a['category']=='Lamination' and a['sales']==1
    c.close()
    with shop.db() as c:
        tips=[a['tip']]+[counter.next_tip(c,t)['tip'] for _ in range(199)]
        assert len(set(tips))==len(counter.ideas())==200
        assert counter.next_tip(c,t)['tip']!=tips[-1]
    c.close()
    print('Passed two IST slots, restart, dismissal, closed days, pause and all 200 unique tips')

    # Run the existing phone handler over real HTTPS on loopback with a test-only shop.
    servers=[]
    original_server=shop.ThreadingHTTPServer
    def loopback(address,handler):
        assert address[1]==8742
        server=original_server(('127.0.0.1',8742),handler)
        servers.append(server)
        return server

    def start():
        with mock.patch.object(shop.socket,'gethostbyname_ex',return_value=('pc',[],['192.168.1.12'])), \
             mock.patch.object(shop,'ThreadingHTTPServer',side_effect=loopback):
            shop.start_phone()
    def call(path,body,token,pin):
        cert=Path(profile,'phone.pem').read_text().split('-----END CERTIFICATE-----')[0]+'-----END CERTIFICATE-----\n'
        context=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname=False
        context.load_verify_locations(cadata=cert)
        client=http.client.HTTPSConnection('127.0.0.1',8742,context=context,timeout=5)
        try:
            client.connect()
            assert hashlib.sha256(client.sock.getpeercert(True)).hexdigest()[:16]==pin
            client.request('POST','/'+path,json.dumps(body),{'Content-Type':'application/json','X-Shop':token})
            reply=client.getresponse()
            data=json.loads(reply.read())
            assert reply.status==200, (path,reply.status,data)
            return data
        finally:
            client.close()
    # Use a clean test ledger for phone entries.
    with shop.db() as c:
        c.execute("delete from ledger where id='a'")
        c.execute("delete from closing")
    c.close()
    for index in range(2):
        start()
        try:
            if index==0:
                pair=shop.local('pair',{})
                pin=pair['fingerprint'][:16]
                token=call('connect',{'code':pair['code']},'',pin)['token']
                call('entry',dict(id='test-sale',kind='Sale',category='Stationery',qty=1,
                                  amount=12,method='Cash',description='Test pen'),token,pin)
                call('alert',dict(id='test-alert',time=int(time.time()*1000),provider='Paytm',amount=23),token,pin)
            state=call('state',{},token,pin)
            assert state['items'][0]['amount']==1200 and state['alerts'][0]['amount']==2300
            assert state['linked']
        finally:
            servers[-1].shutdown()
            servers[-1].server_close()
        shop.code=('',0)
        shop.network=''
    print('Passed Android 0.4 HTTPS contract including PIN, connect, state, entry and alert after listener restart')
    # All transactions are synthetic. Hold the clock constant across closing and backup.
    with mock.patch.object(shop, 'now', return_value=t+timedelta(days=3)):
        sale=dict(id='cash',kind='Sale',category='Stationery',amount='60.25',method='Cash')
        shop.local('entry',sale)
        shop.local('entry',sale)
        shop.local('entry',dict(sale,id='cost',kind='Expense',amount=10))
        shop.local('entry',dict(sale,id='upi',method='UPI',amount=23,alert='test-alert'))
        current=shop.local('state',{})
        assert len(current['items'])==3 and not current['alerts']
        shop.local('void',dict(id='upi'))
        assert shop.local('state',{})['alerts'][0]['id']=='test-alert'
        shop.local('close',dict(opening=100,counted='150.25'))
        closed=shop.local('state',{})['closing'][0]
        assert closed['expected']==closed['counted']==15025
        try:
            shop.local('entry',dict(sale,id='late'))
            raise AssertionError('Closed-day entry accepted')
        except ValueError as exc:
            assert 'closed' in str(exc)
        copy=Path(profile,'Backups',shop.today()+'.db')
        assert copy.is_file()
        with sqlite3.connect(copy) as check:
            assert check.execute('pragma integrity_check').fetchone()==('ok',)
            assert check.execute('select count(*) from ledger where id=?',('cash',)).fetchone()==(1,)
        check.close()
        shop.local('reopen',{})
        shop.local('entry',dict(sale,id='late'))
        assert len(shop.local('state',{})['items'])==3
        import base64, io, zipfile
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(shop.local('export',{})['file']))) as excel:
            assert 'xl/workbook.xml' in excel.namelist() and excel.testzip() is None
        print('Passed ledger duplicate, UPI match and void, closing, backup integrity, reopen and Excel export')
    # Module-level SQLite connections are closed by the Windows desktop process on exit.
    shop.c.close()
    import gc
    gc.collect()
