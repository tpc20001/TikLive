# V1.6.44 還欠幾支（四個來源）、第二張卡不會被 SortCut 蓋掉、留給你的不衝破
exec(open('/home/claude/hx2/load.py').read())
import json, tempfile, time, types, os, socket
from datetime import datetime, timedelta
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:1200], flush=True)
SM = app._side_module; C = SM('sched'); P = SM('gpus'); Q = SM('schedq'); OR = SM('oldrun'); OY = SM('oldyt'); SL = SM('singlab'); PR = SM('oldpre'); T = Path(tempfile.mkdtemp()); app.__dict__['PACKAGE_ROOT'] = T
C.central_on = lambda w: True
M = object.__new__(app.MainWindow); M._wd_log = lambda *a: None; M._hlp_role = lambda: False; M.sysmon = types.SimpleNamespace(data={}); app.__dict__['_nvml_rows'] = lambda: None; socket.gethostname = lambda: 'DESKTOP-797CHJD'
# ---- 四個來源
p = lambda v: {'v': v, 'd': 3600}
I = [{'sc': 1, 'st': 'run', 'k': 2, 'ps': [p('s1'), p('s2')]}, {'sc': 1, 'st': 'done', 'k': 6, 'up': 'ready', 'sid': 501, 'ps': [p('s3')]}, {'sc': 1, 'st': 'done', 'k': 6, 'sid': 502, 'ps': [p('s4')]}, {'st': 'run', 'k': 4, 'sid': 601, 'ps': [p('y1')]}, {'st': 'err', 'k': 1, 'ps': [p('y2')]}, {'st': 'done', 'k': 6, 'up': 'ready', 'sid': 602, 'ps': [p('y3')]}]
OR.load = lambda w: {'items': I}; OR.olds = lambda w, open_only=True: {int(x['sid']): x for x in I if x.get('sid')}
r = lambda v, sc, na=0: {'v': v, 'd': 3600, **({'src': 'sc'} if sc else {}), **({'na': 1} if na else {})}
OY.plan_now = lambda w: {'P': [{'k': 'a', 'st': 'join'}, {'k': 'b', 'st': ''}, {'k': 'c', 'st': 'out'}]}; OY.S = lambda w: {'Q': {'a': [r('s1', 1), r('s5', 1), r('s6', 1, 1), r('s7', 1, 1), r('y4', 0), r('y1', 0)], 'b': [r('s8', 1), r('y5', 0)], 'c': [r('s9', 1)]}}; PR.load = lambda w: {'R': {'s6': {'st': 'ok'}}}
SL.auto_cands = lambda w, fresh=False: [(602, 'u', 'yt', 0), (12, 'u', 'lo', 0), (31, 'u', 'yt', 0)]
M._vb_index = lambda f=False: {10: ['a.mp4'], 11: ['b.mp4'], 12: ['c.mp4'], 13: ['d.mp4'], 601: ['x.mp4']}; M._jh_cands = lambda dk='done': [(10, 'u', 'S', 0, 0), (14, 'u', 'S', 0, 0), (601, 'u', 'S', 0, 0)]; M._jh_load = lambda k, d: {'11': {'st': 'done', 'g': 'AD', 'u': 'u'}, '12': {'st': 'done', 'g': 'AD', 'u': 'u'}, '13': {'st': 'done', 'g': 'E', 'u': 'u'}} if k == 'done' else d; M._jh_sgu = lambda: set(); M._jh_S = lambda: {}
M._yt_q = lambda: {'items': [{'sid': 12, 'state': 'wait'}, {'sid': 13, 'state': 'ready'}]}; app.__dict__['_merge_queue'] = lambda: {'active': {'x': 1}, 'waiting': [1]}; M._yt_linkmap = lambda: {30: 1, 31: 1, 32: 1, 13: 1, 602: 1}
M._hlp_s = {'ai_ytc': (time.time(), [(0, 30, 'u', []), (0, 32, 'no', [])])}; M._noai = lambda: {'no'}; M._jh_pz = lambda: set(); M._jh_ai_p = lambda s: T / f'ai{s}'; n0 = datetime(2026, 12, 1); M._web_db = lambda q, a=(): [(x, n0.isoformat(), (n0 + timedelta(hours=2)).isoformat()) for x in a]
R = Q.parts(M); G = {x['nm']: x for x in R}; A = G['SortCut 收過來的']; chk('四個來源', len(R) == 4, R)
chk('SortCut：沒走完的都算、排除的不算、做完的不算', A['left'] == 7 and A['tot'] == 8 and dict(A['st']) == {'等你核對主播': 1, '還沒看': 1, '看好了，等收進來': 2, '正在抓、傳、整理': 2, '等上傳': 1}, A)
B = G['舊頻道搬過來的']; chk('舊頻道：唱歌還沒聽的也算沒走完', B['left'] == 5 and B['tot'] == 5 and dict(B['st'])['等聽唱歌'] == 1 and dict(B['st'])['有問題，先跳過'] == 1, B)
D = G['每天監控錄的']; chk('每天監控：同一場欠兩步只算一支', D['left'] == 5 and D['tot'] == 6 and dict(D['st']) == {'等轉檔': 2, '等看動作': 1, '等看跳舞': 2, '等聽唱歌': 1, '等上傳': 1}, D); chk('時數', D['h'] == 8, D)
E = G['以前已經上傳的']; chk('以前上傳的：不給 AI 看的不算', E['left'] == 2 and E['tot'] == 3, E); C.st(M)['spl'] = {('TikLive', 'yt_old', '4080'): (time.time(), {'h': 24}), ('TikLive', 'yt_old', '3060'): (time.time(), {'h': 24}), ('TikLive', 'motion', '3060'): (time.time(), {'h': 48})}; PR.load = lambda w: {'R': {'s6': {'st': 'ok', 's': 'sc', 't': time.time(), 'd': 86400}}}; M._yt_inflow = lambda: {'a7': 50}; I[1]['upt'] = time.time(); R = Q.parts(M); G = {x['nm']: x for x in R}; A = G['SortCut 收過來的']; E = G['以前已經上傳的']; D = G['每天監控錄的']
chk('倍速：幾台加起來', E['x'] == 2.0 and D['x'] == 2.0 and A['x'] == 1.0, R); chk('還要多久：以前上傳的 2 小時的片、一天看 48 小時', abs(E['d'] - 2 / 48) < .01 and E['hw'] == 2, E); print('  要傳', A['nu'], B['nu'], D['nu'], 'du', A.get('du'), D.get('du')); chk('上傳另外算：照名額，不照前幾天傳了幾支', A['slow'] == '' and A['nu'] >= 1 and A['du'] < 2 and A['du'] == G['舊頻道搬過來的']['du'], (A, G)); U = Q._updays; chk('名額：先把積的清掉再放大', abs(U(4000, 600, 45, 100) - (540/35 + (4000 - 20*540/35)/50)) < .01 and U(0, 5, 1, 100) == 0 and U(100, 0, 200, 100) == 5 and abs(U(100, 600, 95, 100) - 5) < .01, U(4000, 600, 45, 100))
OY.plan_now = lambda w: None; chk('還在算：講出來，不寫 0', Q.parts(M)[0]['note'] == '還在算')
# ---- 中央
C.set_cfg(M, {'enabled': True, 'machines': {'3060': {'reserve_active': 20, 'reserve_idle': 20}}}); cat = lambda s: [{'id': 'ai_dance', 'label': 'a', 'kind': 'compute', 'state': s}]
G2 = [{'n': '3060', 'use': 90, 'vram': [4, 12], 'jobs': []}, {'n': '1080', 'use': 40, 'vram': [1, 8], 'jobs': [{'i': 'ai_dance', 'p': 41.5, 'gb': 2.2, 'h': 3.1, 'lb': 'Y00020', 'pz': 0}, {'i': '<b>', 'lb': '@name x', 'p': 999}]}]
def rep(cpu, s=1):
    a = C.ingest(M, {'v': 2, 'from': '3060', 'app': 'TikLive', 'ver': 'V', 'idle_s': 0, 'sys': {'cpu': cpu, 'gpu': 90, 'gpus': G2}, 'actions': cat('run')}); b = C.ingest(M, {'v': 2, 'from': '3060', 'app': 'SortCut', 'ver': 'V', 'idle_s': 0, 'sys': {'cpu': cpu, 'gpu': 90}, 'actions': cat('run')}); return a, b
a, b = rep(50); M._schedq = {'t': time.time(), 'v': {'_parts': R}, 'on': False}; z = C.state(M); g = z['machines']['3060']['sys'].get('gpus'); chk('SortCut 最後回報：1080 還在', g and [x['n'] for x in g] == ['3060', '1080'] and b['cards'] == {'3060': 100, '1080': 100}, g)
chk('1080 在做什麼：洗乾淨', g[1]['jobs'][0] == {'i': 'ai_dance', 'p': 41.5, 'gb': 2.2, 'h': 3.1, 'lb': 'Y00020', 'pz': 0} and g[1]['jobs'][1]['i'] == 'b' and g[1]['jobs'][1]['p'] is None and '@' not in g[1]['jobs'][1]['lb'], g[1]['jobs']); chk('1060 看得到還欠幾支', len(z['machines']['1060']['parts']) == 4)
# ---- 留給你 20%：模擬（別的程式吃 25%，背景會吃滿它分到的，還會一下高一下低）
rt = time.time; now = [rt()]; time.time = lambda: now[0]; import random; random.seed(3); L = []; cpu = 99
for i in range(120):
    now[0] += 5; a, b = rep(cpu); cpu = min(100, 25 + (a['cpu_share'] + b['cpu_share']) * random.uniform(.88, 1.1)); L.append(cpu)
time.time = rt; X = L[24:]; chk('兩分鐘後：幾乎不衝破 80%', sum(x > 80 for x in X) <= len(X) * .1 and max(X) < 88 and sum(X) / len(X) > 60, (sum(x > 80 for x in X), max(X), sum(X) / len(X))); print('  平均', round(sum(X) / len(X)), '最高', round(max(X)), '超過 80 的', sum(x > 80 for x in X), '/', len(X))
# ---- 1060：更嚴
def r60(cpu):
    C.ingest(M, {'v': 2, 'from': '1060', 'app': 'TikLive', 'ver': 'V', 'idle_s': 0, 'sys': {'cpu': cpu, 'gpu': 5}, 'actions': [{'id': 'record', 'label': 'a', 'kind': 'cpu', 'state': 'run'}, {'id': 'stt', 'label': 'a', 'kind': 'compute', 'state': 'run'}]}); C.st(M)['calc'] = None
    return C.ingest(M, {'v': 2, 'from': '1060', 'app': 'SortCut', 'ver': 'V', 'idle_s': 0, 'actions': [{'id': 'convert', 'label': 'a', 'kind': 'encode', 'state': 'run'}, {'id': 'move', 'label': 'a', 'kind': 'cpu', 'state': 'run'}]})
C.set_cfg(M, {'machines': {'1060': {'reserve_active': 20, 'reserve_idle': 20}}}); b = r60(40); chk('1060 不忙：別的可以跑', all(a['go'] for a in b['actions'].values()), b['actions']); b = r60(75); chk('1060 一忙：別的整個停（搬檔、轉檔都停）', not any(a['go'] for a in b['actions'].values()) and '錄影' in b['actions']['move']['why'] and b['actions']['move']['now'] == 1, b['actions']); A6 = C.calc(M, 0)['act']; chk('錄影、TikLive 自己的不動', A6[('1060', 'TikLive', 'record')]['go'] and A6[('1060', 'TikLive', 'stt')]['go'] and C.calc(M, 0)['cpu'][('1060', 'TikLive')] == 100); b = r60(40); chk('剛鬆下來：還不放（一分鐘）', not b['actions']['move']['go']); C.st(M)['strict'] = {}; chk('一分鐘後：放', r60(40)['actions']['move']['go'])
# ---- 打遊戲暴衝：幫手自己 1.5 秒看一次（中央 5 秒一次）
def sim(game, n=200):
    k = 1.0; kc = 0.9; S_ = {}; out = []; cpu = 50.0; t = 1000.0; sh = 60.0
    for i in range(n):
        t += 1.5; g = game(i * 1.5)
        if i % 3 == 0: kc = C._cpuk(S_, 'x', {'cpu': cpu}, 80, {}, t)
        k = C.gov_next(k, cpu, 80.0); bg = 80 * kc * (0.0 if k < .12 else max(.02, k * .92)) * random.uniform(.85, 1.1); cpu = min(100, g + bg); out.append(cpu)
    return out
o = sim(lambda t: 40 if t > 60 else 5); X = o[60:]; print('  遊戲 40：平均', round(sum(X) / len(X)), '最高', round(max(X)), '超過 80 的', sum(x > 80 for x in X), '/', len(X)); chk('遊戲吃 40：整台停在 80 以內', max(X) <= 82 and sum(x > 80 for x in X) <= 3 and sum(X) / len(X) > 58, max(X))
o = sim(lambda t: 5 if t < 90 else 70 if t < 180 else 5); j = o[60:120]; ov = [i for i, x in enumerate(j) if x > 82]; print('  突然暴衝到 70：幾秒內收下來', (max(ov) + 1) * 1.5 if ov else 0, '後段平均', round(sum(j[10:]) / len(j[10:]))); chk('突然暴衝：6 秒內收下來', not ov or max(ov) <= 3, ov); chk('遊戲關掉：會再用回去', sum(o[160:]) / len(o[160:]) > 55, sum(o[160:]) / len(o[160:]))
o = sim(lambda t: 85); chk('遊戲自己就超過：背景全部停', sum(o[20:]) / len(o[20:]) < 86)
json.dump(z, open('/tmp/s139.json', 'w'), ensure_ascii=False)
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
