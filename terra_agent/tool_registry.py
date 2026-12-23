from warehouse import get_metric, reconcile
from regional import summarize
from .governance import fund_id

METRICS = ['acres','certified','transition','farms','revenue','expenses','noi']
REGION = ['wheat','wine_grapes','wine_drip_only','wine_drip_inclusive','wine_drip_share','county_total']

def query(route,q):
    if route=='review':
        r=reconcile()
        hold=r['reported']!=r['verified'] or r['status']!='MATCH'
        return dict(status='HOLD' if hold else 'MATCH',tool='check_investor_letter',
            answer=f"Synthetic portfolio · Q3 2026 | Letter {r['reported']:,} vs register {r['verified']:,} certified acres. Gap {abs(r['reported']-r['verified']):,} acres. Human review required. No release authorized.",
            sources=r['sources'], evidence=r)
    if route in METRICS:
        fund=fund_id(q)
        r=get_metric(route,fund)
        unit='USD' if 'unit' in r else ('farms' if route=='farms' else 'acres')
        scope=f'Fund {fund}' if fund else 'all funds'
        return dict(status='RESULT',tool='metric',sources=[r['source']],evidence=r,
            answer=f"Synthetic portfolio · {scope} · {r.get('period') or r.get('as_of')} | {route}: {r['value']:,} {unit}")
    if route not in REGION:
        raise ValueError
    crop={'wheat':'Wheat','county_total':''}.get(route,'Grape, Wine')
    drip='drip' in route
    mixed=route.endswith(('inclusive','share'))
    r=summarize(crop,'Drip' if drip else '',include_mixed=mixed)
    if not r['records']:
        raise ValueError
    details=[r]
    label='Drip including mixed' if mixed else ('Drip only' if drip else 'all methods')
    answer=f"Walla Walla · {r['crop']} · {label} | {r['records']:,} records, {r['mapped_acres']:,.2f} mapped acres."
    if route=='wine_drip_share':
        total=summarize(crop)
        details.append(total)
        answer+=f" {100*r['mapped_acres']/total['mapped_acres']:.2f}% of {total['mapped_acres']:,.2f} mapped acres, counting the full area of mixed records."
    return dict(status='RESULT',tool='regional_summary',sources=[r['source'],r['source_url']],
                answer=answer+' '+r['limits'],evidence=details)
