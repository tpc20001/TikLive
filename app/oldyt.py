"""📦 舊 YouTube 帳號整理（V1.5.77，使用者 12/25：另一支帳號有一萬多部以前手動傳的草稿，要慢慢收進來、不能影響現在的上傳）.

第一步（這一版）：連結舊帳號 → 讀清單 → 照檔名對主播和日期 → 先挑 3 部試「改成不公開」。
全部跟現在的上傳分開：自己的授權檔（yt_old_token.json）、自己的清單，不碰 yt_token.json、不碰上傳排隊。
只有使用者按「先試 3 部」才會改舊帳號上的影片，而且只改那 3 部、可以改回私人。
"""
import bisect, json, os, re, sys, threading, time, unicodedata, urllib.parse
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

TOK, LIST, TRY, PLAN, WHO = 'yt_old_token.json', 'yt_old_list.json', 'yt_old_try.json', 'yt_old_plan.json', 'yt_old_who.json'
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
                    for nm in (LIST, TRY, PLAN, WHO, SPL, DATE):
                        try: _p(win, nm).unlink()
                        except Exception: pass
                    s.pop('rows', None); s.pop('plan', None); s.pop('sum', None); s.pop('sp', None); s.pop('date', None)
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
    if c in (200, 204): return json.loads(b.decode('utf-8') or '{}')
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


DATE = 'yt_old_date.json'


def _dates(win, L):
    """V1.6.08 看不出開播時間的：①使用者填過的 ②檔名只有日期、那位那天又沒有別的場次 → 照檔名的順序排成那一天的一場（時間不準，從 0 點算）."""
    s = S(win); D = s.get('date')
    if D is None: D = s['date'] = _jl(win, DATE, {}) or {}
    for r in L:
        if isinstance(D.get(r['v']), (int, float)): r['w'], r['h'], r['x'] = D[r['v']], 1, 0
    T = defaultdict(list); H = set()
    for r in L:
        if r['w']:
            k = (r['u'] or r['g'], datetime.fromtimestamp(r['w']).strftime('%Y%m%d'))
            if r['h'] and not r.get('dd'): H.add(k)
            elif not r['h']: T[k].append(r)
    for k, A in T.items():
        if k in H or not k[0] or sum(r['d'] + 1 for r in A) > 86000: continue
        t = datetime.fromtimestamp(A[0]['w']).replace(hour=0, minute=0, second=0).timestamp()
        for r in sorted(A, key=lambda r: (r['f'] or r['t'], r['v'])): r['w'], r['h'], r['dd'] = round(t), 1, 1; t += r['d'] + 1
    return L


def rows(win):
    s = S(win)
    if s.get('rows') is None: s['rows'] = _jl(win, LIST, {}).get('rows') or []
    C = G(win)['_side_module']('oldsc').load(win)['rows']; z = s.get('all')         # V1.6.11 ✂ SortCut 那批放前面（同一個檔兩邊都有的：留 3060 本機那份）
    if not z or z[0] is not s['rows'] or z[1] is not C: s['all'] = z = (s['rows'], C, C + s['rows'] if C else s['rows']); s['dtd'] = None
    if s.get('dtd') is not z[2]: s['dtd'] = _dates(win, z[2])
    return z[2]


def date_set(win, v, t):
    """使用者填一部的開播時間（t＝「2025-01-28T02:53」；skip＝不管它了）."""
    if not any(r['v'] == v for r in rows(win)): return {'ok': False, 'message': '不認得這一部'}
    if t != 'skip':
        try: t = round(datetime.strptime(str(t)[:16], '%Y-%m-%dT%H:%M').timestamp())
        except ValueError: return {'ok': False, 'message': '日期和時間都要填'}
        if not 1.4e9 < t < time.time(): return {'ok': False, 'message': '日期不對'}
    s = S(win)
    with s['lk']: s['date'][v] = t; _js(win, DATE, s['date']); s.pop('dtd', None); s.pop('plan', None); s.pop('sum', None)
    return {'ok': True, 'message': '跳過這部' if t == 'skip' else '記好了'}


def nodate(win):
    rows(win); D = S(win).get('date') or {}; return [{'v': r['v'], 'f': r['f'] or r['t'], 'nm': r['u'] or r['g'], 'd': r['d'], 'a': r['a'], 'w': r['w']} for r in rows(win) if not r['h'] and r['v'] not in D]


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
    match(win, L); C = [r for r in L if r.get('src') == 'sc']; L = [r for r in L if r.get('src') != 'sc']; SC = G(win)['_side_module']('oldsc')
    if C: SC.put(win, dict(SC.load(win), rows=C))
    if L: d = _jl(win, LIST, {}); d['rows'] = L; _js(win, LIST, d); S(win)['rows'] = L
    [S(win).pop(k, None) for k in ('all', 'sum', 'plan')]; return '✔ 重新對過了'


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


# ---------- V1.5.84 排順序；V1.5.86 一位一位核對（使用者 12/26：「一對一核對，全權讓我做：並入、新增、排除；並入的才開始做」） ----------
SPL = 'yt_old_split.json'


def _sp(win):
    """使用者自己拆出去的（V1.6.04）：{影片編號: 哪一位的名字}."""
    s = S(win)
    if s.get('sp') is None: s['sp'] = _jl(win, SPL, {}) or {}
    return s['sp']


def _k(r, SP): return 's:' + SP[r['v']] if r['v'] in SP else 'u:' + r['u'] if r['u'] else 'g:' + r['g']


def split(win, vs, name):
    """一堆裡面其實有好幾位（例如名字都有「公主」）→ 使用者勾的那些分成另一位. 只記下來，YouTube 上的影片不動；不自動猜."""
    s = S(win); name = re.sub(r'\s+', ' ', str(name or '')).strip()[:40]; ok = {r['v'] for r in rows(win)}; V = [str(v) for v in (vs if isinstance(vs, list) else [])[:5000] if str(v) in ok]
    if not name: return {'ok': False, 'message': '先打這一位的名字'}
    if not V: return {'ok': False, 'message': '先勾要分出去的影片'}
    with s['lk']: d = dict(_sp(win)); d.update({v: name for v in V}); _js(win, SPL, d); s['sp'] = d; s.pop('plan', None)
    return {'ok': True, 'message': f'{len(V)} 部分成「{name}」', 'k': 's:' + name}


def unsplit(win, k):
    """整堆放回原本的地方."""
    s = S(win); n = k[2:]
    with s['lk']:
        d = dict(_sp(win)); V = [v for v, x in d.items() if x == n]
        if not k.startswith('s:') or not V: return {'ok': False, 'message': '這一堆不是拆出來的'}
        for v in V: d.pop(v)
        W = _jl(win, WHO, {}); W.pop(k, None); _js(win, WHO, W); _js(win, SPL, d); s['sp'] = d; s.pop('plan', None)
    return {'ok': True, 'message': f'{len(V)} 部放回原本那一堆'}


def _dup(win, L):
    """同一個檔傳了兩次（檔名、長度、大小都一樣）→ {多的那部的編號}. 清單沒變就不重算."""
    s = S(win)
    if s.get('dupv') and s['dupv'][0] is L: return s['dupv'][1]
    seen = set(); D = set(); st = lambda r: norm(re.sub(r'(\.(mp4|mov|m4v|mkv|webm|avi|ts))+$', '', (r['f'] or r['t']).strip(), flags=re.I)); SC = {(st(r), r['d'] + i) for r in L if r.get('src') == 'sc' for i in (-2, -1, 0, 1, 2)}
    for r in L:
        if SC and r.get('src') != 'sc' and r['d'] and (st(r), r['d']) in SC: D.add(r['v']); continue      # V1.6.11 SortCut 那批裡有同一個檔（名字一樣、長度差 2 秒內）→ 做本機那份
        if not r['z'] or r['s'] not in ('processed', 'uploaded') or not r['d']: continue
        k = (norm(r['f'] or r['t']), r['z'])
        if not k[0]: continue
        if k in seen: D.add(r['v'])
        else: seen.add(k)
    s['dupv'] = (L, D); return D


def _have(win):
    """{主播: [(開始, 結束, 場次)…]（排好）}；五分鐘內用同一份."""
    s = S(win); c = s.get('have')
    if c and time.time() - c[0] < 300: return c[1]
    D = defaultdict(list)
    def ts(x):
        try: return datetime.fromisoformat(str(x)).timestamp()
        except Exception: return 0.0
    R = win._web_db('SELECT id, username, live_start_epoch, started_at, ended_at FROM sessions')
    if not R and c and c[1]: s['have'] = (time.time() - 240, c[1]); return c[1]      # V1.6.13 資料庫剛好在忙、讀不到：用上次的（一分鐘後再讀），不能當成「這邊一場都沒有」
    for sid, u, e, sa, ea in R:
        a = float(e or 0) or ts(sa); b = ts(ea)
        if a: D[str(u)].append((a, max(a, b), int(sid)))
    for v in D.values(): v.sort()
    s['have'] = (time.time(), D); return D


def _near(T, w, d=0):
    """這邊有沒有這一場：開播時間差 15 分鐘內；或（V1.6.03）舊的那一段八成以上落在這邊某一場的時間裡（被切成好幾段的後半段）. 回場次編號，沒有＝0."""
    i = bisect.bisect_left(T, (w - 900,))
    if i < len(T) and T[i][0] <= w + 900: return T[i][2]
    for a, b, sid in reversed(T[max(0, i - 4):i]):
        if d and b - a < 36 * 3600 and min(b + 300, w + d) - w >= .8 * d: return sid
    return 0


def hid(win, name):
    """「新增」的主播在這邊的帳號：h_＋名字算出來的 8 碼（同一個名字永遠一樣）；之後被合併到真的帳號 → 就是那個帳號."""
    import hashlib
    u = 'h_' + hashlib.sha1(norm(name).encode('utf-8') or str(name).encode('utf-8')).hexdigest()[:8]
    try: M = {str(x['old']): str(x['new']) for x in G(win)['_side_module']('hostmerge').load(win) if x.get('st') == 'ok'}
    except Exception: M = {}
    for _ in range(5):
        if u not in M: break
        u = M[u]
    return u


def plan(win, wait=90):
    s = S(win)
    if s.get('plan'): return s['plan']
    lk = s.setdefault('plk', threading.Lock())                                  # 好幾個畫面同時問：只算一次
    if not lk.acquire(timeout=wait): raise RuntimeError('主播核對表還在算，等一下再試')      # V1.6.13 不會無限等下去
    try:
        if s.get('plan'): return s['plan']
        t0 = time.time(); o = _plan(win); dt = time.time() - t0
        if dt > 8 and time.time() - float(s.get('slowt') or 0) > 600: s['slowt'] = time.time(); win._wd_log(f"📦 D15：主播核對表算了 {dt:.0f} 秒（{len(o['P'])} 堆）")
        return o
    finally: lk.release()


def plan_now(win):
    """V1.6.13 不等、不算：算好的就給，沒有回 None、順便叫背景去算. 畫面執行緒、效能調度回報、首頁那一行都用這個（以前直接算，主程式會跟著卡住）."""
    p = S(win).get('plan')
    if p: return p
    try: heavy(win, 0)
    except Exception: pass
    return None


def _plan(win):
    """每一堆（同一個名字的影片）現在是什麼狀態、排第幾. 並入／新增的才做：你排最前面的 → 照等級 → 新增的；同一位的幾堆放一起."""
    s = S(win)
    if s.get('plan'): return s['plan']
    c = _jl(win, PLAN, {}); top = {k: i for i, k in enumerate(c.get('top') or [])}; W = _jl(win, WHO, {}); NM = dict(getattr(win, 'streamer_names', {}) or {}); L = rows(win); DP = _dup(win, L); HV = _have(win); LF = []
    GR = win._rv_grades() or {}; GO = {x['k']: i for i, x in enumerate(win._rv_gdefs())}; D = {}; no = Counter(); Q = defaultdict(list); H_ = s['hv'] = []
    SP = _sp(win)
    for r in L:
        k = _k(r, SP); z = D.get(k); sp = k[0] == 's'
        if z is None:
            w = W.get(k) or {}; st = w.get('to') or ''; to = w.get('u') or '' if st == 'join' else ''
            z = D[k] = {'k': k, 'u': '' if sp else r['u'], 'name': k[2:] if sp else NM.get(r['u'], r['u']) if r['u'] else r['g'], 'on': int(not sp and r['u'] in NM), 'sp': int(sp), 'n': 0, 'h': 0, 'b': 0, 'all': 0, 'a': 0, 'z': 0, 'st': st, 'to': to, 'tn': NM.get(to, to) if st == 'join' else (w.get('name') or '') if st in ('new', 'life') else '', 'top': int(k in top)}
            if st == 'new': z['to'] = to = hid(win, z['tn'])
            z['g'] = str((GR.get(to) or {}).get('g') or ('H' if to.startswith('h_') else '')) if to else ''
        z['all'] += 1
        if r['w']: z['a'] = min(z['a'] or r['w'], r['w']); z['z'] = max(z['z'], r['w'])
        if r['s'] not in ('processed', 'uploaded') or not r['d']: no['bad'] += 1; continue
        if z['st'] == 'life': z['n'] += 1; z['h'] += r['d']; z['b'] += r['z']
        if z['st'] == 'life':
            if r.get('src') != 'sc': LF.append(dict(r, cat=z['tn']))            # 本機的本來就在 3060，不用下載
            continue      # V1.6.05 🏠 生活：只下載，不比重複、不算場次
        if r['v'] in DP: no['twice'] += 1; continue
        u = z['to'] or ('' if sp else r['u'])
        d0_ = datetime.fromtimestamp(r['w']).replace(hour=0, minute=0, second=0).timestamp() if r.get('dd') and u else 0
        if d0_ and any(a < d0_ + 86400 and b > d0_ for a, b, _s in HV.get(u, ())): no['day'] += 1; continue      # V1.6.08 只有日期、那天這邊已經有場次：可能是同一場，也可能不是 → 不做、也不算重疊（不會進可以刪的清單）
        sd = _near(HV.get(u, ()), r['w'], r['d']) if u and r['h'] and not r.get('dd') else 0
        if sd: no['have'] += 1; H_.append((r['v'], sd, u, r['w'], r['d'])); continue      # 這邊已經有那一場
        z['n'] += 1; z['h'] += r['d']; z['b'] += r['z']; Q[k].append(r)
    OR_ = G(win)['_side_module']('oldrun')
    for k, z in D.items(): L_ = Q.get(k, ()); z['m'] = len(OR_.groups([dict(r, to=k) for r in L_])) + sum(1 for r in L_ if not r['h'])      # V1.5.90 合起來大約幾場
    T = defaultdict(lambda: [0, 999])
    for z in D.values():
        t = z['to'] or z['tn'] or z['k']; T[t][0] += z['n']; T[t][1] = min(T[t][1], top.get(z['k'], 999)); z['h'] = round(z['h'] / 3600, 1)
    def od(z): t = z['to'] or z['tn'] or z['k']; return ({'join': 0, 'new': 0, '': 1, 'life': 2, 'out': 3}[z['st']], T[t][1], GO.get(z['g'], 98), -T[t][0], t, -z['n'], z['name'])
    P = sorted(D.values(), key=od); go = [z for z in P if z['st'] in ('join', 'new')]; C = {k: [sum(1 for z in P if z['st'] == k), sum(z['all'] for z in P if z['st'] == k)] for k in ('', 'join', 'new', 'life', 'out')}
    s['Q'] = Q; s['life'] = LF; o = s['plan'] = {'P': P, 'n': sum(z['n'] for z in go), 'h': round(sum(z['h'] for z in go)), 'b': sum(z['b'] for z in go), 'who': len({z['to'] or z['tn'] for z in go}), 'm': sum(z['m'] for z in go), 'mall': sum(z['m'] for z in P), 'no': dict(no), 'c': C, 'sug': sum(1 for z in P if not z['st'] and z['u'] and z['on'])}; return o


def queue(win):
    """核對過的（並入、新增）一部一部排出來：照人的順序，同一位新的先（之後下載照這個拿）."""
    R = {}; NN = {}; out = []; P = plan(win)['P']; Q = S(win)['Q']
    for z in P:
        if z['st'] in ('join', 'new'): R.setdefault(z['to'], []).append(z['k']); NN[z['to']] = z['tn'] or z['name']
    for t, ks in R.items(): out += [dict(r, to=t, tn=NN[t]) for r in sorted((r for k in ks for r in Q.get(k, ())), key=lambda r: (-(r['w'] or 0), r['v']))]
    out.sort(key=lambda r: (r.get('src') != 'sc', bool(r.get('na')), not G(win)['_side_module']('oldrun').is_all(r))); return out                            # V1.6.01 使用者 12/26：「_ALL 的先做」（檔名就是完整的一場）；其他照原本的順序


def order(win, op, k):
    if not re.match(r'[ugs]:.', k): return {'ok': False, 'message': '不認得這一位'}
    s = S(win)
    with s['lk']:
        T = [x for x in _jl(win, PLAN, {}).get('top') or [] if x != k]
        if op == 'top': T.insert(0, k)
        _js(win, PLAN, {'top': T}); s.pop('plan', None)
    return {'ok': True, 'message': '排到最前面了' if op == 'top' else '照原本的順序'}


def _pics(R, n):
    """挑幾部的小圖給他認人：看得到圖的先，前中後平均挑. V1.6.22 直的、一排放得下幾張就顯示幾張."""
    see = lambda A: A[::max(1, len(A) // n)][:n]; V = see([r for r in R if r.get('src') == 'sc' or r['p'] != 'private']); h = {r['v'] for r in V}; V += see([r for r in R if r['v'] not in h])[:n - len(V)]; return [r['v'] for r in V]


def pick(win, k):
    """核對一位：這一堆長什麼樣子＋可以並入誰（最像的先）."""
    HM = G(win)['_side_module']('hostmerge'); z = next((z for z in plan(win)['P'] if z['k'] == k), None)
    if not z: return {'ok': False, 'message': '清單裡沒有這一堆，重新整理一次'}
    R = sorted((r for r in rows(win) if _k(r, _sp(win)) == k), key=lambda r: -(r['w'] or 0)); st = max(1, len(R) // 6); F, C = HM._facts(win); GR = win._rv_grades() or {}; PZ = win._paused() or {}; ES = dict(getattr(win, 'engine_status', {}) or {}); L = []
    for u in win._roster_ids():
        f = F.get(str(u).casefold()) or (0, 0, 0); n = HM._name(win, u)
        L.append({'u': u, 'name': n, 'g': str((GR.get(u) or {}).get('g') or ''), 's': 9 if u == z['u'] else round(HM._like(z['name'], n), 2), 'c': f[0], 'a': f[1], 'b': f[2], 'cat': '封存' if u in PZ else C.get(u, ''), 'live': int(ES.get(u) == 'LIVE')})
    RO = {x['u'] for x in L}
    for u, (n, np, nv) in hlist(win).items():                                   # V1.6.17 使用者 12/26 20:59：「我按新增之後，他還有其他筆也要並進來，可是找不到，沒有看到 H 級」
        f = F.get(u.casefold()) or (0, 0, 0)
        if u not in RO: L.append({'u': u, 'name': n, 'g': 'H', 's': round(HM._like(z['name'], n), 2), 'c': f[0], 'a': f[1], 'b': f[2], 'cat': '', 'live': 0, 'nt': f'你新增的 · 已經有 {np} 堆 {nv} 部' if np else '你新增的'})
    L.sort(key=lambda x: (-x['s'], x['name'])); return {'ok': True, 'un': undo_top(win), 'me': z, 'F': [r['f'] or r['t'] for r in R[::st][:6]], 'V': _pics(R, 12), 'L': L, 'sim': like(win, k) if not z['st'] else []}


def hlist(win):
    """「新增」過的主播（H 級，不在監控的名單）→ {帳號: [名字, 併了幾堆, 幾部]}."""
    H = {}
    for z in plan(win)['P']:
        if z['st'] == 'new' and z['to'].startswith('h_') and z['tn']: x = H.setdefault(z['to'], [z['tn'], 0, 0]); x[1] += 1; x[2] += z['all']
    try: D = dict(G(win)['_side_module']('oldrun').load(win).get('hs') or {})
    except Exception: D = {}
    for u, n in D.items():
        if u not in H and n and hid(win, n) == u: H[u] = [str(n), 0, 0]
    return H


def like(win, k):
    """還沒核對的裡面，名字跟這一堆很像的（多一個字、少一個字、換表情）→ [(堆, 名字, 幾部)]，最多 8 個；只是列給使用者勾."""
    P = plan(win)['P']; z = next((z for z in P if z['k'] == k), None)
    if not z: return []
    f = lambda x: ''.join(c for c in norm(x) if not c.isdigit()); a = f(z['name']); out = []
    if len(a) < 2: return []
    for y in P:
        if y['st'] or y['k'] == k: continue
        b = f(y['name'])
        if len(b) < 2: continue
        s, l = sorted((a, b), key=len); r = 1.0 if s in l and len(s) >= (2 if any(ord(c) > 0x2e80 for c in s) else 4) else 2 * sum((Counter(a) & Counter(b)).values()) / (len(a) + len(b))
        if r >= (.75 if len(s) >= 4 else .85): out.append((r, y['all'], y['k'], y['name']))
    T = sorted(out, reverse=True)[:8]; ks = {t[2] for t in T}; RR = defaultdict(list); SP = _sp(win)      # V1.6.22 使用者 12/27 03:27：「名字很像的，右邊也要有預覽圖，我才看得出是不是他」
    for r in rows(win) if T else ():
        q = _k(r, SP)
        if q in ks: RR[q].append(r)
    return [{'k': k_, 'name': n_, 'n': c_, 'V': _pics(sorted(RR[k_], key=lambda r: -(r['w'] or 0)), 10)} for r_, c_, k_, n_ in T]


def who_set(win, d):
    """把一堆標成：join＝並入某一位、new＝新增、out＝排除、''＝還沒決定. 只記下來，隨時可以改；不動 YouTube 上的影片、不動主播清單."""
    HM = G(win)['_side_module']('hostmerge'); k = str(d.get('k') or '')[:200]; to = str(d.get('to') or ''); s = S(win); z = next((z for z in plan(win)['P'] if z['k'] == k), None)
    if not z or to not in ('join', 'new', 'life', 'out', ''): return {'ok': False, 'message': '清單裡沒有這一堆，重新整理一次'}
    hn = ''
    if to == 'join' and str(d.get('u') or '').startswith('h_'):                 # V1.6.17 並入你新增過的那一位（H 級）＝用同一個名字新增
        hn = (hlist(win).get(str(d['u'])) or [''])[0]
        if not hn: return {'ok': False, 'message': 'H 級沒有這位了，重新整理一次'}
        to = 'new'; d = dict(d, name=hn)
    x = {'to': to, 't': round(time.time())}
    if to == 'join':
        u = str(d.get('u') or ''); x['u'] = HM._who(win, u) or (u if u and u == z['u'] else '')
        if not x['u']: return {'ok': False, 'message': '主播清單裡沒有這位'}
    if to == 'life': x['name'] = G(win)['_side_module']('oldlife').clean(d.get('name'), 40) or '生活'
    if to == 'new':
        x['name'] = re.sub(r'\s+', ' ', str(d.get('name') or '')).strip()[:40]
        if not x['name']: return {'ok': False, 'message': '先打名字'}
    with s['lk']:
        W = _jl(win, WHO, {}); more = {str(y) for y in (d.get('also') if isinstance(d.get('also'), list) else [])[:8]} & {y['k'] for y in plan(win)['P'] if not y['st']}      # V1.5.93 名字很像、使用者勾了一起的
        _undo_push(win, W, [k, *sorted(more - {k})], z['name'], d.get('b'), {'join': '並入', 'new': '新增', 'life': '生活', 'out': '排除', '': '還沒決定'}[to])
        for k_ in {k} | more:
            if to: W[k_] = dict(x)
            else: W.pop(k_, None)
        _js(win, WHO, W); s.pop('plan', None)
    return {'ok': True, 'message': {'join': f"並入「{HM._name(win, x.get('u'))}」", 'new': f"並入 H 級的「{hn}」" if hn else f"新增「{x.get('name')}」", 'life': f"歸到生活「{x.get('name')}」", 'out': '排除了', '': '改回還沒核對'}[to] + (f'（連名字很像的一共 {1 + len(more)} 堆）' if more else '')}


def _undo_push(win, W, ks, nm, b=0, tx=''):
    """改分類以前先記下原本是什麼（只記最近 30 次；程式重開就清掉）."""
    L = S(win).setdefault('undo', []); L.append({'p': {k: dict(W[k]) if k in W else None for k in ks}, 'k': ks[0], 'nm': str(nm)[:40], 'b': str(b or '')[:20], 'tx': tx}); del L[:-30]


def undo(win):
    """V1.6.23 使用者 12/27 03:33：「不小心按錯，把上一筆復原，再回到剛剛那個畫面」→ 把上一次的分類還原（一起勾的、整批按的一起還原），回那一堆."""
    s = S(win); L = s.get('undo') or []
    if not L: return {'ok': False, 'message': '沒有可以復原的了'}
    with s['lk']:
        x = L.pop(); T = [x]
        while x['b'] and L and L[-1]['b'] == x['b']: T.append(L.pop())
        W = _jl(win, WHO, {}); P0 = {z['k']: z for z in plan(win)['P']}
        for y in T:
            for k, o in y['p'].items():
                if o is None: W.pop(k, None)
                else: W[k] = o
        _js(win, WHO, W); s.pop('plan', None)
    ks = {k for y in T for k in y['p']}; SP = _sp(win); a = b = 0
    if any((P0.get(k) or {}).get('st') in ('join', 'new') for k in ks): a, b = G(win)['_side_module']('oldrun').drop(win, [r['v'] for r in rows(win) if _k(r, SP) in ks])
    return {'ok': True, 'k': T[-1]['k'], 'nm': T[-1]['nm'], 'message': f"「{T[-1]['nm']}」復原了" + (f'（一共 {len(ks)} 堆）' if len(ks) > 1 else '') + (f'；已經開始做的 {a} 場收回來' if a else '') + (f'；有 {b} 場已經建好了，不會收回' if b else '')}


def undo_top(win):
    L = S(win).get('undo') or []; return {'nm': L[-1]['nm'], 'tx': L[-1]['tx']} if L else None


def who_all(win):
    """程式已經用帳號或名字對到、還沒核對的：一次全部並入那一位."""
    s = S(win); A = [z for z in plan(win)['P'] if not z['st'] and z['u'] and z['on']]
    with s['lk']:
        W = _jl(win, WHO, {})
        if A: _undo_push(win, W, [z['k'] for z in A], A[0]['name'], 0, '一次全部並入')
        for z in A: W[z['k']] = {'to': 'join', 'u': z['u'], 't': round(time.time())}
        _js(win, WHO, W); s.pop('plan', None)
    return {'ok': True, 'message': f'並入 {len(A)} 位'}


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


def later(win, k, fn, keep=60):
    """V1.6.09 要算比較久的：先給上次的（第一次給 None），背景重算；同一樣一次只算一份. 畫面永遠不用等."""
    C = win.__dict__.setdefault('_oldyt_lt', {}); z = C.setdefault(k, {'t': 0, 'v': None, 'on': False})
    if not z['on'] and time.time() - z['t'] > keep:
        z['on'] = True
        def go():
            try: z['v'] = fn()
            except Exception as ex: z['e'] = type(ex).__name__
            finally: z['t'] = time.time(); z['on'] = False
        threading.Thread(target=go, name='TikLiveOldYtCalc', daemon=True).start()
    return z['v']


# ---------- V1.6.13 D15 的每一塊各算各的 ----------
# 使用者 12/26 15:16、17:20：「D15 讀取中，一直轉不進去」. 以前整頁的資料在同一個要求裡從頭算到尾，其中一塊慢（或卡住），整頁就永遠是「讀取中」，也看不出卡在哪.
# 現在：背景一塊一塊算，網頁最多等 WAIT 秒，先給算好的；還在算的寫「正在算哪一塊」；同一塊超過 STUCK 秒 → 記進紀錄（卡在程式的哪一行），其他的照樣出來.
SECS = (('run1', '一場一場做的進度'), ('sum', '清單的總數'), ('nd', '看不出日期的'), ('sc', 'SortCut 那批'), ('pre', '先看好、等上傳'), ('plan', '主播核對表'), ('life', '生活影片'))
WAIT, STUCK = 4.0, 25.0


def _sec(win, k):
    M = G(win)['_side_module']
    if k == 'run1': return M('oldrun').info(win)
    if k == 'sc': return M('oldsc').info(win)
    if not rows(win): return 0 if k == 'nd' else None
    if k == 'pre': return M('oldpre').info(win)
    return summary(win) if k == 'sum' else plan(win) if k == 'plan' else len(nodate(win)) if k == 'nd' else M('oldlife').info(win)


def _where(th):
    """那條線現在停在程式的哪裡（只有程式檔名、行數、函式名）."""
    try:
        f = sys._current_frames().get(th.ident); L = []
        while f is not None and len(L) < 7: L.append(f'{os.path.basename(f.f_code.co_filename)}:{f.f_lineno} {f.f_code.co_name}'); f = f.f_back
        return ' ← '.join(L)
    except Exception: return ''


def heavy(win, wait=None):
    """→ {每一塊的值（還沒算過＝沒有這個 key）, 'calc': 正在算的那一塊, 'st': 卡住、算不出來的}. 一次只有一輪在算；一輪卡在同一塊太久，那一塊放著讓它自己算完，其他的另開一輪."""
    H = win.__dict__.setdefault('_oldyt_hv', {'v': {}, 'e': {}, 'run': None, 'stuck': {}, 'sn': {}, 'lk': threading.Lock()}); NM = dict(SECS); tc = time.time(); end = tc + (WAIT if wait is None else wait)
    def go(r):
        try:
            for k, _n in SECS:
                z = H['stuck'].get(k)
                if z:
                    if z['th'].is_alive() and (time.time() - z['t'] < 900 or z['n'] >= 3): continue      # 上一輪還卡在這一塊：先不碰（15 分鐘後再試，最多 3 次，免得一條一條疊上去）
                    H['stuck'].pop(k, None)
                r['k'] = k; r['t1'] = time.time()
                try: v = _sec(win, k); H['v'][k] = v; H['e'].pop(k, None)
                except Exception as ex: H['e'][k] = (str(ex) if isinstance(ex, RuntimeError) else type(ex).__name__)[:80]
                dt = time.time() - r['t1']
                if r['dead'] or dt > STUCK:
                    H['stuck'].pop(k, None); win._wd_log(f'📦 D15：「{NM[k]}」後來算好了，一共 {dt:.0f} 秒')
                    if r['dead']: return
        finally: r['on'] = False; r['done'].set()
    while True:
        log = None
        with H['lk']:
            r = H['run']
            if r and r['on'] and time.time() - r['t1'] > STUCK and r['k']:
                k = r['k']; r['dead'] = True
                if k not in H['stuck']: H['sn'][k] = H['sn'].get(k, 0) + 1; H['stuck'][k] = {'t': r['t1'], 'th': r['th'], 'n': H['sn'][k]}; log = (k, r['th'], time.time() - r['t1'])
                r = None
            if not (r and r['on']):
                r = H['run'] = {'on': True, 't0': time.time(), 't1': time.time(), 'k': '', 'dead': False, 'done': threading.Event()}
                r['th'] = threading.Thread(target=go, args=(r,), name='TikLiveOldYtPage', daemon=True); r['th'].start()
        if log: win._wd_log(f'📦 D15：「{NM[log[0]]}」算了 {log[2]:.0f} 秒還沒好，先顯示其他的。停在：{_where(log[1])}')
        r['done'].wait(max(0.0, end - time.time()))
        if not r['done'].is_set() or r['t0'] >= tc or time.time() >= end: break   # 要的是「我問了以後才開始算」的那一輪（剛按完並入，不能拿到按之前算的）
    now = time.time(); o = {k: H['v'][k] for k, _n in SECS if k in H['v']}
    o['calc'] = {'nm': NM.get(r['k'], ''), 'sec': round(now - r['t0'])} if r['on'] else None
    o['st'] = {'stuck': [{'k': k, 'nm': NM[k], 'sec': round(now - z['t'])} for k, z in list(H['stuck'].items())], 'err': {NM[k]: e for k, e in list(H['e'].items())}, 'pend': [k for k, _n in SECS if k not in H['v']]}
    return o


def info(win):
    if win._hlp_role(): return {'ok': True, 'helper': 1}
    s = S(win); tok = _jl(win, TOK, {}); d = s.get('dev'); h = heavy(win)
    o = {'ok': True, 'linked': bool(tok.get('refresh')), 'ch': tok.get('channel', ''), 'vn': tok.get('vn', 0), 'main': (win._yt_json('yt_token.json', {}) or {}).get('channel', ''), 'client': bool(win._yt_json('yt_client.json', {}).get('id')),
         'dev': {k: d.get(k) for k in ('user_code', 'url', 'exp', 'msg', 'on')} if d else None, 'run': s['run'], 'msg': s['msg'], 'k': s['n'], 'tot': s['tot'], 't': _mt(win), 'sum': None, 'plan': None, 'run1': None, 'life': None, 'nd': 0, 'sc': None, 'pre': None, 'undo': undo_top(win),
         'del': later(win, 'del', lambda: G(win)['_side_module']('olddel').info(win), 10) if h.get('sum') else None, 'try': _jl(win, TRY, [])[-12:]}
    o.update(h); return o


def _mt(win):
    try: return round(_p(win, LIST).stat().st_mtime)
    except Exception: return 0


def some(win, u, g, k='', al=0):
    if k == 'nd': L = nodate(win); return {'ok': True, 'n': len(L), 'L': L[:200]}
    k = k or ('u:' + u if u else 'g:' + g); SP = _sp(win); L = [r for r in rows(win) if _k(r, SP) == k]; L.sort(key=lambda r: -(r['w'] or 0))
    if al: return {'ok': True, 'n': len(L), 'L': [{'v': r['v'], 'f': r['f'] or r['t'], 'd': r['d'], 'w': r['w'], 'h': r['h']} for r in L[:5000]]}
    return {'ok': True, 'n': len(L), 'L': [{k: r[k] for k in ('v', 't', 'f', 'z', 'd', 'p', 'w', 'h', 'x', 'a')} for r in L[:200]]}


def do(win, op, d=None):
    if win._hlp_role(): return {'ok': False, 'message': '請在 1060 的網頁上按'}
    if op == 'link': return link(win)
    if op == 'unlink': return {'ok': False, 'message': '正在忙，等它做完'} if S(win)['run'] else unlink(win)
    if op == 'read': return _start(win, '讀清單', lambda: _read(win))
    if op == 'match': return _start(win, '重新對主播', lambda: rematch(win))
    if op == 'who': return who_set(win, d or {})
    if op == 'undo': return undo(win)
    if op == 'avnew': return G(win)['_side_module']('oldface').new(win, (d or {}).get('u'))
    if op in ('scfind', 'scset', 'scget'): return G(win)['_side_module']('oldsc').do(win, op, d or {})
    if op == 'date': return date_set(win, str((d or {}).get('v') or ''), (d or {}).get('t'))
    if op in ('delgo', 'delstop', 'delretry', 'delauto1', 'delauto0'): return G(win)['_side_module']('olddel').do(win, op, d or {})
    if op.startswith('life'): return G(win)['_side_module']('oldlife').do(win, op, d or {})
    if op == 'whoall': return who_all(win)
    if op == 'split': return split(win, (d or {}).get('vs'), (d or {}).get('name'))
    if op == 'unsplit': return unsplit(win, str((d or {}).get('k') or '')[:200])
    if op == 'run1': return G(win)['_side_module']('oldrun').start(win, str((d or {}).get('v') or ''))
    if op in ('auto1', 'auto0'): return G(win)['_side_module']('oldrun').auto(win, op == 'auto1')
    if op.startswith('pr'): return G(win)['_side_module']('oldpre').do(win, op, d or {})
    if op == 'rbuf': return G(win)['_side_module']('oldrun').setrb(win, d or {})
    if op == 'bufdir': return G(win)['_side_module']('oldrun').setbuf(win, (d or {}).get('p'))
    if op == 'run1stop': return G(win)['_side_module']('oldrun').stop(win)
    if op in ('top', 'norm'): return order(win, op, str((d or {}).get('k') or '')[:200])
    if op == 'try1':
        v = str((d or {}).get('v') or ''); return _start(win, '試這一部', lambda: _try(win, v)) if re.fullmatch(r'[\w-]{11}', v) else {'ok': False, 'message': '不認得這一部'}
    if op == 'try': return _start(win, '試 3 部', lambda: _try(win))
    if op == 'back': return _start(win, '改回私人', lambda: _back(win))
    return {'ok': False, 'message': '不認得'}
