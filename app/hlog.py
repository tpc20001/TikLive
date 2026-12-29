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


def likes_txt(win):
    """V1.6.60 使用者 12/29：總數 21.6 萬、名單加起來不到 6 萬. 1060 出 LOG 時，拿最近兩天結束的 12 場對一次帳（只讀、只有數字）."""
    if win._hlp_role(): return ''
    L = win._web_db("SELECT id,(julianday(ended_at)-julianday(started_at))*24 FROM sessions WHERE ended_at IS NOT NULL ORDER BY id DESC LIMIT 60", ()); o = []
    for sid, h in L:
        if len(o) >= 12: break
        if not h or h < 0.5: continue
        t = like_check(win._web_db("SELECT ts,count,room_total,event_id<>'' FROM likes WHERE session_id=? ORDER BY ts,id LIMIT 200000", (sid,)))
        if t: o.append(f'#{sid}：{t}')
        time.sleep(.05)
    return '❤ 按讚對帳（總數是 TikTok 給的；名單是 TikTok 有說是誰按的）\n' + '\n'.join(o or ['沒有可以對的場次']) + '\n'
