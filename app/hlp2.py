"""🤝🤝 第二台幫手（V1.5.46，使用者 12/24：「雙通道，1060 也可以分工作給 4080，跟 3060 的模式一模一樣」）.

做法：不另外寫一套。P 是「站在第二台幫手前面的 1060」：_hlp_* 這些功能照原本的程式跑，但是網址、密碼、線、狀態、上傳鎖都用自己的一份；
其他（場次清單、硬碟忙不忙、結果存哪）都還是主程式那一份 → 兩台不會做到同一場，結果回同一個地方，紀錄只在 1060。
第二台關機／斷線：手上那場放回去，3060 或這台接著做。設定存在 helper.json 的 h2。
"""
import os, re, sys, threading, time

NAME = '4080'
_BIND = ('_stt_job', '_jh_feat')


def G(win): return sys.modules[type(win).__module__].__dict__


def nm(win):
    """第二台叫什麼：它自己報的（看顯示卡）；還沒連過就先叫 4080."""
    return str((win.__dict__.get('_hlp2_st') or {}).get('_nm') or (win._hlp_cfg().get('h2') or {}).get('nm') or NAME)


def _tx(w, t): n = nm(w); return str(t).replace('3060', n).replace('🤝 幫手', f'🤝 {n} 幫手')


def state(win):
    d = win.__dict__.get('_hlp2_st')                                            # 熱更新後照用同一份（線還在跑就不會多開一條）
    if d is None:
        d = win.__dict__['_hlp2_st'] = {'_hbk': 'hbad2', '_hlp_stlk': win.__dict__.setdefault('_hlp_stlk', threading.Lock()), '_ck': threading.Lock(), '_claim': {}, '_hlp_s': {}}
    return d


class P:
    def __init__(self, win):
        d = state(win); d['_w'] = win; object.__setattr__(self, '__dict__', d)

    def __getattr__(self, k):                                                   # 只有自己沒有的才會來這裡
        w = self.__dict__['_w']
        if k.startswith('_hlp_') or k in _BIND:
            f = getattr(type(w), k, None)
            if f is not None and hasattr(f, '__get__') and k not in w.__dict__ and not isinstance(vars(type(w)).get(k), staticmethod): return f.__get__(self, type(w))
        return getattr(w, k)

    def __setattr__(self, k, v): setattr(self.__dict__['_w'], k, v)

    def _hlp_cfg(self):
        c = self.__dict__['_w']._hlp_cfg().get('h2'); c = c if isinstance(c, dict) else {}
        return c if c.get('on', True) else dict(c, jh=False, stt=False)         # 關掉開關 → 正在跑的線做完手上那場就停

    def _hlp_cfg_set(self, d): return cfg_set(self.__dict__['_w'], d)
    def _hlp_role(self): return self.__dict__['_w']._hlp_role()
    def _hlp_wake_hint(self): return None
    def _jh_log(self, t): return self.__dict__['_w']._jh_log(_tx(self.__dict__['_w'], t))
    def _wd_log(self, t): return self.__dict__['_w']._wd_log(_tx(self.__dict__['_w'], t))
    def _hlp_err_text(self, ex): return _tx(self.__dict__['_w'], type(self.__dict__['_w'])._hlp_err_text(self, ex))

    def _hlp_ping(self, fresh=False):
        d = self.__dict__; f = type(d['_w'])._hlp_ping; c0 = d.get('_hlp_pc'); r = f(self, fresh)
        if r is None and d.get('_hlp_pc') is not c0 and self._hlp_cfg().get('ts'):   # 區網網址連不到（筆電帶出門）→ 換 Tailscale 網址；反過來也一樣
            d['_alt'] = not d.get('_alt'); r = f(self, True)
            if r is None: d['_alt'] = not d['_alt']
        S = self.__dict__['_hlp_s']
        if r and r.get('nm'): self.__dict__['_nm'] = str(r['nm'])[:24]
        if S.get('warn'): S['warn'] = _tx(self.__dict__['_w'], S['warn'])
        return r

    def _hlp_base(self):
        b = type(self.__dict__['_w'])._hlp_base(self); t = str(self._hlp_cfg().get('ts') or '').rstrip('/')
        return t if b and t and self.__dict__.get('_alt') else b

    def _hlp_http(self, path, data=None, raw=None, timeout=20):
        t0 = time.time(); r = type(self.__dict__['_w'])._hlp_http(self, path, data=data, raw=raw, timeout=timeout)
        t = str(r.get('ts') or '')[:300] if path == 'helper/peer' and isinstance(r, dict) else ''
        if t and t != self._hlp_cfg().get('ts') and re.match(r'https?://[\w.\-]+(:\d+)?/[\w\-]*$', t): cfg_set(self.__dict__['_w'], {'ts': t}, True)
        if raw is not None and len(raw) > (1 << 20):                            # 可能走外網：最多只用到設定的速度，家裡的網路留給錄影和 YouTube 上傳
            w = len(raw) / (max(1, min(200, float(self._hlp_cfg().get('bw') or 20))) * 1e6) - (time.time() - t0)
            if w > 0: time.sleep(min(16.0, w))
        return r

    def _hlp_peer_stat(self):
        r = type(self.__dict__['_w'])._hlp_peer_stat(self); r['oth'] = first(self.__dict__['_w']); return r

    def _hlp_stt_lane(self):                                                    # 字幕：一次一場（排隊 6 場以上才幫，跟 3060 一樣）
        nd = [0]
        try: self._hlp_stt_worker('hlp3', nd)
        finally:
            self.__dict__['_hlp_sl_run'] = False
            if nd[0]: self._wd_log(f'🤝 幫手的轉字幕線停了：這次幫忙轉完 {nd[0]} 場')

    def _hlp_ai_lane_start(self, info):
        ai = (info or {}).get('ai') or {}; S = self.__dict__['_hlp_s']
        try: v = tuple(int(x) for x in str(ai.get('ver') or '0').split('.'))
        except Exception: v = (0,)
        # 還沒裝 AI 元件、或裝好了但是舊了／壞了 → 叫它自己裝（一小時最多叫一次）；剛開機還沒問到版本（有檔、沒版本、沒錯誤）不算
        if ai.get('inst') != 'run' and (not ai.get('have') or ai.get('err') or (ai.get('ver') and v < self.AI_WANT)) and time.time() - float(S.get('ai_upd_t') or 0) > 3600:
            S['ai_upd_t'] = time.time()
            try: self._hlp_http('helper/aiinst', data={}, timeout=30); self._jh_log('🤖 3060 的 AI 元件：自動安裝／更新')
            except Exception as ex: S['last_err'] = _tx(self.__dict__['_w'], ex)[:120]
        c = self._jh_cfg()
        if not ai.get('ok') or self.__dict__.get('_hlp_al_run') or c.get('ai', True) is False or not c.get('on', True) or not on(self.__dict__['_w']): return
        self.__dict__['_hlp_al_run'] = True
        threading.Thread(target=self._ai_lane, name='TikLiveHlp2Ai', daemon=True).start()

    def _ai_next(self, seen):
        """下一場舊場次：先這台還有 MP4 的、再 YouTube；跳過 3060 正在做的、這輪試過的."""
        w = self.__dict__['_w']; S1 = w.__dict__.get('_hlp_s') or {}; SG = set(w._jh_sgu() or ()); C = [(True,) + tuple(r) for r in w._hlp_ai_cands(True)]
        S = self.__dict__['_hlp_s']; yc = S1.get('ai_ytc')
        if yc and w._jh_cfg().get('ai_yt', True) is not False and time.time() > float(S.get('yt_off') or 0): C += [(False,) + tuple(r) for r in yc[1]]
        CL = self.__dict__['_claim']; NA = set(w._noai() | w._jh_pz())
        for loc, _t, sid, u, fs in C:
            if sid in seen or u in SG or u in NA or w._jh_ai_p(sid).exists(): continue
            with self.__dict__['_ck']:
                CL[sid] = time.time()
                if int((S1.get('ai_now') or {}).get('sid') or 0) == int(sid): CL.pop(sid, None); continue
            return loc, sid, u, fs
        return None

    def _ai_lane(self):
        w = self.__dict__['_w']; S = self.__dict__['_hlp_s']; seen = set(); closing = G(w)['_app_closing']; ytbad = 0
        try:
            while not closing() and on(w) and self._hlp_cfg().get('jh', True) is not False and w._jh_cfg().get('ai', True) is not False and len(seen) < 60:
                if w._jh_sing_hold(): return                                    # 專注某一場：別的先停
                if w._hlp_jh_pending() and self.__dict__.get('_hlp_jl_run'): S['ai_cur'] = '⏸ 先讓新下播的場次看動作'; time.sleep(60); continue
                i = self._hlp_ping()
                if not i or not (i.get('ai') or {}).get('ok'): return
                n = self._ai_next(seen)
                if not n: return
                loc, sid, u, fs = n; seen.add(sid)
                try:
                    S['ai_cur'] = f'#{sid} @{u} 🤖 AI 看跳舞' + ('' if loc else '（YouTube）')
                    ok = self._hlp_remote_ai(fs, sid, u) if loc else self._hlp_ai_yt(sid, u)
                    if ok:
                        w._jh_ai_apply(sid, rescore=True); S['ai_done'] = int(S.get('ai_done') or 0) + 1
                        if not loc: w._jh_ai_yt_items(sid, u); ytbad = 0
                    elif ok is None: return
                    elif not loc:                                               # YouTube 的串流網址跟拿的人的網路綁在一起：第二台不在家裡的網路就讀不到 → 連兩場不行，一天內不再試
                        ytbad += 1
                        if ytbad >= 2: S['yt_off'] = time.time() + 86400; self._jh_log('🤖 3060 讀不到 YouTube 的舊場次（不在同一個網路）→ 這種留給另一台，它只做這台有檔案的')
                except Exception as ex: self._jh_log(f'@{u} #{sid} 🤖 3060 補跑 AI 沒成功：{ex}')
                finally: self.__dict__['_claim'].pop(sid, None)
        finally:
            S['ai_cur'] = ''; self.__dict__['_hlp_al_run'] = False


def on(win):
    c = win._hlp_cfg().get('h2')
    return bool(isinstance(c, dict) and c.get('on', True) and c.get('url'))


def took(win, sid):
    """3060 的 AI 線要拿這場之前問：第二台正在做嗎."""
    d = win.__dict__.get('_hlp2_st')
    return bool(d and sid in d['_claim'])


def tick(win):
    """每分鐘（主執行緒，只看旗標）：第二台醒著就開它的線."""
    if on(win) and not win._hlp_role(): P(win)._hlp_lane_tick()


def cfg_set(win, d, own=False):
    c = dict(win._hlp_cfg()); o = c.get('h2') if isinstance(c.get('h2'), dict) else {}; h = dict(o)
    if 'url' in d:
        u = str(d.get('url') or '').strip()[:300]
        if u != h.get('url'): h.pop('ts', None); state(win).pop('_alt', None)   # 換了一台 → 舊的 Tailscale 網址不能再用
        h['url'] = u
    if own: h['ts'] = d['ts']                                                   # 只有它自己報的才收，網頁不能改
    if str(d.get('hpw') or ''): h['pw'] = str(d['hpw'])[:200]
    for k in ('on', 'stt', 'jh'):
        if k in d: h[k] = bool(d[k])
    for k, a, b, df in (('pre', 1, 8, 2), ('bw', 1, 200, 20)):
        if k in d:
            try: h[k] = max(a, min(b, int(float(d[k]))))
            except Exception: h[k] = df
    h.setdefault('stt', True); h.setdefault('pre', 2)
    def key(u): return re.sub(r'^https?://', '', str(u or '').split('?')[0].split('#')[0]).split('/')[0].lower()
    if h.get('url') and key(h['url']) == key(c.get('url')): return {'ok': False, 'message': '這個網址跟第一台幫手是同一台，要填另一台的網址'}
    c['h2'] = h
    try:
        p = win._hlp_path(); p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp'); tp.write_text(G(win)['json'].dumps(c, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)
    except Exception as ex: return {'ok': False, 'message': f'存檔失敗：{ex}'}
    win.__dict__['_hlp_c'] = c
    if own: return {'ok': True}
    state(win).pop('_hlp_pc', None)
    return {'ok': True, 'message': '第二台幫手存好了' + ('，一分鐘內開始分工作' if h.get('url') and h.get('on', True) else '')}


def _jb(i): return [{k: x.get(k) for k in ('st', 'k', 'pct', 'sec', 'label', 'gb', 'min')} for x in ((i or {}).get('jobs') or [])[:6]]


def _use(i): u = (i or {}).get('use') or {}; return {k: u.get(k) for k in ('cpu_all', 'ram_all', 'gpu_all')}


def first(win):
    """第一台（3060）給第二台的畫面看；沒有網址、密碼."""
    q = win.__dict__.get('_hlp_pc'); i = q[1] if q and time.time() - q[0] < 180 else None; S = win.__dict__.get('_hlp_s') or {}
    if not win._hlp_cfg().get('url'): return None
    return {'name': str((i or {}).get('nm') or '3060'), 'awake': bool(i), 'gpu': (i or {}).get('gpu', ''), 'jobs': _jb(i), 'use': _use(i), 'cur': S.get('cur') or '', 'ai_cur': S.get('ai_cur') or '',
            'stat': {k: S.get(k) for k in ('done', 'jh_done', 'ai_done', 'last_err')}}


def second(win):
    """第二台（4080）給 3060 的畫面看；還沒設定回 None."""
    p = pub(win)
    return dict({k: p[k] for k in ('name', 'on', 'awake', 'gpu', 'cur', 'ai_cur', 'use')}, jobs=_jb(p), stat={k: p['stat'].get(k) for k in ('done', 'jh_done', 'ai_done', 'last_err')}) if p['url'] else None


def pub(win):
    """給畫面看的（密碼不回傳、不連線，只看上次問到的）."""
    c = win._hlp_cfg().get('h2'); c = c if isinstance(c, dict) else {}; d = win.__dict__.get('_hlp2_st') or {}; S = d.get('_hlp_s') or {}; q = d.get('_hlp_pc')
    i = q[1] if q and time.time() - q[0] < 180 else None
    return {'name': nm(win), 'url': c.get('url', ''), 'has_pw': bool(c.get('pw')), 'on': c.get('on', True), 'stt': c.get('stt', True), 'jh': c.get('jh', True), 'pre': c.get('pre', 2), 'bw': c.get('bw', 20),
            'awake': bool(i), 'gpu': (i or {}).get('gpu', ''), 'ver': (i or {}).get('ver', ''), 'ai': (i or {}).get('ai') or {}, 'jobs': (i or {}).get('jobs') or [],
            'use': _use(i), 'cur': S.get('cur') or '', 'ai_cur': S.get('ai_cur') or '', 'stat': {k: S.get(k) for k in ('done', 'fail', 'jh_done', 'jh_fail', 'jh_gb', 'ai_done', 'last_ok', 'last_err', 'warn')}}


def test(win):
    h = P(win); r = h._hlp_ping(fresh=True); S = h.__dict__['_hlp_s']
    if not r: return {'ok': False, 'message': '✖ 連不到：' + str(S.get('last_err') or '睡著了、網址或密碼不對')}
    a = r.get('ai') or {}
    return {'ok': True, 'message': f"✔ 連到了：{r.get('gpu')}、V{r.get('ver')}" + ('' if r.get('role') == 'helper' else '（⚠ 那台還沒設成「幫手版」）') + ('' if a.get('ok') else '（AI 元件還沒裝好，會自己裝）') + (f"\n⚠ {S['warn']}" if S.get('warn') else '')}
