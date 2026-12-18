const $ = id => document.getElementById(id)
let selected, data, pending=false
function node(parent,tag,text,cls=''){
 const el=document.createElement(tag)
 el.textContent=text;el.className=cls;parent.append(el);return el
}
function render(notes=false){
 const list=$('list')
 list.replaceChildren()
 $('ops').classList.toggle('active',!notes)
 $('notes').classList.toggle('active',notes)
 $('notes').textContent='Recommendations'+(data?' ('+data.recommendations.length+')':'')
 $('title').textContent=data?.title||'Documentation review'
 $('context').textContent=data?(data.version==='2.0'?'Swagger ':'OpenAPI ')+data.version+' · '+(data.schemes.map(s=>s.name+' ('+s.type+')').join(', ')||'No schemes declared'):'Access rules and response documentation'
 $('save').disabled=!data
 $('total').textContent=data?.operations.length??'—'
 $('schemes').textContent=data?.schemes.length??'—'
 $('schemas').textContent=data?.schemas??'—'
 $('required').textContent=data?.operations.filter(o=>o.access==='Required').length??'—'
 if(!data){
  node(list,'h3',pending?'Reading the specification…':selected?'File ready for review':'Choose an API specification')
  node(list,'p',selected?'Review the access rules declared in your file.':'Use your own file or try the Campus Library sample to see how individual operations override global access rules.')
  return
 }
 if(notes){
  data.recommendations.forEach((note,i)=>node(node(list,'article',''),'p',(i+1)+'. '+note))
  return
 }
 if(!data.operations.length)node(list,'p','No HTTP operations under paths.')
 for(const op of data.operations){
  const detail=node(list,'details',''),summary=node(detail,'summary','')
  node(summary,'strong',op.method)
  node(summary,'span',op.path)
  node(summary,'span',op.access,'tag '+({Required:'ok',Undeclared:'warn'}[op.access]||''))
  const requirements=op.requirements.map(group=>Object.entries(group).map(([name,scopes])=>name+(scopes.length?' ['+scopes.join(', ')+']':'')).join(' AND ')||'Anonymous').join(' OR ')
  node(detail,'pre',['Security source: '+op.source,'Access: '+(requirements||op.access),'Parameters: '+op.parameters,'Documented responses: '+op.responses.join(', ')].join('\n'))
 }
}
function choose(file){
 if(pending||!file)return
 data=null;selected=null
 const allowed=/\.(json|ya?ml)$/i.test(file.name)&&file.size>0&&file.size<=1000000
 if(allowed)selected=file
 $('filename').textContent=selected?file.name:'Drop a file or click to browse'
 $('error').textContent=allowed?'':'Select a non-empty JSON or YAML file up to 1 MB.'
 $('status').textContent=allowed?'Ready':'Invalid file'
 $('status').className=''
 $('analyze').disabled=!selected;render()
}
async function analyze(){
 if(!selected||pending)return
 pending=true;data=null;render()
 $('status').textContent='Reviewing';$('error').textContent=''
 for(const id of ['sample','drop','analyze'])$(id).disabled=true
 try{
  const suffix=selected.name.slice(selected.name.lastIndexOf('.')).toLowerCase()
  const response=await fetch('/review?suffix='+suffix,{method:'POST',body:selected,headers:{'X-Sentinel':'1'}})
  const payload=await response.json()
  if(!response.ok)throw Error(payload.detail)
  data=payload;$('status').textContent='Reviewed';$('status').className='completed'
 }catch(e){
  $('error').textContent=e.message;$('status').textContent='Check file';$('status').className='failed'
 }finally{
  pending=false
  for(const id of ['sample','drop','analyze'])$(id).disabled=false
  render()
  if(innerWidth<790&&data)document.querySelector('.output').scrollIntoView()
 }
}
$('ops').onclick=()=>render()
$('notes').onclick=()=>render(true)
$('drop').onclick=()=>$('file').click()
$('file').onchange=e=>{choose(e.target.files[0]);e.target.value=''}
$('drop').ondragover=e=>{e.preventDefault();$('drop').classList.add('drag')}
$('drop').ondragleave=()=>$('drop').classList.remove('drag')
$('drop').ondrop=e=>{e.preventDefault();$('drop').classList.remove('drag');choose(e.dataTransfer.files[0])}
$('analyze').onclick=analyze
$('sample').onclick=async()=>{
 try{
  const res=await fetch('/sample.yaml')
  if(!res.ok)throw Error()
  choose(new File([await res.blob()],'campus-library.yaml'))
  await analyze()
 }catch{$('error').textContent='Sample unavailable. Please choose a file.'}
}
$('save').onclick=()=>{
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
 a.download='api-documentation-review.json';a.click()
 setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}
render()
