"""V1.5.36 主程式瘦身：轉字幕。
從 app.py 的 MainWindow 原封不動搬出來，第一次用到才載入（app.py 的 _lz）；全域變數用的是 app.py 的。
改這裡的函式內容可以直接改；要加參數，app.py 那一行也要一起改（預設值寫在 app.py）。
"""
from __future__ import annotations


class MainWindow:
    def _sttx_con(self):
        con = sqlite3.connect(str(self._sttx_path()), timeout=3); con.execute('PRAGMA busy_timeout=3000'); con.execute('PRAGMA journal_mode=WAL')
        con.execute('CREATE TABLE IF NOT EXISTS seg(sid INTEGER, s REAL, tx TEXT)'); con.execute('CREATE INDEX IF NOT EXISTS seg_sid ON seg(sid)')
        con.execute('CREATE TABLE IF NOT EXISTS done(sid INTEGER PRIMARY KEY, mt REAL, n INTEGER)'); return con

    def _sttx_tick(self):
        """每分鐘看一次：不忙、沒在做 → 背景抄最多 40 場新的／改過的字幕進搜尋庫（一場一場，每場之間睡一下）."""
        st = self.__dict__.setdefault('_sttx_st', {}); now = time.time()
        if st.get('running') or now - float(st.get('try') or 0) < 300: return
        try:
            if self._busy_guard()[0]: return
        except Exception: pass
        try: cap = 200 if self._db_in_night() else 40                         # TK_V1.0.47 睡覺時段一次多做一點
        except Exception: cap = 40
        st['try'] = now; st['running'] = True
        def run():
            con = None; n_ = 0
            try:
                con = self._sttx_con(); D_ = {r[0]: r[1] for r in con.execute('SELECT sid, mt FROM done')}; have = set()
                for f in os.scandir(_stt_subs_dir()):
                    nm = f.name
                    if not (nm.endswith('.json') and nm[:-5].isdigit()): continue
                    sid = int(nm[:-5]); have.add(sid)
                    try: mt = f.stat().st_mtime
                    except Exception: continue
                    if abs(float(D_.get(sid, -1)) - mt) < 1: continue
                    try: segs = json.loads(Path(f.path).read_text(encoding='utf-8')).get('segs') or []
                    except Exception: continue
                    rows = []
                    for x in segs:
                        try:
                            tx = str(x[2] or '').strip()
                            if tx: rows.append((sid, round(float(x[0]), 1), tx))
                        except Exception: pass
                    with con:
                        con.execute('DELETE FROM seg WHERE sid=?', (sid,)); con.executemany('INSERT INTO seg VALUES (?,?,?)', rows)
                        con.execute('INSERT OR REPLACE INTO done VALUES (?,?,?)', (sid, mt, len(rows)))
                    n_ += 1; time.sleep(0.2)
                    if n_ >= cap: break
                    try:
                        if self._busy_guard()[0]: break
                    except Exception: pass
                else:
                    gone = [x for x in D_ if x not in have]                      # 字幕被刪掉的場次也從搜尋庫拿掉
                    if gone:
                        with con:
                            for x in gone: con.execute('DELETE FROM seg WHERE sid=?', (x,)); con.execute('DELETE FROM done WHERE sid=?', (x,))
                st['n'] = n_; st['t'] = time.time()
            except Exception as ex: st['err'] = str(ex)[:200]
            finally:
                if con is not None:
                    try: con.close()
                    except Exception: pass
                st['running'] = False
        threading.Thread(target=run, daemon=True, name='TikLiveSttIndex').start()

    def _sttx_find(self, q, lim):
        """找字幕裡說過這句話的地方：每場最多 3 句、最新的場次先. 回傳 {'hits':[{sid,lab,u,n,at,s,tx}], 'idx':已收幾場}."""
        q = str(q or '').strip()[:40]
        if len(q) < 2: return {'hits': [], 'idx': 0}
        C_ = self.__dict__.setdefault('_sttx_qc', {}); c_ = C_.get(q)                 # TK_V1.0.53 同一句 60 秒內直接用上次的
        if c_ and time.time() - c_[0] < 60: return c_[1]
        lk_ = self.__dict__.setdefault('_sttx_lk', threading.Lock())
        if not lk_.acquire(blocking=False): return {'hits': [], 'idx': 0, 'busy': True}   # 一次只查一個（打字很快時不會疊好幾個在掃）
        try: r_ = self._sttx_find_run(q, lim)
        finally: lk_.release()
        if len(C_) > 30: C_.clear()
        C_[q] = (time.time(), r_); return r_

    def _sttx_find_run(self, q, lim):
        con = None; out = []; idx = 0
        try:
            con = self._sttx_con(); idx = con.execute('SELECT COUNT(*) FROM done').fetchone()[0]
            like = '%' + q.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_') + '%'
            per = {}
            for sid, s_, tx in con.execute("SELECT sid, s, tx FROM seg WHERE tx LIKE ? ESCAPE '\\' ORDER BY sid DESC, s LIMIT 600", (like,)):
                if per.get(sid, 0) >= 3: continue
                per[sid] = per.get(sid, 0) + 1; out.append([sid, s_, tx])
                if len(out) >= lim: break
        except Exception: pass
        finally:
            if con is not None:
                try: con.close()
                except Exception: pass
        info = {}
        sids = sorted({x[0] for x in out})
        if sids:
            for r in self._web_db(f"SELECT id, username, live_start_epoch, started_at FROM sessions WHERE id IN ({','.join('?' * len(sids))})", tuple(sids)):
                try: t0 = float(r[2]) if r[2] else datetime.fromisoformat(str(r[3])).timestamp()
                except Exception: t0 = 0
                info[int(r[0])] = (str(r[1]), t0)
        hits = []
        for sid, s_, tx in out:
            u, t0 = info.get(sid, ('', 0))
            hits.append({'sid': sid, 'lab': self._sid_label(sid), 'u': u, 'n': self.streamer_names.get(u, u), 'at': round(t0 + s_) if t0 else 0, 's': s_,
                         'day': datetime.fromtimestamp(t0 + s_).strftime('%m/%d %H:%M') if t0 else '', 'tx': tx[:120]})
        hits.sort(key=lambda x: -(x['at'] or 0))                                # 新的在前（手機場次編號大，不能照編號排）
        try: tot = len(_stt_sub_sids())
        except Exception: tot = 0
        return {'hits': hits, 'idx': idx, 'tot': tot}

    def _stt_cfg(self):
        m = str(self.cfg('stt.model'))
        return {'model': m if m in _STT_MODELS else 'large-v3-turbo-q5_0', 'threads': max(1, round((int(self.cfg('stt.threads')) or max(2, (os.cpu_count() or 4) // 2)) * min(100.0, float(self.cfg('perf.bg_pct') or 100)) / 100.0)),   # V0.7.42.048 緊急降速
                'trad': bool(self.cfg('stt.trad')), 'gpu': bool(self.cfg('stt.gpu'))}

    def _stt_gpu_name(self):
        """V0.6.79 NVIDIA 顯示卡的名稱（電腦效能偵測到的），沒有就 ''."""
        try:
            for g in (getattr(getattr(self, 'sysmon', None), 'data', {}) or {}).get('gpus') or []:
                if int(g.get('vendor') or 0) == 0x10DE or 'nvidia' in str(g.get('name', '')).lower(): return str(g.get('name') or 'NVIDIA')
        except Exception: pass
        return ''

    def _stt_info(self, since):
        st = _stt_state(); c = self._stt_cfg(); exe = _stt_exe(); L = self._stt_lanes()
        lanes = [dict(self._stt_pub(L[k]), how=self._stt_lane_text(L[k])) for k in ('fg', 'bg', 'hlp', 'hlp2', 'hlp3') if L.get(k)]
        if st.get('running') and st.get('cur'): lanes.append(dict(st['cur'], lane='old', how='舊版本留下來的工作'))
        for c_ in (st.get('lanes') or {}).values():                            # V0.7.22 熱更新前的舊執行緒正在做的那場
            if c_: lanes.append(dict(self._stt_pub(c_), how='⚡ 更新前開始的：改成全速做完'))
        cur = lanes[0] if lanes else None
        models = {m: {'name': n, 'mb': mb, 'have': _stt_model_path(m).exists()} for m, (n, mb) in _STT_MODELS.items()}
        logs = [[n, t, m] for n, t, m in list(st['log']) if n > int(since or 0)]
        return {'ok': True, 'installed': bool(exe) and models[c['model']]['have'], 'exe': bool(exe), 'models': models, 'cfg': c,
                'install': dict(st['install']), 'queue': self._stt_queued(), 'cur': dict(cur) if cur else None, 'lanes': lanes, 'plan': self._stt_plan(), 'hold_bg': bool(st.get('hold_bg')),
                'log': logs[-300:], 'logn': st['logn'], 'hist': list(st['hist'])[-20:], 'cpu': os.cpu_count() or 0, 'dir': str(_stt_dir()),
                'gpu': self._stt_gpu_name(), 'cuda': bool(_stt_exe_cuda()), 'cuda_bad': st.get('cuda_bad', ''), 'use_gpu': bool(_stt_exe_cuda()) and c['gpu'] and not st.get('cuda_bad'),
                'auto': bool(self.cfg('stt.auto')), 'auto_cpu': bool(self.cfg('stt.auto_cpu')), 'speed': dict(self._stt_speed())}

    def _stt_lane_text(self, c):
        """V0.6.97 一句話說明這一場現在怎麼轉（三個介面共用）。"""
        if not c: return ''
        if c.get('lane') == 'fg': return '⚡ 手動：全速'
        if str(c.get('lane') or '').startswith('hlp'): return '🤝 交給幫手電腦全速轉（這台同時轉另一場）'
        if c.get('boost'): return '⚡ 手動按過：改成全速'
        if c.get('paused'): return '⏸ 先暫停，讓手動的那場先轉（轉完自動繼續）'
        T = self._stt_plan()['target_h'] * 3600; left = max(0, int(c.get('t0', time.time()) + T - time.time()))
        d_ = max(0.02, float(c.get('duty') or 1))
        return f"🌙 背景：用 {d_ * 100:.0f}%（每秒做 {d_ * 1000:.0f} 毫秒，{fmt_elapsed(left)} 內轉完）"

    def _stt_install_cuda(self):
        """V0.6.79 背景下載 NVIDIA 顯示卡加速版（tools\\whisper\\bin_cuda），裝好後語音轉字幕自動改用顯示卡。"""
        st = _stt_state(); I = st['install']
        if I.get('state') == 'running': return {'ok': False, 'message': '正在安裝中，等它做完'}
        if not self._stt_gpu_name(): return {'ok': False, 'message': '這台電腦沒有偵測到 NVIDIA 顯示卡'}
        I.update(state='running', pct=0, msg='準備下載顯示卡加速版…', bytes=0, total=0); st['cancel_install'] = False
        def work():
            try:
                import zipfile
                try:
                    if shutil.disk_usage(str(Path(PACKAGE_ROOT))).free < 4 * 1024 ** 3: raise RuntimeError('C 槽剩不到 4 GB')
                except RuntimeError: raise
                except Exception: pass
                zp = _stt_dir() / 'dl' / 'whisper-cuda.zip'; ok = False
                for url in _STT_CUDA_URLS:
                    _stt_log(f'下載顯示卡加速版：{url}')
                    if _stt_download(url, zp, I, '顯示卡加速版'): ok = True; break
                if not ok: raise RuntimeError('顯示卡加速版下載失敗（詳細原因看下面的即時紀錄）')
                I['msg'] = '解壓縮…'; bd = _stt_dir() / 'bin_cuda'; shutil.rmtree(bd, ignore_errors=True)
                with zipfile.ZipFile(zp) as z:
                    for nm in z.namelist():
                        if '..' in Path(nm).parts or nm.startswith(('/', '\\')): continue
                        z.extract(nm, bd)
                try: zp.unlink()
                except Exception: pass
                if not _stt_exe_cuda(): raise RuntimeError('壓縮檔裡找不到 whisper-cli.exe／ggml-cuda.dll')
                st['cuda_bad'] = ''; I.update(state='done', pct=100, msg='顯示卡加速版安裝完成'); _stt_log(f'✔ 顯示卡加速版就緒：{_stt_exe_cuda()}（之後轉字幕用 {self._stt_gpu_name()}）')
                try: self._wd_log('語音轉字幕：顯示卡加速版安裝完成')
                except Exception: pass
            except Exception as ex:
                I.update(state='error', msg=f'顯示卡加速版安裝失敗：{ex}'); _stt_log(f'✖ 顯示卡加速版安裝失敗：{ex}')
        threading.Thread(target=work, name='TikLiveSttCuda', daemon=True).start()
        return {'ok': True, 'message': '開始下載顯示卡加速版（約 670 MB）'}

    def _stt_install(self, model):
        """Background: whisper-cli (GitHub, about 5～30 MB) + one model (HuggingFace, about 0.5～0.9 GB) into tools\\whisper."""
        st = _stt_state(); I = st['install']
        if I.get('state') == 'running': return {'ok': False, 'message': '正在安裝中'}
        model = model if model in _STT_MODELS else self._stt_cfg()['model']
        I.update(state='running', pct=0, msg='準備下載…', bytes=0, total=0); st['cancel_install'] = False
        def work():
            try:
                if not _stt_exe():
                    import zipfile
                    zp = _stt_dir() / 'dl' / 'whisper-bin.zip'; ok = False
                    for url in _STT_BIN_URLS:
                        _stt_log(f'下載語音辨識程式：{url}')
                        if _stt_download(url, zp, I, '辨識程式'): ok = True; break
                    if not ok: raise RuntimeError('辨識程式下載失敗（GitHub 上找不到 Windows 版，或這台電腦連不到 github.com；詳細原因看下面的即時紀錄）')
                    I['msg'] = '解壓縮…'; bd = _stt_dir() / 'bin'
                    with zipfile.ZipFile(zp) as z:
                        for nm in z.namelist():
                            if '..' in Path(nm).parts or nm.startswith(('/', '\\')): continue
                            z.extract(nm, bd)
                    if not _stt_exe(): raise RuntimeError('壓縮檔裡找不到 whisper-cli.exe')
                    _stt_log(f'✔ 辨識程式就緒：{_stt_exe()}')
                mp = _stt_model_path(model)
                if not mp.exists():
                    url = _STT_MODEL_URL.format(m=model); _stt_log(f'下載模型 {model}（約 {_STT_MODELS[model][1]} MB）：{url}')
                    if not _stt_download(url, mp, I, f'模型 {model}'): raise RuntimeError('模型下載失敗（請確認這台電腦可以連 huggingface.co）')
                    _stt_log(f'✔ 模型就緒：{mp.name}（{mp.stat().st_size / 1e6:,.0f} MB）')
                I.update(state='done', pct=100, msg='安裝完成'); _stt_log(f'✔ 安裝完成（{model}）')
                try: self._wd_log(f'語音轉字幕：元件安裝完成（{model}）')
                except Exception: pass
                if st.get('queue') or st.get('mq2') or st.get('bq2'):
                    try: self._ui_call.emit(self._stt_kick)
                    except Exception: pass
            except Exception as ex:
                I.update(state='error', msg=f'安裝失敗：{ex}'); _stt_log(f'✖ 安裝失敗：{ex}')
        threading.Thread(target=work, name='TikLiveSttInstall', daemon=True).start()
        return {'ok': True, 'message': '開始下載安裝'}

    def _stt_sessions(self, q, n):
        """Worker thread. Sessions to pick from (newest first; q = 主播名字／@帳號／場次 ID → all of theirs) + whether audio / subtitles exist."""
        con = None; rows = []
        try:
            con = sqlite3.connect(str(DB_PATH), timeout=3); con.execute('PRAGMA busy_timeout=3000')
            q = str(q or '').strip()
            if q.lstrip('#').isdigit(): rs = con.execute('SELECT id,username,started_at,ended_at,live_start_epoch FROM sessions WHERE id=?', (int(q.lstrip('#')),)).fetchall()
            else:
                su = self._sessions_search_users(con, q) if q else []
                if q and not su: rs = []
                elif su: rs = con.execute(f'SELECT id,username,started_at,ended_at,live_start_epoch FROM sessions WHERE username IN ({",".join("?" * len(su))}) ORDER BY id DESC', tuple(su)).fetchall()
                else: rs = con.execute('SELECT id,username,started_at,ended_at,live_start_epoch FROM sessions ORDER BY id DESC LIMIT ?', (int(n),)).fetchall()
        finally:
            if con is not None:
                try: con.close()
                except Exception: pass
        active = self._web_active_sids(); st = _stt_state(); qd = {int(x['sid']) for x in self._stt_queued()}; busy = self._stt_busy()
        for sid, u, s0, e1, lse in rs:
            try: t0 = float(lse) if lse else datetime.fromisoformat(str(s0)).timestamp()
            except Exception: t0 = 0
            try: t1 = datetime.fromisoformat(str(e1)).timestamp() if e1 else None
            except Exception: t1 = None
            sub = _stt_sub_path(sid)
            rows.append({'sid': int(sid), 'u': u, 'name': self.streamer_names.get(u, u), 't': t0, 'dur': int((t1 or time.time()) - t0) if t0 else 0,
                         'live': int(sid) in active, 'sub': sub.exists(), 'state': 'cur' if int(sid) in busy else 'queue' if int(sid) in qd else ''})
        return {'rows': rows}

    def _stt_sources(self, sid):
        """[(path, [(start_live_sec, offset_in_file)], kind)] — the recording (M4A) when there is one, otherwise the MP4 parts."""
        live, files, segs = self._web_replay_files(int(sid))
        kinds = [f['kind'] for f in files]
        want = 'audio' if 'audio' in kinds else 'video'
        out = []
        for i, f in enumerate(files):
            if f['kind'] != want: continue
            ss = sorted([(float(s['start']), float(s.get('off') or 0)) for s in segs if s['f'] == i], key=lambda x: x[1])
            if ss: out.append((Path(f['path']), ss, f['kind']))
        if not out and 'flv' in kinds: raise RuntimeError('這場只有還沒轉成 MP4 的 FLV，等轉好再試')
        if not out: raise RuntimeError('這場沒有錄音也沒有影片')
        return out

    def _stt_auto_tick(self, loop):
        """V0.6.94 _SnapLoop thread, every 5 min: sessions that ended 5 min～2 days ago, have a recording and no subtitles yet → STT queue
        (V0.6.97: up to stt.bg_max waiting in the low-power background lane; candidates that don't fit are counted so the lane speeds up). Only with the graphics-card build unless 「沒有顯示卡加速也自動轉」. Each session is tried once （_DB_SSD 的 stt_auto.json）."""
        if time.time() - getattr(loop, 'stt_auto_t', 0) < 300: return
        loop.stt_auto_t = time.time()
        try: self._stt_unstick()
        except Exception: pass
        hl_ = self._stt_hl()                                                    # V1.4.12 幫手醒著、有勾分擔轉字幕：排隊多放幾場給它拿（清倉模式也排，這台的線照樣擋著）
        try:                                                                    # V0.7.22 排隊有東西卻沒在跑（例如舊版本那場剛做完）：叫起來
            st0 = _stt_state(); self._stt_lanes()
            if (st0.get('mq2') or any(self._stt_mine(x) for x in list(st0.get('bq2') or []))) and not (st0.get('run2_bg') or st0.get('run2_fg')): self._stt_kick()
        except Exception: pass
        if self._stt_catchup_block() and not hl_: return                        # V0.7.42.049 清倉模式：不排新的、不叫醒背景轉字幕；V1.3.92 C／I 已經清空就不擋
        if not self.cfg('stt.auto'): return
        info = self._stt_info()
        if not info.get('installed'): return
        if not info.get('use_gpu') and not self.cfg('stt.auto_cpu'): return
        st = _stt_state(); self._stt_lanes(); room = self._stt_plan()['max'] + (8 if hl_ else 0) - len(st['bq2']) - len(st.get('queue') or [])
        tp = Path(PACKAGE_ROOT) / '_DB_SSD' / 'stt_auto.json'
        try: tried = json.loads(tp.read_text(encoding='utf-8')) if tp.exists() else {}
        except Exception: tried = {}
        have = _stt_sub_sids(); busy = self._busy_session_ids()
        try: conv = set(self._converting_sids())                               # 影片還在轉 MP4：有 M4A 就先用 M4A 轉（兩邊同時進行）
        except Exception: conv = set()
        q = {int(x['sid']) for x in self._stt_queued()} | self._stt_busy()
        now = time.time(); add = []; over = 0
        def _stt_again(v):
            """這一場可不可以（再）排. 沒試過＝可以；負的＝錄音沒了；試過的：一天後還沒有字幕就再試，最多三次（以前排隊在記憶體裡，重開就忘了、又不會再排）."""
            v = float(v or 0)
            if 0 <= v < 1798902000: return True                                 # V1.6.75 以前記的（有些根本沒轉成）：重新看一次
            return v > 0 and int(v) % 10 < 3 and now - v > 86400
        def _stt_tries(v): v = float(v or 0); return int(v) % 10 if v >= 1798902000 else 0
        back_n = 0; t1_ = time.time(); look_ = 0         # V1.3.93 使用者 12/10：不限天數，全部歷史（錄音還在的）都補                       # V1.3.93 使用者 12/10：清倉模式擋了很久，漏掉的舊場次（錄音還在）也補轉：60 天內、新的先
        try: nc_ = {str(x).lower() for x in (self._nc() or ())}                 # V1.3.93 你設定「不收集資料」（只錄影片）的主播：不用轉字幕
        except Exception: nc_ = set()
        for sid, en, un_ in self._web_db('SELECT id,ended_at,username FROM sessions WHERE ended_at IS NOT NULL AND id<9000000 ORDER BY id DESC LIMIT 30000'):      # 手機錄屏、舊影片有自己的流程會排
            sid = int(sid)
            if sid in have or sid in busy or sid in q or not _stt_again(tried.get(str(sid))) or str(un_ or '').lower() in nc_: continue
            try: te = datetime.fromisoformat(str(en)).timestamp()
            except Exception: continue
            if now - te < 300: continue
            if len(add) >= room: over += 1 if now - te <= 7 * 86400 else 0; back_n += 1; continue   # 排隊滿了：只數（補轉的舊場次不算，不會逼背景加快），不去看檔案
            look_ += 1
            if look_ > 40 or time.time() - t1_ > 8: break                       # V1.6.75 停了三個禮拜，一次要看很多場：一輪最多看 40 場、8 秒，下一輪接著
            try: src = self._stt_sources(sid)
            except Exception:                                                  # 錄音還沒整理好：下一輪再看；兩天以上還沒有＝錄音沒了，記下來不再看
                if now - te > 2 * 86400: tried[str(sid)] = -round(now); add_t = True
                continue
            if sid in conv and not any(k == 'audio' for _p, _s, k in src): continue
            if len(add) >= room: over += 1 if now - te <= 7 * 86400 else 0; back_n += 1; continue
            add.append(sid)
        st['bg_over'] = 0 if hl_ else over; st['back_n'] = back_n                              # V1.3.93 還有幾場等著補轉（沒字幕、還沒試過；錄音在不在輪到才看）
        if not add:
            if locals().get('add_t'):
                try: tp.parent.mkdir(parents=True, exist_ok=True); tmp = tp.with_suffix('.tmp'); tmp.write_text(json.dumps(tried), encoding='utf-8'); os.replace(tmp, tp)
                except Exception: pass
            return
        for sid in add: tried[str(sid)] = round(now / 10) * 10 + min(9, _stt_tries(tried.get(str(sid))) + 1)      # 個位數＝試過幾次
        if len(tried) > 40000: tried = dict(sorted(tried.items(), key=lambda kv: abs(kv[1]))[-30000:])
        try: tp.parent.mkdir(parents=True, exist_ok=True); tmp = tp.with_suffix('.tmp'); tmp.write_text(json.dumps(tried), encoding='utf-8'); os.replace(tmp, tp)
        except Exception: pass
        _stt_log(f'🤖 下播後自動轉字幕：加入 {len(add)} 場（{"、".join(f"#{x:05d}" for x in add)}）' + (f'；還有 {over} 場排不進來，背景會加快' if over else ''))
        self._ui_call.emit(lambda add=add: self._stt_add(add, manual=False))

    def _stt_lanes(self):
        st = _stt_state()
        if st.get('lanes2') is None:                                            # V0.7.22 換新一代的排隊：熱更新前的舊執行緒（舊程式碼）做完手上那場就停，之後由新版本接手
            ob = st.get('bq') or []; om = st.get('mq') or []
            st['bq2'] = list(ob); st['mq2'] = list(om)
            try: ob[:] = []; om[:] = []
            except Exception: pass
            st['lanes2'] = {'bg': None, 'fg': None}; oldc = [c for c in (st.get('lanes') or {}).values() if c]
            for c in oldc: c['boost'] = True                                    # 舊版本手上那場：直接全速做完（舊程式的低功耗太慢）
            if oldc: _stt_log('更新後：舊版本正在轉的那場改成全速做完，後面的排隊由新版本接手（新的低功耗規則）')
        for k in ('bq2', 'mq2'):
            if st.get(k) is None: st[k] = []
        return st['lanes2']

    def _stt_busy(self):
        """Sessions being converted right now (both lanes + a worker still running from before a hot update)."""
        st = _stt_state(); s = {int(c['sid']) for c in self._stt_lanes().values() if c} | {int(c['sid']) for c in (st.get('lanes') or {}).values() if c}
        if st.get('running') and st.get('cur'): s.add(int(st['cur']['sid']))
        return s

    def _stt_plan(self):
        """背景線的目標：每場最慢幾小時轉完；排隊快滿（超過 8 成）時自動縮短，避免越積越多。"""
        st = _stt_state(); self._stt_lanes()
        try: H = max(1.0, min(24.0, float(self.cfg('stt.bg_hours') or 6)))
        except Exception: H = 6.0
        try: M = max(3, min(100, int(self.cfg('stt.bg_max') or 30)))
        except Exception: M = 30
        n = len(st['bq2']) + len(st.get('queue') or []) + int(st.get('bg_over') or 0)
        pr = n / float(M); T = H if pr <= 0.8 else max(0.5, H * 0.8 / pr)
        try: MN = max(2, min(100, int(self.cfg('stt.bg_min') or 20)))
        except Exception: MN = 20
        return {'hours': H, 'max': M, 'min': MN, 'n': n, 'over': int(st.get('bg_over') or 0), 'target_h': round(T, 2), 'hurry': pr > 0.8}

    def _stt_speed(self):
        """Full-speed seconds of recognition per second of audio, learned from finished jobs (_DB_SSD/stt_speed.json)."""
        st = _stt_state()
        if st.get('speed') is None:
            sp = {'gpu': 0.06, 'cpu': 0.8, 'n_gpu': 0, 'n_cpu': 0}
            try: sp.update(json.loads((Path(PACKAGE_ROOT) / '_DB_SSD' / 'stt_speed.json').read_text(encoding='utf-8')))
            except Exception: pass
            st['speed'] = sp
        return st['speed']

    def _stt_learn(self, ctx):
        try:
            a = float(ctx.get('audio_s') or 0); r = float(ctx.get('run_s') or 0)
            if a < 600 or r <= 1: return
            sp = self._stt_speed(); k = 'gpu' if ctx.get('gpu') else 'cpu'; x = max(0.003, min(3.0, r / a)); n = int(sp.get('n_' + k) or 0)
            sp[k] = round(x if n == 0 else sp[k] * 0.6 + x * 0.4, 4); sp['n_' + k] = n + 1
            p = Path(PACKAGE_ROOT) / '_DB_SSD' / 'stt_speed.json'; t = p.with_suffix('.tmp'); t.write_text(json.dumps(sp), encoding='utf-8'); os.replace(t, p)
        except Exception: pass

    def _stt_duty(self, ctx):
        """背景線現在該用幾成：剩下要做的（全速秒數）÷ 離期限還有多久，多抓 25% 保險；最少 2%（每秒做 20 毫秒）。"""
        if ctx.get('boost'): return 1.0
        try:                                                                    # TK_V0.8.18.004 🧪 顯示卡閒著就全速（實驗工作區可以關）
            if ctx.get('gpu') and self._exp_mode('stt_gpu_idle') == 'A':
                now_ = time.time(); hold = float(self.__dict__.get('_sgi_hold', 0) or 0)
                gpu_busy = self._gpu_conv_now() or self._busy_guard()[0]
                if not gpu_busy and (now_ < hold or self._gpu_idle_now()):      # TK_V0.8.18.005 一旦判斷閒著就全速 10 分鐘（不然自己用了顯示卡又會被當成忙）
                    if now_ >= hold: self._sgi_hold = now_ + 600
                    if now_ - float(self.__dict__.get('_sgi_t', 0)) >= 60: self._sgi_t = now_; self._exp_stat('stt_gpu_idle', 'A', min=1)
                    return 1.0
        except Exception: pass
        now = time.time(); T = self._stt_plan()['target_h'] * 3600
        left = ctx['t0'] + T - now - 600                                         # 留 10 分鐘給取聲音、整理字幕
        wp = max(0.0, min(1.0, float(ctx.get('wp') or 0))); run = float(ctx.get('run_s') or 0); est = float(ctx.get('est') or 0)
        if wp >= 0.03 and run > 0:                                                # 已經做了一些：用真的速度慢慢取代預估
            w = min(1.0, wp / 0.15); total = (run / wp) * w + max(est, run) * (1 - w)
        else: total = max(est, run + 1)
        rem = max(0.0, total - run)
        if left <= 60: return 1.0
        try: fl = max(0.02, min(1.0, float(self._stt_plan().get('min') or 20) / 100.0))   # V0.7.18 最少用幾成（預設 20%）
        except Exception: fl = 0.2
        return max(fl, min(1.0, rem / left * 1.25))

    def _stt_can_share(self):
        """手動那場能不能跟背景那場同時跑：兩邊都用顯示卡、顯示卡記憶體還有 3 GB 以上才同時；不然就讓背景先暫停。"""
        if not self._stt_info().get('use_gpu'): return False, '現在用 CPU 轉，同時跑會拖慢電腦'
        try:
            exe = shutil.which('nvidia-smi') or (str(Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32' / 'nvidia-smi.exe') if os.name == 'nt' else '')
            if not exe or not Path(exe).exists(): return False, '讀不到顯示卡記憶體'
            r = subprocess.run([exe, '--query-gpu=memory.free', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=6, stdin=subprocess.DEVNULL, **_no_window_kwargs())
            free = max(int(float(x.strip())) for x in (r.stdout or '').splitlines() if x.strip())
        except Exception: return False, '讀不到顯示卡記憶體'
        return (free >= 3000), f'顯示卡記憶體還有 {free / 1024:.1f} GB'

    def _stt_add(self, sids, manual):
        """manual=True：在歷史紀錄／語音轉字幕頁按的 → 全速、插隊。manual=False：下播後自動 → 背景最低功耗。"""
        st = _stt_state(); L = self._stt_lanes(); active = self._web_active_sids(); n = 0; boost = 0
        busy = self._stt_busy(); inm = {int(x['sid']) for x in st['mq2']}
        for sid in sids:
            sid = int(sid)
            if sid in active: _stt_log(f'#{sid:05d} 還在直播中，下播後再轉'); continue
            bc = L.get('bg')
            if manual and bc and int(bc['sid']) == sid:                          # 背景正在慢慢轉這一場 → 直接改全速
                if not bc.get('boost'): bc['boost'] = True; boost += 1; _stt_log(f'⚡ #{sid:05d} 改成全速（你手動按了轉字幕）')
                continue
            if sid in busy or sid in inm: continue
            if manual:
                st['bq2'][:] = [x for x in st['bq2'] if int(x['sid']) != sid]
                if st.get('queue'): st['queue'][:] = [x for x in st['queue'] if int(x['sid']) != sid]
            elif any(int(x['sid']) == sid for x in list(st['bq2']) + list(st.get('queue') or [])): continue
            u = (self._web_db('SELECT username FROM sessions WHERE id=?', (sid,)) or [['']])[0][0]
            job_ = {'sid': sid, 'u': u, 'name': self.streamer_names.get(u, u), 't': time.time()}
            if not manual and str(u or '').casefold() in self._s_users():          # TK_V0.9.38 S 級：背景排隊插到最前面（正在轉的不動）
                job_['s'] = True; k_ = sum(1 for x in st['bq2'] if x.get('s')); st['bq2'].insert(k_, job_)
            else: (st['mq2'] if manual else st['bq2']).append(job_)
            (inm if manual else busy).add(sid); n += 1
        if n: _stt_log((f'⚡ 手動轉字幕 {n} 場：全速、排在背景前面' if manual else f'🌙 背景排隊加入 {n} 場（背景共 {len(st.get("bq2") or [])} 場，用最低功耗慢慢轉）'))
        self._stt_kick()
        msg = (f'已加入 {n} 場（全速）' if manual else f'已加入 {n} 場') + (f'，{boost} 場正在背景轉的改成全速' if boost else '')
        return {'ok': True, 'n': n + boost, 'message': msg + ('' if self._stt_info()['installed'] else '；還沒安裝語音辨識元件，按「下載安裝」')}

    def _stt_cancel(self, sid):
        st = _stt_state(); L = self._stt_lanes(); sid = int(sid or 0)
        hit = [c for c in L.values() if c and (not sid or int(c['sid']) == sid)]
        old = st.get('running') and st.get('cur') and (not sid or int(st['cur']['sid']) == sid)
        if sid and not hit and not old:
            for k in ('mq2', 'bq2', 'queue'):
                if st.get(k): st[k][:] = [x for x in st[k] if int(x['sid']) != sid]
            _stt_log(f'#{sid:05d} 從排隊移除'); return {'ok': True}
        if not sid:
            for k in ('mq2', 'bq2', 'queue'):
                if st.get(k): st[k][:] = []
        for c in hit:
            c['cancel'] = True; p = c.get('proc')
            if p is not None:
                try: p.kill()
                except Exception: pass
        if old:
            st['cancel'] = True; p = st.get('proc')
            if p is not None:
                try: p.kill()
                except Exception: pass
        _stt_log('⏹ 取消' + ('目前在轉的' if not sid else f' #{sid:05d}') + ('，並清空排隊' if not sid else ''))
        return {'ok': True}

    def _stt_hl(self):
        """V1.6.75 有沒有幫手醒著、肯轉字幕（有的話 1060 自己不搶，只做幫手做不了的）."""
        for h in (lambda: self, lambda: _side_module('hlp2').P(self)):
            try:
                h = h(); P = h.__dict__.get('_hlp_pc')
                if h._hlp_cfg().get('stt') and P and P[1] and P[1].get('stt') and time.time() - P[0] < 300 and not _side_module('sched').off(h, 'stt'): return True
            except Exception: pass
        return False

    def _stt_mine(self, j):
        """背景線（1060 自己）現在可不可以做這一場. 幫手醒著：只做交給幫手兩次都不行的；幫手不在：S 級照做，其他的等轉檔清空（清倉模式）."""
        if int(j.get('rf') or 0) >= 2:
            try: return self._cg2_level() < 1 and not self._busy_guard(ignore_c=True)[0]
            except Exception: return True
        if self._stt_hl(): return False
        return bool(j.get('s')) or not self._stt_catchup_block()

    def _stt_catchup_block(self):
        """V1.3.92 使用者 12/10「轉字幕一直在等」：清倉模式（rec.catchup，預設開）會把背景轉字幕整個停掉，但 C／I 早就清空了還一直停著.
        改成：清倉模式開著、而且真的還有東西在等轉檔／搬到 E，才擋背景轉字幕."""
        if not self.cfg('rec.catchup'): return False
        try:
            v = (self.__dict__.get('_qsum') or {}).get('v') or {}
            if int(v.get('n') or 0) > 0 or float(v.get('gb') or 0) >= 1.0: return True
            return False
        except Exception: return True

    def _stt_kick(self):
        st = _stt_state(); self._stt_lanes()
        with st['lock']:
            if st.get('queue') and not st.get('running'):                       # 舊版本留下來的排隊 → 背景線
                st['bq2'].extend(st['queue']); st['queue'][:] = []
            if not (st['mq2'] or st['bq2']): return
            if not self._stt_info()['installed']: return
            if any((st.get('lanes') or {}).values()): return                     # V0.7.22 舊版本手上那場還沒做完：等它（每 5 分鐘會再來看）
            go = []
            for lane, q in (('fg', st['mq2']), ('bg', st['bq2'])):
                if not q or st.get('run2_' + lane): continue
                if lane == 'bg' and st.get('running'): continue                   # 熱更新前的舊工作還在轉：做完再開始
                st['run2_' + lane] = True; go.append(lane)
        for lane in go: threading.Thread(target=self._stt_worker, args=(lane,), name='TikLiveStt_' + lane, daemon=True).start()

    def _stt_session_secs(self, sid):
        try:
            s0, e1, lse = self._web_db('SELECT started_at,ended_at,live_start_epoch FROM sessions WHERE id=?', (int(sid),))[0]
            t0 = float(lse) if lse else datetime.fromisoformat(str(s0)).timestamp(); t1 = datetime.fromisoformat(str(e1)).timestamp()
            return max(60.0, t1 - t0)
        except Exception: return 3 * 3600.0

    def _stt_worker(self, lane):
        st = _stt_state(); L = self._stt_lanes(); q = st['mq2'] if lane == 'fg' else st['bq2']
        try:
            blk = False
            while q:
                if lane != 'fg':                                                # V1.6.75 從可以做的裡面拿（以前只看第一個：一場做不了，後面全部跟著停）
                    k_ = next((x for x in list(q) if self._stt_mine(x)), None)
                    if k_ is None: blk = True; break
                    with st['lock']:
                        if k_ not in q: continue                                # 剛剛被幫手拿走
                        q.remove(k_); q.insert(0, k_)     # V0.7.42.049 清倉模式：背景轉字幕先暫停（排隊保留；你自己按的照轉）；TK_V0.9.38 S 級照轉
                job = q.pop(0); sid = int(job['sid'])
                if sid in self._stt_busy(): continue
                if lane == 'bg' and not job.get('s'):                            # V1.3.93 排隊時還沒設「不收集資料」、後來才設的：背景就跳過（你自己按的照轉）
                    try:
                        if str(job.get('u') or '').lower() in {str(x).lower() for x in (self._nc() or ())}: continue
                    except Exception: pass
                ctx = {'sid': sid, 'u': job.get('u', ''), 'name': job.get('name', ''), 'lane': lane, 'manual': lane == 'fg', 'stage': '準備', 'pct': 0.0, 't0': time.time(),
                       'eta': None, 'file': '', 'nfile': 0, 'ifile': 0, 'cancel': False, 'proc': None, 'duty': 1.0, 'paused': False, 'boost': False, 'run_s': 0.0, 'wp': 0.0, 'audio_s': 0.0}
                if lane == 'bg':
                    sp = self._stt_speed(); g = bool(self._stt_info().get('use_gpu'))
                    ctx['est'] = self._stt_session_secs(sid) * float(sp['gpu' if g else 'cpu']); ctx['duty'] = self._stt_duty(ctx)
                L[lane] = ctx
                if lane == 'bg' and L.get('fg') and not st.get('hold_bg'):
                    ok, why = self._stt_can_share(); st['hold_bg'] = not ok
                    if not ok: _stt_log(f'背景 #{sid:05d} 先暫停：手動的那場還在全速轉（{why}）')
                if lane == 'fg':
                    bc = L.get('bg')
                    if bc and not bc.get('boost'):
                        ok, why = self._stt_can_share(); st['hold_bg'] = not ok
                        _stt_log(f'⚡ #{sid:05d} 全速轉；背景那場 #{int(bc["sid"]):05d} ' + ('繼續慢慢轉（' if ok else '先暫停（') + why + '）')
                try:
                    n = self._stt_job(sid, ctx)
                    self._stt_learn(ctx)
                    st['hist'].append({'sid': sid, 'name': job.get('name', ''), 'ok': True, 'n': n, 'secs': int(time.time() - ctx['t0']), 't': time.time(), 'lane': lane, 'boost': ctx.get('boost')})
                    try: self._wd_log(f'語音轉字幕：#{sid:05d} 完成，{n} 句，花 {int(time.time() - ctx["t0"]) // 60} 分鐘（' + ('手動全速' if lane == 'fg' or ctx.get('boost') else '背景低功耗') + '）')
                    except Exception: pass                                      # (the window may have been replaced by a hot update)
                except Exception as ex:
                    msg = '已取消' if ctx.get('cancel') else (str(ex) if isinstance(ex, RuntimeError) else f'{type(ex).__name__}: {ex}')
                    _stt_log(f'✖ #{sid:05d} 沒有完成：{msg}')
                    if not ctx.get('cancel'): _side_module('sched').prob(self, 'stt', sid, msg, job.get('name', ''))
                    st['hist'].append({'sid': sid, 'name': job.get('name', ''), 'ok': False, 'msg': msg, 't': time.time(), 'lane': lane})
                finally:
                    L[lane] = None
                    if lane == 'fg' and not st['mq2']:
                        if st.get('hold_bg') and L.get('bg'): _stt_log('▶ 手動的轉完了，背景那場繼續')
                        st['hold_bg'] = False
                    for old in (Path(PACKAGE_ROOT) / '_DB_SSD' / 'stt_tmp').glob(f'{sid}_*'):      # 取消／失敗也不留暫存的 WAV
                        try: old.unlink()
                        except Exception: pass
        finally:
            st['run2_' + lane] = False
            if lane == 'fg': st['hold_bg'] = False
            if (st['mq2'] or (st['bq2'] and not blk)):                          # added in the last instant: start again；V1.3.92 被清倉模式擋下來的不要馬上再叫（以前會一直開新執行緒、空轉）
                try: self._ui_call.emit(self._stt_kick)
                except Exception: pass

    def _stt_throttle(self, p, ctx, whisper):
        """V0.6.97 背景線的「做 / 停」：每 1 秒一輪，只做 duty 那一段（例如 3% ＝ 每秒做 30 毫秒），其他時間整個程式暫停，
        顯示卡幾乎是閒著的。手動那場要插隊時整個暫停，轉完自動繼續。手動線不經過這裡（全速）。"""
        st = _stt_state()
        if os.name == 'nt':
            import ctypes
            nt = ctypes.windll.ntdll; h = int(p._handle)
            sus = lambda: nt.NtSuspendProcess(ctypes.c_void_p(h)); res = lambda: nt.NtResumeProcess(ctypes.c_void_p(h))
        else:
            import signal
            sus = lambda: os.kill(p.pid, signal.SIGSTOP); res = lambda: os.kill(p.pid, signal.SIGCONT)
        def loop():
            down = False; nxt = 0.0
            try:
                while p.poll() is None and not ctx.get('cancel'):
                    if st.get('hold_bg') and not ctx.get('boost'):                # 手動那場在插隊
                        if not down: sus(); down = True
                        ctx['paused'] = True; time.sleep(0.25); continue
                    ctx['paused'] = False
                    if time.time() >= nxt:
                        try: ctx['duty'] = self._stt_duty(ctx)
                        except Exception: pass
                        nxt = time.time() + 5
                    d = float(ctx.get('duty') or 1.0) if whisper else 1.0
                    run = 1.0 if d >= 0.999 else max(0.02, d)
                    if down: res(); down = False
                    t = time.time(); time.sleep(run)
                    if whisper: ctx['run_s'] = float(ctx.get('run_s') or 0) + (time.time() - t)
                    if run >= 1.0 or p.poll() is not None: continue
                    sus(); down = True; time.sleep(1.0 - run)
            except Exception: pass
            finally:
                ctx['paused'] = False
                try: res()
                except Exception: pass
        threading.Thread(target=loop, name='TikLiveSttDuty', daemon=True).start()

    def _stt_wav_bad(self, wav, sid, n):
        """V1.6.38 聲音比這一場直播還長很多＝檔案的聲音壞了（12/28：Y00013 播 7.5 小時，聲音解出來 20.7 小時）→ 說原因，不要硬轉. 沒問題＝''."""
        try:
            a = (Path(wav).stat().st_size - 44) / 32000.0; s0, e1 = self._web_db('SELECT started_at,ended_at FROM sessions WHERE id=?', (int(sid),))[0]; d = datetime.fromisoformat(str(e1)).timestamp() - datetime.fromisoformat(str(s0)).timestamp()
        except Exception: return ''
        return f'聲音 {a / 3600:.1f} 小時，比這一場（{d / 3600:.1f} 小時）長太多，檔案的聲音有問題' if n == 1 and d > 60 and a > 1.25 * d + 1200 else ''

    def _stt_cut_wav(self, wav, base, hour, most):
        """V1.6.37 很長的聲音切成一小時一塊（切在前後 20 秒裡最安靜的地方，不會切到一句話中間）→ [(檔, 從第幾秒開始, 幾秒)]；75 分鐘以內的不切.
        為什麼：辨識程式會先把整段聽過一遍（找哪裡有人講話），20 小時的要十幾分鐘都不回報；3060 以為卡住就取消，重來五次都一樣，最後丟回 1060 慢慢磨."""
        import wave, array
        with wave.open(str(wav), 'rb') as w:
            sr, N = w.getframerate(), w.getnframes(); T = N / float(sr)
            if w.getnchannels() != 1 or w.getsampwidth() != 2 or T <= most: return [(Path(wav), 0.0, T)]
            C = [0]; F = int(sr * 0.25)
            while N - C[-1] > most * sr:
                c = C[-1] + int(hour * sr); a = c - 20 * sr; w.setpos(a); b = array.array('h', w.readframes(40 * sr))
                if sys.byteorder == 'big': b.byteswap()
                E = [sum(map(abs, b[q:q + F:8])) for q in range(0, len(b) - F, F)]; C.append(a + min(range(len(E)), key=E.__getitem__) * F + F // 2 if E else c)
            C.append(N); O = []
            for j in range(len(C) - 1):
                p = Path(f'{base}_{j}.wav'); w.setpos(C[j]); left = C[j + 1] - C[j]
                with wave.open(str(p), 'wb') as o:
                    o.setnchannels(1); o.setsampwidth(2); o.setframerate(sr)
                    while left > 0: d = w.readframes(min(left, sr * 60)); n = len(d) // 2; o.writeframes(d); left -= n or left
                O.append((p, C[j] / float(sr), (C[j + 1] - C[j]) / float(sr)))
            return O

    def _stt_unstick(self):
        """V1.6.37 更新以前就卡在那裡的那一場（很長、半小時還停在一開始）：停掉放回排隊，用新的做法（切塊）重來. 一場只做一次."""
        st = _stt_state(); c = self._stt_lanes().get('bg'); done = st.setdefault('unstk', set())
        if not c or c.get('pt') or c.get('cancel') or c.get('paused') or float(c.get('pct') or 0) > 8.5 or time.time() - float(c.get('t0') or 0) < 1800 or float(c.get('audio_s') or 0) < 4500 or int(c['sid']) in done: return
        done.add(int(c['sid'])); st['bq2'].append({'sid': int(c['sid']), 'u': c.get('u', ''), 'name': c.get('name', ''), 't': time.time()}); c['cancel'] = True
        self._wd_log(f"語音轉字幕：#{int(c['sid']):05d} 聲音 {float(c['audio_s']) / 3600:.1f} 小時，停在一開始 {(time.time() - c['t0']) / 60:.0f} 分鐘 → 改成切成一小時一塊重做")
        try: c['proc'] and c['proc'].kill()
        except Exception: pass

    def _stt_run(self, cmd, on_line, low, ctx):
        """Run a helper with the lowest CPU priority, read its output line by line (stdout+stderr merged)."""
        ctx = ctx if ctx is not None else {'lane': 'fg', 'cancel': False}
        kw = _no_window_kwargs(idle=True) if os.name == 'nt' else {}
        GP_ = _side_module('gpus'); ev_, gc_ = GP_.cuda(self) if 'whisper' in Path(str(cmd[0])).name.lower() else ({}, None)      # V1.6.43 一台兩張卡：轉字幕用哪張
        ctx['gc'] = gc_['nm'] if gc_ else ''
        if ev_: kw = dict(kw, env=dict(os.environ, **ev_))
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0, **kw)
        if gc_:                                                                 # 做到一半這張卡要讓出來（實驗室、調成 0%）→ 關掉，換另一張從這一塊重做
            def mv_():
                while p.poll() is None:
                    time.sleep(3)
                    if GP_.move(self, gc_) == 'go' and not ctx.get('cancel') and p.poll() is None: ctx['mv'] = 1; p.kill(); return
            threading.Thread(target=mv_, name='TikLiveSttCard', daemon=True).start()
        ctx['proc'] = p; t0 = time.time(); whisper = 'whisper' in Path(str(cmd[0])).name.lower()
        if whisper: _rl_burst(15, '語音轉字幕')                                   # TK_V1.0.84
        if low: _io_low_proc(p)
        if ctx.get('lane') == 'bg':
            try: self._stt_throttle(p, ctx, whisper)
            except Exception: pass
        buf = b''
        while True:
            ch = p.stdout.read(4096)
            if not ch: break
            buf += ch
            parts = re.split(rb'[\r\n]', buf); buf = parts.pop()
            for ln in parts:
                if ln.strip(): on_line(ln.decode('utf-8', 'replace'))
            if ctx.get('cancel'):
                try: p.kill()
                except Exception: pass
        if buf.strip(): on_line(buf.decode('utf-8', 'replace'))
        rc = p.wait(); ctx['proc'] = None
        if whisper and ctx.get('lane') != 'bg': ctx['run_s'] = float(ctx.get('run_s') or 0) + (time.time() - t0)
        if ctx.get('cancel'): raise RuntimeError('已取消')
        if ctx.pop('mv', 0) and not ctx.get('cancel') and int(ctx.get('mvn') or 0) < 6:       # V1.6.43 這張卡讓出來了 → 換另一張重做（1060、幫手兩條路都走這裡）
            ctx['mvn'] = int(ctx.get('mvn') or 0) + 1; return self._stt_run(cmd, on_line, low, ctx)
        return rc

    def _stt_job(self, sid, ctx):
        st = _stt_state(); cur = ctx if ctx is not None else st['cur']; c = self._stt_cfg()
        exe = _stt_exe(); model = _stt_model_path(c['model']); ff = self._experiment_ffmpeg()
        if not exe or not model.exists(): raise RuntimeError('語音辨識元件還沒安裝完成')
        if not ff: raise RuntimeError('找不到 FFmpeg')
        src = self._stt_sources(sid); cur['nfile'] = len(src)
        tmp = Path(PACKAGE_ROOT) / '_DB_SSD' / 'stt_tmp'; tmp.mkdir(parents=True, exist_ok=True)
        for old in tmp.glob(f'{sid}_*'):
            try: old.unlink()
            except Exception: pass
        all_segs = []
        _stt_log(f'▶ #{sid:05d} {cur.get("name", "")}：{len(src)} 個檔案，模型 {c["model"]}，' + ('用顯示卡' if (c.get('gpu') and _stt_exe_cuda() and not st.get('cuda_bad')) else f'{c["threads"]} 個執行緒') + '（最低優先順序，監控優先）')
        for i, (path, ss, kind) in enumerate(src):
            cur.update(ifile=i, file=path.name)
            base = tmp / f'{sid}_{i}'; wav = base.with_suffix('.wav'); dur = [0.0]
            def frac(p): cur['pct'] = round((i + p) / len(src) * 100, 1)
            # 1) 取出聲音：16 kHz 單聲道 WAV（放 C 槽，路徑全英數，辨識程式才讀得到）
            cur['stage'] = f'取出聲音 {i + 1}/{len(src)}'; _stt_log(f'取出聲音：{path}')
            def ffl(ln):
                m = re.search(r'Duration:\s*(\d+):(\d+):(\d+\.?\d*)', ln)
                if m and not dur[0]: dur[0] = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
                m = re.search(r'time=(\d+):(\d+):(\d+\.?\d*)', ln)
                if m and dur[0]: frac(min(1.0, (int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) / dur[0]) * 0.08)
            rc = self._stt_run([ff, '-nostdin', '-hide_banner', '-y', '-i', str(path), '-vn', '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', str(wav)], ffl, ctx=cur)
            if rc != 0 or not wav.exists(): raise RuntimeError(f'FFmpeg 取出聲音失敗（代碼 {rc}）')
            cur['audio_s'] = float(cur.get('audio_s') or 0) + float(dur[0] or 0)
            bad_ = self._stt_wav_bad(wav, sid, len(src))
            if bad_: raise RuntimeError(bad_)
            # 2) 語音辨識
            cur['stage'] = f'語音辨識 {i + 1}/{len(src)}'; t0 = time.time(); _stt_log(f'語音辨識開始（{dur[0] / 60:.0f} 分鐘的聲音）')
            def wl(ln):
                m = re.search(r'progress\s*=\s*(\d+)%', ln)
                if m:
                    p = int(m.group(1)) / 100.0; fr(0.08 + p * 0.92); p = sp_[0] + sp_[1] * p; cur['wp'] = (i + p) / len(src)
                    if p > 0.02: cur['eta'] = int((time.time() - t0) / p * (1 - p) + (len(src) - i - 1) * (time.time() - t0) / p)
                    return
                m = re.match(r'\s*\[(\d+:\d+:\d+\.\d+)\s*-->\s*(\d+:\d+:\d+\.\d+)\]\s*(.*)', ln)
                if m: _stt_log(f'[{m.group(1)[:8]}] ' + (_s2tw(m.group(3).strip()) if c['trad'] else m.group(3).strip())); return
                ln = ln.strip()
                if ln and not ln.startswith('ggml_') or any(x in ln for x in ('error', 'failed', 'ERROR')): _stt_log(ln)
            WAV_, BASE_ = wav, base; A_ = self._stt_cut_wav(wav, base); cur['pt'] = len(A_); sp_ = [0.0, 1.0]; PC = st.setdefault('pcache', {})      # V1.6.37 很長的（使用者 12/27 截圖：20.7 小時的一場卡了 2.6 小時）：切成一小時一塊，一塊一塊認
            if len(A_) > 1:
                _stt_log(f'聲音很長（{dur[0] / 3600:.1f} 小時）：切成 {len(A_)} 塊，一塊一塊認')
                try: WAV_.unlink()
                except Exception: pass
            def fr(q): frac(0.08 + 0.92 * (sp_[0] + sp_[1] * max(0.0, min(1.0, (q - 0.08) / 0.92))))      # 這一塊做到幾成 → 整個檔做到幾成
            for j_, (wav, t_, d_) in enumerate(A_):
                base = BASE_ if len(A_) == 1 else tmp / f'{sid}_{i}_{j_}'; sp_[:] = [t_ / max(1.0, sum(x[2] for x in A_)), d_ / max(1.0, sum(x[2] for x in A_))]; ck = (sid, i, j_, len(A_), round(t_))
                if len(A_) > 1: cur['stage'] = f'語音辨識 第 {j_ + 1}／{len(A_)} 塊'
                if ck in PC: all_segs += PC[ck]; fr(1.0); continue                # 上次做到一半的：做好的那幾塊不用重做
                remote_ok = False                                                   # V1.3.94 🤝 有設定幫手電腦：先交給它（全速、這台的顯示卡不用動）；不行再在這台轉
                if str(cur.get('lane') or '').startswith('hlp') or (not (self._stt_lanes().get('hlp') or self._stt_lanes().get('hlp2')) and len(_stt_state().get('bq2') or []) >= 6):   # V1.4.68 1060 自己的線：排隊不多就自己轉（3060 專心 AI）   # V1.4.03 幫手那條線在跑 → 這台的線自己轉（兩台同時做）
                    try: remote_ok = self._hlp_remote_stt(wav, base.with_suffix('.srt'), cur, fr)
                    except Exception as ex_: _stt_log(f'🤝 幫手電腦出錯：{ex_}')
                if cur.get('remote_only') and not remote_ok:
                    cur['remote_fail'] = True; raise RuntimeError('幫手電腦沒成功，這場放回排隊（這台照常轉）')
                rc = 0
                if not remote_ok:
                    gx = _stt_exe_cuda() if (c.get('gpu') and not st.get('cuda_bad')) else None
                    vad = _stt_vad_path()
                    if not vad.exists() and not st.get('vad_fail'):                    # V0.6.80 聲音偵測（約 1 MB）：只辨識有人講話的地方，少很多「一直重複同一句」
                        try:
                            if not _stt_download(_STT_VAD_URL, vad, {}, '聲音偵測模型'): st['vad_fail'] = time.time()
                            else: _stt_log('✔ 聲音偵測模型就緒（只辨識有人講話的地方）')
                        except Exception: st['vad_fail'] = time.time()
                    extra = ['-mc', '0', '-sns'] + (['--vad', '-vm', _stt_short(vad)] if vad.exists() else [])   # -mc 0：不拿前面的句子當提示（避免一直重複）
                    def wcmd(x, gpu, ex=True): return [str(x), '-m', _stt_short(model), '-f', _stt_short(wav), '-l', 'zh', '-t', str(4 if gpu else max(1, int(c['threads']))), '-osrt', '-of', _stt_short(base, dir_only=True), '-pp'] + (extra if ex else [])
                    def run_any(x, gpu):
                        r_ = self._stt_run(wcmd(x, gpu), wl, low=not gpu, ctx=cur)
                        if r_ != 0 or not base.with_suffix('.srt').exists():
                            _stt_log(f'這個辨識程式不支援新的防重複參數（代碼 {r_}），改用一般參數再試一次')
                            r_ = self._stt_run(wcmd(x, gpu, False), wl, low=not gpu, ctx=cur)
                        return r_
                    if gx is not None:
                        _stt_log(f'用顯示卡辨識（{self._stt_gpu_name() or "NVIDIA"}）'); cur['gpu'] = True
                        rc = run_any(gx, True)
                        lz = self._stt_lanes()
                        if (rc != 0 or not base.with_suffix('.srt').exists()) and cur.get('lane') == 'fg' and lz.get('bg') and not st.get('hold_bg') and not cur.get('cancel'):
                            st['hold_bg'] = True; _stt_log('顯示卡同時跑兩場失敗（可能記憶體不夠），背景那場先暫停，這場再試一次')     # V0.6.97
                            rc = run_any(gx, True)
                        if rc != 0 or not base.with_suffix('.srt').exists():
                            st['cuda_bad'] = f'顯示卡版失敗（代碼 {rc}），這次開程式期間先改用 CPU；常見原因是顯示卡驅動程式太舊，更新 NVIDIA 驅動後重開程式'
                            _stt_log('✖ ' + st['cuda_bad']); cur['gpu'] = False
                            try: self._wd_log('語音轉字幕：' + st['cuda_bad'])
                            except Exception: pass
                            rc = run_any(exe, False)
                    else:
                        cur['gpu'] = False; rc = run_any(exe, False)
                srt = base.with_suffix('.srt')
                if rc != 0 or not srt.exists(): raise RuntimeError(f'語音辨識失敗（代碼 {rc}）')
                got = []
                for a, b, tx in _stt_trim_silence(wav, _stt_dedupe(_stt_parse_srt(srt.read_text(encoding='utf-8', errors='replace')))):     # V0.6.88 結束時間對到真的停止說話
                    a += t_; b += t_; st0, off = ss[0]
                    for s_, o_ in ss:                                            # the part of the file this time belongs to
                        if o_ <= a + 0.01: st0, off = s_, o_
                    got.append([round(st0 + a - off, 2), round(st0 + b - off, 2), _s2tw(tx) if c['trad'] else tx])
                all_segs += got
                if len(A_) > 1:
                    PC[ck] = got
                    while len(PC) > 200: PC.pop(next(iter(PC)))
                for f in (wav, srt):
                    try: f.unlink()
                    except Exception: pass
                fr(1.0)
            frac(1.0); _stt_log(f'✔ 第 {i + 1} 個檔案完成，花 {(time.time() - t0) / 60:.1f} 分鐘')
        all_segs.sort(key=lambda x: x[0])
        for k_ in [k_ for k_ in (st.get('pcache') or {}) if k_[0] == sid]: st['pcache'].pop(k_, None)
        d = _stt_subs_dir(); d.mkdir(parents=True, exist_ok=True)
        p = _stt_sub_path(sid); t = p.with_suffix('.tmp')
        _stt_archive(sid)                                                       # V0.6.81 舊的字幕留著當另一個版本（回放時可以切換、比較、刪掉）
        t.write_text(json.dumps({'sid': sid, 'model': c['model'], 't': time.time(), 'segs': all_segs,
                                 'opt': {'gpu': bool(cur.get('gpu')), 'vad': _stt_vad_path().exists(), 'anti': True}}, ensure_ascii=False), encoding='utf-8'); os.replace(t, p)
        (d / f'{sid}.srt').write_text(_stt_srt_text([(a, b, tx) for a, b, tx in all_segs]), encoding='utf-8-sig')
        _stt_log(f'✔ #{sid:05d} 完成：{len(all_segs)} 句字幕（時間以開播為 0，回放時自動對齊）')
        return len(all_segs)

    def _stt_ver_use(self, sid, v):
        """V0.6.81 把某個舊版本設為預設（現在的預設變成舊版本，不會刪）。"""
        sid = int(sid); v = str(v or '')
        st = _stt_state()
        if sid in self._stt_busy(): return {'ok': False, 'message': '這場正在轉字幕，轉完再換'}
        src = _stt_ver_path(sid, v)
        if not v or v == '0' or src is None or not src.exists(): return {'ok': False, 'message': '找不到這個版本'}
        tmp = src.with_suffix('.use'); os.replace(src, tmp)
        srt_old = src.with_suffix('.srt'); srt_tmp = src.with_name(src.stem + '.use.srt')
        if srt_old.exists(): os.replace(srt_old, srt_tmp)
        _stt_archive(sid); os.replace(tmp, _stt_sub_path(sid))
        if srt_tmp.exists(): os.replace(srt_tmp, _stt_subs_dir() / f'{sid}.srt')
        else:
            try: d = json.loads(_stt_sub_path(sid).read_text(encoding='utf-8')); (_stt_subs_dir() / f'{sid}.srt').write_text(_stt_srt_text([(a, b, tx) for a, b, tx in d.get('segs') or []]), encoding='utf-8-sig')
            except Exception: pass
        self._wd_log(f'語音轉字幕：#{sid:05d} 換成另一個版本的字幕'); return {'ok': True, 'message': '已換成這個版本（原本的留著當舊版本）', 'vers': _stt_versions(sid)}

    def _stt_ver_del(self, sid, v):
        sid = int(sid); v = str(v or ''); p = _stt_ver_path(sid, v)
        if not v or v == '0' or p is None: return {'ok': False, 'message': '預設的字幕不能在這裡刪，先把別的版本設為預設'}
        for f in (p, p.with_suffix('.srt')):
            try: f.unlink()
            except FileNotFoundError: pass
            except Exception as ex: return {'ok': False, 'message': f'刪不掉：{ex}'}
        self._wd_log(f'語音轉字幕：#{sid:05d} 刪除一個舊版本字幕'); return {'ok': True, 'message': '已刪除這個版本', 'vers': _stt_versions(sid)}

    def _stt_page_tick(self):
        if not hasattr(self, 'stt_status') or self.pages.currentIndex() != 23: return
        I = self._stt_info(self._stt_logn); c = I['cfg']; cur = I['cur']; ins = I['install']
        mdl = I['models'].get(c['model'], {})
        s = (f"<b>元件：</b>{'✔ 已安裝' if I['installed'] else '✖ 還沒安裝'}（辨識程式 {'✔' if I['exe'] else '✖'}、模型 {mdl.get('name', '')} {c['model']} {'✔' if mdl.get('have') else '✖'}，約 {mdl.get('mb', 0)} MB）"
             + (f"　·　⚡ 用顯示卡 {I['gpu']}" if I.get('use_gpu') else f"　·　CPU {I['cpu']} 核，使用 {c['threads']} 個執行緒（設定 → 語音轉字幕 可改）")
             + (f"<br>偵測到 {I['gpu']}，按「⚡ 安裝顯示卡加速」後改用顯示卡，快很多" if I.get('gpu') and not I.get('cuda') else '')
             + (f"<br><span style='color:#f0ad4e'>{I['cuda_bad']}</span>" if I.get('cuda_bad') else ''))
        if ins.get('state') == 'running': s += f"<br>⬇ {ins.get('msg', '')}"
        elif ins.get('state') == 'error': s += f"<br><span style='color:#ff6577'>{ins.get('msg', '')}</span>"
        for c_ in I.get('lanes') or []:                                             # V0.6.97 手動全速／背景低功耗
            eta = c_.get('eta'); s += f"<br>▶ #{c_['sid']:05d} {c_.get('name', '')}：{c_.get('how', '')} · {c_.get('stage', '')} {c_.get('pct', 0):.1f}%" + (f"，預估還要 {fmt_elapsed(eta)}" if eta else '')
        if I['queue']: s += f"<br>排隊中 {len(I['queue'])} 場：" + '、'.join(f"{'⚡' if x.get('manual') else '🌙'}#{x['sid']:05d} {x.get('name', '')}" for x in I['queue'][:8])
        for k_, cb_ in (getattr(self, 'stt_plan_cb', None) or {}).items():         # 網頁上改了也跟著變
            try:
                if not cb_.view().isVisible() and cb_.currentData() != int(self.cfg(k_) or 0): cb_.setCurrentIndex(max(0, cb_.findData(int(self.cfg(k_) or 0))))
            except Exception: pass
        pl = I.get('plan') or {}
        if pl.get('hurry'): s += f"<br><span style='color:#f0ad4e'>背景排了 {pl.get('n', 0)} 場（上限 {pl.get('max', 30)}），先加快成每場約 {pl.get('target_h', 0):g} 小時內轉完</span>"
        self.stt_status.setText(s); self.stt_inst_btn.setEnabled(not I['installed'] and ins.get('state') != 'running')
        try: self.stt_cuda_btn.setVisible(bool(I.get('gpu')) and not I.get('cuda')); self.stt_cuda_btn.setEnabled(ins.get('state') != 'running')
        except Exception: pass
        self.stt_bar.setValue(int((cur or {}).get('pct', 0) * 10) if cur else (1000 if I['hist'] and not I['queue'] else 0))
        cs = int((cur or {}).get('sid') or 0)
        if cs != getattr(self, '_stt_last_cur', 0):
            self._stt_last_cur = cs
            try: self._stt_load()
            except Exception: pass
        for n, t, m in I['log']:
            self.stt_logw.appendPlainText(f"{datetime.fromtimestamp(t).strftime('%H:%M:%S')}  {m}"); self._stt_logn = n
