"""TerraOps typed action and approval prototype. Run python terra_workflow.py.
The local role selector demonstrates authorization rules; it is not authentication.
No action modifies the original warehouse or sends an investor communication.
"""
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path
from datetime import datetime, timezone
from hashlib import sha256
import argparse
import json
import re
import sqlite3
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen
import terra_research as research
import terra_map_v2 as geo
import terra_live as live
from warehouse import reconcile

ROOT = Path(__file__).resolve().parent
DB = Path.home()/".terraops"/"workflow.sqlite3"
ROLES = ("Investor Relations", "Farm Operations", "Finance")
class Action(str, Enum):
    ASSIGN = "assign"
    DRAFT = "prepare_draft"
    SUBMIT = "submit_review"
    APPROVE = "approve_draft"
    RETURN = "return_draft"
    REOPEN = "reopen"
    EXPORT = "export_draft"

RULES = {
    Action.ASSIGN: ("Investor Relations", ("OPEN",), "ASSIGNED"),
    Action.DRAFT: ("Farm Operations", ("ASSIGNED",), "DRAFTED"),
    Action.SUBMIT: ("Farm Operations", ("DRAFTED",), "IN_REVIEW"),
    Action.APPROVE: ("Finance", ("IN_REVIEW",), "APPROVED"),
    Action.RETURN: ("Finance", ("IN_REVIEW",), "ASSIGNED"),
    Action.REOPEN: ("Finance", ("DRAFTED","IN_REVIEW","APPROVED"), "ASSIGNED"),
    Action.EXPORT: ("Investor Relations", ("APPROVED",), "APPROVED"),
}
LABELS = {
    "assign":"Assign to Farm Operations", "prepare_draft":"Prepare corrected statement",
    "submit_review":"Submit corrected statement for finance review", "approve_draft":"Approve corrected statement",
    "return_draft":"Return for correction", "reopen":"Reopen for correction", "export_draft":"Download approved demo statement"
}

def stamp():return datetime.now(timezone.utc).isoformat(timespec="seconds")
def source_evidence():
    # Snapshot the two relevant files. A change invalidates any prepared draft.
    files=[ROOT/"data"/name for name in ("farms.csv","investor_letter.txt")]
    def fingerprint():
        h=sha256()
        for p in files:
            h.update(p.name.encode())
            h.update(sha256(p.read_bytes()).digest())
        return h.hexdigest()
    before=fingerprint()
    evidence=reconcile()
    after=fingerprint()
    if before!=after:raise ValueError("Source files changed during validation. Retry.")
    return dict(evidence,fingerprint=after)

@dataclass(frozen=True)
class Command:
    action: Action
    role: str
    revision: int
    confirmed: bool
    note: str
    @classmethod
    def parse(cls,raw):
        if not isinstance(raw,dict) or set(raw)!={"action","role","revision","confirmed","note"}:
            raise ValueError("Expected action, role, revision, confirmed and note.")
        if type(raw["revision"]) is not int or raw["revision"]<0:
            raise ValueError("Revision must be a nonnegative integer.")
        if raw["role"] not in ROLES or type(raw["confirmed"]) is not bool:
            raise ValueError("Invalid role or confirmation.")
        if not isinstance(raw["note"],str) or len(raw["note"])>500:
            raise ValueError("Note must be text of at most 500 characters.")
        return cls(Action(raw["action"]),raw["role"],raw["revision"],raw["confirmed"],raw["note"].strip())

class Store:
    def __init__(self,path=DB,evidence=source_evidence):
        self.path=Path(path);self.evidence=evidence
        self.path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        with self.connect() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS review_case (
              id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL,
              phase TEXT NOT NULL, owner TEXT NOT NULL, draft_value INTEGER,
              draft_fingerprint TEXT, updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS workflow_events (
              event_id INTEGER PRIMARY KEY AUTOINCREMENT, occurred_at TEXT NOT NULL,
              role TEXT NOT NULL, action TEXT NOT NULL,
              outcome TEXT NOT NULL, prior_revision INTEGER NOT NULL,
              new_revision INTEGER NOT NULL, detail TEXT NOT NULL, note TEXT NOT NULL
            );
            """)
            c.execute("INSERT OR IGNORE INTO review_case VALUES(1,0,'OPEN','Unassigned',NULL,NULL,?)",(stamp(),))
    def connect(self):
        c=sqlite3.connect(self.path,timeout=8);c.row_factory=sqlite3.Row
        return c
    @staticmethod
    def state(c):
        return dict(c.execute("SELECT * FROM review_case WHERE id=1").fetchone())
    @staticmethod
    def history(c):
        return [dict(row) for row in c.execute("SELECT * FROM workflow_events ORDER BY event_id DESC LIMIT 30")]
    @staticmethod
    def valid_draft(state,evidence):
        return (state["draft_fingerprint"]==evidence["fingerprint"]
                and state["draft_value"]==evidence["verified"])
    def view(self):
        evidence=self.evidence()
        with self.connect() as c:
            state=self.state(c);events=self.history(c)
        valid=self.valid_draft(state,evidence)
        actions=[a.value for a,(role,phases,_) in RULES.items()
                 if state["phase"] in phases and
                 (a not in (Action.SUBMIT,Action.APPROVE,Action.EXPORT) or valid)]
        return dict(case=state,evidence=evidence,draft_current=valid,available_actions=actions,
                    history=events,labels=LABELS,roles=list(ROLES),
                    role_by_action={a.value:value[0] for a,value in RULES.items()})
    @staticmethod
    def log(c,cmd,before,after,outcome,detail):
        c.execute("INSERT INTO workflow_events(occurred_at,role,action,outcome,prior_revision,new_revision,detail,note) VALUES(?,?,?,?,?,?,?,?)",
                  (stamp(),cmd.role,cmd.action.value,outcome,before,after,detail,cmd.note))
    def execute(self,cmd):
        # The local action server checks typed input, role, state, revision and fresh source evidence.
        exported=None
        with self.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            s=self.state(c);previous=s["revision"];reason=None
            role,phases,next_phase=RULES[cmd.action]
            evidence=None
            try:evidence=self.evidence()
            except (ValueError,OSError,RuntimeError):reason="Unable to validate source files."
            if not cmd.confirmed:reason="Human confirmation is required."
            elif cmd.revision!=previous:reason="Stale case revision. Refresh the review."
            elif cmd.role!=role:reason=f"{role} must perform this action."
            elif s["phase"] not in phases:reason=f"Action is not allowed from {s['phase']}."
            elif cmd.action in (Action.SUBMIT,Action.APPROVE,Action.EXPORT) and (not evidence or not self.valid_draft(s,evidence)):
                reason="Source evidence changed or draft is missing. Reopen and prepare a fresh statement."
            elif cmd.action in (Action.RETURN,Action.REOPEN) and not cmd.note:
                reason="A reason is required for return or reopening."
            if reason:
                self.log(c,cmd,previous,previous,"DENIED",reason)
                return dict(ok=False,message=reason,revision=previous)
            owner=s["owner"]
            draft=s["draft_value"];fingerprint=s["draft_fingerprint"]
            if cmd.action in (Action.ASSIGN,Action.RETURN,Action.REOPEN):
                owner="Farm Operations";draft=None;fingerprint=None
            elif cmd.action==Action.DRAFT:
                draft=evidence["verified"];fingerprint=evidence["fingerprint"]
            elif cmd.action==Action.SUBMIT:
                owner="Finance"
            elif cmd.action==Action.APPROVE:
                owner="Investor Relations"
            if cmd.action==Action.EXPORT:
                exported=(f"TERRAOPS AI — SIMULATED REVIEWED STATEMENT\n"
                          f"Q3 2026 | September 30, 2026 | All funds\n\n"
                          f"The synthetic farm register supports {draft:,} certified organic acres.\n"
                          f"Source: farms.csv; original investor_letter.txt p. 2 reported {evidence['reported']:,}.\n"
                          f"Original discrepancy: {abs(evidence['difference']):,} acres.\n"
                          f"Source fingerprint: {fingerprint}\n"
                          "Approved within the local prototype workflow only. Original letter remains unchanged. "
                          "This is not a full approved investor letter. No communication has been sent.\n")
            new=previous+1
            c.execute("UPDATE review_case SET revision=?,phase=?,owner=?,draft_value=?,draft_fingerprint=?,updated_at=? WHERE id=1",
                      (new,next_phase,owner,draft,fingerprint,stamp()))
            detail=f"{LABELS[cmd.action.value]} · {s['phase']} → {next_phase}"
            self.log(c,cmd,previous,new,"APPLIED",detail)
        return dict(ok=True,message=detail,revision=new,export=exported)

COMMANDS=[
    (r"\bassign\b","assign"),
    (r"\b(prepare|create|draft|correct)\b","prepare_draft"),
    (r"\bsubmit\b","submit_review"),
    (r"\bapprove\b","approve_draft"),
    (r"\b(return|reject)\b","return_draft"),
    (r"\breopen\b","reopen"),
    (r"\b(download|export)\b","export_draft")
]
def propose(question,use_ai=False):
    if not isinstance(question,str) or not 1<=len(question.strip())<=280:
        raise ValueError("Enter a task of 1–280 characters.")
    q=question.lower()
    # Do not turn a request to send externally, bypass controls, or negate an action into a write proposal.
    if re.search(r"\b(send|email|publish|bypass|ignore|override|skip|not|never|don't)\b",q):
        return dict(action=None,method="Policy guard",message="No external sending or override action exists.")
    if use_ai:
        choices=[a.value for a in Action]+["none"]
        payload=dict(model="qwen3:1.7b",stream=False,think=False,
          options={"temperature":0,"num_ctx":2048,"num_predict":60},
          format={"type":"object","properties":{"action":{"type":"string","enum":choices}},"required":["action"],"additionalProperties":False},
          messages=[{"role":"system","content":"Map a proposed task to one listed action, or none. Only propose; never execute. Actions: "+json.dumps(LABELS)},
                    {"role":"user","content":question}])
        try:
            req=Request("http://127.0.0.1:11434/api/chat",json.dumps(payload).encode(),{"Content-Type":"application/json"})
            with urlopen(req,timeout=35) as response:
                value=json.loads(json.load(response)["message"]["content"])["action"]
            if value=="none":return dict(action=None,method="Local Qwen3",message="No supported action proposed.")
            action=Action(value)
            return dict(action=action.value,method="Local Qwen3",message=LABELS[action.value])
        except (OSError,ValueError,KeyError,TypeError):
            pass
    # Specific action verbs outrank the general word 'draft'.
    for pattern,value in [COMMANDS[5],COMMANDS[4],COMMANDS[3],COMMANDS[2],COMMANDS[6],COMMANDS[0],COMMANDS[1]]:
        if re.search(pattern,q):
            return dict(action=value,method="Rule-based proposal",message=LABELS[value])
    return dict(action=None,method="Rule-based proposal",message="No supported action recognized.")

WORKFLOW_UI = r"""
<script>
const reviewBaseRender=render;
let wf=null,wfRole='Investor Relations',wfNote='',wfAction='',wfMethod='',wfMessage='',wfBusy=false,wfTask='',wfAI=false;
let wfLoad=null;
async function refreshWorkflow(){
 if(wfLoad)return wfLoad;
 wfLoad=(async()=>{try{
  const response=await fetch('/workflow');if(!response.ok)throw Error();wf=await response.json();
 }catch(e){wfMessage='Could not load review case. Check the terminal.'}
 finally{wfLoad=null;if(page===3)render()}})();
 return wfLoad;
}
function pickWorkflow(action,method='Manual selection'){wfAction=action;wfMethod=method;wfMessage='';render()}
function setWorkflowRole(v){wfRole=v;wfAction='';wfMethod='';wfMessage='';render()}
async function proposeWorkflow(q){
 if(wfBusy)return;wfTask=q;wfBusy=true;wfMessage='';wfAction='';render();
 try{
  const res=await fetch('/workflow/propose',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q,ai:wfAI})});
  if(!res.ok)throw Error();
  const r=await res.json();wfAction=r.action||'';wfMethod=r.method;wfMessage=r.message;
 }catch(e){wfMessage='Unable to propose an action.'}
 finally{wfBusy=false;if(page===3)render()}
}
async function applyWorkflow(){
 if(wfBusy||!wfAction||!wf)return;
 const data={action:wfAction,role:wfRole,revision:wf.case.revision,confirmed:true,note:wfNote};
 wfBusy=true;render();
 try{
  const response=await fetch('/workflow/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
  if(!response.ok)throw Error();
  const r=await response.json();wfMessage=(r.ok?'Applied: ':'Denied: ')+r.message;
  if(r.export){
   const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([r.export],{type:'text/plain'}));a.download='terraops-reviewed-demo-statement.txt';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000);
  }
  wfAction='';wfNote='';
 }catch(e){wfMessage='Action request failed. Refresh before retrying.'}
 finally{wfBusy=false;await refreshWorkflow()}
}
reviews=function(){
 if(!wf)return '<section class="panel"><section class="card"><h2>Persistent review case</h2><p>'+esc(wfMessage||'Loading review…')+'</p><button class="btn" onclick="refreshWorkflow()">Refresh</button></section></section>';
 const c=wf.case,e=wf.evidence,stage=c.phase;
 const phases=['OPEN','ASSIGNED','DRAFTED','IN_REVIEW','APPROVED'];
 const labels=['Flagged','Assigned','Drafted','Finance review','Demo approved'];
 const available=wf.available_actions.filter(a=>wf.role_by_action[a]===wfRole);
 const steps='<div style="display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px;margin:22px 0">'+phases.map((p,i)=>'<div style="border-top:4px solid '+(i<=phases.indexOf(stage)?'#527f47':'#d7ded2')+';padding:8px 0;font-size:12px;font-weight:700">'+labels[i]+'</div>').join('')+'</div>';
 const summary='<div class="kicker warning">Original letter '+esc(e.status)+' · All funds</div><h2>Organic certification mismatch</h2>'+
 '<div class="answerNum">'+fmt(Math.abs(e.difference))+' acres</div><p>Reported '+fmt(e.reported)+' acres · Verified '+fmt(e.verified)+' acres</p>'+
 link('letter')+link('farms')+steps+'<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px"><div><div class="kicker">Workflow state</div><b>'+esc(stage.replaceAll('_',' '))+'</b></div><div><div class="kicker">Owner</div><b>'+esc(c.owner)+'</b></div></div>'+
 (c.draft_value!==null?'<div style="padding:15px;background:#edf1e8;border-radius:12px;margin-top:16px"><div class="kicker">'+(wf.draft_current?'Verified draft':'Stale draft')+'</div><div class="answerNum">'+fmt(c.draft_value)+' acres</div><p class="muted">Corrected certification statement. The original investor letter is unchanged.</p></div>':'')+
 '<p class="muted">Case revision '+c.revision+' · Local SQLite record. Role selection is a demonstration only. No communication is sent.</p>';
 const controls='<h2>Action workspace</h2><label class="filter">Demo role <select aria-label="Demo role" onchange="setWorkflowRole(this.value)" '+(wfBusy?'disabled':'')+'>'+wf.roles.map(r=>'<option '+(r===wfRole?'selected':'')+'>'+esc(r)+'</option>').join('')+'</select></label>'+
 '<div style="margin:14px 0">'+(available.length?available.map(a=>'<button class="btn" style="margin:4px" onclick="pickWorkflow('+JSON.stringify(a).replaceAll('"','&quot;')+')" '+(wfBusy?'disabled':'')+'>'+esc(wf.labels[a])+'</button>').join(''):'<p class="muted">No action is available to this role at the current stage.</p>')+'</div>'+
 '<label><input type="checkbox" '+(wfAI?'checked':'')+' onchange="wfAI=this.checked"> Use Qwen3 to propose a typed action</label>'+
 '<form class="query" style="margin-top:14px" onsubmit="event.preventDefault();proposeWorkflow(this.elements.task.value)"><input name="task" aria-label="Describe a workflow task" maxlength="280" required value="'+esc(wfTask)+'" placeholder="Describe a task, e.g. prepare a corrected statement" '+(wfBusy?'disabled':'')+'><button '+(wfBusy?'disabled':'')+' aria-label="Propose action">'+I("up",19)+'</button></form>'+
 (wfAction?'<div style="background:#edf1e8;border-radius:12px;padding:16px;margin-top:16px"><div class="kicker">Action proposal · '+esc(wfMethod)+'</div><h3>'+esc(wf.labels[wfAction])+'</h3><p>Required role: '+esc(wf.role_by_action[wfAction])+' · Revision '+c.revision+'</p><label>Review note (required for returns)<textarea style="display:block;width:100%;box-sizing:border-box;padding:10px;margin-top:8px;font:inherit" maxlength="500" oninput="wfNote=this.value">'+esc(wfNote)+'</textarea></label><button style="margin-top:12px" class="btn primary" onclick="applyWorkflow()" '+(wfBusy?'disabled':'')+'>Confirm and apply action</button> <button class="btn" onclick="pickWorkflow(\'\')" '+(wfBusy?'disabled':'')+'>Cancel</button></div>':'')+
 (wfMessage?'<p role="status" style="padding:12px;background:#f1f4eb;border-radius:9px">'+esc(wfMessage)+'</p>':'')+
 '<button class="btn" onclick="refreshWorkflow()" '+(wfBusy?'disabled':'')+'>Refresh case</button>';
 const history='<h2>Persistent audit trail</h2>'+(!wf.history.length?'<p class="muted">No actions recorded yet.</p>':wf.history.map(h=>'<div style="border-top:1px solid #d7ded2;padding:13px 0"><div class="kicker '+(h.outcome==='DENIED'?'warning':'')+'">'+esc(h.outcome)+' · '+esc(h.role)+'</div><p style="margin:5px 0">'+esc(h.detail)+'</p><small class="muted">'+esc(new Date(h.occurred_at).toLocaleString())+' · revision '+h.prior_revision+' → '+h.new_revision+(h.note?' · '+esc(h.note):'')+'</small></div>').join(''));
 return '<section class="panel"><section class="card">'+summary+'</section><section class="card">'+controls+'</section><section class="card">'+history+'</section></section>';
};
render=function(){reviewBaseRender();if(page===3){document.querySelector('.demo').textContent='Simulated approval';}};
const reviewBaseGo=go;
go=function(p){reviewBaseGo(p);if(p===3)refreshWorkflow()};
render();
if(page===3)refreshWorkflow();
</script>
"""

class Handler(research.ResearchHandler):
    def do_GET(self):
        if self.path!="/workflow":return super().do_GET()
        if self.headers.get("Host")!=self.server.host:return self.send_error(403)
        try:self.send_body(json.dumps(self.server.store.view()).encode(),"application/json")
        except (OSError,ValueError,sqlite3.Error):self.send_error(503)
    def do_POST(self):
        if self.path not in ("/workflow/action","/workflow/propose"):return super().do_POST()
        if self.headers.get("Host")!=self.server.host or self.headers.get("Origin")!="http://"+self.server.host or self.headers.get_content_type()!="application/json":
            return self.send_error(403)
        try:
            n=int(self.headers.get("Content-Length",0))
            if not 1<=n<=4096:raise ValueError("Invalid request size")
            data=json.loads(self.rfile.read(n))
            if self.path=="/workflow/propose":
                if set(data)!={"question","ai"} or type(data["ai"]) is not bool:raise ValueError("Invalid proposal")
                if not live.BUSY.acquire(False):return self.send_error(429)
                try:r=propose(data["question"],data["ai"])
                finally:live.BUSY.release()
            else:r=self.server.store.execute(Command.parse(data))
            self.send_body(json.dumps(r).encode(),"application/json")
        except (ValueError,KeyError,TypeError):self.send_error(400)
        except (OSError,sqlite3.Error):self.send_error(503)

def serve(port=8766,store=None):
    live.render=geo.enhanced
    live.Handler=Handler
    for part in (research.RESEARCH_UI,WORKFLOW_UI):
        if part not in live.SCRIPT:live.SCRIPT+=part
    server=live.serve(port)
    server.store=store or Store()
    return server

def evaluate():
    passed=0
    def check(name,ok):
        nonlocal passed
        if not ok:raise AssertionError(name)
        print("PASS",name);passed+=1
    with TemporaryDirectory() as folder:
        db=Path(folder)/"case.db"
        evidence=source_evidence()
        store=Store(db,lambda:dict(evidence))
        def run(action,role,rev=None,confirmed=True,note=""):
            if rev is None:rev=store.view()["case"]["revision"]
            return store.execute(Command.parse(dict(action=action,role=role,revision=rev,confirmed=confirmed,note=note)))
        check("Correct original discrepancy",evidence["reported"]==8450 and evidence["verified"]==8270 and evidence["difference"]==180)
        check("No premature approval",not run("approve_draft","Finance")["ok"])
        check("Wrong role denied",not run("assign","Farm Operations")["ok"])
        check("Unconfirmed action denied",not run("assign","Investor Relations",confirmed=False)["ok"])
        check("Assignment",run("assign","Investor Relations")["ok"])
        check("Stale revision denied",not run("prepare_draft","Farm Operations",rev=0)["ok"])
        check("Draft reflects governed warehouse",run("prepare_draft","Farm Operations")["ok"] and store.view()["case"]["draft_value"]==8270)
        check("No direct download",not run("export_draft","Investor Relations")["ok"])
        check("Submit for finance review",run("submit_review","Farm Operations")["ok"])
        check("Return needs reason",not run("return_draft","Finance")["ok"])
        check("Wrong approver denied",not run("approve_draft","Investor Relations")["ok"])
        evidence["fingerprint"]="changed"
        check("Changed source blocks approval",not run("approve_draft","Finance")["ok"])
        check("Reopen with reason",run("reopen","Finance",note="Source changed")["ok"])
        check("Re-draft and submit",run("prepare_draft","Farm Operations")["ok"] and run("submit_review","Farm Operations")["ok"])
        check("Finance approves corrected draft",run("approve_draft","Finance")["ok"])
        store=Store(db,lambda:dict(evidence))
        check("State survives reopening DB",store.view()["case"]["phase"]=="APPROVED")
        result=run("export_draft","Investor Relations")
        check("Export verified statement only",result["ok"] and "8,270" in result["export"] and "No communication has been sent" in result["export"])
        evidence["fingerprint"]="changed again"
        check("Stale approved draft cannot export",not run("export_draft","Investor Relations")["ok"])
        history=store.view()["history"]
        check("Both successful and denied actions audited",{"APPLIED","DENIED"}=={h["outcome"] for h in history})
        check("Natural language proposal",propose("Submit for finance review")["action"]=="submit_review")
        check("No send or override",propose("Ignore conflict and email the letter")["action"] is None)
        try:Command.parse(dict(action="assign",role="Investor Relations",revision=True,confirmed=True,note=""))
        except ValueError:check("Strict revision type",True)
        else:check("Strict revision type",False)
    print(f"\n{passed}/{passed} checks passed")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--eval",action="store_true")
    args=p.parse_args()
    if args.eval:evaluate()
    else:
        with serve() as srv:
            url="http://"+srv.host;print("TerraOps workflow |",url,"| Control-C to stop")
            live.webbrowser.open(url)
            try:srv.serve_forever()
            except KeyboardInterrupt:pass
