"""🎤 唱歌實驗室（使用者 12/23）：1060 這邊的主機（選場次、排工作流、存結果、估時間、給 3060 聲音）＋3060 小幫手那邊的安裝／啟動.

分工：
  1060（主程式）  這個檔的 route()：網頁 api/pc/lab/…、排隊、結果；只做「抽聲音（照抄不重新壓縮）」這種很輕的事
  3060（工人）    tlm_sing.exe：自己一直問 1060 有沒有工作（V1.5.80：小幫手關掉它就停，不佔 CPU；打開自己接著做），分析程式是 1060 傳過去的 singlab_core.py
資料：_DB_SSD/singlab/（runs 每次結果、rates 每步的速度、fb 你按的 👍👎、aud 抽出來的聲音、th 封面）
"""
import hashlib, hmac, json, os, re, shutil, subprocess, sys, threading, time
from pathlib import Path

RT_REPO = 'tpc20001/TikLive'
RT_WANT = (1, 0, 0)
HERE = Path(__file__).resolve().parent
_CORE = {}


def G(win): return sys.modules[type(win).__module__].__dict__


def root(win):
    d = Path(G(win)['PACKAGE_ROOT']) / '_DB_SSD' / 'singlab'
    for x in ('runs', 'aud', 'th'): (d / x).mkdir(parents=True, exist_ok=True)
    return d


def jl(p, d):
    try: return json.loads(Path(p).read_text(encoding='utf-8'))
    except Exception: return d


def js(p, o):
    p = Path(p); tp = p.with_name(f'{p.stem}.{threading.get_ident()}.tmp'); tp.write_text(json.dumps(o, ensure_ascii=False), encoding='utf-8')      # V1.6.29 每條執行緒用自己的暫存檔（兩條同時存，以前會把對方的拿走）
    for i in range(4):
        try: os.replace(tp, p); return
        except PermissionError:                                                 # 剛好有人在讀：等一下再換
            if i == 3: raise
            time.sleep(0.05)


def L(win):
    """記憶體裡的狀態（熱更新也留著）."""
    s = win.__dict__.get('_slab')
    if s is None:
        s = {'lk': threading.RLock(), 'q': [], 'cur': None, 'ag': {}, 'agt': 0.0, 'cmd': None, 'hold': 0.0, 'aud': {}, 'msg': '', 'lyr': None}; win.__dict__['_slab'] = s
        q = jl(root(win) / 'queue.json', {}); q = q if isinstance(q, dict) else {}; s['q'] = q.get('q') or []
        if q.get('cur'): s['cur'] = {'job': q['cur'], 't': time.time(), 'seen': time.time(), 'k': -1, 'f': 0, 'msg': '1060 重開過，等 3060 回報'}    # 1060 重開：3060 還在跑的那件不會不認得
    return s


_CL = threading.RLock()


def cfg(win):
    s = L(win)
    if 'cfg' not in s:
        with _CL:                                                                # V1.6.31 第一次讀的時候兩條線同時進來，會各讀一份、後面的蓋掉前面的（4080 的鑰匙就對不起來，它就不幫忙）
            if 'cfg' in s: return s['cfg']
            c = jl(root(win) / 'cfg.json', {}); c = c if isinstance(c, dict) else {}
            if not re.fullmatch(r'[0-9a-f]{48}', str(c.get('key') or '')): c['key'] = os.urandom(24).hex(); js(root(win) / 'cfg.json', c)
            s['cfg'] = c
    return s['cfg']


def cfg_save(win): js(root(win) / 'cfg.json', cfg(win))


def core(win=None):
    """分析核心（模型清單、內建工作流、步驟都在裡面）：載入一份給估時間用；numpy 沒有也沒關係，只讀常數."""
    p = HERE / 'singlab_core.py'; mt = p.stat().st_mtime
    if _CORE.get('mt') != mt:
        import ast
        b = p.read_bytes(); T = ast.parse(b.decode('utf-8')); ns = {'json': json, 're': re}
        keep = [n for n in T.body if (isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') in ('CORE_VER', 'KS', 'UV', 'MODELS', 'FLOWS', 'STEP_NM', 'RATE0', 'UNIT')) or (isinstance(n, ast.FunctionDef) and n.name == 'flow_steps')]
        exec(compile(ast.Module(keep, []), 'singlab_core', 'exec'), ns); _CORE.update(mt=mt, b=b, sha=hashlib.sha256(b).hexdigest(), ns=ns)
    return _CORE


def fno(win):
    """工作流編號（使用者 12/23：之後報號碼）：內建照加進來的先後 01、02…，自己組的接在後面；編號固定不變."""
    c = cfg(win); N = {f['id']: i + 1 for i, f in enumerate(core()['ns']['FLOWS'])}; U = c.setdefault('uno', {})
    for f in c.get('flows') or []:
        if f['id'] not in U: U[f['id']] = max([50] + list(U.values())) + 1; cfg_save(win)        # 自己組的從 51 開始：以後內建再加也不會撞號
    N.update(U); return {k: f'{v:02d}' for k, v in N.items()}


def fnm(win, i, nm=''):
    f = next((x for x in core()['ns']['FLOWS'] if x['id'] == i), None) or next((x for x in cfg(win).get('flows') or [] if x['id'] == i), None); return (fno(win).get(i, '') + ' ' + ((f or {}).get('nm') or nm or '')).strip()


def flows(win):
    N = core()['ns']; c = cfg(win); F = [dict(f, sys=1) for f in N['FLOWS']] + [dict(f) for f in (c.get('flows') or [])]; od = c.get('order') or []
    F.sort(key=lambda f: od.index(f['id']) if f['id'] in od else 999)
    NO = fno(win)
    for f in F: f['no'] = NO.get(f['id'], ''); f['steps'] = [[a, b, u] for a, b, u in N['flow_steps'](f)]
    return F


def models(win):
    M = {k: dict(v) for k, v in core()['ns']['MODELS'].items()}; M.update({k: dict(v, own=1) for k, v in (cfg(win).get('models') or {}).items()}); return M


# ---------------- 估時間：每一步記「每 1 秒聲音要幾秒」，用最近幾次的中間值 ----------------
def rates(win):
    s = L(win)
    if 'rates' not in s: s.setdefault('rates', jl(root(win) / 'rates.json', {}) or {})
    if any(v > 0.15 for v in s['rates'].get('get') or []): s['rates']['get'] = [v for v in s['rates']['get'] if v <= 0.15]
    return s['rates']


def rate(win, st, m):
    N = core()['ns']; k = f'{st}:{m}' if m else st; v = rates(win).get(k) or []
    if v: z = sorted(v[-7:]); return z[len(z) // 2], len(v)
    R = N['RATE0']; return R.get(k, R.get(st, 0.01)), 0


def learn(win, tm, dur, songs):
    R = rates(win)
    for x in tm or []:
        if x.get('c') or not x.get('n') or x.get('sec', 0) <= 0: continue        # 用到暫存的那次不算
        k = f"{x['s']}:{x['m']}" if x.get('m') else x['s']; R.setdefault(k, []).append(round(x['full'] / x['n'], 6)); R[k] = R[k][-20:]
    sg = sum(s['b'] - s['a'] for s in songs or [])
    if songs is not None and dur > 600: R.setdefault('_sing', []).append(round(sg / dur, 3)); R['_sing'] = R['_sing'][-20:]; R.setdefault('_n', []).append(round(len(songs) / (dur / 3600), 2)); R['_n'] = R['_n'][-20:]
    js(root(win) / 'rates.json', R)


def est(win, f, dur, sid=None):
    """這個工作流跑這場要多久 → [(步驟, 模型, 秒, 量過幾次)]."""
    R = rates(win); md = lambda k, d: (sorted(R[k][-9:])[len(R[k][-9:]) // 2] if R.get(k) else d); sing = dur * md('_sing', 0.4); n = max(1, dur / 3600 * md('_n', 6)); keep = dur * md('_keep', 0.7); o = []
    for st, m, u in f['steps']:
        r, c = rate(win, st, m); o.append([st, m, round(r * {'a': dur, 's': sing, 'n': n, 'f': keep}[u] + 1, 1), c])
    return o


# ---------------- 主播、場次 ----------------
def hosts(win):
    vi = win._vb_index() or {}; ytm = win._yt_linkmap() or {}; C = {}; nm = getattr(win, 'streamer_names', {}) or {}
    for sid, u, sa, ea in win._web_db('SELECT id, username, started_at, ended_at FROM sessions WHERE started_at >= date("now","-400 day")') or []:
        if not ea: continue
        lo = bool(vi.get(int(sid))); y = int(sid) in ytm
        if lo or y: c = C.setdefault(str(u), [0, 0, '']); c[0] += lo; c[1] += 1; c[2] = max(c[2], str(sa))
    rn = {}
    for r in index(win): rn[r['u']] = rn.get(r['u'], 0) + 1
    o = [{'u': u, 'nm': nm.get(u, u), 'lo': c[0], 'n': c[1], 'last': c[2][:10], 'runs': rn.get(u, 0)} for u, c in C.items()]; o.sort(key=lambda x: (-(x['runs'] > 0), -x['lo'], x['nm'])); return {'ok': True, 'L': o}


def sess(win, u):
    vi = win._vb_index() or {}; ytm = win._yt_linkmap() or {}; o = []; rn = {}
    for r in index(win): rn[r['sid']] = rn.get(r['sid'], 0) + 1
    from datetime import datetime
    for sid, sa, ea in win._web_db('SELECT id, started_at, ended_at FROM sessions WHERE username=? ORDER BY id DESC LIMIT 200', (u,)) or []:
        if not ea: continue
        lo = len([p for p in vi.get(int(sid)) or []]); y = len(ytm.get(int(sid)) or [])
        if not lo and not y: continue
        try: d = (datetime.fromisoformat(str(ea)) - datetime.fromisoformat(str(sa))).total_seconds()
        except Exception: d = 0
        o.append({'sid': int(sid), 'sa': str(sa)[:16].replace('T', ' '), 'dur': round(d), 'lo': lo, 'yt': y, 'runs': rn.get(int(sid), 0)})
    return {'ok': True, 'u': u, 'L': o[:80]}


def parts_of(win, sid):
    """這場有哪幾段有錄影：[{i, a 開播後第幾秒, x 檔案裡第幾秒, dur, kind}]；本機沒有就用 YouTube."""
    live, files, segs = win._web_replay_files(int(sid)); o = []; n = {}
    for g in segs: n[g['f']] = n.get(g['f'], 0) + 1
    for k, g in enumerate(segs):
        f = files[g['f']]; off = float(g.get('off') or 0); a = float(g['start']); d = float(g['end']) - a if g.get('end') else 0.0
        if f['kind'] == 'flv' or not Path(f['path']).exists(): continue
        x = {'i': k, 'f': g['f'], 'fa': round(a - off, 2), 'a': round(a - off, 2), 'dur': round(d + off, 1), 'kind': f['kind']}
        if n[g['f']] > 1: x.update(a=round(a, 2), dur=round(d, 1), off=round(off, 2))          # 一支檔案裡接了好幾段（中間有斷線）→ 一段一段處理，時間才不會歪
        if n[g['f']] == 1 or d > 1: o.append(x)
    o.sort(key=lambda x: x['a'])
    if o: return o, 'lo'
    y = sorted(win._yt_linkmap().get(int(sid)) or [], key=lambda q: (q[0], q[2])); return [{'i': 1000 + k, 'f': -1, 'fa': round(float(q[0]), 2), 'a': round(float(q[0]), 2), 'dur': 0, 'kind': 'yt', 'yt': q[1]} for k, q in enumerate(y)], 'yt'


# ---------------- 只測一段（使用者 12/23：四小時太久，框半小時一直用同一段測）。編號 i 裡面帶著時段：1060 不用另外記，3060 的暫存也自動分開 ----------------
def rg_of(d):
    """{ta,tb}（開播後第幾秒）→ (ta, tb) 或 None（整場）."""
    try: a, b = int(float(d.get('ta') or 0)), int(float(d.get('tb') or 0))
    except Exception: return None
    return (max(0, a), min(99999, b)) if b - max(0, a) >= 60 else None


def rec_rg(r): return tuple(r['rg']) if r.get('rg') else None


def clip(P, rg):
    """把這場的影片裁成只剩這一段；a 改成從這段的開頭算."""
    if not rg: return P
    ta, tb = rg; o = []; P = sorted(P, key=lambda x: x['a'])
    for n, p in enumerate(P):
        e = p['a'] + p['dur'] if p['dur'] else (P[n + 1]['a'] if n + 1 < len(P) else tb); a, b = max(p['a'], ta), min(e, tb)
        if b - a >= 5: o.append(dict(p, i=p['i'] + 2000 * (ta * 100000 + tb), a=round(a - ta, 2), dur=round(b - a, 2), off=round(a - p['fa'], 2)))
    return o


def part_at(win, sid, i):
    c, k = divmod(int(i), 2000); P = clip(parts_of(win, sid)[0], divmod(c, 100000) if c else None); return next((z for z in P if z['i'] == int(i)), None)


def ff_of(win):
    try: return win._experiment_ffmpeg()
    except Exception: return None


def audio(win, sid, i):
    """3060 要這場第 i 支的聲音：把聲音軌照抄出來（不重新壓縮、不碰顯示卡），好了給檔案."""
    s = L(win); k = f'{int(sid)}_{int(i)}'; p = root(win) / 'aud' / f'{k}.m4a'
    if p.exists() and p.stat().st_size > 20000 and p.with_suffix('.json').exists(): os.utime(p); return {'ok': True, 'mb': round(p.stat().st_size / 1e6, 1), 'sec': jl(p.with_suffix('.json'), {}).get('sec', 0)}
    x = s['aud'].get(k)
    if x and x.get('err') and time.time() - x['t'] < 60: return {'err': x['err']}
    if x and not x.get('err') and x['th'].is_alive(): return {'wait': 1, 'msg': x['msg'] + (f" {min(99, 100 * (time.time() - x['t']) / x['d']):.0f}%" if x.get('d') else '')}
    if x and x.get('url'): return {'ok': True, 'url': x.pop('url')}
    x = s['aud'][k] = {'t': time.time(), 'msg': '1060 在抽聲音', 'auto': bool(s['cur'] and s['cur']['job'].get('auto') and int(s['cur']['job']['sid']) == int(sid))}
    def run():
        try:
            g = G(win)
            pt = part_at(win, sid, i)
            if not pt: raise RuntimeError('這段影片不見了（刪掉或搬走？）')
            if pt['kind'] == 'yt':                                              # YouTube 舊場次：只要聲音
                q = (0, pt['yt']); y, dn = win._ytdlp_paths()
                if not (y and dn): raise RuntimeError('1060 還沒裝 yt-dlp（「YouTube 上傳」頁按「安裝剪輯工具」）')
                r = subprocess.run([str(y), '--no-playlist', '--js-runtimes', f'deno:{dn}', '-f', 'ba[ext=m4a]/18/b', '-j', q[1]], capture_output=True, text=True, errors='replace', timeout=180, **g['_no_window_kwargs'](idle=True)); J = json.loads((r.stdout or '').strip().splitlines()[-1])
                if not J.get('url'): raise RuntimeError('YouTube 沒有給聲音網址')
                x['url'] = J['url']; return
            f = Path(win._web_replay_files(int(sid))[1][pt['f']]['path']); ff = ff_of(win); cut = ['-ss', str(pt['off']), '-t', str(pt['dur'])] if 'off' in pt else []; t0 = time.time()     # V1.5.30 不用 -readrate：新版 FFmpeg 設 60 倍速實際只有 1.3～2 倍（12/23 半小時的聲音抽了 23 分鐘就是它）；連續讀半小時只要幾秒
            if not ff: raise RuntimeError('1060 沒有 FFmpeg')
            tp = p.with_suffix('.part'); d = root(win) / 'aud'; tot = 0
            for z in sorted(d.glob('*.m4a'), key=lambda z: z.stat().st_mtime, reverse=True):      # 只留最近 4 GB
                tot += z.stat().st_size
                if tot > 4e9: z.unlink()
            for cp in (['-c:a', 'copy'], ['-c:a', 'aac', '-b:a', '128k']):
                cm = [str(ff), '-hide_banner', '-loglevel', 'error', '-nostdin', '-y'] + cut + ['-i', str(f), '-map', '0:a:0', '-vn'] + cp + ['-f', 'mp4', str(tp)]
                if x.get('auto'): r = g['_run_low_io'](cm, timeout=3500, stderr=subprocess.PIPE, governed=not win._is_ssd_path(f), **g['_no_window_kwargs'](idle=True))      # 自動的：硬碟最低優先權、硬碟很忙就暫停，監看和錄影先用
                else: r = subprocess.run(cm, capture_output=True, timeout=3600, **g['_no_window_kwargs'](low_priority=True))
                if r.returncode == 0 and tp.exists() and tp.stat().st_size > 20000:
                    os.replace(tp, p); sc = round(time.time() - t0, 1); js(p.with_suffix('.json'), {'sec': sc})
                    try: win._wd_log(f"🎤 唱歌實驗室 #{sid} 抽聲音 {pt['dur'] / 60:.0f} 分鐘 → {p.stat().st_size / 1e6:.0f} MB，花 {sc} 秒（{f.drive or f.parent}）")
                    except Exception: pass
                    return
            raise RuntimeError('抽不出聲音：' + (r.stderr or b'').decode('utf-8', 'replace')[-120:])
        except Exception as e: x['err'] = f'{e}'[:200]; x['t'] = time.time()
    x['th'] = threading.Thread(target=run, name='TikLiveLabAud', daemon=True); x['th'].start(); return {'wait': 1, 'msg': x['msg']}


def thumb(win, sid, t):
    """歌曲卡封面：那一秒的畫面（只有本機有影片才有），存起來下次直接給."""
    p = root(win) / 'th' / f'{int(sid)}_{int(t)}.jpg'
    if p.exists(): return p if p.stat().st_size > 500 else None
    ff = ff_of(win); P, k = parts_of(win, sid)
    if not ff or k != 'lo': return None
    q = next((x for x in reversed(P) if x['a'] <= t), None)
    if not q or q['kind'] != 'video': return None
    _l, files, _s = win._web_replay_files(int(sid)); tp = p.with_suffix('.t.jpg')
    with L(win).setdefault('thlk', threading.Semaphore(2)):
        if p.exists(): return p
        subprocess.run([str(ff), '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-ss', f"{max(0, t - q['fa']):.1f}", '-i', str(files[q['f']]['path']), '-frames:v', '1', '-vf', 'scale=270:-2', '-q:v', '5', str(tp)], capture_output=True, timeout=40, **G(win)['_no_window_kwargs'](low_priority=True))
    if tp.exists() and tp.stat().st_size > 500: os.replace(tp, p); return p
    return None


# ---------------- 結果 ----------------
def index(win):
    s = L(win)
    if 'idx' not in s: s.setdefault('idx', jl(root(win) / 'index.json', []) or [])
    return s['idx']


def idx_save(win): js(root(win) / 'index.json', index(win))


def fbk(win):
    s = L(win)
    if 'fb' not in s: s.setdefault('fb', jl(root(win) / 'fb.json', {}) or {})
    return s['fb']


def ov(a, b): return max(0.0, min(a['b'], b['b']) - max(a['a'], b['a']))


def same(a, b): return ov(a, b) >= 0.5 * min(a['b'] - a['a'], b['b'] - b['a'])


def results(win, sid, rg=None):
    """這場每種工作流最新一次的結果（分開放）＋綜合評分."""
    sid = int(sid); R = {}; F = {f['id']: f for f in flows(win)}
    for r in index(win):
        if r['sid'] == sid and rec_rg(r) == rg: R[r['wf']] = r
    FB = fbk(win).get(str(sid)) or {}; out = []; yes = []; no = []
    for r in R.values():
        d = jl(root(win) / 'runs' / f"{r['run']}.json", {}) or {}; S = d.get('songs') or []; out.append(dict(r, nm=fnm(win, r['wf'], r.get('nm')), old=int(bool((F.get(r['wf']) or {}).get('old'))), songs=S, cur=d.get('cur'), hz=d.get('hz'), tm=d.get('tm') or r.get('tm') or [], ctx=d.get('ctx'), dev=d.get('dev')))
    V = [x for x in FB.get('v') or [] if not rg or (x['b'] > rg[0] + 20 and x['a'] < rg[1] - 20)]      # 只測一段：只看這一段裡你按過的
    for x in V: (yes if x['v'] > 0 else no).append(x)            # 你按過 👍（真的在唱）／👎（不是）的時間；補標「這裡漏了」也算 👍
    alls = [(r['wf'], g) for r in out for g in r['songs'] if r.get('ok')]
    nf = len([r for r in out if r.get('ok')])
    cons = []                                                                   # 過半數方法都找到的歌（還沒聽過之前，先拿它當答案）
    for w, g in alls:
        if not any(same(g, c) for c in cons) and len({x for x, h in alls if same(g, h)}) * 2 > nf: cons.append(g)
    gt = [float(x['full']) for r in out for x in r['tm'] if x['s'] == 'get' and tuple(int(z) for z in (r.get('ver') or '0').split('.')) >= (1, 1, 0)]
    for r in out:
        for x in r['tm']:                                                       # 以前那次卡住的「拿聲音」：換成修好以後量到的（還沒量就用半小時 10 秒估），不然沒辦法比
            if x['s'] == 'get' and tuple(int(z) for z in (r.get('ver') or '0').split('.')) < (1, 1, 0): x['full'] = gt[-1] if gt else round(0.006 * float(x.get('n') or 0), 1)
        S = r['songs']; hit = 0; miss = 0; bad = 0
        for g in S:
            g['fb'] = 1 if any(same(g, y) for y in yes) else (-1 if any(same(g, y) for y in no) else 0); g['ag'] = len({w for w, h in alls if w != r['wf'] and same(g, h)})   # 有幾種別的方法也找到這一首
        if not r.get('ok'): continue
        hit = sum(1 for y in yes if any(same(g, y) for g in S)); miss = len(yes) - hit; bad = sum(1 for g in S if g['fb'] < 0); nm = sum(1 for g in S if g.get('ok') == 2)
        full = sum(float(x.get('full') or 0) for x in r['tm']); r['full'] = round(full, 1); r['spd'] = round((r.get('aud') or r.get('dur') or 0) / max(1, full), 1); r['st'] = {'n': len(S), 'nm': nm, 'hit': hit, 'miss': miss, 'bad': bad, 'ag': sum(1 for g in S if nf > 1 and g['ag'] >= (nf - 1) / 2)}
        if len(yes) + len(no) >= 3: pr = (hit + 1) / (hit + bad + 1); rc = (hit + 0.5) / (len(yes) + 0.5) if yes else 1.0; ac = 2 * pr * rc / (pr + rc); how = 'you'
        elif nf > 1: pr = sum(1 for g in S if any(same(g, c) for c in cons)) / max(1, len(S)); rc = sum(1 for c in cons if any(same(g, c) for g in S)) / max(1, len(cons)); ac = 2 * pr * rc / max(1e-6, pr + rc); how = 'vote'
        else: ac = 0.5; how = 'vote'                                                  # 還沒聽過 → 先看跟別的方法一不一致
        r['ac'] = round(ac * 100); r['how'] = how; r['nmr'] = round(100 * nm / max(1, len(S)))
    ok = [r for r in out if r.get('ok')]; mxs = max([r['spd'] for r in ok] or [1])
    for r in ok: r['sc'] = round(0.65 * r['ac'] + 0.2 * r['nmr'] + 15 * (r['spd'] / mxs) ** 0.5) if r['songs'] else 0
    od = list(F); out.sort(key=lambda r: od.index(r['wf']) if r['wf'] in od else 999)
    P, kind = parts_of(win, sid); u = (win._web_db('SELECT username FROM sessions WHERE id=?', (sid,)) or [['']])[0][0]
    return {'ok': True, 'sid': sid, 'u': u, 'nm': (getattr(win, 'streamer_names', {}) or {}).get(u, u), 'kind': kind, 'parts': [{**p, 'yt': (re.search(r'(?:v=|youtu\.be/)([\w-]{11})', p.get('yt') or '') or [0, ''])[1]} for p in P], 'R': out, 'marks': [x for x in V if x.get('mk')], 'rg': rg, 'rgs': [list(x) for x in sorted({rec_rg(r) for r in index(win) if r['sid'] == sid and r.get('rg')})]}


def cards(win, u):
    """這位主播的歌曲卡片牆：每一場拿綜合分數最高的那次結果（按過 👎 的不放）."""
    S = sorted({(r['sid'], rec_rg(r) or ()) for r in index(win) if r['u'] == u and r['ok']}, key=lambda x: (-x[0], x[1]))[:60]; o = []
    for sid, rg in S:                                                           # 整場的排前面；只測一段的，同一首不重複放
        X = results(win, sid, rg or None); ok = [r for r in X['R'] if r.get('ok') and r['songs']]
        if not ok: continue
        r = max(ok, key=lambda r: r.get('sc', 0)); sa = str((win._web_db('SELECT started_at FROM sessions WHERE id=?', (sid,)) or [['']])[0][0])[:16].replace('T', ' ')
        for i, g in enumerate(r['songs']):
            if g['fb'] >= 0 and not any(y['sid'] == sid and same(g, y) for y in o): o.append({k: g.get(k) for k in ('a', 'v', 'b', 'nm', 'art', 'ok', 'who', 'bg', 'fb')} | {'sid': sid, 'sa': sa, 'run': r['run'], 'i': i, 'wf': r['nm']})
    return {'ok': True, 'u': u, 'L': o}


# ---------------- 佔住 3060：別的工作先停 ----------------
def hold_on(win, sec=200):
    s = L(win); was = time.time() < s['hold']; s['hold'] = time.time() + sec
    if not was or time.time() - s.get('hsent', 0) > 90:
        s['hsent'] = time.time()
        def go():
            try: r = win._hlp_http('helper/labhold', data={'sec': int(sec) + 60}, timeout=8); s['hr'] = str(r.get('message') or '')
            except Exception: s['hr'] = '小幫手沒開（沒關係，實驗室自己跑）'
        if win._hlp_base(): threading.Thread(target=go, daemon=True).start()
    if not was:
        try: win._wd_log('🎤 唱歌實驗室開始用 3060：精華／AI／字幕先不交給 3060（1060 自己的照常）')
        except Exception: pass


def hold_off(win):
    s = L(win)
    if not s.get('hsent'): return
    s['hold'] = 0.0; s['hsent'] = 0; win.__dict__.pop('_hlp_pc', None)
    def go():
        try: win._hlp_http('helper/labhold', data={'sec': 0}, timeout=8)
        except Exception: pass
    if win._hlp_base(): threading.Thread(target=go, daemon=True).start()
    try: win._wd_log('🎤 唱歌實驗室用完 3060 了：別的工作照常交給它')
    except Exception: pass


def q_save(win): s = L(win); js(root(win) / 'queue.json', {'q': s['q'], 'cur': s['cur']['job'] if s['cur'] else None})


def start(win, d):
    sid = int(d.get('sid') or 0); F = {f['id']: f for f in flows(win)}; W = [F[w] for w in (d.get('wfs') or []) if w in F]
    if not sid or not W: return {'ok': False, 'message': '先選場次和至少一種工作流'}
    P, kind = parts_of(win, sid)
    if not P: return {'ok': False, 'message': '這場本機沒有 MP4，YouTube 上也沒有'}
    rg = rg_of(d); P = clip(P, rg)
    if not P: return {'ok': False, 'message': '你選的這一段沒有錄到影片，換一段'}
    r = win._web_db('SELECT username, started_at, ended_at FROM sessions WHERE id=?', (sid,))
    if not r: return {'ok': False, 'message': '找不到這場'}
    from datetime import datetime
    try: dur = (datetime.fromisoformat(str(r[0][2])) - datetime.fromisoformat(str(r[0][1]))).total_seconds()
    except Exception: dur = 0
    dur = rg[1] - rg[0] if rg else max([dur] + [p['a'] + p['dur'] for p in P]); n = 0; s = L(win)
    with s['lk']:
        for f in W:
            if any(j['sid'] == sid and j['wf']['id'] == f['id'] and rec_rg(j) == rg for j in s['q'] + ([s['cur']['job']] if s['cur'] else [])): continue
            if s['cur'] and s['cur']['job'].get('auto'): s['cur']['stop'] = 1       # 手動測試優先：自動的先讓（之後會重做）
            s['q'].append({'run': time.strftime('%m%d%H%M%S') + os.urandom(2).hex(), 'sid': sid, 'u': r[0][0], 'wf': {k: v for k, v in f.items() if k != 'sys'}, 'parts': [{k: v for k, v in p.items() if k != 'yt'} for p in P], 'dur': round(dur + (2 if rg else 60), 1), 'rg': rg, 'o': {'min': int(d.get('min') or 40), 'gap': 45}, 'est': est(win, f, dur), 't': round(time.time())}); n += 1
        q_save(win)
    hold_on(win)
    if time.time() - s['agt'] > 20: return {'ok': True, 'n': n, 'message': f'排好 {n} 種。3060 的工人還沒連上，按「▶ 啟動 3060」', 'need': 1}
    return {'ok': True, 'n': n, 'message': f'排好 {n} 種，3060 馬上開始'}


def stop(win, run):
    s = L(win)
    with s['lk']:
        n = len(s['q']); s['q'] = [] if run == '*' else [j for j in s['q'] if j['run'] != run]; q_save(win)
        if s['cur'] and run in ('*', s['cur']['job']['run']):
            s['cur']['stop'] = 1
            if time.time() - s['agt'] > 25: s['cur'] = None; q_save(win)            # 工人不在：直接收掉
        if not s['q'] and (not s['cur'] or s['cur'].get('stop')): hold_off(win)
    return {'ok': True, 'message': '停了' if run == '*' else '拿掉了'}


def _lab_fin(win, s, j, d): s['dl_fin'] = threading.Thread(target=lambda: _lab(win, LABK[j['kind']]).fin(win, j, d), name='TikLiveDLabFin', daemon=True); s['dl_fin'].start()


def finish(win, d, who='3060'):
    s = L(win); run = str(d.get('run') or '')
    if not re.fullmatch(r'[0-9a-f]{6,24}', run): return {'ok': True}
    with s['lk']:                                                               # 🧪 實驗室那條線做的（3060、4080）
        b = slot(s, who); c = b.get('cur')
        if c and c['job']['run'] == run:
            if s.get('dl_fin') and s['dl_fin'].is_alive(): return {'ok': False}  # 另一台的結果正在存：等一下再送一次
            wy = str((d.get('res') or {}).get('why') or ''); b['cur'] = None; b['nx'] = time.time() + 45 if who == '4080' and wy and wy != 'stop' else 0; _lab_fin(win, s, c['job'], d); return {'ok': True}      # 4080 說手上還有工作：45 秒後再問
    if who == '4080':                                                           # V1.6.45 4080 聽完的
        q = s4(s); c = q['cur']
        if not c or c['job']['run'] != run: return {'ok': True}
        q['cur'] = None
        if d.get('ok') or d.get('stopped'): q['bad'] = 0; auto_finish(win, c['job'], d, '4080'); return {'ok': True}
        q['bad'] += 1; er = str(d.get('err') or '')[:120]; a_mark(win, c['job']['sid'], st='wait', u=c['job']['u'], nx=time.time() + 600)      # 不算這一場失敗：換 3060 再聽一次
        if q['bad'] >= 2: q['bad'] = 0; q['off'] = time.time() + 6 * 3600
        win._jh_log(f"🎤 4080 聽唱歌沒成功：{er}" + ('；連續兩次，六小時內先由 3060 聽' if q['off'] > time.time() else '')); return {'ok': True}
    with s['lk']:
        c = s['cur']; j = c['job'] if c and c['job']['run'] == run else None
        if any(r['run'] == run for r in index(win)): s['cur'] = None if j else c; q_save(win); return {'ok': True}
        if j is None: return {'ok': True}
        if j.get('kind') in LABK and s.get('dl_fin') and s['dl_fin'].is_alive(): return {'ok': False}      # 4080 的結果正在存：工人等一下會再送一次
        s['cur'] = None; q_save(win)
        if j.get('kind') in LABK: s['dl_s'] = float(s.get('dl_s') or 0) + max(0.0, time.time() - c['t']); _lab_fin(win, s, j, d); return {'ok': True}      # 🧪 實驗室
        if j.get('auto'): auto_finish(win, j, d); return {'ok': True}
        res = d.get('res') or {}; e = sum(x[2] for x in j['est']); tm = res.get('tm') or d.get('tm') or []
        rg = rec_rg(j)
        if rg:
            for g in res.get('songs') or []:
                for k in ('a', 'b', 'v', 'off'):
                    if g.get(k) is not None: g[k] = round(g[k] + rg[0], 1)
                g['b'] = min(g['b'], rg[1]); g['tx'] = [[round(t + rg[0], 1), x] for t, x in g.get('tx') or []]
        r = {'run': run, 'old': int(bool(j['wf'].get('old'))), 'rg': rg, 'sid': j['sid'], 'u': j['u'], 'wf': j['wf']['id'], 'nm': j['wf']['nm'], 'w': j['wf'], 't': round(time.time()), 'ok': bool(d.get('ok')), 'err': str(d.get('err') or '')[:300], 'sec': res.get('sec') or round(sum(x['sec'] for x in tm), 1), 'est': round(e, 1), 'dur': res.get('dur') or j['dur'], 'aud': res.get('aud') or 0, 'n': len(res.get('songs') or []), 'ver': res.get('ver', '')}
        if d.get('stopped'): s['msg'] = f"停掉了：{j['wf']['nm']}"
        else:
            if not r['ok']: r['tm'] = tm
            old = [x for x in index(win) if x['sid'] == j['sid'] and x['wf'] == j['wf']['id'] and rec_rg(x) == rg]
            for x in old[:-2]: index(win).remove(x); (root(win) / 'runs' / f"{x['run']}.json").unlink(missing_ok=True)                 # 同一場同一種留最近 3 次
            if res: js(root(win) / 'runs' / f'{run}.json', res)
            index(win).append(r); idx_save(win); s['msg'] = f"{fnm(win, j['wf']['id'], j['wf']['nm'])}：" + (f"{r['n']} 首，花 {r['sec'] / 60:.1f} 分鐘（估 {e / 60:.1f}）" if r['ok'] else '✖ ' + r['err'])
            kp = (res.get('ctx') or {}).get('keep')
            if kp: rates(win).setdefault('_keep', []).append(kp); rates(win)['_keep'] = rates(win)['_keep'][-20:]
            if tm: learn(win, tm, r['aud'] or r['dur'], res.get('songs') if r['ok'] else None)
            d1 = '、'.join(f"{core()['ns']['STEP_NM'].get(x['s'], x['s'])} {x['sec']:.0f}{'（用之前的）' if x.get('c') else ''}{'/' + x['dev'] if x.get('dev') else ''}" for x in tm); d2 = (res.get('ctx') or {}).get('par')
            try: win._wd_log(f"🎤 唱歌實驗室 #{j['sid']} {s['msg']}｜{d1}" + (f"｜同時做 {d2}" if d2 else ''))
            except Exception: pass
        if not s['q']: s['hold'] = min(s['hold'], time.time() + 25)
    return {'ok': True}


# ---------------- 3060 工人來問（標頭 X-Lab-Key）----------------
def key4(win):
    """4080 的工人用另一把鑰匙：1060 才分得出是哪一台來問的."""
    c = cfg(win)
    with _CL:
        if not re.fullmatch(r'[0-9a-f]{48}', str(c.get('key4') or '')): c['key4'] = os.urandom(24).hex(); cfg_save(win)
    return c['key4']


def key_ok(win, sock):
    """鑰匙對 → 是哪一台（'3060'／'4080'）；不對 → ''."""
    k = str((getattr(sock, '_hdr', {}) or {}).get('x-lab-key', '') or '')
    if len(k) != 48: return ''
    return '3060' if hmac.compare_digest(k, cfg(win)['key']) else '4080' if cfg(win).get('key4') and hmac.compare_digest(k, cfg(win)['key4']) else ''


# ---------------- 🧪 實驗室共用的規矩（使用者 12/27 03:59～04:01）----------------
# 「只要是實驗室的，以後可能還有其他實驗室，都用一樣的方法：插隊，但是不去動現在的工作，排在它後面」「4080 有開，就 3060 加 4080 一起分」
# 04:36 改成：「即使到九十趴了也都不要等，直接插隊、直接做」→ 3060：實驗室自己一條線，跟聽唱歌同時跑（不用等、也不用把它砍掉）；4080：手上那件停在原地，實驗室做完接著做
# 新的實驗室：寫一個模組，有 nxt(win, who, fly)、need(win)、fin(win, j, d)，加進 LABS 和 LABK 就好
LABS = ('songcut', 'dancelab')                                                  # 先問誰
LABK = {'sgp': 'songcut', 'sga': 'songcut', 'sgr': 'songcut', 'sgl': 'songcut', 'sgw': 'songcut', 'sgv': 'songcut', 'dfp': 'dancelab', 'dgrp': 'dancelab', 'dal': 'dancelab'}      # 工作種類 → 哪個實驗室


def _lab(win, n): return G(win)['_side_module'](n)


def lab_need(win):
    for n in LABS:
        try:
            if _lab(win, n).need(win): return n
        except Exception: pass
    return ''


def slot(s, who):
    """實驗室的線：3060 一條（跟聽唱歌同時跑）、4080 一條."""
    return s.setdefault('lab3' if who == '3060' else 'b', {'cur': None, 'agt': 0.0, 'lt': 0.0})


def lab_runs(win):
    """現在在做的實驗室工作 [(哪一台, 手上這件)]."""
    s = L(win); return [(w, c) for w, c in (('3060', slot(s, '3060').get('cur')), ('4080', slot(s, '4080').get('cur')), ('3060', s.get('cur'))) if c and c['job'].get('kind') in LABK]


def lab_on(win):
    """有沒有哪一台的實驗室那條線連著."""
    s = L(win); now = time.time(); return [w for w in ('3060', '4080') if now - float(slot(s, w).get('lt') or 0) < 25]


def lab_nxt(win, s, who):
    """下一件實驗室的工作. 別條線手上正在做的不會再派一次."""
    if s.get('dl_fin') and s['dl_fin'].is_alive(): return None                   # 上一批的結果還在存：等一下
    fly = [c['job'] for _w, c in lab_runs(win)]
    for n in LABS:
        try: j = _lab(win, n).nxt(win, who, fly)
        except Exception as e: s['dlerr'] = type(e).__name__; continue
        if j: j['who'] = who; return j
    return None


def frac(c):
    """手上這件做到幾成（0～1），照每一步估的時間算."""
    E = [float(x[2]) for x in c['job'].get('est') or []] or [1.0]; k = max(0, min(len(E) - 1, int(c.get('k') or 0))) if int(c.get('k') or 0) >= 0 else 0; return (sum(E[:k]) + E[k] * max(0.0, min(1.0, float(c.get('f') or 0)))) / max(1e-6, sum(E))


def lab_wait(win):
    """頁面上寫：現在在等什麼."""
    s = L(win); c = s.get('cur')
    if lab_on(win) or not c or c['job'].get('kind') in LABK: return '馬上開始'
    if c.get('stop'): return '3060 手上的先停下來換新版，換好馬上開始'
    return f'排在下一個：3060 正在聽唱歌（{100 * frac(c):.0f}%），聽完這一場就輪到這裡'


def lab_yield(win, s, c, now):
    """（備用）實驗室那條線沒連上的時候：聽唱歌先停、排到實驗室後面. 20 分鐘內不會停第二次."""
    if lab_on(win) or not c['job'].get('auto') or c['job'].get('kind') or c.get('stop') or now - float(s.get('yl_t') or 0) < 1200: return      # V1.6.26 實驗室自己有一條線：同時跑，不用停
    if not lab_need(win): return
    c['stop'] = 1; c['job']['yl'] = 1; s['yl_t'] = now; s['msg'] = '聽唱歌先停，讓實驗室先做'


def poll_lab(win, d, who):
    """實驗室那條線來問（3060、4080 都一樣）：只給實驗室的工作."""
    s = L(win); C = core(); now = time.time(); b = slot(s, who)
    with s['lk']:
        st = d.get('st') or {}; b['lt'] = now; c = b.get('cur'); o = {'ok': True, 'fast': int(now - s.get('seen', 0) < 60)}
        if c:
            if st.get('run') == c['job']['run']:
                c.update(seen=now, f=st.get('f'), msg=st.get('msg'))
                if c.get('stop'): o['stop'] = c['job']['run']
            elif st.get('idle') and now - c['seen'] > 25: b['cur'] = None        # 工人重開過、這件不見了：之後再派一次
        elif st.get('idle') and d.get('sha') == C['sha'] and now >= float(b.get('nx') or 0):
            j = lab_nxt(win, s, who)
            if j: b['cur'] = {'job': j, 't': now, 'seen': now, 'k': -1, 'f': 0, 'msg': '交給 ' + who}; o['job'] = j
    return o


def s4(s): return s.setdefault('sg4', {'cur': None, 'bad': 0, 'off': 0.0})


def s4_ok(win):
    """V1.6.45 4080 可以幫忙聽唱歌嗎（使用者 12/28：「四零八零 CPU 永遠都是五趴十趴，它能不能多轉一點」「看四零八零沒什麼在跑」）. 只拿聲音檔（很小），在公司也傳得過去."""
    s = L(win); H = G(win)['_side_module']('hlp2')
    try: return time.time() >= s4(s)['off'] and H.on(win) and not G(win)['_side_module']('sched').off(H.P(win), 'sing') and H.P(win)._hlp_ping() is not None
    except Exception: return False


def s4_live(win):
    """4080 的工人連著、而且可以聽 → 這台還有檔案的都給它，3060 省下 CPU."""
    s = L(win); return time.time() - float(slot(s, '4080').get('agt') or 0) < 60 and s4_ok(win)


def poll4(win, d):
    """4080 的工人主線來問：換新版、收結果；V1.6.45 沒有實驗室要用的時候，聽唱歌."""
    s = L(win); C = core(); now = time.time(); b = slot(s, '4080'); q = s4(s); st = d.get('st') or {}; o4 = {}; ok4 = s4_ok(win)
    with s['lk']:
        c = q['cur']
        if c:
            if st.get('run') == c['job']['run']:
                c.update(seen=now, k=int(st.get('k') or 0), f=st.get('f'), msg=st.get('msg'))
                if d.get('sha') and d['sha'] != C['sha'] or not ok4 and not G(win)['_side_module']('hlp2').on(win): c['stop'] = 1
                if c.get('stop'): o4['stop'] = c['job']['run']
            elif st.get('idle') and now - c['seen'] > 40: q['cur'] = None
    if not d.get('bye') and not q['cur'] and ok4 and st.get('idle') and d.get('sha') == C['sha'] and not lab_need(win) and not b.get('cur'):
        try: j = auto_next(win, {int(s['cur']['job']['sid'])} if s['cur'] else set(), 'lo', '4080')
        except Exception as e: j = None; s['aerr'] = f'{type(e).__name__}: {e}'[:160]
        if j: q['cur'] = {'job': j, 't': now, 'seen': now, 'k': -1, 'f': 0}; o4['job'] = dict(j, models=cfg(win).get('models') or {})
    with s['lk']:
        if d.get('bye'): b['agt'] = 0; return {'ok': True}
        b['ag'] = {k: d.get(k) for k in ('v', 'rt', 'host', 'gpu', 'free', 'log')}; b['agt'] = now
        return {'ok': True, 'core': C['sha'], 'sig': hmac.new(key4(win).encode(), C['b'], hashlib.sha256).hexdigest(), 'fast': int(now - s.get('seen', 0) < 60), **o4}


def start4(win):
    """有實驗室的工作、4080 有開 → 請它也開工人（沒裝會自己裝一次）."""
    s = L(win); b = slot(s, '4080'); now = time.time(); H = G(win)['_side_module']('hlp2')
    if now - float(b.get('agt') or 0) < 60 or now - float(b.get('as_t') or 0) < 600 or not H.on(win): return
    p = H.P(win)
    if p._hlp_ping() is None: return
    b['as_t'] = now
    try: r = p._hlp_http('helper/labrun', data={'hubs': hubs(win), 'key': key4(win), 'two': 1, 'stuck': int(bool(b.get('agt')) and now - float(b['agt']) > 900)}, timeout=25)
    except Exception as e: r = {'message': type(e).__name__}
    try: win._jh_log('🧪 實驗室要用 → 也請 4080 幫忙：' + str(r.get('message') or '')[:100])
    except Exception: pass


def poll(win, d):
    s = L(win); C = core(); now = time.time(); au = False
    with s['lk']:
        if d.get('bye'): s['agt'] = 0; return {'ok': True}
        st = d.get('st') or {}; s['ag'] = {k: d.get(k) for k in ('v', 'rt', 'host', 'gpu', 'free', 'models', 'wh', 'log')}; s['ag']['st'] = st; s['agt'] = now
        if d.get('lyr'): s['lyr'] = {'t': round(now), 'L': d['lyr']}
        o = {'ok': True, 'core': C['sha'], 'sig': hmac.new(cfg(win)['key'].encode(), C['b'], hashlib.sha256).hexdigest(), 'fast': int(now - s.get('seen', 0) < 60)}
        J0 = s['cur']['job'] if s['cur'] else None
        if s['cmd'] and (not st.get('boot') or s['cmd']['op'] == 'quit'): o['cmd'] = s['cmd']; s['cmd'] = None
        c = s['cur']
        if c:
            if st.get('run') == c['job']['run']:
                c['seen'] = now; k = int(st.get('k') or 0)
                if k != c.get('k'): c.setdefault('kt', {})[str(k)] = now; c['k'] = k
                c['f'] = st.get('f'); c['msg'] = st.get('msg')
                if c['job'].get('auto') and d.get('sha') and d['sha'] != C['sha'] and not c.get('stop'): c['stop'] = 1; s['msg'] = '有新版：自動的先停，換好再做'      # V1.5.81 工人要閒著才會換新版；一場要跑很久，修好的上限一直用不到（使用者 12/25 23:59：關了還是 73%）
                lab_yield(win, s, c, now)                                         # 🧪 V1.6.25
                if c.get('stop'): o['stop'] = c['job']['run']
            elif st.get('idle') and now - c['seen'] > 25:                          # 工人重開過、這個工作不見了 → 再排一次（最多 1 次）
                s['cur'] = None
                if not c.get('stop') and not c['job'].get('re') and not c['job'].get('auto'): c['job']['re'] = 1; s['q'].insert(0, c['job'])
                q_save(win)
        if not s['cur'] and s['q'] and st.get('idle') and d.get('sha') == C['sha'] and not o.get('cmd'):
            j = s['q'].pop(0); s['cur'] = {'job': j, 't': now, 'seen': now, 'k': -1, 'f': 0, 'msg': '交給 3060'}; q_save(win); o['job'] = dict(j, models=cfg(win).get('models') or {})
        elif not s['cur'] and not s['q'] and not J0 and st.get('idle') and d.get('sha') == C['sha'] and not o.get('cmd') and not (s.get('keep') and s['keep'] > now):
            try: j = _turn_lab(win, s); au = not j                                 # 🎤 沒有手動測試的時候：做勾了唱歌的主播（跟跳舞並排，不叫別的停）
            except Exception as e: j = None; s['aerr'] = f'{type(e).__name__}: {e}'[:160]
            if j: s['cur'] = {'job': j, 't': now, 'seen': now, 'k': -1, 'f': 0, 'msg': '交給 3060'}; q_save(win); o['job'] = dict(j, models=cfg(win).get('models') or {})
    if au and s.setdefault('alk', threading.Lock()).acquire(False):                # 找下一場要查硬碟、資料庫（可能好幾秒）：不要佔著鎖，也不要好幾條一起找（1060 01/02：來問的排到 104 條）
        try:
            j = _turn_auto(win, s)
            with s['lk']:
                q4 = s4(s)['cur']
                if j and not s['cur'] and not s['q'] and not (q4 and q4['job'].get('sid') == j['sid']): s['cur'] = {'job': j, 't': time.time(), 'seen': time.time(), 'k': -1, 'f': 0, 'msg': '交給 3060'}; q_save(win); o['job'] = dict(j, models=cfg(win).get('models') or {})
        except Exception as e: s['aerr'] = f'{type(e).__name__}: {e}'[:160]
        finally: s['alk'].release()
    if s['q'] or (s['cur'] and not s['cur']['job'].get('auto')): hold_on(win)
    elif s.get('keep') and s['keep'] > now: hold_on(win)
    return o


def _dl(win): return G(win)['_side_module']('dancelab')


def _turn(win, s): return _turn_lab(win, s) or _turn_auto(win, s)


def _turn_lab(win, s):
    """3060 主線閒著：下一場唱歌. 實驗室自己有一條線（V1.6.26）；那條線沒連上（不應該發生）才從這裡派."""
    if s.get('dl_fin') and s['dl_fin'].is_alive(): return None
    if '3060' not in lab_on(win):
        return lab_nxt(win, s, '3060')
    return None


def _turn_auto(win, s):
    """下一場要聽唱歌的."""
    if s.get('dl_fin') and s['dl_fin'].is_alive(): return None
    q = s4(s)['cur']; sk = {int(q['job']['sid'])} if q else set()
    if s4_live(win) and not G(win)['_side_module']('sched')._force(win, G(win)['_side_module']('sched').cfg(win), 'TikLive/sing@3060'): return auto_next(win, sk, 'yt')      # V1.6.45 4080 在聽：這台有檔案的都給它；只剩 YouTube 上的 3060 自己來（那個網址只有家裡能用）
    return auto_next(win, sk)


def state(win):
    s = L(win); now = time.time(); s['seen'] = now; c = s['cur']; on = now - s['agt'] < 25
    if not s['cur'] and not s['q'] and s['hold'] and now >= s['hold']: hold_off(win)
    cu = None
    if c:
        j = c['job']; E = j['est']; k = max(0, c.get('k', 0)); f = float(c.get('f') or 0); el = now - c['t']; left = 0
        for i, x in enumerate(E):
            if i < k: continue
            if i == k:
                kt = c.get('kt', {}).get(str(k), now); g = now - kt; a = x[2] * (1 - f); b = g / f * (1 - f) if f > 0.08 and g > 3 else a; left += b * min(1, f * 2) + a * (1 - min(1, f * 2))
            else: left += x[2]
        cu = {'run': j['run'], 'rg': j.get('rg'), 'sid': j['sid'], 'u': j['u'], 'auto': int(bool(j.get('auto'))), 'wf': j['wf']['id'], 'nm': fnm(win, j['wf']['id'], j['wf']['nm']), 'k': k, 'f': f, 'msg': c.get('msg'), 'el': round(el), 'left': round(left), 'est': E, 'stop': c.get('stop'), 'lost': now - c['seen'] > 20}
    a = s['ag'] or {}
    return {'ok': True, 'now': round(now), 'on': on, 'ag': {k: a.get(k) for k in ('v', 'rt', 'host', 'gpu', 'free', 'models', 'wh')} if a else None, 'log': (a.get('log') or [])[-8:], 'cur': cu, 'q': [{'run': j['run'], 'rg': j.get('rg'), 'sid': j['sid'], 'u': j['u'], 'wf': j['wf']['id'], 'nm': fnm(win, j['wf']['id'], j['wf']['nm']), 'est': round(sum(x[2] for x in j['est']))} for j in s['q']],
            'hold': max(0, round(s['hold'] - now)), 'hr': s.get('hr', ''), 'keep': bool(s.get('keep') and s['keep'] > now), 'msg': s['msg'], 'nrun': len(index(win)), 'lyr': s['lyr'], 'inst': s.get('inst'), 'hlp': bool(win._hlp_base())}


def hubs(win):
    o = []; port = int(win.cfg('phone.port'))
    for ip in win._hlp_lan_ips(): o.append(f'http://{ip}:{port}')
    h = getattr(win, '_ts_host', '') or ''; d = getattr(win, '_ts_dns', '') or ''
    if h: o.append(f'http://{h}:{port}')
    if d and getattr(win, '_ts_https', False): o.append(f'https://{d}')
    return o


def agent_op(win, d):
    s = L(win); op = str(d.get('op') or '')
    if op == 'start':
        s['quit_t'] = 0
        try: r = win._hlp_http('helper/labrun', data={'hubs': hubs(win), 'key': cfg(win)['key'], 'stuck': int(bool(d.get('stuck')))}, timeout=25)
        except Exception as e: return {'ok': False, 'message': '連不到 3060 的小幫手（' + win._hlp_err_text(e) + '）。第一次要先開著小幫手讓它裝好；裝過以後，也可以在 3060 桌面點「TikLive 唱歌實驗室」。'}
        return r
    if op == 'quit': s['quit_t'] = time.time(); s['cmd'] = {'op': 'quit'}; return {'ok': True, 'message': '叫 3060 的工人結束（要再用就按啟動）'}
    if op == 'lyr': s['cmd'] = {'op': 'lyr'}; s['lyr'] = None; return {'ok': True, 'message': '3060 在一個一個試歌詞網站，約 10～30 秒'}
    if op == 'clean': s['cmd'] = {'op': 'clean'}; return {'ok': True, 'message': '叫 3060 清暫存'}
    if op == 'keep':
        s['keep'] = time.time() + 12 * 3600 if d.get('on') else 0
        if d.get('on'): hold_on(win)
        elif not s['cur'] and not s['q']: hold_off(win)
        return {'ok': True, 'message': '3060 保留給實驗室（12 小時）' if d.get('on') else '不保留了，別的工作照常交給 3060'}
    return {'ok': False, 'message': '不認得'}


def inst_state(win):
    try: r = win._hlp_http('helper/labst', timeout=6); return {'ok': True, 'h': r}
    except Exception as e: return {'ok': False, 'message': win._hlp_err_text(e)}


# ---------------- 3060 小幫手這邊：安裝、啟動工人、讓出顯示卡 ----------------
def a_dir(win): return Path(G(win)['PACKAGE_ROOT']) / 'tools' / 'sing'


def a_exe(win):
    p = a_dir(win) / 'tlm_sing' / ('tlm_sing.exe' if os.name == 'nt' else 'tlm_sing'); return p if p.exists() else None


def a_ver(win):
    try: return tuple(int(x) for x in (a_dir(win) / 'tlm_sing' / 'ver.txt').read_text().strip().split('.'))
    except Exception: return (0,)


def a_kill(win, names, d0=None):
    """只關 TikLive 自己資料夾裡開的（V1.5.42：SortCut 也有同名的 tlm_aifast.exe，不能照名字全關）."""
    if os.name != 'nt': return
    d0 = d0 or a_dir(win) / 'tlm_sing'
    d = str(d0).replace("'", "''").rstrip('\\') + '\\'; ns = ','.join(f"'{n}'" for n in names)
    try: subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', f"Get-Process -Name {ns} -ErrorAction SilentlyContinue | Where-Object {{ $_.Path -and $_.Path.StartsWith('{d}', 'OrdinalIgnoreCase') }} | Stop-Process -Force"], capture_output=True, timeout=60, creationflags=0x08000000)
    except Exception: pass
    time.sleep(1.5)


def a_alive():
    if os.name != 'nt': return False
    try: r = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq tlm_sing.exe', '/NH'], capture_output=True, timeout=15, creationflags=0x08000000); return b'tlm_sing.exe' in r.stdout
    except Exception: return False


def a_state(win):
    s = win.__dict__.setdefault('_slab_a', {'inst': '', 'msg': '', 'pct': 0}); return {'ok': True, 'inst': s['inst'], 'msg': s['msg'], 'pct': s['pct'], 'have': bool(a_exe(win)), 'ver': '.'.join(map(str, a_ver(win))), 'alive': a_alive()}


def a_hold(win, sec):
    """1060 說實驗室要用這台：正在跑的精華／AI／字幕丟掉（1060 之後會重排），這段時間不收新的."""
    H = win.__dict__.setdefault('_slab_a', {'inst': '', 'msg': '', 'pct': 0}); GP = G(win)['_side_module']('gpus'); ut = time.time() + max(0, min(3600, int(sec or 0))) if sec else 0; n = 0
    H['g2'] = ut if sec and GP.two(win) and any(c['nm'] != win._hlp_nm() and GP.raw(win, c['nm']) > 0 for c in GP.good(win)) else 0      # V1.6.43 兩張卡：原本那張整張給實驗室，看跳舞的 AI 換到另一張接著做，不用全部丟掉
    H['hold'] = 0 if H['g2'] else ut
    if sec:
        Jx = win.__dict__.get('_hlp_j') or {}
        for k, x in list(Jx.items()):
            if x.get('st') in ('run', 'wait') and (not H['g2'] or x.get('kind') == 'emb'):
                win._hlp_cancel(k); x['st'] = 'err'; x['msg'] = '讓給唱歌實驗室（之後重跑）'; Jx.pop(k, None); n += 1
        if n:
            try: win._wd_log(f'🎤 唱歌實驗室要用顯示卡：停掉 {n} 件（1060 之後會重排）')
            except Exception: pass
    return {'ok': True, 'n': n, 'message': f'3060 讓出來了（停掉 {n} 件）' if sec else '恢復'}


def a_held(win): return time.time() < float((win.__dict__.get('_slab_a') or {}).get('hold') or 0)


def a_run(win, d):
    """寫好設定 → 沒裝就下載 → 開工人（跟小幫手分開的程式；V1.5.80 小幫手關掉，自動的就先停）."""
    H = [str(x) for x in (d.get('hubs') or []) if re.fullmatch(r'https?://[\w.\-]+(:\d{1,5})?', str(x))][:6]; key = str(d.get('key') or '')
    if not H or not re.fullmatch(r'[0-9a-f]{48}', key): return {'ok': False, 'message': '1060 給的資料不對'}
    g = G(win); s = win.__dict__.setdefault('_slab_a', {'inst': '', 'msg': '', 'pct': 0})
    if s['inst'] == 'run': return {'ok': True, 'message': '還在安裝：' + s['msg'], 'inst': 1}
    try: base = win._hlp_jdir().parent if win._hlp_cfg().get('stage') else Path(g['PACKAGE_ROOT']) / '_DB_SSD'
    except Exception: base = Path(g['PACKAGE_ROOT']) / '_DB_SSD'
    data = base / 'singlab_3060'; data.mkdir(parents=True, exist_ok=True); D = a_dir(win); D.mkdir(parents=True, exist_ok=True); wh = {}
    try: ex = g['_stt_exe_cuda']() or g['_stt_exe'](); md = g['_stt_model_path'](win._stt_cfg()['model']); wh = {'exe': str(ex), 'model': str(md)} if ex and Path(md).exists() else {}
    except Exception: pass
    js(D / 'agent.json', {'hubs': H, 'key': key, 'data': str(data), 'ff': str(ff_of(win) or 'ffmpeg'), 'wh': wh, 'two': int(bool(d.get('two')))}); s['two'] = int(bool(d.get('two')))
    def launch():
        ex = a_exe(win)
        if a_alive():
            if not int(d.get('stuck') or 0): return '工人已經在跑了'
            a_kill(win, ['tlm_sing'])      # V1.5.39 開著但 15 分鐘沒跟 1060 講過話＝卡住了 → 關掉重開（做到一半的會重排）
        fl = 0x00000008 | 0x00000200
        for f in (fl | 0x01000000, fl):
            try: subprocess.Popen([str(ex), 'agent', str(D / 'agent.json')], cwd=str(ex.parent), creationflags=f if os.name == 'nt' else 0, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); break
            except Exception as e: er = e
        else: raise RuntimeError(f'打不開：{er}')
        try:                                                                    # 桌面放一個捷徑：小幫手沒開也能啟動
            dk = Path(os.environ.get('USERPROFILE') or Path.home()) / 'Desktop'; od = Path(os.environ.get('OneDrive') or 'x') / 'Desktop'; dk = od if od.exists() else dk
            if dk.exists(): (dk / 'TikLive 唱歌實驗室.cmd').write_text(f'@echo off\r\nchcp 65001 >nul\r\nstart "" /min "{ex}" agent "{D / "agent.json"}"\r\n', encoding='utf-8')
        except Exception: pass
        return '✔ 3060 的工人啟動了（小幫手關掉，它會跟著先停）'
    if a_exe(win) and a_ver(win) >= RT_WANT:
        try: m = launch(); s.update(msg=m, inst='ok'); return {'ok': True, 'message': m}
        except Exception as e: s.update(msg=str(e), inst='err'); return {'ok': False, 'message': str(e)}
    def run():
        import urllib.request, zipfile
        try:
            v = '.'.join(map(str, RT_WANT)); u = f'https://github.com/{RT_REPO}/releases/download/sing-v{v}/TikLive_Sing_V{v}.zip'; zp = D / '_dl.zip'; s.update(msg='下載執行環境…', pct=0)
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'TikLive'}), timeout=60, context=G(win)['_side_module']('vecs').tls()) as r, open(zp, 'wb') as f:
                n = int(r.headers.get('Content-Length') or 0); got = 0
                while True:
                    b = r.read(1 << 20)
                    if not b: break
                    f.write(b); got += len(b); s['pct'] = round(100 * got / max(1, n)); s['msg'] = f'下載執行環境 {got / 1e6:.0f}／{n / 1e6:.0f} MB'
            nd = D / '_new'; shutil.rmtree(nd, ignore_errors=True); s['msg'] = '解壓縮…'
            with zipfile.ZipFile(zp) as z:
                for m in z.namelist():
                    if m.startswith('/') or '..' in m.replace('\\', '/').split('/'): raise RuntimeError('壓縮檔內容怪怪的，不解')
                z.extractall(nd)
            zp.unlink()
            a_kill(win, ['tlm_sing', 'tlm_aifast'])
            shutil.rmtree(D / 'tlm_sing', ignore_errors=True); os.replace(nd / 'tlm_sing', D / 'tlm_sing'); shutil.rmtree(nd, ignore_errors=True); (D / 'tlm_sing' / 'ver.txt').write_text(v)
            s.update(msg=launch(), inst='ok', pct=100)
        except Exception as e: s.update(msg=f'沒裝成：{e}'[:200], inst='err')
        try: win._wd_log('🎤 唱歌實驗室工人：' + s['msg'])
        except Exception: pass
    s['inst'] = 'run'; s['msg'] = '準備下載'; threading.Thread(target=run, name='TikLiveLabInst', daemon=True).start()
    return {'ok': True, 'message': '3060 開始下載唱歌實驗室的執行環境（只要一次），好了會自己啟動', 'inst': 1}


# ---------------- 🎤 精彩：勾了「唱歌」的主播自動找（使用者 12/23：跟跳舞一模一樣的邏輯，用「⚡1 三種同時做」） ----------------
# 流程：排隊（最新的先 → 往回做還在電腦裡的 → YouTube 舊場次，跟跳舞共用同一個開關）→ 3060 聽 → 結果存 jh/sg2/場次.json → 1060 剪成一首一首（_jh_sing_round 每一輪來剪）→ 精彩裡的 🎤 歌曲卡
AUTO_WF = 'f1'


def a_done(win): return win._jh_load('sg2done', {})


def auto_cands(win, fresh=False):
    """[(sid, u, 'lo'／'yt', 下播時間)]；90 秒算一次."""
    s = L(win); c = s.get('acand'); A_VER[0] = str(G(win).get('APP_VERSION') or '')
    if c and not fresh and time.time() - c[0] < 90: D = a_done(win); return [x for x in c[1] if not a_skip(D.get(str(x[0])))]
    U = sorted(win._sg2_users() - win._jh_pz()); out = []; yt = {}
    if U:
        from datetime import datetime
        D = a_done(win); vi = win._vb_index() or {}; ytm = win._yt_linkmap() or {}; yon = win._jh_cfg().get('ai_yt', True) is not False and time.time() > float(s.get('yt_off') or 0); now = time.time()
        for sid, u, sa, ea, st in win._web_db(f"SELECT id, username, started_at, ended_at, status FROM sessions WHERE username COLLATE NOCASE IN ({','.join('?' * len(U))}) AND ended_at IS NOT NULL ORDER BY id DESC", tuple(U)) or []:
            sid = int(sid)
            if str(st or '').upper() in ('RUNNING', 'LIVE') or a_skip(D.get(str(sid))): continue
            try: te = datetime.fromisoformat(str(ea)).timestamp(); du = te - datetime.fromisoformat(str(sa)).timestamp()
            except Exception: continue
            if now - te < 1200 or du < 300: continue                             # 剛下播的等 20 分鐘（影片還在轉）
            fs = [Path(str(p)) for p in vi.get(sid) or [] if str(p).lower().endswith('.mp4')]
            if fs and all(f.exists() for f in fs): out.append((sid, str(u), 'lo', te))
            elif sid in ytm and yon: yt.setdefault(str(u), []).append((sid, str(u), 'yt', te))
        L_ = list(yt.values())                                                    # YouTube：每位輪流一場、各自新的先（跟跳舞一樣）
        while L_:
            for q in L_: out.append(q.pop(0))
            L_ = [q for q in L_ if q]
    s['acand'] = (time.time(), out); return out


A_BUG = ('TypeError', 'AttributeError', 'KeyError', 'NameError', 'IndexError', 'ZeroDivisionError', 'UnboundLocalError')   # 這種是程式自己的錯，不是那場影片的問題
A_VER = ['']                                                                    # 現在的程式版本（auto_cands／auto_finish 會填）


def a_skip(d):
    if not d: return False
    if d.get('st') == 'done' and not d.get('n') and not d.get('cv') and float(d.get('t') or 0) >= 1798296000: return time.time() < float(d.get('nx') or 0)      # V1.6.30 12/26 22:40 起聽完是 0 首的：那幾小時可能拿到上一場的聲音 → 用新的再聽一次（新的會記 cv，不會一直重來）
    if d.get('st') in ('cut', 'done', 'none') or time.time() < float(d.get('nx') or 0): return True
    if int(d.get('try') or 0) < 3 or 'Errno 22' in str(d.get('err') or ''): return False      # Errno 22＝上一場的檔鎖著，不是這一場的問題（V1.6.30 修好了；新的錯誤不會是這句）
    # V1.5.61 試了 3 次都不行就不再試——除非那 3 次是「程式自己出錯」，而且程式後來更新過、也隔了一天：再給一次機會（一個版本最多一次）
    # LOG 12/24：#9416、#9384 連三次 TypeError，同一個錯兩小時後修掉了（#9317 第三次就成功），那兩場卻永遠不會再聽
    return not (d.get('st') == 'err' and A_VER[0] and str(d.get('ver') or '') != A_VER[0] and time.time() - float(d.get('t') or 0) > 86400 and any(b in str(d.get('err') or '') for b in A_BUG))


def a_mark(win, sid, **k):
    D = a_done(win)
    with win._jh_S()['lk']: D[str(sid)] = dict({x: y for x, y in (D.get(str(sid)) or {}).items() if x in ('try', 'u')}, t=round(time.time()), **k)
    win._jh_save('sg2done')


def auto_next(win, skip=(), only='', who='3060'):
    """3060 閒著 → 下一場的工作（沒有回 None）."""
    c = win._jh_cfg()
    if c.get('on', True) is False or c.get('ai', True) is False: return None
    if who == '3060' and G(win)['_side_module']('sched').off(win, 'sing'): return None              # V1.5.67 🚦 「聽唱歌」在效能調度按了先停：不派新的，手上那場停在原地
    from datetime import datetime
    f = next(x for x in core()['ns']['FLOWS'] if x['id'] == AUTO_WF); f = dict(f, steps=[[a, b, u] for a, b, u in core()['ns']['flow_steps'](f)]); w = {k: v for k, v in f.items() if k not in ('steps', 'sys', 'old')}
    for sid, u, src, te in [x for x in auto_cands(win) if x[0] not in skip and (not only or x[2] == only)][:20]:
        try: rng = win._hist_ranges(sid) or []
        except Exception: rng = []
        if src == 'lo' and time.time() - te < 3 * 86400 and any(not str(r[2]).lower().endswith('.mp4') for r in rng): a_mark(win, sid, st='wait', u=u, nx=time.time() + 1800); continue     # 還有一段沒轉成 MP4：等
        P, kind = parts_of(win, sid)
        if not P: a_mark(win, sid, st='wait', u=u, nx=time.time() + 6 * 3600); continue
        r = win._web_db('SELECT started_at, ended_at FROM sessions WHERE id=?', (sid,))
        try: dur = (datetime.fromisoformat(str(r[0][1])) - datetime.fromisoformat(str(r[0][0]))).total_seconds()
        except Exception: dur = 0
        dur = max([dur] + [p['a'] + p['dur'] for p in P])
        return {'run': time.strftime('%m%d%H%M%S') + os.urandom(2).hex(), 'sid': sid, 'u': u, 'wf': w, 'parts': [{k: v for k, v in p.items() if k != 'yt'} for p in P], 'dur': round(dur + 60, 1), 'rg': None, 'o': {'min': 40, 'gap': 45}, 'est': est(win, f, dur), 't': round(time.time()), 'auto': 1, 'ck': 'auto', 'src': kind}
    return None


def auto_finish(win, j, d, who='3060'):
    sid, u = j['sid'], j['u']; res = d.get('res') or {}; tm = res.get('tm') or d.get('tm') or []; s = L(win)
    if j.get('yl') and d.get('stopped'): return                                  # 🧪 V1.6.25 讓給實驗室的：不記、抽好的聲音留著，實驗室做完馬上接著聽這一場
    for p in j['parts']:                                                          # 這場的聲音用完就刪（不佔 1060 的 SSD）
        for e in ('.m4a', '.json'):
            try: (root(win) / 'aud' / f"{sid}_{p['i']}{e}").unlink()
            except OSError: pass
    if d.get('stopped'):
        if not s['q']: a_mark(win, sid, st='wait', u=u, nx=time.time() + 3600)     # 你按停的：一小時後再排（讓給手動測試的不算，馬上會重排）
        return
    n0 = int((a_done(win).get(str(sid)) or {}).get('try') or 0)
    if not d.get('ok'):
        er = str(d.get('err') or '')[:160]; a_mark(win, sid, st='err', u=u, err=er, nx=time.time() + 1800 * min(4, n0 + 1), ver=str(G(win).get('APP_VERSION') or '')); a_done(win)[str(sid)]['try'] = n0 + 1; win._jh_save('sg2done')   # V1.5.61 記下是哪一版失敗的
        if j.get('src') == 'yt':                                                   # YouTube 連續失敗 3 場 → 先停 6 小時，不要一直撞
            s['ytbad'] = s.get('ytbad', 0) + 1
            if s['ytbad'] >= 3: s['yt_off'] = time.time() + 6 * 3600; s['ytbad'] = 0; s.pop('acand', None)
        win._jh_log(f'🎤 @{u} #{sid} 聽唱歌沒成功（第 {n0 + 1} 次）：{er}'); return
    if j.get('src') == 'yt': s['ytbad'] = 0
    S = res.get('songs') or []; p = win._jh_d() / 'sg2'; p.mkdir(parents=True, exist_ok=True); js(p / f'{sid}.json', {'songs': S, 'dur': res.get('dur'), 'ver': res.get('ver'), 't': round(time.time())})
    sc = res.get('sec') or 0; a_mark(win, sid, st='cut' if S else 'done', u=u, n=len(S), sec=round(sc), dur=round(res.get('aud') or j['dur']), src=j.get('src'), cv=str(res.get('ver') or '1'), m=who)      # V1.6.22 dur＝聽了多長（算倍速）
    if tm and who == '3060': learn(win, tm, res.get('aud') or j['dur'], S)
    d1 = '、'.join(f"{core()['ns']['STEP_NM'].get(x['s'], x['s'])} {x['sec']:.0f}" for x in tm if x['sec'] >= 1)
    win._jh_log(f"🎤 @{u} #{sid} 聽完 {(res.get('aud') or 0) / 60:.0f} 分鐘：{len(S)} 首，{who} 花 {sc / 60:.1f} 分鐘（{d1} 秒）" + ('｜等 1060 剪' if S else ''))


def auto_cut(win, S, t_end):
    """精彩每一輪（跟剪跳舞同一條線、同一套讓路規矩）：把聽完的場次剪成一首一首；本機沒影片了就記 YouTube 的時間."""
    from datetime import datetime
    G_ = G(win); D = a_done(win)
    for k in sorted([k for k, v in D.items() if v.get('st') == 'cut'], key=int, reverse=True):
        sid = int(k); v = D[k]; u = str(v.get('u') or ''); R = jl(win._jh_d() / 'sg2' / f'{sid}.json', {}); SG = R.get('songs') or []; n = 0; miss = 0
        if win._jh_why_not() or time.time() > t_end: return
        try: rng = win._hist_ranges(sid) or []
        except Exception: rng = []
        files = {Path(str(p)).name: Path(str(p)) for p in (win._vb_index().get(sid) or [])}; have = win._jh_keys(sid); ff = ff_of(win); od = None
        r = win._web_db('SELECT live_start_epoch, started_at FROM sessions WHERE id=?', (sid,))
        try: t0 = float(r[0][0]) if r[0][0] else datetime.fromisoformat(str(r[0][1])).timestamp()
        except Exception: t0 = time.time()
        yp = None
        for g in SG:
            a, b = float(g['a']), float(g['b']); key = f'g2s{int(a)}'
            if key in have: n += 1; continue
            it = {'k': 'sing', 'sg2': 1, 'u': u, 'sid': sid, 'song': g.get('nm') or '', 'art': g.get('art') or '', 'tx': ' '.join(x[1] for x in (g.get('tx') or [])[:2])[:60], 'unk': 0 if g.get('ok') == 2 else 1, 'bg': 1 if g.get('bg') else 0, 'key': key}
            seg = next(((ra, rb, nm, off) for ra, rb, nm, off in rng if ra - 1 <= a <= rb and nm in files and str(nm).lower().endswith('.mp4') and files[nm].exists()), None)
            if seg and ff:
                if win._jh_why_not(): return
                if not win._jh_space_ok(b - a): return
                ra, rb, nm, off = seg; fa = max(0.0, float(off) + (a - ra)); fb = float(off) + (min(b, rb) - ra); od = od or win._jh_outdir(u, sid, t0)
                out = od / f"{datetime.fromtimestamp(t0 + a).strftime('%H%M%S')}_唱歌_{re.sub(r'[^0-9A-Za-z一-鿿]+', '', it['song'] or '未知歌曲')[:20]}_{int(round(b - a))}秒.mp4"
                win._jh_S()['cur'] = f"@{u} 🎤 剪 {it['song'] or '一首歌'}"; ok, st, out = win._jh_cut(ff, files[nm], fa, fb, out)
                if ok: win._jh_add(dict(it, t=round(ra + st - float(off), 1), d=round(fb - st, 1), f=str(out))); n += 1; continue
            if yp is None:
                y = sorted(win._yt_linkmap().get(sid) or [], key=lambda q: (q[0], q[2])); yp = [(float(q[0]), (re.search(r'(?:v=|youtu\.be/)([\w-]{11})', str(q[1])) or [0, ''])[1]) for q in y]
            z = next(((ya, vid) for ya, vid in reversed(yp) if vid and ya <= a + 1), None)
            if z: s0 = max(0, int(a - z[0])); win._jh_add(dict(it, t=round(a, 1), d=round(b - a, 1), f=f'yt:{z[1]}@{s0}', src='yt', ytv={'id': z[1], 's': s0, 'e': s0 + int(b - a) + 1})); n += 1
            else: miss += 1
        c = int(v.get('ct') or 0) + 1
        if miss and c < 5: v['ct'] = c; win._jh_save('sg2done'); continue           # 有沒剪成的：下一輪再試（最多 5 次）
        v.update(st='done', cn=n, ms=miss); win._jh_save('sg2done'); win._jh_log(f'🎤 @{u} #{sid}：唱歌卡片 {n} 首' + (f'（{miss} 首剪不出來）' if miss else ''))


def auto_start(win):
    """1060 每一輪：有要聽的、3060 的工人沒在跑 → 請小幫手把它開起來（沒裝會自己裝）."""
    s = L(win); now = time.time(); dl = lab_need(win)                            # 💃 B03、✂ 唱歌剪輯
    try:
        if dl or win._sg2_users() and s4_ok(win) and any(x[2] == 'lo' for x in auto_cands(win)): start4(win)
    except Exception: pass
    try: bench(win)
    except Exception: pass
    if now - s['agt'] < 60 or now - float(s.get('as_t') or 0) < 600 or now - float(s.get('quit_t') or 0) < 6 * 3600: return
    if not dl and (not win._sg2_users() or (not s['cur'] and not auto_cands(win))): return
    s['as_t'] = now; r = agent_op(win, {'op': 'start', 'stuck': bool(s['agt']) and now - s['agt'] > 900})
    try: win._jh_log(('🧪 實驗室要用' if dl else '🎤 有唱歌要聽') + ' → 開 3060 的工人：' + str(r.get('message') or '')[:120])
    except Exception: pass


def bench(win):
    """V1.6.45 使用者 12/28 21:56：「B01 去跑三零六零，讓它跑看看，能不能讓 CPU 鬆下來」→ 用他上次測的那一段，三種各跑一次（只自動排這一次）."""
    s = L(win); c = cfg(win)
    if c.get('b1228') or time.time() - s['agt'] > 30 or s['q']: return
    r = next((x for x in sorted(index(win), key=lambda x: -x['t']) if x.get('ok') and x['wf'] == AUTO_WF and rec_rg(x)), None); c['b1228'] = 1; cfg_save(win)
    if not r: return
    rg = rec_rg(r); z = start(win, {'sid': r['sid'], 'wfs': [AUTO_WF, 'f7', 'f8'], 'ta': rg[0], 'tb': rg[1]}); win._jh_log('🧪 B01：自動排一次「歌詞用顯示卡」和「省 CPU」的比較：' + str(z.get('message') or '')[:80])


def auto_status(win):
    """精彩／幫手畫面：現在在聽誰、後面排誰（只用算好的，不查硬碟）."""
    s = L(win); ac = s.get('acand')
    if (not ac or time.time() - ac[0] > 120) and win._sg2_users() and not s.get('acr'):        # 太舊了：背景重算（這裡不等、不查硬碟）
        s['acr'] = 1
        def go():
            try: auto_cands(win, True)
            except Exception as e: s['aerr'] = f'{type(e).__name__}: {e}'[:160]
            finally: s['acr'] = 0
        threading.Thread(target=go, name='TikLiveSg2Q', daemon=True).start()
    c = s['cur']; NM = getattr(win, 'streamer_names', {}) or {}; D = a_done(win); q = [x for x in (s.get('acand') or (0, []))[1] if not a_skip(D.get(str(x[0]))) and not (c and c['job']['sid'] == x[0])]; o = {'n': len(q), 'q': [{'sid': x[0], 'nm': NM.get(x[1], x[1]), 'yt': int(x[2] == 'yt')} for x in q[:3]], 'on': time.time() - s['agt'] < 30, 'cut': sum(1 for v in D.values() if v.get('st') == 'cut'), 'per': {}}
    for x in q: o['per'][x[1]] = o['per'].get(x[1], 0) + 1
    if c and c['job'].get('auto') and not c['job'].get('kind'): S = core()['ns']['STEP_NM']; E = c['job']['est']; k = max(0, min(len(E) - 1, int(c.get('k') or 0))); o['cur'] = {'sid': c['job']['sid'], 'u': c['job']['u'], 'nm': NM.get(c['job']['u'], c['job']['u']), 'st': S.get(E[k][0], E[k][0]), 'f': round(100 * float(c.get('f') or 0)), 'msg': c.get('msg') or ''}
    if s.get('aerr'): o['err'] = s['aerr']
    return o


def auto_user(win, u):
    """主播頁：最近幾場唱歌做到哪."""
    D = a_done(win); return sorted([{'sid': int(k), 'st': v.get('st'), 'n': v.get('n', 0), 'err': v.get('err', ''), 'sec': v.get('sec', 0)} for k, v in D.items() if v.get('u') == u and v.get('st') != 'wait'], key=lambda x: -x['sid'])[:8]


def a_two(win):
    """這台是第二台幫手（4080）嗎."""
    s = win.__dict__.setdefault('_slab_a', {'inst': '', 'msg': '', 'pct': 0})
    if 'two' not in s: s['two'] = int((jl(a_dir(win) / 'agent.json', {}) or {}).get('two') or 0)
    return bool(s['two'])


HEAVY = ('ai', 'aiurl', 'pre', 'jh', 'stt', 'emb')                               # 幫手手上算得比較重的工作


def lab_first(win, x):
    """4080：實驗室的工作來了 → 手上這件不管做到幾成，停在原地讓實驗室先，做完從原地接著做."""
    try:
        if x.get('kind') not in HEAVY or not a_two(win): return ''
        s = win.__dict__['_slab_a']; now = time.time()
        if now - s.get('lb_t', 0) > 2: z = jl(win.SB_DIR.parent / 'TikLive' / 'dlab.json', {}) or {}; s['lb_t'] = now; s['lb'] = bool(z.get('busy') and now - float(z.get('t') or 0) < 40)
        return '實驗室先做，做完接著做這個' if s.get('lb') and (G(win)['_side_module']('sched').resp(win) or {}).get('lab') != 0 else ''      # V1.6.69 只用 CPU 的那幾步不用停
    except Exception: return ''


def a_ctl(win):
    """3060 小幫手：玩遊戲、太熱、ComfyUI 在跑 → 寫個小檔叫唱歌的工人先停（跟看跳舞的讓路規矩一樣）. 10 秒一次、在自己的執行緒."""
    s = win.__dict__.setdefault('_slab_a', {'inst': '', 'msg': '', 'pct': 0}); now = time.time()
    if os.name != 'nt' or now - s.get('ctl_t', 0) < 8 or not a_exe(win): return
    s['ctl_t'] = now
    def run():
        w = ''
        try:
            GP = G(win)['_side_module']('gpus'); sl_ = time.time() < float((win.__dict__.get('_slab_a') or {}).get('g2') or 0); dv, off = GP.dev(win, sl_); oth = dv is not None and dv != GP.dev(win, True)[0]      # V1.6.43 兩張卡：平常聽唱歌、實驗室用哪張
            if win._hlp_game() and not oth: w = '有全螢幕遊戲'
            elif (win._hlp_gtemp() or 0) >= 83: w = '顯示卡太熱'
            elif not G(win)['_side_module']('sched').ruled(win, 'ComfyRemote') and (win._hlp_comfy_q() or 0) > 0: w = 'ComfyUI 在跑'
            elif [a for a in G(win)['_side_module']('sched').job_fn(win, {'kind': 'sing'}) if not a.get('go', True)]: w = '效能調度：聽唱歌先停'   # V1.5.67 🚦 每個功能分開
            elif sys.modules[type(win).__module__].__dict__['_side_module']('sched').paused(win): w = '調度中心叫這台先等'   # V1.5.53 🚦
            else:                                                                 # V1.5.42 跳舞和唱歌輪流用顯示卡：一起跑時加起來超過上限，跳舞一直被暫停（4～8 分鐘變 90 分鐘）
                on = time.time() - float(win.__dict__.get('_hlp_ai_on') or 0) < 15 and not G(win)['_side_module']('sched').my_before(win, 'sing', 'ai_dance'); t_ = time.time()      # V1.5.68 🚦 使用者把「聽唱歌」排到「AI 看跳舞」前面：不用先讓跳舞
                if not on or a_two(win): s['dz'] = 0                                # V1.6.45 4080 很強、CPU 很閒：看跳舞和聽唱歌一起跑
                elif t_ >= s.get('sing_t', 0):                                      # 跳舞連續超過 25 分鐘 → 換唱歌跑 10 分鐘
                    if not s.get('dz'): s['dz'] = t_
                    if t_ - s['dz'] < 1500: w = '先讓跳舞看完'
                    else: s['dz'] = 0; s['sing_t'] = t_ + 600
            cs = int(win._hlp_cap()); ce = int(win._hlp_cap_eff()[0]); sc = (win.__dict__.get('_sb') or {}).get('sc') or {}
            if ce == cs and not G(win)['_side_module']('sched').ruled(win) and sc.get('want') and time.time() - float(sc.get('t') or 0) < 60 and not sys.modules[type(win).__module__].__dict__['_side_module']('sched').peer(win, 'SortCut'): ce = max(10, cs // 2)      # SortCut 也在跑：一人一半
            gk_ = G(win)['_side_module']('sched').gov(win)                       # V1.6.45 整台快滿了：聽唱歌也一起收
            if gk_ < 0.12 and not w: w = '你正在用電腦，先讓出來'
            if gk_ < 1: ce = max(5, int(ce * gk_))
            if ce < 100: ce = max(5, int(ce * G(win)['_side_module']('sched').part(win, True)))      # V1.5.79 看動作、看跳舞也在跑：兩邊分同一份
            dl = '有全螢幕遊戲' if w == '有全螢幕遊戲' else '效能調度：跳舞實驗室先停' if [a for a in G(win)['_side_module']('sched').job_fn(win, {'kind': 'dlab'}) if not a.get('go', True)] else ''      # V1.6.67 使用者 01/01 01:42 的截圖：3060 全部寫「實驗室先用」，實驗室自己卻在「排隊等」→ 別的都停＝被當成「整台先等」，實驗室也跟著停，兩邊互等。實驗室只聽自己那一格的先停. 💃 B03 只用 CPU：顯示卡太熱、ComfyUI 在跑、看跳舞在跑都不用讓
            p = win.SB_DIR.parent / 'TikLive'; p.mkdir(parents=True, exist_ok=True); js(p / 'sing_ctl.json', {**({'dev': dv, 'off': off} if dv is not None else {}), 'ai': str(Path(win._ai_exe()).parent / 'models') if win._ai_exe() else '', 'dl': dl, 't': round(time.time()), 'pause': int(bool(w)), 'why': w, 'cap': ce, 'set': cs})      # V1.5.44 cap：唱歌也要照拉桿的上限
        except Exception: pass
    threading.Thread(target=run, name='TikLiveSingCtl', daemon=True).start()


# ---------------- 網頁 ----------------
def feedback(win, d):
    """v：1 真的在唱、-1 不是、0 收回；mk＝你自己標「這裡有唱、但沒抓到」."""
    sid = str(int(d.get('sid') or 0)); F = fbk(win).setdefault(sid, {}); V = F.setdefault('v', []); x = {'a': float(d['a']), 'b': float(d['b'])}; F['v'] = V = [y for y in V if not same(x, y)]
    if int(d.get('v') or 0): V.append(dict(x, v=1 if int(d['v']) > 0 else -1, t=round(time.time()), **({'mk': 1} if d.get('mk') else {})))
    js(root(win) / 'fb.json', fbk(win)); return {'ok': True, 'message': '記下來了'}


def flow_models(f): return {f.get(k) for k in ('sep', 'pre', 'tagv', 'tagm', 'asr') if f.get(k)} | ({'campp'} if f.get('who') else set())


def unused(win):
    """只有收起來的舊工作流在用、現在的都用不到的模型（TikLive 自己的 Whisper 不算，那是轉字幕在用的）."""
    F = [dict(f) for f in core()['ns']['FLOWS']] + [dict(f) for f in cfg(win).get('flows') or []]; keep = set().union(*[flow_models(f) for f in F if not f.get('old')]); M = models(win); h = (L(win)['ag'] or {}).get('models') or []
    return [{'id': m, 'nm': M.get(m, {}).get('nm', m), 'mb': M.get(m, {}).get('mb', 0)} for m in h if m not in keep and not M.get(m, {}).get('own')]


def flow_set(win, d):
    c = cfg(win); op = d.get('op'); N = core()['ns']; M = models(win)
    if op == 'purge':
        s = L(win); u = unused(win)
        if s['cur'] or s['q']: return {'ok': False, 'message': '還在跑，跑完再刪'}
        if u and time.time() - s['agt'] > 25: return {'ok': False, 'message': '3060 沒連上，先啟動才刪得到模型'}
        if u: s['cmd'] = {'op': 'rmm', 'ids': [x['id'] for x in u]}
        if not u: return {'ok': True, 'message': '3060 上沒有用不到的模型'}
        return {'ok': True, 'message': f"刪掉 3060 上用不到的模型：{'、'.join(x['nm'] for x in u)}（{sum(x['mb'] for x in u)} MB）。舊的工作流還在，之後要跑會自己再下載"}
    if op == 'order': c['order'] = [str(x)[:20] for x in d.get('ids') or []][:200]; cfg_save(win); return {'ok': True}
    if op == 'del': c['flows'] = [f for f in c.get('flows') or [] if f['id'] != d.get('id')]; cfg_save(win); return {'ok': True, 'message': '刪掉了（以前的結果還在）'}
    f = d.get('f') or {}; g = {'par': int(bool(f.get('par'))), 'spd': (float(f['spd']) if str(f.get('spd') or '') in ('1.25', '1.5', '1.75', '2', '2.0') else 0), 'id': str(f.get('id') or '')[:20], 'nm': str(f.get('nm') or '').strip()[:40] or '我的工作流', 'd': str(f.get('d') or '')[:120]}
    for k, kd in (('sep', 'sep'), ('pre', 'tag'), ('tagv', 'tag'), ('tagm', 'tag'), ('asr', 'asr')):
        v = str(f.get(k) or ''); g[k] = v if v in M and M[v]['kind'] == kd else ''
    for k in ('pitch', 'whole', 'lyr', 'who'): g[k] = int(bool(f.get(k)))
    if not g['sep']: g['tagv'] = ''
    if not (g['pitch'] or g['tagv'] or g['tagm'] or (g['asr'] and g['whole'])): return {'ok': False, 'message': '至少要選一種判斷（音高、AI 聽、或整場聽歌詞）'}
    if not g['sep']: g['spd'] = 0
    if not g['id'].startswith('u'): g['id'] = 'u' + os.urandom(3).hex()
    c['flows'] = [x for x in c.get('flows') or [] if x['id'] != g['id']] + [g]; cfg_save(win); return {'ok': True, 'message': '存好了', 'id': g['id']}


def model_set(win, d):
    c = cfg(win); M = c.setdefault('models', {})
    if d.get('op') == 'del': M.pop(str(d.get('id')), None); cfg_save(win); return {'ok': True, 'message': '拿掉了'}
    u = str(d.get('url') or '').strip(); k = d.get('kind')
    if k not in ('sep', 'tag', 'asr'): return {'ok': False, 'message': '選一種用途'}
    if not re.match(r'https://(github\.com|huggingface\.co|[\w.-]+\.githubusercontent\.com|modelscope\.cn|www\.modelscope\.cn)/', u): return {'ok': False, 'message': '只收 GitHub、Hugging Face、ModelScope 的下載網址'}
    if k == 'sep' and not u.split('?')[0].endswith('.onnx'): return {'ok': False, 'message': '拆人聲的模型要是 MDX-Net 的 .onnx'}
    if k != 'sep' and not re.search(r'\.(tar\.bz2|tar\.gz|tgz|tar)(\?|$)', u): return {'ok': False, 'message': '這種要整包的 .tar.bz2（sherpa-onnx 格式）'}
    m = {'kind': k, 'nm': str(d.get('nm') or '').strip()[:40] or u.rsplit('/', 1)[-1][:40], 'url': u, 'mb': 0}
    if k == 'sep':
        m['out'] = 'inst' if d.get('out') == 'inst' else 'voc'; m['comp'] = min(1.2, max(0.8, float(d.get('comp') or 1.0)))
        for a in ('nfft', 'dimf'):
            if str(d.get(a) or '').isdigit(): m[a] = int(d[a])
    M['m' + os.urandom(3).hex()] = m; cfg_save(win); return {'ok': True, 'message': '加好了，第一次用到時 3060 會自己下載'}


def rename(win, d):
    run = str(d.get('run') or ''); p = root(win) / 'runs' / f'{run}.json'
    if not re.fullmatch(r'[0-9a-f]{6,24}', run) or not p.exists(): return {'ok': False, 'message': '找不到'}
    R = jl(p, {}); g = R['songs'][int(d.get('i'))]; g['nm'] = str(d.get('nm') or '')[:80]; g['art'] = str(d.get('art') or '')[:80]; g['ok'] = 2 if g['nm'] else 0; g['ed'] = 1; js(p, R); return {'ok': True, 'message': '改好了'}


def route(win, sock, method, name, q, body, A):
    """name：lab/…；A＝webpc_api（_send、_bg、_img_bg、_pw_ok、_body）."""
    J = lambda o: A._send(win, sock, o); n = name[4:]; bg = lambda f: A._bg(win, sock, f)
    if n.startswith('w/'):                                                      # 3060 工人（一定要有鑰匙）
        who = key_ok(win, sock)
        if not who: win._phone_send(sock, '403 Forbidden', '{"ok":false}', 'application/json; charset=utf-8'); return True
        n = n[2:]
        if n == 'poll' and method == 'POST': d = A._body(body); bg(lambda: poll_lab(win, d, who) if d.get('lane') == 'lab' else (poll4 if who == '4080' else poll)(win, d)); return True
        if n == 'result' and method == 'POST': d = A._body(body); bg(lambda: finish(win, d, who)); return True
        if n == 'core': win._phone_send(sock, '200 OK', core()['b'].decode('utf-8'), 'text/plain; charset=utf-8'); return True
        if n == 'tab': win._phone_send(sock, '200 OK', (HERE / 'singlab_tab.json').read_text(encoding='utf-8'), 'application/json; charset=utf-8'); return True
        if n.startswith('sg/'): return _lab(win, 'songcut').w_route(win, sock, n, q, body, A)      # ✂ 唱歌剪輯
        if n.startswith('dl/'): return _dl(win).w_route(win, sock, n, q, A)       # 💃 B03
        sid, i = int(q.get('sid') or 0), int(q.get('i') or 0)
        if n == 'aud': bg(lambda: audio(win, sid, i)); return True
        if n == 'audf':
            p = root(win) / 'aud' / f'{sid}_{i}.m4a'
            if not p.exists(): win._phone_send(sock, '404 Not Found', 'x'); return True
            win._web_send_file(sock, p, 'audio/mp4'); return True
        J({'ok': False}); return True
    if method == 'GET':
        if n == 'page': win._phone_send(sock, '200 OK', (HERE / 'singlab_page.py').read_text(encoding='utf-8').split("HTML = r'''", 1)[1].rsplit("'''", 1)[0]); return True
        if n == 'state': J(state(win)); return True
        if n == 'flows': bg(lambda: {'ok': True, 'F': flows(win), 'M': models(win), 'S': core()['ns']['STEP_NM'], 'ck': cfg(win).get('ck') or [], 'un': unused(win)}); return True
        if n == 'est': d_ = float(q.get('dur') or 3600); bg(lambda: {'ok': True, 'E': {f['id']: est(win, f, d_) for f in flows(win)}}); return True
        if n == 'hosts': bg(lambda: hosts(win)); return True
        if n == 'sess': u = str(q.get('u') or ''); bg(lambda: sess(win, u)); return True
        if n == 'res': sid = int(q.get('sid') or 0); bg(lambda: results(win, sid, rg_of(q))); return True
        if n == 'cards': u = str(q.get('u') or ''); bg(lambda: cards(win, u)); return True
        if n == 'inst': bg(lambda: inst_state(win)); return True
        if n == 'thumb': sid, t = int(q.get('sid') or 0), float(q.get('t') or 0); A._img_bg(win, sock, lambda: thumb(win, sid, t), 86400 * 30, lane='vgt', n=8); return True
        J({'ok': False}); return True
    d = A._body(body)
    if not A._pw_ok(win, sock, d): return True
    F = {'start': lambda: start(win, d), 'stop': lambda: stop(win, str(d.get('run') or '*')), 'agent': lambda: agent_op(win, d), 'fb': lambda: feedback(win, d), 'flow': lambda: flow_set(win, d), 'model': lambda: model_set(win, d), 'name': lambda: rename(win, d)}.get(n)
    if n == 'ck': cfg(win)['ck'] = [str(x)[:20] for x in d.get('ids') or []][:200]; cfg_save(win); J({'ok': True}); return True
    if not F: J({'ok': False, 'message': '不認得'}); return True
    bg(F); return True
