"""🧪 統一畫面大小：CPU 算和顯示卡算，哪個快（V1.6.68，使用者 01/01 01:58）.

使用者：「好，用三零六零來比，而且三零六零的 CPU 跟一零六零那個差不多。」「如果能用顯卡來做的話，到時候看可不可以讓一零六零去跑。」
重新壓縮的三步：讀影片（顯示卡）→ 統一大小、補黑邊（以前是 CPU）→ 壓縮（顯示卡）. 這裡只比中間那步放哪裡做.
怎麼比：3060 幫 1060 轉好一部以後，拿那部「畫面大小剛好有變」的前後各約 6 分鐘，同一段用三種做法各壓一次（原本的壓兩次、取快的那次）.
看三件事：幾秒、吃多少 CPU、跟原本的畫面像不像（每秒抽一張比，SSIM）＋幾張、多長. 做滿 3 部就停；結果只記數字.
只有比較，不會拿去用：1060 拿到的成品照舊是原本的做法.
"""
import json, os, re, shutil, subprocess, sys, threading, time
from pathlib import Path

NEED = 3; TRY = 12; HALF = 360.0; MAX = 1200                                    # 比 3 部、最多試 12 部；改變前後各 6 分鐘；一部最多花 20 分鐘
NM = {'old': '原本（CPU 統一大小）', 'mid': '顯示卡縮放、CPU 補黑邊', 'gpu': '全部顯示卡'}


def G(win): return sys.modules[type(win.__dict__.get('_w') or win).__module__].__dict__
def _p(win): return Path(G(win)['PACKAGE_ROOT']) / '_DB_SSD' / 'gpubench.json'


def load(win):
    d = win.__dict__
    if '_gbn' not in d:
        try: d['_gbn'] = json.loads(_p(win).read_text(encoding='utf-8'))
        except Exception: d['_gbn'] = {'R': [], 'n': 0}
    return d['_gbn']


def _save(win):
    p = _p(win); p.parent.mkdir(parents=True, exist_ok=True); t = p.with_suffix('.tmp'); t.write_text(json.dumps(load(win), ensure_ascii=False), encoding='utf-8'); os.replace(t, p)


def want(win):
    d = load(win); return bool(win._hlp_role() and win._hlp_nm() == '3060' and not win.__dict__.get('_gbn_on') and len(d['R']) < NEED and d['n'] < TRY)


# ---------- 切出要比的那一段 ----------
def _tag(f, pos, size):
    f.seek(pos); h = f.read(11)
    if len(h) < 11: return None
    n = int.from_bytes(h[1:4], 'big'); e = pos + 15 + n
    return None if e > size else (h[0] & 0x1f, int.from_bytes(h[4:7], 'big') | h[7] << 24, e)


def cut(g, ff, src, dst):
    """找畫面大小真的有變的地方，前後各 HALF 秒原封不動抄出來（標頭＋從關鍵畫面開始）. 沒有變過 → None."""
    st = g['flv_scan'](src); V = st.get('vh') or []; wh = []
    for v in V[:8]: wh.append(g['flv_header_dims'](ff, src, st, v)[:2])
    i = next((k for k in range(1, len(wh)) if wh[k][0] and wh[k - 1][0] and wh[k] != wh[k - 1]), None)
    if i is None: return None
    at = V[i]['ts']; a = at - HALF * 1000; b = at + HALF * 1000; v0 = V[0]; size = Path(src).stat().st_size; s0 = None; pos = 13; end = size
    with open(src, 'rb') as f:
        while True:                                                             # 只看每一格的標頭
            t = _tag(f, pos, size)
            if not t: end = pos; break
            k, ts, e = t
            if k == 9 and s0 is None:
                f.seek(pos + 11); c = f.read(2)
                if ts >= a and c and (c[0] >> 4 & 7) == 1 and not (len(c) > 1 and not c[0] & 0x80 and c[1] == 0): s0 = pos
                elif ts > at: return None
            if s0 is None:
                for v in V[:i]:
                    if v['pos'] == pos: v0 = v
            if ts > b and k in (8, 9): end = pos; break
            pos = e
        if s0 is None: return None
        with open(dst, 'wb') as o:
            o.write(st.get('hdr') or b'FLV\x01\x05\x00\x00\x00\x09\x00\x00\x00\x00')
            f.seek(s0); t0 = f.read(11)
            for h in [v0] + (st.get('ah') or [])[:1]:
                t = _tag(f, h['pos'], size); f.seek(h['pos']); z = f.read(t[2] - h['pos']); o.write(z[:4] + t0[4:8] + z[8:])      # 標頭的時間改成這一段的開頭
            f.seek(s0); n = end - s0
            while n > 0:
                z = f.read(min(8 << 20, n))
                if not z: break
                o.write(z); n -= len(z)
    return {'wh': [f'{w}x{h}' for w, h in (wh[i - 1], wh[i])], 'aud': int(bool(st.get('has_audio')))}


# ---------- 三種做法 ----------
def cmds(HC, ff, src, dst, tw, th, aud, pad=False):
    """pad＝這份 FFmpeg 有沒有 pad_cuda（8.0 以後才有；1060 用的 7.1 沒有，用疊圖代替）."""
    old = HC.cmdline(ff, src, dst, tw, th, aud); fit = f'scale_cuda={tw}:{th}:force_original_aspect_ratio=decrease:force_divisible_by=2'
    def mk(vf):
        c = list(old); i = c.index('-hwaccel'); c[i:i + 2] = ['-init_hw_device', 'cuda=c', '-filter_hw_device', 'c', '-hwaccel', 'cuda', '-hwaccel_device', 'c', '-hwaccel_output_format', 'cuda']
        c[c.index('-vf') + 1] = vf; j = c.index('-pix_fmt'); del c[j:j + 2]; return c      # 畫面留在顯示卡裡：不能再指定一般的格式
    full = f'{fit},pad_cuda={tw}:{th}:(ow-iw)/2:(oh-ih)/2,setsar=1' if pad else (
        f'split=2[a][b];[a]scale_cuda={tw}:{th}[m];color=c=black:s={tw}x{th}:r=25:d=0.04,format=nv12,hwupload_cuda[k];[m][k]overlay_cuda[n];[b]{fit}[f];'
        f'[n][f]overlay_cuda=x=trunc((main_w-overlay_w)/4)*2:y=trunc((main_h-overlay_h)/4)*2,setsar=1')      # 底：拉滿的畫面（時間照原片）→ 蓋一張黑的 → 疊上照比例縮好的
    return {'old': old, 'mid': mk(f'{fit},hwdownload,format=nv12,pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2,setsar=1'), 'gpu': mk(full)}


def _cpu(p):
    """這支程式一共用了幾秒 CPU."""
    if os.name != 'nt':
        import resource
        r = resource.getrusage(resource.RUSAGE_CHILDREN); return r.ru_utime + r.ru_stime
    import ctypes
    T = [ctypes.c_ulonglong() for _ in range(4)]; k = ctypes.WinDLL('kernel32')
    return (T[2].value + T[3].value) / 1e7 if k.GetProcessTimes(ctypes.c_void_p(int(p._handle)), *[ctypes.byref(t) for t in T]) else 0.0


def _go(win, HC, x, c, t_end):
    import collections
    g = G(win); S_ = g['_side_module']('sched'); E = collections.deque(maxlen=4); q = {}; n = 0; u0 = 0.0 if os.name == 'nt' else _cpu(None); t0 = time.time()
    p = subprocess.Popen(c, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **g['_no_window_kwargs'](low_priority=True)); x['ctx'] = {'proc': p}
    try:
        S_.box(win, p); th = threading.Thread(target=lambda: [E.append(z) for z in p.stderr], name='TikLiveBenchErr', daemon=True); th.start()
        threading.Thread(target=HC._guard, args=(win, x, p, q), name='TikLiveBenchCap', daemon=True).start()
        for l in p.stdout:
            if l.startswith(b'frame='): n = int(re.sub(rb'\D', b'', l) or 0)
            if time.time() > t_end: x['why'] = '太久'; p.kill(); break
        rc = p.wait(); th.join(3)
    finally:
        q['end'] = 1
        if p.poll() is None: p.kill()
    if q.get('redo') or x.get('cancel') or g['_app_closing'](): raise InterruptedError('先讓別的')
    e = b' '.join(E).decode('utf-8', 'replace')
    return {'ok': rc == 0, 's': round(max(0.1, time.time() - t0 - float(q.get('sus') or 0)), 1), 'cpu': round(_cpu(p) - u0, 1), 'n': n, 'sus': round(float(q.get('sus') or 0)), 'err': '' if rc == 0 else re.sub(r'\[[^\]]*@ [^\]]*\]|0x[0-9a-fA-F]+|"[^"]*"|\'[^\']*\'|[A-Za-z]:[\\/]\S*|/\S+', '', re.sub(r'\s+', ' ', e)).strip()[:140]}


def _ssim(win, ff, a, b):
    """每秒抽一張比：(平均, 最低)."""
    r = subprocess.run([str(ff), '-hide_banner', '-loglevel', 'error', '-nostdin', '-i', str(a), '-i', str(b), '-lavfi', '[0:v]fps=1[p];[1:v]fps=1[q];[p][q]ssim=stats_file=-', '-an', '-f', 'null', '-'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=600, **G(win)['_no_window_kwargs'](low_priority=True))
    L = [float(m) for m in re.findall(rb'All:([\d.]+)', r.stdout)]; return (round(sum(L) / len(L), 4), round(min(L), 4)) if L else (0, 0)


def start(win, src, tw, th):
    """h_run 轉好一部以後叫：把原檔接手過來（本來要刪的），背景比. 回 True＝接手了."""
    if not want(win) or not (tw and th): return False
    HC = G(win)['_side_module']('hconv'); ff, m = HC.enc(win)
    if m == 'cpu': return False
    D = win._hlp_jdir() / 'bench'; f = D / 'src.flv'
    try: shutil.rmtree(D, ignore_errors=True); D.mkdir(parents=True, exist_ok=True); os.replace(src, f)
    except OSError: return False
    win.__dict__['_gbn_on'] = 1; threading.Thread(target=run, args=(win, HC, ff, f, tw, th), name='TikLiveGpuBench', daemon=True).start(); return True


def run(win, HC, ff, f, tw, th):
    g = G(win); S_ = g['_side_module']('sched'); d = load(win); D = f.parent; lk = win.__dict__.setdefault('_hlp_cvl', threading.Lock()); J = win.__dict__.setdefault('_hlp_j', {})
    x = {'st': 'wait', 'pct': 0, 't': time.time(), 'ask': time.time(), 'cancel': False, 'kind': 'conv', 'mild': 1, 'gb': 0.0, 'dur': 0, 'label': '🧪 比快慢（統一大小）', 'step': '排隊'}
    try:
        s = D / 'cut.flv'; k = cut(g, ff, f, s); f.unlink()
        if not k: return
        with lk:
            J['gbench'] = x; t_end = time.time() + MAX
            while S_.job_hold(win, x):
                if time.time() > t_end or x.get('cancel') or g['_app_closing'](): return
                time.sleep(2)
            x['st'] = 'run'; x['t1'] = time.time(); x['step'] = '🧪 比快慢'; d['n'] += 1; _save(win)
            fl = subprocess.run([str(ff), '-hide_banner', '-filters'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30, **g['_no_window_kwargs']()).stdout
            R = {}; C = cmds(HC, ff, s, D / 'X.mp4', tw, th, k['aud'], b' pad_cuda ' in fl); i = len(d['R']) % 2
            for w in (['old', 'mid', 'gpu', 'old'], ['old', 'gpu', 'mid', 'old'])[i]:
                out = D / f'{w}.mp4'; r = _go(win, HC, x, C[w][:-1] + [str(out)], t_end)
                if w in R and R[w]['ok'] and R[w]['s'] <= r['s']: r = R[w]
                R[w] = r
            if not R['old']['ok']: return
            du = lambda w: float(g['ffmpeg_info'](ff, D / f'{w}.mp4')[3] or 0); R['old']['d'] = round(du('old'), 1)
            for w in ('mid', 'gpu'):
                if not R[w]['ok']: continue
                a = g['ffmpeg_info'](ff, D / f'{w}.mp4'); R[w]['d'] = round(a[3], 1); R[w]['ss'], R[w]['lo'] = _ssim(win, ff, D / f'{w}.mp4', D / 'old.mp4')
                R[w]['good'] = int(a[:2] == (tw, th) and abs(a[3] - R['old']['d']) < 0.5 and abs(R[w]['n'] - R['old']['n']) <= 3 and R[w]['ss'] >= 0.95 and R[w]['lo'] >= 0.85)
        d['R'].append({'t': round(time.time()), 'wh': k['wh'], 'to': f'{tw}x{th}', 'r': R}); _save(win); win._wd_log(line(d['R'][-1])); 
        if len(d['R']) >= NEED: win._wd_log('🧪 比完了：' + text(win))
    except InterruptedError: pass
    except Exception as ex: win._wd_log(f'🧪 比快慢沒做成（{type(ex).__name__}）')
    finally:
        J.pop('gbench', None); win.__dict__['_gbn_on'] = 0; shutil.rmtree(D, ignore_errors=True)


# ---------- 結果 ----------
def line(e):
    o = e['r']['old']; L = [f"{NM['old']} {o['s']:.0f} 秒、CPU {o['cpu']:.0f} 秒"]
    for w in ('mid', 'gpu'):
        r = e['r'][w]
        L.append(f"{NM[w]} " + (f"{r['s']:.0f} 秒（{o['s'] / r['s']:.1f} 倍快）、CPU {r['cpu']:.0f} 秒、像不像 {r['ss']}／最差 {r['lo']}、{'✔' if r.get('good') else '✖ 不能用'}（{r['n']}／{o['n']} 張、{r.get('d')}／{o.get('d')} 秒）" if r['ok'] else f"✖ 壓不了：{r['err'] or '沒寫原因'}"))
    return f"🧪 統一大小比快慢 {'→'.join(e['wh'])}，統一成 {e['to']}：" + '；'.join(L)


def text(win):
    d = load(win); R = d['R']
    if not R: return f"還沒開始（要等 3060 幫忙轉檔；試過 {d['n']} 部）"
    m = lambda L: sorted(L)[len(L) // 2]; o = []
    for w in ('mid', 'gpu'):
        g_ = [e['r'] for e in R if e['r'][w].get('good')]
        o.append(f'{NM[w]}：{len(R)} 部裡 {len(g_)} 部沒問題' + (f"，快 {m([r['old']['s'] / r[w]['s'] for r in g_]):.1f} 倍、CPU 剩 {m([100 * r[w]['cpu'] / max(.1, r['old']['cpu']) for r in g_]):.0f}%" if g_ else ''))
    return f'比了 {len(R)}／{NEED} 部｜' + '｜'.join(o)
