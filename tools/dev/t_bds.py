exec(open('/home/claude/hx2/load.py').read())
from datetime import datetime, timedelta
W = object.__new__(app.MainWindow)
t = datetime.now().date(); soon = t + timedelta(days=4)
for b in [f'{t.month}/{t.day}', f'{soon.month}/{soon.day}', '2/29', '13/40', 'x']: print(b, W._pf_bdsoon(b))
W._pf_quick0 = lambda u: [['♋ 星座', '巨蟹座', 2, 0], ['🎂 生日', f'{soon.month}/{soon.day}', 2, 0]]
print(W._pf_quick('a'))
d = {'mark': {}, 'man': {}, 'f': [{'id': 'a', 'c': 'bday', 'v': f'{soon.month}/{soon.day}', 'how': 'self', 'sid': 1, 't': 100, 'ev': {}}], 'done': {}, 'ask': {}}
W._pf_load = lambda u: d; W._web_sessions = lambda n=0, u='': []; W._sid_label = lambda s: str(s); W._yt_at = lambda s, t: ''
W._hist_ranges = lambda s: []; W._vb_index = lambda: {}; W._pf_fandia = lambda u: {}
print([(c['c'], c.get('soon'), c.get('der')) for c in W._pf_info('x')['cats']])
