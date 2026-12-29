"""✂ 剪輯（V1.6.25 唱歌；V1.6.27 跳舞也用這一套）：同一位主播、同一首歌（同一段音樂）、不同天的 → 對到同一個時間 → 幾格一起，或像瞬間換裝 → 輸出直式影片.

使用者 12/26：「打淚海，出現每一場的淚海…用聲音去比對節拍…疊在一起分四格…我可以選用哪一個音軌，其他調音量變成和聲…過五秒切換，像突然換裝」「要精簡、容易上手」「成品是我可以直接上傳、給主播發的」.
分工：1060 只列歌、給那一小段影片、收結果；對齊、找臉、拆人聲、聽歌詞、輸出都在 3060（4080 有開就一起分）的工人（singlab_core.py 的 sg_…）；怎麼切、怎麼擺在 cutplan.py（純數學，很快）.
資料：_DB_SSD/songcut/：p/<專案>.json、px/<片段>.*（預覽用的小檔、聲音）、lk/（臉和關節在哪）、ly/（每個字唱在第幾秒）. 原本的影片一律不動；成品放「TikLive_精華／主播／唱歌剪輯（或跳舞剪輯）」.
"""
import hashlib, json, math, os, re, subprocess, sys, threading, time, unicodedata
from pathlib import Path

VER, MAXK, MAXD, PAD = 2, 20, 20, 5.0      # V1.6.55 12 → 20：1060 排一次 20 段最多十幾秒、30 段要二十幾秒；手機改成只開快要用到的那幾支影片
_LK = threading.RLock()
KINDS = ('sgp', 'sga', 'sgr', 'sgl', 'sgw', 'sgv')
SVK = ('rg', 'ld', 'du', 'cv', 'cx', 'fixd', 'lay', 'cut', 'sd', 'lk', 'main', 'vol', 'mr', 'fx', 'no', 'use', 'cr', 'ord', 'fl', 'sep', 'bk', 'tn', 'sub', 'vf', 'gl', 'tr', 'td', 'tx', 'tk', 'tc', 'mx', 'mw', 'sc', 'sz', 'sy', 'sf', 'hm', 'dts', 'dtx', 'dty', 'dtz', 'dtf', 'ls', 'stg', 'gf', 'gfb', 'gd', 'lgp', 'lgc', 'lbg', 'cy', 'sr', 'fv', 'kam', 'kc')      # 「記住這個排法」存哪些


def G(win): return sys.modules[type(win).__module__].__dict__
def M(win, n): return G(win)['_side_module'](n)
def SL(win): return M(win, 'singlab')
def CP(win): return M(win, 'cutplan')
def CL(win): return M(win, 'cutlay')


def S(win):
    s = win.__dict__.setdefault('_songcut', {})
    for k in ('P', 'src', 'up', 'c', 'lk', 'ly', 'pc'): s.setdefault(k, {})      # 記憶體裡的（熱更新也留著）
    return s


def root(win): return Path(G(win)['PACKAGE_ROOT']) / '_DB_SSD' / 'songcut'


def _jl(p, d):
    try: return json.loads(Path(p).read_text(encoding='utf-8'))
    except Exception: return d


def _js(p, o):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_name(f'{p.stem}.{threading.get_ident()}.tmp'); tp.write_text(json.dumps(o, ensure_ascii=False), encoding='utf-8')      # V1.6.29 每條執行緒用自己的暫存檔
    for i in range(4):
        try: os.replace(tp, p); return
        except PermissionError:                                                 # 剛好有人在讀：等一下再換
            if i == 3: raise
            time.sleep(0.05)


# ---------------- 歌名、片段 ----------------
def _ok(x): return x.get('k') == 'sing' and not x.get('del') and not x.get('hid') and int(x.get('fb') or 0) >= 0 and int(x.get('sid') or 0) > 0 and float(x.get('d') or 0) >= 20 and x.get('song') and not x.get('unk')


def _tw(win, s):
    try: return G(win)['_s2tw'](s)
    except Exception: return s


def norm(win, s):
    """歌名拿來比的樣子：簡繁一樣、全形半形一樣、括號裡的（Live、翻唱）不算、空格標點不算."""
    s = _tw(win, unicodedata.normalize('NFKC', str(s or '')))
    a = re.sub(r'[（(\[【《<].*?[)）\]】》>]', '', s); a = re.split(r'\s[-–—|/]\s', a)[0]; f = lambda v: re.sub(r'[\W_]+', '', v).lower(); return f(a) or f(s)


def _all(win):
    """全部的歌（一分鐘算一次）：{主播: {歌: {nm, art, L:[片段]}}}."""
    c = S(win)['c']; now = time.time()
    if c.get('t') and now - c['t'] < 60: return c['H']
    H = {}
    for x in list(win._jh_load('items', {}).values()):
        if not _ok(x): continue
        k = norm(win, x['song'])
        if k: H.setdefault(str(x.get('u') or ''), {}).setdefault(k, []).append(x)
    O = {}
    for u, T in H.items():
        for k in sorted(T, key=len, reverse=True):                               # 「淚海許茹芸」→ 歸到「淚海」（多出來的就是歌手名）
            for q in T:
                if q != k and len(q) >= 2 and k.startswith(q) and T.get(q) and k[len(q):] in {norm(win, x.get('art')) for x in T[q] + T[k] if x.get('art')}: T[q] = T[q] + T[k]; T[k] = []; break
        R = {}
        for k, L in T.items():
            if not L: continue
            L = sorted(L, key=lambda x: (int(x['sid']), -float(x['d']))); o = []
            for x in L:                                                          # 同一場疊在一起的（重剪過）只留長的；同一場唱兩次＝兩段
                if any(int(y['sid']) == int(x['sid']) and min(float(y['t']) + float(y['d']), float(x['t']) + float(x['d'])) - max(float(y['t']), float(x['t'])) > 0.5 * float(x['d']) for y in o): continue
                o.append(x)
            n = {}
            for x in L: n[x['song']] = n.get(x['song'], 0) + 1
            R[k] = {'nm': max(n, key=n.get), 'art': next((x['art'] for x in L if x.get('art')), ''), 'L': o}
        O[u] = R
    c.update(t=now, H=O); return O


def hosts(win):
    if win._hlp_role(): return {'ok': True, 'helper': 1}
    NM = getattr(win, 'streamer_names', {}) or {}; L = [{'u': u, 'nm': NM.get(u, u), 'n': sum(len(z['L']) for z in T.values()), 's': len(T), 'm': sum(1 for z in T.values() if len(z['L']) >= 2)} for u, T in _all(win).items() if u]
    L.sort(key=lambda x: (-x['m'], -x['n'])); return {'ok': True, 'L': L, 'P': plist(win)}


def songs(win, u, q=''):
    """這一位唱過的歌：唱最多次的先. 打字＝找歌名或歌手（簡繁都可以、不用打完整）."""
    q = norm(win, q); A = [(k, z) for k, z in (_all(win).get(u) or {}).items() if not q or q in k or q in norm(win, z['art'])]; A.sort(key=lambda z: (-(len(z[1]['L'])), z[0])); return {'ok': True, 'n': len(A), 'L': [{'k': k, 'nm': z['nm'], 'art': z['art'], 'n': len(z['L'])} for k, z in A[:300]]}


def _when(win, sids):
    from datetime import datetime
    o = {}
    if sids:
        for sid, sa, ep in win._web_db(f"SELECT id, started_at, live_start_epoch FROM sessions WHERE id IN ({','.join('?' * len(sids))})", tuple(sids)) or []:
            try: o[int(sid)] = float(ep) if ep else datetime.fromisoformat(str(sa)).timestamp()
            except Exception: pass
    return o


def _yt(x):
    m = re.fullmatch(r'yt:([\w-]{11})@(\d+)', str(x.get('f') or '')); return (m.group(1), int(m.group(2))) if m else None


def takes(win, u, k):
    """這首歌每一次唱的（新的先）."""
    z = (_all(win).get(u) or {}).get(k)
    if not z: return {'ok': False, 'message': '找不到這首了'}
    T = _when(win, sorted({int(x['sid']) for x in z['L']})); L = [{'k': x['id'], 'sid': int(x['sid']), 'lb': win._sid_label(x['sid']), 'w': round(T[int(x['sid'])] + float(x['t'])) if int(x['sid']) in T else 0, 'd': round(float(x['d'])), 'yt': int(bool(_yt(x))), 'bg': int(bool(x.get('bg'))), 'fav': int(bool(x.get('fav'))), 'sh': int(float(x['d']) < 40), 'th': x['id']} for x in z['L']]
    L.sort(key=lambda x: (x['bg'], -x['w'])); return {'ok': True, 'nm': z['nm'], 'art': z['art'], 'L': L}


def dkey(u, k): return hashlib.sha1(f'dl:{u}:{k}'.encode('utf-8')).hexdigest()[:12]


def dtakes(win, g):
    """💃 跳舞實驗室的一組 → 可以拿來剪的片段（對得準的、跟大家疊得多的先）."""
    dl = M(win, 'dancelab'); r = dl.group(win, int(g or 0)); u = dl.cfg(win).get('u') or ''
    if not r.get('ok'): return r
    A = [x for x in r['L'] if x.get('o') is not None and not x.get('err')]; ref = next((x for x in A if x.get('ref')), None) or (A[0] if A else None)
    if len(A) < 2: return {'ok': False, 'message': '這一組對到同一拍的不到兩段，等 3060 對完再來'}
    for x in A: x.setdefault('s0', 0.0); x.setdefault('s1', x['d']); x.setdefault('pm', 0); x.setdefault('wh', [0, 0])
    ov = lambda x: min(ref['o'] + ref['s1'], x['o'] + x['s1']) - max(ref['o'] + ref['s0'], x['o'] + x['s0']); L = []; up = lambda x: x['wh'][0] <= x['wh'][1]
    for x in A:                                                                  # 一段影片連跳好幾首：只拿這一首的那一小段（編號接在原本那一段後面）
        pc = f"{x['k']}@{round(x['s0'])}" if x['pm'] else x['k']; L.append({'k': dkey(u, pc), 'dk': x['k'], 'so': x['s0'], 'sid': x['sid'], 'lb': x['lb'] + (f" 第 {x['pn']} 首" if x['pm'] else ''), 'w': x['w'], 'd': round(x['s1'] - x['s0'], 1), 't': round(x['t'] + x['s0'], 2), 'o': round(x['o'] + x['s0'], 4), 'yt': int(bool(x.get('yt'))), 'bg': 0, 'fav': int(bool(x.get('fav'))), 'sh': int(ov(x) < 6), 'th': '' if x.get('yt') else x['id'], 'ref': int(bool(x.get('ref'))), 'aq': x.get('aq') or 0, 'sd': int(up(ref) and not up(x)), 'lq': int(0 < min(x['wh']) < 360)})
    L.sort(key=lambda x: (-x['ref'], x['sh'], x['sd'], x['lq'], x['aq'] < 20, -x['fav'], -x['w'])); return {'ok': True, 'u': u, 'nm': r['nm'] or f"第 {r['id']} 號音樂", 'art': '', 'L': L, 'g': r['id'], 'dance': 1}


# ---------------- 專案 ----------------
def P(win, pid):
    s = S(win)['P']; pid = str(pid or '')
    if not re.fullmatch(r'[0-9a-f]{10}', pid): return None
    if pid not in s:
        p = _jl(root(win) / 'p' / f'{pid}.json', None)
        if p and int(p.get('v') or 1) < 2: p['v'] = 2; p['px'] = {}              # V1.6.25 做的專案：小檔重做一次（多了預覽的聲音），其他留著
        s.setdefault(pid, p)                                                     # V1.6.31 兩條線同時第一次打開：用同一份（不然後面的會蓋掉前面改的）
    return s[pid]


def save(win, p):
    with _LK: _js(root(win) / 'p' / f"{p['id']}.json", p)


def ids(win):
    c = S(win)
    if 'ids' not in c:
        try: c['ids'] = [f.stem for f in sorted((root(win) / 'p').glob('*.json'), key=lambda f: -f.stat().st_mtime)]
        except OSError: c['ids'] = []
    return c['ids']


def plist(win, kd=None):
    NM = getattr(win, 'streamer_names', {}) or {}; L = [p for p in (P(win, i) for i in list(ids(win))) if p and (kd is None or (p.get('kd') or 'sing') == kd)]; L.sort(key=lambda p: -(p.get('ut') or p['t'])); return [{'id': p['id'], 'nm': NM.get(p['u'], p['u']), 'u': p['u'], 'song': p['song'], 'n': len(p['K']), 't': p['t'], 'st': stage(win, p), 'kd': p.get('kd') or 'sing', 'ut': p.get('ut') or p['t'], 'dr': [{q: z[q] for q in ('i', 'n', 't')} for z in p.get('dr') or []][::-1]} for p in L[:200]]


def dance(p): return p.get('kd') == 'dance'
def ready(p, k): return bool((p['px'].get(k) or {}).get('ok'))


def stage(win, p):
    K = p['K']; al = p.get('al') or {}
    if any(r.get('st') in ('wait', 'run') for r in p.get('R') or []): return '正在輸出'
    if any(r.get('st') == 'ok' for r in p.get('R') or []): return '有成品'
    if p.get('off') and _pend(p)[0]: return '停著'
    return '對好了' if K and all(k in al or (p['px'].get(k) or {}).get('dead') for k in K) else '正在對齊'


def new(win, u, sk, K, g=0):
    z = dtakes(win, g) if g else takes(win, u, sk); K = [k for k in dict.fromkeys(str(k) for k in K or [])]; mx = MAXD if g else MAXK
    if not z['ok']: return z
    A = {x['k']: x for x in z['L']}; K = [k for k in K if k in A]
    if not 2 <= len(K) <= mx: return {'ok': False, 'message': f'勾 2 到 {mx} 段'}
    if g: u = z['u']; K.sort(key=lambda k: -A[k]['ref'])
    pid = os.urandom(5).hex(); p = {'v': VER, 'id': pid, 'kd': 'dance' if g else 'sing', 'u': u, 'sk': sk, 'g': int(g or 0), 'song': z['nm'], 'art': z['art'], 't': round(time.time()), 'K': K, 'T': {k: {q: A[k][q] for q in ('sid', 'lb', 'w', 'd', 'yt', 'dk', 't', 'o', 'th', 'so') if q in A[k]} for k in K}, 'px': {}, 'al': {}, 'ref': '', 'main': K[0], 'vol': {k: 100 if k == K[0] else 0 for k in K}, 'aj': {}, 'lay': 'cut' if g else 'grid', 'cut': 'beat8' if g else 'lineh', 'sep': 0 if g else 1, 'tn': 1, 'sub': 0 if g else 1, 'R': []} | ({'ls': 'all', 'lgp': 8} if g else {'ls': 'all', 'stg': 1, 'gf': 99, 'gfb': 500, 'gd': 1, 'lgp': 8, 'kam': 50})
    S(win)['P'][pid] = p; ids(win).insert(0, pid); save(win, p); return {'ok': True, 'id': pid, 'message': '開始對齊' + kick(win)}


def kick(win):
    """工人沒連上就叫它（3060；4080 有開也一起）."""
    sl = SL(win); L = sl.L(win); on = time.time() - float(L.get('agt') or 0) < 25
    if on: L['seen'] = time.time()
    else: L['as_t'] = 0; L['quit_t'] = 0
    threading.Thread(target=lambda: sl.auto_start(win), name='TikLiveCutGo', daemon=True).start(); return '' if on else '。3060 的工人還沒連上，正在叫它'


# ---------------- 派工作（singlab 的實驗室那一條；在它的鎖裡，要快）----------------
def hold(win):
    try: return M(win, 'sched').off(win, 'dance_lab')
    except Exception: return ''


def _live(win):
    L = [p for p in (P(win, i) for i in list(ids(win))[:60]) if p and not p.get('off')]
    for p in L:                                                                  # V1.6.35 以前因為等 1060 逾時就放棄的：自己再做一次
        for x in p['px'].values():
            if str(x.get('err') or '').startswith(('TimeoutError', '1060 還沒裝 yt-dlp')): x.clear()      # V1.6.36 工具改用 3060、4080 自己的
    return L


def _pend(p):
    """這個專案還有什麼沒做完 → (做到哪一步, 還有幾件, 出錯的原因). 沒有＝''."""
    if any(r['st'] in ('wait', 'run') for r in p.get('R') or []): r = next(r for r in p['R'] if r['st'] in ('wait', 'run')); return '輸出成品', 1, r.get('err') or ''
    n = _left(p, 9e18)
    if n: return f"準備影片（{len(p['K']) - len(n)}／{len(p['K'])} 段好了）", len(n), next((str((p['px'].get(k) or {}).get('err') or '') for k in n if (p['px'].get(k) or {}).get('err')), '')
    K = [k for k in p['K'] if ready(p, k)]
    if len(K) >= 2 and any(k not in (p.get('al') or {}) for k in K): return '對齊', 1, p.get('aerr') or ''
    n = sum(len(_extra(p, w, 9e18)) for w in ('lk', 'ly', 'sv')); return ('找臉、聽歌詞（可以先打開看）', n, '') if n else ('', 0, '')


def jobs(win):
    """V1.6.36 剪輯的佇列：正在做的先、再照排隊的順序；取消的列在最後. 使用者 12/27 23:27：「跳出來之後他到底有沒有在做我不知道…也不知道佇列有什麼在跑」."""
    if win._hlp_role(): return {'ok': True, 'L': []}
    s = SL(win).L(win); now = time.time(); R = {}; NM = getattr(win, 'streamer_names', {}) or {}; L = []; h = hold(win); on = now - float(s.get('agt') or 0) < 25 or bool(SL(win).lab_on(win)); _live(win)
    for nm, c in SL(win).lab_runs(win):
        j = (c or {}).get('job') or {}
        if j.get('kind') in KINDS: R.setdefault(j.get('pid'), []).append({'pc': nm, 'k': j['kind'], 'f': round(100 * float(c.get('f') or 0)), 'msg': str(c.get('msg') or '')[:60]})
    for p in [p for p in (P(win, i) for i in list(ids(win))[:60]) if p]:
        st, n, er = _pend(p)
        if st or p['id'] in R: L.append({'id': p['id'], 'nm': NM.get(p['u'], p['u']), 'song': p['song'], 'kd': p.get('kd') or 'sing', 'st': st or '收結果', 'n': n, 'err': er, 'off': int(bool(p.get('off'))), 'run': R.get(p['id']) or [], 'x': int(st.startswith('找臉')), 'o': int(st == '輸出成品')})
    L.sort(key=lambda x: (x['off'], not x['run'], x['x'], not x['o'])); on_ = {x['id'] for x in L}
    lt = lambda p: max([float(p['t']), float(p.get('ut') or 0)] + [float(r.get('t') or 0) for r in p.get('R') or []]); fin = sorted([p for p in (P(win, i) for i in list(ids(win))[:60]) if p and p['id'] not in on_ and now - lt(p) < 3 * 86400], key=lambda p: -lt(p))[:20]      # V1.6.38 做好的也留在上面三天（使用者 12/28 00:37：「剛剛做的都不見了，還是根本沒有開始做？」）
    def ds(p):
        e = [str((p['px'].get(k) or {}).get('err') or '') for k in p['K'] if (p['px'].get(k) or {}).get('dead')]; n = len(p['K']) - len(e); s_ = stage(win, p)
        return ('有成品，點進去看' if s_ == '有成品' else '對好了，點進去選排法、輸出' if len(usable(p)) >= 2 else '沒做成，點進去看原因') + (f'（{len(e)} 段拿不到）' if e and n >= 2 else ''), e[0] if e else ''
    F = [dict(zip(('st', 'err'), ds(p)), id=p['id'], nm=NM.get(p['u'], p['u']), song=p['song'], kd=p.get('kd') or 'sing', ok=int(len(usable(p)) >= 2), t=p['t'], ut=p.get('ut') or 0, rt=max([float(r.get('t') or 0) for r in p.get('R') or [] if r['st'] == 'ok'] or [0]), th=(p['T'].get(p['main']) or {}).get('th') or '') for p in fin]
    return {'ok': True, 'L': L, 'F': F, 'why': h or ('' if on else '3060 的工人還沒連上，連上就自己開始')}


def cancel(win, p):
    """取消這一支：在輸出的＝不輸出了（排好的留著）；還在對齊的＝整支停下來，之後按「接著做」從停的地方繼續."""
    W = [r for r in p.get('R') or [] if r['st'] in ('wait', 'run')]
    with SL(win).L(win)['lk']:
        for _w, c in SL(win).lab_runs(win):
            if c['job'].get('pid') == p['id'] and (c['job'].get('kind') == 'sgr' or not W): c['stop'] = 1
        for r in W: p['R'].remove(r)
        if not W: p['off'] = 1
    save(win, p); return {'ok': True, 'message': '不輸出了（排好的還在）' if W else '停下來了，想做再按「接著做」'}


def _left(p, now=0):
    X = p['px']; return [k for k in p['K'] if not ready(p, k) and not (X.get(k) or {}).get('dead') and not (X.get(k) or {}).get('old') and now >= float((X.get(k) or {}).get('nx') or 0)]


def _al_need(p):
    K = [k for k in p['K'] if ready(p, k)]; al = p.get('al') or {}
    return K if len(K) >= 2 and all(ready(p, k) or (p['px'].get(k) or {}).get('dead') for k in p['K']) and any(k not in al for k in K) and time.time() >= float(p.get('anx') or 0) else []


def xg(p, w, k): return ((p.get('xt') or {}).get(w) or {}).get(k) or {}        # 對齊以後的加工：lk 找臉、ly 歌詞、sv 拆人聲 → {ok, no（這台做不了）, try, nx}
def xs(p, w, k): return p.setdefault('xt', {}).setdefault(w, {}).setdefault(k, {})


def _extra(p, w, now, who='3060'):
    """還沒做的加工（對好的才做；試三次不行就算了，不影響剪輯）. na＝哪一台說它沒裝 AI 元件、到什麼時候再問它一次."""
    K = usable(p)
    if w == 'ly': K = [p['main']] if not dance(p) and not p.get('lyk') and p['main'] in K else []
    if w == 'sv' and (dance(p) or not p.get('sep')): K = []
    dn = w == 'lk' and tkv(p) > 0 and now < 9e17 and time.time() - float(p.get('sn') or p.get('t') or 0) < 86400; old = lambda k: w == 'lk' and dn and not dance(p) and xg(p, w, k).get('ok') and int(xg(p, w, k).get('v') or 1) < 3 and not xg(p, w, k).get('dead') or w == 'lk' and dance(p) and xg(p, w, k).get('ok') and int(xg(p, w, k).get('v') or 1) < 2 and not xg(p, w, k).get('dead')      # V1.6.37 跳舞要看細一點（一秒 12 格）才對得準動作：以前看的再看一次
    return [k for k in K if (old(k) or not any(xg(p, w, k).get(q) for q in ('ok', 'no', 'dead'))) and now >= max(float(xg(p, w, k).get('nx') or 0), float((xg(p, w, k).get('na') or {}).get(who) or 0))]


def nxt(win, who='3060', fly=()):
    """下一件：輸出 → 準備一段 → 對齊 → 找臉 → 歌詞 → 拆人聲. fly＝另一條線正在做的（不要派重複的）."""
    if hold(win) or who == '4080' and _far(win): return None                    # 4080 帶出門：影片要傳太久，不做
    now = time.time(); F = {(j.get('kind'), j.get('pid'), j.get('k') or j.get('rv')) for j in fly or () if j}
    base = {'run': time.strftime('%m%d%H%M%S') + os.urandom(2).hex(), 'sid': 0, 'u': '', 'wf': {'id': 'sg', 'nm': '✂ 剪輯'}, 'parts': [], 'rg': None, 't': round(now), 'auto': 1}; L = _live(win)
    for p in L:
        b = dict(base, pid=p['id'], u=p['u'])
        for r in p.get('R') or []:
            if r['st'] in ('wait', 'run') and ('sgr', p['id'], r['v']) not in F and now >= float(r.get('nx') or 0):
                if r['spec'].get('stem') and who != '3060': continue              # 拆好的人聲放在 3060
                r['st'] = 'run'; d = r['spec']['t1'] - r['spec']['t0']; return dict(b, kind='sgr', rv=r['v'], spec=r['spec'], dur=round(d), est=[['sgr', '', round(20 + 0.6 * d), 0]])
        for k in _left(p, now):
            if ('sgp', p['id'], k) not in F: d = p['T'][k]['d']; return dict(b, kind='sgp', k=k, dur=d, est=[['sgp', '', round(10 + 0.25 * d), 0]])
        K = _al_need(p)
        if K and ('sga', p['id'], None) not in F: h = {k: round(p['T'][k]['o'] - float(p['px'][k].get('pre') or 0), 3) for k in K if p['T'][k].get('o') is not None}; return dict(b, kind='sga', K=K, ref=p['ref'] if p.get('ad') and p.get('ref') in K else p['main'] if p['main'] in K else K[0], dur=len(K), hint=h, est=[['sga', '', 6 * len(K), 0]])
    for p in L:
        b = dict(base, pid=p['id'], u=p['u'])
        for w, kd, c in (('lk', 'sgl', .3), ('ly', 'sgw', .15), ('sv', 'sgv', .3)):
            if w != 'lk' and who != '3060': continue                              # 歌詞、拆人聲的模型只有 3060 有（聽唱歌用的那幾個）
            for k in _extra(p, w, now, who):
                if (kd, p['id'], k) not in F: d = p['px'][k]['d']; return dict(b, kind=kd, k=k, mo=2 if dance(p) or tkv(p) else 0, nm=p['song'], art=p['art'], dur=round(d), est=[[kd, '', round(8 + c * d), 0]])
    return None


def _far(win):
    try: return bool(M(win, 'hlp2').P(win).far())
    except Exception: return True


def need(win):
    try:
        if hold(win): return False
        now = time.time(); return any(any(r['st'] in ('wait', 'run') and now >= float(r.get('nx') or 0) for r in p.get('R') or []) or _left(p, now) or _al_need(p) or any(_extra(p, w, now) for w in ('lk', 'ly', 'sv')) for p in _live(win))
    except Exception: return False


def fin(win, j, d):
    try: _fin(win, j, d)
    except Exception as e:
        try: win._wd_log(f'✂ 剪輯收結果出錯：{type(e).__name__}')
        except Exception: pass


def _fin(win, j, d):
    p = P(win, j.get('pid')); res = d.get('res') if isinstance(d.get('res'), dict) else {}; now = time.time(); er = str(d.get('err') or '')[:120]; wy = str(res.get('why') or '') or ('stop' if d.get('stopped') else ''); w4 = 0 if j.get('who') == '4080' else 20      # 4080 說手上還有工作：馬上可以給 3060
    if not p: return
    k = j.get('k'); kd = j['kind']; good = d.get('ok') and not res.get('err')
    def bad(o, mx, dead):
        if '1060 太久沒有回應' in er and int(o.get('bz') or 0) < 30: o.update(bz=int(o.get('bz') or 0) + 1, err=er, nx=now + 60); return      # 1060 在忙：不算失敗，等一分鐘再接著做
        n = int(o.get('try') or 0) + 1; o.update({'try': n, 'err': str(res.get('err') or er or '沒做成')[:120], 'nx': now + 60 * n})
        if n >= mx: o.update(dead)
    if kd == 'sgp':
        if k not in p['K']: return
        o = p['px'].setdefault(k, {}); f = px(win, k)
        if wy: o['nx'] = now + w4
        elif good and f.exists() and pcm(win, k).exists(): p['px'][k] = {'ok': 1, 'd': round(float(res.get('dur') or 0), 2), 'w': int(res.get('w') or 0), 'h': int(res.get('h') or 0), 'pre': round(float(res.get('pre') or 0), 3), 'lv': res.get('lv'), 'z': f.stat().st_size}
        else: bad(o, 3, {'dead': 1})
        S(win)['pc'].pop(k, None)
        try: (root(win) / 'cut' / f'{k}.mkv').unlink(missing_ok=True)             # 從整場切出來給它的那一小段：用完就刪
        except OSError: pass
    elif kd == 'sga':
        if wy: p['anx'] = now + w4
        elif not good: n = int(p.get('atry') or 0) + 1; p.update(atry=n, anx=now + 60 * n, aerr=er or '沒做成')
        else:
            p.pop('aerr', None); p['atry'] = 0; ol = (p.get('al') or {}) if p.get('ad') and p.get('ref') == res.get('ref') else {}; p['ref'] = str(res.get('ref') or ''); al = {}      # ol：後來加影片的，原本對好的不動
            for q, z in (res.get('M') or {}).items():
                if q in p['K']: al[q] = {'o': round(float(z['o']), 4), 'q': int(z['q']), 'dr': round(float(z.get('dr') or 0), 1), 'key': int(z.get('key') or 0), 'how': str(z.get('how') or '')[:6]}
            p['al'] = {**al, **ol}
            if dance(p):
                try: motion(win, p)
                except Exception as e: win._wd_log(f'✂ 剪輯：照動作對齊出錯 {type(e).__name__}')
            if not ol: p['bpm'] = round(float(res.get('bpm') or 0), 1); p['bt'] = [round(float(t), 3) for t in (res.get('bt') or [])[:3000]]
            win._wd_log(f"✂ 剪輯：{len(al)} 段對齊，{sum(1 for z in al.values() if z['q'] >= 60)} 段很準")
    elif kd == 'sgr':
        r = next((r for r in p['R'] if r['v'] == j['rv']), None)
        if not r: return
        if wy: r.update(st='wait', nx=now + w4)
        elif good and r.get('f') and Path(r['f']).exists(): r.update(st='ok', z=Path(r['f']).stat().st_size, sec=round(float(res.get('sec') or 0)), t=round(now)); r.pop('err', None); win._wd_log(f"✂ 剪輯：成品做好了（{r['z'] / 1e6:.0f} MB，{r['sec']} 秒）")
        else: r['st'] = 'wait'; bad(r, 2, {'st': 'err'})
    elif kd in ('sgl', 'sgw', 'sgv'):
        w = {'sgl': 'lk', 'sgw': 'ly', 'sgv': 'sv'}[kd]; o = xs(p, w, k)
        if wy: o['nx'] = now + w4
        elif good and res.get('noai'): o.setdefault('na', {})[str(j.get('who') or '3060')] = round(now + 600)      # 這台沒裝 AI 元件（或還沒更新到會說它裝在哪）：給另一台，10 分鐘後再問它一次
        elif good:
            if w == 'lk': _js(root(win) / 'lk' / f'{k}.json', {q: res.get(q) for q in ('v', 'fps', 'w', 'h', 'P', 'sk', 'lu', 'n')}); S(win)['lk'].pop(k, None); o['n'] = int(res.get('n') or 0)
            elif w == 'ly':
                L = [_line(win, z) for z in (res.get('L') or [])[:400]]; _js(root(win) / 'ly' / f'{k}.json', {'lib': int(res.get('lib') or 0), 'L': L}); S(win)['ly'].pop(k, None); o['n'] = len(L)
                if L: p['lyk'] = k
            else:
                o['lv'] = res.get('lv')
                if isinstance(res.get('ve'), list): _js(root(win) / 'ft' / f'{k}.v.json', [max(0, min(100, int(v))) for v in res['ve'][:8000]]); S(win).get('ft', {}).pop(k, None)
            o['ok'] = 1; o.pop('na', None)
            if w == 'lk' and automir(win, p): win._wd_log('✂ 剪輯：有一段左右相反，自動翻過來了')
            if w == 'lk': o['v'] = 3 if int(j.get('mo') or 0) >= 2 else 2 if dance(p) else 1
            if w == 'lk' and dance(p):
                try: motion(win, p)
                except Exception as e: win._wd_log(f'✂ 剪輯：照動作對齊出錯 {type(e).__name__}')
        else: bad(o, 3, {'dead': 1})
    save(win, p)


def _line(win, z):
    """一句歌詞：轉成台灣用字（一個字對一個字，時間才不會亂）."""
    a, b, U, T = z; t = ''.join(U); s = _tw(win, t)
    if len(s) == len(t) and s != t:
        o = []; i = 0
        for u in U: o.append(s[i:i + len(u)]); i += len(u)
        U = o
    return [round(float(a), 2), round(float(b), 2), [str(u)[:20] for u in U][:60], [round(float(t), 2) for t in T][:60]]


# ---------------- 給工人影片、收工人做的檔 ----------------
EXT = {'px': '.mp4', 'pcm': '.pcm', 'mix': '.mix.m4a', 'voc': '.voc.m4a', 'ins': '.ins.m4a'}
def pxf(win, w, k): return root(win) / 'px' / f'{k}{EXT[w]}'
def px(win, k): return pxf(win, 'px', k)
def pcm(win, k): return pxf(win, 'pcm', k)


def src(win, k, pid=''):
    """工人要這一段的影片：本機有檔 → 直接給；跳舞的從整場切那一小段；只剩 YouTube → 給網址，工人自己拿那幾分鐘."""
    p = P(win, pid); t = ((p or {}).get('T') or {}).get(k) or {}; s = S(win)['src']; pc = S(win)['pc']
    if t.get('dk'): job = lambda: _dsrc(win, p, k, t)
    else:
        x = win._jh_load('items', {}).get(k)
        if not x: return {'err': '這一段不在了'}
        def job():                                                              # V1.6.35 找檔案也在背景：硬碟忙的時候馬上回「在找」，不會讓工人等到逾時
            if win._jh_path(k) is not None: return {'ok': True, 'file': 1}
            y = _yt(x)
            if not y: raise RuntimeError('這一段的影片不在了')
            return _yturl(win, y, float(x['d']))
    c = s.get(k)
    if c and c.get('ok') and time.time() - c['t'] < 3000 and (not c['ok'].get('file') or not t.get('dk') or pc.get(k) and Path(pc[k]).exists()): return c['ok']
    if c and c.get('err') and time.time() - c['t'] < 30: return {'err': c['err']}
    if c and c.get('th') and c['th'].is_alive(): return {'wait': 1, 'msg': c['msg']}
    c = s[k] = {'t': time.time(), 'msg': '1060 在切那一小段' if t.get('dk') else '跟 YouTube 要影片' if _yt(x) else '1060 在找那一段'}
    def run():
        try: c['ok'] = job()
        except Exception as e: c['err'] = str(e)[:100] if isinstance(e, RuntimeError) else type(e).__name__
        c['t'] = time.time()
    c['th'] = threading.Thread(target=run, name='TikLiveCutSrc', daemon=True); c['th'].start(); c['th'].join(1.0); return c['ok'] if c.get('ok') else {'err': c['err']} if c.get('err') else {'wait': 1, 'msg': c['msg']}


def _dsrc(win, p, k, t):
    """跳舞的一段：剪好的那個檔直接給；好幾段接起來的、檔不在的 → 從整場照抄切那一小段（不重壓，1060 不費力）."""
    dl = M(win, 'dancelab'); c = dl.clips(win, p['u'])['K'].get(t['dk']) or {}; z = {'sid': t['sid'], 't': float(t['t']), 'd': float(t['d']), 'id': t.get('th') or c.get('id') or '', 'yt': c.get('yt') or '', 'src': c.get('src') or 'lo', 'so': float(t.get('so') or 0)}
    if int(c.get('j') or 0) <= 1 and z['id'] and not z['yt'] and not z['so'] and abs(z['d'] - float(c.get('d') or z['d'])) < 1:      # 整段都是這一首：剪好的檔直接給
        f = win._jh_path(z['id'])
        if f is not None: S(win)['pc'][k] = str(f); return {'ok': True, 'file': 1}
    r = dl._src(win, z)
    if not r: raise RuntimeError('這一段的影片不在了')
    kind, f, s = r
    if kind == 'yt': return _yturl(win, (f, float(s)), z['d'], 2.0)
    g = G(win); ff = SL(win).ff_of(win); o = root(win) / 'cut' / f'{k}.mkv'; o.parent.mkdir(parents=True, exist_ok=True); tp = o.with_suffix('.part')
    if not ff: raise RuntimeError('1060 沒有 FFmpeg')
    a = max(0.0, s - 0.5); q = g['_run_low_io']([str(ff), '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-ss', f'{a:.3f}', '-t', f"{s - a + z['d'] + 1.0:.3f}", '-copyts', '-i', f, '-map', '0:v:0', '-map', '0:a:0', '-c', 'copy', '-f', 'matroska', str(tp)], timeout=600, governed=not win._is_ssd_path(f), **g['_no_window_kwargs'](idle=True))
    if q.returncode or not tp.exists() or tp.stat().st_size < 20000: tp.unlink(missing_ok=True); raise RuntimeError('這一段切不出來')
    os.replace(tp, o); S(win)['pc'][k] = str(o); return {'ok': True, 'file': 1, 'at': round(s, 3)}      # at＝要的那一秒是整場的第幾秒；工人看檔案的開頭時間就知道多拿了幾秒


def _yturl(win, y, d, pad=PAD):
    a, dn = win._ytdlp_paths()
    if not (a and dn): a = max(0.0, y[1] - pad); return {'ok': True, 'vid': y[0], 'off': round(a, 3), 'pre': round(y[1] - a, 3), 'dur': round(y[1] - a + d + pad, 2)}      # V1.6.36 1060 沒裝抓 YouTube 的工具：3060、4080 自己有
    r = subprocess.run([str(a), '--no-playlist', '--js-runtimes', f'deno:{dn}', '-f', 'bv*[ext=mp4][vcodec^=avc1]+ba[ext=m4a]/bv*+ba/b', '-S', 'res:1080', '-j', f'https://www.youtube.com/watch?v={y[0]}'], capture_output=True, text=True, errors='replace', timeout=180, **G(win)['_no_window_kwargs'](idle=True))
    try: j = json.loads((r.stdout or '').strip().splitlines()[-1]); F = j.get('requested_formats') or [j]; U = [str(f['url']) for f in F][:2]
    except Exception: raise RuntimeError('YouTube 沒有給影片（剛傳的還在處理，或今天擋住了）')
    a = max(0.0, y[1] - pad); return {'ok': True, 'url': U, 'off': round(a, 3), 'pre': round(y[1] - a, 3), 'dur': round(y[1] - a + d + pad, 2)}


def put(win, q, body):
    """工人把做好的檔一塊一塊傳回來（一塊最多 16 MB）：px＝小檔、pcm＝比對用的聲音、mix／voc／ins＝預覽聽的、out＝成品."""
    w = str(q.get('w') or ''); k = str(q.get('k') or ''); i, n = int(q.get('i') or 0), int(q.get('n') or 0); U = S(win)['up']; r = None
    if w not in EXT and w != 'out' or not re.fullmatch(r'[0-9a-f]{10,12}', k) or not 0 <= i < n <= 400: return {'ok': False}
    if w == 'out':
        p = P(win, k); r = next((r for r in (p or {}).get('R') or [] if str(r['v']) == str(q.get('v'))), None)
        if not r: return {'ok': False}
        f = _outf(win, p, r)
    else: f = pxf(win, w, k)
    f.parent.mkdir(parents=True, exist_ok=True); t = f.with_name(f.name + '.part'); key = (w, k, str(q.get('v') or ''))
    if i == 0: U[key] = 0; t.unlink(missing_ok=True)
    if U.get(key) != i: return {'ok': False, 'message': '順序不對，從頭傳'}
    with open(t, 'ab') as o: o.write(body)
    U[key] = i + 1
    if i + 1 == n:
        U.pop(key, None)
        if t.stat().st_size != int(q.get('z') or 0): t.unlink(missing_ok=True); return {'ok': False, 'message': '大小不對'}
        os.replace(t, f)
        if r is not None: r['f'] = str(f); save(win, p)
        else: _tidy(win)
    return {'ok': True}


def _outf(win, p, r):
    safe = lambda s: re.sub(r'[\\/:*?"<>|\s]+', '_', str(s)).strip('._')[:40] or 'x'; nk = (getattr(win, 'streamer_names', {}) or {}).get(p['u'], p['u'])
    return Path(win.video_root()) / 'TikLive_精華' / f"{safe(nk)}_@{safe(p['u'])}" / ('跳舞剪輯' if dance(p) else '唱歌剪輯') / f"{safe(p['song'])}_{time.strftime('%Y%m%d', time.localtime(p['t']))}_{p['id'][:4]}_{r['v']}.mp4"


def _tidy(win):
    """小檔最多留 8 GB，清最舊的；那個專案再打開的時候才會重做（old），不會自己一直重做."""
    try:
        L = sorted((root(win) / 'px').glob('*.*'), key=lambda f: -f.stat().st_mtime); tot = 0
        for f in L:
            tot += f.stat().st_size; k = f.name.split('.')[0]
            if tot > 8e9 and not f.name.endswith('.part'):
                f.unlink(missing_ok=True)
                for p in _live(win):
                    if ready(p, k): p['px'][k] = {'old': 1}
    except OSError: pass


def w_route(win, sock, n, q, body, A):
    """工人來拿、來交的（鑰匙在 singlab.route 已經比對過）."""
    k = str(q.get('k') or ''); pid = str(q.get('p') or '')
    if not re.fullmatch(r'[0-9a-f]{10,12}', k): A._send(win, sock, {'err': '編號不對'}); return True
    if n == 'sg/src': A._bg(win, sock, lambda: src(win, k, pid)); return True
    if n == 'sg/up': b = bytes(body or b''); A._bg(win, sock, lambda: put(win, q, b)); return True
    def work():                                                                 # 找檔案會等硬碟：放背景
        t = ((P(win, pid) or {}).get('T') or {}).get(k) or {}; f = (S(win)['pc'].get(k) if t.get('dk') else win._jh_path(k)) if n == 'sg/vid' else pcm(win, k) if n == 'sg/pcm' else px(win, k) if n == 'sg/pxf' else None
        if f is None: win._ui_call.emit(lambda: win._phone_send(sock, '404 Not Found', 'x'))
        else: win._web_send_file(sock, Path(f), 'application/octet-stream', touch=False)
    threading.Thread(target=work, name='TikLiveCutFile', daemon=True).start(); return True


# ---------------- 對好的時間、臉、歌詞 ----------------
def usable(p): return [k for k in p['K'] if ready(p, k) and (p.get('al') or {}).get(k) and (p['al'][k]['q'] > 0 or k in (p.get('aj') or {}))]
def mo(p, k): return ((p.get('mo') or {}).get(k) or {}) if dance(p) and not p.get('nomo') else {}      # V1.6.37 照動作對的：d 再移幾秒、r 這一場快幾倍
def off(p, k): return p['al'][k]['o'] + float((p.get('aj') or {}).get(k) or 0) + float(mo(p, k).get('d') or 0)      # 這個檔的第 0 秒＝歌的第幾秒
def spd(p, k): return float(mo(p, k).get('r') or 1)
def show(p): K = [k for k in usable(p) if (k not in (p.get('no') or []) or k == p['main']) and (p.get('ad') or {}).get(k, 1)]; K.sort(key=lambda k: k != p['main']); return K      # 真的拿來用的，主唱排第一


def rng(p, k):
    """這一段在歌的第幾秒到第幾秒有內容. 跳舞的：只算真的在跳的那一截（前後多拿的不算）."""
    o = off(p, k); x = p['px'][k]; r = spd(p, k)
    if dance(p): a = o + float(x.get('pre') or 0) / r; return a, min(o + x['d'] / r, a + float(p['T'][k]['d']) / r)
    return o, o + x['d']


def span(p, how='both'):
    """這首歌的時間（以標準那一段的開頭當 0）：both＝大家都有的那一段、all＝從最早到最晚."""
    L = [rng(p, k) for k in show(p) if k not in (p.get('ad') or {})] or [rng(p, k) for k in show(p)]      # 後來才加的：不可以讓整支變短
    if not L: return 0.0, 0.0
    a, b = max(x[0] for x in L), min(x[1] for x in L); m = 8 if dance(p) else 15
    if how == 'all' or b - a < m: a, b = min(x[0] for x in L), max(x[1] for x in L)
    if p.get('cr') and how != 'all':                                             # 你自己選的頭尾
        c, d = max(a, p['cr'][0]), min(b, p['cr'][1])
        if d - c >= 5: a, b = c, d
    return round(a, 3), round(b, 3)


def look(win, k):
    c = S(win)['lk']
    if k not in c:
        if len(c) > 60: c.clear()
        c[k] = _jl(root(win) / 'lk' / f'{k}.json', None) or {}
    return c[k]


def clips(win, p, K, raw=0):
    """給 cutplan 用的：每一段的時間範圍＋臉在哪（時間換成歌的時間）."""
    C = CP(win); O = []
    for k in K:
        lk = look(win, k); x = p['px'][k]
        if lk and (p.get('mr') or {}).get(k): lk = C.mirror(lk)
        r = spd(p, k); lk = dict(lk, fps=float(lk.get('fps') or 1) * r) if lk and r != 1 else lk
        c = C.Clip(k, off(p, k), x['d'] / r, lk or {'w': x['w'] or 1080, 'h': x['h'] or 1920, 'P': []}); c.a, c.b = rng(p, k); g = (p.get('rg') or {}).get(k); O.append(c)
        if p.get('rg'): c.eq = 1
        if k in (p.get('sr') or []): c.wt = STAR
        c.sw = min(int(x.get('w') or 0) or 720, int(x.get('h') or 0) or 1280)
        if g and not raw: c.a, c.b = max(c.a, g[0]), max(max(c.a, g[0]) + .1, min(c.b, g[1]))      # V1.6.51 你設的出場區間
    return O


def automir(win, p):
    """跳舞：跟標準版左右相反的（自拍鏡像）→ 自動翻過來. 一段只判斷一次；你按過「左右翻」的照你的."""
    if not dance(p) or p['main'] not in usable(p): return 0
    C = CP(win); m = p['main']; am = p.setdefault('am', {}); n = 0; F = lambda k: (p.get('mr') or {}).get(k); lk0 = look(win, m)
    if not lk0.get('P'): return 0
    A = C.Clip(m, off(p, m), p['px'][m]['d'], C.mirror(lk0) if F(m) else lk0); a0, b0 = rng(p, m)
    for k in usable(p):
        lk = look(win, k)
        if k == m or k in am or F(k) or not lk.get('P'): continue
        a, b = rng(p, k); a, b = max(a, a0), min(b, b0); o, d = off(p, k), p['px'][k]['d']; X, Y = C.Clip(k, o, d, lk), C.Clip(k, o, d, C.mirror(lk)); T = [a + (b - a) * (i + .5) / 90 for i in range(90)] if b - a >= 5 else []; T = [t for t in T if A.at(t) and X.at(t) and Y.at(t)]
        if len(T) < 15: continue
        u1 = sum(C.unlike(A.at(t), X.at(t)) for t in T) / len(T); u2 = sum(C.unlike(A.at(t), Y.at(t)) for t in T) / len(T); am[k] = [round(u1, 2), round(u2, 2)]
        if u2 < u1 - .08 and u2 < .8 * u1: p.setdefault('mr', {})[k] = 1; n += 1
    return n


def motion(win, p, redo=()):
    """V1.6.37 跳舞：用動作再對準一次（舉到最高、搖到最邊的那一刻）. 一段只算一次；你自己調過的不動. 先用聲音量到的快慢（dr），再用動作修."""
    if not dance(p) or not (p.get('al') or {}).get(p.get('ref')): return 0
    C = CP(win); m = p['ref']; n = 0; D = p.setdefault('mo', {}); lk = lambda k: (lambda z: C.mirror(z) if z and (p.get('mr') or {}).get(k) else z)(look(win, k)); A = None; K = [k for k in p['K'] if ready(p, k) and (p.get('al') or {}).get(k) and p['al'][k]['q'] > 0]
    if m not in K: return 0
    for k in K:
        z = p['al'][k]; L = lk(k); sg = [z['o'], z.get('dr'), len(L.get('P') or []), round(float(L.get('fps') or 0), 2), int(bool((p.get('mr') or {}).get(k))), len(lk(m).get('P') or []), m]
        if k == m: D.pop(k, None); continue
        if (D.get(k) or {}).get('sg') == sg and k not in redo: continue
        if float((p.get('aj') or {}).get(k) or 0) and k not in redo:              # 你已經用眼睛調過：不再動它
            if k not in D: D[k] = {'d': 0, 'r': 1, 'h': 'you', 'sg': sg}
            continue
        d = float(p['px'][k]['d']); pre = float(p['px'][k].get('pre') or 0); T = float(p['T'][k]['d']); a0, b0 = p['al'][m]['o'] + float(p['px'][m].get('pre') or 0), p['al'][m]['o'] + float(p['px'][m]['d']); b0 = min(b0, a0 + float(p['T'][m]['d']))
        def fit(o, r, h):                                                         # 照這個快慢，跟標準版比動作
            q = dict(L, fps=float(L.get('fps') or 1) * r); B = C.Clip(k, o, d / r, q); B.a, B.b = o + pre / r, min(o + d / r, o + (pre + T) / r); return C.motion(A, B), o, r, h
        o = float(z['o']); dr = float(z.get('dr') or 0) / 1e4; c = max(0.0, min(d, (max(a0, o) + min(b0, o + d)) / 2 - o)); Z = [(o, 1.0, '')]      # c＝疊到的那一段的中間：聲音是在那裡對準的
        if .001 <= abs(dr) <= .06: Z.insert(0, (o - c * dr, 1 / (1 + dr), 'snd'))
        if L.get('P') and lk(m).get('P'):
            if A is None: A = C.Clip(m, p['al'][m]['o'], p['px'][m]['d'], lk(m)); A.a, A.b = a0, b0
            G = [x for x in (fit(*q) for q in Z) if x[0] and (x[0]['n'] >= 2 or abs(x[0]['d']) <= .12)]      # 一個明顯的動作都沒對到，卻要移很多：不信，照聲音的
            best = max(G, key=lambda x: (x[0]['c'] - 400 * abs(x[0]['sl']) - 10 * abs(x[0]['d']))) if G else None
        else: best = None
        if best:
            x, o1, r, h = best; t0 = x['t0']; sl = x['sl']; w = (t0 - o1) * r; r2 = r / (1 + sl); o2 = t0 + x['d'] - w / r2      # 歌的第 t0 秒那一格（檔案的第 w 秒）往後移 d；快慢再修 sl
            D[k] = {'d': round(o2 - o, 4), 'r': round(r2, 6), 'h': 'mov', 'c': x['c'], 'n': x['n'], 'P': x['P'], 'm': round(x['d'], 3), 'sg': sg}
        else: o1, r, h = Z[0]; D[k] = {'d': round(o1 - o, 4), 'r': round(r, 6), 'h': h, 'c': 0, 'n': 0, 'P': [], 'm': 0, 'sg': sg}
        n += 1
    return n


def lyric(win, p):
    """歌詞：歌的時間、你改過的字. → [[開始, 結束, [字], [每個字開始], 第幾句]]."""
    k = p.get('lyk')
    if not k or k not in usable(p): return []
    c = S(win)['ly']
    if k not in c: c[k] = _jl(root(win) / 'ly' / f'{k}.json', None) or {}
    o = off(p, k) + float(p.get('lyo') or 0); E = p.get('lye') or {}; O = []
    for i, (a, b, U, T) in enumerate(c[k].get('L') or []):
        e = E.get(str(i)) or {}
        if e.get('d'): continue
        if e.get('x'):                                                           # 你改過字：照原本的時間平均分給新的字
            V = re.findall(r"[A-Za-z']+|[^\sA-Za-z']", e['x'])[:60]; m = len(V); n = len(U); Q = list(T) + [b]
            if not m: continue
            T = []
            for q in range(m): z = q * n / m; w = int(z); T.append(Q[w] + (Q[min(n, w + 1)] - Q[w]) * (z - w))
            U = V
        O.append([round(a + o, 2), round(b + o, 2), U, [round(t + o, 2) for t in T], i])
    return O


def _join(U):
    o = ''
    for w in U: o += (' ' if o and re.match(r"[A-Za-z']", w) and re.match(r"[A-Za-z']", o[-1]) else '') + w
    return o


def split2(U, mx):
    """一句太長 → 分兩行（從中間附近切，英文不切在字中間）."""
    n = len(_join(U))
    if n <= mx or len(U) < 4: return [len(U)]
    b, c, s = len(U), 1e9, 0
    for i, u in enumerate(U[:-1]):
        s += len(u); d = abs(s - n / 2)
        if d < c: c, b = d, i + 1
    return [b, len(U)]


def ass(p, L, a, b):
    """字幕檔（輸出的時候燒進去）：唱到哪、亮到哪. 1 彩色掃過、2 粗體大字、3 小字一行."""
    st = int(p.get('sub') or 1); sz, mx, ol, mv, hi, lo = {1: (76, 12, 5, 300, '&H00C67AFF', '&H00FFFFFF'), 2: (96, 9, 8, 330, '&H0033D8FF', '&H00FFFFFF'), 3: (52, 18, 3, 170, '&H00FFFFFF', '&H00BEBEBE')}[st]
    H = f"[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: K,Microsoft JhengHei,{sz},{hi},{lo},&H00101010,&H64000000,-1,0,0,0,100,100,2,0,1,{ol},2,2,60,60,{mv},1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    ts = lambda t: f'{int(t // 3600)}:{int(t // 60) % 60:02d}:{t % 60:05.2f}'; es = lambda s: re.sub(r'[{}\\\n\r]', '', s); O = []
    for n, (t0, t1, U, T, _i) in enumerate(L):
        if t1 <= a + .1 or t0 >= b - .1: continue
        s = max(a, L[n - 1][1] if n else -9e9, t0 - .35); e = min(b, t1 + .1, max(t1, L[n + 1][0] - .35) if n + 1 < len(L) else 9e9); x = ''; c = s; B = split2(U, mx)      # e：前一句沒收掉、下一句就出來的話，字幕會被擠到上面去
        for i, w in enumerate(U):
            g = round(100 * (T[i] - c)); x += f'{{\\k{g}}}' if g > 0 else ''; c = max(c, T[i]); q = T[i + 1] if i + 1 < len(T) else t1; d = max(1, round(100 * (q - c))); sp = ' ' if i and i not in B and re.match(r"[A-Za-z']", w) and re.match(r"[A-Za-z']", U[i - 1][-1:]) else ''; x += f'{{\\kf{d}}}{sp}{es(w)}'; c += d / 100
            if i + 1 in B[:-1]: x += '\\N'
        O.append(f'Dialogue: 0,{ts(max(0, s - a))},{ts(max(0, e - a))},K,,0,0,0,,{{\\fad(120,80)}}{x}')
    return H + '\n'.join(O) + '\n'


# ---------------- 怎麼切、怎麼擺 ----------------
def _sig(win, p): return hashlib.sha1(json.dumps([p['cut'], int(p.get('sd') or 0), p['main'], [[k, round(off(p, k), 2), int(bool(look(win, k).get('P')))] + ([round(spd(p, k), 4)] if spd(p, k) != 1 else []) for k in sorted(show(p))], span(p), sorted(p.get('use') or []), p.get('mr') or {}, bool(p['cut'][:4] in ('line', 'roun') and p.get('lyk')) and 2, int(p.get('ord') or 0)] + ([p['rg']] if p.get('rg') else []) + ([p['hd']['R'], p['hd']['S']] if hdn(p) else []) + ([[int(p.get('stg') or 0), int(p.get('gf') or 0), int(p.get('gfb') or 0), int(p.get('gd') or 0), p.get('fv') or [], (p.get('mx') or 'off') != 'off', ftr(win, p)]] if extra(p) else []), sort_keys=True).encode()).hexdigest()[:12]


def fx(p, k, c):
    """你自己調的位置（左右、上下、放大）套上去."""
    f = (p.get('fx') or {}).get(k)
    if not f: return c
    x, y, w, h = c; z = max(.6, min(2.0, float(f[2]))); s = min(1.0 / w, 1.0 / h, 1.0 / z); W, H = w * s, h * s; cx, cy = x + w / 2 - float(f[0]) * W, y + h / 2 - float(f[1]) * H; return [round(max(0.0, min(1 - W, cx - W / 2)), 4), round(max(0.0, min(1 - H, cy - H / 2)), 4), round(W, 4), round(H, 4)]


def plan(win, p, fresh=False):
    """瞬間換裝：現在的切法（存在專案裡；你改過的照你的）. → {S:[[第幾秒, 哪一段, 切哪一塊, 多像]], use, far}."""
    q = p.get('sq') or {}; K = show(p); C = CP(win)
    if len(K) < 2: return {'S': [], 'use': K, 'far': []}
    sg = _sig(win, p)
    if q.get('sig') == sg and not fresh: return q
    A = clips(win, p, K); a, b = span(p); M_ = {c.k: c for c in A}; use = tuple(p.get('use') or []); r = None
    if q.get('mn') and q.get('S') and not fresh:                                 # 你自己改過切法：時間和哪一段照舊，只重算位置
        S_ = [(max(a, s[0]), s[1]) for s in q['S'] if s[1] in M_ and s[0] < b - .3]; S_ = [s for i, s in enumerate(S_) if i + 1 >= len(S_) or S_[i + 1][0] - s[0] > .05]
        if S_: S_[0] = (a, S_[0][1]); T0, _u = C.frame(A, p['main'], room=1, use=use); un = lambda t, i, j: C.unlike(M_[i].at(t), M_[j].at(t), M_[i].z, M_[j].z); r = {'S': C.place(M_, S_, T0, b, un), 'use': q.get('use') or K}
    mn = int(r is not None)
    H = hdn(p); gen = r is None; KR = []; HL = []; sy = set()
    for x, y in sorted(H.get('R') or []) if H.get('S') else []:                  # 照舊的範圍：連在一起的先併起來
        x, y = max(a, x), min(b, y)
        if KR and x - KR[-1][1] < .05: KR[-1][1] = max(y, KR[-1][1])
        elif y - x > .3: KR.append([x, y])
    for x, y in KR:                                                              # 一刀一刀；從一格的中間開始的，補一刀在頭上
        Z = [(q_[0], q_[1]) for q_ in H['S'] if x - .05 <= q_[0] < y - .05 and q_[1] in M_]; z0 = fat(H, x)
        if (not Z or Z[0][0] > x + .05) and z0 and z0[1] in M_:
            Z = [(x, z0[1])] + Z
            if (p.get('mx') or 'off') == 'off' and not p.get('mw') and not (H.get('mx') or {}).get(f'{z0[0]:.2f}'): sy.add(x)
        HL += [(t, Z[n + 1][0] if n + 1 < len(Z) else y, k) for n, (t, k) in enumerate(Z)]
    if r is None and p['cut'][:5] == 'round': r = rounds(win, p, A, a, b, use)
    if r is None: r = C.plan(A, p['main'], a, b, p.get('bt') or [], p['cut'], int(p.get('sd') or 0), lycut(lyric(win, p), p.get('bt') or [], p['cut']) if p['cut'][:4] == 'line' else [], 5.0 if not dance(p) else max(2.0, min(5.0, (b - a) / 6)), HL + [tuple(l) for l in p.get('lk') or [] if l[2] in M_ and not any(l[0] < y - .05 and l[1] > x + .05 for x, y, _k in HL)], use, sorted(K, key=lambda k: p['T'][k].get('w') or 0) if p.get('ord') else ())
    if gen and HL and r['S']:                                                    # 照舊的一刀都不差，中間接新排的
        N_ = [(q_[0], q_[1]) for q_ in r['S']]; S_ = []; t = a
        for x, y in KR + [[b, b]]:
            if x - t > .3:
                c_ = [q_ for q_ in N_ if q_[0] <= t + .05][-1:]; mid = [q_ for q_ in N_ if t + .25 < q_[0] < x - .25]
                if c_ and not (S_ and S_[-1][1] == c_[0][1]): S_.append((t, c_[0][1]))
                S_ += mid
            S_ += [(q_[0], q_[2]) for q_ in HL if x - .05 <= q_[0] < y - .05 and not (q_[0] in sy and S_ and S_[-1][1] == q_[2])]; t = max(t, y)
        if S_: S_[0] = (a, S_[0][1])
        T0, _u = C.frame(A, p['main'], room=1, use=use); un = lambda t, i, j: C.unlike(M_[i].at(t), M_[j].at(t), M_[i].z, M_[j].z); r = dict(r, S=C.place(M_, S_, T0, b, un))
    hv = [t for t in q.get('hv') or [] if any(abs(t - s[0]) < .02 for s in r['S'])]
    if gen and r['S'] and extra(p): r, hv = polish(win, p, A, a, b, r, KR, [t for t in H.get('hv') or [] if inr(KR, t)], use)
    p['sq'] = {'sig': sg, 'hv': hv, 'S': r['S'], 'use': r['use'], 'far': [c.k for c in A if c.ok and (c.far or c.near) and c.k not in use], 'mn': mn}; save(win, p); return p['sq']


# V1.6.57 使用者 12/29 03:59：「有一個日期，影像在切換的時候日期就跟著影像出現，有點像回顧的影片，放在哪裡讓我自己調」「十四支就切十四次或二十八次，照日期切，輪到那一支他是主唱，其他變成同樣聲音的和音，一起調」
def rounds(win, p, A, a, b, use):
    """每一支輪流出來一次（round1）或兩次（round2）：時間平均分，切在最近的一句歌詞（沒有歌詞就拍子）. 預設照日期."""
    C = CP(win); M_ = {c.k: c for c in A}; K = sorted(M_, key=lambda k: (p['T'][k].get('w') or 0, k)); sd = int(p.get('sd') or 0); rn = __import__('random').Random(sd)
    if not p.get('ord'): rn.shuffle(K)
    n = len(K) * (2 if p['cut'] == 'round2' else 1); n = max(2, min(n, int((b - a) / 1.2))); st = (b - a) / n; P_ = [t for t in lycut(lyric(win, p), p.get('bt') or [], 'lineh') if a + .8 < t < b - .8]; P_ = P_ if len(P_) >= n * .8 else [t for t in p.get('bt') or [] if a + .8 < t < b - .8]; S_ = []; Q = []; t = a
    for i in range(n):
        w_ = a + st * (i + 1); L = [x for x in P_ if abs(x - w_) <= .45 * st and x > t + .8] if i < n - 1 else []; e = (rn.choice(sorted(L, key=lambda x: abs(x - w_))[:2]) if sd and L else min(L, key=lambda x: abs(x - w_))) if L else w_ if i < n - 1 else b
        if not Q: Q = list(K)
        cov = [k for k in Q if M_[k].a <= t + .05 and M_[k].b >= e - .05 and not (S_ and S_[-1][1] == k)] or [k for k in K if M_[k].a <= t + .05 and M_[k].b >= e - .05 and not (S_ and S_[-1][1] == k)]      # 輪到的那支這時候沒畫面：先給下一支，等一下再輪它
        if cov: k = cov[0]; k in Q and Q.remove(k); S_.append((t, k)); t = e
    if not S_ or S_[0][0] > a + .05: return None
    T0, _u = C.frame(A, p['main'], room=1, use=use); un = lambda t, i, j: C.unlike(M_[i].at(t), M_[j].at(t), M_[i].z, M_[j].z); return {'S': C.place(M_, S_, T0, b, un), 'use': K}


def harm(p):
    """其他人一起當和聲：全部加起來差不多多大聲（人越多、每一個越小），每一支一樣."""
    if p.get('hm') is None: return
    O = [k for k in p['K'] if k != p['main']]; n = sum(1 for k in O if k in show(p)) or 1; v = int(round(int(p['hm']) / n ** .5))
    for k in O: p['vol'][k] = v


DTF = ('%Y.%m.%d', '%Y/%m/%d', '%Y年%m月%d日', '%m/%d', '%b %d %Y')
def dates(win, p, S_, MX, b):
    """日期跟著畫面 → [[第幾秒, 到第幾秒, 格子 x, y, 寬, 高, 字]]. 頁面自己照位置畫，輸出用同一份."""
    if not int(p.get('dts') or 0): return []
    f = DTF[int(p.get('dtf') or 0) % len(DTF)]; tx = lambda k: (time.strftime(f.replace('年', '~y').replace('月', '~m').replace('日', '~d'), time.localtime(p['T'][k]['w'])).replace('~y', '年').replace('~m', '月').replace('~d', '日').upper() if p['T'][k].get('w') else '')
    if p['lay'] != 'cut': a = span(p)[0]; return [[a, b, x, y, w, h, tx(k)] for k, x, y, w, h in grid(win, p)[1] if tx(k)]
    O = []
    for i, s in enumerate(S_):
        e = S_[i + 1][0] if i + 1 < len(S_) else b
        for k, x, y, w, h in [[c_[0], *CL(win).inbox(c_)] for c_ in MX[i]] if MX[i] else [[s[1], 0, 0, 1080, 1920]]:
            if tx(k): O.append([round(s[0], 3), round(e, 3), x, y, w, h, tx(k)])
    return O


def dpos(p, z):
    """一個日期真的放在哪、多大（webphone_page 的 dtPos 同一個算法）→ (x, y, 字多大)."""
    t0, t1, x, y, w, h, s = z; em = 62 * int(p.get('dtz') or 100) / 100 * (w / 1080) ** .7; fw = .64 if int(p.get('dts') or 0) == 3 else .56; tw = sum(em * (1 if ord(c) > 255 else fw) for c in s) / 2 + em * .4; th = em * .8; cl = lambda v, lo, hi: (lo + hi) / 2 if lo > hi else max(lo, min(hi, v))
    return round(cl(x + w * int(p.get('dtx') if p.get('dtx') is not None else 50) / 100, x + tw, x + w - tw), 1), round(cl(y + h * int(p.get('dty') if p.get('dty') is not None else 9) / 100, y + th, y + h - th), 1), round(em, 1)


def tkv(p): return max(0, min(100, int(p['tk'] if p.get('tk') is not None else 70))) / 100      # 臉一直在中間：多強（預設 70）
def trk(p): return p.get('tr') or ('flash' if p.get('fl') else 'cut')


def tracks(win, p):
    """V1.6.39 每一段的畫面怎麼跟著臉走（瞬間換裝、幾格一起都可以）. 算過的記著."""
    s = tkv(p); K = show(p)
    if not s or len(K) < 2: return {}
    q = json.dumps([s, int(p.get('tc') or 0), p['lay'], int(p.get('gl') or 0) if p['lay'] == 'grid' else 0, p['main'], sorted(p.get('use') or []), [[k, round(off(p, k), 3), round(spd(p, k), 5), len(look(win, k).get('P') or []), look(win, k).get('fps'), int(bool((p.get('mr') or {}).get(k)))] for k in K]]); c = S(win).setdefault('tp', {})
    if (c.get(p['id']) or ('',))[0] != q:
        C = CP(win); A = clips(win, p, K[:12] if p['lay'] == 'grid' else K, 1)
        if p['lay'] == 'grid': r = C.grid_track(A, p['main'], int(p.get('gl') or 0), s, int(p.get('tc') or 0))
        else: C.frame(A, p['main'], use=tuple(p.get('use') or [])); r = C.track(A, s, C.home(A, p['main'], int(p.get('tc') or 0)))
        if len(c) > 20: c.clear()
        c[p['id']] = (q, r)
    O = {}
    for k, z in c[p['id']][1].items():                                           # 你自己調的位置、大小：整條路線一起移
        if (p.get('fx') or {}).get(k):
            P_ = z['P']; R = [fx(p, k, [P_[i] / 10000, P_[i + 1] / 10000, z['w'], z['h']]) for i in range(0, len(P_), 2)]; z = dict(z, w=R[0][2], h=R[0][3], P=[int(round(v * 10000)) for r in R for v in r[:2]])
        O[k] = z
    return O


def tyv(win, p):
    """臉在畫面多高的地方（放大、轉的過場以那裡當中心）."""
    C = CP(win); A = clips(win, p, show(p)); return round(C.home(A, p['main'])[1], 3) if A else .36


def lycut(L, bt, how='line'):
    """「每句歌詞」切在哪：新的那一句開頭的前一拍（使用者 12/28 01:56：「切在句子開頭的前一拍或前半拍，結尾很多都在拉長音，那時候切很不連貫」）. 一定在上一句最後一個字唱出來以後. lineh＝前半拍、line0＝原本的（一開口就切）."""
    if how == 'line0': return [z[3][0] - .05 for z in L]
    iv = sorted(q - p for p, q in zip(bt, bt[1:])); iv = iv[len(iv) // 2] if len(iv) >= 7 else 0; O = []
    for i, z in enumerate(L):
        t = z[3][0]; lo = (L[i - 1][3][-1] + .25) if i else -9e9; c = max((b for b in bt if t - 1.35 * iv <= b <= t - .45 * iv), default=None) if iv else None
        if how == 'lineh': c = t - max(.2, min(.4, .5 * (iv or .6)))
        elif c is None: c = t - min(.6, iv or .45)
        c = max(c, min(lo, t - .05))
        if not O or c - O[-1] > .3: O.append(round(c, 3))
    return O


def segs(win, p, tp=None):
    tp = tracks(win, p) if tp is None else tp; C = CP(win); return [[s[0], s[1], C.tat(tp[s[1]], s[0]) if s[1] in tp else fx(p, s[1], s[2]), s[3]] for s in plan(win, p).get('S') or []]


def mixes(win, p, S_, b):
    """V1.6.40 混合排列 → (每一格放哪幾支, 每一種格子切哪一塊)."""
    if newm(p): return mixes2(win, p, S_, b)[:2]
    m = p.get('mx') or 'off'; own = p.get('mw') or {}; HD = hdn(p); HM = {t: z for t, z in (HD.get('mx') or {}).items() if z}
    if m == 'off' and not own and not HM or not S_: return [None] * len(S_), {}
    q = json.dumps([m, own, S_, b, tkv(p), int(p.get('tc') or 0), int(p.get('sd') or 0), p['main'], p.get('mr') or {}, p.get('fx') or {}, p.get('rg') or {}, p.get('cx') or {}, HD.get('R'), HD.get('mx'), [[k, round(off(p, k), 3), round(spd(p, k), 5), len(look(win, k).get('P') or [])] for k in show(p)]]); c = S(win).setdefault('mxc', {})
    if (c.get(p['id']) or ('',))[0] != q:
        C = CP(win); A = clips(win, p, show(p)); M_ = C.mixes(S_, b, A, m, own, p['main'], int(p.get('sd') or 0)); W = {}; OK_ = set(show(p))
        for s, z in zip(S_, M_):                                                 # V1.6.51 你自己換過的格子
            x_ = (p.get('cx') or {}).get(f'{s[0]:.1f}')
            if z and x_ and len(x_) == len(z) and set(x_) <= OK_:
                for c_, k_ in zip(z, x_): c_[0] = k_
        for i_, s in enumerate(S_):                                              # 鎖住的：每一格照舊
            z = fat(HD, s[0]) if inr(HD.get('R'), s[0]) else None; t_ = f'{z[0]:.2f}' if z else ''
            if z and t_ in (HD.get('mx') or {}) and z[1] == s[1]: z = HD['mx'][t_]; M_[i_] = [list(c_) for c_ in z] if z and {c_[0] for c_ in z} <= OK_ else None
        for z in M_:
            for k, x, y, w, h in (c_[:5] for c_ in z or []): W.setdefault((w, h), set()).add(k)
        TP = C.cell_tracks(clips(win, p, show(p), 1), p['main'], W, tkv(p), int(p.get('tc') or 0))
        if len(c) > 20: c.clear()
        c[p['id']] = (q, M_, TP)
    return c[p['id']][1:]


def kit(win, p):
    """V1.6.40 動態歌詞：每一個字放哪裡、怎麼動（頁面預覽和輸出吃同一份）. 原本那三種字幕不走這裡 → None."""
    st = int(p.get('sub') or 0); KN = M(win, 'kinetic')
    if dance(p) or st < 4 or st >= len(KN.STY): return None
    A = clips(win, p, show(p)); f = CP(win).home(A, p['main'], int(p.get('tc') or 0)) if A else (.4, .36); L = lyric(win, p); am = max(0, min(100, int(p['kam'] if p.get('kam') is not None else 100))) / 100; kc = int(p.get('kc') if p.get('kc') is not None else 1); q = json.dumps([st, p.get('sc'), p.get('sz'), p.get('sy'), f, L, am, kc], ensure_ascii=False); c = S(win).setdefault('kit', {})
    if (c.get(p['id']) or ('',))[0] != q:
        if len(c) > 20: c.clear()
        c[p['id']] = (q, KN.lay(L, st, int(p.get('sc') or 0), float(p.get('sz') or 100) / 100, float(p['sy']) / 100 if p.get('sy') else None, f, amt=am, key=kc))
    return {'L': c[p['id']][1], 'f': KN.FONT[int(p.get('sf') or 0) % len(KN.FONT)][1], 'n': st, 'm': am}


def trs(win, p, S_, b):
    O = CP(win).trans(S_, b, trk(p), float(p.get('td') or .6), p.get('tx') or {}, int(p.get('sd') or 0)); H = hdn(p)
    ks = {f'{z[0]:.2f}' for z in H.get('S') or []}; T = H.get('tr') or {}      # 補的那一刀（同一格切成兩半）不要有過場
    if S_ and newm(p):                                                           # V1.6.61 只換幾格的那一刀：直接換，留著的那幾格不要跟著過場
        MX, _t = mixes(win, p, S_, b); X_ = p.get('tx') or {}; sm = lambda i: bool({tuple(c[:5]) for c in MX[i - 1]} & {tuple(c[:5]) for c in MX[i]}) if MX[i - 1] and MX[i] else not MX[i - 1] and not MX[i] and S_[i - 1][1] == S_[i][1]; O = [['cut', 0] if i and o and f'{S_[i][0]:.1f}' not in X_ and sm(i) else o for i, o in enumerate(O)]
    return [list(T[f'{s[0]:.2f}']) if i and inr(H.get('R'), s[0]) and f'{s[0]:.2f}' in T else ['cut', 0] if i and inr(H.get('R'), s[0]) and f'{s[0]:.2f}' not in ks and S_[i - 1][1] == s[1] else o for i, (s, o) in enumerate(zip(S_, O))]


def grid(win, p):
    """幾格一起：({哪一段: 切哪一塊}, [(哪一段, x, y, 寬, 高)])."""
    K = show(p)[:12]; C = CP(win)                                                # 一起放最多 12 格，再多看不清楚
    if not K: return {}, []
    v = int(p.get('gl') or 0); g = C.grid(clips(win, p, K), p['main'], v); return {k: fx(p, k, c) for k, c in g.items()}, [(k, *z) for k, z in zip(K, C.cells(len(K), v))]


def tone(win, p): return CP(win).tone({k: look(win, k) for k in usable(p)}, p['main']) if p.get('tn') else {}


def gain(p, k, st):
    """好幾段錄的大小聲不一樣：調到跟主唱差不多（最多差 9 dB）."""
    f = (lambda q: xg(p, 'sv', q).get('lv')) if st else (lambda q: (p['px'].get(q) or {}).get('lv')); a, b = f(p['main']), f(k); return round(max(-9.0, min(9.0, float(a) - float(b))), 1) if k != p['main'] and a is not None and b is not None else 0.0


# ---------------- 每一支什麼時候出場、多大聲（V1.6.51）----------------
# 使用者 12/29 00:25：「後半段讓他來唱、前面不要有他、畫面也多一點」「每一支的和聲都可以讓我調那個音軌…中間在聊天，我可以拉那個曲線往下拉，之後再往上拉，過渡的平滑化，淡入淡出」
def shaped(p): return bool(not dance(p) and (p.get('rg') or p.get('cv') or p.get('ld') or (p.get('hd') or {}).get('L') and p['hd'].get('ev')))


def cvat(L, t):
    """音量曲線在第 t 秒是幾倍（兩點中間平滑過去）."""
    if not L: return 1.0
    if t <= L[0][0]: return L[0][1]
    for (a, x), (b, y) in zip(L, L[1:]):
        if t <= b: u = (t - a) / max(1e-6, b - a); u = u * u * (3 - 2 * u); return x + (y - x) * u
    return L[-1][1]


def trap(g, t, f=.5):
    """出場區間：頭尾各用 f 秒淡進來、淡出去."""
    if not g: return 1.0
    return max(0.0, min(1.0, (t - g[0]) / f + .5, (g[1] - t) / f + .5))


def env(win, p, S_=None, force=0):
    """每一支從頭到尾多大聲 → {哪一支: [[第幾秒, 幾倍], …]}（中間照直線）；沒用到這些功能 → {}（照以前的）. 頁面預覽和輸出吃同一份."""
    if not (shaped(p) or force): return {}
    a, b = span(p); K = show(p); RG = p.get('rg') or {}; CV = p.get('cv') or {}; LD = [k for k in p.get('ld') or [] if k in K]; du = int(p['du'] if p.get('du') is not None else 0) / 100; f = follow(p); S_ = (segs(win, p) if S_ is None else S_) if f else []; O = {}
    T = {round(a + i * .1, 3) for i in range(int((b - a) * 10) + 1)} | {round(b, 3)} | {round(s[0] + q, 3) for s in S_[1:] for q in (-.04, .04)}; T = sorted(t for t in T if a <= t <= b); at = [0.0] * len(T); i = 0; W = []
    for t in T:
        while i + 1 < len(S_) and S_[i + 1][0] <= t: i += 1
        W.append(S_[i][1] if S_ else None)
    w = {k: [trap(RG.get(k), t) for t in T] for k in LD}
    for k in K:
        v0 = int(p['vol'].get(k) or 0) / 100; on, of = [x / 100 for x in lead(p, k)] if f else (v0, v0); L = []; ld = k in LD; cv = CV.get(k)
        for n, t in enumerate(T):
            v = on if W[n] == k else of
            if ld: v = max(1.0, v0)
            else: v *= 1 - (1 - du) * max([w[q][n] for q in LD] or [0.0])        # 有人在當主唱：其他人停下來，或小聲當和聲
            L.append(max(0.0, v * trap(RG.get(k), t) * (cvat(cv, t) if cv else 1.0)))
        P_ = [[T[0], round(L[0], 3)]]; j = 0                                      # 在一條直線上的點拿掉
        while j < len(T) - 1:
            m = j + 1
            while m + 1 < len(T) and m - j < 60 and all(abs(L[j] + (L[m + 1] - L[j]) * (T[q] - T[j]) / (T[m + 1] - T[j]) - L[q]) < .012 for q in range(j + 1, m + 1)): m += 1
            P_.append([T[m], round(L[m], 3)]); j = m
        O[k] = P_
    H = hdn(p); LK = [(max(a, x), min(b, y)) for x, y in H.get('L') or [] if min(b, y) - max(a, x) > .3]
    if H.get('ev') and LK:                                                       # 鎖住的：照那時候的；跟沒鎖的中間用 0.4 秒接起來
        for k, v in O.items():
            e = H['ev'].get(k) or [[a, 0.0]]; Z = []; t = a; f0 = 0
            for x, y in LK + [(b, b)]:
                u, w = t + (.4 if f0 else 0), x - (.4 if x < b else 0)
                if w - u > .1: Z += [[round(u, 3), round(lin(v, u), 3)]] + [z for z in v if u < z[0] < w] + [[round(w, 3), round(lin(v, w), 3)]]
                if y > x: Z += [[round(x, 3), round(lin(e, x), 3)]] + [z for z in e if x < z[0] < y] + [[round(y, 3), round(lin(e, y), 3)]]
                t = y; f0 = 1
            O[k] = Z
    return O


def snap(win, p, t):
    """對到最近的一句歌詞開頭（差 3 秒內）；沒有就對到最近的拍子."""
    L = [z[3][0] - .15 for z in lyric(win, p)] if not dance(p) else []; n = min(L, key=lambda x: abs(x - t), default=None)
    if n is not None and abs(n - t) <= 3: return round(n, 2)
    n = min(p.get('bt') or [], key=lambda x: abs(x - t), default=None); return round(n if n is not None and abs(n - t) < .6 else t, 2)


def prune(p, w):
    """沒鎖的那些，不要再照舊（過場或排法整支換了）."""
    h = hdn(p)
    if h: h[w] = {t: z for t, z in (h.get(w) or {}).items() if inr(h.get('L'), float(t))}


# ---------------- 造型版面、錯開換場、禮物、星號、一定要用（V1.6.61）----------------
# 使用者 12/30：「不一定每次都大家一起換，保留兩支、換另外兩支，下兩支歌詞唱到一半再換」「九十九塊以上的禮物抓出來秀，那一部留久一點，特別好的直接單獨秀」
# 「不要再增加 AI 的算力」「我按星星，那幾支的分量就多一點」「這一段一定要用」「類似導播台，永遠顯示十二個主播的畫面，點五個，這個片段就用那五個」
# cy＝{第幾秒: [版面代號, [放誰，主角在前]]}：定案的. 按 🎲、換設定才會重排；別的動作只改你點的那一格.
STAR = 2.2                                                                       # ⭐ 的份量是別支的幾倍
PINS = ('dice', 'no', 'set', 'rg', 'retro', 'style', 'load', 'fix')
def op_(d): return str(d.get('op') or '')
def extra(p): return bool(p.get('stg') or p.get('gf') or p.get('gd') or p.get('fv'))
def newm(p): return bool(p['lay'] == 'cut' and (p.get('cy') or (p.get('mx') or 'off') != 'off' and ((p.get('ls') or 'old') != 'old' or extra(p) or hdn(p).get('cy'))))


def layc(win):
    """哪些版面你喜歡（fav）、不要再出現（hid）：每一支影片共用."""
    c = S(win)
    if 'layc' not in c: z = _jl(root(win) / 'lay.json', None) or {}; c['layc'] = {'fav': [int(v) for v in z.get('fav') or []], 'hid': [int(v) for v in z.get('hid') or []]}
    return c['layc']


def ft(win, k):
    """以前算好的：每 5 秒唱歌／講話、嘴巴張多開、禮物在第幾秒、人聲大小. 還沒整理 → None."""
    c = S(win).setdefault('ft', {})
    if k not in c:
        z = _jl(root(win) / 'ft' / f'{k}.json', None)
        if z is None: return None
        if len(c) > 80: c.clear()
        v = _jl(root(win) / 'ft' / f'{k}.v.json', None); c[k] = dict(z, ve=v if isinstance(v, list) else [])
    return c[k]


def ftr(win, p): return sum(1 for k in usable(p) if ft(win, k) is not None) * 1000 + sum(1 for k in usable(p) if (ft(win, k) or {}).get('ve'))


def ftgo(win, p):
    """在背景把這幾段的整理出來（只讀資料庫和 AI 以前的結果，不動影片、不用顯示卡）."""
    s = S(win); T = s.setdefault('ftt', {}); K = [k for k in p['K'] if ready(p, k) and time.time() > T.get(k, 0) and ft(win, k) is None]
    if not K or s.get('fth') and s['fth'].is_alive(): return
    J = [(k, int(p['T'][k]['sid']), p['T'][k].get('t'), float(p['px'][k].get('pre') or 0), float(p['px'][k]['d'])) for k in K]
    def run():
        for k, sid, t, pre, du in J:
            T[k] = time.time() + 600                                             # 沒整理成：十分鐘後再試
            try: _js(root(win) / 'ft' / f'{k}.json', ftone(win, k, sid, t, pre, du))
            except Exception as e: win._wd_log(f'✂ 剪輯：整理禮物、唱歌的時間沒成功 {type(e).__name__}')
            time.sleep(.3)
    s['fth'] = threading.Thread(target=run, name='TikLiveCutFt', daemon=True); s['fth'].start()


def ftone(win, k, sid, t, pre, du):
    if t is None: t = (win._jh_load('items', {}).get(k) or {}).get('t')
    if t is None: return {'v': 1, 'sg': [], 'mo': [], 'gf': []}
    a = float(t) - pre; b = a + du; R = win._web_db('SELECT live_sec, COALESCE(diamond_each,0), COALESCE(diamonds,0), COALESCE(count,1) FROM gifts WHERE session_id=? AND live_sec BETWEEN ? AND ? ORDER BY live_sec LIMIT 5000', (sid, a - 1, b)) or []; O = {'v': 1, 'sg': [], 'mo': [], 'gf': []}
    for z in R:
        if len(z) == 4 and z[0] is not None: e = int(z[1] or 0) or int(z[2] or 0) // max(1, int(z[3] or 1)); e >= 30 and O['gf'].append([round(float(z[0]) - a, 1), e])
    A = win._jh_ai_load(sid) if hasattr(win, '_jh_ai_load') else None
    if A and A.get('files'):
        V = M(win, 'vecs')
        try: RM = V.rmap(win._hist_ranges(sid) or [])
        except Exception: RM = {}
        for nm, F in A['files'].items():
            sg = (F.get('sg') or {}).get('p') or []
            if not sg: continue
            L = [(float(F['yt'].get('ra') or 0), float(F['yt'].get('ra') or 0) + float(F.get('dur') or 0), 0.0)] if F.get('yt') else RM.get(nm)
            if not L: continue
            for q in sg:
                x = V.at(L, q[0])
                if x is not None and a - 10.3 < x < b: O['sg'].append([round(x - a, 1)] + [round(float(v), 3) for v in q[1:4]])
            for q in F.get('mo') or []:
                x = V.at(L, q[0])
                if x is not None and a <= x <= b: O['mo'].append([round(x - a, 1), round(float(q[1]), 4)])
    O['sg'].sort(); O['mo'].sort(); return O


def gifts(win, p):
    """99 以上的禮物在歌的哪裡 → [[誰, 起, 迄, 多少金幣, 要不要單獨秀]]，大的先. 全部加起來最多佔半首."""
    g = int(p.get('gf') or 0)
    if not g: return []
    a, b = span(p); one = (p.get('mx') or 'off') == 'off'; big = int(p.get('gfb') or 0); O = []
    for k in show(p):
        o, r, (x0, x1) = off(p, k), spd(p, k), rng(p, k)
        for t0, t1, d in CL(win).gifts((ft(win, k) or {}).get('gf') or [], g):
            t0, t1 = max(a, x0, o + t0 / r), min(b, x1, o + t1 / r)
            if t1 - t0 >= 1.5: O.append([k, round(t0, 2), round(t1, 2), d, int(one or big and d >= big)])
    O.sort(key=lambda z: -z[3]); s = 0.0; R = []
    for z in O:
        if s + z[2] - z[1] <= .5 * (b - a): R.append(z); s += z[2] - z[1]
    return R


def sco(win, p, A):
    """(誰, 起, 迄) → 這時候好不好看 0～1；收到禮物那幾秒一定好看."""
    C = {c.k: c for c in A}; Gf = gifts(win, p); c_ = {}; on = p.get('gd')
    def f(k, t0, t1):
        q = (k, round(t0, 2), round(t1, 2))
        if q not in c_: c_[q] = 1.0 if any(z[0] == k and min(t1, z[2]) - max(t0, z[1]) > .5 for z in Gf) else CL(win).score(C[k], ft(win, k), t0, t1, off(p, k)) if on else 1.0
        return c_[q]
    return f


def polish(win, p, A, a, b, r, KR, hv0, use):
    """排好以後再修：沒在唱的換掉、一定要用的和大禮物放進去、太長的一句唱到一半再換一批. KR＝照舊不動的範圍."""
    C = CP(win); L = CL(win); M_ = {c.k: c for c in A}; S_ = [(s[0], s[1]) for s in r['S']]; kp = lambda t0, t1: any(min(t1, y) - max(t0, x) > .05 for x, y in KR); cov = lambda k, t0, t1: k in M_ and M_[k].a <= t0 + .05 and M_[k].b >= t1 - .05; end = lambda i: S_[i + 1][0] if i + 1 < len(S_) else b; f = sco(win, p, A); U = {}; WT_ = {k: STAR if k in (p.get('sr') or []) else 1.0 for k in M_}
    for i, s in enumerate(S_): U[s[1]] = U.get(s[1], 0) + end(i) - s[0]
    if p.get('gd') and p['cut'][:5] != 'round':
        for i, (t, k) in enumerate(S_):
            e = end(i)
            if kp(t, e) or f(k, t, e) >= .4: continue
            nb = {S_[i - 1][1] if i else None, S_[i + 1][1] if i + 1 < len(S_) else None}; Q = [(U.get(q, 0) / WT_[q] / 6 + 1.5 * (1 - f(q, t, e)), q) for q in M_ if q != k and q not in nb and cov(q, t, e) and f(q, t, e) >= .55]
            if Q: q = min(Q)[1]; S_[i] = (t, q); U[q] = U.get(q, 0) + e - t; U[k] -= e - t
    IT = [(z[0], z[1], z[2]) for z in p.get('fv') or [] if z[0] in M_] + [(z[0], z[1], z[2]) for z in gifts(win, p) if z[4]]; IT = [z for z in IT if not kp(z[1], z[2])]
    if IT: ot = sorted(M_, key=lambda k: U.get(k, 0) / WT_[k]); S_ = L.force(S_, b, IT, cov, ot, [x for z in KR for x in z] + hv0)
    hv = list(hv0)
    if p.get('stg') and (p.get('mx') or 'off') != 'off' and p['cut'][:5] != 'round': S_, h2 = halves(win, p, S_, b, [z for z in KR] + [[z[1], z[2]] for z in gifts(win, p) if z[4]]); hv += h2
    T0, _u = C.frame(A, p['main'], room=1, use=use); un = lambda t, i, j: C.unlike(M_[i].at(t), M_[j].at(t), M_[i].z, M_[j].z); return dict(r, S=C.place(M_, S_, T0, b, un)), sorted(hv)


def halves(win, p, S_, b, NO):
    """一句唱到一半再換另外幾支：在那一句中間的一個字（沒有歌詞就拍子）多切一刀，主角不變."""
    W = sorted(t for z in lyric(win, p) for t in z[3]); B = p.get('bt') or []; O = []; hv = []
    for i, (t, k) in enumerate(S_):
        O.append((t, k)); e = S_[i + 1][0] if i + 1 < len(S_) else b; d = e - t
        if d < 2.2 or any(min(e, y) - max(t, x) > .05 for x, y in NO): continue
        m = t + d / 2; Q = [x - .04 for x in W if abs(x - m) < .17 * d] or [x for x in B if abs(x - m) < .17 * d]; h = round(min(Q, key=lambda x: abs(x - m)) if Q else m, 3); O.append((h, k)); hv.append(h)
    return O, hv


def mixes2(win, p, S_, b):
    """→ (每一格, 每一種格子切哪一塊, 每一段的 [代號, 放誰])."""
    HD = hdn(p); cy = p.get('cy') or {}; lc = layc(win); hv = (p.get('sq') or {}).get('hv') or []
    q = json.dumps(['n', cy, S_, b, hv, [p.get(z) for z in ('mx', 'ls', 'stg', 'gf', 'gfb', 'gd', 'lgp', 'fv', 'sr', 'sd', 'main', 'mr', 'rg')], tkv(p), int(p.get('tc') or 0), HD.get('R'), HD.get('cy'), [] if cy else lc, 0 if len(cy) >= len(S_) else ftr(win, p), [[k, round(off(p, k), 3), round(spd(p, k), 5), len(look(win, k).get('P') or [])] for k in show(p)]]); c = S(win).setdefault('mxc', {})
    if (c.get(p['id']) or ('',))[0] != q:
        C = CP(win); L = CL(win); K = show(p); A = clips(win, p, K, 1); own = {}; mo_ = p.get('mx') or 'off'
        for s in S_:
            z = cy.get(f'{s[0]:.1f}')
            if not z and HD.get('cy') and inr(HD.get('R'), s[0]): x = fat(HD, s[0]); z = HD['cy'].get(f'{x[0]:.2f}') if x and x[1] == s[1] else None
            if z and all(k in K for k in z[1]): own[f'{s[0]:.1f}'] = z
        G_ = gifts(win, p); F_ = [[z[0], z[1], z[2], 0] for z in p.get('fv') or []] + [[z[0], z[1], z[2], z[4]] for z in G_]; B_ = clips(win, p, K)
        D = L.mixes(C, S_, b, B_, p['main'], {'pat': C.MXD.get(mo_, C.MXD['off'])[2], 'st': p.get('ls') or 'old', 'stg': int(p.get('stg') or 0), 'seed': int(p.get('sd') or 0), 'own': own, 'wt': {k: STAR for k in p.get('sr') or []}, 'sc': sco(win, p, B_), 'pin': F_, 'hv': hv, 'fav': lc['fav'], 'hid': lc['hid']}); MX = [L.cells(C, v, K_, int(p.get('lgp') or 0)) for v, K_ in D]; TP = L.tracks(C, A, p['main'], MX, S_, b, tkv(p), int(p.get('tc') or 0))
        if len(c) > 20: c.clear()
        c[p['id']] = (q, MX, TP, D)
    return c[p['id']][1:]


def codes(win, p, S_, b):
    """現在每一段的 [代號, 放誰]（以前那種排法也換成代號）."""
    if newm(p): return [[v, list(K)] for v, K in mixes2(win, p, S_, b)[2]]
    MX, _t = mixes(win, p, S_, b); L = CL(win); O = []
    for s, z in zip(S_, MX): v = L.find(CP(win), z); O.append([v, L.order(v, z)] if v else [0, [s[1]]])
    return O


def pin(win, p):
    """定案：每一段是誰、用哪個版面，全部記下來."""
    plan(win, p); S_ = segs(win, p); b = span(p)[1]; Z = codes(win, p, S_, b); hv = p['sq'].get('hv') or []; N = []; O = {}
    for i, (s, z) in enumerate(zip(S_, Z)):                                      # 只有一支的，半句那一刀沒有用：拿掉（鎖住的不動）
        if i and not z[0] and not Z[i - 1][0] and s[1] == S_[i - 1][1] and any(abs(s[0] - t) < .02 for t in hv) and not held(p, s[0]): hv = [t for t in hv if abs(s[0] - t) >= .02]; continue
        N.append(list(s)); O[f'{s[0]:.1f}'] = z
    p['cy'] = O; p.pop('cx', None); p['mw'] = {}; p['sq'] = dict(p['sq'], S=N, hv=hv, mn=1, sig=''); plan(win, p)


def back(win, p, MX):
    """每一段要墊什麼背景：0 不用、1 黑、2 白、3 主角那支放大模糊."""
    L = CL(win); v = int(p.get('lbg') or 0); return [(v or 3) if z and not L.full(z) else (2 if p.get('lgc') else 1) if z and p.get('lgp') and any(len(c) > 5 for c in z) else 0 for z in MX]


def extras(win, p, S_, MX):
    """頁面多要的：每一段的代號、背景、禮物在哪裡、每一支這時候好不好看."""
    b = span(p)[1]; f = sco(win, dict(p, gd=1), clips(win, p, show(p), 1)); E = lambda i: S_[i + 1][0] if i + 1 < len(S_) else b
    return {'nw': int(newm(p)), 'cd': codes(win, p, S_, b), 'mb': back(win, p, MX), 'gi': gifts(win, p), 'hv': (p.get('sq') or {}).get('hv') or [], 'gs': {k: [round(100 * f(k, s[0], E(i))) for i, s in enumerate(S_)] for k in show(p)} if len(S_) <= 90 else {}}


def recon(win, p, q, L, i, op):
    """換人、切一刀、拿掉、移一拍以後：每一段的「放誰」跟著對好 → 新的 S."""
    cy = p.get('cy') or {}; old = [s[0] for s in q['S']]; O = {}; m = []; hv = q.get('hv') or []
    for n, s in enumerate(L):
        z = cy.get(f'{s[0]:.1f}') or (cy.get(f'{old[i]:.1f}') if op == 'mv' and n == i else None); z = [z[0], list(z[1])] if z else [0, [s[1]]]
        if not z[0]: z[1] = [s[1]]
        elif z[1][0] != s[1]:
            if s[1] in z[1]: j = z[1].index(s[1]); z[1][j] = z[1][0]
            z[1][0] = s[1]
        if m and m[-1][1] == s[1] and not z[0] and not O[f'{m[-1][0]:.1f}'][0]: continue
        m.append(s); O[f'{s[0]:.1f}'] = z
    p['cy'] = O
    if op == 'mv' and any(abs(t - old[i]) < .02 for t in hv): q['hv'] = [L[i][0] if abs(t - old[i]) < .02 else t for t in hv]
    return m


def layop(win, p, op, d, k):
    """V1.6.61 的按鈕；不是這裡的 → None."""
    no = lambda m: {'ok': False, 'message': m}; ok = lambda m: {'ok': True, 'message': m}; L = CL(win); C = CP(win)
    if op == 'star':
        if k not in p['K']: return no('沒有這一段')
        if p['lay'] == 'cut' and newm(p) and not p.get('cy') and len(show(p)) > 1: pin(win, p)
        X = p.setdefault('sr', []); k in X and X.remove(k); d.get('on') and X.append(k); return ok('⭐ 標好了，按 🎲 重排就會多出現' if d.get('on') else '拿掉星星了')
    if op in ('lfav', 'lhid'):
        y = int(d.get('y') or 0); X = layc(win); w = op[1:]
        if not L.get(y): return no('沒有這個版面')
        for q in ('fav', 'hid'): y in X[q] and X[q].remove(y)
        if d.get('on'): X[w].append(y)
        _js(root(win) / 'lay.json', X); return ok({'fav': f'❤ V{y:03d} 記住了，會多用它', 'hid': f'V{y:03d} 以後不會自動出現'}[w] if d.get('on') else f'V{y:03d} 照平常的')
    if op == 'style':                                                            # 一鍵造型
        if len(show(p)) < 2: return no('至少要有兩段對好')
        p.update(lay='cut', ls='all', stg=1, gd=0 if dance(p) else 1, gf=0 if dance(p) else int(p.get('gf') or 99), gfb=int(p.get('gfb') or 500), lgp=int(p.get('lgp') or 8), mw={}); p['mx'] = p.get('mx') if (p.get('mx') or 'off') != 'off' else 'many'
        if p['cut'][:5] == 'round': p['cut'] = 'beat8' if dance(p) else 'lineh'
        if int(p.get('sub') or 0) > 3 and p.get('kam') is None: p['kam'] = 50
        replan(p); return ok('🎨 排好了，不喜歡按 🎲 換一種')
    if op == 'set' and any(z in d for z in ('ls', 'stg', 'gf', 'gfb', 'gd')):
        if 'ls' in d:
            v = str(d['ls']); S__ = [z for z in v.split(',') if z in L.FAN]; p['ls'] = v if v in ('old', 'all', 'fav') else ','.join(S__) or 'all'; p.pop('cy', None); prune(p, 'cy'); p['mw'] = {}
            if (p.get('mx') or 'off') == 'off' and p['ls'] != 'old': p['mx'] = 'all'; replan(p)
            if (p.get('mx') or 'off') != 'off' and newm(p) and not extra(p): (p.get('sq') or {}).get('S') and p['sq'].update(mn=1, sig='')
        O = {z: p.get(z) for z in ('stg', 'gf', 'gfb', 'gd')}
        for z, hi in (('stg', 2), ('gf', 99999), ('gfb', 99999), ('gd', 1)):
            if d.get(z) is not None: p[z] = max(0, min(hi, int(d[z])))
        if any(int(O[z] or 0) != int(p.get(z) or 0) for z in O): replan(p)
        return None
    if op not in ('segk', 'fav', 'whole') and not (op == 'cell' and newm(p)): return None
    if p['lay'] != 'cut' or len(show(p)) < 2: return no('要先按「瞬間換裝」')
    K0 = show(p)
    if op == 'whole':                                                            # 整首都用這一個版面，不切
        z = L.get(d.get('y')); a, b = span(p); A = {c.k: c for c in clips(win, p, K0)}; Q = [q for q in ([p['main']] + (p.get('sr') or []) + K0) if q in A and A[q].b - A[q].a > .5 * (b - a)]; Q = list(dict.fromkeys(Q))
        if not z: return no('沒有這個版面')
        if len(Q) < z['n']: return no(f"這個版面要 {z['n']} 支，現在只有 {len(Q)} 支夠長")
        p.pop('hd', None); p.pop('sx', None); p.update(sq={'S': [[a, Q[0], [0, 0, 1, 1], 100]], 'use': K0, 'mn': 1, 'sig': '', 'hv': []}, cy={f'{a:.1f}': [z['v'], Q[:z['n']]]}, mw={}); p.pop('cx', None); plan(win, p); return ok(f"整首都用 V{z['v']:03d}")
    t = float(d.get('t') or 0); q = plan(win, p); S_ = q.get('S') or []; b = span(p)[1]
    if not S_: return no('還沒排好')
    i = max([n for n, s in enumerate(S_) if s[0] <= t + .06] or [0]); t0 = S_[i][0]; t1 = S_[i + 1][0] if i + 1 < len(S_) else b; key = f'{t0:.1f}'; A = {c.k: c for c in clips(win, p, K0, 1)}; cov = lambda x: x in A and A[x].a <= t0 + .15 and A[x].b >= t1 - .15
    if op == 'fav':
        if k not in K0: return no('沒有這一段')
        X = p.setdefault('fv', []); h = [z for z in X if z[0] == k and min(z[2], t1) - max(z[1], t0) > .5 * min(z[2] - z[1], t1 - t0)]
        if not d.get('on', 1) or h and d.get('on') is None:
            for z in h: X.remove(z)
            X or p.pop('fv', None); newm(p) and not p.get('cy') and pin(win, p); return ok('不一定要用了')
        if not cov(k): return no('這時候她沒有畫面')
    if held(p, t0): return no('這裡鎖住了，要改先解開')
    if not p.get('cy'): pin(win, p); S_ = p['sq']['S']; i = max([n for n, s in enumerate(S_) if s[0] <= t + .06] or [0]); key = f'{S_[i][0]:.1f}'
    v, K = p['cy'].get(key) or [0, [S_[i][1]]]; K = list(K)
    if op == 'fav':
        h or p['fv'].append([k, round(t0, 2), round(t1, 2)])
        if k not in K: K = [k] + K[1:]
        elif not v: pass
    elif op == 'cell':
        G_ = L.cells(C, v, K, 0); j = int(d.get('i') or 0)
        if k not in K0: return no('這一段不能用')
        if not G_ or not 0 <= j < len(G_): return no('沒有這一格了')
        x = K.index(G_[j][0])
        if k in K: y = K.index(k); K[x], K[y] = K[y], K[x]
        else: K[x] = k
    else:
        y = d.get('y'); z = None
        if isinstance(d.get('K'), list):
            K = [x for x in dict.fromkeys(str(x) for x in d['K']) if cov(x)][:12]
            if not K: return no('至少要選一支這時候有畫面的')
        if y is not None and str(y)[:1] == 'c' and re.fullmatch(r'c\d+\.\d+', str(y)): n = int(str(y)[1:].split('.')[0]); z = str(y)
        elif y: z = L.get(y); n = z['n'] if z else 0; z = z and z['v']
        else: n = int(d.get('n') or 0) or len(K)
        if y and not z: return no('沒有這個版面')
        n = max(1, min(12, n))
        if len(K) > n: K = K[:n]
        if len(K) < n:                                                           # 不夠：從別支補（這時候好看的、出現比較少的先）
            f = sco(win, dict(p, gd=1), list(A.values())); U = {}
            for x in p['cy'].values():
                for q_ in x[1]: U[q_] = U.get(q_, 0) + 1
            K += sorted((x for x in A if x not in K and cov(x)), key=lambda x: (f(x, t0, t1) < .4, U.get(x, 0) / (STAR if x in (p.get('sr') or []) else 1), K0.index(x)))[:n - len(K)]
        if len(K) < n: return no(f'這個版面要 {n} 支，這時候有畫面的只有 {len(K)} 支')
        lc = layc(win); nv = (L.get(v) or {}).get('n') if str(v)[:1] != 'c' else int(str(v)[1:].split('.')[0]); v = 0 if n < 2 else z or (v if v and nv == n else L.choose(C, n, p.get('ls') or 'all', f"{p.get('sd') or 0}:{key}:{n}", (), lc['fav'], lc['hid']))
        if d.get('n') == 0 and not y and 'K' not in d: return no('不認得')
    p['cy'][key] = [v, K]; S2 = [list(s) for s in S_]
    if S2[i][1] != K[0]: S2[i][1] = K[0]
    p['sq'] = dict(p['sq'], S=S2, mn=1, sig=''); plan(win, p); return ok('❤ 記住了，重排也一定會有這一段' if op == 'fav' else '換好了' if op == 'cell' else f'這一段放 {len(K)} 支')


def unp(p): (p.get('sq') or {}).pop('mn', None); (p.get('sq') or {}).pop('sig', None); p.pop('cx', None); p.pop('cy', None); p.pop('fixd', None)


def replan(p):
    if hdn(p): p['hd']['R'] = [list(z) for z in p['hd']['L']]                    # 換切法、換出場：只有鎖住的照舊
    (p.get('sq') or {}).pop('mn', None); (p.get('sq') or {}).pop('sig', None); p.pop('cx', None); p.pop('cy', None); p.pop('fixd', None)


def freeze(win, p):
    """定案：現在每一刀、每一格是誰，都記下來，之後只改你點的那一格."""
    if newm(p): pin(win, p); p['fixd'] = 1; return {}
    q = plan(win, p); S_ = segs(win, p); MX, _t = mixes(win, p, S_, span(p)[1]); X = {f'{s[0]:.1f}': [c[0] for c in z] for s, z in zip(S_, MX) if z}; p['sq'] = dict(q, mn=1, sig=''); p['cx'] = X; p['fixd'] = 1; plan(win, p); return X


def follow(p): return bool(p.get('vf') and p['lay'] == 'cut' and not dance(p))      # V1.6.30 畫面換到誰，就換誰唱（一人一句）


def lead(p, k):
    """換誰唱的時候：(在畫面上多大聲, 不在畫面上多大聲)，原本的音量＝100. 沒在畫面上的照你拉的當和聲（預設沒聲音）；主唱跟大家一樣."""
    v = int(p['vol'].get(k) or 0); h = max([int(p['vol'].get(q) or 0) for q in show(p) if q != p['main']] or [0]); return max(100, v), h if k == p['main'] else v


def stem(p): return bool(not dance(p) and p.get('sep') and usable(p) and all(xg(p, 'sv', k).get('ok') for k in usable(p) if int(p['vol'].get(k) or 0) > 0 or k == p['main'] or k in (p.get('ld') or []) or follow(p) and k in show(p)))


# ---------------- 頁面 ----------------
def info(win, pid):
    if win._hlp_role(): return {'ok': True, 'helper': 1}
    p = P(win, pid)
    if not p: return {'ok': False, 'message': '沒有這個專案了'}
    ftgo(win, p); admit(win, p); p['sn'] = time.time()                                                        # 這一天打開過的才把臉看細（以前做完的不用全部重看）
    s = SL(win).L(win); now = time.time(); s['seen'] = now; on = now - float(s.get('agt') or 0) < 25 or bool(SL(win).lab_on(win)); al = p.get('al') or {}; aj = p.get('aj') or {}; run = []; sq = p.get('sq') or {}
    for k in p['K']:
        if (p['px'].get(k) or {}).get('old'): p['px'][k] = {}                     # 小檔以前清掉了：打開才重做
    for nm, c in SL(win).lab_runs(win):
        j = (c or {}).get('job') or {}
        if j.get('kind') in KINDS and j.get('pid') == p['id']: run.append({'pc': nm, 'k': j['kind'], 'c': j.get('k') or j.get('rv') or '', 'f': round(100 * float(c.get('f') or 0)), 'msg': str(c.get('msg') or '')})
    L = []; st3 = lambda w, k: 1 if xg(p, w, k).get('ok') else -1 if any(xg(p, w, k).get(q) for q in ('no', 'dead', 'na')) else 0
    for k in p['K']:
        z = p['T'][k]; x = p['px'].get(k) or {}; a = al.get(k); o = None if not a or not a['q'] and k not in aj else round(off(p, k), 4); r = rng(p, k) if o is not None and ready(p, k) else (0, 0)
        L.append({q: z.get(q) for q in ('sid', 'lb', 'w', 'd', 'yt', 'th')} | {'k': k, 'rd': int(ready(p, k)), 'len': x.get('d') or 0, 'r': spd(p, k), 'mo': {q: v for q, v in mo(p, k).items() if q != 'sg'} or None, 'err': x.get('err') or '', 'dead': int(bool(x.get('dead'))), 'o': o, 'q': a['q'] if a else -1, 'key': a['key'] if a else 0, 'how': a['how'] if a else '', 'dr': a['dr'] if a else 0, 'aj': float(aj.get(k) or 0), 'vol': int(p['vol'].get(k) or 0), 'ref': int(k == p.get('ref')), 'lk': st3('lk', k), 'sv': st3('sv', k), 'far': int(k in (sq.get('far') or [])), 'use': int(k in (p.get('use') or [])), 'no': int(k in (p.get('no') or [])), 'fx': (p.get('fx') or {}).get(k) or [0, 0, 1], 'mr': int(bool((p.get('mr') or {}).get(k))), 'a': round(r[0], 3), 'b': round(r[1], 3), 'rg': (p.get('rg') or {}).get(k), 'ad': (p.get('ad') or {}).get(k), 'ld': int(k in (p.get('ld') or [])), 'cv': (p.get('cv') or {}).get(k)})
    big = _left(p) or _al_need(p) or any(r['st'] in ('wait', 'run') for r in p['R']); ex = any(_extra(p, w, now) for w in ('lk', 'ly', 'sv')); h = hold(win)
    why = '' if run or not (big or ex) or p.get('off') else h if h else '3060 的工人還沒連上（3060 要開著、TikLive 小幫手要開著），連上就自己開始' if not on else SL(win).lab_wait(win) if big else ''
    a, b_ = span(p); a2, b2 = span(p, 'all'); ly = xg(p, 'ly', p.get('lyk') or p['main']); H = [(r['z'] / 1e6, float(r['sec']), max(1.0, r['spec']['t1'] - r['spec']['t0'])) for q in _live(win) for r in q.get('R') or [] if r['st'] == 'ok' and r.get('z') and r.get('sec')][:20]; tl = sum(h[2] for h in H); E = [sum(h[0] for h in H) / tl, sum(h[1] for h in H) / tl] if H else [1.1, 1.0]
    return {'ok': True, 'id': p['id'], 'kd': p.get('kd') or 'sing', 'g': p.get('g') or 0, 'nm': (getattr(win, 'streamer_names', {}) or {}).get(p['u'], p['u']), 'u': p['u'], 'sk': p.get('sk') or '', 'song': p['song'], 'art': p['art'], 'L': L, 'main': p['main'], 'lay': p['lay'], 'cut': p['cut'], 'bpm': p.get('bpm') or 0, 'bt': p.get('bt') or [], 'sp': [a, b_], 'all': [a2, b2], 'cr': p.get('cr') or None, 'run': run, 'why': why, 'ex': int(ex), 'aerr': p.get('aerr') or '', 'st': stage(win, p), 'off': int(bool(p.get('off'))), 'nomo': int(bool(p.get('nomo'))), 'tk': round(100 * tkv(p)), 'tc': int(p.get('tc') or 0), 'tr': trk(p), 'td': float(p.get('td') or .6), 'tx': p.get('tx') or {}, 'trs': [list(t) for t in CP(win).TRS], 'mx': p.get('mx') or 'off', 'mw': p.get('mw') or {}, 'mxs': [m_[:2] for m_ in CP(win).MXS], 'sty': [z[0] for z in M(win, 'kinetic').STY], 'cols': M(win, 'kinetic').COL, 'fonts': [z[0] for z in M(win, 'kinetic').FONT], 'sc': int(p.get('sc') or 0), 'sz': int(p.get('sz') or 100), 'sy': int(p.get('sy') or 76), 'sf': int(p.get('sf') or 0), 'hm': p.get('hm'), 'dts': int(p.get('dts') or 0), 'dtx': int(p.get('dtx') if p.get('dtx') is not None else 50), 'dty': int(p.get('dty') if p.get('dty') is not None else 9), 'dtz': int(p.get('dtz') or 100), 'dtf': int(p.get('dtf') or 0), 'ls': p.get('ls') or 'old', 'stg': int(p.get('stg') or 0), 'gf': int(p.get('gf') or 0), 'gfb': int(p.get('gfb') or 0), 'gd': int(p.get('gd') or 0), 'lgp': int(p.get('lgp') or 0), 'lgc': int(p.get('lgc') or 0), 'lbg': int(p.get('lbg') or 0), 'sr': p.get('sr') or [], 'fv': p.get('fv') or [], 'kam': int(p['kam'] if p.get('kam') is not None else 100), 'kc': int(p.get('kc') if p.get('kc') is not None else 1), 'ftw': sum(1 for k in usable(p) if ft(win, k) is None), 'lf': layc(win), 'lkw': sum(1 for k in usable(p) if int(xg(p, 'lk', k).get('v') or 1) < (2 if dance(p) else 3) and not xg(p, 'lk', k).get('dead')) if tkv(p) else 0,
            'sep': int(p.get('sep') or 0), 'stem': int(stem(p)), 'bk': int(p.get('bk') if p.get('bk') is not None else 100), 'tn': int(p.get('tn') or 0), 'sub': int(p.get('sub') or 0), 'lys': 1 if ly.get('ok') and ly.get('n') else 2 if ly.get('ok') else -1 if ly.get('dead') else 0, 'lyo': float(p.get('lyo') or 0), 'dsc': desc(win, p), 'fl': int(p.get('fl') or 0), 'vf': int(p.get('vf') or 0), 'gl': int(p.get('gl') or 0), 'ord': int(p.get('ord') or 0), 'sd': int(p.get('sd') or 0), 'du': int(p.get('du') or 0), 'un': len(p.get('uh') or []), 'rn': len(p.get('rh') or []), 'ut': p.get('ut') or 0, 'sx': secs(p) if len(show(p)) > 1 else [], 'dr': [{q: z[q] for q in ('i', 'n', 't')} for z in p.get('dr') or []][::-1], 'fixd': int(bool(p.get('fixd'))), 'sv': [{'n': v.get('n') or 0, 'cut': v.get('cut'), 'lay': v.get('lay')} for v in p.get('sv') or []], 'am': [k for k, v in (p.get('am') or {}).items() if v != 'u' and (p.get('mr') or {}).get(k)], 'est': [round(E[0] * (b_ - a)), round(max(8, E[1] * (b_ - a)))],
            'R': [{q: r.get(q) for q in ('v', 'st', 'err', 'z', 'sec', 't')} | {'lay': r['spec']['lay'], 'd': round(r['spec']['t1'] - r['spec']['t0'])} for r in p['R'][::-1]]}


def view(win, pid):
    """現在的樣子：每一刀、每一格切哪一塊、膚色、歌詞、每一段多大聲（頁面預覽跟輸出用同一份，看到的就是輸出的）."""
    p = P(win, pid)
    if not p: return {'ok': False}
    if len(show(p)) < 2: return {'ok': True, 'S': [], 'g': {}, 'ce': [], 'tn': {}, 'ly': [], 'gn': {}, 'far': [], 'use': [], 'lk': [], 'sp': [0, 0], 'stem': 0, 'mn': 0}
    tp = tracks(win, p); g, ce = grid(win, p); st = stem(p); q = plan(win, p); S_ = segs(win, p, tp); MX, tps = mixes(win, p, S_, span(p)[1]) if p['lay'] == 'cut' else ([], {}); g = {k: tp[k]['P'] and CP(win).tat(tp[k], span(p)[0]) if p['lay'] == 'grid' and k in tp else c for k, c in g.items()}; X = extras(win, p, S_, MX) if p['lay'] == 'cut' else {}; return {'ok': True, **X, 'S': S_, 'tp': tp, 'mx': MX, 'tps': tps, 'ev': env(win, p, S_), 'dt': dates(win, p, S_, MX, span(p)[1]), 'kit': kit(win, p), 'ty': tyv(win, p), 'tr': trs(win, p, S_, span(p)[1]), 'mn': q.get('mn') or 0, 'use': q.get('use') or [], 'far': q.get('far') or [], 'lk': p.get('lk') or [], 'g': g, 'ce': ce, 'tn': tone(win, p), 'ly': lyric(win, p), 'nl': len(CP(win).ALT.get(min(12, len(show(p)))) or [0]), 'stem': int(st), 'gn': {k: gain(p, k, st) for k in usable(p)}, 'sp': list(span(p))}


def desc(win, p):
    """可以直接貼的說明：主播、歌名、哪幾天."""
    D = sorted({time.strftime('%Y/%m/%d', time.localtime(p['T'][k]['w'])) for k in show(p) if p['T'][k].get('w')}); nm = (getattr(win, 'streamer_names', {}) or {}).get(p['u'], p['u']); return f"{nm}｜{p['song']}" + (f"（{p['art']}）" if p.get('art') else '') + ('\n' + '、'.join(D) if D else '')


def done(win, u=''):
    """做好的成品（精彩那頁列出來）."""
    NM = getattr(win, 'streamer_names', {}) or {}; O = [{'id': p['id'], 'v': r['v'], 'u': p['u'], 'nm': NM.get(p['u'], p['u']), 'song': p['song'], 'kd': p.get('kd') or 'sing', 'lay': r['spec']['lay'], 'd': round(r['spec']['t1'] - r['spec']['t0']), 'z': r.get('z') or 0, 't': r.get('t') or 0, 'n': len(p['K']), 'th': (p['T'].get(p['main']) or {}).get('th') or ''} for p in (P(win, i) for i in list(ids(win))) if p and (not u or p['u'] == u) for r in p.get('R') or [] if r['st'] == 'ok']; O.sort(key=lambda x: -x['t']); return {'ok': True, 'L': O[:200]}


# ---------------- 上一步、下一步、草稿、前面鎖住（V1.6.53）----------------
# 使用者 12/29 01:43：「不管做什麼操作，按一下就是回上一個動作」「按超過，我可以再退回來」；01:48：「另存草稿…A 零一這個我喜歡，之後大修看看，不喜歡還可以回來 A 零一」；01:45：「固定住前面的，後面重新生成，一直往後推」
EDK = tuple(dict.fromkeys(SVK + ('sq', 'aj', 'am', 'nomo', 'lye', 'lyo', 'K', 'hd', 'sx', 'ad')))      # 你按得到的東西，全部在這些裡面
NOED = ('retry', 'name', 'out', 'cancel', 'go', 'stop', 'rdel', 'keep', 'unkeep', 'undo', 'redo', 'dsave', 'dname', 'ddel', 'addk')      # 不是在改排法的，不記


def snapd(p):
    q = {z: p.get(z) for z in EDK}; return json.loads(json.dumps(q))


def putd(p, q):
    """把記下來的放回去. 之後才多出來的片段不會不見."""
    for z, v in json.loads(json.dumps(q)).items():
        if z == 'K' and (not v or set(v) != set(p['K'])): continue
        if v is None: p.pop(z, None)
        else: p[z] = v
    for z, v in (('vol', {}), ('aj', {})): p.setdefault(z, v)
    for k in p['K']: p['vol'].setdefault(k, 0)
    if p.get('adk'): p['ad'] = {k: int((p.get('ad') or {}).get(k) or 0) for k in p['adk'] if k in p['K']}      # 那時候還沒加進來的：當成還沒放進來


# V1.6.55 使用者 12/29 03:06：「同一首歌，我再把其他影片匯入，匯入之後，不喜歡的那一支那個日期刪除」
def addk(win, p, K):
    """加同一首歌的其他影片：先在旁邊準備，剪好的不動."""
    z = dtakes(win, p['g']) if p.get('g') else takes(win, p['u'], p['sk'])
    if not z['ok']: return z
    A = {x['k']: x for x in z['L']}; K = [k for k in dict.fromkeys(str(k) for k in K or []) if k in A and k not in p['K']]
    if not K: return {'ok': False, 'message': '沒有可以加的'}
    if len(show(p)) + sum(1 for v in (p.get('ad') or {}).values() if not v) + len(K) > MAXK or len(p['K']) + len(K) > 32: return {'ok': False, 'message': f'一支最多放 {MAXK} 段，先刪掉幾天'}
    for k in K: p['K'].append(k); p['T'][k] = {q: A[k][q] for q in ('sid', 'lb', 'w', 'd', 'yt', 'dk', 't', 'o', 'th', 'so') if q in A[k]}; p['vol'][k] = 0; p.setdefault('ad', {})[k] = 0; p.setdefault('adk', []).append(k)
    p.update(atry=0, anx=0); p.pop('off', None); p['ut'] = round(time.time()); save(win, p); return {'ok': True, 'message': f'加了 {len(K)} 段，先在旁邊準備' + kick(win)}


def admit(win, p):
    """準備好的放進來：現在的排法先記住，一格都不動，按重排才會用到."""
    N = [k for k, v in (p.get('ad') or {}).items() if not v and k in usable(p) and k not in (p.get('no') or []) and any(xg(p, 'lk', k).get(q) for q in ('ok', 'no', 'dead', 'na'))]      # 臉也找好了才放進來
    if not N: return
    od = dict(p['ad'])
    if len(show(p)) >= 2: relock(win, p, [[q[0], q[2]] for q in secs(p)])
    for k in N: p['ad'][k] = 1
    harm(p)
    if (p.get('sq') or {}).get('sig'): p['sq']['sig'] = _sig(win, p)
    for z in (p.get('uh') or []) + (p.get('rh') or []): z['q'].setdefault('ad', dict(od))      # 退回更早以前：那時候還沒有它
    save(win, p)


def without(win, p, k):
    """不要這一支：只有它出現的那幾格重新排，其他照舊."""
    if p['lay'] != 'cut' or len(show(p)) < 2: return
    b = span(p)[1]; S_ = segs(win, p); MX, _t = mixes(win, p, S_, b); R = []
    for i, z in enumerate(S_):
        if z[1] == k or any(c[0] == k for c in MX[i] or []): continue
        e = S_[i + 1][0] if i + 1 < len(S_) else b + 1
        if R and abs(R[-1][1] - z[0]) < .01: R[-1][1] = e
        else: R.append([z[0], e])
    relock(win, p, [[q[0], q[2]] for q in secs(p)], R)


def note(p, q, d):
    """改之前的樣子記一筆（只記變的那幾樣）. 同一個拉桿連續拉，算一步."""
    now = snapd(p); f = {z: v for z, v in q.items() if now.get(z) != v}
    if not f: return
    U = p.setdefault('uh', []); g = [d.get('op'), str(d.get('k') or ''), sorted(z for z in d if z not in ('id', 'full', 'pw') and d[z] not in ({}, None))]; p['rh'] = []
    if d.get('op') in ('set', 'adj', 'fx', 'ly') and 'dtx' not in d and U and U[-1].get('g') == g and time.time() - U[-1]['t'] < 2.5:
        for z, v in f.items(): U[-1]['q'].setdefault(z, v)
        U[-1]['t'] = time.time(); return
    U.append({'t': time.time(), 'g': g, 'q': f}); del U[:-60]


def step(win, p, a, b):
    """a 拿一筆放回去，現在的樣子放進 b."""
    A_ = p.get(a) or []
    if not A_: return False
    z = A_.pop(); now = snapd(p); p.setdefault(b, []).append({'t': 0, 'g': z.get('g'), 'q': {k: now.get(k) for k in z['q']}}); putd(p, z['q']); p[a] = A_; return True


# V1.6.54 使用者 12/29 02:17：「可能是前面兩個沒好，後面都好…切五到八十趴是好的我鎖住，先隨機前面五趴，OK 了再去動八十趴後面…切成三段或八段，每一段去做隨機」
# sx＝[[這一段從第幾秒開始, 鎖住沒有]…]；hd＝{R 照舊不動的範圍, L 鎖住的範圍, S/mx/tr/ev 照舊的樣子}
def hdn(p):
    """鎖住的資料；V1.6.53 只有「前面好了」那種舊的寫法 → 換成新的."""
    h = p.get('hd')
    if not h: return {}
    if 't' in h:
        z = [[-1e9, h['t']]]; h['R'] = z; h['L'] = [] if h.pop('x', 0) else z
        if not p.get('sx'): p['sx'] = [[h['S'][0][0] if h.get('S') else 0.0, int(bool(h['L']))], [h['t'], 0]]
        h.pop('t')
    return h


def inr(R, t): return any(x - .05 <= t < y - .05 for x, y in R or [])
def held(p, t): return bool(p['lay'] == 'cut' and inr(hdn(p).get('L'), t))


def secs(p):
    """分段 → [[開始, 結束, 鎖住沒有]]."""
    hdn(p); a, b = span(p); X = [z for z in p.get('sx') or [] if a + .3 < z[0] < b - .3]; f = next((z[1] for z in (p.get('sx') or [])[::-1] if z[0] <= a + .3), 0); X = [[a, f]] + X; return [[z[0], X[i + 1][0] if i + 1 < len(X) else b, int(z[1])] for i, z in enumerate(X)]


def near(win, p, t):
    """吸到最近的那一刀；沒有就吸拍子."""
    C = [s_[0] for s_ in segs(win, p)[1:]] if p['lay'] == 'cut' else []; n = min(C, key=lambda x: abs(x - t), default=None)
    if n is not None and abs(n - t) < .8: return round(n, 3)
    n = min(p.get('bt') or [], key=lambda x: abs(x - t), default=None); return round(n if n is not None and abs(n - t) < .35 else t, 3)


def grab(win, p):
    """把現在整支的樣子記下來（畫面怎麼切、每一格放誰、過場、每一支多大聲）."""
    b = span(p)[1]; S_ = segs(win, p); MX, _t = mixes(win, p, S_, b); TR = trs(win, p, S_, b); k_ = [f'{s_[0]:.2f}' for s_ in S_]
    nm = newm(p); return json.loads(json.dumps({'S': [[s_[0], s_[1]] for s_ in S_], 'mx': {} if nm else dict(zip(k_, MX)), 'tr': {k: t for k, t in zip(k_, TR) if t}, 'hv': (p.get('sq') or {}).get('hv') or [], 'cy': {k: c for k, c in zip(k_, codes(win, p, S_, b))} if nm else {}, 'ev': {} if dance(p) else env(win, p, S_, 1)}))


def relock(win, p, X, R=None):
    """X＝新的分段. 鎖住的照現在的樣子；R＝這次重排的時候哪裡照舊（沒給＝整支都先不變）."""
    F = grab(win, p); a, b = span(p); p['sx'] = [[round(x[0], 3), int(x[1])] for x in X]; Q = secs(p); L = []
    for u, v, z in Q:
        if z and L and L[-1][1] == u: L[-1][1] = v
        elif z: L.append([u, v])
    F['L'] = L; F['R'] = [[a, b + 1]] if R is None else R
    if not L: F['ev'] = {}
    p['hd'] = F
    if R is None and (p.get('sq') or {}).get('sig'): p['sq']['sig'] = _sig(win, p)
    if len(Q) < 2 and not L: p.pop('sx', None)


def fat(F, t):
    """照舊的樣子裡，第 t 秒是哪一刀."""
    i = max([n for n, z in enumerate(F.get('S') or []) if z[0] <= t + .02] or [0]); return F['S'][i] if F.get('S') else None


def lin(L, t):
    if not L: return 0.0
    if t <= L[0][0]: return L[0][1]
    for (a, x), (b, y) in zip(L, L[1:]):
        if t <= b: return x + (y - x) * (t - a) / max(1e-6, b - a)
    return L[-1][1]


def do(win, d):
    """按一下 → 做；full＝做完直接把新的樣子一起回去（V1.6.39 以前要來回三趟，按了好像沒反應）."""
    p = P(win, d.get('id')) if str(d.get('op') or '') not in NOED + ('new', 'del') and not win._hlp_role() else None; q = snapd(p) if p else None
    r = _do(win, d)
    if p and r.get('ok') and op_(d) in PINS and p['lay'] == 'cut' and newm(p) and not p.get('cy') and len(show(p)) > 1: pin(win, p)      # V1.6.61 使用者 12/30：「只有按隨機才會隨機，不按隨機就永遠定型」
    if p: note(p, q, d); p['ut'] = round(time.time()); save(win, p); r = dict(r, un=len(p.get('uh') or []), rn=len(p.get('rh') or []), ut=p['ut'])
    if d.get('full') and r.get('ok') and P(win, d.get('id')): r = dict(r, info=info(win, d['id']), view=view(win, d['id']))
    return r


def _do(win, d):
    op = str(d.get('op') or '')
    if win._hlp_role(): return {'ok': False, 'message': '要在 1060 上按'}
    if op == 'new': return new(win, str(d.get('u') or ''), str(d.get('sk') or ''), d.get('K') if isinstance(d.get('K'), list) else [], int(d.get('g') or 0))
    p = P(win, d.get('id'))
    if not p: return {'ok': False, 'message': '沒有這個專案了'}
    k = str(d.get('k') or ''); no = lambda m: {'ok': False, 'message': m}
    def ok(m='記住了'): save(win, p); return {'ok': True, 'message': m}
    r_ = layop(win, p, op, d, k)
    if r_ is not None:
        if r_['ok']: save(win, p)
        return r_
    if op == 'addk': return addk(win, p, d.get('K') if isinstance(d.get('K'), list) else [])
    if op in ('undo', 'redo'):
        if not step(win, p, *(('uh', 'rh') if op == 'undo' else ('rh', 'uh'))): return no('前面沒有了' if op == 'undo' else '後面沒有了')
        return ok('回上一步' if op == 'undo' else '到下一步')
    if op == 'hold':                                                             # 這一秒以前都不要動了；t 沒給＝解開
        X = [[q_[0], q_[2]] for q_ in secs(p)]
        if d.get('t') is None: relock(win, p, [[q_[0], 0] for q_ in X] if len(X) > 2 else [[X[0][0], 0]]); return ok('全部解開了，樣子先留著')
        t = near(win, p, float(d['t'])); a, b = span(p)
        if t < a + .5: return no('太前面了，往後一點再按')
        X = [[q_[0], 1] for q_ in X if q_[0] < t - .3] + ([[t, next((q_[1] for q_ in X[::-1] if q_[0] <= t + .3), 0) if any(abs(q_[0] - t) <= .3 for q_ in X) else 0]] if t < b - .3 else []) + [q_ for q_ in X if q_[0] > t + .3]; relock(win, p, X); return ok(f'{int(t - span(p)[0]) // 60}:{int(t - span(p)[0]) % 60:02d} 以前鎖住了')
    if op in ('sec', 'secmv', 'secdel', 'seceq', 'seclk'):                       # 分段：切一刀、移那一刀、併回去、平均切、鎖住／解開
        X = [[q_[0], q_[2]] for q_ in secs(p)]; a, b = span(p); i = int(d.get('i') if d.get('i') is not None else -1)
        if op == 'seceq':
            n = int(d.get('n') or 0); T = [a]
            for q_ in range(1, n if 2 <= n <= 12 else 1):
                t = near(win, p, a + (b - a) * q_ / n)
                if t - T[-1] >= 1 and b - t >= 1: T.append(t)
            relock(win, p, [[t, 0] for t in T]); return ok(f'切成 {len(T)} 段了' if len(T) > 1 else '分段清掉了')
        if op == 'sec':
            t = near(win, p, float(d.get('t') or 0))
            if t - a < .8 or b - t < .8 or any(abs(t - q_[0]) < .8 for q_ in X): return no('離頭尾或別的切點太近了')
            if len(X) >= 24: return no('最多 24 段')
            n = max(j_ for j_, q_ in enumerate(X) if q_[0] < t); relock(win, p, X[:n + 1] + [[t, X[n][1]]] + X[n + 1:]); return ok(f'切成 {len(X) + 1} 段了')
        if not (0 if op == 'seclk' else 1) <= i < len(X): return no('沒有這一段了')
        if op == 'seclk': X[i][1] = int(bool(d.get('on'))); relock(win, p, X); return ok(f'第 {i + 1} 段鎖住了' if d.get('on') else f'第 {i + 1} 段解開了')
        if op == 'secdel': X[i - 1][1] = int(X[i - 1][1] and X[i][1]); X.pop(i); relock(win, p, X); return ok('併成一段了')
        t = near(win, p, float(d.get('t') or 0)); lo = X[i - 1][0] + .8; hi = (X[i + 1][0] if i + 1 < len(X) else b) - .8
        if lo > hi: return no('不能再移了')
        X[i][0] = max(lo, min(hi, t)); relock(win, p, X); return ok('切點移好了')
    if op in ('dsave', 'dname', 'dload', 'ddel'):                                # 草稿：整份存起來、取名字、回到那一份
        V = p.setdefault('dr', []); nm = str(d.get('v') or '').strip()[:40]
        if op == 'dsave':
            if len(V) >= 40: return no('最多 40 份，先刪掉幾份')
            plan(win, p); N = {z['n'] for z in V}; nm = nm or next(f'A{i:02d}' for i in range(1, 99) if f'A{i:02d}' not in N); V.append({'i': os.urandom(3).hex(), 'n': nm, 't': round(time.time()), 'q': snapd(p)}); return ok(f'存成草稿「{nm}」了')
        z = next((z for z in V if z['i'] == d.get('i')), None)
        if not z: return no('沒有這份草稿了')
        if op == 'dname': z['n'] = nm or z['n']; return ok('名字改好了')
        if op == 'ddel': V.remove(z); return ok('草稿刪掉了')
        putd(p, z['q']); return ok(f"回到「{z['n']}」了")
    if hdn(p) and op in ('mw', 'cell', 'tx') and not held(p, float(d.get('t') or 0)):      # 沒鎖、只是照舊的那一格：照你現在改的
        t_ = float(d.get('t') or 0); h_ = p['hd']
        for z_ in ('mx', 'tr'):
            y_ = next((y for y in h_.get(z_) or {} if abs(float(y) - t_) < .09), None)
            if y_ and op == 'cell' and z_ == 'mx' and not newm(p) and h_['mx'][y_] and k in show(p):
                c_ = h_['mx'][y_]; i_ = int(d.get('i') or 0); n_ = [c[0] for c in c_]
                if not 0 <= i_ < len(c_): return no('沒有這一格了')
                if k in n_: c_[n_.index(k)][0] = n_[i_]
                c_[i_][0] = k; p['cx'] = {**(p.get('cx') or {}), f'{t_:.1f}': [c[0] for c in c_]}; p['fixd'] = 1; p['sq'] = dict(plan(win, p), mn=1, sig=''); return ok('換好了')
            if y_ and (op == 'mw' and z_ == 'mx' or op == 'tx' and z_ == 'tr'): h_[z_].pop(y_)
    if held(p, float(d.get('t') or 0)) and op in ('mw', 'cell', 'tx', 'cutat'): return no('這裡鎖住了，要改先解開')
    if op == 'del': S(win)['P'].pop(p['id'], None); i = ids(win); p['id'] in i and i.remove(p['id']); (root(win) / 'p' / f"{p['id']}.json").unlink(missing_ok=True); return {'ok': True, 'message': '專案刪掉了（影片和成品都沒動）'}
    if op == 'retry':
        for x in list(p['px'].values()) + [z for w in (p.get('xt') or {}).values() for z in w.values()]:
            if not x.get('ok'): x.clear()
        p.update(atry=0, anx=0); p.pop('aerr', None); p.pop('off', None); return ok('再試一次' + kick(win))
    if op == 'set':                                                             # 主唱、音量、排法、怎麼切：存起來
        if d.get('main') in p['K'] and d['main'] != p['main']: p['main'] = d['main']; hdn(p) and replan(p)
        for q, v in (d.get('vol') or {}).items() if isinstance(d.get('vol'), dict) else []:
            if q in p['K']: p['vol'][q] = max(0, min(150, int(v)))
        if d.get('lay') in ('grid', 'cut'): p['lay'] = d['lay']
        if d.get('cut') in ('beat4', 'beat8', 'beat16', 's5', 'line', 'lineh', 'line0', 'round1', 'round2') and d['cut'] != p['cut']: p['cut'] = d['cut']; replan(p)
        for q, lo, hi in (('sep', 0, 1), ('bk', 0, 150), ('tn', 0, 1), ('sub', 0, 19), ('sc', 0, 5), ('sz', 60, 170), ('sy', 0, 92), ('sf', 0, 3), ('fl', 0, 1), ('ord', 0, 1), ('vf', 0, 1), ('du', 0, 100), ('gl', 0, 9), ('tk', 0, 100), ('tc', 0, 1), ('hm', 0, 100), ('dts', 0, 5), ('dtx', 0, 100), ('dty', 0, 100), ('dtz', 40, 220), ('dtf', 0, 4), ('lgp', 0, 40), ('lgc', 0, 1), ('lbg', 0, 3), ('kam', 0, 100), ('kc', 0, 1)):
            if d.get(q) is not None:
                if q == 'ord' and int(d[q]) != int(p.get('ord') or 0): replan(p)
                p[q] = max(lo, min(hi, int(d[q])))
        if d.get('tr') == 'mix' or d.get('tr') in CP(win).TRK: p['tr'] = d['tr']; p['tx'] = {}; p['fl'] = 0; prune(p, 'tr')      # V1.6.39 過場
        if d.get('mx') in CP(win).MXD: p['mx'] = d['mx']; p['mw'] = {}; p.pop('cx', None); p.pop('cy', None); p.pop('fixd', None); prune(p, 'mx'); prune(p, 'cy'); extra(p) and replan(p)      # V1.6.40 混合排列
        if d.get('td') is not None: p['td'] = round(max(.2, min(2.0, float(d['td']))), 2); prune(p, 'tr')
        if d.get('hm') is not None: harm(p)
        if 'cr' in d:                                                            # 只要這一截
            c = d['cr']; p.pop('cr', None)
            if isinstance(c, list) and len(c) == 2 and float(c[1]) - float(c[0]) >= 5: p['cr'] = [round(float(c[0]), 2), round(float(c[1]), 2)]
        return ok()
    if op == 'retro':                                                            # 一鍵回顧
        p.update(lay='cut', mx='off', mw={}, ord=1, cut='round2' if int(d.get('n') or 1) == 2 else 'round1', vf=0 if dance(p) else 1, sd=0); [p.pop(z, None) for z in ('ld', 'cx', 'fixd')]
        if not dance(p): p['sep'] = 1; p.setdefault('hm', 35); harm(p)
        if not p.get('dts'): p['dts'] = 1
        replan(p); return ok('排好了：照日期輪流，輪到誰就誰唱')
    if op == 'mw':                                                               # 這一格放幾支（0＝照自動的）
        X = p.setdefault('mw', {}); t = f"{float(d.get('t') or 0):.1f}"; X.pop(t, None)
        if int(d.get('v') or 0) in (1, 2, 3, 4, 6, 9): X[t] = int(d['v'])
        return ok('這一格改好了')
    if op == 'rg':                                                               # V1.6.51 這一支從哪裡到哪裡出場（畫面和聲音一起）
        if k not in show(p): return no('沒有這一段')
        a, b = span(p); r0, r1 = rng(p, k); g = list((p.get('rg') or {}).get(k) or [a, b]); v = d.get('v'); m = snap(win, p, (a + b) / 2)
        if v == 'h1': g = [a, m]
        elif v == 'h2': g = [m, b]
        elif v in ('s', 'e'): g['se'.index(v)] = snap(win, p, float(d.get('t') or 0)) if d.get('snap', 1) else float(d.get('t') or 0)
        elif isinstance(v, list) and len(v) == 2: g = [float(v[0]), float(v[1])]
        else: g = None
        X = p.setdefault('rg', {}); od = X.pop(k, None)
        def bad(m_):
            if od: X[k] = od
            return no(m_)
        if g:
            g = [round(max(a, r0, g[0]), 2), round(min(b, r1, g[1]), 2)]
            if g[1] - g[0] < 3: return bad('太短了，至少要 3 秒')
            if g[0] > a + .3 or g[1] < b - .3: X[k] = g
            T = [a + .5 * i for i in range(int((b - a) * 2))]                    # 每一刻至少要有一支有畫面
            if any(not any((X.get(q) or [a, b])[0] - .3 <= t <= (X.get(q) or [a, b])[1] + .3 for q in show(p)) for t in T): X.pop(k, None); return bad('這樣中間會有一段都沒有人，先把別支拉長')
        if not X: p.pop('rg', None)
        replan(p); return ok(f'出場改好了，重新排了一次畫面' if g else '從頭到尾都出來')
    if op == 'role':                                                             # 這一支在它出場的時候：主唱、和聲、只有畫面
        if k not in p['K']: return no('沒有這一段')
        L = p.setdefault('ld', []); k in L and L.remove(k); v = str(d.get('v') or '')
        if v == 'lead': L.append(k); p['vol'][k] = max(100, int(p['vol'].get(k) or 0))
        elif v == 'harm': p['vol'][k] = 35
        elif v == 'pic': p['vol'][k] = 0
        else: return no('不認得')
        return ok({'lead': '這一段由她主唱', 'harm': '這一段她當和聲', 'pic': '只有畫面，沒有聲音'}[v])
    if op == 'cv':                                                               # 音量曲線：[[第幾秒, 幾倍 0～1.5]]
        if k not in p['K']: return no('沒有這一段')
        X = p.setdefault('cv', {}); L = sorted([round(float(t), 2), round(max(0.0, min(1.5, float(g))), 3)] for t, g in (d.get('v') or [])[:60]); X.pop(k, None)
        if L and any(abs(g - 1) > .01 for _t, g in L): X[k] = L
        return ok('聲音曲線改好了')
    if op == 'dip':                                                              # 這一截關小聲（聊天那一段），頭尾淡出淡入
        if k not in p['K']: return no('沒有這一段')
        t0, t1 = sorted((float(d.get('a') or 0), float(d.get('b') or 0))); f = .5; X = p.setdefault('cv', {}); L = X.get(k) or []; g = max(0.0, min(1.0, float(d.get('g') or 0)))
        if t1 - t0 < .3: return no('太短了')
        u, v = cvat(L, t0 - f), cvat(L, t1 + f); X[k] = sorted([z for z in L if z[0] < t0 - f or z[0] > t1 + f] + [[round(t0 - f, 2), round(u, 3)], [round(t0, 2), g], [round(t1, 2), g], [round(t1 + f, 2), round(v, 3)]])[:60]; return ok('這一截關掉了，頭尾會慢慢淡掉')
    if op == 'fix':
        if d.get('on') == 0: replan(p); return ok('回到自動')
        freeze(win, p); return ok('定案了，之後只改你點的那一格')
    if op == 'cell':                                                             # 這一格的第幾個小格，換成別支
        if k not in show(p): return no('這一段不能用')
        t = f"{float(d.get('t') or 0):.1f}"; X = freeze(win, p); i = int(d.get('i') or 0); z = X.get(t)
        if not z or not 0 <= i < len(z): return no('沒有這一格了')
        if k in z: j_ = z.index(k); z[j_], z[i] = z[i], z[j_]
        else: z[i] = k
        p['cx'] = X; return ok('換好了')
    if op == 'tx':                                                               # 這一刀單獨用哪一種過場
        X = p.setdefault('tx', {}); t = f"{float(d.get('t') or 0):.1f}"; X.pop(t, None)
        if d.get('v') in CP(win).TRK: X[t] = d['v']
        return ok('這一刀換過場了')
    if op == 'name': p['song'] = str(d.get('v') or '').strip()[:40] or p['song']; return ok('名字存好了')
    if op == 'mo':                                                               # V1.6.37 照動作對齊：開關、這一段重新對
        if 'on' in d: p['nomo'] = int(not d['on']); return ok('照動作對齊' if d['on'] else '只照聲音對齊')
        if k not in p['K']: return no('沒有這一段')
        (p.get('aj') or {}).pop(k, None); (p.get('mo') or {}).pop(k, None); motion(win, p, (k,)); z = mo(p, k); return ok(f"照動作對好了（對到 {z['n']} 個動作）" if z.get('h') == 'mov' else '動作看不準，照聲音對')
    if op == 'adj':
        if k not in p['K']: return no('沒有這一段')
        v = max(-600.0, min(600.0, float(d.get('v') or 0))); p.setdefault('aj', {}).pop(k, None)
        if abs(v) >= 0.001 or not (p['al'].get(k) or {}).get('q'): p['aj'][k] = round(v, 3)
        return ok()
    if op in ('fx', 'use', 'no', 'mir', 'up'):                                   # 一段的位置、硬要用、不要用、左右翻、往前排
        if k not in p['K']: return no('沒有這一段')
        if op == 'fx':
            v = d.get('v') or [0, 0, 1]; v = [max(-.5, min(.5, float(v[0]))), max(-.5, min(.5, float(v[1]))), max(.6, min(2.0, float(v[2])))]; F = p.setdefault('fx', {}); F.pop(k, None)
            if any(abs(a - b) > .001 for a, b in zip(v, (0, 0, 1))): F[k] = [round(x, 3) for x in v]
            return ok()
        if op == 'mir':
            m = p.setdefault('mr', {}); p.setdefault('am', {})[k] = 'u'; w = m.pop(k, None)
            if not w: m[k] = 1
            if dance(p) and not p.get('nomo'): motion(win, p)
            return ok('翻回來了' if w else '左右翻過來了')
        if op == 'up':
            K = p['K']; i = K.index(k)
            if i: K.insert(i - 1, K.pop(i))
            return ok('往前一格')
        L = p.setdefault(op, []); on = bool(d.get('on'))
        if op == 'no' and on and k not in L and k != p['main'] and len(show(p)) > 2 and k in show(p): without(win, p, k); L.append(k); unp(p); return ok('這一天刪掉了，只補了它出現的那幾格')
        if op == 'no' and not on and k in L:
            if len(show(p)) >= 2: relock(win, p, [[q_[0], q_[2]] for q_ in secs(p)])
            L.remove(k); (p.get('sq') or {}).get('sig') and p['sq'].update(sig=_sig(win, p)); return ok('放回來了，按重排才會用到')
        if k in L: L.remove(k)
        if on: L.append(k)
        if op == 'no' and on and (k == p['main'] or len(show(p)) < 2): L.remove(k); return no('主唱不能拿掉，先換主唱' if k == p['main'] else '至少要留兩段')
        return ok(('硬是要用（會放大很多，可能會糊）' if on else '照自動的') if op == 'use' else '這一段不用了' if on else '放回來了')
    if op == 'dice':
        v = int(d.get('v') or 1); Q = secs(p); i = d.get('i'); X = [[q_[0], q_[2]] for q_ in Q]
        if i is not None:                                                        # 只重排這一段，其他都不動
            i = int(i)
            if not 0 <= i < len(Q): return no('沒有這一段了')
            if Q[i][2]: return no('這一段鎖住了，要先解開')
            relock(win, p, X, [q_[:2] for j_, q_ in enumerate(Q) if j_ != i])
        elif v > 0 and any(x_[1] for x_ in X): relock(win, p, X, [q_[:2] for q_ in Q if q_[2]])
        elif v > 0: p.pop('hd', None)
        if v > 0 and Q and all(q_[2] for q_ in Q): return no('每一段都鎖住了，先解開要重排的那一段')
        p['sd'] = max(0, int(p.get('sd') or 0) + (1 if v > 0 else -1)); unp(p); return ok(f'第 {i + 1} 段換一種了' if i is not None else '換一種切法' if v > 0 else '回到上一種')
    if op in ('keep', 'load', 'unkeep'):                                         # 記住這個排法，之後按一下就回來（最多 8 個）
        V = p.setdefault('sv', []); i = int(d.get('i') if d.get('i') is not None else -1)
        if op == 'keep':
            if len(V) >= 8: return no('最多記 8 個，先拿掉一個')
            q = plan(win, p); V.append(json.loads(json.dumps({'t': round(time.time()), 'n': len(q.get('S') or []), 'sq': dict(q, mn=1, sig='')} | {z: p.get(z) for z in SVK}))); return ok(f'記住了：排法 {len(V)}')
        if not 0 <= i < len(V): return no('沒有這個排法了')
        if op == 'unkeep': V.pop(i); return ok('拿掉了')
        for z, v in json.loads(json.dumps(V[i])).items():
            if z in ('t', 'n'): continue
            if v is None: p.pop(z, None)
            else: p[z] = v
        p.pop('hd', None); p.pop('sx', None); plan(win, p); return ok(f'換回排法 {i + 1}')
    if op in ('seg', 'cutat', 'uncut', 'mv', 'lock'):
        q = plan(win, p); L = [list(s) for s in q.get('S') or []]; i = int(d.get('i') if d.get('i') is not None else -1); a, b = span(p); bt = p.get('bt') or []
        if op == 'cutat':                                                        # 在這一秒切一刀，換成這一段（邊看邊按）
            t = float(d.get('t') or 0)
            if len(bt) >= 8: n = min(bt, key=lambda x: abs(x - t)); t = n if abs(n - t) < .35 else t      # 吸到最近的拍子
            if k not in show(p) or not L or not a <= t < b - .3: return no('這裡不能切')
            j = max([n for n, s in enumerate(L) if s[0] <= t + .01] or [0])
            if L[j][1] == k: return no('現在就是這一段')
            if abs(L[j][0] - t) < .3: L[j] = [L[j][0], k, L[j][2], 0]
            else: L.insert(j + 1, [round(t, 3), k, L[j][2], 0])
        elif not 0 <= i < len(L): return no('沒有這一格了')
        elif held(p, L[i][0]) or op in ('mv', 'uncut') and i and held(p, L[i - 1][0]) or op == 'mv' and i + 1 < len(L) and held(p, L[i + 1][0]) and int(d.get('v') or 0) > 0 and L[i + 1][0] - L[i][0] < .9: return no('這裡鎖住了，要改先解開')
        elif op == 'seg':
            if k not in show(p): return no('這一段不能用')
            L[i] = [L[i][0], k, L[i][2], 0]
        elif op == 'uncut':
            if not i: return no('第一格拿不掉，換一段就好')
            L.pop(i)
        elif op == 'mv':                                                         # 這一刀往前、往後一拍
            B = bt if len(bt) >= 8 else [round(a + .5 * n, 3) for n in range(int((b - a) * 2))]; n = min(range(len(B)), key=lambda x: abs(B[x] - L[i][0])) + (1 if int(d.get('v') or 0) > 0 else -1); t = B[max(0, min(len(B) - 1, n))]; lo = L[i - 1][0] + .3 if i else 0; hi = (L[i + 1][0] if i + 1 < len(L) else b) - .3
            if not i or not lo <= t <= hi: return no('不能再移了')
            L[i][0] = round(t, 3)
        else:
            e = L[i + 1][0] if i + 1 < len(L) else b; K = p.setdefault('lk', []); h = [l for l in K if l[2] == L[i][1] and abs(l[0] - L[i][0]) < .2]
            if h: K.remove(h[0]); return ok('不鎖了')
            K.append([L[i][0], round(e, 3), L[i][1]]); return ok('鎖住了，重排也不會動到這一格')
        m = []
        if newm(p): m = recon(win, p, q, L, i if op != 'cutat' else -1, op)
        for s in L if not m else ():                                             # 前後變成同一段的：併成一格
            if not m or m[-1][1] != s[1]: m.append(s)
        p['sq'] = dict(q, S=m, mn=1, sig=''); plan(win, p); return ok('改好了')
    if op == 'ly':                                                              # 改歌詞：一句的字、整句不要、全部往前往後
        if d.get('o') is not None: p['lyo'] = round(max(-5.0, min(5.0, float(d['o']))), 2); return ok()
        i = str(int(d.get('i') or 0)); E = p.setdefault('lye', {}); x = str(d.get('x') or '').strip()[:80]; E.pop(i, None)
        if d.get('d') or x: E[i] = {'d': 1} if d.get('d') else {'x': x}
        return ok('歌詞改好了')
    if op == 'out': p.pop('off', None); return out(win, p, d)
    if op == 'cancel': return cancel(win, p)
    if op == 'go': p.pop('off', None); return ok('接著做' + kick(win))
    if op == 'stop':
        r = next((r for r in p['R'] if r['st'] in ('wait', 'run')), None)
        if not r: return no('沒有在輸出')
        with SL(win).L(win)['lk']:
            for _w, c in SL(win).lab_runs(win):
                if c['job'].get('pid') == p['id'] and c['job'].get('kind') == 'sgr': c['stop'] = 1
        p['R'].remove(r); return ok('不輸出了')
    if op == 'rdel':
        r = next((r for r in p['R'] if r['v'] == int(d.get('v') or 0) and r['st'] not in ('wait', 'run')), None)
        if not r: return no('還在做，或已經沒有了')
        if r.get('f'): Path(r['f']).unlink(missing_ok=True)
        p['R'].remove(r); return ok('這支成品刪掉了')
    return no('不認得')


def out(win, p, d):
    a, b = span(p, 'all' if d.get('all') else 'both'); K = show(p); no = lambda m: {'ok': False, 'message': m}
    if len(K) < 2 or b - a < 5: return no('至少要有兩段對好')
    if any(r['st'] in ('wait', 'run') for r in p['R']): return no('上一支還在做')
    if not follow(p) and not any(int(p['vol'].get(q) or 0) for q in K) and not (p.get('ld') or []): return no('全部都沒有聲音，先選一個主唱')
    try:
        import shutil
        if shutil.disk_usage(str(win.video_root())).free < 5e9: return no('影片那顆硬碟快滿了，先清一下')
    except OSError: pass
    st = stem(p); v = 1 + max([r['v'] for r in p['R']] or [0]); g, ce = grid(win, p); tn = tone(win, p); b = min(b, a + 900); Z = []; EV = env(win, p)
    for q in K:
        z = {'k': q, 'o': round(off(p, q), 4), 'r': spd(p, q), 'vol': int(p['vol'].get(q) or 0), 'gain': gain(p, q, st)}
        if follow(p): z['on'], z['of'] = lead(p, q)
        if EV: z['ev'] = EV.get(q) or []
        if q in g: z['c'] = g[q]
        if q in tn: z['tone'] = tn[q]
        if (p.get('mr') or {}).get(q): z['flip'] = 1
        Z.append(z)
    sp = {'fl': int(p.get('fl') or 0), 'lay': p['lay'], 't0': a, 't1': b, 'K': Z, 'main': p['main'], 'stem': int(st), 'bk': int(p.get('bk') if p.get('bk') is not None else 100)}
    tp = tracks(win, p)
    if p['lay'] == 'cut':
        S_ = segs(win, p, tp); sp['seq'] = [s[:3] for s in S_]; sp['tr'] = trs(win, p, S_, b); sp['ty'] = tyv(win, p); MX, tps = mixes(win, p, S_, b); sp['mx'] = MX if any(MX) else None; sp['tps'] = tps; sp['mb'] = back(win, p, MX); sp['vf'] = int(follow(p))
        if not sp['seq']: return no('還排不出怎麼切')
        use = {s[1] for s in sp['seq']} | {z[0] for m_ in MX for z in m_ or []}; sp['K'] = [z for z in Z if z['k'] in use or z['vol'] > 0 or z['k'] == p['main'] or any(e[1] > 0 for e in z.get('ev') or [])]
    else: sp['cells'] = [list(c) for c in ce]
    kt = kit(win, p); L = lyric(win, p) if p.get('sub') and not dance(p) and not kt else []
    if L: sp['ass'] = ass(p, L, a, b)
    if kt: sp['kit'] = {'f': kt['f'], 'm': kt['m'], 'L': [z for z in kt['L'] if z[1] > a + .05 and z[0] < b - .05]}
    DT = dates(win, p, sp.get('seq') or [], sp.get('mx') or [None] * len(sp.get('seq') or []), b)
    if DT: sp['dt'] = {'st': int(p['dts']), 'L': [[z[0], z[1], *dpos(p, z), z[6]] for z in DT if z[1] > a + .03 and z[0] < b - .03]}
    for z in sp['K']:
        if z['k'] in tp: z['tp'] = tp[z['k']]
    p['R'].append({'v': v, 'st': 'wait', 'spec': sp, 't': round(time.time())}); save(win, p); return {'ok': True, 'message': '開始輸出' + kick(win)}


def get(win, name, q):
    u = str(q.get('u') or '')
    if name == 'hosts': return hosts(win)
    if name == 'lays': return CL(win).pub()
    if name == 'jobs': return jobs(win)
    if name == 'songs': return songs(win, u, str(q.get('q') or '')[:60])
    if name == 'takes': return dtakes(win, int(re.sub(r'\D', '', str(q.get('g') or ''))[:9] or 0)) if q.get('g') else takes(win, u, str(q.get('s') or ''))
    if name == 'info': return info(win, q.get('id'))
    if name == 'view': return view(win, q.get('id'))
    if name == 'done': return done(win, u)
    if name == 'plist': return {'ok': True, 'P': plist(win, q.get('kd') or None)}
    return {'ok': False, 'message': '不認得'}


def media(win, sock, name, q):
    """小檔（預覽用）、預覽的聲音、成品（看、下載）."""
    def work():
        f = None; dl = ''; ct = 'video/mp4'; k = str(q.get('k') or '')
        if name == 'px' and re.fullmatch(r'[0-9a-f]{12}', k): f = px(win, k)
        elif name == 'au' and re.fullmatch(r'[0-9a-f]{12}', k) and q.get('w') in ('mix', 'voc', 'ins'): f = pxf(win, q['w'], k); ct = 'audio/mp4'
        elif name == 'out':
            p = P(win, q.get('id')); r = next((r for r in (p or {}).get('R') or [] if str(r['v']) == str(q.get('v')) and r['st'] == 'ok'), None); f = Path(r['f']) if r and r.get('f') else None; dl = f.name if f and q.get('dl') == '1' else ''
        if f is None: win._ui_call.emit(lambda: win._phone_send(sock, '404 Not Found', 'not found'))
        else: win._web_send_file(sock, f, ct, touch=False, dlname=dl)
    threading.Thread(target=work, name='TikLiveCutMedia', daemon=True).start()
