# V1.6.60 每個人的讚照總數估
exec(open('/home/claude/hx2/load.py').read())
import random, sqlite3, tempfile, time, json, os, types
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:600], flush=True)
SM = app._side_module; K = SM('likest'); H = SM('hlog'); r = random.Random(5); T0 = time.time() - 9000; PRE = 1200
def gen(drop=True, cut=False):
    T = PRE; true = {}; R = []
    for s in range(9000):
        keep = .8 if s < 3000 else .12 if s < 6000 else .3
        for u in range(12):
            if (s // 3000 == u % 3 or u == 0) and r.random() < .15:
                c = r.randint(3, 15); T += c; true[u] = true.get(u, 0) + c
                if cut and 4000 < s < 5000: continue
                if not drop or r.random() < keep: R.append((T0 + s, c, f'u{u}', T))
    return R, true, T
R, true, T = gen(); e = K.of(R); O = e.out(time.time()); S = sum(v[1] for v in O.values()); chk('加起來＝總數的 95%（不含開始監看以前的）', abs(S - .95 * (R[-1][3] - PRE)) < 15 and abs(e.pre - PRE) < 60, (S, R[-1][3] - PRE, e.pre))
er = max(abs(O[f'u{u}'][1] / true[u] - 1) for u in true); chk('每個人都跟真的差不多（最差 20% 以內）', er < .2, er); print('   最差的那個人差', round(er * 100), '%；收到', e.act, '總數', T)
Ra, ta, Tx = gen(False); O = K.of(Ra).out(); chk('都有收到：不會亂加', all(O[f'u{u}'][1] == O[f'u{u}'][0] == ta[u] for u in ta), O)
Rc, tc, _ = gen(cut=True); O = K.of(Rc).out(); chk('斷線一段：不會全算給第一個出現的人', max(O[f'u{u}'][1] / tc[u] for u in tc) < 1.6, {u: O[f'u{u}'][1] / tc[u] for u in tc}); chk('沒有總數的舊資料：照收到的', K.of([(1, 5, 'a', None), (2, 3, 'a', None)]).out() == {'a': [8, 8, 0]}); chk('沒有人按', K.of([]).out() == {} and K.Est().bins() == [])
# 手機、回放
D = Path(tempfile.mkdtemp()) / 'x.db'; con = sqlite3.connect(D); con.execute('CREATE TABLE likes(id INTEGER PRIMARY KEY AUTOINCREMENT, session_id INTEGER, event_id TEXT, ts REAL, live_sec REAL, username TEXT, nickname TEXT, count INTEGER, room_total INTEGER)'); con.execute('CREATE TABLE sessions(id INTEGER PRIMARY KEY, username TEXT, started_at TEXT, ended_at TEXT, peak_viewers INTEGER)'); con.executemany("INSERT INTO sessions VALUES(?,'host_name','2026-12-29T10:00:00','2026-12-29T13:00:00',50)", [(7,)] + [(9000000 + i,) for i in range(90)])
ins = lambda L: (con.executemany('INSERT INTO likes(session_id,event_id,ts,username,nickname,count,room_total) VALUES(7,?,?,?,?,?,?)', [(str(i), a, u, '名' + u, c, t) for i, (a, c, u, t) in enumerate(L)]), con.commit()); ins(R[:400])
W = object.__new__(app.MainWindow); N = [0]
def db(q, a): N[0] += 1; return con.execute(q, a).fetchall()
W._web_db = db; W._hlp_role = lambda: False; K.room(W, 7, time.time()); ins(R[400:]); t = time.time(); z = K.room(W, 7, time.time()); dt = time.time() - t; chk('手機：新的接著算，結果跟一次算完一樣', {x[3]: x[1] for x in z['likes']} == {k: v[1] for k, v in K.of(R).out().items()} and z['like_sum'] == e.act and z['likes'][0][0].startswith('名'), z['likes'][:3]); t = time.time(); K.room(W, 7, time.time()); chk('再問一次很快', time.time() - t < .02, time.time() - t)
txt = H.likes_txt(W); print(txt); chk('LOG 抽查：匯入的舊影片跳過、只有數字、寫得出幾倍', 'A1 #7' in txt and '能算的 1 場' in txt and 'host_name' not in txt and '名u' not in txt); x0 = H.like_stat([(a, c, t, 1) for a, c, u, t in R]); chk('倍數算對', abs(x0['x'] - (R[-1][3] - PRE) / e.act) < .02 and x0['nn'] == 0, x0)
q = K.Est(); [q.feed(1000 + i * 700, 97, 'a', 100 * (i + 1)) for i in range(5)]; O = q.out(); chk('收到的已經 97%：不會往下砍', O['a'][1] == O['a'][0] == 485, O); q = K.Est(); T = 0
for i in range(3000): T += 5; (i >= 2000 or i % 10 == 0) and q.feed(1e6 + i, 5, 'a' if i % 20 else 'b', T)
O = q.out(); chk('誰都不會比收到的少、加起來 95%', all(v[1] >= v[0] for v in O.values()) and abs(sum(v[1] for v in O.values()) - .95 * T) < 15, (O, T))
B = K.of(R).bins(); chk('回放：一分鐘一筆、照時間、加起來一樣', B == sorted(B, key=lambda q: q[0]) and abs(sum(b[3] for b in B) - S) < 60, (sum(b[3] for b in B), S))
h = app.MainWindow._history_rows_build([], [], [], [], [(a, 0, u, '名' + u, c, t) for a, c, u, t in R]); chk('電腦版歷史：也是估的', h['like'][0][1].replace(',', '') == str(max(v[1] for v in K.of(R).out().values())), h['like'][:2])
# 電腦版即時
M = object.__new__(app.MainWindow); M.like_segments = []; M._like_key_index = {}; M.like_window_seconds = 300; G = {}
for a, c, u, t in R: M._like_ingest(a, c, u, u, '名' + u, t, 0)
mk = lambda n: types.SimpleNamespace(replace_rows=lambda rows, prepared=False: G.update({n: rows})); M.likes_model = mk('full'); M.dash_like = types.SimpleNamespace(model=mk('dash')); M._capture_like_scroll = lambda b: {}; M._restore_like_scroll = lambda *a: None; M.likes_table = None
M.rebuild_like_view(None, None); L = [tuple(x) for x in G['dash']]; i = next(i for i, x in enumerate(L) if '本場累計' in x[0]); s = sum(int(x[1]) for x in L[i + 1:]); chk('電腦版即時：標題寫估、加起來對得上總數', '照總數估' in L[i][0] and abs(s - S) < 40, (L[i], s, S))
M.like_segments.clear(); M._like_key_index.clear(); M._like_ingest(5, 4, 'q', 'q', 'q', 4, 0); chk('換一場：重新算', M._lk_e.act == 4)
json.dump({'R': [[i, a, 0, u, '名' + u, c, t] for i, (a, c, u, t) in enumerate(R)], 'O': {'名' + k: v[1] for k, v in K.of(R).out().items()}, 'room': z, 'bins': B}, open('/tmp/s162.json', 'w'), ensure_ascii=False)
print('全部通過' if ok else '★ 有錯'); os._exit(0)
