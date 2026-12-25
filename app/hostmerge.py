"""🔗 改過帳號的主播：把封存的舊帳號合併到現在的新帳號（V1.5.75，使用者 12/25：「改過帳號的，我想合併到他新的帳號…以現在正在上面等級、分類裡的人」）.

做的事：舊帳號的場次改掛到新帳號（YouTube、截圖、字幕、留言、禮物都跟著場次走），精華、唱歌、搜尋資料的主播也一起改；舊帳號離開封存和主播清單，不再去問。
等級、分類照新帳號。不刪任何檔案。每次都記下動了哪些場次（_DB_SSD/host_merge.json），可以拆回來。
"""
import json, os, sqlite3, sys, threading, time
from pathlib import Path

_LK = threading.Lock()


def G(win): return sys.modules[type(win).__module__].__dict__
def _p(win): return Path(G(win)['PACKAGE_ROOT']) / '_DB_SSD' / 'host_merge.json'


def load(win):
    try: d = json.loads(_p(win).read_text(encoding='utf-8'))
    except FileNotFoundError: d = []
    return d if isinstance(d, list) else []                                     # 檔案壞掉：丟例外，不合併（免得把以前的紀錄蓋掉）


def save(win, L):
    p = _p(win); p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp')
    tp.write_text(json.dumps(L, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)


def olds(win, u):
    """這位合併過哪些舊帳號（給長按選單）."""
    try: return [{'id': x['id'], 'u': x['old'], 'name': x.get('oname') or x['old'], 'n': len(x['sids']), 't': x['t']} for x in load(win) if x.get('st') != 'undo' and str(x['new']).casefold() == str(u).casefold()]
    except Exception: return []


def _name(win, u): return str((getattr(win, 'streamer_names', {}) or {}).get(u, u) or u)


def _who(win, u):
    k = str(u or '').strip().lstrip('@').casefold()
    return next((x for x in win._roster_ids() if str(x).casefold() == k), '')


def _old(win, u):
    """舊的那一位：主播清單裡的；或 H 級（V1.5.88 舊 YouTube 帳號收進來的，不在清單上）."""
    k = str(u or '').strip().lstrip('@').casefold()
    return _who(win, u) or next((x for x, g in (win._rv_grades() or {}).items() if isinstance(g, dict) and g.get('g') == 'H' and str(x).casefold() == k), '')


def _is_h(win, u): return (win._rv_grades() or {}).get(u, {}).get('g') == 'H'


def _like(a, b):
    """名字像不像（把像的排前面，只是方便選）."""
    A, B = [{c for c in str(x).casefold() if c.isalnum()} for x in (a, b)]
    return len(A & B) / max(1, min(len(A), len(B))) if A and B else 0.0


def _facts(win):
    """{帳號小寫: (幾場, 第一次, 最後一次開播)}；{帳號: 分類名字}（背景執行緒）."""
    F = {}; C = {}; dt = G(win)['datetime']
    def ts(v):
        try: return round(dt.fromisoformat(str(v)[:19].replace(' ', 'T')).timestamp())
        except Exception: return 0
    try:
        for u, n, a, b in win._web_db('SELECT username,COUNT(*),MIN(started_at),MAX(started_at) FROM sessions GROUP BY username COLLATE NOCASE'): F[str(u).casefold()] = (int(n), ts(a), ts(b))
    except Exception: pass
    try: nm = {c['id']: c['name'] for c in win._cats()}; C = {u: nm.get(i, '') for u, i in win._cat_of().items()}
    except Exception: pass
    return F, C


def pick(win, old):
    o = _old(win, old); PZ = win._paused() or {}; GR = win._rv_grades() or {}; on = _name(win, o); F, C = _facts(win); ES = dict(getattr(win, 'engine_status', {}) or {})
    def ex(u): f = F.get(str(u).casefold()) or (0, 0, 0); return {'c': f[0], 'a': f[1], 'b': f[2], 'cat': C.get(u, ''), 'live': int(ES.get(u) == 'LIVE')}
    L = [{'u': u, 'name': _name(win, u), 'g': str((GR.get(u) or {}).get('g') or ''), 's': round(max(_like(on, _name(win, u)), _like(o, u)), 2), **ex(u)} for u in win._roster_ids() if u != o and u not in PZ]
    L.sort(key=lambda x: (-x['s'], x['name'])); return {'ok': bool(o), 'u': o, 'name': on, 'me': {'u': o, 'name': on, 'g': str((GR.get(o) or {}).get('g') or ''), **ex(o)}, 'L': L, 'message': '' if o else '主播清單裡沒有這位'}


def check(win, old, new):
    o, n = _old(win, old), _who(win, new); PZ = win._paused() or {}
    if not o: return o, n, '主播清單裡沒有這個舊帳號'
    if o not in PZ and not _is_h(win, o): return o, n, '只能合併「封存」的主播，先把舊帳號封存'
    if not n or n == o: return o, n, '先選他現在的新帳號'
    if n in PZ: return o, n, '新帳號也封存著，請選正在監控的那個'
    if (getattr(win, 'engine_status', {}) or {}).get(o) == 'LIVE': return o, n, '舊帳號那一場還沒收尾，等幾分鐘再試'
    if win._purge_state().get('running'): return o, n, '正在刪檔案，等它做完再合併'
    return o, n, ''


def sess(win, o): return [(int(a), str(b or '')) for a, b in win._web_db('SELECT id,streamer_name FROM sessions WHERE username=? COLLATE NOCASE ORDER BY id', (o,))]


def preview(win, old, new):
    o, n, why = check(win, old, new)
    if why: return {'ok': False, 'message': why}
    S = {s for s, _ in sess(win, o)}; ready = {}
    for it in list(win._yt_q()['items']):
        if int(it['sid']) in S: ready.setdefault(int(it['sid']), []).append(it.get('state'))
    yt = {s for s, x in ready.items() if any(v == 'ready' for v in x)}; vi = win._vb_index() or {}; raw = [s for s in S if vi.get(s) and s not in yt]
    g = str((win._rv_grades().get(n) or {}).get('g') or ''); gd = next((x for x in win._rv_gdefs() if x['k'] == g), None)
    items = [x for x in (win._jh_load('items', {}) or {}).values() if int(x.get('sid') or 0) in S]
    return {'ok': True, 'o': o, 'n': n, 'on': _name(win, o), 'nn': _name(win, n), 'g': g, 'gy': int(bool(gd and gd.get('yt'))), 'og': str((win._rv_grades().get(o) or {}).get('g') or ''),
            'sess': len(S), 'yt': len(yt), 'raw': len(raw), 'clips': len(items), 'gdel': (win._ret_days_eff() or {}).get(g)}


def _relabel(win, sids, u):
    """精華、AI、唱歌、搜尋、手機匯入：照場次編號把主播改成 u."""
    K = {str(s) for s in sids}; S = win._jh_S()
    for k in ('items', 'done', 'gdone', 'tdone', 'sdone', 'sg2done'):
        try:
            D = win._jh_load(k, {}); hit = 0
            with S['lk']:
                for kk, x in D.items():
                    if isinstance(x, dict) and 'u' in x and str(x.get('sid') if k == 'items' else kk) in K and x['u'] != u: x['u'] = u; hit += 1
            if hit: win._jh_save(k)
        except Exception: G(win)['traceback'].print_exc()
    d = win._jh_vec_dir()
    for s in K:
        p = d / f'{s}.json'
        try:
            if p.is_file():
                j = json.loads(p.read_text(encoding='utf-8'))
                if j.get('u') != u: j['u'] = u; tp = p.with_suffix('.mtmp'); tp.write_text(json.dumps(j, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)
        except Exception: pass
    try:
        sl = G(win)['_side_module']('singlab'); I = sl.index(win); hit = 0
        with sl.L(win)['lk']:
            for r in I:
                if str(r.get('sid')) in K and r.get('u') != u: r['u'] = u; hit += 1
            if hit: sl.idx_save(win)
    except Exception: pass
    try:
        hit = 0
        for it in win._phr_db()['items'].values():
            if str(it.get('psid') or '') in K and it.get('u') != u: it['u'] = u; hit += 1
        if hit: win._phr_save()
    except Exception: pass


def _move(win, rows):
    """rows=[(sid, 帳號, 名字)]；一次 100 場、很快就提交，不占著資料庫."""
    con = sqlite3.connect(str(G(win)['DB_PATH']), timeout=60)
    try:
        con.execute('PRAGMA busy_timeout=60000')
        for i in range(0, len(rows), 100):
            con.executemany('UPDATE sessions SET username=?, streamer_name=? WHERE id=?', [(u, nm, s) for s, u, nm in rows[i:i + 100]]); con.commit(); time.sleep(0.05)
    finally: con.close()


def _ui(win, fn):
    """到畫面執行緒做（主播清單只能在那裡改）."""
    ev = threading.Event(); box = {}
    def go():
        try: box['r'] = fn()
        except Exception as ex: box['e'] = f'{type(ex).__name__}: {ex}'
        ev.set()
    win._ui_call.emit(go)
    if not ev.wait(60): return '主程式沒有回應'
    return box.get('e') or ''


def _fresh(win, *us):
    try:
        win.__dict__.get('_vb_idx', {}).update(t=0); win.__dict__.get('_web_rf_cache', {}).clear()
        for k in ('_ytgr_c', '_s_users_c'): win.__dict__.pop(k, None)
        for u in us: win.__dict__.get('_rv_tlc', {}).pop(str(u).lower(), None)
        win._lib_invalidate(); win._ui_call.emit(lambda: win._cats_kick())
    except Exception: pass


def run(win, old, new):
    if not _LK.acquire(blocking=False): return {'ok': False, 'message': '上一個還在合併，等一下'}
    try:
        o, n, why = check(win, old, new)
        if why: return {'ok': False, 'message': why}
        L = load(win); S = sess(win, o); on, nn = _name(win, o), _name(win, n); bz = win._busy_session_ids()
        if any(s in bz for s, _ in S): return {'ok': False, 'message': '舊帳號有一場還在收尾，等幾分鐘再試'}
        gr = win._rv_grades(); of = win._cat_of()
        h_ = _is_h(win, o); R = next((x for x in L if x.get('st') == 'run' and x['old'] == o and x['new'] == n), None)
        if R is None: R = {'id': f'{int(time.time() * 1000):x}', 't': round(time.time()), 'old': o, 'new': n, 'oname': on, 'sids': [], 'g': gr.get(o), 'cat': of.get(o, ''), 'pt': (win._paused() or {}).get(o), 'st': 'run'}; L.append(R)
        have = {s for s, _ in R['sids']}; R['sids'] += [[s, nm] for s, nm in S if s not in have]; save(win, L)      # 先記下來（中途斷電再按一次就接著做、也拆得回來）
        _move(win, [(s, n, nn) for s, _ in S]); _relabel(win, [s for s, _ in R['sids']], n)
        def ui_h():                                                             # H 級：本來就不在主播清單，只要拿掉等級
            with G(win)['_RV_LOCK']: gr.pop(o, None)
            win._rv_save()
        def ui():
            r = win._roster_remove_many([o], why='合併到 @' + n)                  # 先離開清單、再離開封存：中間出錯也不會變成又開始監控舊帳號
            if _who(win, o): raise RuntimeError(str((r or {}).get('message') or '主播清單拿不掉舊帳號'))
            win._paused().pop(o, None); win._paused_save(); win._pzlog_add(o, 'merge', '→ @' + n)
            with G(win)['_RV_LOCK']: gr.pop(o, None)
            win._rv_save()
        e = _ui(win, ui_h if h_ else ui)
        if e: return {'ok': False, 'message': f'場次都合併好了，但舊帳號還在清單上（{e}），再按一次就好'}
        R['st'] = 'ok'; save(win, L); _fresh(win, o, n); win._wd_log(f'🔗 合併主播：{on}（@{o}）→ {nn}（@{n}），{len(R["sids"])} 場')
        return {'ok': True, 'n': len(R['sids']), 'message': f'{on} 的 {len(R["sids"])} 場已經合併到 {nn}'}
    finally: _LK.release()


def undo(win, rid):
    if not _LK.acquire(blocking=False): return {'ok': False, 'message': '上一個還在做，等一下'}
    try:
        L = load(win); R = next((x for x in L if x['id'] == str(rid) and x.get('st') != 'undo'), None)
        if not R: return {'ok': False, 'message': '找不到這次合併的紀錄'}
        o, n = R['old'], R['new']; cur = {s for s, _ in sess(win, n)}; back = [(s, o, nm) for s, nm in R['sids'] if s in cur]
        def ui():
            g = G(win)
            if (R.get('g') or {}).get('g') == 'H':
                with g['_RV_LOCK']: win._rv_grades()[o] = R['g']
                win._rv_save(); win.streamer_names[o] = R.get('oname') or o; return
            win._paused()[o] = R.get('pt') or time.time(); win._paused_save(); win._pzlog_add(o, 'pause', '拆開合併')      # 先封存再放回清單，不會開始監控
            if not _who(win, o):
                it = g['QListWidgetItem'](); it.setData(g['Qt'].UserRole, o); it.setCheckState(g['Qt'].Checked); win.stream_list.addItem(it); win.streamer_names[o] = R.get('oname') or o
            if R.get('g'):
                with g['_RV_LOCK']: win._rv_grades()[o] = R['g']
                win._rv_save()
            win.save_streamer_library(); win.update_selected_count(); win.update_pending_tiles(); win.rebuild_streamer_manager_page(); win._write_portable_settings()
        e = _ui(win, ui)
        if e: return {'ok': False, 'message': '沒有拆：' + e}
        _move(win, back); _relabel(win, [s for s, _u, _n in back], o); R['st'] = 'undo'; save(win, L); _fresh(win, o, n)
        win._wd_log(f'🔗 拆開合併：@{o} 從 @{n} 拆回來，{len(back)} 場'); return {'ok': True, 'n': len(back), 'message': f'拆回來了：{R.get("oname") or o} 的 {len(back)} 場，放回封存'}
    finally: _LK.release()
