import os
import tempfile
import unittest
from copy import deepcopy
from unittest.mock import patch
from public_app import app
from workflow_engine import get_workspace
from workflow_evidence import retrieve, verify
from workflow_model import QUESTIONS
from workflow_routes import COOKIE

class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.env=patch.dict(os.environ,{"WORKFLOW_DB_PATH":self.directory.name+"/workflow.sqlite"})
        self.env.start();self.addCleanup(self.env.stop)
        os.environ.pop("DATABASE_URL",None)
        os.environ.pop("WORKFLOW_LOCAL_MODEL",None)
        self.client=app.test_client()
        self.assertEqual(self.client.get("/workflows").status_code,200)

    def action(self,kind,role="Reporter",run=None,**kwargs):
        p={"action":kind,"role":role,**kwargs}
        if run:p.update(id=run["id"],revision=run["revision"])
        return self.client.post("/workflows/action",json=p)

    def start(self,q):
        r=self.action("start",question=q)
        self.assertEqual(r.status_code,200,r.json)
        return r.json["runs"][0]

    def complete(self,q):
        r=self.start(q)
        while r["status"]=="in_progress":
            result=self.action("next",run=r)
            self.assertEqual(result.status_code,200,result.json)
            r=result.json["runs"][0]
        self.assertEqual(r["status"],"pending_review")
        return r

    def approve(self,r):
        a=self.action("approve","Reviewer",r)
        self.assertEqual(a.status_code,200,a.json)
        return a.json

    def test_real_questions(self):
        for question in QUESTIONS:
            evidence=retrieve(question)
            self.assertIsNotNone(evidence,question)
            self.assertTrue(verify(evidence)["passed"],question)

    def test_full_workflow_and_persistence(self):
        r=self.complete("wheat mapped acres")
        self.assertEqual(r["draft"]["value"],"195,160.60 acres")
        self.assertEqual(len(r["verification"]["checks"]),9)
        self.assertEqual(self.action("approve",run=r).status_code,409)
        state=self.approve(r)
        self.assertEqual(state["runs"][0]["status"],"approved")
        self.assertEqual(len(state["runs"][0]["events"]),5)
        token=self.client.get_cookie(COOKIE).value
        reopened=app.test_client()
        reopened.set_cookie(COOKIE,token)
        self.assertEqual(reopened.get("/workflows").json["runs"],state["runs"])

    def test_early_approval_and_stale_revision(self):
        r=self.start("mapped records")
        self.assertEqual(self.action("approve","Reviewer",r).status_code,409)
        a=self.action("next",run=r);self.assertEqual(a.status_code,200)
        self.assertEqual(self.action("next",run=r).status_code,409)

    def test_blocked_unsupported(self):
        r=self.start("What is our fund revenue?")
        a=self.action("next",run=r).json
        self.assertEqual(a["runs"][0]["status"],"blocked")
        self.assertEqual(len(a["gaps"]),1)
        self.assertNotIn("draft",a["runs"][0])

    def test_mismatch(self):
        r=self.start("mapped records")
        r=self.action("next",run=r).json["runs"][0]
        real=retrieve("mapped records")
        real["evidence"]["value"]=-1
        with patch("workflow_engine.verify",return_value=verify(real)):
            a=self.action("next",run=r).json
        self.assertEqual(a["runs"][0]["status"],"blocked")
        self.assertEqual(len(a["gaps"]),1)
        self.assertEqual(self.action("approve","Reviewer",a["runs"][0]).status_code,409)

    def test_distinct_scope_autonomy_and_reset(self):
        self.assertEqual(self.action("enable_auto","Reviewer").status_code,409)
        for q in ["mapped records","mapped records","wheat mapped acres","county sales"]:
            state=self.approve(self.complete(q))
        self.assertEqual(state["qualified"],3)
        self.assertFalse(state["auto"])
        self.assertEqual(self.action("enable_auto").status_code,409)
        self.assertTrue(self.action("enable_auto","Reviewer").json["auto"])
        r=self.start("wine drip share")
        self.assertEqual(r["status"],"pending_review")
        self.assertEqual(r["draft"]["value"],"99.41%")
        state=self.action("reject","Reviewer",r,reason="Need clarification of mixed labels").json
        self.assertFalse(state["auto"]); self.assertEqual(state["qualified"],0)
        self.assertEqual(state["runs"][0]["status"],"rejected")

    def test_isolation(self):
        r=self.start("mapped records")
        other=app.test_client()
        self.assertEqual(other.get("/workflows").json["runs"],[])
        self.assertEqual(other.post("/workflows/action",json={"action":"next","role":"Reporter","id":r["id"],"revision":r["revision"]}).status_code,409)

    def test_contract_and_origin(self):
        for p in [[],{},{"action":"start","role":"Reporter","question":"wheat mapped acres","value":1},{"action":"start","role":[],"question":"x"}]:
            self.assertEqual(self.client.post("/workflows/action",json=p).status_code,400)
        self.assertEqual(self.client.post("/workflows/action",json={"action":"start","role":"Reporter","question":"mapped records"},headers={"Origin":"https://untrusted.invalid"}).status_code,403)
        self.assertEqual(self.client.post("/workflows/propose",json={"question":"mapped records"}).status_code,400)

if __name__=="__main__":unittest.main()
