# V1.6.48 溫度直接問驅動；1080 拔掉以後調度回到一張卡
exec(open('/home/claude/hx2/load.py').read())
import json, tempfile, time, types, os, socket, subprocess
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:900])
C = app._side_module('sched'); T = Path(tempfile.mkdtemp()); app.__dict__['PACKAGE_ROOT'] = T; C.central_on = lambda w: True
M = object.__new__(app.MainWindow); M._wd_log = lambda *a: None; M._hlp_role = lambda: False; M.sysmon = types.SimpleNamespace(data={})
r0 = subprocess.run; hit = []; subprocess.run = lambda *a, **k: hit.append(a) or r0(['true'], **{q: v for q, v in k.items() if q != 'creationflags'})
app.__dict__['_nvml_rows'] = lambda: [['a', '5', '61', '9'], ['b', '5', '70', '9'], ['c', '5', '[N/A]', '9']]; chk('溫度：兩張取高的、不開 nvidia-smi', M._hlp_gtemp() == 70 and not hit, hit)
M.__dict__.pop('_hlp_gt_c'); app.__dict__['_nvml_rows'] = lambda: [['a', '5', '[N/A]', '9']]; chk('讀不到溫度：不當掉', M._hlp_gtemp() is None and not hit); subprocess.run = r0
C.set_cfg(M, {'enabled': True, 'cards': {'3060': {'3060': 0, '1080': 100}}, 'gpin': {'ai_dance@3060': '1080'}})
def rep(g, a='TikLive'): return C.ingest(M, {'v': 2, 'from': '3060', 'app': a, 'ver': 'V', 'idle_s': 0, 'sys': {'cpu': 20, 'gpu': 10, **({'gpus': g} if g else {})}, 'actions': [{'id': 'ai_dance' if a == 'TikLive' else 'convert', 'label': 'a', 'kind': 'compute', 'state': 'run'}]})
G = [{'n': '3060', 'use': 9, 'vram': [1, 12], 'jobs': []}, {'n': '1080', 'use': 9, 'vram': [1, 8], 'jobs': []}]
rep(G); rep(None, 'SortCut'); chk('兩張卡：看得到', len(C.state(M)['machines']['3060']['sys'].get('gpus') or []) == 2)
b = rep(None); rep(None, 'SortCut'); z = C.state(M)['machines']['3060']; print('  ', b.get('cards'), z['sys'].get('gpus'), b['actions'])
chk('拔掉以後：1080 那欄不見', not z['sys'].get('gpus'), z['sys']); chk('以前調的 0% 不會把 3060 關掉', not b.get('cards') and b['actions']['ai_dance']['go'], b)
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
