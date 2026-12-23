"""TerraOps semantic catalog launcher. Run python terra_semantic.py or --eval."""
from pathlib import Path
import argparse
import json
import math
import re
from urllib.parse import urlparse
import terra_workflow as workflow
import terra_research as research
import terra_map_v2 as geo
import terra_live as live
import terra_agent.agent as agent
from terra_agent.governance import fund_id
from warehouse import get_metric, reconcile, load
from regional import summarize, field_by_id

ROOT=Path(__file__).resolve().parent
SCOPES=("simulated_portfolio","public_regional","public_census")
UNITS=("acre","USD","count","percent")
PORT_KEYS={"acres","certified","transition","farms","revenue","expenses","noi","certified_share"}
REG_KEYS={"mapped_acres","mapped_records","wine_drip_share"}
CENSUS_KEYS={"census_farms","census_land","census_sales","census_cover"}
SOURCE_NOTE={"census_farms":("census_scale",894),"census_land":("census_scale",713416),
             "census_sales":("census_sales",778562000),"census_cover":("census_practices",7)}

def norm(s):return re.sub(r"[^a-z0-9]+"," ",s.lower()).strip()
def catalog(path=ROOT/"ontology/metrics.json"):
    data=json.loads(Path(path).read_text())
    if not isinstance(data,dict) or not isinstance(data.get("version"),str) or not isinstance(data.get("metrics"),list):
        raise ValueError("Invalid metric catalog.")
    used=set();aliases={}
    allowed_keys=dict(zip(SCOPES,(PORT_KEYS,REG_KEYS,CENSUS_KEYS)))
    for d in data["metrics"]:
        fields={"metric_id","label","scope","unit","description","formula","grain","source_ref","period","limitations","aliases","resolver_key"}
        if not isinstance(d,dict) or not fields.issubset(d) or set(d)-fields-{"source_url"}:
            raise ValueError("Invalid definition fields.")
        if any(not isinstance(d[k],str) or not d[k].strip() for k in fields-{"aliases"}):
            raise ValueError("Invalid definition text.")
        if d["scope"] not in SCOPES or d["unit"] not in UNITS or d["resolver_key"] not in allowed_keys[d["scope"]]:
            raise ValueError("Invalid metric scope, unit or resolver.")
        prefix={"simulated_portfolio":"portfolio","public_regional":"regional","public_census":"census"}[d["scope"]]
        if not re.fullmatch(prefix+r"\.[a-z_]+",d["metric_id"]) or d["metric_id"] in used:
            raise ValueError("Invalid or duplicate metric ID.")
        used.add(d["metric_id"])
        if "source_url" in d and (urlparse(d["source_url"]).scheme!="https" or urlparse(d["source_url"]).hostname not in ("agr.wa.gov","www.nass.usda.gov")):
            raise ValueError("Unsupported official source URL.")
        if not isinstance(d["aliases"],list) or not all(isinstance(x,str) and norm(x) for x in d["aliases"]):
            raise ValueError("Invalid aliases.")
        for alias in [d["metric_id"],d["label"],*d["aliases"]]:
            a=(d["scope"],norm(alias));prior=aliases.setdefault(a,d["metric_id"])
            if prior!=d["metric_id"]:raise ValueError(f"Duplicate alias within scope: {alias}")
    return data

CAT=catalog()
def define(term,scope=None):
    if not isinstance(term,str) or not norm(term) or len(term)>180:
        raise ValueError("Supply a metric alias or canonical ID.")
    if scope is not None and scope not in SCOPES:raise ValueError("Invalid data scope.")
    found=[d for d in CAT["metrics"] if (scope is None or d["scope"]==scope)
           and norm(term) in {norm(x) for x in [d["metric_id"],d["label"],*d["aliases"]]}]
    if not found:raise ValueError("Unknown metric in the selected scope. Inspect the catalog.")
    if len(found)>1:raise ValueError("Ambiguous metric. Choose a data scope: "+", ".join(d["scope"] for d in found))
    return found[0]

def resolve(term,scope=None,fund=None,crop="",irrigation="",survey_year=None,include_mixed=False):
    d=define(term,scope);s=d["scope"];k=d["resolver_key"]
    if fund is not None and (type(fund) is not int or fund not in range(4)):raise ValueError("Fund must be 0–3.")
    if type(include_mixed) is not bool or not isinstance(crop,str) or not isinstance(irrigation,str):
        raise ValueError("Invalid regional filters.")
    if survey_year is not None and (type(survey_year) is not int or not 2002<=survey_year<=2025):
        raise ValueError("Survey year must be 2002–2025.")
    filters=bool(crop or irrigation or survey_year is not None or include_mixed)
    if s=="simulated_portfolio":
        if filters:raise ValueError("Regional filters are not applicable to a fund metric.")
        f=0 if fund is None else fund
        if k=="certified_share":
            snapshot=load()["scopes"][str(f)]
            a=dict(metric="certified",value=snapshot["certified"],fund=f,source="farms.csv",as_of="2026-09-30")
            b=dict(metric="acres",value=snapshot["acres"],fund=f,source="farms.csv",as_of="2026-09-30")
            if not b["value"]:raise ValueError("Managed acreage denominator is zero.")
            value=round(100*a["value"]/b["value"],2);evidence={"numerator":a,"denominator":b}
        else:
            evidence=get_metric(k,f);value=evidence["value"]
    elif s=="public_regional":
        if fund is not None:raise ValueError("WSDA regional data cannot be attributed to a fund.")
        if k=="wine_drip_share":
            if filters:raise ValueError("Wine drip share is defined for all wine-grape records; no extra filters.")
            a=summarize("Grape, Wine","Drip",include_mixed=True);b=summarize("Grape, Wine")
            if not b["mapped_acres"]:raise ValueError("Wine acreage denominator unavailable.")
            value=round(100*a["mapped_acres"]/b["mapped_acres"],2);evidence={"numerator":a,"denominator":b}
        else:
            evidence=summarize(crop,irrigation,survey_year,include_mixed)
            if not evidence["records"]:raise ValueError("No matching WSDA records; check filters.")
            value=evidence[k if k=="mapped_acres" else "records"]
    else:
        if fund is not None or filters:raise ValueError("Census county figures do not accept fund or WSDA field filters.")
        note_id,value=SOURCE_NOTE[k]
        evidence=next(x for x in research.corpus("public") if x["id"]==note_id)
    if type(value) not in (int,float) or not math.isfinite(value):
        raise ValueError("Invalid metric value.")
    observation=dict(metric_id=d["metric_id"],scope=s,unit=d["unit"],value=value,period=d["period"],source_ref=d["source_ref"],catalog_version=CAT["version"])
    if s=="simulated_portfolio":observation["fund"]=0 if fund is None else fund
    return dict(observation=observation,definition=d,evidence=evidence)

# Existing agent route codes still work. Portfolio numbers are resolved through this
# catalog, and regional responses carry the exact applicable canonical definition.
old_query=agent.query
ROUTES={d["resolver_key"]:d["metric_id"] for d in CAT["metrics"] if d["scope"]=="simulated_portfolio"}
def governed_query(route,q):
    if route in ROUTES and route!="certified_share":
        r=resolve(ROUTES[route],fund=fund_id(q));o=r["observation"];d=r["definition"];e=r["evidence"]
        scope=f'Fund {o["fund"]}' if o["fund"] else "all funds"
        unit="acres" if d["unit"]=="acre" else "farms" if d["unit"]=="count" else d["unit"]
        return dict(status="RESULT",tool="metric",sources=[e["source"]],evidence={**e,"definition":d},
                    answer=f'Synthetic portfolio · {scope} · {e.get("period") or e.get("as_of")} | {route}: {o["value"]:,} {unit}')
    out=old_query(route,q)
    if route in ("wheat","wine_grapes","wine_drip_only","wine_drip_inclusive","county_total"):
        out["metric_definitions"]=[define("regional.mapped_acres"),define("regional.mapped_records")]
    elif route=="wine_drip_share":out["metric_definitions"]=[define("regional.wine_drip_share")]
    return out
def install_bridge():
    agent.query=governed_query

# A separate page makes the ontology visible instead of introducing another marketing-only card.
UI=r"""
<script>
const semBaseRender=render,semOldGo=go;
const metricTerms=__CATALOG__;
let semScope='',semSearch='',semTerm='managed acreage',semFund=0,semResult=null,semBusy=false,semResolveScope='simulated_portfolio';
const scopeLabels={simulated_portfolio:"Simulated portfolio",public_regional:"WSDA regional inventory",public_census:"USDA Census 2022"};
function catalogNav(){
 const b=document.createElement('button');b.dataset.page='5';b.style.order='2';b.innerHTML=I('land')+'Catalog';b.className=page===5?'current':'';
 if(page===5){document.querySelectorAll('#nav button').forEach(el=>{el.classList.remove('current');el.removeAttribute('aria-current')});b.setAttribute('aria-current','page')}
 b.onclick=()=>go(5);$('nav').appendChild(b);
}
function showMetric(d){
 semTerm=d.metric_id;semResolveScope=d.scope;semFund=0;semResult=null;render();$('metric-resolver').scrollIntoView({behavior:'smooth',block:'center'});
}
function setSemScope(v){semScope=v;render()}
function setSemFind(v){semSearch=v;drawCatalogRows()}
function metricRows(){
 return metricTerms.metrics.filter(d=>(!semScope||d.scope===semScope)&&(!semSearch||JSON.stringify(d).toLowerCase().includes(semSearch.toLowerCase())));
}
function drawCatalogRows(){
 $('term-count').textContent=metricRows().length+' definitions';
 $('metric-rows').innerHTML=metricRows().map(d=>'<div style="border-top:1px solid #d7ded2;padding:16px 0"><div style="display:flex;gap:8px;align-items:center;justify-content:space-between;flex-wrap:wrap"><div><div class="kicker">'+esc(scopeLabels[d.scope])+' · '+esc(d.unit)+'</div><h3 style="margin:6px 0">'+esc(d.label)+'</h3><code style="font-size:12px">'+esc(d.metric_id)+'</code></div><button class="btn" onclick="showMetric(metricTerms.metrics['+metricTerms.metrics.indexOf(d)+'])">Resolve value →</button></div><p>'+esc(d.description)+'</p><details><summary style="cursor:pointer">Definition & lineage</summary><p><b>Formula</b> '+esc(d.formula)+'</p><p><b>Grain</b> '+esc(d.grain)+'</p><p><b>Period</b> '+esc(d.period)+'</p><p><b>Source</b> '+esc(d.source_ref)+'</p><p><b>Aliases</b> '+esc(d.aliases.join(', '))+'</p><p class="muted">'+esc(d.limitations)+'</p></details></div>').join('')||'<p class="muted">No matching definitions.</p>';
}
async function resolveMetric(q){
 if(semBusy)return;semTerm=q;semBusy=true;semResult=null;render();
 try{
  const r=await fetch('/semantic/resolve',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({term:q,scope:semResolveScope||null,fund:semResolveScope==="simulated_portfolio"?semFund:null})});
  if(!r.ok)throw Error();
  semResult=await r.json();
 }catch(e){semResult={error:'Unable to resolve this metric. Check the terminal.'}}
 finally{semBusy=false;if(page===5)render()}
}
function metricAnswer(){
 if(semBusy)return '<p role="status" class="muted">Resolving canonical definition…</p>';
 if(!semResult)return '';
 if(semResult.error)return '<p role="status" style="padding:12px;background:#fff4da;border-radius:10px">'+esc(semResult.error)+'</p>';
 const o=semResult.observation,d=semResult.definition;
 return '<div style="padding:17px 0" role="status"><div class="kicker">'+esc(scopeLabels[o.scope])+'</div><div class="answerNum">'+esc(o.unit==='USD'?'$'+fmt(o.value):fmt(o.value)+(o.unit==='percent'?'%':o.unit==='acre'?' acres':''))+'</div><h3>'+esc(d.label)+'</h3><p>'+esc(o.period)+'</p><p>Canonical ID · <code>'+esc(o.metric_id)+'</code></p><p>Formula · '+esc(d.formula)+'</p><p>Source · '+esc(d.source_ref)+'</p><p class="muted">'+esc(d.limitations)+'</p><details><summary>Verified evidence</summary><pre style="white-space:pre-wrap;overflow-wrap:anywhere">'+esc(JSON.stringify(semResult.evidence,null,2))+'</pre></details></div>';
}
function catalogPage(){
 const options=(selected,allLabel)=>'<option value="">'+allLabel+'</option>'+Object.keys(scopeLabels).map(s=>'<option value="'+s+'" '+(s===selected?'selected':'')+'>'+scopeLabels[s]+'</option>').join('');
 return '<section class="card" id="metric-resolver" style="margin-bottom:20px"><div class="kicker">LinkML ontology · '+esc(metricTerms.version)+'</div><h2>Resolve a business term</h2><p class="muted">One canonical definition per metric. The same term may require public or simulated scope to avoid ambiguity.</p>'+
 '<label class="filter">Data scope <select aria-label="Metric data scope" onchange="semResolveScope=this.value;semFund=0;semResult=null;render()" '+(semBusy?'disabled':'')+'>'+options(semResolveScope,'Choose automatically')+'</select></label> '+
 (semResolveScope==='simulated_portfolio'?'<label class="filter">Fund <select aria-label="Metric fund" onchange="semFund=+this.value;semResult=null;render()" '+(semBusy?'disabled':'')+'>'+scopes.map((s,i)=>'<option value="'+i+'" '+(semFund===i?'selected':'')+'>'+s+'</option>').join('')+'</select></label>':'')+
 '<form class="query" style="margin-top:14px" onsubmit="event.preventDefault();resolveMetric(this.elements.term.value)"><input name="term" aria-label="Metric alias" oninput="semTerm=this.value" required maxlength="180" value="'+esc(semTerm)+'" '+(semBusy?'disabled':'')+'><button aria-label="Resolve metric" '+(semBusy?'disabled':'')+'>'+I("up",19)+'</button></form>'+metricAnswer()+'</section>'+
 '<section class="card"><div class="kicker" id="term-count"></div><h2>Canonical metric definitions</h2><div style="display:flex;flex-wrap:wrap;gap:12px;margin:14px 0"><label class="filter">Collection <select aria-label="Catalog scope" onchange="setSemScope(this.value)">'+options(semScope,'All collections')+'</select></label><input aria-label="Find metric" placeholder="Search definitions" oninput="setSemFind(this.value)" value="'+esc(semSearch)+'" style="padding:9px;border:1px solid #d7ded2;border-radius:9px;font:inherit"></div><div id="metric-rows"></div><p class="muted">The catalog is read-only. Its versioned LinkML schema and JSON instance are included in the project.</p></section>';
}
render=function(){
 if(page!==5){semBaseRender();catalogNav();if(page===3){let foot=document.querySelector('footer div:last-child');if(foot)foot.textContent="Simulated portfolio · Local SQLite review"}return}
 page=2;semBaseRender();page=5;catalogNav();$('heading').textContent='Metric catalog';$('filters').innerHTML='<span class="asof">Canonical definitions · Version '+esc(metricTerms.version)+'</span>';
 document.querySelector('.demo').textContent='Governed metrics';
 $('main').innerHTML=catalogPage()+'<footer class="row"><div>TerraOps AI · Independent prototype</div><div>Read-only governed metrics</div></footer>';drawCatalogRows();
};
render();
</script>
"""

class Handler(workflow.Handler):
    def do_POST(self):
        if self.path!="/semantic/resolve":return super().do_POST()
        if self.headers.get("Host")!=self.server.host or self.headers.get("Origin")!="http://"+self.server.host or self.headers.get_content_type()!="application/json":
            return self.send_error(403)
        try:
            n=int(self.headers.get("Content-Length",0))
            if not 1<=n<=4096:raise ValueError("Invalid request size.")
            raw=json.loads(self.rfile.read(n))
            if not isinstance(raw,dict) or set(raw)!={"term","scope","fund"}:raise ValueError("Invalid request.")
            r=resolve(**raw)
        except (ValueError,KeyError,TypeError) as e:r={"error":str(e)}
        except OSError:r={"error":"Source evidence unavailable."}
        self.send_body(json.dumps(r).encode(),"application/json")

def serve(port=8766,store=None):
    install_bridge()
    live.render=geo.enhanced;live.Handler=Handler
    for part in (research.RESEARCH_UI,workflow.WORKFLOW_UI,UI.replace("__CATALOG__",json.dumps(CAT).replace("<",r"\u003c"))):
        if part not in live.SCRIPT:live.SCRIPT+=part
    server=live.serve(port);server.store=store or workflow.Store()
    return server

def mcp():
    from mcp.server.fastmcp import FastMCP
    app=FastMCP("TerraOps semantic")
    @app.tool()
    def metric(name:str,fund:int=0)->dict:
        """Resolve a portfolio metric by canonical ID or alias. 0 means all funds."""
        r=resolve(name,"simulated_portfolio",fund)
        return {**r["evidence"],"definition":r["definition"],"observation":r["observation"]}
    @app.tool()
    def define_term(term:str,scope:str|None=None)->dict:
        """Find canonical business definition, source, unit, formula and limits. Explicit scope disambiguates common aliases."""
        return define(term,scope)
    @app.tool()
    def resolve_metric(term:str,scope:str|None=None,fund:int|None=None,crop:str="",irrigation:str="",survey_year:int|None=None,include_mixed:bool=False)->dict:
        """Resolve a canonical metric. Portfolio and county scopes are isolated. Allowlisted regional filters only."""
        return resolve(term,scope,fund,crop,irrigation,survey_year,include_mixed)
    @app.tool()
    def metric_catalog()->dict:
        """List canonical metrics and their provenance."""
        return CAT
    @app.tool()
    def check_investor_letter()->dict:
        """Compare the original synthetic investor letter to the governed register."""
        return reconcile()
    @app.tool()
    def investor_letter()->str:
        """Read the original synthetic portfolio letter."""
        return load()["letter"]
    @app.tool()
    def regional_summary(crop:str="",irrigation:str="",survey_year:int|None=None,include_mixed:bool=False)->dict:
        """Read the regional inventory with typed filters. County only."""
        return summarize(crop,irrigation,survey_year,include_mixed)
    @app.tool()
    def regional_field(wsda_id:int)->dict:
        """Retrieve a WSDA record; no ownership inferred."""
        return field_by_id(wsda_id)
    @app.tool()
    def search_documents(question:str,scope:str="public")->dict:
        """Retrieve source notes or the synthetic investor letter."""
        return research.research(question,scope)
    app.run(transport="stdio")

def evaluate():
    cnt=0
    def check(name,ok):
        nonlocal cnt
        if not ok:raise AssertionError(name)
        cnt+=1;print("PASS",name)
    def value(*args,**kw):return resolve(*args,**kw)["observation"]["value"]
    for q,s,expect in [
        ("managed acreage","simulated_portfolio",18000),("organic acres","simulated_portfolio",8270),
        ("certified share","simulated_portfolio",45.94),("revenue","simulated_portfolio",6740000),
        ("mapped acreage","public_regional",596889.71),("regional record count","public_regional",8785),
        ("wine drip share","public_regional",99.41),("number of farms","public_census",894),
        ("land in farms","public_census",713416),("county sales","public_census",778562000),("cover crops","public_census",7)]:
        check(q+" · "+s,value(q,s)==expect)
    check("Fund-specific canonical value",value("portfolio.certified_acres",fund=2)==3150)
    check("NOI identity",value("portfolio.noi")==value("portfolio.revenue")-value("portfolio.expenses"))
    check("Filtered wine grapes",value("regional.mapped_records",crop="Grape, Wine")==385)
    check("Mixed drip label filter",value("regional.mapped_records",crop="Grape, Wine",irrigation="Drip",include_mixed=True)==380)
    for name,params in [
        ("Ambiguous acres",{"term":"acres"}),
        ("Ambiguous farm count",{"term":"farms"}),
        ("Invalid cross-scope",{"term":"portfolio.revenue","scope":"public_regional"}),
        ("Public fund attribution",{"term":"regional.mapped_acres","fund":0}),
        ("Census fund attribution",{"term":"census.farm_count","fund":1}),
        ("Portfolio regional filter",{"term":"portfolio.managed_acres","crop":"Wheat"}),
        ("Invalid fund type",{"term":"portfolio.revenue","fund":True}),
        ("Invalid extra wine filter",{"term":"regional.wine_drip_share","crop":"Wheat"}),
        ("Unknown metric",{"term":"water consumption"}),
    ]:
        try:resolve(**params)
        except ValueError:check(name,True)
        else:check(name,False)
    install_bridge()
    r=agent.ask("What is our portfolio revenue?")
    check("Ask Terra uses canonical resolver",r["status"]=="RESULT" and r["evidence"]["definition"]["metric_id"]=="portfolio.revenue")
    print(f"\n{cnt}/{cnt} checks passed")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--eval",action="store_true");p.add_argument("--mcp",action="store_true")
    a=p.parse_args()
    if a.eval:evaluate()
    elif a.mcp:mcp()
    else:
        with serve() as srv:
            url="http://"+srv.host;print("TerraOps semantic layer |",url,"| Control-C to stop")
            live.webbrowser.open(url)
            try:srv.serve_forever()
            except KeyboardInterrupt:pass
