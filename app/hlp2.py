"""🤝🤝 第二台幫手（V1.5.46，使用者 12/24：「雙通道，1060 也可以分工作給 4080，跟 3060 的模式一模一樣」）.

做法：不另外寫一套。P 是「站在第二台幫手前面的 1060」：_hlp_* 這些功能照原本的程式跑，但是網址、密碼、線、狀態、上傳鎖都用自己的一份；
其他（場次清單、硬碟忙不忙、結果存哪）都還是主程式那一份 → 兩台不會做到同一場，結果回同一個地方，紀錄只在 1060。
第二台關機／斷線：手上那場放回去，3060 或這台接著做。設定存在 helper.json 的 h2。
"""
import os, re, shutil, subprocess, sys, threading, time
from pathlib import Path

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
        # 關掉開關 → 正在跑的線做完手上那場就停；在外面的網路／只做 YouTube → 不從 1060 傳檔（家裡上傳留給 YouTube）
        return c if c.get('on', True) and (self.mode() == 'all' or self.mode() == 'auto' and not self.far()) else dict(c, jh=False, stt=False)

    def mode(self): return self.raw().get('mode') or 'yt'                        # V1.5.51 使用者 12/25：「4080 不做 1060 的了，全部做 YouTube，以後也不會再做」

    def raw(self): c = self.__dict__['_w']._hlp_cfg().get('h2'); return c if isinstance(c, dict) else {}

    def kind(self):
        """V1.6.56 使用者 12/29 03:44 說對：「只有公司的 Wi-Fi 要省流量，家裡和手機熱點都可以全速」→ home 家裡、co 公司、ok 你說可以全速的、new 還沒說過的（先省著）、'' 不知道."""
        d = self.__dict__; n = d.get('_net') or {}; T = self.raw().get('nets') or {}; me = net_id(d['_w'])
        if n.get('g') and n['g'] == me.get('g'): return 'home'
        t = T.get(n.get('n') or '-') or T.get(n.get('g') or '-')
        return t if t in ('co', 'ok') else 'new' if d.get('_far') or n.get('g') and me.get('g') else 'home'      # 路由器不一樣：公司跟家裡的區網位址剛好一樣也分得開

    def save(self):
        """要不要省流量：公司，或還沒說過是哪裡的新網路."""
        return self.kind() in ('co', 'new')

    def far(self):
        """第二台不在家裡的網路（帶去公司、用手機網路）：區網位址不是同一段，或剛量到傳檔每秒不到 3 MB."""
        d = self.__dict__
        return bool(d.get('_far')) or time.time() < float(d.get('_slow') or 0) or self.kind() == 'co'

    def _hlp_why(self):
        if self.mode() == 'yt': return ('只做 YouTube 舊場次',) * 2
        if self.far() and self.mode() != 'all': return ('在外面的網路：不傳檔，只看 YouTube 舊場次',) * 2
        return type(self.__dict__['_w'])._hlp_why(self)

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
        if r: self.__dict__['_net'] = r['net'] if isinstance(r.get('net'), dict) else {}
        if r and r.get('lan') is not None:
            n24 = lambda L: {str(x).rsplit('.', 1)[0] for x in L or []}
            try: a, b = n24(self.__dict__['_w']._hlp_lan_ips()), n24(r['lan']); self.__dict__['_far'] = bool(a and b and not a & b)
            except Exception: pass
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
            v = len(raw) / 1e6 / max(.01, time.time() - t0); L = self.__dict__.setdefault('_spd', []); L.append(v); del L[:-4]
            if len(L) >= 4 and sorted(L)[2] < 3: self.__dict__['_slow'] = time.time() + 1800; L.clear()   # 半小時後再試
            w = len(raw) / (max(1, min(200, float(self._hlp_cfg().get('bw') or 20))) * 1e6) - (time.time() - t0)
            if w > 0: time.sleep(min(16.0, w))
        return r

    def _hlp_peer_stat(self):
        r = type(self.__dict__['_w'])._hlp_peer_stat(self); r['h_stt'], r['h_jh'] = bool(self.raw().get('stt', True)), self.raw().get('jh', True) is not False; r['oth'] = first(self.__dict__['_w']); return r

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
        if self._hlp_cfg().get('jh', True) is not False:
            self.__dict__['_hlp_al_run'] = True
            threading.Thread(target=self._ai_lane, args=(True,), name='TikLiveHlp2Ai', daemon=True).start()

    def _yt_tick(self):
        """每分鐘：第二台醒著、AI 裝好 → 開 YouTube 舊場次那條線（兩場一起：一場在下載、一場在看）."""
        d = self.__dict__; S = d['_hlp_s']
        try:
            i = self._hlp_ping()
            if not i: S['yt_why'] = '連不到'; return
            if i.get('role') != 'helper': S['yt_why'] = '那台還沒設成幫手版'; return
            self._stt_auto(i)
            if self.raw().get('jh', True) is False or self._hlp_cfg().get('jh', True) is False: self._hlp_ai_lane_start(i)   # 不傳檔的時候，AI 元件也要顧
            c = self._jh_cfg()
            y = '那台的 AI 元件還不能用' if not (i.get('ai') or {}).get('ok') else '沒勾 YouTube 舊場次' if self.raw().get('yt', True) is False else '精華或 AI 判斷關著' if c.get('ai', True) is False or not c.get('on', True) else f"YouTube 擋下載或連續讀不到：休息到 {time.strftime('%H:%M', time.localtime(float(S.get('yt_off') or 0)))}，到時候自己接著做" if time.time() < float(S.get('yt_off') or 0) else ''
            y = y or G(d['_w'])['_side_module']('sched').off(self, 'yt_old')     # V1.5.67 🚦
            y = y or G(d['_w'])['_side_module']('oldpre').first(d['_w'], self)          # V1.6.49 4080 先做 TPC20001
            y = y or G(d['_w'])['_side_module']('help60').why(d['_w'], self)            # V1.6.64 1060 有事先幫 1060
            if y: S['yt_why'] = y; return
            for k in ('_y1', '_y2'):
                if not d.get(k): d[k] = True; threading.Thread(target=self._ai_lane, args=(False, k), name='TikLiveHlp2Yt', daemon=True).start(); time.sleep(3)
        except Exception as ex: S['yt_why'] = f'出錯：{type(ex).__name__} {ex}'[:120]
        finally: d['_yt_ck'] = False

    def _stt_auto(self, i):
        """V1.5.51 使用者 12/25：「4080 沒有裝字幕，不知道怎麼裝」→ 勾了轉字幕、在家裡的網路 → 1060 叫它自己裝（辨識程式＋模型約 0.6 GB，再裝顯示卡加速約 0.7 GB）；一步一小時最多叫一次."""
        S = self.__dict__['_hlp_s']
        if self.mode() == 'yt' or self.raw().get('stt', True) is False or (i.get('stt') and i.get('gpu') != 'CPU'): S['stt_why'] = ''; return
        if self.save(): S['stt_why'] = '在公司（或還沒說是哪裡）的網路，先不裝'; return
        k = 'cuda' if i.get('stt') else 'install'; S['stt_why'] = '正在裝顯示卡加速（約 670 MB）' if i.get('stt') else '正在裝轉字幕（約 600 MB）'
        if time.time() - float(S.get('stt_t_' + k) or 0) < 3600: return
        S['stt_t_' + k] = time.time()
        try: r = self._hlp_http('stt/' + k, data={}, timeout=30); self._jh_log(f"🎙 3060 {S['stt_why']}：{r.get('message') or ''}")
        except Exception as ex: S['stt_why'] = f'叫它裝轉字幕沒成功：{str(ex)[:80]}'

    def _ai_next(self, seen, loc):
        """下一場舊場次（loc＝這台還有 MP4；不然 YouTube）；跳過 3060 正在做的、這輪試過的、另一條線拿走的."""
        w = self.__dict__['_w']; S1 = w.__dict__.setdefault('_hlp_s', {}); SG = set(w._jh_sgu() or ())
        if loc: C = w._hlp_ai_cands(True)
        else:
            with self.__dict__['_ck']:
                yc = S1.get('ai_ytc')
                if not yc or time.time() - yc[0] > 86400: yc = S1['ai_ytc'] = (time.time(), w._hlp_ai_cands(False))   # 一天整理一次，跟 3060 那條線共用
            C = yc[1]
        CL = self.__dict__['_claim']; NA = set(w._noai() | w._jh_pz()); n = 0; got = None; FL = {} if loc else self.__dict__['_hlp_s'].setdefault('yt_fl', {})   # 沒成功的隔一天再試
        for _t, sid, u, fs in C:
            if sid in seen or u in SG or u in NA or time.time() - FL.get(sid, 0) < 86400 or w._jh_ai_p(sid).exists(): continue
            n += 1
            if got: continue
            with self.__dict__['_ck']:
                if sid in CL: continue
                CL[sid] = time.time()
                if int((S1.get('ai_now') or {}).get('sid') or 0) == int(sid): CL.pop(sid, None); continue
            got = (sid, u, fs)
        if not loc:
            Z = self.__dict__['_hlp_s']; Z['ytq'] = n
            if not got: Z['yt_why'] = f'YouTube 上沒看過 AI 的舊場次：{len(C)} 場' + (f'，其中 {len(C) - n} 場已經看完、或那位主播不給 AI 看、或今天沒成功' if C else '（都看完了）')
        return got

    def _hlp_ai_yt(self, sid, u): return yt_one(self, self.__dict__['_w'], sid, u, self.raw().get('yr') or (1 if self.save() else 5))

    def _ai_lane(self, loc, flag='_hlp_al_run'):
        w = self.__dict__['_w']; S = self.__dict__['_hlp_s']; seen = set(); closing = G(w)['_app_closing']; cur = S.setdefault('cur2', {})
        try:
            while not closing() and on(w) and w._jh_cfg().get('ai', True) is not False and len(seen) < 60:
                if loc and w._jh_sing_hold(): return                            # 專注某一場：別的先停（YouTube 舊場次不搶 3060，不用停）
                if loc and self._hlp_cfg().get('jh', True) is False: return
                if not loc and (self.raw().get('yt', True) is False or time.time() < float(S.get('yt_off') or 0)): return
                if not loc and self is not w and G(w)['_side_module']('oldpre').first(w, self): return      # V1.6.49
                if not loc and self is not w:                                   # V1.6.64
                    y6 = G(w)['_side_module']('help60').why(w, self)
                    if y6: S['yt_why'] = y6; return
                if loc and w._hlp_jh_pending() and self.__dict__.get('_hlp_jl_run'): cur[flag] = '⏸ 舊場次先等新下播的'; time.sleep(60); continue
                if G(w)['_side_module']('sched').off(self, 'ai_dance' if loc else 'yt_old'): return   # V1.5.67 🚦 這台的這個功能在效能調度按了先停
                i = self._hlp_ping()
                if not i or not (i.get('ai') or {}).get('ok'): return
                n = self._ai_next(seen, loc)
                if not n: return
                if not loc: S['yt_why'] = ''
                sid, u, fs = n; seen.add(sid)
                try:
                    cur[flag] = ('🤖 看跳舞' if loc else '▶ YouTube') + f" {G(w)['_side_module']('oldrun').tag(sid)} @{u}"
                    ok = self._hlp_remote_ai(fs, sid, u) if loc else self._hlp_ai_yt(sid, u)
                    if ok:
                        w._jh_ai_apply(sid, rescore=True); S['ai_done'] = int(S.get('ai_done') or 0) + 1
                        if not loc: S['yt_seg'] = int(S.get('yt_seg') or 0) + int(w._jh_ai_yt_items(sid, u) or 0)
                    elif ok is None: return
                except Exception as ex: self._jh_log(f'@{u} #{sid} 🤖 3060 補跑 AI 沒成功：{ex}')
                finally: self.__dict__['_claim'].pop(sid, None)
        except Exception as ex:
            if not loc: S['yt_why'] = f'出錯：{type(ex).__name__} {ex}'[:120]
            self._jh_log(f'🤖 3060 舊場次的線出錯：{type(ex).__name__} {ex}')
        finally:
            cur.pop(flag, None); self.__dict__[flag] = False


# ---------- 幫手那一邊：自己從 YouTube 下載來看 ----------
def yt_start(win, d):
    """POST helper/aiyt：{vid, rate, …} → 下載 480P 到收檔資料夾 → AI 看 → 刪掉. 只收影片編號，不收網址."""
    vid = str(d.get('vid') or '')
    if not win._hlp_role(): return {'ok': False, 'message': '這台不是幫手版'}
    if 'opt' in d and not vid: return G(win)['_side_module']('ailab').h_opt(win, d['opt'])      # V1.6.50 平常看跳舞用哪一種
    if not re.fullmatch(r'[A-Za-z0-9_-]{11}', vid): return {'ok': False, 'message': '影片編號不對'}
    if not win._ai_exe(): return {'ok': False, 'message': '這台還沒裝 AI 判斷元件'}
    ff = win._experiment_ffmpeg()
    if not ff: return {'ok': False, 'message': '這台沒有 FFmpeg'}
    try: rate = max(0.2, min(100.0, float(d.get('rate') or 1)))
    except Exception: rate = 1.0
    try: gap = max(0.0, min(600.0, float(d.get('gap') if d.get('gap') is not None else YT_GAP)))
    except Exception: gap = YT_GAP
    J = win.__dict__.setdefault('_hlp_j', {}); pre = bool(d.get('pre'))          # V1.6.20 🗄 pre＝先看好、等上傳（算在「舊 YouTube 帳號」）
    if pre:                                                                     # 1060 重開過又問同一部：回原本那一件，不要抓兩次
        j_ = next((j for j, v in list(J.items()) if v.get('prk') == vid + 'yt' and v.get('st') in ('wait', 'run', 'done') and not v.get('cancel')), '')
        if j_: return {'ok': True, 'id': j_}
    jid = os.urandom(8).hex()
    x = J[jid] = dict({'st': 'wait', 'pct': 0, 't': time.time(), 'cancel': False, 'kind': 'pre' if pre else 'aiurl', **({'prk': vid + 'yt'} if pre else {}), 'label': str(d.get('label') or '')[:80], 'step': '▶ 等著下載', **({'lo': 1} if d.get('lo') else {}), **({'kind': 'ai', 'ab': G(win)['_side_module']('ailab').ways(d['ab']), 'cut': [float(q) for q in (d.get('cut') or [0, 900])[:2]]} if d.get('ab') else {})}, **{k: str(d.get(k))[:120] for k in ('who', 'fn', 'sid') if d.get(k)})
    threading.Thread(target=_yt_run, args=(win, jid, x, vid, ff, rate, gap), name='TikLiveHelperYt', daemon=True).start()
    return {'ok': True, 'id': jid}


# V1.5.63 使用者 12/25：「稍微不要那麼機器人的取檔案」——4080 一部接一部、分秒不差地抓，一天被 YouTube 擋了兩次（要它證明不是機器人），一擋就停 2 小時。
# 做法只有「放慢、被擋就馬上停」：不假裝成別的東西、不帶登入、不換網路。
YT_GAP = 40.0                                                                   # 一部抓完到下一部開始，平均歇幾秒（實際是這個數的 0.5～1.5 倍，每次不一樣）
YT_SOFT = ['--sleep-requests', '1', '--retry-sleep', 'linear=1::2', '--retry-sleep', 'fragment:exp=1:20']   # 問 YouTube 的每個請求之間隔 1 秒；重試之間要等（越等越久），不要連著撞
YT_BLK = ('被 YouTube 擋下來', '太頻繁被限速')
YT_REST = (1800, 3600, 7200, 14400)                                             # 被擋的第 1、2、3、4 次以上（中間沒有成功過）各休息多久


def _yt_pause(win, x):
    """上一部抓完以後歇一下再抓下一部（在「一次只下載一部」的鎖裡面等，所以兩條線共用）."""
    t = float(win.__dict__.get('_yt_dl_next') or 0)
    while time.time() < t and not x.get('cancel'):
        x['step'] = f'▶ 歇一下再抓下一部（{int(t - time.time()) + 1} 秒）'; time.sleep(min(1.0, max(0.05, t - time.time())))


def _yt_paced(win, gap, blocked=False):
    """這一部抓完了（成功或失敗）：決定下一部最早什麼時候可以開始。被 YouTube 擋：這台自己至少等 5 分鐘（1060 還會叫它休息更久）."""
    import random
    g = random.uniform(0.5, 1.5) * float(gap or 0)
    win.__dict__['_yt_dl_next'] = time.time() + (max(300.0, g) if blocked else g)


def _yt_tool(win, x, old=False):
    """yt-dlp＋Deno（官方 GitHub）：沒有就自己裝；old＝下載失敗而且已經 7 天沒更新 → 換最新版."""
    y, dn = win._ytdlp_paths()
    if y and dn and not (old and time.time() - y.stat().st_mtime > 7 * 86400): return None if old else (y, dn)
    win._ytdlp_install(); t0 = time.time()
    while time.time() - t0 < 1200 and not x.get('cancel'):
        st = win._ytdlp_state(); x['step'] = '▶ 裝 YouTube 下載工具：' + str(st.get('inst_msg') or '')
        if st.get('inst') == 'fail': raise RuntimeError(str(st.get('inst_msg'))[:120])
        if st.get('inst') == 'ok': y, dn = win._ytdlp_paths(); return (y, dn) if y and dn else None
        time.sleep(1)
    raise RuntimeError('YouTube 下載工具沒裝好')


def _why(t):
    """yt-dlp 的錯誤訊息 → 白話的原因."""
    for pat, w in ((r'Sign in to confirm|not a bot|HTTP Error 403', '被 YouTube 擋下來'), (r'Private video|Video unavailable|has been removed|not available|does not exist', '影片不見了'), (r'HTTP Error 429|Too Many Requests', '太頻繁被限速'),
                   (r'timed out|Temporary failure|getaddrinfo|Connection|urlopen|Unable to download', '網路不通'), (r'No space|disk full', '硬碟滿了'), (r'ffmpeg|Postprocess|merg', '合併檔案失敗')):
        if re.search(pat, str(t), re.I): return w
    return '其他'


def _kill(p):
    """yt-dlp.exe 會自己再開一個小孩：只關它自己這一串（用編號，不用名字）."""
    try:
        if os.name == 'nt': subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15, creationflags=0x08000000)
        p.kill()
    except Exception: pass


def _yt_get(win, jid, x, vid, ff, rate, tool):
    y, dn = tool; D = win._hlp_jdir(); D.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(str(D)).free < (60 if x.get('best') else 20) * 1024 ** 3: raise RuntimeError(f"這台的硬碟剩不到 {60 if x.get('best') else 20} GB，先不下載")
    # -S res:480＝短邊 480（直的影片是 480×854，不會變成 270×480）；H.264 優先，顯示卡解得最快
    soft = not win.__dict__.get('_yt_nosoft')                                    # V1.5.63 放慢的參數；這台的下載工具不認得的話（見下面）就照以前的
    lo = bool(x.get('lo'))                                                      # V1.6.49 使用者 12/28 23:41：4080 在公司的網路「只用最低畫質」；AI 看的是 288×512，360p 就夠了
    cmd = [str(y), '--ignore-config', '--no-playlist', '--newline', '--js-runtimes', f'deno:{dn}', '--ffmpeg-location', str(Path(ff).parent), '-f', 'bv*+wa[acodec^=mp4a]/bv*+ba/b' if lo else 'bv*+ba/b', '-S', 'res,fps,vcodec:h264,acodec:aac' if x.get('best') else 'res:360,vcodec:h264,+br,acodec:aac' if lo else 'res:480,vcodec:h264,acodec:aac', '--merge-output-format', 'mp4',
           '--limit-rate', f'{int(rate * 1000)}K', '--retries', '10' if soft else '20', '--fragment-retries', '10' if soft else '20', '--socket-timeout', '30'] + (YT_SOFT if soft else []) + ['-o', str(D / f'{jid}.yt.%(ext)s'), f'https://www.youtube.com/watch?v={vid}']
    p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **G(win)['_no_window_kwargs'](idle=True)); tail = []
    try:
        for ln in iter(p.stdout.readline, b''):
            s = ln.decode('utf-8', 'ignore').strip(); tail = (tail + [s])[-12:]
            m = re.search(r'([\d.]+)% of\s+~?\s*([\d.]+)([KMG])iB(?:.*?at\s+([\d.]+)([KM])iB/s)?', s)
            if m:
                gb = float(m.group(2)) * {'K': 1e-6, 'M': 1e-3, 'G': 1}[m.group(3)]; x['pct'] = float(m.group(1)); x['gb'] = round(max(gb, float(x.get('gb') or 0)), 2)
                x['step'] = f"▶ 從 YouTube 下載 {float(m.group(1)):.0f}%" + (f"（每秒 {float(m.group(4)) / (1000 if m.group(5) == 'K' else 1):.1f} MB）" if m.group(4) else '')
            if x.get('cancel'): break
        if x.get('cancel'): _kill(p)
        rc = p.wait(timeout=60)
    finally:
        if p.poll() is None: _kill(p)
    f = D / f'{jid}.yt.mp4'
    if x.get('cancel'): raise RuntimeError('取消了')
    if rc != 0 and soft and not any('ERROR' in t for t in tail) and any(re.search(r': error: |no such option|^Usage: ', t) for t in tail):
        win.__dict__['_yt_nosoft'] = True                                       # 下載工具不認得放慢的參數（太舊或寫法變了）：記下來，這次開始照以前的參數抓，不要因此整個抓不了
        try: win._wd_log('▶ YouTube 下載工具不認得放慢的參數，改回原本的抓法：' + next((t for t in reversed(tail) if 'error' in t.lower()), '')[:120])
        except Exception: pass
        return _yt_get(win, jid, x, vid, ff, rate, tool)
    if rc != 0 or not f.exists() or f.stat().st_size < 10000:
        er = next((t for t in reversed(tail) if 'ERROR' in t), tail[-1] if tail else ''); raise RuntimeError(f'YouTube 沒下載成功（{_why(er)}）：' + er[:110])
    return f


def _yt_run(win, jid, x, vid, ff, rate, gap=None):
    st = win.__dict__.setdefault('_hlp2_dl', threading.Lock())                   # 一次只下載一部；另一部可以同時給 AI 看
    gap = YT_GAP if gap is None else gap
    try:
        with st:
            if x.get('cancel'): raise RuntimeError('取消了')
            x['t1'] = time.time(); tool = _yt_tool(win, x)
            if not tool: raise RuntimeError('YouTube 下載工具沒裝好')
            x['st'] = 'run'; blk_ = False
            _yt_pause(win, x)                                                   # V1.5.63 上一部抓完歇一下再抓這一部
            while G(win)['_side_module']('sched').job_hold(win, x) and not x.get('cancel'): time.sleep(1)      # V1.5.67 🚦 被叫停：先不抓
            if x.get('cancel'): raise RuntimeError(x.get('why') or '取消了')
            try:
                try: f = _yt_get(win, jid, x, vid, ff, rate, tool)
                except RuntimeError as e1:
                    blk_ = any(b in str(e1) for b in YT_BLK)
                    tool = None if x.get('cancel') or blk_ else _yt_tool(win, x, old=True)   # 被 YouTube 擋：不是工具太舊，不要馬上再撞一次
                    if not tool: raise
                    f = _yt_get(win, jid, x, vid, ff, rate, tool)
            except RuntimeError as e2: blk_ = blk_ or any(b in str(e2) for b in YT_BLK); raise
            finally: _yt_paced(win, gap, blk_)
        x['st'] = 'wait'; x['pct'] = 0
        try: x['dur'] = float(G(win)['ffmpeg_info'](ff, f, timeout=30)[3] or 0); x['gb'] = round(f.stat().st_size / 1e9, 2)      # V1.6.22 調度寫得出多長、幾倍速
        except Exception: pass
        if x.get('ab'): G(win)['_side_module']('ailab').h_run(win, x, f, ff); return      # V1.6.50 🧪
        win._hlp_run_ai(jid, str(f), ff, True)                                  # True：自己挑封面小圖（跟以前看 YouTube 一樣）
    except Exception as ex: x['st'] = 'err'; x['msg'] = str(ex)[:160]; x['end'] = time.time(); win._hlp_joblog(x)
    finally:
        for f in win._hlp_jdir().glob(f'{jid}.yt.*'):
            try: f.unlink()
            except Exception: pass

def yt_one(h, w, sid, u, yr):
    """幫手自己從 YouTube 下載 480P 來看，看完就刪（1060 只給影片編號，不出流量）. 全部看完才存；回 True／False／None（幫手出事）."""
    S = h.__dict__.setdefault('_hlp_s', {}); L = sorted(w._yt_linkmap().get(int(sid)) or [], key=lambda q: (q[0], q[2])); R = []
    for i, (L0, url, _k) in enumerate(L):
        m = re.search(r'(?:v=|youtu\.be/|/shorts/|/live/)([A-Za-z0-9_-]{11})', url)
        if not m: continue
        try:
            r = h._hlp_http('helper/aiyt', data={'vid': m.group(1), 'rate': yr, 'gap': YT_GAP, **({'lo': 1} if h is not w and h.save() else {}), 'label': f'#{sid} @{u} {i + 1}/{len(L)}'[:80], 'who': str((getattr(w, 'streamer_names', None) or {}).get(u) or u), 'fn': f'YouTube {i + 1}/{len(L)}', 'sid': str(sid)}, timeout=60)
            if not r.get('ok') or not r.get('id'): raise RuntimeError(r.get('message') or '幫手沒有開始')
        except Exception as ex: S['last_err'] = str(ex)[:120]; S['yt_why'] = f'交給它沒成功：{str(ex)[:100]}'; return None
        t0 = time.time(); res = h._hlp_ai_wait(r['id'], limit=8 * 3600)
        if res is None: return None
        if res: res.update(sec=round(time.time() - t0), at=round(time.time()), av=G(w)['APP_VERSION']); R.append((i, m.group(1), url, L0, res))
        else: return _yt_bad(h, sid, u)                                     # 有一部沒成功：整場下次再來，不要只存一半
    for i, vid, url, L0, res in R: w._jh_ai_put(sid, f'yt{i + 1}', res, yt={'url': url, 'vid': vid, 'ra': float(L0)})
    if R: h._jh_log(f'@{u} #{sid} 🤖 3060 看完 YouTube 上的 {len(R)} 部')
    S['yt_bad'] = 0; S['yt_done'] = int(S.get('yt_done') or 0) + (1 if R else 0); S['yt_why'] = ''
    if R: S['yt_blk'] = 0                                                       # V1.5.63 抓得到了：被擋的次數歸零
    return bool(R) or _yt_bad(h, sid, u)

def _yt_bad(h, sid, u):
    """這場沒成功：隔一天再試；連續 4 場 → 全部休息 2 小時（YouTube 擋下載、網路壞掉）."""
    S = h.__dict__['_hlp_s']; S.setdefault('yt_fl', {})[sid] = time.time()
    m = re.search(r'沒下載成功（(.+?)）', str(S.get('last_err') or '')); cat = m.group(1) if m else '其他'; E = S.setdefault('yt_err', {}); E[cat] = E.get(cat, 0) + 1
    if cat == '影片不見了': S['yt_fl'][sid] = time.time() + 6 * 86400       # 影片不見了／變私人：一個星期後才再試
    h._jh_log(f"@{u} #{sid} ▶ 3060 看 YouTube 沒成功：{S.get('last_err') or ''}")
    if cat in YT_BLK:
        # V1.5.63 被 YouTube 擋（要它證明不是機器人、太頻繁）：馬上停，不再接著試下一部。以前要連試 4 部才休息（LOG 12/25 05:55：10 秒內連撞 3 次），越撞越像機器人。
        # 休息多久看連續第幾次：30 分 → 1 小時 → 2 小時 → 4 小時；中間有抓成功就從頭算。
        now_ = time.time(); S['yt_fl'].pop(sid, None)                           # 不是這一部的問題：休息完再試
        B_ = S.setdefault('yt_bs', {}); B_[sid] = int(B_.get(sid) or 0) + 1
        if B_[sid] >= 2: B_.pop(sid, None); S['yt_fl'][sid] = now_ + 86400      # V1.6.41 同一場連著被擋兩次：排到兩天後，先看別場（12/28 LOG：同一場撞三次，每次整台陪著休息半小時以上）
        if now_ < float(S.get('yt_off') or 0): return False                     # 已經在休息了（另一條線手上那一部也被擋）：不重複算
        n_ = S['yt_blk'] = int(S.get('yt_blk') or 0) + 1; rest_ = YT_REST[min(n_, len(YT_REST)) - 1]
        S['yt_bad'] = 0; S['yt_off'] = now_ + rest_
        h._jh_log(f'▶ 3060 被 YouTube 擋下來（連續第 {n_} 次）→ 馬上停，休息 {rest_ // 60} 分鐘再試')
        return False
    S['yt_bad'] = int(S.get('yt_bad') or 0) + 1
    if S['yt_bad'] >= 4:
        # V1.5.62 休息的時候只把「被擋／網路」那些放回去（休息完再試）；影片不見了的（記到未來）留著。
        # LOG 12/25：以前整個清掉，4080 休息完第一部又去試同一部已經被下架的；要是剛好連著 4 部都被下架，會休息 2 小時 → 再試同樣 4 部 → 再休息，永遠卡在那裡
        now_ = time.time(); S['yt_bad'] = 0
        for k_ in [k_ for k_, v_ in S['yt_fl'].items() if v_ <= now_]: S['yt_fl'].pop(k_, None)
        S['yt_off'] = now_ + 7200; h._jh_log('▶ 3060 連續 4 場讀不到 YouTube → 休息 2 小時再試')
    return False


def yt_ok(S, sid):
    """這場今天可以試嗎（mw_hlp 的 3060 線也用）."""
    return time.time() >= float(S.get('yt_off') or 0) and time.time() - (S.get('yt_fl') or {}).get(sid, 0) > 86400


def extra(win):
    """V1.5.68 🚦 使用者在效能調度按「⚡ 先做」第一台幫手的 AI 看跳舞／YouTube 舊場次／AI 看片段，可是 AI 那條線手上還有一場別的（可能要一小時）→ 另外開一條，馬上做他要的；
    手上那一場在幫手那邊會停在原地、位子讓出來，先做的時間到（或取消）再接著做. 一次一件；要的那種就是主線正在做的 → 不用另外開."""
    d = win.__dict__; sc = G(win)['_side_module']('sched'); S = d.setdefault('_hlp_s', {}); st_ = state(win); CL = st_['_claim']; seen = set(); n = 0
    want = lambda: next((a for a in ('ai_dance', 'yt_old', 'clip_ai') if sc.boosted(win, a)), '')
    def busy():                                                                 # 主線現在手上是哪一種
        z = S.get('ai_now') or {}; return 'clip_ai' if z.get('brain') else 'yt_old' if z.get('src') == 'YouTube' else 'ai_dance' if z else ''
    try:
        while n < 60 and not G(win)['_app_closing']():
            a = want(); c = win._jh_cfg()
            if not a or not d.get('_hlp_al_run') or busy() == a or c.get('ai', True) is False or not c.get('on', True) or win._jh_sing_hold(): return
            i = win._hlp_ping()
            if not i or not (i.get('ai') or {}).get('ok'): return
            n += 1
            if a == 'clip_ai':
                L = [x for x in win._jh_brain_todo() if x['id'] not in seen]
                if not L: return
                seen.add(L[0]['id'])
                if win._jh_brain_one(L[0]) is None: return
                continue
            if a == 'yt_old' and time.time() < float(S.get('yt_off') or 0): return
            if a == 'ai_dance': C = win._hlp_ai_cands(True)
            else:
                yc = S.get('ai_ytc')
                if not yc or time.time() - yc[0] > 86400: yc = S['ai_ytc'] = (time.time(), win._hlp_ai_cands(False))
                C = yc[1]
            NA = set(win._noai() | win._jh_pz()); p = None
            for _t, sid, u, fs in C:
                if sid in seen or u in NA or win._jh_ai_p(sid).exists() or int((S.get('ai_now') or {}).get('sid') or 0) == int(sid) or (a == 'yt_old' and not yt_ok(S, sid)): continue
                with st_['_ck']:
                    if sid in CL: continue
                    CL[sid] = time.time()                                       # 登記：主線（took）和第二台都會跳過這一場
                p = (sid, u, fs); break
            if not p: return
            sid, u, fs = p; seen.add(sid)
            try:
                win._jh_log(f"⚡ @{u} #{sid} 先做：{'AI 看跳舞' if a == 'ai_dance' else 'YouTube 舊場次'}（你在效能調度按的）")
                ok = win._hlp_remote_ai(fs, sid, u) if a == 'ai_dance' else win._hlp_ai_yt(sid, u)
                if ok: win._jh_ai_apply(sid, rescore=True)
                elif ok is None: return
            finally: CL.pop(sid, None)
    except Exception as ex: win._jh_log(f'⚡ 先做的那條線出錯：{type(ex).__name__} {ex}')
    finally: d['_hlp_xl'] = False


def on(win):
    c = win._hlp_cfg().get('h2')
    return bool(isinstance(c, dict) and c.get('on', True) and c.get('url'))


def took(win, sid):
    """3060 的 AI 線要拿這場之前問：第二台正在做嗎."""
    d = win.__dict__.get('_hlp2_st')
    return bool(d and sid in d['_claim'])


def tick(win):
    """每分鐘（主執行緒，只看旗標）：第二台醒著就開它的線."""
    if win._hlp_role(): return
    try: G(win)['_side_module']('help60').setup(win)                            # V1.6.64 幫他調好（只做一次）
    except Exception: pass
    if not on(win): return
    p = P(win); p._hlp_lane_tick()
    if not p.__dict__.get('_yt_ck'): p.__dict__['_yt_ck'] = True; threading.Thread(target=p._yt_tick, name='TikLiveHlp2Ck', daemon=True).start()


GEN = r'^(網路|網絡|未識別的網路|識別中.*|network|unidentified network|identifying.*|乙太網路|ethernet)\s*\d*$'


def _net_now():
    """這台現在接在哪個網路 → {g 路由器的代碼, n Wi-Fi 名字的代碼}. 只有代碼，看不出原本是什麼. 不開小程式，直接問 Windows；問不到就空的."""
    if os.name != 'nt': return {}
    import ctypes, hashlib
    ip = ctypes.windll.iphlpapi; row = (ctypes.c_ulong * 14)(); h = lambda s: hashlib.sha1(('tlnet:' + s).encode('utf-8')).hexdigest()[:14]
    if ip.GetBestRoute(0x08080808, 0, ctypes.byref(row)) or not row[3]: return {}
    mac = (ctypes.c_ubyte * 8)(); n = ctypes.c_ulong(6)
    if ip.SendARP(ctypes.c_ulong(row[3]), 0, ctypes.byref(mac), ctypes.byref(n)) or n.value != 6: return {}
    m = bytes(mac[:6]); o = {'g': h(m.hex()), 'n': ''}
    try:                                                                         # 手機熱點的位址會變，名字不會：Windows 記得每個路由器是哪個 Wi-Fi
        R = __import__('winreg')                                                 # Windows 的 Python 內建就有（不是另外的檔）
        for sub in ('Unmanaged', 'Managed'):
            with R.OpenKey(R.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Windows NT\CurrentVersion\NetworkList\Signatures' + '\\' + sub, 0, R.KEY_READ | R.KEY_WOW64_64KEY) as k:
                for i in range(R.QueryInfoKey(k)[0]):
                    with R.OpenKey(k, R.EnumKey(k, i)) as q:
                        try:
                            if bytes(R.QueryValueEx(q, 'DefaultGatewayMac')[0] or b'') == m:
                                s = str(R.QueryValueEx(q, 'FirstNetwork')[0] or '').strip()
                                if s and not re.match(GEN, s, re.I): o['n'] = h('n:' + s)
                        except OSError: pass
    except Exception: pass
    return o


def net_id(win):
    """上次問到的（背景五分鐘問一次；問的人不用等）."""
    s = win.__dict__.setdefault('_net_me', {'t': 0, 'v': {}, 'on': 0})
    if time.time() - s['t'] > 300 and not s['on']:
        s['on'] = 1
        def go():
            try: s['v'] = _net_now()
            except Exception: s['v'] = {}
            finally: s['t'] = time.time(); s['on'] = 0
        threading.Thread(target=go, name='TikLiveNetId', daemon=True).start()
    return s['v']


def cfg_set(win, d, own=False):
    c = dict(win._hlp_cfg()); o = c.get('h2') if isinstance(c.get('h2'), dict) else {}; h = dict(o)
    if 'url' in d:
        u = str(d.get('url') or '').strip()[:300]
        if u != h.get('url'): h.pop('ts', None); state(win).pop('_alt', None)   # 換了一台 → 舊的 Tailscale 網址不能再用
        h['url'] = u
    if own: h['ts'] = d['ts']                                                   # 只有它自己報的才收，網頁不能改
    if str(d.get('hpw') or ''): h['pw'] = str(d['hpw'])[:200]
    for k in ('on', 'stt', 'jh', 'yt'):
        if k in d: h[k] = bool(d[k])
    if d.get('net') in ('co', 'ok', 'no'):                                       # 現在這個網路是哪裡：co 公司、ok 可以全速、no 忘掉
        n = state(win).get('_net') or {}; T = dict(h.get('nets') or {}); I = [x for x in (n.get('n'), n.get('g')) if x]
        if not I: return {'ok': False, 'message': '現在連不到 4080，或它還沒更新到這一版，等一下再按'}
        if n.get('g') == net_id(win).get('g') and d['net'] == 'co': return {'ok': False, 'message': '它現在在家裡的網路'}
        for x in I: T.pop(x, None)
        if d['net'] != 'no': T.update({x: d['net'] for x in I})
        h['nets'] = dict(list(T.items())[-60:])
    if 'mode' in d: h['mode'] = str(d['mode']) if d['mode'] in ('auto', 'all') else 'yt'
    if 'yr' in d:
        try: h['yr'] = max(0, min(100, int(float(d['yr']))))
        except Exception: h['yr'] = 0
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
    if d.get('net') in ('co', 'ok', 'no') and len(d) == 1: return {'ok': True, 'message': {'co': '記住了：這裡是公司，省著用', 'ok': '記住了：這個網路可以全速', 'no': '忘掉了'}[d['net']]}
    state(win).pop('_hlp_pc', None)
    return {'ok': True, 'message': '第二台幫手存好了' + ('，一分鐘內開始分工作' if h.get('url') and h.get('on', True) else '')}


def _jb(i): return [{k: x.get(k) for k in ('st', 'k', 'pct', 'sec', 'label', 'gb', 'min', 'step')} for x in ((i or {}).get('jobs') or [])[:6]]


def _use(i): u = (i or {}).get('use') or {}; return {k: u.get(k) for k in ('cpu_all', 'ram_all', 'gpu_all')}


def first(win):
    """第一台（3060）給第二台的畫面看；沒有網址、密碼."""
    q = win.__dict__.get('_hlp_pc'); i = q[1] if q and time.time() - q[0] < 180 else None; S = win.__dict__.get('_hlp_s') or {}
    if not win._hlp_cfg().get('url'): return None
    return {'name': str((i or {}).get('nm') or '3060'), 'awake': bool(i), 'gpu': (i or {}).get('gpu', ''), 'jobs': _jb(i), 'use': _use(i), 'cur': S.get('cur') or '', 'ai_cur': S.get('ai_cur') or '',
            'stat': dict({k: S.get(k) for k in ('done', 'jh_done', 'ai_done', 'yt_done', 'yt_seg', 'last_err')}, ytq=S.get('ai_ytq'))}


def second(win):
    """第二台（4080）給 3060 的畫面看；還沒設定回 None."""
    p = pub(win)
    return dict({k: p[k] for k in ('name', 'on', 'awake', 'gpu', 'cur', 'ai_cur', 'use', 'far')}, jobs=_jb(p), stat={k: p['stat'].get(k) for k in ('yt_done', 'yt_seg', 'ytq', 'yt_why', 'stt_why', 'done', 'jh_done', 'ai_done', 'last_err')}) if p['url'] else None


def pub(win):
    """給畫面看的（密碼不回傳、不連線，只看上次問到的）."""
    c = win._hlp_cfg().get('h2'); c = c if isinstance(c, dict) else {}; d = win.__dict__.get('_hlp2_st') or {}; S = d.get('_hlp_s') or {}; q = d.get('_hlp_pc')
    i = q[1] if q and time.time() - q[0] < 180 else None
    return {'name': nm(win), 'url': c.get('url', ''), 'has_pw': bool(c.get('pw')), 'on': c.get('on', True), 'stt': c.get('stt', True), 'jh': c.get('jh', True), 'yt': c.get('yt', True), 'mode': c.get('mode') or 'yt', 'yr': c.get('yr', 0), 'far': P(win).far() if d else False, 'net': P(win).kind() if d else '', 'neti': int(bool((d.get('_net') or {}).get('g'))), 'pre': c.get('pre', 2), 'bw': c.get('bw', 20),
            'awake': bool(i), 'gpu': (i or {}).get('gpu', ''), 'ver': (i or {}).get('ver', ''), 'ai': (i or {}).get('ai') or {}, 'jobs': (i or {}).get('jobs') or [],
            'use': _use(i), 'cur': S.get('cur') or '', 'ai_cur': '；'.join((S.get('cur2') or {}).values()), 'stat': {k: S.get(k) for k in ('yt_done', 'yt_seg', 'ytq', 'yt_why', 'yt_err', 'stt_why', 'yt_off', 'done', 'fail', 'jh_done', 'jh_fail', 'jh_gb', 'ai_done', 'last_ok', 'last_err', 'warn')}}


def test(win):
    h = P(win); r = h._hlp_ping(fresh=True); S = h.__dict__['_hlp_s']
    if not r: return {'ok': False, 'message': '✖ 連不到：' + str(S.get('last_err') or '睡著了、網址或密碼不對')}
    a = r.get('ai') or {}
    dv_ = str(a.get('dev') or ''); how_ = '用顯示卡' if re.search('cuda|gpu|nvidia|rtx', dv_, re.I) else '用 CPU' if dv_ else ''
    return {'ok': True, 'message': f"✔ 連到了：{r.get('nm') or nm(win)}、V{r.get('ver')}" + (f"、找跳舞的 AI 裝好了{'（' + how_ + '）' if how_ else ''}" if a.get('ok') else '') + ('' if r.get('role') == 'helper' else '（⚠ 那台還沒設成「幫手版」）') + ('' if a.get('ok') else '（AI 元件還沒裝好，會自己裝）') + (f"\n⚠ {S['warn']}" if S.get('warn') else '')}


# ---------- V1.5.63 YouTube 休息的時候，幫手先不要睡 ----------
def aw_hint(h):
    """1060 這邊：這台幫手的 YouTube 正在休息 → 回「還要醒著幾秒」（最多 4 小時多一點）；沒在休息回 0."""
    try: r = float((h.__dict__.get('_hlp_s') or {}).get('yt_off') or 0) - time.time()
    except Exception: return 0
    if r <= 0:                                                                  # V1.6.20 🗄 先看好的正在它手上（拿檔、排隊的時候顯示卡沒在動，不要睡著）
        try: return 240 if h is not h._w and any(k[:4] == '4080' for k in (h._w.__dict__.get('_oldpre') or {}).get('now') or {}) else 0
        except Exception: return 0
    return int(min(r + 180, YT_REST[-1] + 300)) if r > 0 else 0


def aw_in(win, sec):
    """幫手這邊：1060 說「YouTube 在休息，等一下還要抓」→ 記到什麼時候為止不要睡（1060 每 15 秒會再說一次；它不說了就自己過期）."""
    try: sec = float(sec or 0)
    except Exception: sec = 0
    if sec > 0: win.__dict__['_hlp_aw_hold'] = time.time() + min(sec, YT_REST[-1] + 300)
    else: win.__dict__.pop('_hlp_aw_hold', None)


def aw_on(win): return time.time() < float(win.__dict__.get('_hlp_aw_hold') or 0)
