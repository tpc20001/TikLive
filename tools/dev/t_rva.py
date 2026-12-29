exec(open('/home/claude/hx2/load.py').read())
import json
W = object.__new__(app.MainWindow)
pd = W._pf_path('a').parent; pd.mkdir(parents=True, exist_ok=True)
W._pf_path('Abc').write_text(json.dumps({'done': {}, 'mark': {'x5': 'ok'}, 'man': {'height': '160'}, 'f': [{'id': 'x1', 'c': 'star', 'v': '巨蟹座', 'how': 'self', 'sid': 1, 't': 5}, {'id': 'x2', 'c': 'star', 'v': '巨蟹座', 'how': 'qa', 'sid': 2, 't': 5}, {'id': 'x3', 'c': 'star', 'v': '獅子座', 'how': 'qa', 'sid': 3, 't': 5}, {'id': 'x4', 'c': 'height', 'v': '162 cm', 'how': 'self', 'sid': 3, 't': 5}, {'id': 'x5', 'c': 'home', 'v': '台中', 'how': 'self', 'sid': 3, 't': 5}]}), encoding='utf-8')
W._roster_ids = lambda: ['Abc']; W.streamer_names = {'Abc': '小A'}; W._yt_at = lambda s, t: ''; W._web_db = lambda sql, a=(): [('2026-12-05 21:00',)]
print(json.dumps(W._pf_review(), ensure_ascii=False))
