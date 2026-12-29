exec(open('/home/claude/hx2/load.py').read())
import time, tempfile
from pathlib import Path
M = object.__new__(app.MainWindow); M._jh_log = print; M._wd_log = print
JD = Path(tempfile.mkdtemp(dir='/tmp/claude-0')); M._jh_d = lambda: JD; (JD/'ai').mkdir()
CFG = {'ai_yt': True}; M._jh_cfg = lambda: CFG; M._jh_save = lambda k: None
DONE = {'1': {'u': 'kiki', 'g': 'AD', 'st': 'done', 't': 1}, '2': {'u': 'bob', 'g': 'AD', 'st': 'done', 't': 2}}
M._jh_load = lambda k, d=None: DONE if k == 'done' else {}
M._jh_S = lambda: {}; M._vb_index = lambda: {}
M._web_db = lambda sql, a=(): [['kiki']] if a == (8179,) else [['bob']]
M._yt_linkmap = lambda: {}
for s in (1, 2): (JD/'ai'/f'{s}.json').write_text('{}')
M._jh_ai_p = lambda sid: JD/'ai'/f'{sid}.json'
# 3060 has old AI → auto update, return
calls = []
M._hlp_ping = lambda: {'ai': {'have': True, 'ok': True, 'ver': '1.0.1', 'inst': ''}}
M._hlp_http = lambda p, data=None, timeout=0: calls.append(p) or {'ok': True}
M._hlp_ai_lane(); print('redo', CFG.get('ai_pri'), CFG.get('redo8179'), (JD/'ai'/'1.json').exists(), (JD/'ai'/'2.json').exists(), 'calls', calls)
M._hlp_ai_lane(); print('2nd calls', calls)
# interleave
M._hlp_ping = lambda: {'ai': {'have': True, 'ok': True, 'ver': '1.0.2'}}
M._hlp_ai_cands = lambda local: [(0, 10, 'kiki', ['x'])] * 3 if local else [(0, 20, 'bob', [])] * 2
seq = []
M._hlp_remote_ai = lambda fs, sid, u: seq.append(('L', sid)) or False
M._hlp_ai_yt = lambda sid, u: seq.append(('Y', sid)) or False
M._hlp_jh_pending = lambda: False
M._hlp_ai_lane(); print("seq", seq)
