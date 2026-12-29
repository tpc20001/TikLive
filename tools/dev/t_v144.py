# V1.6.49 4080 先做 TPC20001（低畫質）、調度三欄、每台上下載
exec(open('/home/claude/hx2/load.py').read())
import json, tempfile, time, types, os, socket
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:1000], flush=True)
SM = app._side_module; P = SM('oldpre'); O = SM('oldyt'); R = SM('oldrun'); H2 = SM('hlp2'); C = SM('sched'); B = SM('oldblk'); T = Path(tempfile.mkdtemp()); app.__dict__['PACKAGE_ROOT'] = T; (T / '_DB_SSD').mkdir()
M = object.__new__(app.MainWindow); LG = []; M._wd_log = LG.append; M._hlp_role = lambda: False; M.sysmon = types.SimpleNamespace(data={}); HS = {}; far = [0]; SENT = []; ANS = ['ok']
def http(path, data=None, timeout=0): SENT.append((path, data)); return {'ok': True, 'id': 'j'}
h4 = types.SimpleNamespace(_hlp_s=HS, far=lambda: bool(far[0]), _hlp_http=http, raw=lambda: {}); P.H = lambda w, m: h4 if m == '4080' else w
row = lambda v, w, p='private', to='u1', **k: dict({'v': v, 'to': to, 'tn': '甲', 'w': 1.7e9 + w, 'h': 1, 'd': 3600, 's': 'processed', 'f': v, 't': v, 'p': p}, **k)
Q = [row('a' * 11, 0), row('b' * 11, 3700), row('c' * 11, 900000, 'unlisted'), row('S~1', 0, src='sc')]; O.queue = lambda w: Q; O.plan_now = lambda w: {'P': []}; O.rows = lambda w: Q; R.roster = lambda w: {'u1'}; R.is_all = lambda r: False
D = {'items': [], 'bufd': 'M'}; R.load = lambda w: D; R.runs = lambda w: [x for x in D['items'] if x['st'] == 'run']; R.save = lambda w, *a: None; c0 = P.cands
SCL = [{'k': 'S~1', 'x': 'S~1', 'nm': '甲', 'src': 'sc', 'd': 9, 'size': 1, 'jid': 'z'}]; P.cands = lambda w, f=False: (list(c0(w, f)[0]) + ([] if f else list(SCL)), 1)
L = P.ahead(M); chk('20001：照順序、同一場的段歸一起、SortCut 不算', [(u['k'][0], u['x'][0], u['pv']) for u in L] == [('c', 'c', 0), ('a', 'a', 1), ('b', 'a', 1)] or [(u['k'][0], u['x'][0], u['pv']) for u in L] == [('a', 'a', 1), ('b', 'a', 1), ('c', 'c', 0)], L)
u = P._take(M, '4080', False); chk('在家：先做 20001，不是 SortCut', u and u['src'] == 'y' and u.get('yt'), u); u3 = P._take(M, '3060', False); chk('3060 照舊拿 SortCut 的', u3['k'] == 'S~1', u3); P._give(M, u3)
C.boosted = lambda h, a: False; chk('4080：20003 的舊場次先讓', P.first(M, h4) == '先做 TPC20001 的'); C.boosted = lambda h, a: True; chk('你按先做 20003：不讓', P.first(M, h4) == ''); C.boosted = lambda h, a: False
P._give(M, u); HS['yt_off'] = time.time() + 900; u = P._take(M, '4080', False); chk('被 YouTube 擋、在家：改拿 SortCut 的', u['k'] == 'S~1', u); P._give(M, u); chk('被擋：不擋 20003 那條（它自己也在休息）', P.first(M, h4) == '')
far[0] = 1; chk('被擋、在公司：不拿家裡的檔', P._take(M, '4080', True) is None and '休息到' in P.S(M)['y1w'], P.S(M)); HS.clear(); u = P._take(M, '4080', True); chk('在公司：只抓 YouTube', u.get('yt')); P._give(M, u)
# 改不公開
ST = {'a' * 11: 'private'}; PV = []; O._state = lambda w, v: {'privacyStatus': ST.get(v, 'unlisted')}; O._priv = lambda w, v, t: (PV.append(v), ST.update({v: t}), '')[2]; P._wait = lambda *a: {'dur': 3600, 'kf': {'t': [1]}}
ua = next(x for x in P.ahead(M) if x['k'][0] == 'a'); r = P._one(M, '4080', ua, {}); chk('私人的先改不公開、只抓低畫質、慢慢抓', PV == ['a' * 11] and SENT[-1][1]['lo'] == 1 and SENT[-1][1]['rate'] == 1 and P._day(M)[1] == 1 and Q[0]['p'] == 'unlisted' and not any('prtk' in str(x) or 'prpx' in str(x) for x in SENT), SENT)
P._day(M)[1] = 60; L, y = P.y1(M); chk('一天改滿 60 部：只做已經不公開的', [x['k'][0] for x in L] and not any(x.get('pv') for x in L), L); Q[2]['p'] = 'private'; P.S(M)['y1'] = None; Q[0]['p'] = 'private'; L, y = P.y1(M); chk('都要改：說明天接著', not L and '明天' in y, (L, y)); far[0] = 0; u = P._take(M, '4080', False); chk('在家：先做 SortCut 的', u['k'] == 'S~1'); P._give(M, u); P.load(M)['unl'] = ['19990101', 60]; chk('換日：重新算', P._day(M)[1] == 0)
def qe(*a): raise RuntimeError('YouTube 今天的查詢額度用完了')
O._priv = qe; ST['b' * 11] = 'private'; ub = next(x for x in P.ahead(M) if x['k'][0] == 'b')
try: P._one(M, '4080', ub, {}); e = 0
except P.Off: e = 1
chk('額度用完：不算這一支壞掉、六小時不再改', e and P.S(M)['unl'] > time.time() + 21000)
# 版權的
P._wait = lambda *a: (_ for _ in ()).throw(RuntimeError('YouTube 沒下載成功（影片不見了）')); ON = []; B.one = lambda w, v: ON.append(v); uc = next(x for x in P.ahead(M) if x['k'][0] == 'c'); uc['pv'] = 0
try: P._one(M, '4080', uc, {})
except RuntimeError: pass
chk('抓不到的：問是不是版權', ON == ['c' * 11])
# 一段一段看好了：3060 不用再看接好的
P.cands = c0; D['items'] = [{'v': 'a' * 11, 'u': 'u1', 'nm': '甲', 'st': 'run', 'k': 2, 'ps': [{'v': 'a' * 11, 'd': 9, 'jid': 'q', 'size': 5, 'un': 1}], 'src': [{'v': 'a' * 11, 'd': 5}, {'v': 'b' * 11, 'd': 4}]}]
n0 = len(P.cands(M)[0]); P.load(M)['R'].update({'a' * 11: {'st': 'ok', 't': 1, 'd': 5}, 'b' * 11: {'st': 'ok', 't': 1, 'd': 4}}); chk('兩段都看好了：接好的那支不重看', n0 == 1 and len(P.cands(M)[0]) == 0, (n0, P.cands(M)[0]))
# yt-dlp 的參數
CM = []; import subprocess
class PP:
    stdout = types.SimpleNamespace(readline=lambda: b''); pid = 1
    def __init__(s, c, **k): CM.append(c)
    def wait(s, timeout=0): return 1
    def poll(s): return 1
H2.subprocess = types.SimpleNamespace(Popen=PP, PIPE=-1, STDOUT=-2, DEVNULL=-3); M._hlp_jdir = lambda: T; H2.shutil = types.SimpleNamespace(disk_usage=lambda p: types.SimpleNamespace(free=1e12))
for x in ({'lo': 1}, {}, {'best': 1}):
    try: H2._yt_get(M, 'j', dict(x), 'v' * 11, '/x/ffmpeg', 1, ('y', 'd'))
    except RuntimeError: pass
g = lambda c: (c[c.index('-f') + 1], c[c.index('-S') + 1]); chk('低畫質 360、聲音挑最小；其他照舊', g(CM[0])[1].startswith('res:360') and '+wa' in g(CM[0])[0] and g(CM[1])[1].startswith('res:480') and g(CM[2])[1].startswith('res,fps'), [g(c) for c in CM])
# 調度
C.central_on = lambda w: True; app.__dict__['_nvml_rows'] = lambda: None
def rep(m, a, **s): return C.ingest(M, {'v': 2, 'from': m, 'app': a, 'ver': 'V', 'idle_s': 0, 'sys': dict({'cpu': 20, 'gpu': 10, 'ram': 30, 'vram': [1, 12], 'disk': [{'n': 'C', 'busy': 3}]}, **s), 'actions': [{'id': 'x', 'label': 'a', 'kind': 'compute', 'state': 'run'}]})
for m in ('1060', '3060', '4080'): rep(m, 'TikLive', net=[12.34, 0.56] if m == '1060' else [0, 3])
rep('1080', 'TikLive'); z = C.state(M); chk('真的有在回報的才多一欄', len(z['machines']) == 4)
for k, v in C.st(M)['rep'].items():
    if k[0] == '1080': v['t'] -= 999
rep('1060', 'SortCut'); C.st(M)['calc'] = None; z = C.state(M); chk('1080 沒回報了：那欄不見，剩三欄', sorted(z['machines']) == ['1060', '3060', '4080'], z['machines'].keys()); chk('上下載：SortCut 的回報不會蓋掉', z['machines']['1060']['sys'].get('net') == [12.3, .6] and z['machines']['3060']['sys'].get('net') == [0, 3], z['machines']['1060']['sys'])
rep('1060', 'TikLive', net=['x', 1]); chk('亂填的不收', not C._sys({'net': ['x', 1]}).get('net') and not C._sys({'net': [1, None]}).get('net'))
n = [0, 0]; app.__dict__['net_octets'] = lambda: tuple(n); C.st(M).pop('net0', None); a = C.net_rate(M); C.st(M)['net0'] = (time.monotonic() - 5, (0, 0)); n[:] = [50_000_000, 5_000_000]; b = C.net_rate(M); chk('每秒幾 MB 算得對', a is None and abs(b[0] - 10) < .1 and abs(b[1] - 1) < .02 and C.net_rate(M) == b, (a, b))
C.set_cfg(M, {'enabled': True}); json.dump(C.state(M), open('/tmp/s144.json', 'w'), ensure_ascii=False)
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
