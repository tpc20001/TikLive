# V1.5.67：轉字幕（whisper）被叫停 → 整個停住；放行接著跑；停太久放掉；程式要關 → 不留停住的行程
exec(open('/home/claude/hx2/load.py').read())
import threading, time, types, ctypes
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else g)
SM = app._side_module; sc = SM('sched'); app._lz_load('mw_hlp'); mh = app.__dict__
w = object.__new__(app.MainWindow); w.logs = []; w._wd_log = w.logs.append; w._hlp_role = lambda: True; w.pc_role = lambda: 'main'; w._hlp_over = lambda: 0.0
ev = []
class NT:
    def NtSuspendProcess(s, h): ev.append('停')
    def NtResumeProcess(s, h): ev.append('放')

class OS_:
    name = 'nt'
    def __getattr__(s, k): return getattr(__import__('os'), k)
mh['os'] = OS_(); mh['ctypes'] = types.SimpleNamespace(windll=types.SimpleNamespace(ntdll=NT()), c_void_p=lambda v: v)
KJ = []; chk('用得到程式的兩個工具', callable(mh['_kill_job_add']) and callable(mh['_app_closing'])); mh['_kill_job_add'] = KJ.append
class PR:
    _handle = 5
    def __init__(s): s.dead = False
    def poll(s): return 1 if s.dead else None
    def kill(s): ev.append('殺'); s.dead = True
def go(actions, enabled=True): S = sc.st(w); S['cli'].update(r={'enabled': enabled, 'actions': actions}, ok=time.time())
on = {'stt': {'go': True, 'hold': False, 'rank': 1}}; off = {'stt': {'go': False, 'hold': True, 'rank': 1, 'why': '在效能調度按了「先停」'}}
def run():
    x = {'st': 'run', 'pct': 5, 'kind': 'stt', 'label': '#1'}; p = PR(); ctx = {'proc': p, 'cancel': False}; t = threading.Thread(target=w._hlp_cap_guard, args=(ctx, x), daemon=True); t.start(); return x, p, ctx, t
go(on); x, p, ctx, t = run(); time.sleep(2.2); chk('可以跑：不停它', ev == [])
go(off); time.sleep(2.5); chk('按先停：整個停住（只停一次，沒有走走停停）', ev == ['停'] and x.get('pz') and '停在原地' in x['step'] and KJ == [p], (ev, x))
time.sleep(2.2); go(off); time.sleep(1); chk('一直按著：一直停住', ev == ['停'], ev)
go(on); time.sleep(2.5); chk('放行：接著跑', ev == ['停', '放'] and not x.get('pz') and not x.get('cancel'), (ev, x))
go(off); time.sleep(2.5); go(off, enabled=False); time.sleep(2.2); chk('調度關掉：也接著跑', ev == ['停', '放', '停', '放'], ev)
x['st'] = 'done'; t.join(5); chk('做完就結束', not t.is_alive())
ev.clear(); sc.HOLD_DROP = 2.0; go(off); x, p, ctx, t = run(); time.sleep(5); go(off); t.join(6)
chk('停太久：先放開、再關掉，原因寫清楚', ev == ['停', '放', '殺'] and ctx['cancel'] and x['cancel'] and x['why'].startswith('🚦') and not t.is_alive(), (ev, x))
sc.HOLD_DROP = 600; ev.clear(); go(off); x, p, ctx, t = run(); time.sleep(2.2); mh['_app_closing'] = lambda: True; time.sleep(1.5); t.join(4)
chk('程式要關：不留停住的行程', ev == ['停', '放', '殺'] and not t.is_alive(), ev)
mh['_app_closing'] = lambda: False; ev.clear(); go(on); x, p, ctx, t = run(); S = sc.st(w); go(off); time.sleep(2.2); S['cli']['ok'] = time.time() - 30; time.sleep(2.2)
chk('中央斷線超過 20 秒：照原本的跑', ev == ['停', '放'], ev); x['st'] = 'done'
print('全部通過' if ok else '★ 有失敗')
