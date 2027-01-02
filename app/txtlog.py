"""📄 文字紀錄提取（使用者 01/02 23:07）：長按主播 → 選幾號到幾號 → 一包 ZIP，每一場兩個檔：主播講話的字幕（.srt）、觀眾留言（.txt）.

「突發狀況要去查 SRT 或觀眾留言」. 只讀資料庫和字幕檔；在背景做、寫到暫存檔再送，不佔記憶體. 裡面是觀眾講的話：只在使用者自己按下載時才產生，一天後刪掉，不進 LOG.
"""
import json, re, sys, threading, time, zipfile
from datetime import datetime
from pathlib import Path

MAXN = 400                                                                      # 一包最多幾場


def G(win): return sys.modules[type(win).__module__].__dict__
def _hms(s): s = max(0, int(s or 0)); return f'{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}'


def _rows(win, u):
    """這位的每一場 [(場次, 開播時間, 下播時間)]，新的在前面. 手機錄屏、舊影片也算（有字幕的話）."""
    out = []
    for sid, lse, sa, ea in win._web_db('SELECT id,live_start_epoch,started_at,ended_at FROM sessions WHERE username=? COLLATE NOCASE', (str(u),)) or []:
        try: t = float(lse) if lse else datetime.fromisoformat(str(sa)).timestamp()
        except Exception: continue
        try: e = datetime.fromisoformat(str(ea)).timestamp() if ea else 0
        except Exception: e = 0
        out.append((int(sid), t, e))
    return sorted(out, key=lambda x: -x[1])


def _day(t): return datetime.fromtimestamp(t).strftime('%Y-%m-%d')
def _ok(d): return bool(re.fullmatch(r'\d{4}-\d\d-\d\d', str(d or '')))


def pick(win, u, a, b):
    if not (_ok(a) and _ok(b)): return []
    a, b = min(a, b), max(a, b); return [x for x in _rows(win, u) if a <= _day(x[1]) <= b][:MAXN]


def info(win, u):
    """日曆用：每一場在哪一天、多長、有沒有字幕、幾則留言；還有幾場在等轉."""
    g = G(win); R = _rows(win, u); H = g['_stt_sub_sids'](); N = {}; ids = [x[0] for x in R]
    for i in range(0, len(ids), 400):
        c = ids[i:i + 400]
        for s, n in win._web_db(f"SELECT session_id,COUNT(*) FROM comments WHERE session_id IN ({','.join('?' * len(c))}) GROUP BY session_id", tuple(c)) or []: N[int(s)] = int(n)
    try: Q = {int(x['sid']) for x in win._stt_queued()} | {int(x) for x in win._stt_busy()}
    except Exception: Q = set()
    return {'ok': True, 'u': u, 'name': (getattr(win, 'streamer_names', None) or {}).get(u, u), 'L': [[s, _day(t), datetime.fromtimestamp(t).strftime('%H:%M'), int(max(0, e - t)) if e else 0, int(s in H), N.get(s, 0), int(s in Q), int(not e)] for s, t, e in R]}


def stt(win, u, a, b):
    """這幾天還沒有字幕的場次 → 排進去，幫手先做這幾場（不在 1060 全速跑）."""
    g = G(win); H = g['_stt_sub_sids'](); L = [s for s, t, e in pick(win, u, a, b) if e and s not in H]
    if not L: return {'ok': True, 'n': 0, 'message': '這幾天的都有字幕了'}
    ok = []; no = 0
    for s in L[:60]:
        try: win._stt_sources(s); ok.append(s)
        except Exception: no += 1
    if ok:
        win._stt_add(ok, manual=False); S = set(ok); st = g['_stt_state']()
        with st['lock']:
            for j in st.get('bq2') or []:
                if int(j['sid']) in S: j['vip'] = 1
    return {'ok': bool(ok), 'n': len(ok), 'message': (f'排了 {len(ok)} 場，先做這幾場' if ok else '') + (f"{'；' if ok else ''}{no} 場找不到錄音，轉不了" if no else '')}


def make(win, u, a, b):
    """做成一包 ZIP → 檔案位置. 每一場兩個檔."""
    g = G(win); L = pick(win, u, a, b)
    if not L: raise RuntimeError('這幾天沒有場次')
    D = Path(g['PACKAGE_ROOT']) / '_DB_SSD' / 'txtlog'; D.mkdir(parents=True, exist_ok=True)
    for f in D.glob('*'):
        try:
            if time.time() - f.stat().st_mtime > 86400: f.unlink()
        except OSError: pass
    a, b = min(a, b), max(a, b); nm = (getattr(win, 'streamer_names', None) or {}).get(u, u); sd = g['_stt_subs_dir'](); ns = nc = 0; miss = []; T = []
    uu = re.sub(r'[^0-9A-Za-z_.-]+', '_', str(u)); p = D / ('TikLive_文字紀錄_' + uu + '_' + a.replace('-', '') + '-' + b.replace('-', '') + '.zip'); t = p.with_suffix(f'.{threading.get_ident()}.tmp')
    try:
        with zipfile.ZipFile(t, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as Z:
            for s, t0, e in L:
                k = f"{datetime.fromtimestamp(t0).strftime('%Y%m%d_%H%M')}_{s:05d}"; f = sd / f'{s}.srt'; has = f.exists()
                if has: Z.write(f, f'{k}_主播字幕.srt'); ns += 1
                else: miss.append(k)
                C = win._web_db('SELECT ts,live_sec,COALESCE(NULLIF(nickname,""),username),username,comment FROM comments WHERE session_id=? ORDER BY ts', (s,)) or []
                o = [f"{nm} @{u}　{datetime.fromtimestamp(t0).strftime('%Y-%m-%d %H:%M')} 開播　{len(C)} 則留言", '幾點　｜　開播後多久　｜　誰：說什麼', '']
                for ts, ls, n, un, tx in C:
                    try: w = float(ts)
                    except (TypeError, ValueError):
                        try: w = datetime.fromisoformat(str(ts)).timestamp()
                        except Exception: w = t0 + float(ls or 0)
                    o.append(f"{datetime.fromtimestamp(w).strftime('%H:%M:%S')}｜{_hms(w - t0)}｜{n}" + (f'（@{un}）' if un and un != n else '') + '：' + re.sub(r'\s+', ' ', str(tx or '')).strip())
                Z.writestr(f'{k}_觀眾留言.txt', '\ufeff' + '\r\n'.join(o) + '\r\n'); nc += len(C); T.append(f"{k}　{_hms(e - t0) if e else '還在播'}　字幕{'有' if has else '還沒有'}　留言 {len(C)} 則"); time.sleep(0.01)
            Z.writestr('00_說明.txt', '\ufeff' + '\r\n'.join([f'{nm} @{u}　{a} ～ {b}', f'{len(L)} 場；有字幕 {ns} 場；留言 {nc} 則', '字幕的時間＝開播後多久，跟留言的「開播後多久」同一個起點', '檔名＝日期_開播時間_場次', ''] + T) + '\r\n')
        t.replace(p); return p
    finally:
        try: t.unlink()
        except OSError: pass


def route(win, sock, name, q, d, post, bg, send):
    """webpc_api 叫的. 看、下載只讀；排轉字幕要密碼（POST）."""
    u = str((d if post else q).get('u') or '')[:80]; a = str((d if post else q).get('a') or ''); b = str((d if post else q).get('b') or '')
    if post:
        if name == 'txtlog/stt': bg(win, sock, lambda: stt(win, u, a, b)); return True
        return False
    if name == 'txtlog': bg(win, sock, lambda: info(win, u)); return True
    if name != 'txtlog/zip': return False
    def work():
        try: f = make(win, u, a, b)
        except Exception as ex: win._ui_call.emit(lambda m=(str(ex) if isinstance(ex, RuntimeError) else type(ex).__name__): send(win, sock, {'ok': False, 'message': m})); return
        win._ui_call.emit(lambda f=f: win._web_send_file(sock, f, 'application/zip', touch=False, dlname=f.name))
    threading.Thread(target=work, name='TikLiveTxtLog', daemon=True).start(); return True
