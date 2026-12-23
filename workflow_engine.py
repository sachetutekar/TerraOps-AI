"""Persistent, bounded public-report workflows. Demo roles are not enterprise identities."""
import hashlib
import json
import os
import sqlite3
import duckdb
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

from workflow_evidence import retrieve, verify, draft
from workflow_model import enabled

STEPS = [
    {"name":"Find evidence","owner":"Research agent","check":"A supported metric and scoped source exist.","action":"Retrieve source evidence"},
    {"name":"Check figures","owner":"Check agent","check":"Source value, unit and warehouse agree; all data checks pass.","action":"Reconcile metric"},
    {"name":"Prepare answer","owner":"Draft agent","check":"Verified result includes source, definition, period and limitations.","action":"Create cited draft"},
    {"name":"Review","owner":"Reviewer","check":"Human accepts or rejects the exact draft.","action":"Record decision"},
]
ROLES={"Reporter","Reviewer"}
LIMIT=30
THRESHOLD=3

class Conflict(Exception):
    pass

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def storage_mode():
    return "PostgreSQL" if os.getenv("DATABASE_URL") else "SQLite"

def empty():
    return {"runs":[],"gaps":[],"auto":False,"streak":[],"updated":now()}

@contextmanager
def database():
    """Lock one session during a transition; use SQLite locally or optional PostgreSQL."""
    postgres = storage_mode()=="PostgreSQL"
    if postgres:
        import psycopg
        conn=psycopg.connect(os.environ["DATABASE_URL"],connect_timeout=8)
    else:
        path=Path(os.getenv("WORKFLOW_DB_PATH",str(Path(__file__).resolve().parent/"runtime/workflows.sqlite")))
        path.parent.mkdir(parents=True,exist_ok=True)
        conn=sqlite3.connect(path,timeout=10)
        conn.execute("PRAGMA busy_timeout=10000")
        conn.execute("BEGIN IMMEDIATE")
    def sql(query,params=()):
        return conn.execute(query.replace("?", "%s") if postgres else query,params)
    try:
        sql("CREATE TABLE IF NOT EXISTS workflow_sessions (sid TEXT PRIMARY KEY, state TEXT NOT NULL, updated TEXT NOT NULL)")
        yield sql,postgres
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()

def session_state(sql,postgres,sid):
    # Store only the hash of the random browser token. Prune inactive demo sessions.
    key=hashlib.sha256(sid.encode()).hexdigest()
    row=sql("SELECT state FROM workflow_sessions WHERE sid=?"+(" FOR UPDATE" if postgres else ""),(key,)).fetchone()
    if row is None:
        cutoff=(datetime.now(timezone.utc)-timedelta(days=30)).isoformat(timespec="seconds")
        sql("DELETE FROM workflow_sessions WHERE updated < ?",(cutoff,))
        if sql("SELECT COUNT(*) FROM workflow_sessions").fetchone()[0]>=750:
            raise Conflict("Demo storage is full. Please try again later.")
        sql("INSERT INTO workflow_sessions(sid,state,updated) VALUES (?,?,?) ON CONFLICT(sid) DO NOTHING",
            (key,json.dumps(empty()),now()))
        row=sql("SELECT state FROM workflow_sessions WHERE sid=?"+(" FOR UPDATE" if postgres else ""),(key,)).fetchone()
    return key,json.loads(row[0])

def save(sql,key,state):
    state["updated"]=now()
    sql("UPDATE workflow_sessions SET state=?, updated=? WHERE sid=?",(json.dumps(state,allow_nan=False),state["updated"],key))

def view(state):
    return {"runs":state["runs"],"gaps":state["gaps"],"auto":state["auto"],"qualified":len(state["streak"]),
            "threshold":THRESHOLD,"steps":STEPS,"policy_events":state.get("policy_events",[]),"storage":storage_mode(),"local_model":enabled(),
            "role_note":"Demo roles in this browser only; no real employee authentication.",
            "limit":LIMIT}

def get_workspace(sid):
    with database() as (sql,postgres):
        _,state=session_state(sql,postgres,sid)
        return view(state)

def event(run, step, actor, outcome, detail):
    run["events"].append({"at":now(),"step":step,"actor":actor,"outcome":outcome,"detail":detail})
    run["revision"]+=1
    run["updated"]=now()

def gap(state,run,reason):
    state["auto"]=False
    state["streak"]=[]
    if len(state["gaps"])<LIMIT:
        state["gaps"].append({"id":run["id"],"question":run["question"],"reason":reason,"at":now()})

def advance(state,run):
    if run["status"]!="in_progress":
        raise Conflict("This workflow cannot run another step.")
    i=run["next"]
    step=STEPS[i]
    try:
        if i==0:
            result=retrieve(run["question"])
            if not result:
                run["status"]="blocked"
                reason="No supported public metric matches this question. No answer was invented."
                event(run,step["name"],step["owner"],"blocked",reason)
                gap(state,run,reason)
                return
            run["retrieved"]=result
            detail=f"Retrieved {result['evidence']['label']} from {result['evidence']['source']}."
        elif i==1:
            result=verify(run["retrieved"])
            run["verification"]=result
            if not result["passed"]:
                run["status"]="blocked"
                reason="Source/warehouse reconciliation or a data check failed. Review required."
                event(run,step["name"],step["owner"],"blocked",reason)
                gap(state,run,reason)
                return
            detail="Source value and unit match the canonical result; all nine consistency checks passed."
        elif i==2:
            run["draft"]=draft(run["verification"])
            run["status"]="pending_review"
            detail="Cited draft created; a human reviewer must decide."
        else:
            raise Conflict("The review step requires a human decision.")
    except (OSError,ValueError,KeyError,ArithmeticError,duckdb.Error):
        run["status"]="blocked"
        reason="Source unavailable or invalid. Stopped without approving or guessing."
        event(run,step["name"],step["owner"],"blocked",reason)
        gap(state,run,reason)
        return
    run["next"]+=1
    event(run,step["name"],step["owner"],"complete",detail)

def validate_action(p):
    """Strict discriminated action contract; reject extra data, types and unrecognized actions."""
    if not isinstance(p,dict): raise ValueError("Expected an action object.")
    kind=p.get("action")
    fields={"start":{"action","role","question"},"next":{"action","role","id","revision"},
            "approve":{"action","role","id","revision"},"reject":{"action","role","id","revision","reason"},
            "enable_auto":{"action","role"},"disable_auto":{"action","role"}}
    if not isinstance(kind,str) or kind not in fields or set(p)!=fields[kind] or not isinstance(p["role"],str) or p["role"] not in ROLES:
        raise ValueError("Invalid action contract.")
    if kind=="start":
        if not isinstance(p["question"],str) or not 1<=len(p["question"].strip())<=280:
            raise ValueError("Enter a public-data question of 1–280 characters.")
    if kind in {"next","approve","reject"}:
        if not isinstance(p["id"],str) or len(p["id"])!=32 or type(p["revision"]) is not int:
            raise ValueError("Invalid workflow reference.")
    if kind=="reject" and (not isinstance(p["reason"],str) or not 1<=len(p["reason"].strip())<=180):
        raise ValueError("Enter a short reason for rejection.")
    expected="Reviewer" if kind in {"approve","reject","enable_auto","disable_auto"} else "Reporter"
    if p["role"]!=expected: raise Conflict(f"This action requires the {expected} demo role.")

def apply(sid,p):
    validate_action(p)
    kind=p["action"]
    with database() as (sql,postgres):
        key,state=session_state(sql,postgres,sid)
        if kind=="start":
            if len(state["runs"])>=LIMIT: raise Conflict("This browser has reached the 30-workflow demo limit. Export your history.")
            run={"id":uuid4().hex,"question":p["question"].strip(),"status":"in_progress","next":0,
                 "revision":0,"created":now(),"updated":now(),"events":[],"mode":"Automatic draft" if state["auto"] else "Step by step"}
            state["runs"].insert(0,run)
            event(run,"Start","Reporter","complete","Assigned research, check and draft agents; human owns the review.")
            if state["auto"]:
                for _ in range(3):
                    if run["status"]=="in_progress": advance(state,run)
        elif kind in {"enable_auto","disable_auto"}:
            if kind=="enable_auto" and len(state["streak"])<THRESHOLD:
                raise Conflict("Approve verified drafts for three distinct metric/filter scopes before enabling automatic drafts.")
            state["auto"]=kind=="enable_auto"
            # Record policy transitions in a separate durable log.
            state.setdefault("policy_events",[]).append({"at":now(),"actor":"Reviewer","outcome":"Automatic drafts enabled" if state["auto"] else "Automatic drafts disabled"})
            state["policy_events"]=state["policy_events"][-50:]
        else:
            run=next((r for r in state["runs"] if r["id"]==p["id"]),None)
            if run is None: raise Conflict("Workflow not found in this browser session.")
            if run["revision"]!=p["revision"]: raise Conflict("Workflow changed. Refresh before retrying.")
            if kind=="next": advance(state,run)
            else:
                if run["status"]!="pending_review" or not run.get("verification",{}).get("passed"):
                    raise Conflict("Only checked drafts waiting for review can be approved or rejected.")
                run["status"]="approved" if kind=="approve" else "rejected"
                run["next"]=4
                event(run,"Review","Reviewer",run["status"],"Human confirmed the cited draft. Nothing was emailed or published." if kind=="approve" else p["reason"].strip())
                if kind=="approve":
                    scope=json.dumps([run["retrieved"]["metric_id"],run["retrieved"]["filters"]],sort_keys=True)
                    # Duplicate questions do not advance the autonomy gate.
                    if scope not in state["streak"]: state["streak"].append(scope)
                else:
                    gap(state,run,"Reviewer rejected draft: "+p["reason"].strip())
        save(sql,key,state)
        result=view(state)
        result["policy_events"]=state.get("policy_events",[])
        return result
