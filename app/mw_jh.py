"""V1.5.36 主程式瘦身：精彩：跳舞／有趣的話／唱歌、排隊、剪片。
從 app.py 的 MainWindow 原封不動搬出來，第一次用到才載入（app.py 的 _lz）；全域變數用的是 app.py 的。
改這裡的函式內容可以直接改；要加參數，app.py 那一行也要一起改（預設值寫在 app.py）。
"""
from __future__ import annotations


class MainWindow:
    def _dkf_track(self):
        """每分鐘 tick 呼叫；每 30 分鐘才真的在背景記一次（不卡畫面、不碰錄影的檔案）."""
        now = time.time()                                                       # TK_V0.9.26 記錄剩餘空間一律要做（只是每 30 分鐘問一次剩多少，很輕）；原本跟著 x742.auto 一起關掉，剩餘空間就一直停在舊的數字
        if now - float(getattr(self, '_dk_t', 0) or 0) < 1800: return
        self._dk_t = now
        threading.Thread(target=self._dkf_track_work, name='TikLiveDiskTrack', daemon=True).start()

    def _dkf_track_work(self):
        try:
            drives = {str(x).upper() for x in (self.__dict__.get('_used_drives') or ()) if x} | {(Path(PACKAGE_ROOT).drive or '').upper()}
            try: drives |= {str(x.get('d') or '').upper() for x in ((self.__dict__.get('_lv_sum_c') or {}).get('d') or {}).get('disks') or []}   # V0.7.42.025 放舊 MP4 的硬碟也記
            except Exception: pass
            p = self._dkf_path()
            try: H = json.loads(p.read_text(encoding='utf-8'))
            except FileNotFoundError: H = {}
            except Exception: H = {}
            if not isinstance(H, dict): H = {}
            now = time.time(); hold, old_ = self._dkf_hold()                    # V1.5.53 隔離區（YouTube 傳好、等著自動刪的原檔）：算「幾天會滿」時當成已經空出來
            for dv in sorted(d for d in drives if d):
                try: u = shutil.disk_usage(dv + '\\')
                except Exception: continue
                L = H.get(dv) if isinstance(H.get(dv), list) else []
                L.append([int(now), int(u.free), int(u.total), int(hold.get(dv, 0))]); H[dv] = [x for x in L if isinstance(x, list) and len(x) >= 3 and now - x[0] < 8 * 86400][-500:]
            p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp')
            tp.write_text(json.dumps(H), encoding='utf-8'); os.replace(tp, p)
            self.__dict__.pop('_dk_eta_c', None)
            try:                                                                # V1.5.53 隔離區該自動刪、卻超過 2 天沒刪（12/19～12/24 卡了 5 天、堆到 1.3 TB 沒人知道）→ 提醒
                tot_ = sum(hold.values())
                if old_ and now - old_ > 2 * 86400 and tot_ > 50e9:
                    kp_ = self.__dict__.get('_dkf_keep') or (0, 0, 0)
                    m_ = f'隔離區最舊的檔已經放了 {(now - old_) / 86400:.1f} 天、共 {tot_ / 1e9:.0f} GB 還沒自動刪（正常一天內會刪）' + (f'；另外有 {kp_[0]} 個是版權被擋、原檔故意留著的（{kp_[1] / 1e9:.0f} GB），不算在內' if kp_[0] else '')
                    self._anom('hold_stuck', 'warn', '隔離區超過 2 天沒清', m_, '到「YouTube 上傳」頁看隔離區；或把 LOG 給 Claude 看是被什麼擋住')
                    if self.__dict__.get('_hold_warn_d') != datetime.now().strftime('%Y-%m-%d'): self.__dict__['_hold_warn_d'] = datetime.now().strftime('%Y-%m-%d'); self._wd_log('⚠ ' + m_)
            except Exception: pass
            if self.cfg('x742.auto'): self._dkf_warn()                          # 右下角提醒照原本的開關
        except Exception: pass

    def _dkf_hold(self):
        """({槽: 隔離區有多少 bytes}, 最舊那個檔是什麼時候放進去的). 只讀清單（yt_hold.json），不碰硬碟. 沒開「自動刪」就回空的（那些檔不會自己消失，不能當成空間）."""
        hold = {}; old = None
        try:
            if not self.cfg('yt.hold_auto'): return hold, old
            with _YTH_LOCK: HL = list(self._yt_hold_load()['items'])
            try: BS = {int(v.get('sid') or 0) for v in (self._yt_blk().get('v') or {}).values()} - {0}   # V1.5.61 被版權擋下來的影片：原檔是故意留著的（YouTube 上看不到，原檔是唯一一份），不會自己消失
            except Exception: BS = set()
            kn = kb = 0
            for x in HL:
                if int(x.get('sid') or 0) in BS: kn += 1; kb += int(x.get('size') or 0); continue           # 不算「等著刪」（不能當成會空出來的空間），也不算「卡住」
                d_ = str(x.get('dst') or '')[:2].upper(); hold[d_] = hold.get(d_, 0) + int(x.get('size') or 0)
                t_ = float(x.get('t') or 0)
                if t_ and (old is None or t_ < old): old = t_
            self.__dict__['_dkf_keep'] = (kn, kb, len(HL) - kn)
        except Exception: pass
        return hold, old

    def _dkf_eta(self):
        """每顆硬碟：{d, ssd, free, total, per_day（每天多用幾 bytes）, days（約幾天滿；None＝沒在變滿或資料不夠）, span_h, wait}. 5 分鐘快取."""
        c = self.__dict__.get('_dk_eta_c')
        if c and time.time() - c['t'] < 60: return c['d']
        try: H = json.loads(self._dkf_path().read_text(encoding='utf-8'))
        except Exception: H = {}
        now = time.time(); ssd = (Path(PACKAGE_ROOT).drive or '').upper(); out = {}; HOLD_ = self._dkf_hold()[0]
        for dv, L in (H.items() if isinstance(H, dict) else []):
            if not isinstance(L, list) or not L: continue
            hb_ = int(HOLD_.get(dv, 0)); L = [[x[0], x[1] + (x[3] if len(x) > 3 else 0), x[2]] for x in L if isinstance(x, list) and len(x) >= 3]   # V1.5.53 剩餘＋隔離區＝真正會剩的
            if not L: continue
            per, span = self._dkf_fit(L, now); last = list(L[-1])
            try: u_ = shutil.disk_usage(dv + '\\'); last[1] = int(u_.free); last[2] = int(u_.total)   # TK_V0.9.26 剩多少一律用現在的（紀錄只拿來算速度）
            except Exception: pass
            fl = self._dkf_flow(L, now); in_d = out_d = None
            if fl:                                                              # TK_V1.0.89 有 1 天以上的紀錄：用「進 − 出」的淨速度算幾天滿
                in_d, out_d, fh = fl; per = in_d - out_d; span = max(span or 0, fh)
            days = round((last[1] + hb_) / per, 1) if per and per > 1e8 else None        # 每天多用不到 0.1 GB 就不算「在變滿」
            lim = 3 if dv == ssd else 7; lvl = '' if days is None else 'bad' if days < lim else 'warn' if days < lim * 3 else ''   # V0.7.42.025 三個介面同一個標準
            out[dv] = {'d': dv, 'ssd': dv == ssd, 'free': int(last[1]), 'total': int(last[2]), 'per_day': int(per) if per else None, 'days': days, 'span_h': round(span or 0, 1), 'wait': per is None, 'level': lvl,
                       'in_day': int(in_d) if in_d is not None else None, 'out_day': int(out_d) if out_d is not None else None, 'hold': hb_}
        self.__dict__['_dk_eta_c'] = {'t': now, 'd': out}; return out

    def _dkf_sug(self):
        """空間不夠時可以先處理的（只建議，不會自己刪）：-2／-1 等級的 MP4、已經上傳好 YouTube 的場次."""
        c = self.__dict__.get('_dkf_sug_c')                                    # V0.7.42.025 10 分鐘快取（要讀全部 MP4 的大小，不要每次開頁面都讀）
        if c and time.time() - c['t'] < 600: return c['d']
        out = {}
        try:
            S_ = self._lv_sum(); lv = S_.get('lv') or {}
            out['lv'] = {'n': sum(int((lv.get(k) or {}).get('nm') or 0) for k in ('-2', '-1')), 'b': sum(int((lv.get(k) or {}).get('b') or 0) for k in ('-2', '-1'))}
        except Exception: out['lv'] = {'n': 0, 'b': 0}
        try: out['yt'] = len(self._yt_ready_sids())
        except Exception: out['yt'] = 0
        self.__dict__['_dkf_sug_c'] = {'t': time.time(), 'd': out}; return out

    def _dkf_info(self):
        """給三個介面：每顆硬碟的預測＋快滿的提醒文字＋可以先處理的."""
        E = self._dkf_eta(); rows = sorted(E.values(), key=lambda x: (x['days'] is None, x['days'] or 0))
        warn = [x for x in rows if x['days'] is not None and x['days'] < (3 if x['ssd'] else 7)]
        return {'ok': True, 'disks': rows, 'warn': [x['d'] for x in warn], 'sug': self._dkf_sug() if warn else None, 't': time.time()}

    def _dkf_warn(self):
        """SSD 少於 3 天、HDD 少於 7 天會滿：電腦右下角提醒，每顆每天最多一次（只提醒，不刪東西）."""
        E = self._dkf_eta(); today = datetime.now().strftime('%Y-%m-%d'); W = self.__dict__.setdefault('_dk_warned', {})
        for dv, x in E.items():
            if x['days'] is None or x['days'] >= (3 if x['ssd'] else 7) or W.get(dv) == today: continue
            W[dv] = today; sg = self._dkf_sug(); gb = lambda b: f'{b / 1e9:.0f} GB'
            tips = ([f"-2／-1 等級的 MP4 {sg['lv']['n']} 場（{gb(sg['lv']['b'])}）"] if sg['lv']['n'] else []) + ([f"已經上傳好 YouTube 的 {sg['yt']} 場"] if sg['yt'] else [])
            msg = (f"{dv} 槽{'（SSD）' if x['ssd'] else ''}照最近的速度約 {x['days']:g} 天會滿：剩 {gb(x['free'])}，每天多用約 {gb(x['per_day'])}。"
                   + ('可以先處理：' + '、'.join(tips) + '（到 ⚖ 等級整理／YouTube 上傳頁處理，程式不會自己刪）' if tips else '可以到 ⚖ 等級整理看看哪些 MP4 可以刪或轉出'))
            try: self._wd_log('硬碟空間：' + msg)
            except Exception: pass
            def show_(m=msg):
                try:
                    if getattr(self, '_tray', None): self._tray.showMessage('TikLive Monitor · 硬碟空間', m, QSystemTrayIcon.Warning, 10000)
                except Exception: pass
                try: self.statusBar().showMessage('💽 ' + m, 30000)
                except Exception: pass
            try: self._ui_call.emit(show_)
            except Exception: pass

    def _jh_movemap(self, fresh):
        """V1.3.88 影片庫重整／自動整理的紀錄（_整理紀錄\\*.json，還原過的不算）：搬走的精華檔 原本路徑 → 現在路徑. 10 分鐘快取."""
        # 每場直播整理一次就多一份紀錄（好幾千份，都在影片庫硬碟）：以前 10 分鐘就全部重讀一遍，點一支短片、每張縮圖都跟著等。
        # 現在讀過的記在 SSD，只讀新的；有舊的先給舊的，背景更新；一次只有一條在讀.
        c = self.__dict__.get('_jh_mm')
        if c and not fresh and time.time() - c[0] < 600: return c[1]
        L = self.__dict__.setdefault('_jh_mml', {'lk': threading.Lock(), 'ev': threading.Event(), 'busy': False})
        if fresh: return self._jh_movemap_rd()
        with L['lk']:
            go = not L['busy']
            if go: L['busy'] = True; L['ev'].clear()
        if go:
            def bg_():
                try: self._jh_movemap_rd()
                except Exception: pass
                finally: L['busy'] = False; L['ev'].set()
            threading.Thread(target=bg_, name='TikLiveMoveMap', daemon=True).start()
        if c: return c[1]
        if threading.current_thread() is not threading.main_thread(): L['ev'].wait(20)
        return (self.__dict__.get('_jh_mm') or (0, {}))[1]

    def _jh_movemap_rd(self):
        """讀搬檔紀錄（只讀新的、有變的）."""
        rl = self.__dict__.setdefault('_jh_mmr', threading.Lock()); key = lambda x: str(x).replace('/', '\\').lower(); pc = Path(PACKAGE_ROOT) / '_DB_SSD' / 'jh_movemap.json'
        with rl:
            C = self.__dict__.get('_jh_mmc'); N = {}; M = {}; new_ = 0
            if C is None:
                try: C = json.loads(pc.read_text(encoding='utf-8'))
                except Exception: C = {}
                if not isinstance(C, dict): C = {}
            bad = False
            try: dirs = self._lib_json_dirs()
            except Exception: dirs = []
            def save_():
                try:
                    pc.parent.mkdir(parents=True, exist_ok=True); tp = pc.with_suffix('.tmp'); tp.write_text(json.dumps({**C, **N}, ensure_ascii=False), encoding='utf-8'); os.replace(tp, pc)
                except Exception: pass
            for d in dirs:
                ld = Path(d) / '_整理紀錄'
                try:
                    with os.scandir(ld) as it: E = sorted((e.name, e.path, e.stat().st_mtime_ns, e.stat().st_size) for e in it if e.name.endswith('.json') and not e.name.endswith('_已還原.json'))
                except FileNotFoundError: continue
                except OSError: bad = True; continue
                for nm, p, mt, sz in E:
                    k = f'{key(ld)}|{nm}'; h = C.get(k)
                    if not (h and h[0] == mt and h[1] == sz):
                        try:
                            tx = Path(p).read_text(encoding='utf-8'); mv_ = []
                            if 'tiklive_' in tx.lower():                        # 先看字串，沒有精華的不用整份解開
                                for x in json.loads(tx).get('steps') or []: mv_ += [[key(m[0]), str(m[1])] for m in x.get('moves') or [] if len(m) >= 2 and self.JH_LIB.lower() in key(m[0])]
                        except Exception: continue
                        h = [mt, sz, mv_]; new_ += 1
                        if new_ % 50 == 0: time.sleep(0.02)                     # 第一次要讀很多：不讓硬碟一路忙
                        if new_ % 1000 == 0: N[k] = h; save_()                  # 讀到一半程式關了，下次接著
                    N[k] = h
                    for a_, b_ in h[2]: M[a_] = b_
            if bad and not N: return (self.__dict__.get('_jh_mm') or (0, {}))[1]
            if new_ or len(N) != len(C): C = N; save_()
            self.__dict__['_jh_mmc'] = N; self.__dict__['_jh_mm'] = (time.time(), M); return M

    def _jh_fmt(self, f):
        """V1.3.88 影片格式一行字（「h264 High yuv420p 1080x1920 / aac」）：用 ffmpeg -i 讀標頭，很快."""
        ff = self._experiment_ffmpeg()
        if not ff: return ''
        try: r = subprocess.run([ff, '-hide_banner', '-nostdin', '-i', str(f)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=20, **_no_window_kwargs(idle=True))
        except Exception: return ''
        e = r.stderr.decode('utf-8', 'replace'); v = re.search(r'Video: (\w+)(?: \(([^)]*)\))?[^,]*, (\w+)[^,]*(?:\([^)]*\))?, (\d+x\d+)', e); a = re.search(r'Audio: (\w+)', e)
        return (f"{v.group(1)} {v.group(2) or ''} {v.group(3)} {v.group(4)}".replace('  ', ' ') if v else '沒畫面') + ' / ' + (a.group(1) if a else '沒聲音')

    def _jh_relink(self):
        """V1.3.88 使用者 12/08「精華剪出來了但播放不了」：影片庫重整／每 3 小時自動整理把「TikLive_精華」當成還沒分資料夾的舊檔搬走了 → 精華清單指到的檔不見.
        照整理紀錄把它們搬回原本的位置（同一顆硬碟只是改名，很快）；找不到的記下來. 回 (搬回, 找不到)."""
        I = self._jh_load('items', {}); M = self._jh_movemap(True); back = miss = 0; key = lambda x: str(x).replace('/', '\\').lower()
        for it in list(I.values()):
            try:
                p = Path(str(it.get('f') or ''))
                if not str(p) or p.is_file(): continue
                q = M.get(key(p)); n_ = 0
                while q and not Path(q).is_file() and key(q) in M and n_ < 5: q = M[key(q)]; n_ += 1
                if q and Path(q).is_file():
                    try: self._lib_move(q, p); back += 1
                    except Exception:
                        it['f'] = str(q); back += 1                                 # 搬不回去：清單改指到現在的位置
                else: miss += 1
            except Exception: miss += 1
        if back: self._jh_save('items')
        return back, miss

    def _jh_load(self, k, dflt):
        S = self._jh_S(); v = S.get(k)
        if v is not None: return v                                              # V1.6.71 已經在記憶體裡：不用等鎖（別的線在存檔時，畫面曾經跟著等 65 秒）
        with S['lk']:
            if S.get(k) is None:
                try: v = json.loads((self._jh_d() / f'{k}.json').read_text(encoding='utf-8'))
                except Exception: v = dflt
                S[k] = v if isinstance(v, type(dflt)) else dflt
            return S[k]

    def _jh_save(self, k):
        S = self._jh_S()
        with S['lk']:
            try:
                d = self._jh_d(); d.mkdir(parents=True, exist_ok=True); p = d / f'{k}.json'; tp = p.with_suffix(f'.{threading.get_ident()}.tmp')
                tp.write_text(json.dumps(S.get(k), ensure_ascii=False), encoding='utf-8'); os.replace(str(tp), str(p))
            except Exception: pass

    def _jh_grades(self):
        try: RG = self._rv_grades() or {}
        except Exception: RG = {}
        G = {str(u): str(x.get('g') or '') for u, x in RG.items() if isinstance(x, dict) and x.get('g')}
        try:                                                                    # V1.4.61 有在監控、還沒分等級的＝N（未分類）也找跳舞
            for u in list(getattr(self, 'engines', {}) or {}):
                if str(u) not in G: G[str(u)] = 'N'
        except Exception: pass
        return {u: (g if g in self.JH_DGRADES or g == 'H' else 'N') for u, g in G.items() if g not in ('G', 'F')}   # G＝只錄聲音（沒畫面）、F＝刪除：不找

    def _jh_talk_find(self, subs):
        """字幕 [[開始, 結束, 文字]…] → [(開始, 結束, 分數, 類別, 那一句)]：一場最多 3 段、每類最多 1 段."""
        import re as _re
        TF = self._jh_cfg().get('talk_fb') or {}
        C = [(k, lab, w, [_re.compile(x) for x in pats]) for k, lab, w, pats in self.JH_TALK if int(TF.get(k) or 0) > -3]   # 你 👎 太多次的那一類不剪
        hits = []
        for i, x in enumerate(subs or []):
            try: a, b, tx = float(x[0]), float(x[1]), str(x[2] or '')
            except Exception: continue
            t = tx.replace(' ', '')
            if len(t) < 5 or len(t) > 80: continue                              # 太短（「我是」）或一長串（字幕亂掉）都不要
            if any(_re.search(r_, t) for r_ in self.JH_TALK_BEG): continue      # V1.4.62 要禮物、要關注、PK 的：不要
            best = None
            for k, lab, w, R in C:
                if any(r.search(t) for r in R):
                    sc = w + min(1.0, len(t) / 40.0)
                    if sum(1 for z in self.JH_TALK_BORING if z in t) >= 2: sc -= 1.5   # 一句裡都是客套話：打哈哈
                    if best is None or sc > best[0]: best = (sc, k, lab)
            if best and best[0] >= 2.0: hits.append((a, b, best[0], best[1], best[2], tx.strip()[:60], i))
        hits.sort(key=lambda h: -h[2]); out = []; used = Counter()
        for a, b, sc, k, lab, tx, i in hits:
            if used[k] >= (2 if k in ('day', 'food', 'buy', 'plan', 'family', 'pet') else 1) or any(abs(a - o[0]) < 60 for o in out): continue   # V1.4.62 生活記憶點同類最多 2 段
            ctx = [str(y[2] or '').strip() for y in (subs or [])[max(0, i - 1):i + 3] if y]   # 前一句～後兩句：有接著講才有意思
            if len(''.join(ctx)) < len(tx) + 8: continue                         # 講一句就沒下文：不算
            s0 = max(0.0, a - 6.0); e0 = min(b + 14.0, a + 60.0)
            for y in (subs or [])[i + 1:i + 8]:                                  # 接著講同一件事（隔不到 4 秒）就一起剪，最長 60 秒
                try:
                    if float(y[0]) - e0 + 14.0 < 4.0 and float(y[1]) <= a + 60.0: e0 = max(e0, float(y[1]) + 3.0)
                except Exception: break
            out.append((round(s0, 1), round(e0, 1), round(sc, 2), k, lab, tx)); used[k] += 1
            if len(out) >= int(self._jh_cfg().get('talk_max') or 5): break      # V1.4.62 預設一場最多 5 段（類別變多了）
        return sorted(out)

    def _jh_talk_round(self, S, t_end):
        """一輪：還沒找過字幕片段的場次（新的先）→ 有字幕才找；字幕還沒轉好就等（3 天放棄）."""
        try: self._jh_sing_round(S, t_end)                                      # V1.4.69 🎤 唱歌（只做勾了的主播，最多 10 位）
        except Exception as ex: self._jh_log(f'🎤 唱歌這輪出錯：{ex}')
        if self._jh_cfg().get('talk_on') is False: return
        TD = self._jh_load('tdone', {}); WT = S.setdefault('twt', {})
        CF_ = self._jh_cfg()
        if int(CF_.get('talkv') or 0) < 2:                                     # V1.4.62 類別變多 → 最近幾天的場次重找一次（剪過的同一句不會重剪）
            with S['lk']: TD.clear()
            CF_['talkv'] = 2; self._jh_save('cfg'); self._jh_save('tdone')
        TO_ = self._talkon() - self._jh_pz()
        for sid, u, g, t0, te in [c_ for c_ in self._jh_cands('tdone') if c_[2] in self.JH_DGRADES and c_[1] in TO_][:60]:   # V1.5.20 只找你點亮 TALK 的   # V1.5.17 使用者 12/19：有趣的話全部等級都找（含 B／E／未分類），長按可以關
            if time.time() < float(WT.get(sid) or 0): continue
            if self._jh_why_not() or time.time() > t_end: return
            try:
                sub = self._stt_sub(sid).get('segs') or []
            except Exception: sub = []
            if not sub:
                if time.time() - te < 3 * 86400: WT[sid] = time.time() + 3600; continue
                st, n = 'none', 0
            else:
                S['cur'] = f'@{u} #{sid} 💬 看字幕'
                try: st, n = self._jh_do_talk(sid, u, t0, te, sub)
                except Exception as ex: st, n = 'err', 0; self._jh_log(f'#{sid} @{u} 字幕片段失敗：{ex}')
                if st == 'wait': WT[sid] = time.time() + 1800; continue
            with S['lk']: TD[str(sid)] = {'st': st, 'n': n, 't': round(time.time()), 'g': g, 'u': u}
            self._jh_save('tdone')
            if n: self._jh_log(f'@{u} #{sid}：💬 有趣的話 {n} 段')

    def _jh_sing_set_old(self, u, on):
        if not self._jh_sing_ai_on(): return {'ok': False, 'message': '🎤 唱歌 AI 先停用中（之後另外做好再匯進來）'}
        u = str(u or '').strip(); CF = self._jh_cfg(); L = [x for x in (CF.get('sing_users') or []) if x != u]
        if on:
            if len(L) >= 10: return {'ok': False, 'message': '唱歌最多 10 位（AI 負擔）：先取消別位'}
            L.append(u)
        CF['sing_users'] = L; self._jh_save('cfg')
        if on:                                                                  # V1.4.74 剛勾的：最近幾天的場次重新聽一次（AI 帶 --sing 重看；剪過的不重剪）
            CF['ai_pri'] = [u] + [x for x in (CF.get('ai_pri') or []) if x != u][:9]   # V1.4.77 唱歌的主播排最前面先做
            try:
                D = self._jh_load('done', {}); SD = self._jh_load('sdone', {}); cut = time.time() - max(1, int(CF.get('days') or 3)) * 86400; n_ = 0
                for k_, v_ in list(D.items()):
                    if str(v_.get('u') or '') != u or float(v_.get('t') or 0) < cut: continue
                    SD.pop(str(k_), None)
                    try: self._jh_ai_p(int(k_)).unlink(); n_ += 1
                    except Exception: pass
                self._jh_save('sdone')
                if n_: self._jh_log(f'🎤 @{u} 勾了唱歌：最近 {n_} 場排回去讓 AI 重聽')
            except Exception: pass
        return {'ok': True, 'message': (f'🎤 @{u} 會找唱歌（最近幾天的場次也會重聽一次）' if on else f'@{u} 不找唱歌了'), 'sing': L}

    def _jh_sing_edit(self, id_, act, d):
        """V1.4.70 長按歌曲卡：name（改歌名／歌手）、note（備註）、notme（不是主播唱的 → 藏起來、記下來）、undo."""
        d = d or {}; S = self._jh_S(); id_ = str(id_ or '')
        with S['lk']:
            I = self._jh_load('items', {}); it = I.get(id_)
            if not it or it.get('k') != 'sing': return {'ok': False, 'message': '找不到這首'}
            if act == 'name':
                it['song'] = str(d.get('song') or '').strip()[:80] or it.get('song'); it['art'] = str(d.get('art') or '').strip()[:60]; it['ed'] = 1; msg = '✏ 改好了'
            elif act == 'note': it['note'] = str(d.get('note') or '').strip()[:200]; msg = '📝 備註存好了'
            elif act == 'notme':
                it['hid'] = 8; it['bg'] = 1; msg = '🎧 標成不是主播唱的（藏起來了；之後判斷會參考）'
                CF = self._jh_cfg(); CF.setdefault('sing_neg', []).append({'u': it.get('u'), 'song': it.get('song'), 't': round(time.time())}); CF['sing_neg'] = CF['sing_neg'][-300:]; self._jh_save('cfg')
            else: return {'ok': False, 'message': '不認得'}
        self._jh_save('items'); return {'ok': True, 'message': msg}

    def _jh_sing_lookup(self, q):
        """lrclib.net 搜歌詞（免費、不用帳號）；1 秒最多 1 次；回 [(歌名, 歌手, 歌詞)]."""
        import urllib.request, urllib.parse
        S = self.__dict__.setdefault('_sing_s', {}); w = 1.1 - (time.time() - float(S.get('t') or 0))
        if w > 0: time.sleep(w)
        S['t'] = time.time()
        rq = urllib.request.Request('https://lrclib.net/api/search?' + urllib.parse.urlencode({'q': q}), headers={'User-Agent': 'TikLive (github.com/tpc20001/TikLive)'})
        with urllib.request.urlopen(rq, timeout=15) as r: J = json.loads(r.read().decode('utf-8', 'replace'))
        return [(str(x.get('trackName') or ''), str(x.get('artistName') or ''), str(x.get('plainLyrics') or '')) for x in (J or [])[:8] if x.get('plainLyrics')]

    def _jh_sing_find(self, sub, maxq):
        """字幕 [(a,b,文字)…] → 歌 [(開始, 結束, 歌名, 歌手, 第一句)]. 連續（間隔 ≤ 6 秒）≥ 40 秒、≥ 6 句的一塊才去查."""
        L = [(float(a), float(b), str(t)) for a, b, t, *_ in sub if str(t).strip()]
        blocks = []; cur = []
        for x in L:
            if cur and x[0] - cur[-1][1] > 6:
                blocks.append(cur); cur = []
            cur.append(x)
        if cur: blocks.append(cur)
        out = []; nq = 0
        for B in blocks:
            todo = [B]
            while todo and nq < maxq:
                blk = todo.pop(0)
                if len(blk) < 6 or blk[-1][1] - blk[0][0] < 40: continue
                cand = sorted({x[2].strip() for x in blk if len(self._jh_sing_norm(x[2])) >= 6}, key=lambda s_: -len(s_))[:2]
                best = None
                for q in cand:
                    if nq >= maxq: break
                    nq += 1
                    try: R = self._jh_sing_lookup(q[:60])
                    except Exception: R = []
                    for nm, art, ly in R:
                        LY = self._jh_sing_norm(ly)
                        hit = [i for i, x in enumerate(blk) if (lambda z: len(z) >= 5 and any(z[k:k + 5] in LY for k in range(0, len(z) - 4, 2)))(self._jh_sing_norm(x[2]))]
                        if len(hit) >= 3 and len(hit) / len(blk) >= 0.3 and (best is None or len(hit) > len(best[2])): best = (nm, art, hit)
                    if best: break
                if not best: continue
                nm, art, hit = best; i0, i1 = hit[0], hit[-1]
                a = max(0.0, blk[i0][0] - 3); b = blk[i1][1] + 3
                if b - a >= 30: out.append((round(a, 1), round(b, 1), nm, art, blk[i0][2][:40]))
                if i0 >= 6: todo.append(blk[:i0])                               # 前後可能還有別首
                if len(blk) - i1 - 1 >= 6: todo.append(blk[i1 + 1:])
        out.sort(); return out

    def _jh_sing_ai(self, sid):
        (self.__dict__.setdefault('_sing_mo', {})).pop(int(sid), None)
        """V1.4.72 AI 元件 1.0.4 的 🎤 結果（每 5 秒：唱歌、講話、音樂）換成開播後秒數；沒有 → None."""
        A = self._jh_ai_load(sid)
        if not A or not A.get('files'): return None
        try: rng = self._hist_ranges(sid) or []
        except Exception: rng = []
        V_ = _side_module('vecs'); RM = V_.rmap(rng); P = []                    # V1.6.33 一支裡接了好幾段的，每一段都算（以前只算最後一段）
        for nm, R in (A.get('files') or {}).items():
            sg = R.get('sg') or {}
            if not sg.get('p'): continue
            if R.get('yt'): a_ = float(R['yt'].get('ra') or 0); L_ = [(a_, a_ + float(R.get('dur') or 0), 0.0)]
            elif nm in RM: L_ = RM[nm]
            else: continue
            for t, s_, sp, mu in sg['p']:
                x_ = V_.at(L_, t)
                if x_ is not None: P.append((x_, float(s_), float(sp), float(mu)))
            for t, o_ in (R.get('mo') or []):                                   # V1.4.73 AI 1.0.5：唱歌時嘴巴張開程度（-1＝看不到臉）
                x_ = V_.at(L_, t)
                if x_ is not None: self.__dict__.setdefault('_sing_mo', {}).setdefault(int(sid), []).append((x_, float(o_)))
        return sorted(P) or None

    def _jh_sing_bg(self, sid, a, b):
        """V1.4.73 這段嘴巴幾乎沒在動 → 1（🎧 可能是背景原唱）；看得到臉的不夠多 → None（不判斷）."""
        V = [o for t, o in (self.__dict__.get('_sing_mo') or {}).get(int(sid), []) if a <= t <= b and o >= 0]
        if len(V) < 8: return None
        m = sum(V) / len(V); sd = (sum((x - m) ** 2 for x in V) / len(V)) ** 0.5
        return 1 if sd < 0.012 and m < 0.08 else 0

    def _jh_sing_ne(self, q):
        """V1.4.91 網易雲音樂用歌詞搜歌（中文歌比 lrclib 多很多；免費、不用帳號；1 秒最多 1 次）→ [(歌名, 歌手, 歌詞)]."""
        import urllib.request, urllib.parse
        S = self.__dict__.setdefault('_sing_s2', {}); w = 1.1 - (time.time() - float(S.get('t') or 0))
        if w > 0: time.sleep(w)
        S['t'] = time.time(); H = {'User-Agent': 'Mozilla/5.0', 'Referer': 'https://music.163.com/'}
        rq = urllib.request.Request('https://music.163.com/api/search/get/web', data=urllib.parse.urlencode({'s': q, 'type': 1006, 'limit': 5, 'offset': 0}).encode(), headers=H)
        with urllib.request.urlopen(rq, timeout=15) as r: J = json.loads(r.read().decode('utf-8', 'replace'))
        out = []
        for x in ((J or {}).get('result') or {}).get('songs') or []:
            try:
                time.sleep(0.6)
                with urllib.request.urlopen(urllib.request.Request(f"https://music.163.com/api/song/lyric?id={int(x['id'])}&lv=1", headers=H), timeout=15) as r2: L2 = json.loads(r2.read().decode('utf-8', 'replace'))
                ly = re.sub(r'\[[^\]]*\]', '', str(((L2 or {}).get('lrc') or {}).get('lyric') or ''))
                if ly.strip(): out.append((str(x.get('name') or ''), '、'.join(str(a_.get('name') or '') for a_ in (x.get('artists') or [])[:2]), ly))
            except Exception: continue
            if len(out) >= 3: break
        return out

    def _jh_sing_name(self, sub, a, b):
        """V1.4.91 這一段的字幕 → 歌名. 使用者：字幕會聽錯，六七成的句子對得上歌詞就算. 
        拿最長的 4 句去 lrclib、2 句去網易雲用歌詞搜歌 → 每個候選的歌詞跟這段每一句比（兩個字一組，一句有一半以上的詞組在歌詞裡＝這句對上）；
        對上 ≥ 60% → ✔；30～60% → 先寫歌名但標 ❓；更少 → 未知. 回 (歌名, 歌手, 第一句, 0＝✔／1＝❓)."""
        L = [(float(x[0]), float(x[1]), str(x[2])) for x in (sub or []) if a - 2 <= float(x[0]) <= b + 2 and str(x[2]).strip()]
        first = L[0][2][:40] if L else ''
        Z = [z for z in (self._jh_sing_norm(x[2]) for x in L) if len(z) >= 4]
        self.__dict__['_sing_last'] = {'n': len(Z), 'nc': 0, 'bn': '', 'bs': 0}   # V1.4.93 查歌名的證據（這段字幕幾句、找到幾個候選、最像哪首幾成）
        if len(Z) < 2: return ('', '', first, 1)
        cand = sorted({x[2].strip() for x in L if len(self._jh_sing_norm(x[2])) >= 5}, key=lambda s_: -len(s_))
        C = {}; CH = self.__dict__.setdefault('_sing_qc', {})
        def add(R):
            for nm, art, ly in R or []:
                k_ = self._jh_sing_norm(nm) + '|' + self._jh_sing_norm(art)
                if k_ not in C: C[k_] = (nm, art, ly)
        for q in cand[:4]:
            k = 'l:' + q[:60]
            if k not in CH:
                try: CH[k] = self._jh_sing_lookup(q[:60])
                except Exception: CH[k] = []
            add(CH[k])
        for q in cand[:2]:
            k = 'n:' + q[:60]
            if k not in CH:
                try: CH[k] = self._jh_sing_ne(q[:60])
                except Exception: CH[k] = []
            add(CH[k])
        best = None
        for nm, art, ly in C.values():
            LY = self._jh_sing_norm(ly); BG = {LY[k:k + 2] for k in range(len(LY) - 1)}
            if not BG: continue
            hit = sum(1 for z in Z if sum(1 for k in range(len(z) - 1) if z[k:k + 2] in BG) * 2 >= len(z) - 1)
            sc = hit / len(Z)
            if best is None or sc > best[2]: best = (nm, art, sc)
        if len(CH) > 3000: CH.clear()
        self.__dict__['_sing_last'] = {'n': len(Z), 'nc': len(C), 'bn': (best[0] + ' / ' + best[1]) if best else '', 'bs': round(best[2], 2) if best else 0, 'q': [q[:20] for q in cand[:2]]}
        if not best or best[2] < 0.3: return ('', '', first, 1)
        try: nm_, art_ = _s2tw(best[0]), _s2tw(best[1])                        # 網易雲是簡體 → 轉繁體顯示
        except Exception: nm_, art_ = best[0], best[1]
        return (nm_, art_, first, 0 if best[2] >= 0.6 else 1)

    def _jh_sing_rename(self, sid, sub, t_end):
        """V1.4.92 使用者：「查到的時候直接換歌名，不要一次查完再一次換」→ 這場還沒查過歌名的唱歌卡，一首一首查，查到一首馬上存（畫面 20 秒更新就看得到）.
        自己改過歌名（✏）的不動. 回 (查了幾首, 查到幾首)."""
        S = self._jh_S(); n = got = 0
        todo = sorted([x for x in self._jh_load('items', {}).values() if x.get('k') == 'sing' and int(x.get('sid') or 0) == int(sid) and not x.get('ed') and not x.get('hid') and int(x.get('nmv') or 0) < 2], key=lambda x: float(x.get('t') or 0))
        for x in todo:
            if t_end and time.time() > t_end: break
            a = float(x.get('t') or 0); b = a + float(x.get('d') or 0)
            S['sing_msg'] = f'🎤 #{sid} 查歌名 {n + 1}/{len(todo)}'
            try: nm_, art, tx, unk = self._jh_sing_name(sub, a, b)
            except Exception: nm_, art, tx, unk = '', '', '', 1
            n += 1
            with S['lk']:
                I = self._jh_load('items', {}); it = I.get(x.get('id'))
                if not it or it.get('ed'): continue
                if nm_: it['song'] = nm_; it['art'] = art; got += 1
                it['unk'] = unk if nm_ else 1; it['nmv'] = 2; it['nd'] = dict(self.__dict__.get('_sing_last') or {})
                if tx and not it.get('tx'): it['tx'] = tx
            self._jh_save('items')
        S['sing_msg'] = f'🎤 #{sid} 歌名查完：{got}／{n} 首查到' if n else ''
        if n: self._jh_log(f'🎤 #{sid} 查歌名：{n} 首裡查到 {got} 首')
        return n, got

    def _jh_sing_round(self, S, t_end):
        try: _side_module('singlab').auto_cut(self, S, t_end)                   # V1.5.32 🎤 新方法：3060 聽完的場次 → 剪成一首一首
        except Exception as ex: self._jh_log(f'🎤 剪唱歌出錯：{type(ex).__name__} {ex}')
        U = self._jh_sgu(); fo = self._jh_focus()
        if not U and not fo: return
        SD = self._jh_load('sdone', {}); WT = S.setdefault('swt', {})
        CC = self._jh_sing_cands(U, SD)
        if fo and str(fo) in SD:                                                # V1.4.92 已經切好的那場：字幕有了就把還沒查的歌名一首一首補上
            try: sub_ = self._stt_sub(fo).get('segs') or []
            except Exception: sub_ = []
            if sub_: self._jh_sing_rename(fo, sub_, t_end + 1800)
            else:
                try:
                    if fo not in self._stt_busy() and not any(int(x['sid']) == fo for x in _stt_state().get('mq2') or []): self._stt_add([fo], manual=True)
                except Exception: pass
                S['sing_msg'] = f'🎯 #{fo} 等字幕轉好再查歌名'
        if fo:                                                                  # V1.4.91 🎯 專注：只做這一場
            CC = []
            if str(fo) not in SD:
                try:
                    u0, ls, sa, ea = (self._web_db('SELECT username, live_start_epoch, started_at, ended_at FROM sessions WHERE id=?', (fo,)) or [[None] * 4])[0]
                    t0_ = float(ls) if ls else datetime.fromisoformat(str(sa)).timestamp(); CC = [(fo, str(u0), '', t0_, datetime.fromisoformat(str(ea)).timestamp())]
                except Exception: CC = []
        for sid, u, g, t0, te in CC:                   # V1.4.86 不受「最近 3 天」和評級限制（以前超過 3 天的場次永遠不會找）
            if time.time() < float(WT.get(sid) or 0): continue
            if self._jh_why_not() or time.time() > t_end: return
            try: sub = self._stt_sub(sid).get('segs') or []
            except Exception: sub = []
            P = self._jh_sing_ai(sid)                                           # V1.4.72 以 AI 為主、字幕只當參考
            if not P and self._hlp_base():                                      # V1.4.78 沒有 AI 唱歌結果就不判斷（以前超過 2 天會改用字幕硬找 → 找不到就記成做完了）
                try:
                    A0 = self._jh_ai_load(sid)
                    if A0 and A0.get('files') and not any((R0.get('sg') or {}).get('p') for R0 in A0['files'].values()):
                        self._jh_ai_p(sid).unlink()                             # 舊的 AI 結果沒有聽唱歌 → 拿掉，讓 3060 帶 --sing 重看
                except Exception: pass
                WT[sid] = time.time() + 300; S['sing_wait'] = S.get('sing_wait', 0) + 1; continue   # V1.4.85 AI 聽完 5 分鐘內就接著找（以前等 30 分）
            ts_ = time.time()
            if P and not sub and sid == fo:                                     # V1.4.91 🎯 專注那場：等字幕轉好再找（歌名要用），不先記成做完
                try:
                    if sid not in self._stt_busy() and not any(int(x['sid']) == sid for x in _stt_state().get('mq2') or []): self._stt_add([sid], manual=True)
                except Exception: pass
                S['sing_msg'] = f'🎯 #{sid} 等字幕轉好再查歌名'; WT[sid] = time.time() + 120; continue
            if not sub and not P:
                if time.time() - te < 3 * 86400: WT[sid] = time.time() + 3600; continue
                st, n = 'none', 0
            else:
                S['cur'] = f'@{u} #{sid} 🎤 找唱歌'; ts_ = time.time()
                try:
                    st, n = self._jh_do_sing(sid, u, t0, sub, P)
                    if sub: self._jh_sing_rename(sid, sub, t_end + 1800)      # V1.4.93 剪到一半被叫停也先把剪好的查歌名（查歌名不用碰硬碟）
                except Exception as ex: st, n = 'err', 0; self._jh_log(f'#{sid} @{u} 唱歌失敗：{ex}')
                if st == 'wait': WT[sid] = time.time() + 1800; continue
            with S['lk']:
                SD[str(sid)] = {'st': st, 'n': n, 't': round(time.time()), 'u': u, 'av': APP_VERSION, 'sec': round(time.time() - ts_, 1)}
                dg_ = (self.__dict__.get('_sing_dg') or {}).pop(int(sid), None)
                if dg_: SD[str(sid)]['dg'] = dg_
                elif not P: SD[str(sid)]['dg'] = {'noai': 1}
            self._jh_save('sdone')
            if n: self._jh_log(f'@{u} #{sid}：🎤 唱歌 {n} 首')

    def _jh_do_sing(self, sid, u, t0, sub, P):
        if P:                                                                   # V1.4.72 AI 切歌、字幕查歌名（兩句以上一致才 ✔）
            try:
                mx = max(p_[1] for p_ in P); hi = sum(1 for p_ in P if p_[1] >= 0.2); mh = sum(1 for p_ in P if p_[3] >= 0.5)
                self._jh_log(f'🎤 #{sid} @{u}：AI 聽了 {len(P) * 5 // 60} 分鐘，唱歌機率最高 {mx:.2f}、唱歌 ≥0.2 有 {hi * 5 // 60} 分鐘、音樂 ≥0.5 有 {mh * 5 // 60} 分鐘')
                srt = sorted(p_[1] for p_ in P)
                self.__dict__.setdefault('_sing_dg', {})[int(sid)] = {'min': len(P) * 5 // 60, 'mx': round(mx, 2), 'p90': round(srt[int(len(srt) * 0.9)], 2), 'hi': hi * 5 // 60, 'mu': mh * 5 // 60}   # V1.4.84 給畫面看（找不到時看得出為什麼）
            except Exception: pass
            segs = []
            for a, b, sc in self._jh_sing_segs(P):                              # V1.4.92 先全部剪好（很快），歌名之後一首一首查、查到一首換一首
                segs.append((a, b, '', '', '', 1, sc, self._jh_sing_bg(sid, a, b)))
        else: segs = [(a, b, nm_, art, tx, 0, None, None) for a, b, nm_, art, tx in self._jh_sing_find(sub)]   # 還沒有 AI：只收歌詞庫對得上的
        if not segs: return ('done', 0)
        try: rng = self._hist_ranges(sid)
        except Exception: rng = []
        files = {Path(str(p)).name: Path(str(p)) for p in (self._vb_index().get(int(sid)) or [])}
        have = self._jh_keys(sid)
        if not rng or any(nm not in files or not str(nm).lower().endswith('.mp4') for _a, _b, nm, _o in rng):
            n = 0                                                               # V1.4.78 原檔刪了：用 YouTube 那支的時間（點了從 YouTube 那一秒播）
            A0 = self._jh_ai_load(sid) or {}
            for a, b, nm_, art, tx, unk, aisc, bg in segs:
                if f's{int(a)}' in have: n += 1; continue
                for R0 in (A0.get('files') or {}).values():
                    y_ = R0.get('yt') or {}; ra = float(y_.get('ra') or 0)
                    if y_.get('vid') and ra - 1 <= a <= ra + float(R0.get('dur') or 0):
                        s0 = max(0, int(a - ra))
                        self._jh_add({'k': 'sing', 'u': u, 'sid': int(sid), 't': round(a, 1), 'd': round(b - a, 1), 'f': f"yt:{y_['vid']}@{s0}", 'song': nm_, 'art': art, 'tx': tx, 'unk': unk, 'aisg': aisc,
                                      'bg': 1 if bg else 0, 'key': f's{int(a)}', 'src': 'yt', 'ytv': {'id': y_['vid'], 's': s0, 'e': s0 + int(b - a) + 1}}); n += 1
                        break
            return ('done' if n or not segs else 'none', n)
        ff = self._experiment_ffmpeg(); n = 0; od = None
        for a, b, nm_, art, tx, unk, aisc, bg in segs:
            if f's{int(a)}' in have: n += 1; continue
            if self._jh_why_not(): return ('wait', n)
            if not self._jh_space_ok(b - a): return ('wait', n)
            for ra, rb, nm, off in rng:
                if not (ra - 1 <= a <= rb): continue
                fa = float(off) + (a - ra); fb = float(off) + (min(b, rb) - ra)
                od = od or self._jh_outdir(u, sid, t0)
                out = od / f"{datetime.fromtimestamp(t0 + a).strftime('%H%M%S')}_唱歌_{re.sub(r'[^0-9A-Za-z一-鿿]+', '', nm_ or '未知歌曲')[:20]}_{int(round(b - a))}秒.mp4"
                self._jh_S()['cur'] = f'@{u} 🎤 剪 {nm_}'
                ok, st, out = self._jh_cut(ff, files[nm], fa, fb, out)
                if ok: self._jh_add({'k': 'sing', 'u': u, 'sid': int(sid), 't': round(ra + st - float(off), 1), 'd': round(fb - st, 1), 'f': str(out), 'song': nm_, 'art': art, 'tx': tx, 'unk': unk, 'aisg': aisc, 'bg': 1 if bg else 0, 'key': f's{int(a)}'}); n += 1
                break
        return ('done', n)

    def _jh_do_talk(self, sid, u, t0, te, sub):
        segs = self._jh_talk_find(sub)
        if not segs: return ('done', 0)
        try: rng = self._hist_ranges(sid)
        except Exception: rng = []
        files = {Path(str(p)).name: Path(str(p)) for p in (self._vb_index().get(int(sid)) or [])}
        if not rng or any(nm not in files or not str(nm).lower().endswith('.mp4') for _a, _b, nm, _o in rng): return ('wait', 0)
        ff = self._experiment_ffmpeg(); n = 0; od = None; have = self._jh_keys(sid)
        for a, b, sc, k, lab, tx in segs:
            if f't{int(a)}' in have: n += 1; continue
            if self._jh_why_not(): return ('wait', n)
            if not self._jh_space_ok(b - a): return ('wait', n)
            for ra, rb, nm, off in rng:
                if not (ra - 1 <= a <= rb): continue
                fa = float(off) + (a - ra); fb = float(off) + (min(b, rb) - ra)
                od = od or self._jh_outdir(u, sid, t0)
                out = od / f"{datetime.fromtimestamp(t0 + a).strftime('%H%M%S')}_{re.sub(r'[^0-9A-Za-z一-鿿]+', '', lab)}_{int(round(b - a))}秒.mp4"
                S_ = self._jh_S(); S_['cur'] = f'@{u} 💬 剪 {lab}'
                ok, st, out = self._jh_cut(ff, files[nm], fa, fb, out)
                if ok: self._jh_add({'k': 'talk', 'u': u, 'sid': int(sid), 't': round(ra + st - float(off), 1), 'd': round(fb - st, 1), 'f': str(out), 'sc': sc, 'cat': k, 'lab': lab, 'tx': tx, 'key': f't{int(a)}'}); n += 1
                break
        return ('done', n)

    def _jh_keys(self, sid):
        """V1.2.91 這場已經剪好（沒藏起來）的段落記號（禮物 g開始秒、跳舞 d開始秒）."""
        return {str(x.get('key')) for x in self._jh_load('items', {}).values() if int(x.get('sid') or 0) == int(sid) and x.get('key') and x.get('hid') not in (2, 3)}   # 👎 藏起來的也算剪過（不要又剪回來）

    def _jh_free_gb(self):
        """V1.2.91 精華那顆（影片庫）還剩幾 GB；讀不到 -1. V1.2.97 記 30 秒（首頁一直被問）."""
        c = self.__dict__.get('_jh_free_c')
        if c and time.time() - c[0] < 30: return c[1]
        try: v = round(shutil.disk_usage(str(Path(self.video_root()))).free / 1e9, 1)
        except Exception: v = -1.0
        self.__dict__['_jh_free_c'] = (time.time(), v); return v

    def _jh_space_ok(self, need_s):
        """V1.2.91 影片庫那顆夠不夠放：至少留 jh.min_free_gb（預設 50 GB）＋這段大概的大小（每秒 1 MB 估）."""
        f = self._jh_free_gb()
        if f < 0: return True
        return f >= float(self._jh_cfg().get('min_free') or 50) + float(need_s or 0) / 1000.0

    def _jh_why_not(self):
        """現在不適合做 → 原因（空字串＝可以）：跟下播後自動剪同一套（程式在關、別的在剪、刪 MP4、電腦忙、搬檔中）；
        V1.2.82 C 槽守門員 2 級才擋（精華寫到影片庫硬碟，C 槽只放很小的封面／數字；1 級常常亮，擋了就永遠做不到）."""
        try: w = self._clipaf_why_not(True)
        except Exception as ex: return str(ex)
        if w: return w
        try:                                                                    # V1.2.94 精華比別的背景工作更讓：CPU ≥ cpu_max（預設 80%）持續 1 分鐘就先等（一般的「電腦忙」要 95% 兩分鐘）
            d = (getattr(getattr(self, 'sysmon', None), 'data', {}) or {}); now = time.time()
            cpu = d.get('cpu') if d.get('t') and now - float(d.get('t') or 0) <= 30 else None
            lim = float(self._jh_cfg().get('cpu_max') or 80); S = self._jh_S(); hard = max(lim + 12.0, 92.0)
            self.__dict__['_jh_slow'] = bool(cpu is not None and float(cpu) >= lim)   # V1.2.100 超過上限＝慢慢看（10 倍速、最低優先權）；再高（≥92%）一分鐘才整個停
            if cpu is not None and float(cpu) >= min(hard, 100.0) and lim < 100:
                S.setdefault('cpu_t', now)
                if now - float(S['cpu_t']) >= 60: return f'CPU {float(cpu):.0f}%（精華讓錄影先）'
            else: S.pop('cpu_t', None)
        except Exception: pass
        return ''

    def _jh_cands(self, dk):
        """[(sid, u, g, 開播 epoch, 下播 epoch)]：S／A／AD／AS、最近 N 天、已經下播、還沒做過的（新的先）. V1.3.05 dk＝'tdone'：字幕有趣片段那一份."""
        G = self._jh_grades(); cfg = self._jh_cfg(); done = self._jh_load(dk, {})
        if not G: return []
        since = datetime.fromtimestamp(time.time() - max(1, int(cfg.get('days') or 3)) * 86400).strftime('%Y-%m-%d')
        us = sorted(G); out = []; GL = {str(k).lower(): k for k in G}
        for i in range(0, len(us), 400):
            ch = us[i:i + 400]
            rows = self._web_db(f"SELECT id, username, live_start_epoch, started_at, ended_at, status FROM sessions WHERE started_at >= ? AND username COLLATE NOCASE IN ({','.join('?' * len(ch))}) ORDER BY id DESC", (since, *ch)) or []
            for sid, u, ls, sa, ea, st in rows:
                if str(sid) in done or not ea or str(st or '').upper() in ('RUNNING', 'LIVE'): continue
                u = GL.get(str(u).lower(), u)                                    # V1.2.92 審核名單和資料庫的大小寫不一樣也對得上
                e = self.engines.get(u)
                if e is not None and getattr(e, 'session_id', None) == sid: continue  # 還在播（斷線等重連中）
                try: t0 = float(ls) if ls else datetime.fromisoformat(str(sa)).timestamp(); te = datetime.fromisoformat(str(ea)).timestamp()
                except Exception: continue
                if time.time() - te < 600: continue
                g = G.get(u, '')
                if dk != 'done' or g == 'S' or cfg.get('a_on', True): out.append((int(sid), str(u), g, t0, te))
        SGU = self._jh_sgu()                                                    # V1.4.82 使用者 12/15：勾唱歌的主播插隊（看動作也排最前面，才接得到 AI 聽歌）
        out.sort(key=lambda x: (x[1] not in SGU, -x[4]))
        if dk in ('done', 'tdone'):                                             # V1.5.87 📦 舊帳號收進來的（日期很舊，上面照天數撈不到）
            try: OL_ = _side_module('oldrun').cands(self, done, dk); h_ = {x[0] for x in OL_}; out = _side_module('oldrun').mix(OL_, [x for x in out if x[0] not in h_])
            except Exception: pass
        return out

    def _jh_outdir(self, u, sid, t0):
        nick = self.streamer_names.get(u, u) or u
        safe = lambda s: re.sub(r'[\\/:*?"<>|\s]+', '_', str(s)).strip('._')[:40] or 'x'
        d = Path(self.video_root()) / 'TikLive_精華' / f'{safe(nick)}_@{safe(u)}' / f"{datetime.fromtimestamp(t0).strftime('%Y%m%d-%H%M')}_#{sid}"
        d.mkdir(parents=True, exist_ok=True); return d

    def _jh_add(self, it):
        import hashlib
        it['id'] = hashlib.sha1(f"{it['k']}:{it['sid']}:{round(float(it['t']), 1)}:{it['f']}".encode('utf-8')).hexdigest()[:12]
        it['made'] = round(time.time())
        try: it['sz'] = int(Path(str(it['f'])).stat().st_size)                    # V1.2.91 首頁寫精華共佔多少
        except Exception: pass
        try: it['fmt'] = self._jh_fmt(it['f'])                                  # V1.3.88 記下格式（LOG 看播不了是不是格式問題）
        except Exception: pass
        S = self._jh_S()
        with S['lk']:
            I = self._jh_load('items', {}); I[it['id']] = it
        self._jh_save('items')
        try: self._jh_thumb(it['id'])                                           # V1.2.92 剛剪好、檔案還在記憶體快取裡：順便做封面（打開主播頁就不用一張一張現做、不再去讀硬碟）
        except Exception: pass
        return it['id']

    def _jh_cut(self, ff, src, a, b, out, aac):
        """無損剪一段（從 a 之前最近的關鍵格開始；畫面解不出來才重壓）→ (ok, 實際開始秒數, 檔案).
        aac＝手機錄屏（MKV、聲音可能是 PCM，MP4 裝不下）：畫面照抄、聲音轉 AAC（很輕）."""
        kw = _no_window_kwargs(idle=True); tmp = out.with_name(out.stem + '.part.mp4')
        if aac:
            # V1.3.04 使用者 12/04「手機錄的精華聲音快了十幾秒」：手機錄屏的關鍵格隔很久，畫面照抄只能從前面的關鍵格開始、聲音卻從要的那一秒開始
            # → 新版 FFmpeg 兩邊各自歸零就差了十幾秒。手機的禮物片段很短（十幾秒～一分鐘）→ 改成整段重壓（優先顯示卡），畫面聲音從同一秒開始
            st = max(0.0, a); ok = False
            try:
                C_ = getattr(QApplication.instance(), '_tlm_enc_ok', None) or {}
                ffg = self._ff_gpu() if C_.get('nvenc_alt') else None
            except Exception: ffg = None
            plans = []
            if ffg: plans.append((ffg, self._video_encoder_args('h264_nvenc')))
            try: e_ = self._video_encoder(ff)
            except Exception: e_ = 'libx264'
            if e_ != 'libx264': plans.append((ff, self._video_encoder_args(e_)))
            plans.append((ff, self._video_encoder_args('libx264')))
            for fx, venc in plans:
                rc, _e = self._clip_run([fx, '-hide_banner', '-loglevel', 'error', '-nostdin', '-ss', f'{st:.3f}', '-i', str(src), '-t', f'{b - st:.3f}', '-map', '0:v:0?', '-map', '0:a:0?'] + venc +
                                        ['-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', '-y', str(tmp)], kw, 600)
                ok = rc == 0 and tmp.exists() and tmp.stat().st_size > 10000
                if ok: break
        elif b - a > 240:                                                        # V1.2.91 長的跳舞段落：照抄、限速讀（不搶硬碟）、時間照長度給；抄不成也不重壓（長片重壓太吃顯示卡／CPU）
            kf = self._clip_keyframe(ff, str(src), max(0.0, a), kw); st = kf if kf is not None and a - kf <= 15 else max(0.0, a)
            tmo = int(max(300, (b - st) / 30.0 * 1.5 + 120))
            for rr in ([],):                                                    # V1.5.31 -readrate 在新版 FFmpeg 壞掉（10 分鐘的段落要剪 5 分鐘以上、會逾時剪不成）→ 改成照抄＋最低硬碟優先權（監看、錄影要用硬碟時它讓）
                rc, e_ = self._clip_run_low([ff, '-hide_banner', '-loglevel', 'error', '-nostdin'] + rr + ['-ss', f'{st:.3f}', '-i', str(src), '-t', f'{b - st:.3f}', '-map', '0:v:0?', '-map', '0:a:0?',
                                         '-c', 'copy', '-avoid_negative_ts', 'make_zero', '-use_editlist', '0', '-movflags', '+faststart', '-y', str(tmp)], kw, tmo)
                break
            ok = rc == 0 and tmp.exists() and tmp.stat().st_size > 10000 and self._clip_video_ok(ff, tmp, kw)
        else:
            ok, _mode, st = self._clip_cut(ff, str(src), max(0.0, a), b, tmp, kw)
        if ok and tmp.exists():
            k_ = 2
            while out.exists(): out = out.with_name(f'{out.stem}_{k_}.mp4'); k_ += 1
            os.replace(str(tmp), str(out)); return True, float(st), out
        try: tmp.unlink()
        except Exception: pass
        return False, a, out

    def _jh_do_gift(self, sid, u, t0, te):
        segs = self._pfx_segs(sid)
        if not segs: return ('wait', 0) if time.time() - te < 3 * 86400 else ('none', 0)   # V1.2.92 手機錄屏晚一點才匯入也等得到（原本 24 小時）
        cfg = self._jh_cfg(); ff = self._experiment_ffmpeg()
        if not ff: return ('wait', 0)
        rows = self._web_db('SELECT id, ts, gift_name, diamonds, nickname FROM gifts WHERE session_id=? AND diamonds>=? ORDER BY ts', (int(sid), int(cfg.get('s_min') or 100))) or []
        if not rows: return ('done', 0)
        CL = []                                                                 # 12 秒內連著送的併成一段
        for rid, ts, g, dd, nk in rows:
            if CL and float(ts) - CL[-1]['t1'] <= 12: c = CL[-1]; c['t1'] = float(ts); c['g'].append((str(g or ''), int(dd or 0), str(nk or '')))
            else: CL.append({'t0': float(ts), 't1': float(ts), 'g': [(str(g or ''), int(dd or 0), str(nk or ''))]})
        n = 0; mk = 0; od = None; have = self._jh_keys(sid)
        for c in CL:
            if f"g{int(c['t0'])}" in have: n += 1; continue                    # V1.2.91 上次等到一半已經剪好的不重剪
            why = self._jh_why_not()
            if why: return ('wait', n)
            if not self._jh_space_ok(30): self._jh_S()['msg'] = '影片庫那顆空間不夠，先等'; return ('wait', n)
            big = max(c['g'], key=lambda x: x[1]); dp = None
            try: dp = self._pfx_gdef(big[0])
            except Exception: dp = None
            pre, post = (dp[0], dp[1]) if dp else (float(cfg.get('s_pre') or 3), float(cfg.get('s_post') or 12))
            for p, e0, dur, _al, _ix in segs:
                a = c['t0'] - e0 - pre; b = c['t1'] - e0 + post
                if b <= 0 or a >= dur: continue
                a = max(0.0, a); b = min(dur, b)
                if b - a < 2: break
                od = od or self._jh_outdir(u, sid, t0)
                dia = sum(x[1] for x in c['g']); nm = re.sub(r'[\\/:*?"<>|\s]+', '_', self._jh_gzh(big[0]))[:20] or '禮物'   # V1.2.98 檔名用官方中文禮物名
                out = od / f"{datetime.fromtimestamp(c['t0']).strftime('%H%M%S')}_{nm}_{dia}鑽.mp4"
                self._jh_S()['cur'] = f'@{u} 🎁 {nm}'
                ok, st, out = self._jh_cut(ff, p, a, b, out, aac=True)
                if ok:
                    names = []
                    for gn, _d, _n in c['g']:
                        if gn not in names: names.append(gn)
                    self._jh_add({'k': 'gift', 'u': u, 'sid': int(sid), 't': round(e0 + st - t0, 1), 'd': round(b - st, 1), 'f': str(out), 'dia': dia, 'gn': '、'.join(names[:4]),
                                  'who': big[2], 'n': len(c['g']), 'key': f"g{int(c['t0'])}"}); n += 1; mk += 1
                break
        if n >= 2 and mk:                                                       # V1.2.83 S 自動接成一支合集（畫面照抄接起來，很快）；V1.2.91 這次沒剪新的就不重接
            try: self._jh_combo_sync(sid)
            except Exception as ex: self._jh_log(f'#{sid} 合集失敗：{ex}')
        return ('done', n)

    def _jh_combo_sync(self, sid):
        """這場的禮物精華（沒藏起來的）接成一支合集；舊的合集藏起來 → 新合集的 id；不到 2 段回 None."""
        I = self._jh_load('items', {})
        L = sorted([x for x in I.values() if int(x.get('sid') or 0) == int(sid) and x.get('k') == 'gift' and not x.get('hid') and Path(str(x.get('f') or '')).is_file()], key=lambda x: float(x.get('t') or 0))
        if len(L) < 2: return None
        ff = self._experiment_ffmpeg()
        if not ff: return None
        od = Path(str(L[0]['f'])).parent; lst = od / f'_combo_{int(time.time())}_{threading.get_ident()}.txt'
        lst.write_text(''.join(f"file '{Path(str(x['f'])).as_posix()}'\n" for x in L), encoding='utf-8')
        out = od / f'合集_{len(L)}段.mp4'; k_ = 2
        while out.exists(): out = od / f'合集_{len(L)}段_{k_}.mp4'; k_ += 1
        tmp = out.with_name(out.stem + '.part.mp4'); self._jh_S()['cur'] = f'#{sid} 接合集'
        rc, err = self._clip_run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', '-movflags', '+faststart', '-y', str(tmp)], _no_window_kwargs(idle=True), 900)
        try: lst.unlink()
        except Exception: pass
        if rc != 0 or not tmp.exists() or tmp.stat().st_size < 10000:
            try: tmp.unlink()
            except Exception: pass
            raise RuntimeError(str(err)[-150:])
        os.replace(str(tmp), str(out))
        with self._jh_S()['lk']:
            for x in I.values():
                if int(x.get('sid') or 0) == int(sid) and x.get('k') == 'combo' and not x.get('hid'): x['hid'] = 3
        return self._jh_add({'k': 'combo', 'u': L[0]['u'], 'sid': int(sid), 't': -1, 'd': round(sum(float(x.get('d') or 0) for x in L), 1), 'f': str(out),
                             'dia': sum(int(x.get('dia') or 0) for x in L), 'gn': f'{len(L)} 段合集', 'n': len(L), 'parts': [x['id'] for x in L]})

    def _jh_scan_file(self, ff, path, rate, helper):
        """一個 MP4 → [(檔內秒數, 8 條由上到下的動作量)]（只解關鍵格、36×64 灰階、跟上一張相減）；中途要停回 None."""
        cmd0 = [ff, '-hide_banner', '-nostdin', '-v', 'info', '-skip_frame', 'nokey', '-threads', '1']
        tail0 = ['-i', str(path), '-map', '0:v:0', '-an', '-sn', '-vf', 'scale=36:64:flags=area,format=gray,split[s][d];[d]tblend=all_mode=difference[dd];[s][dd]vstack,showinfo']   # V1.3.90 上半張＝畫面本身（看 PK 黑邊、坐／站）、下半張＝跟上一張相減（動作量）
        vs = self.__dict__.get('_jh_vs') or ['-fps_mode', 'passthrough']             # V1.3.05 新版 FFmpeg：-vsync 可能不認得 → 先用 -fps_mode，不行再換回 -vsync 0
        self.__dict__['_jh_ser'] = []
        for rr in [[], 'vs']:                                                   # V1.5.31 不用 -readrate：FFmpeg 8.1 設 60 實際只有約 1～5 倍速；下面本來就自己控速度（rate 倍速＋硬碟／電腦忙就停）
            if rr == 'vs':
                if F or not any('fps_mode' in x or 'vsync' in x or 'Unrecognized' in x for x in ER): break
                vs = ['-vsync', '0'] if vs[0] == '-fps_mode' else ['-fps_mode', 'passthrough']; rr = []
            tail = tail0 + vs + ['-f', 'rawvideo', '-pix_fmt', 'gray', 'pipe:1']
            p = subprocess.Popen(cmd0 + rr + tail, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **_no_window_kwargs(idle=True))
            if rate: _io_low_proc(p)                                             # V1.5.31 1060 自己看：硬碟最低優先權，錄影、監看先用
            TS = []; ER = []
            def rd(pp=p):
                for ln in pp.stderr:
                    try: s = ln.decode('utf-8', 'ignore')
                    except Exception: continue
                    m = re.search(r'pts_time:\s*([0-9.]+)', s)
                    if m: TS.append(float(m.group(1)))
                    elif len(ER) < 30: ER.append(s)
            th = threading.Thread(target=rd, daemon=True); th.start(); F = []; last = time.time(); TB = bytes(1 if i > 25 else 0 for i in range(256))
            t_st = time.time(); pz_tot = 0.0; drv = self._jh_hdd_drv(path); bud = 0.0; bt = time.time()
            WD = {'t': time.time(), 'end': False, 'lim': float(self.__dict__.get('_jh_wd_lim') or 600)}                                 # V1.2.93 看門狗：FFmpeg 卡住 10 分鐘沒東西出來（不是我們自己停的）就關掉，不讓精華整個卡死
            def wd_(pp=p, WD=WD):
                while not WD['end']:
                    time.sleep(15)
                    if not WD['end'] and time.time() - WD['t'] > float(WD.get('lim') or 600):
                        WD['killed'] = True
                        try: pp.kill()
                        except Exception: pass
                        return
            threading.Thread(target=wd_, name='TikLiveJHWd', daemon=True).start()
            try:
                while True:
                    ch2 = p.stdout.read(4608); WD['t'] = time.time()
                    if not ch2 or len(ch2) < 4608: break
                    sv = ch2[:2304]; ch = ch2[2304:]
                    mv = memoryview(ch); F.append(tuple(round(sum(mv[k * 288:(k + 1) * 288]) / 288.0, 2) for k in range(8)) + (round(ch.translate(TB).count(1) / 2304.0, 3), self._jh_pkf(sv), bytes(sv[r * 36 + c] for r in range(0, 64, 2) for c in range(0, 36, 2))))   # 上到下 8 條（每條 8 列）＋整張有幾成在變（V1.2.82）
                    if rate and len(TS) >= len(F) > 0:                           # V1.2.88 自己控速度：先停下不讀 → FFmpeg 寫不出來就停（暫停後也不會一口氣追進度）
                        now_ = time.time(); cr = float(rate) if not self.__dict__.get('_jh_slow') else min(float(rate), 10.0)   # V1.2.100 CPU 有點忙：慢慢看（10 倍速）
                        bud += cr * max(0.0, now_ - bt); bt = now_
                        ahead = TS[len(F) - 1] - bud
                        if ahead > 20: time.sleep(min(1.0, ahead / cr))
                    if time.time() - last > 2:
                        last = time.time()
                        if _app_closing(): p.kill(); return None
                        if helper:                                               # V1.4.03 幫手電腦幫別台看：不看這台的精華設定／忙不忙（這台本來就是拿來幫忙的），只看有沒有被取消
                            r_ = helper(TS[-1] if TS else 0) if callable(helper) else False   # V1.4.20 告訴幫手看到第幾秒（顯示進度）
                            while r_ == 'pz' and not _app_closing(): time.sleep(1); WD['t'] = time.time(); r_ = helper(TS[-1] if TS else 0)   # V1.5.67 🚦 效能調度叫這個功能先停：不讀 → FFmpeg 也停；看門狗不算
                            if r_: p.kill(); return None
                            continue
                        try: lv_ = int(self._cg2_level() or 0)
                        except Exception: lv_ = 0
                        if lv_ >= 2: p.kill(); return None
                        t_p = time.time()                                        # V1.2.88 電腦忙／搬檔／那顆硬碟很忙：先停（不讀 → FFmpeg 也停），好了再繼續；停超過 15 分鐘就下次再掃
                        while True:
                            w_ = self._jh_scan_pause(drv)
                            if not w_: break
                            self._jh_S()['pz'] = w_
                            if _app_closing() or time.time() - t_p > 900: p.kill(); self._jh_S()['pz'] = ''; return None
                            time.sleep(2); WD['t'] = time.time()
                        if time.time() - t_p > 0.5: pz_tot += time.time() - t_p; bt = time.time(); self._jh_S()['pz'] = ''   # 停的時間不算預算
            finally:
                WD['end'] = True
                try: p.wait(timeout=30)
                except Exception:
                    try: p.kill()
                    except Exception: pass
                th.join(timeout=5)
            if not F: self.__dict__['_jh_ser'] = [x.strip()[:160] for x in ER[-6:]]   # V1.3.05 掃不到東西：留下 FFmpeg 說了什麼（LOG 看得到）
            if not F and any('fps_mode' in x or 'vsync' in x or 'Unrecognized' in x for x in ER): continue
            if F: self.__dict__['_jh_vs'] = vs
            if not F and rr and any('readrate' in x for x in ER): continue       # 舊版 ffmpeg 沒有 -readrate
            if WD.get('killed'): self._jh_log(f'看動作卡住 10 分鐘，先放掉：{Path(str(path)).name}'); return None   # 被看門狗關掉＝這次不算（下次重掃）
            n = min(len(F), len(TS)); z = TS[0] if n and TS[0] > 1.0 else 0.0   # V1.3.05 有的 MP4 時間不是從 0 開始（FLV 合併來的）→ 換成檔案內的秒數
            return [(TS[i] - z,) + F[i] for i in range(n)]
        return []

    def _jh_scan_pause(self, drv):
        """V1.2.88 看動作掃到一半要不要先停：電腦忙、搬檔、別的在剪…（_jh_why_not）或那顆硬碟忙超過 thumb.max_disk（預設 80%）."""
        try:
            w = self._jh_why_not()
            if w and '程式正在關' not in w: return w
        except Exception: pass
        if drv:
            try:
                lim = float(self.cfg('thumb.max_disk') or 80)
                d = (getattr(getattr(self, 'sysmon', None), 'data', {}) or {})
                b = next((float(v) for k, v in (d.get('disk_busy') or {}).items() if str(k).upper()[:2] == drv), None)
                if lim < 100 and b is not None and b >= lim: return f'{drv} 很忙 {b:.0f}%'
            except Exception: pass
        return ''

    def _jh_feat(self, sid, u, rate, remote):
        """這一場每張關鍵格的動作量（存 _DB_SSD\\jh\\feat\\場次.json，掃過就不用再掃）；還不能掃回 'wait'／沒有影片回 'none'."""
        fp = self._jh_d() / 'feat' / f'{int(sid)}.json'
        try:
            F0 = json.loads(fp.read_text(encoding='utf-8'))
            if F0.get('b') and int(F0.get('v') or 0) >= 4: return F0            # V1.3.05 以前存了空的（一張都沒掃到）→ 重掃；V1.3.90 舊版（沒有 PK／坐站）→ 重掃
        except Exception: pass
        try: rng = self._hist_ranges(sid)
        except Exception: rng = []
        files = {Path(str(p)).name: Path(str(p)) for p in (self._vb_index().get(int(sid)) or [])}
        if not rng: return 'wait'                                               # 還沒有影片（還在轉／沒錄到）：等；3 天後放棄
        if any(nm not in files or not str(nm).lower().endswith('.mp4') for _a, _b, nm, _o in rng): return 'wait'
        ff = self._experiment_ffmpeg()
        if not ff: return 'wait'
        T = []; B = []; src = []; SV = []
        RM = {}
        if remote:                                                              # V1.4.03 🤝 幫手那條線：全部交給幫手看；有一支沒成功就整場放回去（這台的線之後自己看）
            try: RM = self._hlp_remote_jh(list(dict.fromkeys(files[nm] for _a, _b, nm, _o in rng)), sid, u) or {}
            except Exception as ex: self._jh_log(f'@{u} #{sid} 幫手看動作出錯：{ex}'); RM = {}
            if any(nm not in RM for _a, _b, nm, _o in rng): return 'wait'
        for ra, rb, nm, off in rng:
            R = RM.get(nm)
            if R is None:
                why = self._jh_why_not()
                if not why and _side_module('sched').labhold(self) and self._hlp_cfg().get('jh', True) is not False: why = '3060 給唱歌實驗室用，等它用完'   # V1.5.30 不要改成這台自己看（會加重主程式）
                if why: return 'wait'
                self._jh_S()['cur'] = f'@{u} 💃 看動作 {nm}'
                R = self._jh_scan_file(ff, files[nm], rate)
                if R is not None: RM[nm] = R = [tuple(x) for x in R]            # V1.6.33 一支裡接了好幾段（中途斷線）：看一次就好（以前有幾段就整支重看幾次）
            if R is None: return 'wait'
            for ft, *bb in R:
                if float(off) - 1 <= ft <= float(off) + (rb - ra) + 2:
                    sv = bb.pop() if bb and isinstance(bb[-1], (bytes, bytearray)) else None
                    T.append(round(ra + ft - float(off), 2)); B.append(list(bb)); src.append(len(T)); SV.append(sv)
        try: self._jh_pose(B, SV)                                               # V1.3.90 每張跟「平常的樣子」差多少（坐著 → 站起來跳舞，下半身整個不一樣）
        except Exception as ex: self._jh_log(f'@{u} #{sid} 算坐／站失敗：{ex}')
        if not T:                                                               # V1.3.05 一張都沒掃到：不要當成「看過、沒跳舞」，記下原因
            er_ = '；'.join(self.__dict__.get('_jh_ser') or []) or '沒有畫面'
            self._jh_log(f'@{u} #{sid} 看動作一張都沒掃到：{er_[:200]}'); return 'none'
        F = {'v': 4, 'sid': int(sid), 'u': str(u), 't': T, 'b': B, 'rng': rng}
        try: fp.parent.mkdir(parents=True, exist_ok=True); fp.write_text(json.dumps(F), encoding='utf-8')
        except Exception: pass
        return F

    def _jh_rhythm(self, ff, src, a, b):
        """V1.2.86 這一段動作有沒有節奏（跳舞＝跟著拍子一下一下動）：從段落中間取最多 90 秒、每秒 10 張、24×42 灰階相減 → 動作量的自我相關（0.3～1.2 秒一拍）. 0～1，算不出來 None."""
        d = min(90.0, max(0.0, b - a)); st = a + max(0.0, (b - a - d) / 2)
        if d < 15: return None
        try:
            p = subprocess.run([ff, '-hide_banner', '-nostdin', '-v', 'error', '-threads', '1', '-ss', f'{st:.2f}', '-t', f'{d:.2f}', '-i', str(src), '-map', '0:v:0', '-an', '-sn',
                                '-vf', 'fps=10,scale=24:42:flags=area,format=gray,tblend=all_mode=difference', '-f', 'rawvideo', '-pix_fmt', 'gray', 'pipe:1'],
                               stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=300, **_no_window_kwargs(idle=True))
            bb = p.stdout; n = len(bb) // 1008
            if n < 100: return None
            E = [sum(bb[i * 1008:(i + 1) * 1008]) for i in range(n)]; w = 10; M = []; acc = 0.0; q = []
            for i in range(n):
                lo_, hi_ = max(0, i - w), min(n, i + w + 1); M.append(sum(E[lo_:hi_]) / (hi_ - lo_))
            D = [E[i] - M[i] for i in range(n)]; v = sum(x * x for x in D) or 1.0
            return round(max(sum(D[i] * D[i + L] for i in range(n - L)) / v for L in range(3, 13)), 2)
        except Exception: return None

    def _jh_do_dance(self, sid, u, t0, te):
        cfg = self._jh_cfg(); nl = len([1 for x in self.video_recorders]) if hasattr(self, 'video_recorders') else 0
        F = self._jh_feat(sid, u, rate=(40 if nl >= 15 else 120 if nl > 3 else 240))   # V1.3.90 使用者 12/09「判斷太慢」：快一倍（只解關鍵格，CPU 很輕；硬碟忙、電腦忙照樣會停）   # V1.2.99 幾乎沒人在播（白天）就看快一點；硬碟忙照樣會停
        if F == 'wait': return ('wait', 0) if time.time() - te < 3 * 86400 else ('none', 0)
        if F == 'none' or not isinstance(F, dict): return ('none', 0)
        try: sp = (json.loads(_stt_sub_path(sid).read_text(encoding='utf-8')).get('segs') or [])
        except Exception: sp = None
        sens = float((cfg.get('sens') or {}).get(u) or 1.0)
        segs = self._jh_dance_find(F['t'], F['b'], sens, float(cfg.get('min_len') or 40), sp, cap=(7.0 if self._jh_grades().get(u) == 'AD' else 0.0))
        try: segs = list(segs or []) + self._jh_ai_extra(sid, segs or [])       # V1.4.42 🤖 AI 自己找到、原本的方法漏掉的段落也剪
        except Exception as ex: self._jh_log(f'#{sid} 🤖 AI 找段落失敗：{ex}')
        if not segs: return ('done', 0)
        files = {Path(str(p)).name: Path(str(p)) for p in (self._vb_index().get(int(sid)) or [])}; ff = self._experiment_ffmpeg(); n = 0; od = None; have = self._jh_keys(sid)
        for sg_ in segs:
            a, b, sc = sg_[:3]; kk_ = (sg_[3] if len(sg_) > 3 else 'd') + str(int(a))
            if kk_ in have: n += 1; continue                                    # V1.2.91 上次等到一半已經剪好的不重剪
            why = self._jh_why_not()
            if why: return ('wait', n)
            if not self._jh_space_ok(b - a): self._jh_S()['msg'] = '影片庫那顆空間不夠，先等'; return ('wait', n)
            for ra, rb, nm, off in F.get('rng') or []:
                if not (ra - 1 <= a <= rb) or nm not in files: continue
                fa = float(off) + (a - ra); fb = float(off) + (min(b, rb) - ra)
                od = od or self._jh_outdir(u, sid, t0)
                out = od / f"{datetime.fromtimestamp(t0 + a).strftime('%H%M%S')}_跳舞_{int(round(b - a))}秒.mp4"
                self._jh_S()['cur'] = f'@{u} 💃 剪 {int(b - a)} 秒'
                ok, st, out = self._jh_cut(ff, files[nm], fa, fb, out)
                if ok:
                    rh = self._jh_rhythm(ff, out, 0.0, fb - st)                  # V1.2.86 剪好的那支（小）拿來算節奏，不再讀大檔
                    if rh is not None and rh >= 0.3: sc = round(sc * 1.3, 2)
                    t_c = ra + st - float(off); pk = None                        # V1.2.98 封面用動最大的那一刻（不是固定中間）
                    try:
                        PK = [(sum(bb[4:8]), tt) for tt, bb in zip(F['t'], F['b']) if a <= tt <= b and len(bb) >= 8]
                        if PK: pk = round(max(0.0, min(fb - st - 0.5, max(PK)[1] - t_c)), 1)
                    except Exception: pk = None
                    it_ = {'k': 'dance', 'u': u, 'sid': int(sid), 't': round(t_c, 1), 'd': round(fb - st, 1), 'f': str(out), 'sc': sc, 'rh': rh, 'key': kk_, 'pk': pk}
                    if kk_[:1] in ('a', 'b', 'c'): it_['src'] = 'ai'                 # V1.4.42 AI 自己找到的（V1.4.47 起 b）
                    try:                                                        # V1.4.35 🤖 有 AI 結果就順便打分數
                        ai_ = self._jh_ai_judge(sid, t_c, t_c + (fb - st))
                        if ai_:
                            it_['ai'] = ai_; cf_ = self._jh_cfg()
                            if self._jh_ai_seated(ai_): it_['hid'] = 7                  # V1.4.47 坐著晃
                            elif cf_.get('ai_mode', 'mark') == 'hide' and ai_['p'] < float(cf_.get('ai_thr') or 0.4): it_['hid'] = 5
                    except Exception: pass
                    self._jh_add(it_); n += 1
                break
        return ('done', n)

    def _jh_tick(self):
        """_anom_tick 每分鐘（主執行緒，只看時間）：5 分鐘一輪，開背景執行緒."""
        S = self._jh_S(); now = time.time()
        if S['busy'] or now - float(S['t'] or 0) < 300: return
        if not self._jh_cfg().get('on', True): return
        S['t'] = now; S['busy'] = True
        threading.Thread(target=self._jh_work, name='TikLiveJH', daemon=True).start()

    def _jh_work(self):
        S = self._jh_S(); t_end = time.time() + 1200
        try:
            CF_ = self._jh_cfg()
            if not S.get('relinked'):                                            # V1.3.88 開機（熱更新）後先把被影片庫整理搬走的精華搬回來
                S['relinked'] = True
                try:
                    b_, m_ = self._jh_relink()
                    if b_ or m_: self._jh_log(f'被影片庫整理搬走的精華：搬回 {b_} 支' + (f'、找不到 {m_} 支' if m_ else ''))
                except Exception as ex: self._jh_log(f'搬回精華失敗：{ex}')
            if not CF_.get('gfix'):                                              # V1.3.04 以前剪的手機禮物片段聲音不同步 → 藏起來（檔案留著）、那幾場重剪
                I_ = self._jh_load('items', {}); D_ = self._jh_load('done', {}); rs = set()
                with S['lk']:
                    for x in I_.values():
                        if x.get('k') in ('gift', 'combo') and not x.get('hid'): x['hid'] = 3; rs.add(str(x.get('sid')))
                    for k_ in rs: D_.pop(k_, None)
                    CF_['gfix'] = 1
                self._jh_save('items'); self._jh_save('done'); self._jh_save('cfg')
                if rs: self._jh_log(f'手機禮物片段聲音不同步：{len(rs)} 場重剪（舊的藏起來）')
            if not CF_.get('dfix'):                                              # V1.3.05 以前 AD 看過但 0 段的（可能一張都沒掃到）→ 重看一次
                D_ = self._jh_load('done', {})
                with S['lk']:
                    rd_ = [k for k, v in D_.items() if v.get('g') == 'AD' and not v.get('n')]
                    for k_ in rd_: D_.pop(k_, None)
                    CF_['dfix'] = 1
                self._jh_save('done'); self._jh_save('cfg')
                if rd_: self._jh_log(f'AD 以前看過沒找到的 {len(rd_)} 場重看一次')
            if not CF_.get('dv4'):                                               # V1.3.90 使用者 12/09「跳舞的幾乎沒一個準」：舊算法剪的跳舞（沒按 👍 的）藏起來（檔案留著），AD 那幾場用新算法重看
                I_ = self._jh_load('items', {}); D_ = self._jh_load('done', {}); rs = set()
                with S['lk']:
                    for x in I_.values():
                        if x.get('k') == 'dance' and not x.get('hid') and int(x.get('fb') or 0) <= 0: x['hid'] = 4
                    for k_, v_ in list(D_.items()):
                        if v_.get('g') == 'AD': D_.pop(k_, None); rs.add(k_)
                    CF_['dv4'] = 1
                self._jh_save('items'); self._jh_save('done'); self._jh_save('cfg')
                self._jh_log(f'跳舞改新算法（排除 PK、看是不是站起來）：舊的跳舞片段藏起來，AD {len(rs)} 場重看')
            if self._jh_focus():                                                # V1.4.91 🎯 專注模式：只找那一場的唱歌，別的精華先停
                try: self._jh_sing_round(S, t_end)
                except Exception as ex: self._jh_log(f'🎤 唱歌這輪出錯：{ex}')
                S['msg'] = f'🎯 專注 #{self._jh_focus()}：別的精華先停'; return
            try: self._jh_talk_round(S, t_end)                                   # V1.3.05 字幕裡有趣的話（S／A／AD／AS）
            except Exception as ex: self._jh_log(f'字幕片段失敗：{ex}')
            I0 = self._jh_load('items', {}); nsz = 0                             # V1.2.91 舊的補上檔案大小（首頁寫共佔多少）
            for x in list(I0.values()):
                if 'sz' not in x and nsz < 300:
                    nsz += 1
                    try: x['sz'] = int(Path(str(x.get('f') or '')).stat().st_size)
                    except Exception: x['sz'] = 0
            if nsz: self._jh_save('items')
            try: self._jh_ai_recut(S, t_end)                                    # V1.4.42 🤖 後來才有 AI 結果的場次：補剪 AI 找到的段落
            except Exception as ex: self._jh_log(f'🤖 補剪失敗：{ex}')
            C = self._jh_cands(); S['qn'] = len(C); S['cq'] = dict(Counter(c[1] for c in C))
            if not C: S['msg'] = '都做完了'; return
            done = self._jh_load('done', {})
            WT = S.setdefault('wt', {})                                          # V1.2.87 還不能做的（影片還在轉、手機錄屏還沒進來）30 分鐘後再看
            for sid, u, g, t0, te in C:
                if time.time() < float(WT.get(sid) or 0): continue
                with S['lk']:                                                   # V1.4.03 幫手那條線正在看的場次：這條線先跳過（它看完，下一輪這裡只剩剪片）
                    if sid in (S.get('hclaim') or ()): continue
                    S['lsid'] = sid
                why = self._jh_why_not()
                if why: S['msg'] = f'先等：{why}'; return
                if time.time() > t_end: S['msg'] = '這一輪做到這裡，5 分鐘後繼續'; return
                S['cur'] = f'@{u} #{sid}'
                GD = self._jh_load('gdone', {})                                  # V1.4.61 S 的禮物先做（不用等 3060），跳舞等 3060 看好動作再補
                if g == 'S' and str(sid) not in GD:
                    try: stg, ng = self._jh_do_gift(sid, u, t0, te)
                    except Exception as ex: stg, ng = 'err', 0; self._jh_log(f'#{sid} @{u} 禮物失敗：{ex}')
                    if stg != 'wait':
                        with S['lk']: GD[str(sid)] = {'st': stg, 'n': ng, 't': round(time.time())}
                        if len(GD) > 5000:
                            for k_ in sorted(GD, key=lambda k_: GD[k_].get('t') or 0)[:1000]: GD.pop(k_, None)
                        self._jh_save('gdone')
                        if ng: self._jh_log(f'@{u} #{sid}：🎁 禮物 {ng} 段')
                if g != 'AD' and self._hlp_base() and not self._jh_feat_ready(sid) and time.time() - te < 3 * 86400:   # V1.4.61 新加的等級（S／A／AS／B／E／未分類）看動作交給 3060，1060 不多扛；3 天還沒等到才自己做
                    WT[sid] = time.time() + 1800; continue
                try:
                    st, n = self._jh_do_dance(sid, u, t0, te)                    # V1.4.61 每個等級都找跳舞（同一段不會重複剪）
                    if g == 'S':                                                # S 的禮物上面先做了；還在等手機錄屏 → 整場晚點再來
                        gd_ = GD.get(str(sid))
                        if not gd_: st = 'wait'
                        else: st = 'done' if 'done' in (st, gd_.get('st')) else st
                except Exception as ex: st, n = 'err', 0; self._jh_log(f'#{sid} @{u} 失敗：{ex}')
                if st == 'wait':
                    WT[sid] = time.time() + 1800
                    if len(WT) > 2000: WT.clear()
                    continue
                with S['lk']: done[str(sid)] = {'st': st, 'n': n, 't': round(time.time()), 'g': g, 'v': self.JH_ALG, 'u': u}
                self._jh_save('done')
                cq_ = S.get('cq') or {}
                if cq_.get(u): cq_[u] = max(0, int(cq_[u]) - 1); S['qn'] = max(0, int(S.get('qn') or 0) - 1)   # V1.2.90 做完一場，「還有幾場在排」馬上扣
                if n: self._jh_log(f"@{u} #{sid}：{'🎁 禮物＋💃 跳舞' if g == 'S' else '💃 跳舞'} {n} 段")
            S['msg'] = '這一輪做完了'
        finally:
            S['busy'] = False; S['cur'] = ''; S['lsid'] = None

    def _jh_ai_put(self, sid, nm, ai, yt):
        """存一支影片（檔名）的 AI 結果；yt＝YouTube 那種（沒有本機檔）：{'url','vid','off'}."""
        if not isinstance(ai, dict): return
        if 'pv' in ai: ai = dict(ai); pv_ = ai.pop('pv'); _side_module('vecs').shots_put(self, sid, nm, pv_)   # V1.5.69 🖼 看 YouTube 時順手截的小圖（不放進 AI 結果，不然檔案太大）
        p = self._jh_ai_p(sid)
        with self._jh_S()['lk']:
            A = self._jh_ai_load(sid) or {'v': 1, 'files': {}}
            if yt: ai = dict(ai, yt=yt)
            A.setdefault('files', {})[str(nm)] = ai; A['t'] = round(time.time())
            try:
                p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp'); tp.write_text(json.dumps(A), encoding='utf-8'); os.replace(tp, p)
            except Exception as ex: self._jh_log(f'#{sid} AI 結果存不了：{ex}')
        if 1:                                                                   # V1.5.69 只要 AI 看過就建（3060、4080、YouTube、這台的都一樣）
            try: self._jh_vec_build(int(sid))
            except Exception as ex: self._jh_log(f'#{sid} 畫面索引沒建成：{ex}')

    def _jh_ai_tl(self, sid, A):
        """把每支影片的 AI 結果換成「開播後第幾秒」：kf（關鍵格）、dn（段落每秒 4 張）、au（每秒聲音）、e10（每 10 秒的 CLIP 向量）、aw（AI 自己挑的段落）."""
        import base64, struct as _st
        A = A or self._jh_ai_load(sid)
        if not A or not A.get('files'): return None
        try: rng = self._hist_ranges(sid) or []
        except Exception: rng = []
        V_ = _side_module('vecs'); RM = V_.rmap(rng)                            # V1.6.33 一支裡接了好幾段（中途斷線重連）：每一段都換算（以前只留最後一段，前面 AI 看到的跳舞都丟掉了）
        KF = []; DN = []; AU = {}; E10 = []; AW = []
        for nm, R in (A.get('files') or {}).items():
            if R.get('yt'): a_ = float(R['yt'].get('ra') or 0); L_ = [(a_, a_ + float(R.get('dur') or 0), 0.0)]
            elif nm in RM: L_ = RM[nm]
            else: continue
            m = lambda ft: V_.at(L_, ft)
            kf = R.get('kf') or {}; C = kf.get('clip') or {}
            for i, ft in enumerate(kf.get('t') or []):
                x_ = m(ft)
                if x_ is not None: KF.append((x_, kf['np'][i], kf['st'][i], kf['h'][i], {k: v[i] for k, v in C.items()}))
            for w in R.get('dn') or []:
                ML_ = w.get('ml') or []                                         # V1.4.47 AI 元件 1.0.2 起：手腳「相對身體」的動作（坐椅子整個人晃不算）
                for i, ft in enumerate(w.get('t') or []):
                    x_ = m(ft)
                    if x_ is not None:
                        mv_ = ML_[i] if i < len(ML_) and ML_[i] is not None else (w['mv'][i] if not ML_ else None)
                        DN.append((x_, mv_, w['st'][i], w['np'][i]))
            au = R.get('au') or {}
            for i in range(len(au.get('rms') or [])):
                x_ = m(i)
                if x_ is not None: AU[int(x_)] = (au['rms'][i], au['bt'][i] if i < len(au.get('bt') or []) else 0, au['mu'][i] if i < len(au.get('mu') or []) else 0)
            e = kf.get('e10') or {}
            try:
                raw = base64.b64decode(e.get('d') or ''); n = len(raw) // 1024
                for j, k10 in enumerate((e.get('k') or [])[:n]):
                    x_ = m(k10 * 10 + 5)
                    if x_ is not None: E10.append((x_, list(_st.unpack_from('<512e', raw, j * 1024))))
            except Exception: pass
            for a_, b_ in R.get('aw') or []:
                x_ = m(a_); y_ = m(b_)
                if x_ is not None: AW.append((x_, y_ if y_ is not None else x_ + b_ - a_, nm))
        KF.sort(key=lambda r: r[0]); DN.sort(key=lambda r: r[0]); E10.sort(key=lambda r: r[0])
        vs = sorted({str(R.get('ver') or '') for R in (A.get('files') or {}).values() if R.get('ver')})
        return {'kf': KF, 'dn': DN, 'au': AU, 'e10': E10, 'aw': sorted(AW), 'ver': vs[-1] if vs else ''}

    def _jh_ai_feat(self, TL, a, b):
        """這一段（開播後 a～b 秒）的 8 個數字＋CLIP 平均向量：
        clip＝CLIP 覺得像跳舞（跳舞／(跳舞＋坐＋站)）、stand＝主角站著、move＝手腳動多少、beat＝聲音有節拍、pk＝兩個人以上的比例、none＝沒人的比例、h＝主角佔畫面多高、music＝像音樂."""
        K = [r for r in TL['kf'] if a <= r[0] <= b]
        if not K: return None
        n = len(K)
        cd = [r[4].get('dance', 0) / max(1e-6, r[4].get('dance', 0) + r[4].get('sit', 0) + r[4].get('stand', 0)) for r in K if r[4]]
        clip = sum(cd) / len(cd) if cd else 0.0
        pk = sum(1 for r in K if r[1] >= 2) / n; none = sum(1 for r in K if r[1] == 0) / n
        pkc = [r[4].get('pk', 0) for r in K if r[4]]
        if pkc and sum(pkc) / len(pkc) > 0.4: pk = max(pk, sum(pkc) / len(pkc))
        stand = sum(r[2] for r in K) / n; h = sum(r[3] for r in K) / n
        D = [r for r in TL['dn'] if a <= r[0] <= b]
        mv = [r[1] for r in D if r[1] is not None]
        if D:
            stand = max(stand, sum(r[2] for r in D) / len(D)) if len(D) >= 8 else stand
        move = min(1.0, (sorted(mv)[len(mv) // 2] if mv else 0.0) / 0.05) if mv else stand * 0.5   # 每 0.25 秒動 5% 身高以上＝很明顯在動（之後用你的 👍👎 校正）
        U = [TL['au'][s] for s in range(int(a), int(b) + 1) if s in TL['au']]
        beat = min(1.0, (sum(u[1] for u in U) / len(U)) / 0.35) if U else 0.0
        music = (sum(u[2] for u in U) / len(U)) if U else 0.0
        E = [e for t, e in TL['e10'] if a - 5 <= t <= b + 5]
        em = None
        if E:
            em = [sum(c) / len(E) for c in zip(*E)]; nn = math.sqrt(sum(v * v for v in em)) or 1.0; em = [v / nn for v in em]
        if em:                                                                  # V1.4.99 你自己寫的提示詞（3060 算好向量）→ 像跳舞的程度，取比較高的那個（接納更廣）
            try:
                cc = self._jh_ai_prclip(em)
                if cc is not None: clip = max(clip, cc)
            except Exception: pass
        x = [round(v, 4) for v in (clip, stand, move, beat, pk, none, h, music)]
        return x, em

    def _jh_ai_extra(self, sid, segs):
        """V1.4.42 使用者 12/11 20:31「還是沒看到 AI 介入後辨別出的影片片段，一部都沒有」：原本的方法一場常常 0 段（AD 109 場只有 5 段），
        AI 只幫那 5 段打分數當然看不到 → AI 自己挑的段落（站著／像跳舞，3060 每秒 4 張看過手腳）分數夠的也剪出來（key a秒，卡片寫「🤖 AI 找到」）.
        跟原本的段落重疊的不重剪. 回 [(a, b, 分數, 'a')]."""
        TL = self._jh_ai_tl(sid)
        if not TL or not TL.get('aw'): return []
        c = self._jh_cfg(); thr = max(0.2, float(c.get('ai_thr') or 0.4) + 0.05); ml = max(15.0, float(c.get('min_len') or 40) * 0.5)   # V1.4.99 跟著「寬鬆度」走（以前最低 0.45 調不下來）
        occ = [(float(a), float(b)) for a, b, *_ in segs]
        cv = TL.get('ver') or ''
        for it in self._jh_load('items', {}).values():
            if it.get('k') == 'dance' and int(it.get('sid') or 0) == int(sid): occ.append((float(it.get('t') or 0), float(it.get('t') or 0) + float(it.get('d') or 0)))
        out = []; best = None; nsh = 0
        W2 = []
        for a, b, _nm in TL['aw']: W2.extend(self._jh_ai_refine(TL, float(a), float(b)))   # V1.4.47 大段 → 真的在跳的那幾十秒
        ml = max(10.0, min(ml, 20.0))
        for a, b in W2:
            a, b = float(a), float(b)
            if b - a < ml: nsh += 1; continue
            if any(min(b, y) - max(a, x) > 0.3 * (b - a) for x, y in occ): continue
            j = self._jh_ai_judge(sid, a, b, TL)
            if j and (best is None or j['p'] > best[0]): best = (j['p'], j.get('w', ''), j.get('x'), a, b)
            if j and j['p'] >= thr: out.append((round(a, 1), round(b, 1), round(j['p'], 3), 'c' if str(TL.get('ver') or '') >= '1.0.2' else 'b')); occ.append((a, b))   # V1.4.47 新算法 b；V1.4.50 AI V1.0.2 看的用 c（跟舊版並存）
        if out: self._jh_log(f'#{sid} 🤖 AI 自己找到 {len(out)} 段（原本的方法沒抓到）')
        else:                                                                   # V1.4.44 沒找到也記為什麼（AI 挑了幾段、最高幾分、8 個數字），之後拿 LOG 調門檻
            self._jh_log(f"#{sid} 🤖 AI 沒找到夠格的：挑了 {len(TL['aw'])} 大段 → 手腳一直在動的 {len(W2)} 小段（太短 {nsh}）" + (f"，最高 {round(best[0] * 100)} 分 {int(best[3])}～{int(best[4])} 秒（{best[1]}；{best[2]}）" if best else ''))
        return out

    def _jh_ai_seated(self, ai):
        """V1.4.47 使用者 12/12：「明明坐著，只是一直轉辦公椅、左右搖擺…這個主播 25 場都有」→ AI 看到大部分時間是坐著（站著 < 0.25）、畫面有人 → 算不是跳舞."""
        try:
            x = ai.get('x') or []
            return len(x) >= 6 and x[1] < 0.25 and x[5] < 0.5
        except Exception: return False

    def _jh_ai_refine(self, TL, a, b):
        """V1.4.47 使用者 12/12 01:33「抓的 range 太廣…一整段十幾分鐘，跳舞可能就那二十秒…感覺是判別有問題」：
        AI 挑的大段（站著／像跳舞就算）裡，用每秒 4 張的關節點找「手腳一直在大動、人站著、畫面 1～2 個人」的秒數：
        每秒＝那秒的動作中位數；門檻＝max(0.022, 這場平常動作 30 百分位×3)；前後 5 秒裡 3 秒以上在動才算；隔 ≤6 秒的併起來；前後各留 2 秒.
        回 [(開始, 結束)]（開播後秒數）. 沒有每秒 4 張的資料（舊結果）→ 不切（回空，寧可不剪也不要一大段）."""
        D = [r for r in TL['dn'] if a <= r[0] <= b]
        if len(D) < 20: return []
        ALL = sorted(r[1] for r in TL['dn'] if r[1] is not None)
        base = ALL[int(len(ALL) * 0.3)] if ALL else 0.0
        thr = max(0.022, base * 3.0); big = max(0.035, base * 4.5)                # V1.4.48 big＝很大的動作（幾秒就算）
        B = {}
        for t, mv, st, np_ in D: B.setdefault(int(t), []).append((mv, st, np_))
        S0, S1 = int(a), int(b); act = {}
        for sec in range(S0, S1 + 1):
            L = B.get(sec) or []
            mv = sorted(x[0] for x in L if x[0] is not None)
            if not mv: act[sec] = False; continue
            m = mv[len(mv) // 2]; mx = mv[-1]; st = sum(x[1] for x in L) / len(L); npm = max(x[2] for x in L)
            ok_ = st >= 0.35 and 1 <= npm <= 2
            act[sec] = 2 if (ok_ and mx >= big) else 1 if (ok_ and m >= thr) else 0
        # 一秒算「在跳」：那秒有很大的動作，或前後 5 秒裡 3 秒以上手腳一直在動
        hit = sorted(sec for sec in act if act[sec] == 2 or sum(1 for k in range(sec - 2, sec + 3) if act.get(k)) >= 3)
        # V1.4.48 使用者 12/12：「大動作只有兩秒…過了三十秒又兩秒…中間其實都是在跳舞，結果被你刪掉了，這樣也不行」→ 隔 30 秒內的接成一段
        segs = []; cur = None
        for sec in hit:
            if cur and sec - cur[1] <= 30: cur[1] = sec; cur[2] += 1
            else:
                if cur: segs.append(cur)
                cur = [sec, sec, 1]
        if cur: segs.append(cur)
        return [(max(a, x - 3.0), min(b, y + 4.0)) for x, y, n in segs if n >= 4 and y - x >= 4]   # 至少 4 秒有在跳

    def _jh_ai_recut(self, S, t_end):
        """V1.4.42 已經做過精華的 AD 場次，後來才有 AI 結果的 → 再跑一次找跳舞（原本剪過的不重剪，只補 AI 找到的）. 每輪最多做到時間到."""
        CF = self._jh_cfg()
        if int(CF.get('aiv') or 0) < 2:                                         # V1.4.47 舊算法 AI 自己剪的（一整段十幾分鐘）藏起來（檔案留著），用新算法重找
            I = self._jh_load('items', {}); D0 = self._jh_load('done', {}); nh = 0; ys = set()
            with S['lk']:
                for x in I.values():
                    if x.get('src') in ('ai', 'yt') and x.get('k') == 'dance' and not x.get('hid') and int(x.get('fb') or 0) <= 0:
                        x['hid'] = 6; nh += 1
                        if x.get('src') == 'yt': ys.add((int(x.get('sid') or 0), str(x.get('u') or '')))
                for v in D0.values(): v.pop('ai_cut', None)
                CF['aiv'] = 2
            self._jh_save('items'); self._jh_save('done'); self._jh_save('cfg')
            for sid_, u_ in ys:
                try: self._jh_ai_yt_items(sid_, u_)
                except Exception: pass
            try: self._jh_ai_apply(None, rescore=True)                          # 原本方法找到、AI 看是坐著晃的 → 藏起來
            except Exception: pass
            self._jh_log(f'🤖 AI 找段落改新算法（只取手腳一直在動的那幾十秒）：舊的 {nh} 支藏起來、重找')
        if int(CF.get('aiv') or 0) < 3:                                         # V1.4.50 舊片段補上「哪一版 AI 看的」
            I = self._jh_load('items', {}); VV = {}
            with S['lk']:
                for x in I.values():
                    a_ = x.get('ai')
                    if not a_ or a_.get('v'): continue
                    s_ = int(x.get('sid') or 0)
                    if s_ not in VV:
                        A_ = self._jh_ai_load(s_) or {}; vs_ = sorted({str(R.get('ver') or '') for R in (A_.get('files') or {}).values() if R.get('ver')})
                        VV[s_] = vs_[-1] if vs_ else '1.0.1'
                    a_['v'] = VV[s_]
                CF['aiv'] = 3
            self._jh_save('items'); self._jh_save('cfg')
        D = self._jh_load('done', {}); G = self._jh_grades(); todo = []
        try: aid = self._jh_d() / 'ai'; L = sorted(aid.glob('*.json'), key=lambda p_: p_.stat().st_mtime, reverse=True)
        except Exception: L = []
        if int(CF.get('aiv') or 0) < 4:                                         # V1.6.33 中途斷線重連、合成一支的場次：以前只用到最後一段的 AI 結果 → 原檔還在的，前面幾段補找一次（AI 不用重看）
            nr = 0
            for p_ in L[:400]:
                if _app_closing(): return
                v = D.get(p_.stem) or {}
                if v.get('st') not in ('done', 'none') or v.get('rc'): continue
                try: _l, fs_, sg_ = self._web_replay_files(int(p_.stem)); k_ = [x['f'] for x in sg_ if fs_[x['f']]['kind'] == 'video']; ok_ = len(k_) > len(set(k_)) and self._jh_feat_ready(int(p_.stem))
                except Exception: continue
                if ok_: v['rc'] = 1; nr += 1
                time.sleep(0.02)
            CF['aiv'] = 4; self._jh_save('done'); self._jh_save('cfg')
            if nr: self._jh_log(f'🤖 中途斷線、接成一支的 {nr} 場：以前只用到最後一段的 AI 結果，前面幾段補找跳舞（不用重看）')
        for p_ in L[:400]:
            try: sid = int(p_.stem)
            except Exception: continue
            v = D.get(str(sid)) or {}
            if not v or v.get('g') != 'AD' and not v.get('rc') or v.get('st') not in ('done', 'none'): continue
            try: mt = p_.stat().st_mtime
            except Exception: continue
            if float(v.get('ai_cut') or 0) >= mt and not v.get('rc'): continue
            todo.append((sid, str(v.get('u') or ''), mt))
        for sid, u, mt in todo:
            if time.time() > t_end or self._jh_why_not(): return
            if not u or G.get(u) != 'AD' and not (D.get(str(sid)) or {}).get('rc'): continue
            try:
                rw = self._web_db('SELECT live_start_epoch, started_at, ended_at FROM sessions WHERE id=?', (sid,)) or []
                ls, sa, ea = rw[0]; t0 = float(ls) if ls else datetime.fromisoformat(str(sa)).timestamp(); te = datetime.fromisoformat(str(ea)).timestamp()
            except Exception: continue
            S['cur'] = f'@{u} #{sid} 🤖 補剪 AI 找到的'
            try: st, n = self._jh_do_dance(sid, u, t0, te)
            except Exception as ex: st, n = 'err', 0; self._jh_log(f'#{sid} 🤖 補剪失敗：{ex}')
            if st == 'wait': continue
            with S['lk']:
                d_ = D.get(str(sid)) or {}; d_['ai_cut'] = int(max(time.time(), mt)) + 1; d_['n'] = max(int(d_.get('n') or 0), n); d_.pop('rc', None)
                if n and d_.get('st') == 'none': d_['st'] = 'done'
                D[str(sid)] = d_
            self._jh_save('done')
            try: self._jh_ai_apply(sid, rescore=True)
            except Exception: pass

    def _jh_ai_redo_user(self, u):
        """V1.4.50 使用者 12/12：「指定主播，就針對他去做」→ 這位的場次全部用最新版 AI 重看（排最前面）；舊版剪的片段留著（卡片寫舊版號），新版找到的另外剪."""
        u = str(u or '').strip().lstrip('@')
        if not u: return {'ok': False, 'message': '沒有指定主播'}
        D = self._jh_load('done', {}); n = 0
        for k, v in D.items():
            if str(v.get('u') or '') != u: continue
            try: self._jh_ai_p(int(k)).unlink(); n += 1
            except Exception: pass
        for sid in list(self._yt_linkmap().keys()):
            try:
                rw = self._web_db('SELECT username FROM sessions WHERE id=?', (sid,)) or []
                if rw and str(rw[0][0] or '') == u and self._jh_ai_p(sid).exists(): self._jh_ai_p(sid).unlink(); n += 1
            except Exception: pass
        CF = self._jh_cfg(); P = [x for x in (CF.get('ai_pri') or []) if x != u]
        CF['ai_pri'] = [u] + P[:9]; CF.setdefault('redo_t', {})[u] = round(time.time()); self._jh_save('cfg')
        try:                                                                    # V1.4.85 唱歌的也重找（以前 AI 重看了，唱歌卻還記著「做過了」不會再找）
            SD = self._jh_load('sdone', {})
            for k_ in [k_ for k_, v_ in SD.items() if v_.get('u') == u]: SD.pop(k_, None)
            self._jh_save('sdone'); self.__dict__.pop('_jh_shc', None); self._jh_S().setdefault('swt', {}).clear()
        except Exception: pass
        self._jh_log(f'🤖 @{u} 用最新版 AI 重看：{n} 場的舊 AI 結果拿掉、排最前面')
        return {'ok': True, 'message': f'@{u} 排到最前面，3060 醒著就開始用最新版 AI 重看（舊的片段留著，卡片上看得出是哪一版）'}

    def _jh_ai_prdef(self):
        return {
        'dance': [('a photo of a person dancing', '一個人在跳舞'), ('a woman dancing energetically in front of the camera', '女生在鏡頭前很有活力地跳舞'),
                  ('a livestreamer dancing to music', '直播主跟著音樂跳舞'), ('a person doing a dance routine', '一個人在跳一整套舞'),
                  ('a girl dancing in her room', '女生在房間裡跳舞'), ('a person moving their whole body to the beat', '跟著節拍全身在動')],
        'sit': [('a photo of a person sitting and talking to the camera', '坐著對鏡頭講話'), ('a woman sitting in a chair chatting on a livestream', '女生坐在椅子上聊天直播'),
                ('a person sitting at a desk', '坐在桌子前'), ('a close-up of a face talking to the camera', '臉的特寫在講話'), ('a livestreamer sitting and smiling', '直播主坐著微笑')],
        'stand': [('a photo of a person standing still and talking', '站著不動在講話'), ('a woman standing in front of the camera without moving', '女生站在鏡頭前沒在動'), ('a person standing and posing', '站著擺姿勢')],
        'pk': [('a split screen with two people', '分割畫面兩個人'), ('two video streams side by side', '兩個直播畫面並排'), ('a screen divided into two halves with different people', '畫面切成兩半各一個人'), ('a video call with two participants', '兩個人視訊')],
        'empty': [('an empty room', '空房間'), ('a black screen', '黑畫面'), ('a screen with only text', '只有字的畫面'), ('a blurry image with no people', '模糊沒人的畫面')]}

    def _jh_ai_prclip(self, em):
        """你寫的「像跳舞」「不是跳舞」→ 這段畫面比較像哪一邊（0～1）；還沒寫或向量還沒算好回 None."""
        c = self._jh_cfg(); D = c.get('pr_dance') or []; N = c.get('pr_not') or []
        if not D: return None
        V = self._jh_ai_prv(); vd = [V[t] for t in D if t in V]; vn = [V[t] for t in N if t in V]
        if not vd: return None
        sim = lambda v: sum(a * b for a, b in zip(em, v))
        md = max(sim(v) for v in vd); mn = max((sim(v) for v in vn), default=md - 0.03)
        return round(1 / (1 + math.exp(-max(-30, min(30, (md - mn) * 40)))), 4)

    def _jh_ai_prinfo(self):
        c = self._jh_cfg(); V = self._jh_ai_prv(); D = list(c.get('pr_dance') or []); N = list(c.get('pr_not') or [])
        return {'ok': True, 'def': {k: [list(x) for x in v] for k, v in self._jh_ai_prdef().items()}, 'dance': D, 'not': N, 'vec': sum(1 for t in D + N if t in V), 'n': len(D + N),
                'cw': self._jh_ai_cw(), 'thr': float(c.get('ai_thr') or 0.4), 'busy': bool(self.__dict__.get('_jh_prbusy')), 'msg': str(self.__dict__.get('_jh_prmsg') or ''),
                'rule': f"分數＝提示詞像跳舞 {round(self._jh_ai_cw() * 100)}%＋（站著 20、手腳動 50、節拍 15）×{round((1 - self._jh_ai_cw()) / 0.85, 2)}；手腳幾乎沒動 ×0.5、PK ×0.4、沒人 ×0.3；分數 ≥ 及格分（{float(c.get('ai_thr') or 0.4):.2f}）才算跳舞"}

    def _jh_ai_prset(self, d):
        """存你的提示詞（一行一句，中文可以；各最多 12 句）、提示詞比重、及格分 → 背景請 3060 把每句算成向量 → 全部重新打分數."""
        c = self._jh_cfg()
        def lines(v): return [t.strip()[:80] for t in str(v or '').replace('\r', '').split('\n') if t.strip()][:12]
        if 'dance' in d: c['pr_dance'] = lines(d.get('dance'))
        if 'not' in d: c['pr_not'] = lines(d.get('not'))
        try:
            if 'cw' in d: c['clip_w'] = round(max(0.05, min(0.6, float(d['cw']))), 2)
            if 'thr' in d: c['ai_thr'] = round(max(0.1, min(0.8, float(d['thr']))), 2)
        except Exception: pass
        self._jh_save('cfg')
        def run():
            self.__dict__['_jh_prbusy'] = True; V = dict(self._jh_ai_prv()); ok = bad = 0
            try:
                for t in (c.get('pr_dance') or []) + (c.get('pr_not') or []):
                    if t in V: ok += 1; continue
                    self.__dict__['_jh_prmsg'] = f'3060 正在算：{t[:20]}'
                    try:
                        r = self._hlp_http('helper/aitext', data={'q': t}, timeout=150)
                        if r.get('ok') and r.get('v'): V[t] = [float(x) for x in r['v']]; ok += 1
                        else: bad += 1
                    except Exception: bad += 1
                keep = set((c.get('pr_dance') or []) + (c.get('pr_not') or []))
                V = {k: v for k, v in V.items() if k in keep}
                p_ = self._jh_d() / 'prv.json'; tp = p_.with_suffix('.tmp'); tp.write_text(json.dumps(V), encoding='utf-8'); os.replace(tp, p_); self.__dict__['_jh_prv'] = V
                self.__dict__['_jh_prmsg'] = f'算好 {ok} 句' + (f'、{bad} 句沒算成（3060 要開著、AI 元件 V1.0.6）' if bad else '') + '，重新打分數中…'
                self._jh_ai_apply(None, rescore=True)
                self.__dict__['_jh_prmsg'] = f'✔ 已套用（{ok} 句' + (f'，{bad} 句沒算成' if bad else '') + '）'
                self._jh_log(f'🤖 提示詞改了：像跳舞 {len(c.get("pr_dance") or [])} 句、不是 {len(c.get("pr_not") or [])} 句、比重 {self._jh_ai_cw()}、及格分 {c.get("ai_thr")}')
            except Exception as ex: self.__dict__['_jh_prmsg'] = f'出錯：{ex}'
            finally: self.__dict__['_jh_prbusy'] = False
        threading.Thread(target=run, name='TikLivePrompt', daemon=True).start()
        return {'ok': True, 'message': '已存，3060 正在把提示詞算成向量，好了會自動重新打分數'}

    def _jh_ai_rule(self, x):
        """還沒學到你的口味時的打分數（規則）：手腳動 40%＋CLIP 25%＋站著 20%＋節拍 15%；幾乎沒動、PK、沒人扣很多."""
        clip, stand, move, beat, pk, none, h, music = x
        cw = self._jh_ai_cw(); k_ = (1.0 - cw) / 0.85                           # V1.4.99 提示詞（CLIP）比重可以在精華上面調（預設 0.15）
        p = cw * min(1.0, clip * 1.3) + k_ * (0.2 * stand + 0.5 * move + 0.15 * beat)   # V1.4.47 CLIP 對站著的人也說像跳舞 → 再降；手腳一直在動最重要
        if move < 0.3: p *= 0.5
        if pk > 0.5: p *= 0.4
        if none > 0.5: p *= 0.3
        if h < 0.25 and stand < 0.3: p *= 0.7                                   # 人很小又沒站著（遠景、背景）
        return round(max(0.0, min(1.0, p)), 3)

    def _jh_ai_why(self, x):
        clip, stand, move, beat, pk, none, h, music = x
        W = []
        if pk > 0.5: W.append('👥 PK／兩個人')
        if none > 0.5: W.append('🚫 常常沒人')
        if stand >= 0.5: W.append('🧍 站著')
        elif stand < 0.25: W.append('🪑 多半坐著')
        if move >= 0.5: W.append('💃 手腳動很多')
        elif move < 0.2: W.append('手腳沒什麼動')
        if beat >= 0.5: W.append('🎵 有節拍')
        if clip >= 0.5: W.append('CLIP 像跳舞')
        return '・'.join(W[:4])

    def _jh_ai_score(self, x, em):
        """有學過你的 👍👎（各 8 個以上）→ 用學到的（8 個數字＋跟你按 👍／👎 的畫面有多像）；不然用規則."""
        M = self._jh_ai_model(); r = self._jh_ai_rule(x)
        if not M.get('w'): return r, 'rule'
        sg = 0.0
        if em and M.get('g') and M.get('b'):
            sg = sum(a * b for a, b in zip(em, M['g'])) - sum(a * b for a, b in zip(em, M['b']))
        f = list(x) + [sg * 10, r, 1.0]
        z = sum(w * v for w, v in zip(M['w'], f))
        return round(1 / (1 + math.exp(-max(-30, min(30, z)))), 3), 'learn'

    def _jh_ai_judge(self, sid, a, b, TL):
        TL = TL or self._jh_ai_tl(sid)
        if not TL: return None
        r = self._jh_ai_feat(TL, a, b)
        if not r: return None
        x, em = r; p, how = self._jh_ai_score(x, em)
        import base64, struct as _st
        o = {'p': p, 'w': self._jh_ai_why(x), 'x': x, 'm': how, 'v': TL.get('ver') or ''}   # V1.4.50 v＝哪一版 AI 元件看的（卡片上分得出新舊）
        if em: o['e'] = base64.b64encode(_st.pack('<512e', *em)).decode()
        return o

    def _jh_ai_apply(self, sid, rescore):
        """把 AI 分數寫到這場（sid＝None：全部有 AI 的）的跳舞片段；模式是「藏起來」就把分數低的藏起來（hid＝5），分數高回來的再打開."""
        import base64, struct as _st
        S = self._jh_S(); c = self._jh_cfg(); mode = c.get('ai_mode', 'mark'); thr = float(c.get('ai_thr') or 0.4); n = 0
        TLs = {}
        with S['lk']:
            I = self._jh_load('items', {})
            for it in I.values():
                if it.get('k') != 'dance' or (sid is not None and int(it.get('sid') or 0) != int(sid)): continue
                ai = it.get('ai')
                if ai is None or (sid is not None and not rescore):
                    s_ = int(it.get('sid') or 0)
                    if s_ not in TLs: TLs[s_] = self._jh_ai_tl(s_)
                    if not TLs[s_]: continue
                    ai = self._jh_ai_judge(s_, float(it.get('t') or 0), float(it.get('t') or 0) + float(it.get('d') or 0), TLs[s_])
                    if not ai: continue
                elif rescore and ai.get('x'):
                    em = None
                    try: em = list(_st.unpack('<512e', base64.b64decode(ai['e']))) if ai.get('e') else None
                    except Exception: em = None
                    ai = dict(ai); ai['p'], ai['m'] = self._jh_ai_score(ai['x'], em)
                it['ai'] = ai; n += 1
                if int(it.get('fb') or 0) > 0: continue                         # 你按過 👍 的永遠不藏
                if self._jh_ai_seated(ai):                                      # V1.4.47 AI 看到一直坐著（坐辦公椅晃）→ 不管哪個模式都藏（hid＝7，檔案留著）
                    if not it.get('hid'): it['hid'] = 7
                    continue
                if it.get('hid') == 7: it.pop('hid', None)
                if mode == 'hide' and ai['p'] < thr and not it.get('hid'): it['hid'] = 5
                elif it.get('hid') == 5 and (mode != 'hide' or ai['p'] >= thr): it.pop('hid', None)
        if n: self._jh_save('items')
        return n

    def _jh_ai_train(self):
        """用你按過 👍／👎 的跳舞片段（有 AI 數字的）學：邏輯迴歸（純 Python，幾百筆一下就好）＋ 👍、👎 各自的平均畫面向量. 各 8 筆以上才用."""
        import base64, struct as _st
        I = self._jh_load('items', {}); G = []; B = []
        for it in I.values():
            ai = it.get('ai') or {}; fb = int(it.get('fb') or 0)
            if it.get('k') != 'dance' or not fb or not ai.get('x'): continue
            em = None
            try: em = list(_st.unpack('<512e', base64.b64decode(ai['e']))) if ai.get('e') else None
            except Exception: em = None
            if not it.get('ai_tp'): (G if fb > 0 else B).append((ai['x'], em))
        for it in I.values():                                                   # V1.4.48 你標出「真正在跳的地方」：標的＝對、剩下的＝不是
            for o_, L_ in ((it.get('ai_tp'), G), *((n_, B) for n_ in (it.get('ai_tn') or []))):
                if not o_ or not o_.get('x'): continue
                em = None
                try: em = list(_st.unpack('<512e', base64.b64decode(o_['e']))) if o_.get('e') else None
                except Exception: em = None
                L_.append((o_['x'], em))
        M = {'n': [len(G), len(B)], 't': round(time.time())}
        if len(G) >= 8 and len(B) >= 8:
            def mean(L):
                L = [e for _x, e in L if e]
                if not L: return None
                v = [sum(c) / len(L) for c in zip(*L)]; nn = math.sqrt(sum(a * a for a in v)) or 1.0; return [a / nn for a in v]
            g, b = mean(G), mean(B); M['g'] = g; M['b'] = b
            def fx(x, em):
                sg = (sum(p * q for p, q in zip(em, g)) - sum(p * q for p, q in zip(em, b))) if (em and g and b) else 0.0
                return list(x) + [sg * 10, self._jh_ai_rule(x), 1.0]
            X = [fx(x, e) for x, e in G] + [fx(x, e) for x, e in B]; Y = [1.0] * len(G) + [0.0] * len(B)
            wg = len(B) / max(1, len(G)); W_ = [wg] * len(G) + [1.0] * len(B)          # 兩邊數量不一樣時平衡一下
            w = [0.0] * len(X[0]); lr = 0.5; lam = 0.01
            for _ in range(600):
                gr = [0.0] * len(w)
                for f, y, sw in zip(X, Y, W_):
                    z = sum(a * c for a, c in zip(w, f)); pr = 1 / (1 + math.exp(-max(-30, min(30, z))))
                    for j in range(len(w)): gr[j] += sw * (pr - y) * f[j]
                w = [w[j] - lr * (gr[j] / len(X) + lam * w[j]) for j in range(len(w))]
            ok = sum(1 for f, y in zip(X, Y) if (sum(a * c for a, c in zip(w, f)) > 0) == (y > 0.5))
            M['w'] = [round(v, 5) for v in w]; M['acc'] = round(ok / len(X), 3)
        try: (self._jh_d() / 'ai_model.json').write_text(json.dumps(M), encoding='utf-8')
        except Exception: pass
        self.__dict__['_jh_aim'] = M
        return M

    def _jh_ai_retrain_soon(self):
        """按了 👍／👎 → 20 秒後（連續按的併成一次）背景重新學、重算全部分數."""
        def run():
            time.sleep(20)
            if time.time() - float(self.__dict__.get('_jh_ai_rt') or 0) < 19: return
            try:
                M = self._jh_ai_train(); self._jh_ai_apply(None, rescore=True)
                if M.get('w'): self._jh_log(f"🤖 AI 學了你的 👍 {M['n'][0]}／👎 {M['n'][1]}，自己對照的準確率 {round(M.get('acc', 0) * 100)}%")
            except Exception as ex: self._jh_log(f'🤖 AI 學習失敗：{ex}')
        self.__dict__['_jh_ai_rt'] = time.time()
        threading.Thread(target=run, name='TikLiveAiLearn', daemon=True).start()

    def _jh_ytp(self):
        """V1.5.54 ▶ YouTube 舊場次做到哪（這次開 TikLive 以來）：3060 那條、第二台幫手那條."""
        try:
            S1 = self.__dict__.get('_hlp_s') or {}; H2 = _side_module('hlp2').pub(self); T = H2.get('stat') or {}
            return {'a': {'done': int(S1.get('yt_done') or 0), 'seg': int(S1.get('yt_seg') or 0), 'q': S1.get('ai_ytq'), 'err': S1.get('yt_err') or {}},
                    'b': {'name': H2.get('name'), 'done': int(T.get('yt_done') or 0), 'seg': int(T.get('yt_seg') or 0), 'q': T.get('ytq'), 'why': T.get('yt_why') or '', 'err': T.get('yt_err') or {}} if H2.get('url') else None}
        except Exception: return None

    def _jh_ai_stat(self):
        I = self._jh_load('items', {}); D = [x for x in I.values() if x.get('k') == 'dance']
        A = [x for x in D if x.get('ai')]; M = self._jh_ai_model(); c = self._jh_cfg()
        try: na = len(list((self._jh_d() / 'ai').glob('*.json')))
        except Exception: na = 0
        return {'sessions': na, 'items': len(D), 'judged': len(A), 'hidden': sum(1 for x in D if x.get('hid') == 5), 'seated': sum(1 for x in D if x.get('hid') == 7),
                'learn': (M.get('n') or [0, 0]), 'acc': M.get('acc'), 'on': c.get('ai', True) is not False, 'mode': c.get('ai_mode', 'mark'), 'thr': float(c.get('ai_thr') or 0.4),
                'ytp': self._jh_ytp(), 'yt': c.get('ai_yt', True) is not False, 'lane': (self.__dict__.get('_hlp_s') or {}).get('ai_cur', ''), 'test': bool((self.__dict__.get('_hlp_s') or {}).get('ai_test')), 'test_wait': bool((self.__dict__.get('_hlp_s') or {}).get('ai_test_wait')),
                'ytdlp': (lambda y_, st_: {'ready': bool(y_[0] and y_[1]), 'yt': bool(y_[0]), 'deno': bool(y_[1]), 'inst': st_.get('inst') or '', 'msg': st_.get('inst_msg') or '', 'pct': st_.get('inst_pct'), 'lab': st_.get('inst_lab') or ''})(self._ytdlp_paths(), self._ytdlp_state()), 'test_res': (self.__dict__.get('_hlp_s') or {}).get('ai_test_res', ''), 'ytq': int((self.__dict__.get('_hlp_s') or {}).get('ai_ytq') or 0)}

    def _jh_feat_ready(self, sid):
        """V1.4.61 這場的動作數字（3060 看好的或這台看好的）已經有了."""
        try:
            F0 = json.loads((self._jh_d() / 'feat' / f'{int(sid)}.json').read_text(encoding='utf-8'))
            return bool(F0.get('b') and int(F0.get('v') or 0) >= 4)
        except Exception: return False

    def _jh_ai_yt_items(self, sid, u):
        """YouTube 舊場次：AI 自己挑的段落裡，分數夠的做成精華片段（沒有影片檔：點開直接從 YouTube 那個時間播；封面是 AI 截的小圖）."""
        import base64
        A = self._jh_ai_load(sid); TL = self._jh_ai_tl(sid, A)
        if not TL: return 0
        c = self._jh_cfg(); thr = max(0.25, float(c.get('ai_thr') or 0.4) + 0.1); ml = max(15.0, float(c.get('min_len') or 40) * 0.5)   # V1.4.99 跟著「寬鬆度」走
        have = self._jh_keys(sid); n = 0
        TH = {}
        for nm, R in (A.get('files') or {}).items():
            y_ = R.get('yt') or {}
            for k_, b64 in (R.get('th') or {}).items():
                try: TH[float(y_.get('ra') or 0) + float(k_)] = (b64, y_)
                except Exception: pass
        ml = max(10.0, min(ml, 20.0)); zk = 'w' if str(TL.get('ver') or '') >= '1.0.2' else 'z'   # V1.4.50 V1.0.2 看的 key 用 w（舊版的留著）
        for a0, b0, nm in TL['aw']:
          for a, b in self._jh_ai_refine(TL, float(a0), float(b0)):          # V1.4.47 只取真的在跳的那幾十秒
            if b - a < ml or f'{zk}{int(a)}' in have: continue
            y_ = ((A.get('files') or {}).get(nm) or {}).get('yt') or {}
            if not y_.get('vid'): continue
            ai = self._jh_ai_judge(sid, a, b, TL)
            if not ai or ai['p'] < thr: continue
            s0 = max(0, int(a - float(y_.get('ra') or 0)))
            it = {'k': 'dance', 'u': u, 'sid': int(sid), 't': round(a, 1), 'd': round(b - a, 1), 'f': f"yt:{y_['vid']}@{s0}", 'sc': ai['p'], 'key': f'{zk}{int(a)}',
                  'ai': ai, 'src': 'yt', 'ytv': {'id': y_['vid'], 's': s0, 'e': s0 + int(b - a) + 1}}
            self._jh_add(it); n += 1
            try:                                                                # 封面：離段落中間最近的那張
                mid = (a + b) / 2; k2 = min(TH, key=lambda q: abs(q - mid)) if TH else None
                if k2 is not None and abs(k2 - mid) < 60:
                    d = self._jh_d() / 'th'; d.mkdir(parents=True, exist_ok=True); (d / f"{it['id']}.jpg").write_bytes(base64.b64decode(TH[k2][0]))
            except Exception: pass
        if n: self._jh_log(f'@{u} #{sid} 🤖 從 YouTube 找到 {n} 段跳舞')
        return n

    def _jh_ai_test_dl(self, n):
        """V1.4.43 試跑時按了「下載 YouTube 工具」：開始下載，下載好自己接著試跑（使用者：「按了確定，也不知道有沒有在下載、有沒有在試跑」）."""
        S = self.__dict__.setdefault('_hlp_s', {})
        r = self._ytdlp_install()
        S['ai_test_wait'] = True
        def run():
            try:
                t0 = time.time()
                while time.time() - t0 < 900:
                    time.sleep(3); y, dn = self._ytdlp_paths(); st = self._ytdlp_state()
                    if y and dn and st.get('inst') != 'running': break
                    if st.get('inst') == 'fail': self._jh_log(f"🧪 YouTube 工具沒裝成：{st.get('inst_msg')}"); return
                y, dn = self._ytdlp_paths()
                if y and dn:
                    r2 = self._jh_ai_test(n); self._jh_log('🧪 ' + str(r2.get('message') or ''))
                    if not r2.get('ok'): S['ai_test_res'] = str(r2.get('message') or '')
            finally: S['ai_test_wait'] = False
        threading.Thread(target=run, name='TikLiveAiTestDl', daemon=True).start()
        return {'ok': True, 'message': (r.get('message') or '開始下載') + '；下載好會自己開始試跑'}

    def _jh_ai_test(self, n):
        """V1.4.38 🧪 使用者 12/11：「3060 先讀三支 YouTube 影片…以最近的場次…測試而已」：挑最近有 YouTube 網址的 n 場（不管等級、不管這台還有沒有 MP4），
        交給 3060 的 AI 看 → 找到的段落做成「▶ YouTube 跳舞」片段. 背景跑，進度在精華設定的 AI 區塊."""
        S = self.__dict__.setdefault('_hlp_s', {})
        if S.get('ai_test'): return {'ok': False, 'message': '試跑已經在跑了'}
        info = self._hlp_ping(fresh=True)
        if not info: return {'ok': False, 'message': '3060 沒醒（先按 ⏰ 喚醒）'}
        if not (info.get('ai') or {}).get('ok'): return {'ok': False, 'message': '3060 還沒裝好 AI 判斷元件（在 3060 的幫手畫面按「⬇ 安裝」）'}
        # V1.5.54 幫手自己下載 YouTube（V1.5.51 起），1060 不用先裝下載工具
        L = sorted(self._yt_linkmap().keys(), reverse=True)[:max(1, min(10, int(n or 3)))]
        if not L: return {'ok': False, 'message': '還沒有上傳好的 YouTube 場次'}
        S['ai_test'] = True
        def run():
            got = []
            try:
                for sid in L:
                    try: u = str((self._web_db('SELECT username FROM sessions WHERE id=?', (sid,)) or [['']])[0][0] or '')
                    except Exception: u = ''
                    try: self._jh_ai_p(sid).unlink()                            # 試跑：重看
                    except Exception: pass
                    ok = self._hlp_ai_yt(sid, u)
                    if ok is None: self._jh_log('🧪 AI 試跑：3060 沒回應，先停'); break
                    k_ = self._jh_ai_yt_items(sid, u) if ok else 0
                    got.append(f'@{u} #{sid}：{k_} 段')
                    if ok: self._jh_ai_apply(sid, rescore=True)
            except Exception as ex: self._jh_log(f'🧪 AI 試跑失敗：{ex}')
            finally:
                S['ai_test'] = False; S['ai_cur'] = ''
                self._jh_log('🧪 AI 試跑 YouTube 做完：' + ('；'.join(got) or '沒有結果'))
                S['ai_test_res'] = '；'.join(got) or '沒有結果'
        threading.Thread(target=run, name='TikLiveAiTest', daemon=True).start()
        return {'ok': True, 'message': f'開始試跑：最近 {len(L)} 場 YouTube 交給 3060 的 AI 看（一場大概幾分鐘～十幾分鐘；精華設定的 AI 區塊看進度）'}

    def _jh_trim(self, id_, a, b):
        """V1.4.48 POST jh/trim：使用者在一段裡標出「真正在跳的地方」（a、b＝這段影片裡的秒數；都空＝清掉）.
        → 記在片段 trim；拿來學：標的那段當 👍、剩下夠長的當 👎（AI 學口味用）；標得比整段短很多 → 這位找跳舞的靈敏度調嚴一點（原本的方法）.
        使用者：「讓我去選這個片段…哪邊是真的我需要的，然後他再去修正說應該是 1.0 還是 1.1 還是 0.5」."""
        S = self._jh_S(); id_ = str(id_ or ''); msg = '已記下'
        with S['lk']:
            I = self._jh_load('items', {}); it = I.get(id_)
            if not it: return {'ok': False, 'message': '找不到這一段'}
            d = float(it.get('d') or 0)
            if a is None or b is None or str(a) == '' or str(b) == '':
                it.pop('trim', None); it.pop('ai_tp', None); it.pop('ai_tn', None); self._jh_save('items'); return {'ok': True, 'message': '清掉了'}
            a = max(0.0, min(d, float(a))); b = max(0.0, min(d, float(b)))
            if b - a < 2: return {'ok': False, 'message': '太短了（至少 2 秒）'}
            it['trim'] = [round(a, 1), round(b, 1)]
            if int(it.get('fb') or 0) <= 0: it['fb'] = 1; it.pop('hid', None)    # 標了＝這段裡有跳舞
        sid = int(it.get('sid') or 0); t0 = float(it.get('t') or 0); u = str(it.get('u') or '')
        try:                                                                    # AI：標的那段＝對、前後剩下 ≥ 8 秒的＝不是
            TL = self._jh_ai_tl(sid)
            if TL:
                jp = self._jh_ai_judge(sid, t0 + a, t0 + b, TL)
                if jp: it['ai_tp'] = {k: jp[k] for k in ('x', 'e') if k in jp}
                neg = [(t0, t0 + a)] if a >= 8 else []
                if d - b >= 8: neg.append((t0 + b, t0 + d))
                tn = []
                for x_, y_ in neg:
                    jn = self._jh_ai_judge(sid, x_, y_, TL)
                    if jn: tn.append({k: jn[k] for k in ('x', 'e') if k in jn})
                if tn: it['ai_tn'] = tn
        except Exception: pass
        self._jh_save('items')
        f = (b - a) / max(1.0, d)
        if it.get('k') == 'dance' and it.get('src') not in ('ai', 'yt') and f < 0.6:   # 原本的方法抓太長 → 嚴一點
            c = self._jh_cfg(); s0 = float((c.get('sens') or {}).get(u) or 1.0); s1 = round(max(0.3, s0 * (0.95 if f > 0.3 else 0.9)), 2)
            if s1 != s0:
                with S['lk']: c.setdefault('sens', {})[u] = s1
                self._jh_save('cfg'); msg += f'；這段只有 {round(f * 100)}% 在跳 → 這位找跳舞的靈敏度 {s0:.2f} → {s1:.2f}（嚴一點，下一場開始用）'
        try: self._jh_ai_retrain_soon()
        except Exception: pass
        return {'ok': True, 'message': msg, 'trim': it.get('trim')}

    def _jh_favs(self):
        """V1.4.56 GET jh/favs：所有主播的 ⭐ 最愛放在一起（一個資料夾的感覺，不分等級）；最近加的在最前面."""
        I = self._jh_load('items', {}); SN = self._jh_load('seen', {})
        L = [dict(x) for x in I.values() if x.get('fav') and not x.get('hid')]
        sids = sorted({int(x.get('sid') or 0) for x in L}); t0 = {}
        if sids:
            try:
                for sid, ls, sa in self._web_db(f"SELECT id, live_start_epoch, started_at FROM sessions WHERE id IN ({','.join('?' * len(sids))})", tuple(sids)) or []:
                    t0[int(sid)] = float(ls or 0) or 0
            except Exception: pass
        for x in L:
            x.pop('f', None); x['seen'] = x['id'] in SN; x['name'] = self.streamer_names.get(x.get('u'), x.get('u')); x['t0'] = t0.get(int(x.get('sid') or 0), 0)
        L.sort(key=lambda x: -float(x.get('fav') or 0))
        return {'ok': True, 'items': L}

    def _jh_brain_todo(self):
        if _side_module('sched').off(self, 'clip_ai'): return []                # V1.5.67 🚦 「AI 看片段」按了先停
        I = self._jh_load('items', {}); B = self._jh_brain(); out = []; c = self._jh_cfg()
        if int(c.get('brv') or 0) < 1:                                          # V1.6.34 以前排隊排太久、那邊剛好重開，也被記成「這支不行」：全部再給一次機會（檔案真的不在的，馬上又會記回去）
            n_ = [k for k, v in B.items() if isinstance(v, dict) and v.get('miss')]
            for k in n_: B.pop(k, None)
            c['brv'] = 1; self._jh_save('cfg')
            if n_: self._jh_brain_save()
        for x in I.values():
            if x.get('k') != 'dance' or x.get('hid') or x.get('del') or x['id'] in B: continue
            f = str(x.get('f') or '')
            if not f or f.startswith('yt:') or _side_module('vecs').brwait(self, x['id']) or _side_module('sidehdd').down(self, f): continue
            out.append((float(x.get('made') or 0), x))
        out.sort(key=lambda r: -r[0]); return [x for _m, x in out]

    def _jh_brain_one(self, x):
        """一支片段 → 3060 算向量 → 存. 回 True／False（跳過）／None（幫手出事）."""
        pth = Path(str(x.get('f')))
        if not pth.exists(): self._jh_brain()[x['id']] = {'miss': 1}; self._jh_brain_save(); return False
        size = pth.stat().st_size; jid = self._hlp_fjid('emb', pth, size); off = 0
        with self.__dict__.setdefault('_hlp_uplk', threading.Lock()), open(pth, 'rb') as fh:
            while off < size:
                b = fh.read(16 << 20)
                r = self._hlp_http(f'helper/up?id={jid}&off={off}&size={size}', raw=b, timeout=180)
                if not r.get('ok'): raise RuntimeError(r.get('message') or '上傳失敗')
                off = int(r['got']) if r.get('got') is not None else off + len(b); fh.seek(off); self._view_ease()
        r = self._hlp_http('helper/start', data={'id': jid, 'size': size, 'kind': 'emb', 'label': f"🧠 @{x.get('u')} 片段"[:80]}, timeout=60)
        if not r.get('ok'): raise RuntimeError(r.get('message') or '幫手沒有開始')
        res = self._hlp_ai_wait(jid, limit=1800)
        if res is None: return None
        if res.get('E'): self._jh_brain()[x['id']] = {'t': res.get('t'), 'E': res['E'], 'v': res.get('ver')}; self._jh_brain_save(); return True
        _side_module('vecs').brbad(self, x['id']); return False                 # V1.6.34 沒成功 3 次才算這支不行

    def _jh_vec_build(self, sid): return _side_module('vecs').build(self, sid)

    def _jh_vsearch(self, q, top, lv, q2, us, pg):
        """中文字 → 3060 算文字向量 → 比對每場每 10 秒的畫面向量 → 連在一起的接成一段（中間斷 ≤ 20 秒算同一段；隔更久就分成兩段），
        回 [{sid,u,name,a,b,sc}]（開播後秒數，前後各多留 5 秒），最像的在前."""
        import base64, struct as _st, operator
        d = self._jh_vec_dir()
        if not d.is_dir(): return []
        V_ = _side_module('vecs'); s0 = V_.st(self); A_ = set(int(x) for x in V_._ids(d)); W_ = {}      # V1.5.95 使用者 12/26：一次搜 400 場（新的在前），滑到底再加 400 場
        for i_, u_, t_ in self._web_db('SELECT id, username, started_at FROM sessions', ()) or []:
            if int(i_) in A_: W_[int(i_)] = (str(t_ or ''), u_)
        ids = sorted(A_, key=lambda i: (W_.get(i, ('',))[0], i), reverse=True)
        if us is not None: ids = [i for i in ids if i in W_ and W_[i][1] in us]     # 第二層是主播的名字：只比她的場次
        s0['total'] = len(ids); pn = 400; s0['more'] = len(ids) > (pg + 1) * pn; s0['upto'] = min(len(ids), (pg + 1) * pn); ids = ids[pg * pn:(pg + 1) * pn]
        if not ids: return []
        far = V_.search(self, q, max(80, top), lv, q2, ids)                              # V1.5.69 全部場次交給 3060 比（1060 不費力）；它還沒收齊 → 下面以前的做法（最近 400 場）
        if far is not None: ok_ = set(ids); return self._jh_vs_rows([r_ for r_ in far if r_[0] in ok_], top)      # 舊版的 3060 不認得「只比這幾場」→ 這裡再篩一次
        s0['searched'] = 0; s0['oldh'] = 0; s0['mu'] = s0['sd'] = None
        from array import array
        def tv(q_): return V_.textvec(self, q_)                                 # 3060 有開用 3060，沒開 1060 自己算
        v = tv(q)
        if v is None: return []
        mul = operator.mul; ky = (q, ids[0], ids[-1], len(ids)); CA = s0.setdefault('sca', {})      # V1.5.96 同一句話、同一批：每格的分數記 10 分鐘 → 拉拉桿、再找一次不用重算（1060 才不費力）
        for k_ in [k_ for k_, x_ in list(CA.items()) if time.time() - x_[0] > 600]: CA.pop(k_, None)
        if ky not in CA:
            S = []; SM = []
            for jf in [d / f'{i}.json' for i in ids]:
                try:
                    M = json.loads(jf.read_text(encoding='utf-8')); T = M.get('t') or []; raw = (d / (jf.stem + '.bin')).read_bytes()
                    n = min(len(T), len(raw) // 1024)
                    if not n: continue
                    F = _st.unpack(f'<{n * 512}e', raw[:n * 1024])
                    S.append((int(jf.stem), str(M.get('u') or ''), array('d', T[:n]), array('f', (sum(map(mul, v, F[i * 512:(i + 1) * 512])) for i in range(n)))))
                    SM += [raw[i * 1024:(i + 1) * 1024] for i in range(n // 2 % 40, n, 40)]; time.sleep(.01)      # 每一場歇一下，錄影先
                except Exception: continue
            while len(CA) >= 4: CA.pop(min(CA, key=lambda k_: CA[k_][0]), None)
            CA[ky] = (time.time(), S, SM)
        S, SM = CA[ky][1:]
        if not S: return []
        allv = [x for _s, _u, _t, sc in S for x in sc]; mu = sum(allv) / len(allv)
        sd = math.sqrt(sum((x - mu) ** 2 for x in allv) / len(allv)) or 0.01
        k_, f_ = {1: (-9, -1), 2: (1, .15), 3: (1.4, .165), 4: (1.8, .18), 5: (2.5, .205), 6: (3, .22), 7: (3.5, .24), 8: (4, .262), 9: (4.6, .283), 10: (5.2, .3)}[lv]; s0['mu'], s0['sd'] = mu, sd; hi = max(f_, mu + k_ * sd); lo = max(f_ - .02, mu + (k_ - 1) * sd)                 # 比平常像很多（3 個標準差、至少 0.22）才開始；還算像（2 個標準差）就接著算同一段
        out = []
        for sid, u, T, sc in S:
            cur = None
            for t, x in zip(T, sc):
                if cur and lv < 5 and t - cur[0] > 300: out.append((sid, u) + tuple(cur)); cur = None      # 很鬆的時候一段最長 5 分鐘，不然整場黏成一段
                if cur and x >= lo and t - cur[1] <= 20: cur[1] = t; cur[2] = max(cur[2], x); continue
                if x < hi: continue
                if cur and t - cur[1] <= 20: cur[1] = t; cur[2] = max(cur[2], x)
                else:
                    if cur: out.append((sid, u) + tuple(cur))
                    cur = [t, t, x]
            if cur: out.append((sid, u) + tuple(cur))
        if q2 and out:                                                          # V1.5.96 第二層在 1060 自己比：只看第一層找到的那幾段（前後 10 秒），不等 3060 收齊
            import bisect
            w2 = tv(q2)
            if w2 is None: s0['oldh'] = 2; out = []
            else:
                X = [sum(map(mul, w2, _st.unpack('<512e', b_))) for b_ in SM] or [0.0]; m2 = sum(X) / len(X); s2 = math.sqrt(sum((x - m2) ** 2 for x in X) / len(X)) or 0.01
                h2 = m2 + max(2, k_ - 1) * s2; TT = {sid: T for sid, _u, T, _c in S}; out.sort(key=lambda r_: -r_[4]); G2 = []
                for sid, u, a, b, x in out[:3000]:
                    T = TT[sid]; i0 = bisect.bisect_left(T, a - 10); i1 = bisect.bisect_right(T, b + 10)
                    try:
                        with open(d / f'{sid}.bin', 'rb') as h_: h_.seek(i0 * 1024); raw = h_.read((i1 - i0) * 1024)
                    except OSError: continue
                    z = max((sum(map(mul, w2, _st.unpack_from('<512e', raw, k * 1024))) for k in range(len(raw) // 1024)), default=-1.0)
                    if z >= h2: G2.append((z, (sid, u, a, b, x)))
                G2.sort(key=lambda g: -g[0]); return self._jh_vs_rows([g[1] for g in G2], top)
        out.sort(key=lambda r_: -r_[4]); return self._jh_vs_rows(out, top)

    def _jh_vs_rows(self, out, top):
        """[(場次, 主播, 起, 迄, 分數)] → 畫面要的卡片；場次紀錄沒了、也不在 Others 的（點了沒地方去）不列."""
        NM = getattr(self, 'streamer_names', {}) or {}
        O = self._others(); R = []; T0 = {}; NS_ = {}
        try:                                                                    # V1.5.09 點卡片要直接跳到那個時間：回放用「開播時間＋秒數」
            ss_ = sorted({r_[0] for r_ in out})[:950]
            for sid_, ls_, sa_ in self._web_db(f"SELECT id, live_start_epoch, started_at FROM sessions WHERE id IN ({','.join('?' * len(ss_))})", tuple(ss_)) or []:
                try: T0[int(sid_)] = float(ls_) if ls_ else datetime.fromisoformat(str(sa_)).timestamp()
                except Exception: pass
        except Exception: pass
        CS_ = {}
        for sid, u, a, b, x in out:
            if len(R) >= top: break
            if NS_.get(sid, 0) >= 3: continue                                   # V1.5.97 使用者 12/26：同一場最多三段（最像的先）
            if sid not in T0 and str(sid) not in O: continue
            r_ = {'sid': sid, 'u': u, 'name': NM.get(u, u) or (O.get(str(sid)) or {}).get('name') or u, 'a': round(max(0.0, a - 10), 1), 'b': round(b + 10, 1), 'sc': round(x, 3), 't0': T0.get(sid) or 0}
            try: r_['sh'] = _side_module('vecs').frames(self, sid, a - 5, b + 5, CS_)   # V1.5.69 🖼 那一段的 4 張截圖
            except Exception: r_['sh'] = []
            if str(sid) in O:                                                   # V1.5.03 📦 Others：場次紀錄沒了 → 直接開 YouTube 那個時間
                try: r_['yt'] = self._yt_at(sid, max(0.0, a - 10)); r_['oth'] = 1
                except Exception: pass
            R.append(r_); NS_[sid] = NS_.get(sid, 0) + 1
        return R

    def _jh_brain_sim(self, q):
        """中文字 → 3060 算向量 → 跟每支片段每 2 秒的圖向量比，取最像的那一張. 回 {id: (分數, 第幾秒)}."""
        import base64, struct as _st
        v = _side_module('vecs').textvec(self, q); out = {}
        if v is None: return {}
        for id_, o in self._jh_brain().items():
            best = (-1.0, 0.0)
            for k, e in enumerate(o.get('E') or []):
                try: ee = _st.unpack('<512e', base64.b64decode(e))
                except Exception: continue
                s_ = sum(a * b for a, b in zip(v, ee))
                if s_ > best[0]: best = (s_, (o.get('t') or [0] * 999)[k] if k < len(o.get('t') or []) else k * 2)
            if best[0] > -1: out[id_] = best
        return out

    def _jh_search(self, q, lv, q2, pg):
        """V1.4.80 🔍 精彩搜尋（第一版：文字）：主播名、歌名、歌手、有趣的話、備註、片段時間裡的字幕. 回所有主播符合的片段（新的在前）."""
        q = str(q or '').strip()
        if not q: return {'ok': True, 'items': []}
        def nz(t):
            try: t = _s2tw(str(t or ''))
            except Exception: t = str(t or '')
            return t.lower()
        ws = [nz(w) for w in q.split() if w.strip()]; us = None
        if q2:                                                                  # V1.5.95 第二層：先看是不是主播的名字，不是就當成畫面的描述
            n2 = nz(q2); us = [u for u, n in dict(getattr(self, 'streamer_names', {}) or {}).items() if n2 in nz(n) or n2.lstrip('@') in str(u).lower()] or None
        I = self._jh_load('items', {}) if not pg else {}; SN = self._jh_load('seen', {}); C = self.__dict__.setdefault('_jh_subc', {}); out = []      # 往下載入的只要整場畫面那一邊
        try: BS = self._jh_brain_sim(q) if I and self._jh_brain() else {}                 # V1.4.81 🧠 看畫面找
        except Exception: BS = {}
        if BS:
            sc = sorted(s_ for s_, _t in BS.values()); cut_ = max(0.22, sc[int(len(sc) * 0.9)] if len(sc) >= 10 else 0.25)
            BS = {k: v for k, v in BS.items() if v[0] >= cut_}
        seen_ids = set(); BD = {}
        for id_, (s_, tt) in sorted(BS.items(), key=lambda r: -r[1][0])[:120]:
            x = I.get(id_)
            if not x or x.get('hid') or x.get('del'): continue
            d = dict(x); d.pop('f', None); d['seen'] = x['id'] in SN; d['name'] = self.streamer_names.get(x.get('u'), x.get('u')); d['hit'] = f'🧠 畫面像（{s_:.2f}）'; d['bsc'] = round(s_, 3)
            out.append(d); seen_ids.add(id_); BD[id_] = d
        for x in I.values():
            if x.get('hid') or x.get('del'): continue
            nm = self.streamer_names.get(x.get('u'), x.get('u'))
            base = ' '.join(str(v) for v in (nm, x.get('u'), x.get('song'), x.get('art'), x.get('tx'), x.get('lab'), x.get('note'), x.get('name')) if v)
            sid = int(x.get('sid') or 0); hit = ''
            if not all(w in nz(base) for w in ws):
                if sid not in C:
                    try: C[sid] = [(float(a), float(b), nz(t)) for a, b, t, *_ in (self._stt_sub(sid).get('segs') or [])]
                    except Exception: C[sid] = []
                    if len(C) > 3000: C.clear()
                t0 = float(x.get('t') or 0); t1 = t0 + float(x.get('d') or 0)
                txt = ' '.join(t for a, b, t in C[sid] if b >= t0 - 1 and a <= t1 + 1)
                if not (txt and all(w in nz(base) + ' ' + txt for w in ws)): continue
                k = txt.find(ws[0]); hit = txt[max(0, k - 12):k + 24] if k >= 0 else ''
            if x['id'] in seen_ids: BD[x['id']]['tm'] = 1; BD[x['id']]['hit'] = hit; continue      # 文字、畫面都符合
            d = dict(x); d.pop('f', None); d['seen'] = x['id'] in SN; d['name'] = nm; d['hit'] = hit; d['tm'] = 1
            out.append(d)
        out.sort(key=lambda d: (0 if d.get('tm') else 1, -float(d.get('bsc') or 0), -float(d.get('made') or 0)))
        if us is not None: out = [d for d in out if d.get('u') in set(us)]
        elif q2:
            try: B2 = self._jh_brain_sim(q2) if self._jh_brain() else {}
            except Exception: B2 = {}
            sc = sorted(s_ for s_, _t in B2.values()); c2 = sc[int(len(sc) * .8)] if len(sc) >= 10 else .24; n2 = nz(q2)
            out = [d for d in out if (B2.get(d['id']) or (0,))[0] >= c2 or n2 in nz(' '.join(str(d.get(k) or '') for k in ('song', 'art', 'tx', 'note', 'hit')))]
        try: VS = self._jh_vsearch(q, _side_module('vecs').TOPN[lv], lv, '' if us is not None else q2, us, pg)                                           # V1.5.01 整場畫面搜尋（一段一段）
        except Exception as ex: VS = []; self._jh_log(f'🔍 整場畫面搜尋出錯：{ex}')
        V_ = _side_module('vecs'); vi = V_.info(self); nv = V_.st(self).get('upto') or 0
        return {'ok': True, 'items': out[:400], 'n': len(out), 'brain': len(self._jh_brain()), 'vs': VS, 'nv': nv, 'vi': vi, 'lv': lv, 'q2': q2, 'pg': pg, 'more': bool(V_.st(self).get('more')), 'tot': V_.st(self).get('total') or 0, 'who': [self.streamer_names.get(u, u) for u in (us or [])[:5]], 'vm': {k: V_.st(self).get(k) for k in ('mu', 'sd', 'tot', 'oldh')}}

    def _jh_del(self, id_):
        """V1.4.79 使用者 12/15：🗑 刪除＝判斷沒錯、只是不想留. 刪掉片段檔、卡片不顯示；不算 👎、AI 不會因此變嚴；記錄留著（同一段不會再剪一次）."""
        S = self._jh_S(); id_ = str(id_ or '')
        with S['lk']:
            I = self._jh_load('items', {}); it = I.get(id_)
            if not it: return {'ok': False, 'message': '找不到這一段'}
            f = str(it.get('f') or ''); it['hid'] = 9; it['del'] = round(time.time()); it.pop('fav', None)
        self._jh_save('items')
        gone = ''
        if f and not f.startswith('yt:'):
            try: Path(f).unlink(); gone = '，檔案刪掉了'
            except FileNotFoundError: gone = ''
            except Exception as ex: gone = f'，檔案刪不掉（{ex}）'
        self._jh_log(f"🗑 刪除精華 {it.get('k')} @{it.get('u')} #{it.get('sid')}（不算 👎）{gone}")
        return {'ok': True, 'message': '🗑 刪掉了（不算 👎，AI 不會因此變嚴）' + gone}

    def _jh_fav(self, id_, v):
        """V1.4.56 POST jh/fav：⭐ 最愛（使用者 12/13：一場八段裡最喜歡的那一段）. 打星也當 👍（AI 學口味）；取消星不動 👍."""
        S = self._jh_S(); id_ = str(id_ or ''); v = 1 if v and int(v) > 0 else 0
        with S['lk']:
            I = self._jh_load('items', {}); it = I.get(id_)
            if not it: return {'ok': False, 'message': '找不到這一段'}
            if v: it['fav'] = int(time.time())
            else: it.pop('fav', None)
            up = bool(v and int(it.get('fb') or 0) == 0)
            if up: it['fb'] = 1
        self._jh_save('items')
        if up:
            try: self._jh_ai_retrain_soon()
            except Exception: pass
        return {'ok': True, 'message': '⭐ 加到最愛' if v else '已取消最愛', 'fav': v, 'fb': int(it.get('fb') or 0)}

    def _jh_fb(self, id_, v, why):
        """POST jh/fb：👍＝對／👎＝不是跳舞（藏起來、這位主播的靈敏度降一點）；v＝0 取消. V1.4.80 why＝👎 的原因（坐著晃、特效、不是跳舞、不是主播、鏡頭、其他）."""
        try: self._jh_ai_retrain_soon()                                         # V1.4.35 🤖 學你的口味
        except Exception: pass
        S = self._jh_S(); id_ = str(id_ or '')
        with S['lk']:
            I = self._jh_load('items', {}); it = I.get(id_)
            if not it: return {'ok': False, 'message': '找不到這一段'}
            old = int(it.get('fb') or 0); v = 1 if v and int(v) > 0 else (-1 if v and int(v) < 0 else 0); it['fb'] = v
            if v < 0:
                it['hid'] = 1
                if why: it['fbr'] = str(why)[:20]
            elif 'hid' in it and it.get('hid') == 1 and old < 0: it.pop('hid', None)
        self._jh_save('items'); msg = '已記下'
        if it.get('k') == 'talk' and v != old and it.get('cat'):                 # V1.3.05 字幕片段：同一類 👎 比 👍 多 3 次以上 → 這類以後不剪
            c = self._jh_cfg(); k_ = str(it['cat'])
            with S['lk']: tf = c.setdefault('talk_fb', {}); tf[k_] = int(tf.get(k_) or 0) + (v - old)
            self._jh_save('cfg')
            if int(c['talk_fb'][k_]) <= -3: msg += f"；「{it.get('lab') or k_}」這一類你不喜歡，以後不剪了（按 👍 可以救回來）"
        if it.get('k') == 'dance' and v != old:
            c = self._jh_cfg(); u = str(it.get('u') or ''); s0 = float((c.get('sens') or {}).get(u) or 1.0)
            s1 = s0 * (0.92 if v < 0 else 1.0) if v else s0 / 0.92 if old < 0 else s0
            s1 = round(max(0.3, min(3.0, s1)), 2)
            if s1 != s0:
                with S['lk']: c.setdefault('sens', {})[u] = s1
                self._jh_save('cfg'); msg += f'；這位的靈敏度 {s0:.2f} → {s1:.2f}（下一場開始用，或按「用現在的靈敏度重找」）'
        return {'ok': True, 'message': msg, 'fb': v}

    def _jh_featv(self, sid, u):
        """GET jh/feat：這場的動作曲線（10 秒一點：下半部動作量、有幾條在動）＋用現在靈敏度會抓到的段落（只讀；沒掃過回 none）."""
        try: F = json.loads((self._jh_d() / 'feat' / f'{int(sid)}.json').read_text(encoding='utf-8'))
        except Exception: return {'ok': True, 'none': True}
        T = F.get('t') or []; B = F.get('b') or []
        if not T: return {'ok': True, 'none': True}
        K = 8 if len(B[0]) >= 9 else len(B[0]); h = K // 2; out = []; i = 0; step = 10.0
        while i < len(T):
            j = i; lo = ex = 0.0; n = 0
            while j < len(T) and T[j] < T[i] + step:
                b = B[j][:K]; lo += sum(b[h:]) / (K - h); ex += sum(1 for x in b if x >= 2.0); n += 1; j += 1
            out.append([round(T[i], 1), round(lo / n, 2), round(ex / n, 2)]); i = j
        c = self._jh_cfg(); u = u or str(F.get('u') or '')
        try: sp = (json.loads(_stt_sub_path(sid).read_text(encoding='utf-8')).get('segs') or [])
        except Exception: sp = None
        segs = self._jh_dance_find(T, B, float((c.get('sens') or {}).get(u) or 1.0), float(c.get('min_len') or 40), sp, cap=(7.0 if self._jh_grades().get(u) == 'AD' else 0.0))
        return {'ok': True, 'sid': int(sid), 'pts': out, 'segs': segs, 'k': K, 'sp': bool(sp)}

    def _jh_redo(self, sid):
        """POST jh/redo：用現在的靈敏度重找這場（用存著的動作數字，不用重掃）；舊的跳舞段落藏起來（檔案留著）."""
        S = self._jh_S()
        if S['busy']: return {'ok': False, 'message': '背景正在做別的，等一下再按'}
        r = self._web_db('SELECT username, live_start_epoch, started_at, ended_at FROM sessions WHERE id=?', (int(sid),))
        if not r: return {'ok': False, 'message': '找不到這場'}
        u, ls, sa, ea = r[0]; u = {str(k).lower(): k for k in self._jh_grades()}.get(str(u).lower(), u)   # V1.2.92 大小寫照審核名單
        try: t0 = float(ls) if ls else datetime.fromisoformat(str(sa)).timestamp(); te = datetime.fromisoformat(str(ea)).timestamp() if ea else time.time()
        except Exception: return {'ok': False, 'message': '這場的時間讀不到'}
        S['busy'] = True
        def run_():
            try:
                with S['lk']:
                    I = self._jh_load('items', {})
                    for it in I.values():
                        if int(it.get('sid') or 0) == int(sid) and it.get('k') == 'dance' and not it.get('fb'): it['hid'] = 2
                self._jh_save('items')
                st, n = self._jh_do_dance(int(sid), str(u), t0, te)
                with S['lk']: self._jh_load('done', {})[str(sid)] = {'st': st, 'n': n, 't': round(time.time()), 'g': self._jh_grades().get(u, ''), 'v': self.JH_ALG, 'redo': 1, 'u': str(u)}
                self._jh_save('done'); self._jh_log(f'@{u} #{sid} 重找：{n} 段')
            except Exception as ex: self._jh_log(f'#{sid} 重找失敗：{ex}')
            finally: S['busy'] = False; S['cur'] = ''
        threading.Thread(target=run_, name='TikLiveJHRedo', daemon=True).start()
        return {'ok': True, 'message': '開始重找（背景），等一下重新整理'}

    def _jh_combo(self, sid):
        """POST jh/combo：把這場的禮物精華接成一支合集（背景）."""
        S = self._jh_S()
        if S['busy']: return {'ok': False, 'message': '背景正在做別的，等一下再按'}
        I = self._jh_load('items', {})
        n = sum(1 for x in I.values() if int(x.get('sid') or 0) == int(sid) and x.get('k') == 'gift' and not x.get('hid'))
        if n < 2: return {'ok': False, 'message': '這場的禮物精華不到 2 段，不用接'}
        S['busy'] = True
        def run_():
            try:
                if self._jh_combo_sync(sid): self._jh_log(f'#{sid} 合集 {n} 段')
            except Exception as ex: self._jh_log(f'#{sid} 合集失敗：{ex}')
            finally: S['busy'] = False; S['cur'] = ''
        threading.Thread(target=run_, name='TikLiveJHCombo', daemon=True).start()
        return {'ok': True, 'message': f'開始把 {n} 段接成合集（背景），好了會出現在這場最上面'}

    def _jh_home(self):
        G = self._jh_grades(); I = self._jh_load('items', {}); SN = self._jh_load('seen', {})
        per = {}; ws_ = {}; son_ = self._jh_sing_ai_on()
        for it in list(I.values()):
            if it.get('hid') or it.get('del') or it.get('k') == 'combo': continue   # V1.2.81 👎／重找藏起來的不算；V1.2.89 合集＝同樣的片段接起來，不重複算；V1.5.08 🗑 刪掉的不算
            if it.get('k') == 'sing' and not son_ and not it.get('sg2'): continue                     # V1.5.08 唱歌 AI 停用中：以前試驗切的唱歌片段不算（巫娜那 31 段）
            u = it.get('u'); p = per.setdefault(u, {'new': 0, 'n': 0, 'last': 0, 'nb': 0, 'ns': 0}); w_ = ws_.setdefault(u, (set(), set(), set(), set())); k_ = {'sing': 1, 'talk': 2, 'gift': 3}.get(it.get('k'), 0)
            p['n'] += 1; p[('nd', 'nsg', 'ntk', 'ngf')[k_]] = p.get(('nd', 'nsg', 'ntk', 'ngf')[k_], 0) + 1; p['last'] = max(p['last'], float(it.get('made') or 0))
            if it.get('id') not in SN:
                w_[k_].add(it.get('sid') or it.get('id'))
        for u, z_ in ws_.items(): per[u].update(zip(('new', 'ns', 'nb', 'ng'), map(len, z_)))      # V1.5.88、V1.5.92 使用者 12/26：圓圈都算「幾場」——右上橘＝跳舞、右下紫＝唱歌、左下綠＝有趣的話（左上藍＝禮物，只有 S）；同一場三種都有就各加一
        live = {u for u, e in self.engines.items() if self.engine_status.get(u) == 'LIVE'} if hasattr(self, 'engine_status') else set()
        try: MD_ = _side_module('mondays').days(self)                            # V1.6.13 🗓 監控了幾天
        except Exception: MD_ = {}
        groups = []; DN = self._jh_load('done', {}); dz = Counter(); nn = Counter()   # V1.2.96 還沒有片段的：處理過幾場沒找到／幾場沒有手機錄屏（影片）
        for v in list(DN.values()):
            if v.get('st') == 'none': nn[v.get('u')] += 1
            elif v.get('st') == 'done' and not v.get('n'): dz[v.get('u')] += 1
        PZ_ = self._jh_pz()                                                     # V1.5.22 封存的主播：不在等級裡，收到最下面「封存」
        for g in tuple(self.JH_DGRADES) + ('H',):                               # V1.5.88 H＝舊 YouTube 帳號收進來的
            cq = self._jh_S().get('cq') or {}; cu = re.match(r'@(\S+)', str(self._jh_S().get('cur') or '')); cu = cu.group(1) if cu else ''
            rows = [{'u': u, 'name': self.streamer_names.get(u, u), 'g': g, 'live': u in live, 'md': MD_.get(str(u).lower()), 'q': int(cq.get(u) or 0), 'run': u == cu, 'dz': dz.get(u, 0), 'nn': nn.get(u, 0), **per.get(u, {'new': 0, 'n': 0, 'last': 0, 'nb': 0})} for u, gg in G.items() if gg == g and u not in PZ_]
            rows.sort(key=lambda r: (-(r['new'] > 0), -r['last'], r['name']))
            groups.append({'g': g, 'rows': rows})
        if PZ_:
            rows = [{'u': u, 'name': self.streamer_names.get(u, u), 'g': 'Z', 'rg': G.get(u, ''), 'live': False, 'md': MD_.get(str(u).lower()), 'q': 0, 'run': False, 'dz': dz.get(u, 0), 'nn': nn.get(u, 0), **per.get(u, {'new': 0, 'n': 0, 'last': 0, 'nb': 0})} for u in PZ_ if u in G]
            rows.sort(key=lambda r: (-(r['new'] > 0), -r['last'], r['name']))
            if rows: groups.append({'g': 'Z', 'rows': rows})
        try:                                                                    # V1.5.03 📦 Others：主播刪了、YouTube 還在的（AI 看過才會有片段）
            ou_ = {}
            for k_, v_ in self._others().items():
                if v_.get('u') and v_.get('u') not in G: ou_.setdefault(v_['u'], v_.get('name') or v_['u'])
            if ou_:
                rows = [{'u': u, 'name': nm, 'g': 'O', 'live': False, 'q': 0, 'run': False, 'dz': 0, 'nn': 0, **per.get(u, {'new': 0, 'n': 0, 'last': 0, 'nb': 0})} for u, nm in ou_.items()]
                rows.sort(key=lambda r: (-(r['new'] > 0), -r['last'], r['name'])); groups.append({'g': 'O', 'rows': rows})
        except Exception: pass
        S = self._jh_S(); done = self._jh_load('done', {})
        return {'ok': True, 'aiw': self._jh_aiw(), 'noai': sorted(self._noai()), 'notalk': sorted(self._notalk()), 'sing': sorted(self._sg2_users()), 'sg2': _side_module('singlab').auto_status(self), 'oth': self._others_sum(), 'favn': sum(1 for x in I.values() if x.get('fav') and not x.get('hid')), 'groups': groups, 'new': sum(r['new'] for gr in groups for r in gr['rows']), 'busy': bool(S['busy']), 'cur': S.get('cur') or '', 'msg': S.get('msg') or '',
                'qn': int(S.get('qn') or 0), 'r24': sum(1 for v_ in list(done.values()) if isinstance(v_, dict) and float(v_.get('t') or 0) > time.time() - 86400), 'done': len(done), 'pz': str(S.get('pz') or ''), 'slow': bool(self.__dict__.get('_jh_slow')), 'cfg': {k: v for k, v in self._jh_cfg().items() if k != 'sens'}, 'log': list(reversed(S.get('log') or []))[:10],
                'allg': self._jh_allg(), 'gb': round(sum(int(x.get('sz') or 0) for x in I.values()) / 1e9, 2), 'free': self._jh_free_gb()}

    def _jh_user(self, u):
        u = str(u or ''); I = self._jh_load('items', {}); SN = self._jh_load('seen', {}); cfg = self._jh_cfg()
        L = [dict(x) for x in I.values() if x.get('u') == u and not x.get('hid')]
        sids = sorted({int(x['sid']) for x in L}, reverse=True); info = {}
        if sids:
            for sid, ls, sa, ea in self._web_db(f"SELECT id, live_start_epoch, started_at, ended_at FROM sessions WHERE id IN ({','.join('?' * len(sids))})", tuple(sids)) or []:
                try: t0 = float(ls) if ls else datetime.fromisoformat(str(sa)).timestamp()
                except Exception: t0 = 0
                info[int(sid)] = t0
        out = []
        for sid in sids:
            its = sorted([x for x in L if int(x['sid']) == sid], key=lambda x: float(x.get('t') or 0))
            for x in its:
                x['seen'] = x['id'] in SN or bool(x.get('parts') and all(i_ in SN for i_ in x['parts'])); x.pop('f', None)   # V1.2.89 合集：裡面每段都看過＝看過
                if x.get('k') == 'gift' and x.get('gn'): x['gn'] = '、'.join(self._jh_gzh(g_) for g_ in str(x['gn']).split('、'))   # V1.3.03 顯示官方中文名
                if x.get('gn'):
                    try: x['gn'] = '、'.join((_gift_zh(g_) or g_) for g_ in str(x['gn']).split('、'))   # 官方中文禮物名
                    except Exception: pass
            if not info.get(sid):                                               # V1.5.03 📦 Others：場次紀錄刪了，用記下來的開播時間
                o_ = self._others().get(str(sid)) or {}
                try: info[sid] = float(o_['ls']) if o_.get('ls') else (datetime.fromisoformat(str(o_['sa'])).timestamp() if o_.get('sa') else 0)
                except Exception: pass
            out.append({'sid': sid, 't0': info.get(sid, 0), 'items': its})
        out.sort(key=lambda s: -(s['t0'] or 0))
        D = self._jh_load('done', {}); mine = {str(x) for x in sids}
        nu = [int(k) for k, v in D.items() if not v.get('u') and str(k).isdigit() and k not in mine][:900]   # V1.2.90 舊版（1.2.87 以前）記的沒有帳號 → 查資料庫是不是這位的
        if nu:
            try: mine |= {str(r_[0]) for r_ in (self._web_db(f"SELECT id FROM sessions WHERE username=? COLLATE NOCASE AND id IN ({','.join('?' * len(nu))})", (u, *nu)) or [])}
            except Exception: pass
        st_ = Counter(v.get('st') for k, v in D.items() if v.get('u') == u or (not v.get('u') and k in mine))   # V1.2.87 這位處理過幾場、幾場沒有（手機錄屏／影片）
        if not self._jh_sing_ai_on():                                           # V1.4.94 唱歌 AI 停用：主播頁跟大家一樣（唱歌片段檔案留著，只是不列）
            for s_ in out: s_['items'] = [x for x in s_.get('items') or [] if x.get('k') != 'sing' or x.get('sg2')]   # V1.5.32 新方法做的照列
        return {'ok': True, 'u': u, 'name': self.streamer_names.get(u, u), 'g': self._jh_grades().get(u, ''), 'sessions': out, 'sens': float((cfg.get('sens') or {}).get(u) or 1.0), 'sing': u in self._sg2_users(), 'sgai': True, 'sg2': _side_module('singlab').auto_user(self, u), 'sgq': _side_module('singlab').auto_status(self),
                'proc': {'done': st_.get('done', 0), 'none': st_.get('none', 0), 'err': st_.get('err', 0)}, 'q': int((self._jh_S().get('cq') or {}).get(u) or 0),
                'sgd': (lambda SD_: sorted([dict(v_.get('dg') or {}, sid=int(k_), n=int(v_.get('n') or 0)) for k_, v_ in SD_.items() if v_.get('u') == u and str(k_).isdigit()], key=lambda d_: -d_['sid'])[:6])(self._jh_load('sdone', {}))}   # V1.4.84 🎤 每場聽了多久、唱歌分數（找不到時看得出為什麼）

    def _jh_newlist(self):
        """V1.2.86 GET jh/new：全部還沒看過的（新的場次先、同一場照時間），首頁「▶ 看全部新的」."""
        I = self._jh_load('items', {}); SN = self._jh_load('seen', {}); G = self._jh_grades()
        L = [dict(x) for x in I.values() if not x.get('hid') and x.get('k') != 'combo' and (x.get('k') != 'sing' or x.get('sg2')) and x.get('id') not in SN and G.get(x.get('u'))]   # V1.2.89 合集不重複放
        L.sort(key=lambda x: (-int(x.get('sid') or 0), float(x.get('t') or 0)))
        for x in L[:500]:
            x.pop('f', None); x['seen'] = False; x['name'] = self.streamer_names.get(x.get('u'), x.get('u'))
            if x.get('k') == 'gift' and x.get('gn'): x['gn'] = '、'.join(self._jh_gzh(g_) for g_ in str(x['gn']).split('、'))
            if x.get('gn'):
                try: x['gn'] = '、'.join((_gift_zh(g_) or g_) for g_ in str(x['gn']).split('、'))
                except Exception: pass
        return {'ok': True, 'items': L[:500], 'n': len(L)}

    def _jh_path(self, id_):
        it = self._jh_load('items', {}).get(str(id_ or ''))
        if not it or not it.get('f'): return None                               # 只在 YouTube 上看的（沒有剪成檔案）：不用去硬碟找
        p = Path(str(it.get('f') or ''))
        if p.is_file(): return p
        try:                                                                    # V1.3.88 被影片庫整理搬走了：照整理紀錄找現在的位置
            q = self._jh_movemap().get(str(p).replace('/', '\\').lower())
            for _i in range(5):                                                 # 搬過不只一次的：一路找下去
                if not q or Path(q).is_file(): break
                q = self._jh_movemap().get(str(q).replace('/', '\\').lower())
            if q and Path(q).is_file(): return Path(q)
        except Exception: pass
        return None

    def _jh_thumb(self, id_):
        it = self._jh_load('items', {}).get(str(id_ or ''))
        if not it: return None
        d = self._jh_d() / 'th'; out = d / f"{it['id']}.jpg"
        if out.is_file(): return out                                             # V1.6.38 以前先問影片還在不在：影片傳完 YouTube 刪掉，做好的縮圖也跟著不給了（使用者 12/28 00:38：「以前都有縮圖，現在都沒縮圖」）
        p = self._jh_path(id_)
        if p is None: return self._jh_thumb_old(it)
        with self.__dict__.setdefault('_jh_thsem', threading.BoundedSemaphore(2)):
            if out.is_file(): return out
            ff = self._experiment_ffmpeg()
            if not ff: return None
            d.mkdir(parents=True, exist_ok=True)
            t = float(it['pk']) if it.get('pk') is not None else min(float(it.get('d') or 4) * (0.5 if it.get('k') == 'dance' else 0.35), 30.0); tmp = out.with_name(f'{out.stem}.{threading.get_ident()}.part.jpg')
            for ss in (f'{t:.2f}', '0'):
                try:
                    subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-ss', ss, '-i', str(p), '-an', '-sn', '-frames:v', '1', '-vf', 'scale=360:-2', '-q:v', '5', str(tmp)],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=40, **_no_window_kwargs(idle=True))
                except Exception: pass
                if tmp.is_file() and tmp.stat().st_size > 500: os.replace(str(tmp), str(out)); return out
        return None

    def _jh_thumb_old(self, it):
        """V1.6.38 影片已經刪了、也沒做過縮圖：用這一場留下來的截圖（刪影片之前截的那 60 張、預覽圖）裡，時間最近的那一張."""
        try:
            sid = int(it['sid']); t = float(it.get('t') or 0) + min(float(it.get('d') or 0) * .35, 30.0); L = []
            try: L = [(abs(f - off + a - t), p_) for ri, a, off, _d, ok, fs, ps, *_x in self._vg_sheet_meta(sid) if ok for f, p_ in zip(fs, ps) if p_]
            except Exception: L = []
            for _g, p_ in sorted(L, key=lambda x: x[0])[:2]:
                if os.path.isfile(p_): return Path(p_)
            s0, lse = self._web_db('SELECT started_at,live_start_epoch FROM sessions WHERE id=?', (sid,))[0]; e = (float(lse) if lse else datetime.fromisoformat(str(s0)).timestamp()) + t; S = self._snap_list(sid)
            return Path(min(S, key=lambda x: abs(x[0] - e))[2]) if S else None
        except Exception: return None

    def _jh_seen_set(self, ids, on):
        S = self._jh_S(); n = 0
        I = self._jh_load('items', {}); ids = [str(x) for x in (ids or [])][:5000]
        ids = ids + [str(p_) for i in ids for p_ in ((I.get(i) or {}).get('parts') or [])]   # V1.2.89 看了合集＝裡面那幾段也看過
        with S['lk']:
            SN = self._jh_load('seen', {})
            for i in ids:
                if on and i not in SN: SN[i] = round(time.time()); n += 1
                elif not on and i in SN: SN.pop(i, None); n += 1
        if n: self._jh_save('seen')
        return {'ok': True, 'n': n}

    def _jh_set(self, d):
        """POST jh/cfg：開關、S 的鑽石門檻、A 開頭的開關、往前看幾天、某位主播的靈敏度、現在跑一輪."""
        S = self._jh_S(); c = self._jh_cfg()
        with S['lk']:
            if 'on' in d: c['on'] = bool(d['on'])
            if 'a_on' in d: c['a_on'] = bool(d['a_on'])
            if 'ai' in d: c['ai'] = bool(d['ai'])                                # V1.4.35 🤖
            if 'ai_yt' in d: c['ai_yt'] = bool(d['ai_yt'])
            if d.get('ai_mode') in ('mark', 'hide'): c['ai_mode'] = d['ai_mode']
            if 'ai_thr' in d:
                try: c['ai_thr'] = round(max(0.05, min(0.95, float(d['ai_thr']))), 2)
                except Exception: pass
            for k, lo, hi in (('s_min', 1, 100000), ('days', 1, 30), ('min_len', 15, 600), ('min_free', 5, 2000), ('cpu_max', 30, 100)):
                if k in d:
                    try: c[k] = max(lo, min(hi, int(d[k])))
                    except Exception: pass
            if d.get('u') and 'sens' in d:
                try: c.setdefault('sens', {})[str(d['u'])] = round(max(0.3, min(3.0, float(d['sens']))), 2)
                except Exception: pass
        self._jh_save('cfg')
        if 'ai_mode' in d or 'ai_thr' in d: threading.Thread(target=lambda: self._jh_ai_apply(None, rescore=True), name='TikLiveAiApply', daemon=True).start()
        if d.get('now') and not S['busy']: S['t'] = 0; self._jh_tick()
        return {'ok': True, 'message': '已存' + ('，開始跑一輪' if d.get('now') else '')}

    def _jh_aiw(self):
        """V1.5.20 每位主播最近 14 天錄了幾小時（算 3060 AI 用量：全開＝100%）. 10 分鐘快取."""
        c = self.__dict__.get('_jh_aiw_c')
        if c and time.time() - c[0] < 600: return c[1]
        W = {}
        try:
            d0 = datetime.fromtimestamp(time.time() - 14 * 86400).strftime('%Y-%m-%d')
            for u, a, b in self._web_db("SELECT username, started_at, ended_at FROM sessions WHERE started_at >= ? AND ended_at IS NOT NULL", (d0,)) or []:
                try: h = max(0.0, (datetime.fromisoformat(str(b)) - datetime.fromisoformat(str(a))).total_seconds() / 3600)
                except Exception: h = 0.0
                W[str(u)] = round(W.get(str(u), 0) + min(h, 24), 2)
        except Exception: pass
        self.__dict__['_jh_aiw_c'] = (time.time(), W)
        return W

    def _jh_aiflags(self, u, dance, talk, sing):
        """V1.5.17 精彩長按主播：💃 跳舞（AI 看）／💬 有趣的話 各自勾. 主播清單的粉紅 AI 圈＝至少一個有勾."""
        u = str(u or '').lstrip('@').strip(); CF = self._jh_cfg(); nm = self.streamer_names.get(u, u)
        self._talkon()
        if dance is not None:
            L = [x for x in (CF.get('noai') or []) if x != u]
            if not dance: L.append(u)
            CF['noai'] = L
        if talk is not None:
            L = [x for x in (CF.get('talkon') or []) if x != u]
            if talk: L.append(u)
            CF['talkon'] = L
        if sing is not None:                                                    # V1.5.32 🎤 唱歌（預設關，自己勾才有）
            L = [x for x in (CF.get('sg2') or []) if x != u]
            if sing: L.append(u)
            CF['sg2'] = L; (self.__dict__.get('_slab') or {}).pop('acand', None)
        self._jh_save('cfg'); self._jh_S().pop('ai_ytc', None)
        d_, t_, s_ = u not in self._noai(), u in self._talkon(), u in self._sg2_users()
        try: self._wd_log(f'精彩設定 {nm}（@{u}）：💃 跳舞 {"開" if d_ else "關"}、💬 有趣的話 {"開" if t_ else "關"}、🎤 唱歌 {"開" if s_ else "關"}')
        except Exception: pass
        return {'ok': True, 'dance': d_, 'talk': t_, 'sing': s_, 'message': f'{nm}：💃 跳舞 {"開" if d_ else "關"}・💬 有趣的話 {"開" if t_ else "關"}・🎤 唱歌 {"開" if s_ else "關"}' + ('（AI 圈會消失）' if not (d_ or t_ or s_) else '')}

    def _wk_bk_now(self):
        """V1.5.11 這一刻還剩多少工作（排隊數）：YouTube、3060 AI、背景分析、精華."""
        o = {}
        try: o['yt'] = sum(1 for x in self._yt_q()['items'] if x.get('state') not in ('ready', 'proc', 'done', 'skip', 'fail'))
        except Exception: pass
        try: o['ai'] = int(self._hlp_ai_stat().get('qn') or 0)
        except Exception: pass
        try: o['jh'] = int(self._jh_S().get('qn') or 0)
        except Exception: pass
        return o

    def _wk_snap(self):
        """V1.5.11 30 分鐘記一筆排隊數（_DB_SSD/backlog.jsonl，留 30 天）：效能頁畫曲線、推算哪天清完."""
        try:
            if time.time() - float(self.__dict__.get('_wk_st') or 0) < 1800: return
            self.__dict__['_wk_st'] = time.time()
            r = self._wk_bk_now(); r['t'] = round(time.time())
            p = Path(PACKAGE_ROOT) / '_DB_SSD' / 'backlog.jsonl'
            with open(p, 'a', encoding='utf-8') as f: f.write(json.dumps(r) + '\n')
            if p.stat().st_size > 1 << 20:
                L = [l for l in p.read_text(encoding='utf-8').splitlines() if l.strip()][-1500:]; p.write_text('\n'.join(L) + '\n', encoding='utf-8')
        except Exception: pass

    def _wk_sum(self):
        """V1.5.11 使用者 12/19：效能頁最上面一段白話：最近 24 小時 1060、3060 各做了幾件；排隊曲線＋推算哪天清完（10 分鐘快取，背景算）."""
        c = self.__dict__.get('_wk_c')
        if c and time.time() - c[0] < 600: return c[1]
        now = time.time(); A = []; B = []
        try:
            frm = datetime.fromtimestamp(now - 86400).strftime('%Y-%m-%d')
            A.append(['🎥 錄了', sum(1 for x in self._web_sessions(n=5000, frm=frm) if float(x.get('ts') or 0) >= now - 86400 and int(x['id']) < 9000000), '場直播'])
        except Exception: pass
        try: A.append(['✨ 精華看完', sum(1 for x in (self._jh_load('done', {}) or {}).values() if isinstance(x, dict) and now - float(x.get('t') or 0) < 86400), '場'])
        except Exception: pass
        try:
            Q = self._yt_q()['items']
            A.append(['▶ 傳上 YouTube', sum(1 for x in Q if now - float(x.get('done_t') or 0) < 86400), '部'])
        except Exception: Q = []
        P = (self.__dict__.get('_hlp_pc') or (0, None))[1] or {}; K = ((P.get('sum') or {}).get('k24')) or {}
        NM = {'ai': '🤖 AI 看跳舞', 'aiurl': '🤖 AI 看 YouTube 舊場次', 'pre': '🗄 先看好、等上傳', 'stt': '🎙 轉字幕', 'jh': '✨ 幫忙找精華', 'emb': '🔍 建畫面索引', 'ffmpeg': '🎞 轉檔', 'save': '💾 存檔', 'err': '⚠ 失敗'}
        for k in ('ai', 'aiurl', 'pre', 'stt', 'jh', 'emb', 'ffmpeg', 'save', 'err'):
            if K.get(k): B.append([NM[k], int(K[k]), '件' if k in ('save', 'err') else '場'])
        # 排隊曲線：30 分鐘一筆的紀錄；以前的：背景分析／精華從每分鐘效能紀錄補、YouTube 從排隊時間和傳好時間倒推
        S = {'yt': {}, 'ai': {}, 'hl': {}, 'jh': {}}
        try:
            for r in self._res_rows(now - 8 * 86400, now)[::30]:
                J_ = r.get('jobs') or {}; h_ = int(r['t'] // 1800) * 1800
                if 'hl' in J_: S['hl'][h_] = int(J_['hl'].get('q') or 0)
                if 'jh' in J_: S['jh'][h_] = int(J_['jh'].get('q') or 0)
        except Exception: pass
        try:
            T_ = [(float(x.get('t') or 0), float(x.get('done_t') or x.get('ready_t') or 0)) for x in Q if x.get('state') != 'skip']
            for k in range(8 * 48, -1, -6):
                tt = int((now - k * 1800) // 1800) * 1800
                S['yt'][tt] = sum(1 for a, d in T_ if a and a <= tt and not (d and d <= tt))
        except Exception: pass
        try:
            p = Path(PACKAGE_ROOT) / '_DB_SSD' / 'backlog.jsonl'
            for l in (p.read_text(encoding='utf-8').splitlines() if p.exists() else []):
                try: r = json.loads(l)
                except Exception: continue
                h_ = int(float(r.get('t') or 0) // 1800) * 1800
                for k in S:
                    if k in r: S[k][h_] = int(r[k])
        except Exception: pass
        cur = self._wk_bk_now(); h_ = int(now // 1800) * 1800
        for k in S:
            if k in cur: S[k][h_] = int(cur[k])
        LB = {'yt': ('▶ YouTube 排隊', '部'), 'ai': ('🤖 3060 AI 排隊', '場'), 'hl': ('⚙ 背景分析排隊', '場'), 'jh': ('✨ 精華排隊', '場')}
        out = []
        for k, D in S.items():
            pts = sorted((t, v) for t, v in D.items() if t >= now - 8 * 86400)
            if not pts: continue
            fit = [(t, v) for t, v in pts if t >= now - 3 * 86400]                 # 用最近 3 天的速度推算
            eta = None; rate = 0.0
            if len(fit) >= 4 and fit[-1][0] - fit[0][0] >= 6 * 3600:
                n_ = len(fit); mx = sum(t for t, _ in fit) / n_; my = sum(v for _, v in fit) / n_
                den = sum((t - mx) ** 2 for t, _ in fit)
                if den > 0:
                    sl = sum((t - mx) * (v - my) for t, v in fit) / den; rate = sl * 86400
                    if sl < 0 and pts[-1][1] > 0: eta = round(now + pts[-1][1] / -sl)
            out.append({'k': k, 'lb': LB[k][0], 'u': LB[k][1], 'now': pts[-1][1], 'pts': [[round(t), v] for t, v in pts[-200:]], 'rate': round(rate, 1), 'eta': eta})
        out = [x for x in out if x['k'] != 'hl']                                # V1.5.98 舊的背景分析拿掉了
        MXL = []
        try:
            for f_ in sorted((Path(PACKAGE_ROOT) / '_DB_SSD').glob('sysfiles_*.json')):
                try: R_ = json.loads(f_.read_text(encoding='utf-8'))
                except Exception: continue
                mp_ = (R_.get('cats') or {}).get('mp4x') or [0, 0]
                MXL.append({'d': R_.get('d') or '影片庫', 't': R_.get('t') or 0, 'b': mp_[0], 'n': mp_[1], 'mx': R_.get('mx')})
        except Exception: pass
        o = {'ok': True, 't': round(now), 'm1060': A, 'm3060': B, 'p3060': bool(P), 'bk': out, 'mxl': MXL}
        self.__dict__['_wk_c'] = (time.time(), o)
        return o

    def _gsd_rec(self):
        """每分鐘一筆（從 _netlog_tick 呼叫）：讀記憶體裡的效能紀錄，算好、寫檔全在背景執行緒."""
        try: H = list(_PerfInfo.get().hist)[-30:]
        except Exception: H = []
        def run(H=H):
            try:
                g = [float(h.get('gpu')) for h in H if h.get('gpu') is not None]
                st = _stt_state(); L = st.get('lanes2') or {}
                try: cv = 1 if self._gpu_conv_now() else 0
                except Exception: cv = 0
                row = {'t': round(time.time()), 'g': round(sum(g) / len(g), 1) if g else None, 'gm': round(max(g), 1) if g else None,
                       'sb': 1 if L.get('bg') else 0, 'sf': 1 if L.get('fg') else 0, 'cv': cv,
                       'q': len(st.get('bq2') or []) + len(st.get('mq2') or []) + len(st.get('queue') or []),
                       'rec': len(getattr(self, 'video_recorders', {}) or {})}
                p = self._gsd_path(); p.parent.mkdir(parents=True, exist_ok=True)
                with open(p, 'a', encoding='utf-8') as fh: fh.write(json.dumps(row) + '\n')
                if p.stat().st_size > 4_000_000:                                   # 大約 40 天；超過就只留 45 天
                    lim = time.time() - 45 * 86400; keep = []
                    for ln in p.read_text(encoding='utf-8', errors='ignore').splitlines():
                        try:
                            if json.loads(ln).get('t', 0) >= lim: keep.append(ln)
                        except Exception: pass
                    t_ = p.with_suffix('.tmp'); t_.write_text('\n'.join(keep) + '\n', encoding='utf-8'); os.replace(t_, p)
            except Exception: pass
        _bg_do(run)

    def _gsd_info(self, days):
        """背景（GET gpusd，只讀）：每天 ①錄到幾小時（要轉字幕的量）②轉完幾場字幕 ③顯示卡閒／輕／忙的時間比例（這版開始才有）."""
        try: days = max(3, min(45, int(days or 14)))
        except Exception: days = 14
        now = time.time(); d0 = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=days - 1); t0 = d0.timestamp()
        D = {}
        def day(t):
            k = datetime.fromtimestamp(t).strftime('%Y-%m-%d')
            return D.setdefault(k, {'d': k, 'rec_h': 0.0, 'rec_n': 0, 'done_n': 0, 'done_h': 0.0, 'm': 0, 'gs': 0.0, 'gn': 0, 'idle': 0, 'light': 0, 'busy': 0, 'stt_m': 0, 'cv_m': 0, 'q0': None, 'q1': None})
        for i in range(days): day(t0 + i * 86400 + 3600)
        endm = {}
        try: S = self._web_sessions(n=100000, frm=(d0 - timedelta(days=30)).strftime('%Y-%m-%d'))
        except Exception: S = []
        for x in S:
            try:
                ts = float(x.get('ts') or 0); secs = float(x.get('secs') or 0)
                if not ts: continue
                en = ts + secs; endm[int(x['id'])] = (en, secs)
                if x.get('live') or en < t0: continue
                r = day(en); r['rec_h'] += secs / 3600; r['rec_n'] += 1
            except Exception: pass
        try:
            for f in os.scandir(_stt_subs_dir()):
                nm = f.name
                if not (nm.endswith('.json') and nm[:-5].isdigit()): continue
                mt = f.stat().st_mtime
                if mt < t0: continue
                r = day(mt); r['done_n'] += 1; r['done_h'] += (endm.get(int(nm[:-5])) or (0, 0))[1] / 3600
        except Exception: pass
        n_hist = 0
        try:
            p = self._gsd_path()
            if p.exists():
                for ln in p.read_text(encoding='utf-8', errors='ignore').splitlines():
                    try: o = json.loads(ln)
                    except Exception: continue
                    t = o.get('t', 0)
                    if t < t0: continue
                    r = day(t); r['m'] += 1; n_hist += 1; g = o.get('g')
                    if g is not None:
                        r['gs'] += g; r['gn'] += 1
                        if g < 10: r['idle'] += 1
                        elif g < 35: r['light'] += 1
                        else: r['busy'] += 1
                    if o.get('sb') or o.get('sf'): r['stt_m'] += 1
                    if o.get('cv'): r['cv_m'] += 1
                    q = o.get('q')
                    if q is not None:
                        if r['q0'] is None: r['q0'] = q
                        r['q1'] = q
        except Exception: pass
        rows = [D[k] for k in sorted(D)][-days:]
        for r in rows:
            r['rec_h'] = round(r['rec_h'], 1); r['done_h'] = round(r['done_h'], 1); r['g'] = round(r['gs'] / r['gn'], 1) if r['gn'] else None
            for k in ('gs', 'gn'): r.pop(k, None)
        full = [r for r in rows if r['d'] != datetime.now().strftime('%Y-%m-%d')]
        avg_rec = sum(r['rec_h'] for r in full) / len(full) if full else 0
        avg_done = sum(r['done_n'] for r in full) / len(full) if full else 0
        avg_recn = sum(r['rec_n'] for r in full) / len(full) if full else 0
        try: si = self._stt_info()
        except Exception: si = {}
        use_gpu = bool(si.get('use_gpu')); sp = self._stt_speed(); ratio = float(sp.get('gpu' if use_gpu else 'cpu') or (0.06 if use_gpu else 0.8))
        need_h = avg_rec * ratio; load = need_h / 24 * 100
        Q = self._stt_queued(); oldest = None
        for j in Q:
            e = endm.get(int(j.get('sid') or 0))
            if e and (oldest is None or e[0] < oldest): oldest = e[0]
        q_age = round((now - oldest) / 86400, 1) if oldest else None
        qs = [(r['q0'], r['q1']) for r in rows if r['q0'] is not None]
        grow = (qs[-1][1] - qs[0][0]) if len(qs) >= 2 else None
        tg = sum(r['m'] for r in rows); ti = sum(r['idle'] for r in rows); tl = sum(r['light'] for r in rows); tb = sum(r['busy'] for r in rows)
        if (q_age is not None and q_age > 2) or (grow is not None and grow >= 8): v, lv = '堆積中：每天要轉的比做得完的多', 'bad'
        elif load >= 60: v, lv = '快滿了：顯示卡大部分時間都在轉字幕', 'warn'
        else: v, lv = '跟得上：顯示卡還有很多空閒', 'ok'
        return {'ok': True, 't': now, 'days': days, 'rows': rows, 'gpu': si.get('gpu') or '', 'use_gpu': use_gpu, 'ratio': round(ratio, 4), 'learned': int(sp.get('n_gpu' if use_gpu else 'n_cpu') or 0),
                'avg_rec_h': round(avg_rec, 1), 'avg_rec_n': round(avg_recn, 1), 'avg_done_n': round(avg_done, 1), 'need_h': round(need_h, 2), 'load': round(load, 1),
                'q': len(Q), 'q_age': q_age, 'grow': grow, 'hist_min': n_hist, 'idle_pct': round(ti / tg * 100) if tg else None,
                'light_pct': round(tl / tg * 100) if tg else None, 'busy_pct': round(tb / tg * 100) if tg else None, 'v': v, 'lv': lv,
                'plan': self._stt_plan(), 'th': _Thermal.get().info()}

    def _jh_sing_cands(self, U, SD):
        """V1.4.86 唱歌主播各自最近 10 場（已下播 10 分鐘、還沒找過唱歌的），新的先."""
        out = []
        for u in U:
            try: rows = self._web_db('SELECT id, live_start_epoch, started_at, ended_at, status FROM sessions WHERE username=? COLLATE NOCASE AND ended_at IS NOT NULL ORDER BY id DESC LIMIT 10', (u,)) or []
            except Exception: rows = []
            for sid, ls, sa, ea, st in rows:
                if str(sid) in SD or str(st or '').upper() in ('RUNNING', 'LIVE'): continue
                try: t0 = float(ls) if ls else datetime.fromisoformat(str(sa)).timestamp(); te = datetime.fromisoformat(str(ea)).timestamp()
                except Exception: continue
                if time.time() - te < 600: continue
                out.append((int(sid), u, self._jh_grades().get(u, ''), t0, te))
        out.sort(key=lambda x: -x[4]); return out[:30]

    def _jh_focus(self):
        """V1.4.91 🎯 使用者 12/15 深夜：「只用 #8763 這一場跑，其他所有 AI 判斷通通暫停，做到一半的也取消」→ 專注的場次（0＝沒有）."""
        try: return int(self._jh_cfg().get('focus') or 0) if self._jh_sing_ai_on() else 0
        except Exception: return 0

    def _jh_focus_set(self, sid):
        """開／關專注模式（sid＝0 關）. 開的時候：3060 上別場的 AI／看動作工作取消、這場沒字幕就馬上轉（全速）、唱歌重找."""
        sid = int(sid or 0); CF = self._jh_cfg(); CF['focus'] = sid; self._jh_save('cfg'); self.__dict__.pop('_jh_shc', None)
        if not sid: self._jh_log('🎯 結束專注模式：其他 AI 判斷恢復'); return {'ok': True, 'message': '結束專注，其他場次恢復'}
        def run():
            n = 0
            try:
                I = self._hlp_ping(fresh=True) or {}
                for j in I.get('jobs') or []:
                    m_ = re.search(r'#(\d+)', str(j.get('label') or ''))
                    if j.get('k') in ('ai', 'aiurl', 'jh', 'emb') and j.get('st') in ('wait', 'run') and not ((m_ and int(m_.group(1)) == sid) or _side_module('oldrun').tag(sid) + ' ' in str(j.get('label') or '')):
                        try: self._hlp_http('helper/cancel', data={'id': j.get('jid')}, timeout=15); n += 1
                        except Exception: pass
            except Exception: pass
            try:
                if not (self._stt_sub(sid).get('segs') or []): self._stt_add([sid], manual=True); self._jh_log(f'🎯 #{sid} 還沒有字幕 → 全速轉字幕（唱歌查歌名要用）')
            except Exception as ex: self._jh_log(f'🎯 #{sid} 排轉字幕失敗：{ex}')
            try:
                with self._jh_S()['lk']: self._jh_load('sdone', {}).pop(str(sid), None)
                self._jh_save('sdone'); self._jh_S().setdefault('swt', {}).pop(sid, None)
            except Exception: pass
            self._jh_log(f'🎯 專注模式：只做 #{sid}，其他 AI 判斷暫停（取消 3060 上 {n} 個別場的工作）')
        threading.Thread(target=run, name='TikLiveFocus', daemon=True).start()
        return {'ok': True, 'message': f'🎯 只做 #{sid}，其他 AI 判斷暫停'}

    def _jh_ed_todo(self):
        """V1.4.98 使用者 12/16 02:00：「初剪」做出來的片段交給 AI 再剪一刀（只留真的在跳的）、放進精彩；原檔搬到影片庫那顆硬碟最外層的 delete（使用者自己看過再刪）.
        → 影片庫 ALL_EDIT 裡還沒做過的初剪片段（一節一節的，不含「全部合併」那支），新的先. 回 [dict(path, sid, u, t0, eid, i)]."""
        if _side_module('sched').off(self, 'ai_dance'): return []               # V1.5.67 🚦 「AI 看跳舞」按了先停
        c = self.__dict__.get('_jh_edc')
        if c and time.time() - c[0] < 600: return c[1]
        D = self._jh_load_any(self._jh_ed_p(), {}); out = []
        lib = (self.video_root() / self.EDIT_LIB).resolve()
        try: M = self._edit_scan(fresh=True) or {}
        except Exception: M = {}
        for sid, L in M.items():
            if not sid: continue
            for pr in L:
                for x in pr.get('files') or []:
                    if x.get('kind') == 'all': continue
                    for d in pr.get('dirs') or []:
                        f = Path(d) / str(x.get('f') or '')
                        try:
                            if not f.exists() or lib not in f.resolve().parents: continue   # 還在 SSD（沒搬到影片庫）的先不做
                        except Exception: continue
                        if str(f) in D: continue
                        out.append({'path': str(f), 'sid': int(sid), 'eid': pr.get('id'), 'i': int(x.get('i') or 0), 't': float(pr.get('t') or 0), 'dir': d}); break
        out.sort(key=lambda r: -r['t'])
        self.__dict__['_jh_edc'] = (time.time(), out); return out

    def _jh_ed_one(self, x):
        """一支初剪片段：傳 3060 整支看（每秒 4 張手腳）→ 找真的在跳的幾段 → 剪成新片段放進精彩（✂ 初剪再剪）→ 有剪出來才把原檔搬到 delete.
        回 True／False（這支不行，記下來不再試）／None（幫手出事）."""
        f = Path(x['path']); D = self._jh_load_any(self._jh_ed_p(), {}); S = self.__dict__.setdefault('_hlp_s', {})
        def mark(st, **kw):
            D2 = self._jh_load_any(self._jh_ed_p(), {}); D2[str(f)] = dict({'st': st, 't': round(time.time()), 'sid': x['sid']}, **kw)
            p_ = self._jh_ed_p(); tp = p_.with_suffix('.tmp'); tp.write_text(json.dumps(D2, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p_)
            self.__dict__.pop('_jh_edc', None)
        ff = self._experiment_ffmpeg()
        if not ff or not f.exists(): mark('miss'); return False
        try: meta = json.loads((Path(x['dir']) / 'project.json').read_text(encoding='utf-8'))
        except Exception: meta = {}
        sid = int(x['sid']); u = str(meta.get('u') or '')
        if not u:
            try: u = str((self._web_db('SELECT username FROM sessions WHERE id=?', (sid,)) or [['']])[0][0] or '')
            except Exception: u = ''
        sg = None; segs = meta.get('segs') or []
        if 1 <= x['i'] <= len(segs): sg = segs[x['i'] - 1]
        t_base = 0.0; t0 = time.time()                                          # 這支片段在這場的開播後第幾秒（找不到就 0）
        try:
            rw = self._web_db('SELECT live_start_epoch, started_at FROM sessions WHERE id=?', (sid,)) or []
            if rw: t0 = float(rw[0][0]) if rw[0][0] else datetime.fromisoformat(str(rw[0][1])).timestamp()
            if sg:
                V_ = _side_module('vecs'); t_base = V_.at(V_.rmap(self._hist_ranges(sid)).get(sg.get('n')) or [], float(sg.get('a') or 0)) or 0.0
        except Exception: pass
        size = f.stat().st_size; jid = os.urandom(8).hex(); off = 0
        S['ai_cur'] = f'#{sid} @{u} ✂ 初剪片段給 AI 再剪一刀（{size / 1e6:.0f} MB）'
        try:
            with self.__dict__.setdefault('_hlp_uplk', threading.Lock()), open(f, 'rb') as fh:
                while off < size:
                    b = fh.read(16 << 20); r = self._hlp_http(f'helper/up?id={jid}&off={off}&size={size}', raw=b, timeout=180)
                    if not r.get('ok'): raise RuntimeError(r.get('message') or '上傳失敗')
                    off = int(r['got']) if r.get('got') is not None else off + len(b); fh.seek(off); self._view_ease()
            r = self._hlp_http('helper/start', data={'id': jid, 'size': size, 'kind': 'ai', 'label': f'✂ #{sid} @{u} 初剪'[:80], 'who': self._jh_name(u) if hasattr(self, '_jh_name') else u, 'fn': f.name[:100], 'sid': str(sid), 'win': '0-36000'}, timeout=60)
            if not r.get('ok'): raise RuntimeError(r.get('message') or '幫手沒有開始')
            res = self._hlp_ai_wait(jid, limit=3600)
        except Exception as ex:
            self._jh_log(f'✂ #{sid} 初剪片段給 AI 沒成功：{ex}'); return None if ('幫手' in str(ex) or '連' in str(ex)) else False
        if res is None: return None
        if not res: mark('noai'); return False
        TL = self._jh_ai_tl(0, {'files': {f.name: dict(res, yt={'ra': 0})}})
        dur = float(res.get('dur') or 0) or 36000.0
        W = [(a, b) for a, b in (self._jh_ai_refine(TL, 0.0, dur) if TL else []) if b - a >= 8]
        if not W: mark('none'); self._jh_log(f'✂ #{sid} {f.name}：AI 沒看到明顯在跳的段落 → 原檔留著'); return True
        od = self._jh_outdir(u or 'x', sid, t0); n = 0
        for a, b in W:
            out = od / f"{datetime.fromtimestamp(t0 + t_base + a).strftime('%H%M%S')}_初剪再剪_{int(round(b - a))}秒.mp4"
            ok, st, out = self._jh_cut(ff, f, a, b, out)
            if not ok: continue
            it_ = {'k': 'dance', 'u': u, 'sid': sid, 't': round(t_base + st, 1), 'd': round(b - st, 1), 'f': str(out), 'sc': 1.0, 'key': f'e{int(t_base + a)}', 'src': 'edit'}
            try:
                ai_ = self._jh_ai_judge(0, st, b, TL)
                if ai_: it_['ai'] = ai_
            except Exception: pass
            self._jh_add(it_); n += 1
        if not n: mark('cutfail'); return False
        try:                                                                    # 原檔搬到影片庫那顆硬碟最外層 delete\（同一顆，搬很快；使用者看過再刪）
            dd = Path(Path(str(f)).anchor) / 'delete' / Path(x['dir']).name; dd.mkdir(parents=True, exist_ok=True)
            dst = dd / f.name
            if dst.exists(): dst = dd / f'{f.stem}_{int(time.time())}{f.suffix}'
            os.replace(str(f), str(dst)); mv = str(dst)
        except Exception as ex: mv = ''; self._jh_log(f'✂ #{sid} 原檔搬到 delete 失敗：{ex}')
        mark('done', n=n, mv=mv); self.__dict__.get('_edit_sc', {}).update(t=0)
        self._jh_log(f'✂ #{sid} {f.name}：AI 再剪出 {n} 段放進精彩' + (f'；原檔搬到 {mv}' if mv else ''))
        return True

    def _jh_sing_force(self, sid):
        """V1.4.86 🧪 單場強制重跑（ComfyRemote 那邊的診斷建議）：不管天數、評級、做過沒有，一步一步寫證據：
        ① 有沒有進候選、sdone 記什麼 ② AI 結果有沒有聽唱歌（sg 幾筆、時間範圍）③ 錄影檔名跟 AI 結果檔名對不對得上
        ④ 每 5 秒分數 CSV ⑤ 抽第 5 分鐘起 60 秒 16kHz 聲音（自己聽）；最後直接重找一次. 背景跑."""
        sid = int(sid); D = self.__dict__.setdefault('_sing_fx', {})
        if (D.get(sid) or {}).get('run'): return {'ok': False, 'message': '這場已經在跑了'}
        R = D[sid] = {'run': 1, 't': round(time.time()), 'av': APP_VERSION, 'steps': []}
        def say(ok, txt): R['steps'].append([ok, txt])
        def run():
            try:
                rw = self._web_db('SELECT username, live_start_epoch, started_at, ended_at FROM sessions WHERE id=?', (sid,)) or []
                if not rw: say(0, '資料庫找不到這場'); return
                u, ls, sa, ea = rw[0]; u = str(u)
                t0 = float(ls) if ls else datetime.fromisoformat(str(sa)).timestamp()
                CF = self._jh_cfg(); SGU = self._jh_sgu()
                inc = any(c_[0] == sid for c_ in self._jh_cands('sdone')); inn = any(c_[0] == sid for c_ in self._jh_sing_cands({u}, {}))
                say(1 if u in SGU else 0, f"① @{u}：{'有' if u in SGU else '沒有'}勾唱歌 · 評級 {self._jh_grades().get(u, '（沒評級）') or '（沒評級）'} · 舊的候選（3 天＋評級）{'有' if inc else '沒有 ← 以前就是卡在這'} · 新的候選（最近 10 場）{'有' if inn else '沒有'}")
                SD = self._jh_load('sdone', {}); sv = SD.get(str(sid))
                say(1, '① sdone 之前記的：' + (json.dumps(sv, ensure_ascii=False) if sv else '沒有（還沒找過）'))
                A = self._jh_ai_load(sid)
                hs_ = bool(A and A.get('files') and any((F.get('sg') or {}).get('p') for F in A['files'].values()))
                if not hs_:
                    fs0 = [Path(str(p_)) for p_ in (self._vb_index().get(sid) or []) if str(p_).lower().endswith('.mp4')]
                    if not (fs0 and all(f.exists() for f in fs0)): say(0, '② 沒有聽唱歌的 AI 結果，這台也沒有 MP4 → 沒辦法馬上聽'); return
                    if not self._hlp_base(): say(0, '② 沒有設定 3060 幫手'); return
                    if u not in SGU: self._jh_sing_set(u, True)
                    say(1, f'② 沒有聽唱歌的 AI 結果 → 現在直接把 {len(fs0)} 支 MP4 傳給 3060 聽（不排隊；一支大概 5～15 分鐘）')
                    R['ai_run'] = 1; t_ = time.time()
                    try:
                        self._jh_ai_p(sid).unlink()
                    except Exception: pass
                    ok_ = self._hlp_remote_ai(fs0, sid, u); R['ai_run'] = 0
                    say(1 if ok_ else 0, f"② 3060 聽完：{'成功' if ok_ else ('3060 出事（睡著／斷線）' if ok_ is None else '沒成功')}（花 {(time.time() - t_) / 60:.1f} 分）")
                    A = self._jh_ai_load(sid)
                    if not A: return
                for nm, F in A['files'].items():
                    p_ = (F.get('sg') or {}).get('p') or []
                    say(1 if p_ else 0, f"② AI 結果 {nm}：AI 元件 V{F.get('ver', '?')} · 程式 V{F.get('av') or '?'} · 聽唱歌 {len(p_)} 筆" + (f"（檔內 {p_[0][0]:.0f}～{p_[-1][0]:.0f} 秒）" if p_ else ' ← 沒有聽唱歌') + (f" · 錯誤：{F.get('sg_err')}" if F.get('sg_err') else '') + (f" · 嘴型錯誤：{F.get('mo_err')}" if F.get('mo_err') else ''))
                try: rng = self._hist_ranges(sid) or []
                except Exception as ex: rng = []; say(0, f'③ 讀錄影時間軸失敗：{ex}')
                RN = [str(x[2]) for x in rng]
                say(1 if RN else 0, '③ 錄影檔（時間軸）：' + ('、'.join(RN) or '沒有'))
                for nm, F in A['files'].items():
                    if F.get('yt'): say(1, f'③ {nm} 是 YouTube 的，用 YouTube 時間'); continue
                    say(1 if nm in RN else 0, f"③ {nm} {'對得上' if nm in RN else '對不上 ← 這支的唱歌分數會整段丟掉'}")
                P = self._jh_sing_ai(sid) or []
                say(1 if P else 0, f'④ 換成開播後時間的唱歌分數：{len(P)} 筆（每 5 秒一筆 ≈ {len(P) * 5 // 60} 分鐘）')
                segs = self._jh_sing_segs(P) if P else []
                if P:
                    raw = self._jh_sing_raw(P)
                    cp = self._jh_sing_diag_p(sid, 'csv'); cp.parent.mkdir(parents=True, exist_ok=True)
                    with open(cp, 'w', encoding='utf-8-sig') as f:
                        f.write('開播後秒數,開播後時間,唱歌,講話,音樂,算唱歌\n')
                        for (t, s_, sp, mu), on in zip(P, raw): f.write(f'{t:.0f},{int(t // 3600)}:{int(t % 3600 // 60):02d}:{int(t % 60):02d},{s_:.3f},{sp:.3f},{mu:.3f},{on}\n')
                    R['csv'] = 1
                    mx = max(p_[1] for p_ in P); mm = max(p_[3] for p_ in P)
                    say(1, f'④ 唱歌分數最高 {mx:.2f} · 音樂最高 {mm:.2f} · 算唱歌的窗 {sum(raw)}／{len(raw)} · 切出 {len(segs)} 段（CSV 可下載對照）')
                try:                                                            # ⑤ 抽聲音自己聽
                    ff = self._experiment_ffmpeg(); fs = [Path(str(p_)) for p_ in (self._vb_index().get(sid) or []) if str(p_).lower().endswith('.mp4')]
                    fs = [f for f in fs if f.exists()]
                    if ff and fs:
                        wp = self._jh_sing_diag_p(sid, 'wav'); wp.parent.mkdir(parents=True, exist_ok=True)
                        ss = 300 if not rng else max(0.0, 300 - float(rng[0][0]) + float(rng[0][3]))
                        r_ = subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-y', '-ss', f'{ss:.0f}', '-i', str(fs[0]), '-t', '60', '-vn', '-ac', '1', '-ar', '16000', str(wp)], capture_output=True, timeout=120, **_no_window_kwargs())
                        R['wav'] = 1 if wp.exists() and wp.stat().st_size > 1000 else 0
                        say(R['wav'], f"⑤ 抽 {fs[0].name} 第 {ss / 60:.0f} 分起 60 秒聲音（16kHz，跟 AI 聽的一樣）" + ('：可以按下面播放' if R['wav'] else f"：沒抽成 {(r_.stderr or b'')[-150:].decode('utf-8', 'replace')}"))
                    else: say(0, '⑤ 這台沒有這場的 MP4（只剩 YouTube），沒辦法抽聲音')
                except Exception as ex: say(0, f'⑤ 抽聲音失敗：{ex}')
                if P:                                                           # 最後：直接重找一次（不管做過沒有）
                    try: sub = self._stt_sub(sid).get('segs') or []
                    except Exception: sub = []
                    t1 = time.time(); st, n = self._jh_do_sing(sid, u, t0, sub, P)
                    if st == 'wait':                                            # V1.4.89 剪到一半被叫停（電腦忙／空間不夠）→ 不記成做完，下一輪接著剪
                        try: why_ = self._jh_why_not() or '硬碟空間不夠'
                        except Exception: why_ = '?'
                        say(0, f'⑥ 剪了 {n} 首先停：{why_}（不記成做完，等一下自己接著剪）')
                        if sub:
                            say(1, f'⑦ 先幫剪好的查歌名（字幕 {len(sub)} 句）'); nq_, ng_ = self._jh_sing_rename(sid, sub); say(1 if ng_ else 0, f'⑦ 查了 {nq_} 首，查到 {ng_} 首')
                        else: say(0, '⑦ 這場還沒有字幕 → 沒辦法查歌名（已排全速轉字幕）')
                        return
                    with self._jh_S()['lk']:
                        SD = self._jh_load('sdone', {}); SD[str(sid)] = {'st': st, 'n': n, 't': round(time.time()), 'u': u, 'av': APP_VERSION, 'sec': round(time.time() - t1, 1), 'force': 1}
                        dg_ = (self.__dict__.get('_sing_dg') or {}).pop(sid, None)
                        if dg_: SD[str(sid)]['dg'] = dg_
                    self._jh_save('sdone')
                    if sub: nq_, ng_ = self._jh_sing_rename(sid, sub); say(1 if ng_ else 0, f'⑦ 查歌名：字幕 {len(sub)} 句，查了 {nq_} 首、查到 {ng_} 首')
                    else: say(0, '⑦ 這場還沒有字幕 → 沒辦法查歌名')
                    say(1 if n else 0, f'⑥ 重找完：{n} 首（花 {time.time() - t1:.0f} 秒）' + ('' if n else ' ← 切出的段落有，卻 0 首 → 看「唱歌失敗」紀錄' if segs else ''))
            except Exception as ex: say(0, f'出錯：{ex}')
            finally: R['run'] = 0; R['end'] = round(time.time()); self._jh_log(f"🧪 #{sid} 唱歌單場強制重跑：" + ' ｜ '.join(x[1] for x in R['steps'])[:900])
        threading.Thread(target=run, name='TikLiveSingFx', daemon=True).start()
        return {'ok': True, 'message': f'#{sid} 開始強制重跑（一兩分鐘），結果寫在這場的方框裡'}

    def _jh_sing_dbg(self, u):
        """V1.4.85 使用者 12/15（測試用的暫時畫面）：唱歌主播最近 6 場，每場一格：重看要求時間、影片／字幕、看動作、AI 聽歌（哪一版、什麼時候、多久）、找唱歌（哪一版、幾首、分數）、現在排在哪."""
        u = str(u or '').strip().lstrip('@'); CF = self._jh_cfg(); out = []
        try: rows = self._web_db('SELECT id, live_start_epoch, started_at, ended_at FROM sessions WHERE username=? COLLATE NOCASE AND ended_at IS NOT NULL ORDER BY id DESC LIMIT 6', (u,)) or []
        except Exception: rows = []
        D = self._jh_load('done', {}); SD = self._jh_load('sdone', {}); I = self._jh_load('items', {})
        try: VB = self._vb_index() or {}
        except Exception: VB = {}
        try: YL = self._yt_linkmap() or {}
        except Exception: YL = {}
        S = self.__dict__.get('_hlp_s') or {}; now_ = (S.get('ai_now') or {}) if self.__dict__.get('_hlp_al_run') else {}
        qs = [int(x.get('sid') or 0) for x in (S.get('ai_q') or [])]
        try: HS = self._jh_sing_hold()
        except Exception: HS = set()
        try: JC = {int(c_[0]) for c_ in self._jh_cands()}
        except Exception: JC = set()
        SW = self._jh_S().get('swt') or {}
        for sid, ls, sa, ea in rows:
            sid = int(sid); r = {'sid': sid}
            try:
                t0 = float(ls) if ls else datetime.fromisoformat(str(sa)).timestamp(); te = datetime.fromisoformat(str(ea)).timestamp()
                r.update(t0=round(t0), te=round(te), dur=round(te - t0))
            except Exception: pass
            fs = [Path(str(p_)) for p_ in (VB.get(sid) or []) if str(p_).lower().endswith('.mp4')]
            r['mp4'] = sum(1 for f in fs if f.exists()); r['mp4n'] = len(fs)
            try: r['gb'] = round(sum(f.stat().st_size for f in fs if f.exists()) / 1e9, 2)
            except Exception: pass
            r['yt'] = bool(YL.get(sid))
            try: r['sub'] = len(self._stt_sub(sid).get('segs') or [])
            except Exception: r['sub'] = 0
            dv = D.get(str(sid)) or {}; r['jh'] = {'st': dv.get('st') or ('做完' if dv else ''), 't': dv.get('t'), 'feat': self._jh_feat_ready(sid), 'q': sid in JC}
            A = self._jh_ai_load(sid)
            if A:
                F = []
                for nm, R in (A.get('files') or {}).items():
                    sg = (R.get('sg') or {}).get('p') or []
                    F.append({'nm': str(nm)[-40:], 'ver': R.get('ver') or R.get('v') or '', 'sg': len(sg), 'sgmin': len(sg) * 5 // 60, 'mo': len(R.get('mo') or []), 'dur': R.get('dur'), 'yt': bool(R.get('yt')), 'sec': R.get('sec'), 'at': R.get('at'), 'av': R.get('av') or ''})
                r['ai'] = {'t': A.get('t'), 'files': F}
            else: r['ai'] = None
            sv = SD.get(str(sid))
            r['sing'] = dict(sv) if sv else None
            r['songs'] = [{'song': x.get('song') or '', 'art': x.get('art') or '', 't': x.get('t'), 'd': x.get('d'), 'unk': bool(x.get('unk')), 'bg': bool(x.get('bg')), 'nd': x.get('nd'), 'ed': bool(x.get('ed'))} for x in I.values() if x.get('k') == 'sing' and int(x.get('sid') or 0) == sid and not x.get('del') and not x.get('hid')][:60]
            st = []
            if now_.get('sid') == sid: st.append('▶ 3060 正在聽：' + str(S.get('ai_cur') or ''))
            elif sid in qs: st.append(f'⏳ AI 排隊第 {qs.index(sid) + 2} 個')
            if sid in HS: st.append('🎤 試驗中（優先）')
            if r['jh']['q'] and not dv: st.append('⏳ 還在等看動作')
            if not A and not sv: st.append('⏳ 等 3060 AI 聽')
            if A and not sv:
                w_ = float(SW.get(sid) or 0)
                st.append('⏳ AI 聽完了，等找唱歌' + (f"（{datetime.fromtimestamp(w_).strftime('%H:%M')} 再看）" if w_ > time.time() else '（下一輪）'))
            if sv: st.append(f"✔ 找完：{sv.get('n', 0)} 首")
            r['now'] = '；'.join(st)
            fx = (self.__dict__.get('_sing_fx') or {}).get(sid)
            if fx: r['fx'] = {'run': fx.get('run'), 't': fx.get('t'), 'end': fx.get('end'), 'steps': list(fx.get('steps') or []), 'csv': fx.get('csv'), 'wav': fx.get('wav')}
            out.append(r)
        return {'ok': True, 'u': u, 'focus': self._jh_focus(), 'smsg': str(self._jh_S().get('sing_msg') or ''), 'redo_t': (CF.get('redo_t') or {}).get(u), 'av': APP_VERSION, 'aiv': ((self._hlp_ping() or {}).get('ai') or {}).get('ver') if self._hlp_base() else '', 'sess': out}

    def _jh_sing_hold(self):
        """V1.4.83 使用者 12/15：「我要先確認唱歌能不能用，其他先跑了之後又要重跑」→ 唱歌主播最近 3 場還沒做完（看動作或 AI 聽歌）時，
        3060 只做這幾場、別的先停（錄影照常）. 回還沒做完的 sid set（空＝沒有擋）. 1 分鐘快取."""
        fo = self._jh_focus()
        if fo: return {fo}                                                      # V1.4.91 🎯 專注模式：只做這一場
        c = self.__dict__.get('_jh_shc')
        if c and time.time() - c[0] < 60: return c[1]
        H = set()
        try:
            SGU = list(self._jh_sgu())
            if SGU:
                H = {int(r[2]) for r in self._hlp_ai_sing_cands()}              # V1.4.87 唱歌主播最近 6 場還沒聽唱歌的（不用先看完動作）
            CF = self._jh_cfg()                                                 # 最多擋 4 小時（萬一那幾場一直做不成，不能讓整條線永遠停著）
            if H:
                t0 = float(CF.get('sing_hold_t') or 0)
                if not t0: CF['sing_hold_t'] = time.time(); self._jh_save('cfg')
                elif time.time() - t0 > 4 * 3600: H = set()
            elif CF.get('sing_hold_t'): CF['sing_hold_t'] = 0; self._jh_save('cfg')
        except Exception: H = set()
        self.__dict__['_jh_shc'] = (time.time(), H); return H
