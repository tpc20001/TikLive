"""V1.5.36 主程式瘦身：設定、更新、其他。
從 app.py 的 MainWindow 原封不動搬出來，第一次用到才載入（app.py 的 _lz）；全域變數用的是 app.py 的。
改這裡的函式內容可以直接改；要加參數，app.py 那一行也要一起改（預設值寫在 app.py）。
"""
from __future__ import annotations


class MainWindow:
    def apply_theme_mode(self, mode):
        """Switch light/dark live: stylesheet, inline-styled widgets and custom painters."""
        if mode is not None: set_theme_mode(mode)
        self.apply_theme_stylesheet()
        for v in self.findChildren(QTableView):
            try: v.setStyleSheet(self._table_css())
            except Exception: pass
        if hasattr(self,'chart_series_btn'): self.chart_series_btn.setStyleSheet(self._toolbutton_css())
        if hasattr(self,'viewer_chart'): self.viewer_chart.restyle()
        self._pending_signature=None
        try: self.update_pending_tiles()
        except Exception: pass
        try: self.rebuild_streamer_manager_page()
        except Exception: pass
        for wdg in (getattr(self,'nav',None),):
            if wdg is not None: wdg.viewport().update()
        if self.stream_tabs: self.stream_tabs.tabBar().update()
        for key,ov in getattr(self,'history_dividers',{}).items():
            try: ov.setStyleSheet(f"QLabel#history_divider{{background:{THEME['divider_bg']};color:#2b9be0;border:1px solid #2b8ab8;border-radius:3px;padding:0 8px;font-size:9pt;font-weight:600;}}")
            except Exception: pass

    def _apply_portable_settings_to_qsettings(self, data):
        if not isinstance(data,dict): return
        settings=data.get('settings',{}) or {}
        for key in ('theme_mode','ui_zoom','chart_series','ui_scale','font_scale','font_family','font_bold','font_italic','font_underline','monitor_all','normal_retry_seconds','priority_retry_seconds','gift_alert_enabled','gift_alert_threshold','gift_alert_seconds','gift_alert_color','gift_alert_mode','theme_main','theme_panel','theme_card','tab_order','priority_streamers'):
            val=data.get(key,settings.get(key,None))
            if val is not None: self.ui_settings.setValue(key,val)
        if isinstance(data.get('columns'),dict): self.ui_settings.setValue('table_columns_v0424',json.dumps(data['columns'],ensure_ascii=False))
        if isinstance(data.get('splitters'),dict): self.ui_settings.setValue('dashboard_splitters_v0425',json.dumps(data['splitters'],ensure_ascii=False))

    def load_streamer_library(self):
        path=STREAMER_FILE
        data=[]
        try:
            if path.exists():
                payload=json.loads(path.read_text(encoding='utf-8-sig'))
                # V0.4.46 CONFIG is an envelope: { ... , "streamers": [...] }.
                # Also accept the older plain-list format for backward compatibility.
                if isinstance(payload, dict):
                    data=payload.get('streamers', [])
                elif isinstance(payload, list):
                    data=payload
                else:
                    data=[]
        except Exception:
            data=[]
        # No CONFIG means a completely clean installation: do not import or invent defaults.
        clean=[]; seen=set()
        for x in data:
            u=str(x.get('username','')).lstrip('@').strip()
            if not u or u.casefold() in seen: continue
            seen.add(u.casefold()); clean.append({'username':u,'name':str(x.get('name') or u),'enabled':True,'priority':bool(x.get('priority',False)),'novideo':bool(x.get('novideo',False))})
        self.streamer_names={x['username']:x['name'] for x in clean}
        self.stream_list.clear(); self.priority_streamers=set()
        for x in clean:
            it=QListWidgetItem(); u=x['username']; it.setData(Qt.UserRole,u); it.setCheckState(Qt.Checked if x.get('enabled') else Qt.Unchecked); self.stream_list.addItem(it); self.update_stream_item(it)
            if x.get('priority'): self.priority_streamers.add(u)
            if x.get('novideo'): self.__dict__.setdefault('novideo_streamers',set()).add(u)
        self.ui_settings.setValue('priority_streamers',sorted(self.priority_streamers))
        self.update_selected_count(); self.rebuild_diag_checks(); self.update_stream_tabs(); self.rebuild_streamer_manager_page()

    def update_selected_count(self):
        total=self.stream_list.count() if self.stream_list else 0
        n=len(self.selected_streamers()) if self.stream_list else 0
        on=len(getattr(self,'engines',{}) or {})     # V0.6.05: ● 開播中 / 監控中 直播間 (big green number)
        es=getattr(self,'engine_status',{}) or {}; gr=getattr(self,'stream_grace',{}) or {}
        live=sum(1 for u in (getattr(self,'engines',{}) or {}) if es.get(u)=='LIVE' or u in gr)
        self._count_pair=(live,on,total)
        st=getattr(self,'_status_text','')
        try: self.selected_count_label.set_counts(live,on,getattr(self,'_status_color',None) or ('#45d483' if on else '#7f8a99'),
                                                  f'{st}\n目前開播 {live} 位 · 監控中 {on} 位 · 主播名單 {total} 位'.strip())
        except AttributeError: self.selected_count_label.setText(f'● {live} / {on} 直播間')

    def update_stream_tabs(self):
        """Synchronize LIVE tabs with actually connected engines; show a clean connecting placeholder until a room is LIVE."""
        if not self.stream_tabs: return
        grace=getattr(self,'stream_grace',{})
        live_users={u for u in self.engines.keys() if self.engine_status.get(u)=='LIVE' or u in grace}
        # Remove stale LIVE tabs and the startup placeholder as soon as a real room is LIVE.
        self._tab_auto=True                                                     # V1.2.23 程式自己拿掉分頁（下播）→ 換到的那一場先不一定要馬上讀
        try:
            for i in range(self.stream_tabs.count()-1,-1,-1):
                kind=self._tab_kind(i)
                w=self.stream_tabs.widget(i)
                u=str(w.property('username') or '') if w else ''
                if kind=='placeholder':
                    if live_users: self.stream_tabs.removeTab(i)
                elif kind=='live' and u not in live_users:
                    self.stream_tabs.removeTab(i)
        finally: self._tab_auto=False
        # Before the first room connects, never show a stale streamer name.
        if not live_users and not self._history_tab_indices():
            if not any(self._tab_kind(i)=='placeholder' for i in range(self.stream_tabs.count())):
                page=QWidget(); page.setProperty('tab_kind','placeholder')
                label=QLabel('連線中...'); label.setAlignment(Qt.AlignCenter); label.setStyleSheet('color:#f0ad4e;font-weight:800;font-size:13px;')
                lay=QVBoxLayout(page); lay.addStretch(); lay.addWidget(label); lay.addStretch()
                self.stream_tabs.addTab(page,'連線中...')
            self.current_username=''
            self.engine=None
            self._set_hero_identity('')
        current=set(self._live_tab_users())
        current=set(self._live_tab_users())
        history_indices=self._history_tab_indices(); insert_before=history_indices[0] if history_indices else self.stream_tabs.count()
        for u in sorted(live_users-current):
            page=QWidget(); page.setProperty('username',u); page.setProperty('tab_kind','live')
            self.stream_tabs.insertTab(insert_before,page,self.streamer_names.get(u,u)); insert_before += 1
        current_live=self._live_tab_users()
        known_order=[u for u in self.tab_order if u in live_users]
        # Preserve the user's current tab order after a manual drag. Only append newly live users.
        if not self.tab_order:
            desired=current_live[:]
        else:
            desired=known_order + [u for u in current_live if u not in known_order]
        # When tabs were created for the first time, align them to persisted order.
        bar=self.stream_tabs.tabBar(); self.stream_tabs.blockSignals(True)
        try:
            if desired:
                for target,u in enumerate(desired):
                    cur=self._live_tab_users()
                    if u not in cur: continue
                    live_indices=[i for i in range(self.stream_tabs.count()) if self._tab_kind(i)=='live']
                    pos=cur.index(u)
                    if pos!=target and target<len(live_indices): bar.moveTab(live_indices[pos],live_indices[target])
        finally:
            self.stream_tabs.blockSignals(False)
        self.tab_order=desired; self.ui_settings.setValue('tab_order',desired)
        # QTabWidget reindexes all following tabs after insert/remove. Clear the
        # custom painter cache before rebuilding it against the new indices.
        if isinstance(self.stream_tabs.tabBar(),CompactTabBar): self.stream_tabs.tabBar().reset_infos()
        self.update_stream_tab_labels(); self.update_pending_tiles()
        if self.view_context=='live':
            cur=self._live_tab_users()
            if cur and self.current_username not in cur:
                self.stream_tabs.blockSignals(True)
                try: self.stream_tabs.setCurrentIndex(next(i for i in range(self.stream_tabs.count()) if self._tab_kind(i)=='live'))
                finally: self.stream_tabs.blockSignals(False)
                self.switch_streamer(cur[0])

    def update_pending_tiles(self):
        if not hasattr(self,'pending_grid'): return
        # V0.4.46: display the complete configured roster immediately.
        # Actual engines are still initialized one-by-one by the 2.2 s coordinator.
        roster=[]
        for i in range(self.stream_list.count() if hasattr(self,'stream_list') else 0):
            u=self.stream_list.item(i).data(Qt.UserRole)
            if u: roster.append(str(u))
        pending=[u for u in roster if self.engine_status.get(u,'WAITING')!='LIVE']
        sig=tuple((u,u in self.priority_streamers,self.streamer_names.get(u,u)) for u in pending)   # TK_V0.8.34.037 按鈕上沒有顯示等待／連線中：狀態在這兩種之間跳來跳去不用整排重做（以前上百顆按鈕每 0.2 秒可能重建一次）
        if sig==self._pending_signature: return
        self._pending_signature=sig
        # V1.2.62 有人開播／下播就整排 100 多個按鈕全部砍掉重建、每個各自設一份樣式表（Qt 要一個一個解析）→ 改成重用按鈕：
        # 只新建新的、拿掉不在的；樣式放在外面那層（一份），按鈕只換屬性 pt（重點＝1）
        B=self.__dict__.setdefault('_pend_btns',{})
        css=('QPushButton#pendTile{background:%(tile_bg)s;border:1px solid %(tile_border)s;color:%(tile_text)s;padding:2px 5px;text-align:left;} '
             'QPushButton#pendTile[pt="1"]{background:%(prio_bg)s;border:1px solid #ff4d6d;} QPushButton#pendTile:hover{background:%(tile_hover)s;} '
             'QPushButton#pendTile:checked{background:%(prio_bg)s;border:1px solid #ff4d6d;color:%(text_strong)s;font-weight:800;}') % THEME
        pw=self.pending_widget
        if getattr(pw,'_tlm_css',None)!=css: pw.setStyleSheet(css); pw._tlm_css=css
        keep=set(pending)
        for u in [u for u in B if u not in keep]:
            b=B.pop(u)
            try: self.pending_grid.removeWidget(b); b.deleteLater()
            except Exception: pass
        mine={id(b) for b in B.values()}
        while self.pending_grid.count():                                        # 只從版面拿下來（按鈕留著），下面照新的順序放回去
            it_=self.pending_grid.takeAt(0); w_=it_.widget() if it_ is not None else None
            if w_ is not None and id(w_) not in mine: w_.deleteLater()           # 舊版建的按鈕（輕量更新前）：刪掉
        self.pending_count_label.setText(str(len(pending)))
        cols=1; fnt=self._make_ui_font(9)
        for i,u in enumerate(pending):
            priority=u in self.priority_streamers; b=B.get(u)
            if b is None:
                b=QPushButton(); b.setObjectName('pendTile'); b.setCheckable(True); b.setMinimumHeight(25); b.setMaximumHeight(27)
                b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed); b.setToolTip('點擊切換重點搜尋')
                b.clicked.connect(lambda checked,u=u:self.toggle_priority_streamer(u)); B[u]=b
            if b.font()!=fnt: b.setFont(fnt)
            t=('★ ' if priority else '○ ') + self.streamer_names.get(u,u)
            if b.text()!=t: b.setText(t)
            if b.isChecked()!=priority: b.setChecked(priority)
            pv='1' if priority else '0'
            if b.property('pt')!=pv:
                b.setProperty('pt',pv)
                try: b.style().unpolish(b); b.style().polish(b)
                except Exception: pass
            self.pending_grid.addWidget(b,i//cols,i%cols)
        self.pending_grid.setRowStretch((len(pending)+cols-1)//cols,1)

    def update_stream_tab_labels(self):
        # V0.4.46: tab painting is index-based, while QTabWidget indices shift
        # whenever a new LIVE tab is inserted before a history tab. Rebuild the
        # visual info from the actual widgets every refresh so a history tab can
        # never inherit a stale '主播' / LIVE tab appearance.
        if not self.stream_tabs: return
        bar=self.stream_tabs.tabBar(); now=time.time()
        roster_no={u:i+1 for i,u in enumerate(self._roster_ids())} if hasattr(self,'stream_list') else {}
        if isinstance(bar,CompactTabBar):
            bar.reset_infos()
        for i in range(self.stream_tabs.count()):
            w=self.stream_tabs.widget(i); kind=self._tab_kind(i)
            if kind=='history':
                name=str(w.property('display_name') or w.property('username') or '歷史場次') if w else '歷史場次'
                duration=str(w.property('duration') or '--:--:--') if w else '--:--:--'
                ended=str(w.property('ended_label') or '') if w else ''
                if isinstance(bar,CompactTabBar): bar.set_history_info(i,name,duration,ended)
                else: self.stream_tabs.setTabText(i,f'{name}\n已結束 · {duration}')
                continue
            if kind=='placeholder':
                if isinstance(bar,CompactTabBar):
                    bar.info[i]={'kind':'placeholder','name':'連線中...'}
                else: self.stream_tabs.setTabText(i,'連線中...')
                continue
            u=str(w.property('username') or '') if w else ''
            live=self.engine_status.get(u)=='LIVE'
            start=self.stream_live_start.get(u)
            elapsed=fmt_elapsed(now-start) if live and start else '--:--:--'
            viewers=int(self.stream_viewers.get(u,0) or 0)
            name=self.streamer_names.get(u,u or '主播')
            if isinstance(bar,CompactTabBar):
                extra={'uid':u,'priority':u in self.priority_streamers,'diamonds':self._engine_stat(u,'gift_diamonds'),
                       'likes':self._engine_stat(u,'like_room_total') or self._engine_stat(u,'likes'),'number':roster_no.get(u,0),
                       'nows':bool(live and getattr(self.engines.get(u),'_tlm_nows',False))}                # V1.2.78 只錄影片：分頁上顯示 📼（不是 💎0 ♥0）
                extra.update(self._avatar_info(u))
                bar.set_tab_info(i,name,live,viewers,elapsed,alert=(u in self.tab_gift_alert),**extra)
            else:
                self.stream_tabs.setTabText(i,f'{name}\n{viewers:,} 人 · {elapsed}')

    def update_stream_item(self, it):
        u=it.data(Qt.UserRole); status=self.engine_status.get(u,'OFFLINE'); mark={'LIVE':'● LIVE','WAITING':'○ 等待','CONNECTING':'◐ 連線','ENDED':'■ 結束'}.get(status,'○ OFFLINE'); text=f'@{u}  {self.streamer_names.get(u,u)}\n    {mark}'
        if it.text()!=text: it.setText(text)

    def _apply_roster_order(self, ids, rebuild):
        items={}
        while self.stream_list.count():
            it=self.stream_list.takeItem(0); items[str(it.data(Qt.UserRole) or '')]=it
        for u in ids:
            if u in items: self.stream_list.addItem(items.pop(u))
        for it in items.values(): self.stream_list.addItem(it)
        self.save_streamer_library(); self._pending_signature=None; self.update_pending_tiles()
        if rebuild:
            self._reordering=True
            try: self.rebuild_streamer_manager_page()
            finally: self._reordering=False

    def _upd_stale_tick(self):
        """V1.2.57 開程式 5 分鐘後、之後每 6 小時（背景）：UPDATE\\*.zip 裡版本 ≤ 現在的 → 移到 UPDATE\\stale（不刪）。
        啟動器重開時會把 UPDATE 裡的包照版本順序全部套用、不看是不是比現在舊；熱更新失敗那條路會把包放進 UPDATE，
        之後如果又熱更新到更新的版本，下次重開就會被那個舊包「更新」回去."""
        S = self.__dict__.setdefault('_upst', {'t': time.time() - 6 * 3600 + 300, 'run': False})
        if S['run'] or time.time() - S['t'] < 6 * 3600 or getattr(self, '_handoff', False): return
        S['t'] = time.time(); S['run'] = True
        def run_():
            import zipfile
            try:
                d = Path(PACKAGE_ROOT) / 'UPDATE'; cur = self._version_tuple(APP_VERSION); moved = []
                if not d.is_dir(): return
                for z in sorted(d.glob('*.zip')):
                    if z.name.lower().startswith('tk_shell_'): continue
                    try:
                        with zipfile.ZipFile(z) as zf:
                            m = json.loads(zf.read('manifest.json').decode('utf-8-sig')) if 'manifest.json' in zf.namelist() else {}
                        if not m and not re.search(r'\d', z.stem): continue          # 看不出版本的不動
                        v = str(m.get('version') or '') or z.stem
                        if str(m.get('app') or 'TikLive') != 'TikLive' or self._version_tuple(v) > cur: continue
                        sd = d / 'stale'; sd.mkdir(exist_ok=True); dst = sd / z.name; k = 1
                        while dst.exists(): dst = sd / f'{z.stem}_{k}{z.suffix}'; k += 1
                        os.replace(str(z), str(dst)); moved.append(f'{z.name}（V{v}）')
                    except Exception: continue
                if moved: self._wd_log(f"📦 UPDATE 資料夾裡有比現在（V{APP_VERSION}）舊或一樣的更新包，移到 UPDATE\\stale（重開程式才不會退回舊版）：{'、'.join(moved[:8])}")
            finally: S['run'] = False
        threading.Thread(target=run_, name='TikLiveUpdStale', daemon=True).start()

    def _reel_state(self):
        app = QApplication.instance(); st = getattr(app, '_tlm_reel', None) if app is not None else self.__dict__.get('_reel_st')
        if st is None:
            st = {'lock': threading.Lock(), 'running': False, 'day': '', 'done': 0, 'total': 0, 'msg': '', 'gen': None, 'tried': {}}
            try: app._tlm_reel = st
            except Exception: self._reel_st = st
        return st

    def _reel_path(self, day):
        if day == 'fav':                                                        # V0.7.42.034 ⭐ 收藏做成的影片：最新那支（fav_日期_時間.mp4，不會自動清）
            try: L = sorted(self._reel_dir().glob('fav_*.mp4'), key=lambda q: q.name, reverse=True)
            except Exception: L = []
            return L[0] if L else self._reel_dir() / 'fav_none.mp4'
        return self._reel_dir() / f'精選_{day}.mp4'

    def _reel_info(self, day):
        st = self._reel_state(); p = self._reel_path(day); meta = {}
        try: meta = json.loads(p.with_suffix('.json').read_text(encoding='utf-8'))
        except Exception: pass
        return {'ok': True, 'day': day, 'has': p.exists(), 'size': p.stat().st_size if p.exists() else 0, 'dur': meta.get('dur', 0), 'chap': meta.get('chap') or [],
                'building': bool(st.get('running') and st.get('day') == day), 'busy': bool(st.get('running')), 'bday': st.get('day', ''), 'done': st.get('done', 0), 'total': st.get('total', 0),
                'msg': st.get('msg', '') if st.get('day') == day else '', 'on': bool(self.cfg('reel.on')), 'max_min': 60 if day == 'fav' else int(self.cfg('reel.max_min') or 30),
                'made': meta.get('t', 0), 'file': p.name if p.exists() else ''}

    def _reel_build(self, day, gen):
        """背景：挑分數高的片段（總長不超過設定），照時間排；每段 FFmpeg 剪下來、統一 720×1280、標主播與時間（閒置優先權；有 NVIDIA 用顯示卡）→ 接成一支."""
        st = self._reel_state(); ff = self._experiment_ffmpeg(); out = self._reel_path(day) if day != 'fav' else self._reel_dir() / f"fav_{datetime.now().strftime('%Y%m%d_%H%M')}.mp4"; tmp = self._reel_dir() / f'.tmp_{day}'
        try:
            if not ff: st['msg'] = '找不到 FFmpeg'; return
            self._reel_dir().mkdir(parents=True, exist_ok=True)
            if shutil.disk_usage(str(self._reel_dir())).free < 4 * 1024 ** 3: st['msg'] = 'C 槽剩不到 4 GB，先不做'; return
            D = self._hl_day(day); segs = [x for x in D.get('segs') or [] if x.get('mp4')]
            lim = (60 if day == 'fav' else max(5, int(self.cfg('reel.max_min') or 30))) * 60; pick = []; tot = 0   # V0.7.42.034 收藏的最多 60 分鐘、照收藏時間新→舊
            for x in (segs if day == 'fav' else sorted(segs, key=lambda x: -x['s'])):
                ln = x['b'] - x['a']
                if tot + ln > lim: continue
                pick.append(x); tot += ln
            if day != 'fav': pick.sort(key=lambda x: x['at'])
            if not pick: st['msg'] = '沒有可以做成影片的收藏（MP4 都刪了的不能做）' if day == 'fav' else '這天沒有可以做成影片的片段（還沒分析、或 MP4 都刪了）'; return
            shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True, exist_ok=True)
            enc = self._video_encoder(ff); ea = self._video_encoder_args(enc); font = self._reel_font(); vi = self._vb_index(); lab = D.get('lab') or {}
            st.update(total=len(pick), done=0, msg=f'剪第 1／{len(pick)} 段（{ {"h264_nvenc": "NVIDIA 顯示卡", "h264_qsv": "Intel 內顯", "h264_amf": "AMD"}.get(enc, "CPU")}）')
            for _try in range(2):                                               # V0.7.42.016 中途改用 CPU 的話，整支用 CPU 重做（每段同一種編碼才能直接接起來）
                res = self._reel_cut(day, pick, tmp, enc, ea, font, vi, lab, st, gen, ff)
                if res == 'stop': return
                if res == 'switch' and enc != 'libx264':
                    enc = 'libx264'; ea = self._video_encoder_args(enc); shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True, exist_ok=True)
                    st['msg'] = '改用 CPU 從頭做（每段同一種編碼）'; continue
                break
            if not isinstance(res, tuple): st['msg'] = '剪不出來'; return
            parts, chap, pos = res
            if not parts: st['msg'] = '每一段都剪不出來（MP4 可能壞了）'; return
            lst = tmp / 'list.txt'; lst.write_text(''.join(f"file '{str(q).replace(chr(39), chr(39) + chr(92) + chr(39) + chr(39))}'\n" for q in parts), encoding='utf-8')
            o2 = tmp / 'all.mp4'; st['msg'] = '接成一支…'
            rc, err = self._shot_run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', '-movflags', '+faststart', str(o2)], 900)
            if rc != 0 or not o2.exists(): st['msg'] = '接成一支失敗：' + str(err)[-200:]; return
            os.replace(o2, out); out.with_suffix('.json').write_text(json.dumps({'day': day, 'dur': round(pos, 1), 'chap': chap, 't': time.time(), 'enc': enc}, ensure_ascii=False), encoding='utf-8')
            st['msg'] = f'✔ 做好了：{len(parts)} 段、{int(pos // 60)} 分 {int(pos % 60)} 秒'; self._wd_log(f'{"⭐ 收藏影片" if day == "fav" else "每日精選影片"} {day}：{len(parts)} 段、{pos / 60:.1f} 分鐘（{enc}）')
            if day == 'fav':                                                    # V0.7.42.035 收藏影片只留最新 5 支（每支最長 60 分鐘，不然會塞滿 C 槽）
                for q in sorted(self._reel_dir().glob('fav_*.mp4'), key=lambda q: q.name, reverse=True)[5:]:
                    if q == out: continue
                    try: q.unlink(); q.with_suffix('.json').unlink()
                    except Exception: pass
            keep = max(1, int(self.cfg('reel.keep') or 7))                      # 只留最近幾天（這是自動做的，不是你剪的成品）
            olds = [q for q in sorted(self._reel_dir().glob('精選_*.mp4'), key=lambda q: q.name, reverse=True)[keep:] if q != out]   # 剛做好的那支不刪（就算是比較舊的日期）
            for q in olds:
                try: q.unlink(); q.with_suffix('.json').unlink()
                except Exception: pass
        except Exception as ex:
            st['msg'] = f'出錯：{type(ex).__name__}: {ex}'
            try: self._ui_error('每日精選影片')
            except Exception: pass
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
            if gen is None or st.get('gen') is gen: st['running'] = False

    def _reel_cut(self, day, pick, tmp, enc, ea, font, vi, lab, st, gen, ff):
        """V0.7.42.016 一段一段剪（同一種編碼）：回 (parts, chap, pos)；'switch'＝要整支改用 CPU；'stop'＝被叫停."""
        parts = []; chap = []; pos = 0.0; acache = {}
        for k, x in enumerate(pick):
          if gen is not None and st.get('gen') is not gen: st['msg'] = '已停止'; return 'stop'
          files = {p.name: p for p in (vi.get(int(x['sid'])) or [])}; src = None
          best = 0.0                                                          # V0.7.42.030 選跟這段重疊最多的那個檔（往前微調／合併跨檔時不會只剪到前一個檔的尾巴或整段不見）
          for a, b, nm, off in self._hist_ranges(int(x['sid'])):
              if nm not in files: continue
              s0 = max(a, float(x['a'])); e0 = min(b, float(x['b'])); ov = e0 - s0
              if ov > best + 0.5: best = ov; src = (files[nm], s0 - a + off, ov)
          if not src or src[2] < 3: st['done'] = k + 1; continue
          if not self._busy_wait(st, 'msg', stop=lambda: gen is not None and st.get('gen') is not gen, max_s=3600): st['msg'] = '已停止'; return 'stop'   # V0.7.42.041 電腦忙就等
          p, ft, dur = src
          if p not in acache: acache[p] = self._reel_has_audio(ff, p)
          if enc != 'libx264':                                            # V0.7.42.014 錄影正在轉 MP4 時不跟它搶顯示卡的編碼器（GeForce 同時能開的有限）：等，等太久就改用 CPU
              tw = time.time()
              while (any(_mq_act_t(_merge_queue())) or self._flv_busy_now()) and time.time() - tw < 1200:
                  st['msg'] = f'等錄影轉檔先做完（{int((time.time() - tw) // 60)} 分）…'; time.sleep(10)
                  if gen is not None and st.get('gen') is not gen: st['msg'] = '已停止'; return 'stop'
              if time.time() - tw >= 1200: st['msg'] = '錄影一直在轉：改用 CPU（閒置優先權）'; return 'switch'
          t_ = datetime.fromtimestamp(x['at']).strftime('%m/%d %H\\:%M' if day == 'fav' else '%H\\:%M')   # V0.7.42.034 收藏的跨天，標日期
          txt = re.sub(r"[\\\\':%]", '', re.sub('[\U00010000-\U0010FFFF\u2600-\u27BF\uFE0F]', '', f"{x['name']}")).strip() + '  ' + t_ + '  ' + '·'.join(str((lab.get(t) or ['', t])[1]) for t in x['tags'])
          vf = 'scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2:black,fps=30,format=yuv420p'
          if font: vf += f",drawtext=fontfile='{font.replace(':', chr(92) + ':')}':text='{txt}':x=24:y=36:fontsize=34:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=12:enable='lt(t,6)'"
          o = tmp / f'c{k:03d}.mp4'
          cmd = [ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-ss', f'{max(0.0, ft):.2f}', '-i', str(p)]
          if not acache[p]: cmd += ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo']
          cmd += ['-t', f'{dur:.2f}', '-map', '0:v:0', '-map', '0:a:0' if acache[p] else '1:a:0', '-vf', vf] + ea + ['-r', '30', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '2', '-shortest', str(o)]
          rc, err = self._shot_run(cmd, 600)
          if rc != 0 and enc != 'libx264': return 'switch'                 # 顯示卡失敗：整支改用 CPU 重做
          if rc == 0 and o.exists() and o.stat().st_size > 1000:
              parts.append(o); chap.append({'t': round(pos, 1), 'dur': round(dur, 1), 'sid': x['sid'], 'name': x['name'], 'at': x['at'], 'a': x['a'], 'tags': x['tags']}); pos += dur
          st['done'] = k + 1; st['msg'] = f'剪第 {min(k + 2, len(pick))}／{len(pick)} 段'
        return parts, chap, pos

    def _reel_start(self, day):
        st = self._reel_state()
        with st['lock']:
            if st.get('running'): return {'ok': False, 'message': f"正在做 {'⭐ 收藏' if st.get('day') == 'fav' else st.get('day')} 的，請稍等"}
            gen = object(); st.update(running=True, day=day, done=0, total=0, msg='準備中…', gen=gen)
        threading.Thread(target=self._reel_build, args=(day, gen), name='TikLiveReel', daemon=True).start()
        return {'ok': True, 'message': '開始把 ⭐ 收藏做成一支影片（最多 60 分鐘）' if day == 'fav' else f'開始做 {day} 的精選影片'}

    def _reel_tick(self):
        """每天早上（睡覺時段之後）自動做「昨天」的；那天的場次都分析好了才做（最晚到中午也做）."""
        if self.cfg('hl.pause'): return                                          # V0.8.16 每日精選影片屬於精選
        if not self.cfg('reel.on'): return
        now = datetime.now()
        if now.hour < 6: return
        day = (now - timedelta(days=1)).strftime('%Y-%m-%d'); st = self._reel_state()
        if self._reel_path(day).exists() or st.get('running') or time.time() - float(st['tried'].get(day, 0)) < 3 * 3600: return
        chk = st.setdefault('chk', {})
        if time.time() - float(chk.get(day, 0)) < 900: return                   # V0.7.42.016 「那天分析完了沒」15 分鐘才看一次
        chk[day] = time.time()
        try: pend = int(self._hl_day(day).get('pend') or 0)
        except Exception: pend = 0
        if pend and now.hour < 12: return
        st['tried'][day] = time.time(); self._reel_start(day)

    def _shot_lock(self):
        """One picture job at a time (shared across hot updates)."""
        app = QApplication.instance()
        with _CLIP_GUARD:
            lk = getattr(app, '_tlm_shot_lock', None) if app is not None else self.__dict__.get('_shot_lk')
            if lk is None:
                lk = threading.Lock()
                try:
                    if app is not None: app._tlm_shot_lock = lk
                    else: self.__dict__['_shot_lk'] = lk
                except Exception: self.__dict__['_shot_lk'] = lk
        return lk

    def _shot_regen_state(self):
        app = QApplication.instance(); st = getattr(app, '_tlm_shot_regen', None) if app is not None else self.__dict__.get('_shot_regen')
        if st is None:
            st = {}
            try:
                if app is not None: setattr(app, '_tlm_shot_regen', st)
                else: self.__dict__['_shot_regen'] = st
            except Exception: self.__dict__['_shot_regen'] = st
        return st

    def _shot_full_mp4(self, sid, fresh):
        """V0.7.20 重新截圖的前提：這場「完整的原檔 MP4」都還在（錄影的每一段都有 MP4；剪輯片段、初剪不算）. (ok, 原因)；快取 60 秒."""
        sid = int(sid); c = self.__dict__.setdefault('_fullmp4_c', {}); hit = c.get(sid)
        if hit and not fresh and time.time() - hit[0] < 60: return hit[1]
        tot = 0; have = 0
        try:
            for root in self._video_roots():
                if not root.exists(): continue
                for d in [x for s_ in self._sid_aliases(sid) for x in list(root.glob(f'*/session_{s_}_*')) + list(root.glob(f'session_{s_}_*'))]:   # V1.1.25
                    if not d.is_dir(): continue
                    meta = session_meta_path(d)
                    try: payload = json.loads(meta.read_text(encoding='utf-8')) if meta.exists() else {}
                    except Exception: payload = {}
                    mf = str(payload.get('merged_file') or '')
                    mok = bool(mf) and mf.lower().endswith('.mp4') and (d / mf).is_file() and (d / mf).stat().st_size > 0
                    for x in _plist(payload.get('parts')):
                        if not x.get('start_epoch'): continue
                        tot += 1; f = str(x.get('file') or '')
                        if mok or (f.lower().endswith('.mp4') and (d / f).is_file() and (d / f).stat().st_size > 0): have += 1
            lroot = self._lib_root()
            for _jf, payload in (self._lib_index() or {}).get(sid, {}).get('video', []) or []:
                mf = str((payload or {}).get('merged_file') or '')
                mok = bool(mf) and lroot is not None and mf.lower().endswith('.mp4') and (Path(lroot) / mf).is_file()
                for x in _plist((payload or {}).get('parts')):
                    if not x.get('start_epoch'): continue
                    tot += 1; f = str(x.get('file') or '')
                    if mok or (lroot is not None and f.lower().endswith('.mp4') and (Path(lroot) / f).is_file() and (Path(lroot) / f).stat().st_size > 0): have += 1
        except Exception: tot = max(tot, 1)
        if tot == 0: r = (bool(self._vb_index().get(sid)), '這場已經沒有完整的原檔 MP4')       # 舊資料夾沒有說明檔：有 MP4 就算
        elif have < tot: r = (False, f'原檔 MP4 不完整（{have}/{tot} 段還在）' if have else '這場已經沒有完整的原檔 MP4')
        else: r = (True, '')
        if len(c) > 300: c.clear()
        c[sid] = (time.time(), r); return r

    def _shot_regen(self, sid, rows, cols, mult):
        sid = int(sid); rows = max(1, min(40, int(rows or 4))); cols = max(1, min(30, int(cols or 5))); n = rows * cols   # TK_V0.8.95 欄 12→30、總數 240→600
        mult = max(1, min(3, int(mult or 1)))                                   # TK_V0.9.91 多截幾倍讓你挑（例如截 40 張挑 20 張）
        if n * mult > 600: return {'ok': False, 'message': '最多 600 張（含讓你挑的）'}
        st = self._shot_regen_state(); cur = st.get(sid) or {}
        if cur.get('running'): return {'ok': False, 'message': '這場正在重新截圖，等它做完'}
        if sid in self._busy_session_ids(): return {'ok': False, 'message': '這場還在直播／錄影中'}
        okf, why = self._shot_full_mp4(sid, fresh=True)                          # V0.7.20 一定要有完整的原檔 MP4（只剩剪輯片段也不行）
        if not okf: return {'ok': False, 'message': f'{why}，不能重新截圖（現在的照片只能換版面）'}
        st[sid] = {'running': True, 'done': 0, 'total': n * mult, 'msg': '準備中…', 'rows': rows, 'cols': cols, 't': time.time(), 'mult': mult}
        threading.Thread(target=self._shot_regen_run, args=(sid, rows, cols, st[sid], mult), name='TikLiveShotRegen', daemon=True).start()
        if mult > 1: return {'ok': True, 'message': f'開始截 {n * mult} 張，截好讓你挑 {n} 張（挑好之前現在的照片都不動）'}
        return {'ok': True, 'message': f'開始重新截 {n} 張（{rows} 列 × {cols} 欄）'}

    def _shot_pick_apply(self, sid, names, cols):
        """TK_V0.9.91 你挑好的那幾張換成這場的截圖（其他的丟掉）；照片數／欄 → 版面."""
        sid = int(sid); pdir = self._shot_pick_dir(sid); st = self._shot_regen_state(); S_ = st.get(sid) or {}
        if S_.get('running'): return {'ok': False, 'message': '還在截圖，等它做完'}
        keep = [pdir / n for n in names if self._SNAP_RE.match(str(n)) and (pdir / n).is_file()]
        if not keep: return {'ok': False, 'message': '沒有選任何一張（或這批已經過期了，請重新截）'}
        r = self._web_db('SELECT username FROM sessions WHERE id=?', (sid,)); u = str(r[0][0] or '') if r else ''
        with self._shot_lock():
            old = 0
            for dd in self._snap_dirs(sid):                                     # 跟重新截圖一樣：清掉原本的截圖（_p 開頭的；只錄聲音的直播快照不動）
                if dd == pdir: continue
                try:
                    for f in os.scandir(dd):
                        m = self._SNAP_RE.match(f.name)
                        if m and m.group(3):
                            try: os.unlink(f.path); old += 1
                            except Exception: pass
                except Exception: pass
            d = self._shot10_dir(sid, u); made = 0
            for f in keep:
                try: os.replace(str(f), str(d / f.name)); made += 1
                except Exception: pass
            shutil.rmtree(pdir, ignore_errors=True)
            self.__dict__.get('_snap_dc', {}).pop(sid, None)
        c0 = max(1, min(30, int(cols or S_.get('cols') or 5)))
        rr, c = self._shot_fit_layout(made, c0)
        self._shot_lay_save(sid, rr, c)
        st[sid] = {'running': False, 'ok': True, 'msg': f'留下 {made} 張（{rr} 列 × {c} 欄）', 't': time.time(), 'rows': rr, 'cols': c}
        try: self._wd_log(f'挑截圖：#{sid:05d} 留下 {made} 張（原本 {old} 張已清掉）')
        except Exception: pass
        return {'ok': True, 'message': f'✔ 留下 {made} 張，可以排版、做動圖了', 'rows': rr, 'cols': c}

    def _shot_pick_cancel(self, sid):
        sid = int(sid); shutil.rmtree(self._shot_pick_dir(sid), ignore_errors=True)
        st = self._shot_regen_state(); x = st.get(sid) or {}
        if not x.get('running'): st[sid] = {'running': False, 'ok': True, 'msg': '不挑了，照片沒動', 't': time.time()}
        return {'ok': True, 'message': '不挑了，現在的照片沒動'}

    def _shot_regen_run(self, sid, rows, cols, S_, mult):
        """TK_V0.9.23 重新截圖本體（同一條執行緒做完才回來）：_shot_regen 開執行緒跑它；刪 MP4 前截 60 張直接呼叫它.
        TK_V0.9.91 mult>1：截 n×mult 張放到「_pick_場次」等你挑，現在的照片一張都不動."""
        need = rows * cols; n = need * max(1, int(mult or 1))
        try:
            ff = self._experiment_ffmpeg()
            if not ff: raise RuntimeError('找不到 ffmpeg')
            with self._shot_lock():
                segs = self._shot10_segs(sid, ff)
                if not segs: raise RuntimeError('這場已經沒有影片（MP4 刪了或壞檔），沒辦法重新截圖')
                r = self._web_db('SELECT username FROM sessions WHERE id=?', (sid,)); u = str(r[0][0] or '') if r else ''
                plan = self._shot10_plan(segs, [(i + 1) * 100.0 / n for i in range(n)])
                # V0.7.20 安全：新的先截到暫存資料夾，截夠了才清掉原本的、換上新的；截不夠（MP4 讀不到、壞檔）原本的照片一張都不動
                d = self._shot10_dir(sid, u); tmpd = d.parent / (f'_pick_{sid}' if n > need else f'_regen_tmp_{sid}'); shutil.rmtree(tmpd, ignore_errors=True); tmpd.mkdir(parents=True, exist_ok=True)
                flv = {}; made = 0; old = 0; S_['msg'] = f'開始截 {n} 張（截好之前原本的照片都留著）'
                for k, (pc, s, t) in enumerate(plan):
                    out = tmpd / self._shot10_name(s['wall0'] + (t - s['off']), max(1, round(pc)))
                    if s['path'].lower().endswith('.flv'): flv.setdefault(s['path'], (s, []))[1].append((max(1, round(pc)), t))
                    elif self._shot10_grab_near(ff, s, t, out): made += 1
                    S_['done'] = k + 1; S_['msg'] = f'截圖中 {k + 1}/{n}'
                for f, (s, want) in flv.items(): made += self._shot10_pass(ff, f, want, s['wall0'], tmpd)
                newf = [f for f in tmpd.iterdir() if self._SNAP_RE.match(f.name) and f.stat().st_size > 300] if tmpd.exists() else []
                if len(newf) < max(1, (need if n > need else n - 2)):
                    shutil.rmtree(tmpd, ignore_errors=True)
                    raise RuntimeError(f'只截到 {len(newf)}/{n} 張，原本的照片都保留，沒有換掉')
                if n > need:                                                    # TK_V0.9.91 等你挑：先不換
                    S_.update(ok=True, made=len(newf), pick=sorted(f.name for f in newf), need=need, msg=f'截好 {len(newf)} 張，挑 {need} 張留下')
                    return S_
                for dd in self._snap_dirs(sid):                             # 截夠了：清掉原本的（刪 MP4 前截的那一套；挑剩的也一起清）
                    if dd == tmpd: continue
                    try:
                        for f in os.scandir(dd):
                            m = self._SNAP_RE.match(f.name)
                            if m and m.group(3):
                                try: os.unlink(f.path); old += 1
                                except Exception: pass
                    except Exception: pass
                d.mkdir(parents=True, exist_ok=True); made = 0
                for f in newf:
                    try: os.replace(str(f), str(d / f.name)); made += 1
                    except Exception: pass
                shutil.rmtree(tmpd, ignore_errors=True)
                self.__dict__.get('_snap_dc', {}).pop(sid, None)
            try:
                p = self._shot_layout_path(); allv = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
            except Exception: allv = {}
            allv[str(sid)] = [rows, cols]
            try: p = self._shot_layout_path(); p.parent.mkdir(parents=True, exist_ok=True); t_ = p.with_suffix('.tmp'); t_.write_text(json.dumps(allv), encoding='utf-8'); os.replace(t_, p)
            except Exception: pass
            try:                                                            # 批量截 20 張不會再來覆蓋
                tried = self._shp_tried(); tried[str(sid)] = -1; p = self._shp_tried_path(); t_ = p.with_suffix('.tmp'); t_.write_text(json.dumps(tried), encoding='utf-8'); os.replace(t_, p)
            except Exception: pass
            S_.update(ok=True, made=made, msg=f'完成：{made}/{n} 張（{rows} 列 × {cols} 欄）')
            try: self._wd_log(f'重新截圖：#{sid:05d} {rows}×{cols}，截到 {made}/{n} 張（原本 {old} 張已清掉）')
            except Exception: pass
        except Exception as ex: S_.update(ok=False, msg=str(ex))
        finally: S_['running'] = False; S_['t'] = time.time()
        return S_

    def _shot_lay_save(self, sid, rows, cols):
        """TK_V0.9.53 記住這場的截圖是幾列×幾欄（歷史紀錄照這個排、可以換），並讓批量截 20 張不要再來覆蓋."""
        try:
            p = self._shot_layout_path(); allv = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
        except Exception: allv = {}
        allv[str(int(sid))] = [int(rows), int(cols)]
        try: p = self._shot_layout_path(); p.parent.mkdir(parents=True, exist_ok=True); t_ = p.with_suffix('.tmp'); t_.write_text(json.dumps(allv), encoding='utf-8'); os.replace(t_, p)
        except Exception: pass
        try: tried = self._shp_tried(); tried[str(int(sid))] = -1; p = self._shp_tried_path(); t_ = p.with_suffix('.tmp'); t_.write_text(json.dumps(tried), encoding='utf-8'); os.replace(t_, p)
        except Exception: pass

    def _shot10_plan(self, segs, pcts):
        """segs [{'path','off','len','wall0'}] in time order → [(pct, seg, second inside that file)]. V0.7.09 pcts: 自訂張數（重新截圖）."""
        total = sum(s['len'] for s in segs)
        if total <= 0: return []
        out = []
        for pc in (pcts or self.SHOT_PCTS):
            pos = max(0.0, total - 3.0) if pc >= 99.999 else total * pc / 100.0      # 100%：最後一個畫面（留幾秒給最後一個關鍵畫面）
            cum = 0.0
            for s in segs:
                if pos <= cum + s['len'] or s is segs[-1]:
                    out.append((pc, s, s['off'] + max(0.0, min(s['len'] - 3.0, pos - cum)))); break       # 每段最後留 3 秒：FLV 只找得到之後的關鍵畫面
                cum += s['len']
        return out

    def _shot10_grab(self, ff, src, t, out):
        """One picture at second t of an MP4 (fast seek)."""
        tmp = out.with_name(out.name + '.part')
        rc, _e = self._shot_run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-ss', f'{max(0.0, t):.3f}', '-i', str(src), '-map', '0:v:0', '-frames:v', '1',
                                 '-vf', self._SHOT_VF, '-threads', '1', '-q:v', '3', '-f', 'mjpeg', '-y', str(tmp)], 180)
        try:
            if rc == 0 and tmp.exists() and tmp.stat().st_size > 1000: os.replace(str(tmp), str(out)); return True
        except Exception: pass
        try: tmp.unlink()
        except Exception: pass
        return False

    def _shot10_grab_near(self, ff, s, t, out):
        """V1.5.33 那一秒解不出來（影片中間有壞的、斷線接起來的地方）→ 試前後幾秒."""
        a = float(s.get('off') or 0); b = a + float(s.get('len') or 0)
        for dt in (0.0, -4.0, 4.0, -15.0, 15.0):
            x = t + dt
            if dt and not (a <= x <= b - 0.5): continue
            if self._shot10_grab(ff, s['path'], x, out): return True
        return False

    def _shot10_pass(self, ff, src, want, wall0, d):
        """One straight read of a file (FLV can't seek well), only keyframes decoded: the first keyframe at or after each wanted second.
        want [(pct, second)] → number of pictures written into d."""
        if not want: return 0
        want = sorted(want, key=lambda x: x[1])
        P = 'if(isnan(prev_selected_t),-1,prev_selected_t)'
        sel = '+'.join(f'gte(t,{t:.3f})*lt({P},{t:.3f})' for _pc, t in want)
        tmpd = self._snap_ssd_root() / '_shot_tmp' / f'{os.getpid()}_{int(time.time() * 1000)}'
        try:
            tmpd.mkdir(parents=True, exist_ok=True)
            rc, err = self._shot_run([ff, '-hide_banner', '-nostdin', '-skip_frame', 'nokey', '-i', str(src), '-map', '0:v:0',
                                      '-vf', f"select='{sel}',{self._SHOT_VF},showinfo", '-vsync', '0', '-threads', '1', '-q:v', '3', '-f', 'image2', str(tmpd / '%02d.jpg')], 3600)
            times = [float(x) for x in re.findall(r'pts_time:\s*(-?[0-9.]+)', err)]
            n = 0; j = 0
            for i, ft in enumerate(times):
                hits = []
                while j < len(want) and want[j][1] <= ft + 0.05: hits.append(want[j]); j += 1
                f = tmpd / f'{i + 1:02d}.jpg'
                if not hits or not f.exists() or f.stat().st_size < 1000: continue
                out = d / self._shot10_name(wall0 + ft, hits[0][0])
                if not out.exists(): os.replace(str(f), str(out))
                n += 1
            return n
        finally: shutil.rmtree(tmpd, ignore_errors=True)

    def _shot10_segs(self, sid, ff):
        """Where the video of a session is: [{'path','off','len','wall0'}] in time order (merged MP4 → one piece per recorded part)."""
        byf = {}; seen = set()
        for p in self.video_parts_for(sid):
            k = (str(p['path']).lower(), round(float(p.get('offset') or 0), 1))
            if k in seen: continue
            seen.add(k); byf.setdefault(str(p['path']), []).append(p)
        segs = []
        for f, L in byf.items():
            L.sort(key=lambda x: float(x.get('offset') or 0))
            if f.lower().endswith('.flv'):
                try: D = flv_duration(flv_scan(Path(f)))
                except Exception: D = 0.0
            else: D = ffmpeg_info(ff, f)[3]
            if D <= 0: continue
            for i, p in enumerate(L):
                a = float(p.get('offset') or 0); b = min(D, float(L[i + 1].get('offset') or 0) if i + 1 < len(L) else D)
                if b - a > 0.5: segs.append({'path': f, 'off': a, 'len': b - a, 'wall0': float(p['start_epoch'])})
        if not segs:                                                          # 舊資料夾沒有說明檔：用檔案本身（時間＝檔案最後修改時間往前推片長）
            try:
                for f in self._video_files('', [int(sid)])[0][:8]:
                    if f.suffix.lower() not in ('.mp4', '.m4v', '.mov', '.flv'): continue
                    if f.suffix.lower() == '.flv': D = flv_duration(flv_scan(f))
                    else: D = ffmpeg_info(ff, f)[3]
                    if D > 0.5: segs.append({'path': str(f), 'off': 0.0, 'len': D, 'wall0': max(0.0, f.stat().st_mtime - D)})
            except Exception: pass
        segs.sort(key=lambda s: s['wall0'])
        return segs

    def _shot10_session(self, sid, force):
        """Before the MP4 / FLV of this session is deleted: 10 pictures (10%…100%).
        {'ok', 'made', 'msg'}; ok=False → keep the video (it plays, but the pictures did not come out). Never raises."""
        sid = int(sid)
        if not force and not self.cfg('rec.shot10'): return {'ok': True, 'made': 0, 'msg': '設定關閉'}
        plan = []; made = 0
        try:
            if self._shot10_count(sid) >= min(len(self.SHOT_PCTS), self._shot_expect(sid)) - 2: return {'ok': True, 'made': 0, 'msg': '已經有 20 張'}
            ff = self._experiment_ffmpeg()
            if not ff: return {'ok': False, 'made': 0, 'msg': '找不到 ffmpeg'}
            with self._shot_lock():
                segs = self._shot10_segs(sid, ff)
                if not segs: return {'ok': True, 'made': 0, 'msg': '沒有讀得到的影片（壞檔或已經刪了），沒辦法截圖'}
                r = self._web_db('SELECT username FROM sessions WHERE id=?', (sid,)); u = str(r[0][0] or '') if r else ''
                d = self._shot10_dir(sid, u); plan = self._shot10_plan(segs)
                flv = {}
                for pc, s, t in plan:
                    out = d / self._shot10_name(s['wall0'] + (t - s['off']), pc)
                    if out.exists(): made += 1
                    elif s['path'].lower().endswith('.flv'): flv.setdefault(s['path'], (s, []))[1].append((pc, t))
                    elif self._shot10_grab_near(ff, s, t, out): made += 1
                for f, (s, want) in flv.items(): made += self._shot10_pass(ff, f, want, s['wall0'], d)
                self.__dict__.get('_snap_dc', {}).pop(sid, None)
        except Exception as ex: return {'ok': False, 'made': made, 'msg': str(ex)}
        ok = made >= max(1, len(plan) - 2)
        try: self._wd_log(f'20 張截圖：#{sid:05d} 截到 {made}/{len(plan)} 張' + ('' if ok else '（不夠，影片先不刪）'))
        except Exception: pass
        return {'ok': ok, 'made': made, 'msg': '' if ok else f'只截到 {made}/{len(plan)} 張'}

    def _update_sessions_filter_bar(self):
        if not hasattr(self,'sessions_filter_bar'): return
        u=getattr(self,'_sessions_user_filter',None)
        self.sessions_filter_bar.setVisible(bool(u))
        if u: self.sessions_filter_label.setText(f'只顯示：{self.streamer_names.get(u,u)}　@{u}　（最近一場在最上面）')

    def apply_streamer_edit(self, old_username, new_name, new_username, enabled, priority):
        old_username=str(old_username); new_username=str(new_username or '').lstrip('@').strip()
        if not new_username:
            QMessageBox.warning(self,'套用失敗','帳號不能為空白。'); return
        if not self._unique_streamer_username(new_username,ignore=old_username):
            QMessageBox.warning(self,'套用失敗','這個 @帳號已經存在。'); return
        it=self._find_stream_item(old_username)
        if not it: return
        new_name=str(new_name or '').strip() or new_username
        changed_user=old_username!=new_username
        was_running=old_username in self.engines
        if changed_user and was_running:
            try: self.engines[old_username].close()
            except Exception: pass
            self.engines.pop(old_username,None); self.engine_status.pop(old_username,None); self.stream_live_start.pop(old_username,None); self.stream_viewers.pop(old_username,None); self.stream_peak.pop(old_username,None); self.stream_total_viewers.pop(old_username,None)
        if old_username in self.priority_streamers: self.priority_streamers.discard(old_username)
        if priority: self.priority_streamers.add(new_username)
        it.setData(Qt.UserRole,new_username); it.setCheckState(Qt.Checked)
        self.streamer_names.pop(old_username,None); self.streamer_names[new_username]=new_name
        if old_username in self.tab_order: self.tab_order=[new_username if x==old_username else x for x in self.tab_order]
        if self.current_username==old_username: self.current_username=new_username
        self.save_streamer_library(); self.ui_settings.setValue('priority_streamers',sorted(self.priority_streamers)); self.update_selected_count(); self.rebuild_diag_checks(); self.update_stream_tabs(); self.update_pending_tiles(); self.rebuild_streamer_manager_page(); self._write_portable_settings()
        if self.monitor_all or enabled:
            QTimer.singleShot(150,self.start_monitor)

    def export_streamers_to(self, base_dir, uids):
        """New folder <base>/TikLive主播清單_<time>/ with the json + avatars/. No history, no order."""
        out=Path(base_dir)/f"TikLive主播清單_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        n=2
        while out.exists(): out=Path(f'{out}_{n}'); n+=1
        (out/'avatars').mkdir(parents=True)
        items=[]
        for u in uids:
            entry={'uid':u,'nickname':self.streamer_names.get(u,u)}
            src=avatar_path(u)
            if src.exists():
                try: shutil.copy2(src,out/'avatars'/src.name); entry['avatar']='avatars/'+src.name
                except Exception: pass
            items.append(entry)
        payload={'format':'TikLiveMonitor.streamers','version':1,'app_version':APP_VERSION,
                 'exported_at':datetime.now().astimezone().isoformat(timespec='seconds'),'streamers':items}
        (out/self.EXPORT_FILE).write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
        return out

    def _import_diff(self, entries):
        mine={u.casefold():u for u in self._roster_ids()}
        rows=[]
        for e in entries:
            cur=mine.get(e['uid'].casefold())
            if cur is None: e2=dict(e,kind='new',mine_uid=e['uid'],status='新主播（你目前沒有）')
            elif self.streamer_names.get(cur,cur)!=e['nickname']: e2=dict(e,kind='rename',mine_uid=cur,status=f"暱稱不同：{self.streamer_names.get(cur,cur)} → {e['nickname']}")
            else: e2=dict(e,kind='same',mine_uid=cur,status='已存在（相同）')
            rows.append(e2)
        file_keys={e['uid'].casefold() for e in entries}
        only_mine=[u for u in self._roster_ids() if u.casefold() not in file_keys]
        return rows,only_mine

    def apply_streamer_import(self, rows, uids):
        """Add new streamers / update nicknames for the checked uids. Avatars are copied when we have none
        (or for a new streamer). Returns how many were applied."""
        want={u.casefold() for u in uids}; added=[]; n=0
        for r in rows:
            if r['uid'].casefold() not in want or r['kind']=='same': continue
            u=r['mine_uid']
            if r['kind']=='new':
                if self._find_stream_item(u) is not None: continue
                it=QListWidgetItem(); it.setData(Qt.UserRole,u); it.setCheckState(Qt.Checked); self.stream_list.addItem(it); added.append(u)
            self.streamer_names[u]=r['nickname']; self._nick_pending.discard(u)
            if r.get('avatar') and (r['kind']=='new' or not avatar_path(u).exists()):
                try:
                    dest=avatar_dir()/avatar_path(u).name; dest.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(r['avatar'],dest)
                except Exception: pass
            n+=1
        if n:
            self.save_streamer_library(); self.update_selected_count(); self.rebuild_diag_checks(); self._pending_signature=None; self.update_pending_tiles(); self.update_stream_tab_labels(); self._write_portable_settings()
            self.rebuild_streamer_manager_page()
            if added: QTimer.singleShot(150,self.start_monitor)
        return n

    def _import_delete_mine(self, dlg, uid, confirm):
        """Delete one of my streamers + all of its history (3 confirmations, delete button moves).
        The import window stays open."""
        name=self.streamer_names.get(uid,uid); n=(getattr(self,'_session_counts',{}) or {}).get(uid,0)
        if confirm:
            steps=[('刪除主播與歷史（1/3）',f'確定要刪除「{name}　@{uid}」嗎？\n\n會一起刪除這位主播的 {n} 場歷史紀錄（留言、禮物、按讚、觀眾紀錄）和影片／錄音檔，送禮者的累計也會扣掉。刪除後沒辦法還原。',('del','cancel')),
                   ('刪除主播與歷史（2/3）',f'再確認一次：「{name}」的所有歷史紀錄都會從資料庫刪除。','cancel_del'),
                   ('刪除主播與歷史（3/3）',f'最後確認：真的要刪除「{name}　@{uid}」和全部歷史？',('cancel','del','keep'))]
            for title,msg,order in steps:
                if not self._confirm_delete_step(title,msg,order):
                    self.statusBar().showMessage('已取消刪除'); return False
        ok=self.delete_streamer_with_history(uid)
        if ok and dlg is not None:
            tbl=getattr(dlg,'_mine_table',None)
            if tbl is not None:
                for r in range(tbl.rowCount()):
                    it=tbl.item(r,0)
                    if it is not None and str(it.data(Qt.UserRole))==uid:
                        tbl.removeRow(r); break
        return ok

    def _video_files(self, uid, sids):
        """V0.6.22 only the VIDEO of these sessions (MP4 / FLV + the video library JSON). M4A audio, chat, gifts stay."""
        roots = self._purge_roots(); files = set(); jsons = set()
        def inside(x):
            try: rx = str(Path(x).resolve()).lower()
            except Exception: return False
            return any(rx.startswith(str(r).lower() + os.sep) for r in roots)
        try: idx = self._lib_index(); lroot = self._lib_root()
        except Exception: idx = {}; lroot = None
        for sid in sids:
            for f, pl in (idx.get(int(sid)) or {}).get('video', []):
                jsons.add(Path(f))
                for n in [x.get('file') for x in _plist(pl.get('parts')) if x.get('file')] + [pl.get('merged_file')]:
                    if n and lroot is not None: files.add(Path(lroot) / str(n))
            try:
                for f in self._web_replay_files(int(sid))[1]:
                    if f.get('kind') in ('video', 'flv'): files.add(Path(f['path']))
            except Exception: pass
            for r in list(self._video_roots()):
                try:
                    if not Path(r).exists(): continue
                    for pat in (f'session_{int(sid)}_*', f'*/session_{int(sid)}_*'):
                        for d in Path(r).glob(pat):
                            if d.is_dir() and re.match(rf'session_{int(sid)}_', d.name):
                                for x in d.rglob('*'):
                                    if x.is_file() and x.suffix.lower() in _VIDEO_EXT: files.add(x)
                except Exception: pass
        files = sorted(f for f in files if f.exists() and f.is_file() and f.suffix.lower() in _VIDEO_EXT and inside(f))
        return files, sorted(j for j in jsons if j.exists() and inside(j))

    def _media_info(self, uid, sid):
        """V0.6.22 numbers for the 刪除 chooser: this session's video, all of this streamer's video, everything."""
        uid = str(uid).lstrip('@'); busy = self._busy_session_ids()
        sids = [int(r[0]) for r in self._web_db('SELECT id FROM sessions WHERE username=? COLLATE NOCASE', (uid,))]
        def size(L):
            b = 0
            for f in L:
                try: b += f.stat().st_size
                except Exception: pass
            return b
        out = {'u': uid, 'name': self.streamer_names.get(uid, uid), 'sid': int(sid or 0)}
        if sid:
            f, _j = self._video_files(uid, [int(sid)]); out['one'] = {'n': len(f), 'bytes': size(f), 'busy': int(sid) in busy}
        idle = [x for x in sids if x not in busy]
        f, _j = self._video_files(uid, idle); out['all'] = {'n': len(f), 'bytes': size(f), 'sessions': len(idle), 'busy': len(sids) - len(idle)}
        out['purge'] = self._purge_info(uid)
        return out

    def _upd_parse(self, path):
        """Same checks as the 線上更新 page, without touching its widgets. Returns the package dict or raises."""
        import zipfile, hashlib
        with zipfile.ZipFile(path) as zf:
            names=zf.namelist()
            manifest=json.loads(zf.read('manifest.json').decode('utf-8-sig')) if 'manifest.json' in names else {}
            files={m[4:]:zf.read(m) for m in names if m.startswith('app/') and not m.endswith('/')}
        if 'app.py' not in files: raise RuntimeError('更新包裡沒有 app/app.py')
        if str(manifest.get('app') or 'TikLive') != 'TikLive' or b'WEB_DASHBOARD_HTML' not in files['app.py']: raise RuntimeError('這不是 TikLive 的更新包（可能是 VideoSift 或其他軟體的），沒有套用。TikLive 的更新包檔名是 TK_V版本_Update.zip')
        for name in files:
            if '..' in Path(name).parts or Path(name).is_absolute() or '/' in name: raise RuntimeError(f'不安全的路徑：{name}')
        for name,data in files.items():
            if name.endswith('.py'): compile(data.decode('utf-8'),name,'exec')
        if int(manifest.get('requires_launcher',1))>1: raise RuntimeError('此更新需要新版啟動器，請用完整安裝包更新')
        new_ver=str(manifest.get('version') or '')
        if not new_ver:
            m=re.search(r'APP_VERSION\s*=\s*"([^"]+)"',files.get('app.py',b'').decode('utf-8','ignore')); new_ver=m.group(1) if m else '?'
        cur=self._app_code_dir()
        dg=lambda b: hashlib.sha256(b).hexdigest()
        core_changed='core.py' in files and (not (cur/'core.py').exists() or dg((cur/'core.py').read_bytes())!=dg(files['core.py']))
        notes=[]
        try:
            log=json.loads(files['CHANGELOG.json'].decode('utf-8-sig')) if 'CHANGELOG.json' in files else []
            entry=next((e for e in log if str(e.get('version'))==new_ver),None)
            notes=[str(x) for x in (entry or {}).get('items',[])]
        except Exception: pass
        return {'path':str(path),'files':files,'version':new_ver,'core_changed':core_changed,'notes':notes}

    def _upd_light_check(self):
        """V1.2.18 輕量更新：新版的 app.py 跟「現在跑著的這份」只差 APP_VERSION 那一行、core.py 也沒變
        （＝這版只改了網頁／網頁版／設定檔）→ 換檔就好，不用重建整個電腦程式畫面（LOG：每次熱更新卡 10～25 秒）."""
        try:
            import hashlib
            pkg = getattr(self, '_upd_pkg', None) or {}; F = pkg.get('files') or {}
            if pkg.get('core_changed') or 'app.py' not in F or self.__dict__.get('_light_off'): return False
            cur = (self._app_code_dir() / 'app.py').read_bytes()
            if hashlib.sha256(cur).hexdigest() != _APP_SRC_SHA: return False      # 磁碟上的 app.py 跟跑著的不一樣（之前裝過還沒重整）→ 照一般熱更新
            nv = lambda b: re.sub(rb'(?m)^APP_VERSION\s*=.*$', b'', b)
            return nv(cur) == nv(F['app.py'])
        except Exception: return False

    def _upd_light_apply(self, why):
        """換好檔之後：網頁的模組下次用到就重新載入、版本號改成新的；不重建視窗."""
        global APP_VERSION, _APP_SRC_SHA
        import hashlib
        pkg = getattr(self, '_upd_pkg', None) or {}; old = APP_VERSION
        for n in list((pkg.get('files') or {}).keys()):
            if n.endswith('.py') and n not in ('app.py', 'core.py'): _SIDE_MODULES.pop(n[:-3], None)
        APP_VERSION = str(pkg.get('version') or APP_VERSION)
        try: _APP_SRC_SHA = hashlib.sha256((self._app_code_dir() / 'app.py').read_bytes()).hexdigest()
        except Exception: pass
        self.__dict__.pop('_wph_c', None); self.__dict__.pop('_pg_enc', None)
        self._web_upd = {'state': 'done', 'from': old, 'to': APP_VERSION, 't': time.time(), 'core': False, 'via_web': True, 'light': True}
        self._web_update_log(f'⚡ 輕量更新 V{old} → V{APP_VERSION}：{why}，電腦程式畫面不用重整')
        try: self.statusBar().showMessage(f'已更新至 V{APP_VERSION}（⚡ 輕量更新，畫面沒有重整）· 監控與錄音持續進行中')
        except Exception: pass
        try: self.upd_current.setText(f'目前版本：V{APP_VERSION}')
        except Exception: pass
        try: self.setWindowTitle(f"TikLive Monitor V{APP_VERSION}　·　{self.pc_role_name()}")   # V1.4.10 輕量更新也改標題列的版本號（之前只有重建視窗才改）
        except Exception: pass
        try:
            if self._tray: self._tray.setToolTip(f"TikLive {f'幫手版（{self._hlp_nm()}）' if self._hlp_role() else 'Monitor'} V{APP_VERSION}")
        except Exception: pass

    def _upd_pyplan(self):
        """V1.2.19 背景：電腦程式（app.py）只改了函式內容 → 算出要換哪些函式（解析兩份 3 MB 的程式約 5 秒，所以不在畫面執行緒做）."""
        try:
            import hashlib
            pkg = getattr(self, '_upd_pkg', None) or {}; F = pkg.get('files') or {}
            if pkg.get('core_changed') or 'app.py' not in F or self.__dict__.get('_light_off'): return None, '核心有改'
            cur = (self._app_code_dir() / 'app.py').read_bytes()
            if hashlib.sha256(cur).hexdigest() != _APP_SRC_SHA: return None, '磁碟上的 app.py 跟跑著的不一樣'
            return _pylight_plan(cur.decode('utf-8'), F['app.py'].decode('utf-8'))
        except Exception as ex: return None, f'算不出來：{ex}'

    def _upd_pylight_apply(self, plan):
        """V1.2.19 套用：舊函式直接換新的程式碼（按鈕、計時器接著的也一起換），新函式加進去；然後跟網頁輕量更新一樣收尾."""
        r = _pylight_apply(globals(), plan)
        if r: self._web_update_log(f'⚡ 輕量更新做不到（{r}）→ 改用一般熱更新'); return False
        n1, n2, n3 = len(plan['swap']), len(plan['add']), len(plan.get('exec') or [])
        self._upd_light_apply(why=f'改了 {n1} 個函式' + (f'、新增 {n2} 個' if n2 else '') + (f'、{n3} 個常數／類別' if n3 else '') + '，直接換掉程式碼')
        return True

    def _res_acc(self):
        """_perf_sample（畫面執行緒，每 2 秒）呼叫：只在記憶體加總；滿 1 分鐘開背景執行緒寫一行（不在畫面執行緒碰硬碟）."""
        sm = getattr(self, 'sysmon', None); d = sm.data if sm else {}
        A = self.__dict__.get('_res_a'); now = time.time()
        if not A: A = self.__dict__['_res_a'] = {'t0': now, 'n': 0, 'cpu': [0.0, 0.0], 'ram': [0.0, 0.0], 'gpu': {}, 'gt': None, 'dk': {}, 'rx': 0.0, 'tx': 0.0}
        A['n'] += 1
        c = d.get('cpu')
        if c is not None: A['cpu'][0] += float(c); A['cpu'][1] = max(A['cpu'][1], float(c))
        r = d.get('ram')
        if r is not None: A['ram'][0] += float(r); A['ram'][1] = max(A['ram'][1], float(r))
        for i, g in enumerate(d.get('gpus') or []):
            if g.get('use') is None: continue
            x = A['gpu'].setdefault(i, [0.0, 0.0, 0, str(g.get('name') or '')[:40]]); x[0] += float(g['use']); x[1] = max(x[1], float(g['use'])); x[2] += 1
            if g.get('temp') is not None: A['gt'] = max(float(A['gt'] or 0), float(g['temp']))
        for k, v in (d.get('disk_busy') or {}).items():
            try: x = A['dk'].setdefault(str(k), [0.0, 0.0, 0]); x[0] += float(v); x[1] = max(x[1], float(v)); x[2] += 1
            except Exception: pass
        A['rx'] += float(getattr(self, '_net_rx_rate', 0.0) or 0); A['tx'] += float(getattr(self, '_net_tx_rate', 0.0) or 0)
        if now - A['t0'] < 60 or not A['n']: return
        self.__dict__['_res_a'] = None; n = A['n']
        row = {'t': round(A['t0']), 'cpu': [round(A['cpu'][0] / n, 1), round(A['cpu'][1], 1)], 'ram': round(A['ram'][0] / n, 1),
               'gpu': [[round(x[0] / max(1, x[2]), 1), round(x[1], 1)] for _i, x in sorted(A['gpu'].items())], 'gn': [x[3] for _i, x in sorted(A['gpu'].items())],
               'dk': {k: [round(x[0] / max(1, x[2])), round(x[1])] for k, x in A['dk'].items()}, 'rx': round(A['rx'] / n), 'tx': round(A['tx'] / n),
               'rec': len(getattr(self, 'video_recorders', {}) or {}), 'aud': len(getattr(self, 'experiment_recorders', {}) or {})}
        if A['gt'] is not None: row['gt'] = round(A['gt'])
        threading.Thread(target=self._res_write, args=(row,), name='TikLiveRes', daemon=True).start()

    def _res_jobs(self):
        """V1.3.91 這一刻各個背景工作在做什麼（只讀記憶體裡的狀態）：在跑／排隊幾個／為什麼在等."""
        J = {}
        try:
            S = self._jh_S(); why = ''
            if not S.get('busy'):
                try: why = self._jh_why_not() or ''
                except Exception: why = ''
            J['jh'] = {'run': 1 if S.get('busy') else 0, 'q': int(S.get('qn') or 0), 'cur': str(S.get('cur') or '')[:60], 'pz': str(S.get('pz') or '')[:40], 'msg': str(S.get('msg') or '')[:60], 'why': str(why)[:60]}
        except Exception: pass
        try:
            st = _stt_state(); L2 = st.get('lanes2') or {}
            J['stt'] = {'run': int(bool(L2.get('bg'))) + int(bool(L2.get('fg'))), 'q': len(st.get('bq2') or []) + len(st.get('mq2') or []) + len(st.get('queue') or []), 'over': int(st.get('bg_over') or 0),
                        'on': 1 if self.cfg('stt.auto') else 0, 'back': int(st.get('back_n') or 0), 'why': '清倉模式（C／I 還有東西要搬）' if self._stt_catchup_block() else ''}
        except Exception: pass
        try:
            h = self._hl_state()
            J['hl'] = {'run': 1 if h.get('running') and h.get('cur') else 0, 'q': int(h.get('left') or 0), 'cur': str(h.get('cur') or '')[:40], 'why': '暫停中（設定）' if self.cfg('hl.pause') else str(h.get('wait') or '')[:60],
                       'pause': 1 if self.cfg('hl.pause') else 0, 'on': 1 if self.cfg('hl.on') else 0}
        except Exception: pass
        try:
            v = (self.__dict__.get('_qsum') or {}).get('v') or {}
            J['conv'] = {'q': int(v.get('n') or 0), 'gb': round(float(v.get('gb') or 0), 1), 'cur': str(v.get('cur') or '')[:40]}
        except Exception: pass
        try: J['cg'] = int(self._cg2_level() or 0)
        except Exception: pass
        return J

    def _res_write(self, row):
        try:
            row['jobs'] = self._res_jobs()
            try:
                mx = self._memx() or {}; me = int(mx.get('me') or 0)
                if me: row['me'] = round(me / 1073741824, 2)
            except Exception: pass
            d = LOG_DIR / 'res'; d.mkdir(parents=True, exist_ok=True)
            f = d / f"res_{datetime.fromtimestamp(row['t']).strftime('%Y%m%d')}.jsonl"
            with open(f, 'a', encoding='utf-8') as fh: fh.write(json.dumps(row, ensure_ascii=False) + '\n')
            if not self.__dict__.get('_res_pr') or time.time() - self.__dict__['_res_pr'] > 86400:
                self.__dict__['_res_pr'] = time.time()
                for x in d.glob('res_*.jsonl'):
                    try:
                        if time.time() - x.stat().st_mtime > 8 * 86400: x.unlink()
                    except Exception: pass
        except Exception: pass

    def _res_rows(self, t0, t1):
        """V1.3.91 讀 t0～t1 之間的每分鐘紀錄."""
        out = []; d = LOG_DIR / 'res'
        day = datetime.fromtimestamp(t0).date(); end = datetime.fromtimestamp(t1).date()
        while day <= end:
            f = d / f"res_{day.strftime('%Y%m%d')}.jsonl"
            try:
                for ln in f.read_text(encoding='utf-8').splitlines():
                    try:
                        r = json.loads(ln)
                        if t0 <= float(r.get('t') or 0) <= t1: out.append(r)
                    except Exception: pass
            except Exception: pass
            day += timedelta(days=1)
        return out

    def _res_verdict(self, R):
        """V1.3.91 一段時間的每分鐘紀錄 → 結論（給 LOG 和網頁）：資源平均／尖峰、還剩多少、各背景工作跑了多久、等了多久、為什麼等、顯示卡夠不夠."""
        if not R: return {'n': 0, 'lines': ['還沒有紀錄：從這一版開始每分鐘記一筆，過一兩個小時再看就有了']}
        n = len(R); pc = lambda v, q: sorted(v)[int(q * (len(v) - 1))] if v else None
        cpu = [r['cpu'][0] for r in R if r.get('cpu')]; ram = [r.get('ram') for r in R if r.get('ram') is not None]
        g0 = [r['gpu'][0][0] for r in R if r.get('gpu')]; g0m = [r['gpu'][0][1] for r in R if r.get('gpu')]
        gname = next((r.get('gn')[0] for r in reversed(R) if r.get('gn')), '')
        dk = {}
        for r in R:
            for k, v in (r.get('dk') or {}).items(): dk.setdefault(k, []).append(v[0])
        L = []; V = {'n': n, 'min': n}
        if cpu: V['cpu'] = [round(sum(cpu) / len(cpu)), round(pc(cpu, 0.95))]; L.append(f"🧠 CPU：平均 {V['cpu'][0]}%、忙的時候（95%）{V['cpu'][1]}% → 平常還空 {100 - V['cpu'][0]}%")
        if g0: V['gpu'] = [round(sum(g0) / len(g0)), round(pc(g0, 0.95)), round(max(g0m))]; L.append(f"🎮 顯示卡{('（' + gname + '）') if gname else ''}：平均 {V['gpu'][0]}%、忙的時候 {V['gpu'][1]}%、最高 {V['gpu'][2]}% → 平常還空 {100 - V['gpu'][0]}%")
        if ram: V['ram'] = [round(sum(ram) / len(ram)), round(max(ram))]; L.append(f"💾 記憶體：平均 {V['ram'][0]}%、最高 {V['ram'][1]}%")
        me = [r.get('me') for r in R if r.get('me')]
        if me: L.append(f"📦 主程式記憶體：{me[0]:.1f} → {me[-1]:.1f} GB")
        for k, v in sorted(dk.items()):
            if v: L.append(f"💽 {k} 槽忙：平均 {round(sum(v) / len(v))}%、忙的時候 {round(pc(v, 0.95))}%")
        def job(key, lab):
            X = [(r.get('jobs') or {}).get(key) for r in R]; X = [x for x in X if x]
            if not X: return None
            run = sum(1 for x in X if x.get('run')); q = [int(x.get('q') or 0) for x in X]
            W = Counter(str(x.get('why') or x.get('pz') or '').split('（')[0][:24] for x in X if not x.get('run') and int(x.get('q') or 0) > 0 and (x.get('why') or x.get('pz')))
            idle = sum(1 for x in X if not x.get('run') and int(x.get('q') or 0) == 0)
            wt = sum(1 for x in X if not x.get('run') and int(x.get('q') or 0) > 0)
            s_ = f"{lab}：在跑 {run} 分鐘（{round(run * 100 / len(X))}%）、有事卻在等 {wt} 分鐘、沒事做 {idle} 分鐘；排隊 {q[0]} → {q[-1]}（最多 {max(q)}）"
            if W: s_ += '；等的原因：' + '、'.join(f'{k} {v} 分' for k, v in W.most_common(3))
            return s_, run, wt, q
        J = {}
        for key, lab in (('jh', '🎬 精華（跳舞／禮物／字幕片段）'), ('stt', '🎙 轉字幕'), ('hl', '✨ 精選分析（PK 時段從這裡來）'), ('conv', '🎞 轉檔')):
            r_ = job(key, lab)
            if r_: L.append(r_[0]); J[key] = r_[1:]
        hp = [((r.get('jobs') or {}).get('hl') or {}).get('pause') for r in R]
        if hp and hp[-1]: L.append('⏸ 精選分析現在是「暫停」（設定 hl.pause）：PK 時段不會更新 → 背景電台「跳過 PK」沒有資料。要的話到「工具 → 精選／審核 開關」打開')
        # 顯示卡夠不夠
        if g0:
            busy_g = V['gpu'][1] >= 90; wait_any = any(v[1] > n * 0.2 for v in J.values())
            if busy_g and wait_any: L.append('👉 顯示卡忙的時候常到 90% 以上、背景工作又常在等：顯示卡是瓶頸，換 3060（12 GB）會明顯變快')
            elif V['gpu'][0] < 40 and wait_any: L.append('👉 顯示卡平常沒在忙（平均不到 40%），背景工作在等是因為上面寫的原因（電腦忙、硬碟忙、排程），不是顯示卡不夠；換 3060 幫助不大')
            elif not wait_any: L.append('👉 背景工作幾乎沒有在等：現在的速度就是工作本身的量，1060 夠用')
            else: L.append('👉 顯示卡有在用但還沒滿，先看上面「等的原因」')
        V['lines'] = L
        return V

    def _res_daycmp(self):
        """V1.5.38 最近 24 小時跟前 24 小時比：CPU、主程式記憶體、顯示卡、畫面卡住、精華做了幾場（變差的標出來）."""
        now = time.time(); D = [self._res_rows(now - 86400, now), self._res_rows(now - 172800, now - 86400)]
        if min(len(x) for x in D) < 300: return ''
        av = lambda R, f: (lambda v: sum(v) / len(v) if v else None)([x for x in map(f, R) if x is not None])
        fz = [0, 0]; fs = [0.0, 0.0]
        try:
            for m in re.finditer(r'\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\] 視窗沒有回應 ([\d.]+) 秒', (LOG_DIR / 'ui_freeze_log.txt').read_text(encoding='utf-8', errors='ignore')[-400000:]):
                a = (now - datetime.strptime(m.group(1), '%Y-%m-%d %H:%M:%S').timestamp()) / 86400; i = 0 if a < 1 else 1 if a < 2 else -1
                if i >= 0: fz[i] += 1; fs[i] = max(fs[i], float(m.group(2)))
        except Exception: pass
        dn = [0, 0]
        try:
            for v in list(self._jh_load('done', {}).values()):
                a = (now - float((v or {}).get('t') or 0)) / 86400; i = 0 if a < 1 else 1 if a < 2 else -1
                if i >= 0: dn[i] += 1
        except Exception: pass
        L = []
        for lab, f, u, bad in (('CPU', lambda r: r['cpu'][0] if r.get('cpu') else None, '%', 8), ('主程式記憶體', lambda r: r.get('me'), ' GB', 1.0), ('顯示卡', lambda r: r['gpu'][0][0] if r.get('gpu') else None, '%', 999)):
            b, a = av(D[1], f), av(D[0], f)
            if a is not None and b is not None: L.append(f"{lab} {b:.1f} → {a:.1f}{u}" + (' ⚠' if a - b >= bad else ''))
        L.append(f'畫面卡住 {fz[1]} → {fz[0]} 次' + (f'（最久 {fs[0]:.0f} 秒）' if fz[0] else '') + (' ⚠' if fz[0] > fz[1] + 3 else ''))
        L.append(f'精華做完 {dn[1]} → {dn[0]} 場')
        return '📅 前一天 → 最近一天：' + '、'.join(L)

    def _res_api(self, h):
        """GET res/hist：最近 h 小時每分鐘紀錄（最多 720 點，多了就合併）＋結論."""
        h = max(1, min(192, int(h or 24))); t1 = time.time(); R = self._res_rows(t1 - h * 3600, t1)
        V = self._res_verdict(R); st = max(1, len(R) // 720); P = []
        try:
            dc_ = self._res_daycmp() if h >= 24 else ''
            if dc_: V['lines'] = [dc_] + list(V.get('lines') or [])
        except Exception: pass
        for i in range(0, len(R), st):
            G = R[i:i + st]; r = G[-1]
            P.append({'t': G[0]['t'], 'cpu': max(x['cpu'][0] for x in G if x.get('cpu')) if any(x.get('cpu') for x in G) else None,
                      'gpu': max((x['gpu'][0][0] for x in G if x.get('gpu')), default=None), 'ram': r.get('ram'),
                      'dk': max((max(v[0] for v in (x.get('dk') or {}).values()) for x in G if x.get('dk')), default=None),
                      'rec': r.get('rec'), 'j': {k: [int(bool((x.get('jobs') or {}).get(k, {}).get('run'))) for x in G][-1:] + [int(((r.get('jobs') or {}).get(k) or {}).get('q') or 0)] for k in ('jh', 'stt', 'hl', 'conv')}})
        return {'ok': True, 'h': h, 'pts': P, 'v': V, 'now': self._res_jobs()}

    def _health_tick(self):
        H = self._health()
        if H.get('busy'): return
        H['busy'] = True
        def probe():
            t0 = time.perf_counter(); ok = False; err = ''
            try:
                con = sqlite3.connect(str(DB_PATH), timeout=1)
                try:
                    con.execute('PRAGMA busy_timeout=1500')
                    con.execute('BEGIN IMMEDIATE'); con.execute('ROLLBACK'); ok = True       # 只借一下寫入鎖，什麼都不寫
                finally: con.close()
            except Exception as ex: err = str(ex)[:160]
            ms = round((time.perf_counter() - t0) * 1000)
            self._ui_call.emit(lambda ok=ok, ms=ms, err=err: self._health_after(ok, ms, err))
        threading.Thread(target=probe, name='TikLiveHealth', daemon=True).start()

    def _health_after(self, ok, ms, err):
        H = self._health(); now = time.time(); H.update(t=now, ok=ok, ms=ms, err=err, busy=False)
        act = lambda m: (H['actions'].append({'t': now, 'msg': m}), H.__setitem__('actions', H['actions'][-20:]), self._wd_log('自我檢查：' + m))
        if ok:
            if H.get('blocked_since'):
                act(f'資料庫恢復可以寫入（被鎖住 {(now - H["blocked_since"]) / 60:.0f} 分鐘）'); H['blocked_since'] = 0; H.pop('step', None)
        else:
            H['blocked_since'] = H.get('blocked_since') or now
            mins = (now - H['blocked_since']) / 60
            if mins >= 3 and H.get('step', 0) < 1:
                H['step'] = 1
                n = _dbjob_interrupt(120)
                act(f'資料庫寫不進去已 {mins:.0f} 分鐘（{err}）→ 先停下程式自己在背景跑的資料庫工作 {n} 個（整理、刪除等），讓直播先寫')
                try: self._anom('dblock', 'bad', '資料庫寫入被鎖住', f'已 {mins:.0f} 分鐘寫不進去：新開播的主播無法開始記錄', '程式會先停下自己的背景工作；10 分鐘還沒好會重開卡住的主播連線；設定的時間到了還沒好會自動重開程式。也可以在「電腦效能」按「重新啟動主程式」。')
                except Exception: pass
            if mins >= 10 and H.get('step', 0) < 2:
                H['step'] = 2; fixed = []
                for u, e in list(self.engines.items()):
                    con = getattr(getattr(e, 'db', None), 'conn', None)
                    try: stuck = bool(con is not None and con.in_transaction)
                    except Exception: stuck = False
                    if stuck and self.engine_status.get(u) != 'LIVE':
                        try: e.close()
                        except Exception: pass
                        self.engines.pop(u, None); self.engine_status[u] = 'WAITING'; fixed.append(u)
                if fixed:
                    try: self.start_monitor(auto=True)
                    except Exception: pass
                act(f'10 分鐘還是寫不進去 → 重開卡在沒寫完交易、沒在直播的主播連線 {len(fixed)} 位' + (f'：{", ".join(fixed[:15])}' if fixed else '（沒有找到）'))
            try: lim = float(self.cfg('health.restart_min') or 0)
            except Exception: lim = 20
            if lim > 0 and mins >= lim and H.get('step', 0) < 3:
                H['step'] = 3
                act(f'資料庫已經 {mins:.0f} 分鐘寫不進去 → 自動重新啟動主程式（跟重開機的效果一樣，會把卡住的東西全部清掉）')
                self._restart_app_hard('資料庫被鎖住 %.0f 分鐘' % mins)
        # 連線健康（只提醒，不動任何連線）
        try:
            L = [c for t, _u, c in list(self.__dict__.get('_conn_log') or []) if now - t < 900]
            bad = sum(1 for c in L if c in ('ROOM', 'RATE', 'BLOCK', 'SIGN'))
            okn = sum(1 for x in (self.__dict__.get('_conn') or {}).values() if x.get('ok_t') and now - x['ok_t'] < 1800)
            try: si_ = self._smart_info() or {}; hot_ = max(int(si_.get('hot') or 0), int(si_.get('hot_all') or 0)) if si_.get('on') and si_.get('n') else 1   # V1.2.46 現在本來就沒人會開播（半夜冷門、沒人在熱區）→ 30 分鐘沒新連上很正常，不提醒
            except Exception: hot_ = 1
            if bad >= 60 and okn == 0 and hot_ > 0:
                H.update(conn='bad', conn_msg=f'15 分鐘內 {bad} 次找不到直播間／被限制，30 分鐘內沒有新連上的')
                self._anom('connfail', 'warn', '一直連不上新的直播', H['conn_msg'], '多半是 TikTok 暫時限制：先停止監控 10～15 分鐘；如果另一台電腦同一個網路能連，就按「重新啟動主程式」。')
            else: H.update(conn='ok', conn_msg='')
        except Exception: pass

    def _orphan_cleanup(self):
        """V0.6.28 開程式時：結束上一次留下來的 ffmpeg／cloudflared／ngrok（命令列裡有這支程式的資料夾或手機網址埠、而且原本開它的程式已經不在了）。
        OlivePro 等其他軟體的程序不會符合條件。"""
        if os.name != 'nt': return
        def work():
            try:
                keys = [str(x).lower() for x in {PACKAGE_ROOT, PACKAGE_DIR, self.video_root(), self._ssd_dir()} if x]
                port = str(int(self.cfg('phone.port') or 0))
                ps = ("Get-CimInstance Win32_Process -Filter \"Name='ffmpeg.exe' or Name='cloudflared.exe' or Name='ngrok.exe'\" | "
                      "Select-Object ProcessId,ParentProcessId,Name,CommandLine | ConvertTo-Json -Compress")
                out = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', ps], capture_output=True, text=True, timeout=40, **_no_window_kwargs()).stdout.strip()
                rows = json.loads(out) if out else []
                if isinstance(rows, dict): rows = [rows]
                alive = set()
                try:
                    o2 = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True, timeout=20, **_no_window_kwargs()).stdout
                    for line in o2.splitlines():
                        parts = [x.strip('"') for x in line.split('","')]
                        if len(parts) > 1 and parts[1].isdigit(): alive.add(int(parts[1]))
                except Exception: pass
                me = os.getpid(); killed = []
                for r in rows:
                    pid = int(r.get('ProcessId') or 0); ppid = int(r.get('ParentProcessId') or 0); cl = str(r.get('CommandLine') or '').lower(); nm = str(r.get('Name') or '')
                    if not pid or ppid == me or (ppid in alive and ppid): continue          # 父程式還在：不是殘留
                    ours = any(k and k in cl for k in keys) or (nm.lower() in ('cloudflared.exe', 'ngrok.exe') and bool(port) and port != '0' and (f':{port}' in cl or f' {port} ' in cl or cl.endswith(' ' + port)))
                    if not ours: continue
                    try: subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'], capture_output=True, timeout=10, **_no_window_kwargs()); killed.append(f'{nm}({pid})')
                    except Exception: pass
                if killed: self._wd_log(f'開程式清掉上一次殘留的程序 {len(killed)} 個：{", ".join(killed[:20])}')
            except Exception as ex:
                try: self._wd_log(f'殘留程序檢查失敗：{ex}')
                except Exception: pass
        threading.Thread(target=work, daemon=True).start()

    def _health_page(self):
        """TK_V1.0.69 一頁健檢（只讀、背景）：智慧卡全部項目依嚴重度排好，再加幾個「平常不會跳出來」的數字."""
        d_ = self._smt_sum() or []
        it = [x for x in (d_.get('items') if isinstance(d_, dict) else d_) or [] if isinstance(x, dict)]
        X = {}
        try: X['ver'] = APP_VERSION
        except Exception: pass
        try: X['hot'] = int(getattr(QApplication.instance(), '_tlm_hot_n', 0) or 0)
        except Exception: pass
        try: X['mem_gb'] = round(int((self._memx() or {}).get('me') or 0) / 1073741824, 2)
        except Exception: pass
        try:
            st_ = self.__dict__.get('_sttx_st') or {}; con = self._sttx_con()
            try: X['stt_idx'] = con.execute('SELECT COUNT(*) FROM done').fetchone()[0]
            finally: con.close()
            X['stt_tot'] = len(_stt_sub_sids()); X['stt_run'] = bool(st_.get('running'))
        except Exception: pass
        try: L_ = sorted(self._sbk_dir().glob('TK_state_*.zip')); X['sbk_last'] = L_[-1].stat().st_mtime if L_ else 0
        except Exception: pass
        try: X['disk_fresh'] = time.time() - float((self._disk_health() or {}).get('t') or 0) < 900
        except Exception: pass
        rk = {'bad': 0, 'warn': 1, 'ok': 2}
        it.sort(key=lambda x: rk.get(x.get('lv'), 3))
        return {'ok': True, 't': time.time(), 'items': it, 'x': X}

    def _health_info(self):
        H = self._health(); now = time.time()
        return {'t': H.get('t'), 'ok': H.get('ok'), 'ms': H.get('ms'), 'err': H.get('err'), 'blocked_min': round((now - H['blocked_since']) / 60, 1) if H.get('blocked_since') else 0,
                'conn': H.get('conn'), 'conn_msg': H.get('conn_msg'), 'actions': list(H.get('actions') or [])[-5:], 'frozen': bool(getattr(sys, 'frozen', False)),
                'restart_min': self.cfg('health.restart_min'), 'cg': self._cg_info()}

    def _video_roots(self):
        """Every folder that can hold session_* recording folders (the SSD work folder too)."""
        out = []
        for r in (self.video_root(), PACKAGE_DIR / 'TikLiveMonitor_Video', PACKAGE_DIR.parent / 'Video', self._ssd_dir()) + tuple(Path(x) for x in self._lend_dirs()):   # V0.8.12 借過的緩衝資料夾也算影片庫
            if str(r).lower() not in [str(x).lower() for x in out]: out.append(Path(r))
        try:                                                                    # V1.1.07 已經切換到 R：E 那份是備份，不要再列（不然會重複）
            S_ = self._mig_load()
            if S_.get('phase') in ('switched', 'verify', 'cleaning', 'done'):
                out = [x for x in out if (Path(x).drive or '').upper() != S_['src'].upper()]
        except Exception: pass
        return out

    def _media_cleanup_items(self):
        """Every finished recording file on disk: (session id, kind 'mp4'|'audio', path, size)."""
        items=[]; seen=set()
        active={str(Path(r.get('dir',''))) for r in list(getattr(self,'video_recorders',{}).values())+list(getattr(self,'experiment_recorders',{}).values())}
        def add(sid,kind,f):
            try:
                f=Path(f); key=str(f.resolve()).lower()
                if key in seen or not f.is_file(): return
                seen.add(key); items.append((int(sid),kind,f,f.stat().st_size))
            except Exception: pass
        try:
            lroot=self._lib_root()
            for sid,kinds in self._lib_index().items():
                for _jf,p in kinds.get('video',[]):
                    for x in _plist(p.get('parts')):
                        if x.get('file') and str(x['file']).lower().endswith('.mp4'): add(sid,'mp4',lroot/str(x['file']))
                for f,_p in self._lib_audio_files(sid): add(sid,'audio',f)
        except Exception: pass
        try:                                                  # files the organizer parked in _未登記 (not used by any JSON)
            for f in [x for d0 in (self._lib_root()/'_未登記', self._lib_root()/'ALL_JSON'/'_未登記') if d0.is_dir() for x in d0.rglob('*')]:
                m=re.search(r'session_(\d+)_',str(f.parent.name))
                if m and f.suffix.lower() in ('.mp4','.m4a','.mp3'): add(m.group(1),'mp4' if f.suffix.lower()=='.mp4' else 'audio',f)
        except Exception: pass
        for root in self._video_roots():
            try:
                if not root.exists(): continue
                for d in list(root.glob('*/session_*'))+list(root.glob('session_*')):
                    m=re.match(r'session_(\d+)_',d.name)
                    if not m or not d.is_dir() or str(d) in active: continue
                    for f in d.glob('*.mp4'): add(m.group(1),'mp4',f)
            except Exception: pass
        for root in self._audio_roots():
            try:
                if not root or not root.exists(): continue
                for d in root.glob('session_*'):
                    m=re.match(r'session_(\d+)_',d.name)
                    if not m or not d.is_dir() or str(d) in active: continue
                    for f in list(d.glob('*.m4a'))+list(d.glob('*.mp3')): add(m.group(1),'audio',f)
            except Exception: pass
        return items

    def media_cleanup_dialog(self):
        from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem, QDateEdit
        from PySide6.QtCore import QDate
        items=self._media_cleanup_items()
        sess={int(r[0]):(str(r[1]),r[2],r[3]) for r in self._web_db('SELECT id,username,live_start_epoch,started_at FROM sessions')}
        def start_of(sid):
            u,lse,st=sess.get(sid,('',None,None))
            try: return float(lse) if lse else datetime.fromisoformat(str(st)).timestamp()
            except Exception: return 0.0
        dlg=QDialog(self); dlg.setWindowTitle('清理影片／錄音檔'); dlg.resize(1040,680); v=QVBoxLayout(dlg)
        role=self.pc_role() if hasattr(self,'pc_role') else 'test'
        head=QLabel(('<span style="color:#ff4d6d;font-weight:800">⚠ 這台是 24/7 正式機，刪掉就沒有了。</span><br>' if role=='main' else '')+
                    '只刪 MP4 影片／M4A・MP3 錄音檔；歷史紀錄的留言、禮物、統計全部保留（沒有影片的場次一樣能看文字時間軸）。<br>'
                    '先用下面條件篩選、再勾選要刪的檔案，上方會即時顯示會刪掉多少 GB。這只是預覽，按「刪除」並確認三次才會真的刪除。')
        head.setWordWrap(True); head.setTextFormat(Qt.RichText); v.addWidget(head)
        row=QHBoxLayout()
        cb_mp4=QCheckBox('MP4 影片'); cb_mp4.setChecked(True); row.addWidget(cb_mp4)
        cb_aud=QCheckBox('M4A／MP3 錄音'); row.addWidget(cb_aud)
        row.addSpacing(16)
        cb_size=QCheckBox('只刪大於'); row.addWidget(cb_size)
        sp=QDoubleSpinBox(); sp.setRange(0,100000); sp.setDecimals(0); sp.setValue(500); sp.setSuffix(' MB'); sp.setSingleStep(100); row.addWidget(sp)
        row.addSpacing(16)
        cb_date=QCheckBox('只刪開播日期在'); row.addWidget(cb_date)
        de=QDateEdit(QDate.currentDate().addDays(-7)); de.setCalendarPopup(True); de.setDisplayFormat('yyyy-MM-dd'); row.addWidget(de)
        row.addWidget(QLabel('以前（不含當天）'))
        row.addSpacing(16)
        q=QLineEdit(); q.setPlaceholderText('只看某位主播（暱稱／帳號）'); row.addWidget(q,1)
        v.addLayout(row)
        total=QLabel(''); total.setObjectName('section_title'); v.addWidget(total)
        tree=QTreeWidget(); tree.setHeaderLabels(['刪除','場次','主播','開播','類型','大小','檔案']); tree.setRootIsDecorated(False); tree.setAlternatingRowColors(True); tree.setSortingEnabled(True)
        for c,wd in enumerate([50,70,190,140,70,90,420]): tree.setColumnWidth(c,wd)
        v.addWidget(tree,1)
        brow=QHBoxLayout()
        ba=QPushButton('全選'); bn=QPushButton('全不選'); brow.addWidget(ba); brow.addWidget(bn); brow.addStretch()
        close=QPushButton('關閉'); brow.addWidget(close)
        dele=QPushButton('🗑 刪除勾選的檔案'); dele.setStyleSheet('QPushButton{background:#c62845;color:#fff;border:0;border-radius:8px;padding:7px 14px;font-weight:800;}'); brow.addWidget(dele)
        v.addLayout(brow)
        state={'rows':[]}
        def fmt_gb(b): return f'{b/1e9:,.2f} GB' if b>=1e8 else f'{b/1e6:,.0f} MB'
        def recount():
            n=0; b=0
            for i in range(tree.topLevelItemCount()):
                it=tree.topLevelItem(i)
                if it.checkState(0)==Qt.Checked: n+=1; b+=int(it.data(5,Qt.UserRole) or 0)
            allb=sum(int(tree.topLevelItem(i).data(5,Qt.UserRole) or 0) for i in range(tree.topLevelItemCount()))
            total.setText(f'預覽：勾選 {n} 個檔案，會刪掉 {fmt_gb(b)}（符合條件共 {tree.topLevelItemCount()} 個、{fmt_gb(allb)}）')
            dele.setEnabled(n>0)
        def rebuild():
            tree.blockSignals(True); tree.setSortingEnabled(False); tree.clear()
            limit=sp.value()*1e6 if cb_size.isChecked() else -1
            before=datetime(de.date().year(),de.date().month(),de.date().day()).timestamp() if cb_date.isChecked() else None
            needle=q.text().strip().casefold()
            try: fvc_=self._hlf_sids_strict()                       # V0.7.42.035 有 ⭐ 收藏的場次：MP4 預設不勾（V0.7.42.040 讀不到收藏紀錄＝全部 MP4 都先不勾）
            except Exception: fvc_=None
            for sid,kind,f,size in sorted(items,key=lambda x:(-start_of(x[0]),x[1])):
                if kind=='mp4' and not cb_mp4.isChecked(): continue
                if kind=='audio' and not cb_aud.isChecked(): continue
                if limit>=0 and size<=limit: continue
                st=start_of(sid)
                if before is not None and not (st and st<before): continue
                u=sess.get(sid,('',))[0]; name=self.streamer_names.get(u,u)
                if needle and needle not in name.casefold() and needle not in u.casefold(): continue
                it=QTreeWidgetItem(['',f'{sid:05d}',f'{name} @{u}' if u else '',datetime.fromtimestamp(st).strftime('%Y-%m-%d %H:%M') if st else '',
                                    'MP4' if kind=='mp4' else f.suffix[1:].upper(),fmt_gb(size),str(f)])
                it.setCheckState(0,Qt.Checked); it.setData(5,Qt.UserRole,int(size)); it.setData(6,Qt.UserRole,str(f))
                if kind=='mp4' and (fvc_ is None or fvc_.get(int(sid))):
                    it.setCheckState(0,Qt.Unchecked); it.setData(7,Qt.UserRole,True)
                    it.setText(2,it.text(2)+(f'  ⭐收藏 {fvc_[int(sid)]} 段' if fvc_ is not None else '  （收藏紀錄讀不到，先不勾）')); it.setToolTip(2,'這場可能有 ⭐ 收藏的片段，預設不刪；「全選」也不會勾；真的要刪就自己勾')
                tree.addTopLevelItem(it)
            tree.setSortingEnabled(True); tree.blockSignals(False); recount()
        for w in (cb_mp4,cb_aud,cb_size,cb_date): w.toggled.connect(lambda _=None: rebuild())
        sp.valueChanged.connect(lambda _=None: rebuild()); de.dateChanged.connect(lambda _=None: rebuild()); q.textChanged.connect(lambda _=None: rebuild())
        tree.itemChanged.connect(lambda *_: recount())
        def set_all(c):
            tree.blockSignals(True)
            for i in range(tree.topLevelItemCount()):
                it_=tree.topLevelItem(i)
                if c and it_.data(7,Qt.UserRole): continue                   # V0.7.42.040 有收藏的「全選」不勾
                it_.setCheckState(0,Qt.Checked if c else Qt.Unchecked)
            tree.blockSignals(False); recount()
        ba.clicked.connect(lambda: set_all(True)); bn.clicked.connect(lambda: set_all(False)); close.clicked.connect(dlg.reject)
        def do_delete():
            paths=[(tree.topLevelItem(i).data(6,Qt.UserRole),int(tree.topLevelItem(i).data(5,Qt.UserRole) or 0)) for i in range(tree.topLevelItemCount()) if tree.topLevelItem(i).checkState(0)==Qt.Checked]
            if not paths: return
            gb=fmt_gb(sum(b for _p,b in paths)); title='刪除影片／錄音檔'
            steps=[(f'要刪除 {len(paths)} 個檔案，共 {gb}？\n\n刪掉後無法復原（不會進資源回收筒）。歷史文字紀錄會保留。',('del','cancel')),
                   (f'第二次確認：真的要刪除這 {len(paths)} 個檔案（{gb}）嗎？',('cancel','del')),
                   (f'最後確認：按下「確定刪除」就會立刻刪除 {gb}。',('cancel','del','keep'))]
            for msg,order in steps:
                if not self._confirm_delete_step(title,msg,order): self.statusBar().showMessage('已取消，沒有刪除任何檔案'); return
            ok=0; freed=0; fails=[]
            busy={str(Path(r.get('flv',''))) for r in list(getattr(self,'video_recorders',{}).values())}
            try:
                if self.history_player.source().isLocalFile():
                    playing=str(Path(self.history_player.source().toLocalFile()))
                    if any(str(Path(p))==playing for p,_b in paths): self.history_player.stop(); self.history_player.setSource(QUrl())
            except Exception: pass
            for p,b in paths:
                try: Path(p).unlink(); ok+=1; freed+=b
                except Exception as ex: fails.append(f'{Path(p).name}：{ex}')
            try: (LOG_DIR/'media_cleanup_log.txt').open('a',encoding='utf-8').write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] 刪除 {ok} 個（{fmt_gb(freed)}）\n'+''.join(f'  {p}\n' for p,_b in paths))
            except Exception: pass
            self._lib_invalidate()
            QMessageBox.information(dlg,title,f'已刪除 {ok} 個檔案，釋放 {fmt_gb(freed)}。'+('\n\n沒刪掉：\n'+'\n'.join(fails[:15]) if fails else ''))
            nonlocal_items=[x for x in items if str(x[2]) not in {p for p,_b in paths}]
            items[:]=nonlocal_items; rebuild()
        dele.clicked.connect(do_delete)
        rebuild()
        dlg.exec()

    def _apply_profile_changes(self, changes, chosen):
        chosen=set(chosen or []); n=0
        for c in changes:
            u=c['uid']
            if u not in chosen or self._find_stream_item(u) is None: continue
            done=False
            if c.get('new_name'):
                self.streamer_names[u]=c['new_name']; self._nick_pending.discard(u); done=True
            if c.get('new_avatar'):
                try:
                    dest=avatar_dir()/avatar_path(u).name; dest.parent.mkdir(parents=True,exist_ok=True); os.replace(c['new_avatar'],dest); done=True
                except Exception: pass
            n+=1 if done else 0
        if n:
            self.save_streamer_library(); self.update_stream_tab_labels(); self._pending_signature=None; self.update_pending_tiles(); self._write_portable_settings()
            self.rebuild_streamer_manager_page()
        skipped=len(changes)-len([c for c in changes if c['uid'] in chosen])
        self.statusBar().showMessage(f'主播資訊已更新 {n} 位' + (f'，略過 {skipped} 位' if skipped else ''))
        return n

    def _apply_table_layout(self, bundle, spec):
        if not bundle or not isinstance(spec, (dict, list)):
            return
        count=bundle.view.model().columnCount(); header=bundle.view.horizontalHeader()
        if isinstance(spec, list):
            widths=spec; order=None; hidden=[]; row_height=None
        else:
            widths=spec.get('widths', []); order=spec.get('order'); hidden=spec.get('hidden', []); row_height=spec.get('row_height')
        if isinstance(widths, list) and len(widths)!=count:
            return  # saved layout belongs to an older column set (e.g. 即時點讚 3 -> 2 columns): keep defaults
        for i,w in enumerate(widths):
            if i < count:
                try: bundle.view.setColumnWidth(i,max(45,int(w)))
                except Exception: pass
        if isinstance(order, list) and len(order)==count:
            try:
                for target, logical in enumerate(order):
                    logical=int(logical)
                    if 0 <= logical < count:
                        current=header.visualIndex(logical)
                        if current >= 0 and current != target:
                            header.moveSection(current,target)
            except Exception: pass
        for i,h in enumerate(hidden if isinstance(hidden,list) else []):
            if i < count:
                try: header.setSectionHidden(i,bool(h))
                except Exception: pass
        # V0.5.04 the gifters 🔍 column moved into the right-click menu: always hidden
        if hasattr(self, 'gifter_table') and bundle is self.gifter_table:
            try: header.setSectionHidden(0, True)
            except Exception: pass
        if row_height is not None:
            try:
                rh=max(16,int(row_height)); bundle.view.verticalHeader().setDefaultSectionSize(rh); bundle.view.verticalHeader().setMinimumSectionSize(min(rh,22))
            except Exception: pass

    def _load_table_column_widths(self):
        try:
            raw=self.ui_settings.value('table_columns_v0424','',type=str) or ''
            if not raw: return
            d=json.loads(raw)
            for key,bundle in self._table_bundles().items():
                self._apply_table_layout(bundle,d.get(key,[]))
        except Exception:
            pass

    def _video_start(self, username, session_id, live_start, resume_dir):
        if not session_id or not self.cfg('rec.video'): return
        try:                                                                    # TK_V0.8.18.001 C 槽守門員停掉的「那一場」：C 還緊就先不接著錄（新的一場照常）
            x_ = self._cg2_state()['stopped'].get(username)
            if x_ and int(x_.get('sid') or 0) == int(session_id) and self._cg2_level() >= 1 and resume_dir is None: return
        except Exception: pass
        if self.cfg('rec.video_priority_only') and username not in self.priority_streamers and not self._is_g(username): return   # TK_V0.9.53 G 級要錄畫面才截得到 60 張
        if username in getattr(self,'novideo_streamers',()) and not self.cfg('rec.nv_flv') and not self._is_g(username):     # V0.6.59 只錄聲音的主播：不錄 MP4（M4A 照錄）；V0.6.75 預設照錄畫面，下播只留 20 張圖
            self._experiment_status(f'@{username}：設定為只錄聲音，這場不錄影片（M4A 照錄）'); return
        recs=self.video_recorders; part=1; base_dir=None
        old=recs.get(username)
        if old:
            p=old.get('process'); alive=p is not None and p.poll() is None
            same=int(old.get('session_id') or 0)==int(session_id)
            if same and alive: return
            if same: part=int(old.get('part',1))+1; base_dir=Path(old['dir']); self._video_stop(username,'PART_DONE')
            else: self._video_stop(username,'ENDED')
        ff=self._experiment_ffmpeg()
        e=self.engines.get(username); info=getattr(getattr(e,'client',None),'room_info',None) if e else None
        q,url=pick_video_url(stream_variants(info),str(self.cfg('rec.video_quality')))
        if not ff or not url:
            self._experiment_status(f'@{username}：拿不到影片串流網址，這場不錄影（音訊照錄）'); return
        if base_dir is None and resume_dir:                        # TK_V0.8.18.005 守門員停過的：接著錄進同一個資料夾
            try:
                rd_=Path(resume_dir)
                if rd_.exists(): base_dir=rd_
            except Exception: pass
        root=self.video_root()
        if base_dir is None and self._ssd_root():                 # V0.5.76 record on the SSD, convert there, then one move to the HDD
            if self._ssd_ok() and self._cg2_level() < 2: root=self._ssd_root()
            else: self._experiment_status(f'SSD 剩 {self._ssd_free()/1024**3:,.0f} GB（低於設定或 C 槽守門員第 2 級以上），@{username} 這場直接錄在影片庫硬碟')
        try:
            root.mkdir(parents=True,exist_ok=True)
            free_gb=shutil.disk_usage(str(root)).free/1024**3
        except Exception as ex:
            self._experiment_status(f'影片資料夾無法使用：{root}（{ex}）'); return
        if free_gb<float(self.cfg('rec.video_min_free')):
            self._experiment_status(f'@{username}：影片硬碟剩 {free_gb:,.0f} GB，低於設定的 {self.cfg("rec.video_min_free")} GB，這場不錄影'); return
        if base_dir is None:
            stamp=datetime.fromtimestamp(live_start or time.time()).strftime('%Y%m%d-%H%M%S')
            base_dir=root/username/f'session_{int(session_id)}_{username}_{stamp}'
        base_dir.mkdir(parents=True,exist_ok=True)
        # V0.4.96 same session folder already used (program restarted mid-live): never overwrite, continue numbering
        try:
            with _META_LOCK:
                mp=session_meta_path(base_dir); used=json.loads(mp.read_text(encoding='utf-8')).get('parts',[]) if mp.exists() else []
            if used: part=max(part,max(int(x.get('part',0)) for x in used)+1)
        except Exception: pass
        while (base_dir/(f'{base_dir.name}.flv' if part==1 else f'{base_dir.name}_p{part}.flv')).exists(): part+=1
        flv=base_dir/(f'{base_dir.name}.flv' if part==1 else f'{base_dir.name}_p{part}.flv')
        cmd=[ff,'-hide_banner','-loglevel','error','-nostdin','-reconnect','1','-reconnect_streamed','1','-reconnect_delay_max',str(int(self.cfg('rec.reconnect'))),
             '-i',url,'-map','0:v:0?','-map','0:a:0?','-c','copy','-f','flv',str(flv)]
        try:
            proc=subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,stdin=subprocess.DEVNULL,**self._experiment_no_window_kwargs())
        except Exception as ex:
            self._experiment_status(f'@{username}：錄影啟動失敗：{ex}'); return
        now=time.time()
        rec={'username':username,'session_id':int(session_id),'live_start':float(live_start or now),'dir':base_dir,'flv':flv,'process':proc,
             'started_epoch':now,'part':part,'quality':q,'scan':{},'speed':0.0,'res':None,'res_list':[]}
        recs[username]=rec
        _rl_burst(12, '錄影開始')                                                # TK_V1.0.84 SortCut 先退開
        self._video_meta_update(base_dir,{'username':username,'session_id':int(session_id),'live_start':rec['live_start']},
                                part_entry={'part':part,'file':flv.name,'source':flv.name,'start_epoch':now,'quality':q,'status':'RECORDING'})
        self._experiment_status(f'@{username}：錄影開始（{dict(VIDEO_QUALITIES).get(q,q)}）· Session {int(session_id):05d}' + (f' · 第 {part} 段' if part>1 else ''))

    def _video_start_for_live_rooms(self):
        """Recording turned on while rooms are already live: start them now instead of at the next live."""
        if not self.cfg('rec.video'): return
        for u,e in list(self.engines.items()):
            try:
                if self.engine_status.get(u)=='LIVE' and getattr(e,'session_id',None) and u not in self.video_recorders:
                    self._video_start(u,e.session_id,getattr(e,'live_start',None) or time.time())
            except Exception: pass

    def _video_stop(self, username, status):
        """Stop the FFmpeg recorder. PART_DONE (reconnect inside the same live) keeps the FLV for later;
        every other stop finishes the session: all FLV parts are merged into one MP4."""
        recs=getattr(self,'video_recorders',{})
        targets=list(recs.items()) if username is None else [(username,recs.get(username))]
        for u,rec in targets:
            if not rec: continue
            recs.pop(u,None)
            def worker(rec=rec, status=status):
                p=rec.get('process'); end=time.time()
                if p:
                    try: p.terminate()
                    except Exception: pass
                    try: p.wait(timeout=8)
                    except Exception:
                        try: p.kill()
                        except Exception: pass
                flv=Path(rec['flv'])
                self._video_meta_update(rec['dir'],part_entry={'part':rec['part'],'end_epoch':end,'status':'FLV' if flv.exists() and flv.stat().st_size>0 else 'EMPTY','stop':status,
                                                              'size_bytes':flv.stat().st_size if flv.exists() else 0,
                                                              'resolutions':[f'{w}x{h}' for w,h in rec.get('res_list') or []]})
                if status!='PART_DONE':
                    try: self._beta_release(rec['dir'])
                    except Exception: pass
                    try: self._wl_release(rec['dir'])                     # V0.5.60 phone live picture lets go of the FLV
                    except Exception: pass
                    time.sleep(1.0)
                    if self._nv_flv_finish(rec['dir']): return                # V0.6.75 只錄聲音：FLV 直接截 20 張後刪掉，不轉 MP4
                    if not self._is_ssd_path(rec['dir']) and self._ssd_root():      # V0.5.76 recorded on the HDD (older version / SSD full): convert it on the SSD too
                        self._flv_job(str(rec['dir']),state='queued',pct=0,msg=''); _HddLane.get().put('fetch',str(rec['dir']))
                    else: self._video_finalize(rec['dir'])
            threading.Thread(target=worker,daemon=True).start()

    def _video_encoder(self, ff):
        pref=str(self.cfg('rec.video_encoder') or 'auto')
        app_=QApplication.instance(); cache=getattr(app_,'_tlm_enc_ok',None) if app_ is not None else None      # V0.7.23 放在 QApplication：熱更新前後共用
        if cache is None:
            cache=self.__dict__.setdefault('_enc_ok',{})
            try: setattr(app_,'_tlm_enc_ok',cache)
            except Exception: pass
        order=['h264_nvenc','h264_qsv','h264_amf'] if pref=='auto' else [pref]
        for enc in order:
            if enc=='libx264': return enc
            if enc not in cache:
                try:
                    r=subprocess.run([ff,'-hide_banner','-loglevel','error','-nostdin','-f','lavfi','-i','color=c=black:s=640x360:d=0.3','-c:v',enc,'-f','null','-'],
                                     stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30,**_no_window_kwargs())
                    cache[enc]=r.returncode==0
                except Exception: cache[enc]=False
            if cache[enc]: return enc
            if enc=='h264_nvenc':                                          # V0.8.06 主 FFmpeg 不行：試舊版 FFmpeg（ffmpeg_gpu 資料夾）
                alt=self._ff_gpu()
                if alt and cache.get('nvenc_alt_ff')!=alt:
                    try:
                        r=subprocess.run([alt,'-hide_banner','-loglevel','error','-nostdin','-f','lavfi','-i','color=c=black:s=640x360:d=0.3','-c:v','h264_nvenc','-f','null','-'],
                                         stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30,**_no_window_kwargs())
                        cache['nvenc_alt']=r.returncode==0
                    except Exception: cache['nvenc_alt']=False
                    cache['nvenc_alt_ff']=alt
                if alt and cache.get('nvenc_alt'): return enc
        return 'libx264'

    def _video_finalize(self, folder, adopt, front):
        """Runs on a worker thread; one merge at a time so recording keeps the CPU.
        adopt=True (V0.6.63): take over a folder an older version queued before the hot update (it is already in the list)."""
        folder=Path(folder)
        busy=self.__dict__.setdefault('_video_finalizing',set())
        if str(folder) in busy: return
        if not adopt and self._nv_flv_finish(folder): return      # V0.6.75 只錄聲音（開程式時接手的 FLV 也一樣）：直接截圖，不排隊轉 MP4
        busy.add(str(folder)); token='merge#'+str(folder); self.experiment_audio_conversions.add(token)
        q=_merge_queue(); q.setdefault('alive',{})[str(folder)]=time.time()      # V0.6.63 heartbeat first, so it is never taken for an old waiter
        if not adopt:
            if front: q['waiting'].insert(0, str(folder))  # V1.1.41 快的那條發現要重新壓縮：排在慢的那條下一部
            else: q['waiting'].append(str(folder))      # V0.5.23 visible queue: first come, first converted
        requeue = False
        _MQ_MINE.add(str(folder))                           # V0.8.07 這一版自己排的（強制套用時不用接手）
        try:
            if len(q['waiting'])>1 or q['active']:
                self._experiment_status(f'影片排隊轉檔：{folder.name}（前面還有 {len(q["waiting"])-1+(1 if q["active"] else 0)} 部）')
            with _MergeTurn(folder):                                # V0.6.63 優先順序：使用者點選的先轉，其餘先來先轉
                if adopt and str(folder) not in q['waiting']: return    # the old thread got it first: it converts it
                if getattr(QApplication.instance(), '_tlm_prep_rs', False): return   # TK_V0.9.49 準備重開中：排隊的先不開始（FLV 留著，重開後接著轉）
                _mq_take(q, folder)
                try:
                    ls = q.get('last_start') or {}
                    if ls.get('name') == folder.name: self._wd_log(f'轉檔開始：{folder.name}' + ('（⬆ 插隊）' if ls.get('prio') else '（照順序）'))
                except Exception: pass
                ak,ck=_mq_keys(folder)     # V0.7.42.050 I 槽那條另外記；V1.1.41 四條各自記
                q[ak]=str(folder)
                on_ssd=self._is_ssd_path(folder); fe=self._fetched_info(folder) if on_ssd else None
                jkey=(fe or {}).get('origin') or str(folder)
                if jkey in _flv_jobs(): self._flv_job(jkey,state='convert',ssd=str(folder),msg='')
                _io_background(True)                                   # V0.5.53 FLV scan / cleanup: low disk priority
                res=None
                try: res=None if self._flv_cancelled(folder) else self._video_finalize_sync(folder)
                finally:
                    q[ak]=None; q[ck]=None; _io_background(False)
                if res=='to_enc':                                      # V1.1.41 讓出來：等鎖放掉後排到慢的那條
                    requeue=True
                    if jkey in _flv_jobs(): self._flv_job(jkey,state='queued',msg='要重新壓縮，排到慢的那條')
                    raise _MqRequeue()
                if not on_ssd and jkey in _flv_jobs():
                    ok=not any(f.stat().st_size>0 for f in folder.glob('*.flv'))
                    self._flv_job(jkey,state='done' if ok else 'failed',msg='' if ok else '轉檔沒有成功，FLV 保留')
                if on_ssd and res not in ('busy','nv') and str(folder) not in self._active_rec_dirs():
                    _HddLane.get().put('publish',str(folder))      # V0.5.76 SSD -> video library on the HDD
        except _MqRequeue: pass
        except Exception as ex:
            try: self._experiment_status(f'影片合併失敗：{folder.name}（{ex}）')
            except Exception: pass
        finally:
            busy.discard(str(folder)); self.experiment_audio_conversions.discard(token)
            _mq_take(q, folder)
            try: (q.get('alive') or {}).pop(str(folder), None)
            except Exception: pass
        if requeue:
            try: self._wd_log(f'轉檔：{folder.name} 要重新壓縮 → 讓出快的那條，排到慢的那條下一部')
            except Exception: pass
            self._video_finalize(folder, front=True)

    def _video_finalize_sync(self, folder):
        ff=self._experiment_ffmpeg()
        if not ff: return
        active={str(Path(r.get('flv',''))) for r in list(getattr(self,'video_recorders',{}).values())}
        rename_legacy_flv(folder,{str(Path(r.get('dir',''))) for r in list(getattr(self,'video_recorders',{}).values())})
        with _META_LOCK:
            mp=session_meta_path(folder)
            try: meta=json.loads(mp.read_text(encoding='utf-8')) if mp.exists() else {}
            except Exception: meta={}
        user=str(meta.get('username') or folder.parent.name)
        # FLV files of this folder, in part order, mapped to their metadata part
        items=[]; seen=set()
        for x in sorted(meta.get('parts',[]),key=lambda x:int(x.get('part',0))):
            n=int(x.get('part',0) or 0)
            for cand in (x.get('source'),f'{folder.name}.flv' if n==1 else f'{folder.name}_p{n}.flv'):
                f=folder/str(cand or '')
                if cand and f.suffix.lower()=='.flv' and f.exists() and str(f) not in seen:
                    items.append((f,x)); seen.add(str(f)); break
        for f in sorted(folder.glob('*.flv')):
            if str(f) not in seen: items.append((f,None)); seen.add(str(f))
        items=[(f,x) for f,x in items if str(f) not in active]
        scans=[]
        for f,x in items:
            st=flv_scan(f)
            if st.get('vh'): scans.append((f,x,st))
        if not scans: return
        work=folder/'_merge_work'
        try: newest=max([x.stat().st_mtime for x in list(work.glob('*'))+list(folder.glob('*.mp4.part'))]+[0])
        except Exception: newest=0
        if time.time()-newest<600: return 'busy'       # another window (before a hot update) is still merging this folder
        shutil.rmtree(work,ignore_errors=True); work.mkdir(exist_ok=True)
        for leftover in folder.glob('*.mp4.part'):
            try: leftover.unlink()
            except Exception: pass
        out=folder/f'{folder.name}.mp4'; k=2
        while out.exists(): out=folder/f'{folder.name}_{k}.mp4'; k+=1
        tmp_out=out.with_name(out.name+'.part')
        # V0.5.72 the data drive is a separate (hard) disk: build the MP4 on the program's SSD and copy it over once,
        # in one straight pass. The HDD then only reads the FLV once and writes the MP4 once (about half the work, no seeking back and forth).
        try:
            need=sum(f.stat().st_size for f,_,_ in scans)
            ssd=Path(PACKAGE_ROOT)/'_merge_tmp'
            if not self._is_ovf_path(folder) and Path(PACKAGE_ROOT).drive.upper()!=Path(folder).drive.upper() and shutil.disk_usage(str(Path(PACKAGE_ROOT))).free>need*2.5+20e9:
                ssd.mkdir(exist_ok=True)
                for old in ssd.glob('*.part'):
                    try:
                        if time.time()-old.stat().st_mtime>6*3600: old.unlink()
                    except Exception: pass
                tmp_out=ssd/f'{folder.name}_{out.name}.part'
        except Exception: pass
        mode=plan_video_merge([s for _,_,s in scans])
        try: _mq_cls_set(folder, mode)                          # V1.1.41 記下來（排隊分組用）
        except Exception: pass
        fast_slot = _mq_slot(folder) in ('main','M2') and _mq_split_on()
        if mode=='encode' and fast_slot: return 'to_enc'        # V1.1.41 快的那條遇到要重新壓縮的：讓出來
        try:                                                     # V0.5.63 progress / estimate for the phone
            _merge_queue()[_mq_keys(folder)[1]]={'folder':str(folder),'user':user,'slot':_mq_slot(folder),'tid':threading.get_ident(),'bytes':sum(f.stat().st_size for f,_,_ in scans),'out':str(tmp_out),'t0':time.time(),'mode':mode}
        except Exception: pass
        # largest picture size among every format that appeared
        dims=[]
        for f,x,st in scans:
            for vh in st['vh']:
                w,h,_c=flv_header_dims(ff,f,st,vh)
                if w and h: dims.append((w,h))
        tw,th=max(dims,key=lambda d:d[0]*d[1]) if dims else (0,0)
        tw-=tw%2; th-=th%2
        self._experiment_status(f'@{user}：影片整理中（{len(scans)} 個 FLV → 1 個 MP4，' + {'copy':'直接複製','audio':'複製畫面、重整聲音','encode':f'畫面大小有變動，統一成 {tw}x{th} 重新壓縮'}[mode] + '）')
        durs=[]; ok=False; err=''
        flags=['-fflags','+genpts+discardcorrupt','-err_detect','ignore_err']
        on_ssd=self._is_ssd_path(folder)
        def run(cmd, timeout=6*3600):
            if self._flv_cancelled(folder): raise RuntimeError('已取消')        # V0.5.77 no fall-back re-encode after a cancel
            r=_run_low_io(cmd,timeout=timeout,stderr=subprocess.PIPE,governed=not (on_ssd or self._is_ovf_path(folder)),**_no_window_kwargs(idle=True))     # V0.5.53 lowest disk priority; V0.5.76 SSD work never waits for the HDD
            return r.returncode, (r.stderr or b'').decode('utf-8','ignore')[-400:]
        def concat(files, extra):
            lst=work/'list.txt'
            lst.write_text(''.join("file '"+Path(f).resolve().as_posix().replace("'","'\\''")+"'\n" for f in files),encoding='utf-8')
            return run([ff,'-y','-hide_banner','-loglevel','error','-nostdin']+flags+['-f','concat','-safe','0','-i',str(lst),'-map','0:v:0','-map','0:a:0?']+extra+['-movflags','+faststart','-f','mp4',str(tmp_out)])
        try:
            if mode in ('copy','audio'):
                rc,err=concat([f for f,_,_ in scans],['-c:v','copy']+(['-c:a','copy'] if mode=='copy' else ['-c:a','aac','-b:a','160k','-ar','48000','-ac','2']))
                durs=[flv_duration(st) for _,_,st in scans]; ok=rc==0
                if not ok and fast_slot: raise _MqRequeue()   # V1.1.41 直接合併不行、要重新壓縮：讓到慢的那條
                if not ok: mode='encode'                      # copy refused -> fall back to a clean re-encode
            if mode=='encode':
                if not (tw and th):
                    w,h,_c,_d=ffmpeg_info(ff,scans[0][0]); tw,th=w-w%2,h-h%2
                vf=f'scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2,setsar=1' if tw and th else 'setsar=1'
                enc=self._lane_encoder(ff, folder); pieces=[]; durs=[]      # V0.8.07 每條可以各自選顯示卡／CPU
                ck_=_merge_queue().get(_mq_keys(folder)[1]) or {}
                prog=work/'progress.txt'                                    # V0.8.10 真實進度：FFmpeg 每 0.5 秒寫一次已經轉到第幾秒
                try:
                    ck_['dur_total']=sum(max(0.0,flv_duration(st_)) for _f,_x,st_ in scans); ck_['dur_done']=0.0; ck_['prog']=str(prog)
                    ck_['enc']=('h264_nvenc' if enc=='h264_nvenc' else 'libx264')
                except Exception: pass
                for i,(f,x,st) in enumerate(scans):
                    piece=work/f'piece_{i:03d}.mp4'
                    def encode(enc, legacy=False, nohw=False):
                        hw=['-hwaccel','cuda'] if (enc=='h264_nvenc' or _gpu_dec_ok()) and not nohw else []   # V0.7.42.051／V0.8.05 NVIDIA：解碼交給顯示卡（就算壓縮用 CPU 也一樣）
                        fx=ff
                        if enc=='h264_nvenc' and not (getattr(QApplication.instance(),'_tlm_enc_ok',None) or {}).get('h264_nvenc') and self._ff_gpu(): fx=self._ff_gpu()   # V0.8.06 用舊版 FFmpeg 做顯示卡壓縮
                        src=[fx,'-y','-hide_banner','-loglevel','error','-nostdin']+flags+hw+['-threads','2','-i',str(f)]
                        if st.get('has_audio'): amap=['-map','0:a:0']
                        else: src+=['-f','lavfi','-i','anullsrc=r=48000:cl=stereo']; amap=['-map','1:a:0','-shortest']
                        ea=['-c:v','h264_nvenc','-preset','fast','-rc','vbr','-cq','23','-b:v','0','-pix_fmt','yuv420p'] if legacy else self._video_encoder_args(enc)   # 舊的 FFmpeg／驅動不認得 p4
                        if enc=='libx264' and self.cfg('rec.catchup'): ea=[x if x!='veryfast' else 'superfast' for x in ea]       # V0.8.05 清倉模式：CPU 壓縮快一點（檔案稍大）
                        try: prog.unlink()
                        except Exception: pass
                        return run(src+['-map','0:v:0']+amap+['-vf',vf]+ea+['-c:a','aac','-b:a','160k','-ar','48000','-ac','2','-progress',str(prog),'-nostats','-f','mp4',str(piece)])
                    used=enc; rc,err=encode(enc)
                    if rc!=0 and enc=='h264_nvenc': used='h264_nvenc(舊參數)'; rc,err=encode(enc, True)
                    if rc!=0 and enc!='libx264':
                        try: self._wd_log(f'轉檔重新壓縮：{folder.name} 顯示卡（{enc}）失敗，改用 CPU：{(err or "").strip()[:160]}')
                        except Exception: pass
                        used='libx264（CPU）'; rc,err=encode('libx264')
                        if rc!=0 and _gpu_dec_ok(): rc,err=encode('libx264', nohw=True)       # 顯示卡解碼也出問題：全部用 CPU 再試
                    if rc!=0 and enc=='libx264' and _gpu_dec_ok(): rc,err=encode('libx264', nohw=True)
                    if used.startswith('libx264') and _gpu_dec_ok(): used='libx264（CPU 壓縮＋顯示卡解碼）'
                    if i==0:
                        try: self._wd_log(f'轉檔重新壓縮：{folder.name} 用 {used}' + ('（顯示卡解碼＋壓縮）' if used.startswith('h264_nvenc') else ''))
                        except Exception: pass
                        try: (_merge_queue().get(_mq_keys(folder)[1]) or {})['enc']=used
                        except Exception: pass
                    if rc!=0 or not piece.exists(): raise RuntimeError(err or 'encode failed')
                    pieces.append(piece); durs.append(ffmpeg_info(ff,piece)[3] or flv_duration(st))
                    try: ck_['dur_done']=float(ck_.get('dur_done') or 0)+max(0.0,flv_duration(st))
                    except Exception: pass
                rc,err=concat(pieces,['-c','copy']); ok=rc==0
            if ok:
                got=ffmpeg_info(ff,tmp_out)[3]; want=sum(durs)
                ok=tmp_out.exists() and tmp_out.stat().st_size>0 and (want<20 or got>=want*0.9)
                if not ok: err=f'長度不足（{got:.0f}/{want:.0f} 秒）'
        except _MqRequeue:
            try: tmp_out.unlink()
            except Exception: pass
            shutil.rmtree(work,ignore_errors=True)
            try: _mq_cls_set(folder, 'encode')
            except Exception: pass
            return 'to_enc'
        except Exception as ex:
            ok=False; err=str(ex)
        if not ok:
            try: tmp_out.unlink()
            except Exception: pass
            shutil.rmtree(work,ignore_errors=True)
            self._experiment_status(f'@{user}：MP4 合併沒有成功，FLV 保留（{err.strip()[:120]}）'); return
        try:
            if tmp_out.parent==out.parent: os.replace(tmp_out,out)
            else:                                                 # V0.5.72 SSD -> data drive, one sequential copy, checked
                self._experiment_status(f'@{user}：MP4 做好了，複製回資料硬碟…')
                _thr_copy(tmp_out,out); tmp_out.unlink()      # V0.6.33 只用穩定限速（不再忙就停）
        except Exception as ex:
            try: out.with_name(out.name+'.copying').unlink()
            except Exception: pass
            self._experiment_status(f'@{user}：MP4 複製回資料硬碟失敗，FLV 保留（{ex}）'); return
        shutil.rmtree(work,ignore_errors=True)
        try:                                                     # V0.5.63 remember how fast this computer converts (estimates)
            c=_merge_queue().get(_mq_keys(folder)[1]) or {}
            if c.get('t0'):
                with open(_merge_speed_log(),'a',encoding='utf-8') as fh:
                    fh.write(json.dumps({'t':round(time.time()),'bytes':int(c.get('bytes') or 0),'secs':round(time.time()-float(c['t0']),1),'mode':mode,'files':len(scans),'user':user,'ssd':1 if on_ssd else 0,'enc':str(c.get('enc') or ''),'dur':round(float(c.get('dur') or 0)),**({'dims':sorted({f'{w_}x{h_}' for w_,h_ in dims})[:6],'vh':len({bytes(x_['data']) for _f,_x,st_ in scans for x_ in st_.get('vh',[])})} if mode=='encode' else {})},ensure_ascii=False)+'\n')   # V1.2.25 重新壓縮的原因：畫面大小真的有變（dims 不只一種），還是只有標頭內容不同（vh 多個、dims 一種）   # V1.2.16 記用哪個壓縮器（enc）、影片長度（dur）：LOG 看得出顯示卡還是 CPU
                try:                                             # TK_V0.8.34.019 只留最近 500 筆（以前只增不減）
                    lp_=_merge_speed_log()
                    if lp_.stat().st_size>400_000:
                        L_=lp_.read_text(encoding='utf-8').splitlines()[-500:]; tp_=lp_.with_suffix('.tmp'); tp_.write_text('\n'.join(L_)+'\n',encoding='utf-8'); os.replace(tp_,lp_)
                except Exception: pass
        except Exception: pass
        ow,oh,_c,_d=ffmpeg_info(ff,out)
        upd=[]; off=0.0
        for (f,x,st),d in zip(scans,durs):
            if x is not None:
                upd.append({'part':int(x.get('part',0)),'file':out.name,'offset':round(off,3),'status':'READY','merged':mode,'resolution':f'{ow}x{oh}' if ow else ''})
            off+=float(d or 0)
        self._video_meta_update(folder,{'merged_file':out.name,'merge_mode':mode},parts_update=upd)
        if not bool(self.cfg('rec.video_keep_flv')):
            for f,_,_ in scans:
                try: f.unlink()
                except Exception: pass
        self._experiment_status(f'@{user}：MP4 已保存 · {out.name}' + (f' · {ow}x{oh}' if ow else '') + (f'（合併 {len(scans)} 段）' if len(scans)>1 else ''))
        if self._nv_after_mp4(folder): return 'nv'                         # V0.6.75 只錄聲音：MP4 截 20 張後刪掉，不搬硬碟
        if not on_ssd: self._lib_auto_publish_later(folder,'video')          # V0.5.34 -> 暱稱_開播時間.mp4 in TikLiveMonitor_Video (SSD: after the move)

    def _video_recover_unmerged(self):
        """Startup: sessions that ended while the program was closed still have FLV files -> merge them now.
        V0.5.76: only the SSD work folder is finished automatically; old FLVs on the HDD wait in 「FLV 待處理」
        (unless 設定 → 錄音 →「開程式時自動轉以前留下的 FLV」 is on)."""
        try: self._ssd_recover()
        except Exception: self._ui_error('ssd recover')
        if not self.cfg('rec.auto_old_flv'): return
        def worker():
            active={str(Path(r.get('dir',''))) for r in list(getattr(self,'video_recorders',{}).values())}
            for root in [r for r in self._video_roots() if not self._is_ssd_path(r)]:
                if not root.exists(): continue
                for d in root.glob('*/session_*'):
                    if d.is_dir() and str(d) not in active and any(d.glob('*.flv')):
                        active={str(Path(r.get('dir',''))) for r in list(getattr(self,'video_recorders',{}).values())}
                        if str(d) not in active: self._video_finalize(d)
        threading.Thread(target=worker,daemon=True).start()

    def _video_scan_tick(self, rec):
        """Read the new part of the growing FLV; a new video sequence header = new picture format -> look up its size."""
        st=rec.setdefault('scan',{}); n=len(st.get('vh',[]))
        flv_scan(rec['flv'],st,max_bytes=16*1024*1024)
        new=st.get('vh',[])[n:]
        if not new: return
        ff=self._experiment_ffmpeg()
        if not ff: return
        def worker(new=new, rec=rec, st=st):
            for vh in new:
                w,h,_c=flv_header_dims(ff,rec['flv'],st,vh)
                if w and h:
                    rec['res']=(w,h)
                    if (w,h) not in rec.setdefault('res_list',[]): rec['res_list'].append((w,h))
        threading.Thread(target=worker,daemon=True).start()

    def _video_watchdog(self, u, rec, now):
        """FFmpeg died while the room is still live (CDN hiccup, PK switch): continue with the next part."""
        p=rec.get('process')
        if p is None or p.poll() is None or self.engine_status.get(u)!='LIVE': return
        e=self.engines.get(u); sid=getattr(e,'session_id',None) if e else None
        if not sid or int(sid)!=int(rec.get('session_id') or 0): return
        wait=30 if (rec.get('_sz') or (0,0))[1]>100*1024 else 120
        if now-float(rec.get('started_epoch') or now)<wait or now-float(rec.get('_restart_at',0) or 0)<wait: return
        rec['_restart_at']=now
        self._experiment_status(f'@{u}：影片串流中斷，自動接著錄下一段（下播後會合併成一個 MP4）')
        self._video_start(u,sid,getattr(e,'live_start',None) or rec.get('live_start'))

    def _settings_network(self, v):
        box=QFrame(); box.setObjectName('panel'); bl=QVBoxLayout(box); bl.setContentsMargins(10,8,10,8); bl.setSpacing(5)
        t=QLabel('流量統計'); t.setStyleSheet('font-weight:700;'); bl.addWidget(t)
        g=QGridLayout(); g.setHorizontalSpacing(24); g.setVerticalSpacing(4)
        for c,txt in enumerate(('期間','下載','上傳','其中錄影下載')):
            h=QLabel(txt); h.setObjectName('sub'); g.addWidget(h,0,c,Qt.AlignRight if c else Qt.AlignLeft)
        self._net_stat_cells=[]
        for r in range(8):
            cells=[QLabel('') for _ in range(4)]
            for c,lab in enumerate(cells): g.addWidget(lab,r+1,c,Qt.AlignRight if c else Qt.AlignLeft)
            self._net_stat_cells.append(cells)
        g.setColumnStretch(4,1); bl.addLayout(g)
        hint=QLabel('統計的是整台電腦實體網卡的流量（包含其他程式），程式開著時才會累計；「錄影下載」是錄影檔實際寫入的大小。每天的數字存在 Package\\net_usage.json。')
        hint.setObjectName('sub'); hint.setWordWrap(True); bl.addWidget(hint)
        v.addWidget(box)
        box=QFrame(); box.setObjectName('panel'); bl=QVBoxLayout(box); bl.setContentsMargins(10,8,10,8); bl.setSpacing(5)
        t=QLabel('最近 31 天'); t.setStyleSheet('font-weight:700;'); bl.addWidget(t)
        g=QGridLayout(); g.setHorizontalSpacing(24); g.setVerticalSpacing(2)
        for c,txt in enumerate(('日期','下載','上傳','錄影')):
            h=QLabel(txt); h.setObjectName('sub'); g.addWidget(h,0,c,Qt.AlignRight if c else Qt.AlignLeft)
        self._net_day_cells=[]
        for r in range(31):
            cells=[QLabel('') for _ in range(4)]
            for c,lab in enumerate(cells): g.addWidget(lab,r+1,c,Qt.AlignRight if c else Qt.AlignLeft)
            self._net_day_cells.append(cells)
        g.setColumnStretch(4,1); bl.addLayout(g); v.addWidget(box)
        QTimer.singleShot(0,self._net_refresh_stats)
        self.settings_cats.currentRowChanged.connect(lambda r: r==self._settings_cat_index.get('network') and self._net_refresh_stats())

    def video_parts_for(self, session_id):
        """TK_V0.8.34.022 15 秒快取（回放、網頁、截圖會連續問同一場；每次都要在每個分類資料夾裡找）；檔案不見的會濾掉."""
        C=self.__dict__.setdefault('_vpf_c',{}); k=int(session_id); c=C.get(k)
        if c and time.time()-c[0]<15:
            try: return [dict(x) for x in c[1] if Path(str(x.get('path'))).exists()]
            except Exception: pass
        r=self._video_parts_find(session_id)
        lc_=getattr(self,'_lib_cache',None)
        if not (lc_ and lc_[2]): return r                                       # TK_V0.8.34.026 影片庫索引還沒好／剛改過：不記住
        if len(C)>300: C.clear()
        C[k]=(time.time(),[dict(x) for x in r]); return r

    def _video_parts_find(self, session_id):
        """[{path, start_epoch, end_epoch, offset}] video of a session that still exists on disk.
        offset = where this part starts inside a merged MP4 (0 for separate files)."""
        out=[]
        for root in self._video_roots():
            if not root.exists(): continue
            for d in [x for s_ in self._sid_aliases(session_id) for x in self._sess_dirs(root,s_)]:   # V1.1.25 合併過的場次：舊編號的資料夾也算
                meta=session_meta_path(d)
                try: payload=json.loads(meta.read_text(encoding='utf-8')) if meta.exists() else {}
                except Exception: payload={}
                for x in _plist(payload.get('parts')):
                    if not x.get('start_epoch'): continue
                    for name,off in ((x.get('file'),x.get('offset',0)),(x.get('source'),0)):
                        f=d/str(name or '')
                        if name and f.exists() and f.is_file() and f.stat().st_size>0:
                            out.append({'path':f,'start_epoch':float(x['start_epoch']),'end_epoch':float(x.get('end_epoch') or 0),'offset':float(off or 0)}); break
        try:                                                  # V0.5.34 organized library
            lroot=self._lib_root()
            for _jf,payload in self._lib_index().get(int(session_id),{}).get('video',[]):
                for x in _plist(payload.get('parts')):
                    if not x.get('start_epoch'): continue
                    f=lroot/str(x.get('file') or '')
                    if x.get('file') and f.exists() and f.is_file() and f.stat().st_size>0:
                        out.append({'path':f,'start_epoch':float(x['start_epoch']),'end_epoch':float(x.get('end_epoch') or 0),'offset':float(x.get('offset',0) or 0)})
        except Exception: pass
        out.sort(key=lambda x:x['start_epoch'])
        return out

    def _video_state_cells(self, u):
        """V0.4.98 [狀態, 影片大小, 下載速度, 畫面大小] - separate columns so changing numbers never shift the row."""
        if not self.cfg('rec.video'): return ['— 未開啟錄影','','','']
        v=getattr(self,'video_recorders',{}).get(u)
        if v is None:
            if self.cfg('rec.video_priority_only') and u not in self.priority_streamers: return ['— 非重點主播','','','']
            if u in getattr(self,'novideo_streamers',()): return ['🎧 只錄聲音','','','']
            return ['✖ 沒有在錄影','','','']
        bs_=v.get('_bgsz')                                                      # TK_V0.8.34.038 用背景量好的大小（畫面執行緒不碰 E 槽）
        if bs_ is not None: size=bs_[1]; stale_=time.time()-bs_[0]>20
        else:
            f=Path(v.get('flv','')); size=f.stat().st_size if f.exists() else 0; stale_=False
        p=v.get('process'); alive=p is not None and p.poll() is None
        q=dict(VIDEO_QUALITIES).get(v.get('quality'),v.get('quality') or '')
        res=v.get('res'); rl=v.get('res_list') or []
        if res: q=f'{res[0]}x{res[1]}' + (f' · 變動 {len(rl)} 種' if len(rl)>1 else '')
        spd=fmt_rate(v.get('speed',0)) if v.get('_sz') else ''
        key='v:'+u; prev=self._exp_sizes.get(key); self._exp_sizes[key]=(size, prev[1] if prev and prev[0]==size else time.time())
        still=time.time()-self._exp_sizes[key][1]
        if not alive: state='⚠ 程序已結束'; spd=''
        elif still>30 and not stale_: state=f'⚠ {int(still)} 秒沒增加'
        else: state='● 錄影中' + (f" · 第 {v.get('part')} 段" if int(v.get('part',1))>1 else '')
        return [state,self._fmt_bytes(size),spd,q]

    def _video_index_cached(self, max_age):
        """TK_V0.8.34.019 _video_index 的快取：超過 max_age 秒就在背景重掃（同時只掃一個），畫面執行緒永遠不等硬碟."""
        c=self.__dict__.setdefault('_vidx_c',{'t':0,'m':{},'run':False})
        if time.time()-c['t']>max_age and not c['run']:
            c['run']=True
            def work():
                try: m=self._video_index(); c['m']=m; c['t']=time.time()
                except Exception: c['t']=time.time()
                finally: c['run']=False
            threading.Thread(target=work,name='TikLiveVidIdx',daemon=True).start()
        return c['m']

    def _video_index(self):
        """session id -> (mp4 bytes, flv bytes) of finished videos."""
        out={}
        active={str(Path(r.get('dir',''))) for r in getattr(self,'video_recorders',{}).values()}
        for root in self._video_roots():
            if not root.exists(): continue
            for d in root.glob('*/session_*'):
                m=re.match(r'session_(\d+)_',d.name)
                if not m: continue
                rename_legacy_flv(d,active)
                mp4=sum(f.stat().st_size for f in d.glob('*.mp4')); flv=sum(f.stat().st_size for f in d.glob('*.flv'))
                a,b=out.get(int(m.group(1)),(0,0)); out[int(m.group(1))]=(a+mp4,b+flv)
        try:
            lroot=self._lib_root()
            for sid,kinds in self._lib_index().items():
                names={str(x.get('file')) for _f,p in kinds.get('video',[]) for x in _plist(p.get('parts')) if x.get('file')}
                size=sum((lroot/n).stat().st_size for n in names if (lroot/n).exists())
                if size: a,b=out.get(int(sid),(0,0)); out[int(sid)]=(a+size,b)
        except Exception: pass
        return out

    def _load_changelog(self):
        """app/CHANGELOG.json ships with every update package. Newest version first."""
        try:
            path=Path(__file__).resolve().parent/'CHANGELOG.json'
            data=json.loads(path.read_text(encoding='utf-8-sig'))
            entries=[e for e in data if isinstance(e,dict) and e.get('version')]
        except Exception:
            entries=[]
        def key(e):
            try: return tuple(int(x) for x in re.findall(r'\d+',str(e.get('version'))))
            except Exception: return (0,)
        return sorted(entries,key=key,reverse=True)

    def export_layout_config(self):
        path,_=QFileDialog.getSaveFileName(self,'匯出完整版面／設定','TikLiveMonitor_full_layout_config.json','JSON (*.json);;文字檔 (*.txt)')
        if not path: return
        try: Path(path).write_text(json.dumps(self._layout_config_dict(),ensure_ascii=False,indent=2),encoding='utf-8-sig'); self.statusBar().showMessage('完整版面設定已匯出（含全部 Splitter、欄寬、欄位順序）')
        except Exception as e: QMessageBox.warning(self,'匯出失敗',str(e))

    def import_layout_config(self):
        path,_=QFileDialog.getOpenFileName(self,'匯入完整版面／設定','','JSON (*.json);;文字檔 (*.txt)')
        if not path: return
        try:
            d=json.loads(Path(path).read_text(encoding='utf-8-sig')); self.ui_scale=int(d.get('ui_scale',self.ui_scale)); self.font_scale=int(d.get('font_scale',self.font_scale)); self.font_family=str(d.get('font_family',self.font_family)); self.font_bold=bool(d.get('font_bold',self.font_bold)); self.font_italic=bool(d.get('font_italic',self.font_italic)); self.font_underline=bool(d.get('font_underline',self.font_underline))
            for k in ('ui_scale','font_scale','font_family','font_bold','font_italic','font_underline'): self.ui_settings.setValue(k,getattr(self,k if k!='ui_scale' else 'ui_scale'))
            settings=d.get('settings',{}) or {}
            for k in ('monitor_all','normal_retry_seconds','priority_retry_seconds','gift_alert_enabled','gift_alert_threshold','gift_alert_seconds','gift_alert_color','gift_alert_mode','theme_main','theme_panel','theme_card','priority_streamers'):
                if k in settings: self.ui_settings.setValue(k,settings[k])
            self.monitor_all=bool(settings.get('monitor_all',self.monitor_all)); self.normal_retry_seconds=int(settings.get('normal_retry_seconds',self.normal_retry_seconds)); self.priority_retry_seconds=int(settings.get('priority_retry_seconds',self.priority_retry_seconds)); self.gift_alert_enabled=bool(settings.get('gift_alert_enabled',self.gift_alert_enabled)); self.gift_alert_threshold=int(settings.get('gift_alert_threshold',self.gift_alert_threshold)); self.gift_alert_seconds=int(settings.get('gift_alert_seconds',self.gift_alert_seconds)); self.gift_alert_color=str(settings.get('gift_alert_color',self.gift_alert_color)); self.gift_alert_mode=str(settings.get('gift_alert_mode',self.gift_alert_mode)); self.theme_main=str(settings.get('theme_main',self.theme_main)); self.theme_panel=str(settings.get('theme_panel',self.theme_panel)); self.theme_card=str(settings.get('theme_card',self.theme_card)); self.priority_streamers=set(settings.get('priority_streamers',sorted(self.priority_streamers)) or [])
            self.tab_order=list(d.get('tab_order',self.tab_order) or [])
            if d.get('window_geometry'):
                try: self.restoreGeometry(QByteArray.fromHex(str(d.get('window_geometry')).encode('ascii')))
                except Exception: pass
            if d.get('window_state'):
                try: self.restoreState(QByteArray.fromHex(str(d.get('window_state')).encode('ascii')))
                except Exception: pass
            roster=d.get('streamer_roster')
            if isinstance(roster,list) and roster:
                self._write_streamer_config(roster); self.load_streamer_library()
            self._load_table_column_widths(); self.update_stream_tabs(); self.apply_theme_stylesheet(); self.apply_all_fonts(); self._write_portable_settings(); self.load_settings_controls(); self.statusBar().showMessage('完整版面設定已匯入')
            splits=d.get('splitters',{}) or {}; self.ui_settings.setValue('dashboard_splitters_v0425',json.dumps(splits,ensure_ascii=False)); self._restore_dashboard_splitters()
            for key,spec in (d.get('columns',{}) or {}).items():
                bundle=self._table_bundles().get(key)
                if bundle: self._apply_table_layout(bundle,spec)
            self._save_table_column_widths(); self._write_portable_settings()
        except Exception as e: QMessageBox.warning(self,'匯入失敗',str(e))

    def export_history_database(self):
        from core import DB_PATH
        path,_=QFileDialog.getSaveFileName(self,'匯出單檔歷史資料庫','TikLiveMonitor_AllHistory.sqlite3','SQLite Database (*.sqlite3 *.db);;所有檔案 (*.*)')
        if not path: return
        try:
            src=sqlite3.connect(DB_PATH); dst=sqlite3.connect(path); src.backup(dst); dst.close(); src.close()
            self.statusBar().showMessage('歷史資料庫已匯出：'+path)
        except Exception as e: QMessageBox.warning(self,'匯出歷史失敗',str(e))

    def import_history_database(self):
        from core import DB_PATH
        if any(getattr(e,'worker',None) and e.worker.is_alive() for e in self.engines.values()):
            QMessageBox.information(self,'請先停止監控','請先按「停止全部」，再匯入歷史資料庫。')
            return
        path,_=QFileDialog.getOpenFileName(self,'匯入歷史資料庫','','SQLite Database (*.sqlite3 *.db *.sqlite);;所有檔案 (*.*)')
        if not path: return
        try:
            src=sqlite3.connect(path); exists=src.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sessions'").fetchone();
            if not exists: raise RuntimeError('這不是 TikLive Monitor 歷史資料庫。')
            tmp=Path(str(DB_PATH)+'.importing');
            try: tmp.unlink()
            except FileNotFoundError: pass
            dst=sqlite3.connect(tmp); src.backup(dst); dst.close(); src.close()
            for side in (Path(str(DB_PATH)+'-wal'),Path(str(DB_PATH)+'-shm')):
                try: side.unlink()
                except FileNotFoundError: pass
            os.replace(tmp,DB_PATH)
            self.statusBar().showMessage('歷史資料庫匯入完成；請按「開始監控」繼續。')
            QMessageBox.information(self,'匯入完成','歷史資料庫已匯入。之後的資料會繼續寫入同一個檔案。')
        except Exception as e: QMessageBox.warning(self,'匯入歷史失敗',str(e))

    def _load_cfg(self):
        try: raw=json.loads(self.ui_settings.value('cfg_v1','{}') or '{}')
        except Exception: raw={}
        self._cfg={}
        for d in SETTINGS_SPEC:
            k=d['key']
            if k in raw: v=raw[k]
            elif d.get('attr') and hasattr(self,d['attr']): v=getattr(self,d['attr'])          # carry over the old setting
            elif d.get('legacy'): v=self.ui_settings.value(d['legacy'],d['default'])
            else: v=d['default']
            self._cfg[k]=self._cfg_coerce(d,v)
        self._cfg_saved=dict(self._cfg)

    def _apply_cfg(self, initial, changed, persist):
        """Push every value to where the program reads it (attributes, core globals, live widgets).
        persist=False is the live preview while editing: nothing is written to disk."""
        changed=set(changed or SETTINGS_BY_KEY)
        if 'ui.drag_max' in changed and getattr(self,'vb_video',None) is not None:      # V0.6.62
            try: self.vb_video.drag_max=float(self.cfg('ui.drag_max') or 0)
            except Exception: pass
        core=_core_module()
        for d in SETTINGS_SPEC:
            k=d['key']; v=self._cfg[k]
            if d.get('attr'): setattr(self,d['attr'],v)
            if d.get('legacy') and persist: self.ui_settings.setValue(d['legacy'],v)
            if d.get('core') and core is not None:
                try: setattr(core,d['core'],v*d.get('scale',1) if isinstance(v,(int,float)) and not isinstance(v,bool) else v)
                except Exception: pass
        BACKUP_KEEP[0]=int(self.cfg('history.backup_keep'))
        try: _t=_IoThrottle.get(); _t.pct=self._io_pct_eff(); _t.ref=float(self.cfg('rec.io_ref'))*1e6     # V0.6.17 E 槽傳輸速度
        except Exception: pass
        self.theme_mode=set_theme_mode(self.cfg('ui.theme'))
        for u,e in list(self.engines.items()):
            try: e.set_retry_seconds(self.priority_retry_seconds if u in self.priority_streamers else self.normal_retry_seconds)
            except Exception: pass
        try: self._cg_cfg_push()                                              # V0.6.47 連線管控
        except Exception: pass
        if hasattr(self,'_nick_timer'): self._nick_timer.setInterval(int(self.cfg('roster.nick_retry'))*60*1000)
        if hasattr(self,'streamer_grid'): self.streamer_grid.columns=int(self.cfg('roster.columns'))
        bar=self.stream_tabs.tabBar() if getattr(self,'stream_tabs',None) else None
        if isinstance(bar,CompactTabBar):
            bar.gap=int(self.cfg('ui.tab_gap')); bar.photo=int(self.cfg('ui.tab_photo')); bar._relayout()
            QTimer.singleShot(0,lambda: self._fit_stream_tabs(self.stream_tabs.currentIndex()))
        if hasattr(self,'viewer_chart'):
            ch=self.viewer_chart; ch.GIFT_MIN=int(self.cfg('chart.gift_min')); ch.GIFT_CAP=int(self.cfg('chart.gift_cap'))
            ch.GIFT_TOPN=int(self.cfg('chart.topn')); ch.GIFT_TOPN_WINDOW=int(self.cfg('chart.topn_after'))*60; ch.update()
        if initial:
            # V0.5.09 the tab strip keeps the state you left it in (no forced default at start)
            if hasattr(self,'chart_scale_combo'):
                i=self.chart_scale_combo.findData(int(self.cfg('chart.window')))
                if i>=0: self.chart_scale_combo.setCurrentIndex(i)
            if hasattr(self,'chart_line_combo'):
                i=self.chart_line_combo.findData(self.cfg('chart.curve'))
                if i>=0: self.chart_line_combo.setCurrentIndex(i)
        elif 'ui.tabs_collapsed' in changed and hasattr(self,'_apply_tabs_mode'):
            self._apply_tabs_mode('collapsed' if self.cfg('ui.tabs_collapsed') else 'expanded')
        if hasattr(self,'streamer_grid') and not initial: self.rebuild_streamer_manager_page()
        if initial or changed & {'phone.enabled','phone.port'}:
            try: self.phone_server_apply()
            except Exception: pass
        if changed & {'remote.portforward'}: self._pubip_t=0; self._phone_update_label()
        if (initial or changed & {'remote.tunnel','phone.enabled','phone.port'}) and persist:
            try:
                if changed & {'phone.port'} and getattr(self,'_cf_proc',None) is not None: self._cf_proc.kill(); self._cf_proc=None
                self.remote_tunnel_apply()
            except Exception: pass
        if persist and (initial or changed & {'rec.video','rec.video_priority_only','rec.video_dir','rec.video_quality'}):
            QTimer.singleShot(1500 if initial else 0, self._video_start_for_live_rooms)

    def _settings_control(self, d):
        kind=d['kind']
        if kind=='bool':
            w=QCheckBox('啟用'); w.toggled.connect(lambda _=False: self._settings_changed(d['key'])); return w
        if kind=='int':
            w=QSpinBox(); w.setRange(int(d['min']),int(d['max'])); w.setSingleStep(int(d.get('step',1))); w.setSuffix(d.get('suffix',''))
        elif kind=='float':
            w=QDoubleSpinBox(); w.setDecimals(1 if float(d.get('step',0.1))>=0.1 else 2); w.setRange(float(d['min']),float(d['max'])); w.setSingleStep(float(d.get('step',0.1))); w.setSuffix(d.get('suffix',''))
        elif kind=='choice':
            w=QComboBox()
            for label,val in d['choices']: w.addItem(label,val)
            w.currentIndexChanged.connect(lambda _=0: self._settings_changed(d['key'])); w.setMinimumWidth(200); return w
        elif kind=='font':
            w=QFontComboBox(); w.setFontFilters(QFontComboBox.ScalableFonts); w.currentFontChanged.connect(lambda _=None: self._settings_changed(d['key'])); w.setMinimumWidth(220); return w
        elif kind=='path':
            box=QWidget(); h=QHBoxLayout(box); h.setContentsMargins(0,0,0,0); h.setSpacing(4)
            e=QLineEdit(); e.setMinimumWidth(320); e.setPlaceholderText('（預設：Package\\TikLiveMonitor_Video）'); e.textChanged.connect(lambda _='': self._settings_changed(d['key']))
            b=QPushButton('選擇…'); b.clicked.connect(lambda: (lambda p_: e.setText(p_) if p_ else None)(QFileDialog.getExistingDirectory(self,'選擇影片存放資料夾',e.text() or str(PACKAGE_DIR))))
            h.addWidget(e,1); h.addWidget(b); box._spin=e; return box
        else:
            w=QLineEdit()
        w.setMinimumWidth(130); w.setAlignment(Qt.AlignCenter)
        w.valueChanged.connect(lambda _=0: self._settings_changed(d['key']))
        if isinstance(w,(QSpinBox,QDoubleSpinBox)):
            # V0.4.82: no tiny built-in arrows (they covered the value) - explicit － / ＋ buttons instead
            w.setButtonSymbols(QAbstractSpinBox.NoButtons)
            box=QWidget(); h=QHBoxLayout(box); h.setContentsMargins(0,0,0,0); h.setSpacing(4)
            mi=QPushButton('－'); pl=QPushButton('＋')
            for b in (mi,pl): b.setFixedWidth(34); b.setAutoRepeat(True); b.setAutoRepeatDelay(350); b.setAutoRepeatInterval(60)
            mi.clicked.connect(w.stepDown); pl.clicked.connect(w.stepUp)
            h.addWidget(mi); h.addWidget(w); h.addWidget(pl); box._spin=w
            return box
        return w

    def _settings_set(self, d, w, v):
        w.blockSignals(True)
        try:
            kind=d['kind']
            if kind=='bool': w.setChecked(bool(v))
            elif kind in ('int','float'): w.setValue(v)
            elif kind=='choice':
                i=w.findData(v); w.setCurrentIndex(i if i>=0 else 0)
            elif kind=='font':
                f=QFont(str(v)); w.setCurrentFont(f)
            else: w.setText(str(v))
        finally: w.blockSignals(False)

    def _settings_tools(self, v):
        box=QFrame(); box.setObjectName('panel'); bl=QVBoxLayout(box); bl.setContentsMargins(10,8,10,8); bl.setSpacing(5)
        t=QLabel('資料存放位置（Package、LOG、影片）'); t.setStyleSheet('font-weight:700;'); bl.addWidget(t)
        core=_core_module(); err=getattr(core,'DATA_LOCATION_ERROR','') if core else ''
        loc=QLineEdit(str(self._data_root())); loc.setReadOnly(True); bl.addWidget(loc)
        if err: e=QLabel('⚠ '+err); e.setStyleSheet('color:#ff6b81;'); bl.addWidget(e)
        r=QHBoxLayout(); b=QPushButton('搬移所有資料到其他磁碟…'); b.clicked.connect(self.move_data_dialog); r.addWidget(b)
        hint=QLabel('需先停止監控；複製完成後自動重開程式，原資料保留一份'); hint.setObjectName('sub'); r.addWidget(hint); r.addStretch(); bl.addLayout(r)
        v.addWidget(box)
        box=QFrame(); box.setObjectName('panel'); bl=QVBoxLayout(box); bl.setContentsMargins(10,8,10,8); bl.setSpacing(5)
        t=QLabel('歷史資料庫'); t.setStyleSheet('font-weight:700;'); bl.addWidget(t)
        p=QLineEdit(self._history_db_path_text()); p.setReadOnly(True); bl.addWidget(p)
        r=QHBoxLayout(); b=QPushButton('匯出單檔歷史資料庫'); b.clicked.connect(self.export_history_database); r.addWidget(b)
        b=QPushButton('匯入歷史資料庫'); b.clicked.connect(self.import_history_database); r.addWidget(b); r.addStretch(); bl.addLayout(r)
        v.addWidget(box)
        box=QFrame(); box.setObjectName('panel'); bl=QVBoxLayout(box); bl.setContentsMargins(10,8,10,8); bl.setSpacing(5)
        t=QLabel('完整版面設定（欄寬、版面比例、設定值）'); t.setStyleSheet('font-weight:700;'); bl.addWidget(t)
        r=QHBoxLayout(); self.layout_export_btn=QPushButton('匯出 JSON / TXT'); self.layout_export_btn.clicked.connect(self.export_layout_config); r.addWidget(self.layout_export_btn)
        self.layout_import_btn=QPushButton('匯入'); self.layout_import_btn.clicked.connect(self.import_layout_config); r.addWidget(self.layout_import_btn); r.addStretch(); bl.addLayout(r)
        v.addWidget(box)
        box=QFrame(); box.setObjectName('panel'); bl=QVBoxLayout(box); bl.setContentsMargins(10,8,10,8); bl.setSpacing(5)
        t=QLabel('開啟資料夾'); t.setStyleSheet('font-weight:700;'); bl.addWidget(t)
        r=QHBoxLayout()
        for label,path in (('資料（Package）',PACKAGE_DIR),('文字 LOG',LOG_DIR),('錄音',self.video_root()/'ALL_M4A'),('頭像',PACKAGE_DIR/'avatars'),('更新備份',PACKAGE_ROOT/'app_backup')):
            b=QPushButton(label); b.clicked.connect(lambda _=False,pp=path: self._open_folder(pp)); r.addWidget(b)
        r.addStretch(); bl.addLayout(r); v.addWidget(box)

    def _settings_changed(self, key):
        """V0.4.83: every edit is previewed live (not saved); 套用 saves, 取消 restores."""
        if getattr(self,'_settings_loading',False): return
        changed=set()
        for d in SETTINGS_SPEC:
            v=self._cfg_coerce(d,self._settings_get(d,self._settings_widgets[d['key']]))
            if v!=self._cfg[d['key']]: self._cfg[d['key']]=v; changed.add(d['key'])
        if changed:
            self._preview_changed=getattr(self,'_preview_changed',set())|changed
            t=getattr(self,'_preview_timer',None)
            if t is None:
                t=QTimer(self); t.setSingleShot(True); t.timeout.connect(self._run_settings_preview); self._preview_timer=t
            t.start(180)
        self._settings_mark()

    def _settings_mark(self):
        dirty=set(self._settings_dirty())
        if hasattr(self,'settings_dirty_label'):
            self.settings_dirty_label.setText(f'● {len(dirty)} 項預覽中、尚未套用（按「套用」才會儲存，「取消」還原）' if dirty else '')
        for d in SETTINGS_SPEC:
            self._settings_rows[d['key']].setStyleSheet('QFrame#panel{border:1px solid #f0ad4e;}' if d['key'] in dirty else '')

    def _settings_reset_all(self, ask):
        diffs=[d for d in SETTINGS_SPEC if self._cfg[d['key']]!=d['default']]
        if not diffs:
            if ask: QMessageBox.information(self,'全部回復預設','所有設定都已經是預設值。')
            return
        chosen=[d['key'] for d in diffs]
        if ask:
            dlg=QDialog(self); dlg.setWindowTitle('全部回復預設 · 比較'); v=QVBoxLayout(dlg); v.setContentsMargins(14,12,14,10)
            t=QLabel(f'有 {len(diffs)} 項和預設值不同。勾選的會回復預設（先預覽，按「套用」才儲存）。'); t.setObjectName('section_title'); t.setWordWrap(True); v.addWidget(t)
            tbl=QTableWidget(len(diffs),4); tbl.setHorizontalHeaderLabels(['回復','設定','目前','預設']); tbl.verticalHeader().setVisible(False)
            tbl.setEditTriggers(QAbstractItemView.NoEditTriggers); tbl.setSelectionMode(QAbstractItemView.NoSelection)
            cat_name={c[0]:c[1] for c in SETTINGS_CATEGORIES}
            for r,d in enumerate(diffs):
                c=QTableWidgetItem(); c.setFlags(Qt.ItemIsUserCheckable|Qt.ItemIsEnabled); c.setCheckState(Qt.Checked); c.setData(Qt.UserRole,d['key']); tbl.setItem(r,0,c)
                tbl.setItem(r,1,QTableWidgetItem(f"{cat_name.get(d['cat'],'')} · {d['label']}"))
                cur=QTableWidgetItem(self._settings_value_text(d,self._cfg[d['key']])); cur.setForeground(QColor('#f0ad4e')); tbl.setItem(r,2,cur)
                tbl.setItem(r,3,QTableWidgetItem(self._settings_value_text(d,d['default'])))
            hh=tbl.horizontalHeader(); hh.setSectionResizeMode(0,QHeaderView.ResizeToContents); hh.setSectionResizeMode(1,QHeaderView.Stretch); hh.setSectionResizeMode(2,QHeaderView.ResizeToContents); hh.setSectionResizeMode(3,QHeaderView.ResizeToContents)
            v.addWidget(tbl,1)
            row=QHBoxLayout(); ok=QPushButton('回復勾選項目'); ok.setObjectName('start'); cancel=QPushButton('取消')
            self._check_row(row,tbl,ok,'已勾選 {n} 項'); row.addStretch(); row.addWidget(cancel); row.addWidget(ok); v.addLayout(row)
            ok.clicked.connect(dlg.accept); cancel.clicked.connect(dlg.reject); dlg.resize(640,min(640,160+len(diffs)*30)); dlg._table=tbl
            self._reset_dialog=dlg
            if dlg.exec()!=QDialog.Accepted: return
            chosen=self._checked_uids(tbl)
        for k in chosen:
            d=SETTINGS_BY_KEY[k]; self._settings_set(d,self._settings_widgets[k],d['default'])
        self._settings_changed()

    def _settings_preview(self, cat):
        if cat not in ('chart','roster','ui'): return None
        box=QFrame(); box.setObjectName('panel'); v=QVBoxLayout(box); v.setContentsMargins(10,8,10,10); v.setSpacing(6)
        t=QLabel('1:1 參考圖（示範資料，跟著上面的數值即時變化）'); t.setStyleSheet('font-weight:700;'); v.addWidget(t)
        self._settings_previews=getattr(self,'_settings_previews',{})
        if cat=='chart':
            ch=ViewerChart(); self._settings_previews['chart']=ch
            now=time.time(); start=now-3*3600
            ch.set_samples([(start+i*5, int(45+25*math.sin(i/90.0)+12*math.sin(i/13.0))) for i in range(int(3*3600/5))])
            gifts=[(start+600,1),(start+1500,5),(start+2400,30),(start+3300,99),(start+4200,299),(start+5000,500),(start+6100,1000),(start+7000,1999),(start+7900,3000),(start+8600,5000),(start+9300,9999),(start+10200,30000)]
            ch.set_overlay({'gift':gifts,'comment':[start+i*20 for i in range(500)],'like':[(start+i*30,5) for i in range(300)],'join':[start+i*40 for i in range(250)]})
            ch.set_series(self._chart_series_selected())
            v.addWidget(ch)
        elif cat=='roster':
            g=StreamerGrid(); self._settings_previews['roster']=g
            g.set_cards([{'uid':f'demo_{i}','name':f'示範主播 {i+1}','number':i+1,'section':'live' if i<2 else ('stale' if i>=7 else 'normal'),
                          'priority':i==3,'viewers':30+i*7,'elapsed':'01:23:45','last_text':('上次直播 3 小時前' if i<7 else '上次直播 150 小時前'),
                          'pending':False,'diamonds':12345*(i+1),'likes':5432*(i+1),'avatar':'','avatar_mt':0,'sessions':i} for i in range(9)])
            v.addWidget(g)
        elif cat=='ui':
            for collapsed in (False,True):
                lab=QLabel('上方直播分頁 · ' + ('收合' if collapsed else '展開')); lab.setObjectName('sub'); v.addWidget(lab)
                bar=CompactTabBar(); bar.set_collapsed(collapsed)
                for i,(n,vw) in enumerate((('示範主播 A',42),('很長很長的主播名字示範',18),('C 主播',7))):
                    bar.addTab(''); bar.set_tab_info(i,n,True,vw,'02:15:30',uid=f'demo_{i}',diamonds=56800//(i+1),likes=107200//(i+1),avatar='',avatar_mt=0,priority=i==1)
                self._settings_previews['tabs_'+('c' if collapsed else 'e')]=bar; v.addWidget(bar)
        QTimer.singleShot(0,self._update_settings_previews)
        return box

    def _update_settings_previews(self):
        pv=getattr(self,'_settings_previews',{})
        ch=pv.get('chart')
        if ch is not None:
            ch.GIFT_MIN=int(self.cfg('chart.gift_min')); ch.GIFT_CAP=int(self.cfg('chart.gift_cap')); ch.GIFT_TOPN=int(self.cfg('chart.topn')); ch.GIFT_TOPN_WINDOW=int(self.cfg('chart.topn_after'))*60
            ch.set_line_mode(self.cfg('chart.curve')); ch.set_view_window(int(self.cfg('chart.window')))
            real=getattr(self,'viewer_chart',None)
            if real is not None and real.width()>100: ch.setFixedSize(real.size()); ch.ui_scale=real.ui_scale; ch.font_scale=real.font_scale
            else: ch.setFixedSize(620,260)
            ch.update()
        g=pv.get('roster')
        if g is not None:
            real=getattr(self,'streamer_grid',None); g.columns=int(self.cfg('roster.columns'))
            if real is not None: g.set_zoom(real.zoom)
            w=real.width() if (real is not None and real.width()>300) else 1100
            g.setFixedWidth(w); g._relayout(); g.setFixedHeight(g.minimumHeight()); g.update()
        for k in ('tabs_e','tabs_c'):
            bar=pv.get(k)
            if bar is None: continue
            rb=self.stream_tabs.tabBar() if getattr(self,'stream_tabs',None) else None
            if isinstance(rb,CompactTabBar): bar.ui_scale=rb.ui_scale; bar.font_scale=rb.font_scale
            bar.gap=int(self.cfg('ui.tab_gap')); bar.photo=int(self.cfg('ui.tab_photo')); bar._relayout()
            bar.setFixedHeight(bar.tabSizeHint(0).height()+4)

    def _settings_filter(self, text):
        t=str(text or '').strip().casefold(); first=None
        for ci,(cat,cname,_) in enumerate(SETTINGS_CATEGORIES):
            hits=0
            for d in [d for d in SETTINGS_SPEC if d['cat']==cat]:
                ok=not t or t in d['label'].casefold() or t in (d.get('help') or '').casefold()
                self._settings_rows[d['key']].setVisible(ok); hits+=ok
            show=(not t) or hits>0 or (cat=='tools' and ('資料' in t or '資料夾' in t))
            self.settings_cats.item(ci).setHidden(not show)
            if show and hits and first is None: first=ci
        if t and first is not None: self.settings_cats.setCurrentRow(first)

    def load_settings_controls(self):
        if not hasattr(self,'_settings_widgets'): return
        self._settings_loading=True
        try:
            for d in SETTINGS_SPEC: self._settings_set(d,self._settings_widgets[d['key']],self._cfg[d['key']])
        finally: self._settings_loading=False
        self._settings_changed()

    def apply_settings(self):
        self._settings_changed()                 # pick up anything still in the widgets
        t=getattr(self,'_preview_timer',None)
        if t is not None and t.isActive(): t.stop(); self._run_settings_preview()
        saved=getattr(self,'_cfg_saved',{})
        changed={k for k in self._cfg if self._cfg[k]!=saved.get(k)}
        self._cfg_saved=dict(self._cfg)
        self.ui_settings.setValue('cfg_v1',json.dumps(self._cfg,ensure_ascii=False))
        self._apply_cfg(changed=changed or None,persist=True)
        if 'ui.theme' in changed: self.apply_theme_mode()
        if changed & {'ui.font','ui.font_scale','ui.font_bold','ui.theme'}:
            self.ui_settings.setValue('font_family',self.font_family); self.apply_all_fonts()
        self._write_portable_settings(); self._settings_mark()
        need=[SETTINGS_BY_KEY[k]['label'] for k in changed if SETTINGS_BY_KEY[k].get('restart')]
        self.statusBar().showMessage(f'設定已套用並儲存（{len(changed)} 項）' + (f'；{"、".join(need)} 下次開啟程式完全生效' if need else ''))

    def apply_all_fonts(self):
        zoom=self._global_zoom()
        layout_scale=self.ui_scale/100.0*zoom
        if hasattr(self,'pages') and hasattr(self,'zone_zoom') and not getattr(self,'_zones_tagged',False):
            try: self._zoom_tag_zones()
            except Exception: pass
        zf=(lambda w: self._zoom_for(w)) if hasattr(self,'zone_zoom') else (lambda w: zoom)
        app=QApplication.instance()
        if app: app.setFont(self._make_ui_font(12))
        fixed={"page_title":24,"section_title":13,"card_title":8,"card_value":26,"table":12,"header":11,"toolbar":10,"hero":16}
        def fs(key): return max(8, round(fixed[key]))
        for obj in self.findChildren(QLabel):
            n=obj.objectName()
            if n not in ('brand','title','card_title','card_value','hero_user','section_title','toolbar_label'): continue
            z=zf(obj)
            if n=='brand': obj.setFont(self._make_ui_font(20,bold=True,zoom=z))
            elif n=='title': obj.setFont(self._make_ui_font(fs('page_title'),bold=True,zoom=z))
            elif n=='card_title': obj.setFont(self._make_ui_font(fs('card_title'),zoom=z))
            elif n=='card_value': obj.setFont(self._make_ui_font(fs('card_value'),bold=True,zoom=z))
            elif n=='hero_user': obj.setFont(self._make_ui_font(fs('hero'),bold=True,zoom=z))
            elif n=='section_title': obj.setFont(self._make_ui_font(fs('section_title'),bold=True,zoom=z))
            elif n=='toolbar_label': obj.setFont(self._make_ui_font(fs('toolbar'),zoom=z))
        for obj in self.findChildren(QTableView):
            z=zf(obj); ls=self.ui_scale/100.0*z
            obj.setFont(self._make_ui_font(fs('table'),zoom=z))
            obj.horizontalHeader().setFont(self._make_ui_font(fs('header'),bold=True,zoom=z))
            obj.verticalHeader().setFont(self._make_ui_font(max(7,fs('header')),zoom=z))
            obj.verticalHeader().setDefaultSectionSize(max(18,round(24*ls)))
            obj.verticalHeader().setMinimumSectionSize(max(16,round(22*ls)))
        for cls in (QComboBox,QSpinBox,QLineEdit,QFontComboBox):
            for obj in self.findChildren(cls):
                obj.setFont(self._make_ui_font(fs('toolbar'),zoom=zf(obj)))
        # V0.4.89: everything follows - sidebar menu, buttons, check boxes, status bar, small labels
        from PySide6.QtWidgets import QAbstractButton
        for obj in self.findChildren(QAbstractButton):
            if obj.property('fixed_font'): continue
            obj.setFont(self._make_ui_font(fs('toolbar'),zoom=zf(obj)))
        for obj in self.findChildren(QLabel):
            n=obj.objectName()
            if obj.property('small_font'): obj.setFont(self._make_ui_font(8.4,bold=False,zoom=zf(obj)))
            elif n in ('sub','') and obj.font().pointSizeF()>0 and not obj.property('keep_font'):
                obj.setFont(self._make_ui_font(fs('toolbar') if n=='sub' else 12,zoom=zf(obj)))
        if hasattr(self,'nav'): self.nav.setFont(self._make_ui_font(12,zoom=zoom))
        sb=self.statusBar(); sb.setFont(self._make_ui_font(fs('toolbar'),zoom=zoom))
        if hasattr(self,'viewer_chart'):
            z=zf(self.viewer_chart); self.viewer_chart.set_ui_scale(self.ui_scale/100.0*z); self.viewer_chart.set_font_scale(self.font_scale*z)
        if self.side_frame is not None:
            self.side_frame.setMinimumWidth(round(180*zoom)); self.side_frame.setMaximumWidth(round(300*zoom))
        if hasattr(self,'nav'): self.nav.doItemsLayout()
        if hasattr(self,'streamer_grid'): self.streamer_grid.set_zoom(zf(self.streamer_grid))
        if hasattr(self,'stream_tabs') and isinstance(self.stream_tabs.tabBar(),CompactTabBar):
            self.stream_tabs.tabBar().set_ui_scale(layout_scale); self.stream_tabs.tabBar().set_font_scale(self.font_scale*zoom); self.stream_tabs.tabBar().set_alert_style(self.gift_alert_seconds,self.gift_alert_color)
            QTimer.singleShot(0,lambda: self._fit_stream_tabs(self.stream_tabs.currentIndex()))

    def _apply_zone_zoom(self):
        k=self.zoom_zone_combo.currentData(); v=int(self.zone_spin.value())
        if k=='__global__':
            self.zoom_spin.setValue(v); self._apply_zoom(); return
        if v==100: self.zone_zoom.pop(str(k),None)
        else: self.zone_zoom[str(k)]=v
        self.ui_settings.setValue('zone_zoom',json.dumps(self.zone_zoom,ensure_ascii=False))
        self.apply_all_fonts(); self._update_zoom_button()
        self.statusBar().showMessage(f'{self.zoom_zone_combo.currentText().strip("　└ ")}：{v}%')

    def _reset_page_zoom(self):
        i=self.pages.currentIndex(); pre=f'p{i}'
        for k in [k for k in self.zone_zoom if k==pre or k.startswith(pre+':')]: self.zone_zoom.pop(k,None)
        self.ui_settings.setValue('zone_zoom',json.dumps(self.zone_zoom,ensure_ascii=False))
        self._zoom_zone_selected(); self.apply_all_fonts(); self._update_zoom_button()

    def _update_zoom_button(self):
        if not hasattr(self,'zoom_btn') or not hasattr(self,'pages'): return
        i=self.pages.currentIndex(); custom=any(k==f'p{i}' or k.startswith(f'p{i}:') for k in self.zone_zoom)
        self.zoom_btn.setText(f'▴ 介面大小 {self.ui_zoom}%' + ('（此頁已自訂）' if custom else ''))

    def _apply_zoom(self):
        v=max(60,min(150,int(self.zoom_spin.value())))
        if v==self.ui_zoom: return
        self.ui_zoom=v; self.ui_settings.setValue('ui_zoom',v)
        self.apply_all_fonts(); self._write_portable_settings(); self._update_zoom_button()
        self.statusBar().showMessage(f'介面大小 {v}%')

    def _update_gift_count_label(self):
        """shown/total, zero padded (005/122) - same width whatever the value."""
        u=self._gift_count_user; total=max(0,int(self._gift_count_total or 0)); ch=getattr(self,'viewer_chart',None)
        if u is None:
            win=int(getattr(ch,'window_seconds',0) or 0) or (ch._duration() if ch is not None else 0)
            shown=min(int(getattr(ch,'GIFT_TOPN',10)),total) if win>=int(getattr(ch,'GIFT_TOPN_WINDOW',3600)) else total
        elif u==0: shown=total
        else: shown=min(u,total)
        w=max(1,len(str(total)))
        self.gift_count_label.setText(f'{shown:0{w}d}/{total:0{w}d}')
        self.gift_count_label.setToolTip('預設數量（右鍵可回復預設）' if u is None else '自訂數量（右鍵：回復預設）')

    def _update_gift_range_label(self):
        """V0.4.87: fixed-width numbers (zero padded to the max's digits) so the row never jumps."""
        u=self._gift_range_user; mx=max(1,int(self._gift_range_max or 0))
        ch=getattr(self,'viewer_chart',None)
        lo,hi=(u[0],u[1]) if u is not None else (int(getattr(ch,'GIFT_MIN',10)),min(mx,int(getattr(ch,'GIFT_CAP',5000))))
        w=max(len(str(mx)),len(str(hi)))
        self.gift_range_label.setText(f'{lo:0{w}d}～{hi:0{w}d}')
        self.gift_range_label.setToolTip('預設範圍（右鍵可回復預設）' if u is None else f'自訂範圍 {lo:,} ～ {hi:,} 鑽（右鍵：回復預設）')

    def load_current_session_from_db(self):
        self._drop_history_overlays(); self._show_history_video(False)
        try:                                        # back to live: 即時點讚 in arrival order again
            self._set_like_title('即時點讚'); self.dash_like.proxy.sort(-1,Qt.AscendingOrder)
        except Exception: pass
        self.view_context='live'; e=self.engine; self.current_stats={}
        if e is not None: self.status='LIVE' if e.session_id else 'WAITING'; self.live_start=e.live_start; self.session_id=e.session_id
        else: self.status='OFFLINE'; self.live_start=None; self.session_id=None
        self._clear_session_models()
        self.__dict__['_lsr_gen']=self.__dict__.get('_lsr_gen',0)+1            # TK_V0.8.34.023 還在背景讀的歷史場次結果丟掉（回到直播了）
        self._lsr_live=None
        if self.session_id:                                                      # V1.2.25 直播中也改在背景讀（LOG：換分頁卡 3～4 秒）；讀的這幾秒進來的留言／禮物先放旁邊，讀好再補上（不會被蓋掉）
            L_=self._lsr_live={'sid':self.session_id,'buf':[],'t':time.time()}
            self.statusBar().showMessage('讀取本場紀錄…')
            self._load_session_rows_async(self.session_id,False,lambda L_=L_: self._lsr_replay(L_))

    def _load_session_rows_async(self, sid, history, after):
        """TK_V0.8.34.023 讀資料庫（一場可能有幾萬筆留言／進場／按讚）改在背景，讀好才回畫面執行緒填表；中途換了別場就丟掉舊的結果."""
        g=self.__dict__.get('_lsr_gen',0)+1; self._lsr_gen=g
        def work():
            try: data=self._load_session_fetch(sid); err=None
            except Exception as e: data=None; err=str(e)
            hpf=None
            if history and data is not None and self.__dict__.get('_lsr_gen')==g:
                try: hpf=self._history_cache_fetch(int(sid))                    # TK_V0.8.34.035 回放下方表格的資料也在背景一起讀（以前在畫面執行緒）
                except Exception: hpf=None
            def ui(data=data,err=err,hpf=hpf):
                if self.__dict__.get('_lsr_gen')!=g: return
                if hpf is not None: self._hist_prefetch=hpf
                if err: self.statusBar().showMessage('載入歷史資料失敗：'+err); return
                if data is not None: self._load_session_apply(sid,history,data)
                if after:
                    try: after()
                    except Exception: pass
            self._ui_call.emit(ui)
        threading.Thread(target=work,name='TikLiveLoadSess',daemon=True).start()

    def _load_session_fetch(self, sid):
        con=sqlite3.connect(DB_PATH); con.execute('PRAGMA busy_timeout=5000')
        sess=con.execute('SELECT username,room_id,started_at,ended_at,live_start_epoch,time_source,status,last_viewers,last_total_viewers,peak_viewers FROM sessions WHERE id=?',(int(sid),)).fetchone()
        if not sess: con.close(); return None
        comments=con.execute('SELECT ts,live_sec,username,nickname,comment FROM comments WHERE session_id=? ORDER BY ts',(sid,)).fetchall()
        gifts=con.execute('SELECT ts,live_sec,username,nickname,gift_name,count,diamond_each,diamonds FROM gifts WHERE session_id=? ORDER BY ts',(sid,)).fetchall()
        joins=con.execute('SELECT ts,live_sec,username,nickname FROM joins WHERE session_id=? ORDER BY ts',(sid,)).fetchall()
        likes=con.execute('SELECT ts,live_sec,username,nickname,count,room_total FROM likes WHERE session_id=? ORDER BY ts',(sid,)).fetchall()
        songs=con.execute('SELECT ts,live_sec,username,nickname,song,raw_comment FROM songs WHERE session_id=? ORDER BY ts',(sid,)).fetchall()
        levelups=con.execute('SELECT ts,live_sec,username,nickname,old_level,new_level,event_type FROM level_ups WHERE session_id=? ORDER BY ts',(sid,)).fetchall()
        viewers=con.execute('SELECT ts,viewers,total_viewers FROM viewer_samples WHERE session_id=? ORDER BY ts',(sid,)).fetchall()
        follows=con.execute('SELECT COUNT(*) FROM follows WHERE session_id=?',(sid,)).fetchone()[0]
        shares=con.execute('SELECT COUNT(*) FROM shares WHERE session_id=?',(sid,)).fetchone()[0]
        giftsum=con.execute('SELECT COALESCE(SUM(count),0),COALESCE(SUM(diamonds),0) FROM gifts WHERE session_id=?',(sid,)).fetchone()
        maxlike=con.execute('SELECT MAX(room_total) FROM likes WHERE session_id=? AND room_total IS NOT NULL',(sid,)).fetchone()[0]
        unique_observed=con.execute("SELECT COUNT(DISTINCT username) FROM (SELECT username FROM comments WHERE session_id=? UNION SELECT username FROM joins WHERE session_id=? UNION SELECT username FROM gifts WHERE session_id=? UNION SELECT username FROM likes WHERE session_id=? UNION SELECT username FROM follows WHERE session_id=? UNION SELECT username FROM shares WHERE session_id=?) x WHERE COALESCE(username,'')<>''",(sid,sid,sid,sid,sid,sid)).fetchone()[0]
        con.close()
        try:
            pre=self._live_pre_build(comments,gifts,joins,songs)               # TK_V0.8.34.034 表格的每一列在背景先排好（以前在畫面執行緒，留言多的場次切換要卡好幾秒）
            try: pre['dur']=self._session_duration_text(sid,sess[4],sess[3])    # TK_V0.8.34.036 時長也在背景算
            except Exception: pass
            pre['ov']={'comment':sorted(float(r[0]) for r in comments if r[0] is not None),'gift':sorted((float(r[0]), int(r[7] or 0)) for r in gifts if r[0] is not None),
                       'join':sorted(float(r[0]) for r in joins if r[0] is not None),'like':sorted((float(r[0]), int(r[4] or 1)) for r in likes if r[0] is not None)}
        except Exception: pre=None
        return (sess,comments,gifts,joins,likes,songs,levelups,viewers,follows,shares,giftsum,maxlike,unique_observed,pre)

    def _load_session_apply(self, sid, history, data):
        (sess,comments,gifts,joins,likes,songs,levelups,viewers,follows,shares,giftsum,maxlike,unique_observed)=data[:13]
        pre=data[13] if len(data)>13 else None
        try:
            self._clear_session_models()
            if pre:
                self.chat_rows.extend(pre['chat_rows']); self.gift_rows.extend(pre['gift_rows']); self.join_rows.extend(pre['join_rows']); self.song_rows.extend(pre['song_rows'])
            else:
                self.chat_rows.extend({'real_ts':r[0],'live_sec':r[1],'username':r[2],'nickname':r[3],'comment':r[4]} for r in comments)
                self.gift_rows.extend({'real_ts':r[0],'live_sec':r[1],'username':r[2],'nickname':r[3],'gift_name':r[4],'count':r[5],'diamond_each':r[6],'diamonds':r[7]} for r in gifts)
                self.join_rows.extend({'real_ts':r[0],'live_sec':r[1],'username':r[2],'nickname':r[3]} for r in joins)
                self.song_rows.extend({'real_ts':r[0],'live_sec':r[1],'username':r[2],'nickname':r[3],'song':r[4],'raw_comment':r[5]} for r in songs)
            self.levelup_rows.extend({'real_ts':r[0],'live_sec':r[1],'username':r[2],'nickname':r[3],'old_level':r[4],'new_level':r[5],'event_type':r[6]} for r in levelups)
            self.viewer_samples.extend((r[0],r[1]) for r in viewers)
            if pre and pre.get('ov'):
                for k_,v_ in pre['ov'].items(): self._ov[k_][:]=v_
                self._chart_dirty=True
            else: self._ov_fill_from_rows(comments,gifts,joins,likes)
            self.viewer_chart.set_samples(self.viewer_samples); self._rebuild_likes_from_rows(likes)
            duration=(pre or {}).get('dur') or self._session_duration_text(sid,sess[4],sess[3])
            counts=defaultdict(int)
            for r in joins: counts[r[2] or r[3] or 'Unknown']+=1
            self.current_stats={'duration_text':duration,'comments':len(comments),'joins':len(joins),'gifts':int(giftsum[0] or 0),'gift_diamonds':int(giftsum[1] or 0),'likes':sum(int(r[4] or 1) for r in likes),'like_room_total':maxlike,'shares':int(shares or 0),'follows':int(follows or 0),'viewers':int((sess[7] if sess[7] is not None else (viewers[-1][1] if viewers else 0)) or 0),'total_viewers':int((sess[8] if sess[8] is not None else (viewers[-1][2] if viewers else 0)) or 0),'peak_viewers':int((sess[9] if sess[9] is not None else max((int(r[1] or 0) for r in viewers),default=0)) or 0),'unique_observed':int(unique_observed or 0),'repeat_joiners':sum(1 for v in counts.values() if v>=2)}
            self.rebuild_like_view(); self.reload_current_models(pre=pre); self._rebuild_levelup_view()
            if history:
                self.view_context='history'; self.history_session_id=int(sid); username,room_id,started,ended,live_start,time_source,status,last_viewers,last_total_viewers,session_peak=sess; self.current_username=username or ''; self.user_edit.setText('@'+str(username or '')); self._set_hero_identity(username or ''); self.room_label.setText('Room ID：'+str(room_id or '-')); self.source_label.setText('Time source：'+str(time_source or '-')); self.live_start=live_start; self.session_id=int(sid); self.engine=None; self.status='HISTORY'; self.current_stats['viewers']=int(last_viewers or self.current_stats.get('viewers',0)); self.current_stats['total_viewers']=int(last_total_viewers or self.current_stats.get('total_viewers',0)); self.current_stats['peak_viewers']=int(session_peak or self.current_stats.get('peak_viewers',0)); self.set_status('已結束 / 查閱','#b48cff'); self.statusBar().showMessage(f'歷史場次 #{sid} · 已載入最後一刻狀態 · {ended or ""}')
        except Exception as e: self.statusBar().showMessage('載入歷史資料失敗：'+str(e))

    def load_history_session(self, sid):
        self._show_history_video(True); self._lsr_live=None
        self.view_context='history'; self.history_session_id=int(sid); self.current_stats={}
        def after(sid=int(sid)):                                                # TK_V0.8.34.023 資料庫在背景讀好之後才做（畫面不等）
            if getattr(self,'view_context','')!='history' or int(getattr(self,'history_session_id',0) or 0)!=sid: return
            self.history_cache_session=None                                     # TK_V0.8.34.024 讀的途中下方表格可能先用了別的格式：強制重建
            self.update_stream_tab_labels(); self.update_cards()
            # History playback uses the same original Dashboard tables below the tab.
            # Rebuild them from the selected session and place the playback divider at
            # the current timeline position instead of leaving the live-session tables blank.
            try:
                self._history_refresh_lower_tables(float(getattr(self,'history_current_live_sec',0.0)), force=True)
            except Exception:
                pass
        self._clear_session_models(); self.update_stream_tab_labels()
        self.statusBar().showMessage(f'讀取 #{int(sid):05d} 的紀錄…')
        self._load_session_rows_async(int(sid),True,after)

    def update_cards(self):
        if self.view_context=='history': s=self.current_stats or {}; live_text=self.current_stats.get('duration_text','0')
        else:
            if not self.engine: return
            s=self.engine.stats; live_text=fmt_elapsed(time.time()-self.live_start) if self.live_start else '0'
        values={'live':live_text,'viewers':f"{s.get('viewers',0):,}",'peak':f"{s.get('peak_viewers',0):,}",'total_viewers':f"{s.get('total_viewers',0):,}",'unique_observed':f"{s.get('unique_observed',0):,}",'comments':f"{s.get('comments',0):,}",'gifts':f"{s.get('gifts',0):,}",'diamonds':f"{s.get('gift_diamonds',0):,}",'repeat':str(s.get('repeat_joiners',0)),'likes':f"{(s.get('like_room_total') if s.get('like_room_total') is not None else s.get('likes',0)):,}",'shares':f"{s.get('shares',0):,}",'follows':f"{s.get('follows',0):,}"}
        for key,val in values.items():
            old=self._card_last_values.get(key); self._card_last_values[key]=val
            if old!=val: self.cards[key].setText(val)
            if old is not None and old!=val and key not in ('live','likes','viewers','total_viewers','peak','unique_observed'): self.flash_card(key)

    def update_identity_columns(self):
        # Hide @username columns when the source does not provide any usernames; nickname remains visible.
        targets=[(self.chat_model,self.chat_view,2),(self.gift_model,self.gift_view,2),(self.join_model,self.join_view,2),(self.likes_model,self.likes_view,2)]
        self._update_identity_targets(targets)

    def _query_sessions_rows(self, uf, q, cat):
        """Worker thread. Load local SQLite history independently of TikTok/LIVE connection state.
        uf: streamer filter for the web version (V0.6.01); default = the desktop page's own filter.
        q (V0.6.52): search text → every session of every matching streamer (no 「最近 N 場」 limit)."""
        con=None
        try:
            con=sqlite3.connect(DB_PATH); con.execute('PRAGMA busy_timeout=5000')
            if uf is Ellipsis: uf=getattr(self,'_sessions_user_filter',None); self._sessions_query_filter=uf
            if q is Ellipsis: q=getattr(self,'_sessions_search_q','') or ''; self._sessions_query_q=q
            if cat is Ellipsis: cat=getattr(self,'_sessions_cat','') or ''; self._sessions_query_cat=cat
            sql="""SELECT s.id,s.username,COALESCE((SELECT nickname FROM user_profiles p WHERE p.username=s.username ORDER BY p.last_seen DESC LIMIT 1),NULLIF(s.streamer_name,''),s.username),s.started_at,s.ended_at,COALESCE((SELECT SUM(g.diamonds) FROM gifts g WHERE g.session_id=s.id),0),COALESCE((SELECT MAX(l.room_total) FROM likes l WHERE l.session_id=s.id),0),COALESCE(s.last_total_viewers,0),COALESCE((SELECT COUNT(*) FROM comments c WHERE c.session_id=s.id),0),s.status,s.live_start_epoch FROM sessions s """
            if uf: rows=con.execute(sql+'WHERE s.username=? COLLATE NOCASE ORDER BY COALESCE(s.live_start_epoch,0) DESC, s.id DESC',(uf,)).fetchall()
            else: rows=self._sessions_rows_where(con,sql,q,cat,None,int(self.cfg('history.limit')))      # V0.6.54 搜尋／分類篩選 → 全部場次
            # Cache nickname resolution by username so a 28 MB database does not
            # cause hundreds of repeated per-session lookups during startup.
            nickname_cache={}
            prepared=[]; mp4s=self._mp4_sizes(); conv=self._converting_sids()          # V0.6.29 MP4 大小欄（轉檔中的顯示「轉檔中」）
            for r in rows:
                sid,u,stored_name,started,ended,diam,likes,totalv,comments,status,live_epoch=r
                key=str(u or '')
                if key not in nickname_cache:
                    nickname_cache[key]=self._resolve_streamer_nickname(con,u,stored_name)
                nickname=nickname_cache[key]
                # V0.4.66: 直播總時長 = TikTok's own live start (create_time) -> end;
                #          錄製時長   = when we started monitoring -> end.
                def _ts(v):
                    try: return datetime.fromisoformat(str(v)).timestamp() if v else None
                    except Exception: return None
                end_ts=_ts(ended) if ended else (time.time() if str(status or '').upper()=='LIVE' else None)
                st_ts=_ts(started)
                record=fmt_elapsed(max(0,end_ts-st_ts)) if (end_ts and st_ts) else '--:--:--'
                try: le=float(live_epoch) if live_epoch else None
                except Exception: le=None
                duration=fmt_elapsed(max(0,end_ts-le)) if (end_ts and le) else record
                # 開始 = TikTok's live start; 錄製區間 = where our recording sits inside the live
                tk_start=le or st_ts
                if end_ts and le and end_ts>le and st_ts:
                    span=end_ts-le; p0=min(100,max(0,(st_ts-le)/span*100))
                    rng=f'{100-p0:.0f}%'          # share of the live we recorded (54%→100% = 46%)
                else: rng='--'
                prepared.append((sid,u,nickname,tk_start,ended,duration,record,rng,diam,likes,totalv,comments,status))
            prepared.sort(key=lambda r:(str(r[2]).casefold(),float(r[3] or 0)), reverse=False)
            from itertools import groupby
            out=[]
            for _name,group in groupby(prepared,key=lambda r:str(r[2]).casefold()):
                grp=list(group); grp.sort(key=lambda r:float(r[3] or 0),reverse=True)
                for sid,u,nm,started,ended,duration,record_duration,rng,diam,likes,totalv,comments,status in grp:
                    out.append((f'{int(sid):05d}',u,nm,self._fmt_session_timestamp(started) if started else '',self._fmt_session_timestamp(ended) if ended else '進行中',duration,record_duration,rng,f'{int(diam or 0):,}',f'{int(likes or 0):,}',f'{int(totalv or 0):,}',f'{int(comments or 0):,}',status,'轉檔中' if int(sid) in conv else _mp4_txt(mp4s.get(int(sid),0))))
            return out
        except Exception as e:
            self._ui_call.emit(lambda m=str(e): self.statusBar().showMessage('載入歷史資料失敗：'+m))
            return None
        finally:
            if con is not None:
                try: con.close()
                except Exception: pass

    def _query_gifters_rows(self):
        """Background refresh of the 送禮者 page: the first 500 (or everything already loaded, up to 2000) in the chosen order."""
        st = self._gf_state()
        try:
            loaded = 0 if st.pop('reset', False) else self._gf_loaded()
            if loaded > 2000: return None                    # 已經捲很深：不自動重讀，免得跳回上面
            st['gen'] += 1
            r = self._gifters_page(0, max(500, loaded), st['sort'], st['desc'], st['q'])
            st['total'] = r['total']; st['sum'] = r['sum']
            return [x[:8] for x in r['rows']]                # TK_V0.9.51 第 9 格（每位主播幾鑽）只給網頁，電腦版表格維持 8 欄
        except Exception as e:
            self._ui_call.emit(lambda m=str(e): self.statusBar().showMessage('送禮者資料載入失敗：'+m))
            return None

    def _apply_bg_rows(self, kind, rows):
        self._bg_refresh_running.discard(kind)
        if rows is None:
            if kind=='gifters' and self._gf_state().get('reset'): self._gf_reload()
            return
        if kind=='sessions':
            if getattr(self,'_sessions_query_filter',None)!=getattr(self,'_sessions_user_filter',None) or (getattr(self,'_sessions_query_q','') or '')!=(getattr(self,'_sessions_search_q','') or '') or (getattr(self,'_sessions_query_cat','') or '')!=(getattr(self,'_sessions_cat','') or ''):
                self._bg_refresh('sessions'); return       # filter / search changed while loading: reload
            self._bg_fill(kind,self.session_model,rows)
        elif kind=='gifters':
            if self._gf_state().get('reset'): self._gf_reload(); return     # V0.6.17 sort / search changed while loading
            if self._bg_fill(kind,self.gifter_model,rows): self._update_identity_targets([(self.gifter_model,self.gifter_view,1)]); self._gf_label()
        elif kind=='profiles':
            if self._bg_fill(kind,self.profile_model,rows): self._update_identity_targets([(self.profile_model,self.profile_view,0)])

    def _query_profiles_rows(self):
        con=None
        try:
            con=sqlite3.connect(DB_PATH); con.execute('PRAGMA busy_timeout=5000')
            rows=con.execute('SELECT username,nickname,sessions,comments,joins,gifts,diamonds FROM user_profiles ORDER BY diamonds DESC,gifts DESC,comments DESC LIMIT 5000').fetchall()   # V1.2.14 只列送最多的 5000 位（全部幾十萬位在畫面執行緒排序會卡十幾秒）
            return rows
        except Exception as e:
            self._ui_call.emit(lambda m=str(e): self.statusBar().showMessage('使用者資料載入失敗：'+m))
            return None
        finally:
            if con is not None:
                try: con.close()
                except Exception: pass
