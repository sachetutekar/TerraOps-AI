"""Read-only analytical tools. All inputs are fictional and packaged locally."""
from pathlib import Path
import re
import duckdb

DATA = Path(__file__).resolve().parent / 'data'


def load():
    result = {}
    with duckdb.connect(':memory:') as db:
        for name in ('farms', 'ledger'):
            db.read_csv(str(DATA / (name + '.csv')), header=True).create(name)
        bad = db.execute('''select count(*) from farms where least(certified,transition,acres)<0
                             or certified+transition>acres''').fetchone()[0]
        if bad:
            raise ValueError('Invalid certification records')
        for fund in range(4):
            args = [fund, fund]
            where = ' where (? = 0 or fund = ?)'
            def query(sql):
                rows = db.execute(sql, args)
                names = [d[0] for d in rows.description]
                return [dict(zip(names, row)) for row in rows.fetchall()]
            totals = query('''select count(*) as farms, sum(acres) as acres,
                            sum(certified) as certified, sum(transition) as transition
                            from farms''' + where)[0]
            monthly = query('''select month, sum(revenue) as revenue, sum(expenses) as expenses,
                            sum(revenue-expenses) as noi from ledger''' + where +
                            ' group by month order by month')
            if [r['month'] for r in monthly] != [f'2026-{i:02d}' for i in range(1,10)]:
                raise ValueError('Missing or unexpected period')
            result[str(fund)] = dict(totals, monthly=monthly,
                records=query('select * from farms' + where + ' order by farm'))
    letter = (DATA / 'investor_letter.txt').read_text().strip()
    value = re.search(r'([\d,]+) certified organic acres', letter)
    if not value:
        raise ValueError('Unrecognized investor letter, review required')
    quoted = int(value[1].replace(',', ''))
    return dict(scopes=result, letter=letter, quoted=quoted,
                difference=quoted-result['0']['certified'])


def get_metric(metric: str, fund: int = 0):
    """Return a scoped September snapshot or Q3 amount with its provenance."""
    if fund not in range(4):
        raise ValueError('Fund must be 0 (portfolio), 1, 2 or 3')
    info = load()['scopes'][str(fund)]
    if metric in ('acres', 'certified', 'transition', 'farms'):
        return dict(metric=metric, value=info[metric], fund=fund, source='farms.csv', as_of='2026-09-30')
    if metric in ('revenue', 'expenses', 'noi'):
        return dict(metric=metric, value=sum(m[metric] for m in info['monthly'][-3:]),
                    unit='USD', fund=fund, source='ledger.csv', period='2026 Q3')
    raise ValueError('Unsupported metric')


def reconcile():
    data = load()
    return dict(reported=data['quoted'], verified=data['scopes']['0']['certified'],
                difference=data['difference'], status='HOLD' if data['difference'] else 'MATCH',
                sources=['farms.csv', 'investor_letter.txt p. 2'])
