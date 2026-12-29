"""V1.6.50 🧪 B05 AI 省電比較（使用者 12/28 23:5x：「有沒有機會用更小的顯存、更省電的 AI 模型去跑，然後會跑更快」「那你就用實驗室去跑…從 YouTube 下載吧」）.
拿他按過 👍（真的在跳舞）和 👎（不是）的片段當答案：每支從 YouTube 抓低畫質，取片段前後 15 分鐘，同一段用幾種做法各看一次 → 比時間、瓦數、顯存、跳舞有沒有漏.
只比較，不改任何片段；平常要不要換，等他按. 3060、4080 各跑各的（兩張卡不一樣）."""
import json, os, re, subprocess, sys, threading, time
from pathlib import Path

F = 'ai_ab.json'
WAYS = [['', '現在的'], ['f16', '半精度'], ['nw', '不算灰邊'], ['f16,nw', '半精度＋不算灰邊'], ['f16,nw,half', '全部＋找人隔一張']]
SPAN, NP = 900, 6
# V1.6.58 使用者 12/29 16:41：「電腦根本沒停過，我也在使用，這樣會不會不公平？尤其 4080 常在跑 ComfyRemote」→ 每種做法至少輪三輪（順序每輪換），只拿最快的那次：別的程式只會讓它變慢，不會變快.
REP, OKD, BADD = 4, .05, .15
BEST = 'f16,nw,half'      # V1.6.58 使用者 12/29 16:44：「以後就是用這一種去找」→ 幫手沒存過選擇（重裝、換機器）也用它
OKO = {'', 'f16', 'nw', 'half'}
_LK = threading.RLock()


def G(win): return sys.modules[type(win).__module__].__dict__
def M(win, n): return G(win)['_side_module'](n)
def S(win): return win.__dict__.setdefault('_ailab', {'d': None, 'run': set(), 'why': {}, 't0': time.time()})


def load(win):
    s = S(win)
    with _LK:
        if s['d'] is None: s['d'] = win._yt_json(F, None) or {'st': 'new', 'P': [], 'R': {}, 'T': {}, 'use': {}}
        return s['d']


def save(win):
    with _LK: win._yt_save(F, load(win))


# ---------- 選影片（1060） ----------
def pick(win):
    """每位主播最多一支：先拿按過 👍 的四支、👎 的兩支；不夠就用分數高的補."""
    I = [i for i in list(win._jh_load('items', {}).values()) if i.get('k') == 'dance' and i.get('sid') and float(i.get('d') or 0) >= 8]; Y = win._yt_linkmap() or {}
    try: bad = set((win._yt_blk() or {}).get('v') or {})
    except Exception: bad = set()
    c = [i for i in I if int(i.get('fb') or 0) > 0]; n = [i for i in I if int(i.get('fb') or 0) < 0]; o = sorted((i for i in I if not i.get('fb') and (i.get('ai') or {}).get('p')), key=lambda i: -i['ai']['p'])
    c.sort(key=lambda i: -float(i.get('t') or 0) - 1e6 * int(i['sid'])); n.sort(key=lambda i: -int(i['sid'])); P = []; us = set(); vs = set()
    def add(L, k, top):
        for i in L:
            if len(P) >= top: return
            z = next((x for x in sorted(Y.get(int(i['sid'])) or [], key=lambda q: -q[0]) if x[0] <= float(i['t']) + 1), None); m = re.search(r'(?:v=|youtu\.be/|/shorts/|/live/)([A-Za-z0-9_-]{11})', z[1]) if z else None
            if not m or m.group(1) in bad or m.group(1) in vs or i.get('u') in us: continue
            t = float(i['t']) - float(z[0]); s = max(0.0, t + float(i['d']) / 2 - SPAN / 2); us.add(i.get('u')); vs.add(m.group(1)); P.append({'v': m.group(1), 'sid': int(i['sid']), 'u': i.get('u') or '', 's': round(s), 'a': round(t - s, 1), 'b': round(t - s + float(i['d']), 1), 'k': k})
    add(c, '👍', NP - 2); add(n, '👎', NP); add(o, '分數高', NP); return P


# ---------- 對答案（1060） ----------
def segs(win, r, sid):
    """照現在判斷跳舞的那一套，這份結果會剪出哪幾段（只算，不存）."""
    A = {'files': {'x': dict(r, yt={'ra': 0.0})}}; TL = win._jh_ai_tl(sid, A)
    if not TL: return []
    thr = max(0.25, float(win._jh_cfg().get('ai_thr') or 0.4) + 0.1); o = []
    for a0, b0, _n in TL['aw']:
        for a, b in win._jh_ai_refine(TL, float(a0), float(b0)):
            if b - a < 10: continue
            j = win._jh_ai_judge(sid, a, b, TL)
            if j and j['p'] >= thr and not win._jh_ai_seated(j): o.append([round(a, 1), round(b, 1), j['p']])
    return o


def lap(a, b): return max(0.0, min(a[1], b[1]) - max(a[0], b[0]))


def diff(A, B):
    """A＝現在的、B＝省的 → (找到一樣的, 漏掉, 多出來)；重疊超過一半算同一段."""
    hit = sum(any(lap(x, y) >= .5 * min(x[1] - x[0], y[1] - y[0]) for y in B) for x in A); ex = sum(not any(lap(x, y) >= .5 * min(x[1] - x[0], y[1] - y[0]) for x in A) for y in B); return hit, len(A) - hit, ex


def table(win, m):
    """一台的比較表：[{o, nm, n 幾支, x 幾倍快, min 每小時影片要幾分鐘, w, vr, wh 每小時影片幾度電, hit, miss, ex, up 按過讚的有找到, un, dn 按過不是的也剪出來}]."""
    d = load(win); out = []; B = {k.split('|')[1]: v for k, v in d['R'].items() if k.startswith(m + '|') and k.endswith('|')}
    for o, nm in WAYS:
        L = [(i, d['R'].get(f'{m}|{i}|{o}')) for i in B]; L = [(i, r) for i, r in L if r and r.get('ok')]; z = {'o': o, 'nm': nm, 'n': len(L)}
        if L:
            sec = sum(r['sec'] for _, r in L); dur = sum(r['dur'] for _, r in L); b = sum(B[i]['sec'] for i, _ in L); W = [r for _, r in L if r.get('w')]; h = [diff(B[i]['g'], r['g']) for i, r in L]; P = {str(i): p for i, p in enumerate(d['P'])}
            up = [(P[i], r) for i, r in L if P[i]['k'] == '👍']; dn = [(P[i], r) for i, r in L if P[i]['k'] == '👎']; got = lambda p, r: any(lap((p['a'], p['b']), g) >= .3 * min(p['b'] - p['a'], g[1] - g[0]) for g in r['g'])
            w = sum(r['w'] * r['sec'] for r in W) / max(1, sum(r['sec'] for r in W)) if W else None
            sp = max(float(r.get('sp') or 0) for i, r in L + [(i, B[i]) for i, _ in L]); z['sp'] = round(sp * 100); z['bad'] = int(sp > BADD)
            z.update(x=round(b / max(.1, sec), 2), min=round(sec / max(1, dur) * 60, 1), w=None if w is None else round(w), vr=max((r.get('vr') or 0 for _, r in L), default=0) or None, wh=None if w is None else round(w * sec / dur / 1000, 3), hit=sum(q[0] for q in h), miss=sum(q[1] for q in h), ex=sum(q[2] for q in h), up=sum(got(p, r) for p, r in up), un=len(up), dn=sum(got(p, r) for p, r in dn), nn=len(dn))
        out.append(z)
    return out


# ---------- 派工作（1060） ----------
def H(win, m): return win if m == '3060' else M(win, 'hlp2').P(win)


def todo(win, m):
    d = load(win)
    for i, p in enumerate(d['P']):
        if int(d['T'].get(f'{m}|{i}') or 0) < 2 and any(f'{m}|{i}|{o}' not in d['R'] for o, _ in WAYS): return i, p
    return None


def _loop(win, m):
    s = S(win)
    try:
        while load(win)['st'] == 'run' and not G(win)['_app_closing']() and not getattr(win, '_handoff', False) and M(win, 'ailab').__dict__ is globals():
            z = todo(win, m)
            if not z: s['why'][m] = ''; break
            h = H(win, m); i, p = z; i0 = h._hlp_ping()
            if m == '4080' and not M(win, 'hlp2').on(win): s['why'][m] = '沒有設定'; return
            if not i0 or not (i0.get('ai') or {}).get('ok'): s['why'][m] = f'{m} 沒開或連不到，開了自己接著做'; return
            off = float((h.__dict__.get('_hlp_s') or {}).get('yt_off') or 0)
            if time.time() < off: s['why'][m] = f"YouTube 在擋，休息到 {time.strftime('%H:%M', time.localtime(off))}"; return
            s['why'][m] = f"第 {i + 1}／{len(load(win)['P'])} 支"
            r = h._hlp_http('helper/aiyt', data={'vid': p['v'], 'lo': 1, 'rate': 5, 'gap': 20, 'label': f'🧪 AI 省電比較 {i + 1}', 'fn': 'AI 省電比較', 'ab': [o for o, _ in WAYS], 'cut': [p['s'], SPAN]}, timeout=60)
            if not r.get('ok'): s['why'][m] = str(r.get('message') or '沒有開始')[:80]; return
            a = h._hlp_ai_wait(r['id'], 6 * 3600)
            if a is None: s['why'][m] = f'{m} 沒有回應，等一下再試'; return
            if a and 'ab' not in a: s['why'][m] = f'{m} 要先更新到 V1.6.50'; return
            if any(x.get('ok') and not x.get('rp') for x in a['ab']): s['why'][m] = f'{m} 要先更新到 V1.6.58（公平的量法）'; return
            d = load(win)
            with _LK:
                d['T'][f'{m}|{i}'] = int(d['T'].get(f'{m}|{i}') or 0) + 1
                for x in a.get('ab') or []:
                    k = f"{m}|{i}|{x.get('o') or ''}"
                    if not x.get('ok'): d['R'].setdefault(k, {'ok': 0, 'er': str(x.get('er') or '')[:100]}); continue
                    d['R'][k] = {'ok': 1, 'sec': x['sec'], 'dur': x['dur'], 'w': x.get('w'), 'vr': x.get('vr'), 'rp': x.get('rp'), 'sp': x.get('sp'), 'st': x.get('st') or {}, 'g': segs(win, x['res'], p['sid'])}
                save(win)
            if not a.get('ab'): return
        with _LK:
            d = load(win)
            if d['st'] == 'run' and all(not todo(win, q) for q in (('3060', '4080') if M(win, 'hlp2').on(win) else ('3060',))): d['st'] = 'done'; d['end'] = round(time.time()); save(win); win._wd_log('🧪 AI 省電比較跑完了：實驗工作區 → AI 省電比較')
    except Exception as ex: s['why'][m] = f'{type(ex).__name__}，等一下再試'
    finally: s['run'].discard(m)


def tick(win):
    """1060 每分鐘（很輕）：第一次自己開始；沒跑完的接著跑."""
    s = S(win)
    if win._hlp_role() or time.time() - s['t0'] < 240: return
    if not s.get('ld'):                                                         # 讀檔不要在畫面那條線
        s['ld'] = 1; threading.Thread(target=load, args=(win,), daemon=True).start(); return
    if s['d'] is None: return
    if s['d']['st'] == 'new' and not s.get('pk'):
        s['pk'] = 1
        def go():
            try: start(win)
            except Exception as ex: s['why']['pick'] = type(ex).__name__
        threading.Thread(target=go, name='TikLiveAiLabPick', daemon=True).start(); return
    if s['d']['st'] != 'run': return
    for m in ('3060', '4080'):
        with _LK:
            if m in s['run'] or not todo(win, m): continue
            s['run'].add(m)
        threading.Thread(target=_loop, args=(win, m), name='TikLiveAiLab' + m, daemon=True).start()


def start(win):
    P = pick(win); d = load(win)
    if not P: d['st'] = 'none'; save(win); return {'ok': False, 'message': '找不到可以拿來比的（要在 YouTube 上、按過 👍 或 AI 找到的跳舞）'}
    with _LK: d.update(st='run', P=P, R={}, T={}, t=round(time.time())); d.pop('end', None); save(win)
    win._wd_log(f'🧪 AI 省電比較：開始，{len(P)} 支、{len(WAYS)} 種做法'); return {'ok': True, 'message': f'開始比：{len(P)} 支影片、每支 {len(WAYS)} 種做法'}


def do(win, d):
    op = str(d.get('op') or ''); D = load(win)
    if op == 'start': return start(win)
    if op == 'stop': D['st'] = 'stop'; save(win); return {'ok': True, 'message': '停了，手上這支做完就停'}
    if op == 'go': D['st'] = 'run'; save(win); return {'ok': True, 'message': '接著跑'}
    if op == 'retry':
        with _LK: D['R'] = {k: v for k, v in D['R'].items() if v.get('ok')}; D['T'] = {}; D['st'] = 'run'; save(win)
        return {'ok': True, 'message': '沒成功的再試一次'}
    if op == 'use':
        m, o = str(d.get('m') or ''), str(d.get('o') or '')
        if m not in ('3060', '4080') or o not in [x for x, _ in WAYS]: return {'ok': False, 'message': '不認得'}
        try: r = H(win, m)._hlp_http('helper/aiyt', data={'opt': o}, timeout=20)
        except Exception: return {'ok': False, 'message': f'連不到 {m}，開機以後再按一次'}
        if not r.get('ok') or not r.get('opt_set'): return {'ok': False, 'message': str(r.get('message') or f'{m} 要先更新到 V1.6.50')}
        D['use'][m] = o; save(win); return {'ok': True, 'message': f'{m} 平常看跳舞改用「{dict(map(tuple, WAYS))[o]}」，下一支開始'}
    return {'ok': False, 'message': '不認得'}


def info(win):
    d = load(win); s = S(win); NM = getattr(win, 'streamer_names', {}) or {}; tot = len(d['P']) * len(WAYS)
    return {'ok': True, 'st': d['st'], 't': d.get('t'), 'end': d.get('end'), 'tot': tot, 'span': SPAN // 60, 'use': d['use'], 'why': dict(s['why']), 'L': [{'nm': NM.get(p['u'], p['u']), 'sid': p['sid'], 'k': p['k'], 'v': p['v'], 's': p['s']} for p in d['P']],
            'm': [{'nm': m, 'done': sum(1 for k in d['R'] if k.startswith(m + '|')), 'err': sum(1 for k, v in d['R'].items() if k.startswith(m + '|') and not v.get('ok')), 'er': next((v.get('er') for k, v in d['R'].items() if k.startswith(m + '|') and not v.get('ok')), ''), 'T': table(win, m)} for m in ('3060', '4080')]}


# ---------- 幫手那一邊 ----------
OPTF = 'ai_opt.json'


def opt(win):
    """這台平常看跳舞用哪一種（他按過照他的；沒按＝BEST）."""
    s = S(win)
    if 'opt' not in s: z = (win._yt_json(OPTF, {}) or {}).get('o'); s['opt'] = str(z) if z is not None else BEST if win._hlp_role() else ''
    return s['opt']


def h_opt(win, o):
    o = str(o or '')
    if not set(o.split(',')) <= OKO: return {'ok': False, 'message': '不認得'}
    win._yt_save(OPTF, {'o': o}); S(win)['opt'] = o; return {'ok': True, 'opt_set': 1}


def ways(L): return [x for x in (str(o) for o in (L if isinstance(L, list) else [])[:8]) if set(x.split(',')) <= OKO]


def h_run(win, x, f, ff):
    """抓好的影片：剪出那一段，幾種做法輪流各看一次. 停在原地的時間不算."""
    g = G(win); s, n = [max(0.0, float(v)) for v in (x['cut'] + [0, 0])[:2]]; q = Path(f).with_name(Path(f).stem.split('.')[0] + '.yt.cut.mp4')
    subprocess.run([str(ff), '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-ss', f'{s:.1f}', '-i', str(f), '-t', f'{min(3600.0, n or 900):.1f}', '-c', 'copy', '-avoid_negative_ts', 'make_zero', str(q)], timeout=900, **g['_no_window_kwargs'](low_priority=True))
    if not q.exists() or q.stat().st_size < 10000: raise RuntimeError('那一段剪不出來')
    dur = float(g['ffmpeg_info'](ff, q, timeout=30)[3] or 0); out = []; lk = win.__dict__.setdefault('_hlp_jl', threading.Lock()); x['step'] = '排隊，等前一支看完'
    with M(win, 'sched').turn(win, x, lk):
        x['st'] = 'run'; x['t1'] = time.time()
        A = x['ab']; T = {o: [] for o in A}; E = {}; K = {}
        def once(o, tag):
            W = []; end = threading.Event(); x['opt'] = o; x['pct'] = 0; x['_noai_fast'] = 0; x['ai_err'] = ''
            def smp():
                while not end.wait(2):
                    if '停在原地' in str(x.get('step')) or '讓路' in str(x.get('step')) or '準備' in str(x.get('step')): continue
                    try: r = (g['_nvml_rows']() or [[0, 0, 0, 0]])[0]; v = M(win, 'sched')._vram(win) or [0, 0]; W.append((float(r[3]), v[0]))
                    except Exception: pass
            t = threading.Thread(target=smp, name='TikLiveAiLabW', daemon=True); t.start()
            try: r = win._hlp_ai_scan(x, str(q), ff, win='', auto=True, thumbs='', dur=dur)
            finally: end.set(); t.join(5)
            if r is None or not r.get('fast') or set((r.get('opt') or '').split(',')) != set(o.split(',')): E[o] = str(x.get('ai_err') or (r or {}).get('opt_err') or '這台的加速版跑不起來')[:120]; return
            st = {k: round(v, 1) for k, v in (x.get('ai_st') or {}).items()}; sec = sum(v for k, v in st.items() if '停著' not in k and k != '準備')
            T[o].append((round(sec, 1), round(sum(a for a, _ in W) / len(W)) if W and any(a for a, _ in W) else None, max((b for _, b in W), default=0) or None, st))
            if o not in K:
                for k in ('pv', 'th', 'sg', 'mo'): r.pop(k, None)
                K[o] = r
            x['step'] = f'🧪 {tag}'
        near = lambda o: len(T[o]) > 2 and (lambda v: v[1] <= v[0] * (1 + OKD))(sorted(z[0] for z in T[o]))      # 最快的兩次差不多＝量準了
        for n in range(REP + 1):
            L = [o for o in A[n % max(1, len(A)):] + A[:n % max(1, len(A))] if o not in E and (n < 3 or not near(o))]      # 每輪從不同的開始；第四、五輪只補還沒量準的
            for i, o in enumerate(L):
                if x.get('cancel'): raise RuntimeError(x.get('why') or '取消了')
                once(o, f'第 {n + 1} 輪 {i + 1}／{len(L)}')
        for o in A:
            if o in E or not T[o]: out.append({'o': o, 'ok': 0, 'er': E.get(o) or '沒有量到'}); continue
            v = sorted(T[o], key=lambda z: z[0]); b = v[0]; out.append({'o': o, 'ok': 1, 'sec': b[0], 'dur': round(dur, 1), 'st': b[3], 'w': b[1], 'vr': min((z[2] for z in v if z[2]), default=None), 'rp': len(v), 'sp': round(v[1][0] / max(.1, b[0]) - 1, 3) if len(v) > 1 else 1.0, 'res': K[o]})
    x['ai_res'] = {'ab': out}; x['st'] = 'done'; x['pct'] = 100; x['end'] = time.time(); x['step'] = '🧪 比完，等 1060 來拿'; win._hlp_joblog(x)
