# V1.6.58 B05 公平：別的程式在跑也量得準
exec(open('/home/claude/hx2/load.py').read())
import threading, random, types, contextlib, json, shutil, tempfile, time
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:600], flush=True)
B = app._side_module('ailab'); C = app._side_module('sched'); T = Path(tempfile.mkdtemp()); w = object.__new__(app.MainWindow); w._hlp_joblog = lambda x: None; w.__dict__['_hlp_jl'] = threading.Lock(); C.turn = lambda *a: contextlib.nullcontext(); C._vram = lambda w: [6, 12]; app.__dict__['_nvml_rows'] = lambda: [[0, 0, 0, 100.]]
f = T / 'a.yt.mp4'; shutil.copy('/tmp/abv/src.mp4', f); TRUE = {'': 60., 'f16': 40., 'nw': 50., 'f16,nw': 33., 'f16,nw,half': 25.}; LOG = []
def run(busy, bad=()):
    LOG.clear(); n = [0]
    def scan(s, x, q, ff, **k):
        o = x['opt']; z = busy(n[0]); n[0] += 1; LOG.append(o); x['ai_st'] = {'看': TRUE[o] * z, '停著等': 500.}
        return None if o in bad else {'fast': 1, 'opt': o, 'hit': 1}
    app.MainWindow._hlp_ai_scan = scan; x = {'ab': list(TRUE), 'cut': [0, 20]}; B.h_run(w, x, str(f), 'ffmpeg'); return {a['o']: a for a in x['ai_res']['ab']}
A = run(lambda n: 1.0); chk('沒人用：各量三次就好', len(LOG) == 15 and all(a['rp'] == 3 and a['sp'] == 0 for a in A.values()), LOG); chk('每輪順序不一樣', LOG[:5] != LOG[5:]); chk('停著等的不算', A['']['sec'] == 60)
A = run(lambda n: 1.8 if n < 5 else 1.0); chk('第一輪剛好在跑 ComfyRemote：量出來還是真的', all(abs(a['sec'] - TRUE[o]) < .2 for o, a in A.items()), {o: (a['sec'], a['sp']) for o, a in A.items()}); chk('有多量幾次', len(LOG) >= 15)
A = run(lambda n: 2.0 if n == 0 else 1.0); chk('只有「現在的」被拖慢：以前會算錯，現在不會', A['']['sec'] == 60 and A['']['rp'] == 3, A[''])
r = random.Random(3); bad = 0
for _ in range(40): A = run(lambda n: 1.0 if r.random() < .6 else r.uniform(1.2, 2.2)); bad += sum(1 for o, a in A.items() if a['sec'] > TRUE[o] * 1.05 and a['sp'] <= B.BADD)
chk('四成時間在忙：不準的幾乎都有標出來', bad <= 6, bad); print('   200 個裡不準又沒標的：', bad)
A = run(lambda n: 1.0, bad=('nw',)); chk('有一種跑不起來：其他照樣，不會一直重試', not A['nw']['ok'] and LOG.count('nw') == 1 and A['f16']['ok'], LOG)
S_ = {}; w._yt_json = lambda n, d=None: S_.get(n, d); w._yt_save = lambda n, d: S_.__setitem__(n, d)
def op(role, f): S_.clear(); S_.update(f); w.__dict__.pop('_ailab', None); w._hlp_role = lambda: role; return B.opt(w)
chk('幫手沒存過：預設用全部', op('4080', {}) == 'f16,nw,half'); chk('按過的照他按的', op('3060', {B.OPTF: {'o': ''}}) == '' and op('3060', {B.OPTF: {'o': 'f16'}}) == 'f16'); chk('1060 不變', op('', {}) == '')
S_.clear(); S_[B.F] = {'st': 'done', 'P': [{'v': 'a', 'k': '👍', 'a': 0, 'b': 9}], 'R': {'3060|0|': {'ok': 1, 'sec': 9, 'dur': 9, 'g': []}}, 'T': {}, 'use': {'3060': 'f16'}}; w.__dict__['_ailab'] = {'d': None, 'run': set(), 'why': {}, 't0': 0, 'ld': 1}; B.load(w); B.tick(w); chk('舊結果留著、不會自己重跑', B.load(w)['st'] == 'done' and len(B.load(w)['R']) == 1 and not B.table(w, '3060')[0]['bad'])
print('全部通過' if ok else '★ 有錯'); os._exit(0)
