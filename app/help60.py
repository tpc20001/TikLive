"""🤝 幫手先幫 1060（V1.6.64，使用者 12/30 23:36）.

使用者：「就優先去處理一零六零，如果一零六零那邊沒什麼事情，他可以繼續，即使他已經用超過七天的分量了，一樣可以繼續跑。三零六零也是，兩邊如果都有空，就去全力幫忙一零六零。
規則就是四零八零在 TPC 20001 那邊如果有準備足夠的檔案上傳，則優先幫一零六零去解圍。」「你就直接幫我調好，因為我不太想再去設定了。」

規則：20001／SortCut 看好、等著上傳的夠傳一天 → 1060 有新下播的等看、有字幕等轉，就先不接舊的；不夠一天 → 舊的先補到夠。1060 沒事 → 舊的一直做，不設上限.
只管「要不要接下一支舊的」；手上那一支照做完，誰先拿顯示卡還是效能調度排的. 4080 在公司的網路不傳檔（使用者說要省），幫不了 1060 → 照舊看自己抓的.
"""
import json, os, sys, time, threading


def G(win): return sys.modules[type(win).__module__].__dict__
def M(win, n): return G(win)['_side_module'](n)


def setup(win):
    """只做一次：4080 改成在家全部做、兩台都勾好「分擔轉字幕」「分擔精華」. 之後使用者自己改的不會再被蓋掉."""
    c = win._hlp_cfg()
    if win._hlp_role() or c.get('v64') or not c.get('url'): return False
    c = dict(c, v64=1, stt=True, jh=True); h = c.get('h2'); m = ''
    if isinstance(h, dict) and h.get('url'): c['h2'] = dict(h, on=True, stt=True, jh=True, mode='all' if h.get('mode') == 'all' else 'auto'); m = '；第二台在家裡的網路就一起幫 1060（公司的網路照樣省著用）'
    p = win._hlp_path(); p.parent.mkdir(parents=True, exist_ok=True); t = p.with_suffix('.tmp'); t.write_text(json.dumps(c, ensure_ascii=False), encoding='utf-8'); os.replace(t, p)
    win.__dict__['_hlp_c'] = c; win._wd_log('🤝 照使用者 12/30 說的：幫手先幫 1060，分擔轉字幕、看動作都打開了' + m); return True


def stock(win):
    """舊的（20001、SortCut）看好了、等著上傳的有幾支."""
    R = M(win, 'oldrun'); P = M(win, 'oldpre')
    return sum(1 for z in P.load(win)['R'].values() if z.get('st') == 'ok') + sum(1 for x in R.runs(win) if int(x.get('k') or 0) == 5)


_FT = {}                                                                         # 場次 → (檔案時間, 大小, 動作看好了沒)
_LK = threading.Lock()


def _seen(p, sid):
    """這場的動作看好了嗎. V1.6.71 讀過的記住，檔案沒變就不再打開（1060 01/01：五條線每分鐘各讀幾百個檔，畫面卡住 13～22 秒）."""
    try: s = p.stat()
    except OSError: _FT.pop(sid, None); return False
    c = _FT.get(sid)
    if c and c[:2] == (s.st_mtime_ns, s.st_size): return c[2]
    time.sleep(0.005)                                                           # 讓一下：畫面、錄影先
    try: f = json.loads(p.read_text(encoding='utf-8')); v = bool(f.get('b') and int(f.get('v') or 0) >= 4)
    except Exception: return False
    if len(_FT) > 5000: _FT.clear()
    _FT[sid] = (s.st_mtime_ns, s.st_size, v); return v


def todo(win, h):
    """1060 現在有什麼是這台幫得上的：(幾場等看動作, 幾場等轉字幕). 別台已經拿走的、這台做不了的不算."""
    c = h._hlp_cfg(); off = M(win, 'sched').off; q = h.__dict__.get('_hlp_pc'); i = (q[1] if q else None) or {}; a = b = 0
    if c.get('jh', True) is not False and i.get('jh') and win._jh_cfg().get('on', True) and not off(h, 'motion') and not win._jh_sing_hold():
        S = win._jh_S(); D = win._jh_load('done', {}) or {}; WT = S.get('wt') or {}; no = set(S.get('hclaim') or ()) | set(S.get(h.__dict__.get('_hbk') or 'hbad') or ()); nh = S.get('nohlp') or set()
        for r in win._jh_cands() or []:
            s = r[0]
            if s in no or s == S.get('lsid') or str(s) in nh or str(s) in D or time.time() < float(WT.get(s) or 0): continue
            if _seen(win._jh_d() / 'feat' / f'{int(s)}.json', s): continue      # 動作看好了，只差剪（1060 自己很快）
            a += 1
            if a >= 50: break
    if c.get('stt') and i.get('stt') and not off(h, 'stt'): b = sum(1 for j in list(G(win)['_stt_state']().get('bq2') or []) if int(j.get('rf') or 0) < 2 and str(j.get('sid')) not in (win._jh_S().get('nohlp') or ()))      # 交過兩次都不行的不算
    return a, b


def why(win, h):
    """這台現在該不該先不接舊的 → 回原因，''＝可以接. 一分鐘算一次；算不出來就照舊."""
    d = h.__dict__; c = d.get('_h60')
    if c and time.time() - c[0] < 60: return c[1]
    if not _LK.acquire(False): return c[1] if c else ''                           # V1.6.71 別條線正在算：先用上次的，不要大家一起算
    w = ''
    try:
        a, b = todo(win, h); now = time.time()
        if a and win._jh_why_not(): a = 0                                        # V1.6.69 1060 自己現在送不出來（在搬檔、刪影片、C 槽吃緊、電腦忙）：不要讓幫手空等，先做舊的
        q = d.get('_hlp_pc'); J = ((q[1] if q else None) or {}).get('jobs') or []
        if (a or b) and not (any(j.get('k') in ('jh', 'ai', 'emb', 'stt', 'conv') for j in J) or (d.get('_hlp_s') or {}).get('cur')):      # 說有事，可是 3 分鐘都沒有東西給它（還沒轉檔好、傳不過去）：不要讓它空等，先做半小時舊的
            if now - d.setdefault('_h60i', now) > 180: d['_h60f'] = now + 1800; d.pop('_h60i')
        else: d.pop('_h60i', None)
        if (a or b) and now >= float(d.get('_h60f') or 0):
            n, need = stock(win), int(M(win, 'oldrun').quota(win))
            if n >= need: w = '先幫 1060：' + '、'.join(t for t in (f"還有 {a}{'＋' if a >= 50 else ''} 場新下播的等看" if a else '', f'{b} 場等轉字幕' if b else '') if t) + f'（舊的看好 {n} 支，夠傳）'
    except Exception: w = ''
    finally: _LK.release()
    d['_h60'] = (time.time(), w); return w
