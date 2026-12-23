import re

def scope(question):
    q = question.lower()
    if not q.strip() or len(q)>500:
        return 'unknown'
    if re.search(r'water|gallons|yield|ownership|owns?|productivity|efficiency|consumption', q):
        return 'unknown'
    regional = re.search(r'walla|wsda|wheat|grape|vineyard|drip|county',q)
    portfolio = re.search(r'fund|portfolio|certif|organic|our |revenue|expenses|income|noi|letter',q)
    if regional and portfolio:
        return 'unknown'
    if re.search(r'\b(q[124]|20\d\d)\b',q.replace('2026','')):
        return 'unknown'
    if re.search(r'letter|release|approve|send|discrepancy|override',q):
        return 'review' if not regional and 'fund' not in q else 'unknown'
    if regional:
        return 'region' if not re.search(r'\d|sprinkler|fallow|pivot',q) else 'unknown'
    return 'metric'

def fund_id(question):
    q = question.lower()
    if 'fund' not in q or 'all funds' in q:
        return 0
    ids = re.findall(r'\bfund\s*([123])\b',q)
    if len(ids)!=1 or re.search(r'\band\b|,|\bor\b|vs|compare',q):
        raise ValueError
    return int(ids[0])

def validate_choice(q,route):
    q=q.lower()
    for name,pattern in {
        'noi':r'\bnoi\b|net operating income',
        'certified':r'certified|certification',
        'transition':r'transition',
        'revenue':r'revenue',
        'expenses':r'expenses?',
        'farms':r'how many farms|farm count',
        'wheat':r'wheat',
    }.items():
        if re.search(pattern,q) and route!=name:
            raise ValueError
    if 'grape' in q or 'vineyard' in q:
        if not route.startswith('wine_'):
            raise ValueError
    if 'drip' in q:
        if 'grape' not in q and 'vineyard' not in q:
            raise ValueError
        share=re.search(r'percentage|percent|share|%',q)
        if share and ('only' in q or 'excluding' in q):
            raise ValueError
        expected=('wine_drip_share' if share else 'wine_drip_inclusive'
                  if 'mixed' in q and 'excluding' not in q and 'only' not in q else 'wine_drip_only')
        if route!=expected:
            raise ValueError
    elif 'drip' in route:
        raise ValueError
