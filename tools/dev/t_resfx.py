exec(open('/home/claude/hx2/load.py').read())
import json, time, math, random
from pathlib import Path
W = object.__new__(app.MainWindow); random.seed(1)
d = app.LOG_DIR / 'res'; d.mkdir(parents=True, exist_ok=True); t = time.time() - 86400
from datetime import datetime
for i in range(1440):
    tt = t + i * 60; busy = 1 if (i // 90) % 3 == 0 else 0
    r = {'t': round(tt), 'cpu': [30 + 25 * busy + random.random() * 10, 80], 'ram': 62, 'gpu': [[15 + 60 * busy + random.random() * 8, 95]], 'gn': ['GTX 1060'], 'dk': {'R:': [20 + 50 * (i % 200 < 30), 90]}, 'rec': 8,
         'jobs': {'jh': {'run': busy, 'q': 10 - (i // 160), 'why': '' if busy else 'CPU 忙（85%）'}, 'stt': {'run': 1 if i % 7 == 0 else 0, 'q': 5}, 'hl': {'run': 0, 'q': 40, 'why': '暫停中（設定）', 'pause': 1}, 'conv': {'q': 0}}, 'me': 2.7}
    with open(d / f"res_{datetime.fromtimestamp(tt).strftime('%Y%m%d')}.jsonl", 'a') as fh: fh.write(json.dumps(r, ensure_ascii=False) + '\n')
W._jh_S = lambda: {'busy': True, 'qn': 4, 'cur': '@abc 💃 看動作 x.mp4'}; W._hl_state = lambda: {'left': 40}; W.cfg = lambda k: {'hl.pause': True, 'stt.auto': True}.get(k)
W._cg2_level = lambda: 1; W.__dict__['_qsum'] = {'v': {'n': 2, 'gb': 3.1}}
V = W._res_api(24); print(len(V['pts'])); print('\n'.join(V['v']['lines']))
f = json.load(open('/home/claude/hx2/fx_rad2.json')); f['GET /api/pc/res/hist'] = V; json.dump(f, open('/home/claude/hx2/fx_res.json', 'w'), ensure_ascii=False)
