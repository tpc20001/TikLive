exec(open('/home/claude/hx2/load.py').read())
import types, time
from datetime import datetime, timedelta
W = object.__new__(app.MainWindow)
c = {'stt.auto': True, 'rec.catchup': False}; W.cfg = lambda k: c.get(k)
W._stt_info = lambda: {'installed': True, 'use_gpu': True}
st = app._stt_state(); st['bq2'] = []; st['mq2'] = []; st['lanes2'] = {'bg': None, 'fg': None}
W._stt_plan = lambda: {'max': 5}
app._stt_sub_sids = lambda: {10}
W._busy_session_ids = lambda: set(); W._converting_sids = lambda: []; W._stt_queued = lambda: []; W._stt_busy = lambda: set()
W._nc = lambda: {'NoChat': 1}
now = datetime.now()
rows = [(i, (now - timedelta(days=i)).isoformat(), 'NoChat' if i % 5 == 0 else 'a') for i in range(400, 0, -1)]
W._web_db = lambda sql, a=(): rows
def src(sid):
    if sid % 7 == 0: raise RuntimeError('no audio')
    return [('x', 1, 'audio')]
W._stt_sources = src
got = []; W._ui_call = types.SimpleNamespace(emit=lambda f: f()); W._stt_add = lambda add, manual=False: got.extend(add)
loop = types.SimpleNamespace(stt_auto_t=0)
W._stt_auto_tick(loop); print('add', got, 'back', st.get('back_n'), 'over', st.get('bg_over'))
