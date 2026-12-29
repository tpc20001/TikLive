exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
for b in ['1/1','1/20','2/18','2/19','3/21','6/22','7/22','7/23','10/10','10/24','12/21','12/22','12/31','13/1']: print(b, W._pf_zod(b), end=' ; ')
print()
d = {'mark': {}, 'man': {}, 'f': [{'id': 'a', 'c': 'bday', 'v': '10/10', 'how': 'crowd', 'sid': 1, 't': 100, 'ev': {}}], 'done': {}, 'ask': {}}
W._pf_load = lambda u: d; W._web_sessions = lambda n=0, u='': []; W._sid_label = lambda s: str(s); W._yt_at = lambda s, t: ''
W._hist_ranges = lambda s: []; W._vb_index = lambda: {}; W._pf_fandia = lambda u: {}
print([(c['c'], c.get('der'), c.get('clash')) for c in W._pf_info('x')['cats']])
d['f'].append({'id': 'b', 'c': 'star', 'v': '巨蟹座', 'how': 'self', 'sid': 1, 't': 50, 'ev': {}})
print([(c['c'], c.get('der'), c.get('clash')) for c in W._pf_info('x')['cats']])
