"""V1.5.36 主程式瘦身：搬硬碟、整理、合併、資料庫維護。
從 app.py 的 MainWindow 原封不動搬出來，第一次用到才載入（app.py 的 _lz）；全域變數用的是 app.py 的。
改這裡的函式內容可以直接改；要加參數，app.py 那一行也要一起改（預設值寫在 app.py）。
"""
from __future__ import annotations


class MainWindow:
    def rebuild_streamer_manager_page(self):
        """V0.4.60: refresh the card grid (kept under the old name - many callers use it)."""
        if not hasattr(self,'streamer_grid'): return
        ids=[str(self.stream_list.item(i).data(Qt.UserRole) or '') for i in range(self.stream_list.count())]
        ids=[u for u in ids if u]
        last=self._streamer_last_live()
        now=time.time(); cards=[]
        tiers={}; PIN_=self._roster_pins()
        self.streamer_grid.tier_days=self._tier_days()
        for idx,u in enumerate(ids,1):
            g=self.stream_grace.get(u)
            live=self.engine_status.get(u)=='LIVE' or g is not None
            ts=last.get(u)
            hours=None if ts is None else max(0.0,(now-ts)/3600.0)
            section,tier,text=self._roster_tier(u,hours,live)
            if section=='stale' and u not in PIN_: tiers[u]=tier                      # TK_V0.8.34 你親手排過的不自動往後移
            start=self.stream_live_start.get(u)
            cards.append({'uid':u,'name':self.streamer_names.get(u,u),'number':idx,'section':section,'tier':tier,'priority':u in self.priority_streamers,
                          'viewers':int(self.stream_viewers.get(u,0) or 0),'elapsed':fmt_elapsed(now-start) if (live and start) else '',
                          'last_text':text,'pending':self.streamer_names.get(u,u)==u and u in self._nick_pending,
                          'diamonds':self._engine_stat(u,'gift_diamonds'),'likes':self._engine_stat(u,'like_room_total') or self._engine_stat(u,'likes'),
                          'gto':self._engine_stat(u,'gift_other_diamonds') if live else 0,'nows':bool(live and getattr(self.engines.get(u),'_tlm_nows',False))})   # V1.2.78
            cards[-1].update(self._avatar_info(u)); cards[-1]['sessions']=getattr(self,'_session_counts',{}).get(u,0)
            if live: cards[-1]['hint']=''                    # V0.7.42.029
            if g is not None: cards[-1]['grace']=max(0,int(g['until']-now)); cards[-1]['grace_lost']=max(0,int(now-g['since']))
        # V0.6.04 long-silent streamers drop to the end of the numbering, tier by tier (3 天 → 7 天 → 0 場), keeping their relative order
        if tiers and not getattr(self,'_reordering',False):
            new=[u for u in ids if u not in tiers]+[u for t in ('d3','d7','never') for u in ids if tiers.get(u)==t]
            if new!=ids:
                self._apply_roster_order(new, rebuild=False); return self.rebuild_streamer_manager_page()
        self.streamer_grid.set_cards(cards)
        if hasattr(self,'streamers_count_label'):
            n_live=sum(1 for c in cards if c['section']=='live'); n_pr=sum(1 for c in cards if c['priority'])
            self.streamers_count_label.setText(f'共 {len(cards)} 位 · 直播中 {n_live} 位 · ★重點 {n_pr} 位')
        try: self._soon_paint()
        except Exception: pass
        self._streamer_grid_last=time.time()

    def _delete_videos_many(self, users):
        """Worker: delete_videos() one streamer at a time (it runs one job at a time)."""
        def work():
            for u in users:
                try:
                    for _ in range(3600):
                        if not self._purge_state().get('running'): break
                        time.sleep(1)
                    for _t in range(1200):
                        rr = self.delete_videos(u, 0)
                        if rr.get('ok') or '上一個刪除' not in str(rr.get('message', '')): break
                        time.sleep(0.5)
                    time.sleep(0.5)
                    for _ in range(36000):
                        if not self._purge_state().get('running'): break
                        time.sleep(1)
                except Exception: self._ui_error('novideo delete '+str(u))
            try: self.__dict__.get('_mp4sz',{}).update(t=0); self._web_mi_cache=None
            except Exception: pass
        threading.Thread(target=work,name='TikLiveNoVideoDel',daemon=True).start()

    def _mp4fix_state(self):
        app = QApplication.instance(); st = getattr(app, '_tlm_mp4fix', None) if app is not None else self.__dict__.get('_mp4fix')
        if st is None:
            st = {'cur': None, 'hist': deque(maxlen=20), 'lock': threading.Lock()}
            try:
                if app is not None: setattr(app, '_tlm_mp4fix', st)
                else: self.__dict__['_mp4fix'] = st
            except Exception: self.__dict__['_mp4fix'] = st
        return st

    def _mp4fix(self, sid, mode, nm, cut_at):
        """mode='remux'：重新整理時間軸（不重新壓縮，幾分鐘）；mode='cut'：從檔案內第 cut_at 秒以後切掉（只留前面）.
        做法：新的寫在同一個資料夾（.part），檢查長度 OK 才換上；原檔不刪，搬到同一顆硬碟的「TIKTOK LIVE OUTPUT」（改名，可以還原）."""
        sid = int(sid); st = self._mp4fix_state()
        if st.get('cur'): return {'ok': False, 'message': '上一個修復還在做，請稍等'}
        if sid in self._busy_session_ids(): return {'ok': False, 'message': '這場還在直播／錄影中'}
        src = next((p for p in (self._vb_index(fresh=True).get(sid) or []) if p.name == str(nm)), None)
        if src is None: return {'ok': False, 'message': '找不到這個 MP4（可能已經刪了或轉出了）'}
        try: free = shutil.disk_usage(str(src.parent)).free; size = src.stat().st_size
        except Exception: free, size = 0, 1
        if free < size * 1.1 + 2e9: return {'ok': False, 'message': f'硬碟空間不夠（要 {size * 1.1 / 1e9:.1f} GB）'}
        ff = self._experiment_ffmpeg()
        if not ff: return {'ok': False, 'message': '找不到 ffmpeg'}
        st['cur'] = {'sid': sid, 'name': self._shp_name(sid), 'mode': mode, 'nm': src.name, 't0': time.time(), 'msg': '準備中…', 'pct': 0}
        def work():
            C = st['cur']; tmp = src.with_name(src.stem + '.fix.part.mp4'); ok = False; msg = ''
            try:
                D0 = ffmpeg_info(ff, src)[3]
                if mode == 'cut':
                    T = max(10.0, float(cut_at)); cmd = [ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-i', str(src), '-t', f'{T:.2f}', '-map', '0', '-c', 'copy', '-movflags', '+faststart', str(tmp)]; want = T
                else:
                    cmd = [ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-fflags', '+genpts+igndts+discardcorrupt', '-err_detect', 'ignore_err', '-i', str(src), '-map', '0', '-c', 'copy', '-movflags', '+faststart', str(tmp)]; want = D0 * 0.9
                C['msg'] = '處理中（不重新壓縮、最低優先）'
                import tempfile as _tf                                          # TK_V0.8.34.029 錯誤訊息寫到暫存檔（壞檔會吐很多錯誤，管線滿了 FFmpeg 會卡死）；最多 3 小時
                ef = _tf.TemporaryFile()
                p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=ef, **_no_window_kwargs(idle=True)); C['proc'] = p
                t_fix0 = time.time()
                while p.poll() is None:
                    time.sleep(2)
                    try: C['pct'] = min(99, round(tmp.stat().st_size / max(1, size * (want / max(1.0, D0))) * 100))
                    except Exception: pass
                    if time.time() - t_fix0 > 3 * 3600:
                        try: p.kill(); p.wait(timeout=10)
                        except Exception: pass
                        break
                try: ef.seek(0, 2); n_ = ef.tell(); ef.seek(max(0, n_ - 4096)); etxt = ef.read().decode('utf-8', 'ignore')[-200:]   # TK_V0.8.34.030 只讀最後 4 KB
                except Exception: etxt = ''
                finally:
                    try: ef.close()
                    except Exception: pass
                if p.returncode != 0 or not tmp.exists(): raise RuntimeError('ffmpeg 失敗：' + etxt)
                D1 = ffmpeg_info(ff, tmp)[3]
                if D1 < want * 0.95 - 5: raise RuntimeError(f'新的檔案長度不對（{fmt_elapsed(int(D1))}），原檔不動')
                out_root = Path(src.resolve().anchor) / 'TIKTOK LIVE OUTPUT'; out_root.mkdir(parents=True, exist_ok=True)
                bak = out_root / f'{src.stem}_修復前原檔_#{sid:05d}{src.suffix}'; k = 2
                while bak.exists(): bak = out_root / f'{src.stem}_修復前原檔_#{sid:05d}_{k}{src.suffix}'; k += 1
                for _t in range(5):
                    try: os.rename(str(src), str(bak)); break
                    except OSError:
                        if _t == 4: raise RuntimeError('原檔正在被播放或使用中，先關掉播放再試')
                        time.sleep(1)
                os.rename(str(tmp), str(src)); ok = True
                msg = (f'切掉 {fmt_elapsed(int(cut_at))} 之後' if mode == 'cut' else '重新整理時間軸') + f'：{fmt_elapsed(int(D0))} → {fmt_elapsed(int(D1))}；原檔搬到 {bak}'
                try:
                    with open(self._lv_out_log_path(), 'a', encoding='utf-8') as fh: fh.write(json.dumps({'src': str(src), 'dst': str(bak), 'bytes': size, 't': round(time.time()), 'sid': sid, 'why': 'fix-' + mode}, ensure_ascii=False) + '\n')
                except Exception: pass
                import hashlib                                                   # 舊的縮圖清掉（快取），重新做
                base = f"{sid}_{hashlib.md5(src.name.encode('utf-8')).hexdigest()[:10]}_"
                try:
                    for d in (self._edit_roots()[0] / '_thumbs').iterdir():
                        if d.name.startswith(base): shutil.rmtree(d, ignore_errors=True)
                except Exception: pass
                try:
                    self.__dict__.get('_hist_rng_c', {}).pop(sid, None); self.__dict__.get('_vb_idx', {}).update(t=0)
                    d_ = self._vgi_done(); d_.pop(str(sid), None)
                    with self._vgi_state().setdefault('mlock', threading.Lock()):
                        pth = self._vgi_done_path(); t_ = pth.with_suffix('.fx.tmp'); t_.write_text(json.dumps(d_), encoding='utf-8'); os.replace(t_, pth)
                except Exception: pass
                try: self._wd_log(f'MP4 修復 #{sid:05d} {src.name}：{msg}')
                except Exception: pass
            except Exception as ex:
                msg = str(ex)
                try:
                    if tmp.exists(): tmp.unlink()
                except Exception: pass
            finally:
                st['hist'].append({'sid': sid, 'name': C.get('name', ''), 'mode': mode, 'ok': ok, 'msg': msg, 't': time.time()}); st['cur'] = None
        threading.Thread(target=work, name='TikLiveMp4Fix', daemon=True).start()
        return {'ok': True, 'message': '開始處理（背景、最低優先）：' + ('切掉後面重複的部分' if mode == 'cut' else '重新整理時間軸') + '；原檔不會刪，做完搬到 TIKTOK LIVE OUTPUT'}

    def delete_streamer_record(self, username):
        username=str(username)
        name=self.streamer_names.get(username,username)
        steps=[('刪除主播（1/3）',f'確定要刪除「{name}　@{username}」嗎？\n\n歷史直播資料不會刪除。',('del','cancel')),
               ('刪除主播（2/3）',f'再確認一次：刪除後會停止監控「{name}」。','cancel_del'),
               ('刪除主播（3/3）',f'最後確認：真的要刪除「{name}　@{username}」？',('cancel','del','keep'))]
        for title,msg,order in steps:
            if not self._confirm_delete_step(title,msg,order): 
                self.statusBar().showMessage('已取消刪除'); return
        self._remove_streamer_from_roster(username)

    def delete_streamer_with_history(self, uid):
        """V0.6.21 now the full 刪除主播（全部）: roster + every session + viewers' records + recordings (background, small pieces)."""
        r = self.purge_streamer(str(uid))
        if not r.get('ok'): QMessageBox.warning(self, '刪除主播與歷史', r.get('message', '沒有成功')); return False
        self.statusBar().showMessage(f'正在刪除 {self.streamer_names.get(uid, uid)} 的全部紀錄（背景進行，不影響監控）…', 8000)
        return True

    def _purge_roots(self):
        out = []
        for r in list(self._video_roots()) + list(self._audio_roots()) + [self._lib_root(), PACKAGE_DIR, PACKAGE_ROOT] + [x for x in [_side_module('sidehdd').box(self)] if x]:
            try:
                r = Path(r).resolve()
                if str(r).lower() not in [str(x).lower() for x in out]: out.append(r)
            except Exception: pass
        return out

    def _purge_files(self, uid, sids):
        """Every recording file / folder / library JSON that belongs to these sessions (only inside the program's own folders)."""
        roots = self._purge_roots(); files = set(); dirs = set()
        def inside(x):
            try: rx = str(Path(x).resolve()).lower()
            except Exception: return False
            return any(rx.startswith(str(r).lower() + os.sep) for r in roots)
        try: idx = self._lib_index(); lroot = self._lib_root()
        except Exception: idx = {}; lroot = None
        for sid in sids:
            for kind, L in (idx.get(int(sid)) or {}).items():
                for f, pl in L:
                    files.add(Path(f))
                    refs = [x.get('file') for x in _plist(pl.get('parts')) if x.get('file')] + [pl.get('merged_file')] + list(pl.get('audio_files') or []) + [pl.get('audio_file')]
                    for n in refs:
                        if n and lroot is not None: files.add(Path(lroot) / str(n))
            try:
                for f in self._web_replay_files(int(sid))[1]: files.add(Path(f['path']))
            except Exception: pass
            try:
                a = self._history_audio_file(int(sid))
                if a: files.add(Path(a))
            except Exception: pass
            for r in list(self._video_roots()) + list(self._audio_roots()):
                try:
                    if not Path(r).exists(): continue
                    for pat in (f'session_{int(sid)}_*', f'*/session_{int(sid)}_*'):
                        for d in Path(r).glob(pat):
                            if d.is_dir() and re.match(rf'session_{int(sid)}_', d.name): dirs.add(d)
                except Exception: pass
            try:                                                              # V0.6.62 只錄聲音的快照資料夾
                self.__dict__.setdefault('_snap_dc', {}).pop(int(sid), None)
                for d in self._snap_dirs(int(sid)): dirs.add(d)
                for d in self._clip_dirs(int(sid)): dirs.add(d)                    # V0.6.69 刪除整位主播：禮物片段也一起刪
            except Exception: pass
        files = {f for f in files if f.exists() and f.is_file() and inside(f) and not any(str(f).lower().startswith(str(d).lower() + os.sep) for d in dirs)}
        dirs = {d for d in dirs if inside(d)}
        return sorted(files), sorted(dirs)

    def delete_videos(self, uid, sid, only_mp4, force_shots, why, allow_fav, hold):
        """V0.6.22 刪除影片：sid → only that session's MP4 / FLV; no sid → every session of this streamer. Records, chat, gifts, M4A stay.
        V0.6.91 only_mp4：只刪 .mp4（FLV 等其他檔一律留著）；force_shots：不管設定，刪之前一定先截 20 張圖."""
        uid = str(uid).lstrip('@'); st = self._purge_state()
        with _DELV_LOCK:                                                  # V0.6.60 兩個刪除同時來：一個一個來
            if st.get('running'): return {'ok': False, 'message': '上一個刪除工作還在進行，請稍等'}
            st['running'] = True
        busy = self._busy_session_ids()
        if sid:
            if int(sid) in busy: st['running'] = False; return {'ok': False, 'message': '這一場還在直播／錄影中，不能刪除影片'}
            sids = [int(sid)]
        else:
            sids = [int(r[0]) for r in self._web_db('SELECT id FROM sessions WHERE username=? COLLATE NOCASE', (uid,)) if int(r[0]) not in busy]
        fav_skip = []
        if not allow_fav:                                                 # V0.7.42.035 ⭐ 收藏的場次：所有批次／自動刪除都跳過（只有你明確指定那一場才刪）
            fv = self._hlf_sids_strict()
            if fv is None: st['running'] = False; return {'ok': False, 'message': '⭐ 收藏的設定檔暫時打不開，為了不刪到收藏的影片，這次先不刪；等一下再試'}
            fav_skip = [x for x in sids if fv.get(x)]; sids = [x for x in sids if not fv.get(x)]
            if not sids and fav_skip: st['running'] = False; return {'ok': False, 'fav': len(fav_skip), 'message': ('這一場' if sid else f'這位主播的 {len(fav_skip)} 場') + '有 ⭐ 收藏的片段，沒有刪（要刪請先在 ⭐ 我的最愛取消收藏）'}
        flow_skip = []                                                    # TK_V0.8.34.006 正在剪輯（排隊／輸出中）、正在上傳 YouTube 的場次：這次先不刪（刪了會讓它們做到一半壞掉）
        try:
            es_ = self._edit_state()
            with es_['lock']: ed_ = {int(j['sid']) for j in es_['q']} | ({int((es_.get('cur') or {}).get('sid') or 0)} if es_.get('cur') else set())
            yp_ = self._yt_pipe() if not hold else {}
            if self._mig_load().get('phase') == 'final':                        # V1.1.07 搬硬碟切換那幾分鐘先不刪
                return {'ok': False, 'message': '正在切換到新硬碟（幾分鐘），先不刪，等一下再按'}
            if not hold:                                                        # V1.1.02 設定要傳 YouTube 還沒傳完的：先傳再刪（傳好自動移到隔離區）
                sids, mk_, mm_ = self._yt_must_hold(sids, why)
                if mk_: flow_skip.append(mm_)
            for x in list(sids):
                if x in ed_: flow_skip.append(f'#{x:05d} 正在剪輯，這場的 MP4 先不刪（剪完再刪）')
                elif yp_.get(x) == 'up': flow_skip.append(f'#{x:05d} 正在上傳 YouTube，這場的 MP4 先不刪（傳完再刪）')
                else: continue
                sids.remove(x)
            if not sids and flow_skip: st['running'] = False; return {'ok': False, 'message': '；'.join(flow_skip[:3])}
        except Exception: pass
        fav_skip_msg = flow_skip
        name = self.streamer_names.get(uid, uid)
        st.clear(); st.update(running=True, u=uid, name=name, stage='找出影片', done=0, total=0, t0=time.time(), result=None, mode='one' if sid else 'all')
        def work():
            res = {'sessions': len(sids), 'rows': 0, 'files': 0, 'bytes': 0, 'errors': ([f'{len(fav_skip)} 場有 ⭐ 收藏的片段，沒有刪'] if fav_skip else []) + list(fav_skip_msg), 'mode': 'video'}
            keep = []; okd = set()
            try:                                                          # V0.6.75 刪 MP4 之前，先在 5%～100% 各截一張（截不到的那場先不刪）
                do_all = self.cfg('rec.shot10') or force_shots
                if True:
                    for i, s_ in enumerate(list(sids)):
                        isg_ = self._sid_is_g(s_)
                        if not do_all and not isg_: continue                     # TK_V0.9.54 G 級：不管設定，刪之前一定先有 60 張
                        st['stage'] = f'先截 {120 if isg_ else 60} 張圖 {i + 1}/{len(sids)}'                 # TK_V0.9.23 要刪的截 60 張（取代原本的 20 張）；MP4 不完整才退回 20 張
                        r_ = self._shot60_session(s_)
                        if not r_.get('ok') and hold and why == 'yt' and not isg_ and self._shot10_count(s_) >= 1:
                            res['errors'].append(f'#{s_:05d} 截圖沒截滿（{r_.get("msg", "")}），YouTube 已經有 → 照樣移走'); continue   # V1.5.43 使用者 12/24：YouTube 有就刪，截到幾張算幾張（一張都沒有＝可能是暫時的問題，先不動）
                        if not r_.get('ok'): keep.append(s_); res['errors'].append(f'#{s_:05d} 截圖沒截完（{r_.get("msg", "")}），這場的 MP4 先不刪')
                        elif r_.get('made'): res['shots'] = res.get('shots', 0) + 1
            except Exception as ex: res['errors'].append(f'20 張圖：{ex}')
            try:                                                          # V0.6.69 刪 MP4 之前，先把選定的禮物片段剪下來（剪失敗的那場先不刪）
                cfg = self._clip_cfg()
                if cfg['auto'] and (cfg['names'] or cfg['min'] > 0):
                    for i, s_ in enumerate(list(sids)):
                        if s_ in keep: continue
                        st['stage'] = f'先擷取禮物片段 {i + 1}/{len(sids)}'
                        r_ = self._clip_make(s_, cfg, '刪 MP4 前自動')
                        if not r_.get('ok'): keep.append(s_); res['errors'].append(f'#{s_:05d} 禮物片段沒剪完（{r_.get("message", "")}），這場的 MP4 先不刪')
                        else:
                            okd.add(s_)
                            if r_.get('made'): res['clips'] = res.get('clips', 0) + int(r_['made'])
                else: okd = set(sids)
            except Exception as ex:
                res['errors'].append(f'禮物片段：{ex}（還沒確認的場次 MP4 先不刪）'); keep += [x for x in sids if x not in okd and x not in keep]
            sids2 = [x for x in sids if x not in keep]
            try: files, jsons = self._video_files(uid, sids2) if sids2 else ([], [])
            except Exception as ex: files, jsons = [], []; res['errors'].append(str(ex))
            if only_mp4: files = [f for f in files if Path(f).suffix.lower() == '.mp4']        # V0.6.91 只刪 MP4
            try:                                                          # 剪輯成品永久保留：絕對不刪
                er = [str(Path(r_).resolve()).lower() + os.sep for r_ in self._edit_roots()]
                files = [f for f in files if not any(str(Path(f).resolve()).lower().startswith(x) for x in er)]
            except Exception: pass
            if hold:                                                      # V0.8.20 移到暫放：只搬 MP4，其他都不動；還在 C（SSD 工作區）的先不搬（等它搬到 E 下次再說，C 不暫放）
                jsons = []
                n0 = len(files); files = [f for f in files if not self._hold_on_c(f)]
                if len(files) < n0: res['errors'].append(f'{n0 - len(files)} 個 MP4 還在 C 槽（還沒搬到 E），先不移到暫放')
            st['stage'] = '移到暫放資料夾' if hold else '刪除影片'; st['total'] = len(files) + len(jsons); st['done'] = 0
            for f in list(files) + list(jsons):
                for _try in range(5):                                 # V0.6.60 檔案剛被播放器放開：等一下再試
                    try:
                        b = f.stat().st_size
                        if hold: self._yt_hold_move(f, sids2)                 # V0.8.20 同一顆硬碟改名搬過去（不用複製）
                        else: f.unlink()
                        res['bytes'] += b if f.suffix.lower() != '.json' else 0; res['files'] += f.suffix.lower() != '.json'; break
                    except FileNotFoundError: break
                    except Exception as ex:
                        if hold and isinstance(ex, OSError) and not isinstance(ex, PermissionError):     # V0.8.20 暫放資料夾建不起來、不同顆：不重試
                            res['errors'].append(f'{f.name}：{ex}'); self._yt_state()['hold_fail_t'] = time.time(); break
                        if _try == 4:
                            res['errors'].append(f'{f.name}：{ex}')
                            if hold: self._yt_state()['hold_fail_t'] = time.time()
                        else: time.sleep(1.0)
                st['done'] += 1
            for f in files:                                       # empty session folders go too
                try:
                    d = f.parent
                    if d.name.startswith('session_') and d.exists() and not any(d.iterdir()): d.rmdir()
                except Exception: pass
            try: self._lib_invalidate()
            except Exception: pass
            try: self.__dict__.get('_web_rf_cache', {}).clear(); self.__dict__.get('_vb_idx', {}).update(t=0); self._web_mi_cache = None; self.__dict__.get('_mp4sz', {}).update(t=0)
            except Exception: pass
            self.__dict__.pop('_hld_c', None)                                   # V0.8.31 精選清單馬上更新
            try: self._del_log(uid, name, sids2, res, why + ('_hold' if hold else ''), only_mp4)                # V0.7.19 刪除紀錄（之後統計各主播被刪的比例）
            except Exception: pass
            st.update(running=False, stage='完成', result=res, t1=time.time())
            msg = ('已移到暫放（等你確認再刪）' if hold else '已刪除') + f' {name} @{uid} ' + (f'#{int(sid):05d} 的影片' if sid else f'{len(sids)} 場的影片') + f'：{res["files"]} 個（{res["bytes"] / 1e9:.2f} GB），聊天／禮物紀錄和錄音保留' + (f'；先截好 {res["shots"]} 場的 20 張圖' if res.get('shots') else '') + (f'；先留下 {res["clips"]} 段禮物片段' if res.get('clips') else '') + (f'；{len(keep)} 場因為截圖／片段沒做完先不刪' if keep else '')
            try:
                with open(LOG_DIR / 'update_log.txt', 'a', encoding='utf-8') as fh: fh.write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] 刪除影片 {msg}\n' + ''.join(f'    ✖ {e}\n' for e in res['errors'][:50]))
            except Exception: pass
            self._ui_call.emit(lambda: self.statusBar().showMessage(msg, 15000))
        threading.Thread(target=work, daemon=True).start()
        self._wd_log(f'刪除影片：{name} @{uid} ' + (f'#{int(sid):05d}' if sid else f'全部 {len(sids)} 場'))
        return {'ok': True, 'sessions': len(sids)}

    def delete_videos_dialog(self, uid, sid):
        """Desktop: three confirmations, then 刪除影片 (one session or all of this streamer)."""
        uid = str(uid).lstrip('@')
        self.statusBar().showMessage('正在計算要刪的影片…（背景）', 8000)         # TK_V0.8.34.039 統計（找檔案、算大小）在背景，好了才跳確認
        def done(inf, uid=uid, sid=sid):
            if not isinstance(inf, dict) or inf.get('error'): QMessageBox.warning(self, '刪除影片', str((inf or {}).get('error', '讀取失敗'))); return
            self._delete_videos_dialog_go(uid, sid, inf)
        self._bg(lambda: self._media_info(uid, sid), done)

    def _delete_videos_dialog_go(self, uid, sid, inf):
        nm = self.streamer_names.get(uid, uid)
        x = inf['one'] if sid else inf['all']
        if sid and x.get('busy'): QMessageBox.information(self, '刪除影片', '這一場還在直播／錄影中，不能刪除影片。'); return
        if not x['n']: QMessageBox.information(self, '刪除影片', '找不到可以刪的影片檔。'); return
        what = (f'#{int(sid):05d} 這一場' if sid else f'「{nm}」全部 {x["sessions"]} 場') + f'的影片 {x["n"]} 個（{x["bytes"] / 1e9:.2f} GB）'
        try:
            fvn_ = self._hlf_sids().get(int(sid), 0) if sid else 0
            if fvn_: what += f'（⚠ 這場有 {fvn_} 段 ⭐ 收藏，刪了之後收藏影片就剪不到這段）'
            elif not sid: what += '（有 ⭐ 收藏的場次會跳過）'
        except Exception: pass
        steps = [('刪除影片（1/3）', f'要刪除 {what} 嗎？\n\n聊天、禮物、觀眾紀錄和錄音（M4A）都會保留，歷史紀錄還是可以聽聲音。', ('del', 'cancel')),
                 ('刪除影片（2/3）', '再確認一次：影片刪除後沒辦法還原。', ('cancel', 'del')),
                 ('刪除影片（3/3）', f'最後確認：刪除 {what}？', ('cancel', 'keep', 'del'))]
        for title, msg, order in steps:
            if not self._confirm_delete_step(title, msg, order): self.statusBar().showMessage('已取消刪除'); return
        r = self.delete_videos(uid, sid, allow_fav=bool(sid))              # V0.7.42.035 你指定的那一場＝照刪；整位主播＝跳過 ⭐ 收藏的場次
        self.statusBar().showMessage(('正在背景刪除影片…' + ('（有 ⭐ 收藏的場次會跳過）' if not sid else '')) if r.get('ok') else r.get('message', '沒有成功'), 8000)

    def _purge_info(self, uid):
        """What 刪除主播（全部） would remove - shown in the confirmations."""
        uid = str(uid).lstrip('@')
        sids = [int(r[0]) for r in self._web_db('SELECT id FROM sessions WHERE username=? COLLATE NOCASE', (uid,))]
        info = {'u': uid, 'name': self.streamer_names.get(uid, uid), 'in_roster': uid in set(self._roster_ids()), 'sessions': len(sids),
                'gifts': 0, 'diamonds': 0, 'comments': 0, 'viewers': 0, 'files': 0, 'bytes': 0, 'live': uid in self.engines and self.engine_status.get(uid) == 'LIVE'}
        if sids:
            sub = 'SELECT id FROM sessions WHERE username=? COLLATE NOCASE'
            g = self._web_db(f'SELECT COUNT(*),COALESCE(SUM(diamonds),0) FROM gifts WHERE session_id IN ({sub})', (uid,))
            info['gifts'], info['diamonds'] = int(g[0][0] or 0), int(g[0][1] or 0)
            info['comments'] = int(self._web_db(f'SELECT COUNT(*) FROM comments WHERE session_id IN ({sub})', (uid,))[0][0] or 0)
            info['viewers'] = int(self._web_db(f'SELECT COUNT(DISTINCT username) FROM user_sessions WHERE session_id IN ({sub})', (uid,))[0][0] or 0)
            files, dirs = self._purge_files(uid, sids)
            b = 0
            for f in files:
                try: b += f.stat().st_size
                except Exception: pass
            for d in dirs:
                for f in d.rglob('*'):
                    try: b += f.stat().st_size if f.is_file() else 0
                    except Exception: pass
            info['files'] = len(files) + len(dirs); info['bytes'] = b
        return info

    def purge_streamer(self, uid):
        """Start 刪除主播（全部） (UI thread). The database part runs on a worker in small pieces so monitoring never waits."""
        uid = str(uid).lstrip('@'); st = self._purge_state()
        if not uid: return {'ok': False, 'message': '沒有主播'}
        if st.get('running'): return {'ok': False, 'message': '上一位主播還在刪除中，請稍等'}
        name = self.streamer_names.get(uid, uid)
        try:                                                                    # V1.1.02 刪主播會把影片和紀錄一起刪：等級設定要傳 YouTube 的還沒傳完 → 先不刪
            ss_ = [int(r[0]) for r in self._web_db('SELECT id FROM sessions WHERE username=? COLLATE NOCASE', (uid,))]
            mm_ = self._yt_must_sids(ss_)
            if mm_:
                try: self._yt_enqueue(sorted(mm_), why='must')
                except Exception: pass
                return {'ok': False, 'message': f'「{name}」還有 {len(mm_)} 場設定要傳 YouTube、還沒傳完，先不刪主播（已確定排進上傳，傳完再刪一次）'}
        except Exception: pass
        try:
            e = self.engines.get(uid)
            if e is not None:
                try: e.close()
                except Exception: pass
            if uid in getattr(self, 'experiment_recorders', {}): self._experiment_stop_audio(uid, 'DELETED')
            if uid in getattr(self, 'video_recorders', {}): self._video_stop(uid, 'DELETED')
        except Exception: pass
        if uid in set(self._roster_ids()):
            try: self._remove_streamer_from_roster(uid)
            except Exception as ex: return {'ok': False, 'message': f'移除監控失敗：{ex}'}
        try:
            of = self._cat_of()
            if uid in of: of.pop(uid, None); self.ui_settings.setValue('lib_cat_of', json.dumps(of, ensure_ascii=False))
        except Exception: pass
        st.clear(); st.update(running=True, u=uid, name=name, stage='準備中', done=0, total=0, t0=time.time(), result=None)
        sids = [int(r[0]) for r in self._web_db('SELECT id FROM sessions WHERE username=? COLLATE NOCASE', (uid,))]
        try: self._others_keep(uid, name, sids)                                  # V1.5.03 已經在 YouTube 的場次記下來（Others），場次刪掉了也找得到、AI 也能看
        except Exception as ex: self._wd_log(f'Others 記錄失敗：{ex}')
        threading.Thread(target=self._purge_worker, args=(uid, name, sids), daemon=True).start()
        self._wd_log(f'刪除主播（全部）：{name} @{uid}，{len(sids)} 場')
        return {'ok': True, 'sessions': len(sids)}

    def _purge_worker(self, uid, name, sids):
        st = self._purge_state(); res = {'sessions': len(sids), 'rows': 0, 'viewers': 0, 'profiles_removed': 0, 'files': 0, 'bytes': 0, 'errors': []}
        con = None; files = []; dirs = []
        st['stage'] = '找出影片／錄音檔'
        try: files, dirs = self._purge_files(uid, sids)               # before the sessions disappear from the library index
        except Exception as ex: res['errors'].append(f'找檔案：{ex}')
        try:
            con = sqlite3.connect(str(DB_PATH), timeout=30); con.execute('PRAGMA busy_timeout=30000'); _dbjob_add('刪除主播', con)
            tabs = [t for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'") if t != 'sessions' and
                    any(c[1] == 'session_id' for c in con.execute(f'PRAGMA table_info("{t}")'))]
            # V0.6.44 監控中絕不長時間占住寫入鎖（V0.6.43 以前在這裡建索引、在寫入交易裡逐人整表統計 → 資料庫被鎖 1 分鐘、22 個直播間一起斷線）
            #   ① 先用「只讀」找出要刪的列（不鎖寫入）　② 每次刪 1000 筆、馬上提交、休息 0.15 秒　③ 統計也先只讀算好，最後每 50 人一次短短寫入
            idx = {}
            for t in tabs:
                try: idx[t] = any(con.execute(f'PRAGMA index_info("{ix[1]}")').fetchone()[2] == 'session_id' for ix in con.execute(f'PRAGMA index_list("{t}")'))
                except Exception: idx[t] = False
            users = set(); ph_all = sids[:]
            st['stage'] = '找出相關的觀眾'
            for i in range(0, len(ph_all), 400):
                part = ph_all[i:i + 400]; ph = ','.join('?' * len(part))
                for t in ('user_sessions', 'gifts', 'comments', 'joins', 'likes'):
                    if t in tabs:
                        try: users.update(str(u) for (u,) in con.execute(f'SELECT DISTINCT username FROM {t} WHERE session_id IN ({ph})', part).fetchall() if u)
                        except Exception: pass
            res['viewers'] = len(users)
            st['stage'] = '刪除場次紀錄'; st['total'] = len(sids); st['done'] = 0
            ph = ','.join('?' * len(sids))
            for t in tabs:
                try: rowids = [r for (r,) in con.execute(f'SELECT rowid FROM "{t}" WHERE session_id IN ({ph})', sids).fetchall()]     # 只讀，不鎖寫入
                except Exception as ex: res['errors'].append(f'{t}：{ex}'); continue
                for k in range(0, len(rowids), 1000):
                    chunk = rowids[k:k + 1000]
                    n = con.execute(f'DELETE FROM "{t}" WHERE rowid IN ({",".join("?" * len(chunk))})', chunk).rowcount
                    con.commit(); res['rows'] += max(0, n); time.sleep(0.15)
            for sid in sids:
                con.execute('DELETE FROM sessions WHERE id=?', (sid,)); con.commit()
                st['done'] += 1; time.sleep(0.05)
            st['stage'] = '重新計算觀眾與送禮者的累計'; L = sorted(users); st['total'] = len(L); st['done'] = 0
            calc = {u: {'ns': 0, 'gc': 0, 'gd': 0, 'nc': 0, 'nj': 0, 'gg': []} for u in L}
            for i in range(0, len(L), 500):                      # 只讀算好（每張表每 500 人掃一次，不在寫入交易裡）
                part = L[i:i + 500]; ph = ','.join('?' * len(part))
                def q(sql): return con.execute(sql.format(ph=ph), part).fetchall()
                try:
                    if 'user_sessions' in tabs:
                        for u, n in q('SELECT username,COUNT(*) FROM user_sessions WHERE username IN ({ph}) GROUP BY username'): calc[u]['ns'] = n
                    for u, n in q('SELECT username,COUNT(*) FROM comments WHERE username IN ({ph}) GROUP BY username'): calc[u]['nc'] = n
                    for u, n in q('SELECT username,COUNT(*) FROM joins WHERE username IN ({ph}) GROUP BY username'): calc[u]['nj'] = n
                    for u, gid, gname, c, dsum, mts in q("SELECT username,COALESCE(gift_id,''),gift_name,SUM(count),SUM(diamonds),MAX(ts) FROM gifts WHERE username IN ({ph}) GROUP BY username,COALESCE(gift_id,''),gift_name"):
                        x = calc[u]; x['gc'] += int(c or 0); x['gd'] += int(dsum or 0)
                        x['gg'].append((u, gid, gname, int(c or 0), int(dsum or 0), datetime.fromtimestamp(float(mts)).strftime('%Y-%m-%dT%H:%M:%S') if mts else None))
                except Exception as ex: res['errors'].append(f'統計：{ex}')
                time.sleep(0.1)
            for i in range(0, len(L), 50):                       # 寫入：每 50 人一次，很短
                for u in L[i:i + 50]:
                    x = calc[u]
                    con.execute('DELETE FROM gifter_gifts WHERE username=?', (u,))
                    if not (x['ns'] or x['gc'] or x['nc'] or x['nj']):
                        res['profiles_removed'] += con.execute('DELETE FROM user_profiles WHERE username=?', (u,)).rowcount
                    else:
                        con.execute('UPDATE user_profiles SET sessions=?,comments=?,joins=?,gifts=?,diamonds=? WHERE username=?', (x['ns'], x['nc'], x['nj'], x['gc'], x['gd'], u))
                        if x['gg']: con.executemany('INSERT OR REPLACE INTO gifter_gifts(username,gift_id,gift_name,count,diamonds,last_seen) VALUES(?,?,?,?,?,?)', x['gg'])
                con.commit(); st['done'] = min(len(L), i + 50); time.sleep(0.1)
        except Exception as ex:
            res['errors'].append(f'資料庫：{ex}')
            try: (LOG_DIR / 'ui_error_log.txt').open('a', encoding='utf-8').write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] purge {uid}\n{traceback.format_exc()}\n')
            except Exception: pass
        finally:
            if con is not None:
                _dbjob_done(con)
                try: con.close()
                except Exception: pass
        st['stage'] = '刪除影片／錄音檔'; st['total'] = len(files) + len(dirs); st['done'] = 0
        for f in files:
            try: b = f.stat().st_size; f.unlink(); res['files'] += 1; res['bytes'] += b
            except Exception as ex: res['errors'].append(f'{f.name}：{ex}')
            st['done'] += 1
        for d in dirs:
            try:
                b = sum(x.stat().st_size for x in d.rglob('*') if x.is_file()); shutil.rmtree(d); res['files'] += 1; res['bytes'] += b
            except Exception as ex: res['errors'].append(f'{d.name}：{ex}')
            st['done'] += 1
        for f in (avatar_path(uid),):
            try: f.unlink()
            except Exception: pass
        try: self._lib_invalidate()
        except Exception: pass
        st.update(running=False, stage='完成', result=res, t1=time.time())
        msg = f'已刪除 {name} @{uid}：{res["sessions"]} 場、{res["rows"]:,} 筆紀錄、{res["files"]} 個檔案（{res["bytes"] / 1e9:.2f} GB）' + (f'；{len(res["errors"])} 個沒刪掉（看 LOG）' if res['errors'] else '')
        try:
            with open(LOG_DIR / 'update_log.txt', 'a', encoding='utf-8') as fh: fh.write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] 刪除主播（全部）{msg}\n' + ''.join(f'    ✖ {e}\n' for e in res['errors'][:50]))
        except Exception: pass
        def done():
            self._last_live_cache = None; self._bg_refresh_last['sessions'] = 0; self._bg_refresh_last['gifters'] = 0
            try: self._bg_refresh('sessions')
            except Exception: pass
            try: self.statusBar().showMessage(msg, 15000)
            except Exception: pass
        self._ui_call.emit(done)

    def delete_streamer_purge_dialog(self, uid):
        """Desktop: three confirmations (the delete button moves), then 刪除主播（全部）."""
        uid = str(uid).lstrip('@')
        self.statusBar().showMessage('正在計算這位主播的紀錄與檔案…（背景）', 8000)   # TK_V0.8.34.039 統計在背景
        def done(inf, uid=uid):
            if not isinstance(inf, dict) or inf.get('error') or 'name' not in inf: QMessageBox.warning(self, '刪除主播', str((inf or {}).get('error', '讀取失敗'))); return
            self._delete_streamer_purge_go(uid, inf)
        self._bg(lambda: self._purge_info(uid), done)

    def _delete_streamer_purge_go(self, uid, inf):
        nm = inf['name']
        what = (f'{inf["sessions"]} 場直播、{inf["comments"]:,} 則留言、{inf["gifts"]:,} 筆禮物（💎 {inf["diamonds"]:,}）、{inf["viewers"]:,} 位觀眾在這位主播的紀錄、'
                f'{inf["files"]} 個影片／錄音檔或資料夾（{inf["bytes"] / 1e9:.2f} GB）')
        steps = [('刪除主播（1/3）', f'要刪除「{nm}　@{uid}」並移除監控嗎？\n\n會一起刪掉：{what}。', ('del', 'cancel')),
                 ('刪除主播（2/3）', f'再確認一次：刪除後沒辦法還原，送禮者的累計也會扣掉在「{nm}」送的禮物。', ('cancel', 'del')),
                 ('刪除主播（3/3）', f'最後確認：真的要把「{nm}　@{uid}」全部刪掉？', ('cancel', 'keep', 'del'))]
        for title, msg, order in steps:
            if not self._confirm_delete_step(title, msg, order):
                self.statusBar().showMessage('已取消刪除'); return
        r = self.purge_streamer(uid)
        self.statusBar().showMessage(f'正在刪除 {nm} 的全部紀錄（背景進行，不影響監控）…' if r.get('ok') else r.get('message', '沒有成功'), 8000)

    def _merge_model(self):
        """V0.6.65 how long one waiting file REALLY takes, learned from LOG\\merge_speed_log.jsonl (cached 60 s):
          rate     = bytes per second while FFmpeg runs, from the LAST 10 files (today's load, not a 200-file average)
          overhead = the time each file costs besides that (FLV scan, length checks, switching files, waiting for the disk):
                     time between two finishes in a busy queue minus the second file's FFmpeg time.
        The old estimate only had the first part, so a queue of many files looked several times shorter than it was."""
        c = self.__dict__.get('_mmodel')
        if c and time.time() - c[0] < 60: return c[1]
        rows = []
        try:
            for ln in _merge_speed_log().read_text(encoding='utf-8').splitlines()[-400:]:
                try:
                    x = json.loads(ln)
                    if float(x.get('secs', 0)) > 1 and int(x.get('bytes', 0)) > 0 and x.get('t'): rows.append(x)
                except Exception: pass
        except Exception: pass
        rows.sort(key=lambda x: float(x['t']))
        def med(L, d):
            L = sorted(L); return L[len(L) // 2] if L else d
        def grp(ssd, enc):
            return [x for x in rows if (x.get('mode') == 'encode') == enc and bool(x.get('ssd')) == ssd]
        M = {'n': len(rows)}
        for ssd in (False, True):
            for enc in (False, True):
                G = grp(ssd, enc)[-10:]
                M[('enc' if enc else 'copy') + ('_ssd' if ssd else '')] = med([x['bytes'] / x['secs'] for x in G], (3e6 if enc else (250e6 if ssd else 25e6)))
        gaps = []
        for a, b in zip(rows, rows[1:]):
            g = float(b['t']) - float(a['t']) - float(b['secs'])
            if 0 <= g < 900: gaps.append(g)                      # both finished inside one busy stretch of the queue
        M['over'] = med(gaps[-15:], 20.0); M['ngap'] = len(gaps[-15:])
        self.__dict__['_mmodel'] = (time.time(), M)
        return M

    def _merge_estimates_cached(self, max_age):
        """TK_V0.8.34.022 _merge_estimates 要看每個排隊資料夾裡的 FLV（可能在 E／I）：畫面執行緒用上次的，背景更新."""
        c = self.__dict__.setdefault('_mest_c', {'t': 0, 'v': {'items': []}, 'run': False})
        if time.time() - c['t'] > max_age and not c['run']:
            c['run'] = True
            def _w():
                try: c['v'] = self._merge_estimates()
                except Exception: pass
                finally: c['t'] = time.time(); c['run'] = False
            threading.Thread(target=_w, name='TikLiveMergeEst', daemon=True).start()
        return c['v']

    def _merge_estimates(self):
        """The conversion queue with per-file finish estimates. Speed = mix of what this computer did before (log)
        and how fast the current file is going right now. V0.6.65 + the real time per file besides FFmpeg (_merge_model)."""
        q = _merge_queue(); cur = dict(q.get('cur') or {}); now = time.time()
        hist = self._merge_speeds()
        MM = self._merge_model()
        try: ssd_now = bool(self._ssd_root())
        except Exception: ssd_now = False
        base_copy = MM['copy_ssd'] if ssd_now else MM['copy']
        base_enc = MM['enc_ssd'] if ssd_now else MM['enc']
        over = float(MM.get('over') or 20.0)
        items = []; t = now
        gov = _IoGovernor.get()
        split = _mq_split_on(); tl = {}                                         # V1.1.41 每條各自的時間線（快的兩條、慢的一條、I 一條）
        for sl, (ak, ck) in _MQ_KEYS.items():
            cur = dict(q.get(ck) or {})
            if not (cur and q.get(ak)): continue
            total = max(1, int(cur.get('bytes') or 1)); el = max(0.0, now - float(cur.get('t0') or now))
            try: out = Path(cur['out']).stat().st_size if cur.get('out') and Path(cur['out']).exists() else 0
            except Exception: out = 0
            base = base_enc if cur.get('mode') == 'encode' else base_copy
            est_total = total / base
            if el > 20 and out > 0 and cur.get('mode') != 'encode':
                obs = total / (out / el) * 1.15                     # + the final "move index to the front" pass
                w = min(0.8, el / 180.0); est_total = w * obs + (1 - w) * est_total
            est_total = max(est_total, el + 3)
            left = est_total - el; pct = max(0.0, min(99.0, el / est_total * 100))
            if el > 60 and out > 0 and cur.get('mode') != 'encode':           # V0.6.65 today's load: the file converting now says how fast the next ones go
                w = min(0.6, el / 600.0); base_copy = w * (out / el) + (1 - w) * base_copy
            items.append({'folder': Path(cur.get('folder', '')).name, 'user': cur.get('user', ''), 'bytes': total, 'state': 'active', 'mode': cur.get('mode', ''), 'enc': cur.get('enc', ''),
                          'pct': round(pct, 1), 'elapsed': round(el), 'left': round(left), 'finish': round(now + left), 'paused': bool(gov.paused), 'slot': sl})
            tl[sl] = now + left
        try: p2 = self._mq_apply_prio()
        except Exception: p2 = []
        prl = [x for x in _merge_order(q) if Path(x).name in p2]
        for f in _merge_order(q):
            fo = Path(f)
            try: b = sum(x.stat().st_size for x in fo.glob('*.flv'))
            except Exception: b = 0
            try: rate = base_copy if self._is_ssd_path(f) == ssd_now else (MM['copy_ssd'] if self._is_ssd_path(f) else MM['copy'])
            except Exception: rate = base_copy
            c = _merge_class(f); cl = _mq_cls_get(f)
            dur = (b / max(1e6, base_enc) if cl == 'encode' else b / max(1e6, rate)) + over
            sls = _mq_class_slots(c)
            sl = min(sls, key=lambda x: tl.get(x, now))                             # 快的兩條：哪條先空就排哪條
            t0_ = max(now, tl.get(sl, now)); tl[sl] = t0_ + dur
            m = re.match(r'session_(\d+)_(.+?)_\d{8}', fo.name)
            items.append({'folder': fo.name, 'user': m.group(2) if m else fo.parent.name, 'bytes': b, 'state': 'wait', 'mode': '', 'cls': cl, 'slot': sl if split else '',
                          'left': round(t0_ + dur - now), 'finish': round(t0_ + dur), 'dur': round(dur),
                          'prio': (p2.index(fo.name) + 1) if fo.name in p2 and f in prl else 0, 'old': not _merge_alive(q, f)})
        t = max([now] + list(tl.values()))
        lane = self._mq_lane_obj(); fl = []                                    # V0.6.66 files still to be copied HDD → SSD: listed (and pickable) too
        if lane is not None:
            try:
                with lane.cv: fl = list(lane.fetch)
            except Exception: fl = []
        lrate = max(20e6, float(getattr(lane, 'speed', 0) or 0) or 60e6) if lane is not None else 60e6
        for f in fl[:60]:
            fo = Path(f)
            try: b = sum(x.stat().st_size for x in fo.glob('*.flv'))
            except Exception: b = 0
            dur = b / lrate + b / max(1e6, base_copy) + over
            m = re.match(r'session_(\d+)_(.+?)_\d{8}', fo.name)
            items.append({'folder': fo.name, 'user': m.group(2) if m else fo.parent.name, 'bytes': b, 'state': 'fetch', 'mode': '',
                          'left': round(t + dur - now), 'finish': round(t + dur), 'dur': round(dur), 'prio': (p2.index(fo.name) + 1) if fo.name in p2 else 0, 'old': False})
            t += dur
        ls = dict(q.get('last_start') or {})
        if ls.get('name'):
            m = re.match(r'session_(\d+)_(.+?)_\d{8}', ls['name']); u = m.group(2) if m else ''
            ls['who'] = (getattr(self, 'streamer_names', {}) or {}).get(u, u) or ls['name']
        return {'items': items, 'all_left': round(max(0.0, t - now)), 'all_finish': round(t), 'speed': round(base_copy), 'speed_enc': round(base_enc), 'split': split,
                'samples': sum(len(v) for v in hist.values()), 'over': round(over), 'ngap': MM.get('ngap', 0), 'last': ls or None}

    def _merge_prio(self, name):
        """V0.6.63 點一下＝排進優先（1、2、3…），再點一下＝取消（後面的號碼往前補）。name = folder name shown in the queue.
        V0.6.66 also works for files still waiting to be copied HDD → SSD; the pick follows the file into the conversion queue."""
        q = _merge_queue(); name = str(name or '')
        if name not in self._mq_pending_names(): return {'ok': False, 'message': '這部已經開始轉或轉好了'}
        f = next((x for x in list(q.get('waiting') or []) if Path(x).name == name), None)
        if f and not _merge_alive(q, f): return {'ok': False, 'message': '剛更新：這部正在交給新版排隊，大約 15 秒後就能調'}
        if 'prio2' not in q: q['prio2'] = [Path(x).name for x in list(q.get('prio') or [])]
        p2 = list(q.get('prio2') or [])
        if name in p2: p2.remove(name); on = False
        else: p2.append(name); on = True
        q['prio2'] = p2; p2 = self._mq_apply_prio()
        try: self._wd_log(f'轉檔排隊：{"⬆ 插隊" if on else "取消插隊"} {name} → 目前優先順序 {", ".join(p2) or "（無）"}')
        except Exception: pass
        return {'ok': True, 'on': on, 'prio': p2}

    def _store_children(self, root, ext, group):
        root = Path(root); kids = []; grp = {}
        try: entries = list(os.scandir(root))
        except Exception: return {'path': str(root), 'size': 0, 'n': 0, 'kids': []}
        for e in entries:
            try:
                if e.is_dir(follow_symlinks=False): sz, n = self._dir_size(e.path, ext)
                else:
                    sz, n = e.stat().st_size, 1
                    if ext is not None:
                        x = os.path.splitext(e.name)[1].lower(); ext[x] = ext.get(x, [0, 0]); ext[x][0] += sz; ext[x][1] += 1
                m = re.match(r'^(.+?)_\d{8}_\d{6}', e.name) if group and not e.is_dir(follow_symlinks=False) else None
                if m:                                              # library: 暱稱_開播時間.mp4 -> one tile per streamer
                    g = grp.setdefault(m.group(1), {'name': m.group(1), 'label': '', 'size': 0, 'n': 0, 'dir': False, 'who': True}); g['size'] += sz; g['n'] += n
                else: kids.append({'name': e.name, 'label': self._STORE_NAMES.get(e.name, ''), 'size': sz, 'n': n, 'dir': e.is_dir(follow_symlinks=False)})
            except Exception: pass
        kids += list(grp.values())
        kids.sort(key=lambda k: -k['size'])
        tot = sum(k['size'] for k in kids); n = sum(k['n'] for k in kids)
        if len(kids) > 40:                                         # keep the phone's data small
            rest = kids[39:]; kids = kids[:39] + [{'name': f'其他 {len(rest)} 項', 'label': '', 'size': sum(k['size'] for k in rest), 'n': sum(k['n'] for k in rest), 'dir': False, 'rest': True}]
        return {'path': str(root), 'size': tot, 'n': n, 'kids': kids}

    def _orph_marks(self):
        c = self.__dict__.get('_orph_mc')
        if c is None:
            try: c = json.loads(self._orph_marks_path().read_text(encoding='utf-8'))
            except Exception: c = _json_rescue(self._orph_marks_path()) or {}  # TK_V1.0.18
            if not isinstance(c, dict): c = {}
            self._orph_mc = c
        return c

    def _orph_list(self, days, fresh):
        try: days = max(0, min(365, int(days or 14)))
        except Exception: days = 14
        D = self._old_info(fresh); M = self._orph_marks(); ids = self.__dict__.get('_old_ids') or {}; out = []
        import hashlib
        try:                                                                    # 影片庫重整已經收進 ALL_JSON\_未登記 的（認不出是誰、沒有場次資料）也算
            ur = Path(self._lib_root()) / self.LIB_V2_JSON / '_未登記'; now0 = time.time(); ex = []
            if ur.is_dir():
                for dp, dn, fn in os.walk(ur):
                    for nm in fn:
                        if not nm.lower().endswith('.mp4'): continue
                        fp = os.path.join(dp, nm)
                        try: stt = os.stat(fp)
                        except Exception: continue
                        age = int((now0 - stt.st_mtime) // 86400)
                        if age < days: continue
                        fid = hashlib.md5(fp.replace('\\', '/').lower().encode('utf-8')).hexdigest()[:16]; ids[fid] = fp
                        rel = os.path.relpath(dp, str(Path(self._lib_root())))
                        m_ = re.match(r'^(.+?)_\d{8}_\d{6}', nm)
                        ex.append({'id': fid, 'name': nm, 'dir': rel.replace('\\', '/'), 'size': int(stt.st_size), 'k': 'mp4', 'mt': int(stt.st_mtime), 'age': age, 'sid': 0, 'why': 'nojson', 'tidy': None,
                                   'pv': 0, '_nick': m_.group(1) if m_ else ''})
            self._old_ids = ids
        except Exception: ex = []
        for f in ex:
            mk = M.get(str(ids.get(f['id']) or '').replace('\\', '/').lower()); info = self._old_pv_info(f['id'])
            out.append(dict(f, nick=f.pop('_nick', ''), u='', mark=(mk or {}).get('v'), pvs=info.get('state'), pvn=info.get('n', 0), dur=info.get('dur') or 0))
        for g in D.get('groups') or []:
            for f in g.get('files') or []:
                if f.get('k') != 'mp4' or f.get('why') != 'nojson' or int(f.get('age') or 0) < days: continue
                pth = str(ids.get(f['id']) or ''); mk = M.get(pth.replace('\\', '/').lower())
                info = self._old_pv_info(f['id'])
                out.append(dict(f, nick=g.get('name') or '', u=g.get('u') or '', mark=(mk or {}).get('v'), pvs=info.get('state'), pvn=info.get('n', 0), dur=info.get('dur') or 0))
        return {'ok': True, 'days': days, 'rows': out, 't': D.get('t'), 'root': D.get('root')}

    def _orph_mark(self, fid, v):
        p = (self.__dict__.get('_old_ids') or {}).get(str(fid))
        if not p: return {'ok': False, 'message': '找不到這個檔案（重新整理）'}
        M = self._orph_marks(); k = str(p).replace('\\', '/').lower()
        if v in (None, '', 0, '0'): M.pop(k, None)
        else:
            try: vv = int(v)
            except Exception: return {'ok': False, 'message': '只能標 −2／+2'}
            if vv not in (-2, 2): return {'ok': False, 'message': '只能標 −2／+2'}
            M[k] = {'v': vv, 't': round(time.time())}
        try:
            pp = self._orph_marks_path(); pp.parent.mkdir(parents=True, exist_ok=True); t_ = pp.with_suffix('.tmp'); t_.write_text(json.dumps(M, ensure_ascii=False), encoding='utf-8'); os.replace(t_, pp)
        except Exception as ex: return {'ok': False, 'message': f'存不起來：{ex}'}
        return {'ok': True}

    def _orph_move(self, fids):
        """標 −2 的移到影片庫「_冗餘暫放」（同一顆硬碟＝改名，很快；不刪，確定不要再自己刪那個資料夾）."""
        st = self.__dict__.setdefault('_orphmv', {'running': False})
        if st.get('running'): return {'ok': False, 'message': '上一批還在移'}
        ids = self.__dict__.get('_old_ids') or {}; M = self._orph_marks(); root = Path(self._lib_root()); dst0 = root / '_冗餘暫放'
        todo = [str(ids[f]) for f in fids if f in ids and (M.get(str(ids[f]).replace('\\', '/').lower()) or {}).get('v') == -2]
        try:                                                                    # TK_V0.9.76 正在初剪（排隊／輸出中）的冗餘檔先不搬
            es_ = self._edit_state()
            with es_['lock']: busy_ = {str(j.get('src') or '') for j in es_['q']}
            busy_.add(str((es_.get('cur') or {}).get('src') or ''))
            todo = [x for x in todo if x not in busy_]
        except Exception: pass
        if not todo: return {'ok': False, 'message': '沒有標 −2 的檔案'}
        st.update(running=True, msg=f'移動中 0/{len(todo)}', ok=0, fail=[])
        def wk():
            try:
                for i, pth in enumerate(todo):
                    try:
                        src = Path(pth)
                        try: rel = src.relative_to(root)
                        except Exception: rel = Path(src.name)
                        dst = dst0 / rel; dst.parent.mkdir(parents=True, exist_ok=True)
                        if dst.exists(): dst = dst.with_name(dst.stem + f'_{int(time.time())}' + dst.suffix)
                        os.replace(str(src), str(dst)); st['ok'] += 1
                        M.pop(pth.replace('\\', '/').lower(), None)
                        try: (dst0 / '_移動紀錄.txt').open('a', encoding='utf-8').write(f'{time.strftime("%Y-%m-%d %H:%M:%S")}\t{src}\t{dst}\n')
                        except Exception: pass
                    except Exception as ex: st['fail'].append(f'{Path(pth).name}：{ex}')
                    st['msg'] = f'移動中 {i + 1}/{len(todo)}'
                try:
                    pp = self._orph_marks_path(); t_ = pp.with_suffix('.tmp'); t_.write_text(json.dumps(M, ensure_ascii=False), encoding='utf-8'); os.replace(t_, pp)
                except Exception: pass
                self._old_last = None
                st['msg'] = f'完成：移了 {st["ok"]} 個到「_冗餘暫放」' + (f'，{len(st["fail"])} 個沒移成（{st["fail"][0]}）' if st['fail'] else '')
                try: self._wd_log('冗餘檔：' + st['msg'])
                except Exception: pass
            finally: st['running'] = False
        threading.Thread(target=wk, name='TikLiveOrphMove', daemon=True).start()
        return {'ok': True, 'message': f'開始移 {len(todo)} 個'}

    def _orph_hold_scan(self):
        d = self._orph_hold_dir(); F = []
        if not d.is_dir(): return d, F
        for dp, dn, fn in os.walk(str(d), followlinks=False):
            for n in fn:
                if n == '_移動紀錄.txt': continue
                p = Path(dp) / n
                try:
                    if p.is_symlink(): continue
                    F.append((p, p.stat().st_size))
                except Exception: pass
        return d, F

    def _orph_hold_info(self):
        """TK_V1.0.20 「_冗餘暫放」裡有多少（背景讀）。sig＝個數:大小，刪的時候要跟你看到的一樣才刪."""
        d, F = self._orph_hold_scan(); n = len(F); b = sum(x[1] for x in F)
        st = dict(self.__dict__.get('_orphpg') or {})
        return {'ok': True, 'dir': str(d), 'n': n, 'bytes': b, 'sig': f'{n}:{b}', 'pg': st}

    def _orph_hold_purge(self, sig):
        """TK_V1.0.20 永久刪除「_冗餘暫放」裡的檔（你按了 3 次確認）。內容跟你看到的不一樣（又移進新的）就不刪、請重新看一次。背景一個一個刪、不搶硬碟."""
        st = self.__dict__.setdefault('_orphpg', {'running': False})
        if st.get('running'): return {'ok': False, 'message': '上一次還在刪'}
        d, F = self._orph_hold_scan(); n = len(F); b = sum(x[1] for x in F)
        if f'{n}:{b}' != str(sig): return {'ok': False, 'message': f'暫放區的內容變了（現在 {n} 個、{b / 1e9:.1f} GB），重新看一次再刪'}
        if not n: return {'ok': False, 'message': '暫放區是空的'}
        if d.name != '_冗餘暫放': return {'ok': False, 'message': '資料夾不對，不刪'}
        st.update(running=True, done=0, n=n, freed=0, fail=[], msg=f'刪除中 0/{n}')
        def wk():
            try:
                for i, (p, sz) in enumerate(F):
                    try: p.unlink(); st['done'] += 1; st['freed'] += sz
                    except Exception as ex: st['fail'].append(f'{p.name}：{ex}')
                    st['msg'] = f'刪除中 {i + 1}/{n}'; time.sleep(0.02)
                for dp, dn, fn in sorted(os.walk(str(d)), key=lambda x: -len(x[0])):
                    if Path(dp) != d and not os.listdir(dp):
                        try: os.rmdir(dp)
                        except Exception: pass
                try: (d / '_移動紀錄.txt').open('a', encoding='utf-8').write(f'{time.strftime("%Y-%m-%d %H:%M:%S")}\t（永久刪除 {st["done"]} 個、{st["freed"] / 1e9:.1f} GB）\n')
                except Exception: pass
                st['msg'] = f'完成：永久刪除 {st["done"]} 個、空出 {st["freed"] / 1e9:.1f} GB' + (f'；{len(st["fail"])} 個沒刪成（{st["fail"][0]}）' if st['fail'] else '')
                try: self._wd_log('冗餘暫放：' + st['msg'])
                except Exception: pass
            finally: st['running'] = False
        threading.Thread(target=wk, name='TikLiveOrphPurge', daemon=True).start()
        return {'ok': True, 'message': f'開始永久刪除 {n} 個（{b / 1e9:.1f} GB）'}

    def _store_media_scan(self):
        """Worker thread. Videos (MP4) and recordings (M4A) of the library: the old files that are not in a category folder yet,
        each category folder, and every streamer (from the file name 暱稱_開播時間, or the session folder's account)."""
        root = Path(self._lib_root()); cats = self._cats(); byf = {c['folder'].lower(): c for c in cats}
        names = dict(getattr(self, 'streamer_names', {}) or {})
        tot = {'mp4': [0, 0], 'm4a': [0, 0], 'flv': [0, 0]}; old = [0, 0]; catsz = {c['id']: [0, 0] for c in cats}; who = {}; olds = []
        def kind(n):
            x = os.path.splitext(n)[1].lower()
            return 'mp4' if x in ('.mp4', '.m4v') else 'm4a' if x in ('.m4a', '.mp3') else 'flv' if x == '.flv' else None
        now_ = time.time(); oage = {3: [0, 0], 5: [0, 0], 14: [0, 0]}
        def add(path, size, k, nm, cat, mt=0):
            tot[k][0] += size; tot[k][1] += 1
            if cat is None:
                old[0] += size; old[1] += 1
                if len(olds) < 8000: olds.append((path, size, k, nm, mt))           # TK_V0.9.55 點開「舊的」那一格用
                if k != 'flv' and mt:                                           # TK_V0.9.59 幾天沒動過（等轉檔的 FLV 不算）
                    for dd_ in (3, 5, 14):
                        if now_ - mt >= dd_ * 86400: oage[dd_][0] += size; oage[dd_][1] += 1
            elif cat is not False: catsz[cat['id']][0] += size; catsz[cat['id']][1] += 1
            w = who.setdefault(nm or '（不明）', {'name': nm or '（不明）', 'mp4': 0, 'mp4n': 0, 'm4a': 0, 'm4an': 0, 'flv': 0, 'old': 0, 'cats': []})
            if k == 'flv': w['flv'] += size
            else: w[k] += size; w[k + 'n'] += 1
            if cat is None: w['old'] += size
            elif cat is not False and cat['name'] not in w['cats']: w['cats'].append(cat['name'])
        def nick_of(fname):
            m = re.match(r'^(.+?)_\d{8}_\d{6}', fname); return m.group(1) if m else ''
        def walk(d, cat, owner=''):
            try: it = list(os.scandir(d))
            except Exception: return
            for e in it:
                try:
                    if e.is_dir(follow_symlinks=False):
                        m = re.match(r'session_\d+_(.+?)_\d{8}', e.name)
                        walk(e.path, cat, names.get(m.group(1), m.group(1)) if m else owner)
                    else:
                        k = kind(e.name)
                        if k: st_ = e.stat(); add(e.path, st_.st_size, k, owner or nick_of(e.name), cat, st_.st_mtime)
                except Exception: pass
        try: top = list(os.scandir(root))
        except Exception: top = []
        for e in top:
            try:
                if e.is_dir(follow_symlinks=False):
                    if e.name in ('_JSON', '_web_dvr', '_beta_dvr', self.SNAP_LIB, self.CLIP_LIB, self.SPLIT_LIB, self.EDIT_LIB, self.JH_LIB) or e.name.startswith('_整理') or e.name in ('_冗餘暫放', self.PHR_DIR): continue   # TK_V0.9.60 冗餘暫放不算「舊的」
                    if e.name in ('ALL_M4A', 'ALL_JSON', 'FLV轉檔失敗'): walk(e.path, False, ''); continue      # V0.6.06 new fixed folders (not 「舊」)
                    c = byf.get(e.name.lower())
                    walk(e.path, c, '' if c or e.name == '_未登記' else names.get(e.name, e.name))
                else:
                    k = kind(e.name)
                    if k: st_ = e.stat(); add(e.path, st_.st_size, k, nick_of(e.name), None, st_.st_mtime)
            except Exception: pass
        for ar in self._audio_roots():                                 # recordings not moved into the library yet (old Package folders)
            try:
                if ar.exists() and not str(ar.resolve()).lower().startswith(str(root.resolve()).lower()): walk(ar, None, '')
            except Exception: pass
        self._old_last = {'t': time.time(), 'files': olds}
        return {'t': time.time(), 'root': str(root), 'mp4': tot['mp4'], 'm4a': tot['m4a'], 'flv': tot['flv'], 'old': old, 'old_age': {str(k_): v_ for k_, v_ in oage.items()},
                'cats': [dict(name=c['name'], folder=c['folder'], color=c['color'], bytes=catsz[c['id']][0], n=catsz[c['id']][1]) for c in cats],
                'who': sorted(who.values(), key=lambda w: -(w['mp4'] + w['m4a'] + w['flv']))}

    def _store_scan(self):
        pf = _PerfInfo.get()
        if pf.store_busy: return
        pf.store_busy = True
        def work():
            _io_background(True)
            try:
                core = _core_module(); data_root = Path(getattr(core, 'DATA_ROOT', PACKAGE_DIR.parent)) if core else PACKAGE_DIR.parent
                out = {'prog': self._store_children(PACKAGE_ROOT), 'same': str(Path(data_root).resolve()).lower() == str(Path(PACKAGE_ROOT).resolve()).lower()}
                if not out['same']: out['data'] = self._store_children(data_root)
                out['pkg'] = self._store_children(PACKAGE_DIR)
                ext = {}; vr = self.video_root(); out['lib'] = self._store_children(vr, ext, group=True); out['lib']['ext'] = {k: v for k, v in sorted(ext.items(), key=lambda kv: -kv[1][0])[:10]}
                try: out['media'] = self._store_media_scan()          # V0.6.03 MP4 / M4A, old vs category folders, per streamer
                except Exception as ex: out['media'] = {'error': str(ex)}
                out['t'] = time.time(); pf.store = out
            except Exception as ex:
                pf.store = {'error': str(ex), 't': time.time()}
            finally:
                pf.store_busy = False; _io_background(False)
        threading.Thread(target=work, name='TikLiveStoreScan', daemon=True).start()

    def _disk_health(self):
        _sp, out = self._disk_helper_paths(); c = self.__dict__.get('_dh_cache')
        try: mt = out.stat().st_mtime
        except Exception: return {}
        if c and c[0] == mt: return c[1]
        try: d = json.loads(out.read_text(encoding='utf-8-sig') or '{}')
        except Exception: d = {}
        disks = d.get('disks') or []; disks = disks if isinstance(disks, list) else [disks]
        z = d.get('zones') or []; z = z if isinstance(z, list) else [z]
        res = {'t': mt, 'zones': z, 'disks': {int(x.get('n')): x for x in disks if isinstance(x, dict) and x.get('n') is not None}}
        self._dh_cache = (mt, res); return res

    def _disk_alerts(self):
        """TK_V1.0.33 硬碟健康警示（只讀小工具每分鐘寫的檔）：健康不是 Healthy、溫度 ≥55°C、讀寫錯誤比第一次記到的多了.
        基準存 _DB_SSD/disk_err_base.json（每顆第一次看到的讀／寫錯誤數）。回傳 [{n, name, why, lv}]."""
        try: self._dhh_write()
        except Exception: pass
        h = self._disk_health()
        if not h or time.time() - float(h.get('t') or 0) > 900: return []
        bp = Path(PACKAGE_ROOT) / '_DB_SSD' / 'disk_err_base.json'
        B = self.__dict__.get('_deb')
        if B is None:
            try: B = json.loads(bp.read_text(encoding='utf-8'))
            except Exception: B = {}
            self._deb = B
        out = []; chg = False
        for n, x in (h.get('disks') or {}).items():
            nm = str(x.get('name') or f'磁碟 {n}'); key = f'{n}|{nm}'; why = []; lv = 'warn'
            hs = str(x.get('health') or '')
            if hs and hs.lower() not in ('healthy', '0'): why.append(f'Windows 說健康狀態是「{hs}」'); lv = 'bad'
            try:
                t = float(x.get('temp') or 0)
                if t >= 60: why.append(f'溫度 {t:.0f}°C'); lv = 'bad'
                elif t >= 55: why.append(f'溫度 {t:.0f}°C')
            except Exception: pass
            try:
                re_, we_ = int(x.get('rerr') or 0), int(x.get('werr') or 0)
                if key not in B: B[key] = {'r': re_, 'w': we_, 't': time.time()}; chg = True
                b0 = B[key]
                if re_ > int(b0.get('r') or 0) or we_ > int(b0.get('w') or 0):
                    why.append(f"讀寫錯誤增加（讀 {b0.get('r')}→{re_}、寫 {b0.get('w')}→{we_}，從 {datetime.fromtimestamp(float(b0.get('t') or 0)).strftime('%m/%d')} 起）")
            except Exception: pass
            if why: out.append({'n': n, 'name': nm, 'why': '、'.join(why), 'lv': lv})
        if chg:
            try: bp.parent.mkdir(parents=True, exist_ok=True); t_ = bp.with_suffix('.tmp'); t_.write_text(json.dumps(B, ensure_ascii=False), encoding='utf-8'); os.replace(str(t_), str(bp))
            except Exception: pass
        return out

    def _disk_helper_state(self):
        h = self._disk_health(); fresh = bool(h) and time.time() - h.get('t', 0) < 300
        if fresh and not self.__dict__.get('_dh_script_ok'):            # an older helper script: the task runs the file, so updating it is enough
            try:
                sp, _o = self._disk_helper_paths(); want = self._disk_helper_script()
                if sp.read_text(encoding='utf-8-sig') != want: sp.write_text(want, encoding='utf-8-sig')
                self._dh_script_ok = True
            except Exception: pass
        temps = sum(1 for x in (h.get('disks') or {}).values() if x.get('temp')) if h else 0
        return {'on': fresh, 't': h.get('t') if h else None, 'n': len(h.get('disks') or {}) if h else 0, 'temps': temps, 'nt': os.name == 'nt'}

    def _disk_helper_script(self):
        _sp, out = self._disk_helper_paths(); o = str(out).replace("'", "''")
        return ("$ErrorActionPreference='SilentlyContinue'\r\n$o=@()\r\n"
                "foreach($d in Get-PhysicalDisk){$r=Get-StorageReliabilityCounter -PhysicalDisk $d\r\n"
                "$o+=[pscustomobject]@{n=[int]$d.DeviceId;name=[string]$d.FriendlyName;temp=$r.Temperature;tmax=$r.TemperatureMax;wear=$r.Wear;"
                "poh=$r.PowerOnHours;rerr=$r.ReadErrorsTotal;werr=$r.WriteErrorsTotal;health=[string]$d.HealthStatus}}\r\n"
                "$z=@();try{Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature|%{$z+=[math]::Round($_.CurrentTemperature/10-273.15,1)}}catch{}\r\n"   # V0.6.03 ACPI 溫度區（CPU／主機板附近）
                f"@{{t=[DateTimeOffset]::UtcNow.ToUnixTimeSeconds();disks=$o;zones=$z}}|ConvertTo-Json -Depth 3|Set-Content -Encoding UTF8 -Path '{o}'\r\n")

    def _disk_helper_install(self, enable):
        """Create (or remove) the scheduled task. Windows shows its 「使用者帳戶控制」 question once on this computer."""
        if os.name != 'nt': return False, '只有 Windows 才能用'
        sp, out = self._disk_helper_paths(); task = self.DISK_TASK
        if enable:
            sp.parent.mkdir(parents=True, exist_ok=True); out.parent.mkdir(parents=True, exist_ok=True)
            sp.write_text(self._disk_helper_script(), encoding='utf-8-sig')
            tr = f'powershell.exe -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File \\\"{sp}\\\"'
            cmd = f'/c schtasks /Create /TN {task} /SC MINUTE /MO 1 /RU SYSTEM /RL HIGHEST /TR "{tr}" /F & schtasks /Run /TN {task}'
        else:
            cmd = f'/c schtasks /Delete /TN {task} /F'
        try:
            r = ctypes.windll.shell32.ShellExecuteW(None, 'runas', 'cmd.exe', cmd, None, 0)
        except Exception as ex: return False, str(ex)
        if int(r) <= 32: return False, '沒有取得管理員同意（在 Windows 的詢問視窗按「是」才會啟用）'
        if not enable:
            try: out.unlink()
            except Exception: pass
        self._wd_log(f'硬碟溫度小工具：{"啟用" if enable else "停用"}')
        return True, ''

    def _disk_hist_write(self):
        """一行：{t, d:{'C:':[已用 bytes, 總共 bytes], 'E:':[...]}}；一天 144 行，很小."""
        try:
            keys = self._local_drives()                                         # V1.1.08 後來才插上的硬碟（R）也記
            out = {}
            for k in keys:
                try: u = shutil.disk_usage(str(k) + '\\'); out[str(k).upper()] = [int(u.used), int(u.total)]
                except Exception: pass
            if not out: return
            row = {'t': round(time.time()), 'd': out}
            try: row['x'] = self._disk_hist_ex(list(out), fresh=True)            # TK_V0.8.34.040 這一刻「已轉出／+1、+2 待轉出」各多少（曲線扣掉用）
            except Exception: pass
            try: bb_ = self._disk_hist_buf(fresh=True); row['b2'] = {k: v[0] for k, v in bb_.items()}; row['o2'] = {k: v[2] for k, v in bb_.items() if len(v) > 2}; row['t2'] = {k: v[3] for k, v in bb_.items() if len(v) > 3}   # TK_V0.9.61 這一刻的系統檔案（舊的 'b' 是 +2＋YouTube 的緩衝，不再用）
            except Exception: pass
            p = self._disk_hist_path(); p.parent.mkdir(parents=True, exist_ok=True)
            with open(p, 'a', encoding='utf-8') as fh: fh.write(json.dumps(row) + '\n')
        except Exception: pass

    def _disk_hist_ex(self, drives, fresh):
        """TK_V0.8.34.040 {槽: [TIKTOK LIVE OUTPUT 資料夾大小, +1／+2 還在影片庫的 MP4 大小]}（背景執行緒用；10 分鐘快取）."""
        c = self.__dict__.get('_dhx_c')
        if c and not fresh and time.time() - c[0] < 600: return c[1]
        _io_background(True)
        try:
            res = {}
            for k in drives:
                k = str(k).upper(); tot = 0
                root = Path(k + os.sep) / 'TIKTOK LIVE OUTPUT'
                try:
                    if root.is_dir():
                        for dp, _dn, fn in os.walk(root):
                            for f in fn:
                                try: tot += os.stat(os.path.join(dp, f)).st_size
                                except Exception: pass
                except Exception: pass
                res[k] = [tot, 0]
            try:                                                                # +1／+2（要轉出的）還在影片庫的 MP4
                notes = self._snote_all(); lroot = Path(self._lib_root()); ld = (lroot.drive or '').upper()
                want = {int(sid) for sid, n in notes.items() if isinstance(n, dict) and n.get('lv') is not None and int(n['lv']) > 0}
                if want and ld in res:
                    pend = 0
                    for sid, kinds in self._lib_index().items():
                        if int(sid) not in want: continue
                        for _f, pl in kinds.get('video', []):
                            for x in _plist(pl.get('parts')):
                                n_ = x.get('file')
                                if not n_ or not str(n_).lower().endswith('.mp4'): continue
                                try: pend += (lroot / n_).stat().st_size
                                except Exception: pass
                    res[ld][1] = pend
            except Exception: pass
        finally:
            try: _io_background(False)
            except Exception: pass
        self._dhx_c = (time.time(), res)
        return res

    def _orph_files(self, days):
        """[(id, path, size)]：放超過 days 天、沒有場次紀錄的 MP4（跟 _orph_bytes 同一套判斷，很快），順便登記到 _old_ids."""
        import hashlib
        L = self.__dict__.get('_old_last')
        if not L: return []
        lroot = Path(self._lib_root()); rs = str(lroot).replace('\\', '/').rstrip('/').lower() + '/'; now = time.time(); lim = days * 86400
        self._orph_bytes(days); ref = (self.__dict__.get('_orph_ref_c') or (0, set()))[1]; ids = self.__dict__.setdefault('_old_ids', {}); out = []
        def add(fp, sz):
            fid = hashlib.md5(str(fp).replace('\\', '/').lower().encode('utf-8')).hexdigest()[:16]; ids[fid] = str(fp); out.append((fid, str(fp), int(sz)))
        for x in L.get('files') or []:
            if len(x) < 5 or x[2] != 'mp4' or not x[4] or now - x[4] < lim: continue
            pl = str(x[0]).replace('\\', '/').lower()
            if pl.startswith(rs) and pl[len(rs):] not in ref: add(x[0], x[1])
        try:
            ur = lroot / self.LIB_V2_JSON / '_未登記'
            if ur.is_dir():
                for dp, dn, fn in os.walk(ur):
                    for nm in fn:
                        if nm.lower().endswith('.mp4'):
                            fp = os.path.join(dp, nm)
                            try: st_ = os.stat(fp)
                            except Exception: continue
                            if now - st_.st_mtime >= lim: add(fp, st_.st_size)
        except Exception: pass
        return out

    def _orph_pv_tick(self):
        """TK_V0.9.62 每分鐘：冗餘檔（14 天以上、沒有場次紀錄的 MP4）的每 10 秒一格預覽在背景一部一部先做好（電腦忙時先等；一次只做一部）."""
        if getattr(self, '_handoff', False): return
        S = self._old_pv_state()
        if S.get('running') and S.get('q'): return
        a = self.__dict__.setdefault('_orphpv', {'t': 0})
        if time.time() - float(a.get('t') or 0) < 300: return
        a['t'] = time.time()
        try:
            if self._busy_guard()[0]: return
        except Exception: pass
        def wk():
            try:
                if not self.__dict__.get('_old_last'): self._store_media_scan()
                F = sorted(self._orph_files(14), key=lambda x: -x[2]); n = 0
                for fid, fp, sz in F:
                    if (self._old_pv_dir(fid) / 'done.json').exists(): continue
                    J = S['jobs'].get(fid) or {}
                    if J.get('state') == 'fail' and time.time() - float(J.get('t') or 0) < 86400: continue
                    if fid in S['q'] or S.get('cur') == fid: continue
                    S['jobs'][fid] = {'state': 'wait', 'done': 0, 'dur': 0, 'path': fp, 't': time.time(), 'msg': '背景排隊（冗餘檔）', 'bg': True}; S['q'].append(fid); n += 1
                a['left'] = len([1 for fid, fp, sz in F if not (self._old_pv_dir(fid) / 'done.json').exists()]); a['all'] = len(F)
                if n and not S['running']:
                    S['running'] = True; threading.Thread(target=self._old_pv_worker, name='TikLiveOldPv', daemon=True).start()
            except Exception: pass
        threading.Thread(target=wk, name='TikLiveOrphPvScan', daemon=True).start()

    def _orph_bytes(self, days):
        """{槽: bytes}：放超過 days 天、沒有場次紀錄的 MP4（用上次影片庫掃描的結果＋ALL_JSON\\_未登記；不做影片庫重整掃描，很快）. 還沒掃描過＝None."""
        L = self.__dict__.get('_old_last')
        if not L: return None
        lroot = Path(self._lib_root()); rs = str(lroot).replace('\\', '/').rstrip('/').lower() + '/'; now = time.time(); lim = days * 86400
        c = self.__dict__.get('_orph_ref_c')
        if not c or now - c[0] > 600:
            ref = set()
            try:
                for sid, kinds in self._lib_index().items():
                    for kind, lst in kinds.items():
                        for jf, p in lst:
                            for rel in [x.get('file') for x in _plist(p.get('parts')) if x.get('file')] + [p.get('merged_file')]:
                                if rel: ref.add(str(rel).replace('\\', '/').lower())
            except Exception: pass
            c = (now, ref); self._orph_ref_c = c
        ref = c[1]; per = {}
        for x in L.get('files') or []:
            if len(x) < 5 or x[2] != 'mp4' or not x[4] or now - x[4] < lim: continue
            pl = str(x[0]).replace('\\', '/').lower()
            if not pl.startswith(rs) or pl[len(rs):] in ref: continue
            d_ = (Path(x[0]).drive or '').upper(); per[d_] = per.get(d_, 0) + int(x[1])
        try:
            ur = lroot / self.LIB_V2_JSON / '_未登記'
            if ur.is_dir():
                for dp, dn, fn in os.walk(ur):
                    for nm in fn:
                        if not nm.lower().endswith('.mp4'): continue
                        try: st_ = os.stat(os.path.join(dp, nm))
                        except Exception: continue
                        if now - st_.st_mtime >= lim: d_ = (lroot.drive or '').upper(); per[d_] = per.get(d_, 0) + int(st_.st_size)
        except Exception: pass
        return per

    def _disk_hist_buf(self, fresh):
        """TK_V0.9.31 緩衝區：{槽: [bytes, 場數]}＝+2 保存 ＋ 還在 YouTube 流程裡（排隊／上傳中／處理中／傳好還沒移走）的場次，在影片庫那顆硬碟上的 MP4（同一場只算一次）. 10 分鐘快取."""
        c = self.__dict__.get('_dhb_c')
        if c and not fresh and time.time() - c[0] < 600: return c[1]
        res = {}
        try:                                                                    # TK_V0.9.61 「系統檔案」＝這顆硬碟已用的空間裡，扣掉「有場次紀錄的 MP4」之外的全部（M4A、還沒轉的 FLV、零散檔、截圖、其他程式的檔…）
            per = {}; ns = {}
            for sid, fl in (self._vb_index() or {}).items():
                for f in fl or []:
                    try: d_ = (Path(f).drive or '').upper(); per[d_] = per.get(d_, 0) + Path(f).stat().st_size; ns[d_] = ns.get(d_, 0) + 1
                    except Exception: pass
            for d_ in set(per) | {(Path(self._lib_root()).drive or '').upper()}:
                if not d_: continue
                try: du = shutil.disk_usage(d_ + '\\')
                except Exception: continue
                res[d_] = [max(0, int(du.used) - int(per.get(d_, 0))), int(ns.get(d_, 0)), 0]
            ob = self._orph_bytes() or {}                                       # TK_V0.9.61 放超過 14 天、沒有場次紀錄的 MP4（冗餘檔）另外一層，從系統檔案裡分出來
            for d_, v in ob.items():
                if d_ in res: o_ = min(res[d_][0], int(v)); res[d_][0] -= o_; res[d_][2] = o_
            for d_ in res: res[d_].append(0)
            for d_, v in (self._nvt_bytes() or {}).items():                    # TK_V0.9.75 只錄聲音暫存 5 天的 MP4（從「有場次紀錄的 MP4」裡分出來）
                if d_ in res: res[d_][3] = int(v)
        except Exception: pass
        self._dhb_c = (time.time(), res); return res

    def _disk_hist(self, days, drive):  # noqa
        """V0.7.27 容量變化：{'drives':[...], 'pts':[[t, used, total], ...]}（最多約 500 點）."""
        days = float(days or 0); t0 = time.time() - days * 86400 if days > 0 else 0; drive = str(drive or '').upper(); pts = []; drv = set()
        try:
            XS = []
            with open(self._disk_hist_path(), encoding='utf-8') as fh:
                for ln in fh:
                    try: x = json.loads(ln)
                    except Exception: continue
                    dd = x.get('d') or {}; drv.update(dd.keys())
                    if x.get('t', 0) < t0: continue
                    XS.append(x)
            if not drive:                                                       # V1.1.08 預設＝影片資料夾那顆（搬到 R 之後就是 R）；V1.1.41 整段裡有出現就用它（原本只看第一筆，R 是後來才有的 → 跑去 E）
                try: vd_ = (Path(str(self.video_root())).drive or '').upper()
                except Exception: vd_ = ''
                drive = vd_ if vd_ in drv else ('E:' if 'E:' in drv else (sorted(drv)[0] if drv else ''))
            since_ = DH_SINCE.get(drive, 0)                                     # V1.1.41 這顆槽從哪天開始算（R：11/17 起才是現在這顆）
            for x in XS:
                    dd = x.get('d') or {}
                    if x.get('t', 0) < since_: continue
                    v = dd.get(drive)
                    if v:
                        bf = (x.get('b2') or {}).get(drive)                     # TK_V0.9.61 那一刻的系統檔案
                        of_ = (x.get('o2') or {}).get(drive); tf_ = (x.get('t2') or {}).get(drive)
                        pts.append([int(x['t']), int(v[0]), int(v[1]), int(bf) if bf is not None else None, int(of_) if of_ is not None else None, int(tf_ or 0)])
        except Exception: pass
        bn = None
        try: bn = self._disk_hist_buf().get(drive) if drive else None           # 現在的緩衝區（10 分鐘快取）
        except Exception: bn = None
        first = next((p[3] for p in pts if p[3] is not None), None); approx = 0
        if first is None and bn: first = bn[0]                                  # 以前沒記到：用現在的量往回補（近似）
        fo = next((p[4] for p in pts if p[4] is not None), None)
        if fo is None and bn and len(bn) > 2: fo = bn[2]
        out = []
        for p in pts:
            if p[3] is None: approx += 1
            b_ = min(p[1], p[3] if p[3] is not None else (first or 0)); o_ = min(max(0, p[1] - b_), p[4] if p[4] is not None else (fo or 0))
            out.append([p[0], max(0, p[1] - b_), p[2], p[1], b_, o_, min(max(0, p[1] - b_ - o_), p[5])])   # TK_V0.9.75 [6]＝只錄聲音暫存 [時間, 已用−系統檔案, 總容量, 已用, 系統檔案, 冗餘 14 天+]
        if out and bn:
            out[-1][4] = min(out[-1][3], bn[0]); out[-1][1] = max(0, out[-1][3] - out[-1][4])
            if len(bn) > 2: out[-1][5] = min(max(0, out[-1][3] - out[-1][4]), bn[2])
            if len(bn) > 3: out[-1][6] = min(max(0, out[-1][3] - out[-1][4] - out[-1][5]), bn[3])
        pts = out
        if len(pts) > 500:
            st = len(pts) / 500.0; pts = [pts[int(i * st)] for i in range(500)] + [pts[-1]]
        ytb = None
        try:                                                                    # TK_V1.0.92 這顆槽上：YouTube 還沒傳／傳好還在原位／傳好在暫放 各多少
            ytb = {'wait': 0, 'wn': 0, 'done': 0, 'dn': 0, 'hold': 0, 'hn': 0}; dv_ = str(drive or '').upper()[:1]
            for it in self._yt_q().get('items') or []:
                p_ = str(it.get('path') or ''); s_ = it.get('state')
                if not p_ or p_[:1].upper() != dv_ or not os.path.exists(p_): continue
                sz_ = int(it.get('size') or 0)
                if s_ in ('wait', 'up', 'fail'): ytb['wait'] += sz_; ytb['wn'] += 1      # TK_V1.0.97 修：傳好＝proc／ready
                elif s_ in ('proc', 'ready'): ytb['done'] += sz_; ytb['dn'] += 1
            with _YTH_LOCK: HL = list(self._yt_hold_load()['items'])
            for x in HL:
                p_ = str(x.get('dst') or '')
                if p_[:1].upper() == dv_ and os.path.exists(p_): ytb['hold'] += int(x.get('size') or 0); ytb['hn'] += 1
        except Exception: ytb = None
        return {'ok': True, 'drive': drive, 'drives': sorted(drv), 'pts': pts, 'days': days, 'yt': ytb,
                'buf': {'b': int(bn[0]), 'n': int(bn[1]), 'o': int(bn[2]) if len(bn) > 2 else 0, 't': int(bn[3]) if len(bn) > 3 else 0, 'tn': sum(1 for e in self._nvt_load().values() if not e.get('keep')), 'tdays': self.NV_KEEP_DAYS, 'approx': approx} if bn else None}

    def _dbmove_request(self, to, why, restart):
        """Leave a note for core.py and restart: the move happens on the next start, before anything opens the database."""
        core, ssd, req, _b = self._dbloc_paths()
        if (Path(PACKAGE_ROOT).drive or '').upper() == (Path(PACKAGE_DATA_DIR).drive or '').upper():
            return {'ok': False, 'message': '程式和資料在同一顆硬碟，不用搬'}
        try:
            req.parent.mkdir(parents=True, exist_ok=True)
            req.write_text(json.dumps({'to': to, 'why': why, 't': time.time()}, ensure_ascii=False), encoding='utf-8')
        except Exception as e: return {'ok': False, 'message': f'寫不進搬移要求：{e}'}
        self._wd_log(f'資料庫要搬到{"C 槽 SSD" if to == "ssd" else "資料硬碟"}（{why}）→ 重新啟動主程式，啟動時搬')
        if not getattr(sys, 'frozen', False):
            return {'ok': True, 'message': '已記下搬移要求；這是原始碼執行，請自己重新開程式'}
        if restart: QTimer.singleShot(1500, lambda: self._restart_app_hard(f'資料庫搬移：{why}'))
        return {'ok': True, 'message': '主程式幾秒後重新啟動，啟動時搬資料庫（大約 1～3 分鐘），完成後自動繼續監控'}

    def _dbmove_tick(self):
        """Every 60 s (window thread). V0.6.43: in the sleeping hours, restart once to (1) move the database where the setting wants it,
        (2) load a new core.py / LOG location; check the result a few minutes later; try again if it did not work (max 3 a day,
        10 minutes apart, never for 'no space'). Otherwise make the daily backup."""
        D = self.__dict__.setdefault('_dbmv', {}); today = time.strftime('%Y%m%d')
        if not getattr(self, '_dbmv_t0', 0): self._dbmv_t0 = time.time()
        try:                                                    # 「LOG 也放在 C 槽」→ 給下次啟動看的記號
            mk = Path(PACKAGE_ROOT) / '_DB_SSD' / 'LOG_ON_DATA_DISK'
            if self.cfg('log.on_ssd'):
                if mk.exists(): mk.unlink()
            elif not mk.exists(): mk.parent.mkdir(parents=True, exist_ok=True); mk.write_text('1', encoding='utf-8')
        except Exception: pass
        if not D.get('report_done') and time.time() - float(getattr(self, '_dbmv_t0', 0) or 0) > 240:
            D['report_done'] = True
            try: self._night_report_check()
            except Exception: pass
        try:                                                     # TK_V1.0.22 記憶體太高：睡覺時段重開一次（一天最多一次；沒在看影片、開著超過 10 分鐘）
            lim_ = float(self.cfg('ui.mem_restart_gb') or 0)
            if lim_ > 0 and self._db_in_night() and time.time() - float(getattr(self, '_media_t', 0) or 0) > 180 and time.time() - float(getattr(self, '_dbmv_t0', 0) or 0) > 600:
                st_ = self._night_state()
                if int(st_.get('mem_n', 0)) < 1 and int(st_.get('n', 0)) < 3 and time.time() - float(st_.get('last', 0) or 0) > 600:
                    me_ = int((self._memx() or {}).get('me') or 0) / 1073741824
                    if me_ >= lim_:
                        hn_ = int(getattr(QApplication.instance(), '_tlm_hot_n', 0) or 0)
                        self._night_state({'mem_n': int(st_.get('mem_n', 0)) + 1})
                        self._night_restart(f'睡覺時段自動：主程式記憶體 {me_:.1f} GB（超過 {lim_:g} GB；熱更新 {hn_} 次）', 'mem'); return
        except Exception: pass
        I = self._dbloc_info()
        idle = not self.engines                                  # V0.6.45 監控已經停止 → 不用等睡覺時段，現在就做
        if I['same_drive'] or not (idle or self._db_in_night()): return
        if time.time() - float(getattr(self, '_media_t', 0) or 0) < 180: return   # V0.6.41 只有「真的在看影片／聽錄音」才等
        if time.time() - float(getattr(self, '_dbmv_t0', 0) or 0) < (45 if idle else 300): return   # 剛開好不馬上重開
        st = self._night_state()
        can = int(st.get('n', 0)) < 3 and time.time() - float(st.get('last', 0) or 0) > 600 and not I['pending']
        if I['want'] != I['active']:
            if can and not any(x in (I.get('fail') or '') for x in ('空間不夠', '同一顆')):
                try: I = self._dbloc_info_calc(); self._dbli_c = (time.time(), I)       # TK_V0.8.34.026 真的要重開前才用最新的資料再確認一次
                except Exception: pass
                if I['want'] == I['active'] or I['pending']: return
                self._night_restart(('監控停止中' if idle else '睡覺時段自動') + '：資料庫搬到' + ('C 槽 SSD' if I['want'] == 'ssd' else '資料硬碟'), 'db')
            return
        if self._core_pending() or self._log_pending():
            if can and int(st.get('core_n', 0)) < 2:
                self._night_state({'core_n': int(st.get('core_n', 0)) + 1})
                self._night_restart(('監控停止中' if idle else '睡覺時段自動') + '：套用需要重新啟動的更新（核心程式／LOG 位置）', 'core')
            return
        if not self._db_in_night(): return                       # 備份、複製頭像還是只在睡覺時段
        if I['active'] == 'ssd' and D.get('bk_day') != today and not D.get('bk_busy') and time.time() - float(D.get('bk_try', 0)) > 1800:
            D['bk_try'] = time.time(); self._db_daily_backup(); return
        if D.get('av_day') != today and not D.get('av_busy') and not D.get('bk_busy'):
            D['av_day'] = today; self._avatar_copy_job()

    def _tidy_failed(self):
        try: d = json.loads(self._tidy_failed_file().read_text(encoding='utf-8'))
        except Exception: d = {}
        changed = False
        for k, j in list(_flv_jobs().items()):                 # failures seen in this run of the program are remembered on disk
            if j.get('state') == 'failed' and k not in d: d[k] = {'t': time.time(), 'msg': j.get('msg', '')}; changed = True
            if j.get('state') == 'done' and k in d: d.pop(k, None); changed = True
        if changed:
            try: self._tidy_failed_file().write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8')
            except Exception: pass
        return d

    def _tidy_scan(self):
        """Worker thread. Never raises: a problem is logged with its traceback (LOG\\update_log.txt) and shown on the page."""
        try: return self._tidy_scan_core()
        except Exception as ex:
            tb = traceback.format_exc()
            try:
                with open(LOG_DIR / 'update_log.txt', 'a', encoding='utf-8') as fh: fh.write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] 影片庫重整掃描失敗\n{tb}\n')
            except Exception: pass
            where = [ln.strip() for ln in tb.splitlines() if ln.strip().startswith('File')][-1:] 
            return {'error': f'{type(ex).__name__}: {ex}（{where[0] if where else ""}）'}

    def _tidy_scan_core(self):
        """Worker thread. Every file / folder in the library that is not where the new rule wants it (nothing is touched)."""
        root = Path(self._lib_root()); now = time.time(); quiet = self.TIDY_QUIET_MIN * 60; rows = []
        v2 = self._lib_v2(); names = self._lib_names(); cats = self._cats()
        catf = {c['folder'].lower() for c in cats}; fixed = {x.lower() for x in self.LIB_V2_FIXED}
        rename = str(self.ui_settings.value('lib_tidy_rename', '1')) == '1'
        active = set(self._active_rec_dirs())
        try: q = _merge_queue(); busy = {str(Path(x)) for x in list(q['waiting']) + [x for x in _mq_act_t(q) if x]}
        except Exception: busy = set()
        J = _flv_jobs(); failed = self._tidy_failed()
        ssd = str(self._ssd_dir()).lower()
        sess = {}
        for sid, u, le, st in self._web_db('SELECT id,username,live_start_epoch,started_at FROM sessions'):
            try: stt = datetime.fromisoformat(str(st)).timestamp() if st else None
            except Exception: stt = None
            try: le = float(le) if le else None
            except Exception: le = None
            sess[int(sid)] = (str(u or ''), le or stt, stt)
        by_user = {}
        for sid, (u, live, _st) in sess.items():
            if live: by_user.setdefault(u.lower(), []).append((live, sid))
        rev = {}
        for u in {x[0] for x in sess.values()} | set(names):
            rev.setdefault(u.lower(), set()).add(u); rev.setdefault(self._lib_safe(u).lower(), set()).add(u)
        for u, n in names.items():
            rev.setdefault(str(n).lower(), set()).add(u); rev.setdefault(self._lib_safe(n).lower(), set()).add(u)
        def add(kind, **kw):
            r = {'id': len(rows), 'kind': kind, 'user': '', 'name': '', 'sid': 0, 'src': '', 'dst': '', 'note': '', 'ok': True}; r.update(kw); rows.append(r); return r
        def newest(p):
            p = Path(p)
            try:
                if p.is_file(): return p.stat().st_mtime
                return max([p.stat().st_mtime] + [f.stat().st_mtime for f in p.iterdir()])
            except Exception: return now
        used = set()
        def scan_names(d):
            try: used.update(f.name.lower() for f in Path(d).iterdir() if f.is_file())
            except Exception: pass
        for e in (list(root.iterdir()) if root.is_dir() else []):
            if e.is_dir() and (e.name.lower() in catf or e.name.lower() in fixed): scan_names(e)
        def free_name(sub, name):
            st, ext = os.path.splitext(name); n = name; k = 2
            while n.lower() in used or (root / sub / n).exists(): n = f'{st}_{k}{ext}'; k += 1
            used.add(n.lower()); return n
        def nick_of(u): return names.get(u) or u
        def canon(sid, u):
            live = sess.get(sid, ('', None, None))[1]
            return f'{self._lib_safe(nick_of(u))}_{datetime.fromtimestamp(live).strftime("%Y%m%d_%H%M%S")}' if live else f'{self._lib_safe(nick_of(u))}_session{sid}'
        # A) JSON 搬家
        oldj = root / '_JSON'
        if oldj.is_dir():
            n = sum(1 for f in oldj.rglob('*') if f.is_file())
            if n: add('json', src=str(oldj), dst=str(root / self.LIB_V2_JSON), note=f'{n} 個檔案（回放對時 JSON＋整理紀錄）')
        # B) 已登記（有 JSON）的檔案：搬到該去的資料夾、照主播清單的暱稱改名
        idx = self._lib_index(); referenced = set(); has_kind = set()
        for sid, kinds in idx.items():
            for kind, lst in kinds.items():
                for jf, pl in lst:
                  try:
                    has_kind.add((int(sid), kind))
                    u = str(pl.get('username') or sess.get(int(sid), ('',))[0] or '')
                    refs = [x.get('file') for x in _plist(pl.get('parts')) if x.get('file')] + [pl.get('merged_file')] + list(pl.get('audio_files') or []) + [pl.get('audio_file')]
                    refs = list(dict.fromkeys(str(r).replace('\\', '/') for r in refs if r))
                    for rel in refs: referenced.add(str(root / rel).lower())
                    oldbase = str(pl.get('base') or ''); live = pl.get('live_start') or sess.get(int(sid), ('', None))[1]
                    # V0.6.13 the file name, the JSON and the database must agree on WHO this is - otherwise leave it alone
                    ju = str(pl.get('username') or ''); du = str(sess.get(int(sid), ('',))[0] or '')
                    stem0 = oldbase or (Path(refs[0]).stem if refs else '')
                    fnick = re.sub(r'_(\d{8})_(\d{6}).*$', '', stem0) if re.search(r'_\d{8}_\d{6}', stem0) else ''
                    fus = set(rev.get(fnick.lower(), set()) | rev.get(self._lib_safe(fnick).lower(), set())) if fnick else set()
                    owners = {x.lower() for x in (ju, du) if x}
                    clash = (ju and du and ju.lower() != du.lower()) or (fus and not ({x.lower() for x in fus} & owners))
                    if clash:
                        who = lambda x: f'{nick_of(x)}（@{x}）' if x else '（沒寫）'
                        add('skip', sid=int(sid), user=du or ju, name=nick_of(du or ju), src='、'.join(refs), ok=False,
                            note=f'對不上，先不動：檔名是「{fnick or stem0}」' + (f'＝{"、".join(who(x) for x in sorted(fus))}' if fus else '') + f'；JSON 寫 {who(ju)}；資料庫場次 #{int(sid):05d} 是 {who(du)}')
                        continue
                    newbase = oldbase
                    if rename and u and live:
                        try: newbase = f'{self._lib_safe(nick_of(u))}_{datetime.fromtimestamp(float(live)).strftime("%Y%m%d_%H%M%S")}'
                        except Exception: newbase = oldbase
                        if re.sub(r'_\d+$', '', oldbase) == newbase: newbase = oldbase          # 同一場的第 2 份（_2）：名字已經對了
                    moves = []; notes = []; ok = True
                    for rel in refs:
                        if Path(rel).is_absolute(): continue                     # 🗄 搬到另一顆硬碟的錄音檔：不要搬回來、不改名
                        cur = root / rel
                        if not cur.exists(): continue
                        nm = Path(rel).name
                        if oldbase and newbase and newbase != oldbase and Path(nm).stem.startswith(oldbase): nm = newbase + Path(nm).stem[len(oldbase):] + Path(nm).suffix
                        tgt = self._lib_target_rel(u, nm)
                        if nm != Path(rel).name and (root / tgt).exists():           # 改名後的名字已經有人用：只搬資料夾、不改名
                            nm = Path(rel).name; tgt = self._lib_target_rel(u, nm)
                        if tgt.lower() == rel.lower(): continue
                        if (root / tgt).exists() and tgt.lower() != rel.lower():
                            nm2 = free_name(str(Path(tgt).parent), Path(tgt).name); tgt = (Path(tgt).parent / nm2).as_posix() if str(Path(tgt).parent) != '.' else nm2
                        if now - newest(cur) < quiet: ok = False; notes.append('最近 30 分鐘內有變動')
                        moves.append((rel, tgt))
                    if moves:
                        if newbase != oldbase: notes.append(f'改名 {oldbase} → {newbase}')
                        add('lib', sid=int(sid), user=u, name=nick_of(u), src='、'.join(a for a, _ in moves), dst='、'.join(b for _, b in moves), moves=moves,
                            json=str(jf), newbase=newbase if newbase != oldbase else '', ok=ok, note='；'.join(notes))
                  except Exception as ex:
                    add('skip', sid=int(sid) if str(sid).isdigit() else 0, src=str(jf), ok=False, note=f'這個 JSON 讀不懂，先不動：{type(ex).__name__}: {ex}')
        # C) 舊錄影／錄音資料夾 (session_*)、D) FLV
        try: jobs = self._lib_plan()
        except Exception: jobs = []
        nojson = []
        for j in jobs:
          try:
            d = Path(j['dir']); ds = str(d)
            if ds.lower().startswith(ssd): continue                       # SSD work copies: the FLV pipeline owns them
            base = dict(sid=j.get('sid') or 0, user=j.get('user', ''), name=j.get('name', ''), src=ds)
            if j['skip'] == '還有 FLV 沒合併成 MP4' or (j['kind'] == 'video' and any(d.glob('*.flv'))):
                st = (J.get(ds) or {}).get('state')
                if ds in active or ds in busy or (st and st not in ('done', 'failed')): add('skip', **base, ok=False, note='錄影中／轉檔中')
                elif d.parent.name == self.LIB_V2_FLVFAIL: continue
                elif st == 'failed' or ds in failed:
                    add('flvfail', **base, dst=str(root / self.LIB_V2_FLVFAIL / d.name), note='FLV 轉檔失敗 → 整個資料夾搬到「FLV轉檔失敗」（歷史紀錄照樣讀得到）')
                elif now - newest(d) < quiet: add('skip', **base, ok=False, note='最近 30 分鐘內還有變動（可能剛錄完）')
                else: add('flvconv', **base, dst='（SSD 轉檔後自動進分類資料夾）', note='送到「FLV 待處理」轉檔；轉不成功的，下次掃描會列為「FLV 轉檔失敗」')
                continue
            if j['skip'] == '錄音還沒轉成 M4A（只有 TS）':
                if ds in active or any(str(Path(r0.get('dir', ''))) == ds for r0 in list(getattr(self, 'experiment_recorders', {}).values())): add('skip', **base, ok=False, note='錄音中'); continue
                if now - newest(d) < quiet: add('skip', **base, ok=False, note='最近 30 分鐘內還有變動'); continue
                ff = self._experiment_ffmpeg()
                add('tsconv' if ff else 'skip', **base, dst='ALL_M4A/（轉好後自動命名）', ok=bool(ff),
                    note='只有 TS（錄音沒轉好）→ 先轉成 M4A（只換容器、很快、不重新編碼），再放進 ALL_M4A' if ff else '只有 TS，但找不到 ffmpeg，沒辦法轉')
                continue
            if j['skip']:
                if '沒有 json' in j['skip']: nojson.append(d)
                elif d.parent.name == self.LIB_V2_FLVFAIL: continue
                else: add('skip', **base, ok=False, note=j['skip'])
                continue
            if not j.get('moves'): continue
            if now - newest(d) < quiet: add('skip', **base, ok=False, note='最近 30 分鐘內還有變動'); continue
            add('publish', **base, dst='、'.join(Path(b).relative_to(root).as_posix() if str(b).lower().startswith(str(root).lower()) else str(b) for _a, b in j['moves']),
                job=j, note=(j.get('warn') or '') + (f'；{len(j["orphans"])} 個附屬檔 → ALL_JSON/_未登記' if j.get('orphans') else ''))
          except Exception as ex:
            add('skip', src=str(j.get('dir', '')), ok=False, note=f'讀不懂這個資料夾，先不動：{type(ex).__name__}: {ex}')
        # E) 零散檔案（沒有 JSON 用到的）
        cand = []
        def walk(d, depth=0):
            try: it = list(Path(d).iterdir())
            except Exception: return
            for f in it:
                try:
                    if f.is_dir():
                        if f.name.lower().startswith('session_') and f not in nojson: continue
                        if f.name in ('_web_dvr', '_beta_dvr', '_整理紀錄') or depth > 4: continue
                        walk(f, depth + 1)
                    elif f.is_file(): cand.append(f)
                except Exception: pass
        if root.is_dir():
            for e in root.iterdir():
                try:
                    if e.is_file(): cand.append(e)
                    elif e.name in ('_web_dvr', '_beta_dvr', '_冗餘暫放', self.PHR_DIR, self.LIB_V2_FLVFAIL, '_JSON', self.SNAP_LIB, self.CLIP_LIB, self.SPLIT_LIB, self.EDIT_LIB, self.JH_LIB): continue   # V1.3.88 精華不准搬      # V0.6.76 快照／片段／批量剪輯／剪輯成品：不是零散檔案，不動
                    elif e.name == self.LIB_V2_JSON:
                        if (e / '_未登記').is_dir(): walk(e / '_未登記')
                    elif e.name.lower() in catf:
                        for f in e.iterdir():                     # inside a category folder only MP4 belongs
                            if f.is_file() and f.suffix.lower() != '.mp4': cand.append(f)
                    elif e.name == self.LIB_V2_M4A:
                        for f in e.iterdir():
                            if f.is_file() and f.suffix.lower() not in ('.m4a', '.mp3'): cand.append(f)
                    elif e.name.lower().startswith('session_') and e not in nojson: continue
                    else: walk(e)
                except Exception: pass
        for d in nojson:
            if d.is_dir(): cand += [f for f in d.iterdir() if f.is_file() and f.suffix.lower() != '.json']
        aroots = [x for x in self._audio_roots() if x.name != '_錄音中']
        for ar in aroots:                                              # V0.6.10 TikLiveMonitor_History_M4A：資料夾外面散落的檔案
            try:
                for e in ar.iterdir():
                    if e.is_file() and e.name.lower() not in ('readme.txt',): cand.append(e)
                    elif e.is_dir() and not e.name.lower().startswith('session_'): walk(e)
            except Exception: pass
        unreg = self._lib_unreg_dir() if v2 else root / self.LIB_V2_JSON / '_未登記'
        for f in cand:
          try:
            if str(f).lower() in referenced or f.name.startswith('.') or f.suffix.lower() in ('.tmp', '.part'): continue
            if now - newest(f) < quiet: continue
            ext = f.suffix.lower(); sid = 0; u = ''
            m = re.search(r'session_(\d+)', str(f.relative_to(root)) if str(f).lower().startswith(str(root).lower()) else f.name)
            if m and int(m.group(1)) in sess: sid = int(m.group(1)); u = sess[sid][0]
            if not sid:
                m = re.match(r'^(.+?)[_ ](\d{8})[_-]?(\d{6})', f.stem)
                if m:
                    try: ts = datetime.strptime(m.group(2) + m.group(3), '%Y%m%d%H%M%S').timestamp()
                    except Exception: ts = None
                    us = rev.get(m.group(1).lower()) or rev.get(self._lib_safe(m.group(1)).lower()) or set()
                    best = None
                    for uu in us:
                        for live, s0 in by_user.get(uu.lower(), []):
                            if ts and abs(live - ts) <= 600 and (best is None or abs(live - ts) < best[0]): best = (abs(live - ts), s0, uu)
                    if best: sid, u = best[1], best[2]
                    elif len(us) == 1: u = next(iter(us))
            if ext == '.json':
                try: pj = json.loads(f.read_text(encoding='utf-8'))
                except Exception: pj = {}
                if isinstance(pj, dict) and pj.get('session_id') and f.parent != root / self.LIB_V2_JSON:
                    add('loose', sid=int(pj.get('session_id') or 0), src=str(f), dst=str(root / self.LIB_V2_JSON / f.name), note='回放對時 JSON → ALL_JSON', mode='json')
                    continue
            if ext in ('.mp4', '.m4a', '.mp3') and sid and (sid, 'video' if ext == '.mp4' else 'audio') not in has_kind:
                nm = free_name(str(Path(self._lib_target_rel(u, 'x' + ext)).parent), canon(sid, u) + ext)
                rel = self._lib_target_rel(u, nm)
                has_kind.add((sid, 'video' if ext == '.mp4' else 'audio'))
                add('loose', sid=sid, user=u, name=nick_of(u), src=str(f), dst=str(root / rel), rel=rel, mode='newjson', note='比對到場次 → 補建 JSON（歷史紀錄讀得到）')
            elif ext in ('.mp4', '.m4a', '.mp3', '.flv') and u:
                sub = str(Path(self._lib_target_rel(u, 'x' + ext)).parent); nm = free_name(sub, f.name)
                add('loose', sid=sid, user=u, name=nick_of(u), src=str(f), dst=str(root / sub / nm), mode='move',
                    note=('這場已經有檔案，另外存放（不加入回放）' if sid else '認得主播、找不到場次（只歸檔）'))
            else:
                relp = Path(f.name)
                for base0 in [root] + [ar.parent for ar in aroots]:
                    try: relp = f.relative_to(base0); break
                    except Exception: pass
                if f.parent == unreg or str(f).lower().startswith(str(unreg).lower()): continue
                add('loose', src=str(f), dst=str(unreg / relp), mode='move', note='認不出是哪位主播 → ALL_JSON/_未登記（不刪除）')
          except Exception as ex:
            add('skip', src=str(f), ok=False, note=f'這個檔案讀不懂，先不動：{type(ex).__name__}: {ex}')
        # F) 影片庫最上層
        top = []
        if root.is_dir():
            for e in sorted(root.iterdir(), key=lambda x: x.name.lower()):
                if e.is_dir():
                    stt = 'ok' if (e.name.lower() in catf or e.name.lower() in fixed) else ('temp' if e.name in ('_web_dvr', '_beta_dvr', '_冗餘暫放', self.PHR_DIR) else 'old')
                else: stt = 'file'
                top.append({'name': e.name, 'st': stt})
        rows.sort(key=lambda r: (self.TIDY_KINDS.get(r['kind'], ('', 9))[1], r['name'], r['sid']))
        for i, r in enumerate(rows):
            r['id'] = i
            try: r['sf'], r['sn'], r['df'], r['dn'] = self._tidy_split(r, root)
            except Exception: r['sf'], r['sn'], r['df'], r['dn'] = '', str(r.get('src', '')), '', str(r.get('dst', ''))
        res = {'t': time.time(), 'rows': rows, 'top': top, 'v2': v2, 'root': str(root), 'default_cat': self._lib_default_cat(), 'cats': [c['folder'] for c in cats]}
        self._tidy_last = res
        return res

    def _tidy_run(self, rows, progress, stop):
        """Worker thread. Do the ticked rows; every step is logged (ALL_JSON/_整理紀錄/重整_*.json) so 還原 can put it back."""
        root = Path(self._lib_root()); logd = root / self.LIB_V2_JSON / '_整理紀錄'; logd.mkdir(parents=True, exist_ok=True)
        log = logd / f'重整_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'; steps = []; ok = 0; fail = []
        while log.exists(): log = log.with_name(log.stem + '_2.json')
        def save():
            try: tmp = log.with_suffix('.tmp'); tmp.write_text(json.dumps({'version': APP_VERSION, 'steps': steps}, ensure_ascii=False, indent=1), encoding='utf-8'); os.replace(tmp, log)
            except Exception: pass
        def mv(a, b):
            self._lib_move(a, b); steps.append({'t': 'mv', 'a': str(a), 'b': str(b)})
        def wj(path, payload):
            path = Path(path); old = path.read_text(encoding='utf-8') if path.exists() else None
            path.parent.mkdir(parents=True, exist_ok=True); tmp = path.with_name(path.name + '.tmp')
            tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8'); os.replace(tmp, path)
            steps.append({'t': 'json', 'p': str(path), 'old': old})
        rows = sorted(rows, key=lambda r: self.TIDY_KINDS.get(r['kind'], ('', 9))[1]); total = len(rows)
        pub = [r for r in rows if r['kind'] == 'publish']; conv = [r for r in rows if r['kind'] == 'flvconv']
        for i, r in enumerate(rows):
            if stop and stop(): fail.append(('（停止）', '使用者按了停止')); break
            if progress: progress(i, total, r.get('name') or Path(r.get('src', '')).name)
            k = r['kind']
            try:
                if k == 'json':
                    n = self._lib_json_migrate_logged(steps); ok += 1 if n else 0
                elif k == 'lib':
                    jf = Path(r['json'])
                    if not jf.exists():                                   # the JSON moved to ALL_JSON a moment ago
                        alt = root / self.LIB_V2_JSON / jf.name
                        if alt.exists(): jf = alt
                    pl = json.loads(jf.read_text(encoding='utf-8')); ren = {}
                    done_here = []
                    try:
                        for a, b in r['moves']:
                            if (root / a).exists() and not (root / b).exists(): mv(root / a, root / b); done_here.append((a, b)); ren[a] = b
                    except OSError as ex:
                        for a, b in reversed(done_here):
                            try: self._lib_move(root / b, root / a); steps.pop()
                            except Exception: pass
                        raise ex
                    q = dict(pl)
                    if _plist(q.get('parts')): q['parts'] = [dict(x, file=ren.get(str(x.get('file')).replace('\\', '/'), x.get('file'))) if x.get('file') else x for x in _plist(q['parts'])]
                    if q.get('merged_file'): q['merged_file'] = ren.get(str(q['merged_file']).replace('\\', '/'), q['merged_file'])
                    if q.get('audio_files'): q['audio_files'] = [ren.get(str(n).replace('\\', '/'), n) for n in q['audio_files']]
                    if q.get('audio_file'): q['audio_file'] = ren.get(str(q['audio_file']).replace('\\', '/'), q['audio_file'])
                    if r.get('newbase'): q['base'] = r['newbase']; q['nickname'] = r.get('name') or q.get('nickname')
                    if ren: wj(jf, q); ok += 1
                elif k == 'flvfail':
                    d = Path(r['src'])
                    if str(d) in set(self._active_rec_dirs()): raise RuntimeError('開始錄影了')
                    mv(d, Path(r['dst'])); ok += 1
                    try:
                        if d.parent != root and not any(d.parent.iterdir()): d.parent.rmdir()
                    except Exception: pass
                elif k == 'loose':
                    src = Path(r['src']); dst = Path(r['dst'])
                    if r.get('mode') == 'newjson':
                        sid = int(r['sid']); u = r.get('user') or ''; info = self._web_db('SELECT live_start_epoch,started_at FROM sessions WHERE id=?', (sid,))
                        le, st = (info[0] if info else (None, None))
                        try: stt = datetime.fromisoformat(str(st)).timestamp() if st else None
                        except Exception: stt = None
                        mv(src, dst); rel = r['rel']; ext = dst.suffix.lower()
                        payload = {'kind': 'video' if ext == '.mp4' else 'audio', 'session_id': sid, 'username': u, 'nickname': r.get('name') or u,
                                   'base': dst.stem, 'live_start': float(le) if le else stt, 'started_at': st, 'published_from': str(src),
                                   'published_at': datetime.now().astimezone().isoformat(timespec='seconds'), 'published_by': APP_VERSION, 'guessed': True}
                        if ext == '.mp4': payload['parts'] = [{'part': 1, 'file': rel, 'start_epoch': stt or (float(le) if le else None), 'end_epoch': 0, 'offset': 0}]
                        else: payload.update({'audio_files': [rel], 'audio_file': rel})
                        wj(root / self.LIB_V2_JSON / f'{dst.name}.json', payload)
                    else: mv(src, dst)
                    ok += 1
                elif k == 'tsconv':
                    d = Path(r['src']); ff = self._experiment_ffmpeg()
                    if not ff: raise RuntimeError('找不到 ffmpeg')
                    if any(str(Path(r0.get('dir', ''))) == str(d) for r0 in list(getattr(self, 'experiment_recorders', {}).values())): raise RuntimeError('開始錄音了')
                    tss = sorted((f for f in d.glob('*.ts') if f.stat().st_size > 0), key=lambda f: [int(t_) if t_.isdigit() else t_ for t_ in re.split(r'(\d+)', f.name)]); outs = []
                    for n, ts in enumerate(tss, 1):
                        if stop and stop(): break
                        out = d / (f'{d.name}.m4a' if n == 1 else f'{d.name}_p{n}.m4a')
                        if out.exists() and out.stat().st_size > 0: outs.append(out.name); continue
                        tmp = out.with_name(out.stem + '.part.m4a')
                        cmd = [ff, '-hide_banner', '-loglevel', 'error', '-y', '-i', str(ts), '-vn', '-c:a', 'copy', '-bsf:a', 'aac_adtstoasc', str(tmp)]
                        try: rc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=1800, **_no_window_kwargs(low_priority=True)).returncode
                        except Exception: rc = -1
                        if rc != 0 or not tmp.exists() or tmp.stat().st_size < 1024:
                            try: tmp.unlink()
                            except Exception: pass
                            cmd[cmd.index('copy')] = 'aac'; cmd[cmd.index('-bsf:a'):cmd.index('-bsf:a') + 2] = ['-b:a', '48k']      # not plain AAC: re-encode (slow, low priority)
                            try: rc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3600, **_no_window_kwargs(low_priority=True)).returncode
                            except Exception: rc = -1
                        if rc == 0 and tmp.exists() and tmp.stat().st_size >= 1024:
                            os.replace(tmp, out); steps.append({'t': 'new', 'p': str(out)}); outs.append(out.name)
                    if not outs: raise RuntimeError('TS 轉 M4A 沒有成功（檔案留在原處）')
                    mp = session_meta_path(d)
                    try: meta = json.loads(mp.read_text(encoding='utf-8')) if mp.exists() else {}
                    except Exception: meta = {}
                    meta.update({'audio_file': outs[0], 'audio_files': outs, 'status': 'READY', 'ts_converted_by': APP_VERSION})
                    wj(mp, meta)
                    jobs = self._lib_plan(only_dirs=[(str(d), 'audio')])
                    if jobs and not jobs[0].get('skip') and jobs[0].get('moves'):
                        res = self._lib_execute(jobs)
                        if res.get('log'): steps.append({'t': 'liblog', 'p': res['log']})
                        if not res.get('ok'): raise RuntimeError('轉好了，但搬進 ALL_M4A 沒成功：' + '；'.join(b for _a, b in res.get('fail', [])[:2]))
                    ok += 1
                elif k == 'publish':
                    continue
                elif k == 'flvconv':
                    continue
            except Exception as ex:
                fail.append((r.get('name') or Path(r.get('src', '')).name, f'{type(ex).__name__}: {ex}'))
            if steps: save()
        lib_log = ''
        if pub and not (stop and stop()):
            if progress: progress(total, total, '舊錄影資料夾…')
            jobs = [r['job'] for r in pub]
            for j in jobs: j.pop('off', None)
            res = self._lib_execute(jobs)
            ok += res.get('ok', 0); fail += res.get('fail', []); lib_log = res.get('log') or ''
            if lib_log: steps.append({'t': 'liblog', 'p': lib_log}); save()
        if conv and not (stop and stop()):
            dirs = [r['src'] for r in conv]
            self._ui_call.emit(lambda d=dirs: self._flv_go(d)); ok += len(dirs)
        # empty folders left behind at the top of the library (never the fixed / category ones)
        keep = {x.lower() for x in self.LIB_V2_FIXED} | {c['folder'].lower() for c in self._cats()} | {'_web_dvr', '_beta_dvr'} | {x.lower() for x in (self.SNAP_LIB, self.CLIP_LIB, self.SPLIT_LIB, self.EDIT_LIB, self.JH_LIB)}
        removed = 0
        for e in list(root.iterdir()) if root.is_dir() else []:
            if not e.is_dir() or e.name.lower() in keep: continue
            for d in sorted((x for x in e.rglob('*') if x.is_dir()), key=lambda x: -len(str(x))) + [e]:
                try: d.rmdir(); removed += 1
                except OSError: pass
        self._lib_invalidate()
        try: (LOG_DIR / 'update_log.txt').open('a', encoding='utf-8').write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] 影片庫重整：完成 {ok} 項，失敗 {len(fail)} 項，清掉空資料夾 {removed} 個\n')
        except Exception: pass
        if progress: progress(total, total, '')
        return {'ok': ok, 'fail': fail, 'log': str(log) if steps else '', 'removed': removed, 'conv': len(conv)}

    def _lib_json_migrate_logged(self, steps):
        root = Path(self._lib_root()); old = root / '_JSON'; new = root / self.LIB_V2_JSON; n = 0
        if not old.is_dir(): return 0
        for f in list(old.rglob('*')):
            if not f.is_file(): continue
            t = new / f.relative_to(old)
            if t.exists(): continue
            try: self._lib_move(f, t); steps.append({'t': 'mv', 'a': str(f), 'b': str(t)}); n += 1
            except OSError: pass
        for d in sorted((x for x in old.rglob('*') if x.is_dir()), key=lambda x: -len(str(x))) + [old]:
            try: d.rmdir()
            except OSError: pass
        self._lib_invalidate(); return n

    def _tidy_undo(self, log_path):
        data = json.loads(Path(log_path).read_text(encoding='utf-8')); back = 0; fail = []
        for st in reversed(data.get('steps', [])):
            try:
                if st['t'] == 'mv':
                    if Path(st['b']).exists() and not Path(st['a']).exists(): self._lib_move(st['b'], st['a']); back += 1
                elif st['t'] == 'json':
                    if st.get('old') is None:
                        try: Path(st['p']).unlink()
                        except FileNotFoundError: pass
                    else: Path(st['p']).write_text(st['old'], encoding='utf-8')
                elif st['t'] == 'new':
                    try: Path(st['p']).unlink()
                    except FileNotFoundError: pass
                elif st['t'] == 'liblog' and Path(st['p']).exists():
                    n, f = self._lib_undo(st['p']); back += n; fail += f
            except Exception as ex: fail.append((Path(st.get('a') or st.get('p') or '').name, str(ex)))
        try: Path(log_path).rename(Path(log_path).with_name(Path(log_path).stem + '_已還原.json'))
        except Exception: pass
        self._lib_invalidate()
        return back, fail

    def _tidy_logs(self):
        out = []
        for d in self._lib_json_dirs():
            p = d / '_整理紀錄'
            if p.is_dir(): out += [x for x in p.glob('重整_*.json') if not x.stem.endswith('_已還原')]
        return sorted(out, key=lambda p: [int(t_) if t_.isdigit() else t_ for t_ in re.split(r'(\d+)', p.name)])

    def _tidy_align_menu(self, pos):
        h = self.tidy_tb.horizontalHeader(); col = h.logicalIndexAt(pos)
        if col <= 0: return
        al = self._tidy_aligns(); cur = al.get(str(col))
        m = QMenu(self); t = m.addAction(f'「{self.TIDY_COLS[col]}」對齊方式'); t.setEnabled(False); m.addSeparator(); acts = {}
        for mode, label in (('left', '靠左'), ('center', '置中'), ('right', '靠右'), ('left_pad', '靠左（前面空一格半形）'), ('right_pad', '靠右（與邊線空一格半形）')):
            a = m.addAction(label); a.setCheckable(True); a.setChecked(cur == mode); acts[a] = mode
        m.addSeparator(); a_def = m.addAction('回復預設'); a_all = m.addAction('這張表全部欄位都用目前選擇') if cur else None
        ch = m.exec(h.mapToGlobal(pos))
        if ch is None: return
        if ch is a_all: al = {str(c): cur for c in range(1, len(self.TIDY_COLS))}
        elif ch is a_def: al.pop(str(col), None)
        else: al[str(col)] = acts[ch]
        self.ui_settings.setValue('tidy_align', json.dumps(al)); self._tidy_fill()

    def _tidy_page_refresh(self):
        if not hasattr(self, 'tidy_tb'): return
        v2 = self._lib_v2(); self.tidy_v2.blockSignals(True); self.tidy_v2.setChecked(v2); self.tidy_v2.blockSignals(False)
        cats = self._cats(); cur = self._lib_default_cat(); self.tidy_def.blockSignals(True); self.tidy_def.clear()
        self.tidy_def.addItem('（留在影片庫最上層）', '')
        for c in cats: self.tidy_def.addItem(f'{c["name"]}（{c["folder"]}）', c['folder'])
        i = self.tidy_def.findData(cur); self.tidy_def.setCurrentIndex(max(0, i)); self.tidy_def.blockSignals(False)
        root = self._lib_root(); folders = '、'.join(f'<b>{c["folder"]}</b>' for c in cats) or '（還沒有分類，請先到 電腦狀態 → 主播分類 建立）'
        self.tidy_intro.setText(f'目標：<b>{root}</b> 裡只留 {folders}（只放 MP4）＋ <b>ALL_JSON</b>（回放對時 JSON）＋ <b>ALL_M4A</b>（錄音）＋ <b>FLV轉檔失敗</b>。'
                                f'檔名＝<b>暱稱_開播日期_時間</b>。每一步都會改 JSON，歷史紀錄照樣讀得到；最近 {self.TIDY_QUIET_MIN} 分鐘內有變動的（正在錄、剛錄完）先不動，過幾天再按一次「掃描」收斂。'
                                + ('' if v2 else '<br><span style="color:#f0ad4e">新規則還沒啟用：先勾「啟用新規則」，掃描結果才會照新位置排。</span>'))
        self.tidy_undo_btn.setEnabled(bool(self._tidy_logs()) and not self._tidy_busy)
        if self._tidy_data is None and not self._tidy_busy: self._tidy_do_scan()

    def _tidy_do_scan(self):
        if self._tidy_busy: return
        self._tidy_busy = True; self.tidy_lab.setText('掃描中…（影片多的話要一點時間）'); self.tidy_scan_btn.setEnabled(False)
        def done(r):
            self._tidy_busy = False; self.tidy_scan_btn.setEnabled(True)
            if isinstance(r, dict) and r.get('error'): self.tidy_lab.setText('掃描失敗：' + r['error']); return
            self._tidy_data = r; self._tidy_checked = {x['id'] for x in r['rows'] if x['ok'] and x['kind'] != 'skip'}
            top = r.get('top') or []
            col = {'ok': '#45d483', 'old': '#f0ad4e', 'temp': '#8a8fa0', 'file': '#f0ad4e'}
            self.tidy_top.setText('影片庫最上層：' + ('　'.join(f'<span style="color:{col.get(x["st"], "#ccc")}">{"📁" if x["st"] != "file" else "📄"} {x["name"]}</span>' for x in top[:80]) or '（空的）')
                                  + ('　…' if len(top) > 80 else '') + '<br><span style="color:#8a8fa0">綠＝要留的　橘＝整理完會清空移除　灰＝程式暫存（會自己清）</span>')
            self._tidy_fill(); self._tidy_page_refresh_buttons()
        self._bg(self._tidy_scan, done)

    def _tidy_fill(self):
        d = self._tidy_data
        if not d or not hasattr(self, 'tidy_tb'): return
        f = self.tidy_filter.currentData() or ''
        rows = [r for r in d['rows'] if not f or r['kind'] == f]
        root0 = d.get('root', '')
        def short(x):
            x = str(x or '')
            return x[len(root0) + 1:] if root0 and x.lower().startswith(root0.lower() + os.sep.lower()) else x
        def cells(r):
            return [self.TIDY_KINDS.get(r['kind'], (r['kind'],))[0], (f'{r["name"]}  @{r["user"]}' if r.get('name') and r['name'] != r['user'] else (f'@{r["user"]}' if r.get('user') else '')),
                    f'{r["sid"]:05d}' if r.get('sid') else '', short(r.get('src')), short(r.get('dst')), r.get('note', '')]
        root = d.get('root', '')
        srt = getattr(self, '_tidy_sort', None)
        if srt: rows = sorted(rows, key=lambda r: (cells(r)[srt[0] - 1] == '', cells(r)[srt[0] - 1]), reverse=srt[1])
        self._tidy_shown = rows
        tb = self.tidy_tb; tb.blockSignals(True); tb.setRowCount(len(rows))
        h = tb.horizontalHeader(); h.setSortIndicatorShown(bool(srt))
        if srt: h.setSortIndicator(srt[0], Qt.DescendingOrder if srt[1] else Qt.AscendingOrder)
        al = self._tidy_aligns()
        for i, r in enumerate(rows):
            c = QTableWidgetItem('')
            if r['ok'] and r['kind'] != 'skip':
                c.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled | Qt.ItemIsSelectable); c.setCheckState(Qt.Checked if r['id'] in self._tidy_checked else Qt.Unchecked)
            else: c.setFlags(Qt.ItemIsEnabled)
            tb.setItem(i, 0, c)
            for j, s in enumerate(cells(r), 1):
                mode = al.get(str(j)) or ('center' if j == 3 else 'left')
                txt = (' ' + s) if mode == 'left_pad' else ((s + ' ') if mode == 'right_pad' else s)
                it = QTableWidgetItem(txt); it.setToolTip(s); it.setTextAlignment(self.TIDY_ALIGN.get(mode.replace('_pad', ''), Qt.AlignLeft | Qt.AlignVCenter))
                if not r['ok'] or r['kind'] == 'skip': it.setForeground(QColor('#8a8fa0'))
                tb.setItem(i, j, it)
        tb.blockSignals(False); self._tidy_count()

    def _tidy_count(self):
        if not self._tidy_data: return
        for i, r in enumerate(self._tidy_shown):
            it = self.tidy_tb.item(i, 0)
            if it is not None and r['ok'] and r['kind'] != 'skip':
                (self._tidy_checked.add if it.checkState() == Qt.Checked else self._tidy_checked.discard)(r['id'])
        rows = self._tidy_data['rows']; cnt = Counter(r['kind'] for r in rows)
        self.tidy_lab.setText(f'勾選 {len(self._tidy_checked)} 項 · ' + ' · '.join(f'{self.TIDY_KINDS[k][0]} {n}' for k, n in sorted(cnt.items(), key=lambda x: self.TIDY_KINDS.get(x[0], ("", 9))[1])))
        self.tidy_go_btn.setEnabled(bool(self._tidy_checked) and not self._tidy_busy)

    def _tidy_do_run(self):
        if not self._tidy_data or self._tidy_busy: return
        if not self._lib_v2():
            QMessageBox.information(self, '影片庫重整', '請先勾選「啟用新規則」再整理（不然檔案會照舊規則排）。'); return
        rows = [r for r in self._tidy_data['rows'] if r['id'] in self._tidy_checked and r['ok'] and r['kind'] != 'skip']
        if not rows: return
        if QMessageBox.question(self, '影片庫重整', f'開始整理 {len(rows)} 項？\n\n只會搬移／改名，不會刪除任何影片；每一步都有紀錄，可以按「還原上次重整」放回去。') != QMessageBox.Yes: return
        self._tidy_busy = True; self._tidy_stop = False
        for b in (self.tidy_go_btn, self.tidy_scan_btn, self.tidy_undo_btn): b.setEnabled(False)
        self.tidy_stop_btn.setEnabled(True)
        def prog(i, t, name): self._ui_call.emit(lambda: self.tidy_prog.setText(f'整理中 {i}/{t}　{name}'))
        def work(): return self._tidy_run(rows, progress=prog, stop=lambda: getattr(self, '_tidy_stop', False))
        def done(r):
            self._tidy_busy = False; self.tidy_stop_btn.setEnabled(False); self.tidy_scan_btn.setEnabled(True)
            if isinstance(r, dict) and r.get('error'): self.tidy_prog.setText('<span style="color:#ff4d6d">整理中斷：' + r['error'] + '</span>')
            else:
                msg = f'完成 {r["ok"]} 項' + (f'，其中 {r["conv"]} 個 FLV 資料夾已送去「FLV 待處理」轉檔' if r.get('conv') else '') + (f'，清掉 {r["removed"]} 個空資料夾' if r.get('removed') else '')
                if r.get('fail'): msg += f'；<span style="color:#f0ad4e">{len(r["fail"])} 項沒做（檔案留在原處）：' + '、'.join(f'{a}（{b}）' for a, b in r['fail'][:8]) + '</span>'
                self.tidy_prog.setText(msg)
            try: self._last_live_cache = None; self._bg_refresh_last['sessions'] = 0; self._web_mi_cache = None
            except Exception: pass
            self._tidy_data = None; self._tidy_do_scan()
        self._bg(work, done)

    def _tidy_do_undo(self):
        logs = self._tidy_logs()
        if not logs or self._tidy_busy: return
        if QMessageBox.question(self, '還原', f'把上次重整（{logs[-1].stem[3:]}）搬動過的檔案全部放回原位？') != QMessageBox.Yes: return
        self._tidy_busy = True
        def done(r):
            self._tidy_busy = False
            if isinstance(r, dict): self.tidy_prog.setText('還原失敗：' + str(r.get('error'))); return
            n, f = r; self.tidy_prog.setText(f'已放回 {n} 個檔案。' + (f' {len(f)} 個沒放回：' + '、'.join(f'{a}（{b}）' for a, b in f[:8]) if f else ''))
            self._tidy_data = None; self._tidy_do_scan()
        self._bg(lambda: self._tidy_undo(logs[-1]), done)

    def _clean_dir_size(self, d):
        n = b = 0; newest = 0.0
        try:
            for root, _dirs, files in os.walk(d):
                for f in files:
                    try: st = os.stat(os.path.join(root, f)); n += 1; b += st.st_size; newest = max(newest, st.st_mtime)
                    except Exception: pass
        except Exception: pass
        return n, b, newest

    def _clean_scan(self):
        """Worker thread: what can be cleaned (nothing is touched)."""
        now = time.time(); act = self._clean_active_logs()
        txt = []
        for d in self._clean_txt_dirs():
            n, b, nw = self._clean_dir_size(d)
            m = re.search(r'_session(\d+)_(\d{8})_(\d{6})$', d.name)
            try: t = datetime.strptime(m.group(2) + m.group(3), '%Y%m%d%H%M%S').timestamp() if m else (nw or now)
            except Exception: t = nw or now
            txt.append({'p': str(d), 'name': d.name, 'files': n, 'bytes': b, 't': t, 'busy': str(d) in act or (now - nw < 1800 if nw else False)})
        logs = []
        try:
            for e in os.scandir(LOG_DIR):
                if not e.is_file(follow_symlinks=False): continue
                ext = os.path.splitext(e.name)[1].lower()
                if ext not in ('.txt', '.jsonl', '.log'): continue
                st = e.stat(); logs.append({'name': e.name, 'bytes': st.st_size, 'mt': st.st_mtime, 'note': self.CLEAN_LOG_NOTE.get(e.name, '')})
        except Exception: pass
        logs.sort(key=lambda x: -x['bytes'])
        ws = self._ws_list()
        roster = {u.lower() for u in self._roster_ids()} if hasattr(self, '_roster_ids') else set()
        av = []
        try:
            for f in avatar_dir().glob('*.jpg'):
                if f.stem.lower() not in roster: av.append({'p': str(f), 'bytes': f.stat().st_size})
        except Exception: pass
        return {'t': now, 'txt': sorted(txt, key=lambda x: -x['t']), 'logs': logs, 'ws': ws, 'avatars': av, 'txt_off': True}

    def _clean_log_file(self, name, mode):
        """Keep the last N days / slim old entries / clear. Returns (bytes before, bytes after)."""
        p = Path(LOG_DIR) / name
        if not p.is_file() or not mode: return (0, 0)
        before = p.stat().st_size
        if mode == 'clear':
            p.write_text('', encoding='utf-8'); return (before, 0)
        days = int(re.sub(r'\D', '', mode) or 30); cut = time.time() - days * 86400; slim = mode.startswith('s')
        tmp = p.with_name(p.name + '.clean.tmp')
        if name.endswith('.jsonl'):
            if name == 'merge_speed_log.jsonl' and slim:
                lines = p.read_text(encoding='utf-8', errors='replace').splitlines()[-300:]
                tmp.write_text('\n'.join(lines) + ('\n' if lines else ''), encoding='utf-8')
            else:
                hours = {}
                with open(p, 'r', encoding='utf-8', errors='replace') as fi, open(tmp, 'w', encoding='utf-8') as fo:
                    for ln in fi:
                        try: r = json.loads(ln); t = float(r.get('t') or 0)
                        except Exception: continue
                        if t >= cut: fo.write(json.dumps(r, ensure_ascii=False) + '\n'); continue
                        if slim and name == 'net_history.jsonl':          # old minutes → one row per hour (averages / maxima)
                            h = int(t // 3600) * 3600; a = hours.setdefault(h, {'n': 0, 'rx': 0.0, 'tx': 0.0, 'vr': 0.0, 'live': 0, 'rec': 0})
                            a['n'] += 1; a['rx'] += r.get('rx', 0) or 0; a['tx'] += r.get('tx', 0) or 0; a['vr'] += r.get('vr', 0) or 0
                            a['live'] = max(a['live'], r.get('live', 0) or 0); a['rec'] = max(a['rec'], r.get('rec', 0) or 0)
                        elif slim: fo.write(json.dumps(r, ensure_ascii=False) + '\n')     # other jsonl: slim = keep (they are small)
                if hours:
                    body = tmp.read_text(encoding='utf-8')
                    old = ''.join(json.dumps({'t': h + 1800, 'rx': round(a['rx'] / a['n']), 'tx': round(a['tx'] / a['n']), 'live': a['live'], 'rec': a['rec'],
                                              'vr': round(a['vr'] / a['n']), 'hourly': 1}) + '\n' for h, a in sorted(hours.items()))
                    tmp.write_text(old + body, encoding='utf-8')
        else:
            with open(p, 'r', encoding='utf-8', errors='replace') as fi, open(tmp, 'w', encoding='utf-8') as fo:
                cur_t = None; head = True
                for ln in fi:
                    t = self._clean_line_time(ln)
                    if t is not None: cur_t = t; head = True
                    elif ln.strip(): head = False
                    if cur_t is None or cur_t >= cut: fo.write(ln)
                    elif slim and t is not None: fo.write(ln if len(ln) < 400 else ln[:400] + '…\n')    # old: only the dated first line of each entry
        os.replace(tmp, p)
        return (before, p.stat().st_size)

    def _clean_run(self, plan, progress):
        """plan = {'txt': [paths], 'logs': {name: mode}, 'avatars': [paths]}. Deletes / trims; returns a summary."""
        res = {'txt': 0, 'txt_bytes': 0, 'logs': [], 'avatars': 0, 'fail': []}
        act = self._clean_active_logs(); L = list(plan.get('txt') or [])
        for i, d in enumerate(L):
            if progress and i % 10 == 0: progress(f'刪除文字備份 {i}/{len(L)}')
            d = Path(d)
            try:
                if str(d) in act or not d.is_dir() or d.parent != Path(LOG_DIR) or not (self.CLEAN_TXT_RE.match(d.name) or d.name == '_league_probe'): continue
                _n, b, _nw = self._clean_dir_size(d); shutil.rmtree(d); res['txt'] += 1; res['txt_bytes'] += b
            except Exception as ex: res['fail'].append((d.name, str(ex)))
            time.sleep(0.005)                                               # gentle on the hard disk
        for name, mode in (plan.get('logs') or {}).items():
            if progress: progress(f'整理紀錄檔 {name}')
            try: a, b = self._clean_log_file(name, mode); res['logs'].append((name, a, b))
            except Exception as ex: res['fail'].append((name, str(ex)))
        for f in plan.get('avatars') or []:
            try:
                f = Path(f)
                if f.parent == avatar_dir() and f.suffix.lower() == '.jpg': f.unlink(); res['avatars'] += 1
            except Exception as ex: res['fail'].append((Path(f).name, str(ex)))
        try:
            with open(LOG_DIR / 'update_log.txt', 'a', encoding='utf-8') as fh:
                fh.write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] 清理工具：文字備份 {res["txt"]} 個（{res["txt_bytes"] / 1e6:,.0f} MB）、紀錄檔 {len(res["logs"])} 個、頭像 {res["avatars"]} 個，失敗 {len(res["fail"])}\n')
        except Exception: pass
        return res

    def _dbmove_do(self, to, why):
        """Manual move: make the setting agree (so the night job doesn't move it straight back), then request + restart."""
        if (to == 'ssd') != bool(self.cfg('db.on_ssd')):
            try:
                self._cfg['db.on_ssd'] = (to == 'ssd'); saved = dict(getattr(self, '_cfg_saved', None) or self._cfg); saved['db.on_ssd'] = (to == 'ssd')
                self._cfg_saved = saved; self.ui_settings.setValue('cfg_v1', json.dumps(saved, ensure_ascii=False)); self._write_portable_settings()
            except Exception: pass
        self._restart_report_write(why, 'db')
        return self._dbmove_request(to, why)

    def _mig_load(self):
        rt_ = self._mig_rt(); c_ = rt_.get('S_c')
        if c_ and time.time() - c_[0] < 1.0: return dict(c_[1])                   # V1.1.11 1 秒內直接用（小檔一秒要看幾十次）
        try: S = json.loads(self._mig_path().read_text(encoding='utf-8'))
        except Exception: S = {}
        if not isinstance(S, dict): S = {}
        S.setdefault('src', 'E:'); S.setdefault('dst', 'R:'); S.setdefault('phase', 'idle'); S.setdefault('mbps', 50); S.setdefault('errors', [])
        rt_['S_c'] = (time.time(), dict(S))
        return S

    def _mig_upd(self, **kw):
        lk = self._mig_rt()['lk']
        with lk:
            self._mig_rt()['S_c'] = None
            S = self._mig_load(); S.update(kw)
            try:
                p = self._mig_path(); p.parent.mkdir(parents=True, exist_ok=True); t = p.with_suffix('.tmp')
                t.write_text(json.dumps(S, ensure_ascii=False), encoding='utf-8'); os.replace(str(t), str(p))
            except Exception: pass
            self._mig_rt()['S_c'] = (time.time(), dict(S))
            return S

    def _mig_rt(self):
        app = QApplication.instance(); rt = getattr(app, '_tlm_mig_rt', None) if app is not None else self.__dict__.get('_mig_rt_')
        if rt is None:
            rt = {'running': False, 'in_pass': False, 'stop': False, 'cur': '', 'why': '', 'spd': 0.0, 'pass': {}, 'passes': 0, 'lk': threading.RLock(), 'cache': None, 'final': ''}
            try:
                if app is not None: setattr(app, '_tlm_mig_rt', rt)
                else: self.__dict__['_mig_rt_'] = rt
            except Exception: self.__dict__['_mig_rt_'] = rt
        return rt

    def _mig_db(self):
        con = sqlite3.connect(str(Path(PACKAGE_ROOT) / '_DB_SSD' / 'mig_er.sqlite3'), timeout=30)
        con.execute('PRAGMA journal_mode=WAL'); con.execute('PRAGMA synchronous=NORMAL')
        con.execute('CREATE TABLE IF NOT EXISTS f(rel TEXT PRIMARY KEY, size INTEGER, mtime REAL, t REAL)')
        for c_ in ('crc INTEGER', 'v2 REAL'):                                    # V1.1.10 複製時的指紋、二次比對過的時間
            try: con.execute(f'ALTER TABLE f ADD COLUMN {c_}')
            except Exception: pass
        return con

    def _mig_pause_why(self, final):
        S = self._mig_load()
        if S.get('phase') not in ('copy', 'final', 'cleaning', 'switched', 'verify') or _app_closing(): return 'stop'
        if self._mig_rt().get('stop'): return 'stop'
        if S.get('phase') in ('switched', 'verify'): return ''                                # V1.1.20 切換後的收尾：只聽「停」，其他不等（錄影已經在 R）
        if S.get('paused') and not final: return '你按了暫停'
        try:
            T = _Thermal.get()
            if T.hot(): return f'顯示卡 {T.gtemp:.0f}°C 太熱'
            # V1.1.12 斷電警報不再整個停（複製幾乎不吃 CPU）：改成 _mig_lim 降速
        except Exception: pass
        try:
            if not final and _HddLane.get().cur is not None: return '錄好的影片正在搬進硬碟（讓它先）'
        except Exception: pass
        try:
            d = (self.sysmon.data or {}) if getattr(self, 'sysmon', None) else {}
            cpu = d.get('cpu')
            if cpu is not None and float(cpu) > 92: return f'CPU {float(cpu):.0f}% 很忙'
            # V1.1.12 不再看 E／R 忙碌度暫停：忙的大多是搬硬碟自己，會一停一走、調快反而變慢（錄好的影片搬進硬碟時上面已經會讓）
        except Exception: pass
        try:
            mf_ = float(S.get('min_free_gb') or 30)
            if shutil.disk_usage(self._mig_root(S['dst'])).free < mf_ * 1024 ** 3: return f"{S['dst']} 剩不到 {mf_:.0f} GB"
        except Exception: return f"找不到 {S['dst']}"
        return ''

    def _mig_junk_kind(self, nm, names_lower, sp, st):
        """V1.1.12 不搬的垃圾：'tmp'＝寫到一半的暫存檔；'flv_done'＝旁邊已經有轉好的同名 MP4（夠大、比較新）的 FLV；其他回 ''."""
        n = nm.lower()
        if n.endswith(self.MIG_TMP_EXT): return 'tmp'
        if n.endswith('.flv') and (n[:-4] + '.mp4') in names_lower and sp is not None:
            try:
                fz = st or os.stat(sp); mz = os.stat(sp[:-4] + '.mp4')
                if mz.st_size >= fz.st_size * 0.3 and mz.st_mtime >= fz.st_mtime: return 'flv_done'
            except Exception: pass
        return ''

    def _mig_lim(self, S):
        """這次可以用多快（B/s）。V1.1.18：不再因為斷電警報限速（使用者：斷電是 CPU 電壓，已在 BIOS 處理）；
        改看 E／R 的忙碌度：最近 20 秒任一顆平均 ≥ 95% → 每 4 秒慢慢降 15%（最低設定的 15%），兩顆都 < 85% → 每 4 秒升回 10%。不會停。"""
        S = S or self._mig_load(); v = max(5.0, float(S.get('mbps') or 50)); rt = self._mig_rt()
        if S.get('phase') in ('switched', 'verify') and (rt.get('tail') or {}).get('fast'): rt['slow'] = None; return 400 * 1024 * 1024   # V1.1.20 按了「收尾」：全速
        try:
            now = time.time(); f = float(rt.get('bzf') or 1.0)
            if now - float(rt.get('bz_t') or 0) >= 4:
                rt['bz_t'] = now
                H = [h for h in (rt.get('hist') or [])[-5:] if now - h.get('t', 0) < 30]
                def av(k):
                    x = [h.get(k) for h in H if h.get(k) is not None]; return sum(x) / len(x) if x else None
                sb, db = av('sb'), av('db'); hi = max([x for x in (sb, db) if x is not None] or [0])
                if hi >= 95: f = max(0.15, f * 0.85)
                elif hi < 85: f = min(1.0, f * 1.1)
                rt['bzf'] = f; rt['bz_hi'] = round(hi)
            rt['slow'] = {'mbps': round(v * f, 1), 'busy': rt.get('bz_hi')} if f < 0.99 else None
            v = v * f
        except Exception: pass
        return v * 1024 * 1024

    def _mig_gate(self, final):
        """要暫停就在這裡等（每 2 秒看一次）；要停就丟 StopIteration."""
        rt = self._mig_rt()
        while True:
            w = self._mig_pause_why(final)
            if w == 'stop': raise StopIteration
            if not w: rt['why'] = ''; return
            rt['why'] = w; time.sleep(2)

    def _mig_copy(self, sp, dp, st, final):
        """一個檔：寫到 .tkmig → fsync → 讀回來比對 CRC → 設時間 → 改名成正式檔。斷電只會留下 .tkmig（下次刪掉重來）."""
        rt = self._mig_rt(); S = self._mig_load(); lim = self._mig_lim(S)
        dp.parent.mkdir(parents=True, exist_ok=True)
        tmp = dp.with_name(dp.name + '.tkmig')
        try: tmp.unlink()
        except Exception: pass
        cf = {'rel': str(dp.relative_to(self._mig_root(S['dst']))) if str(dp).startswith(self._mig_root(S['dst'])) else dp.name, 'size': st.st_size, 'done': 0, 'stage': '複製', 't0': time.time(), 'spd': 0.0}
        rt['curf'] = cf
        crc = 0; n = 0; t0 = time.time(); win_t = time.time(); win_b = 0; last_gate = 0
        try:
            with open(sp, 'rb') as fi, open(tmp, 'wb') as fo:
                while True:
                    if time.time() - last_gate > 1: self._mig_gate(final); last_gate = time.time()
                    b = fi.read(8 << 20)
                    if not b: break
                    fo.write(b); crc = zlib.crc32(b, crc); n += len(b); win_b += len(b); cf['done'] = n; cf['spd'] = n / max(0.001, time.time() - cf['t0'])
                    el = time.time() - win_t; need = win_b / lim
                    if need > el: time.sleep(need - el)
                    if time.time() - win_t > 3:
                        sp_ = win_b / max(0.001, time.time() - win_t); rt['spd'] = sp_ if not rt.get('spd') else rt['spd'] * 0.7 + sp_ * 0.3; win_t = time.time(); win_b = 0
                        lim = self._mig_lim()                                       # V1.1.18 忙碌度變了就跟著調
                fo.flush(); os.fsync(fo.fileno())
            if n != st.st_size or tmp.stat().st_size != n: raise OSError(f'大小不對（{n} / {st.st_size}）')
            t_copy = time.time() - cf['t0']; cf['stage'] = '比對'; cf['done'] = 0; t_v0 = time.time()
            c2 = 0
            with open(tmp, 'rb') as f2:
                while True:
                    b = f2.read(8 << 20)
                    if not b: break
                    c2 = zlib.crc32(b, c2); cf['done'] += len(b)
            if c2 != crc: raise OSError('讀回來比對不一樣')
            st2 = os.stat(sp)
            if st2.st_size != st.st_size or abs(st2.st_mtime - st.st_mtime) > 1: raise OSError('複製中途原檔被改了（下一輪再複製）')
            os.utime(tmp, (st.st_atime, st.st_mtime))
            self._mig_ctime(tmp, st)
            os.replace(str(tmp), str(dp))
            rt['last_crc'] = crc
            acc = rt.setdefault('acc', [0, 0.0, 0]); acc[0] += n; acc[1] += time.time() - cf['t0']; acc[2] += 1   # V1.1.11 統計先記在記憶體，10 秒存一次
            if time.time() - float(rt.get('acc_t') or 0) > 10: self._mig_flush()
            rc = rt.setdefault('recent', []); rc.append({'rel': cf['rel'], 'size': n, 'tc': round(t_copy, 1), 'tv': round(time.time() - t_v0, 1), 't': time.time()}); del rc[:-40]
        except BaseException:
            try: tmp.unlink()
            except Exception: pass
            raise
        finally: rt['curf'] = None
        return n

    def _mig_flush(self):
        rt = self._mig_rt(); acc = rt.get('acc') or [0, 0.0, 0]; rt['acc_t'] = time.time()
        if not acc[2]: return
        rt['acc'] = [0, 0.0, 0]; S2 = self._mig_load()
        self._mig_upd(tot_b=int(S2.get('tot_b') or 0) + acc[0], tot_s=float(S2.get('tot_s') or 0) + acc[1], tot_n=int(S2.get('tot_n') or 0) + acc[2])

    def _mig_pass(self, final):
        """掃整顆來源硬碟一次 → 列出要搬的（沒複製過／改過的）→ V1.1.11 大檔先搬、小檔最後；
        複製過但來源刪掉的 → R 上那份也刪（只刪自己複製的、而且整輪都列得到才刪）."""
        rt = self._mig_rt(); S = self._mig_load(); src = self._mig_root(S['src']); dst = self._mig_root(S['dst'])
        con = self._mig_db(); seen = set(); bad_dirs = []; R = {'copied': 0, 'bytes': 0, 'recent': 0, 'err': 0, 'files': 0, 'deleted': 0, 't0': time.time(), 'done': False, 'todo': 0, 'todo_b': 0}
        rt['in_pass'] = True; rt['pass'] = R; last_commit = time.time(); pend = 0
        try:
            if not os.path.isdir(src) or not os.path.isdir(dst):
                rt['why'] = f'找不到 {src} 或 {dst}（硬碟沒接上？）'; R['missing'] = True; return R
            rows = {r[0]: (r[1], r[2]) for r in con.execute('SELECT rel, size, mtime FROM f')}
            def onerr(e): bad_dirs.append(str(getattr(e, 'filename', '') or ''))
            todo = []; R['scanning'] = True; lg = 0; JK = {}
            for dp_, dirs, files in os.walk(src, onerror=onerr):
                if dp_.rstrip('\\/') == src.rstrip('\\/'): dirs[:] = [d for d in dirs if d.lower() not in self.MIG_SKIP]
                rel_d = os.path.relpath(dp_, src)
                if rel_d != '.':
                    try: os.makedirs(os.path.join(dst, rel_d), exist_ok=True)
                    except Exception: pass
                if time.time() - lg > 1:
                    lg = time.time(); rt['why'] = f"掃描 {S['src']} 找要搬的（已看 {R['files']:,} 個、要搬 {len(todo):,} 個）"
                    w_ = self._mig_pause_why(final)
                    if w_ == 'stop': raise StopIteration
                    while w_ == '你按了暫停':                                       # V1.1.12 掃描中按暫停也馬上停
                        rt['why'] = '你按了暫停（掃描到一半）'; time.sleep(2); w_ = self._mig_pause_why(final)
                        if w_ == 'stop': raise StopIteration
                low_ = {x.lower() for x in files}
                for nm in files:
                    sp = os.path.join(dp_, nm); rel = os.path.relpath(sp, src)
                    if nm.lower().endswith(self.MIG_TMP_EXT):                  # V1.1.12 寫到一半的暫存檔：不搬，記成垃圾（清空 E 時一起刪）
                        try: z_ = os.path.getsize(sp)
                        except Exception: z_ = 0
                        J = JK.setdefault('tmp', [0, 0, []]); J[0] += 1; J[1] += z_; J[2].append(rel) if len(J[2]) < 20 else None; continue
                    try: st = os.stat(sp)
                    except Exception: seen.add(rel.lower()); continue
                    if nm.lower().endswith('.flv'):
                        if self._mig_junk_kind(nm, low_, sp, st) == 'flv_done':   # 已經轉成 MP4 的 FLV：不搬（以前搬過去的那份會從 R 刪掉）
                            J = JK.setdefault('flv_done', [0, 0, []]); J[0] += 1; J[1] += st.st_size; J[2].append(rel) if len(J[2]) < 20 else None; continue
                        J = JK.setdefault('flv_todo', [0, 0, []]); J[0] += 1; J[1] += st.st_size; J[2].append(rel) if len(J[2]) < 20 else None
                    seen.add(rel.lower()); R['files'] += 1
                    rw = rows.get(rel)
                    if rw and rw[0] == st.st_size and abs(rw[1] - st.st_mtime) < 2: continue    # V1.1.12 清單一樣就跳過（不再每個去 R 查，掃描快一倍；R 上的在二次比對時會全部讀過）
                    dp = Path(dst) / rel
                    try: dz = dp.stat()
                    except Exception: dz = None
                    if dz and dz.st_size == st.st_size and abs(dz.st_mtime - st.st_mtime) < 2:      # 已經複製好、清單還沒記（斷電在改名後）
                        con.execute('INSERT OR REPLACE INTO f(rel, size, mtime, t, crc, v2) VALUES(?,?,?,?,NULL,NULL)', (rel, st.st_size, st.st_mtime, time.time())); pend += 1; continue
                    if time.time() - st.st_mtime < (20 if final else 180): R['recent'] += 1; continue       # 還在寫
                    todo.append((st.st_size, rel, sp))
            con.commit(); pend = 0
            self._mig_upd(junk={k: [v[0], v[1], v[2]] for k, v in JK.items()}, junk_t=time.time())
            todo.sort(key=lambda x: -x[0]); R['scanning'] = False; R['todo'] = len(todo); R['todo_b'] = sum(x[0] for x in todo)
            rt['why'] = ''
            for z, rel, sp in todo:
                try: st = os.stat(sp)
                except Exception: continue                                     # 掃完之後被刪了
                if time.time() - st.st_mtime < (20 if final else 180): R['recent'] += 1; continue
                dp = Path(dst) / rel; rt['cur'] = rel
                try:
                    self._mig_gate(final)
                    n = self._mig_copy(sp, dp, st, final)
                    con.execute('INSERT OR REPLACE INTO f(rel, size, mtime, t, crc, v2) VALUES(?,?,?,?,?,NULL)', (rel, st.st_size, st.st_mtime, time.time(), rt.get('last_crc'))); pend += 1
                    if pend >= 200 or time.time() - last_commit > 3: con.commit(); pend = 0; last_commit = time.time()   # 小檔一批一批記（斷電沒記到的：下次看到 R 上一樣大、時間一樣就補記，不重抄）
                    R['copied'] += 1; R['bytes'] += n; R['todo_b'] = max(0, R['todo_b'] - n); (rt.get('failed') or {}).pop(rel, None)
                except StopIteration: raise
                except Exception as ex:
                    R['err'] += 1; self._mig_err(f'{rel}：{ex}'); rt.setdefault('failed', {})[rel] = str(ex)[:120]
                rt['cur'] = ''
            con.commit(); pend = 0
            R['done'] = True
            self._mig_upd(src_files=R['files'])
            if S.get('phase') == 'copy' and not S.get('tail_t') and not bad_dirs and len(seen) >= max(1, int(len(rows) * 0.5)):   # 整輪都列得到才處理「來源刪掉的」；V1.1.20 切換後不做
                for rel, (z, mt) in rows.items():
                    if rel.lower() in seen: continue
                    dp = Path(dst) / rel
                    try:
                        dz = dp.stat()
                        if dz.st_size == z and abs(dz.st_mtime - mt) < 2: dp.unlink(); R['deleted'] += 1
                    except FileNotFoundError: pass
                    except Exception: continue
                    con.execute('DELETE FROM f WHERE rel=?', (rel,))
                con.commit()
            elif bad_dirs: self._mig_err(f'有 {len(bad_dirs)} 個資料夾讀不到（這輪不處理刪掉的）：{bad_dirs[0]}')
        except StopIteration: pass
        finally:
            try: con.commit()
            except Exception: pass
            rt['in_pass'] = False; rt['cur'] = ''; R['t1'] = time.time(); R['scanning'] = False
            try: self._mig_flush()
            except Exception: pass
            try: con.close()
            except Exception: pass
            rt['cache'] = None
        return R

    def _mig_crc(self, p, lim, tag):
        """讀一個檔算 CRC32（限速、每秒看一次要不要停）."""
        rt = self._mig_rt(); c = 0; n = 0; t0 = time.time(); lg = 0
        with open(p, 'rb') as f:
            while True:
                if time.time() - lg > 1: self._mig_gate(); lg = time.time()
                b = f.read(8 << 20)
                if not b: break
                c = zlib.crc32(b, c); n += len(b)
                vc = rt.get('vcur')
                if vc: vc['done'] = vc.get('base', 0) + n
                if lim:
                    need = n / lim; el = time.time() - t0
                    if need > el: time.sleep(need - el)
        return c, n

    def _mig_verify_pass(self):
        """V1.1.10 二次比對：複製好的、還沒二次比對過的，R 上那份再讀一次跟複製時的指紋比（舊的沒有指紋 → E、R 都讀來比）。
        一樣 → 記 v2（清空 E 時可以直接刪）；不一樣 → R 那份刪掉、從清單拿掉（下一輪重新複製）。E 的檔不動."""
        rt = self._mig_rt(); S = self._mig_load(); src = self._mig_root(S['src']); dst = self._mig_root(S['dst'])
        lim = self._mig_lim(S); V = {'ok': 0, 'bad': 0, 'bytes': 0}
        con = self._mig_db()
        try:
            rows = con.execute('SELECT rel, size, mtime, crc FROM f WHERE v2 IS NULL ORDER BY t').fetchall()
            for rel, z, mt, crc in rows:
                sp = Path(src) / rel; dp = Path(dst) / rel
                try:
                    ss = sp.stat(); ds = dp.stat()
                except Exception: continue
                if ss.st_size != z or abs(ss.st_mtime - mt) > 2 or ds.st_size != z: continue      # E 改過了：下一輪複製會處理
                rt['vcur'] = {'rel': rel, 'size': z * (1 if crc is not None else 2), 'done': 0, 'base': 0, 't0': time.time()}
                try:
                    if crc is None:
                        c1, _ = self._mig_crc(sp, lim); rt['vcur']['base'] = z
                    else: c1 = crc
                    c2, _ = self._mig_crc(dp, lim)
                except StopIteration: raise
                except Exception as ex: self._mig_err(f'二次比對讀不到 {rel}：{ex}'); continue
                finally: rt['vcur'] = None
                if c1 == c2:
                    con.execute('UPDATE f SET crc=?, v2=? WHERE rel=?', (c1, time.time(), rel)); con.commit(); V['ok'] += 1; V['bytes'] += z
                else:
                    try: dp.unlink()
                    except Exception: pass
                    con.execute('DELETE FROM f WHERE rel=?', (rel,)); con.commit(); V['bad'] += 1
                    self._mig_err(f'二次比對不一樣（R 上那份已刪，下一輪重新複製）：{rel}')
        except StopIteration: pass
        finally:
            rt['vcur'] = None; rt['cache'] = None
            try: con.close()
            except Exception: pass
        if V['ok'] or V['bad']: self._wd_log(f"💽 搬硬碟：二次比對 {V['ok']} 個沒問題（{V['bytes'] / 1e9:.1f} GB）、{V['bad']} 個不一樣（會重新複製）")
        return V

    def _mig_loop(self):
        rt = self._mig_rt()
        if rt.get('running'): return
        rt['running'] = True; rt['stop'] = False; rt['code_ver'] = self.MIG_VER
        try:
            while not _app_closing():
                S = self._mig_load()
                if S.get('phase') != 'copy' or rt.get('code_ver') != self.MIG_VER: break
                if S.get('paused'): rt['why'] = '你按了暫停'; time.sleep(5); continue
                try: R = self._mig_pass()
                except Exception as ex: self._mig_err(f'這一輪出錯（等一下再試）：{ex}'); R = {}
                if R.get('missing'): time.sleep(60); continue
                if R.get('done'):
                    rt['passes'] = rt.get('passes', 0) + 1
                    self._mig_upd(last_pass={k: R[k] for k in ('copied', 'bytes', 'recent', 'err', 'files', 'deleted', 't0', 't1') if k in R}, passes=int(self._mig_load().get('passes') or 0) + 1)
                    if R['copied'] or R['deleted']: self._wd_log(f"💽 搬硬碟：這一輪複製 {R['copied']} 個（{R['bytes'] / 1e9:.1f} GB）、刪 {R['deleted']} 個，錯誤 {R['err']}")
                    S_ = self._mig_load()
                    if S_.get('auto_switch', True) and not S_.get('auto_sw_t') and S_.get('phase') == 'copy':   # V1.1.20 第一輪搬完自動切換到 R（使用者：越早寫進 R 越好）
                        self._mig_upd(auto_sw_t=time.time()); self._wd_log('💽 搬硬碟：第一輪搬完，自動切換到 R（之後新的錄影都直接進 R；E 上搬好的會逐一確認後刪掉）')
                        r_ = self._mig_set({'op': 'final'})
                        if r_.get('ok'): break
                        self._mig_err(f"自動切換沒成功：{r_.get('message')}")
                if R.get('done') and not R.get('copied') and self._mig_load().get('phase') == 'copy':   # V1.1.10 這輪沒東西可搬 → 趁閒做二次比對
                    try: self._mig_verify_pass()
                    except Exception as ex: self._mig_err(f'二次比對出錯：{ex}')
                gap_ = 600 if (R.get('copied') or R.get('deleted') or R.get('recent')) else 1800   # 沒東西可搬就 30 分鐘才再掃（少讀 E）
                t0 = time.time(); rt['why'] = f'等下一輪（{gap_ // 60} 分鐘後再看有沒有新的）'
                while time.time() - t0 < gap_ and self._mig_load().get('phase') == 'copy' and not rt.get('kick') and not _app_closing(): time.sleep(3)
                rt['kick'] = False
        finally:
            rt['running'] = False; rt['why'] = ''

    def _mig_start_loop(self):
        rt = self._mig_rt()
        if rt.get('running') and rt.get('code_ver') != self.MIG_VER:           # 舊版的執行緒還在跑 → 讓它做完手上那個檔、停下，新版接手
            if not rt.get('handing'): threading.Thread(target=self._mig_handoff, name='TikLiveMigHand', daemon=True).start()
        else: threading.Thread(target=self._mig_loop, name='TikLiveMigER', daemon=True).start()
        self._mig_sampler()

    def _mig_handoff(self):
        rt = self._mig_rt()
        if self._mig_load().get('phase') != 'copy': return
        rt['handing'] = True
        try:
            rt['stop'] = True; self._mig_upd(phase='handoff'); t0 = time.time()
            while rt.get('running') and time.time() - t0 < 900: time.sleep(1)
            rt['running'] = False; rt['stop'] = False
            self._mig_upd(phase='copy')
            threading.Thread(target=self._mig_loop, name='TikLiveMigER', daemon=True).start()
            self._wd_log('💽 搬硬碟：換成新版繼續複製')
        finally: rt['handing'] = False

    def _mig_eta_loop(self):
        """V1.1.17 預計完成用「最近 1 小時真的在搬的速度」：每 60 秒記一次已複製量（記憶體，留 3 小時）。
        斷電、關程式、暫停那段沒有取樣（前後差超過 3 分鐘、或暫停中）→ 不算進去，不會被拉低."""
        rt = self._mig_rt()
        if rt.get('eh_on'): return
        rt['eh_on'] = True
        def run_():
            try:
                while not _app_closing():
                    S = self._mig_load()
                    if S.get('phase') != 'copy': break
                    cf = rt.get('curf') or {}
                    tb = int(S.get('tot_b') or 0) + int((rt.get('acc') or [0])[0]) + int(cf.get('done') or 0 if cf.get('stage') == '複製' else 0)
                    E = rt.setdefault('eh', []); E.append((time.time(), tb, bool(S.get('paused')))); del E[:-200]
                    time.sleep(60)
            finally: rt['eh_on'] = False
        threading.Thread(target=run_, name='TikLiveMigEta', daemon=True).start()

    def _mig_eta_rate(self, win):
        """最近 win 秒內、真的在搬的那幾段的平均速度；回傳 (速度, 算進去幾秒)."""
        E = list(self._mig_rt().get('eh') or []); now = time.time(); b = s = 0.0
        for (t0, b0, p0), (t1, b1, p1) in zip(E, E[1:]):
            if now - t1 > win or t1 - t0 > 180 or p0 or p1 or b1 < b0: continue
            b += b1 - b0; s += t1 - t0
        return (b / s if s > 0 else 0.0), s

    def _mig_del_ok(self, S, rel):
        """切換後可以刪的 E 檔：舊的影片資料夾、錄音資料夾，或程式資料夾以外的。
        程式資料夾裡其他的（設定、頭像、禮物圖…）重開之前程式還在讀 E 那份 → 只複製、不刪（R 上都有一份）."""
        src = self._mig_root(S['src']); p = os.path.normcase(os.path.join(src, rel))
        pk = os.path.normcase(str(PACKAGE_DIR))
        keep = [os.path.normcase(str(S.get('video_old') or '')), os.path.normcase(str(PACKAGE_DIR / 'TikLiveMonitor_History_M4A')), os.path.normcase(str(PACKAGE_DIR / 'TikLiveMonitor_History_MP3'))]
        if any(k and (p == k or p.startswith(k.rstrip('\\/') + os.sep)) for k in keep): return True
        if os.path.splitdrive(pk)[0].upper() != os.path.splitdrive(p)[0].upper(): return True
        return not (p == pk or p.startswith(pk.rstrip('\\/') + os.sep))

    def _mig_tail_once(self):
        """補複製（切換後才變的）→ 逐一確認 → 刪 E 上搬好的。回傳這次的結果."""
        rt = self._mig_rt(); S = self._mig_load(); a, b = S['src'], S['dst']; src = self._mig_root(a); dst = self._mig_root(b)
        T = rt.setdefault('tail', {}); fast = bool(T.get('fast')); T.update(stage='補複製', t0=T.get('t0') or time.time(), err=0)
        if not os.path.isdir(src): T.update(stage='done', gone=True, msg=f'{a} 已經不在了'); return T
        if not os.path.isdir(dst): T.update(stage='wait', msg=f'找不到 {b}（硬碟沒接上？）'); return T
        if not S.get('tail_t'): self._mig_upd(tail_t=time.time())
        R = self._mig_pass(final=True); T['copied'] = int(T.get('copied') or 0) + int(R.get('copied') or 0); T['err'] = int(R.get('err') or 0)
        if self._mig_load().get('phase') != 'switched': return T
        T['stage'] = '確認後刪除'; stable = 60 if fast else 1800; now = time.time()
        con = self._mig_db(); rows = list(con.execute('SELECT rel, size, mtime, crc FROM f')); con.close()
        nd = bd = nk = kb = 0
        for rel, z, mt, crc in rows:
            if self._mig_load().get('phase') != 'switched' or _app_closing(): break
            sp = os.path.join(src, rel)
            try: st = os.stat(sp)
            except FileNotFoundError: continue
            except Exception: continue
            if not self._mig_del_ok(S, rel): nk += 1; kb += st.st_size; continue
            if st.st_size != z or abs(st.st_mtime - mt) >= 2 or now - st.st_mtime < stable: continue      # 搬過之後又改了 → 下一輪重搬
            tp = os.path.join(dst, rel)
            try: tz = os.stat(tp)
            except Exception: continue
            if tz.st_size != z: continue
            try:
                if crc is None:                                                       # 沒有複製當下的指紋：E、R 都讀一次比
                    T['cur'] = rel; c1, _ = self._mig_crc(sp); c2, _ = self._mig_crc(tp)
                    if c1 != c2: self._mig_err(f'收尾比對不一樣，先不刪（下一輪重搬）：{rel}'); con2 = self._mig_db(); con2.execute('DELETE FROM f WHERE rel=?', (rel,)); con2.commit(); con2.close(); continue
                os.remove(sp); nd += 1; bd += z
                if nd % 200 == 0: T.update(deleted=int(T.get('deleted') or 0) + 200, deleted_b=int(T.get('deleted_b') or 0) + bd); bd = 0
            except StopIteration: break
            except FileNotFoundError: continue                                    # V1.1.22
            except Exception as ex: T['err'] = T.get('err', 0) + 1; self._mig_err(f'收尾刪 {rel}：{ex}')
        T['deleted'] = int(T.get('deleted') or 0) + nd % 200; T['deleted_b'] = int(T.get('deleted_b') or 0) + bd; T['cur'] = ''
        # 暫存檔／已轉好的 FLV（垃圾）：放夠久就刪；空資料夾收掉
        try:
            for dp_, dirs, files in os.walk(src, topdown=False):
                rel_d = os.path.relpath(dp_, src)
                if rel_d != '.' and Path(rel_d).parts[0].lower() in self.MIG_SKIP: continue
                low_ = {x.lower() for x in files}
                for nm in files:
                    sp = os.path.join(dp_, nm); rel = os.path.relpath(sp, src)
                    try:
                        st = os.stat(sp)
                        if self._mig_del_ok(S, rel) and now - st.st_mtime > max(stable, 3600 if not fast else 300) and self._mig_junk_kind(nm, low_, sp, st):
                            os.remove(sp); T['junk'] = int(T.get('junk') or 0) + 1
                    except Exception: pass
                if rel_d != '.' and self._mig_del_ok(S, rel_d):
                    try: os.rmdir(dp_)
                    except Exception: pass
        except Exception: pass
        # 還剩多少要處理（可以刪的那些）
        left_n = left_b = 0
        try:
            con = self._mig_db(); man = {r[0].lower(): (r[1], r[2]) for r in con.execute('SELECT rel, size, mtime FROM f')}; con.close()
            for dp_, dirs, files in os.walk(src):
                if dp_.rstrip('\\/') == src.rstrip('\\/'): dirs[:] = [d for d in dirs if d.lower() not in self.MIG_SKIP]
                for nm in files:
                    sp = os.path.join(dp_, nm); rel = os.path.relpath(sp, src)
                    if not self._mig_del_ok(S, rel): continue
                    try: z_ = os.path.getsize(sp)
                    except Exception: continue
                    left_n += 1; left_b += z_
        except Exception: pass
        T.update(left_n=left_n, left_b=left_b, keep_n=nk, keep_b=kb, t_last=time.time())
        try: self._mig_switched_sync()
        except Exception: pass
        T['stage'] = 'idle'
        if nd: self._wd_log(f'💽 搬硬碟收尾：{a} 上確認後刪了 {nd} 個（R 上都有、複製時讀回來比對過），還剩 {left_n} 個要處理')
        return T

    def _mig_tail_verify_once(self):
        """V1.1.21 已經從 R 執行（verify）：E 是外接的舊硬碟，慢慢比對、慢慢刪。
        R 上有一樣大的 → 確認後刪 E（複製時比對過的直接信；沒有指紋的 E、R 都讀一次比）；
        R 上沒有 → 複製到 R 同一個位置再刪；R 上有但不一樣（重開前那幾分鐘 E 上又改過的設定檔）→ 不蓋掉 R 現在在用的，
        放到 R 的「從E槽多出來的」資料夾再刪。全部處理完 → 搬硬碟完成."""
        rt = self._mig_rt(); S = self._mig_load(); a, b = S['src'], S['dst']; src = self._mig_root(a); dst = self._mig_root(b)
        T = rt.setdefault('tail', {}); fast = bool(T.get('fast')); T.update(stage='確認後刪除', t0=T.get('t0') or time.time(), err=0)
        try:                                                                  # V1.1.22 清掉上一版誤報的「找不到檔」
            E0 = S.get('errors') or []; E1 = [e for e in E0 if 'WinError 2' not in str(e[1])]
            if len(E1) != len(E0): self._mig_upd(errors=E1)
        except Exception: pass
        if not os.path.isdir(src):                                            # V1.1.24 外接 E 可能只是短暫斷線：連續 10 分鐘都不在才算拔掉
            T.setdefault('gone_t', time.time())
            if time.time() - T['gone_t'] < 600: T.update(stage='wait', msg=f'{a} 暫時讀不到（外接盒斷線？）'); return T
            T.update(stage='done', gone=True); self._mig_upd(phase='done', t_done=time.time(), clean={'files': int(T.get('deleted') or 0), 'bytes': int(T.get('deleted_b') or 0), 'extra': int(T.get('extra') or 0), 'err': 0, 'junk': int(T.get('junk') or 0), 'gone': True})
            self._wd_log(f'💽 搬硬碟：{a} 已經拔掉，搬硬碟完成'); return T
        T.pop('gone_t', None)
        if not os.path.isdir(dst): T.update(stage='wait'); return T
        walk_err = []                                                         # V1.1.24 列資料夾出錯（E 斷線）→ 這一輪不能算「處理完」
        try: con = self._mig_db(); man = {r[0].lower(): (r[1], r[2], r[3]) for r in con.execute('SELECT rel, size, mtime, crc FROM f')}; con.close()
        except Exception: man = {}
        now = time.time(); stable = 60 if fast else 600; left_n = left_b = 0; nd = bd = 0; broke = False
        for dp_, dirs, files in os.walk(src, onerror=walk_err.append):          # V1.1.27 由上往下走，系統資料夾（回收筒、System Volume Information）直接不進去（進去會「拒絕存取」→ 永遠算不完）
            if self._mig_load().get('phase') != 'verify' or _app_closing(): broke = True; break
            rel_d = os.path.relpath(dp_, src)
            if rel_d == '.': dirs[:] = [x for x in dirs if x.lower() not in self.MIG_SKIP]
            low_ = {x.lower() for x in files}
            for nm in files:
                if self._mig_load().get('phase') != 'verify' or _app_closing(): broke = True; break
                sp = os.path.join(dp_, nm); rel = os.path.relpath(sp, src)
                try: st = os.stat(sp)
                except FileNotFoundError: continue
                except Exception: left_n += 1; continue
                if now - st.st_mtime < stable: left_n += 1; left_b += st.st_size; continue
                try:
                    if self._mig_junk_kind(nm, low_, sp, st):
                        os.remove(sp); T['junk'] = int(T.get('junk') or 0) + 1; continue
                    tp = Path(dst) / rel; T['cur'] = rel
                    try: tz = tp.stat()
                    except Exception: tz = None
                    if tz is not None and tz.st_size == st.st_size:
                        m = man.get(rel.lower())
                        # V1.1.23 搬的時候比對過的直接刪：每個檔都是寫 .tkmig → 讀回來比 CRC → 一樣才改名成正式檔、設成跟 E 一樣的時間，
                        # 所以 R 上「正式檔名、一樣大、時間一樣」＝當時比對過了（不管清單有沒有存指紋）。時間不一樣的才兩邊讀一次比。
                        ok_ = (m and m[2] is not None and m[0] == st.st_size and abs(m[1] - st.st_mtime) < 2) or abs(tz.st_mtime - st.st_mtime) < 2
                        if not ok_:
                            c1, _ = self._mig_crc(sp); c2, _ = self._mig_crc(str(tp))
                            if c1 != c2: tz = 'diff'
                    if tz is None:                                                  # R 上沒有 → 放回真正的位置
                        self._mig_copy(sp, tp, st, final=True); T['copied'] = int(T.get('copied') or 0) + 1
                    elif tz == 'diff' or tz.st_size != st.st_size:                  # 不一樣 → 不蓋掉 R 在用的
                        xp = Path(dst) / '從E槽多出來的' / rel
                        if not (xp.exists() and xp.stat().st_size == st.st_size): self._mig_copy(sp, xp, st, final=True)
                        T['extra'] = int(T.get('extra') or 0) + 1
                    os.remove(sp); nd += 1; bd += st.st_size
                    T['deleted'] = int(T.get('deleted') or 0) + 1; T['deleted_b'] = int(T.get('deleted_b') or 0) + st.st_size
                except StopIteration: broke = True; break                     # V1.1.24 被叫停 → 這一輪不算完
                except FileNotFoundError: continue                                # V1.1.22 已經不在了（處理過）＝不是錯誤
                except Exception as ex:
                    left_n += 1; left_b += st.st_size; T['err'] = int(T.get('err') or 0) + 1
                    if T['err'] <= 20: self._mig_err(f'收尾 {rel}：{ex}')
            if broke: break
        try:                                                                  # 空資料夾收掉（由下往上；系統資料夾不碰）
            for dp_, dirs, files in os.walk(src, topdown=False):
                rel_d = os.path.relpath(dp_, src)
                if rel_d == '.' or Path(rel_d).parts[0].lower() in self.MIG_SKIP: continue
                try: os.rmdir(dp_)
                except Exception: pass
        except Exception: pass
        walk_err = [e for e in walk_err if not any(k in str(getattr(e, 'filename', '') or e).lower() for k in self.MIG_SKIP)]
        if walk_err: self._mig_err(f'收尾：{a} 有 {len(walk_err)} 個資料夾讀不到（{walk_err[0]}），下一輪再試'); T['err'] = int(T.get('err') or 0) + len(walk_err)
        T.update(left_n=left_n, left_b=left_b, keep_n=0, keep_b=0, t_last=time.time(), cur='', stage='idle')
        if nd: self._wd_log(f'💽 搬硬碟（從 {b} 執行中）：{a} 上確認後刪了 {nd} 個（{bd / 1e9:.1f} GB），還剩 {left_n} 個')
        if left_n == 0 and not walk_err and not broke and not T.get('err') and self._mig_load().get('phase') == 'verify' and self._mig_e_count(src, S) == 0:   # V1.1.24 再數一次真的是空的才算完成
            try: used_ = shutil.disk_usage(src).used
            except Exception: used_ = 0
            self._mig_upd(phase='done', t_done=time.time(), clean={'files': int(T.get('deleted') or 0), 'bytes': int(T.get('deleted_b') or 0), 'extra': int(T.get('extra') or 0), 'err': 0, 'junk': int(T.get('junk') or 0), 'sys_b': used_})
            T['ready'] = True; T['fast'] = False
            self._wd_log(f'💽 搬硬碟完成：{a} 上的都確認過、刪掉了（{a} 現在是空的，可以拔掉；還用著的 {used_ / 1e9:.1f} GB 是 Windows 自己的回收筒、系統還原、檔案系統本身，TikLive 不碰，格式化就清掉）')
        return T

    def _mig_e_count(self, src, S, limit):
        """E 上（略過系統資料夾）還有幾個檔；數到 limit 就停。讀不到資料夾回傳 -1."""
        n = 0; bad = []
        try:
            for dp_, dirs, files in os.walk(src, onerror=bad.append):
                if dp_.rstrip('\\/') == str(src).rstrip('\\/'): dirs[:] = [d for d in dirs if d.lower() not in self.MIG_SKIP]
                n += len(files)
                if n >= limit: return n
        except Exception: return -1
        return -1 if bad else n

    def _mig_reopen(self):
        """V1.1.24 誤判「搬硬碟完成」：E 還接著、上面還有檔 → 回到「從 R 執行、慢慢清 E」接著做."""
        S = self._mig_load()
        if S.get('phase') != 'done' or not S.get('tail_t') or time.time() - float(S.get('t_done') or 0) > 30 * 86400: return False
        src = self._mig_root(S['src']); dst = self._mig_root(S['dst'])
        if not (os.path.isdir(src) and os.path.isdir(dst)): return False
        if self._mig_e_count(src, S) <= 0: return False
        self._mig_upd(phase='verify', t_reopen=time.time()); self._mig_rt()['tail'] = {}
        self._wd_log(f"💽 搬硬碟：{S['src']} 上還有檔（上次誤判完成），回到「從 {S['dst']} 執行、慢慢清 {S['src']}」接著做")
        self._mig_tail_start(); return True

    def _mig_tail_start(self):
        rt = self._mig_rt()
        with self.__dict__.setdefault('_mig_tail_lk', threading.Lock()):
            if rt.get('tail_on'): return
            rt['tail_on'] = True; gen = rt['tail_gen'] = int(rt.get('tail_gen') or 0) + 1   # V1.1.22 同一時間只有一條
        def run_():
            try:
                time.sleep(5)
                while not _app_closing() and rt.get('tail_gen') == gen and self._mig_load().get('phase') in ('switched', 'verify'):
                    T = rt.setdefault('tail', {})
                    try: T = self._mig_tail_verify_once() if self._mig_load().get('phase') == 'verify' else self._mig_tail_once()
                    except Exception as ex: self._mig_err(f'收尾這一輪出錯（等一下再試）：{ex}')
                    if T.get('gone'): break
                    T = rt.setdefault('tail', {})
                    if T.get('fast'):
                        if T.get('left_n', 1) == 0 or T.get('rounds_fast', 0) >= 3:      # 剩 0 個；或連跑 3 輪還剩的（正在用／讀不到）→ 列出來，照樣可以關機（R 上都有）
                            T['ready'] = True; T['fast'] = False; T['stage'] = 'ready'; T['t_ready'] = time.time()
                            self._wd_log(f"💽 搬硬碟收尾完成：可以關機了（E 上還剩 {T.get('left_n', 0)} 個可刪的、{T.get('keep_n', 0)} 個程式資料夾的小檔，R 上都有）")
                        else: T['rounds_fast'] = T.get('rounds_fast', 0) + 1; continue
                    t0 = time.time()
                    if self._mig_load().get('phase') not in ('switched', 'verify'): break
                    while time.time() - t0 < 600 and not rt.get('tail_kick') and not _app_closing() and self._mig_load().get('phase') in ('switched', 'verify'): time.sleep(3)
                    rt['tail_kick'] = False
            finally:
                if rt.get('tail_gen') == gen: rt['tail_on'] = False
        threading.Thread(target=run_, name='TikLiveMigTail', daemon=True).start()
        self._mig_sampler()

    def _mig_sampler(self):
        """V1.1.08 頁面的圖：每 4 秒記一次兩顆硬碟的忙碌度、讀／寫速度、這邊複製的速度（留 6 分鐘）."""
        rt = self._mig_rt()
        if rt.get('samp_on'): return
        rt['samp_on'] = True
        def run_():
            last_b = None
            try:
                while not _app_closing():
                    S = self._mig_load()
                    if S.get('phase') not in ('copy', 'final', 'cleaning', 'handoff', 'switched', 'verify'): break
                    d = (self.sysmon.data or {}) if getattr(self, 'sysmon', None) else {}
                    bz = d.get('disk_busy') or {}; rw = d.get('disk_rw') or {}
                    def g_(dv, M): return next((v for k, v in M.items() if str(k).upper()[:2] == str(dv).upper()[:2]), None)
                    cf = rt.get('curf') or {}; tb = int(S.get('tot_b') or 0) + int((rt.get('acc') or [0])[0]) + int(cf.get('done') or 0 if cf.get('stage') == '複製' else 0)
                    mine = 0.0 if last_b is None else max(0.0, (tb - last_b) / 4.0); last_b = tb
                    drw_ = g_(S['dst'], rw)
                    if S.get('phase') == 'copy' and drw_ and drw_[1] > mine: mine = float(drw_[1])      # 切換前只有搬硬碟在寫 R：用 R 實際寫入速度（舊版執行緒也算得到）
                    H = rt.setdefault('hist', []); H.append({'t': time.time(), 'sb': g_(S['src'], bz), 'db': g_(S['dst'], bz), 'srw': g_(S['src'], rw), 'drw': g_(S['dst'], rw), 'mine': mine}); del H[:-90]
                    time.sleep(4)
            finally: rt['samp_on'] = False
        threading.Thread(target=run_, name='TikLiveMigSamp', daemon=True).start()

    def _mig_rewrite_obj(self, o, a, b):
        if isinstance(o, str): return self._mig_swap(o, a, b)
        if isinstance(o, list): return [self._mig_rewrite_obj(x, a, b) for x in o]
        if isinstance(o, dict): return {(self._mig_swap(k, a, b) if isinstance(k, str) else k): self._mig_rewrite_obj(v, a, b) for k, v in o.items()}
        return o

    def _mig_rewrite_file(self, p, a, b):
        try:
            raw = p.read_text(encoding='utf-8-sig')
            if a.upper() not in raw.upper(): return False
            o = json.loads(raw); o2 = self._mig_rewrite_obj(o, a, b)
            if o2 == o: return False
            t = p.with_name(p.name + '.migtmp'); t.write_text(json.dumps(o2, ensure_ascii=False), encoding='utf-8'); os.replace(str(t), str(p)); return True
        except Exception: return False

    def _mig_rewrite_all(self, a, b):
        """所有存起來的路徑 E:\\… → R:\\…：_DB_SSD 的 JSON（YouTube 排隊／隔離區用各自的鎖）、剪輯專案、可攜設定檔、程式設定."""
        n = 0; ssd = Path(PACKAGE_ROOT) / '_DB_SSD'
        try:
            st = self._yt_state()
            with st['lock']: n += self._mig_rewrite_file(ssd / 'yt_queue.json', a, b)
        except Exception: pass
        try:
            with _YTH_LOCK: n += self._mig_rewrite_file(ssd / 'yt_hold.json', a, b)
        except Exception: pass
        for p in list(ssd.glob('*.json')):
            if p.name in ('yt_queue.json', 'yt_hold.json', 'mig_er.json'): continue
            n += self._mig_rewrite_file(p, a, b)
        try:
            for p in list((Path(PACKAGE_ROOT) / '_EDIT_SSD').rglob('*.json')): n += self._mig_rewrite_file(p, a, b)
        except Exception: pass
        try:
            for k, v in list((getattr(self, '_cfg', None) or {}).items()):
                if isinstance(v, str) and self._mig_swap(v, a, b) != v: self._cfg_set_one(k, self._mig_swap(v, a, b)); n += 1
        except Exception: pass
        return n

    def _mig_final_run(self):
        """切換：停複製 → 暫停搬去硬碟 → 最後差異補到沒有 → 改路徑 → 資料位置／影片資料夾 → R。錄影、監控不停."""
        rt = self._mig_rt(); S = self._mig_upd(phase='final', t_final=time.time()); a, b = S['src'], S['dst']
        rt['final'] = '等目前這一輪停下來'
        try:
            t0 = time.time()
            while rt.get('in_pass') and time.time() - t0 < 120: time.sleep(1)
            lane = _HddLane.get(); t0 = time.time()
            rt['final'] = '等正在搬進硬碟的那一場搬完'
            while lane.cur is not None and time.time() - t0 < 1800: time.sleep(2)
            last = None
            for i in range(5):
                rt['final'] = f'補最後差異（第 {i + 1} 次）'
                R = self._mig_pass(final=True); last = R
                if R.get('done') and not R['copied'] and not R['err'] and not R['recent']: break
                time.sleep(3)
            if not last or not last.get('done') or last['err']:
                self._mig_upd(phase='copy'); rt['final'] = ''
                self._mig_err(f"切換前最後差異沒補乾淨（錯誤 {last and last['err']}），先不切換，回到複製；看錯誤清單"); self._mig_start_loop(); return
            rt['final'] = '把存起來的路徑改成 R'
            vr_old = str(self.video_root()); vr_new = self._mig_swap(vr_old, a, b)
            n = self._mig_rewrite_all(a, b)
            try:
                if str(self.cfg('rec.video_dir') or '') != vr_new: self._cfg_set_one('rec.video_dir', vr_new)
            except Exception as ex: self._mig_err(f'改影片資料夾設定失敗：{ex}')
            dl = Path(PACKAGE_ROOT) / 'DATA_LOCATION.txt'; dl_old = ''
            try:
                dl_old = dl.read_text(encoding='utf-8').strip() if dl.exists() else ''
                if dl_old and self._mig_swap(dl_old, a, b) != dl_old:
                    new_ = self._mig_swap(dl_old, a, b)
                    if (Path(new_) / PACKAGE_DIR.name).is_dir():
                        t = dl.with_suffix('.migtmp'); t.write_text(new_, encoding='utf-8'); os.replace(str(t), str(dl))
                    else: self._mig_err(f'{new_} 裡沒有 {PACKAGE_DIR.name}，資料位置先不改')
            except Exception as ex: self._mig_err(f'改資料位置失敗：{ex}')
            try:                                                                # 可攜設定檔：剛改的設定也帶過去（路徑一起改）
                if PORTABLE_SETTINGS_PATH.exists():
                    tp = Path(self._mig_swap(str(PORTABLE_SETTINGS_PATH), a, b)); tp.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(str(PORTABLE_SETTINGS_PATH), str(tp)); self._mig_rewrite_file(tp, a, b)
            except Exception: pass
            self._mig_upd(phase='switched', t_switch=time.time(), video_old=vr_old, video_new=vr_new, data_loc_old=dl_old, rewrote=n)
            rt['final'] = ''
            try: self._lib_invalidate()
            except Exception: pass
            try: c = self.__dict__.get('_vb_idx'); c['t'] = 0 if c else 0
            except Exception: pass
            self._wd_log(f'💽 搬硬碟：已切換到 {b}（改了 {n} 處路徑）。之後新的錄影都進 {b}；{a} 上搬好的會逐一確認後刪掉')
            self._mig_tail_start()
        except Exception as ex:
            self._mig_upd(phase='copy'); rt['final'] = ''; self._mig_err(f'切換失敗，回到複製：{ex}'); self._mig_start_loop()

    def _mig_switched_sync(self):
        """切換後到關機前：資料夾（Package）最上層的小檔（網路用量、設定…）還是寫在 E，每 2 分鐘帶到 R."""
        S = self._mig_load()
        if S.get('phase') != 'switched': return
        try:
            src = Path(PACKAGE_DIR); dst = Path(self._mig_swap(str(src), S['src'], S['dst']))
            if str(src) == str(dst) or not dst.is_dir(): return
            for f in src.iterdir():
                if not f.is_file() or f.suffix.lower() in ('.sqlite3', '.tkmig') or f.stat().st_size > 50 * 1024 * 1024: continue
                t = dst / f.name
                try:
                    if t.exists() and t.stat().st_mtime >= f.stat().st_mtime: continue
                    shutil.copy2(str(f), str(t) + '.tkmig'); os.replace(str(t) + '.tkmig', str(t))
                    if f.suffix.lower() == '.json': self._mig_rewrite_file(t, S['src'], S['dst'])
                except Exception: pass
        except Exception: pass

    def _mig_boot(self):
        """程式啟動時：切換後重開、資料已經在 R → 進入「確認」；還在複製就接著複製."""
        try:
            if self._mig_reopen(): pass                                         # V1.1.24 誤判完成 → 接著清
        except Exception: pass
        S = self._mig_load(); ph = S.get('phase')
        if S.get('cur_tmp'):                                                    # 上次複製到一半斷電：半截的暫存檔刪掉
            try: Path(S['cur_tmp']).unlink()
            except Exception: pass
            S = self._mig_upd(cur_tmp='')
        if ph in ('final', 'handoff'): S = self._mig_upd(phase='copy'); ph = 'copy'      # 切換／換版到一半斷電：回到複製（E 都沒動）
        if ph == 'copy': self._mig_start_loop()
        if ph == 'idle' and not S.get('auto_tried'):                            # V1.1.07 第一次：E、R 都在、R 空間夠 → 自動開始複製（可以在頁面暫停）
            self._mig_upd(auto_tried=time.time())
            if os.path.isdir(self._mig_root(S['src'])) and os.path.isdir(self._mig_root(S['dst'])):
                r_ = self._mig_set({'op': 'start'})
                if not r_.get('ok'): self._mig_err(f"沒有自動開始：{r_.get('message')}")
        if ph == 'switched' and not os.path.isdir(self._mig_root(S['src'])) and os.path.isdir(self._mig_root(S['dst'])):   # V1.1.20 E 已經拔掉：完成
            self._mig_upd(phase='done', t_done=time.time(), t_boot=time.time(), clean={'files': 0, 'bytes': 0, 'extra': 0, 'err': 0, 'junk': 0, 'gone': True})
            self._wd_log(f"💽 搬硬碟：{S['src']} 已經拔掉、從 {S['dst']} 執行，搬硬碟完成"); ph = 'done'
        if ph == 'switched': self._mig_tail_start()                             # V1.1.20 收尾接著跑
        if ph == 'switched' and (Path(PACKAGE_DIR).drive or '').upper() == S['dst'].upper():
            self._mig_upd(phase='verify', t_boot=time.time()); self._wd_log(f"💽 搬硬碟：已經從 {S['dst']} 執行；{S['src']} 上的會慢慢比對、確認後刪掉（V1.1.21 自動）")
            self._mig_tail_start()                                              # V1.1.22 已經在跑就不再開第二條
        rt_ = self._mig_rt()
        if rt_.get('tick_on'): return
        rt_['tick_on'] = True
        def tick_():
            while not _app_closing():
                try:
                    if self._mig_load().get('phase') == 'switched': self._mig_switched_sync()
                except Exception: pass
                time.sleep(120)
        threading.Thread(target=tick_, name='TikLiveMigSync', daemon=True).start()

    def _mig_clean_run(self):
        """確認後清空來源：清單上有、R 上同樣大小的才刪；清單外（切換後才改的）先複製到 R:\\從E槽多出來的\\ 再刪."""
        rt = self._mig_rt(); S = self._mig_upd(phase='cleaning'); a, b = S['src'], S['dst']; src = self._mig_root(a)
        con = self._mig_db(); rows = {r[0].lower(): (r[1], r[2], r[3], r[4]) for r in con.execute('SELECT rel, size, mtime, crc, v2 FROM f')}; con.close()
        nd = 0; nx = 0; bd = 0; err = 0; nj = 0
        try:
            for dp_, dirs, files in os.walk(src, topdown=False):
                if any(part.lower() in self.MIG_SKIP for part in Path(os.path.relpath(dp_, src)).parts[:1]): continue
                low_ = {x.lower() for x in files}
                for nm in files:
                    sp = os.path.join(dp_, nm); rel = os.path.relpath(sp, src); rt['cur'] = rel
                    try:
                        st = os.stat(sp); rw = rows.get(rel.lower()); tp = Path(self._mig_root(b)) / rel
                        if not rw and self._mig_junk_kind(nm, low_, sp, st):     # V1.1.12 垃圾（暫存檔、已轉好的 FLV）：直接刪，不帶過去
                            os.remove(sp); nd += 1; bd += st.st_size; nj += 1; continue
                        ok = rw and rw[0] == st.st_size and tp.exists() and tp.stat().st_size == st.st_size
                        if ok and not rw[3]:                                    # V1.1.10 還沒二次比對過：刪之前 E、R 都讀來比，一樣才刪；不一樣 → 用 E 重新複製（會再驗）再刪
                            c1, _ = self._mig_crc(sp); c2, _ = self._mig_crc(tp)
                            if c1 != c2: self._mig_copy(sp, tp, st, final=True); self._mig_err(f'清空前比對不一樣，已重新複製：{rel}')
                        if not ok:
                            tp = Path(self._mig_root(b)) / '從E槽多出來的' / rel
                            if not (tp.exists() and tp.stat().st_size == st.st_size): self._mig_copy(sp, tp, st, final=True)
                            nx += 1
                        os.remove(sp); nd += 1; bd += st.st_size
                    except StopIteration: break
                    except Exception as ex: err += 1; self._mig_err(f'清空時 {rel}：{ex}')
                if os.path.normcase(dp_.rstrip('\\/')) != os.path.normcase(src.rstrip('\\/')):
                    try: os.rmdir(dp_)
                    except Exception: pass
            self._mig_upd(phase='done', t_done=time.time(), clean={'files': nd, 'bytes': bd, 'extra': nx, 'err': err, 'junk': nj})
            self._wd_log(f'💽 搬硬碟：{a} 清空了 {nd} 個檔（{bd / 1e9:.1f} GB），另外 {nx} 個先放到 {b}\\從E槽多出來的，錯誤 {err}')
        finally: rt['cur'] = ''

    def _mig_info(self):
        S = self._mig_load(); rt = self._mig_rt(); now = time.time()
        try:                                                                    # V1.1.10 取樣停了（例如換版時被舊的停掉）→ 再開
            H_ = rt.get('hist') or []
            if S.get('phase') == 'done' and not rt.get('reopen_t') or (S.get('phase') == 'done' and time.time() - float(rt.get('reopen_t') or 0) > 300):
                rt['reopen_t'] = time.time()
                if self._mig_reopen(): S = self._mig_load()                      # V1.1.24
            if S.get('phase') in ('switched', 'verify') and not rt.get('tail_on'): self._mig_tail_start()   # V1.1.21 從 R 執行後也接著慢慢刪   # V1.1.20 收尾停了就再開
            if S.get('phase') in ('copy', 'final', 'cleaning', 'handoff', 'switched', 'verify') and (not H_ or now - H_[-1]['t'] > 20):
                if rt.get('samp_on') and H_ and now - H_[-1]['t'] > 30: rt['samp_on'] = False
                self._mig_sampler()
            if S.get('phase') == 'copy':
                E_ = rt.get('eh') or []
                if rt.get('eh_on') and E_ and now - E_[-1][0] > 150: rt['eh_on'] = False
                self._mig_eta_loop()                                                # V1.1.17
        except Exception: pass
        c = rt.get('cache')
        if not c or now - c[0] > 10:
            try:
                con = self._mig_db(); r = con.execute('SELECT COALESCE(SUM(size),0), COUNT(*) FROM f').fetchone(); con.close(); cb, cn = int(r[0]), int(r[1])
            except Exception: cb, cn = 0, 0
            du = {}
            for k in ('src', 'dst'):
                try: u = shutil.disk_usage(self._mig_root(S[k])); du[k] = {'ok': True, 'total': u.total, 'used': u.used, 'free': u.free}
                except Exception: du[k] = {'ok': False}
            try:
                con = self._mig_db(); r = con.execute('SELECT COALESCE(SUM(size),0), COUNT(*) FROM f WHERE v2 IS NOT NULL').fetchone(); con.close(); vb_, vn_ = int(r[0]), int(r[1])
            except Exception: vb_, vn_ = 0, 0
            c = (now, cb, cn, du, vb_, vn_); rt['cache'] = c
        _t, cb, cn, du = c[:4]; vb_, vn_ = (c[4], c[5]) if len(c) > 5 else (0, 0)
        used = (du.get('src') or {}).get('used') or 0; spd = float(rt.get('spd') or 0)
        left = max(0, used - cb)
        return {'ok': True, 'phase': S.get('phase'), 'src': S['src'], 'dst': S['dst'], 'mbps': S.get('mbps'), 'paused': bool(S.get('paused')), 'disk': du,
                'copied_b': cb, 'copied_n': cn, 'left_b': left, 'spd': spd, 'eta': (left / spd) if spd > 1e5 and S.get('phase') == 'copy' and not S.get('paused') else None,
                'cur': rt.get('cur') or '', 'why': rt.get('why') or '', 'running': bool(rt.get('running')), 'in_pass': bool(rt.get('in_pass')),
                'pass': {k: v for k, v in (rt.get('pass') or {}).items()}, 'last_pass': S.get('last_pass'), 'passes': S.get('passes') or 0,
                'final': rt.get('final') or '', 'errors': (S.get('errors') or [])[-10:], 't_switch': S.get('t_switch'), 'clean': S.get('clean'),
                'video_root': str(self.video_root()), 'data_root': str(PACKAGE_DIR.parent), 'rewrote': S.get('rewrote'),
                'curf': dict(rt.get('curf') or {}) or None, 'recent': list(reversed((rt.get('recent') or [])[-20:])), 'hist': list(rt.get('hist') or []),
                'failed': len(rt.get('failed') or {}), 'tot_b': int(S.get('tot_b') or 0) + int((rt.get('acc') or [0])[0]), 'tot_s': float(S.get('tot_s') or 0) + float((rt.get('acc') or [0, 0])[1]), 'tot_n': int(S.get('tot_n') or 0) + int((rt.get('acc') or [0, 0, 0])[2]),
                'src_files': int(S.get('src_files') or 0), 't_start': S.get('t_start'),
                'avg': (cb / max(60.0, now - float(S.get('t_start') or now))) if S.get('t_start') else 0.0,
                'tail': (lambda T: {k: v for k, v in T.items() if isinstance(v, (int, float, str, bool, type(None)))})(dict(rt.get('tail') or {})), 'tail_on': bool(rt.get('tail_on')), 'auto_sw_t': S.get('auto_sw_t'),   # V1.1.20
                'eta_rate': (lambda r: r[0] if r[1] >= 600 else 0.0)(self._mig_eta_rate()), 'eta_win': self._mig_eta_rate()[1],   # V1.1.17 最近 1 小時真的在搬的速度（算進去 10 分鐘以上才用）
                'v2_b': vb_, 'v2_n': vn_, 'vcur': dict(rt.get('vcur') or {}) or None, 'slow': rt.get('slow'), 'junk': S.get('junk'), 'junk_t': S.get('junk_t'),
                'spd10': (lambda L: sum(x['size'] for x in L) / 600.0)([x for x in (rt.get('recent') or []) if now - x['t'] < 600]) if len(rt.get('recent') or []) < 40 else None}

    def _mig_set(self, d):
        op = str(d.get('op') or ''); S = self._mig_load()
        if op == 'start':
            if S.get('phase') not in ('idle', 'copy'): return {'ok': False, 'message': '現在不能開始（已經切換過了）'}
            a = str(d.get('src') or S['src']).strip().rstrip('\\/').upper()[:2]; b = str(d.get('dst') or S['dst']).strip().rstrip('\\/').upper()[:2]
            if not re.fullmatch(r'[A-Z]:', a) or not re.fullmatch(r'[A-Z]:', b) or a == b: return {'ok': False, 'message': '磁碟代號不對'}
            try: ua = shutil.disk_usage(a + '\\'); ub = shutil.disk_usage(b + '\\')
            except Exception as ex: return {'ok': False, 'message': f'找不到 {a} 或 {b}：{ex}'}
            if (Path(PACKAGE_ROOT).drive or '').upper() == b: return {'ok': False, 'message': f'{b} 是程式所在的槽，不能當目的地'}
            if ub.free < ua.used - (self._mig_info().get('copied_b') or 0) + 50 * 1024 ** 3: return {'ok': False, 'message': f'{b} 空間不夠：要約 {ua.used / 1e12:.2f} TB，剩 {ub.free / 1e12:.2f} TB'}
            self._mig_upd(phase='copy', src=a, dst=b, paused=False, t_start=S.get('t_start') or time.time())
            self._mig_start_loop(); self._wd_log(f'💽 搬硬碟：開始把 {a} 複製到 {b}（背景慢慢來，程式照舊用 {a}）')
            return {'ok': True, 'message': f'開始了：{a} → {b}，背景慢慢複製'}
        if op == 'pause': self._mig_upd(paused=bool(d.get('v', True))); return {'ok': True, 'message': '暫停了' if d.get('v', True) else '繼續'}
        if op == 'mbps':
            v = max(5, min(300, int(float(d.get('v') or 50)))); self._mig_upd(mbps=v); return {'ok': True, 'value': v}
        if op == 'kick': self._mig_rt()['kick'] = True; self._mig_rt()['tail_kick'] = True; return {'ok': True, 'message': '馬上掃一輪'}
        if op == 'tail_final':                                                   # V1.1.20 回家：全速把 E 上剩的補到 R、確認後刪 → 顯示「可以關機了」（監控不用停）
            if S.get('phase') == 'copy':
                if not (S.get('passes') or 0): return {'ok': False, 'message': '第一輪還沒複製完，還不能收尾（先讓它搬完）'}
                r_ = self._mig_set({'op': 'final'})
                if not r_.get('ok'): return r_
            elif S.get('phase') not in ('switched', 'final', 'verify'): return {'ok': False, 'message': '現在不需要收尾'}
            rt = self._mig_rt(); T = rt.setdefault('tail', {}); T.update(fast=True, ready=False, rounds_fast=0, t_fast=time.time(), left_prev=None); rt['tail_kick'] = True
            if self._mig_load().get('phase') in ('switched', 'verify'): self._mig_tail_start()
            self._wd_log('💽 搬硬碟：按了「收尾」，全速把 E 上剩的補到 R'); return {'ok': True, 'message': '開始收尾：全速補完 E 上剩的，完成會顯示「可以關機了」（監控不用停）'}
        if op == 'final':
            if S.get('phase') != 'copy': return {'ok': False, 'message': '要在複製中才能切換'}
            if not (S.get('passes') or 0): return {'ok': False, 'message': '第一輪還沒複製完，還不能切換'}
            self._mig_upd(phase='final', t_final=time.time())                  # 先改狀態（畫面馬上看到「切換中」，別的動作也馬上停）
            threading.Thread(target=self._mig_final_run, name='TikLiveMigFinal', daemon=True).start()
            self._mig_sampler()
            return {'ok': True, 'message': '開始切換：補最後差異 → 改成 R（錄影、監控照常）'}
        if op == 'clean':
            if S.get('phase') != 'verify': return {'ok': False, 'message': f"要先切換、而且從 {S['dst']} 開機執行過才能清空"}
            if (Path(str(self.video_root())).drive or '').upper() != S['dst'].upper(): return {'ok': False, 'message': '影片資料夾不在目的地，先不清空'}
            self._mig_upd(phase='cleaning')
            threading.Thread(target=self._mig_clean_run, name='TikLiveMigClean', daemon=True).start()
            self._mig_sampler()
            return {'ok': True, 'message': f"開始清空 {S['src']}（只刪 {S['dst']} 上確定有一樣的）"}
        if op == 'cancel':
            if S.get('phase') != 'copy': return {'ok': False, 'message': '只有複製中可以取消'}
            self._mig_upd(phase='idle'); return {'ok': True, 'message': '停了（已經複製到 R 的留著，之後開始會接著複製）'}
        return {'ok': False, 'message': '不認得'}

    def _ovf_leftover_refresh(self):
        """背景：借過的緩衝資料夾裡還有東西的第一個（沒在借的時候，繼續把它搬回 E、轉完）."""
        res = None
        for d in self._lend_dirs():
            try:
                P = Path(d)
                if P.exists() and any(P.iterdir()): res = P; break
            except Exception: pass
        self._ovl = res

    def _ovf_root(self):
        """可以寫的分流資料夾：有設定、不是主程式那顆（C）、磁碟在、剩超過 30 GB. 10 秒快取；不能用時原因記在 _ovf_why."""
        c = self.__dict__.get('_ovf_c'); now = time.time()
        if c and now - c[0] < 10: return c[1]
        r = self._ovf_set_dir(); res = None; why = ''                          # V0.8.12 只有「正在借」的才會再搬新的進去
        try:
            if r is None: why = '沒有借用緩衝空間'
            elif (r.drive or '').upper() == (Path(PACKAGE_ROOT).drive or '').upper(): why = f'分流資料夾和主程式在同一顆（{r.drive}），沒有用'
            elif not Path(r.anchor or str(r)).exists(): why = f'找不到 {r.anchor or r}'
            else:
                r.mkdir(parents=True, exist_ok=True); fr = shutil.disk_usage(str(r)).free
                if fr > 30 * 1024 ** 3: res = r
                else: why = f'{r.drive} 只剩 {fr / 1e9:.0f} GB（要 30 GB 以上）'
        except Exception as ex: why = f'分流資料夾不能用：{ex}'
        self.__dict__['_ovf_c'] = (now, res); self._ovf_why = why; return res

    def _ovf_requeue(self):
        """V0.8.11（背景，每分鐘）：I 槽（分流資料夾）上還有 FLV、卻不在轉檔排隊裡的場次（例如重開程式前搬過去的——開程式時只會接手 C 槽的）→ 排進 I 那條.
        正在用的、5 分鐘內還在寫的、剛搬進來的不動；一次最多 60 部."""
        d = self._ovf_dir()
        if d is None or not d.exists(): return
        q = _merge_queue(); busy = set(str(x) for x in list(q.get('waiting') or [])) | set(str(x) for x in (self.__dict__.get('_video_finalizing') or ()))
        busy |= {str(x) for x in (_mq_act_t(q) + tuple((c_ or {}).get('folder') for c_ in _mq_cur_t(q))) if x}
        busy |= set(self.__dict__.get('_ovf_busy') or ()); n = 0
        for sd in d.iterdir():
            if not sd.is_dir(): continue
            for f in sd.iterdir():
                if n >= 60: return
                try:
                    if not f.is_dir() or str(f) in busy or any(f.glob('*.copying')): continue
                    fl = [x for x in f.glob('*.flv') if x.stat().st_size > 0]
                    if not fl or time.time() - max(x.stat().st_mtime for x in fl) < 300: continue
                    w = f / '_merge_work'
                    if w.exists():
                        try:
                            if time.time() - max([x.stat().st_mtime for x in w.glob('*')] + [w.stat().st_mtime]) < 900: continue   # 可能還有別的版本在轉
                        except Exception: continue
                    threading.Thread(target=self._video_finalize, args=(f,), daemon=True).start(); n += 1
                except Exception: continue
        if n:
            try: self._wd_log(f'分流：I 槽上有 {n} 部 FLV 沒在轉檔排隊（重開程式前搬過去的），已補排進 I 那條')
            except Exception: pass

    def _ovf_drain(self):
        """V0.7.42.045 分流資料夾當緩衝區：C 不緊急（HDD 排隊空、沒在搬、沒暫停、C 剩 ≥ 2 倍保留空間）就放一場（最舊的）進 HDD 排隊，
        照原本的限速慢慢搬到影片庫（E）；搬好才刪分流那邊的. V0.7.42.046 還沒轉好（有 FLV／正在轉）的先不搬."""
        d = self._ovf_dir()
        if d is None or not d.exists(): return
        lane = _HddLane.get()
        with lane.cv:
            if lane.pub or lane.cur or lane.paused: return
        try:
            if not self.cfg('rec.catchup') and self._ssd_free() < 2 * float(self.cfg('rec.ssd_min_free') or 60) * 1024 ** 3: return
        except Exception: return
        busy = self.__dict__.get('_ovf_busy') or set(); q = _merge_queue()
        conv = set(str(x) for x in list(q.get('waiting') or [])) | {str(x or '') for x in _mq_act_t(q)} | set(self.__dict__.get('_video_finalizing') or ())
        best = None
        try:
            for sd in d.iterdir():
                if not sd.is_dir(): continue
                for f in sd.iterdir():
                    if not f.is_dir() or str(f) in busy or str(f) in conv: continue
                    if any(f.glob('*.copying')) or any(f.glob('*.flv')) or any(f.glob('*.part')) or (f / '_merge_work').exists(): continue
                    try: mt = f.stat().st_mtime
                    except Exception: continue
                    if time.time() - mt < 120: continue                         # 剛搬進來的先放著
                    if best is None or mt < best[0]: best = (mt, f)
        except Exception: return
        if best: lane.put('publish', str(best[1]))

    def _ovf_tick(self):
        """開程式 15 秒後＋每分鐘（_cg_tick，視窗執行緒）：開背景執行緒分流；I → E 的緩衝搬回也在背景看；狀態列顯示分流情形."""
        try: self._cg2_loop_start()                                             # TK_V0.8.18.005 C 槽守門員（自己一條）
        except Exception: pass
        try: self._db_idx_tick()                                                # TK_V0.8.34.019 睡覺時段補資料庫索引（只做一次）
        except Exception: pass
        try: self._sbk_tick()                                                   # TK_V1.0.16 每天一份小檔備份（背景）
        except Exception: pass
        try: self._sttx_tick()                                                  # TK_V1.0.46 字幕抄進搜尋庫（背景、不忙才做）
        except Exception: pass
        try:                                                                    # TK_V0.8.34.029 批量截圖排隊還有、沒人在做（例如熱更新後舊的那條讓出來）：接著做
            st_ = self._shp_state()
            if st_.get('q') and not st_.get('running'): self._shp_kick()          # TK_V0.9.21 清倉模式也接著做
        except Exception: pass
        try: self._shot60_tick()                                                # TK_V0.9.23 −2 的場次先截好 60 張
        except Exception: pass
        try: self._shotg_tick()                                                 # TK_V0.9.53 G 級以前的 MP4：閒置時截 60 張、標 −2 等你審核
        except Exception: pass
        try: self._old_auto_tick()                                              # TK_V0.9.59 舊的（還沒分資料夾）自動整理
        except Exception: pass
        try: self._orph_pv_tick()                                               # TK_V0.9.62 冗餘檔的 10 秒預覽在背景先做
        except Exception: pass
        try: self._phr_tick()                                                   # TK_V0.9.78 手機錄屏：待歸檔的慢慢比對
        except Exception: pass
        try: self._nvt_tick()                                                   # TK_V0.9.75 只錄聲音的 MP4 暫存 5 天到期自動刪
        except Exception: pass
        try: self._dl_upd_info()                                                # TK_V0.9.47 沒開網頁也看下載資料夾（有新版就右下角提醒）
        except Exception: pass
        try:                                                                    # TK_V0.8.34.025 🧪 db_quick：旗標檔跟實驗工作區同步（核心程式下次啟動時讀）
            fq = Path(PACKAGE_ROOT) / '_DB_SSD' / 'db_quick.on'; on_ = self._exp_mode('db_quick') == 'A'
            if on_ and not fq.exists(): fq.parent.mkdir(parents=True, exist_ok=True); fq.write_text('1', encoding='utf-8')
            elif not on_ and fq.exists(): fq.unlink()
        except Exception: pass
        try:                                                                    # TK_V0.8.34.021 影片庫索引在背景先備好（畫面要用時不用等）；TK_V0.8.34.026 一定在背景執行緒
            if (not getattr(self,'_lib_cache',None) or time.time()-float(self._lib_cache[2] or 0)>240) and not self.__dict__.get('_lib_bgrun'):
                self._lib_bgrun=True; ev_=self.__dict__.setdefault('_lib_ev',threading.Event()); ev_.clear()
                def _lw():
                    try: self._lib_index()
                    except Exception: pass
                    finally: self._lib_bgrun=False; ev_.set()
                threading.Thread(target=_lw,name='TikLiveLibWarm',daemon=True).start()
        except Exception: pass
        if not self.__dict__.get('_ovf_dr_on'):
            self._ovf_dr_on = True
            def _dr():
                try: self._ovf_leftover_refresh(); self._dka_track(); self._lend_tick()   # V0.8.12 借用空間：記錄各硬碟、該還就還
                except Exception: pass
                pass
                try: self._ovf_root()                                           # V0.8.08 碰 I 槽（建資料夾、看剩多少）放背景，畫面不等硬碟
                except Exception: pass
                try: self._ovf_sizes()
                except Exception: pass
                try: self._ovf_requeue()                                        # V0.8.11 I 槽上沒在排隊的 FLV 補排進去
                except Exception: pass
                try: self._mq_clean()                                           # V0.8.12 排隊裡資料夾已經不在／沒有 FLV 的清掉
                except Exception: pass
                try: self._ovf_drain()
                except Exception: pass
                finally: self._ovf_dr_on = False
            threading.Thread(target=_dr, name='TikLiveOverflowDrain', daemon=True).start()
        try: self._ovf_stop_old()
        except Exception: pass
        try:                                                                    # V0.8.12 10/21 救急用的 I 槽改成「借過的」：不再搬新的進去，裡面的照樣轉好、搬回 E
            mk = Path(PACKAGE_ROOT) / '_DB_SSD' / 'lend_migrated.json'
            if not self.__dict__.get('_lend_mig') and not mk.exists():
                self._lend_mig = True
                if str(self.cfg('rec.overflow_dir') or '').strip().upper().startswith('I:\\TIKLIVEMONITOR_VIDEO2'):
                    self._cfg_set_one('rec.overflow_dir', ''); self.__dict__['_ovf_c'] = None
                    self._wd_log('借用空間：10/21 救急用的 I 槽改成「借過的緩衝」——不再搬新的進去，裡面的照樣轉好、慢慢搬回 E')
                mk.parent.mkdir(parents=True, exist_ok=True); mk.write_text('{"v":"0.8.12"}', encoding='utf-8')
        except Exception: pass
        try:                                                                    # V0.8.05 開程式 2 分鐘後自動做一次顯示卡檢查（決定轉檔能不能用顯示卡解碼）
            if not self.__dict__.get('_emg_gpu') and not self.__dict__.get('_emg_gpu_busy') and time.time() - float(getattr(self, '_t_started', time.time())) > 120:
                threading.Thread(target=self._emg_gpu_diag, name='TikLiveGpuDiag', daemon=True).start()
        except Exception: pass
        root = (self.__dict__.get('_ovf_c') or (0, None))[1]                    # V0.8.08 畫面執行緒只看快取（背景那條會更新）
        if root is not None and not self.__dict__.get('_ovf_run_on'):
            self._ovf_run_on = True
            threading.Thread(target=self._ovf_run, name='TikLiveOverflow', daemon=True).start()
        try: self._ovf_label()
        except Exception: pass
        try: _IoThrottle.get().pct = self._io_pct_eff()                         # 清倉模式／降速即時生效
        except Exception: pass
        if self.__dict__.pop('_ovf_inv', False):                                # 影片庫重掃一分鐘最多一次（不卡）
            try: self._lib_invalidate()
            except Exception: pass

    def _ovf_sizes(self):
        """V0.7.42.049（背景，每分鐘）：C 暫存和 I 緩衝還有多少要搬到 E → 狀態列的「還剩多少、預估多久」."""
        def tree(root, depth=3):
            tot = 0
            try:
                for e in os.scandir(root):
                    try:
                        if e.is_file(follow_symlinks=False): tot += e.stat(follow_symlinks=False).st_size
                        elif depth and e.is_dir(follow_symlinks=False): tot += tree(e.path, depth - 1)
                    except Exception: pass
            except Exception: pass
            return tot
        S = self._ovf_st(); S['c_b'] = tree(str(self._ssd_dir())); d = self._ovf_dir()
        S['i_b'] = tree(str(d)) if d is not None and d.exists() else 0
        try: S['rate'] = float(_IoThrottle.get().rate() or 150e6)
        except Exception: S['rate'] = 100e6
        S['sz_t'] = time.time()

    def _ovf_stop_old(self):
        """V0.7.42.048 熱更新／降版後，舊版視窗留下來的分流執行緒還在全速搬：讓它們搬完手上這場就停（只剩這個視窗的在搬）."""
        app = QApplication.instance()
        if app is not None: app._tlm_ovf_owner = self
        for t in threading.enumerate():
            if t.name not in ('TikLiveOverflow', 'TikLiveOverflowDrain'): continue
            w = getattr(getattr(t, '_target', None), '__self__', None)
            if w is not None and w is not self:
                try: w.__dict__['_ovf_c'] = (time.time() + 1e9, None); w.__dict__['_ovf_why'] = '舊版視窗，已停'
                except Exception: pass

    def _ovf_text(self):
        """一行分流狀態（狀態列、智慧功能狀態卡用）. 沒設定就空字串."""
        if self._ovf_dir() is None: return ''
        S = self._ovf_st(); root = (self.__dict__.get('_ovf_c') or (0, None))[1]; dv = (self._ovf_dir().drive or str(self._ovf_dir()))
        try: pub = len([x for x in _HddLane.get().waiting()[0] if not self._is_ovf_path(x)])
        except Exception: pub = 0
        t = f"🚨 分流 C→{dv}：已搬 {S['n']} 場 {S['b'] / 1e9:.1f} GB" + (f"（含沒轉的 {S['cn']} 場 {S['cb'] / 1e9:.1f} GB）" if S['cn'] else '')
        if S['cur']: t += f" · 正在搬 {S['cur']} {S['pct']:.0f}%"
        if root is None: t += f" · ⏸ {getattr(self, '_ovf_why', '')}"
        elif not S['cur']: t += f" · 等搬 HDD {pub} 場"
        if S.get('sz_t'):                                                       # V0.7.42.049 還剩多少要搬到 E、預估多久（照搬到 E 的速度）
            left = S.get('c_b', 0) + S.get('i_b', 0); m = left / max(1e6, S.get('rate', 100e6)) / 60
            t += f" · 待搬到 E：C {S.get('c_b', 0) / 1e9:.0f} GB＋{dv} {S.get('i_b', 0) / 1e9:.0f} GB（約 {m / 60:.1f} 小時）" if left > 1e9 else ' · 都搬好了 ✓'
        if S['back']: t += f" · 已從 {dv} 搬回 E {S['back']} 場"
        if S['err']: t += f" · ⚠ {S['err']}"
        return t

    def _ovf_label(self):
        """主程式狀態列右邊一直顯示分流狀態（視窗執行緒）."""
        t = self._ovf_text(); lb = self.__dict__.get('_ovf_lb')
        if not t:
            if lb is not None: lb.hide()
            return
        if lb is None:
            lb = QLabel(); lb.setStyleSheet('color:#f0ad4e;padding:0 6px;'); self.statusBar().addPermanentWidget(lb); self._ovf_lb = lb
        lb.setText(t); lb.show()

    def _ovf_feed(self):
        """V0.8.07 I 那條快沒事做（排隊少於 2 部）而 C 那條還排很多（5 部以上）→ 把 C 上還沒轉的 FLV 搬一部到 I 轉（I 用顯示卡時特別划算）."""
        try:
            if not (self.cfg('rec.ovf_feed') and self.cfg('rec.conv_parallel')): return False
            w = list(_merge_queue().get('waiting') or []); ni = sum(1 for f in w if self._is_ovf_path(f)); nc = sum(1 for f in w if self._is_ssd_path(f))
            return ni < 2 and nc >= 5
        except Exception: return False

    def _ovf_conv_pick(self):
        """V0.7.42.046 C 上還沒轉的 FLV 場次（轉檔排隊裡排在後面的，至少還有一場排在它前面）."""
        q = _merge_queue(); order = list(_merge_order(q))
        act = str(q.get('active') or ''); cur = str((q.get('cur') or {}).get('folder') or '')
        try: lc = str((_HddLane.get().cur or ('', ''))[1])
        except Exception: lc = ''
        rec = self._active_rec_dirs(); sk = self._ovf_st()['skip']
        for f in (reversed(order[1:]) if len(order) >= 2 else []):            # 最後才會轉的先搬（離輪到它最遠）
            p = Path(f)
            if f in (act, cur, lc) or f in rec or not self._is_ssd_path(p) or self._fetched_info(p): continue
            if f in {str(x_ or '') for x_ in _mq_act_t(q)} | {str((c_ or {}).get('folder') or '') for c_ in _mq_cur_t(q)}: continue   # V1.1.41 其他條在轉的也不動
            if time.time() - sk.get(f, 0) < 300: continue
            if (p / '_merge_work').exists() or any(p.glob('*.part')) or not any(p.glob('*.flv')): continue
            return f
        try:                                                                    # 不在任何排隊裡、留在 C 上的 FLV 場次（例如之前沒排進去的）也搬
            busy = set(str(x) for x in (self.__dict__.get('_video_finalizing') or ())) | set(str(x) for x in list(q.get('waiting') or []))
            for d in self._ssd_dir().glob('*/session_*'):
                f = str(d)
                if not d.is_dir() or f in busy or f in (act, cur, lc) or f in rec or self._fetched_info(d): continue
                if time.time() - sk.get(f, 0) < 300 or (d / '_merge_work').exists() or any(d.glob('*.part')): continue
                fl = list(d.glob('*.flv'))
                if not fl or time.time() - max(x.stat().st_mtime for x in fl) < 300: continue      # 5 分鐘內還有寫入的不動
                return f
        except Exception: pass
        return None

    def _ovf_run(self):
        """背景：先搬「轉好、等搬 HDD」的（從 HDD 排隊後面拿），再搬「還沒轉」的 FLV 場次（搬到分流那邊再轉）. 一次一場，搬到沒有為止."""
        try:
            _io_background(True)                                                # 低硬碟優先權：錄影、資料庫先
            while self._ovf_root() is not None and getattr(QApplication.instance(), '_tlm_ovf_owner', self) is self and (self._c_urgent() or self._ovf_feed()):
                urg = self._c_urgent()
                lane = _HddLane.get(); job = None; sk = self._ovf_st()['skip']
                with lane.cv:                                                   # 從 HDD 排隊後面拿（前面的照舊由 HDD 那條搬到 E，兩邊同時清 C）
                    for f in (reversed(list(lane.pub)) if urg else []):
                        if not self._fetched_info(f) and not self._is_ovf_path(f) and time.time() - sk.get(f, 0) >= 300: lane.pub.remove(f); job = ('pub', f); break
                if job is None:
                    try: cf = self._ovf_conv_pick()
                    except Exception: cf = None
                    if cf: job = ('conv', cf)
                if job is None: break
                try: self._ovf_publish(job[1]) if job[0] == 'pub' else self._ovf_move_conv(job[1])
                except Exception as ex:
                    sk[job[1]] = time.time(); self._ovf_st()['err'] = f'{Path(job[1]).name}：{ex}'[:80]
                    if job[0] == 'pub': threading.Timer(600, lambda j=job[1]: _HddLane.get().put('publish', j)).start()   # 出錯：10 分鐘後放回排隊（不會不見）
                    try:
                        with open(LOG_DIR / 'ui_error_log.txt', 'a', encoding='utf-8') as fh: fh.write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] overflow {job}\n{traceback.format_exc()}\n')
                    except Exception: pass
        finally:
            self._ovf_run_on = False; self._ovf_st()['cur'] = ''
            try: _io_background(False)
            except Exception: pass

    def _ovf_copy(self, folder, dst, S):
        """一場資料夾裡的檔案 → dst（.copying → 核對大小 → 改名；資訊檔最後）. 失敗就清掉 .copying 再丟出例外."""
        src_meta = session_meta_path(folder)
        files = [f for f in folder.iterdir() if f.is_file() and f.name != '_fetched.json' and not f.name.endswith(('.part', '.copying'))]
        total = sum(f.stat().st_size for f in files); done = 0
        try:
            dst.mkdir(parents=True, exist_ok=True)
            for f in sorted(files, key=lambda f: f.suffix.lower() == '.json'):
                name = f'{dst.name}.json' if f.resolve() == src_meta.resolve() else f.name
                t = dst / name; tp = t.with_name(t.name + '.copying'); sz = f.stat().st_size
                self._ovf_cp(f, tp, max(10e6, 500e6 * min(100.0, float(self.cfg('perf.bg_pct') or 100)) / 100.0))
                if tp.stat().st_size != sz: raise IOError(f'{f.name} 複製後大小不對')
                os.replace(tp, t); done += sz; S['pct'] = done / max(1, total) * 100
        except Exception:
            for x in dst.glob('*.copying'):
                try: x.unlink()
                except Exception: pass
            raise
        return total

    def _ovf_publish(self, folder):
        """C 上轉好的一場 → 分流資料夾/<主播>/<場次>，成功才刪 C 上的. 還不能搬（還在錄／還在轉）就放回 HDD 排隊、5 分鐘內不再拿."""
        folder = Path(folder); key = str(folder); S = self._ovf_st()
        if not self._ovf_claim(key): return
        try:
            if not folder.exists(): return
            if key in self._active_rec_dirs() or (folder / '_merge_work').exists() or any(folder.glob('*.part')):
                S['skip'][key] = time.time(); _HddLane.get().put('publish', key); return
            root = self._ovf_root()
            if root is None: _HddLane.get().put('publish', key); return
            need = sum(f.stat().st_size for f in folder.iterdir() if f.is_file())
            if shutil.disk_usage(str(root)).free - need < 30 * 1024 ** 3:
                self.__dict__['_ovf_c'] = (time.time(), None); self._ovf_why = f'{root.drive} 空間不夠'; _HddLane.get().put('publish', key); return
            mp4s = sorted(folder.glob('*.mp4')); dst = self._ovf_dst(root, folder)
            self._flv_job(key, state='copy_out', pct=0, msg=f'分流 → {root.drive or root}'); S['cur'] = folder.name; S['pct'] = 0
            try: total = self._ovf_copy(folder, dst, S)
            except Exception as ex:
                self._flv_job(key, state='failed', msg=f'分流失敗（C 上的檔案保留，10 分鐘後重試）：{ex}'); S['err'] = f'{folder.name}：{ex}'[:80]; S['skip'][key] = time.time()
                threading.Timer(600, lambda: _HddLane.get().put('publish', key)).start(); return
            shutil.rmtree(folder, ignore_errors=True)
            try:
                if folder.parent != self._ssd_dir() and not any(folder.parent.iterdir()): folder.parent.rmdir()
            except Exception: pass
            self._ovf_inv = True; S['n'] += 1; S['b'] += total; S['err'] = ''
            self._flv_job(key, state='done' if mp4s else 'failed', pct=100, msg='已分流到 ' + str(root.drive or root), where=str(dst))
            try: self._experiment_status(f'已分流到 {root.drive or root}：{dst.name}（{total / 1e9:.1f} GB）')
            except Exception: pass
        finally:
            S['cur'] = ''; self._ovf_unclaim(key)

    def _ovf_move_conv(self, f):
        """V0.7.42.046 C 上還沒轉的 FLV 場次 → 分流資料夾（在那邊轉 MP4，之後 C 不緊急時再慢慢搬回 E）.
        先從轉檔排隊拿掉（原本等著的那條執行緒輪到時資料夾已經不在，什麼都不做），複製好、確定它沒開始轉，才刪 C 上的，再在分流那邊重新排隊轉檔."""
        folder = Path(f); key = str(folder); S = self._ovf_st(); q = _merge_queue()
        if not self._ovf_claim(key): return
        try:
            root = self._ovf_root()
            if root is None or not folder.exists(): return
            need = sum(x.stat().st_size for x in folder.iterdir() if x.is_file())
            if shutil.disk_usage(str(root)).free - need < 30 * 1024 ** 3:
                self.__dict__['_ovf_c'] = (time.time(), None); self._ovf_why = f'{root.drive} 空間不夠'; return
            _mq_take(q, key); time.sleep(1.0)
            def converting(): return key in {str(x_ or '') for x_ in _mq_act_t(q)} or key in {str((c_ or {}).get('folder') or '') for c_ in _mq_cur_t(q)} or (folder / '_merge_work').exists()   # V1.1.41 四條
            def put_back():
                if _merge_alive(q, key) and key not in list(q.get('waiting') or []): list.append(q['waiting'], key)
            if converting() or key in self._active_rec_dirs(): S['skip'][key] = time.time(); return
            dst = self._ovf_dst(root, folder); S['cur'] = folder.name + '（沒轉）'; S['pct'] = 0
            try: total = self._ovf_copy(folder, dst, S)
            except Exception as ex:
                put_back(); S['err'] = f'{folder.name}：{ex}'[:80]; S['skip'][key] = time.time()
                try: shutil.rmtree(dst, ignore_errors=True) if not any(dst.glob('*.flv')) else None
                except Exception: pass
                return
            if converting():                                                   # 搬的時候輪到它開始轉了：C 上的留著照轉，分流那份刪掉
                shutil.rmtree(dst, ignore_errors=True); S['skip'][key] = time.time(); return
            shutil.rmtree(folder, ignore_errors=True)
            try:
                if folder.parent != self._ssd_dir() and not any(folder.parent.iterdir()): folder.parent.rmdir()
            except Exception: pass
            S['n'] += 1; S['b'] += total; S['cn'] += 1; S['cb'] += total; S['err'] = ''
            self._ovf_inv = True
            threading.Thread(target=self._video_finalize, args=(dst,), daemon=True).start()   # 在分流那邊排隊轉 MP4
            try: self._experiment_status(f'已分流到 {root.drive or root}（還沒轉，在那邊轉）：{dst.name}（{total / 1e9:.1f} GB）')
            except Exception: pass
        finally:
            S['cur'] = ''; self._ovf_unclaim(key)

    def _flv_rows_scan(self, active):
        """Worker thread: every session folder that still has FLVs (HDD and SSD)."""
        if True:
            rows = []; active = self._active_rec_dirs() if active is None else active
            try: names = dict(self.streamer_names)
            except Exception: names = {}
            for root in self._video_roots():
                try:
                    if not root.exists(): continue
                    ds = list(root.glob('*/session_*')) + list(root.glob('session_*'))
                except Exception: continue
                for d in ds:
                    try:
                        if not d.is_dir() or str(d) in active: continue
                        flvs = [f for f in d.glob('*.flv') if f.stat().st_size > 0]
                        if not flvs: continue
                        m = re.match(r'session_(\d+)_(.+?)_(\d{8})-?(\d{6})?', d.name)
                        u = d.parent.name if (d.parent != root and d.parent.name != 'FLV轉檔失敗') else (m.group(2) if m else '')
                        if self._is_ssd_path(d) and self._fetched_info(d): continue     # a working copy of an HDD folder
                        live = ''
                        if m:
                            try: live = datetime.strptime(m.group(3) + (m.group(4) or '000000'), '%Y%m%d%H%M%S').strftime('%Y-%m-%d %H:%M')
                            except Exception: live = ''
                        rows.append({'dir': str(d), 'u': u, 'name': names.get(u, u), 'sid': int(m.group(1)) if m else 0, 'live': live,
                                     'n': len(flvs), 'bytes': sum(f.stat().st_size for f in flvs), 'ssd': self._is_ssd_path(d)})
                    except Exception: pass
            rows.sort(key=lambda r: r['live'] or '', reverse=True)
            return rows

    def _flv_scan_done(self, rows):
        if True:
            self._flv_scanning = False
            if isinstance(rows, dict): self.flv_sel_lab.setText('掃描失敗：' + str(rows.get('error'))); return
            keep = {str(x) for x in self._flv_checked()}
            J = _flv_jobs()
            for k, j in J.items():                               # jobs still running are shown even if the folder moved
                if j.get('state') not in ('done', 'failed') and not any(r['dir'] == k for r in rows):
                    rows.insert(0, {'dir': k, 'u': Path(k).parent.name, 'name': self.streamer_names.get(Path(k).parent.name, Path(k).parent.name), 'sid': 0, 'live': '', 'n': 0, 'bytes': j.get('bytes', 0), 'ssd': False})
            self._flv_rows = rows; tb = self.flv_tb; tb.blockSignals(True); tb.setRowCount(len(rows))
            for i, r in enumerate(rows):
                c = QTableWidgetItem(''); c.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled | Qt.ItemIsSelectable); c.setCheckState(Qt.Checked if r['dir'] in keep else Qt.Unchecked)
                tb.setItem(i, 0, c)
                vals = [f'{r["name"]}  @{r["u"]}' if r['name'] != r['u'] else f'@{r["u"]}', f'{r["sid"]:05d}' if r['sid'] else '', r['live'], str(r['n'] or ''),
                        self._fmt_b(r['bytes']), 'SSD（C）' if r['ssd'] else 'HDD', '']
                for j2, s in enumerate(vals, 1):
                    it = QTableWidgetItem(s)
                    if j2 in (4, 5): it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                    tb.setItem(i, j2, it)
            tb.blockSignals(False); self._flv_refresh(); self._flv_sel_update()

    def _flv_sel_update(self):
        sel = set(self._flv_checked()); rows = [r for r in self._flv_rows if r['dir'] in sel]; b = sum(r['bytes'] for r in rows)
        hdd, conv = self._flv_speeds()
        est = max(2 * b / hdd, b / conv) + 10 * len(rows) if rows else 0
        tot = sum(r['bytes'] for r in self._flv_rows)
        self.flv_sel_lab.setText(f'共 {len(self._flv_rows)} 場 · {self._fmt_b(tot)}　｜　勾選 {len(rows)} 場 · {self._fmt_b(b)}' + (f' · 預估約 {self._fmt_dur(est)}' if rows else ''))

    def _flv_catchup(self):
        """V1.1.28 一次：硬碟上以前留下、還沒轉的 FLV（含 FLV轉檔失敗 資料夾）全部排進「FLV 待處理」，
        照原本的流程一部一部轉（先搬到 SSD → 轉 MP4，要重新壓縮的用顯示卡 → 進影片庫）。正在錄的不動."""
        fl = Path(PACKAGE_ROOT) / '_DB_SSD' / 'flv_catchup_1117.done'
        if fl.exists(): return
        try: fl.parent.mkdir(parents=True, exist_ok=True); fl.write_text(str(time.time()), encoding='utf-8')
        except Exception: pass
        def run_():
            try:
                rows = self._flv_rows_scan(set(self._active_rec_dirs()))
                dirs = [r['dir'] for r in rows if not r.get('ssd')]
                gb = sum(r['bytes'] for r in rows if not r.get('ssd')) / 1e9
                if not dirs: self._wd_log('🎞 積欠的 FLV：沒有要轉的'); return
                self._wd_log(f'🎞 積欠的 FLV：{len(dirs)} 場（{gb:.1f} GB）全部排進「FLV 待處理」，一部一部轉（要重新壓縮的用顯示卡）')
                self._ui_call.emit(lambda d=dirs: self._flv_go(d))
            except Exception as ex: self._wd_log(f'🎞 積欠的 FLV 排隊失敗：{ex}')
        threading.Thread(target=run_, name='TikLiveFlvCatchup', daemon=True).start()

    def _flv_go(self, dirs):
        sel = list(dirs) if dirs is not None else self._flv_checked()
        if not sel:
            if dirs is None: QMessageBox.information(self, 'FLV 待處理', '先勾選要處理的場次。')
            return 0
        lane = _HddLane.get(); n = 0
        for d in sel:
            j = _flv_jobs().get(d)
            if j and j.get('state') not in ('done', 'failed'): continue
            if self._is_ssd_path(d):
                self._flv_job(d, state='ssd_wait', pct=0, msg='', ssd=d); threading.Thread(target=self._video_finalize, args=(Path(d),), daemon=True).start()
            elif self._ssd_root():
                self._flv_job(d, state='queued', pct=0, msg=''); lane.put('fetch', d)
            else:
                self._flv_job(d, state='convert', pct=0, msg='（沒有另一顆 SSD，直接在原硬碟轉）'); threading.Thread(target=self._video_finalize, args=(Path(d),), daemon=True).start()
            n += 1
        self._wd_log(f'FLV 待處理：開始處理 {n} 場')
        if hasattr(self, 'flv_tb'): self._flv_check_all(False); self._flv_refresh()
        return n

    def _flv_cancel(self, dirs):
        """Stop the chosen jobs (none ticked = the ones being worked on now). The FLVs stay where they are and stay in the list."""
        lane = _HddLane.get(); J = _flv_jobs(); sel = list(dirs) if dirs is not None else self._flv_checked()
        keys = [k for k in (sel or list(J)) if (J.get(k) or {}).get('state') in (('queued', 'copy_in', 'ssd_wait', 'convert') if sel else ('copy_in', 'convert'))]
        if not keys: self.statusBar().showMessage('沒有可以取消的工作', 4000); return 0
        n = 0
        for k in keys:
            j = J.get(k) or {}; st = j.get('state')
            if st == 'queued':
                lane.cancel(k); J.pop(k, None)
            elif st == 'copy_in':
                if lane.cur and lane.cur[1] == k: lane.cancel_current()
            elif st in ('ssd_wait', 'convert'):
                j['cancel'] = True
                cur = next((c_ for c_ in _mq_cur_t(_merge_queue()) if c_ and str(c_.get('folder')) == j.get('ssd')), None) or {}   # V1.1.41 四條裡找這部
                if st == 'convert' and j.get('ssd') and str(cur.get('folder')) == j.get('ssd'):
                    p = None if str(cur.get('slot') or '').startswith('H') else (_merge_queue().get('procs') or {}).get(cur.get('tid')) or _merge_queue().get('proc')      # V1.6.63 3060 在壓的：它自己會看到取消，不要停錯別部
                    try:
                        if p and p.poll() is None: _IoGovernor._suspend(p, False); p.kill()
                    except Exception: pass
                elif not j.get('ssd'):                       # converting directly on the HDD: just let it finish
                    j.pop('cancel', None); continue
            n += 1
        self._wd_log(f'FLV 待處理：取消 {n} 場'); self.statusBar().showMessage(f'已取消 {n} 場，FLV 留在原處、場次留在清單', 5000); self._flv_refresh()
        return n

    def _flv_state_text(self, j, act):
        if not j: return ''
        s = j.get('state'); pct = j.get('pct') or 0
        if s == 'convert' and j.get('ssd') and act and any(c_ and str(c_.get('folder')) == j.get('ssd') for c_ in _mq_cur_t(_merge_queue())):
            return f'⚙ SSD 轉檔中 {act["pct"]:.0f}%，還要約 {self._fmt_dur(act["left"])}'
        return {'queued': '⏳ 排隊中', 'copy_in': f'⬇ 複製到 SSD {pct:.0f}%', 'ssd_wait': '⏳ 在 SSD 等轉檔', 'convert': '⚙ 轉檔中' + (j.get('msg') or ''),
                'copy_out': f'⬆ 搬回 HDD {pct:.0f}%', 'done': '✔ 完成（已放進影片庫）', 'failed': '✖ ' + (j.get('msg') or '失敗')}.get(s, s or '')

    def _flv_refresh(self):
        if not hasattr(self, 'flv_tb'): return
        J = _flv_jobs(); act = None
        if any(j.get('state') == 'convert' for j in J.values()):
            try: act = next((x for x in self._merge_estimates_cached()['items'] if x.get('state') == 'active'), None)   # TK_V0.8.34.022 背景算、10 秒快取
            except Exception: act = None
        self.flv_tb.blockSignals(True)
        for i, r in enumerate(self._flv_rows):
            it = self.flv_tb.item(i, 7)
            if it is not None:
                t = self._flv_state_text(J.get(r['dir']), act)
                if it.text() != t: it.setText(t)
        self.flv_tb.blockSignals(False)
        lane = _HddLane.get(); pub, fet = lane.waiting(); cur = lane.cur; pr = lane.prog
        try: lane.limit = float(self.cfg('rec.hdd_copy_limit'))
        except Exception: pass
        if hasattr(self, 'flv_pause_btn'): self.flv_pause_btn.setText('▶ 繼續' if lane.paused else '⏸ 暫停')
        root = self._ssd_root(); free = self._ssd_free()
        hdd, conv = self._flv_speeds()
        msg = []
        if cur:
            what = '搬回 HDD' if cur[0] == 'publish' else '複製到 SSD'
            msg.append(f'<b>硬碟工作：</b>{what} {Path(cur[1]).name}' + (f'（{pr["done"] / max(1, pr["total"]) * 100:.0f}%，{self._fmt_b(pr["done"])} / {self._fmt_b(pr["total"])}）' if pr else ''))
        else: msg.append('<b>硬碟工作：</b>' + ('⏸ 暫停中' if lane.paused else '閒置'))
        if lane.paused and cur: msg[-1] += '　<span style="color:#f0ad4e">⏸ 暫停中</span>'
        _t = _IoThrottle.get(); msg.append(f'SSD → HDD 傳輸速度：{(str(round(_t.pct)) + "%（約 " + fmt_rate(_t.rate()) + "，穩定傳輸）") if _t.pct < 100 else "不限速"}（設定 → 錄音 可以改），目前實際 {fmt_rate(_t.speed())}，E 槽現在忙碌 {(_IoGovernor.get().busy or 0):.0f}%')
        msg.append(f'等著搬回 HDD {len(pub)} 個 · 等著複製到 SSD {len(fet)} 個 · HDD 實測 {fmt_rate(hdd)} · SSD 轉檔約 {fmt_rate(conv)}')
        try:                                                                    # V1.4.29 💾
            hp = self._pub_hold_pub()
            if hp['on']: msg.append(f"💾 做完的先留在 C 槽：{hp['n']} 場 {hp['gb']} GB（C 槽現在用 {hp['c_pct']}%，到 {hp['pct']}% 才開始搬到影片庫）")
        except Exception: pass
        msg.append(f'SSD 工作資料夾：{self._ssd_dir()}（剩 {self._fmt_b(free)}）' if root else
                   f'<span style="color:#f0ad4e">沒有使用 SSD 暫存（{"設定裡關掉了" if not self.cfg("rec.ssd_stage") else "主程式和影片庫在同一顆硬碟"}），會直接在原硬碟轉檔。</span>')
        self.flv_lane.setText('<br>'.join(msg))
        self.flv_intro.setText(
            '這裡列出所有還沒轉成 MP4 的 FLV（以前累積的、轉檔失敗的）。程式<b>不會自動</b>處理它們，勾選後按「處理勾選的」才會開始；其餘放著不動。<br>'
            f'處理方式：先把 FLV 從 HDD 一次複製到 SSD → 在 SSD 上轉成 MP4（HDD 這時是空的，下一部同時複製過來）→ MP4 一次搬回 HDD 影片庫，確認無誤才刪 HDD 上的 FLV。'
            f'<br><span style="color:{THEME["subtext"]}">新的直播：錄影直接存在 SSD，下播後在 SSD 轉好才搬到影片庫（依主播分類放資料夾），不會再排隊卡在 HDD。</span>')

    def _lib_default_cat(self):
        """Folder for streamers without a category (new rule): the one picked on the 影片庫重整 page, else a folder with OTHER in its name."""
        cats=self._cats(); want=str(self.ui_settings.value('lib_default_cat','') or '')
        if want and any(c['folder']==want for c in cats): return want
        c=next((c for c in cats if 'OTHER' in c['folder'].upper()),None)
        return c['folder'] if c else ''

    def _lib_target_rel(self, u, name):
        """Where a library file belongs (relative to the library root, / separated)."""
        ext=Path(str(name)).suffix.lower(); sub=self._cat_folder(u) if u else ''
        if not self._lib_v2(): return f'{sub}/{name}' if sub else str(name)
        if ext in ('.m4a','.mp3'): return f'{self.LIB_V2_M4A}/{name}'
        if ext=='.flv': return f'{self.LIB_V2_FLVFAIL}/{name}'
        sub=sub or self._lib_default_cat()
        return f'{sub}/{name}' if sub else str(name)

    def _lib_json_migrate(self):
        """New rule: move everything in _JSON into ALL_JSON (files that already exist there are left alone). Returns how many moved."""
        if not self._lib_v2(): return 0
        r=self._lib_root(); old=r/'_JSON'; new=r/self.LIB_V2_JSON; n=0
        if not old.is_dir(): return 0
        new.mkdir(parents=True,exist_ok=True)
        for f in list(old.rglob('*')):
            if not f.is_file(): continue
            t=new/f.relative_to(old)
            if t.exists(): continue
            try: t.parent.mkdir(parents=True,exist_ok=True); os.replace(f,t); n+=1
            except OSError: pass
        for d in sorted((x for x in old.rglob('*') if x.is_dir()),key=lambda x:-len(str(x))):
            try: d.rmdir()
            except OSError: pass
        try: old.rmdir()
        except OSError: pass
        if n: self._lib_invalidate()
        return n

    def _lib_invalidate(self):
        c=getattr(self,'_lib_cache',None)                                       # TK_V0.8.34.021 不丟掉舊的：標成過期；TK_V0.8.34.024 世代號＋1（正在跑的重建結果也算過期）
        self._lib_gen=self.__dict__.get('_lib_gen',0)+1
        self._lib_cache=(c[0],c[1],0,c[3]) if c else None; self._web_mi_cache=None
        try: self.__dict__.get('_web_rf_cache',{}).clear()
        except Exception: pass

    def _lib_index(self):
        """session id -> {'video':[(json_path,payload)], 'audio':[...]} from _JSON (cached; refreshed when the folder changes)."""
        dirs=[d for d in self._lib_json_dirs() if d.is_dir()]
        if not dirs: return {}
        mt=tuple(d.stat().st_mtime_ns for d in dirs); jd='|'.join(str(d) for d in dirs)
        c=getattr(self,'_lib_cache',None)
        if c and c[0]==jd and c[1]==mt and time.time()-c[2]<300: return c[3]
        lk=self.__dict__.setdefault('_lib_lk',threading.Lock())                # TK_V0.8.34.019 同時只重建一次：別人在重建、手上有舊的就先用舊的
        inval=bool(c) and not c[2]                                              # TK_V0.8.34.024 剛被標「過期」（有檔案改了）：背景執行緒一定要等重建好的
        if threading.current_thread() is threading.main_thread():             # TK_V0.8.34.026 畫面執行緒絕不自己重建（會卡住）：交給背景，先回舊的；完全沒有時最多等 3 秒
            if not self.__dict__.get('_lib_bgrun'):
                self._lib_bgrun=True; ev_=self.__dict__.setdefault('_lib_ev',threading.Event()); ev_.clear()
                def _rb():
                    try: self._lib_index()
                    except Exception: pass
                    finally: self._lib_bgrun=False; ev_.set()
                threading.Thread(target=_rb,name='TikLiveLibIdx',daemon=True).start()
            if c: return c[3]
            try: self.__dict__.get('_lib_ev',threading.Event()).wait(3.0)
            except Exception: pass
            c=getattr(self,'_lib_cache',None)
            return c[3] if c else {}
        if c and c[0]==jd and not inval:
            if not lk.acquire(blocking=False): return c[3]
        else: lk.acquire()
        gen0=self.__dict__.get('_lib_gen',0)
        try:
            c2=getattr(self,'_lib_cache',None)                                  # 等鎖的時候別人已經重建好了（而且是在標過期之後）：直接用
            if c2 and c2[0]==jd and c2[1]==mt and c2[2] and time.time()-c2[2]<300: return c2[3]
            FC=self.__dict__.setdefault('_lib_fc',{}); idx={}; seen=set(); live=set()     # 每個 JSON 記修改時間＋大小：沒變的不再讀（以前每 5 分鐘全部重讀幾千個檔）
            for f in [f for d in dirs for f in d.glob('*.json')]:
                if f.name.lower() in seen: continue                 # V0.6.06 same JSON in ALL_JSON and _JSON: the new one wins
                seen.add(f.name.lower())
                try: st_=f.stat(); k_=(st_.st_mtime_ns,st_.st_size)
                except Exception: continue
                live.add(str(f)); fc=FC.get(str(f))
                if fc and fc[0]==k_: p=fc[1]
                else:
                    try: p=json.loads(f.read_text(encoding='utf-8'))
                    except Exception: continue
                    FC[str(f)]=(k_,p)
                if not isinstance(p,dict): continue
                try: sid=int(p.get('session_id'))
                except Exception: continue
                kind=p.get('kind') or ('video' if _plist(p.get('parts')) else 'audio')
                idx.setdefault(sid,{}).setdefault(kind,[]).append((f,p))
            for k_ in [k_ for k_ in FC if k_ not in live]: FC.pop(k_,None)
            self._lib_cache=(str(jd),mt,(time.time() if self.__dict__.get('_lib_gen',0)==gen0 else 0),idx)   # 重建途中又被標過期：存起來但仍算過期
            return idx
        finally: lk.release()

    def _lib_audio_files(self, session_id):
        root=self._lib_root(); out=[]
        for f,p in self._lib_index().get(int(session_id),{}).get('audio',[]):
            for n in (p.get('audio_files') or ([p['audio_file']] if p.get('audio_file') else [])):
                fp=root/str(n)
                if fp.exists() and fp.is_file() and fp.stat().st_size>0: out.append((fp,p))
        return out

    def _lib_names(self):
        """username -> nickname: roster first, then the newest nickname the database saw."""
        out={}
        for u,n,_ in self._web_db("SELECT username,streamer_name,MAX(id) FROM sessions WHERE COALESCE(streamer_name,'')<>'' GROUP BY username"):
            if n and str(n)!=str(u): out[str(u)]=str(n)
        for u,n in getattr(self,'streamer_names',{}).items():
            if n and str(n)!=str(u): out[str(u)]=str(n)
        return out

    def _lib_plan(self, only_dirs):
        """Work out every move without touching anything. Returns a list of jobs (one per old session folder)."""
        root=self._lib_root(); names=self._lib_names(); jobs=[]
        sess={int(r[0]):(str(r[1]),r[2],r[3]) for r in self._web_db('SELECT id,username,live_start_epoch,started_at FROM sessions')}
        active_v={str(Path(r.get('dir',''))) for r in list(getattr(self,'video_recorders',{}).values())}
        active_a={str(Path(r.get('dir',''))) for r in list(getattr(self,'experiment_recorders',{}).values())}
        try: q=_merge_queue(); busy={str(Path(x)) for x in list(q['waiting'])+[x for x in _mq_act_t(q) if x]}
        except Exception: busy=set()
        dirs=[]
        if only_dirs is not None: dirs=[(Path(d),k) for d,k in only_dirs]
        else:
            for r in {self.video_root(), PACKAGE_DIR/'TikLiveMonitor_Video', PACKAGE_DIR.parent/'Video'}:
                if r.exists(): dirs+=[(d,'video') for d in list(r.glob('*/session_*'))+list(r.glob('session_*')) if d.is_dir()]
            for r in self._audio_roots():
                if r and r.exists(): dirs+=[(d,'audio') for d in r.glob('session_*') if d.is_dir()]
        # names already used in the library (lower case)
        taken=set()
        if root.exists():                                    # V0.6.06 names used anywhere in the library (root + its folders)
            for f in root.glob('*'):
                try:
                    if f.is_file(): taken.add(f.name.lower())
                    elif f.is_dir() and not f.name.lower().startswith('session_') and f.name not in ('_JSON',self.LIB_V2_JSON): taken.update(x.name.lower() for x in f.iterdir() if x.is_file())
                except Exception: pass
        sid_base={}
        for sid,kinds in self._lib_index().items():
            for kind,lst in kinds.items():
                for _f,p in lst:
                    if p.get('base'): sid_base.setdefault(sid,p['base'])
        bases_used={b.lower() for b in sid_base.values()}
        def base_for(sid,u,live):
            if sid in sid_base: return sid_base[sid]
            nick=names.get(u) or u
            b0=f'{self._lib_safe(nick)}_{datetime.fromtimestamp(float(live)).strftime("%Y%m%d_%H%M%S")}' if live else f'{self._lib_safe(nick)}_session{sid}'
            b=b0; k=2
            while b.lower() in bases_used or any(n.startswith(b.lower()+'.') for n in taken): b=f'{b0}_{k}'; k+=1
            sid_base[sid]=b; bases_used.add(b.lower()); return b
        def file_name(b,ext):
            n=f'{b}{ext}'; k=2
            while n.lower() in taken: n=f'{b}_p{k}{ext}'; k+=1
            taken.add(n.lower()); return n
        for d,kind in sorted(dirs,key=lambda x:str(x[0])):
            job={'dir':str(d),'kind':kind,'moves':[],'orphans':[],'skip':'','warn':'','sid':None,'user':'','name':'','base':''}
            jobs.append(job)
            m=re.match(r'session_(\d+)_',d.name)
            if not m: job['skip']='資料夾名稱不是 session_ 開頭'; continue
            mp=session_meta_path(d)
            try: meta=json.loads(mp.read_text(encoding='utf-8')) if mp.exists() else None
            except Exception: meta=None
            if meta is None: job['skip']='沒有 json 資訊檔（保留原處）'; continue
            try: sid=int(meta.get('session_id') or m.group(1))
            except Exception: sid=int(m.group(1))
            job['sid']=sid
            u=str(meta.get('username') or (sess.get(sid) or ('',))[0] or '')
            job['user']=u; job['name']=names.get(u) or u
            if not names.get(u): job['warn']='沒有暱稱，暫用帳號'
            if str(d) in active_v or str(d) in active_a: job['skip']='錄影／錄音中'; continue
            if str(d) in busy or (d/'_merge_work').exists() or any(d.glob('*.part')): job['skip']='正在轉檔'; continue
            live=None
            if sid in sess:
                live=sess[sid][1]
                if not live:
                    try: live=datetime.fromisoformat(str(sess[sid][2])).timestamp()
                    except Exception: live=None
            if not live: live=meta.get('live_start')
            files=[f for f in d.iterdir() if f.is_file() and f.resolve()!=mp.resolve()]
            if kind=='video':
                if any(f.suffix.lower()=='.flv' and f.stat().st_size>0 for f in files): job['skip']='還有 FLV 沒合併成 MP4'; continue
                ref=[]
                for x in sorted(meta.get('parts',[]),key=lambda x:int(x.get('part',0) or 0)):
                    n=str(x.get('file') or '')
                    if n and Path(n).suffix.lower()=='.mp4' and (d/n).exists() and n not in ref: ref.append(n)
                mf=str(meta.get('merged_file') or '')
                if mf and (d/mf).exists() and mf not in ref: ref.append(mf)
            else:
                st=str(meta.get('status') or '')
                ref=[n for n in (meta.get('audio_files') or ([meta['audio_file']] if meta.get('audio_file') else [])) if (d/str(n)).exists()]
                if not ref:
                    ref=[f.name for f in files if f.suffix.lower() in ('.m4a','.mp3') and '.gain150' not in f.name.lower() and f.stat().st_size>0]
                good=[n for n in ref if (d/str(n)).stat().st_size>=(1024 if meta.get('ts_converted_by') else 100*1024)]      # V0.6.10 a real M4A is there: leftover TS goes to _未登記
                if any(f.suffix.lower()=='.ts' and f.stat().st_size>0 for f in files) and not good: job['skip']='錄音還沒轉成 M4A（只有 TS）'; continue
                if st and st not in ('READY','DONE') and not ref: job['skip']=f'錄音狀態 {st}'; continue
            if not ref: job['skip']='沒有可用的影片／錄音檔'; continue
            b=base_for(sid,u,live); job['base']=b
            for n in ref:                                       # V0.5.73 category folder / V0.6.06 new rule (MP4 → 分類, M4A → ALL_M4A)
                ext=Path(n).suffix.lower()
                job['moves'].append((str(d/n),str(root/self._lib_target_rel(u,file_name(b,ext)))))
            refset={str(d/n) for n in ref}
            for f in files:
                if str(f) not in refset and f.suffix.lower() not in ('.json',):
                    job['orphans'].append((str(f),str(self._lib_unreg_dir()/('舊_'+d.name)/f.name)))
            # json goes next to the others, named after the first file
            first=Path(job['moves'][0][1]).name
            job['json_old']=str(mp); job['json_new']=str(self._lib_json_dir()/f'{first}.json')
            new=dict(meta); ren={Path(a).name:Path(b2).relative_to(root).as_posix() for a,b2 in job['moves']}
            if kind=='video':
                parts=[]
                for x in meta.get('parts',[]):
                    y=dict(x)
                    if str(y.get('file') or '') in ren: y['file']=ren[str(y['file'])]
                    parts.append(y)
                new['parts']=parts
                if new.get('merged_file') in ren: new['merged_file']=ren[new['merged_file']]
            else:
                new['audio_files']=[ren.get(str(n),str(n)) for n in (meta.get('audio_files') or ([meta['audio_file']] if meta.get('audio_file') else ref))]
                new['audio_file']=new['audio_files'][0] if new['audio_files'] else ren.get(ref[0])
            new.update({'kind':kind,'session_id':sid,'username':u,'nickname':names.get(u) or u,'base':b,'live_start':live,
                        'published_from':str(d),'published_at':datetime.now().astimezone().isoformat(timespec='seconds'),'published_by':APP_VERSION})
            job['payload']=new
        return jobs

    def _lib_execute(self, jobs, progress):
        """Do the moves of a plan. Every step is written to a log first so 還原 can put everything back."""
        logd=self._lib_json_dir()/'_整理紀錄'; logd.mkdir(parents=True,exist_ok=True)
        log=logd/f'整理_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        k=2
        while log.exists() or log.with_name(log.stem+'_已還原.json').exists(): log=logd/f'整理_{datetime.now().strftime("%Y%m%d_%H%M%S")}_{k}.json'; k+=1      # V0.6.10 two runs in one second
        done=[]; ok=0; fail=[]
        def save():
            try:
                tmp=log.with_suffix('.tmp'); tmp.write_text(json.dumps({'version':APP_VERSION,'steps':done},ensure_ascii=False,indent=1),encoding='utf-8'); os.replace(tmp,log)
            except Exception: pass
        todo=[j for j in jobs if not j.get('skip') and j.get('moves') and not j.get('off')]
        for i,j in enumerate(todo):
            if progress: progress(i,len(todo),Path(j['dir']).name)
            d=Path(j['dir'])
            active={str(Path(r.get('dir',''))) for r in list(getattr(self,'video_recorders',{}).values())+list(getattr(self,'experiment_recorders',{}).values())}
            if str(d) in active or any(d.glob('*.flv')) and j['kind']=='video':
                fail.append((d.name,'開始錄影了，略過')); continue
            step={'dir':str(d),'moves':[],'json_old':j['json_old'],'json_new':j['json_new'],'old_meta':None}
            try:
                step['old_meta']=Path(j['json_old']).read_text(encoding='utf-8')
                for a,b in j['moves']+j['orphans']:
                    self._lib_move(a,b); step['moves'].append([a,b]); done_tmp=True
                jn=Path(j['json_new']); jn.parent.mkdir(parents=True,exist_ok=True)
                jn.write_text(json.dumps(j['payload'],ensure_ascii=False,indent=2),encoding='utf-8')
                try: Path(j['json_old']).unlink()
                except Exception: pass
                for leftover in (d/'_merge_work',):
                    shutil.rmtree(leftover,ignore_errors=True)
                try:
                    d.rmdir()
                    if d.parent.name not in ('TikLiveMonitor_Video','TikLiveMonitor_History_M4A','Video',self.LIB_V2_FLVFAIL,'_錄音中') and not any(d.parent.iterdir()): d.parent.rmdir()
                except Exception: pass
                ok+=1
            except Exception as ex:
                fail.append((d.name,str(ex)))
                for a,b in reversed(step['moves']):          # put this folder back as it was
                    try: self._lib_move(b,a)
                    except Exception: pass
                step['moves']=[]
                try: Path(j['json_new']).unlink()
                except Exception: pass
                continue
            done.append(step); save()
        self._lib_invalidate()
        if progress: progress(len(todo),len(todo),'')
        return {'ok':ok,'fail':fail,'log':str(log) if done else ''}

    def _lib_undo(self, log_path):
        """Put every file of one organize run back where it was."""
        data=json.loads(Path(log_path).read_text(encoding='utf-8')); back=0; fail=[]
        for st in reversed(data.get('steps',[])):
            try:
                d=Path(st['dir']); d.mkdir(parents=True,exist_ok=True)
                for a,b in reversed(st.get('moves',[])):
                    if Path(b).exists() and not Path(a).exists(): self._lib_move(b,a); back+=1
                if st.get('old_meta') and not Path(st['json_old']).exists(): Path(st['json_old']).write_text(st['old_meta'],encoding='utf-8')
                try: Path(st['json_new']).unlink()
                except Exception: pass
            except Exception as ex: fail.append((Path(st.get('dir','')).name,str(ex)))
        try: Path(log_path).rename(Path(log_path).with_name(Path(log_path).stem+'_已還原.json'))
        except Exception: pass
        self._lib_invalidate()
        return back,fail

    def _lib_auto_publish(self, folder, kind):
        """After a recording is finished (MP4 merged / M4A saved): move it into the library right away."""
        if not self.cfg('rec.lib_auto'): return
        try:
            if True:                                        # V0.8.08 連「規劃」（掃影片庫）也放背景：以前在畫面執行緒掃 E 槽，E 忙時會卡住
                def run():                                  # V0.6.43 從 SSD 搬到影片庫要複製（限速），放背景做，不卡畫面
                    try:
                        _io_background(True)
                        jobs=self._lib_plan(only_dirs=[(folder,kind)])
                        if not (jobs and not jobs[0].get('skip') and jobs[0].get('moves')): return
                        r=self._lib_execute(jobs)
                        if r['ok']: self._experiment_status('已整理：'+'、'.join(Path(b).name for _a,b in jobs[0]['moves']))
                    except Exception as ex:
                        self._experiment_status(f'整理檔名失敗（檔案留在原處）：{ex}')
                    finally:
                        try: _io_background(False)
                        except Exception: pass
                threading.Thread(target=run,daemon=True,name='lib-publish').start()
        except Exception as ex:
            try: self._experiment_status(f'整理檔名失敗（檔案留在原處）：{ex}')
            except Exception: pass

    def lib_organize_dialog(self):
        """History page button: preview every rename/move, untick what you want to keep, then 開始整理 (or 還原上次)."""
        from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem
        jobs=self._lib_plan()
        dlg=QDialog(self); dlg.setWindowTitle('整理影片／錄音檔名'); dlg.resize(1180,680)
        v=QVBoxLayout(dlg)
        root=self._lib_root()
        todo=[j for j in jobs if not j['skip'] and j['moves']]; skip=[j for j in jobs if j['skip']]
        warn=[j for j in todo if j['warn']]
        head=QLabel(f'整理後：所有 MP4 / M4A 都放在 <b>{root}</b>，檔名＝<b>暱稱_開播日期_時間</b>（例：小宅宅_20261007_235612.mp4）；'
                    f'同一場有多個檔案時加 _p2、_p3。JSON 放在 <b>{root/"_JSON"}</b>。沒被任何 JSON 用到的檔案移到 _未登記，不會刪除。<br>'
                    f'可整理 <b>{len(todo)}</b> 個、略過 {len(skip)} 個' + (f'、<span style="color:#f0ad4e">{len(warn)} 個沒有暱稱（暫用帳號，可先到主播清單補暱稱再整理）</span>' if warn else '') + '。取消勾選＝這次不整理。')
        head.setWordWrap(True); head.setTextFormat(Qt.RichText); v.addWidget(head)
        tree=QTreeWidget(); tree.setHeaderLabels(['整理','場次','主播','原本','整理後','說明']); tree.setRootIsDecorated(False); tree.setAlternatingRowColors(True)
        for j in jobs:
            olds='、'.join(Path(a).name for a,_ in j['moves']) or Path(j['dir']).name
            news='、'.join(Path(b).name for _,b in j['moves'])
            note=j['skip'] or j['warn'] or ''
            if j['orphans']: note=(note+'；' if note else '')+f'{len(j["orphans"])} 個未登記檔案 → _未登記'
            it=QTreeWidgetItem(['',f'{j["sid"]:05d}' if j['sid'] else '',f'{j["name"]} @{j["user"]}' if j['user'] else '',olds,news,note])
            if not j['skip'] and j['moves']: it.setCheckState(0,Qt.Checked)
            else: it.setDisabled(True)
            it.setData(0,Qt.UserRole,id(j)); tree.addTopLevelItem(it)
        for c,wd in enumerate([50,60,190,330,330,260]): tree.setColumnWidth(c,wd)
        v.addWidget(tree,1)
        prog=QLabel(''); v.addWidget(prog)
        row=QHBoxLayout()
        logs=sorted((p for p in (self._lib_json_dir()/'_整理紀錄').glob('整理_*.json') if not p.stem.endswith('_已還原')),key=lambda p:p.name) if (self._lib_json_dir()/'_整理紀錄').exists() else []
        ub=QPushButton('↩ 還原上次整理'+(f'（{logs[-1].stem[3:]}）' if logs else '')); ub.setEnabled(bool(logs)); row.addWidget(ub)
        row.addStretch()
        cancel=QPushButton('取消'); row.addWidget(cancel)
        go=QPushButton(f'開始整理（{len(todo)}）'); go.setObjectName('start'); go.setEnabled(bool(todo)); row.addWidget(go)
        v.addLayout(row)
        cancel.clicked.connect(dlg.reject)
        byid={id(j):j for j in jobs}
        def undo():
            if QMessageBox.question(dlg,'還原','把上次整理移動過的檔案全部放回原本的資料夾？')!=QMessageBox.Yes: return
            n,f=self._lib_undo(logs[-1])
            QMessageBox.information(dlg,'還原',f'已放回 {n} 個檔案。'+('\n\n沒放回：\n'+'\n'.join(f'{a}：{b}' for a,b in f[:15]) if f else ''))
            dlg.accept()
        ub.clicked.connect(undo)
        def start():
            for i in range(tree.topLevelItemCount()):
                it=tree.topLevelItem(i); j=byid.get(it.data(0,Qt.UserRole))
                if j is not None: j['off']=(it.checkState(0)!=Qt.Checked)
            n=sum(1 for j in jobs if not j['skip'] and j['moves'] and not j.get('off'))
            if not n: return
            go.setEnabled(False); cancel.setEnabled(False); ub.setEnabled(False); tree.setEnabled(False)
            res={}
            def worker():
                res.update(self._lib_execute(jobs,progress=lambda i,t,name: self._ui_call.emit(lambda i=i,t=t,name=name: prog.setText(f'整理中 {i}/{t}　{name}'))))
                self._ui_call.emit(finish)
            def finish():
                msg=f'完成：整理了 {res.get("ok",0)} 場。'
                if res.get('fail'): msg+='\n\n沒有整理（檔案都還在原處）：\n'+'\n'.join(f'{a}：{b}' for a,b in res['fail'][:20])
                msg+=f'\n\n檔案位置：{root}\n不滿意可以按「整理影片檔名」→「還原上次整理」。'
                QMessageBox.information(dlg,'整理影片／錄音檔名',msg); dlg.accept()
                try: self._last_live_cache=None; self._bg_refresh_last['sessions']=0
                except Exception: pass
            threading.Thread(target=worker,daemon=True).start()
        go.clicked.connect(start)
        dlg.exec()

    def delete_sessions(self, ids, confirm):
        ids=sorted({int(x) for x in ids})
        busy=self._busy_session_ids() & set(ids)
        if busy:
            QMessageBox.warning(self,'刪除場次','直播中／錄音中的場次不能刪除：'+'、'.join(f'#{i:05d}' for i in sorted(busy))); return False
        label='、'.join(f'#{i:05d}' for i in ids[:8])+(f' 等 {len(ids)} 場' if len(ids)>8 else '')
        if confirm:
            steps=[('刪除場次（1/2）',f'確定要刪除 {label} 嗎？\n\n這些場次的留言、禮物、按讚、觀眾紀錄都會從歷史資料刪除（錄音檔與 LOG 資料夾不會刪）。刪除前會自動備份資料庫。',('del','cancel')),
                   ('刪除場次（2/2）',f'最後確認：刪除 {label}？','cancel_del')]
            for title,msg,order in steps:
                if not self._confirm_delete_step(title,msg,order):
                    self.statusBar().showMessage('已取消刪除'); return False
        if self.__dict__.get('_delsess_run'):
            self.statusBar().showMessage('上一批刪除場次還在處理，請稍等'); return False
        try:                                                                    # TK_V0.8.34.019 備份要整個資料庫複製一份：C 槽空間不夠就不做（C 絕對不能滿）
            dbsz=os.path.getsize(DB_PATH); fr=shutil.disk_usage(str(Path(DB_PATH).parent)).free
            if fr < dbsz*1.5 + float(self.cfg('rec.ssd_min_free') or 60)*1024**3*0.5:
                msg_=f'資料庫所在硬碟剩 {fr/1e9:.0f} GB，不夠先備份（資料庫 {dbsz/1e9:.1f} GB）：這次先不刪，請先清出空間'
                if confirm: QMessageBox.warning(self,'刪除場次',msg_)
                else: self.statusBar().showMessage(msg_)
                return False
        except Exception: pass
        self._delsess_run=True; self.statusBar().showMessage(f'正在背景刪除 {len(ids)} 場（先備份資料庫）…')
        def work():                                                             # TK_V0.8.34.019 備份＋刪除改在背景做（以前在畫面執行緒，大資料庫會卡住整個程式）
            try:
                backup=backup_database(DB_PATH,'delete')
                delete_sessions_from_db(DB_PATH,ids)
            except Exception as e:
                err=str(e); self._delsess_run=False
                def fail(err=err):
                    if confirm: QMessageBox.warning(self,'刪除場次','刪除失敗：'+err)
                    else: self.statusBar().showMessage('刪除場次失敗：'+err)
                self._ui_call.emit(fail); return
            def done(backup=backup):
                self._delsess_run=False
                for i in range(self.stream_tabs.count()-1,-1,-1) if self.stream_tabs else []:
                    w=self.stream_tabs.widget(i)
                    try:
                        if self._tab_kind(i)=='history' and int(w.property('session_id')) in ids: self.stream_tabs.removeTab(i)
                    except Exception: pass
                self._last_live_cache=None; self._bg_refresh_last['sessions']=0; self._bg_refresh('sessions')
                self.statusBar().showMessage(f'已刪除 {len(ids)} 場（備份：{backup.name}）')
            self._ui_call.emit(done)
        threading.Thread(target=work,name='TikLiveDelSess',daemon=True).start()
        return True

    def rebuild_diag_checks(self):
        if not hasattr(self,'diag_layout') or not hasattr(self,'stream_list'): return
        while self.diag_layout.count():
            item=self.diag_layout.takeAt(0); widget=item.widget()
            if widget: widget.deleteLater()
        self.diag_checks=[]
        for i in range(self.stream_list.count()):
            it=self.stream_list.item(i); u=it.data(Qt.UserRole); cb=QCheckBox(f'@{u}  {self.streamer_names.get(u,u)}'); cb.setProperty('username',u); self.diag_checks.append(cb); self.diag_layout.addWidget(cb)
        self.diag_layout.addStretch(); self.filter_diag_checks(self.diag_search.text() if hasattr(self,'diag_search') else '')

    def _rebuild_levelup_view(self):
        if not hasattr(self,'dash_levelup'): return
        self.dash_levelup.model.clear()
        rows=sorted(self.levelup_rows,key=lambda x: float(x.get('real_ts',0) or 0), reverse=True)[:3]
        for d in rows:
            old=d.get('old_level'); new=d.get('new_level')
            label=f"Lv.{old} → Lv.{new}" if old is not None else f"升至 Lv.{new}"
            self.dash_levelup.model.append([fmt_real_sec(d.get('real_ts')),d.get('nickname',''),label])

    def rebuild_like_view(self, now, sig):
        now=time.time() if now is None else now
        win=self.like_window_seconds
        active=[s for s in self.like_segments if now-float(s.get('last_ts',now)) < win]
        closed=[s for s in self.like_segments if not (now-float(s.get('last_ts',now)) < win)]
        active.sort(key=lambda x:float(x.get('last_ts',0)), reverse=True)
        closed.sort(key=lambda x:float(x.get('first_ts',0)), reverse=True)
        like_state=self._capture_like_scroll(self.likes_table) if hasattr(self,'likes_table') else {'top':True,'value':0,'anchor':None}
        dash_like_state=self._capture_like_scroll(self.dash_like) if hasattr(self,'dash_like') else {'top':True,'value':0,'anchor':None}
        self._like_view_signature=sig if sig is not None else self._like_signature(now)
        self._like_dirty=False; self._like_last_rebuild=time.time()
        full=[]
        def add(seg):
            full.append([fmt_real_sec(seg['first_ts']),fmt_elapsed(seg.get('first_live_sec')),seg.get('username',''),seg.get('nickname',''),seg.get('count',0),seg['room_total'] if seg.get('room_total') is not None else '—'])
        for seg in active: add(seg)
        if active and closed: full.append(['──────── 已結算紀錄 ────────','','','','',''])
        for seg in closed[:3000]: add(seg)                                     # V1.2.17 已結算只列最近 3000 筆（LOG：大場次重畫一次卡 4 秒）
        # Dashboard 即時點讚 (V0.4.51): no time column.
        #   top    = users liking within the last 5 minutes (current streak), most likes first
        #   bottom = every user's total likes this session, most likes first
        def who(seg): return seg.get('nickname') or seg.get('username') or '—'
        e_=self.__dict__.get('_lk_e'); O_=e_.out() if e_ is not None else {}; ev=lambda seg: (O_.get(id(seg)) or (0,int(seg.get('count',0) or 0)))[1]      # V1.6.60 照總數估的（使用者 12/29：TikTok 只送一部分的名字，每十分鐘照總數調一次）
        dash=[[who(seg),ev(seg)] for seg in sorted(active,key=ev,reverse=True)]
        totals={}; names={}
        for seg in self.like_segments:
            k=seg.get('_key') or who(seg)
            totals[k]=totals.get(k,0)+ev(seg); names[k]=who(seg)
        if totals:
            dash.append(['── 本場累計（照總數估，留 5% 給沒名字的）──' if e_ is not None and e_.act<(e_.room()-e_.pre)*.93 else '──── 本場累計 ────',''])
            dash.extend([names[k],n] for k,n in sorted(totals.items(),key=lambda kv:kv[1],reverse=True)[:1000])   # V1.2.17 累計只列前 1000 位
        # one model reset per table instead of thousands of row-insert signals
        P_=lambda R: _PreparedRows(tuple('' if x is None else str(x) for x in r) for r in R)
        self.likes_model.replace_rows(P_(full), prepared=True); self.dash_like.model.replace_rows(P_(dash), prepared=True)
        QTimer.singleShot(0, lambda st=like_state: self._restore_like_scroll(self.likes_table,st))
        QTimer.singleShot(0, lambda st=dash_like_state: self._restore_like_scroll(self.dash_like,st))
        self._identity_dirty=True
