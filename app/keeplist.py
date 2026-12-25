"""🧾 還留在硬碟的原檔：每一場「為什麼還沒刪」（V1.5.64，使用者 12/25）.

使用者：「已經上傳到 YouTube 了、但是檔案還存在的，日期超過七天、還在硬碟裡面的，都列出來；因為加一加二卡著的、被我設等級而鎖住的也列出來。
我發現這顆硬碟裡面還有十月跟十一月的檔案。」

只列、不刪、不改任何設定。判斷的順序照「原檔保留期限」（app.py 的 _ret_tick）一條一條對，所以這裡寫的原因就是它真的沒刪的原因。
在背景執行緒跑（會問資料庫、看檔案大小），不要在畫面執行緒叫。
"""
import json, os, sys, time
from pathlib import Path

VID = ('.mp4', '.flv', '.ts', '.mkv', '.mov')
# 代號：(畫面上的名字, 這一類會不會自己消失)
KINDS = {
    'live': ('直播／錄影中', True),
    'fav': ('⭐ 收藏的場次：不會自動刪', False),
    'lv2': ('標了 +2 保存：不會自動刪', False),
    'lv1': ('標了 +1 待剪輯：不會自動刪', False),
    'nograde': ('這位主播沒有等級（或主播已經刪掉）：沒有規則可以照，不會自動刪', False),
    'ytkeep': ('等級設成「傳好 YouTube 還留原檔」：天數還沒到', True),
    'ytdue': ('YouTube 傳好了：下一輪就會移到隔離區', True),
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
                left = max(1.0, float(dd)) - (now - endt[s]) / 86400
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
            'old7': {'n': len(old7), 'b': sum(r_['b'] for r_ in old7)}, 'hold': hold, 'other': other,
            'rule': {'be_d': be_d, 'yk_d': yk_d, 'on': bool(win.cfg('ret.on')), 'auto': bool(win.cfg('yt.hold_auto'))}}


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
