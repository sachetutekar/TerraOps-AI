"""Same-origin typed-action API. Browser-isolated demonstration state, not real RBAC."""
import re
import secrets
from flask import request, jsonify
from workflow_engine import get_workspace, apply, Conflict
from workflow_model import propose

COOKIE="terraops_workflow"
def register_workflows(app):
    def with_session(fn):
        sid=request.cookies.get(COOKIE,"")
        fresh=not re.fullmatch(r"[A-Za-z0-9_-]{43}",sid)
        if fresh: sid=secrets.token_urlsafe(32)
        try:
            data=fn(sid)
            resp=jsonify(data)
        except Conflict as exc:
            resp=jsonify(status="CONFLICT",answer=str(exc));resp.status_code=409
        except ValueError as exc:
            resp=jsonify(status="INVALID ACTION",answer=str(exc));resp.status_code=400
        except Exception:
            app.logger.exception("Workflow service failure")
            resp=jsonify(status="UNAVAILABLE",answer="Workflow service unavailable. Retry or check database configuration.");resp.status_code=503
        resp.headers["Cache-Control"]="no-store"
        if fresh: resp.set_cookie(COOKIE,sid,max_age=30*24*60*60,httponly=True,samesite="Strict",secure=request.is_secure,path="/")
        return resp
    @app.get("/workflows")
    def workflows():
        return with_session(get_workspace)
    @app.post("/workflows/propose")
    def workflow_proposal():
        p=request.get_json()
        if not isinstance(p,dict) or set(p)!={"question"}:
            raise ValueError("Invalid proposal request.")
        return with_session(lambda sid: propose(p["question"]))
    @app.post("/workflows/action")
    def workflow_action():
        return with_session(lambda sid: apply(sid,request.get_json()))
