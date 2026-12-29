exec(open('/home/claude/hx2/load.py').read())
import json, time, os, sys
from pathlib import Path
from urllib.parse import urlparse, parse_qs
H = object.__new__(app.MainWindow); M = object.__new__(app.MainWindow)
for W in (H, M):
    W._wd_log = print; W._jh_log = print; W._experiment_ffmpeg = lambda: '/usr/local/bin/ffmpeg'
    W._jh_scan_pause = lambda drv: ''; W._jh_hdd_drv = lambda p: ('R:' if 'jht' in str(p) else ''); W._cg2_level = lambda: 0
H.__dict__['_hlp_c'] = {}; H._stt_cfg = lambda: {'model': 'x', 'gpu': False, 'threads': 1}
app._stt_exe = lambda: None
def fake_http(path, data=None, raw=None, timeout=20):
    u = urlparse('/' + path); q = {k: v[0] for k, v in parse_qs(u.query).items()}; n = u.path.strip('/')
    if n == 'helper/info': return H._hlp_info()
    if n == 'helper/up': return H._hlp_up(q['id'], int(q['off']), int(q['size']), raw)
    if n == 'helper/start': return H._hlp_start(data['id'], data['size'], data.get('kind', 'stt'))
    if n == 'helper/stt': return H._hlp_stat(q['id'])
    if n == 'helper/peer': return H._hlp_peer_in(data)
    raise RuntimeError(n)
M._hlp_http = fake_http; M.__dict__['_hlp_c'] = {'url': 'http://x:1/abc', 'stt': True}
mp4 = Path('/home/claude/hx2/jht/a.mp4')
loc = M._jh_scan_file('/usr/local/bin/ffmpeg', mp4, 0)
print('local frames', len(loc), loc[1][:3], type(loc[1][-1]), len(loc[1][-1]))
t = time.time(); RM = M._hlp_remote_jh([mp4], 7, 'amy'); print('remote took', round(time.time()-t,1))
r = RM.get('a.mp4'); print('remote frames', len(r) if r else None, r[1][:3] if r else None)
print('same', [tuple(x[:-1]) for x in loc] == [tuple(x[:-1]) for x in r], all(a[-1] == b[-1] for a, b in zip(loc, r)))
print('stat', M.__dict__['_hlp_s'], 'helper jobs dir left:', list(H._hlp_jdir().glob('*')))
# stage dir
H.__dict__['_hlp_c'] = {'stage': '/tmp/claude-0/stg'}; os.makedirs('/tmp/claude-0/stg', exist_ok=True); print('jdir', H._hlp_jdir())
H.__dict__['_hlp_c'] = {'stage': '/nonexist'}; print('jdir fallback', H._hlp_jdir())
H.__dict__['_hlp_c'] = {}
# jh disabled
M.__dict__['_hlp_c']['jh'] = False; print('disabled', M._hlp_remote_jh([mp4], 7, 'amy'))
M.__dict__['_hlp_c']['jh'] = True
# peer
M.__dict__['_jh_s'] = None; M._jh_cfg = lambda: {'on': True}; M.pc_role_name = lambda: '24/7'
app._stt_state = lambda d={'bq2':[{'sid':5}], 'mq2':[], 'lanes2':{'bg':{'sid':3,'name':'Bob','pct':40,'stage':'x'},'fg':None}}: d
M._stt_lanes = lambda: app._stt_state()['lanes2']
print('peer', H._hlp_peer_in({'st': M._hlp_peer_stat()}))
print(H._hlp_want_set({'stt': False}))
H._hlp_info = lambda: {'jobs': [{'k':'jh','st':'run','gb':2.1}], 'stt': True, 'gpu': 'CPU'}
H._hlp_awake_line = lambda: ''
lines, P = H._hlp_light_lines(); print('\n'.join(lines))
import collections
app.shutil.disk_usage = lambda p: collections.namedtuple('U','total used free')(1e13,0,5e12)
RM = M._hlp_remote_jh([mp4], 9, 'amy'); print('staged run frames', len(RM.get('a.mp4') or []), 'stage left', list(M._hlp_stage_dir().glob('*')))
