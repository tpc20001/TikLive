"""✂ 唱歌剪輯（V1.6.25，使用者 12/26 17:2x）：同一位主播、同一首歌、不同天唱的 → 用伴奏對到同一個時間 → 四格一起看、選誰當主唱、其他小聲當和聲 → 輸出直式影片.

使用者：「打淚海，出現每一場的淚海…用聲音去比對節拍…疊在一起分四格…我可以選用哪一個音軌，其他調音量變成和聲…過五秒切換，像突然換裝」「要精簡、容易上手」「成品是我可以直接上傳、給主播發的」.
分工：1060 只列歌、給那一小段影片、收結果；對齊、做小檔、輸出都在 3060（4080 有開就一起分）的工人（singlab_core.py 的 sg_…）.
資料：_DB_SSD/songcut/（p/<專案>.json、px/<片段>.mp4 小檔、px/<片段>.pcm 比對用的聲音）. 原本的影片一律不動；成品放「TikLive_精華／主播／唱歌剪輯」.
"""
import json, os, re, subprocess, sys, threading, time, unicodedata
from pathlib import Path

VER, MAXK, PAD = 1, 4, 5.0
_LK = threading.RLock()


def G(win): return sys.modules[type(win).__module__].__dict__
def M(win, n): return G(win)['_side_module'](n)
def SL(win): return M(win, 'singlab')
def S(win): return win.__dict__.setdefault('_songcut', {'P': {}, 'src': {}, 'up': {}, 'c': {}})      # 記憶體裡的（熱更新也留著）
def root(win): return Path(G(win)['PACKAGE_ROOT']) / '_DB_SSD' / 'songcut'


def _jl(p, d):
    try: return json.loads(Path(p).read_text(encoding='utf-8'))
    except Exception: return d


def _js(p, o): p = Path(p); p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp'); tp.write_text(json.dumps(o, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)


# ---------------- 歌名、片段 ----------------
def _ok(x): return x.get('k') == 'sing' and not x.get('del') and not x.get('hid') and int(x.get('fb') or 0) >= 0 and int(x.get('sid') or 0) > 0 and float(x.get('d') or 0) >= 20 and x.get('song') and not x.get('unk')


def norm(win, s):
    """歌名拿來比的樣子：簡繁一樣、全形半形一樣、括號裡的（Live、翻唱）不算、空格標點不算."""
    s = unicodedata.normalize('NFKC', str(s or ''))
    try: s = G(win)['_s2tw'](s)
    except Exception: pass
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
    q = norm(win, q); A = [(k, z) for k, z in (_all(win).get(u) or {}).items() if not q or q in k or q in norm(win, z['art'])]; A.sort(key=lambda z: (-(len(z[1]['L'])), z[0])); return {'ok': True, 'n': len(A), 'L': [{'k': k, 'nm': z['nm'], 'art': z['art'], 'n': len(z['L'])} for k, z in A[:60]]}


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
    T = _when(win, sorted({int(x['sid']) for x in z['L']})); L = [{'k': x['id'], 'sid': int(x['sid']), 'lb': win._sid_label(x['sid']), 'w': round(T[int(x['sid'])] + float(x['t'])) if int(x['sid']) in T else 0, 'd': round(float(x['d'])), 'yt': int(bool(_yt(x))), 'bg': int(bool(x.get('bg'))), 'fav': int(bool(x.get('fav'))), 'sh': int(float(x['d']) < 40)} for x in z['L']]
    L.sort(key=lambda x: (x['bg'], -x['w'])); return {'ok': True, 'nm': z['nm'], 'art': z['art'], 'L': L}


# ---------------- 專案 ----------------
def P(win, pid):
    s = S(win)['P']; pid = str(pid or '')
    if not re.fullmatch(r'[0-9a-f]{10}', pid): return None
    if pid not in s: s[pid] = _jl(root(win) / 'p' / f'{pid}.json', None)
    return s[pid]


def save(win, p):
    with _LK: _js(root(win) / 'p' / f"{p['id']}.json", p)


def ids(win):
    c = S(win)
    if 'ids' not in c:
        try: c['ids'] = [f.stem for f in sorted((root(win) / 'p').glob('*.json'), key=lambda f: -f.stat().st_mtime)]
        except OSError: c['ids'] = []
    return c['ids']


def plist(win):
    NM = getattr(win, 'streamer_names', {}) or {}; L = [p for p in (P(win, i) for i in ids(win)) if p]; L.sort(key=lambda p: -p['t']); return [{'id': p['id'], 'nm': NM.get(p['u'], p['u']), 'song': p['song'], 'n': len(p['K']), 't': p['t'], 'st': stage(win, p)} for p in L[:40]]


def ready(p, k): return bool((p['px'].get(k) or {}).get('ok'))


def stage(win, p):
    K = p['K']; al = p.get('al') or {}
    if any(r.get('st') in ('wait', 'run') for r in p.get('R') or []): return '正在輸出'
    if any(r.get('st') == 'ok' for r in p.get('R') or []): return '有成品'
    return '對好了' if K and all(k in al or (p['px'].get(k) or {}).get('dead') for k in K) else '正在對齊'


def new(win, u, sk, K):
    z = takes(win, u, sk); K = [k for k in dict.fromkeys(str(k) for k in K or [])]
    if not z['ok']: return z
    A = {x['k']: x for x in z['L']}; K = [k for k in K if k in A]
    if not 2 <= len(K) <= MAXK: return {'ok': False, 'message': f'勾 2 到 {MAXK} 段'}
    pid = os.urandom(5).hex(); p = {'v': VER, 'id': pid, 'u': u, 'sk': sk, 'song': z['nm'], 'art': z['art'], 't': round(time.time()), 'K': K, 'T': {k: {q: A[k][q] for q in ('sid', 'lb', 'w', 'd', 'yt')} for k in K}, 'px': {}, 'al': {}, 'ref': '', 'main': K[0], 'vol': {k: 100 if k == K[0] else 0 for k in K}, 'aj': {}, 'lay': 'grid', 'cut': 's5', 'R': []}
    S(win)['P'][pid] = p; ids(win).insert(0, pid); save(win, p); return {'ok': True, 'id': pid, 'message': '開始對齊' + kick(win)}


def kick(win):
    """工人沒連上就叫它（3060；4080 有開也一起）."""
    sl = SL(win); L = sl.L(win)
    if time.time() - float(L.get('agt') or 0) < 25: L['seen'] = time.time()
    else: L['as_t'] = 0; L['quit_t'] = 0
    threading.Thread(target=lambda: sl.auto_start(win), name='TikLiveCutGo', daemon=True).start(); return '' if time.time() - float(L.get('agt') or 0) < 25 else '。3060 的工人還沒連上，正在叫它'


# ---------------- 派工作（singlab 的實驗室那一條；在它的鎖裡，要快）----------------
def hold(win):
    try: return M(win, 'sched').off(win, 'dance_lab')
    except Exception: return ''


def _live(win): return [p for p in (P(win, i) for i in ids(win)[:60]) if p and not p.get('off')]


def _left(p, now=0): return [k for k in p['K'] if not ready(p, k) and not (p['px'].get(k) or {}).get('dead') and now >= float((p['px'].get(k) or {}).get('nx') or 0)]


def _al_need(p):
    K = [k for k in p['K'] if ready(p, k)]; al = p.get('al') or {}
    return K if len(K) >= 2 and all(ready(p, k) or (p['px'].get(k) or {}).get('dead') for k in p['K']) and any(k not in al for k in K) and time.time() >= float(p.get('anx') or 0) else []


def nxt(win, who='3060', fly=()):
    """下一件：輸出 → 準備一段 → 對齊. fly＝另一台正在做的（不要派重複的）."""
    if hold(win): return None
    now = time.time(); F = {(j.get('kind'), j.get('pid'), j.get('k') or j.get('rv')) for j in fly or () if j}; far = who == '4080' and _far(win)
    base = {'run': time.strftime('%m%d%H%M%S') + os.urandom(2).hex(), 'sid': 0, 'u': '', 'wf': {'id': 'sg', 'nm': '✂ 唱歌剪輯'}, 'parts': [], 'rg': None, 't': round(now), 'auto': 1}
    for p in _live(win):
        b = dict(base, pid=p['id'], u=p['u'])
        for r in p.get('R') or []:
            if r['st'] in ('wait', 'run') and not far and ('sgr', p['id'], r['v']) not in F and now >= float(r.get('nx') or 0): r['st'] = 'run'; return dict(b, kind='sgr', rv=r['v'], spec=r['spec'], dur=round(r['spec']['t1'] - r['spec']['t0']), est=[['sgr', '', round(20 + 0.6 * (r['spec']['t1'] - r['spec']['t0'])), 0]])
        for k in _left(p, now):
            if ('sgp', p['id'], k) not in F and not far: d = p['T'][k]['d']; return dict(b, kind='sgp', k=k, dur=d, est=[['sgp', '', round(10 + 0.25 * d), 0]])
        K = _al_need(p)
        if K and ('sga', p['id'], None) not in F: return dict(b, kind='sga', K=K, ref=p['main'] if p['main'] in K else K[0], dur=len(K), est=[['sga', '', 6 * len(K), 0]])
    return None


def _far(win):
    try: return bool(M(win, 'hlp2').P(win).far())
    except Exception: return True


def need(win):
    try:
        if hold(win): return False
        now = time.time(); return any(any(r['st'] in ('wait', 'run') and now >= float(r.get('nx') or 0) for r in p.get('R') or []) or _left(p, now) or _al_need(p) for p in _live(win))
    except Exception: return False


def fin(win, j, d):
    try: _fin(win, j, d)
    except Exception as e:
        try: win._wd_log(f'✂ 唱歌剪輯收結果出錯：{type(e).__name__}')
        except Exception: pass


def _fin(win, j, d):
    p = P(win, j.get('pid')); res = d.get('res') if isinstance(d.get('res'), dict) else {}; now = time.time(); er = str(d.get('err') or '')[:120]; wy = str(res.get('why') or '') or ('stop' if d.get('stopped') else '')
    if not p: return
    if j['kind'] == 'sgp':
        k = j['k']; o = p['px'].setdefault(k, {}); f = px(win, k)
        if k not in p['K']: return
        if wy: o['nx'] = now + (0 if j.get('who') == '4080' else 20)             # 4080 手上還有工作：馬上可以給 3060
        elif d.get('ok') and not res.get('err') and f.exists() and pcm(win, k).exists(): p['px'][k] = {'ok': 1, 'd': round(float(res.get('dur') or 0), 2), 'w': int(res.get('w') or 0), 'h': int(res.get('h') or 0), 'z': f.stat().st_size}
        else: n = int(o.get('try') or 0) + 1; o.update({'try': n, 'err': str(res.get('err') or er or '沒做成')[:100], 'nx': now + 60 * n}); o.update(dead=1) if n >= 3 else None
    elif j['kind'] == 'sga':
        if wy: p['anx'] = now + (0 if j.get('who') == '4080' else 20)
        elif not d.get('ok'): n = int(p.get('atry') or 0) + 1; p.update(atry=n, anx=now + 60 * n, aerr=er or '沒做成')
        else:
            p.pop('aerr', None); p['atry'] = 0; p['ref'] = str(res.get('ref') or ''); al = {}
            for k, z in (res.get('M') or {}).items():
                if k in p['K']: al[k] = {'o': round(float(z['o']), 4), 'q': int(z['q']), 'dr': round(float(z.get('dr') or 0), 1), 'key': int(z.get('key') or 0), 'how': str(z.get('how') or '')[:6]}
            p['al'] = al; p['bpm'] = round(float(res.get('bpm') or 0), 1); p['bt'] = [round(float(t), 3) for t in (res.get('bt') or [])[:3000]]
            win._wd_log(f"✂ 唱歌剪輯：{len(al)} 段對齊，{sum(1 for z in al.values() if z['q'] >= 60)} 段很準")
    elif j['kind'] == 'sgr':
        r = next((r for r in p['R'] if r['v'] == j['rv']), None)
        if not r: return
        if wy: r.update(st='wait', nx=now + (0 if j.get('who') == '4080' else 20))
        elif d.get('ok') and not res.get('err') and r.get('f') and Path(r['f']).exists(): r.update(st='ok', z=Path(r['f']).stat().st_size, sec=round(float(res.get('sec') or 0)), t=round(now)); win._wd_log(f"✂ 唱歌剪輯：成品做好了（{r['z'] / 1e6:.0f} MB，{r['sec']} 秒）")
        else: n = int(r.get('try') or 0) + 1; r.update({'try': n, 'err': str(res.get('err') or er or '沒做成')[:120], 'st': 'err' if n >= 2 else 'wait', 'nx': now + 30})
    save(win, p)


# ---------------- 給工人影片、收工人做的檔 ----------------
def px(win, k): return root(win) / 'px' / f'{k}.mp4'
def pcm(win, k): return root(win) / 'px' / f'{k}.pcm'


def src(win, k):
    """工人要這一段的影片：本機有檔 → 直接給；只剩 YouTube → 給網址，工人自己拿那幾分鐘."""
    x = win._jh_load('items', {}).get(k); s = S(win)['src']
    if not x: return {'err': '這一段不在了'}
    if win._jh_path(k) is not None: return {'ok': True, 'file': 1}
    y = _yt(x)
    if not y: return {'err': '這一段的影片不在了'}
    c = s.get(k)
    if c and c.get('ok') and time.time() - c['t'] < 3000: return c['ok']
    if c and c.get('err') and time.time() - c['t'] < 30: return {'err': c['err']}
    if c and c.get('th') and c['th'].is_alive(): return {'wait': 1, 'msg': '跟 YouTube 要影片'}
    c = s[k] = {'t': time.time()}
    def run():
        try: c['ok'] = _yturl(win, y, float(x['d']))
        except Exception as e: c['err'] = str(e)[:100] if isinstance(e, RuntimeError) else type(e).__name__
        c['t'] = time.time()
    c['th'] = threading.Thread(target=run, name='TikLiveCutSrc', daemon=True); c['th'].start(); return {'wait': 1, 'msg': '跟 YouTube 要影片'}


def _yturl(win, y, d):
    a, dn = win._ytdlp_paths()
    if not (a and dn): raise RuntimeError('1060 還沒裝 yt-dlp')
    r = subprocess.run([str(a), '--no-playlist', '--js-runtimes', f'deno:{dn}', '-f', 'bv*[ext=mp4][vcodec^=avc1]+ba[ext=m4a]/bv*+ba/b', '-S', 'res:1080', '-j', f'https://www.youtube.com/watch?v={y[0]}'], capture_output=True, text=True, errors='replace', timeout=180, **G(win)['_no_window_kwargs'](idle=True))
    try: j = json.loads((r.stdout or '').strip().splitlines()[-1]); F = j.get('requested_formats') or [j]; U = [str(f['url']) for f in F][:2]
    except Exception: raise RuntimeError('YouTube 沒有給影片（剛傳的還在處理，或今天擋住了）')
    a = max(0.0, y[1] - PAD); return {'ok': True, 'url': U, 'off': round(a, 3), 'dur': round(y[1] - a + d + PAD, 2)}


def put(win, q, body):
    """工人把做好的檔一塊一塊傳回來（一塊最多 16 MB）：px＝小檔、pcm＝比對用的聲音、out＝成品."""
    w = str(q.get('w') or ''); k = str(q.get('k') or ''); i, n = int(q.get('i') or 0), int(q.get('n') or 0); U = S(win)['up']; r = None
    if w not in ('px', 'pcm', 'out') or not re.fullmatch(r'[0-9a-f]{10,12}', k) or not 0 <= i < n <= 400: return {'ok': False}
    if w == 'out':
        p = P(win, k); r = next((r for r in (p or {}).get('R') or [] if str(r['v']) == str(q.get('v'))), None)
        if not r: return {'ok': False}
        f = _outf(win, p, r)
    else: f = px(win, k) if w == 'px' else pcm(win, k)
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
    return Path(win.video_root()) / 'TikLive_精華' / f"{safe(nk)}_@{safe(p['u'])}" / '唱歌剪輯' / f"{safe(p['song'])}_{time.strftime('%Y%m%d', time.localtime(p['t']))}_{p['id'][:4]}_{r['v']}.mp4"


def _tidy(win):
    """小檔最多留 8 GB；還在專案裡的最後才清."""
    try:
        L = sorted((root(win) / 'px').glob('*.*'), key=lambda f: -f.stat().st_mtime); tot = 0
        for f in L:
            tot += f.stat().st_size
            if tot > 8e9 and not f.name.endswith('.part'): f.unlink(missing_ok=True); [p['px'].pop(f.stem, None) for p in _live(win) if f.stem in p['px']]
    except OSError: pass


def w_route(win, sock, n, q, body, A):
    """工人來拿、來交的（鑰匙在 singlab.route 已經比對過）."""
    k = str(q.get('k') or '')
    if not re.fullmatch(r'[0-9a-f]{10,12}', k): A._send(win, sock, {'err': '編號不對'}); return True
    if n == 'sg/src': A._bg(win, sock, lambda: src(win, k)); return True
    if n == 'sg/up': b = bytes(body or b''); A._bg(win, sock, lambda: put(win, q, b)); return True
    def work():                                                                 # 找檔案會等硬碟：放背景
        f = win._jh_path(k) if n == 'sg/vid' else pcm(win, k) if n == 'sg/pcm' else None
        if f is None: win._ui_call.emit(lambda: win._phone_send(sock, '404 Not Found', 'x'))
        else: win._web_send_file(sock, Path(f), 'application/octet-stream', touch=False)
    threading.Thread(target=work, name='TikLiveCutFile', daemon=True).start(); return True


# ---------------- 頁面 ----------------
def span(p, how='both'):
    """這首歌的時間（以標準那一段的開頭當 0）：both＝大家都有唱到的那一段、all＝從最早到最晚."""
    L = [(z['o'] + float((p.get('aj') or {}).get(k) or 0), z['o'] + float((p.get('aj') or {}).get(k) or 0) + p['px'][k]['d']) for k, z in (p.get('al') or {}).items() if k in p['K'] and z['q'] > 0 and ready(p, k)]
    if not L: return 0.0, 0.0
    a, b = max(x[0] for x in L), min(x[1] for x in L)
    if how == 'all' or b - a < 15: a, b = min(x[0] for x in L), max(x[1] for x in L)
    return round(a, 3), round(b, 3)


def info(win, pid):
    if win._hlp_role(): return {'ok': True, 'helper': 1}
    p = P(win, pid)
    if not p: return {'ok': False, 'message': '沒有這個專案了'}
    s = SL(win).L(win); now = time.time(); s['seen'] = now; on = now - float(s.get('agt') or 0) < 25; b = s.get('b') or {}; on4 = now - float(b.get('agt') or 0) < 25; al = p.get('al') or {}; aj = p.get('aj') or {}; run = []
    for nm, c in (('3060', s.get('cur')), ('4080', b.get('cur'))):
        j = (c or {}).get('job') or {}
        if j.get('kind') in ('sgp', 'sga', 'sgr') and j.get('pid') == p['id']: run.append({'pc': nm, 'k': j['kind'], 'c': j.get('k') or j.get('rv') or '', 'f': round(100 * float(c.get('f') or 0)), 'msg': str(c.get('msg') or '')})
    L = []
    for k in p['K']:
        z = p['T'][k]; x = p['px'].get(k) or {}; a = al.get(k); o = None if not a or not a['q'] and k not in aj else round(a['o'] + float(aj.get(k) or 0), 4)
        L.append(dict(z, k=k, rd=int(ready(p, k)), len=x.get('d') or 0, err=x.get('err') or '', dead=int(bool(x.get('dead'))), o=o, q=a['q'] if a else -1, key=a['key'] if a else 0, how=a['how'] if a else '', dr=a['dr'] if a else 0, aj=float(aj.get(k) or 0), vol=int(p['vol'].get(k) or 0), ref=int(k == p.get('ref'))))
    left = _left(p) or _al_need(p); wt = any(r['st'] in ('wait', 'run') for r in p['R']); h = hold(win); c = s.get('cur') or {}; J = c.get('job') or {}
    why = '' if run or not (left or wt) else h if h else '3060 的工人還沒連上（3060 要開著、TikLive 小幫手要開著），連上就自己開始' if not on and not on4 else SL(win).lab_wait(win) if J else '馬上開始'
    a, b_ = span(p); a2, b2 = span(p, 'all')
    return {'ok': True, 'id': p['id'], 'nm': (getattr(win, 'streamer_names', {}) or {}).get(p['u'], p['u']), 'u': p['u'], 'song': p['song'], 'art': p['art'], 'L': L, 'main': p['main'], 'lay': p['lay'], 'cut': p['cut'], 'bpm': p.get('bpm') or 0, 'bt': p.get('bt') or [], 'sp': [a, b_], 'all': [a2, b2], 'run': run, 'why': why, 'aerr': p.get('aerr') or '', 'st': stage(win, p),
            'R': [{q: r.get(q) for q in ('v', 'st', 'err', 'z', 'sec', 't')} | {'lay': r['spec']['lay'], 'd': round(r['spec']['t1'] - r['spec']['t0'])} for r in p['R'][::-1]]}


def seq(p, a, b, cut):
    """瞬間換裝的切法：[(第幾秒換, 換成哪一段)]. 第一段先放大約 5 秒，之後每 4 拍／8 拍／5 秒換一段；換的時間落在拍子上、挑那時候有畫面的，不連續兩次一樣."""
    al = p['al']; aj = p.get('aj') or {}; K = [k for k in p['K'] if al.get(k) and (al[k]['q'] > 0 or k in aj) and ready(p, k)]; R = {k: (al[k]['o'] + float(aj.get(k) or 0), al[k]['o'] + float(aj.get(k) or 0) + p['px'][k]['d']) for k in K}; bt = [t for t in p.get('bt') or [] if a + 0.5 < t < b - 1.0]
    if len(bt) < 8 or cut == 's5': T = [a + 5 * i for i in range(1, int((b - a) / 5) + 1) if a + 5 * i < b - 1.5]; T = [min(bt, key=lambda t: abs(t - x)) for x in T] if len(bt) >= 8 else T
    else: n = 4 if cut == 'beat4' else 8; i0 = next((i for i, t in enumerate(bt) if t >= a + 4.5), 0); T = bt[i0::n]
    m = p['main'] if p['main'] in K else (K or [''])[0]; O = [[round(a, 3), m]]; use = {k: 0 for k in K}; use[m] = 1 if K else 0; T = sorted(set(T))
    for i, t in enumerate(T):
        e = T[i + 1] if i + 1 < len(T) else b; C = [k for k in K if k != O[-1][1] and R[k][0] <= t + 0.02 and R[k][1] >= e - 0.02]
        if not C: continue
        k = min(C, key=lambda k: (use[k], K.index(k))); use[k] += 1; O.append([round(t, 3), k])
    return O


def do(win, d):
    op = str(d.get('op') or '')
    if win._hlp_role(): return {'ok': False, 'message': '要在 1060 上按'}
    if op == 'new': return new(win, str(d.get('u') or ''), str(d.get('sk') or ''), d.get('K') if isinstance(d.get('K'), list) else [])
    p = P(win, d.get('id'))
    if not p: return {'ok': False, 'message': '沒有這個專案了'}
    k = str(d.get('k') or '')
    if op == 'del': S(win)['P'].pop(p['id'], None); i = ids(win); p['id'] in i and i.remove(p['id']); (root(win) / 'p' / f"{p['id']}.json").unlink(missing_ok=True); return {'ok': True, 'message': '專案刪掉了（影片和成品都沒動）'}
    if op == 'retry':
        for x in p['px'].values():
            if not x.get('ok'): x.clear()
        p.update(atry=0, anx=0); p.pop('aerr', None); save(win, p); return {'ok': True, 'message': '再試一次' + kick(win)}
    if op == 'set':                                                             # 主唱、音量、排法、怎麼切：存起來
        if d.get('main') in p['K']: p['main'] = d['main']
        for q, v in (d.get('vol') or {}).items() if isinstance(d.get('vol'), dict) else []:
            if q in p['K']: p['vol'][q] = max(0, min(150, int(v)))
        if d.get('lay') in ('grid', 'cut'): p['lay'] = d['lay']
        if d.get('cut') in ('beat4', 'beat8', 's5'): p['cut'] = d['cut']
        save(win, p); return {'ok': True, 'message': '記住了'}
    if op == 'adj':
        if k not in p['K']: return {'ok': False, 'message': '沒有這一段'}
        v = max(-600.0, min(600.0, float(d.get('v') or 0))); p.setdefault('aj', {}).pop(k, None)
        if abs(v) >= 0.001 or not (p['al'].get(k) or {}).get('q'): p['aj'][k] = round(v, 3)
        save(win, p); return {'ok': True, 'message': '記住了'}
    if op == 'out':
        a, b = span(p, 'all' if d.get('all') else 'both'); K = [q for q in p['K'] if ready(p, q) and p['al'].get(q) and (p['al'][q]['q'] > 0 or q in (p.get('aj') or {}))]
        if len(K) < 2 or b - a < 5: return {'ok': False, 'message': '至少要有兩段對好'}
        if any(r['st'] in ('wait', 'run') for r in p['R']): return {'ok': False, 'message': '上一支還在做'}
        if not any(int(p['vol'].get(q) or 0) for q in K): return {'ok': False, 'message': '全部都沒有聲音，先選一個主唱'}
        try:
            import shutil
            if shutil.disk_usage(str(win.video_root())).free < 5e9: return {'ok': False, 'message': '影片那顆硬碟快滿了，先清一下'}
        except OSError: pass
        aj = p.get('aj') or {}; v = 1 + max([r['v'] for r in p['R']] or [0]); sp = {'lay': p['lay'], 't0': a, 't1': min(b, a + 900), 'K': [{'k': q, 'o': round(p['al'][q]['o'] + float(aj.get(q) or 0), 4), 'vol': int(p['vol'].get(q) or 0)} for q in K], 'main': p['main']}
        if p['lay'] == 'cut': sp['seq'] = seq(p, a, sp['t1'], p['cut'])
        p['R'].append({'v': v, 'st': 'wait', 'spec': sp, 't': round(time.time())}); save(win, p); return {'ok': True, 'message': '開始輸出' + kick(win)}
    if op == 'rdel':
        r = next((r for r in p['R'] if r['v'] == int(d.get('v') or 0) and r['st'] not in ('wait', 'run')), None)
        if not r: return {'ok': False, 'message': '還在做，或已經沒有了'}
        r.get('f') and Path(r['f']).unlink(missing_ok=True); p['R'].remove(r); save(win, p); return {'ok': True, 'message': '這支成品刪掉了'}
    return {'ok': False, 'message': '不認得'}


def get(win, name, q):
    u = str(q.get('u') or '')
    if name == 'hosts': return hosts(win)
    if name == 'songs': return songs(win, u, str(q.get('q') or '')[:60])
    if name == 'takes': return takes(win, u, str(q.get('s') or ''))
    if name == 'info': return info(win, q.get('id'))
    if name == 'seq':
        p = P(win, q.get('id'))
        if not p: return {'ok': False}
        a, b = span(p); return {'ok': True, 'S': seq(p, a, b, str(q.get('cut') or p['cut']))}
    return {'ok': False, 'message': '不認得'}


def media(win, sock, name, q):
    """小檔（預覽用）、成品（看、下載）."""
    def work():
        f = None; dl = ''
        if name == 'px' and re.fullmatch(r'[0-9a-f]{12}', str(q.get('k') or '')): f = px(win, q['k'])
        elif name == 'out':
            p = P(win, q.get('id')); r = next((r for r in (p or {}).get('R') or [] if str(r['v']) == str(q.get('v')) and r['st'] == 'ok'), None); f = Path(r['f']) if r and r.get('f') else None; dl = f.name if f and q.get('dl') == '1' else ''
        if f is None: win._ui_call.emit(lambda: win._phone_send(sock, '404 Not Found', 'not found'))
        else: win._web_send_file(sock, f, 'video/mp4', touch=False, dlname=dl)
    threading.Thread(target=work, daemon=True).start()
