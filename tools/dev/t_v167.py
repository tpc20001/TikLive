# V1.6.66 C 槽：堆到 8 部就叫 3060；3060 顯示卡壓不了 → 舊版 FFmpeg → CPU；⚖ 每場平均只算監控到的
exec(open('/home/claude/hx2/load.py').read())
import json, os, shutil, sqlite3, subprocess, tempfile, time
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:500], flush=True)
T = Path(tempfile.mkdtemp()); app.PACKAGE_ROOT = str(T); app.LOG_DIR = T; real = shutil.which('ffmpeg'); SM = app._side_module; HC = SM('hconv'); S_ = SM('sched'); LG = []
def fake(name, good):
    p = T / name; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text('#!/usr/bin/env python3\nimport os,sys\na=sys.argv[1:]\nif "h264_nvenc" in a:\n    ' + ('i=a.index("h264_nvenc"); a[i]="libx264"\n    if "-preset" in a: k=a.index("-preset"); del a[k:k+2]\n    if "-rc" in a: k=a.index("-rc"); del a[k:k+6]' if good else 'sys.stderr.write("Nothing was written into output f\\n"); sys.exit(1)') + '\nif "-hwaccel" in a:\n    i=a.index("-hwaccel"); del a[i:i+2]\nos.execv("%s",["ffmpeg"]+a)\n' % real); p.chmod(0o755); return str(p)
bad = fake('main/ffmpeg', False); alt = fake('alt/ffmpeg', True)
class W3(app.MainWindow): __module__ = 'app'
B = object.__new__(W3); ALT = [None]; B._hlp_role = lambda: True; B._experiment_ffmpeg = lambda: bad; B._ff_gpu = lambda: ALT[0]; B._wd_log = LG.append; B._hlp_joblog = lambda x: None; JD = T / 'jobs'; JD.mkdir(); B._hlp_jdir = lambda: JD
S_.job_hold = lambda *a, **k: ''; S_.over = lambda *a: 0; S_.box = lambda *a: None
st = HC._st(app.__dict__); st['ept'] = time.time()
chk('顯示卡不行、沒有舊版 → 先用 CPU', HC.enc(B)[1] == 'cpu' and len(HC.plans(B)) == 1 and HC.plans(B)[0][3] >= 2, HC.plans(B))
def run():
    src = JD / 'x.flv'; subprocess.run([real, '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc=s=360x640:r=15:d=4', '-f', 'lavfi', '-i', 'sine=d=4', '-c:v', 'libx264', '-c:a', 'aac', '-pix_fmt', 'yuv420p', '-f', 'flv', str(src)], check=True)
    x = {'st': 'wait', 'dur': 4, 'kind': 'conv'}; HC.h_run(B, 'j1', x, src, 360, 640, 1); return x
x = run(); chk('以前每一部都失敗，現在 CPU 壓得成', x['st'] == 'done' and 3 < app.ffmpeg_info(real, JD / 'old' / 'j1.mp4')[3] < 6, x)
ALT[0] = alt; st.pop('enc'); chk('有舊版 FFmpeg → 用它走顯示卡', HC.enc(B) == (alt, 'alt') and len(HC.plans(B)) == 4, HC.enc(B)); x = run(); chk('舊版壓得成', x['st'] == 'done', x)
ALT[0] = None; app.MainWindow
# 抓舊版：檢查碼不對就不要
import io, zipfile, hashlib
b = io.BytesIO(); z = zipfile.ZipFile(b, 'w'); z.writestr('ffmpeg-7/bin/ffmpeg.exe', b'EXE'); z.writestr('ffmpeg-7/bin/ffplay.exe', b'NO'); z.close(); b = b.getvalue(); up0 = HC.urllib.request.urlopen; HC.urllib.request.urlopen = lambda *a, **k: io.BytesIO(b); st['test'] = 1; o = T / 'ffmpeg_gpu' / 'bin' / 'ffmpeg.exe'
chk('檢查碼不對：不用', HC._get(B) is False and not o.exists() and '檢查碼' in LG[-1], LG[-2:]); HC.FFH = hashlib.sha256(b).hexdigest(); chk('對了：只放 ffmpeg.exe，暫存刪掉', HC._get(B) and o.read_bytes() == b'EXE' and [f.name for f in (T / 'ffmpeg_gpu').rglob('*') if f.is_file()] == ['ffmpeg.exe'], list((T / 'ffmpeg_gpu').rglob('*'))); HC.urllib.request.urlopen = up0
# 1060：什麼時候叫
class W1(app.MainWindow): __module__ = 'app'
A = object.__new__(W1); C = {'free': 150 * HC.GB, 'net': True}; A._hlp_role = lambda: False; A._ssd_root = lambda: T; A._ssd_free = lambda: C['free']; A._wd_log = LG.append; A._hlp_ping = lambda fresh=False: {'hconv': 1} if C['net'] else None; S_.off = lambda *a: ''
q = app._merge_queue(); app._merge_class = lambda f: 'X'
def go(n): q['waiting'][:] = [f's{i}' for i in range(n)]; HC.check(A); return HC.info(A)['on']
chk('C 還有 150 GB、堆 7 部 → 不叫', not go(7)); chk('堆 8 部 → 叫', go(8) and 'AI 照跑' in LG[-1], LG[-1]); chk('不急：AI 不用停', st['low'] is False); chk('清到剩 3 部還繼續', go(3)); C['free'] = 170 * HC.GB; chk('剩 2 部、C 也夠 → 停', not go(2))
go(20); C['net'] = False; a = [go(20) for _ in range(3)]; chk('一兩次沒回應不停，連續三次才停', a == [True, True, False], a); C['net'] = True
C['free'] = 90 * HC.GB; go(20); chk('C 真的低 → 算急', st['low'] and '先停' in [l for l in LG if '🆘' in str(l)][-1], LG[-1]); HC.setgb(A, 0); time.sleep(.3); chk('你關掉就不叫', not go(50)); HC.setgb(A, 120); time.sleep(.3)
class W0(app.MainWindow): __module__ = 'app'
Z = object.__new__(W0); Z._hlp_role = lambda: False; Z._wd_log = lambda m: None; cf = S_.cfg(Z); cf['enabled'] = True
def rep(m):
    S_.st(Z).pop('calc', None); a = lambda i, **k: dict({'id': i, 'label': i, 'kind': 'compute', 'state': 'run'}, **k)
    S_.ingest(Z, {'v': 2, 'from': '3060', 'app': 'TikLive', 'actions': [a('ai_dance'), a('conv', mild=m)]}); S_.st(Z).pop('calc', None); r = S_.ingest(Z, {'v': 2, 'from': '3060', 'app': 'TikLive', 'actions': [a('ai_dance'), a('conv', mild=m)]}); return {k: v['go'] for k, v in r['actions'].items() if k in ('ai_dance', 'conv')}
r = rep(1); chk('不急：看跳舞和轉檔一起跑', r == {'ai_dance': True, 'conv': True}, r); r = rep(0); chk('急：看跳舞先停', r == {'ai_dance': False, 'conv': True}, r)
# ⚖
db = T / 'h.db'; app.DB_PATH = str(db); con = sqlite3.connect(db); con.executescript('CREATE TABLE sessions(id INTEGER PRIMARY KEY,username,streamer_name,room_id,started_at,ended_at,live_start_epoch REAL,time_source,status,last_viewers,last_total_viewers,peak_viewers);CREATE TABLE gifts(session_id,ts,username,nickname,gift_name,count,diamonds);CREATE TABLE comments(session_id,comment);CREATE TABLE likes(session_id,count);CREATE TABLE user_profiles(username,nickname,gifts);')
now = time.time(); iso = lambda t: app.datetime.fromtimestamp(t).isoformat()
def S(i, room, d=0, c=0, ago=2): con.execute('INSERT INTO sessions VALUES(?,?,?,?,?,?,?,?,?,0,0,0)', (i, 'amy', 'A', room, iso(now - ago * 86400), iso(now - ago * 86400 + 3600), now - ago * 86400, 'TIKTOK', 'ENDED')); d and con.execute('INSERT INTO gifts VALUES(?,?,?,?,?,?,?)', (i, now, 'bob', 'B', 'x', 1, d)); c and con.execute('INSERT INTO comments VALUES(?,?)', (i, 'hi'))
S(1, 'r1', 1000, 1); S(2, 'r2', 500, 1, 3); S(3, 'r2', 500, 1, 3); S(4, 'r4', 0, 0, 4); S(5, 'r5', 0, 1, 5); S(9000001, '', ago=2); S(9500001, 'old_yt', ago=400); S(9700001, 'old_yt', ago=500); con.commit()
A.streamer_names = {'amy': 'A'}; r = app.MainWindow._hosts_rank(A); w = r['rows'][0]
chk('C02：8 場裡只算 3 場（重連算一場；手機錄、舊的、沒收資料的不算；沒人送禮但有監控的照算）', (w['sess'], w['avg'], w['dia'], r['nx']) == (3, 667, 2000, 5), (w, r['nx']))
A.__dict__['_sstat'] = {'t': 0, 'm': {}, 'busy': False}; A._web_active_sids = lambda: set(); app.MainWindow._streamer_stats(A); t0 = time.time()
while not A.__dict__['_sstat']['ready'] and time.time() - t0 < 10: time.sleep(.1)
m = A.__dict__['_sstat']['m'].get('amy') or {}; chk('主播分類、縮編：場次一樣是 3，鑽石 2000，大小照 8 場算', (m.get('sess'), m.get('dia'), len(m.get('ids') or []), m.get('s30')) == (3, 2000, 8, 3), (m, A.__dict__['_sstat'].get('err')))
chk('平均時長不含手機錄、舊的', abs(m.get('dur') - 5 * 3600) < 60, m.get('dur')); chk('場數', app.MainWindow._streamer_last_live_calc(A, False)[1]['amy'] == 5)
# 🧳
LA = SM('lendauto'); app.PACKAGE_ROOT = str(T); X_ = {'dir': '', 'free': 119, 'df': 1500, 'cand': True, 'use': 0}; N = object.__new__(W1); N._hlp_role = lambda: False; N._ssd_root = lambda: T; N._ssd_free = lambda: X_['free'] * HC.GB; N._wd_log = LG.append; N._ovf_set_dir = lambda: X_['dir'] or None; N._ovf_st = lambda: {'i_b': X_.get('ib', 0)}
N._lend_info = lambda: {'cand': [{'d': 'D:', 'free': X_['df'] * HC.GB}] if X_['cand'] else [], 'why': []}; N._lend_use = lambda d: X_.update(dir=d + chr(92) + 'B', use=X_['use'] + 1)
def stop(): X_['dir'] = ''; N.__dict__['_lend_st_t'] = time.time()
N._lend_stop = stop; du9 = shutil.disk_usage; shutil.disk_usage = lambda p: __import__('types').SimpleNamespace(free=X_['df'] * HC.GB, total=0, used=0)
X_['free'] = 121; LA.tick(N); a = X_['use']; X_['free'] = 119; LA.tick(N); chk('121 GB 不借、119 GB 自動借 D 槽', (a, X_['use']) == (0, 1), X_)
X_['df'] = 90; LA.tick(N); chk('D 槽剩不到 100 GB：不再放', X_['dir'] == ''); LA.tick(N); chk('放滿了一小時內不再試', X_['use'] == 1); N.__dict__['_lda_w'] = 0; X_['df'] = 1500; LA.tick(N); chk('有空間又可以借', X_['use'] == 2); X_['ib'] = 1.1e12; LA.tick(N); chk('放了 1 TB 就停', X_['dir'] == ''); X_['ib'] = 0
N.__dict__['_lda_w'] = 0; LA.tick(N); stop(); LA.tick(N); chk('你按停止：6 小時內不自動借', X_['dir'] == ''); N.__dict__['_lend_st_t'] = 0; LA.sets(N, '0'); LA.tick(N); chk('開關關掉就不借', X_['dir'] == ''); LA.sets(N, '1'); N._hlp_role = lambda: True; LA.tick(N); chk('幫手不借', X_['dir'] == ''); shutil.disk_usage = du9
ML = app._merge_lane; imp = __import__('importlib'); src = open(app.__file__, encoding='utf-8').read(); ns = {'_merge_lane': lambda f: 'I', '_mq_split_on': lambda: True, '_mq_cls_get': lambda f: 'encode' if 'e' in f else 'copy'}; exec(src[src.index('def _merge_class(f):'):src.index('def _mq_class_slots(c):')], ns); chk('D 槽上：要重新壓縮的 3060 幫得到，直接複製的走自己那條', (ns['_merge_class']('e'), ns['_merge_class']('c')) == ('X', 'I'))
# 💽
CU = SM('cuse'); D = T / 'C'; R = D / 'TK'; mk = lambda p, n: (p.parent.mkdir(parents=True, exist_ok=True), p.write_bytes(b'0' * n)); M = 10 ** 6; app.PACKAGE_ROOT = str(R); q['waiting'][:] = [str(R / 'TikLiveMonitor_SSD' / 'u' / 's2')]
class W4(app.MainWindow): __module__ = 'app'
E = object.__new__(W4); E._hlp_role = lambda: False; E._busy_guard = lambda ignore_c=False: (False, ''); E._active_rec_dirs = lambda: {R / 'TikLiveMonitor_SSD' / 'u' / 's1'}; E._wd_log = LG.append
S5 = R / 'TikLiveMonitor_SSD' / 'u'; mk(S5 / 's1' / 'a.flv', 60 * M); mk(S5 / 's2' / 'b.flv', 70 * M); mk(S5 / 's3' / 'c.mp4', 80 * M); mk(R / '_DB_SSD' / 'h.db', 90 * M); mk(R / '_EDIT_SSD' / '_thumbs' / 'x.jpg', 100 * M); mk(D / 'Windows' / 'w.dll', 110 * M); mk(D / 'pagefile.sys', 120 * M); mk(D / 'Users' / 'z', 130 * M)
app.shutil.disk_usage = shutil.disk_usage = lambda p: __import__('types').SimpleNamespace(total=1000 * M, used=800 * M, free=200 * M); z = CU.scan(E, D); c = {k: round(v / M) for k, v in z['c'].items()}; w = {k: round(v / M) for k, v in z['w'].items()}
chk('TikLive 分得對', c == {'rec': 60, 'wait': 70, 'ssd': 80, 'db': 90, 'thumb': 100}, c); chk('Windows 那邊分得對，加起來等於已用', w.get('Windows') == 110 and w.get('Windows 虛擬記憶體') == 120 and sum(c.values()) + sum(w.values()) == 800, w); chk('紀錄只有分類', '40%' in LG[-1] and 'u' + chr(92) not in LG[-1] and 's1' not in LG[-1], LG[-1]); I_ = CU.info(E); chk('畫面拿得到', I_['tl'] == 400 * M and I_['a'][0][0].startswith('🖼'), I_)
con.close(); print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
