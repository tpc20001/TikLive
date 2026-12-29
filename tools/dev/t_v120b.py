# V1.6.30 🎙 songcut：誰唱、排法 → 交給工人的單子
# 真的 1060 那一邊（songcut.py）＋真的頁面：給 t_v132.js 用
import sys, os, json, re, shutil, types, threading, time, urllib.parse
exec(open('/home/claude/hx2/load.py').read())
from pathlib import Path
import tempfile
T = Path(tempfile.mkdtemp()); app.__dict__['PACKAGE_ROOT'] = T; O = Path('/tmp/lk/state'); shutil.copytree(O / 'songcut', T / '_DB_SSD/songcut'); I = json.load(open(O / 'items.json')); PD = T / 'pd'; (PD / 'TikLive').mkdir(parents=True)
SM = app._side_module; SL = SM('singlab'); SG = SM('songcut'); app.__dict__['_s2tw'] = lambda s: s; shutil.disk_usage = lambda p: types.SimpleNamespace(free=9e11)
w = object.__new__(app.MainWindow); w._wd_log = print; w._jh_log = print; w._hlp_role = lambda: False; w.streamer_names = {'amy': '艾咪'}; w._others = lambda: {}; w.SB_DIR = PD / 'SharedBudget'; w._jh_load = lambda k, d: I if k == 'items' else d; w._web_db = lambda sql, a=(): [(s, '2026-01-01T00:00:00', 1.76e9 + s * 864e2) for s in a] if 'live_start_epoch' in sql else [('amy',)]; w._sid_label = lambda s: f'#{s}'; w._hlp_base = lambda: ''; w._sg2_users = lambda: set(); w._jh_cfg = lambda: {'on': False}; w.video_root = lambda: T / 'V'; (T / 'V').mkdir(); w._jh_path = lambda i: None; w._ui_call = types.SimpleNamespace(emit=lambda f: f())
SL.auto_start = lambda w: None; L = SL.L(w); L['agt'] = time.time() + 1e6; SM('sched').off = lambda *a: ''

ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:900], flush=True)
pid = SG.ids(w)[0]; p = SG.P(w, pid); p.update(R=[], sep=1, vol={k: 100 if k == p['main'] else 0 for k in p['K']}, lay='cut', cut='s5'); SG.kick = lambda *a: ''; do = lambda **d: SG.do(w, dict(d, id=pid)); K = SG.show(p); others = [k for k in K if k != p['main']]
r = do(op='set', vf=1); chk('打勾存起來', r['ok'] and p['vf'] == 1 and SG.follow(p)); r = do(op='out'); sp = p['R'][-1]['spec']; chk('單子：每一段在畫面上 100、不在的 0；整條的切法一起給', sp['vf'] == 1 and all(z['on'] == 100 and z['of'] == 0 for z in sp['K']) and {z['k'] for z in sp['K']} >= {q[1] for q in sp['seq']}, sp['K']); p['R'].clear()
do(op='set', vol={others[0]: 40, others[1]: 20}); do(op='out'); Z = {z['k']: z for z in p['R'][-1]['spec']['K']}; chk('和聲：沒在畫面上的照你拉的；主唱不在的時候跟最大聲的和聲一樣', Z[others[0]]['of'] == 40 and Z[others[1]]['of'] == 20 and Z[p['main']]['of'] == 40 and all(z['on'] == 100 for z in Z.values()), Z); p['R'].clear()
do(op='set', vol={k: 0 for k in p['K']}); r = do(op='out'); chk('全部拉到 0 也可以（畫面上的那個會唱）', r['ok'], r); p['R'].clear(); do(op='set', vf=0); r = do(op='out'); chk('沒打勾、全部 0：提醒', not r['ok'] and '沒有聲音' in r['message'], r)
do(op='set', vf=1, lay='grid', vol={p['main']: 100}); do(op='out'); sp = p['R'][-1]['spec']; chk('幾格一起：不管誰在畫面上（照平常）', not sp.get('vf') and 'on' not in sp['K'][0], sp); p['R'].clear()
v0 = SG.view(w, pid); n = v0['nl']; do(op='set', gl=1); v1 = SG.view(w, pid); chk('排法：四格有三種，換了每一格都重算', n == 3 and v0['ce'] != v1['ce'] and [c[3] for c in v1['ce']] == [1080, 360, 360, 360] and v0['g'] != v1['g'], (n, v1['ce'])); do(op='out'); chk('輸出用同一種排法', p['R'][-1]['spec']['cells'] == [list(c) for c in v1['ce']], p['R'][-1]['spec']['cells']); p['R'].clear()
do(op='keep'); do(op='set', gl=0, vf=0); do(op='load', i=0); chk('記住排法：這兩個也一起記', p['gl'] == 1 and p['vf'] == 1, (p.get('gl'), p.get('vf')))
# 拆人聲還沒好的那幾段：換誰唱要每一段都拆好才用人聲
p.update(lay='cut', vf=1, vol={k: 100 if k == p['main'] else 0 for k in p['K']}); a = SG.stem(p); sv = p['xt']['sv'][others[0]]; p['xt']['sv'][others[0]] = {}; b = SG.stem(p); p['vf'] = 0; c = SG.stem(p); p['xt']['sv'][others[0]] = sv; chk('有一段人聲還沒拆好：換誰唱先用整段聲音；沒打勾的不受影響', a and not b and c, (a, b, c))
print('全部通過' if ok else '★ 有錯')

