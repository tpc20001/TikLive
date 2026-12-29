exec(open('/home/claude/hx2/load.py').read())
import json, time, sqlite3
from pathlib import Path
W = object.__new__(app.MainWindow)
now = time.time(); dnow = int(now // 86400)
rows = []
for d in range(dnow - 10, dnow + 1):
    n = 100 if d < dnow else 30
    for i in range(n):
        t = d * 86400 + 600 + i * 60 if d < dnow else d * 86400 + 600 + i * 10
        if t > now: continue
        rows.append((f'u{i % 60}', f'r{d}_{i}', app.datetime.fromtimestamp(t).isoformat()))
W._web_db = lambda sql, a=(): rows
W.engines = {f'u{i}': 1 for i in range(80)}; W._roster_ids = lambda: list(W.engines)
W.__dict__['_nc_d'] = {f'u{i}': 1 for i in range(20)}
W._rv_grades = lambda: {}; W.streamer_names = {}
pk = Path(app.PACKAGE_ROOT) / '_DB_SSD'; pk.mkdir(parents=True, exist_ok=True)
(pk / 'sign_used.json').write_text(json.dumps({str(d): 55 for d in range(dnow - 4, dnow)}))
G = app._cg(); G['sroom'] = {'d': dnow, 's': set(range(18))}
o = W._sq_hist(fresh=True)
print('days', [x[1] for x in o['days']][-8:], 'opens', [x[3] for x in o['days']][-8:])
print('today', o['today']); print('roster', o['roster'], o['roster_all'], o['nc'], 'per', o['per'], 'avg7', o['avg7'], 'top_nc', [x['u'] for x in o['top'] if int(x['u'][1:]) < 20])
