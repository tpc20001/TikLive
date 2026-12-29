# V1.6.30 傳給 3060 的時候它剛好重開：等它回來接著傳
exec(open('/home/claude/hx2/load.py').read())
import tempfile, time as _t, types, threading, os
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:900], flush=True)
T = Path(tempfile.mkdtemp()); app.__dict__['PACKAGE_ROOT'] = T; W = object.__new__(app.MainWindow); LG = []; W._jh_log = LG.append; W._wd_log = LG.append; JS = {}; W._jh_S = lambda: JS
W._hlp_cfg = lambda: {'jh': True}; W._hlp_base = lambda: 'http://x'; W._hlp_ping = lambda *a: {'jh': 1, 'ai': {}}; W._jh_cfg = lambda: {}; W._jh_sing_on = lambda u: False; W._jh_name = lambda u: u; W._jh_scan_pause = lambda d: ''; W._jh_hdd_drv = lambda p: ''; W._hlp_stage = lambda *a: {}; W._jh_ai_put = lambda *a: None; W._hlp_fjid = lambda k, n, s: 'ab' * 8
app.__dict__['_app_closing'] = lambda: False; SM = app._side_module; SM('sched').off = lambda *a: ''; SM('oldrun').mine = lambda *a: False; SM('oldrun').lend = lambda *a: False; SM('oldrun').tag = lambda s: f'#{s}'
MH = sys.modules.get('mw_hlp') or None
f = T / 'a.mp4'; f.write_bytes(os.urandom(40 << 20)); G = {'got': 0, 'down': 0, 'n': 0, 'buf': b'', 'calls': []}
def http(path, data=None, raw=None, timeout=0):
    p = path.split('?')[0]; G['calls'].append(p)
    if G['down'] > 0: G['down'] -= 1; raise OSError('<urlopen error EOF occurred in violation of protocol>')
    if p == 'helper/up':
        off = int(path.split('off=')[1].split('&')[0])
        if off != len(G['buf']): return {'ok': True, 'got': len(G['buf']), 'resync': True}
        G['buf'] += raw; G['n'] += 1
        if G['n'] == G.get('at'): G['down'] = G['k']
        if G['n'] == G.get('lost'): G['buf'] = b''; G['lost'] = 0
        return {'ok': True, 'got': len(G['buf'])}
    if p == 'helper/start': return {'ok': len(G['buf']) == f.stat().st_size, 'message': '檔案還沒傳完'}
    if p == 'helper/stt': return {'ok': True, 'st': 'done', 'res': [[1.0, 2, None]], 'tsp': {'q': 60, 's': 30, 'a': 600, 'dur': 3600, 'af': 0, 'fw': '打不開（PermissionError 5）', 'sg': {'看關鍵畫面': 300, '停著（讓給 ComfyRemote）': 200}}}
    return {'ok': True}
W._hlp_http = http; rs = _t.sleep; SL = []
import builtins
for m in list(sys.modules.values()):
    if getattr(m, '__name__', '').endswith('mw_hlp'): m.time = types.SimpleNamespace(**{k: getattr(_t, k) for k in dir(_t) if not k.startswith('_')}); m.time.sleep = lambda s: SL.append(s)
app.__dict__['time'].sleep = lambda s: (SL.append(s), rs(min(s, .01)))[1]
def go(**k): G.update(got=0, n=0, buf=b'', calls=[], down=0, at=0, k=0, lost=0); G.update(k); LG.clear(); SL.clear(); return W._hlp_remote_jh([str(f)], 5, 'amy')
r = go(); chk('平常：傳完、拿回結果', list(r) == ['a.mp4'] and G['buf'] == f.read_bytes(), (r, LG)); chk('紀錄寫 AI 的時間花在哪、加速版為什麼沒用到', any('AI 10.0 分鐘（加速版沒用到：打不開（PermissionError 5））（看關鍵畫面 5.0、停著（讓給 ComfyRemote） 3.3）' in z for z in LG), LG); r = go(at=1, k=3); chk('傳到一半 3060 重開：等它回來接著傳，不用重來', list(r) == ['a.mp4'] and G['buf'] == f.read_bytes() and SL.count(15) == 3, (list(r), SL, LG))
r = go(at=2, k=99); chk('等兩分鐘還沒回來：照原本的（放回去）', not r and SL.count(15) == 8 and '沒成功' in LG[-1], (r, SL.count(15), LG)); r = go(lost=1); chk('重開以後那一份不見了：從頭傳，不會接錯', list(r) == ['a.mp4'] and G['buf'] == f.read_bytes(), (list(r), len(G['buf']), LG))
app.__dict__['time'].sleep = rs; print('全部通過' if ok else '★ 有錯')
