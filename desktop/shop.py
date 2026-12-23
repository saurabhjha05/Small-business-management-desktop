import os,sys,pathlib,threading,sqlite3,json,datetime as dt,base64,io,ssl,secrets,socket,webbrowser,time,ipaddress,urllib.request,urllib.error,hashlib,traceback
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import counter
P=pathlib.Path
ROOT=P(__file__).resolve().parent
vendor=ROOT/'deps'
sys.path[:0]=[str(vendor/s) for s in ('','win32','win32/lib','pywin32_system32','Pythonwin')]
if (vendor/'pywin32_system32').exists():dll=os.add_dll_directory(str(vendor/'pywin32_system32'))
STUDIO_ONLY = '--photos' in sys.argv
PRACTICE = '--practice' in sys.argv
INSTALLED = '--installed' in sys.argv
PORT = 8747 if STUDIO_ONLY else 8745 if PRACTICE else 8741
HOST = f'127.0.0.1:{PORT}'
ORIGIN = 'http://' + HOST
DATA = (P(os.environ.get('LOCALAPPDATA', ROOT)) / 'StationeryPhotoStudio'
        if STUDIO_ONLY else P(os.environ.get('SHOP_DATA',ROOT/'Private')))
if INSTALLED:
 DATA=P(os.environ['LOCALAPPDATA'])/'Saurabh Stationery'/('Practice' if PRACTICE else 'Data')
DATA.mkdir(parents=True,exist_ok=True)
from datetime import timezone,timedelta
def now():return dt.datetime.now(timezone(timedelta(hours=5,minutes=30)))
def today():return now().date().isoformat()
def db():return sqlite3.connect(DATA/'shop.db',timeout=10)
rates={'B&W print':2,'B&W bulk':1,'Bulk above (pages)':100,'B&W duplex':3,'Colour print':10,'Colour bulk':7,'Colour special':5,'Suggest bulk above':30,'B&W photocopy':1,'Colour photocopy':10,'Binding small':30,'Binding large':40,'Small up to (pages)':50,'A4 lamination':20,'4 photos':30,'8 photos':50,'BSES per ₹1,000':10}
def prepare_upgrade():
 # Take a consistent, separate snapshot before the first v0.6.2 launch.
 snapshot=DATA/'Backups'/'before-0.6.2.db'
 if (DATA/'shop.db').is_file() and not snapshot.exists():
  snapshot.parent.mkdir(exist_ok=True)
  tmp=snapshot.with_suffix('.tmp-'+secrets.token_hex(6))
  with db() as source,sqlite3.connect(tmp) as target:
   source.backup(target)
   if target.execute("pragma quick_check").fetchone()[0]!='ok':
    raise ValueError('Check the existing database before continuing.')
  target.close()
  source.close()
  tmp.rename(snapshot)
 marker=DATA/'.photo-key-imported'
 if PRACTICE or marker.exists():return
 previous=P(os.environ['LOCALAPPDATA'])/'StationeryPhotoStudio'
 if (previous/'cutout.key').is_file() and not (DATA/'cutout.key').exists() and not os.getenv('CUTOUTLABS_API_KEY'):
  import portrait
  try:portrait.save_key(DATA,'cutout',portrait.get_key(previous,'cutout'))
  except ValueError:pass  # A different Windows login must enter its own key.
 marker.touch()

if INSTALLED:prepare_upgrade()
with db() as c:
 c.executescript("""CREATE TABLE IF NOT EXISTS ledger(id TEXT PRIMARY KEY, stamp TEXT,kind TEXT,category TEXT,description TEXT,qty INT,amount INT,method TEXT,principal INT,void INT DEFAULT 0);
 CREATE TABLE IF NOT EXISTS config(k TEXT PRIMARY KEY,v TEXT);
 CREATE TABLE IF NOT EXISTS reminders(id INTEGER PRIMARY KEY,due TEXT,title TEXT,done INT DEFAULT 0);
 CREATE TABLE IF NOT EXISTS closing(day TEXT PRIMARY KEY,opening INT,expected INT,counted INT);
 CREATE TABLE IF NOT EXISTS alerts(id TEXT PRIMARY KEY,stamp TEXT,provider TEXT,amount INT,status TEXT DEFAULT 'Pending');""")
def config(c,k,default=''):
 row=c.execute('select v from config where k=?',(k,)).fetchone()
 return row[0] if row else default
def put(c,k,v):c.execute('insert or replace into config values(?,?)',(k,v))
def rows(c,sql,args=()):
 cur=c.execute(sql,args)
 return [dict(zip([i[0] for i in cur.description],r)) for r in cur]
def money(v):
 from decimal import Decimal
 n=Decimal(str(v))*100
 if not 0<=n<=1000000000 or n!=int(n):raise ValueError('Check the amount')
 return int(n)
def backup():
 folder=DATA/'Backups';folder.mkdir(exist_ok=True)
 with db() as src,sqlite3.connect(folder/(today()+'.db')) as dest:src.backup(dest)
 for f in sorted(folder.glob('????-??-??.db'))[:-31]:f.unlink()
def entry(c,d):
 day=today()
 if c.execute('select 1 from closing where day=?',(day,)).fetchone():raise ValueError('Day closed. Reopen it on the PC first.')
 kind=d['kind'];cat=d['category'].strip()[:60];method=d['method'];qty=int(d.get('qty',1));amt=money(d['amount']);principal=money(d.get('principal',0))
 if kind not in ('Sale','Expense') or method not in ('Cash','UPI') or qty<1 or not cat or not amt or principal and (cat!='BSES' or kind!='Sale'):raise ValueError('Check category, quantity and amount.')
 key=d['id'][:100]
 if not key:raise ValueError('Missing transaction ID')
 c.execute('insert or ignore into ledger values(?,?,?,?,?,?,?,?,?,0)',(key,now().isoformat(timespec='seconds'),kind,cat,d.get('description','').strip()[:250],qty,amt,method,principal))
 if d.get('alert') and c.execute('select changes()').fetchone()[0]:match(c,d['alert'],key)
def match(c,a,k):
 if not c.execute("""update alerts set status=? where id=? and status='Pending' and amount=(select amount+principal from ledger where id=? and method='UPI' and kind='Sale' and void=0) and not exists(select 1 from alerts where status=?)""",(k,a,k,k)).rowcount:raise ValueError('Select an unmatched UPI sale with the same total.')
def business(op,d,phone):
 day=today()
 with db() as c:
  c.execute('begin immediate')
  if op=='entry':
   entry(c,d)
   if not phone and not PRACTICE and d.get('cashSlot') and d.get('method')=='Cash' and d.get('kind')=='Sale':
    counter.cash(c,now(),'done',d['cashSlot'])
  elif op=='alert':
   if d['provider'] not in ['Paytm','Google Pay']:raise ValueError('Unknown source')
   stamp=dt.datetime.fromtimestamp(int(d['time'])/1000,now().tzinfo).isoformat(timespec='seconds')
   c.execute('insert or ignore into alerts(id,stamp,provider,amount) values(?,?,?,?)',(d['id'][:100],stamp,d['provider'],money(d['amount'])))
  elif op=='rates':put(c,'rates',json.dumps({k:money(d[k])/100 for k in rates}))
  elif op=='addReminder':c.execute('insert into reminders(due,title) values(?,?)',(dt.date.fromisoformat(d['due']).isoformat(),d['title'][:300]))
  elif op=='done':c.execute('update reminders set done=1 where id=?',(d['id'],))
  elif op=='dismiss':c.execute("update alerts set status='Dismissed' where id=?",(d['id'],))
  elif op=='match':match(c,d['alert'],d['id'])
  elif op=='void':
   if c.execute('select 1 from closing where day=?',(day,)).fetchone():raise ValueError('Reopen the day first.')
   c.execute('update ledger set void=1 where id=? and substr(stamp,1,10)=?',(d['id'],day))
   c.execute("update alerts set status='Pending' where status=?",(d['id'],))
  elif op=='close':
   opening=money(d['opening']);counted=money(d['counted'])
   net=c.execute("select coalesce(sum(case kind when 'Sale' then amount+principal else -amount end),0) from ledger where void=0 and method='Cash' and substr(stamp,1,10)=?",(day,)).fetchone()[0]
   c.execute('insert into closing values(?,?,?,?)',(day,opening,opening+net,counted))
  elif op=='reopen':c.execute('delete from closing where day=?',(day,))
  elif op=='state':
   start=dt.date.fromisoformat(d.get('start',day)).isoformat();end=dt.date.fromisoformat(d.get('end',day)).isoformat()
   rec=rows(c,"select * from ledger where void=0 and substr(stamp,1,10) between ? and ? order by rowid desc",(start,end))
   return dict(day=day,studioOnly=STUDIO_ONLY,practice=PRACTICE,items=rec,rates=rates|json.loads(config(c,'rates','{}')),reminders=rows(c,'select * from reminders where done=0 order by due'),alerts=rows(c,"select * from alerts where status='Pending' order by stamp desc"),closing=rows(c,'select * from closing order by day desc limit 31'),linked=bool(config(c,'token')),network=network)
  elif op=='pair':
   if not network:raise ValueError('Start phone support first')
   global code
   code=(secrets.token_hex(5),time.time()+300)
   return {'code':code[0],'fingerprint':fingerprint}
  elif op=='unlink':
   code=('',0);put(c,'token','')
  elif op=='connect':
   if time.time()>code[1] or not secrets.compare_digest(code[0],d['code']):raise ValueError('Pairing code expired or incorrect')
   code=('',0);token=secrets.token_hex(32);put(c,'token',token);return {'token':token}
  else:raise ValueError('Unknown action')
 if op=='close':backup()
 return {'ok':True}
def b64(x):return base64.b64encode(x).decode()
def export():
 import openpyxl
 w=openpyxl.Workbook();w.remove(w.active)
 with db() as c:
  for table in ('ledger','closing'):
   sh=w.create_sheet(table.title());cur=c.execute('select * from '+table);cols=[z[0] for z in cur.description];sh.append(cols)
   for row in cur:
    sh.append([x/100 if k in ('amount','principal','opening','expected','counted') else "'"+x if isinstance(x,str) and x.startswith(('=','+','-','@')) else x for k,x in zip(cols,row)])
   sh.freeze_panes='A2';sh.auto_filter.ref=sh.dimensions
   for col in sh.columns:sh.column_dimensions[col[0].column_letter].width=28
 buf=io.BytesIO();w.save(buf);return {'file':b64(buf.getvalue())}
network='';code=('',0);pdfLock=threading.Lock()
def counter_action(op, d):
 with db() as c:
  c.execute('begin immediate')
  if op=='growthTip':return counter.next_tip(c,now())
  if PRACTICE or STUDIO_ONLY:return {'enabled':False}
  return counter.cash(c,now(),d.get('action',''),d.get('expected'))

def show_cash_notice():
 import ctypes
 result=ctypes.windll.user32.MessageBoxW(None,
  'Have you entered your cash sales? Open Saurabh Stationery to check the ledger and enter any missing sales?',
  'Saurabh Stationery | Cash reminder',0x10000 | 0x40 | 0x4)
 if result==6:webbrowser.open(ORIGIN)

def watch_cash(stop):
 notice=None
 while not stop.wait(15):
  try:
   with db() as c:
    c.execute('begin immediate')
    check=counter.cash(c,now(),notify=True)
   if check.get('announce') and time.monotonic()-last_focus>30 and not (notice and notice.is_alive()):
    notice=threading.Thread(target=show_cash_notice,daemon=True)
    notice.start()
  except sqlite3.Error:
   continue

last_focus=-100
def local(op,d):
 global last_focus
 if op in ('cashCheck','growthTip') and not STUDIO_ONLY:
  if op=='cashCheck' and d.get('focused'):last_focus=time.monotonic()
  return counter_action(op,d)
 if op=='export':return export()
 if op=='backup':backup();return {'folder':str(DATA/'Backups')}
 if STUDIO_ONLY and op not in ('state','sheet','printers','key','checkKey','photoKeys','remove'):
  raise ValueError('Open the main shop application for business records.')
 if op in ('key','checkKey','photoKeys','remove'):
  import portrait
  return portrait.run(DATA,op,d)
 if op in ('inspect','print','merge','sheet','printers','preview'):
  import studio
  with pdfLock:return studio.run(op,d)
 if op=='enable':
  if PRACTICE:raise ValueError('Pair the phone from the business app.')
  if not network:start_phone()
  return {'address':network}
 return business(op,d,False)
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def send(self,data,mime='application/json',status=200):
  self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Cache-Control','no-store');self.send_header('X-Frame-Options','DENY');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
 def valid(self):return self.headers.get('Host')==HOST
 def do_GET(self):
  if self.server.phone or not self.valid():return self.send_error(403)
  f=self.path.split('?')[0].strip('/') or 'index.html'
  if f=='version':
   return self.send(json.dumps(dict(version='0.6.2',installed=INSTALLED,practice=PRACTICE)).encode())
  if f=='stationery.ico':
   logo=ROOT/'stationery.ico'
   if logo.is_file():return self.send(logo.read_bytes(),'image/x-icon')
   f='brand.svg'
  if f not in ('brand.svg','counter.js','index.html','app.js','photos.js','style.css','icons.js','desk.svg'):return self.send_error(404)
  self.send((ROOT/'web'/f).read_bytes(),{'.js':'text/javascript','.css':'text/css','.html':'text/html; charset=utf-8','.svg':'image/svg+xml'}[P(f).suffix])
 def do_POST(self):
  try:
   op=self.path.strip('/');phone=self.server.phone;n=int(self.headers['Content-Length'])
   if phone:
    if op not in ('connect','alert','entry','state') or n>8192:return self.send_error(403)
    if op!='connect':
     with db() as c:t=config(c,'token')
     if not t or not secrets.compare_digest(t,self.headers.get('X-Shop','')):return self.send(b'{"error":"Pair phone again"}',status=401)
   elif not self.valid() or self.headers.get('X-Shop')!='local' or self.headers.get('Origin',ORIGIN)!=ORIGIN:return self.send_error(403)
   if not phone and op=='stopDesktop' and INSTALLED:
    self.send(b'{"ok":true}')
    threading.Thread(target=self.server.shutdown,daemon=True).start()
    return
   if not 0<=n<=95000000:raise ValueError('Please split this large batch.')
   d=json.loads(self.rfile.read(n));result=business(op,d,True) if phone else local(op,d)
   self.send(json.dumps(result).encode())
  except Exception as e:self.send(json.dumps({'error':str(e)[:400]}).encode(),status=400)
def start_phone():
 global network,fingerprint
 from cryptography import x509
 from cryptography.hazmat.primitives import hashes,serialization
 from cryptography.hazmat.primitives.asymmetric import rsa
 pem=DATA/'phone.pem'
 if not pem.exists():
  k=rsa.generate_private_key(public_exponent=65537,key_size=2048);name=x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME,'Saurabh Stationery')])
  cert=x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(k.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now()-timedelta(days=1)).not_valid_after(now()+timedelta(days=3650)).sign(k,hashes.SHA256())
  pem.write_bytes(cert.public_bytes(serialization.Encoding.PEM)+k.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
 fingerprint=x509.load_pem_x509_certificate(pem.read_bytes()).fingerprint(hashes.SHA256()).hex()
 ips=[a for a in socket.gethostbyname_ex(socket.gethostname())[2] if a.startswith(('192.168.','10.')) or ipaddress.ip_address(a) in ipaddress.ip_network('172.16.0.0/12')]
 if not ips:raise ValueError('Connect to the shop Wi-Fi and retry.')
 addr=sorted(ips,key=lambda a:not a.startswith('192.168.'))[0]
 ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(str(pem))
 s=ThreadingHTTPServer((addr,8742),Handler);s.phone=True;s.socket=ctx.wrap_socket(s.socket,server_side=True)
 threading.Thread(target=s.serve_forever,daemon=True).start();network=addr
 (DATA/'enable-phone').touch()
def serve(s):
 s.phone=False
 backup()
 stop=threading.Event()
 if not PRACTICE and not STUDIO_ONLY:
  counter_action('cashCheck',{})
  if os.name=='nt' and not os.environ.get('SHOP_TEST'):
   threading.Thread(target=watch_cash,args=(stop,),daemon=True).start()
 if not STUDIO_ONLY and not PRACTICE and (DATA/'enable-phone').exists():
  try:start_phone()
  except Exception as e:print(e)
 if not os.environ.get('SHOP_TEST') and '--quiet' not in sys.argv:webbrowser.open(ORIGIN)
 try:s.serve_forever()
 finally:stop.set();s.server_close()

if __name__=='__main__':
 try:s=ThreadingHTTPServer(('127.0.0.1',PORT),Handler)
 except OSError:webbrowser.open(ORIGIN);sys.exit()
 print('Saurabh Stationery |', ORIGIN, '| Keep this window open while working.')
 serve(s)
