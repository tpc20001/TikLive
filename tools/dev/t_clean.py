exec(open('/home/claude/hx2/load.py').read())
import types as _ty; app._stt_sub_path = lambda sid: _ty.SimpleNamespace(exists=lambda: sid % 2 == 0)
W = object.__new__(app.MainWindow)
subs = [[100, 104, '我是巨蟹座的']]
W._stt_sub = lambda sid, v='': {'segs': subs}
rows = [(i, 'h%d' % (i % 5)) for i in range(100, 0, -1)]
W._web_db = lambda sql, a=(): rows if 'FROM sessions WHERE ended_at' in sql else ([] if 'comments' in sql else [])
W._roster_ids = lambda: ['h%d' % i for i in range(5)]; W.engines = {}; W._jh_why_not = lambda: ''
W.cfg = lambda k: None
import time; app.time.sleep = lambda s: None
orig = W._pf_load; cnt = [0]
def ld(u): cnt[0] += 1; return orig(u)
W._pf_load = ld
print('n1', W._pf_work(max_n=200), 'loads', cnt[0]); cnt[0] = 0
print('n2', W._pf_work(max_n=200), 'loads', cnt[0])
