# V1.6.47 舊帳號的版權清單
import types, time, json, tempfile, os, threading
from pathlib import Path
exec(open('/home/claude/hx2/load.py').read()); SM = app._side_module; ok = True
def chk(n, c, g=''):
    global ok; ok = ok and bool(c); print('✔' if c else '✘ 失敗', n, '' if c else str(g)[:900])
T = Path(tempfile.mkdtemp()); app.__dict__['PACKAGE_ROOT'] = T; (T / '_DB_SSD').mkdir(); B = SM('oldblk'); O = SM('oldyt'); R = SM('oldrun'); LG = []
M = object.__new__(app.MainWindow); M._hlp_role = lambda: False; M._wd_log = LG.append; M.streamer_names = {'amy': '艾咪'}
row = lambda i, u='amy', **k: dict({'v': f'v{i:03d}', 't': f'標題{i}', 'f': f'{i}.mp4', 'u': u, 'g': '', 'w': 1.7e9 + i * 90000, 'h': 1, 'd': 3600, 'z': 5, 's': 'processed', 'p': 'unlisted'}, **k)
RS = [row(i) for i in range(120)] + [row(900, src='sc')]; O.rows = lambda w: RS; O._js(M, O.TOK, {'refresh': 'x'})
bl = {'v003': 'TW', 'v007': 'TW', 'v110': 'TW', 'v050': 'JP'}; calls = []; mode = ['']
def api(w, m, p, q, body=None):
    assert m == 'GET'; ids = q['id'].split(','); calls.append(ids); assert len(ids) <= 50
    if mode[0]: raise RuntimeError(mode[0])
    return {'items': [{'id': i, 'status': {'uploadStatus': 'processed'}, 'contentDetails': {'regionRestriction': {'blocked': [bl[i]]}} if i in bl else {}} for i in ids if i != 'v007' or 'v007' in bl]}
O.api = api; it = lambda v, **k: dict({'v': v, 'ps': [{'v': v, 'd': 9}], 'st': 'err', 'msg': '先跳過', 'et': time.time(), 'ms': 1, 'k': 1}, **k)
D = {'items': [it('v003'), it('v110', ps=[{'v': 'v110'}, {'v': 'v003'}])], 'auto': 1}; R.load = lambda w: D; R.save = lambda w, *a: None
B.time = types.SimpleNamespace(time=lambda: time.time() + off[0], sleep=lambda s: None); off = [0]
def go():
    for i in range(200):
        if not B.S(M)['run']: return
        time.sleep(.02)
B.tick(M); chk('剛開程式：先不問', not calls); B.S(M)['t0'] = 0; B.tick(M); go(); L = B.load(M)['v']
chk('全部問一次：一次 50 部、SortCut 的不問', [len(c) for c in calls] == [50, 50, 20], [len(c) for c in calls]); chk('台灣看不到的才算', set(L) == {'v003', 'v007', 'v110'}, L); chk('擋著的先不要抓', {'v003', 'v007', 'v110'} <= R.bads(M))
calls.clear(); B.tick(M); go(); chk('七天內不重問', not calls)
O.plan_now = lambda w: {'P': [{'k': 'u:amy', 'st': 'join', 'tn': '艾咪', 'name': 'amy'}]}; O.S(M)['hv'] = [('v007', 5, 'amy', 1, 1)]; O.S(M)['sp'] = {}; j = B.pub(M); X = {x['vid']: x for x in j['L']}
chk('清單：名字、Studio 連結、這邊已經有的標出來', X['v003']['name'] == '艾咪' and X['v003']['studio'].endswith('/video/v003/copyright') and X['v007']['no'] and not X['v003']['no'] and j['L'][-1]['vid'] == 'v007', j); json.dump(j, open('/tmp/yb_old.json', 'w'), ensure_ascii=False)
chk('按過：YouTube 跑中', B.put(M, 'v003', 'doing')['ok'] and not B.put(M, 'zzz', 'doing')['ok'] and not B.put(M, 'v003', 'x')['ok']); B.tick(M); go(); chk('90 分鐘內不問', not calls)
off[0] = 5500; B.tick(M); go(); chk('90 分鐘後再問：還擋著 → 回待處理、第 2 輪', calls == [['v003']] and L['v003']['st'] == 'todo' and L['v003']['n'] == 1, (calls, L))
B.put(M, 'v003', 'doing'); bl.pop('v003'); off[0] = 11500; calls.clear(); B.tick(M); go(); chk('解除了：那一場放回去排隊', 'v003' not in L and D['items'][0]['et'] == 1 and 'v003' not in R.bads(M) - B.bad(M) - {'v110'} or D['items'][1]['et'] != 1 and D['items'][0]['et'] == 1, (L, D))
chk('同一場還有別段被擋：先不放', D['items'][1]['et'] != 1 and B.load(M)['ok'] == 1); bl.pop('v110'); chk('下載抓不到時問一部', B.one(M, 'v110') == '' and B.one(M, 'v007'))
mode[0] = 'YouTube 今天的查詢額度用完了，明天下午再按一次'; B.check(M); go(); chk('額度用完：清單不變、六小時後再問', 'v007' in L and B.S(M)['nt'] > B.time.time() + 21000 and '額度' in B.pub(M)['er']); mode[0] = ''
chk('存得起來', set(json.loads((T / '_DB_SSD' / B.F).read_text(encoding='utf-8'))['v']) == set(L)); 
x = {'k': 1, 'st': 'run', 'u': 'amy', 'nm': 'n', 'ps': [{'v': 'v007', 'jid': 'j'}]}; R.held_by = lambda w: ''; R.time = types.SimpleNamespace(time=time.time, sleep=lambda s: None); M._hlp_http = lambda *a, **k: {'st': 'err', 'msg': 'YouTube 沒下載成功（影片不見了）'}
try: R._s1(M, x); e = ''
except R.Miss as ex: e = str(ex)
chk('下載時被擋：寫清楚去哪裡解除', '切到 TPC20001' in e, e); chk('紀錄沒有影片編號', not any('v0' in t for t in LG), LG)
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
