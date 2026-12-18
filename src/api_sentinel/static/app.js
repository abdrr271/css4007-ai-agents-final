const $ = id => document.getElementById(id)
const paths = {
 book:'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14',
 download:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
 alert:'M12 3 1 21h22ZM12 10v4m0 3v.1',
 shield:'M12 2 3 6v6q0 6 9 10 9-4 9-10V6ZM8 12l3 3 5-6',
 play:'M6 3v18l14-9Z',
 pulse:'M2 12h5l3-9 4 18 3-9h5',
 file:'M5 2h10l4 4v16H5ZM9 11h6m-6 5h6',
 plan:'M3 6l2 2 4-5m3 4h9M3 16l2 2 4-5m3 4h9',
 read:'M4 7h16l-4-4m4 14H4l4 4',
 check:'M3 12l6 6L21 5'
}
function icon(el,name,size=17){
 const ns='http://www.w3.org/2000/svg', svg=document.createElementNS(ns,'svg'), path=document.createElementNS(ns,'path')
 for(const [key,val] of Object.entries({width:size,height:size,viewBox:'0 0 24 24',fill:name==='play'?'currentColor':'none',stroke:'currentColor','stroke-width':1.8,'stroke-linecap':'round','stroke-linejoin':'round'}))svg.setAttribute(key,val)
 path.setAttribute('d',paths[name]);svg.append(path);el.append(svg)
}
document.querySelectorAll('[data-icon]').forEach(el=>icon(el,el.dataset.icon,el.dataset.icon==='book'?24:17))
function landscape(){
 const c=document.querySelector('canvas'), w=c.clientWidth,h=c.clientHeight
 c.width=w*2;c.height=h*2
 const ctx=c.getContext('2d');ctx.scale(2,2)
 for(let j=0;j<42;j++){
  ctx.beginPath()
  for(let x=0;x<=w;x+=2){
   const u=x/w, y=h*(.42+.017*j+.17*Math.sin(11*u+j*.066)+.08*Math.sin(17*u-j*.083)-.35*u)
   ctx.lineTo(x,y)
  }
  const gradient=ctx.createLinearGradient(0,0,w,0)
  gradient.addColorStop(0,'#93ef5400');gradient.addColorStop(.42,'#93ef5411');gradient.addColorStop(.8,'#baff7799');gradient.addColorStop(1,'#baff7744')
  ctx.strokeStyle=gradient;ctx.lineWidth=.8;ctx.stroke()
 }
}
landscape();window.addEventListener('resize',landscape)
const labels={cross_user_order:'Cross-user order access',admin_role:'Administrator access',anonymous_order:'Anonymous order access',profile_fields:'Profile fields',public_book:'Public book',owner_order:'Read order as owner',other_user_order:'Read order as another user',admin_stats:'Read statistics as admin',user_stats:'Read statistics as user',user_profile:'Read user profile'}
const pretty=key=>labels[key]||key
const names={parse_openapi:['file','Inspect OpenAPI specification'],update_plan:['plan','Create assessment plan'],test_endpoint:['read','Read sample'],check_security_rules:['shield','Evaluate policy'],generate_report:['check','Generate report']}
let config,mode='vulnerable',current,busy=false
const runs=[]
function put(parent,tag,text,cls=''){
 const node=document.createElement(tag);node.textContent=text;node.className=cls;parent.append(node);return node
}
function tab(report){
 $('log').hidden=report;$('report').hidden=!report
 $('results').classList.toggle('active',report);$('trace').classList.toggle('active',!report)
}
$('trace').onclick=()=>tab(false);$('results').onclick=()=>tab(true)
function row(step){
 const [symbol,title]=names[step.tool]||['alert','Rejected action']
 const args=step.arguments, obs=step.observation, check=step.check
 let label=title, badge='Done', color=''
 if(!step.ok){badge='Blocked';color='bad'}
 else if(obs){label=pretty(args.sample_id);badge='HTTP '+obs.status_code}
 else if(check){label=pretty(check.check_id);badge={pass:'Passed',fail:'Violation',inconclusive:'Inconclusive'}[check.outcome];color={pass:'ok',fail:'bad',inconclusive:'warn'}[check.outcome]}
 else if(args.check_ids){const revised=args.evidence_ids.length>0;label=revised?'Revise assessment plan':title;badge=revised?'Replanned':'Planned';color='ok'}
 const detail=put($('log'),'details',''), summary=put(detail,'summary','')
 icon(put(summary,'span','',symbol==='plan'?'node plan':'node'),symbol,15)
 put(summary,'span',label);put(summary,'span',badge,'tag '+color)
 const info={turn:step.turn,tool:step.tool,arguments:args,observation:obs,check,error:step.error}
 put(detail,'pre',JSON.stringify(info,null,2))
}
function refreshHistory(){
 $('history').textContent='History'+(runs.length?' ('+runs.length+')':'')
}
function begin(source,env,goal){
 current={source,mode:env,goal,actions:[]}
 $('runTitle').textContent=source==='live'?'Live assessment':'Recorded run'
 $('context').textContent='Bookstore API  /  '+env+'  /  '+(source==='live'?config.model:'OpenRouter replay')
 $('log').replaceChildren();$('report').replaceChildren()
 $('status').className='running';$('status').textContent='Running'
 $('foot').textContent=source==='live'?'Waiting for the model…':'Replaying recorded actions…'
 $('download').disabled=true;$('results').disabled=true
 for(const id of ['calls','time','tokens','count'])$(id).textContent='—'
 $('count').className=''
 tab(false)
}
function append(step){
 current.actions.push(step);row(step);$('calls').textContent=current.actions.length
 $('log').scrollTop=$('log').scrollHeight
 $('foot').textContent='Turn '+step.turn+' · '+step.tool+' · '+(step.ok?'done':'rejected')
}
function finish(end){
 Object.assign(current,end)
 const report=end.report, panel=$('report'), status=end.execution_status
 $('calls').textContent=current.actions.length
 $('status').className=status;$('status').textContent=status[0].toUpperCase()+status.slice(1)
 $('tokens').textContent=end.total_tokens?.toLocaleString('en-US')??'—'
 $('time').textContent=end.elapsed_seconds!=null?end.elapsed_seconds.toFixed(2)+'s':'—'
 $('foot').textContent=end.error||[end.stop_reason,end.model_turns+' turns','Click any step for evidence'].join('  ·  ')
 $('download').disabled=!report;$('results').disabled=false
 put(panel,'p',current.goal)
 if(report){
  $('count').textContent=report.findings.length
  $('count').classList.toggle('alert',report.findings.length>0)
  for(const check of report.checks){
   const item=put(panel,'article',''), finding=report.findings.find(f=>f.check_id===check.check_id)
   put(item,'h3',pretty(check.check_id)+' · '+check.outcome)
   put(item,'p',check.observed)
   if(finding){
    put(item,'strong',finding.severity+' · '+finding.category+' · '+finding.method+' '+finding.path)
    put(item,'p',finding.recommendation)
   }
   put(item,'code',check.evidence_ids.join(' · '))
  }
  put(panel,'p','Untested: '+(report.untested_checks.map(pretty).join(', ')||'none'))
  put(panel,'p',report.scope)
 }else{
  const message=end.answer?'Model answer (unverified)\n'+end.answer:end.error||'No current report. Assessment incomplete.'
  put(panel,'p',message);put($('log'),'p',message)
 }
}
function display(run){
 begin(run.source,run.mode,run.goal)
 run.actions.forEach(row);finish(run)
 $('log').scrollTop=0
}
function controls(){
 const replay=$('source').value==='replay'
 for(const id of ['vulnerable','corrected']){
  $(id).classList.toggle('active',mode===id)
  $(id).setAttribute('aria-pressed',mode===id)
 }
 $('goal').readOnly=replay
 $('hint').textContent=replay?'Recorded session · No API usage':'Uses OpenRouter credits · Synthetic data only'
 $('start').lastChild.textContent=replay?'Replay assessment':'Run assessment'
 $('start').disabled=busy||!$('goal').value.trim()
}
for(const id of ['vulnerable','corrected'])$(id).onclick=()=>{
 mode=id;controls()
 if(config.examples[mode])display({...config.examples[mode],source:'replay',goal:config.goal})
}
let draft=''
$('source').onchange=()=>{
 if($('source').value==='replay'){draft=$('goal').value;$('goal').value=config.goal}
 else $('goal').value=draft||config.goal
 controls()
}
$('goal').oninput=controls
async function live(goal,mode){
 const res=await fetch('/run',{method:'POST',headers:{'Content-Type':'application/json','X-Sentinel':'1'},body:JSON.stringify({goal,mode})})
 if(!res.ok)throw Error(res.status===409?'Another assessment is running.':'Request rejected.')
 const reader=res.body.pipeThrough(new TextDecoderStream()).getReader()
 let buffer=''
 while(true){
  const {done,value}=await reader.read()
  if(done)throw Error('Connection interrupted.')
  buffer+=value
  const lines=buffer.split('\n');buffer=lines.pop()
  for(const line of lines){
   const event=JSON.parse(line)
   if(event.error)throw Error(event.error)
   if(event.step)append(event.step)
   if(event.end)return event.end
  }
 }
}
document.querySelector('form').onsubmit=async event=>{
 event.preventDefault()
 if(busy)return
 busy=true
 const source=$('source').value, goal=$('goal').value
 begin(source,mode,goal)
 const locked=document.querySelectorAll('form button,select,textarea,#history')
 locked.forEach(el=>el.disabled=true)
 $('start').lastChild.textContent='Running…'
 const start=Date.now(), timer=setInterval(()=>{$('time').textContent=source==='live'?((Date.now()-start)/1000).toFixed(1)+'s':'Replay'},100)
 if(innerWidth<790)document.querySelector('.output').scrollIntoView()
 try{
  if(source==='live')finish(await live(goal,mode))
  else{
   const run=config.examples[mode]
   for(const step of run.actions){await new Promise(resolve=>setTimeout(resolve,650));append(step)}
   finish(run)
  }
 }catch(err){finish({execution_status:'failed',error:err.message})}
 finally{
  clearInterval(timer);busy=false;locked.forEach(el=>el.disabled=false);controls()
  runs.unshift(current);if(runs.length>20)runs.pop();refreshHistory()
 }
}
const dialog=document.querySelector('dialog')
function modal(title){
 $('modalTitle').textContent=title;$('modal').replaceChildren();dialog.showModal()
}
$('close').onclick=()=>dialog.close()
$('workspace').onclick=()=>window.scrollTo({top:0,behavior:'smooth'})
$('history').onclick=()=>{
 modal('Session history')
 put($('modal'),'p','Up to 20 runs in this tab. Refreshing clears the list.')
 runs.forEach((run,i)=>{
  const b=put($('modal'),'button','#'+(runs.length-i)+' · '+run.source+' / '+run.mode)
  put(b,'span',run.execution_status,'tag')
  b.onclick=()=>{dialog.close();display(run)}
 })
}
$('download').onclick=()=>{
 modal('Download report')
 put($('modal'),'p',current.source+' · '+current.mode+' · '+current.execution_status)
 for(const [ext,label,content] of [['md','Markdown',current.markdown],['json','JSON',JSON.stringify(current.report,null,2)]]){
  const b=put($('modal'),'button',label);icon(b,'download')
  b.onclick=()=>{
   const link=document.createElement('a')
   link.href=URL.createObjectURL(new Blob([content],{type:'text/plain;charset=utf-8'}))
   link.download='sentinel-'+current.source+'-'+current.mode+'.'+ext
   link.click();setTimeout(()=>URL.revokeObjectURL(link.href),5000);dialog.close()
  }
 }
}
async function init(){
 config=await (await fetch('/config')).json()
 $('goal').value=config.goal
 if(!config.live){$('source').options[0].disabled=true;$('source').value='replay'}
 if(!config.examples.vulnerable)$('source').options[1].disabled=true
 controls()
 if(config.examples.vulnerable)display({...config.examples.vulnerable,source:'replay',goal:config.goal})
 else {begin('live',mode,config.goal);$('status').textContent='Ready';$('foot').textContent='Start a live assessment.'}
}
init().catch(()=>{$('status').textContent='Unavailable';$('foot').textContent='Restart the dashboard from the repository root.'})
