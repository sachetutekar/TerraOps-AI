"""Shared allowlisted natural-language routing for Ask Terra and Workflows."""
import re
from terra_semantic import resolve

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
def match_question(question):
    q=re.sub(r'\s+',' ',question.lower().strip().rstrip('?.!')).strip()
    for p,metric,filters in ROUTES:
        if re.fullmatch(p,q):
            return metric, dict(filters)
    return None

def public_answer(question):
    match=match_question(question)
    if match:
        return resolve(match[0],**match[1])
    return {'status':'INSUFFICIENT EVIDENCE','answer':'No supported public metric matches this question. Try a suggested question, use the Catalog for structured metrics, or search Research for source notes.'}

