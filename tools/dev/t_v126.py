# V1.6.34 4080：自己頻道上的舊場次不會一直排不到；排隊的時間不算「看太久」；片段沒成功不會一次就放棄
exec(open('/home/claude/hx2/load.py').read())
import json, tempfile, time, types, threading, os
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:900], flush=True)
SM = app._side_module; C = SM('sched'); V = SM('vecs'); app._app_closing = lambda: False; H = object.__new__(app.MainWindow); RK = {'aiurl': 5, 'pre': 3, 'jh': 1}; FO = set()
C.resp = lambda w: {}; C.job_fn = lambda w, x: [{'go': not x.get('stop'), 'rank': RK[x['kind']], 'mode': 'force' if x['kind'] in FO else 'normal'}]; now = time.time(); J = H.__dict__['_hlp_j'] = {}
def q(k, m, **o): return dict({'kind': k, 'st': 'wait', 'lkq': 1, 'qt': now - m * 60}, **o)
a, b = q('aiurl', 5), q('pre', 1); J.update(a=a, b=b); chk('等不久：照排的先後（舊帳號先）', not C.job_turn(H, a) and C.job_turn(H, b)); a['qt'] = now - 25 * 60; chk('等超過 20 分鐘：等比較久的先', C.job_turn(H, a) and not C.job_turn(H, b)); b['qt'] = now - 40 * 60; chk('另一支等更久：換它先', not C.job_turn(H, a) and C.job_turn(H, b)); b['qt'] = now - 60
J['c'] = q('jh', 1); chk('新下播的永遠在它們前面', not C.job_turn(H, a) and not C.job_turn(H, b) and C.job_turn(H, J['c'])); J.pop('c'); FO.add('pre'); chk('使用者按了強制繼續：照他的', not C.job_turn(H, a) and C.job_turn(H, b)); FO.clear(); a['stop'] = 1; chk('被叫停的那一種不會擋住別人', C.job_turn(H, b)); a.pop('stop'); a['lkoff'] = 1; a.pop('lkq'); chk('做到一半讓出來的也算在排', C.job_turn(H, a) and not C.job_turn(H, b))
# 真的排一次：一個位子，六支舊帳號一直來，頻道上的要輪得到
lk = threading.Lock(); J.clear(); OUT = []; rt = time.time; OFF = [0.0]
class T_: 
    def __getattr__(s, k): return getattr(time, k)
    def time(s): return rt() + OFF[0]
    def sleep(s, x): time.sleep(min(x, .02))
C.time = T_()
def run(i, k):
    x = J[i] = {'kind': k, 'st': 'wait', 't': 0}
    with C.turn(H, x, lk): OUT.append(k); OFF[0] += 400; time.sleep(.03); x['st'] = 'done'
th = [threading.Thread(target=run, args=('y', 'aiurl'))]; lk.acquire(); th[0].start()
for i in range(6): t = threading.Thread(target=run, args=(f'p{i}', 'pre')); t.start(); th.append(t); time.sleep(.03)
lk.release(); [t.join(20) for t in th]; chk('排起來真的輪得到（以前要等全部舊帳號的做完）', len(OUT) == 7 and OUT.index('aiurl') <= 4, OUT); C.time = time
# 等結果：排隊不算
W = object.__new__(app.MainWindow); SEQ = []; CAN = []; W._hlp_http = lambda p, data=None, timeout=0: CAN.append(p) or {} if 'cancel' in p else dict({'ok': True}, **(SEQ.pop(0) if len(SEQ) > 1 else SEQ[0])); MT = [0.0]
class M_:
    def __getattr__(s, k): return getattr(time, k)
    def time(s): return 1e9 + MT[0]
    def sleep(s, x): MT[0] += x
app.__dict__['time'], keep = M_(), app.__dict__['time']
SEQ[:] = [{'st': 'wait'}] * 2000 + [{'st': 'run', 'pct': 5}] * 5 + [{'st': 'done', 'ai': {'x': 1}}]; r = W._hlp_ai_wait('a', 1800); chk('排了快三個小時才輪到：照樣等到結果（以前半小時就當它不行）', r == {'x': 1} and not CAN, (r, CAN, MT))
SEQ[:] = [{'st': 'run', 'pct': 5}]; MT[0] = 0; r = W._hlp_ai_wait('a', 1800); chk('真的看太久：收回來', r == {} and len(CAN) == 1 and 1700 < MT[0] < 1900, (r, MT)); CAN.clear(); SEQ[:] = [{'st': 'wait'}]; MT[0] = 0; r = W._hlp_ai_wait('a', 1800); chk('排超過 12 小時：收回來、之後再排（不記成這支不行）', r is None and len(CAN) == 1, (r, MT)); app.__dict__['time'] = keep
# 片段
T = Path(tempfile.mkdtemp()); f = T / 'c.mp4'; f.write_bytes(b'x' * 100); I = {'i1': {'id': 'i1', 'k': 'dance', 'f': str(f), 'made': 2}, 'i2': {'id': 'i2', 'k': 'dance', 'f': str(f), 'made': 1}}; B = {'i1': {'miss': 1}, 'zz': {'E': 'x'}}; CF = {}; JS_ = {}; SV = []
W._jh_load = lambda k, d=None: I; W._jh_brain = lambda: B; W._jh_brain_save = lambda: SV.append(1); W._jh_cfg = lambda: CF; W._jh_save = lambda k: None; W._jh_S = lambda: JS_; SM('sched').off = lambda *a: ''
chk('以前被誤記成不行的：再給一次機會', [x['id'] for x in W._jh_brain_todo()] == ['i1', 'i2'] and B == {'zz': {'E': 'x'}} and CF['brv'] == 1, (B, CF)); V.brbad(W, 'i1'); chk('沒成功一次：半小時後再試，先做下一支', [x['id'] for x in W._jh_brain_todo()] == ['i2'] and 'i1' not in B); JS_['brt']['i1'][1] -= 2000; chk('半小時後又排進來', [x['id'] for x in W._jh_brain_todo()] == ['i1', 'i2']); V.brbad(W, 'i1'); V.brbad(W, 'i1'); chk('三次都不行才放棄', B['i1'] == {'miss': 1} and [x['id'] for x in W._jh_brain_todo()] == ['i2'], B)
W._hlp_http = lambda p, raw=None, data=None, timeout=0: {'ok': True, 'got': 100}; W._hlp_ai_wait = lambda j, limit=0: {}; JS_.clear(); r = W._jh_brain_one(I['i2']); chk('3060 那邊沒結果：不會一次就放棄', r is False and 'i2' not in B and JS_['brt']['i2'][0] == 1, (r, B, JS_)); f.unlink(); W._jh_brain_one(I['i2']); chk('檔案真的不在：直接記下來', B['i2'] == {'miss': 1})
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
