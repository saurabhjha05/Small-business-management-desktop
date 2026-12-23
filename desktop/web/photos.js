// The original image and cutout share a single coordinate system, including edits.
let original, subject, viewMatrix, stroke, photoVersion = 0
let strokes = [], brush = '', busyPhoto = false, rememberedFrame = {}
const providers = {detail:'Offline',cutout:'Cutout Labs'}
const adjustments = [
 ['Zoom (%)','zoom',100,40,320],['Brightness','bright',100,50,150],
 ['Horizontal','dx',0,-100,100],['Vertical','dy',0,-100,100],
 ['Contrast','contrast',100,50,150],['Rotation','angle',0,-180,180],
 ['Border (px)','border',3,0,12]
]

function keyPanel(){
 return `<section class="card stack">
 <div class="between"><h2>Online background removal</h2>
 <a target="_blank" rel="noopener noreferrer" href="https://www.cutoutlabs.com/account">Get a Cutout Labs key ↗</a></div>
 ${field('Cutout Labs API key','cutoutSecret','','password','autocomplete="off" spellcheck="false"')}
 <small role="status" id="cutoutStatus"></small>
 <div class="inline">${btn('Save key','updateKey()','key-round','primary')}
 ${btn('Check key',"updateKey('check')")}
 ${btn('Forget',"updateKey('forget')",'','plain')}
 ${btn('Back to photos','go(2)','image')}</div>
 <small>Check key contacts Cutout Labs without sending a photo. Save key protects the key under this Windows login. Offline works without a key.</small></section>`
}
async function showKeys(){
 const status=$('#cutoutStatus')
 const {cutout}=await api('photoKeys')
 if(status.isConnected)status.textContent=cutout==='environment'?'Managed by a Windows environment variable.':
  cutout?'Key saved on this PC. Paste a new one to replace it.':'No key saved. Offline is available.'
}
async function updateKey(action='save'){
 const provider='cutout'
 const input=$('#'+provider+'Secret'), status=$('#'+provider+'Status')
 const key=input.value.trim()
 if(action==='save'&&!key){status.textContent='Paste a key to save.';return}
 if(action==='forget'&&!confirm('Remove the saved '+providers[provider]+' key from this PC?'))return
 status.textContent=action==='check'?'Checking…':'Updating…'
 try{
  if(action==='check'){
   await api('checkKey',{provider,key})
   status.textContent=key?'Key accepted. Click Save key to keep it.':'Saved key accepted.'
  }else{
   await api('key',{provider,key:action==='save'?key:'',forget:action==='forget'})
   input.value=''
   status.textContent=action==='forget'?'Key removed.':'Key saved on this PC.'
  }
 }catch(e){status.textContent=e.message}
}

function photos(){
 page.innerHTML=`<div class="split align">
 <section class="card stack" id="portraitEditor">
 <div class="between"><h2>Passport photo</h2>${btn('API settings','go(7)','settings','plain')}</div>
 <input id="sourcePhoto" type="file" accept="image/*" onchange="photoLoad(this.files[0])">
 <div class="removeGroup">
 <h3 id="removeLabel">Remove background</h3>
 <div class="photoMethods" role="group" aria-labelledby="removeLabel">
 <button type="button" class="primary" id="offlinePhoto" onclick="removeBg('detail')">
 ${icon('wand-sparkles')}<span>Offline<small>On this PC · No internet</small></span></button>
 <button type="button" id="onlinePhoto" onclick="removeBg('cutout')">
 <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 18a5 5 0 0 1-.8-9.94A7 7 0 0 1 18.8 10 4 4 0 0 1 18 18Z"/></svg>
 <span>Online<small>Cutout Labs · Uses internet</small></span></button>
 </div>
 <small id="methodHint" role="status"></small>
 </div>
 <div id="photoView"><canvas id="photo" aria-label="Portrait preview"></canvas></div>
 <small role="status" id="frameHint"></small>
 <div class="inline">
 ${btn('Fit photo','fitPhoto()','image')}
 ${btn('Reset','resetPhoto()','undo-2')}
 ${btn('Clear photo','clearPhoto()','trash-2','plain')}
 </div>
 <div class="inline" id="tools">
 <button id="include" aria-pressed="false" onclick="chooseBrush('include')">Include</button>
 <button id="erase" aria-pressed="false" onclick="chooseBrush('erase')">Erase</button>
 ${btn('Undo','undoStroke()','undo-2')}
 ${field('Brush size','radius',12,'range','min="2" max="48"')}
 </div>
 <small>Paint with Include to bring back hair or clothing from the original. Erase removes leftover background. Click the selected tool to stop.</small>
 <div class="grid pair" id="edit">
 ${adjustments.map(([name,id,v,min,max])=>field(name,id,v,'range',`min="${min}" max="${max}"`)).join('')}
 ${field('Border colour','line','#161c24','color') }${field('Background','bg','#ffffff','color')}</div>
 </section>
 <section class="card stack" id="sheet"><h2>A4 photo sheet</h2>
 ${sel('Size in mm','size',['35x45','51x51','33x48','30x40'])}
 ${field('Copies','count',8,'number','min="1" max="40"')}
 <div id="layout" class="note"></div><div id="thumbs" style="display:grid;gap:3px"></div>
 ${options('photoPrinter',printerList)}
 ${btn('Download Word',"outPhoto('docx')",'download','primary')}
 ${btn('Download PDF',"outPhoto('pdf')",'download')}
 ${btn('Print A4',"outPhoto('print')",'printer')}
 ${S.studioOnly?'':btn('Record photo sale',"sale('Passport Photos',R[val('count')+' photos']||0,val('count')+' photos')",'receipt-text','good')}
 </section></div>`
 for(const [id,value] of Object.entries(rememberedFrame)) $('#'+id).value=value
 $('#edit').oninput=draw
 $('#size').onchange=fitPhoto
 $('#count').oninput=draw
 const canvas=$('#photo')
 canvas.onpointerdown=startStroke
 canvas.onpointermove=paintStroke
 canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=finishStroke
 chooseBrush('')
 methodHint()
 printers('photoPrinter').catch(()=>toast('No printers detected. PDF and Word are still available.'))
 draw()
}

function methodHint(message){
 for(const button of document.querySelectorAll('.photoMethods button'))button.disabled=busyPhoto
 const hint=$('#methodHint')
 if(hint)hint.textContent=message||(busyPhoto?'Finishing the previous request…':original?'Choose Offline or Online.':'Choose a photo to begin.')
}
function photoCanvas(w,h){
 const canvas=document.createElement('canvas')
 canvas.width=w;canvas.height=h
 return canvas
}
function img(src){
 return new Promise((resolve,reject)=>{
  const image=new Image()
  image.onload=()=>resolve(image)
  image.onerror=()=>reject(Error('Cannot open image. Try JPEG or PNG.'))
  image.src=src
 })
}
function clearPhoto(){
 ++photoVersion
 original=subject=stroke=null
 strokes=[];rememberedFrame={}
 photos()
}
async function photoLoad(file){
 if(!file)return
 const ticket=++photoVersion,url=URL.createObjectURL(file)
 const picker=$('#sourcePhoto')
 try{
  const input=await img(url)
  if(ticket!==photoVersion||!picker.isConnected)return
  const ratio=Math.min(1,2200/Math.max(input.width,input.height))
  const canvas=photoCanvas(Math.round(input.width*ratio),Math.round(input.height*ratio))
  if(Math.min(canvas.width,canvas.height)<32)throw Error('Choose a larger photo.')
  const ctx=canvas.getContext('2d')
  ctx.imageSmoothingQuality='high'
  ctx.drawImage(input,0,0,canvas.width,canvas.height)
  original=canvas
  resetPhoto()
 }catch(e){
  if(ticket===photoVersion&&picker.isConnected){clearPhoto();toast(e.message)}
 }finally{picker.value='';URL.revokeObjectURL(url)}
}
function fitPhoto(){
 for(const id of ['zoom','dx','dy','angle']) $('#'+id).value=id==='zoom'?100:0
 draw()
}
function resetPhoto(){
 if(!original)return
 ++photoVersion
 subject=original;strokes=[];stroke=null;methodHint()
 chooseBrush('')
 for(const input of $('#edit').querySelectorAll('input'))input.value=input.defaultValue
 draw()
}
async function removeBg(provider){
 if(!original)return toast('Choose a photo first.')
 if(busyPhoto)return
 const ticket=photoVersion,online=provider==='cutout',hint=$('#methodHint')
 const currentPhoto=()=>ticket===photoVersion&&hint.isConnected
 if(strokes.length&&!confirm('Replace manual brush edits with a new cutout from the original?'))return
 busyPhoto=true
 methodHint(online?'Checking for a saved key…':'Removing background on this PC…')
 try{
  if(online){
   const keys=await api('photoKeys')
   if(!currentPhoto())return
   if(!keys.cutout){
    hint.textContent='Add a Cutout Labs key in API settings or choose Offline.'
    if(confirm('No Cutout Labs key saved. Open API settings? Your photo will stay here.'))go(7)
    return
   }
   if(!confirm('Upload this photo to Cutout Labs? This uses your quota. Some requests may be kept for up to 7 days. Continue only with permission.')){
    hint.textContent='Upload cancelled. Your photo is unchanged.'
    return
   }
   hint.textContent='Removing background with Cutout Labs…'
  }
  const {mask}=await api('remove',{provider,consent:online,image:original.toDataURL('image/png').split(',')[1]})
  const matte=await img('data:image/png;base64,'+mask)
  if(!currentPhoto())return
  const {width:w,height:h}=original
  if(matte.width!==w||matte.height!==h)throw Error('Frame mismatch. Original preserved.')
  const canvas=photoCanvas(w,h),ctx=canvas.getContext('2d',{willReadFrequently:true})
  ctx.drawImage(matte,0,0)
  const alpha=ctx.getImageData(0,0,w,h).data
  ctx.clearRect(0,0,w,h)
  ctx.drawImage(original,0,0)
  const pixels=ctx.getImageData(0,0,w,h)
  for(let i=3;i<pixels.data.length;i+=4)pixels.data[i]=Math.round(pixels.data[i]*alpha[i-3]/255)
  ctx.putImageData(pixels,0,0)
  subject=canvas;strokes=[];stroke=null;chooseBrush('')
  fitPhoto()
  hint.textContent='Background removed · '+providers[provider]+'. Check the hairline before printing.'
 }catch(e){
  if(currentPhoto())hint.textContent=e.message+(online?' You can use Offline.':'')
 }finally{
  busyPhoto=false
  methodHint(currentPhoto()?hint.textContent:'')
 }
}

function chooseBrush(tool){
 brush=brush===tool?'':tool
 for(const id of ['include','erase']) $('#'+id).setAttribute('aria-pressed',String(brush===id))
 $('#photo').style.cursor=brush?'crosshair':'default'
 $('#photo').style.touchAction=brush?'none':'auto'
}
function sourcePoint(event){
 const canvas=$('#photo'),rect=canvas.getBoundingClientRect()
 return new DOMPoint((event.clientX-rect.left)*canvas.width/rect.width,
                     (event.clientY-rect.top)*canvas.height/rect.height).matrixTransform(viewMatrix.inverse())
}
function startStroke(event){
 if(!subject||!brush||busyPhoto||stroke||event.button!==0)return
 if(subject===original){
  subject=photoCanvas(original.width,original.height)
  subject.getContext('2d',{willReadFrequently:true}).drawImage(original,0,0)
 }
 // Store only the alpha channel. Source colours never change.
 const data=subject.getContext('2d').getImageData(0,0,subject.width,subject.height).data
 const alpha=new Uint8ClampedArray(subject.width*subject.height)
 for(let j=0;j<alpha.length;j++)alpha[j]=data[4*j+3]
 strokes.push(alpha)
 if(strokes.length>5)strokes.shift()
 event.currentTarget.setPointerCapture(event.pointerId)
 stroke={id:event.pointerId,last:sourcePoint(event)}
 paintStroke(event)
}
function paintStroke(event){
 if(!stroke||stroke.id!==event.pointerId)return
 const point=sourcePoint(event),ctx=subject.getContext('2d')
 const canvas=event.currentTarget,scale=Math.hypot(viewMatrix.a,viewMatrix.b)
 const diameter=+val('radius')*canvas.width/canvas.getBoundingClientRect().width/scale
 ctx.save()
 ctx.lineCap='round';ctx.lineWidth=diameter
 ctx.beginPath();ctx.moveTo(stroke.last.x,stroke.last.y)
 ctx.lineTo(point.x+.001,point.y)
 if(brush==='include'){
  ctx.strokeStyle=ctx.createPattern(original,'no-repeat')
 }else ctx.globalCompositeOperation='destination-out'
 ctx.stroke();ctx.restore()
 stroke.last=point
 draw(false)
}
function finishStroke(){
 if(stroke){stroke=null;draw()}
}
function undoStroke(){
 if(!strokes.length)return toast('No brush edits to undo.')
 const alpha=strokes.pop(),ctx=subject.getContext('2d')
 ctx.clearRect(0,0,subject.width,subject.height)
 ctx.drawImage(original,0,0)
 const pixels=ctx.getImageData(0,0,subject.width,subject.height)
 for(let j=0;j<alpha.length;j++)pixels.data[j*4+3]=alpha[j]
 ctx.putImageData(pixels,0,0)
 draw()
}

// Fit the rotated image inside the border and reserve headroom above the crown.
function framing(W,H,w,h,b,angle,zoom,dx,dy){
 const a=angle*Math.PI/180,c=Math.abs(Math.cos(a)),s=Math.abs(Math.sin(a))
 const width=w*c+h*s,height=w*s+h*c,room=Math.ceil(.04*H)
 const fit=Math.min((W-2*b-2)/width,(H-2*b-room-1)/height)
 const scale=fit*zoom/100,x=W*(.5+dx/200),y=(H+room)/2+H*dy/200
 const clipped=x-width*scale/2<b||x+width*scale/2>W-b||
               y-height*scale/2<b||y+height*scale/2>H-b
 return {a,x,y,scale,clipped}
}
function draw(updateSheet=true){
 const [w,h]=val('size').split('x').map(Number)
 const n=Math.min(40,Math.max(1,+val('count'))),cols=Math.min(5,Math.floor(193/(w+3))),cap=cols*Math.floor(280/(h+3))
 const c=$('#photo'),ctx=c.getContext('2d'),W=c.width=Math.round(w*300/25.4),H=c.height=Math.round(h*300/25.4)
 ctx.fillStyle=val('bg');ctx.fillRect(0,0,W,H)
 const b=+val('border'),hint=$('#frameHint')
 if(subject){
  const f=framing(W,H,subject.width,subject.height,b,+val('angle'),+val('zoom'),+val('dx'),+val('dy'))
  ctx.save()
  ctx.translate(f.x,f.y);ctx.rotate(f.a);ctx.scale(f.scale,f.scale)
  ctx.translate(-subject.width/2,-subject.height/2)
  viewMatrix=ctx.getTransform()
  ctx.imageSmoothingQuality='high'
  ctx.filter=`brightness(${val('bright')}%) contrast(${val('contrast')}%)`
  ctx.drawImage(subject,0,0)
  ctx.restore()
  hint.textContent=f.clipped?'Part of the photo is outside the frame. Check the head or click Fit photo.':'Full photo in frame · '+val('zoom')+'% zoom'
  hint.classList.toggle('warning',f.clipped)
 }else{
  hint.textContent=''
  ctx.fillStyle='#597390';ctx.font='26px Segoe UI';ctx.textAlign='center'
  ctx.fillText('Choose a photo',W/2,H/2)
 }
 if(b){ctx.lineWidth=b*2;ctx.strokeStyle=val('line');ctx.strokeRect(0,0,W,H)}
 if(!updateSheet)return
 for(const id of [...adjustments.map(a=>a[1]),'size','count','line','bg'])rememberedFrame[id]=val(id)
 $('#layout').textContent=cols+' per row · '+Math.ceil(n/cap)+' sheet(s) · 300 DPI'+
   (S.studioOnly?'':(' · '+(R[n+' photos']?cash(R[n+' photos']):'Custom price')))
 const src=c.toDataURL('image/jpeg',.8)
 $('#thumbs').style.gridTemplateColumns=`repeat(${cols},1fr)`
 $('#thumbs').innerHTML=`<img width="100%" alt="" src="${src}">`.repeat(Math.min(cap,n))
}
async function outPhoto(format){if(busyPhoto)return toast('Wait for background removal to finish.');if(!subject)throw Error('Choose a photo first.');let printer=val('printer');if(format=='print'&&(!printerList.includes(printer)||!confirm('Print on '+printer+'?')))return
 localStorage.photoPrinter=printer;const d={format,size:val('size'),qty:val('count'),data:$('#photo').toDataURL('image/png').split(',')[1],printer,actual:true,colour:true,paper:'A4',photo:true,duplex:false}
 let r=await api('sheet',d);if(r.file)download(r.file,'Passport-photos.'+format);else toast('Sent to printer')}
