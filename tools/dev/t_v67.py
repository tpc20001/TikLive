# V1.5.67：TikLive 自己也照效能調度的「每個功能單獨調」——先停／放行、先後；1060 派工作的線＋幫手做工作
exec(open('/home/claude/hx2/load.py').read())
import json, os, shutil, tempfile, threading, time, types
from pathlib import Path
from urllib.parse import urlparse, parse_qs
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:600])
SM = app._side_module; sc = SM('sched'); h2 = SM('hlp2'); sl = SM('singlab')
T = Path(tempfile.mkdtemp()); app.__dict__['PACKAGE_ROOT'] = T; os.environ['ProgramData'] = str(T / 'pd')
V = Path('/home/claude/hx2/v67'); FF = str(V / 'fakeff.py')
def mk(helper):
    w = object.__new__(app.MainWindow); w.logs = []; w._wd_log = w.logs.append; w._jh_log = w.logs.append; w._hlp_role = lambda: helper; w.pc_role = lambda: 'main'
    w._hlp_nm = lambda: '3060'; w.sysmon = types.SimpleNamespace(data={'cpu': 20.0, 'ram': 40.0, 'gpus': [{'use': 10.0}], 'disk_busy': {}}); w.streamer_names = {}
    w._live_now = lambda: {'live': [1]}; w._yt_state = lambda: {}; w._stt_lanes = lambda: {}; w._hlp_comfy_q = lambda: 0; w._hlp_game = lambda: False; w._hlp_gtemp = lambda: 50
    w._hlp_usage = lambda: {'cpu': 1, 'gpu': 1}; w._experiment_ffmpeg = lambda: FF; w._jh_scan_pause = lambda d: ''; w._jh_hdd_drv = lambda p: ''; w._cg2_level = lambda: 0
    w._hlp_joblog = lambda x: None; w._hlp_fjid = lambda k, p, s: os.urandom(8).hex(); w._hlp_uplk = threading.Lock()
    return w
M, H, H4 = mk(False), mk(True), mk(True); H4._hlp_nm = lambda: '4080'
JD = T / 'jobs'; JD.mkdir(); H._hlp_jdir = lambda: JD; H._ai_exe = lambda: V / 'fakeai.py'; H._ai_fast_exe = lambda: None; H._ai_pub = lambda: {'ok': True, 'ver': '9.9.9'}
sc.ddir = lambda win: T / 'disp'; (T / 'disp').mkdir()
M.__dict__['_hlp_c'] = {'url': 'http://x:1', 'stt': True, 'h2': {'url': 'http://y:1', 'on': True}}; M.__dict__['_hlp_pc'] = (time.time(), {'nm': '3060', 'jh': True, 'stt': True, 'ai': {'ok': True}})
P4 = h2.P(M); P4.__dict__['_nm'] = '4080'; P4.__dict__['_hlp_pc'] = (time.time(), {'nm': '4080', 'role': 'helper', 'jh': True, 'stt': True, 'ai': {'ok': True}})
sc.set_cfg(M, {'machines': {m: {'reserve_active': 0, 'reserve_idle': 0} for m in ('1060', '3060', '4080')}})
def tick(*W):
    """幫手回報一次、收下中央的回答（跟真的 step() 一樣，只是不走網路）."""
    for w in W or (H, H4):
        S = sc.st(w); rep = sc.my_report(w); S['mine'] = {a['id']: (a['kind'], a['state']) for a in rep['actions']}; S['cli'].update(r=sc.ingest(M, rep), ok=time.time(), why='')
class Tk:                                                                       # 真的程式每 5 秒回報一次；這裡 0.3 秒
    def __enter__(s): s.on = True; s.t = threading.Thread(target=s.run, daemon=True); s.t.start(); return s
    def run(s):
        while s.on: tick(); time.sleep(0.3)
    def __exit__(s, *a): s.on = False; s.t.join()
def st(**k): sc.set_cfg(M, k); tick()
hold = lambda k, v=True: st(holds={k: v}); tier = lambda k, v: st(tiers={k: v})
def wait(f, sec=15):
    t = time.time()
    while time.time() - t < sec:
        if f(): return True
        time.sleep(0.05)
    return False

print('── A 1060 問：那台的這個功能可以做嗎')
tick(); hold('TikLive/motion@3060')
chk('調度關著：按了先停也不擋（照原本的跑）', sc.off(M, 'motion') == '' and sc.sig(M) == (False,) * 6 and not sc.before(M, 'yt_old', 'motion'))
st(enabled=True); w_ = sc.off(M, 'motion')
chk('打開：3060 的看動作先停，原因寫清楚（有「幫手」兩個字）', '先停' in w_ and '3060 幫手' in w_ and '看動作' in w_ and w_.startswith('🚦'), w_)
chk('別的功能、另一台不受影響', all(sc.off(M, a) == '' for a in ('ai_dance', 'yt_old', 'stt', 'sing', 'clip_ai')) and all(sc.off(P4, a) == '' for a in ('motion', 'yt_old')))
hold('TikLive/motion@3060', False); hold('TikLive/yt_old@4080')
chk('4080 的 YouTube 先停：第二台的代理人看得到，3060 不受影響', '4080 幫手' in sc.off(P4, 'yt_old') and 'YouTube 舊場次' in sc.off(P4, 'yt_old') and sc.off(M, 'yt_old') == '')
hold('TikLive/yt_old@4080', False)
chk('預設的先後：看動作在 AI 前面、YouTube 不會跑到前面', not sc.before(M, 'ai_dance', 'motion') and not sc.before(M, 'yt_old', 'ai_dance') and sc.before(M, 'motion', 'ai_dance'))
s0 = sc.sig(M); tier('TikLive/yt_old@3060', 3)
chk('把 3060 的 YouTube 調高 → 排到前面；4080 沒跟著變', sc.before(M, 'yt_old', 'ai_dance') and sc.before(M, 'yt_old', 'motion') and sc.sig(M) != s0 and not sc.before(P4, 'yt_old', 'ai_dance'), sc.sig(M))
tier('TikLive/yt_old@3060', 2); chk('調回來 → 恢復', sc.sig(M) == s0)
sc.set_boost(M, {'app': 'TikLive', 'action': 'ai_dance', 'machine': '3060', 'minutes': 30}); tick()
chk('⚡ 先做 AI 看跳舞（3060）→ 排到看動作前面', sc.before(M, 'ai_dance', 'motion') and not sc.before(P4, 'ai_dance', 'motion')); sc.set_boost(M, {'off': True}); tick()
sc.st(M)['rep'].pop(('4080', 'TikLive'), None); sc.st(M)['calc'] = None; sc.set_cfg(M, {'holds': {'TikLive/yt_old@4080': True}})
chk('那台還沒回報：按了先停一樣算數', '先停' in sc.off(P4, 'yt_old') and sc.off(P4, 'motion') == ''); hold('TikLive/yt_old@4080', False)
M2 = mk(False); M2.pc_role = lambda: 'test'
chk('不是中央那台 → 不管', sc.off(M2, 'motion') == '' and sc.fn(M2, 'motion') is None)

print('── B 送出去之前的最後一道')
sent = []
class R0:
    def __enter__(s): return s
    def __exit__(s, *a): return False
    def read(s, *a): return b'{"ok": true, "id": "aa"}'
import urllib.request as ur
class OP:
    def open(s, rq, timeout=0): sent.append(rq.full_url); return R0()
bo = ur.build_opener; ur.build_opener = lambda *a: OP()
def try_(w, p, **d):
    n = len(sent)
    try: w._hlp_http(p, data=d, timeout=5); return 'sent' if len(sent) > n else '?'
    except RuntimeError as e: return str(e)
hold('TikLive/motion@3060'); hold('TikLive/yt_old@4080')
chk('看動作先停：精華不送；AI、字幕、複製檔案照送', '先停' in try_(M, 'helper/start', kind='jh') and try_(M, 'helper/start', kind='ai') == 'sent' and try_(M, 'helper/start') == 'sent' and try_(M, 'helper/start', kind='save') == 'sent' and try_(M, 'helper/start', kind='ffmpeg') == 'sent')
chk('4080 的 YouTube 不送、3060 的照送', '先停' in try_(P4, 'helper/aiyt', vid='x') and try_(M, 'helper/aiyt', vid='x') == 'sent')
hold('TikLive/stt@3060'); chk('轉字幕先停 → 這台自己轉（不找它）', M._hlp_ready({}) is None and '先停' in try_(M, 'helper/start')); hold('TikLive/stt@3060', False); chk('放行 → 又可以找它', (M._hlp_ready({}) or {}).get('stt'))
hold('TikLive/motion@3060', False); hold('TikLive/yt_old@4080', False); chk('放行 → 都送', try_(M, 'helper/start', kind='jh') == 'sent' and try_(P4, 'helper/aiyt', vid='x') == 'sent'); ur.build_opener = bo

print('── C 幫手：停在原地、放行接著跑')
os.environ['AI_LOG'] = str(T / 'ai.log'); os.environ['FF_LOG'] = str(T / 'ff.log')
ln = lambda f: len((T / f).read_text().splitlines()) if (T / f).exists() else 0
def job(kind, name='x.mp4', **kw):
    jid = os.urandom(8).hex(); f = JD / f'{jid}_{name}'; f.write_bytes(b'0' * 100); J = H.__dict__.setdefault('_hlp_j', {}); x = J[jid] = dict({'st': 'wait', 'pct': 0, 't': time.time(), 'cancel': False, 'kind': kind, 'label': name}, **kw)
    t = threading.Thread(target=H._hlp_run_jh if kind == 'jh' else H._hlp_run_ai, args=(jid, f, FF), daemon=True); t.start(); return jid, x, t, f
AI_N = os.environ['AI_N'] = '60'
with Tk():
    jid, x, t, f = job('ai'); chk('AI 開始看', wait(lambda: ln('ai.log') > 3), x)
    chk('回報：AI 看跳舞＝在跑', wait(lambda: sc.st(H)['mine'].get('ai_dance') == ('compute', 'run')))
    hold('TikLive/ai_dance@3060'); chk('按先停 → 幾秒內停在原地，進度寫出來', wait(lambda: x.get('pz') and '停在原地' in str(x.get('step')), 12), x); time.sleep(1.5); n1 = ln('ai.log'); time.sleep(2.5); n2 = ln('ai.log')
    chk('真的停了（工作沒有往前）', n1 == n2, (n1, n2)); chk('回報變成「在等」、1060 看得到停在原地', sc.st(H)['mine'].get('ai_dance') == ('compute', 'wait') and H._hlp_stat(jid).get('pz') == 1 and x['st'] == 'run', (sc.st(H)['mine'], x))
    chk('只停這個功能：整台沒有被叫停', sc.paused(H) is True or sc.cap(H) is not None)
    hold('TikLive/ai_dance@3060', False); chk('放行 → 從停的地方接著跑、做完', wait(lambda: x['st'] == 'done', 40) and not x.get('pz') and ln('ai.log') == 60, (x, ln('ai.log')))
    t.join(5); chk('檔案有清掉', not f.exists())
    # 看動作（FFmpeg 那條）：停 6 秒，看門狗 3 秒也不會把它當成卡住
    H.__dict__['_jh_wd_lim'] = 3; os.environ['FF_N'] = '160'; (T / 'ff.log').unlink(missing_ok=True)
    jid, x, t, f = job('jh', name='m.mp4', ai=''); chk('看動作開始', wait(lambda: ln('ff.log') > 10), x)
    hold('TikLive/motion@3060'); chk('看動作按先停 → 停在原地', wait(lambda: x.get('pz') and '停在原地' in str(x.get('step')), 12), x); time.sleep(2.5); n1 = ln('ff.log'); time.sleep(16); n2 = ln('ff.log')
    chk('FFmpeg 也停了；停了 18 秒沒有被看門狗關掉', n1 == n2 < 160 and x['st'] == 'run', (n1, n2, x.get('st'), x.get('msg')))
    hold('TikLive/motion@3060', False); chk('放行 → 做完，一格都沒少', wait(lambda: x['st'] == 'done', 40) and len(x.get('res') or []) == 160, (x.get('st'), x.get('msg'), len(x.get('res') or [])))
    H.__dict__.pop('_jh_wd_lim'); x.pop('res', None)

print('── D 先停太久：放掉、不算失敗')
sc.HOLD_DROP = 4.0; os.environ['AI_N'] = '200'
def fh(w):
    def go(path, data=None, raw=None, timeout=20):
        u = urlparse('/' + path); q = {k: v[0] for k, v in parse_qs(u.query).items()}; n = u.path.strip('/')
        if n == 'helper/stt': return H._hlp_stat(q['id'])
        if n == 'helper/cancel': return H._hlp_cancel(data['id'])
        raise RuntimeError(n)
    return go
M._hlp_http = fh(M)
with Tk():
    (T / 'ai.log').unlink(missing_ok=True); jid, x, t, f = job('ai'); wait(lambda: ln('ai.log') > 2); got = []
    tw = threading.Thread(target=lambda: got.append(M._hlp_ai_wait(jid, 4 * 3600)), daemon=True); tw.start()
    hold('TikLive/ai_dance@3060'); chk('先停超過時間 → 這一件放掉（顯示卡還出來），原因寫清楚', wait(lambda: x['st'] == 'err', 25) and x['msg'].startswith('🚦') and '重做' in x['msg'], x)
    tw.join(12); chk('1060 收到：不是這場壞掉（回 None＝先停這條線），不記失敗', got == [None], got)
    jid2, x2, t2, f2 = job('ai', name='q.mp4'); chk('按著先停的時候送進來的：排隊不開始', not wait(lambda: x2['st'] == 'run', 2.5), x2); chk('…超過時間一樣放掉', wait(lambda: x2['st'] == 'err', 15) and x2['msg'].startswith('🚦'), x2)
    hold('TikLive/ai_dance@3060', False)
    # 精華裡面的 AI 那一半：只停「AI 看跳舞」→ 動作照看完，AI 之後補
    os.environ['FF_N'] = '40'; jid, x, t, f = job('jh', name='mix.mp4', ai='1'); wait(lambda: x['st'] == 'run'); hold('TikLive/ai_dance@3060')
    chk('只停 AI：動作照樣看完、AI 那一半放掉', wait(lambda: x['st'] == 'done', 40) and len(x.get('res') or []) == 40 and x.get('ai_res') is None, (x.get('st'), x.get('msg'), x.get('tsp')))
    r = H._hlp_stat(jid); chk('1060 拿到的：有動作、沒有 AI（下次補）', len(r['res']) == 40 and r['ai'] is None); hold('TikLive/ai_dance@3060', False)
    (T / 'ai.log').unlink(missing_ok=True); hold('TikLive/ai_dance@3060'); time.sleep(1); jid, x, t, f = job('jh', name='mix2.mp4', ai='1'); t0 = time.time()
    chk('按著先停的時候才開始的精華：AI 那一半根本不開（不用等它放掉）', wait(lambda: x['st'] == 'done', 30) and ln('ai.log') == 0 and '先停' in str((x.get('tsp') or {}).get('ae')), (x.get('st'), x.get('tsp'), time.time() - t0)); hold('TikLive/ai_dance@3060', False)
    # 讓給別人（不是先停）：一直等，不放掉
    os.environ['AI_N'] = '30'; jid, x, t, f = job('ai', name='yield.mp4'); wait(lambda: x['st'] == 'run'); time.sleep(1)
    def cr(state='run'): return sc.ingest(M, {'v': 2, 'from': '3060', 'app': 'ComfyRemote', 'ver': 'V1', 'idle_s': 9999, 'actions': [{'id': 'img', 'label': '生圖', 'kind': 'compute', 'state': state}]})
    cr(); sc.set_boost(M, {'app': 'ComfyRemote', 'minutes': 30}); t0 = time.time()
    chk('別人先做 → 停在原地', wait(lambda: (cr(), x.get('pz'))[1], 12) and '讓給' in x['step'], x)
    while time.time() - t0 < 10: cr(); time.sleep(0.5)
    chk('讓很久也不放掉（10 秒 > 上限 4 秒）', x['st'] == 'run' and x.get('pz') and not x.get('cancel'), x)
    sc.set_boost(M, {'off': True}); cr('idle'); chk('別人做完 → 接著跑完', wait(lambda: x['st'] == 'done', 40), x)
sc.HOLD_DROP = 600.0

print('── E 先後：排在前面的功能先拿到顯示卡')
os.environ['AI_N'] = '8'; os.environ['FF_N'] = '20'
def order():
    H.__dict__['_hlp_j'] = {}; lk = H.__dict__.setdefault('_hlp_jl', threading.Lock()); H._hlp_cap = lambda: 100; H._hlp_usage = lambda: {'cpu': 65, 'gpu': 65}; lk.acquire(); W_ = []
    for k, n in (('jh', 'm1'), ('jh', 'm2'), ('ai', 'a1')): W_.append((n, job(k, name=n, ai=''))); time.sleep(0.15)
    time.sleep(2.5); lk.release(); [w[1][2].join(60) for w in W_]; return [n for _t, n in sorted((float(w[1][1].get('t1') or 9e18), w[0]) for w in W_)]
with Tk():
    o = order(); chk('預設：看動作的都做完才換 AI', o[-1] == 'a1' and set(o[:2]) == {'m1', 'm2'}, o)
    tier('TikLive/ai_dance@3060', 3); o = order(); chk('AI 調高：AI 先', o[0] == 'a1', o); tier('TikLive/ai_dance@3060', 2)
print('── E2 停在原地的不佔位子（按「先做」的那個功能進得來）')
def both(first, second, press, off_, n1=60, n2=8):
    """first 先跑起來 → second 送進來等 → 按下去 → second 先做完 → first 接著做完."""
    H.__dict__['_hlp_j'] = {}; H.__dict__['_hlp_jl'] = threading.Lock(); H.__dict__['_hlp_jl2'] = threading.Lock(); (T / 'ai.log').unlink(missing_ok=True); (T / 'ff.log').unlink(missing_ok=True)
    os.environ['AI_N'] = str(n1 if first == 'ai' else n2); os.environ['FF_N'] = '400' if first == 'jh' else '20'
    a = job(first, name='first', ai=''); wait(lambda: a[1]['st'] == 'run' and (a[1].get('pct') or a[1].get('lk'))); time.sleep(1.5); os.environ['AI_N'] = str(n2); os.environ['FF_N'] = '20'
    b = job(second, name='second', ai=''); time.sleep(2.5); blocked = b[1]['st'] == 'wait'; press(); tick()
    okb = wait(lambda: b[1]['st'] == 'done', 40); mid = (a[1]['st'], a[1].get('pz'), a[1].get('lkoff')); off_(); tick(); oka = wait(lambda: a[1]['st'] == 'done', 60)
    return blocked, okb, mid, oka, a[1], b[1]
nb = lambda: sc.set_boost(M, {'off': True}); bs = lambda a: (lambda: sc.set_boost(M, {'app': 'TikLive', 'action': a, 'machine': '3060', 'minutes': 30}))
with Tk():
    r = both('jh', 'ai', bs('ai_dance'), nb); chk('看動作在跑、按「先做 AI 看跳舞」→ AI 進得來、先做完', r[0] and r[1] and r[2] == ('run', 1, 1), r)
    chk('…取消先做：看動作從停的地方接著做完，一格都沒少', r[3] and len(r[4].get('res') or []) == 400 and not r[4].get('lkoff') and 'lk' not in r[4], (r[4].get('st'), len(r[4].get('res') or []))); r[4].pop('res', None)
    r = both('ai', 'jh', bs('motion'), nb); chk('反過來：AI 在跑、按「先做看動作」→ 看動作先做完，AI 再接著做完', r[0] and r[1] and r[3] and ln('ai.log') == 60, (r[:4], ln('ai.log')))
    r = both('ai', 'jh', lambda: hold('TikLive/ai_dance@3060'), lambda: hold('TikLive/ai_dance@3060', False)); chk('只停 AI：看動作不用等它放掉，馬上接著做', r[0] and r[1] and r[3], r[:4])
    chk('位子有還回去（下一件拿得到）', wait(lambda: H.__dict__['_hlp_jl'].acquire(False), 5)); H.__dict__['_hlp_jl'].release()
    # 做到一半的先接著做，不是排隊的先
    H.__dict__['_hlp_j'] = {}; os.environ['AI_N'] = '30'; a = job('ai', name='half'); wait(lambda: a[1].get('pct')); hold('TikLive/ai_dance@3060'); wait(lambda: a[1].get('lkoff'), 12); b = job('ai', name='new'); time.sleep(1)
    hold('TikLive/ai_dance@3060', False); wait(lambda: a[1]['st'] == 'done', 40); chk('放行：做到一半的先接著做完，後來的才開始', a[1]['st'] == 'done' and b[1].get('t1', 9e18) >= a[1].get('end', 0) - 1, (a[1], b[1])); wait(lambda: b[1]['st'] == 'done', 40)
    # 先停超過時間放掉：位子不會還兩次
    sc.HOLD_DROP = 3.0; H.__dict__['_hlp_j'] = {}; os.environ['AI_N'] = '200'; a = job('ai', name='drop'); wait(lambda: a[1].get('pct')); hold('TikLive/ai_dance@3060'); chk('先停太久放掉：不出錯、位子是空的', wait(lambda: a[1]['st'] == 'err', 25) and a[1]['msg'].startswith('🚦') and H.__dict__['_hlp_jl'].acquire(False), a[1]); H.__dict__['_hlp_jl'].release(); sc.HOLD_DROP = 600.0; hold('TikLive/ai_dance@3060', False)
    # 精華只剩 AI 那一半時按先做 YouTube／先停 AI：動作結果不丟
    H.__dict__['_hlp_j'] = {}; os.environ['AI_N'] = '40'; os.environ['FF_N'] = '20'; a = job('jh', name='tail', ai='1'); wait(lambda: a[1].get('kind2') == 'ai', 20); os.environ['AI_N'] = '6'; b = job('ai', name='yt'); b[1]['kind'] = 'aiurl'; time.sleep(1.5); bs('yt_old')(); tick()
    chk('精華只剩 AI 那一半、按「先做 YouTube」→ YouTube 進得來', wait(lambda: b[1]['st'] == 'done', 40) and a[1]['st'] == 'run', (a[1].get('step'), b[1])); nb(); tick()
    chk('…取消後精華做完：動作、AI 都在', wait(lambda: a[1]['st'] == 'done', 60) and len(a[1].get('res') or []) == 20 and isinstance(a[1].get('ai_res'), dict), (a[1].get('st'), a[1].get('tsp')))
rr = sc.ingest(M, {'v': 2, 'from': '3060', 'app': 'SortCut', 'ver': 'V1', 'idle_s': 9999, 'actions': [{'id': 'ai_brain', 'label': 'AI 大腦', 'kind': 'compute', 'state': 'run'}, {'id': 'dance', 'label': '跳舞分析', 'kind': 'compute', 'state': 'wait'}]})
sc.set_boost(M, {'app': 'SortCut', 'action': 'dance', 'machine': '3060', 'minutes': 30}); rr = sc.ingest(M, {'v': 2, 'from': '3060', 'app': 'SortCut', 'ver': 'V1', 'idle_s': 9999, 'actions': [{'id': 'ai_brain', 'label': 'AI 大腦', 'kind': 'compute', 'state': 'run'}, {'id': 'dance', 'label': '跳舞分析', 'kind': 'compute', 'state': 'wait'}]})
chk('讓給同一套的另一個功能：寫「讓給 跳舞分析」', rr['actions']['ai_brain']['why'] == '讓給 跳舞分析', rr['actions']); nb(); sc.ingest(M, {'v': 2, 'from': '3060', 'app': 'SortCut', 'ver': 'V1', 'idle_s': 9999, 'actions': [{'id': 'ai_brain', 'label': 'AI 大腦', 'kind': 'compute', 'state': 'idle'}, {'id': 'dance', 'label': '跳舞分析', 'kind': 'compute', 'state': 'idle'}]})
st(enabled=False)
with Tk(): o = order(); chk('調度關著：三件都有做完（誰先等到誰先）', set(o) == {'m1', 'm2', 'a1'} and all(v.get('st') == 'done' for v in H.__dict__['_hlp_j'].values()), o)
st(enabled=True)

print('── F 1060 的線')
CF = {'on': True, 'ai': True, 'sgoff94': 1, 'yt51': 1, 'vg15_sid': 1, 'hloff111': 1, 'vec_from': 1, 'copy8763': 1, 'redo8179': 1, 'oth_bf': time.time(), 'sing_pri_v': 9}
M._jh_cfg = lambda: CF; M.__dict__['_rd_tk'] = time.time(); M._jh_sing_ai_on = lambda: False; M._jh_sgu = lambda: set(); M._jh_sing_hold = lambda: None; M._jh_focus = lambda: 0; M._hlp_ai_sing_cands = lambda: []
M._noai = lambda: set(); M._jh_pz = lambda: set(); M._jh_ai_p = lambda sid: T / 'none' / str(sid); M._jh_ai_apply = lambda *a, **k: None; M._jh_ai_yt_items = lambda *a: 0; M._jh_brain = lambda: {}
M._jh_load = lambda k, d=None: d if d is not None else {}; M._jh_load_any = lambda p, d: d; M._edit_scan = lambda fresh=False: {}; M._jh_ed_p = lambda: T / 'ed'; M.video_root = lambda: T; M.__class__.EDIT_LIB = 'ALL_EDIT'; M.AI_WANT = (1,)
M._hlp_ping = lambda fresh=False: M.__dict__['_hlp_pc'][1]; PEND = [False]; M._hlp_jh_pending = lambda: PEND[0]
M._hlp_ai_cands = lambda loc: [(9, 1, 'u1', ['f']), (8, 2, 'u2', ['f'])] if loc else [(7, 11, 'u3', None), (6, 12, 'u4', None)]
did = []; hook = [None]
def ra(fs, sid, u): did.append(('local', sid)); hook[0] and hook[0](); return True
def ry(sid, u): did.append(('yt', sid)); hook[0] and hook[0](); return True
M._hlp_remote_ai = ra; M._hlp_ai_yt = ry
def lane(): did.clear(); M.__dict__.setdefault('_hlp_s', {}).pop('ai_ytc', None); M.__dict__['_hlp_al_run'] = True; M._hlp_ai_lane(); return list(did), M.__dict__['_hlp_s'].get('ai_why')
A = [('local', 1), ('local', 2)]; Y = [('yt', 11), ('yt', 12)]
r = lane(); chk('預設：先做本地、再做 YouTube', r[0] == A + Y, r)
hold('TikLive/ai_dance@3060'); r = lane(); chk('停「AI 看跳舞」→ 只做 YouTube，畫面寫原因', r[0] == Y and '先停' in r[1] and 'AI 看跳舞' in r[1], r); hold('TikLive/ai_dance@3060', False)
hold('TikLive/yt_old@3060'); r = lane(); chk('停「YouTube 舊場次」→ 只做本地', r[0] == A and 'YouTube 舊場次' in r[1], r); hold('TikLive/yt_old@3060', False)
tier('TikLive/yt_old@3060', 3); r = lane(); chk('YouTube 調高 → 先做 YouTube', r[0] == Y + A, r); tier('TikLive/yt_old@3060', 2)
PEND[0] = True; r = lane(); chk('有新下播的要看動作：AI 照舊先讓', r[0] == [] and '先讓新下播' in r[1], r)
tier('TikLive/ai_dance@3060', 3); r = lane(); chk('你把 AI 調到看動作前面 → 不讓了（YouTube 沒調，照舊讓）', r[0] == A and '先讓新下播' in r[1], r); tier('TikLive/ai_dance@3060', 2); PEND[0] = False
hook[0] = lambda: (hook.__setitem__(0, None), tier('TikLive/yt_old@3060', 3)); r = lane(); chk('做到一半你改了順序 → 這一場做完就重新排', r[0] == [('local', 1)] and '重新排' in r[1], r); tier('TikLive/yt_old@3060', 2)
chk('線停的時候旗標有放開（下一分鐘會再開）', M.__dict__['_hlp_al_run'] is False)
# 每分鐘開線
opened = []; M._hlp_stt_lane = lambda: opened.append('stt'); M._hlp_jh_lane = lambda: opened.append('jh'); M._hlp_ai_lane_start = lambda i: opened.append('ai'); app._stt_state = lambda: {'bq2': [1], 'mq2': []}; M.__dict__['_hlp_peer_run'] = True
def lt():
    opened.clear(); [M.__dict__.pop(k, None) for k in ('_hlp_sl_run', '_hlp_jl_run', '_hlp_al_run', '_hlp_lane_chk')]; M._hlp_lane_tick(); wait(lambda: not M.__dict__.get('_hlp_lane_chk'), 3); time.sleep(0.2); return sorted(opened)
chk('都沒停：三條線都開', lt() == ['ai', 'jh', 'stt'], opened)
hold('TikLive/motion@3060'); chk('看動作先停：不開那條；字幕、AI 照開', lt() == ['ai', 'stt'], opened); w1, w2 = M._hlp_why(); chk('畫面寫為什麼閒著', '看動作' in w2 and '先停' in w2 and '先停' not in w1, (w1, w2)); hold('TikLive/motion@3060', False)
hold('TikLive/stt@3060'); chk('字幕先停：不開那條', lt() == ['ai', 'jh'], opened); chk('字幕的原因', '轉字幕' in M._hlp_why()[0], M._hlp_why()); hold('TikLive/stt@3060', False)
# 4080 YouTube
P4 = h2.P(M); P4.__dict__['_hlp_ping'] = lambda fresh=False: {'nm': '4080', 'role': 'helper', 'jh': True, 'stt': True, 'ai': {'ok': True, 'ver': '9.9.9', 'have': True}}; ln4 = []; P4.__dict__['_ai_lane'] = lambda *a: ln4.append(a); P4.__dict__['_stt_auto'] = lambda i: None; P4.__dict__['_hlp_ai_lane_start'] = lambda i: None
def yt():
    ln4.clear(); [P4.__dict__.pop(k, None) for k in ('_y1', '_y2')]; s_ = time.sleep; h2.time = types.SimpleNamespace(**{**vars(time), 'sleep': lambda s: None}); P4._yt_tick(); h2.time = time; s_(0.2); return len(ln4), P4.__dict__['_hlp_s'].get('yt_why')
hold('TikLive/yt_old@4080'); r = yt(); chk('4080 的 YouTube 先停：不開線、寫原因', r[0] == 0 and '4080 幫手' in r[1] and '先停' in r[1], r)
hold('TikLive/yt_old@4080', False); r = yt(); chk('放行：兩條線都開', r[0] == 2, r)
for k in ('_ai_lane',): P4.__dict__.pop(k)
hold('TikLive/yt_old@4080'); P4.__dict__['_y1'] = True; P4._ai_lane(False, '_y1'); chk('已經在跑的線：下一場之前就停', P4.__dict__['_y1'] is False); hold('TikLive/yt_old@4080', False)
# 片段、初剪
for x_, k_ in ((M._jh_brain_todo, 'clip_ai'), (M._jh_ed_todo, 'ai_dance')): pass
M._jh_load = lambda k, d=None: {'a': {'id': 'a', 'k': 'dance', 'f': '/x/a.mp4', 'made': 1}} if k == 'items' else (d if d is not None else {})
chk('AI 看片段：平常有得做', len(M._jh_brain_todo()) == 1); hold('TikLive/clip_ai@3060'); chk('AI 看片段先停 → 清單是空的（不會被記成失敗）', M._jh_brain_todo() == []); hold('TikLive/clip_ai@3060', False)
# 唱歌
CAL = []; sl.auto_cands = lambda win, fresh=False: CAL.append(1) or []
hold('TikLive/sing@3060'); sl.auto_next(M); chk('聽唱歌先停：不派新的', CAL == []); hold('TikLive/sing@3060', False); sl.auto_next(M); chk('放行：照常找下一場', CAL == [1])
print('── G ⚡ 先做 TikLive 自己的功能：馬上有反應')
bo_ = lambda a, m='3060', app_='TikLive': (sc.set_boost(M, {'app': app_, 'action': a, 'machine': m, 'minutes': 30} if a else {'app': app_, 'minutes': 30}), tick())
bo_('yt_old'); chk('先做 3060 的 YouTube：認得；4080 的不算', sc.boosted(M, 'yt_old') and not sc.boosted(M, 'ai_dance') and not sc.boosted(P4, 'yt_old'))
bo_(None); chk('整套 TikLive 先做：不算單一功能', not any(sc.boosted(M, a) for a in ('yt_old', 'ai_dance', 'stt'))); bo_('dance', app_='SortCut'); chk('別套的先做：不算', not sc.boosted(M, 'yt_old'))
bo_('yt_old'); st(enabled=False); chk('調度關著：不算', not sc.boosted(M, 'yt_old')); st(enabled=True); sc.cfg(M)['boost']['until'] = time.time() - 1; chk('時間到：不算', not sc.boosted(M, 'yt_old')); nb(); tick()
CL_ = h2.state(M)['_claim']; CL_.clear(); S_ = M.__dict__['_hlp_s']; M._jh_brain_todo = lambda: [{'id': 'p1'}, {'id': 'p2'}]; M._jh_brain_one = lambda x: did.append(('clip', x['id'])) or True
def ex(now={'sid': 1, 'src': '這台'}, al=True):
    did.clear(); S_['ai_now'] = now; S_.pop('ai_ytc', None); S_.pop('yt_off', None); M.__dict__['_hlp_al_run'] = al; M.__dict__['_hlp_xl'] = True; h2.extra(M); return list(did)
chk('沒按先做：不另外開', ex() == [] and M.__dict__['_hlp_xl'] is False)
bo_('yt_old'); r = ex(); chk('AI 線手上是本地的、按先做 YouTube → 另外開一條先做 YouTube', r == Y and not CL_, r)
chk('主線手上就是 YouTube → 不用另外開', ex({'sid': 11, 'src': 'YouTube'}) == []); chk('主線沒在跑 → 不用另外開（主線會自己照順序）', ex(al=False) == [])
CL_[11] = time.time(); chk('4080 正在做的那一場不重複', ex() == [('yt', 12)]); CL_.clear()
hook[0] = lambda: (hook.__setitem__(0, None), nb(), tick()); chk('做完一場時取消了先做 → 不再接下一場', ex() == [('yt', 11)])
bo_('ai_dance'); r = ex({'sid': 11, 'src': 'YouTube'}); chk('主線手上是 YouTube、按先做 AI 看跳舞 → 先做本地的', r == A, r); chk('主線手上那一場不重複做', ex({'sid': 1, 'src': 'YouTube'}) == [('local', 2)])
bo_('clip_ai'); chk('按先做 AI 看片段', ex() == [('clip', 'p1'), ('clip', 'p2')])
S_['yt_off'] = time.time() + 999; bo_('yt_old'); did.clear(); S_['ai_now'] = {'sid': 1, 'src': '這台'}; M.__dict__['_hlp_al_run'] = True; h2.extra(M); chk('YouTube 正在休息（被擋）：按先做也不硬抓', did == [], did); S_.pop('yt_off')
# 每分鐘那一下會不會開
XX = []; ex0 = h2.extra; h2.extra = lambda w: XX.append(w) or w.__dict__.__setitem__('_hlp_xl', False)
def lt2(al=True): XX.clear(); M.__dict__.pop('_hlp_xl', None); M.__dict__['_hlp_al_run'] = al; M.__dict__['_hlp_sl_run'] = M.__dict__['_hlp_jl_run'] = True; M._hlp_lane_tick(); wait(lambda: XX, 1); return len(XX)
chk('每分鐘檢查：按了先做就開（三條線都在跑也會開）', lt2() == 1); nb(); tick(); chk('沒按就不開', lt2() == 0); h2.extra = ex0
for k in ('_hlp_al_run', '_hlp_sl_run', '_hlp_jl_run'): M.__dict__[k] = False
# 轉字幕：平常 6 場以上才請 3060，按先做就有一場也送
SQ = {'bq2': [{'sid': 5, 'u': 'u', 'name': 'n'}], 'lock': threading.Lock(), 'hist': []}; app._stt_state = lambda: SQ; M._stt_lanes = lambda: LN; LN = {}; M._stt_busy = lambda: set(); M._nc = lambda: (); M._stt_job = lambda sid, ctx: did.append(('stt', sid)) or 3
did.clear(); M._hlp_stt_worker('hlp', [0]); chk('平常排不到 6 場：不送', did == []); bo_('stt'); M._hlp_stt_worker('hlp', [0]); chk('按先做「轉字幕」：有一場就送', did == [('stt', 5)], did); nb(); tick()
# 唱歌：被調度叫停的 AI 不能再叫唱歌等它
sl.a_exe = lambda w: V / 'fakeai.py'; H.SB_DIR = T / 'pd' / 'SortCut'; (T / 'pd' / 'TikLive').mkdir(parents=True, exist_ok=True); H._hlp_cap = lambda: 80; osr = sl.os
class OS_:
    name = 'nt'
    def __getattr__(s, k): return getattr(osr, k)
sl.os = OS_(); H.__dict__['_sing_fake'] = 1; sb0 = sc._sing_busy; sc._sing_busy = lambda w: w is H
def ctl(age):
    H.__dict__.pop('_slab_a', None); H.__dict__['_hlp_ai_on'] = time.time() - age; f = T / 'pd' / 'TikLive' / 'sing_ctl.json'; f.unlink(missing_ok=True); sl.a_ctl(H); wait(lambda: f.exists(), 3); time.sleep(0.05); return json.loads(f.read_text())
tick(); z = ctl(1); chk('平常：跳舞在看，唱歌先等（照舊）', z['pause'] == 1 and '跳舞' in z['why'], z); tier('TikLive/sing@3060', 3); z = ctl(1); chk('你把聽唱歌調到看跳舞前面：不用等', z['pause'] == 0, z); tier('TikLive/sing@3060', 2)
bo_('sing'); z = ctl(1); chk('按先做聽唱歌：不用等', z['pause'] == 0, z); nb(); hold('TikLive/sing@3060'); z = ctl(99); chk('聽唱歌按先停：工人停、寫原因', z['pause'] == 1 and '效能調度' in z['why'], z); hold('TikLive/sing@3060', False); z = ctl(99); chk('放行：工人接著跑', z['pause'] == 0, z)
os.environ['AI_N'] = '200'; H.__dict__['_hlp_j'] = {}
with Tk():
    a = job('ai', name='s'); wait(lambda: a[1].get('pct')); hold('TikLive/ai_dance@3060'); wait(lambda: a[1].get('pz'), 12); time.sleep(3); t1 = H.__dict__['_hlp_ai_on']; time.sleep(2.5); chk('AI 被停著的時候：不再說「跳舞在看」', H.__dict__['_hlp_ai_on'] == t1); a[1]['cancel'] = True; wait(lambda: a[1]['st'] == 'err', 10); hold('TikLive/ai_dance@3060', False)
sl.os = osr; sc._sing_busy = sb0
s = sc.log_line(M); chk('LOG 那一行：沒有單獨設定時不囉嗦', '按了先停的功能' not in s); hold('TikLive/sing@3060'); tier('SortCut/dance@3060', 3); s = sc.log_line(M)
chk('LOG 那一行：寫出哪些功能按了先停、哪些單獨調過', '按了先停的功能：TikLive/sing@3060' in s and 'SortCut/dance@3060=3' in s, s)
print('全部通過' if ok else '★ 有失敗'); os._exit(0 if ok else 1)
