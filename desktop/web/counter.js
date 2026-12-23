// The shop and its ledger use India Standard Time, regardless of the PC's timezone.
const indiaHour = new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Kolkata',hour:'2-digit',hourCycle:'h23'})
const indiaDate = new Intl.DateTimeFormat('en-IN',{timeZone:'Asia/Kolkata',day:'numeric',month:'short',weekday:'short'})
const indiaTime = new Intl.DateTimeFormat('en-IN',{timeZone:'Asia/Kolkata',hour:'numeric',minute:'2-digit',hour12:true})
function greeting(date){
 const hour=Number(indiaHour.format(date))
 if(hour<5||hour>=22)return 'Good night'
 return hour<12?'Good morning':hour<17?'Good afternoon':'Good evening'
}
function tickClock(date=new Date()){
 const clock=$('#istClock'),welcome=$('#welcome'),day=$('#istDay')
 if(clock)clock.textContent=indiaTime.format(date).toUpperCase()+' IST'
 if(day)day.textContent=indiaDate.format(date)
 if(welcome)welcome.textContent=greeting(date)+'!'
}

let cashState=null,cashRequest=0
function cashPanel(){
 if(S.practice||S.studioOnly||!cashState)return ''
 const enabled=cashState.enabled, next=new Date((cashState.next||0)*1000)
 const label=!enabled?'Paused':cashState.due?'Cash check due now':
  'Next check · '+indiaDate.format(next)+' at '+indiaTime.format(next).toUpperCase()+' IST'
 return `<section class="card between"><div><h2>Cash reminder</h2><p>${label}</p>
 <small>Every six hours while the shop service runs. Closed days are skipped.</small></div>
 ${btn(enabled?'Pause reminders':'Resume reminders',enabled?"checkCash('disable')":"checkCash('enable')",'bell')}</section>`
}
async function checkCash(action=''){
 if(!S||S.practice||S.studioOnly)return
 const token=++cashRequest
 const state=await api('cashCheck',{action,expected:cashState?.due,focused:document.hasFocus()&&!document.hidden})
 if(token!==cashRequest)return
 const slot=$('#cashAlert'),panel=$('#cashPanel')
 const changed=state.due!==cashState?.due||state.next!==cashState?.next||state.enabled!==cashState?.enabled
 cashState=state
 if(!changed)return
 slot.hidden=!state.due
 slot.innerHTML=state.due?`<div class="between"><div><b>Have you recorded your cash sales?</b>
 <p>Check the ledger and add any missing cash entries.</p></div><div class="inline">
 ${btn('Enter cash','sale()','banknote','primary')}
 ${btn('All recorded',"checkCash('done')",'check')}
 ${btn('In 15 min',"checkCash('later')",'','plain')}</div></div>`:''
 if(panel)panel.innerHTML=cashPanel()
}
let tipBusy=false
async function growBusiness(){
 if(tipBusy)return
 tipBusy=true
 try{
  const idea=await api('growthTip')
  const context=idea.sales?`<p class="tipContext">You recorded ${idea.sales} ${esc(idea.category)} sale${idea.sales===1?'':'s'} in the last 30 days.</p>`:''
  pop('How to grow my business',`<div class="growthIdea">
  <small>Uttam Nagar, Delhi · Idea ${idea.number} of ${idea.total}</small>
  <h2>${esc(idea.topic)}</h2>
  <p id="ideaText">${esc(idea.tip)}</p>${context}</div>
  <div class="between">${btn('Remind me', 'saveIdea()', 'bell')}
  ${btn('Next tip','growBusiness()','arrow-right','primary')}</div>`)
 }finally{tipBusy=false}
}
function saveIdea(){
 const idea=$('#ideaText').textContent
 modal.close()
 addReminder(idea)
}
function startCounter(){
 tickClock()
 if(S.studioOnly)return
 checkCash()
 setInterval(tickClock,1000)
 window.addEventListener('pageshow',()=>tickClock())
 window.addEventListener('focus',()=>tickClock())
 setInterval(()=>{if(!document.hidden)checkCash()},15000)
 document.addEventListener('visibilitychange',()=>{if(!document.hidden){tickClock();checkCash()}})
}
