# V1.5.63：YouTube 舊場次「不要那麼像機器人」——①一部抓完歇一下 ②放慢的參數（不認得就照舊）③被擋馬上停、休息時間漸進 ④休息時幫手不要睡
exec(open('/home/claude/hx2/load.py').read())
import time, types, tempfile, threading, random
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else g)
h2 = app._side_module('hlp2')
GONE = 'YouTube 沒下載成功（影片不見了）：ERROR: [youtube] xxxxxxxxxxx: Video unavailable'
BOT = 'YouTube 沒下載成功（被 YouTube 擋下來）：ERROR: [youtube] xxxxxxxxxxx: Sign in to confirm'
LIM = 'YouTube 沒下載成功（太頻繁被限速）：ERROR: HTTP Error 429: Too Many Requests'
NET = 'YouTube 沒下載成功（網路不通）：ERROR: timed out'
class H: pass
def mk():
    h = H(); h.__dict__['_hlp_s'] = {}; h.logs = []; h._jh_log = lambda t: h.logs.append(t); return h, h.__dict__['_hlp_s']
def bad(h, S, sid, err): S['last_err'] = err; return h2._yt_bad(h, sid, 'u')
near = lambda a, b, tol=5: abs(a - b) < tol

# ── ③ 被擋：馬上停
h, S = mk()
bad(h, S, 1, BOT)
chk('第一部被擋就停（以前要連撞 4 部）：休息 30 分鐘', near(S.get('yt_off', 0), time.time() + 1800) and S['yt_blk'] == 1 and '休息 30 分鐘' in h.logs[-1], (S, h.logs))
chk('那一部不記「隔一天再試」（不是它的問題）', 1 not in S['yt_fl'])
bad(h, S, 2, BOT)
chk('另一條線手上那一部也被擋：不重複算', S['yt_blk'] == 1 and near(S['yt_off'], time.time() + 1800) and 2 not in S['yt_fl'] and len([x for x in h.logs if '馬上停' in x]) == 1, S)
chk('休息中都不試', not h2.yt_ok(S, 1) and not h2.yt_ok(S, 99))
for n, mins in ((2, 60), (3, 120), (4, 240), (5, 240)):
    S['yt_off'] = time.time() - 1                                                # 休息完了，再試還是被擋
    bad(h, S, 10 + n, LIM if n == 3 else BOT)
    chk(f'休息完又被擋（連續第 {n} 次）：休息 {mins} 分鐘', S['yt_blk'] == n and near(S['yt_off'], time.time() + mins * 60) and f'休息 {mins} 分鐘' in h.logs[-1], (S['yt_blk'], S['yt_off'] - time.time()))
chk('原因有分開記', S['yt_err'] == {'被 YouTube 擋下來': 5, '太頻繁被限速': 1}, S['yt_err'])
# 成功一次就從頭算（用真的 yt_one 走一次成功的路）
class W:
    def _yt_linkmap(self): return {7: [(0.0, 'https://www.youtube.com/watch?v=abcdefghijk', 1)]}
    def _jh_ai_put(self, *a, **k): W.put = (a, k)
    streamer_names = {}
W.__module__ = app.MainWindow.__module__; w = W(); sent = []
h._hlp_http = lambda path, data=None, timeout=0: (sent.append((path, dict(data or {}))), {'ok': True, 'id': 'j1'})[1]
h._hlp_ai_wait = lambda jid, limit: {'segs': []}
S['yt_off'] = 0; r = h2.yt_one(h, w, 7, 'u', 5)
chk('抓成功：被擋的次數歸零', r is True and S['yt_blk'] == 0 and S['yt_bad'] == 0 and S['yt_done'] == 1, S)
chk('1060 有把「歇幾秒」告訴幫手', sent[-1][0] == 'helper/aiyt' and sent[-1][1].get('gap') == h2.YT_GAP and sent[-1][1].get('vid') == 'abcdefghijk', sent[-1])
bad(h, S, 21, BOT); chk('之後再被擋：又從 30 分鐘開始', S['yt_blk'] == 1 and near(S['yt_off'], time.time() + 1800))
# 其他失敗照 V1.5.62
h, S = mk()
for sid in (31, 32, 33): bad(h, S, sid, NET)
chk('網路不通 3 部：還沒休息', not S.get('yt_off') and S['yt_bad'] == 3)
bad(h, S, 34, NET); chk('第 4 部 → 休息 2 小時（照舊）', near(S['yt_off'], time.time() + 7200) and S['yt_fl'] == {} and not S.get('yt_blk'))
h, S = mk()
bad(h, S, 41, GONE); bad(h, S, 42, NET); bad(h, S, 43, BOT)
chk('不見了＋網路＋被擋：被擋那一下就停 30 分鐘', near(S['yt_off'], time.time() + 1800) and S['yt_bad'] == 0)
S['yt_off'] = 0
chk('休息完：不見了的一個星期後才試；網路那部隔一天；被擋那部馬上可以', not h2.yt_ok(S, 41) and not h2.yt_ok(S, 42) and h2.yt_ok(S, 43), S['yt_fl'])

# ── ①② 幫手那一邊
class FakeP:
    made = []
    def __init__(self, cmd, **kw):
        self.cmd = list(cmd); self.pid = 1; FakeP.made.append(self); self._rc = None
        out = [x for x in cmd if '.yt.' in str(x)][0].replace('%(ext)s', 'mp4')
        mode = FakeP.script.pop(0) if FakeP.script else 'ok'
        self.mode = mode
        if mode == 'ok':
            Path(out).write_bytes(b'0' * 20000); lines = [b'[download]  50.0% of   10.00MiB at    2.00MiB/s ETA 00:02\n', b'[download] 100% of   10.00MiB\n']; rc = 0
        elif mode == 'opt': lines = [b'Usage: yt-dlp.exe [OPTIONS] URL [URL...]\n', b'\n', b'yt-dlp.exe: error: no such option: --retry-sleep\n']; rc = 2
        elif mode == 'bot': lines = [b"ERROR: [youtube] abcdefghijk: Sign in to confirm you're not a bot.\n"]; rc = 1
        elif mode == 'gone': lines = [b'ERROR: [youtube] abcdefghijk: Video unavailable\n']; rc = 1
        import io; self.stdout = io.BytesIO(b''.join(lines)); self._rcv = rc
    def wait(self, timeout=None): self._rc = self._rcv; return self._rcv
    def poll(self): return self._rc
    def kill(self): pass
FakeP.script = []
fs = types.SimpleNamespace(Popen=FakeP, DEVNULL=-3, PIPE=-1, STDOUT=-2, run=lambda *a, **k: None)
real_sp = h2.subprocess; h2.subprocess = fs
G = app.__dict__; old_nw = G.get('_no_window_kwargs'); G['_no_window_kwargs'] = lambda idle=False: {}
tmp = Path(tempfile.mkdtemp())
class Win:
    def __init__(self): self.wd = []
    def _hlp_jdir(self): return tmp
    def _wd_log(self, t): self.wd.append(t)
    def _ytdlp_paths(self): return (tmp / 'yt-dlp.exe', tmp / 'deno.exe')
    def _hlp_run_ai(self, jid, f, ff, flag): self.ai = (jid, f)
    def _hlp_joblog(self, x): self.jl = dict(x)
(tmp / 'yt-dlp.exe').write_bytes(b'x'); (tmp / 'deno.exe').write_bytes(b'x')
Win.__module__ = app.MainWindow.__module__                                       # G(win) 要找得到 app 的全域
win = Win(); x = {}
f = h2._yt_get(win, 'j1', x, 'abcdefghijk', str(tmp / 'ffmpeg.exe'), 5, win._ytdlp_paths())
c = FakeP.made[-1].cmd
chk('抓的時候帶放慢的參數（每個請求隔 1 秒、重試要等）', all(t in c for t in ('--sleep-requests', '--retry-sleep', 'linear=1::2', 'fragment:exp=1:20')) and c[c.index('--sleep-requests') + 1] == '1' and c[c.index('--retries') + 1] == '10' and c[c.index('--fragment-retries') + 1] == '10', c)
chk('其他參數沒變（480P、限速、不吃使用者的設定檔）', c[c.index('--limit-rate') + 1] == '5000K' and 'res:480,vcodec:h264,acodec:aac' in c and '--ignore-config' in c and c[-1] == 'https://www.youtube.com/watch?v=abcdefghijk' and c[-3] == '-o', c)
chk('沒有假裝成別的東西：不帶登入、不改身分、不換網路', not any(t.startswith(('--cookies', '--user-agent', '--proxy', '--impersonate', '--add-header', '--username', '--password', '--extractor-args')) for t in map(str, c)), c)
chk('抓得到檔、進度有更新', f.exists() and x.get('pct') == 100.0 and '從 YouTube 下載' in x.get('step', ''), x)
f.unlink()
# 下載工具不認得新參數 → 馬上照舊的再抓一次，並且記住
FakeP.script = ['opt', 'ok']; n0 = len(FakeP.made); x = {}
f = h2._yt_get(win, 'j2', x, 'abcdefghijk', str(tmp / 'ffmpeg.exe'), 5, win._ytdlp_paths())
c1, c2 = FakeP.made[n0].cmd, FakeP.made[n0 + 1].cmd
chk('工具不認得放慢的參數：改回原本的抓法、這一部照樣抓到', f.exists() and '--sleep-requests' in c1 and '--sleep-requests' not in c2 and '--retry-sleep' not in c2 and c2[c2.index('--retries') + 1] == '20' and win.__dict__.get('_yt_nosoft') is True and any('不認得' in t for t in win.wd), (c2, win.wd))
f.unlink(); FakeP.script = ['ok']; n0 = len(FakeP.made); h2._yt_get(win, 'j3', {}, 'abcdefghijk', 'ff', 5, win._ytdlp_paths()); chk('之後都照原本的（不會每部都先錯一次）', '--sleep-requests' not in FakeP.made[n0].cmd and len(FakeP.made) == n0 + 1)
for q in tmp.glob('*.yt.*'): q.unlink()
win = Win()
# 真的被擋：不是參數的問題，不要掉進「改回舊參數」
FakeP.script = ['bot']; n0 = len(FakeP.made)
try: h2._yt_get(win, 'j4', {}, 'abcdefghijk', 'ff', 5, win._ytdlp_paths()); e = ''
except RuntimeError as ex: e = str(ex)
chk('被擋：照實回報「被 YouTube 擋下來」，不當成參數問題', '被 YouTube 擋下來' in e and len(FakeP.made) == n0 + 1 and not win.__dict__.get('_yt_nosoft'), e)
# _yt_run：歇一下、被擋不馬上再撞
h2._yt_tool = lambda w_, x_, old=False: (None if old else w_._ytdlp_paths()); upd = []
real_tool = h2._yt_tool
def tool(w_, x_, old=False):
    upd.append(old); return None if old else w_._ytdlp_paths()
h2._yt_tool = tool
win = Win(); FakeP.script = ['ok']; x = {'st': 'wait'}; t0 = time.time()
h2._yt_run(win, 'k1', x, 'abcdefghijk', 'ff', 5, 2.0)
nx = win.__dict__.get('_yt_dl_next', 0)
chk('第一部：不用等；抓完記下「下一部最早什麼時候」（1～3 秒後，每次不一樣）', time.time() - t0 < 1.0 and 0.9 <= nx - time.time() + (time.time() - t0) <= 3.1 and getattr(win, 'ai', None), (time.time() - t0, nx - time.time()))
win.__dict__['_yt_dl_next'] = time.time() + 1.2; FakeP.script = ['ok']; x = {'st': 'wait'}; t0 = time.time(); steps = []
th = threading.Thread(target=h2._yt_run, args=(win, 'k2', x, 'abcdefghijk', 'ff', 5, 2.0)); th.start(); time.sleep(0.4); steps.append(x.get('step')); th.join(10)
chk('第二部：先歇到時間到才開始抓，畫面寫「歇一下再抓下一部」', 1.1 <= time.time() - t0 < 3.0 and '歇一下再抓下一部' in str(steps[0]), (time.time() - t0, steps))
gaps = []
for i in range(40): h2._yt_paced(win, 40.0); gaps.append(win.__dict__['_yt_dl_next'] - time.time())
chk('平常歇 20～60 秒、每次不一樣', 19.9 <= min(gaps) and max(gaps) <= 60.1 and len({round(g, 1) for g in gaps}) > 20 and 30 < sum(gaps) / len(gaps) < 50, (min(gaps), max(gaps)))
h2._yt_paced(win, 0); chk('gap 設 0＝不歇（給以後調）', near(win.__dict__['_yt_dl_next'], time.time(), 0.5))
win = Win(); FakeP.script = ['bot', 'ok']; upd.clear(); n0 = len(FakeP.made); x = {'st': 'wait'}
h2._yt_run(win, 'k3', x, 'abcdefghijk', 'ff', 5, 40.0)
chk('被擋：不馬上再撞第二次、不去換下載工具', len(FakeP.made) == n0 + 1 and True not in upd and x.get('st') == 'err' and '被 YouTube 擋下來' in x.get('msg', ''), (len(FakeP.made) - n0, upd, x))
chk('被擋：這台自己至少等 5 分鐘才抓下一部', win.__dict__['_yt_dl_next'] - time.time() >= 299, win.__dict__['_yt_dl_next'] - time.time())
win = Win(); FakeP.script = ['gone', 'ok']; upd.clear(); n0 = len(FakeP.made); x = {'st': 'wait'}
h2._yt_run(win, 'k4', x, 'abcdefghijk', 'ff', 5, 40.0)
chk('影片不見了：照舊（工具太舊才會換了再試；沒換就回報），歇的時間照平常', upd == [False, True] and len(FakeP.made) == n0 + 1 and '影片不見了' in x.get('msg', '') and win.__dict__['_yt_dl_next'] - time.time() <= 60.1, (upd, x))
x = {'st': 'wait', 'cancel': True}; win = Win(); win.__dict__['_yt_dl_next'] = time.time() + 30; t0 = time.time(); h2._yt_run(win, 'k5', x, 'abcdefghijk', 'ff', 5, 40.0)
chk('取消：不會卡在歇的那段時間', time.time() - t0 < 1 and x.get('st') == 'err')
h2.subprocess = real_sp; G['_no_window_kwargs'] = old_nw; h2._yt_tool = real_tool

# ── ④ 休息的時候幫手不要睡
h, S = mk()
chk('沒在休息：不用叫它醒著', h2.aw_hint(h) == 0)
S['yt_off'] = time.time() + 1800; a = h2.aw_hint(h); chk('休息 30 分鐘：叫它醒到休息完再多 3 分鐘', 1970 <= a <= 1981, a)
S['yt_off'] = time.time() + 99999; chk('最多 4 小時多一點（不會無限期不睡）', h2.aw_hint(h) == 14400 + 300)
S['yt_off'] = time.time() - 5; chk('休息完：不再叫', h2.aw_hint(h) == 0)
hw = H(); chk('幫手：沒人叫 → 照 Windows 的睡眠設定', h2.aw_on(hw) is False)
h2.aw_in(hw, 1980); chk('幫手：1060 說還要抓 → 先不睡', h2.aw_on(hw) and near(hw.__dict__['_hlp_aw_hold'], time.time() + 1980))
h2.aw_in(hw, 0); chk('幫手：1060 說不用了 → 馬上恢復', h2.aw_on(hw) is False)
h2.aw_in(hw, 10 ** 9); chk('幫手：再大的數字也只認 4 小時多一點', hw.__dict__['_hlp_aw_hold'] - time.time() <= 14400 + 301)
h2.aw_in(hw, 'abc'); chk('幫手：亂七八糟的值 → 當成不用', h2.aw_on(hw) is False)
# 真的走一次 1060 → 幫手（用真的 _hlp_http、_hlp_peer_in）
Wn = object.__new__(app.MainWindow); got = {}
Wn._hlp_role = lambda: 'light'; Wn._tailscale_refresh = lambda: None; Wn.tailscale_url = lambda: ''
Wn.__dict__['_hlp_aw_hold'] = 0
r = Wn._hlp_peer_in({'st': {}, 'aw': 1500}); chk('幫手收到 aw：記下來、照常回答', r.get('ok') and h2.aw_on(Wn))
r = Wn._hlp_peer_in({'st': {}}); chk('舊版 1060 沒送 aw：不動它（不會把別人設的清掉）', h2.aw_on(Wn))
r = Wn._hlp_peer_in({'st': {}, 'aw': 0}); chk('1060 說 0：解除', not h2.aw_on(Wn))
print('全部通過' if ok else '有失敗')
