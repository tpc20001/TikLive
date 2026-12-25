"""🧾 還留在硬碟的原檔：每一場「為什麼還沒刪」（V1.5.64，使用者 12/25）.

使用者：「已經上傳到 YouTube 了、但是檔案還存在的，日期超過七天、還在硬碟裡面的，都列出來；因為加一加二卡著的、被我設等級而鎖住的也列出來。
我發現這顆硬碟裡面還有十月跟十一月的檔案。」

清單本身只列、不刪。V1.5.72 起這裡也放「傳好就刪」的一次性設定（enable）和刪除的速度控制（gate／wait）。判斷的順序照「原檔保留期限」（app.py 的 _ret_tick）一條一條對，所以這裡寫的原因就是它真的沒刪的原因。
在背景執行緒跑（會問資料庫、看檔案大小），不要在畫面執行緒叫。
"""
import json, os, sys, time
from pathlib import Path

VID = ('.mp4', '.flv', '.ts', '.mkv', '.mov')
# 代號：(畫面上的名字, 這一類會不會自己消失)
KINDS = {
    'live': ('直播／錄影中', True),
    'fav': ('⭐ 收藏的場次：不會自動刪', False),
    'lv2': ('標了 +2 保存、還沒傳上 YouTube：不會自動刪', False),
    'lv1': ('標了 +1 待剪輯、還沒傳上 YouTube：不會自動刪', False),
    'nograde': ('這位主播沒有等級（或主播已經刪掉）：沒有規則可以照，不會自動刪', False),
    'ytkeep': ('等級設成「傳好 YouTube 還留原檔」：天數還沒到', True),
    'ytdue': ('YouTube 傳好了：排隊慢慢刪（一次一場，電腦忙就停）', True),
    'ytup': ('正在上傳 YouTube', True),
    'ytproc': ('傳上去了，YouTube 還在處理', True),
    'ytwait': ('排隊等上傳 YouTube（還沒輪到，不受天數限制）', True),
    'ytbad': ('要傳 YouTube 但沒傳成（被跳過／失敗）：不會自動刪', False),
    'ytnone': ('這個等級要傳 YouTube，但這場沒有排進上傳：不會自動刪', False),
    'fgrade': ('F 級（要刪的）：照 F 級自己的流程刪，不看天數', True),
    'forever': ('這個等級不傳 YouTube、也沒設保留天數：永久留著', False),
    'noend': ('不傳 YouTube 的等級，但這場沒有下播時間的紀錄：不會自動刪', False),
    'bewait': ('不傳 YouTube 的等級：保留天數還沒到', True),
    'bedue': ('保留天數到了：下一輪就會刪', True),
}


def G(win): return sys.modules[type(win).__module__].__dict__


# ---------- V1.5.72 使用者 12/25 18:10「確定打開」：傳上 YouTube、確認好就刪原檔（S 級、+1／+2 也一樣）；B 改成要傳；E 看完動作再留 7 天 ----------
AUTO_N = 6                                                                      # 自動的一輪最多處理幾場（使用者：「慢慢的、循序的刪，要有速度的控制，不要讓系統卡死」）
AUTO_REST = 30                                                                  # 每一場中間休息幾秒
PURGE_N = 20; PURGE_REST = 5                                                    # 隔離區真的刪檔：一輪最多幾個、每個中間休息幾秒


def enable(win):
    """只做一次：改等級設定（存在使用者的等級設定裡，之後他自己改的不會再被蓋掉）。原本的設定留一份在 ret_rule_v72.json."""
    if win.__dict__.get('_ret72'): return False
    p = Path(G(win)['PACKAGE_ROOT']) / '_DB_SSD'; f = p / 'ret_rule_v72.json'
    if f.exists(): win.__dict__['_ret72'] = 1; return False
    L = [{'k': x['k'], 'n': x['n'], 'c': x['c'], 'yt': int(x.get('yt') or 0), 'keep': int(x.get('keep', 1))} for x in win._rv_gdefs()]; D = dict(win._ret_gdays() or {})
    p.mkdir(parents=True, exist_ok=True); tp = f.with_suffix('.tmp'); tp.write_text(json.dumps({'t': round(time.time()), 'gdefs': L, 'gdays': D}, ensure_ascii=False), encoding='utf-8')   # 存不了就丟例外、什麼都不改
    N = [dict(x) for x in L]
    for x in N:
        if x['k'] == 'B': x['yt'] = 1
        if x['yt']: x['keep'] = 0
    D['E'] = 7.0; q = p / 'ret_gdays.json'; t2 = q.with_suffix('.tmp'); t2.write_text(json.dumps(D), encoding='utf-8')
    os.replace(t2, q); win.ui_settings.setValue('rv_gdefs', json.dumps(N, ensure_ascii=False)); os.replace(tp, f)
    win.__dict__['_ret72'] = 1; win.__dict__.pop('_retgd_c', None); win.__dict__.pop('_ytgr_c', None)
    win._wd_log('🗓 照使用者 12/25 的決定：YouTube 傳好、確認過就刪原檔（S 級也一樣）；B 級改成要傳；E 級看完動作再留 7 天')
    return True


def gate(win, path=''):
    """現在適不適合刪：''＝可以；不然是原因（電腦忙、那顆硬碟忙、正在搬檔）."""
    try:
        b, w = win._busy_guard(ignore_c=True)
        if b: return w or '電腦忙'
    except Exception: pass
    try:
        d = (getattr(getattr(win, 'sysmon', None), 'data', {}) or {}); fresh = d.get('t') and time.time() - float(d.get('t') or 0) <= 30
        if fresh and float(d.get('cpu') or 0) >= 85: return f"CPU {float(d['cpu']):.0f}%"
        dv = (Path(str(path)).drive or '').upper()[:2]
        bz = max([float(v) for k, v in (d.get('disk_busy') or {}).items() if not dv or str(k).upper()[:2] == dv] or [0]) if fresh else 0
        if bz >= 70: return f'{dv} 硬碟忙 {bz:.0f}%'
    except Exception: pass
    return ''


def wait(win, path='', limit=900):
    """等到不忙；等超過 limit 秒還在忙就回 False（這輪先收工，下一輪再來）."""
    t0 = time.time()
    while True:
        if G(win)['_app_closing'](): return False
        if not gate(win, path): return True
        if time.time() - t0 >= limit: return False
        time.sleep(5)


def rest(win, sec):
    for _ in range(int(sec)):
        if G(win)['_app_closing'](): return
        time.sleep(1)


def e_left(win, sid, end, dd, now, done):
    """E 級還剩幾天：看完動作那天起算 dd 天；還沒看的照舊，下播 14 天（或 dd，取大的）."""
    try: t = float((done.get(str(sid)) or {}).get('t') or 0)
    except Exception: t = 0
    return max(1.0, float(dd)) - (now - max(t, end)) / 86400 if t else max(14.0, float(dd)) - (now - end) / 86400


def _size(vi, SZ, s):
    """這一場還在硬碟的影片：大小、幾個檔、在哪幾顆硬碟."""
    b = 0; n = 0; dr = set()
    for p in vi.get(s) or vi.get(str(s)) or []:
        sp = str(p)
        if not sp.lower().endswith(VID): continue
        z = SZ.get(sp)
        if z is None:
            try: z = os.path.getsize(sp)
            except Exception: z = 0
        if not z: continue
        b += int(z); n += 1; dr.add((Path(sp).drive or sp[:2]).upper())
    return b, n, sorted(dr)


def scan(win, limit=8000):
    now = time.time(); vi = win._vb_index() or {}; SZ = (win.__dict__.get('_vb_idx') or {}).get('sz') or {}
    sids = sorted({int(s) for s in vi if vi.get(s)})
    R = win._grade_rule_of() or {}; U = win._sid_users(sids) or {}; busy = set(win._busy_session_ids() or ())
    try: fav = win._hlf_sids() or {}
    except Exception: fav = {}
    notes = win._snote_all() or {}
    qst = {}; rdy_t = {}; qerr = {}; qurl = set()
    for x in (win._yt_q() or {}).get('items') or []:
        try: s = int(x['sid'])
        except Exception: continue
        qst.setdefault(s, set()).add(x.get('state'))
        if x.get('state') == 'ready': rdy_t[s] = max(rdy_t.get(s, 0), float(x.get('ready_t') or x.get('done_t') or x.get('t') or 1))
        if x.get('err'): qerr[s] = str(x.get('err'))[:60]
        if x.get('url'): qurl.add(s)
    try: ready = set(win._yt_ready_sids(include_restored=False) or ())
    except Exception: ready = set()
    endt = {}; stt = {}
    for i in range(0, len(sids), 400):
        ch = sids[i:i + 400]
        try:
            for sid, ep, ea in win._web_db(f"SELECT s.id,{win._WEB_E},s.ended_at FROM sessions s WHERE s.id IN ({','.join('?' * len(ch))})", tuple(ch)) or []:
                if ep: stt[int(sid)] = float(ep)
                try:
                    if ea: endt[int(sid)] = G(win)['datetime'].fromisoformat(str(ea)).timestamp()
                except Exception: pass
        except Exception: pass
    be_d = max(1, int(win.cfg('ret.be_days') or 14)); yk_d = max(0, int(win.cfg('ret.yt_keep_days') or 7)); EFF = win._ret_days_eff() or {}
    try: blk = {int(v.get('sid') or 0) for v in ((win._yt_blk() or {}).get('v') or {}).values()} - {0}
    except Exception: blk = set()
    try: GN = dict(win.RV_GN)
    except Exception: GN = {}
    names = getattr(win, 'streamer_names', None) or {}
    try: DN = win._jh_load('done', {}) or {}
    except Exception: DN = {}
    rows = []; S = {}; M = {}; D = {}; tot = [0, 0]
    for s in sids:
        b, n, dr = _size(vi, SZ, s)
        if b <= 0: continue
        u = str(U.get(s, '') or ''); r = R.get(u); lv = (notes.get(str(s)) or {}).get('lv')
        try: lv = int(lv) if lv is not None else None
        except Exception: lv = None
        st = qst.get(s, set()); e = endt.get(s) or stt.get(s); age = (now - e) / 86400 if e else None
        yt = 'ok' if s in ready else 'q' if st & {'wait', 'up', 'proc'} else 'bad' if st else 'no'
        g = r[0] if r else ''; left = None; ex = ''
        if s in busy: k = 'live'
        elif fav.get(s): k = 'fav'
        elif s in ready and not (r and r[1] and r[2]): k = 'ytdue'                    # V1.5.72 傳好的：+1／+2、沒有等級的也一樣刪
        elif lv is not None and lv >= 1: k = 'lv2' if lv >= 2 else 'lv1'
        elif not r: k = 'nograde'
        elif r[1]:                                                              # 這個等級要傳 YouTube
            if s in ready:
                if not r[2]: k = 'ytdue'
                else:
                    dd = float(EFF.get(g) if EFF.get(g) is not None else yk_d); left = dd - (now - rdy_t.get(s, now)) / 86400
                    k = 'ytdue' if left <= 0 else 'ytkeep'
            elif 'up' in st: k = 'ytup'
            elif 'proc' in st: k = 'ytproc'
            elif 'wait' in st: k = 'ytwait'
            elif st: k = 'ytbad'; ex = qerr.get(s, '')
            else: k = 'ytnone'
        else:
            dd = EFF.get(g)
            if g == 'F': k = 'fgrade'
            elif dd is None: k = 'forever'
            elif s not in endt: k = 'noend'
            else:
                left = e_left(win, s, endt[s], dd, now, DN) if g == 'E' else max(1.0, float(dd)) - (now - endt[s]) / 86400
                k = 'bewait' if left > 0 else ('ytwait' if st & {'wait', 'up', 'proc'} else 'bedue')
        if s in blk: ex = '版權被擋（原檔故意留著）'
        mo = time.strftime('%Y-%m', time.localtime(e)) if e else '不知道'
        x = S.setdefault(k, [0, 0]); x[0] += 1; x[1] += b
        x = M.setdefault(mo, [0, 0]); x[0] += 1; x[1] += b
        for d_ in dr or ['?']:
            x = D.setdefault(d_, [0, 0]); x[0] += 1; x[1] += b // max(1, len(dr))
        tot[0] += 1; tot[1] += b
        rows.append({'sid': s, 'u': u, 'nick': str(names.get(u) or u or '（主播已刪）'), 'g': g, 'gn': str(GN.get(g) or g or '—'), 't': round(e) if e else 0, 'age': round(age, 1) if age is not None else None,
                     'b': b, 'n': n, 'dr': dr, 'yt': yt, 'url': s in qurl, 'lv': lv, 'k': k, 'left': round(left, 1) if left is not None else None, 'ex': ex, 'mo': mo})
    rows.sort(key=lambda r_: (r_['t'] or 9e18, r_['sid']))                       # 最舊的在最前面；沒有日期的排最後
    old7 = [r_ for r_ in rows if r_['yt'] == 'ok' and (r_['age'] or 0) >= 7]
    hold = {'n': 0, 'b': 0, 'blk_n': 0, 'blk_b': 0}
    try:
        with G(win)['_YTH_LOCK']: HL = list(win._yt_hold_load()['items'])
        for x in HL:
            z = int(x.get('size') or 0); hold['n'] += 1; hold['b'] += z
            if int(x.get('sid') or 0) in blk: hold['blk_n'] += 1; hold['blk_b'] += z
    except Exception: pass
    other = []                                                                  # 沒對上場次的 MP4：讀「系統檔案清單」上次掃描的結果（這裡不重新掃整顆硬碟）
    try:
        for f in sorted((Path(G(win)['PACKAGE_ROOT']) / '_DB_SSD').glob('sysfiles_*.json')):
            try: j = json.loads(f.read_text(encoding='utf-8'))
            except Exception: continue
            mx = j.get('mx') or {}
            if not mx: continue
            other.append({'d': str(j.get('d') or f.stem.replace('sysfiles_', '')), 't': float(j.get('t') or 0), 'mx': {k_: {'n': int((v or {}).get('n') or 0), 'b': int((v or {}).get('b') or 0)} for k_, v in mx.items() if isinstance(v, dict)}})
    except Exception: pass
    return {'ok': True, 't': now, 'n': tot[0], 'b': tot[1], 'rows': rows[:limit], 'more': max(0, len(rows) - limit),
            'kinds': {k: {'name': v[0], 'auto': v[1], 'n': S.get(k, [0, 0])[0], 'b': S.get(k, [0, 0])[1]} for k, v in KINDS.items() if k in S},
            'months': [{'m': k, 'n': v[0], 'b': v[1]} for k, v in sorted(M.items())], 'drives': [{'d': k, 'n': v[0], 'b': v[1]} for k, v in sorted(D.items())],
            'old7': {'n': len(old7), 'b': sum(r_['b'] for r_ in old7)}, 'hold': hold, 'other': other, 'yt': _yt_safe(win) if limit > 1 else None,
            'rule': {'be_d': be_d, 'yk_d': yk_d, 'on': bool(win.cfg('ret.on')), 'auto': bool(win.cfg('yt.hold_auto'))}}


def _yt_safe(win):
    try: r = ytsum(win); r['names'] = [list(x) for x in YT_NAMES]; return r
    except Exception as ex: return {'ok': False, 'error': f'{type(ex).__name__}: {ex}'[:120]}


def line(win):
    """LOG 用的一行（只有數字，沒有名字、檔名）."""
    try: r = scan(win, limit=1)
    except Exception as ex: return f'🧾 還在硬碟的原檔：算不出來（{type(ex).__name__}）'
    gb = lambda b: f'{b / 1e9:.0f} GB'; K = r['kinds']
    stay = [(v['n'], v['b'], v['name'].split('：')[0]) for k, v in K.items() if not v['auto']]
    s = f"🧾 還在硬碟的原檔：{r['n']} 場 {gb(r['b'])}；YouTube 已經有、下播超過 7 天還在的 {r['old7']['n']} 場（{gb(r['old7']['b'])}）"
    if stay: s += '；不會自己刪的：' + '、'.join(f'{nm} {n} 場（{gb(b)}）' for n, b, nm in sorted(stay, key=lambda t: -t[1])[:6])
    old = [m for m in r['months'] if m['m'] != '不知道' and m['m'] < time.strftime('%Y-%m', time.localtime(r['t'] - 40 * 86400))]
    if old: s += '；一個多月以前的：' + '、'.join(f"{m['m'][5:]} 月 {m['n']} 場（{gb(m['b'])}）" for m in old[-4:])
    return s


# ---------- YouTube 對帳（使用者 12/25：「後台看到的是已經完成上傳 4160 部，剛剛說還剩一千多，我不太敢相信」） ----------
def chan_total(win, force=False):
    """頻道上實際有幾部（含不公開的）：問一次「上傳清單」的總數（1 個配額單位），6 小時問一次；問不到回 None."""
    c = win.__dict__.get('_yt_chant')
    if c and not force and time.time() - c[0] < (6 * 3600 if c[1] is not None else 600): return c[1]   # 問不到的話 10 分鐘後再問
    n = None
    try:
        tok = win._yt_json('yt_token.json', {}) or {}; cid = str(tok.get('channel_id') or ''); acc = win._yt_access(); _, Ap = win._yt_urls()
        if acc and cid.startswith('UC'):
            code, _h, b = win._yt_http('GET', Ap + f'/youtube/v3/playlistItems?part=id&maxResults=1&playlistId=UU{cid[2:]}', headers={'Authorization': 'Bearer ' + acc})
            if code == 200: n = int(((json.loads(b.decode('utf-8')).get('pageInfo') or {}).get('totalResults')) or 0)
    except Exception: n = None
    win.__dict__['_yt_chant'] = (time.time(), n); return n


def ytsum(win, ask=True):
    """YouTube 上的影片，這邊每一類各有幾部／幾場（只有數字）：
    部＝YouTube 上的一支影片；場＝一場直播（一場可能切成好幾部）。「還沒給 AI 看」的才是幫手在排的那個數字."""
    V = 0; P = 0; S = {}; ST = {}
    for x in (win._yt_q() or {}).get('items') or []:
        st = str(x.get('state') or ''); ST[st] = ST.get(st, 0) + 1
        if not x.get('url'): continue
        if x.get('pfx'): P += 1; continue                                       # 手機錄特效的短片：不是場次
        try: sid = int(x['sid'])
        except Exception: continue
        V += 1; S[sid] = S.get(sid, 0) + 1
    sids = sorted(S); U = {}
    for i in range(0, len(sids), 400):
        ch = sids[i:i + 400]
        try:
            for sid, u in win._web_db(f"SELECT id,username FROM sessions WHERE id IN ({','.join('?' * len(ch))})", tuple(ch)) or []: U[int(sid)] = str(u or '')
        except Exception: pass
    try: VB = win._vb_index() or {}
    except Exception: VB = {}
    try: nohlp = set(win._jh_S().get('nohlp', set()))
    except Exception: nohlp = set()
    try: NA = set(win._noai() | win._jh_pz())
    except Exception: NA = set()
    try: SG = set(win._jh_sgu() or ())
    except Exception: SG = set()
    try: O = win._others() or {}
    except Exception: O = {}
    try: oai = win._jh_cfg().get('others_ai', True) is not False
    except Exception: oai = True
    R = {k: [0, 0] for k in ('done', 'local', 'todo', 'oth', 'noai', 'sing', 'skip', 'lost')}     # [場, 部]
    def add(k, sid): R[k][0] += 1; R[k][1] += S[sid]
    for sid in sids:
        try:
            if win._jh_ai_p(sid).exists(): add('done', sid); continue
        except Exception: pass
        fs = [str(p) for p in (VB.get(sid) or VB.get(str(sid)) or []) if str(p).lower().endswith('.mp4')]
        if fs and all(os.path.exists(f) for f in fs): add('local', sid); continue
        u = U.get(sid, ''); ou = '' if u else str((O.get(str(sid)) or {}).get('u') or '')
        if str(sid) in nohlp: add('skip', sid)
        elif not u and not (ou and oai): add('lost', sid)
        elif (u or ou) in NA: add('noai', sid)
        elif (u or ou) in SG: add('sing', sid)
        elif u: add('todo', sid)
        else: add('oth', sid)
    return {'ok': True, 't': time.time(), 'v': V, 's': len(sids), 'pfx': P, 'chan': chan_total(win) if ask else None, 'r': {k: {'s': v[0], 'v': v[1]} for k, v in R.items()},
            'q': {k: ST.get(k, 0) for k in ('wait', 'up', 'proc') if ST.get(k)}, 'others': len(O)}


YT_NAMES = (('done', 'AI 看過了'), ('todo', '還沒給 AI 看（幫手在排的）'), ('oth', '主播已經刪掉、放在 Others，還沒看'), ('local', '原檔還在這台（走本地那條線）'),
            ('sing', '勾唱歌的主播（找跳舞那條線不看）'), ('noai', '主播設成不用 AI，或封存中'), ('skip', '這場設成不給幫手看'), ('lost', '找不到是哪位主播（也不在 Others）'))


def ytline(win):
    """LOG 用的一行（只有數字）."""
    try: r = ytsum(win)
    except Exception as ex: return f'▶ YouTube 對帳：算不出來（{type(ex).__name__}）'
    s = f"▶ YouTube 對帳：這邊有紀錄的 {r['v']} 部＝{r['s']} 場" + (f"（另有手機錄特效 {r['pfx']} 部）" if r['pfx'] else '')
    if r['chan'] is not None: s += f"；頻道上實際 {r['chan']} 部" + (f"，其中 {r['chan'] - r['v'] - r['pfx']} 部這邊沒有紀錄" if r['chan'] - r['v'] - r['pfx'] > 0 else '')
    s += '；' + '、'.join(f"{nm} {r['r'][k]['s']} 場（{r['r'][k]['v']} 部）" for k, nm in YT_NAMES if r['r'][k]['s'])
    if r['q']: s += f"；還在排隊／上傳／處理的 {sum(r['q'].values())} 部"
    return s
