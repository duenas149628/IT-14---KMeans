const $=id=>document.getElementById(id), text=(id,v)=>$(id).textContent=v
const names=['Previous attempts','Active days','Resource clicks','Score / 100','Completion %','On time %']
const colors=['#b3375b','#3676bb','#00867b','#d68a26','#7857bb']
let data,r,version=0
const fmt=n=>n.toLocaleString('en-US',{maximumFractionDigits:2}), pct=n=>fmt(n*100)+'%'
const avg=(rows,i)=>rows.reduce((s,x)=>s+x[i],0)/rows.length
const display=(n,i)=>fmt(n)+(i>=4?'%':'')
function table(id,head,rows){
 const t=document.createElement('table')
 for(const line of [head,...rows]){
  const tr=t.insertRow()
  for(const value of line){const cell=document.createElement(line===head?'th':'td');cell.textContent=value;tr.append(cell)}
 }
 $(id).replaceChildren(t)
}
function chart(id,traces,x,y){
 const axis={gridcolor:'#edf1f6',automargin:true,zeroline:false}
 Plotly.react(id,traces,{height:id==='scatter'?385:310,margin:{t:12,l:48,r:12,b:48},font:{family:'Segoe UI',color:'#465977'},
 xaxis:{...axis,title:{text:x}},yaxis:{...axis,title:{text:y}},showlegend:traces.length>1 && id!=='scatter',
 legend:{orientation:'h',y:1.02,yanchor:'bottom'},colorway:colors},{responsive:true,displayModeBar:false,scrollZoom:false})
}
function teach(box,title,detail,label,action){
 const heading=document.createElement('h2'),body=document.createElement('p'),button=document.createElement('button')
 heading.textContent=title
 body.textContent=detail
 button.type='button'
 button.className='light'
 button.textContent=label
 button.title=detail
 button.onclick=action
 box.classList.add('lesson')
 box.hidden=false
 box.replaceChildren(heading,body,button)
}
const welcome=document.createElement('section')
$('results').before(welcome)
welcome.setAttribute('aria-live','polite')
welcome.textContent='Opening saved models…'
function firstRun(){
 if($('train').hidden){
  teach(welcome,'Waiting for a trained model','An administrator needs to train the first model. Check again after training finishes.','Check for models',()=>historyList().catch(showProblem).finally(controls))
  return
 }
 teach(welcome,'Discover your first learner groups',
 'Use the included OULAD data or upload a CSV. Choose Apriori or FP-Growth, then select Train model. When training finishes, compare completion and on-time rates to see whether missed work or late work needs attention.',
 'Review training settings',()=>{$('source').focus();$('train').scrollIntoView({block:'center'})})
}
function render(){
 const i=+$('indicator').value,g=+$('group').value
 const rows=data.points.filter(p=>(!g||p[6]===g)&&(!$('min').value||p[i]>=+$('min').value)&&(!$('max').value||p[i]<=+$('max').value))
 text('context','Run #'+data.id+' · '+data.source+' · '+fmt(rows.length)+' of '+fmt(data.n_records)+' enrollments. Cards and charts use the selection. Each enrollment counts equally. Completion uses required work. On time uses submitted work.')
 if(!rows.length){
  const reversed=$('min').value && $('max').value && +$('min').value>+$('max').value
  const values=data.points.filter(p=>!g||p[6]===g).map(p=>p[i])
  const range=display(Math.min(...values),i)+' to '+display(Math.max(...values),i)
  teach($('empty'),reversed?'Minimum is higher than maximum':'No enrollments match these limits',
   (reversed?'Swap the limits or clear them. ':'Try a wider range. ')+names[i]+' ranges from '+range+' in '+(g?$('group').selectedOptions[0].text:'this run')+'. Clearing limits keeps your group and indicator.',
   'Clear limits',()=>{$('min').value=$('max').value='';render();$('min').focus()})
 }
 $('empty').hidden=!!rows.length;$('selection').hidden=!rows.length
 if(!rows.length)return
 const groups=colors.map((color,j)=>{
  const a=rows.filter(p=>p[6]===j+1)
  const profile=r.profiles['PCA-5'].find(x=>x.group===j+1)
  return {color,a,name:profile.label,description:profile.description,means:names.map((_,k)=>avg(a,k))}
 }).filter(o=>o.a.length)
 const labels=groups.map(o=>o.name.split(' ').join('<br>'))
 $('groupGuide').replaceChildren(...groups.map(o=>{
  const p=document.createElement('p')
  p.style.borderLeft='4px solid '+o.color
  p.style.paddingLeft='10px'
  p.textContent=o.name+' · '+o.description
  return p
 }))
 $('metrics').replaceChildren()
 ;['Enrollments',...names.slice(1)].forEach((label,k)=>{
  const card=document.createElement('article'),v=document.createElement('strong')
  card.textContent=k?'Avg. '+label.toLowerCase():label
  v.textContent=k?display(avg(rows,k),k):fmt(rows.length);card.append(v);$('metrics').append(card)
 })
 const legend=document.createElement('div')
 legend.className='scatter-key'
 for(const o of groups){
  const label=document.createElement('span')
  label.style.borderColor=o.color
  label.textContent=o.name
  legend.append(label)
 }
 text('note','First two components · '+pct(r.variance[1].cumulative)+' of training variation · up to 800 dots per group')
 if(r.retained===1)text('note','Only PC1 was retained. Points are shown along a single axis.')
 $('note').append(legend)
 chart('scatter',groups.map(o=>{
  const sample=o.a.filter((_,j)=>j%Math.ceil(o.a.length/800)===0)
  return {name:o.name,type:'scatter',mode:'markers',x:sample.map(p=>p[7]),y:sample.map(p=>p[8]),marker:{color:o.color,size:5,opacity:.55}}
 }),'PC1',r.retained===1?'Single component':'PC2')
 function bars(id,values,title){chart(id,[{type:'bar',x:labels,y:values,marker:{color:groups.map(o=>o.color)}}],'Group',title)}
 bars('sizes',groups.map(o=>o.a.length),'Enrollments')
 bars('compare',groups.map(o=>+o.means[i].toFixed(3)),names[i])
 text('compareTitle',names[i]+' by group')
 chart('hist',[{type:'histogram',x:rows.map(p=>p[1]),marker:{color:'#3676bb'},nbinsx:22}],'Active days','Enrollments')
 table('groups',['Group','Records',...names],groups.map(o=>[o.name,fmt(o.a.length),...o.means.map(display)]))
 const tips=[['Track unfinished tasks with a weekly checklist.','Keep a weekly checklist to maintain coverage.'],['Set reminders before deadlines.','Keep using early reminders for the next course.']]
 $('insights').replaceChildren(...[4,5].map((k,j)=>{
  const o=groups.reduce((a,b)=>a.means[k]<b.means[k]?a:b),v=o.means[k],base=r.mean[k]
  const p=document.createElement('p')
  p.textContent='The '+o.name+' group averages '+fmt(v)+'% '+(j?'on-time submission':'completion')+' versus '+fmt(base)+'% across the full run. '+(v<base?(j?'Late work is more common here. ':'More required work goes unfinished here. '):'This meets or exceeds the overall average. ')+tips[j][+(v>=base)]
  return p
 }))
}
function readable(s){r.features.forEach((f,i)=>s=s.replaceAll(f,names[i]));return s}
function patterns(){
 const rules=r.rules.filter(x=>!$('ruleFilter').selectedIndex||!x.antecedents.includes('&'))
 text('summary',data.algorithm+' · Full run · '+r.itemsets+' frequent patterns · '+rules.length+' of '+r.rules.length+' rules · '+r.mining_seconds.toFixed(3)+' s mining time · Minimums 5% support, 60% confidence, 1.1 lift')
 $('rules').classList.remove('lesson')
 table('ranges',['Indicator','Low','High'],Object.keys(r.ranges.lower).map(f=>{
  const lo=r.ranges.lower[f],hi=r.ranges.upper[f]
  return [readable(f),(lo===hi?'< ':'≤ ')+lo,(lo===hi?'> ':'≥ ')+hi]
 }))
 if(!rules.length){
  if(r.rules.length)teach($('rules'),'These patterns combine multiple conditions',
   'The single-condition filter hides every rule. Show all patterns to see which pairs of behaviors appear together.',
   'Show all patterns',()=>{$('ruleFilter').selectedIndex=0;patterns();$('ruleFilter').focus()})
  else teach($('rules'),'No patterns met all three thresholds',
   'No rule reached the required support, confidence and lift together. This does not rule out a relationship. Compare group averages for differences in study habits instead.',
   'Compare groups',()=>{reset();$('profiles').scrollIntoView()})
  return
 }
 table('rules',['When present','Also observed','Support','Confidence','Lift'],rules.map(x=>[readable(x.antecedents),readable(x.consequents),pct(x.support),pct(x.confidence),fmt(x.lift)]))

}
function candidateMeans(){
 const profiles=r.profiles[$('configuration').value]
 table('candidate',['Group','Records',...names],profiles.map(o=>[o.group,fmt(o.enrollments),...r.features.map((f,i)=>display(o[f],i))]))
}
$('configuration').onchange=candidateMeans
function evaluateRun(){
 $('configuration').replaceChildren(...r.evaluation.map(e=>new Option((e.view==='PCA'?'With PCA':'Without PCA')+' · K = '+e.k,e.view+'-'+e.k)))
 $('configuration').value='PCA-5'
 candidateMeans()
 const axes=['Attempts','Days','Clicks','Score','Completion','On time']
 table('spread',['Input','Min','Median','Mean','Max','Std. dev.'],r.distribution.map((row,i)=>[names[i],...['min','50%','mean','max','std'].map(k=>fmt(row[k]))]))
 Plotly.react('heat',[{type:'heatmap',x:axes,y:axes,z:r.correlation,zmin:-1,zmax:1,
  colorscale:[[0,'#f9b9c6'],[.5,'#f5f7fa'],[1,'#6bc2b6']],showscale:false,
  hoverongaps:false,hovertemplate:'%{y} and %{x}: %{z:.3f}<extra></extra>',
  texttemplate:'%{z:.2f}',textfont:{size:10,color:'#122642'}}],
  {height:365,margin:{t:20,b:80,l:80,r:5},xaxis:{tickangle:-45},yaxis:{autorange:'reversed'}},
  {responsive:true,displayModeBar:false})
 const series=['PCA','Standardized'].map(view=>r.evaluation.filter(e=>e.view===view))
 for(const [id,key,title] of [['elbow','inertia','Within-group squared distance'],['sil','silhouette','Mean silhouette']]){
 chart(id,series.map(a=>({name:a[0].view,x:a.map(e=>e.k),y:a.map(e=>e[key]),mode:'lines+markers'})),'Groups (K)',title)
 }
 const best=series[0].reduce((a,b)=>a.silhouette>b.silhouette?a:b),five=series[0].find(e=>e.k===5)
 text('check','Dashboard K = 5 is the project default. This run peaks with PCA at K = '+best.k+' ('+best.silhouette.toFixed(5)+'). At K = 5, '+fmt(five.negative_pct)+'% of records are closer on average to another group. Overlap limits individual interpretation. Look for diminishing gains within each elbow curve. Higher silhouette means clearer separation, measured on the same six standardized indicators.')
 const baseline=series[1].find(e=>e.k===5)
 const compare=best.k===5?'Five groups give the highest PCA silhouette here.':'Five groups are retained for consistency with the original OULAD model. Review the higher-scoring alternative before interpreting this upload.'
 $('check').append(' '+compare+' Without PCA, K = 5 scores '+baseline.silhouette.toFixed(5)+'. The absolute difference is '+Math.abs(five.silhouette-baseline.silhouette).toFixed(5)+'. From K = 4 to 5, PCA inertia falls '+fmt(five.drop_pct)+'%, then '+fmt(series[0].find(e=>e.k===6).drop_pct)+'% from 5 to 6. Compare the group averages below before choosing a study priority.')
 table('scores',['Input','K','Inertia','Silhouette','Smallest','Largest'],r.evaluation.map(e=>[e.view,e.k,fmt(e.inertia),e.silhouette.toFixed(5),e.smallest,e.largest]))
 const keys=Object.keys(r.loadings.PC1).sort((a,b)=>Math.abs(r.loadings.PC1[b])-Math.abs(r.loadings.PC1[a]))
 text('pca',r.retained+' components retain '+pct(r.variance[r.retained-1].cumulative)+' of variation (target ≥90%). Strongest PC1 correlation: '+readable(keys[0])+'.')
 chart('variance',[{type:'bar',x:r.variance.map(v=>v.index),y:r.variance.map(v=>100*v.cumulative)}],'Component','Cumulative variance (%)')
 table('loads',['Indicator','PC1 correlation'],keys.map(f=>[readable(f),r.loadings.PC1[f]?.toFixed(3)??'Constant']))
}

async function api(url,options){
 const response=await fetch(url,options)
 if(!response.headers.get('Content-Type')?.includes('json'))throw Error('Check Flask and MySQL, then try again.')
 const value=await response.json()
 if(!response.ok)throw Error(value.error)
 return value
}
function reset(){ $('group').value=0;$('min').value=$('max').value='';$('indicator').value=3;render() }
async function load(){
 const id=++version
 text('problem','')
 $('results').hidden=true;welcome.hidden=false;welcome.replaceChildren('Loading the selected run…')
 try{
  const row=await api('/api/dashboard/'+$('runs').value)
  if(id!==version)return
  welcome.hidden=true;data=row;r=row.results
  const profiles=r.profiles['PCA-5']
  for(const p of profiles){
   p.label=p.name+(profiles.filter(x=>x.name===p.name).length>1?' ('+p.group+')':'')
   $('group').options[p.group].text=p.label
  }
  $('results').hidden=false
  reset();patterns();if($('technical').open)evaluateRun()
 }catch(e){throw e}
}
async function historyList(selected){
 const runs=await api('/api/runs')
 $('runs').replaceChildren(...runs.map(x=>new Option('#'+x.id+' · '+x.algorithm+' · '+x.source,x.id)))
 if(selected)$('runs').value=selected
 if(runs.length)await load();else firstRun()
}
let training=false
function feedback(kind,title,help){
 $('feedback').hidden=false
 $('feedback').className=kind
 text('status',title)
 text('guidance',help)
 text('count','')
 $('meter').hidden=kind!=='working'
 $('next').hidden=true
}
function controls(){
 if($('train').hidden){
  $('runs').disabled=!$('runs').options.length
  return
 }
 const file=$('file').files[0]
 const missing=$('source').selectedIndex && (!file?'Choose a CSV file or switch to IT14_OULAD.csv.':
 !/\.csv$/i.test(file.name)?'Select a file ending in .csv.':
 !file.size?'This CSV is empty. Choose one with column headers and enrollment records.':
 file.size>=4194304?'Choose a CSV smaller than 4 MiB.':'')
 $('run').disabled=training||!!missing
 for(const id of ['algo','file','source'])$(id).disabled=training
 $('runs').disabled=training||!$('runs').options.length
 for(const id of ['run','source','algo','file','runs']){
  const el=$(id)
  el.setAttribute('aria-describedby',el.dataset.hint+(el.disabled?' guidance':''))
 }
 if(training)return
 if(missing)feedback('warning','Choose a valid training file',missing+' Training is unavailable until the file is ready.')
 else if(!$('runs').options.length && !$('problem').textContent)feedback('warning','Saved model is unavailable','This list becomes available after your first successful training run.')
 else if($('feedback').className==='warning')$('feedback').hidden=true
}
$('runs').onchange=()=>{$('feedback').hidden=true;load().catch(showProblem)}
$('source').onchange=()=>{
 $('file').hidden=!$('source').selectedIndex
 $('uploadBox').hidden=$('file').hidden
 if($('csvHelp'))$('csvHelp').hidden=$('file').hidden
 $('file').required=!$('file').hidden
 controls()
}
$('file').onchange=controls
$('checkRun').onclick=()=>{$('technical').open=true}
function showProblem(e){
 if($('results').hidden && (!welcome.querySelector('button') || !training)){
  teach(welcome,'Saved results could not be opened',
   'Check that Flask and Laragon MySQL are running. Retry to reopen saved results without training again. If the source CSV changed, select it and train a new model.',
   'Retry loading results',()=>{text('problem','');historyList().catch(showProblem).finally(controls)})
 }
 text('problem',e instanceof TypeError?'Connection interrupted. Check Flask and MySQL, then reload saved models before retrying.':e.message)
}
$('train').onsubmit=async event=>{
 event.preventDefault()
 if($('run').disabled)return
 const form=new FormData()
 form.append('algorithm',$('algo').value)
 if(!$('file').hidden)form.append('file',$('file').files[0])
 if(!$('runs').options.length)welcome.hidden=true
 training=true
 text('problem','')
 feedback('working','Starting training…','Training can take several minutes. Model controls are locked to prevent duplicate runs. Keep this tab open. Any results below are from the previous run.')
 controls()
 $('meter').removeAttribute('value')
 const controller=new AbortController()
 async function poll(){
  try{
   const state=await api('/api/training-progress',{signal:controller.signal,cache:'no-store'})
   if(controller.signal.aborted)return
   if(state.active){
    $('meter').value=state.step
    text('count',state.step+' / 18 steps complete')
    text('status',state.message)
   }
  }catch{
   if(!controller.signal.aborted)text('status','Progress unavailable. Waiting for Flask to confirm the result…')
  }
  if(!controller.signal.aborted)setTimeout(()=>{if(!controller.signal.aborted)poll()},1000)
 }
 let saved
 try{
  const request=api('/api/runs',{method:'POST',headers:{'X-IT14':'train'},body:form})
  setTimeout(()=>{if(!controller.signal.aborted)poll()},400)
  saved=await request
  controller.abort()
  $('meter').value=18
  text('count','18 / 18 steps complete')
  text('status','✓ Saved run #'+saved.id+' · Opening dashboard…')
  await historyList(saved.id)
  feedback('success','✓ Training complete · Run #'+saved.id+' saved',fmt(data.n_records)+' enrollments analyzed. Compare group averages below, then review patterns and model quality. You can reopen this run from Saved model.')
  $('next').hidden=false
 }catch(e){
  feedback('error',saved?'✓ Run #'+saved.id+' saved, but results could not load':'Training could not be confirmed',saved?'Refresh the dashboard and choose this run from Saved model.':'Check the message below before trying again. Previous saved models are still available.')
  showProblem(e)
 }finally{controller.abort();training=false;if(!$('runs').options.length && welcome.hidden)firstRun();controls()}
}
names.forEach((n,i)=>$('indicator').add(new Option(n,i)))
colors.forEach((_,j)=>$('group').add(new Option('Group '+(j+1),j+1)))
for(const id of ['group','min','max'])$(id).onchange=render
$('indicator').onchange=()=>{$('min').value=$('max').value='';render()}
$('reset').onclick=reset
$('ruleFilter').onchange=patterns
$('technical').ontoggle=()=>{if($('technical').open)evaluateRun()}
document.querySelector('.subnav a[href="#evaluation"]').onclick=()=>{$('technical').open=true}
historyList().catch(showProblem).finally(controls)


// Keep hints outside the chart containers and scrolling tables.
function setupHints(){
 const hints={
  '.subnav a[href="#overview"]':'Return to the enrollment summary.',
  'a[href="#profiles"]':'Compare the average study habits of the selected groups.',
  'a[href="#patterns"]':'See which behaviors often occur together in the full dataset.',
  'a[href="#evaluation"]':'Compare 2 to 8 groups and see how much variation PCA keeps.',
  '#runs':'Open saved results without waiting for a new training run.',
  '#source':'Use the prepared OULAD records or choose your own CSV for the next run.',
  '#file':'Choose a CSV with the six required columns listed below.',
  '#algo':'Choose how to find common behavior patterns. Both methods use the same thresholds.',
  '#run':'Train and save a new model. Checking all 14 configurations can take several minutes.',
  '#group':'Show one group in the cards, charts and study priorities. Model scores stay unchanged.',
  '#indicator':'Choose what to compare across groups. Changing this clears both limits.',
  '#min':'Include values at or above this number. Leave blank for no lower limit.',
  '#max':'Include values at or below this number. Leave blank for no upper limit.',
  '#reset':'Show all enrollments again and restore the score comparison.',
  '#ruleFilter':'Choose Single condition to see rules that start with just one behavior.',
  '#patterns summary':'See what support, confidence and lift mean and how the ranges were set.',
  '#technical summary':'Show or hide the elbow curves, silhouette scores and PCA results.',
  'footer a':'Visit the original OULAD dataset and its documentation.',
  '#csvHelp summary':'Check the six column names your CSV must contain.'
 }
 let timer,active
 function hide(){
  clearTimeout(timer)
  if(active)active.hidden=true
  active=null
 }
 for(const [selector,message] of Object.entries(hints)){
  const el=document.querySelector(selector)
  if(!el)continue
  const tip=document.createElement('div')
  tip.id='hint-'+document.querySelectorAll('.control-tip').length
  tip.className='control-tip'
  tip.setAttribute('role','tooltip')
  tip.textContent=message
  tip.hidden=true
  document.body.append(tip)
  el.dataset.hint=tip.id
  el.setAttribute('aria-describedby',tip.id)
  function show(){
   hide()
   timer=setTimeout(()=>{
    tip.textContent=el.disabled?$('guidance').textContent:message
    const box=el.getBoundingClientRect()
    if(!box.width)return
    active=tip
    tip.hidden=false
    const left=box.left+(box.width-tip.offsetWidth)/2
    tip.style.left=Math.max(10,Math.min(left,document.documentElement.clientWidth-tip.offsetWidth-10))+'px'
    const above=box.top-tip.offsetHeight-9
    tip.style.top=(above>document.querySelector('header').offsetHeight?above:box.bottom+9)+'px'
   },350)
  }
  el.addEventListener('pointerenter',e=>{if(e.pointerType==='mouse')show()})
  el.addEventListener('focus',()=>{if(el.matches(':focus-visible'))show()})
  for(const event of ['pointerleave','blur','click','input'])el.addEventListener(event,hide)
 }
 document.addEventListener('keydown',e=>{if(e.key==='Escape')hide()})
 window.addEventListener('scroll',hide,true)
 window.addEventListener('resize',hide)
}
setupHints()

document.querySelectorAll('.subnav a:not([href="#overview"])').forEach(link=>{
 link.addEventListener('click',event=>{
  if(!$('results').hidden)return
  event.preventDefault()
  ;(welcome.hidden?$('feedback'):welcome).scrollIntoView({block:'center'})
 },true)
})

// Support pages served from Flask's existing template cache.
const brandTitle=document.querySelector('nav > b')
if(brandTitle && !brandTitle.querySelector('a')){
 const home=document.createElement('a')
 home.className='brand'
 home.href='#overview'
 home.title='Back to the top'
 home.setAttribute('aria-label','CourseLens - back to the top')
 home.append(...brandTitle.childNodes)
 brandTitle.append(home)
}
