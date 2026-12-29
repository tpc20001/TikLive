exec(open('/home/claude/hx2/load.py').read())
import json
W = object.__new__(app.MainWindow)
pd = W._pf_path('a').parent; pd.mkdir(parents=True, exist_ok=True)
W._pf_path('Abc').write_text(json.dumps({'done': {}, 'mark': {'n2': 'no'}, 'man': {}, 'f': [{'id': 'n1', 'c': 'news', 'v': '下禮拜要去日本', 'how': 'self', 'sid': 10, 't': 100, 'ev': {'sub': [[100, '我下禮拜要去日本']]}}, {'id': 'n2', 'c': 'news', 'v': '搬家了', 'how': 'self', 'sid': 9, 't': 50}, {'id': 'n3', 'c': 'news', 'v': '下禮拜要去日本', 'how': 'self', 'sid': 8, 't': 5}, {'id': 'n4', 'c': 'news', 'v': '感冒', 'how': 'self', 'sid': 1, 't': 5}]}), encoding='utf-8')
W._roster_ids = lambda: ['Abc']; W.streamer_names = {'Abc': '小A'}; W._yt_at = lambda s, t: ''
from datetime import datetime
now = datetime.now().strftime('%Y-%m-%d %H:%M')
W._web_db = lambda sql, a=(): [(10, now), (9, now), (8, now), (1, '2020-01-01 10:00')]
print(json.dumps(W._pf_news(14), ensure_ascii=False)[:500])
