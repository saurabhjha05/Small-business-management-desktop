import io,base64,math
from PIL import Image
from pypdf import PdfReader,PdfWriter
import pypdfium2 as pdfium
def enc(buf):return base64.b64encode(buf.getvalue()).decode()
def read(d):return base64.b64decode(d['data'])
def sheet(d):
 from docx import Document
 from docx.shared import Mm,Pt
 from docx.oxml import OxmlElement
 from docx.oxml.ns import qn
 w,h=map(int,d['size'].split('x'));n=int(d['qty'])
 if (w,h) not in [(35,45),(51,51),(33,48),(30,40)] or not 1<=n<=40:raise ValueError('Check photo dimensions or count')
 cols=min(5,193//(w+3));rows=280//(h+3);cap=cols*rows
 data=read(d);buf=io.BytesIO()
 if d['format']=='docx':
  doc=Document();sec=doc.sections[0];sec.page_width=Mm(210);sec.page_height=Mm(297)
  sec.left_margin=sec.right_margin=sec.top_margin=sec.bottom_margin=Mm(10)
  for i in range(0,n,cols):
   p=doc.add_paragraph();p.paragraph_format.space_after=Pt(0);p.paragraph_format.space_before=Pt(0)
   p.paragraph_format.line_spacing=Mm(h+3)
   if i and i%cap==0:p.paragraph_format.page_break_before=True
   for j in range(min(n-i,cols)):
    if j:p.add_run(' ').font.size=Pt(12)
    p.add_run().add_picture(io.BytesIO(data),width=Mm(w),height=Mm(h))
  doc.save(buf)
 else:
  photo=Image.open(io.BytesIO(data)).convert('RGB')
  px=lambda mm:round(mm*300/25.4)
  photo=photo.resize((px(w),px(h)))
  for start in range(0,n,cap):
   page=Image.new('RGB',(px(210),px(297)),'white')
   for i in range(min(cap,n-start)):page.paste(photo,(px(10+i%cols*(w+3)),px(10+i//cols*(h+3))))
   page.save(buf,'PDF',resolution=300,quality=97,append=start>0)
   page.close()
 return buf.getvalue()
def combine(d):
 out=PdfWriter()
 for f in d['files']:
  pdf=PdfReader(io.BytesIO(read(f)))
  for copy in range(int(f['copies'])):
   while d['fresh'] and len(out.pages)%(d.get('nup',1)*(2 if d.get('duplex') else 1)):
    last=out.pages[-1].mediabox;out.add_blank_page(float(last.width),float(last.height))
   for i in f['pages']:out.add_page(pdf.pages[i-1])
 buf=io.BytesIO();out.write(buf);return buf.getvalue()
def printer(data,d):
 import win32print as wp,win32ui,win32gui,win32con as wc
 from PIL import ImageWin
 name=d['printer'];handle=wp.OpenPrinter(name)
 try:
  mode=wp.GetPrinter(handle,2)['pDevMode']
  mode.Fields|=wc.DM_COLOR|wc.DM_DUPLEX|wc.DM_ORIENTATION|wc.DM_PAPERSIZE|wc.DM_COPIES
  mode.Copies=1;mode.Color=2 if d['colour'] else 1;mode.Duplex=1 if not d['duplex'] else (3 if d.get('landscape') else 2)
  mode.PaperSize={'A4':9,'A3':8,'Letter':1}[d['paper']];mode.Orientation=2 if d.get('landscape') else 1
  if wp.DocumentProperties(0,handle,name,mode,mode,10)<0:raise ValueError('Printer rejected settings')
  if d['duplex'] and mode.Duplex==1:raise ValueError('Duplex not supported')
  dc=win32ui.CreateDCFromHandle(win32gui.CreateDC('WINSPOOL',name,mode))
 finally:wp.ClosePrinter(handle)
 doc=pdfium.PdfDocument(data)
 try:
  W,H,D,X,Y=[dc.GetDeviceCaps(k) for k in (8,10,88,112,113)]
  dc.StartDoc('Saurabh Stationery')
  try:
   count=int(d.get('nup',1));nx,ny={1:(1,1),2:(1,2),4:(2,2)}[count]
   if W>H:nx,ny=ny,nx
   for index in range(len(doc)):
    if index%count==0:dc.StartPage()
    page=doc[index];w,h=page.get_size()
    scale=D/72 if d.get('actual') else min(W/nx/w,H/ny/h)
    if d.get('actual') and count>1:raise ValueError('Choose Fit for multiple pages per sheet')
    image=page.render(scale=min(300/72,scale,4000/max(w,h)),grayscale=not d['colour']).to_pil().convert('RGB')
    x=round((index%nx+.5)*W/nx-w*scale/2);y=round((index%count//nx+.5)*H/ny-h*scale/2)
    if d.get('photo'):x,y=-X,-Y
    ImageWin.Dib(image).draw(dc.GetHandleOutput(),(x,y,x+round(w*scale),y+round(h*scale)))
    page.close()
    if (index+1)%count==0 or index+1==len(doc):dc.EndPage()
   dc.EndDoc()
  except Exception:dc.AbortDoc();raise
 finally:dc.DeleteDC();doc.close()
def run(op,d):
 if op=='printers':
  import win32print as wp
  return {'list':[p[2] for p in wp.EnumPrinters(6)]}
 if op in ('inspect','preview'):
  doc=pdfium.PdfDocument(read(d));blank=[];colour=[];buf=io.BytesIO()
  try:
   for i in (range(min(len(doc),500)) if op=='inspect' else [int(d['page'])-1]):
    p=doc[i];size=max(p.get_size())
    if not i or op=='preview':p.render(scale=740/size).to_pil().save(buf,'PNG')
    im=p.render(scale=96/size).to_pil().convert('RGB')
    if min(v[0] for v in im.getextrema())>243:blank.append(i+1)
    elif any(max(v)-min(v)>26 for v in im.getdata()):colour.append(i+1)
    p.close()
   return dict(pages=len(doc),colour=colour,blank=blank,preview=enc(buf))
  finally:doc.close()
 data=sheet(d) if op=='sheet' else combine(d)
 if op=='print' or d.get('format')=='print':printer(data,d);return {'ok':True}
 return {'file':base64.b64encode(data).decode()}