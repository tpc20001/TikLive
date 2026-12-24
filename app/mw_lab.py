"""V1.5.36 主程式瘦身：實驗室、下載工具。
從 app.py 的 MainWindow 原封不動搬出來，第一次用到才載入（app.py 的 _lz）；全域變數用的是 app.py 的。
改這裡的函式內容可以直接改；要加參數，app.py 那一行也要一起改（預設值寫在 app.py）。
"""
from __future__ import annotations


class MainWindow:
    def _fxh_scan(self):
        """背景執行緒：重新列一次（一次只跑一個）. 回傳筆數."""
        import hashlib
        S = self._fxh_S(); t0 = time.time(); items = []; n_read = 0
        hid = lambda k, p: k[0] + hashlib.md5(f'{k}|{p}'.encode('utf-8', 'replace')).hexdigest()[:14]
        def add(k, p, sz, t, **kw): items.append(dict(kw, k=k, id=hid(k, p), p=str(p), f=Path(p).name, sz=int(sz or 0), t=float(t or 0)))
        dcp = Path(PACKAGE_ROOT) / '_DB_SSD' / 'fxh_dirs.json'
        if S['dc'] is None:
            try: S['dc'] = dict(json.loads(dcp.read_text(encoding='utf-8')))
            except Exception: S['dc'] = {}
        DC = S['dc']; live = set(); dirty = False; TP = {}; tp0 = time.time()
        rck = 0                                                                 # V1.2.78 保險重讀：一次最多 20 個（LOG 12/01：一天一次 305 個一起重讀，花 15 秒）
        # 🎁 禮物片段：一場一個資料夾
        ssd = self._clip_ssd_root()
        for root, rx, gi in ((ssd, r'^session_(\d+)_', 1), (self._clip_lib_root(), r'_#(\d+)$', 1)):
            try: ents = list(os.scandir(str(root)))
            except Exception: continue
            for e in ents:
                try:
                    m = re.search(rx, e.name)
                    if not m or not e.is_dir() or self._badp_is(Path(e.path)): continue
                    sid = int(m.group(gi)); mt = e.stat().st_mtime_ns; live.add(e.path); c = DC.get(e.path)
                    stale_ = bool(c) and c[0] == mt and t0 - mt / 1e9 < 14 * 86400 and t0 - (c[2] if len(c) > 2 else 0) > 86400 and rck < 20
                    if not c or c[0] != mt or stale_:                                # 資料夾有變才重讀；最近 14 天動過的每天再確認一次（保險，一次最多 20 個）
                        rck += 1 if (c and c[0] == mt) else 0
                        c = DC[e.path] = [mt, self._fxh_clipdir(Path(e.path)), round(t0)]; dirty = True; n_read += 1
                        if n_read % 25 == 0: time.sleep(0.05)                       # 第一次要讀很多資料夾：慢慢讀，不讓硬碟一路忙
                    lm = re.search(r'_(\d{8})_(\d{6})_#\d+$', e.name)               # 影片庫的資料夾名字有開播時間
                    try: ls = time.mktime(time.strptime(lm.group(1) + lm.group(2), '%Y%m%d%H%M%S')) if lm else 0
                    except Exception: ls = 0
                    for r in c[1]:
                        add('mark' if r.get('mk') else 'clip', Path(e.path) / r['f'], r['sz'], r.get('made') or r.get('mt'), sid=sid, u=r.get('u') or '', g=r.get('top'), n=r.get('n') or 0, d=r.get('d'), star=bool(r.get('star')),
                            gp=r.get('gp'), t0=r.get('t0'), ls=ls, **({'ti': '標記的這一刻'} if r.get('mk') else {}))
                except Exception: continue
        for k in [k for k in DC if k not in live]: DC.pop(k, None); dirty = True
        if dirty:
            try: dcp.parent.mkdir(parents=True, exist_ok=True); tp = dcp.with_suffix('.tmp'); tp.write_text(json.dumps(DC, ensure_ascii=False), encoding='utf-8'); os.replace(str(tp), str(dcp))
            except Exception: pass
        TP['禮物片段'] = time.time() - tp0; tp0 = time.time()                    # V1.2.78 每一段花多久（LOG 診斷看哪裡慢）
        # ✂ 剪輯成品
        try:
            for sid, L in (self._edit_scan() or {}).items():
                for pr in L:
                    for x in pr.get('files') or []:
                        fn = str(x.get('f') or ''); p = next((Path(d) / fn for d in pr.get('dirs') or [] if (Path(d) / fn).is_file()), None)
                        if p is None: continue
                        lab = '合併成一部' if x.get('kind') == 'all' else (f"第 {int(x.get('i') or 0)} 節" if x.get('i') else '')
                        try: d_ = float(x['dur']) if x.get('dur') else (round(float(x['b']) - float(x['a']), 1) if x.get('b') is not None and x.get('a') is not None else None)
                        except Exception: d_ = None
                        add('edit', p, x.get('sz'), pr.get('t') or 0, sid=int(sid), ti=' · '.join(y for y in (str(pr.get('name') or ''), lab) if y), d=d_)
        except Exception: pass
        TP['剪輯成品'] = time.time() - tp0; tp0 = time.time()
        # ✂ 批量剪輯
        try:
            for pr in self._split_projects():
                for x in pr.get('items') or []:
                    p = Path(str(x.get('dir') or '')) / str(x.get('f') or '')
                    top = x.get('top') or []
                    add('split', p, x.get('sz'), pr.get('t') or 0, sid=int(x.get('sid') or 0), u=str(x.get('u') or ''), ti=str(pr.get('name') or ''), d=x.get('dur'), n=int(x.get('n') or 0), t0=x.get('t0'),
                        g=[str(top[0]), str(top[1]), int(top[2] or 1), int(top[3] or 0)] if len(top) >= 4 else None)
        except Exception: pass
        TP['批量剪輯'] = time.time() - tp0; tp0 = time.time()
        # 📲 手機特效禮物剪輯、🎛 禮物陣列（MP4／GIF）、🖼 GIF、🎬 精選影片、📤 分享片段：各一個資料夾，直接列
        def flat(k, d, exts, lim=400):
            try: L = [e for e in os.scandir(str(d)) if e.name.lower().endswith(exts) and '.part.' not in e.name]
            except Exception: return
            L.sort(key=lambda e: -e.stat().st_mtime)
            for e in L[:lim]:
                st = e.stat(); m = re.search(r'_#(\d+)_', e.name) or re.match(r'share_(\d+)_', e.name)
                add('gif' if e.name.lower().endswith('.gif') else k, e.path, st.st_size, st.st_mtime, sid=int(m.group(1)) if m else 0)
        try: flat('pfxg', Path(self.video_root()) / 'TikLive_手機特效' / '_禮物剪輯', ('.mp4',))
        except Exception: pass
        try: flat('gav', Path(self.video_root()) / 'TikLive_手機特效' / '_禮物陣列', ('.mp4', '.gif'))
        except Exception: pass
        for r_ in self._edit_roots():
            try: flat('gif', Path(r_) / 'GIF', ('.gif',))
            except Exception: pass
        try: flat('reel', self._reel_dir(), ('.mp4',), 60)
        except Exception: pass
        try: flat('shr', self._shr_dir(), ('.mp4',), 200)
        except Exception: pass
        TP['其他資料夾'] = time.time() - tp0; tp0 = time.time()
        # 場次 → 主播、開播時間（一次問資料庫，900 個一批）
        sids = sorted({int(x.get('sid') or 0) for x in items if x.get('sid')}); info = {}
        for i in range(0, len(sids), 900):
            for sid, u, ep, sa in self._web_db(f'SELECT id,username,live_start_epoch,started_at FROM sessions WHERE id IN ({",".join(str(s) for s in sids[i:i + 900])})'):
                try: e0 = float(ep or 0) or time.mktime(time.strptime(str(sa)[:19].replace('T', ' '), '%Y-%m-%d %H:%M:%S'))
                except Exception: e0 = 0
                info[int(sid)] = (str(u or ''), e0)
        nm = getattr(self, 'streamer_names', {}) or {}; fav = self._fxh_fav(); seen = set(); out = []
        for x in items:
            if x['id'] in seen: continue
            seen.add(x['id']); u, e0 = info.get(int(x.get('sid') or 0), ('', 0)); x['u'] = x.get('u') or u; e0 = e0 or float(x.pop('ls', 0) or 0)
            x['nm'] = str(nm.get(x['u']) or x['u'] or ''); t0_ = x.pop('t0', None)
            x['lt'] = round(e0 + float(t0_ or 0)) if e0 else 0
            if x['id'] in fav: x['star'] = True
            dn = self._fxh_dlname(x)
            if dn != x['f']: x['dn'] = dn
            g_ = x.get('g') or []
            try: gz_ = _gift_zh(g_[1]) if len(g_) > 1 else ''
            except Exception: gz_ = ''
            x['h'] = ' '.join(str(v) for v in (x['nm'], x['u'], x['f'], x.get('ti') or '', g_[0] if g_ else '', g_[1] if len(g_) > 1 else '', gz_) if v).lower()   # V1.2.75 搜尋用
            out.append(x)
        out.sort(key=lambda x: -x['t']); del out[30000:]                         # 最多列最新的 3 萬支（不讓記憶體一直長）
        TP['資料庫＋整理'] = time.time() - tp0
        S['items'] = out; S['by'] = {x['id']: x for x in out}; S['t'] = time.time(); S['secs'] = round(time.time() - t0, 2); S['n_read'] = n_read
        S['parts'] = {k: round(v, 2) for k, v in TP.items()}
        return len(out)

    def _fxh_kick(self, wait):
        """沒有清單或超過 60 秒 → 背景重新列一次；wait＝最多等幾秒."""
        S = self._fxh_S()
        with S['lk']:
            if not S['busy'] and time.time() - S['t'] > 60:
                S['busy'] = True; S['ev'].clear()
                def run_():
                    try: self._fxh_scan()
                    except Exception as ex: S['err'] = str(ex)[:200]
                    finally: S['busy'] = False; S['ev'].set()
                threading.Thread(target=run_, name='TikLiveFxhScan', daemon=True).start()
        if wait and S['busy']: S['ev'].wait(wait)

    def _fxh_feed(self, q):
        """GET fxh/feed（只讀）：k＝種類（all／clip／…）、u＝主播、days＝幾天內（0＝全部）、star＝只看收藏、sort＝made（最新剪好的）／live（最新開播的）、off、n."""
        S = self._fxh_S(); self._fxh_kick(wait=0.0 if S['t'] else 6.0)
        k = str(q.get('k') or 'all'); u = str(q.get('u') or ''); star = str(q.get('star') or '') in ('1', 'true')
        try: days = max(0.0, float(q.get('days') or 0)); off = max(0, int(q.get('off') or 0)); n = max(1, min(300, int(q.get('n') or 120)))
        except Exception: days, off, n = 0.0, 0, 120
        srt = str(q.get('sort') or ''); srt = srt if srt in ('live', 'dia') else 'made'; now = time.time()
        key = (lambda x: x.get('lt') or x['t']) if srt == 'live' else (lambda x: x['t'])
        qq = [w for w in str(q.get('q') or '').lower().split() if w][:5]                        # V1.2.75 搜尋：空白隔開的每個字都要有（主播、禮物中英文、送禮的人、檔名）
        base = [x for x in S['items'] if (not days or now - key(x) <= days * 86400) and (not star or x.get('star')) and (not qq or all(w in (x.get('h') or '') for w in qq))]
        kinds = Counter(x['k'] for x in base if not u or x['u'] == u); users = Counter(x['u'] for x in base if x['u'] and (k == 'all' or x['k'] == k))
        L = [x for x in base if (k == 'all' or x['k'] == k) and (not u or x['u'] == u)]
        if srt == 'live': L = sorted(L, key=lambda x: -(x.get('lt') or x['t']))
        elif srt == 'dia': L = sorted(L, key=lambda x: (-(int((x.get('g') or [0, 0, 0, 0])[3] or 0)), -x['t']))   # 💎 最多的在前（沒有禮物的排後面、照時間）
        nm = getattr(self, 'streamer_names', {}) or {}
        return {'ok': True, 'items': [{a: b for a, b in x.items() if a not in ('p', 'h') and b not in (None, '', 0, False)} for x in L[off:off + n]], 'total': len(L), 'off': off, 'all': len(S['items']),
                'bytes': sum(int(x.get('sz') or 0) for x in L),
                'kinds': dict(kinds), 'users': [[uu, str(nm.get(uu) or uu), c] for uu, c in users.most_common(80)], 'scanning': bool(S['busy']), 't': S['t'], 'secs': S['secs'],
                'defs': [list(x) for x in self.FXH_KINDS], 'now': now}

    def _fxh_new(self, since):
        """GET fxh/new（只讀）：since 之後多了幾支（上面「🎬 精彩」分頁的小數字）。since<=0＝最近 24 小時。清單最多 5 分鐘重新列一次（背景）."""
        S = self._fxh_S(); now = time.time()
        if now - float(S['t'] or 0) > 300: self._fxh_kick(wait=0.0 if S['t'] else 4.0)          # 開程式後第一次：等它列好（最多 4 秒）
        try: since = float(since or 0)
        except Exception: since = 0.0
        if since <= 0: since = now - 86400
        return {'ok': True, 'n': sum(1 for x in S['items'] if x['t'] > since), 'now': now, 'scanning': bool(S['busy'])}

    def _fxh_thumb(self, id_):
        """一支片段的封面圖（360 寬 JPG，存 SSD _DB_SSD\\fxh_th；同時最多 2 張、電腦忙先等一下）。禮物片段取禮物出現後 2.5 秒那一格."""
        p, x = self._fxh_path(id_)
        if p is None: return None
        d = Path(PACKAGE_ROOT) / '_DB_SSD' / 'fxh_th'; out = d / f"{x['id']}_{int(x.get('sz') or 0) % 1000000}.jpg"
        if out.is_file(): return out
        BAD = self.__dict__.setdefault('_fxh_thbad', {})                           # V1.2.77 做不出來的：10 分鐘內不重做
        if time.time() - float(BAD.get(out.name) or 0) < 600: return None
        lks = self.__dict__.setdefault('_fxh_thlk', {}); lk = lks.setdefault(out.name, threading.Lock())
        with lk, self.__dict__.setdefault('_fxh_thsem', threading.BoundedSemaphore(2)):
            if out.is_file(): return out
            try: bz = self._busy_guard()[0]
            except Exception: bz = False
            if bz: time.sleep(1.5)
            ff = self._experiment_ffmpeg()
            if not ff: return None
            d.mkdir(parents=True, exist_ok=True)
            try:
                if shutil.disk_usage(str(d)).free < 3 * 1024 ** 3: return None      # C 槽剩不到 3 GB：不做新的封面圖（頁面照用，只是沒有圖）
            except Exception: pass
            dur = float(x.get('d') or 0); t = 1.0
            if x.get('gp') is not None: t = max(0.3, float(x['gp']) + 2.5)
            if dur and t > dur - 0.3: t = max(0.0, dur * 0.5)
            tmp = out.with_name(f'{out.stem}.{threading.get_ident()}.part.jpg')
            for ss in ([f'{t:.2f}'] if t > 0 else []) + ['0']:                    # 那一格截不到（片段比想的短）就截第一格
                try:
                    subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-ss', ss, '-i', str(p), '-an', '-sn', '-frames:v', '1', '-vf', 'scale=360:-2', '-q:v', '5', str(tmp)],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=40, **_no_window_kwargs(idle=True))
                except Exception: pass
                if tmp.is_file() and tmp.stat().st_size > 500:
                    os.replace(str(tmp), str(out)); n_ = self.__dict__['_fxh_thn'] = int(self.__dict__.get('_fxh_thn') or 0) + 1
                    if n_ == 1 or n_ % 300 == 0:                                     # 封面圖最多留 8000 張（舊的先刪）；開程式後做第一張時也整理一次
                        try:
                            L = sorted(d.glob('*.jpg'), key=lambda q: q.stat().st_mtime)
                            for q in L[:max(0, len(L) - 8000)]: q.unlink()
                        except Exception: pass
                    return out
            try: tmp.unlink()
            except Exception: pass
            BAD[out.name] = time.time()
            if len(BAD) > 3000: BAD.clear()
        return None

    def _fxh_star(self, id_, on):
        """POST fxh/star（要密碼）：收藏／取消。禮物片段同時標 ⭐（重剪、整理時不會被換掉，跟檔案總管裡的 ⭐ 同一個）."""
        p, x = self._fxh_path(id_)
        if x is None: return {'ok': False, 'message': '找不到這支（清單可能更新了，重新整理一下）'}
        fav = self._fxh_fav(); (fav.add(x['id']) if on else fav.discard(x['id'])); x['star'] = bool(on)
        try:
            fp = Path(PACKAGE_ROOT) / '_DB_SSD' / 'fxh_fav.json'; fp.parent.mkdir(parents=True, exist_ok=True); tp = fp.with_suffix('.tmp')
            tp.write_text(json.dumps({'ids': sorted(fav)}), encoding='utf-8'); os.replace(str(tp), str(fp))
        except Exception as ex: return {'ok': False, 'message': f'存不進去：{ex}'}
        if x['k'] in ('clip', 'mark') and x.get('sid'):
            try: self._clip_star(int(x['sid']), x['f'], bool(on))
            except Exception: pass
        return {'ok': True, 'star': bool(on), 'message': '已收藏 ★' if on else '取消收藏'}

    def _capsim_data(self):
        """V1.1.42 容量預測（只讀，背景）：影片資料夾那顆的現況＋每個 MP4 的等級、大小、下播幾天、YouTube 狀態；最近 7 天每個等級每天新增多少；
        前端拿這些自己模擬（拉桿馬上看到），不會改任何設定."""
        now = time.time(); vi = self._vb_index() or {}; c_ = self.__dict__.get('_vb_idx') or {}; SZ = c_.get('sz') or {}
        try: vd = (Path(str(self.video_root())).drive or '').upper()
        except Exception: vd = ''
        try: du = shutil.disk_usage(str(self.video_root())); tot, used = int(du.total), int(du.used)
        except Exception: tot, used = 0, 0
        G = self._rv_gdefs(); gk = [x['k'] for x in G] + ['—']; gi = {k: i for i, k in enumerate(gk)}
        R = self._grade_rule_of(); sids = sorted(int(s) for s in vi if vi.get(s)); U = self._sid_users(sids)
        try: fav = self._hlf_sids() or {}
        except Exception: fav = {}
        notes = self._snote_all(); q = self._yt_q(); rdy_t = {}; qsz = {}; qn = {}
        for x in q.get('items') or []:
            try: s = int(x['sid'])
            except Exception: continue
            qsz[s] = qsz.get(s, 0) + int(x.get('size') or 0); qn[s] = qn.get(s, 0) + 1
            if x.get('state') == 'ready': rdy_t[s] = max(rdy_t.get(s, 0), float(x.get('ready_t') or x.get('done_t') or 0))
        ready = set(self._yt_ready_sids(include_restored=False))
        endt = {}; stt = {}
        allq = sorted(set(sids) | set(qsz))
        for i in range(0, len(allq), 400):
            ch = allq[i:i + 400]
            try:
                for sid, ep, ea in self._web_db(f"SELECT s.id,{self._WEB_E},s.ended_at FROM sessions s WHERE s.id IN ({','.join('?' * len(ch))})", tuple(ch)):
                    if ep: stt[int(sid)] = float(ep)
                    try: endt[int(sid)] = datetime.fromisoformat(str(ea)).timestamp()
                    except Exception: pass
            except Exception: pass
        files = []; inv = 0; miss = 0
        def vb_bytes(s):
            nonlocal miss
            b = 0; n = 0
            for p in vi.get(s) or []:
                if vd and (Path(str(p)).drive or '').upper() != vd: continue
                z = SZ.get(str(p))
                if z is None and miss < 400:
                    miss += 1
                    try: z = os.path.getsize(p)
                    except Exception: z = 0
                b += int(z or 0); n += 1
            return b, n
        for s in sids:
            b, n = vb_bytes(s)
            if b <= 0: continue
            inv += b; r = R.get(U.get(s, '')); g = r[0] if r else '—'
            lv = (notes.get(str(s)) or {}).get('lv'); prot = bool(fav.get(s)) or (lv is not None and int(lv) >= 1)
            e = endt.get(s) or stt.get(s) or now; age = round(max(0.0, now - e) / 86400, 2)
            if prot: st = 3; ra = 0
            elif r and r[1]: st = 2 if s in ready else 1; ra = round(max(0.0, now - rdy_t.get(s, now)) / 86400, 2) if st == 2 else 0
            else: st = 0; ra = 0
            if st == 1 and qn.get(s): n = qn[s]                                 # V1.1.43 等 YouTube 的照排隊檔數（一個檔算一部）
            files.append([gi.get(g, len(gk) - 1), round(b / 1e6), age, st, ra, n])
        PFX_IN = [0, 0]                                                         # V1.1.66 手機錄特效（S 級）：現有檔＋每天新增
        try:
            gS = gi.get('S', len(gk) - 1); rS = next((x for x in G if x['k'] == 'S'), {}); t7_ = datetime.combine(datetime.now().date(), datetime.min.time()).timestamp()
            qmap = {(int(x['sid']), x['name']): x for x in q.get('items') or [] if x.get('pfx')}
            for x in self._pfx_idx():
                p_ = Path(x['f'])
                if vd and (p_.drive or '').upper() != vd: continue
                try: b_ = p_.stat().st_size
                except Exception: continue
                inv += b_; t1_ = float(x.get('t1') or now); y_ = qmap.get((int(x.get('sid') or 0), p_.name)) or {}
                st_ = 2 if y_.get('state') == 'ready' else (1 if rS.get('yt') else 0); ra_ = round(max(0.0, now - float(y_.get('ready_t') or y_.get('done_t') or now)) / 86400, 2) if st_ == 2 else 0
                files.append([gS, round(b_ / 1e6), round(max(0.0, now - t1_) / 86400, 2), st_, ra_, 1])
                if t7_ - 14 * 86400 <= t1_ < t7_: PFX_IN[0] += b_ / 14.0; PFX_IN[1] += 1 / 14.0
        except Exception: pass
        # 最近 7 天（不含今天）每個等級每天新增：影片庫還在的大小，不在了用 YouTube 排隊記的大小
        IN_D = 14                                                               # V1.1.43 主播不是每天開：用 14 天平均
        inflow = {}; t7 = datetime.combine(datetime.now().date(), datetime.min.time()).timestamp(); t0_ = t7 - IN_D * 86400
        p_b = 0; p_all = 0; t30 = t7 - 30 * 86400
        rows = self._web_db(f"SELECT s.id,s.username,{self._WEB_E} FROM sessions s WHERE {self._WEB_E} >= ?", (t30,)) or []
        U2 = {}
        for sid, u, ep in rows:
            try: sid = int(sid); ep = float(ep or 0)
            except Exception: continue
            r = R.get(str(u or '').lower()); g = r[0] if r else '—'
            if g == 'F': continue
            b, n = vb_bytes(sid) if sid in vi else (0, 0)
            if b <= 0 and qsz.get(sid): b, n = qsz[sid], qn[sid]
            if r and r[1] and qn.get(sid): n = qn[sid]                          # V1.1.43 要傳 YouTube 的：部數照排隊檔（影片資料夾裡還有剪輯、拼貼等 MP4，會多算）
            if b <= 0: continue
            lv = (notes.get(str(sid)) or {}).get('lv')
            if ep < t7:
                p_all += b
                if fav.get(sid) or (lv is not None and int(lv) >= 1): p_b += b
            if t0_ <= ep < t7:
                d_ = inflow.setdefault(g, [0, 0]); d_[0] += b / float(IN_D); d_[1] += max(1, n) / float(IN_D)
        if PFX_IN[0] > 0:
            d_ = inflow.setdefault('S', [0, 0]); d_[0] += PFX_IN[0]; d_[1] += PFX_IN[1]
        pts = []
        try:
            H = self._disk_hist(31, vd) or {}; last_d = None
            for p in H.get('pts') or []:
                d_ = datetime.fromtimestamp(p[0]).strftime('%Y%m%d%H')[:9]       # 每 2.4 小時左右一點就夠
                if d_ != last_d and p[3]: pts.append([int(p[0]), int(p[3])]); last_d = d_
        except Exception: pass
        EFF = self._ret_days_eff()
        GD = [{'k': x['k'], 'n': x['n'], 'c': x.get('c'), 'yt': int(x.get('yt') or 0), 'keep': int(x.get('keep', 1)), 'days': EFF.get(x['k'])} for x in G]
        GD.append({'k': '—', 'n': '沒分等級', 'c': '#666', 'yt': 0, 'keep': 1, 'days': None, 'fixed': 1})
        return {'ok': True, 't': now, 'drive': vd, 'total': tot, 'used': used, 'base': max(0, used - inv), 'inv': inv, 'grades': GD, 'files': files,
                'inflow': {k: [round(v[0]), round(v[1], 2)] for k, v in inflow.items()}, 'prot': round(p_b / p_all, 3) if p_all else 0.0,
                'cap': int(self.cfg('yt.daily') or 100), 'hist': pts, 'in_d': IN_D, 'yt_inf': (self._yt_inflow(q) or {})}

    def _capsim_apply(self, d):
        """V1.1.42 容量預測「套用變更」（要密碼、前端確認 3 次）：每個等級保留天數、YouTube 每 24 小時最多幾個.
        傳 YouTube 的等級：0 天＝傳好原檔移到隔離區（確認後刪）；>0＝留原檔、傳好後滿 N 天才刪. 不傳的：下播 N 天後刪；空白＝永久."""
        days = d.get('days') or {}; L = [{'k': x['k'], 'n': x['n'], 'c': x['c'], 'yt': x.get('yt', 0), 'keep': x.get('keep', 1)} for x in self._rv_gdefs()]
        keys = {x['k'] for x in L}; ov = self._ret_gdays(); ch = []
        for k, v in days.items():
            k = str(k)
            if k not in keys or k == 'F': continue
            x = next(y for y in L if y['k'] == k)
            if v is None or v == '' or v == 'inf':
                if x.get('yt'): continue                                        # 傳 YouTube 的不能「永久」：要嘛 0（隔離區）要嘛幾天
                nv = None
            else:
                try: nv = max(0.0, min(365.0, float(v)))
                except Exception: continue
                if not x.get('yt'): nv = max(1.0, nv)
            if x.get('yt'):
                kp = 1 if nv and nv > 0 else 0
                if kp != int(x.get('keep', 1)): x['keep'] = kp
                if kp: ov[k] = nv
                else: ov.pop(k, None)
            else: ov[k] = nv
            ch.append(f"{k} {'永久' if nv is None else ('傳好就刪' if (x.get('yt') and not nv) else f'{nv:g} 天')}")
        self.ui_settings.setValue('rv_gdefs', json.dumps(L, ensure_ascii=False))
        try:
            p = Path(PACKAGE_ROOT) / '_DB_SSD' / 'ret_gdays.json'; p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp')
            tp.write_text(json.dumps(ov, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)
        except Exception as ex: return {'ok': False, 'message': f'存不進去：{ex}'}
        self.__dict__.pop('_retgd_c', None)
        if d.get('cap') is not None:
            try:
                cap = max(1, min(100, int(d.get('cap')))); self._cfg_set_one('yt.daily', cap); ch.append(f'YouTube 每 24 小時最多 {cap} 個')
            except Exception: pass
        msg = '已套用：' + '、'.join(ch) if ch else '沒有要改的'
        try: self._wd_log('💾 容量預測套用：' + '、'.join(ch))
        except Exception: pass
        return {'ok': True, 'message': msg, 'eff': self._ret_days_eff()}

    def _smt_sum(self):
        """V0.7.42.026 「智慧功能狀態」卡：智慧排程、錄製檢討、今天漏開頭、精選、每日精選影片、YouTube、硬碟預測，各一行. 只讀現有資料（錄製檢討用已經算好的），1 分鐘快取；在背景呼叫."""
        c = self.__dict__.get('_smt_c'); now = time.time()
        if c and now - c['t'] < 60: return c['d']
        lk = self.__dict__.setdefault('_smt_lk', threading.Lock())             # V0.7.42.030 同時只算一份；別人在算就先回舊的
        if not lk.acquire(blocking=not c): return c['d']
        try: return self._smt_sum_work()
        finally: lk.release()

    def _smt_sum_work(self):
        c = self.__dict__.get('_smt_c'); now = time.time()
        if c and now - c['t'] < 60: return c['d']
        out = []
        def add(k, ic, t, v, lv=''):
            out.append({'k': k, 'ic': ic, 't': t, 'v': v, 'lv': lv})
        try:
            bz_, why_ = self._busy_guard()                                      # V0.7.42.041
            if bz_: add('guard', '⏸', '效能保護', f'電腦忙，背景工作暫停中（{why_}）', 'warn')
        except Exception: pass
        try:
            M = self._smart_info()
            add('smart', '🧠', '智慧排程', f"🔥 {M['hot']} 位熱區加快 · ❄ {M['cold']} 位冷門放慢" + (f" · 🎯 {M['pt_n']} 位開播很準" + (f"（{M['pt_now']} 位快到時間，提早查）" if M.get('pt_now') else '') if M.get('pt_n') else '') if M['on'] else '關閉（設定 → 連線管控）', '' if M['on'] else 'off')
        except Exception: pass
        try:                                                                    # V1.2.41 帳號一直找不到（改名／刪帳號）：白白一直查 → 提醒更新主播清單
            Gd_ = _cg(); dd_ = sorted((u for u, n in (Gd_.get('dead') or {}).items() if n >= 30), key=lambda u: -Gd_['dead'][u])
            if dd_: add('dead', '👤', '帳號找不到', f'{len(dd_)} 位一直找不到帳號（可能改名或刪帳號）：' + '、'.join('@' + u for u in dd_[:4]) + '；請到主播清單更新帳號或拿掉', 'warn')
            nc_ = {str(x).lower() for x in (Gd_.get('nochat') or set())}
            nw_ = sorted(u for u in (Gd_.get('nows') or {}).keys() if str(u).lower() not in nc_)   # V1.3.89 你設定「不收集資料」的不算（不是額度用完）
            if nw_: add('nows', '📼', '只錄影片', f'{len(nw_)} 位在播但簽章伺服器拒絕（額度用完或連不上），只錄影片（沒有留言／禮物）：' + '、'.join('@' + u for u in nw_[:4]), 'warn')
        except Exception: pass
        try:                                                                    # V1.1.70 硬碟有壞掉的資料夾
            B_ = self._badp()
            if B_: add('badp', '💽', '硬碟檔案系統有錯', f'{len(B_)} 個資料夾／檔案讀不了，已跳過：' + Path(sorted(B_, key=lambda k: -B_[k][0])[0]).name + '；請用系統管理員命令提示字元執行 chkdsk R: /scan', 'bad')
        except Exception: pass
        try:                                                                    # V1.1.66 手機錄特效：自己處理不了的
            A_ = [a for a in (self._pfx_S().get('alerts') or []) if a[0] in ('bad', 'warn')]
            if A_: add('pfx', '📲', '手機錄特效', '；'.join(a[1] for a in A_[:2]), 'bad' if any(a[0] == 'bad' for a in A_) else 'warn')
        except Exception: pass
        try:                                                                    # V0.7.42.046 緊急分流狀態
            ot = self._ovf_text()
            if ot: add('ovf', '🚨', '緊急分流', ot.replace('🚨 ', ''), 'warn' if self._ovf_root() is None or self._ovf_st().get('err') else 'ok')
        except Exception: pass
        try:                                                                    # V0.7.42.044 漏錄補救（有快取才顯示；算在背景）
            rq = (self.__dict__.get('_rsq_c') or {}).get(14)
            if not rq or time.time() - rq['t'] > 600:
                if not self.__dict__.get('_rsq_busy'):
                    self._rsq_busy = True
                    def _wq():
                        try: self._rsq_info(14)
                        except Exception: pass
                        finally: self._rsq_busy = False
                    threading.Thread(target=_wq, name='TikLiveRescue', daemon=True).start()
            if rq:
                Q = rq['d']; c0 = (Q.get('cats') or [{}])[0]
                add('rescue', '🩹', '漏錄補救', (f"14 天 {Q['n']} 場錄不到 7 成（漏 {Q['lost_h']} 小時）· 最多：{c0.get('ic', '')} {c0.get('t', '')}" if Q['n'] else '14 天沒有錄不到 7 成的場次'), 'ok' if not Q['n'] else 'warn' if Q['n'] <= 5 else 'bad')
        except Exception: pass
        rc = (self.__dict__.get('_rv_c') or {}).get(14)
        if rc:
            V = rc['d']; g = int(V.get('good_pct') or 0)
            add('review', '📋', '錄製檢討', f"14 天 {V['lives']} 場，錄到 9 成以上 {g}%（目標 90%）", 'ok' if g >= 90 else 'warn' if g >= 70 else 'bad')
        else: add('review', '📋', '錄製檢討', '計算中（每 3 小時在背景算一次）', 'off')
        try:
            TD = self._rec_today(); n_ = int(TD['late'])
            add('today', '⏰', '今天漏開頭', f"今天開播 {TD['lives']} 場，晚 5 分以上 {n_} 場", 'ok' if not n_ else 'warn' if n_ <= 2 else 'bad')
        except Exception: pass
        try:                                                                    # V1.4.04 排隊太多、3060 睡著 → 建議按喚醒
            wh_ = self.__dict__.get('_hlp_whint')
            if wh_: add('hlpw', '🤝', '可以叫醒 3060', wh_, 'warn')
        except Exception: pass
        try:
            I = self._hl_info(); dday = datetime.fromtimestamp(now - 6 * 3600).strftime('%Y-%m-%d'); D = self._hl_day(dday)
            add('hl', '✨', '精選', (f"今天 {D.get('n', 0)} 段精彩" + (f"，{D['pend']} 場還沒分析" if D.get('pend') else '')) if I.get('on') else '自動分析已關閉', '' if I.get('on') else 'off')
        except Exception: pass
        try:
            yd = datetime.fromtimestamp(now - 6 * 3600 - 86400).strftime('%Y-%m-%d'); R_ = self._reel_info(yd)
            add('reel', '🎬', '每日精選影片', f"昨天的已做好（{int(R_.get('dur') or 0) // 60} 分）" if R_.get('has') else ('正在做…' if R_.get('building') else '昨天的還沒做'), '' if R_.get('has') else 'off')
        except Exception: pass
        try:
            tok = self._yt_json('yt_token.json', {}); cnt = Counter(x.get('state') for x in self._yt_q()['items'])
            if not tok.get('refresh'): add('yt', '▶', 'YouTube', '還沒連結帳號', 'off')
            else:
                wait = sum(v for k, v in cnt.items() if k not in ('ready', 'fail', 'done', 'deleted'))
                add('yt', '▶', 'YouTube', f"排隊 {wait} · 已上傳 {cnt.get('ready', 0)}" + (f" · 失敗 {cnt['fail']}" if cnt.get('fail') else ''), 'bad' if cnt.get('fail') else '')
        except Exception: pass
        try:
            E = [x for x in self._dkf_eta().values() if x.get('days') is not None]
            if E:
                x = min(E, key=lambda z: z['days']); add('disk', '💽', '硬碟空間', f"{x['d']} 槽照最近的速度約 {x['days']:g} 天會滿", x.get('level') or 'ok')
            else: add('disk', '💽', '硬碟空間', '空間充足（或還在記錄用量）', 'ok')
        except Exception: pass
        try:                                                                    # TK_V1.0.64 更新後還沒看的版本說明
            nv_, ni_ = self._chv_new()
            if nv_: add('chv', '🆕', '新功能', f'上次看過之後更新了 {nv_} 版、{ni_} 項新功能 → 點這裡看「版本與更新」（看完按 ✓）', 'ok')
        except Exception: pass
        try:                                                                    # TK_V1.0.33 硬碟健康警示
            DA = self._disk_alerts()
            if DA: add('dhealth', '🩺', '硬碟健康', '；'.join(f"{x['name']}：{x['why']}" for x in DA[:3]) + ' → 重要的影片先備份到別顆，換硬碟前先別放新錄影', 'bad' if any(x['lv'] == 'bad' for x in DA) else 'warn')
        except Exception: pass
        try:                                                                    # TK_V1.0.29 最近 24 小時程式出錯
            ER = self._err_recent()
            if ER['n']:
                t0 = ER['top'][0]
                add('err', '🐞', '程式出錯', f"24 小時內記了 {ER['n']} 次錯誤；最多的是「{t0['e'][:70]}」（{t0['n']} 次，{t0['at']}）→ 到 LOG 匯出給 Claude 看", 'warn' if ER['n'] >= 5 else '')
        except Exception: pass
        try:                                                                    # TK_V1.0.19 主程式記憶體（熱更新多次會一直疊）→ 建議找空檔重開
            mx_ = self._memx() or {}; me_ = int(mx_.get('me') or 0) / 1073741824
            _qa = QApplication.instance(); hn_ = int(getattr(_qa, '_tlm_hot_n', 0) or 0)
            if me_ >= 6 or hn_ >= 15:
                add('mem', '🧠', '主程式記憶體', (f"用了 {me_:.1f} GB" if me_ else '') + (f"{' · ' if me_ else ''}這次開著以來熱更新 {hn_} 次" if hn_ else '') + ' → 建議找個沒什麼人直播的時候重開（系統匣「🔄 準備重開」會等轉檔做完、錄影接著錄）',
                    'bad' if me_ >= 10 else 'warn')
        except Exception: pass
        try:                                                                    # TK_V1.0.09 📋 今天要處理（只讀記憶體裡的資料，沒有就不顯示）
            NV = self._nvt_load(); n1 = 0; n0 = 0; gs_ = self._g_sids()
            for k_, e_ in NV.items():
                if e_.get('keep') or int(k_) in gs_: continue                     # TK_V1.0.92 G 級：傳完 YouTube 才會刪
                lf = e_['t'] + self.NV_KEEP_DAYS * 86400 - now
                if lf < 86400: n1 += 1
                if lf < 6 * 3600: n0 += 1
            if n1: add('nvexp', '🎧', '只錄聲音快到期', f"{n1} 場 24 小時內會自動刪 MP4" + (f"（{n0} 場剩不到 6 小時）" if n0 else '') + '：要留的按「+2 天／📌 留下」', 'bad' if n0 else 'warn')
        except Exception: pass
        try:
            OM = self._orph_marks(); nm = sum(1 for v_ in OM.values() if isinstance(v_, dict) and v_.get('v') == -2)
            if nm: add('orphm', '🗑', '冗餘 −2 等移走', f"{nm} 個標了 −2，還沒按「移到暫放」（不按不會動）", 'warn' if nm >= 20 else '')
        except Exception: pass
        try:
            PB = [x for x in self._pup_db()['items'].values() if not x.get('done') and 300 < now - float(x.get('tl') or x.get('t') or 0) < 3 * 86400]
            if PB: add('pup', '📤', '手機上傳中斷', f"{len(PB)} 支沒傳完（{', '.join(str(x.get('name', '')) for x in PB[:2])}{'…' if len(PB) > 2 else ''}）：打開上傳頁重選就會接著傳", 'warn')
        except Exception: pass
        try:
            YA = self._yt_auth_info()
            if YA.get('linked') and (YA.get('bad') or (YA.get('left') is not None and float(YA['left']) < 2)):
                add('ytauth', '🔑', 'YouTube 授權', '授權失效了，要續授權' if YA.get('bad') else f"授權剩 {float(YA['left']):.1f} 天，記得續", 'bad' if YA.get('bad') or float(YA.get('left') or 0) < 1 else 'warn')
        except Exception: pass
        d = {'ok': True, 'items': out, 't': now}; self.__dict__['_smt_c'] = {'t': now, 'd': d}; return d

    def _ttdl_dir(self):
        try: anc = Path(self.video_root()).anchor
        except Exception: anc = ''
        d = Path(anc or str(PACKAGE_ROOT)) / self.TTDL_DIR
        if not self.__dict__.get('_ttdl_mig'):
            self._ttdl_mig = True
            try:                                                                # 舊資料夾 → TKDownloader（改名；新的已經有就把檔案搬過去）
                old = d.parent / self.TTDL_OLD
                if old.is_dir():
                    if not d.exists(): old.rename(d)
                    else:
                        for f in old.iterdir():
                            t = d / f.name
                            if not t.exists(): shutil.move(str(f), str(t))
                        try: old.rmdir()
                        except Exception: pass
            except Exception: pass
        return d

    def _ttdl_split(self, text):
        """(影片網址清單, 拿掉影片網址後的文字)：影片網址不能被當成主播加進清單（TK_V0.8.81 也收 Telegram 公開頻道的貼文網址）."""
        urls = [m.group(0) for m in self._TTDL_RE.finditer(text or '')]
        rest = self._TTDL_RE.sub(' ', text or '')
        urls += [m.group(0) for m in self._IGDL_RE.finditer(rest)]                # TK_V1.0.79 IG 貼文／Reels 網址：下載 JPG＋MP4，不當成主播
        rest = self._IGDL_RE.sub(' ', rest)
        return urls, rest                                                       # TK_V0.8.83 Telegram 下載已移除

    def _ttdl_state(self):
        app = QApplication.instance(); st = getattr(app, '_tlm_ttdl', None) if app is not None else self.__dict__.get('_ttdl_st')
        if st is None:
            st = {'q': [], 'run': False, 'done': [], 'lock': threading.Lock()}
            try: app._tlm_ttdl = st
            except Exception: self._ttdl_st = st
        return st

    def _ttdl_add(self, urls):
        st = self._ttdl_state(); now = time.time()
        with st['lock']:
            for u in urls:
                if not any(x['url'] == u for x in st['q']): st['q'].append({'url': u, 't': now})
            if st['run']: return
            st['run'] = True
        threading.Thread(target=self._ttdl_worker, name='TikLiveTtDl', daemon=True).start()

    def _ttdl_worker(self):
        st = self._ttdl_state()
        try:
            while True:
                with st['lock']:
                    if not st['q']: st['run'] = False; return
                    job = st['q'][0]
                job['msg'] = '下載中'
                try: r = self._igdl_one(job['url']) if self._IGDL_RE.search(job['url']) else self._ttdl_one(job['url'])
                except Exception as ex: r = {'ok': False, 'url': job['url'], 'message': f'下載失敗：{ex}'}
                r['t'] = time.time(); r['src'] = 'ig' if self._IGDL_RE.search(job['url']) else 'tk'   # TK_V1.0.82 手機同步下載要知道是哪個資料夾
                if r.get('ok') and not r.get('files') and r.get('file'): r['files'] = [r['file']]
                with st['lock']:
                    st['q'] = [x for x in st['q'] if x is not job]; st['done'] = (st['done'] + [r])[-50:]
                self._wd_log(('IG 下載：' if self._IGDL_RE.search(job['url']) else 'TikTok 影片下載：') + r.get('message', ''))
                try: self._ui_call.emit(lambda m=r.get('message', ''): self.statusBar().showMessage('🎬 ' + m, 10000))
                except Exception: pass
        finally:
            st['run'] = False

    def _igdl_one(self, url):
        import urllib.request, urllib.parse, http.cookiejar, html as _html
        m = self._IGDL_RE.search(url or '')
        if not m: return {'ok': False, 'url': url, 'message': '✖ 看不懂這個 IG 網址'}
        code = m.group(2); base = self._IG_BASE
        UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36'
        sid0 = self._ig_cookie_get()
        def _get(use_ck):
            cj = http.cookiejar.CookieJar(); op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
            H = {'User-Agent': UA, 'Accept-Language': 'zh-TW,zh;q=0.9,en;q=0.8', 'X-IG-App-ID': self._IG_APP, 'Referer': f'{base}/p/{code}/'}
            media = None; why = ''; tries = []
            sid_ = sid0 if use_ck else ''                                            # TK_V1.0.80 使用者自己貼的 IG 登入 Cookie（選用，只存在這台電腦）
            if sid_:
                try:
                    from urllib.parse import urlparse as _up
                    dom = _up(base).hostname or 'www.instagram.com'; dom = '.instagram.com' if dom.endswith('instagram.com') else dom
                    cj.set_cookie(http.cookiejar.Cookie(0, 'sessionid', sid_, None, False, dom, True, dom.startswith('.'), '/', True, base.startswith('https'), None, False, None, None, {}))
                    uid_ = re.split(r'%3A|:', sid_)[0]
                    if uid_.isdigit(): cj.set_cookie(http.cookiejar.Cookie(0, 'ds_user_id', uid_, None, False, dom, True, dom.startswith('.'), '/', True, base.startswith('https'), None, False, None, None, {}))
                except Exception: pass
            home = ''
            try: home = op.open(urllib.request.Request(f'{base}/', headers={'User-Agent': UA, 'Accept': 'text/html,application/xhtml+xml', 'Accept-Language': 'zh-TW,zh;q=0.9,en;q=0.8', 'Sec-Fetch-Mode': 'navigate', 'Sec-Fetch-Dest': 'document', 'Sec-Fetch-Site': 'none'}), timeout=20).read(3 << 20).decode('utf-8', 'ignore')   # 拿 csrftoken＋LSD（不登入）
            except Exception: pass
            csrf = next((c.value for c in cj if c.name == 'csrftoken'), '')
            mm_ = re.search(r'\["LSD",\[\],\{"token":"([^"]+)"', home) or re.search(r'"lsd":\{"token":"([^"]+)"', home)
            lsd = mm_.group(1) if mm_ else ''
            if sid_:                                                                # 登入模式：先用 v1 媒體資訊（登入才給）
                try:
                    AL = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'; mid = 0
                    for ch_ in code[:11]: mid = mid * 64 + AL.index(ch_)
                    for host_, ua_, app_ in ((base, UA, self._IG_APP), (base.replace('://www.', '://i.'), 'Instagram 309.1.0.41.113 Android (31/12; 420dpi; 1080x2400; samsung; SM-G991B; o1s; exynos2100; zh_TW; 541635890)', '567067343352427')):
                        try:
                            h4 = {'User-Agent': ua_, 'X-IG-App-ID': app_, 'X-CSRFToken': csrf or 'missing', 'Accept': '*/*', 'Referer': f'{base}/p/{code}/', 'X-Requested-With': 'XMLHttpRequest'}
                            j = json.loads(op.open(urllib.request.Request(f'{host_}/api/v1/media/{mid}/info/', headers=h4), timeout=25).read().decode('utf-8', 'ignore'))
                            it = (j.get('items') or [None])[0]
                            fl = self._ig_v1_items(it) if it else []
                            if fl: media = {'_flat': fl, 'owner': {'username': ((it.get('user') or {}).get('username') or '')}, 'taken_at': it.get('taken_at')}; break
                            tries.append('登入 v1 沒給資料')
                        except Exception as ex: tries.append(f'登入 v1：{ex}')
                except Exception as ex: tries.append(f'登入 v1：{ex}')
            for ep, nm_ in (('/api/graphql', 'PolarisPostActionLoadPostQueryQuery'), ('/graphql/query', 'PolarisPostActionLoadPostQueryQuery')):   # ⓪ 2026 新版（IG 網頁自己用的那個查詢）
                if media: break
                try:
                    vars_ = {'shortcode': code, '__relay_internal__pv__PolarisAIGMMediaWebLabelEnabledrelayprovider': False}
                    bd = {'variables': json.dumps(vars_), 'doc_id': '27128499623469141', 'fb_api_caller_class': 'RelayModern', 'fb_api_req_friendly_name': nm_, 'server_timestamps': 'true'}
                    if lsd: bd['lsd'] = lsd
                    h3 = dict(H, **{'Accept': '*/*', 'Content-Type': 'application/x-www-form-urlencoded', 'Origin': base, 'X-ASBD-ID': '129477', 'X-IG-WWW-Claim': '0', 'X-CSRFToken': csrf or 'missing',
                                    'X-FB-Friendly-Name': nm_, 'X-Requested-With': 'XMLHttpRequest', 'Sec-Fetch-Dest': 'empty', 'Sec-Fetch-Mode': 'cors', 'Sec-Fetch-Site': 'same-origin'})
                    if lsd: h3['X-FB-LSD'] = lsd
                    j = json.loads(op.open(urllib.request.Request(base + ep, data=urllib.parse.urlencode(bd).encode(), headers=h3), timeout=25).read().decode('utf-8', 'ignore'))
                    it = ((((j.get('data') or {}).get('xdt_api__v1__media__shortcode__web_info')) or {}).get('items') or [None])[0]
                    if it:
                        fl = self._ig_v1_items(it)
                        if fl: media = {'_flat': fl, 'owner': {'username': ((it.get('user') or it.get('owner') or {}).get('username') or '')}, 'taken_at': it.get('taken_at')}
                    if not media: tries.append(f'{ep} 沒給資料')
                except Exception as ex: tries.append(f'{ep}：{ex}')
            if not media:
              try:                                                                    # ① 舊版公開貼文 GraphQL（不用登入）
                  body = urllib.parse.urlencode({'variables': json.dumps({'shortcode': code, 'fetch_tagged_user_count': None, 'hoisted_comment_id': None, 'hoisted_reply_id': None}),
                                                 'doc_id': '8845758582119845'}).encode()
                  h2 = dict(H, **{'Content-Type': 'application/x-www-form-urlencoded', 'X-CSRFToken': csrf or 'missing', 'X-Requested-With': 'XMLHttpRequest'})
                  j = json.loads(op.open(urllib.request.Request(f'{base}/graphql/query', data=body, headers=h2), timeout=25).read().decode('utf-8', 'ignore'))
                  media = ((j.get('data') or {}).get('xdt_shortcode_media')) or ((j.get('data') or {}).get('shortcode_media'))
                  if not media: why = 'IG 沒給這則的資料（可能是私人帳號、已刪除，或 IG 暫時擋了）'
              except Exception as ex: why = f'讀不到 IG 資料：{ex}'
            if not media:                                                           # ② 嵌入頁（embed）
                try:
                    pg = op.open(urllib.request.Request(f'{base}/p/{code}/embed/captioned/', headers={'User-Agent': UA, 'Accept-Language': 'zh-TW,zh;q=0.9'}), timeout=25).read().decode('utf-8', 'ignore')
                    mm = re.search(r'"contextJSON"\s*:\s*("(?:\\.|[^"\\])*")', pg)
                    if mm:
                        try:
                            cj_ = json.loads(json.loads(mm.group(1)))
                            media = ((cj_.get('context') or {}).get('media')) or (((cj_.get('gql_data') or {}).get('shortcode_media')))
                        except Exception: media = None
                    if not media:
                        vids = [json.loads('"' + v + '"') for v in re.findall(r'"video_url"\s*:\s*"((?:\\.|[^"\\])*)"', pg)]
                        imgs = [_html.unescape(u) for u in re.findall(r'class="EmbeddedMediaImage"[^>]*src="([^"]+)"', pg)]
                        us = re.search(r'class="UsernameText"[^>]*>([^<]+)<', pg)
                        if vids or imgs: media = {'_flat': [(True, v) for v in vids] + [(False, i) for i in imgs], 'owner': {'username': (us.group(1).strip() if us else '')}}
                    if not media and not why: why = '嵌入頁也找不到照片／影片'
                except Exception as ex: why = why or f'讀不到 IG 嵌入頁：{ex}'
            return media, why, tries, op
        media = None; why = ''; tries = []; sid_ = ''
        for use_ck in ((False, True) if sid0 else (False,)):                   # TK_V1.0.81 先不登入試（之前不登入抓得到），不行才用你貼的 Cookie
            media, w_, t_, op = _get(use_ck)
            tries += [('〔登入〕' if use_ck else '') + x for x in t_]
            if w_: why = (('〔登入〕' if use_ck else '') + w_) if not why else why
            if media: break
            sid_ = sid0 if use_ck else ''
        if not media:
            tl = '；'.join(x[:70] for x in tries[:5])
            if tries and all('urlopen error' in x for x in tries) and 'urlopen error' in (why or 'urlopen error'):
                return {'ok': False, 'url': url, 'message': f'✖ IG {code}：連不上 IG（網路斷了或被擋），晚點再試'}
            return {'ok': False, 'url': url, 'message': f'✖ IG {code}：{why or "抓不到"}' + (f'（試過：{tl}）' if tl else '') +
                    ('（已用你貼的 IG 登入 Cookie 也抓不到：Cookie 可能過期了，重新貼一次）' if sid_ else '（沒登入抓不到：IG 最近常擋沒登入的下載。可以在「新增主播」下面的「IG 登入（選用）」貼上你的 IG Cookie 再試）')}
        items = media.get('_flat') or self._ig_items(media)
        user = str(((media.get('owner') or {}).get('username')) or 'ig')
        try: ts = float(media.get('taken_at_timestamp') or media.get('taken_at') or 0) or time.time()
        except Exception: ts = time.time()
        if not items: return {'ok': False, 'url': url, 'message': f'✖ @{user} 這則沒有照片或影片'}
        d = self._igdl_dir(); d.mkdir(parents=True, exist_ok=True)
        safe = re.sub(r'[^\w.\-]+', '_', user) or 'ig'; stamp = datetime.fromtimestamp(ts).strftime('%Y%m%d_%H%M%S')
        def good(p, vid):
            try:
                with open(p, 'rb') as fh: h_ = fh.read(12)
                return (h_[4:8] == b'ftyp') if vid else (h_[:3] == b'\xff\xd8\xff' or h_[:4] == b'RIFF' or h_[:8] == b'\x89PNG\r\n\x1a\n')
            except Exception: return False
        saved = []; bad = 0; n_ = len(items)
        for i, (vid, u) in enumerate(items, 1):
            ext = '.mp4' if vid else '.jpg'
            out = d / (f'{safe}_{stamp}' + (f'_{i}' if n_ > 1 else '') + ext); k_ = 2
            while out.exists():
                out = d / (f'{safe}_{stamp}' + (f'_{i}' if n_ > 1 else '') + f'_{k_}{ext}'); k_ += 1
            tmp = out.with_suffix('.part')
            try:
                with op.open(urllib.request.Request(u, headers={'User-Agent': UA, 'Referer': base + '/'}), timeout=60) as r, open(tmp, 'wb') as f:
                    while True:
                        b = r.read(1 << 20)
                        if not b: break
                        f.write(b)
                if good(tmp, vid):
                    if not vid:                                                 # 有時給的是 webp／png：照真正格式存（還是叫 .jpg 會打不開）
                        with open(tmp, 'rb') as fh: h_ = fh.read(12)
                        if h_[:4] == b'RIFF': out = out.with_suffix('.webp')
                        elif h_[:4] == b'\x89PNG': out = out.with_suffix('.png')
                    os.replace(tmp, out)
                    try: os.utime(out, (ts, ts))                                # 檔案時間＝貼文時間
                    except Exception: pass
                    saved.append(out)
                else: bad += 1
            except Exception: bad += 1
            finally:
                try:
                    if tmp.exists(): tmp.unlink()
                except Exception: pass
        if not saved:
            y, _dn = self._ytdlp_paths()
            if y is not None and any(v for v, _ in items):                       # ③ 影片最後試 yt-dlp
                tmpl = str(d / f'{safe}_{stamp}_%(autonumber)s.%(ext)s')
                try: subprocess.run([str(y), '--no-part', '-o', tmpl, url.split('?')[0]], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600, **_no_window_kwargs(low_priority=True))
                except Exception: pass
                saved = [p for p in d.glob(f'{safe}_{stamp}_*') if p.suffix.lower() in ('.mp4', '.jpg', '.webp')]
        if not saved: return {'ok': False, 'url': url, 'message': f'✖ @{user} 這則 {n_} 個檔案都沒下載成功（IG 可能暫時擋了，晚點再試）'}
        nj = sum(1 for p in saved if p.suffix.lower() != '.mp4'); nv = len(saved) - nj; mb = sum(p.stat().st_size for p in saved) / 1e6
        return {'ok': True, 'url': url, 'file': saved[0].name, 'files': [p.name for p in saved], 'mb': round(mb, 1),
                'message': f'✔ IG @{user}：' + '、'.join(x for x in [f'{nj} 張照片' if nj else '', f'{nv} 部影片' if nv else ''] if x) + f'（{mb:.1f} MB）→ {d}' + (f'（另有 {bad} 個沒下載成功）' if bad else '')}

    def _ttdl_one(self, url):
        """一部影片 → E:\\TikTok短影片下載\\帳號_YYYYmmdd_HHMMSS.mp4。先用 yt-dlp（有裝的話），不行再自己讀網頁拿影片網址."""
        import urllib.request, http.cookiejar
        m = self._TTDL_RE.search(url); user = (m.group(1) if m else '') or ''; vid = m.group(2) if m else ''
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        d = self._ttdl_dir(); d.mkdir(parents=True, exist_ok=True)
        UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36'
        cj = http.cookiejar.CookieJar(); op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
        cands = []; why = ''
        try:                                                                    # 讀影片網頁裡的資料（帳號、影片網址）
            purl = f'https://www.tiktok.com/@{user}/video/{vid}' if vid else url.split('?')[0]   # 短網址展開成 m.tiktok.com/v/… 也一樣讀標準頁
            page = op.open(urllib.request.Request(purl, headers={'User-Agent': UA, 'Accept-Language': 'zh-TW,zh;q=0.9,en;q=0.8'}), timeout=25).read().decode('utf-8', 'ignore')
            it = None
            mm = re.search(r'<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>(.*?)</script>', page, re.S)
            if mm:
                try: it = json.loads(mm.group(1))['__DEFAULT_SCOPE__']['webapp.video-detail']['itemInfo']['itemStruct']
                except Exception: it = None
            if it is None:
                mm = re.search(r'<script id="SIGI_STATE"[^>]*>(.*?)</script>', page, re.S)
                if mm:
                    try: it = next(iter((json.loads(mm.group(1)).get('ItemModule') or {}).values()))
                    except Exception: it = None
            if it:
                user = str(((it.get('author') or {}).get('uniqueId') if isinstance(it.get('author'), dict) else it.get('author')) or user)
                v = it.get('video') or {}
                br = sorted(v.get('bitrateInfo') or [], key=lambda b: (('h264' in str(b.get('CodecType', '')).lower()) , int(b.get('Bitrate') or 0)), reverse=True)
                for b in br:
                    for u_ in ((b.get('PlayAddr') or {}).get('UrlList') or []): cands.append(u_)
                for k in ('playAddr', 'downloadAddr'):
                    if v.get(k): cands.append(v[k])
            else: why = '網頁裡找不到影片資料（可能要登入、私人影片或已刪除）'
        except Exception as ex: why = f'讀不到影片網頁：{ex}'
        safe = re.sub(r'[^\w.\-]+', '_', user or ('video_' + vid)) or 'video'
        out = d / f'{safe}_{stamp}.mp4'; k_ = 2
        while out.exists(): out = d / f'{safe}_{stamp}_{k_}.mp4'; k_ += 1
        tmp = out.with_suffix('.part')
        def ok_file(p):
            try:
                if p.stat().st_size < 50 * 1024: return False
                with open(p, 'rb') as fh: return fh.read(12)[4:8] == b'ftyp'
            except Exception: return False
        y, _dn = self._ytdlp_paths()
        if y is not None:                                                       # 有 yt-dlp：最穩
            try:
                subprocess.run([str(y), '--no-part', '--no-playlist', '-f', 'b[vcodec^=h264]/b[vcodec^=avc]/b', '-o', str(tmp), (f'https://www.tiktok.com/@{user}/video/{vid}' if vid else url.split('?')[0])],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600, **_no_window_kwargs(low_priority=True))
            except Exception: pass
            if ok_file(tmp): os.replace(tmp, out); return {'ok': True, 'url': url, 'file': out.name, 'mb': round(out.stat().st_size / 1e6, 1), 'message': f'✔ 已下載 {out.name}（{out.stat().st_size / 1e6:.1f} MB）→ {d}'}
        for u_ in cands:                                                        # 自己下載（帶同一組 cookie、Referer）
            try:
                with op.open(urllib.request.Request(u_, headers={'User-Agent': UA, 'Referer': 'https://www.tiktok.com/', 'Range': 'bytes=0-'}), timeout=30) as r, open(tmp, 'wb') as f:
                    while True:
                        b = r.read(1 << 20)
                        if not b: break
                        f.write(b)
                if ok_file(tmp): os.replace(tmp, out); return {'ok': True, 'url': url, 'file': out.name, 'mb': round(out.stat().st_size / 1e6, 1), 'message': f'✔ 已下載 {out.name}（{out.stat().st_size / 1e6:.1f} MB）→ {d}'}
            except Exception as ex: why = f'下載影片檔失敗：{ex}'
        try: tmp.unlink()
        except Exception: pass
        hint = '' if y is not None else '（可以到「YouTube 上傳」頁按「安裝剪輯工具」裝 yt-dlp，下載會比較穩）'
        return {'ok': False, 'url': url, 'message': f'✖ @{user or "?"} 這部影片沒有下載成功：{why or "TikTok 沒給影片檔"}{hint}'}

    def _experiment_ffmpeg(self):
        # V0.4.51: probe once (background at startup) instead of spawning `ffmpeg -version`
        # on the GUI thread every time a room connects.
        if self._ffmpeg_probed:
            return self._ffmpeg_path
        self._ffmpeg_path=self._experiment_ffmpeg_probe(); self._ffmpeg_probed=True
        return self._ffmpeg_path

    def _experiment_ffmpeg_probe(self):
        candidates=[]
        try: candidates.append(str(Path(sys.executable).resolve().parent / 'ffmpeg.exe'))
        except Exception: pass
        candidates.append(str(PACKAGE_ROOT / 'ffmpeg.exe'))
        candidates.append('ffmpeg')
        for c in candidates:
            try:
                p=subprocess.run([c,'-version'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5,**self._experiment_no_window_kwargs())
                if p.returncode==0: return c
            except Exception: pass
        return None

    def _experiment_start_audio(self, username, session_id, live_start, stream_url):
        """V0.4.46: one lightweight audio-only recorder per connected live room."""
        if not session_id: return
        if not self.cfg('rec.enabled'): return
        part=1; base_dir=None
        old=self.experiment_recorders.get(username)
        if old:
            p=old.get('process'); alive=p is not None and p.poll() is None
            same=int(old.get('session_id') or 0)==int(session_id)
            if same and alive: return                      # recorder survived the drop: keep the same file
            if same:                                       # V0.4.63 resumed session: record the next part in the same folder
                part=int(old.get('part',1))+1; base_dir=Path(old['dir']); live_start=old.get('live_start') or live_start
                self._experiment_stop_audio(username,'PART_DONE')
            else:
                self._experiment_stop_audio(username,'ENDED')
        ff=self._experiment_ffmpeg()
        if not ff or not stream_url:
            try: self.exp_status_text.appendPlainText(f'@{username}：找不到 FFmpeg 或音訊 URL，未啟動錄音。')
            except Exception: pass
            return
        if base_dir is None:
            stamp=datetime.fromtimestamp(live_start or time.time()).strftime('%Y%m%d-%H%M%S')
            self.experiment_audio_root=self._audio_work_root()             # V0.6.12 follows 設定 → 影片資料夾
            base_dir=self.experiment_audio_root/f'session_{session_id}_{username}_{stamp}'
        base_dir.mkdir(parents=True,exist_ok=True)
        try:                                               # V0.6.43 程式重新啟動後同一場：資料夾裡已經有錄音 → 接下一段，絕不蓋掉（FFmpeg 也不會因為檔案已存在而直接結束）
            used=[]
            for bd in [base_dir]+[Path(r)/base_dir.name for r in self._audio_roots() if Path(r)/base_dir.name!=base_dir]:   # 也看另一顆硬碟的同一場（例如重新啟動前錄在 E 槽）
                if not bd.is_dir(): continue
                for f in bd.iterdir():
                    if f.name=='audio.ts' or f.name==base_dir.name+'.m4a': used.append(1)
                    m=re.fullmatch(r'audio_p(\d+)\.ts',f.name) or re.fullmatch(re.escape(base_dir.name)+r'_p(\d+)\.m4a',f.name)
                    if m: used.append(int(m.group(1)))
            if used: part=max(part,max(used)+1)
        except Exception: pass
        if part==1: audio_name=base_dir.name + '.m4a'; ts_file=base_dir/'audio.ts'
        else: audio_name=f'{base_dir.name}_p{part}.m4a'; ts_file=base_dir/f'audio_p{part}.ts'
        m4a_file=base_dir/audio_name; meta_file=session_meta_path(base_dir)
        cmd=[ff,'-hide_banner','-loglevel','error','-nostdin','-reconnect','1','-reconnect_streamed','1','-reconnect_delay_max',str(int(self.cfg('rec.reconnect'))),'-i',stream_url,'-map','0:a:0?','-vn','-ac',str(int(self.cfg('rec.channels'))),'-c:a','aac','-b:a',str(self.cfg('rec.bitrate')),'-f','mpegts',str(ts_file)]
        try:
            proc=subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,stdin=subprocess.DEVNULL,**self._experiment_no_window_kwargs())
            rec={'username':username,'session_id':int(session_id),'live_start':float(live_start or time.time()),'stream_url':stream_url,'dir':base_dir,'ts':ts_file,'m4a':m4a_file,'meta':meta_file,'process':proc,'started_at':datetime.now().astimezone().isoformat(timespec='seconds'),'status':'RECORDING','part':part}
            self.experiment_recorders[username]=rec
            if part>1 and meta_file.exists():                 # V0.6.43 資料夾是新的（例如換到 SSD）就照第一段的方式寫完整資訊
                try:
                    payload=json.loads(meta_file.read_text(encoding='utf-8')) if meta_file.exists() else {}
                    payload.update({'version':APP_VERSION,'parts':part,'status':'RECORDING','resumed_at':rec['started_at']})
                    meta_file.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
                except Exception: pass
                self.exp_status_text.appendPlainText(f'@{username}：重新連線，續錄第 {part} 段 · Session {session_id}')
                return
            meta_file.write_text(json.dumps({'version':APP_VERSION,'username':username,'session_id':int(session_id),'live_start':rec['live_start'],'started_at':rec['started_at'],'status':'RECORDING','audio_file':m4a_file.name,'source_file':'audio.ts','audio_codec':'AAC','audio_bitrate':str(self.cfg('rec.bitrate')),'audio_channels':int(self.cfg('rec.channels'))},ensure_ascii=False,indent=2),encoding='utf-8')
            self.exp_status_text.appendPlainText(f'@{username}：音訊錄製開始 · Session {session_id}')
        except Exception as e:
            try: self.exp_status_text.appendPlainText(f'@{username}：音訊錄製啟動失敗：{e}')
            except Exception: pass

    def _experiment_convert_recording_sync(self, rec):
        """Runs on a worker thread. Converts audio.ts -> M4A (stream copy)."""
        src=Path(rec.get('ts','')); dst=Path(rec.get('m4a',''))
        if not src.exists(): return
        ff=self._experiment_ffmpeg()
        if not ff: return
        try:
            tmpd=dst.with_name(dst.name+'.part')                                # TK_V0.9.49 先寫 .part、確定好了才改名：關程式時被中斷也不會留下半個 M4A（TS 留著，下次再轉）
            cmd=[ff,'-y','-hide_banner','-loglevel','error','-err_detect','ignore_err','-fflags','+discardcorrupt','-i',str(src),'-vn','-c:a','copy','-movflags','+faststart','-f','ipod',str(tmpd)]
            r=_run_low_io(cmd,timeout=1800,**self._experiment_no_window_kwargs())     # V0.5.53 lowest disk priority
            try:
                if tmpd.exists() and tmpd.stat().st_size>0 and not getattr(QApplication.instance(),'_tlm_closing',False): os.replace(str(tmpd),str(dst))
            except Exception: pass
            # V0.4.59: a live recording always ends mid-packet, so FFmpeg may exit non-zero even though the
            # M4A is complete. MPEG-TS adds ~20-30% overhead, so a good M4A is >= ~55% of the TS size.
            src_size=src.stat().st_size if src.exists() else 0
            ok=(dst.exists() and dst.stat().st_size>0 and (r.returncode==0 or dst.stat().st_size>=src_size*float(self.cfg('rec.min_ratio'))/100.0))
            if ok:
                try: src.unlink()
                except Exception: pass
                meta=session_meta_path(Path(rec['meta']).parent); payload=json.loads(meta.read_text(encoding='utf-8')) if meta.exists() else {}
                files=[f for f in (payload.get('audio_files') or ([payload['audio_file']] if payload.get('audio_file') and (Path(rec['meta']).parent/payload['audio_file']).exists() else [])) if f!=dst.name]+[dst.name]
                payload.update({'version':APP_VERSION,'status':'READY','finished_at':datetime.now().astimezone().isoformat(timespec='seconds'),'audio_file':files[0],'audio_files':files,'source_file_removed':True,'size_bytes':sum((Path(rec['meta']).parent/f).stat().st_size for f in files if (Path(rec['meta']).parent/f).exists())})
                meta.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
                msg=f"@{rec['username']}：M4A 已保存 · AAC 48 kbps · {dst.name}"
                self._lib_auto_publish_later(Path(rec['meta']).parent,'audio')
            else: msg=f"@{rec['username']}：M4A 保存失敗，保留 TS · {src.name}"
        except Exception as e: msg=f"@{rec['username']}：M4A 保存錯誤，保留 TS · {e}"
        self._experiment_status(msg)

    def _experiment_stop_audio(self, username, status):
        """V0.4.51: never wait on FFmpeg in the GUI thread. Stop + convert run on a worker;
        the token is registered immediately so the stop overlay keeps waiting for it."""
        targets=list(self.experiment_recorders.items()) if username is None else [(username,self.experiment_recorders.get(username))]
        for u,rec in targets:
            if not rec: continue
            self.experiment_recorders.pop(u,None)
            token=str(rec.get('ts',''))+'#'+str(time.time())
            self.experiment_audio_conversions.add(token)
            def worker(rec=rec, token=token):
                try:
                    p=rec.get('process')
                    if p:
                        try: p.terminate()
                        except Exception: pass
                        try: p.wait(timeout=5)
                        except Exception:
                            try: p.kill()
                            except Exception: pass
                    rec['status']=status; rec['ended_at']=datetime.now().astimezone().isoformat(timespec='seconds')
                    try:
                        meta=session_meta_path(Path(rec['meta']).parent); payload=json.loads(meta.read_text(encoding='utf-8')) if meta.exists() else {}
                        payload.update({'version':APP_VERSION,'status':status,'ended_at':rec['ended_at']})
                        meta.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
                    except Exception: pass
                    self._experiment_convert_recording_sync(rec)
                finally:
                    self.experiment_audio_conversions.discard(token)
            threading.Thread(target=worker,daemon=True).start()

    def _beta_fade_start(self):
        """V0.5.17 sound on arrival: countdown 3·2·1, then the volume rises 0 → slider value (80 %) over 5 s."""
        self._beta_fade_stop(); self._beta_fade={'t0':time.time(),'target':self.beta_vol.value()}
        t=QTimer(self); t.timeout.connect(self._beta_fade_tick); t.start(150); self._beta_fade_timer=t

    def _beta_fade_stop(self):
        t=getattr(self,'_beta_fade_timer',None)
        if t is not None:
            t.stop(); self._beta_fade_timer=None
        self._beta_fade=None
        ov=getattr(self,'beta_overlay',None)
        if ov is not None and ov.isVisible(): ov.set_state(0.0,0,1.0)
        cb=getattr(self,'beta_fade_cancel',None)
        if cb is not None: cb.hide()

    def _beta_fade_tick(self):
        f=getattr(self,'_beta_fade',None)
        if not f or not self.beta: self._beta_fade_stop(); return
        el=time.time()-f['t0']
        self._beta_fading=True
        try:
            ov=getattr(self,'beta_overlay',None)
            if ov is not None:                      # grey layer: fade in 0.4 s, 3·2·1, speaker turns loud (1.5 s), fade out 0.8 s
                # V0.5.19 no countdown: fade in, the speaker grows louder for 7 s together with the volume, fade out
                if el<7.0: ov.set_state(min(1.0,el/0.5),0,max(0.02,el/7.0))
                elif el<8.0: ov.set_state(1.0-(el-7.0),0,1.0)
                elif ov.isVisible(): ov.set_state(0.0,0,1.0)
                cb=getattr(self,'beta_fade_cancel',None)
                if cb is not None:
                    if el<7.0:
                        if not cb.isVisible():
                            cb.adjustSize(); g=ov.geometry(); cb.move(int(g.center().x()-cb.width()/2),int(g.bottom()-cb.height()-10)); cb.show(); cb.raise_()
                    else: cb.hide()
            if True:
                k=min(1.0,el/10.0); vol=f['target']*k
                if self.beta_mute.isChecked(): self.beta_mute.setChecked(False)
                self.beta_audio.setMuted(False); self.beta_audio.setVolume(vol/100.0)
                self.beta_vol.blockSignals(True); self.beta_vol.setValue(int(round(vol))); self.beta_vol.blockSignals(False)
                self.beta_mute.setText(f'🔊 {int(round(vol))}%' if k<1.0 else '🔊 有聲音')
                if k>=1.0 and el>=8.0: self._beta_fade_stop()
        finally:
            self._beta_fading=False

    def _beta_follow(self, rec):
        b=self.beta; ff=self._experiment_ffmpeg(); flv=str(rec.get('flv',''))
        if not ff or not flv or flv in b['flvs'] or not Path(flv).exists(): return
        b['flvs'].add(flv)
        size=Path(flv).stat().st_size; started=float(rec.get('started_epoch') or time.time())
        rate=max(20*1024.0,float(rec.get('speed') or 0) or size/max(30.0,time.time()-started))
        kf=flv_find_keyframe(flv,max(13,size-rate*30)) or flv_find_keyframe(flv,13)
        if not kf: return
        n=len(b['parts'])+1; d=b['segdir']/f'p{n}'; d.mkdir(parents=True,exist_ok=True)
        part={'n':n,'dir':d,'flv':flv,'base':started-b['live_start'],'rate':rate,'segs':[],'tail':None,'chunks':[],'scan':rec.get('scan'),
              'back_off':kf[0],'back_done':kf[0]<=13,'stop':threading.Event(),'caught':False,'hist':[]}
        b['parts'].append(part)
        part['tail']=self._beta_track(part,'tail',kf,None,follow=True)
        threading.Thread(target=self._beta_backfill,args=(part,),daemon=True).start()

    def _beta_track(self, part, name, kf, end, follow):
        """One FFmpeg turning FLV bytes [kf, end) (or the growing tail) into 2 s HLS pieces under part/name."""
        ff=self._experiment_ffmpeg(); d=part['dir']/name; d.mkdir(parents=True,exist_ok=True)
        cmd=[ff,'-hide_banner','-loglevel','error','-f','flv','-i','pipe:0','-map','0:v:0?','-map','0:a:0?','-c','copy','-copyts',
             '-f','hls','-hls_time',str(self.BETA_SEG),'-hls_list_size','0','-hls_playlist_type','event' if follow else 'vod',
             '-hls_flags','independent_segments+temp_file','-hls_segment_filename',str(d/'s%05d.ts'),str(d/'live.m3u8')]
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,**_no_window_kwargs(low_priority=True))
        self.beta['procs'].append((part['flv'],p))
        tr={'name':name,'dir':d,'t0':kf[1]/1000.0,'start_off':kf[0],'end_off':end,'proc':p,'pl_pos':0,'cum':0.0,'pend':None,'segs':[]}
        threading.Thread(target=flv_feed,args=(part['flv'],kf[0],end,flv_header_for(part['flv'],part.get('scan'),kf[0],kf[1]),p),
                         kwargs={'rate':0 if follow else self.BETA_BACK_RATE,'stop':part['stop'],'follow':follow},daemon=True).start()
        return tr

    def _beta_backfill(self, part):
        """Worker thread: 2-minute chunks going backwards until the start of the file."""
        k=0
        while not part['stop'].is_set() and not part['back_done']:
            end=part['back_off']; k+=1
            kf=flv_find_keyframe(part['flv'],max(13,end-part['rate']*120))
            if not kf or kf[0]>=end: kf=flv_find_keyframe(part['flv'],13)
            if not kf or kf[0]>=end: part['back_done']=True; break
            try: tr=self._beta_track(part,f'c{k:04d}',kf,end,follow=False)
            except Exception: break
            part['chunks'].append(tr)
            while tr['proc'].poll() is None and not part['stop'].is_set(): time.sleep(0.5)
            part['back_off']=kf[0]
            if kf[0]<=13 or part['back_off']<=13: part['back_done']=True

    def _beta_read_track(self, part, tr):
        """Parse the lines added to one track's playlist since last time."""
        try:
            with open(tr['dir']/'live.m3u8','r',encoding='utf-8') as f:
                f.seek(tr['pl_pos']); txt=f.read()
        except Exception: return False
        cut=txt.rfind('\n')
        if cut<0: return False
        tr['pl_pos']+=len(txt[:cut+1].encode('utf-8')); new=False
        for ln in txt[:cut].splitlines():
            ln=ln.strip()
            if ln.startswith('#EXTINF:'):
                try: tr['pend']=float(ln[8:].split(',')[0])
                except Exception: tr['pend']=None
            elif ln and not ln.startswith('#') and tr.get('pend') is not None:
                dur=tr['pend']; t=tr['t0']+tr['cum']
                tr['segs'].append({'name':f"{tr['name']}/{ln}",'t':t,'dur':dur}); tr['cum']+=dur; tr['pend']=None; new=True
        return new

    def _beta_rebuild_part(self, part):
        """All pieces of the part on one live-second timeline (chunks + tail), sorted."""
        segs=[]
        for tr in part['chunks']+([part['tail']] if part['tail'] else []):
            for x in tr['segs']: segs.append({'name':x['name'],'start':part['base']+x['t'],'end':part['base']+x['t']+x['dur'],'dur':x['dur']})
        segs.sort(key=lambda s:s['start'])
        clean=[]
        for s in segs:                                   # drop overlaps at chunk joins
            if clean and s['start']<clean[-1]['end']-0.5: continue
            clean.append(s)
        part['segs']=clean

    def _beta_release(self, folder):
        """The recording of this folder stopped: let go of its FLV so it can be merged / deleted."""
        b=getattr(self,'beta',None)
        if not b: return
        for part in b['parts']:
            if str(Path(part['flv']).parent)==str(Path(folder)): part['stop'].set()
        for flv,p in list(b['procs']):
            if str(Path(flv).parent)==str(Path(folder)):
                try: p.kill()
                except Exception: pass

    def _beta_cur(self):
        b=self.beta
        if not b or not b['mode']: return self._beta_now()
        if b.get('pending'): return float(b['pending']['sec'])
        pos=max(0,self.beta_player.position())/1000.0
        if b['mode']=='live': return b['anchor']+pos
        vod=b['vod']
        if not vod: return self._beta_now()
        for s in reversed(vod['segs']):
            if s['cum']<=pos+0.01: return s['start']+(pos-s['cum'])
        return vod['segs'][0]['start'] if vod['segs'] else 0.0

    def _beta_go_live(self):
        """LIVE = the tail's own growing playlist (starts ~6 s behind real time and keeps following)."""
        b=self.beta
        if not b or not b['parts']: return
        part=b['parts'][-1]; tr=part['tail']
        # V0.5.15 LIVE = the same finished-pieces playlist as looking back, started ~18 s behind real time and
        # re-opened at its end (the player's own "live playlist" mode stalled after a few seconds)
        if tr and part['segs'] and part.get('caught'):
            bs,be=self._beta_buffer()
            if be-bs>=self.BETA_LIVE_BEHIND: self._beta_open_vod(part,max(bs,be-self.BETA_LIVE_BEHIND)); return
        b['mode']=None; b['vod']=None; return
        if not tr or len(tr['segs'])<3+self.BETA_LIVE_LAG or not self._beta_write_live(part): b['mode']=None; b['vod']=None; return
        b['mode']='live'; b['vod']=None
        shown=tr['segs'][:len(tr['segs'])-self.BETA_LIVE_LAG]
        x=shown[max(0,len(shown)-3)]; b['anchor']=part['base']+x['t']      # FFmpeg starts a live playlist 3 pieces from its end
        b['pending']={'off':0.0,'sec':b['anchor'],'tries':0}; b['switch_t']=time.time()
        self.beta_player.setSource(QUrl.fromLocalFile(str(tr['dir']/'lag.m3u8'))); self.beta_player.play()
        self._beta_tables(force=True)

    def _beta_write_live(self, part):
        """A live (EVENT) playlist that lags the real one by BETA_LIVE_LAG pieces; the player keeps re-reading it."""
        tr=part['tail']
        if not tr: return False
        shown=tr['segs'][:max(0,len(tr['segs'])-self.BETA_LIVE_LAG)]
        if len(shown)<3: return False
        if part.get('lag_n')==len(shown) and (tr['dir']/'lag.m3u8').exists(): return True
        lines=['#EXTM3U','#EXT-X-VERSION:6','#EXT-X-TARGETDURATION:5','#EXT-X-MEDIA-SEQUENCE:0','#EXT-X-PLAYLIST-TYPE:EVENT','#EXT-X-INDEPENDENT-SEGMENTS']
        for x in shown: lines+=[f'#EXTINF:{x["dur"]:.6f},',x['name'].split('/',1)[-1]]
        try:
            tmp=tr['dir']/'lag.m3u8.tmp'; tmp.write_text('\n'.join(lines)+'\n',encoding='utf-8'); os.replace(tmp,tr['dir']/'lag.m3u8')
            part['lag_n']=len(shown); return True
        except Exception: return False

    def _beta_seek(self, sec):
        b=self.beta
        if not b: return
        bs,be=self._beta_buffer()
        if be<=bs: self.statusBar().showMessage('回看緩衝準備中，請稍候'); return
        sec=float(sec)
        if sec>=be-self.BETA_SEG*3: self._beta_go_live(); return
        if sec<bs: self.statusBar().showMessage('更早的部分還在往左載入（藍色條），先從目前最早的地方播放')
        sec=max(bs,sec)
        part=next((p for p in b['parts'] if p['segs'] and p['segs'][0]['start']<=sec<=p['segs'][-1]['end']),None) or next((p for p in b['parts'] if p['segs'] and p['segs'][0]['start']>sec),b['parts'][-1])
        self._beta_open_vod(part,sec)

    def _beta_open_vod(self, part, sec):
        """VOD snapshot that STARTS at the piece containing the chosen time (no seek needed)."""
        b=self.beta; b['vodk']+=1
        from bisect import bisect_right
        k=max(0,bisect_right([s['start'] for s in part['segs']],sec)-1)
        lines=['#EXTM3U','#EXT-X-VERSION:3','#EXT-X-TARGETDURATION:4','#EXT-X-PLAYLIST-TYPE:VOD','#EXT-X-MEDIA-SEQUENCE:0']
        segs=[]; cum=0.0
        for s in part['segs'][k:]:
            lines+= [f'#EXTINF:{s["dur"]:.6f},', s['name']]; segs.append(dict(s,cum=cum)); cum+=s['dur']
        lines.append('#EXT-X-ENDLIST')
        path=part['dir']/f'vod_{b["vodk"]}.m3u8'
        try: path.write_text('\n'.join(lines)+'\n',encoding='utf-8')
        except Exception: return
        for old in part['dir'].glob('vod_*.m3u8'):
            if old!=path:
                try: old.unlink()
                except Exception: pass
        b['mode']='vod'; b['vod']={'part':part,'segs':segs,'end':part['segs'][-1]['end']}; b['user_paused']=False
        b['pending']={'off':0.0,'sec':sec,'tries':0}; b['switch_t']=time.time()
        self.beta_player.setSource(QUrl.fromLocalFile(str(path))); self.beta_player.play()
        self._beta_tables(force=True)

    def _beta_media_status(self, st):
        b=self.beta
        if not b: return
        if b.get('pending'): self._beta_apply_pending(); return
        if time.time()-b.get('switch_t',0)<2.5: return
        if st in (QMediaPlayer.MediaStatus.EndOfMedia,QMediaPlayer.MediaStatus.InvalidMedia):
            if b['mode']=='vod' and st==QMediaPlayer.MediaStatus.EndOfMedia:
                cur=b['vod']['end'] if b['vod'] else self._beta_edge()
                self._beta_continue(cur)
            elif b['mode']=='live':
                QTimer.singleShot(2000,lambda: self.beta and self.beta['mode']=='live' and not self.beta.get('pending') and self._beta_go_live())

    def _beta_watchdog(self, tnow):
        """V0.5.16 the picture froze (position not moving while it should play): re-open right there - exactly
        what pressing ⏪10 / 10⏩ by hand did. Pausing yourself is respected."""
        b=self.beta
        if not b or b['mode']!='vod' or b.get('pending') or b.get('user_paused'): b['wd']=None; return
        pos=self.beta_player.position(); wd=b.get('wd')
        if wd is None or wd[0]!=pos: b['wd']=(pos,tnow); return
        if tnow-wd[1]>=1.2 and tnow-b.get('switch_t',0)>=2.5:
            cur=self._beta_cur(); b['wd']=None; b['stalls']=b.get('stalls',0)+1
            if self._beta_edge()-cur<self.BETA_SEG*1.5: cur=max(self._beta_buffer()[0],self._beta_edge()-self.BETA_LIVE_BEHIND)
            part=(b['vod'] or {}).get('part') or b['parts'][-1]
            self._beta_open_vod(part,cur+0.1)

    def _beta_continue(self, cur):
        """End of the opened list: carry on from the same spot with a fresh list (more pieces exist by now)."""
        b=self.beta
        if not b or b['mode']!='vod': return
        part=(b['vod'] or {}).get('part') or (b['parts'][-1] if b['parts'] else None)
        if part is None: return
        if self._beta_edge()-cur<self.BETA_SEG:         # caught up with the newest piece: wait a moment
            QTimer.singleShot(1000,lambda c=cur: self._beta_continue(c)); return
        self._beta_open_vod(part,cur)

    def _beta_apply_pending(self):
        b=self.beta
        if not b or not b.get('pending'): return
        pd=b['pending']; st=self.beta_player.mediaStatus()
        if st not in (QMediaPlayer.MediaStatus.LoadedMedia,QMediaPlayer.MediaStatus.BufferedMedia,QMediaPlayer.MediaStatus.BufferingMedia): return
        b['pending']=None; b['switch_t']=time.time()
        if self.beta_player.playbackState()!=QMediaPlayer.PlaybackState.PlayingState: self.beta_player.play()

    def _beta_tick(self):
        b=self.beta
        if not b: return
        u=b['user']; rec=self.video_recorders.get(u); tnow=time.time()
        if rec and int(rec.get('session_id') or 0)==b['sid'] and str(rec.get('flv')) not in b['flvs']: self._beta_follow(rec)
        for part in b['parts']:                         # an older part stopped growing: stop its tail
            if (not rec or str(rec.get('flv'))!=part['flv']) and part['tail'] and part['tail']['proc'].poll() is None:
                try: sz=Path(part['flv']).stat().st_size
                except Exception: sz=-1
                last=part.get('sz')
                if last and last[0]==sz and tnow-last[1]>20:
                    try: part['tail']['proc'].stdin.close()
                    except Exception: pass
                elif not last or last[0]!=sz: part['sz']=(sz,tnow)
        if b.get('pending'): self._beta_apply_pending()
        if b.get('fade_wait') and b['mode'] and not b.get('pending') and self.beta_player.position()>400 \
                and self.beta_player.playbackState()==QMediaPlayer.PlaybackState.PlayingState:
            b['fade_wait']=False; self._beta_fade_start()          # V0.5.18 the video is playing: now 3·2·1
        self._beta_watchdog(tnow)
        if tnow-b.get('pl_t',0)>=1.0:
            b['pl_t']=tnow
            for part in b['parts']:
                ch=False
                for tr in part['chunks']+([part['tail']] if part['tail'] else []): ch=self._beta_read_track(part,tr) or ch
                tr=part['tail']
                if tr and not part['caught']:
                    h=part['hist']; h.append((tnow,tr['cum'])); part['hist']=[x for x in h if tnow-x[0]<=4.0]; old=part['hist'][0]
                    part['caught']=len(tr['segs'])>=3 and tnow-old[0]>=3.0 and (tr['cum']-old[1])<=(tnow-old[0])*1.6+2
                if ch and part['caught'] and tr and tr['segs']:        # anchor the timeline to the real clock
                    try:
                        real_end=(part['dir']/tr['segs'][-1]['name']).stat().st_mtime-b['live_start']
                        shift=real_end-(part['base']+tr['segs'][-1]['t']+tr['segs'][-1]['dur'])
                        if abs(shift)>3: part['base']+=shift
                    except Exception: pass
                if ch: self._beta_rebuild_part(part)
                if ch and part['tail'] and part['tail']['segs']: self._beta_write_live(part)
        if b['mode'] is None and b['parts'] and b['parts'][-1].get('caught'): self._beta_go_live()
        src=self.beta_player.source().toLocalFile()
        if b['mode']=='live' and b['parts'] and src and b['parts'][-1]['tail'] and Path(src).parent!=b['parts'][-1]['tail']['dir'] and b['parts'][-1].get('caught'):
            self._beta_go_live()                        # a new recording part started while watching LIVE
        bs,be=self._beta_buffer(); now=self._beta_now(); cur=self._beta_cur()
        self.beta_timeline.set_state(now,bs,be,cur)
        behind=max(0.0,now-cur); at_live=b['mode']=='live' or (b['mode']=='vod' and behind<=self.BETA_LIVE_BEHIND+20)
        self.beta_live_btn.setText('● LIVE' if at_live else f'⟳ 回到 LIVE（落後 {self._experiment_hms(behind)}）')
        self.beta_live_btn.setStyleSheet('QPushButton{background:#d6283c;color:white;font-weight:800;}' if at_live else '')
        self.beta_pos.setText(f'時間軸：{self._experiment_hms(cur)} / {self._experiment_hms(now)} · 實際 {datetime.fromtimestamp(b["live_start"]+cur).strftime("%H:%M:%S")} · 晚 {int(behind)} 秒')
        last=b['parts'][-1] if b['parts'] else None
        if last is None or not last.get('caught'): st='準備 LIVE 畫面中（先讀最近 30 秒）…'
        elif not last['back_done']: st=f'可回看 {self._experiment_hms(be-bs)} · 正在往左（更早）載入…'
        else: st=f'整場可回看 {self._experiment_hms(be-bs)}'
        self.beta_state.setText(st+(' · 錄影持續中' if rec else ' · 錄影已結束（仍可回看）'))
        if tnow-b['db_t']>=1.5: self._beta_pull_db()
        self._beta_tables(cur=cur)

    def _beta_pull_db(self):
        """TK_V0.8.34.038 讀資料庫＋整理全部事件改在背景（以前每 1.5 秒在畫面執行緒整場重算，留言多時畫面幾乎一直卡）；一次只跑一個."""
        b=self.beta
        if not b or b.get('db_busy'): return
        b['db_busy']=True; b['db_t']=time.time()
        def work():
            try: res=self._beta_pull_compute(b)
            except Exception: res=None
            def ui(res=res):
                b['db_busy']=False
                if res is None or getattr(self,'beta',None) is not b: return
                try: self._beta_pull_apply(b,res)
                except Exception: self._ui_error('beta pull apply')
            try: self._ui_call.emit(ui)
            except Exception: b['db_busy']=False
        threading.Thread(target=work,name='TikLiveBetaPull',daemon=True).start()

    def _beta_pull_compute(self, b):
        """背景：新事件接到 b['ev'] 後，算好表格（字串 tuple）、累計數字、圖表資料。沒有新事件回 None."""
        con=None; changed=False
        q={'chat':'SELECT id,ts,live_sec,username,nickname,comment FROM comments',
           'gift':'SELECT id,ts,live_sec,username,nickname,gift_name,count,diamonds FROM gifts',
           'join':'SELECT id,ts,live_sec,username,nickname FROM joins',
           'like':'SELECT id,ts,live_sec,username,nickname,count,room_total FROM likes',
           'share':'SELECT id,ts,live_sec,username,nickname FROM shares',
           'follow':'SELECT id,ts,live_sec,username,nickname FROM follows',
           'vs':'SELECT id,ts,live_sec,viewers,total_viewers FROM viewer_samples',
           'song':'SELECT id,ts,live_sec,username,nickname,song FROM songs'}
        EW=b.get('evw')                                                         # 背景自己的一份（畫面看的 b['ev'] 只在畫面執行緒整份換掉，不會看到排序到一半的清單）
        if EW is None: EW=b['evw']={k:list(v) for k,v in b['ev'].items()}
        try:
            con=sqlite3.connect(DB_PATH,timeout=1); con.execute('PRAGMA busy_timeout=500')
            for key,sql in q.items():
                last=b['last_id'].get(key,0)
                try: rows=con.execute(sql+' WHERE session_id=? AND id>? ORDER BY id',(b['sid'],last)).fetchall()
                except Exception: rows=[]
                if not rows: continue
                b['last_id'][key]=rows[-1][0]; changed=True
                for r in rows:
                    live=float(r[2]) if r[2] is not None else (float(r[1] or 0)-b['live_start'])
                    if key=='join':
                        k=str(r[3] or r[4] or ''); b['join_n'][k]=b['join_n'].get(k,0)+1
                        EW[key].append((live,r,b['join_n'][k]))
                    else: EW.setdefault(key,[]).append((live,r,None))
                EW[key].sort(key=lambda x:x[0])
        except Exception: pass
        finally:
            if con:
                try: con.close()
                except Exception: pass
        if not changed and not b.pop('evw_dirty', False): return None
        b['evw_dirty']=True                                                     # 下面算到一半出錯：下次照樣重算（不會停在舊的）
        ev={k:list(v) for k,v in EW.items()}; S=lambda r: tuple(str(x) for x in r)
        R={'chat':[S([fmt_real_sec(r[1]),r[4] or r[3] or '',r[5] or '']) for _l,r,_n in ev['chat']],
           'gift':[S([fmt_real_sec(r[1]),r[4] or r[3] or '',f'{r[5] or ""} × {int(r[6] or 1)}',r[7] if r[7] is not None else '—']) for _l,r,_n in ev['gift']],
           'join':[S([fmt_real_sec(r[1]),r[4] or r[3] or '',str(n)]) for _l,r,n in ev['join']],
           'song':[S([fmt_real_sec(r[1]),r[4] or r[3] or '',r[5] or '']) for _l,r,_n in ev.get('song',[])]}
        times={k:[x[0] for x in ev.get(k,[])] for k in ('chat','gift','join','song')}
        # V0.5.12 precomputed running totals: the cards only need a bisect per update (no loops over all events)
        pre={k:[x[0] for x in ev[k]] for k in ev}
        acc=0; dia=[]
        for _l,r,_n in ev['gift']: acc+=int(r[7] or 0); dia.append(acc)
        acc=0; mx=0; lks=[]
        for _l,r,_n in ev['like']: acc+=int(r[5] or 1); mx=max(mx,int(r[6] or 0)); lks.append(mx or acc)
        acc=0; rep=[]
        for _l,_r,k in ev['join']: acc+=1 if (k or 0)>1 else 0; rep.append(acc)
        mx=0; mt=0; peak=[]; tot=[]
        for _l,r,_n in ev['vs']: mx=max(mx,int(r[3] or 0)); mt=max(mt,int(r[4] or 0)); peak.append(mx); tot.append(mt)
        seen=set(); merged=sorted(((x[0],str(x[1][3] or '')) for k in ('chat','gift','join','like') for x in ev[k]),key=lambda y:y[0]); uq_t=[]; uq_n=[]
        for t,uu in merged:
            if uu and uu not in seen: seen.add(uu); uq_t.append(t); uq_n.append(len(seen))
        b.pop('evw_dirty', None)
        return {'ev':ev,'rows':R,'times':times,'pre':{'t':pre,'dia':dia,'likes':lks,'rep':rep,'peak':peak,'tot':tot,'uq_t':uq_t,'uq_n':uq_n},
                'vs':[(float(r[1] or 0),int(r[3] or 0)) for _l,r,_n in ev['vs']],
                'ov':{'comment':[float(r[1] or 0) for _l,r,_n in ev['chat']],'join':[float(r[1] or 0) for _l,r,_n in ev['join']],
                      'gift':[(float(r[1] or 0),int(r[7] or 0)) for _l,r,_n in ev['gift']],'like':[(float(r[1] or 0),int(r[5] or 1)) for _l,r,_n in ev['like']]}}

    def _beta_pull_apply(self, b, res):
        b['ev']=res['ev']; b['pre']=res['pre']; R=res['rows']
        self.beta_chat.model.replace_rows(R['chat'],prepared=True)
        self.beta_gift.model.replace_rows(R['gift'],prepared=True)
        self.beta_join.model.replace_rows(R['join'],prepared=True)
        if hasattr(self,'beta_song'): self.beta_song.model.replace_rows(R['song'],prepared=True)
        for key in ('chat','gift','join','song'):
            t={'chat':self.beta_chat,'gift':self.beta_gift,'join':self.beta_join,'song':getattr(self,'beta_song',None)}[key]
            if t is None: continue
            old=self.beta_table_events.get(key,{})
            self.beta_table_events[key]={'times':res['times'][key],'view':t.view,'follow':old.get('follow',True),'target':None}
        b['pre']=res['pre']
        self.beta_chart.set_samples(res['vs'])
        ov=self.beta_chart_ov
        for k_,v_ in res['ov'].items(): ov[k_][:]=v_
        self.beta_chart.update(); b['card_t']=-1; b['like_n']=-1

    def _beta_apply_hist_layout(self):
        """V0.6.53 LIVE 時移用跟「歷史回放」一模一樣的版面（你在歷史回放用 ✎ 編輯版面 調好的位置、大小、12 格排法），隨視窗縮放。"""
        cv=getattr(self,'beta_canvas',None); dc=getattr(self,'dash_canvas',None)
        if cv is None or dc is None: return
        try:
            st=dc.profile_state('history'); geo=st.get('geo') or {}
            g={k:QRect(int(v[0]),int(v[1]),max(40,int(v[2])),max(30,int(v[3]))) for k,v in geo.items() if k in cv.items and len(v)==4}
            if len(g)<6: return
            for k in cv.items:
                if k not in g and k in cv.geo: g[k]=QRect(cv.geo[k])
            size=st.get('size') or (max(r.right() for r in g.values())+1,max(r.bottom() for r in g.values())+1)
            cv.geo={k:QRect(r) for k,r in g.items()}; cv._resolved=True
            cv.set_locked(True,ref_size=(int(size[0]),int(size[1]))); cv._scale_to_window()
        except Exception: self._ui_error('beta layout')

    def _beta_tables(self, cur, force):
        b=self.beta
        if not b: return
        if cur is None: cur=self._beta_cur()
        from bisect import bisect_right
        pre=b.get('pre')
        if pre and (int(cur)!=b['card_t'] or force):
            b['card_t']=int(cur); T=pre['t']; n={k:bisect_right(T[k],cur) for k in T}
            pick=lambda arr,i: arr[i-1] if i>0 else 0
            vs=b['ev']['vs']; nv=n['vs']; nu=bisect_right(pre['uq_t'],cur)
            vals={'live':self._experiment_hms(cur),'viewers':f'{int(vs[nv-1][1][3] or 0):,}' if nv else '0','total_viewers':f'{pick(pre["tot"],nv):,}',
                  'peak':f'{pick(pre["peak"],nv):,}','unique_observed':f'{pick(pre["uq_n"],nu):,}','comments':f'{n["chat"]:,}','gifts':f'{n["gift"]:,}',
                  'diamonds':f'{pick(pre["dia"],n["gift"]):,}','repeat':f'{pick(pre["rep"],n["join"]):,}','likes':f'{pick(pre["likes"],n["like"]):,}',
                  'shares':f'{n["share"]:,}','follows':f'{n["follow"]:,}'}
            for k,v in vals.items(): self.beta_cards[k].setText(v)
            if n['like']!=b.get('like_n') or force:           # 點讚 per person up to the playback time
                b['like_n']=n['like']; tot={}; nick={}
                for _l,r,_n in b['ev']['like'][:n['like']]:
                    k=str(r[3] or r[4] or ''); tot[k]=tot.get(k,0)+int(r[5] or 1); nick[k]=r[4] or r[3] or ''
                self.beta_like.model.replace_rows([[nick[k],f'{v:,}'] for k,v in sorted(tot.items(),key=lambda kv:-kv[1])])
        self._beta_dividers(cur,force)

    def _beta_dividers(self, sec, force):
        """Same rule as 歷史回放: the 目前時間 bar covers the first future event on the second-to-last visible row."""
        from bisect import bisect_left
        self._beta_autoscroll=True
        try:
            for key,info in self.beta_table_events.items():
                view=info['view']; times=info['times']
                if force: info['follow']=True
                idx=bisect_left(times,float(sec)) if times else 0
                proxy=view.model(); sm=proxy.sourceModel()
                r=max(0,min(sm.rowCount()-1,idx)); pi=proxy.mapFromSource(sm.index(r,0)); target=pi.row() if pi.isValid() else r
                moved=force or target!=info.get('target'); info['target']=target
                if info.get('follow',True) and moved:
                    rh=max(18,int(view.verticalHeader().defaultSectionSize())); nvis=max(3,view.viewport().height()//rh)
                    sb=view.verticalScrollBar(); sb.setValue(min(sb.maximum(),max(0,target-(nvis-2))))
                ov=self.beta_dividers.get(key)
                if ov is not None:
                    ov.setText(f'──── 目前時間 {datetime.fromtimestamp(self.beta["live_start"]+float(sec)).strftime("%H:%M:%S")} · {self._experiment_hms(float(sec))} ────')
                    self._beta_place_divider(view,ov,target)
        finally:
            self._beta_autoscroll=False

    def _beta_place_divider(self, view, ov, prow):
        try:
            rh=max(18,int(view.verticalHeader().defaultSectionSize())); ov._prow=prow
            y=view.rowViewportPosition(prow) if prow is not None and prow>=0 else -1; h=view.rowHeight(prow) or rh
            if y<0 or y+h>view.viewport().height(): ov.hide(); return
            ov.setGeometry(4,y,max(120,view.viewport().width()-8),h); ov.show(); ov.raise_()
        except Exception: pass

    def _beta_user_scrolled(self, view):
        if getattr(self,'_beta_autoscroll',False) or not getattr(self,'beta',None): return
        info=self.beta_table_events.get(str(view.property('beta_key') or ''))
        if not info or info.get('target') is None: return
        t=info['target']; y=view.rowViewportPosition(t); h=view.rowHeight(t) or 18
        info['follow']=y>=0 and y+h<=view.viewport().height()
        ov=self.beta_dividers.get(str(view.property('beta_key')))
        if ov is not None: self._beta_place_divider(view,ov,t)

    def _beta_row_menu(self, view, pos):
        b=self.beta
        if not b: return
        idx=view.indexAt(pos)
        if not idx.isValid(): return
        key=str(view.property('beta_key') or ''); ev=b['ev'].get(key,[])
        try: r=view.model().mapToSource(idx).row()
        except Exception: r=idx.row()
        if not (0<=r<len(ev)): return
        live=ev[r][0]; m=QMenu(self)
        a_go=m.addAction(f'⏩ 跳到這個時間　{datetime.fromtimestamp(b["live_start"]+live).strftime("%H:%M:%S")}（直播 {self._experiment_hms(live)}）')
        a_pre=m.addAction('⏪ 跳到前 10 秒並播放')
        ch=m.exec(view.viewport().mapToGlobal(pos))
        if ch is a_go: self._beta_seek(live)
        elif ch is a_pre: self._beta_seek(live-10)

    def _experiment_save_timeline(self, status):
        try:
            self.experiment_audio_root.mkdir(parents=True,exist_ok=True)
            marker=self.experiment_audio_root/'README.txt'
            if not marker.exists() and self.experiment_audio_root.name!='_錄音中':
                marker.write_text('V0.4.46 音訊實驗：直播期間只錄音、不提供時移回放；下播或停止監控後保存 AAC 48 kbps M4A。SQLite 文字資料與音檔分開保存，音檔遺失不影響歷史文字時間軸。',encoding='utf-8')
        except Exception: pass

    def _experiment_refresh_tables(self, force):
        """Live list of running recorders + recently finished files (only while the page is shown)."""
        if not hasattr(self,'exp_active'): return
        now=time.time()
        if not force and (self.pages.currentIndex()!=12 or now-self._exp_last_table<2.0): return
        self._exp_last_table=now
        rows=[]
        users=sorted(set(self.experiment_recorders)|set(getattr(self,'video_recorders',{})), key=str.casefold)
        for u in users:
            rec=self.experiment_recorders.get(u)
            if rec is None:      # video only (audio turned off)
                rows.append([self.streamer_names.get(u,u),'@'+u,f"{int(self.video_recorders[u].get('session_id') or 0):05d}",'','','','— 未錄音訊']+self._video_state_cells(u)); continue
            bs_=rec.get('_bgsz'); stale_=False                                  # TK_V0.8.34.040 用背景量好的大小
            if bs_ is not None: size=bs_[1]; stale_=now-bs_[0]>20
            else:
                ts=Path(rec.get('ts','')); size=ts.stat().st_size if ts.exists() else 0
            try: started=datetime.fromisoformat(rec.get('started_at')).timestamp()
            except Exception: started=now
            p=rec.get('process'); alive=(p is not None and p.poll() is None)
            prev=self._exp_sizes.get(u); self._exp_sizes[u]=(size, prev[1] if prev and prev[0]==size else now)
            still_for=now-self._exp_sizes[u][1]
            if not alive: state='⚠ 錄音程序已結束（等待下播轉檔）'
            elif size==0 and now-started>30: state='⚠ 沒有收到音訊'
            elif still_for>30 and not stale_: state=f'⚠ 檔案 {int(still_for)} 秒沒有增加'
            else: state='● 錄音中'
            rows.append([self.streamer_names.get(u,u),'@'+u,f"{int(rec.get('session_id') or 0):05d}",datetime.fromtimestamp(started).strftime('%H:%M:%S'),fmt_elapsed(now-started),self._fmt_bytes(size),state]+self._video_state_cells(u))
        self.exp_active.model.replace_rows(rows)
        n=len(self.experiment_recorders); bad=sum(1 for r in rows if str(r[6]).startswith('⚠'))
        nv=sum(1 for r in self.video_recorders.values() if r.get('process') is not None and r['process'].poll() is None)
        vtxt=(f' · 錄影中 {nv} 路' if self.cfg('rec.video') else ' · 錄影未開啟')
        self.exp_live_state.setText(((f'錄音中 · {n} 路' + (f' · ⚠ {bad} 路需注意' if bad else '')) if n else '目前沒有錄音')+vtxt)
        if hasattr(self,'exp_video_state'):
            if not self.cfg('rec.video'): self.exp_video_state.setText('錄影：未開啟（設定 → 錄音 →「開播自動錄影」）')
            else:
                try: free=shutil.disk_usage(str(self.video_root() if self.video_root().exists() else self.video_root().anchor or '.')).free/1024**3; ftxt=f' · 剩餘 {free:,.0f} GB'
                except Exception: ftxt=''
                q=_merge_queue(); na_=sum(1 for x_ in _mq_act_t(q) if x_); qtxt=(f' · 轉 MP4：{f"{na_} 部進行中" if na_ else "無進行中"}' + (f'、{len(q["waiting"])} 部排隊' if q['waiting'] else '')) if (na_ or q['waiting']) else ''
                self.exp_video_state.setText(f'錄影：開啟 · {dict(VIDEO_QUALITIES).get(self.cfg("rec.video_quality"),"")} · 錄影下載合計 {fmt_rate(getattr(self,"_net_video_rate",0))}{qtxt} · {self.video_root()}{ftxt}')
        if force or now-self._exp_last_done>=10: self._experiment_refresh_done(); self._exp_last_done=now     # TK_V0.8.34.021 完成清單改在背景算（_experiment_refresh_done 自己最多 20 秒重算一次），這裡只是把結果放上去

    def _experiment_scan_dirs(self, limit):
        def sid(d):
            m=re.match(r'session_(\d+)_',d.name); return int(m.group(1)) if m else 0
        dirs=sorted((d for r0 in self._audio_roots() if r0.exists() for d in r0.iterdir() if d.is_dir() and d.name.startswith('session_')),key=sid,reverse=True)
        return dirs[:limit] if limit else dirs

    def _experiment_refresh_done(self):
        """TK_V0.8.34.021 「錄完的」清單：在背景算（要掃錄音資料夾、影片庫，E 很忙時要好幾秒），畫面只放上次算好的；最多 20 秒重算一次."""
        c=self.__dict__.setdefault('_expdone_c',{'t':0,'rows':None,'run':False})
        if c['rows'] is not None:
            try: self.exp_done.model.replace_rows(c['rows'])
            except Exception: pass
        if c['run'] or time.time()-c['t']<20: return
        c['run']=True; active={str(Path(r.get('dir',''))) for r in self.experiment_recorders.values()}
        def work():
            try:
                rows=self._experiment_done_rows(active); c['rows']=rows
                self._ui_call.emit(lambda r=rows: self.exp_done.model.replace_rows(r))
            except Exception: pass
            finally: c['t']=time.time(); c['run']=False
        threading.Thread(target=work,name='TikLiveExpDone',daemon=True).start()

    def _experiment_done_rows(self, active):
        rows=[]
        try:                                                                    # TK_V0.8.34.019 掃影片庫（這裡已經在背景執行緒）
            c_=self.__dict__.get('_vidx_c') or {}
            vids=self._video_index_cached() if c_.get('t') else self._video_index()
        except Exception: vids={}
        for d in self._experiment_scan_dirs(40):
            if str(d) in active: continue
            meta={}
            try: meta=json.loads(session_meta_path(d).read_text(encoding='utf-8'))
            except Exception: pass
            u=str(meta.get('username') or '')
            m4a=sorted(f for f in d.glob('*.m4a') if '.gain150' not in f.name); tss=[t for t in d.glob('audio*.ts') if t.stat().st_size>0]; ts=tss[0] if tss else d/'audio.ts'; mp3=d/'audio.mp3'
            if m4a: size=sum(f.stat().st_size for f in m4a); when=max(f.stat().st_mtime for f in m4a); state='✔ 已保存 M4A' + (f'（{len(m4a)} 段，中途斷線續錄）' if len(m4a)>1 else '') + ('（另有 TS 未清除，可按修復）' if tss else '')
            elif mp3.exists(): size=mp3.stat().st_size; when=mp3.stat().st_mtime; state='✔ 已保存（舊版 MP3）'
            elif ts.exists() and ts.stat().st_size>0: size=ts.stat().st_size; when=ts.stat().st_mtime; state='⚠ 只有 TS，尚未轉成 M4A（可按修復）'
            else: size=0; mp=session_meta_path(d); when=mp.stat().st_mtime if mp.exists() else 0; state='✖ 沒有錄到音訊'
            try: sid_txt=f"{int(meta.get('session_id')):05d}"
            except Exception: sid_txt=str(meta.get('session_id',''))
            try: mp4,flv=vids.get(int(meta.get('session_id')),(0,0))
            except Exception: mp4,flv=0,0
            vtxt=(f'✔ MP4 {self._fmt_bytes(mp4)}' if mp4 else ('⚠ 只有 FLV '+self._fmt_bytes(flv) if flv else '— 無影片'))
            try:
                pre=f"session_{int(meta.get('session_id'))}_"; q=_merge_queue()
                if any(x_ and Path(x_).name.startswith(pre) for x_ in _mq_act_t(q)): vtxt='⏳ 轉成 MP4 中…' + (f'（FLV {self._fmt_bytes(flv)}）' if flv else '')
                else:
                    pos=next((i+1 for i,f in enumerate(q['waiting']) if Path(f).name.startswith(pre)),0)
                    if pos: vtxt=f'⏸ 排隊轉檔（第 {pos} 位）' + (f'（FLV {self._fmt_bytes(flv)}）' if flv else '')
            except Exception: pass
            rows.append([self.streamer_names.get(u,u),'@'+u if u else '',sid_txt,datetime.fromtimestamp(when).strftime('%m-%d %H:%M') if when else '',self._fmt_bytes(size),state,vtxt])
        try:                                                  # V0.5.34 organized recordings (暱稱_開播時間 in TikLiveMonitor_Video)
            have={r[2] for r in rows}; lroot=self._lib_root(); extra=[]
            for sid,kinds in sorted(self._lib_index().items(),key=lambda kv:-int(kv[0]))[:40+len(have)]:   # 只取最新的（最後只留 40 列）
                sid_txt=f'{int(sid):05d}'
                if sid_txt in have: continue
                files=self._lib_audio_files(sid)
                p=(files[0][1] if files else (kinds.get('video') or [(None,{})])[0][1])
                u=str(p.get('username') or '')
                size=sum(f.stat().st_size for f,_ in files); when=max([f.stat().st_mtime for f,_ in files]+[0])
                mp4,flv=vids.get(int(sid),(0,0))
                if not when:
                    try: when=max((lroot/str(x.get('file'))).stat().st_mtime for _j,pp in kinds.get('video',[]) for x in pp.get('parts',[]) if x.get('file') and (lroot/str(x.get('file'))).exists())
                    except Exception: when=0
                state=('✔ 已保存 M4A（已整理）' if files else '— 無音訊')
                extra.append([self.streamer_names.get(u,u),'@'+u if u else '',sid_txt,datetime.fromtimestamp(when).strftime('%m-%d %H:%M') if when else '',self._fmt_bytes(size),state,(f'✔ MP4 {self._fmt_bytes(mp4)}' if mp4 else '— 無影片')])
            rows=sorted(rows+extra,key=lambda r:r[2],reverse=True)[:40]
        except Exception: pass
        return rows

    def _experiment_repair_orphans(self):
        """Convert leftover audio.ts of finished sessions (never touches running recorders)."""
        active={str(Path(r.get('dir',''))) for r in self.experiment_recorders.values()}
        todo=[]
        for d in self._experiment_scan_dirs(0):
            if str(d) in active: continue
            meta={}
            try: meta=json.loads(session_meta_path(d).read_text(encoding='utf-8'))
            except Exception: pass
            for ts in sorted(d.glob('audio*.ts')):
                if ts.stat().st_size==0: continue
                m=re.fullmatch(r'audio_p(\d+)\.ts',ts.name)
                m4a=d/(f'{d.name}_p{m.group(1)}.m4a' if m else d.name+'.m4a')
                todo.append({'username':str(meta.get('username') or d.name),'ts':ts,'m4a':m4a,'meta':session_meta_path(d),'dir':d})
        if not todo:
            QMessageBox.information(self,'修復未完成音檔','沒有需要修復的音檔。'); return
        if QMessageBox.question(self,'修復未完成音檔',f'找到 {len(todo)} 個已下播但尚未轉成 M4A 的錄音，要現在轉換嗎？\n\n錄音中的直播不會受影響。')!=QMessageBox.Yes: return
        self.exp_repair_btn.setEnabled(False)
        def worker():
            for rec in todo: self._experiment_convert_recording_sync(rec)
            self._ui_call.emit(lambda: (self.exp_repair_btn.setEnabled(True), self._experiment_refresh_done(), self.exp_status_text.appendPlainText(f'修復完成：處理 {len(todo)} 個錄音')))
        threading.Thread(target=worker,daemon=True).start()

    def _kit_grid(self):
        """V1.4.66 🗂 九宮格總控台（使用者 12/14）：左中右＝1060／3060／4080，上中下＝排隊／正在做／送出.
        只讀，背景執行緒呼叫；3060 的資料用 30 秒快取的 ping（不多連）."""
        now = time.time(); out = {'ok': True, 'now': round(now), 'cols': []}
        sm = (getattr(self, 'sysmon', None).data or {}) if getattr(self, 'sysmon', None) else {}
        def gmax(G): return round(max([float(g.get('use') or 0) for g in (G or [])] or [0]))
        # ── 1060（這台）
        try: live = sum(1 for u in self.engines if self.engine_status.get(u) == 'LIVE')
        except Exception: live = 0
        S = self.__dict__.get('_hlp_s') or {}; JS = self._jh_S() if hasattr(self, '_jh_S') else {}
        try: nq = len(self._jh_cands())
        except Exception: nq = 0
        try: nai = len(self._hlp_ai_cands(True))
        except Exception: nai = 0
        I = self._hlp_ping() if self._hlp_base() else None
        jobs3 = list((I or {}).get('jobs') or [])
        def sp(j):
            try:
                m = float(j.get('min') or 0) * 60 if j.get('k') == 'stt' else float(j.get('dur') or 0); s_ = float(j.get('sec') or 0); p_ = float(j.get('pct') or 0) / 100   # V1.4.68 AI／看動作用影片長度算倍速
                return round(m * p_ / s_, 1) if m and s_ > 5 and p_ > 0.02 else None
            except Exception: return None
        KN = {'stt': '📝 字幕', 'jh': '💃 看動作', 'ai': '🤖 AI 跳舞', 'ffmpeg': '🎞 轉檔'}
        c1 = {'pc': '1060', 'dg': '1', 'col': '#45d483', 'name': '24/7 錄影（這台）', 'cpu': sm.get('cpu'), 'ram': sm.get('ram'), 'gpu': gmax(sm.get('gpus')) if sm.get('gpus') else None,
              'cap': None, 'capnote': '錄影優先，有自己的保護',
              'q': [{'t': '💃 精華等著看', 'n': nq, 'to': '3060'}, {'t': '🤖 舊場次等 AI 補', 'n': nai, 'to': '3060'}, {'t': '▶ YouTube 舊場次等補', 'n': S.get('ai_ytq'), 'to': '3060', 'note': '還沒正式大量跑'}],
              'run': [{'t': '🔴 錄影中', 'n': live}] + ([{'t': '💃 ' + str(JS.get('cur'))}] if JS.get('cur') else []) + ([{'t': str(S.get('ai_cur'))}] if S.get('ai_cur') else []),
              'out': [{'t': f"{KN.get(j.get('k'), j.get('k'))} → 3060", 'pct': j.get('pct'), 'st': j.get('st')} for j in jobs3 if j.get('st') == 'wait'][:6]}
        out['cols'].append(c1)
        # ── 3060
        if I:
            u = I.get('use') or {}; ce = I.get('cap_eff') or [I.get('cap'), '']
            c3 = {'pc': '3060', 'dg': '3', 'col': '#ff9f43', 'name': 'TikLive 幫手＋SortCut', 'cpu': u.get('cpu_all'), 'ram': u.get('ram_all'), 'gpu': u.get('gpu_all'),
                  'cap': (ce[0] if isinstance(ce, (list, tuple)) else ce), 'capnote': (ce[1] if isinstance(ce, (list, tuple)) and len(ce) > 1 else '') or '', 'capset': True, 'ai': (I.get('ai') or {}).get('ver'),
                  'q': [{'t': f"{KN.get(j.get('k'), j.get('k'))} 排隊", 'from': '1060'} for j in jobs3 if j.get('st') == 'wait'][:6],
                  'run': [{'t': f"{KN.get(j.get('k'), j.get('k'))}", 'pct': j.get('pct'), 'x': sp(j), 'sec': j.get('sec'), 'from': '1060'} for j in jobs3 if j.get('st') == 'run'] + [{'t': '🗂 SortCut', 'note': '等 SortCut 提供狀態（見試算表對接分頁）'}],
                  'out': [{'t': '結果 → 1060（剪片段、放進精彩）'}] if any(j.get('st') == 'run' for j in jobs3) else []}
        else:
            c3 = {'pc': '3060', 'dg': '3', 'col': '#ff9f43', 'name': 'TikLive 幫手＋SortCut', 'off': True, 'msg': '沒回應（睡著／關機）' if self._hlp_base() else '還沒設定幫手電腦', 'q': [], 'run': [], 'out': []}
        out['cols'].append(c3)
        # ── SortCut（V1.4.75 接上 SortCut V0.7.94 的狀態）
        try: SC = self._sc_status()
        except Exception: SC = {}
        def scj(s):
            R_ = []
            for j in (s.get('jobs') or [])[:8]:
                R_.append({'t': f"🗂 {j.get('what') or j.get('app') or 'SortCut'}", 'n': j.get('left'), 'pct': j.get('pct'), 'x': j.get('x'), 'from': j.get('from'), 'to': j.get('to')})
            return R_
        s3 = SC.get('3060')
        if s3:
            c3['run'] = [x for x in c3['run'] if not str(x.get('t', '')).startswith('🗂 SortCut')] + scj(s3)
            q_ = s3.get('queue') or {}
            if q_.get('todo'): c3['q'].append({'t': '🗂 SortCut 舊檔等轉 480p', 'n': q_.get('todo'), 'to': '4080'})
            if q_.get('ready480'): c3['out'].append({'t': '🗂 480p 等送 4080', 'n': q_.get('ready480'), 'to': '4080'})
            if c3.get('off'):
                y = s3.get('sys') or {}; c3.update({'off': False, 'cpu': y.get('cpu'), 'ram': y.get('ram'), 'gpu': y.get('gpu'), 'msg': ''})
        elif not c3.get('off'):
            c3['run'] = [x for x in c3['run'] if not str(x.get('t', '')).startswith('🗂 SortCut')] + [{'t': '🗂 SortCut', 'note': '沒開或還沒更新到 V0.7.94'}]
        s4 = SC.get('4080')
        if s4:
            y = s4.get('sys') or {}; sh = s4.get('shared') or {}
            out['cols'].append({'pc': '4080', 'dg': '4', 'col': '#a78bfa', 'name': '公司（SortCut AI）', 'cpu': y.get('cpu'), 'ram': y.get('ram'), 'gpu': y.get('gpu'),
                                'cap': sh.get('total'), 'capnote': f"SortCut {s4.get('ver') or ''} · {s4.get('msg') or ''}".strip(' ·'),
                                'q': [{'t': '🗂 等 AI 分析', 'n': (s4.get('queue') or {}).get('todo')}] if (s4.get('queue') or {}).get('todo') else [],
                                'run': scj(s4), 'out': [{'t': '文字結果 → 3060（剪片段）'}] if s4.get('jobs') else []})
        else:
            out['cols'].append({'pc': '4080', 'dg': '4', 'col': '#a78bfa', 'name': '公司（外網約 12 MB/s）', 'off': True, 'msg': '連不到（關機、SortCut 沒開或還沒更新到 V0.7.94）', 'q': [], 'run': [], 'out': []})
        H2 = _side_module('hlp2').pub(self)                                      # V1.5.46 🤝🤝 4080 也是 TikLive 幫手
        if H2['url'] and H2['on'] and H2['awake']:
            c4 = out['cols'][-1]; c4.update({'off': False, 'msg': '', 'name': c4['name'] if s4 else 'TikLive 幫手'})
            c4['q'] += [{'t': f"{KN.get(j.get('k'), j.get('k'))} 排隊", 'from': '1060'} for j in H2['jobs'] if j.get('st') == 'wait'][:6]
            c4['run'] = [{'t': f"{KN.get(j.get('k'), j.get('k'))}", 'pct': j.get('pct'), 'x': sp(j), 'sec': j.get('sec'), 'from': '1060'} for j in H2['jobs'] if j.get('st') == 'run'] + list(c4['run'])
        # 塞車：3060 排隊 ≥3 → 1060 先別急著傳（各線本來就一次只傳一個）
        nw = sum(1 for j in jobs3 if j.get('st') == 'wait')
        out['jam'] = (f'3060 還有 {nw} 個在排隊：1060 先不急著傳（一次只送一個，等它消化）' if nw >= 3 else '')
        return out

    def _kit_cap(self, pc, v):
        if str(pc) == '3060' and self._hlp_base() and not self._hlp_role():
            try: return self._hlp_http('helper/capset', data={'cap': int(v)}, timeout=10) or {'ok': False}
            except Exception as ex: return {'ok': False, 'message': self._hlp_err_text(ex)}
        return {'ok': False, 'message': '這台不能從這裡調'}
