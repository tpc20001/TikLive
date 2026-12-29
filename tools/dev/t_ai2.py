exec(open('/home/claude/hx2/load.py').read())
import json, time, os, sys, base64
from pathlib import Path
from urllib.parse import urlparse, parse_qs
H = object.__new__(app.MainWindow); M = object.__new__(app.MainWindow)
for W in (H, M):
    W._wd_log = print; W._jh_log = print; W._experiment_ffmpeg = lambda: '/usr/local/bin/ffmpeg'
    W._jh_scan_pause = lambda drv: ''; W._jh_hdd_drv = lambda p: ''; W._cg2_level = lambda: 0
H.__dict__['_hlp_c'] = {}; H._stt_cfg = lambda: {'model': 'x', 'gpu': False, 'threads': 1}; H._hlp_role = lambda: True; H._hlp_comfy_q = lambda: 0
app._stt_exe = lambda: None
def fake_http(path, data=None, raw=None, timeout=20):
    u = urlparse('/' + path); q = {k: v[0] for k, v in parse_qs(u.query).items()}; n = u.path.strip('/')
    if n == 'helper/info': return H._hlp_info()
    if n == 'helper/up': return H._hlp_up(q['id'], int(q['off']), int(q['size']), raw)
    if n == 'helper/start': return H._hlp_start(data['id'], data['size'], data.get('kind', 'stt'), data.get('label',''), {k: data.get(k) for k in ('who','fn','sid','ai','win')})
    if n == 'helper/stt': return H._hlp_stat(q['id'])
    if n == 'helper/aiurl': return H._hlp_ai_url(data)
    if n == 'helper/cancel': return H._hlp_cancel(data['id'])
    raise RuntimeError(n)
M._hlp_http = fake_http; M.__dict__['_hlp_c'] = {'url': 'http://x:1/abc', 'stt': True}
print('ai pub', H._ai_pub()); time.sleep(3); print('ai pub2', H._ai_pub())
mp4 = Path('/home/claude/hx2/jht/a.mp4')
M._hist_ranges = lambda sid: [(0.0, 40.0, 'a.mp4', 0.0)]
M.__dict__['_jh_s'] = None
import tempfile; JD = Path(tempfile.mkdtemp(dir='/tmp/claude-0')); M._jh_d = lambda: JD
CFG = {'on': True, 'ai_mode': 'mark', 'ai_thr': 0.4, 'min_len': 40}; M._jh_cfg = lambda: CFG
# 1) 看動作＋AI 一起
t = time.time(); RM = M._hlp_remote_jh([mp4], 7, 'amy'); print('remote jh took', round(time.time()-t,1), 'frames', len(RM.get('a.mp4') or []))
A = M._jh_ai_load(7); print('ai saved', bool(A), list((A or {}).get('files', {}).keys()), (A or {}).get('files', {}).get('a.mp4', {}).get('aw'))
TL = M._jh_ai_tl(7); print('TL', len(TL['kf']), len(TL['dn']), len(TL['au']), len(TL['e10']), TL['aw'])
print('judge', {k: v for k, v in M._jh_ai_judge(7, 5, 30).items() if k != 'e'})
CFG['ai_thr']=0.0; CFG['min_len']=10
print('extra', M._jh_ai_extra(7, []))
print('extra overlap', M._jh_ai_extra(7, [(0, 40, 1.0)]))
D=M._jh_load('done', {}); D['7']={'st':'none','g':'AD','u':'amy','t':1}
M._jh_grades=lambda: {'amy':'AD'}; M._web_db=lambda q,a: [[1765400000,None,'2026-12-11T10:00:00']]; M._jh_why_not=lambda: ''
calls=[]; M._jh_do_dance=lambda sid,u,t0,te: (calls.append(sid), ('done',1))[1]
S_={'lk':M._jh_S()['lk']}; M._jh_ai_recut(M._jh_S(), time.time()+60); print('recut', calls, M._jh_load('done',{})['7'])
M._jh_ai_recut(M._jh_S(), time.time()+60); print('recut again (no new ai)', calls)
del M._jh_do_dance
CFG['ai_thr']=0.4; CFG['min_len']=40
# 2) 精華片段＋套分數＋藏起來模式
I = M._jh_load('items', {}); I['x1'] = {'id': 'x1', 'k': 'dance', 'u': 'amy', 'sid': 7, 't': 5.0, 'd': 20.0, 'f': '/nope.mp4'}; M._jh_save('items')
print('apply', M._jh_ai_apply(7), M._jh_load('items', {})['x1'].get('ai', {}).get('p'))
CFG['ai_mode'] = 'hide'; CFG['ai_thr'] = 0.99; M._jh_ai_apply(7, rescore=True); print('hidden', M._jh_load('items', {})['x1'].get('hid'))
CFG['ai_mode'] = 'mark'; M._jh_ai_apply(7, rescore=True); print('unhidden', M._jh_load('items', {})['x1'].get('hid'))
# 3) 學 👍👎
import random
I = M._jh_load('items', {}); ai0 = I['x1']['ai']
for i in range(20):
    good = i % 2 == 0; x = [0.8 if good else 0.2, 0.9 if good else 0.1, 0.7 if good else 0.05, 0.5, 0, 0, 0.5, 0.3]
    I[f'g{i}'] = {'id': f'g{i}', 'k': 'dance', 'u': 'amy', 'sid': 7, 't': 0, 'd': 1, 'f': '', 'fb': 1 if good else -1, 'ai': dict(ai0, x=x)}
Mo = M._jh_ai_train(); print('train', Mo.get('n'), Mo.get('acc'), len(Mo.get('w') or []))
print('score good/bad', M._jh_ai_score([0.8,0.9,0.7,0.5,0,0,0.5,0.3], None), M._jh_ai_score([0.2,0.1,0.05,0.5,0,0,0.5,0.3], None))
print('stat', M._jh_ai_stat())
# 4) 只跑 AI（舊場次）
(JD/'ai'/'7.json').unlink(); print('remote ai', M._hlp_remote_ai([mp4], 7, 'amy'), bool(M._jh_ai_load(7)))
# 5) YouTube：假 yt-dlp、把網址換成本機檔
M._ytdlp_paths = lambda: ('/home/claude/hx2/ai/fake_ytdlp', '/bin/true')
M._yt_linkmap = lambda: {9: [(0.0, 'https://www.youtube.com/watch?v=abcdefghijk', 1)]}
real_scan = H._hlp_ai_scan
H._hlp_ai_scan = lambda x, src, ff, **k: real_scan(x, str(mp4) if str(src).startswith('https') else src, ff, **k)
M._hist_ranges = lambda sid: []
print('yt', M._hlp_ai_yt(9, 'bob'))
A9 = M._jh_ai_load(9); f9 = (A9 or {}).get('files', {}).get('yt1', {}); print('yt saved', f9.get('yt'), f9.get('aw'), list((f9.get('th') or {}).keys()))
M._jh_keys = lambda sid: set(); CFG['ai_thr'] = 0.0; CFG['min_len'] = 10
print('yt items', M._jh_ai_yt_items(9, 'bob'), [(x.get('ytv'), x.get('ai',{}).get('p')) for x in M._jh_load('items', {}).values() if x.get('src') == 'yt'])
print('thumbs', list((JD/'th').glob('*.jpg')))
