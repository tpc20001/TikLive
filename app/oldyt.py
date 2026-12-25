"""📦 舊 YouTube 帳號整理（V1.5.77，使用者 12/25：另一支帳號有一萬多部以前手動傳的草稿，要慢慢收進來、不能影響現在的上傳）.

第一步（這一版）：連結舊帳號 → 讀清單 → 照檔名對主播和日期 → 先挑 3 部試「改成不公開」。
全部跟現在的上傳分開：自己的授權檔（yt_old_token.json）、自己的清單，不碰 yt_token.json、不碰上傳排隊。
只有使用者按「先試 3 部」才會改舊帳號上的影片，而且只改那 3 部、可以改回私人。
"""
import json, os, re, sys, threading, time, unicodedata, urllib.parse
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

TOK, LIST, TRY, PLAN = 'yt_old_token.json', 'yt_old_list.json', 'yt_old_try.json', 'yt_old_plan.json'
MARK = {'private': '私人', 'unlisted': '不公開', 'public': '公開'}


def G(win): return sys.modules[type(win).__module__].__dict__
def _p(win, nm): return Path(G(win)['PACKAGE_ROOT']) / '_DB_SSD' / nm


def _jl(win, nm, d):
    try: return json.loads(_p(win, nm).read_text(encoding='utf-8'))
    except Exception: return d


def _js(win, nm, o):
    p = _p(win, nm); p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp'); tp.write_text(json.dumps(o, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)


def S(win): return win.__dict__.setdefault('_oldyt', {'dev': None, 'run': '', 'msg': '', 'n': 0, 'tot': 0, 'lk': threading.Lock()})


# ---------- 連結（跟現在的帳號完全分開） ----------
def link(win):
    if win._hlp_role(): return {'ok': False, 'message': '請在 1060 的網頁上連結'}
    cl = win._yt_json('yt_client.json', {}); s = S(win)
    if not cl.get('id'): return {'ok': False, 'message': '還沒設定 YouTube 的用戶端（先在「YouTube 上傳」那頁設定好）'}
    A, _ = win._yt_urls(); c, j = win._yt_form(A + '/device/code', {'client_id': cl['id'], 'scope': 'https://www.googleapis.com/auth/youtube openid email'})
    if c != 200 or not j.get('device_code'): return {'ok': False, 'message': f"Google 拒絕：{j.get('error_description') or j.get('error') or c}"}
    dv = s['dev'] = {'code': j['device_code'], 'user_code': j.get('user_code'), 'url': j.get('verification_url') or j.get('verification_uri') or 'https://www.google.com/device',
                     'exp': time.time() + float(j.get('expires_in') or 1800), 'iv': max(5.0, float(j.get('interval') or 5)), 'msg': '等你在 google.com/device 輸入代碼…', 'on': True}
    threading.Thread(target=_poll, args=(win, dv, cl), name='TikLiveOldYtLink', daemon=True).start()
    return {'ok': True, 'message': '拿到代碼了'}


def _poll(win, dv, cl):
    s = S(win); A, Ap = win._yt_urls(); iv = dv['iv']
    try:
        while s.get('dev') is dv and time.time() < dv['exp'] and not G(win)['_app_closing']():
            time.sleep(iv)
            try: c, j = win._yt_form(A + '/token', {'client_id': cl.get('id', ''), 'client_secret': cl.get('secret', ''), 'device_code': dv['code'], 'grant_type': 'urn:ietf:params:oauth:grant-type:device_code'})
            except Exception: dv['msg'] = '網路不穩，繼續等…'; continue
            if c == 200 and j.get('refresh_token'):
                if s.get('dev') is not dv: return
                if j.get('scope') and 'auth/youtube' not in str(j['scope']): dv['msg'] = '✖ 沒有勾到「管理您的 YouTube 帳戶」：請再按一次連結，把那一項勾起來'; return
                tok = {'refresh': j['refresh_token'], 'access': j.get('access_token', ''), 'exp': time.time() + float(j.get('expires_in') or 3000) - 60, 'email': win._yt_jwt_email(j.get('id_token', '')), 't': round(time.time())}
                c2, _h, b = win._yt_http('GET', Ap + '/youtube/v3/channels?part=snippet,contentDetails,statistics&mine=true', headers={'Authorization': 'Bearer ' + tok['access']})
                it = (json.loads(b.decode('utf-8')).get('items') or [None])[0] if c2 == 200 else None
                if not it: dv['msg'] = '✖ 讀不到這個帳號的頻道，沒有連結' + (f'（{_err(b)}）' if c2 != 200 else ''); return
                M = win._yt_json('yt_token.json', {}) or {}                     # 選到現在上傳用的那個：不存（也不撤銷，撤銷會連現在的一起斷）
                if it['id'] == M.get('channel_id') or (not M.get('channel_id') and tok['email'] and tok['email'] == str(M.get('email') or '').lower()):
                    dv['msg'] = f"✖ 你選到的是現在上傳用的帳號（{(it.get('snippet') or {}).get('title', '')}）：沒有連結，請再按一次，選舊的那支"; return
                tok.update(channel=(it.get('snippet') or {}).get('title', ''), channel_id=it['id'], up=((it.get('contentDetails') or {}).get('relatedPlaylists') or {}).get('uploads', ''), vn=int((it.get('statistics') or {}).get('videoCount') or 0))
                old = _jl(win, TOK, {})
                if old.get('channel_id') and old['channel_id'] != it['id']:
                    for nm in (LIST, TRY, PLAN):
                        try: _p(win, nm).unlink()
                        except Exception: pass
                    s.pop('rows', None); s.pop('plan', None); s.pop('sum', None)
                _js(win, TOK, tok); dv['msg'] = f"✔ 已連結：{tok['channel']}"; win._wd_log('📦 舊 YouTube 帳號：連結好了'); return
            er = j.get('error', '')
            if er == 'authorization_pending': continue
            if er == 'slow_down': iv += 5; continue
            dv['msg'] = '✖ 沒有連結：' + str(j.get('error_description') or er or c) + ('（要先在 Google Cloud 的「測試使用者」加上這個帳號）' if er == 'access_denied' else ''); return
        if s.get('dev') is dv: dv['msg'] = '代碼過期了，請再按一次連結'
    except Exception as ex: dv['msg'] = f'✖ 沒有連結：{type(ex).__name__}'
    finally: dv['on'] = False


def unlink(win):
    S(win)['dev'] = None
    try: _p(win, TOK).unlink()                                                  # 只刪這台的授權檔，不跟 Google 撤銷：同一個 Google 帳號下撤銷會連現在上傳的一起斷
    except FileNotFoundError: pass
    return {'ok': True, 'message': '已取消連結（清單留著；現在的上傳不受影響）'}


def access(win):
    tok = _jl(win, TOK, {})
    if not tok.get('refresh'): raise RuntimeError('還沒連結舊帳號')
    if tok.get('access') and time.time() < float(tok.get('exp') or 0): return tok['access']
    cl = win._yt_json('yt_client.json', {}); A, _ = win._yt_urls()
    c, j = win._yt_form(A + '/token', {'client_id': cl.get('id', ''), 'client_secret': cl.get('secret', ''), 'refresh_token': tok['refresh'], 'grant_type': 'refresh_token'})
    if c != 200 or not j.get('access_token'): raise RuntimeError('舊帳號的授權過期了，請重新連結')
    tok.update(access=j['access_token'], exp=time.time() + float(j.get('expires_in') or 3000) - 60)
    if _p(win, TOK).exists(): _js(win, TOK, tok)
    return tok['access']


def _err(b):
    try: e = json.loads(b.decode('utf-8'))['error']; return str((e.get('errors') or [{}])[0].get('reason') or e.get('message') or '')[:120]
    except Exception: return ''


def api(win, m, path, q, body=None):
    _, Ap = win._yt_urls(); h = {'Authorization': 'Bearer ' + access(win)}
    if body is not None: h['Content-Type'] = 'application/json; charset=UTF-8'
    c, _h, b = win._yt_http(m, Ap + '/youtube/v3/' + path + '?' + urllib.parse.urlencode(q), json.dumps(body).encode('utf-8') if body is not None else None, h)
    if c == 200: return json.loads(b.decode('utf-8') or '{}')
    e = _err(b); raise RuntimeError('YouTube 今天的查詢額度用完了，明天下午再按一次' if 'quota' in e.lower() else f'YouTube 回 {c}：{e}')


# ---------- 讀清單 ----------
def _dur(t):
    m = re.match(r'P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$', str(t or '')); return sum(int(x or 0) * k for x, k in zip(m.groups(), (86400, 3600, 60, 1))) if m else 0


def _start(win, why, fn):
    s = S(win)
    with s['lk']:
        if s['run']: return {'ok': False, 'message': f'正在{s["run"]}，等它做完'}
        s.update(run=why, msg='', n=0, tot=0)
    def go():
        try: s['msg'] = fn() or ''
        except Exception as ex: s['msg'] = '✖ ' + (str(ex) if isinstance(ex, RuntimeError) else f'{type(ex).__name__}（網路不穩？再按一次）')
        finally: s['run'] = ''
    threading.Thread(target=go, name='TikLiveOldYt', daemon=True).start(); return {'ok': True, 'message': f'開始{why}'}


def _read(win):
    s = S(win); tok = _jl(win, TOK, {}); up = tok.get('up')
    if not up: raise RuntimeError('還沒連結舊帳號')
    pg = ''; ids = []; seen = set(); s['tot'] = tok.get('vn') or 0
    rows = []; fd_ = ',fileDetails'
    while True:
        j = api(win, 'GET', 'playlistItems', {'part': 'contentDetails', 'playlistId': up, 'maxResults': 50, **({'pageToken': pg} if pg else {})})
        s['tot'] = max(s['tot'], int((j.get('pageInfo') or {}).get('totalResults') or 0)); L = [x['contentDetails']['videoId'] for x in j.get('items') or [] if x['contentDetails']['videoId'] not in seen]; seen.update(L)
        if L:
            try: k = api(win, 'GET', 'videos', {'part': 'snippet,status,contentDetails' + fd_, 'id': ','.join(L)})
            except RuntimeError as ex:
                if '額度' in str(ex) or not fd_ or 'YouTube 回 4' not in str(ex): raise
                fd_ = ''; k = api(win, 'GET', 'videos', {'part': 'snippet,status,contentDetails', 'id': ','.join(L)})      # 不給看原檔名的話，用標題就好
            for v in k.get('items') or []:
                sn, st, cd, fd = v.get('snippet') or {}, v.get('status') or {}, v.get('contentDetails') or {}, v.get('fileDetails') or {}
                rows.append({'v': v['id'], 't': sn.get('title') or '', 'f': fd.get('fileName') or '', 'z': int(fd.get('fileSize') or 0), 'd': _dur(cd.get('duration')), 'p': st.get('privacyStatus') or '', 's': st.get('uploadStatus') or '', 'a': str(sn.get('publishedAt') or '')[:10]})
        s['n'] = len(rows); pg = j.get('nextPageToken') or ''
        if not pg: break
        if G(win)['_app_closing'](): raise RuntimeError('程式要關了，下次再讀')
        time.sleep(0.4)                                                         # 慢慢讀，不搶現在的上傳
    match(win, rows); _js(win, LIST, {'t': round(time.time()), 'ch': tok.get('channel_id'), 'rows': rows}); s['rows'] = rows; s.pop('sum', None); s.pop('plan', None)
    return f'✔ 讀到 {len(rows)} 部'


def rows(win):
    s = S(win)
    if s.get('rows') is None: s['rows'] = _jl(win, LIST, {}).get('rows') or []
    return s['rows']


# ---------- 照檔名對主播、日期 ----------
_DT = re.compile(r'(?<!\d)(20[12]\d)\s*[-_./年 ]\s*(1[0-2]|0?[1-9])\s*[-_./月 ]\s*(3[01]|[12]\d|0?[1-9])\s*日?(?!\d)(?:[\sT_\-]*(2[0-3]|[01]?\d)[-:_.時點h ]?([0-5]\d)(?:[-:_.分m ]?([0-5]\d))?(?!\d))?')
_D2 = re.compile(r'(?<!\d)(2[0-9]) (0[1-9]|1[0-2]) (3[01]|[12]\d|0[1-9]) ([01]\d|2[0-3]) ([0-5]\d) ([0-5]\d)(?!\d)')   # V1.5.78 早期的「24 09 10 00 35 40」
_D8 = re.compile(r'(?<!\d)(20[12]\d)(0[1-9]|1[0-2])(3[01]|[12]\d|0[1-9])(?:[\sT_\-]*([01]\d|2[0-3])[-:_.]?([0-5]\d)(?:[-:_.]?([0-5]\d))?)?(?!\d)')


def when(tx):
    """檔名裡的日期 → (秒, 有沒有時間)；沒有＝(0, False)."""
    for R in (_D8, _DT, _D2):
        for m in R.finditer(tx):
            y, mo, d, h, mi, se = m.groups()
            try: return round(datetime(int(y) + (2000 if int(y) < 100 else 0), int(mo), int(d), int(h or 0), int(mi or 0), int(se or 0)).timestamp()), h is not None
            except ValueError: continue
    return 0, False


def norm(x): return ''.join(c for c in unicodedata.normalize('NFKC', str(x or '')).casefold() if c.isalnum())


def names(win):
    """帳號 {小寫: 帳號}、名字 {整理過的名字: {帳號}}：現在的主播＋以前每一場記的名字＋合併過的舊帳號."""
    A = {}; N = defaultdict(set)
    def add(u, *nm):
        for x in nm:
            k = norm(x)
            if len(k) >= (2 if any(ord(c) > 0x2e80 for c in k) else 4) and not k.isdigit(): N[k].add(u)
    for u, n in dict(getattr(win, 'streamer_names', {}) or {}).items(): A[str(u).casefold()] = str(u); add(str(u), n)
    for u, n in win._web_db('SELECT DISTINCT username, streamer_name FROM sessions'):
        if u: u = A.setdefault(str(u).casefold(), str(u)); add(u, n)
    for x in G(win)['_side_module']('hostmerge').load(win):
        if x.get('st') == 'ok': u = A.get(str(x['new']).casefold(), x['new']); A[str(x['old']).casefold()] = u; add(u, x.get('oname'))
    K = defaultdict(set)                                                         # V1.5.78 名字開頭一樣（「安玥 …」對「安玥🦚Ann」）；兩位都一樣就不猜
    for u, n in dict(getattr(win, 'streamer_names', {}) or {}).items():
        if key(n): K[key(n)].add(str(u))
    return A, N, K


def who(tx, A, NL, K=None):
    """→ (帳號, 怎麼對到的)；對到兩位以上＝('', 'many')."""
    for tk in re.findall(r'[a-z0-9_.]+', tx.casefold()):
        ps = tk.strip('.').split('_')
        for a in range(len(ps)):
            for b in range(len(ps), a, -1):
                k = '_'.join(ps[a:b])
                for z in (k, k.rsplit('.', 1)[0]):
                    if len(z) >= 4 and not z.isdigit() and z in A: return A[z], 'acc'
    n = norm(tx); best = 0; U = set()
    for k, us in NL:
        if len(k) < best: break
        if k in n: best = len(k); U |= us
    if not U and K: U = K.get(key(tx)) or set()
    return (next(iter(U)), 'name') if len(U) == 1 else ('', 'many' if U else '')


def key(tx):
    """名字開頭那一段（拿掉 D／F 這種單個字母的記號、表情、數字）：「D 小魚同學🐟1024 別滑啦」＝「小魚同學」."""
    for w in _D2.sub(' ', _DT.sub(' ', _D8.sub(' ', str(tx or '')))).split():
        k = ''.join(c for c in norm(w) if not c.isdigit())
        if len(k) >= 2: return k
    return ''


def rest(tx):
    """拿掉日期、編號、副檔名之後剩下的字（對不到的照這個分堆）."""
    x = _D8.sub(' ', re.sub(r'\.(mp4|mkv|flv|mov|ts|avi|webm)$', '', tx, flags=re.I)); x = _D2.sub(' ', _DT.sub(' ', x))
    x = re.sub(r'[#＃(（\[]?\d+[)）\]]?', ' ', x); return re.sub(r'[\s_\-.,~|()（）\[\]【】]+', ' ', x).strip()[:40] or '（只有數字）'


def match(win, L):
    A, N, K = names(win); NL = sorted(N.items(), key=lambda x: -len(x[0])); SE = defaultdict(list)
    for sid, u, e, sa in win._web_db('SELECT id, username, live_start_epoch, started_at FROM sessions'):
        try: SE[str(u)].append((float(e) if e else datetime.fromisoformat(str(sa)).timestamp(), int(sid)))
        except Exception: pass
    for i, r in enumerate(L):
        T = [x for x in (r['f'], r['t']) if x]; u = ''; how = ''
        for x in T:
            u, h = who(x, A, NL, K); how = how or h
            if u: how = h; break
        r['u'], r['how'] = u, how; r['w'], r['h'] = 0, 0
        for x in T:
            w, h = when(x)
            if w: r['w'], r['h'] = w, int(h); break
        r['g'] = '' if u else (key(T[0]) or rest(T[0]) if T else '（沒有名字）')
        r['x'] = next((s for t, s in SE.get(u, ()) if abs(t - r['w']) <= 900), 0) if u and r['h'] else 0    # 前後 15 分鐘內這邊已經有一場
        if i % 200 == 199: time.sleep(0.02)
    return L


def rematch(win):
    L = [dict(x) for x in rows(win)]
    if not L: raise RuntimeError('還沒有清單')
    match(win, L); d = _jl(win, LIST, {}); d['rows'] = L; _js(win, LIST, d); S(win)['rows'] = L; S(win).pop('sum', None); S(win).pop('plan', None); return '✔ 重新對過了'


# ---------- 先試 3 部 ----------
def _state(win, v):
    it = (api(win, 'GET', 'videos', {'part': 'status', 'id': v}).get('items') or [None])[0]
    return (it or {}).get('status')


def _open(win, v):
    """不登入看不看得到（3060 能不能抓就看這個）."""
    try: c, _h, _b = win._yt_http('GET', 'https://www.youtube.com/oembed?format=json&url=' + urllib.parse.quote('https://www.youtube.com/watch?v=' + v, safe=''), timeout=20); return c == 200
    except Exception: return None


def _priv(win, v, want):
    st = _state(win, v)
    if not st: return '找不到這部'
    body = {'id': v, 'status': {'privacyStatus': want, 'selfDeclaredMadeForKids': False, **{k: st[k] for k in ('embeddable', 'license', 'publicStatsViewable') if k in st}}}
    api(win, 'PUT', 'videos', {'part': 'status'}, body); time.sleep(3); st = _state(win, v) or {}
    return '' if st.get('privacyStatus') == want else f"YouTube 說好了，但還是「{MARK.get(st.get('privacyStatus'), '?')}」"


def _try(win, one=''):
    T = _jl(win, TRY, []); done = {x['v'] for x in T}; s = S(win)
    C = sorted((r for r in rows(win) if r['p'] == 'private' and r['v'] not in done and r['s'] in ('processed', 'uploaded') and r['d'] >= 60), key=lambda r: (r['s'] != 'processed', r['d']))[:3]
    if one: C = [r for r in rows(win) if r['v'] == one and r['p'] == 'private']; T = [x for x in T if x['v'] != one]      # V1.5.84 自己挑一部（Studio 上寫「草稿」的）
    if not C: raise RuntimeError('沒有可以試的（要先讀清單，而且要有私人或草稿的影片）')
    s['tot'] = len(C)
    for r in C:
        x = {'v': r['v'], 't': r['t'] or r['f'], 'd': r['d'], 'at': round(time.time())}
        try: e = _priv(win, r['v'], 'unlisted')
        except RuntimeError as ex: e = str(ex)
        x['ok'] = int(not e); x['msg'] = e
        if not e: time.sleep(5); x['open'] = _open(win, r['v']); r['p'] = 'unlisted'
        T.append(x); _js(win, TRY, T); s['n'] += 1
        if '額度' in e: break
        time.sleep(5)
    s.pop('sum', None); s.pop('plan', None); k = sum(x['ok'] for x in T[-s['n']:]); win._wd_log(f"📦 舊 YouTube 帳號：試改不公開 {s['n']} 部，成功 {k} 部")
    return f"試了 {s['n']} 部，成功 {k} 部"


def _back(win):
    T = _jl(win, TRY, []); s = S(win); L = [x for x in T if x.get('ok') and not x.get('back')]; s['tot'] = len(L); bad = 0
    if not L: raise RuntimeError('沒有要改回去的')
    R = {r['v']: r for r in rows(win)}
    for x in L:
        try: e = _priv(win, x['v'], 'private')
        except RuntimeError as ex: e = str(ex)
        if e: bad += 1; x['msg'] = '改回去沒成功：' + e
        else:
            x['back'] = 1; x['msg'] = ''
            if x['v'] in R: R[x['v']]['p'] = 'private'
        _js(win, TRY, T); s['n'] += 1; time.sleep(2)
    s.pop('sum', None); s.pop('plan', None); return f'改回私人 {len(L) - bad} 部' + (f'，{bad} 部沒成功' if bad else '')


# ---------- V1.5.84 排順序（使用者 12/26：一萬多部、四百多位主播全部排好，照順序做） ----------
def _todo(L):
    """→ (要做的, 不用做的 {原因: 幾部})：上傳失敗的、這邊已經有的、同一個檔傳了兩次的不排."""
    A = []; N = Counter(); seen = set()
    for r in L:
        if r['s'] not in ('processed', 'uploaded') or not r['d']: N['bad'] += 1; continue
        if r['x']: N['have'] += 1; continue
        k = (norm(r['f'] or r['t']), r['d'], r['z'])
        if k[0] and r['z'] and k in seen: N['twice'] += 1; continue
        seen.add(k); A.append(r)
    return A, dict(N)


def plan(win):
    """一位一位排：你指定最前面的 → 照等級（跟主播清單同一個順序）→ 沒分等級 → 不在清單上的 → 對不到的；同一段裡部數多的先. 跳過的放最後、不算. 同一位裡新的先."""
    s = S(win)
    if s.get('plan'): return s['plan']
    c = _jl(win, PLAN, {}); top = {k: i for i, k in enumerate(c.get('top') or [])}; skip = set(c.get('skip') or []); NM = dict(getattr(win, 'streamer_names', {}) or {})
    GR = win._rv_grades() or {}; GO = {x['k']: i for i, x in enumerate(win._rv_gdefs())}; A, no = _todo(rows(win)); D = {}
    for r in A:
        k = 'u:' + r['u'] if r['u'] else 'g:' + r['g']; z = D.setdefault(k, {'k': k, 'u': r['u'], 'name': NM.get(r['u'], r['u']) if r['u'] else r['g'], 'on': int(r['u'] in NM), 'n': 0, 'h': 0, 'b': 0}); z['n'] += 1; z['h'] += r['d']; z['b'] += r['z']
    for z in D.values():
        z['g'] = str((GR.get(z['u']) or {}).get('g') or '') if z['on'] else ''; z['top'] = int(z['k'] in top); z['skip'] = int(z['k'] in skip); z['h'] = round(z['h'] / 3600, 1)
    P = sorted(D.values(), key=lambda z: (z['skip'], 0 if z['top'] else 1, top.get(z['k'], 0), 0 if z['on'] else 1 if z['u'] else 2, GO.get(z['g'], 98), -z['n'], z['name']))
    go = [z for z in P if not z['skip']]; o = s['plan'] = {'P': P, 'n': sum(z['n'] for z in go), 'h': round(sum(z['h'] for z in go)), 'b': sum(z['b'] for z in go), 'who': len(go), 'no': no}; return o


def queue(win):
    """照上面的順序，一部一部排出來（之後下載照這個拿）."""
    R = {z['k']: i for i, z in enumerate(plan(win)['P']) if not z['skip']}; key_ = lambda r: 'u:' + r['u'] if r['u'] else 'g:' + r['g']
    return sorted((r for r in _todo(rows(win))[0] if key_(r) in R), key=lambda r: (R[key_(r)], -(r['w'] or 0), r['v']))


def order(win, op, k):
    if not re.match(r'[ug]:.', k): return {'ok': False, 'message': '不認得這一位'}
    s = S(win)
    with s['lk']:
        c = _jl(win, PLAN, {}); T = [x for x in c.get('top') or [] if x != k]; K = [x for x in c.get('skip') or [] if x != k]
        if op == 'top': T.insert(0, k)
        elif op == 'skip': K.append(k)
        _js(win, PLAN, {'top': T, 'skip': K}); s.pop('plan', None)
    return {'ok': True, 'message': {'top': '排到最前面了', 'skip': '這一位先不做', 'norm': '照原本的順序'}[op]}


# ---------- 給畫面 ----------
def summary(win):
    s = S(win)
    if s.get('sum'): return s['sum']
    L = rows(win); NM = dict(getattr(win, 'streamer_names', {}) or {}); U = defaultdict(lambda: [0, 0, 0, 0, 0]); X = Counter(); XB = Counter()
    for r in L:
        if r['u']:
            z = U[r['u']]; z[0] += 1; z[1] += r['z']
            if r['w']: z[2] = min(z[2] or r['w'], r['w']); z[3] = max(z[3], r['w'])
            z[4] += bool(r['x'])
        else: X[r['g']] += 1; XB[r['g']] += r['z']
    o = {'n': len(L), 'b': sum(r['z'] for r in L), 'h': round(sum(r['d'] for r in L) / 3600), 'nz': sum(1 for r in L if r['z']), 'p': dict(Counter(r['p'] for r in L)), 'bad': sum(1 for r in L if r['s'] not in ('processed', 'uploaded')),
         'hit': sum(z[0] for z in U.values()), 'nd': sum(1 for r in L if not r['w']), 'dup': sum(1 for r in L if r['x']), 'many': sum(1 for r in L if r['how'] == 'many'),
         'U': [{'u': u, 'name': NM.get(u, u), 'on': int(u in NM), 'n': z[0], 'b': z[1], 'a': z[2], 'z': z[3], 'x': z[4]} for u, z in sorted(U.items(), key=lambda x: -x[1][0])],
         'X': [{'g': g, 'n': n, 'b': XB[g]} for g, n in X.most_common(300)], 'xn': len(X)}
    s['sum'] = o; return o


def info(win):
    if win._hlp_role(): return {'ok': True, 'helper': 1}
    s = S(win); tok = _jl(win, TOK, {}); d = s.get('dev')
    return {'ok': True, 'linked': bool(tok.get('refresh')), 'ch': tok.get('channel', ''), 'vn': tok.get('vn', 0), 'main': (win._yt_json('yt_token.json', {}) or {}).get('channel', ''), 'client': bool(win._yt_json('yt_client.json', {}).get('id')),
            'dev': {k: d.get(k) for k in ('user_code', 'url', 'exp', 'msg', 'on')} if d else None, 'run': s['run'], 'msg': s['msg'], 'k': s['n'], 'tot': s['tot'], 't': _mt(win), 'sum': summary(win) if rows(win) else None, 'plan': plan(win) if rows(win) else None, 'try': _jl(win, TRY, [])[-12:]}


def _mt(win):
    try: return round(_p(win, LIST).stat().st_mtime)
    except Exception: return 0


def some(win, u, g):
    L = [r for r in rows(win) if (r['u'] == u if u else not r['u'] and r['g'] == g)]; L.sort(key=lambda r: -(r['w'] or 0))
    return {'ok': True, 'n': len(L), 'L': [{k: r[k] for k in ('v', 't', 'f', 'z', 'd', 'p', 'w', 'h', 'x', 'a')} for r in L[:200]]}


def do(win, op, d=None):
    if win._hlp_role(): return {'ok': False, 'message': '請在 1060 的網頁上按'}
    if op == 'link': return link(win)
    if op == 'unlink': return {'ok': False, 'message': '正在忙，等它做完'} if S(win)['run'] else unlink(win)
    if op == 'read': return _start(win, '讀清單', lambda: _read(win))
    if op == 'match': return _start(win, '重新對主播', lambda: rematch(win))
    if op in ('top', 'skip', 'norm'): return order(win, op, str((d or {}).get('k') or '')[:200])
    if op == 'try1':
        v = str((d or {}).get('v') or ''); return _start(win, '試這一部', lambda: _try(win, v)) if re.fullmatch(r'[\w-]{11}', v) else {'ok': False, 'message': '不認得這一部'}
    if op == 'try': return _start(win, '試 3 部', lambda: _try(win))
    if op == 'back': return _start(win, '改回私人', lambda: _back(win))
    return {'ok': False, 'message': '不認得'}
