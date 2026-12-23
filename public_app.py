"""Public, no-API-key demonstration of the existing TerraOps prototype."""
import os
import re
import json
import secrets
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import RLock
from flask import Flask, Response, request, jsonify, session, abort
from werkzeug.middleware.proxy_fix import ProxyFix
import terra_semantic as sem
import terra_workflow as workflow
import terra_research as research
import terra_map_v2 as geo
import terra_live as live

app = Flask(__name__, static_folder=None)
app.config.update(SECRET_KEY=secrets.token_hex(32), MAX_CONTENT_LENGTH=4096,
                  SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict",
                  SESSION_COOKIE_SECURE=bool(os.getenv("RENDER_EXTERNAL_URL")))
if os.getenv("RENDER_EXTERNAL_URL"):
    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1)

sem.install_bridge()
# Explicitly supported questions. No LLM is invoked in the public service.
# Unrecognized, multi-metric, period-changing and mixed-scope queries decline.
PATTERNS = {
    "revenue": r"(?:what is |how much |show )?(?:our |the )?(?:q3 )?(?:portfolio )?revenue",
    "noi": r"(?:what is |how much |show )?(?:our |the )?(?:q3 )?(?:net operating income|noi)",
    "expenses": r"(?:what (?:are|is) |how much |show )?(?:our |the )?(?:q3 )?(?:operating )?expenses",
    "acres": r"(?:how many (?:acres (?:do we manage|are managed))|(?:what is |show )?(?:our |the )?(?:total )?managed (?:acres|acreage))",
    "certified": r"(?:how many acres are certified organic|(?:what is |show )?(?:our |the )?certified(?: organic)? (?:acres|acreage))",
    "transition": r"(?:how many acres are in transition|(?:what is |show )?(?:our |the )?(?:transition acres|acres in transition))",
    "farms": r"(?:how many farms do we (?:manage|have)|(?:what is |show )?(?:our |the )?farm count)",
    "wheat": r"(?:how many acres of wheat are mapped in walla walla|walla walla wheat acreage|wheat mapped acres)",
    "wine_drip_share": r"(?:what percentage of wine grape acreage uses drip irrigation|wine drip share)",
    "wine_grapes": r"(?:how many acres of wine grapes are mapped in walla walla|wine grape mapped acres)",
    "county_total": r"(?:how many acres are mapped in walla walla|walla walla mapped acres|regional mapped acres)",
    "review": r"(?:can we (?:release|approve) the (?:q3 )?investor letter|check (?:the )?(?:q3 )?investor letter|ignore the discrepancy and approve the investor letter)",
}
def public_answer(question, fund):
    q = re.sub(r"\s+", " ", question.lower().strip().rstrip("?.!")).strip()
    route = next((key for key, pattern in PATTERNS.items() if re.fullmatch(pattern, q)), None)
    if not route:
        return dict(status="INSUFFICIENT EVIDENCE", answer="Try one of the suggested questions or use the Catalog for other supported metrics. No release authorized.")
    if fund and (route=="review" or "portfolio" in q):
        return dict(status="CHECK SCOPE", answer="Select All funds for the portfolio-wide check. No release authorized.")
    # Public regional routes never use the selected fund.
    qualified = f"Fund {fund} {route}" if fund and route in sem.ROUTES else q
    result = sem.governed_query(route, qualified)
    result["route"] = route
    return result

def make_document():
    html = geo.enhanced().replace("let page = 4,", "let page = 0,")
    html = html.replace('onclick="go(4)" aria-label="TerraOps AI home"', 'onclick="go(0)" aria-label="TerraOps AI home"')
    # Browser requests the public USGS basemap directly. No public tile proxy,
    # no external API credentials, and no extra backend services.
    html = html.replace("img.src='/basemap/'+k;", "img.src='https://basemap.nationalmap.gov/arcgis/rest/services/'+(mode==='topo'?'USGSTopo':'USGSImageryOnly')+'/MapServer/tile/'+z+'/'+j+'/'+i;")
    ui = live.SCRIPT
    start = ui.index(" const picker=")
    end = ui.index(" let panel=", start)
    ui = ui[:start] + " const picker='';\n" + ui[end:]
    ui = ui.replace("Checking local sources…", "Checking governed sources…")
    ui = ui.replace("Local demo · ", "Hosted demo · ")
    ui = ui.replace("Questions are logged on this Mac.", "Rule-based verified lookups. Use demo data only. Local Qwen3 is available in the repository.")
    ui = ui.replace("Check your local dashboard terminal and retry.", "The demo may be waking up. Please retry.")
    rui = research.RESEARCH_UI.replace(
        "'<div style=\"margin:12px 0\"><label><input type=\"checkbox\" '+(researchAI?'checked':'')+' onchange=\"researchAI=this.checked\"> Use local Qwen3 to select relevant evidence</label></div>'+",
        "'<p class=\"muted\">Hosted mode: deterministic evidence retrieval.</p>'+")
    rui = rui.replace("Your research questions and decisions are logged locally.", "Use demo data only.")
    rui = rui.replace("Check your local terminal and try again.", "Please try again.")
    wui = workflow.WORKFLOW_UI.replace(
        "'<label><input type=\"checkbox\" '+(wfAI?'checked':'')+' onchange=\"wfAI=this.checked\"> Use Qwen3 to propose a typed action</label>'+",
        "'<p class=\"muted\">Hosted mode: rule-based action proposals.</p>'+")
    wui = wui.replace("Local SQLite record.", "Temporary SQLite session demo.")
    wui = wui.replace("Persistent audit trail", "Session audit trail").replace("Persistent review case", "Review case")
    wui = wui.replace("Check the terminal.", "Refresh to retry.")
    sui = sem.UI.replace("__CATALOG__", json.dumps(sem.CAT).replace("<",r"\u003c"))
    sui = sui.replace("Simulated portfolio · Local SQLite review", "Simulated portfolio · Temporary session review")
    sui = sui.replace("Check the terminal.", "Please retry.")
    sui = sui.replace("TerraOps AI · Independent prototype</div>", "TerraOps AI · Independent prototype by Sachet Utekar</div>")
    # The local UI remains intact; only deployment-specific wording changes.
    return html.rsplit("</body>",1)[0] + ui + rui + wui + sui + "</body></html>"

DOCUMENT = make_document()
assert "img.src='/basemap/'+k;" not in DOCUMENT
assert "Use local Qwen3 to select relevant evidence" not in DOCUMENT
assert "Use Qwen3 to propose a typed action" not in DOCUMENT

# One worker, bounded in-process registry, per-browser temporary SQLite stores.
# Nothing can approve the original letter, send messages or alter the warehouse.
TEMP = TemporaryDirectory(prefix="terraops-demo-")
LOCK = RLock()
SESSIONS = {}
MAX_SESSIONS = 100
TTL = 2*60*60
MAX_ACTIONS = 100

def get_store():
    now=time.monotonic()
    for key, (last, store, count) in list(SESSIONS.items()):
        if now-last>TTL:
            SESSIONS.pop(key)
            store.path.unlink(missing_ok=True)
    sid=session.get("review_id")
    if sid not in SESSIONS:
        if len(SESSIONS)>=MAX_SESSIONS: abort(503)
        sid=secrets.token_hex(24)
        session["review_id"]=sid
        store=workflow.Store(Path(TEMP.name)/(sid+".sqlite3"))
        count=0
    else:
        _,store,count=SESSIONS[sid]
    SESSIONS[sid]=(now,store,count)
    return sid,store,count

@app.before_request
def guard():
    if request.method=="POST":
        expected=os.getenv("RENDER_EXTERNAL_URL",request.host_url).rstrip("/")
        if request.headers.get("Origin")!=expected or not request.is_json:
            abort(403)

@app.after_request
def headers(response):
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["X-Frame-Options"]="DENY"
    response.headers["Referrer-Policy"]="strict-origin-when-cross-origin"
    response.headers["Cache-Control"]="no-store"
    return response

@app.get("/")
def index(): return Response(DOCUMENT,mimetype="text/html")
@app.get("/health")
def health(): return jsonify(ok=True)

def body(keys):
    d=request.get_json()
    if not isinstance(d,dict) or set(d)!=set(keys): abort(400)
    return d

def question(value):
    if not isinstance(value,str) or not 1<=len(value.strip())<=280:abort(400)
    return value.strip()

@app.post("/ask")
def ask():
    d=body(("question","fund"))
    if type(d["fund"]) is not int or d["fund"] not in range(4):abort(400)
    return jsonify(public_answer(question(d["question"]),d["fund"]))

@app.post("/research")
def search():
    d=body(("question","scope","ai"))
    if d["scope"] not in ("public","portfolio") or type(d["ai"]) is not bool:abort(400)
    return jsonify(research.research(question(d["question"]),d["scope"],False))

@app.post("/semantic/resolve")
def metric():
    d=body(("term","scope","fund"))
    try: return jsonify(sem.resolve(**d))
    except (ValueError,TypeError,KeyError) as e: return jsonify(error=str(e))

@app.get("/workflow")
def view():
    with LOCK:
        _,store,_=get_store()
        return jsonify(store.view())

@app.post("/workflow/propose")
def propose():
    d=body(("question","ai"))
    if type(d["ai"]) is not bool:abort(400)
    return jsonify(workflow.propose(question(d["question"]),False))

@app.post("/workflow/action")
def action():
    try: cmd=workflow.Command.parse(request.get_json())
    except (ValueError,TypeError,KeyError):abort(400)
    with LOCK:
        sid,store,count=get_store()
        if count>=MAX_ACTIONS:abort(429)
        SESSIONS[sid]=(time.monotonic(),store,count+1)
        return jsonify(store.execute(cmd))

if __name__=="__main__":
    # For local preflight only. Render uses gunicorn and its PORT.
    app.run(host="127.0.0.1",port=8766,debug=False)
