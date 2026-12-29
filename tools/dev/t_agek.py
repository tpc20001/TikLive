exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
for v,y in [('25 歲','2025'),('26 歲','2026'),('25 歲',None),('88 年次（約 27 歲）',None),('1998 年生（約 28 歲）',None),('巨蟹座',None),('25 歲','xx')]: print(v,y,'→',W._pf_agek(v,y))
d = {'mark': {}, 'man': {}, 'f': [{'id': 'a', 'c': 'age', 'v': '24 歲', 'how': 'self', 'sid': 1, 't': 100, 'ev': {}, 'y': '2025'}, {'id': 'b', 'c': 'age', 'v': '25 歲', 'how': 'qa', 'sid': 2, 't': 100, 'ev': {}, 'y': '2026'}], 'done': {}, 'ask': {}}
W._pf_load = lambda u: d; W._web_sessions = lambda n=0, u='': []; W._sid_label = lambda s: str(s); W._yt_at = lambda s, t: ''
W._hist_ranges = lambda s: []; W._vb_index = lambda: {}; W._pf_fandia = lambda u: {}
print([(c['c'], [(v['v'], v['ss']) for v in c['vals']]) for c in W._pf_info('x')['cats']])
