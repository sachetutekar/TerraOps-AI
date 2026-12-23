from .agent import ask
print('TerraOps | Local demo. Questions and results saved in ~/.terraops/audit.jsonl. Use demo data only. Type /bye to exit.')
while True:
    try:
        q=input('Ask Terra > ').strip()
    except (EOFError,KeyboardInterrupt):
        break
    if q=='/bye':
        break
    r=ask(q,log=True)
    print(r['status'],'|',r['route'],'|',r.get('tool','No lookup'))
    print(r['answer'])
    print(*r.get('sources',[]),sep='\n')
