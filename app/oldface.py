"""🖼 H 級主播的大頭照（V1.6.24，使用者 12/27 03:44）：從他的影片裡找一張五官最清楚的.

使用者：「隨便幾支影片截頭部當大頭照，截個五場，比較哪一張臉比較清晰，可以辨別出到底是誰；不喜歡就長按、重設頭像，它再隨機去找」「只有 H 級，其他有在監控的用他們自己的就好」.

怎麼做：1060 挑五場（SortCut 那批、已經抓下來的 → 3060 直接從原檔看；都沒有 → 用 YouTube 的大張縮圖）→ 3060 的 AI 找臉、打分數（夠不夠大、清不清楚、是不是正面、眼睛有沒有張開、亮不亮；
旁邊還有別人的扣分）→ 最好的那張切成大頭照. 一位一位慢慢做、只用 CPU 兩條、最低優先；跟著效能調度的「舊 YouTube 帳號」一起停. 只認「哪一張清楚」，不比對身分.
"""
import base64, json, os, random, re, subprocess, sys, threading, time
from pathlib import Path

FN = 'yt_old_face.json'
GOOD, FAIR, NEW = 55, 30, 'V1.6.24'                                             # 分數：這樣算清楚／勉強可以


def G(win): return sys.modules[type(win).__module__].__dict__
def M(win, n): return G(win)['_side_module'](n)
def O(win): return M(win, 'oldyt')
def _gone(win): return G(win)['_app_closing']() or getattr(win, '_handoff', False) or M(win, 'oldface').__dict__ is not globals()


# ---------- 1060 ----------
def load(win):
    d = win.__dict__.get('_oldface')
    if d is None: d = win.__dict__['_oldface'] = O(win)._jl(win, FN, {}) or {}
    return d


def save(win): O(win)._js(win, FN, load(win))


def todo(win):
    """還沒找過的 H 級：他剛按「重設」的先."""
    d = load(win); now = time.time()
    if O(win).plan_now(win) is None: return []
    H = [u for u in O(win).hlist(win) if u.startswith('h_')]
    return sorted((u for u in H if (d.get(u) or {}).get('want') or (d.get(u) or {}).get('st') != 'ok' and now >= float((d.get(u) or {}).get('nx') or 0)), key=lambda u: (0 if (d.get(u) or {}).get('want') else 1, float((d.get(u) or {}).get('t') or 0)))


def srcs(win, u, used, rnd):
    """這一位拿哪幾場來看：最多五場，隨機挑、上次用過的不要. → (3060 的 SortCut 檔, 3060 抓下來的檔, 只有 YouTube 的)."""
    o = O(win); P = o.plan(win); Q = o.S(win).get('Q') or {}; R = [r for z in P['P'] if z['to'] == u for r in Q.get(z['k'], ())]; ok = [r for r in R if r['v'] not in used and float(r['d'] or 0) >= 60]
    if len(ok) < 3: ok = [r for r in R if float(r['d'] or 0) >= 60]              # 沒幾場可以換了：全部重新來
    rnd.shuffle(ok); J = {p['v']: p['jid'] for x in M(win, 'oldrun').load(win)['items'] if x.get('st') == 'run' and not x.get('sc') for p in x['ps'] if p.get('jid')}
    sc = [(r['v'], float(r['d'])) for r in ok if r.get('src') == 'sc'][:5]; old = [(r['v'], J[r['v']], float(r['d'])) for r in ok if r['v'] in J][:5 - len(sc)]
    return sc, old, [r['v'] for r in ok if r.get('src') != 'sc' and r['v'] not in J][:8 if len(sc) + len(old) < 3 else 0]


def _thumbs(win, V):
    """YouTube 最大張的縮圖 [(編號, 圖)]（直的影片在中間那一條）."""
    if not V: return []
    out = []; J = O(win).api(win, 'GET', 'videos', {'part': 'snippet', 'id': ','.join(V[:50])})
    for x in J.get('items') or []:
        t = (x.get('snippet') or {}).get('thumbnails') or {}; u = next((str(t[k]['url']) for k in ('maxres', 'standard', 'high') if (t.get(k) or {}).get('url')), '')
        if not u.startswith('https://') or not u.split('/')[2].endswith(('.ytimg.com', '.googleusercontent.com', '.ggpht.com')): continue
        c, _h, b = win._yt_http('GET', u, None, {}, 20)
        if c == 200 and b[:3] == b'\xff\xd8\xff' and len(b) < 500_000: out.append((x['id'], b))
    return out


def one(win, u):
    """找一位. 回 'ok'／'no'（找不到清楚的）／''（3060 現在不能做，等一下）."""
    d = load(win); x = d.setdefault(u, {}); want = x.pop('want', 0); used = list(x.get('used') or [])[-40:]; rnd = random.Random(f'{u}{time.time()}'); best = None; er = ''
    for _ in range(3):
        if _gone(win): break
        sc, old, V = srcs(win, u, set(used), rnd)
        if not sc and not old and not V: er = '沒有可以看的影片'; break
        T = _thumbs(win, V)
        r = win._hlp_http('helper/oldget', data={'op': 'avface', 'sc': sc, 'old': old, 'img': [[v, base64.b64encode(b).decode()] for v, b in T], 'seed': rnd.randrange(1 << 30)}, timeout=60)
        if not r.get('ok'):
            m = str(r.get('message') or ''); x['msg'] = f'3060 要更新到 {NEW} 以上' if m in ('不認得', '編號不對') else m[:80]; x['want'] = want; return ''
        t0 = time.time(); j = r['id']; r = {}
        while time.time() - t0 < 900 and not _gone(win):
            time.sleep(3); r = win._hlp_http('helper/oldget', data={'op': 'avget', 'id': j}, timeout=30)
            if r.get('st') != 'run': break
        if r.get('st') == 'hold' or not r.get('st'): x['msg'] = str(r.get('msg') or '')[:80]; x['want'] = want; return ''
        L = r.get('L') or []; L = [z for z in L if z['k'] != x.get('pk')] or L if want else L      # 重設：不要又拿到同一場（只有那一場就沒辦法）
        used += [v for v, *_ in sc] + [v for v, *_ in old] + [v for v, _b in T]; er = str(r.get('msg') or '')[:80]
        if L and (best is None or L[0]['s'] > best['s']): best = L[0]
        if best and best['s'] >= GOOD: break
    if _gone(win): x['want'] = want; return ''
    if best and best['s'] >= FAIR and win._save_avatar_bytes(u, base64.b64decode(best['b'])):
        x.update(st='ok', t=round(time.time()), s=best['s'], pk=best['k'], used=used[-40:], msg=''); x.pop('nx', None); x.pop('n', None); return 'ok'
    n = int(x.get('n') or 0) + 1; x.update(st='no' if x.get('st') != 'ok' or not want else 'ok', t=round(time.time()), n=n, nx=round(time.time() + 86400 * min(7, n)), used=used[-40:], msg=er or '找不到清楚的臉'); return 'no'


def kick(win):
    """1060 每分鐘：有還沒找過的就開一條線，一位做完歇一下."""
    if win._hlp_role() or win.__dict__.get('_oldface_on') or time.time() < float(win.__dict__.get('_oldface_nt') or 0) or M(win, 'sched').off(win, 'old_acct'): return
    win.__dict__['_oldface_on'] = True
    def go():
        try:
            while not _gone(win):
                L = todo(win)
                if not L: win.__dict__['_oldface_nt'] = time.time() + 120; return
                win.__dict__['_oldface_cur'] = L[0]; w = (load(win).get(L[0]) or {}).get('want')
                try: r = one(win, L[0])
                except Exception as ex:
                    r = ''; x = load(win).setdefault(L[0], {}); x['msg'] = f'3060 沒有回應（{type(ex).__name__}）'
                    if w: x['want'] = w                                         # 他按的重設不能不見：等一下再做
                finally: win.__dict__['_oldface_cur'] = ''; save(win)
                if not r: win.__dict__['_oldface_nt'] = time.time() + 300; return
                time.sleep(4)
        except Exception: pass
        finally: win.__dict__['_oldface_on'] = False
    threading.Thread(target=go, name='TikLiveOldFace', daemon=True).start()


def new(win, u):
    """長按 →「重設頭像」：隨機換幾場再找一張."""
    u = str(u or '')
    if not re.fullmatch(r'h_[0-9a-f]{8}', u): return {'ok': False, 'message': '只有 H 級的可以重設，其他的用他們自己的大頭照'}
    x = load(win).setdefault(u, {}); x['want'] = 1; x['msg'] = ''; save(win); win.__dict__.pop('_oldface_nt', None); kick(win)
    return {'ok': True, 't': x.get('t') or 0, 'message': '3060 去別的場次再找一張，大約一分鐘'}


def info(win, u):
    x = load(win).get(str(u)) or {}; return {'ok': True, 't': x.get('t') or 0, 'st': x.get('st') or '', 'msg': x.get('msg') or '', 'run': int(bool(x.get('want') and not x.get('msg') or win.__dict__.get('_oldface_cur') == u))}


# ---------- 3060 ----------
def h_do(win, d):
    J = win.__dict__.setdefault('_hlp_fc', {})
    if d['op'] == 'avget':
        x = J.get(str(d.get('id') or ''));
        if not x: return {'ok': True, 'st': '', 'msg': '3060 重開過'}
        if x['st'] != 'run': J.pop(str(d['id']), None)
        return {'ok': True, 'st': x['st'], 'msg': x.get('msg') or '', 'L': x.get('L') or []}
    if any(x['st'] == 'run' for x in J.values()): return {'ok': False, 'message': '3060 正在找另一位的，等一下'}
    fx = win._ai_fast_exe(); ex = win._ai_exe(); ff = win._experiment_ffmpeg()
    if not fx or not ex or not ff: return {'ok': False, 'message': '3060 的 AI 元件或唱歌實驗室還沒裝好'}
    SC, OR = M(win, 'oldsc'), M(win, 'oldrun'); rnd = random.Random(int(d.get('seed') or 0)); L = []
    tm = lambda s: sorted(rnd.uniform(.06, .94) * s for _ in range(10))         # 一場隨機看十個地方
    for v, s in (d.get('sc') or [])[:6]:
        f = SC.h_path(win, SC.jid(str(v)))
        if f: L.append({'k': str(v), 'f': str(f), 't': tm(float(s))})
    for v, j, s in (d.get('old') or [])[:6]:
        f = OR.h_file(win, str(j))
        if f: L.append({'k': str(v), 'f': str(f), 't': tm(float(s))})
    L += [{'k': str(v), 'b': str(b)} for v, b in (d.get('img') or [])[:8]]
    if not L: return {'ok': False, 'message': '3060 上找不到那幾場的檔'}
    for k in [k for k, x in J.items() if time.time() - x['t'] > 3600]: J.pop(k, None)
    i = os.urandom(8).hex(); J[i] = {'st': 'run', 't': time.time()}; threading.Thread(target=_run, args=(win, J[i], L, fx, ex, ff), name='TikLiveHelperFace', daemon=True).start(); return {'ok': True, 'id': i}


def _run(win, x, L, fx, ex, ff):
    D = win._hlp_jdir() / 'ai'; k = os.urandom(5).hex(); a, b = D / f'{k}.face.json', D / f'{k}.out.json'
    try:
        D.mkdir(parents=True, exist_ok=True); a.write_text(json.dumps(L), encoding='utf-8'); g = G(win); SD = M(win, 'sched')
        p = subprocess.Popen([str(fx[0]), 'test', str(fx[1])], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=dict(os.environ, TLM_AI_HOME=str(Path(ex).parent), TLM_AI_ARGS=json.dumps(['face', '--ff', str(ff), '--src', str(a), '--out', str(b), '--cpu'])), **g['_no_window_kwargs'](idle=True)); SD.box(win, p); t0 = time.time()
        try:
            while p.poll() is None:
                if g['_app_closing']() or time.time() - t0 > 800 or SD.job_hold(win, {'kind': 'oldget', 'st': 'run'}): p.kill(); x['msg'] = '先停'; x['st'] = 'hold'; return
                time.sleep(1)
        finally:
            if p.poll() is None: p.kill()
        x['L'] = [z for z in (json.loads(b.read_text(encoding='utf-8')).get('L') or [])[:3] if isinstance(z.get('b'), str)]; x['st'] = 'done'      # 只要前三名
    except Exception as e: x['msg'] = f'找臉沒成功（{type(e).__name__}）'; x['st'] = 'err'
    finally:
        for f in (a, b): f.unlink(missing_ok=True)
