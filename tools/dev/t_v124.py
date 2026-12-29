# V1.6.33 一支裡接了好幾段（中途斷線）：AI 結果、搜尋、唱歌、YouTube 時間都要整支算；同一支只傳一次、只看一次；3060 收同一支兩次不會撞
exec(open('/home/claude/hx2/load.py').read())
import base64, json, struct, tempfile, time, types, threading, os, re
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:900], flush=True)
SM = app._side_module; V = SM('vecs'); C = SM('sched'); app._app_closing = lambda: False
# ① 換算
one = V.rmap([[10, 110, 'a.mp4', 0]])['a.mp4']
old = lambda ra, rb, off, ft: ra + ft - off if off - 1 <= ft <= off + (rb - ra) + 2 else None
chk('只有一段的：跟以前一模一樣', all(V.at(one, x / 4) == old(10, 110, 0, x / 4) for x in range(-20, 440)))
R3 = [[5, 105, 'a.mp4', 0], [165, 265, 'a.mp4', 100], [300, 400, 'a.mp4', 200], [500, 560, 'b.mp4', 0]]; M = V.rmap(R3)
chk('三段接成一支：每一段各自換算', [V.at(M['a.mp4'], x) for x in (0, 50, 99, 100, 150, 200, 299)] == [5, 55, 104, 165, 215, 300, 399] and V.at(M['b.mp4'], 10) == 510, [V.at(M['a.mp4'], x) for x in (0, 50, 99, 100, 150, 200, 299)])
chk('超出去的不算；前面幾段多出來的一點點貼在那一段的尾巴', V.at(M['a.mp4'], 310) is None and V.at(M['a.mp4'], -5) is None and V.at(V.rmap([[0, 50, 'x', 0], [90, 100, 'x', 60]])['x'], 57) == 50)
chk('時間一定往前走', (lambda L: all(b >= a for a, b in zip(L, L[1:])))([V.at(M['a.mp4'], x / 2) for x in range(0, 600)]))
# ② 真的程式：AI 時間軸、聽唱歌
T = Path(tempfile.mkdtemp()); W = object.__new__(app.MainWindow); LG = []; W._jh_log = LG.append; W._wd_log = LG.append; W._jh_d = lambda: T / 'jh'; (T / 'jh' / 'ai').mkdir(parents=True)
KT = list(range(0, 300, 2)); N = len(KT); e10 = [struct.pack('<512e', *([1.0 if j == i % 512 else 0.0 for j in range(512)])) for i in range(30)]
AI = {'dur': 300, 'kf': {'t': KT, 'np': [1] * N, 'st': [1] * N, 'h': [.5] * N, 'clip': {'dance': [.9] * N}, 'e10': {'k': list(range(30)), 'd': base64.b64encode(b''.join(e10)).decode()}},
      'dn': [{'a': 20, 'b': 40, 't': [20 + i / 4 for i in range(80)], 'mv': [.1] * 80, 'st': [1] * 80, 'np': [1] * 80, 'ml': [], 'mt': []}, {'a': 220, 'b': 240, 't': [220 + i / 4 for i in range(80)], 'mv': [.1] * 80, 'st': [1] * 80, 'np': [1] * 80, 'ml': [], 'mt': []}],
      'au': {'rms': [1] * 300, 'bt': [1] * 300, 'mu': [1] * 300}, 'aw': [[20, 40], [220, 240]], 'sg': {'p': [[t, .9, .1, .9] for t in range(0, 300, 5)]}, 'mo': [[30, .2], [230, .3]]}
A = {'v': 1, 'files': {'a.mp4': AI}}; W._hist_ranges = lambda s: R3; W._jh_ai_load = lambda s: A
TL = W._jh_ai_tl(7); t = [r[0] for r in TL['kf']]
chk('AI 看到的每一格都在（以前只剩最後一段）', len(t) == N and min(t) == 5 and max(t) == 398 and any(165 <= x <= 265 for x in t), (len(t), t[:3], t[-3:]))
chk('跳舞的段落：前面那一段也找得到', [(a, b) for a, b, _ in TL['aw']] == [(25, 45), (320, 340)] and any(25 <= r[0] <= 45 for r in TL['dn']) and len(TL['dn']) == 160, TL['aw'])
chk('每秒的聲音、每 10 秒的畫面也都在', len(TL['au']) == 300 and len(TL['e10']) == 30, (len(TL['au']), len(TL['e10'])))
P = W._jh_sing_ai(7); chk('聽唱歌：三段都有', len(P) == 60 and P[0][0] == 5 and P[-1][0] == 395 and W._sing_mo[7] == [(35.0, .2), (330.0, .3)], (len(P), P[0], P[-1], W._sing_mo))
W._hist_ranges = lambda s: [[10, 310, 'a.mp4', 0]]; T1 = W._jh_ai_tl(7); chk('只有一段的：結果跟以前一樣', len(T1['kf']) == N and T1['kf'][0][0] == 10 and T1['aw'] == [(30, 50, 'a.mp4'), (230, 250, 'a.mp4')], T1['aw']); W._hist_ranges = lambda s: R3
# ③ 搜尋的索引
W._jh_vec_dir = lambda: T / 'vec'; W._web_db = lambda q, a=(): [['amy']]; W._yt_q = lambda: YQ; YQ = {'items': []}; W._jh_ai_p = lambda s: T / 'jh' / 'ai' / f'{s}.json'; n = V.build(W, 7); J = json.loads((T / 'vec' / '7.json').read_text())
chk('搜尋索引：整支都有', n == 30 and J['t'][0] == 10 and J['t'][-1] == 395 and len(J['sp']) == 3 and J['mr'] == 1, (n, J['t'], J['sp'])); chk('每一格的向量沒有搞混', (T / 'vec' / '7.bin').read_bytes() == b''.join(e10))
D7 = T / 'th' / '7_x'; D7.mkdir(parents=True)
for s in range(0, 300, 15): (D7 / f'{s}.jpg').write_bytes(b'%d' % s)
V._dirs = lambda w, sid, nm: [(240, D7)] if nm == 'a.mp4' else []; CC = {}; k = V.frames(W, 7, 165, 265, CC); chk('找截圖：第二段拿到第二段的圖', [int(x.split('.')[2]) for x in k] and all(100 <= int(x.split('.')[2]) < 200 for x in k), k); chk('圖打得開', V.shot(W, 7, k[0]) == k[0].split('.')[2].encode(), k[0]); k = V.frames(W, 7, 5, 105, CC); chk('第一段也拿得到圖（以前沒有）', len(k) == 4 and all(int(x.split('.')[2]) < 100 for x in k), k)
# ④ 以前建的那些：自己找出來重整理
def idx(i, sp, **k): (T / 'vec' / f'{i}.json').write_text(json.dumps(dict({'t': [1], 'g': '1', 'sp': sp}, **k))); (T / 'vec' / f'{i}.bin').write_bytes(b'0' * 1024); (T / 'jh' / 'ai' / f'{i}.json').write_text('{}')
idx(11, [['a.mp4', 300, 400, 200]]); idx(12, [['a.mp4', 0, 100, 0]]); idx(13, [['a.mp4', 300, 400, 200]], mr=1); (T / 'jh' / 'ai' / '7.json').write_text('{}'); (T / 'jh' / 'ai' / '14.json').write_text('{}'); (T / 'vec' / '_none.txt').write_text('[14]'); (T / 'vec' / '_v2.txt').write_text('1'); V.st(W)['old'] = set()
L, N_ = V.todo(W); chk('只重整理「只有最後一段」的和以前說沒畫面的', L == [14, 11] and N_ == [], (L, N_)); V.st(W)['old'].clear(); [x.unlink() for x in (T / 'vec').glob('11.*')]; idx(11, [['a.mp4', 5, 105, 0]], mr=1); (T / 'jh' / 'ai' / '14.json').unlink(); V.todo(W); W.__dict__['_vecs_st'].pop('v3'); chk('做完就記下來，不會每次重來', V.todo(W)[0] == [] and (T / 'vec' / '_v3.txt').exists(), V.todo(W))
# ⑤ 精華：同一支只傳一次、只看一次
fs = {'a.mp4': T / 'a.mp4', 'b.mp4': T / 'b.mp4'}; [p.write_bytes(b'x') for p in fs.values()]; W._vb_index = lambda f=False: {7: list(fs.values())}; W._experiment_ffmpeg = lambda: 'ffmpeg'; W._jh_why_not = lambda: ''; SEEN = []; W._hlp_cfg = lambda: {}; JS_ = {}; W._jh_S = lambda: JS_; W._jh_pose = lambda B, S: None; W.__dict__['_slab'] = {}
SC = lambda nm: [(float(x),) + tuple(1.0 for _ in range(8)) + (.1, .2, b'z') for x in range(0, 300 if nm == 'a.mp4' else 60, 2)]
W._jh_scan_file = lambda ff, p, r=0, helper=None: SEEN.append(Path(p).name) or SC(Path(p).name); F = W._jh_feat(7, 'amy', 40); chk('1060 自己看：接了三段的那一支只看一次', SEEN == ['a.mp4', 'b.mp4'] and F['t'][0] == 5 and max(F['t']) >= 556 and len([x for x in F['t'] if 165 <= x <= 265]) >= 49, (SEEN, len(F['t'])))
(T / 'jh' / 'feat' / '7.json').unlink(); SEND = []; W._hlp_remote_jh = lambda ps, sid, u: SEND.append([Path(str(p)).name for p in ps]) or {nm: SC(nm) for nm in fs}; F2 = W._jh_feat(7, 'amy', 40, remote=True); chk('請 3060 看：一支只送一次，結果跟自己看一樣', SEND == [['a.mp4', 'b.mp4']] and F2['t'] == F['t'] and F2['b'] == F['b'], SEND)
# ⑥ 後來補找前面幾段
CF = {'aiv': 3}; DN = {'7': {'st': 'done', 'g': 'E', 'u': 'amy', 'ai_cut': 9e9, 'n': 1}, '12': {'st': 'done', 'g': 'AD', 'u': 'amy', 'ai_cut': 9e9, 'n': 1}, '13': {'st': 'done', 'g': 'E', 'u': 'amy', 'ai_cut': 9e9}}; W._jh_cfg = lambda: CF; W._jh_load = lambda k, d=None: DN if k == 'done' else {}; W._jh_save = lambda k: None; W._jh_grades = lambda: {'amy': 'E'}
def rf(sid): return (0, [{'path': Path('a.mp4'), 'kind': 'video'}], [{'f': 0, 'start': a, 'end': b, 'off': o} for a, b, _n, o in (R3[:3] if sid in (7, 13) else R3[:1])])
W._web_replay_files = rf; W._jh_feat_ready = lambda s: s == 7; W._web_db = lambda q, a=(): [[1000.0, '2026-12-27T01:00:00', '2026-12-27T05:00:00']]; CUT = []; W._jh_do_dance = lambda sid, u, t0, te: CUT.append(sid) or ('done', 3); W._jh_ai_apply = lambda *a, **k: None; S_ = {'lk': threading.RLock()}
W._jh_ai_recut(S_, time.time() + 60); chk('接起來的那一場補找一次（別的不動）', CUT == [7] and CF['aiv'] == 4 and 'rc' not in DN['7'] and DN['7']['n'] == 3 and any('1 場' in x for x in LG), (CUT, DN, LG[-2:])); W._jh_ai_recut(S_, time.time() + 60); chk('只補一次', CUT == [7], CUT)
# ⑦ 3060：同一支送兩次
H = object.__new__(app.MainWindow); H._hlp_jdir = lambda: T / 'jobs'; H._wd_log = LG.append; H._experiment_ffmpeg = lambda: 'ffmpeg'; H._hlp_nm = lambda: '3060'; RUN = []; H._hlp_run_jh = lambda jid, p, ff: RUN.append((jid, Path(p).name)); H._ai_exe = lambda: 'x'; H._hlp_run_ai = lambda jid, p, ff, url=False: RUN.append((jid, Path(p).name)); jid = 'ab' * 8; B = b'q' * 1000; app.shutil.disk_usage = lambda p: types.SimpleNamespace(free=1e13, total=2e13)
r = H._hlp_up(jid, 0, 1000, B); s1 = H._hlp_start(jid, 1000, 'jh', 'x', {}); time.sleep(.1); chk('第一次：收好、開始', r['got'] == 1000 and s1['ok'] and RUN == [(jid, jid + '.mp4')] and (T / 'jobs' / f'{jid}.mp4').exists(), (r, s1, RUN))
r = H._hlp_up(jid, 0, 1000, B); s2 = H._hlp_start(jid, 1000, 'jh', 'x', {}); time.sleep(.1); chk('還在做的時候又送一次：不用再傳、不重做、不報錯', r['got'] == 1000 and r.get('same') and s2['ok'] and len(RUN) == 1 and not (T / 'jobs' / f'{jid}.part').exists(), (r, s2, RUN))
x = H._hlp_j[jid]; x.update(st='done', res=[[1, 2]], ai_res={'a': 1}, tsp={}); s3 = H._hlp_start(jid, 1000, 'jh', 'x', {}); g = H._hlp_stat(jid); chk('看好了還沒拿：接著就拿得到結果', s3['ok'] and g['st'] == 'done' and g['res'] == [[1, 2]] and len(RUN) == 1, (s3, g)); r = H._hlp_up(jid, 0, 1000, B); chk('拿走以後再送：當新的重新做', not r.get('same') and H._hlp_start(jid, 1000, 'jh', 'x', {})['ok'], r); time.sleep(.1); chk('（真的重做）', len(RUN) == 2)
H._hlp_j[jid].update(st='run', cancel=True); H._hlp_up(jid, 0, 1000, B); H._hlp_start(jid, 1000, 'jh', 'x', {}); time.sleep(.1); chk('上一次剛取消、還在收尾：用別的名字，不會被它刪掉', RUN[-1] == (jid, jid + '.1.mp4') and (T / 'jobs' / f'{jid}.1.mp4').exists(), RUN)
rp = os.replace; HIT = [0]
def bad(a, b):
    if str(b).endswith(jid + '.mp4') and HIT[0] < 1: HIT[0] += 1; raise PermissionError(13, '存取被拒')
    return rp(a, b)
H._hlp_j.clear(); H._hlp_up(jid, 0, 1000, B); os.replace = bad; t0 = time.time(); s4 = H._hlp_start(jid, 1000, 'jh', 'x', {}); os.replace = rp; chk('防毒剛好在掃：等一下就好，不用整支重傳', s4['ok'] and HIT[0] == 1 and time.time() - t0 < 3, (s4, HIT)); chk('傳一半的不算同一支（照樣要傳完）', not H._hlp_start('cd' * 8, 1000, 'jh', 'x', {})['ok'])
# ⑧ 沒有人在等的那幾件：放掉
C.resp = lambda w: {}; now = time.time(); H.__dict__['_hlp_ask'] = now; P1 = {'kind': 'pre', 'st': 'wait', 'ask': now - 1500}; P2 = {'kind': 'pre', 'st': 'wait', 'ask': now - 60}; P3 = {'kind': 'jh', 'st': 'run', 'ask': now - 1500}; P4 = {'kind': 'pre', 'st': 'wait'}; P5 = {'kind': 'oldget', 'st': 'run', 'ask': 0}
chk('25 分鐘沒人問的「先看好」：放掉；有人問的、別種的不動', [C.lost(H, z) for z in (P1, P2, P3, P4, P5)] == [True, False, False, False, False] and P1['cancel'] and '沒有在等' in P1['why'] and 'ask' in P4)
H.__dict__['_hlp_ask'] = now - 300; P6 = {'kind': 'pre', 'st': 'run', 'ask': now - 1500}; chk('1060 整台沒連上（重開中）：不放', not C.lost(H, P6)); H.__dict__['_hlp_ask'] = time.time(); lk = threading.Lock(); z = {'kind': 'pre', 'st': 'wait', 'ask': now - 1500}
with C.turn(H, z, lk): got = z.get('cancel'), lk.locked()
chk('正在排隊的：馬上離開、不佔位子', got == (True, False), got); y = {'kind': 'pre', 'st': 'wait', 'yfree': time.time() + 100}; H._hlp_j['v'] = {'kind': 'jh', 'st': 'wait', 'lkq': 1}; C.job_fn = lambda w, x: [{'go': True, 'rank': 1 if x.get('kind') == 'jh' else 5}]; chk('讓了 45 分鐘以後真的輪得到', C.job_turn(H, y) and not C.job_turn(H, dict(y, yfree=0)))
# ⑨ YouTube 對時間
W._yt_lm = {'t': 0, 'm': {}}; W._yt_q = lambda: YQ; URL = 'https://youtu.be/aaaaaaaaaaa'; YQ['items'] = [{'sid': 7, 'name': 'a.mp4', 'path': 'x/a.mp4', 'L0': 100.0, 'url': URL, 'k': 1, 'vid': 'aaaaaaaaaaa', 'state': 'ready'}, {'sid': 8, 'name': 'c.mp4', 'path': 'x/c.mp4', 'L0': 3.0, 'url': 'https://youtu.be/bbbbbbbbbbb', 'k': 1, 'state': 'ready'}]; SAVE = []; LK_ = threading.RLock(); W._yt_state = lambda: {'lock': LK_}; W._yt_save = lambda n, d: SAVE.append(n); SM('ytcut').adj = lambda w, u, t: t
W._hist_ranges = lambda s: R3 if s == 7 else [[3, 100, 'c.mp4', 0]]; W._web_replay_files = lambda s: rf(7 if s == 7 else 1); b4 = W._yt_at(7, 25); V.rgfill(W); chk('已經傳上去的：補記每一段的時間', YQ['items'][0].get('rg') == [[5.0, 105.0, 0.0], [165.0, 265.0, 100.0], [300.0, 400.0, 200.0]] and 'rg' not in YQ['items'][1] and SAVE == ['yt_queue.json'], (YQ, SAVE)); V.rgfill(W); chk('只補一次', len(SAVE) == 1)
chk('跳到 YouTube 的某一刻：三段都準（以前第一段會跳錯）', [W._yt_at(7, x).split('?t=')[-1] for x in (25, 185, 320)] == ['20', '120', '220'] and '?t=' not in b4 and W._yt_at(8, 13).endswith('?t=10'), ([W._yt_at(7, x) for x in (25, 185, 320)], b4)); chk('兩段中間（斷線那段）：貼到前一段的尾巴', W._yt_at(7, 140).endswith('?t=100'), W._yt_at(7, 140))
A['files'] = {'yt0': dict(AI, yt={'ra': 100.0, 'vid': 'aaaaaaaaaaa'})}; SP = V.spans(W, 7, A['files']); chk('從 YouTube 看的：時間也照那幾段算', len(SP['yt0'][0]) == 3 and SP['=a.mp4'][0] == SP['yt0'][0], SP)
# ⑩ 新排上傳的
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
