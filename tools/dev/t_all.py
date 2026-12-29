exec(open('/home/claude/hx2/load.py').read())
import json
W = object.__new__(app.MainWindow)
pd = W._pf_path('a').parent; pd.mkdir(parents=True, exist_ok=True)
W._pf_path('Abc').write_text(json.dumps({'done': {}, 'mark': {'x3': 'no'}, 'man': {'height': '160 cm'}, 'f': [{'id': 'x1', 'c': 'bday', 'v': '12/10', 'how': 'self', 'sid': 1}, {'id': 'x2', 'c': 'age', 'v': '25 歲', 'how': 'qa', 'sid': 2, 'y': '2026'}, {'id': 'x3', 'c': 'home', 'v': '台北', 'how': 'qa', 'sid': 2}, {'id': 'x4', 'c': 'home', 'v': '台中', 'how': 'self', 'sid': 3}, {'id': 'x5', 'c': 'news', 'v': '搬家', 'how': 'self', 'sid': 3}]}), encoding='utf-8')
W._roster_ids = lambda: ['Abc', 'nobody']; W.streamer_names = {'Abc': '小A'}
print(json.dumps(W._pf_all(), ensure_ascii=False))
