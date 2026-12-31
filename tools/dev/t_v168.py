# V1.6.67 實驗室在跑：別的都停，實驗室自己不能跟著停（使用者 01/01 01:42 截圖：3060 全部互等）
exec(open('/home/claude/hx2/load.py').read())
import json, os, tempfile, time
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:600], flush=True)
T = Path(tempfile.mkdtemp()); app.PACKAGE_ROOT = str(T); app.LOG_DIR = T; SM = app._side_module; S_ = SM('sched'); SL = SM('singlab')
class W0(app.MainWindow): __module__ = 'app'
Z = object.__new__(W0); Z._hlp_role = lambda: False; Z._wd_log = lambda m: None; cf = S_.cfg(Z); cf['enabled'] = True
A = lambda i, s='run', k='compute', **q: dict({'id': i, 'label': i, 'kind': k, 'state': s}, **q)
def rep(L):
    S_.st(Z).pop('calc', None); m = {'v': 2, 'from': '3060', 'app': 'TikLive', 'actions': L}; S_.ingest(Z, m); S_.st(Z).pop('calc', None); return S_.ingest(Z, m)
r = rep([A('yt_old'), A('dance_lab', k='cpu'), A('conv', mild=0)]); a = r['actions']
chk('實驗室在跑：看舊場次停、實驗室照跑', not a['yt_old']['go'] and a['dance_lab']['go'], a); chk('C 槽快滿的轉檔不用等實驗室', a['conv']['go'], a['conv'])
r = rep([A('yt_old', 'wait'), A('dance_lab', k='cpu'), A('conv', mild=1)]); a = r['actions']; chk('只是清堆著的轉檔：讓實驗室先', not a['conv']['go'] and '實驗室' in a['conv']['why'], a['conv'])
r = rep([A('yt_old', 'wait'), A('dance_lab', k='cpu')])
# 3060 收到這個回覆
class W3(app.MainWindow): __module__ = 'app'
B = object.__new__(W3); B._hlp_role = lambda: True; B.SB_DIR = T / 'pd' / 'SortCut'; pd = T / 'pd' / 'TikLive'; pd.mkdir(parents=True); (pd / 'dlab.json').write_text(json.dumps({'t': time.time(), 'busy': True})); B._hlp_j = {'a': {'st': 'run', 'kind': 'aiurl', 'pz': 1, 'step': '🚦 停在原地：實驗室先用'}}; B._hlp_sum = lambda: {}
S_.resp = lambda w: r; S_.central_on = lambda w: False; S_.st(B)['mine'] = {'yt_old': ('compute', 'wait'), 'dance_lab': ('cpu', 'run')}
chk('前提：中央叫 3060 的顯示卡工作全停', S_.paused(B))
o = {x['id']: x['state'] for x in S_.helper_actions(B)}; chk('3060 回報：實驗室是在跑，不是排隊等', o['dance_lab'] == 'run' and o['yt_old'] == 'wait', o)
B._hlp_game = lambda: False; B._hlp_gtemp = lambda: 60; B._hlp_comfy_q = lambda: 0; B._hlp_cap = lambda: 95; B._hlp_cap_eff = lambda: (95, ''); B._ai_exe = lambda: None; B._hlp_nm = lambda: '3060'
SL.a_exe = lambda w: 'x'; src = open(SL.__file__, encoding='utf-8').read()
class OS:
    name = 'nt'
    def __getattr__(s, k): return getattr(os, k)
SL.os = OS(); GP = SM('gpus'); GP.dev = lambda *a: (None, 0); S_.gov = lambda w: 1; S_.part = lambda *a: 1; S_.ruled = lambda *a: True
def ctl():
    B.__dict__.setdefault('_slab_a', {}).pop('ctl_t', None); (pd / 'sing_ctl.json').unlink(missing_ok=True); SL.a_ctl(B)
    for _ in range(50):
        time.sleep(.05)
        if (pd / 'sing_ctl.json').exists(): time.sleep(.05); return json.loads((pd / 'sing_ctl.json').read_text(encoding='utf-8'))
z = ctl(); chk('實驗室不會跟著停；聽唱歌照樣讓', z and z['dl'] == '' and z['pause'] == 1, z)
r['actions']['dance_lab']['go'] = False; z = ctl(); chk('你在調度按實驗室「先停」還是會停', z and '先停' in z['dl'], z)
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
