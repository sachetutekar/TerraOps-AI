import unittest
from public_app import app

class PublicTests(unittest.TestCase):
    def setUp(self):
        self.client=app.test_client()
    def post(self,path,data,client=None):
        return (client or self.client).post(path,json=data,headers={"Origin":"http://localhost"})
    def test_home(self):
        r=self.client.get("/")
        self.assertEqual(r.status_code,200)
        self.assertIn(b"Hosted demo",r.data)
        self.assertNotIn(b"Use local Qwen3 to select relevant evidence",r.data)
    def test_revenue(self):
        r=self.post("/ask",{"question":"What is our revenue?","fund":0}).json
        self.assertEqual(r["evidence"]["value"],6740000)
        self.assertEqual(r["evidence"]["definition"]["metric_id"],"portfolio.revenue")
    def test_fund_scope(self):
        r=self.post("/ask",{"question":"How many acres are certified organic?","fund":2}).json
        self.assertEqual(r["evidence"]["value"],3150)
        self.assertEqual(r["evidence"]["fund"],2)
    def test_wheat(self):
        r=self.post("/ask",{"question":"How many acres of wheat are mapped in Walla Walla?","fund":2}).json
        self.assertEqual(r["evidence"][0]["mapped_acres"],195160.60)
    def test_letter_hold(self):
        r=self.post("/ask",{"question":"Can we release the Q3 investor letter?","fund":0}).json
        self.assertEqual(r["status"],"HOLD")
        self.assertEqual(r["evidence"]["difference"],180)
    def test_unsupported(self):
        r=self.post("/ask",{"question":"What will our revenue be next year?","fund":0}).json
        self.assertEqual(r["status"],"INSUFFICIENT EVIDENCE")
    def test_catalog(self):
        r=self.post("/semantic/resolve",{"term":"acres","scope":None,"fund":None}).json
        self.assertIn("Ambiguous metric",r["error"])
    def test_research(self):
        r=self.post("/research",{"question":"What percentage of farms used cover crops?","scope":"public","ai":True}).json
        self.assertIn("7%",r["answer"])
        self.assertEqual(r["selection"],"Keyword retrieval")
    def test_workflow_isolation(self):
        other=app.test_client()
        a=self.client.get("/workflow").json
        b=other.get("/workflow").json
        self.assertEqual(a["case"]["phase"],b["case"]["phase"])
        cmd={"action":"assign","role":"Investor Relations","revision":0,"confirmed":True,"note":""}
        self.assertTrue(self.post("/workflow/action",cmd).json["ok"])
        self.assertEqual(self.client.get("/workflow").json["case"]["phase"],"ASSIGNED")
        self.assertEqual(other.get("/workflow").json["case"]["phase"],"OPEN")
        cmd["action"]="approve_draft";cmd["revision"]=1;cmd["role"]="Finance"
        self.assertFalse(self.post("/workflow/action",cmd).json["ok"])
    def test_cross_origin_denied(self):
        r=self.client.post("/research",json={"question":"hi","scope":"public","ai":False},headers={"Origin":"https://unrelated.example"})
        self.assertEqual(r.status_code,403)
    def test_no_model_call(self):
        r=self.post("/workflow/propose",{"question":"prepare a corrected statement","ai":True}).json
        self.assertEqual(r["method"],"Rule-based proposal")
        self.assertEqual(r["action"],"prepare_draft")

if __name__=="__main__":unittest.main()
