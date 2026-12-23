const $ = (id) => document.getElementById(id),
  fmt = (x) => x.toLocaleString("en-US"),
  usd = (x) => "$" + fmt(x),
  mm = (x) => "$" + (x / 1e6).toFixed(2) + "M",
  percent = (x, y) => (y ? ((100 * x) / y).toFixed(1) + "%" : "—");
const esc = (s) =>
  String(s).replace(
    /[&<>"']/g,
    (x) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        x
      ],
  );
const svg = (d, n = 18) =>
  '<svg aria-hidden="true" width="' +
  n +
  '" height="' +
  n +
  '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.75">' +
  d +
  "</svg>";
const I = (key, n) =>
  svg(
    '<path d="' +
      {
        atlas: "M3 5L9 2L15 5L21 2V19L15 22L9 19L3 22ZM9 2V19M15 5V22",
        grid: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
        spark:
          "M10 3Q11 11 19 12Q11 13 10 21Q9 13 1 12Q9 11 10 3Z M19 2V8M16 5H22M19 17V21M17 19H21",
        book: "M5 4Q5 2 7 2H20V22H6Q3 22 3 19V6Q3 4 5 4ZM4 18H20M8 7H15M8 11H13",
        review: "M8 5H4V22H20V5H16M8 3H16V7H8ZM8 14L11 17L16 11",
        leaf: "M20 3C20 9 23 21 10 20C0 19 1 7 10 6Q16 6 20 3ZM3 22L15 11",
        land: "M2 9L12 4L22 9L12 14ZM2 13L12 18L22 13M2 17L12 22L22 17",
        down: "M6 9L12 15L18 9",
        out: "M6 18L18 6M6 6H18V18",
        right: "M4 12H20M13 5L20 12L13 19",
        up: "M12 20V4M5 11L12 4L19 11",
        money: "M12 2V22M18 6H9C4 6 4 12 9 12H15C20 12 20 18 15 18H6",
        trend: "M2 17L9 10L13 14L22 5M15 5H22V12",
        flag: "M12 3L23 21H1ZM12 10V14M12 17V17.3",
        close: "M6 6L18 18M18 6L6 18",
        farm: "M3 21V10L12 3L21 10V21ZM8 21V13H16V21M11 9H13",
        file: "M5 2H14L20 8V22H5ZM14 2V8H20M9 12H16M9 16H16",
        download: "M12 3V16M6 10L12 16L18 10M3 16V21H21V16",
      }[key] +
      '"/>',
    n,
  );
const names=["Overview","","Field Atlas","Research","Data checks","Catalog","Workflows"];
const navOrder=[0,2,6,3,5,4];
const headings=["Walla Walla agriculture","Ask Terra","Field atlas","Research & sources","Data integrity","Metric catalog","Workflows"];
const icons=["grid","spark","atlas","book","review","land","review"];
const questions=[
  "How many acres are mapped in Walla Walla?",
  "How many acres of wheat are mapped in Walla Walla?",
  "What percentage of wine grape acreage has drip irrigation labels?",
  "What was the market value of products sold in 2022?",
  "What percentage of farms used cover crops in 2022?",
  "How many records were last surveyed in 2025?"
];
const researchQuestions=["How many farms does the county have?","What was the market value of products sold?","What percentage of farms used cover crops?","How is WSDA land use mapped?"];
let page=0, chartMode="crop", searchMode="acre", seq=0;
const footer=()=>'<footer class="row"><span>TerraOps AI · Independent prototype by Sachet Utekar</span><span>Public agricultural data · No private holdings</span></footer>';
const num=(x,d=0)=>Number(x).toLocaleString("en-US",{minimumFractionDigits:d,maximumFractionDigits:d});
const sourceLink=(url,label)=>'<a class="source-link" href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">'+esc(label)+' '+I("out",13)+'</a>';
function go(p){
  page=p;seq++;render();window.scrollTo(0,0);
}
function render(){
  $("nav").innerHTML=navOrder.map(i=>'<button data-page="'+i+'" class="'+(page===i?'current':'')+'" '+(page===i?'aria-current="page"':'')+' onclick="go('+i+')">'+I(icons[i])+esc(names[i])+'</button>').join("");
  $("hero").hidden=page===2;$("main").hidden=page===2;$("atlas").hidden=page!==2;
  if(page===2){if(!$("atlas-frame").srcdoc)$("atlas-frame").srcdoc=mapDocument;return}
  $("heading").textContent=headings[page];
  $("filters").innerHTML='<span class="asof">'+(page===0?'Washington, USA · WSDA 2025 release':page===0?'Cited metrics from WSDA and USDA':page===3?'WSDA · USDA NASS 2022':page===4?'WSDA inventory · USDA Census':page===6?'Public agricultural reporting · Human review':'Canonical definitions · Version '+esc(data.catalog.version))+'</span>';
  $("main").innerHTML=[overview,()=>'',()=>'',researchPage,checksPage,catalogPage,workflowPage][page]()+footer();
  if(page===0)drawChart();
  if(page===4)loadChecks();
  if(page===6)loadWorkflows();
}
function stat(icon,label,value,note){
  return '<div class="card stat"><div class="align"><span class="symbol">'+I(icon)+'</span>'+esc(label)+'</div><span class="big">'+esc(value)+'</span><small>'+esc(note)+'</small></div>';
}
function queryForm(id,placeholder,handler){
  return '<form class="query" onsubmit="event.preventDefault();'+handler+'(this.elements.q.value)"><input aria-label="'+esc(placeholder)+'" name="q" id="'+id+'" required maxlength="280" placeholder="'+esc(placeholder)+'"><button aria-label="Submit question" type="submit">'+I('up',21)+'</button></form>';
}
function suggestions(qs,handler){
  return qs.map((q,i)=>'<button class="suggest" data-question="'+esc(q)+'" onclick="'+handler+'(this.dataset.question)">'+esc(q)+I("right",15)+'</button>').join("");
}
function overview(){
  const c=data.census;
  return '<section class="stats">'+
    stat("land","Mapped acres",num(data.mapped_acres,1),"WSDA · source acreage sum")+
    stat("atlas","Mapped records",num(data.mapped_records),"Land-use observations, not farms")+
    stat("review","Last surveyed in 2025",num(data.survey_2025),num(100*data.survey_2025/data.mapped_records,1)+"% of mapped records")+
    stat("money","Agricultural product sales",mm(c.product_sales),"USDA · county total, 2022")+
    '</section><section class="pair"><div class="card"><div class="titlebar"><h2>Land-use inventory</h2><div class="toggle" aria-label="Chart dimension"><button id="crop-tab" onclick="setChart(\'crop\')">Land use</button><button id="irr-tab" onclick="setChart(\'irrigation\')">Irrigation</button></div></div><p class="muted sub">WSDA · largest categories by mapped acres</p><div id="crop-chart" class="crop-chart"></div>'+sourceLink(data.source.source_url,"WSDA source")+'</div>'+
    '<div class="card ask"><h2>'+I("spark",25)+' Ask Terra</h2><p class="muted">Explore the county with cited, governed metrics.</p>'+queryForm("overview-q","Ask about Walla Walla…","openAsk")+'<div class="examples"><small>TRY A QUESTION</small>'+suggestions(questions.slice(0,4),"openAsk")+'</div></div></section>'+
    '<section id="ask-result" class="card" aria-live="polite" hidden></section><div class="scope-note"><span class="symbol">'+I("review")+'</span><div><strong>Source scope matters.</strong> WSDA mapped acres and USDA land in farms are different measures, from different reporting periods.</div><button onclick="go(4)">View data checks '+I("right")+'</button></div>'+
    '<section class="card"><div class="titlebar"><h2>Regional land-use breakdown</h2><div class="align wrap"><button onclick="go(2)" class="btn primary">'+I("atlas")+' Explore field atlas</button><button onclick="exportCrop()" class="btn">'+I("download")+' Export CSV</button></div></div><p class="muted sub">All '+data.crops.length+' reported WSDA land-use categories. Select a row to inspect the canonical metric.</p><div class="tablewrap inventory-table"><table><thead><tr><th>Land use</th><th>Records</th><th>Mapped acres</th><th>Share of mapped acres</th></tr></thead><tbody>'+data.crops.map((r,i)=>'<tr><td><button class="farm" onclick="inspectCrop('+i+')">'+I('leaf',16)+esc(r.label)+'</button></td><td>'+num(r.records)+'</td><td>'+num(r.acres,2)+'</td><td>'+percent(r.acres,data.mapped_acres)+'<div class="bar"><i style="width:'+100*r.acres/data.mapped_acres+'%"></i></div></td></tr>').join("")+'</tbody></table></div></section>'+
    '<section class="card census-panel"><div class="titlebar"><h2>County agriculture · USDA 2022</h2>'+sourceLink(c.source_url,"County profile · p. 1")+'</div><div class="stats census-stats">'+
    stat("farm","Farms",num(c.farm_count),"Census count")+stat("land","Land in farms",num(c.land_in_farms),"Acres in census scope")+stat("money","Production expenses",mm(c.production_expenses),"Historical county aggregate")+stat("leaf","Farms using cover crops",c.cover_crop_share+"%","Published, rounded share")+
    '</div><p class="muted sub">Historical census totals are not comparable to the WSDA map as a reconciliation of acreage.</p></section>';
}
function setChart(mode){chartMode=mode;drawChart()}
function drawChart(){
  if(!$('crop-chart'))return;
  $("crop-tab").classList.toggle("on",chartMode==="crop");$("irr-tab").classList.toggle("on",chartMode==="irrigation");
  let rows=(chartMode==="crop"?data.crops:data.irrigation.map(r=>({label:r.label,acres:r.mapped_acres,records:r.records}))).slice(0,5);
  const max=rows[0].acres;
  $("crop-chart").innerHTML=rows.map((r,i)=>'<div class="chart-row"><div class="row"><span>'+esc(r.label)+'</span><strong>'+num(r.acres,1)+' ac</strong></div><div class="chart-track"><span style="width:'+100*r.acres/max+'%;background:'+["#427d55","#78a16e","#d9ab48","#669b82","#a2b97b"][i]+'"></span></div></div>').join("");
}
function exportCrop(){
  const quote=s=>'"'+String(s).replace(/"/g,'""')+'"';
  const csv=['land_use,records,mapped_acres,source,release',...data.crops.map(r=>[quote(r.label),r.records,r.acres,quote("WSDA"),2025].join(","))].join("\n");
  const url=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));
  const a=document.createElement('a');a.href=url;a.download='WallaWalla-land-use.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
async function post(path,body){
  const response=await fetch(path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
  if(!response.ok)throw Error("Request failed");return response.json();
}
function resultHTML(r){
  return '<div class="answer-block"><div class="kicker '+(r.status==="MATCH"?'':'warning')+'">'+esc(r.status)+'</div>'+
    (r.status==="MATCH"?'<h3>'+esc(r.label)+'</h3><div class="answerNum">'+esc(r.formatted)+'</div><p>'+esc(r.detail)+'</p><p class="muted">'+esc(r.period)+'</p><div class="doc">'+esc(r.formula)+'</div><p class="muted">'+esc(r.limitations)+'</p>'+sourceLink(r.source_url,r.source_ref):'<p>'+esc(r.answer||"No supported result.")+'</p>')+'</div>';
}
function askPage(){
  return '<div class="panel"><section class="card"><h2>Ask a governed question</h2><p class="muted">Questions resolve to supported public source metrics. Unsupported requests return insufficient evidence rather than guessing.</p>'+queryForm("ask-q","Ask about Walla Walla…","ask")+'<div id="ask-result" aria-live="polite"></div></section><section class="card"><h2>Try a question</h2>'+suggestions(questions,"ask")+'</section></div>';
}
function openAsk(q){if(page!==0)go(0);ask(q)}
async function ask(q){
  if(!q.trim())return;
  $("overview-q").value=q;let token=++seq;
  $("ask-result").hidden=false;$("ask-result").innerHTML='<p class="muted">Checking governed sources…</p>';
  try{const r=await post("/ask",{question:q});if(page===0&&token===seq)$("ask-result").innerHTML=resultHTML(r)}
  catch(e){if(page===0&&token===seq)$("ask-result").innerHTML='<p class="warning">Could not reach the service. Please retry.</p>'}
}
function inspectCrop(i){
  const r=data.crops[i];$("ask-result").hidden=false;if(page!==0)go(0);$("overview-q").value=r.label+" · mapped acres";let token=++seq;
  $("ask-result").innerHTML='<p class="muted">Checking governed source…</p>';
  post("/semantic/resolve",{metric_id:"regional.mapped_acres",crop:r.label}).then(v=>{if(page===0&&seq===token)$("ask-result").innerHTML=resultHTML(v)}).catch(()=>{if(page===0&&seq===token)$("ask-result").innerHTML='<p class="warning">Could not reach the service.</p>'});
}
function researchPage(){
  const c=data.census;
  return '<section class="card census-panel"><div class="titlebar"><h2>USDA Census of Agriculture · 2022</h2>'+sourceLink(c.source_url,"Walla Walla county profile")+'</div><div class="stats census-stats">'+stat("farm","Farms",num(c.farm_count),"Countywide")+stat("land","Land in farms",num(c.land_in_farms),"Acres")+stat("money","Product sales",mm(c.product_sales),"Countywide")+stat("leaf","Cover crops",c.cover_crop_share+"%","Share of farms")+'</div></section>'+
    '<div class="panel"><section class="card"><h2>Search source evidence</h2><p class="muted">Retrieve curated public source notes from USDA and WSDA. Results are evidence excerpts, not unrestricted generated answers.</p>'+queryForm("research-q","Search public agricultural documents…","searchResearch")+'<div id="research-result" aria-live="polite"></div></section><section class="card"><h2>Try a question</h2>'+suggestions(researchQuestions,"searchResearch")+'</section></div>';
}
async function searchResearch(q){
  if(!q.trim())return;
  $("research-q").value=q;const token=++seq;
  $("research-result").innerHTML='<p class="muted">Retrieving evidence…</p>';
  try{
    const r=await post("/research",{question:q});if(page!==3||token!==seq)return;
    $("research-result").innerHTML='<div class="answer-block"><div class="kicker">'+esc(r.status)+'</div><p>'+esc(r.answer)+'</p>'+(r.documents||[]).map(d=>'<div class="evidence"><strong>'+esc(d.title)+'</strong><p>'+esc(d.text)+'</p><small>'+esc(d.source)+' · '+esc(d.period)+' · '+esc(d.location)+'</small><p>'+sourceLink(d.url,"Open public source")+'</p></div>').join("")+'</div>';
  }catch(e){if(page===3&&seq===token)$("research-result").innerHTML='<p class="warning">Could not retrieve evidence. Please retry.</p>'}
}
function checksPage(){return '<div class="panel"><section class="card"><div class="titlebar"><h2>Source consistency checks</h2><button class="btn" onclick="loadChecks()">Re-run checks</button></div><p class="muted">Compare the source extraction, canonical warehouse, map attributes and summaries.</p><div id="checks-result" aria-live="polite"></div></section><section class="card"><h2>Scope & interpretation</h2><p>The 2025 WSDA inventory and the USDA 2022 Census have different definitions and observation dates. TerraOps does not treat differences between them as errors.</p><p>Organic certification, farm ownership and current financial performance are not established by these sources.</p>'+sourceLink(data.source.source_url,"WSDA source")+' · '+sourceLink(data.census.source_url,"USDA profile")+'</section></div>'}
async function loadChecks(){
  const token=++seq;$("checks-result").innerHTML='<p class="muted">Checking the published snapshot…</p>';
  try{
    const response=await fetch("/checks");if(!response.ok)throw Error();const r=await response.json();if(page!==4||token!==seq)return;
    $("checks-result").innerHTML='<div class="check-result"><span class="symbol">'+I("review",24)+'</span><div><strong>'+r.checks.filter(c=>c.status==="PASS").length+' of '+r.checks.length+' checks passed</strong><div class="muted">'+esc(r.status==='PASS'?'No consistency discrepancies detected.':'Review the flagged checks.')+'</div></div></div>'+r.checks.map(c=>'<div class="check-row"><div><strong>'+esc(c.name)+'</strong><p class="muted">'+esc(c.detail)+'</p></div><span class="check-badge '+(c.status==='PASS'?'pass':'review')+'">'+esc(c.status)+'</span></div>').join("")+'<p class="muted">'+esc(r.note)+'</p>';
  }catch(e){if(page===4&&token===seq)$("checks-result").innerHTML='<p class="warning">Checks unavailable. Please retry.</p>'}
}
function catalogPage(){
  return '<div class="panel"><section class="card"><h2>Governed metric definitions</h2><p class="muted">One canonical definition, unit, period and source for each metric. Select a definition to inspect its calculation and resolve it against the data.</p>'+data.catalog.metrics.map((m,i)=>'<button class="source" onclick="inspectMetric('+i+')">'+I("land")+'<span><strong>'+esc(m.label)+'</strong><small>'+esc(m.metric_id)+' · '+esc(m.period)+'</small></span>'+I("out")+'</button>').join("")+'</section><section id="metric-result" aria-live="polite"></section></div>';
}
async function inspectMetric(i){
  const m=data.catalog.metrics[i];let token=++seq;const el=$("metric-result");
  const regional=["regional.mapped_acres","regional.mapped_records"].includes(m.metric_id);
  const picker=regional?'<label>Land-use filter <select id="metric-crop"><option value="">All land uses</option>'+data.crops.map(c=>'<option>'+esc(c.label)+'</option>').join("")+'</select></label><label>Last survey <select id="metric-year"><option value="">All years</option>'+data.years.map(y=>'<option>'+y.label+'</option>').join("")+'</select></label><button class="btn" onclick="resolveSelection('+i+')">Resolve metric</button>':'';
  el.innerHTML='<section class="card"><h2>'+esc(m.label)+'</h2><p>'+esc(m.description)+'</p><p class="muted">'+esc(m.grain)+'</p><div class="metric-filters">'+picker+'</div><div id="resolved" aria-live="polite"><p class="muted">Resolving…</p></div></section>';el.scrollIntoView({block:'nearest'});
  await resolveSelection(i);
}
async function resolveSelection(i){
  const token=++seq, m=data.catalog.metrics[i], q={metric_id:m.metric_id};
  if($("metric-crop"))q.crop=$("metric-crop").value;if($("metric-year")&&$("metric-year").value)q.survey_year=Number($("metric-year").value);
  $("resolved").innerHTML='<p class="muted">Resolving…</p>';
  try{const r=await post("/semantic/resolve",q);if(page===5&&token===seq)$("resolved").innerHTML=resultHTML(r)}
  catch(e){if(page===5&&token===seq)$("resolved").innerHTML='<p class="warning">Could not resolve the selected metric.</p>'}
}
window.addEventListener("message",e=>{if(e.source===$("atlas-frame").contentWindow&&Number.isFinite(e.data?.atlasHeight))$("atlas-frame").style.height=Math.max(500,Math.min(4000,e.data.atlasHeight))+"px"});
landscape();
render();
