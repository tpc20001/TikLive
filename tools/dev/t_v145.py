# V1.6.50 🔋 AI 省電比較：真的 AI、五種做法、對答案、換掉平常用的
exec(open('/home/claude/hx2/load.py').read())
import json, tempfile, time, types, os, threading, shutil, numpy as np
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:1200], flush=True)
SM = app._side_module; B = SM('ailab'); H2 = SM('hlp2'); C = SM('sched'); T = Path(tempfile.mkdtemp()); app.__dict__['PACKAGE_ROOT'] = T; (T / '_DB_SSD').mkdir()
def mk(role):
    M = object.__new__(app.MainWindow); M._wd_log = lambda *a: LG.append(a[0]); M._hlp_role = lambda: role; M.sysmon = types.SimpleNamespace(data={}); return M
LG = []; M = mk(False); W = mk(True); M.streamer_names = {}
C.resp = lambda w: {}; C.job_hold = lambda w, x, drop=True: ''; C.over = lambda *a: 0; C.box = lambda *a: None; C.ruled = lambda *a: False
class TN:
    def __init__(s, w, x, lk): s.lk = lk
    def __enter__(s): s.lk.acquire()
    def __exit__(s, *a): s.lk.release()
C.turn = TN; app.__dict__['_nvml_rows'] = lambda: [['RTX 3060', '80', '60', '150.0']]; C._vram = lambda w: [6.0, 12]
sh = T / 'run.sh'; sh.write_text('#!/bin/sh\nshift\nexec python3 "$@"\n'); sh.chmod(0o755); W._ai_exe = lambda: Path('/tmp/f16/h/tlm_ai'); W._ai_fast_exe = lambda: (str(sh), '/home/claude/tiklive/app/aicore.py'); W._hlp_comfy_q = lambda: 0; W._hlp_joblog = lambda x: None; J_ = T / 'j'; J_.mkdir(); W._hlp_jdir = lambda: J_; W._hlp_nm = lambda: '3060'
x = {'ab': B.ways([o for o, _ in B.WAYS] + ['rm -rf', 'f16,x']), 'cut': [4, 20], 'st': 'wait'}; f = J_ / 'aa.yt.mp4'; shutil.copy('/tmp/abv/src.mp4', f); chk('亂填的做法不收', len(x['ab']) == 5); t = time.time(); B.h_run(W, x, f, 'ffmpeg'); A = x['ai_res']['ab']; print('  花', round(time.time() - t), '秒', [(a['o'], a.get('sec'), a.get('w'), a.get('er')) for a in A])
chk('五種都跑得起來、真的用到那一種', all(a['ok'] for a in A), [a.get('er') for a in A]); chk('只看剪的那一段', all(18 <= a['dur'] <= 23 for a in A), [a['dur'] for a in A]); chk('瓦數、顯存有量到', all(a['w'] == 150 and a['vr'] == 6.0 for a in A if a['sec'] > 4), A[0]['w'])
R = [a['res'] for a in A]; g = lambda r, k: [v for w in r['dn'] for v in w[k]]
chk('看到的人數一樣', all(r['kf']['np'] == R[0]['kf']['np'] and g(r, 'np') == g(R[0], 'np') for r in R))
chk('模型檔做好放著、下次不用再做', sorted(p.name for p in Path('/tmp/f16/h/models/opt').iterdir()) == ['clip.f16.v1.onnx', 'person.f16.v1.onnx', 'person.nw.f16.v1.onnx', 'person.nw.v1.onnx', 'pose.f16.v1.onnx'], os.listdir('/tmp/f16/h/models/opt'))
# 平常用哪一種
SEEN = []; P0 = app.subprocess.Popen
class PP(P0):
    def __init__(s, *a, **k): SEEN.append((k.get('env') or {}).get('TLM_AI_OPT')); super().__init__(*a, **k)
app.subprocess.Popen = PP; SM('mw_hlp') if 0 else None
chk('幫手沒按過：用全部', B.opt(W) == B.BEST); chk('不認得的不收', not H2.yt_start(W, {'opt': 'x;y'})['ok']); chk('按了：這台記住', H2.yt_start(W, {'opt': 'f16,nw'}).get('opt_set') and B.opt(W) == 'f16,nw'); W._hlp_ai_scan({}, str(f), 'ffmpeg', win='', auto=True, thumbs='', dur=30); chk('下一支就用它', SEEN and SEEN[0] == 'f16,nw', SEEN); app.subprocess.Popen = P0
# 對答案
chk('比片段', B.diff([[0, 20], [50, 70], [100, 120]], [[2, 22], [104, 118], [200, 210]]) == (2, 1, 1), B.diff([[0, 20], [50, 70], [100, 120]], [[2, 22], [104, 118], [200, 210]]))
B.segs = lambda w, r, sid: [[0, 10, .8]] if r.get('hit', 1) else []; M._jh_load = lambda k, d: {i: v for i, v in enumerate(IT)}; IT = [{'k': 'dance', 'sid': 10 + i, 'u': f'u{i}', 't': 1000 + i, 'd': 20, 'fb': 1 if i < 6 else -1 if i < 10 else 0, 'ai': {'p': .9}} for i in range(14)] + [{'k': 'dance', 'sid': 10, 'u': 'u0', 't': 5, 'd': 20, 'fb': 1}]
M._yt_linkmap = lambda: {10 + i: [(0, f'https://youtu.be/{chr(65 + i) * 11}', 0)] for i in range(14)}; M._yt_blk = lambda: {'v': {'F' * 11: {}}}
P = B.pick(M); chk('挑影片：四支讚、兩支不是，被版權擋的不挑、一位一支', [p['k'] for p in P] == ['👍'] * 4 + ['👎'] * 2 and len({p['u'] for p in P}) == 6 and 'F' * 11 not in [p['v'] for p in P] and P[0]['s'] > 500 and P[0]['a'] > 400, P)
CALL = []; far = {'ver': 1}
class HH:
    def __init__(s, m): s.m = m; s._hlp_s = {}
    def _hlp_ping(s): return {'ai': {'ok': 1}}
    def _hlp_http(s, p, data=None, timeout=0): CALL.append((s.m, data)); return {'ok': True, 'id': 'q', **({'opt_set': 1} if 'opt' in data else {})}
    def _hlp_ai_wait(s, j, lim): return {'ab': [{'o': o, 'ok': int(o != 'nw'), 'er': 'x', 'sec': 100 / (1 + i), 'dur': 900, 'w': 170 - 10 * i, 'vr': 6 - i, 'rp': 2, 'sp': .02, 'st': {}, 'res': {'hit': int(o != 'f16,nw,half')}} for i, (o, _) in enumerate(B.WAYS)]} if far['ver'] else {'kf': {}}
HX = {m: HH(m) for m in ('3060', '4080')}; B.H = lambda w, m: HX[m]; H2.on = lambda w: True
far['ver'] = 0; B.S(M)['t0'] = 0; B.tick(M); time.sleep(.3); B.tick(M); time.sleep(.5); chk('自己開始一次', B.load(M)['st'] == 'run' and len(B.load(M)['P']) == 6, B.load(M)['st']); B.tick(M); time.sleep(.6); chk('幫手還沒更新：等，不當失敗', '更新' in B.S(M)['why'].get('3060', '') and not B.load(M)['R'], B.S(M)['why'])
far['ver'] = 1; HX['4080']._hlp_s['yt_off'] = time.time() + 600; B.tick(M)
for _ in range(100):
    if not B.S(M)['run']: break
    time.sleep(.05)
chk('4080 被 YouTube 擋：等；3060 照跑', '休息到' in B.S(M)['why']['4080'] and sum(k.startswith('3060|') for k in B.load(M)['R']) == 30, B.S(M)['why']); HX['4080']._hlp_s.clear(); B.tick(M)
for _ in range(100):
    if B.load(M)['st'] == 'done': break
    time.sleep(.05)
j = B.info(M); t = {z['o']: z for z in j['m'][0]['T']}; chk('兩台都跑完', j['st'] == 'done' and j['m'][1]['done'] == 30 and any('跑完' in l for l in LG), j['st']); chk('表：快幾倍、用電、漏幾段', t['f16']['x'] == 2.0 and t['f16']['miss'] == 0 and t['f16,nw,half']['miss'] == 6 and t['f16,nw,half']['up'] == 0 and t['f16']['un'] == 4 and t['f16']['wh'] < t['']['wh'] and t['nw']['n'] == 0, t)
chk('不成功的寫出來', j['m'][0]['err'] == 6); r = B.do(M, {'op': 'use', 'm': '3060', 'o': 'f16'}); chk('按「平常就用這個」', r['ok'] and B.info(M)['use'] == {'3060': 'f16'} and CALL[-1] == ('3060', {'opt': 'f16'}), (r, CALL[-1])); chk('亂填不行', not B.do(M, {'op': 'use', 'm': '3060', 'o': 'zz'})['ok'] and not B.do(M, {'op': 'x'})['ok'])
json.dump(B.info(M), open('/tmp/ab.json', 'w'), ensure_ascii=False); print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
