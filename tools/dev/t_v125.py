# V1.6.33 舊帳號：好幾段接成一支（一段一段轉、量長度、講得出原因、不擋別場）；先看好的接回原本那支；3060 忙新的就讓 4080 看舊的；加速版的錯誤看得懂
exec(open('/home/claude/hx2/load.py').read())
import json, tempfile, time, types, threading, os, re, subprocess
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:900], flush=True)
SM = app._side_module; OR = SM('oldrun'); C = SM('sched'); app._app_closing = lambda: False; T = Path(tempfile.mkdtemp()); D = T / 'buf'; D.mkdir()
ff = 'ffmpeg'; sh = lambda c: subprocess.run(c, shell=True, check=True, stdin=subprocess.DEVNULL)
def mk(nm, w, h, d, fps=30, a='sine=f=440:r=44100', au=True): sh(f"{ff} -v error -y -f lavfi -i testsrc2=s={w}x{h}:r={fps}:d={d} " + (f"-f lavfi -i {a}:d={d} -c:a aac -shortest " if au else '') + f"-c:v libx264 -preset ultrafast -pix_fmt yuv420p {T}/{nm}")
mk('a.mp4', 180, 320, 20); mk('b.mp4', 270, 480, 24, 60, 'sine=f=300:r=48000'); mk('c.mp4', 180, 320, 12, 25); mk('q.mp4', 180, 320, 8, au=False)
sh(f"cd {T} && {ff} -v error -y -i a.mp4 -t 10 -c copy -bsf:v h264_mp4toannexb -f mpegts a1.ts && {ff} -v error -y -i b.mp4 -t 10 -c copy -bsf:v h264_mp4toannexb -f mpegts b1.ts && cat a1.ts b1.ts > ab.ts && {ff} -v error -y -i ab.ts -c copy ab.mp4")
H = object.__new__(app.MainWindow); H._hlp_role = lambda: True; H._experiment_ffmpeg = lambda: ff; JL = []; H._hlp_joblog = JL.append; H._video_encoder = lambda f: 'libx264'; H._hlp_jdir = lambda: T / 'jobs'; H._wd_log = lambda *a: None; H._hlp_nm = lambda: '3060'
OR.h_dir = lambda w: D; OR.h_dirs = lambda w: [D]; C.box = lambda *a: None; IDS = {}; SM('oldsc').h_path = lambda w, j: None; SM('oldsc').is_jid = lambda w, j: False
def put(nm): j = os.urandom(8).hex(); (D / f'{j}.mp4').write_bytes((T / nm).read_bytes()); return j
info = lambda f: app.ffmpeg_info(ff, f)
def join(*nm):
    x = {'st': 'wait', 'pct': 0, 'label': 'x'}; j = os.urandom(8).hex(); STEP = []; cl = [False]
    def w():
        while not cl[0]: STEP.append((x.get('step'), x.get('pct'))); time.sleep(.02)
    t = threading.Thread(target=w); t.start(); OR._h_join(H, j, x, [put(n) for n in nm], ff); cl[0] = True; t.join(); return x, D / f'{j}.mp4', STEP
x, f, S = join('a.mp4', 'ab.mp4', 'c.mp4'); I = info(f) if f.exists() else (0,) * 4; chk('第二段中途換過大小：照樣接得起來、長度對（以前會少掉第一段那麼長）', x['st'] == 'taken' and abs(I[3] - 52) < 1.5 and I[:2] == (180, 320), (x, I)); chk('進度一直往前走，寫得出是第幾段', any('第 2／3 段' in str(s) for s, _ in S) and any('接成一支' in str(s) for s, _ in S), sorted({str(s)[:20] for s, _ in S}))
chk('做完沒有留下半成品', not list(D.glob('*.tmp.mp4')) and not list(D.glob('*.txt')), list(D.iterdir()))
x, f, S = join('a.mp4', 'b.mp4', 'q.mp4'); I = info(f); chk('大小不一樣、有一段沒聲音：接成一支', x['st'] == 'taken' and abs(I[3] - 52) < 1.5, (x, I)); r = subprocess.run([ff, '-hide_banner', '-nostdin', '-v', 'error', '-i', str(f), '-f', 'null', '-'], capture_output=True, stdin=subprocess.DEVNULL); chk('整支解得開、沒有錯誤', r.returncode == 0 and not r.stderr.strip(), r.stderr[-300:])
x, f, S = join('a.mp4', 'c.mp4'); I = info(f); chk('大小一樣的還是直接接（不重新壓）', x['st'] == 'taken' and any('直接接' in str(s) for s, _ in S), (x, sorted({str(s)[:12] for s, _ in S})))
mk('m16.mp4', 180, 320, 40, 30, 'sine=f=440:r=16000'); mk('m48.mp4', 180, 320, 40, 30, 'sine=f=300:r=48000'); pc = lambda f: len(subprocess.run([ff, '-v', 'quiet', '-i', str(f), '-vn', '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], stdin=subprocess.DEVNULL, capture_output=True).stdout) / 32000
for A_, B_ in (('m48.mp4', 'm16.mp4'), ('m16.mp4', 'm48.mp4')): x, f, S = join(A_, B_); chk(f'聲音格式不一樣（{A_}＋{B_}）：接完聲音長度對', x['st'] == 'taken' and abs(pc(f) - 80) < 2, (x, f.exists() and pc(f)))
sh(f"cd {T} && {ff} -v error -y -i a.mp4 -t 7 -c copy -bsf:v h264_mp4toannexb -f mpegts a2.ts && cat a1.ts b1.ts a2.ts b1.ts > m.ts && {ff} -v error -y -i m.ts -c copy m.mp4")
x, f, S = join('b.mp4', 'm.mp4'); chk('中途換三次大小（PK）：聲音跟畫面一樣長（以前 37 秒變 94 秒）', x['st'] == 'taken' and abs(pc(f) - 61) < 3, (x, f.exists() and pc(f)))
raw = (T / 'b.mp4').read_bytes(); (T / 'bad.mp4').write_bytes(raw)
e0 = H._video_encoder_args; H.__class__._video_encoder_args = staticmethod(lambda e: ['-c:v', '沒有這個']); x, f, S = join('a.mp4', 'b.mp4'); H.__class__._video_encoder_args = staticmethod(e0); chk('轉不好：寫得出第幾段、為什麼，不寫檔名路徑', x['st'] == 'err' and x['msg'].startswith('第 1 段轉不好：') and len(x['msg']) > 12 and str(T) not in x['msg'] and '.mp4' not in x['msg'], x.get('msg'))
rl = app.ffmpeg_info; app.ffmpeg_info = lambda a, p, timeout=60: (lambda i: (i[0], i[1], i[2], 300.0) if '.0.tmp' not in str(p) and '.1.tmp' not in str(p) and 'tmp' not in str(p) and Path(p).stat().st_size == (T / 'b.mp4').stat().st_size else i)(rl(a, p, timeout)); x, f, S = join('a.mp4', 'b.mp4'); app.ffmpeg_info = rl; chk('檔頭寫的長度是錯的：用真正的長度比，照樣接起來', x['st'] == 'taken' and abs(info(f)[3] - 44) < 1.5, x)
x = {'st': 'wait', 'pct': 0, 'label': 'x', 'cancel': True}; OR._h_join(H, 'ef' * 8, x, [put('a.mp4'), put('b.mp4')], ff); chk('叫它停：馬上停、清乾淨', x['st'] == 'err' and x['msg'] == '取消了' and not list(D.glob('*.tmp.mp4')), x)
# 1060 那邊
W = object.__new__(app.MainWindow); LG = []; W._wd_log = LG.append; W._hlp_role = lambda: False; DT = {'items': [], 'jfix': 1}; OR.load = lambda w: DT; OR.save = lambda w: None; ST = {'st': 'run', 'step': '第 2／3 段'}; CALL = []
def http(p, data=None, raw=None, timeout=0):
    CALL.append(data['op'])
    if data['op'] == 'join': return {'ok': True, 'id': 'cc' * 8}
    if data['op'] == 'stat':
        if ST.get('boom'): raise OSError('timed out')
        return dict({'ok': True}, **ST)
    return {'ok': True}
W._hlp_http = http; mkx = lambda: {'v': 'v1', 'u': 'amy', 'nm': '艾咪', 'k': 1, 'st': 'run', 'tk': {}, 'ps': [{'v': 'v1', 'w': 0, 'd': 100, 'jid': 'aa' * 8, 'size': 5, 'un': 1}, {'v': 'v2', 'w': 200, 'd': 100, 'jid': 'bb' * 8, 'size': 5, 'un': 1}]}
z = mkx(); DT['items'] = [z]; t0 = time.time(); a = OR._join(W, z); b = OR._join(W, z); chk('接的時候馬上回來（以前在那邊等一個小時，別場都不能抓）', a == 4 and b == 15 and time.time() - t0 < 1 and '第 2／3 段' in z['msg'], (a, b, z['msg']))
DT['bufd'] = 'M'; chk('正在接的不擋下一部', (setattr(OR, 'held_by', lambda w: '測試到這裡') or OR.fill(W)) == '測試到這裡，放行以後自己接著做', OR.fill(W)); z2 = mkx(); z2['jj'] = 1; z3 = mkx(); DT['items'] = [z, z2]; chk('最多兩場同時在接', OR.fill(W) == ''); DT['items'] = [z3]; chk('正在抓的還是一部一部來', OR.fill(W) == ''); DT['items'] = [z]
ST['boom'] = 1; n = [OR._join(W, z) for _ in range(30)]; chk('問不到就等一下再問，不算失敗', set(n) == {20} and z['jj'], n); ST.pop('boom'); OR._join(W, z); chk('問到了就重新算', 'jn' not in z)
ST.update(st='err', msg='第 2 段轉不好：x')
def tr():
    try: return OR._join(W, z)
    except Exception as e: return e
e1 = tr(); chk('失敗一次：再試', type(e1) is RuntimeError and '接不成一支：第 2 段轉不好' in str(e1) and 'jj' not in z, e1); ST.update(st='run'); OR._join(W, z); ST.update(st='err'); e2 = tr(); chk('連續兩次一樣：停下來講原因，不要一直白做', isinstance(e2, OR.Fatal) and '接不成一支' in str(e2), e2); ST.update(st='run'); OR._join(W, z); ST.update(st='err', msg='3060 重開過'); e3 = [tr() for _ in range(1)]; chk('3060 重開：不算失敗', type(e3[0]) is RuntimeError and int(z.get('jf') or 0) == 0, (e3, z.get('jf')))
ST.update(st='run'); OR._join(W, z); ST.update(st='done', size=99); chk('接好了：變成一支、原本的清掉', OR._join(W, z) is None and len(z['ps']) == 1 and z['ps'][0]['size'] == 99 and len(z['src']) == 2 and CALL.count('free') == 2, z)
DT.clear(); DT['items'] = [dict(mkx(), st='err', msg='3 段接不成一支：接起來的檔案不對'), dict(mkx(), st='err', msg='YouTube 上找不到這一部'), dict(mkx(), st='done')]; OR._again(W); chk('以前接不起來停掉的：自己再做一次，別的不動', [x['st'] for x in DT['items']] == ['run', 'err', 'done'] and DT['jfix'] == 1); DT['items'][0]['st'] = 'err'; DT['items'][0]['msg'] = '接不成一支'; OR._again(W); chk('只自動做這一次', DT['items'][0]['st'] == 'err')
z = mkx(); z['jj'] = 'dd' * 8; CALL.clear(); OR._free(W, z); chk('收回來的時候，正在接的那件也叫它停', CALL == ['free'] * 3, CALL)
old = D / 'aa.0.tmp.mp4'; old.write_bytes(b'x'); os.utime(old, (time.time() - 2 * 86400,) * 2); new = D / 'bb.mp4'; new.write_bytes(b'x'); os.utime(new, (time.time() - 2 * 86400,) * 2); OR.h_sweep(H); chk('接到一半留下的半成品：一天就清；好的留著', not old.exists() and new.exists())
# 先看好的
OP = SM('oldpre'); PJ = []; W._hlp_ping = lambda *a: {'jobs': PJ}; chk('3060 沒事做：自己看舊的', not OP._busy(W)); PJ[:] = [{'k': 'jh', 'st': 'wait'}, {'k': 'pre', 'st': 'wait', 'step': '🚦 停在原地：先讓新下播的'}]; chk('3060 有新下播的：舊的先給 4080', OP._busy(W)); PJ[1]['st'] = 'run'; PJ[1]['step'] = '🤖 AI 看關鍵畫面 30%'; chk('舊的已經在看了：看完再說', not OP._busy(W))
U = [{'k': 'k1', 'x': 'k1', 'nm': 'a', 'd': 1, 'src': 'sc'}, {'k': 'k2', 'x': 'k2', 'nm': 'b', 'd': 1, 'src': 'sc'}]; OP.cands = lambda w, far=False: (list(U), 2); S = OP.S(W); u = OP._take(W, '4080', False, 'k2'); chk('斷掉以後先接回原本那一支', u['k'] == 'k2', u); u2 = OP._take(W, '4080', False, 'k2'); chk('那一支被拿走了：拿下一支', u2['k'] == 'k1', u2); S['cl'].clear()
OP._gone = lambda w: False; OP._stop = lambda w, m: '' if len(SEQ) < 3 else '夠了'; SEQ = []
def one(w, m, u, now): SEQ.append((m, u['k'])); raise (OP.Off('1060 要關了') if len(SEQ) == 1 else RuntimeError('壞'))
OP._one = one; OP._fin = lambda *a: None; OP.load = lambda w: {'R': {}, 'on': 1, 'b': 1}; U.reverse(); OP._loop(W, '4080·1'); U.reverse(); chk('換新版那一刻：記住手上是哪一支', S['kp'] == {'4080·1': 'k2'} and not S['cl'].get('='), (S['kp'], S['cl'])); OP._loop(W, '4080·1'); chk('新版接手：第一支就是它', SEQ[1] == ('4080', 'k2') and '4080·1' not in S['kp'], SEQ); PJ[1].update(st='wait'); SEQ.clear(); OP._loop(W, '3060·1'); chk('3060 忙新的、4080 有空：3060 不拿舊的', SEQ == [] and '4080' in S['why']['3060'], (SEQ, S['why']))
# 加速版：錯誤看得懂
src = (Path(OR.__file__).parent / 'aicore.py').read_text(encoding='utf-8'); env = dict(os.environ, TLM_AI_ARGS=json.dumps(['scan', '--src', 'x'])); code = src.replace("def scan(a):\n", "def scan(a):\n    b'887A0005 GPU \\xe5\\x88\\xa4\\xa4'.decode('utf-8')\n", 1); p = T / 'x.py'; p.write_text(code, encoding='utf-8'); r = subprocess.run([sys.executable, str(p)], env=env, capture_output=True); J = json.loads(r.stderr.decode().strip().splitlines()[-1]); chk('顯示卡元件報的錯：真正的原因看得到（以前只看到「解碼失敗」）', r.returncode == 1 and '887A0005 GPU' in J['err'], (r.returncode, r.stderr))
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
