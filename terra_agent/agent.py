import json
from urllib.request import Request,urlopen
from .governance import scope, validate_choice
from .tool_registry import METRICS,REGION,query
from .audit import record

def classify(q,choices):
    import re
    if "revenue" in choices and re.fullmatch(
        r"(?:what is |show )?(?:our |the )?(?:q3 )?(?:portfolio |fund [123] )?revenue",
        q.lower().strip().rstrip("?.")
    ):
        return "revenue"
    payload=dict(model='qwen3:1.7b',think=False,stream=False,
        options=dict(temperature=0,num_ctx=2048,num_predict=64),
        format=dict(type='object',properties={'route':dict(type='string',enum=choices)},
                    required=['route'],additionalProperties=False),
        messages=[dict(role='system',content='Choose one supported lookup from '+str(choices)+
        '. NOI means net operating income. wine_drip_share means percentage of wine grape acreage with drip including mixed. Use unknown for unsupported filters, comparisons or uncertainty.'),
        dict(role='user',content=q)])
    req=Request('http://127.0.0.1:11434/api/chat',json.dumps(payload).encode(),
                {'Content-Type':'application/json'})
    with urlopen(req,timeout=90) as response:
        return json.loads(json.load(response)['message']['content'])['route']

def ask(q,router=classify,log=False):
    group=scope(q)
    route=group
    try:
        if group in ('metric','region'):
            choices=(METRICS if group=='metric' else REGION)+['unknown']
            route=router(q,choices)
            if route not in choices:
                raise ValueError
            validate_choice(q,route)
        result=query(route,q)
    except (OSError,KeyError,TypeError,json.JSONDecodeError):
        result=dict(status='UNAVAILABLE',answer='Check Ollama, model and local data. No release authorized.')
    except ValueError:
        result=dict(status='INSUFFICIENT EVIDENCE',answer='Unsupported or ambiguous request. No release authorized.')
    except Exception as exc:
        result=dict(status='ERROR',answer=f'{type(exc).__name__}: review required. No release authorized.')
    result['route']=route
    if log:
        record(q,result)
    return result
