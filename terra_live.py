"""Local-only TerraOps dashboard. Run python terra_live.py in the project root."""
import json
import re
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
from build import render
from terra_agent.agent import ask
from terra_agent.governance import scope

BUSY = Lock()
SCRIPT = r"""
<script>
const originalSubmit=submitQ, originalAsk=ask, originalExamples=examples;
let live=true, pending=false, reply=null;
const prompts=["What is our revenue?","Can we release the Q3 investor letter?",
"How many acres of wheat are mapped in Walla Walla?",
"What percentage of wine grape acreage uses drip irrigation?"];
function switchView(on){
  live=on; reply=null; currentQuestion=""; render();
}
examples=function(){
 if(!live)return originalExamples();
 return '<div class="examples"><small>TRY A QUESTION</small>'+prompts.map((q,i)=>
 '<button class="suggest" onclick="submitQ(prompts['+i+'])">'+esc(q)+'</button>').join('')+'</div>';
};
ask=function(){
 const picker='<div class="align" style="margin-bottom:16px">'+
 ['Local agent','Guided lookups'].map((label,i)=>'<button class="btn '+(live===!i?'primary':'')+
 '" onclick="switchView('+(!i)+')" '+(pending?'disabled':'')+'>'+label+'</button>').join('')+'</div>';
 if(!live)return picker+originalAsk();
 let panel='';
 if(currentQuestion){
   panel='<h3 class="question">'+esc(currentQuestion)+'</h3><div class="sub" role="status">';
   if(pending)panel+='Checking local sources…';
   else if(reply){
     const r=reply;
     panel+='<div class="kicker '+(r.status==='RESULT'?'':'warning')+'">'+esc(r.status)+'</div>'+
     '<p style="font-size:1.14rem;line-height:1.55">'+esc(r.answer)+'</p>';
     for(const s of r.sources||[]){
       const k=s.startsWith('farms.csv')?'farms':s.startsWith('ledger.csv')?'ledger':s.startsWith('investor_letter.txt')?'letter':'';
       panel+=k?link(k):s.startsWith('https://agr.wa.gov/')?'<a class="btn" href="'+encodeURI(s)+'" rel="noopener" target="_blank">WSDA source ↗</a>':'<p>'+esc(s)+'</p>';
     }
     if(r.tool==='regional_summary') panel+=' <button class="btn primary" onclick="go(4)">Open field atlas</button>';
     if(r.status==='HOLD') panel+=' <button class="btn primary" onclick="go(3)">View review</button>';
     if(r.tool)panel+='<details style="margin-top:18px"><summary style="cursor:pointer">Evidence · '+esc(r.tool)+'</summary><pre style="white-space:pre-wrap;overflow-wrap:anywhere">'+esc(JSON.stringify(r.evidence,null,2))+'</pre></details>';
   }
   panel+='</div>';
 }
 return picker+'<section class="panel"><div class="card">'+form()+
 '<p class="muted">Local demo · '+esc(scopes[fund])+' · Q3 2026<br>County data and letter checks have separate scopes. Questions are logged on this Mac.</p>'+panel+'</div><div class="card">'+examples()+'</div></section>';
};
submitQ=async function(q){
 if(!live)return originalSubmit(q);
 if(pending||!q.trim())return;
 currentQuestion=q.trim(); pending=true; reply=null; const selected=fund;
 go(1);
 document.querySelectorAll('#main button,#question').forEach(el=>el.disabled=true);
 try{
   const response=await fetch('/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:currentQuestion,fund:selected})});
   if(!response.ok)throw Error();
   reply=await response.json();
 }catch(e){reply={status:'Unavailable',answer:'Check your local dashboard terminal and retry.'};}
 finally{pending=false;if(page===1)render();}
};
render();
</script>
"""

def respond(q, fund):
    def decline(message):
        return dict(status="Check scope", answer=message)
    group = scope(q)
    if group == 'metric':
        if re.search(r'\bfunds?\b', q, re.I):
            return decline("Choose a fund above and ask without naming a fund.")
        if fund:
            if re.search(r'\bportfolio\b',q,re.I):
                return decline('Select All funds for portfolio totals or ask for revenue in the selected fund.')
            if re.fullmatch(r'(?:what is |show )?(?:our |the )?(?:q3 )?revenue[?.]?',q,re.I):
                q = f'Fund {fund} revenue'
            else:
                q = f'Fund {fund} ' + q
    elif group == 'review' and fund:
        return decline("Select All funds to check the portfolio letter. No release authorized.")
    return ask(q, log=True)

class Handler(BaseHTTPRequestHandler):
    def send_body(self,body,mime):
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path!='/' or self.headers.get('Host')!=self.server.host:
            return self.send_error(404)
        self.send_body(self.server.document,'text/html')

    def do_POST(self):
        if (self.path!='/ask' or self.headers.get('Host')!=self.server.host
            or self.headers.get('Origin')!='http://'+self.server.host
            or self.headers.get_content_type()!='application/json'):
            return self.send_error(403)
        try:
            size=int(self.headers.get('Content-Length',0))
            if not 0<size<=4096: raise ValueError
            request=json.loads(self.rfile.read(size))
            q,f=request['question'],request['fund']
            if type(f)!=int or f not in range(4) or not isinstance(q,str) or not 0<len(q.strip())<=280:
                raise ValueError
        except (ValueError,KeyError,TypeError):
            return self.send_error(400)
        if not BUSY.acquire(False):
            return self.send_error(429)
        try:
            body=json.dumps(respond(q.strip(),f)).encode()
        finally:
            BUSY.release()
        self.send_body(body,'application/json')

def serve(port=8765):
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    server.host='127.0.0.1:'+str(server.server_port)
    server.document=(render().rsplit('</body>',1)[0]+SCRIPT+'</body></html>').encode()
    return server

if __name__=='__main__':
    with serve() as server:
        url='http://'+server.host
        print('TerraOps local demo |',url,'| Control-C to stop')
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
