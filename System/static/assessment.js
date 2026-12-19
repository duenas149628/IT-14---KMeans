const form = document.querySelector('.questionnaire')
const calc = document.getElementById('calculator')
const preview = document.getElementById('preview')
const applied = document.getElementById('applied')
const boxes = ['weeks','weekly','daily'].map(id => document.getElementById(id))
function estimate(){
 const [weeks,weekly,daily] = boxes.map(box=>box.valueAsNumber)
 let message = ''
 const days = Math.round(weeks*weekly)
 const clicks = Math.round(days*daily)
 if(boxes.some(box=>!box.value)) message='Example: 16 weeks × 3 days = 48 active days. 48 days × 10 clicks = 480 clicks.'
 else if(boxes.some(box=>!box.validity.valid)) message='Use whole weeks, 0–7 days per week and a nonnegative number of clicks.'
 else if((weekly>0 && (daily<1 || !days)) || (weekly===0 && daily!==0)) message='Each active day needs at least one click. If you never accessed the course, enter 0 for both averages.'
 else if(!Number.isSafeInteger(clicks)||clicks>999999999||weeks>999999999) message='Those totals are too large. Check your weeks and daily clicks.'
 preview.textContent=message || (weeks+' weeks × '+weekly+' days ≈ '+days+' active days. '+days+' days × '+daily+' clicks ≈ '+clicks+' clicks. Totals round to whole numbers.')
 return message ? null : {days, clicks}
}
boxes.forEach(box=>box.addEventListener('input',estimate))
calc.onsubmit=event=>{
 event.preventDefault()
 const result=estimate()
 if(!result)return
 form.elements.days.value=result.days
 form.elements.clicks.value=result.clicks
 form.elements.estimated.checked=true
 dialog.close()
 applied.textContent='Estimates applied. Review both totals before continuing.'
 form.elements.days.focus()
}
function rates(){
 const [n,s,t]=['required','submitted','ontime'].map(k=>form.elements[k].valueAsNumber)
 let message='Enter your three assessment counts to check your rates. For example, 8 of 10 completed is 80%, and 6 of 8 on time is 75%.'
 if(n===0||s===0)message='You need at least one required task and one graded submission.'
 else if(s>n)message='Submitted tasks cannot exceed required tasks.'
 else if(t>s)message='On-time submissions cannot exceed all submissions.'
 else if([n,s,t].every(v=>Number.isInteger(v)&&v>=0))
  message='Completion '+s+' / '+n+' = '+(100*s/n).toFixed(2)+'% · On time '+t+' / '+s+' = '+(100*t/s).toFixed(2)+'%'
 document.getElementById('rates').hidden=message.startsWith('Enter your')
 document.getElementById('rates').textContent=message
}
form.addEventListener('input',event=>{
 if(['days','clicks','estimated'].includes(event.target.name))applied.textContent=''
 rates()
})
estimate()
rates()

const dialog=document.getElementById('estimateBox')
const steps=[...form.querySelectorAll('.stage')]
const next=document.getElementById('continue')
const back=document.getElementById('back')
const issue=document.getElementById('issue')
let current=0
document.getElementById('openCalc').onclick=()=>dialog.showModal()
document.getElementById('cancel').onclick=()=>dialog.close()
function showStep(n){
 current=n
 issue.textContent=''
 steps.forEach((step,i)=>step.hidden=i!==n)
 document.querySelectorAll('.steps li').forEach((li,i)=>{
  li.classList.toggle('done',i<n)
  if(i===n)li.setAttribute('aria-current','step')
  else li.removeAttribute('aria-current')
 })
 document.getElementById('position').textContent='Step '+(n+1)+' of 3'
 back.hidden=n===0
 next.textContent=n===2?'See my profile →':'Continue →'
 steps[n].querySelector('h2').focus({preventScroll:true})
 window.scrollTo(0,0)
}
back.onclick=()=>showStep(current-1)
form.addEventListener('input',()=>issue.textContent='')
form.onsubmit=e=>{
 const inputs=[...steps[current].querySelectorAll('input')]
 for(const input of inputs){
  if(!input.reportValidity())return false
 }
 const v=k=>form.elements[k].valueAsNumber
 let msg=''
 if(!current&&!form.elements.period.value.trim())msg='Enter your course and term.'
 if(current===1&&(v('days')>v('clicks')||(!v('days')&&v('clicks'))))msg='Allow at least one click per active day. For no activity, enter 0 in both fields.'
 if(current===2&&(v('ontime')>v('submitted')||v('submitted')>v('required')))msg='Check your task counts above.'
 if(msg){issue.textContent=msg;return false}
 if(current<2){showStep(current+1);return false}
 return true
}