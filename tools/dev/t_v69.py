exec(open('/home/claude/hx2/load.py').read())
import json, os, base64, struct, time, types, tempfile, hashlib, random, math, subprocess
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘'), n, '' if c else str(g)[:500])
V = app._side_module('vecs'); V.shutil = types.SimpleNamespace(disk_usage=lambda p: types.SimpleNamespace(free=9e11)); T = Path(tempfile.mkdtemp()); app.PACKAGE_ROOT = T / 'pk'; (T / 'pk').mkdir(); V.GAP = 0.01
def mk(role):
    w = object.__new__(app.MainWindow); w._hlp_role = lambda: role; w.logs = []; w._jh_log = w.logs.append; w._jh_d = lambda: T / 'jh'; w._jh_why_not = lambda: ''; w.sysmon = types.SimpleNamespace(data={'cpu': 10}); w.streamer_names = {}; return w
M, H = mk(False), mk(True); (T / 'jh/ai').mkdir(parents=True)
random.seed(1)
def vec(ax=None):
    v = [random.gauss(0, 1) for _ in range(512)]; n = math.sqrt(sum(x * x for x in v)); v = [x / n * .9 for x in v]
    if ax is not None: v[ax] += 1.0
    n = math.sqrt(sum(x * x for x in v)); return struct.pack('<512e', *[x / n for x in v])
def ai(sid, nm, n, hot=(), yt=None, e10=True):
    R = {'dur': n * 10, 'kf': {'t': [1], 'np': [1], 'st': [1], 'h': [1]}}
    if e10: R['kf']['e10'] = {'k': list(range(n)), 'd': base64.b64encode(b''.join(vec(7 if i in hot else None) for i in range(n))).decode()}
    if yt is not None: R['yt'] = {'ra': yt, 'vid': 'x' * 11}
    p = T / f'jh/ai/{sid}.json'; A = json.loads(p.read_text()) if p.exists() else {'files': {}}; A['files'][nm] = R; p.write_text(json.dumps(A))
RG = {1: [(100.0, 1100.0, 'a.mp4', 0.0)]}; M._hist_ranges = lambda s: RG.get(s, [])
QI = [{'sid': 2, 'L0': 50.0, 'path': 'X:/b.mp4'}, {'sid': 3, 'L0': 30.0, 'path': 'X:/orig3.mp4'}]; M._yt_q = lambda: {'items': QI}
ai(1, 'a.mp4', 100, (20, 21, 22)); ai(2, 'b.mp4', 60, (10,)); ai(3, 'yt1', 90, (40, 41), yt=30.0); ai(4, 'c1.mp4', 30, (5,)); ai(4, 'c2.mp4', 30); ai(5, 'd.mp4', 10, e10=False)
for s in range(100, 560): ai(s, 'yt1', 20, yt=0.0)
ai(99, 'yt1', 20, (9,), yt=0.0); os.utime(T / 'jh/ai/99.json', (1, 1))
M._web_db = lambda q, a=(): [[i, 'u1', f'2026-{i:05d}'] for i in V._ids(M._jh_vec_dir()) if i != 4] if 'started_at FROM sessions' in q and not a else [['u1']] if 'username' in q else [[i, 1000.0, None] for i in a if i != 4]
M._others = lambda: {}
M._ui_call = types.SimpleNamespace(emit=lambda f: f())
# 3060：真的 numpy 執行環境
ex = T / 'sing'; ex.write_text('#!/bin/sh\nexec python3 -c "import sys,types;m=types.ModuleType(\'x\');exec(compile(open(sys.argv[2],\'rb\').read(),\'x\',\'exec\'),m.__dict__)" "$@"\n'); ex.chmod(0o755)
H._ai_fast_exe = lambda: (ex, None); q = [0.0] * 512; q[7] = 1.0; H._hlp_aitext = lambda t: {'ok': True, 'v': base64.b64encode(struct.pack('<512e', *q)).decode()}
sent = []
def http(p, data=None, raw=None, timeout=20): sent.append(p); return V.h_list(H) if p.endswith('list') else V.h_put(H, raw) if p.endswith('put') else V.h_query(H, data['q'], data['top'], data.get('lv'), data.get('q2'), data.get('sids')) if p.endswith('vecq') else H._hlp_aitext('')
M._hlp_http = http; M._hlp_base = lambda: 'x'; M._hlp_ping = lambda fresh=False: {'ok': True}; M._hlp_err_text = str
(T / 'jh/vec').mkdir(); (T / 'jh/vec/1.json').write_text(json.dumps({'t': [105 + 10 * i for i in range(100)], 'u': 'u1'})); (T / 'jh/vec/1.bin').write_bytes(b'0' * 102400)   # 以前的版本建的
S = V.st(M); S['run'] = True; V._work(M)
chk('以前欠的全部補齊；沒有畫面特徵的分開算', S['have'] == 465 and S['left'] == 0 and S['none'] == 1, S.get('err') or {k: S[k] for k in ('ai', 'have', 'left', 'none')})
J = lambda s: json.loads((T / f'jh/vec/{s}.json').read_text())
chk('以前建的那份重整理過（多了檔名）', J(1)['sp'][0][0] == 'a.mp4' and J(1)['t'][0] == 105.0, J(1)['t'][:2]); chk('原檔刪了：用上傳時記的開始時間', J(2)['t'][0] == 55.0 and 'ap' not in J(2)); chk('YouTube 的時間對、記得原檔名', J(3)['t'][0] == 35.0 and [x[0] for x in J(3)['sp']] == ['yt1', '=orig3.mp4'], J(3)['sp']); chk('時間找不到：照順序接、標約略', J(4).get('ap') == 1 and J(4)['t'][30] == 305.0)
chk('3060 都收到了', len(S['far']) == 465 and S['push'] == 0, (len(S.get('far') or {}), S.get('err'), S.get('far_why')))
n0 = sent.count('helper/vecput'); V._work(M); chk('沒有新的就不重傳', sent.count('helper/vecput') == n0); ai(600, 'yt1', 20, (3,), yt=0.0); V.build(M, 600); V._work(M); chk('新看完的下一輪就傳', '600' in S['far'] and sent.count('helper/vecput') == n0 + 1)
# 截圖
def pv(sid, nm, ts):
    d = app.PACKAGE_ROOT / '_EDIT_SSD/_thumbs' / f"{sid}_{hashlib.md5(nm.encode()).hexdigest()[:10]}_g360"; d.mkdir(parents=True)
    for t in ts: (d / f'{t}.jpg').write_bytes(b'\xff\xd8' + str(t).encode())
M._edit_roots = lambda: [app.PACKAGE_ROOT / '_EDIT_SSD']; pv(1, 'a.mp4', range(0, 1000, 15)); pv(3, 'orig3.mp4', range(0, 900, 30))
V.shots_put(M, 600, 'yt1', {'s': 30, 'd': [base64.b64encode(b'\xff\xd8pic%d' % i).decode() for i in range(7)]})
r = M._jh_vsearch('聖誕節', 120); chk('一次 400 場、還有下一批', S['more'] and S['upto'] == 400 and S['total'] > 400); r2 = M._jh_vsearch('聖誕節', 120, pg=1); chk('第二批不重複、是最後一批', not S['more'] and S['upto'] == S['total'] and not {x['sid'] for x in r} & {x['sid'] for x in r2}, S['upto']); r = r + r2; D = {x['sid']: x for x in r}
chk('超過 400 場也搜得到最舊的', 99 in D and {1, 2, 3, 600} <= set(D), sorted(D)); chk('沒有場次紀錄的不列（點了沒地方去）', 4 not in D); chk('段落時間對', abs(D[1]['a'] - 295) < 1 and abs(D[1]['b'] - 335) < 1, D[1]); chk('搜了幾場', S['searched'] == 466, S.get('searched'))
chk('每格 4 張、原檔刪了也有', [len(D[s]['sh']) for s in (1, 3, 600)] == [4, 4, 4], [D[s]['sh'] for s in (1, 3, 600)]); chk('沒圖的回空的', D[2]['sh'] == [])
chk('圖拿得到', all((V.shot(M, s, k) or b'').startswith(b'\xff\xd8') for s in (1, 3, 600) for k in D[s]['sh'])); chk('亂填的拿不到', V.shot(M, 1, '../../x') is None and V.shot(M, 1, 'p9.360.0') is None and V.shot(M, 600, 's1.99') is None)
R = M._jh_ai_put; ai_ = {'dur': 10, 'pv': {'s': 30, 'd': [base64.b64encode(b'\xff\xd8z').decode()]}, 'kf': {'e10': {'k': [0], 'd': base64.b64encode(vec(7)).decode()}}}; R(700, 'yt1', ai_, yt={'ra': 0.0}); A = json.loads((T / 'jh/ai/700.json').read_text())
chk('4080 看完一場：馬上建搜尋資料、小圖另外存', (T / 'jh/vec/700.bin').exists() and 'pv' not in A['files']['yt1'] and (T / 'jh/shots/700_1.bin').exists())
H2 = V.search; S['far'] = {}; r = M._jh_vsearch('聖誕節'); chk('3060 還沒收齊：照舊搜最近 400 場', len(r) > 0 and S['searched'] == 0)
r0 = M._jh_vsearch('聖誕節', 120); n1 = sent.count('helper/aitext'); C0 = S['sca']; rr = M._jh_vsearch('聖誕節', 600, lv=1); chk('換拉桿：分數不重算、不再問 3060', sent.count('helper/aitext') == n1 and len(C0) == 1 and len(rr) > len(r0), (len(rr), len(r0)))
import array as _a
sid_ = r0[0]['sid']; p_ = T / f'jh/vec/{sid_}.bin'; b_ = bytearray(p_.read_bytes()); t_ = json.loads((T / f'jh/vec/{sid_}.json').read_text())['t']; k_ = min(range(len(t_)), key=lambda i: abs(t_[i] - (r0[0]['a'] + 15)))
vv = list(struct.unpack_from('<512e', b_, k_ * 1024)); vv[300] = 3.0; struct.pack_into('<512e', b_, k_ * 1024, *vv); p_.write_bytes(b_)
q3 = [0.0] * 512; q3[300] = 1.0; oh = M._hlp_http; M._hlp_http = lambda p, data=None, **k: {'ok': True, 'v': base64.b64encode(struct.pack('<512e', *q3)).decode()} if p.endswith('aitext') and data['q'] == '紅衣' else oh(p, data=data, **k)
r3 = M._jh_vsearch('聖誕節', 120, q2='紅衣'); chk('3060 還沒收齊：第二層也能用、只剩有紅衣的那一段', [x['sid'] for x in r3] == [sid_] and S['oldh'] == 0, ([x['sid'] for x in r3], sid_))
print(V.line(M)); print('全部通過' if ok else '★'); os._exit(0)
