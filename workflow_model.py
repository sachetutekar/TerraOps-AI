"""Optional local-only Qwen proposal. It can choose a supported question, never execute it."""
import json
import os
from urllib.request import Request, urlopen

QUESTIONS = [
    "How many acres are mapped in Walla Walla?",
    "How many acres of wheat are mapped in Walla Walla?",
    "How many acres of wine grapes are mapped in Walla Walla?",
    "What percentage of wine grape acreage has drip irrigation labels?",
    "How many mapped records are there?",
    "How many records were last surveyed in 2025?",
    "How many farms were reported in 2022?",
    "How much land in farms was reported in 2022?",
    "What was the market value of products sold in 2022?",
    "What percentage of farms used cover crops in 2022?",
]
def enabled():
    return os.getenv("WORKFLOW_LOCAL_MODEL") == "1" and not os.getenv("RENDER_EXTERNAL_URL")

def propose(question):
    if not enabled():
        raise ValueError("Local model proposals are disabled on the public website.")
    if not isinstance(question,str) or not 1<=len(question.strip())<=280:
        raise ValueError("Enter a public-data question of 1–280 characters.")
    choices = {str(i): q for i,q in enumerate(QUESTIONS)}
    body = {"model":"qwen3:1.7b","stream":False,"think":False,
            "format":{"type":"object","properties":{"choice":{"type":"string","enum":["none",*choices]}},"required":["choice"],"additionalProperties":False},
            "messages":[{"role":"system","content":"Select a question with exactly the same meaning and time/geographic scope. If none match, choose none. Never invent a number or take any action. Choices: "+json.dumps(choices)},
                        {"role":"user","content":question}]}
    req = Request("http://127.0.0.1:11434/api/chat",data=json.dumps(body).encode(),headers={"Content-Type":"application/json"})
    try:
        with urlopen(req,timeout=35) as resp:
            selected = json.loads(json.loads(resp.read(131072))["message"]["content"])
        if not isinstance(selected,dict) or set(selected)!={"choice"} or not isinstance(selected["choice"],str):
            raise ValueError("Invalid model proposal.")
        choice=selected["choice"]
        if choice=="none": return {"proposal":None}
        if choice not in choices: raise ValueError("Invalid model proposal.")
        return {"proposal": {"action":"start","role":"Reporter","question":choices[choice]}}
    except (OSError,ValueError,KeyError,TypeError):
        raise ValueError("Local Qwen is unavailable or returned an invalid proposal. Use a supported question directly.")
