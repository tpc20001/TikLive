# V1.6.28 🗓 哪幾段時間在監控、📻 只聽一首（伺服器那一邊）
exec(open('/home/claude/hx2/load.py').read())
import json, tempfile, time, types
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:700], flush=True)
T = Path(tempfile.mkdtemp()); app.__dict__['PACKAGE_ROOT'] = T; SM = app._side_module; MD = SM('mondays'); RS = SM('radsong'); D = 86400; N0 = 1.76e9
w = object.__new__(app.MainWindow); LOGS = []; w._wd_log = LOGS.append; w._roster_removed = lambda: {'bob': {'t': N0 - 50 * D}}; PZ = {}; w._paused = lambda: PZ
w._web_db = lambda sql, a=(): [('amy', N0 - 40 * D, ''), ('bob', N0 - 90 * D, ''), ('bob', N0 - 20 * D, '')] if 'LOWER(username)' in sql else [(s, N0, '2026-01-01T00:00:00') for s in a]
MD.sync(w, ['amy', 'bob'], N0); a = MD.detail(w, 'Amy', N0); b = MD.detail(w, 'bob', N0); chk('第一次估的：amy 從第一次錄到那天、bob 移除那段另外算', a['d'] == 40 and a['est'] and a['on'] == int(N0 - 40 * D) and not a['H'] and a['old'] == 0 and b['d'] == 60 and abs(b['old'] - 40 * D) < 5 and b['on'] == int(N0 - 20 * D), (a, b))
def go(L, t):
    for _ in range(2): MD.tick(w, L, t)
go(['bob'], N0 + 5 * D); a = MD.detail(w, 'amy', N0 + 8 * D); chk('移出去：那一段的頭尾記下來（標估的）、停著不再加', a['on'] == 0 and a['d'] == 45 and len(a['H']) == 1 and a['H'][0][2] == 1 and a['H'][0][1] == int(N0 + 5 * D), a)
go(['amy', 'bob'], N0 + 10 * D); go(['bob'], N0 + 12 * D); a = MD.detail(w, 'amy', N0 + 20 * D); chk('加回來又停：兩段，第二段是真的、天數接著算', len(a['H']) == 2 and a['H'][1][2] == 0 and a['d'] == 47 and a['old'] == 0, a); PZ['bob'] = 1; go(['amy', 'bob'], N0 + 30 * D); b = MD.detail(w, 'bob', N0 + 31 * D); chk('封存也算停', b['on'] == 0 and len(b['H']) == 1 and abs(b['old'] - 40 * D) < 5, b); chk('天數跟卡片上的一樣', MD.days(w, N0 + 31 * D)['bob'] == b['d'] and MD.detail(w, 'zoe') is None, b); time.sleep(.3); chk('有存起來', 'H' in json.loads((T / '_DB_SSD' / 'roster_days.json').read_text())['m']['amy'])
I = {k: dict({'id': k, 'k': 'sing', 'u': 'amy', 'sid': s, 't': t, 'd': 120.0, 'song': n, 'art': '許茹芸'}, **x) for k, s, t, n, x in (('a', 1, 100, '淚海', {}), ('b', 1, 400, '小幸運', {}), ('c', 2, 50, '泪海 (Live)', {}), ('d', 3, 10, '後來', {}), ('e', 2, 300, '', {'unk': 1}))}
w._jh_load = lambda k, d: I if k == 'items' else d; w._sg2_users = lambda: set(); app.__dict__['_s2tw'] = lambda s: s.replace('泪', '淚'); w._web_db = lambda sql, a=(): [(s, N0, '') for s in a]
k = next(z for z in SM('songcut').songs(w, 'amy')['L'] if z['nm'].startswith(('淚', '泪')))['k']; r = RS.get(w, '1,2,3', k)['sg']; f = RS.get(w, '1,2,3')['sg']; chk('只聽一首：每一場只回那一首（簡繁、Live 都算）', [r[i]['n'] for i in (1, 2, 3)] == [1, 1, 0] and r[1]['r'][0][2] == '淚海' and abs(r[1]['r'][0][0] - 99) < .1, r); chk('不選就是全部的歌', [f[i]['n'] for i in (1, 2, 3)] == [2, 1, 1], f); chk('亂打的歌：沒有', all(x['n'] == 0 for x in RS.get(w, '1,2', 'xxx')['sg'].values()))
print('全部通過' if ok else '★ 有錯', flush=True)
