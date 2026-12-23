"""Public read-only dashboard; no paid model API, private data or external write actions."""
import os
import re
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

# Deliberately allowlisted questions; unsupported requests abstain, rather than inventing numbers.
ROUTES=[
    (r'(?:how many acres are mapped in walla walla|walla walla mapped acres|total mapped acres)', 'regional.mapped_acres', {}),
    (r'(?:how many (?:mapped )?(?:field )?records (?:are there|are mapped in walla walla)|mapped records|field count)', 'regional.mapped_records', {}),
    (r'(?:how many acres of wheat are mapped in walla walla|wheat mapped acres|walla walla wheat acreage)', 'regional.mapped_acres', {'crop':'Wheat'}),
    (r'(?:how many acres of wine grapes are mapped in walla walla|wine grape mapped acres)', 'regional.mapped_acres', {'crop':'Grape, Wine'}),
    (r'(?:what percentage of wine grape acreage (?:uses|has) drip irrigation(?: labels?)?|wine drip share)', 'regional.wine_drip_share', {}),
    (r'(?:how many records were last surveyed in 2025|2025 survey records)', 'regional.mapped_records', {'survey_year':2025}),
    (r'(?:how many farms (?:does the county have|were reported in 2022)|census farm count)', 'census.farm_count', {}),
    (r'(?:how much land in farms was reported in 2022|census land in farms)', 'census.land_in_farms', {}),
    (r'(?:what was the (?:market value of products sold|agricultural product sales)(?: in 2022)?|county sales)', 'census.product_sales', {}),
    (r'(?:what percentage of farms used cover crops(?: in 2022)?|cover crop share)', 'census.cover_crop_share', {})
]
def public_answer(question):
    q=re.sub(r'\s+',' ',question.lower().strip().rstrip('?.!')).strip()
    for p,metric,filters in ROUTES:
        if re.fullmatch(p,q):
            return resolve(metric,**filters)
    return {'status':'INSUFFICIENT EVIDENCE','answer':'No supported public metric matches this question. Try a suggested question, use the Catalog for structured metrics, or search Research for source notes.'}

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
