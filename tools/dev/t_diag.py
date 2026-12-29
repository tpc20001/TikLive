exec(open('/home/claude/hx2/load.py').read())
import json, os
from pathlib import Path
W = object.__new__(app.MainWindow)
pd = Path(app.PACKAGE_ROOT) / '_DB_SSD' / 'prof'; pd.mkdir(parents=True, exist_ok=True)
(pd / 'a.json').write_text(json.dumps({'done': {'1': 16}, 'mark': {'x1': 'no', 'x2': 'ok'}, 'f': [{'id': 'x1', 'c': 'news', 'how': 'self'}, {'id': 'x2', 'c': 'star', 'how': 'guess'}]}), encoding='utf-8')
W._pf_s = {'ms': 120, 'tot': 5}
try: o = W._logx_diag(0, 1, [])
except Exception as ex: o = ['ERR', repr(ex)]
print([x for x in (o if isinstance(o, list) else str(o).split('\n')) if '🪪' in str(x) or 'ERR' in str(x)])
