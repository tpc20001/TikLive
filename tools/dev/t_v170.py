# V1.6.69 使用者 01/01 02:10「都沒在動呢」：3060 空等的三個原因
exec(open('/home/claude/hx2/load.py').read())
import os, tempfile, time
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:500], flush=True)
T = Path(tempfile.mkdtemp()); app.PACKAGE_ROOT = str(T); app.LOG_DIR = T; SM = app._side_module; HC = SM('hconv'); S_ = SM('sched'); SL = SM('singlab'); H6 = SM('help60'); GP = SM('gpus'); W = app.__dict__
# 1 以前失敗的記憶不跟著新版走
app.QApplication._i._tlm_hconv = {'on': True, 't': time.time(), 'why': '', 'bad': {'a': 2}, 'block': 'a', 'cool': time.time() + 300, 'n': 0, 'gb': 0.0}; app._merge_queue()['waiting'].append('a')
s = HC._st(W); HC._pc(s, '3060')['on'] = True; chk('舊版失敗兩次卡住的那部：更新後不再卡著 3060', HC.ready(W), s); s['own']['a'] = 1; chk('新版自己失敗兩次的還是會讓 1060 做', HC.own(W, 'a')); s['own'].clear()
# 2 1060 送不出來：不要叫幫手等
class W0(app.MainWindow): __module__ = 'app'
Z = object.__new__(W0); Z._hlp_role = lambda: False; Z._wd_log = lambda m: None; h = types.SimpleNamespace(); C = {'w': '', 'b': 0}; H6.todo = lambda w, x: (50, C['b']); H6.stock = lambda w: 9999; H6.M = lambda w, n: types.SimpleNamespace(quota=lambda w: 50); Z._jh_why_not = lambda: C['w']
def why(): h.__dict__.pop('_h60', None); return H6.why(Z, h)
chk('1060 送得出來：先幫 1060', '先幫' in why()); C['w'] = '正在刪 MP4'; chk('1060 在刪影片、搬檔、C 槽吃緊：幫手先做舊的', why() == ''); C['b'] = 3; chk('還有字幕等著：照樣先幫', '字幕' in why() and '新下播' not in why()); C.update(w='', b=0)
h.__dict__['_h60i'] = time.time() - 200; why(); chk('說有事、3 分鐘沒東西來：先做舊的', why() == '')
# 3 實驗室只用 CPU 的步驟
cf = S_.cfg(Z); cf['enabled'] = True; A = lambda i, st='run', k='compute', **q: dict({'id': i, 'label': i, 'kind': k, 'state': st}, **q)
class WX: pass
def rep(kind):
    SL.lab_runs = lambda w: [('3060', {'job': {'kind': kind}})] if kind else []
    S_.st(Z)['labt'] = {}; m = {'v': 2, 'from': '3060', 'app': 'TikLive', 'actions': [A('ai_dance'), A('dance_lab', k='cpu'), A('conv', mild=1)]}
    S_.st(Z).pop('calc', None); S_.ingest(Z, m); S_.st(Z).pop('calc', None); return {k: v['go'] for k, v in S_.ingest(Z, m)['actions'].items()}
chk('算指紋（只用 CPU）：看跳舞、轉檔照跑', rep('dfp') == {'ai_dance': True, 'dance_lab': True, 'conv': True}, rep('dfp')); chk('你按的輸出（用顯示卡）：實驗室先', rep('sgr') == {'ai_dance': False, 'dance_lab': True, 'conv': False}, rep('sgr')); chk('不知道在做什麼：照舊讓', not rep('')['ai_dance'])
B = object.__new__(W0); S_._dl_busy = lambda w: True; R = {}; S_.resp = lambda w: R; chk('3060 自己也照中央說的', GP.lab(B)); R['lab'] = 0; chk('中央說只用 CPU → 顯示卡照用', not GP.lab(B)); R['lab'] = 1; chk('用顯示卡 → 讓', GP.lab(B))
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
