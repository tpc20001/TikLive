"""V1.5.36 主程式瘦身：精選片段。
從 app.py 的 MainWindow 原封不動搬出來，第一次用到才載入（app.py 的 _lz）；全域變數用的是 app.py 的。
改這裡的函式內容可以直接改；要加參數，app.py 那一行也要一起改（預設值寫在 app.py）。
"""
from __future__ import annotations


class MainWindow:
    def _hl_now(self, sid, nxt):
        """TK_V0.8.34.017 你正在檔案總管看這場：叫精選下一個就做這場（不排最低優先；正在做別場的會先做完那場）."""
        sid = int(sid)
        if not self._vb_index().get(sid): return {'ok': False, 'message': '這場沒有 MP4'}
        if not self.cfg('hl.on') or self.cfg('hl.pause'): return {'ok': False, 'message': '精選自動分析關掉或暫停了（設定 → 精選與自動化）'}
        if self._exp_mode('hl_2s') != 'A': return {'ok': False, 'message': '「精選每 2 秒一張」在實驗工作區是關的，沒辦法先做每 2 秒圖'}
        st = self._hl_state(); has_ = bool(self._vg_s2_info(sid).get('has'))
        if not has_: st['now'] = sid
        st['now_t'] = time.time()
        try: st['nowq'] = [int(x) for x in (nxt or [])[:2] if int(x) != sid]
        except Exception: st['nowq'] = []
        if has_: return {'ok': True, 'has': True, 'message': '這場已經有每 2 秒圖；接下來的場次會先做'}
        try:
            if not st.get('running'): self._hl_tick()
        except Exception: pass
        return {'ok': True, 'message': '已排到最前面：精選會把這場整部順著讀一遍做每 2 秒圖，做好後檔案總管直接用'}

    def _hl_kw(self):
        """標籤 → 關鍵字（繁簡都放；留言與字幕都比對）. 改這裡就能加新類型."""
        return {
            'bday': ('🎂', '生日', ('生日', '生快', '壽星', '寿星', '蛋糕', '慶生', '庆生', 'happy birthday', 'hbd', '🎂')),
            'laugh': ('😂', '爆笑', ('哈哈哈', '笑死', '好好笑', '太好笑', '笑到', '😂', '🤣', 'xddd', 'lol')),
            'gossip': ('🗣', '八卦', ('八卦', '爆料', '秘密', '偷偷說', '偷偷说', '前男友', '前女友', '劈腿', '分手', '小三', '渣男', '渣女', '曖昧', '暧昧', '緋聞', '绯闻', '內幕', '内幕')),
            'heart': ('💗', '心事', ('心事', '難過', '难过', '委屈', '壓力', '压力', '想哭', '哭了', '好哭', '心情不好', '心疼', '抱抱', '秀秀', '惜惜', '不哭', '憂鬱', '忧郁', '崩潰', '崩溃')),
            'sing': ('🎤', '唱歌', ('唱歌', '好聽', '好听', '安可', '點歌', '点歌', '清唱', '🎤', '🎵', '🎶')),
            'dance': ('💃', '跳舞', ('跳舞', '舞蹈', '跳一個', '跳一个', '扭一下', '熱舞', '热舞', '韓舞', '韩舞', '女團舞', '女团舞', '💃')),
        }

    def _hl_spam(self):
        """V0.7.42.010 廣告帳號（暱稱／帳號有這些字）：他們進來刷 😂 貼圖博眼球，不算進精彩片段."""
        return ('抖幣', '抖币', '台幣', '台币', '收幣', '收币', '幣商', '币商', '換幣', '换币', '代儲', '代储', '儲值', '储值', '加賴', '加赖', '加line', '加ｌｉｎｅ',
                '兌換', '兑换', '鑽石回收', '钻石回收', '回收鑽', '回收钻', '代購', '代购', '兼職', '兼职', '賺錢', '赚钱', '投資', '投资', '客服', '私訊', '私信', '點我', '点我',
                '優惠', '优惠', '便宜賣', '出售', '收購', '收购', '換現', '换现', '現金', '现金')

    def _hl_state(self):
        app = QApplication.instance(); st = getattr(app, '_tlm_hl', None) if app is not None else self.__dict__.get('_hl_st')
        if st is None:
            st = {'lock': threading.Lock(), 'running': False, 'cur': None, 'done': 0, 'vis': 0, 'skip': {}, 'gen': None, 'wait': '', 'left': 0}
            try: app._tlm_hl = st
            except Exception: self._hl_st = st
        return st

    def _hl_light(self, sid):
        """V0.7.42.016 只要片段／PK／長度（不含很大的畫面資料）：記在記憶體，檔案沒變就不再讀（精選、主播特性用）."""
        st = self._hl_state(); c = st.setdefault('light', {}); f = self._hl_dir() / f'{int(sid)}.json'
        try: mt = f.stat().st_mtime
        except Exception: c.pop(int(sid), None); return None
        x = c.get(int(sid))
        if x and x[0] == mt: return x[1]
        lf = self._hl_dir() / f'{int(sid)}.l.json'; d = None                   # V0.8.18 小檔（不含畫面資料）：讀很快
        try:
            if lf.stat().st_mtime >= mt: d = json.loads(lf.read_text(encoding='utf-8'))
        except Exception: d = None
        if d is None:
            try: d = json.loads(f.read_text(encoding='utf-8'))
            except Exception: return None
            for k_ in [k_ for k_ in d if str(k_).startswith('_')]: d.pop(k_, None)
            try:
                t_ = lf.with_name(lf.name + '.tmp'); t_.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8'); os.replace(t_, lf)
            except Exception: pass
        c[int(sid)] = (mt, d)
        if len(c) > 20000: c.pop(next(iter(c)), None)
        return d

    def _hl_vis(self, sid, stop):
        """畫面：只解每個關鍵格（約 2～4 秒一張，不解中間的格子，很省），縮成 32×56 灰階 → 跟前一張差多少（動作）、跟整場平常的畫面差多少（不一樣的畫面）.
        回傳 [(開播第幾秒, 動作, 不一樣)]；FFmpeg 用閒置優先權＋低硬碟優先權."""
        import operator
        ff = self._experiment_ffmpeg()
        if not ff: return []
        files = {p.name: p for p in (self._vb_index().get(int(sid)) or [])}
        W, H = 32, 56; N = W * H; frames = []; st = self._hl_state()
        try: nv = any(int(g.get('vendor') or 0) == 0x10DE for g in ((getattr(getattr(self, 'sysmon', None), 'data', {}) or {}).get('gpus') or []))
        except Exception: nv = False
        for a, b, nm, off in self._hist_ranges(sid):
            p = files.get(nm)
            if p is None or not p.exists(): continue
            for gpu in ((True, False) if (nv and self.cfg('hl.gpu') and not st.get('gpu_bad')) else (False,)):   # V0.7.42.003 先用 NVIDIA 解（失敗自動改回 CPU，之後都用 CPU）
                rr = []; drv_ = self._jh_hdd_drv(p); PC = {}                       # V1.5.31 機械硬碟上的檔最多 60 倍速（約 20 MB/s）、硬碟忙就停：改成自己控（_ff_pace），-readrate 在新版 FFmpeg 壞掉
                cmd = [ff, '-hide_banner', '-nostdin', '-loglevel', 'info'] + (['-hwaccel', 'cuda'] if gpu else []) + rr + ['-skip_frame', 'nokey', '-i', str(p), '-an', '-sn', '-dn',
                           '-vf', f'scale={W}:{H}:flags=area,format=gray,showinfo', '-vsync', '0', '-f', 'rawvideo', 'pipe:1']
                try:
                    pr = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **_no_window_kwargs(idle=True))
                except Exception: continue
                try: _io_low_proc(pr)
                except Exception: pass
                pts = []
                def _err(pp=pr, out=pts):
                    for ln in iter(pp.stderr.readline, b''):
                        i = ln.find(b'pts_time:')
                        if i >= 0:
                            try: out.append(float(ln[i + 9:].split()[0]))
                            except Exception: out.append(None)
                th = threading.Thread(target=_err, daemon=True); th.start(); raw = []; t0 = time.time(); hb = [time.time()]
                def _dog(pp=pr, hb=hb):                                         # V0.7.42.016 FFmpeg 卡住（5 分鐘都沒新畫面）或被叫停：直接結束它，不會一直掛著
                    while pp.poll() is None:
                        if time.time() - hb[0] > 300 or (stop and stop()) or time.time() - t0 > 2700:
                            try: pp.kill()
                            except Exception: pass
                            return
                        time.sleep(2)
                threading.Thread(target=_dog, daemon=True).start()
                try:
                    while True:
                        blk = pr.stdout.read(N)
                        if not blk or len(blk) < N: break
                        raw.append(blk); hb[0] = time.time()
                        if drv_ and len(pts) >= len(raw) and pts[len(raw) - 1] is not None: self._ff_pace(PC, pts[len(raw) - 1], 60.0, drv_, hb, stop)
                        if (stop and stop()) or time.time() - t0 > 2400: pr.kill(); break
                finally:
                    try: pr.wait(timeout=10)
                    except Exception:
                        try: pr.kill()
                        except Exception: pass
                    th.join(timeout=5)
                if gpu and not raw and not (stop and stop()):                   # NVIDIA 解不出來：記住，之後都用 CPU
                    st['gpu_bad'] = True
                    try: self._wd_log('精彩片段：NVIDIA 解碼沒成功，改用 CPU（閒置優先權）')
                    except Exception: pass
                    continue
                if gpu: st['gpu_ok'] = st.get('gpu_ok', 0) + 1
                for k, blk in enumerate(raw):
                    if k >= len(pts) or pts[k] is None: continue
                    L = a + (pts[k] - off)
                    if a - 1 <= L <= b + 1: frames.append((L, blk))
                break
            if stop and stop(): return None
        if len(frames) < 10: return []
        frames.sort(key=lambda x: x[0])
        pk = [self._hl_is_pk(blk, W, H) for _L, blk in frames]
        for k in range(len(pk)):                                                # 單獨一張判斷錯：前後都不是就不算；前後都是就補上
            if 0 < k < len(pk) - 1 and pk[k - 1] == pk[k + 1] != pk[k]: pk[k] = pk[k - 1]
        norm = [f for f, p_ in zip(frames, pk) if not p_] or frames
        samp = norm[::max(1, len(norm) // 300)]                                  # 整場「平常的畫面」（不含 PK）：每個點取中位數（最多用 300 張）
        med = bytes(sorted(f[1][i] for f in samp)[len(samp) // 2] for i in range(N))
        out = []; prev = None; prevpk = False
        for k_, ((L, blk), p_) in enumerate(zip(frames, pk)):
            if k_ % 400 == 399: time.sleep(0.05)                                # 讓一下
            mv = (sum(map(abs, map(operator.sub, blk, prev))) / N) if prev is not None and not p_ and not prevpk else 0.0
            dv = 0.0 if p_ else sum(map(abs, map(operator.sub, blk, med))) / N
            out.append((round(L, 1), round(mv, 2), round(dv, 2), 1 if p_ else 0)); prev = blk; prevpk = p_
        return out

    def _hl_c_roomy(self, mult):
        """TK_V0.8.18.010 C 槽（預覽圖快取所在）剩餘空間 > 保留空間 × mult，而且守門員沒亮燈."""
        try:
            if self._cg2_level() >= 1: return False
            free = float(shutil.disk_usage(str(self._edit_roots()[0])).free); floor = float(self.cfg('rec.ssd_min_free') or 60) * 1024 ** 3
            return free > mult * floor
        except Exception: return False

    def _hl_vis2(self, sid, stop):
        """TK_V0.8.18.010 每 2 秒一張（精選判斷更細，例如有沒有站起來、在跳舞）：
        每個 MP4 只開一次 FFmpeg，同時做兩件事——①小圖（360 高，暫存）②縮成 32×56 灰階算動作.
        有 NVIDIA：顯示卡解全部畫面、每 2 秒拿一張回來（CPU 幾乎不用）；沒有／失敗：CPU 只解關鍵格（省力，間隔看檔案）.
        一個 MP4 對到好幾段錄影（合併過的）：每張圖對到每一段.
        回傳 (vis2, ext)：vis2＝[(開播第幾秒, 動作, 不一樣, PK, 上半動作, 下半動作)]；ext＝{檔名: (暫存資料夾, [每張檔內秒數], 完整做完?)}；
        沒有 FFmpeg／沒有檔案回 ([], {})；被叫停回 None（暫存都清掉）."""
        import operator, hashlib
        ff = self._experiment_ffmpeg()
        if not ff: return [], {}
        files = {p.name: p for p in (self._vb_index().get(int(sid)) or [])}
        R = {}
        for a, b, nm, off in self._hist_ranges(sid): R.setdefault(nm, []).append((a, b, float(off)))
        W, H = 32, 56; N = W * H; HN = (H // 2) * W; frames = []; st = self._hl_state(); ext = {}
        try: nv = any(int(g.get('vendor') or 0) == 0x10DE for g in ((getattr(getattr(self, 'sysmon', None), 'data', {}) or {}).get('gpus') or []))
        except Exception: nv = False
        troot = self._edit_roots()[0] / '_thumbs'
        try:
            if st.get('cur') is not None: st['cur']['f2n'] = int(sum((b - a) for L_ in R.values() for a, b, _o in L_) / 2); st['cur']['f2b'] = 0; st['cur']['f2'] = 0
        except Exception: pass
        def _clean():
            for v_ in ext.values(): shutil.rmtree(v_[0], ignore_errors=True)
        for nm, rr_ in R.items():
            p = files.get(nm)
            if p is None or not p.exists(): continue
            k2_ = troot / f"{int(sid)}_{hashlib.md5(nm.encode('utf-8')).hexdigest()[:10]}_g360" / '2s'
            try:                                                                # TK_V0.8.34.027 已經有每 2 秒的動作資料（預覽圖或上次精選留下的）：直接用，不再解這個 MP4
                gsz_ = (k2_ / 'gray.bin').stat().st_size; tl_ = list(json.loads((k2_ / 'index.json').read_text(encoding='utf-8')).get('t') or [])
                if tl_ and gsz_ == len(tl_) * N:
                    gbuf = (k2_ / 'gray.bin').read_bytes()
                    for k, tk in enumerate(tl_):
                        if tk is None: continue
                        blk = gbuf[k * N:(k + 1) * N]
                        for a, b, off in rr_:
                            L = a + (tk - off)
                            if a - 1 <= L <= b + 1: frames.append((L, blk))
                    st['reuse2s'] = int(st.get('reuse2s') or 0) + 1
                    try: self._exp_stat('vg_2s', 'A', reuse=1)
                    except Exception: pass
                    continue
            except Exception: pass
            tmp = troot / f"{int(sid)}_{hashlib.md5(nm.encode('utf-8')).hexdigest()[:10]}_g360" / f'.2s_{os.getpid()}'
            gb_ = float(st.get('gpu2_bad_t') or 0) > time.time() - 3600         # 顯示卡最近 1 小時連續失敗才暫時不用（1 小時後再試）
            modes = (['cuda', 'cuda_sw', 'cpu'] if (nv and self.cfg('hl.gpu') and not gb_) else ['cpu'])
            got = False
            for mode in modes:
                shutil.rmtree(tmp, ignore_errors=True)
                try: tmp.mkdir(parents=True, exist_ok=True)
                except Exception: _clean(); return [], {}
                rr = []; drv_ = self._jh_hdd_drv(p); PC = {}; sp_ = 60.0 if mode == 'cpu' else 12.0      # V1.5.31 自己控速度（_ff_pace）；用顯示卡解的每一格都要解，最多 12 倍速，不佔滿 1060 的解碼器
                if mode == 'cpu':                                               # 只解關鍵格：每一格都是真的（不補重複格）
                    hw = ['-skip_frame', 'nokey']; fc = '[0:v]split=2[a][b];'
                elif mode == 'cuda':                                            # 畫面留在顯示卡，每 2 秒才拿一張回來
                    hw = ['-hwaccel', 'cuda', '-hwaccel_output_format', 'cuda']; fc = '[0:v]fps=1/2,hwdownload,format=nv12|p010le,split=2[a][b];'
                else:
                    hw = ['-hwaccel', 'cuda']; fc = '[0:v]fps=1/2,split=2[a][b];'
                fc += '[a]scale=-2:360:flags=fast_bilinear[A];[b]scale=32:56:flags=area,format=gray,showinfo[B]'
                cmd = [ff, '-hide_banner', '-nostdin', '-loglevel', 'info'] + hw + rr + ['-i', str(p), '-filter_complex', fc,
                       '-map', '[A]', '-vsync', '0', '-q:v', '6', '-f', 'image2', str(tmp / '%06d.jpg'), '-map', '[B]', '-vsync', '0', '-f', 'rawvideo', 'pipe:1']
                try: pr = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **_no_window_kwargs(idle=True))
                except Exception: continue
                try: _io_low_proc(pr)
                except Exception: pass
                pts = []
                def _err(pp=pr, out=pts):
                    for ln in iter(pp.stderr.readline, b''):
                        i = ln.find(b'pts_time:')
                        if i >= 0:
                            try: out.append(float(ln[i + 9:].split()[0]))
                            except Exception: out.append(None)
                th = threading.Thread(target=_err, daemon=True); th.start(); raw = []; t0 = time.time(); hb = [time.time()]; killed = [False]
                def _dog(pp=pr, hb=hb, killed=killed):
                    while pp.poll() is None:
                        if time.time() - hb[0] > 300 or (stop and stop()) or time.time() - t0 > 5400:
                            killed[0] = True
                            try: pp.kill()
                            except Exception: pass
                            return
                        time.sleep(2)
                threading.Thread(target=_dog, daemon=True).start()
                try:
                    while True:
                        blk = pr.stdout.read(N)
                        if not blk or len(blk) < N: break
                        raw.append(blk); hb[0] = time.time()
                        if len(pts) >= len(raw) and pts[len(raw) - 1] is not None and (drv_ or mode != 'cpu'): self._ff_pace(PC, pts[len(raw) - 1], sp_, drv_, hb, stop)
                        try: st['cur']['f2'] = int(st['cur'].get('f2b') or 0) + len(raw)   # TK_V0.8.34.017 進度（檔案總管「這場先做」看得到）
                        except Exception: pass
                        if stop and stop(): killed[0] = True; pr.kill(); break
                finally:
                    try: rc = pr.wait(timeout=10)
                    except Exception:
                        rc = -1
                        try: pr.kill()
                        except Exception: pass
                    th.join(timeout=5)
                if stop and stop(): shutil.rmtree(tmp, ignore_errors=True); _clean(); return None
                if not raw:
                    if mode != 'cpu': continue                                  # 顯示卡這個檔不行：換下一種
                    shutil.rmtree(tmp, ignore_errors=True); break               # CPU 也解不出來：壞檔，不怪顯示卡
                if mode == 'cpu' and modes[0] == 'cuda':                       # 顯示卡失敗但 CPU 成功：才算顯示卡的問題（連續 3 次 → 1 小時內先不用）
                    st['gpu2_fail'] = int(st.get('gpu2_fail') or 0) + 1
                    if st['gpu2_fail'] >= 3:
                        st['gpu2_bad_t'] = time.time(); st['gpu2_fail'] = 0
                        try: self._wd_log('精彩片段（每 2 秒）：NVIDIA 解碼連續失敗，1 小時內先用 CPU（只解關鍵格）')
                        except Exception: pass
                elif mode != 'cpu': st['gpu2_fail'] = 0; st['gpu_ok'] = st.get('gpu_ok', 0) + 1
                try:                                                            # TK_V0.8.34.027 動作資料也留著（留每 2 秒圖時一起留，下次重算不用再解）
                    if rc == 0 and not killed[0] and len(raw) == len(pts): (tmp / 'gray.bin').write_bytes(b''.join(raw))
                except Exception: pass
                tl = []; prev_blk = None
                for k, blk in enumerate(raw):
                    tk = pts[k] if k < len(pts) else None; tl.append(tk)
                    if tk is None: continue
                    for a, b, off in rr_:
                        L = a + (tk - off)
                        if a - 1 <= L <= b + 1: frames.append((L, blk))
                ext[nm] = (tmp, tl, rc == 0 and not killed[0] and len(raw) == len(pts)); got = True
                break
            if not got: shutil.rmtree(tmp, ignore_errors=True)
        if len(frames) < 10: return [], ext
        frames.sort(key=lambda x: x[0])
        pk = [self._hl_is_pk(blk, W, H) for _L, blk in frames]
        for k in range(len(pk)):
            if 0 < k < len(pk) - 1 and pk[k - 1] == pk[k + 1] != pk[k]: pk[k] = pk[k - 1]
        norm = [f for f, p_ in zip(frames, pk) if not p_] or frames
        samp = norm[::max(1, len(norm) // 300)]
        med = bytes(sorted(f[1][i] for f in samp)[len(samp) // 2] for i in range(N))
        out = []; prev = None; prevpk = False; prevL = None
        for k_, ((L, blk), p_) in enumerate(zip(frames, pk)):
            if k_ % 400 == 399: time.sleep(0.05)
            if prev is not None and not p_ and not prevpk and L - prevL <= 12:   # 中間斷掉太久（沒錄到）不算動作
                df = list(map(abs, map(operator.sub, blk, prev))); mv = sum(df) / N; mt = sum(df[:HN]) / HN; mb = sum(df[HN:]) / (N - HN)
            else: mv = mt = mb = 0.0
            dv = 0.0 if p_ else sum(map(abs, map(operator.sub, blk, med))) / N
            out.append((round(L, 1), round(mv, 2), round(dv, 2), 1 if p_ else 0, round(mt, 2), round(mb, 2))); prev = blk; prevpk = p_; prevL = L
        return out, ext

    def _hl_vdance(self, vis2, ispk_at, pad):
        """V0.8.31 🕺 跳舞（每 2 秒的畫面）：抓完整的「起身 → 坐下」.
        每格「在跳」＝動作比這場平常大很多、上下半身都在動，或畫面跟平常差很多（站起來）而且有在動；前後 6 秒內一半以上在跳才算.
        一段：中間停 40 秒以內（換歌）不切；碰到 PK、沒錄到超過 60 秒就切；20 秒以上才算；不限長度. 前後各多抓 pad 秒（預設 2 分鐘），多抓的部分碰到 PK 就停在 PK 前."""
        V = sorted((x for x in vis2 if len(x) >= 6), key=lambda x: x[0])
        if len(V) < 30: return []
        pkf = [bool(x[3]) or bool(ispk_at and ispk_at(x[0])) for x in V]
        NP = [x for x, p_ in zip(V, pkf) if not p_]
        if len(NP) < 20: return []
        def mm(vals):
            vs = sorted(vals); md = vs[len(vs) // 2]; md2 = sorted(abs(v - md) for v in vs)[len(vs) // 2]; return md, 1.4826 * md2 + 0.5
        mmv, smv = mm([x[1] for x in NP]); mdv, sdv = mm([x[2] for x in NP])
        act = []
        for x, p_ in zip(V, pkf):
            if p_: act.append(False); continue
            z = (x[1] - mmv) / smv; zd = (x[2] - mdv) / sdv
            act.append((z >= 2.0 and x[1] >= 2.5 and min(x[4], x[5]) >= 0.4 * max(x[4], x[5], 0.01)) or (zd >= 3.0 and x[1] >= 1.5))
        n = len(V); dance = [False] * n; j0 = 0; j1 = 0; cnt = 0                 # 前後 6 秒的視窗
        for i in range(n):
            while j1 < n and V[j1][0] <= V[i][0] + 6: cnt += act[j1]; j1 += 1
            while V[j0][0] < V[i][0] - 6: cnt -= act[j0]; j0 += 1
            dance[i] = (not pkf[i]) and act[i] or (not pkf[i] and cnt >= 0.5 * (j1 - j0))
        pkiv = []                                                               # PK 的時段（給多抓的部分用）
        for x, p_ in zip(V, pkf):
            if p_:
                if pkiv and x[0] - pkiv[-1][1] <= 8: pkiv[-1][1] = x[0]
                else: pkiv.append([x[0], x[0]])
        core = []; st = None; last = None; zs = []; prevT = None
        def close():
            if st is not None and last is not None and last - st >= 20: core.append([st, last, sum(zs) / max(1, len(zs))])
        for i, x in enumerate(V):
            t = x[0]
            if pkf[i] or (prevT is not None and t - prevT > 60): close(); st = None; last = None; zs = []
            if dance[i]:
                if st is None: st = t; zs = []
                last = t; zs.append(max(0.0, (x[1] - mmv) / smv))
            elif st is not None and t - last > 40: close(); st = None; last = None; zs = []
            prevT = t
        close()
        out = []
        for a, b, zm in core:
            pa = max(0.0, a - pad); pb = b + pad
            for p0, p1 in pkiv:
                if p1 < a and p1 + 2 > pa: pa = p1 + 2                           # 前面多抓的碰到 PK：從 PK 之後開始
                if p0 > b and p0 - 2 < pb: pb = p0 - 2                           # 後面多抓的碰到 PK：在 PK 之前結束
            sc = round(min(9.0, max(0.5, zm) * 0.6 * ((b - a) / 30.0) ** 0.5), 2)
            if out and pa <= out[-1][1]: out[-1][1] = max(out[-1][1], round(pb)); out[-1][2] = max(out[-1][2], sc)
            else: out.append([round(pa), round(pb), sc, ['vdance']])
        return out

    def _hl_2s_finish(self, sid, ext, keep):
        """TK_V0.8.18.010 精選分析完：從每 2 秒那批挑出檔案總管用的每 30 秒一張（檔名跟原本完全一樣）.
        每 2 秒的圖：keep＝True 留 15 天（_hl_2s_gc 會刪）；不然刪掉. 每 30 秒的格子 95% 以上做到、而且 FFmpeg 完整跑完，才標「預覽圖做好了」."""
        S = 30; need = got = 0; all_ok = bool(ext)
        try: R = self._hist_ranges(sid)
        except Exception: R = []
        for nm, (tmp, tl, ok_) in ext.items():
            try:
                all_ok = all_ok and ok_
                d = tmp.parent; d.mkdir(parents=True, exist_ok=True)
                ts = sorted((t, k) for k, t in enumerate(tl) if t is not None)
                import bisect
                tv = [t for t, _k in ts]
                for a, b, nm2, off in R:
                    if nm2 != nm: continue
                    f = math.ceil(float(off) / S) * S; f1 = float(off) + (b - a)
                    while f < f1 - 0.5:
                        need += 1; o = d / f'{self._vg_grid_name(f, a, off)}.jpg'
                        if o.exists(): got += 1
                        elif tv:
                            j = bisect.bisect_left(tv, f); cand = [c for c in (j - 1, j) if 0 <= c < len(tv)]
                            c = min(cand, key=lambda c: abs(tv[c] - f)); t, k = ts[c]; src = tmp / f'{k + 1:06d}.jpg'
                            if abs(t - f) <= 2.5 and src.exists() and src.stat().st_size > 300:
                                shutil.copyfile(str(src), str(o)); got += 1
                        f += S
            except Exception: all_ok = False
            finally:
                try:
                    k2 = tmp.parent / '2s'
                    if keep and any(tmp.glob('*.jpg')):
                        shutil.rmtree(k2, ignore_errors=True); os.replace(str(tmp), str(k2))
                        try: by = sum(f.stat().st_size for f in k2.iterdir())
                        except Exception: by = 0
                        (k2 / 'index.json').write_text(json.dumps({'f': nm, 't': tl, 'at': time.time(), 'bytes': by}), encoding='utf-8')
                except Exception: pass
                shutil.rmtree(tmp, ignore_errors=True)
        try:
            if all_ok and need and got >= 0.95 * need and len(ext) >= len({x[2] for x in R}): self._vgi_mark(sid, True)
        except Exception: pass

    def _hl_2s_gc(self, force_level):
        """TK_V0.8.18.010 每 2 秒的圖：15 天後刪、總量最多 hl.keep2s_gb（預設 60 GB，超過從最舊的刪）；
        C 槽守門員第 1 級：只留 3 天內、上限減半；第 2 級以上：全刪（C 不准滿）. 也清掉當機留下的暫存（6 小時以上）."""
        try: lv = int(force_level if force_level is not None else self._cg2_level())
        except Exception: lv = 0
        now = time.time(); L = []; n = 0; by = 0.0
        try: cap = max(5.0, float(self.cfg('hl.keep2s_gb') or 60)) * 1e9
        except Exception: cap = 60e9
        if lv == 1: cap *= 0.5
        age = 15 * 86400 if lv <= 0 else 3 * 86400
        for r in self._edit_roots():
            td = r / '_thumbs'
            if not td.exists(): continue
            for d in td.glob('*_g360'):
                for t in list(d.glob('.2s_*')) + list(d.glob('.op_*')):          # TK_V0.8.34.028 預覽圖整段一次做的暫存也清（現在可能很大）
                    try:
                        if now - t.stat().st_mtime > 6 * 3600: shutil.rmtree(t, ignore_errors=True)
                    except Exception: pass
                k = d / '2s'
                try: mt = k.stat().st_mtime
                except Exception: continue
                L.append((mt, k))
                time.sleep(0.001)
        L.sort(reverse=True)                                                    # 新的先留
        for mt, k in L:
            sz = 0.0
            try: sz = float(json.loads((k / 'index.json').read_text(encoding='utf-8')).get('bytes') or 0)
            except Exception: pass
            if not sz: sz = 15e6 * 30                                           # 讀不到大小：當作 450 MB（寧可早刪）
            if lv >= 2 or now - mt > age or by + sz > cap:
                shutil.rmtree(k, ignore_errors=True); continue
            n += 1; by += sz
        try:
            with _EXP_LOCK: self._exp_cfg()['stats'].setdefault('hl_2s', {})['keep'] = {'n': n, 'gb': round(by / 1e9, 2), 't': round(now)}
        except Exception: pass
        return n, by / 1e9

    def _hl_analyze(self, sid, vis, vis2):
        """一場：每 30 秒一格，畫面／留言／禮物／字幕各自算「比平常多多少」→ 有標籤的格子連起來＝一段精彩，最多 15 段."""
        sid = int(sid); B = 30.0; KW = self._hl_kw()
        r = self._web_db('SELECT live_start_epoch, started_at, ended_at FROM sessions WHERE id=?', (sid,))
        dur = 0.0
        if r:
            try:
                lse, st0, en0 = r[0]; t0 = float(lse) if lse else datetime.fromisoformat(str(st0)).timestamp()
                dur = max(0.0, datetime.fromisoformat(str(en0)).timestamp() - t0) if en0 else 0.0
            except Exception: pass
        com0 = self._web_db('SELECT live_sec, comment, username, nickname FROM comments WHERE session_id=? LIMIT 200000', (sid,))
        SP = self._hl_spam()
        def _sp(u, n):
            t = (str(u or '') + ' ' + str(n or '')).lower().replace(' ', '')
            return any(w in t for w in SP)
        spam_u = {r[2] for r in com0 if _sp(r[2], r[3])}
        com = [(r[0], r[1], str(r[2] or r[3] or '')) for r in com0 if r[2] not in spam_u]       # V0.7.42.010 廣告帳號整個不算
        gif = self._web_db('SELECT live_sec, diamonds FROM gifts WHERE session_id=? LIMIT 100000', (sid,))
        subs = []
        try: subs = json.loads(_stt_sub_path(sid).read_text(encoding='utf-8')).get('segs') or []
        except Exception: pass
        mx = max([dur] + [float(x[0] or 0) for x in com[-50:]] + [float(x[0] or 0) for x in gif[-50:]] + [float(x[1]) for x in subs[-5:]] + [float(x[0]) for x in (vis or [])[-5:]])
        nb = int(mx // B) + 1
        if nb < 4: return {'v': 4, 'sid': sid, 't': time.time(), 'dur': mx, 'vis': vis is not None, 'segs': [], 'nb': nb, 'fine': bool(vis2)}
        cc = [0] * nb; gd = [0.0] * nb; kc = {k: [0] * nb for k in KW}; ks = {k: [0] * nb for k in KW}
        cu = [set() for _ in range(nb)]; ku = {k: [set() for _ in range(nb)] for k in KW}     # 算「幾個人」不是「幾則」：同一個人刷 20 次只算 1
        for ls, tx, who in com:
            try: i = int(float(ls or 0) // B)
            except Exception: continue
            if not 0 <= i < nb: continue
            cu[i].add(who); t = str(tx or '').lower()
            for k, (_e, _n, words) in KW.items():
                if any(w in t for w in words): ku[k][i].add(who)
        cc = [len(x) for x in cu]
        for k in KW: kc[k] = [len(x) for x in ku[k]]
        for ls, dm in gif:
            try: i = int(float(ls or 0) // B)
            except Exception: continue
            if 0 <= i < nb: gd[i] += float(dm or 0)
        for a, b, tx in subs:
            try: i = int(float(a) // B)
            except Exception: continue
            if not 0 <= i < nb: continue
            t = str(tx or '').lower()
            for k, (_e, _n, words) in KW.items():
                if any(w in t for w in words): ks[k][i] += 1
        mv = [0.0] * nb; dv = [0.0] * nb; pkn = [0] * nb; fn = [0] * nb
        for v_ in (vis or []):
            L, m, d = v_[0], v_[1], v_[2]; i = int(L // B)
            if 0 <= i < nb:
                fn[i] += 1
                if len(v_) > 3 and v_[3]: pkn[i] += 1
                else: mv[i] = max(mv[i], m); dv[i] = max(dv[i], d)
        PW = self._hl_pkwords(); pkc = [0] * nb
        for ls, tx, _who in com:
            try: i = int(float(ls or 0) // B)
            except Exception: continue
            if 0 <= i < nb and any(w in str(tx or '').lower() for w in PW): pkc[i] += 1
        for a, b, tx in subs:
            try: i = int(float(a) // B)
            except Exception: continue
            if 0 <= i < nb and any(w in str(tx or '').lower() for w in PW): pkc[i] += 3
        ispk = [(fn[i] and pkn[i] >= 0.4 * fn[i]) or pkc[i] >= 4 for i in range(nb)]       # V0.7.42.004 PK 的時段整段排除
        for i in range(nb):                                                     # PK 前後 1 格也算（PK 開始、結束的那幾秒）
            if ispk[i]: continue
            if (i > 0 and fn[i - 1] and pkn[i - 1] >= 0.4 * fn[i - 1]) and (i + 1 < nb and fn[i + 1] and pkn[i + 1] >= 0.4 * fn[i + 1]): ispk[i] = True
        zc = self._hl_z(cc); zg = self._hl_z(gd)
        live = [i for i in range(nb) if mv[i] > 0 or dv[i] > 0]
        zm = self._hl_z([mv[i] for i in live]); zd = self._hl_z([dv[i] for i in live]); ZM = [0.0] * nb; ZD = [0.0] * nb
        for j, i in enumerate(live): ZM[i] = zm[j]; ZD[i] = zd[j]
        tags = [None] * nb; sc = [0.0] * nb
        for i in range(nb):
            if ispk[i]: continue                                                # PK：不放精選
            T = {}
            if vis and (ZM[i] >= 3.5 or ZD[i] >= 3.5) and mv[i] >= 2.0: T['move'] = max(ZM[i], ZD[i]) * 0.6
            if cc[i] >= 8 and zc[i] >= 3: T['chat'] = min(6.0, zc[i] * 0.4)     # 8 個不同的人以上
            for k in KW:
                h = kc[k][i] + 3 * ks[k][i]
                if h >= (4 if k == 'laugh' else 3): T[k] = min(6.0, 1.0 + h * 0.4)
            if T: tags[i] = T; sc[i] = sum(T.values())
        segs = []; i = 0
        while i < nb:
            if not tags[i]: i += 1; continue
            j = i; T = dict(tags[i]); s = sc[i]; best = sc[i]
            while j + 1 < nb and (tags[j + 1] or (j + 2 < nb and tags[j + 2])) and (j + 1 - i) * B < 300:
                j += 1
                if tags[j]:
                    for k, v in tags[j].items(): T[k] = max(T.get(k, 0), v)
                    s += sc[j]; best = max(best, sc[j])
            a0 = max(0.0, i * B - 15); b0 = min(mx, (j + 1) * B + 10)
            segs.append([round(a0), round(b0), round(best + 0.3 * (s - best), 2), sorted(T, key=lambda k: -T[k])]); i = j + 1
        segs.sort(key=lambda x: -x[2]); segs = segs[:15]
        if vis2:                                                                # V0.8.31 🕺 跳舞：完整起身→坐下，不受 15 段限制
            try: segs += self._hl_vdance(vis2, lambda t: 0 <= int(t // B) < nb and ispk[int(t // B)], pad=float(self.cfg('hl.dance_pad') or 120))
            except Exception: pass
        segs = sorted(segs, key=lambda x: x[0])
        pkr = []
        for i in range(nb):
            if ispk[i]:
                if pkr and pkr[-1][1] == i * B: pkr[-1][1] = (i + 1) * B
                else: pkr.append([i * B, (i + 1) * B])
        return {'v': 4, 'sid': sid, 't': time.time(), 'dur': round(mx), 'vis': vis is not None, 'segs': segs, 'nb': nb, 'fine': bool(vis2),
                'srt': bool(subs), 'nc': len(com), 'ng': len(gif), 'pk': pkr, 'spam': len(spam_u)}

    def _hl_save(self, sid, d):
        p = self._hl_dir(); p.mkdir(parents=True, exist_ok=True); f = p / f'{int(sid)}.json'; t = f.with_suffix('.tmp')
        t.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8'); os.replace(t, f)
        try:                                                                    # V0.8.18 順便存一份不含畫面資料的小檔（精選頁讀這個）
            lf = p / f'{int(sid)}.l.json'; t2 = p / f'{int(sid)}.l.json.tmp'
            t2.write_text(json.dumps({k: v for k, v in d.items() if not str(k).startswith('_')}, ensure_ascii=False), encoding='utf-8'); os.replace(t2, lf)
        except Exception: pass
        try: self._hl_idx()[int(sid)] = (int(d.get('v') or 1), bool(d.get('vis')), bool(d.get('novis')), f.stat().st_mtime, bool(d.get('fine') or d.get('nofine')))
        except Exception: pass

    def _hl_idx(self):
        """V0.7.42.009 做過的結果記在記憶體：{sid: (版本, 有畫面, 解不出畫面, 存檔時間)}；第一次讀一遍資料夾，之後不用每次都讀幾千個檔."""
        st = self._hl_state(); idx = st.get('idx2')                             # TK_V0.8.18.010 多一欄（每 2 秒做過沒）→ 換新名字：熱更新會重讀、退回舊版也不會壞
        if idx is None:
            idx = {}
            try:
                for f in self._hl_dir().glob('*.json'):
                    if f.name.endswith('.l.json'): continue                      # V0.8.18 小檔不算
                    try:
                        lf = f.with_name(f.stem + '.l.json')
                        src = lf if lf.exists() and lf.stat().st_mtime >= f.stat().st_mtime else f
                        d = json.loads(src.read_text(encoding='utf-8')); idx[int(f.stem)] = (int(d.get('v') or 1), bool(d.get('vis')), bool(d.get('novis')), f.stat().st_mtime, bool(d.get('fine') or d.get('nofine')))
                    except Exception: pass
            except Exception: pass
            st['idx2'] = idx
        return idx

    def _hl_sub_mt(self):
        """TK_V0.8.34.003 {sid: 字幕檔修改時間}：一次 scandir，2 分鐘快取."""
        c = self.__dict__.get('_hsm_c')
        if c and time.time() - c[0] < 120: return c[1]
        m = {}
        try:
            with os.scandir(str(_stt_subs_dir())) as it_:
                for e in it_:
                    nm = e.name
                    if nm.endswith('.json') and nm[:-5].isdigit():
                        try: m[int(nm[:-5])] = e.stat().st_mtime
                        except Exception: pass
        except Exception: pass
        self.__dict__['_hsm_c'] = (time.time(), m); return m

    def _hl_biggest(self, cand):
        """TK_V0.8.85 候選場次裡 MP4 最大的那場（大小用影片索引的快取；沒有的才去查檔案）."""
        try: SZ = self._video_index_cached(300) or {}
        except Exception: SZ = {}
        vi = self._vb_index(); best = None; mc = self.__dict__.setdefault('_hlb_sz', {}); n_st = 0
        for sid, w in cand:
            b = (SZ.get(sid) or (0, 0))[0] or mc.get(sid, 0)
            if not b and n_st < 200:                                            # TK_V0.8.92 影片索引還沒好：最多查 200 個檔（記住），不會一次把整顆 E 槽 stat 一遍
                for p_ in vi.get(sid) or []:
                    n_st += 1
                    try: b += p_.stat().st_size
                    except Exception: pass
                mc[sid] = b
            if best is None or b > best[0]: best = (b, (sid, w))
        return best[1] if best else None

    def _hl_next(self):
        """下一場要做的：最近 30 天已經下播的場次，新的先. 沒做過 → 先做；做過但沒有畫面、現在有 MP4 → 補畫面；字幕比上次新 → 重算."""
        st = self._hl_state(); now = time.time(); day0 = '1970-01-01'                # V0.8.31 不限日期：全部場次都重做
        try:                                                                    # TK_V0.8.34.017 你正在檔案總管看的這場：插到最前面（做每 2 秒圖）
            ns_ = int(st.get('now') or 0)
            if ns_ and now - float(st.get('now_t') or 0) < 3 * 3600:
                if self._vb_index().get(ns_) and ns_ not in self._busy_session_ids():
                    x_ = self._hl_idx().get(ns_)
                    return (ns_, 'fine' if (x_ and x_[1] and self._exp_mode('hl_2s') == 'A') else True)
                st['now'] = 0
            elif ns_: st['now'] = 0
            if not st.get('now'):                                               # TK_V0.8.34.018 你接下來可能會看的 1～2 場（檔案總管的下一場）：比一般場次先做，但照最低優先的門檻
                Q = [x for x in list(st.get('nowq') or []) if now - float(st.get('now_t') or 0) < 3 * 3600]
                while Q:
                    q_ = int(Q[0])
                    if self._vb_index().get(q_) and q_ not in self._busy_session_ids() and now - st['skip'].get(q_, 0) >= 6 * 3600 and not self._vg_s2_info(q_).get('has'):
                        x_ = self._hl_idx().get(q_); st['nowq'] = Q[1:]; st['nowq_pick'] = q_
                        return (q_, 'fine' if (x_ and x_[1] and self._exp_mode('hl_2s') == 'A') else True)
                    Q.pop(0)
                st['nowq'] = []
        except Exception: pass
        busy = self._busy_session_ids(); vi = self._vb_index(); n = 0; pick = None; IX = self._hl_idx(); pick_y = None; SUBM = self._hl_sub_mt(); CAND = []
        try: YW = {int(x['sid']) for x in self._yt_q()['items'] if x.get('state') == 'wait'}     # V0.8.20 排著要上傳 YouTube 的先分析（上傳前要先做完）
        except Exception: YW = set()
        gs_ = self._g_sids()                                                    # TK_V0.9.55 G 級只要 60 張，不做精彩分析的每 2 秒圖
        for (sid,) in self._web_db("SELECT id FROM sessions WHERE started_at >= ? AND ended_at IS NOT NULL ORDER BY id DESC LIMIT 50000", (day0,)):
            sid = int(sid)
            if sid in gs_: continue
            if sid in busy or now - st['skip'].get(sid, 0) < 6 * 3600: continue
            x = IX.get(sid); want_vis = bool(vi.get(sid))
            if x and want_vis and now - (st.get('vwait') or {}).get(sid, 0) < 3600: want_vis = False      # 畫面等一下再補
            if x:
                v_, vis_, novis_, mt_ = x[:4]
                if v_ < 4:                                                       # V0.8.31 新的跳舞規則：全部重做（有每 2 秒資料的直接重算；沒有、又有 MP4 的用每 2 秒重新解）
                    if want_vis and vis_ and not novis_ and len(x) > 4 and not x[4] and self._exp_mode('hl_2s') == 'A':
                        n += 1; CAND.append((sid, 'fine'))
                        if pick is None: pick = (sid, 'fine')
                        if pick_y is None and sid in YW: pick_y = (sid, 'fine')
                        continue
                elif vis_ or not want_vis or novis_:
                    if not (SUBM.get(sid, 0) > mt_): continue                   # TK_V0.8.34.003 字幕時間一次掃整個資料夾（不再每場各問一次硬碟）
            n += 1; CAND.append((sid, want_vis))
            if pick is None: pick = (sid, want_vis)
            if pick_y is None and sid in YW: pick_y = (sid, want_vis)
        st['left'] = n
        try:                                                                    # TK_V0.9.93 S 級主播的場次永遠先分析
            SS_ = self._s_sids(); SC_ = [c for c in CAND if c[0] in SS_]
            if SC_: return self._hl_biggest(SC_) if str(self.cfg('hl.order') or 'big') == 'big' else SC_[0]
        except Exception: pass
        if pick_y is not None: return pick_y
        if CAND and str(self.cfg('hl.order') or 'big') == 'big': pick = self._hl_biggest(CAND)   # TK_V0.8.85 檔案大的先做
        for sid in sorted(YW, reverse=True):                                   # 排著上傳、但超過 30 天還沒分析過的（例如審核 S 最近 60 天）
            if sid in busy or now - st['skip'].get(sid, 0) < 6 * 3600 or not vi.get(sid): continue
            x = IX.get(sid)
            if not x or x[0] < 4 or (not x[1] and not x[2] and now - (st.get('vwait') or {}).get(sid, 0) > 3600): return (sid, True)
            if self._exp_mode('hl_2s') == 'A' and len(x) > 4 and not x[4] and x[1] and not x[2] and now - (st.get('vwait') or {}).get(sid, 0) > 3600: return (sid, 'fine')
        if pick is None and self._exp_mode('hl_2s') == 'A':                     # TK_V0.8.18.010 新場次都做完 → 舊場次一場一場回頭用每 2 秒重做（新的先，不限 30 天，有 MP4 才做）
            nb = 0; bp = None
            for sid, x in sorted(IX.items(), reverse=True):
                if len(x) < 5 or x[4] or not x[1] or x[2] or not vi.get(sid) or sid in busy or now - st['skip'].get(sid, 0) < 6 * 3600: continue
                if now - (st.get('vwait') or {}).get(sid, 0) < 3600: continue
                nb += 1; CAND.append((sid, 'fine'))
                if bp is None: bp = (sid, 'fine')
            st['back'] = nb
            if CAND and str(self.cfg('hl.order') or 'big') == 'big': bp = self._hl_biggest(CAND)
            try:
                with _EXP_LOCK: self._exp_cfg()['stats'].setdefault('hl_2s', {}).setdefault('left', {})['back'] = nb
            except Exception: pass
            return bp
        return pick

    def _hl_low_ok(self, running, yt):
        """TK_V0.8.32 精選＝最低優先. (可以做, 原因). 5 秒快取（解碼時每幾秒問一次也不花力氣）；只讀現有的數字，不多量任何東西.
        running=True（精選自己的 FFmpeg 正在解碼）：自己用的顯示卡／硬碟不算，只看別的工作，CPU、硬碟門檻放寬（不會自己把自己停掉）."""
        ck = ('_hlo_c1' if running else '_hlo_c') + ('y' if yt else '')
        c = self.__dict__.get(ck); now = time.time()
        if c and now - c[0] < 5: return c[1]
        res = (True, '')
        try:
            b_, w_ = self._busy_guard()
            if b_: res = (False, w_)
            elif self.cfg('hl.low'):
                why = []
                lane = getattr(QApplication.instance(), '_tlm_hdd_lane', None)
                if lane is not None and not getattr(lane, 'dead', False) and getattr(lane, 'cur', None): why.append('正在搬檔到 E 槽')
                try:
                    if self._shp_state().get('cur'): why.append('正在批量截圖')
                except Exception: pass
                conv = False
                try:
                    q = _merge_queue(); conv = any(_mq_act_t(q))
                except Exception: pass
                try:
                    if any((j or {}).get('state') == 'convert' for j in list(_flv_jobs().values())): conv = True
                except Exception: pass
                stt = False
                try: stt = bool(self._stt_busy())
                except Exception: pass
                gconv = False
                try: gconv = self._gpu_conv_now()
                except Exception: pass
                if gconv: why.append('顯示卡在轉檔')
                H = list(_PerfInfo.get().hist)[-20:]
                def avg(k):
                    v = [h.get(k) for h in H if h.get(k) is not None]
                    return (sum(v) / len(v)) if len(v) >= 5 else None
                cut = 15 if (conv or stt) else 0
                mc = max(10, int(self.cfg('hl.max_cpu') or 55) - cut); mg = max(10, int(self.cfg('hl.max_gpu') or 50) - cut); md = int(self.cfg('hl.max_disk') or 50)
                if yt: mc = min(95, mc + 15); md = min(95, md + 15)                  # TK_V0.8.34.001 排著要上傳 YouTube 的場次：精選做完才能移到暫放、空出空間 → 比一般精選優先一點
                if self._exp_mode('hl_2s') == 'A': mc = max(mc, 75); md = max(md, 65); mg = max(mg, 85)   # TK_V0.8.92 每 2 秒圖是顯示卡解碼＋最低優先：CPU 75%、硬碟 65% 以下就可以（原本 55%／50% 錄影時幾乎永遠等不到）
                if running: mc = min(95, mc + 25); md = min(95, md + 30); mg = 101
                cpu = avg('cpu'); gpu = avg('gpu')
                if cpu is not None and cpu > mc: why.append(f'CPU {cpu:.0f}%（上限 {mc}%）')
                if gpu is not None and gpu > mg: why.append(f'顯示卡 {gpu:.0f}%（上限 {mg}%）')
                d = (getattr(getattr(self, 'sysmon', None), 'data', {}) or {})
                if d.get('t') and now - float(d.get('t') or 0) <= 30:
                    busy = dict(d.get('disk_busy') or {}); ud = self.__dict__.get('_used_drives')
                    if ud: busy = {k: v for k, v in busy.items() if str(k).upper()[:2] in ud}
                    if busy:
                        k_, v_ = max(busy.items(), key=lambda kv: kv[1])
                        if yt:                                                  # 上傳自己讀硬碟造成的忙碌不算（不然上傳一直傳、要上傳的精選永遠做不了）
                            try:
                                rd_ = [n_ for t_, n_ in list(self._yt_state().get('rd') or []) if now - t_ < 6]
                                v_ = max(0.0, v_ - min(v_, sum(rd_) / 6.0 / 1.5e6))
                            except Exception: pass
                        if v_ > md: why.append(f'{str(k_)[:2]} 硬碟 {v_:.0f}%（上限 {md}%）')
                if why:
                    tag = '・'.join(x for x in (('轉檔中' if conv else ''), ('轉字幕中' if stt else '')) if x)
                    res = (False, '、'.join(why[:2]) + (f'（{tag}，讓它們先）' if tag else ''))
        except Exception: res = (True, '')
        self.__dict__[ck] = (now, res); return res

    def _hl_low_wait(self, st, gen, yt):
        """TK_V0.8.32 等到能做為止（連續 30 秒都 OK 才開始，不會一閒一忙一直開開關關）；回 False＝被叫停."""
        ok_since = None; miss = 0; st['stage'] = '等電腦閒'
        while st.get('gen') is gen and self.cfg('hl.on'):
            st['beat'] = time.time()
            if st.get('now'): return False                                      # TK_V0.8.34.017 有你正在看的場次要先做：回去重挑
            ok, why = self._hl_low_ok(yt=yt)
            if ok:
                miss = 0
                if ok_since is None: ok_since = time.time()
                if time.time() - ok_since >= 20 or not self.cfg('hl.low'): st['wait'] = ''; st['low'] = ''; return True
                st['wait'] = '電腦閒下來了，再看一下就開始'
            else:
                miss += 1; st['low'] = why; st['low_n'] = int(st.get('low_n') or 0) + 1
                if miss >= 2 or ok_since is None: ok_since = None; st['wait'] = '⏸ 最低優先，先讓：' + why    # TK_V0.8.92 偶爾跳一下不算（連續 2 次忙才重算），不會一直「再看一下」
            time.sleep(10)
        return False

    def _hl_vis_idle(self):
        """TK_V0.8.92 每 2 秒圖開始解之前（不是你指定的那場）：只讓「效能保護／C 槽守門員」和「檔案總管畫面上正在要的圖」。
        搬檔到 E、硬碟忙交給 IoGovernor（E 忙會自動暫停 FFmpeg），不再一直等到「完全沒事」."""
        try:
            b_, w_ = self._busy_guard()
            if b_: return False, '電腦忙：' + w_
        except Exception: pass
        pq = getattr(QApplication.instance(), '_tlm_vg_prio', None) or [0, 0, 0]
        if sum(pq[:3]): return False, '檔案總管畫面上的圖先'
        return True, ''

    def _hl_yield(self, sid, wait):
        """TK_V0.8.34.010 要刪／搬這場的 MP4：精選正在解這場就叫它先停（之後重做），等它放開檔案（背景執行緒呼叫）."""
        try:
            st = self._hl_state(); st.setdefault('skip', {})[int(sid)] = time.time()   # TK_V0.8.34.015 6 小時內不要再挑這場（不然刪／搬之前又被拿回去解）
            c = st.get('cur')
            if not c or int(c.get('sid') or 0) != int(sid): return True
            st['abort_sid'] = int(sid); t0 = time.time()
            while time.time() - t0 < wait:
                c = st.get('cur')
                if not c or int(c.get('sid') or 0) != int(sid):
                    if st.get('abort_sid') == int(sid): st['abort_sid'] = 0
                    return True
                time.sleep(1)
        except Exception: pass
        return False

    def _hl_low_stop(self, st):
        """TK_V0.8.32 做到一半時：連續 60 秒不能做就中斷（那場之後重做）."""
        try:                                                                    # TK_V0.8.34.015 一旦決定停，這一場之後每次問都回「停」（解碼迴圈、看門狗、收尾都會問）
            sid_ = int((st.get('cur') or {}).get('sid') or 0)
            if sid_ and (st.get('abort_sid') == sid_ or st.get('_cut') == sid_):
                if st.get('abort_sid') == sid_: st['low'] = '這場的 MP4 要被刪／搬走，先停'
                return True
        except Exception: sid_ = 0
        if st.get('now_job'): return False                                      # 你正在看的這場：不因為門檻中斷
        ok, why = self._hl_low_ok(running=True, yt=bool(st.get('yw_job'))); now = time.time()
        if ok: st.pop('_low_t', None); return False
        t0 = st.setdefault('_low_t', now)
        if now - t0 >= 60: st['low'] = why; st['low_cut'] = int(st.get('low_cut') or 0) + 1; st.pop('_low_t', None); st['_cut'] = sid_; return True
        return False

    def _hl_boss(self, gen):
        st = self._hl_state()
        try:
            while self.cfg('hl.on') and st.get('gen') is gen:
                st['beat'] = time.time(); st['stage'] = '挑下一場'
                try: nx = self._hl_next()
                except Exception: nx = None
                if nx is None: st['wait'] = '全部做完了，10 分鐘後再看有沒有新的場次'; st['cur'] = None; self._hl_sleep(600, gen); continue
                if not self._busy_wait(st, 'wait', stop=lambda: st.get('gen') is not gen, max_s=600):   # V0.7.42.041 電腦很忙：這場先不分析
                    if st.get('nowq_pick') == int(nx[0]): st['nowq'] = [int(nx[0])] + list(st.get('nowq') or []); st['nowq_pick'] = 0   # TK_V0.8.34.024 「下一場先做」放回去
                    continue
                try: st['yw_job'] = int(nx[0]) in {int(x['sid']) for x in self._yt_q()['items'] if x.get('state') == 'wait'}
                except Exception: st['yw_job'] = False
                st['now_job'] = int(nx[0]) == int(st.get('now') or 0)            # TK_V0.8.34.017 你正在看的這場：不排最低優先（只讓錄影、電腦很忙）
                if not st['now_job'] and not self._hl_low_wait(st, gen, yt=st['yw_job']):
                    if st.get('nowq_pick') == int(nx[0]): st['nowq'] = [int(nx[0])] + list(st.get('nowq') or []); st['nowq_pick'] = 0
                    continue
                st['nowq_pick'] = 0
                if st['now_job']: st['now'] = 0                                 # TK_V0.8.34.021 開始做就用掉這個請求（不管成功與否都不會一直重挑同一場）    # TK_V0.8.32 最低優先：轉檔／轉字幕／搬檔在做、或超過門檻就先等（要上傳的場次門檻鬆一點）
                st['wait'] = ''; st.pop('_low_t', None); st['_cut'] = 0
                if st.get('abort_sid') and st.get('abort_sid') != int(nx[0]): st['abort_sid'] = 0
                sid, want_vis = nx; t_job = time.time(); refine = want_vis == 'fine'; st['cur'] = {'sid': sid, 'name': self._shp_name(sid) if hasattr(self, '_shp_name') else '', 't': time.time(), 'step': '留言／禮物／字幕'}
                vis = None; vis2 = None; ext2 = {}
                try:
                    old = self._hl_get(sid) or {}
                    later = False
                    if want_vis and (refine or not old.get('vis') or int(old.get('v') or 1) < 2):       # V0.7.42.004 舊版沒判斷 PK：畫面重做（v2→v3 只改留言規則，畫面沿用）
                        tw = time.time(); ok = False
                        while st.get('gen') is gen and time.time() - tw < 600:
                            if st.get('now') and not st.get('now_job'): ok, why = False, '先做你正在看的那場'; break
                            ok, why = (True, '') if st.get('now_job') else (self._hl_vis_idle() if self._exp_mode('hl_2s') == 'A' else (self._vgi_idle(fx=True, slow=False) if hasattr(self, '_vgi_idle') else (True, '')))   # TK_V0.8.92 每 2 秒圖（顯示卡、最低優先）只看真的忙不忙
                            if ok: break
                            st['wait'] = '等電腦閒下來：' + why; time.sleep(15)
                        if st.get('gen') is not gen: return
                        st['wait'] = ''
                        if not ok and st.get('now') and not st.get('now_job'): st['cur'] = None; continue      # TK_V0.8.34.017 讓給你正在看的那場（這場之後再做）
                        if ok:
                            if self._exp_mode('hl_2s') == 'A':                  # TK_V0.8.18.010 每 2 秒一張（顯示卡）
                                st['cur']['step'] = '畫面（每 2 秒一張）' + ('・舊場次回頭補' if refine else '')
                                r2_ = self._hl_vis2(sid, stop=lambda: st.get('gen') is not gen or not self.cfg('hl.on') or self._cg2_level() >= 2 or self._hl_low_stop(st))   # C 槽亮到第 2 級就停（不再寫 C）
                                if r2_ is None:
                                    if st.get('now_job') and not st.get('now'):         # TK_V0.8.92 你要先做的這場被叫停：放回最前面（最多重排 3 次）
                                        nr_ = st.setdefault('now_retry', {}); nr_[sid] = nr_.get(sid, 0) + 1
                                        if nr_[sid] <= 3: st['now'] = sid; st['now_t'] = time.time()
                                    st['cur'] = None; continue
                                vis2, ext2 = r2_; vis = [x[:4] for x in vis2] if vis2 else None
                                if refine and not vis2:
                                    if not ext2:                                        # 沒有 FFmpeg／檔案正在搬／對不上錄影時間：1 天後再試；試 2 次還不行就當「做不了」（不卡上傳）
                                        ft_ = st.setdefault('fine_try', {}); ft_[sid] = ft_.get(sid, 0) + 1
                                        if ft_[sid] < 2: st.setdefault('vwait', {})[sid] = time.time() + 23 * 3600; st['cur'] = None; continue
                                    vis = old.get('_vis') or []                         # 真的解不出來：保留原本的結果，不再重試這場
                                elif vis is None: vis = self._hl_vis(sid, stop=lambda: st.get('gen') is not gen or not self.cfg('hl.on'))
                            else:
                                st['cur']['step'] = '畫面（只看關鍵格）'
                                vis = self._hl_vis(sid, stop=lambda: st.get('gen') is not gen or not self.cfg('hl.on') or self._hl_low_stop(st))
                            if vis is None: st['cur'] = None; continue             # 被叫停（換新版本／關掉）：下次重做這場
                            st['vis'] = st.get('vis', 0) + 1
                        elif refine: st.setdefault('vwait', {})[sid] = time.time(); st['cur'] = None; continue
                        else: later = True; st.setdefault('vwait', {})[sid] = time.time()   # 電腦一直忙：先做留言／禮物／字幕，畫面 1 小時後再補
                    elif old.get('vis'):
                        vis = old.get('_vis'); vis2 = old.get('_vis2')
                    d = self._hl_analyze(sid, vis, vis2)
                    if vis2:                                                    # TK_V0.8.18.010
                        d['_vis2'] = vis2 if len(vis2) <= 12000 else vis2[::2]
                        try: self._exp_stat('hl_2s', 'A', jobs=1, sec=time.time() - t_job, dance=sum(1 for g in d.get('segs') or [] if 'vdance' in (g[3] if len(g) > 3 else [])))
                        except Exception: pass
                    elif refine:                                                # 舊場次補做每 2 秒沒成功：原本的結果照留（畫面資料沿用），不再重試這場
                        d['nofine'] = True
                        for k_ in ('vis', 'novis', 'vtry'):
                            if k_ in old: d[k_] = old[k_]
                    if vis: d['_vis'] = vis if len(vis) <= 12000 else vis[::2]
                    elif refine: pass
                    elif later: d['vis'] = False
                    elif want_vis:                                              # 解不出畫面（壞檔、正在搬、沒有 FFmpeg）：先只用留言／字幕，24 小時後再試畫面；試過 3 次才放棄
                        d['vis'] = False; d['vtry'] = int(old.get('vtry') or 0) + 1
                        if d['vtry'] >= 3: d['novis'] = True
                        else: st.setdefault('vwait', {})[sid] = time.time() + 23 * 3600
                    self._hl_save(sid, d); st['done'] = st.get('done', 0) + 1
                    if ext2:
                        e_ = ext2; ext2 = {}
                        try: self._hl_2s_finish(sid, e_, keep=(not refine and self._cg2_level() == 0) or self._hl_c_roomy(3.0) or (st.get('now_job') and self._cg2_level() == 0))   # 舊場次回頭補：C 很空才留每 2 秒的圖；你正在看的一定留
                        except Exception: pass
                        if st.get('now_job') and int(st.get('now') or 0) == int(sid): st['now'] = 0; st['now_done'] = int(sid)
                        try: st['nowq'] = [x for x in (st.get('nowq') or []) if int(x) != int(sid)]
                        except Exception: pass
                except Exception as ex:
                    st['skip'][sid] = time.time()
                    try: self._wd_log(f'精彩片段：#{sid:05d} 出錯 {type(ex).__name__}: {ex}')
                    except Exception: pass
                for v_ in (ext2 or {}).values():                                # TK_V0.8.18.010 出錯時每 2 秒的暫存也清掉（不留在 C）
                    try: shutil.rmtree(v_[0], ignore_errors=True)
                    except Exception: pass
                st['cur'] = None
                rest_ = max(2.0, min(120.0, 2.0 * (time.time() - t_job)))       # V0.7.42.016 做多久就休息兩倍（最多 2 分鐘）：Python 運算不會一直佔著，不拖慢監控
                try:                                                            # TK_V0.8.18.009 🧪 電腦閒著就不休息
                    if self.cfg('hl.low'): rest_ = max(rest_, 10.0)            # TK_V0.8.32 大量重做時每場之間至少休息 10 秒
                    if self._exp_mode('hl_fast_idle') == 'A' and self._pc_idle_now() and self._hl_low_ok()[0]:
                        rest_ = 10.0 if self.cfg('hl.low') else 2.0; self._exp_stat('hl_fast_idle', 'A', jobs=1, saved=max(0.0, 2.0 * (time.time() - t_job) - 2.0))
                    else: self._exp_stat('hl_fast_idle', 'B', jobs=1)
                    with _EXP_LOCK: st_ = self._exp_cfg()['stats'].setdefault('hl_fast_idle', {}); st_['left'] = {'n': int(st.get('left') or 0), 't': round(time.time())}
                except Exception: pass
                time.sleep(rest_)
        finally:
            if st.get('gen') is gen: st['running'] = False

    def _hl_unpause_once(self):
        """V0.8.16 硬碟穩定了：精選解開（只做一次；之後你自己在設定關掉也會尊重）."""
        if self.__dict__.get('_hl_unp_done'): return
        self._hl_unp_done = True
        p = Path(PACKAGE_ROOT) / '_DB_SSD' / 'hl_unpaused_0816.json'
        if p.exists(): return
        try:
            if self.cfg('hl.pause'): self._cfg_set_one('hl.pause', False)
            p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps({'t': time.time()}), encoding='utf-8')
            self._wd_log('V0.8.16：精選解開（精彩片段分析、精彩預告、每日精選影片恢復；電腦忙時照樣自動讓路）')
        except Exception: self._ui_error('精選解開')

    def _hl_warm(self):
        """V0.8.18 精選頁打開要快：背景先把最近 3 天每場的精彩片段（小檔）讀進記憶體、影片清單準備好（30 分鐘一次，很輕）."""
        if time.time() - float(self.__dict__.get('_hl_warm_t', 0)) < 1800 or self.__dict__.get('_hl_warm_busy'): return
        self._hl_warm_t = time.time(); self._hl_warm_busy = True
        def work():
            try:
                try: self._vb_index()
                except Exception: pass
                try: self._hl_2s_gc()
                except Exception: pass
                d0 = datetime.fromtimestamp(time.time() - 4 * 86400).strftime('%Y-%m-%d')
                for (sid,) in self._web_db('SELECT id FROM sessions WHERE started_at >= ? AND ended_at IS NOT NULL', (d0,)):
                    try: self._hl_light(int(sid))
                    except Exception: pass
                    time.sleep(0.005)
            finally: self._hl_warm_busy = False
        threading.Thread(target=work, name='TikLiveHLWarm', daemon=True).start()

    def _hl_tick(self):
        self._hl_unpause_once(); self._feat_off_once(); self._lv_merge_once()
        try: self._vg_sheet_auto()                                              # TK_V0.8.93 連續分級的大圖先在背景拼好
        except Exception: pass
        if self.cfg('hl.pause'): return                                          # V0.8.16 精選只看「精選暫停」，不再跟著「今天新增功能的自動背景工作」關
        self._hl_warm()
        if not self.cfg('hl.on'): return
        st = self._hl_state()
        with st['lock']:
            if st.get('running') and st.get('gen') is not None and st.get('owner') is self:
                bt = float(st.get('beat') or time.time())                       # TK_V0.8.92 看門狗：那條很久沒動（卡住）→ 換一條新的（舊的看到 gen 換了就自己停）
                if time.time() - bt < (7200 if st.get('cur') else 1800): return
                try: self._wd_log(f'精選背景卡住 {int((time.time() - bt) / 60)} 分鐘（{st.get("stage") or ""}）：重新開始')
                except Exception: pass
            gen = object(); st['gen'] = gen; st['running'] = True; st['owner'] = self; st['beat'] = time.time()       # 熱更新：舊版本的那條看到 gen 換了就自己停
        threading.Thread(target=self._hl_boss, args=(gen,), name='TikLiveHL', daemon=True).start()

    def _hl_pref(self):
        """讀 hl_pref.json（給顯示用：讀不到就當沒有設定；V0.7.42.020 Windows 暫時打不開時重試幾次）."""
        p = Path(PACKAGE_ROOT) / '_DB_SSD' / 'hl_pref.json'
        for k_ in range(3):
            try: return json.loads(p.read_text(encoding='utf-8'))
            except FileNotFoundError: break
            except PermissionError: time.sleep(0.05)
            except Exception: break
        return {'u': {}, 'tag': {}}

    def _hl_pref_edit(self, fn, keep_cache):
        """V0.7.42.020 改 hl_pref.json 的唯一入口：鎖放在 QApplication（熱更新新舊版本共用同一把）；
        檔案存在但讀不到／壞掉 → 這次不寫（不會把你隱藏的、看過的、喜好全部洗掉）；os.replace 被擋時重試."""
        st = self._hl_state(); lk = st.setdefault('pref_lk', threading.Lock())
        p = Path(PACKAGE_ROOT) / '_DB_SSD' / 'hl_pref.json'
        with lk:
            P = None
            for k_ in range(3):
                try: P = json.loads(p.read_text(encoding='utf-8')); break
                except FileNotFoundError: P = {'u': {}, 'tag': {}}; break
                except PermissionError: time.sleep(0.05)
                except Exception: return False
            if not isinstance(P, dict): return False
            fn(P)
            p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp')
            tp.write_text(json.dumps(P, ensure_ascii=False), encoding='utf-8')
            for k_ in range(3):
                try:
                    os.replace(tp, p)
                    if not keep_cache:                                          # V0.7.42.035 看過／喜好計數不用清（不然看一段就要重算我的最愛）
                        self.__dict__['_hlp_gen'] = self.__dict__.get('_hlp_gen', 0) + 1
                        self.__dict__.pop('_hls_pool', None); self.__dict__.pop('_hls_c', None)   # V0.7.42.039 隱藏／收藏改了，搜尋也重算
                        self.__dict__.pop('_hlw_c', None); self.__dict__.pop('_hlr_c', None); self.__dict__.pop('_hld_c', None); self.__dict__.pop('_hlu_c', None); self.__dict__.pop('_hlf_c', None)
                    return True   # V0.7.42.025 寫好才清本週最佳的快取
                except PermissionError: time.sleep(0.05)
            try: tp.unlink()
            except Exception: pass
            return False

    def _hl_fb(self, u, tags, kind):
        """V0.7.42.011 你看完（done）或跳掉（skip）的片段：記這位主播、這些類型的次數，之後排序用. 純計數，不用 AI."""
        if kind not in ('done', 'skip'): return {'ok': False}
        ok_t = set(self._hl_kw()) | set(self._hl_meta()); tags = [t for t in (tags or []) if t in ok_t]   # V0.7.42.016 只收認得的主播／類型（檔案不會被亂寫變大）
        if u and u not in set(self._roster_ids()): u = ''
        if not u and not tags: return {'ok': False}
        i = 0 if kind == 'done' else 1
        def f(P):
            P.setdefault('u', {}); P.setdefault('tag', {})
            if u: x = P['u'].setdefault(str(u), [0, 0]); x[i] += 1
            for t in tags or []:
                x = P['tag'].setdefault(str(t), [0, 0]); x[i] += 1
        return {'ok': self._hl_pref_edit(f, keep_cache=True)}

    def _hl_seen(self, sid, a):
        """V0.7.42.019 看過的精彩片段（開始播就算）：hl_pref.json 的 seen {"場次:秒": 時間}；只留 30 天、最多 5000 筆.
        V0.7.42.020 只收真的有這一段的（分析結果裡有這個開始秒數）；同一段 10 秒內重複的不再寫檔."""
        try: sid = int(sid); a = int(round(float(a)))
        except Exception: return {'ok': False}
        if sid <= 0 or not (0 <= a < 3 * 86400): return {'ok': False}
        d = self._hl_light(sid)
        if not d or not any(int(round(float(x[0]))) == a for x in d.get('segs') or [] if x): return {'ok': False}
        key = f'{sid}:{a}'; st = self._hl_state(); rc = st.setdefault('seen_rc', {}); now = time.time()
        if now - rc.get(key, 0) < 10: return {'ok': True}
        rc[key] = now
        if len(rc) > 200: st['seen_rc'] = {k: v for k, v in rc.items() if now - v < 10}
        def f(P):
            S_ = P.get('seen') if isinstance(P.get('seen'), dict) else {}
            S_ = {k: v for k, v in S_.items() if isinstance(v, (int, float)) and now - v < 30 * 86400}
            S_[key] = int(now)
            if len(S_) > 5000: S_ = dict(sorted(S_.items(), key=lambda kv: kv[1])[-5000:])
            P['seen'] = S_
        return {'ok': self._hl_pref_edit(f, keep_cache=True)}

    def _hl_block(self, kind, key, on):
        """V0.7.42.017 「不要看這位主播／這一類」：存在 hl_pref.json 的 block_u／block_t；精選和每日精選影片都不放."""
        if kind not in ('u', 't') or not key: return {'ok': False, 'message': '參數不對'}
        if on and kind == 't' and key not in (set(self._hl_kw()) | set(self._hl_meta())): return {'ok': False, 'message': '沒有這一類'}
        if on and kind == 'u' and key not in set(self._roster_ids()): return {'ok': False, 'message': '名單裡沒有這位'}   # 恢復顯示不檢查（主播可能已移出名單）
        def f(P):
            L = P.setdefault('block_' + kind, [])
            if on and key not in L: L.append(key)
            if not on and key in L: L.remove(key)
        if not self._hl_pref_edit(f): return {'ok': False, 'message': '設定檔暫時打不開，等一下再試'}
        return {'ok': True, 'message': ('已隱藏' if on else '已恢復顯示')}

    def _hl_dance(self, order):
        """V0.8.31 🕺 精選（只看跳舞、新規則重做好的場次）：照場次排，同一場好幾段＝#02341-01／02／03. 沒有日期限制. 60 秒快取.
        order：new＝場次新的先、old＝舊的先、u＝照主播. 也回傳重做進度（每 2 秒判斷做好幾場／有 MP4 的有幾場）."""
        c0 = self.__dict__.get('_hld_c')
        if c0 and time.time() - c0['t'] < 60 and c0['o'] == order: return c0['d']
        IX = self._hl_idx(); vi = self._vb_index(); nm = getattr(self, 'streamer_names', {}) or {}; PF = self._hl_pref()
        BU = set(PF.get('block_u') or []); SEEN = PF.get('seen') if isinstance(PF.get('seen'), dict) else {}
        ADJ = PF.get('adj') if isinstance(PF.get('adj'), dict) else {}; FAV = PF.get('fav') if isinstance(PF.get('fav'), dict) else {}
        done = sorted((sid for sid, x in IX.items() if x[0] >= 4), reverse=True)
        try: NOTES = self._snote_all() or {}                                    # V0.8.31 標成 -2 等級的場次：精選不顯示
        except Exception: NOTES = {}
        try: YTL = self._yt_linkmap() or {}
        except Exception: YTL = {}
        meta = {}
        for i0 in range(0, len(done), 500):
            ch = done[i0:i0 + 500]
            for sid, u, lse, st0 in self._web_db(f"SELECT id, username, live_start_epoch, started_at FROM sessions WHERE id IN ({','.join(str(int(x)) for x in ch)})"):
                try: t0 = float(lse) if lse else datetime.fromisoformat(str(st0)).timestamp()
                except Exception: t0 = 0
                meta[int(sid)] = (str(u), t0)
        out = []
        for k_, sid in enumerate(done):
            if k_ % 200 == 199: time.sleep(0.002)
            m_ = meta.get(sid)
            if not m_ or m_[0] in BU: continue
            d = self._hl_light(sid)
            if not d: continue
            u, t0 = m_; has = bool(vi.get(int(sid)))
            try:
                lv_ = (NOTES.get(str(sid)) or NOTES.get(sid) or {}).get('lv')
                if lv_ is not None and int(lv_) <= -2: continue                  # -2 等級：不要了
            except Exception: pass
            if not has and not YTL.get(int(sid)): continue                     # MP4 被你刪了、也沒有 YouTube：精選跟著消失
            segs = [g for g in d.get('segs') or [] if len(g) > 3 and 'vdance' in (g[3] or [])]
            for no, (a, b, sc, tg) in enumerate(sorted(segs, key=lambda g: g[0]), 1):
                k0 = f'{int(sid)}:{int(round(a))}'; a0 = a; dj = ADJ.get(k0) if isinstance(ADJ.get(k0), list) and len(ADJ.get(k0)) == 2 else [0, 0]
                try: a = max(0, a + int(dj[0])); b = max(a + 5, b + int(dj[1]))
                except Exception: dj = [0, 0]
                out.append({'sid': int(sid), 'no': no, 'code': f'#{int(sid):05d}-{no:02d}', 'u': u, 'name': nm.get(u, u), 'a': a, 'b': b, 'a0': a0, 'adj': dj, 'kb': a0, 'adjb': dj, 'ks': [a0],
                            'fav': k0 in FAV, 's': sc, 'w': 1.0, 'sw': sc, 'tags': ['vdance'], 'at': t0 + a, 'mp4': has, 'yt': self._yt_at(sid, a) if not has else '', 'seen': k0 in SEEN})
        if order == 'old': out.sort(key=lambda x: (x['sid'], x['no']))
        elif order == 'u': out.sort(key=lambda x: (x['name'], -x['sid'], x['no']))
        else: out.sort(key=lambda x: (-x['sid'], x['no']))
        dm = sum(1 for sid in done if vi.get(sid))
        st = self._hl_state()
        U = {}
        for x in out:
            z = U.setdefault(x['u'], {'u': x['u'], 'name': x['name'], 'n': 0, 'dance': 0, 'best': 0.0}); z['n'] += 1; z['dance'] += 1; z['best'] = max(z['best'], x['sw'])
        d_ = {'ok': True, 'day': 'dance', 'dance': True, 'order': order, 'segs': out, 'n': len(out), 'sess': len({x['sid'] for x in out}),
              'prog': {'done': len(done), 'done_mp4': dm, 'mp4': len(vi), 'left': int(st.get('left') or 0)},
              'lab': {'vdance': ['🕺', '跳舞']}, 'users': sorted(U.values(), key=lambda z: (-z['n'], z['name'])),
              'block_u': [{'u': x, 'name': nm.get(x, x)} for x in sorted(BU)], 'block_t': [], 'sum': None}
        self.__dict__['_hld_c'] = {'t': time.time(), 'o': order, 'd': d_}
        return d_

    def _hl_range(self, spec):
        """TK_V0.8.18.010 📅 日期區間（最多 31 天）：每天已經算好的精彩片段全部合起來（只讀結果，不重新分析）；
        另外附「主播清單」（有幾段、幾段 🕺），網頁／電腦版用來選主播、照主播分類. 3 分鐘快取（隱藏／看過改了會清掉）."""
        try:
            a_, b_ = (str(spec or '').split('..') + [''])[:2]
            d0 = datetime.strptime(a_.strip(), '%Y-%m-%d'); d1 = datetime.strptime((b_ or a_).strip(), '%Y-%m-%d')
        except Exception: return {'ok': False, 'message': '日期區間格式不對（例如 2026-10-01..2026-10-07）'}
        if d1 < d0: d0, d1 = d1, d0
        if (d1 - d0).days > 30: d0 = d1 - timedelta(days=30)
        key = d0.strftime('%Y-%m-%d') + '..' + d1.strftime('%Y-%m-%d'); C = self.__dict__.setdefault('_hlr_c', {})
        x0 = C.get(key)
        if x0 and time.time() - x0['t'] < 180: return x0['d']
        allx = []; sess = pend = 0; lab = {}; bu = bt = None; pl = None; S = Counter(); H = 0.0; L = 0
        d = d1
        while d >= d0:
            D = self._hl_day(d.strftime('%Y-%m-%d'), full=True)
            sess += int(D.get('sess') or 0); pend += int(D.get('pend') or 0); lab.update(D.get('lab') or {})
            if bu is None: bu, bt, pl = D.get('block_u') or [], D.get('block_t') or [], D.get('pref_like')
            sm = D.get('sum') or {}; H += float(sm.get('hours') or 0); L += int(sm.get('lives') or 0)
            allx += D.get('segs') or []; d -= timedelta(days=1); time.sleep(0.01)
        allx.sort(key=lambda x: -float(x.get('sw') or x.get('s') or 0))
        U = {}
        for x in allx:
            z = U.setdefault(x['u'], {'u': x['u'], 'name': x.get('name') or x['u'], 'n': 0, 'dance': 0, 'best': 0.0})
            z['n'] += 1; z['best'] = max(z['best'], float(x.get('sw') or 0))
            if 'vdance' in (x.get('tags') or []): z['dance'] += 1
            S.update(x.get('tags') or [])
        users = sorted(U.values(), key=lambda z: (-z['dance'], -z['n'], -z['best']))
        segs = allx[:1500]
        out = {'ok': True, 'day': 'r:' + key, 'rng': True, 'from': d0.strftime('%Y-%m-%d'), 'to': d1.strftime('%Y-%m-%d'), 'days': (d1 - d0).days + 1,
               'segs': segs, 'n': len(allx), 'sess': sess, 'pend': pend, 'lab': lab, 'users': users,
               'sum': {'lives': L, 'streamers': len(U), 'hours': round(H, 1), 'hl': len(allx), 'dance': int(S.get('vdance', 0)), 'top': [z['name'] for z in users[:3]], 'tags': [k for k, _v in S.most_common(3)]},
               'block_u': bu or [], 'block_t': bt or [], 'pref_like': pl}
        if len(C) > 12: C.clear()
        C[key] = {'t': time.time(), 'd': out}; return out

    def _hl_day(self, day, full):
        """某一天（開播日期）全部場次的精彩片段，分數高的先；也回傳那天還沒分析的場次數."""
        if day == 'week': return self._hlw_week()                               # V0.7.42.023 本週最佳
        if str(day).startswith('user:'): return self._hlu_user(str(day)[5:])   # V0.7.42.031 某位主播最近 14 天
        if day == 'fav': return self._hlf_list()                                # V0.7.42.032 ⭐ 我的最愛
        if str(day).startswith('q:'): return self._hls_search(str(day)[2:])    # V0.7.42.039 🔎 搜尋
        if str(day).startswith('r:'): return self._hl_range(str(day)[2:])      # TK_V0.8.18.010 📅 日期區間
        if str(day).startswith('dance'): return self._hl_dance(str(day)[6:] or 'new')   # V0.8.31 🕺 只看跳舞、照場次
        try: d0 = datetime.strptime(str(day or ''), '%Y-%m-%d')
        except Exception: d0 = datetime.fromtimestamp(time.time() - 6 * 3600).replace(hour=0, minute=0, second=0, microsecond=0)
        d1 = d0.timestamp(); d2 = d1 + 86400; nm = getattr(self, 'streamer_names', {}) or {}; out = []; pend = 0; ns = 0
        rows = self._web_db("SELECT id, username, live_start_epoch, started_at, ended_at FROM sessions WHERE started_at >= ? AND started_at < ? ORDER BY id", (datetime.fromtimestamp(d1 - 86400).strftime('%Y-%m-%d'), datetime.fromtimestamp(d2 + 86400).strftime('%Y-%m-%d')))
        KW = self._hl_kw(); M = self._hl_meta(); seen = set(); vi = self._vb_index(); PF = self._hl_pref()
        try: PF = dict(PF); PF['_favc'] = self._hlt_favc(PF)                     # V0.7.42.037 收藏也算進排序
        except Exception: PF['_favc'] = {}
        BU = set(PF.get('block_u') or []); BT = set(PF.get('block_t') or []); SEEN = PF.get('seen') if isinstance(PF.get('seen'), dict) else {}   # V0.7.42.019 看過的
        ADJ = PF.get('adj') if isinstance(PF.get('adj'), dict) else {}            # V0.7.42.027 前後微調
        FAV = PF.get('fav') if isinstance(PF.get('fav'), dict) else {}            # V0.7.42.032 ⭐
        LV = {}; pk_s = 0.0; vis_s = 0.0                                         # V0.7.42.013 這天的摘要
        for sid, u, lse, st0, en0 in rows:
            try: t0 = float(lse) if lse else datetime.fromisoformat(str(st0)).timestamp()
            except Exception: continue
            if not d1 <= t0 < d2 or not en0: continue
            key = (str(u), int(t0 // 120))
            try:
                a_ = datetime.fromisoformat(str(st0)).timestamp(); b_ = datetime.fromisoformat(str(en0)).timestamp()
                z = LV.setdefault(key, [t0, a_, b_, 0.0]); z[1] = min(z[1], a_); z[2] = max(z[2], b_); z[3] += max(0.0, b_ - a_)
            except Exception: pass
            ns += 1; d = self._hl_light(sid)
            if d is None: pend += 1; continue
            if d.get('vis'): vis_s += float(d.get('dur') or 0); pk_s += sum(b - a for a, b in (d.get('pk') or []))
            has = bool(vi.get(int(sid)))
            if str(u) in BU: continue                                           # V0.7.42.017 不要看這位主播
            for a, b, s, tg in d.get('segs') or []:
                tg = [t for t in tg if (t in KW or t in M) and t not in BT]     # 舊結果裡已經拿掉的類型（例如禮物）、你說不要看的類型都不算
                if not tg: continue
                w_ = self._hl_w(PF, str(u), tg); k0 = f'{int(sid)}:{int(round(a))}'; a0 = a; dj = ADJ.get(k0) if isinstance(ADJ.get(k0), list) and len(ADJ.get(k0)) == 2 else [0, 0]
                try: a = max(0, a + int(dj[0])); b = max(a + 5, b + int(dj[1]))
                except Exception: dj = [0, 0]
                out.append({'sid': int(sid), 'u': str(u), 'name': nm.get(u, u), 'a': a, 'b': b, 'a0': a0, 'adj': dj, 'kb': a0, 'adjb': dj, 'ks': [a0], 'fav': k0 in FAV, 's': s, 'w': w_, 'sw': round(s * w_, 2), 'tags': tg, 'at': t0 + a, 'mp4': has, 'yt': self._yt_at(sid, a) if not has else '', 'seen': k0 in SEEN})
        try: gap = float(self.cfg('hl.merge_gap') or 0)                       # V0.7.42.028 同一場靠很近的合併（第一段的 a0 當 key：看過／微調照舊）
        except Exception: gap = 45.0
        if gap > 0 and len(out) > 1:
            out.sort(key=lambda x: (x['sid'], x['a'])); mg = []
            for x in out:
                p_ = mg[-1] if mg else None
                if p_ and p_['sid'] == x['sid'] and x['a'] - p_['b'] <= gap and max(p_['b'], x['b']) - p_['a'] <= 600:   # 合併後最長 10 分鐘（V0.7.42.030 合之前就檢查）
                    if x['b'] >= p_['b']: p_['kb'] = x['kb']; p_['adjb'] = x['adjb']          # V0.7.42.030 結尾微調記在最後那段（不然合併後看不到效果）
                    p_['b'] = max(p_['b'], x['b']); p_['s'] = max(p_['s'], x['s']); p_['sw'] = max(p_['sw'], x['sw']); p_['w'] = max(p_['w'], x['w'])
                    p_['seen'] = bool(p_.get('seen') or x.get('seen'))                # V0.7.42.030 看過其中一段就算看過
                    p_['ks'] = p_.get('ks', []) + x.get('ks', []); p_['fav'] = bool(p_.get('fav') or x.get('fav'))   # V0.7.42.032
                    p_['tags'] = p_['tags'] + [t for t in x['tags'] if t not in p_['tags']]; p_['n_m'] = p_.get('n_m', 1) + 1
                    if not p_.get('yt') and x.get('yt'): p_['yt'] = x['yt']
                else: mg.append(x)
            out = mg
        out.sort(key=lambda x: -x['sw'])
        lab = {k: [v[0], v[1]] for k, v in KW.items()}; lab.update({k: [v[0], v[1]] for k, v in M.items()})
        covs = [min(1.0, z[3] / max(1.0, z[2] - z[0])) for z in LV.values() if z[2] - z[0] > 300]
        top = Counter(); tc = Counter()
        for x in out: top[x['name']] += x['sw']; tc.update(x['tags'])
        sm = {'lives': len(LV), 'streamers': len({k[0] for k in LV}), 'hours': round(sum(max(0, z[2] - z[0]) for z in LV.values()) / 3600, 1),
              'cov': round(sum(covs) / len(covs) * 100) if covs else None, 'good': round(sum(1 for c_ in covs if c_ >= 0.9) / len(covs) * 100) if covs else None,
              'hl': len(out), 'pk': round(pk_s / vis_s * 100) if vis_s > 600 else None, 'top': [k for k, _v in top.most_common(3)], 'tags': [k for k, _v in tc.most_common(3)]}
        return {'ok': True, 'day': d0.strftime('%Y-%m-%d'), 'segs': out if full else out[:120], 'n': len(out), 'sess': ns, 'pend': pend, 'lab': lab, 'sum': sm,
                'block_u': [{'u': x, 'name': nm.get(x, x)} for x in sorted(BU)], 'block_t': sorted(BT), 'pref_like': self._hlt_like(PF, PF.get('_favc') or {}, lab)}

    def _hl_info(self):
        st = self._hl_state(); c = st.get('cur')
        return {'on': bool(self.cfg('hl.on')), 'running': bool(st.get('running')), 'cur': dict(c) if c else None, 'done': st.get('done', 0), 'vis': st.get('vis', 0), 'left': st.get('left', 0), 'wait': st.get('wait', ''),
                'low': bool(self.cfg('hl.low')), 'lim': [int(self.cfg('hl.max_cpu') or 55), int(self.cfg('hl.max_gpu') or 50), int(self.cfg('hl.max_disk') or 50)],
                'lowcut': int(st.get('low_cut') or 0), 'lowyield': bool(c and st.get('_low_t'))}
