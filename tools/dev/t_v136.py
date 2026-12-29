# V1.6.41 看兩份 LOG 修的：抓不到的不重抓、被擋的換一場、讓路的真的輪得到
import types, time, threading
exec(open('/home/claude/hx2/load.py').read()); SM = app._side_module; ok = True
def chk(n, c, g=''):
    global ok; ok = ok and bool(c); print('✔' if c else '✘ 失敗', n, '' if c else g)
SD = SM('sched'); PR = SM('oldpre'); H2 = SM('hlp2'); OR = SM('oldrun'); w = types.SimpleNamespace(); J = w.__dict__['_hlp_j'] = {}
SD.resp = lambda w: {}; SD.srching = lambda w: False; SD.lost = lambda w, x: False
a = J['a'] = {'kind': 'pre', 'st': 'run', 'lkoff': 1, 'pz': 1, 'yt0': time.time() - 2701}; b = J['b'] = {'kind': 'jh', 'st': 'run', 'lk': threading.Lock()}
chk('讓滿 45 分鐘：換它', PR.yld(w, a) == '' and a.get('yw')); t = time.time(); rt = time.time; time.time = lambda: t + 4000
chk('等位子等了一個多小時：還是輪它', PR.yld(w, a) == '' and SD.job_turn(w, a)); SD.job_fn = lambda w, x: [{'go': True, 'rank': 1 if x['kind'] == 'jh' else 5}]
c = J['c'] = {'kind': 'jh', 'st': 'wait', 'lkq': 1}; chk('下一個位子給它，新的先等一下', not SD.job_turn(w, c)); SD.job_fn = lambda w, x: [{'go': True, 'rank': 1 if x['kind'] == 'jh' else 5, 'mode': 'force' if x['kind'] == 'jh' else ''}]; chk('你按了強制的照樣先', SD.job_turn(w, c)); SD.job_fn = lambda w, x: []
a.pop('lkoff'); a['lk'] = threading.Lock(); chk('拿到位子：開始算半小時', PR.yld(w, a) == '' and not a.get('yw') and a['yfree'] > t + 5700); time.time = lambda: t + 4000 + 1900; chk('半小時到：再讓新的', PR.yld(w, a) == '先讓新下播的'); time.time = rt
S = {}; h = types.SimpleNamespace(_hlp_s=S, _jh_log=lambda *x: None); e = 'YouTube 沒下載成功（被 YouTube 擋下來）：x'
S['last_err'] = e; H2._yt_bad(h, 5, 'u'); S['yt_off'] = 0; chk('第一次被擋：休息完再試同一場', H2.yt_ok(S, 5)); S['last_err'] = e; H2._yt_bad(h, 5, 'u'); S['yt_off'] = 0; chk('第二次：這場排到後面，別場照看', not H2.yt_ok(S, 5) and H2.yt_ok(S, 6))
D = {'items': [], 'auto': 1, 'er': 2}; x = {'k': 1, 'st': 'run', 'u': 'u', 'nm': 'n', 'tk': {}, 'ps': [{'v': 'a' * 11, 'jid': 'j'}]}; OR.load = lambda w: D; OR.save = lambda w, *a: None; OR.G = lambda w: app.__dict__; OR.held_by = lambda w: ''; OR._chk = lambda *a: None; OR.up = lambda w: True; OR.time = types.SimpleNamespace(time=rt, sleep=lambda s: None); M = types.SimpleNamespace(_wd_log=lambda *a: None, _hlp_http=lambda *a, **k: {'st': 'err', 'msg': 'YouTube 沒下載成功（影片不見了）：ERROR: blocked'})
OR._one(M, x); chk('版權擋的：一次就跳過、不算連續失敗、自動的不停', x['st'] == 'err' and D['er'] == 2 and D['auto'] == 1 and '先跳過' in x['msg'], (x, D))
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
