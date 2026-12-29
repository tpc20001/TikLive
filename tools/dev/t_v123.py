# 幫手兩條線的位子：亂停亂放行、亂取消幾千次，不會卡死、位子不會弄丟或拿兩次
exec(open('/home/claude/hx2/load.py').read())
import random, threading, time, types
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:900], flush=True)
BAD = []
class TL:
    """會記是誰拿的鎖：不是自己拿的不能還."""
    def __init__(s): s.k = threading.Lock(); s.o = None
    def acquire(s, b=True):
        r = s.k.acquire(b)
        if r: s.o = threading.get_ident()
        return r
    def release(s):
        if s.o != threading.get_ident(): BAD.append(('還了別人的位子', s.o)); raise RuntimeError('還了別人的位子')
        s.o = None; s.k.release()
    def locked(s): return s.k.locked()
S = app._side_module('sched'); W = object.__new__(app.MainWindow); L1, L2 = TL(), TL(); J = {}; W.__dict__.update(_hlp_jl=L1, _hlp_jl2=L2, _hlp_j=J); U = {'cpu': 10, 'gpu': 10}; W._hlp_usage = lambda: U; W._hlp_cap = lambda: 100
S.srching = lambda w: False; app._side_module('singlab').lab_first = lambda w, x: ''; S.central_on = lambda w: False; A = {k: {'go': True, 'share': 30, 'rank': i + 1} for i, k in enumerate(('stt', 'motion', 'ai_dance', 'old_acct'))}; S.resp = lambda w: {'enabled': True, 'actions': A}
_sl = time.sleep; T_ = types.SimpleNamespace(**{k: getattr(time, k) for k in dir(time) if not k.startswith('_')}); T_.sleep = lambda s: _sl(min(s, .002)); S.time = T_; rn = random.Random(7); HOLD = {}; HL = threading.Lock(); DONE = []
def mark(x, on): pass
def jh(x, n):
    got = None; x['lkq'] = 1
    while got is None and not x.get('cancel'):
        if S.job_hold(W, x) or not S.job_turn(W, x): _sl(.001); continue
        if L1.acquire(False): got = L1; break
        if S.spare(W) and L2.acquire(False): got = L2; break
        _sl(.001)
    x.pop('lkq', None)
    if got is None: got = threading.Lock(); got.acquire()
    try:
        with S.keep(x, got):
            if x.get('cancel'): return
            x['st'] = 'run'; mark(x, True)
            for i in range(n):
                if x.get('cancel'): return
                was = x.get('lkoff'); w = S.job_hold(W, x)
                if x.get('lkoff') or w:
                    if not was: mark(x, False)
                elif was: mark(x, True)
                _sl(.0005)
            t = time.time()
            while x.get('lkoff') and time.time() - t < 20: S.job_hold(W, x); _sl(.001)
            mark(x, False)
    finally: mark(x, False) if 'lk' in x else None; x['st'] = 'done'; DONE.append(x['n'])
def one(x, n):
    with S.turn(W, x, L1):
        if x.get('cancel'): DONE.append(x['n']); x['st'] = 'done'; return
        x['st'] = 'run'; mark(x, True)
        for i in range(n):
            was = x.get('lkoff'); w = S.job_hold(W, x)
            if x.get('lkoff') or w:
                if not was: mark(x, False)
            elif was: mark(x, True)
            if x.get('cancel'): break
            _sl(.0005)
        mark(x, False)
    x['st'] = 'done'; DONE.append(x['n'])
N = 0; stop = [0]
def flip():
    while not stop[0]:
        k = rn.choice(list(A)); A[k]['go'] = rn.random() < .7; A[k]['rank'] = rn.randint(1, 4); U['gpu'] = rn.choice((5, 5, 80)); _sl(.004)
        if rn.random() < .03:
            v = [x for x in list(J.values()) if x.get('st') in ('run', 'wait')]
            if v: rn.choice(v)['cancel'] = True
    for a in A.values(): a['go'] = True
    U['gpu'] = 5
tf = threading.Thread(target=flip, daemon=True); tf.start(); TH = []; t0 = time.time()
while time.time() - t0 < 25:
    if sum(1 for x in J.values() if x.get('st') != 'done') < 6:
        N += 1; k = rn.choice(('jh', 'jh', 'stt', 'pre')); x = J[str(N)] = {'n': N, 'kind': k, 'st': 'wait'}; t = threading.Thread(target=jh if k == 'jh' else one, args=(x, rn.randint(5, 60)), daemon=True); t.start(); TH.append(t)
    _sl(.003)
stop[0] = 1; tf.join(2); [t.join(20) for t in TH]; live = [t for t in TH if t.is_alive()]
chk(f'{N} 件工作亂停亂放行：全部做得完、沒有卡死', not live and len(DONE) == N, (len(live), len(DONE), N, [dict(x, lk=str(x.get('lk'))) for x in J.values() if x.get('st') != 'done'][:4])); chk('同一個位子不會同時給兩件', not BAD, BAD[:5]); chk('最後兩個位子都空著', not L1.locked() and not L2.locked(), (L1.locked(), L2.locked()))
print('全部通過' if ok else '★ 有錯')
