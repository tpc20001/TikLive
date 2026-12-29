# V1.6.42 一台兩張顯示卡：電腦名字、讀驅動、分工、壞卡、調度
exec(open('/home/claude/hx2/load.py').read())
import json, tempfile, time, types, threading, os, shutil, socket, sys
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:900], flush=True)
SM = app._side_module; C = SM('sched'); P = SM('gpus'); T = Path(tempfile.mkdtemp()); app.__dict__['PACKAGE_ROOT'] = T
def mk(gp, nv, hn):
    W = object.__new__(app.MainWindow); W._wd_log = LG.append; W.sysmon = types.SimpleNamespace(data={'gpus': [{'name': 'NVIDIA GeForce ' + g, 'vendor': 0x10DE, 'use': u} for g, u in gp]}); app.__dict__['_nvml_rows'] = lambda: nv and [['NVIDIA GeForce ' + g, '1', '1', '1'] for g in nv]; socket.gethostname = lambda: hn; W._hlp_role = lambda: True; return W
LG = []; A2 = [('GTX 1080', 0.0), ('RTX 3060', 100.0)]
W = mk(A2, None, 'x'); W.__dict__['_hlp_nm_v'] = '1080'; chk('驅動讀不到、1080 排前面、舊的記成 1080：還是 3060', W._hlp_nm() == '3060' and C.me(W) == '3060', W._hlp_nm())
chk('只看得到 1080：電腦名稱認得就是 3060', mk(A2[:1], None, 'The_Tower_3060')._hlp_nm() == '3060'); W = mk(A2[:1], None, 'x'); a = W._hlp_nm(); W.sysmon.data['gpus'] = [{'name': 'RTX 3060'}]; chk('不認得的不記住，下次再認', a == '1080' and W._hlp_nm() == '3060', a)
chk('4080、1060 照舊', mk([('RTX 4080 Laptop GPU', 1)], ['RTX 4080 Laptop GPU'], 'x')._hlp_nm() == '4080' and mk([('GTX 1060', 1)], ['GTX 1060'], 'x')._hlp_nm() == '1060')
# 分工
W = mk(A2, ['RTX 3060'], 'x'); P._enum = lambda: [{'i': 0, 'name': 'GTX 1080', 'nm': '1080'}, {'i': 2, 'name': 'RTX 3060', 'nm': '3060'}]
a = P.take(W, '3060'); chk('先用原本那張', a['nm'] == '3060' and a['i'] == 2); chk('有一張空著：看空的那張忙不忙', P.room(W) and P.load(W, {'gpu': 99}) == 0.0); b = P.take(W, '3060'); chk('第二支給另一張', b['nm'] == '1080' and not P.room(W) and P.load(W, {'gpu': 99}) == 99); P.give(W, a, True); P.give(W, b, True)
W1 = mk([('RTX 3060', 5)], ['RTX 3060'], 'x'); E0 = P._enum; P._enum = lambda: [{'i': 0, 'name': 'RTX 3060', 'nm': '3060'}]; chk('一張卡：全部照原本的', P.take(W1, '3060') is None and not P.room(W1) and P.load(W1, {'gpu': 33}) == 33 and P.rep(W1, {}) is None); P._enum = E0
# 真的跑（假的執行檔）
app.__dict__['_app_closing'] = lambda: False; app.__dict__['_no_window_kwargs'] = lambda **k: {}; oj, oo = C.job_hold, C.over; C.over = lambda *a: 0; C.job_hold = lambda *a, **k: ''; C.box = lambda *a: None
exd = T / 'tools' / 'sing' / 'tlm_sing'; exd.mkdir(parents=True); f0 = exd / 'tlm_sing'; W._hlp_jdir = lambda: T; ai = T / 'tlm_ai'; W._ai_exe = lambda: ai; W._ai_pub = lambda: {'ver': '1.0.6'}
ai.write_text('#!/bin/sh\nexit 9\n'); ai.chmod(0o755)
def fast(bad):
    f0.write_text('#!/bin/sh\npython3 - <<E\nimport os,json,time\nd=os.environ.get("TLM_AI_DEV"); time.sleep(1.5)\nif d in %r: os._exit(5)\na=json.loads(os.environ["TLM_AI_ARGS"]); json.dump({"ok":1,"fast":1,"secs":2,"dev":d},open(a[a.index("--out")+1],"w"))\nE\nexit $?\n#%s' % (bad, 'x' * int(time.time() * 10 % 997))); f0.chmod(0o755)
fast([]); R = []; X = [{'step': ''}, {'step': ''}]; t0 = time.time(); L = [threading.Thread(target=lambda x=x: R.append(W._hlp_ai_scan(x, 's', 'ffmpeg', None, False, None, 60))) for x in X]; [t.start() or time.sleep(.2) for t in L]; [t.join() for t in L]
chk('兩支同時：各用一張', sorted(r['dev'] for r in R) == ['0', '2'] and sorted(x['gc'] for x in X) == ['1080', '3060'] and time.time() - t0 < 5, R); chk('用完還回去', not any(P.st(W)['n'].values()), P.st(W)['n'])
fast(['0']); a = P.take(W, '3060'); x = {'step': ''}; r = W._hlp_ai_scan(x, 's', 'ffmpeg', None, False, None, 60); P.give(W, a); chk('1080 跑不起來：同一支換 3060 做完、之後先不用 1080', r and r['dev'] == '2' and [c['nm'] for c in P.good(W)] == ['3060'] and int(W.__dict__.get('_ai_fast_bad') or 0) == 0 and not any(P.st(W)['n'].values()), (r, P.st(W), LG)); chk('就只剩一張：不會硬開第二條', not P.room(W)); chk('LOG 看得到', '1080（卡號 0' in P.text(W) and '先不用' in P.text(W), P.text(W)); P.st(W)['bad'].clear()
fast(['0', '2']); LG.clear(); W._hlp_ai_scan({'step': ''}, 's', 'ffmpeg', None, False, None, 60); chk('兩張都不行＝影片的問題：不怪卡', len(P.good(W)) == 2 and not any(P.st(W)['n'].values()), P.st(W))
# 排隊的第二條線
W._hlp_usage = lambda: {'cpu': 5, 'gpu': 90}; W._hlp_cap = lambda: 80; C.job_fn = lambda w, x: []; lk = W.__dict__['_hlp_jl'] = threading.Lock(); lk.acquire(); g = P.take(W, '3060'); x = {'kind': 'ai', 'st': 'wait'}
with C.turn(W, x, lk): got = x.get('lane2'), W.__dict__['_hlp_jl2'].locked()
chk('第一條在忙、另一張空著：馬上開始', got == (1, True) and not W.__dict__['_hlp_jl2'].locked() and lk.locked(), got)
W._hlp_usage = lambda: {'cpu': 70, 'gpu': 0}; x = {'kind': 'ai', 'st': 'wait'}; t = threading.Timer(1.3, lambda: x.update(cancel=1)); t.start()
with C.turn(W, x, lk): pass
chk('CPU 已經很忙：不硬開', not x.get('lane2')); P.give(W, g, True)
C.over = oo; C.resp = lambda w: {'reserve_now': 20, 'cpu_share': 50}; C.central_on = lambda w: False; C.paused = lambda w: False; C.cap = lambda w: None; C.tree = lambda w, p: {p}; C.job_fn = lambda w, x: [{'share': 20}]; W._hlp_over = lambda: 7; W._hlp_gpu_mine = lambda p: 90; W._hlp_usage = lambda: {'cpu': 5, 'cpu_all': 50, 'gpu_all': 100}
chk('SortCut 把 3060 用滿：1080 上的不用停；3060 上的要讓', C.over(W, {'gc': '1080'}, 5) == 0 and C.over(W, {'gc': '3060'}, 5) > 0)
# aicore：指定卡、不偷用 CPU
import types as ty
class S0:
    def __init__(s, p, so, providers): CALL.append(providers); s.p = ['CPUExecutionProvider'] if FB[0] else ['DmlExecutionProvider']
    def get_providers(s): return s.p
CALL = []; FB = [0]; ot = sys.modules.get('onnxruntime'); sys.modules['onnxruntime'] = ty.SimpleNamespace(InferenceSession=S0, SessionOptions=lambda: ty.SimpleNamespace(), get_available_providers=lambda: ['DmlExecutionProvider', 'CPUExecutionProvider'])
(T / 'models').mkdir(); (T / 'models' / 'person.onnx').write_text('x'); os.environ['TLM_AI_DEV'] = '2'; AC = SM('aicore'); AC.MD = str(T / 'models')
try: AC.Models(only=('person.onnx',))
except Exception as e: pass
chk('AI 真的用指定的那張', CALL and CALL[0][0] == ('DmlExecutionProvider', {'device_id': 2}), CALL); FB[0] = 1; CALL.clear()
try: AC.Models(only=('person.onnx',)); z = ''
except Exception as e: z = str(e)
chk('那張不行：講出來，不偷偷用 CPU', '跑不起來' in z and len(CALL) == 1, (z, CALL)); os.environ.pop('TLM_AI_DEV')
# 調度
G2 = [{'n': '3060', 'use': 90, 'vram': [4, 12], 'ai': 1}, {'n': '1080', 'use': 30, 'vram': None, 'bad': 1}, {'n': '<b>'}]; chk('回報：洗乾淨', P.clean(G2) == [{'n': '3060', 'use': 90.0, 'vram': [4.0, 12.0], 'ai': 1, 'bad': 0, 'lab': 0, 'jobs': []}, {'n': '1080', 'use': 30.0, 'vram': None, 'ai': 0, 'bad': 1, 'lab': 0, 'jobs': []}] and P.clean([{'n': '3060'}]) is None and P.clean('x') is None)
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
