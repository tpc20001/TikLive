"""📄 幫手的紀錄（V1.6.31）：1060 匯出／上傳 LOG 的時候，跟 3060、4080 各要一份文字，放進同一包（3060.txt、4080.txt）.

以前 LOG 只有 1060 的：3060 上卡住、失敗只能用猜的（12/27：看動作停在 91%、加速版沒用到、聽唱歌連續失敗）.
只讀；一台最多約 600 KB。金鑰、密碼、權杖、一長串亂數一律拿掉才送出來.
"""
import json, os, re, shutil, sys, threading, time
from pathlib import Path


def G(win): return sys.modules[type(win).__module__].__dict__


def clean(s):
    """金鑰、權杖、密碼、一長串亂數 → 「…」."""
    s = re.sub(r'(?i)\b((?:token|pin|x-pw|pw|passwd|password|key|key4|secret|sig|sessionid\w*|cookie|code|state)["\']?\s*[=:]\s*["\']?)[^&\s"\',}\]]{4,}', r'\1…', str(s))
    s = re.sub(r'(#v=|[?&]v=)[\w\-]{12,}', r'\1…', s)
    return re.sub(r'github_pat_\w+|gh[pousr]_\w{16,}|AIza[\w\-]{20,}|ya29\.[\w\-.]+|1//[\w\-]{20,}|GOCSPX-[\w\-]+|\b[0-9a-fA-F]{32,}\b|\b[A-Za-z0-9_\-]{48,}\b', '…', s)


def tail(p, kb):
    try:
        with open(p, 'rb') as f: f.seek(0, 2); n = f.tell(); f.seek(max(0, n - kb * 1024)); b = f.read()
        s = b.decode('utf-8', 'replace'); return s if n <= kb * 1024 else s.split('\n', 1)[-1]
    except OSError: return ''


def _since(s, t0):
    """「[年-月-日 時:分:秒]」開頭的紀錄 → 只留 t0 以後的（沒有時間的行跟著前一行）."""
    k = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(t0)); o = []; on = True
    for ln in s.splitlines():
        m = re.match(r'\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\]', ln)
        if m: on = m.group(1) >= k
        if on: o.append(ln)
    return '\n'.join(o)


def now_(win):
    """這一刻：版本、硬碟、在做什麼、調度給多少、AI 和唱歌工人的狀態（一項讀不到就跳過那一項）."""
    GG = G(win); SM = GG['_side_module']; L = [f"版本 V{GG.get('APP_VERSION')}｜{time.strftime('%Y-%m-%d %H:%M:%S')}｜開了 {(time.time() - float(getattr(win, '_t_started', time.time()) or time.time())) / 3600:.1f} 小時"]
    def put(nm, f):
        try: v = f()
        except Exception as e: v = f'讀不到（{type(e).__name__}）'
        if v: L.append(f'{nm}：{v}')
    def disks():
        o = []
        for c in 'CDEFGHIJKLMNOPQRSTUVWXYZ' if os.name == 'nt' else '':
            try: d = shutil.disk_usage(c + ':\\'); o.append(f'{c} 剩 {d.free / 1e9:.0f}／{d.total / 1e9:.0f} GB')
            except OSError: pass
        return '、'.join(o)
    put('硬碟', disks); put('用量', lambda: json.dumps(win._hlp_usage() or {}, ensure_ascii=False)); D = win.__dict__
    def jobs():
        o = []
        for x in list((D.get('_hlp_j') or {}).values()):
            if x.get('st') not in ('run', 'wait'): continue
            o.append(f"{x.get('kind') or 'stt'}／{x.get('st')} {x.get('pct', 0)}%（看動作 {x.get('mp', '—')}、AI {x.get('ai_p', '—')}）{x.get('step') or ''}｜{x.get('ai_s') or ''}｜排了 {(float(x.get('t1') or time.time()) - float(x.get('t') or time.time())) / 60:.0f} 分、做了 {(time.time() - float(x.get('t1') or time.time())) / 60:.0f} 分、片長 {float(x.get('dur') or 0) / 60:.0f} 分")
        return ''.join('\n  ' + z for z in o) or '沒有'
    put('手上的工作', jobs)
    def disp():
        S = SM('sched'); r = S.resp(win) or {}; return f"{'開著' if r.get('enabled') else '沒開或沒連上'}、留 {r.get('reserve_now')}%、CPU {r.get('cpu_share')}%、整台停 {bool(S.paused(win))}；" + '、'.join(f"{k} {'做' if a.get('go') else '停'} {a.get('share')}%{'（' + str(a.get('why')) + '）' if a.get('why') else ''}" for k, a in (r.get('actions') or {}).items())
    put('效能調度', disp)
    def procs():
        C = {}
        for _p, n in SM('sched').ptab(win).values():
            if n.startswith(('tlm_', 'ffmpeg', 'whisper', 'yt-dlp', 'sortcut', 'videosift', 'fusionstitch', 'comfy', 'python')): C[n] = C.get(n, 0) + 1
        return '、'.join(f'{k}×{v}' for k, v in sorted(C.items()))
    put('開著的程式', procs)
    put('顯示卡', lambda: win._hlp_nm() + '；' + G(win)['_side_module']('gpus').text(win))
    put('AI 元件', lambda: f"{'有' if win._ai_exe() else '沒有'} V{(win._ai_pub() or {}).get('ver')}；加速版 {'可以用' if win._ai_fast_exe() else '不能用'}、連續失敗 {int(D.get('_ai_fast_bad') or 0)} 次 {D.get('_ai_fast_why') or ''}")
    put('統一大小比快慢', lambda: SM('gpubench').text(win) + ''.join('\n  ' + SM('gpubench').line(e) for e in SM('gpubench').load(win)['R'])); put('幫 1060 轉檔', lambda: {'gpu': '用顯示卡壓', 'alt': '用顯示卡壓（舊版 FFmpeg）', 'cpu': '只能用 CPU 壓'}.get((SM('hconv')._st(GG).get('enc') or (0, ''))[1], '還沒檢查'))
    put('唱歌工人', lambda: json.dumps(SM('singlab').a_state(win), ensure_ascii=False)); put('搜尋資料', lambda: f"{sum(1 for _ in (Path(GG['PACKAGE_ROOT']) / '_DB_SSD' / 'vec').glob('*.bin'))} 場")
    return '\n'.join(L)


def winev(win, wait=20):
    """V1.6.33 Windows 事件檢視器：這台最近 30 天的顯示卡驅動重設、程式當掉、硬碟錯誤（3060 上 AI 當掉是不是顯示卡驅動被重設，看這裡就知道）.
    PowerShell 要跑好幾秒：背景去問，1 小時內問過就用那一份；等超過 wait 秒 → 這次先不附，下一包 LOG 就有."""
    if os.name != 'nt': return ''
    C = win.__dict__.setdefault('_hlog_ev', {}); now = time.time()
    if now - float(C.get('t') or 0) > 3600 and not C.get('on'):
        C['on'] = 1
        def go():
            try: a, b = win._winev_collect(now - 86400, now); C['s'] = a + '\n\n' + '\n'.join(z for z in str(b).split('\n') if re.search(r'nvlddmkm|Display|Dxgkrnl|WHEA|Kernel-Power|Application Error|Application Hang|disk|^=====', z))[:40000]; C['t'] = time.time()
            except Exception as e: C['s'] = f'讀不到（{type(e).__name__}）'; C['t'] = time.time()
            finally: C['on'] = 0
        threading.Thread(target=go, name='TikLiveWinEv', daemon=True).start()
    while C.get('on') and time.time() - now < wait: time.sleep(0.5)
    return C.get('s') or '還在問 Windows，下一包 LOG 會有'


def collect(win, hours=24):
    """幫手這台：最近幾小時的紀錄，一份文字."""
    if not win._hlp_role(): return {'ok': False, 'message': '這台不是幫手版'}
    GG = G(win); R = Path(GG['PACKAGE_ROOT']); D = Path(GG['LOG_DIR']); h = max(1.0, min(168.0, float(hours or 24))); t0 = time.time() - h * 3600; o = ['== 現在 ==\n' + now_(win)]
    o.append('== 紀錄（update_log）==\n' + _since(tail(D / 'update_log.txt', 280), t0))
    J = []
    for ln in tail(R / '_DB_SSD' / 'helper_log.jsonl', 400).splitlines():
        try: e = json.loads(ln)
        except Exception: continue
        if float(e.get('t') or 0) >= t0: J.append(f"{time.strftime('%m-%d %H:%M', time.localtime(float(e['t'])))} {e.get('k')} {e.get('st')}｜片長 {e.get('min')} 分、排 {round(float(e.get('wait') or 0) / 60, 1)}、做 {round(float(e.get('secs') or 0) / 60, 1)} 分｜{e.get('label') or ''}{'｜✖ ' + str(e.get('msg')) if e.get('st') != 'done' and e.get('msg') else ''}")
    o.append('== 做完的工作 ==\n' + '\n'.join(J[-1500:]))
    try: dt = str(json.loads((GG['_side_module']('singlab').a_dir(win) / 'agent.json').read_text(encoding='utf-8')).get('data') or '')
    except Exception: dt = ''
    if dt: o.append('== 唱歌、實驗室的工人（agent.log）==\n' + tail(os.path.join(dt, 'agent.log'), 80))
    ev = winev(win)
    if ev: o.append('== Windows 事件（顯示卡驅動、程式當掉、硬碟）==\n' + ev)
    for n in ('ui_error_log.txt', 'web_error_log.txt'):
        s = _since(tail(D / n, 200), t0)[-40 * 1024:]                           # V1.6.33 只附這段時間的（以前連一個禮拜前的也附，新的反而看不到）
        if s: o.append(f'== 錯誤（{n}）==\n' + s)
    return {'ok': True, 'txt': clean('\n\n'.join(o))[-620000:]}


def grab(win, hours=24):
    """1060：跟每一台幫手要一份 → {檔名: 文字}. 沒開、沒回就寫原因，不會卡住匯出."""
    if win._hlp_role(): return {}
    H = G(win)['_side_module']('hlp2'); L = []; o = {}
    if win._hlp_base(): L.append(('3060', win))
    try:
        if H.on(win): L.append((H.nm(win), H.P(win)))
    except Exception: pass
    for n, h in L:
        try: r = h._hlp_http('helper/logtail', data={'h': round(float(hours), 1)}, timeout=40); t = str(r.get('txt') or '') if r.get('ok') else '拿不到：' + str(r.get('message') or r.get('error') or '那台還沒更新')
        except Exception as e: t = '拿不到：' + str(h._hlp_err_text(e))
        o[re.sub(r'[^0-9A-Za-z_\-]', '', str(n)) + '.txt'] = t
    return o


def like_check(R):
    """一場的按讚對帳. R＝[(時間, 這次幾下, 房間總數, 有沒有編號)]，照時間排好 → 一行字（只有數字）.
    看總數每次多了幾下、名單上只有幾下：差的就是 TikTok 沒送的；同時看是不是每次都卡在同一個數字、中間有沒有斷很久."""
    R = [r for r in R if r[2]]
    if len(R) < 20: return ''
    n = len(R); sm = sum(max(1, int(r[1] or 0)) for r in R); r0, r1 = int(R[0][2]), max(int(r[2]) for r in R); got = r1 - r0 + max(1, int(R[0][1] or 0)); C = {}; miss = 0; mt = r0; gp = 0.0; gm = 0; big = 0
    for i, r in enumerate(R):
        c = int(r[1] or 0); b = '0' if c <= 0 else '1' if c == 1 else '2~14' if c < 15 else '15' if c == 15 else '16+'; C[b] = C.get(b, 0) + 1
        if not i: continue
        d = int(r[2]) - mt; x = max(0, d - max(1, c)); miss += x; mt = max(mt, int(r[2])); g = float(r[0]) - float(R[i - 1][0]); big += d > 0 and x > 0
        if g > gp: gp = g
        if g > 60: gm += x                                                       # 斷線、沒收到東西的那段少的，跟 TikTok 平常就不送的分開算
    return f"{(R[-1][0] - R[0][0]) / 3600:.1f} 小時、{n:,} 次通知、名單 {sm:,}、總數多了 {got:,} → 名單占 {100 * sm / max(1, got):.0f}%；沒說是誰的 {miss:,}（其中 {gm:,} 是 60 秒以上沒收到通知的那幾段，最長 {gp:.0f} 秒）；{100 * big / n:.0f}% 的通知中間有漏；每次幾下：" + '、'.join(f'{k}＝{C[k]:,}' for k in ('0', '1', '2~14', '15', '16+') if k in C) + (f"；沒有編號的 {sum(not r[3] for r in R):,}" if any(not r[3] for r in R) else '')


def like_stat(R):
    """一場的按讚算成數字（V1.6.62 抽查用）. R＝[(時間, 這次幾下, 房間總數, 有沒有名字)]，照時間. 不夠 → None.
    倍數＝總數多了幾下 ÷ 收到的. 再分十分鐘一格（這一格總數一分鐘幾下、收到幾成），看是不是越熱鬧漏越多."""
    R = [r for r in R if r[2]]
    if len(R) < 40: return None
    mt = int(R[0][2]); c0 = max(1, int(R[0][1] or 0)); sm = nn = c0; got = c0; nn = 0 if R[0][3] else c0; gm = 0; big = 0; B = {}; nm = 0; D = {}; dn = 0
    for a, r in zip(R, R[1:]):
        c = max(1, int(r[1] or 0)); T = int(r[2]); x = max(0, T - mt); dn += T < mt; mt = max(mt, T); g = float(r[0]) - float(a[0]); sm += c; got += x; nn += 0 if r[3] else c; gm += x - c if g > 60 and x > c else 0; big += x > c; D[c] = D.get(c, 0) + 1
        if g <= 60: b = B.setdefault(int(float(r[0]) // 600), [0, 0, 0]); b[0] += x; b[1] += c; b[2] += 1
    h = (float(R[-1][0]) - float(R[0][0])) / 3600
    if h < .4 or got < 300: return None
    return {'h': h, 'n': len(R), 'sum': sm, 'got': got, 'x': got / sm, 'gap': gm / got, 'nn': nn, 'big': big / len(R), 'back': dn, 'top': sorted(D.items(), key=lambda z: -z[1])[:4], 'B': [b for b in B.values() if b[0] >= 30], 'lpm': got / h / 60, 'npm': len(R) / h / 60}


def likes_txt(win):
    """V1.6.62 按讚抽查：每位主播最多抽 3 場、一共 45 場，比「收到的」和「總數」差幾倍（只讀、只有數字；主播寫成 A1、A2…，不寫名字）.
    使用者 12/30：「用抽查的方式…差了幾倍，是不是大家都差不多…如果每一場都不一樣，要從中得知是什麼問題」. V1.6.60 那份一直是空的：最新的 60 場都是手機錄屏、舊 YouTube 匯入的（編號 900 萬以上），沒有按讚."""
    if win._hlp_role(): return ''
    L = win._web_db("SELECT id,username,COALESCE(peak_viewers,0) FROM sessions WHERE ended_at IS NOT NULL AND id<9000000 ORDER BY id DESC LIMIT 700", ()); U = {}; Z = []; look = 0; t0 = time.time()
    for sid, u, pk in L:
        k = U.setdefault(str(u or '').lower(), [f'A{len(U) + 1}', 0])
        if len(Z) >= 45 or look >= 220 or time.time() - t0 > 60: break
        if k[1] >= 3: continue
        n = win._web_db('SELECT COUNT(*) FROM likes WHERE session_id=?', (sid,)); look += 1
        if not n or n[0][0] < 40: continue
        z = like_stat(win._web_db("SELECT ts,count,room_total,COALESCE(username,'')<>'' OR COALESCE(nickname,'')<>'' FROM likes WHERE session_id=? ORDER BY ts,id LIMIT 60000", (sid,))); time.sleep(.08)
        if z: k[1] += 1; Z.append(dict(z, sid=sid, u=k[0], pk=int(pk or 0)))
    H = f'❤ 按讚抽查（總數是 TikTok 給的；收到＝TikTok 有說是誰按的）：看了 {len(L)} 場、打開 {look} 場、能算的 {len(Z)} 場\n'
    if not Z: return H + '沒有可以對的場次\n'
    X = sorted(z['x'] for z in Z); q = lambda p: X[min(len(X) - 1, int(p * len(X)))]; S = lambda k: sum(z[k] for z in Z); o = [H, f"倍數（總數÷收到）：中間 {q(.5):.2f}，一成在 {q(.1):.2f} 以下、一成在 {q(.9):.2f} 以上，最小 {X[0]:.2f}、最大 {X[-1]:.2f}；全部加起來 {S('got') / S('sum'):.2f}", f"沒有名字的占收到的 {100 * S('nn') / S('sum'):.2f}%；超過 60 秒沒收到通知的那幾段占總數 {100 * sum(z['gap'] * z['got'] for z in Z) / S('got'):.1f}%；總數倒退 {S('back')} 次"]
    P = {}
    for z in Z: P.setdefault(z['u'], []).append(z['x'])
    M = [v for v in P.values() if len(v) > 1]
    if M: o.append(f"同一位主播自己的幾場，最大÷最小：平均 {sum(max(v) / min(v) for v in M) / len(M):.2f} 倍（{len(M)} 位）；全部的場次最大÷最小 {X[-1] / X[0]:.2f} 倍")
    for nm, E, f in (('總數一分鐘幾下', (20, 60, 150, 400, 1000, 1e9), lambda b: b[0] / 10), ('一分鐘收到幾則通知', (5, 10, 20, 40, 80, 1e9), lambda b: b[2] / 10)):
        G = {}
        for z in Z:
            for b in z['B']: g = G.setdefault(next(i for i, e in enumerate(E) if f(b) < e), [0, 0, 0]); g[0] += b[0]; g[1] += b[1]; g[2] += 1
        o.append(f'十分鐘一格，照「{nm}」分：' + '；'.join(f"{'不到 ' + str(E[i]) if E[i] < 1e9 else str(E[i - 1]) + ' 以上'}＝{G[i][0] / max(1, G[i][1]):.2f} 倍（{G[i][2]} 格）" for i in sorted(G)))
    DU = max([int(getattr(type(e.db), 'lk_dup', 0)) for e in list((getattr(win, 'engines', None) or {}).values()) if getattr(e, 'db', None)] or [0]); o.append(f'同一則收到兩次、沒算進去的：{DU:,} 則（從更新到 V1.6.62 開始算）'); o.append('')
    for z in Z: o.append(f"{z['u']} #{z['sid']}：{z['h']:.1f} 小時、最多 {z['pk']:,} 人、收到 {z['sum']:,}、總數 {z['got']:,} → {z['x']:.2f} 倍；一分鐘 {z['lpm']:.0f} 下、{z['npm']:.0f} 則通知；{100 * z['big']:.0f}% 的通知中間有漏；斷線占 {100 * z['gap']:.0f}%；沒名字 {z['nn']:,}；一則幾下：" + '、'.join(f'{k}×{v:,}' for k, v in z['top']))
    return '\n'.join(o) + '\n'
