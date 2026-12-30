# V1.6.64 🤝 幫手先幫 1060；4080 的分擔自動打開
exec(open('/home/claude/hx2/load.py').read())
import json, os, tempfile, time
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:500], flush=True)
T = Path(tempfile.mkdtemp()); SM = app._side_module; H6 = SM('help60'); H2 = SM('hlp2'); OP = SM('oldpre'); OR = SM('oldrun'); SC = SM('sched'); LG = []
W = object.__new__(app.MainWindow); W._hlp_path = lambda: T / 'helper.json'; W._wd_log = LG.append; W._jh_log = LG.append; W._hlp_role = lambda: False
W.__dict__['_hlp_c'] = {'url': 'https://a/x', 'pw': 'p1', 'h2': {'url': 'https://b/x', 'pw': 'p2', 'mode': 'yt', 'stt': False, 'jh': False, 'on': True, 'nets': {'zz': 'co'}, 'bw': 20}}
h = H2.P(W); chk('更新前：4080 不接 1060 的', not h._hlp_cfg().get('stt') and not h._hlp_cfg().get('jh'))
h._hlp_lane_tick = lambda: None; chk('自動調好一次', H6.setup(W) and not H6.setup(W)); c = json.loads((T / 'helper.json').read_text()); chk('兩台都勾好、網址密碼和公司的紀錄沒動', c['stt'] and c['jh'] and c['h2']['stt'] and c['h2']['jh'] and c['h2']['mode'] == 'auto' and c['h2']['pw'] == 'p2' and c['h2']['nets'] == {'zz': 'co'} and c['pw'] == 'p1', c); chk('紀錄沒有密碼、網址', not any(z in str(LG) for z in ('p1', 'p2', 'https')))
chk('他之後自己關掉：不會再被打開', (H2.cfg_set(W, {'stt': False}), H6.setup(W), W._hlp_cfg()['h2']['stt'])[1:] == (False, False)); H2.cfg_set(W, {'stt': True})
d = h.__dict__; d['_net'] = {'g': 'g1', 'n': 'zz'}; W.__dict__['_net_me'] = {'t': time.time(), 'v': {'g': 'home'}, 'on': 0}; d['_far'] = True; chk('在公司：不傳檔（照樣省）', not h._hlp_cfg()['jh'] and not h._hlp_cfg()['stt']); d['_far'] = False; d['_net'] = {'g': 'home', 'n': ''}; chk('在家：全部接', h._hlp_cfg()['jh'] and h._hlp_cfg()['stt'])
# 規則
C = [(100 + i, 'u', 'A', 1, 2) for i in range(5)]; S = {'hclaim': set(), 'wt': {}, 'nohlp': set()}; Q = {'bq2': []}; ST = {'n': 30}; OFF = {}
W._jh_cfg = lambda: {'on': True}; W._jh_sing_hold = lambda: None; W._jh_S = lambda: S; W._jh_load = lambda k, df=None: {}; W._jh_cands = lambda: list(C); W._jh_d = lambda: T; app._stt_state = lambda: Q; SC.off = lambda w, a: OFF.get(a, ''); OR.quota = lambda w: 20; OR.runs = lambda w: []; OP.S(W)['d'] = {'R': {str(i): {'st': 'ok'} for i in range(30)}, 'on': 1, 'b': 1}
inf = {'jh': True, 'stt': True, 'role': 'helper', 'ai': {'ok': True}, 'jobs': [{'k': 'jh', 'st': 'run'}]}; d['_hlp_pc'] = W.__dict__['_hlp_pc'] = (time.time(), inf); W._hlp_base = lambda: 'x'
def why(x=None): x = x or h; x.__dict__.pop('_h60', None); return H6.why(W, x)
chk('舊的夠傳、1060 有新下播的 → 先幫 1060', '還有 5 場新下播的等看' in why() and '30 支，夠傳' in why(), why()); chk('3060 也一樣', '先幫 1060' in why(W)); W._hlp_ping = lambda f=False: inf; chk('「先看好」那條線真的不接舊的', '先幫 1060' in OP._stop(W, '3060'), OP._stop(W, '3060'))
OP.S(W)['d']['R'] = {str(i): {'st': 'ok'} for i in range(10)}; chk('舊的不夠傳一天 → 先補舊的', why() == '', why()); OP.S(W)['d']['R'] = {str(i): {'st': 'ok'} for i in range(500)}; C[:] = []; chk('1060 沒事 → 舊的一直做（早就超過七天也做）', why() == '')
Q['bq2'] = [{'sid': 1}, {'sid': 2, 'rf': 2}]; chk('有字幕等轉 → 先幫；交過兩次不行的不算', '1 場等轉字幕' in why(), why()); OFF['stt'] = '先停'; chk('調度按了先停的不算', why() == ''); OFF.clear(); Q['bq2'] = []
C[:] = [(100 + i, 'u', 'A', 1, 2) for i in range(3)]; S['hclaim'] = {100, 101, 102}; chk('都有人在做了 → 不用等', why() == ''); S['hclaim'] = set(); S['wt'] = {100: time.time() + 99, 101: time.time() + 99, 102: time.time() + 99}; chk('影片還沒轉好的不算', why() == ''); S['wt'] = {}
inf['jobs'] = []; chk('剛開始沒東西：先等一下', why() != ''); d['_h60i'] -= 700; why(); chk('等了 10 分鐘都沒東西給它 → 先做半小時舊的，不空等', why() == ''); d['_h60f'] = 0; inf['jobs'] = [{'k': 'stt'}]; chk('半小時後再回來幫', '先幫 1060' in why())
W._jh_cands = lambda: 1 / 0; chk('算不出來：照舊', why() == '')
d['_far'] = True; W._jh_cands = lambda: list(C); Q['bq2'] = [{'sid': 1}]; chk('4080 在公司：幫不了，照舊看自己抓的', why() == '')
print('全部通過' if ok else '★ 有錯'); os._exit(0)
