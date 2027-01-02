# V1.6.75 自動轉字幕停了三個禮拜（用了不存在的設定）＋📄 文字紀錄提取
exec(open('/home/claude/hx2/load.py').read())
import glob, json, os, re, sqlite3, tempfile, threading, time, types, zipfile
from datetime import datetime
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:500], flush=True)
T = Path(tempfile.mkdtemp()); app.PACKAGE_ROOT = str(T); SD = T / 'subs'; SD.mkdir(); (T / '_DB_SSD').mkdir(); app._stt_subs_dir = lambda: SD; SM = app._side_module; now = time.time(); iso = lambda t: datetime.fromtimestamp(t).isoformat()
U = {k for f in glob.glob('/home/claude/TikLive/app/*.py') for k in re.findall(r"\.cfg\('([a-z_]+\.[a-z0-9_]+)'\)", open(f, encoding='utf8').read())} - set(app.SETTINGS_BY_KEY)
chk('程式用到、可是沒有的設定：只剩原本就有備案的三個', U <= {'rec.hdd_copy_limit', 'prof.on', 'upd.auto_apply'}, U)
class W(app.MainWindow): __module__ = 'app'
w = object.__new__(W); w._cfg = {}; chk('沒有這個設定 → None，不會出錯', w.cfg('no.such') is None and w.cfg('stt.auto') is True)
con = sqlite3.connect(':memory:', check_same_thread=False); con.executescript('CREATE TABLE sessions(id INTEGER,username TEXT,live_start_epoch REAL,started_at TEXT,ended_at TEXT);CREATE TABLE comments(session_id INTEGER,ts TEXT,live_sec REAL,username TEXT,nickname TEXT,comment TEXT);'); lk = threading.Lock()
def dbq(q, a=()):
    with lk: return con.execute(q, tuple(a)).fetchall()
w._web_db = dbq; w.streamer_names = {'chen': '小測試'}
day = datetime.fromtimestamp(now).replace(hour=0, minute=0, second=0).timestamp()
def add(sid, u, t, dur=3600, end=True): con.execute('INSERT INTO sessions VALUES(?,?,?,?,?)', (sid, u, t, iso(t), iso(t + dur) if end else None))
add(9500070, 'old', now - 9e6); add(101, 'chen', day - 86400 * 1 + 3600); add(102, 'chen', day - 86400 * 3 + 7200); add(103, 'chen', day - 86400 * 12); add(104, 'nc1', now - 90000); add(105, 'chen', now - 60, end=False); add(106, 'bob', now - 86400 * 5)
# 1 自動排
w._nc = lambda: {'NC1': 1}; w._stt_info = lambda *a: {'installed': True, 'use_gpu': True}; w._busy_session_ids = lambda: {105}; w._converting_sids = lambda: []; w._s_users = lambda: set(); w._web_active_sids = lambda: {105}; w._stt_unstick = lambda: None; K = []; w._stt_kick = lambda: K.append(1); w._qsum = {'v': {'n': 9}}; HC = {'stt': True}; w._hlp_cfg = lambda: HC; w._hlp_pc = (now, {'stt': True}); SM('sched').off = lambda *a: ''; SM('hlp2').P = lambda x: types.SimpleNamespace(_hlp_cfg=lambda: {}, _hlp_pc=None)
w._ui_call = types.SimpleNamespace(emit=lambda f: f()); NO = {106}
def src(s):
    if s in NO: raise RuntimeError('沒有錄音')
    return [(Path('x'), [(0, 0)], 'video')]
w._stt_sources = src; st = app._stt_state(); w._stt_lanes(); tick = lambda: w._stt_auto_tick(types.SimpleNamespace()); tick(); B = [int(x['sid']) for x in st['bq2']]
chk('平常的直播會排進去；不收集的、還在播的、沒錄音的、舊影片不排', sorted(B) == [101, 102, 103], B); tr = json.loads((T / '_DB_SSD/stt_auto.json').read_text()); chk('沒錄音的記下來（負的）', tr['106'] < 0 and tr['101'] > 0, tr)
st['bq2'].clear(); tick(); chk('剛排過的一天內不重複排', not st['bq2'], st['bq2'])

for k in tr: tr[k] = tr[k] - 2 * 86400 if tr[k] > 0 else tr[k]
(T / '_DB_SSD/stt_auto.json').write_text(json.dumps(tr))
pass
tick(); chk('一天後還沒有字幕 → 再排（重開時排隊忘了也補得回來）', sorted(int(x['sid']) for x in st['bq2']) == [101, 102, 103], st['bq2'])
# 2 誰來做
q = st['bq2']; w._cg2_level = lambda: 0; w._busy_guard = lambda ignore_c=False: (False, ''); M = w._stt_mine; chk('幫手醒著：1060 不搶，S 級也給幫手', not M({'sid': 1}) and not M({'sid': 1, 's': 1})); chk('交給幫手兩次都不行的：1060 自己做（以前清倉模式一直擋，後面全停）', M({'sid': 1, 'rf': 2})); w._cg2_level = lambda: 1; chk('C 槽吃緊就先不做', not M({'sid': 1, 'rf': 2})); w._cg2_level = lambda: 0
HC['stt'] = False; chk('幫手不在、有在轉檔：只做 S 級', M({'sid': 1, 's': 1}) and not M({'sid': 1})); w._qsum = {'v': {'n': 0}}; chk('幫手不在、轉檔清空：都做', M({'sid': 1})); HC['stt'] = True; w._qsum = {'v': {'n': 9}}
DN = []; w._stt_job = lambda sid, c: DN.append(sid) or 1; w._stt_learn = lambda c: None; w._stt_speed = lambda: {'gpu': .1, 'cpu': 1}; w._stt_session_secs = lambda s: 60; w._stt_duty = lambda c: .1; w._wd_log = lambda *a: None; q[:] = [{'sid': 101}, {'sid': 9500070, 'rf': 2}, {'sid': 102}]; w._stt_worker('bg'); chk('1060 只拿自己該做的那一場，其他留給幫手，不空轉', DN == [9500070] and [x['sid'] for x in q] == [101, 102] and not st.get('run2_bg'), (DN, q))
H = []; w._hlp_ping = lambda fresh=False: {'stt': True}; w._jh_S = lambda: {}; w._stt_job = lambda sid, c: H.append(sid) or 1; q[:] = [{'sid': 101}, {'sid': 9500070}, {'sid': 102}, {'sid': 90, 's': 1}, {'sid': 50, 'vip': 1, 'u': 'nc1'}, {'sid': 60, 'u': 'nc1'}]; SM('sched').boosted = lambda *a: False; w._hlp_stt_worker('hlp', [0]); chk('幫手先做：你指定的 → S 級 → 最新的直播 → 舊影片；不收集的跳過', H == [50, 90, 102, 101, 9500070] and [x['sid'] for x in q] == [60], (H, q)); q.clear()
# 3 文字紀錄提取
TX = SM('txtlog'); E = [(101, 'a1', '阿明', '手怎麼了？'), (101, 'b2', '', '加油\n加油'), (102, 'a1', '阿明', '晚安')]
for i, (s, un, n, c) in enumerate(E): con.execute('INSERT INTO comments VALUES(?,?,?,?,?,?)', (s, iso((day - 86400 + 3600 if s == 101 else day - 86400 * 3 + 7200) + 65 + i), 65 + i, un, n, c))
SRT = '\ufeff1\n00:01:10,000 --> 00:01:12,000\n昨天切菜切到手\n'; (SD / '101.srt').write_text(SRT, encoding='utf-8'); (SD / '101.json').write_text('{}'); app._STT_SIDS['t'] = 0
I = TX.info(w, 'CHEN'); by = {x[0]: x for x in I['L']}; chk('日曆：每一場在哪天、有沒有字幕、幾則留言、還在播', by[101][1] == TX._day(day - 82800) and by[101][4] == 1 and by[101][5] == 2 and by[102][4] == 0 and by[105][7] == 1 and len(by) == 4, I)
a, b = TX._day(day - 86400 * 6), TX._day(now); p = TX.make(w, 'chen', b, a); Z = zipfile.ZipFile(p); N = sorted(Z.namelist()); chk('一場兩個檔＋說明；12 天前的不在裡面', len([n for n in N if '觀眾留言' in n]) == 3 and len([n for n in N if '主播字幕' in n]) == 1 and '00_說明.txt' in N and not [n for n in N if '_00103_' in n], N)
c = Z.read(next(n for n in N if '_00101_觀眾' in n)).decode('utf-8-sig'); chk('留言：幾點、開播後多久、誰、說什麼，一則一行', '｜0:01:05｜阿明（@a1）：手怎麼了？' in c and 'b2：加油 加油' in c, c); chk('字幕原封不動', Z.read(next(n for n in N if '字幕' in n)).decode('utf-8') == SRT); d = Z.read('00_說明.txt').decode('utf-8-sig'); chk('說明寫哪幾場還沒字幕', '字幕還沒有' in d and '有字幕 1 場' in d, d)
for z in (('chen', 'x', b), ('chen', '2020-01-01', '2020-01-02'), ("x' OR 1=1", a, b)):
    try: TX.make(w, *z); e = 0
    except RuntimeError: e = 1
    chk('亂填或沒有場次 → 說沒有', e)
r = TX.stt(w, 'chen', a, b); chk('還沒字幕的排進去、標成先做；還在播的不排', r['ok'] and [(x['sid'], x.get('vip')) for x in q] == [(102, 1)], (r, q)); chk('檔名安全、只在自己的資料夾', re.fullmatch(r'TikLive_文字紀錄_[\w.-]+_\d{8}-\d{8}\.zip', TX.make(w, 'chen', a, b).name) and p.parent == T / '_DB_SSD' / 'txtlog' and not list(p.parent.glob('*.tmp')))
S = []; w._web_send_file = lambda s, f, t, **k: S.append((f, t, k)); TX.route(w, 'sock', 'txtlog/zip', {'u': 'chen', 'a': a, 'b': b}, {}, False, None, None); time.sleep(1); chk('下載走得通', S and S[0][1] == 'application/zip' and S[0][2]['dlname'].endswith('.zip'), S); os.utime(p, (now - 9e4, now - 9e4)); TX.make(w, 'chen', a, a.replace(a[:4], a[:4]) if 0 else b); chk('舊的包會清掉', len(list(p.parent.glob('*'))) == 1)
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
