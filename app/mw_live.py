"""V1.5.36 主程式瘦身：直播間、主播清單。
從 app.py 的 MainWindow 原封不動搬出來，第一次用到才載入（app.py 的 _lz）；全域變數用的是 app.py 的。
改這裡的函式內容可以直接改；要加參數，app.py 那一行也要一起改（預設值寫在 app.py）。
"""
from __future__ import annotations


class MainWindow:
    def _streamer_records(self):
        data=[]
        for i in range(self.stream_list.count()):
            it=self.stream_list.item(i); u=str(it.data(Qt.UserRole) or '')
            if not u: continue
            data.append({'username':u,'name':self.streamer_names.get(u,u),'enabled':True,'priority':u in self.priority_streamers,'novideo':u in getattr(self,'novideo_streamers',set())})
        return data

    def _streamer_last_live(self, max_age):
        """username -> epoch of the last live (end, or start if still open). Cached for a minute."""
        cache=getattr(self,'_last_live_cache',None)
        if cache and time.time()-cache[0]<max_age: return cache[1]
        if cache and max_age>0 and threading.current_thread() is threading.main_thread():   # TK_V0.8.34.021 畫面執行緒：先回上次的，背景重算（要最新的 max_age=0 照舊當場算）
            if not self.__dict__.get('_sll_run'):
                self._sll_run=True; before=cache
                def _sll(before=before):
                    try:
                        out=self._streamer_last_live_calc(store=False)
                        if getattr(self,'_last_live_cache',None) is before: self._last_live_cache=(time.time(),out[0]); self._session_counts=out[1]   # 中途被清掉（例如剛合併）：不要用舊的蓋回去
                    except Exception: pass
                    finally: self._sll_run=False
                threading.Thread(target=_sll,name='TikLiveLastLive',daemon=True).start()
            return cache[1]
        return self._streamer_last_live_calc()

    def _streamer_last_live_calc(self, store):
        out={}
        con=None
        try:
            con=sqlite3.connect(DB_PATH); con.execute('PRAGMA busy_timeout=2000')
            counts={}
            for u,started,ended,n in con.execute('SELECT username,MAX(started_at),MAX(ended_at),COUNT(*) FROM sessions GROUP BY username'):
                counts[str(u)]=int(n or 0)
                best=None
                for v in (ended,started):
                    try:
                        t=datetime.fromisoformat(str(v)).timestamp() if v else None
                        if t and (best is None or t>best): best=t
                    except Exception: pass
                if best: out[str(u)]=best
        except Exception: pass
        finally:
            if con is not None:
                try: con.close()
                except Exception: pass
        if not store:
            try: return (out,counts)
            except Exception: return (out,{})
        self._last_live_cache=(time.time(),out)
        try: self._session_counts=counts
        except Exception: pass
        return out

    def _roster_pins(self):
        """TK_V0.8.34 你親手排過位置的主播（_DB_SSD\\roster_pin.json）：3 天／7 天沒開播也不自動排到最後."""
        c=self.__dict__.get('_rpin')
        if c is None:
            try: c=set(str(x) for x in json.loads((Path(PACKAGE_ROOT)/'_DB_SSD'/'roster_pin.json').read_text(encoding='utf-8')) or [])
            except Exception: c=set()
            self.__dict__['_rpin']=c
        return c

    def _roster_pins_save(self, pins):
        self.__dict__['_rpin']=set(pins)
        try:
            p=Path(PACKAGE_ROOT)/'_DB_SSD'/'roster_pin.json'; p.parent.mkdir(parents=True,exist_ok=True); tp=p.with_suffix('.tmp')
            tp.write_text(json.dumps(sorted(pins),ensure_ascii=False),encoding='utf-8'); os.replace(tp,p)
        except Exception: pass

    def _streamer_reorder(self, uid, target):
        ids=[str(self.stream_list.item(i).data(Qt.UserRole) or '') for i in range(self.stream_list.count())]
        if uid==target or uid not in ids or target not in ids: return
        i=ids.index(uid); j=ids.index(target); ids.pop(i); ids.insert(j,uid)
        try: self._roster_pins_save(set(self._roster_pins())|{uid})            # TK_V0.8.34 親手拖過的不自動往後移
        except Exception: pass
        self._apply_roster_order(ids)
        self.statusBar().showMessage(f'已將 {self.streamer_names.get(uid,uid)} 移到第 {j+1} 位')

    def _streamer_context_menu(self, uid, gpos):
        menu=QMenu(self); name=self.streamer_names.get(uid,uid)
        hdr=menu.addAction(f'{name}　@{uid}'); hdr.setEnabled(False); menu.addSeparator()
        a_edit=menu.addAction('✎ 編輯主播資訊')
        pr=uid in self.priority_streamers
        a_pr=menu.addAction('☆ 取消重點標記' if pr else '★ 標記為重點（優先連線）')
        a_nick=menu.addAction('⟳ 重新查詢暱稱')
        a_open=menu.addAction('▶ 切換到這個直播') if self.engine_status.get(uid)=='LIVE' else None
        a_hist=menu.addAction('🕘 歷史紀錄（這位主播的所有場次）')
        a_web=menu.addAction('🌐 用瀏覽器開啟主頁')
        a_deep=menu.addAction('🔬 深度連線測試（15 種方式）')
        menu.addSeparator(); a_del=menu.addAction('✖ 刪除主播（只移除監控，歷史保留）')
        nv=uid in getattr(self,'novideo_streamers',set())
        a_nv=menu.addAction('🎬 恢復錄影片' if nv else '🎧 只錄聲音（照常監控，不錄 MP4）')   # V0.6.59
        a_va=menu.addAction('🎞 刪除所有 MP4（紀錄、錄音保留）')                          # V0.6.22
        a_purge=menu.addAction('⛔ 刪除直播間所有訊息（全部紀錄＋檔案，移除監控）')   # V0.6.21
        ch=menu.exec(gpos)
        if ch is a_nv:
            self._novideo_quick(uid)                                         # V0.6.62 直接問這一位，不用再從清單選
            return
        if ch is a_va: self.delete_videos_dialog(uid, 0); return
        if ch is a_purge: self.delete_streamer_purge_dialog(uid); return
        if ch is a_deep: self._deep_start([uid]); self.open_deep_test(); return
        if ch is a_edit: self.begin_streamer_edit(uid)
        elif ch is a_pr: self.toggle_priority_streamer(uid); self.rebuild_streamer_manager_page()
        elif ch is a_nick: self._nick_pending.add(uid); self._fetch_nicknames([uid],force=True)
        elif a_open is not None and ch is a_open: self._streamer_activate(uid)
        elif ch is a_web: self.open_streamer_profile(uid)
        elif ch is a_hist: self.show_streamer_history(uid)
        elif ch is a_del: self.delete_streamer_record(uid)

    def _bg_then(self, fn, cb):
        """V0.7.42.016 在背景執行 fn（會讀硬碟／連網路的），做完回畫面執行緒呼叫 cb(結果或例外)；畫面不會卡."""
        def work():
            try: r = fn()
            except Exception as ex: r = ex
            try: self._ui_call.emit(lambda r=r: cb(r))
            except Exception: pass
        threading.Thread(target=work, daemon=True).start()

    def _lv_page(self):
        """V0.6.91 實驗工作區 → 等級整理：標了保存等級的場次；-2／-1 可以一次刪 MP4（先截 20 張圖、只刪 MP4，其他全部留著）."""
        w = QWidget(); root = QVBoxLayout(w); root.setContentsMargins(8, 6, 8, 6); root.setSpacing(6)
        t = QLabel('等級整理'); t.setObjectName('title'); root.addWidget(t)
        sub = QLabel('回放、影片快速瀏覽裡標過「保存等級」的場次。-2／-1 可以一次刪 MP4：每場先截 60 張圖（5%～100%），歷史紀錄回放時就看得到；只刪 MP4，留言、禮物、M4A 錄音、截圖、片段、剪輯成品全部留著。+1／+2 可以「轉出」：同樣先確認 20 張圖，再把 MP4 移到那顆硬碟的「TIKTOK LIVE OUTPUT」資料夾（同一顆硬碟，幾乎不花時間），之後自己搬到冷儲存硬碟。')
        sub.setWordWrap(True); sub.setStyleSheet(f'color:{THEME["subtext"]}'); root.addWidget(sub)
        dk = QLabel(''); dk.setTextFormat(Qt.RichText); dk.setWordWrap(True); dk.setVisible(False); root.addWidget(dk)   # V0.7.42.022 硬碟幾天會滿
        def dk_show(d):
            if not isinstance(d, dict) or not d.get('disks'): dk.setVisible(False); return
            TB = lambda b: f'{b / 1e12:.2f} TB' if b >= 1e12 else f'{b / 1e9:.0f} GB'; parts = []
            for x in d['disks']:
                col = {'bad': '#ff6577', 'warn': '#f0ad4e'}.get(x.get('level') or '', THEME['subtext'])   # V0.7.42.025 跟手機／網頁同一個標準
                io_ = (f"每天{'錄進' if x['ssd'] else '搬進'} {TB(x['in_day'])}、{'搬出' if x['ssd'] else '刪掉'} {TB(x['out_day'])}" if x.get('in_day') is not None else '')   # TK_V1.0.89
                parts.append(f"<b>💽 {x['d']}{'（SSD）' if x['ssd'] else ''}</b> 剩 {TB(x['free'])} · " + (f"<span style='color:{col}'><b>約 {x['days']:g} 天</b>會滿</span>（" + (io_ + f" → 淨多用 {TB(x['per_day'] or 0)}" if io_ else f"每天多用 {TB(x['per_day'] or 0)}") + "）" if x['days'] is not None else ('⏳ 記錄中，6 小時後才能預測' if x['wait'] else ('不會滿（' + io_ + '，出去的比進來的多）' if io_ else '最近沒有越來越滿'))))
            S_ = d.get('sug') or {}; tip = ''
            if S_ and ((S_.get('lv') or {}).get('n') or S_.get('yt')):
                tip = ("<br><span style='color:#ff6577'>⚠ 空間快不夠了，可以先處理：</span>" + '、'.join(([f"-2／-1 等級的 MP4 {S_['lv']['n']} 場（{TB(S_['lv']['b'])}）"] if S_['lv']['n'] else []) + ([f"已經上傳好 YouTube 的 {S_['yt']} 場（YouTube 上傳頁）"] if S_.get('yt') else [])) + '。程式不會自己刪。')
            dk.setText('　'.join(parts) + tip); dk.setVisible(True)
        def dk_safe(d):
            try: dk_show(d)
            except RuntimeError: pass                                           # 頁面已經關掉
        self._bg_then(self._dkf_info, dk_safe)
        lvr = QHBoxLayout(); LV = {}; st = {'R': [], 'cats': [], 'lv': -2, 'was': False}
        for k in (-2, -1, 0, 1, 2):
            b = QPushButton(); b.setCheckable(True); b.setMinimumHeight(52); lvr.addWidget(b, 1); LV[k] = b
            b.clicked.connect(lambda _c=False, k=k: (st.__setitem__('lv', k), fill()))
        root.addLayout(lvr)
        bar = QHBoxLayout(); so = QComboBox(); [so.addItem(a, b) for a, b in (('依主播', 'u'), ('依分類', 'c'), ('新→舊', 'n'), ('舊→新', 'o'), ('MP4 大→小', 'b'))]
        ba = QPushButton('全選'); bn = QPushButton('全不選'); rf = QPushButton('↻'); info = QLabel(''); go = QPushButton('🗑 刪除勾選場次的 MP4'); go.setStyleSheet('QPushButton{color:#ff6577;font-weight:700}')
        for x in (so, ba, bn, rf): bar.addWidget(x)
        bar.addWidget(info, 1); bar.addWidget(go); root.addLayout(bar)
        job = QLabel(''); job.setWordWrap(True); job.hide(); root.addWidget(job)
        tb = QTableWidget(0, 6); tb.setHorizontalHeaderLabels(['主播', '場次', '開播', '分類', 'MP4', '20 張圖']); tb.verticalHeader().setVisible(False); tb.setEditTriggers(QAbstractItemView.NoEditTriggers)
        tb.setSelectionBehavior(QAbstractItemView.SelectRows); hh = tb.horizontalHeader(); hh.setSectionResizeMode(QHeaderView.ResizeToContents); hh.setSectionResizeMode(0, QHeaderView.Stretch); root.addWidget(tb, 1)
        tb.cellDoubleClicked.connect(lambda r, c: self.open_history_tab(tb.item(r, 0).data(Qt.UserRole)) if tb.item(r, 0) else None)
        catn = lambda cid: next((c['name'] for c in st['cats'] if c['id'] == cid), '未分類')
        def shown():
            R = [x for x in st['R'] if x['lv'] == st['lv']]; k = so.currentData()
            if k == 'c': R.sort(key=lambda x: (catn(x['cat']) == '未分類', catn(x['cat']), x['name'], -x['t']))
            elif k == 'n': R.sort(key=lambda x: -x['t'])
            elif k == 'o': R.sort(key=lambda x: x['t'])
            elif k == 'b': R.sort(key=lambda x: -x['mp4'])
            else: R.sort(key=lambda x: (x['name'], -x['t']))
            return R
        def fill():
            for k, b in LV.items():
                n = [x for x in st['R'] if x['lv'] == k]; nm, col = self.HIST_LV[k]; on = st['lv'] == k
                b.setChecked(on); b.setText(f"{k:+d} {nm}\n{len(n)} 場 · {sum(x['mp4'] for x in n) / 1e9:.2f} GB" if k else f"0 {nm}\n{len(n)} 場 · {sum(x['mp4'] for x in n) / 1e9:.2f} GB")
                b.setStyleSheet(f'QPushButton{{border:2px solid {col};border-radius:10px;font-weight:800;color:{"#111" if on else col};background:{col if on else "transparent"}}}')
            keep = st['lv'] == 0; out = st['lv'] > 0; R = shown(); tb.setRowCount(len(R))   # V0.7.22 +1／+2：轉出
            for i, x in enumerate(R):
                it = QTableWidgetItem(x['name'] + (f"  ⭐{x['fav']}" if x.get('fav') else '')); it.setData(Qt.UserRole, x['sid'])   # V0.7.42.033 有收藏：刪除時會跳過
                if x.get('fav'): it.setToolTip(f"這場有 {x['fav']} 段 ⭐ 收藏：刪 MP4 時會跳過（要刪請先取消收藏）")
                if not keep and x['mp4'] and not x['busy']: it.setFlags(it.flags() | Qt.ItemIsUserCheckable); it.setCheckState(Qt.Unchecked)
                tb.setItem(i, 0, it); tb.setItem(i, 1, QTableWidgetItem(f"#{x['sid']:05d}"))
                tb.setItem(i, 2, QTableWidgetItem(datetime.fromtimestamp(x['t']).strftime('%Y-%m-%d %H:%M') if x['t'] else '')); tb.setItem(i, 3, QTableWidgetItem(catn(x['cat'])))
                tb.setItem(i, 4, QTableWidgetItem('直播中' if x['busy'] else (f"{x['mp4'] / 1e9:.2f} GB" if x['mp4'] else ('📦 已轉出' if x.get('out') else 'MP4 已刪'))))
                sh_ = QTableWidgetItem('📷 已截 ✔' if x.get('sh') else (('📷 轉出前先截' if out else '📷 刪前先截') if x['mp4'] else '—')); sh_.setForeground(QColor('#45d483' if x.get('sh') else '#f0ad4e')); tb.setItem(i, 5, sh_)   # V0.7.19
            go.setEnabled(not keep); go.setToolTip('0 未分類：先不處理' if keep else ('先確認 20 張圖，再把 MP4 移到那顆硬碟的 TIKTOK LIVE OUTPUT 資料夾' if out else ''))
            go.setText('📦 轉出勾選場次的 MP4' if out else '🗑 刪除勾選場次的 MP4'); go.setStyleSheet('QPushButton{color:#4dc9ff;font-weight:700}' if out else 'QPushButton{color:#ff6577;font-weight:700}')
            info.setText('0 未分類：先不處理（雙擊一場打開回放）' if keep else f'{len(R)} 場（勾選要{"轉出" if out else "刪"}的；雙擊一場打開回放）')
        def load():
            def wk():
                try: d = self._lv_rows()
                except Exception: d = {'rows': [], 'cats': []}
                def ui(d=d):
                    try: st['R'] = d.get('rows') or []; st['cats'] = d.get('cats') or []; fill()
                    except RuntimeError: pass
                self._ui_call.emit(ui)
            threading.Thread(target=wk, daemon=True).start()
        def checked(): return [tb.item(i, 0).data(Qt.UserRole) for i in range(tb.rowCount()) if tb.item(i, 0) and tb.item(i, 0).checkState() == Qt.Checked]
        def setall(on):
            for i in range(tb.rowCount()):
                it = tb.item(i, 0)
                if it and (it.flags() & Qt.ItemIsUserCheckable): it.setCheckState(Qt.Checked if on else Qt.Unchecked)
        def ready(ids, act):                                                    # V0.7.22 20 張還沒截好的：自動取消勾選、排進批量截 20 張；只處理準備好的
            R_ = {x['sid']: x for x in st['R']}; bad = [i for i in ids if not R_.get(i, {}).get('sh')]
            if not bad: return ids
            for i in range(tb.rowCount()):
                it = tb.item(i, 0)
                if it and it.data(Qt.UserRole) in bad: it.setCheckState(Qt.Unchecked)
            try: self._shp_add(bad, front=True)
            except Exception: pass
            ok = [i for i in ids if i not in bad]
            QMessageBox.information(self, '整理 MP4', f'{len(bad)} 場的 20 張圖還沒截好，已自動取消勾選，先排進「批量截 20 張」（截好後再勾就可以{act}）：\n' + '、'.join(f"#{i:05d} {R_.get(i, {}).get('name', '')}" for i in bad[:8]) + ('…' if len(bad) > 8 else '') + (f'\n\n這次只{act}已準備好的 {len(ok)} 場。' if ok else f'\n\n這次先不{act}。'))
            return ok
        def delete():
            if st['lv'] == 0: return
            if st['lv'] > 0: return export()
            ids = checked()
            if not ids: QMessageBox.information(self, '等級整理', '還沒有勾選（只有還有 MP4 的場次能勾）'); return
            ids = ready(ids, '刪')
            if not ids: return
            gb = sum(x['mp4'] for x in st['R'] if x['sid'] in ids) / 1e9; what = f'{len(ids)} 場的 MP4（{gb:.2f} GB）'
            for title, msg, order in (('刪除 MP4（1/3）', f'要刪除 {what} 嗎？\n\n每場會先截 60 張圖（原檔 MP4 不完整的用 20 張），歷史紀錄回放時還看得到畫面。\n只刪 MP4：留言、禮物、M4A 錄音、截圖、片段、剪輯成品全部保留。', ('del', 'cancel')),
                                      ('刪除 MP4（2/3）', '再確認一次：MP4 刪除後沒辦法還原。', ('cancel', 'del')),
                                      ('刪除 MP4（3/3）', f'最後確認：刪除 {what}？', ('cancel', 'keep', 'del') )):
                if not self._confirm_delete_step(title, msg, order): self.statusBar().showMessage('已取消刪除', 3000); return
            try: self.history_player.stop(); self.history_player.setSource(QUrl())         # 放開正在播的檔案
            except Exception: pass
            try: self._vb_release()
            except Exception: pass
            r = self._lv_delete(ids); QMessageBox.information(self, '等級整理', r.get('message', ''))
            if r.get('ok'): st['was'] = True; poll.start()
        def export():                                                           # V0.7.22 轉出（冷儲存）
            ids = checked()
            if not ids: QMessageBox.information(self, '整理 MP4', '還沒有勾選（只有還有 MP4 的場次能勾）'); return
            ids = ready(ids, '轉出')
            if not ids: return
            gb = sum(x['mp4'] for x in st['R'] if x['sid'] in ids) / 1e9
            if QMessageBox.question(self, '轉出 MP4（冷儲存）', f'要轉出 {len(ids)} 場的 MP4（{gb:.2f} GB）嗎？\n\n每場會先確認 20 張圖（沒有就先截，截不到的那場不轉出）。\n只把 MP4 移到同一顆硬碟的「TIKTOK LIVE OUTPUT」資料夾（同一顆硬碟，很快）；留言、禮物、M4A、截圖、片段、剪輯成品全部留著。\n之後再用檔案總管把整個資料夾搬到冷儲存硬碟。') != QMessageBox.Yes: return
            try: self.history_player.stop(); self.history_player.setSource(QUrl())         # 放開正在播的檔案
            except Exception: pass
            try: self._vb_release()
            except Exception: pass
            r = self._lv_export(ids); QMessageBox.information(self, '整理 MP4', r.get('message', ''))
            if r.get('ok'): st['was'] = True; poll.start()
        def tick():
            s_ = self._lv_state(); o_ = s_.get('mode') == 'out'
            if s_.get('running'):
                job.show(); job.setText(f"⏳ 正在{'轉出' if o_ else '處理'} {s_['done']}/{s_['total']} 場{'：' + s_['cur'] if s_.get('cur') else ''}（先截 60 張圖，再{'把 MP4 移到 TIKTOK LIVE OUTPUT' if o_ else '刪 MP4'}）"); return
            poll.stop()
            if st['was']:
                st['was'] = False; job.show(); sk = s_.get('skip') or []
                job.setText((f"✔ 完成：{s_.get('ok', 0)} 場的 MP4 移到 TIKTOK LIVE OUTPUT（{int(s_.get('bytes') or 0) / 1e9:.2f} GB）" + (f"\n位置：{'、'.join(s_.get('dirs') or [])}" if s_.get('dirs') else '') if o_ else f"✔ 完成：{s_.get('ok', 0)} 場刪掉 MP4，省下 {int(s_.get('bytes') or 0) / 1e9:.2f} GB") + (f"\n{len(sk)} 個沒處理：{'；'.join(sk[:3])}{'…' if len(sk) > 3 else ''}" if sk else '')); load()
        poll = QTimer(w); poll.setInterval(2000); poll.timeout.connect(tick)
        so.currentIndexChanged.connect(lambda _i: fill()); ba.clicked.connect(lambda: setall(True)); bn.clicked.connect(lambda: setall(False)); rf.clicked.connect(load); go.clicked.connect(delete)
        self._lw_load = load; QTimer.singleShot(800, load)
        if self._lv_state().get('running'): st['was'] = True; poll.start()
        return w

    def _bg_prio_section(self):
        """TK_V0.8.34.011 背景工作優先順序（越上面越優先；下面的遇到上面的在跑或電腦忙會自己讓）."""
        it = []
        def add(k, title, on, sub):
            it.append({'id': 'prio_' + k, 'state': 'run' if on else 'wait', 'cancel': False, 'text': title, 'sub': sub})
        try: nrec = len(getattr(self, 'video_recorders', {}) or {}); nlive = sum(1 for v in (getattr(self, 'engine_status', {}) or {}).values() if v == 'LIVE')
        except Exception: nrec = nlive = 0
        add('rec', '① 監控、錄影、錄音', True, f'永遠最優先：{nlive} 位在播、{nrec} 部在錄影')
        try: q = _merge_queue(); conv = [x for x in _mq_act_t(q) if x]; nq = len(q.get('waiting') or [])
        except Exception: conv, nq = [], 0
        add('conv', '② 轉成 MP4', bool(conv), (f'{len(conv)} 部在轉' if conv else '沒有在轉') + (f'、{nq} 部排隊' if nq else ''))
        try: sb = self._stt_busy(); sq = len(self._stt_queued())
        except Exception: sb, sq = set(), 0
        add('stt', '③ 語音轉字幕', bool(sb), (f'{len(sb)} 場在轉' if sb else '沒有在轉') + (f'、{sq} 場排隊' if sq else ''))
        lane = getattr(QApplication.instance(), '_tlm_hdd_lane', None); mv = bool(lane is not None and not getattr(lane, 'dead', False) and getattr(lane, 'cur', None))
        add('lane', '④ 搬檔到影片庫硬碟', mv, '正在搬' if mv else '沒有在搬')
        try: ec = self._edit_state().get('cur')
        except Exception: ec = None
        add('edit', '⑤ 剪輯輸出（你按的）', bool(ec), f"#{int(ec['sid']):05d} 在剪" if ec else '沒有在剪')
        try:
            ys = self._yt_state(); yc = ys.get('cur'); ym = str(ys.get('msg') or '')
            add('yt', '⑥ YouTube 上傳', bool(yc), (f"#{int(yc['sid']):05d} 上傳中" if yc else (ym or ('沒開' if not self.cfg('yt.on') else '待命'))) + '｜影片庫硬碟忙時自動放慢／暫停')
        except Exception: pass
        try: shp = self._shp_state().get('cur')
        except Exception: shp = None
        add('shp', '⑦ 預覽圖、批量截圖', bool(shp), ('批量截圖中' if shp else '照排隊慢慢做') + '｜你正在看檔案總管時先讓畫面上的')
        try:
            hs = self._hl_state(); hc = hs.get('cur')
            add('hl', '⑧ 精選（最低優先）', bool(hc), (f"#{int(hc['sid']):05d} 分析中" if hc else (str(hs.get('wait') or '') or '待命')) + f"｜CPU>{self.cfg('hl.max_cpu')}%、顯示卡>{self.cfg('hl.max_gpu')}%、硬碟>{self.cfg('hl.max_disk')}% 就停")
        except Exception: pass
        return {'key': 'prio', 'title': '🧭 背景工作優先順序', 'note': '越上面越優先；下面的遇到上面的在跑、或電腦忙，會自己放慢或先停', 'items': it}

    def _bg_status(self):
        nm = lambda u: self.streamer_names.get(u, u)
        def sname(sid):
            try:
                r = self._web_db('SELECT username FROM sessions WHERE id=?', (int(sid),)); return nm(r[0][0]) if r else ''
            except Exception: return ''
        S = []
        try:                                                                    # TK_V0.8.18.001 C 槽守門員
            g = self._cg2_info(); lv = int(g.get('level') or 0); fr = g.get('free'); fl = g.get('floor'); eta = g.get('eta')
            itc = [{'id': 'cg', 'state': 'run' if lv else 'wait', 'cancel': False,
                    'text': ('✔ 正常' if not lv else f'⚠ 第 {lv} 級') + (f'　C 剩 {fr / 1e9:,.0f} GB（保留 {fl / 1e9:,.0f} GB）' if fr is not None and fl else ''),
                    'sub': (f"每小時少 {float(g.get('rate') or 0) * 3600 / 1e9:.1f} GB" if g.get('rate') else 'C 沒有在變少') + (f'，約 {eta / 3600:.1f} 小時後低於保留空間' if eta else '') +
                           ({1: '｜不急的背景工作先停', 2: '｜不急的先停＋搬到 E 全速', 3: '｜每分鐘停一位錄到 C 的影片（錄音照常）'}.get(lv, ''))}]
            for x in g.get('stopped') or []: itc.append({'id': 'cgs_' + x['u'], 'state': 'wait', 'cancel': False, 'text': f"⏸ {x['name']} 的影片先停", 'sub': 'C 空出來 10 分鐘後自動接著錄'})
            S.append({'key': 'cguard', 'title': '🛡 C 槽守門員', 'note': 'C 絕對不能滿：每分鐘看一次（設定 → 錄音「🛡 C 槽守門員」）', 'items': itc})
        except Exception: pass
        es = self._edit_state()                                                 # 剪輯輸出
        with es['lock']: cur = dict(es.get('cur') or {}); q = [dict(j) for j in es['q']]
        it = []; sigs = {}
        for j in ([cur] if cur else []) + q: sigs[j.get('sig')] = sigs.get(j.get('sig'), 0) + 1
        def edtxt(j): return f"#{int(j['sid']):05d} {sname(j['sid'])}：剪 {j.get('n', len(j.get('segs') or []))} 段（" + '、'.join(t for t, on in (('每段分開', j.get('split')), ('合併成一部', j.get('merge'))) if on) + '）'
        if cur: it.append({'id': cur['eid'], 'state': 'run', 'text': edtxt(cur), 'sub': f"{cur.get('msg', '')}（{cur.get('done', 0)}/{cur.get('total', 0)}）", 'pct': round(cur.get('done', 0) / max(1, cur.get('total', 0)) * 100), 'cancel': True, 'dup': sigs.get(cur.get('sig'), 0) > 1})
        for j in q: it.append({'id': j['eid'], 'state': 'wait', 'text': edtxt(j), 'sub': '排隊中', 'cancel': True, 'dup': sigs.get(j.get('sig'), 0) > 1})
        S.append({'key': 'edit', 'title': '✂ 剪輯輸出', 'note': '取消正在輸出的：剪好的那幾段會留著', 'items': it})
        st = _stt_state(); it = []                                              # 語音轉字幕
        for c in self._stt_info().get('lanes') or []:                         # V0.6.97 手動全速／背景低功耗 兩條線
            it.append({'id': str(c['sid']), 'state': 'run', 'text': f"#{int(c['sid']):05d} {c.get('name', '')}", 'sub': f"{c.get('how', '')} · {c.get('stage', '')} {float(c.get('pct') or 0):.0f}%" + (f"，還要約 {fmt_elapsed(c['eta'])}" if c.get('eta') else ''), 'pct': float(c.get('pct') or 0), 'cancel': True})
        for j in self._stt_queued(): it.append({'id': str(j['sid']), 'state': 'wait', 'text': f"#{int(j['sid']):05d} {j.get('name', '')}", 'sub': '⚡ 手動排隊（全速、先轉）' if j.get('manual') else '🌙 背景排隊（低功耗）', 'cancel': True})
        if (self.__dict__.get('_sttx_st') or {}).get('running'): it.append({'id': 'sttx', 'state': 'run', 'cancel': False, 'text': '🔎 字幕抄進搜尋庫', 'sub': '背景、不忙才做，一次最多 40 場'})   # TK_V1.0.47
        if (st.get('install') or {}).get('state') not in (None, 'idle', 'done', 'error'): it.append({'id': 'install', 'state': 'run', 'text': '下載語音轉字幕需要的檔案', 'sub': str(st['install'].get('msg', '')), 'cancel': False})
        try:                                                                    # V0.7.06 批量截 20 張
            sp = self._shp_state(); it2 = []
            with sp['lock']: q_ = [dict(x) for x in sp['q']]; c_ = dict(sp['cur']) if sp.get('cur') else None
            if c_: it2.append({'id': str(c_['sid']), 'state': 'run', 'text': f"#{c_['sid']:05d} {c_.get('name', '')}", 'sub': ('等檔案總管的預覽圖先做（你分級要看的優先）…' if c_.get('wait') == 'vgi' else ('等搬檔到 E 槽完成…' + ('（清倉模式：搬檔優先）' if self.cfg('rec.catchup') else '')) if c_.get('wait') else '截 20 張中') + ('（下播後自動）' if c_.get('auto') else ''), 'cancel': False})
            for k_, x_ in enumerate(q_[:300]):
                it2.append({'id': str(x_['sid']), 'state': 'wait', 'text': f"#{x_['sid']:05d} {self._shp_name(x_['sid']) if k_ < 20 else ''}".rstrip(), 'sub': '下播後自動' if x_.get('auto') else '以前的場次', 'cancel': True})
            if len(q_) > 300: it2.append({'id': 'more', 'state': 'wait', 'text': f'…還有 {len(q_) - 300} 場', 'sub': '', 'cancel': False})
            s6 = self.__dict__.get('_s60') or {}; c6 = s6.get('cur')                # TK_V0.9.23 −2 的場次截 60 張
            if c6:
                rg = (self._shot_regen_state().get(int(c6['sid'])) or {})
                it2.insert(0, {'id': 's60', 'state': 'run', 'text': f"#{int(c6['sid']):05d} {c6.get('name', '')}", 'sub': f"要刪的場次先截 60 張：{rg.get('done', 0)}/60", 'cancel': False})
            if s6.get('running') and int(s6.get('left') or 0) > (1 if c6 else 0): it2.append({'id': 's60q', 'state': 'wait', 'text': f"還有 {int(s6['left']) - (1 if c6 else 0)} 場 −2 要截 60 張", 'sub': '一場一場來；批量截 20 張、刪除、搬檔到 E 槽時先等', 'cancel': False})
        except Exception: it2 = []
        try:                                                                    # V0.7.20 閒置時先做 v2 縮圖
            vi = self._vgi_info(); it3 = []
            for c3 in vi.get('jobs') or []:
                w3 = str(c3.get('wait') or ''); run3 = not w3 or w3.startswith('🧪') or w3.startswith('CPU 忙：用閒置')   # TK_V0.9.55 「整段一次做」是正在做，不是在等
                it3.append({'id': str(c3['sid']), 'state': 'run' if run3 else 'wait', 'text': f"#{c3['sid']:05d} {c3.get('name', '')}", 'sub': ('做縮圖中' + (f"：{w3}" if w3 else '') if run3 else f"等電腦閒下來：{w3}") + (f"（第 {c3['done'] + 1}/{c3['total']} 個檔）" if w3.startswith('🧪') else f"（{c3['done']}/{c3['total']} 張）"), 'pct': c3['done'] / max(1, c3['total']) * 100, 'cancel': False})
            if vi['on'] and vi['left']: it3.append({'id': 'vgi', 'state': 'wait', 'text': f"還有 {vi['left']} 場排隊", 'sub': '同時做幾部：設定 → 錄影「檔案總管預覽圖：同時做幾部」', 'cancel': False})
            elif False: it3.append({'id': 'vgi', 'state': 'wait', 'text': f"還有 {vi['left']} 場等電腦閒下來再做", 'sub': '', 'cancel': False})
            try:                                                                # TK_V0.9.62 冗餘檔／舊檔：每 10 秒一格的預覽
                OP = self._old_pv_state(); it4 = []; cu = OP.get('cur')
                if cu:
                    J4 = OP['jobs'].get(cu) or {}; d4 = float(J4.get('dur') or 0); dn4 = float(J4.get('done') or 0)
                    it4.append({'id': 'opv', 'state': 'run' if J4.get('state') == 'run' else 'wait', 'text': Path(str(J4.get('path') or '')).name, 'sub': (str(J4.get('msg') or '') + (f'（{int(dn4 // 60)}/{int(d4 // 60)} 分鐘）' if d4 else '')), 'pct': dn4 / d4 * 100 if d4 else 0, 'cancel': False})
                q4 = len(OP.get('q') or []); oa = self.__dict__.get('_orphpv') or {}
                if q4: it4.append({'id': 'opvq', 'state': 'wait', 'text': f'還有 {q4} 部排隊', 'sub': f"冗餘檔共 {oa.get('all', '?')} 部、還沒做好 {oa.get('left', '?')} 部；一次做一部、電腦忙時先等", 'cancel': False})
                S.append({'key': 'opv', 'title': '▦ 冗餘檔：每 10 秒一格預覽', 'note': '放超過 14 天、沒有場次紀錄的 MP4（檔案總管「冗餘」）；顯示卡解碼、只解關鍵畫面，做好的存在 C 槽（最多 5 GB）', 'items': it4})
            except Exception: pass
            S.append({'key': 'vgi', 'title': '▦ 影片快速瀏覽：先做縮圖', 'note': '電腦閒著才做（每 30 秒一張，1／2／5 分直接用同一批，留 2 個月）；同時做好幾部，某一部 1 分鐘沒進度就先換下一部；設定 → 錄影 可以關', 'items': it3})
        except Exception: pass
        try:                                                                    # TK_V0.9.87 📱 手機錄屏：限速複製、聲音比對、手機場次處理
            CS = self._phr_cstate(); MS = self.__dict__.get('_phr_ms') or {}; PS = self.__dict__.get('_phr_ps') or {}; it5 = []
            c5 = CS.get('cur')
            if c5:
                MBs = round((CS.get('ar') or 0) / 1048576, 1)
                it5.append({'id': 'phrc', 'state': 'run', 'text': f"複製 {c5.get('name', '')}", 'sub': f"{(c5.get('done') or 0) / 1e9:.2f} / {(c5.get('size') or 0) / 1e9:.2f} GB · {CS.get('mbps') or 0} MB/s" + (f"（影片庫硬碟忙碌 {CS['busy']:.0f}%，目標 ≤ {CS.get('tgt')}%）" if CS.get('busy') is not None else ''),
                            'pct': (c5.get('done') or 0) / max(1, c5.get('size') or 1) * 100, 'cancel': False})
            qn5 = max(0, len(CS.get('q') or []) - (1 if c5 else 0))
            if qn5: it5.append({'id': 'phrq', 'state': 'wait', 'text': f"還有 {qn5} 個排隊複製", 'sub': f"剩 {sum(x['size'] - x.get('done', 0) for x in CS['q']) / 1e9:.1f} GB；照影片庫硬碟忙碌度自動調速", 'cancel': False})
            try:                                                                # TK_V1.0.07 手機直接上傳：正在收的／中斷的
                now5 = time.time()
                for x5 in list(self._pup_db()['items'].values()):
                    if x5.get('done') or now5 - float(x5.get('tl') or x5.get('t') or 0) > 86400: continue
                    try: g5 = Path(x5['part']).stat().st_size
                    except Exception: g5 = 0
                    ag5 = now5 - float(x5.get('tl') or x5.get('t') or now5); sz5 = max(1, int(x5.get('size') or 1))
                    live5 = ag5 < 60
                    it5.append({'id': 'pup' + str(x5.get('id')), 'state': 'run' if live5 else 'wait', 'text': f"📤 手機上傳 {x5.get('name', '')}",
                                'sub': f"{g5 / 1e9:.2f} / {sz5 / 1e9:.2f} GB · " + (f"{int(ag5)} 秒前收到資料" if live5 else f"已經 {int(ag5 // 60)} 分鐘沒收到（手機可能切走或關掉了；回到上傳頁會接著傳）") + (' · 存到 E 槽' if x5.get('dest') == 'hdd' else ''),
                                'pct': g5 / sz5 * 100, 'cancel': False})
            except Exception: pass
            if MS.get('running'): it5.append({'id': 'phrm', 'state': 'run', 'text': '🔍 聲音比對', 'sub': str(MS.get('msg') or ''), 'cancel': False})
            nw5 = sum(1 for x in self._phr_db()['items'].values() if x.get('st') == 'wait')
            if nw5: it5.append({'id': 'phrw', 'state': 'wait', 'text': f'還有 {nw5} 支等聲音比對', 'sub': '一次一支、電腦閒著才做', 'cancel': False})
            if PS.get('running'): it5.append({'id': 'phrp', 'state': 'run', 'text': '📼 手機場次處理', 'sub': str(PS.get('msg') or ''), 'cancel': False})
            S.append({'key': 'phr', 'title': '📱 手機錄屏', 'note': '工具 → 手機錄屏；手機直接上傳、從外接硬碟限速複製、用聲音找出是哪一場', 'items': it5})
        except Exception: pass
        try:                                                                    # V0.7.35 MP4 修復
            mf = self._mp4fix_info(); it4 = []
            if mf['cur']: c4 = mf['cur']; it4.append({'id': str(c4['sid']), 'state': 'run', 'text': f"#{c4['sid']:05d} {c4.get('name', '')}　{c4.get('nm', '')}", 'sub': ('切掉後面重複的部分' if c4.get('mode') == 'cut' else '重新整理時間軸') + f"：{c4.get('msg', '')}", 'pct': c4.get('pct', 0), 'cancel': False})
            for h4 in reversed(mf['hist'][-3:]): it4.append({'id': 'h' + str(h4['t']), 'state': 'done' if h4['ok'] else 'wait', 'text': f"{'✔' if h4['ok'] else '✖'} #{h4['sid']:05d} {h4.get('name', '')}", 'sub': h4.get('msg', '')[:120], 'cancel': False})
            S.append({'key': 'mp4fix', 'title': '🛠 MP4 修復', 'note': '原檔不刪，做完搬到 TIKTOK LIVE OUTPUT（可以還原）', 'items': it4})
        except Exception: pass
        S.append({'key': 'shp', 'title': '📸 批量截 20 張', 'note': '取消＝這場先不截；全部暫停請到 工具 → 批量截 20 張', 'items': it2})
        S.append({'key': 'stt', 'title': '🎙 語音轉字幕', 'note': '手動按的全速、先轉；自動排進來的在背景用最低功耗慢慢轉', 'items': it})
        it = []                                                                 # FLV → MP4
        try:
            for x in (self._merge_estimates().get('items') or [])[:200]:
                it.append({'id': x.get('folder', ''), 'state': 'run' if x.get('state') == 'active' else 'wait', 'text': f"{nm(x.get('user', ''))}　{x.get('folder', '')}",
                           'sub': (({'main': '⚡快 1 · ', 'M2': '⚡快 2 · ', 'X': '🐢慢的那條 · '}.get(x.get('slot'), '') if _mq_split_on() else '') + f"轉檔中 {x.get('pct', 0):.0f}%，還要約 {fmt_elapsed(x.get('left') or 0)}" + _mq_how(x) if x.get('state') == 'active' else f"排隊中 · {int(x.get('bytes') or 0) / 1e9:.1f} GB" + (' · 🐢 要重新壓縮（慢的那條）' if x.get('cls') == 'encode' else '')),
                           'pct': x.get('pct') if x.get('state') == 'active' else None, 'cancel': False})
        except Exception: pass
        try:                                                                    # V0.7.22 需要重新壓縮時用哪一個（NVIDIA／Intel 內顯／CPU）
            app_ = QApplication.instance(); ec = getattr(app_, '_tlm_enc_ok', None) or self.__dict__.get('_enc_ok') or {}; pref_ = str(self.cfg('rec.video_encoder') or 'auto')
            if pref_ == 'auto' and not ec.get('h264_nvenc') and 'h264_nvenc' not in ec and not getattr(app_, '_tlm_enc_probe', False):   # V0.7.23 還沒測過：背景測一次（每顆 0.3 秒）
                try: setattr(app_, '_tlm_enc_probe', True)
                except Exception: pass
                def _pr():
                    try:
                        ff_ = self._experiment_ffmpeg()
                        if ff_: self._video_encoder(ff_)
                    except Exception: pass
                threading.Thread(target=_pr, daemon=True).start()
            alt_ = bool(ec.get('nvenc_alt')) and not ec.get('h264_nvenc')      # V1.1.40 主 FFmpeg 不行、ffmpeg_gpu 那份可以＝其實是用顯示卡（原本這裡只看主 FFmpeg，誤寫成 CPU）
            enc_ = pref_ if pref_ != 'auto' else ('h264_nvenc' if alt_ else next((k for k in ('h264_nvenc', 'h264_qsv', 'h264_amf') if ec.get(k)), '' if not ec else 'libx264'))
            if pref_ == 'auto' and enc_ == 'libx264' and 'nvenc_alt' not in ec and self._ff_gpu(): enc_ = ''      # ffmpeg_gpu 還沒測：偵測中
            enc_t = {'h264_nvenc': 'NVIDIA 顯示卡', 'h264_qsv': 'Intel 內顯', 'h264_amf': 'AMD 顯示卡', 'libx264': 'CPU'}.get(enc_, '偵測中…')
            if enc_ == 'h264_nvenc' and alt_: enc_t += '（用 ffmpeg_gpu 那份 FFmpeg；主 FFmpeg 太新、1060 的驅動不支援）'
            if pref_ == 'auto' and ec and enc_ == 'libx264': enc_t += '（NVIDIA 測試沒通過：' + ('ffmpeg_gpu 那份 FFmpeg 也不行' if self._ff_gpu() else f'程式資料夾裡找不到 ffmpeg_gpu（{Path(PACKAGE_ROOT) / "ffmpeg_gpu"}）') + '）'
        except Exception: enc_t = ''
        S.append({'key': 'merge', 'title': '🎬 錄影 FLV → MP4', 'note': '錄影一定要轉，不能取消（要先暫停請到「FLV 待處理」）' + (f'。一般是直接合併（不壓縮、不用顯示卡）；畫面大小不一樣要重新壓縮時用：{enc_t}（設定 → 錄影 →「合併重新壓縮用」可改）' if enc_t else ''), 'items': it})
        it = []                                                                 # SSD ↔ HDD
        try:
            lane = _HddLane.get(); pub, fet = lane.waiting(); cur_ = lane.cur; pr = dict(lane.prog) if lane.prog else None
            if cur_: it.append({'id': str(cur_[1]), 'state': 'run', 'text': ('搬到 E 槽（影片庫）：' if cur_[0] == 'publish' else '從 E 槽拿 FLV 來轉：') + Path(str(cur_[1])).name,
                                'sub': f"{(pr['done'] / pr['total'] * 100) if pr and pr.get('total') else 0:.0f}%", 'pct': (pr['done'] / pr['total'] * 100) if pr and pr.get('total') else 0, 'cancel': False})
            for f in pub[:100]: it.append({'id': str(f), 'state': 'wait', 'text': '等著搬到 E 槽：' + Path(str(f)).name, 'sub': '排隊中', 'cancel': False})
            for f in fet[:100]: it.append({'id': str(f), 'state': 'wait', 'text': '等著從 E 槽拿 FLV：' + Path(str(f)).name, 'sub': '排隊中', 'cancel': False})
        except Exception: pass
        S.append({'key': 'hdd', 'title': '💽 C 槽 ↔ E 槽 搬檔', 'note': '轉好的 MP4 一定要搬到影片庫，不能取消', 'items': it})
        ps = self._edit_proxy_state(); it = []                                  # 流暢版
        with ps['lock']: pc = dict(ps.get('cur') or {}); pq = list(ps['q'])
        if pc: it.append({'id': f"{pc['key'][0]}|{pc['key'][1]}", 'state': 'run', 'text': f"#{int(pc['key'][0]):05d} {sname(pc['key'][0])}　{pc['key'][1]}",
                          'sub': ('等影片轉檔完' if pc.get('wait') else f"{fmt_elapsed(pc.get('done', 0))} / {fmt_elapsed(pc.get('total', 0))}"), 'pct': (pc.get('done', 0) / pc['total'] * 100) if pc.get('total') else None, 'cancel': True})
        for k in pq: it.append({'id': f'{k[0]}|{k[1]}', 'state': 'wait', 'text': f"#{int(k[0]):05d} {sname(k[0])}　{k[1]}", 'sub': '排隊中', 'cancel': True})
        S.append({'key': 'proxy', 'title': '⚡ 剪輯用的流暢版', 'note': '只是讓剪輯拖時間軸比較順；取消也沒關係，剪輯時會改播原檔', 'items': it})
        it = []                                                                 # 批量剪輯
        sp = self._split_state()
        if sp.get('running'): it.append({'id': 'split', 'state': 'run', 'text': '批量剪輯：' + str(sp.get('name') or ''), 'sub': str(sp.get('msg') or sp.get('stage') or ''), 'cancel': True})
        S.append({'key': 'split', 'title': '🎞 批量剪輯', 'note': '', 'items': it})
        it = []                                                                 # 刪除
        pu = self._purge_state()
        if pu.get('running'): it.append({'id': 'purge', 'state': 'run', 'text': f"刪除 {pu.get('name', '')}", 'sub': f"{pu.get('stage', '')} {pu.get('done', 0)}/{pu.get('total', 0)}", 'cancel': False})
        lv = self._lv_state()
        if lv.get('running'): it.append({'id': 'lv', 'state': 'run', 'text': f"等級整理：刪 MP4 {lv['done']}/{lv['total']} 場", 'sub': str(lv.get('cur') or ''), 'pct': lv['done'] / max(1, lv['total']) * 100, 'cancel': True})
        if lv.get('pend'): it.append({'id': 'lvq', 'state': 'wait', 'text': f"排隊：還有 {len(lv['pend'])} 批（{sum(len(j.get('sids') or []) for j in lv['pend'])} 場）", 'sub': '前面那批做完自動接著做；按取消＝清掉排隊（正在做的那批不受影響）', 'cancel': True})   # TK_V1.0.72
        S.append({'key': 'del', 'title': '🗑 刪除工作', 'note': '取消等級整理：做完目前這一場就停', 'items': it})
        try:                                                                    # V0.7.42.009 ✨ 精彩片段分析
            I = self._hl_info(); it5 = []; c5 = I.get('cur')
            if c5: it5.append({'id': str(c5['sid']), 'state': 'run', 'text': f"#{int(c5['sid']):05d} {c5.get('name', '')}", 'sub': f"分析：{c5.get('step', '')}", 'cancel': False})
            if I.get('wait') and not c5 and I.get('left'): it5.append({'id': 'hlw', 'state': 'wait', 'text': I['wait'], 'sub': '', 'cancel': False})
            if I.get('left'): it5.append({'id': 'hll', 'state': 'wait', 'text': f"還有 {I['left']} 場排隊", 'sub': '新的先做；畫面只看關鍵格（有 NVIDIA 用顯示卡）', 'cancel': False})
            S.append({'key': 'hl', 'title': '✨ 精彩片段分析', 'note': '下播後自動分析（畫面、留言、字幕；不含 PK、不含禮物）；設定 → ✨ 精選與自動化 可以關', 'items': it5})
        except Exception: pass
        try:                                                                    # V0.7.42.009 🎬 每日精選影片
            rs = self._reel_state(); it6 = []
            if rs.get('running'): it6.append({'id': 'reel', 'state': 'run', 'text': f"{rs.get('day', '')} 的精選影片", 'sub': rs.get('msg', ''), 'pct': round(rs.get('done', 0) / max(1, rs.get('total', 0)) * 100) if rs.get('total') else None, 'cancel': False})
            S.append({'key': 'reel', 'title': '🎬 每日精選影片', 'note': '每天早上做昨天的；先用顯示卡轉，閒置優先權', 'items': it6})
        except Exception: pass
        try:                                                                    # V0.7.42.009 ▶ YouTube 上傳
            st7 = self._yt_state(); q7 = self._yt_q(); it7 = []; cur7 = st7.get('cur')
            if self.cfg('yt.on'):
                if cur7: it7.append({'id': 'yt', 'state': 'run', 'text': f"#{int(cur7['sid']):05d} {cur7.get('name', '')}", 'sub': f"上傳 {cur7.get('sent', 0) / 1e9:.2f} / {cur7.get('size', 0) / 1e9:.2f} GB · {float(st7.get('speed') or 0) * 8 / 1e6:.1f} Mbps", 'pct': round(cur7.get('sent', 0) / max(1, cur7.get('size', 1)) * 100), 'cancel': False})
                nw = sum(1 for x in q7['items'] if x.get('state') == 'wait'); npc = sum(1 for x in q7['items'] if x.get('state') == 'proc')
                if nw: it7.append({'id': 'ytw', 'state': 'wait', 'text': f'還有 {nw} 個 MP4 排隊', 'sub': st7.get('msg', '') if not cur7 else '', 'cancel': False})
                if npc: it7.append({'id': 'ytp', 'state': 'wait', 'text': f'{npc} 個 YouTube 處理中', 'sub': '處理好就拿到網址', 'cancel': False})
            S.append({'key': 'yt', 'title': '▶ YouTube 私人上傳', 'note': '工具 → YouTube 上傳' if self.cfg('yt.on') else '沒有開（工具 → YouTube 上傳）', 'items': it7})
        except Exception: pass
        try: bz_, why_ = self._busy_guard()                                     # V0.7.42.041
        except Exception: bz_, why_ = False, ''
        try: S.insert(0, self._bg_prio_section())                              # TK_V0.8.34.011 誰先誰後一眼看懂
        except Exception: pass
        return {'sections': S, 't': time.time(), 'guard': f'電腦忙，背景工作暫停中（{why_}）' if bz_ else ''}

    def _bg_cancel(self, key, iid):
        key = str(key or ''); iid = str(iid or '')
        if key == 'edit':
            es = self._edit_state()
            with es['lock']:
                n0 = len(es['q']); es['q'] = [j for j in es['q'] if j['eid'] != iid]
                if len(es['q']) != n0: return {'ok': True, 'message': '已從排隊移除'}
                if (es.get('cur') or {}).get('eid') == iid: es['cancel'] = iid; return {'ok': True, 'message': '目前這一段剪完就停（剪好的會留著）'}
            return {'ok': False, 'message': '找不到這個剪輯（可能已經做完了）'}
        if key == 'shp':                                                         # V0.7.06 這場先不截（從排隊拿掉）
            st = self._shp_state()
            try:
                with st['lock']: st['q'][:] = [q for q in st['q'] if q['sid'] != int(iid)]
                return {'ok': True, 'message': f'#{int(iid):05d} 先不截'}
            except Exception: return {'ok': False, 'message': '不能取消這一項'}
        if key == 'stt':
            try: return self._stt_cancel(int(iid))
            except Exception: return {'ok': False, 'message': '不能取消這一項'}
        if key == 'proxy':
            ps = self._edit_proxy_state(); a, _, b = iid.partition('|'); k = (int(a or 0), b)
            with ps['lock']:
                if k in ps['q']: ps['q'].remove(k); return {'ok': True, 'message': '已從排隊移除'}
                if ps.get('cur') and tuple(ps['cur']['key']) == k:
                    ps['bad'][k] = time.time(); p_ = ps.get('proc')
                    try:
                        if p_ is not None: p_.kill()
                    except Exception: pass
                    return {'ok': True, 'message': '已停止（10 分鐘內不會再自動做這一部）'}
            return {'ok': False, 'message': '找不到這一項'}
        if key == 'split': self._split_state()['cancel'] = True; return {'ok': True, 'message': '批量剪輯會在目前這一段做完後停止'}
        if key == 'del' and iid == 'lv': self._lv_state()['cancel'] = True; return {'ok': True, 'message': '等級整理會在目前這一場做完後停止（後面排隊的照樣會做，要一起取消請再按「排隊」那一項的取消）'}
        if key == 'del' and iid == 'lvq': n_ = len(self._lv_state().get('pend') or []); self._lv_state()['pend'] = []; return {'ok': True, 'message': f'已清掉排隊的 {n_} 批'}   # TK_V1.0.72
        return {'ok': False, 'message': '這一項不能取消'}

    def _lv_rows(self):
        notes = self._snote_all(); lv = {}; FV_ = self._hlf_sids()             # V0.7.42.033 每場有幾段 ⭐ 收藏
        for k, v in notes.items():
            try:
                if isinstance(v, dict) and v.get('lv') is not None: lv[int(k)] = int(v['lv'])
            except Exception: pass
        if not lv: return {'rows': [], 'cats': [], 'ready': True}
        try: vi = self._vb_index()                                             # 這場現在還有哪些 MP4（剪輯成品不算）
        except Exception: vi = {}
        def mp4b(sid):
            b = 0
            for f in vi.get(int(sid)) or []:
                try: b += f.stat().st_size
                except Exception: pass
            return b
        ready = True; busy = self._busy_session_ids(); of = self._cat_of(); rows = []
        try: have = self._shp_have()                                            # V0.7.19 已經有 20 張圖的場次
        except Exception: have = set()
        try: outs = self._lv_out_sids()                                         # V0.7.22 已經轉出（冷儲存）的場次
        except Exception: outs = set()
        try: YP_ = self._yt_pipe(); OA_ = self._yt_out_after()                # TK_V0.8.34.006 這場在 YouTube 流程的哪裡
        except Exception: YP_, OA_ = {}, set()
        try:                                                                    # TK_V0.8.34.014 MP4 在 YouTube 暫放區（等你確認刪除）
            with _YTH_LOCK: HL_ = {int(x.get('sid') or 0) for x in self._yt_hold_load()['items'] if Path(x['dst']).exists()}
        except Exception: HL_ = set()
        ids = sorted(lv)
        for i in range(0, len(ids), 500):
            ch = ids[i:i + 500]
            for sid, u, st, en, lse in self._web_db(f'SELECT id,username,started_at,ended_at,live_start_epoch FROM sessions WHERE id IN ({",".join("?" * len(ch))})', tuple(ch)):
                try: t0 = float(lse) if lse else datetime.fromisoformat(str(st)).timestamp()
                except Exception: t0 = 0
                try: t1 = datetime.fromisoformat(str(en)).timestamp() if en else 0
                except Exception: t1 = 0
                rows.append({'fav': FV_.get(int(sid), 0), 'sid': int(sid), 'u': str(u), 'name': self.streamer_names.get(u, u), 'lv': lv[int(sid)], 't': t0, 'dur': max(0, int(t1 - t0)) if t0 and t1 else 0,
                             'mp4': int(mp4b(sid)), 'cat': of.get(str(u), ''), 'busy': int(sid) in busy, 'sh': int(sid) in have, 'out': int(sid) in outs, 'yt': YP_.get(int(sid), ''), 'oa': int(sid) in OA_, 'held': int(sid) in HL_})
        return {'rows': rows, 'cats': [{'id': c['id'], 'name': c['name'], 'color': c.get('color', '')} for c in self._cats()], 'ready': ready}

    def _lv_sum(self):
        """V0.7.37 上面「分類」浮窗：每個保存等級幾場、MP4 幾 GB、占全部 MP4 的比例；還沒標等級的（未處理）也算. 30 秒快取."""
        c = self.__dict__.setdefault('_lv_sum_c', {'t': 0, 'd': None})
        if c['d'] is not None and time.time() - c['t'] < 30: return c['d']
        notes = self._snote_all(); lv = {}
        for k, v in notes.items():
            try:
                if isinstance(v, dict) and v.get('lv') is not None: lv[int(k)] = int(v['lv'])
            except Exception: pass
        try: vi = self._vb_index()
        except Exception: vi = {}
        L = {k: {'n': 0, 'nm': 0, 'b': 0} for k in (-2, -1, 0, 1, 2)}; un = {'n': 0, 'b': 0}; tot = 0; bd = {}
        for sid, fs in list(vi.items()):
            b = 0
            for f in fs or []:
                try:
                    z = f.stat().st_size; b += z; dv = (Path(str(f)).drive or '').upper()
                    if dv: bd[dv] = bd.get(dv, 0) + z                         # V0.7.42 每顆硬碟上有多少 MP4
                except Exception: pass
            if b <= 0: continue
            tot += b; k = lv.get(int(sid))
            if k in L: L[k]['nm'] += 1; L[k]['b'] += b
            else: un['n'] += 1; un['b'] += b
        for sid, k in lv.items():
            if k in L: L[k]['n'] += 1
        disks = []
        for dv, mb in sorted(bd.items(), key=lambda x: -x[1]):                   # V0.7.42 放 MP4 的硬碟：總容量、已用、剩多少（看還有多少緩衝空間）
            try: u = shutil.disk_usage(dv + '\\'); disks.append({'d': dv, 'total': int(u.total), 'used': int(u.used), 'free': int(u.free), 'mp4': int(mb)})
            except Exception: pass
        try:                                                                    # V0.7.42.022 照這個速度幾天會滿
            E = self._dkf_eta()
            for x in disks:
                e = E.get(x['d'])
                if e: x.update({'days': e.get('days'), 'per_day': e.get('per_day'), 'ssd': bool(e.get('ssd')), 'wait': e.get('wait', True), 'span_h': e.get('span_h', 0), 'level': e.get('level', '')})
        except Exception: pass
        d = {'ok': True, 'lv': {str(k): v for k, v in L.items()}, 'un': un, 'tot': tot, 'tn': sum(v['nm'] for v in L.values()) + un['n'], 'disks': disks, 't': time.time()}
        c.update(t=time.time(), d=d); return d

    def _lv_state(self):
        app = QApplication.instance(); st = getattr(app, '_tlm_lv_st', None) if app is not None else self.__dict__.get('_lv_st')
        if st is None:
            st = {'running': False, 'done': 0, 'total': 0, 'cur': '', 'ok': 0, 'skip': [], 'bytes': 0, 't': 0}
            try: app._tlm_lv_st = st
            except Exception: self._lv_st = st
        return st

    def _lv_enqueue(self, kind, sids, after_yt):
        """TK_V1.0.72 上一批還在處理（刪除／轉出）時不要叫你等：先排隊，前面做完自動接著做. 排隊放在 QApplication 上（熱更新不會丟）."""
        st = self._lv_state(); app = QApplication.instance()
        lk = getattr(app, '_tlm_lvq_lk', None)
        if lk is None:
            lk = threading.Lock()
            try: app._tlm_lvq_lk = lk
            except Exception: pass
        sids = [int(v) for v in (sids or [])][:5000]
        if not sids and kind != 'ytdel': return {'ok': False, 'message': '沒有勾選場次'}
        with lk:
            P = st.setdefault('pend', [])
            had = {x for j in P if j.get('k') == kind for x in j.get('sids') or []}
            new = [x for x in sids if x not in had]
            if sids and not new: return {'ok': True, 'queued': True, 'message': f'這些場次已經在排隊了（前面還有 {len(P)} 批）'}
            P.append({'k': kind, 'sids': new, 'ay': bool(after_yt), 't': time.time()}); n_ = len(P)
            start = not st.get('qw'); st['qw'] = True
        what = {'del': '刪 MP4', 'out': '轉出 MP4', 'ytdel': '刪已上傳的 MP4'}.get(kind, kind)
        if start:
            def watch():
                try:
                    while True:
                        time.sleep(3)
                        if st.get('running'): continue
                        try:
                            if self._purge_state().get('running'): continue
                        except Exception: pass
                        with lk:
                            if not st.get('pend'): st['qw'] = False; return
                            j = st['pend'].pop(0)
                        try:
                            f = {'del': lambda: self._lv_delete(j['sids'], _q=True), 'out': lambda: self._lv_export(j['sids'], after_yt=j.get('ay'), _q=True),
                                 'ytdel': lambda: self._yt_delete_ready(j['sids'] or None, _q=True)}.get(j['k'])
                            r = f() if f else {'ok': False, 'message': '不認得的工作'}
                        except Exception as ex: r = {'ok': False, 'message': str(ex)[:200]}
                        st['qlast'] = {'t': time.time(), 'k': j['k'], 'n': len(j.get('sids') or []), 'ok': bool(r.get('ok')), 'message': str(r.get('message') or '')[:300]}
                        if not r.get('ok') and '上一批' in str(r.get('message') or ''):
                            with lk: st['pend'].insert(0, j)
                finally:
                    st['qw'] = False
            threading.Thread(target=watch, daemon=True, name='TikLiveLvQueue').start()
        return {'ok': True, 'queued': True, 'message': f'上一批還在處理：這 {len(new) or "批"} 場（{what}）已經排隊（第 {n_} 批），前面做完會自動接著做，不用等'}

    def _lv_delete(self, sids, _q):
        """只處理標了 -2／-1 的場次；一場一場：先截 20 張圖（截不到的那場不刪）→ 只刪 .mp4。紀錄、留言、禮物、M4A、FLV、截圖、片段、剪輯成品全部留著."""
        st = self._lv_state()
        if st.get('running') or (st.get('pend') and not _q): return self._lv_enqueue('del', sids)     # TK_V1.0.72 排隊，不叫你等
        notes = self._snote_all(); busy = self._busy_session_ids(); want = []
        for x in [int(v) for v in (sids or [])][:5000]:
            n = notes.get(str(x)) or {}
            if isinstance(n, dict) and n.get('lv') is not None and int(n['lv']) < 0 and x not in busy: want.append(x)
        if not want: return {'ok': False, 'message': '勾選的場次不是 -2／-1，或還在直播中'}
        ymsg = ''                                                               # TK_V0.8.34.006 YouTube：排隊還沒傳的拿掉；正在傳的這場先不刪（傳完再刪）
        try:                                                                    # V1.1.02 等級設定要傳的：不拿出排隊，先傳完、傳好自動移到隔離區
            want, mk_, mm_ = self._yt_must_hold(want, 'lv')
            if mk_: ymsg += '；' + mm_
        except Exception: pass
        if not want: return {'ok': True, 'message': ymsg.lstrip('；'), 'later': True}
        pp = {}
        try:
            pp = self._yt_pipe(); upn = [x for x in want if pp.get(x) == 'up']
            if upn: want = [x for x in want if x not in upn]; ymsg += f'；{len(upn)} 場正在上傳 YouTube，這次先不刪（傳完再按一次）'
        except Exception: pass
        if not want: return {'ok': False, 'message': ymsg.lstrip('；') or '沒有可以刪的場次'}
        es = self._edit_state()
        with es['lock']: editing = {j['sid'] for j in es['q']} | ({int((es.get('cur') or {}).get('sid') or 0)} if es.get('cur') else set())
        want = [x for x in want if x not in editing]
        if not want: return {'ok': False, 'message': '勾選的場次還在剪輯（排隊或輸出中），等剪完再刪'}
        fv = self._hlf_sids(); fmsg = self._hlf_skip_msg(fv, want); want = [x for x in want if not fv.get(x)]   # V0.7.42.033 有 ⭐ 收藏的場次不刪
        if not want: return {'ok': False, 'message': '勾選的場次都有 ⭐ 收藏的片段，沒有刪（真的要刪請先在 ⭐ 我的最愛取消收藏）'}
        wq = [x for x in want if pp.get(x) == 'wait']                           # 真的要刪的這些才從 YouTube 排隊拿掉（背景做，不卡畫面）
        if wq: ymsg += f'；{len(wq)} 場從 YouTube 上傳排隊拿掉'
        want_ = list(want)
        def ydrop_():
            try:
                if wq: self._yt_drop_wait(wq, '你在整理 MP4 刪掉了這場，不傳')
                self._yt_out_after(drop=want_)
            except Exception: pass
        threading.Thread(target=ydrop_, name='TikLiveLvYtDrop', daemon=True).start()
        st.update(running=True, done=0, total=len(want), cur='', ok=0, skip=[], bytes=0, t=time.time(), cancel=False, mode='del')
        def work():
            try:
                for i, sid in enumerate(want):
                    if st.get('cancel'): st['skip'].append(f'取消了，後面 {len(want) - i} 場沒處理'); break
                    r = self._web_db('SELECT username FROM sessions WHERE id=?', (sid,))
                    if not r: st['skip'].append(f'#{sid:05d} 找不到'); st['done'] = i + 1; continue
                    st['cur'] = f'#{sid:05d} {self.streamer_names.get(r[0][0], r[0][0])}'
                    for _ in range(3600):
                        if not self._purge_state().get('running'): break
                        time.sleep(1)
                    rr = {}
                    for _t in range(1200):
                        rr = self.delete_videos(str(r[0][0]), sid, only_mp4=True, force_shots=True, why='lv')
                        if rr.get('ok') or '上一個刪除' not in str(rr.get('message', '')): break
                        time.sleep(0.5)
                    if not rr.get('ok'): st['skip'].append(f"#{sid:05d} {rr.get('message', '')}")
                    else:
                        time.sleep(0.5)
                        for _ in range(36000):
                            if not self._purge_state().get('running'): break
                            time.sleep(1)
                        res = self._purge_state().get('result') or {}
                        st['bytes'] += int(res.get('bytes') or 0)
                        if res.get('errors'): st['skip'] += [str(e) for e in res['errors'][:5]]
                        if res.get('files'): st['ok'] += 1
                    st['done'] = i + 1
            except Exception: self._ui_error('等級整理：刪除 MP4')
            finally:
                st['running'] = False; st['cur'] = ''
                try: self.__dict__.get('_vb_idx', {}).update(t=0); self.__dict__.get('_mp4sz', {}).update(t=0); self._web_mi_cache = None
                except Exception: pass
        threading.Thread(target=work, name='TikLiveLvDel', daemon=True).start()
        return {'ok': True, 'message': f'開始處理 {len(want)} 場：先截 60 張圖，再只刪 MP4' + fmsg + ymsg, 'n': len(want)}

    def _lv_out_sids(self):
        c = self.__dict__.setdefault('_lvout_c', {'t': 0, 's': set()})
        if time.time() - c['t'] < 30: return c['s']
        out = set()
        try:
            with open(self._lv_out_log_path(), encoding='utf-8') as fh:
                for ln in fh:
                    try: out.add(int(json.loads(ln).get('sid')))
                    except Exception: pass
        except Exception: pass
        c.update(t=time.time(), s=out); return out

    def _lv_export(self, sids, after_yt, _q):
        OUT = 'TIKTOK LIVE OUTPUT'                                              # 每顆硬碟根目錄底下同一層
        st = self._lv_state()
        if st.get('running') or (st.get('pend') and not _q): return self._lv_enqueue('out', sids, after_yt)     # TK_V1.0.72 排隊，不叫你等
        notes = self._snote_all(); busy = self._busy_session_ids(); want = []
        try: conv = set(self._converting_sids())
        except Exception: conv = set()
        for x in [int(v) for v in (sids or [])][:5000]:
            n = notes.get(str(x)) or {}
            if isinstance(n, dict) and n.get('lv') is not None and int(n['lv']) > 0 and x not in busy and x not in conv: want.append(x)
        if not want: return {'ok': False, 'message': '勾選的場次不是 +1／+2，或還在直播／轉檔中'}
        ymsg = ''
        if not after_yt:                                                        # TK_V0.8.34.006 排著／正在上傳 YouTube 的：現在不搬（會讓上傳失敗），傳完自動轉出
            pp = self._yt_pipe(); later = [x for x in want if pp.get(x) in ('wait', 'up', 'proc')]
            if later:
                self._yt_out_after(add=later); want = [x for x in want if x not in later]
                ymsg = f'；{len(later)} 場排著（或正在）上傳 YouTube：傳完、YouTube 處理好之後自動轉出（不會移到「待確認刪除」）'
                if not want: return {'ok': True, 'message': ymsg.lstrip('；'), 'n': 0}
        es = self._edit_state()
        with es['lock']: editing = {j['sid'] for j in es['q']} | ({int((es.get('cur') or {}).get('sid') or 0)} if es.get('cur') else set())
        want = [x for x in want if x not in editing]
        if not want: return {'ok': False, 'message': '勾選的場次還在剪輯（排隊或輸出中），等剪完再轉出' + ymsg}
        fv = self._hlf_sids_strict()                                            # V0.7.42.035 轉出會把 MP4 移走（收藏影片就剪不到）→ 有 ⭐ 收藏的先不轉
        if fv is None: return {'ok': False, 'message': '⭐ 收藏的設定檔暫時打不開，等一下再試'}
        fmsg = self._hlf_skip_msg(fv, want).replace('沒有刪', '沒有轉出').replace('真的要刪', '真的要轉出'); want = [x for x in want if not fv.get(x)]
        if not want: return {'ok': False, 'message': '勾選的場次都有 ⭐ 收藏的片段，沒有轉出（轉出後收藏影片就剪不到；真的要轉請先取消收藏）'}
        st.update(running=True, done=0, total=len(want), cur='', ok=0, skip=[], bytes=0, t=time.time(), cancel=False, mode='out', dirs=[])
        def work():
            try:
                try: er = [str(Path(r_).resolve()).lower() + os.sep for r_ in self._edit_roots()]
                except Exception: er = []
                for i, sid in enumerate(want):
                    if st.get('cancel'): st['skip'].append(f'取消了，後面 {len(want) - i} 場沒處理'); break
                    r = self._web_db('SELECT username FROM sessions WHERE id=?', (sid,))
                    if not r: st['skip'].append(f'#{sid:05d} 找不到'); st['done'] = i + 1; continue
                    uid = str(r[0][0]); name = self.streamer_names.get(uid, uid); st['cur'] = f'#{sid:05d} {name}'
                    for _ in range(3600):                                       # 刪除工作在跑：等它
                        if not self._purge_state().get('running'): break
                        time.sleep(1)
                    lane = getattr(QApplication.instance(), '_tlm_hdd_lane', None)
                    for _ in range(720):                                        # 正在搬檔到 E 槽：等它（硬碟不要兩邊搶）
                        if lane is None or getattr(lane, 'dead', False) or not getattr(lane, 'cur', None): break
                        st['cur'] = f'#{sid:05d} {name}：等搬檔到 E 槽完成…'; time.sleep(5)
                    st['cur'] = f'#{sid:05d} {name}：確認 20 張圖'
                    r_ = self._shot10_session(sid, force=True)
                    if not r_.get('ok'): st['skip'].append(f'#{sid:05d} 20 張圖沒截完（{r_.get("msg", "")}），這場先不轉出'); st['done'] = i + 1; continue
                    try:
                        cfg = self._clip_cfg()
                        if cfg['auto'] and (cfg['names'] or cfg['min'] > 0):
                            st['cur'] = f'#{sid:05d} {name}：確認禮物片段'
                            rc = self._clip_make(sid, cfg, '轉出 MP4 前自動')
                            if not rc.get('ok'): st['skip'].append(f'#{sid:05d} 禮物片段沒剪完（{rc.get("message", "")}），這場先不轉出'); st['done'] = i + 1; continue
                    except Exception as ex: st['skip'].append(f'#{sid:05d} 禮物片段：{ex}，這場先不轉出'); st['done'] = i + 1; continue
                    try: files = [Path(f) for f in self._video_files(uid, [sid])[0] if Path(f).suffix.lower() == '.mp4']
                    except Exception as ex: st['skip'].append(f'#{sid:05d} {ex}'); st['done'] = i + 1; continue
                    files = [f for f in files if not any(str(f.resolve()).lower().startswith(x) for x in er)]   # 剪輯成品永遠不動
                    if not files: st['skip'].append(f'#{sid:05d} 沒有 MP4 可以轉出'); st['done'] = i + 1; continue
                    try: self._hl_yield(sid)                                    # TK_V0.8.34.010 精選正在解這場：先停
                    except Exception: pass
                    st['cur'] = f'#{sid:05d} {name}：搬到 {OUT}'; moved = 0; mb = 0; rows = []
                    for f in files:
                        try:
                            f = f.resolve(); anc = f.anchor
                            if not anc: st['skip'].append(f'#{sid:05d} {f.name}：找不到在哪一顆硬碟'); continue
                            dst_root = Path(anc) / OUT; dst_root.mkdir(parents=True, exist_ok=True)
                            dst = dst_root / f.name
                            if dst.exists():
                                dst = dst_root / f'{f.stem}_#{sid:05d}{f.suffix}'; k = 2
                                while dst.exists(): dst = dst_root / f'{f.stem}_#{sid:05d}_{k}{f.suffix}'; k += 1
                            b = f.stat().st_size; err = None
                            for _try in range(5):                               # 檔案剛被播放器放開：等一下再試
                                try: os.rename(str(f), str(dst)); err = None; break
                                except OSError as ex:
                                    err = ex
                                    if getattr(ex, 'winerror', None) == 17 or getattr(ex, 'errno', None) == 18: break     # 不同硬碟：不複製（太慢），跳過
                                    time.sleep(1.0)
                            if err is not None: st['skip'].append(f'#{sid:05d} {f.name}：{err}'); continue
                            moved += 1; mb += b; rows.append({'src': str(f), 'dst': str(dst), 'bytes': b})
                            if str(dst_root) not in st['dirs']: st['dirs'].append(str(dst_root))
                        except Exception as ex: st['skip'].append(f'#{sid:05d} {f.name}：{ex}')
                    if rows:
                        n_ = notes.get(str(sid)) or {}
                        try:
                            p = self._lv_out_log_path(); p.parent.mkdir(parents=True, exist_ok=True)
                            with open(p, 'a', encoding='utf-8') as fh:
                                for x in rows: fh.write(json.dumps(dict(x, t=round(time.time()), sid=sid, u=uid, name=name, lv=n_.get('lv') if isinstance(n_, dict) else None), ensure_ascii=False) + '\n')
                        except Exception: pass
                        self.__dict__.get('_lvout_c', {}).update(t=0)
                        try: self._wd_log(f'轉出 MP4：#{sid:05d} {name} {moved} 個（{mb / 1e9:.2f} GB）→ {OUT}')
                        except Exception: pass
                    if moved: st['ok'] += 1; st['bytes'] += mb
                    st['done'] = i + 1
                    try: self._lib_invalidate()
                    except Exception: pass
                    try: self.__dict__.get('_vb_idx', {}).update(t=0); self.__dict__.get('_mp4sz', {}).update(t=0); self._web_mi_cache = None; self.__dict__.get('_fullmp4_c', {}).clear()
                    except Exception: pass
            except Exception: self._ui_error('整理 MP4：轉出')
            finally:
                st['running'] = False; st['cur'] = ''
        threading.Thread(target=work, name='TikLiveLvOut', daemon=True).start()
        return {'ok': True, 'message': f'開始轉出 {len(want)} 場：先確認 20 張圖，再把 MP4 移到「{OUT}」' + fmsg + ymsg, 'n': len(want)}

    def _lv_merge_once(self):
        """TK_V0.9.16 你要的：取消 −1，原本標 −1 的都改成 0（未分類）。只做一次；改之前整份留一份 session_notes_before_0916.json."""
        if self.__dict__.get('_lvm0916'): return
        self._lvm0916 = True
        mk = Path(PACKAGE_ROOT) / '_DB_SSD' / 'lv_merge_0916.json'
        if mk.exists(): return
        try:
            lk = self.__dict__.setdefault('_snote_lock', threading.Lock())
            with lk:
                p = self._snote_path(); d = dict(self._snote_all()); n = 0
                if p.exists(): shutil.copy2(p, p.with_name('session_notes_before_0916.json'))
                for k, v in d.items():
                    if isinstance(v, dict) and v.get('lv') == -1: v['lv'] = 0; n += 1
                if n:
                    tmp = p.with_suffix('.tmp'); tmp.write_text(json.dumps(d, ensure_ascii=False, indent=0), encoding='utf-8'); os.replace(tmp, p); self.__dict__.pop('_snotes', None)
            mk.parent.mkdir(parents=True, exist_ok=True); mk.write_text(json.dumps({'t': time.time(), 'n': n}), encoding='utf-8')
            self._wd_log(f'TK_V0.9.16：取消 −1，{n} 場改成 0（未分類）；原本的留在 session_notes_before_0916.json')
        except Exception: self._ui_error('−1 併進 0')

    def _mark_list(self):
        S = self._mark_S()
        with S['lk']:
            if S['L'] is None:
                try: S['L'] = [x for x in (json.loads((Path(PACKAGE_ROOT) / '_DB_SSD' / 'fxh_marks.json').read_text(encoding='utf-8')).get('marks') or []) if isinstance(x, dict) and x.get('id')]
                except Exception: S['L'] = []
            return S['L']

    def _mark_save(self):
        S = self._mark_S()
        with S['lk']:
            L = self._mark_list()
            try:
                if len(L) > 600: del L[:len(L) - 500]
                fp = Path(PACKAGE_ROOT) / '_DB_SSD' / 'fxh_marks.json'; fp.parent.mkdir(parents=True, exist_ok=True); tp = fp.with_suffix('.tmp')
                tp.write_text(json.dumps({'marks': L}, ensure_ascii=False), encoding='utf-8'); os.replace(str(tp), str(fp))
            except Exception: pass

    def _mark_add(self, sid, t, pre, post, now):
        """POST fxh/mark（要密碼；背景執行緒）：sid＝場次、t＝開播後第幾秒（現在播到哪）、pre／post＝往前／往後幾秒；now＝不給 t，用「現在」（正在直播、你在別的地方看的時候）."""
        try: sid = int(sid); t = -1.0 if now else float(t); pre = max(3.0, min(170.0, float(pre))); post = max(2.0, min(60.0, float(post)))
        except Exception: return {'ok': False, 'message': '參數不對'}
        if sid <= 0 or (t < 0 and not now): return {'ok': False, 'message': '參數不對'}
        r = self._web_db('SELECT username, live_start_epoch, started_at, status FROM sessions WHERE id=?', (sid,))
        if not r: return {'ok': False, 'message': '找不到這一場'}
        if now:                                                                 # V1.2.75 「現在」＝現在的時間 − 開播時間（只給還在直播的場次用）
            if str(r[0][3] or '') in ('ENDED', 'DISCONNECTED'): return {'ok': False, 'message': '這一場已經下播了：到回放裡播到那一刻再按 📌'}
            try: e0 = float(r[0][1] or 0) or datetime.fromisoformat(str(r[0][2])).timestamp()
            except Exception: e0 = 0.0
            t = time.time() - e0
            if not e0 or t < 0 or t > 3 * 86400: return {'ok': False, 'message': '不知道這一場的開播時間，沒辦法標「現在」'}
        S = self._mark_S()
        with S['lk']:
            L = self._mark_list()
            if any(int(x.get('sid') or 0) == sid and abs(float(x.get('t') or 0) - t) < 3 and (x.get('st') == 'wait' or (x.get('st') == 'done' and time.time() - float(x.get('at') or 0) < 600)) for x in L):
                return {'ok': True, 'dup': True, 'message': '📌 這一刻剛剛已經標過了'}                 # 同一刻連按：不重複剪（10 分鐘後、或之前那支沒剪成，可以再標）
            if sum(1 for x in L if x.get('st') == 'wait') >= 200: return {'ok': False, 'message': '等著剪的標記已經有 200 個，等它們剪完再標'}
            m = {'id': f'{sid}_{int(t)}_{int(time.time()) % 100000}', 'sid': sid, 'u': str(r[0][0] or ''), 't': round(t, 1), 'pre': pre, 'post': post, 'at': round(time.time()), 'st': 'wait'}
            L.append(m); self._mark_save()
        self._clipaf_start(None, marks_only=True)
        return {'ok': True, 'id': m['id'], 'message': f'📌 標好了（前 {int(pre)} 秒～後 {int(post)} 秒）。影片在就馬上剪；還在直播或轉檔，轉好會自己剪。剪好在「🎬 精彩」'}

    def _mark_info(self, id_):
        """GET fxh/marks（只讀）：某一個標記現在怎樣、還有幾個在等."""
        L = self._mark_list(); m = next((x for x in L if x.get('id') == str(id_)), None) if id_ else None
        return {'ok': True, 'mark': dict(m) if m else None, 'wait': sum(1 for x in L if x.get('st') == 'wait'), 'msg': self._mark_S().get('msg') or '',
                'recent': [dict(x) for x in L[-12:]][::-1]}

    def _mark_src(self, sid, t, rawf):
        """開播後第 t 秒 → (哪個 MP4, 檔案裡第幾秒)；找不到回 None。先用回放的對照表（_hist_ranges），沒有就跟禮物片段同一套（video_parts_for；都沒有就當第一個檔從開播算起）."""
        files = {p.name: p for p in rawf}
        try:
            for ra, rb, nm, off in self._hist_ranges(sid):
                if nm in files and ra - 1 <= t <= rb + 5: return files[nm], float(off) + max(0.0, t - ra)
        except Exception: pass
        norm = lambda p: os.path.normcase(os.path.abspath(str(p))); nf = [norm(p) for p in rawf]
        r = self._web_db('SELECT live_start_epoch, started_at FROM sessions WHERE id=?', (int(sid),)); live = 0.0
        if r:
            try: live = float(r[0][0]) if r[0][0] else datetime.fromisoformat(str(r[0][1])).timestamp()
            except Exception: live = 0.0
        if not live: return None
        try: parts = [x for x in self.video_parts_for(sid) if norm(x['path']) in nf]
        except Exception: parts = []
        te = live + t; hit = None
        for x in parts:
            try:
                se = float(x['start_epoch']); ee = float(x.get('end_epoch') or 0)
                if se <= te + 1 and (not ee or te <= ee + 5): hit = (rawf[nf.index(norm(x['path']))], float(x.get('offset') or 0) + max(0.0, te - se))
            except Exception: continue
        if hit: return hit
        return (rawf[0], max(0.0, t)) if not parts else None

    def _mark_work(self):
        """背景執行緒（跟下播後自動剪同一條、一次一個）：把等著的標記剪出來."""
        S = self._mark_S(); L = self._mark_list(); now = time.time(); dirty = False
        todo = [m for m in L if m.get('st') == 'wait' and now >= float(m.get('retry') or 0)]
        if not todo: return 0
        made = 0; S['msg'] = ''
        try:
            ff = self._experiment_ffmpeg()
            if not ff: S['msg'] = '找不到 ffmpeg'; return 0
            kw = self._experiment_no_window_kwargs()
            if os.name == 'nt': kw['creationflags'] = kw.get('creationflags', 0) | 0x00004000
            ix = self._vb_index() or {}
            for m in todo:
                why = self._clipaf_why_not(user=True)
                if why: S['msg'] = f'{why}，等下一輪'; break
                sid = int(m['sid']); t = float(m['t']); a = max(0.0, t - float(m.get('pre') or 30)); b = t + float(m.get('post') or 5)
                r = self._web_db('SELECT username, status FROM sessions WHERE id=?', (sid,))
                if not r: m.update(st='fail', msg='這一場的紀錄不見了'); dirty = True; continue
                u = str(r[0][0] or ''); ended = str(r[0][1] or '') in ('ENDED', 'DISCONNECTED')
                rawf = list(ix.get(sid) or []); src = None
                if rawf and ended:                                                 # 還在直播的等下播（不然只剪得到一半）
                    hit = self._mark_src(sid, t, rawf)
                    if hit:
                        pth_, pos = hit; ft_ = max(0.0, pos - (t - a)); src = (pth_, ft_, (pos + (b - t)) - ft_, t - (pos - ft_))
                if not src or src[2] < 2:
                    if now - float(m.get('at') or 0) > 7 * 86400: m.update(st='fail', msg='等了 7 天還是沒有這段的影片（只錄聲音、或已經刪了）'); dirty = True
                    continue
                pth, ft, dur, s0 = src; root = self._clip_ssd_root(); root.mkdir(parents=True, exist_ok=True)
                try:
                    if shutil.disk_usage(str(root)).free < 3 * 1024 ** 3: S['msg'] = 'C 槽剩不到 3 GB，先不剪'; break
                except Exception: pass
                lk = self._clip_lock()
                if not lk.acquire(timeout=10): S['msg'] = '有別的禮物片段正在剪，等下一輪'; break
                try:
                    d = root / f'session_{sid}_{self._lib_safe(u)}'; d.mkdir(exist_ok=True); mp = d / 'clips.json'
                    try: meta = json.loads(mp.read_text(encoding='utf-8'))
                    except Exception: meta = {'sid': sid, 'u': u, 'items': []}
                    taken = set()
                    for dd in self._clip_dirs(sid):
                        try: taken |= {f.name for f in dd.iterdir()}
                        except Exception: pass
                    k = rawf.index(pth) if pth in rawf else 0; h_ = int(max(0, s0))
                    base = f'{h_ // 3600:02d}{h_ % 3600 // 60:02d}{h_ % 60:02d}_標記_k{k}'; name = base + '.mp4'; nn = 2
                    while name in taken: name = f'{base}_{nn}.mp4'; nn += 1
                    out = d / name; tmp = d / (name[:-4] + '.part.mp4')
                    ok, how, a2 = self._clip_cut(ff, str(pth), ft, ft + dur, tmp, kw)
                    if ok:
                        try: os.replace(str(tmp), str(out))
                        except Exception: ok = False
                    if not ok:
                        try: tmp.unlink()
                        except Exception: pass
                        tries = int(m.get('tries') or 0) + 1
                        if tries >= 3: m.update(st='fail', msg='剪了 3 次都沒成功', tries=tries)
                        else: m.update(tries=tries, retry=round(time.time() + 600), msg='沒剪成，10 分鐘後再試')
                        dirty = True; continue
                    lead = max(0.0, ft - a2)                                        # 從關鍵畫面開始：實際比要的早一點
                    meta['items'] = [x for x in meta.get('items') or [] if x.get('f') != name] + [{'f': name, 'k': k, 'a': round(a2, 2), 'b': round(ft + dur, 2), 't0': round(s0 - lead, 1), 't1': round(s0 + dur, 1),
                                                                                                   'gifts': [], 'made': round(time.time()), 'why': '📌 標記', 'mark': True}]
                    try: t2 = mp.with_suffix('.tmp'); t2.write_text(json.dumps(meta, ensure_ascii=False), encoding='utf-8'); os.replace(t2, mp)
                    except Exception: pass
                    m.update(st='done', f=name, dur=round(dur + lead, 1), done=round(time.time()), msg=''); dirty = True; made += 1
                    self._wd_log(f'📌 標記片段：#{sid:05d} {name}（{dur + lead:.0f} 秒' + ('，重新壓縮畫面' if how != 'copy' else '') + '）')
                finally: lk.release()
        finally:
            if dirty: self._mark_save()
            if made:
                try: self.__dict__.get('_clip_sc', {}).update(t=0); self.__dict__.get('_fxh', {}).update(t=0)
                except Exception: pass
        return made

    def _bg_takeover_tick(self):
        """V1.2.55 每 60 秒（視窗執行緒、只看時間）：最多 10 分鐘一次，背景檢查熱更新留下的舊版背景迴圈."""
        if getattr(self, '_handoff', False): return
        S = self.__dict__.setdefault('_bgto', {'t': 0, 'run': False, 'last': None, 'said': ''})
        if S['run'] or time.time() - S['t'] < 600: return
        S['t'] = time.time(); S['run'] = True
        def run_():
            try: S['last'] = self._bg_takeover()
            except Exception as ex: S['last'] = {'err': str(ex)[:200]}
            finally: S['run'] = False
        threading.Thread(target=run_, name='TikLiveBgTakeover', daemon=True).start()

    def _bg_takeover(self):
        """V1.2.55 熱更新後舊版的常駐迴圈交給新版（LOG 11/28 04:31：V1.1.80 的雲端檢查還在跑、說「現在 V1.1.80」；
        保留期限也一直是最早那版在跑，新版的修正都沒用到）。做法：找出目標程式碼屬於舊版模組的執行緒 →
        只對清單上的常駐迴圈，讓舊模組的 _app_closing() 對那條執行緒回答「要關了」→ 它自己照正常關程式的路結束 →
        新版重新開一條。錄影、轉檔、剪輯、上傳…其他舊執行緒完全不碰（它們做完就自己結束）."""
        me = globals(); app_ = QApplication.instance(); old = {}
        for t in threading.enumerate():
            f = getattr(t, '_target', None)
            g = getattr(getattr(f, '__func__', f), '__globals__', None)
            if not isinstance(g, dict) or g is me or 'MainWindow' not in g or 'APP_VERSION' not in g: continue
            old.setdefault(id(g), (g, []))[1].append(t)
        try:                                                                    # V1.2.57 QApplication 上共用的物件（I/O 管控、卡頓紀錄…）是哪一版建的，也算進來
            for k_ in [k_ for k_ in dir(app_) if k_.startswith('_tlm_')] if app_ is not None else []:
                o_ = getattr(app_, k_, None); fn_ = getattr(type(o_), '__init__', None)
                g = getattr(fn_, '__globals__', None)
                if isinstance(g, dict) and g is not me and 'MainWindow' in g and 'APP_VERSION' in g: old.setdefault(id(g), (g, []))
        except Exception: pass
        names = {n: (a, k, m) for n, a, k, m in self.BG_TAKEOVER}; ended = []; seen = []; skey = []
        for g, ts in old.values():
            ver = str(g.get('APP_VERSION') or '?')
            if ts:
                seen.append(f"V{ver}：" + '、'.join(f'{n}×{c}' if c > 1 else n for n, c in Counter(t.name for t in ts).most_common(12)))
                skey.append(f"{ver}:" + ','.join(sorted({_thr_kind(t.name) for t in ts})))   # V1.2.66 只有「有哪些」變了才記 LOG（數量會一直跳）
            ca = g.get('_app_closing')
            while callable(ca) and getattr(ca, '_tlm_end', None) is not None and int(getattr(ca, '_tlm_v', 1)) < 2:   # V1.2.57 1.2.55／56 裝的是比執行緒編號（結束後編號會重用）→ 拿掉換回原本的
                try: ca = ca.__defaults__[0]; g['_app_closing'] = ca
                except Exception: break
            if not callable(ca): continue
            for t in ts:
                if t.name not in names or not t.is_alive(): continue
                END = getattr(ca, '_tlm_end', None)
                if END is None:
                    END = set()
                    def _app_closing(orig=ca, END=END):
                        try:
                            if END and threading.current_thread() in END: return True   # 比執行緒物件（不比編號：結束後編號會被新的執行緒拿去用）
                        except Exception: pass
                        try: return orig()
                        except Exception: return False
                    _app_closing._tlm_end = END; _app_closing._tlm_v = 2; g['_app_closing'] = ca = _app_closing
                END.add(t); ended.append((t, ver))
        t0 = time.time()
        while any(t.is_alive() for t, _ in ended) and time.time() - t0 < 90: time.sleep(2)
        for g, ts in old.values():                                              # 結束了的從名單拿掉
            E_ = getattr(g.get('_app_closing'), '_tlm_end', None)
            if E_:
                for t in list(E_):
                    if not t.is_alive(): E_.discard(t)
        gone = [(t.name, v) for t, v in ended if not t.is_alive()]; started = []
        for n, a, k, m in self.BG_TAKEOVER:                                     # 沒在跑就開（已經在跑的會自己跳過）
            st = getattr(app_, a, None) if app_ is not None else None
            was = bool(isinstance(st, dict) and st.get(k))
            try: getattr(self, m)()
            except Exception: continue
            st = getattr(app_, a, None) if app_ is not None else None
            if not was and isinstance(st, dict) and st.get(k): started.append(n)
        R = {'t': time.time(), 'old': seen, 'ended': [f'{n}（V{v}）' for n, v in gone], 'stuck': [f'{t.name}（V{v}）' for t, v in ended if t.is_alive()], 'started': started}
        S = self.__dict__.get('_bgto') or {}; say = '；'.join(seen); sk_ = '；'.join(sorted(skey)); first_ = not S.get('ran'); S['ran'] = True
        if first_ or gone or started or R['stuck'] or (sk_ and sk_ != S.get('said')):   # V1.2.69 第一次一定記一行（沒有也寫「沒有」，LOG 才分得出是沒檢查還是沒有）
            S['said'] = sk_
            try: self._wd_log('🔁 熱更新留下的舊版背景工作：' + (say or '沒有') + (f"；交給新版：{'、'.join(R['ended'])}" if gone else '') + (f"；新版開始：{'、'.join(started)}" if started else '') + (f"；還沒停：{'、'.join(R['stuck'])}（下次再試）" if R['stuck'] else ''))
            except Exception: pass
        return R

    def _smart_next(self, p, now):
        """V0.7.42.010 接下來 24 小時，哪個整點最可能開播：(那個整點的時間, 機率). 用「同一個星期幾的那個鐘頭」和「每天的那個鐘頭」平均."""
        now = now or time.time(); days = float(p.get('days') or 7); wk = p.get('wk') or [0] * 168; dy = p.get('dy') or [0] * 24
        base = datetime.fromtimestamp(now).replace(minute=0, second=0, microsecond=0); best = None
        for h in range(0, 24):
            x = base + timedelta(hours=h); pr = min(1.0, 0.5 * dy[x.hour] / days + 0.5 * wk[x.weekday() * 24 + x.hour] / max(1.0, days / 7.0))
            if pr >= 0.3: return x.timestamp(), round(pr, 2)                    # 最早的一個「很可能」的鐘頭
            if best is None or pr > best[1]: best = (x.timestamp(), round(pr, 2))
        return best if best and best[1] >= 0.1 else (None, 0)

    def start_session_merge_scan(self):
        btn=getattr(self,'sessions_merge_btn',None)
        if btn: btn.setEnabled(False); btn.setText('分析中…')
        busy=self._busy_session_ids()
        def worker():
            res=None; err=''
            try: res=find_session_merge_groups(DB_PATH,float(self.cfg('history.merge_tol')),busy)
            except Exception as e: err=str(e)
            self._ui_call.emit(lambda r=res,e=err: self._session_merge_scanned(r,e))
        threading.Thread(target=worker,daemon=True).start()

    def _session_merge_scanned(self, res, err):
        btn=getattr(self,'sessions_merge_btn',None)
        if btn: btn.setEnabled(True); btn.setText('⧉ 合併重複場次')
        if res is None:
            QMessageBox.warning(self,'合併重複場次','分析失敗：'+err); return
        groups,skipped=res
        note=f'\n\n另有 {skipped} 組包含直播中／錄音中的場次，等下播後再合併。' if skipped else ''
        if not groups:
            QMessageBox.information(self,'合併重複場次','沒有找到可以合併的場次（同一位主播、TikTok 開播時間相差 1 分鐘內）。'+note); return
        hook=getattr(self,'_merge_review_hook',None)
        chosen=hook(groups) if hook else self._review_merge_groups(groups,note)
        if not chosen: return
        self._run_session_merge(chosen)

    def start_session_audit(self):
        btn=getattr(self,'sessions_audit_btn',None)
        if btn: btn.setEnabled(False); btn.setText('分析中…')
        busy=self._busy_session_ids()
        def worker():
            res=None; err=''; dup=0
            try:
                res=audit_sessions(DB_PATH,busy)
                try: dup=len(find_session_merge_groups(DB_PATH,float(self.cfg('history.merge_tol')),busy)[0])
                except Exception: dup=0
            except Exception as e: err=str(e)
            self._ui_call.emit(lambda r=res,e=err,d=dup,b=busy: self._session_audit_done(r,e,d,b))
        threading.Thread(target=worker,daemon=True).start()

    def _session_audit_done(self, res, err, dup, busy):
        btn=getattr(self,'sessions_audit_btn',None)
        if btn: btn.setEnabled(True); btn.setText('🩺 重整並統計場次')
        if res is None: QMessageBox.warning(self,'重整並統計場次','分析失敗：'+err); return
        dlg,checks=self._build_audit_dialog(res,dup)
        hook=getattr(self,'_audit_review_hook',None)
        ok=hook(dlg,checks) if hook else dlg.exec()==QDialog.Accepted
        if not ok: return
        chosen={code:res['fix'][code] for code,cb in checks.items() if cb.isChecked() and res['fix'].get(code)}
        if not chosen: return
        if 'empty' in chosen and QMessageBox.question(self,'刪除空場次',f"確定要刪除 {len(chosen['empty'])} 個空場次嗎？\n（修正前會先備份資料庫）")!=QMessageBox.Yes:
            chosen.pop('empty')
            if not chosen: return
        def worker():
            done={}; err=''; backup=None
            try:
                backup=backup_database(DB_PATH,'repair'); done=repair_sessions(DB_PATH,chosen,busy)
            except Exception as e: err=str(e)
            self._ui_call.emit(lambda d=done,e=err,b=backup: self._session_repair_finished(d,e,b))
        threading.Thread(target=worker,daemon=True).start()

    def _session_repair_finished(self, done, err, backup):
        if err: QMessageBox.warning(self,'重整並統計場次','修正失敗，資料庫沒有變動：'+err); return
        names={c:l for c,l,_ in self._AUDIT_FIX_LABELS}
        lines=[f'・{names.get(k,k)}：{v:,}' for k,v in done.items() if v]
        msg='已完成修正：\n'+('\n'.join(lines) if lines else '（沒有需要變動的資料）')
        if backup: msg+=f'\n\n修正前的資料庫備份：{Path(backup).name}'
        self._audit_last=(done,backup)
        self._refresh_sessions_page()
        if not getattr(self,'_audit_review_hook',None): QMessageBox.information(self,'重整並統計場次',msg)

    def _session_merge_finished(self, done, fails, backup):
        btn=getattr(self,'sessions_merge_btn',None)
        if btn: btn.setEnabled(True); btn.setText('⧉ 合併重複場次')
        self._last_live_cache=None; self._bg_refresh_last['sessions']=0; self._bg_refresh('sessions')
        if hasattr(self,'streamer_grid'): self.rebuild_streamer_manager_page()
        msg=f'已合併 {len(done)} 組。' + ('\n'+'\n'.join(f"#{t:05d} ← " + '、'.join(f'#{i:05d}' for i in ids if i!=t) for ids,t in done) if done else '')
        if fails: msg+=f'\n\n{len(fails)} 組未合併：\n'+'\n'.join(f'{x}：{m}' for x,m in fails)
        if backup: msg+=f'\n\n合併前的資料庫備份：{Path(backup).name}'
        self.statusBar().showMessage(f'合併完成：{len(done)} 組')
        if not getattr(self,'_merge_review_hook',None): QMessageBox.information(self,'合併重複場次',msg)
        self._merge_last=(done,fails,backup)

    def _roster_removed_log(self, uid, name, many):
        lk=_shared_lock('_tlm_rmlog_lock')
        with lk:
            d=self._roster_removed()
            for uid_,name_ in (many if many is not None else [(uid,name)]):
                k=str(uid_).casefold(); x=d.get(k) or {}
                d[k]={'u':str(uid_),'name':str(name_ or uid_),'t':time.time(),'n':int(x.get('n',0) or 0)+1}
            p=self._roster_removed_path(); p.parent.mkdir(parents=True,exist_ok=True); tp=p.with_suffix('.tmp')
            tp.write_text(json.dumps(d,ensure_ascii=False),encoding='utf-8'); os.replace(tp,p)

    def _roster_prev_info(self, uids):
        """{帳號: {...}}：資料庫裡有場次、或以前從清單移除過的（背景執行緒或畫面都可以用；一句有索引的查詢）."""
        uids=[str(u) for u in uids if u]
        if not uids: return {}
        out={}
        try:
            ph=','.join('?'*len(uids))
            rows=self._web_db(f"SELECT LOWER(username),COUNT(*),MIN(started_at),MAX(started_at),MAX(COALESCE(streamer_name,'')) FROM sessions WHERE LOWER(username) IN ({ph}) GROUP BY LOWER(username)",
                              tuple(u.casefold() for u in uids))
        except Exception: rows=[]
        by={r[0]:r for r in rows}; rm=self._roster_removed()
        try: gr=self._rv_grades()
        except Exception: gr={}
        for u in uids:
            r=by.get(u.casefold()); x=rm.get(u.casefold())
            if not r and not x: continue
            g=gr.get(u) or next((v for k,v in gr.items() if str(k).casefold()==u.casefold()),None)
            if isinstance(g,dict): g=g.get('g') or g.get('grade')
            out[u]={'u':u,'n':int(r[1]) if r else 0,'first':str(r[2] or '')[:10] if r else '','last':str(r[3] or '')[:10] if r else '',
                    'name':(r[4] if r and r[4] else '') or (x or {}).get('name',''),'grade':str(g or ''),
                    'removed':time.strftime('%Y-%m-%d',time.localtime(float(x['t']))) if x and x.get('t') else '','times':int((x or {}).get('n',0) or 0)}
        return out

    def _rd_scan(self):
        st = self.__dict__.setdefault('_rd', {})
        if st.get('run'): return
        st['run'] = True; st['msg'] = '掃描中…'
        try:
            now = time.time(); kd = max(1, int(self.cfg('ret.yt_keep_days') or 7)); vi = self._vb_index(fresh=True) or {}
            c_ = self.__dict__.get('_vb_idx') or {}; SZ = c_.get('sz') or {}
            rd = self._rd_dir(); sids = sorted(int(x) for x in vi if vi.get(x))
            info = {}
            for i in range(0, len(sids), 400):
                ch = sids[i:i + 400]
                for sid, u, ea in self._web_db(f"SELECT id, username, ended_at FROM sessions WHERE id IN ({','.join('?' * len(ch))})", tuple(ch)) or []:
                    try: te = datetime.fromisoformat(str(ea)).timestamp() if ea else None
                    except Exception: te = None
                    info[int(sid)] = (str(u), te)
            G = self._jh_grades(); roster = {str(x).lower() for x in self._roster_ids()}
            busy = set(self._busy_session_ids() or []); fav = self._hlf_sids() or {}; ready = set(self._yt_ready_sids(include_restored=False))
            try: notes = self._snote_all() or {}
            except Exception: notes = {}
            ytact = set()
            for x in self._yt_q().get('items') or []:
                if x.get('state') not in ('ready', 'done', 'skip', 'gone', 'del', 'err') and not x.get('pfx'):
                    try: ytact.add(int(x['sid']))
                    except Exception: pass
            out = {'A1': [], 'A2': [], 'B': []}; prot = Counter(); protb = Counter(); months = {}; nog = [0, 0]
            for sid in sids:
                fs = [Path(str(p)) for p in vi.get(sid) or [] if str(p).lower().endswith('.mp4')]
                if not fs: continue
                b = 0; mt = 0
                for f in fs:
                    try: z = SZ.get(str(f)) or f.stat().st_size; b += int(z); mt = max(mt, f.stat().st_mtime)
                    except Exception: pass
                u, te = info.get(sid, ('', None)); age_t = te or mt
                inrd = bool(rd and any(str(f).startswith(str(rd)) for f in fs))
                if not inrd and now - age_t < kd * 86400: continue
                why = ''
                if sid in busy: why = '正在錄'
                elif sid in ytact: why = 'YouTube 排隊／上傳中'
                elif fav.get(sid): why = '⭐ 收藏'
                elif u and G.get(u) == 'S': why = 'S 級無條件保存'
                else:
                    try:
                        lv_ = (notes.get(str(sid)) or {}).get('lv')
                        if lv_ is not None and int(lv_) >= 1: why = '你標了 +1 待剪輯／+2 保存'
                    except Exception: pass
                if why: prot[why] += 1; protb[why] += b; continue
                if not u:
                    m_ = re.search(r'session_\d+_(.+?)_\d{8}', fs[0].name); u2 = m_.group(1) if m_ else ''
                    k = 'B'; uu = u2
                elif G.get(u) == 'F' or u.lower() not in roster: k = 'B'; uu = u
                else: k = 'A1' if sid in ready else 'A2'; uu = u
                if k == 'A1' and not G.get(u): nog[0] += 1; nog[1] += b
                ym = datetime.fromtimestamp(age_t).strftime('%Y-%m'); M = months.setdefault(ym, {'A1': [0, 0], 'A2': [0, 0], 'B': [0, 0]}); M[k][0] += 1; M[k][1] += b
                out[k].append({'sid': sid, 'u': uu, 'n': len(fs), 'b': b, 't': round(age_t), 'rd': inrd})
            NM = getattr(self, 'streamer_names', {}) or {}
            def us_(L):
                C = {}
                for x in L: c2 = C.setdefault(x['u'] or '?', [0, 0]); c2[0] += 1; c2[1] += x['b']
                return [[u, NM.get(u, u), c[0], c[1]] for u, c in sorted(C.items(), key=lambda kv: -kv[1][1])[:40]]
            st['res'] = {'t': round(now), 'kd': kd, 'rd': str(rd) if rd else '',
                         'sum': {k: [len(v), sum(x['b'] for x in v), sum(x['n'] for x in v)] for k, v in out.items()},
                         'prot': [[w, prot[w], protb[w]] for w in prot], 'a1nog': nog, 'months': sorted([[ym, M['A1'], M['A2'], M['B']] for ym, M in months.items()]),
                         'users': {k: us_(v) for k, v in out.items()}, 'L': out}
            st['msg'] = ''
            self._wd_log(f"🧹 冗餘檔案統計：A1 {len(out['A1'])} 場、A2 {len(out['A2'])} 場、B {len(out['B'])} 場，共 {sum(x['b'] for v in out.values() for x in v) / 1e12:.2f} TB")
        except Exception as ex: st['msg'] = f'掃描出錯：{ex}'; self._wd_log(f'🧹 冗餘檔案掃描出錯：{ex}')
        finally: st['run'] = False

    def _rd_pub(self):
        st = self.__dict__.setdefault('_rd', {}); R = st.get('res')
        if not st.get('run') and (not R or time.time() - R['t'] > 3600):
            threading.Thread(target=self._rd_scan, name='TikLiveRdScan', daemon=True).start()
        o = {'ok': True, 'run': bool(st.get('run')), 'msg': st.get('msg') or '', 'job': dict(st.get('job') or {}), 'after': len(self._jh_cfg().get('rd_after') or []), 'a2t': self._jh_cfg().get('rd_a2t')}
        try:                                                                    # V1.5.07 YouTube 排隊拆開看：新的幾部、🧹 舊的幾部（其中還在等 AI 的幾部）
            nw = od = oda = 0; ss_ = set()
            for x in self._yt_q().get('items') or []:
                if x.get('state') not in ('wait', 'up'): continue
                if x.get('why') == 'rd':
                    od += 1
                    if int(x['sid']) not in ss_ and not self._jh_ai_p(int(x['sid'])).exists(): oda += 1
                    ss_.add(int(x['sid']))
                else: nw += 1
            o['ytq'] = {'new': nw, 'old': od, 'old_ai': oda, 'rdc': int(self._yt_state().get('rdc') or 0)}
        except Exception: pass
        if R: o.update({k: v for k, v in R.items() if k != 'L'})
        return o

    def _rd_do(self, act):
        st = self.__dict__.setdefault('_rd', {}); R = st.get('res') or {}; L = R.get('L') or {}
        if act == 'scan':
            if not st.get('run'): threading.Thread(target=self._rd_scan, name='TikLiveRdScan', daemon=True).start()
            return {'ok': True, 'message': '重新統計中（幾分鐘）'}
        if (st.get('job') or {}).get('run'): return {'ok': False, 'message': '上一個還在做，等它做完'}
        if act == 'a1':                                                         # 已經在 YouTube：照原本方式刪（截圖、收藏不刪、隔離區）
            S_ = [x['sid'] for x in L.get('A1') or []]
            if not S_: return {'ok': False, 'message': '沒有'}
            r = self._yt_delete_ready(S_, _user=True); return {'ok': bool(r.get('ok', True)), 'message': f"{len(S_)} 場：" + str(r.get('message') or '開始照原本方式刪（先移隔離區、跟 YouTube 確認後刪）')}
        if act == 'a2':                                                         # 還沒上 YouTube：排上傳，傳好自動刪；V1.5.05 使用者：B（對不到／主播已刪、F）也一起走這條，對不到的記進 Others
            S_ = [x['sid'] for x in L.get('A2') or []] + [x['sid'] for x in L.get('B') or [] if not x.get('rd')]
            if not S_: return {'ok': False, 'message': '沒有'}
            O = self._others(); nb_ = 0
            for x in L.get('B') or []:
                if str(x['sid']) not in O: O[str(x['sid'])] = {'u': x.get('u') or '未知', 'name': x.get('u') or '未知', 'ls': None, 'sa': None, 'ea': None, 't': round(time.time()), 'rd': 1}; nb_ += 1
            if nb_: self._others_save()
            CF = self._jh_cfg(); CF['rd_after'] = sorted(set(CF.get('rd_after') or []) | set(S_)); CF['rd_a2t'] = [round(time.time()), len(S_)]; self._jh_save('cfg')
            try: self._yt_enqueue(S_, why='rd')
            except Exception as ex: return {'ok': False, 'message': f'排上傳失敗：{ex}'}
            return {'ok': True, 'message': f'{len(S_)} 場排上傳 YouTube（跟新的穿插：每 2 部新的插 1 部；每場先等 AI 看完），傳好、處理好就自動刪原檔'}
        if act == 'b':                                                          # 對不到的：搬到 _冗餘檔案、記進 Others
            B = [x for x in L.get('B') or [] if not x.get('rd')]
            if not B: return {'ok': False, 'message': '沒有要搬的'}
            rd = self._rd_dir()
            if not rd: return {'ok': False, 'message': '找不到影片硬碟'}
            st['job'] = {'run': True, 'n': len(B), 'done': 0, 'mv': 0, 'err': 0, 'b': 0}
            def run():
                J = st['job']; vi = self._vb_index() or {}; O = self._others()
                try:
                    for x in B:
                        sid = int(x['sid']); u = x.get('u') or '未知'
                        dd = rd / re.sub(r'[\\/:*?"<>|]+', '_', u)
                        for p in [Path(str(p_)) for p_ in vi.get(sid) or [] if str(p_).lower().endswith('.mp4')]:
                            try:
                                if not p.exists(): continue
                                dd.mkdir(parents=True, exist_ok=True); dst = dd / p.name
                                if dst.exists(): continue
                                z = p.stat().st_size
                                if Path(p.anchor) == Path(rd.anchor): os.replace(str(p), str(dst))
                                else: shutil.move(str(p), str(dst))
                                J['mv'] += 1; J['b'] += z
                            except Exception: J['err'] += 1
                        if str(sid) not in O: O[str(sid)] = {'u': u, 'name': u, 'ls': None, 'sa': None, 'ea': None, 't': round(time.time()), 'rd': 1}
                        J['done'] += 1
                    self._others_save()
                    try: self._vb_index(fresh=True)
                    except Exception: pass
                    self._wd_log(f"🧹 冗餘檔案：{J['done']} 場、{J['mv']} 個 MP4（{J['b'] / 1e9:.1f} GB）搬到 {rd}" + (f"，{J['err']} 個沒搬成" if J['err'] else ''))
                finally:
                    J['run'] = False; threading.Thread(target=self._rd_scan, daemon=True).start()
            threading.Thread(target=run, name='TikLiveRdMove', daemon=True).start()
            return {'ok': True, 'message': f'開始把 {len(B)} 場搬到 {rd}'}
        return {'ok': False, 'message': '不知道要做什麼'}

    def _rd_tick(self):
        """排上傳的冗餘場次：YouTube 處理好了 → 照原本方式刪原檔（每 10 分鐘看一次，在 AI 線開頭順便做）."""
        CF = self._jh_cfg(); W = set(CF.get('rd_after') or [])
        if not W: return
        rdy = W & set(self._yt_ready_sids(include_restored=False))
        if rdy:
            try: self._yt_delete_ready(sorted(rdy))
            except Exception: return
            CF['rd_after'] = sorted(W - rdy); self._jh_save('cfg')

    def _mq_lane(self, names):
        """V0.6.17 the SSD lane (HDD → SSD copy, SSD → HDD publish) for the 「FLV → MP4 轉檔排隊」 panel - cheap, no disk access."""
        names = names or {}
        def who(f):
            fo = Path(str(f)); m = re.match(r'session_(\d+)_(.+?)_\d{8}', fo.name)
            u = m.group(2) if m else fo.parent.name
            return names.get(u, u)
        lane = _HddLane.get(); pub, fet = lane.waiting(); cur = lane.cur; pr = dict(lane.prog) if lane.prog else None
        thr = _IoThrottle.get()
        out = {'pub': len(pub), 'fetch': len(fet), 'paused': bool(lane.paused), 'cur': None,
               'cap_pct': round(thr.pct), 'cap': round(thr.rate()), 'now': round(thr.speed())}      # V0.6.17 E 槽傳輸速度
        try: out['hold'] = self._pub_hold_pub()                                 # V1.4.29 💾 留在 C 槽的
        except Exception: pass
        if cur:
            pct = (pr['done'] / pr['total'] * 100) if pr and pr.get('total') else 0
            out['cur'] = {'kind': cur[0], 'name': who(cur[1]), 'pct': round(pct, 1), 'bytes': int(pr['total']) if pr else 0, 'speed': round(float(lane.speed or 0))}
        return out

    def _mq_adopt(self):
        """V0.6.63 (UI timer, every 5 s, cheap) folders that an older version queued before the hot update: hand each one to a
        new-style waiter, so EVERY waiting video can be reordered. The one converting now is never touched."""
        try:
            cw = getattr(QApplication.instance(), '_tlm_window', None)
            if cw is not None and cw is not self:                              # an older (hidden) window after a hot update: stop
                try: self._mq_adopt_timer.stop()
                except Exception: pass
                return
            q = _merge_queue(); w = q.get('waiting')
            if w is None: return
            if getattr(type(w), '_mq_v', 0) < 1:
                nw = _MergeWaitList(w); q['waiting'] = nw
                for x in list(w):
                    if x not in nw: nw.append(x)
                w = nw
            try: self._mq_apply_prio()                                       # V0.6.66 new files in the copy line follow the picks too
            except Exception: pass
            seen = q.setdefault('stale', {}); now = time.time()
            for f in list(w):
                if f in w.adopted or _merge_alive(q, f): seen.pop(f, None); continue
                if now - seen.setdefault(f, now) < 12: continue                # 12 s without a heartbeat = an old-style waiter
                w.adopted.add(f); seen.pop(f, None)
                if f not in w: w.adopted.discard(f); continue                     # its old thread just took it
                q.setdefault('alive', {})[f] = now
                threading.Thread(target=self._video_finalize, args=(f,), kwargs={'adopt': True}, name='TikLiveMergeAdopt', daemon=True).start()
                self._wd_log(f'轉檔排隊：接手更新前排的 {Path(f).name}（可以調順序了）')
        except Exception: pass

    def _mq_pending_names(self):
        """Folder names still to convert: the conversion queue + the files waiting to be copied HDD → SSD first."""
        q = _merge_queue(); out = [Path(x).name for x in list(q.get('waiting') or [])]
        lane = self._mq_lane_obj()
        if lane is not None:
            try:
                with lane.cv:
                    out += [Path(x).name for x in list(lane.fetch)]
                    cur = lane.cur
                    if cur and cur[0] == 'fetch': out.append(Path(cur[1]).name)          # being copied HDD → SSD right now
            except Exception: pass
        try:                                                                    # copied, about to join the conversion queue
            for k, j in list(_flv_jobs().items()):
                if (j or {}).get('state') in ('copy_in', 'ssd_wait'): out.append(Path(k).name)
        except Exception: pass
        return out

    def _mq_apply_prio(self):
        """V0.6.66 make the picks REAL everywhere: (1) the conversion queue (names → 'prio2', and the old path list 'prio' kept in
        step for waiting threads of 0.6.63–0.6.65), (2) the HDD → SSD copy line, which decides what reaches the queue next."""
        q = _merge_queue()
        if 'prio2' not in q: q['prio2'] = [Path(x).name for x in list(q.get('prio') or [])]
        pend = set(self._mq_pending_names())
        p2 = [n for n in list(q.get('prio2') or []) if n in pend]; q['prio2'] = p2
        w = list(q.get('waiting') or [])
        q['prio'] = [f for n in p2 for f in w if Path(f).name == n]
        lane = self._mq_lane_obj()
        if lane is not None and p2:
            try:
                with lane.cv:
                    L = list(lane.fetch); rank = {n: i for i, n in enumerate(p2)}
                    first = sorted([x for x in L if Path(x).name in rank], key=lambda x: rank[Path(x).name])
                    rest = [x for x in L if Path(x).name not in rank]
                    if first + rest != L: lane.fetch.clear(); lane.fetch.extend(first + rest)
            except Exception: pass
        return p2

    def _old_info(self, fresh):
        """Worker thread. 只讀：列出「舊的（還沒分資料夾）」每一個檔案."""
        L = self.__dict__.get('_old_last')
        if fresh or not L or time.time() - float(L.get('t') or 0) > 600:
            self._store_media_scan(); L = self.__dict__.get('_old_last') or {'t': time.time(), 'files': []}
        import hashlib
        root = Path(self._lib_root()); rs = str(root).replace('\\', '/').rstrip('/').lower() + '/'
        names = dict(getattr(self, 'streamer_names', {}) or {}); rev = {}
        for u_, n_ in names.items():
            if n_: rev.setdefault(str(n_), u_)
        of = self._cat_of(); cats = {c['id']: c for c in self._cats()}
        ref = {}
        try:
            idx = self._lib_index()
            for sid, kinds in idx.items():
                for kind, lst in kinds.items():
                    for jf, p in lst:
                        u = str(p.get('username') or '')
                        refs = [x.get('file') for x in _plist(p.get('parts')) if x.get('file')] + [p.get('merged_file')] + list(p.get('audio_files') or []) + [p.get('audio_file')]
                        for rel in refs:
                            if rel: ref[str(rel).replace('\\', '/').lower()] = (int(sid), u)
        except Exception: pass
        T = self.__dict__.get('_tidy_last')
        if fresh or not T or time.time() - float(T.get('t') or 0) > 600:
            try: T = self._tidy_scan()
            except Exception: T = None
        tm = {}
        try:
            K = self.TIDY_KINDS
            for r in (T or {}).get('rows') or []:
                for x in [y for y in str(r.get('src') or '').split('、') if y and not y.startswith('（')]:
                    full = x if (len(x) > 2 and (x[1] == ':' or x.startswith('/') or x.startswith('\\'))) else str(root / x)
                    tm[full.replace('\\', '/').rstrip('/').lower()] = {'k': r.get('kind'), 'kn': K.get(r.get('kind'), (r.get('kind'),))[0], 'dst': str(r.get('dst') or ''), 'note': str(r.get('note') or ''), 'ok': bool(r.get('ok', True))}
        except Exception: pass
        ids = {}; G = {}; sids = set(); RC = {}
        AG = {d_: [0, 0] for d_ in (3, 5, 14)}; now0 = time.time()
        for x_ in L.get('files') or []:
            path, size, k, nm = x_[:4]
            pp = str(path).replace('\\', '/'); pl = pp.lower(); inside = pl.startswith(rs); rel = pp[len(rs):] if inside else ''
            fid = hashlib.md5(pl.encode('utf-8')).hexdigest()[:16]; ids[fid] = str(path)
            sid, u = ref.get(rel.lower(), (0, '')) if inside else (0, '')
            if not sid:
                m = re.search(r'session_(\d+)_(.+?)_\d{8}', pp)
                if m: sid = int(m.group(1)); u = u or m.group(2)
            if not u: u = rev.get(nm or '', '') or (nm if nm in names else '')
            if not inside: why = 'outside'
            elif k == 'flv': why = 'flv'
            elif rel.lower() not in ref: why = 'nojson'
            elif not u or not of.get(u): why = 'nocat'
            else:
                try: why = 'conflict' if (root / self._lib_target_rel(u, Path(rel).name)).exists() else 'wait'
                except Exception: why = 'wait'
            td = None; q_ = pl
            for _i in range(6):
                if q_ in tm: td = tm[q_]; break
                if '/' not in q_ or (inside and len(q_) <= len(rs)): break
                q_ = q_.rsplit('/', 1)[0]
            mt = x_[4] if len(x_) > 4 and x_[4] else 0
            if not mt:
                try: mt = os.path.getmtime(path)
                except Exception: mt = 0
            age = int((now0 - mt) // 86400) if mt else 0
            if k != 'flv':
                for d_ in AG:
                    if age >= d_: AG[d_][0] += 1; AG[d_][1] += int(size)
            if sid: sids.add(sid)
            pvd = self._old_pv_dir(fid); pv = 2 if (pvd / 'done.json').exists() else (1 if pvd.exists() else 0)
            f = {'id': fid, 'name': Path(pp).name, 'dir': (rel.rsplit('/', 1)[0] if '/' in rel else '（影片庫最上層）') if inside else str(Path(path).parent), 'size': int(size), 'k': k,
                 'mt': int(mt), 'age': age, 'sid': sid, 'why': why, 'tidy': td, 'pv': pv}
            gk = u or nm or '（認不出是誰）'
            g = G.setdefault(gk, {'key': gk, 'u': u, 'name': names.get(u, nm or u) if u else (nm or '（認不出是誰）'), 'cat': (cats.get(of.get(u)) or {}).get('name', '') if u else '', 'bytes': 0, 'n': 0, 'kinds': {}, 'whys': {}, 'files': []})
            g['bytes'] += int(size); g['n'] += 1; g['kinds'][k] = g['kinds'].get(k, 0) + 1; g['whys'][why] = g['whys'].get(why, 0) + 1; g['files'].append(f)
            rc = RC.setdefault(why, [0, 0]); rc[0] += 1; rc[1] += int(size)
        self._old_ids = ids
        si = {}
        if sids:
            try:
                for sid, su, st in self._web_db(f"SELECT id,username,started_at FROM sessions WHERE id IN ({','.join(str(int(x)) for x in list(sids)[:3000])})"): si[int(sid)] = (str(su or ''), str(st or '')[:16].replace('T', ' '))
            except Exception: pass
        for g in G.values():
            for f in g['files']:
                x = si.get(f['sid'])
                if x: f['st'] = x[1]; f['su'] = x[0]
            g['files'].sort(key=lambda f: -f['mt'])
        out = sorted(G.values(), key=lambda g: -g['bytes'])
        return {'ok': True, 't': L.get('t'), 'root': str(root), 'n': sum(g['n'] for g in out), 'bytes': sum(g['bytes'] for g in out), 'groups': out,
                'why': {k: {'n': v[0], 'b': v[1], 't': self.OLD_WHY[k][0], 'd': self.OLD_WHY[k][1]} for k, v in RC.items()},
                'v2': bool(self._lib_v2()), 'cats': (self.__dict__.get('_catst') or {}).get('last'), 'pvq': self._old_pv_public(),
                'ages': {str(d_): {'n': v[0], 'b': v[1]} for d_, v in AG.items()}, 'auto': self._old_auto_public()}

    def _old_auto_tick(self):
        a = self.__dict__.setdefault('_oldauto', {})
        if not self._old_auto_on() or a.get('running') or getattr(self, '_handoff', False): return
        if time.time() - float(a.get('last') or 0) < 3 * 3600: return
        try:
            if self._busy_guard()[0]: return
        except Exception: pass
        a['running'] = True; a['last'] = time.time()
        def wk():
            try:
                try: self._cats_kick(0.5)                                       # 有場次資料、主播有分類的：分類整理就會搬
                except Exception: pass
                if not self._lib_v2(): a['msg'] = '影片庫重整的新規則沒開，只跑了分類整理'; return
                D = self._old_info(True); fids = []
                for g in D.get('groups') or []:
                    for f in g.get('files') or []:
                        td = f.get('tidy') or {}
                        if f.get('k') != 'flv' and f.get('why') not in ('wait', 'flv') and f.get('age', 0) >= 1 and td.get('ok') and td.get('k') not in (None, 'skip', 'flvconv', 'flvfail'): fids.append(f['id'])
                if not fids: a['msg'] = '沒有影片庫重整能自動處理的檔案'; a['n'] = 0; return
                r = self._old_tidy_start(fids); a['n'] = len(fids); a['msg'] = f'送去整理 {len(fids)} 個檔' + ('' if r.get('ok') else f'（{r.get("message", "")}）')
                try: self._wd_log(f'🗃 舊檔自動整理：{a["msg"]}')
                except Exception: pass
            except Exception as ex: a['msg'] = f'自動整理失敗：{ex}'
            finally: a['running'] = False
        threading.Thread(target=wk, name='TikLiveOldAuto', daemon=True).start()

    def _old_pv_info(self, fid):
        """{'state','done','dur','n','cols','rows','step'}：已經存好的大張有幾張（只讀 SSD 快取）."""
        d = self._old_pv_dir(fid); S = self._old_pv_state(); J = dict((S['jobs'].get(fid) or {})); J.pop('path', None)
        try: D = json.loads((d / 'done.json').read_text(encoding='utf-8'))
        except Exception: D = None
        n = len([x for x in os.listdir(d) if x.startswith('s_') and x.endswith('.jpg')]) if d.exists() else 0
        if D: return dict(D, state='done', n=n, step=10, cols=10, rows=10)
        st = J.get('state') or ('part' if n else 'none')
        return dict(J, state=st, n=n if st != 'run' else max(0, n - 1), step=10, cols=10, rows=10, pos=(S['q'].index(fid) + 1 if fid in S['q'] else 0))

    def _old_pv_start(self, fid):
        fid = re.sub(r'[^0-9a-f]', '', str(fid or ''))[:16]
        p = (self.__dict__.get('_old_ids') or {}).get(fid)
        if not p or not os.path.isfile(p): return {'ok': False, 'message': '找不到這個檔案（可能已經搬走了，重新整理頁面）'}
        if (self._old_pv_dir(fid) / 'done.json').exists(): return {'ok': True, 'state': 'done'}
        S = self._old_pv_state()
        J = S['jobs'].setdefault(fid, {})
        if J.get('state') == 'run' and S.get('cur') == fid: return {'ok': True, 'state': 'run'}
        J.update(state='wait', done=0, dur=0, path=p, t=time.time(), msg='排隊中', bg=False)
        if fid in S['q']: S['q'].remove(fid)
        S['q'].insert(0, fid)                                                   # TK_V0.9.62 你點的插到最前面（背景冗餘檔排在後面）
        if not S['running']:
            S['running'] = True; threading.Thread(target=self._old_pv_worker, name='TikLiveOldPv', daemon=True).start()
        return {'ok': True, 'state': 'wait', 'pos': S['q'].index(fid) + 1 if fid in S['q'] else 0}

    def _old_pv_prune(self, keep):
        base = Path(PACKAGE_ROOT) / '_DB_SSD' / 'oldprev'
        try:
            ds = []
            for e in os.scandir(base):
                if e.is_dir() and e.name != keep:
                    sz = sum(f.stat().st_size for f in os.scandir(e.path) if f.is_file()); ds.append((e.stat().st_mtime, sz, e.path))
            tot = sum(x[1] for x in ds)
            for mt, sz, pth in sorted(ds):
                if tot < 5e9: break                                              # TK_V0.9.62 冗餘檔都要先做好：快取上限 5 GB
                shutil.rmtree(pth, ignore_errors=True); tot -= sz
        except Exception: pass

    def _old_pv_worker(self):
        """一次只做一部：FFmpeg 只解關鍵畫面（先用顯示卡）、每 10 秒取一格、10×10 拼成一張大圖，邊做邊存（做好幾張就先看得到）."""
        S = self._old_pv_state()
        try:
            while S['q'] and not getattr(self, '_handoff', False):
                fid = S['q'].pop(0); J = S['jobs'].get(fid) or {}; p = J.get('path')
                if not p or not os.path.isfile(p): J.update(state='fail', msg='檔案不見了'); continue
                S['cur'] = fid
                for _w in range(240):                                           # 電腦真的很忙（自我保護）：先等（最多 20 分鐘）
                    try: bz, why_ = self._busy_guard()
                    except Exception: bz, why_ = False, ''
                    if not bz or getattr(self, '_handoff', False): break
                    J.update(state='wait', msg='電腦忙，先等：' + str(why_)); time.sleep(5)
                ff = self._experiment_ffmpeg()
                if not ff: J.update(state='fail', msg='找不到 ffmpeg'); continue
                d = self._old_pv_dir(fid); self._old_pv_prune(keep=d.name)
                shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True, exist_ok=True)
                J.update(state='run', msg='做預覽圖中', done=0, dur=0, t0=time.time())
                cmd = [ff, '-hide_banner', '-nostdin', '-hwaccel', 'auto', '-skip_frame', 'nokey', '-i', str(p), '-an', '-sn', '-dn',
                       '-vf', 'fps=1/10,scale=120:-2,tile=10x10', '-q:v', '6', '-progress', 'pipe:1', '-nostats', '-y', str(d / 's_%03d.jpg')]
                ok = False
                try:
                    pr = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **_no_window_kwargs(idle=True))
                    try: _kill_job_add(pr)
                    except Exception: pass
                    def er(pr=pr, J=J):
                        try:
                            for ln in iter(pr.stderr.readline, b''):
                                m = re.search(rb'Duration: (\d+):(\d+):(\d+(?:\.\d+)?)', ln)
                                if m and not J.get('dur'): J['dur'] = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
                        except Exception: pass
                    threading.Thread(target=er, daemon=True).start()
                    t_end = time.time() + 3 * 3600
                    for ln in iter(pr.stdout.readline, b''):
                        if ln.startswith(b'out_time_ms='):
                            try: J['done'] = max(J.get('done', 0), int(ln.split(b'=')[1]) / 1e6)
                            except Exception: pass
                        if getattr(self, '_handoff', False) or getattr(QApplication.instance(), '_tlm_closing', False) or time.time() > t_end:
                            pr.kill(); break
                    pr.wait(timeout=30); ok = pr.returncode == 0
                except Exception as ex: J.update(msg=f'FFmpeg：{ex}')
                n = len([x for x in os.listdir(d) if x.startswith('s_')]) if d.exists() else 0
                if ok and n:
                    try: (d / 'done.json').write_text(json.dumps({'dur': J.get('dur') or J.get('done') or 0, 'n': n, 'name': Path(p).name, 't': time.time()}), encoding='utf-8')
                    except Exception: pass
                    J.update(state='done', msg=f'完成 {n} 張大圖')
                else: J.update(state='fail', msg=(J.get('msg') if J.get('msg') and J.get('msg') != '做預覽圖中' else '做不出來（可能是壞檔或沒有畫面）') + (f'（做到 {n} 張）' if n else ''))
                S['cur'] = None
        finally:
            S['running'] = False; S['cur'] = None

    def _old_tidy_start(self, fids):
        """POST：照「影片庫重整」的規則整理選定的檔案（只搬移／改名、不刪；有紀錄可以還原）."""
        st = self.__dict__.setdefault('_oldtd', {'running': False})
        if st.get('running'): return {'ok': False, 'message': '上一批還在整理'}
        if not self._lib_v2(): return {'ok': False, 'message': '影片庫重整的「新規則」還沒開，請先在電腦版「影片庫重整」勾選啟用新規則'}
        ids = self.__dict__.get('_old_ids') or {}
        want = {str(ids[f]).replace('\\', '/').lower() for f in fids if f in ids}
        if not want: return {'ok': False, 'message': '沒有選到檔案（重新整理頁面）'}
        st.update(running=True, msg='掃描中…', res=None, t0=time.time())
        def wk():
            try:
                T = self._tidy_scan(); root = Path(self._lib_root()); rows = []
                for r in (T or {}).get('rows') or []:
                    if not r.get('ok', True) or r.get('kind') == 'skip': continue
                    for x in [y for y in str(r.get('src') or '').split('、') if y and not y.startswith('（')]:
                        full = (x if (len(x) > 2 and (x[1] == ':' or x.startswith('/') or x.startswith('\\'))) else str(root / x)).replace('\\', '/').rstrip('/').lower()
                        if any(w == full or w.startswith(full + '/') for w in want): rows.append(r); break
                if not rows: st.update(msg='影片庫重整沒有這些檔案要做的事（可能要手動處理）', res={'ok': 0}); return
                st['msg'] = f'整理 {len(rows)} 項…'
                r = self._tidy_run(rows, progress=lambda i, t, nm: st.update(msg=f'整理中 {i}/{t}　{nm}'))
                st.update(res=r, msg=(f'完成 {r.get("ok", 0)} 項' + (f'；{len(r.get("fail") or [])} 項沒做（檔案留在原處）' if r.get('fail') else '')) if isinstance(r, dict) else '完成')
                self._old_last = None; self.__dict__.pop('_tidy_last', None)
            except Exception as ex: st.update(msg=f'整理失敗：{ex}')
            finally: st['running'] = False
        threading.Thread(target=wk, name='TikLiveOldTidy', daemon=True).start()
        return {'ok': True, 'message': '開始整理'}

    def _net_diag_run(self, why, done):
        """Worker thread: DNS for www.tiktok.com, one plain request to tiktok.com, one to the general internet, how many connections Windows has open."""
        import socket, urllib.request, urllib.error
        r = {'t': time.time(), 'why': why}
        try: r['dns'] = sorted({x[4][0] for x in socket.getaddrinfo('www.tiktok.com', 443, proto=socket.IPPROTO_TCP)})[:6]
        except Exception as ex: r['dns'] = []; r['dns_err'] = str(ex)[:120]
        def get(url):
            t0 = time.perf_counter()
            try:
                req = urllib.request.Request(url, headers={'User-Agent': _PROBE_UA, 'Accept-Language': 'zh-TW,zh;q=0.9'})
                with urllib.request.urlopen(req, timeout=8) as resp:
                    body = resp.read(4000).decode('utf-8', 'ignore'); return resp.status, body, round((time.perf_counter() - t0) * 1000), ''
            except urllib.error.HTTPError as ex:
                try: body = ex.read(4000).decode('utf-8', 'ignore')
                except Exception: body = ''
                return ex.code, body, round((time.perf_counter() - t0) * 1000), ''
            except Exception as ex: return None, '', round((time.perf_counter() - t0) * 1000), f'{type(ex).__name__}: {ex}'[:160]
        st, body, ms, err = get('https://www.tiktok.com/')
        r['tt'] = {'status': st, 'ms': ms, 'err': err, 'akamai': 'Access Denied' in body}
        st2, _b, ms2, err2 = get('https://www.google.com/generate_204')
        r['net'] = {'status': st2, 'ms': ms2, 'err': err2}
        try:
            out = subprocess.run(['netstat', '-an', '-p', 'TCP'], capture_output=True, text=True, timeout=15, **_no_window_kwargs()).stdout
            c = Counter(l.split()[-1] for l in out.splitlines() if l.strip().startswith('TCP') and len(l.split()) >= 4)
            r['tcp'] = dict(c); r['tcp_total'] = sum(c.values())
        except Exception as ex: r['tcp'] = {}; r['tcp_err'] = str(ex)[:120]
        if r['net']['status'] not in (204, 200): r['verdict'] = ('no_net', '這台電腦連不到網際網路（不是 TikTok 的問題）')
        elif r['tt']['akamai'] or r['tt']['status'] == 403: r['verdict'] = ('blocked', 'TikTok 擋了這個 IP（Access Denied／403）：先停止監控 10～15 分鐘，請求少了通常會自己解除')
        elif r['tt']['status'] is None: r['verdict'] = ('tt_down', 'TikTok 連不上（' + (r['tt']['err'] or '?') + '），一般網路正常 → 可以試「清 DNS 快取」')
        elif (r.get('tcp_total') or 0) > 12000: r['verdict'] = ('tcp_full', f'Windows 開著 {r["tcp_total"]:,} 條連線，可能塞滿了 → 試「重建這支程式的連線」，還不行就要重新啟動網路卡或重開機')
        else: r['verdict'] = ('ok', 'TikTok 和一般網路都正常')
        self._netfix()['diag'] = r
        try: _EvLog.get().engine('_netdiag', 'warning', {'message': json.dumps({k: r.get(k) for k in ('dns', 'tt', 'net', 'tcp_total', 'verdict')}, ensure_ascii=False)[:300]})
        except Exception: pass
        if done: self._ui_call.emit(lambda: done(r))
        return r

    def _net_flush_dns(self):
        try:
            if os.name != 'nt': return False, '只支援 Windows'
            out = subprocess.run(['ipconfig', '/flushdns'], capture_output=True, text=True, timeout=15, **_no_window_kwargs())
            ok = out.returncode == 0; self._netfix()['dns_t'] = time.time()
            return ok, (out.stdout or out.stderr or '').strip()[-160:]
        except Exception as ex: return False, str(ex)[:160]

    def _net_flush_dns_bg(self, cb):
        """TK_V0.8.34.038 ipconfig /flushdns 在背景跑（最多 15 秒，以前在畫面執行緒）；做完 cb(ok, msg) 回畫面執行緒."""
        def w():
            ok, msg = self._net_flush_dns()
            try: self._ui_call.emit(lambda ok=ok, msg=msg: cb(ok, msg))
            except Exception: pass
        threading.Thread(target=w, name='TikLiveFlushDns', daemon=True).start()

    def _net_rebuild_start(self, why):
        """Rebuild this program's own connections for the streamers that are NOT live, a few per minute (no burst to TikTok)."""
        N = self._netfix(); L = [u for u in list(self.engines) if self.engine_status.get(u) != 'LIVE' and u not in N['rebuild']]
        N['rebuild'] += L
        return len(L)

    def _net_rebuild_step(self, n):
        N = self._netfix(); done = []
        while N['rebuild'] and len(done) < n:
            u = N['rebuild'].pop(0); e = self.engines.get(u)
            if e is None or self.engine_status.get(u) == 'LIVE': continue
            try: e.close()
            except Exception: pass
            self.engines.pop(u, None); self.engine_status[u] = 'WAITING'; done.append(u)
        if done:
            try: self.start_monitor(auto=True)
            except Exception: self._ui_error('net rebuild')
        return done

    def _smart_build(self):
        """背景執行緒（每 3 小時一次）：最近 60 天每位主播的開播時間 → 一週 168 格／一天 24 格的次數. 一個小查詢，只讀."""
        try:
            now = time.time(); t0 = now - 60 * 86400; day0 = datetime.fromtimestamp(t0).strftime('%Y-%m-%d')
            rows = self._web_db('SELECT username, live_start_epoch, started_at FROM sessions WHERE started_at >= ? ORDER BY id DESC LIMIT 20000', (day0,))
            starts = {}
            for u, lse, st in rows:
                try: t = float(lse) if lse else datetime.fromisoformat(str(st)).timestamp()
                except Exception: continue
                if t0 <= t <= now + 600:
                    D0 = starts.setdefault(str(u), {}); b = int(t // 600); D0[b] = min(t, D0.get(b, t))     # 同一場斷線續寫（同一個開播時間）只算一次
            P = {}
            for u, S0 in starts.items():
                L = sorted(S0); keep = []; tt = []
                for b in L:
                    if not keep or b - keep[-1] >= 12: keep.append(b); tt.append(S0[b])   # 2 小時內又開＝同一段，只算第一次
                wk = [0] * 168; dy = [0] * 24
                for b in keep:
                    x = datetime.fromtimestamp(b * 600); wk[x.weekday() * 24 + x.hour] += 1; dy[x.hour] += 1
                first = keep[0] * 600 if keep else now
                P[u] = {'wk': wk, 'dy': dy, 'n': len(keep), 'days': max(7.0, min(60.0, (now - first) / 86400.0)),
                        'pt': self._smt_punct([x for x in tt if x >= now - 30 * 86400])}          # V0.7.42.043 開播準點度（最近 30 天）
            G = _cg()
            with G['lock']: G['smart_p'] = P; G['smart_t'] = now
            try:
                p = Path(PACKAGE_ROOT) / '_DB_SSD' / 'smart_sched.json'; p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp')
                tp.write_text(json.dumps({'t': now, 'p': P}), encoding='utf-8'); os.replace(tp, p)
            except Exception: pass
            self._wd_log(f'智慧排程：整理好 {len(P)} 位主播最近 60 天的開播時間（{sum(v["n"] for v in P.values())} 次開播）')
        except Exception:
            try: self._ui_error('智慧排程：整理開播時間')
            except Exception: pass
        finally:
            try: _cg()['smart_busy'] = False
            except Exception: pass

    def _smart_tick(self):
        """每分鐘（_cg_tick 裡）：算出現在誰在熱區、誰在冷門時段. 熱區加快的人數有上限（不會超過每分鐘檢查上限，不會讓 TikTok 限流）."""
        G = _cg(); now = time.time(); on = bool(self.cfg('conn.smart'))          # V1.2.71 使用者 11/29：智慧排程自己看「連線管控 → 智慧排程」，不再跟「⏸ 今天新增功能的自動背景工作」綁在一起（V0.7.42.049 綁的）
        try:                                                                    # 設定頁那個開關的說明也改掉（說明是開程式時就定好的文字，這裡補改一次）
            h_ = SETTINGS_BY_KEY['x742.auto']
            if '智慧排程（加快／放慢檢查）、' in h_.get('help', ''): h_['help'] = h_['help'].replace('智慧排程（加快／放慢檢查）、', '') + '（V1.2.71 起智慧排程不歸這個開關管，看「連線管控 → 智慧排程」。）'
        except Exception: pass
        c_pt = self.cfg('conn.smart_punct') is not False                         # V0.7.42.043 準點加快（預設開）
        G['smart_cfg'] = {'on': on, 'hot': float(self.cfg('conn.smart_hot') or 0.5), 'cold': float(self.cfg('conn.smart_cold') or 2)}
        if not on: G['smart'] = {}; return
        if 'smart_p' not in G:
            try:
                j = json.loads((Path(PACKAGE_ROOT) / '_DB_SSD' / 'smart_sched.json').read_text(encoding='utf-8'))
                G['smart_p'] = j.get('p') or {}; G['smart_t'] = float(j.get('t') or 0)
            except Exception: pass
        if now - float(G.get('smart_t') or 0) > 3 * 3600 and not G.get('smart_busy'):
            G['smart_busy'] = True; G['smart_t'] = now
            threading.Thread(target=self._smart_build, name='TikLiveSmartBuild', daemon=True).start()
        P = G.get('smart_p') or {}; pri = set(getattr(self, 'priority_streamers', []) or []); hot = []; cold = []; ptn = {}
        if P and not G.get('smart_pt_v') and not any('pt' in v for v in P.values()) and not G.get('smart_busy'):   # V0.7.42.043 舊的排程資料沒有準點度：重整一次
            G['smart_pt_v'] = True; G['smart_busy'] = True; G['smart_t'] = now
            threading.Thread(target=self._smart_build, name='TikLiveSmartBuild', daemon=True).start()
        for u in self._roster_ids():
            p = P.get(u)
            if not p or u in pri: continue
            try: dd = self._smt_pt_due(p.get('pt'), now) if c_pt else None
            except Exception: dd = None
            if dd is not None: ptn[u] = dd; hot.append((2.0, u)); continue          # V0.7.42.043 開播很準、快到平常的時間 → 排最前面（名額照舊，不會多）
            sc, cd = self._smart_score(p, now)
            if sc >= 0.2 and int(p.get('n') or 0) >= 3: hot.append((sc + (0.3 if u in (G.get('rv_late') or ()) else 0.0), u))   # 錄製檢討：常常晚連上的優先
            elif cd and u not in (G.get('rv_nocold') or ()): cold.append(u)
        hot.sort(reverse=True); c = G['cfg']
        rate_now = float(c.get('rate', 80)) * _CG_LEVEL_RATE[min(2, int(G['level']))] * (float(G.get('ramp') or 1.0) if int(G['level']) < 2 else 1.0)
        att1 = sum(1 for t in list(G['att'])[-600:] if now - t <= 60)
        room = max(0.0, rate_now * 0.8 - att1)                                  # 上限還沒用到的空間（只用一半，留 2 成給續寫／重點）
        k = 0 if int(G['level']) >= 2 else int(len(cold) * 0.5 + room * 0.5)     # 加快的名額＝冷門省下來的＋空著的一半；大幅放慢時完全不加快
        # V1.2.71 「放慢」那級也照名額加快：1.2.57 起這級長期停在 TikTok 的上限附近（每分鐘約 27 次、被拒 7%），總次數由排隊的水桶管住，
        # 加快只是把同樣的次數先給快開播的人（名額＝冷門省下來的一半），不會多發請求
        M = {u: 'cold' for u in cold}
        for sc, u in hot[:k]: M[u] = 'hot'
        G['smart'] = M; G['smart_hot_all'] = len(hot); G['smart_sc'] = {u: round(sc, 2) for sc, u in hot[:40]}
        G['smart_pt'] = {u: d for u, d in ptn.items() if M.get(u) == 'hot'}; G['smart_pt_all'] = len(ptn)

    def _smart_info(self):
        G = _cg(); M = G.get('smart') or {}; c = G.get('smart_cfg') or {}; nm = getattr(self, 'streamer_names', {}) or {}; sc = G.get('smart_sc') or {}
        hot = sorted([u for u, m in M.items() if m == 'hot'], key=lambda u: -sc.get(u, 0))
        blk = False                                                              # V1.2.71 不再被「⏸ 今天新增功能的自動背景工作」關掉
        return {'on': bool(c.get('on')), 'blocked': blk, 'hot': len(hot), 'hot_all': int(G.get('smart_hot_all') or 0), 'cold': sum(1 for m in M.values() if m == 'cold'),
                'hot_mult': c.get('hot', 0.5), 'cold_mult': c.get('cold', 2), 'built': float(G.get('smart_t') or 0), 'n': len(G.get('smart_p') or {}), 'nocold': len(G.get('rv_nocold') or ()), 'lv': int(G.get('level') or 0),
                'hot_list': [{'u': u, 'name': nm.get(u, u), 'p': round(min(1.0, sc.get(u, 0)) * 100), 'pt': (G.get('smart_pt') or {}).get(u)} for u in hot[:12]],
                'pt_now': len(G.get('smart_pt') or {}), 'pt_all': int(G.get('smart_pt_all') or 0),
                'pt_n': sum(1 for v in (G.get('smart_p') or {}).values() if (v.get('pt') or {}).get('lv') == 'sharp')}

    def _roster_review(self):
        """主播縮編建議: every streamer in the roster with how often they went live, last live, diamonds, and what the connection says."""
        m = self._streamer_stats() or {}; st = self.__dict__.get('_sstat') or {}; G = _cg(); now = time.time()
        last = self._streamer_last_live(max_age=300); rows = []
        for u in self._roster_ids():
            x = m.get(u) or {}; lt = float(x.get('last') or last.get(u) or 0); sess = int(x.get('sess') or (getattr(self, '_session_counts', None) or {}).get(u, 0) or 0)
            d = (now - lt) / 86400 if lt else None; dead = G['dead'].get(u, 0) >= 3; et = str(G['last'].get(u) or '')
            live = self.engine_status.get(u) == 'LIVE' or u in getattr(self, 'stream_grace', {}) or u in getattr(self, 'video_recorders', {})
            if live: sug, score = 'keep', 0
            elif d is not None and d <= 21: sug, score = 'keep', 0
            elif dead and sess == 0: sug, score = 'remove', 3
            elif sess == 0: sug, score = 'remove' if dead else 'maybe', 2
            elif d is not None and d > 60: sug, score = 'remove', 2
            elif d is not None and d > 21: sug, score = 'maybe', 1
            else: sug, score = 'keep', 0
            rows.append({'u': u, 'name': self.streamer_names.get(u, u), 'pri': u in self.priority_streamers, 'live': live, 'sess': sess,
                         's30': int(x.get('s30') or 0), 'last': lt or None, 'days': round(d, 1) if d is not None else None, 'dia': int(x.get('dia') or 0),
                         'd30': int(x.get('d30') or 0), 'peak': int(x.get('peak') or 0), 'dead': dead, 'et': et.split('←')[-1][:40], 'sug': sug, 'score': score,
                         'avatar': avatar_path(u).exists()})
        rows.sort(key=lambda r: (-r['score'], -(r['days'] if r['days'] is not None else 9999), r['dia']))
        c = _cg()['cfg']; n = len(rows); act = sum(1 for r in rows if r['days'] is not None and r['days'] <= int(c.get('stale_days', 7)))
        return {'rows': rows, 'ready': bool(st.get('ready')), 'stats_done': st.get('done'), 'stats_total': st.get('total'),
                'n': n, 'remove': sum(1 for r in rows if r['sug'] == 'remove'), 'maybe': sum(1 for r in rows if r['sug'] == 'maybe'),
                'per_min': round((act + (n - act) / max(1, int(c.get('stale_mult', 3)))) * 60 / max(10, int(self.normal_retry_seconds or 60))), 'rate': int(c.get('rate', 80))}

    def _roster_remove_many(self, users, why):
        """Remove several streamers from monitoring at once (their history stays). Live / recording ones are skipped.
        The roster file is copied to Package\\roster_backups first, so 匯入清單 can bring them back."""
        users = [str(u) for u in users if str(u)]; skip = []; done = []
        busy = set(getattr(self, 'video_recorders', {}) or {}) | set(getattr(self, 'experiment_recorders', {}) or {}) | set(getattr(self, 'stream_grace', {}) or {})
        try:
            bd = PACKAGE_DIR / 'roster_backups'; bd.mkdir(parents=True, exist_ok=True)
            if STREAMER_FILE.exists(): shutil.copy2(STREAMER_FILE, bd / time.strftime('roster_%Y%m%d_%H%M%S.json'))
            for old in sorted(bd.glob('roster_*.json'))[:-20]:
                try: old.unlink()
                except Exception: pass
        except Exception as ex: return {'ok': False, 'message': f'先備份主播清單失敗，沒有移除任何人：{ex}'}
        try:                                                                    # TK_V0.8.34.042 記下移除（之後再加回來會提醒）
            self._roster_removed_log(None, many=[(u, self.streamer_names.get(u, u)) for u in users if not (self.engine_status.get(u) == 'LIVE' or u in busy)])
        except Exception: pass
        for u in users:
            if self.engine_status.get(u) == 'LIVE' or u in busy: skip.append(u); continue
            e = self.engines.pop(u, None)
            if e is not None:
                try: e.stop()
                except Exception: pass
                threading.Thread(target=lambda e=e: e.close(), daemon=True).start()       # never wait for the engine on the window thread
            self.engine_status.pop(u, None); self.stream_live_start.pop(u, None); self.stream_viewers.pop(u, None); self.stream_peak.pop(u, None)
            self.stream_total_viewers.pop(u, None); self.priority_streamers.discard(u); self.tab_order = [x for x in self.tab_order if x != u]
            it = self._find_stream_item(u)
            if it is not None: self.stream_list.takeItem(self.stream_list.row(it))
            self.streamer_names.pop(u, None); done.append(u)
        if done:
            if self.current_username in done:
                rem = self._streamer_records(); self.current_username = rem[0]['username'] if rem else ''
            self.save_streamer_library(); self.ui_settings.setValue('priority_streamers', sorted(self.priority_streamers))
            for f in (self.update_selected_count, self.rebuild_diag_checks, self.update_stream_tabs, self.update_pending_tiles, self.rebuild_streamer_manager_page, self._write_portable_settings):
                try: f()
                except Exception: pass
            self._wd_log(f'主播縮編（{why or "手動"}）：移除 {len(done)} 位（紀錄保留，清單備份在 Package\\roster_backups）：' + '、'.join('@' + u for u in done[:60]) + ('…' if len(done) > 60 else ''))
        return {'ok': True, 'removed': done, 'skipped': skip, 'message': f'已移除 {len(done)} 位' + (f'；{len(skip)} 位正在直播／錄影，先不移除' if skip else '') + '。歷史紀錄都保留；清單備份在 Package\\roster_backups，可以用「匯入清單」加回來。'}

    def _streamer_stats(self):
        """V0.6.35 username -> totals over all sessions (主播分類). Rewritten after V0.6.32 never finished on the 24/7 PC:
        the old version ran two GROUP BY scans over the whole gifts/comments tables in Windows "background" IO mode (very low
        priority → starved by recording IO for 10+ minutes, holding one long read transaction that also blocks WAL recycling).
        Now: one tiny indexed query per session (short transactions, paced), results of ended sessions are cached on disk forever
        (LOG/../cache/sess_sums.json), so only new sessions are counted later. Partial results show while it runs; errors are logged."""
        c = self.__dict__.setdefault('_sstat', {'t': 0, 'm': {}, 'busy': False})
        for k, v in (('done', 0), ('total', 0), ('err', ''), ('ready', False)): c.setdefault(k, v)
        if time.time() - c['t'] > 1800 and not c['busy']:
            c['busy'] = True; c['err'] = ''
            def build(sess, sums):
                m = {}; now = time.time()
                iso = lambda v: datetime.fromisoformat(str(v)).timestamp() if v else None
                for sid, u, st, en, lse, tv, pk in sess:
                    x = m.setdefault(str(u), {'sess': 0, 'last': 0, 'dia': 0, 'cmt': 0, 'dur': 0, 'view': 0, 'peak': 0, 'ids': [], 'pcts': [], 's30': 0, 'd30': 0})
                    dc = sums.get(str(sid)) or (0, 0)
                    x['sess'] += 1; x['ids'].append(int(sid)); x['dia'] += int(dc[0] or 0); x['cmt'] += int(dc[1] or 0)
                    x['view'] += int(tv or 0); x['peak'] = max(x['peak'], int(pk or 0))
                    try: s0 = float(lse) if lse else iso(st)
                    except Exception: s0 = None
                    try: e1 = iso(en) or now; m0 = iso(st)
                    except Exception: e1 = now; m0 = None
                    if s0:
                        x['last'] = max(x['last'], s0); x['dur'] += max(0, int(e1 - s0))
                        if now - s0 <= 30 * 86400: x['s30'] += 1; x['d30'] += int(dc[0] or 0)       # V0.6.47 主播縮編
                        if m0 and e1 > s0: x['pcts'].append(max(0.0, min(100.0, (e1 - max(m0, s0)) / (e1 - s0) * 100)))
                for x in m.values():
                    x['pct'] = round(sum(x['pcts']) / len(x['pcts'])) if x['pcts'] else None; x.pop('pcts', None)
                return m
            def work():
                cf = Path(str(DB_PATH)).parent / 'cache' / 'sess_sums.json'; cache = {}; tmp = {}; con = None; ok = False; cf_old = LOG_DIR.parent / 'cache' / 'sess_sums.json'
                def save():
                    try:
                        cf.parent.mkdir(parents=True, exist_ok=True); t = cf.with_suffix('.tmp')
                        t.write_text(json.dumps(cache, separators=(',', ':')), encoding='utf-8'); os.replace(t, cf)
                    except Exception: pass
                try:
                    try: cache = json.loads((cf if cf.exists() else cf_old).read_text(encoding='utf-8')) or {}
                    except Exception: cache = {}
                    con = sqlite3.connect(str(DB_PATH), timeout=2); con.execute('PRAGMA busy_timeout=1500'); _dbjob_add('主播統計', con)
                    sess = con.execute("SELECT id,username,started_at,ended_at,live_start_epoch,COALESCE(last_total_viewers,0),COALESCE(peak_viewers,0) FROM sessions ORDER BY id DESC").fetchall()
                    try: active = set(self._web_active_sids())
                    except Exception: active = set()
                    c['total'] = len(sess); c['done'] = 0; n_new = 0; t_part = time.time()
                    for row in sess:
                        sid, en = int(row[0]), row[3]; key = str(sid); final = bool(en) and sid not in active
                        if not (final and key in cache):
                            d = con.execute('SELECT COALESCE(SUM(diamonds),0) FROM gifts WHERE session_id=?', (sid,)).fetchone()[0]
                            n = con.execute('SELECT COUNT(*) FROM comments WHERE session_id=?', (sid,)).fetchone()[0]
                            (cache if final else tmp)[key] = [int(d or 0), int(n or 0)]; n_new += 1
                            if n_new % 10 == 0: time.sleep(0.03)            # 慢慢來，不搶錄影的硬碟
                            if n_new % 300 == 0: save()
                        c['done'] += 1
                        if time.time() - t_part > 3:                        # 邊算邊顯示
                            c['m'] = build(sess, {**cache, **tmp}); t_part = time.time()
                    c['m'] = build(sess, {**cache, **tmp}); c['ready'] = True; ok = True
                    if n_new: save()
                except Exception as ex:
                    c['err'] = str(ex)[:200]; save()
                    try: (LOG_DIR / 'update_log.txt').open('a', encoding='utf-8').write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] 主播統計失敗：{ex}\n')
                    except Exception: pass
                finally:
                    if con is not None:
                        try: _dbjob_done(con)
                        except Exception: pass
                        try: con.close()
                        except Exception: pass
                    c['t'] = time.time() if ok else time.time() - 1800 + 120   # 失敗 2 分鐘後再試，不會一直狂試
                    c['busy'] = False
            threading.Thread(target=work, daemon=True, name='streamer-stats').start()
        return c['m']

    def _bg(self, fn, done):
        """Run fn on a worker thread, hand the result to done() on the UI thread."""
        def run():
            try: r = fn()
            except Exception as ex: r = {'error': f'{type(ex).__name__}: {ex}'}
            self._ui_call.emit(lambda r=r: done(r))
        threading.Thread(target=run, daemon=True).start()

    def _mq_clean(self):
        """V0.8.12（背景，每分鐘）：轉檔排隊裡「資料夾已經不在」（改名接手、搬走、轉完了）或「已經沒有 FLV」的、重複的，從清單拿掉.
        以前會留下來：排隊顯示 320 部，C 上其實只有 126 場還沒轉. 拿掉的那些，原本等著的執行緒輪到時看不到檔案，會自己結束."""
        q = _merge_queue(); w = list(q.get('waiting') or []); seen = set(); drop = []
        act = {str(x) for x in (_mq_act_t(q) + tuple((c_ or {}).get('folder') for c_ in _mq_cur_t(q))) if x}
        for f in w:
            f = str(f)
            if f in act: continue
            if f in seen: drop.append(f); continue
            seen.add(f)
            try:
                p = Path(f)
                if not p.exists() or not any(x.stat().st_size > 0 for x in p.glob('*.flv')): drop.append(f)
            except Exception: pass
        n = 0
        for f in drop:
            try: list.remove(q['waiting'], f); n += 1
            except Exception: pass
        if n:
            try: self._wd_log(f'轉檔排隊：清掉 {n} 筆已經不在／沒有 FLV／重複的（排隊數字才會跟實際一樣）')
            except Exception: pass

    def _conn_note(self, u, k, d):
        now = time.time(); C = self.__dict__.setdefault('_conn', {}); x = C.setdefault(str(u), {'fails': 0})
        if k == 'connected': x.update(ok_t=now, fails=0, last='LIVE', msg='', etype='', http=None, t=now)
        elif k in ('retry', 'error'):
            cat = self._conn_classify(d.get('etype', ''), d.get('message', ''), d.get('http'))
            x.update(t=now, last=cat, msg=str(d.get('message') or '')[:240], etype=str(d.get('etype') or ''), http=d.get('http'),
                     fails=(x.get('fails', 0) + 1) if cat != 'OFFLINE' else 0, retry=d.get('retry'))
            self.__dict__.setdefault('_conn_log', deque(maxlen=5000)).append((now, str(u), cat))
        elif k == 'connecting': x['try_t'] = now
        if k in ('comment', 'gift', 'like', 'join', 'follow', 'share', 'song', 'connected'): x['act_t'] = now      # V0.6.53 連線假活著偵測
        elif k == 'viewers':
            v = (d.get('viewers'), d.get('total_viewers'))
            if v != x.get('vw'): x['vw'] = v; x['act_t'] = now
        elif k in ('ended', 'disconnected', 'grace', 'stopped'):
            if x.get('last') == 'LIVE': x.update(last='WAIT', t=now, end_t=now)

    def _conn_expected(self):
        """How many of these streamers were live at this clock time on each of the last 7 days (average) - from the history."""
        now = time.time(); vals = []
        for dd in range(1, 8):
            t = now - dd * 86400
            r = self._web_db(f"SELECT COUNT(DISTINCT s.username) FROM sessions s WHERE {self._WEB_E} <= ? AND (s.ended_at IS NULL OR s.ended_at >= ?) AND {self._WEB_E} >= ?",
                             (t, datetime.fromtimestamp(t).isoformat(), t - 86400))
            if r and r[0][0] is not None: vals.append(int(r[0][0]))
        return (round(sum(vals) / len(vals), 1) if vals else None), vals

    def _conn_info(self, users):
        """users: the roster, read on the window's thread by the caller (this may run on a worker thread)."""
        now = time.time(); C = dict(self.__dict__.get('_conn') or {}); rows = []; cnt = Counter()
        if users is None: users = self._roster_ids()
        for u in [x for x in users if x]:
            st = self.engine_status.get(u, 'OFFLINE'); x = C.get(u) or {}
            cat = 'LIVE' if st == 'LIVE' else (x.get('last') if x.get('last') and x.get('last') != 'LIVE' else 'WAIT')
            if u not in self.engines: cat = 'WAIT'
            cnt[cat] += 1
            ic, lab = self.CONN_CATS.get(cat, ('•', cat))
            rows.append({'u': u, 'name': self.streamer_names.get(u, u), 'cat': cat, 'icon': ic, 'label': lab, 'status': st, 'msg': x.get('msg', ''), 'etype': x.get('etype', ''),
                         'http': x.get('http'), 'fails': x.get('fails', 0), 'ok_t': x.get('ok_t'), 't': x.get('t'), 'monitored': u in self.engines})
        order = ['BLOCK', 'RATE', 'SIGN', 'ROOM', 'NET', 'NOTFOUND', 'AGE', 'OTHER', 'OFFLINE', 'WAIT', 'LIVE']
        rows.sort(key=lambda r: (order.index(r['cat']) if r['cat'] in order else 99, -(r['t'] or 0)))
        L = [e for e in list(self.__dict__.get('_conn_log') or []) if now - e[0] < 1800]
        recent = Counter(c for _t, _u, c in L)
        try: exp, exp_days = self._conn_expected()
        except Exception: exp, exp_days = None, []
        n_live = cnt.get('LIVE', 0); n_mon = sum(1 for r in rows if r['monitored'])
        probe = dict(self.__dict__.get('_conn_probe') or {})
        v = self._conn_verdict(cnt, recent, n_live, n_mon, exp, probe)
        return {'t': now, 'rows': rows, 'counts': dict(cnt), 'recent': dict(recent), 'n_live': n_live, 'n_mon': n_mon, 'n_roster': len(rows),
                'expected': exp, 'expected_days': exp_days, 'verdict': v, 'probe': probe, 'cats': {k: list(x) for k, x in self.CONN_CATS.items()},
                'retry_normal': int(self.cfg('retry.normal')), 'uptime': round(now - getattr(self, '_t_started', now))}

    def _conn_verdict(self, cnt, recent, n_live, n_mon, exp, probe):
        bad = lambda k: max(cnt.get(k, 0), 1 if recent.get(k, 0) >= 3 else 0)
        pr = probe.get('results') or []; pc = Counter(r.get('code') for r in pr)
        known_live_offline = [r for r in pr if r.get('known_live') and r.get('code') == 'OFFLINE']
        if not n_mon: return {'level': 'info', 'title': '目前沒有在監控', 'detail': '按「開始監控」後，這裡會依每位主播的連線結果判斷狀況。', 'advice': []}
        common = '已經連上的直播不受影響（連線建好後會一直保持）；被限制的通常只有「新的連線」。'
        if bad('BLOCK') >= 2 or pc.get('WAF', 0) + pc.get('BLOCKED', 0) >= 2:
            return {'level': 'bad', 'title': '⛔ TikTok 正在拒絕這台電腦的新連線（很像 IP／裝置被限制）',
                    'detail': f'{cnt.get("BLOCK", 0)} 位主播被 TikTok 直接拒絕（403／Blocked／驗證）。' + common,
                    'advice': ['先按「停止監控」讓 IP 冷卻 30～60 分鐘再開（一直重試會延長限制）', '重開數據機／光世代路由器，通常會換到新的 IP，換了就能馬上恢復',
                               f'把「設定 → 連線與監控 → 一般主播 檢查間隔」從 {int(self.cfg("retry.normal"))} 秒調長（例如 120～180 秒），減少請求']}
        if bad('RATE') >= 2:
            return {'level': 'warn', 'title': '⏳ 簽章伺服器在限流（不是 TikTok 封 IP）',
                    'detail': f'{cnt.get("RATE", 0)} 位主播卡在「請求太多」。每次新連線都要先向簽章伺服器（TikTokLive 用的第三方服務）拿簽名，短時間連太多次會被它暫時限制。' + common,
                    'advice': ['不用重開機、不用換 IP，等它自己恢復（通常幾分鐘到 1 小時）', f'把「一般主播 檢查間隔」從 {int(self.cfg("retry.normal"))} 秒調長，或減少「重點主播」的數量',
                               '盡量不要一直按「停止／開始監控」：每按一次，全部主播都會重新拿一次簽名']}
        if bad('SIGN') >= 2:
            return {'level': 'warn', 'title': '✍ 簽章伺服器異常（對方伺服器的問題）', 'detail': f'{cnt.get("SIGN", 0)} 位主播拿不到簽名。這是 TikTokLive 用的第三方簽章服務出狀況，跟你的 IP 無關。' + common,
                    'advice': ['等它恢復即可，程式會自動重試', '如果超過幾個小時都這樣，可能要更新 TikTokLive 套件（告訴 Claude）']}
        if bad('ROOM') >= 2:
            return {'level': 'warn', 'title': '？ 抓不到直播間資訊', 'detail': f'{cnt.get("ROOM", 0)} 位主播在「找直播間」這一步就失敗。常見原因是 TikTok 對這個 IP 要求驗證（輕度限制），或 TikTok 網頁改版。' + common,
                    'advice': ['按下面的「主動檢查」，輸入一位你確定正在直播的主播，看 TikTok 回什麼', '如果主動檢查也失敗：停止監控 30 分鐘或重開數據機換 IP']}
        if cnt.get('NET', 0) >= max(2, n_mon // 3):
            return {'level': 'warn', 'title': '⚠ 網路不穩／連線逾時', 'detail': f'{cnt.get("NET", 0)} 位主播連線逾時或中斷，比較像是網路本身的問題（或電腦卡住時連線逾時）。',
                    'advice': ['檢查網路是否正常（其他網站能不能開）', '如果是電腦剛剛卡住造成的，等一兩分鐘程式會自動重連']}
        if known_live_offline:
            return {'level': 'bad', 'title': '⛔ 你確定在直播的主播，TikTok 卻回「沒開播」',
                    'detail': f'主動檢查 @{known_live_offline[0]["user"]}：TikTok 回答「沒開播」，但你確定他在直播。這表示 TikTok 對這個 IP 回假的結果（隱性限制）。' + common,
                    'advice': ['停止監控 30～60 分鐘讓 IP 冷卻，或重開數據機換 IP', '恢復後把「一般主播 檢查間隔」調長一點']}
        off = cnt.get('OFFLINE', 0)
        if exp is not None and exp >= 6 and n_live + 0.0 <= exp * 0.4 and off >= n_mon * 0.5:
            return {'level': 'warn', 'title': f'❓ 現在只抓到 {n_live} 位直播，但平常這個時段約有 {exp:.0f} 位',
                    'detail': 'TikTok 對大部分主播都回「沒開播」，沒有看到明確的拒絕或限流錯誤。可能是今天大家真的比較少開，也可能是 TikTok 對這個 IP 回假的「沒開播」（隱性限制）。',
                    'advice': ['按下面的「主動檢查」，輸入一位你確定正在直播的主播：如果 TikTok 回「沒開播」，就是被限制了', '確定被限制：停止監控 30～60 分鐘或重開數據機換 IP']}
        return {'level': 'ok', 'title': '✔ 看起來正常', 'detail': f'{n_live} 位直播中，{off} 位 TikTok 說沒開播' + (f'（平常這個時段約 {exp:.0f} 位）' if exp is not None else '') + '，沒有看到被拒絕或限流的錯誤。',
                'advice': []}

    def _conn_probe_start(self, users, known_live):
        """Ask TikTok directly about a few streamers (web page check, no sign server), one by one with a pause in between."""
        P = self.__dict__.setdefault('_conn_probe', {})
        if P.get('running'): return False
        users = [str(u).lstrip('@').strip() for u in users if str(u).strip()][:6]
        if not users: return False
        P.clear(); P.update(running=True, t=time.time(), users=users, results=[])
        kl = {str(u).lstrip('@').strip().lower() for u in known_live}
        def work():
            try:
                for i, u in enumerate(users):
                    if i: time.sleep(2.0)
                    try: r = quick_live_probe_tl(u, '')
                    except Exception as ex: r = {'user': u, 'code': 'NET', 'reason': str(ex), 'ms': 0, 'steps': []}
                    r = {k: r.get(k) for k in ('user', 'code', 'reason', 'ms')}; r['label'] = self.QUICK_LABEL.get(r['code'], r['code']); r['known_live'] = u.lower() in kl
                    P['results'].append(r)
            finally:
                P['running'] = False; P['done_t'] = time.time()
                try: self._wd_log('連線主動檢查：' + '，'.join(f'@{r["user"]} {r["label"]}' for r in P['results']))
                except Exception: pass
        threading.Thread(target=work, name='TikLiveConnProbe', daemon=True).start()
        return True

    def _conn_probe_pick(self):
        """Streamers not connected now that were most often live at this time of day."""
        live = {u for u, s in self.engine_status.items() if s == 'LIVE'}
        r = self._web_db(f"SELECT s.username, COUNT(*) n FROM sessions s WHERE {self._WEB_E} >= ? GROUP BY s.username ORDER BY n DESC LIMIT 40", (time.time() - 14 * 86400,))
        roster = {str(self.stream_list.item(i).data(Qt.UserRole) or '') for i in range(self.stream_list.count())}
        return [u for u, _n in r if u in roster and u not in live][:4]

    def _conn_probe_click(self):
        u = self.conn_probe_user.text().strip().lstrip('@')
        users = ([u] if u else []) + [x for x in self._conn_probe_pick() if x != u]
        if not self._conn_probe_start(users[:5], known_live=[u] if u else []): self.statusBar().showMessage('已經在檢查中，請稍候', 3000)
        QTimer.singleShot(300, self._conn_refresh)

    def _conn_refresh(self):
        if not hasattr(self, 'conn_tb'): return
        def done(d):
            if not isinstance(d, dict) or d.get('error'): self.conn_verdict.setText('讀取失敗：' + str((d or {}).get('error'))); return
            v = d['verdict']; col = {'bad': '#ff5c5c', 'warn': '#f0ad4e', 'ok': '#45d483'}.get(v['level'], THEME['text'])
            sub = THEME['subtext']
            chips = '　'.join(f'{self.CONN_CATS[k][0]} {self.CONN_CATS[k][1]} <b>{n}</b>' for k, n in sorted(d['counts'].items(), key=lambda kv: -kv[1]) if k in self.CONN_CATS)
            exp = f'；平常這個時段約 {d["expected"]:.0f} 位在直播' if d.get('expected') is not None else ''
            h = (f'<span style="font-size:13pt;font-weight:800;color:{col}">{v["title"]}</span><br>{v["detail"]}'
                 + (''.join(f'<br>　• {a}' for a in v['advice']) if v['advice'] else '')
                 + f'<br><span style="color:{sub}">監控 {d["n_mon"]}/{d["n_roster"]} 位 · 直播中 {d["n_live"]} 位{exp}<br>{chips}</span>')
            P = d.get('probe') or {}
            if P.get('users'):
                h += f'<br><b>主動檢查</b>（{self._fmt_clk(P.get("t"))}）' + ('：檢查中…' if P.get('running') else '') + '　' + '　'.join(
                    f'@{r["user"]} {r["label"]}' + ('（你確定在播）' if r.get('known_live') else '') for r in P.get('results') or [])
            self.conn_verdict.setText(h)
            R = d['rows']; tb = self.conn_tb; tb.setRowCount(len(R))
            for i, r in enumerate(R):
                vals = [f'{r["icon"]} {r["label"]}', f'{r["name"]} @{r["u"]}' if r['name'] != r['u'] else f'@{r["u"]}',
                        (self._fmt_clk(r['t']) if r.get('t') else '') + (f' · {r["etype"]}' if r.get('etype') else '') + (f' · HTTP {r["http"]}' if r.get('http') else ''),
                        str(r['fails'] or ''), self._fmt_clk(r['ok_t']) if r.get('ok_t') else '', r.get('msg') or '']
                for j, s in enumerate(vals):
                    it = tb.item(i, j)
                    if it is None: it = QTableWidgetItem(); tb.setItem(i, j, it)
                    if it.text() != s: it.setText(s)
            if P.get('running'): QTimer.singleShot(2500, self._conn_refresh)
        users = self._roster_ids(); self._bg(lambda: self._conn_info(users), done)

    def _roster_tier(self, u, hours, live):
        """V0.6.04 → (section, tier, band text). section stays live/normal/stale for old code; tier = live/normal/d3/d7/never."""
        if live: return 'live','live',''
        a,b=self._tier_days()
        r=(_deep_state().get('results') or {}).get(u)
        tag=f' · 測：{r["label"]}' if r else ''
        if hours is None: return 'stale','never','從沒開播過（0 場）'+tag
        txt='上次直播 不到 1 小時前' if hours<1 else (f'上次直播 {hours:,.0f} 小時前' if hours<48 else f'上次直播 {hours/24:,.1f} 天前')
        if hours>=b*24: return 'stale','d7',txt+tag
        if hours>=a*24: return 'stale','d3',txt+tag
        return 'normal','normal',txt+self._next_hint(u)

    def phone_server_apply(self):
        from PySide6.QtNetwork import QTcpServer, QHostAddress
        srv=getattr(self,'_phone_srv',None)
        want=bool(self.cfg('phone.enabled')); port=int(self.cfg('phone.port'))
        if srv is not None and (not want or srv.serverPort()!=port):
            srv.close(); self._phone_srv=None; srv=None
        if want and srv is None:
            srv=QTcpServer(self); srv.newConnection.connect(self._phone_new_conn)
            if not srv.listen(QHostAddress.AnyIPv4,port):
                self._phone_srv=None; self._phone_tries=getattr(self,'_phone_tries',0)+1
                if self._phone_tries<=8: QTimer.singleShot(2000,self.phone_server_apply)      # e.g. right after a hot update the old window still holds it
                self._phone_state=f'手機新增無法啟動（埠 {port} 被占用？可在 設定 → 主播清單 換一個埠）'
            else:
                self._phone_srv=srv; self._phone_state=''; self._phone_tries=0
        self._phone_update_label()

    def _phone_update_label(self, _from_ts):
        lab=getattr(self,'phone_label',None)
        if lab is None: return
        if not _from_ts: self._tailscale_refresh()
        if not self.cfg('phone.enabled'): lab.setText('📱 手機網頁：已關閉（設定 → 主播清單）'); return
        st=getattr(self,'_phone_state','')
        if st: txt=st
        elif self.cfg('remote.tunnel'):
            txt=('🌐 手機網頁：<b>'+self.remote_url()+'</b>') if self.remote_url() else ('🌐 '+(getattr(self,'_remote_state','') or '外網連線建立中…'))
        else: txt=f'📱 手機網頁（同一個 Wi-Fi）：<b>{self.phone_url()}</b>'
        if self.tailscale_url():
            txt+=('　｜　📱 App（Tailscale）：<b>' if self.tailscale_url().startswith('https') else '　｜　🔒 Tailscale：<b>')+self.tailscale_url()+'</b>'
        if self.cfg('remote.portforward'):
            self._public_ip_refresh()
            txt+=('　｜　🏠 自架外網：<b>'+self.public_url()+'</b>') if self.public_url() else '　｜　🏠 正在取得對外 IP…'
        txt+='　—　可看直播中、歷史回放（影片＋留言），並新增主播'
        lab.setText(txt)
        b=getattr(self,'remote_btn',None)
        if b is not None: b.setText('🌐 外網網址（按一下複製）' if self.remote_url() else ('🌐 外網準備中…' if self.cfg('remote.tunnel') else '🌐 一鍵開啟外網'))

    def _phone_send(self, sock, code, body, ctype, extra, cache):
        md_=None
        if isinstance(body,str):
            if len(body)>200000:   # V1.1.96 同一份整頁：編碼＋指紋只算一次（不用每次在畫面執行緒重算 1.6 MB）
                import hashlib; E_=self.__dict__.setdefault('_pg_enc',[])
                hit=next((e for e in E_ if e[0] is body),None)
                if hit is None:
                    hit=(body,body.encode('utf-8')); hit+=(hashlib.md5(hit[1]).digest(),); E_.insert(0,hit); del E_[3:]
                body,md_=hit[1],hit[2]
            else: body=body.encode('utf-8')
        if code.startswith('200') and len(body)>200000 and 'html' in ctype and not cache:   # V1.1.84 整頁加 ETag：內容沒變 → 304（手機不用再下載 3 MB）
            import hashlib; md_=md_ or hashlib.md5(body).digest(); et_='"p'+md_.hex()[:20]+'"'
            if str((getattr(sock,'_hdr',{}) or {}).get('if-none-match',''))==et_:
                try: sock.write(f'HTTP/1.1 304 Not Modified\r\nETag: {et_}\r\nCache-Control: no-cache\r\nConnection: close\r\n\r\n'.encode('ascii')); sock.flush(); sock.disconnectFromHost()
                except Exception: pass
                return
            extra+=f'ETag: {et_}\r\n'; cache=-1
        # V0.5.30 compress text (history chat can be a few MB) - saves mobile / ngrok data
        if len(body)>2048 and ('json' in ctype or 'html' in ctype) and 'gzip' in str((getattr(sock,'_hdr',{}) or {}).get('accept-encoding','')):
            import gzip
            if len(body)>200000 and 'html' in ctype:                          # V1.1.82 整頁（約 3 MB）壓縮過的留著：同樣內容不再每次在畫面執行緒重壓（約 0.1 秒）
                import hashlib; k_=md_ or hashlib.md5(body).digest(); C_=self.__dict__.setdefault('_gz_page_c',{})
                z_=C_.get(k_)
                if z_ is None:
                    z_=gzip.compress(body,1)   # V1.5.38 更新後第一次開：先快壓（0.02 秒）馬上給，背景再壓最小的（9 級 0.25 秒，以前在畫面執行緒做）
                    def zz_(b_=body,k_=k_):
                        x_=gzip.compress(b_,9)
                        if len(C_)>=6: C_.pop(next(iter(C_)),None)
                        C_[k_]=x_
                    _bg_do(zz_)
                body=z_
            else: body=gzip.compress(body,4 if len(body)>262144 else 6)   # V1.1.100 大的資料用快一點的壓縮（畫面執行緒少一半時間、只大約 3%）
            extra+='Content-Encoding: gzip\r\nVary: Accept-Encoding\r\n'
        if getattr(sock,'_cors',None): extra+=f'Access-Control-Allow-Origin: {sock._cors}\r\nAccess-Control-Allow-Credentials: true\r\nVary: Origin\r\n'   # V1.4.18
        cc='no-cache' if cache==-1 else (f'private, max-age={int(cache)}' if cache else 'no-store')
        head=f'HTTP/1.1 {code}\r\nContent-Type: {ctype}\r\nContent-Length: {len(body)}\r\nCache-Control: {cc}\r\n{extra}Connection: close\r\n\r\n'.encode('ascii')
        try: sock.write(head+body); sock.flush(); sock.disconnectFromHost()
        except Exception: pass

    def _phone_read(self, sock):
        try: chunk=bytes(sock.readAll())
        except Exception: return
        if getattr(sock,'_routed',False): return            # one request per connection (video pieces keep the socket open)
        hp=getattr(sock,'_hp',None)
        if hp is None:
            sock._buf+=chunk; buf=sock._buf
            if b'\r\n\r\n' not in buf:
                if len(buf)>65536: self._phone_send(sock,'413 Too Large','')
                return
            i_=buf.index(b'\r\n\r\n'); head=buf[:i_]
            lines=head.decode('latin-1').split('\r\n'); parts=lines[0].split(' ')
            if len(parts)<2: self._phone_send(sock,'400 Bad Request',''); return
            method,path=parts[0],parts[1]
            hdr={k.strip().lower():v.strip() for k,v in (l.split(':',1) for l in lines[1:] if ':' in l)}
            need=int(hdr.get('content-length','0') or 0)
            if need>40*1024*1024: sock._routed=True; self._phone_send(sock,'413 Too Large','{"ok":false,"message":"檔案太大（上限 40 MB）"}','application/json; charset=utf-8'); return
            hp=sock._hp=(method,path,hdr,need); sock._body=bytearray(buf[i_+4:]); sock._buf=b''   # TK_V0.9.94 標頭只解一次、內容用 bytearray 累加（大檔分塊上傳不會一直整包複製）
        else: sock._body+=chunk
        method,path,hdr,need=hp
        if len(sock._body)<need: return                 # wait for the rest
        body=bytes(sock._body); sock._body=bytearray()
        sock._hdr=hdr; sock._routed=True
        try: _IoGovernor.get().reading()                    # V0.5.74 phone page in use: conversions give way so pages load fast
        except Exception: pass
        try: self._web_route(sock,method,path,body[:need])         # V0.5.26 dashboard + add, read-only data
        except Exception as ex:
            self._phone_send(sock,'500 Error',f'error: {ex}')

    def _phone_added(self, sock, text, prev, nvid, unp, src):
        res=self.add_streamers_from_text(text,source=src,hold=set((prev or {}).keys()),unp=unp)
        if nvid: res['ttdl']=nvid; res['message']=f'開始下載 {nvid} 個（影片／IG）；'+res['message']
        if prev:
            res['ask']=[dict(p,text=self._roster_prev_text(p)) for p in prev.values()]
            res['message']=('；'.join(x for x in [res['message'] if res['message']!='沒有變更' else ''] if x)+('；' if res['message']!='沒有變更' else '')
                            +f'{len(prev)} 位以前加過，等你確認')
        self._phone_send(sock,'200 OK' if (res['added'] or res['renamed'] or res['same'] or prev or nvid or res.get('pz') or res.get('unpz')) else '422 Unprocessable',json.dumps(res,ensure_ascii=False),'application/json; charset=utf-8')
        try: self.statusBar().showMessage('📱 手機：'+res['message'])
        except Exception: pass
        if res['added'] and self._tray:
            try: self._tray.showMessage('TikLive Monitor','📱 手機新增：'+'、'.join(res['added']),QSystemTrayIcon.Information,3000)
            except Exception: pass

    def streamer_paste_apply(self):
        text=self.streamers_paste.toPlainText()
        if re.search(r'(?:vt|vm)\.tiktok\.com/|tiktok\.com/t/',text):          # short share links: resolve first
            self.streamers_paste_result.setText('正在解析短網址…')
            def worker(text=text):
                t=self._phone_expand_short_links(text)
                self._ui_call.emit(lambda t=t: (self.streamers_paste.setPlainText(t), self.streamer_paste_apply()))
            threading.Thread(target=worker,daemon=True).start(); return
        vids,rest_=self._ttdl_split(text)                                       # TK_V0.8.34.044 一般影片網址：下載 MP4
        if vids:
            self._ttdl_add(vids); text=rest_
            if not parse_streamer_paste(text):
                self.streamers_paste_result.setText(f'開始下載 {len(vids)} 個（TikTok 影片／IG 貼文；完成會顯示在下方狀態列）'); self.streamers_paste.clear(); return
        entries=parse_streamer_paste(text)
        if not entries:
            self.streamers_paste_result.setText('看不懂貼上的內容：請貼 TikTok 主播網址、[帳號](網址)＋暱稱，或 @帳號'); return
        try:                                                                    # TK_V0.8.34.042 以前加過、後來刪掉的：先問要不要加
            have={str(x).casefold() for x in self._roster_ids()}
            prev=self._roster_prev_info([u for u,_n in entries if u.casefold() not in have])
        except Exception: prev={}
        if prev:
            L=list(prev.values()); body='\n'.join('• '+self._roster_prev_text(p) for p in L[:30])+(f'\n…還有 {len(L)-30} 位' if len(L)>30 else '')
            mb=QMessageBox(self); mb.setWindowTitle('以前加過的主播'); mb.setIcon(QMessageBox.Question)
            mb.setText(f'這 {len(L)} 位以前加過、後來刪掉了，還要加回來嗎？\n\n{body}')
            b_all=mb.addButton('全部加入',QMessageBox.AcceptRole); b_new=mb.addButton('只加新的' if len(L)<len(entries) else '都不加',QMessageBox.RejectRole); mb.addButton('取消',QMessageBox.DestructiveRole)
            mb.exec(); c_=mb.clickedButton()
            if c_ is b_new:
                hk={u.casefold() for u in prev}; entries=[(u,n) for u,n in entries if u.casefold() not in hk]
                if not entries: self.streamers_paste_result.setText('沒有加入（都是以前加過的）'); return
            elif c_ is not b_all: self.streamers_paste_result.setText('已取消'); return
        unpz=[]
        try:                                                                    # V1.1.62 封存中的主播又被新增：解封或取消
            PZ=self._paused(); mp={str(x).casefold(): str(x) for x in self._roster_ids()}
            pzl=[mp[u.casefold()] for u,_n in entries if mp.get(u.casefold()) in PZ]
        except Exception: pzl=[]
        if pzl:
            body='\n'.join('• '+self.streamer_names.get(u,u)+'（@'+u+'）'+(('・'+self._rv_grade_of(u)) if self._rv_grade_of(u) else '') for u in pzl[:30])
            mb=QMessageBox(self); mb.setWindowTitle('封存中的主播'); mb.setIcon(QMessageBox.Question)
            mb.setText(f'這 {len(pzl)} 位目前封存中，要解封（移回來繼續監控）嗎？\n\n{body}\n\n取消＝這幾位不新增，維持封存')
            b_un=mb.addButton('解封',QMessageBox.AcceptRole); mb.addButton('取消',QMessageBox.RejectRole); mb.exec()
            if mb.clickedButton() is b_un:
                for u in pzl: self._host_pause(u,False,src='重新新增・電腦'); unpz.append(self.streamer_names.get(u,u))
            hk={u.casefold() for u in pzl}; entries=[(u,n) for u,n in entries if u.casefold() not in hk]
            if not entries:
                self.streamers_paste_result.setText(('▶ 解封、恢復監控 '+'、'.join(unpz)) if unpz else '已取消（封存中的維持封存）'); self.streamers_paste.clear() if unpz else None; return
        added=[]; renamed=[]; same=[]; lookup=[]; new_u=[]
        for uid,name in entries:
            existing=next((str(self.stream_list.item(i).data(Qt.UserRole)) for i in range(self.stream_list.count()) if str(self.stream_list.item(i).data(Qt.UserRole) or '').casefold()==uid.casefold()),None)
            if existing:
                if name and self.streamer_names.get(existing,existing)!=name:
                    self.streamer_names[existing]=name; self._nick_pending.discard(existing); renamed.append(name)
                else: same.append(existing)
                continue
            it=QListWidgetItem(); it.setData(Qt.UserRole,uid); it.setCheckState(Qt.Checked); self.stream_list.addItem(it)
            self.streamer_names[uid]=name or uid; added.append(name or '@'+uid); new_u.append(uid)
            if not name: self._nick_pending.add(uid); lookup.append(uid)
        self._rv_default_new(new_u)                                            # TK_V0.9.35 新主播預設 E
        self.save_streamer_library(); self.update_selected_count(); self.rebuild_diag_checks(); self._pending_signature=None; self.update_pending_tiles(); self.update_stream_tab_labels(); self._write_portable_settings()
        self.rebuild_streamer_manager_page()
        parts=[]
        if added: parts.append('新增 '+'、'.join(added))
        if renamed: parts.append('更新暱稱 '+'、'.join(renamed))
        if same: parts.append('已存在（未變更）'+'、'.join('@'+u for u in same))
        if lookup: parts.append(f'{len(lookup)} 位正在自動查詢暱稱')
        if unpz: parts.append('▶ 解封、恢復監控 '+'、'.join(unpz))
        self.streamers_paste_result.setText('；'.join(parts) or '沒有變更')
        self.streamers_paste.clear()
        if lookup: self._fetch_nicknames(lookup)
        if added: QTimer.singleShot(150,self.start_monitor)

    def start_profile_reload(self, wait_between):
        if wait_between is None: wait_between=float(self.cfg('roster.lookup_interval'))
        st=getattr(self,'_prof_reload',None)
        if st and st.get('running'):
            st['stop']=True; self.streamers_reload_btn.setText('停止中…'); self.streamers_reload_btn.setEnabled(False); return
        ids=[str(self.stream_list.item(i).data(Qt.UserRole) or '') for i in range(self.stream_list.count())]
        ids=[u for u in ids if u]
        if not ids: return
        stage=avatar_dir()/'.pending'
        shutil.rmtree(stage,ignore_errors=True)
        try: stage.mkdir(parents=True,exist_ok=True)
        except Exception: pass
        names={u:self.streamer_names.get(u,u) for u in ids}
        rooms={u:self._room_profile(u) for u in ids if self.engine_status.get(u)=='LIVE'}
        state={'running':True,'stop':False,'results':[],'total':len(ids),'stage':stage}
        self._prof_reload=state
        self.streamers_reload_btn.setText('■ 停止查詢'); self.streamers_reload_status.setVisible(True)
        self.streamers_reload_status.setText(f'準備查詢 {len(ids)} 位主播…（監控照常進行）')
        def progress(i,u,n_changed,label=''):
            if hasattr(self,'streamers_reload_status'):
                self.streamers_reload_status.setText(f'{label}查詢中 {i}：{names.get(u,u)}　@{u}　· 已發現變更 {n_changed} 位' if label else f'查詢中 {i}/{len(ids)}：{names.get(u,u)}　@{u}　· 已發現變更 {n_changed} 位')
        last_rooms=self._last_room_ids()
        def lookup(u):
            prof=dict(rooms.get(u) or {}); used_web=False
            if not (prof.get('nickname') and prof.get('avatar')):
                used_web=True
                try:
                    web=lookup_streamer_profile(u,last_rooms.get(u)) or {}
                    for k in ('nickname','avatar'):
                        if not prof.get(k) and web.get(k): prof[k]=web[k]
                except Exception: pass
            return prof,used_web
        def evaluate(u,prof):
            old_name=names.get(u,u); new_name=str(prof.get('nickname') or '').strip() or None
            new_av=None; av_ok=False
            if prof.get('avatar'):
                data=_download_bytes(prof['avatar'])
                norm=_normalize_avatar(data) if data else None
                if norm:
                    av_ok=True; cur=avatar_path(u)
                    try: cur_bytes=cur.read_bytes() if cur.exists() else None
                    except Exception: cur_bytes=None
                    if not _same_image(norm,cur_bytes):
                        dest=stage/cur.name
                        try: dest.write_bytes(norm); new_av=str(dest)
                        except Exception: new_av=None
            return {'uid':u,'old_name':old_name,'new_name':new_name if (new_name and new_name!=old_name) else None,
                    'new_avatar':new_av,'old_avatar':str(avatar_path(u)) if avatar_path(u).exists() else '',
                    'failed':not new_name and not av_ok,'partial':bool(new_name) != av_ok}
        def sleep_while(sec):
            end=time.time()+sec
            while time.time()<end and not state['stop']: time.sleep(0.2)
        def worker():
            # V0.4.63: paced like the right-click lookup (TikTok throttles rapid profile requests),
            # backs off after repeated refusals, and retries the failures once more at the end.
            by_uid={}; fails_in_row=0
            def one(i,u,total,label):
                nonlocal fails_in_row
                n_changed=sum(1 for r in by_uid.values() if r['new_name'] or r['new_avatar'])
                self._ui_call.emit(lambda i=i,u=u,n=n_changed: progress(i,u,n,label))
                prof,used_web=lookup(u)
                r=evaluate(u,prof); by_uid[u]=r
                fails_in_row=fails_in_row+1 if (r['failed'] and used_web) else 0
                if used_web and not state['stop']:
                    if fails_in_row>=3:
                        self._ui_call.emit(lambda: self.streamers_reload_status.setText('TikTok 暫時拒絕查詢，等待 25 秒後繼續…'))
                        sleep_while(25 if wait_between else 0); fails_in_row=0
                    elif i<total: sleep_while(wait_between*(1.0+random.random()))
            for i,u in enumerate(ids,1):
                if state['stop']: break
                one(i,u,len(ids),'')
            retry=[u for u in ids if u in by_uid and (by_uid[u]['failed'] or by_uid[u]['partial']) and u not in rooms]
            for i,u in enumerate(retry,1):
                if state['stop']: break
                prev=by_uid[u]; one(i,u,len(retry),'重試 ')
                cur=by_uid[u]
                if (cur['failed'] and not prev['failed']) or (cur['partial'] and not prev['partial'] and not prev['failed']):
                    by_uid[u]=prev     # keep the better of the two attempts
            state['results']=[by_uid[u] for u in ids if u in by_uid]
            self._ui_call.emit(self._profile_reload_finished)
        threading.Thread(target=worker,daemon=True).start()

    def _gav_daily(self):
        """V0.6.16 once a day: senders active in the last 30 days (top 120 by diamonds) get their TikTok page checked
        again for a new nickname / picture - slowly, through the same one-at-a-time worker."""
        st = _gav_store(); day = time.strftime('%Y-%m-%d')
        if st.get('daily') == day or time.time() - getattr(self, '_t_started', time.time()) < 600: return
        st['daily'] = day
        def work():
            rows = self._web_db("SELECT username,SUM(diamonds) d FROM gifts WHERE ts>? GROUP BY username ORDER BY d DESC LIMIT 120", (time.time() - 30 * 86400,))
            chk = st.setdefault('checked', {}); now = time.time()
            users = [str(u) for u, _d in rows if u and now - chk.get(str(u), 0) > 3 * 86400]
            for u in users: chk[u] = now
            if users: _gav_refresh(users)
        threading.Thread(target=work, daemon=True).start()

    def _mq_take141(self):
        """V1.1.41 熱更新後一次：舊版排的（不動正在轉的）交給這一版，才會照「快的先轉」分組."""
        try:
            if not _mq_split_on(): return
            q = _merge_queue()
            if not any(str(f) not in _MQ_MINE for f in list(q.get('waiting') or [])): return
            r = self._mq_takeover()
            self._wd_log('V1.1.41 快的先轉：' + str(r.get('message')))
        except Exception:
            try: self._ui_error('mq take141')
            except Exception: pass

    def _mq_takeover(self):
        """V0.8.07 強制套用：排隊中、由舊版程式排的每一部（不動正在轉的）→ 資料夾改名（同一顆硬碟，瞬間完成）後用這一版重新排隊，
        之後的模式（C／I 各自顯示卡或 CPU）馬上生效，不用重開. 原本等著的舊執行緒輪到時資料夾已經不在，什麼都不做."""
        q = _merge_queue(); act = {str(x) for x in (_mq_act_t(q) + tuple((c_ or {}).get('folder') for c_ in _mq_cur_t(q))) if x}
        moved = 0; skip = 0
        for f in list(q.get('waiting') or []):
            f = str(f)
            if f in act or f in _MQ_MINE: continue
            p = Path(f)
            try:
                if not p.exists() or (p / '_merge_work').exists() or any(p.glob('*.part')) or f in self._active_rec_dirs(): skip += 1; continue
                new = p.with_name(p.name + '_n'); k = 2
                while new.exists(): new = p.with_name(f'{p.name}_n{k}'); k += 1
                _mq_take(q, f)
                try: os.rename(str(p), str(new))
                except Exception:
                    if f not in list(q.get('waiting') or []): list.append(q['waiting'], f)
                    skip += 1; continue
                try:
                    om = new / f'{p.name}.json'
                    if om.exists(): om.rename(new / f'{new.name}.json')
                except Exception: pass
                threading.Thread(target=self._video_finalize, args=(new,), daemon=True).start(); moved += 1
            except Exception: skip += 1
        msg = f'已改由這一版重新排隊 {moved} 部' + (f'（{skip} 部先不動：正在用或還在寫）' if skip else '') + '；正在轉的轉完就照新設定'
        try: self._wd_log('轉檔排隊強制套用：' + msg)
        except Exception: pass
        return {'ok': True, 'moved': moved, 'skip': skip, 'message': msg}

    def _net_path(self):
        """V0.6.43 每分鐘存一次的網路用量 → C 槽（第一次從資料硬碟那份複製過來）。"""
        old = PACKAGE_DIR/'net_usage.json'
        if (Path(PACKAGE_ROOT).drive or '').upper() == (Path(PACKAGE_DIR).drive or '').upper(): return old
        new = Path(PACKAGE_ROOT)/'_DB_SSD'/'net_usage.json'
        try:
            if not new.exists() and old.exists(): new.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(old, new)
        except Exception: return old
        return new

    def _net_load(self):
        try: self._net_days=json.loads(self._net_path().read_text(encoding='utf-8')).get('days',{})
        except Exception: self._net_days={}
        self._net_prev=None; self._net_rx_rate=0.0; self._net_tx_rate=0.0; self._net_video_rate=0.0
        self._net_last_save=time.time(); self._net_dirty=False; self._net_last_stats=0.0

    def _net_save(self):
        if not getattr(self,'_net_dirty',False): return
        try:
            p=self._net_path(); p.parent.mkdir(parents=True,exist_ok=True); tmp=p.with_name(p.name+'.tmp')
            tmp.write_text(json.dumps({'version':APP_VERSION,'note':'bytes per day: [download, upload, video recording]','days':self._net_days},ensure_ascii=False),encoding='utf-8')
            os.replace(tmp,p); self._net_dirty=False
        except Exception: pass

    def _net_tick(self):
        now=time.time()
        if not hasattr(self,'_net_days'): self._net_load()
        day=self._net_day()
        cur=net_octets(); prev=self._net_prev; self._net_prev=(now,cur) if cur else None
        if cur and prev:
            dt=now-prev[0]; drx=cur[0]-prev[1][0]; dtx=cur[1]-prev[1][1]
            if 0<dt<120 and 0<=drx<50*1024**3 and 0<=dtx<50*1024**3:      # adapter reset / sleep -> skip
                day[0]+=drx; day[1]+=dtx; self._net_dirty=True
                self._net_rx_rate=0.5*drx/dt+0.5*self._net_rx_rate; self._net_tx_rate=0.5*dtx/dt+0.5*self._net_tx_rate
        vsum=0.0
        for u,rec in list(getattr(self,'video_recorders',{}).items()):
            try:
                bs=rec.get('_bgsz')                                             # TK_V0.8.34.031 檔案大小改由背景執行緒量（硬碟很忙時查檔案大小也可能卡住畫面）
                if bs is not None:
                    last=rec.get('_sz')
                    if last is None or bs[0]>last[0]:
                        if last and bs[0]>last[0]:
                            d=bs[1]-last[1]
                            if d>=0:
                                rec['speed']=0.5*d/(bs[0]-last[0])+0.5*float(rec.get('speed',0) or 0); day[2]+=d; self._net_dirty=True
                        rec['_sz']=(bs[0],bs[1])
                    elif now-bs[0]>15: rec['speed']=0.7*float(rec.get('speed',0) or 0)   # TK_V0.8.34.032 背景量太久沒更新：速度慢慢歸零（不卡在舊數字）
                vsum+=float(rec.get('speed',0) or 0)
                self._video_watchdog(u,rec,now)
            except Exception: pass
        self._net_video_rate=vsum
        self._vscan_kick()                                                      # V0.8.08 掃錄影中 FLV（找畫面大小變化）改在背景，不在畫面執行緒讀硬碟
        self._perf_sample()                                  # V0.5.63 phone 電腦效能 history
        try: self._boost_tick()                              # V0.5.77 手機回放加速
        except Exception: pass
        self._netlog_tick()                                  # V0.5.68 download history for 開播統計
        try:                                                 # V0.5.72 watching on the PC also counts as reading
            if (getattr(self,'beta',None) or self.history_player.playbackState()==QMediaPlayer.PlaybackState.PlayingState): _IoGovernor.get().reading(); self._media_t=time.time()
        except Exception: pass
        if hasattr(self,'net_btn'):
            n=len(getattr(self,'video_recorders',{}))
            self.net_btn.setText(f'⬇ {fmt_rate(self._net_rx_rate)}　⬆ {fmt_rate(self._net_tx_rate)}\n本日 {day[0]/1024**2:,.0f} MB' + (f'　錄影 {n} 路' if n else ''))
            try:
                if hasattr(self,'q_btn'): self.q_btn.setText(self._q_text(self._q_summary()))
            except Exception: pass
        try: self._sysmon_render()
        except Exception: pass
        if now-self._net_last_save>=60:
            self._net_last_save=now; self._net_save()
            try:                                                                # TK_V0.8.34.021 列硬碟（睡著的外接硬碟要先轉起來，可能好幾秒）改在背景做
                if not self.__dict__.get('_smd_run'):
                    self._smd_run=True
                    def _smd():
                        try: self._sysmon_drives()
                        except Exception: pass
                        finally: self._smd_run=False
                    threading.Thread(target=_smd,name='TikLiveDrives',daemon=True).start()
            except Exception: pass
            try:
                if self.cfg('remote.portforward'): self._phone_update_label()       # re-checks the home IP every 30 min
            except Exception: pass
        try:
            if now-self._net_last_stats>=10 and hasattr(self,'_net_stat_cells') and self._net_stat_cells[0][0].isVisible():
                self._net_last_stats=now; self._net_refresh_stats()
        except Exception: pass

    def _net_period_totals(self):
        from datetime import date, timedelta
        t=date.today(); rows={}
        for k,v in list(getattr(self,'_net_days',{}).items()):
            try: rows[date.fromisoformat(k)]=list(v)+[0,0,0]
            except Exception: pass
        def tot(pred):
            s=[0,0,0]
            for d,v in rows.items():
                if pred(d): s=[s[i]+int(v[i] or 0) for i in range(3)]
            return s
        week=t-timedelta(days=t.weekday()); q0=date(t.year,3*((t.month-1)//3)+1,1)
        lm_end=t.replace(day=1)-timedelta(days=1); lm_start=lm_end.replace(day=1)
        return [('今日',tot(lambda d:d==t)),('昨日',tot(lambda d:d==t-timedelta(days=1))),('本週（週一起）',tot(lambda d:week<=d<=t)),
                ('本月',tot(lambda d:(d.year,d.month)==(t.year,t.month))),('上月',tot(lambda d:lm_start<=d<=lm_end)),
                (f'本季（Q{(t.month-1)//3+1}）',tot(lambda d:q0<=d<=t)),('今年',tot(lambda d:d.year==t.year)),('全部',tot(lambda d:True))]

    def _net_refresh_stats(self):
        from datetime import date, timedelta
        if not hasattr(self,'_net_stat_cells'): return
        for cells,(name,(rx,tx,vid)) in zip(self._net_stat_cells,self._net_period_totals()):
            for lab,txt in zip(cells,(name,fmt_size(rx),fmt_size(tx),fmt_size(vid))): lab.setText(txt)
        t=date.today(); wd='一二三四五六日'
        for i,cells in enumerate(self._net_day_cells):
            d=t-timedelta(days=i); v=(list(getattr(self,'_net_days',{}).get(d.isoformat(),[]))+[0,0,0])[:3]
            for lab,txt in zip(cells,(f'{d:%m-%d}（{wd[d.weekday()]}）',fmt_size(v[0]) if any(v) else '—',fmt_size(v[1]) if any(v) else '',fmt_size(v[2]) if any(v) else '')): lab.setText(txt)

    def _session_chart_load(self):
        ids=self._selected_session_ids()
        if not ids or not hasattr(self,'session_chart'): return
        sid=ids[0]; self._hc_want=sid
        row=next((r for r in self.session_model.rows if str(r[0]).strip() and int(r[0])==sid),None)
        title=f'#{sid:05d}　{row[2]}　{row[3]}　錄製區間 {row[7]}' if row else f'#{sid:05d}'
        def work():
            try: j=self._web_hchart([sid])
            except Exception: return
            def done(j=j):
                if getattr(self,'_hc_want',None)==sid: self.session_chart.set_data(j['items'].get(sid),j['cfg'],title)
            self._ui_call.emit(done)
        threading.Thread(target=work,daemon=True).start()

    def _session_context_menu(self, pos):
        idx=self.session_view.indexAt(pos)
        if not idx.isValid(): return
        if not self.session_view.selectionModel().isRowSelected(idx.row(),idx.parent()):
            self.session_view.selectRow(idx.row())
        ids=self._selected_session_ids(idx)
        if not ids: return
        menu=QMenu(self)
        a_view=menu.addAction('🔍 查看這一場') if len(ids)==1 else None
        a_ed=menu.addAction('✂ 剪輯這一場') if len(ids)==1 else None                 # V0.6.76
        try:
            r=self.session_table.proxy.mapToSource(idx).row(); su=str(self.session_model.rows[r][1]).lstrip('@').strip()
            self._cat_submenu(menu,su)
        except Exception: pass
        menu.addSeparator()
        a_del=menu.addAction(f'✖ 刪除 {len(ids)} 場' if len(ids)>1 else '✖ 刪除這一場')
        try: pu=str(self.session_model.rows[self.session_table.proxy.mapToSource(idx).row()][1]).lstrip('@').strip()
        except Exception: pu=''
        a_v1=menu.addAction('🎞 刪除這場直播的 MP4（紀錄、錄音保留）') if (pu and len(ids)==1) else None     # V0.6.22
        a_va=menu.addAction(f'🎞 刪除 @{pu} 所有 MP4（紀錄、錄音保留）') if pu else None
        a_purge=menu.addAction(f'⛔ 刪除直播間所有訊息（@{pu} 全部紀錄＋檔案，移除監控）') if pu else None      # V0.6.21
        ch=menu.exec(self.session_view.viewport().mapToGlobal(pos))
        if a_ed is not None and ch is a_ed: self.open_editor(ids[0]); return
        if a_v1 is not None and ch is a_v1: self.delete_videos_dialog(pu, ids[0]); return
        if a_va is not None and ch is a_va: self.delete_videos_dialog(pu, 0); return
        if a_purge is not None and ch is a_purge: self.delete_streamer_purge_dialog(pu); return
        if a_view is not None and ch is a_view: self.open_history_tab(ids[0])
        elif ch is a_del: self.delete_sessions(ids)

    def _session_duration_text(self, sid, live_start, ended_at):
        try:
            if live_start and ended_at: return fmt_elapsed(max(0,datetime.fromisoformat(str(ended_at)).timestamp()-float(live_start)))
        except Exception: pass
        try:
            con=sqlite3.connect(DB_PATH); r=con.execute('SELECT MAX(live_sec) FROM viewer_samples WHERE session_id=?',(int(sid),)).fetchone(); con.close(); return fmt_elapsed(r[0]) if r and r[0] is not None else '--:--:--'
        except Exception: return '--:--:--'

    def start_quick_probe(self, all_users):
        if getattr(self,'_quick_running',False): return
        users=[self.stream_list.item(i).data(Qt.UserRole) for i in range(self.stream_list.count())] if all_users else self.selected_diagnostics()
        users=[str(u) for u in users if u]
        if not users: QMessageBox.information(self,'沒有選擇','請先勾選主播，或按「檢查全部主播」。'); return
        sid=self.quick_session.text().strip()
        self._quick_running=True
        self.diag_output.clear()
        self.diag_output.appendPlainText(f'=== 快速檢查 {len(users)} 位 · {"已帶登入 Cookie" if sid else "未登入"} · 同時 8 路 ===')
        def worker():
            from concurrent.futures import ThreadPoolExecutor, as_completed
            t0=time.perf_counter(); results=[]
            with ThreadPoolExecutor(max_workers=8) as ex:
                futs={ex.submit(quick_live_probe_tl,u,sid):u for u in users}
                for f in as_completed(futs):
                    try: r=f.result()
                    except Exception as e: r={'user':futs[f],'code':'NET','reason':str(e),'ms':0,'steps':[]}
                    results.append(r)
                    line=f"{self.QUICK_LABEL.get(r['code'],r['code']):<8} @{r['user']:<24} {r['ms']:>6.0f}ms  {r['reason']}"
                    detail='      '+' | '.join(r.get('steps',[]))
                    self._ui_call.emit(lambda a=line,b=detail: (self.diag_output.appendPlainText(a), self.diag_output.appendPlainText(b)))
            total=time.perf_counter()-t0
            from collections import Counter
            cnt=Counter(r['code'] for r in results)
            summary=f"=== 完成：{len(results)} 位 · 共 {total:.1f} 秒 · " + '，'.join(f"{self.QUICK_LABEL.get(k,k)} {v}" for k,v in cnt.most_common()) + ' ==='
            def done(sm=summary):
                self.diag_output.appendPlainText(sm); self._quick_running=False
            self._ui_call.emit(done)
        threading.Thread(target=worker,daemon=True).start()

    def start_diagnostics(self):
        users=self.selected_diagnostics()
        if not users: QMessageBox.information(self,'沒有選擇','請先勾選至少一位主播。'); return
        if getattr(self,'_diagnostic_worker',None) and self._diagnostic_worker.is_alive(): return
        try:
            from core import DiagnosticWorker
            self.diag_output.clear(); self.diag_output.appendPlainText(f'=== TikLive Monitor V{APP_VERSION} DIAGNOSTIC ===')
            self._diagnostic_worker=DiagnosticWorker(users,timeout=20,attempts=3,retry_delay=5); self._diagnostic_worker.start()
            self.diag_start_btn.setEnabled(False); self._diag_timer=QTimer(self); self._diag_timer.timeout.connect(self.pump_diagnostics); self._diag_timer.start(200)
        except Exception as e:
            self.diag_output.appendPlainText(f'[D-FATAL] {type(e).__name__}: {e}')

    def _gav_sessions(self):
        """有手機特效檔的場次（新的在前）：[{sid,u,name,t,n}]."""
        M = {}
        for x in self._pfx_idx():
            if x.get('mix') or not x.get('sid'): continue
            try:
                if not Path(x['f']).is_file(): continue
            except Exception: continue
            k = int(x['sid']); m = M.setdefault(k, {'sid': k, 'u': str(x.get('u') or ''), 'name': str(x.get('name') or x.get('u') or ''), 't': float(x.get('t0') or 0), 'n': 0})
            m['n'] += 1; m['t'] = min(m['t'], float(x.get('t0') or m['t']))
        try:                                                                    # V1.1.93 只有上傳的平板／手機錄屏（沒有自動錄）的場次也能做
            for x in self._phr_db()['items'].values():
                if x.get('pfx') or x.get('psid') or x.get('st') != 'ok' or not x.get('sid'): continue
                k = int(x['sid'])
                if not Path(str(x.get('path') or '')).is_file(): continue
                m = M.get(k)
                if m is None: u = str(x.get('u') or ''); m = M[k] = {'sid': k, 'u': u, 'name': self.streamer_names.get(u, u), 't': float(x.get('e0') or 0), 'n': 0}
                m['up'] = m.get('up', 0) + 1
        except Exception: pass
        try: G = {str(k).lower(): v for k, v in (self._rv_grades() or {}).items()}
        except Exception: G = {}
        out = sorted(M.values(), key=lambda m: -m['t'])
        for m in out:
            g = G.get(m['u'].lower()); m['g'] = (g.get('g') if isinstance(g, dict) else g) or ''
        return {'ok': True, 'L': out[:300]}

    def _gav_rows(self, sid):
        """這場在手機特效裡看得到的每一個禮物：[{rid,ts,g,dia,cnt,u,nick,f,pos,al}]＋學到的每種禮物預設開始秒數＋存過的工作區."""
        sid = int(sid); out = []
        try: live = float(self._history_live_epoch(sid))
        except Exception: live = 0.0
        # V1.1.79 照「手機版合併」的結果找畫面：上傳的（平板／手機錄屏）蓋掉的時間用上傳的，其他用手機特效（壞掉被取代的那段不會出現）
        items = {x['id']: x for x in self._mix_items(sid, live)[0]}; segs = self._mix_segs(sid, live); D_ = self._phr_db()['items']
        ok_ = {i for i, x in items.items() if Path(x['path']).is_file()}; segs = [z for z in segs if z[0] in ok_]   # 檔案不在的那段不列
        for x in items.values():                                                 # 長度補量（沒量過的）
            if not x['dur']:
                try: x['dur'] = self._pfx_fdur(Path(x['path']), 0)
                except Exception: pass
        alof = lambda i: '用錄影時間' not in str((D_.get(i) or {}).get('msg') or '') or (D_.get(i) or {}).get('align') == 'man'
        rows = self._web_db('SELECT rowid, ts, gift_name, diamonds, COALESCE(count,1), username, COALESCE(NULLIF(nickname,""),username) FROM gifts WHERE session_id=? ORDER BY ts', (sid,)) or []
        for rid, ts, g, dd, cnt, u, nk in rows:
            T = float(ts) - live
            sg = next((z for z in segs if z[1] - 1 <= T < z[2] + 1), None)
            if not sg: continue
            x = items[sg[0]]; pos = T - x['s']
            out.append({'rid': int(rid), 'ts': float(ts), 'g': str(g or ''), 'dia': int(dd or 0), 'cnt': int(cnt or 1), 'u': str(u or ''), 'nick': str(nk or ''), 'f': x['id'], 'up': bool(x['up']),
                        'pos': round(pos, 2), 'fdur': round(float(x['dur'] or 0), 1), 'al': alof(x['id'])})
        dfs = dict(self._gav_defs())                                             # V1.1.94 陣列還沒調過的禮物：借禮物剪輯學到的「送禮前幾秒開始」
        for g_ in {r['g'] for r in out} - set(dfs):
            try:
                pd_ = self._pfx_gdef(g_)
                if pd_ and pd_[0] is not None and (pd_[2] if len(pd_) > 2 else 2) >= 2: dfs[g_] = [round(-float(pd_[0]), 1), int(pd_[2] if len(pd_) > 2 else 2)]
            except Exception: pass
        return {'ok': True, 'sid': sid, 'live': live, 'rows': out, 'segs': len(segs), 'nup': sum(1 for x in items.values() if x['up']), 'def': dfs, 'saved': self._gav_load(sid),
                'job': {k: v for k, v in (self._pfx_S().get('gv') or {}).items() if k != 'cells'}}

    def _gav_src(self, f):
        """f＝手機錄屏項目 id（手機特效或上傳的）；舊版存的數字＝phone_fx_index 第幾筆."""
        try:
            f = str(f)
            if re.fullmatch(r'[0-9a-f]{12}', f):
                it = self._phr_db()['items'].get(f) or {}; p = Path(str(it.get('path') or ''))
                return p if it.get('path') and p.is_file() else None
            x = self._pfx_idx()[int(f)]; p = Path(x['f'])
            return p if p.is_file() and not x.get('mix') else None
        except Exception: return None

    def _gav_sheet(self, f, t, d):
        """一個禮物 5 張預覽圖拼成一排（從 t 開始 d 秒平均取 5 張），存 SSD 快取."""
        p = self._gav_src(f)
        if p is None: return None
        t = max(0.0, round(float(t), 1)); d = max(1.0, min(30.0, round(float(d), 1)))
        import hashlib
        out = self._gav_dir('gav_th') / (hashlib.md5(f'{p}|{p.stat().st_size}|{t}|{d}'.encode()).hexdigest()[:20] + '.jpg')
        if out.is_file(): return out
        lks = self.__dict__.setdefault('_gav_thlk', {}); lk = lks.setdefault(out.name, threading.Lock())
        with lk, self._gav_sem():
            if out.is_file(): return out
            try: bz = self._busy_guard()[0]
            except Exception: bz = False
            if bz: time.sleep(1.5)
            ff = self._experiment_ffmpeg()
            if not ff: return None
            tmp = out.with_name(f'{out.stem}.{threading.get_ident()}.part.jpg')
            for hw_ in (['-hwaccel', 'auto'], []):                               # V1.1.85 先用顯示卡解碼，不行再 CPU
                try:
                    subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y'] + hw_ + ['-ss', f'{t:.2f}', '-i', str(p), '-t', f'{d:.2f}', '-an', '-sn',
                                    '-vf', f'fps={5 / d:.4f},scale=144:-2,tile=5x1', '-frames:v', '1', '-q:v', '5', str(tmp)],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60, **_no_window_kwargs(idle=True))
                except Exception: pass
                if tmp.is_file() and tmp.stat().st_size > 500: os.replace(tmp, out); return out
        return None

    def _gav_px(self, f, pos, t0, L, retry, a, b, minver):
        """每格的小預覽影片（240 寬、15 張／秒、沒聲音），顯示卡壓縮，存 SSD 快取. 回傳 {n, t0, L}；做不出來回 why（原因）.
        V1.1.80 可以指定檔內 t0 開始、L 秒（前端調前後超出時只重做那一格；10～90 秒）；舊的給 pos＝送禮前 10～後 20."""
        p = self._gav_src(f)
        if p is None:
            it = self._phr_db()['items'].get(str(f)) or {}
            return {'ok': False, 'message': '找不到影片檔', 'why': f'這格的影片檔不在了：{it.get("path") or f}（可能被搬走、刪掉，或硬碟沒接）'}
        if t0 is not None and str(t0) != '':
            t0 = max(0.0, round(float(t0), 1)); dur = max(10.0, min(90.0, round(float(L or 30), 1)))
        else: t0 = max(0.0, round(float(pos) - self.GAV_PRE, 1)); dur = self.GAV_PRE + self.GAV_POST
        fd = self._pfx_fdur(p, 0); sk = f'{p}|{p.stat().st_size}'
        try: na, nb = (float(a), float(b)) if a not in (None, '') and b not in (None, '') else (t0, t0 + dur)
        except Exception: na, nb = t0, t0 + dur
        if fd: nb = min(nb, fd)
        if not retry:                                                           # V1.1.80 以前做過、範圍蓋得住的就直接用（不重做；換排版、換天數都不用再轉）
            I = self._gav_pxidx(); dd = self._gav_dir('gav_px')
            for n_, v in list(I.items()):
                if v[0] == sk and v[1] <= max(0.0, na) + 0.05 and v[1] + v[2] >= nb - 0.05 and (v[4] if len(v) > 4 else 1) >= minver:
                    if (dd / n_).is_file(): return {'ok': True, 'n': n_, 't0': v[1], 'L': v[2]}
                    I.pop(n_, None)
        if fd and t0 >= fd - 0.5: return {'ok': False, 'message': '時間超出影片', 'why': f'要的時間（檔內 {fmt_elapsed(t0)}）已經超過這支影片的長度（{fmt_elapsed(fd)}）：送禮時影片可能已經斷了'}
        import hashlib
        n = hashlib.md5(f'{p}|{p.stat().st_size}|{t0}|{dur}|v2'.encode()).hexdigest()[:20] + '.mp4'; out = self._gav_dir('gav_px') / n
        if retry:
            try: out.unlink()
            except Exception: pass
        if out.is_file():
            I = self._gav_pxidx()
            if n not in I: I[n] = [sk, t0, dur, int(time.time()), 2]; self._gav_pxidx_save()
            return {'ok': True, 'n': n, 't0': t0, 'L': dur}
        why = ''
        lks = self.__dict__.setdefault('_gav_pxlk', {}); lk = lks.setdefault(n, threading.Lock())   # 同一支同時被要兩次：第二個等第一個做完直接拿（V1.1.77 會互相蓋掉暫存檔 →「讀不到」）
        with lk, self._gav_sem():
            if out.is_file(): return {'ok': True, 'n': n, 't0': t0, 'L': dur}
            for _w in range(20):
                try: bz = self._busy_guard()[0]
                except Exception: bz = False
                if not bz: break
                time.sleep(1.5)
            ff, enc = self._pfx_ffenc()
            if not ff: return {'ok': False, 'message': '找不到 ffmpeg', 'why': '找不到 ffmpeg'}
            tmp = out.with_name(f'{out.stem}.{threading.get_ident()}.part.mp4')
            tries = ([(enc, ['-hwaccel', 'auto']), (enc, []), ('libx264', [])] if enc != 'libx264' else [('libx264', [])])   # V1.1.85 有顯示卡：解碼也交給顯示卡（不行再用 CPU）
            for e_, hw_ in tries:
                va = self._video_encoder_args(e_) if e_ != 'libx264' else ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '28', '-pix_fmt', 'yuv420p', '-threads', '2']
                try:
                    r = subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y'] + hw_ + ['-ss', f'{t0:.2f}', '-i', str(p), '-t', f'{dur:.2f}', '-an', '-sn',
                                        '-vf', f'scale={self.GAV_PXW}:-2,fps=30'] + va + ['-g', '30', '-movflags', '+faststart', str(tmp)],
                                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=300, **_no_window_kwargs(idle=True))
                    if r.returncode == 0 and tmp.is_file() and tmp.stat().st_size > 1000: why = ''; break
                    why = f'{e_}：' + ((r.stderr or b'').decode('utf-8', 'replace').strip().splitlines() or ['FFmpeg 失敗（沒有訊息）'])[-1][:160]
                except subprocess.TimeoutExpired: why = f'{e_}：做太久（超過 5 分鐘，電腦或硬碟太忙）'
                except Exception as ex: why = f'{e_}：{ex}'
            if not (tmp.is_file() and tmp.stat().st_size > 1000):
                try: tmp.unlink()
                except Exception: pass
                try: self._pfx_log(f'🎛 禮物陣列小預覽做不出來：{p.name} 檔內 {t0:.1f} 秒：{why}')
                except Exception: pass
                return {'ok': False, 'message': '小預覽影片做不出來', 'why': f'{p.name} 檔內 {fmt_elapsed(t0)} 起 {dur:g} 秒：{why}'}
            for k_ in range(6):                                                  # V1.2.14 舊的那支正被手機播放（Windows 鎖住）→ 等一下再換；換不了就先用新檔名
                try: os.replace(tmp, out); break
                except PermissionError:
                    if k_ == 5:
                        out = out.with_name(out.stem + f'_{int(time.time())}.mp4'); os.replace(tmp, out); n = out.name
                    else: time.sleep(0.5)
            I = self._gav_pxidx(); I[n] = [sk, t0, dur, int(time.time()), 2]
            self.__dict__['_gav_pxn'] = self.__dict__.get('_gav_pxn', 0) + 1
            if self.__dict__['_gav_pxn'] % 30 == 1:                              # V1.1.90 SSD 上的小預覽影片超過 6 GB → 刪最舊的到 5 GB（不佔滿 SSD）
                try:
                    F_ = sorted(((q.stat().st_mtime, q.stat().st_size, q) for q in self._gav_dir('gav_px').glob('*.mp4')), key=lambda z: z[0]); tot = sum(z[1] for z in F_)
                    if tot > 6 * 1024 ** 3:
                        for _m, sz_, q in F_:
                            if tot <= 5 * 1024 ** 3: break
                            try: q.unlink(); tot -= sz_; I.pop(q.name, None)
                            except Exception: pass
                except Exception: pass
            if len(I) > 20000:                                                  # 快取（SSD，一個約 0.5～1 MB）超過 2 萬個才刪最舊的
                for n_ in sorted(I, key=lambda k: I[k][3])[:len(I) - 20000]:
                    try: (self._gav_dir('gav_px') / n_).unlink()
                    except Exception: pass
                    I.pop(n_, None)
            self._gav_pxidx_save()
        return {'ok': True, 'n': n, 't0': t0, 'L': dur}

    def _gav_onset(self, f, pos):
        """V1.1.87 🪄 找禮物特效出現的時間（相對送禮那一刻幾秒）：小預覽影片縮成 16×28 小圖（每秒 15 張），
        送禮前 3～1 秒的畫面當「平常的樣子」（逐點中位數），之後每張跟它差多少；送禮前 1 秒～後 8 秒第一個「差很多而且持續 0.3 秒」的點＝特效跳出來. 找不到回 None."""
        a = float(pos) - 3.0; t0, L = self._gav_win(a, float(pos) + 9.0)
        x = self._gav_px(f, t0=t0, L=L, a=max(0.0, a), b=float(pos) + 9.0, minver=2)
        if not x.get('ok'): return None
        p = self._gav_dir('gav_px') / x['n']; ss = max(0.0, a - float(x['t0'])); ff = self._experiment_ffmpeg()
        if not ff: return None
        W_, H_, FPS = 16, 28, 15
        r = subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-ss', f'{ss:.2f}', '-i', str(p), '-t', '12', '-an',
                            '-vf', f'crop=iw:ih*0.85:0:ih*0.15,fps={FPS},scale={W_}:{H_}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60, **_no_window_kwargs(idle=True))
        fs = W_ * H_ * 3; raw = r.stdout; F = [raw[k:k + fs] for k in range(0, len(raw) - fs + 1, fs)]
        g0 = float(pos) - (float(x['t0']) + ss)                                 # 送禮在這段的第幾秒（通常 3）
        nb = int(max(0.0, g0 - 0.8) * FPS)
        if nb < 8 or len(F) < nb + 10: return None
        base = bytes(sorted(fr[k] for fr in F[:nb])[nb // 2] for k in range(fs))
        D = [sum(abs(a_ - b_) for a_, b_ in zip(fr, base)) / fs for fr in F]
        bd = sorted(D[:nb]); med = bd[len(bd) // 2]; mad = sorted(abs(v - med) for v in bd)[len(bd) // 2] or 0.5
        thr = med + max(8 * mad, 6.0)
        for i_ in range(len(D)):
            tt = i_ / FPS
            if tt < g0 - 1.0 or tt > g0 + 8.0: continue
            if D[i_] > thr and all(D[k] > thr * 0.8 for k in range(i_, min(len(D), i_ + 5))): return round(tt - g0, 2)
        return None

    def _gav_save(self, d):
        """存工作區（哪些格、每格開始秒數、長度、排法）＋把這次的每一個調整記下來（之後當大數據分析／算預設）."""
        sid = int(d.get('sid') or 0)
        if not sid: return {'ok': False, 'message': '沒有場次'}
        W = {'D': float(d.get('D') or 8), 'C': int(d.get('C') or 0), 'R': int(d.get('R') or 0), 'lay': d.get('lay') if isinstance(d.get('lay'), dict) else None, 'cells': [{'rid': int(c['rid']), 'o': round(float(c['o']), 2)} for c in (d.get('cells') or [])][:400], 't': time.time()}
        try:
            p = self._gav_path(sid); p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp'); tp.write_text(json.dumps(W, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)
        except Exception as e: return {'ok': False, 'message': f'存不起來：{e}'}
        if W['cells']: self._gav_prefetch(sid)
        log = d.get('log') or []
        if log:
            try:
                es = dict(getattr(self, 'engine_status', {}) or {}); ln = sum(1 for v in es.values() if v == 'LIVE')
                hu = str((self._web_db('SELECT username FROM sessions WHERE id=?', (sid,)) or [['']])[0][0] or '')
                lp = self._gav_log_path()
                if lp.is_file() and lp.stat().st_size > 8 * 1024 * 1024:
                    os.replace(lp, lp.with_name('pfx_gav_log_old.jsonl'))
                with open(lp, 'a', encoding='utf-8') as fh:
                    for x in log[:500]:
                        fh.write(json.dumps({'t': round(time.time(), 1), 'sid': sid, 'host': hu, 'rid': int(x.get('rid') or 0), 'g': str(x.get('g') or '')[:40], 'dia': int(x.get('dia') or 0),
                                             'giver': str(x.get('u') or '')[:60], 'from': x.get('from'), 'to': x.get('to'), 'auto': bool(x.get('auto')), 'D': W['D'], 'end': round(float(x['to']) + W['D'], 2) if x.get('to') is not None else None, 'al': bool(x.get('al')), 'live_n': ln, 'n': len(W['cells'])}, ensure_ascii=False) + '\n')
                self.__dict__.pop('_gav_def_c', None)
            except Exception: pass
        return {'ok': True}

    def _gav_prefetch(self, sid):
        """V1.1.80 工作區裡每一格的小預覽影片在背景先做好（離開畫面也繼續；一次一個、電腦忙先等），下次打開直接用."""
        st = self.__dict__.setdefault('_gav_pf', {'run': False, 'want': set(), 'last': {}})
        W0 = self._gav_load(sid) or {}; sig = (tuple(sorted(int(c['rid']) for c in W0.get('cells') or [])), W0.get('D'))
        lt = st.setdefault('last', {}).get(int(sid))
        if lt and lt[1] == sig and time.time() - lt[0] < 60: return             # V1.1.82 同樣的格子 1 分鐘內不重跑（調整時前端自己會要）
        st['last'][int(sid)] = (time.time(), sig); st['want'].add(int(sid))
        if st['run']: return
        st['run'] = True
        def work():
            try:
                while st['want'] and not getattr(self, '_handoff', False):
                    s_ = st['want'].pop(); W = self._gav_load(s_) or {}
                    try: rows = {r['rid']: r for r in self._gav_rows(s_)['rows']}
                    except Exception: continue
                    D = float(W.get('D') or 8)
                    for c in W.get('cells') or []:
                        r = rows.get(int(c['rid']))
                        if not r or getattr(self, '_handoff', False): continue
                        a = r['pos'] + float(c['o']); t0, L = self._gav_win(a, a + D)
                        try: self._gav_px(r['f'], t0=t0, L=L, a=max(0.0, a), b=a + D, minver=2)
                        except Exception: pass
            finally: st['run'] = False
        threading.Thread(target=work, daemon=True, name='TikLiveGavPre').start()

    def _gav_stats(self):
        """V1.1.92 📊 調整紀錄分析（禮物陣列＋禮物剪輯的學習資料）：每種禮物、每位送禮者、同時開播人數 → 最後調到「送禮後幾秒開始」的中位數、分散程度、幾格."""
        last = {}
        try:
            lp = self._gav_log_path()
            if lp.is_file():
                with open(lp, 'rb') as fh:
                    fh.seek(max(0, lp.stat().st_size - 6 * 1024 * 1024)); raw = fh.read().decode('utf-8', 'ignore').splitlines()
                for ln in raw:
                    try: x = json.loads(ln)
                    except Exception: continue
                    if x.get('to') is not None: last[(x.get('sid'), x.get('rid'))] = x
        except Exception: pass
        def agg(key):
            G = {}
            for x in last.values(): G.setdefault(key(x), []).append(float(x['to']))
            out = []
            for k, v in G.items():
                v = sorted(v); m = v[len(v) // 2]; q1, q3 = v[len(v) // 4], v[(3 * len(v)) // 4]
                out.append({'k': k, 'n': len(v), 'med': round(m, 2), 'iqr': round(q3 - q1, 2), 'min': round(v[0], 2), 'max': round(v[-1], 2)})
            return sorted(out, key=lambda z: -z['n'])[:40]
        ln_ = lambda x: (lambda n: '0～1 位' if n <= 1 else '2～5 位' if n <= 5 else '6～15 位' if n <= 15 else '16 位以上')(int(x.get('live_n') or 0))
        return {'ok': True, 'n': len(last), 'auto': sum(1 for x in last.values() if x.get('auto')),
                'gift': agg(lambda x: str(x.get('g') or '?')), 'giver': agg(lambda x: str(x.get('giver') or '?')), 'host': agg(lambda x: str(x.get('host') or '?')),
                'live': agg(ln_), 'al': agg(lambda x: '聲音對齊' if x.get('al') else '時間推的')}

    def _gav_defs(self):
        """學到的「每種禮物從送禮後第幾秒開始」：同一種禮物每格最後調到的值，最近 20 格取中位數（≥2 格才算）；全部 ≥5 格時另給一個總預設."""
        c = self.__dict__.get('_gav_def_c')
        if c and time.time() - c[0] < 300: return c[1]
        last = {}
        try:
            lp = self._gav_log_path()
            if lp.is_file():
                with open(lp, 'rb') as fh:
                    sz = lp.stat().st_size; fh.seek(max(0, sz - 3 * 1024 * 1024)); raw = fh.read().decode('utf-8', 'ignore').splitlines()
                for ln in raw:
                    try: x = json.loads(ln)
                    except Exception: continue
                    if x.get('to') is None: continue
                    last[(x.get('sid'), x.get('rid'))] = (str(x.get('g') or ''), float(x['to']), x.get('t') or 0)
        except Exception: pass
        med = lambda v: sorted(v)[len(v) // 2] if len(v) % 2 else (sorted(v)[len(v) // 2 - 1] + sorted(v)[len(v) // 2]) / 2
        byg = {}
        for g, o, t in sorted(last.values(), key=lambda z: z[2]): byg.setdefault(g, []).append(o)
        res = {g: [round(med(v[-20:]) * 10) / 10, len(v)] for g, v in byg.items() if len(v) >= 2}
        allv = [o for v in byg.values() for o in v]
        if len(allv) >= 5: res['*'] = [round(med(allv[-40:]) * 10) / 10, len(allv)]
        self.__dict__['_gav_def_c'] = (time.time(), res); return res

    def _gav_out(self, d):
        S = self._pfx_S()
        if (S.get('gv') or {}).get('run'): return {'ok': False, 'message': '上一支陣列還在做'}
        try:
            sid = int(d.get('sid') or 0); C = max(1, min(20, int(d['C']))); R = max(1, min(40, int(d['R']))); D = max(1.0, min(30.0, float(d.get('D') or 8)))
            long_ = max(480, min(3840, int(d.get('long') or 1920))); aud = bool(d.get('aud')); gif = {'on': bool(d.get('gif')), 'cap': bool(d.get('gcap'))}
            lay = {'gap': max(-0.5, min(0.5, float(d.get('gap') or 0))), 'zh': 'l' if d.get('zh') == 'l' else 'r', 'zv': 'u' if d.get('zv') == 'u' else 'd',
                   'fy': max(-50.0, min(50.0, float(d.get('fy') or 0))), 'fe': bool(d.get('fe'))}
            cells = [{'f': str(c['f']), 'pos': float(c['pos']), 'o': float(c['o'])} for c in (d.get('cells') or [])][:C * R]
        except Exception as e: return {'ok': False, 'message': f'參數不對：{e}'}
        if not cells: return {'ok': False, 'message': '沒有格子'}
        S['gv'] = {'run': True, 'sid': sid, 'msg': f'準備 {len(cells)} 格', 'done': 0, 'total': len(cells) + 1 + (1 if gif['on'] else 0), 'cells': cells, 't0': time.time()}
        threading.Thread(target=self._gav_out_run, args=(sid, C, R, D, long_, aud, cells, lay, gif), daemon=True, name='TikLiveGav').start()
        return {'ok': True, 'message': f'🎬 開始輸出 {C}×{R}、每格 {D:g} 秒（背景一次一件，電腦忙會先等）'}

    def _gav_gif(self, ff, src, W, H, cap, J):
        """V1.1.89 陣列 MP4 → GIF（長邊最多 1080；保住紅色的 256 色；勾 LINE 就自動降到 19.9 MB 內）."""
        dst = src.with_suffix('.gif'); part = src.with_name(src.stem + '.part.gif'); k = min(1.0, 1080.0 / max(W, H)); W, H = int(W * k) // 2 * 2, int(H * k) // 2 * 2
        lim = int(19.9 * 1024 * 1024) if cap else 0
        steps = [(12, 1.0), (10, 1.0), (10, 0.85), (8, 0.75), (8, 0.62), (6, 0.52), (5, 0.42), (4, 0.34)] if lim else [(12, 1.0)]
        for i, (fps_, sc_) in enumerate(steps):
            W2 = max(64, int(W * sc_) // 2 * 2); H2 = max(64, int(H * sc_) // 2 * 2)
            J['msg'] = f'轉成 GIF{"（LINE 19.9 MB 內）" if lim else ""}：{W2}×{H2}、每秒 {fps_} 張…'
            vf = f'fps={fps_},scale={W2}:{H2}:flags=lanczos,split[g1][g2];[g1]' + self._gif_red_pal(W2, fps_, 256) + '[pl];[g2][pl]paletteuse=dither=sierra2_4a:diff_mode=rectangle'
            r = subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-i', str(src), '-filter_complex', vf, '-an', '-loop', '0', '-f', 'gif', str(part)],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=3600, **_no_window_kwargs(idle=True))
            if r.returncode != 0 or not part.is_file(): raise RuntimeError('GIF 轉不出來：' + (r.stderr or b'').decode('utf-8', 'replace')[-150:])
            if not lim or part.stat().st_size <= lim: os.replace(part, dst); return dst, W2, H2
        try: part.unlink()
        except Exception: pass
        raise RuntimeError('GIF 怎麼縮都超過 19.9 MB：少一點格子或每格短一點')

    def _gav_out_run(self, sid, C, R, D, long_, aud, cells, lay, gif):
        S = self._pfx_S(); J = S['gv']; tmpd = self._gav_dir('gav_out') / f'{sid}_{int(time.time())}'; fps = 30
        def wait_idle():
            for _w in range(240):
                try: bz = self._busy_guard()[0]
                except Exception: bz = False
                if not bz or getattr(self, '_handoff', False): return
                J['msg'] = '電腦忙，先等'; time.sleep(5)
        try:
            tmpd.mkdir(parents=True, exist_ok=True); ff, enc = self._pfx_ffenc()
            if not ff: raise RuntimeError('找不到 ffmpeg')
            lay = lay or {'gap': 0, 'zh': 'r', 'zv': 'd', 'fy': 0, 'fe': False}
            W, H, cw, ch, gp = self._mos_geom(C, R, 16 / 9, lay['gap'], long_); fyf = (50.0 - lay['fy']) / 100.0     # V1.1.80 疊法：間距（負＝疊）、誰疊誰、臉位置、柔化
            va = lambda e_: self._video_encoder_args(e_) if e_ != 'libx264' else ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-threads', '2']
            n = len(cells)
            fast = not aud and cw <= self.GAV_PXW * 1.1                         # V1.1.81 格子不大於小預覽影片（360 寬）：直接從小預覽影片剪（快很多，畫質一樣），不回原檔
            J['fast'] = fast; pre = {}                                       # V1.1.82 快速：小預覽影片直接當輸入，在同一個 FFmpeg 裡裁切＋疊（不再每格壓縮一次）
            for i, c in enumerate(cells):
                if getattr(self, '_handoff', False): raise RuntimeError('程式要關了')
                wait_idle(); J.update(msg=f'取第 {i + 1}/{n} 格' + ('（從小預覽影片，快）' if fast else '（從原檔）'), done=i)
                p = self._gav_src(c['f']); o = tmpd / f'c{i:03d}.mp4'; ok = False; st = c['pos'] + c['o']; px_off = 0.0
                if p is not None and fast:
                    try:
                        t0_, L_ = self._gav_win(st, st + D); x_ = self._gav_px(c['f'], t0=t0_, L=L_, a=max(0.0, st), b=st + D, minver=2)
                        if x_.get('ok'): p = self._gav_dir('gav_px') / x_['n']; px_off = float(x_['t0'])
                    except Exception: pass
                if p is not None:
                    pad = max(0.0, -st); st = st - px_off
                    vf = f"fps={fps},scale={cw}:{ch}:force_original_aspect_ratio=increase,crop={cw}:{ch}:(iw-{cw})/2:(ih-{ch})*{fyf:.4f},setsar=1" + (f",tpad=start_mode=clone:start_duration={pad:.2f}" if pad > 0 else '') + f",tpad=stop_mode=clone:stop_duration={D:.2f}"
                    if fast and px_off is not None and str(p).startswith(str(self._gav_dir('gav_px'))):
                        pre[i] = (p, max(0.0, st), max(0.1, D - pad), vf); continue
                    for e_, hw_ in ([(enc, ['-hwaccel', 'auto']), (enc, []), ('libx264', [])] if enc != 'libx264' else [('libx264', [])]):
                        cmd = [ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y'] + hw_ + ['-ss', f'{max(0.0, st):.3f}', '-i', str(p), '-t', f'{max(0.1, D - pad):.3f}', '-vf', vf, '-t', f'{D:.3f}'] + va(e_)
                        cmd += (['-af', f'aresample=48000,apad=whole_dur={D:.3f}', '-c:a', 'aac', '-b:a', '128k', '-ac', '2'] if aud else ['-an']) + [str(o)]
                        r = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=600, **_no_window_kwargs(idle=True))
                        if r.returncode == 0 and o.is_file() and o.stat().st_size > 1000: ok = True; break
                if not ok:                                                      # 這格做不出來：黑畫面（＋靜音）補上
                    subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-f', 'lavfi', '-i', f'color=c=black:s={cw}x{ch}:r={fps}:d={D:.3f}', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-t', f'{D:.3f}', '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p'] + (['-c:a', 'aac'] if aud else ['-an']) + [str(o)],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60, **_no_window_kwargs(idle=True))
            wait_idle(); J.update(msg=f'拼成 {W}×{H}…', done=n)
            ins = ['-f', 'lavfi', '-i', f'color=c=black:s={W}x{H}:r={fps}:d={D:.3f}']
            for i in range(n):
                if i in pre: p_, ss_, du_, _vf = pre[i]; ins += ['-ss', f'{ss_:.3f}', '-t', f'{du_:.3f}', '-i', str(p_)]
                else: ins += ['-i', str(tmpd / f'c{i:03d}.mp4')]
            zof = lambda c_, r_: 1 + ((r_ if lay['zv'] == 'd' else 500 - r_) * 200) + (c_ if lay['zh'] == 'r' else 199 - c_)   # 跟畫面上一樣誰疊誰
            g_ = max(0, -gp) if (lay['fe'] and gp < 0) else 0; masks = {}; mk_in = {}
            def fea(c_, r_): return (g_ if lay['zh'] == 'r' and c_ > 0 else 0, g_ if lay['zh'] == 'l' and c_ < C - 1 else 0, g_ if lay['zv'] == 'd' and r_ > 0 else 0, g_ if lay['zv'] == 'u' and r_ < R - 1 else 0)
            if g_:                                                              # 柔化：疊在別格上面的那一邊，在重疊寬度內慢慢變透明（每種邊做一張灰階遮罩）
                for i in range(n):
                    v_ = fea(i % C, i // C)
                    if any(v_) and v_ not in masks:
                        L_, R_, T_, B_ = v_; ex = ['255'] + ([f'min(1,X/{L_})'] if L_ else []) + ([f'min(1,(W-1-X)/{R_})'] if R_ else []) + ([f'min(1,Y/{T_})'] if T_ else []) + ([f'min(1,(H-1-Y)/{B_})'] if B_ else [])
                        mp = tmpd / f'm{len(masks)}.png'
                        subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-f', 'lavfi', '-i', f'color=c=white:s={cw}x{ch}', '-frames:v', '1', '-vf', "format=gray,geq=lum='" + '*'.join(ex) + "'", str(mp)],
                                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60, **_no_window_kwargs(idle=True))
                        if mp.is_file(): masks[v_] = mp
                use = {}
                for i in range(n):
                    v_ = fea(i % C, i // C)
                    if v_ in masks: use.setdefault(v_, []).append(i)
                for v_, L_ in use.items():
                    ins += ['-loop', '1', '-i', str(masks[v_])]; mk_in[v_] = (0, L_)
            fl = [f'[{i + 1}:v]{pre[i][3]}[pv{i}]' for i in sorted(pre)]; last = '0:v'
            pos_ = 1 + n; mk_pos = {}                                           # 輸入順序：0＝底、1..n＝格子、之後是遮罩
            for v_ in mk_in: mk_pos[v_] = pos_; pos_ += 1
            for v_, (k_, L_) in mk_in.items():
                fl.append(f'[{mk_pos[v_]}:v]format=gray,split={len(L_)}' + ''.join(f'[mk{i}]' for i in L_))
            order = sorted(range(n), key=lambda i: zof(i % C, i // C))
            for i in order:
                x = (i % C) * (cw + gp); y = (i // C) * (ch + gp); tag = f'o{i}'; src_ = f'pv{i}' if i in pre else f'{i + 1}:v'
                if any(i in L_ for _k, L_ in mk_in.values()):
                    fl.append(f'[{src_}]format=yuva420p[cv{i}];[cv{i}][mk{i}]alphamerge[ca{i}]'); src_ = f'ca{i}'
                fl.append(f'[{last}][{src_}]overlay={x}:{y}:eof_action=repeat:format=auto[{tag}]'); last = tag
            fl.append(f'[{last}]format=yuv420p[vo]'); amap = []
            if aud:
                fl.append(''.join(f'[{i + 1}:a]' for i in range(n)) + f'amix=inputs={n}:duration=longest:dropout_transition=0,volume={min(n, 8)},alimiter=limit=0.89[ao]'); amap = ['-map', '[ao]', '-c:a', 'aac', '-b:a', '192k']
            r_ = self._web_db('SELECT username, started_at FROM sessions WHERE id=?', (sid,)) or [['', '']]
            u = str(r_[0][0] or ''); nick = self.streamer_names.get(u, u)
            od = Path(self.video_root()) / 'TikLive_手機特效' / '_禮物陣列'; od.mkdir(parents=True, exist_ok=True)
            out = od / re.sub(r'[\\/:*?"<>|\s]+', '_', f'{nick}_#{sid}_陣列{C}x{R}_{D:g}秒_{time.strftime("%Y%m%d_%H%M%S")}.mp4'); part = out.with_suffix('.part.mp4'); r = None
            for e_ in ([enc, 'libx264'] if enc != 'libx264' else ['libx264']):
                ex_ = va(e_) if e_ == 'libx264' else ['-c:v', e_, '-b:v', '16M', '-pix_fmt', 'yuv420p']
                r = subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y'] + ins + ['-filter_complex', ';'.join(fl), '-map', '[vo]'] + amap + ['-t', f'{D:.3f}'] + ex_ + ['-movflags', '+faststart', str(part)],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=3600, **_no_window_kwargs(idle=True))
                if r.returncode == 0 and part.is_file() and part.stat().st_size > 1000: break
            if not (part.is_file() and part.stat().st_size > 1000): raise RuntimeError('拼不起來：' + ((r.stderr if r else b'') or b'').decode('utf-8', 'replace')[-200:])
            os.replace(part, out); J.update(msg=f'✔ 好了：{out.name}（{W}×{H}）', out=out.name, done=J['total'] - (1 if (gif or {}).get('on') else 0))
            if (gif or {}).get('on'):
                try:
                    g_, gw, gh = self._gav_gif(ff, out, W, H, gif.get('cap'), J)
                    J.update(msg=f'✔ 好了：{out.name}（{W}×{H}）＋ GIF {gw}×{gh} {g_.stat().st_size / 1048576:.1f} MB', done=J['total'])
                except Exception as e: J.update(msg=f'✔ MP4 好了：{out.name}；✖ GIF：{e}', done=J['total'])
            self._pfx_log(f'🎛 禮物陣列：{out.name}')
        except Exception as e: J['msg'] = f'✖ {e}'; self._pfx_log(f'禮物陣列失敗：{e}')
        finally: J['run'] = False; shutil.rmtree(tmpd, ignore_errors=True)

    def _gav_outs(self, sid):
        od = Path(self.video_root()) / 'TikLive_手機特效' / '_禮物陣列'
        try: L = sorted((p for p in list(od.glob('*.mp4')) + list(od.glob('*.gif')) if '.part.' not in p.name and (not sid or f'_#{int(sid)}_' in p.name)), key=lambda p: -p.stat().st_mtime)[:40]
        except Exception: L = []
        return [{'f': p.name, 'sz': p.stat().st_size, 't': p.stat().st_mtime} for p in L]

    def _g20_state(self):
        app = QApplication.instance(); st = getattr(app, '_tlm_g20', None) if app is not None else self.__dict__.get('_g20')
        if st is None:
            st = {'q': [], 'cur': None, 'done': [], 'run': False}
            try: app._tlm_g20 = st
            except Exception: self._g20 = st
        return st

    def _g20_dur(self, ff, path):
        try:
            pr = subprocess.run([ff, '-hide_banner', '-nostdin', '-i', str(path)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=30, **_no_window_kwargs(idle=True))
            m_ = re.search(rb'Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)', pr.stderr or b'')
            if m_: return int(m_.group(1)) * 3600 + int(m_.group(2)) * 60 + float(m_.group(3))
        except Exception: pass
        return 0.0

    def _g20_start(self, d):
        d = d or {}; src = []; label = ''
        try: n = max(6, min(60, int(d.get('n') or 20)))
        except Exception: n = 20
        try: dl = max(0.08, min(2.0, float(d.get('delay') or 0.3)))
        except Exception: dl = 0.3
        try: W = max(160, min(1080, int(d.get('w') or 360)))
        except Exception: W = 360
        sid = int(d.get('sid') or 0)
        if d.get('eid'):                                                        # 剪好的那一支
            pth = self._edit_file(str(d.get('eid')), str(d.get('f') or ''))
            if pth is None or not Path(pth).is_file(): return {'ok': False, 'message': '找不到這支剪好的影片'}
            src = [{'p': str(pth), 'a': 0.0, 'b': float(d.get('dur') or 0)}]; label = Path(pth).stem
        else:                                                                   # 檔案總管選的片段
            if not sid: return {'ok': False, 'message': '沒有指定場次'}
            files = self._edit_src_files(sid); byname = {f.name: f for f in files}
            for s_ in (d.get('segs') or [])[:200]:
                try:
                    k = int(s_.get('k') or 0); nm = str(s_.get('n') or ''); f = byname.get(nm) or (files[k] if 0 <= k < len(files) else None)
                    a_, b_ = max(0.0, float(s_['a'])), float(s_['b'])
                    if f is not None and b_ - a_ >= 0.3: src.append({'p': str(f), 'a': a_, 'b': b_})
                except Exception: pass
            if not src: return {'ok': False, 'message': '選的片段找不到影片（MP4 可能刪了或搬走了）'}
        if not label:
            try:
                r_ = self._web_db('SELECT username FROM sessions WHERE id=?', (sid,)); u_ = str(r_[0][0]) if r_ else ''
                label = f'{self.streamer_names.get(u_, u_)}_#{sid:05d}'
            except Exception: label = f'#{sid:05d}'
        nm_ = re.sub(r'[\\/:*?"<>|\r\n]+', '_', str(d.get('name') or '').strip())[:40]
        st = self._g20_state()
        sig = json.dumps([src, n, dl, W, bool(d.get('cap'))], sort_keys=True)
        if any(j.get('sig') == sig for j in st['q']) or (st.get('cur') or {}).get('sig') == sig: return {'ok': False, 'dup': True, 'message': '一樣的 GIF 已經在做了'}
        if len(st['q']) >= 30: return {'ok': False, 'message': '排隊的 GIF 太多了（30 個），等一下再加'}
        job = {'id': 'g' + time.strftime('%Y%m%d_%H%M%S') + f'_{len(st["q"])}', 'src': src, 'n': n, 'delay': dl, 'w': W, 'cap': bool(d.get('cap')), 'sid': sid, 'label': label, 'name': nm_, 'sig': sig, 't': time.time(), 'msg': '排隊中'}
        st['q'].append(job); ahead = len(st['q']) - 1 + (1 if st.get('cur') else 0)
        if not st.get('run'):
            st['run'] = True; threading.Thread(target=self._g20_worker, daemon=True, name='TikLiveGif20').start()
        return {'ok': True, 'id': job['id'], 'ahead': ahead, 'message': f'開始做 GIF：平均截 {n} 張、每張 {dl:g} 秒' + (f'（前面還有 {ahead} 個）' if ahead else '')}

    def _g20_worker(self):
        st = self._g20_state()
        try:
            while st['q']:
                J_ = st['q'].pop(0); st['cur'] = J_
                try: self._g20_run(J_)
                except Exception as ex: J_['err'] = str(ex)[:300]
                st['done'].insert(0, {k: J_.get(k) for k in ('id', 'label', 'name', 'n', 'delay', 'w', 'file', 'size', 'err', 't', 'sid')}); del st['done'][30:]
                st['cur'] = None
        finally:
            st['run'] = False; st['cur'] = None

    def _g20_run(self, J_):
        ff = self._experiment_ffmpeg()
        if not ff: raise RuntimeError('找不到 ffmpeg')
        for _w in range(240):                                                   # 電腦忙（錄影很多、CPU 高）先等
            try: bz, why = self._busy_guard()
            except Exception: bz, why = False, ''
            if not bz: break
            J_['msg'] = '電腦忙，先等：' + str(why); time.sleep(5)
        DU = {}
        for s_ in J_['src']:                                                    # 片段不能超過影片真正的長度（不然後面幾張會截到同一格／截不到）
            if s_['p'] not in DU: DU[s_['p']] = self._g20_dur(ff, s_['p'])
            d_ = DU[s_['p']]
            if d_ > 0: s_['b'] = min(s_['b'], d_ - 0.05) if s_['b'] > s_['a'] else d_ - 0.05
        J_['src'] = [s_ for s_ in J_['src'] if s_['b'] - s_['a'] > 0.05]
        if not J_['src']: raise RuntimeError('選的片段超出影片長度（影片可能比較短或被剪掉了）')
        tot = sum(max(0.0, s_['b'] - s_['a']) for s_ in J_['src'])
        if tot < 0.5: raise RuntimeError('片段太短（不到 0.5 秒）')
        n = J_['n']; tmp = Path(tempfile.mkdtemp(prefix='tlm_g20_')); got = 0
        try:
            for i in range(n):
                t = (i + 0.5) * tot / n; acc = 0.0
                for s_ in J_['src']:
                    L = s_['b'] - s_['a']
                    if t <= acc + L: pos = s_['a'] + (t - acc); P = s_['p']; break
                    acc += L
                else: pos = J_['src'][-1]['b'] - 0.1; P = J_['src'][-1]['p']
                J_['msg'] = f'截圖 {i + 1}/{n}'
                out = tmp / f'f{got:03d}.jpg'
                rc, _er = self._mos_proc([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-ss', f'{max(0.0, pos):.3f}', '-i', P, '-frames:v', '1', '-vf', f'scale={J_["w"]}:-2:flags=lanczos', '-q:v', '3', str(out)], 60)
                if rc == 0 and out.is_file() and out.stat().st_size > 500: got += 1
            if got < 2: raise RuntimeError('截不到圖（影片可能壞了或被移走）')
            J_['msg'] = f'合成 GIF（{got} 張）'
            base = (J_['name'] or J_['label']) + '_' + time.strftime('%m%d_%H%M%S') + f'_{got}張'
            base = re.sub(r'[\\/:*?"<>|\r\n]+', '_', base)[:90]
            dst = self._g20_dir() / (base + '.gif'); part = Path(str(dst) + '.part.gif')
            cap = int(19.9 * 1024 * 1024) if J_.get('cap') else 0                 # TK_V1.0.75 LINE 上限：超過就降顏色、再縮小
            for i_, (nc_, sc_) in enumerate([(256, 1.0), (256, 0.9), (256, 0.8), (256, 0.7), (256, 0.6), (256, 0.5), (256, 0.42), (256, 0.35)] if cap else [(256, 1.0)]):   # TK_V1.0.76 顏色不減，只縮小
                Wg = int(J_['w'] * sc_) // 2 * 2
                sz_ = '' if sc_ >= 1 else f'scale={Wg}:-2:flags=lanczos,'
                vf = sz_ + 'split[a][b];[a]' + self._gif_red_pal(Wg, f'{1.0 / J_["delay"]:.4f}', nc_) + '[pl];[b][pl]paletteuse=dither=sierra2_4a:diff_mode=rectangle'
                if cap: J_['msg'] = f'合成 GIF（LINE 上限 19.9 MB，第 {i_ + 1} 次）'
                rc, er = self._mos_proc([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-framerate', f'{1.0 / J_["delay"]:.4f}', '-i', str(tmp / 'f%03d.jpg'), '-filter_complex', vf, '-r', f'{1.0 / J_["delay"]:.4f}', '-loop', '0', str(part)], 600)
                if rc != 0 or not part.is_file() or part.stat().st_size < 1000: raise RuntimeError('GIF 合成失敗：' + (er or b'').decode('utf-8', 'ignore')[-200:])
                if not cap or part.stat().st_size <= cap: break
            if cap and part.stat().st_size > cap:
                try: part.unlink()
                except Exception: pass
                raise RuntimeError('怎麼縮都超過 19.9 MB：請少一點張數或寬度選小一點')
            os.replace(str(part), str(dst)); J_['file'] = dst.name; J_['size'] = dst.stat().st_size; J_['msg'] = '完成'
        finally:
            try: shutil.rmtree(str(tmp), ignore_errors=True)
            except Exception: pass

    def _g20_info(self):
        st = self._g20_state(); c = st.get('cur')
        files = []
        try:
            for f in sorted(self._g20_dir().glob('*.gif'), key=lambda x: -x.stat().st_mtime)[:40]:
                if '.part.' in f.name: continue
                files.append({'file': f.name, 'size': f.stat().st_size, 't': f.stat().st_mtime})
        except Exception: pass
        return {'ok': True, 'cur': ({'id': c['id'], 'label': c['label'], 'msg': c.get('msg', '')} if c else None), 'q': [{'id': j['id'], 'label': j['label']} for j in st['q']],
                'done': st['done'][:10], 'files': files}

    def _mq_kick(self):
        """V0.8.03 轉檔排隊卡住保護（每 3 秒，很輕）：有排隊、這條卻 6 秒以上沒有一部在轉（熱更新前後新舊版本的排隊順序算法不一樣，可能大家互等）
        → 把「現在這版認為的下一部」放到插隊第一位：每一版的排隊都先看插隊清單，大家就會同意輪到它."""
        q = _merge_queue(); now = time.time()
        w = list(q.get('waiting') or [])
        if not w: return
        for lane in (('F', 'X', 'I') if _mq_split_on() else ('main', 'I')):     # V1.1.41 照分組看
            if any(q.get(_MQ_KEYS[sl][0]) for sl in _mq_class_slots(lane)): q.pop('kick_' + lane, None); continue
            t0 = q.setdefault('kick_' + lane, now)
            if now - t0 < 6: continue
            nxt = next((x for x in _merge_order(q) if _merge_alive(q, x) and _merge_class(x) == lane), None)
            if not nxt: continue
            nm = Path(nxt).name; p2 = list(q.get('prio2') if 'prio2' in q else [Path(x).name for x in list(q.get('prio') or [])])
            if p2[:1] != [nm]:
                q['prio2'] = [nm] + [x for x in p2 if x != nm]
                q['prio'] = [nxt] + [x for x in list(q.get('prio') or []) if x != nxt]   # 更舊版本（看路徑清單）也同意
                try: self._wd_log(f'轉檔排隊：{lane} 那條 {now - t0:.0f} 秒沒在轉 → 讓 {nm} 先轉（避免新舊版本互等）')
                except Exception: pass
            q['kick_' + lane] = now                                             # 下一次再看是 6 秒後

    def start_monitor(self, auto):
        if self._hlp_role():                                                    # V1.3.96 幫手版不監控
            try: self.statusBar().showMessage('🤝 這台是幫手版：不監控主播（要監控先在幫手設定改回一般版）', 8000)
            except Exception: pass
            return
        users=[self.stream_list.item(i).data(Qt.UserRole) for i in range(self.stream_list.count())]
        if not users:
            QMessageBox.information(self,'沒有主播','請先新增至少一位主播。'); return
        # V0.4.46: preserve the proven V0.4.21 connection bootstrap. All rooms are
        # created immediately with a small 0.20s stagger instead of a 2.2s
        # coordinator. This keeps the old discovery logic while slightly
        # reducing the initial request density.
        original_order=list(users)
        priority=[u for u in original_order if u in self.priority_streamers]
        normal=[u for u in original_order if u not in self.priority_streamers]
        ordered=[]; pi=ni=0
        while pi < len(priority) or ni < len(normal):
            if pi < len(priority): ordered.append(priority[pi]); pi += 1
            if ni < len(normal): ordered.append(normal[ni]); ni += 1
        try:                                                   # V0.6.42 重新啟動前還在直播的先連（才能在 10 分鐘內續寫同一場）
            hand=set((getattr(_core_module(),'RESUME_HANDOFF',None) or {}).keys())
            if hand: ordered=[u for u in ordered if u in hand]+[u for u in ordered if u not in hand]
        except Exception: pass
        PZ=self._paused()                                       # V1.1.45 暫停監控的主播不連線
        users=[u for u in ordered if u not in self.engines and u not in PZ]
        if not users:
            self.statusBar().showMessage('背景監控已在執行中'); return
        for idx,u in enumerate(users):
            retry=self.priority_retry_seconds if u in self.priority_streamers else self.normal_retry_seconds
            e=LiveEngine(u,retry_seconds=retry,initial_delay=min(8.0,idx*float(self.cfg('monitor.stagger'))),display_name=self.streamer_names.get(u,u))
            e.set_priority_mode(u in self.priority_streamers)
            self.engines[u]=e; self.engine_status[u]='WAITING'; e.start()
        self.engine=self.engines.get(self.current_username) if self.current_username else None
        self._set_hero_identity(self.current_username)
        self.update_stream_tabs(); self.save_streamer_library()
        self.statusBar().showMessage(f'已啟動 {len(users)} 位主播背景監控')

    def _gifters_page(self, off, n, sort, desc, q, scope, mind):
        """V0.6.17 送禮者分頁：只讀需要的 n 位（預設 500），排序在資料庫做；搜尋會找全部送禮者（帳號、暱稱、送過禮的主播）。
        Returns {'rows': [('', user, nick, sessions, gifts, diamonds, top gifts, streamers)], 'total', 'sum', 'off'}."""
        GF_SORT = {'dia': 'p.diamonds {d}, p.gifts {d}', 'gifts': 'p.gifts {d}, p.diamonds {d}', 'sess': 'p.sessions {d}, p.diamonds {d}',
                   'name': "COALESCE(NULLIF(p.nickname,''),p.username) COLLATE NOCASE {d}", 'user': 'p.username COLLATE NOCASE {d}'}
        off = max(0, int(off or 0)); n = max(1, min(2000, int(n or 500))); d = 'DESC' if desc else 'ASC'
        order = GF_SORT.get(sort, GF_SORT['dia']).format(d=d)
        where = 'p.gifts>0'; args = []
        try: mind = max(0, int(mind or 0))
        except Exception: mind = 0
        if mind: where += ' AND p.diamonds >= ?'; args.append(mind)                # TK_V0.9.56 鑽石不到 N 的送禮者不列入
        q = str(q or '').strip()
        con = sqlite3.connect(DB_PATH)
        try:
            con.execute('PRAGMA busy_timeout=5000')
            if q:
                esc = lambda t: '%' + t.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_') + '%'
                ql = q.lower().lstrip('@')
                hosts = [str(u) for u, nm in list((getattr(self, 'streamer_names', {}) or {}).items()) if ql and (ql in str(u).lower() or ql in str(nm or '').lower())][:200]
                parts_ = []; a2 = []
                if scope != 'h': parts_.append("p.username LIKE ? ESCAPE '\\' OR p.nickname LIKE ? ESCAPE '\\'"); a2 += [esc(q.lstrip('@') or q), esc(q)]   # TK_V0.9.56 搜尋範圍：all／g 只送禮者／h 只主播
                if hosts and scope != 'g':
                    parts_.append(f"p.username IN (SELECT DISTINCT g.username FROM gifts g WHERE g.session_id IN (SELECT id FROM sessions WHERE username IN ({','.join('?' * len(hosts))})))"); a2 += hosts
                cond = ' OR '.join(parts_) or '0'; args += a2
                where += f' AND ({cond})'
                if scope == 'h':                                                # TK_V0.9.57 只搜主播：每位送禮者只算送給這（幾）位主播的（場次、件數、鑽石、格子都只有這些主播）
                    if not hosts: return {'rows': [], 'total': 0, 'sum': 0, 'off': off, 'n': n, 'sort': sort, 'desc': bool(desc), 'q': q, 'hosts': []}
                    hp = ','.join('?' * len(hosts)); hv = 'HAVING SUM(g.diamonds) >= ?' if mind else ''
                    HO = {'dia': 'd {d}, c {d}', 'gifts': 'c {d}, d {d}', 'sess': 'ns {d}, d {d}', 'name': "COALESCE(NULLIF(p.nickname,''),x.u) COLLATE NOCASE {d}", 'user': 'x.u COLLATE NOCASE {d}'}.get(sort, 'd {d}, c {d}').format(d=d)
                    sub = f'SELECT g.username u, COUNT(DISTINCT g.session_id) ns, COALESCE(SUM(g.count),0) c, COALESCE(SUM(g.diamonds),0) d FROM gifts g JOIN sessions s ON s.id=g.session_id WHERE s.username IN ({hp}) GROUP BY g.username {hv}'
                    sa = hosts + ([mind] if mind else [])
                    tot = con.execute(f'SELECT COUNT(*), COALESCE(SUM(d),0) FROM ({sub})', sa).fetchone()
                    base = con.execute(f'SELECT x.u, p.nickname, x.ns, x.c, x.d FROM ({sub}) x LEFT JOIN user_profiles p ON p.username=x.u ORDER BY {HO} LIMIT ? OFFSET ?', sa + [n, off]).fetchall()
                    users = [str(r[0]) for r in base]; bh = defaultdict(list)
                    for i in range(0, len(users), 400):
                        part = users[i:i + 400]; ph = ','.join('?' * len(part))
                        for gu, su, k, dd in con.execute(f'SELECT g.username,s.username,COUNT(DISTINCT g.session_id),COALESCE(SUM(g.diamonds),0) FROM gifts g JOIN sessions s ON s.id=g.session_id WHERE g.username IN ({ph}) AND s.username IN ({hp}) GROUP BY g.username,s.username', part + hosts).fetchall():
                            bh[str(gu)].append([str(self.streamer_names.get(str(su), str(su)) or su), int(k or 0), int(dd or 0), str(su)])
                    rows = [('', r[0], r[1] or '', int(r[2] or 0), int(r[3] or 0), int(r[4] or 0), '', '、'.join(f'{x[0]} ×{x[1]}場' for x in bh.get(str(r[0]), [])), sorted(bh.get(str(r[0]), []), key=lambda x: -x[2])) for r in base]
                    return {'rows': rows, 'total': int(tot[0] or 0), 'sum': int(tot[1] or 0), 'off': off, 'n': n, 'sort': sort, 'desc': bool(desc), 'q': q, 'hosts': [str(self.streamer_names.get(h, h) or h) for h in hosts[:10]]}
            tot = con.execute(f'SELECT COUNT(*), COALESCE(SUM(p.diamonds),0) FROM user_profiles p WHERE {where}', args).fetchone()
            base = con.execute(f'SELECT p.username,p.nickname,p.sessions,p.gifts,p.diamonds FROM user_profiles p WHERE {where} ORDER BY {order} LIMIT ? OFFSET ?', args + [n, off]).fetchall()
            users = [str(r[0]) for r in base]; tops = defaultdict(list); by_user = defaultdict(list); by_host = defaultdict(list)
            for i in range(0, len(users), 400):                       # SQLite: keep the IN (...) list under 999
                part = users[i:i + 400]; ph = ','.join('?' * len(part))
                for gu, gn, c in con.execute(f'SELECT username,gift_name,count FROM gifter_gifts WHERE username IN ({ph}) ORDER BY username,diamonds DESC,count DESC', part).fetchall():
                    tops[str(gu)].append(f'{gn} × {c}')
                for gu, su, k, dd in con.execute(f'SELECT g.username,s.username,COUNT(DISTINCT g.session_id),COALESCE(SUM(g.diamonds),0) FROM gifts g JOIN sessions s ON s.id=g.session_id WHERE g.username IN ({ph}) GROUP BY g.username,s.username ORDER BY g.username,COUNT(DISTINCT g.session_id) DESC', part).fetchall():
                    sn = str(self.streamer_names.get(str(su), str(su)) or su); by_user[str(gu)].append(f'{sn} ×{int(k or 0)}場')
                    by_host[str(gu)].append([sn, int(k or 0), int(dd or 0), str(su)])   # TK_V0.9.51 每位主播：名字、幾場、幾鑽（手機畫成一格一格）
            rows = [('', r[0], r[1] or '', int(r[2] or 0), int(r[3] or 0), int(r[4] or 0), ' | '.join(tops.get(str(r[0]), [])), '、'.join(by_user.get(str(r[0]), [])), sorted(by_host.get(str(r[0]), []), key=lambda x: -x[2])) for r in base]
            return {'rows': rows, 'total': int(tot[0] or 0), 'sum': int(tot[1] or 0), 'off': off, 'n': n, 'sort': sort, 'desc': bool(desc), 'q': q}
        finally:
            try: con.close()
            except Exception: pass

    def _bg_refresh(self, kind, force):
        """V0.4.51: run the heavy history queries on a worker thread; the GUI thread only
        swaps the finished rows into the table with a single model reset."""
        if kind in self._bg_refresh_running: return
        self._bg_refresh_running.add(kind); self._bg_refresh_last[kind]=time.time()
        query={'sessions':lambda: self._sessions_rows_ed(self._query_sessions_rows()),'gifters':self._query_gifters_rows,'profiles':self._query_profiles_rows}[kind]      # V0.6.76 已剪輯（共 N 段）
        def worker():
            rows=None
            try:
                rows=query()
                if rows is not None: rows=_PreparedRows(tuple('' if x is None else str(x) for x in r) for r in rows)   # V1.2.14 逐格轉字串在背景做（LOG：換表格時畫面卡 13～15 秒）
                if rows is not None:
                    try: rows.h=hash(tuple(rows))                                # V1.2.25 跟上次一模一樣就不用重填（每 20 秒重填一次會卡、還會跳回最上面）
                    except Exception: pass
            finally:
                self._ui_call.emit(lambda r=rows,k=kind: self._apply_bg_rows(k,r))
        threading.Thread(target=worker,daemon=True).start()

    def _bg_fill(self, kind, model, rows):
        """V1.2.25 背景查好的表格：內容跟上次填的一樣、表格也沒被別的地方動過 → 不重填（False）."""
        H=self.__dict__.setdefault('_bg_hash',{}); h=getattr(rows,'h',None)
        if h is not None and H.get(kind)==(h,id(model.rows),len(model.rows)): return False
        self.fill_model(model,rows)
        if h is not None: H[kind]=(h,id(model.rows),len(model.rows))
        return True
