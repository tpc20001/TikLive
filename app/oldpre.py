"""🗄 倉庫流程：大硬碟放、SSD 看、看好了等上傳（V1.6.20，使用者 12/27 02:08）.

使用者：「M 槽就是 SortCut 所有的檔案…可以允許他到 T 槽去做 SSD 的分析，不會在 HDD 讀很久，之後再回到 HDD，等待上傳」「HDD 放哪裡、SSD 用哪一顆讓我來設定」「4080 用 TikLive 的幫手來做這些事，永遠當個幫手」.

做法（原檔從頭到尾都留在大硬碟，不搬、不改）：
  大硬碟上的一支 → 慢慢複製一份到 SSD → 在 SSD 上給 AI 看 → 結果交給 1060 存好 → 刪掉 SSD 那一份 → 原檔在大硬碟等上傳.
  輪到上傳的時候（oldrun 第 4 步）直接用這份結果，不用再看一次.
誰做：3060 和 4080 各兩條線（一支在看、下一支先複製好）. 新下播的場次永遠優先：有新的在排隊，這邊停在原地讓它先（最多讓 45 分鐘，不會永遠輪不到）.
4080（V1.6.49，使用者 12/28 23:41）：先做 TPC20001 還沒看的——自己從 YouTube 抓 360p 來看，結果傳回 1060，原檔一律 3060 抓、1060 傳；20001 沒得做（被 YouTube 擋、做完了）才做別的：
  在家 → 跟 3060 拿 SortCut 的原檔；在外面 → 不拿家裡的檔（省公司的流量），休息或看 20003 的舊場次.
開關：效能調度的「舊 YouTube 帳號」（3060、4080 各一格）；這裡另外有「先看好」和「4080 一起幫忙」.
"""
import gzip, hashlib, ipaddress, json, os, re, shutil, subprocess, sys, threading, time, urllib.parse, urllib.request
from pathlib import Path

STF, RESD, WORK = 'yt_old_pre.json', 'pre_ai', 'TikLive 工作暫存'
KEEP_SSD, KEEP_1060, YIELD = 40e9, 15e9, 2700
NEW = 'V1.6.20'
UNL = 60                                                                        # 4080 先看用的：一天最多把幾部「私人」改成「不公開」（一部 51 點額度，不搶上傳的；本來抓原檔前就要改，只是提早）
_LK = threading.RLock()


def G(win): return sys.modules[type(win).__module__].__dict__
def M(win, n): return G(win)['_side_module'](n)
def O(win): return M(win, 'oldyt')
def R(win): return M(win, 'oldrun')
def S(win): return win.__dict__.setdefault('_oldpre', {'cl': {}, 'now': {}, 'why': {}, 'run': set(), 'hi': {}, 't': 0, 'bad': {}, 'rest': {}})


def load(win):
    d = S(win).get('d')
    if d is None: d = O(win)._jl(win, STF, {}); d = S(win)['d'] = d if isinstance(d, dict) else {}; d.setdefault('R', {}); d.setdefault('on', 1); d.setdefault('b', 1)
    return d


def save(win):
    with _LK: O(win)._js(win, STF, load(win))


# ---------- 結果放哪（1060 的 SSD，用掉就刪） ----------
def _rp(win, k): return Path(G(win)['PACKAGE_ROOT']) / '_DB_SSD' / RESD / (hashlib.sha1(str(k).encode()).hexdigest()[:20] + '.json.gz')


def res(win, k):
    """這一支先看好的結果；沒有 → None."""
    if (load(win)['R'].get(str(k)) or {}).get('st') != 'ok': return None
    try: return json.loads(gzip.decompress(_rp(win, k).read_bytes()).decode('utf-8'))
    except Exception: return None


def _put(win, k, r):
    p = _rp(win, k); p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp'); tp.write_bytes(gzip.compress(json.dumps(r).encode('utf-8'), 5)); os.replace(tp, p)


def used(win, ks):
    """放進場次了：結果檔刪掉，記一筆「用掉了」."""
    n = 0
    for k in ks:
        z = load(win)['R'].get(str(k))
        if z and z.get('st') == 'ok': z['st'] = 'used'; n += 1; _rp(win, k).unlink(missing_ok=True)
    if n: save(win)


# ---------- 要看哪些（1060） ----------
def key(x):
    """一場的編號：接成一支的跟單獨那一段分開算."""
    n = len(x.get('src') or []); return f"{x['v']}+{n}" if n else x['v']


def _ok(win, k, now):
    z = load(win)['R'].get(str(k)) or {}
    return not (z.get('st') in ('ok', 'used') or z.get('st') == 'err' and (int(z.get('try') or 0) >= 3 or now < float(z.get('nx') or 0)))


def cands(win, far=False):
    """還沒看、可以先看的，照先後：①抓好在等的（馬上要用）②SortCut 還沒看的：核對好的主播 → 還沒核對的. 排除、生活、重複、這邊已經有的都不看.
    far＝在外面的 4080：舊 YouTube 的一段一段自己抓."""
    now = time.time(); L = []; busy = set(); o = R(win); hdd = o.load(win).get('bufd')
    for x in o.runs(win):
        if int(x['k']) >= 3 or x.get('xf'): busy |= set(o.vids(x)); continue      # 已經在 1060、正在傳過去的：照原本的做
        if x.get('sc') or not x['ps'] or not hdd: continue                        # SortCut 的在下面；沒選大硬碟＝抓好馬上傳走，不在這裡先看
        P = x.get('src') or x['ps']; w = key(x); one = {'k': w, 'x': x['v'], 'nm': x['nm'], 'src': 'y', 'd': round(sum(float(p['d']) for p in P))}
        if not _ok(win, w, now) or len(P) > 1 and all((load(win)['R'].get(p['v']) or {}).get('st') == 'ok' for p in P): continue      # V1.6.49 一段一段都看好了：不用再看接好的
        if far:
            for p in P:
                if p.get('un') and _ok(win, p['v'], now): L.append({'k': p['v'], 'x': x['v'], 'nm': x['nm'], 'src': 'y', 'd': round(float(p['d'])), 'yt': p['v']})
        elif int(x['k']) == 2 and x['ps'][0].get('jid') and x['ps'][0].get('size') and len(x['ps']) == 1: L.append(dict(one, jid=x['ps'][0]['jid'], size=int(x['ps'][0]['size'])))
    for x in o.load(win)['items']:
        if x.get('st') == 'done': busy |= set(o.vids(x))
    P = O(win).plan_now(win); W = []
    if P is None: return L, None
    Q = O(win).S(win).get('Q') or {}
    for z in P['P']:
        if z['st'] in ('join', 'new', ''): W += [(r, z) for r in Q.get(z['k'], ()) if r.get('src') == 'sc' and r.get('na')]      # 核對表本來就排好了：核對過的在前面、照等級
    n = 0
    for r, z in W:
        if r['v'] in busy or not _ok(win, r['v'], now): continue
        L.append({'k': r['v'], 'x': r['v'], 'nm': z['tn'] or z['name'], 'src': 'sc', 'd': int(r['d']), 'size': int(r['z']), 'jid': M(win, 'oldsc').jid(r['v'])}); n += 1
    return L, n


def ahead(win):
    """V1.6.49 TPC20001 還沒輪到抓原檔的：照排好的順序，一段一段給 4080 先看（10 分鐘整理一次）."""
    s = S(win); c = s.get('y1')
    if c and time.time() - c[0] < 600: return c[1]
    o = R(win)
    if O(win).plan_now(win) is None: return c[1] if c else []
    Q = [r for r in O(win).queue(win) if r.get('src') != 'sc']; no = {v for x in o.load(win)['items'] if x.get('st') != 'err' for v in o.vids(x)} | o.bads(win); RO = o.roster(win)
    L = [{'k': r['v'], 'x': g[0]['v'], 'nm': g[0].get('tn') or g[0]['to'], 'src': 'y', 'd': round(float(r['d'])), 'yt': r['v'], 'pv': int(r.get('p') == 'private')}
         for g in o.groups([r for r in Q if r['to'] in RO or r['to'].startswith('h_')]) if all(r['s'] == 'processed' and r['v'] not in no for r in g) for r in g]
    s['y1'] = (time.time(), L); return L


def _day(win):
    d = load(win); t = time.strftime('%Y%m%d')
    if (d.get('unl') or [''])[0] != t: d['unl'] = [t, 0]
    return d['unl']


def y1(win):
    """4080 現在可以自己抓的 TPC20001：(清單, 為什麼沒有)."""
    s = S(win); now = time.time(); z = float((H(win, '4080').__dict__.get('_hlp_s') or {}).get('yt_off') or 0)
    if now < z: return [], f"YouTube 在擋，休息到 {time.strftime('%H:%M', time.localtime(z))}"
    A = [u for u in cands(win, True)[0] if u.get('yt')] + [u for u in ahead(win) if _ok(win, u['k'], now)]; full = _day(win)[1] >= UNL or now < float(s.get('unl') or 0)
    L = [u for u in A if not (full and u.get('pv'))]; return L, '' if L or not A else '今天改不公開的額度用完了，明天接著'


def first(win, h):
    """4080 的「YouTube 舊場次」（20003）要不要先讓：20001 還有得做就讓. 回原因；'' ＝不用讓."""
    try:
        s = S(win); c = s.get('y1n')
        if not c or not c[1] or time.time() - c[0] > 5400 or M(win, 'sched').boosted(h, 'yt_old'): return ''
        return '先做 TPC20001 的'
    except Exception: return ''


def _busy(win):
    """3060 現在專心看新下播的（看動作、AI 有在排），而且沒有正在跑舊的."""
    try: J = (win._hlp_ping() or {}).get('jobs') or []; return any(j.get('k') in ('jh', 'ai', 'emb') for j in J) and not any(j.get('k') == 'pre' and j.get('st') == 'run' and '停在原地' not in str(j.get('step')) for j in J)
    except Exception: return False


def _take(win, m, far, w=None):
    """拿一支：另一台正在做的那一場不碰. w＝剛剛斷掉的那一支（1060 換新版、連線斷一下）：那台還在做它，排第一個接著等."""
    s = S(win)
    if m == '4080':
        L, y = y1(win); s['y1n'] = (time.time(), len(L)); s['y1w'] = y
        if not far: L = L + cands(win)[0]                                       # 在家、20001 沒得做：跟 3060 拿 SortCut 的
    else: L, _n = cands(win, far)
    if w: L.sort(key=lambda u: u['k'] != w)
    with _LK:
        for u in L:
            c = s['cl'].get(u['x'])
            if c and (c != m or not u.get('yt')) or u['k'] in s['cl'].get('=', set()): continue
            s['cl'][u['x']] = m; s['cl'].setdefault('=', set()).add(u['k']); return u
    return None


def _give(win, u):
    s = S(win)
    with _LK:
        s['cl'].get('=', set()).discard(u['k'])
        if not any(q.get('u', {}).get('x') == u['x'] and q.get('u') is not u for q in s['now'].values()): s['cl'].pop(u['x'], None)


def wait(win, x):
    """oldrun 第 3 步（傳到 1060）之前問：這一場正在先看 → 看完再傳."""
    c = S(win)['cl']; m = next((c[v] for v in [x['v'], *R(win).vids(x)] if v in c), ''); return f'{m} 正在看，看完再傳到 1060' if m else ''


# ---------- 看好的放進場次（1060） ----------
def ai(win, x):
    """這一場先看好了 → 放進去，後面不用再看. 回 True＝放好了."""
    if not x.get('sid') or x.get('aip'): return bool(x.get('aip'))
    sid = int(x['sid'])
    if win._jh_ai_p(sid).exists(): x['aip'] = 1; return True
    P = x.get('src') or x['ps']; w = key(x); a = res(win, w); T = sum(float(p['d']) for p in P)
    if a: ks, L = [w], [a]
    else: ks = [p['v'] for p in P]; L = [res(win, k) for k in ks]
    if not L or any(not q for q in L) or abs(sum(float(q.get('dur') or 0) for q in L) - T) > max(8, T * .03): return False
    fs = [Path(str(f)) for f in (win._vb_index(True).get(sid) or []) if str(f).lower().endswith('.mp4')]
    if len(fs) != 1: return False
    win._jh_ai_put(sid, fs[0].name, M(win, 'oldsc').merge(L)); x['aip'] = 1; used(win, ks); return True


def _late(win, u):
    """看完的時候場次已經建好了：馬上放進去."""
    try:
        x = next((x for x in R(win).runs(win) if (x['v'] == u['x'] or u['x'] in R(win).vids(x)) and x.get('sid') and not x.get('aip')), None)
        if x is None: return
        if x.get('sc'): M(win, 'oldsc').ai(win, x)
        else: ai(win, x)
        R(win).save(win)
    except Exception: pass


# ---------- 派工作（1060） ----------
def H(win, m): return win if m == '3060' else M(win, 'hlp2').P(win)
def _gone(win): return G(win)['_app_closing']() or getattr(win, '_handoff', False) or M(win, 'oldpre').__dict__ is not globals()


def _stop(win, m):
    """現在為什麼不派給這一台（空＝可以）."""
    d = load(win); h = H(win, m); C = M(win, 'sched')
    if not d.get('on'): return '先看好：你關掉了'
    if m == '4080':
        if not d.get('b'): return '你沒有勾 4080 幫忙'
        if not M(win, 'hlp2').on(win): return '還沒設定第二台幫手（工具 → 🤝 幫手電腦）'
    w = C.off(h, 'old_acct')
    if w: return w
    if time.time() < float(S(win)['rest'].get(m) or 0): return '連著 5 支沒成功，歇半小時再試'
    if m == '3060' and M(win, 'sched').labhold(win): return '3060 現在讓給唱歌實驗室'
    try:
        if shutil.disk_usage(str(Path(G(win)['PACKAGE_ROOT']))).free < KEEP_1060: return '1060 放結果的硬碟快滿了，先不看'
    except OSError: pass
    i = h._hlp_ping()
    if not i: return f'{m} 沒開或連不到，開了自己接著做'
    if i.get('role') != 'helper': return f'{m} 的 TikLive 還沒設成幫手版'
    if not (i.get('ai') or {}).get('ok'): return f'{m} 的 AI 元件還不能用'
    return M(win, 'help60').why(win, h)                                          # V1.6.64 舊的夠傳一天了：先幫 1060


def _far(win): return bool(H(win, '4080').far())
def _save(win):                                                                 # 公司、還沒說過的網路才省；手機熱點全速
    try: return bool(H(win, '4080').save())
    except Exception: return _far(win)


def _call(win, h, d, tmo=30):
    try: r = h._hlp_http('helper/oldget', data=d, timeout=tmo)
    except RuntimeError as ex: raise Off(str(ex)[:120])                         # 沒設定、被調度停：不是這一支的問題
    if not r.get('ok') and str(r.get('message') or '') in ('不認得', '編號不對'): raise Old()
    return r


class Old(Exception): pass
class Off(Exception): pass                                                      # 那台不見了、被叫先停：不是這一支壞掉


def _bad(g):
    """那台說不行：是現在不能做（硬碟不在、滿了、叫先停）→ 等一下再來；不然就是這一支有問題."""
    g = str(g or '沒有開始')[:120]; return Off(g) if g.startswith('🚦') or '先不' in g else RuntimeError(g)


def _wait(win, h, jid, now, tot=8 * 3600):
    """等那台看完 → 結果."""
    t1 = time.time(); miss = 0
    while True:
        if _gone(win): raise Off('1060 要關了')
        time.sleep(5)
        try: r = h._hlp_http(f'helper/stt?id={jid}', timeout=60); miss = 0
        except Exception:
            miss += 1
            if miss >= 24: raise Off('連不到，等它回來')
            continue
        st = r.get('st'); now.update(pct=r.get('pct'), pz=int(bool(r.get('pz'))))
        if st in ('run', 'wait'):
            if r.get('pz'): t1 += 5
            if time.time() - t1 > tot:
                try: h._hlp_http('helper/cancel', data={'id': jid}, timeout=10)
                except Exception: pass
                raise RuntimeError('看太久了')
            continue
        if st == 'done' and isinstance(r.get('ai'), dict): return r['ai']
        if st == 'gone': raise Off('那台重開過')
        raise _bad(r.get('message') or '沒有結果')


def _stat(win, h, jid, now):
    """等 3060 轉好 480p."""
    miss = 0; t0 = time.time()
    while True:
        if _gone(win): raise Off('1060 要關了')
        if time.time() - t0 > 6 * 3600: raise RuntimeError('3060 轉 480p 太久了')
        time.sleep(4)
        try: r = _call(win, h, {'op': 'prst', 'id': jid}, 20); miss = 0
        except Old: raise
        except Exception:
            miss += 1
            if miss >= 24: raise Off('連不到 3060')
            continue
        if r.get('st') == 'done' and int(r.get('size') or 0): return int(r['size'])
        if r.get('st') == 'gone': raise Off('3060 重開過')
        if r.get('st') == 'err': raise _bad(r.get('msg') or '3060 轉 480p 沒成功')
        now.update(pct=r.get('pct'), step='3060 先轉成 480p')


def _urls(win):
    """4080 去哪裡跟 3060 拿檔：區網的、Tailscale 的都給，它自己試. 只給位址，不給 3060 的代碼和密碼（拿檔用一支檔一張的臨時票）."""
    L = [win._hlp_base()]; s = S(win); t = s.get('ts')
    if not t or time.time() - t[0] > 600:
        try: t = s['ts'] = (time.time(), str((win._hlp_http('helper/peer', data={}, timeout=15) or {}).get('ts') or ''))
        except Exception: t = (0, '')
    return list(dict.fromkeys('{0.scheme}://{0.netloc}'.format(urllib.parse.urlsplit(u)) for u in [*L, t[1]] if u))


def _unl(win, u):
    """私人的先改成不公開，4080 才抓得到（抓原檔之前本來就要改的）."""
    o = O(win); v = u['yt']
    try:
        a = o._state(win, v)
        if not a: raise RuntimeError('YouTube 上找不到這一部')
        if a.get('privacyStatus') == 'private':
            e = o._priv(win, v, 'unlisted')
            if e: raise RuntimeError('改不公開沒成功：' + e)
            _day(win)[1] += 1; save(win)
    except RuntimeError as ex:
        if '額度' in str(ex) or '授權' in str(ex): S(win)['unl'] = time.time() + 6 * 3600; raise Off(str(ex)[:120])
        raise
    r = next((r for r in o.rows(win) if r['v'] == v), None)
    if r and r['p'] == 'private': r['p'] = 'unlisted'
    u['pv'] = 0


def _one(win, m, u, now):
    """一支：交給那台 → 等 → 結果."""
    h = H(win, m); lb = {'label': f"🗄 {u['nm']}"[:80], 'who': str(u['nm'])[:60], 'dur': u['d'], 'key': u['k']}
    if m == '3060':
        r = _call(win, h, dict(lb, op='prego', id=u['jid']))
        if not r.get('ok'): raise _bad(r.get('message') or '3060 沒有開始')
        now['step'] = '複製到 SSD、看'; return _wait(win, h, r['id'], now)
    if u.get('yt'):                                                             # 在外面：自己從 YouTube 抓 480p
        HL = M(win, 'hlp2')
        if u.get('pv'): now['step'] = '改成不公開'; _unl(win, u)
        try: r = h._hlp_http('helper/aiyt', data={'vid': u['yt'], 'lo': 1, 'rate': 1 if _save(win) else 5, 'gap': HL.YT_GAP, 'pre': 1, **{k: lb[k] for k in ('label', 'who')}, 'fn': '先看好'}, timeout=60)
        except RuntimeError as ex: raise Off(str(ex)[:120])
        if not r.get('ok') or not r.get('id'): raise _bad(r.get('message') or '4080 沒有開始')
        now['step'] = '從 YouTube 抓 360p、看'
        try: a = _wait(win, h, r['id'], now); h.__dict__['_hlp_s']['yt_blk'] = 0; return a
        except RuntimeError as ex:
            if any(b in str(ex) for b in HL.YT_BLK): z = h.__dict__['_hlp_s']; n = z['yt_blk'] = int(z.get('yt_blk') or 0) + 1; z['yt_off'] = time.time() + HL.YT_REST[min(n, 4) - 1]; raise Off('YouTube 在擋，休息一下')
            if '影片不見了' in str(ex): M(win, 'oldblk').one(win, u['yt'])              # 是版權的話記進清單，讓他去解除
            raise
    far = _far(win); jid, size, px = u['jid'], u['size'], ''
    try:
        if far:
            r = _call(win, win, dict(lb, op='prpx', id=jid))
            if not r.get('ok'): raise _bad(r.get('message') or '3060 沒有開始轉')
            px = jid = r['id']; size = _stat(win, win, px, now)
        try: bw = max(1.0, min(200.0, float(h.raw().get('bw') or 20)))
        except Exception: bw = 20.0
        tk = _call(win, win, {'op': 'prtk', 'id': jid})
        if not tk.get('ok'): raise _bad(tk.get('message'))
        r = _call(win, h, dict(lb, op='prnet', id=jid, size=size, urls=_urls(win), tk=tk['tk'], rate=min(bw, 2.0) if far and _save(win) else bw))
        if not r.get('ok'): raise _bad(r.get('message') or '4080 沒有開始')
        now['step'] = '跟 3060 拿檔（480p）、看' if far else '跟 3060 拿檔、看'; return _wait(win, h, r['id'], now)
    finally:
        if px:
            try: _call(win, win, {'op': 'prfree', 'id': px}, 10)
            except Exception: pass


def _fin(win, m, u, r, er, t0):
    Z = load(win)['R']; k = u['k']; z = dict(Z.get(k) or {}); now = time.time()
    if r is not None:
        d = float(r.get('dur') or 0)
        if not (r.get('kf') or {}).get('t'): er = '沒有結果'
        elif abs(d - u['d']) > max(8, u['d'] * .03): er = f"長度不對（看到 {d / 60:.0f} 分鐘，應該 {u['d'] / 60:.0f} 分鐘）"
        else: r = {q: v for q, v in r.items() if q != 'pv'}; r.update(sec=round(now - t0), at=round(now), av=G(win)['APP_VERSION']); _put(win, k, r); Z[k] = {'st': 'ok', 'm': m, 't': round(now), 'sec': round(now - t0), 'd': u['d'], 's': u['src']}; save(win); _late(win, u); return
    Z[k] = {'st': 'err', 'm': m, 't': round(now), 'try': int(z.get('try') or 0) + 1, 'nx': round(now + 6 * 3600), 'er': str(er or '')[:100], 'd': u['d'], 's': u['src']}; save(win)


def _loop(win, k):
    s = S(win); m = k[:4]
    try:
        while not _gone(win):
            w = _stop(win, m); far = m == '4080' and not w and _far(win); s['far'] = far if m == '4080' else s.get('far')
            if w:
                s['why'][m] = w
                if m == '4080': s['y1n'] = None
                return
            kp = s.setdefault('kp', {}).pop(k, None)
            if m == '3060' and _busy(win) and not _stop(win, '4080'): s['why'][m] = '3060 先看新下播的，舊的先由 4080 看'; return      # V1.6.33 以前兩支舊的一直掛在 3060 上等，等 4 個小時也輪不到；4080 一支只要幾分鐘
            u = _take(win, m, far, kp)
            if not u: s['why'][m] = (s.get('y1w') if m == '4080' else '') or ('' if s['cl'].get('=') else '目前沒有要先看的'); return
            t0 = time.time(); now = s['now'][k] = {'u': u, 't': t0, 'step': '交給 ' + m, 'pct': None}; r = None; er = ''
            try:
                s['why'][m] = ''
                try: r = _one(win, m, u, now)
                except RuntimeError as ex: er = str(ex)[:120]
                except (Off, OSError): s['kp'][k] = u['k']; raise                # V1.6.33 那台還在做這一支：接回來的時候先找它（以前換一支新的，舊的那份沒人要、一直佔著）
                _fin(win, m, u, r, er, t0)
            finally: s['now'].pop(k, None); _give(win, u)                       # 結果存好了才放手（不然另一條線會再拿同一支）
            ok = (load(win)['R'].get(u['k']) or {}).get('st') != 'err'; n = s['bad'][m] = 0 if ok else int(s['bad'].get(m) or 0) + 1
            if n >= 5: s['bad'][m] = 0; s['rest'][m] = time.time() + 1800; return      # 連著 5 支都不行：不是影片的問題，歇半小時
    except Off as ex: s['why'][m] = str(ex)[:120]
    except Old: s['why'][m] = f'{m} 要更新到 {NEW} 以上'
    except OSError as ex: s['why'][m] = f'{m} 沒有回應（{type(ex).__name__}），等一下再試'
    except Exception as ex:
        s['why'][m] = f'出錯：{type(ex).__name__}'
        try: win._wd_log(f'🗄 先看好（{m}）出錯：{type(ex).__name__}')
        except Exception: pass
    finally: s['run'].discard(k)


def kick(win):
    """1060 每 15 秒：該開的線沒開就開；一分鐘問一次 3060 兩顆硬碟剩多少."""
    s = S(win)
    if time.time() - s['t'] < 40 or win._hlp_role(): return
    s['t'] = time.time()
    def go():
        if not O(win).rows(win): return
        try:
            i = _call(win, win, {'op': 'prinf'}, 15); s['hi'] = dict(i, t=time.time()) if i.get('ok') else {'er': str(i.get('message') or '')[:80], 't': time.time()}
        except Old: s['hi'] = {'er': f'3060 要更新到 {NEW} 以上', 't': time.time()}
        except Exception: s['hi'] = dict(s['hi'], off=1)
        for m in ('3060', '4080'):
            for n in '12':
                k = f'{m}·{n}'
                with _LK:
                    if k in s['run'] or _gone(win): continue
                    s['run'].add(k)
                threading.Thread(target=_loop, args=(win, k), name='TikLivePre' + k[:4], daemon=True).start(); time.sleep(1.5)      # 錯開：第二條線才看得到第一條拿了什麼
    threading.Thread(target=go, name='TikLivePreTick', daemon=True).start()


def do(win, op, d):
    x = load(win)
    if op in ('pre1', 'pre0'): x['on'] = int(op == 'pre1'); m_ = '開始先看好' if x['on'] else '停了：手上那一支看完就不再接'
    elif op in ('preb1', 'preb0'): x['b'] = int(op == 'preb1'); m_ = '4080 一起幫忙' if x['b'] else '4080 手上那一支看完就不再接'
    elif op == 'preretry':
        S(win)['rest'].clear()
        for k in [k for k, z in x['R'].items() if z.get('st') == 'err']: x['R'].pop(k)
        m_ = '沒成功的再試一次'
    elif op == 'prssd':
        try: r = _call(win, win, {'op': 'prssd', 'p': str(d.get('p') or '')[:240]}, 20)
        except Old: return {'ok': False, 'message': f'3060 要先更新到 {NEW} 以上'}
        except Exception: return {'ok': False, 'message': '連不到 3060'}
        if r.get('ok'): S(win)['t'] = 0; kick(win)
        return r
    else: return {'ok': False, 'message': '不認得'}
    save(win); S(win)['t'] = 0; kick(win); return {'ok': True, 'message': m_}


# ---------- 給畫面（1060） ----------
def sc_state(win, m='4080'):
    """那台的 SortCut 還有沒有工作（看它自己回報給效能調度的）：{on, ver, run:[功能], wait:[功能]}；沒在回報 → {on:0}."""
    try:
        C = M(win, 'sched'); s = C.st(win)
        with s['lk']: L = [(k, v) for k, v in s['rep'].items() if k[1] == 'SortCut' and k[0] == m and time.time() - v['t'] < C.DEAD]
        if not L: return {'on': 0}
        v = L[0][1]; n = lambda q: [a['label'] for a in v['acts'] if a['machine'] == m and a['state'] == q]; return {'on': 1, 'ver': v.get('ver') or '', 'run': n('run'), 'wait': n('wait')}
    except Exception: return {'on': 0}


def info(win):
    s = S(win); d = load(win); Z = list(d['R'].values()); now = time.time(); L, n = cands(win); hi = s['hi']; ok = [z for z in Z if z.get('st') in ('ok', 'used')]; ms = []; v = 0.0
    for m in ('3060', '4080'):
        A = [z for z in ok if z.get('m') == m and now - z['t'] < 86400]; h = sum(z['d'] for z in A) / 3600; t = sum(z['sec'] for z in A)
        run = [{'nm': q['u']['nm'], 'd': q['u']['d'], 'src': q['u']['src'], 'step': q.get('step') or '', 'pct': q.get('pct'), 'pz': q.get('pz') or 0} for k, q in sorted(s['now'].items()) if k[:4] == m]
        ms.append({'nm': m, 'now': run, 'why': '' if run else s['why'].get(m) or '', 'n24': len(A), 'h24': round(h, 1)}); v += h
    lh = sum(u['d'] for u in L) / 3600; t24 = [z['t'] for z in ok if now - z['t'] < 86400]; sp = (now - min(t24)) / 3600 if t24 else 0
    return {'on': int(d.get('on') or 0), 'b': int(d.get('b') or 0), 'far': int(bool(s.get('far'))), 'save': int(bool(s.get('far')) and _save(win)), 'hdd': R(win).load(win).get('bufd') or '', 'hi': {k: hi.get(k) for k in ('ssd', 'def', 'sfree', 'stot', 'hdd', 'hfree', 'htot', 'n', 'b', 'src', 'er', 'off')} if hi else None,
            'm': ms, 'ok': sum(1 for z in Z if z.get('st') == 'ok'), 'okh': round(sum(z['d'] for z in Z if z.get('st') == 'ok') / 3600), 'used': sum(1 for z in Z if z.get('st') == 'used'), 'left': len(L), 'lh': round(lh), 'calc': int(n is None),
            'err': sum(1 for z in Z if z.get('st') == 'err'), 'er': next((z['er'] for z in sorted((z for z in Z if z.get('st') == 'err'), key=lambda z: -z['t'])), ''), 'eta': round(lh / (v / sp) / 24, 1) if sp >= 3 and v > 1 else None, 'sc': sc_state(win)}


# ---------- 3060、4080 那一邊 ----------
def _ssd(win):
    """複製過來看的那一份放哪：使用者選的 SSD；沒選＝幫手的暫存."""
    p = str(R(win)._bufc(win).get('ssd') or '')
    if not p: return win._hlp_jdir() / 'pre'
    if not Path(p).is_dir(): raise RuntimeError('選的 SSD 不見了（拔掉了？），先不複製')
    return Path(p) / WORK


def h_info(win):
    o = R(win); c = o._bufc(win); p = str(c.get('ssd') or ''); j = win._hlp_jdir(); q = Path(p) if p else j.parent if win._hlp_cfg().get('stage') else j
    u = lambda f: (lambda z: (z.free, z.total))(shutil.disk_usage(str(f))) if f.is_dir() else (0, 0)
    a, b = u(q if q.is_dir() else Path(G(win)['PACKAGE_ROOT'])); z = o.h_info(win)
    return {'ok': True, 'ssd': str(q), 'def': int(not p), 'sfree': a, 'stot': b, 'hdd': z.get('dir') or '', 'hfree': z.get('free'), 'htot': z.get('total'), 'n': z.get('n'), 'b': z.get('b'), 'src': str(M(win, 'oldsc')._idx(win).get('src') or '')}


def h_ssd(win, p):
    o = R(win); c = o._bufc(win)
    if p:
        q = M(win, 'oldlife')._ok(p)
        if q is None: return {'ok': False, 'message': '3060 上沒有這個資料夾（C 槽不給選）'}
        if c.get('dir') and str(q.drive or q.anchor).upper() == str(Path(c['dir']).drive or Path(c['dir']).anchor).upper(): return {'ok': False, 'message': '這跟大硬碟是同一顆，選另一顆（要選 SSD）'}
        try: (q / WORK).mkdir(exist_ok=True)
        except OSError: return {'ok': False, 'message': '這個資料夾不能寫入'}
        c['ssd'] = str(q)
    else: c.pop('ssd', None)
    O(win)._js(win, o.BUFF, c); return {'ok': True, 'p': c.get('ssd') or '', 'message': '之後複製到這裡看，看完就清掉' if p else '用回幫手原本的暫存'}


def h_px(win, j):
    """轉好的 480p（給在外面的 4080 拿）."""
    f = (win.__dict__.get('_hlp_px') or {}).get(str(j)); return f if f and f.is_file() else None


def _job(win, d, step):
    """登記一件工作；同一支已經在做（1060 重開過再問一次）→ 回原本那件."""
    J = win.__dict__.setdefault('_hlp_j', {}); k = str(d.get('key') or '')[:40]
    with _LK:
        for j, x in list(J.items()):
            if x.get('prk') == k + d['op'] and (x.get('st') in ('wait', 'run', 'done') and not x.get('cancel') or h_px(win, j)): return j, None
        j = os.urandom(8).hex(); x = J[j] = {'st': 'wait', 'pct': 0, 't': time.time(), 'cancel': False, 'kind': 'pre', 'label': str(d.get('label') or '')[:80], 'who': str(d.get('who') or '')[:60], 'fn': '先看好、等上傳', 'step': step, 'dur': float(d.get('dur') or 0), 'min': round(float(d.get('dur') or 0) / 60, 1), 'prk': k + d['op']}
    return j, x


def h_do(win, d):
    op = d['op']; o = R(win)
    if op == 'prinf': sweep(win); return h_info(win)
    if op == 'prssd': return h_ssd(win, str(d.get('p') or '')[:240])
    j = str(d.get('id') or '')
    if not re.fullmatch(r'[0-9a-f]{16}', j): return {'ok': False, 'message': '工作編號不對'}
    if op == 'prtk':                                                            # 給 4080 的票：只能拿這一支、12 小時
        f = h_px(win, j) or o.h_file(win, j); T = win.__dict__.setdefault('_hlp_ptk', {}); now = time.time()
        for k in [k for k, (_f, t) in list(T.items()) if t < now]: T.pop(k, None)
        if f is None: return {'ok': False, 'message': _nof(win)}
        k = os.urandom(24).hex(); T[k] = (f, now + 12 * 3600); return {'ok': True, 'tk': k, 'size': f.stat().st_size}
    if op == 'prst':
        f = h_px(win, j); x = (win.__dict__.get('_hlp_j') or {}).get(j)
        return {'ok': True, 'st': 'done', 'size': f.stat().st_size} if f else {'ok': True, 'st': 'gone'} if not x else {'ok': True, 'st': 'err' if x['st'] == 'err' else 'run', 'pct': x.get('pct'), 'msg': x.get('msg')}
    if op == 'prfree':
        f = win.__dict__.setdefault('_hlp_px', {}).pop(j, None); f and f.unlink(missing_ok=True); return {'ok': True}
    ff = win._experiment_ffmpeg()
    if not ff: return {'ok': False, 'message': '這台沒有 FFmpeg'}
    if op in ('prego', 'prnet') and not win._ai_exe(): return {'ok': False, 'message': '這台還沒裝 AI 判斷元件'}
    if op == 'prnet':                                                           # 4080：跟 3060 拿檔
        sweep(win)
        U = [u.rstrip('/') for u in (str(u)[:300] for u in (d.get('urls') or [])[:4]) if _url_ok(u)]; n = int(d.get('size') or 0); tk = str(d.get('tk') or '')
        if not U or not 0 < n < 400e9 or not re.fullmatch(r'[0-9a-f]{48}', tk): return {'ok': False, 'message': '3060 的位址不對'}
        i, x = _job(win, d, '⬇ 等著跟 3060 拿檔')
        if x: threading.Thread(target=_run, args=(win, i, x, ff, lambda c: _net(win, x, U, tk, n, c, max(0.2, min(200.0, float(d.get('rate') or 20)))), n), name='TikLiveHelperPre', daemon=True).start()
        return {'ok': True, 'id': i}
    f = o.h_file(win, j)
    if f is None: return {'ok': False, 'message': _nof(win)}
    if op == 'prego':
        i, x = _job(win, d, '📥 等著複製到 SSD')
        if x: threading.Thread(target=_run, args=(win, i, x, ff, lambda c: _copy(win, x, f, c), f.stat().st_size), name='TikLiveHelperPre', daemon=True).start()
        return {'ok': True, 'id': i}
    if op == 'prpx':
        i, x = _job(win, d, '🔵 等著轉 480p')
        if x: x['kind'] = 'oldget'; threading.Thread(target=_px, args=(win, i, x, ff, f), name='TikLiveHelperPx', daemon=True).start()
        return {'ok': True, 'id': i}
    return {'ok': False, 'message': '不認得'}


def _nof(win):
    """檔找不到：是整顆硬碟不在（先等），還是只有這一支不見了."""
    c = M(win, 'oldsc')._idx(win); b = R(win)._bufc(win).get('dir')
    return '3060 的大硬碟不見了（拔掉了？），先不看' if c.get('src') and not os.path.isdir(c['src']) or b and not os.path.isdir(b) else '3060 上沒有這一部了'


def h_ticket(win, k):
    """GET helper/oldtk：拿著票來拿檔（mw_web 問的，不用 3060 的密碼；票是亂數、只能拿那一支、會過期）."""
    z = (win.__dict__.get('_hlp_ptk') or {}).get(str(k)) if win._hlp_role() else None; return z[0] if z and z[1] > time.time() and z[0].is_file() else None


def yld(win, x):
    """調度那邊問：排隊拿顯示卡、正在看的時候，要不要先讓新下播的（看動作、AI 看跳舞、看片段）. 連著讓 45 分鐘以後，換它跑至少半小時."""
    if not (x.get('lk') is not None or x.get('lkq') or x.get('lkoff')): return ''      # 還在複製：用不到顯示卡，不用讓
    now = time.time()
    if x.get('yw') and not (x.get('lkoff') or x.get('lkq')): x.pop('yw'); x['yfree'] = now + 1800      # V1.6.41 真的拿到位子才開始算半小時（以前在等位子就算掉了，10 分鐘的影片等了兩個多小時）
    if x.get('yw'): x['yfree'] = now + 1800; return ''
    if now < float(x.get('yfree') or 0): return ''
    if not any(v is not x and v.get('kind') in ('jh', 'ai', 'emb') and v.get('st') in ('wait', 'run') and not v.get('cancel') and (v.get('lkq') or v.get('lkoff') or v.get('lk') is not None) for v in list((win.__dict__.get('_hlp_j') or {}).values())): x.pop('yt0', None); return ''
    if now - x.setdefault('yt0', now) > YIELD: x.pop('yt0', None); x['yw'] = 1; x['yfree'] = now + 1800; return ''
    return '先讓新下播的'


def _url_ok(u):
    """只准去自己家裡的網路（區網、Tailscale）拿檔，不准連到外面."""
    try:
        p = urllib.parse.urlsplit(u); h = p.hostname or ''
        if p.scheme not in ('http', 'https') or p.query or p.fragment or p.username or p.path not in ('', '/'): return False
        if re.fullmatch(r'[\w\-]+(\.[\w\-]+)*\.ts\.net', h): return True
        a = ipaddress.ip_address(h); return a.version == 4 and any(a in ipaddress.ip_network(n) for n in ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '100.64.0.0/10', '127.0.0.0/8'))
    except ValueError: return False


def _hold(win, x):
    """還沒輪到、被調度叫停：先不要複製、下載."""
    while M(win, 'sched').job_hold(win, x) and not x.get('cancel'): time.sleep(1)
    if x.get('cancel'): raise RuntimeError(x.get('why') or '取消了')


def _run(win, j, x, ff, get, size):
    """拿一份到 SSD（一次一支）→ AI 看 → 清掉那一份. 原檔不動."""
    c = None
    try:
        with win.__dict__.setdefault('_hlp_prl', threading.Lock()):              # 一次只搬一支；另一支可以同時在看
            _hold(win, x); D = _ssd(win); D.mkdir(parents=True, exist_ok=True); c = D / f'pre_{j}.mp4'
            if shutil.disk_usage(str(D)).free < size + KEEP_SSD: raise RuntimeError(f'SSD 剩不到 {KEEP_SSD / 1e9:.0f} GB，先不複製')
            x['t1'] = time.time(); x['gb'] = round(size / 1e9, 2); get(c)
        x['pct'] = 0; x['t'] = time.time(); win._hlp_run_ai(j, str(c), ff, False)      # 看完它會把 c（SSD 那一份）刪掉
    except Exception as ex:
        x['st'] = 'err'; x['msg'] = str(ex)[:160] if isinstance(ex, RuntimeError) else f'{type(ex).__name__}'; x['end'] = time.time()
        try: win._hlp_joblog(x)
        except Exception: pass
    finally:
        if c is not None:
            for f in (c, c.with_name(c.name + '.copying'), c.with_name(c.name + '.part')):
                try: f.unlink(missing_ok=True)
                except OSError: pass


def _copy(win, x, f, c):
    try:
        if str(f.drive).upper() == str(c.drive).upper() and f.stat().st_dev == c.parent.stat().st_dev: os.link(f, c); return      # 本來就在這顆：不用複製（多一個名字，看完只刪那個名字）
    except OSError: pass
    def pg(a, b): x['pct'] = round(a * 100 / max(1, b), 1); x['step'] = f"📥 複製到 SSD {a * 100 / max(1, b):.0f}%"
    G(win)['_thr_copy'](f, c, prog=pg, stop=lambda: x.get('cancel') or G(win)['_app_closing']())


def _net(win, x, U, tk, size, c, rate):
    """跟 3060 拿檔：斷了從斷的地方接；照給的速度慢慢拿."""
    t = c.with_name(c.name + '.part'); op = urllib.request.build_opener(urllib.request.ProxyHandler({})); er = ''; bad = 0; k = 0
    while True:
        off = t.stat().st_size if t.exists() else 0
        if off >= size: break
        if x.get('cancel') or G(win)['_app_closing'](): raise RuntimeError(x.get('why') or '取消了')
        try:
            with op.open(urllib.request.Request(f'{U[k]}/api/pc/helper/oldtk', headers={'X-Old-Key': tk, 'Range': f'bytes={off}-'}), timeout=30) as r, open(t, 'ab') as o:
                if off and r.status != 206: raise RuntimeError('3060 不給接著傳')
                t0 = time.time(); n = 0
                while True:
                    b = r.read(1 << 20)
                    if not b: break
                    o.write(b); n += len(b); x['pct'] = round((off + n) * 100 / size, 1); x['step'] = f"⬇ 跟 3060 拿檔 {(off + n) * 100 / size:.0f}%"; w = n / (rate * 1e6) - (time.time() - t0)
                    if x.get('cancel') or G(win)['_app_closing'](): raise RuntimeError(x.get('why') or '取消了')
                    if w > 0: time.sleep(min(3.0, w))
            bad = 0 if n else bad + 1
        except RuntimeError: raise
        except Exception as ex: er = type(ex).__name__; bad += 1; k = (k + 1) % len(U)      # 換另一個位址試
        if bad >= 8: raise RuntimeError(f'🚦 跟 3060 拿不到檔（{er}），等一下再試')
        if bad: time.sleep(min(20, 2 * bad))
    if t.stat().st_size != size: raise RuntimeError('拿到的檔大小不對')
    os.replace(t, c)


def _px(win, j, x, ff, f):
    """3060：轉一份 480p（短邊 480，跟平常看 YouTube 一樣大）放 SSD，4080 拿走就刪."""
    P = win.__dict__.setdefault('_hlp_px', {}); t = None
    try:
        with win.__dict__.setdefault('_hlp_pxl', threading.Lock()):
            _hold(win, x); D = _ssd(win); D.mkdir(parents=True, exist_ok=True); t = D / f'px_{j}.tmp.mp4'; g = G(win); I = g['ffmpeg_info'](ff, f); w, h, tot = int(I[0] or 0), int(I[1] or 0), float(I[3] or 0)
            if not w or not h or not tot: raise RuntimeError('讀不到畫面')
            if shutil.disk_usage(str(D)).free < 5e9 + KEEP_SSD: raise RuntimeError(f'3060 的 SSD 剩不到 {KEEP_SSD / 1e9:.0f} GB，先不轉')
            x['st'] = 'run'; x['t1'] = time.time(); e = win._video_encoder(ff); a = [str(v) for v in win._video_encoder_args(e)]
            for i, v in enumerate(a):
                if v in ('-cq', '-crf', '-global_quality', '-qp_i', '-qp_p'): a[i + 1] = '30'
            cmd = [str(ff), '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-progress', 'pipe:1', '-hwaccel', 'auto', '-i', str(f), '-map', '0:v:0', '-map', '0:a:0?', '-vf', 'scale=480:-2' if w <= h else 'scale=-2:480', *a, '-c:a', 'aac', '-b:a', '96k', '-movflags', '+faststart', str(t)]
            p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, **g['_no_window_kwargs'](low_priority=True)); M(win, 'sched').box(win, p)
            try:
                for l in p.stdout:
                    if x.get('cancel') or g['_app_closing'](): p.kill(); raise RuntimeError(x.get('why') or '取消了')
                    q = re.match(rb'out_time_(?:us|ms)=(\d+)', l)
                    if q: x['pct'] = round(min(99.0, int(q.group(1)) / 1e4 / tot), 1); x['step'] = f"🔵 轉 480p {x['pct']:.0f}%"
                rc = p.wait()
            finally:
                if p.poll() is None: p.kill()
            if rc or not t.exists() or abs(float(g['ffmpeg_info'](ff, t)[3] or 0) - tot) > max(5, tot * .02): raise RuntimeError('轉 480p 沒成功')
            c = D / f'px_{j}.mp4'; os.replace(t, c); P[j] = c; x.update(st='taken', pct=100, step='轉好了，等 4080 來拿', gb=round(c.stat().st_size / 1e9, 2))
    except Exception as ex: x['st'] = 'err'; x['msg'] = str(ex)[:160]
    finally:
        x['end'] = time.time()
        try: win._hlp_joblog(x); t and t.unlink(missing_ok=True)
        except Exception: pass


def sweep(win):
    """上次沒清乾淨的（當機、重開）：兩天以上、不是手上的 → 刪. 只看自己取名字的檔."""
    s = win.__dict__.setdefault('_hlp_prw', {})
    if time.time() - s.get('t', 0) < 3600: return
    s['t'] = time.time(); J = win.__dict__.get('_hlp_j') or {}
    for D in {win._hlp_jdir() / 'pre', *([Path(str(R(win)._bufc(win)['ssd'])) / WORK] if R(win)._bufc(win).get('ssd') else [])}:
        try:
            for f in D.iterdir():
                m = re.fullmatch(r'p(?:re|x)_([0-9a-f]{16})(\.tmp)?\.mp4(\.copying|\.part)?', f.name)
                if m and time.time() - f.stat().st_mtime > 2 * 86400 and (J.get(m.group(1)) or {}).get('st') not in ('wait', 'run'): f.unlink()
        except OSError: pass
