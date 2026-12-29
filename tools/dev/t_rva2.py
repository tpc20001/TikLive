exec(open('/home/claude/hx2/load.py').read())
import json
W = object.__new__(app.MainWindow)
pd = W._pf_path('a').parent; pd.mkdir(parents=True, exist_ok=True)
W._pf_path('Abc').write_text(json.dumps({'done': {}, 'mark': {}, 'man': {}, 'ask': {'3': {'height': 2, 'star': 1}, '2': {'height': 2}}, 'aks': {'3': {'height': [[10, 'a', '主播多高', [[16, '祕密']]]]}}, 'f': [{'id': 'x1', 'c': 'star', 'v': '巨蟹座', 'how': 'self', 'sid': 1, 't': 5}]}), encoding='utf-8')
W._roster_ids = lambda: ['Abc']; W.streamer_names = {'Abc': '小A'}; W._yt_at = lambda s, t: ''; W._web_db = lambda sql, a=(): [('2026-12-05 21:00',)]
for x in W._pf_review()['items']: print(x['v'], x['id'] or '(ask)', x['how'], x['ev'])
