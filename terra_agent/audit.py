from datetime import datetime,timezone
from pathlib import Path
import json

def record(question,result):
    folder=Path.home()/'.terraops'
    folder.mkdir(mode=0o700,exist_ok=True)
    with (folder/'audit.jsonl').open('a',encoding='utf8') as f:
        f.write(json.dumps(dict(time=datetime.now(timezone.utc).isoformat(),
            question=question,**{k:v for k,v in result.items() if k!='evidence'}))+'\n')
