"""📦▶ 舊 YouTube 帳號：一場從頭跑到尾（V1.5.87，使用者 12/26：「讓我看到 3060 開始跑，AI 都跑完，丟到 1060 待傳，在那位主播底下找得到這一場、看得到分析和截圖」）.

一場的步驟：改不公開 → 3060 從 YouTube 抓最高畫質（放它的 SSD 暫存）→ 傳到 1060 → 建場次、收進影片庫、截 60 張、排字幕 → 3060 看動作、AI 看跳舞 → 排 YouTube 上傳.
從「建場次」以後都是本來就有的程式（跟手機錄屏匯入同一條、跟平常的場次同一條），這裡只管前半段和「做到哪」。
「跑一場」＝按一次做一場；「每天自動做」＝照核對好的順序一直做（12/26 01:55「從頭到尾理一遍、今天就開始做」）：
・3060 手上等著看的不到 3 場才抓下一部（不閒著、也不會堆）；CPU／顯示卡照效能調度。
・R 槽裡舊帳號的最多 1.2 TB，滿了先不抓；上傳名額 1060 的監控優先，舊帳號用剩下的（以前積欠的還多就先 20 部）。
舊帳號上的影片不刪。做到一半關掉、更新：打開自己接著做。
"""
import bisect, json, os, re, sqlite3, sys, threading, time, urllib.error, urllib.request
from datetime import datetime
from pathlib import Path

RUN = 'yt_old_run.json'
SIDS = 9700000                                                                  # V1.6.11 ✂ SortCut 那批（畫面寫 S00001）
SID0 = 9500000                                                                  # 舊帳號的場次編號從這裡開始（畫面寫 Y0001；手機錄屏是 9000000 起、寫 P0001）
STEP = ['改成不公開', '3060 從 YouTube 下載', '傳到 1060', '建場次、收進影片庫、截 60 張', '3060 看動作、AI 看跳舞', '排進 YouTube 上傳']
_LK = threading.Lock()


def G(win): return sys.modules[type(win).__module__].__dict__
def O(win): return G(win)['_side_module']('oldyt')


def load(win):
    c = win.__dict__.get('_oldrun_d')
    if c is None: c = win.__dict__['_oldrun_d'] = O(win)._jl(win, RUN, {}) or {}
    if not c.get('v2'):                                                         # V1.5.90 一場可以有好幾段：以前的一筆＝一段
        for x in c.get('items') or []:
            if 'ps' not in x: x['ps'] = [{k: x.get(k) for k in ('v', 'w', 'd', 'z', 'jid', 'size') if x.get(k) is not None}]
        c['v2'] = 1
    c.setdefault('items', [])
    if 'auto' not in c: c['auto'] = 1; c['auto0'] = 1                           # auto0＝不是他按的，是預設；
    return c                                                                    # V1.6.06 使用者 12/26：「預設都要跑，要停在調度那邊停」（自己按過停的照他的）


def save(win):
    with _LK: O(win)._js(win, RUN, load(win))


GAP1 = 3600                                                                     # 中間斷不到這麼久＝同一場
BUF = 1.2e12                                                                    # R 槽給舊帳號的緩衝（使用者 12/26）
FREE = 100e9                                                                    # 影片庫那顆至少要剩這麼多才傳過來
BUFR = 2e11                                                                     # 3060 選了大硬碟以後：R 槽最多放這麼多（另外還有「最多幾支」，見 RB）
KEEP3 = 150e9                                                                   # 3060 那顆暫存硬碟至少留這麼多，不塞滿
AHEAD = 3                                                                       # 3060 手上最多幾場等著看動作、AI


def cur(win): return next((x for x in load(win)['items'] if x.get('st') == 'run' and int(x['k']) <= 3), None)      # 正在抓、傳、整理的那一部（一次一部）
def runs(win): return [x for x in load(win)['items'] if x.get('st') == 'run']


def left(win):
    """核對好、還沒做的大約幾部（給效能調度寫「還有幾部在等」）."""
    P = O(win).plan_now(win)                                                    # V1.6.13 不在這裡算（調度回報、首頁那一行會叫到）；還沒算好回 None
    return None if P is None else max(0, int(P['n']) - sum(len(vids(x)) for x in load(win)['items'] if x.get('st') in ('run', 'done'))) + sum(1 for x in runs(win) if int(x['k']) < 2)


def quota(win):
    """今天舊帳號可以放幾部進上傳：總共的（98）－每天新的；以前積欠的還超過 60 部就先 20 部."""
    try: cap = int((win._yt_w24() or {}).get('cap') or 98); new = float((win._yt_inflow() or {}).get('a7') or 50)
    except Exception: return 20
    O_ = olds(win, False); wait = sum(1 for i in win._yt_q().get('items') or [] if i.get('state') == 'wait' and int(i.get('sid') or 0) not in O_)
    return 20 if wait > 60 else int(max(20, min(60, cap - new - 5)))


def day_n(win, k='rel'): return sum(len(x['ps']) for x in load(win)['items'] if time.time() - float(x.get(k) or 0) < 86400)
def buf(win): return sum(int(x.get('size') or 0) for x in load(win)['items'] if x.get('sid') and x.get('up') != 'ready')


def auto(win, on):
    d = load(win); d['auto'] = int(bool(on)); d.pop('auto0', None); d['why'] = ''; d['er'] = 0; save(win)
    if on: kick(win)
    return {'ok': True, 'message': '開始每天自動做' if on else '停了：手上做到一半的會做完，不再抓新的'}


def held_by(win):
    """使用者在效能調度把 3060 的「舊 YouTube 帳號」按了先停 → 回原因."""
    try: return G(win)['_side_module']('sched').off(win, 'old_acct')
    except Exception: return ''


def up(win):
    """3060 現在連不連得到（關機、睡著、正在重開＝False）."""
    try: win._hlp_http('helper/oldget', data={'op': 'stat', 'id': '0' * 16}, timeout=8); return True
    except Exception: return False


WAITW = ('效能調度', '重開過', '硬碟不見')                                                    # 這些不是這一場壞掉：不算失敗，等一下再做


def fill(win):
    """自動的：該不該再抓一部. 回 ''＝加了一部；不然是現在在等什麼."""
    d = load(win)
    if any(int(x['k']) <= 1 and not x.get('jj') for x in runs(win)) or (not d.get('bufd') and cur(win)) or sum(1 for x in runs(win) if x.get('jj')) > 1: return ''      # V1.6.33 正在接成一支的（3060 自己在做）不擋下一部；最多兩場同時在接
    w = held_by(win)
    if w: return w + '，放行以後自己接著做'
    if d.get('bufd'):                                                           # V1.6.07 選了 3060 的暫存硬碟：不等 1060，一直抓到那顆剩 150 GB（使用者 12/26：「先把那顆硬碟填滿，一直下載、一直做」）
        try: z = d['bufi'] = win._hlp_http('helper/oldget', data={'op': 'linfo'}, timeout=15)
        except Exception: return '3060 沒開或連不到，開機以後自己接著做'
        if not z.get('dir'): return '3060 的暫存硬碟不見了（拔掉了？），插回來會自己接著做' if z.get('ok') else '3060 要更新到 V1.6.07 以上'
        if float(z.get('free') or 0) < KEEP3 + 30e9: return f"3060 的暫存硬碟快滿了（剩 {float(z['free']) / 1e9:.0f} GB），等做掉再抓"
        r, why = pick(win, first=True)
        if r and all(z.get('src') == 'sc' for z in r) and sum(1 for x in runs(win) if x.get('sc') and int(x['k']) <= 2) >= 3:      # 本機的不用先抓：手上留三場就好，位子給要下載的
            r = pick_yt(win)
            if not r: return ''.join(['SortCut 的先排了三場，做完再排'])
        if not r: return why
        _add(win, r); return ''
    n = sum(1 for x in runs(win) if int(x['k']) == 4)
    if n >= ahead(win): return f'3060 手上還有 {n} 場等著看，看完再抓'
    b = buf(win)
    if b >= BUF: return f'R 槽的緩衝滿了（{b / 1e12:.2f} TB），等傳掉再抓'
    if win._yt_state().get('pause_until', 0) > time.time() + 86400: return 'YouTube 上傳停著，先不抓'
    r, why = pick(win, first=True)
    if not r: return why
    _add(win, r); return ''


def olds(win, open_only=True):
    """舊帳號來的場次 {編號: 那一筆}；open_only＝還沒傳上 YouTube 的（不准照保留天數刪、不准自己排上傳）."""
    try: return {int(x['sid']): x for x in load(win)['items'] if x.get('sid') and not (open_only and x.get('up') == 'ready')}
    except Exception: return {}


def keep(win):
    """原檔保留期限用：這些先不要刪（順便記下哪些已經傳好）."""
    A = olds(win); ch = 0
    for i in (win._yt_q().get('items') or []) if A else []:
        x = A.get(int(i.get('sid') or 0))
        if x is not None and i.get('state') == 'ready' and x.get('st') == 'done': x['up'] = 'ready'; x['upt'] = round(time.time()); ch = 1; [x.pop(k, None) for k in ('parts', 'it', 'jid', 'nt', 'pct')]
    if ch: save(win); A = olds(win)
    return A


# ---------- 挑一場 ----------
_ALL = re.compile(r'(?<![A-Za-z0-9])ALL(?:\.\w{2,4})?\s*$')


def is_all(r):
    """檔名最後是 _ALL ＝使用者以前就合併好的一整場（YouTube 的標題會把底線變成空白）."""
    return bool(_ALL.search(str(r.get('f') or '').strip()) or _ALL.search(str(r.get('t') or '').strip()))


def vids(x): return [p['v'] for p in x.get('src') or x['ps']]                      # 這一場用到舊帳號上的哪幾部（合成一支以後也查得到）


def roster(win):
    """現在的主播名單（V1.6.14：用名字表，不去讀畫面上的清單——這裡是背景的線，一分鐘會問一次）."""
    for _ in range(3):
        try: return set(getattr(win, 'streamer_names', None) or {})
        except RuntimeError: time.sleep(0.05)                                   # 剛好有人在加、刪主播：再讀一次
    return set()


def bads(win):
    """V1.6.46 沒成功的先跳過：抓不到的（版權被擋、下架）一個月後才再試，其他一個禮拜. 以前失敗了又排回第一個，一直重挑同一部，連三次就把整條線停掉（12/27 18:05 停了一天多）."""
    try: B = G(win)['_side_module']('oldblk').bad(win)                          # V1.6.47 還被版權擋著的
    except Exception: B = set()
    n = time.time(); return {v for x in load(win)['items'] if x.get('st') == 'err' and n - float(x.get('et') or x.get('nt') or 0) < (30 if x.get('ms') or '先跳過' in str(x.get('msg')) or '影片不見了' in str(x.get('msg')) else 7) * 86400 for v in vids(x)} | B


def pick_yt(win):
    """照順序的下一場，只要舊 YouTube 的."""
    Q = [r for r in O(win).queue(win) if r.get('src') != 'sc']; done = {v for x in load(win)['items'] if x.get('st') != 'err' for v in vids(x)} | bads(win); RO = roster(win)
    return next((g for g in groups([r for r in Q if r['to'] in RO or r['to'].startswith('h_')]) if not any(r['v'] in done for r in g)), None)


def groups(L):
    """同一位、照時間排：前一段結束到下一段開始不到 1 小時＝同一場（以前錄影，PK 切換解析度就會斷成一段一段；跨半夜也算；中午一場、晚上一場差很多小時的是兩場）.
    → [[那幾部（照時間）]…]，照清單原本的順序. 時間重疊很多、超過 40 段、看不出時間的不放進來."""
    T = {}; own = {}; out = []; seen = set()
    for r in L:
        if r['w'] and r['h']: T.setdefault(r['to'], []).append(r)
    for A in T.values():
        g = []; end = 0; A = sorted(A, key=lambda r: (r['w'], r['v'])); K = []
        for r in A:                                                             # V1.5.93 同一段時間錄了兩份（短的八成以上都被長的蓋住）→ 只留長的
            p = K[-1] if K else None; ov = min(p['w'] + p['d'], r['w'] + r['d']) - r['w'] if p else 0
            if p and ov >= .8 * min(p['d'], r['d']):
                if r['d'] > p['d']: K[-1] = r
                continue
            K.append(r)
        IA = [is_all(r) for r in K]; AL = [r for r, x in zip(K, IA) if x]         # V1.6.01 _ALL＝已經合併好的一整場：自己一場；在它那段時間裡、加起來不比它長的零碎檔＝同一場的，不用做
        K = [r for r, x in zip(K, IA) if not x]                                  # V1.6.13 以前每一支 _ALL 都把整位的檔從頭看一遍（一位幾千部就是幾百萬次，真機上 D15 一直轉就是卡在這）→ 照時間排好，只看那一段
        if AL:
            W = [r['w'] for r in K]; gone = set()
            for a in AL:
                Z = [r for r in K[bisect.bisect_left(W, a['w'] - 120):bisect.bisect_left(W, a['w'] + a['d'] + GAP1)] if id(r) not in gone]
                if Z and sum(r['d'] for r in Z) <= a['d'] * 1.08 + 120: gone.update(id(r) for r in Z)
                own[a['v']] = [a]
            if gone: K = [r for r in K if id(r) not in gone]
        for r in K:
            if g and r['w'] - end < GAP1 and r['w'] - g[0]['w'] < 16 * 3600: g.append(r)
            else: g = [r]
            own[r['v']] = g; end = max(end if g[0] is not r else 0, r['w'] + r['d'])
    for r in L:
        g = own.get(r['v'])
        if g is None or id(g) in seen: continue
        seen.add(id(g))
        if len(g) <= 40 and all(b['w'] >= a['w'] + a['d'] - 120 for a, b in zip(g, g[1:])): out.append(g)
    return out


STOP3 = '連續 3 場沒成功，休息半小時再接著做'


def pick(win, vid='', first=False):
    """→ ([那一場的每一段], 不行的原因). 沒指定＝核對過的裡面最短、10 分鐘以上的一場；first＝照排好的順序拿第一場."""
    Q = O(win).queue(win); done = {v for x in load(win)['items'] if x.get('st') != 'err' for v in vids(x)}; RO = roster(win); isn = lambda u: u in RO or u.startswith('h_')
    if not Q: return None, '先核對主播：至少把一位「並入」或「新增」，才知道這一場是誰的'
    if vid:
        r = next((r for r in Q if r['v'] == vid), None)
        if not r: return None, '這一部的主播還沒核對（或已經有、重複、傳壞的）'
        if vid in done: return None, '這一部已經做過了'
        if not isn(r['to']): return None, '這位不在主播清單了，重新核對一次'
        if not r['w'] or not r['h']: return None, '檔名看不出開播時間，先換一部'
        g = next((g for g in groups([x for x in Q if x['to'] == r['to']]) if any(x['v'] == vid for x in g)), None)
        return (g, '') if g else (None, '這一部跟同一位的另一部時間重疊，先換一部')
    done |= bads(win); A = [g for g in groups([r for r in Q if isn(r['to'])]) if not any(r['v'] in done for r in g) and all(r['s'] == 'processed' for r in g)]
    if first and A:                                                             # V1.6.11 SortCut 三場、舊 YouTube 一場
        w = G(win)['_side_module']('oldsc').want(win); return next((g for g in A if all(r.get('src') == 'sc' for r in g) == w), A[0]), ''
    if first: return (A[0], '') if A else (None, '核對過的主播都做完了（檔名看不出時間的先沒做）')
    n = lambda g: sum(r['d'] for r in g); B = [g for g in A if n(g) >= 600] or A
    return (min(B, key=n), '') if B else (None, '核對過的主播裡沒有可以跑的（都做過了，或檔名沒有時間）')


def start(win, vid=''):
    if win._hlp_role(): return {'ok': False, 'message': '請在 1060 的網頁上按'}
    if cur(win) and not load(win).get('bufd'): return {'ok': False, 'message': '正在抓一部，等它傳到 1060 再按'}
    if not win._hlp_base(): return {'ok': False, 'message': '還沒設定 3060 幫手'}
    r, why = pick(win, vid)
    if not r: return {'ok': False, 'message': why}
    _add(win, r); win._wd_log('📦 舊 YouTube 帳號：開始跑一場'); kick(win); return {'ok': True, 'message': '開始跑一場'}


def _add(win, g):
    d = load(win); vs = {r['v'] for r in g}; r = g[0]; d['items'] = [x for x in d['items'] if not vs & set(vids(x))]
    d['items'].append({'v': r['v'], 'u': r['to'], 'nm': (getattr(win, 'streamer_names', {}) or {}).get(r['to']) or r.get('tn') or r['to'], 'w': r['w'], 'd': sum(x['d'] for x in g), 'f': (r['f'] or r['t'])[:120], 'ps': [dict({k: x[k] for k in ('v', 'w', 'd', 'z')}, **({'sc': 1, 'un': 1} if x.get('src') == 'sc' else {})) for x in g], **({'sc': 1} if all(x.get('src') == 'sc' for x in g) else {}),
                       'st': 'run', 'k': 0, 'msg': '開始', 't': round(time.time()), 'tk': {}})
    save(win)


def _free(win, x):
    for j in [x.get('jj')] + [p.get('jid') for p in x['ps'] + list(x.get('src') or [])]:      # V1.6.33 正在接的那件也叫它停
        if j:
            try: win._hlp_http('helper/oldget', data={'op': 'free', 'id': j}, timeout=10)
            except Exception: pass


def setbuf(win, p):
    """1060：選 3060 的暫存硬碟（空的＝不用）."""
    try: r = win._hlp_http('helper/oldget', data={'op': 'lbuf', 'p': str(p or '')[:240]}, timeout=20)
    except Exception: return {'ok': False, 'message': '連不到 3060'}
    if '編號不對' in str(r.get('message') or ''): return {'ok': False, 'message': '3060 要先更新到 V1.6.07 以上'}
    if not r.get('ok'): return r
    d = load(win); d['bufd'] = r.get('p') or ''; d.pop('bufi', None); d['nt'] = 0; save(win); kick(win); return {'ok': True, 'message': '之後先抓到這裡放著' if d['bufd'] else '不用暫存硬碟了（已經抓好的照樣做完）'}


def stop(win):
    x = cur(win)
    if not x: return {'ok': False, 'message': '現在沒有在跑'}
    if int(x['k']) >= 3: return {'ok': False, 'message': '場次已經在建了，後面照平常的排隊做，不用停'}
    x['st'] = 'err'; x['msg'] = '你停掉了'; save(win)
    _free(win, x); return {'ok': True, 'message': '停掉了'}


def kick(win):
    try: win._hlp_role() or names(win)
    except Exception: pass
    try: G(win)['_side_module']('oldlife').kick(win); lens_kick(win)             # V1.6.05 🏠 生活影片：抓到一半、刪到一半的接著做
    except Exception: pass
    try: G(win)['_side_module']('ailab').tick(win)                               # V1.6.50 🧪 AI 省電比較
    except Exception: pass
    try: G(win)['_side_module']('oldblk').tick(win)                              # V1.6.47 ⛔ 舊帳號被版權擋的
    except Exception: pass
    try: G(win)['_side_module']('olddel').kick(win); G(win)['_side_module']('oldsc').tick(win); weekly(win)                 # V1.6.08
    except Exception: pass
    try: G(win)['_side_module']('oldpre').kick(win)                             # V1.6.20 🗄 先看好、等上傳
    except Exception: pass
    try: G(win)['_side_module']('oldface').kick(win)                            # V1.6.24 🖼 H 級的大頭照
    except Exception: pass
    _kick(win)


def weekly(win):
    """清單滿 7 天：清晨 5～9 點自己重讀一次（大約 600 點額度）；沒成功隔天再試."""
    o = O(win); t = o._mt(win); now = time.time()
    if win._hlp_role() or not t or now - t < 7 * 86400 or not 5 <= datetime.now().hour < 9 or now - float(win.__dict__.get('_oldrun_wk') or 0) < 20 * 3600 or o.S(win)['run'] or not o._jl(win, o.TOK, {}).get('refresh'): return
    win.__dict__['_oldrun_wk'] = now; o._start(win, '讀清單（每週一次）', lambda: o._read(win))


def ahead(win):
    """3060 手上最多幾場等著看：從 3 場開始，看它有沒有閒著，一天調一格（2～6）."""
    d = load(win); n = max(2, min(6, int(d.get('ah') or AHEAD))); now = time.time(); n4 = sum(1 for x in runs(win) if int(x['k']) == 4)
    if d.get('auto') and not n4 and any(int(x['k']) < 4 for x in runs(win)): d['ah0'] = int(d.get('ah0') or 0) + 1
    if now - float(d.get('aht') or 0) > 86400:
        if d.get('aht') and AHEAD == 3: z = int(d.get('ah0') or 0); n = min(6, n + 1) if z >= 60 else max(2, n - 1) if z == 0 and n > 3 else n
        d.update(aht=now, ah0=0, ah=n)
    return n if AHEAD == 3 else AHEAD


def days(win):
    """最近 14 天：每天抓好幾場、幾 GB、AI 看完幾場、傳好幾場."""
    T = {}
    for x in load(win)['items']:
        for k, j in (('1', 0), ('4', 2)):
            t = float((x.get('tk') or {}).get(k) or 0)
            if t: z = T.setdefault(datetime.fromtimestamp(t).strftime('%Y-%m-%d'), [0, 0.0, 0, 0]); z[j] += 1; z[1] += (float(x.get('size') or 0) / 1e9 if j == 0 else 0)
        t = float(x.get('upt') or 0)
        if t: T.setdefault(datetime.fromtimestamp(t).strftime('%Y-%m-%d'), [0, 0.0, 0, 0])[3] += 1
    return [[k[5:].replace('-', '/'), a, round(b), c, u] for k, (a, b, c, u) in sorted(T.items())[-14:]]


def brief(win):
    """首頁那一行：(字, 要不要黃色)；沒在用回 None."""
    d = load(win); I = d['items']
    if not I: return None
    e = sum(1 for x in I if x.get('st') == 'err'); dn = sum(1 for x in I if x.get('st') == 'done'); L0 = left(win); L = L0 or 0; td = sum(1 for x in I if time.time() - float((x.get('tk') or {}).get('4') or 0) < 86400)
    bad = e >= 1 or '連續 3 ' in str(d.get('why') or '')
    return f"今天看完 {td} 場、一共 {dn} 場" + (f'，還有約 {L} 部' if L0 is not None else '') + (f'；⚠ {e} 場沒成功' if e else '') + (f"；{str(d['why'])[:40]}" if d.get('why') else ''), bad


def _kick(win):
    """每分鐘（和按下去的時候）：有還沒跑完的、線沒開 → 開一條. 很輕，畫面執行緒叫也可以."""
    if win._hlp_role(): return
    d = load(win)
    if not d.get('auto') and str(d.get('why') or '').startswith('連續 3 部沒成功'): d['auto'] = 1; d['er'] = 0; d['why'] = ''; save(win); win._wd_log('📦 舊 YouTube 帳號：上次是程式自己停的，現在接著做')      # V1.6.46 不是他按的
    if win.__dict__.get('_oldrun_on') or not (runs(win) or d.get('auto')): return
    win.__dict__['_oldrun_on'] = True; threading.Thread(target=_work, args=(win,), name='TikLiveOldRun', daemon=True).start()


def _gone(win): return G(win)['_app_closing']() or getattr(win, '_handoff', False) or G(win)['_side_module']('oldrun').__dict__ is not globals()      # 關程式、換新版（熱更新後這條線還是舊的）→ 收工，下一分鐘用新的接著做


def _again(win):
    """V1.6.33 以前「接不成一支」停下來的：做法改了，自己再做一次（只做這一次）."""
    d = load(win)
    if d.get('jfix'): return
    L = [x for x in d['items'] if x.get('st') == 'err' and '接不成一支' in str(x.get('msg') or '') and not x.get('sid') and int(x.get('k') or 0) == 1]
    for x in L: x.pop('jj', None); x.update(st='run', bad=0, jf=0, nt=0, msg='接成一支的做法改好了，再做一次')
    d['jfix'] = 1; save(win)


def _work(win):
    try:
        _again(win)
        while not _gone(win):
            d = load(win); now = time.time()
            if d.get('auto') and now > float(d.get('nt') or 0):
                w = fill(win); d['nt'] = now + 60 if w else 0
                if w != d.get('why'): d['why'] = w; save(win)
            L = [x for x in runs(win) if now >= float(x.get('nt') or 0)]; x = next((x for x in L if int(x['k']) > 3), None) or next(iter(sorted(L, key=lambda x: 0 if x.get('sc') and G(win)['_side_module']('oldsc').turn(win) else 1)), None)      # 等著看的先問一下（很快），再做抓檔那一部
            if x is None:
                if not runs(win) and not d.get('auto'): return
                time.sleep(3); continue
            _one(win, x)
            if _gone(win): return
            time.sleep(0.2)
    finally: win.__dict__['_oldrun_on'] = False


def _one(win, x):
    k0 = int(x['k']); d = load(win); wait = 0
    try: wait = [_s0, _s1, _s2, _s3, _s4, _s5][k0](win, x)                        # 回 None＝這一步好了；數字＝等幾秒再看
    except Stop: save(win); return
    except Exception as ex:
        if '授權過期' in str(ex):                                               # V1.5.93 不算失敗：等重新連結，每 10 分鐘看一次
            x['msg'] = '舊帳號的 Google 授權過期了：上面按「換一支帳號」重新連結一次，會自己接著做'; x['nt'] = time.time() + 600; d['why'] = x['msg']; save(win); return
        w_ = next((str(ex)[:120] for k_ in WAITW if k_ in str(ex)), '') or ('' if isinstance(ex, Fatal) or k0 not in (0, 1, 2) or up(win) else '3060 沒開或連不到，開機以後自己接著做')      # V1.6.06 3060 關機、重開、被調度停：不算失敗（以前 5 分鐘連不到就放棄這一場）
        if w_: x['msg'] = w_; x['nt'] = time.time() + 60; save(win); return
        x['bad'] = int(x.get('bad') or 0) + 1; x['msg'] = f'{str(ex)[:150]}'; wait = 60
        if x['bad'] >= 5 or isinstance(ex, Fatal):
            x['st'] = 'err'; x['et'] = round(time.time()); x['ms'] = int(isinstance(ex, Miss)); win._wd_log(f"📦 舊 YouTube 帳號：第 {k0 + 1} 步「{STEP[k0]}」沒成功：{str(ex)[:120]}"); d['er'] = int(d.get('er') or 0) + (0 if isinstance(ex, Miss) else 1)      # 影片本身抓不到的不算，不要因為這樣把自動的停掉
            if d['er'] >= 3 and d.get('auto'): d['er'] = 0; d['nt'] = time.time() + 1800; d['why'] = STOP3; win._wd_log('📦 舊 YouTube 帳號：連續 3 場沒成功，休息半小時再接著做下一場')      # V1.6.46 不再整條停掉（規則 5：不准有自己解不開的暫停）
        else: x['msg'] += f"（第 {x['bad']} 次，1 分鐘後再試）"
    else:
        if wait is None:
            x['tk'][str(k0)] = round(time.time()); x['bad'] = 0; x['k'] = k0 + 1
            if k0 == 3: d['er'] = 0
            if x['k'] >= len(STEP): x['st'] = 'done'; x['msg'] = '跑完了，排隊等上傳'; x.pop('it', None); win._wd_log('📦 舊 YouTube 帳號：一場從頭跑到尾了，排隊等上傳')
    x['nt'] = time.time() + float(wait or 0); save(win)


class Fatal(Exception): pass
class Miss(Fatal): pass                                                           # V1.6.41 影片在 YouTube 上就是抓不到（版權被擋、下架）：再試也一樣，跳過、換下一場
class Stop(Exception): pass


def drop(win, vs):
    """V1.6.23 分類改了（復原上一筆、換一位）：已經開始做、還沒建場次的先收回來，照新的分類重新排. 回 (收回幾場, 已經建好場次改不了的幾場)."""
    d = load(win); vs = set(vs); a = b = 0
    for x in list(d['items']):
        if x.get('st') != 'run' or not vs & set(vids(x)): continue
        if int(x['k']) >= 3: b += 1; continue
        x['st'] = 'err'; x['msg'] = '分類改了，重新排'; a += 1                     # 正在抓、傳的那條線看到不是 run 就停
        if x in d['items']: d['items'].remove(x)
        if not x.get('sc'): threading.Thread(target=_free, args=(win, x), daemon=True).start()
    if a: save(win)
    return a, b


def _chk(win, x):
    if x.get('st') != 'run' or _gone(win): raise Stop()


# ---------- 一步一步 ----------
def _no(x, i): return f'第 {i + 1}／{len(x["ps"])} 段 ' if len(x['ps']) > 1 else ''


def _s0(win, x):
    o = O(win)
    for i, p in enumerate(x['ps']):
        if p.get('un'): continue
        _chk(win, x); x['msg'] = _no(x, i) + '問 YouTube 現在的狀態'; st = o._state(win, p['v'])
        if not st: raise Fatal('YouTube 上找不到這一部')
        if st.get('privacyStatus') == 'private':
            e = o._priv(win, p['v'], 'unlisted')
            if e: raise RuntimeError('改不公開沒成功：' + e)
        r = next((r for r in o.rows(win) if r['v'] == p['v']), None)
        if r and r['p'] == 'private': r['p'] = 'unlisted'
        p['un'] = 1; save(win)


def _s1(win, x):
    w = held_by(win)
    if w: x['msg'] = w + '，放行以後自己接著做'; return 20
    for i, p in enumerate(x['ps']):
        while not p.get('size'):
            if p.get('sc'):                                                     # V1.6.11 本來就在 3060：不用下載，也不複製
                r = win._hlp_http('helper/oldget', data={'op': 'scopen', 'vid': p['v']}, timeout=30)
                if not r.get('ok'): raise Fatal(r.get('message') or '3060 上沒有這一部了') if '沒有這一部' in str(r.get('message')) else RuntimeError(r.get('message') or '3060 沒有回應')
                p['jid'] = r['id']; p['size'] = int(r['size']); save(win); break
            if not p.get('jid'):
                r = win._hlp_http('helper/oldget', data={'op': 'start', 'vid': p['v'], 'label': f"📦 @{x['u']}"[:80], 'who': x['nm']}, timeout=30)
                if not r.get('ok') or not r.get('id'): raise RuntimeError(r.get('message') or '3060 沒有開始（幫手要更新到 V1.5.87 以上）')
                p['jid'] = r['id']; x['msg'] = _no(x, i) + '3060 準備下載'; save(win)
            _chk(win, x); time.sleep(4)
            r = win._hlp_http('helper/oldget', data={'op': 'stat', 'id': p['jid']}, timeout=20); s = r.get('st')
            if s == 'done': p['size'] = int(r['size']); save(win); break
            if s == 'gone': p.pop('jid', None); raise RuntimeError('3060 重開過，重新下載')
            if s == 'err':
                p.pop('jid', None); m = str(r.get('msg') or ''); H = G(win)['_side_module']('hlp2')
                if any(b in m for b in H.YT_BLK): x['blk'] = int(x.get('blk') or 0) + 1; x['msg'] = f'{m[:80]} → 休息一下再抓'; save(win); return H.YT_REST[min(x['blk'], 4) - 1]
                if '影片不見了' in m and G(win)['_side_module']('oldblk').one(win, p['v']): raise Miss(_no(x, i) + '被版權擋住，先跳過這一場。到 YouTube 版權那一區切到 TPC20001 解除，解除了會自己再抓')      # V1.6.47
                if '影片不見了' in m: raise Miss(_no(x, i) + 'YouTube 不給抓（版權被擋或下架了），先跳過這一場')      # 12/27 LOG：同一部被版權擋的，一個下午抓了 19 次
                raise RuntimeError(m or '3060 下載沒成功')
            x['msg'] = _no(x, i) + str(r.get('step') or '')[:80]; x['pct'] = r.get('pct')
    if len(x['ps']) > 1 and not x.get('nojoin'):
        w = _join(win, x)
        if w: return w
    x['size'] = sum(int(p['size']) for p in x['ps'])


def _join(win, x):
    """V1.6.01 使用者 12/26：「同一場的都下載下來，一併處理，變成一支再傳 YouTube」→ 3060 接成一支（格式一樣直接接、不一樣用顯示卡轉）. V1.6.03 接不起來就停下來講原因，不收成零碎的（他：「不要零碎的，通通做成單支」）.
    V1.6.33 接的時候這條線去做別場（以前在這裡等，一接就是一個小時，後面的都不能抓）；同一個原因連續兩次就停下來，不要一直白做. 回幾秒後再看；接好回 None."""
    n = len(x['ps'])
    try:
        if not x.get('jj'):
            x['msg'] = f'{n} 段都抓好了，3060 接成一支'; save(win); r = win._hlp_http('helper/oldget', data={'op': 'join', 'ids': [p['jid'] for p in x['ps']], 'label': f"📦 @{x['u']}"[:80], 'who': x['nm']}, timeout=30)
            if '不認得' in str(r.get('message') or ''): x['msg'] = '等 3060 更新到 V1.6.01 以上才會接成一支'; save(win); return 300
            if not r.get('ok') or not r.get('id'): raise ValueError(str(r.get('message') or '3060 沒有開始接'))
            x['jj'] = r['id']; save(win); return 4
        _chk(win, x)
        try: r = win._hlp_http('helper/oldget', data={'op': 'stat', 'id': x['jj']}, timeout=20); x.pop('jn', None)
        except OSError:                                                         # 剛好沒回：等一下再問（它自己還在接）；連續 30 次才算連不到
            x['jn'] = int(x.get('jn') or 0) + 1
            if x['jn'] > 30: x.pop('jn'); raise
            return 20
        s = r.get('st')
        if s in ('err', 'gone'): raise ValueError(str(r.get('msg') or '3060 重開過'))
        if s != 'done': x['msg'] = f'{n} 段接成一支 ' + str(r.get('step') or '')[:60]; x['pct'] = r.get('pct'); return 15
        S0 = x['ps']; x['src'] = S0; x['ps'] = [{'v': S0[0]['v'], 'w': S0[0]['w'], 'd': sum(float(p['d']) for p in S0), 'z': int(r['size']), 'jid': x.pop('jj'), 'size': int(r['size']), 'un': 1, **({'sc': 1} if x.get('sc') else {})}]; x.pop('jf', None); save(win)
        for p in S0:
            try: win._hlp_http('helper/oldget', data={'op': 'free', 'id': p['jid']}, timeout=10)
            except Exception: pass
    except ValueError as ex:
        x.pop('jj', None); m = f'{n} 段接不成一支：{str(ex)[:90]}'
        if '不齊' in str(ex): _undo(x); x['k'] = 1
        elif not any(k in str(ex) for k in (*WAITW, '空間不夠', '取消了')):
            x['jf'] = int(x.get('jf') or 0) + 1
            if x['jf'] >= 2: x['jf'] = 0; raise Fatal(m)
        raise RuntimeError(m)


def _undo(x):
    """檔案不見、長度不對：回到「一段一段重新下載」."""
    if x.get('src'): x['ps'] = x.pop('src')
    for p in x['ps']: p.pop('jid', None); p.pop('size', None)
    x['k'] = 1; x.pop('xf', None)


def _tmp(win, p): return win._phr_root() / '_work' / f"old_{p['v']}.mp4"


# ---------- 1060 的 R 槽放幾支 ----------
# 使用者 12/27 03:08：「R 槽最多放 50 支，放滿就不再從 3060 拿；傳好、確定、刪掉以後，剩 40 支再補 10 支，不用一支一支補…早上場次比較少的時候去補」
RB = {'n': 50, 's': 10, 'h': 'auto'}                                            # 最多幾支、一次補幾支、什麼時候補（auto＝早上開播最少的 6 小時、all＝整天、或 '1-7'）


def dayn(win):
    """V1.6.64 使用者 12/30 23:34：「他們算是外來的，不要一直堆積在 R；預估明天會用到的才調進來，用不到的就停留在 3060」→ 一天傳得完幾支，加上已經排進上傳、還沒傳完的（最多 10 支，不然會斷貨）."""
    c = win.__dict__.get('_oldrun_dn'); now = time.time()
    if c and now - c[0] < 60: return c[1]
    try: r = max(10, int(quota(win))) + min(10, sum(1 for x in load(win)['items'] if x.get('rel') and x.get('up') != 'ready' and x.get('st') == 'done' and now - float(x['rel']) < 3 * 86400))
    except Exception: r = 20
    win.__dict__['_oldrun_dn'] = (now, r); return r


def rcfg(win):
    c = dict(RB, **{k: v for k, v in (load(win).get('rb') or {}).items() if k in RB}); n = min(max(10, min(200, int(c['n']))), dayn(win)); s = max(1, min(n // 2, int(c['s'])))
    h = str(c['h']); a, b = quiet(win) if h == 'auto' else (0, 24) if h == 'all' else [int(v) for v in h.split('-')]
    return {'n': n, 's': s, 'h': h, 'a': a, 'b': b}


def setrb(win, d):
    c = dict(load(win).get('rb') or {})
    try:
        if 'n' in d: c['n'] = max(10, min(200, int(d['n'])))
        if 's' in d: c['s'] = max(1, min(50, int(d['s'])))
    except (TypeError, ValueError): return {'ok': False, 'message': '數字不對'}
    if 'h' in d:
        if str(d['h']) not in ('auto', 'all', '1-7'): return {'ok': False, 'message': '不認得的時段'}
        c['h'] = str(d['h'])
    load(win)['rb'] = c; save(win); r = rcfg(win); kick(win); return {'ok': True, 'message': f"R 槽最多放 {r['n']} 支，剩 {r['n'] - r['s']} 支才補" + ('（只放一天傳得完的，其他留在 3060）' if r['n'] < int(c.get('n') or RB['n']) else '')}


def quiet(win):
    """早上開播最少的 6 個小時（看最近 14 天 1060 錄了誰、從幾點到幾點；在 4～15 點裡面挑）. 半天算一次；場次太少就用 7～13 點."""
    c = win.__dict__.get('_oldrun_qh'); now = time.time()
    if c and now - c[0] < 43200: return c[1]
    H = [0.0] * 24; n = 0; r = (7, 13)
    try:
        t0 = datetime.fromtimestamp(now - 14 * 86400).astimezone().isoformat(timespec='seconds')
        for a, b in win._web_db('SELECT started_at,ended_at FROM sessions WHERE id<9000000 AND started_at>=? AND ended_at IS NOT NULL', (t0,)) or []:
            try: a, b = datetime.fromisoformat(str(a)).timestamp(), datetime.fromisoformat(str(b)).timestamp()
            except ValueError: continue
            n += 1; b = min(b, a + 86400)
            while a < b: e = min(b, (a // 3600 + 1) * 3600); H[datetime.fromtimestamp(a).hour] += e - a; a = e
        if n >= 50: k = min(range(4, 10), key=lambda k: (sum(H[k:k + 6]), abs(k - 7))); r = (k, k + 6)
    except Exception: pass
    win.__dict__['_oldrun_qh'] = (now, r); return r


def rnum(win):
    """R 槽現在放著幾支舊的：正在傳過來的、還沒傳上 YouTube 的、傳好了還沒刪掉的（超過兩天還沒刪＝有收藏之類的，不算，免得卡住不補）."""
    keep(win); now = time.time(); n = 0
    try: vi = win._vb_index() or {}
    except Exception: vi = {}
    for x in load(win)['items']:
        if not x.get('sid'): n += int(x.get('st') == 'run' and bool(x.get('xf')))
        elif x.get('up') == 'ready': n += int(now - float(x.get('upt') or 0) < 2 * 86400 and bool(vi.get(int(x['sid']))))
        else: n += int(x.get('st') != 'err' or bool(vi.get(int(x['sid']))))
    return n


def room(win):
    """選了 3060 的大硬碟：1060 一批一批拿，不是傳掉一支就補一支. 回在等什麼，''＝可以拿."""
    d = load(win)
    if not d.get('bufd'): return ''
    c = rcfg(win); n = rnum(win); N, s = c['n'], c['s']; h = datetime.now().hour; on = c['a'] <= h < c['b']; t = f"{c['a']}～{c['b']} 點"; f = bool(d.get('rf')); w = ''
    if n >= N: f = False; w = f'R 槽先放一天傳得完的 {N} 支，剩 {N - s} 支再補'
    elif buf(win) >= BUFR: f = False; w = f'R 槽已經放了 {BUFR / 1e9:.0f} GB，等傳掉一些'
    elif f and not on and n >= 2 * s: f = False; w = f'R 槽有 {n} 支夠傳，{t}再補滿'
    elif not f and n > N - s: w = f'R 槽還有 {n} 支，剩 {N - s} 支再補'
    elif not f and not on and n >= s: w = f'R 槽還有 {n} 支，{t}再補'
    else: f = True
    if f != bool(d.get('rf')): d['rf'] = int(f); save(win)
    return ('抓好了，放在 3060 的大硬碟；' + w) if w else ''


def _s2(win, x):
    P_ = G(win)['_side_module']('oldpre')                                       # V1.6.20 🗄 先看好的正在看這一場：看完再傳
    w = '' if x.get('xf') else P_.wait(win, x)
    if w: x['msg'] = '抓好了；' + w; x['pct'] = None; return 30
    w = '' if x.get('xf') else room(win)                                        # 傳到一半的（重開過）：先傳完
    if w and not any(_tmp(win, p).exists() for p in x['ps']): x['msg'] = w; x['pct'] = None; return 30
    x['xf'] = 1
    for i, p in enumerate(x['ps']): _fetch(win, x, p, _no(x, i))


def _fetch(win, x, q, no):
    """從 3060 拿檔案：斷了從斷的地方接；硬碟或電腦忙就停一下；最快 60 MB/s，一批一批補的時候不趕，25 MB/s."""
    top = 25e6 if load(win).get('bufd') else 60e6
    p = _tmp(win, q); size = int(q['size']); p.parent.mkdir(parents=True, exist_ok=True); part = p.with_suffix('.part')
    if p.exists() and p.stat().st_size == size: return None
    import shutil
    if shutil.disk_usage(str(p.parent)).free < size + FREE: raise RuntimeError('影片庫那顆硬碟剩不到 100 GB，先不傳')
    drv = win._jh_hdd_drv(p); off = part.stat().st_size if part.exists() else 0
    if off > size: part.unlink(); off = 0
    pw = str(win._hlp_cfg().get('pw') or ''); h = {'X-Pw': pw, 'Range': f'bytes={off}-'}
    if pw: h['X-TLM-PW'] = pw
    if off < size:
        rq = urllib.request.Request(win._hlp_base() + '/api/pc/helper/oldfile?id=' + q['jid'], headers=h); op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try: r = op.open(rq, timeout=60)
        except urllib.error.HTTPError as ex:
            if ex.code == 404 and load(win).get('bufd') and not (win._hlp_http('helper/oldget', data={'op': 'linfo'}, timeout=15) or {}).get('dir'): raise RuntimeError('3060 的暫存硬碟不見了（拔掉了？），插回來會自己接著做')
            if ex.code == 404: _undo(x); raise RuntimeError('3060 上的檔不見了，重新下載')
            raise
        with r, open(part, 'ab') as f:
            if off and r.status != 206: raise RuntimeError('3060 不給接著傳')
            t0 = time.time(); n = 0; tp = 0.0
            while True:
                b = r.read(4 << 20)
                if not b: break
                f.write(b); n += len(b); _chk(win, x); w = n / top - (time.time() - t0)
                if w > 0: time.sleep(min(2.0, w))
                if time.time() - tp > 3:
                    tp = time.time(); x['pct'] = round((off + n) * 100 / size, 1); x['msg'] = f'{no}{(off + n) / 1e9:.1f}／{size / 1e9:.1f} GB'; tw = time.time()
                    while win._jh_scan_pause(drv) and time.time() - tw < 40: x['msg'] = no + '1060 忙，先停一下'; time.sleep(2); t0 += 2
    if part.stat().st_size != size: raise RuntimeError(f'傳到一半斷了（{part.stat().st_size / 1e9:.1f}／{size / 1e9:.1f} GB），接著傳')
    os.replace(part, p)


def _multi(win, x):
    """好幾段的一場：放成一個場次資料夾（每段一個 MP4，各自的開始時間）＋一條完整的聲音（中間斷掉的是靜音）. 後面跟平常的場次一樣收進影片庫."""
    import shutil, subprocess
    it = x['it']; sid = int(x['sid']); S0 = float(it['start']); g = G(win); stamp = datetime.fromtimestamp(S0).strftime('%Y%m%d-%H%M%S'); work = win._phr_root() / '_work'
    vd = work / f"session_{sid}_{x['u']}_{stamp}"; ad = work / f"session_{sid}_{x['u']}_{stamp}_m4a"; vd.mkdir(parents=True, exist_ok=True); ad.mkdir(parents=True, exist_ok=True); P = []
    for i, p in enumerate(x['ps']):
        f = vd / f'old_{stamp}_{i + 1:02d}.mp4'; a = _tmp(win, p)
        if a.exists(): os.replace(str(a), str(f))
        if not f.exists(): raise RuntimeError(f'第 {i + 1} 段的檔案不見了')
        P.append({'part': i + 1, 'file': f.name, 'start_epoch': float(p['w']), 'end_epoch': float(p['w']) + float(p['dur']), 'offset': 0, 'status': 'READY'})
    m4a = ad / f'old_{stamp}.m4a'; tmp = ad / f'old_{stamp}.part.m4a'; cmd = [win._experiment_ffmpeg(), '-hide_banner', '-loglevel', 'error', '-nostdin', '-y']
    for p in P: cmd += ['-i', str(vd / p['file'])]
    fl = ''.join(f"[{i}:a:0]aresample=48000,adelay={max(0, round((p['start_epoch'] - S0) * 1000))}:all=1[a{i}];" for i, p in enumerate(P)) + ''.join(f'[a{i}]' for i in range(len(P))) + f'amix=inputs={len(P)}:normalize=0:dropout_transition=0[a]'
    try: rc = subprocess.run(cmd + ['-filter_complex', fl, '-map', '[a]', '-c:a', 'aac', '-b:a', '96k', '-movflags', '+faststart', '-f', 'mp4', str(tmp)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=4 * 3600, **g['_no_window_kwargs'](idle=True)).returncode
    except subprocess.TimeoutExpired: rc = -1
    if rc == 0 and tmp.exists() and tmp.stat().st_size > 1000:
        os.replace(tmp, m4a); g['session_meta_path'](ad).write_text(json.dumps({'session_id': sid, 'username': x['u'], 'started_at': datetime.fromtimestamp(S0).astimezone().isoformat(timespec='seconds'), 'audio_file': m4a.name, 'audio_files': [m4a.name], 'status': 'READY', 'phone_rec': True}, ensure_ascii=False), encoding='utf-8')
    else: shutil.rmtree(ad, ignore_errors=True)                                 # 聲音接不起來：影片照收，只是沒有另外的錄音檔
    g['session_meta_path'](vd).write_text(json.dumps({'session_id': sid, 'username': x['u'], 'live_start': S0, 'phone_rec': True, 'orig': it['orig'], 'parts': P}, ensure_ascii=False), encoding='utf-8'); it['pstep'] = 1; save(win)


def tag(sid):
    """幫手頁、紀錄裡寫的場次號碼：Y0001（舊帳號）、P0001（手機）、#123."""
    s = int(sid); return f'S{s - SIDS:05d}' if s >= SIDS else f'Y{s - SID0:05d}' if s >= SID0 else f'P{s - 9000000:04d}' if s >= 9000000 else f'#{s}'


def seen(win, sid):
    """第 5 步現在怎樣：(一句話, 幾 %). 正在看＝幾 %；還沒輪到＝前面還有幾場."""
    H = win.__dict__.get('_hlp_s') or {}; now = time.time()
    for k, t in (('jh_p', '3060 正在看動作'), ('ai_p', '3060 的 AI 正在看')):
        p = H.get(k)
        if p and p[0] == sid and now - p[2] < 90: return f"{t} {p[1]:.0f}%" + (f'（{p[3]}）' if p[3] else ''), p[1]
    if tag(sid) in str(H.get('cur') or ''): return '3060 剛接到，準備開始', None
    c = win.__dict__.get('_oldrun_q')
    if not c or now - c[0] > 100: c = win.__dict__['_oldrun_q'] = (now, [int(x[0]) for x in win._jh_cands() or []])
    if sid in c[1]: n = c[1].index(sid); return (f'排隊中，前面還有 {n} 場' if n else '下一個就輪到它'), None
    return '等 3060', None


def names(win):
    """H 級的名字（不在主播清單，程式重開要再放回去）."""
    H = load(win).get('hs') or {}; NM = win.__dict__.get('streamer_names')
    if isinstance(NM, dict):
        for u, n in list(H.items()):
            if (win._rv_grades().get(u) or {}).get('g') == 'H': NM.setdefault(u, n)


def _mk_h(win, x):
    """V1.5.88 「新增」的主播：建在 H 級（不監控、不進主播清單的監控名單；跳舞、有趣的話、關鍵字預設都做）."""
    u = x['u']; gr = win._rv_grades()
    if not u.startswith('h_') or (gr.get(u) or {}).get('g') == 'H': return
    with G(win)['_RV_LOCK']: gr[u] = {'g': 'H', 't': round(time.time()), 'auto': 'old_yt'}
    win._rv_save(); load(win).setdefault('hs', {})[u] = x['nm']; save(win); names(win)
    try: win._talkon(); CF = win._jh_cfg(); CF['talkon'] = sorted({*CF.get('talkon', []), u}); win._jh_save('cfg')
    except Exception: pass


def _new_sid(win, x):
    _mk_h(win, x); b0 = SIDS if x.get('sc') else SID0
    DB = G(win)['DB_PATH']; con = sqlite3.connect(DB, timeout=60); iso = lambda t: datetime.fromtimestamp(t).astimezone().isoformat(timespec='seconds')
    try:
        con.execute('PRAGMA busy_timeout=60000'); con.execute('BEGIN IMMEDIATE')
        sid = int(con.execute('SELECT COALESCE(MAX(id),?) FROM sessions WHERE id>=? AND id<?', (b0, b0, b0 + 200000)).fetchone()[0]) + 1
        con.execute('INSERT INTO sessions(id,username,streamer_name,room_id,started_at,ended_at,live_start_epoch,time_source,status) VALUES(?,?,?,?,?,?,?,?,?)', (sid, x['u'], x['nm'], 'old_yt', iso(x['w']), iso(x['w'] + x['dur']), float(x['w']), 'OLD_YT', 'ENDED'))
        con.commit(); return sid
    except Exception:
        try: con.rollback()
        except Exception: pass
        raise
    finally: con.close()


def _face(win, x):
    """「新增」的主播沒有頭像：從影片裡拿一張（三成的地方、上面那一塊），做不出來就算了."""
    import subprocess
    try:
        if not x['u'].startswith('h_') or win._avatar_info(x['u']).get('avatar'): return
        r = subprocess.run([str(win._experiment_ffmpeg()), '-hide_banner', '-v', 'error', '-nostdin', '-ss', f"{x['ps'][0]['dur'] * .3:.1f}", '-i', str(_tmp(win, x['ps'][0])), '-frames:v', '1', '-vf', "crop='min(iw,ih)':'min(iw,ih)':(iw-ow)/2:(ih-oh)*0.25,scale=240:240", '-f', 'mjpeg', '-'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60, **G(win)['_no_window_kwargs'](low_priority=True))
        if len(r.stdout) > 1000: win._save_avatar_bytes(x['u'], r.stdout)
    except Exception: pass


def _s3(win, x):
    if not x.get('sid'):
        for i, p in enumerate(x['ps']):
            f = _tmp(win, p); d = float(G(win)['ffmpeg_info'](win._experiment_ffmpeg(), f)[3] or 0)
            if d < 5 or abs(d - p['d']) > max(60, p['d'] * .03): f.unlink(missing_ok=True); no_ = _no(x, i); _undo(x); raise RuntimeError(f"{no_}長度不對（拿到 {d / 60:.0f} 分鐘，原本是 {p['d'] / 60:.0f} 分鐘），重新下載")
            p['dur'] = d
        x['dur'] = max(p['w'] + p['dur'] for p in x['ps']) - x['w']; x['sid'] = _new_sid(win, x)
        x['it'] = {'id': 'old_' + x['v'], 'psid': x['sid'], 'u': x['u'], 'start': float(x['w']), 'dur': x['dur'], 'path': str(_tmp(win, x['ps'][0])), 'orig': x['f'], 'yt': False, 'pstep': 0}; save(win); _face(win, x)
    if len(x['ps']) > 1 and int(x['it'].get('pstep') or 0) < 1: x['msg'] = f"{len(x['ps'])} 段接成一場"; _multi(win, x)
    P = {'msg': ''}; x['msg'] = '收進影片庫、截 60 張'; x['pct'] = None; it = x['it']; tm = threading.Event()
    def show():
        while not tm.wait(2): x['msg'] = str(P.get('msg') or '').replace(win._sid_label(x['sid']), '').strip() or x['msg']; save(win)
    threading.Thread(target=show, name='TikLiveOldRunMsg', daemon=True).start()
    try: win._phr_sess_one(it, P)
    finally: tm.set()
    if int(it.get('pstep') or 0) < 5: raise RuntimeError(it.get('msg') or '還沒整理好')
    x['shot'] = it.get('perr') or ''
    if x.get('sc') and not x.get('aip'):                                        # V1.6.11 SortCut 看好的跳舞直接用；拿不到就這邊自己看
        x['msg'] = '放進 SortCut 看好的 AI'
        try: ok_ = G(win)['_side_module']('oldsc').ai(win, x)
        except Exception as ex: ok_ = False; x['aie'] = str(ex)[:80]
        if not ok_: win._wd_log(f"✂ {tag(x['sid'])} SortCut 的 AI 結果用不上，這邊自己看")
    if not x.get('sc') and not x.get('aip'):                                    # V1.6.20 🗄 在大硬碟等的時候就先看好了 → 直接用
        try: G(win)['_side_module']('oldpre').ai(win, x)
        except Exception as ex: x['aie'] = str(ex)[:80]
    for k in ('_vb_idx',): win.__dict__.get(k, {}).update(t=0)
                                                                                # V1.6.01 3060 那份先留著給它自己看動作、AI（不用再傳回去），看完才清（_s4）


def parts(win, x):
    """後面照平常排隊做的：各做好了沒."""
    s = int(x['sid']); D = win._jh_load('done', {}) or {}
    return {'motion': str(s) in D, 'ai': win._jh_ai_p(s).exists(), 'stt': (G(win)['_stt_subs_dir']() / f'{s}.json').exists(), 'prev': str(s) in win._vgi_done()}


def _s4(win, x):
    p = x['parts'] = parts(win, x); m_, x['pct'] = ('', None) if p['motion'] and p['ai'] else seen(win, int(x['sid'])); x['msg'] = '、'.join(t for t in ('看動作 ✔' if p['motion'] else '', 'AI 看跳舞 ✔' if p['ai'] else '', m_) if t)
    nohlp = str(x['sid']) in (win._jh_S().get('nohlp') or set()) or x['u'] in win._noai()
    if not (p['motion'] and (p['ai'] or nohlp)): return 10 if x['pct'] is not None else max(30, 6 * sum(1 for y in runs(win) if int(y['k']) == 4))      # V1.6.21 手上最多 50 場在等：問慢一點
    _free(win, x); return None                                                  # 看完了 → 3060 那份清掉


def _s5(win, x):
    q = quota(win); n = day_n(win)
    if n and n + len(x['ps']) > q: x['msg'] = f'等上傳名額（舊帳號今天 {n}／{q} 部，1060 的新場次優先）'; return 300
    r = win._yt_enqueue([x['sid']], 'rd')                                       # rd＝跟現在的穿插，新的兩部、舊的一部
    if not any(int(i.get('sid') or 0) == x['sid'] for i in win._yt_q().get('items') or []): raise RuntimeError('排不進上傳：' + str(r.get('message') or ''))
    x['rel'] = round(time.time())


# ---------- 舊帳號上可以刪的（V1.5.93 只列，不刪） ----------
def ready_del(win):
    """使用者 12/26：「要確保 TPC20003 已經有完整的檔案，20001 才可以刪」→ 每一段都要：傳好、YouTube 處理完、沒被版權擋、長度一樣（傳上去的檔就是這裡收的那個）. 回 {ok:[…], no:{原因: 幾部}}."""
    q = {}; no = {}; ok = []
    for i in win._yt_q().get('items') or []: q.setdefault(int(i.get('sid') or 0), []).append(i)
    try: B = {str(k) for k in ((win._yt_blk() or {}).get('v') or {})}
    except Exception: return {'ok': [], 'no': {'版權狀況讀不到，先都不算': 1}}
    for x in load(win)['items']:
        if x.get('st') != 'done' or not x.get('sid'): continue
        I = q.get(int(x['sid'])) or []; n = len(x['ps'])
        why = '還沒全部傳好' if len(I) < n or any(i.get('state') != 'ready' or not i.get('vid') for i in I) else '新的那一部被版權擋' if any(str(i['vid']) in B for i in I) else '這裡已經有別的處理' if x.get('gone') else ''
        if why: no[why] = no.get(why, 0) + n
        else: ok += [{'v': p['v'], 'u': x['u'], 'nm': x['nm'], 'w': p['w'], 'd': p['d'], 'sid': x['sid']} for p in x.get('src') or x['ps']]
    return {'ok': ok, 'no': no}


LENF = 'yt_old_len.json'


def _lens(win):
    c = win.__dict__.get('_oldrun_ln')
    if c is None: c = win.__dict__['_oldrun_ln'] = O(win)._jl(win, LENF, {}) or {}
    return c


def lens_kick(win):
    """重疊的那些場次實際錄了多長：背景一次量一場、歇 5 秒，電腦忙就不量（V1.6.09）. 量完存起來，不會再量."""
    if win.__dict__.get('_oldrun_lnon') or win._hlp_role() or not win.__dict__.get('_oldrun_lnq'): return
    win.__dict__['_oldrun_lnon'] = True
    def go():
        n = 0
        try:
            while win.__dict__.get('_oldrun_lnq') and not _gone(win):
                try: busy = win._busy_guard()[0]
                except Exception: busy = False
                if busy: time.sleep(30); continue
                sid = win.__dict__['_oldrun_lnq'].pop(0)
                if str(sid) in _lens(win): continue
                try: v = sum(float(x[1]) - float(x[0]) for x in win._hist_ranges(sid) or [])
                except Exception: v = 0
                _lens(win)[str(sid)] = round(v); n += 1
                if n % 10 == 0: O(win)._js(win, LENF, _lens(win))
                time.sleep(5)
        finally:
            if n: O(win)._js(win, LENF, _lens(win)); win.__dict__.pop('_oldrun_dp', None)
            win.__dict__['_oldrun_lnon'] = False
    threading.Thread(target=go, name='TikLiveOldLen', daemon=True).start()


def dups(win):
    """V1.6.03 使用者 12/26：「重疊的照 TikLive 的版本」. 舊帳號上、這邊也有的那些 → 可不可以刪（只列，不刪）.
    要：這邊那場全部傳上新的 YouTube、處理完、沒被擋；而且舊的沒有比這邊長很多（長很多＝這邊當時可能漏錄 → 留著、列出來）. 真的要刪之前還會再問 YouTube 兩邊的實際長度."""
    o = O(win); c = win.__dict__.get('_oldrun_dp')
    if c and time.time() - c[0] < 300: return c[1]
    o.plan(win); B = {}
    for v, sid, u, w, d in o.S(win).get('hv') or []:
        if sid < 9000000: B.setdefault(sid, []).append((v, u, w, d))            # 舊帳號自己收進來的、手機錄屏的不算「TikLive 有的」
    q = {}; no = {}; ok = []; lg = []; NM = getattr(win, 'streamer_names', {}) or {}; T = {x[2]: (x[0], x[1]) for L in o._have(win).values() for x in L}
    for i in win._yt_q().get('items') or []: q.setdefault(int(i.get('sid') or 0), []).append(i)
    try: bk = {str(k) for k in ((win._yt_blk() or {}).get('v') or {})}
    except Exception: bk = None
    try: vi = win._vb_index() or {}
    except Exception: vi = {}
    LN = _lens(win); win.__dict__['_oldrun_lnq'] = [s for s in B if str(s) not in LN]
    for sid, L in B.items():
        I = q.get(sid) or []; a, b = T.get(sid, (0, 0)); new = b - a; old = sum(x[3] for x in L)
        new = float(LN.get(str(sid)) or 0) or new                               # V1.6.09 量過的用量過的；沒量過先用開播～下播（不在這裡開檔案量：幾百場一次量，畫面等好幾分鐘）
        why = '版權狀況讀不到' if bk is None else '這邊只有紀錄、沒有影片' if not I and not vi.get(sid) else '這邊的還沒傳上新的 YouTube' if not I or any(i.get('state') != 'ready' or not i.get('vid') for i in I) or len(I) < int(I[0].get('n') or 1) else '新的那一部被版權擋' if any(str(i['vid']) in bk for i in I) else ''
        if old > new * 1.1 + 600: lg.append({'sid': sid, 'nm': NM.get(L[0][1], L[0][1]), 'w': round(min(x[2] for x in L)), 'o': round(old), 'n': round(new), 'k': len(L)}); continue
        if why: no[why] = no.get(why, 0) + len(L)
        else: ok += [x[0] for x in L]
    r = {'ok': ok, 'long': sorted(lg, key=lambda x: x['n'] - x['o']), 'no': no}; win.__dict__['_oldrun_dp'] = (time.time(), r); return r


def dups_pub(win):
    try: r = dups(win); return {'n': len(r['ok']), 'no': r['no'], 'nl': len(r['long']), 'long': r['long'][:30]}
    except Exception as ex: return {'n': 0, 'no': {f'算不出來（{type(ex).__name__}）': 1}, 'nl': 0, 'long': []}


def line(win):
    """LOG 用的一行（只有數字）."""
    d = load(win); I = d['items']
    if not I and not d.get('auto'): return ''
    n = lambda f: sum(1 for x in I if f(x)); C = [0] * 6
    for x in runs(win): C[min(5, int(x['k']))] += 1
    return f"📦 舊 YouTube 帳號：{'自動做' if d.get('auto') else '手動'}；跑完 {n(lambda x: x.get('st') == 'done')} 場（傳好 {n(lambda x: x.get('up') == 'ready')}）、沒成功 {n(lambda x: x.get('st') == 'err')}；進行中：下載 {C[0] + C[1]}、傳到這台 {C[2]}、整理 {C[3]}、等看 {C[4]}、等上傳名額 {C[5]}；今天排上傳 {day_n(win)}／{quota(win)}；緩衝 {buf(win) / 1e12:.2f} TB{'；' + str(d['why'])[:60] if d.get('why') else ''}"


# ---------- 給其他程式問 ----------
def cands(win, done, dk='done'):
    """看動作那條線：舊帳號等著看動作的場次."""
    out = []
    for s, x in olds(win).items():
        if (int(x.get('k') or 0) == 4 if dk == 'done' else int(x.get('k') or 0) >= 4 and (G(win)['_stt_subs_dir']() / f'{s}.json').exists()) and str(s) not in done and x['u'] not in (win._jh_pz() or ()): g = (win._jh_grades() or {}).get(x['u'], 'N'); out.append((s, x['u'], g, float(x['w']), float(x['w'] + x['dur'])))
    return out


def mix(A, B):
    """舊的一場、新的兩場、舊的一場…（A＝舊、B＝新）：兩邊都往前走，新下播的不會被擋住."""
    out = []; a, b = list(A), list(B)
    while a: out.append(a.pop(0)); out += b[:2]; del b[:2]
    return out + b


def held(win):
    """還沒輪到它上傳的（自己排的先不要排它）."""
    return {s for s, x in olds(win).items() if int(x.get('k') or 0) <= 5 and x.get('st') != 'done'}


def all_n(win):
    """清單裡 _ALL 的有幾部、幾位（清單沒換就不重算）."""
    R = O(win).rows(win); c = win.__dict__.get('_oldrun_all')
    if not c or c[0] is not R: A = [r for r in R if is_all(r)]; c = win.__dict__['_oldrun_all'] = (R, [len(A), len({r.get('u') or r.get('g') for r in A})])
    return c[1]


def info(win):
    d = load(win); I = d['items']; act = [x for x in I if x.get('st') == 'run']; ac_ = [x for x in act if int(x['k']) >= 5][:3] + [x for x in act if int(x['k']) == 4 and x.get('pct') is None][:4] + [x for x in act if int(x['k']) == 2 and not x.get('xf')][:3] + [x for x in act if int(x['k']) == 4 and x.get('pct') is not None] + [x for x in act if int(x['k']) < 4 and (int(x['k']) != 2 or x.get('xf'))]; L = ([x for x in I if x.get('st') != 'run'][-4:] + ac_)[-12:]; q = {}
    for i in win._yt_q().get('items') or []: q[int(i.get('sid') or 0)] = i
    out = []
    for x in L:
        y = {k: x.get(k) for k in ('v', 'u', 'nm', 'w', 'd', 'f', 'st', 'k', 'msg', 'pct', 'size', 'sid', 't', 'shot', 'tk', 'sc', 'aip')}; y['np'] = len(vids(x)); y['one'] = int(bool(x.get('src')))
        if x.get('sid'):
            i = q.get(int(x['sid'])) or {}; y['lb'] = win._sid_label(x['sid']); y['parts'] = parts(win, x); y['up'] = i.get('state') or ''; y['url'] = i.get('url') or ''
        out.append(y)
    done = sum(1 for x in I if x.get('st') == 'done')
    return {'L': out[::-1], 'step': STEP, 'busy': bool(cur(win)), 'auto': int(d.get('auto') or 0), 'why': d.get('why') or '', 'days': days(win), 'ah': int(d.get('ah') or 3), 'bufd': d.get('bufd') or '', 'bufi': {k: (d.get('bufi') or {}).get(k) for k in ('free', 'total', 'n', 'b')} if d.get('bufd') else None, 'pre': sum(1 for x in act if int(x['k']) == 2), 'all': all_n(win), 'n': {'done': done, 'up': sum(1 for x in I if x.get('up') == 'ready'), 'run': len(act), 'err': sum(1 for x in I if x.get('st') == 'err'), 'today': day_n(win), 'q': quota(win), 'buf': buf(win), 'cap': BUF}, 'rb': dict(rcfg(win), have=rnum(win), on=int(d.get('rf') or 0)) if d.get('bufd') else None, 'del': (lambda r: {'n': len(r['ok']), 'no': r['no']})(ready_del(win)), 'dup': O(win).later(win, 'dup', lambda: dups_pub(win))}


# ---------- 3060 那一邊 ----------
BUFF, BUFN = 'yt_old_buf.json', 'TikLive 舊帳號暫存'


def _bufc(win): return O(win)._jl(win, BUFF, {}) or {}


def h_dir(win):
    """抓好的放哪裡：使用者選了 3060 的暫存硬碟就放那裡（不見了就講，不偷偷換地方），沒選＝工作暫存."""
    d = str(_bufc(win).get('dir') or '')
    if not d: return win._hlp_jdir() / 'old'
    if not Path(d).is_dir(): raise RuntimeError('3060 的暫存硬碟不見了（拔掉了？）')
    return Path(d) / BUFN


def h_dirs(win):
    """可能放著檔案的每個地方（換過硬碟，以前那顆的也找得到）."""
    c = _bufc(win); return [win._hlp_jdir() / 'old'] + [Path(d) / BUFN for d in dict.fromkeys([c.get('dir') or '', *(c.get('old') or [])]) if d]


def h_buf(win, p):
    """選／取消 3060 的暫存硬碟."""
    c = _bufc(win); o = str(c.get('dir') or '')
    if p:
        q = G(win)['_side_module']('oldlife')._ok(p)
        if q is None: return {'ok': False, 'message': '3060 上沒有這個資料夾（C 槽不給選）'}
        try: (q / BUFN).mkdir(exist_ok=True)
        except OSError: return {'ok': False, 'message': '這個資料夾不能寫入'}
        p = str(q)
    if o and o != p: c['old'] = [x for x in dict.fromkeys([o, *(c.get('old') or [])]) if x != p][:5]
    c['dir'] = p; O(win)._js(win, BUFF, c); return {'ok': True, 'p': p}


def h_info(win):
    import shutil
    d = str(_bufc(win).get('dir') or '')
    if not d or not Path(d).is_dir(): return {'ok': True, 'dir': ''}
    F = [f.stat().st_size for f in (Path(d) / BUFN).glob('*.mp4')] if (Path(d) / BUFN).is_dir() else []; u = shutil.disk_usage(d); return {'ok': True, 'dir': d, 'free': u.free, 'total': u.total, 'n': len(F), 'b': sum(F)}


def h_do(win, d):
    """POST helper/oldget（要密碼）：start＝抓一部最高畫質放在暫存；stat＝做到哪；free＝不用了刪掉. 只收影片編號."""
    if not win._hlp_role(): return {'ok': False, 'message': '這台不是幫手版'}
    op = str(d.get('op') or ''); J = win.__dict__.setdefault('_hlp_j', {}); H = G(win)['_side_module']('hlp2')
    if op in ('lls', 'lhas', 'lkeep'): return G(win)['_side_module']('oldlife').h_do(win, d)      # V1.6.05 🏠 生活影片存到使用者選的資料夾
    if op in ('scfind', 'scset', 'sclist', 'scopen', 'scres', 'scdel', 'scth'): return G(win)['_side_module']('oldsc').h_do(win, d)      # V1.6.11 ✂
    if op in ('prinf', 'prssd', 'prego', 'prnet', 'prpx', 'prst', 'prfree', 'prtk'): return G(win)['_side_module']('oldpre').h_do(win, d)      # V1.6.20 🗄
    if op in ('avface', 'avget'): return G(win)['_side_module']('oldface').h_do(win, d)      # V1.6.24 🖼
    if op == 'linfo': return h_info(win)
    if op == 'lbuf': return h_buf(win, str(d.get('p') or '')[:240])
    if op == 'start':
        vid = str(d.get('vid') or ''); ff = win._experiment_ffmpeg()
        if not re.fullmatch(r'[A-Za-z0-9_-]{11}', vid): return {'ok': False, 'message': '影片編號不對'}
        if not ff: return {'ok': False, 'message': '3060 沒有 FFmpeg'}
        h_sweep(win); jid = os.urandom(8).hex(); x = J[jid] = {'st': 'wait', 'pct': 0, 't': time.time(), 'cancel': False, 'kind': 'oldlife' if d.get('life') else 'oldget', 'label': str(d.get('label') or '')[:80], 'who': str(d.get('who') or '')[:60], 'fn': '舊帳號的影片', 'step': '▶ 等著下載', 'best': 1}
        threading.Thread(target=_h_run, args=(win, jid, x, vid, ff, H), name='TikLiveHelperOld', daemon=True).start(); return {'ok': True, 'id': jid}
    if op == 'join':
        ids = [str(i) for i in d.get('ids') or []][:40]; ff = win._experiment_ffmpeg()
        if len(ids) < 2 or not ff or any(h_file(win, i) is None for i in ids): return {'ok': False, 'message': '要接的檔案不齊'}
        jid = os.urandom(8).hex(); x = J[jid] = {'st': 'wait', 'pct': 0, 't': time.time(), 'cancel': False, 'kind': 'oldget', 'label': str(d.get('label') or '')[:80], 'who': str(d.get('who') or '')[:60], 'fn': f'{len(ids)} 段接成一支', 'step': '等著接'}
        threading.Thread(target=_h_join, args=(win, jid, x, ids, ff), name='TikLiveHelperJoin', daemon=True).start(); return {'ok': True, 'id': jid}
    if op == 'lend':                                                            # 1060 要這台看的那支，這台本來就有 → 直接用，不用再傳一次
        a = h_file(win, str(d.get('from') or '')); t = str(d.get('to') or '')
        if a is None or not re.fullmatch(r'[0-9a-f]{8,32}', t) or a.stat().st_size != int(d.get('size') or 0): return {'ok': False}
        b = win._hlp_jdir() / f'{t}.part'
        if b.name in win.__dict__.get('_oldrun_ld', {}): return h_lend(win, a, b)
        try: b.unlink(missing_ok=True); os.link(a, b); return {'ok': True}
        except OSError: pass
        return h_lend(win, a, b)                                                # 不同顆硬碟：慢慢複製到 SSD 再看（1060 會一直問到好）
    jid = str(d.get('id') or '')
    if not re.fullmatch(r'[0-9a-f]{16}', jid): return {'ok': False, 'message': '編號不對'}
    x = J.get(jid); f = h_file(win, jid)
    if op == 'free':
        if x: x['cancel'] = True
        if G(win)['_side_module']('oldsc').is_jid(win, jid): return {'ok': True}      # SortCut 那批的原檔：用完也不刪
        try: f and f.unlink()
        except OSError: pass
        return {'ok': True}
    if op == 'stat':
        if f: return {'ok': True, 'st': 'done', 'size': f.stat().st_size}
        if not x: return {'ok': True, 'st': 'gone'}
        if x.get('kept'): return {'ok': True, 'st': 'done', 'size': 0}
        return {'ok': True, 'st': 'err' if x['st'] == 'err' else 'run', 'pct': x.get('pct'), 'step': x.get('step'), 'msg': x.get('msg')}
    return {'ok': False, 'message': '不認得'}


def _h_run(win, jid, x, vid, ff, H):
    st = win.__dict__.setdefault('_hlp2_dl', threading.Lock())                   # 跟 YouTube 舊場次共用：這台一次只下載一部
    try:
        with st:
            if x.get('cancel'): raise RuntimeError('取消了')
            h_dir(win); x['t1'] = time.time(); tool = H._yt_tool(win, x)
            if not tool: raise RuntimeError('YouTube 下載工具沒裝好')
            x['st'] = 'run'; H._yt_pause(win, x); blk = False
            while G(win)['_side_module']('sched').job_hold(win, x) and not x.get('cancel'): time.sleep(1)
            if x.get('cancel'): raise RuntimeError(x.get('why') or '取消了')
            try: f = H._yt_get(win, jid, x, vid, ff, 40, tool)
            except RuntimeError as e: blk = any(b in str(e) for b in H.YT_BLK); raise
            finally: H._yt_paced(win, H.YT_GAP, blk)
        D = h_dir(win); D.mkdir(parents=True, exist_ok=True); x['step'] = '存到暫存硬碟'; G(win)['_calm_move'](win, f, D / f'{jid}.mp4'); x['gb'] = round((D / f'{jid}.mp4').stat().st_size / 1e9, 2); x['st'] = 'taken'; x['step'] = '抓好了，等 1060 來拿'
    except Exception as ex: x['st'] = 'err'; x['msg'] = str(ex)[:160]
    finally:
        x['end'] = time.time(); win._hlp_joblog(x)
        for f in win._hlp_jdir().glob(f'{jid}.yt.*'):
            try: f.unlink()
            except Exception: pass


def _h_join(win, jid, x, ids, ff):
    """好幾段 → 一支. 大小、格式都一樣：直接接（不重新壓），接縫各解 4 秒檢查；不一樣或檢查沒過：一段一段用顯示卡轉成最常見的大小（黑邊補滿、不變形），再直接接.
    V1.6.33 以前是全部一起轉：只要第二段以後有一段中途換過畫面大小，FFmpeg 會整個重來、第一段那麼長的內容就不見了；做完一個小時量長度才發現，又從頭做（12/27 LOG：同一場白做 5 次、4 個半小時）."""
    import collections, shutil, subprocess
    g = G(win); C = g['_side_module']('sched'); D = h_dir(win); F = [h_file(win, i) for i in ids]; t = D / f'{jid}.tmp.mp4'; lst = D / f'{jid}.txt'; T_ = []; E = collections.deque(maxlen=4)
    def run(cmd, tot, lab, b=0.0):
        E.clear(); p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **g['_no_window_kwargs'](low_priority=True)); C.box(win, p)
        th = threading.Thread(target=lambda: [E.append(z) for z in p.stderr], name='TikLiveJoinErr', daemon=True); th.start()
        try:
            for l in p.stdout:
                if x.get('cancel') or g['_app_closing'](): p.kill(); raise RuntimeError('取消了')
                m = re.match(rb'out_time_(?:us|ms)=(\d+)', l)
                if m: x['pct'] = round(min(99.0, (b + int(m.group(1)) / 1e6) * 100 / max(1.0, tot)), 1); x['step'] = f"{lab} {x['pct']:.0f}%"
            r = p.wait() == 0; th.join(3); return r
        finally:
            if p.poll() is None: p.kill()
    def why():
        """FFmpeg 最後說的那一句（檔名、路徑拿掉）."""
        z = (E[-1] if E else b'').decode('utf-8', 'replace').strip(); return re.sub(r"[A-Za-z]:[\\/][^'\"]*|'[^']*'|\[[^\]]*@[^\]]*\]|/\S+", '', z).strip(' :')[:70]
    ln = lambda f: float(g['ffmpeg_info'](ff, f)[3] or 0) if f.exists() else 0.0
    near = lambda a_, b_, k=.02: abs(a_ - b_) <= max(5, b_ * k)
    def real(f):
        """這一段真正有畫面的長度（只讀不解碼；檔頭寫的不一定準）."""
        r = subprocess.run([str(ff), '-hide_banner', '-v', 'error', '-nostdin', '-progress', 'pipe:1', '-i', str(f), '-map', '0:v:0', '-c', 'copy', '-f', 'null', '-'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=3600, **g['_no_window_kwargs'](low_priority=True)).stdout
        m = re.findall(rb'out_time_(?:us|ms)=(\d+)', r or b''); return int(m[-1]) / 1e6 if m else 0.0
    def aud(f, tot):
        """V1.6.38 聲音真的解開來有多長（檔頭寫的會騙人：幾段聲音的格式不一樣，照抄接起來，長度看起來對，解出來卻亂掉、變好幾倍長）. 對＝True."""
        p = subprocess.Popen([str(ff), '-hide_banner', '-v', 'quiet', '-nostdin', '-i', str(f), '-map', '0:a:0', '-ac', '1', '-ar', '8000', '-f', 's16le', '-'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, **g['_no_window_kwargs'](low_priority=True)); C.box(win, p); n = 0
        try:
            while True:
                b = p.stdout.read(1 << 20)
                if not b: break
                n += len(b); x['step'] = f'檢查聲音 {min(100, n / 160 / max(1.0, tot)):.0f}%'
                if x.get('cancel') or g['_app_closing'](): raise RuntimeError('取消了')
        finally:
            if p.poll() is None: p.kill()
            p.wait()
        return near(n / 16000, tot, .03)
    def glue(L, tot, lab):
        lst.write_text(''.join("file '" + str(f).replace('\\', '/').replace("'", "'\\''") + "'\n" for f in L), encoding='utf-8')
        return run(base + ['-f', 'concat', '-safe', '0', '-i', str(lst), '-map', '0:v:0', '-map', '0:a:0?', '-c', 'copy', '-movflags', '+faststart', str(t)], tot, lab) and near(ln(t), tot)
    try:
        x['st'] = 'run'; x['t1'] = time.time(); I = [g['ffmpeg_info'](ff, f) for f in F]; tot = sum(float(i[3] or 0) for i in I); ok = False; sz = sum(f.stat().st_size for f in F); fr = lambda k: shutil.disk_usage(str(D)).free >= sz * k + 50e9
        if any(not i[0] or not i[3] for i in I): raise RuntimeError('有一段讀不到畫面')
        if not fr(1.3): raise RuntimeError('3060 的暫存硬碟空間不夠')
        base = [str(ff), '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-progress', 'pipe:1']
        def snd(f):
            r = subprocess.run([str(ff), '-hide_banner', '-nostdin', '-i', str(f)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=60, **g['_no_window_kwargs']()); return b'Audio:' in (r.stderr or b'')
        A = [snd(f) for f in F]
        if len({i[:3] for i in I}) == 1 and len(set(A)) == 1 and glue(F, tot, '直接接'):
            at = 0.0; ok = True
            for i in I[:-1]:
                at += float(i[3]); r = subprocess.run([str(ff), '-hide_banner', '-v', 'error', '-nostdin', '-ss', f'{max(0.0, at - 2):.2f}', '-i', str(t), '-t', '4', '-f', 'null', '-'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=300, **g['_no_window_kwargs'](low_priority=True))
                if r.returncode or (r.stderr or b'').strip(): ok = False; break
            ok = ok and (not A[0] or aud(t, tot))
        if not ok:
            try: t.unlink(missing_ok=True)
            except OSError: pass
            if not fr(2.4): raise RuntimeError('3060 的暫存硬碟空間不夠')
            W = {}
            for i in I: W[i[:2]] = W.get(i[:2], 0) + float(i[3])
            w, h = max(W, key=W.get); w -= w % 2; h -= h % 2; e = win._video_encoder(ff); n = len(F); at = 0.0; got = 0.0
            for k, f in enumerate(F):
                o_ = D / f'{jid}.{k}.tmp.mp4'; T_.append(o_); d = float(I[k][3])
                vf = f'scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p'      # V1.6.38 畫面、聲音一定要分開兩條：寫在同一條裡，影片中途換一次畫面大小（PK）聲音就會從頭補一段空白，7.5 小時的變 20.7 小時（檔頭寫的長度還是對的，看不出來）
                q = run(base + ['-i', str(f)] + ([] if A[k] else ['-f', 'lavfi', '-t', f'{d:.3f}', '-i', 'anullsrc=r=48000:cl=stereo']) + ['-map', '0:v:0', '-map', '0:a:0' if A[k] else '1:a:0', '-vf', vf, '-af', 'aresample=48000:async=1000,aformat=channel_layouts=stereo', *win._video_encoder_args(e), '-c:a', 'aac', '-b:a', '160k', str(o_)], tot, f'大小不一樣，第 {k + 1}／{n} 段轉成一樣的', at); y = ln(o_)
                if not q: raise RuntimeError(f'第 {k + 1} 段轉不好：{why() or "FFmpeg 沒說原因"}')
                if not near(y, d, .03) and not near(y, real(f), .03): raise RuntimeError(f'第 {k + 1} 段轉完長度不對（原本 {d / 60:.0f} 分、轉完 {y / 60:.0f} 分）')
                at += d; got += y
            if glue(T_, got, '轉好了，接成一支') and not aud(t, got): raise RuntimeError('接起來的聲音長度不對')
            elif not near(ln(t), got): raise RuntimeError(f'接起來的檔案不對（應該 {got / 60:.0f} 分、接完 {ln(t) / 60:.0f} 分）{why()}')
        os.replace(t, D / f'{jid}.mp4'); x['st'] = 'taken'; x['pct'] = 100; x['step'] = '接好了'
    except Exception as ex: x['st'] = 'err'; x['msg'] = str(ex)[:160]
    finally:
        x['end'] = time.time(); win._hlp_joblog(x)
        for f in (t, lst, *T_):
            try: f.unlink()
            except OSError: pass


def mine(win, sid):
    """3060 手上還留著這一場（不用先搬到中繼）."""
    try: return int(sid) >= SID0 and any(p.get('jid') for p in (olds(win).get(int(sid)) or {}).get('ps') or [])
    except Exception: return False


def lend(win, sid, size, to):
    """1060：這一場 3060 手上還留著同一個檔 → 請它直接用（省一趟來回）；沒有就 False，照平常的傳."""
    try:
        x = olds(win).get(int(sid)) if int(sid) >= SID0 else None
        j = next((p['jid'] for p in (x or {}).get('ps') or [] if p.get('jid') and int(p.get('size') or 0) == int(size)), ''); t0 = time.time()
        while j and time.time() - t0 < 2700 and not G(win)['_app_closing']():     # 在暫存硬碟的：3060 自己慢慢搬到 SSD（最多等 45 分）
            r = win._hlp_http('helper/oldget', data={'op': 'lend', 'from': j, 'to': to, 'size': int(size)}, timeout=20)
            if r.get('ok') or not r.get('wait'): return bool(r.get('ok'))
            time.sleep(3)
        return False
    except Exception: return False


def h_lend(win, a, b):
    """暫存硬碟 → SSD：開一條線慢慢複製，1060 每 3 秒問一次."""
    import shutil
    L = win.__dict__.setdefault('_oldrun_ld', {}); k = b.name; z = L.get(k)
    if z == 'run': return {'ok': False, 'wait': 1}
    if z == 'ok': L.pop(k); return {'ok': b.exists()}
    if z == 'err': L.pop(k); return {'ok': False}
    if shutil.disk_usage(str(b.parent)).free < a.stat().st_size + 30e9: return {'ok': False}
    L[k] = 'run'; ck = b.with_suffix('.cp')
    def go():
        try: G(win)['_thr_copy'](a, ck, stop=G(win)['_app_closing']); os.replace(ck, b); L[k] = 'ok'
        except Exception:
            L[k] = 'err'
            try: ck.unlink()
            except OSError: pass
    threading.Thread(target=go, name='TikLiveOldLend', daemon=True).start(); return {'ok': False, 'wait': 1}


def h_sweep(win):
    """沒人拿的刪掉：工作暫存 3 天；使用者選的暫存硬碟 60 天（平常看完 1060 就會叫它清）."""
    for d in h_dirs(win):
        try:
            for f in d.glob('*.mp4'):
                if time.time() - f.stat().st_mtime > (1 if f.name.endswith('.tmp.mp4') else 3 if d == win._hlp_jdir() / 'old' else 60) * 86400: f.unlink()      # V1.6.33 接到一半程式關掉留下的半成品：一天就清
        except Exception: pass


def h_file(win, jid):
    if not re.fullmatch(r'[0-9a-f]{16}', str(jid or '')) or not win._hlp_role(): return None
    return G(win)['_side_module']('oldsc').h_path(win, jid) or next((f for f in (d / f'{jid}.mp4' for d in h_dirs(win)) if f.exists()), None)
