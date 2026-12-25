"""V1.5.36 主程式瘦身：常用句、關鍵字。
從 app.py 的 MainWindow 原封不動搬出來，第一次用到才載入（app.py 的 _lz）；全域變數用的是 app.py 的。
改這裡的函式內容可以直接改；要加參數，app.py 那一行也要一起改（預設值寫在 app.py）。
"""
from __future__ import annotations


class MainWindow:
    def _rv_order(self, order, base, moved, unpin):
        """TK_V0.8.34 主播審核「調整序號」存檔（畫面執行緒）. base＝進入編輯時的名單；名單在這中間變了就不存（請重新進入編輯）."""
        cur=self._roster_ids(); order=[str(x) for x in order or []]; base=[str(x) for x in base or []]
        if base and base!=cur: return {'ok':False,'message':'名單剛剛有變動（新增／刪除主播或在別處調過順序），沒有存；請重新按「調整序號」再排一次','stale':True}
        if len(order)!=len(cur) or set(order)!=set(cur): return {'ok':False,'message':'順序對不上目前的名單，沒有存；請重新整理','stale':True}
        rs=set(cur); pins=(set() if unpin else set(self._roster_pins()))&rs; pins|={str(x) for x in moved or [] if str(x) in rs}
        self._roster_pins_save(pins)
        if order!=cur: self._apply_roster_order(order)
        n=sum(1 for i,u in enumerate(order) if cur[i]!=u)
        try: self._wd_log(f'主播審核：調整直播間序號（{n} 個位置改變、固定 {len(pins)} 位）')
        except Exception: pass
        return {'ok':True,'message':(f'已存：{n} 個位置改變' if n else '順序沒有變')+(f'；你排過的 {len(pins)} 位不會再被自動往後移' if pins else '')}

    def _vg_info(self, sid):
        """這場哪幾段有錄影（開播第幾秒）＋每段是第幾個 MP4（剪輯用）＋基本資料。"""
        sid = int(sid); r = self._web_db('SELECT username,started_at,ended_at,live_start_epoch FROM sessions WHERE id=?', (sid,))
        if not r: return {'ok': False, 'message': '找不到這一場'}
        u = str(r[0][0] or '')
        try: live = float(r[0][3]) if r[0][3] else datetime.fromisoformat(str(r[0][1])).timestamp()
        except Exception: live = 0
        try: t1 = datetime.fromisoformat(str(r[0][2])).timestamp() if r[0][2] else 0
        except Exception: t1 = 0
        fs = self._vb_index().get(sid) or self._vb_index(fresh=True).get(sid) or []; names = [p.name for p in fs]
        try: R = self._hist_ranges(sid)
        except Exception: R = []
        mb = 0
        for p in fs:
            try: mb += p.stat().st_size
            except Exception: pass
        try: lv = (self._snote_get(sid) or {}).get('lv')
        except Exception: lv = None
        try: ne = sum(len(p.get('files') or []) for p in self._edit_scan().get(sid, []))
        except Exception: ne = 0
        return {'ok': True, 'sid': sid, 'u': u, 'name': self.streamer_names.get(u, u), 'live': live, 'dur': int(max(0, t1 - live)) if t1 and live else 0,
                'rec': round(sum(b - a for a, b, _n, _o in R)), 'mb': round(mb / 1e6), 'nf': len(fs), 'lv': lv, 'ne': ne,
                'ranges': [[a, b, nm, off, names.index(nm) if nm in names else -1] for a, b, nm, off in R]}

    def _vg_sheet_meta(self, sid):
        """這場每個錄影段：(段 index, 開播秒數起點 a, 檔內偏移 off, 長度, 有沒有圖, 每格檔內秒數, 每格圖檔路徑或 None).
        TK_V0.8.89 每 30 秒預覽圖（所有影片工作資料夾、240/360/720 都找）；那一格沒有就拿每 2 秒圖裡最接近的（±3 秒）。全部只讀 SSD."""
        import hashlib, bisect
        c = self.__dict__.setdefault('_vsm_c', {}); x = c.get(int(sid))
        if x and time.time() - x[0] < 60: return x[1]
        out = []
        try: roots = [r / '_thumbs' for r in self._edit_roots()]
        except Exception: roots = []
        for ri, (a, b, nm, off) in enumerate(self._hist_ranges(int(sid))):
            key = f"{int(sid)}_{hashlib.md5(str(nm).encode('utf-8')).hexdigest()[:10]}_g"
            dirs = [Path(f'{r / key}{h}') for r in roots for h in (240, 360, 720)]
            dirs = [d for d in dirs if d.is_dir()]
            names = {}
            for d in dirs:
                try:
                    for e in os.scandir(d):
                        if e.name.endswith('.jpg') and e.name[:-4].isdigit(): names.setdefault(int(e.name[:-4]), e.path)
                except Exception: pass
            s2 = None
            for d in dirs:
                k2 = d / '2s'
                try:
                    tl = list(json.loads((k2 / 'index.json').read_text(encoding='utf-8')).get('t') or [])
                    srt = sorted((t, k) for k, t in enumerate(tl) if t is not None); s2 = (k2, [t for t, _k in srt], [k for _t, k in srt]); break
                except Exception: continue
            SP = 10 if (s2 is not None and s2[1]) else (15 if any(k % 30 == 15 for k in names) else 30)   # V1.5.13 新場次 15 秒一張；TK_V0.8.93 有每 2 秒圖：每 10 秒一格（直接拿 2 秒圖，不重跑）；沒有：每 30 秒預覽圖
            f0 = math.ceil(float(off) / SP) * SP; f1 = float(off) + (b - a); fs = []; ps = []
            f = f0
            while f < f1 - 0.5:
                p_ = None
                if s2 is not None and s2[1]:
                    j_ = bisect.bisect_left(s2[1], f); best = None
                    for jj in (j_ - 1, j_):
                        if 0 <= jj < len(s2[1]) and abs(s2[1][jj] - f) <= 3 and (best is None or abs(s2[1][jj] - f) < abs(s2[1][best] - f)): best = jj
                    if best is not None: p_ = str(s2[0] / f'{s2[2][best] + 1:06d}.jpg')   # 索引裡有就算有（不再一張一張問硬碟）
                if p_ is None and f % (15 if SP == 15 else 30) == 0: p_ = names.get(int(f))
                fs.append(int(f)); ps.append(p_); f += SP
            out.append((ri, a, off, b - a, any(ps), fs, ps, SP))
        c[int(sid)] = (time.time(), out)
        if len(c) > 60: c.pop(next(iter(c)), None)
        return out

    def _vg_edit_counts(self, rows):
        """TK_V0.9.03 每場初剪幾段（r['ne']，合併成 1 部也算裡面幾段）＋還在輸出／排隊的段數（r['nep']）."""
        c_ = self.__dict__.get('_edit_sc') or {}
        if c_.get('m'):                                                         # TK_V0.9.09 有算過就用上次的（剪輯一直在輸出時不會每次重掃），背景再更新
            E = c_['m']
            if not self.__dict__.get('_esc_bg'):
                self._esc_bg = True
                def _r():
                    try: self._edit_scan()
                    except Exception: pass
                    finally: self._esc_bg = False
                threading.Thread(target=_r, name='TikLiveEditScan', daemon=True).start()
        else:
            try: E = self._edit_scan()
            except Exception: E = {}
        PQ = {}; cur_e = ''
        try:
            st = self._edit_state()
            if st['lock'].acquire(timeout=0.3):                                 # 拿不到鎖就不算排隊中的（不等）
                try:
                    cur_e = str((st.get('cur') or {}).get('eid') or '')
                    for j in st.get('q') or []:
                        if 'segs' in j: PQ[int(j.get('sid') or 0)] = PQ.get(int(j.get('sid') or 0), 0) + len(j.get('segs') or [])
                finally: st['lock'].release()
        except Exception: pass
        for r in rows:
            sid = int(r.get('sid') or 0); ne = 0; nep = PQ.get(sid, 0)
            try:
                for p in E.get(sid, []):
                    n = len(p.get('segs') or []) or len(p.get('files') or [])
                    run = p.get('id') == cur_e or p.get('status') == 'running'
                    if p.get('files') or run: ne += n
                    if run: nep += n
            except Exception: pass
            r['ne'] = ne + PQ.get(sid, 0); r['nep'] = nep
        return rows

    def _vg_ready_rows(self, rows):
        """TK_V0.9.11 每場的預覽圖有幾成（r['pr'] 0～100）。只看 SSD 上的預覽圖資料夾（一次列完 _thumbs、每場數 jpg 張數 ÷ 長度/30 秒）；
        不再每場去讀影片長度（那個要對 E 槽每個 MP4 跑 FFprobe，1000 多場會把網頁卡死）；同時只算一份，別人在算就先用上次的."""
        c = self.__dict__.setdefault('_vgr_c', {}); now = time.time()
        if self.__dict__.get('_vgr_run'):
            for r in rows:
                x = c.get(int(r.get('sid') or 0))
                if x: r['pr'] = x[1]
            return rows
        self._vgr_run = True
        try:
            D = {}                                                              # sid -> [資料夾]
            try: roots = [r_ / '_thumbs' for r_ in self._edit_roots()]
            except Exception: roots = []
            rx = re.compile(r'^(\d+)_([0-9a-f]{10})_g(240|360|720)$')
            for rt in roots:
                try:
                    with os.scandir(rt) as it:
                        for e in it:
                            mm = rx.match(e.name)
                            if mm: D.setdefault(int(mm.group(1)), []).append((mm.group(2), e.path))
                except Exception: pass
            for r in rows:
                sid = int(r.get('sid') or 0); x = c.get(sid)
                if x and now - x[0] < 600: r['pr'] = x[1]; continue
                pr = 0
                try:
                    fh = set(r.get('fh') or []); ds = [(h_, d) for h_, d in (D.get(sid) or []) if not fh or h_ in fh]   # TK_V0.9.41 只算現在這些影片檔的（舊影片留下的資料夾不算）
                    if ds and fh and all(any(h_ == x and os.path.exists(os.path.join(d, '2s', 'index.json')) for h_, d in ds) for x in fh): pr = 100
                    elif ds and not fh and any(os.path.exists(os.path.join(d, '2s', 'index.json')) for _h, d in ds): pr = 100
                    elif ds and (r.get('dur') or 0) > 0:
                        per = {}
                        for h_, d in ds:
                            try:
                                with os.scandir(d) as it: per[h_] = max(per.get(h_, 0), sum(1 for e in it if e.name.endswith('.jpg') and e.name[:-4].isdigit()))
                            except Exception: pass
                        n = sum(per.values()); exp_ = max(1, int((r.get('dur') or 0) / 30))
                        pr = min(100, int(n * 100 / exp_))
                except Exception: pr = 0
                c[sid] = (now, pr); r['pr'] = pr
        finally: self._vgr_run = False
        return rows

    def _vg_sheet_info(self, sid):
        """網頁要的：每段有幾格、幾張大圖、每格開播第幾秒."""
        M = self._vg_sheet_meta(sid); per = self.SHEET_N * self.SHEET_N
        return {'ok': True, 'sid': int(sid), 'cols': self.SHEET_N, 'rows': self.SHEET_N, 'step': min([m[7] for m in M] or [30]),
                'parts': [{'ri': ri, 'n': len(fs), 'step': SP, 'sheets': (len(fs) + per - 1) // per, 'L': [round(f - off + a, 1) for f in fs], 'f': fs, 'ok': bool(ok),
                           'm': [k for k, p_ in enumerate(ps) if not p_]} for ri, a, off, _du, ok, fs, ps, SP in M]}   # TK_V0.8.92 m＝還沒有預覽圖的格（網頁那幾格改成單張去要）

    def _vg_cover_fast(self, sid):
        """TK_V0.9.12 卡片小圖：直接從 SSD 的預覽圖資料夾挑中間那張（_thumbs 2 分鐘列一次），不用先算整場的時間軸；沒有才走原本的."""
        c = self.__dict__.setdefault('_cov_c', {'t': 0, 'm': {}}); now = time.time()
        if now - c['t'] > 120:
            m = {}; rx = re.compile(r'^(\d+)_[0-9a-f]{10}_g(240|360|720)$')
            try: roots = [r_ / '_thumbs' for r_ in self._edit_roots()]
            except Exception: roots = []
            for rt in roots:
                try:
                    with os.scandir(rt) as it:
                        for e in it:
                            mm = rx.match(e.name)
                            if mm and (mm.group(2) != '720'): m.setdefault(int(mm.group(1)), []).append(e.path)
                except Exception: pass
            c.update(t=now, m=m)
        for d in sorted(c['m'].get(int(sid)) or [], key=lambda x: (not x.endswith('_g360'), x)):
            try:
                with os.scandir(d) as it: L = sorted(int(e.name[:-4]) for e in it if e.name.endswith('.jpg') and e.name[:-4].isdigit())
            except Exception: L = []
            if L: return Path(d) / f'{L[len(L) // 2]}.jpg'
        try: return self._vg_cover(sid)
        except Exception: return None

    def _vg_sheet(self, sid, ri, si):
        """第 ri 段第 si 張大圖（SSD 快取；只用做好的預覽圖，不碰影片）；少的格子先空著，之後補齊了自動重拼."""
        M = self._vg_sheet_meta(sid); per = self.SHEET_N * self.SHEET_N
        m = next((x for x in M if x[0] == int(ri)), None)
        if m is None or not m[4]: return None
        _ri, a, off, _du, _ok, fs, ps = m[:7]; part = ps[int(si) * per:(int(si) + 1) * per]
        if not part: return None
        have = [Path(p) if p else None for p in part]; ok = [p for p in have if p is not None]
        if not ok: return None
        try: d0 = self._edit_roots()[0] / '_thumbs'
        except Exception: d0 = Path(PACKAGE_ROOT) / '_DB_SSD'
        import hashlib as _hh
        out = d0 / f'{int(sid)}_sheets' / f'{int(ri)}_{int(si)}_{len(ok)}of{len(part)}_{_hh.md5("|".join(str(p) for p in part).encode()).hexdigest()[:6]}.jpg'
        if out.exists() and out.stat().st_size > 0: return out
        # V1.1.44 使用者 11/22：審核滑很快、電腦資源還剩很多 → 同時拼 3 張（電腦忙時 1 張）；同一張同時被要兩次 → 第二個等第一個做完直接拿
        olk = self.__dict__.setdefault('_vsheet_olk', {}); glk = self.__dict__.setdefault('_vsheet_glk', threading.Lock())
        with glk:
            lk = olk.get(str(out))
            if lk is None:
                lk = olk[str(out)] = threading.Lock()
                if len(olk) > 600:
                    for k_ in [k_ for k_, v_ in list(olk.items()) if not v_.locked()][:300]: olk.pop(k_, None)
        sem = self.__dict__.setdefault('_vsheet_sem', threading.BoundedSemaphore(4)); one_ = self.__dict__.setdefault('_vsheet_lk', threading.Lock())   # V1.1.51 3 → 4
        with lk:
            if out.exists() and out.stat().st_size > 0: return out
            if _app_closing(): return None
            try: busy_ = bool(self._busy_guard()[0])
            except Exception: busy_ = False
            with sem, (one_ if busy_ else contextlib.nullcontext()):
                if out.exists() and out.stat().st_size > 0: return out
                out.parent.mkdir(parents=True, exist_ok=True)
                for old in out.parent.glob(f'{int(ri)}_{int(si)}_*of*.jpg'):        # 舊的（格子比較少的那版）丟掉；不碰做到一半的
                    if old.name == out.name or '.tmp' in old.name: continue
                    try: old.unlink()
                    except Exception: pass
                return self._vg_sheet_paint(have, out)

    def _vg_sheet_pre(self, sids):
        """TK_V0.8.93 連續分級：你接下來要看的幾場，大圖先在背景拼好（只讀 SSD、單一執行緒、一次一張；換清單就換做新的）."""
        st = self.__dict__.setdefault('_vsp', {'q': [], 'run': False, 'lock': threading.Lock(), 'done': 0})
        with st['lock']:
            st['q'] = [int(x) for x in sids][:60]; st['t'] = time.time(); st['first'] = list(st['q'][:30])   # V1.1.33 先做每場前 3 張；V1.1.44 20 場
            if st.get('run', 0) >= 2: return {'ok': True}
            nw = 2 - int(st.get('run') or 0); st['run'] = int(st.get('run') or 0) + nw   # V1.1.44 兩條一起拼（電腦忙時 _vg_sheet 自己會變一次一張）
        def work():
            try:
                while True:                                                     # V1.1.33 第一輪：接下來每場的前 3 張（第一個畫面），近的先
                    with st['lock']:
                        if not st.get('first') or _app_closing(): break
                        sid = st['first'].pop(0)
                    try: M = self._vg_sheet_meta(sid)
                    except Exception: M = []
                    for m in M:
                        if not m[4]: continue
                        for si in range(min(3, (len(m[5]) + self.SHEET_N * self.SHEET_N - 1) // (self.SHEET_N * self.SHEET_N))):
                            try:
                                if self._busy_guard()[0]: time.sleep(2)
                            except Exception: pass
                            try: self._vg_sheet(sid, m[0], si)
                            except Exception: pass
                            st['done'] += 1
                while True:
                    with st['lock']:
                        if not st['q'] or _app_closing(): break
                        sid = st['q'].pop(0); q0 = list(st['q'])
                    try: M = self._vg_sheet_meta(sid)
                    except Exception: M = []
                    per = self.SHEET_N * self.SHEET_N
                    for m in M:
                        if not m[4]: continue
                        for si in range((len(m[5]) + per - 1) // per):
                            try:
                                b_, _w = self._busy_guard()
                                if b_: time.sleep(5)
                            except Exception: pass
                            try: self._vg_sheet(sid, m[0], si)
                            except Exception: pass
                            st['done'] += 1; time.sleep(0.03)
                            with st['lock']:
                                if st['q'] != q0 and st['q'] and st['q'][0] != (q0[0] if q0 else None): break   # 你換到別的地方了：先做新的
            finally:
                with st['lock']: st['run'] = max(0, int(st.get('run') or 0) - 1)
        for _i in range(nw): threading.Thread(target=work, name='TikLiveSheetPre', daemon=True).start()
        return {'ok': True}

    def _vg_sheet_auto(self):
        """TK_V0.8.93 沒人在看時：照檔案總管的排序，把每一場的大圖都先拼好（之後打開連續分級不用等）.
        單一執行緒、一張一張、每張之間休息；電腦忙／C 槽守門員亮燈就停；你在看的那幾場（_vg_sheet_pre）永遠先."""
        app_ = QApplication.instance(); st = getattr(app_, '_tlm_vsa', None)     # 熱更新共用同一份（不會兩條一起跑）
        if st is None:
            st = {'run': False, 't': 0, 'n': 0, 'made': 0}
            try: app_._tlm_vsa = st
            except Exception: self.__dict__['_vsa'] = st
        if st['run'] or time.time() - st['t'] < 1800 or _app_closing(): return
        st['run'] = True; st['t'] = time.time()
        def work():
            try:
                try: order = self._vgi_pref().get('order') or 'new'
                except Exception: order = 'new'
                rows = (self._vb_list('', '', None, order, True) or {}).get('rows') or []
                try:                                                            # TK_V0.9.11 只做有預覽圖的場次（沒有的不用去量影片長度）
                    self._vg_ready_rows(rows); rows = [r for r in rows if (r.get('pr') or 0) > 0]
                except Exception: pass
                per = self.SHEET_N * self.SHEET_N; st['n'] = len(rows)
                for k, r in enumerate(rows):
                    st['i'] = k
                    if _app_closing(): return
                    try: M = self._vg_sheet_meta(int(r['sid']))
                    except Exception: continue
                    for m in M:
                        if not m[4]: continue
                        for si in range((len(m[5]) + per - 1) // per):
                            while True:                                         # 你正在看的先、電腦忙／C 槽緊就等
                                if _app_closing(): return
                                pre = self.__dict__.get('_vsp') or {}
                                try: bz = self._busy_guard()[0] or self._cg2_level() > 0
                                except Exception: bz = False
                                if not pre.get('run') and not bz: break
                                time.sleep(5)
                            try:
                                if self._vg_sheet(int(r['sid']), m[0], si): st['made'] += 1
                            except Exception: pass
                            time.sleep(0.15)
                    time.sleep(0.05)
            finally:
                st['run'] = False; st['t'] = time.time()
        threading.Thread(target=work, name='TikLiveSheetAuto', daemon=True).start()

    def _vg_sheet_paint(self, have, out):
        """TK_V0.8.90 用 Qt 直接拼（不開 FFmpeg）：JPEG 縮小解碼（只解需要的大小）→ 裁中間 → 貼到 10×10 大圖。100 格約 0.2~0.5 秒、單一執行緒."""
        from PySide6.QtGui import QImageReader
        from PySide6.QtCore import QSize, QRect
        W, H, N = 136, 240, self.SHEET_N
        img = QImage(W * N, H * N, QImage.Format.Format_RGB32); img.fill(QColor(0x14, 0x17, 0x1d))
        pa = QPainter(img); cache = {}
        try:
            for k, p in enumerate(have[:N * N]):
                if p is None: continue
                sp = str(p); t = cache.get(sp)
                if t is None:
                    try:
                        rd = QImageReader(sp); sz = rd.size()
                        if sz.isValid() and sz.width() > 0 and sz.height() > 0:
                            f = max(W / sz.width(), H / sz.height()); rd.setScaledSize(QSize(max(W, math.ceil(sz.width() * f)), max(H, math.ceil(sz.height() * f))))
                        t = rd.read()
                    except Exception: t = None
                    if t is None or t.isNull(): t = False
                    cache[sp] = t
                if t is False: continue
                sw, sh = t.width(), t.height(); x, y = (k % N) * W, (k // N) * H
                if sw >= W and sh >= H: pa.drawImage(QRect(x, y, W, H), t, QRect((sw - W) // 2, (sh - H) // 2, W, H))
                else: pa.drawImage(QRect(x, y, W, H), t)
                if k % 10 == 9: time.sleep(0.002)                                # 讓一下 CPU
        finally: pa.end()
        tmp = out.with_name(out.stem + '.tmp.jpg')
        try:
            if img.save(str(tmp), 'JPG', 64) and tmp.exists() and tmp.stat().st_size > 0: os.replace(tmp, out); return out
        except Exception: pass
        try: tmp.unlink()
        except Exception: pass
        return None

    def _vg_s2_dirs(self):
        """TK_V0.8.84 有每 2 秒圖的「sid_檔名雜湊」集合（_thumbs 底下一次掃完；60 秒快取）."""
        c = self.__dict__.get('_s2d_c')
        if c and time.time() - c[0] < 60: return c[1]
        out = set()
        try:
            root = self._edit_roots()[0] / '_thumbs'
            with os.scandir(root) as it:
                for e in it:
                    if e.name.endswith('_g360') and e.is_dir() and os.path.exists(os.path.join(e.path, '2s', 'index.json')): out.add(e.name[:-5])
        except Exception: pass
        self._s2d_c = (time.time(), out); return out

    def _vg_s2_info(self, sid):
        """TK_V0.8.34.017 這場有沒有精選保留的每 2 秒圖（每個 MP4 都要有）＋精選現在在不在做這場（只讀）."""
        import hashlib
        sid = int(sid); root = self._edit_roots()[0] / '_thumbs'
        have_mp4 = {p.name for p in (self._vb_index().get(sid) or [])}            # TK_V0.8.34.021 只算還在的 MP4（某段刪掉了不會永遠「還沒有」）
        names = sorted({nm for _a, _b, nm, _o in self._hist_ranges(sid)} & have_mp4)
        have = [nm for nm in names if (root / f"{sid}_{hashlib.md5(str(nm).encode('utf-8')).hexdigest()[:10]}_g360" / '2s' / 'index.json').exists()]
        st = self._hl_state(); c = st.get('cur') or {}
        run = int(c.get('sid') or 0) == sid
        return {'ok': True, 'sid': sid, 'has': bool(names) and len(have) == len(names), 'n': len(names), 'nh': len(have), 'hl_on': bool(self.cfg('hl.on')),
                'run': run, 'step': str(c.get('step') or '') if run else '', 'f2': int(c.get('f2') or 0) if run else 0, 'f2n': int(c.get('f2n') or 0) if run else 0,
                'queued': int(st.get('now') or 0) == sid, 'other': (int(c.get('sid') or 0) if c and not run else 0), 'wait': str(st.get('wait') or '')}

    def _vg_2s_pick(self, k2, t, tol):
        """TK_V0.8.34.016 精選做好、保留下來的「每 2 秒一張」（C 槽）：拿最接近 t 秒的那張；沒有就 None（完全不碰 E 槽）."""
        try:
            k2 = Path(k2)
            C2 = self.__dict__.setdefault('_vg2s_c', {})
            try: mt2 = (k2 / 'index.json').stat().st_mtime
            except Exception: return None
            c_ = C2.get(str(k2))
            if c_ and c_[0] == mt2: ix = c_[1]
            else:
                try: ix = list(json.loads((k2 / 'index.json').read_text(encoding='utf-8')).get('t') or [])
                except Exception: return None
                if len(C2) > 400: C2.clear()
                C2[str(k2)] = (mt2, ix)
            import bisect
            ts_ = C2.get(str(k2) + '#s')
            if not ts_ or ts_[0] != mt2:
                srt = sorted((tt, k_) for k_, tt in enumerate(ix) if tt is not None); ts_ = (mt2, [x[0] for x in srt], [x[1] for x in srt]); C2[str(k2) + '#s'] = ts_
            T, K = ts_[1], ts_[2]
            if not T: return None
            i = bisect.bisect_left(T, t); best = None
            for j in (i - 1, i):
                if 0 <= j < len(T) and abs(T[j] - t) <= tol and (best is None or abs(T[j] - t) < abs(T[best] - t)): best = j
            if best is None: return None
            f = k2 / f'{K[best] + 1:06d}.jpg'
            return f if f.exists() else None
        except Exception: return None

    def _vg_batch(self, sid, ts, h):
        """V0.7.33 已經做好的縮圖一次拿一整批（最多 48 張，base64）：不用一張一張排隊，捲動時一個畫面一次到齊；沒做好的回空，網頁再照原本一張一張要."""
        import hashlib, base64
        sid = int(sid); h = 720 if h >= 720 else 360 if h >= 360 else 240
        try: R = self._hist_ranges(sid)
        except Exception: R = []
        root = self._edit_roots()[0] / '_thumbs'; tiers = sorted((240, 360, 720), key=lambda x: (x < h, abs(x - h))); out = [''] * len(ts[:48])
        for k, L in enumerate(ts[:48]):
            try: L = float(L)
            except Exception: continue
            for a, b, nm, off in R:
                if a - 0.5 <= L <= b + 0.5:
                    t = max(0, int(L - a + off)); base = f"{sid}_{hashlib.md5(str(nm).encode('utf-8')).hexdigest()[:10]}_g"
                    for h2 in tiers:
                        f = root / f'{base}{h2}' / f'{t}.jpg'
                        try:
                            if f.exists(): out[k] = 'data:image/jpeg;base64,' + base64.b64encode(f.read_bytes()).decode('ascii'); break
                        except Exception: pass
                    if not out[k]:                                              # TK_V0.8.34.016 精選保留的每 2 秒圖（C 槽）直接拿：不用去 E 槽解
                        f = self._vg_2s_pick(root / f'{base}360' / '2s', max(0.0, L - a + off))
                        if f is not None:
                            try: out[k] = 'data:image/jpeg;base64,' + base64.b64encode(f.read_bytes()).decode('ascii')
                            except Exception: pass
                    break
        try: self._vgi_touch()
        except Exception: pass
        return {'ok': True, 'im': out}

    def _vg_thumb(self, sid, L, h, prio, step, near):
        L = float(L)
        if int(prio or 0) < 3:
            try: self._vgi_touch()                                              # V0.7.28 有人在用檔案總管：背景的預覽圖先停
            except Exception: pass
        for a, b, nm, off in self._hist_ranges(sid):
            if a - 0.5 <= L <= b + 0.5:
                t = max(0.0, L - a + off)
                if near:                                                        # TK_V0.8.18.007 精選卡片：前後 near 秒內已經有做好的預覽圖就直接用（不另外跑 FFmpeg）
                    try:
                        import hashlib
                        base = self._edit_roots()[0] / '_thumbs' / f"{int(sid)}_{hashlib.md5(str(nm).encode('utf-8')).hexdigest()[:10]}_g"
                        k2 = Path(f'{base}360') / '2s'                          # TK_V0.8.18.010 有保留每 2 秒的圖：直接拿最接近那一秒的（時間準）
                        if k2.is_dir():
                            C2 = self.__dict__.setdefault('_vg2s_c', {}); ix = None
                            try: mt2 = (k2 / 'index.json').stat().st_mtime
                            except Exception: mt2 = None
                            if mt2 is not None:
                                c_ = C2.get(str(k2))
                                if c_ and c_[0] == mt2: ix = c_[1]
                                else:
                                    try: ix = list(json.loads((k2 / 'index.json').read_text(encoding='utf-8')).get('t') or [])
                                    except Exception: ix = None
                                    if ix:
                                        if len(C2) > 400: C2.clear()
                                        C2[str(k2)] = (mt2, ix)
                            ix = ix or []
                            best = None
                            for k_, tt in enumerate(ix):
                                if tt is not None and abs(tt - t) <= 3 and (best is None or abs(tt - t) < best[0]): best = (abs(tt - t), k_)
                            if best is not None:
                                f = k2 / f'{best[1] + 1:06d}.jpg'
                                if f.exists(): return f
                                C2.pop(str(k2), None)
                        c0 = int(round(t / 30.0)) * 30
                        for tt in sorted({c0, c0 - 30, c0 + 30}, key=lambda x: abs(x - t)):
                            if tt < 0 or abs(tt - t) > near: continue
                            for h2 in (240, 360, 720):
                                f = Path(f'{base}{h2}') / f'{self._vg_grid_name(tt, a, off)}.jpg'      # TK_V0.8.18.010 檔名跟做的時候同一個算法
                                if f.exists(): return f
                    except Exception: pass
                return self._edit_thumb(sid, nm, t, h=h, prio=prio, step=int(step or 0), fend=b - a + off)
        return None

    def _rv_gdefs(self):
        """TK_V1.0.93 等級清單 [{k,n,c,sys}]（ui_settings rv_gdefs；沒有就用預設；S／F／G 一定在）."""
        L = []
        try:
            raw = json.loads(str(self.ui_settings.value('rv_gdefs', '') or '[]'))
            for d in raw if isinstance(raw, list) else []:
                k = str(d.get('k') or '').upper()
                if re.fullmatch(r'[A-Z0-9]{1,3}', k) and k not in [x['k'] for x in L]:
                    r0 = self.RV_GRULE0.get(k, (0, 1))
                    L.append({'k': k, 'n': str(d.get('n') or k)[:20], 'c': str(d.get('c') or '#8a93a3')[:9], 'yt': int(d.get('yt', r0[0]) or 0), 'keep': int(d.get('keep', r0[1]) or 0)})
        except Exception: L = []
        if not L: L = [{'k': k, 'n': n, 'c': c, 'yt': self.RV_GRULE0.get(k, (0, 1))[0], 'keep': self.RV_GRULE0.get(k, (0, 1))[1]} for k, n, c in self.RV_GDEF0]
        for k, n, c in self.RV_GDEF0:
            if k in self.RV_GSYS and k not in [x['k'] for x in L]: L.append({'k': k, 'n': n, 'c': c, 'yt': self.RV_GRULE0.get(k, (0, 1))[0], 'keep': self.RV_GRULE0.get(k, (0, 1))[1]})
        if 'H' not in [x['k'] for x in L]: L.insert(next((i for i, x in enumerate(L) if x['k'] in ('G', 'F')), len(L)), {'k': 'H', 'n': '舊帳號', 'c': '#c08a5a', 'yt': 1, 'keep': 0})      # V1.5.88
        for x in L:
            if x['k'] == 'H': x['yt'], x['keep'] = 1, 0
            if x['k'] == 'F': x['yt'] = 0                                       # F 要刪的不傳
        for x in L: x['sys'] = self.RV_GSYS.get(x['k'], '') or ('舊 YouTube 帳號收進來的主播，不監控' if x['k'] == 'H' else '')
        return L

    def _rv_gedit(self, d):
        """POST rv/gdefs：op＝add（n,c,k 選填）／edit（k,n,c）／del（k；沒人用、不是 S/F/G 才能刪）／move（k,dir ±1）."""
        op = str(d.get('op') or ''); L = [{'k': x['k'], 'n': x['n'], 'c': x['c'], 'yt': x.get('yt', 0), 'keep': x.get('keep', 1)} for x in self._rv_gdefs()]
        k = str(d.get('k') or '').upper().strip(); keys = [x['k'] for x in L]
        def col(v, dflt):
            v = str(v or '').strip(); return v if re.fullmatch(r'#[0-9a-fA-F]{6}', v) else dflt
        if op == 'add':
            n = str(d.get('n') or '').strip()[:20]
            if not n: return {'ok': False, 'message': '要取一個名字'}
            if not k:
                ini = ''.join(w[0] for w in re.findall(r'[A-Za-z0-9]+', n)).upper()[:3]
                k = ini if ini and ini not in keys else ''
                i_ = 1
                while not k: k = f'X{i_}' if f'X{i_}' not in keys else ''; i_ += 1
            if not re.fullmatch(r'[A-Z0-9]{1,3}', k): return {'ok': False, 'message': '代號要 1～3 個英文或數字'}
            if k in keys: return {'ok': False, 'message': f'代號 {k} 已經有了'}
            L.insert(max(0, len(L) - 2), {'k': k, 'n': n, 'c': col(d.get('c'), '#8a93a3'), 'yt': 1 if d.get('yt') else 0, 'keep': 0 if d.get('keep') in (0, '0', False) else 1}); msg = f'新增 {k}（{n}）'
        elif k not in keys: return {'ok': False, 'message': '沒有這個等級'}
        elif op == 'edit':
            x = L[keys.index(k)]; n = str(d.get('n') or '').strip()[:20]
            if n: x['n'] = n
            x['c'] = col(d.get('c'), x['c']); msg = f'{k} → {x["n"]}'
            if 'yt' in d: x['yt'] = 1 if d.get('yt') in (1, '1', True) and k != 'F' else 0
            if 'keep' in d: x['keep'] = 1 if d.get('keep') in (1, '1', True) else 0
            if 'yt' in d or 'keep' in d: msg = f'{k}：' + ('傳 YouTube' if x['yt'] else '不傳 YouTube') + ('、傳好原檔留著' if x['keep'] else '、傳好原檔移到隔離區')
        elif op == 'del':
            if k in self.RV_GSYS or k == 'H': return {'ok': False, 'message': f'{k} 有特別作用（{self.RV_GSYS.get(k) or "舊 YouTube 帳號收進來的"}），只能改名、改色'}
            used = [u for u, x in (self._rv_grades() or {}).items() if isinstance(x, dict) and x.get('g') == k and not x.get('done')]
            if used: return {'ok': False, 'message': f'還有 {len(used)} 位主播是 {k}，先把他們改成別的等級再刪'}
            L.pop(keys.index(k)); msg = f'刪掉 {k}'
        elif op == 'move':
            i = keys.index(k); j = i + (1 if int(d.get('dir') or 1) > 0 else -1)
            if 0 <= j < len(L): L[i], L[j] = L[j], L[i]
            msg = '順序改好了'
        else: return {'ok': False, 'message': '不認得的動作'}
        self.ui_settings.setValue('rv_gdefs', json.dumps(L, ensure_ascii=False))
        return {'ok': True, 'message': msg, 'gdefs': self._rv_gdefs()}

    def _rv_grades(self):
        c = self.__dict__.get('_rv_gc')
        if c is None:
            try: c = json.loads(self._rv_path().read_text(encoding='utf-8'))
            except Exception: c = _json_rescue(self._rv_path())                # TK_V1.0.17 壞掉從備份還原
            if not isinstance(c, dict): c = {}
            self.__dict__['_rv_gc'] = c
        return c

    def _rv_default_new(self, uids):
        """TK_V0.9.35 剛加入清單的新主播預設 E（觀察）；等級還在的照原本的；整位刪掉過又加回來的也放 E."""
        if not uids: return 0
        try:
            gr = self._rv_grades(); n = 0
            with _RV_LOCK:
                for u in uids:
                    u = str(u or '').lstrip('@').strip()
                    if not u: continue
                    old = [k for k, x in gr.items() if str(k).casefold() == u.casefold() and isinstance(x, dict)]
                    if any(gr[k].get('g') and not gr[k].get('done') for k in old): continue
                    for k in old: gr.pop(k, None)                                # V1.5.73 使用者 12/25：刪掉過又加回來的（留著「處置過」的記號）以前會掉到「未分類」→ 一樣放 E
                    gr[u] = {'g': 'E', 't': round(time.time()), 'auto': 'new'}; n += 1
            if n: self._rv_save()
            return n
        except Exception: return 0

    def _rv_set(self, u, g):
        u = str(u or '').lstrip('@').strip(); g = str(g or '').upper().strip()
        if not u or len(u) > 80 or '/' in u or '\\' in u: return {'ok': False, 'message': '沒有主播'}
        if g and g not in self.RV_G: return {'ok': False, 'message': '分級只有 ' + '／'.join(self.RV_G)}
        gr = self._rv_grades(); prev = dict(gr.get(u) or {})
        if prev.get('g') == 'H' and g != 'H': return {'ok': False, 'message': 'H 是舊帳號收進來的，沒有在監控，不能直接改等級。先把他現在的帳號加進主播清單、分好等級，再長按這位 →「合併到他的新帳號」'}   # V1.5.88 使用者 12/26：直接改成 A 會變成一直未開播
        if g == 'H' and prev.get('g') != 'H': return {'ok': False, 'message': 'H 只給舊 YouTube 帳號收進來的主播用'}
        with _RV_LOCK:
            if g: gr[u] = {'g': g, 't': round(time.time())}
            else: gr.pop(u, None)
        nv_msg = ''; gdone = False
        try:                                                                    # TK_V0.9.53 G＝只錄聲音：標 G 自動改只錄聲音（下播截 60 張、刪影片）；從 G 改走就恢復錄影
            ns = getattr(self, 'novideo_streamers', set()) or set()
            if g == 'G':
                gdone = True
                if u not in ns: self._set_novideo([u], True); gr[u]['nv_auto'] = True; nv_msg = '（改成只錄聲音；下播截 60 張圖＋字幕，自動傳到 YouTube，傳好才會移走 MP4）'
                elif prev.get('nv_auto'): gr[u]['nv_auto'] = True
            elif prev.get('g') == 'G' and prev.get('nv_auto') and u in ns:
                if g == 'F' and self._exp_mode('rv_f_audio') == 'A': gr[u]['nv_auto'] = True; gdone = True
                else: self._set_novideo([u], False); nv_msg = '（恢復錄影）'; gdone = True
        except Exception: pass
        try:                                                                    # TK_V0.8.18.006 🧪 標 F 先改成只錄聲音（處置前不再存影片）
            if not gdone and self._exp_mode('rv_f_audio') == 'A':
                ns = getattr(self, 'novideo_streamers', set()) or set()
                if g == 'F' and u not in ns:
                    self._set_novideo([u], True); gr[u]['nv_auto'] = True; nv_msg = '（先改成只錄聲音）'
                    self._exp_stat('rv_f_audio', 'A', n_on=1)
                elif g != 'F' and prev.get('nv_auto') and u in ns:
                    self._set_novideo([u], False); nv_msg = '（恢復錄影）'
                elif g == 'F' and prev.get('nv_auto'): gr[u]['nv_auto'] = True
        except Exception: pass
        try: self._rv_save()
        except Exception as ex: return {'ok': False, 'message': f'存不起來：{ex}'}
        return {'ok': True, 'u': u, 'g': g, 'message': (f'{self.streamer_names.get(u, u)} → {g}（{self.RV_GN[g]}）' if g else f'{self.streamer_names.get(u, u)} → 未分類') + nv_msg}

    def _rv_list(self, roster):
        """Worker thread. roster＝目前監控名單（畫面執行緒先取好）."""
        gr = self._rv_grades(); rs = [str(x) for x in roster if x]; rl = {x.lower() for x in rs}; cnt = {}; by = {}
        try:
            for u, n, mx in self._web_db('SELECT username,COUNT(*),MAX(started_at) FROM sessions GROUP BY username COLLATE NOCASE'):
                cnt[str(u or '').lower()] = (int(n or 0), str(mx or ''))
        except Exception: pass
        try:
            sz = self._mp4_sizes()
            if sz:
                for sid, u in self._web_db('SELECT id,username FROM sessions'):
                    b = int(sz.get(int(sid), 0) or 0)
                    if b: k = str(u or '').lower(); by[k] = by.get(k, 0) + b
        except Exception: pass
        hlc = {}
        try:                                                                    # TK_V0.8.18.008 最近 14 天精選找到幾段（分析好的場次）
            d14 = datetime.fromtimestamp(time.time() - 14 * 86400).strftime('%Y-%m-%d')
            for sid, u in self._web_db('SELECT id,username FROM sessions WHERE started_at >= ? AND ended_at IS NOT NULL', (d14,)):
                d_ = self._hl_light(int(sid))
                if d_ is None: continue
                x_ = hlc.setdefault(str(u or '').lower(), [0, 0]); x_[0] += len(d_.get('segs') or []); x_[1] += 1
        except Exception: pass
        users = rs + sorted(u for u, x in gr.items() if u.lower() not in rl and isinstance(x, dict) and not x.get('done') and u.lower() in cnt)
        rows = []; PIN_ = self._roster_pins(); NO_ = {u: i for i, u in enumerate(rs, 1)}; PZ_ = dict(self._paused()); NC_ = dict(self._nc())
        for u in users:
            x = gr.get(u) if isinstance(gr.get(u), dict) else {}
            if x.get('done'):
                if u.lower() not in rl: continue
                x = {}                                                          # 處置過又被加回名單：當成新的（未分類）
            n, last = cnt.get(u.lower(), (0, ''))
            try: lt_ = datetime.fromisoformat(str(last)[:19].replace(' ', 'T')).timestamp() if last else 0   # V1.1.03 上次開播（給「幾小時／幾天前」和同等級排序）
            except Exception: lt_ = 0
            rows.append({'u': u, 'name': self.streamer_names.get(u, u), 'g': x.get('g', ''), 'n': n, 'last': last[:16].replace('T', ' '), 'lt': lt_, 'mp4': by.get(u.lower(), 0),
                         'live': self.engine_status.get(u) == 'LIVE', 'mon': u.lower() in rl, 'hl': hlc.get(u.lower()), 'no': NO_.get(u, 0), 'pin': u in PIN_})
            if u in PZ_: rows[-1]['pz'] = 1; rows[-1]['pt'] = PZ_[u]; rows[-1]['pzl'] = _side_module('pzlive').get(self, u)     # V1.1.62 封存中：審核頁收到最下面「封存」那一欄
            if u in NC_: rows[-1]['nc'] = 1                                       # V1.3.01 🔇 不收集資料（紫框）
            try:                                                                # V1.3.24 主播清單的搜尋也找得到主播資料（巨蟹座、台中…）
                pf_ = self._pf_quick(u)
                if pf_: rows[-1]['pf'] = ' '.join(str(x[1]) for x in pf_)
            except Exception: pass
        GD = self._rv_gdefs(); cn = {k: sum(1 for r in rows if r['g'] == k) for k in [x['k'] for x in GD] + ['']}
        F = [r for r in rows if r['g'] == 'F']
        return {'ok': True, 'rows': rows, 'counts': cn, 'f': {'n': len(F), 'sessions': sum(r['n'] for r in F), 'mp4': sum(r['mp4'] for r in F), 'live': sum(1 for r in F if r['live'])},
                'purge': self._rv_purge_pub(), 'pre': self._rv_pre_pub(), 'gdefs': GD, 'st': self._nc_stat(rows)}

    def _rv_thumb_dirs(self):
        """{sid: {檔名雜湊: {高度: 資料夾名}}}（C 槽 _thumbs 只列一次目錄，1 分鐘快取）."""
        c = self.__dict__.get('_rv_td')
        if c and time.time() - c[0] < 60: return c[1], c[2]
        root = self._edit_roots()[0] / '_thumbs'; m = {}
        try:
            for nm in os.listdir(str(root)):
                mm = re.match(r'(\d+)_([0-9a-f]{10})_g(\d+)$', nm)
                if mm: m.setdefault(int(mm.group(1)), {}).setdefault(mm.group(2), {})[int(mm.group(3))] = nm
        except Exception: pass
        self.__dict__['_rv_td'] = (time.time(), root, m)
        return root, m

    def _rv_sess(self, sid, root, td, vbi, step):
        """這場每 2 分鐘一張（只用已經做好的預覽圖）：[(開播後約幾秒, 資料夾, 檔內秒數)].
        V0.8.14 不再查每個 MP4 的長度（不碰 E 槽、不跑 ffprobe）：檔案順序照 MP4 檔名，時間＝前面幾段加起來＋這段的秒數（大概就好）."""
        import hashlib, bisect
        hs = td.get(int(sid)) or {}
        if not hs: return []
        avail = {}
        for hx, tiers in hs.items():
            a = {}
            for h2 in sorted(tiers, key=lambda x: (x != 240, x != 360, x)):        # 小的先（手機上看得快）
                try:
                    for f in os.scandir(str(root / tiers[h2])):                 # Windows 的 scandir 順便給檔案大小（不用多讀硬碟）
                        n_ = f.name
                        if n_.endswith('.jpg') and n_[:-4].isdigit() and int(n_[:-4]) not in a:
                            try: sz_ = f.stat().st_size
                            except Exception: sz_ = 0
                            if sz_ > 300: a[int(n_[:-4])] = (tiers[h2], sz_)
                except Exception: pass
            if a: avail[hx] = a
        if not avail: return []
        names = [p.name for p in (vbi.get(int(sid)) or [])]
        order = []
        for nm in names:
            hx = hashlib.md5(str(nm).encode('utf-8')).hexdigest()[:10]
            if hx in avail and hx not in order: order.append(hx)
        order += sorted(hx for hx in avail if hx not in order)                    # MP4 已經刪掉／搬走，但預覽圖還在
        out = []; base = 0
        for hx in order:
            A = avail[hx]; ks = sorted(A); f = 0; lastt = None
            while f <= ks[-1] + 1:
                i = bisect.bisect_left(ks, f); best = None
                for j in (i - 1, i):
                    if 0 <= j < len(ks) and abs(ks[j] - f) <= 60 and ks[j] != lastt and (best is None or abs(ks[j] - f) < abs(best - f)): best = ks[j]
                if best is not None: out.append((base + best, A[best][0], best, A[best][1])); lastt = best
                f += step
            base += ks[-1] + 30
        return out

    def _rv_snap_index(self):
        """{sid: [截圖資料夾]}：兩個截圖根目錄各列一次（5 分鐘快取），不用每一場各掃一次."""
        c = self.__dict__.get('_rv_sni')
        if c and time.time() - c[0] < 300: return c[1]
        m = {}
        try:
            r = self._snap_ssd_root()
            for d in os.scandir(str(r)):
                mm = re.match(r'session_(\d+)_', d.name)
                if mm and d.is_dir(): m.setdefault(int(mm.group(1)), []).append(Path(d.path))
        except Exception: pass
        try:
            r = self._snap_lib_root()
            for d in os.scandir(str(r)):
                mm = re.search(r'_#(\d{5,})(?:_[2-9])?$', d.name)
                if mm and not self._badp_is(d.path) and d.is_dir(): m.setdefault(int(mm.group(1)), []).append(Path(d.path))
        except Exception: pass
        self.__dict__['_rv_sni'] = (time.time(), m)
        return m

    def _rv_sess_items(self, sid, t0, live, root, td, vbi, sni, step):
        """一場的 (kind, keys, paths)，記在記憶體（下播的 15 分鐘、直播中的 2 分鐘才重算）. TK_V1.0.88 step＝每格幾秒（120／60／30）."""
        sid = int(sid); step = step if step in (30, 60, 120) else 120; ck = sid if step == 120 else (sid, step)
        sc = self.__dict__.setdefault('_rv_sc', {}); c_ = sc.get(ck)
        if c_ and time.time() - c_[0] < (120 if live else 900): return c_[1]
        try: im = self._rv_sess(sid, root, td, vbi, step)
        except Exception: im = []
        if im:                                                                  # V0.8.15 第三格＝圖很小（幾乎全黑／沒畫面）
            v = ('g', [[L, f'g/{d}/{t}'] + ([1] if sz < (2600 if d.endswith('_g240') else 4000 if d.endswith('_g360') else 7000) else []) for L, d, t, sz in im],
                 [str(root / d / f'{t}.jpg') for _L, d, t, _sz in im])
        else:
            sn = []
            for d in sni.get(sid) or []:
                try:
                    for f in os.scandir(str(d)):
                        m = self._SNAP_RE.match(f.name)
                        if m:
                            try: sn.append((datetime.strptime(m.group(1) + m.group(2), '%Y%m%d%H%M%S').timestamp(), f.name, f.path))
                            except Exception: pass
                except Exception: pass
            sn = sorted({x[1]: x for x in sn}.values()); keys = []; paths = []; lt = -1e9
            for t_, nm, p_ in sn:
                if t_ - lt < 100 and len(sn) > 40: continue
                keys.append([round(t_ - t0) if t0 else None, f's/{sid}/{nm}']); paths.append(p_); lt = t_
            if keys: v = ('s', keys, paths)
            else:                                                               # V0.8.15 為什麼沒有圖：還沒轉檔／預覽圖排隊中／純音檔
                try: fl = sid in self._rv_flv_index()
                except Exception: fl = False
                v = ('flv' if fl else 'wait' if vbi.get(sid) else 'audio', [], [])
        sc.pop(ck, None); sc[ck] = (time.time(), v)                            # TK_V0.8.34.029 最多記 600 場（一場的圖清單可能上百 KB；以前上限 2 萬場）
        while len(sc) > 600: sc.pop(next(iter(sc)), None)
        return v

    def _rv_flv_index(self):
        """{sid}：C 槽（和借用的緩衝）上還有 FLV、還沒轉成 MP4 的場次（5 分鐘列一次，只列 SSD）."""
        c = self.__dict__.get('_rv_flvi')
        if c and time.time() - c[0] < 300: return c[1]
        m = set(); roots = []
        try: roots.append(Path(self._ssd_dir()))
        except Exception: pass
        try: roots += [Path(x) for x in self._lend_dirs()]
        except Exception: pass
        for r in roots:
            try:
                for top in os.scandir(str(r)):
                    if not top.is_dir(): continue
                    for d in ([top] if top.name.startswith('session_') else os.scandir(top.path)):
                        mm = re.match(r'session_(\d+)_', d.name)
                        if not mm or not d.is_dir(): continue
                        try:
                            if any(x.name.lower().endswith('.flv') for x in os.scandir(d.path)): m.add(int(mm.group(1)))
                        except Exception: pass
            except Exception: pass
        self.__dict__['_rv_flvi'] = (time.time(), m)
        return m

    def _rv_tl(self, u, limit, fresh, step):
        """Worker thread. 這位主播所有場次（新的在上），每場每 2 分鐘一張；給網頁的 key：g/資料夾/秒 或 s/sid/截圖檔名；給主程式的是路徑.
        TK_V1.0.88 step 60／30 秒：格子會多 2～4 倍，只列最近 60／25 場（手機才拉得動）."""
        u = str(u or '').lstrip('@').strip()
        try: step = int(step)
        except Exception: step = 120
        if step not in (30, 60, 120): step = 120
        if step != 120: limit = min(int(limit), 60 if step == 60 else 25)
        ck_ = u.lower() if step == 120 else f'{u.lower()}|{step}'
        cc = self.__dict__.setdefault('_rv_tlc', {}); c_ = cc.get(ck_)
        if c_ and not fresh and time.time() - c_[0] < 120: return c_[1]
        rows = self._web_db('SELECT id,started_at,ended_at,live_start_epoch FROM sessions WHERE username=? COLLATE NOCASE ORDER BY id DESC', (u,))
        try: busy = set(self._busy_session_ids())
        except Exception: busy = set()
        root, td = self._rv_thumb_dirs(); sni = self._rv_snap_index()
        try: vbi = self._vb_index()
        except Exception: vbi = {}
        try: LAB = dict(self._hl_kw()); LAB.update(self._hl_meta())
        except Exception: LAB = {}
        S = []; n_im = 0
        for sid, st_, en_, lse in rows[:max(1, int(limit))]:
            sid = int(sid)
            try: t0 = float(lse) if lse else datetime.fromisoformat(str(st_)).timestamp()
            except Exception: t0 = 0
            try: t1 = datetime.fromisoformat(str(en_)).timestamp() if en_ else 0
            except Exception: t1 = 0
            try: kind, keys, paths = self._rv_sess_items(sid, t0, sid in busy, root, td, vbi, sni, step)
            except Exception: kind, keys, paths = '', [], []
            n_im += len(keys)
            hl = None
            try:                                                                # TK_V0.8.18.008 這場精選找到幾段、什麼類型
                d_ = self._hl_light(sid)
                if d_ is not None:
                    tc = Counter(t for _a, _b, _s, tg in (d_.get('segs') or []) for t in tg if t in LAB)
                    hl = {'n': len(d_.get('segs') or []), 'tags': [LAB[t][0] for t, _c in tc.most_common(3)]}
            except Exception: hl = None
            S.append({'sid': sid, 't0': round(t0), 'dur': max(0, int(t1 - t0)) if t0 and t1 else 0, 'live': sid in busy, 'kind': kind, 'im': keys, 'p': paths, 'hl': hl})
        x = self._rv_grades().get(u) or {}
        r = {'ok': True, 'u': u, 'name': self.streamer_names.get(u, u), 'g': '' if x.get('done') else x.get('g', ''), 'sessions': S, 'n_im': n_im,
             'more': max(0, len(rows) - int(limit)), 'step': step}
        cc[ck_] = (time.time(), r)
        if len(cc) > 400: cc.pop(next(iter(cc)), None)
        return r

    def _rv_pre_state(self):
        app = QApplication.instance(); st = getattr(app, '_tlm_rvpre', None) if app is not None else self.__dict__.get('_rvpre')
        if st is None:
            st = {'order': [], 'jobs': {}, 'ready': {}, 'skip': {}, 'running': False, 'lock': threading.Lock(), 't': 0}
            try: app._tlm_rvpre = st
            except Exception: self.__dict__['_rvpre'] = st
        return st

    def _rv_pre_set(self, order):
        """網頁／主程式告訴電腦現在清單的順序（第一位＝正在看的那位，最優先）."""
        if self.cfg('rv.off'): return {'ready': [], 'jobs': [], 'left': 0, 'skip': 0, 'off': True}   # TK_V0.8.93 審核暫停：背景不預讀
        st = self._rv_pre_state(); L = []
        for u in order or []:
            u = str(u or '').lstrip('@').strip()
            if u and len(u) <= 80 and u not in L: L.append(u)
        with st['lock']:
            st['order'] = L[:1000]; st['t'] = time.time()
            go = not st['running']
            if go: st['running'] = True
        if go: threading.Thread(target=self._rv_pre_boss, name='TikLiveRvPre', daemon=True).start()
        return self._rv_pre_pub()

    def _rv_pre_pub(self):
        st = self._rv_pre_state(); now = time.time()
        with st['lock']:
            rd = [u for u, t in st['ready'].items() if now - t < 900]
            jobs = [{'u': u, 'name': self.streamer_names.get(u, u), 'done': j.get('done', 0), 'total': j.get('total', 0)} for u, j in st['jobs'].items()]
            left = sum(1 for u in st['order'] if u not in st['ready'] and u not in st['jobs'] and now - st['skip'].get(u, 0) > 600)
        return {'ready': rd, 'jobs': jobs, 'left': left, 'skip': len(st['skip'])}

    def _rv_pre_boss(self):
        st = self._rv_pre_state(); MAXC = 3
        try:
            while True:
                now = time.time()
                if now - st['t'] > 600: break                                   # 10 分鐘沒人在看這頁：停
                with st['lock']:
                    J = st['jobs']
                    for u, j in list(J.items()):
                        if j.get('end'): J.pop(u, None); continue
                        if now - j.get('tp', now) > 20:                         # 20 秒都沒進度：跳過這位（繼續讀的那條會自己結束）
                            j['stop'] = True; st['skip'][u] = now; J.pop(u, None)
                    newest = max(J.values(), key=lambda j: j.get('t0', 0)) if J else None
                    can = len(J) < MAXC and (newest is None or (newest.get('total', 0) and newest.get('done', 0) >= 0.8 * newest['total']) or now - newest.get('t0', now) > 15)
                    nxt = None
                    if can:
                        for u in st['order']:
                            if u in J or now - st['ready'].get(u, 0) < 900 or now - st['skip'].get(u, 0) < 600: continue
                            nxt = u; break
                    if nxt is not None:
                        J[nxt] = {'t0': now, 'tp': now, 'done': 0, 'total': 0}
                        threading.Thread(target=self._rv_pre_job, args=(nxt, J[nxt]), name='TikLiveRvPreJob', daemon=True).start()
                time.sleep(0.3 if nxt is not None or J else 2)
        finally:
            with st['lock']: st['running'] = False

    def _rv_pre_job(self, u, j):
        st = self._rv_pre_state()
        try:
            rows = self._web_db('SELECT id,started_at,live_start_epoch FROM sessions WHERE username=? COLLATE NOCASE ORDER BY id DESC', (u,))[:300]
            j['total'] = len(rows); j['tp'] = time.time()
            try: busy = set(self._busy_session_ids())
            except Exception: busy = set()
            root, td = self._rv_thumb_dirs(); sni = self._rv_snap_index()
            try: vbi = self._vb_index()
            except Exception: vbi = {}
            for i, (sid, st_, lse) in enumerate(rows):
                if j.get('stop'): return
                try: t0 = float(lse) if lse else datetime.fromisoformat(str(st_)).timestamp()
                except Exception: t0 = 0
                try: self._rv_sess_items(int(sid), t0, int(sid) in busy, root, td, vbi, sni)
                except Exception: pass                                          # 這一場讀不出來：跳過
                j['done'] = i + 1; j['tp'] = time.time()
                time.sleep(0.01)
            if not j.get('stop'):
                self._rv_tl(u, fresh=True)
                with st['lock']: st['ready'][u] = time.time()
        except Exception:
            with st['lock']: st['skip'][u] = time.time()
        finally: j['end'] = True

    def _rv_img_path(self, key):
        """g/資料夾/秒 → C 槽預覽圖；s/sid/截圖檔名 → 截圖. 只認得這兩種（不能跳出資料夾）."""
        k = str(key or '')
        m = re.fullmatch(r'g/(\d+_[0-9a-f]{10}_g)(\d+)/(\d+)', k)
        if m:
            root = self._edit_roots()[0] / '_thumbs'; t = int(m.group(3))
            p = root / (m.group(1) + m.group(2)) / f'{t}.jpg'
            if p.is_file(): return p
            for h2 in (240, 360, 720):                                          # V0.8.15 那張被換掉了：同一秒別的大小、或前後 1 分鐘內的
                q_ = root / f'{m.group(1)}{h2}' / f'{t}.jpg'
                if q_.is_file(): return q_
            for dt in (30, -30, 60, -60):
                for h2 in (int(m.group(2)), 240, 360, 720):
                    q_ = root / f'{m.group(1)}{h2}' / f'{t + dt}.jpg'
                    if t + dt >= 0 and q_.is_file(): return q_
            return None
        m = re.fullmatch(r's/(\d+)/([^/\\]+)', k)
        if m: return self._snap_file(int(m.group(1)), m.group(2))
        return None

    def _rv_batch(self, keys):
        """V0.8.15 一次給一批（最多 40 張，base64）：手機不用開幾百個連線；拿不到的回空字串（網頁會重試）."""
        import base64
        out = []
        for k in list(keys or [])[:40]:
            try:
                p = self._rv_img_path(k); b = p.read_bytes() if p is not None else b''
                out.append(('data:image/jpeg;base64,' + base64.b64encode(b).decode('ascii')) if len(b) > 300 else '')
            except Exception: out.append('')
        return {'ok': True, 'im': out}

    def _rv_purge_pub(self):
        st = self._rv_purge_state(); p = self._purge_state()
        return {'running': bool(st.get('running')), 'done': st.get('done', 0), 'total': st.get('total', 0), 'cur': st.get('cur', ''),
                'stage': p.get('stage', '') if p.get('running') else '', 'ok': list(st.get('ok') or [])[-50:], 'err': list(st.get('err') or [])[-20:],
                'gb': round(sum(float(x.get('gb') or 0) for x in (st.get('ok') or [])), 1), 't1': st.get('t1')}

    def _rv_purge_start(self, only):
        """畫面執行緒：開始處置（F 的主播一位一位刪：影片、錄音、截圖、場次、留言、禮物、觀眾紀錄，並停止監控）. 剪輯成品永遠不刪.
        TK_V1.0.88 only＝只處置這一位（檔案總管／審核長按「刪除主播」；網頁會先把他標 F）."""
        st = self._rv_purge_state()
        if st.get('running'): return {'ok': False, 'message': '上一次處置還在跑，等它刪完再按一次'}
        gr = self._rv_grades(); F = sorted(u for u, x in gr.items() if isinstance(x, dict) and x.get('g') == 'F' and not x.get('done'))
        if only:
            ou = str(only).lstrip('@').strip().lower(); F = [u for u in F if u.lower() == ou]
            if not F: return {'ok': False, 'message': '這位還沒標 F（或已經刪過了）'}
        if not F: return {'ok': False, 'message': '沒有標 F 的主播'}
        st.clear(); st.update(running=True, total=len(F), done=0, cur='', ok=[], err=[], t0=time.time(), cancel=False)
        def ydrop_(F=F):                                                        # TK_V0.8.34.006 這些主播排著要上傳 YouTube 的先拿掉（反正要整位刪）
            try:
                ids_ = []
                for i0 in range(0, len(F), 200):
                    ch = F[i0:i0 + 200]; ids_ += [int(r_[0]) for r_ in self._web_db(f"SELECT id FROM sessions WHERE username COLLATE NOCASE IN ({','.join('?' * len(ch))})", tuple(ch)) or []]
                if ids_: self._yt_drop_wait(ids_, '主播標 F 處置，不傳'); self._yt_out_after(drop=ids_)
            except Exception: pass
        threading.Thread(target=ydrop_, name='TikLiveRvYtDrop', daemon=True).start()
        threading.Thread(target=self._rv_purge_worker, args=(F,), name='TikLiveRvPurge', daemon=True).start()
        self._wd_log(f'主播審核：開始處置 {len(F)} 位 F（刪除全部資料、停止監控）')
        return {'ok': True, 'n': len(F), 'message': f'開始處置 {len(F)} 位（背景一位一位慢慢刪，監控照常）'}

    def _rv_purge_worker(self, F):
        st = self._rv_purge_state()
        try:
            for i, u in enumerate(F):
                if st.get('cancel'): st['err'].append(f'取消了，後面 {len(F) - i} 位沒處置'); break
                nm = self.streamer_names.get(u, u); st['cur'] = nm
                for _ in range(36000):                                           # 別的刪除（例如整理 MP4）還在跑：等它
                    if not self._purge_state().get('running'): break
                    time.sleep(1)
                r = {}
                for _t in range(60):
                    ev = threading.Event(); box = {}
                    def go(u=u, box=box, ev=ev):
                        try: box['r'] = self.purge_streamer(u)
                        except Exception as ex: box['r'] = {'ok': False, 'message': f'{type(ex).__name__}: {ex}'}
                        ev.set()
                    self._ui_call.emit(go); ev.wait(120); r = box.get('r') or {'ok': False, 'message': '主程式沒有回應'}
                    if r.get('ok') or '還在刪除中' not in str(r.get('message', '')): break
                    time.sleep(5)
                if not r.get('ok'): st['err'].append(f"{nm} @{u}：{r.get('message', '')}"); st['done'] = i + 1; continue
                time.sleep(1)
                for _ in range(86400):
                    if not self._purge_state().get('running'): break
                    time.sleep(1)
                res = self._purge_state().get('result') or {}
                st['ok'].append({'u': u, 'name': nm, 'sessions': int(res.get('sessions') or 0), 'rows': int(res.get('rows') or 0), 'gb': round(float(res.get('bytes') or 0) / 1e9, 2),
                                 'errs': len(res.get('errors') or [])})
                gr = self._rv_grades()
                with _RV_LOCK: gr[u] = {'g': 'F', 't': (gr.get(u) or {}).get('t'), 'done': round(time.time())}
                try: self._rv_save()
                except Exception: pass
                self.__dict__.get('_rv_tlc', {}).pop(u.lower(), None)
                st['done'] = i + 1
                time.sleep(3)                                                    # 一位刪完喘口氣，不連續占著硬碟
        except Exception: self._ui_error('主播審核：處置')
        finally:
            st['running'] = False; st['cur'] = ''; st['t1'] = round(time.time())
            try: self._wd_log(f"主播審核：處置完成 {len(st.get('ok') or [])} 位，{sum(float(x.get('gb') or 0) for x in (st.get('ok') or [])):.1f} GB" + (f"；{len(st['err'])} 個問題" if st.get('err') else ''))
            except Exception: pass

    def _vg_play_dialog(self, path, pos, title, drag):
        """小播放視窗（影片快速瀏覽 v2 點兩下、剪好的影片）。"""
        self._pause_all_players()
        dlg = QDialog(self); dlg.setWindowTitle(title); dlg.resize(560, 860); dlg.setAttribute(Qt.WA_DeleteOnClose, True); v = QVBoxLayout(dlg)
        vs = VideoSurface(); v.addWidget(vs, 1); vs.set_available(True, '')
        pl = QMediaPlayer(dlg); ao = QAudioOutput(dlg); pl.setAudioOutput(ao); ao.setVolume(0.8); pl.setVideoSink(vs.sink)
        r = QHBoxLayout(); pp = QPushButton('⏸'); sl = QSlider(Qt.Horizontal); sl.setRange(0, 1000); tl = QLabel('0:00:00'); r.addWidget(pp); r.addWidget(sl, 1); r.addWidget(tl); v.addLayout(r)
        def tog(): pl.pause() if pl.playbackState() == QMediaPlayer.PlaybackState.PlayingState else pl.play()
        pp.clicked.connect(tog)
        pl.playbackStateChanged.connect(lambda s: pp.setText('⏸' if s == QMediaPlayer.PlaybackState.PlayingState else '▶'))
        def pos_ch(ms):
            d = max(1, pl.duration())
            if not sl.isSliderDown(): sl.setValue(int(ms * 1000 / d))
            tl.setText(fmt_elapsed(int(ms / 1000)) + ' / ' + fmt_elapsed(int(d / 1000)))
        pl.positionChanged.connect(pos_ch); sl.sliderReleased.connect(lambda: pl.setPosition(int(sl.value() / 1000 * max(1, pl.duration()))))
        st = {'seek': float(pos or 0)}
        def ms_ch(s):
            if s == QMediaPlayer.MediaStatus.LoadedMedia and st['seek'] > 0: pl.setPosition(int(st['seek'] * 1000)); st['seek'] = 0
        pl.mediaStatusChanged.connect(ms_ch)
        dlg.finished.connect(lambda _r: (pl.stop(), pl.setSource(QUrl())))
        if drag > 0:                                                            # 畫面上左右拖：快轉／倒退（最多 drag 秒）
            vs.drag_max = float(drag)
            vs.dragSeek.connect(lambda sec: pl.setPosition(max(0, min(max(0, pl.duration() - 300), pl.position() + int(sec * 1000)))))
        pl.setSource(QUrl.fromLocalFile(str(path))); pl.play(); dlg.show()

    def _vg_dups(self, sid):
        """每 30 秒一張的預覽圖裡，連續 3 張以上一模一樣（同一個檔案內容）＝那段跳不過去.
        {'runs': [{'a': 開播第幾秒（第一張）, 'b': 最後一張, 'n': 幾張, 'nm': 檔名, 'fa': 檔案內第幾秒}], 'have': 有圖的張數, 'total'}."""
        import hashlib
        sid = int(sid); root = self._edit_roots()[0] / '_thumbs'; hc = self.__dict__.setdefault('_dup_hc', {})
        try: R = self._hist_ranges(sid)
        except Exception: R = []
        runs = []; have = 0; tot = 0
        for a, b, nm, off in R:
            base = f"{sid}_{hashlib.md5(str(nm).encode('utf-8')).hexdigest()[:10]}_g"; dirs = [root / f'{base}{h}' for h in (360, 240, 720)]
            f = math.ceil(float(off) / 30) * 30; f1 = float(off) + (b - a); prev = None; cur = None
            while f < f1 - 0.5:
                tot += 1; hv = None
                for d in dirs:
                    p = d / f'{int(f)}.jpg'
                    try:
                        stt = p.stat(); k = (str(p), stt.st_size, int(stt.st_mtime))
                        hv = hc.get(k)
                        if hv is None:
                            hv = hashlib.md5(p.read_bytes()).hexdigest(); hc[k] = hv
                            if len(hc) > 50000: hc.clear()
                        break
                    except Exception: continue
                L = f - off + a
                if hv is not None:
                    have += 1
                    if hv == prev and cur is not None: cur['b'] = L; cur['n'] += 1
                    else:
                        if cur and cur['n'] >= 3: runs.append(cur)
                        cur = {'a': L, 'b': L, 'n': 1, 'nm': nm, 'fa': f, 'h': (dirs[0].name)}
                    prev = hv
                f += 30
            if cur and cur['n'] >= 3: runs.append(cur)
        return {'ok': True, 'runs': [{k: v for k, v in r.items() if k != 'h'} for r in runs], 'have': have, 'total': tot}

    def _vg_step(self, sid):
        """V1.5.13 使用者 12/19：預覽圖新場次每 15 秒一張（審核看得比較密），舊的維持 30 秒（不重做）。不再做每 2 秒圖（找跳舞交給 AI）."""
        try: cut = int(self._jh_load('cfg', {}).get('vg15_sid') or 0)
        except Exception: cut = 0
        return 15 if cut > 0 and int(sid) > cut else 30

    def _phr_db(self):
        c = self.__dict__.get('_phr_c')
        if c is not None: return c
        try: d = json.loads(self._phr_db_path().read_text(encoding='utf-8')); d = d if isinstance(d, dict) else {}
        except Exception: d = _json_rescue(self._phr_db_path()); d = d if isinstance(d, dict) else {}   # TK_V1.0.17
        d.setdefault('items', {}); self._phr_c = d; return d

    def _phr_save(self):
        lk = self.__dict__.setdefault('_phr_lk', threading.Lock())
        with lk:
            try:
                p = self._phr_db_path(); p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp')
                tp.write_text(json.dumps(self._phr_db(), ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)
            except Exception: pass
        try: self.__dict__.get('_web_rf_cache', {}).clear()
        except Exception: pass

    def _phr_cfg(self):
        g = lambda k, d: self.ui_settings.value(k, d)
        try: day = max(5, min(400, int(g('phr_day', 30))))
        except Exception: day = 30
        try: quiet = max(5, min(400, int(g('phr_quiet', 120))))
        except Exception: quiet = 120
        try: bz = max(30, min(95, int(g('phr_busy', 70))))
        except Exception: bz = 70
        return {'day': day, 'quiet': quiet, 'night_only': str(g('phr_night_only', '0')) == '1', 'busy': bz, 'donemove': str(g('phr_donemove', '1')) == '1', 'autodel': str(g('phr_autodel', '1')) == '1', 'autounk': str(g('phr_autounk', '1')) == '1'}

    def _phr_cfg_set(self, d):
        try:
            if 'day' in d: self.ui_settings.setValue('phr_day', str(max(5, min(400, int(d['day'])))))
            if 'quiet' in d: self.ui_settings.setValue('phr_quiet', str(max(5, min(400, int(d['quiet'])))))
            if 'night_only' in d: self.ui_settings.setValue('phr_night_only', '1' if d['night_only'] else '0')
            if 'busy' in d: self.ui_settings.setValue('phr_busy', str(max(30, min(95, int(d['busy'])))))
            if 'donemove' in d: self.ui_settings.setValue('phr_donemove', '1' if d['donemove'] else '0')
            if 'autodel' in d: self.ui_settings.setValue('phr_autodel', '1' if d['autodel'] else '0')
            if 'autounk' in d: self.ui_settings.setValue('phr_autounk', '1' if d['autounk'] else '0')
            if d.get('donemove'): self._phr_done_sweep()
        except Exception as ex: return {'ok': False, 'message': str(ex)}
        c = self._phr_cfg(); return {'ok': True, 'cfg': c, 'message': f'影片庫硬碟忙碌度保持在 {c["busy"]}% 以下；最快 白天 {c["day"]}／深夜 {c["quiet"]} MB/s' + ('，只在深夜複製' if c['night_only'] else '')}

    def _phr_rate(self):
        """現在的限速（bytes/s）和原因."""
        c = self._phr_cfg(); quiet, nrec = self._phr_quiet()
        if c['night_only'] and not quiet: return 0, f'設定成只在深夜／沒人直播時複製（現在 {nrec} 部在錄影），先等'
        r = c['quiet'] if quiet else c['day']; why = ('深夜／沒什麼人直播' if quiet else f'有 {nrec} 部在錄影') + f'：最快 {r} MB/s'
        try:
            lane = getattr(QApplication.instance(), '_tlm_hdd_lane', None)
            if lane is not None and getattr(lane, 'cur', None) and not getattr(lane, 'dead', False): r = min(r, 10); why = '影片庫硬碟正在搬檔／轉檔：先放慢到 10 MB/s'
        except Exception: pass
        try:
            if self._busy_guard()[0]: r = min(r, 10); why = '電腦忙：先放慢到 10 MB/s'
        except Exception: pass
        return r * 1024 * 1024, why

    def _phr_disk_busy(self):
        """影片庫那顆硬碟現在的忙碌度（跟工作管理員「使用時間」一樣，0～100%）；讀不到＝None."""
        try:
            sm = getattr(self, 'sysmon', None); d = (sm.data if sm else {}) or {}
            if not d.get('t') or time.time() - float(d.get('t') or 0) > 30: return None
            drv = (Path(self._lib_root()).drive or '').upper()[:2]
            return next((float(v) for k, v in (d.get('disk_busy') or {}).items() if str(k).upper()[:2] == drv), None)
        except Exception: return None

    def _phr_drives(self):
        """可以選的磁碟（Windows：每個磁碟代號、類型、名稱、可用空間）."""
        out = []
        if os.name == 'nt':
            try:
                k32 = ctypes.windll.kernel32; mask = k32.GetLogicalDrives()
                for i in range(26):
                    if not mask >> i & 1: continue
                    d = chr(65 + i) + ':\\'; t = k32.GetDriveTypeW(d)
                    if t not in (2, 3): continue
                    nb = ctypes.create_unicode_buffer(261)
                    try: k32.GetVolumeInformationW(d, nb, 261, None, None, None, None, 0)
                    except Exception: pass
                    try: du = shutil.disk_usage(d); fr, tot = du.free, du.total
                    except Exception: fr = tot = 0
                    out.append({'path': d, 'd': d[:2], 'label': nb.value or '', 'usb': t == 2, 'free': fr, 'total': tot})
            except Exception: pass
        else:
            for d in (str(Path(PACKAGE_ROOT)), str(Path.home())):
                try: du = shutil.disk_usage(d); out.append({'path': d, 'd': d, 'label': '', 'usb': False, 'free': du.free, 'total': du.total})
                except Exception: pass
        lib = (Path(self._lib_root()).drive or '').upper()
        for x in out: x['lib'] = bool(lib) and x['d'].upper() == lib
        return {'ok': True, 'drives': out}

    def _phr_browse(self, path):
        """只讀：列出一個資料夾裡的子資料夾和影片檔."""
        try:
            p = Path(str(path or ''))
            if not str(path) or not p.is_dir(): return {'ok': False, 'message': '資料夾不存在'}
            known = self._phr_known(); dirs = []; files = []
            for e in os.scandir(p):
                try:
                    if e.name.startswith('$') or e.name in ('System Volume Information',): continue
                    if e.is_dir(follow_symlinks=False): dirs.append(e.name); continue
                    if not e.name.lower().endswith(self.PHR_VIDEO_EXT): continue
                    st_ = e.stat(); files.append({'name': e.name, 'size': st_.st_size, 'mt': int(st_.st_mtime), 't0': self._phr_name_time(e.name), 'done': (e.name.lower(), st_.st_size) in known})
                except Exception: continue
            dirs.sort(key=str.lower); files.sort(key=lambda f: f['name'].lower())
            par = str(p.parent) if p.parent != p else ''
            return {'ok': True, 'path': str(p), 'parent': par, 'dirs': dirs[:2000], 'files': files[:5000]}
        except Exception as ex: return {'ok': False, 'message': f'讀不到這個資料夾：{ex}'}

    def _phr_import(self, paths):
        """把選的檔排進複製佇列（程式自己限速複製到影片庫的「_手機錄屏\\_待歸檔」；原本的檔不動）."""
        S = self._phr_cstate(); known = self._phr_known(); inq = {str(x['src']).lower() for x in S['q']} | ({str(S['cur']['src']).lower()} if S.get('cur') else set())
        inq_ns = {(str(x['name']).lower(), int(x['size'])) for x in S['q']} | ({(str(S['cur']['name']).lower(), int(S['cur']['size']))} if S.get('cur') else set())   # TK_V0.9.83 同名同大小＝重複
        add = 0; skip = []; moved = 0
        for p in paths:
            try:
                fp = Path(str(p))
                if not fp.is_file() or not fp.name.lower().endswith(self.PHR_VIDEO_EXT): skip.append(f'{fp.name}：不是影片檔'); continue
                sz = fp.stat().st_size
                if (fp.name.lower(), sz) in known:
                    mv = self._phr_done_move(fp, sz, '之前就匯入過')                                    # TK_V0.9.90
                    if mv: moved += 1
                    skip.append(f'{fp.name}：匯入過了（檔名、大小都一樣，跳過）' + ('，原檔已搬到 _Done move' if mv else '')); continue
                if str(fp).lower() in inq or (fp.name.lower(), sz) in inq_ns: skip.append(f'{fp.name}：已經在排隊（檔名、大小都一樣，跳過）'); continue
                inq_ns.add((fp.name.lower(), sz))
                S['q'].append({'src': str(fp), 'name': fp.name, 'size': sz, 'done': 0, 't': time.time()}); add += 1
            except Exception as ex: skip.append(f'{p}：{ex}')
        if add: self._phr_qsave()
        if add and not S['running']:
            S['running'] = True; threading.Thread(target=self._phr_copy_worker, name='TikLivePhoneRecCopy', daemon=True).start()
        tot = sum(x['size'] for x in S['q'])
        return {'ok': bool(add or moved) or not skip, 'added': add, 'moved': moved, 'skip': skip[:20], 'message': (f'排進 {add} 個（{tot / 1e9:.1f} GB），程式會限速慢慢複製' if add else ('沒有要匯入的' if not moved else '')) + (f'{"；" if add else ""}{moved} 個已經傳好的原檔搬到「資料夾_Done move」' if moved else '') + (f'；{len(skip) - moved} 個略過' if len(skip) > moved else '')}

    def _phr_qsave(self):
        """TK_V0.9.83 複製佇列存起來：熱更新／重開後接著複製（做到一半的從斷掉的地方續傳）."""
        S = self._phr_cstate()
        try:
            p = self._phr_qpath(); tp = p.with_suffix('.tmp')
            tp.write_text(json.dumps([{k: x.get(k) for k in ('src', 'name', 'size', 't')} for x in S['q']], ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)
        except Exception: pass

    def _phr_resume(self):
        """新視窗（熱更新後／重開）：佇列裡還有沒複製完的 → 接著做."""
        S = self._phr_cstate()
        if not S['running'] and S['q'] and not getattr(self, '_handoff', False):    # TK_V0.9.90 USB 拔掉後插回來：接著複製
            try: back = Path(S['q'][0]['src']).exists()
            except Exception: back = False
            if back:
                S['msg'] = '外接硬碟插回來了，接著複製'; S['running'] = True
                threading.Thread(target=self._phr_copy_worker, name='TikLivePhoneRecCopy', daemon=True).start()
            return
        if S['running'] or S['q'] or getattr(self, '_handoff', False): return
        try: self._phr_done_sweep()                                             # TK_V0.9.90 以前傳好的原檔也搬到 _Done move
        except Exception: pass
        try: L = json.loads(self._phr_qpath().read_text(encoding='utf-8'))
        except Exception:
            L = _json_rescue(self._phr_qpath())                                # TK_V1.0.18
            if L is None: return
        if not isinstance(L, list) or not L: return
        S['q'] = [dict(x, done=0) for x in L if isinstance(x, dict) and x.get('src')]
        if not S['q']: return
        S['msg'] = f'接著複製（上次還剩 {len(S["q"])} 個）'; S['running'] = True
        threading.Thread(target=self._phr_copy_worker, name='TikLivePhoneRecCopy', daemon=True).start()

    def _phr_copy_worker(self):
        S = self._phr_cstate(); self._phr_qsave()
        try:
            while S['q'] and not getattr(self, '_handoff', False):
                J = S['q'][0]; S['cur'] = J
                try: self._phr_copy_one(J, S)
                except Exception as ex:
                    if getattr(self, '_handoff', False) or getattr(QApplication.instance(), '_tlm_closing', False): break   # 熱更新／關程式：留在佇列，下次續傳
                    try: gone = not Path(J['src']).exists()
                    except Exception: gone = True
                    if gone:                                                    # TK_V0.9.90 USB 拔掉了：整個佇列留著，插回來從斷掉的地方接著複製（.part 續傳）
                        S['msg'] = f'⏸ 外接硬碟拔掉了（{J["name"]} 複製到 {J.get("done", 0) / 1e9:.2f} GB）：插回來會自動接著複製'; S['usb_gone'] = time.time()
                        S.setdefault('notes', []).append({'t': int(time.time()), 'msg': S['msg']}); S['notes'] = S['notes'][-50:]
                        break
                    J['err'] = str(ex)
                S['q'].pop(0); S['cur'] = None; self._phr_qsave(); S['done'].append({k: J.get(k) for k in ('name', 'size', 'err', 'ok', 't', 'skip', 'renamed')}); S['done'] = S['done'][-50:]
                if J.get('err'): S.setdefault('notes', []).append({'t': int(time.time()), 'msg': f'✖ {J["name"]} 沒複製成功：{J["err"]}（繼續複製下一個）'}); S['notes'] = S['notes'][-50:]
        finally:
            S['running'] = False; S['cur'] = None; S['mbps'] = 0.0
        self._phr_kick()
        try: self._phr_done_sweep()
        except Exception: pass

    def _phr_copy_one(self, J, S):
        inbox = self._phr_inbox(); inbox.mkdir(parents=True, exist_ok=True)
        src = Path(J['src']); dst = inbox / src.name; k = 2
        same = [x for x in self._phr_db()['items'].values() if str(x.get('orig') or '').lower() == src.name.lower()]
        if any(int(x.get('size') or 0) == int(J['size']) for x in same):
            J['ok'] = True; J['skip'] = '檔名、大小都一樣：重複，跳過'; S['msg'] = f'略過 {J["name"]}（重複）'
            if self._phr_done_move(src, J['size'], '之前就匯入過'): J['skip'] += '（原檔已搬到 _Done move）'
            return
        if same or dst.exists():                                                # TK_V0.9.83 同名但大小不一樣：改名成「檔名 (2)」照樣複製，記下來告訴你
            dst = inbox / f'{src.stem} ({k}){src.suffix}'
            while dst.exists() or any(str(x.get('saved_as') or '').lower() == dst.name.lower() for x in self._phr_db()['items'].values()): k += 1; dst = inbox / f'{src.stem} ({k}){src.suffix}'
            J['renamed'] = dst.name
            S.setdefault('notes', []).append({'t': int(time.time()), 'msg': f'同名但大小不一樣：{src.name}（{J["size"] / 1e9:.2f} GB）→ 改名成 {dst.name}'}); S['notes'] = S['notes'][-50:]
        part = dst.with_name(dst.name + '.part')
        start = 0
        if part.exists():                                                       # TK_V0.9.83 上次做到一半：從那裡接著（等舊視窗真的停了，5 秒沒動再接）
            for _w in range(30):
                try:
                    if time.time() - part.stat().st_mtime > 5: break
                except Exception: break
                time.sleep(1)
            try: start = part.stat().st_size if part.stat().st_size <= J['size'] else 0
            except Exception: start = 0
        try: du_ = shutil.disk_usage(str(inbox)); fr = du_.free; keep = min(50 * 1024 ** 3, du_.total * 0.05)
        except Exception: fr = 1 << 50; keep = 0
        if fr < J['size'] - start + keep: raise RuntimeError(f'影片庫硬碟剩 {fr / 1e9:.0f} GB，不夠（複製完至少要留 {keep / 1e9:.0f} GB）')
        CH = 4 * 1024 * 1024; t0 = time.time(); sent = start; win_t = time.time(); win_b = 0; since_sync = 0
        MB = 1024 * 1024; ar = float(S.get('ar') or 10 * MB); adj_t = 0.0                # TK_V0.9.81 看影片庫硬碟忙碌度自動調速：忙就降、閒就慢慢加（上限照白天／深夜設定）
        if start: S.setdefault('notes', []).append({'t': int(time.time()), 'msg': f'續傳 {J["name"]}：從 {start / 1e9:.2f} GB 接著複製'}); S['notes'] = S['notes'][-50:]
        with open(src, 'rb', buffering=0) as fi, open(part, 'ab' if start else 'wb', buffering=0) as fo:
            if start: fi.seek(start)
            while True:
                if getattr(self, '_handoff', False) or getattr(QApplication.instance(), '_tlm_closing', False): raise RuntimeError('程式關閉，下次再複製')
                cap, why = self._phr_rate()
                if cap <= 0: S['msg'] = why; S['mbps'] = 0.0; time.sleep(30); win_t = time.time(); win_b = 0; continue
                if time.time() - adj_t >= 2:
                    adj_t = time.time(); bz = self._phr_disk_busy(); tgt = self._phr_cfg()['busy']; S['busy'] = bz; S['tgt'] = tgt
                    if bz is None: ar = min(ar, 20 * MB)                                          # 量不到忙碌度：保守一點
                    elif bz > tgt + 10: ar = max(2 * MB, ar * 0.6)
                    elif bz > tgt: ar = max(2 * MB, ar * 0.85)
                    elif bz < tgt - 20: ar = min(cap, ar + max(2 * MB, ar * 0.15))
                    elif bz < tgt - 8: ar = min(cap, ar + MB)
                    ar = min(ar, cap); S['ar'] = ar
                rate = min(cap, ar)
                if S.get('busy') is not None: why = f'影片庫硬碟忙碌 {S["busy"]:.0f}%（目標 ≤ {S["tgt"]}%）→ {rate / MB:.0f} MB/s；' + why
                b = fi.read(CH)
                if not b: break
                fo.write(b); sent += len(b); win_b += len(b); since_sync += len(b); J['done'] = sent
                if since_sync >= 256 * 1024 * 1024:                                 # 每 256 MB 確實寫進硬碟（不讓 Windows 一次堆一大包突然寫）
                    try: os.fsync(fo.fileno())
                    except Exception: pass
                    since_sync = 0
                el = time.time() - win_t; need = win_b / rate
                if need > el: time.sleep(need - el)
                if time.time() - win_t > 2: S['mbps'] = round(win_b / (time.time() - win_t) / 1048576, 1); win_t = time.time(); win_b = 0
                S['msg'] = f'複製 {J["name"]}：{sent / 1e9:.2f} / {J["size"] / 1e9:.2f} GB · {why}'
            try: os.fsync(fo.fileno())
            except Exception: pass
        if part.stat().st_size != J['size']:
            try: part.unlink()
            except Exception: pass
            raise RuntimeError('複製後大小不一樣（USB 拔掉了？）')
        os.replace(str(part), str(dst))
        try: os.utime(str(dst), (src.stat().st_atime, src.stat().st_mtime))
        except Exception: pass
        J['ok'] = True; S['msg'] = f'✔ {J["name"]} 複製好了（{J["size"] / 1e9:.2f} GB，{(time.time() - t0) / 60:.1f} 分鐘）'
        iid = self._phr_add(dst, src.name, J['size'], src=str(src))
        if J.get('renamed') and iid:
            try: self._phr_db()['items'][iid]['saved_as'] = dst.name; self._phr_save()
            except Exception: pass
        nd = self._phr_done_move(src, J['size'], '複製好了、大小核對過')       # TK_V0.9.90 原檔搬到「原資料夾_Done move」
        if nd and iid:
            try: it_ = self._phr_db()['items'][iid]; it_['from'] = nd; it_['done_moved'] = int(time.time()); self._phr_save(); J['moved'] = nd
            except Exception: pass
        try: self._wd_log(f'📱 手機錄屏匯入：{src} → {dst}（{J["size"] / 1e9:.2f} GB）')
        except Exception: pass

    def _phr_done_dir(self, src):
        """TK_V0.9.90 原檔傳好後搬去的資料夾：同一顆硬碟、跟原資料夾並排，名稱＝原資料夾_Done move（磁碟根目錄就是 _Done move）."""
        par = Path(src).parent
        if par.name.endswith(self.PHR_DONE_SUFFIX): return None              # 已經在 _Done move 裡
        try:                                                                    # TK_V0.9.90 在 X:\TIKLIVE ScreenRecord Files（含子資料夾）裡 → 一律搬到 X:\TIKLIVE ScreenRecord Files_Done move（子資料夾照原樣）
            sp = str(Path(src)).lower()
            for root in self._phr_usb_roots():
                rp = str(Path(root)).lower()
                if sp.startswith(rp + os.sep.lower()) or sp.startswith(rp + '/'):
                    rel = Path(src).parent.relative_to(Path(root)) if Path(src).parent != Path(root) else Path('')
                    if any(x.endswith(self.PHR_DONE_SUFFIX) for x in rel.parts): return None
                    return Path(str(Path(root)) + self.PHR_DONE_SUFFIX) / rel
        except Exception: pass
        if par.parent == par: return par / '_Done move'                       # 磁碟根目錄 → X:\_Done move
        return par.parent / f'{par.name}{self.PHR_DONE_SUFFIX}'

    def _phr_done_move(self, src, size, why):
        """TK_V0.9.90 確定已經傳好（影片庫裡有一樣大小的那份）→ 把外接硬碟上的原檔「改名搬到」原資料夾_Done move。
        只在同一顆硬碟內改名（瞬間完成、不重新複製），絕不刪除；搬不動就記一筆，原檔留著."""
        if str(self.ui_settings.value('phr_donemove', '1')) != '1': return None
        try:
            p = Path(str(src))
            if not p.is_file() or p.stat().st_size != int(size): return None
            dd = self._phr_done_dir(p)
            if dd is None: return None
            dd.mkdir(parents=True, exist_ok=True)
            dst = dd / p.name; k = 2
            while dst.exists(): dst = dd / f'{p.stem} ({k}){p.suffix}'; k += 1   # 裡面已經有同名的：存成「檔名 (2)」，不覆蓋
            os.rename(str(p), str(dst))                                          # 同一顆硬碟：只是改名；跨硬碟會丟錯誤 → 不搬
            try: self._wd_log(f'📱 手機錄屏原檔已傳好，搬到 {dst}（{why}）')
            except Exception: pass
            return str(dst)
        except Exception as ex:
            S = self._phr_cstate(); S.setdefault('notes', []).append({'t': int(time.time()), 'msg': f'⚠ {Path(str(src)).name} 傳好了，但原檔沒辦法搬到「_Done move」：{ex}（原檔留在原處，沒有刪）'}); S['notes'] = S['notes'][-50:]
            return None

    def _phr_done_sweep(self):
        """TK_V0.9.90 以前已經傳好的（影片庫有紀錄、外接硬碟上原檔還在、大小一樣）→ 一次搬到 _Done move。背景、只做改名."""
        if getattr(self, '_phr_sweeping', False): return
        self._phr_sweeping = True
        def run():
            n = 0
            try:
                D = self._phr_db(); ch = False
                for it in list(D['items'].values()):
                    fr = str(it.get('from') or '')
                    if not fr or it.get('done_moved'): continue
                    try:
                        if not Path(fr).is_file(): continue
                    except Exception: continue
                    nd = self._phr_done_move(fr, it.get('size') or 0, '之前就傳好的')
                    if nd: it['from'] = nd; it['done_moved'] = int(time.time()); ch = True; n += 1
                if ch: self._phr_save()
                if n:
                    S = self._phr_cstate(); S.setdefault('notes', []).append({'t': int(time.time()), 'msg': f'📦 之前就傳好的 {n} 支原檔，已搬到各自的「原資料夾_Done move」（沒有刪除）'}); S['notes'] = S['notes'][-50:]
            except Exception: pass
            finally: self._phr_sweeping = False
        threading.Thread(target=run, name='TikLivePhoneRecDoneMove', daemon=True).start()

    def _phr_add(self, path, orig, size, src):
        import hashlib
        D = self._phr_db(); iid = hashlib.md5(f'{orig.lower()}|{size}'.encode('utf-8')).hexdigest()[:12]
        if iid in D['items']: return iid
        D['items'][iid] = {'id': iid, 'orig': orig, 'size': int(size), 'path': str(path), 'from': src, 'st': 'wait', 't': int(time.time()), 'start': self._phr_name_time(orig)}
        self._phr_save(); return iid

    def _phr_scan_inbox(self):
        """你自己丟進「_待歸檔」的檔也算（不經過匯入）."""
        try:
            ib = self._phr_inbox()
            if not ib.is_dir(): return
            have = {str(Path(x.get('path') or '')).lower() for x in self._phr_db()['items'].values()}
            for e in os.scandir(ib):
                if not e.is_file() or not e.name.lower().endswith(self.PHR_VIDEO_EXT) or e.path.lower() in have: continue
                try: st_ = e.stat()
                except Exception: continue
                if time.time() - st_.st_mtime < 120: continue                       # 還在複製中
                self._phr_add(Path(e.path), e.name, st_.st_size)
        except Exception: pass

    def _phr_tick(self):
        try: self._phr_resume()
        except Exception: pass
        if time.time() - self.__dict__.get('_phr_at', 0) >= 60 and not self.__dict__.get('_phr_at_run'):   # TK_V0.9.90 全自動流程：一定在背景執行緒（會碰影片檔／ffmpeg）
            self._phr_at_run = True
            def _r():
                try: self._phr_auto_tick()
                except Exception: pass
                finally: self._phr_at_run = False
            threading.Thread(target=_r, name='TikLivePhoneAuto', daemon=True).start()
        if time.time() - self.__dict__.get('_phr_t', 0) < 600: return
        self._phr_t = time.time(); self._phr_scan_inbox(); self._phr_kick(); self._phr_sess_kick()

    def _phr_kick(self):
        M = self.__dict__.setdefault('_phr_ms', {'running': False, 'cur': None, 'msg': ''})
        if M['running'] or getattr(self, '_handoff', False): return
        for x in self._phr_db()['items'].values():                              # TK_V0.9.83 熱更新時比對到一半的：重新排
            if x.get('st') == 'run': x['st'] = 'wait'
        if not any(x.get('st') == 'wait' for x in self._phr_db()['items'].values()): return
        M['running'] = True; threading.Thread(target=self._phr_match_worker, name='TikLivePhoneRecMatch', daemon=True).start()

    def _phr_match_worker(self):
        M = self.__dict__['_phr_ms']
        try:
            while not getattr(self, '_handoff', False):
                W = [x for x in self._phr_db()['items'].values() if x.get('st') == 'wait']
                if not W: break
                it = W[0]
                for _w in range(720):                                               # 電腦閒著才做（一次一支）
                    try: bz_ = self._busy_guard()[0]
                    except Exception: bz_ = False
                    if not bz_ or getattr(self, '_handoff', False): break
                    M['msg'] = '電腦忙，先等'; time.sleep(5)
                M['cur'] = it['id']; it['st'] = 'run'
                try: self._phr_match(it)
                except Exception as ex: it.update(st='fail', msg=f'比對失敗：{ex}')
                M['cur'] = None; self._phr_save()
        finally: M['running'] = False; M['cur'] = None

    def _phr_pcm(self, ff, path, ss, dur, sr):
        cmd = [ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-ss', f'{max(0.0, ss):.2f}', '-i', str(path), '-t', f'{dur:.2f}', '-vn', '-sn', '-ac', '1', '-ar', str(sr), '-f', 's16le', '-']
        r = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=300, **_no_window_kwargs(idle=True))
        from array import array
        a = array('h'); a.frombytes(r.stdout[:len(r.stdout) // 2 * 2])
        return a

    def _phr_env(self, ff, path, ss, dur):
        """V1.1.86 整段聲音的「起音曲線」：FFmpeg 自己算每 50 ms 的音量（astats），不用把整場聲音讀進 Python（3 小時也只要幾十秒、記憶體很小）.
        V1.1.94 整場的結果記住（同一個檔沒變就不重算，最多 4 場）."""
        if not ss and not dur:
            try: k_ = (str(path), Path(path).stat().st_mtime_ns, Path(path).stat().st_size)
            except Exception: k_ = None
            C_ = self.__dict__.setdefault('_phr_env_c', {})
            if k_ and k_ in C_: return C_[k_]
            v_ = self._phr_env(ff, path, 0.001, None)
            if k_:
                if len(C_) >= 4: C_.pop(next(iter(C_)))
                C_[k_] = v_
            return v_
        cmd = [ff, '-hide_banner', '-loglevel', 'error', '-nostdin'] + (['-ss', f'{max(0.0, ss):.2f}'] if ss else []) + ['-i', str(path)] + (['-t', f'{dur:.2f}'] if dur else []) + \
              ['-vn', '-sn', '-ac', '1', '-af', 'aresample=8000,asetnsamples=n=400:p=0,astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level:file=-', '-f', 'null', '-']
        r = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=1800, **_no_window_kwargs(idle=True))
        e = []
        for ln in r.stdout.decode('ascii', 'ignore').splitlines():
            if ln.startswith('lavfi.astats.Overall.RMS_level='):
                v = ln.split('=', 1)[1].strip()
                try: e.append(max(-100.0, float(v)))
                except ValueError: e.append(-100.0)
        return [0.0] + [max(0.0, e[i] - e[i - 1]) for i in range(1, len(e))]

    def _phr_global(self, ff, pfile, pdur, afile):
        """V1.1.86 時間差很多（平板檔案時間是匯出／上傳的時間）時，整場錄音找這支在哪：250 ms 粗找全場 → 50 ms 細找前三名 → 原本的 10 ms 對齊.
        回傳 (分數, 錄音檔裡的秒數, 上傳的哪一秒開始比) 或 None."""
        plen = min(60.0, max(20.0, pdur - 4)); pss = max(2.0, min(pdur * 0.3, pdur - plen - 2))
        P = self._phr_env(ff, pfile, pss, plen); A = self._phr_env(ff, afile)
        if len(P) < 200 or len(A) < len(P): return None
        nz = lambda v: (lambda mu, sd: [(x - mu) / sd for x in v])(sum(v) / len(v), math.sqrt(sum((x - sum(v) / len(v)) ** 2 for x in v) / len(v)) or 1.0)
        c5 = lambda v: [sum(v[i:i + 5]) for i in range(0, len(v) - 4, 5)]
        P5, A5 = nz(c5(P)), nz(c5(A))
        _b, allc = self._phr_xcorr(P5, A5, range(0, len(A5) - len(P5) + 1))
        tops = []
        for L, c in sorted(allc.items(), key=lambda kv: -kv[1]):
            if all(abs(L - t) > 8 for t in tops): tops.append(L)
            if len(tops) >= 3: break
        Pn, An = nz(P), nz(A); best = None
        for L in tops:
            (c, L2), _ = self._phr_xcorr(Pn, An, range(L * 5 - 20, L * 5 + 21))
            if best is None or c > best[0]: best = (c, L2)
        if not best: return None
        center = best[1] * 0.05                                                  # 錄音檔裡上傳的第 pss 秒大概在這裡
        c, apos, _sec = self._phr_align(ff, pfile, pss, min(40.0, plen), afile, center, 3.0)
        return (c, apos, pss) if c > -1 else None

    def _phr_align(self, ff, pfile, pss, plen, afile, center, W):
        """手機檔 pss 開始 plen 秒，在錄音檔 center±W 秒裡找最像的位置. 回傳 (分數, 錄音檔裡的秒數, 第二高分)."""
        pf = self._phr_feat(self._phr_pcm(ff, pfile, pss, plen))
        a0 = max(0.0, center - W); af = self._phr_feat(self._phr_pcm(ff, afile, a0, plen + 2 * W))
        if len(pf) < 500 or len(af) < len(pf): return -1.0, 0.0, -1.0
        ds = lambda v: [sum(v[i:i + 10]) for i in range(0, len(v) - 9, 10)]       # 粗：100 ms 一格
        pc, ac = ds(pf), ds(af)
        (c1, L1), allc = self._phr_xcorr(pc, ac, range(0, len(ac) - len(pc) + 1))
        sec = max([c for L, c in allc.items() if abs(L - L1) > 20] or [-1.0])         # 跟最高點差 2 秒以上的第二高分
        (c2, L2), _ = self._phr_xcorr(pf, af, range(L1 * 10 - 30, L1 * 10 + 31))     # 細：10 ms 一格
        return (c2 if c2 > -1.5 else c1), a0 + (L2 if c2 > -1.5 else L1 * 10) / 100.0, sec

    def _phr_match(self, it):
        ff = self._experiment_ffmpeg()
        if not ff: raise RuntimeError('找不到 ffmpeg')
        p = Path(it['path'])
        if not p.is_file(): it.update(st='fail', msg='檔案不見了'); return
        _w, _h, _c, dur = ffmpeg_info(ff, p); it['dur'] = round(dur, 1); it['w'] = _w; it['h'] = _h
        if dur < 20: it.update(st='fail', msg='影片太短（不到 20 秒），比不出來'); return
        S0 = it.get('start') or (p.stat().st_mtime - dur)
        it['start'] = S0
        rows = self._web_db('SELECT id,username,live_start_epoch,started_at,ended_at FROM sessions WHERE id<? AND COALESCE(live_start_epoch,0) BETWEEN ? AND ?', (self.PHONE_SID_BASE, S0 - 2 * 86400, S0 + dur + 900)) or []
        C = []
        for sid, u, le, sa, en in rows:
            try: live = float(le) if le else datetime.fromisoformat(str(sa)).timestamp()
            except Exception: continue
            try: end = datetime.fromisoformat(str(en)).timestamp() if en else time.time()
            except Exception: end = time.time()
            if live <= S0 + dur + 600 and end >= S0 - 600: C.append((int(sid), str(u or ''), live, en))
        h_ = str(it.get('hint') or '').casefold()                               # TK_V0.9.94 你上傳時選了主播：只找這位的場次
        if it.get('pfx') and it.get('pfx_sid'):                                 # V1.1.66 手機錄特效：場次已經知道，只對這一場
            C = [c for c in C if int(c[0]) == int(it['pfx_sid'])] or [(int(it['pfx_sid']), str(it.get('hint') or ''), S0, None)]
        if h_:
            C = [c for c in C if c[1].casefold() == h_]
            if not C:                                                           # V1.1.86 檔案時間差很多：這位前後 2 天最近的 3 場，下面整場聲音找
                far = []
                for sid, u, le, sa, en in rows:
                    if str(u or '').casefold() != h_: continue
                    try: live = float(le) if le else datetime.fromisoformat(str(sa)).timestamp()
                    except Exception: continue
                    far.append((abs(live - S0), (int(sid), str(u or ''), live, en)))
                C = [x[1] for x in sorted(far)[:3]]
            if not C: it.update(st='fail', msg=f'{self.streamer_names.get(it.get("hint"), it.get("hint"))} 在 {datetime.fromtimestamp(S0).strftime("%m/%d %H:%M")} 前後沒有場次 → 建成這位的手機場次'); return
        if not C: it.update(st='fail', msg=f'{datetime.fromtimestamp(S0).strftime("%m/%d %H:%M")} 前後沒有任何場次（手機時間不對？）'); return
        plen = min(40.0, dur - 4); probes = [max(2.0, min(dur * 0.3, dur - plen - 2))]
        if dur > 3 * plen: probes.append(max(2.0, min(dur * 0.75, dur - plen - 2)))
        res = []
        for sid, u, live, en in C:
            M = self.__dict__.get('_phr_ms') or {}; M['msg'] = f'比對 {it["orig"]} ↔ #{sid:05d} {self.streamer_names.get(u, u)}'
            try: a = self._history_audio_file(sid); rec = self._history_recording_info(sid, live, en) if a else {}
            except Exception: a = None; rec = {}
            R0 = rec.get('record_start_epoch') if a else None
            if not a or not R0: res.append({'sid': sid, 'u': u, 'score': -1, 'why': '沒有錄音檔'}); continue
            sc = []; e0s = []; secs = []
            for pss in probes:
                c, apos, sec = self._phr_align(ff, p, pss, plen, a, S0 + pss - float(R0), 180.0)
                if c <= -1: continue
                sc.append(c); secs.append(sec); e0s.append(float(R0) + apos - pss)
            if not sc: res.append({'sid': sid, 'u': u, 'score': -1, 'why': '這段時間錄音檔沒有聲音'}); continue
            agree = len(e0s) < 2 or abs(e0s[0] - e0s[1]) < 0.6
            res.append({'sid': sid, 'u': u, 'nm': self.streamer_names.get(u, u), 'score': round(sum(sc) / len(sc), 3), 'sec': round(max(secs), 3), 'e0': round(e0s[0], 2), 'agree': agree, 'live': live})
        res.sort(key=lambda r: -r['score']); it['cands'] = res[:8]
        b = res[0]; nx = res[1]['score'] if len(res) > 1 else -1
        it['score'] = b['score']
        ok = b['score'] >= 0.3 and b.get('agree', True) and b['score'] - max(nx, b.get('sec', -1)) >= 0.12
        if not ok and h_ and len(C) == 1 and b['score'] >= 0.2 and b.get('agree', True): ok = True   # 你指定了主播、只有這一場：門檻放低
        if not ok and not it.get('pfx') and (h_ or len(C) <= 3):               # V1.1.86 附近找不到（檔案時間不準）：整場錄音找一次（你選了主播、或候選只有幾場時）
            for r_ in [x for x in res if x.get('score', -1) > -1 or x.get('why') != '沒有錄音檔'][:3]:
                try:
                    a = self._history_audio_file(r_['sid']); rec = self._history_recording_info(r_['sid'], r_.get('live') or self._history_live_epoch(r_['sid']), None) if a else {}
                    R0 = rec.get('record_start_epoch') if a else None
                    if not a or not R0: continue
                    M = self.__dict__.get('_phr_ms') or {}; M['msg'] = f'整場找 {it["orig"]} ↔ #{r_["sid"]:05d}'
                    g = self._phr_global(ff, p, dur, a)
                    if g and g[0] >= 0.3:
                        e0 = float(R0) + g[1] - g[2]; it['score'] = round(g[0], 3)
                        self._phr_assign(it, r_['sid'], e0, auto=True); it['msg'] = (it.get('msg') or '') + f'（檔案時間不準，整場聲音找到的，相似度 {g[0]:.2f}）'; self._phr_save(); return
                except Exception as ex:
                    try: self._wd_log(f'手機錄屏整場比對失敗 #{r_.get("sid")}：{ex}')
                    except Exception: pass
        if not ok and it.get('pfx') and it.get('pfx_sid'):                      # V1.1.66 手機錄特效：分數低也先接上，對不上就用錄影時間
            if b['score'] >= 0.2 and b.get('agree', True) and b.get('e0'): ok = True
            else:
                self._phr_assign(it, int(it['pfx_sid']), S0, auto=True); it['msg'] = (it.get('msg') or '') + '（聲音沒對上，用錄影時間對齊，可能差幾秒）'; self._phr_save(); return
        if ok: self._phr_assign(it, b['sid'], b['e0'], auto=True)
        elif b['score'] >= 0.15: it.update(st='ask', msg=f'最像的是 #{b["sid"]:05d} {b.get("nm", "")}（{b["score"]:.2f}），但不夠確定，請你選一下')
        else: it.update(st='ask', msg='聲音都對不上（手機錄的是麥克風？）：請你從候選裡選，或按「不是任何一場」')

    def _phr_assign(self, it, sid, e0, auto):
        """歸檔：搬到 _手機錄屏\\主播名\\主播名_開始時間_#場次_手機錄屏.mp4（同一顆硬碟＝改名，很快）."""
        r = self._web_db('SELECT username FROM sessions WHERE id=?', (int(sid),)); u = str(r[0][0]) if r else ''
        nick = self._lib_safe(self.streamer_names.get(u, u) or u or 'unknown')[:40]
        src = Path(it['path']); d = src.parent if it.get('pfx') else self._phr_root() / nick; d.mkdir(parents=True, exist_ok=True)
        ts = datetime.fromtimestamp(float(e0)).strftime('%Y%m%d_%H%M%S')
        dst = src if it.get('pfx') else d / f'{nick}_{ts}_#{int(sid):05d}_手機錄屏{src.suffix.lower()}'; k = 2   # V1.1.66 手機錄特效：檔案放原處、不改名
        while dst.exists() and dst != src: dst = d / f'{nick}_{ts}_#{int(sid):05d}_手機錄屏_{k}{src.suffix.lower()}'; k += 1
        if dst != src:
            try: os.replace(str(src), str(dst))
            except OSError:                                                     # TK_V0.9.94 跨硬碟（手機上傳先放 C 槽）：照影片庫硬碟的限速慢慢搬
                _thr_copy(src, dst); src.unlink()
        it.update(st='ok', sid=int(sid), u=u, e0=float(e0), path=str(dst), msg=('自動對上' if auto else '你選的') + f'：#{int(sid):05d} {self.streamer_names.get(u, u)}', at=int(time.time()))
        try:
            live = float(self._history_live_epoch(int(sid))); it['L0'] = round(float(e0) - live, 1)
        except Exception: pass
        self._phr_save()
        try: self._wd_log(f'📱 手機錄屏歸檔：{it["orig"]} → #{int(sid):05d} @{u}（{"自動" if auto else "手動"}，分數 {it.get("score")}）')
        except Exception: pass

    def _phr_pick(self, iid, sid):
        it = self._phr_db()['items'].get(str(iid))
        if not it: return {'ok': False, 'message': '找不到這個檔'}
        if not sid:
            it.update(st='none', msg='你標成「不是任何一場」（留在待歸檔）'); self._phr_save(); return {'ok': True, 'message': '標好了'}
        c = next((x for x in it.get('cands') or [] if int(x['sid']) == int(sid) and x.get('e0')), None)
        e0 = c['e0'] if c else (it.get('start') or 0)
        if not e0: return {'ok': False, 'message': '不知道這支的開始時間'}
        try: self._phr_assign(it, int(sid), e0)
        except Exception as ex: return {'ok': False, 'message': f'歸檔失敗：{ex}'}
        if not c:                                                               # V1.1.86 你選了場次但聲音在附近對不上：背景整場錄音找一次位置
            it['msg'] = it['msg'] + '（聲音沒對上，用錄影時間對齊，可能差很多）'; self._phr_save()
            threading.Thread(target=self._phr_global_fix, args=(str(iid), int(sid)), daemon=True, name='TikLivePhrGlobal').start()
            return {'ok': True, 'message': it['msg'] + '：電腦正在整場錄音裡找這支的正確位置（找到會自己更新；找不到可以到「🎯 手動對齊」）'}
        return {'ok': True, 'message': it['msg']}

    def _phr_global_fix(self, iid, sid):
        lk = self.__dict__.setdefault('_phr_glk', threading.Lock())
        with lk:                                                                # 一次一支
            try:
                for _w in range(120):
                    try: bz = self._busy_guard()[0]
                    except Exception: bz = False
                    if not bz: break
                    time.sleep(5)
                it = self._phr_db()['items'].get(str(iid)); ff = self._experiment_ffmpeg()
                if not it or not ff or int(it.get('sid') or 0) != int(sid): return
                live = float(self._history_live_epoch(int(sid))); a = self._history_audio_file(int(sid))
                rec = self._history_recording_info(int(sid), live, None) if a else {}; R0 = rec.get('record_start_epoch') if a else None
                if not a or not R0: return
                p = Path(it['path']); dur = float(it.get('dur') or 0) or float(ffmpeg_info(ff, p)[3] or 0)
                g = self._phr_global(ff, p, dur, a)
                if g and g[0] >= 0.3:
                    s_old = float(it['e0']) - live; s_new = float(R0) + g[1] - g[2] - live
                    self._mix_set_e0(int(sid), it, live, s_old, s_new, f'整場聲音找到位置（相似度 {g[0]:.2f}）')
                    self._wd_log(f'📱 手機錄屏 {p.name}：整場聲音找到位置 #{int(sid):05d}，挪了 {s_new - s_old:+.1f} 秒')
                    return f'✔ 整場聲音找到了（相似度 {g[0]:.2f}），挪了 {s_new - s_old:+.1f} 秒'
                else:
                    self._wd_log(f'📱 手機錄屏 {p.name}：整場聲音也找不到（{(g[0] if g else -1):.2f}），請用 🎯 手動對齊')
                    return f'✖ 整場聲音也找不到（最像 {(g[0] if g else -1):.2f}）：請用上下兩個畫面手動對'
            except Exception as ex:
                try: self._wd_log(f'手機錄屏整場比對失敗：{ex}')
                except Exception: pass

    def _phr_info(self):
        S = self._phr_cstate(); M = self.__dict__.get('_phr_ms') or {}; rate, why = self._phr_rate()
        cur = S.get('cur')
        L = sorted(self._phr_db()['items'].values(), key=lambda x: -(x.get('t') or 0))
        return {'ok': True, 'inbox': str(self._phr_inbox()), 'root': str(self._phr_root()), 'cfg': self._phr_cfg(), 'why': why,
                'copy': {'running': S['running'], 'cur': {k: cur.get(k) for k in ('name', 'size', 'done')} if cur else None, 'q': [{k: x.get(k) for k in ('name', 'size')} for x in S['q'][1:] if True][:200],
                         'qn': len(S['q']), 'qb': sum(x['size'] - x.get('done', 0) for x in S['q']), 'mbps': S.get('mbps', 0), 'msg': S.get('msg', ''), 'done': S['done'][-10:],
                         'busy': S.get('busy'), 'tgt': S.get('tgt'), 'ar': round((S.get('ar') or 0) / 1048576, 1), 'notes': (S.get('notes') or [])[-20:]},
                'match': {'running': M.get('running', False), 'cur': M.get('cur'), 'msg': M.get('msg', '')},
                'psess': {k: (self.__dict__.get('_phr_ps') or {}).get(k) for k in ('running', 'cur', 'msg')}, 'core_ok': self._phr_core_ok(), 'users': self._phr_users(),
                'items': [{k: x.get(k) for k in ('id', 'orig', 'size', 'path', 'st', 'msg', 'sid', 'u', 'score', 'start', 'dur', 'e0', 'L0', 'cands', 't', 'w', 'h', 'psid', 'pst', 'pstep', 'yt', 'saved_as', 'pdel')} | {'lab': self._sid_label(x['psid']) if x.get('psid') else ''} for x in L[:500]]}

    def _phr_users(self):
        """可以選的直播間（主播清單＋資料庫裡出現過的），常用的（已經對上手機錄屏的）排前面. 60 秒快取."""
        c = self.__dict__.get('_phr_uc')
        if c and time.time() - c[0] < 60: return c[1]
        r = self._phr_users_calc(); self._phr_uc = (time.time(), r); return r

    def _phr_users_calc(self):
        names = dict(getattr(self, 'streamer_names', {}) or {})
        try:
            for (u,) in self._web_db('SELECT DISTINCT username FROM sessions WHERE id<?', (self.PHONE_SID_BASE,)) or []:
                if u and u not in names: names[str(u)] = str(u)
        except Exception: pass
        hot = Counter(str(x.get('u') or '') for x in self._phr_db()['items'].values() if x.get('u'))
        try: ro = {u: i for i, u in enumerate(self._roster_ids())}                # TK_V0.9.87 照主播清單的編號排（清單外的排後面，照名字）
        except Exception: ro = {}
        L = sorted(names.items(), key=lambda kv: (ro.get(kv[0], 10 ** 6), str(kv[1]).lower()))
        out = []
        for u, n in L:
            try: av = avatar_path(u).exists()
            except Exception: av = False
            out.append([u, n, hot.get(u, 0), av, (ro[u] + 1) if u in ro else 0])
        return out

    def _phr_thumb(self, iid, k):
        """TK_V0.9.87 待歸檔的錄屏：15%／50%／85% 各一張小圖（認人用），做一次存在 SSD；一次只做一張."""
        it = self._phr_db()['items'].get(str(iid)); k = max(0, min(2, int(k)))
        if not it: return None
        d = Path(PACKAGE_ROOT) / '_DB_SSD' / 'phr_thumb'; out = d / f'{iid}_{k}.jpg'
        if out.exists(): return out
        src = Path(it.get('path') or '')
        if not str(it.get('path') or '') or not src.is_file(): return None
        lk = self.__dict__.setdefault('_phr_tlk', threading.Lock())
        with lk:
            if out.exists(): return out
            ff = self._experiment_ffmpeg()
            if not ff: return None
            dur = float(it.get('dur') or 0)
            if dur <= 0:
                try: dur = float(ffmpeg_info(ff, src, timeout=30)[3] or 0); it['dur'] = round(dur, 1)
                except Exception: dur = 0
            t = max(0.5, dur * (0.15, 0.5, 0.85)[k]) if dur else (1, 30, 90)[k]
            d.mkdir(parents=True, exist_ok=True); tmp = d / f'{iid}_{k}.part.jpg'
            try:
                subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-ss', f'{t:.1f}', '-i', str(src), '-frames:v', '1', '-vf', 'scale=-2:360', '-q:v', '5', str(tmp)],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60, **_no_window_kwargs(idle=True))
                if tmp.exists() and tmp.stat().st_size > 500: os.replace(str(tmp), str(out)); return out
            except Exception: pass
        return None

    def _phr_mksess(self, ids, u, yt):
        """把選的檔建成「手機場次」。TK_V0.9.97 同一場的歸成 1 場：同一位主播、時間接得上（空不到 phr_gap_min 分鐘）的放進同一場（包含以前建好的手機場次），
        接不上的才新增一場."""
        if not self._phr_core_ok(): return {'ok': False, 'message': '這個功能要「重開程式一次」才能用（要換掉監控核心的場次編號規則，熱更新換不到）。重開後再按一次。'}
        u = str(u or '').lstrip('@').strip()
        if not u: return {'ok': False, 'message': '先選是哪個直播間'}
        D = self._phr_db(); made = []; joined = []; skip = []; gap = self._phr_gap()
        ff = self._experiment_ffmpeg(); todo = []
        for iid in ids:
            it = D['items'].get(str(iid))
            if not it: continue
            if it.get('st') in ('ok', 'sess', 'run') or it.get('psid'): skip.append(f'{it["orig"]}：已經歸檔／建過場次'); continue
            p = Path(it.get('path') or '')
            if not p.is_file(): skip.append(f'{it["orig"]}：檔案不見了'); continue
            if not it.get('dur') and ff:
                try: it['dur'] = round(ffmpeg_info(ff, p)[3], 1)
                except Exception: pass
            dur = float(it.get('dur') or 0); S0 = it.get('start') or (p.stat().st_mtime - dur)
            if dur <= 0: skip.append(f'{it["orig"]}：讀不到影片長度'); continue
            todo.append((float(S0), dur, it))
        todo.sort(key=lambda x: x[0])
        R = {}                                                                  # 這位主播已經有的手機場次：psid → [最早開始, 最晚結束]
        for x in D['items'].values():
            if not x.get('psid') or str(x.get('u') or '') != u or int(x['psid']) < self.PHONE_SID_BASE or not x.get('start'): continue
            a_, b_ = float(x['start']), float(x['start']) + float(x.get('dur') or 0); r_ = R.setdefault(int(x['psid']), [a_, b_]); r_[0] = min(r_[0], a_); r_[1] = max(r_[1], b_)
        for S0, dur, it in todo:
            sid = next((k for k, (a_, b_) in sorted(R.items(), key=lambda kv: abs(kv[1][0] - S0)) if S0 <= b_ + gap and S0 + dur >= a_ - gap), None)
            if sid:
                R[sid] = [min(R[sid][0], S0), max(R[sid][1], S0 + dur)]
                try: self._phr_sess_span(sid, *R[sid])
                except Exception as ex: skip.append(f'{it["orig"]}：併入 {self._sid_label(sid)} 失敗 {ex}'); continue
                k_ = 1 + sum(1 for x in D['items'].values() if x.get('psid') == sid)
                it.update(st='sess', psid=sid, sid=sid, u=u, e0=S0, L0=0.0, start=S0, yt=bool(yt), pst='wait', plead=False, pstep=0,
                          msg=f'跟 {self._sid_label(sid)} 是同一場（第 {k_} 段），併進去')
                joined.append(sid); self._phr_lead_redo(sid, D)
                try: self._wd_log(f'📱 手機場次：{it["orig"]} 併入 {self._sid_label(sid)}（#{sid}）第 {k_} 段 @{u} {datetime.fromtimestamp(S0).strftime("%Y-%m-%d %H:%M:%S")} {dur:.0f} 秒')
                except Exception: pass
                continue
            try: sid = self._phr_insert_session(u, S0, dur)
            except Exception as ex: skip.append(f'{it["orig"]}：建場次失敗 {ex}'); continue
            R[sid] = [S0, S0 + dur]
            it.update(st='sess', psid=sid, sid=sid, u=u, e0=S0, L0=0.0, start=S0, yt=bool(yt), pst='wait', plead=True, pstep=0, msg=f'建成手機場次 {self._sid_label(sid)}，排隊處理（截圖、M4A、字幕' + ('、YouTube' if yt else '') + '）')
            made.append(sid)
            try: self._wd_log(f'📱 手機場次：{it["orig"]} → {self._sid_label(sid)}（#{sid}）@{u} {datetime.fromtimestamp(S0).strftime("%Y-%m-%d %H:%M:%S")} {dur:.0f} 秒')
            except Exception: pass
        self._phr_save()
        if made or joined: self._phr_sess_kick()
        msg = []
        if made: msg.append(f'新增 {len(made)} 場手機場次（{self._sid_label(made[0])}' + (f'～{self._sid_label(made[-1])}' if len(made) > 1 else '') + '）')
        if joined: msg.append(f'{len(joined)} 支跟已經有的場次是同一場，併進去（' + '、'.join(sorted({self._sid_label(x) for x in joined})) + '）')
        return {'ok': bool(made or joined), 'made': made, 'joined': joined, 'skip': skip[:20],
                'message': ('；'.join(msg) + '，背景慢慢處理' if msg else '沒有建任何場次') + (f'；{len(skip)} 個略過：{skip[0]}' if skip else '')}

    def _phr_unsess(self, it, why):
        """TK_V0.9.97 把一支錄屏從它的手機場次拿出來（時間錯了／要跟別場合併）：MP4 搬回「_待歸檔」、拿掉它在影片庫的資訊檔；
        場次裡沒有別的段了就把場次、M4A 一起拿掉。YouTube 已經開始傳的不動。回傳 True＝拿出來了."""
        sid = int(it.get('psid') or 0)
        if sid < self.PHONE_SID_BASE or it.get('pst') == 'run': return False
        try:
            if any(int(x.get('sid') or 0) == sid and (x.get('state') not in ('wait', 'skip', 'fail') or x.get('sent') or x.get('up')) for x in self._yt_q()['items']): return False
        except Exception: return False
        if (self._shot_regen_state().get(sid) or {}).get('running'): return False
        D = self._phr_db(); rest = [x for x in D['items'].values() if x.get('psid') == sid and x is not it]
        ib = self._phr_inbox(); ib.mkdir(parents=True, exist_ok=True); nm = Path(str(it.get('orig') or 'phone.mp4'))
        def _back(src):
            dst = ib / nm.name; k = 2
            while dst.exists(): dst = ib / f'{nm.stem} ({k}){nm.suffix}'; k += 1
            try: os.replace(str(src), str(dst))
            except OSError: _thr_copy(Path(src), dst); Path(src).unlink()
            return dst
        newp = None; root = self._lib_root()
        p0 = Path(it.get('path') or '')
        if str(it.get('path') or '') and p0.is_file(): newp = _back(p0)        # 還沒收進影片庫（第 1 步做到一半）
        idx = self._lib_index().get(sid, {}) if not newp else {}
        vids = idx.get('video', []) or []
        mine = [(jf, pl) for jf, pl in vids if str(pl.get('orig') or '') == str(it.get('orig') or '')] or (vids if not rest and len(vids) == 1 else [])
        for jf, pl in mine:
            for x in pl.get('parts') or []:
                fp = root / str(x.get('file') or '')
                if x.get('file') and fp.is_file() and newp is None: newp = _back(fp)
            try: Path(jf).unlink()
            except Exception: pass
        if newp is None: return False
        if not rest:                                                            # 這場沒有別的段了：場次、錄音檔、YouTube 排隊一起拿掉
            try:
                for d_ in (self._phr_root() / '_work').glob(f'session_{sid}_*'): shutil.rmtree(d_, ignore_errors=True)
            except Exception: pass
            for jf, pl in idx.get('audio', []) or (self._lib_index().get(sid, {}).get('audio', []) or []):
                for n_ in (pl.get('audio_files') or ([pl['audio_file']] if pl.get('audio_file') else [])):
                    try: (root / str(n_)).unlink()
                    except Exception: pass
                try: Path(jf).unlink()
                except Exception: pass
            try: self._yt_drop_wait([sid], '手機場次拿掉了（重新比對）')
            except Exception: pass
            con = sqlite3.connect(DB_PATH, timeout=60)
            try: con.execute('PRAGMA busy_timeout=60000'); con.execute('DELETE FROM sessions WHERE id=? AND id>=?', (sid, self.PHONE_SID_BASE)); con.commit()
            except Exception: pass
            finally: con.close()
        else:
            lo = min(float(x.get('start') or 0) for x in rest); hi = max(float(x.get('start') or 0) + float(x.get('dur') or 0) for x in rest)
            try: self._phr_sess_span(sid, lo, hi)
            except Exception: pass
            if it.get('plead') and rest:                                        # 拿掉的是帶頭那支：換最早那段帶頭、整場重做截圖
                nl = min(rest, key=lambda x: float(x.get('start') or 0)); nl['plead'] = True
            self._phr_lead_redo(sid, D)
        for k in ('psid', 'sid', 'pst', 'pstep', 'plead', 'e0', 'L0', 'perr', 'redo', 'ytq', 'ytw_t', 'pdel', 'stt_re', 'score', 'cands', 'auto_try'): it.pop(k, None)
        it.update(st='wait', path=str(newp), msg=(why or '拿出來重新比對'))
        self._phr_save()
        try: self._lib_invalidate(); self.__dict__.get('_vb_idx', {}).update(t=0); self.__dict__.get('_web_rf_cache', {}).clear()
        except Exception: pass
        try: self._wd_log(f'📱 手機錄屏 {it.get("orig")} 從 {self._sid_label(sid)} 拿出來：{why}')
        except Exception: pass
        return True

    def _phr_fix_time(self, name, size, lm):
        """TK_V0.9.97 手機上傳時帶了「檔案最後修改時間」＝錄完的時間：檔名沒有時間的（例如 1001116869.mp4）用它推開始時間。
        以前用上傳完的時間推（錯的）→ 對不上、每支各建一場：時間差很多就拿出來重新比對."""
        try: lm = float(lm)
        except Exception: return False
        if lm > 1e11: lm /= 1000.0
        if not (1.4e9 < lm < time.time() + 86400): return False
        D = self._phr_db(); key = (str(name).lower(), int(size))
        it = next((x for x in D['items'].values() if (str(x.get('orig') or '').lower(), int(x.get('size') or 0)) == key), None)
        if not it or self._phr_name_time(it.get('orig') or ''): return False
        p = Path(it.get('path') or '')
        if not it.get('dur') and str(it.get('path') or '') and p.is_file():
            try: it['dur'] = round(ffmpeg_info(self._experiment_ffmpeg(), p)[3], 1)
            except Exception: pass
        dur = float(it.get('dur') or 0); ns = lm - dur; old = it.get('start'); it['lm'] = lm
        if str(it.get('path') or '') and p.is_file():
            try: os.utime(str(p), (lm, lm))
            except Exception: pass
        if old and abs(float(old) - ns) < 600: self._phr_save(); return False
        if it.get('psid'):
            if not self._phr_unsess(it, f'補上正確的錄影時間（{datetime.fromtimestamp(ns).strftime("%m/%d %H:%M")} 開始），重新比對'): it['start'] = ns; self._phr_save(); return False
            it['start'] = ns
        elif it.get('st') in ('fail', 'none', 'ask', 'wait'):
            it.update(start=ns, st='wait', msg=f'補上正確的錄影時間（{datetime.fromtimestamp(ns).strftime("%m/%d %H:%M")} 開始），重新比對')
            for k in ('cands', 'score', 'auto_try'): it.pop(k, None)
        else: it['start'] = ns
        self._phr_save()
        try: self._phr_kick()
        except Exception: pass
        return True

    def _phr_time_attach(self, it):
        """TK_V0.9.97 聲音沒對上、但你指定了主播而且時間可信：這段時間這位剛好有一場（TikLive 有錄到）→ 直接歸到那場（用時間對齊），不另外建手機場次."""
        h = str(it.get('hint') or '')
        if not h or h == self.PHR_UNKNOWN or not self._phr_trust(it): return False
        if not it.get('dur'):                                                   # TK_V1.0.26 比對太早放棄（例如太短）時還沒量長度
            try: it['dur'] = round(ffmpeg_info(self._experiment_ffmpeg(), Path(it['path']))[3], 1)
            except Exception: pass
        if not it.get('start'):
            nt = self._phr_name_time(it.get('orig') or '')
            it['start'] = nt if nt else (float(it['lm']) - float(it.get('dur') or 0) if it.get('lm') else None)
        if not it.get('start'): return False
        S0 = float(it['start']); dur = float(it.get('dur') or 0); g = 600
        rows = self._web_db('SELECT id, live_start_epoch, started_at, ended_at FROM sessions WHERE username=? COLLATE NOCASE AND id<? AND live_start_epoch IS NOT NULL AND live_start_epoch<?',
                            (h, self.PHONE_SID_BASE, S0 + dur + g)) or []
        hit = []
        for sid, ls, sa, ea in rows:
            try: e_ = datetime.fromisoformat(str(ea)).timestamp() if ea else float(ls) + 6 * 3600
            except Exception: e_ = float(ls) + 6 * 3600
            if e_ + g >= S0: hit.append(int(sid))
        hit = sorted(set(hit))
        if len(hit) != 1: return False
        try: self._phr_assign(it, hit[0], S0, auto=True)
        except Exception: return False
        it['msg'] = (it.get('msg') or '') + '（聲音沒對上，用錄影時間對齊，可能差幾秒）'; self._phr_save()
        return True

    def _phr_merge_tick(self):
        """TK_V0.9.97 以前一支一場建出來的：同一位主播、時間接得上、時間可信的手機場次 → 後面的拿出來，重新比對／併進最早那場."""
        D = self._phr_db(); gap = self._phr_gap(); by = {}
        for x in D['items'].values():
            if x.get('psid') and int(x['psid']) >= self.PHONE_SID_BASE and x.get('start') and self._phr_trust(x): by.setdefault(str(x.get('u') or ''), []).append(x)
        n = 0
        for u, L in by.items():
            L.sort(key=lambda x: float(x['start'])); cur = None
            for x in L:
                a_, b_ = float(x['start']), float(x['start']) + float(x.get('dur') or 0)
                if cur and a_ <= cur[2] + gap and x['psid'] != cur[0]:
                    if self._phr_unsess(x, f'跟 {self._sid_label(cur[0])} 是同一場，拿出來併進去'): n += 1; continue
                if not cur or a_ > cur[2] + gap: cur = [x['psid'], a_, b_]
                else: cur[2] = max(cur[2], b_)
        return n

    def _phr_full_audio(self, sid):
        """TK_V1.0.12 一場有好幾段手機錄屏：把每段的聲音照時間排好（中間沒錄到的地方是靜音）合成一個完整的錄音檔，
        換掉影片庫裡帶頭那段的 M4A（先寫暫存檔，成功才換），錄音檔資訊的開始時間改成最早那段 → 回放「聽聲音」和字幕都涵蓋整場.
        回傳 (成功?, 說明)."""
        sid = int(sid); root = self._lib_root(); idx = self._lib_index().get(sid, {}) or {}
        V = []
        for jf, pl in idx.get('video', []) or []:
            for x in pl.get('parts') or []:
                fp = root / str(x.get('file') or '')
                if x.get('file') and fp.is_file(): V.append((float(x.get('start_epoch') or pl.get('live_start') or 0), fp))
        V.sort()
        if len(V) < 2: return False, '只有一段'
        A = idx.get('audio', []) or []
        if not A: return False, '影片庫裡沒有這場的錄音檔'
        ajf, apl = A[0]; an = (apl.get('audio_files') or ([apl['audio_file']] if apl.get('audio_file') else []))
        if not an: return False, '錄音檔資訊裡沒有檔名'
        af = root / str(an[0])
        try:
            if sid in self._stt_busy(): return False, '字幕正在轉這場，等它轉完'
        except Exception: pass
        ff = self._experiment_ffmpeg()
        if not ff: return False, '找不到 ffmpeg'
        CS = V[0][0]; tmp = af.with_name(af.stem + '.full.part.m4a')
        cmd = [ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y']
        for _, fp in V: cmd += ['-i', str(fp)]
        fl = ''.join(f'[{i}:a:0]aresample=48000,adelay={max(0, int(round((t - CS) * 1000)))}:all=1[a{i}];' for i, (t, _) in enumerate(V))
        fl += ''.join(f'[a{i}]' for i in range(len(V))) + f'amix=inputs={len(V)}:normalize=0:dropout_transition=0[a]'
        cmd += ['-filter_complex', fl, '-map', '[a]', '-c:a', 'aac', '-b:a', '96k', '-movflags', '+faststart', '-f', 'mp4', str(tmp)]
        try:
            r = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=4 * 3600, **_no_window_kwargs(idle=True))
        except Exception as ex:
            r = None; err = str(ex)
        if not r or r.returncode != 0 or not tmp.exists() or tmp.stat().st_size < 1000:
            try: tmp.unlink()
            except Exception: pass
            return False, '合成失敗：' + ((r.stderr.decode('utf-8', 'replace')[-300:] if r else err) if (r is None or r.stderr) else '沒有輸出')
        os.replace(str(tmp), str(af))
        try:
            apl = dict(apl); apl['started_at'] = datetime.fromtimestamp(CS).astimezone().isoformat(timespec='seconds'); apl['phone_full'] = len(V)
            t_ = Path(ajf).with_suffix('.tmp'); t_.write_text(json.dumps(apl, ensure_ascii=False), encoding='utf-8'); os.replace(str(t_), str(ajf))
        except Exception as ex:
            return True, f'錄音檔合好了，但資訊檔沒改到（{ex}）'
        try: self._lib_invalidate(); self.__dict__.get('_hri_c', {}).clear()
        except Exception: pass
        try:                                                                    # 以前只用第一段轉的字幕：留一份舊的，重新轉整場
            sp = _stt_sub_path(sid)
            if sp.exists(): os.replace(str(sp), str(sp.with_name(sp.stem + '.part_only.json')))
        except Exception: pass
        try: self._wd_log(f'📱 手機場次 {self._sid_label(sid)}：{len(V)} 段的聲音合成一個完整錄音檔')
        except Exception: pass
        return True, f'{len(V)} 段的聲音合成完整錄音檔'

    def _phr_sess_span(self, sid, a, b):
        """手機場次的開始／結束跟著裡面的錄屏調整（新的一段比較早或比較晚）."""
        iso = lambda t: datetime.fromtimestamp(t).astimezone().isoformat(timespec='seconds')
        con = sqlite3.connect(DB_PATH, timeout=60)
        try:
            con.execute('PRAGMA busy_timeout=60000')
            con.execute('UPDATE sessions SET started_at=?, ended_at=?, live_start_epoch=? WHERE id=? AND id>=?', (iso(a), iso(b), float(a), int(sid), self.PHONE_SID_BASE)); con.commit()
        finally: con.close()
        try: self.__dict__.get('_web_rf_cache', {}).pop(int(sid), None); self.__dict__.get('_hist_rng_c', {}).pop(int(sid), None)
        except Exception: pass

    def _phr_lead_redo(self, sid, D):
        """有新的一段併進來：帶頭那支（負責截 60 張、字幕、YouTube）如果已經做過，就退回第 3 步重做（YouTube 還沒開始傳才退）."""
        ld = self._phr_lead(sid, D)
        if not ld or int(ld.get('pstep') or 0) < 3: return
        try:
            ytgo = any(int(x.get('sid') or 0) == int(sid) and (x.get('state') not in ('wait', 'skip', 'fail') or x.get('sent') or x.get('up')) for x in self._yt_q()['items'])
        except Exception: ytgo = False
        if ytgo:
            ld['msg'] = (ld.get('msg') or '') + '；有新的一段併進來，但 YouTube 已經開始傳了：新的那段只收進影片庫'; return
        try: self._yt_drop_wait([sid], '同一場有新的一段，等全部收好再排')
        except Exception: pass
        ld.update(pstep=2, pst='sibwait', redo=1, pdel=False, msg=f'有新的一段併進 {self._sid_label(sid)}：等全部收進影片庫，再重新截 60 張、字幕、YouTube')

    def _phr_insert_session(self, u, S0, dur):
        con = sqlite3.connect(DB_PATH, timeout=60)
        try:
            con.execute('PRAGMA busy_timeout=60000'); con.execute('BEGIN IMMEDIATE')
            nick = self.PHR_UNKNOWN_NICK if u == self.PHR_UNKNOWN else (getattr(self, 'streamer_names', {}) or {}).get(u, u)
            sid = int(con.execute('SELECT COALESCE(MAX(id),?) FROM sessions WHERE id>=? AND id<9500000', (self.PHONE_SID_BASE, self.PHONE_SID_BASE)).fetchone()[0]) + 1
            iso = lambda t: datetime.fromtimestamp(t).astimezone().isoformat(timespec='seconds')
            con.execute('INSERT INTO sessions(id,username,streamer_name,room_id,started_at,ended_at,live_start_epoch,time_source,status) VALUES(?,?,?,?,?,?,?,?,?)',
                        (sid, u, nick, 'phone_rec', iso(S0), iso(S0 + dur), S0, 'PHONE_REC', 'ENDED'))
            con.commit(); return sid
        except Exception:
            try: con.rollback()
            except Exception: pass
            raise
        finally: con.close()

    def _phr_sess_kick(self):
        P = self.__dict__.setdefault('_phr_ps', {'running': False, 'cur': None, 'msg': ''})
        if P['running'] or getattr(self, '_handoff', False): return
        if not any(x.get('pst') in ('wait', 'run', 'sibwait') for x in self._phr_db()['items'].values()): return
        P['running'] = True; threading.Thread(target=self._phr_sess_worker, name='TikLivePhoneSess', daemon=True).start()

    def _phr_sess_worker(self):
        P = self.__dict__['_phr_ps']
        for x in self._phr_db()['items'].values():                             # TK_V0.9.97 等其他段的：其他段都好了（或失敗）就放回排隊
            if x.get('pst') == 'sibwait' and x.get('psid') and not any(y.get('psid') == x['psid'] and y is not x and int(y.get('pstep') or 0) < 2 and y.get('pst') not in ('fail',) for y in self._phr_db()['items'].values()): x['pst'] = 'wait'
        try:
            while not getattr(self, '_handoff', False):
                SU_ = self._s_users()
                W = sorted([x for x in self._phr_db()['items'].values() if x.get('pst') in ('wait', 'run')], key=lambda x: (str(x.get('u') or '').casefold() not in SU_, x.get('start') or 0))   # TK_V0.9.93 S 級先
                if not W: break
                it = W[0]
                for _w in range(720):
                    try: bz_ = self._busy_guard()[0]
                    except Exception: bz_ = False
                    if not bz_ or getattr(self, '_handoff', False): break
                    P['msg'] = '電腦忙，先等'; time.sleep(5)
                P['cur'] = it['id']; it['pst'] = 'run'
                try: self._phr_sess_one(it, P)
                except Exception as ex: it.update(pst='fail', msg=f'手機場次 {self._sid_label(it.get("psid"))} 處理失敗：{ex}（按「重試」）')
                P['cur'] = None; self._phr_save()
        finally: P['running'] = False; P['cur'] = None

    def _phr_sess_one(self, it, P):
        """1) 搬成場次資料夾＋抽 M4A → 2) 照一般流程收進影片庫 → 3) 截 60 張 → 4) 排語音轉字幕 → 5) 排 YouTube."""
        sid = int(it['psid']); u = it['u']; S0 = float(it['start']); dur = float(it.get('dur') or 0); L = self._sid_label(sid)
        ff = self._experiment_ffmpeg()
        if not ff: raise RuntimeError('找不到 ffmpeg')
        step = it.get('pstep') or 0
        stamp = datetime.fromtimestamp(S0).strftime('%Y%m%d-%H%M%S')
        work = self._phr_root() / '_work'; vd = work / f'session_{sid}_{u}_{stamp}'; ad = work / f'session_{sid}_{u}_{stamp}_m4a'
        if step < 1:                                                            # 1) 場次資料夾（同一顆硬碟：改名，很快）＋ M4A
            P['msg'] = f'{L} 整理檔案、抽出聲音'
            vd.mkdir(parents=True, exist_ok=True); ad.mkdir(parents=True, exist_ok=True)
            src = Path(it['path']); mp4 = vd / f'phone_{stamp}{src.suffix.lower()}'
            if src != mp4 and src.exists():
                try: os.replace(str(src), str(mp4))
                except OSError: _thr_copy(src, mp4); src.unlink()              # TK_V0.9.94 跨硬碟：限速搬
            if not mp4.exists(): raise RuntimeError('MP4 不見了')
            it['path'] = str(mp4)
            meta = {'session_id': sid, 'username': u, 'live_start': S0, 'phone_rec': True, 'orig': it['orig'], 'merged_file': mp4.name,
                    'parts': [{'part': 1, 'file': mp4.name, 'start_epoch': S0, 'end_epoch': S0 + dur, 'offset': 0, 'status': 'READY'}]}
            session_meta_path(vd).write_text(json.dumps(meta, ensure_ascii=False), encoding='utf-8')
            m4a = ad / f'phone_{stamp}.m4a'; tmp = ad / f'phone_{stamp}.part.m4a'
            if it.get('plead') is False: tmp = ad / '_none'                     # TK_V0.9.97 併進來的段：聲音在影片裡就有，不另做 M4A（錄音檔／字幕用帶頭那段）
            for args in ([] if it.get('plead') is False else (['-c:a', 'copy'], ['-c:a', 'aac', '-b:a', '96k'])):          # 手機錄的通常本來就是 AAC：直接拷出來（不重新壓縮）
                r = subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-i', str(mp4), '-vn', '-sn', '-map', '0:a:0'] + args + ['-movflags', '+faststart', '-f', 'mp4', str(tmp)],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=3600, **_no_window_kwargs(idle=True))
                if r.returncode == 0 and tmp.exists() and tmp.stat().st_size > 1000: break
            if tmp.exists() and tmp.stat().st_size > 1000:
                os.replace(str(tmp), str(m4a))
                session_meta_path(ad).write_text(json.dumps({'session_id': sid, 'username': u, 'started_at': datetime.fromtimestamp(S0).astimezone().isoformat(timespec='seconds'),
                                                              'audio_file': m4a.name, 'audio_files': [m4a.name], 'status': 'READY', 'phone_rec': True}, ensure_ascii=False), encoding='utf-8')
            else:
                try: tmp.unlink()
                except Exception: pass
                shutil.rmtree(ad, ignore_errors=True)                           # 沒有聲音軌：就不做 M4A
            it['pstep'] = step = 1; self._phr_save()
        if step < 2:                                                            # 2) 照一般流程收進影片庫（MP4 → 分類資料夾、M4A → ALL_M4A、JSON → ALL_JSON）
            P['msg'] = f'{L} 收進影片庫'
            dirs = [(vd, 'video')] + ([(ad, 'audio')] if ad.exists() else [])
            jobs = self._lib_plan(only_dirs=dirs)
            bad = [j for j in jobs if j.get('skip') or not j.get('moves')]
            if bad: raise RuntimeError('收進影片庫失敗：' + (bad[0].get('skip') or '沒有檔案'))
            r = self._lib_execute(jobs)
            if r.get('fail') or not r.get('ok'): raise RuntimeError('收進影片庫失敗：' + '；'.join(f'{a}：{b}' for a, b in (r.get('fail') or [])[:2]))
            for d_ in (vd, ad):
                try:
                    if d_.exists() and not any(f for f in d_.iterdir() if f.suffix.lower() not in ('.json',)): shutil.rmtree(d_, ignore_errors=True)
                except Exception: pass
            try: self._lib_invalidate()
            except Exception: pass
            try: self.__dict__.get('_vb_idx', {}).update(t=0); self.__dict__.get('_web_rf_cache', {}).clear()
            except Exception: pass
            it['path'] = ''; it['pstep'] = step = 2; self._phr_save()
            try: self._vgi_state()['cand_t'] = 0                                # 手機場次的預覽圖排最前：清單馬上重排
            except Exception: pass
        D_ = self._phr_db(); sib = [x for x in D_['items'].values() if x.get('psid') == sid and x is not it]
        if it.get('plead') is False:                                            # TK_V0.9.97 併進來的段：收進影片庫就好，截圖／字幕／YouTube 由帶頭那支一起做
            k_ = 1 + sorted(float(x.get('start') or 0) for x in sib + [it]).index(float(it.get('start') or 0))
            it.update(pstep=5, pst='part', msg=f'{L} 的第 {k_} 段，收進影片庫了（截圖、字幕、YouTube 跟整場一起做）'); self._phr_save()
            ld = self._phr_lead(sid, D_)
            if ld and ld.get('pst') == 'sibwait' and not any(int(x.get('pstep') or 0) < 2 and x.get('pst') != 'fail' for x in sib if x is not ld):
                ld.update(pst='wait', msg=f'{L} 每一段都收好了，接著截 60 張'); self._phr_save()
            return
        if step < 3 and any(int(x.get('pstep') or 0) < 2 and x.get('pst') != 'fail' for x in sib):
            it.update(pst='sibwait', msg=f'{L} 等同一場的其他段收進影片庫'); self._phr_save(); return
        if step < 3:                                                            # 3) 截 60 張（跟一般場次刪 MP4 前一樣）
            P['msg'] = f'{L} 截 60 張'
            for _w in range(60):
                if (self._vb_index(fresh=True) or {}).get(sid): break
                time.sleep(5)
            try:
                if (sib or it.get('redo')) and not self._sid_is_g(sid):          # TK_V0.9.97 好幾段：整場重新平均截 60 張（舊的截夠了才換掉）
                    st_ = self._shot_regen_state()
                    for _w in range(1800):
                        if not (st_.get(sid) or {}).get('running'): break
                        time.sleep(1)
                    okf, why_ = self._shot_full_mp4(sid, fresh=True)
                    if okf:
                        r_, c_ = self.SHOT60
                        st_[sid] = {'running': True, 'done': 0, 'total': 60, 'msg': '手機場次（好幾段）截 60 張…', 'rows': r_, 'cols': c_, 't': time.time()}
                        S2 = self._shot_regen_run(sid, r_, c_, st_[sid])
                        it['perr'] = '' if S2.get('ok') else f'截圖沒截完（{S2.get("msg", "")}）'
                    else: it['perr'] = f'截圖沒截（{why_}）'
                else:
                    r = self._shot60_session(sid)
                    it['perr'] = '' if r.get('ok') else f'截圖沒截完（{r.get("msg", "")}）'
            except Exception as ex: it['perr'] = f'截圖失敗（{ex}）'
            if sib:                                                             # TK_V1.0.12 好幾段：聲音合成完整錄音檔（字幕、聽聲音都涵蓋整場）
                P['msg'] = f'{L} 合成整場的錄音檔'
                try:
                    ok_, m_ = self._phr_full_audio(sid)
                    if not ok_: it['perr'] = (it.get('perr') or '') + f'（錄音檔沒合成：{m_}）'
                except Exception as ex: it['perr'] = (it.get('perr') or '') + f'（錄音檔沒合成：{ex}）'
            it['pstep'] = step = 3; it.pop('redo', None); self._phr_save()
        if step < 4:                                                            # 4) 語音轉字幕（排進原本的佇列，照它自己的效能上限）
            try: self._stt_add([sid], manual=False)
            except Exception: pass
            it['pstep'] = step = 4; self._phr_save()
        if step < 5 and it.get('yt'):                                           # 5) TK_V0.9.90 YouTube：等截圖、字幕都就位才排（由 _phr_auto_tick 接手）
            it.update(pst='ytwait', ytw_t=int(time.time()), msg=f'{L} 截圖好了，等字幕轉好再自動排 YouTube'); self._phr_save()
            try: self._wd_log(f'📱 手機場次 {L}（#{sid}）等字幕，好了自動排 YouTube')
            except Exception: pass
            return
        it['pstep'] = step = 5
        it.update(pst='done', msg=f'手機場次 {L} 處理好了：截圖、M4A、字幕' + ('、YouTube 排隊' if it.get('yt') else '') + '（字幕和 YouTube 照各自的佇列慢慢做）' + (f'；⚠ {it["perr"]}，可以到歷史紀錄那場重新截圖' if it.get('perr') else ''))
        try: self._wd_log(f'📱 手機場次 {L}（#{sid}）處理完成')
        except Exception: pass

    def _phr_setu(self, ids, u):
        """TK_V0.9.90 幫「未指定主播」的手機場次選主播：改場次的主播（歷史紀錄、檔案總管跟著變）。已經上傳的 YouTube 標題不會改."""
        u = str(u or '').lstrip('@').strip()
        if not u or u == self.PHR_UNKNOWN: return {'ok': False, 'message': '先選主播'}
        D = self._phr_db(); n = 0; nick = (getattr(self, 'streamer_names', {}) or {}).get(u, u)
        con = sqlite3.connect(DB_PATH, timeout=60)
        try:
            con.execute('PRAGMA busy_timeout=60000')
            for iid in ids:
                it = D['items'].get(str(iid))
                if not it or not it.get('psid'): continue
                sid = int(it['psid'])
                if sid < self.PHONE_SID_BASE: continue
                con.execute('UPDATE sessions SET username=?, streamer_name=? WHERE id=?', (u, nick, sid)); it['u'] = u; n += 1
                for x in D['items'].values():                                   # TK_V0.9.97 同一場的其他段一起改
                    if x.get('psid') == sid: x['u'] = u
            con.commit()
        except Exception as ex:
            try: con.rollback()
            except Exception: pass
            return {'ok': False, 'message': f'改不了：{ex}'}
        finally: con.close()
        self._phr_save()
        try: self.__dict__.get('_vb_idx', {}).update(t=0); self.__dict__.get('_web_rf_cache', {}).clear(); self._lib_invalidate()
        except Exception: pass
        return {'ok': bool(n), 'message': f'{n} 場手機場次改成 {nick}（已經上傳的 YouTube 標題不會跟著改）' if n else '沒有可以改的'}

    def _phr_usb_roots(self):
        """TK_V0.9.90 要看的位置：每顆磁碟的 X:\\TIKLIVE ScreenRecord Files（只看這個資料夾，別的資料夾、別的硬碟都不碰）."""
        out = []
        if os.name == 'nt':
            for L in 'DEFGHIJKLMNOPQRSTUVWXYZ':
                out.append(f'{L}:\\{self.PHR_USB_DIR}')
        for x in str(self.ui_settings.value('phr_usb_extra', '') or '').split('|'):   # 測試用／其他位置
            if x.strip(): out.append(x.strip())
        return out

    def _phr_usb_scan(self):
        """TK_V0.9.90 背景：找外接硬碟上的「TIKLIVE ScreenRecord Files」裡還沒匯入的影片（_Done move 不算）。只讀檔名和大小."""
        known = self._phr_known(); S = self._phr_cstate()
        inq = {(str(x['name']).lower(), int(x['size'])) for x in S['q']}
        res = []
        for root in self._phr_usb_roots():
            try:
                if not os.path.isdir(root): continue
            except Exception: continue
            files = []
            def walk(d, depth):
                try: ents = list(os.scandir(d))
                except Exception: return
                for e in ents:
                    try:
                        if e.is_dir(follow_symlinks=False):
                            if depth < 3 and not e.name.endswith(self.PHR_DONE_SUFFIX) and not e.name.startswith(('$', '.')): walk(e.path, depth + 1)
                            continue
                        if not e.name.lower().endswith(self.PHR_VIDEO_EXT): continue
                        sz = e.stat().st_size
                        if sz <= 0 or (e.name.lower(), sz) in inq: continue
                        files.append({'path': e.path, 'name': e.name, 'size': sz, 'done': (e.name.lower(), sz) in known})
                    except Exception: continue
            walk(root, 0)
            new = [f for f in files if not f['done']]
            if files: res.append({'root': root, 'd': root[:2] if os.name == 'nt' else root, 'n': len(new), 'bytes': sum(f['size'] for f in new), 'done_n': len(files) - len(new), 'files': files[:3000]})
        self._phr_usb = {'t': time.time(), 'list': res}
        for r in res:                                                           # 裡面有已經傳好的（之前就匯入過）：順手搬到 _Done move
            for f in r['files']:
                if f['done']: self._phr_done_move(f['path'], f['size'], '之前就匯入過')
        return res

    def _phr_usb_import(self, root):
        c = self.__dict__.get('_phr_usb') or {'list': []}
        r = next((x for x in c['list'] if x['root'] == str(root)), None)
        if not r: return {'ok': False, 'message': '找不到這顆硬碟（拔掉了？）'}
        paths = [f['path'] for f in r['files'] if not f['done']]
        if not paths: return {'ok': False, 'message': '沒有新的錄屏'}
        out = self._phr_import(paths); r['n'] = 0
        return out

    def _phr_auto_tick(self):
        """TK_V0.9.90 手機場次全自動：字幕就位 → 排 YouTube；YouTube 處理好 → 刪本機 MP4（先確認 60 張截圖都在）。每分鐘看一次、背景做、一次一場."""
        if time.time() - self.__dict__.get('_phr_at', 0) < 60: return
        self._phr_at = time.time()
        try: self._phr_usb_scan()                                               # TK_V0.9.90 外接硬碟的 TIKLIVE ScreenRecord Files
        except Exception: pass
        D = self._phr_db(); ch = False
        if str(self.ui_settings.value('phr_autounk', '1')) == '1' and not self.__dict__.get('_phr_deling'):   # TK_V0.9.90 對不上、你也還沒選主播的：不等你，先建成「未指定主播」的手機場次，照樣截圖／字幕／YouTube／刪 MP4
            try:
                ids = []
                for it in D['items'].values():
                    if it.get('psid') or it.get('pfx') or it.get('st') not in ('fail', 'ask', 'none'): continue
                    if it.get('st') == 'ask' and time.time() - float(it.get('t') or 0) < 6 * 3600 and not it.get('hint'): continue      # 有候選但不確定：留 6 小時給你選（你指定了主播的不用等）
                    if time.time() - float(it.get('auto_try') or 0) < 6 * 3600: continue
                    try:
                        if not Path(it.get('path') or '').is_file(): continue
                    except Exception: continue
                    it['auto_try'] = int(time.time())
                    try:
                        if self._phr_time_attach(it): continue                  # TK_V0.9.97 這段時間這位剛好有一場：歸到那場
                    except Exception: pass
                    ids.append(it['id'])
                if ids and self._phr_core_ok():
                    byh = {}
                    for i_ in ids: byh.setdefault(str(D['items'][i_].get('hint') or ''), []).append(i_)
                    for h_, L_ in byh.items():
                        if h_: self._phr_mksess(L_[:50], h_, True)                   # TK_V0.9.94 你指定了主播：直接建這位的手機場次
                    ids = byh.get('', [])
                if ids and self._phr_core_ok():
                    r = self._phr_mksess(ids[:50], self.PHR_UNKNOWN, True)
                    if r.get('made'):
                        S_ = self._phr_cstate(); S_.setdefault('notes', []).append({'t': int(time.time()), 'msg': f'❓ {len(r["made"])} 支對不上的錄屏，先建成「未指定主播」的手機場次自動處理（截圖、字幕、YouTube、刪 MP4）；想起來再到「❓ 未指定主播」幫它們選主播'}); S_['notes'] = S_['notes'][-50:]
                elif ids: self._phr_save()
            except Exception: pass
        if time.time() - self.__dict__.get('_phr_mgt', 0) > 600:                  # TK_V0.9.97 以前一支一場的：同一場的合起來（10 分鐘看一次）
            self._phr_mgt = time.time()
            try:
                if self._phr_merge_tick(): self._phr_kick()
            except Exception: pass
        try: subs = _stt_sub_sids()
        except Exception: subs = set()
        try: inst = bool(self._stt_info().get('installed'))
        except Exception: inst = True
        try: qd = {int(x['sid']) for x in self._stt_queued()} | {int(c['sid']) for c in (self._stt_lanes() or {}).values() if c}
        except Exception: qd = set()
        for it in D['items'].values():
            if it.get('pst') != 'ytwait' or not it.get('psid'): continue
            sid = int(it['psid']); L = self._sid_label(sid); waited = time.time() - float(it.get('ytw_t') or time.time())
            why = ''
            if sid in subs: why = '字幕好了'
            elif not inst: why = '沒有安裝語音辨識，不等字幕'
            elif sid not in qd and waited > 1800:                               # 不在字幕佇列裡（失敗／被取消）：重排一次，再等 6 小時
                if not it.get('stt_re'):
                    try: self._stt_add([sid], manual=False); it['stt_re'] = 1; ch = True
                    except Exception: pass
                elif waited > 6 * 3600: why = '字幕一直沒轉好，先上傳（字幕之後補）'
            if not why: continue
            try: r = self._yt_enqueue([sid], why='phone'); it['ytq'] = r.get('n', 0)
            except Exception as ex: it['msg'] = f'{L} YouTube 排隊失敗：{ex}（下一分鐘再試）'; ch = True; continue
            it.update(pst='done', pstep=5, msg=f'手機場次 {L}：{why} → 排進 YouTube；上傳、處理好以後自動刪本機 MP4（截圖、字幕、錄音都留著）'); ch = True
            try: self._wd_log(f'📱 手機場次 {L}（#{sid}）{why}，排進 YouTube')
            except Exception: pass
        if ch: self._phr_save()
        if str(self.ui_settings.value('phr_autodel', '1')) != '1': return
        if self._purge_state().get('running') or self.__dict__.get('_phr_deling'): return
        try: ready = set(self._yt_ready_sids())
        except Exception: ready = set()
        for it in D['items'].values():
            if not it.get('psid') or it.get('pdel') or not it.get('yt') or it.get('pst') != 'done': continue
            sid = int(it['psid'])
            if sid not in ready: continue
            self._phr_deling = True
            def run(it=it, sid=sid):
                try:
                    r = self.delete_videos(str(it.get('u') or ''), sid, only_mp4=True, force_shots=True, why='yt', hold=False)
                    if r.get('ok'):
                        for _ in range(3600):
                            if not self._purge_state().get('running'): break
                            time.sleep(1)
                        it['pdel'] = int(time.time()); it['msg'] = f'手機場次 {self._sid_label(sid)}：YouTube 處理好了，本機 MP4 已刪（60 張截圖、字幕、錄音、YouTube 網址都在）'; self._phr_save()
                        try: self._wd_log(f'📱 手機場次 {self._sid_label(sid)}（#{sid}）YouTube 好了，刪本機 MP4')
                        except Exception: pass
                finally: self._phr_deling = False
            threading.Thread(target=run, name='TikLivePhoneAutoDel', daemon=True).start()
            break

    def _phr_sess_retry(self, iid):
        it = self._phr_db()['items'].get(str(iid))
        if not it or not it.get('psid'): return {'ok': False, 'message': '找不到這個手機場次'}
        it.update(pst='wait', msg='重新處理排隊中'); self._phr_save(); self._phr_sess_kick(); return {'ok': True, 'message': '重新處理'}
