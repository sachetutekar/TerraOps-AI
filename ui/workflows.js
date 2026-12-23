/* Public report workflow studio. All mutations go through server-side typed actions. */
let wfState=null,wfActive=null,wfRole="Reporter",wfQuestion="",wfReason="",wfNotice="",wfBusy=false;
const wfLabels={in_progress:"In progress",pending_review:"Needs review",approved:"Approved",rejected:"Rejected",blocked:"Blocked"};
const wfExamples=[
  "How many acres of wheat are mapped in Walla Walla?",
  "What percentage of wine grape acreage has drip irrigation labels?",
  "What was the market value of products sold in 2022?"
];
const wfOtherQuestions=["How many acres are mapped in Walla Walla?","How many records were last surveyed in 2025?","How many farms were reported in 2022?","What percentage of farms used cover crops in 2022?"];
function workflowPage(){
  return '<section class="card wf-launch"><div class="titlebar"><div><h2>Investor questions</h2><p class="muted">Find evidence, check the figure and create a cited answer for review.</p></div><span class="wf-chip">Public data only</span></div>'+
    '<form id="wf-form" class="wf-form" onsubmit="event.preventDefault();wfStart()"><label for="wf-question">Question</label><div class="wf-inputrow"><input id="wf-question" maxlength="280" required placeholder="Ask about mapped acres, crops or county sales…" oninput="wfQuestion=this.value"><button id="wf-start" type="submit" class="btn primary">Start workflow '+I("right",16)+'</button></div></form>'+
    '<div class="wf-examples">'+wfExamples.map(q=>'<button class="btn" data-q="'+esc(q)+'" onclick="wfChoose(this.dataset.q)">'+esc(q)+'</button>').join("")+'</div><details class="wf-more"><summary>More supported questions</summary>'+wfOtherQuestions.map(q=>'<button class="suggest" data-q="'+esc(q)+'" onclick="wfChoose(this.dataset.q)">'+esc(q)+I("right",14)+'</button>').join("")+'</details>'+
    '<div id="wf-model"></div><p id="wf-notice" class="wf-notice" role="status"></p></section>'+
    '<section id="wf-body" aria-live="polite"><div class="card">Loading workflows…</div></section>';
}
function wfChoose(q){wfQuestion=q;if($("wf-question")){$("wf-question").value=q;$("wf-question").focus()}}
function wfDate(s){return new Date(s).toLocaleString()}
function wfBadge(status){return '<span class="wf-chip wf-'+esc(status)+'">'+esc(wfLabels[status]||status)+'</span>'}
function wfButton(label,action,primary=false,disabled=false){return '<button class="btn '+(primary?'primary':'')+'" '+(disabled||wfBusy?'disabled':'')+' onclick="wfRunAction(\''+action+'\')">'+esc(label)+'</button>'}
function wfDraw(){
  if(page!==6||!$("wf-body"))return;
  $("wf-question").value=wfQuestion;
  $("wf-question").disabled=wfBusy;
  $("wf-start").disabled=wfBusy||wfRole!=="Reporter"||!wfState;
  $("wf-notice").textContent=wfNotice;
  if(!wfState)return;
  $("wf-model").innerHTML=wfState.local_model?'<button class="btn" '+(wfBusy?'disabled':'')+' onclick="wfPropose()">Suggest question with local Qwen</button><small> Proposal only; confirm the suggested question before starting.</small>':'';
  let r=wfState.runs.find(x=>x.id===wfActive)||wfState.runs[0];wfActive=r?.id||null;
  let role='<label for="wf-role">Act as (demo role)</label><select id="wf-role" onchange="wfRole=this.value;wfDraw()" '+(wfBusy?'disabled':'')+'><option '+(wfRole==="Reporter"?'selected':'')+'>Reporter</option><option '+(wfRole==="Reviewer"?'selected':'')+'>Reviewer</option></select>';
  let storage=wfState.storage==="PostgreSQL"?"PostgreSQL · external database configured":"SQLite · persists on local disk; hosted storage may reset on restart";
  let mode='<div class="card wf-policy"><div class="titlebar"><h2>Agent supervision</h2><span class="wf-chip">'+(wfState.auto?'Automatic drafts':'Step by step')+'</span></div><p class="muted">Approve three distinct verified metric scopes to unlock automatic preparation. A reviewer still approves every answer.</p><div class="wf-progress">'+Array.from({length:wfState.threshold},(_,i)=>'<i class="'+(i<wfState.qualified?'done':'')+'"></i>').join("")+'</div><div class="titlebar"><strong>'+Math.min(wfState.qualified,wfState.threshold)+' / '+wfState.threshold+' distinct scopes</strong>'+wfButton(wfState.auto?"Turn off automatic drafts":"Enable automatic drafts",wfState.auto?"disable_auto":"enable_auto",false,wfRole!=="Reviewer"||(!wfState.auto&&wfState.qualified<wfState.threshold))+'</div><small class="muted">Failed checks or a rejected answer reset eligibility. '+esc(storage)+'.</small></div>';
  let list='<div class="card wf-list"><h2>Workflows</h2><p class="muted">'+wfState.runs.length+' / '+wfState.limit+' in this browser</p>'+(!wfState.runs.length?'<p>No workflows yet. Start with a question above.</p>':wfState.runs.map(x=>'<button data-id="'+esc(x.id)+'" class="wf-run '+(x.id===wfActive?'selected':'')+'" onclick="wfSelect(this.dataset.id)"><strong>'+esc(x.question)+'</strong><span>'+wfBadge(x.status)+'<small>'+esc(wfDate(x.updated))+'</small></span></button>').join(""))+
    '<div class="wf-toolbar"><button class="btn" onclick="loadWorkflows()">Refresh</button><button class="btn" onclick="wfExport()">'+I("download",16)+' Export history</button></div></div>';
  let detail='<div class="card wf-detail"><h2>Workflow details</h2><p class="muted">Each step has an owner, a completion check and an action.</p>'+wfSteps(null)+'</div>';
  if(r){
    let controls="";
    if(r.status==="in_progress")controls=wfButton("Run next step","next",true,wfRole!=="Reporter");
    if(r.status==="pending_review")controls='<p class="muted">Switch to Reviewer to approve or reject the checked draft. No external message is sent.</p><div class="wf-toolbar">'+wfButton("Approve answer","approve",true,wfRole!=="Reviewer")+'</div><label for="wf-reason">Rejection reason (required to reject)</label><div class="wf-inputrow"><input id="wf-reason" maxlength="180" placeholder="Explain what needs correction" oninput="wfReason=this.value" '+(wfRole!=="Reviewer"||wfBusy?'disabled':'')+'>'+wfButton("Reject","reject",false,wfRole!=="Reviewer")+'</div>';
    if(r.status==="blocked")controls='<p class="wf-alert">Stopped safely. See the history below. A new workflow is needed after correction.</p>';
    if(r.status==="approved")controls='<p class="wf-approved">Approved by a demo reviewer. Ready to copy; not sent or published.</p><button class="btn" onclick="wfCopy()">Copy cited answer</button>';
    let evidence=r.retrieved?.evidence;
    let ev=evidence?'<div class="wf-evidence"><h3>Source evidence</h3><strong>'+esc(evidence.label)+' · '+esc(String(evidence.value))+' '+esc(evidence.unit)+'</strong><p>'+sourceLink(evidence.url,evidence.source)+'</p><small>'+esc(evidence.period)+' · '+esc(evidence.location)+'</small><p class="muted">'+esc(evidence.method)+'</p></div>':'';
    let v=r.verification;
    let verify=v?'<div class="wf-evidence"><h3>Figure check '+wfBadge(v.passed?"PASS":"REVIEW")+'</h3><p>Source: '+esc(String(v.evidence.value))+' '+esc(v.evidence.unit)+' · Canonical result: '+esc(v.metric.formatted||v.metric.status)+'</p><details><summary>View '+v.checks.length+' data checks</summary><ul>'+v.checks.map(c=>'<li><strong>'+esc(c.status)+' · '+esc(c.name)+'</strong><br>'+esc(c.detail)+'</li>').join("")+'</ul></details><p class="muted">'+esc(v.note)+'</p></div>':'';
    let d=r.draft;
    let draft=d?'<div class="wf-evidence wf-draft"><h3>Cited answer</h3><p class="wf-big">'+esc(d.value)+'</p><p>'+esc(d.answer)+'</p><p><strong>Source:</strong> '+sourceLink(d.source.url,d.source.source)+'</p><p><strong>Period:</strong> '+esc(d.period)+'</p><p><strong>Definition:</strong> '+esc(d.definition)+'</p><p><strong>Limitations:</strong> '+esc(d.limitations)+'</p><small>Canonical source: '+esc(d.warehouse)+' · Catalog '+esc(d.catalog_version)+'</small></div>':'';
    detail='<div class="card wf-detail"><div class="titlebar"><h2>Workflow details</h2>'+wfBadge(r.status)+'</div><h3>'+esc(r.question)+'</h3><p class="muted">'+esc(r.mode)+' · Revision '+r.revision+'</p>'+wfSteps(r)+ev+verify+draft+'<div class="wf-actions">'+controls+'</div><h3>Execution history</h3><ol class="wf-history">'+r.events.slice().reverse().map(e=>'<li><div class="titlebar"><strong>'+esc(e.step)+' · '+esc(e.actor)+'</strong><small>'+esc(wfDate(e.at))+'</small></div><span class="wf-chip">'+esc(e.outcome)+'</span><p>'+esc(e.detail)+'</p></li>').join("")+'</ol></div>';
  }
  let gaps='<details class="card wf-gaps"><summary>Improvement backlog · '+wfState.gaps.length+'</summary><p class="muted">Unsupported questions, rejected drafts and discrepancies are recorded for review and future tests.</p>'+(!wfState.gaps.length?'<p>No gaps recorded.</p>':wfState.gaps.slice().reverse().map(g=>'<div class="wf-gap"><strong>'+esc(g.question)+'</strong><p>'+esc(g.reason)+'</p><small>'+esc(wfDate(g.at))+'</small></div>').join(""))+'</details>';
  let policyHistory=wfState.policy_events.length?'<details class="card wf-gaps"><summary>Supervision history</summary>'+wfState.policy_events.slice().reverse().map(e=>'<p>'+esc(e.outcome)+' · '+esc(e.actor)+' · '+esc(wfDate(e.at))+'</p>').join("")+'</details>':'';
  $("wf-body").innerHTML='<div class="card wf-role"><div>'+role+'</div><small>'+esc(wfState.role_note)+' Use only public questions. Review decisions are demonstration events, not company authorization.</small></div>'+mode+'<div class="wf-grid">'+list+detail+'</div>'+gaps+policyHistory;
  if($("wf-reason"))$("wf-reason").value=wfReason;
}
function wfSteps(r){
  return '<ol class="wf-steps">'+wfState.steps.map((s,i)=>{
    let label=!r?"Not started":r.next>i?(i===3&&r.status==="rejected"?"Rejected":"Complete"):r.next===i?(r.status==="blocked"?"Blocked":r.status==="pending_review"?"Needs review":"Ready"):"Waiting";
    return '<li class="'+(label==="Complete"?"done":"")+'"><div class="wf-number">'+(label==="Complete"?"✓":i+1)+'</div><div><div class="titlebar"><strong>'+esc(s.name)+'</strong><span class="wf-chip">'+esc(label)+'</span></div><p><strong>Owner:</strong> '+esc(s.owner)+'</p><p><strong>Check:</strong> '+esc(s.check)+'</p><p><strong>Action:</strong> '+esc(s.action)+'</p></div></li>';
  }).join("")+'</ol>';
}
function wfSelect(id){wfActive=id;wfReason="";wfDraw()}
async function wfFetch(url,payload){
  const r=await fetch(url,{method:payload?"POST":"GET",headers:payload?{"Content-Type":"application/json"}:{},body:payload?JSON.stringify(payload):undefined,cache:"no-store"});
  let data;try{data=await r.json()}catch{throw new Error("Workflow service unavailable.")}
  if(!r.ok)throw new Error(data.answer||"Request failed.");
  return data;
}
async function loadWorkflows(){
  if(wfBusy)return;wfBusy=true;wfDraw();
  try{wfState=await wfFetch("/workflows");wfNotice=""}
  catch(e){wfNotice=e.message;if(page===6&&$("wf-body"))$("wf-body").innerHTML='<div class="card">Workflows require the hosted Python application. <button class="btn" onclick="loadWorkflows()">Retry</button></div>'}
  finally{wfBusy=false;wfDraw()}
}
async function wfMutate(payload){
  if(wfBusy)return;wfBusy=true;wfNotice="Working…";wfDraw();
  try{wfState=await wfFetch("/workflows/action",payload);if(payload.action==="start"){wfActive=wfState.runs[0].id;wfQuestion="";}wfReason="";wfNotice="Saved."}
  catch(e){wfNotice=e.message}
  finally{wfBusy=false;wfDraw()}
}
function wfStart(){wfQuestion=$("wf-question").value;if(wfRole!=="Reporter")return;wfMutate({action:"start",role:wfRole,question:wfQuestion})}
function wfRunAction(action){
  const p={action,role:wfRole};
  if(["next","approve","reject"].includes(action)){
    const r=wfState.runs.find(x=>x.id===wfActive);if(!r)return;
    p.id=r.id;p.revision=r.revision;
    if(action==="reject"){p.reason=wfReason;if(!p.reason.trim()){wfNotice="Enter a reason for rejection.";wfDraw();return}}
  }
  wfMutate(p);
}
async function wfPropose(){
  if(wfBusy)return;wfQuestion=$("wf-question").value;wfBusy=true;wfNotice="Asking local Qwen for a proposal…";wfDraw();
  try{const r=await wfFetch("/workflows/propose",{question:wfQuestion});if(r.proposal){wfQuestion=r.proposal.question;wfNotice="Proposed question. Confirm its meaning before starting."}else wfNotice="No supported question suggested."}
  catch(e){wfNotice=e.message}finally{wfBusy=false;wfDraw()}
}
function wfExport(){if(!wfState)return;const url=URL.createObjectURL(new Blob([JSON.stringify(wfState,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="terraops-workflows.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
async function wfCopy(){const r=wfState.runs.find(x=>x.id===wfActive);if(!r?.draft||r.status!=="approved")return;const d=r.draft;const text=d.answer+"\nPeriod: "+d.period+"\nSource: "+d.source.source+" · "+d.source.url+"\nDefinition: "+d.definition+"\nLimitations: "+d.limitations;
  try{await navigator.clipboard.writeText(text);wfNotice="Cited answer copied."}catch{wfNotice="Clipboard unavailable. Select and copy the cited answer."}wfDraw()}
