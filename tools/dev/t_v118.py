# V1.6.30 聽唱歌：上一場的檔還鎖著 → 每一場自己的資料夾；FFmpeg 自己結束 → 寫出原因；0 首、Errno 22 的重聽；加速版壞了不影響搜尋
import numpy as np, numpy.random, numpy.fft
import sys, os, json, subprocess, tempfile, importlib.util as iu, shutil, types, threading, time, re
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:1200], flush=True)
T = Path(tempfile.mkdtemp()); os.environ['ProgramData'] = str(T / 'pd'); (T / 'pd' / 'TikLive').mkdir(parents=True)
sp = iu.spec_from_file_location('singlab_core', '/home/claude/tiklive/app/singlab_core.py'); C = iu.module_from_spec(sp); sys.modules['singlab_core'] = C; sp.loader.exec_module(C)
# ---- 拆人聲：存檔的 FFmpeg 中途不見 ----
m = object.__new__(C.MDX); m.nf, m.df, m.T, m.hop, m.comp, m.inst = 1024, 512, 16, 1024, 1.0, False; m.win = np.hanning(1025)[:-1].astype(np.float32); m.chunk = 1024 * 15; m.trim = 512; m.gen = m.chunk - 1024; m.idx = np.arange(16)[:, None] * 1024 + np.arange(1024)[None]; m.nh = 512; m.hh = 512; m.wh = np.hanning(513)[:-1].astype(np.float32); e = np.zeros(m.chunk // 2 + 512, np.float32)
for i in range(16): e[i * 512:i * 512 + 512] += m.wh ** 2
m.env = np.maximum(e, 1e-6)
class Net: dev = 'CPU'; ins = ['x']
Net.__call__ = lambda s, f: np.zeros((len(f['x']), 4, 512, 16), np.float32); m.net = Net(); src = T / 'a.wav'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=f=440:d=60', '-ac', '2', '-ar', '44100', str(src)], check=True)
o = T / 'v.wav'; EV, EI = m.run('ffmpeg', str(src), str(o), 60.0, lambda f: None); chk('平常：拆得出來、檔案長度對', o.exists() and abs((o.stat().st_size - 44) / 32000 - 60) < 1.5 and len(EV) == 620, (o.stat().st_size, len(EV)))
try: m.run('ffmpeg', str(src), str(T / 'nodir' / 'v.wav'), 60.0, lambda f: None); r = ''
except RuntimeError as x: r = str(x)
except Exception as x: r = f'{type(x).__name__}: {x}'
chk('存不了的時候寫出原因（不是一句 Errno 22）', r.startswith('存人聲沒成功：') and 'No such file' in r and '/' not in r, r)
# ---- 工人：每一場自己的資料夾、錯誤寫步驟 ----
data = T / 'data'; (data / 'cache' / 'auto').mkdir(parents=True); (data / 'cache' / 'auto' / 'mix_0_16k.wav').write_bytes(b'old'); (data / 'cache' / '10001').mkdir(); SEEN = []; RES = []; JOBS = []; MODE = ['bad']
class R0:
    def __init__(s, job, d, ff, M, tab, cb, stop, log, wh, get): s.dir = os.path.join(d, 'cache', str(job.get('ck') or job['sid'])); os.makedirs(s.dir, exist_ok=True); s.tm = []; s.steps = [('get', '', ''), ('sep', 'x', '')]; s.k = 1; SEEN.append((s.dir, sorted(os.listdir(os.path.join(d, 'cache')))))
    def run(s):
        open(os.path.join(s.dir, 'big.wav'), 'wb').write(b'x' * 1000)
        if MODE[0] == 'bad': raise OSError(22, 'Invalid argument')
        return {'songs': [], 'ver': C.CORE_VER}
C.Runner = R0; C.share_gpu = lambda b: None; C.limit = lambda *a: 50; C.dl_mark = lambda b: None; Q = {'n': 0}
class Hub:
    b = ''; key = 'k'
    def req(s, path, data=None, tmo=20, raw=False):
        if path == 'tab': return {}
        if path == 'result': RES.append(data); return {'ok': True}
        if path == 'poll':
            if data.get('lane'): return {'ok': True}
            if data.get('st', {}).get('idle') and JOBS: return {'ok': True, 'job': JOBS.pop(0), 'fast': 1}
            return {'ok': True, 'fast': 1}
        return {}
J = lambda n, **k: dict({'run': f'1227{n:06d}ab', 'sid': n, 'wf': {'nm': 'x'}, 'parts': [], 'dur': 3600, 'auto': 1, 'ck': 'auto'}, **k); JOBS += [J(1), J(2)]; END = [0]
_sl = time.sleep; C.time = types.SimpleNamespace(**{k: getattr(time, k) for k in dir(time) if not k.startswith('_')}); C.time.sleep = lambda s: _sl(min(s, .05))
th = threading.Thread(target=lambda: C.agent_main({'hub': Hub(), 'cfg': {}, 'data': str(data), 'sha': 's', 'ver': '1', 'quit': lambda: END[0]}), daemon=True); th.start()
def wait(n, s=20):
    t = time.time()
    while len(RES) < n and time.time() - t < s: _sl(.05)
wait(2); ds = [os.path.basename(x[0]) for x in SEEN]; chk('兩場各用自己的資料夾', len(ds) == 2 and ds[0] != ds[1] and all(re.fullmatch(r'auto_\w+', d) for d in ds), ds); chk('上一場留下來的（以前共用的那個）先清掉，你自己測的不動', 'auto' not in SEEN[0][1] and '10001' in SEEN[0][1] and ds[0] not in SEEN[1][1], SEEN)
_sl(.3); chk('做完就刪', sorted(os.listdir(data / 'cache')) == ['10001'], os.listdir(data / 'cache')); chk('失敗寫到哪一步、第幾行', RES[0]['err'].startswith('OSError: [Errno 22]') and '做到「拆人聲」' in RES[0]['err'] and '行）' in RES[0]['err'], RES[0]['err'])
MODE[0] = 'ok'; JOBS.append(J(3)); wait(3); chk('好的時候照樣交回去', RES[2]['ok'] and RES[2]['res']['ver'] == '1.4.1', RES[2])
real = shutil.disk_usage; C.shutil.disk_usage = lambda p: types.SimpleNamespace(free=1.0e9, total=1e12, used=9e11); JOBS.append(J(4)); wait(4); r = RES[3]; chk('放聲音的硬碟快滿：不做、不算這一場失敗、寫剩多少', r.get('stopped') and not r['ok'] and '只剩 1.0 GB' in r['err'] and len(SEEN) == 3, r); JOBS.append(J(5, auto=0, ck='')); wait(5); chk('你自己按的測試照做', RES[4]['ok'], RES[4]); C.shutil.disk_usage = real; END[0] = 1; th.join(5)
# ---- 舊的分析程式留下來的線 ----
E_ = threading.Event()
def wr(): E_.wait(30)
threading.Thread(target=wr, daemon=True).start(); r = C.agent_main({'hub': Hub(), 'cfg': {}, 'data': str(data), 'sha': 's', 'ver': '1', 'quit': lambda: 1}); chk('有舊的線永遠卡在那裡：整個結束重新開', r == 'quit' and not any(t.name == 'cap' and t.is_alive() for t in threading.enumerate() if 0), r); E_.set(); _sl(.2); n0 = len(RES); r = C.agent_main({'hub': Hub(), 'cfg': {}, 'data': str(data), 'sha': 's', 'ver': '1', 'quit': lambda: 1}); chk('沒有的話：照平常', r == 'quit' and os.path.isdir(data / 'out'))
# ---- 1060：哪幾場要重聽 ----
exec(open('/home/claude/hx2/load.py').read()); app.__dict__['PACKAGE_ROOT'] = T; SL = app._side_module('singlab'); now = time.time(); sk = SL.a_skip; SL.A_VER[0] = '1.6.30'
chk('0 首、12/26 22:40 以後聽的：再聽一次', sk({'st': 'done', 'n': 0, 't': 1798310000}) is False); chk('更早的 0 首：不重來', sk({'st': 'done', 'n': 0, 't': 1798290000}) is True); chk('新的程式聽完還是 0 首：不再重來', sk({'st': 'done', 'n': 0, 't': now, 'cv': '1.4.1'}) is True); chk('有歌的：不動', sk({'st': 'cut', 'n': 31, 't': 1798310000}) is True)
chk('Errno 22 失敗 3 次的：時間到了就再試', sk({'st': 'err', 'try': 3, 'err': 'OSError: [Errno 22] Invalid argument', 'nx': now - 5, 't': now - 9000}) is False and sk({'st': 'err', 'try': 3, 'err': 'OSError: [Errno 22] Invalid argument', 'nx': now + 500, 't': now}) is True); chk('別的失敗 3 次：照舊不再試', sk({'st': 'err', 'try': 3, 'err': 'RuntimeError: 存人聲沒成功：No space left on device', 'nx': now - 5, 't': now - 9000, 'ver': '1.6.30'}) is True)
# ---- 加速版 ----
W = object.__new__(app.MainWindow); LG = []; W._wd_log = LG.append; W._hlp_jdir = lambda: T; SC = app._side_module('sched'); SC.over = lambda *a: 0; SC.job_hold = lambda *a, **k: ''; SC.box = lambda *a: None; exd = T / 'tools' / 'sing' / 'tlm_sing'; exd.mkdir(parents=True); f0 = exd / 'tlm_sing'; f0.write_text('#!/bin/sh\necho "RuntimeError: https://x.y/z C:\\\\a\\\\b.mp4 no device" >&2\nexit 3\n'); f0.chmod(0o755)
app.__dict__['_app_closing'] = lambda: False; g_ = app.__dict__['_no_window_kwargs'] = lambda **k: {}
ai = T / 'tlm_ai'; W._ai_exe = lambda: ai; W._ai_pub = lambda: {'ver': '1.0.6'}
def org(good): ai.write_text('#!/bin/sh\nwhile [ $# -gt 0 ]; do if [ "$1" = "--out" ]; then O="$2"; fi; shift; done\n' + ('echo \'{"ok":1,"secs":5}\' > "$O"\n' if good else 'exit 9\n')); ai.chmod(0o755)
for nm in ('mw_hlp',):
    MH = app._side_module(nm) if False else None
scan = lambda: W._hlp_ai_scan({'step': ''}, 'src', 'ffmpeg', None, False, None, 60)
org(False); [scan() for _ in range(4)]; chk('原本的也看不了（影片的問題）：不算加速版壞', int(W.__dict__.get('_ai_fast_bad') or 0) == 0, W.__dict__.get('_ai_fast_bad')); org(True); r = [scan() for _ in range(3)]; chk('只有加速版不行：算它壞，三次以後先不用', all(x and x.get('ok') for x in r) and W.__dict__['_ai_fast_bad'] == 3, (r, W.__dict__['_ai_fast_bad'])); chk('原因記下來（沒有網址、路徑）', '沒跑起來（3）' in W.__dict__['_ai_fast_why'] and 'x.y' not in W.__dict__['_ai_fast_why'] and 'b.mp4' not in W.__dict__['_ai_fast_why'], W.__dict__['_ai_fast_why'])
n = len(LG); scan(); chk('壞三次以後直接用原本的', len(LG) == n); chk('搜尋、找大頭照的執行環境照樣有', bool(W._ai_fast_exe()), W._ai_fast_exe()); W.__dict__['_ai_fast_v'] = '1.6.01'; scan(); chk('更新以後再給它試一次', W.__dict__['_ai_fast_bad'] == 1, W.__dict__['_ai_fast_bad'])
f0.write_text('#!/bin/sh\npython3 - <<E\nimport os,json\na=json.loads(os.environ["TLM_AI_ARGS"]); json.dump({"ok":1,"fast":1,"secs":2},open(a[a.index("--out")+1],"w"))\nE\n#' + 'x' * 40); f0.chmod(0o755); r = scan(); chk('好了一次就重新算', r and r.get('fast') and W.__dict__['_ai_fast_bad'] == 0 and '_ai_fast_why' not in W.__dict__, (r, W.__dict__.get('_ai_fast_bad'), W.__dict__.get('_ai_fast_why')))
# 整個當掉（不是程式報錯）→ 一次只算一個模型，再試加速版；還是不行才用原本的
f0.write_text('#!/bin/sh\npython3 - <<E\nimport os,json,sys\nif not os.environ.get("TLM_AI_GL"): os._exit(53)\na=json.loads(os.environ["TLM_AI_ARGS"]); json.dump({"ok":1,"fast":1,"gl":1,"secs":2},open(a[a.index("--out")+1],"w"))\nE\nexit $?\n#' + 'z' * 77); f0.chmod(0o755); LG.clear(); r = scan(); chk('一開始就一次只算一個模型，不會先當掉一次', r and r.get('gl') == 1 and W.__dict__['_ai_fast_bad'] == 0 and not LG, (r, LG))
f0.write_text('#!/bin/sh\nexit 53\n#' + 'q' * 99); f0.chmod(0o755); r = scan(); chk('一次一個還是當掉：用原本的，記原因', r and not r.get('fast') and '沒跑起來（53）' in W.__dict__['_ai_fast_why'], (r, W.__dict__.get('_ai_fast_why')))
V = app._side_module('vecs'); c = V.tls(); import ssl; chk('連 GitHub：完整驗證、清單有加長', c.verify_mode == ssl.CERT_REQUIRED and c.check_hostname and c.cert_store_stats()['x509_ca'] > 50, c.cert_store_stats())
# ---- 調度：硬碟快滿要你動手 ----
aj = T / 'tools' / 'sing' / 'agent.json'; aj.write_text(json.dumps({'data': str(T)})); W._hlp_role = lambda: True; S_ = app._side_module('sched'); dd = shutil.disk_usage; shutil.disk_usage = lambda p: types.SimpleNamespace(free=2.2e9, total=1, used=1); S_.me = lambda w: '3060'; W.__dict__.pop('_sc', None)
t = S_._sing_low(W); chk('調度：放聲音的硬碟快滿寫「要你動手」', '只剩 2 GB' in t and '聽唱歌' in t and len(t) <= 40 and S_._say(t, 40) == t, t); shutil.disk_usage = dd
print('全部通過' if ok else '★ 有錯')
