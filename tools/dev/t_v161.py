# V1.6.59 你在用超過 20 秒：AI、轉字幕的程式關掉放記憶體，用完重做，不算失敗
exec(open('/home/claude/hx2/load.py').read())
import threading, types, json, tempfile, time, os, subprocess
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:700], flush=True)
SM = app._side_module; C = SM('sched'); app._lz_load('mw_hlp'); HL = types.SimpleNamespace(D=app._lz_load('mw_hlp')); T = Path(tempfile.mkdtemp()); app.__dict__['PACKAGE_ROOT'] = T; (T / '_DB_SSD').mkdir()
W = object.__new__(app.MainWindow); LG = []; W._wd_log = LG.append; W._hlp_role = lambda: True; W._hlp_comfy_q = lambda: 0; W._hlp_joblog = lambda x: None; W._hlp_jdir = lambda: T; W._hlp_nm = lambda: '3060'
fake = T / 'fake.py'; cnt = T / 'n'; fake.write_text("import sys,time,json,os\nopen(%r,'a').write('x')\nn=len(open(%r).read())\ntime.sleep(300 if n==1 else 3)\nimport re\na=json.loads(os.environ.get('TLM_AI_ARGS') or 'null') or sys.argv\nprint(a)\no=[p for p in a if str(p).endswith('.json') and 'ctl' not in p and 'prog' not in p]\nopen(os.environ['OUTF'],'w').write(json.dumps({'fast':1,'opt':'','secs':1}))\n" % (str(cnt), str(cnt)))

sh = T / 'run.sh'; sh.write_text('#!/bin/sh\nexec python3 %s "$@"\n' % fake); sh.chmod(0o755); W._ai_exe = lambda: sh; W._ai_fast_exe = lambda: (str(sh), 'x.py')
YOU = [0]; T0 = time.time(); C.job_hold = lambda w, x, drop=True: '你在用顯示卡' if YOU[0] else ''; C.you = lambda w: bool(YOU[0]); C.over = lambda *a: 0; C.box = lambda *a: None
PO = subprocess.Popen; PS = []
class PP(PO):
    def __init__(s, cmd, *a, **k):
        A = json.loads((k.get('env') or {}).get('TLM_AI_ARGS') or 'null') or cmd
        if 'TLM_AI_ARGS' in (k.get('env') or {}): PS.append(s); o = [p for p in A if str(p).endswith('.json') and not any(q in str(p) for q in ('ctl', 'prog'))]; k['env'] = dict(k['env'], OUTF=str(A[A.index('--out') + 1]) if '--out' in A else o[0] if o else str(T / 'none'))
        super().__init__(cmd, *a, **k)
app.subprocess.Popen = PP
(T / 'v.mp4').write_bytes(b'0' * 100); x = {'id': 'j', 'kind': 'ai', 'st': 'run', 'dur': 60}; R = {}
th = threading.Thread(target=lambda: R.update(r=W._hlp_ai_scan(x, str(T / 'v.mp4'), 'ffmpeg', win='', auto=True, thumbs='', dur=60))); th.start(); time.sleep(3); YOU[0] = 1; time.sleep(15); chk('前 20 秒：先停在原地，不關', PS and PS[0].poll() is None, PS); time.sleep(16); chk('20 秒後：程式關掉、記憶體放出來、工作還在等', PS[0].poll() is not None and th.is_alive() and len(PS) == 1 and not x.get('cancel'), (len(PS), th.is_alive(), x))
time.sleep(4); chk('還在玩：不會又打開', len(PS) == 1); YOU[0] = 0; th.join(20); chk('用完：自己重看，做完了，不算失敗', len(PS) == 2 and isinstance(R.get('r'), dict) and not x.get('ai_err') and not W.__dict__.get('_ai_fast_bad'), (len(PS), R, x.get('ai_err')))
# 轉字幕：guard 說要重做 → 等完再轉一次
class Lk: pass
w1 = T / 'a.wav'; w1.write_bytes(b'0' * 64000); N = []; app.__dict__['_stt_exe_cuda'] = lambda: 'w'; HL.D.update(_stt_exe_cuda=lambda: 'w', _stt_exe=lambda: 'w', _stt_model_path=lambda m: 'm', _stt_vad_path=lambda: T / 'no', _stt_short=lambda p, **k: str(p)); W._stt_cfg = lambda: {'model': 'm', 'gpu': 1, 'threads': 2}; W._hlp_cap_guard = lambda c, x: None; W._hlp_over = lambda: 0
def run(cmd, wl, low=False, ctx=None):
    N.append(1)
    if len(N) == 1: ctx['redo'] = 1; YOU[0] = 1; threading.Timer(3, lambda: YOU.__setitem__(0, 0)).start(); return 1
    w1.with_suffix('.srt').write_text('ok'); return 0
W._stt_run = run; W.__dict__['_hlp_j'] = {'s': {'st': 'wait', 'kind': 'stt'}}; t = time.time(); W._hlp_run('s', w1); y = W.__dict__['_hlp_j']['s']; chk('轉字幕：等你用完整場重轉，成功', y['st'] == 'done' and y['srt'] == 'ok' and len(N) == 2 and time.time() - t >= 2.5, y)
print('全部通過' if ok else '★ 有錯'); os._exit(0)
