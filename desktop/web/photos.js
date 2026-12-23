// The original image and cutout share a single coordinate system, including edits.
let original, subject, viewMatrix, stroke, photoVersion = 0
let strokes = [], brush = '', busyPhoto = false, rememberedFrame = {}
const providers = {detail:'Offline · Portrait detail',fast:'Offline · Fast',cutout:'Cutout Labs',clear:'Clear Backdrop'}
const adjustments = [
 ['Zoom (%)','zoom',100,40,320],['Brightness','bright',100,50,150],
 ['Horizontal','dx',0,-100,100],['Vertical','dy',0,-100,100],
 ['Contrast','contrast',100,50,150],['Rotation','angle',0,-180,180],
 ['Border (px)','border',3,0,12]
]

function keyPanel(){
 return `<section class="card stack"><h2>Background removal</h2>
 <small>Offline portrait AI needs no key. Each online provider uses its own key, protected by your Windows login.</small>
 ${['cutout','clear'].map(id=>`<div class="stack">
 <div class="between"><b>${providers[id]}</b><a target="_blank" rel="noopener noreferrer" href="${id==='cutout'?'https://www.cutoutlabs.com/account':'https://clearbackdrop.com/api'}">Get API key ↗</a></div>
 ${field('API key',id+'Secret','','password','autocomplete="off" spellcheck="false"')}
 <small role="status" id="${id}Status"></small>
 <div class="inline">${btn('Save key',`updateKey('${id}')`,'key-round','primary')}
 ${id==='cutout'?btn('Check key',`updateKey('cutout','check')`):''}
 ${btn('Forget',`updateKey('${id}','forget')`,'','plain')}</div>
 </div>`).join('<hr>')}
 <small>Check key tests the pasted or saved Cutout Labs key without uploading an image or using photo quota. Save it separately.</small></section>`
}
async function showKeys(){
 const states = await api('photoKeys')
 for (const id of ['cutout','clear']){
  const el = $('#'+id+'Status')
  if(el) el.textContent = states[id]==='environment'?'Managed by a Windows environment variable.':
    states[id]?'Key stored on this PC. Paste a new one to replace it.':'No key saved.'
 }
}
async function updateKey(provider,action='save'){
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
 <div class="photoMethods">
 <label>Background removal<select id="provider" onchange="methodHint()">
 ${Object.entries(providers).map(([id,label])=>`<option value="${id}">${label}</option>`).join('')}
 </select></label>
 <button class="primary" id="removePhoto" onclick="removeBg()">${icon('wand-sparkles')}Remove background</button>
 </div>
 <small id="methodHint" role="status"></small>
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

function methodHint(){
 const method=val('provider')
 $('#methodHint').textContent={
  detail:'Two local passes for hair and edges. No photo upload.',
  fast:'One local pass for slower PCs. No photo upload.',
  cutout:'Online · Uses your Cutout Labs key. Some requests may be retained for up to 7 days.',
  clear:'Online · Uses your separate Clear Backdrop key.'
 }[method]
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
 subject=original;strokes=[];stroke=null
 chooseBrush('')
 for(const input of $('#edit').querySelectorAll('input'))input.value=input.defaultValue
 draw()
}
async function removeBg(){
 if(!original)return toast('Choose a photo first.')
 if(busyPhoto)return toast('Please wait for the current request.')
 const provider=val('provider'),online=['cutout','clear'].includes(provider)
 const ticket=photoVersion,button=$('#removePhoto'),hint=$('#methodHint')
 if(strokes.length&&!confirm('Replace manual brush edits with a new cutout from the original?'))return
 busyPhoto=true;button.disabled=true
 try{
  if(online){
   const keys=await api('photoKeys')
   if(ticket!==photoVersion||!button.isConnected||provider!==val('provider'))return
   if(!keys[provider])throw Error('Add your '+providers[provider]+' key in API settings.')
   const note=provider==='cutout'?' Some requests may be kept for up to 7 days.':''
   if(!confirm('Upload this photo to '+providers[provider]+' for background removal? This uses your quota.'+note+' Continue only with permission.'))return
  }
  hint.textContent=online?'Waiting for '+providers[provider]+'…':'Processing on this PC…'
  const {mask}=await api('remove',{provider,consent:online,image:original.toDataURL('image/png').split(',')[1]})
  const matte=await img('data:image/png;base64,'+mask)
  if(ticket!==photoVersion||!button.isConnected||provider!==val('provider'))return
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
 }catch(e){if(ticket===photoVersion&&button.isConnected)hint.textContent=e.message}
 finally{
  busyPhoto=false;button.disabled=false
  if(button.isConnected&&(ticket!==photoVersion||provider!==val('provider')))methodHint()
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
