exec(open('/home/claude/hx2/load.py').read())
import json
from datetime import datetime
W = object.__new__(app.MainWindow)
pd = W._pf_path('a').parent; pd.mkdir(parents=True, exist_ok=True)
W._pf_path('Abc').write_text(json.dumps({'done': {}, 'mark': {}, 'man': {}, 'f': [{'id': 'n1', 'c': 'news', 'v': '下禮拜要去日本', 'how': 'self', 'sid': 10, 't': 100}, {'id': 'n2', 'c': 'news', 'v': '感冒', 'how': 'self', 'sid': 3, 't': 5}]}), encoding='utf-8')
now = datetime.now().strftime('%Y-%m-%d %H:%M')
W._web_db = lambda sql, a=(): [(now,)] if a and a[0] == 10 else [('2020-01-01',)]
print(W._pf_news1('Abc'), W._pf_news1('nobody'))
