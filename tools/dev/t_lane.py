exec(open('/home/claude/hx2/load.py').read())
import time, threading, json
from pathlib import Path
M = object.__new__(app.MainWindow); M._jh_log = print; M._wd_log = print
M.__dict__['_hlp_c'] = {'url': 'http://x:1/a', 'stt': True}
M._hlp_ping = lambda fresh=False: {'stt': True, 'jh': True}
M._jh_cfg = lambda: {'on': True}
M._jh_cands = lambda: [(1,'a','AD',0,0),(2,'b','S',0,0),(3,'c','AD',0,0),(4,'d','AD',0,0)]
calls = []
def feat(sid, u, rate=60, remote=False):
    calls.append((sid, remote, sorted(M._jh_S()['hclaim']))); time.sleep(0.5); return {'b': [1]}
M._jh_feat = feat
app.time.sleep = (lambda f: (lambda s: f(min(s, 0.05))))(time.sleep)
M._hlp_jh_lane(); print('jh lane calls', calls, 'run flag', M.__dict__['_hlp_jl_run'], 'claims', M._jh_S()['hclaim'])
# STT lane
st = {'bq2': [{'sid': 10, 'u': 'x'}, {'sid': 11, 'u': 'y'}, {'sid': 12, 'u': 'z'}], 'mq2': [], 'lock': threading.Lock(), 'hist': [], 'lanes2': {'bg': None, 'fg': None}, 'logn': 0, 'log': __import__('collections').deque(maxlen=50)}
app._stt_state = lambda: st
M._stt_lanes = lambda: st['lanes2']; M._stt_busy = lambda: set(); M._nc = lambda: set(); M._stt_catchup_block = lambda: False
done = []
def job(sid, ctx):
    assert ctx['lane'] == 'hlp' and ctx['remote_only']
    if sid == 11: ctx['remote_fail'] = True; raise RuntimeError('fail')
    done.append(sid); return 5
M._stt_job = job
M._hlp_stt_lane(); print('stt done', done, 'queue', [j['sid'] for j in st['bq2']], 'hist', [(h['sid'], h['ok']) for h in st['hist']], 'lane', st['lanes2'].get('hlp'), M.__dict__['_hlp_sl_run'])
