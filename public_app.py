"""Public dashboard; source data read-only, isolated workflow state writable."""
import os
from flask import Flask, Response, request, jsonify, abort
from werkzeug.middleware.proxy_fix import ProxyFix
from build import render
from terra_semantic import resolve, define, CAT
from terra_research import research
from data_checks import run_checks

app=Flask(__name__,static_folder=None)
app.config['MAX_CONTENT_LENGTH']=4096
if os.getenv('RENDER_EXTERNAL_URL'):
    app.wsgi_app=ProxyFix(app.wsgi_app,x_proto=1)

from question_router import public_answer
from workflow_routes import register_workflows
register_workflows(app)

DOCUMENT=render()
@app.before_request
def guard():
    if request.method=='POST':
        origin=request.headers.get('Origin')
        if origin and origin.rstrip('/') not in {request.host_url.rstrip('/'),os.getenv('RENDER_EXTERNAL_URL','').rstrip('/')}:
            abort(403)
        if not request.is_json: abort(415)
@app.get('/')
def index():
    return Response(DOCUMENT,mimetype='text/html',headers={'X-Content-Type-Options':'nosniff','Cache-Control':'no-cache'})
@app.get('/health')
def health(): return jsonify(status='ok')
@app.get('/checks')
def checks(): return jsonify(run_checks())
@app.get('/catalog')
def catalog(): return jsonify(CAT)
def payload():
    p=request.get_json()
    if not isinstance(p,dict): raise ValueError('Expected a JSON object.')
    return p
def question():
    q=payload().get('question')
    if not isinstance(q,str) or not 1<=len(q.strip())<=280: raise ValueError('Enter a question of 1–280 characters.')
    return q
@app.post('/ask')
def ask(): return jsonify(public_answer(question()))
@app.post('/research')
def research_route(): return jsonify(research(question()))
@app.post('/semantic/resolve')
def semantic():
    p=payload()
    if set(p)-{'metric_id','crop','irrigation','survey_year','include_mixed'}: raise ValueError('Unknown metric filter.')
    if not isinstance(p.get('metric_id'),str) or not all(isinstance(p.get(k,''),str) and len(p.get(k,''))<=100 for k in ('crop','irrigation')) or type(p.get('include_mixed',False)) is not bool:
        raise ValueError('Invalid metric or filter.')
    y=p.get('survey_year')
    if y is not None and (type(y) is not int or not 2002<=y<=2025): raise ValueError('Invalid survey year.')
    return jsonify(resolve(**p))
@app.errorhandler(ValueError)
def invalid(err): return jsonify(status='INVALID QUERY',answer=str(err)),400
if __name__=='__main__':
    app.run(host='127.0.0.1',port=8766,debug=False)
