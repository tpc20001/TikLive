"""🚦 效能調度中心（V1.5.52，使用者 12/25；規格：專案文件「效能調度中心規格（跨軟體）」v2）.

中央：只在 1060 的主程式跑（不是幫手版的那台）。自己另外聽一個埠（IPORT，http），Tailscale 的 https（PORT）轉進來。
  資料全放記憶體；設定有改才寫檔（C:\\ProgramData\\Dispatch）；算一次只是幾十個動作的加減，1060 忙的時候用上一次算好的。
客戶端：每一台的 TikLive 每 5 秒回報自己在做什麼。1060 自己直接交給中央（不走網路）；幫手用 1060 傳過來的網址和金鑰。
  連不到中央 20 秒、或調度關著 → resp() 回 None → 各自照原本的方式跑（budget.json、拉桿）。絕不因為中央壞了就停擺。
隱私：回報只有數字、動作名稱、狀態；不放主播名字、檔名、密碼、金鑰。
熱更新：伺服器和回報線每次都去拿最新的這個檔來做事（_side_module），所以更新後不用重開。
伺服器是自己用 socket 寫的（V1.5.57）：EXE 裡沒有 http.server／socketserver，EXE 又不換，所以不能用。新加 import 之前先跑 hx2/depchk.py。
"""
import copy, ctypes, hashlib, hmac, json, os, re, secrets, sys, threading, time
from pathlib import Path

SPEC = 3                                                                        # 公版第幾版（V1.5.56：/view 公版畫面、只能看的金鑰、公版客戶端）
PORT = 9060
IPORT = 9061
DEAD = 20.0
MACH = ('1060', '3060', '4080')
DEF = {'v': 2, 'enabled': False,
       'machines': {m: {'reserve_active': 20, 'reserve_idle': 5, 'idle_after_min': 10} for m in MACH},
       'floor': 5, 'tier_weight': {'3': 4, '2': 2, '1': 1}, 'default_tier': 2,
       'tiers': {'ComfyRemote/*': 3, 'TikLive/*': 2, 'SortCut/*': 1, 'FusionStitch/*': 1},
       'locked_top': ['TikLive@1060'], 'boost': None, 'boost_default_min': 60, 'holds': {}, 'limits': {}}


def G(win): return sys.modules[type(real(win)).__module__].__dict__


def real(win): return win.__dict__.get('_w') or win                              # hlp2 的代理人 → 真的主視窗


def st(win):
    w = real(win); d = w.__dict__.get('_sched_st')
    if d is None: d = w.__dict__['_sched_st'] = {'lk': threading.RLock(), 'rep': {}, 'cat': None, 'cfg': None, 'key': None, 'sess': None, 'fails': [], 'calc': None, 'yield': {}, 'cli': {}}
    return d


def hold(win):
    """跨熱更新留著的東西（伺服器、現在的主視窗）：放在 QApplication 上；沒有就放 sys."""
    try: a = G(win)['QApplication'].instance()
    except Exception: a = None
    a = a if a is not None else sys
    h = getattr(a, '_tlm_sched', None)
    if not isinstance(h, dict):
        h = {}
        try: setattr(a, '_tlm_sched', h)
        except Exception: sys._tlm_sched = h
    return h


def central_on(win):
    """中央只在「24 小時錄影那台的主程式」：不是幫手版、也不是測試機."""
    try: w = real(win); return (not w._hlp_role()) and w.pc_role() == 'main'
    except Exception: return False


def me(win):
    """我是哪一台：幫手看自己的顯示卡（V1.5.47）；主程式那台看顯示卡 → 電腦名稱 → 1060."""
    w = real(win)
    try:
        if w._hlp_role(): return str(w._hlp_nm())
    except Exception: pass
    S = st(w)
    if S.get('me'): return S['me']
    try: g = ' '.join(str(r[0]) for r in (G(w)['_nvml_rows']() or []))
    except Exception: g = ''
    L_ = re.findall(r'(?:RTX|GTX)\s*(\d{4})', g, re.I); n = next((x for x in L_ if x in MACH), L_[0] if L_ else '')   # V1.5.60 一台裝兩張卡：先認 1060／3060／4080
    if not n:
        import socket
        n = {'DESKTOP-797CHJD': '1060', 'THE_TOWER_3060': '3060', 'LAPTOP-ACTDRP6N': '4080'}.get(socket.gethostname().upper(), '')
    S['me'] = n or '1060'; return S['me']


# ---------- 檔案（只在中央那台） ----------
def ddir(win):
    if os.name == 'nt': return Path(os.environ.get('ProgramData') or r'C:\ProgramData') / 'Dispatch'
    return Path(G(win)['PACKAGE_ROOT']) / '_dispatch'


def _wr(win, name, obj):
    d = ddir(win); d.mkdir(parents=True, exist_ok=True); tp = d / f'{name}.{threading.get_ident()}.tmp'
    tp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding='utf-8'); os.replace(tp, d / name)


def _rd(win, name, df):
    try: return json.loads((ddir(win) / name).read_text(encoding='utf-8'))
    except Exception: return df


def _merge(a, b):
    o = copy.deepcopy(a)
    for k, v in (b or {}).items():
        o[k] = _merge(o[k], v) if isinstance(v, dict) and isinstance(o.get(k), dict) else v
    return o


def cfg(win):
    S = st(win)
    if S['cfg'] is None:
        f = _rd(win, 'config.json', None); S['cfg'] = _merge(DEF, f if isinstance(f, dict) else {}); S['cfg']['v'] = 2
        S['cfg'].pop('key', None)
    C = S['cfg']
    if 'old_acct' not in (C.get('seeded') or []) and central_on(win):           # V1.6.06 使用者 12/26 04:24：「有開的繼續動，還沒開的預設暫停」→ 舊帳號整理：他沒按過自動做的話，先停著、等他放行（只設這一次）
        C['seeded'] = list(C.get('seeded') or []) + ['old_acct']
        try: d_ = G(win)['_side_module']('oldyt')._jl(real(win), 'yt_old_run.json', {}) or {}
        except Exception: d_ = {}
        if not d_.get('auto') or d_.get('auto0'): C.setdefault('holds', {})['TikLive/old_acct@3060'] = True
        cfg_save(win)
    return S['cfg']


def cfg_save(win):
    try: _wr(win, 'config.json', cfg(win))
    except Exception as ex: st(win)['file_err'] = str(ex)[:120]


def key(win, renew=False):
    S = st(win)
    if S['key'] is None or renew:
        k = '' if renew else str((_rd(win, 'key.json', {}) or {}).get('key') or '')
        if not re.fullmatch(r'[0-9a-f]{32,64}', k):
            k = secrets.token_hex(24)
            try: _wr(win, 'key.json', {'key': k, 't': round(time.time())})
            except Exception as ex: S['file_err'] = str(ex)[:120]
        S['key'] = k
    return S['key']


def _sess(win):
    S = st(win)
    if S['sess'] is None:
        d = _rd(win, 'sess.json', {}); now = time.time()
        S['sess'] = {k: float(v) for k, v in (d.items() if isinstance(d, dict) else []) if re.fullmatch(r'[0-9a-f]{64}', str(k)) and float(v) > now}
    return S['sess']


def _cat(win):
    S = st(win)
    if S['cat'] is None:
        S['cat'] = {}
        for x in _rd(win, 'seen.json', []) or []:
            try: S['cat'][(str(x['from']), str(x['app']))] = {'ver': str(x.get('ver') or ''), 'acts': list(x.get('acts') or []), 't': float(x.get('t') or 0)}
            except Exception: pass
    return S['cat']


def _cat_note(win, frm, app, ver, acts):
    """記住每套有哪些動作（關著也列得出來）：動作清單有變、或一天沒寫了才寫檔."""
    S = st(win); C = _cat(win); now = time.time()
    a2 = [{k: a[k] for k in ('id', 'label', 'kind', 'exclusive', 'machine')} for a in acts]
    o = C.get((frm, app))
    if o and o['acts'] == a2 and o['ver'] == ver and now - o['t'] < 86400: return
    C[(frm, app)] = {'ver': ver, 'acts': a2, 't': now}
    for k in [k for k, v in C.items() if now - v['t'] > 30 * 86400]: C.pop(k, None)
    try: _wr(win, 'seen.json', [{'from': k[0], 'app': k[1], 'ver': v['ver'], 'acts': v['acts'], 't': round(v['t'])} for k, v in C.items()])
    except Exception as ex: S['file_err'] = str(ex)[:120]


# ---------- 收回報 ----------
def _n(v, lo, hi, df=None):
    try:
        f = float(v)
        return df if f != f else max(lo, min(hi, f))
    except Exception: return df


def _id(v, n=32): return re.sub(r'[^0-9A-Za-z_\-]', '', str(v if v is not None else ''))[:n]


def _txt(v, n): return re.sub(r'[^\w\u3000-\u9fff %./+×\-()（）·、:：，！？；]', '', str(v if v is not None else ''))[:n].strip()


def _note(v):
    """進度說明只留數字類的（第幾個、幾 %、幾倍速）：有帳號、路徑、檔名的樣子就整個不要."""
    raw = str(v if v is not None else ''); s = _txt(raw, 24)
    if not s or '@' in raw or '\\' in raw or raw.count('/') > 1 or re.search(r'[A-Za-z_]{5,}|\.[A-Za-z0-9]{2,4}$', s): return ''
    return s


def _say(v, n):
    """V1.6.29 給使用者看的一句話（要你動手的事、近一天的成果）：有網址、路徑、帳號的樣子就整句不要."""
    raw = str(v if v is not None else ''); return '' if '@' in raw or '\\' in raw or '://' in raw or re.search(r'[0-9A-Za-z_\-]{24,}', raw) else _txt(raw, n)


def _allp(v):
    """V1.6.29 整批做到哪：{p 幾 %, n 做完幾件, of 全部幾件, w 只算哪一種}."""
    if not isinstance(v, dict): return None
    n, of = _n(v.get('n'), 0, 1e8), _n(v.get('of'), 0, 1e8); p = _n(v.get('p'), 0, 100); p = p if p is not None else (100 * n / of if n is not None and of else None)
    return None if p is None and not of else {'p': None if p is None else round(p, 1) if p < 10 else round(p), 'n': None if n is None else round(n), 'of': None if of is None else round(of), 'w': re.sub(r'[^0-9A-Za-z \u4e00-\u9fff]', '', str(v.get('w') or '')).strip()[:12]}


def _lim(v):
    """V1.5.79 動作自己回報的「速度」（SortCut 搬檔…）：只收數字和單位."""
    if not isinstance(v, dict): return None
    s = [x for x in (_n(x, 0, 5000) for x in (v.get('set') if isinstance(v.get('set'), list) else [])[:10]) if x is not None]
    return {'unit': re.sub(r'[^0-9A-Za-z/%\u4e00-\u9fff]', '', str(v.get('unit') or ''))[:8], 'now': round(_n(v.get('now'), 0, 1e6, 0), 1), 'cap': round(_n(v.get('cap'), 0, 1e6, 0), 1), 'set': sorted({int(x) for x in s})}


def _spd(v):
    """V1.6.22 每張卡的速度（使用者 12/27：「每個卡片都寫倍數，心裡比較踏實」）：now＝現在、avg＝最近 24 小時平均、unit＝單位（沒寫＝倍速）、n＝24 小時做完幾件、h＝24 小時看了幾小時的影片或聲音."""
    if not isinstance(v, dict): return None
    f = lambda k, hi: (lambda x: None if x is None else round(x, 1) if x < 100 else round(x))(None if v.get(k) is None or isinstance(v.get(k), bool) else _n(v.get(k), 0, hi))
    o = {'now': f('now', 1e5), 'avg': f('avg', 1e5), 'full': f('full', 1e5), 'old': f('old', 1e5), 'n': None if f('n', 1e7) is None else round(f('n', 1e7)), 'h': f('h', 1e6)}
    return dict(o, u=re.sub(r'[^0-9A-Za-z/%\u4e00-\u9fff]', '', str(v.get('unit') or ''))[:8] or '倍速') if any(x is not None for x in o.values()) else None


def _wk(v):
    """V1.6.22 一行工作：{what 是什麼, n 幾件, gb 幾 GB, h 幾小時}. 只收數字和 8 個字以內的種類."""
    if not isinstance(v, dict): return None
    f = lambda k, hi: (lambda x: None if x is None else round(x, 1) if x < 100 else round(x))(None if v.get(k) is None or isinstance(v.get(k), bool) else _n(v.get(k), 0, hi))
    n = f('n', 1e7); o = {'w': re.sub(r'[^0-9A-Za-z \u4e00-\u9fff]', '', str(v.get('what') or '')).strip()[:12] or '工作', 'n': None if n is None else round(n), 'gb': f('gb', 1e7), 'h': f('h', 1e7)}
    for k, hi in (('x', 1e6), ('s', 1e9)):                                      # V1.6.29 這一種多快、還要幾秒（一個功能裡照片算張/秒、影片算倍速，一個 speed 寫不下）
        if f(k, hi): o[k] = f(k, hi)
    if o.get('x'): o['u'] = re.sub(r'[^0-9A-Za-z/%\u4e00-\u9fff]', '', str(v.get('u') or ''))[:8] or '倍速'
    return o if any(o[k] for k in ('n', 'gb', 'h')) else None


def _wks(v): return [x for x in (_wk(x) for x in (v if isinstance(v, list) else [])[:6]) if x]


def _still(S, frm, app, a, now):
    """說在跑、可是進度多久沒動了（分鐘）：半小時以上才算；沒有進度數字的不判斷（使用者：「有沒有人卡著」）."""
    D = S.setdefault('stl', {}); k = (frm, app, a['id'])
    if a['state'] != 'run' or a.get('prog') is None or (a.get('sp') or {}).get('now'): D.pop(k, None); return 0
    g = (a['prog'], a['note'], a['q'])
    if k not in D or D[k][0] != g: D[k] = (g, now)
    m = (now - D[k][1]) / 60; return round(m) if m >= 30 else 0


def _pool(win, app, i, m, on):
    """TikLive 幫手：真正的排隊在 1060. 兩台一起做的，兩張卡都寫同一份."""
    if app != 'TikLive' or not on: return None
    try: Q = G(win)['_side_module']('schedq'); v = Q.get(real(win)).get(i)
    except Exception: return None
    return {'L': _wks(v), 'both': int(i in Q.BOTH)} if v and (m == '3060' or i in Q.BOTH and m == '4080') else None


def _eta(S, app, i, m, sp, L, left):
    """全部做完大概還要幾小時：它自己報的 → 照最近 24 小時實際做的速度（一起做的兩台加起來）→ 一直做的話（平均倍速）."""
    if left: return {'h': round(left / 3600, 2 if left < 7200 else 1), 'by': 'self'}
    h = sum(float(x.get('h') or 0) for x in L or ())
    if not h: return None
    d = sum(float(v[1].get('h') or 0) for k, v in list(S.get('spl', {}).items()) if k[0] == app and k[1] == _base(i) and time.time() - v[0] < 86400)
    if d >= 3: return {'h': round(h / d * 24, 1), 'by': 'day'}
    return {'h': round(h / float(sp['avg']), 1), 'by': 'avg'} if sp and sp.get('avg') else None


def _base(i): return re.sub(r'_(1060|3060|4080)$', '', str(i))                  # gen_image_4080 跟 gen_image 是同一種工作


def spshare(S, app, i, m):
    """這種工作最近 24 小時，這台做了幾 %（只有一台在做、還不知道 → None）."""
    now = time.time(); T = {k[2]: v[1] for k, v in list(S.get('spl', {}).items()) if k[0] == app and k[1] == _base(i) and now - v[0] < 86400}
    k = 'h' if any(x.get('h') for x in T.values()) else 'n'; t = sum(float(x.get(k) or 0) for x in T.values())
    return round(100 * float(T[m].get(k) or 0) / t) if len(T) > 1 and m in T and t > 0 else None


VIEW = ('motion', 'ai_dance', 'yt_old', 'old_acct')                             # TikLive 幫手「看影片」的工作：加起來算哪一台幫了多少


def helped(S, m):
    """這台最近 24 小時幫 1060 看了幾小時的影片、佔所有幫手的幾 %."""
    now = time.time(); T = {}
    for (a, i, mm), (t, x) in list(S.get('spl', {}).items()):
        if a == 'TikLive' and i in VIEW and now - t < 86400: T[mm] = T.get(mm, 0) + float(x.get('h') or 0)
    s = sum(T.values()); return {'h': round(T[m], 1), 'p': round(100 * T[m] / s) if len(T) > 1 else None} if T.get(m) else None


def singsp(win, m='3060'):
    """聽唱歌：是 3060 上另外一個程式做的，時間記在 1060 這邊 → 這裡算."""
    S = st(win).setdefault('sgs', {}); c = S.get(m)
    if c and time.time() - c[0] < 60: return c[1]
    v = None
    try:
        L = [x for x in list((real(win)._jh_load('sg2done', {}) or {}).values()) if isinstance(x, dict) and x.get('sec') and x.get('dur') and str(x.get('m') or '3060') == m and time.time() - float(x.get('t') or 0) < 86400]; s = sum(float(x['sec']) for x in L); d = sum(float(x['dur']) for x in L)
        if s: v = _spd({'avg': d / s, 'n': len(L), 'h': d / 3600})
    except Exception: v = None
    S[m] = (time.time(), v); return v


def _limit(C, app, aid, m):
    """V1.5.79 使用者設的速度上限（某一台的某個功能）；0＝沒設、不限."""
    return int(_n((C.get('limits') or {}).get(f'{app}/{aid}@{m}'), 0, 5000, 0))


def _sys(d):
    if not isinstance(d, dict): return None
    o = {}
    for k in ('cpu', 'ram', 'gpu'):
        x = _n(d.get(k), 0, 100); o[k] = None if x is None else round(x)
    v = d.get('vram')
    if isinstance(v, (list, tuple)) and len(v) == 2:
        a, b = _n(v[0], 0, 512), _n(v[1], 0, 512)
        if a is not None and b: o['vram'] = [round(a, 1), round(b, 1)]
    dk = []
    for x in (d.get('disk') if isinstance(d.get('disk'), list) else [])[:16]:
        if isinstance(x, dict):
            nm = re.sub(r'[^A-Za-z0-9]', '', str(x.get('n') or ''))[:4]; b = _n(x.get('busy'), 0, 100)
            if nm and b is not None: dk.append({'n': nm, 'busy': round(b)})
    o['disk'] = dk; v = d.get('net')                                            # V1.6.49 [下載, 上傳] 每秒幾 MB
    if isinstance(v, (list, tuple)) and len(v) == 2 and None not in (_n(v[0], 0, 1e5), _n(v[1], 0, 1e5)): o['net'] = [round(_n(v[0], 0, 1e5), 1), round(_n(v[1], 0, 1e5), 1)]
    return o


def ingest(win, d):
    """一套軟體的一次回報 → 記下來 → 回它「可不可以跑、可以用多少」."""
    if not isinstance(d, dict): return {'ok': False, 'message': '格式不對'}
    S = st(win); now = time.time(); frm = _id(d.get('from'), 16); app = _id(d.get('app'), 24)
    if not frm or not app: return {'ok': False, 'message': '少了 from 或 app'}
    acts = []; seen = set()
    for a in (d.get('actions') if isinstance(d.get('actions'), list) else [])[:32]:
        if not isinstance(a, dict): continue
        i = _id(a.get('id'))
        if not i or i in seen: continue
        seen.add(i)
        acts.append({'id': i, 'label': _txt(a.get('label') or i, 16) or i, 'kind': a.get('kind') if a.get('kind') in ('compute', 'encode', 'cpu') else 'cpu', 'exclusive': bool(a.get('exclusive')),
                     'machine': _id(a.get('machine'), 16) or frm, 'state': a.get('state') if a.get('state') in ('idle', 'wait', 'run') else 'idle',
                     'prog': (lambda p: None if p is None else round(p))(_n(a.get('prog'), 0, 100)), 'note': _note(a.get('note')), 'eta_s': _n(a.get('eta_s'), 0, 3600), 'limit': _lim(a.get('limit')), 'q': (lambda z: None if z is None else round(z))(_n(a.get('q'), 0, 1e7)), 'mild': 1 if a.get('mild') else 0, 'hp': _id(a.get('for'), 16), 'blk': _txt(a.get('block'), 40), 'sp': _spd(a.get('speed')), 'ab': _txt(a.get('about'), 60), 'cur': _wk(a.get('cur')), 'wk': _wks(a.get('work')), 'left': _n(a.get('left_s'), 0, 1e9), 'sm': _n(a.get('still'), 0, 1e5), 'bad': round(_n(a.get('bad'), 0, 1e6, 0)), 'ask': _say(a.get('ask'), 40), 'all': _allp(a.get('all')), 'got': _say(a.get('got'), 24), 'gc': [str(z) for z in (a.get('gc') if isinstance(a.get('gc'), list) else [])[:4] if re.fullmatch(r'\d{4}', str(z))]})      # V1.6.06 q＝還有幾件在等（被先停也要報）、for＝在幫哪一台做、block＝被誰（什麼）停著
    use = d.get('use') if isinstance(d.get('use'), dict) else {}; ver = _txt(d.get('ver'), 16); LS_ = S.setdefault('spl', {})
    for a in acts:
        sm_ = a.pop('sm', None); own = _still(S, frm, app, a, now); a['still'] = own if sm_ is None else round(sm_) if a['state'] == 'run' else 0      # V1.6.29 它自己說幾分鐘沒動靜的，馬上寫紅字，不用等半小時
        if a['still'] and now - S.setdefault('stlg', {}).get((frm, app, a['id']), 0) > 3600:      # LOG 記一筆：之後看得出來卡在哪一步（只有數字和狀態）
            S['stlg'][(frm, app, a['id'])] = now
            try: real(win)._wd_log(f"🚦 {frm} 的 {app}「{a['label']}」說在跑，進度 {a['still']} 分鐘沒動（{a['prog']}%{'，' + a['note'] if a['note'] else ''}）")
            except Exception: pass
        if a['sp'] and (a['sp']['h'] or a['sp']['n']) and ((app, _base(a['id']), a['machine']) in LS_ or len(LS_) < 400): LS_[(app, _base(a['id']), a['machine'])] = (now, a['sp'])      # 關機的那台，一天內還算得出它幫了多少
    with S['lk']:
        if (frm, app) not in S['rep'] and len(S['rep']) >= 64: return {'ok': False, 'message': '回報的軟體太多了'}
        ow = (S['rep'].get((frm, app)) or {}).get('since') or {}
        since = {a['id']: (ow[a['id']] if a['id'] in ow and ow[a['id']][0] == a['state'] else (a['state'], now)) for a in acts}
        S['rep'][(frm, app)] = {'t': now, 'ver': ver, 'idle_s': _n(d.get('idle_s'), 0, 1e8), 'sys': _sys(d.get('sys')), 'acts': acts, 'since': since,
                                'use': {k: _n(use.get(k), 0, 100) for k in ('cpu', 'gpu', 'cap') if _n(use.get(k), 0, 100) is not None},
                                'obey': bool(d['obey']) if isinstance(d.get('obey'), bool) else None, 'ui': int(_n(d.get('ui'), 0, 99, 0)), 'rev': int(_n(d.get('rev'), 0, 999, 0))}
        ot_ = d.get('other')
        if isinstance(ot_, dict) and frm != '1060' and _n(ot_.get('gpu'), 0, 100) is not None: S['rep'][(frm, app)]['other'] = {'gpu': round(_n(ot_['gpu'], 0, 100)), 's': round(_n(ot_.get('s'), 0, 1e7, 0))}      # V1.6.59 四套以外的在用顯示卡
        sy_ = S['rep'][(frm, app)]['sys']
        try: g2 = G(win)['_side_module']('gpus').clean((d.get('sys') or {}).get('gpus'))
        except Exception: g2 = None
        if sy_ and g2: sy_['gpus'] = g2                                          # V1.6.42 一台兩張卡
        if sy_ and sy_.get('gpu') is not None:                                   # V1.6.06 顯示卡最近幾分鐘平均用多少（一下高一下低，不能只看一瞬間）
            g_ = S.setdefault('gavg', {}).get(frm); k_ = 1.0 if not g_ or now - g_[0] > 120 else min(1.0, (now - g_[0]) / 180); S['gavg'][frm] = (now, sy_['gpu'] if not g_ else g_[1] + (sy_['gpu'] - g_[1]) * k_, now if not g_ or now - g_[0] > 120 else g_[2])
        oth = any(k != (frm, app) and k[0] == frm and v.get('sys') and now - v['t'] < 10 for k, v in S['rep'].items())
        peers = sorted({k[1] for k, v in S['rep'].items() if k[0] == frm and k[1] != app and now - v['t'] < DEAD})
        here = sorted({k[1] for k, v in S['rep'].items() if now - v['t'] < DEAD and any(a['machine'] == frm for a in v['acts'])})      # V1.5.70 有功能在這台上的（含別台派來的：3060 的 ComfyRemote 派給 4080）
    _cat_note(win, frm, app, ver, acts); t0_ = S.setdefault('ovt', {}).get((frm, app)) or now; S['ovt'][(frm, app)] = now
    A = calc(win, 3.0 if _busy(win) else 0.0)
    if any((frm, app, a['id']) not in A['act'] for a in acts): A = calc(win, 0.0)   # 上一次算的時候還沒有這個動作 → 一定要重算（不能用「全部放行」的預設）
    uc = _n(use.get('cpu'), 0, 100); lim_ = A['cpu'].get((frm, app))             # V1.5.79 誰用超過：記下超過了多久（調度 App 變紅、LOG 會寫）
    if A['on'] and uc is not None and lim_ is not None and lim_ < 100 and uc > lim_ + 8 and now - t0_ < 30: O_ = S.setdefault('over', {}); O_[(frm, app)] = O_.get((frm, app), 0) + (now - t0_)
    DA = {'go': True, 'share': 100, 'unload': False, 'tier': 2, 'rank': 99, 'hold': False, 'why': ''}
    Mf = A['M'].get(frm) or {}; CL = cfg(win)
    mc = dict(DEF['machines']['1060'], **((cfg(win).get('machines') or {}).get(frm) or {}))
    return {'ok': True, 'v': 2, 't': round(now), 'enabled': A['on'], 'next_s': A['next'].get((frm, app), 5), 'sys_ok': oth, 'reserve_now': Mf.get('reserve_now', 5),
            **({'cards': Mf['cards'], 'lab': int(Mf.get('lab') or 0)} if Mf.get('cards') else {}),      # V1.6.43 一台兩張卡：每張可以用幾 %（0＝不要用）
            **({'you': 1} if Mf.get('you') and A['on'] and Mf['you']['on'] else {}),
            'safe_cap': int(100 - _n(mc.get('reserve_active'), 0, 90, 20)), 'spec': SPEC,
            'cpu_share': A['cpu'].get((frm, app), Mf.get('avail', 95) if A['on'] else 100),
            'actions': {a['id']: (lambda g: {k: g.get(k, DA[k]) for k in ('go', 'share', 'unload', 'tier', 'rank', 'hold', 'why')} | ({'now': 1} if g.get('now') else {}) | ({'card': g['card']} if g.get('card') else {}) | ({'pin': 1} if g.get('pin') else {}) | {'mode': 'hold' if g.get('hold') else 'force' if int((CL.get('forces') or {}).get(f"{app}/{a['id']}@{a['machine']}") or 0) else 'normal'})(A['act'].get((frm, app, a['id'])) or DA) | {'force': _force(win, CL, f"{app}/{a['id']}@{a['machine']}")} | ({'limit': _limit(CL, app, a['id'], a['machine']) if A['on'] else 0} if a.get('limit') else {}) for a in acts}, 'boost': A['boost'], 'peers': peers, 'here': here}   # V1.5.66 多帶順位、先後、有沒有被按停、原因（.get：熱更新那幾秒還拿到舊格式也不出錯）


def _busy(win):
    """1060 很忙（CPU 九成以上）→ 這幾秒先用上一次算好的，不重算."""
    try: return float((real(win).sysmon.data or {}).get('cpu') or 0) >= 90
    except Exception: return False


# ---------- 怎麼分 ----------
def _tier(C, app, aid, m=None):
    """這個功能的順位 3 高／2 中／1 低。V1.5.66 每一台的每個功能可以單獨設（「SortCut/dance@3060」），沒單獨設的照整套的."""
    T = C.get('tiers') or {}
    for k in ((f'{app}/{aid}@{m}',) if m else ()) + (f'{app}/{aid}', f'{app}/*'):
        try:
            if int(T[k]) in (1, 2, 3): return int(T[k])
        except Exception: pass
    return int(_n(C.get('default_tier'), 1, 3, 2))


def _held(C, app, aid, m):
    """V1.5.66 使用者在效能調度按了「先停這個」（某一台的某個功能）."""
    return bool((C.get('holds') or {}).get(f'{app}/{aid}@{m}'))


def _force(win, C, k):
    """帶給那一套的 force：強制繼續＝一直帶著；放行＝只帶一分鐘（那一套把自己以前的暫停解開），之後變回 0＝照平常排隊、讓路."""
    f = int((C.get('forces') or {}).get(k) or 0)
    if f: return f
    r = int((C.get('rels') or {}).get(k) or 0)
    return r if r and time.time() - st(win).setdefault('reld', {}).setdefault(k, time.time()) < 60 else 0


def _pins(C, m):
    """V1.5.85 使用者微調的百分比（某一台）→ {功能: %}、當時沒分出去的、當時總共可以分的. 沒有＝({}, 0, 100)."""
    d = (C.get('pcts') or {}).get(m)
    if not isinstance(d, dict) or not isinstance(d.get('v'), dict): return {}, 0.0, 100.0
    cap = _n(d.get('cap'), 1, 100, 80); return {k: x for k, x in ((k, _n(v, 1, 100)) for k, v in d['v'].items()) if x}, _n(d.get('free'), 0, cap, 0), cap


def _split(C, m, sh, avo, w):
    """照順位分；使用者微調過的照他的數字（他故意留著沒分的就空著；微調過的停工了，份量給其他還在做的；新來的先拿空著的）. → {k: 份量}."""
    sw = sum(w(x['tier']) for x in sh) or 1.0; N = {x['k']: avo * w(x['tier']) / sw for x in sh}
    pin, free, cap = _pins(C, m); P = {x['k']: pin[f"{x['app']}/{x['a']['id']}"] for x in sh if f"{x['app']}/{x['a']['id']}" in pin}
    if not P: return N
    B = avo * (1 - free / cap); sp = sum(P.values()); o = {k: B * v / sp for k, v in P.items()}; A = [x for x in sh if x['k'] not in P]
    if A:
        q = {**{k: v * avo / cap for k, v in P.items()}, **{x['k']: N[x['k']] for x in A}}; t = sum(q.values()); o = {k: min(o[k], avo * q[k] / t) for k in P}
        left = avo - sum(o.values()); aw = sum(w(x['tier']) for x in A)
        for x in A: o[x['k']] = left * w(x['tier']) / aw
    return o


def calc(win, keep=0.5):
    """全部重算一次（keep 秒內算過就用那一次）. 回 {on, boost, M:{機器:…}, act:{(from,app,id):…}, cpu:{(機器,app):%}, next:{(from,app):秒}}."""
    S = st(win); now = time.time(); c = S.get('calc')
    if c and now - c['t'] < keep: return c
    C = cfg(win); on = bool(C.get('enabled')); W = C.get('tier_weight') or {}; fl = _n(C.get('floor'), 0, 50, 5)
    def w(t): return _n(W.get(str(t)), 0.1, 100, 1.0)
    b = C.get('boost')
    if b and float(b.get('until') or 0) <= now: C['boost'] = b = None; cfg_save(win)
    with S['lk']:
        for k in [k for k, v in S['rep'].items() if now - v['t'] > 3600]: S['rep'].pop(k, None)
        live = {k: v for k, v in S['rep'].items() if now - v['t'] < DEAD}
    ms = list(dict.fromkeys(list(MACH) + sorted({k[0] for k in live} | {a['machine'] for v in live.values() for a in v['acts']})))
    M = {}
    for m in ms:
        R = [v for k, v in live.items() if k[0] == m]; idl = [v['idle_s'] for v in R if v.get('idle_s') is not None]
        mc = dict(DEF['machines']['1060'], **((C.get('machines') or {}).get(m) or {})); idle_s = min(idl) if idl else None
        active = idle_s is not None and idle_s < _n(mc.get('idle_after_min'), 1, 600, 10) * 60
        res = _n(mc.get('reserve_active'), 0, 90, 20) if active else max(_n(mc.get('reserve_idle'), 0, 90, 5), fl)
        sy = max((v for v in R if v.get('sys')), key=lambda v: v['t'], default=None)
        if sy and not (sy['sys'] or {}).get('gpus'):                            # V1.6.44 同一台的 SortCut 也在回報，它不知道有兩張卡：以前輪流蓋掉，1080 一下有一下沒有
            g_ = next((v['sys']['gpus'] for v in sorted(R, key=lambda v: -v['t']) if (v.get('sys') or {}).get('gpus')), None)
            if g_: sy = dict(sy, sys=dict(sy['sys'], gpus=g_))
        if sy and not (sy['sys'] or {}).get('net'):                             # V1.6.49 網路只有 TikLive 會報，不要被同一台別的軟體蓋掉
            n_ = next((v['sys']['net'] for v in sorted(R, key=lambda v: -v['t']) if (v.get('sys') or {}).get('net')), None)
            if n_: sy = dict(sy, sys=dict(sy['sys'], net=n_))
        M[m] = {'avo': round(100 - res), 'active': active, 'idle_s': None if idle_s is None else round(idle_s), 'reserve_now': round(res), 'avail': round(100 - res), 'sys': sy['sys'] if sy else None, 'seen': round(max([v['t'] for v in R] or [0]))}
    L = {}
    for (frm, app), v in live.items():
        for ix, a in enumerate(v['acts']):
            lk_ = f"{app}@{a['machine']}" in (C.get('locked_top') or [])
            L.setdefault(a['machine'], []).append({'k': (frm, app, a['id']), 'app': app, 'frm': frm, 'a': a, 'tier': _tier(C, app, a['id'], a['machine']), 'lock': lk_, 'ix': ix,
                                                   'hold': (not lk_) and _held(C, app, a['id'], a['machine']),      # V1.5.66 鎖定最高的（1060 的錄影）不能被按停
                                                   'boost': bool(b and b.get('app') == app and (not b.get('action') or b.get('action') == a['id']) and (not b.get('machine') or b.get('machine') == a['machine'])),
                                                   'since': (v.get('since') or {}).get(a['id'], ('', now))[1], 'use': v.get('use') or {}})
    ACT = {}; CPU = {}; NXT = {}; Y = S['yield']
    for m in ms:
        X = L.get(m) or []; av = M[m]['avail']; lk = [x for x in X if x['lock']]
        # 這台有鎖定最高的（1060 的 TikLive）：別人能用的＝可分配量，再跟它自己說的「可以給別人多少」取小的
        lcap = min([x['use']['cap'] for x in lk if x['use'].get('cap') is not None] or [100])
        avo = max(fl, min(av, lcap)) if lk else av; M[m]['avo'] = round(avo); PF = {}
        for x in X:
            ACT[x['k']] = {'go': True, 'share': 100 if (x['lock'] or x['a']['kind'] != 'compute' or not on) else round(avo), 'unload': False, 'tier': x['tier'], 'lock': x['lock'], 'why': '', 'hold': x['hold'], 'boost': x['boost'], 'rank': 99}
            if on and x['hold']:                                                # V1.5.66 按了「先停這個」：這個功能不做（不管它是用顯示卡還是 CPU），其他照常
                ACT[x['k']].update(go=False, share=0, why='在效能調度按了「先停」')
                if x['a']['state'] == 'run': NXT[(x['frm'], x['app'])] = 2
        want = [x for x in X if x['a']['kind'] == 'compute' and x['a']['state'] in ('run', 'wait') and not x['lock'] and not x['hold']]
        if on and want:
            rk = lambda x: (1 if x['boost'] else 0, x['tier'])
            ex = sorted([x for x in want if x['a']['exclusive'] or x['boost']], key=lambda x: (-rk(x)[0], -rk(x)[1], x['a']['state'] != 'run', x['since']))
            own = None
            if ex:
                top = ex[0]; grp = [x for x in want if x['boost']] if (top['boost'] and not top['a']['exclusive']) else [top]
                oth = [x for x in want if not any(x is g for g in grp)]
                if not oth or rk(top) >= max(rk(x) for x in oth): own = (top, grp, oth)
            if own:                                                             # 有人拿整張卡（要整張卡的工作、或絕對優先）：別人停下來讓
                top, grp, oth = own; yk = Y.get(m)
                if not yk or yk['k'] != top['k']: yk = Y[m] = {'k': top['k'], 't': now}
                blk = [x for x in oth if x['a']['state'] == 'run']
                lim = max(DEAD, min(180.0, max([x['a'].get('eta_s') or 0 for x in blk] or [0])))    # 快做完的讓它做完：最多等 3 分鐘
                ready = not blk or now - yk['t'] > lim
                for x in oth:
                    ACT[x['k']].update(go=False, share=0, unload=True, why=f"讓給 {top['app'] if x['app'] != top['app'] else top['a']['label']}")      # V1.5.68 讓給同一套的另一個功能：寫功能的名字
                    if x['a']['state'] == 'run': NXT[(x['frm'], x['app'])] = 2
                sw = sum(w(x['tier']) for x in grp)
                for x in grp:
                    ACT[x['k']].update(go=ready, share=round(avo * w(x['tier']) / sw) if len(grp) > 1 else round(avo), why='' if ready else '等別人讓出來')
                    if not ready: NXT[(x['frm'], x['app'])] = 2
            else:                                                               # 照順位分；要整張卡、但順位不夠的排隊
                sh = [x for x in want if not x['a']['exclusive']]; exr = [x for x in want if x['a']['exclusive']]
                hi = max(sh, key=lambda z: z['tier'], default=None)
                for x in exr:
                    ACT[x['k']].update(go=False, share=0, why=f"等 {hi['app']}" if hi else '排隊')
                    if x['a']['state'] == 'run': NXT[(x['frm'], x['app'])] = 2
                blk = [x for x in exr if x['a']['state'] == 'run']; hold_ = False     # 它手上那一段還沒停：順位高的先等一下（一樣最多 3 分鐘）
                if blk:
                    yk = Y.get(m)
                    if not yk or yk['k'] != ('pre', m): yk = Y[m] = {'k': ('pre', m), 't': now}
                    hold_ = now - yk['t'] <= max(DEAD, min(180.0, max([x['a'].get('eta_s') or 0 for x in blk] or [0])))
                else: Y.pop(m, None)
                Z = _split(C, m, sh, avo, w); sw = sum(w(x['tier']) for x in sh) or 1.0; pn_ = _pins(C, m)[0]
                if pn_ and any(f"{x['app']}/{x['a']['id']}" in pn_ for x in sh):    # V1.5.85 那一套的 CPU 跟著微調：顯示卡的份量變成原本的幾成，CPU 也是幾成
                    for ap in {x['app'] for x in sh}: xs = [x for x in sh if x['app'] == ap]; PF[ap] = sum(Z[x['k']] for x in xs) / max(0.1, sum(avo * w(x['tier']) / sw for x in xs))
                for x in sh:
                    ACT[x['k']].update(share=max(1, round(Z[x['k']])), pin=f"{x['app']}/{x['a']['id']}" in pn_)
                    if hold_: ACT[x['k']].update(go=False, why=f"等 {blk[0]['app']} 做完這一段"); NXT[(x['frm'], x['app'])] = 2
        else: Y.pop(m, None)
        work = {}; lapp = {x['app'] for x in lk}                                 # CPU：這台有工作的各套照順位分
        for x in X:
            if x['a']['state'] in ('run', 'wait') and x['app'] not in lapp and not (on and x['hold']): work[x['app']] = max(work.get(x['app'], 0), x['tier'])
        bapp = b['app'] if (on and b and any(x['boost'] and x['a']['state'] in ('run', 'wait') for x in X)) else None
        for app in {x['app'] for x in X}:
            if not on or app in lapp: CPU[(m, app)] = 100
            elif bapp: CPU[(m, app)] = round(avo) if app == bapp else round(fl)
            else:
                t = work.get(app) or _tier(C, app, '*')
                CPU[(m, app)] = max(round(fl), round(avo * w(t) / (w(t) + sum(w(tt) for a2, tt in work.items() if a2 != app))))
        fz = S.get('flash')
        if on and fz and fz['m'] == m and fz['until'] > now and not lk:           # V1.5.97 🔍 使用者正在搜尋：這台先讓它（幾秒）
            for x in X:
                if x['app'] == 'TikLive' and x['a']['id'] in ('conv', 'ask'): continue      # V1.6.76 幫 1060 轉檔不讓（1060 順暢是原則）
                if x['a']['kind'] == 'compute' and x['a']['state'] in ('run', 'wait') and not x['hold']: ACT[x['k']].update(go=False, share=0, unload=False, why='先讓你搜尋、問問題（幾秒）'); NXT[(x['frm'], x['app'])] = 2
            for app in {x['app'] for x in X}: CPU[(m, app)] = round(avo) if app == 'TikLive' else round(fl)
            PF = {}
        if PF and on and not bapp:
            q = {a: CPU[(m, a)] * PF.get(a, 1.0) for a in work}; k_ = min(1.0, avo / max(1.0, sum(q.values())))
            for a in q: CPU[(m, a)] = max(round(fl), round(q[a] * k_))
        M[m]['cards'], M[m]['lab'] = _cards(win, C, m, X, M[m]['sys'], ACT, NXT, on)
        kc = _cpuk(S, m, M[m]['sys'], M[m]['avo'], live, now) if on and not lk else _cpuk(S, m, M[m]['sys'], 100 - M[m]['reserve_now'] - 10, live, now) if on else 1.0      # V1.6.44 留給你的那一份不要被衝破
        if M[m]['lab'] and not lk:                                              # 實驗室要全力：CPU 也先給它
            for app in {x['app'] for x in X}: CPU[(m, app)] = round(avo) if app == 'TikLive' else round(fl)
        yo = max((v['other'] for k, v in live.items() if k[0] == m and v.get('other')), key=lambda z: z['gpu'], default=None) if m != '1060' and not lk else None
        cv = next((x for x in X if on and not lk and x['app'] == 'TikLive' and x['a']['id'] == 'conv' and x['a']['state'] in ('run', 'wait') and not x['hold'] and not x['a'].get('mild')), None)
        if cv:
            fr_ = 0                                                             # V1.6.63 使用者 12/30：C 槽快滿 → 3060 先停 TikLive 其他的 AI 判斷，專心幫 1060 轉檔（別套照順位；你按先做、強制繼續的照跑）
            for x in X:
                if x is cv or x['a']['id'] == 'ask' or x['app'] != 'TikLive' or x['a']['kind'] != 'compute' or x['a']['state'] not in ('run', 'wait') or x['hold'] or x['boost'] or int((C.get('forces') or {}).get(f"TikLive/{x['a']['id']}@{m}") or 0): continue
                fr_ += ACT[x['k']]['share']; ACT[x['k']].update(go=False, share=0, unload=True, why='C 槽快滿，先幫 1060 轉檔'); NXT[(x['frm'], x['app'])] = 2
            if ACT[cv['k']]['go']: ACT[cv['k']]['share'] = min(round(avo), ACT[cv['k']]['share'] + fr_)      # 停下來的份量給它
        M[m]['you'] = dict(yo, on=int(on and C.get('yield_me') is not False)) if yo else None
        if yo and M[m]['you']['on']:                                            # V1.6.59 使用者在玩遊戲、用別的程式：這台四套的顯示卡工作全部停、放掉顯示記憶體；別台照常
            for x in X:
                i_ = x['a']['id']; r_ = ACT[x['k']]
                if x['a']['kind'] != 'compute' or r_['hold'] or i_.startswith('comfy_desk') or int((C.get('forces') or {}).get(f"{x['app']}/{i_}@{m}") or 0): continue      # 你自己在 ComfyUI 按的、按了強制繼續的照跑
                r_.update(go=False, share=0, unload=True, now=1, why='你在用顯示卡')
                if x['a']['state'] in ('run', 'wait'): NXT[(x['frm'], x['app'])] = 2
            for app in {x['app'] for x in X}: CPU[(m, app)] = max(2, round(CPU[(m, app)] / 2))
        if kc < 1:
            for app in {x['app'] for x in X} - lapp: CPU[(m, app)] = max(2, round(CPU[(m, app)] * kc))      # 鎖定最高的（1060 的錄影）永遠不收
        c_ = (M[m]['sys'] or {}).get('cpu')
        if on and lk and c_ is not None:                                        # V1.6.45 使用者 12/28 22:09：「一零六零要更嚴格，TikLive 是主要的功能，其他功能不准去影響到它」→ 一忙就叫別的整個停，鬆下來一分鐘才放
            hb = S.setdefault('strict', {}); top_ = 100 - M[m]['reserve_now'] - 10
            if c_ >= top_: hb[m] = now
            if now - hb.get(m, 0) < 60:
                for x in X:
                    if x['app'] not in lapp and not ACT[x['k']]['hold']:
                        ACT[x['k']].update(go=False, share=0, unload=True, now=1, why='1060 在忙，先讓錄影')
                        if x['a']['state'] == 'run': NXT[(x['frm'], x['app'])] = 2
        M[m]['cpuk'] = round(kc, 2)
    by = {}                                                                     # V1.5.66 先後（rank）：每一套自己的功能排一排——⚡ 先做的最前面、再照順位高到低、同順位照它自己列的順序；按了先停的排最後
    for xs in L.values():
        for x in xs: by.setdefault((x['frm'], x['app']), []).append(x)
    for xs in by.values():
        for r_, x in enumerate(sorted(xs, key=lambda x: (1 if x['hold'] else 0, 0 if x['boost'] else 1, -x['tier'], x['ix'])), 1): ACT[x['k']]['rank'] = r_
    c = S['calc'] = {'t': now, 'on': on, 'boost': dict(b) if b else None, 'M': M, 'act': ACT, 'cpu': CPU, 'next': NXT}
    return c


def waitn(win, app, a, m):
    """這個功能還有幾件在等：它自己報的；舊帳號整理的在 1060 這邊算（被先停的時候不會派過去，3060 不知道）."""
    q = a.get('q')
    if q is None and app == 'TikLive' and a['id'] == 'old_acct' and m == '3060':
        c = st(win).get('oldq')
        if not c or time.time() - c[0] > 60:
            try: n = G(win)['_side_module']('oldrun').left(real(win))
            except Exception: n = None
            c = st(win)['oldq'] = (time.time(), n)
        q = c[1]
    if app == 'TikLive' and m == '3060' and a['id'] in ('motion', 'ai_dance'):  # 排隊在 1060 這邊，3060 只知道手上那一件
        try:
            w = real(win); n = int(((w._jh_S() if a['id'] == 'motion' else w.__dict__.get('_hlp_s') or {}) or {}).get('qn' if a['id'] == 'motion' else 'ai_qn') or 0); q = max(int(q or 0), n) or q
        except Exception: pass
    return q


def spare_card(win, m='3060'):
    """V1.6.43 那台有沒有另一張好的、沒有調成 0% 的顯示卡（實驗室用原本那張的時候，背景的 AI 可以過去）."""
    v = st(win).get('rep', {}).get((m, 'TikLive')); P = (cfg(win).get('cards') or {}).get(m) or {}
    return bool(v and time.time() - v['t'] < DEAD and any(g['n'] != m and not g['bad'] and P.get(g['n'], 100) > 0 for g in ((v.get('sys') or {}).get('gpus') or [])))


def labhold(win):
    """1060：3060 整台讓給唱歌實驗室了嗎？兩張卡的話不用整台讓，另一張接著做."""
    w = real(win); return time.time() < float((w.__dict__.get('_slab') or {}).get('hold') or 0) and not spare_card(w)


def _cpuk(S, m, sy, avo, live, now):
    """V1.6.44 使用者 12/28 21:50：「明明設二十趴，還是會衝破…一樣讓我設二十趴，但是更保守的往下抓」「後台在跑，我電腦還是要用順順的」.
    看整台真的用了多少（含沒接調度的程式），目標比你設的再低 8%：超過就馬上收，低於就慢慢放. 回 0.05～1（大家的份量一起乘）."""
    D = S.setdefault('cpuk', {}); k, t, c0 = D.get(m, (0.9, 0.0, None)); c = (sy or {}).get('cpu')
    if c is None: return min(k, 0.9) if t and now - t < 120 else 0.9
    if now - t >= 4:
        goal = max(20.0, avo - 8.0); a = c if c0 is None else c * 0.6 + c0 * 0.4      # 稍微平均一下，不要跟著一瞬間跳
        if c >= 97: k *= 0.8                                                     # 滿了：馬上收兩成
        elif a > goal: k *= max(0.75, 1 - (a - goal) / 100.0 * 1.2)
        elif a < goal - 6: k += 0.03 if c < 90 else 0
        k = max(0.05, min(1.0, k)); D[m] = (k, now, a)
    return k


LABG = ('sgr', 'sgl', 'sgw', 'sgv')                                            # 實驗室裡會用顯示卡的：輸出、找臉、歌詞、拆人聲


def _lab_cpu(win, m):
    """那台實驗室手上的都只用 CPU（算指紋、分組、對齊、準備片段）→ True；不知道在做什麼 → False（照舊全部讓）."""
    try: K = [str(c['job'].get('kind')) for w, c in G(win)['_side_module']('singlab').lab_runs(real(win)) if w == m]
    except Exception: return False
    return bool(K) and not any(k in LABG for k in K)


def _cards(win, C, m, X, sy, ACT, NXT, on):
    """V1.6.43 使用者 12/28 21:30：「3060 百分之九十、1080 百分之二十，讓我自由調整；玩遊戲就 3060 零、1080 一百；用實驗室的時候 3060 優先、全力、當下直接跑，別的能暫停就暫停，不能就停掉下次重跑，能轉給 1080 更好」.
    只管顯示卡的工作；TikLive 看跳舞那幾個自己會換到另一張，不在這裡停. 回 (每張卡可以用的 %, 實驗室在不在)."""
    S = st(win); now = time.time(); G2 = (sy or {}).get('gpus') or []; P = (C.get('cards') or {}).get(m) or {}; cp = {g['n']: int(P.get(g['n'], 100)) for g in G2}
    sl = m == '3060' and now < float((real(win).__dict__.get('_slab') or {}).get('hold') or 0)
    dl = any(x['app'] == 'TikLive' and x['a']['id'] == 'dance_lab' and x['a']['state'] == 'run' and not x['hold'] for x in X) or any(g['lab'] for g in G2)
    if dl and _lab_cpu(win, m): dl = False                                       # V1.6.69 實驗室現在這一步只用 CPU：顯示卡不要空著
    if (sl or dl) and m != '1060': S.setdefault('labt', {})[m] = now
    lab = m != '1060' and now - S.get('labt', {}).get(m, 0) < 20                 # 兩個實驗室工作中間的幾秒不要一停一放
    for x in X:
        q = (C.get('gpin') or {}).get(f"{x['a']['id']}@{m}") if G2 and x['app'] == 'TikLive' else ''
        if q in cp: ACT[x['k']]['card'] = q                                     # 你指定這個功能用哪張
    if not on: return cp, False
    ot = any(g['n'] != m and not g['bad'] and cp[g['n']] > 0 for g in G2); z0 = bool(G2) and cp.get(m, 100) <= 0
    for x in X:
        i = x['a']['id']; r = ACT[x['k']]
        if x['lock'] or x['a']['kind'] not in ('compute', 'encode') or x['app'] == 'TikLive' and (i in ('motion', 'ai_dance', 'yt_old', 'old_acct', 'stt') and ot or i == 'sing' and (sl or ot)): continue
        if lab and not z0 and x['app'] == 'TikLive' and i == 'conv' and not x['a'].get('mild'): continue      # V1.6.67 C 槽快滿：轉檔不用等實驗室（壓縮是顯示卡另一塊在做）
        if lab or z0:
            if r['hold']: continue
            r.update(go=False, share=0, unload=True, now=1, why='實驗室先用，做完接著做' if lab else f'{m} 這張顯示卡你調成 0%')
            if x['a']['state'] == 'run': NXT[(x['frm'], x['app'])] = 2
        elif G2 and x['a']['kind'] == 'compute': r['share'] = min(r['share'], cp.get(m, 100))
    return cp, lab


def blocked(win, app, a, m):
    """被誰、為什麼停著：它自己報的；TikLive 的幫手被唱歌實驗室占著時，1060 這邊才知道."""
    if a.get('blk'): return a['blk']
    if app == 'TikLive' and m == '3060' and a['id'] != 'sing' and labhold(win) and not (a.get('state') == 'run'): return '唱歌實驗室在用這台'
    return ''


def stuck(x, on, rev, app, now):
    """按了繼續一分鐘還沒動：寫為什麼（使用者：不知道是誰停的、解不開）."""
    if x['hold'] or not x['fc'] or not 60 <= now - x['fc'] < 86400 or x['state'] == 'run': return ''
    if not on: return '那套軟體沒開（或電腦關著）'
    if x['blk']: return '還被停著：' + x['blk'] + ('（它要先更新才會聽調度）' if app != 'TikLive' and rev < 4 else '')
    if x['why']: return x['why']
    return '有東西在等，還沒開始' if x['state'] == 'wait' or (x.get('q') or 0) > 0 else ''


def alerts(win, out):
    """被你按了先停、可是有東西在等的（使用者 12/26 04:24：「要秀出來讓我知道；有額外的效能要提示我要不要放行」）. free＝那台顯示卡這幾分鐘平均很閒."""
    G_ = st(win).get('gavg') or {}; now = time.time(); L = []
    for m, M in out.items():
        g = G_.get(m); ok = g and now - g[0] < 30 and now - g[2] >= 180; use = round(g[1]) if ok else None
        for a in M['apps']:
            if not a['on']: continue
            for x in a['actions']:
                if (x['hold'] or x.get('blk')) and not x['lock'] and (x['state'] in ('wait', 'run') or (x.get('q') or 0) > 0): L.append({'blk': '' if x['hold'] else x['blk'], 'm': m, 'app': a['app'], 'id': x['id'], 'label': x['label'], 'q': x.get('q'), 'gpu': use, 'free': int(bool(ok and use < 50 and ((M['sys'] or {}).get('cpu') or 0) < 75))})
    for m, M in out.items():                                                    # V1.6.22 說在跑、進度很久沒動的：放最前面
        L += [{'blk': '', 'm': m, 'app': a['app'], 'id': x['id'], 'label': x['label'], 'q': x.get('q'), 'gpu': None, 'free': 2, 'still': x['still']} for a in M['apps'] if a['on'] for x in a['actions'] if x.get('still')]
    seen = set()
    for m, M in out.items():                                                    # V1.6.29 要使用者自己動手才會好的（打開 ComfyUI、缺模型…）：最前面；同一句只列一次
        for a in M['apps']:
            for x in a['actions'] if a['on'] else ():
                if x.get('ask') and (a['app'], x['ask']) not in seen: seen.add((a['app'], x['ask'])); L.append({'blk': '', 'm': m, 'app': a['app'], 'id': x['id'], 'label': x['label'], 'q': None, 'gpu': None, 'free': 3, 'ask': x['ask']})
    try:                                                                        # V1.6.56 4080 接到沒說過的網路：先省著用，請他說是哪裡
        H_ = G(win)['_side_module']('hlp2'); p_ = H_.pub(win)
        if p_['awake'] and p_['neti'] and p_['net'] == 'new': L.append({'blk': '', 'm': '4080', 'app': 'TikLive', 'id': 'net', 'label': '網路', 'q': None, 'gpu': None, 'free': 3, 'ask': '接到新的網路，先省著用；到「工具」的「幫手電腦」按這裡是公司，還是可以全速'})
    except Exception: pass
    R_ = cfg(win).get('rels') or {}; L = [x for x in L if x.get('ask') or x.get('still') or not (x['blk'] and '按了' not in x['blk'] and f"{x['app']}/{x['id']}@{x['m']}" in R_)]      # 已經放行、只是在讓別人的：不用再問要不要放行
    return sorted(L, key=lambda x: -x['free'])[:20]


def state(win, can=False):
    """調度 App 和其他軟體「只能看」的畫面都讀這個（沒有金鑰）."""
    S = st(win); A = calc(win, 3.0 if _busy(win) else 0.5); C = cfg(win); now = time.time(); cat = _cat(win)
    with S['lk']: rep = dict(S['rep'])
    def mach(m):
        x = A['M'].get(m) or {'active': False, 'idle_s': None, 'reserve_now': 5, 'sys': None, 'seen': 0}
        return {'seen': x['seen'], 'active': x['active'], 'idle_s': x['idle_s'], 'reserve_now': x['reserve_now'], 'avo': x.get('avo'), 'pin': int(bool(_pins(C, m)[0])), 'sys': x['sys'], 'cards': x.get('cards') or None, 'lab': int(x.get('lab') or 0), 'you': x.get('you'), 'apps': []}
    out = {m: mach(m) for m in A['M']}
    for (frm, app) in sorted(set(cat) | set(rep)):
        v = rep.get((frm, app)); onl = bool(v and now - v['t'] < DEAD); cv = cat.get((frm, app)) or {}
        if not onl and frm not in MACH and frm in {q['n'] for z in rep.values() for q in (z.get('sys') or {}).get('gpus') or []}: continue      # V1.6.42 認錯的那台「1080」：其實是別台裡面的一張卡，不要一直留一格
        acts = v['acts'] if onl else [dict(a, state='idle', prog=None, note='') for a in (cv.get('acts') or (v or {}).get('acts') or [])]
        by = {}
        for a in acts: by.setdefault(a.get('machine') or frm, []).append(a)
        for m, la in by.items():
            rows = []
            for a in la:
                g = A['act'].get((frm, app, a['id'])) if onl else None
                sp = (a.get('sp') or (singsp(win, m) if app == 'TikLive' and a['id'] == 'sing' and m in ('3060', '4080') else None)) if onl else None
                pl = _pool(win, app, a['id'], m, onl); et = _eta(S, app, a['id'], m, sp, (pl or {}).get('L') or a.get('wk'), a.get('left')) if onl else None
                rows.append({'gc': a.get('gc') or [] if onl else [], 'gp': (C.get('gpin') or {}).get(f"{a['id']}@{m}") or '' if app == 'TikLive' else '', 'gs': int(app == 'TikLive' and a['id'] in CARDF), 'bad': a.get('bad') or 0 if onl else 0, 'ask': a.get('ask') or '' if onl else '', 'all': a.get('all') if onl else None, 'got': a.get('got') or '' if onl else '', 'cur': a.get('cur') if onl else None, 'wk': a.get('wk') or [] if onl else [], 'pool': pl, 'eta': et, 'still': a.get('still') or 0 if onl else 0, 'rel': int((C.get('rels') or {}).get(f"{app}/{a['id']}@{m}") or 0), 'sp': dict(sp, p=spshare(S, app, a['id'], m)) if sp else None, 'ab': a.get('ab') or '', 'id': a['id'], 'label': a.get('label') or a['id'], 'kind': a.get('kind'), 'exclusive': bool(a.get('exclusive')), 'state': a.get('state'), 'prog': a.get('prog'), 'note': a.get('note') or '', 'limit': a.get('limit'), 'lim': _limit(C, app, a['id'], m),
                             'go': g['go'] if g else True, 'share': g['share'] if g else None, 'unload': g['unload'] if g else False, 'why': g['why'] if g else '',
                             'tier': g['tier'] if g else _tier(C, app, a['id'], m), 'lock': g['lock'] if g else (f'{app}@{m}' in (C.get('locked_top') or [])),
                             'hold': g.get('hold', False) if g else _held(C, app, a['id'], m), 'boost': bool(g and g.get('boost')), 'pin': bool(g and g.get('pin')), 'rank': g.get('rank', 99) if g else 99, 'q': waitn(win, app, a, m) if onl else None, 'blk': blocked(win, app, a, m) if onl else '', 'fc': int((C.get('forces') or {}).get(f"{app}/{a['id']}@{m}") or 0), 'hp': a.get('hp') or ('1060' if app == 'TikLive' and m != '1060' else '')})
            for x_ in rows: x_['stk'] = stuck(x_, onl, int((v or {}).get('rev') or 0), app, now)
            out.setdefault(m, mach(m))['apps'].append({'rev': int((v or {}).get('rev') or 0) if onl else 0, 'app': app, 'from': frm, 'ver': (v or cv).get('ver') or '', 'seen': round(v['t']) if v else round(cv.get('t') or 0), 'on': onl, 'actions': rows,
                                                       'cu': (v or {}).get('use', {}).get('cpu') if onl and frm == m else None, 'cs': A['cpu'].get((m, app)) if onl and A['on'] else None, 'wk': bool(onl and any(a['state'] == 'run' for a in la)),   # V1.5.79 實際用多少 CPU、分到多少
                                                       'hp24': helped(S, m) if app == 'TikLive' and onl else None, 'obey': (v or {}).get('obey') if onl else None, 'ui': int((v or {}).get('ui') or 0) if onl else 0})
    for m in [m for m, v in out.items() if m not in MACH and not any(a['on'] for a in v['apps'])]: out.pop(m)      # V1.6.49 使用者 12/28 23:42：1080 拔掉了，那一欄拿掉（三欄）
    for m, v in list((S.get('hnote') or {}).items()):                           # V1.5.58 幫手自己說「還沒連上中央」：寫在那台的格子裡，不用跑去那台看
        if now - v['t'] < 90 and not v['ok'] and m in out and not any(a['on'] for a in out[m]['apps']): out[m]['hint'] = f"這台的 TikLive（V{v['ver']}）還沒連上中央：{v['why']}"
    try: pt = (G(win)['_side_module']('schedq').get(real(win)) or {}).get('_parts') if central_on(win) else None
    except Exception: pt = None
    if pt and '1060' in out: out['1060']['parts'] = pt                           # V1.6.44 還欠幾支（四個來源）
    return {'ok': True, 'v': 2, 't': round(now), 'enabled': A['on'], 'boost': A['boost'], 'alerts': alerts(win, out), 'machines': out, 'settings': copy.deepcopy(C), 'me': me(win), 'can': bool(can), 'ver': str(G(win).get('APP_VERSION') or ''), 'spec': SPEC}


def _unpin(C, k):
    """重新選了高／中／低：那個功能的微調拿掉，照順位."""
    a, _, m = k.partition('@')
    for mm, d in list((C.get('pcts') or {}).items()):
        if m and mm != m: continue
        for x in [x for x in (d.get('v') or {}) if x == a or (a.endswith('/*') and x.startswith(a[:-1]))]: d['v'].pop(x)
        if not d.get('v'): C['pcts'].pop(mm, None)


def set_cfg(win, d):
    """調度 App 改設定：只收這四樣（留給我、順位、總開關；絕對優先走 boost）."""
    if not isinstance(d, dict): return {'ok': False, 'message': '格式不對'}
    C = cfg(win); n = 0
    if 'enabled' in d: C['enabled'] = bool(d['enabled']); n += 1
    if isinstance(d.get('yield_me'), bool): C['yield_me'] = d['yield_me']; n += 1      # V1.6.59 我在用就讓路（沒設過＝開）
    for m, v in (d.get('machines') if isinstance(d.get('machines'), dict) else {}).items():
        m = _id(m, 16)
        if not m or not isinstance(v, dict): continue
        o = C.setdefault('machines', {}).setdefault(m, dict(DEF['machines']['1060']))
        for k, lo, hi in (('reserve_active', 0, 90), ('reserve_idle', 0, 90), ('idle_after_min', 1, 240)):
            x = _n(v.get(k), lo, hi)
            if x is not None: o[k] = int(round(x)); n += 1
    for k, v in (d.get('tiers') if isinstance(d.get('tiers'), dict) else {}).items():
        x = _n(v, 1, 3)
        if x is not None and re.fullmatch(r'[0-9A-Za-z_\-]{1,24}/(\*|[0-9A-Za-z_\-]{1,32})(@[0-9A-Za-z_\-]{1,16})?', str(k)) and (str(k) in C['tiers'] or len(C['tiers']) < 300): C['tiers'][str(k)] = int(round(x)); n += 1; _unpin(C, str(k))   # V1.5.66 後面可以加 @哪一台
    for k, v in (d.get('holds') if isinstance(d.get('holds'), dict) else {}).items():      # V1.5.66 先停／放行：某一台的某個功能
        if not re.fullmatch(r'[0-9A-Za-z_\-]{1,24}/[0-9A-Za-z_\-]{1,32}@[0-9A-Za-z_\-]{1,16}', str(k)): continue
        H_ = C.setdefault('holds', {})
        C['log'] = (C.get('log') or [])[-19:] + [[round(time.time()), str(k), 2 if v == 'go' else 0 if v else 1]]      # 最近 20 次停、繼續（只有軟體、功能、機器）
        R_ = C.setdefault('rels', {}); R_.pop(str(k), None); st(win).setdefault('reld', {}).pop(str(k), None)
        if v == 'go':                                                           # V1.6.22 使用者 12/27 03:21：「放行＝我沒有要它停，也沒有要它馬上執行」→ 解開一次暫停，之後照順位排隊、該讓就讓
            C['holds'].pop(str(k), None); C.setdefault('forces', {}).pop(str(k), None); R_[str(k)] = round(time.time()); n += 1
            for z in sorted(R_, key=R_.get)[:-200]: R_.pop(z)
            continue
        F_ = C.setdefault('forces', {})                                          # V1.6.06 使用者 12/26 04:25：「我按繼續，別的軟體擋它的通通聽調度的」→ 放行＝記下時間，回報時帶 force 給那一套；按先停就取消
        if v:
            if str(k) in H_ or len(H_) < 200: H_[str(k)] = True; F_.pop(str(k), None); n += 1
        else:
            H_.pop(str(k), None); F_[str(k)] = round(time.time()); n += 1
            for z in sorted(F_, key=F_.get)[:-200]: F_.pop(z)
            if str(k).startswith('TikLive/') and str(k).endswith('@3060'):      # 唱歌實驗室占著 3060 的：按繼續就還回來
                sl_ = real(win).__dict__.get('_slab')
                if isinstance(sl_, dict) and sl_.get('hold'): threading.Thread(target=lambda: G(win)['_side_module']('singlab').hold_off(real(win)), name='TikLiveSlabOff', daemon=True).start()
    for k, v in (d.get('limits') if isinstance(d.get('limits'), dict) else {}).items():     # V1.5.79 速度上限：某一台的某個功能；0＝自動
        x = _n(v, 0, 5000)
        if x is None or not re.fullmatch(r'[0-9A-Za-z_\-]{1,24}/[0-9A-Za-z_\-]{1,32}@[0-9A-Za-z_\-]{1,16}', str(k)): continue
        L_ = C.setdefault('limits', {}); x = int(round(x))
        if x and (str(k) in L_ or len(L_) < 100): L_[str(k)] = x; n += 1
        elif not x: L_.pop(str(k), None); n += 1
    for m, v in (d.get('pcts') if isinstance(d.get('pcts'), dict) else {}).items():         # V1.5.85 微調百分比：一次送這台正在分的那幾個；加起來不能超過可以分的；空的＝恢復自動
        m = _id(m, 16); PC = C.setdefault('pcts', {})
        if not v:
            PC.pop(m, None); n += 1; continue
        cap = ((calc(win, 0.0)['M'].get(m)) or {}).get('avo') or 0
        if not isinstance(v, dict) or not cap or len(v) > 32 or not all(re.fullmatch(r'[0-9A-Za-z_\-]{1,24}/[0-9A-Za-z_\-]{1,32}', str(k)) and _n(x, -1, 101) is not None and 1 <= _n(x, -1, 101) <= 100 for k, x in v.items()): return {'ok': False, 'message': '數字不對：每個至少 1%'}
        V = {str(k): int(round(float(x))) for k, x in v.items()}; t_ = sum(V.values())
        if t_ > cap: return {'ok': False, 'message': f'加起來 {t_}%，現在最多只能分 {cap}%：先把別的降下來'}
        PC[m] = {'v': dict(list({**_pins(C, m)[0], **V}.items())[-60:]), 'free': cap - t_, 'cap': cap}; n += 1
    for k, v in (d.get('gpin') if isinstance(d.get('gpin'), dict) else {}).items():        # 這個功能用哪張卡：'ai_dance@3060' → '1080'；空的＝自動
        i, _, m = str(k).partition('@'); K_ = C.setdefault('gpin', {})
        if i not in CARDF or not re.fullmatch(r'\d{4}', m) or v and not re.fullmatch(r'\d{4}', str(v)): return {'ok': False, 'message': '不認得'}
        if v and len(K_) < 40: K_[str(k)] = str(v)
        else: K_.pop(str(k), None)
        n += 1
    for m, v in (d.get('cards') if isinstance(d.get('cards'), dict) else {}).items():       # V1.6.43 兩張顯示卡各用幾 %
        m = _id(m, 16); K_ = C.setdefault('cards', {})
        if not isinstance(v, dict) or not re.fullmatch(r'\d{4}', m) or m == '1060' or not 1 <= len(v) <= 4 or not all(re.fullmatch(r'\d{4}', str(k)) and _n(x, 0, 100) is not None and 0 <= float(x) <= 100 for k, x in v.items()): return {'ok': False, 'message': '數字不對：每張卡 0 到 100'}
        if m in K_ or len(K_) < 8: K_[m] = {str(k): int(round(float(x))) for k, x in v.items()}; n += 1
    if not n: return {'ok': False, 'message': '沒有可以改的東西'}
    cfg_save(win); st(win)['calc'] = None
    return {'ok': True}


def set_boost(win, d):
    if not isinstance(d, dict): return {'ok': False, 'message': '格式不對'}
    C = cfg(win)
    if d.get('off'): C['boost'] = None
    else:
        app = _id(d.get('app'), 24); mins = _n(d.get('minutes'), 1, 240, _n(C.get('boost_default_min'), 1, 240, 60))
        if not app: return {'ok': False, 'message': '沒有說是哪一套'}
        C['boost'] = {'app': app, 'action': _id(d.get('action')) or None, 'machine': _id(d.get('machine'), 16) or None, 'until': round(time.time() + mins * 60)}   # V1.5.66 可以只指定某一台的某個功能
    cfg_save(win); st(win)['calc'] = None
    return {'ok': True, 'boost': C['boost']}


# ---------- 小伺服器 ----------
def _send(h, code, obj, ct='application/json; charset=utf-8', cookie=None, cache=0):
    b = obj if isinstance(obj, (bytes, bytearray)) else (obj.encode('utf-8') if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False).encode('utf-8'))
    h.send_response(code); h.send_header('Content-Type', ct); h.send_header('Content-Length', str(len(b)))
    h.send_header('Cache-Control', f'public, max-age={cache}' if cache else 'no-store'); h.send_header('X-Content-Type-Options', 'nosniff'); h.send_header('Referrer-Policy', 'no-referrer')
    if ct.startswith('text/html'): h.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'self'")
    if cookie: h.send_header('Set-Cookie', cookie)
    h.end_headers(); h.wfile.write(b)


def _authed(win, h):
    """登入過的調度 App（cookie）."""
    m = re.search(r'(?:^|;\s*)sched_s=([A-Za-z0-9_\-]{20,80})', str(h.headers.get('Cookie') or ''))
    if not m: return False
    e = _sess(win).get(hashlib.sha256(m.group(1).encode()).hexdigest())
    return bool(e and e > time.time())


def vkey(k):
    """V1.5.56 只能看的金鑰：從回報金鑰算出來（算不回去）。只能讀狀態；不能回報、不能改設定."""
    return hmac.new(str(k).encode(), b'sched-view', hashlib.sha256).hexdigest()[:40] if k else ''


def _viewed(win, h):
    k = str(h.headers.get('X-Sched-View') or '')
    return bool(k) and hmac.compare_digest(k.encode('utf-8', 'ignore'), vkey(key(win)).encode())


def _keyed(win, h):
    k = str(h.headers.get('X-Sched-Key') or '')
    return bool(k) and hmac.compare_digest(k.encode('utf-8', 'ignore'), key(win).encode())


def _rate(win, h):
    """V1.5.57 自保：同一個來源 10 秒內超過 200 個請求就先不理（哪一套壞掉狂打，也拖不動 1060）。正常是每套 2～5 秒一次."""
    S = st(win); R = S.setdefault('rate', {}); now = time.time()
    try: ip = str(h.headers.get('X-Forwarded-For') or '').split(',')[0].strip()[:45] or str(h.client_address[0])
    except Exception: ip = '?'
    b = R.get(ip)
    if not b or now - b[0] > 10: b = R[ip] = [now, 0]
    b[1] += 1
    if len(R) > 256:
        for k in [k for k, v in list(R.items()) if now - v[0] > 10]: R.pop(k, None)
    if b[1] > 200: S['n_drop'] = int(S.get('n_drop') or 0) + 1; return True
    return False


def handle(win, h, method):
    from urllib.parse import urlsplit, parse_qs
    u = urlsplit(h.path); p = u.path.rstrip('/') or '/'; q = {k: v[0] for k, v in parse_qs(u.query).items()}; body = b''
    if method == 'POST':
        n = int(_n(h.headers.get('Content-Length'), -1, 1e9, -1))
        if n < 0 or n > 65536: return _send(h, 413, {'ok': False, 'message': '內容太大'})
        body = h.rfile.read(n) if n else b''
    def J():
        try: d = json.loads(body.decode('utf-8') or '{}')
        except Exception: return None
        return d if isinstance(d, dict) else None
    w = real(win); S = st(w)
    if not central_on(w): return _send(h, 404, {'ok': False, 'message': '這台不是中央'})
    if _rate(w, h): return _send(h, 429, {'ok': False, 'message': '太頻繁了，等幾秒再來'})
    if method == 'GET':
        if p in ('/', '/index.html'):
            return _send(h, 200, G(w)['_side_module']('sched_page').page(w, q), 'text/html; charset=utf-8')
        if p == '/view':                                                        # V1.5.56 公版畫面（只能看）：四套軟體都開這一頁，所以長得一模一樣
            S['n_view'] = int(S.get('n_view') or 0) + 1
            return _send(h, 200, G(w)['_side_module']('sched_page').page(w, q, True), 'text/html; charset=utf-8')
        if p == '/client.py':                                                   # V1.5.56 公版客戶端（只有程式，沒有任何資料、金鑰）
            try: return _send(h, 200, (Path(__file__).resolve().parent / 'sched_client.py').read_bytes(), 'text/plain; charset=utf-8', cache=300)
            except Exception: return _send(h, 404, b'', 'text/plain')
        if p == '/manifest.webmanifest':
            return _send(h, 200, {'name': '1 效能調度', 'short_name': '1 調度', 'start_url': './', 'scope': './', 'display': 'standalone', 'background_color': '#0b0f14', 'theme_color': '#0b0f14', 'lang': 'zh-Hant',
                                  'icons': [{'src': 'icon-192.png', 'sizes': '192x192', 'type': 'image/png'}, {'src': 'icon-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any maskable'}]}, 'application/manifest+json; charset=utf-8', cache=3600)
        if p in ('/icon-192.png', '/icon-512.png', '/apple-touch-icon.png'):
            import base64
            try: I = S.get('ico') or S.setdefault('ico', json.loads((Path(__file__).resolve().parent / 'sched_ico.json').read_text(encoding='utf-8')))
            except Exception: return _send(h, 404, b'', 'text/plain')
            return _send(h, 200, base64.b64decode(I['512' if '512' in p else '180' if 'apple' in p else '192']), 'image/png', cache=604800)
        if p == '/sw.js': return _send(h, 200, "self.addEventListener('fetch',()=>{});", 'text/javascript; charset=utf-8', cache=3600)
        if p == '/api/sched/ping': return _send(h, 200, {'ok': True, 'v': 2, 'app': 'Dispatch', 'spec': SPEC, 'report_s': 5, 'dead_s': int(DEAD), 'ver': str(G(w).get('APP_VERSION') or '')})
        if p == '/api/sched/state':
            a = _authed(w, h)
            if not a and not _keyed(w, h) and not _viewed(w, h): S['n_401'] = int(S.get('n_401') or 0) + 1; return _send(h, 401, {'ok': False, 'message': '要先登入（或帶金鑰）'})
            return _send(h, 200, state(w, can=a))
        if p == '/api/sched/key':
            if not _authed(w, h): return _send(h, 401, {'ok': False, 'message': '要先登入'})
            return _send(h, 200, {'ok': True, 'key': key(w), 'urls': urls(w)})
        return _send(h, 404, {'ok': False, 'message': '沒有這一頁'})
    if p == '/api/sched/report':
        if not _keyed(w, h): S['n_401'] = int(S.get('n_401') or 0) + 1; return _send(h, 401, {'ok': False, 'message': '金鑰不對'})
        return _send(h, 200, ingest(w, J()))
    if p == '/api/sched/login':
        d = J() or {}; now = time.time(); F = S['fails']; F[:] = [t for t in F if now - t < 300]
        if len(F) >= 8: return _send(h, 429, {'ok': False, 'message': '密碼錯太多次，5 分鐘後再試'})
        try: has = bool(w._web_pw_set())
        except Exception: has = False
        if not has: return _send(h, 403, {'ok': False, 'message': '1060 的 TikLive 還沒設定網頁密碼，設好才能登入'})
        if not w._web_pw_check(str(d.get('pw') or '')): F.append(now); return _send(h, 401, {'ok': False, 'message': '密碼不對'})
        tok = secrets.token_urlsafe(32); SS = _sess(w); SS[hashlib.sha256(tok.encode()).hexdigest()] = now + 180 * 86400
        for k in sorted(SS, key=SS.get)[:-20]: SS.pop(k, None)                  # 最多記 20 個登入
        try: _wr(w, 'sess.json', SS)
        except Exception: pass
        sec = '; Secure' if str(h.headers.get('X-Forwarded-Proto') or '').lower() == 'https' else ''
        return _send(h, 200, {'ok': True}, cookie=f'sched_s={tok}; Path=/; Max-Age=15552000; HttpOnly; SameSite=Lax{sec}')
    # 下面都是控制：只認登入，不認金鑰；而且要是這個頁面自己送的（多一個標頭，別的網站的表單送不出來）
    if not _authed(w, h) or str(h.headers.get('X-Sched') or '') != '1': return _send(h, 401, {'ok': False, 'message': '只有登入的調度 App 可以改'})
    d = J()
    if d is None: return _send(h, 400, {'ok': False, 'message': '格式不對'})
    if p == '/api/sched/set': return _send(h, 200, set_cfg(w, d))
    if p == '/api/sched/boost': return _send(h, 200, set_boost(w, d))
    if p == '/api/sched/key': return _send(h, 200, {'ok': True, 'key': key(w, renew=True) if d.get('renew') else key(w)})
    if p == '/api/sched/logout':
        m = re.search(r'(?:^|;\s*)sched_s=([A-Za-z0-9_\-]{20,80})', str(h.headers.get('Cookie') or ''))
        if m: _sess(w).pop(hashlib.sha256(m.group(1).encode()).hexdigest(), None)
        try: _wr(w, 'sess.json', _sess(w))
        except Exception: pass
        return _send(h, 200, {'ok': True}, cookie='sched_s=; Path=/; Max-Age=0')
    return _send(h, 404, {'ok': False, 'message': '沒有這一頁'})


# ---------- 自己寫的最小伺服器（V1.5.57）----------
# V1.5.52～56 用 Python 內建的 http.server：測試的電腦有，但 TikLive 的 EXE 裡沒有包這個模組（EXE 不換），
# 所以真機上「伺服器沒開起來」。這裡只用 socket 和 threading（EXE 裡一定有）：一條連線＝一個請求，做完就關。
PORTS = (IPORT, 9161, 9261, 19061)                                              # 9061 開不了（被占用、被 Windows 保留）就照順序換下一個
_REASON = {200: 'OK', 400: 'Bad Request', 401: 'Unauthorized', 403: 'Forbidden', 404: 'Not Found', 405: 'Method Not Allowed', 408: 'Request Timeout', 411: 'Length Required',
           413: 'Payload Too Large', 429: 'Too Many Requests', 431: 'Request Header Fields Too Large', 500: 'Internal Server Error', 503: 'Service Unavailable'}


class _Hdr(dict):
    def get(self, k, d=None): return dict.get(self, str(k).lower(), d)          # 標頭名字不分大小寫


class _Req:
    """一個請求。介面跟 http.server 的一樣（path、headers、rfile、wfile、send_response…），所以 handle()、_send() 都不用改."""
    def __init__(self, c, addr, method, path, hdr, rest):
        self.c = c; self.client_address = addr; self.command = method; self.path = path; self.headers = hdr; self._rest = rest; self._out = b''; self.rfile = self; self.wfile = self; self.sent = False

    def read(self, n):
        n = max(0, int(n)); b = self._rest[:n]; self._rest = self._rest[n:]
        while len(b) < n:
            d = self.c.recv(min(65536, n - len(b)))
            if not d: break
            b += d
        return b

    def send_response(self, code): self._out = f'HTTP/1.1 {int(code)} {_REASON.get(int(code), "OK")}\r\n'.encode('ascii')

    def send_header(self, k, v): self._out += f'{k}: {v}\r\n'.replace('\n', ' ').replace('\r', ' ').rstrip().encode('latin-1', 'replace') + b'\r\n'

    def end_headers(self): self._out += b'Connection: close\r\n\r\n'

    def write(self, b): self.c.sendall(self._out + bytes(b)); self._out = b''; self.sent = True      # 標頭和內容一次送出去

    def send_error(self, code):
        if self.sent: return
        self.send_response(code); self.send_header('Content-Length', '0'); self.end_headers(); self.write(b'')


def conn(win, c, addr):
    """一條連線：讀一個請求 → 交給 handle() → 關掉。出任何錯都只影響這一條連線."""
    import socket
    S = st(win); t0 = time.time()
    try:
        c.settimeout(10.0); buf = b''
        while b'\r\n\r\n' not in buf:
            if len(buf) > 16384 or time.time() - t0 > 15: return                # 標頭太大、或一直不送完：不理
            d = c.recv(8192)
            if not d: return
            buf += d
        head, _, rest = buf.partition(b'\r\n\r\n')
        if len(head) > 16384: return
        L = head.decode('latin-1').split('\r\n'); p = L[0].split(' ')
        hd = _Hdr()
        for ln in L[1:]:
            k, sep, v = ln.partition(':')
            if sep: hd[k.strip().lower()] = v.strip()
        h = _Req(c, addr, p[0], p[1] if len(p) > 1 else '/', hd, rest)
        if len(p) < 2 or not p[1].startswith('/'): return h.send_error(400)
        if p[0] not in ('GET', 'POST'): return h.send_error(405)
        if 'chunked' in str(hd.get('Transfer-Encoding') or '').lower(): return h.send_error(411)
        try: handle(win, h, p[0])
        except Exception as ex:
            S['req_err'] = f'{type(ex).__name__}: {ex}'[:160]; S['n_500'] = int(S.get('n_500') or 0) + 1
            try: h.send_error(500)
            except Exception: pass
    except Exception: pass                                                      # 對方斷線、逾時
    finally:
        try:                                                                    # 好好收尾：先說「我送完了」，把對方多送的讀掉再關（不然 Windows 可能把剛送的回應丟掉）
            c.shutdown(socket.SHUT_WR); c.settimeout(0.5)
            for _ in range(16):
                if not c.recv(4096): break
        except Exception: pass
        try: c.close()
        except Exception: pass


def _conn_th(H, c, addr):
    try:
        w = H.get('win'); G(w)['_side_module']('sched').conn(w, c, addr)        # 每次都拿最新的程式（熱更新後不用重開）
    except Exception:
        try: c.close()
        except Exception: pass
    finally:
        with H['lk']: H['nconn'] = max(0, int(H.get('nconn') or 0) - 1)


def start(win):
    """開伺服器（已經開著就只換成現在的主視窗）. 只起一條背景線收連線；埠開不了就照 PORTS 換下一個，全部不行記下原因、下一分鐘再試."""
    H = hold(win); H['win'] = win
    if H.get('srv') or H.get('starting'): return
    H['starting'] = True; H.setdefault('lk', threading.Lock())
    def run():
        s = None; S = st(win)
        try:
            import socket
            errs = []; port = 0
            for port in PORTS:
                try:
                    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    if os.name != 'nt': s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)     # Windows 不開「重複使用」：同一個埠不會被開兩次
                    s.bind(('0.0.0.0', port)); s.listen(64); s.settimeout(1.0); break
                except Exception as ex:
                    errs.append(f'{port} 埠：{type(ex).__name__} {ex}'[:100])
                    try: s.close()
                    except Exception: pass
                    s = None
            if s is None: S['srv_err'] = ('每個埠都開不了（' + '；'.join(errs))[:300] + '）'; return
            H['srv'] = s; H['port'] = port; H['nconn'] = 0; S['srv_err'] = ''; S['srv_note'] = f'{IPORT} 埠開不了（{errs[0]}），改用 {port}' if errs else ''
            try: real(win)._wd_log(f'🚦 效能調度中心開著（這台的 {port} 埠）' + (f'；{S["srv_note"]}' if errs else ''))
            except Exception: pass
            bad = 0
            while H.get('srv') is s and not G(win)['_app_closing']():
                try: c, a = s.accept()
                except (socket.timeout, TimeoutError): continue
                except OSError:                                                 # Windows：對方連上又馬上斷，accept 也會出錯 → 不是伺服器壞掉，繼續收；連續一直錯才放棄（下一分鐘會重開）
                    bad += 1
                    if bad > 30 or H.get('srv') is not s: break
                    time.sleep(0.05); continue
                bad = 0
                with H['lk']:
                    full = int(H.get('nconn') or 0) >= 48                       # 自保：同時最多 48 條連線
                    if not full: H['nconn'] = int(H.get('nconn') or 0) + 1
                if full:
                    try: c.close()
                    except Exception: pass
                    continue
                try: threading.Thread(target=_conn_th, args=(H, c, a), name='TikLiveSchedReq', daemon=True).start()
                except Exception:
                    with H['lk']: H['nconn'] = max(0, int(H.get('nconn') or 0) - 1)
                    try: c.close()
                    except Exception: pass
        except Exception as ex: S['srv_err'] = f'{type(ex).__name__}: {ex}'[:160]
        finally:
            H['starting'] = False
            if s is not None:
                if H.get('srv') is s: H.pop('srv', None)
                try: s.close()
                except Exception: pass
    threading.Thread(target=run, name='TikLiveSched', daemon=True).start()


def port(win):
    """伺服器真正聽的埠（平常是 9061）."""
    try: return int(hold(win).get('port') or IPORT)
    except Exception: return IPORT


def urls(win):
    """中央的網址（給幫手、給畫面）：Tailscale https → Tailscale http → 區網."""
    w = real(win); S = st(w); out = []; dns = str(getattr(w, '_ts_dns', '') or ''); ip = str(getattr(w, '_ts_host', '') or ''); P_ = port(w)
    if dns and S.get('ts_ok'): out.append(f'https://{dns}:{PORT}')
    if dns: out.append(f'http://{dns}:{P_}')
    if ip: out.append(f'http://{ip}:{P_}')
    try: out.append(f'http://{w._lan_ip()}:{P_}')
    except Exception: pass
    return list(dict.fromkeys(out))


def _ts_setup(win):
    """背景：Tailscale 的 https 9060 → 這台的 9061. 只有你已經替 TikLive 開過 Tailscale https（外網）才做；只有自己的裝置連得到（不是公開）."""
    w = real(win); S = st(w)
    try:
        dns = str(getattr(w, '_ts_dns', '') or '').lower(); tag = f'{dns}:{PORT}'; P_ = port(w)
        rc, out = w._tailscale_run(['serve', 'status', '--json'], 8)
        if rc == 0 and tag in str(out).lower() and f':{P_}' in str(out): S['ts_ok'] = True; return       # 已經轉好了（而且是轉到現在真正聽的那個埠）
        rc, out = w._tailscale_run(['serve', '--bg', f'--https={PORT}', str(P_)], 40)
        rc2, out2 = w._tailscale_run(['serve', 'status', '--json'], 8)
        S['ts_ok'] = bool(rc2 == 0 and tag in str(out2).lower())
        w._wd_log(f'🚦 調度 App 的 Tailscale https：' + (f'開好了 https://{dns}:{PORT}' if S['ts_ok'] else f'沒開成（先用 http 的 {P_} 埠）：{str(out).strip()[-120:]}'))
    except Exception as ex: S['ts_err'] = str(ex)[:120]
    finally: S['ts_run'] = False


def tick(win):
    """每分鐘（主執行緒，只看旗標、開背景線）."""
    w = real(win); S = st(w); H = hold(w); now = time.time()
    if central_on(w):
        start(w); cfg(w)
        if now - float(S.get('ts_ref') or 0) > 1800:
            S['ts_ref'] = now
            try: w._tailscale_refresh()
            except Exception: pass
        if H.get('srv') and not S.get('ts_ok') and not S.get('ts_run') and getattr(w, '_ts_https', False) and getattr(w, '_ts_dns', '') and now - float(S.get('ts_try') or 0) > 6 * 3600:
            S['ts_try'] = now; S['ts_run'] = True; threading.Thread(target=_ts_setup, args=(w,), name='TikLiveSchedTs', daemon=True).start()
    if H.get('cli') is not w:
        H['cli'] = w; threading.Thread(target=_loop, args=(w, H), name='TikLiveSchedCli', daemon=True).start()


def _loop(win, H):
    time.sleep(3)
    while H.get('cli') is win and not G(win)['_app_closing']():
        try: nx = G(win)['_side_module']('sched').step(win)
        except Exception as ex: st(win)['cli']['why'] = f'{type(ex).__name__}: {ex}'[:120]; nx = 10
        time.sleep(max(2.0, min(30.0, float(nx or 5))))


# ---------- 客戶端（每一台的 TikLive） ----------
def push(win):
    """1060 → 幫手：中央在哪、金鑰. 只走幫手那條要密碼的線；不放進狀態、不給網頁."""
    w = real(win)
    if not central_on(w): return None
    return {'urls': urls(w), 'key': key(w)}


def pushed(win, d):
    if not isinstance(d, dict): return
    us = [u for u in (d.get('urls') or [])[:6] if isinstance(u, str) and re.fullmatch(r'https?://[\w.\-]{1,120}(:\d{1,5})?', u)]; k = str(d.get('key') or '')
    if us and re.fullmatch(r'[0-9a-f]{32,64}', k): st(win)['cc'] = {'urls': us, 'key': k, 't': time.time()}


def _post(url, k, obj, timeout=4):
    import urllib.request
    rq = urllib.request.Request(url + '/api/sched/report', data=json.dumps(obj).encode('utf-8'), headers={'Content-Type': 'application/json', 'X-Sched-Key': k, 'User-Agent': 'TikLive'})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(rq, timeout=timeout) as r: return json.loads(r.read(200000).decode('utf-8'))


def step(win):
    """回報一次；回下次幾秒後再報."""
    try: G(win)['_side_module']('osend').install(real(win))                     # V1.6.46 關機的時候不再開小程式
    except Exception: pass
    gov_run(win)
    reap(win)                                                                   # V1.5.80 清掉沒人要的 AI 程式（只有幫手、一分鐘一次）
    S = st(win); c = S['cli']; now = time.time(); rep = my_report(win)
    S['mine'] = {a['id']: (a['kind'], a['state']) for a in rep['actions']}
    if central_on(win):
        r = ingest(win, rep); c.update(r=r, ok=now, url='', fails=0, why=''); return r.get('next_s') or 5
    cc = S.get('cc')
    if not cc or now - cc['t'] > 900: c['why'] = '還沒收到 1060 傳來的中央網址（1060 的 TikLive 要 V1.5.58 以上、而且有把這台設成幫手；1060 更新後 15 秒內會收到）'; return 15
    us = list(cc['urls']); g = c.get('url')
    if g in us: us = [g] if int(c.get('fails') or 0) < 3 else [g] + [u for u in us if u != g]
    for u in us:
        try:
            r = _post(u, cc['key'], rep)
            if isinstance(r, dict) and r.get('ok'): c.update(r=r, ok=time.time(), url=u, fails=0, why=''); return r.get('next_s') or 5
            c['why'] = str((r or {}).get('message') or '中央不收')[:80]
        except Exception as ex: c['why'] = f'連不到中央（{type(ex).__name__}）'
    c['fails'] = int(c.get('fails') or 0) + 1
    return 5 if c['fails'] < 6 else 30


def cli_note(win):
    """幫手 → 1060（走原本那條要密碼的線）：我是哪一台、連上中央了沒、沒連上的原因。只有這三樣."""
    w = real(win); c = st(w).get('cli') or {}; ok = time.time() - float(c.get('ok') or 0) < DEAD
    return {'me': me(w), 'ok': ok, 'why': '' if ok else str(c.get('why') or '回報線還沒開始')[:100], 'ver': str(G(w).get('APP_VERSION') or '')}


def cli_seen(win, d):
    """1060：記下幫手說的（調度 App 那台的格子會寫出來；LOG 也寫）."""
    if not isinstance(d, dict): return
    m = _id(d.get('me'), 16)
    if m: st(win).setdefault('hnote', {})[m] = {'ok': bool(d.get('ok')), 'why': _txt(d.get('why'), 100), 'ver': _txt(d.get('ver'), 16), 't': time.time()}


def resp(win):
    """中央最近一次的回答. 超過 20 秒沒連上、或調度關著（只看）→ None＝照原本的方式跑."""
    c = st(win).get('cli') or {}; r = c.get('r')
    if not r or time.time() - float(c.get('ok') or 0) > DEAD or not r.get('enabled'): return None
    return r


def _mine(win, r):
    A = r.get('actions') or {}
    return [A[i] for i, (k, s) in (st(win).get('mine') or {}).items() if k == 'compute' and s in ('run', 'wait') and i in A]


def cap(win):
    """幫手：中央現在給 TikLive 多少 %（None＝中央沒在管，照原本的拉桿）. 1060 主程式鎖定最高，不受限."""
    r = resp(win)
    if not r or central_on(win): return None
    if paused(win): return 5, '🚦 調度中心：先讓別的軟體用整張顯示卡（它做完會自己接著跑）'
    g = [float(a.get('share') or 0) for a in _mine(win, r) if a.get('go')]; c = _n(r.get('cpu_share'), 1, 100, 100)
    v = min(c, min(100.0, sum(g))) if g else c
    return max(5, int(v)), f'🚦 調度中心現在給這台的 TikLive {int(v)}%'


def gov(win):
    """V1.6.45 使用者 12/28 22:08：「我留二十趴，不管我怎麼玩電腦，工作管理員還是得看到八十趴；我打遊戲花四十，你就只能吃四十」「帮手的职责不是一定要跑满，是利用这台电脑的额外效能」.
    中央五秒才分一次，遊戲一暴衝來不及 → 幫手自己每 1.5 秒看整台的 CPU，超過馬上收、空出來才慢慢放. 回 0～1（TikLive 的份量再乘這個）."""
    S = st(win); return float(S.get('gk') if S.get('gk') is not None else 1.0)


def gov_next(k, c, top):
    """k＝現在的倍數、c＝整台用了幾 %、top＝最多可以到幾 %（100－你留的）→ 新的倍數."""
    if c > top: return max(0.0, k - max(0.12, (c - top) / 100.0 * 1.8))
    if c > top - 5: return max(0.0, k - 0.03)
    return min(1.0, k + (0.05 if c < top - 15 else 0.02)) if c < top - 9 else k


# ---------- V1.6.59 使用者 12/29（ComfyRemote 轉達）：「玩 GTA 5、幻獸帕魯，或用任何四套以外的程式吃到顯示卡時，四套自動讓路，用完自己接回來；一條通用規則，不要一個一個登記」 ----------
OUR = re.compile(r'(tiklive|tlm_|sortcut|videosift|fusionstitch|comfy|python|ffmpeg|ffprobe|whisper|yt-dlp)')      # 四套和它們開的；ComfyUI 的 python 由 ComfyRemote 報，算進來會自己讓自己
SYSN = {'system', 'idle', 'registry', 'dwm.exe', 'explorer.exe', 'csrss.exe', 'winlogon.exe', 'logonui.exe', 'lockapp.exe', 'sihost.exe', 'svchost.exe', 'taskmgr.exe', 'searchhost.exe', 'searchapp.exe', 'startmenuexperiencehost.exe', 'shellexperiencehost.exe', 'shellhost.exe', 'textinputhost.exe', 'applicationframehost.exe', 'systemsettings.exe', 'runtimebroker.exe', 'widgets.exe', 'nvcontainer.exe', 'nvidia app.exe', 'nvidia overlay.exe', 'nvidia share.exe', 'anydesk.exe', 'teamviewer.exe', 'rustdesk.exe', 'mstsc.exe', 'rdpclip.exe', 'wallpaper32.exe', 'wallpaper64.exe'}
VIEWER = {'chrome.exe', 'msedge.exe', 'msedgewebview2.exe', 'firefox.exe', 'brave.exe', 'opera.exe', 'vivaldi.exe', 'claude.exe', 'line.exe', 'discord.exe', 'vlc.exe', 'potplayermini64.exe', 'potplayermini.exe', 'mpc-hc64.exe', 'mpc-be64.exe', 'mpv.exe', 'microsoft.media.player.exe', 'photos.exe'}      # 看網頁、看影片：很高才算，全螢幕也不算


def guests(pe, P, me_):
    """四套以外、正在用顯示卡算東西的：{pid: 幾 %}. pe＝{(pid, 引擎): %}；P＝{pid: (爸爸, 小寫檔名)}. 影片編碼、解碼、複製不算."""
    V = {}
    for (p, e), v in pe.items():
        if v >= 3 and str(e).lower().startswith(('3d', 'compute', 'cuda')): V[p] = max(V.get(p, 0.0), float(v))
    def ours(p):
        for _ in range(8):
            if p == me_: return True
            if p not in P: return False
            if OUR.match(P[p][1]): return True
            p = P[p][0]
        return False
    return {p: min(100.0, v) for p, v in V.items() if p in P and P[p][1] not in SYSN and not ours(p)}      # 認不出名字的不算：寧可漏，不要亂停


def guest_step(D, V, P, now, full=False):
    """記著每個外人從什麼時候開始吃顯示卡. 連續 10 秒 25% 以上（前景全螢幕：5 秒 10%）→ 開始讓；程式關掉 → 馬上結束；低於 10% 連續 3 分鐘 → 結束. 回 (要不要讓, 現在幾 %)."""
    for p in set(D) | set(V):
        if P and p not in P: D.pop(p, None); continue
        v = V.get(p, 0.0); x = D.setdefault(p, {'up': None, 'ms': 0, 'dn': None, 'on': 0}); w = (P.get(p) or (0, ''))[1] in VIEWER; x['v'] = v
        if x['on']:
            if v >= 10: x['dn'] = None
            elif x['dn'] is None: x['dn'] = now
            elif now - x['dn'] >= 180: D.pop(p, None)
        elif v >= (60 if w else 25) or full and not w and v >= 10:
            x['up'] = x['up'] or now; x['ms'] = 0
            if now - x['up'] >= (5 if full and not w else 10): x.update(on=1, dn=None)
        else:
            x['ms'] += 1
            if x['ms'] >= 2: D.pop(p, None)                                       # 掉一次不算，連兩次才重新數
    L = [x['v'] for x in D.values() if x['on']]; return bool(L), max(L, default=0.0)


def guest_pe(sm):
    """每個程式用幾 % 顯示卡. 一台有內建的和 NVIDIA 兩張（4080 筆電）：只算 NVIDIA 那張，看網頁用內建的不算."""
    pe = (sm.data or {}).get('gpu_pe'); A = getattr(sm, '_adapters', None) or {}; nv = {k for k, a in A.items() if a.get('vendor') == 0x10DE}
    if pe is None or not nv or len(nv) == len(A): return pe
    R = {}
    try: L = sm._pdh_array(sm._gpu_c)                                            # 上一次讀好的那份，不另外量
    except Exception: L = []
    for n, v in L:
        m = re.match(r'pid_(\d+)_luid_(0x[0-9A-Fa-f]+_0x[0-9A-Fa-f]+).*engtype_(\w+)', n)
        if m and m.group(2).upper().replace('0X', '0x') in nv: k = (int(m.group(1)), m.group(3)); R[k] = R.get(k, 0.0) + float(v)
    return R if L else None


def guest_run(win):
    """幫手：每 1.5 秒看一次（數字是電腦效能那邊本來就在讀的，不多開東西）."""
    w = real(win); S = st(w); pe = guest_pe(w.sysmon); now = time.time()
    if pe is None: S.pop('guest', None); return
    P = ptab(w)
    if not P: return
    on, v = guest_step(S.setdefault('gst', {}), guests(pe, P, os.getpid()), P, now, bool(w._hlp_game())); o = S.get('guest')
    if on: S['guest'] = {'t0': o['t0'] if o else now, 'v': v, 't': now}
    else: S.pop('guest', None)
    if on != bool(o):
        try: w._wd_log('🎮 你在用顯示卡（四套以外的程式）：報給調度，四套讓路' if on else f"🎮 你用完顯示卡了（{(now - o['t0']) / 60:.0f} 分鐘）：接回來做")
        except Exception: pass


def you(win): r = resp(win); return bool(r and not central_on(win) and r.get('you'))


def gov_run(win):
    """幫手：一直看著的那條線（換新版、關程式就結束）."""
    w = real(win); S = st(w)
    if central_on(w) or S.get('gov_on') is globals(): return
    S['gov_on'] = globals()
    def run():
        t0 = 0.0
        while not G(w)['_app_closing']() and S.get('gov_on') is globals() and G(w)['_side_module']('sched').__dict__ is globals():
            time.sleep(1.5)
            try: guest_run(w)
            except Exception: st(w).pop('guest', None)
            try:
                r = resp(w); d = w.sysmon.data or {}; c = d.get('cpu')
                if not r or c is None: S['gk'] = 1.0; continue
                if d.get('t') == t0: continue                                    # 同一個數字不要收兩次
                t0 = d.get('t'); k0 = gov(w); k = gov_next(k0, float(c), 100.0 - float(_n(r.get('reserve_now'), 0, 90, 5))); S['gk'] = k
                if abs(k - k0) >= 0.02: box(w)
            except Exception: pass
    threading.Thread(target=run, name='TikLiveCpuGov', daemon=True).start()


def part(win, sing):
    """V1.5.79 幫手：中央給 TikLive 的那一份，聽唱歌（另外一個程式）和其他工作（看動作、AI 看跳舞…）要一起分。
    以前兩邊各自照整份跑，加起來會超過（使用者 12/25：3060 開了調度 CPU 還是 100%）. 回 0～1；只有一邊在做＝1."""
    r = resp(win)
    if not r or central_on(win): return 1.0
    A = r.get('actions') or {}; a = b = 0.0
    for i, (k, s) in (st(win).get('mine') or {}).items():
        if k == 'compute' and s == 'run' and (A.get(i) or {}).get('go', True):
            v = float((A.get(i) or {}).get('share') or 0)
            if i == 'sing': a += v
            else: b += v
    return 1.0 if a <= 0 or b <= 0 else (a if sing else b) / (a + b)


def box(win, p=None):
    """V1.5.80 也綁在主程式上：TikLive 關掉（含當掉），它們跟著結束。
    V1.5.79 幫手的 AI（和它開的解影片程式）放進 Windows 的「CPU 上限」：Windows 自己擋，不會超過這一份. p＝剛開的程式；沒給＝只更新數字. 出錯就算了（照舊用暫停的方式）."""
    try:
        w = real(win); c = float(w._hlp_cap_eff()[0]); v = 100 if c >= 100 and gov(w) >= 1 else max(2, int(c * part(w, False) * 0.92 * gov(w)))      # V1.6.45 整台快滿了：再往下收
        if os.name != 'nt': return v
        J = getattr(sys, '_tlm_hcpu', None)
        if J is None:
            if p is None: return v
            k = ctypes.WinDLL('kernel32', use_last_error=True); k.CreateJobObjectW.restype = ctypes.c_void_p; k.CreateJobObjectW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
            k.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]; k.SetInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong]
            h = k.CreateJobObjectW(None, None)
            if not h: return v
            class BL(ctypes.Structure): _fields_ = [('a', ctypes.c_int64), ('b', ctypes.c_int64), ('f', ctypes.c_ulong), ('mn', ctypes.c_size_t), ('mx', ctypes.c_size_t), ('apl', ctypes.c_ulong), ('aff', ctypes.c_size_t), ('pc', ctypes.c_ulong), ('sc', ctypes.c_ulong)]
            class EL(ctypes.Structure): _fields_ = [('b', BL), ('io', ctypes.c_ulonglong * 6), ('pm', ctypes.c_size_t), ('jm', ctypes.c_size_t), ('pp', ctypes.c_size_t), ('pj', ctypes.c_size_t)]
            z = EL(); z.b.f = 0x2000; k.SetInformationJobObject(h, 9, ctypes.byref(z), ctypes.sizeof(z))      # 主程式一結束，裡面的全部跟著關
            J = sys._tlm_hcpu = {'h': h, 'k': k, 'v': None}
        if v != J['v']:
            class CR(ctypes.Structure): _fields_ = [('f', ctypes.c_ulong), ('r', ctypes.c_ulong)]
            x = CR(5, v * 100) if v < 100 else CR(0, 0)                          # 5＝開啟＋不准超過；15＝CPU 上限
            if J['k'].SetInformationJobObject(J['h'], 15, ctypes.byref(x), ctypes.sizeof(x)): J['v'] = v
        if p is not None: J['k'].AssignProcessToJobObject(J['h'], int(p._handle))
        return v
    except Exception: return None


def strays(P, me_):
    """P＝{pid: (爸爸, 小寫檔名)} → 名字是我們的 AI、但不是我（me_）開的那些（一路往上找爸爸）."""
    def mine(p):
        for _ in range(8):
            if p == me_: return True
            if p not in P: return False
            p = P[p][0]
        return False
    return [p for p, (_, n) in P.items() if n in ('tlm_ai.exe', 'tlm_aifast.exe') and not mine(p)]


def reap(win):
    """V1.5.80 幫手：TikLive 以前關掉或當掉時留下來的 AI 程式（沒人要它的結果了）→ 關掉. 只關 TikLive 自己資料夾裡的；SortCut 也有同名的，不碰. 一分鐘看一次."""
    w = real(win); S = st(w); now = time.time()
    if os.name != 'nt' or not w._hlp_role() or now - S.get('reap_t', 0) < 60: return 0
    S['reap_t'] = now; n = 0
    try:
        k = ctypes.WinDLL('kernel32', use_last_error=True)
        class PE(ctypes.Structure): _fields_ = [('dwSize', ctypes.c_ulong), ('cntUsage', ctypes.c_ulong), ('pid', ctypes.c_ulong), ('hp', ctypes.c_size_t), ('mod', ctypes.c_ulong), ('th', ctypes.c_ulong), ('pp', ctypes.c_ulong), ('pc', ctypes.c_long), ('fl', ctypes.c_ulong), ('exe', ctypes.c_wchar * 260)]
        k.CreateToolhelp32Snapshot.restype = ctypes.c_void_p; k.OpenProcess.restype = ctypes.c_void_p
        h = k.CreateToolhelp32Snapshot(2, 0); e = PE(); e.dwSize = ctypes.sizeof(PE); P = {}
        try:
            ok = k.Process32FirstW(ctypes.c_void_p(h), ctypes.byref(e))
            while ok: P[e.pid] = (e.pp, e.exe.lower()); ok = k.Process32NextW(ctypes.c_void_p(h), ctypes.byref(e))
        finally: k.CloseHandle(ctypes.c_void_p(h))
        X = strays(P, os.getpid())
        if not X: return 0
        D = [str(Path(d).resolve()).lower().rstrip('\\') + '\\' for d in (w._ai_dir(), G(w)['_side_module']('singlab').a_dir(w))]
        for p in X:
            h = k.OpenProcess(0x1000 | 0x0001, False, p)
            if not h: continue
            try:
                b = ctypes.create_unicode_buffer(1024); z = ctypes.c_ulong(1024)
                if k.QueryFullProcessImageNameW(ctypes.c_void_p(h), 0, b, ctypes.byref(z)) and any(str(Path(b.value).resolve()).lower().startswith(d) for d in D) and k.TerminateProcess(ctypes.c_void_p(h), 1): n += 1
            finally: k.CloseHandle(ctypes.c_void_p(h))
        if n: w._wd_log(f'🧹 關掉 {n} 個上次留下來、沒有人在用的 AI 程式')
    except Exception: pass
    return n


def peer(win, app):
    """同一台的另一套軟體（例如 SortCut）也接上中央了嗎：接上了就由中央分，不要再用舊的「一人一半」."""
    r = resp(win)
    return bool(r and app in (r.get('peers') or []))


def ruled(win, app=''):
    """幫手：現在是中央在管嗎（app＝而且那一套在這台的工作也歸中央管）→ 是就不可以再拿舊的握手、讓路規則去改份量（使用者 12/25：「控制權都是交給效能調度」）."""
    r = resp(win); return bool(r and not central_on(win) and (not app or app in (r.get('here') or []) or app in (r.get('peers') or [])))


def paused(win):
    """幫手：中央叫我先停（有人要整張顯示卡、或絕對優先）."""
    r = resp(win)
    if not r or central_on(win): return False
    m = _mine(win, r)
    return bool(m) and not any(a.get('go') for a in m)


# ---------- TikLive 自己聽中央的：每個功能分開（V1.5.67，使用者 12/25：「可以針對該功能去做放行」） ----------
KIND = {'jh': 'motion', 'ai': 'ai_dance', 'aiurl': 'yt_old', 'oldget': 'old_acct', 'pre': 'old_acct', 'oldlife': 'old_life', 'emb': 'clip_ai', 'stt': 'stt', 'sing': 'sing', 'dlab': 'dance_lab', 'conv': 'conv', 'ask': 'ask'}          # 幫手手上的工作種類 → 功能代號
ACTS = (('motion', '看動作'), ('ai_dance', 'AI 看跳舞'), ('yt_old', 'YouTube 舊場次'), ('stt', '轉字幕'), ('sing', '聽唱歌'), ('clip_ai', 'AI 看片段'), ('old_acct', '舊 YouTube 帳號'), ('old_life', '生活影片下載'), ('dance_lab', '實驗室（跳舞、唱歌剪輯）'), ('conv', '幫 1060 轉檔'), ('ask', '回答你的問題'))      # V1.6.13 old_life＝舊帳號的生活影片：只下載、不用顯示卡，自己一格、預設在跑（使用者 12/26：「生活的每天自己抓幾部」）
HOLD_DROP = 600.0                                                               # 按了「先停」超過 10 分鐘：停在原地的那一件放掉（顯示記憶體還出來、筆電也才睡得著），放行以後重做


def hname(win):
    """win 後面那台幫手叫什麼：主視窗＝第一台；hlp2 的代理人＝第二台."""
    w = real(win)
    if win is not w: return str(G(w)['_side_module']('hlp2').nm(w))
    q = w.__dict__.get('_hlp_pc'); return str(((q[1] if q else None) or {}).get('nm') or '3060')


def fn(win, aid):
    """1060 派工作給幫手之前問：那一台的這個功能，中央現在怎麼說（{go, hold, rank, …}）. 調度關著 → None＝照原本的."""
    w = real(win)
    if not central_on(w): return None
    A = calc(w, 3.0); m = hname(win)
    if not A['on']: return {'go': False, 'hold': True, 'rank': None} if _held(cfg(w), 'TikLive', aid, m) else None      # V1.6.06 「先停」不用等總開關：TikLive 自己派的工作現在就聽
    g = A['act'].get((m, 'TikLive', aid))
    if g: return g
    h = _held(cfg(w), 'TikLive', aid, m); return {'go': not h, 'hold': h, 'rank': None}      # 那台還沒回報：只看有沒有按停


def off(win, aid):
    """1060：這台幫手的這個功能被按了「先停」→ 回原因，沒有 → ''. 只看「先停」；暫時讓給別人的照樣先送過去排隊（幫手會停在原地等）.
    回的字裡一定有「幫手」兩個字：派工作的線看到這兩個字才知道是那台不做、不是這一場壞掉."""
    try: g = fn(win, aid)
    except Exception: return ''
    return f"🚦 效能調度按了「先停」：{hname(win)} 幫手的{dict(ACTS).get(aid, aid)}" if g and g.get('hold') else ''


def before(win, a, b):
    """1060：使用者在效能調度把 a 排到 b 前面了嗎. 調度關著、還沒回報 → False＝照原本的順序."""
    try: x, y = (fn(win, a) or {}).get('rank'), (fn(win, b) or {}).get('rank')
    except Exception: return False
    return bool(x and y and x < y)


def boosted(win, aid):
    """1060：使用者正按著「⚡ 先做」這台幫手的這一個功能嗎（整套一起先做的不算）."""
    try:
        w = real(win); b = cfg(w).get('boost') or {}
        return bool(central_on(w) and cfg(w).get('enabled') and b.get('app') == 'TikLive' and b.get('action') == aid and float(b.get('until') or 0) > time.time() and (not b.get('machine') or b['machine'] == hname(win)))
    except Exception: return False


def my_before(win, a, b):
    """幫手：中央說 a 排在 b 前面嗎；沒在管 → False."""
    try: A = (resp(win) or {}).get('actions') or {}; x, y = int(_n((A.get(a) or {}).get('rank'), 0, 99, 0)), int(_n((A.get(b) or {}).get('rank'), 0, 99, 0)); return bool(not central_on(win) and x and y and x < y)
    except Exception: return False


def sig(win):
    """1060：跟「做什麼、先做哪個」有關的設定濃縮成一個東西；排好隊的線每一場比一次，變了就重新排."""
    return tuple(bool(off(win, i)) for i in ('ai_dance', 'yt_old', 'clip_ai')) + (before(win, 'ai_dance', 'motion'), before(win, 'yt_old', 'motion'), before(win, 'yt_old', 'ai_dance'))


def flash(win, sec):
    """V1.5.97 使用者 12/26：「我在用搜尋的瞬間讓它變最高」. 1060：接下來 sec 秒，那台幫手上別的顯示卡工作先停一下（不卸模型）、CPU 先給 TikLive；sec=0 ＝找完了、馬上還回去. 1060 的錄影是鎖定最高，不受影響."""
    try:
        w = real(win); S = st(w); S['flash'] = {'m': hname(win), 'until': time.time() + sec} if sec else None; S['calc'] = None
    except Exception: pass


def srch(win, on):
    """幫手：正在幫搜尋算 → 自己手上的工作先停在原地（最多 60 秒，出錯也會自己放行）."""
    S = st(win)
    with S['lk']: S['srch'] = max(0, int(S.get('srch') or 0) + (1 if on else -1)); S['srch_t'] = time.time()


def srching(win): S = st(win); return bool(S.get('srch') and time.time() - float(S.get('srch_t') or 0) < 60)


def job_fn(win, x):
    """幫手：手上這件工作的功能，中央最近一次怎麼說（精華裡面的 AI 那一半同時算「AI 看跳舞」和「看動作」）. 沒在管 → []."""
    try:
        r = resp(win)
        if not r or central_on(win) or not isinstance(x, dict): return []
        A = r.get('actions') or {}; K = [KIND.get(str(k), 'stt') for k in (x.get('kind') or 'stt', x.get('kind2')) if k]
        return [A[i] for i in K if isinstance(A.get(i), dict)]
    except Exception: return []                                                 # 調度這邊出什麼錯都不能影響手上的工作


def job_hold(win, x, drop=True):
    """幫手：這件工作現在要停在原地嗎 → 回原因（'' ＝可以跑）. 是「先停」而且超過 10 分鐘 → 這一件放掉，1060 那邊留在排隊.
    停著的時候把「一次一件」的位子（鎖）讓出來，別的功能才能先用；可以跑了要先拿回位子（V1.5.68：以前被停的還佔著位子，按「先做」的那個功能進不來，兩邊都不動）."""
    lost(win, x)
    if srching(win) and x.get('kind') != 'conv' and not x.get('lkoff') and x.get('st') == 'run': x['pz'] = 1; x['step'] = '🚦 停在原地：先讓你搜尋、問問題'; return '先讓你搜尋、問問題'      # V1.5.97
    lw = G(win)['_side_module']('singlab').lab_first(win, x) if not x.get('lkoff') else ''      # 🧪 V1.6.25 4080：實驗室先
    if lw: x['pz'] = 1; x['step'] = '🚦 停在原地：' + lw; return lw
    L_ = [a for a in job_fn(win, x) if not a.get('go', True)]
    if not L_ and x.get('kind') == 'pre':                                       # V1.6.20 🗄 先看好的（不急）：有新下播的在排隊 → 停在原地讓它先
        try: y_ = G(win)['_side_module']('oldpre').yld(win, x)
        except Exception: y_ = ''
        if y_: L_ = [{'go': False, 'why': y_}]
    if not L_ and x.get('kind') in ('jh', 'ai', 'aiurl', 'pre'):                # V1.6.43 兩張卡都不能用（實驗室在用、你調成 0%）
        try: y_ = G(win)['_side_module']('gpus').why(real(win))
        except Exception: y_ = ''
        if y_: L_ = [{'go': False, 'why': y_}]
    if not L_:
        if x.get('lkoff'):
            x['lkq'] = 1
            if not _again(win, x): x['step'] = '🚦 可以跑了，等前一支看完就接著跑'; return '等前一支看完'
            x.pop('lkoff', None); x.pop('lkq', None)
        x.pop('pz', None); x.pop('pz_t', None); return ''
    if x.get('lk') is not None and not x.get('lkoff'): x['lkoff'] = 1; x['lk'].release()
    h = next((a for a in L_ if a.get('hold')), None); why = str((h or L_[0]).get('why') or '先等一下')[:60]; now = time.time()
    if not x.get('pz'): x['pz'] = 1
    if not h: x.pop('pz_t', None)                                               # 讓給別人的：一直等到它做完，不放掉
    elif now - x.setdefault('pz_t', now) > HOLD_DROP and drop and not x.get('cancel'): x['why'] = '🚦 效能調度按了「先停」超過 10 分鐘：這一件先放掉，放行以後重做'; x['cancel'] = True
    x['step'] = '🚦 停在原地：' + why; return why


def same(win, jid, kind=None):
    """V1.6.33 幫手：這個編號（同一支影片永遠同一個）的工作還在、結果還沒被拿走 → True. 以前同一支送兩次會撞在一起：檔案改名失敗、整場退回 1060 自己看."""
    x = (win.__dict__.get('_hlp_j') or {}).get(str(jid)); k = (x or {}).get('kind') or 'stt'
    if not x or x.get('cancel') or kind and k != kind: return False
    if x.get('st') in ('wait', 'run'): return True
    return x.get('st') == 'done' and x.get({'jh': 'res', 'ai': 'ai_res', 'stt': 'srt'}.get(k, '?')) is not None


def mv(win, p, jid, ext):
    """V1.6.33 幫手：收好的檔改成正式的名字. 同一支的上一次還沒收乾淨（剛取消）、防毒正在掃 → 換一個名字、等一下再改，不要整支重傳."""
    o = (win.__dict__.get('_hlp_j') or {}).get(jid) or {}; er = None
    for i in range(24):                                                         # 最多 12 秒（1060 等 30 秒）
        n = i % 6 if i or o.get('st') not in ('wait', 'run') else 1             # 上一次的還在收尾：直接用別的名字，免得它把新的刪掉
        q = p.with_name(f"{jid}{'.' + str(n) if n else ''}{ext}")
        try: os.replace(p, q); return q
        except PermissionError as e: er = e; time.sleep(0.5)
    raise er


LOST = {'pre': 1200}


def lost(win, x):
    """V1.6.33 幫手：這一件還有沒有人在等？1060 每 5 秒會來問每一件；一直沒人問這件、可是 1060 都有來問別的 → 沒人要了（1060 更新、重開以後換了一支）.
    以前這種會一直佔著 SSD 和位子（12/27 LOG：3060 上有 5 支等了快 4 小時，其實早就沒人要）. 先看好的 20 分鐘、其他 2 小時."""
    k = x.get('kind')
    if k not in ('jh', 'ai', 'emb', 'aiurl', 'pre', 'conv') or x.get('cancel') or x.get('st') not in ('wait', 'run'): return False
    n = time.time(); a = float(x.setdefault('ask', n))
    if n - a < LOST.get(k, 7200) or n - float(real(win).__dict__.get('_hlp_ask') or 0) > 60: return False
    x['why'] = '1060 沒有在等這一件了，放掉'; x['cancel'] = True; return True


CARDF = ('ai_dance', 'yt_old', 'old_acct', 'sing', 'stt')                       # V1.6.43 一台兩張卡：這幾個可以指定用哪張


def spare(win, pin=''):
    """這台現在很閒：可以同時看第二支（跟一開始拿第二條線同一個標準）."""
    try: w = real(win); u = w._hlp_usage() or {}; return max(float(u.get('cpu') or 0), G(w)['_side_module']('gpus').load(w, u, pin)) < min(60.0, float(w._hlp_cap()) * 0.7)
    except Exception: return False


def _again(win, x):
    """停過的要接著跑：先拿自己原本的位子. V1.6.29 第二條線的位子沒有人在排，直接拿；第一條被別件拿走了、這台又很閒 → 換到第二條接著跑
    （以前會停在原地，等前面那支整支看完，好幾十分鐘進度都不動）."""
    w = real(win); lk = x.get('lk'); k2 = w.__dict__.setdefault('_hlp_jl2', threading.Lock())
    if lk is k2: return lk.acquire(False)
    if job_turn(win, x) and lk.acquire(False): return True
    if lk is w.__dict__.get('_hlp_jl') and spare(win) and k2.acquire(False): x['lk'] = k2; x['lane2'] = 1; return True
    return False


OLDK = ('aiurl', 'pre')                                                         # 都是補以前的：自己頻道上的舊場次、舊 YouTube 帳號


def older(x, v, L):
    """V1.6.34 兩件都是補以前的、有一件已經等超過 20 分鐘 → 等比較久的先（True＝x 先、False＝v 先）；不然 None＝照排的先後.
    以前先後排在後面的那一種幾乎輪不到（12/27 LOG：4080 七小時看了 75 支舊帳號的，自己頻道上的只看 6 支，每支排一個多小時，下一支也不能先抓）. 使用者按了強制繼續、先做的照他的."""
    if x.get('kind') not in OLDK or v.get('kind') not in OLDK or x.get('kind') == v.get('kind') or any(a.get('mode') == 'force' for a in L): return None
    a, b = float(x.get('qt') or 0), float(v.get('qt') or 0); return a < b if a and b and time.time() - min(a, b) > 1200 else None


def job_turn(win, x):
    """幫手：輪到這件工作拿顯示卡了嗎——排隊的裡面，有別的功能先後排在它前面就讓它先；調度關著 → 一律 True（跟以前一樣，誰先等到誰先）."""
    if float(x.get('yfree') or 0) > time.time(): return True                    # V1.6.33 先看好的讓了 45 分鐘：這半小時換它（以前這裡又照先後擋掉，等於永遠輪不到）
    rk = lambda L: min([int(_n(a.get('rank'), 0, 99, 99)) or 99 for a in L] or [0])
    r = rk(job_fn(win, x)); me_ = (r, 0 if x.get('lkoff') else 1)               # 同一個功能：做到一半被叫停的先接著做
    if not r: return True
    for v in list((real(win).__dict__.get('_hlp_j') or {}).values()):
        if v is x or not (v.get('lkq') or v.get('lkoff')) or v.get('cancel') or v.get('st') not in ('wait', 'run'): continue
        L_ = job_fn(win, v); o_ = older(x, v, L_ + job_fn(win, x))
        if v.get('yw') and not x.get('yw') and all(a.get('go', True) for a in L_) and not any(a.get('mode') == 'force' for a in job_fn(win, x)): return False      # V1.6.41 讓了 45 分鐘的那一支：下一個位子一定給它
        if L_ and all(a.get('go', True) for a in L_) and (o_ is False or o_ is None and (rk(L_), 0 if v.get('lkoff') else 1) < me_): return False
    return True


def _give(x, lk):
    """做完（或放掉）：把位子還回去；停在原地時已經讓出去的就不用再還."""
    off_ = x.pop('lkoff', None); k = x.pop('lk', None) or lk; x.pop('lkq', None)
    if not off_: k.release()                                                    # 還「現在拿著的」那一個（停過以後可能換了一條線）


class keep:
    """with keep(工作, 已經拿到的鎖)：記下這件工作拿著哪個位子（停在原地時 job_hold 會先讓出來），離開時還回去."""
    def __init__(self, x, lk): self.x, self.lk = x, lk

    def __enter__(self): self.x['lk'] = self.lk; return self

    def __exit__(self, *a): _give(self.x, self.lk); return False


class turn:
    """with turn(win, 工作, 鎖)：排隊等顯示卡那把鎖（一次一件）——照效能調度排的先後拿、被叫停就先不拿；等的時候被取消 → 不拿鎖直接進去（裡面會看 cancel）."""
    def __init__(self, win, x, lk): self.win, self.x, self.lk, self.got = win, x, lk, False

    def __enter__(self):
        x = self.x; x['lkq'] = 1; x.setdefault('qt', time.time())               # qt＝什麼時候開始排的
        try:
            while not x.get('cancel'):
                if not job_hold(self.win, x) and not x.get('cancel') and job_turn(self.win, x) and self.lk.acquire(False): self.got = True; x['lk'] = self.lk; break
                if self.lane2(x): break
                time.sleep(0.5)
        finally: x.pop('lkq', None)
        return self

    def lane2(self, x):
        """V1.6.42 兩張顯示卡、有一張空著、這台也不忙 → 用第二條線同時做."""
        w = real(self.win)
        if self.lk is not w.__dict__.get('_hlp_jl') or not G(w)['_side_module']('gpus').room(w, G(w)['_side_module']('gpus').want(w, x.get('kind'))) or job_hold(self.win, x) or x.get('cancel') or not job_turn(self.win, x) or not spare(self.win, G(w)['_side_module']('gpus').want(w, x.get('kind'))): return False
        k2 = w.__dict__.setdefault('_hlp_jl2', threading.Lock())
        if not k2.acquire(False): return False
        self.lk = k2; self.got = True; x['lk'] = k2; x['lane2'] = 1; return True

    def __exit__(self, *a):
        if self.got: self.got = False; _give(self.x, self.lk)
        return False


class _PE(ctypes.Structure):
    _fields_ = [('dwSize', ctypes.c_ulong), ('cntUsage', ctypes.c_ulong), ('pid', ctypes.c_ulong), ('hp', ctypes.c_size_t), ('mod', ctypes.c_ulong), ('th', ctypes.c_ulong), ('pp', ctypes.c_ulong), ('pc', ctypes.c_long), ('fl', ctypes.c_ulong), ('exe', ctypes.c_wchar * 260)]


def ptab(win):
    """現在有哪些程式：{pid: (爸爸, 小寫檔名)}（5 秒內問過就用那一次）."""
    S = st(win); c = S.get('ptab')
    if c and time.time() - c[0] < 5: return c[1]
    P = {}
    if os.name == 'nt':
        k = ctypes.WinDLL('kernel32', use_last_error=True); k.CreateToolhelp32Snapshot.restype = ctypes.c_void_p; h = k.CreateToolhelp32Snapshot(2, 0); e = _PE(); e.dwSize = ctypes.sizeof(_PE)
        try:
            ok = k.Process32FirstW(ctypes.c_void_p(h), ctypes.byref(e))
            while ok: P[e.pid] = (e.pp, e.exe.lower()); ok = k.Process32NextW(ctypes.c_void_p(h), ctypes.byref(e))
        finally: k.CloseHandle(ctypes.c_void_p(h))
    S['ptab'] = (time.time(), P); return P


def tree(win, pid):
    """這個程式和它開的（三層）."""
    X = {int(pid)}
    try:
        P = ptab(win)
        for _ in range(3): X |= {p for p, (pp, _n) in P.items() if pp in X and p != pp}
    except Exception: pass
    return X


def over(win, x, pid=0):
    """V1.6.29 這件工作自己有沒有超過它那一份（0＝沒有）.
    以前看的是 TikLive 全部加起來有沒有超過：轉字幕自己就用滿了，AI 一直停著等它，幾十分鐘進度都不動，畫面上還寫在跑.
    現在：各看各的；而且顯示卡還有空的時候不用停（沒有人在搶，停著只是浪費）. 你自己調過百分比的，一定照那個數字."""
    w = real(win); r = resp(win)
    try:
        if not r or central_on(win): return float(w._hlp_over())               # 中央沒在管：照原本的
        if paused(win): return 9.0
        if gov(win) < 0.12: return 9.0                                           # V1.6.45 你正在用、整台沒有空了：先停著，空出來再接著跑
        A = [a for a in job_fn(win, x) if a.get('go', True)]; sh = sum(float(a.get('share') or 0) for a in A)
        if not sh: return float(w._hlp_over())
        c0 = cap(win); k = min(1.0, float(w._hlp_cap_eff()[0]) / max(1.0, float(c0[0]))) if c0 else 1.0      # 在玩遊戲、顯示卡太熱：大家一起往下降
        u = w._hlp_usage() or {}; av = 100.0 - float(_n(r.get('reserve_now'), 0, 90, 5)); ga = (G(w)['_side_module']('gpus').use(w, x['gc']) if x.get('gc') else None); ga = u.get('gpu_all') if ga is None else ga; o = 0.0      # V1.6.42 兩張卡：只看它自己用的那張忙不忙
        if pid and (ga is None or float(ga) >= (av - 10) * k or any(a.get('pin') for a in A)): o = float(w._hlp_gpu_mine(tree(win, pid)) or 0) / max(5.0, min(100.0, sh) * k) - 1.0
        if pid and x.get('gc'):                                                 # V1.6.43 這張卡你給它幾 %
            pc = G(w)['_side_module']('gpus').pct(w, x['gc'])
            if 0 < pc < 100: o = max(o, float(w._hlp_gpu_mine(tree(win, pid)) or 0) / pc - 1.0)
        if float(u.get('cpu_all') or 0) >= 90 and u.get('cpu') is not None: o = max(o, float(u['cpu']) / max(5.0, float(_n(r.get('cpu_share'), 1, 100, 100)) * k) - 1.0)
        return max(0.0, o)
    except Exception: return float(w._hlp_over())


class _LII(ctypes.Structure):                                                   # 型別只在載入這個檔時建一次（V1.5.42 的教訓：不要每次呼叫都建）
    _fields_ = [('cbSize', ctypes.c_uint), ('dwTime', ctypes.c_uint)]


class _MEM(ctypes.Structure):
    _fields_ = [(n, ctypes.c_ulonglong) for n in ('total', 'free', 'used')]


def idle_s():
    """鍵盤滑鼠多久沒動（秒）；量不到回 None."""
    if os.name != 'nt': return None
    try:
        x = _LII(); x.cbSize = ctypes.sizeof(_LII)
        if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(x)): return None
        return ((ctypes.windll.kernel32.GetTickCount() - x.dwTime) & 0xFFFFFFFF) / 1000.0
    except Exception: return None


def _vram(win):
    """顯示記憶體 [用掉, 總共] GB（直接問驅動；10 秒問一次）."""
    S = st(win); c = S.get('vram')
    if c and time.time() - c[0] < 10: return c[1]
    v = None
    try:
        d = (G(win).get('_NVML') or {}).get('dll')
        if d is None: G(win)['_nvml_rows'](); d = (G(win).get('_NVML') or {}).get('dll')
        if d is not None:
            n = ctypes.c_uint(0); d.nvmlDeviceGetCount_v2(ctypes.byref(n)); R = {}; nm = ctypes.create_string_buffer(128); num = G(win)['_side_module']('gpus').num
            for i in range(min(8, n.value)):                                    # V1.6.42 每張卡都問，讀不到的跳過
                h = ctypes.c_void_p(); m = _MEM()
                if d.nvmlDeviceGetHandleByIndex_v2(ctypes.c_uint(i), ctypes.byref(h)) == 0 and d.nvmlDeviceGetMemoryInfo(h, ctypes.byref(m)) == 0 and m.total:
                    d.nvmlDeviceGetName(h, nm, ctypes.c_uint(128)); R[num(nm.value.decode('utf-8', 'ignore')) or str(i)] = [round(m.used / 2 ** 30, 1), round(m.total / 2 ** 30, 1)]
            S['vrs'] = R; v = R.get(me(win)) or next(iter(R.values()), None)
    except Exception: v = None
    S['vram'] = (time.time(), v); return v


def net_rate(win):
    """這台現在每秒 [下載, 上傳] 幾 MB（實體網路卡，家裡互傳的也算）；還沒量到 None."""
    S = st(win); now = time.monotonic(); c = S.get('net0')
    if c and now - c[0] < 3: return S.get('net')
    try: r = G(win)['net_octets']()
    except Exception: r = None
    if not r: S['net0'] = S['net'] = None; return None
    S['net'] = [round(max(0, r[i] - c[1][i]) / (now - c[0]) / 1e6, 2) for i in (0, 1)] if c and now - c[0] < 60 else None; S['net0'] = (now, r); return S['net']


def my_sys(win):
    w = real(win)
    try: sm = (w.sysmon.data or {}) if getattr(w, 'sysmon', None) else {}
    except Exception: sm = {}
    g = [float(x.get('use') or 0) for x in (sm.get('gpus') or [])]
    o = {'cpu': sm.get('cpu'), 'ram': sm.get('ram'), 'gpu': max(g) if g else None, 'disk': [{'n': str(k)[:1], 'busy': round(float(v))} for k, v in sorted((sm.get('disk_busy') or {}).items())][:12]}
    v = _vram(w)
    if v: o['vram'] = v
    v = net_rate(w)
    if v: o['net'] = v
    try: g2 = G(w)['_side_module']('gpus').rep(w, st(w).get('vrs') or {})
    except Exception: g2 = None
    if g2: o['gpus'] = g2
    return o


def sing_cpu(win):
    """聽唱歌的工人（tlm_sing，另外一個程式，不是我開的）和它開的程式用了整台幾 % 的 CPU；讀不到＝0. 只在回報那條線用."""
    if os.name != 'nt': return 0.0
    try:
        w = real(win); S = st(w); k = ctypes.windll.kernel32; me_ = w._hlp_pids()
        class PE(ctypes.Structure): _fields_ = [('dwSize', ctypes.c_ulong), ('cntUsage', ctypes.c_ulong), ('pid', ctypes.c_ulong), ('hp', ctypes.c_size_t), ('mod', ctypes.c_ulong), ('th', ctypes.c_ulong), ('pp', ctypes.c_ulong), ('pc', ctypes.c_long), ('fl', ctypes.c_ulong), ('exe', ctypes.c_wchar * 260)]
        k.CreateToolhelp32Snapshot.restype = ctypes.c_void_p; k.OpenProcess.restype = ctypes.c_void_p
        h = k.CreateToolhelp32Snapshot(2, 0); e = PE(); e.dwSize = ctypes.sizeof(PE); P = {}
        try:
            ok = k.Process32FirstW(ctypes.c_void_p(h), ctypes.byref(e))
            while ok: P[e.pid] = (e.pp, e.exe.lower()); ok = k.Process32NextW(ctypes.c_void_p(h), ctypes.byref(e))
        finally: k.CloseHandle(ctypes.c_void_p(h))
        X = {p for p, (_, n) in P.items() if n.startswith('tlm_sing') and p not in me_}
        for _ in range(2): X |= {p for p, (pp, _n) in P.items() if pp in X}
        T = {}
        for p in X - me_:
            h = k.OpenProcess(0x1000, False, p)
            if not h: continue
            try:
                a, b, c_, u_ = (ctypes.c_ulonglong() for _ in range(4))
                if k.GetProcessTimes(ctypes.c_void_p(h), ctypes.byref(a), ctypes.byref(b), ctypes.byref(c_), ctypes.byref(u_)): T[p] = c_.value + u_.value
            finally: k.CloseHandle(ctypes.c_void_p(h))
        now = time.time(); t0, O = S.get('sing_c') or (0, {}); S['sing_c'] = (now, T)
        return 0.0 if now - t0 > 60 else round(max(0.0, sum(v - O[p] for p, v in T.items() if p in O) / 1e7 / max(0.5, now - t0) / (os.cpu_count() or 1) * 100), 1)
    except Exception: return 0.0


def my_report(win):
    w = real(win); main = central_on(w)
    o = {'v': 2, 'from': me(w), 'app': 'TikLive', 'ver': 'V' + str(G(w).get('APP_VERSION') or ''), 'sys': my_sys(w), 'actions': main_actions(w) if main else helper_actions(w),
         'obey': True if main else resp(w) is not None, 'ui': SPEC}                # V1.5.56 obey＝現在是不是照中央的；ui＝舊的上限拉桿已經拿掉、換成公版入口
    i = idle_s()
    if i is not None: o['idle_s'] = round(i)
    if not main:
        z = st(w).get('guest')
        if z and time.time() - z['t'] < 15: o['other'] = {'gpu': round(z['v']), 's': round(time.time() - z['t0'])}      # 只有數字，不報是哪個程式
        try:
            try: u = w._hlp_usage() or {}                                       # V1.5.79 每次回報都重算（以前沒人在看的時候是舊的數字）
            except Exception: u = w.__dict__.get('_hlp_u', {}).get('d') or {}
            o['use'] = {'cpu': None if u.get('cpu') is None else min(100.0, round(float(u['cpu']) + sing_cpu(w), 1)), 'gpu': u.get('gpu')}      # 連聽唱歌的工人一起算
        except Exception: pass
    else:
        try:
            S = st(w); H = S.setdefault('cpu_h', []); H.append(float(o['sys'].get('cpu') or 0)); del H[:-6]      # 最近 30 秒最高的 CPU
            c = max(H); cap0 = int(w._hlp_cap())
            o['use'] = {'cap': 10 if c >= 88 else min(cap0, 40) if c >= 75 else cap0}
        except Exception: pass
    return o


def _probf(win): return Path(G(win)['PACKAGE_ROOT']) / '_DB_SSD' / 'problems.json'


def probs(win, act='', h=0):
    """有問題、先跳過的 [{t, act 哪個功能, sid, lb 編號, nm, why}]，新的在最後. h＝只要最近幾小時的."""
    s = win.__dict__.setdefault('_probs', {})
    if 'L' not in s:
        try: s['L'] = [x for x in json.loads(_probf(win).read_text(encoding='utf-8')) if isinstance(x, dict)]
        except Exception: s['L'] = []
    return [x for x in s['L'] if (not act or x.get('act') == act) and (not h or time.time() - float(x.get('t') or 0) < h * 3600)]


def prob(win, act, sid, why, nm=''):
    """V1.6.38 使用者 12/28 00:36：「以後遇到問題的可以先跳過，不要卡在它；有問題的就回報」. 記一筆、寫紀錄；調度頁上面會出現一天."""
    L = probs(win); s = win._probs; sid = int(sid)
    try: lb = str(win._sid_label(sid))
    except Exception: lb = f'#{sid}'
    s['L'] = [x for x in L if not (x.get('act') == act and int(x.get('sid') or 0) == sid)][-99:] + [{'t': round(time.time()), 'act': act, 'sid': sid, 'lb': lb, 'nm': str(nm)[:40], 'why': str(why)[:120]}]
    try: p = _probf(win); t = p.with_suffix('.tmp'); t.write_text(json.dumps(s['L'], ensure_ascii=False), encoding='utf-8'); os.replace(t, p)
    except Exception: pass
    try: win._wd_log(f"⏭ 有問題，先跳過：{lb} {nm} {'轉字幕' if act == 'stt' else act}：{why}")
    except Exception: pass


def _act(i, lab, kind, state, prog=None, note='', speed=None, cur=None, work=None, bad=0):
    o = {'id': i, 'label': lab, 'kind': kind, 'state': state}
    if cur: o['cur'] = cur
    if work: o['work'] = work
    if speed: o['speed'] = speed
    if bad: o['bad'] = bad
    if prog is not None and state == 'run': o['prog'] = round(max(0.0, min(100.0, float(prog))))
    if note: o['note'] = note
    return o


def main_actions(w):
    """1060 主程式在做什麼（全部鎖定最高，中央不會限制它；只是讓畫面看得到）. 只看記憶體裡的東西，不碰資料庫、不碰硬碟."""
    out = []
    try: n = len((w._live_now() or {}).get('live') or [])
    except Exception: n = 0
    out.append(_act('record', '錄影監控', 'cpu', 'run' if n else 'idle', note=f'{n} 場' if n else ''))
    try: c = (w._yt_state() or {}).get('cur')
    except Exception: c = None
    out.append(_act('upload', '上傳 YouTube', 'cpu', 'run' if c else 'idle', prog=(100.0 * float(c.get('sent') or 0) / float(c['size'])) if c and c.get('size') else None, speed={'now': float((w._yt_state() or {}).get('speed') or 0) / 1e6, 'unit': 'MB/s'} if c else None))
    try:
        W_ = [i for i in (w._yt_q() or {}).get('items') or [] if i.get('state') == 'wait']
        if W_: out[-1]['work'] = [{'what': '等上傳', 'n': len(W_), 'gb': sum(float(i.get('size') or 0) for i in W_) / 1e9}]; out[-1]['q'] = len(W_)
        if c and c.get('size'): out[-1]['cur'] = {'what': '影片', 'n': 1, 'gb': float(c['size']) / 1e9}
    except Exception: pass
    try: q = G(w)['_merge_queue'](); a = any(G(w)['_mq_act_t'](q)); nw = len(q.get('waiting') or [])      # V1.6.29 四條線都算（以前只看第一條，慢的那條在重新壓縮也寫成「在等」）
    except Exception: a = False; nw = 0
    try: I_ = list((w._merge_estimates_cached(120.0) or {}).get('items') or []) if a or nw else []
    except Exception: I_ = []
    R_ = [x for x in I_ if x.get('state') == 'active']; W_ = [x for x in I_ if x.get('state') != 'active']; sm = lambda L: sum(float(x.get('bytes') or 0) for x in L) / 1e9; hd = max(R_, key=lambda x: float(x.get('left') or 0), default=None)
    o_ = _act('convert', '轉檔', 'cpu', 'run' if a else 'wait' if nw else 'idle', prog=hd.get('pct') if a and hd else None, note='' if a and R_ else f'排隊 {nw}' if nw else '', cur={'what': '重新壓縮' if hd.get('mode') == 'encode' else '影片', 'n': len(R_), 'gb': sm(R_)} if a and R_ else None, work=[{'what': '影片', 'n': nw, 'gb': sm(W_)}] if nw else None)
    o_['q'] = nw; lf = max([float(x.get('finish') or 0) for x in I_] or [0]) - time.time()
    if lf > 60: o_['left_s'] = round(lf)
    out.append(o_)
    try: L = w._stt_lanes() or {}; cur = [L[k] for k in ('fg', 'bg') if L.get(k)]
    except Exception: cur = []
    c_ = cur[0] if cur else None                                                 # V1.6.37 寫得出在做哪一步、多長（以前只有一個 %，卡住也看不出在幹嘛）
    out.append(_act('stt', '轉字幕', 'compute', 'run' if cur else 'idle', prog=c_.get('pct') if c_ else None, note=str(c_.get('stage') or '')[:30] if c_ else '', cur={'what': '聲音', 'n': 1, 'gb': 0.0, 'h': round(float(c_['audio_s']) / 3600, 2)} if c_ and float(c_.get('audio_s') or 0) > 0 else None))
    pb = probs(w, 'stt', 24)                                                     # V1.6.38 有問題先跳過的：寫在最上面一天
    if pb: out[-1]['ask'] = f"{pb[-1]['lb']} 聲音有問題，字幕先跳過" + (f'（共 {len(pb)} 場）' if len(pb) > 1 else ''); out[-1]['bad'] = len(pb)
    try: b = bool((w._jh_S() or {}).get('busy'))
    except Exception: b = False
    out.append(_act('highlight', '精華', 'cpu', 'run' if b else 'idle'))
    try:
        n = int((w._jh_S() or {}).get('qn') or 0)
        if n: out[-1]['work'] = [{'what': '等看的場次', 'n': n}]; out[-1]['q'] = n
    except Exception: pass
    try:
        z = G(w)['_side_module']('sidehdd').act(w)                              # 🗄 有選硬碟才有這一格
        if z: out.append(_act('side', '搬零碎檔案', 'cpu', z[0], prog=z[1], note=z[2]))
    except Exception: pass
    return out


def _sing_low(w):
    """V1.6.30 聽唱歌放聲音的那顆硬碟（這台）剩不到 4 GB → 給使用者看的一句話；夠就 ''. 一分鐘看一次，只看剩多少."""
    import shutil
    S = st(w); c = S.get('slw')
    if c and time.time() - c[0] < 60: return c[1]
    r = ''
    try:
        d = str(json.loads((G(w)['_side_module']('singlab').a_dir(w) / 'agent.json').read_text(encoding='utf-8')).get('data') or ''); f = shutil.disk_usage(d).free / 1e9
        if f < 4: r = f"{me(w)} 的 {d[:1].upper() + ' 槽' if d[1:2] == ':' else '硬碟'}只剩 {f:.0f} GB，清一下才能聽唱歌"
    except Exception: pass
    S['slw'] = (time.time(), r); return r


def _sing_busy(w):
    try:
        z = json.loads((w.SB_DIR.parent / 'TikLive' / 'singlab.json').read_text(encoding='utf-8'))
        return bool(z.get('busy') and time.time() - float(z.get('t') or 0) < 40)
    except Exception: return False


def _dl_busy(w):
    """💃 B03：3060 的工人正在算跳舞實驗室的（它自己寫的小檔）."""
    try:
        z = json.loads((w.SB_DIR.parent / 'TikLive' / 'dlab.json').read_text(encoding='utf-8'))
        return bool(z.get('busy') and time.time() - float(z.get('t') or 0) < 40)
    except Exception: return False


def ai_tot(stage, pct, sing=False):
    """AI 看一支影片分好幾步，每一步自己從 0 走到 99 → 換成整支做到幾 %（不會走到底又回到 0）."""
    p = max(0.0, min(100.0, float(pct or 0))) / 100; s = str(stage or ''); B = {'看關鍵畫面': (0, 50), '看段落動作': (50, 80), '聽唱歌': (80, 98), '看嘴巴': (98, 99)} if sing else {'看關鍵畫面': (0, 60), '看段落動作': (60, 98)}
    if '做完' in s: return 100.0
    a, b = next((v for k, v in B.items() if k in s), (0, 0)); return round(a + (b - a) * p, 1)


def why_wait(step):
    """手上這件寫的步驟 → 為什麼停在原地（'' ＝真的在跑）."""
    s = str(step or ''); m = re.search(r'停在原地：([^·（]{1,30})', s)
    if m: return m.group(1).strip()
    return '等前一支看完' if '可以跑了' in s else '這台很忙 先讓一下' if '讓路中' in s else ''


def halves(x):
    """一件工作 → [(功能, run／wait, 進度, 為什麼停著)]. 精華一支影片有兩半（看動作一兩分鐘、AI 看跳舞幾十分鐘），各算各的，畫面才知道哪一半在動."""
    k = str(x.get('kind') or 'stt'); s = x.get('st')
    if k != 'jh' or s != 'run': w_ = why_wait(x.get('step')) if s == 'run' else ''; return [(KIND.get(k, 'stt'), 'wait' if w_ else s, x.get('pct'), w_)]
    o = []; two = 'ai_s' in x
    if x.get('kind2') != 'ai': w_ = why_wait(x.get('step')); o.append(('motion', 'wait' if w_ else 'run', x.get('mp') if two else x.get('pct'), w_))
    if two or x.get('kind2') == 'ai': w_ = why_wait(x.get('ai_s') if two else x.get('step')); o.append(('ai_dance', 'wait' if w_ else 'run', x.get('ai_p') if two else x.get('pct'), w_))
    return o


def spnow(w, j, x, pct=None):
    """手上這一件現在幾倍速：看最近兩分鐘進度走了多少（停在原地＝0）. 下載、複製的時候不算."""
    D = st(w).setdefault('spm', {}); k = str(x.get('kind') or 'stt'); now = time.time(); p = _n(x.get('pct') if pct is None else pct, 0, 100); s = str(x.get('step') or '')
    d = float(_n(x.get('min'), 0, 1e5, 0)) * 60 if k == 'stt' else float(_n(x.get('dur'), 0, 1e7, 0))
    if k not in ('jh', 'ai', 'aiurl', 'pre', 'stt', 'conv') or x.get('st') != 'run' or not d or p is None or '下載' in s or '複製' in s: D.pop(j, None); return None
    L = D.setdefault(j, [])
    if L and p < L[-1][1]: L.clear()
    L.append((now, p))
    while len(L) > 2 and now - L[1][0] > 120: L.pop(0)
    return round((p - L[0][1]) / 100 * d / (now - L[0][0]), 1) if now - L[0][0] >= 20 else None


def helper_actions(w):
    """幫手在做什麼：照手上的工作（_hlp_j）歸成六種動作. 被中央叫停的、停在原地的（等前一支、先讓路），都報「在等」並寫原因."""
    agg = {}; SP = {}; J_ = dict(w.__dict__.get('_hlp_j') or {}); D_ = st(w).get('spm') or {}; CU, WK = {}, {}
    for q in [q for q in D_ if (q[0] if isinstance(q, tuple) else q) not in J_]: D_.pop(q, None)
    try: FS = (w._hlp_sum() or {}).get('fs') or {}
    except Exception: FS = {}
    for f, (n, mn, sc) in FS.items(): SP[f] = {'avg': mn * 60 / max(1, sc), 'n': n, 'h': mn / 60}
    try: FE = (w._hlp_sum() or {}).get('fe') or {}
    except Exception: FE = {}
    for j, x in J_.items():
        if x.get('st') not in ('run', 'wait'): continue
        k = str(x.get('kind') or 'stt')
        for i, s, pct, why in halves(x):                                        # V1.6.29 看動作、AI 看跳舞分開算
            try:                                                                # V1.6.22 手上這件、排隊的各是幾件、幾 GB、幾小時（停在原地的也是手上這件）
                z = (CU if x['st'] == 'run' else WK).setdefault(i, {'what': '聲音' if k == 'stt' else '片段' if k == 'emb' else '影片', 'n': 0, 'gb': 0.0, 'h': 0.0})
                z['n'] += 1; z['gb'] += float(x.get('gb') or 0); z['h'] += float(x.get('min') or 0) / 60 if k == 'stt' else float(x.get('dur') or 0) / 3600
            except Exception: pass
            try: v = spnow(w, (j, i), x, pct)
            except Exception: v = None
            if v is not None: z = SP.setdefault(i, {}); z['now'] = z.get('now', 0) + v
            a = agg.setdefault(i, {'run': 0, 'wait': 0, 'pct': None, 'ph': '', 'why': '', 'on': 0}); a[s] += 1; a['on'] += x['st'] == 'run'
            if why: a['why'] = why
            p = _n(pct, 0, 100)
            if x['st'] == 'run' and p is not None and (s == 'run' or a['pct'] is None): a['pct'] = p; a['ph'] = '下載中' if '下載' in str(x.get('step') or '') else ''
    if _sing_busy(w): agg['sing'] = {'run': 1, 'wait': 0, 'pct': None, 'ph': '', 'why': '', 'on': 1}
    if _dl_busy(w): agg['dance_lab'] = {'run': 1, 'wait': 0, 'pct': None, 'ph': '', 'why': '', 'on': 1}
    pz = paused(w); out = []; A = (resp(w) or {}).get('actions') or {}
    for i, lab in ACTS:
        if i == 'ask' and i not in agg: continue                                # V1.6.76 🗨 有在問才有這一格
        if i == 'conv' and i not in agg and me(w) not in ('3060', '4080'): continue           # V1.6.70 兩台都幫忙轉檔
        a = agg.get(i) or {'run': 0, 'wait': 0, 'pct': None, 'ph': '', 'why': '', 'on': 0}; s = 'run' if a['run'] else 'wait' if a['wait'] else 'idle'
        if s == 'run' and (pz and i not in ('dance_lab', 'old_life') or (A.get(i) or {}).get('go') is False): s = 'wait'      # V1.5.67 每個功能分開看：被叫停的那個停在原地，其他照跑
        q = a['wait'] + a['run'] - a['on']; nt = a['why'] if s == 'wait' and a['why'] and (A.get(i) or {}).get('go', True) else ' '.join(t for t in (a['ph'], f"排隊 {q}" if q and a['run'] else '') if t)
        out.append(_act(i, lab, 'cpu' if i in ('old_life', 'dance_lab') else 'compute', s, prog=a['pct'], note=nt, speed=SP.get(i), cur=CU.get(i), work=[WK[i]] if i in WK else None, bad=FE.get(i, 0)))
        if i == 'conv' and any(x.get('mild') for x in J_.values() if x.get('kind') == 'conv' and x.get('st') in ('run', 'wait')): out[-1]['mild'] = 1      # V1.6.66 只是清堆著的：別的 AI 不用停
        if i == 'sing' and _sing_low(w): out[-1]['ask'] = _sing_low(w)
        try:                                                                    # V1.6.43 現在用哪張卡
            GP = G(w)['_side_module']('gpus')
            if GP.two(w) and s == 'run':
                gc = {GP.nm(w, GP.dev(w)[0])} if i == 'sing' else {str((x.get('ctx') or {}).get('gc') or '') for x in J_.values() if x.get('kind', 'stt') == 'stt'} if i == 'stt' else {str(x.get('gc') or '') for x in J_.values() if x.get('st') == 'run' and i in (KIND.get(str(x.get('kind'))), KIND.get(str(x.get('kind2'))))} if i in CARDF else set()
                if gc - {''}: out[-1]['gc'] = sorted(gc - {''})
        except Exception: pass
    return out


def info(win):
    """TikLive 自己網頁上的「🚦 效能調度」（只能看）：中央在哪、這台連上了沒、中央現在給這台多少."""
    w = real(win); S = st(w); c = S.get('cli') or {}; r = c.get('r') or {}; main = central_on(w); ok = time.time() - float(c.get('ok') or 0) < DEAD
    us = urls(w) if main else list((S.get('cc') or {}).get('urls') or [])
    o = {'ok': True, 'me': me(w), 'central': main, 'linked': ok, 'why': '' if ok else str(c.get('why') or '還沒開始'), 'enabled': bool(r.get('enabled')) if ok else None, 'urls': us,
         'reserve_now': r.get('reserve_now') if ok else None, 'cpu_share': r.get('cpu_share') if ok else None, 'boost': r.get('boost') if ok else None, 'srv_err': S.get('srv_err') or ''}
    if main:                                                                    # V1.5.57 有人打開這一頁、伺服器還沒開 → 馬上開（不用等下一分鐘）
        H = hold(w); o['srv'] = bool(H.get('srv')); o['port'] = port(w); o['srv_note'] = S.get('srv_note') or ''
        if not o['srv']:
            try: start(w)
            except Exception: pass
    k_ = key(w) if main else str((S.get('cc') or {}).get('key') or '')           # V1.5.56 公版畫面（只能看）的網址：# 後面那段不會送到伺服器，只能看、不能改
    o['view'] = [f'{u}/view#v={vkey(k_)}' for u in us] if k_ else []
    if main: o['state'] = state(w)
    else: o['mine'] = [{'id': i, 'kind': k, 'state': s, **((r.get('actions') or {}).get(i) or {})} for i, (k, s) in (S.get('mine') or {}).items()]
    return o


def log_line(win):
    """LOG 匯出用的一行."""
    w = real(win); S = st(w); c = S.get('cli') or {}; ok = time.time() - float(c.get('ok') or 0) < DEAD
    s = f"🚦 調度：這台是 {me(w)}、" + ('中央' if central_on(w) else '客戶端') + f"、{'連著' if ok else '沒連上（' + str(c.get('why') or '') + '）'}"
    if central_on(w):
        A = calc(w, 5.0); H = hold(w)
        s += f"；伺服器{'開著（' + str(port(w)) + ' 埠' + ('；' + str(S.get('srv_note')) if S.get('srv_note') else '') + '）' if H.get('srv') else '沒開（' + str(S.get('srv_err') or '還沒開始') + '）'}" + (f"、處理請求出過錯 {int(S.get('n_500') or 0)} 次（最後一次：{S.get('req_err')}）" if S.get('req_err') else '') + f"、https {'有' if S.get('ts_ok') else '沒有'}、調度{'開著' if A['on'] else '關著（只看）'}；最近 20 秒有回報：" + ('、'.join(f'{k[1]}@{k[0]}' for k in sorted({x[:2] for x in A['act']})) or '沒有')
        try:                                                                    # V1.5.57 真機驗收要看的：誰還在用舊的方式、公版畫面開過幾次、金鑰不對幾次、被擋掉幾次
            now = time.time()
            with S['lk']: R = {k: v for k, v in S['rep'].items() if now - v['t'] < DEAD}
            old = sorted(f'{k[1]}@{k[0]}' for k, v in R.items() if v.get('obey') is False); noui = sorted(f'{k[1]}@{k[0]}' for k, v in R.items() if int(v.get('ui') or 0) < SPEC)
            s += (f"；還沒照中央：{'、'.join(old) or '沒有'}" if A['on'] else '') + f"；舊畫面還在：{'、'.join(noui) or '沒有'}；公版畫面開過 {int(S.get('n_view') or 0)} 次、沒登入或金鑰不對 {int(S.get('n_401') or 0)} 次、太頻繁擋掉 {int(S.get('n_drop') or 0)} 次"
            hn = [f"{m} {'連上了' if v['ok'] else '沒連上（' + v['why'] + '）'}" for m, v in sorted((S.get('hnote') or {}).items()) if now - v['t'] < 300]
            s += f"；幫手自己說：{'、'.join(hn) or '還沒收到（幫手要 V1.5.58 以上才會說）'}"
            b = A.get('boost')
            if b: s += f"；絕對優先 {b.get('app')}"
            held = sorted({f'{k[1]}@{k[0]}' for k, v in A['act'].items() if not v.get('go') and not v.get('hold')})
            if held: s += f"；現在被叫停：{'、'.join(held)}"
            C_ = cfg(w); hs = sorted(k for k, v in (C_.get('holds') or {}).items() if v); ts = sorted(f'{k}={v}' for k, v in (C_.get('tiers') or {}).items() if '@' in k)      # V1.5.67 每個功能單獨調的
            if hs: s += f"；按了先停的功能：{'、'.join(hs)[:300]}"
            us_ = [f"{k[1]}@{k[0]} 用 {v['use'].get('cpu', '沒回報')}%／分到 {A['cpu'].get(k, '—')}%" for k, v in sorted(R.items()) if any(a['state'] == 'run' for a in v['acts'])]
            if us_: s += f"；CPU：{'、'.join(us_)}"
            ov_ = sorted((S.get('over') or {}).items(), key=lambda x: -x[1])[:6]
            if ov_: s += f"；開著調度還用超過的時間（開程式到現在）：{'、'.join(f'{k[1]}@{k[0]} {round(v / 60)} 分' for k, v in ov_)}"
            ls_ = sorted(f'{k}={v}' for k, v in (C_.get('limits') or {}).items())
            if ls_: s += f"；速度上限：{'、'.join(ls_)[:300]}"
            if ts: s += f"；單獨調過順位的功能：{'、'.join(ts)[:300]}"
        except Exception: pass
    return s
