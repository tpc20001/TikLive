"""✂ YouTube 上被剪短的影片（V1.5.54，使用者 12/24：「它只有刪除片段的選項，那個時間軸是不是會跟 TikLive 搭不上？…
先比長度，有差異再核對聲音，看哪邊被截掉，把時間差補上來」）.

1. 長度：每次問 YouTube（本來就會問：傳好時、按「處理好了」之後、每週查封鎖），順便記每部的長度；另外一天掃一次. 變短超過 2 秒＝被剪掉一段.
2. 被剪的那部：用 YouTube 看出來的跳舞片段（時間是 YouTube 的）作廢、那一場讓幫手重看 → 時間自己對回來.
3. 以前用本機原檔找的（時間是直播的時間）：拿這場留下來的錄音檔（M4A）跟 YouTube 現在的聲音比，找出剪在哪、剪多長，
   存在 _DB_SSD\\yt_cuts.json；之後算「開播第幾秒在 YouTube 的哪裡」（_yt_at）時把剪掉的秒數扣掉.
全部在背景、最低優先；只有真的偵測到被剪才會動到錄音檔和下載聲音（很少發生）. 找不到剪在哪就只記「這部被剪過、少幾秒」，不亂猜.
"""
import json, math, os, re, subprocess, sys, threading, time
from pathlib import Path

HZ = 2                                                                          # 聲音大小的曲線：一秒 2 格


def G(win): return sys.modules[type(win).__module__].__dict__


def _path(win): return Path(G(win)['PACKAGE_ROOT']) / '_DB_SSD' / 'yt_cuts.json'


def load(win):
    d = win.__dict__.get('_ytcut')
    if d is None:
        try: d = json.loads(_path(win).read_text(encoding='utf-8'))
        except Exception: d = {}
        if not isinstance(d, dict): d = {}
        d.setdefault('v', {}); d.setdefault('t', 0); win.__dict__['_ytcut'] = d
    return d


def save(win):
    try:
        p = _path(win); p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp')
        tp.write_text(json.dumps(load(win), ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)
    except Exception: pass


def iso(s):
    """YouTube 的長度 PT1H2M3S → 秒."""
    m = re.fullmatch(r'P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?', str(s or ''))
    if not m: return None
    d, h, mi, se = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + se


def seen(win, vs):
    """vs＝YouTube 回的影片清單（有 contentDetails.duration）. 第一次看到的記下長度；變短的回傳並處理."""
    D = {}
    for v in vs or []:
        try: d = iso(v['contentDetails']['duration'])
        except Exception: d = None
        if d: D[str(v.get('id'))] = d
    if not D: return []
    st = win._yt_state(); cut = []; ch = False
    with st['lock']:
        q = win._yt_q()
        for it in q.get('items') or []:
            d = D.get(str(it.get('vid') or ''))
            if not d or it.get('state') != 'ready': continue
            o = it.get('ydur')
            if not o: it['ydur'] = d; ch = True
            elif d < o - 2:
                cut.append({'vid': str(it['vid']), 'sid': int(it['sid']), 'k': int(it.get('k') or 1), 'L0': float(it.get('L0') or 0), 'from': int(o), 'to': int(d)}); it['ydur'] = d; ch = True
            elif d > o + 2: it['ydur'] = d; ch = True                            # 變長（YouTube 重新處理）：跟著記
        if ch: win._yt_save('yt_queue.json', q)
    for c in cut:
        try: handle(win, c)
        except Exception as ex:
            try: win._wd_log(f"✂ YouTube 剪過的 #{c['sid']} 沒處理好：{ex}")
            except Exception: pass
    return cut


def handle(win, c):
    sid, vid = c['sid'], c['vid']; C = load(win); o = C['v'].get(vid) or {}
    C['v'][vid] = {'sid': sid, 'k': c['k'], 'L0': c['L0'], 'from': int(o.get('from') or c['from']), 'to': c['to'], 't': round(time.time()), 'cuts': None, 'note': '還沒找出剪在哪'}
    save(win); n = 0
    S = win._jh_S()
    with S['lk']:                                                               # 用 YouTube 看出來的跳舞片段：時間是 YouTube 的 → 作廢（你按過 👍👎 的留著）
        I = win._jh_load('items', {})
        for i in [i for i, x in I.items() if (x.get('ytv') or {}).get('id') == vid and not x.get('fb')]:
            I.pop(i, None); n += 1
            try: (win._jh_d() / 'th' / f'{i}.jpg').unlink()
            except Exception: pass
        if n: win._jh_save('items')
    A = win._jh_ai_load(sid); redo = bool(A and any((F.get('yt') or {}).get('vid') == vid for F in (A.get('files') or {}).values()))
    if redo:
        try: win._jh_ai_p(sid).unlink()
        except Exception: pass
        (win.__dict__.get('_hlp_s') or {}).pop('ai_ytc', None)                   # YouTube 舊場次的清單重新整理，這場排回去
    win._wd_log(f"✂ YouTube 上 #{sid} 第 {c['k']} 部被剪短了：{c['from']} → {c['to']} 秒（少 {c['from'] - c['to']} 秒）" + (f'；用 YouTube 找的 {n} 段跳舞作廢' if n else '') + ('、這場排回去讓幫手重看' if redo else '') + '；開始用錄音檔找剪在哪')
    threading.Thread(target=job, args=(win, vid), name='TikLiveYtCut', daemon=True).start()


def daily(win):
    """一天一次：所有傳好的影片問一次長度（每 50 部 1 點額度）. 在 YouTube 那條背景線裡叫."""
    C = load(win)
    if time.time() - float(C.get('t') or 0) < 86400: return
    C['t'] = round(time.time()); save(win)
    acc = win._yt_access(); _, Ap = win._yt_urls()
    if not acc: return
    vids = sorted({x['vid'] for x in win._yt_q()['items'] if x.get('vid') and x.get('state') == 'ready'}); n = 0
    for i in range(0, len(vids), 50):
        if G(win)['_app_closing'](): return
        try:
            c, h, b = win._yt_http('GET', Ap + f"/youtube/v3/videos?part=contentDetails&id={','.join(vids[i:i + 50])}", headers={'Authorization': 'Bearer ' + acc})
            if c == 200: n += len(seen(win, json.loads(b.decode('utf-8')).get('items') or []))
        except Exception: pass
        time.sleep(0.5)
    if n: win._wd_log(f'✂ 今天比對 YouTube 影片長度：{len(vids)} 部裡有 {n} 部變短了')


def adj(win, url, t):
    """開播那部影片原本的第 t 秒 → YouTube 現在的第幾秒（扣掉前面被剪掉的；剛好在被剪掉的那段裡 → 那段的開頭）."""
    try:
        m = re.search(r'(?:v=|youtu\.be/|/shorts/|/live/)([A-Za-z0-9_-]{11})', str(url)); x = load(win)['v'].get(m.group(1)) if m else None
        if not x or not x.get('cuts'): return t
        sh = 0.0
        for s, l in sorted(x['cuts']):
            if t >= s + l: sh += l
            elif t > s: return max(0, int(s - sh))
        return max(0, int(t - sh))
    except Exception: return t


def info(win, sid):
    """這場有沒有被剪過（給畫面提醒）."""
    return [dict(x, vid=k) for k, x in load(win)['v'].items() if int(x.get('sid') or 0) == int(sid)]


# ---------- 找剪在哪 ----------
def env(win, src):
    """聲音大小的曲線（一秒 2 格、取對數）. FFmpeg 只解聲音（最低優先），這裡每 4 個取樣看 1 個."""
    ff = win._experiment_ffmpeg()
    if not ff: return None
    p = subprocess.Popen([str(ff), '-v', 'error', '-nostdin', '-i', str(src), '-vn', '-ac', '1', '-ar', '8000', '-f', 's16le', '-'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, **G(win)['_no_window_kwargs'](idle=True))
    out = []; N = 8000 // HZ * 2; buf = b''
    try:
        while True:
            b = p.stdout.read(N * 40)
            if not b: break
            buf += b; k = len(buf) // N
            mv = memoryview(buf[:k * N]).cast('h')
            for i in range(k): out.append(math.log1p(sum(map(abs, mv[i * (N // 2):(i + 1) * (N // 2):4])) / (N // 8)))
            buf = buf[k * N:]
            if G(win)['_app_closing'](): break
    finally:
        try: p.kill()
        except Exception: pass
    return out


def _corr(B, p, A, q, W):
    if p < 0 or q < 0 or p + W > len(B) or q + W > len(A): return None
    x = B[p:p + W]; y = A[q:q + W]; mx = sum(x) / W; my = sum(y) / W
    vx = sum((a - mx) ** 2 for a in x); vy = sum((b - my) ** 2 for b in y)
    if vx < 0.01 * W or vy < 0.01 * W: return None                              # 幾乎沒起伏（被消音、沒聲音）→ 不能拿來比
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / math.sqrt(vx * vy)


def align(A, B, D, e, W=60, thr=0.6):
    """A＝這場的錄音（整場）、B＝YouTube 現在的聲音、D＝少了幾格、e＝這部影片大概從 A 的第幾格開始.
    先用 B 的開頭找出它在 A 的哪裡（起點）；再一個視窗（30 秒）一個視窗看：這段在「起點～起點再多 D 格」之間，跟 A 的哪個位置最像.
    位置往後跳、而且下一個視窗也同意 → 中間被剪掉一段；再細找是哪一格. 被消音的視窗不比.
    回 (起點, [(B 的第幾格, 剪掉幾格)…]) 或 None（開頭就對不上）."""
    ps = [p for p in range(10, min(len(B) - W, 10 + 20 * W) + 1, W) if _corr(B, p, B, p, W) is not None][:2]   # 開頭最前面兩個有聲音的視窗（只用開頭：後面可能已經被剪過了）
    if not ps: return None
    best = (thr, None)
    for o in range(max(0, e - 600 * HZ), min(len(A), e + 600 * HZ + D) + 1):
        ss = [c for c in (_corr(B, p, A, p + o, W) for p in ps) if c is not None]
        if ss and sum(ss) / len(ss) > best[0]: best = (sum(ss) / len(ss), o)
    if best[1] is None: return None
    base = best[1]
    if D <= 0: return base, []
    S1 = [0.0]; S2 = [0.0]                                                       # A 的前綴和：每個位置的平均、起伏都不用重算
    for v in A: S1.append(S1[-1] + v); S2.append(S2[-1] + v * v)
    T = []
    for p in range(0, len(B) - W + 1, W):
        x = B[p:p + W]; mx = sum(x) / W; xc = [a - mx for a in x]; vx = sum(a * a for a in xc)
        if vx < 0.01 * W: continue                                              # 被消音／沒聲音
        bo, bs = None, -2.0
        for o2 in range(base, base + D + 3):
            q = p + o2
            if q + W > len(A): break
            sy = S1[q + W] - S1[q]; vy = S2[q + W] - S2[q] - sy * sy / W
            if vy < 0.01 * W: continue
            c = sum(a * b for a, b in zip(xc, A[q:q + W])) / math.sqrt(vx * vy)
            if c > bs: bo, bs = o2, c
        if bo is not None and bs >= thr: T.append((p, bo, bs))
    cur = base; cuts = []; last = 0
    for i, (p, bo, bs) in enumerate(T):
        if bo <= cur + 1:
            if bo >= cur - 1: last = p
            continue
        nx = T[i + 1] if i + 1 < len(T) else None
        if (nx and abs(nx[1] - bo) > 1) or (not nx and bs < 0.8): continue      # 下一個視窗不同意：多半是剛好跨在剪的地方、或湊巧像
        a0 = last; b0 = min(len(B), p + W, len(A) - bo); n = max(1, b0 - a0)     # 剪的地方在 last～p+W 之間：每個位置算「前面照舊的、後面照新的」差多少，取最小
        mB = sum(B[a0:b0]) / n; m1 = sum(A[a0 + cur:b0 + cur]) / n; m2 = sum(A[a0 + bo:b0 + bo]) / n
        pre = [0.0]; suf = [0.0]
        for k in range(a0, b0): pre.append(pre[-1] + abs((B[k] - mB) - (A[k + cur] - m1)))
        for k in range(b0 - 1, a0 - 1, -1): suf.append(suf[-1] + abs((B[k] - mB) - (A[k + bo] - m2)))
        suf.reverse(); k = min(range(b0 - a0 + 1), key=lambda z: pre[z] + suf[z])
        cuts.append((a0 + k, bo - cur)); cur = bo; last = p
    return base, cuts


def job(win, vid):
    """背景：把這部被剪的地方找出來."""
    lk = win.__dict__.setdefault('_ytcut_lk', threading.Lock())
    with lk:
        C = load(win); x = C['v'].get(vid)
        if not x: return
        def done(note, cuts=None): x['note'] = note; x['cuts'] = cuts; save(win); win._wd_log(f"✂ #{x['sid']} 第 {x['k']} 部：{note}")
        tmp = Path(G(win)['PACKAGE_ROOT']) / '_DB_SSD' / 'ytcut'
        try:
            try: a = win._history_audio_file(int(x['sid']))
            except Exception: a = None
            if not a or not Path(str(a)).exists(): return done('這場沒有留下錄音檔，找不出剪在哪（只知道少了幾秒）')
            y, dn = win._ytdlp_paths()
            if not (y and dn): return done('1060 沒有裝 YouTube 工具（yt-dlp），沒辦法抓現在的聲音來比')
            import shutil
            if shutil.disk_usage(str(Path(G(win)['PACKAGE_ROOT']))).free < 5 * 1024 ** 3: return done('C 槽剩不到 5 GB，先不比')
            tmp.mkdir(parents=True, exist_ok=True)
            r = subprocess.run([str(y), '--ignore-config', '--no-playlist', '--js-runtimes', f'deno:{dn}', '-f', 'ba[ext=m4a]/ba/18', '--limit-rate', '2000K', '-o', str(tmp / f'{vid}.%(ext)s'), f'https://www.youtube.com/watch?v={vid}'],
                               stdin=subprocess.DEVNULL, capture_output=True, timeout=3600, **G(win)['_no_window_kwargs'](idle=True))
            fs = [f for f in tmp.glob(f'{vid}.*') if f.stat().st_size > 10000]
            if r.returncode != 0 or not fs: return done('YouTube 現在的聲音抓不下來，晚點再試')
            B = env(win, fs[0]); A = env(win, a)
            if not A or not B: return done('聲音讀不出來')
            D = (int(x['from']) - int(x['to'])) * HZ
            r2 = align(A, B, D, int(float(x.get('L0') or 0) * HZ))
            if not r2: return done('錄音檔跟 YouTube 的聲音對不起來，找不出剪在哪')
            base, cuts = r2; tot = sum(l for _, l in cuts)
            if not cuts or abs(tot - D) > 4 * HZ: return done(f'只對出 {tot // HZ} 秒，跟少掉的 {D // HZ} 秒不合，不敢用（可能有一段聲音被換掉）')
            out = []; acc = 0
            for c, l in cuts: out.append([round((c + acc) / HZ, 1), round(l / HZ, 1)]); acc += l      # 換成「原本那部影片的第幾秒」
            done('找到了：' + '、'.join(f'第 {int(s) // 60} 分 {int(s) % 60} 秒起剪掉 {l:g} 秒' for s, l in out) + '；之後跳到 YouTube 會自己扣掉', out)
        except Exception as ex: done(f'比對出錯：{type(ex).__name__} {ex}'[:120])
        finally:
            try:
                for f in tmp.glob(f'{vid}.*'): f.unlink()
            except Exception: pass


def retry(win):
    """還沒找出來的（例如當時抓不到聲音），一天再試一次. 跟 daily 一起叫."""
    for vid, x in list(load(win)['v'].items()):
        if x.get('cuts') is None and ('晚點再試' in str(x.get('note')) or '還沒找出' in str(x.get('note'))) and time.time() - float(x.get('t') or 0) > 3600 and time.time() - float(x.get('rt') or 0) > 86400:
            x['rt'] = round(time.time()); job(win, vid)
