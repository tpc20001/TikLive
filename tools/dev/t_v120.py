# V1.6.17 💃 B03 跳舞實驗室：1060 列片段、派工作、給聲音 → 3060 真的工人（singlab_core）算指紋、分組 → 1060 收結果、照你按的改
import numpy as np, numpy.random, numpy.fft    # 要在 load.py 前面：主程式裡沒有 numpy（load.py 會換成假的），只有 3060 的工人和這支測試在用
import sys; sys.path.insert(0, '/home/claude/hx2/b03'); import synth as Y; _NP = {k: v for k, v in sys.modules.items() if k.split('.')[0] == 'numpy'}
exec(open('/home/claude/hx2/load.py').read())
import json, os, re, shutil, subprocess, tempfile, threading, time, types, io, urllib.parse
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:900], flush=True)
T = Path(tempfile.mkdtemp()); PD = T / 'pd'; os.environ['ProgramData'] = str(PD); (PD / 'TikLive').mkdir(parents=True); app.__dict__['PACKAGE_ROOT'] = T
SM = app._side_module; DL = SM('dancelab'); SL = SM('singlab'); SC = SM('sched'); SRR = 11025
app.__dict__['_run_low_io'] = lambda cmd, timeout=None, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, governed=True, **kw: subprocess.run(cmd, stdout=stdout, stderr=stderr, timeout=timeout)
# ---- 假的場次：真的 MP4（有畫面、有聲音）----
MU = [Y.music(700 + i, 40) for i in range(4)]; LOGS = []
def sess(p, dur, put):
    x = np.random.default_rng(len(str(p))).standard_normal(int(dur * SRR)).astype(np.float32) * 0.002
    for at, m, a, b, sd, vdb in put: y = Y.take(m, a, b, sd, snr=14, vdb=vdb, frac=False) if m is not None else (Y.voice(sd, b - a) * 0.1); i = int(at * SRR); x[i:i + len(y)] += y[:len(x) - i].astype(np.float32)
    w = T / 'a.wav'; import wave
    with wave.open(str(w), 'wb') as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(SRR); f.writeframes(Y.pcm(x).tobytes())
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', f'color=c=red:s=64x112:r=10:d={dur}', '-i', str(w), '-c:v', 'libx264', '-preset', 'ultrafast', '-g', '40', '-c:a', 'aac', '-ar', '44100', '-b:a', '96k', '-shortest', str(p)], check=True); return p
F1 = sess(T / 's1.mp4', 200, [(20, MU[0], 0, 30, 1, None), (80, MU[1], 0, 28, 2, 3), (130, MU[2], 0, 25, 3, None), (165, None, 0, 20, 4, None)])
F2 = sess(T / 's2.mp4', 200, [(15, MU[0], 5, 35, 11, 4), (60, MU[1], 2, 30, 12, None), (110, MU[0], 0, 25, 13, None), (150, MU[3], 0, 30, 14, None)])
F3 = sess(T / 's3.mp4', 120, [(30, MU[1], 0, 26, 21, 2), (70, MU[0], 3, 33, 22, None)])
I = {}
def it(sid, t, d, **k): i = f'{len(I):04x}'; I[i] = dict({'id': i, 'k': 'dance', 'u': 'amy', 'sid': sid, 't': float(t), 'd': float(d), 'f': str(T / 'gone' / f'{i}.mp4'), 'sc': .8}, **k); return i
O = 7.0                                                                         # 第 2 場：影片從開播後第 7 秒才開始錄
it(101, 20, 30); it(101, 80, 28); it(101, 130, 25); it(101, 165, 20); it(102, 15 + O, 30); it(102, 60 + O, 28); it(102, 110 + O, 25, fav=1); it(102, 150 + O, 30)
it(9500003, 30, 26, f='yt:AAAAAAAAAAA@30'); it(9500003, 70, 30, f='yt:AAAAAAAAAAA@70')
it(101, 21, 28); it(101, 60, 3); it(101, 190, 8, hid=1); it(101, 191, 8, fb=-1); it(101, 192, 8, k='sing'); it(102, 5, 9, **{'del': 1}); it(103, 10, 20, u='bob'); it(102, 185 + O, 6); it(102, 192.5 + O, 5.5)
W0 = 1.76e9
def mk(helper=False):
    w = object.__new__(app.MainWindow); w._wd_log = LOGS.append; w._jh_log = LOGS.append; w._hlp_role = lambda: helper; w.streamer_names = {'amy': '艾咪', 'bob': '小寶'}; w._others = lambda: {}; w.SB_DIR = PD / 'SharedBudget'
    w._jh_load = lambda k, d: I if k == 'items' else d; w._vb_index = lambda fresh=False: {101: [str(F1)], 102: [str(F2)]}; w._yt_linkmap = lambda: {9500003: [(0.0, 'https://youtu.be/AAAAAAAAAAA', 1)]}
    w._web_db = lambda sql, a=(): [(101, '2026-01-01T00:00:00', W0), (102, '2026-01-02T00:00:00', W0 + 9e4), (9500003, '2025-01-02T00:00:00', W0 - 9e6)] if 'live_start_epoch' in sql else [('amy',)]
    w._web_replay_files = lambda sid: (0, [{'path': str({101: F1, 102: F2}[sid]), 'kind': 'video'}], [{'f': 0, 'start': 0.0 if sid == 101 else O, 'end': 200.0 + (0 if sid == 101 else O), 'off': 0.0}]) if sid in (101, 102) else (0, [], [])
    w._jh_path = lambda i: None; w._experiment_ffmpeg = lambda: 'ffmpeg'; w._is_ssd_path = lambda p: True; w._sid_label = lambda s: f'#{s}'; w._hlp_base = lambda: ''; w._sg2_users = lambda: set(); w._jh_cfg = lambda: {'on': False}
    w._phone_send = lambda s, code, b, ct='', **k: s.__dict__.update(code=code, raw=b if isinstance(b, bytes) else b.encode()); w._web_send_file = lambda s, p, ct, touch=True, **k: s.__dict__.update(raw=Path(p).read_bytes(), touch=touch); return w
M = mk(); YT = []; DL._yturl = lambda win, v: (YT.append(v), str(F3))[1]
A = types.SimpleNamespace(_send=lambda w, s, o: s.__dict__.update(out=json.loads(json.dumps(o))), _bg=lambda w, s, f: s.__dict__.update(out=json.loads(json.dumps(f()))), _body=lambda b: json.loads(b))
KEY = SL.cfg(M)['key']; REQ = []; down = [0]
class Hub:                                                                      # 真的路由（鑰匙、編號檢查都走過），只是不經過網路
    b = 'x'
    def req(s, path, data=None, tmo=20, raw=False):
        if down[0]: raise OSError('斷線')
        n, _, qs = path.partition('?'); q = {k: v for k, v in urllib.parse.parse_qsl(qs)}; k = types.SimpleNamespace(_hdr={'x-lab-key': KEY}); REQ.append(n)
        SL.route(M, k, 'POST' if data is not None else 'GET', 'lab/w/' + n, q, json.dumps(data).encode() if data is not None else b'', A)
        if raw: return io.BytesIO(k.raw)
        return k.out if hasattr(k, 'out') else json.loads(k.raw)
import importlib.util as iu
def core():
    sys.modules.update(_NP)
    sp = iu.spec_from_file_location('core_t', APP + '/singlab_core.py'); m = iu.module_from_spec(sp); sp.loader.exec_module(m); m.shutil = types.SimpleNamespace(rmtree=shutil.rmtree, copyfileobj=shutil.copyfileobj, disk_usage=lambda p: types.SimpleNamespace(free=9e11)); m.time = types.SimpleNamespace(**{k: getattr(time, k) for k in ('time', 'strftime', 'localtime')}, sleep=lambda s: time.sleep(min(s, .05) if s < 20 else s)); return m
C = core(); chk('算法版本兩邊一樣', C.DFP_VER == DL.FPV and C.DGR_VER == DL.GRV and C.DAL_VER == DL.ALV)
END = [0]; RET = []
def agent():
    while not END[0]: RET.append(C.agent_main({'hub': Hub(), 'cfg': {'ff': 'ffmpeg'}, 'data': str(T / 'w3060'), 'sha': SL.core()['sha'], 'ver': '1', 'quit': lambda: END[0]}))
def wait(f, sec=60):
    t = time.time()
    while time.time() - t < sec:
        if f(): return True
        time.sleep(.05)
    return False
# ---- 選主播 ----
H = DL.hosts(M)['L']; chk('只列有跳舞片段的', [(x['u'], x['n']) for x in H] == [('amy', 13), ('bob', 1)], H)
chk('還沒選：頁面不會壞', DL.info(M)['u'] == '' and not DL.do(M, {'op': 'start'})['ok']); chk('沒有片段的不給選', not DL.do(M, {'op': 'pick', 'u': 'zoe'})['ok']); DL.do(M, {'op': 'pick', 'u': 'amy'})
c = DL.clips(M, 'amy'); chk('片段：重疊的一份、太短的不收、👎藏起來刪掉的不收、不到 2 秒的接起來', len(c['L']) == 11 and c['short'] == 1 and c['dup'] == 1 and [z['d'] for z in c['L'] if z.get('j')] == [13.0], [(z['k'], z['d'], z.get('j')) for z in c['L']])
chk('編號＝場次_秒數', c['K']['101_20']['sid'] == 101 and '102_22' in c['K']); i_ = DL.info(M); chk('按開始以前不派工作', DL.nxt(M) is None and i_['n'] == 11 and i_['yt'] == 2 and i_['lo'] == 9 and i_['on'] == 0, i_)
chk('標 ⭐ 的先、YouTube 的最後', [z['k'] for z in DL.todo(M, 'amy')[0]][0] == '102_117' and {z['k'] for z in DL.todo(M, 'amy')[0][-2:]} == {'9500003_30', '9500003_70'})
# ---- V1.6.25 兩台一起分 ----
DL.cfg(M)['on'] = 1; b0 = DL.BATCH; DL.BATCH = 4; j1 = DL.nxt(M); j2 = DL.nxt(M, '4080', [j1]); j3 = DL.nxt(M, '4080', [dict(j1, clips=[{'k': z['k']} for z in DL.clips(M, 'amy')['L']])]); k1 = {z['k'] for z in j1['clips']}; H2_ = SM('hlp2'); hp = H2_.P; H2_.P = lambda w: types.SimpleNamespace(far=lambda: False); j4 = DL.nxt(M, '4080', [j1]); H2_.P = hp; DL.BATCH = b0; DL.cfg(M)['on'] = 0
chk('兩台一起分：不會算到同一段；4080 在外面不拿 YouTube 的', len(k1) == 4 and j4 and not k1 & {z['k'] for z in j4['clips']} and j3 is None and all(not z['k'].startswith('9500003') for z in (j2 or {'clips': []})['clips']), (j1, j2, j3, j4))
# ---- 3060 真的跑 ----
DL.do(M, {'op': 'start'}); th = threading.Thread(target=agent, daemon=True); th.start(); chk('做得完', wait(lambda: DL.info(M).get('done') or DL.cfg(M).get('err'), 90) and not DL.cfg(M).get('err'), (DL.info(M), LOGS[-5:]))
i_ = DL.info(M); chk('數字：11 段都算好、只有講話的分得出來', i_['fp'] == 11 and i_['bad'] == 0 and i_['left'] == 0, i_)
G_ = {frozenset(k for k in dict.fromkeys(m[0] for m in z['M'])) for z in DL.final(M, 'amy')}; WANT = {frozenset(('101_20', '102_22', '102_117', '9500003_70')), frozenset(('101_80', '102_67', '9500003_30'))}; chk('同一段音樂的歸成一組、其他不成組', G_ == WANT, G_)
def off(z, k): return next(m[1] for m in z['M'] if m[0] == k)
z = next(z for z in DL.final(M, 'amy') if '101_20' in {m[0] for m in z['M']}); r = off(z, '102_22') - off(z, '101_20'); r2 = off(z, '9500003_70') - off(z, '101_20'); chk('順便知道差幾秒（5 秒、3 秒；誤差不到 0.05 秒）', abs(r - 5) < .05 and abs(r2 - 3) < .05, (r, r2))
AL = DL.dat(M, 'amy', 'aln')['G']; g_ = DL.group(M, z['id']); o_ = {x['k']: x for x in g_['L']}; d1 = o_['102_22']['o'] - o_['101_20']['o']; d2 = o_['102_117']['o'] - o_['101_20']['o']; d3 = o_['9500003_70']['o'] - o_['101_20']['o']; print('   對拍', round(d1 - 5, 4), round(d2, 4), round(d3 - 3, 4), {k: x['aq'] for k, x in o_.items()}, g_['bpm'])
chk('對到同一拍：誤差不到半格畫面（17 毫秒）', abs(d1 - 5) < .017 and abs(d2) < .017 and abs(d3 - 3) < .017 and all(x['aq'] >= 20 for x in o_.values()), o_); chk('拍子找得到', len(g_['bt']) > 20 and 80 < g_['bpm'] < 175, g_['bpm']); chk('頁面數字', DL.info(M)['al']['ok'] == 5 and DL.info(M)['al']['left'] == 0, DL.info(M)['al'])
chk('聲音留在 3060：對拍子不用再跟 1060 拿', REQ.count('dl/aud') <= 14, REQ.count('dl/aud'))
chk('YouTube 那兩段只問一次網址', len(YT) <= 2 and set(YT) == {'AAAAAAAAAAA'}, YT); p = DL.udir(M, 'amy'); tx = ''.join(f.read_text(encoding='utf-8') for f in p.iterdir()); chk('存的資料沒有路徑、檔名、網址', str(T) not in tx and '.mp4' not in tx and 'http' not in tx); chk('紀錄也沒有', not any(str(T) in str(l) or 'http' in str(l) for l in LOGS), LOGS)
n0 = REQ.count('dl/aud'); time.sleep(1); chk('做完就不再問', REQ.count('dl/aud') == n0 and SL.L(M)['cur'] is None); chk('全部只用 CPU：沒說在用顯示卡', not (PD / 'TikLive' / 'singlab.json').exists()); chk('做完的小檔寫沒在忙', json.loads((PD / 'TikLive' / 'dlab.json').read_text())['busy'] is False)
# ---- 新片段只算新的 ----
gid = z['id']; DL.do(M, {'op': 'name', 'g': gid, 'v': '貓步'}); it(101, 110, 12); it(9500003, 5, 12, f='yt:AAAAAAAAAAA@5'); DL.S(M)['c'].clear(); chk('有新片段：自己接著算、只算新的', wait(lambda: DL.info(M).get('done') and DL.info(M)['fp'] == 13, 30) and REQ.count('dl/aud') - n0 <= 4, (REQ.count('dl/aud') - n0, DL.info(M)))
z = next(z for z in DL.final(M, 'amy') if '101_20' in {m[0] for m in z['M']}); chk('重新分組：編號、名字不變', z['id'] == gid and z['nm'] == '貓步', (z['id'], gid))
# ---- 你按的 ----
g2 = next(q for q in DL.final(M, 'amy') if '101_80' in {m[0] for m in q['M']})['id']; r = DL.do(M, {'op': 'out', 'g': gid, 'k': '102_117'}); chk('拿出去', r['ok'] and '102_117' not in {m[0] for q in DL.final(M, 'amy') for m in q['M']})
DL.do(M, {'op': 'lv', 'v': 1}); chk('調嚴 → 重新分組，拿出去的不會回來', wait(lambda: DL.info(M).get('done') and DL.info(M)['glv'] == 1, 30) and '102_117' not in {m[0] for q in DL.final(M, 'amy') for m in q['M']}, DL.info(M))
r = DL.do(M, {'op': 'join', 'g': g2, 'b': gid}); F = DL.final(M, 'amy'); chk('手動併：留多的那組、名字留著', r['ok'] and len([q for q in F if q['id'] in (gid, g2)]) == 1 and any(q['nm'] == '貓步' for q in F), F); jg = next(q for q in F if q['mg']); chk('併進來的還不知道差幾秒', any(m[1] is None for m in jg['M'])); DL.do(M, {'op': 'unjoin', 'g': jg['id']}); chk('拆得回來', {gid, g2} <= {q['id'] for q in DL.final(M, 'amy')})
DL.do(M, {'op': 'like', 'g': g2, 'v': 1}); chk('喜歡的排最前面', DL.final(M, 'amy')[0]['id'] == g2); DL.do(M, {'op': 'like', 'g': g2, 'v': 0})
DL.do(M, {'op': 'drop', 'k': '101_20', 'on': 1}); chk('不要的片段：哪裡都不出現', '101_20' not in {m[0] for q in DL.final(M, 'amy') for m in q['M']} and DL.info(M)['x'] == 1 and DL.table(M, 'x', 0)['n'] == 1); wait(lambda: DL.info(M).get('done'), 30); DL.do(M, {'op': 'drop', 'k': '101_20', 'on': 0}); wait(lambda: DL.info(M).get('done'), 30); chk('放回來：不用重算指紋', '101_20' in {m[0] for q in DL.final(M, 'amy') for m in q['M']})
g_ = DL.group(M, gid); r = DL.do(M, {'op': 'adj', 'g': gid, 'k': '102_22', 'v': .066}); x1 = next(x for x in DL.group(M, gid)['L'] if x['k'] == '102_22'); x0 = next(x for x in g_['L'] if x['k'] == '102_22'); chk('手動微調：記住', r['ok'] and abs(x1['o'] - x0['o'] - .066) < .001 and x1['aj'] == .066, (x0, x1)); DL.do(M, {'op': 'adj', 'g': gid, 'k': '102_22', 'v': 0})
chk('一組點進去', g_['ok'] and g_['L'][0]['ref'] == 1 and all(x['lb'] and x['w'] for x in g_['L']), g_); chk('清單分頁', DL.table(M, 'all', 0)['n'] == DL.info(M)['n'] and DL.table(M, 'one', 0)['ok'] and DL.table(M, 'no', 0)['ok'])
AU = DL.dat(M, 'amy', 'aln'); AU['G'].pop(str(g2), None); n2 = REQ.count('dl/aud'); chk('只有那一組重對、不用重新拿聲音', wait(lambda: str(g2) in DL.dat(M, 'amy', 'aln')['G'] and DL.info(M).get('done'), 20) and REQ.count('dl/aud') == n2, REQ.count('dl/aud') - n2)
json.dump({'info':DL.info(M),'hosts':DL.hosts(M),'group':DL.group(M,gid),'all':DL.table(M,'all',0),'one':DL.table(M,'one',0),'no':DL.table(M,'no',0),'x':DL.table(M,'x',0)},open('/tmp/dl_real.json','w'),ensure_ascii=False)
# ---- 停、斷線、壞掉 ----
OA = DL.audio; gate = threading.Event(); SEE = []
def slow(w, k): SEE.append(k); return OA(w, k) if gate.is_set() or len(dict.fromkeys(SEE)) <= 3 else {'wait': 1, 'msg': '1060 在抽聲音'}
DL.audio = slow; DL.dat(M, 'amy', 'meta').clear(); DL.dsave(M, 'amy', 'meta'); chk('正在算的時候：頁面有進度', wait(lambda: (DL.info(M).get('run') or {}).get('nn') and '段' in DL.info(M)['run']['msg'], 20), DL.info(M)); wait(lambda: '第 ' in str((DL.info(M).get('run') or {}).get('msg')) and not str((DL.info(M).get('run') or {}).get('msg')).startswith('第 1／'), 20)
DL.do(M, {'op': 'stop'}); chk('按停：很快就停、做好的留著', wait(lambda: not SL.lab_runs(M) and not SL.L(M)['dl_fin'].is_alive(), 15) and 0 < DL.info(M)['fp'] <= 4 and not DL.info(M)['on'], DL.info(M)); n1 = DL.info(M)['fp']; time.sleep(.6); chk('停著就不派', not SL.lab_runs(M))
gate.set(); down[0] = 1; time.sleep(.4); DL.do(M, {'op': 'start'}); time.sleep(.4); down[0] = 0; chk('斷線再接上：接著做完', wait(lambda: DL.info(M).get('done'), 60) and DL.info(M)['fp'] == 13, DL.info(M)); DL.audio = OA
fp = DL._fps(M, 'amy'); L_ = fp.read_text().splitlines(); fp.write_text('\n'.join(['{壞掉'] + [l for l in L_ if '"101_80"' not in l]) + '\n'); shutil.rmtree(T / 'w3060' / 'dlab'); DL.S(M)['d'][DL.uh('amy')]['grp'] = {}; chk('指紋檔壞掉一段：只重算那一段', wait(lambda: DL.info(M).get('done') and DL.info(M)['ng'] >= 2, 40) and any('重算' in str(l) for l in LOGS), (DL.info(M), LOGS[-4:]))
F1.rename(T / 'moved.mp4'); m_ = DL.dat(M, 'amy', 'meta'); DL.S(M)['aud'].clear(); m_.pop('101_130'); chk('影片不見了：寫原因、不卡住其他的', wait(lambda: (m_.get('101_130') or {}).get('err'), 20) and '不在' in m_['101_130']['err'], m_.get('101_130')); (T / 'moved.mp4').rename(F1)
chk('試三次就不再試；按開始會再給一次機會', not DL.dead(DL.clips(M, 'amy')['K']['101_130'], m_['101_130']) and DL.dead(DL.clips(M, 'amy')['K']['101_130'], dict(m_['101_130'], **{'try': 3}))); DL.S(M)['aud'].clear(); DL.do(M, {'op': 'start'}); chk('再按開始就補上', wait(lambda: DL.info(M).get('done') and DL.info(M)['bad'] == 0, 30), DL.info(M))
# ---- 效能調度 ----
SC_off = SC.off; SC.off = lambda w, i: '🚦 效能調度按了「先停」：3060 幫手的跳舞實驗室' if i == 'dance_lab' else ''; m_.pop('101_130', None); time.sleep(.5); chk('調度按先停：不派、頁面寫原因', SL.L(M)['cur'] is None and '先停' in DL.info(M)['why'], DL.info(M)['why']); SC.off = SC_off; chk('放行就接著做', wait(lambda: DL.info(M).get('done'), 30))
js_ = lambda **k: (PD / 'TikLive' / 'sing_ctl.json').write_text(json.dumps(dict({'t': time.time(), 'pause': 0, 'why': '', 'cap': 100, 'set': 100}, **k))); js_(pause=1, why='顯示卡太熱'); chk('顯示卡太熱、ComfyUI 在跑：不用讓', C.dl_why() == ''); js_(dl='效能調度：跳舞實驗室先停'); chk('這台被叫先停', '先停' in C.dl_why()); js_(t=time.time() - 99); chk('小幫手關著：停', '關著' in C.dl_why()); (PD / 'TikLive' / 'sing_ctl.json').unlink()
h = mk(True); h.__dict__['_hlp_j'] = {}; C.dl_mark(True); a = {x['id']: x for x in SC.helper_actions(h)}['dance_lab']; chk('調度看得到：不佔顯示卡、正在跑', a['state'] == 'run' and a['kind'] == 'cpu' and '實驗室' in a['label'], a); C.dl_mark(False); a = {x['id']: x for x in SC.helper_actions(h)}['dance_lab']; chk('沒在跑', a['state'] == 'idle')
# ---- 跟聽唱歌輪流、手動測試優先 ----
s = SL.L(M); AN = SL.auto_next; SL.auto_next = lambda w, *a: {'run': 'aa11', 'sid': 5, 'u': 'x', 'wf': {'id': 'f1', 'nm': '唱'}, 'parts': [], 'est': [['get', '', 1, 0]], 'auto': 1}; END[0] = 1; th.join(10); m_.pop('101_130', None); r2 = SL._turn(M, s); r1 = SL.lab_nxt(M, s, '3060'); chk('主線只聽唱歌、實驗室那條線自己拿', r2.get('sid') == 5 and r1.get('kind') == 'dfp', (r1, r2)); s['lab3']['lt'] = 0; chk('（備用）那條線沒連上：主線先做實驗室', SL._turn(M, s).get('kind') == 'dfp'); SL.auto_next = AN
s['cur'] = {'job': r1, 't': time.time(), 'seen': time.time(), 'k': 0, 'f': .5, 'msg': 'x'}; st_ = SL.state(M); chk('B01 那頁不會壞', st_['cur']['nm'].strip().endswith('跳舞實驗室') and st_['cur']['auto'] == 1, st_['cur']); chk('精彩那邊不會寫成在聽唱歌', 'cur' not in SL.auto_status(M)); s['cur'] = None
DL.do(M, {'op': 'pick', 'u': 'bob'}); chk('換一位：各算各的、舊的留著', DL.info(M)['u'] == 'bob' and DL.info(M)['fp'] == 0 and not DL.info(M)['on'] and (p / 'fp.jsonl').exists()); DL.do(M, {'op': 'pick', 'u': 'amy'}); M.__dict__.pop('_dlab'); chk('重開：選的人、分組、名字都在', DL.info(M)['u'] == 'amy' and any(x['nm'] == '貓步' for x in DL.info(M)['G']), DL.info(M).get('G'))
k = types.SimpleNamespace(_hdr={'x-lab-key': 'x' * 48}); SL.route(M, k, 'GET', 'lab/w/dl/fps', {'uh': DL.uh('amy')}, b'', A); chk('沒有鑰匙拿不到', k.code.startswith('403')); k = types.SimpleNamespace(_hdr={'x-lab-key': KEY}); SL.route(M, k, 'GET', 'lab/w/dl/audf', {'k': '../../x'}, b'', A); chk('編號亂打：擋掉', k.out == {'err': '編號不對'}); SL.route(M, k, 'GET', 'lab/w/dl/fps', {'uh': '../singlab'}, b'', A); chk('資料夾亂打：擋掉', k.code.startswith('404'))
chk('幫手那台打開：說要在 1060', DL.info(h).get('helper') == 1 and not DL.do(h, {'op': 'start'})['ok']); print('全部通過' if ok else '★ 有錯', flush=True); os._exit(0)
