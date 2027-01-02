"""V1.5.36 主程式瘦身：LOG、統計、紀錄清單。
從 app.py 的 MainWindow 原封不動搬出來，第一次用到才載入（app.py 的 _lz）；全域變數用的是 app.py 的。
改這裡的函式內容可以直接改；要加參數，app.py 那一行也要一起改（預設值寫在 app.py）。
"""
from __future__ import annotations


class MainWindow:
    def _hist_ranges(self, sid):
        """V0.6.85 歷史回放的縮圖時間軸：哪幾段有錄影 [[開播第幾秒起, 迄, 檔名, 檔內偏移]]."""
        sid = int(sid); cc = self.__dict__.setdefault('_hist_rng_c', {}); c_ = cc.get(sid)
        if c_ and time.time() - c_[0] < 30: return c_[1]
        live, files, segs = self._web_replay_files(sid)
        try: durs = {x['name']: float(x.get('dur') or 0) for x in self._edit_sources(sid)}
        except Exception: durs = {}
        S = sorted((x for x in segs if files[x['f']]['kind'] == 'video'), key=lambda x: x['start']); out = []
        for i, x in enumerate(S):
            nm = Path(files[x['f']]['path']).name; e = x['end']
            if e is None:
                dd = durs.get(nm, 0)
                e = x['start'] + max(0.0, dd - x['off']) if dd else (S[i + 1]['start'] if i + 1 < len(S) else x['start'])
            if e > x['start'] + 0.5: out.append([round(x['start'], 2), round(e, 2), nm, round(float(x['off'] or 0), 3)])
        cc[sid] = (time.time(), out)
        if len(cc) > 30: cc.pop(next(iter(cc)), None)
        return out

    def _hist_cp_build(self, vl):
        from PySide6.QtWidgets import QWidget as _W
        vs = VideoSurface(); vs.set_available(True, ''); vs.hide(); vl.addWidget(vs, 1)
        pl = QMediaPlayer(self); ao = QAudioOutput(self); pl.setAudioOutput(ao); ao.setVolume(0.8); pl.setVideoSink(vs.sink)
        ctl = _W(); ch = QHBoxLayout(ctl); ch.setContentsMargins(0, 0, 0, 0); ch.setSpacing(4)
        pp = QPushButton('⏸'); pp.setFixedWidth(34); sl = QSlider(Qt.Horizontal); sl.setRange(0, 1000); tl = QLabel('0:00:00'); tl.setObjectName('sub')
        be = QPushButton('✂ 繼續剪'); bo = QPushButton('📂'); bo.setToolTip('開啟資料夾'); bx = QPushButton('🗑'); bx.setToolTip('刪除這一支（會問三次）'); bx.setStyleSheet('QPushButton{color:#ff6577}')
        for w_ in (pp,): ch.addWidget(w_)
        ch.addWidget(sl, 1); ch.addWidget(tl)
        for w_ in (be, bo, bx): ch.addWidget(w_)
        ctl.hide(); vl.addWidget(ctl)
        nav = _W(); nh = QHBoxLayout(nav); nh.setContentsMargins(0, 0, 0, 0); nh.setSpacing(4)
        info = QLabel(''); info.setObjectName('sub'); info.setMinimumWidth(40)
        bl = QPushButton('«'); br = QPushButton('»')
        for b_ in (bl, br): b_.setFixedSize(40, 30); b_.setStyleSheet('QPushButton{font-size:17px;font-weight:800}')
        dots = _W(); dh = QHBoxLayout(dots); dh.setContentsMargins(4, 0, 4, 0); dh.setSpacing(6)
        nh.addWidget(info, 1); nh.addWidget(bl); nh.addWidget(dots); nh.addWidget(br); nh.addStretch(1)
        nav.hide(); vl.addWidget(nav)
        st = {'L': [], 'cur': 0, 'sid': 0, 'gen': 0, 'dots': []}
        self._hist_cp = st
        def nm(x): return ('初剪 · ' if x['grid'] else '') + (f"合併 {x['n'] or ''} 段" if x['kind'] == 'all' else f"第 {x['i'] or '?'} 段") + (f" · {x['name']}" if x['name'] else '')
        def paint():
            L = st['L']; cur = st['cur']
            while dh.count():
                it = dh.takeAt(0); w_ = it.widget()
                if w_ is not None: w_.deleteLater()
            st['dots'] = []
            n_ = len(L); W_ = 9; a_ = 0 if n_ <= W_ else max(0, min(n_ - W_, (cur or 1) - 1 - W_ // 2)); e_ = min(n_, a_ + W_)   # 像 IG：最多 9 顆，兩邊還有的話邊上那顆變小
            for i in [0] + list(range(a_ + 1, e_ + 1)):
                small_ = i > 0 and ((i == a_ + 1 and a_ > 0) or (i == e_ and e_ < n_))
                d = QPushButton(''); sz = 13 if i == 0 else (5 if small_ else 9); d.setFixedSize(sz + 8, sz + 8); d.setCursor(Qt.PointingHandCursor)
                if i == 0: col = '#f0ad4e' if cur == 0 else 'rgba(240,173,78,120)'
                else: col = '#ffffff' if cur == i else 'rgba(160,170,185,120)'
                d.setStyleSheet(f'QPushButton{{border:4px solid transparent;border-radius:{(sz + 8) // 2}px;background:{col};background-clip:padding;padding:0;min-width:0}}')
                d.setToolTip('完整影片' if i == 0 else nm(L[i - 1])); d.clicked.connect(lambda _c=False, i=i: go(i)); dh.addWidget(d)
                if i == 0: dh.addSpacing(4)
            bl.setEnabled(cur > 0); br.setEnabled(cur < len(L))
            x = L[cur - 1] if cur else None
            info.setText(f"{nm(x)}\n{cur} / {len(L)} · {fmt_elapsed(int(x['dur']))} · {max(1, round(x['sz'] / 1e6))} MB" if x else f"完整影片\n剪好的 {len(L)} 支在右邊")
            ctl.setVisible(bool(x)); be.setVisible(bool(x and x['grid']))
        def go(i):
            L = st['L']; i = max(0, min(len(L), int(i)))
            if i == st['cur']: paint(); return
            st['cur'] = i
            if i == 0:
                try: pl.pause()
                except Exception: pass
                vs.hide(); self.history_video.show()
            else:
                try: self.history_player.pause()
                except Exception: pass
                try: self._history_pause_audio()
                except Exception: pass
                x = L[i - 1]; pl.setSource(QUrl.fromLocalFile(str(x['path']))); self.history_video.hide(); vs.show(); pl.play()
            paint()
        st['go'] = go
        bl.clicked.connect(lambda: go(st['cur'] - 1)); br.clicked.connect(lambda: go(st['cur'] + 1))
        def tog(): pl.pause() if pl.playbackState() == QMediaPlayer.PlaybackState.PlayingState else pl.play()
        pp.clicked.connect(tog); pl.playbackStateChanged.connect(lambda s_: pp.setText('⏸' if s_ == QMediaPlayer.PlaybackState.PlayingState else '▶'))
        def pos_ch(ms):
            d = max(1, pl.duration())
            if not sl.isSliderDown(): sl.setValue(int(ms * 1000 / d))
            tl.setText(fmt_elapsed(int(ms / 1000)) + ' / ' + fmt_elapsed(int(d / 1000)))
        pl.positionChanged.connect(pos_ch); sl.sliderReleased.connect(lambda: pl.setPosition(int(sl.value() / 1000 * max(1, pl.duration()))))
        def cur_x(): return st['L'][st['cur'] - 1] if st['cur'] else None
        def edit_():
            x = cur_x()
            if x: pl.pause(); self.open_editor(int(st['sid']), (x['f'], 0.0))
        def open_():
            x = cur_x()
            if x:
                from PySide6.QtGui import QDesktopServices
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(x['path']).parent)))
        def del_():
            x = cur_x()
            if not x: return
            pl.stop(); pl.setSource(QUrl())                                       # 先放開檔案才刪得掉
            if not self._edit_confirm3(f'「{x["f"]}」'): return
            self.statusBar().showMessage(self._edit_delete(x['id'], x['f']).get('message', ''), 5000); self._hist_cp_load(st['sid'])
        be.clicked.connect(edit_); bo.clicked.connect(open_); bx.clicked.connect(del_)
        try: self.history_player.playbackStateChanged.connect(lambda s_: go(0) if (s_ == QMediaPlayer.PlaybackState.PlayingState and st['cur']) else None)   # 按了完整影片的播放：回到第一顆
        except Exception: pass
        st['nav'] = nav; st['vs'] = vs; st['pl'] = pl; st['paint'] = paint

    def _hist_cp_load(self, sid):
        st = getattr(self, '_hist_cp', None)
        if not st: return
        try: st['pl'].stop(); st['pl'].setSource(QUrl())
        except Exception: pass
        st['vs'].hide(); self.history_video.show(); st['cur'] = 0; st['sid'] = int(sid); st['L'] = []; st['nav'].hide(); st['paint']()
        st['gen'] += 1; g = st['gen']
        def wk():
            try: R = self._edit_clip_rows(sid)
            except Exception: R = []
            def done(R=R):
                if g != st['gen']: return
                st['L'] = list(R); st['nav'].setVisible(bool(R)); st['paint']()
            self._ui_call.emit(done)
        threading.Thread(target=wk, daemon=True).start()

    def _hist_media_row(self, root, sid):
        """回放頁：📷 照片（全覽：一列 5 張，點一張在上面看大圖、右鍵下載）／🎞 影片（這場剪好的，含初剪）."""
        fr = QFrame(); fr.setObjectName('panel'); v = QVBoxLayout(fr); v.setContentsMargins(7, 4, 7, 4); v.setSpacing(4)
        hl = QHBoxLayout(); bP = QPushButton('📷 照片'); bV = QPushButton('🎞 影片'); bP.setCheckable(True); bV.setCheckable(True)
        hint = QLabel(''); hint.setObjectName('sub'); hl.addWidget(bP); hl.addWidget(bV); hl.addWidget(hint, 1)
        bT = QPushButton('🕒'); bT.setCheckable(True); bT.setToolTip('每一格顯示開播當下的時間'); bT.setChecked(str(self.ui_settings.value('snap_time', '1')) != '0')     # V0.7.09
        bR = QPushButton('▦'); bR.setToolTip('重新截圖：選幾列 × 幾欄（會清掉現在的照片）'); bD = QPushButton('⬇ 合成下載'); bD.setToolTip('把全覽合成一張大圖存起來（原圖大小）')
        try: su_ = str((self._web_db('SELECT username FROM sessions WHERE id=?', (int(sid),)) or [['']])[0][0] or '')
        except Exception: su_ = ''
        try: fy = {'v': float(self.ui_settings.value('snap_fy_' + su_, 0) or 0)}                   # V0.7.10 臉偏上／偏下（這位主播記住）
        except Exception: fy = {'v': 0.0}
        fyl = QLabel(''); fyb = []
        for t_, d_ in (('▲', 1.0), ('▴', 0.1), (None, 0), ('▾', -0.1), ('▼', -1.0)):
            if t_ is None: hl.addWidget(fyl); continue
            b_ = QPushButton(t_); b_.setFixedWidth(30); b_.setToolTip('臉偏上／偏下：每一格的中心一起往上／往下移（▲▼ 一次 1、▴▾ 一次 0.1）'); hl.addWidget(b_); fyb.append(b_)
            b_.clicked.connect(lambda _c=False, d_=d_: fy_set(fy['v'] + d_))
        def fy_set(x):
            fy['v'] = round(max(-50.0, min(50.0, x)), 1); self.ui_settings.setValue('snap_fy_' + su_, fy['v']); fy_paint(); ph_fill()
        def fy_paint(): fyl.setText(('+' if fy['v'] > 0 else '') + (str(int(fy['v'])) if float(fy['v']).is_integer() else f"{fy['v']:.1f}"))
        fy_paint()
        for b_ in (bT, bR, bD): hl.addWidget(b_)
        v.addLayout(hl)
        from PySide6.QtWidgets import QListView
        ph = QListWidget(); ph.setViewMode(QListView.IconMode); ph.setResizeMode(QListView.Adjust); ph.setMovement(QListView.Static); ph.setSpacing(2)
        ph.setFixedHeight(300); ph.setContextMenuPolicy(Qt.CustomContextMenu); v.addWidget(ph)
        cnt = {'p': 0, 'v': 0}
        vids = self._clips_widget(sid, True, lambda n: (cnt.__setitem__('v', n), paint())); v.addWidget(vids)
        mode = {'m': str(self.ui_settings.value('hist_media_mode', '') or '')}
        def paint():
            bP.setText(f"📷 照片 {cnt['p']}"); bP.setVisible(cnt['p'] > 0); bV.setVisible(False); fr.setVisible(cnt['p'] > 0)   # V0.7.14 剪好的影片改到上面影片下方 « ●•••• » 切換
            m = 'p'
            bP.setChecked(m == 'p'); bV.setChecked(m == 'v'); ph.setVisible(m == 'p'); vids.setVisible(m == 'v')
            for b_ in [bT, bD, fyl] + fyb: b_.setVisible(m == 'p' and cnt['p'] > 0)
            bR.setVisible(m == 'p' and cnt['p'] > 0 and self._shot_full_mp4(int(sid))[0]);   # V0.7.20 一定要有完整的原檔 MP4 r_, c_ = self._shot_layout(sid); bR.setText(f'▦ {r_}×{c_}')
            hint.setText('全覽：點一張在上面看大圖（跳到那個時間），右鍵下載' if m == 'p' else '左右捲；雙擊播放，右鍵：繼續剪、刪除（剪好的永久保留）')
        def pick(m): mode['m'] = m; self.ui_settings.setValue('hist_media_mode', m); paint()
        bP.clicked.connect(lambda: pick('p')); bV.clicked.connect(lambda: pick('v'))
        def ph_fill():
            try:
                w_ = fr.parentWidget()                                         # TK_V0.8.34.039 看外層（照片列沒照片時自己會藏起來，不能用它判斷）
                if fill_key.get('k') is not None and cnt['p'] > 0 and w_ is not None and not w_.isVisible(): return   # TK_V0.8.34.038 這個分頁沒在看：不用每 1.5 秒讀版面檔
            except Exception: pass
            vs = getattr(self, 'history_video', None); L = list(getattr(vs, 'snaps', []) or []) if vs is not None else []
            key = (len(L), tuple(self._shot_layout(sid)), bT.isChecked(), tuple(x[1] for x in L[:3]), fy['v'])
            if key == fill_key.get('k') and L: return
            fill_key['k'] = key; ph.clear(); cnt['p'] = len(L); paint()
            if not L: return
            C = self._shot_layout(sid)[1]
            W = max(300, ph.viewport().width()); cw = max(40, (W - 14) // C - 4); chh = int(cw * 16 / 9)
            ph.setIconSize(QSize(cw, chh)); ph.setGridSize(QSize(cw + 4, chh + 4)); res = vs._snap_res; tm = bT.isChecked(); fyv = fy['v']
            for i, (t, name, lbl) in enumerate(L):
                it = QListWidgetItem(); it.setData(Qt.UserRole, i); it.setToolTip(f'{i + 1} / {len(L)}　{lbl}'); ph.addItem(it)
                def wk(i=i, name=name, it=it, lbl=lbl, fyv=fyv):
                    try:
                        p = res(name) if res else name; src = QImage(str(p)) if p else QImage(); img = QImage()
                        if not src.isNull():
                            img = QImage(cw, chh, QImage.Format_RGB32); img.fill(QColor('#000')); pt = QPainter(img)
                            sc = max(cw / src.width(), chh / src.height()); dw, dh = src.width() * sc, src.height() * sc
                            pt.setRenderHint(QPainter.SmoothPixmapTransform); pt.drawImage(QRectF((cw - dw) / 2, (chh - dh) * (50 - fyv) / 100, dw, dh), src)
                            if tm:                                              # 浮在每一格下面：開播當下的時間
                                tx = str(lbl).split(' · ')[0]; f = pt.font(); f.setPixelSize(max(9, cw // 9)); f.setBold(True); pt.setFont(f)
                                fm = QFontMetrics(f); bw = fm.horizontalAdvance(tx) + 8; bh = fm.height() + 2; rr = QRect((cw - bw) // 2, chh - bh - 3, bw, bh)
                                pt.setPen(Qt.NoPen); pt.setBrush(QColor(0, 0, 0, 140)); pt.drawRoundedRect(rr, 3, 3); pt.setPen(QColor('#fff')); pt.drawText(rr, Qt.AlignCenter, tx)
                            pt.end()
                    except Exception: img = QImage()
                    def set_(img=img, it=it):
                        if not img.isNull():
                            try: it.setIcon(QIcon(QPixmap.fromImage(img)))
                            except RuntimeError: pass
                    self._ui_call.emit(set_)
                threading.Thread(target=wk, daemon=True).start()
        fill_key = {}
        bT.toggled.connect(lambda on: (self.ui_settings.setValue('snap_time', '1' if on else '0'), ph_fill()))
        def regen():
            r0, c0 = self._shot_layout(sid); dlg = QDialog(self); dlg.setWindowTitle('重新截圖'); vl = QVBoxLayout(dlg)
            n0 = len(getattr(getattr(self, 'history_video', None), 'snaps', []) or [])
            lab = QLabel(f'幾列 × 幾欄（剛好排滿：一列幾張＝欄）。重新截圖會清掉這場現在的 {n0} 張照片（挑剩的也一起清），再從 MP4 平均截。'); lab.setWordWrap(True); vl.addWidget(lab)
            cb = QComboBox()
            for r_, c_ in ((2, 5), (3, 5), (4, 5), (5, 5), (6, 5), (8, 5), (10, 5), (3, 4), (4, 4), (6, 4), (8, 4), (3, 6), (4, 6), (5, 6), (6, 6), (8, 6), (10, 6), (3, 7), (4, 7), (6, 7), (8, 7), (4, 8), (6, 8), (8, 8), (12, 8), (5, 10), (8, 10), (10, 10), (12, 10)):
                cb.addItem(f'{r_} 列 × {c_} 欄（{r_ * c_} 張）', (r_, c_))
            vl.addWidget(cb); hb = QHBoxLayout(); sr = QSpinBox(); sr.setRange(1, 40); sr.setValue(r0); sc_ = QSpinBox(); sc_.setRange(1, 30); sc_.setValue(c0)
            tot = QLabel(''); hb.addWidget(QLabel('自訂：')); hb.addWidget(sr); hb.addWidget(QLabel('列 ×')); hb.addWidget(sc_); hb.addWidget(QLabel('欄')); hb.addWidget(tot); hb.addStretch(); vl.addLayout(hb)
            upd = lambda *_: tot.setText(f'＝ {sr.value() * sc_.value()} 張'); sr.valueChanged.connect(upd); sc_.valueChanged.connect(upd); upd()
            i0 = cb.findData((r0, c0)); cb.setCurrentIndex(max(0, i0))
            cb.activated.connect(lambda _i: (sr.setValue(cb.currentData()[0]), sc_.setValue(cb.currentData()[1])))
            bb = QDialogButtonBox(); bb.addButton('重新截圖', QDialogButtonBox.AcceptRole); bb.addButton('取消', QDialogButtonBox.RejectRole); vl.addWidget(bb)
            bb.accepted.connect(dlg.accept); bb.rejected.connect(dlg.reject)
            if dlg.exec() != QDialog.Accepted: return
            R_, C_ = sr.value(), sc_.value()
            if R_ * C_ > 600: QMessageBox.information(self, '重新截圖', '最多 600 張'); return
            if QMessageBox.question(self, '重新截圖', f'重新截 {R_}×{C_}＝{R_ * C_} 張？\n\n這場現在的 {n0} 張照片會全部清掉，不能復原。') != QMessageBox.Yes: return
            r = self._shot_regen(sid, R_, C_); self.statusBar().showMessage(r.get('message', ''), 6000)
            if not r.get('ok'): return
            tmr = QTimer(fr)
            def poll():
                s_ = self._shot_regen_state().get(int(sid)) or {}
                try: bR.setText(f"⏳ {s_.get('done', 0)}/{s_.get('total', 0)}")
                except RuntimeError: tmr.stop(); return
                if s_.get('running'): return
                tmr.stop(); self.statusBar().showMessage(s_.get('msg', ''), 8000)
                a_ = self.__dict__.get('_hist_snap_args')
                if a_ and a_[0] == int(sid): fill_key.clear(); self._hist_snap_load(*a_)
            tmr.timeout.connect(poll); tmr.start(1200)
        bR.clicked.connect(regen)
        def merge():
            vs = getattr(self, 'history_video', None); L = list(getattr(vs, 'snaps', []) or []) if vs is not None else []
            if not L: return
            C = self._shot_layout(sid)[1]; R = (len(L) + C - 1) // C
            fn, _ = QFileDialog.getSaveFileName(self, '合成下載', str(Path.home() / 'Downloads' / f'#{int(sid):05d}_全覽_{R}x{C}.jpg'), 'JPEG (*.jpg)')
            if not fn: return
            res = vs._snap_res; tm = bT.isChecked(); fyv = fy['v']
            def wk():
                try:
                    imgs = [QImage(str(res(n) if res else n)) for _t, n, _l in L]
                    first = next((x for x in imgs if not x.isNull()), None)
                    if first is None: raise RuntimeError('讀不到照片')
                    tw = min(first.width(), 16000 // C); th = int(tw * 16 / 9)
                    if th * R > 16000: th = 16000 // R; tw = int(th * 9 / 16)
                    out = QImage(tw * C, th * R, QImage.Format_RGB32); out.fill(QColor('#000')); pt = QPainter(out); pt.setRenderHint(QPainter.SmoothPixmapTransform)
                    for i, src in enumerate(imgs):
                        x, y = (i % C) * tw, (i // C) * th
                        if not src.isNull():
                            sc = max(tw / src.width(), th / src.height()); dw, dh = src.width() * sc, src.height() * sc
                            pt.save(); pt.setClipRect(QRect(x, y, tw, th)); pt.drawImage(QRectF(x + (tw - dw) / 2, y + (th - dh) * (50 - fyv) / 100, dw, dh), src); pt.restore()
                        if tm:
                            tx = str(L[i][2]).split(' · ')[0]; f = pt.font(); f.setPixelSize(max(14, int(min(tw, th) * 0.07))); f.setBold(True); pt.setFont(f)
                            fm = QFontMetrics(f); bw = fm.horizontalAdvance(tx) + 16; bh = fm.height() + 6; rr = QRect(x + (tw - bw) // 2, y + th - bh - 8, bw, bh)
                            pt.setPen(Qt.NoPen); pt.setBrush(QColor(0, 0, 0, 140)); pt.drawRect(rr); pt.setPen(QColor('#fff')); pt.drawText(rr, Qt.AlignCenter, tx)
                    pt.end(); ok = out.save(fn, 'JPG', 90); msg = f'已存到 {fn}（{out.width()}×{out.height()}）' if ok else '存不了'
                except Exception as ex: msg = f'合成失敗：{ex}'
                self._ui_call.emit(lambda m=msg: self.statusBar().showMessage(m, 8000))
            threading.Thread(target=wk, daemon=True).start()
        bD.clicked.connect(merge)
        def ph_click(it):
            vs = getattr(self, 'history_video', None); i = it.data(Qt.UserRole)
            if vs is None or not (0 <= i < len(vs.snaps)): return
            try: playing = self.history_player.playbackState() == QMediaPlayer.PlaybackState.PlayingState
            except Exception: playing = False
            self._history_seek_live(max(0.0, float(vs.snaps[i][0])), recorded=True, autoplay=playing); vs.snap_hold(i)
        def ph_menu(pos):
            it = ph.itemAt(pos); vs = getattr(self, 'history_video', None)
            if it is None or vs is None: return
            i = it.data(Qt.UserRole)
            if not (0 <= i < len(vs.snaps)): return
            name = vs.snaps[i][1]; p = vs._snap_res(name) if vs._snap_res else None
            m = QMenu(self); ad = m.addAction('⬇ 下載（另存新檔）…'); ao = m.addAction('📂 開啟資料夾'); m.addSeparator(); ax = m.addAction('🗑 刪除這一張')
            ch = m.exec(ph.viewport().mapToGlobal(pos))
            if ch is ad and p:
                fn, _ = QFileDialog.getSaveFileName(self, '下載這一張', str(Path.home() / 'Downloads' / Path(str(name)).name), 'JPEG (*.jpg)')
                if fn:
                    try: shutil.copy2(str(p), fn); self.statusBar().showMessage(f'已存到 {fn}', 5000)
                    except Exception as ex: QMessageBox.warning(self, '下載', f'存不了：{ex}')
            elif ch is ao and p:
                from PySide6.QtGui import QDesktopServices
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(str(p)).parent)))
            elif ch is ax: self._hist_snap_del(i); ph.clear(); ph_fill()
        ph.itemClicked.connect(ph_click); ph.customContextMenuRequested.connect(ph_menu)
        tm = QTimer(fr); tm.timeout.connect(ph_fill); tm.start(1500)                # 快照是背景讀的：讀好了就排上來
        paint(); root.addWidget(fr)

    def _snap_dirs(self, sid):
        sid = int(sid); c = self.__dict__.setdefault('_snap_dc', {}); hit = c.get(sid)
        if hit and time.time() - hit[0] < 20: return hit[1]
        out = []
        for root, pat in ((self._snap_ssd_root(), f'session_{sid}_*'), (self._snap_lib_root(), f'*_#{sid:05d}'), (self._snap_lib_root(), f'*_#{sid:05d}_[2-9]')):   # V1.1.70 _2…：原本的壞掉改放的
            try: out += [d for d in root.glob(pat) if not self._badp_is(d) and d.is_dir()]   # V1.1.70 壞掉的資料夾不碰
            except Exception: pass
        if len(c) > 200: c.clear()
        c[sid] = (time.time(), out); return out

    def _snap_list(self, sid):
        """[(epoch, file name, full path)] sorted, from the SSD folder and the library folder."""
        out = {}
        for d in self._snap_dirs(sid):
            try:
                for f in os.scandir(d):
                    m = self._SNAP_RE.match(f.name)
                    if m and f.name not in out:
                        try: out[f.name] = (datetime.strptime(m.group(1) + m.group(2), '%Y%m%d%H%M%S').timestamp(), f.path)
                        except Exception: pass
            except Exception: pass
        return sorted((t, n, p) for n, (t, p) in out.items())

    def _snap_from_pv(self, sid, n):
        """TK_V0.8.94 [[開播第幾秒, 'pv_段_格.jpg']]：5%、10% … 100% 各一張（只用已經做好的預覽圖，不碰影片）."""
        P = [(f - off + a, ri, k) for ri, a, off, _d, ok, fs, ps, *_x in self._vg_sheet_meta(int(sid)) if ok for k, (f, p_) in enumerate(zip(fs, ps)) if p_]
        if not P: return []
        out = []; seen = set()
        for i in range(1, n + 1):
            j = min(len(P) - 1, max(0, round(len(P) * i / n) - 1))
            if j in seen: continue
            seen.add(j); L, ri, k = P[j]; out.append([round(L, 1), f'pv_{ri}_{k}.jpg'])
        return out

    def _snap_file(self, sid, name):
        m_ = re.match(r'^pv_(\d+)_(\d+)\.jpg$', str(name or ''))
        if m_:                                                                  # TK_V0.8.94 預覽圖代替的 20 張
            try:
                M = self._vg_sheet_meta(int(sid)); x = next((m for m in M if m[0] == int(m_.group(1))), None)
                p_ = x[6][int(m_.group(2))] if x else None
                return Path(p_) if p_ and os.path.isfile(p_) else None
            except Exception: return None
        if str(name or '').startswith('pk_') and self._SNAP_RE.match(str(name)[3:]):    # TK_V0.9.91 等你挑的那一批
            p = self._shot_pick_dir(sid) / str(name)[3:]
            return p if p.is_file() else None
        if not self._SNAP_RE.match(str(name or '')): return None
        for _ in range(2):
            for d in self._snap_dirs(sid):
                p = d / name
                if p.is_file(): return p
            hit = self.__dict__.setdefault('_snap_dc', {}).get(int(sid))
            if not hit or time.time() - hit[0] < 3: break                       # just looked: really not there
            self.__dict__['_snap_dc'].pop(int(sid), None)                         # moved to the library meanwhile: look again
        return None

    def _snap_delete(self, sid, name):
        """V0.6.93 回放時刪掉目前這一張快照／截圖（只刪這一張 JPG）."""
        if str(name or '').startswith('pv_'): return {'ok': False, 'message': '這張是預覽圖（不是截圖），不能在這裡刪'}
        p = self._snap_file(int(sid), str(name or ''))
        if p is None: return {'ok': False, 'message': '找不到這張'}
        try: p.unlink()
        except Exception as ex: return {'ok': False, 'message': f'刪不掉：{ex}'}
        self.__dict__.setdefault('_snap_dc', {}).pop(int(sid), None)
        return {'ok': True, 'message': '已刪除這一張'}

    def _snap_round(self, loop):
        """_SnapLoop thread, every 15 s: one frame for each live only-audio streamer that is due (one after the other), then move finished folders.
        Never raises; never touches widgets."""
        try:
            mins = float(self.cfg('rec.snap_min') or 0)
            ns = set(getattr(self, 'novideo_streamers', set()) or ())
            if mins > 0 and ns:
                ff = self._experiment_ffmpeg(); now = time.time(); due = []
                for u, e in list(self.engines.items()):
                    if u not in ns or self.engine_status.get(u) != 'LIVE': continue
                    sid = int(getattr(e, 'session_id', 0) or 0)
                    if not sid: continue
                    last = loop.last.get(u) or (0, 0.0)
                    if last[0] == sid and now - last[1] < mins * 60 - 5: continue
                    due.append((last[1] if last[0] == sid else 0.0, u, e, sid))
                due.sort(key=lambda x: x[0])
                for _, u, e, sid in due:
                    if loop.dead: return
                    loop.last[u] = (sid, time.time())
                    self._snap_grab(loop, u, e, sid, ff)
        except Exception: pass
        try: self._snap_publish(loop)
        except Exception: pass
        try: self._clip_publish(loop)                                          # V0.6.69 禮物片段 SSD → 影片庫
        except Exception: pass
        try: self._split_publish(loop)                                         # V0.6.74 批量剪輯 SSD → 影片庫 SPLITTER
        except Exception: pass
        try: self._gift_zh_tick()                                              # V0.6.76 官方中文禮物名稱（12 小時一次）
        except Exception: pass
        try: self._stt_auto_tick(loop)                                         # V0.6.94 下播後自動轉字幕
        except Exception: pass
        try: self._vgi_tick()                                                  # V0.7.20 閒置時先做好影片快速瀏覽的縮圖（30 秒一張）
        except Exception: pass
        try: self._shp_auto_tick(loop)                                         # V0.7.06 下播後自動截 20 張＋以前的場次慢慢補
        except Exception: pass
        try: self._hl_tick()                                                   # 等級合併、主播審核大圖
        except Exception: pass
        try: self._yt_tick()                                                   # V0.7.42.005 YouTube 私人上傳佇列
        except Exception: pass
        try: self._cul_ensure()                                                # V0.8.25 🌐 Chrome 上傳自動限速
        except Exception: pass
        try: self._edit_publish(loop)                                          # V0.6.76 剪輯成品 SSD → 影片庫 ALL_EDIT
        except Exception: pass

    def _cul_cfg(self):
        c = self.__dict__.get('_cul_c')
        if c is None:
            try: c = json.loads(self._cul_path('cul.json').read_text(encoding='utf-8'))
            except Exception: c = {}
            c = c if isinstance(c, dict) else {}
            if int(c.get('v') or 1) < 2:                                        # V0.8.26 新的調法：舊的爬升／起始數字換成新預設（on、看哪顆、程式保留）
                c = {k: c[k] for k in ('on', 'drive', 'app', 'high', 'low') if k in c}
            c = dict(self.CUL_DEF, **{k: v for k, v in c.items() if k in self.CUL_DEF}); c['v'] = 2; self.__dict__['_cul_c'] = c
        return c

    def _cul_state(self):
        app = QApplication.instance(); st = getattr(app, '_tlm_cul', None) if app is not None else self.__dict__.get('_cul_st')
        if st is None:
            st = {'lock': threading.Lock(), 'gen': None, 'running': False, 'cur': None, 'busy': None, 'hi': 0, 'lo': 0, 'log': deque(maxlen=40), 'hist': deque(maxlen=150), 'msg': '', 'launch_t': 0.0}
            try: app._tlm_cul = st
            except Exception: self._cul_st = st
        return st

    def _cul_set(self, d):
        """改設定（網頁／手機）：on、drive、high、panic、low、floor_mbps、max_mbps、start_mbps、step、app."""
        c = dict(self._cul_cfg())
        try:
            for k in ('high', 'panic', 'low', 'floor_mbps', 'max_mbps', 'start_mbps', 'step'):
                if k in d and d[k] is not None and str(d[k]) != '': c[k] = int(float(d[k]))
            if 'drive' in d and d['drive']:
                dv = str(d['drive']).strip().upper().rstrip('\\')[:2]
                if not re.fullmatch(r'[A-Z]:', dv): return {'ok': False, 'message': '硬碟要像 K: 這樣'}
                c['drive'] = dv
            if 'app' in d and d['app']:
                ap = str(d['app']).strip()
                if not re.fullmatch(r'[\w.\- ]{1,60}\.exe', ap, re.I): return {'ok': False, 'message': '程式名稱要像 chrome.exe 這樣'}
                c['app'] = ap
            if 'on' in d: c['on'] = bool(d['on'])
            if d.get('mode') in ('nl', 'qos'): c['mode'] = d['mode']
        except Exception: return {'ok': False, 'message': '數字不對'}
        c['panic'] = max(50, min(100, c['panic'])); c['high'] = max(10, min(c['panic'] - 1, c['high'])); c['low'] = max(0, min(c['high'] - 5, c['low'])); c['max_mbps'] = max(5, min(10000, c['max_mbps']))
        c['floor_mbps'] = max(1, min(c['max_mbps'], c['floor_mbps'])); c['start_mbps'] = max(c['floor_mbps'], min(c['max_mbps'], c['start_mbps'])); c['step'] = max(1, min(1000, c['step']))
        self.__dict__['_cul_c'] = c
        try: p = self._cul_path('cul.json'); p.parent.mkdir(parents=True, exist_ok=True); t = p.with_suffix('.tmp'); t.write_text(json.dumps(c), encoding='utf-8'); os.replace(t, p)
        except Exception: pass
        msg = '已儲存'
        if 'on' in d:
            if c['on']:
                st_ = self._cul_state(); st_.update(cur=None, recover=False, pn=0, hi=0, lo=0); st_['ceil'] = None
                r = self._cul_launch(); msg = '開始自動限速' + ('' if r.get('ok') else '：' + r.get('message', ''))
                self._cul_tick()
            else:
                self._cul_write_ctl(0, stop=True); st = self._cul_state(); st['cur'] = None; msg = '已停止（小幫手會取消限速並結束）'
        return {'ok': True, 'message': msg, 'cfg': c}

    def _cul_helper_ps1(self):
        """V0.8.27 小幫手（系統管理員）：mode=nl → 用 NetLimiter 官方 API（NetLimiter.dll）建一個自己的篩選器「TikLive Chrome 上傳」＋上傳限速規則，數字變了就改；
        mode=qos → Windows 內建流量規則（ActiveStore）. 停止／TikLive 沒消息 60 秒 → 拿掉規則；ctl 版本不同 → 退休."""
        return r"""param([string]$Ctl,[string]$Stat)
$ErrorActionPreference='SilentlyContinue'; $name='""" + self.CUL_POLICY + r"""'; $HV=""" + str(self.CUL_HV) + r"""; $applied=-1; $appNow=''; $modeNow=''; $nla=''; $fname='TikLive Chrome 上傳'
$cli=$null; $flt=$null; $rule=$null; $nlerr=''; $chTx=-1; $prevOut=-1; $prevT=0; $tick=0
function Now(){ [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()/1000.0 }
function QUnset(){ Remove-NetQosPolicy -Name $name -PolicyStore ActiveStore -Confirm:$false -ErrorAction SilentlyContinue | Out-Null; Remove-NetQosPolicy -Name $name -Confirm:$false -ErrorAction SilentlyContinue | Out-Null }
function NLConnect(){
  if($script:cli){ return $true }
  $dll=$null
  foreach($r in @("$env:ProgramFiles\Locktime Software","${env:ProgramFiles(x86)}\Locktime Software")){ if(-not $dll -and (Test-Path $r)){ $dll=(Get-ChildItem -Path $r -Recurse -Filter 'NetLimiter.dll' -ErrorAction SilentlyContinue | Select-Object -First 1).FullName } }
  if(-not $dll){ $script:nlerr='找不到 NetLimiter（NetLimiter.dll）'; return $false }
  try{ [Reflection.Assembly]::LoadFrom($dll) | Out-Null; $c=New-Object NetLimiter.Service.NLClient; $c.Connect(); $script:cli=$c; $script:nlerr=''; return $true }
  catch{ $script:nlerr='連不上 NetLimiter：'+$_.Exception.Message; $script:cli=$null; return $false }
}
function NLUnset(){
  try{ if($script:cli){ foreach($f in @($script:cli.Filters)){ if($f.Name -eq $fname){ $script:cli.RemoveFilter($f) | Out-Null } } } }catch{}
  $script:flt=$null; $script:rule=$null
}
function NLSet([int]$mbps,[string]$app){
  if(-not (NLConnect)){ throw $script:nlerr }
  $bytes=[uint32]([int64]$mbps*125000)
  try{
    if(-not $script:flt -or $app -ne $script:appNow){
      NLUnset
      $f=New-Object NetLimiter.Service.Filter($fname)
      $f.Functions.Add((New-Object NetLimiter.Service.FFPathEqual(('*\'+$app)))) | Out-Null
      $script:flt=$script:cli.AddFilter($f)
      $script:rule=$script:cli.AddRule($script:flt.Id,(New-Object NetLimiter.Service.LimitRule([NetLimiter.Service.RuleDir]::Out,$bytes)))
      return
    }
    $done=$false
    try{ if($script:rule.PSObject.Properties['LimitSize']){ $script:rule.LimitSize=$bytes; $script:cli.UpdateRule($script:rule) | Out-Null; $done=$true } }catch{}
    if(-not $done){ $old=$script:rule; $script:rule=$script:cli.AddRule($script:flt.Id,(New-Object NetLimiter.Service.LimitRule([NetLimiter.Service.RuleDir]::Out,$bytes))); try{ $script:cli.RemoveRule($old) | Out-Null }catch{} }
  }catch{ $script:cli=$null; $script:flt=$null; $script:rule=$null; throw }
}
function Unset(){ QUnset; NLUnset }
try{
  $k='HKLM:\SYSTEM\CurrentControlSet\Services\Tcpip\QoS'
  if(-not (Test-Path $k)){ New-Item -Path $k -Force | Out-Null }
  $old=(Get-ItemProperty -Path $k -Name 'Do not use NLA' -ErrorAction SilentlyContinue).'Do not use NLA'
  if($old -ne '1'){ New-ItemProperty -Path $k -Name 'Do not use NLA' -Value '1' -PropertyType String -Force | Out-Null; $nla='set' } else { $nla='ok' }
}catch{ $nla='fail' }
try { NLConnect | Out-Null; Unset
  while($true){
    $c=$null; try{ $c=Get-Content -LiteralPath $Ctl -Raw -Encoding UTF8 | ConvertFrom-Json }catch{}
    $n=Now; $err=''
    if($c -and $c.ver -and [int]$c.ver -ne $HV){ break }
    $age= if($c){ $n-[double]$c.t } else { 9999 }
    if(-not $c -or $c.stop -or $age -gt 60 -or [int]$c.mbps -le 0){
      if($applied -ne 0){ Unset; $applied=0 }
      if(($c -and $c.stop) -or $age -gt 600){ break }
    } else {
      $m=[int]$c.mbps; $ap=[string]$c.app; $md= if($c.mode){ [string]$c.mode } else { 'nl' }
      if($md -ne $modeNow){ Unset; $applied=-1; $appNow=''; $modeNow=$md }
      if($m -ne $applied -or $ap -ne $appNow){
        try{
          if($md -eq 'nl'){ NLSet $m $ap }
          else {
            $bits=[int64]$m*1000000
            if((Get-NetQosPolicy -Name $name -PolicyStore ActiveStore -ErrorAction SilentlyContinue) -and $ap -eq $appNow){ Set-NetQosPolicy -Name $name -PolicyStore ActiveStore -ThrottleRateActionBitsPerSecond $bits -Confirm:$false -ErrorAction Stop | Out-Null }
            else { QUnset; New-NetQosPolicy -Name $name -PolicyStore ActiveStore -AppPathNameMatchCondition $ap -ThrottleRateActionBitsPerSecond $bits -ErrorAction Stop | Out-Null }
          }
          $applied=$m; $appNow=$ap
        }catch{ $err=$_.Exception.Message }
      }
    }
    $tick++
    if($cli -and $flt -and ($tick % 2 -eq 0)){
      try{
        $ld=$cli.CreateNodeLoader(); $ld.Filters.SelectAll(); $ld.Load()
        foreach($nd in $ld.Filters.Nodes){ if($nd.FilterId -eq $flt.InternalId){ $o=[double]$nd.Transferred.Out; if($prevOut -ge 0 -and $n -gt $prevT){ $chTx=[math]::Round(($o-$prevOut)*8/1000000/($n-$prevT),1) }; $prevOut=$o; $prevT=$n } }
      }catch{ $chTx=-1 }
    }
    try{ (@{t=$n;applied=$applied;pid=$PID;err=$err;hv=$HV;nla=$nla;mode=$modeNow;nl=[bool]$cli;nlerr=$nlerr;ch_tx=$chTx} | ConvertTo-Json -Compress) | Set-Content -LiteralPath $Stat -Encoding UTF8 }catch{}
    Start-Sleep -Milliseconds 1000
  }
} finally { Unset; try{ if($cli){ $cli.Dispose() } }catch{}; try{ (@{t=(Now);applied=0;pid=$PID;err='';exited=$true;hv=$HV;nla=$nla} | ConvertTo-Json -Compress) | Set-Content -LiteralPath $Stat -Encoding UTF8 }catch{} }
"""

    def _cul_helper_stat(self):
        try:
            j = json.loads(self._cul_path('cul_helper.json').read_text(encoding='utf-8-sig'))
            j['alive'] = (time.time() - float(j.get('t') or 0) < 8) and not j.get('exited'); j['old'] = j['alive'] and int(j.get('hv') or 1) != self.CUL_HV; return j
        except Exception: return {'alive': False}

    def _cul_launch(self):
        """啟動小幫手（跳一次 Windows 權限確認）. 已經在跑就不重開."""
        h_ = self._cul_helper_stat()
        if h_.get('alive') and not h_.get('old'): return {'ok': True, 'message': '小幫手已經在跑'}
        if h_.get('old'):                                                       # V0.8.27 舊版小幫手：請它退休，等一下再開新的
            self._cul_write_ctl(0, stop=True); time.sleep(2.5)
        if os.name != 'nt': return {'ok': False, 'message': '只支援 Windows'}
        st = self._cul_state()
        if time.time() - float(st.get('launch_t') or 0) < 20: return {'ok': False, 'message': '剛剛已經請 Windows 開啟，請在電腦上按「是」'}
        st['launch_t'] = time.time()
        try:
            d = Path(PACKAGE_ROOT) / 'tools'; d.mkdir(parents=True, exist_ok=True); ps = d / 'cul_helper.ps1'
            ps.write_bytes(b'\xef\xbb\xbf' + self._cul_helper_ps1().replace('\r\n', '\n').replace('\n', '\r\n').encode('utf-8'))
            self._cul_write_ctl(int(st.get('cur') or self._cul_cfg()['start_mbps']))
            args = f'-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{ps}" -Ctl "{self._cul_path("cul_ctl.json")}" -Stat "{self._cul_path("cul_helper.json")}"'
            import ctypes
            r = ctypes.windll.shell32.ShellExecuteW(None, 'runas', 'powershell.exe', args, None, 0)
            if int(r) <= 32: return {'ok': False, 'message': '沒有拿到系統管理員權限（在電腦上按了「否」？）：再按一次「開始」'}
            self._wd_log('🌐 Chrome 上傳限速：已請 Windows 啟動小幫手（系統管理員）')
            return {'ok': True, 'message': '已請 Windows 啟動小幫手（電腦上可能會跳出權限確認，請按「是」）'}
        except Exception as ex: return {'ok': False, 'message': f'小幫手開不起來：{ex}'}

    def _cul_write_ctl(self, mbps, stop):
        c = self._cul_cfg()
        try:
            p = self._cul_path('cul_ctl.json'); p.parent.mkdir(parents=True, exist_ok=True); t = p.with_suffix('.tmp')
            t.write_text(json.dumps({'mbps': int(mbps), 'app': c['app'], 't': time.time(), 'stop': bool(stop), 'ver': self.CUL_HV, 'mode': c.get('mode', 'nl')}), encoding='utf-8'); os.replace(t, p)
        except Exception: pass

    def _cul_tick(self):
        """每 2 秒（電腦效能那條背景執行緒）：看硬碟使用率 → 決定上限 → 寫給小幫手（很輕，不跑任何外部程式）."""
        c = self._cul_cfg(); st = self._cul_state()
        if not c['on']: return
        now = time.time()
        if now - float(st.get('tk') or 0) < 1.8: return
        st['tk'] = now
        d = (getattr(getattr(self, 'sysmon', None), 'data', {}) or {}); b = None
        if d.get('t') and now - float(d.get('t') or 0) < 30:
            b = next((float(v) for k, v in (d.get('disk_busy') or {}).items() if str(k).upper()[:2] == c['drive']), None)
        LN = self._cul_learned()                                                # V0.8.30 學習紀錄
        if not st.get('cur'):                                                   # 剛開始：直接用學到的安全速度（不用每次從頭爬）
            st['cur'] = int(min(c['max_mbps'], LN['safe'])) if LN.get('safe') else c['start_mbps']
            if LN.get('bad') and not st.get('ceil'): st['ceil'] = int(max(c['floor_mbps'], min(c['max_mbps'], LN['bad'] * 0.9)))
        cur = int(st.get('cur') or c['start_mbps']); why = ''
        ceil = int(st.get('ceil') or c['max_mbps'])                            # V0.8.26 學到的「安全上限」：上次塞住時速度的 8 成
        if b is None: why = f"讀不到 {c['drive']} 使用率，維持"
        elif b >= c['panic']:                                                   # 快塞住：直接降到最低，等它真的閒下來
            st['pn'] = st.get('pn', 0) + 1; st['lo'] = 0; st['hi'] = 0
            if st['pn'] >= 2 and not st.get('recover'):
                self._cul_stable_flush(st, now)
                lane = getattr(QApplication.instance(), '_tlm_hdd_lane', None)
                st['ev'] = {'t': round(now), 'rate': int(cur), 'busy': round(b), 'moving': bool(lane is not None and not getattr(lane, 'dead', False) and getattr(lane, 'cur', None)), 'ceil_before': int(ceil)}
                L_ = self._cul_learn(); L_['ev'].append(st['ev']); self._cul_learn_save(); LN = self._cul_learned()
                ceil = max(c['floor_mbps'], int(min(cur * 0.8, (LN['bad'] or cur) * 0.9))); st['ceil'] = ceil; st['ceil_t'] = now; st['recover'] = True
                why = f"{c['drive']} 快塞住（{b:.0f}%）→ 先降到 {c['floor_mbps']} Mbps 讓硬碟恢復；之後最多爬到 {ceil} Mbps"; cur = c['floor_mbps']
        elif b > c['high']:                                                     # 有點忙：降 3 成
            st['hi'] = st.get('hi', 0) + 1; st['lo'] = 0; st['pn'] = 0
            if st['hi'] >= 2 and not st.get('recover') and cur > c['floor_mbps']:
                cur = max(c['floor_mbps'], int(cur * 0.7)); st['hi'] = 0; ceil = min(ceil, max(c['floor_mbps'], int(cur / 0.7 * 0.9))); st['ceil'] = ceil; st['ceil_t'] = now
                why = f"{c['drive']} 有點忙（{b:.0f}%）→ 降到 {cur} Mbps"
        elif b < c['low']:
            st['hi'] = 0; st['pn'] = 0; st['lo'] = st.get('lo', 0) + 1
            if st.get('recover'):
                if st['lo'] >= 3:
                    st['recover'] = False; st['lo'] = 0; why = f"{c['drive']} 恢復了（{b:.0f}%）→ 開始慢慢往上加"
                    if st.get('ev'): st['ev']['rec_s'] = round(now - float(st['ev']['t'])); self._cul_learn_save(); st['ev'] = None
            elif st['lo'] >= 2:
                st['lo'] = 0
                if cur < ceil: cur = min(ceil, cur + c['step']); why = f"{c['drive']} 閒（{b:.0f}%）→ 加到 {cur} Mbps"
                else:                                                           # 安全上限穩定一段時間都沒忙：試著往上突破（越接近已知會塞的速度越小心）
                    near = bool(LN.get('bad') and ceil + c['step'] >= LN['bad'] * 0.9)
                    wait_s = 900 if near else 300; stp = max(1, c['step'] // 4) if near else c['step']
                    if ceil < c['max_mbps'] and now - float(st.get('ceil_t') or 0) > wait_s:
                        ceil = min(c['max_mbps'], ceil + stp); st['ceil'] = ceil; st['ceil_t'] = now; cur = ceil
                        why = f"穩定 {wait_s // 60} 分鐘 → 試著突破到 {cur} Mbps" + ('（接近上次會塞的速度，小步試）' if near else '')
        else: st['hi'] = 0; st['lo'] = 0; st['pn'] = 0
        cur = max(c['floor_mbps'], min(c['max_mbps'], cur))
        if b is not None and b <= c['high'] and not st.get('recover'):         # V0.8.30 穩定時段：速度沒變、硬碟沒忙
            if st.get('sb_rate') != cur: self._cul_stable_flush(st, now); st['sb_rate'] = cur; st['sb_t'] = now
        elif st.get('sb_rate'): self._cul_stable_flush(st, now)
        if why and why != st.get('last_why') and ('→' in why): st['log'].append((round(now), why))
        st['ceil'] = ceil
        st['last_why'] = why; st['cur'] = cur; st['busy'] = b
        tx_ = round(float(getattr(self, '_net_tx_rate', 0.0) or 0) * 8 / 1e6, 1)
        st['hist'].append((round(now), None if b is None else round(b), cur, tx_))
        hs_ = self._cul_helper_stat(); ap_ = int(hs_.get('applied') or 0) if hs_.get('alive') else 0     # V0.8.27 實際有沒有擋住：已經套用 X，整台上傳卻一直遠超過 X（20 秒）→ 警告
        ctx_ = hs_.get('ch_tx'); ctx_ = float(ctx_) if isinstance(ctx_, (int, float)) and ctx_ >= 0 else None     # V0.8.28 有 NetLimiter 量到的 Chrome 實際上傳就用它
        st['ch_tx'] = ctx_
        if ap_ > 0 and ((ctx_ is not None and ctx_ > ap_ * 1.25 + 8) or (ctx_ is None and tx_ > ap_ * 1.6 + 20)): st['leak'] = (st.get('leak') or 0) + 1
        else: st['leak'] = 0
        st['leak_on'] = st['leak'] >= 10
        self._cul_write_ctl(cur)
        h_ = self._cul_helper_stat()
        if st.get('auto_l') != self.CUL_HV and (not h_.get('alive') or h_.get('old')):   # 開著但小幫手沒在跑（電腦重開過）或是舊版：自動請一次
            st['auto_l'] = self.CUL_HV
            try: self._cul_launch()
            except Exception: pass

    def _cul_learn(self):
        L = self.__dict__.get('_cul_lc')
        if L is None:
            try: L = json.loads(self._cul_path('cul_learn.json').read_text(encoding='utf-8'))
            except Exception: L = {}
            if not isinstance(L, dict): L = {}
            L.setdefault('ev', []); L.setdefault('stable', []); self.__dict__['_cul_lc'] = L
        return L

    def _cul_learned(self):
        """從最近 14 天算：bad＝已知會塞的速度（最近幾次塞住時速度的偏低值，保守）、safe＝確定安全的速度（穩定 5 分鐘以上、比 bad 低的最高速度）."""
        L = self._cul_learn(); now = time.time(); c = self._cul_cfg()
        ev = [e for e in L['ev'] if now - float(e.get('t') or 0) < 14 * 86400 and e.get('rate')]
        st_ = [x for x in L['stable'] if now - float(x.get('t') or 0) < 14 * 86400 and x.get('rate') and float(x.get('dur') or 0) >= 300]
        bad = None
        if ev:
            rs = sorted(float(e['rate']) for e in ev[-12:]); bad = rs[int((len(rs) - 1) * 0.25)]   # 最近 12 次塞住時速度的第 25 百分位（保守）
        ok = [float(x['rate']) for x in st_ if bad is None or float(x['rate']) < bad]
        safe = max(ok) if ok else (int(bad * 0.7) if bad else None)
        return {'bad': None if bad is None else int(bad), 'safe': None if safe is None else int(max(c['floor_mbps'], safe)), 'n_ev': len(ev), 'n_stable': len(st_)}

    def _cul_stable_flush(self, st, now):
        """一段速度沒變、硬碟沒忙的時段結束：5 分鐘以上就記下來（同一個速度接在一起）."""
        r0 = st.get('sb_rate'); t0 = st.get('sb_t')
        if r0 and t0 and now - t0 >= 300:
            L = self._cul_learn(); last = L['stable'][-1] if L['stable'] else None
            if last and int(last.get('rate') or 0) == int(r0) and now - float(last.get('t') or 0) < 600: last['dur'] = round(float(last.get('dur') or 0) + (now - t0)); last['t'] = round(now)
            else: L['stable'].append({'t': round(now), 'rate': int(r0), 'dur': round(now - t0)})
            self._cul_learn_save()
        st['sb_rate'] = None; st['sb_t'] = None

    def _cul_ensure(self):
        """自己一條執行緒，每 2 秒一次（開著才做事；熱更新：新版本接手、舊的看 gen 換了就停）."""
        st = self._cul_state()
        with st['lock']:
            if st.get('running') and st.get('owner') is self: return
            gen = object(); st['gen'] = gen; st['running'] = True; st['owner'] = self
        def loop():
            try:
                while st.get('gen') is gen:
                    try: self._cul_tick()
                    except Exception: pass
                    time.sleep(2)
            finally:
                if st.get('gen') is gen: st['running'] = False
        threading.Thread(target=loop, name='TikLiveChromeUp', daemon=True).start()

    def _cul_info(self):
        c = self._cul_cfg(); st = self._cul_state(); h = self._cul_helper_stat()
        return {'ok': True, 'cfg': c, 'cur': st.get('cur'), 'busy': st.get('busy'), 'ceil': st.get('ceil'), 'leak': bool(st.get('leak_on')), 'ch_tx': st.get('ch_tx'), 'learn': dict(self._cul_learned(), ev=list(self._cul_learn()['ev'])[-12:], stable=sorted(self._cul_learn()['stable'], key=lambda x: -float(x.get('dur') or 0))[:6]), 'recover': bool(st.get('recover')), 'helper': h, 'log': list(st['log'])[-15:], 'hist': list(st['hist'])[-150:],
                'tx': round(float(getattr(self, '_net_tx_rate', 0.0) or 0) * 8 / 1e6, 1), 'policy': self.CUL_POLICY}

    def _snap_grab(self, loop, u, e, sid, ff):
        def fail(msg):
            n = loop.fails.get(u, 0) + 1; loop.fails[u] = n; loop.n_fail += 1; loop.err = f'@{u}：{msg}'
            if n == 3:
                try: self._anom('snapfail', 'warn', '只錄聲音的快照拍不到', f'@{u}：連續 {n} 次失敗（{msg}）', '直播網址可能過期或 TikTok 暫時擋下，下一場會重新拿網址；監控和錄音不受影響。不想拍可到 設定 → 錄音 把「只錄聲音的主播：快照間隔」設成 0。')
                except Exception: pass
        if not ff: fail('找不到 ffmpeg'); return
        info = getattr(getattr(e, 'client', None), 'room_info', None)
        q, url = pick_video_url(stream_variants(info), 'sd')
        if not url: fail('拿不到直播畫面網址'); return
        root = self._snap_ssd_root()
        try:
            root.mkdir(parents=True, exist_ok=True)
            if shutil.disk_usage(str(root)).free < 3 * 1024 ** 3: fail('C 槽剩不到 3 GB，先不拍'); return
            d = root / f'session_{int(sid)}_{self._lib_safe(u)}'; d.mkdir(exist_ok=True)
        except Exception as ex: fail(f'資料夾不能用（{ex}）'); return
        name = datetime.now().strftime('%Y%m%d_%H%M%S') + '.jpg'; tmp = d / (name + '.part')
        cmd = [ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-rw_timeout', '15000000', '-i', url, '-map', '0:v:0', '-frames:v', '1',
               '-threads', '1', '-q:v', '4', '-f', 'mjpeg', '-y', str(tmp)]
        kw = self._experiment_no_window_kwargs()
        if os.name == 'nt': kw['creationflags'] = kw.get('creationflags', 0) | 0x00004000          # BELOW_NORMAL：監控優先
        ok = False
        try:
            p = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=30, **kw)
            ok = p.returncode == 0 and tmp.exists() and tmp.stat().st_size > 1000
            if ok: os.replace(str(tmp), str(d / name))
        except Exception: ok = False
        if not ok:
            try: tmp.unlink()
            except Exception: pass
            fail('拍不到畫面（直播網址可能過期）'); return
        loop.fails[u] = 0; loop.n_ok += 1; loop.t_ok = time.time()
        try: self.__dict__.get('_snap_dc', {}).pop(int(sid), None)
        except Exception: pass

    def _snap_publish(self, loop):
        """Move ONE finished session folder (not live, nothing new for 5 min) from the SSD to the library, small files, slowly."""
        if time.time() - loop.pub_t < 60: return
        _tlm_no_errbox()                                                         # V1.1.70 這條執行緒也不跳「毀損檔案」視窗
        loop.pub_t = time.time(); root = self._snap_ssd_root()
        if not root.exists(): return
        lane = getattr(QApplication.instance(), '_tlm_hdd_lane', None)
        if lane is not None and getattr(lane, 'cur', None): return                  # 影片庫硬碟正在搬大檔：快照晚點再搬
        busy = self._busy_session_ids()
        for d in sorted(root.iterdir(), key=lambda d: [int(t_) if t_.isdigit() else t_ for t_ in re.split(r'(\d+)', d.name)]):   # V1.4.97 場次 10000 以後也照數字排（不會排到 9999 前面）
            m = re.match(r'^session_(\d+)_', d.name)
            if not m or not d.is_dir(): continue
            sid = int(m.group(1))
            if sid in busy: continue
            files = [f for f in d.iterdir() if f.is_file()]
            if files and time.time() - max(f.stat().st_mtime for f in files) < 300: continue
            for f in files:
                if f.name.endswith('.part'):
                    try: f.unlink()
                    except Exception: pass
            jpg = sorted(f for f in files if self._SNAP_RE.match(f.name))
            if not jpg:
                try: d.rmdir()
                except Exception: pass
                continue
            r = self._web_db('SELECT username,started_at FROM sessions WHERE id=?', (sid,))
            u = str(r[0][0] or '') if r else ''; nick = self.streamer_names.get(u, u) or u or 'session'
            try: st = datetime.fromisoformat(str(r[0][1])).strftime('%Y%m%d_%H%M%S')
            except Exception: st = jpg[0].name[:15]
            base_ = self._snap_lib_root() / f'{self._lib_safe(nick)}_{st}_#{sid:05d}'; tgt = None
            for k_ in range(1, 10):                                             # V1.1.70 原本的資料夾壞了（讀不了）→ 記下來、改放 _2、_3…，不會每分鐘重試
                c_ = base_ if k_ == 1 else base_.with_name(f'{base_.name}_{k_}')
                if self._badp_is(c_): continue
                try: c_.mkdir(parents=True, exist_ok=True); tgt = c_; break
                except OSError as e: self._badp_add(c_, e)
            if tgt is None: loop.pub_t = time.time() + 3600; return
            for f in jpg:
                if loop.dead: return
                try: _calm_move(self, f, tgt / f.name); time.sleep(0.03)
                except OSError as e:
                    if not f.exists(): continue
                    self._badp_add(tgt, e); loop.pub_t = time.time() + 30; return  # 下一輪改放新的資料夾
            try: d.rmdir()
            except Exception: pass
            self.__dict__.get('_snap_dc', {}).pop(sid, None)
            self._wd_log(f'快照：#{sid:05d} {nick} 的 {len(jpg)} 張搬到 {tgt}')
            return

    def _nvt_load(self):
        c = self.__dict__.get('_nvt_c')
        if c is not None: return c
        try: d = json.loads(self._nvt_path().read_text(encoding='utf-8')); d = d if isinstance(d, dict) else {}
        except Exception: d = _json_rescue(self._nvt_path()); d = d if isinstance(d, dict) else {}   # TK_V1.0.17
        c = {}
        for k, v in d.items():
            try: c[int(k)] = dict(v)
            except Exception: pass
        self._nvt_c = c; return c

    def _nvt_save(self):
        lk = self.__dict__.setdefault('_nvt_lk', threading.Lock())
        with lk:
            try:
                p = self._nvt_path(); p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp')
                tp.write_text(json.dumps({str(k): v for k, v in self._nvt_load().items()}, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)
            except Exception: pass
        self.__dict__.pop('_dhb_c', None)

    def _nvt_info(self, sid):
        e = self._nvt_load().get(int(sid))
        if not e: return {'ok': True, 'on': False}
        left = e['t'] + self.NV_KEEP_DAYS * 86400 - time.time()
        return {'ok': True, 'on': True, 'keep': int(e.get('keep') or 0), 'left': round(left / 86400, 2), 'days': self.NV_KEEP_DAYS, 'has': bool((self._vb_index() or {}).get(int(sid)))}

    def _nvt_keep(self, sid, keep):
        D = self._nvt_load(); e = D.get(int(sid))
        if not e: return {'ok': False, 'message': '這場不是暫存的'}
        e['keep'] = 1 if keep else 0
        if not keep: e['t'] = max(e['t'], time.time() - (self.NV_KEEP_DAYS - 1) * 86400)    # 取消留下：至少再給 1 天
        self._nvt_save(); r = self._nvt_info(sid); r['message'] = '📌 已留下，這場的 MP4 不會自動刪' if keep else f'已取消留下，約 {max(0, r["left"]):.1f} 天後自動刪'; return r

    def _nvt_extend(self, sid, days):
        """TK_V1.0.06 只錄聲音暫存：再多留幾天（最多留到 30 天後）."""
        D = self._nvt_load(); e = D.get(int(sid))
        if not e: return {'ok': False, 'message': '這場不是暫存的'}
        try: days = max(1, min(14, float(days)))
        except Exception: days = 2
        cap = time.time() + 30 * 86400 - self.NV_KEEP_DAYS * 86400
        e['t'] = min(cap, max(e['t'], time.time() - self.NV_KEEP_DAYS * 86400) + days * 86400); e['ext'] = int(e.get('ext') or 0) + 1
        self._nvt_save(); r = self._nvt_info(sid); r['message'] = f'⏳ 多留 {days:g} 天：約 {max(0, r["left"]):.1f} 天後才自動刪'; return r

    def _nvt_thumbs_drop(self, sid):
        """刪這場的預覽圖（每 10 秒／2 秒那些，_thumbs\\<sid>_…）；背景做."""
        def run(sid=int(sid)):
            n = 0
            try:
                root = self._edit_roots()[0] / '_thumbs'
                with os.scandir(root) as it:
                    for e in it:
                        if e.is_dir() and e.name.startswith(f'{sid}_'): shutil.rmtree(e.path, ignore_errors=True); n += 1
            except Exception: pass
            try: self._wd_log(f'只錄聲音暫存到期：#{sid:05d} 刪預覽圖 {n} 個資料夾（截圖留著）')
            except Exception: pass
        threading.Thread(target=run, name='TikLiveNvThumbDrop', daemon=True).start()

    def _nvt_bytes(self):
        """各槽「暫存（還沒留下、還沒刪）」的 MP4 bytes."""
        out = {}
        try:
            vb = self._vb_index() or {}
            for sid, e in self._nvt_load().items():
                if e.get('keep'): continue
                for f in vb.get(sid) or []:
                    try: d_ = (Path(f).drive or '').upper(); out[d_] = out.get(d_, 0) + Path(f).stat().st_size
                    except Exception: pass
        except Exception: pass
        return out

    def _nvt_tick(self):
        """閒置時每 30 分鐘看一次：到期、沒留下的 → 用一般的刪 MP4（收藏、剪輯中、上傳中、截圖不夠的都會自己跳過），一次一場."""
        if time.time() - self.__dict__.get('_nvt_t', 0) < 1800 or getattr(self, '_handoff', False): return
        self._nvt_t = time.time(); D = self._nvt_load()
        if not D: return
        try:
            if self._busy_guard()[0] or self._purge_state().get('running'): self._nvt_t = time.time() - 1500; return
        except Exception: pass
        vb = self._vb_index(fresh=True) or {}; ch = False; now = time.time(); busy = self._busy_session_ids(); gs_ = self._g_sids()
        for sid in sorted(D, key=lambda k: D[k].get('t', 0)):
            e = D[sid]
            if not vb.get(sid):
                if now - e.get('t', 0) > 3600:
                    if e.get('try'): self._nvt_thumbs_drop(sid)                     # TK_V0.9.81 到期刪掉的：預覽圖也刪（截圖 60／120 張留著）
                    D.pop(sid, None); ch = True                                     # MP4 已經不在了：拿掉
                continue
            if not e.get('keep'):                                                   # TK_V0.9.81 你在檔案總管標了 +1 待剪輯／+2 保存＝看過、要留：自動留下
                try:
                    n_ = (self._snote_all() or {}).get(str(sid)) or {}
                    if isinstance(n_, dict) and n_.get('lv') is not None and int(n_['lv']) >= 1: e['keep'] = 1; e['why'] = 'graded'; ch = True; continue
                except Exception: pass
            if e.get('keep') or now - e.get('t', 0) < self.NV_KEEP_DAYS * 86400 or sid in busy: continue
            if sid in gs_ and not self._yt_g_done(sid): continue                  # TK_V1.0.92 G 級：YouTube 還沒傳好就不刪（傳好後照「上傳好後移到暫放」）
            if now - e.get('try', 0) < 6 * 3600: continue
            e['try'] = now; ch = True
            try:
                r = self.delete_videos(e.get('u') or '', sid, only_mp4=True, why='nv_tmp')
                self._wd_log(f'只錄聲音暫存到期：#{sid:05d} @{e.get("u")} 刪 MP4 → {r.get("message") or ("開始刪" if r.get("ok") else "沒刪")}')
            except Exception as ex: self._wd_log(f'只錄聲音暫存到期：#{sid:05d} 刪除失敗 {ex}')
            break                                                               # 一次一場
        if ch: self._nvt_save()

    def _mos_start(self, d):
        """TK_V0.9.65 一次可以要 MP4＋GIF；同一個排版已經做過「一樣大或更大」的 MP4 → 直接從那支縮小／轉 GIF（不重抓每一格）；要更大才重抓."""
        import hashlib
        try:
            sid = int(d.get('sid') or 0); C = max(1, min(40, int(d.get('C')))); R = max(1, min(60, int(d.get('R'))))
            ts = [round(float(x), 1) for x in (d.get('ts') or [])][:C * R]; dur = max(1.0, min(15.0, float(d.get('dur') or 5)))
            fmts = [f for f in (d.get('fmts') or [d.get('fmt') or 'mp4']) if f in ('mp4', 'gif')] or ['mp4']
            long_ = max(320, min(3840, int(d.get('long') or 1280)))
            ratio = round(max(0.2, min(5.0, float(d.get('ratio') or 1.78))), 4); gap = round(max(-0.9, min(0.5, float(d.get('gap') or 0))), 4); fy = round(max(-50.0, min(50.0, float(d.get('fy') or 0))), 2)
            ordr = [int(x) for x in (d.get('ord') or [])] or list(range(len(ts)))
            spd = int(d.get('spd') or 1); spd = spd if spd in (1, 2, 4, 8) else 1      # TK_V0.9.65 加速：每格播 dur 秒、內容是 dur×spd 秒的實際畫面
            aud = 1 if d.get('aud') else 0                                          # TK_V0.9.71 聲音：每格的聲音全部疊在一起
            cap = 1 if d.get('cap') else 0                                          # TK_V1.0.75 GIF 不超過 19.9 MB（LINE 上限 20 MB）
        except Exception as ex: return {'ok': False, 'message': f'參數不對：{ex}'}
        if not sid or not ts: return {'ok': False, 'message': '沒有截圖'}
        key = hashlib.md5(json.dumps([sid, C, R, ts, dur, ratio, gap, fy, ordr] + ([spd] if spd > 1 else []) + (['aud'] if aud else [])).encode('utf-8')).hexdigest()[:16]
        W, H, cw, ch, gp = self._mos_geom(C, R, ratio, gap, long_)
        src = None
        for e in sorted((e for e in self._mos_idx() if e.get('key') == key and e.get('fmt') == 'mp4' and int(e.get('w') or 0) >= W), key=lambda e: int(e.get('w') or 0)):
            if (self._mos_dir() / str(e.get('file') or '')).is_file(): src = e; break
        if src is None and not self._hist_ranges(sid): return {'ok': False, 'message': '這場已經沒有影片（MP4 刪了），而且沒有做過更大的同排版動圖可以縮，沒辦法做'}
        S = self._mos_state()
        job = {'id': f'{sid}_{int(time.time() * 1000) % 10 ** 10}', 'sid': sid, 'key': key, 'C': C, 'R': R, 'ts': ts, 'dur': dur, 'fmts': fmts, 'long': long_, 'ratio': ratio, 'gap': gap, 'fy': fy, 'ord': ordr, 'spd': spd, 'cap': cap, 'aud': aud,
               'w': W, 'h': H, 'cw': cw, 'ch': ch, 'gp': gp, 'src': (src or {}).get('file'), 'state': 'wait', 'msg': '排隊中', 'done': 0, 'total': 1 if src else len(ts), 'files': [], 't': time.time()}
        S['q'].append(job)
        if not S['running']: S['running'] = True; threading.Thread(target=self._mos_worker, name='TikLiveMosaic', daemon=True).start()
        how = f'從做過的 {src.get("w")}×{src.get("h")} 直接縮（不用重抓，很快）' if src else f'每一格重抓 {len(ts)} 段影片'
        return {'ok': True, 'id': job['id'], 'message': f'開始做 {W}×{H}、每格 {dur:g} 秒' + (f'（×{spd} 加速＝{dur * spd:g} 秒的畫面）' if spd > 1 else '') + f' 的 {"＋".join(f.upper() for f in fmts)}' + ('（有聲音）' if aud and 'mp4' in fmts else '') + f'：{how}'}

    def _mos_info(self, sid):
        S = self._mos_state(); pick = lambda j: {k: j.get(k) for k in ('id', 'sid', 'state', 'msg', 'done', 'total', 'fmts', 'files', 'C', 'R', 'dur', 'spd', 'w', 'h', 'src', 't')}
        L = ([S['cur']] if S.get('cur') else []) + list(S['q']) + list(reversed(S['done'][-30:]))
        out = [pick(j) for j in L if not sid or int(j.get('sid') or 0) == int(sid)]
        seen = {f.get('file') for j in out for f in (j.get('files') or [])}
        old = [e for e in reversed(self._mos_idx()) if (not sid or int(e.get('sid') or 0) == int(sid)) and e.get('file') not in seen and not e.get('hidden') and (self._mos_dir() / str(e.get('file') or '')).is_file()][:20]   # 以前做好的（重開程式後也看得到）
        return {'ok': True, 'jobs': out, 'old': old}

    def _mos_worker(self):
        S = self._mos_state()
        try:
            while S['q'] and not getattr(self, '_handoff', False):
                J = S['q'].pop(0); S['cur'] = J
                try: self._mos_run(J)
                except Exception as ex: J.update(state='fail', msg=f'失敗：{ex}')
                S['cur'] = None; S['done'].append(J); S['done'] = S['done'][-40:]
        finally: S['running'] = False; S['cur'] = None

    def _mos_proc(self, cmd, to):
        pr = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, **_no_window_kwargs(idle=True))
        try: _kill_job_add(pr)
        except Exception: pass
        try: _o, er = pr.communicate(timeout=to)
        except subprocess.TimeoutExpired: pr.kill(); _o, er = pr.communicate(); return -9, b'timeout'
        return pr.returncode, er or b''

    def _mos_derive(self, ff, J, srcp, fmt, base, W, H, hidden):
        """從一支已經拼好的 MP4 縮成 W×H 的 MP4 或 GIF（不重抓每一格）."""
        dst = self._mos_dir() / (base + '.' + fmt); part = Path(str(dst) + '.part.' + fmt)
        if fmt == 'gif':
            # TK_V1.0.75 顏色：原本 palettegen stats_mode=diff 只挑「有在動」的顏色 → 口紅、衣服這種不動的紅色被丟掉變灰；改 full＋256 色＋sierra 抖色
            # 打勾「LINE 上限」→ 超過 19.9 MB 就自動降（先降每秒張數、再降顏色、再縮小），直到放得下
            cap = int(19.9 * 1024 * 1024) if J.get('cap') else 0
            steps = [(12, 256, 1.0), (10, 256, 1.0), (10, 256, 0.9), (8, 256, 0.85), (8, 256, 0.75), (6, 256, 0.65), (6, 256, 0.55), (5, 256, 0.45), (4, 256, 0.38), (4, 256, 0.3)] if cap else [(12, 256, 1.0)]   # TK_V1.0.76 顏色永遠 256 色（不再為了大小砍顏色），只降每秒張數和尺寸
            S0 = 0
            for i_, (fps_, nc_, sc_) in enumerate(steps):
                if S0 and i_ < len(steps) - 1 and S0 * (fps_ / 12) * sc_ * sc_ > cap * 1.08: continue   # 估一下還是太大的就直接跳過（少轉幾次）
                W2 = max(64, int(W * sc_) // 2 * 2); H2 = max(64, int(H * sc_) // 2 * 2)
                vf = f'fps={fps_},scale={W2}:{H2}:flags=lanczos,split[g1][g2];[g1]' + self._gif_red_pal(W2, fps_, nc_) + '[pl];[g2][pl]paletteuse=dither=sierra2_4a:diff_mode=rectangle'
                if cap: J['msg'] = f'轉成 GIF（LINE 上限 19.9 MB，第 {i_ + 1} 次：{W2}×{H2}、每秒 {fps_} 張，顏色不減）…'
                rc, er = self._mos_proc([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-i', str(srcp), '-filter_complex', vf, '-an', '-loop', '0', str(part)], 3600)
                if rc != 0 or not part.exists(): break
                if not cap or part.stat().st_size <= cap: W, H = W2, H2; break
                if not S0: S0 = part.stat().st_size
                self._mos_wait_idle(J)
            else:
                if cap and part.exists() and part.stat().st_size > cap:
                    try: part.unlink()
                    except Exception: pass
                    raise RuntimeError('GIF 怎麼縮都超過 19.9 MB（格子太多或秒數太長）：請少一點格子、或每格秒數短一點')
        else:
            rc, er = self._mos_proc([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-i', str(srcp), '-vf', f'scale={W}:{H}:flags=lanczos,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-movflags', '+faststart'] + (['-c:a', 'copy'] if J.get('aud') else ['-an']) + [str(part)], 3600)
        if rc != 0 or not part.exists() or part.stat().st_size < 1000: raise RuntimeError(f'{fmt.upper()} 轉不出來：' + er.decode('utf-8', 'ignore')[-200:])
        os.replace(str(part), str(dst)); return self._mos_done_file(J, dst, fmt, W, H, hidden)

    def _mos_done_file(self, J, dst, fmt, W, H, hidden):
        e = {'key': J['key'], 'sid': J['sid'], 'file': dst.name, 'fmt': fmt, 'w': W, 'h': H, 'size': dst.stat().st_size, 'C': J['C'], 'R': J['R'], 'dur': J['dur'], 'spd': J.get('spd', 1), 't': time.time(), 'hidden': bool(hidden)}
        self._mos_idx_add(e)
        if not hidden: J['files'].append({'file': dst.name, 'fmt': fmt, 'size': e['size'], 'w': W, 'h': H})
        return dst

    def _mos_run(self, J):
        ff = self._experiment_ffmpeg()
        if not ff: raise RuntimeError('找不到 ffmpeg')
        sid = J['sid']; C, R, n = J['C'], J['R'], len(J['ts']); W, H, cw, ch, gp = J['w'], J['h'], J['cw'], J['ch'], J['gp']; fps = 24
        sp = int(J.get('spd') or 1); stamp = time.strftime('%Y%m%d_%H%M%S'); base = f'#{sid:05d}_動態拼貼_{R}x{C}_{J["dur"]:g}秒' + (f'_x{sp}' if sp > 1 else '') + f'_{W}x{H}_{stamp}'
        J['state'] = 'run'
        if J.get('src'):                                                        # 同排版做過更大的：直接縮
            srcp = self._mos_dir() / J['src']
            for f in J['fmts']:
                self._mos_wait_idle(J); J['msg'] = f'從 {J["src"]} 縮成 {W}×{H} 的 {f.upper()}…'; self._mos_derive(ff, J, srcp, f, base, W, H)
            J['done'] = J['total']; J.update(state='done', msg=f'完成：{W}×{H}、{J["dur"]:g} 秒（從做過的縮，沒有重抓）'); return
        rng = self._hist_ranges(sid); files = {p.name: p for p in self._edit_src_files(sid)}
        tmp = Path(PACKAGE_ROOT) / '_DB_SSD' / 'mos_tmp' / J['id']; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True, exist_ok=True)
        fyf = (50.0 - J['fy']) / 100.0; blank = lambda out: [ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-f', 'lavfi', '-i', f'color=c=black:s={cw}x{ch}:r={fps}:d={J["dur"]}', '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', str(out)]
        try:
            for i, L in enumerate(J['ts']):
                if getattr(self, '_handoff', False) or getattr(QApplication.instance(), '_tlm_closing', False): raise RuntimeError('程式關閉')
                self._mos_wait_idle(J); J['msg'] = f'取第 {i + 1}/{n} 格的影片'
                seg = next((x for x in rng if x[0] - 0.5 <= L < x[1]), None) or (min(rng, key=lambda x: min(abs(L - x[0]), abs(L - x[1]))) if rng else None)
                f = files.get(seg[2]) if seg else None; out = tmp / f'c{i:03d}.mp4'
                if f is None or not Path(f).exists(): rc, er = self._mos_proc(blank(out), 60)
                else:
                    pos = max(0.0, L - seg[0] + seg[3])
                    vf = (f"setpts=PTS/{sp}," if sp > 1 else '') + f"fps={fps},scale={cw}:{ch}:force_original_aspect_ratio=increase,crop={cw}:{ch}:(iw-{cw})/2:(ih-{ch})*{fyf:.4f},setsar=1,tpad=stop_mode=clone:stop_duration={J['dur']}"
                    rc, er = self._mos_proc([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-hwaccel', 'auto', '-ss', f'{pos:.2f}', '-i', str(f), '-t', f'{J["dur"] * sp:.2f}', '-an', '-sn', '-vf', vf,
                                             '-t', f'{J["dur"]:.2f}', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', str(out)], 300)
                    if rc != 0 or not out.exists(): self._mos_proc(blank(out), 60)
                if J.get('aud'):                                                    # TK_V0.9.71 這格的聲音另外抽（只解聲音，很輕）；沒聲音／抽不出來 → 補靜音
                    ao = tmp / f'a{i:03d}.m4a'; rc = -1
                    if f is not None and Path(f).exists():
                        af = ','.join(['atempo=2.0'] * {1: 0, 2: 1, 4: 2, 8: 3}[sp] + ['aresample=48000', f'apad=whole_dur={J["dur"]:.2f}']) if sp > 1 else f'aresample=48000,apad=whole_dur={J["dur"]:.2f}'
                        rc, er = self._mos_proc([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-ss', f'{max(0.0, L - seg[0] + seg[3]):.2f}', '-i', str(f), '-t', f'{J["dur"] * sp:.2f}', '-map', '0:a:0', '-vn', '-sn', '-af', af,
                                                 '-t', f'{J["dur"]:.2f}', '-ac', '2', '-c:a', 'aac', '-b:a', '128k', str(ao)], 120)
                    if rc != 0 or not ao.exists() or ao.stat().st_size < 200:
                        self._mos_proc([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-t', f'{J["dur"]:.2f}', '-c:a', 'aac', '-b:a', '64k', str(ao)], 60)
                J['done'] = i + 1
            self._mos_wait_idle(J); J['msg'] = f'拼成 {W}×{H}…'
            ins = ['-f', 'lavfi', '-i', f'color=c=black:s={W}x{H}:r={fps}:d={J["dur"]}']
            for i in range(n): ins += ['-i', str(tmp / f'c{i:03d}.mp4')]
            fl = []; last = '0:v'
            for j_, i in enumerate([o for o in J['ord'] if 0 <= o < n] or list(range(n))):
                x = (i % C) * (cw + gp); y = (i // C) * (ch + gp); tag = f'o{j_}'
                fl.append(f'[{last}][{i + 1}:v]overlay={x}:{y}:eof_action=repeat[{tag}]'); last = tag
            fl.append(f'[{last}]format=yuv420p[vo]'); amap = []
            if J.get('aud'):                                                        # 全部格子的聲音疊在一起（不平均壓小聲，最後用限幅器防爆音）
                ok_a = [i for i in range(n) if (tmp / f'a{i:03d}.m4a').exists()]
                for j_, i in enumerate(ok_a): ins += ['-i', str(tmp / f'a{i:03d}.m4a')]
                if ok_a:
                    fl.append(''.join(f'[{n + 1 + j_}:a]' for j_ in range(len(ok_a))) + f'amix=inputs={len(ok_a)}:duration=longest:dropout_transition=0,volume={len(ok_a)},alimiter=limit=0.89[ao]')
                    amap = ['-map', '[ao]', '-c:a', 'aac', '-b:a', '192k']
            dst = self._mos_dir() / (base + '.mp4'); part = Path(str(dst) + '.part.mp4'); enc = 'libx264'
            try: enc = self._video_encoder(ff) or 'libx264'
            except Exception: pass
            rc, er = -1, b''
            for e_ in ([enc, 'libx264'] if enc != 'libx264' else ['libx264']):
                ex_ = ['-c:v', e_] + (['-preset', 'veryfast', '-crf', '18'] if e_ == 'libx264' else ['-b:v', '16M'])
                rc, er = self._mos_proc([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y'] + ins + ['-filter_complex', ';'.join(fl), '-map', '[vo]'] + amap + ['-t', f'{J["dur"]:.2f}'] + ex_ + ['-movflags', '+faststart', str(part)], 3600)
                if rc == 0: break
            if rc != 0 or not part.exists() or part.stat().st_size < 1000: raise RuntimeError('拼不起來：' + er.decode('utf-8', 'ignore')[-200:])
            os.replace(str(part), str(dst))
            self._mos_done_file(J, dst, 'mp4', W, H, hidden='mp4' not in J['fmts'])     # 只要 GIF：MP4 也留著（之後要更小的直接縮），只是不列出來
            if 'gif' in J['fmts']: self._mos_wait_idle(J); J['msg'] = '轉成 GIF…'; self._mos_derive(ff, J, dst, 'gif', base, W, H)
            J.update(state='done', msg=f'完成：{W}×{H}、{J["dur"]:g} 秒' + ('、有聲音' if J.get('aud') else ''))
            try: self._wd_log(f'🎞 動態拼貼：#{sid:05d} {base}（{"＋".join(J["fmts"])}）')
            except Exception: pass
        finally: shutil.rmtree(tmp, ignore_errors=True)

    def _anom_store(self):
        app = QApplication.instance(); st = getattr(app, '_tlm_anom', None) if app is not None else None
        if st is None:
            st = {'ev': [], 'sizes': {}, 'rss': [], 'stall_seen': 0, 'started': time.time()}
            try:
                for ln in (LOG_DIR / 'anomaly_log.jsonl').read_text(encoding='utf-8').splitlines()[-300:]:
                    try: st['ev'].append(json.loads(ln))
                    except Exception: pass
            except Exception: pass
            try: setattr(app, '_tlm_anom', st)
            except Exception: pass
        return st

    def _anom(self, key, level, title, detail, tip):
        """Record one event. The same problem within 30 minutes only updates the existing line (時間、次數)."""
        st = self._anom_store(); now = time.time()
        for e in reversed(st['ev'][-60:]):
            if e.get('key') == key and now - e.get('last', 0) < 1800:
                e.update(last=now, n=e.get('n', 1) + 1, detail=detail, level='bad' if 'bad' in (level, e.get('level')) else level); return
        e = {'t': now, 'last': now, 'n': 1, 'key': key, 'level': level, 'title': title, 'detail': detail, 'tip': tip}
        st['ev'] = (st['ev'] + [e])[-300:]
        try:
            with open(LOG_DIR / 'anomaly_log.jsonl', 'a', encoding='utf-8') as fh: fh.write(json.dumps(e, ensure_ascii=False) + '\n')
            with open(LOG_DIR / 'update_log.txt', 'a', encoding='utf-8') as fh: fh.write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] ⚠ 資源異常：{title}｜{detail}\n')
        except Exception: pass

    def _anom_tick(self):
        if self._hlp_role() and not self.__dict__.get('_hlp_dlg'):              # V1.3.96 幫手版：開精簡小視窗
            try: self._hlp_role_ui()
            except Exception: pass
        try: self._sb_start()                                                   # V1.4.67 共用效能上限（跟 SortCut）
        except Exception: pass
        try: self._wel_side_btn()                                               # V1.4.51 🧰 小工具（熱更新後不用重開就有）
        except Exception: pass
        try: self._kvm_tick()                                                   # V1.3.97 🖱 無邊界滑鼠：幫手上線就接好
        except Exception: pass
        try: self._hlp_awake_tick()                                             # V1.3.98 幫手版：忙的時候不讓它睡
        except Exception: pass
        try: self._hlp_lane_tick()                                              # V1.4.03 幫手醒著 → 開幫手的轉字幕線／精華線（兩台同時做）
        except Exception: pass
        try: _side_module('askai').tick(self)                                  # V1.6.76 🗨 問答的模型：兩台都裝好
        except Exception: pass
        try: _side_module('cuse').tick(self)                                   # V1.6.66 💽 C 槽都是什麼在佔
        except Exception: pass
        try: _side_module('hconv').tick(self)                                   # V1.6.63 🆘 C 槽快滿：叫 3060 來幫忙轉檔
        except Exception: pass
        try: _side_module('hlp2').tick(self)                                    # V1.5.46 🤝🤝 第二台幫手（4080）
        except Exception: pass
        try: _side_module('sched').tick(self)                                   # V1.5.52 🚦 效能調度中心（1060 當中央；每台都回報）
        except Exception: pass
        try: _side_module('vecs').tick(self)                                    # V1.5.69 🔍 搜尋資料：補以前欠的、傳給 3060
        except Exception: pass
        try: _side_module('pzlive').tick(self)                                  # V1.5.73 ⏸ 封存的主播有沒有在開播（只看、不錄）
        except Exception: pass
        try: self._buddy_tick()                                                 # V1.4.05 幫手版跟 ComfyRemote 互相守護（buddy/1）
        except Exception: pass
        try: self._logup_tick()                                                 # V1.2.12 每天凌晨自動上傳 LOG
        except Exception: pass
        try: self._bg_takeover_tick()                                           # V1.2.55 熱更新留下的舊版常駐迴圈交給新版
        except Exception: pass
        try: self._gc_guard()                                                   # V1.2.56 Python 整理記憶體一次卡太久 → 冷凍舊物件
        except Exception: pass
        try: self._upd_stale_tick()                                             # V1.2.57 UPDATE 資料夾裡比現在舊的更新包移走（重開才不會退回舊版）
        except Exception: pass
        try: self._repeat_tick()                                                # V1.2.64 同一個失敗一小時重複幾百次 → 畫面上的資源異常提醒
        except Exception: pass
        try: self._clipaf_tick()                                                # V1.2.72 下播後自動剪禮物片段（預設關）
        except Exception: pass
        try: self._jh_tick()                                                    # V1.2.80 🎬 精華（S 手機禮物／A 開頭跳舞）
        except Exception: pass
        try: self._prf_tick()                                                   # V1.3.07 🪪 主播資料（字幕＋留言）；V1.3.38 改名
        except Exception: pass
        try: self._ssd_heal_tick()                                              # V1.2.20 SSD 轉好沒排隊的放回排隊
        except Exception: pass
        try: self._pub_hold_tick()                                              # V1.4.29 💾 C 槽到 80% 才搬
        except Exception: pass
        try: self._health_tick()
        except Exception: self._ui_error('health tick')
        try: self._netfix_queue()                                               # V0.7.42.025 只處理你按的「重建連線」排隊（之前這裡誤呼叫每 2 秒的流量 tick）
        except Exception: self._ui_error('net rebuild queue')
        try: self._dbmove_tick()                         # V0.6.40 資料庫放 C 槽 SSD
        except Exception: self._ui_error('db move tick')
        try: self._cg_tick()                             # V0.6.47 連線管控
        except Exception: self._ui_error('conn gov tick')
        if not getattr(self, '_orphans_checked', False):
            self._orphans_checked = True
            try: self._orphan_cleanup()
            except Exception: self._ui_error('orphan cleanup')
        # V0.6.26 連線相關的自動調整（卡住重連、分層檢查、被擋放慢、卡住交易重開）全部停用，回到 V0.6.22 的連線方式
        try: self._retry_restore()
        except Exception: self._ui_error('retry restore')
        """Every 60 s on the window thread. Only cheap checks: numbers already collected + a few file sizes."""
        try:
            now = time.time(); st = self._anom_store(); pf = _PerfInfo.get(); H = [h for h in list(pf.hist) if now - h.get('t', 0) <= 300]
            sm = getattr(self, 'sysmon', None); d = sm.data if sm else {}
            def avg(vals):
                v = [x for x in vals if isinstance(x, (int, float))]
                return (sum(v) / len(v), len(v)) if v else (None, 0)
            c, n = avg([h.get('cpu') for h in H])
            if c is not None and n >= 60 and c >= 90: self._anom('cpu', 'bad' if c >= 97 else 'warn', 'CPU 持續滿載', f'最近 5 分鐘 CPU 平均 {c:.0f}%', '可能是轉檔或太多路錄影同時進行；可先暫停「FLV 待處理」或開「回放加速」。')
            r, n = avg([h.get('ram') for h in H])
            if r is not None and n >= 60 and r >= 90 and now - float(self.__dict__.get('_trim_t') or 0) > 1800:   # V1.2.44 記憶體快滿：先把自己可以重算的快取放掉（30 分鐘最多一次）
                self._trim_t = now
                try: self._mem_trim(f'最近 5 分鐘記憶體平均 {r:.0f}%')
                except Exception: pass
            if r is not None and n >= 60 and r >= 92: self._anom('ram', 'bad', '記憶體快用完', f'最近 5 分鐘記憶體平均 {r:.0f}%', '關掉不用的程式；若一直往上漲，請重開 TikLive Monitor 並把這段時間的 LOG 給 Claude。')
            try:                                                                # V1.2.45 只看 TikLive 自己用到的硬碟（11/27：U:、V: 忙碌 97% 的提醒跟 TikLive 無關，也沒辦法處理）
                mine_ = {(Path(str(x)).drive or '').upper().rstrip('\\') for x in (self.video_root(), PACKAGE_ROOT, DB_PATH, self._ssd_root() or '') if x}
                mine_.discard('')
            except Exception: mine_ = set()
            for L in sorted({k for h in H for k in (h.get('busy') or {})}):
                if mine_ and str(L).upper().rstrip('\\') not in mine_: continue
                b, n = avg([(h.get('busy') or {}).get(L) for h in H])
                if b is not None and n >= 60 and b >= 95: self._anom('disk_busy:' + L, 'bad' if b >= 99 else 'warn', f'{L} 硬碟持續 100% 忙碌', f'最近 5 分鐘 {L} 平均忙碌 {b:.0f}%', '主程式可能會卡頓；看「轉檔排隊」或「影片庫重整」是不是正在大量搬檔，可以先按暫停。')
            try:
                tp = self._temps_now()[0] or {}
                if (tp.get('cpu') or 0) >= 90: self._anom('temp_cpu', 'bad', 'CPU 溫度過高', f'CPU {tp["cpu"]:.0f}°C', '檢查散熱、風扇與灰塵；同時降低轉檔數量。')
                for g in d.get('gpus') or []:
                    if (g.get('temp') or 0) >= 85: self._anom('temp_gpu', 'warn', 'GPU 溫度偏高', f'{g.get("name") or "GPU"} {g["temp"]:.0f}°C', '')
                for k, v in (d.get('disk_temps') or {}).items():
                    try:
                        if float(v) >= 55: self._anom('temp_disk:' + str(k), 'bad' if float(v) >= 60 else 'warn', '硬碟溫度過高', f'{k} {float(v):.0f}°C', '硬碟長時間 55°C 以上會縮短壽命：加強通風或減少同時寫入。')
                    except Exception: pass
            except Exception: pass
            for k, (used, free) in list((d.get('disks') or {}).items()):
                try:
                    if free < 15e9 and used + free >= 64e9: self._anom('free:' + str(k),   # V1.2.16 小於 64 GB 的（光碟、讀卡機、USB）不算（LOG：I:\ 只剩 0 GB 是誤報）
                     'bad' if free < 5e9 else 'warn', '硬碟空間快滿', f'{k} 只剩 {free / 1e9:.1f} GB', '空間不夠時錄影會失敗：清理影片／錄音或移到別顆硬碟。')
                except Exception: pass
            # files that grow without good reason
            files = {'db': Path(str(DB_PATH)), 'wal': Path(str(DB_PATH) + '-wal')}
            try:
                for e in os.scandir(LOG_DIR):
                    if e.is_file(): files['log:' + e.name] = Path(e.path)
            except Exception: pass
            for key, fp in files.items():
                try: sz = fp.stat().st_size
                except Exception: continue
                hist = st['sizes'].setdefault(key, []); hist.append((now, sz)); st['sizes'][key] = [x for x in hist if now - x[0] <= 7200]
                old = next((x for x in st['sizes'][key] if now - x[0] >= 3000), None)
                if key == 'wal' and sz > 256e6: self._anom('wal', 'bad' if sz > 1e9 else 'warn', '資料庫暫存檔（WAL）變很大', f'{fp.name} {sz / 1e6:,.0f} MB', '程式每分鐘會自動整理；如果一直變大，表示有東西一直佔著資料庫，請把 LOG 給 Claude。開程式時要讀完這個檔才會出現畫面。')
                elif key.startswith('log:') and sz > 100e6: self._anom('big:' + key, 'warn', '紀錄檔太大', f'{fp.name} {sz / 1e6:,.0f} MB', '紀錄檔太大會拖慢程式：可以把 LOG 資料夾裡這個檔改名備份。')
                if old and sz - old[1] > (1.5e9 if key == 'db' else 300e6): self._anom('grow:' + key, 'warn', '檔案在不合理地變大', f'{fp.name} 一小時內多了 {(sz - old[1]) / 1e6:,.0f} MB（現在 {sz / 1e6:,.0f} MB）', '如果不是同時很多場直播，請把 LOG 給 Claude 檢查。')
            # the program itself
            try:
                if os.name == 'nt':
                    class PMC(ctypes.Structure):
                        _fields_ = [('cb', ctypes.c_ulong), ('PageFaultCount', ctypes.c_ulong), ('PeakWorkingSetSize', ctypes.c_size_t), ('WorkingSetSize', ctypes.c_size_t),
                                    ('QuotaPeakPagedPoolUsage', ctypes.c_size_t), ('QuotaPagedPoolUsage', ctypes.c_size_t), ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t),
                                    ('QuotaNonPagedPoolUsage', ctypes.c_size_t), ('PagefileUsage', ctypes.c_size_t), ('PeakPagefileUsage', ctypes.c_size_t)]
                    m = PMC(); m.cb = ctypes.sizeof(PMC)
                    # V1.2.71 原本沒指定參數型別：64 位元下「這個程式」的代號（-1）被當成 32 位元傳進去 → 永遠量到 0（LOG 診斷一直寫 0.0 GB、這兩個異常從來沒跳過）
                    k32_ = ctypes.WinDLL('kernel32'); k32_.GetCurrentProcess.restype = ctypes.c_void_p
                    k32_.K32GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]; k32_.K32GetProcessMemoryInfo.restype = ctypes.c_int
                    k32_.K32GetProcessMemoryInfo(k32_.GetCurrentProcess(), ctypes.byref(m), m.cb); rss = int(m.WorkingSetSize)
                else:
                    import resource; rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
                if rss <= 0: raise ValueError('rss')
                st['rss'] = [x for x in st['rss'] + [(now, rss)] if now - x[0] <= 3 * 3600 and x[1] > 0]
                first = st['rss'][0]
                lim_ = (float(self.cfg('ui.mem_restart_gb') or 0) or 12.0) * 1073741824   # V1.2.71 門檻跟著「記憶體超過幾 GB 睡覺時段自動重開」（原本寫死 4 GB，現在量得到了會一直跳）
                if rss > lim_ + 2 * 1073741824: self._anom('rss', 'bad', '主程式佔用記憶體過多', f'TikLive Monitor 用了 {rss / 1073741824:.1f} GB（自動重開的門檻 {lim_ / 1073741824:g} GB）', '睡覺時段會自動重開一次；一直這麼高請把 LOG 給 Claude 找出原因。')
                elif rss > lim_: self._anom('rss', 'warn', '主程式記憶體超過自動重開的門檻', f'TikLive Monitor 用了 {rss / 1073741824:.1f} GB（門檻 {lim_ / 1073741824:g} GB）', '到睡覺時段、沒人在看影片時會自動重開一次（一天最多一次）。')
                elif now - first[0] >= 2 * 3600 and rss - first[1] > 2.5e9: self._anom('rss_grow', 'warn', '主程式記憶體一直增加', f'{(now - first[0]) / 3600:.1f} 小時內從 {first[1] / 1e9:.1f} GB 漲到 {rss / 1e9:.1f} GB', '可能有東西沒有釋放；請把 LOG 給 Claude。')
            except Exception: pass
            import collections as _co
            TK_ = _co.Counter(_thr_kind(t.name) for t in threading.enumerate()); nt = sum(TK_.values()) or threading.active_count()
            mon_ = int(TK_.get('TikLiveEngine', 0)) + int(TK_.get('asyncio', 0))   # V1.2.78 每位監控的主播本來就有 2 條（TikLiveEngine＋它的 asyncio）：直接數，不用猜
            try: lim_ = 160 + mon_ + 4 * (len(self.video_recorders) + len(self.experiment_recorders))   # V1.2.27 照數量算，不再固定 300
            except Exception: lim_ = 300
            if nt > max(300, lim_):                                             # V1.2.16 順便記「哪一種執行緒最多」（之前 LOG 只看得到 307 個，不知道是誰）
                top_ = TK_.most_common(6)
                self._anom('threads', 'warn', '執行緒數量異常', f'目前 {nt} 個執行緒：' + '、'.join(f'{k}×{v}' for k, v in top_), '可能有工作卡住沒有結束；請把 LOG 給 Claude。')
            try:                                                                # V1.2.27 扣掉監控本來就要的，其他的 2 小時內一直變多 → 有東西沒結束
                oth_ = nt - mon_                                                # V1.2.78 LOG 12/01：原本用「錄影數 × 4」去扣，錄影數一變就跳（出現「從 -219 條變 -116 條」的誤報 3 次）；改成數實際的執行緒
                if st.get('thr_v') != 2: st['thr_v'] = 2; st['thr'] = []         # 舊算法的紀錄不能跟新的比
                th_ = st.setdefault('thr', []); th_.append((now, oth_)); st['thr'] = th_ = [x for x in th_ if now - x[0] <= 3 * 3600]
                lo_ = min(v for t_, v in th_ if now - t_ <= 2 * 3600)
                if now - th_[0][0] >= 2 * 3600 and oth_ - lo_ > 100:
                    top_ = [(k, v) for k, v in TK_.most_common(8) if k not in ('TikLiveEngine', 'asyncio')][:6]
                    self._anom('thr_grow', 'warn', '執行緒一直增加', f'扣掉監控本來就要的（每位主播 2 條），2 小時內從 {lo_} 條變 {oth_} 條：' + '、'.join(f'{k}×{v}' for k, v in top_), '可能有工作卡住沒有結束；請把 LOG 給 Claude。')
            except Exception: pass
            fz = getattr(self, '_freeze', None)
            if fz is not None:
                stalls = list(getattr(fz, 'stalls', []) or [])
                seen = st.get('stall_last') or datetime.fromtimestamp(st['started']).strftime('%Y-%m-%d %H:%M:%S')
                for when, dur in stalls:
                    if when > seen and dur >= 5: self._anom('freeze', 'bad' if dur >= 15 else 'warn', '主程式畫面卡住', f'{when} 沒有回應 {dur:.0f} 秒', '詳細在 LOG\\ui_freeze_log.txt，可以給 Claude 看。')
                if stalls: st['stall_last'] = max(seen, stalls[-1][0])
            q = _merge_queue()
            if len(q.get('waiting') or []) > 60: self._anom('mq', 'warn', '轉檔排隊太長', f'排隊 {len(q["waiting"])} 部', '會長時間佔用硬碟；可在「FLV 待處理」先暫停。')
        except Exception:
            self._ui_error('anom tick')

    def _anom_html(self, L, limit):
        if not L: return '<span style="color:#45d483">✔ 最近 7 天沒有觀察到異常（CPU、記憶體、硬碟忙碌、溫度、空間、資料庫與紀錄檔大小、主程式記憶體、畫面卡住都會自動盯著）</span>'
        rows = []
        for e in L[:limit]:
            col = '#ff4d6d' if e.get('level') == 'bad' else '#f0ad4e'
            when = datetime.fromtimestamp(e.get('t', 0)).strftime('%m-%d %H:%M'); last = datetime.fromtimestamp(e.get('last', e.get('t', 0))).strftime('%H:%M')
            rows.append(f'<div style="margin:3px 0"><b style="color:{col}">⚠ {e.get("title", "")}</b>　<span style="color:#8a8fa0">{when}' + (f' → {last}，{e.get("n")} 次' if e.get('n', 1) > 1 else '') + '</span><br>'
                        f'{e.get("detail", "")}' + (f'<br><span style="color:#8a8fa0">{e.get("tip")}</span>' if e.get('tip') else '') + '</div>')
        return ''.join(rows)

    def _logx_build(self, t0, t1):
        """Runs on a worker thread. Returns {'name','bytes','lines','summary'}."""
        import zipfile, io
        t0 = float(t0); t1 = float(t1)
        if t1 <= t0: t0, t1 = t1, t0
        t0 = max(t0, t1 - 7 * 86400)                              # 最多 7 天（連線事件紀錄只留 7 天）
        fmt = lambda t: datetime.fromtimestamp(t).strftime('%Y-%m-%d %H:%M:%S')
        files = {}; n = 0
        # connection events + per-minute request counts
        ev = []
        for f in sorted(_EvLog.dir().glob('events_*.jsonl')):
            try:
                day = datetime.strptime(f.stem[7:], '%Y%m%d').timestamp()
                if day > t1 or day + 86400 < t0: continue
            except Exception: pass
            ev += self._logx_jsonl(f, t0, t1)
        files['events.jsonl'] = '\n'.join(ev); n += len(ev)
        try:                                                                    # V1.3.91 每分鐘資源＋背景工作紀錄
            RR_ = self._res_rows(t0, t1)
            if RR_: files['res_minutes.jsonl'] = '\n'.join(json.dumps(r, ensure_ascii=False) for r in RR_); n += len(RR_)
        except Exception: pass
        try:                                                                    # V1.2.82 🎬 精華：每一場的動作數字摘要（第 10／30／50／70／90／99 百分位、抓到的段落、👍👎）→ 給 Claude 調跳舞的門檻
            fd_ = self._jh_d() / 'feat'; JI_ = self._jh_load('items', {}); out_ = []
            for f in sorted(fd_.glob('*.json'), key=lambda q: -q.stat().st_mtime)[:120] if fd_.exists() else []:
                try: F_ = json.loads(f.read_text(encoding='utf-8'))
                except Exception: continue
                try:
                    B_ = F_.get('b') or []
                    if not B_: out_.append({'sid': F_.get('sid'), 'u': F_.get('u', ''), 'empty': 1}); continue
                    K_ = 8 if len(B_[0]) >= 9 else len(B_[0]); h_ = K_ // 2; LO_ = sorted(sum(b[h_:K_]) / (K_ - h_) for b in B_); UP_ = sorted(sum(b[:h_]) / h_ for b in B_)
                    EX_ = sorted(sum(1 for x in b[:K_] if x >= 2.0) for b in B_); CF_ = sorted(float(b[8]) if len(b) >= 9 else 0.0 for b in B_); pq = lambda v: [round(v[int(q * (len(v) - 1))], 2) for q in (0.1, 0.3, 0.5, 0.7, 0.9, 0.99)]
                    sid_ = int(F_.get('sid') or f.stem); its_ = [x for x in JI_.values() if int(x.get('sid') or 0) == sid_ and x.get('k') == 'dance']
                    DV_ = sorted(float(b[10]) for b in B_ if len(b) >= 12 and not b[9]); PKr_ = round(sum(1 for b in B_ if len(b) >= 10 and b[9]) / len(B_), 3)   # V1.3.90 坐／站差多少、PK 佔幾成
                    out_.append({'sid': sid_, 'u': F_.get('u', ''), 'g': self._jh_grades().get(F_.get('u', ''), ''), 'n': len(B_), 'v': F_.get('v'), 'dur': round((F_['t'][-1] - F_['t'][0]) if F_.get('t') else 0), 'lo': pq(LO_), 'up': pq(UP_), 'ex': pq(EX_), 'cf': pq(CF_), 'dv': pq(DV_) if DV_ else [], 'pk': PKr_,
                                 'segs': [[x.get('t'), x.get('d'), x.get('sc'), int(x.get('fb') or 0), int(x.get('hid') or 0)] for x in its_]})
                except Exception as ex_: out_.append({'f': f.name, 'err': str(ex_)[:120]})   # V1.3.05 一個檔壞了不要整份不見
            if out_: files['jh_feat_summary.json'] = json.dumps(out_, ensure_ascii=False); n += len(out_)
            else: files['jh_feat_summary.json'] = json.dumps({'feat_dir': fd_.exists(), 'files': 0, 'scan_err': self.__dict__.get('_jh_ser') or []}, ensure_ascii=False)
        except Exception: pass
        try:                                                                    # V1.2.78 禮物送給誰的紀錄（送給別人的全部＋一些樣本）
            gt_ = []
            for f in sorted((Path(PACKAGE_ROOT) / '_DB_SSD' / 'gift_to').glob('*.jsonl')):
                try:
                    day = datetime.strptime(f.stem, '%Y%m%d').timestamp()
                    if day > t1 or day + 86400 < t0: continue
                except Exception: continue
                gt_ += self._logx_jsonl(f, t0, t1, 20000 - len(gt_))
                if len(gt_) >= 20000: break
            if gt_: files['gift_to.jsonl'] = '\n'.join(gt_); n += len(gt_)
        except Exception: pass
        for name in _LOGX_TEXT:
            L = self._logx_text_lines(Path(LOG_DIR) / name, t0, t1)
            if L: files[name] = '\n'.join(L); n += len(L)
        for name in _LOGX_JSONL:
            L = self._logx_jsonl(Path(LOG_DIR) / name, t0, t1)
            if L: files[name] = '\n'.join(L); n += len(L)
        # what the program remembers right now (also covers the time before V0.6.23 started writing events)
        try: ci = self._conn_info(list(getattr(self, '_roster_snapshot', None) or self._roster_ids()))
        except Exception as ex: ci = {'error': str(ex)}
        mem = [{'t': a, 'u': u, 'cat': c} for a, u, c in list(self.__dict__.get('_conn_log') or []) if t0 <= a <= t1]
        try: cgi = self._cg_info()                                               # V1.2.25 連線管控現況（放慢等級、兩種查法成功率、排隊…）
        except Exception as ex: cgi = {'error': str(ex)}
        try: cgi['rh'] = [list(x) for x in list(_cg().get('rh') or ()) if t0 <= x[0] <= t1]   # V1.2.58 每分鐘：等級、加速比例、學到的上限、最近 1 分鐘檢查／被拒（給 Claude 看調得對不對）
        except Exception: pass
        files['conn_now.json'] = json.dumps({'snapshot_at': fmt(time.time()), 'conn_info': ci, 'cg_info': cgi, 'conn_log_in_window': mem}, ensure_ascii=False, indent=1, default=str)
        try:
            cfg = {k: v for k, v in dict(self._cfg).items() if not any(x in k.lower() for x in ('pw', 'pass', 'token', 'cookie', 'secret'))}
        except Exception: cfg = {}
        try: dp = json.loads((Path(LOG_DIR) / 'deep_test.json').read_text(encoding='utf-8'))
        except Exception: dp = None
        files['settings_and_state.json'] = json.dumps({'version': APP_VERSION, 'settings': cfg, 'roster': len(self._roster_ids()), 'engines': len(self.engines),
                                                       'engine_status': dict(Counter(self.engine_status.values())), 'uptime_s': round(time.time() - getattr(self, '_t_started', time.time())), 'poll_mix': self.__dict__.get('_poll_mix'), 'cooldown': self.__dict__.get('_cool'), 'conn_gov': (lambda: self._cg_info())() if hasattr(self, '_cg_info') else None, 'wal_mb': round((Path(str(DB_PATH) + '-wal').stat().st_size if Path(str(DB_PATH) + '-wal').exists() else 0) / 1e6),
                                                       'deep_test': dp}, ensure_ascii=False, indent=1, default=str)
        summ = self._logx_summary(t0, t1, ev, mem, ci)
        try:                                                                    # V1.5.33 記憶體是誰在用（背景抽樣）
            mc_ = _side_module('memcensus'); mr_ = mc_.run(self, globals(), dict(_SIDE_MODULES), apps=QApplication.instance()); files['mem_census.json'] = json.dumps(mr_, ensure_ascii=False, indent=1); summ = summ.rstrip() + '\n\n' + mc_.brief(mr_) + '\n'
        except Exception as ex: summ += f'\n（記憶體抽樣失敗：{ex}）'
        try:
            dc_ = self._res_daycmp()
            if dc_: summ = summ.rstrip() + '\n' + dc_ + '\n'
        except Exception as ex: summ += f'\n（跟前一天比失敗：{ex}）'
        try:                                                                    # V1.5.38 FFmpeg 換版要知道（V1.5.31 的 -readrate 就是新版行為變了才變慢 10 倍）
            ff_ = str(self._experiment_ffmpeg() or ''); vf_ = Path(PACKAGE_ROOT) / '_DB_SSD' / 'ff_ver.txt'
            v_ = subprocess.run([ff_, '-version'], capture_output=True, timeout=20, **_no_window_kwargs()).stdout.decode('utf-8', 'ignore').split('\n')[0].strip()[:120] if ff_ else ''
            o_ = vf_.read_text(encoding='utf-8').strip() if vf_.exists() else ''
            if v_: summ = summ.rstrip() + f'\n🎞 FFmpeg：{v_}' + (f'\n⚠ FFmpeg 換版了（原本 {o_}）：如果轉檔、看影片突然變慢，先懷疑這個' if o_ and o_ != v_ else '') + '\n'
            if v_ and v_ != o_: vf_.write_text(v_, encoding='utf-8')
        except Exception as ex: summ += f'\n（讀 FFmpeg 版本失敗：{ex}）'
        try:                                                                    # TK_V1.0.99 Windows 事件記錄簿（電腦自己重開、藍白畫面、硬體錯誤…）
            ws, wf = self._winev_collect(t0, t1)
            if wf: files['windows_events.txt'] = wf
            try:
                PH = _Thermal.get().power_hist(30)
                if PH: ws += '\n上次沒正常關閉（TikLive 自己記的，最近 30 天）：\n' + '\n'.join(f"  {datetime.fromtimestamp(r['t']).strftime('%m-%d %H:%M')}  {({'power': '⚡ 斷電／當機重開', 'crash': '程式沒了（電腦沒重開）', 'planned': '有人重開電腦'}).get(r.get('kind'), r.get('kind'))}  最後還活著 {datetime.fromtimestamp(r.get('last_alive') or 0).strftime('%m-%d %H:%M:%S')}" for r in PH[-20:])
            except Exception: pass
            summ = summ.replace('\n\n', '\n\n' + ws + '\n\n', 1) if '\n\n' in summ else summ + '\n\n' + ws
        except Exception as ex: summ += f'\n\n（Windows 事件記錄簿讀取失敗：{ex}）'
        try:                                                                    # V1.6.31 3060、4080 的紀錄一起放進來（以前只有 1060 的，那兩台出事只能用猜的）
            HL_ = _side_module('hlog').grab(self, (t1 - t0) / 3600); files.update(HL_)
            lt_ = _side_module('hlog').likes_txt(self)                              # V1.6.60 按讚對帳（只有數字）
            if lt_: files['likes.txt'] = lt_
            if HL_: summ = summ.rstrip() + '\n📄 幫手的紀錄：' + '、'.join(f'{k}（{v[:60]}）' if v.startswith('拿不到') else f'{k}（{len(v) / 1024:.0f} KB）' for k, v in HL_.items()) + '\n'
        except Exception as ex: summ += f'\n（幫手的紀錄沒拿到：{type(ex).__name__}）'
        files['00_摘要.txt'] = summ
        name = f'TikLive_LOG_{datetime.fromtimestamp(t0).strftime("%m%d_%H%M")}-{datetime.fromtimestamp(t1).strftime("%m%d_%H%M")}.zip'
        out = self._logx_dir() / name
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
            for k, v in files.items(): z.writestr(k, v)
        for old in sorted(self._logx_dir().glob('TikLive_LOG_*.zip'), key=lambda p: p.stat().st_mtime)[:-20]:     # 只留最近 20 個
            try: old.unlink()
            except Exception: pass
        self._wd_log(f'匯出 LOG：{fmt(t0)} ～ {fmt(t1)}，{n:,} 行 → {name}')
        return {'name': name, 'bytes': out.stat().st_size, 'lines': n, 'summary': summ[:4000], 'from': fmt(t0), 'to': fmt(t1)}

    def _logup_info(self):
        """給網頁看（權杖只顯示有沒有設、最後 4 碼）."""
        d = self._logup_cfg(); tk = str(d.get('token') or '')
        return {'ok': True, 'repo': d.get('repo'), 'auto': bool(d.get('auto')), 'auto_bad': bool(d.get('auto_bad')), 'has_token': bool(tk), 'tail': tk[-4:] if tk else '', 'last': d.get('last'), 'last_ok': d.get('last_ok'), 'msg': d.get('msg') or '',
                'run': bool(self.__dict__.get('_logup_run_f')), 'pc': self.pc_role_name()}

    def _logup_set(self, d):
        c = self._logup_cfg()
        if 'repo' in d:
            r = str(d.get('repo') or '').strip().strip('/')
            r = re.sub(r'^https?://github\.com/', '', r)
            if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', r): return {'ok': False, 'message': '倉庫要寫成「帳號/名稱」，例如 tpc20001/TikLiveLogs'}
            c['repo'] = r
        if d.get('token') is not None:
            t = str(d.get('token') or '').strip()
            if t and not re.fullmatch(r'(github_pat_|ghp_)[A-Za-z0-9_]{20,}', t): return {'ok': False, 'message': '權杖格式不對（應該是 github_pat_ 開頭的一長串）'}
            c['token'] = t
        if 'auto' in d: c['auto'] = bool(d.get('auto'))
        if 'auto_bad' in d: c['auto_bad'] = bool(d.get('auto_bad'))           # V1.2.31 出大問題時自動上傳（你自己打勾才會開）
        self._logup_save(c); return {'ok': True, 'message': '存好了'}

    def _logup_api(self, method, path, body, token):
        import urllib.request, urllib.error
        rq = urllib.request.Request('https://api.github.com' + path, data=(json.dumps(body).encode() if body is not None else None), method=method,
                                    headers={'Authorization': f'Bearer {token}', 'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'TikLiveMonitor', 'Content-Type': 'application/json'})
        import ssl
        ctx = ssl.create_default_context()                                      # V1.2.13 跟雲端更新一樣：Windows 內建憑證不夠 → 加上 certifi 的清單（照樣完整驗證）
        try:
            import certifi; ctx.load_verify_locations(cafile=certifi.where())
        except Exception: pass
        try:
            with urllib.request.urlopen(rq, timeout=60, context=ctx) as r: return r.status, json.loads(r.read() or b'{}')
        except urllib.error.HTTPError as e:
            try: return e.code, json.loads(e.read() or b'{}')
            except Exception: return e.code, {}

    def _logup_put(self, repo, path, raw, msg, token):
        import base64, urllib.parse
        q = '/repos/' + repo + '/contents/' + urllib.parse.quote(path)
        st, j = self._logup_api('GET', q, token=token); sha = j.get('sha') if st == 200 and isinstance(j, dict) else None   # 已經有 → 要帶 sha 才能蓋
        b = {'message': msg, 'content': base64.b64encode(raw).decode()}
        if sha: b['sha'] = sha
        return self._logup_api('PUT', q, b, token)

    def _logup_run(self, hours, why):
        """背景執行緒：打包最近 hours 小時的 LOG（跟「匯出 LOG」同一包）→ 傳到 logs/電腦名/日期_時間.zip，另外更新 logs/電腦名/00_最新摘要.txt."""
        if self.__dict__.get('_logup_run_f'): return {'ok': False, 'message': '上一次還在傳'}
        c = self._logup_cfg(); tk = str(c.get('token') or ''); repo = c.get('repo')
        if not tk: return {'ok': False, 'message': '還沒貼 GitHub 權杖'}
        self._logup_run_f = True
        try:
            now = time.time(); r = self._logx_build(now - float(hours) * 3600, now)
            f = self._logx_dir() / r['name']; raw = f.read_bytes()
            if len(raw) > 45 * 1024 * 1024: raise RuntimeError(f'LOG 太大（{len(raw) / 1e6:.0f} MB），先不傳')
            pc = ('helper' if self._hlp_nm() == '3060' else 'helper_' + self._hlp_nm()) if self._hlp_role() else re.sub(r'[^0-9A-Za-z_\-]+', '_', {'24/7': 'main', '測試機': 'test', '3060 幫手': 'helper'}.get(self.pc_role_name(), self.pc_role_name())) or 'pc'
            stamp = datetime.fromtimestamp(now).strftime('%Y%m%d_%H%M')
            st, j = self._logup_put(repo, f'logs/{pc}/{stamp}.zip', raw, f'LOG {pc} {stamp}（{why}，V{APP_VERSION}）', tk)
            if st not in (200, 201):
                m = str((j or {}).get('message') or st)
                hint = {401: '權杖不對或過期了', 403: '權杖沒有這個倉庫的「內容：讀寫」權限', 404: '找不到這個倉庫（名字對嗎？權杖有選到它嗎？）'}.get(st, '')
                raise RuntimeError(f'GitHub 回 {st}：{m}' + (f'（{hint}）' if hint else ''))
            summ = (f'電腦：{self.pc_role_name()}　版本：V{APP_VERSION}　上傳：{datetime.fromtimestamp(now).strftime("%Y-%m-%d %H:%M")}（{why}）\n'
                    f'這次的完整 LOG：logs/{pc}/{stamp}.zip（{len(raw) / 1024:.0f} KB，{r.get("lines", 0):,} 行，{r.get("from")} ～ {r.get("to")}）\n\n' + str(r.get('summary') or ''))
            self._logup_put(repo, f'logs/{pc}/00_最新摘要.txt', summ.encode('utf-8'), f'摘要 {pc} {stamp}', tk)
            c = self._logup_cfg(); c.update(last=now, last_ok=True, msg=f'✔ 傳好了：logs/{pc}/{stamp}.zip（{len(raw) / 1024:.0f} KB）'); self._logup_save(c)
            self._wd_log(f'☁ LOG 上傳 GitHub：{repo} logs/{pc}/{stamp}.zip（{why}）'); return {'ok': True, 'message': c['msg']}
        except Exception as ex:
            c = self._logup_cfg(); c.update(last=time.time(), last_ok=False, msg=f'✖ {ex}'); self._logup_save(c)
            try: self._wd_log(f'☁ LOG 上傳失敗：{ex}')
            except Exception: pass
            return {'ok': False, 'message': f'上傳失敗：{ex}'}
        finally: self._logup_run_f = False

    def _logup_tick(self):
        """每分鐘看一次（畫面執行緒，只讀一個小檔）；真的要連網路的都丟背景.
        ① 每天自動：開了自動、有權杖、凌晨 4 點以後、今天還沒自動傳成功 → 傳最近 24 小時（手動傳過不算，V1.2.16；V1.2.40 錯過 4～6 點會補、失敗 30 分鐘再試）.
        ② 出大問題（V1.2.31，要打勾）.
"""
        if time.time() - float(self.__dict__.get('_logup_chk_t') or 0) < 600: return
        self._logup_chk_t = time.time()
        c = self._logup_cfg()
        if not c.get('token') or self.__dict__.get('_logup_run_f'): return
        now_ = time.time(); seen_ = float(self.__dict__.get('_logup_bad_seen') or now_); self._logup_bad_seen = now_
        if c.get('auto_bad') and now_ - float(c.get('bad_t') or 0) > 6 * 3600:   # V1.2.31 出大問題（嚴重異常、畫面卡 30 秒以上）→ 傳最近 6 小時（6 小時最多一次）
            try:
                hit_ = None
                for e_ in list(self._anom_store().get('ev') or []):
                    if float(e_.get('last') or e_.get('t') or 0) <= seen_: continue
                    m_ = re.search(r'沒有回應 (\d+) 秒', str(e_.get('detail') or ''))
                    if e_.get('level') == 'bad' or (e_.get('key') == 'freeze' and m_ and int(m_.group(1)) >= 30): hit_ = e_; break
                if hit_:
                    c['bad_t'] = now_; self._logup_save(c)
                    threading.Thread(target=self._logup_run, args=(6.0, '出問題自動：' + str(hit_.get('title') or '')[:30]), daemon=True, name='TikLiveLogUp').start(); return
            except Exception: pass
        # V1.3.05 使用者 12/06：改成每 6 小時自動傳一次（凌晨 4、10 點、下午 4、晚上 10 點以後各一次）；4 點那次傳 24 小時、其他傳 7 小時；失敗 30 分鐘再試，每段最多 3 次
        dn_ = datetime.now() - timedelta(hours=4); slot = f"{dn_.strftime('%Y-%m-%d')}#{dn_.hour // 6}"; hrs_ = 24.0 if dn_.hour // 6 == 0 else 7.0
        if c.get('auto') and c.get('auto_slot') != slot and (c.get('auto_try_slot') != slot or (int(c.get('auto_try') or 0) < 3 and now_ - float(c.get('auto_try_t') or 0) > 1800)):
            c['auto_try'] = (int(c.get('auto_try') or 0) + 1) if c.get('auto_try_slot') == slot else 1; c['auto_try_slot'] = slot; c['auto_try_t'] = now_; self._logup_save(c)
            def job_(slot=slot, hrs_=hrs_):
                r_ = self._logup_run(hrs_, '每 6 小時自動')
                if (r_ or {}).get('ok'):
                    c2 = self._logup_cfg(); c2['auto_slot'] = slot; c2['auto_day'] = slot[:10]; self._logup_save(c2)
            threading.Thread(target=job_, daemon=True, name='TikLiveLogUp').start()

    def _logx_diag_now(self, hours):
        """V1.2.18 LOG 頁「🩺 自動診斷」按鈕（背景）：最近 N 小時，跟 LOG 第一頁同一份."""
        if self.__dict__.get('_logx_diag_busy'): return {'ok': False, 'message': '正在整理，等一下'}
        self._logx_diag_busy = True
        try:
            t1 = time.time(); t0 = t1 - max(1.0, min(168.0, float(hours))) * 3600; E = []
            for f in sorted(_EvLog.dir().glob('events_*.jsonl')):
                try:
                    day = datetime.strptime(f.stem[7:], '%Y%m%d').timestamp()
                    if day > t1 or day + 86400 < t0: continue
                except Exception: pass
                for ln in self._logx_jsonl(f, t0, t1):
                    try:
                        d = json.loads(ln)
                        if d.get('type') in ('engine', 'minute'): E.append(d)
                    except Exception: pass
            return {'ok': True, 'lines': self._logx_diag(t0, t1, E)[1:-1], 'h': hours, 't': t1}
        except Exception as ex: return {'ok': False, 'message': f'整理失敗：{ex}'}
        finally: self._logx_diag_busy = False

    def _logx_diag(self, t0, t1, E):
        """V1.2.17 🩺 自動診斷（LOG 第一頁最上面）：把這段時間的卡頓、錯誤、異常、重複失敗、連線拒絕比例、轉檔速度先整理成幾行，
        不用一個一個檔案看。全部只讀 LOG 資料夾的檔，失敗的部分就略過."""
        from collections import Counter, defaultdict
        o = ['── 🩺 自動診斷（先看這裡）──']
        try:                                                                    # V1.3.91 📊 資源與背景工作（每分鐘紀錄）
            V_ = self._res_verdict(self._res_rows(t0, t1)); o.append(f"📊 資源與背景工作（每分鐘紀錄 {V_.get('n', 0)} 筆）：")
            o += ['    ' + x for x in V_.get('lines') or []]
        except Exception: pass
        TS = re.compile(r'^\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\] ?(.*)$')
        s0_ = datetime.fromtimestamp(t0).strftime('%Y-%m-%d %H:%M:%S'); s1_ = datetime.fromtimestamp(t1).strftime('%Y-%m-%d %H:%M:%S'); EC_ = {}
        def ents(name):
            """V1.2.52 只讀檔案最後面涵蓋這段時間的部分（以前整個檔讀進來、每行轉時間；update_log 可能幾十 MB，一次診斷讀 3 次），同一次診斷記住結果."""
            if name in EC_: return EC_[name]
            try:
                fp_ = LOG_DIR / name; sz_ = fp_.stat().st_size; n_ = 4 << 20
                with open(fp_, 'rb') as fh:
                    while True:
                        st_ = max(0, sz_ - n_); fh.seek(st_); raw_ = fh.read(sz_ - st_)
                        m0_ = re.search(rb'\n\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\]', raw_[:262144]) if st_ else None
                        if st_ == 0 or (m0_ and m0_.group(1).decode() < s0_) or n_ >= (256 << 20): break   # 讀到的最前面已經比這段時間早（或讀了 256 MB）
                        n_ *= 2
                txt = raw_.decode('utf-8', errors='replace')
                if st_: txt = txt[txt.find('\n') + 1:]
            except Exception: EC_[name] = []; return []
            out = []; cur = None
            for ln in txt.splitlines():
                m = TS.match(ln)
                if m:
                    ts_ = m.group(1)
                    if s0_ <= ts_ <= s1_:
                        try: t = datetime.strptime(ts_, '%Y-%m-%d %H:%M:%S').timestamp()
                        except Exception: t = 0
                        cur = [t, m.group(2), []]; out.append(cur)
                    else: cur = None
                elif cur is not None: cur[2].append(ln)
            EC_[name] = out; return out
        norm = lambda x: re.sub(r'\d+', 'N', re.sub(r"'[^']{12,}'", "'…'", x))[:110]
        GEN = {'run_app', 'run_path', '_run_module_code', '_run_code', 'main', '<module>', 'exec', 'run', '_bootstrap', '_bootstrap_inner', 'work', '_loop'}
        try:
            F = ents('ui_freeze_log.txt'); S = defaultdict(lambda: [0, 0.0])
            for t, head, body in F:
                m = re.search(r'沒有回應 ([\d.]+)', head); sec = float(m.group(1)) if m else 0.0
                fr = [x for x in re.findall(r', in (\w+)', '\n'.join(body)) if x not in GEN]
                k = ' › '.join(list(dict.fromkeys(fr))[-3:])
                if not k:                                                       # V1.2.63 沒有堆疊：看 1.2.56 起附上的「那時候在整理記憶體／其他執行緒在跑」
                    bz_ = next((b for b in body if '其他執行緒在跑：' in b), '')
                    m_ = re.search(r'其他執行緒在跑：([^:]+):.*?(\w+):\d+ ｜', bz_) if bz_ else None
                    k = ('（沒有堆疊：那時候 Python 在整理記憶體）' if any('整理記憶體' in b for b in body) else
                         f'（沒有堆疊：那時候 {_thr_kind(m_.group(1).strip())} 在跑 {m_.group(2)}）' if m_ else '（沒有堆疊）')
                S[k][0] += 1; S[k][1] = max(S[k][1], sec)
            hot = [float((re.search(r'沒有回應 ([\d.]+)', h) or [0, 0])[1]) for t, h, b in F if '_hot_reload' in '\n'.join(b)]
            try: nl = sum(1 for t, h, b in ents('update_log.txt') if '⚡ 輕量更新' in h)
            except Exception: nl = 0
            if hot or nl: o.append(f'🔄 更新：熱更新卡住 {len(hot)} 次（平均 {sum(hot) / max(1, len(hot)):.0f} 秒）、⚡ 輕量更新 {nl} 次（不卡）')
            try:                                                                # V1.2.63 YouTube 隔離區：這段時間移進去多少、自動刪多少（1.2.55 修好搬到 R 之後一直搬不進去）
                mv_n = mv_f = 0; mv_g = dl_f = 0.0; dl_g = 0.0; mv_c = 0
                for t_, h_, b_ in ents('update_log.txt'):
                    m_ = re.search(r'YouTube：(\d+) 場已上傳好的 MP4 移到暫放資料夾（(\d+) 個、([\d.]+) GB', h_)
                    if m_: mv_n += int(m_.group(1)); mv_f += int(m_.group(2)); mv_g += float(m_.group(3)); c_ = re.search(r'；(\d+) 場還在 C 槽', h_); mv_c += int(c_.group(1)) if c_ else 0; continue
                    m_ = re.search(r'YouTube 隔離區：(\d+) 個 MP4（([\d.]+) GB）', h_)
                    if m_: dl_f += int(m_.group(1)); dl_g += float(m_.group(2))
                try: hd_, ho_ = self._dkf_hold(); kp_ = self.__dict__.get('_dkf_keep') or (0, 0, 0); hn_ = f'；現在等著刪 {kp_[2]} 個（{sum(hd_.values()) / 1e9:.0f} GB' + (f'，最舊放了 {(time.time() - ho_) / 86400:.1f} 天' if ho_ else '') + f'）、版權被擋故意留著 {kp_[0]} 個（{kp_[1] / 1e9:.0f} GB）'   # V1.5.61
                except Exception: hn_ = ''
                try: o += [x_ for x_ in [_side_module('oldrun').line(self)] if x_]     # V1.5.93 📦 舊 YouTube 帳號做到哪（只有數字）
                except Exception: pass
                try: o.append(_side_module('keeplist').line(self))               # V1.5.64 🧾 還在硬碟的原檔（只有數字）
                except Exception: pass
                try: o.append(_side_module('keeplist').ytline(self))             # V1.5.65 ▶ YouTube 對帳（只有數字）
                except Exception: pass
                if mv_n or dl_f or hn_: o.append(f'🗑 YouTube 隔離區：移進去 {mv_n} 場（{mv_f} 個 MP4、{mv_g:.1f} GB）' + (f'，還在 C 槽先不移 {mv_c} 場' if mv_c else '') + f'；確認過 YouTube 自動刪原檔 {dl_f:.0f} 個（{dl_g:.1f} GB）' + hn_)
            except Exception: pass
            if F:
                o.append(f'🧊 主程式畫面卡住 {len(F)} 次（最久 {max(v[1] for v in S.values()):.0f} 秒）：')
                FX = (('tabSizeHint', '1.2.24'), ('_tab_live_size', '1.2.24'), ('_live_pre_build', '1.2.25'), ('_load_session_fetch', '1.2.25'), ('reload_current_models', '1.2.43'),
                      ('_apply_bg_rows', '1.2.25'), ('_phr_pick', '1.2.14'), ('page_changelog', '1.2.14'), ('_mig_info', '1.2.14'), ('rebuild_like_view', '1.2.17'), ('strip', '1.2.24'))   # V1.2.48 已經改過的卡頓：之後還出現＝沒改好
                def fx_(k):
                    fr_ = k.split(' › '); v_ = [ver for f, ver in FX if f in fr_]
                    return f'（V{v_[0]} 改過）' if v_ else ''
                o += [f'    {v[0]}×  最久 {v[1]:.0f} 秒  {k}{fx_(k)}' for k, v in sorted(S.items(), key=lambda kv: -kv[1][0])[:6]]
            else: o.append('🧊 主程式畫面沒有卡住紀錄')
        except Exception: pass
        try:                                                                    # V1.2.56 Python 整理記憶體（垃圾回收）花多久
            G_ = _gcmon(); E_ = [e for e in list(G_['ev']) if t0 <= e[0] <= t1]; E2 = [e for e in E_ if e[2] == 2]; Es = [e for e in E_ if e[1] >= 1.0]
            import gc as _gc
            if E_ or G_.get('frozen'):
                o.append(f"🧹 Python 整理記憶體：全部掃一遍 {len(E2)} 次" + (f"（平均 {sum(e[1] for e in E2) / len(E2):.1f} 秒、最久 {max(e[1] for e in E2):.1f} 秒）" if E2 else '') +
                         f"；超過 1 秒 {len(Es)} 次" + (f"（{Counter(e[4] for e in Es).most_common(1)[0][0]} 最多）" if Es else '') +
                         (f"；冷凍中（{datetime.fromtimestamp(G_['frozen']).strftime('%m/%d %H:%M')} 起）" if G_.get('frozen') else '')
                         + (f"；冷凍後又變慢、整理再冷凍 {G_['rf_n']} 次（上次 {datetime.fromtimestamp(G_['rf_last'][0]).strftime('%m/%d %H:%M')}、整理花 {G_['rf_last'][1]} 秒）" if G_.get('rf_n') and G_.get('rf_last') else '')   # V1.2.78
                         + f"；從 {datetime.fromtimestamp(G_['since']).strftime('%m/%d %H:%M')} 開始量")
        except Exception: pass
        try:                                                                    # V1.2.72 🎁 下播後自動剪禮物片段、🎬 精彩畫面
            ca_ = self._clip_cfg(); CS_ = self.__dict__.get('_clipaf') or {}; FS_ = self.__dict__.get('_fxh') or {}
            dn_ = [v for v in (CS_.get('done') or {}).values() if isinstance(v, dict) and t0 <= float(v.get('t') or 0) <= t1 and (v.get('made') or v.get('tries'))]
            o.append(f"🎁 禮物片段下播後自動剪：{'開' if ca_.get('after') else '關'}（鑽石 ≥ {ca_.get('min')}、指定 {len(ca_.get('names') or [])} 種禮物）"
                     + (f"；這段時間 {len(dn_)} 場、剪了 {sum(int(v.get('made') or 0) for v in dn_)} 段" + (f"、{sum(1 for v in dn_ if v.get('tries'))} 場沒成功" if any(v.get('tries') for v in dn_) else '') if dn_ else '')
                     + (f"；{CS_.get('msg')}" if CS_.get('msg') else ''))
            if FS_.get('t'): o.append(f"🎬 精彩畫面：{len(FS_.get('items') or [])} 支；上次列清單花 {FS_.get('secs')} 秒（重讀 {FS_.get('n_read')} 個資料夾）"
                                      + (('：' + '、'.join(f'{k} {v} 秒' for k, v in (FS_.get('parts') or {}).items())) if FS_.get('parts') else ''))   # V1.2.78 每一段花多久
            ML_ = [m for m in ((self.__dict__.get('_fxmk') or {}).get('L') or []) if isinstance(m, dict)]; HC_ = (self.__dict__.get('_fxhot') or {}).get('C') or {}   # V1.2.78
            if ML_ or HC_:
                mw_ = [m for m in ML_ if t0 <= float(m.get('at') or 0) <= t1]
                o.append(f"📌 標記：這段時間標了 {len(mw_)} 個（剪好 {sum(1 for m in mw_ if m.get('st') == 'done')}、沒剪成 {sum(1 for m in mw_ if m.get('st') == 'fail')}），現在還在等影片 {sum(1 for m in ML_ if m.get('st') == 'wait')} 個"
                         + (f"；{(self.__dict__.get('_fxmk') or {}).get('msg')}" if (self.__dict__.get('_fxmk') or {}).get('msg') else '')
                         + (f"　🔥 熱門時刻：這段時間算了 {sum(1 for v in HC_.values() if t0 <= float(v.get('t') or 0) <= t1)} 場（共記 {len(HC_)} 場）" if HC_ else ''))
        except Exception: pass
        try:                                                                    # V1.2.82 🎬 精華新版：做了幾場、每位主播抓到幾段、動作數字的分佈（給 Claude 調門檻）
            JS_ = self._jh_S(); JD_ = self._jh_load('done', {}); JI_ = self._jh_load('items', {})
            if JD_ or JI_:
                c_ = Counter((v.get('g'), v.get('st')) for v in JD_.values()); k_ = Counter(x.get('k') for x in JI_.values() if not x.get('hid'))
                fb_ = Counter(int(x.get('fb') or 0) for x in JI_.values() if x.get('k') == 'dance')
                try:                                                            # V1.5.51 第二台幫手做了什麼、為什麼沒做
                    H2_ = _side_module('hlp2').pub(self)
                    if H2_['url']: o.append(f"🤝 第二台幫手 {H2_['name']}：{'醒著' if H2_['awake'] else '連不到'}{'、在外面的網路' if H2_['far'] else ''}；" + '、'.join(f'{k}={v}' for k, v in H2_['stat'].items() if v not in (None, '')))
                except Exception: pass
                try: o.append(_side_module('vecs').line(self))                  # V1.5.69 🔍
                except Exception: pass
                try:                                                                    # V1.6.66 影片庫那顆「系統檔案」是什麼（上次掃描的結果，只有分類和大小）
                    for f_ in sorted((Path(PACKAGE_ROOT) / '_DB_SSD').glob('sysfiles_*.json')):
                        z_ = json.loads(f_.read_text(encoding='utf-8')); o.append(f"🗃 系統檔案 {f_.stem[9:]}（{time.strftime('%m/%d %H:%M', time.localtime(z_.get('t') or 0))} 掃的，{(z_.get('b') or 0) / 1e9:.0f} GB）：" + '、'.join(f"{str((self.SYSF_CAT.get(k) or (k,))[0])} {v[0] / 1e9:.0f} GB" for k, v in sorted((z_.get('cats') or {}).items(), key=lambda q: -q[1][0]) if v[0] > 1e9) + '；MP4 再分：' + '、'.join(f"{k} {v['b'] / 1e9:.0f} GB" for k, v in (z_.get('mx') or {}).items()))
                except Exception: pass
                try:                                                            # V1.6.66 💽
                    cu_ = _side_module('cuse'); r_ = cu_.last(self)
                    if r_: o.append(cu_.line(r_) + f"（{time.strftime('%m/%d %H:%M', time.localtime(r_['t']))} 算的）")
                except Exception: pass
                try: o.append(_side_module('sched').log_line(self))             # V1.5.52 🚦
                except Exception: pass
                o.append(f"🎬 精華：處理過 {len(JD_)} 場（" + '、'.join(f'{g or "?"} {st} {n}' for (g, st), n in sorted(c_.items(), key=lambda kv: str(kv[0]))) + f"）；片段 🎁 {k_.get('gift', 0)}、💃 {k_.get('dance', 0)}、💬 {k_.get('talk', 0)}、🎞 {k_.get('combo', 0)}；字幕看過 {len(self._jh_load('tdone', {}))} 場；"
                         + f"👍 {fb_.get(1, 0)}、👎 {fb_.get(-1, 0)}；現在：{JS_.get('cur') or JS_.get('msg') or '—'}"
                         + (lambda R_: f"；最近 {len(R_)} 支：檔案找不到 {sum(1 for x in R_ if not Path(str(x.get('f') or '')).is_file())} 支、格式 " + '、'.join(f'{k} ×{n}' for k, n in Counter(x.get('fmt') or '沒記' for x in R_).most_common(4)))(sorted([x for x in JI_.values() if not x.get('hid')], key=lambda x: -float(x.get('made') or 0))[:40])   # V1.3.88
                         + f"；共 {round(sum(int(x.get('sz') or 0) for x in JI_.values()) / 1e9, 1)} GB、影片庫剩 {self._jh_free_gb()} GB；等著的 {sum(1 for v in (JS_.get('wt') or {}).values() if float(v or 0) > time.time())} 場"   # V1.2.93
                         + (f"；暫停中：{JS_.get('pz')}" if JS_.get('pz') else '') + ('；最近：' + ' ／ '.join(str(x[1] if isinstance(x, (list, tuple)) and len(x) > 1 else x) for x in list(JS_.get('log') or [])[-5:]) if JS_.get('log') else ''))
        except Exception: pass
        try:                                                                    # V1.3.07 🪪 主播資料：整理了幾位、幾場、找到幾筆（自己說／問答／觀眾）
            pd_ = Path(PACKAGE_ROOT) / '_DB_SSD' / 'prof'; nU = nS = 0; hw = Counter(); cc = Counter(); mk = Counter(); cno = Counter()
            if pd_.exists():
                for f_ in list(pd_.glob('*.json'))[:800]:
                    try: d_ = json.loads(f_.read_text(encoding='utf-8'))
                    except Exception: continue
                    nU += 1; nS += len(d_.get('done') or {}); hw.update(x.get('how') for x in (d_.get('f') or [])); cc.update(x.get('c') for x in (d_.get('f') or []) if x.get('how') != 'fan'); mk.update((d_.get('mark') or {}).values()); M_ = d_.get('mark') or {}; cno.update(f"{x.get('c')}{'✔' if M_.get(x.get('id')) == 'ok' else '✖'}" for x in (d_.get('f') or []) if M_.get(x.get('id')) in ('ok', 'no'))
                PS_ = self.__dict__.get('_pf_s') or {}
                o.append(f"🪪 主播資料：{nU} 位、整理過 {nS} 場；找到 自己說 {hw.get('self', 0)}、問答 {hw.get('qa', 0)}、觀眾 {hw.get('fan', 0)}、生日 {hw.get('crowd', 0) + hw.get('hbd', 0)}、猜中 {hw.get('guess', 0)} 筆（" + '、'.join(f'{k} {v}' for k, v in cc.most_common(8)) + f"）；你標 ✔ {mk.get('ok', 0)}、✖ {mk.get('no', 0)}" + (f"（{'、'.join(f'{k} {v}' for k, v in cno.most_common(10))}）" if cno else '') + (f"；一場約 {PS_.get('ms')} ms（開機後整理 {PS_.get('tot', 0)} 場）" if PS_.get('ms') else '') + (f"；上次錯誤：{PS_.get('last')}" if PS_.get('last') else ''))
        except Exception: pass
        try:                                                                    # V1.2.79 簽章用量（一天 100 個直播間）
            SQ_ = (self.__dict__.get('_sq_c') or (0, None))[1]
            if SQ_:
                T_ = SQ_.get('today') or {}
                o.append(f"🔑 簽章用量：最近 7 天平均每天 {SQ_.get('avg7')} 個直播間（趨勢每天 {SQ_.get('slope')}）、今天已開 {T_.get('rooms')} 個／預計 {T_.get('pred')} 個、實際用掉 {T_.get('used')}/100；"
                         + f"監控 {SQ_.get('roster')} 位、每位一天 {SQ_.get('per')} 個" + (f"；要降到 90 以下約少 {SQ_.get('cut')} 位" if SQ_.get('cut') else '')
                         + ('；最近幾天：' + '、'.join(f"{datetime.fromtimestamp(d * 86400 + 8 * 3600).strftime('%m/%d')} {n}" for d, n, _u in (SQ_.get('days') or [])[-7:])))
        except Exception: pass
        try:                                                                    # V1.2.78 禮物送給誰（多人連線送給台上來賓的不算進主播）
            GS_ = getattr(sys, '_tlm_gto', None) or {}
            if GS_.get('n_all'):
                by_ = sorted((GS_.get('by') or {}).items(), key=lambda kv: -kv[1][1])[:6]
                o.append(f"🎁 禮物送給誰（{datetime.fromtimestamp(GS_['since']).strftime('%m/%d %H:%M')} 起）：看了 {GS_['n_all']:,} 筆，送給台上其他人（不算進主播）{int(GS_.get('n') or 0):,} 筆、💎 {int(GS_.get('d') or 0):,}"
                         + (f"（判斷方式 {'、'.join('%s×%s' % (k or '-', v) for k, v in sorted((GS_.get('why') or {}).items(), key=lambda kv: -kv[1]))}）" if GS_.get('why') else '')
                         + ('；⚠ 緊急開關開著（_DB_SSD\\gift_to_off）：照舊全部算主播的' if GS_.get('off') else ''))
                o += [f"    @{u}：{v[0]:,} 筆、💎 {v[1]:,}（給 " + '、'.join(f'{k} {d:,}' for k, d in sorted(v[2].items(), key=lambda kv: -kv[1])[:4]) + '）' for u, v in by_]
        except Exception: pass
        for fn, lab in (('ui_error_log.txt', '🐞 程式錯誤'), ('web_error_log.txt', '🌐 網頁錯誤')):
            try:
                L = ents(fn); C = Counter()
                for t, head, body in L:
                    last = next((x.strip() for x in reversed(body) if x.strip() and not x.startswith(' ')), head)
                    where = (re.findall(r', in (\w+)', '\n'.join(body)) or [''])[-1]
                    C[f'{norm(last)}' + (f'（{where}）' if where else '') + f' ← {norm(head)[:50]}'] += 1
                if L: o.append(f'{lab} {len(L)} 筆：'); o += [f'    {v}×  {k}' for k, v in C.most_common(6)]
            except Exception: pass
        try:
            A = Counter(); last = {}
            for ln in (LOG_DIR / 'anomaly_log.jsonl').read_text(encoding='utf-8', errors='replace').splitlines():
                try: d = json.loads(ln)
                except Exception: continue
                if t0 <= float(d.get('t') or 0) <= t1: k = str(d.get('title') or d.get('key')); A[k] += 1; last[k] = str(d.get('detail') or '')[:80]
            if A: o.append('⚠ 資源異常：' + '；'.join(f'{k}×{v}（最後：{last[k]}）' for k, v in A.most_common(6)))
        except Exception: pass
        try:
            U = ents('update_log.txt'); C = Counter()
            for t, head, body in U:
                for x in [head] + body:
                    if re.search(r'✖|失敗|錯誤|出錯|Error', x): C[norm(x.strip())] += 1
            if C: o.append('🔁 常常重複的失敗訊息：'); o += [f'    {v}×  {k}' for k, v in C.most_common(6) if v >= 3]
        except Exception: pass
        try:                                                                    # V1.2.31 這段時間「只錄影片」（簽章額度）、小米防誤觸各幾次
            U2 = ents('update_log.txt'); nw_ = [h for t, h, b in U2 if '只錄影片（沒有留言' in h]
            if nw_: o.append(f'📼 只錄影片（簽章額度用完／留給重點主播／你設定不收集資料）：{len(nw_)} 場（' + '、'.join(sorted({m.group(1) for m in (re.search(r"（@([^）]+)）", h) for h in nw_) if m})[:8]) + '）')
            pk_ = [h for t, h, b in U2 if '小米防誤觸畫面' in h or '畫面突然變暗' in h]
            if pk_: o.append(f'📵 手機錄特效：小米防誤觸畫面（手機太靠近牆）自動關掉 {len(pk_)} 次' + ('；' + next((h.split('：', 1)[-1][:120] for t, h, b in U2 if '防誤觸相關設定' in h), '') if any('防誤觸相關設定' in h for t, h, b in U2) else ''))
        except Exception: pass
        try:
            et = Counter(x.get('etype') for x in E if x.get('type') == 'engine' and x.get('k') == 'retry')
            tot = sum(et.values())
            if tot:
                rej = et.get('FailedParseRoomIdError', 0) + et.get('SignatureRateLimitError', 0)
                o.append(f'📡 找直播間：{tot:,} 次，沒開播 {et.get("UserOfflineError", 0):,}（正常）、被 TikTok 拒絕／限流 {rej:,}（{rej * 100 // max(1, tot)}%）' + ('　→ 拒絕超過 25%：大概有三分之一的檢查是白做的，開播可能會晚發現' if rej * 4 > tot else ''))
            uu = Counter((x.get('etype'), x.get('u')) for x in E if x.get('type') == 'engine' and x.get('k') == 'retry' and x.get('etype') in ('UserNotFoundError', 'AgeRestrictedError'))   # V1.2.22 一直失敗、而且不會自己好的主播
            nf = [f'@{u}（{c} 次）' for (e_, u), c in uu.most_common() if e_ == 'UserNotFoundError' and c >= 10]
            ar = [f'@{u}（{c} 次）' for (e_, u), c in uu.most_common() if e_ == 'AgeRestrictedError' and c >= 10]
            if nf: o.append('    👤 找不到這個帳號（可能改名或刪帳號，到主播清單更新帳號或拿掉）：' + '、'.join(nf[:8]))
            sg = [x for x in E if x.get('type') == 'engine' and x.get('k') == 'retry' and x.get('etype') == 'SignatureRateLimitError']   # V1.2.29 簽章額度用完
            if sg:
                su = Counter(x.get('u') for x in sg); t_ = min(float(x.get('t') or 0) for x in sg)
                o.append(f'    🔑 簽章伺服器拒絕（Euler 免費版一天 100 個直播間）：{len(sg)} 次、{len(su)} 位主播（{datetime.fromtimestamp(t_).strftime("%m-%d %H:%M")} 起），這些人開播時連不上聊天室 → V1.2.29 起先只錄影片；要留言／禮物得換付費方案')
            if ar: o.append('    🔞 18+ 年齡限制的直播（沒有登入 Cookie 錄不到，一直檢查也沒用）：' + '、'.join(ar[:8]))
            hr = defaultdict(lambda: [0, 0])
            for m in (x for x in E if x.get('type') == 'minute'):
                h = datetime.fromtimestamp(m['t']).hour; st = m.get('status') or {}; hr[h][0] += sum(int(v) for k, v in (m.get('http') or {}).items() if 'api-live/user/room' in k); hr[h][1] += int(st.get('403') or 0)
            if any(v[0] >= 20 for v in hr.values()): o.append('    每小時 找直播間被拒（403）比例：' + ' '.join(f'{h:02d}點{v[1] * 100 // max(1, v[0])}%' for h, v in sorted(hr.items()) if v[0] >= 20))
        except Exception: pass
        try:                                                                    # V1.2.25 現在（最近 15 分鐘）兩種查法哪個比較好
            G_ = _cg(); n_ = time.time()
            if time.time() - t1 < 900:
                rt_ = {m_: [ok_ for t_, ok_ in list(G_['route'][m_]) if n_ - t_ < 900] for m_ in ('api', 'html')}
                f_ = lambda L: f'{sum(L) * 100 // len(L)}%（{len(L)} 次）' if L else '—'
                o.append(f"    現在 15 分鐘：輕量 API 成功 {f_(rt_['api'])}、整頁抓取成功 {f_(rt_['html'])}；放慢等級 {int(G_['level'])}" +
                         (f"；回全速沒多久又被擋 {G_.get('l0_fail')} 次" if G_.get('l0_fail') else '') + (f"；偷試另一種查法 {G_.get('probe_n')} 次" if G_.get('probe_n') else '') +
                         (f"；慢慢加速 {float(G_.get('ramp') or 1) * 100:.0f}%" if int(G_['level']) < 2 and float(G_.get('ramp') or 1) < 1 else '') + (f"；學到每分鐘約 {float(G_.get('ceil')):.0f} 次開始被擋" if G_.get('ceil') else '') + (f"；回放慢沒多久又被擋 {G_.get('l1_fail')} 次" if G_.get('l1_fail') else '') +
                         (f"；今天用了簽章 {len((G_.get('sroom') or {}).get('s') or ())}" + (f"/{G_.get('sign_cap')}" if int(G_.get('sign_cap') or 0) > 0 else '') + " 個直播間" if (G_.get('sroom') or {}).get('d') == int(time.time() // 86400) else '') +
                         (f"；只錄影片中 {len(G_.get('nows') or {})} 位" if G_.get('nows') else ''))
            RH_ = [x for x in list(G_.get('rh') or ()) if t0 <= x[0] <= t1]      # V1.2.61 每一級：每分鐘實際查幾次、被拒幾成（1.2.57 起的加速／退速調得對不對）
            if RH_:
                pl_ = []
                for lv_ in (0, 1, 2):
                    X = [x for x in RH_ if x[1] == lv_]
                    if X: pl_.append(f"{('正常', '放慢', '大幅放慢')[lv_]} {len(X)} 分鐘：每分鐘查 {sum(x[4] for x in X) / len(X):.0f} 次、被拒 {sum(x[4] * x[5] for x in X) / max(1, sum(x[4] for x in X)) * 100:.0f}%")
                o.append('    各級實際：' + '；'.join(pl_) + (f"；學到的上限 每分鐘 {RH_[-1][3]:.0f} 次" if RH_[-1][3] else ''))
        except Exception: pass
        try:                                                                    # V1.2.22 現在的主程式：記憶體、執行緒（最多的是哪幾種）
            import collections as _co
            rss = 0
            try:                                                                # V1.2.57 EXE 裡沒有 psutil（LOG 一直寫 0.0 GB）→ 跟資源異常同一個量法
                rss = int(((self._anom_store().get('rss') or [(0, 0)])[-1])[1] or 0)
            except Exception: pass
            top_ = _co.Counter(_thr_kind(t.name) for t in threading.enumerate()).most_common(4)
            o.append(f'🖥 現在：主程式記憶體 {rss / 1e9:.1f} GB、執行緒 {threading.active_count()} 個（最多：' + '、'.join(f'{k}×{v}' for k, v in top_) + '）')
            try: hn_ = int(getattr(QApplication.instance(), '_tlm_hot_n', 0) or 0)
            except Exception: hn_ = 0
            bt0_ = (self.__dict__.get('_bgto') or {}).get('last'); bt_ = bt0_ or {}
            if hn_ or bt_.get('old'):                                           # V1.2.58 熱更新留下的舊版還在跑什麼（1.2.55 起交給新版）
                o.append(f'    這次開程式後熱更新 {hn_} 次' + ('；舊版背景工作：還沒檢查（更新後 1～2 分鐘才會看）' if bt0_ is None else   # V1.2.69 還沒看過不要說「都結束了」
                         f"；舊版還在跑的背景工作：{'；'.join(bt_['old'])[:300]}" if bt_.get('old') else '；舊版的背景工作都結束了') +
                         (f"；交給新版 {'、'.join(bt_['ended'])}" if bt_.get('ended') else ''))
        except Exception: pass
        try:                                                                    # V1.2.20 SSD 上轉好、還沒搬到硬碟的
            root = self._ssd_dir(); n_ = 0; b_ = 0; old_ = 0
            for d in root.glob('*/session_*'):
                mp = list(d.glob('*.mp4'))
                if mp and not any(d.glob('*.flv')):
                    n_ += 1; b_ += sum(f.stat().st_size for f in mp)
                    try: old_ = max(old_, (time.time() - d.stat().st_mtime) / 3600)
                    except Exception: pass
            with _HddLane.get().cv: qn_ = len(_HddLane.get().pub)
            o.append(f'💽 SSD 上轉好、還沒搬到硬碟：{n_} 場、{b_ / 1e9:.1f} GB（最久放了 {old_:.0f} 小時）；搬檔排隊 {qn_} 場' + ('　→ 放超過 6 小時：搬檔可能卡住' if old_ > 6 else ''))
        except Exception: pass
        try:                                                                    # V1.2.35 錄製覆蓋（錄製檢討那份，最近 7 天）：有沒有漏錄、為什麼
            rv_ = self._rec_review(7)
            if rv_ and rv_.get('lives'):
                cn_ = {'down': '程式沒在跑', 'stale': '久未開播放慢', 'cold': '冷門時段放慢', 'limited': '被 TikTok 限制', 'long': '等很久', 'interval': '一般檢查間隔'}
                cz_ = '、'.join(f'{cn_.get(k, k)} {v}' for k, v in sorted((rv_.get('causes') or {}).items(), key=lambda x: -x[1])[:4])
                top_ = '、'.join(f'@{r["u"]} {r["lost_h"]} 小時' for r in (rv_.get('rows') or [])[:3] if r.get('lost_h', 0) >= 0.3)
                o.append(f'🎯 錄製覆蓋（最近 7 天 {rv_["lives"]} 場）：錄到 9 成以上 {rv_.get("good_pct")}%、平均錄到 {rv_.get("cov_avg")}%、晚 5 分鐘以上才連上 {rv_.get("late5")} 場' + (f'（原因：{cz_}）' if cz_ else '') + (f'；漏最多：{top_}' if top_ else ''))
        except Exception: pass
        try:
            M = defaultdict(lambda: [0, 0, 0.0]); RS = Counter(); RH = [0.0]; RT = defaultdict(list)     # V1.2.25 重新壓縮原因、倍速
            for ln in _merge_speed_log().read_text(encoding='utf-8').splitlines():
                try: d = json.loads(ln)
                except Exception: continue
                if t0 <= float(d.get('t') or 0) <= t1:
                    k = d.get('mode', '?') + ('／' + {'h264_nvenc': '顯示卡', 'libx264': 'CPU'}.get(d.get('enc'), d.get('enc')) if d.get('enc') else '')
                    M[k][0] += 1; M[k][1] += int(d.get('bytes') or 0); M[k][2] += float(d.get('secs') or 0)
                    if d.get('mode') == 'encode' and d.get('dims') is not None: RS[len(d.get('dims') or []) > 1] += 1; RH[0] += float(d.get('secs') or 0) / 3600
                    if d.get('dur') and d.get('secs'): RT[k].append(float(d['dur']) / max(1.0, float(d['secs'])))
            if M: o.append('🎬 轉檔：' + '；'.join(f'{k} {v[0]} 支、平均 {v[1] / 1e6 / max(1.0, v[2]):.1f} MB/s' + (f'（約 {sum(RT[k]) / len(RT[k]):.1f} 倍速）' if RT.get(k) else '') for k, v in M.items()))
            if sum(RS.values()): o.append(f'    重新壓縮的原因：畫面大小真的有變 {RS[True]} 支、大小一樣只是影片標頭不同 {RS[False]} 支（重新壓縮共花 {RH[0]:.1f} 小時）')
        except Exception: pass
        o.append('')
        return o

    def _logx_summary(self, t0, t1, ev, mem, ci):
        """Human-readable first page: what happened minute by minute, who dropped, which addresses were asked how often."""
        fmt = lambda t: datetime.fromtimestamp(t).strftime('%m-%d %H:%M:%S'); hm = lambda t: datetime.fromtimestamp(t).strftime('%H:%M')
        E = []
        for line in ev:
            try: E.append(json.loads(line))
            except Exception: pass
        mins = [x for x in E if x.get('type') == 'minute']; eng = [x for x in E if x.get('type') == 'engine']; herr = [x for x in E if x.get('type') == 'http_err']
        o = [f'TikLive Monitor V{APP_VERSION}　LOG 匯出', f'時間範圍：{fmt(t0)} ～ {fmt(t1)}（{(t1 - t0) / 60:.0f} 分鐘）', f'匯出時間：{fmt(time.time())}', '']
        if not E: o += ['⚠ 這段時間沒有連線事件紀錄（V0.6.23 起才開始寫；之前的只有下面「程式記得的」部分）。', '']
        o.append(f'主播清單 {len(self._roster_ids())} 位 · 監控中 {len(self.engines)} 位 · 現在直播中 {sum(1 for v in self.engine_status.values() if v == "LIVE")} 位')
        pm = self.__dict__.get('_poll_mix') or {}
        if pm: o.append(f'檢查間隔分布：{pm.get("tiers")} · 放慢等級 {pm.get("cool", 0)} · 估計每分鐘約 {pm.get("req_per_min", "?")} 個找直播間請求')
        try:
            wal = Path(str(DB_PATH) + '-wal'); o.append(f'資料庫暫存檔（WAL）：{(wal.stat().st_size if wal.exists() else 0) / 1e6:,.0f} MB')
        except Exception: pass
        if isinstance(ci, dict) and ci.get('verdict'):
            v = ci['verdict']; o.append(f'目前判斷：{v.get("title", "") if isinstance(v, dict) else v}')
        o.append('')
        try: o += self._logx_diag(t0, t1, E)                                 # V1.2.17
        except Exception: pass
        if mins:
            o.append('── 每分鐘（請求數、連線動作、直播中人數）──')
            o.append('時間   請求  失敗  connecting connected retry error discon ended  直播中  管控(等級/排隊/今日簽章)')
            for m in mins:
                st = m.get('status') or {}; bad = sum(v for k, v in st.items() if k in ('ERR', '?') or (k.isdigit() and int(k) >= 400)); a = m.get('att') or {}
                o.append(f'{hm(m["t"])}  {m.get("http_n", 0):5d} {bad:5d}  {a.get("connecting", 0):10d} {a.get("connected", 0):9d} {a.get("retry", 0):5d} {a.get("error", 0):5d} {a.get("disconnected", 0):6d} {a.get("ended", 0):5d}  {m.get("live", "")}' + (lambda c: f'  L{c.get("lv", 0)}/{sum(c.get("q") or [])}/{c.get("sign", 0)}' if c else '')(m.get('cg')))
            tot = Counter()
            for m in mins: tot.update(m.get('http') or {})
            o += ['', '── 這段時間最常被請求的網址（來源 方法 網址：次數）──'] + [f'{v:6d}  {k}' for k, v in tot.most_common(25)]
            stt = Counter()
            for m in mins: stt.update(m.get('status') or {})
            o += ['', '回應狀態：' + '、'.join(f'{k}×{v}' for k, v in stt.most_common())]
        drops = [x for x in eng if x.get('k') in ('disconnected', 'ended', 'retry', 'error') and not (x.get('k') == 'retry' and x.get('etype') == 'UserOfflineError')]   # V1.2.17 「還沒開播」是正常的，不列（原本 300 筆幾乎全是它）
        if drops:
            o += ['', '── 斷線／重試／錯誤（時間順序，最多 300 筆）──']
            for x in drops[:300]:
                o.append(f'{fmt(x["t"])}  @{x.get("u", "")}  {x.get("k")}' + (f'  [{x.get("etype")}]' if x.get('etype') else '') + (f' HTTP {x.get("http")}' if x.get('http') else '') + (f'  {x.get("message", "")[:160]}' if x.get('message') else ''))
            per = Counter(x.get('u') for x in drops)
            o += ['', '斷線／重試最多的主播：' + '、'.join(f'@{u}×{c}' for u, c in per.most_common(20))]
            burst = Counter(int(x['t'] // 60) * 60 for x in eng if x.get('k') in ('disconnected', 'ended'))
            if burst:
                b = burst.most_common(1)[0]; o.append(f'同一分鐘最多斷線：{hm(b[0])} 有 {b[1]} 位')
        if herr:
            o += ['', '── 失敗的網路請求（最多 200 筆）──'] + [f'{fmt(x["t"])}  {x.get("src")} {x.get("m")} {x.get("url")}  {x.get("status") or ""} {x.get("err", "")[:120]}  ({x.get("thread", "")})' for x in herr[:200]]
        if mem:
            o += ['', '── 程式記得的連線失敗分類（30 分鐘內，記憶體中）──', '、'.join(f'{k}×{v}' for k, v in Counter(m['cat'] for m in mem).most_common())]
        if isinstance(ci, dict) and ci.get('rows'):
            bad = [r for r in ci['rows'] if r.get('cat') not in ('LIVE', 'WAIT', 'OFFLINE')]
            if bad:
                o += ['', '── 目前每位主播最後一次的錯誤 ──'] + [f'@{r["u"]}  {r.get("label", "")}  失敗 {r.get("fails", 0)} 次  {r.get("etype", "")} {("HTTP " + str(r["http"])) if r.get("http") else ""}  {str(r.get("msg", ""))[:140]}' for r in bad[:80]]
        return '\n'.join(o) + '\n'

    def _logx_dlg_build(self, minutes, t0, t1):
        """Desktop: build on a worker thread, then show where the zip is."""
        now = time.time(); t1 = t1 or now; t0 = t0 or (t1 - (minutes or 30) * 60)
        self.statusBar().showMessage('正在匯出 LOG…')
        def work():
            try: r = self._logx_build(t0, t1); err = None
            except Exception as ex: r = None; err = str(ex)
            def done():
                if err: QMessageBox.warning(self, '匯出 LOG', '匯出失敗：' + err); return
                self.statusBar().showMessage(f'已匯出 {r["name"]}（{r["lines"]:,} 行）', 10000)
                try: self._logx_refresh()
                except Exception: pass
                try: os.startfile(str(self._logx_dir()))
                except Exception: pass
            self._ui_call.emit(done)
        threading.Thread(target=work, daemon=True).start()

    def _emg_scan(self):
        """背景（最多 30 秒一次）：C 暫存、I 分流資料夾裡每一場是「還沒轉的 FLV」還是「轉好等搬的 MP4」. 只看檔名和大小."""
        def walk(root):
            r = {'flv_n': 0, 'flv_b': 0, 'mp4_n': 0, 'mp4_b': 0}
            if root is None or not Path(root).exists(): return r
            try:
                for sd in os.scandir(str(root)):
                    if not sd.is_dir(follow_symlinks=False): continue
                    for d in os.scandir(sd.path):
                        if not d.is_dir(follow_symlinks=False): continue
                        fb = mb = 0
                        try:
                            for f in os.scandir(d.path):
                                if not f.is_file(follow_symlinks=False): continue
                                n = f.name.lower()
                                if n.endswith('.flv'): fb += f.stat(follow_symlinks=False).st_size
                                elif n.endswith('.mp4') or n.endswith('.mp4.part'): mb += f.stat(follow_symlinks=False).st_size
                        except Exception: continue
                        if fb: r['flv_n'] += 1; r['flv_b'] += fb + mb
                        elif mb: r['mp4_n'] += 1; r['mp4_b'] += mb
            except Exception: pass
            return r
        c = walk(self._ssd_dir()); i = walk(self._ovf_dir())
        self._emg_sc = {'t': time.time(), 'C': c, 'I': i}

    def _emg_gpu_diag(self):
        """背景：顯示卡能不能用來轉檔（壓縮 NVENC、解碼 CUDA）一項一項試，結果寫 LOG\\gpu_diag.txt."""
        if self.__dict__.get('_emg_gpu_busy'): return
        self._emg_gpu_busy = True
        try:
            ff = self._experiment_ffmpeg(); items = []; base = [ff, '-hide_banner', '-nostdin', '-loglevel', 'error'] if ff else []
            def run(name, cmd):
                try:
                    r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=60, **_no_window_kwargs(idle=True))
                    err = (r.stderr or b'').decode('utf-8', 'ignore').strip()
                    if len(err) > 2400: err = err[:1500] + '\n…\n' + err[-800:]                # V0.8.05 開頭才有真正的原因（之前只留結尾）
                    items.append({'name': name, 'ok': r.returncode == 0, 'err': err})
                except Exception as ex: items.append({'name': name, 'ok': False, 'err': str(ex)[:300]})
            ver = ''; drv = ''
            if not ff: items.append({'name': '找 FFmpeg', 'ok': False, 'err': '找不到 FFmpeg'})
            else:
                try: ver = subprocess.run([ff, '-version'], capture_output=True, timeout=20, **_no_window_kwargs()).stdout.decode('utf-8', 'ignore').splitlines()[0][:120]
                except Exception: pass
                src = ['-f', 'lavfi', '-i', 'testsrc=s=1280x720:d=1:r=30']
                run('顯示卡壓縮（基本）', base + src + ['-vf', 'format=yuv420p', '-c:v', 'h264_nvenc', '-f', 'null', '-'])
                run('顯示卡壓縮（程式開頭的檢查）', base + ['-f', 'lavfi', '-i', 'color=c=black:s=640x360:d=0.3', '-c:v', 'h264_nvenc', '-f', 'null', '-'])
                run('顯示卡壓縮（程式用的參數 p4）', base + src + self._video_encoder_args('h264_nvenc') + ['-f', 'null', '-'])
                run('顯示卡壓縮（相容參數 fast）', base + src + ['-c:v', 'h264_nvenc', '-preset', 'fast', '-rc', 'vbr', '-cq', '23', '-b:v', '0', '-pix_fmt', 'yuv420p', '-f', 'null', '-'])
                alt = self._ff_gpu()
                if alt:
                    try: av = subprocess.run([alt, '-version'], capture_output=True, timeout=20, **_no_window_kwargs()).stdout.decode('utf-8', 'ignore').splitlines()[0][:80]
                    except Exception: av = alt
                    run(f'顯示卡壓縮（舊版 FFmpeg：{av}）', [alt, '-hide_banner', '-nostdin', '-loglevel', 'error'] + src + ['-vf', 'format=yuv420p', '-c:v', 'h264_nvenc', '-f', 'null', '-'])
                tmp = Path(PACKAGE_ROOT) / '_DB_SSD' / '_gpu_test.mp4'
                try:
                    tmp.parent.mkdir(parents=True, exist_ok=True)
                    subprocess.run(base + ['-y'] + src + ['-c:v', 'libx264', '-preset', 'ultrafast', '-threads', '1', str(tmp)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60, **_no_window_kwargs(idle=True))
                    run('顯示卡解碼（CUDA）', base + ['-hwaccel', 'cuda', '-hwaccel_output_format', 'cuda', '-i', str(tmp), '-f', 'null', '-'])
                finally:
                    try: tmp.unlink()
                    except Exception: pass
            try:
                r = subprocess.run(['nvidia-smi', '--query-gpu=name,driver_version', '--format=csv,noheader'], capture_output=True, timeout=15, **_no_window_kwargs())
                drv = r.stdout.decode('utf-8', 'ignore').strip()[:160]
            except Exception as ex: drv = f'nvidia-smi 不能用：{ex}'[:160]
            ok_enc = any(x['ok'] for x in items if x['name'].startswith('顯示卡壓縮')); ok_dec = any(x['ok'] for x in items if x['name'].startswith('顯示卡解碼'))
            try: getattr(QApplication.instance(), '_tlm_enc_ok', {})['cuda_dec'] = bool(ok_dec)          # V0.8.05 解碼能用：用 CPU 壓縮時也讓顯示卡解碼
            except Exception: pass
            if any(x['ok'] for x in items if x['name'].startswith('顯示卡壓縮') and '舊版' not in x['name']):   # 主 FFmpeg 能用：讓轉檔下一部就用（清掉之前「不能用」的快取）
                try:
                    cache = getattr(QApplication.instance(), '_tlm_enc_ok', None)
                    if isinstance(cache, dict): cache['h264_nvenc'] = True
                except Exception: pass
            need610 = any('610.00 or newer' in (x.get('err') or '') or 'Required: 13.1' in (x.get('err') or '') for x in items)
            if ok_enc and any(x['ok'] and '舊版 FFmpeg' in x['name'] for x in items):
                try:
                    cache = getattr(QApplication.instance(), '_tlm_enc_ok', None)
                    if isinstance(cache, dict): cache['nvenc_alt'] = True; cache['nvenc_alt_ff'] = self._ff_gpu()
                except Exception: pass
            if ok_enc: hint = ''
            elif need610: hint = '這版 FFmpeg 要 NVIDIA 驅動 610 以上，但 GTX 10 系列（Pascal）最新驅動只到 58x，更新驅動也不會好。解法：用舊版 FFmpeg 7.1.1 專門做顯示卡壓縮——下載 ffmpeg-7.1.1-essentials_build.zip，整包解壓縮到程式資料夾裡的 ffmpeg_gpu 資料夾，再按「重新檢查」'
            elif drv and 'nvidia-smi 不能用' not in drv: hint = '驅動太舊或 FFmpeg 不支援 NVENC：先更新 NVIDIA 驅動（GeForce Experience 或官網），再按「重新檢查」'
            else: hint = '找不到 NVIDIA 驅動（nvidia-smi 不能用）：請安裝／更新 NVIDIA 驅動'
            G = {'t': time.time(), 'ff': ver, 'drv': drv, 'items': items, 'enc_ok': ok_enc, 'dec_ok': ok_dec, 'hint': hint}
            self._emg_gpu = G
            try:
                with open(LOG_DIR / 'gpu_diag.txt', 'a', encoding='utf-8') as fh:
                    fh.write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] 顯示卡檢查 · FFmpeg：{ver} · 驅動：{drv}\n' + ''.join(f'  {"✔" if x["ok"] else "✖"} {x["name"]}' + (f'\n     {x["err"]}' if x['err'] and not x['ok'] else '') + '\n' for x in items) + (f'  → {hint}\n' if hint else '') + '\n')
            except Exception: pass
            try: self._wd_log('顯示卡檢查：壓縮 ' + ('可以' if ok_enc else '不行') + '、解碼 ' + ('可以' if ok_dec else '不行') + '（詳細 LOG\\gpu_diag.txt）')
            except Exception: pass
        finally: self._emg_gpu_busy = False

    def _emg_info(self):
        """緊急處理頁的資料（快：只讀記憶體裡的狀態和快取；資料夾掃描放背景、30 秒一次）."""
        now = time.time(); sc = self.__dict__.get('_emg_sc')
        if (not sc or now - sc['t'] > 30) and not self.__dict__.get('_emg_sc_on'):
            self._emg_sc_on = True
            def _w():
                try: self._emg_scan()
                finally: self._emg_sc_on = False
            threading.Thread(target=_w, name='TikLiveEmgScan', daemon=True).start()
        if not self.__dict__.get('_emg_gpu') and not self.__dict__.get('_emg_gpu_busy') and now - float(getattr(self, '_t_started', now)) > 90:
            threading.Thread(target=self._emg_gpu_diag, name='TikLiveGpuDiag', daemon=True).start()
        q = _merge_queue(); w = list(q.get('waiting') or [])
        def lane_of(f):
            try: return 'I' if self._is_ovf_path(f) else ('C' if self._is_ssd_path(f) else 'E')
            except Exception: return 'C'
        cnt = {'C': 0, 'I': 0, 'E': 0}
        for f in w: cnt[lane_of(f)] += 1
        def cur_of(ak, ck):
            a = q.get(ak); c = dict(q.get(ck) or {})
            if not a: return None
            pct = None; est = False
            try:
                if c.get('out') and c.get('bytes') and c.get('mode') != 'encode': pct = min(99.0, Path(c['out']).stat().st_size / float(c['bytes']) * 100)
                elif c.get('dur_total'):                                        # V0.8.10 重新壓縮：讀 FFmpeg 的真實進度（已經轉到影片第幾秒）
                    pct = None; done = float(c.get('dur_done') or 0)
                    try:
                        with open(c['prog'], 'rb') as fh:
                            fh.seek(0, 2); n_ = fh.tell(); fh.seek(max(0, n_ - 4096)); tail = fh.read().decode('ascii', 'ignore')
                        us = [int(x) for x in re.findall(r'out_time_us=(\d+)', tail)]
                        if us: done += us[-1] / 1e6
                        sp = re.findall(r'speed=\s*([\d.]+)x', tail)
                        if sp: c['speed_x'] = float(sp[-1])
                    except Exception: pass
                    tot = float(c['dur_total'])
                    if tot > 0: pct = min(99.5, done / tot * 100); c['done_s'] = done
                    if pct is not None and c.get('speed_x'): c['left_s'] = max(0.0, (tot - done) / max(0.05, c['speed_x']))
            except Exception: pass
            return {'est': est, 'speed_x': c.get('speed_x'), 'left_s': c.get('left_s'), 'name': Path(a).name, 'user': c.get('user', ''), 'bytes': c.get('bytes'), 'mode': c.get('mode', ''), 'enc': c.get('enc', ''), 'el': round(now - float(c.get('t0') or now)), 'pct': None if pct is None else round(pct, 1)}
        lane = _HddLane.get(); pub, fet = lane.waiting(); lc = lane.cur; pr = dict(lane.prog) if lane.prog else {}
        pubw = {'C': 0, 'I': 0}
        for x in pub:
            k_ = lane_of(x)
            if k_ in pubw: pubw[k_] += 1
        hdd = {'wait_by': pubw, 'cur': ({'kind': lc[0], 'name': Path(lc[1]).name, 'from': lane_of(lc[1]), 'pct': round(float(pr.get('done') or 0) / max(1.0, float(pr.get('total') or 1)) * 100, 1) if pr.get('total') else None} if lc else None),
               'pub': len(pub), 'fetch': len(fet), 'speed': round(float(lane.speed or 0)), 'paused': bool(lane.paused)}
        try: thr = _IoThrottle.get(); hdd['cap'] = round(float(thr.rate() or 0)); hdd['cap_pct'] = round(float(thr.pct))
        except Exception: pass
        S = self._ovf_st(); nm = getattr(self, 'streamer_names', {}) or {}
        sm = getattr(self, 'sysmon', None); d = (sm.data if sm else {}) or {}
        Cd = (Path(PACKAGE_ROOT).drive or 'C:').upper(); Id = ((self._ovf_dir().drive if self._ovf_dir() else '') or '').upper(); Ed = (Path(self.video_root()).drive or '').upper()
        pf = _PerfInfo.get(); io = dict(pf.io)
        def dk(L):
            if not L: return None
            try: u = shutil.disk_usage(L + '\\'); fr, tot = u.free, u.total
            except Exception: fr = tot = None
            v = io.get(L, (0, 0))
            return {'d': L, 'busy': round((d.get('disk_busy') or {}).get(L, 0.0), 1), 'rd': round(v[0]), 'wr': round(v[1]), 'free': fr, 'total': tot}
        H = list(pf.hist)[-150:]
        hist = {'cpu': [h.get('cpu') for h in H], 'gpu': [h.get('gpu') for h in H]}
        for k, L in (('c', Cd), ('i', Id), ('e', Ed)): hist[k] = [(h.get('busy') or {}).get(L) for h in H]
        try: encc = dict(getattr(QApplication.instance(), '_tlm_enc_ok', None) or {})
        except Exception: encc = {}
        sc = self.__dict__.get('_emg_sc') or {}
        return {'ok': True, 't': now, 'cuse': _side_module('cuse').info(self), 'lda': _side_module('lendauto').info(self), 'side': _side_module('sidehdd').info(self), 'drives': {'C': dk(Cd), 'I': dk(Id), 'E': dk(Ed)}, 'scan': sc,
                'conv': {'C': cur_of('active', 'cur'), 'I': cur_of('active2', 'cur2'), 'X': cur_of('active3', 'cur3'), 'C2': cur_of('active4', 'cur4'), 'H': cur_of('active5', 'cur5'), 'H2': cur_of('active6', 'cur6'), 'H3': cur_of('active7', 'cur7'), 'H4': cur_of('active8', 'cur8'), 'hc': _side_module('hconv').info(self), 'wait': cnt, 'n': len(w)}, 'hdd': hdd,
                'ovf': {'n': S.get('n', 0), 'b': S.get('b', 0), 'cur': S.get('cur', ''), 'pct': round(float(S.get('pct') or 0)), 'err': S.get('err', ''), 'why': getattr(self, '_ovf_why', ''),
                        'left_c': S.get('c_b'), 'left_i': S.get('i_b'), 'rate': S.get('rate'), 'urgent': self._c_urgent()},
                'mode': {'catchup': bool(self.cfg('rec.catchup')), 'parallel': bool(self.cfg('rec.conv_parallel')), 'enc': str(self.cfg('rec.video_encoder') or 'auto'),
                         'enc_c': str(self.cfg('rec.enc_c') or 'auto'), 'enc_i': str(self.cfg('rec.enc_i') or 'auto'), 'feed': bool(self.cfg('rec.ovf_feed')), 'old': sum(1 for f in w if str(f) not in _MQ_MINE),
                         'bg_pct': self.cfg('perf.bg_pct'), 'hl_pause': bool(self.cfg('hl.pause')), 'ovf_dir': str(self._ovf_dir() or '')},
                'gpu': {'cache': encc, 'diag': self.__dict__.get('_emg_gpu'), 'busy': bool(self.__dict__.get('_emg_gpu_busy')), 'use': [g.get('use') for g in (d.get('gpus') or [])]},
                'hist': hist, 'cpu': d.get('cpu'), 'lend': self._lend_info()}

    def _emg_set(self, k, v):
        """緊急處理頁的開關（網頁要密碼）. mode＝parallel／alt；enc＝auto／h264_nvenc／libx264."""
        if k == 'mode': return self._cfg_set_one('rec.conv_parallel', v == 'parallel')
        if k == 'enc':
            if v not in ('auto', 'h264_nvenc', 'libx264'): return {'ok': False, 'message': '不認得'}
            return self._cfg_set_one('rec.video_encoder', v)
        if k == 'catchup': return self._cfg_set_one('rec.catchup', bool(v))
        if k == 'lendauto': return _side_module('lendauto').sets(self, v)
        if k == 'lendd': return _side_module('lendauto').setd(self, v)
        if k.startswith('side_'): return _side_module('sidehdd').sets(self, k, v)
        if k == 'cuse': return _side_module('cuse').go(self)
        if k == 'hconv': return _side_module('hconv').setgb(self, v)            # V1.6.63
        if k in ('enc_c', 'enc_i'):
            if v not in ('auto', 'gpu', 'cpu'): return {'ok': False, 'message': '不認得'}
            r = self._cfg_set_one('rec.' + k, v)
            try: r2 = self._mq_takeover(); r['message'] = (r.get('message') or '') + '；' + r2['message']
            except Exception: pass
            return r
        if k == 'feed': return self._cfg_set_one('rec.ovf_feed', bool(v))
        if k == 'takeover': return self._mq_takeover()
        return {'ok': False, 'message': '不能改這個'}

    def _snap_small(self, sid, name, w):
        """V1.1.51 回放總覽格子用的縮小版截圖（寬 240／360／480／720，存 SSD 的 _thumbs/snapw，原圖改了會重做）；原圖本來就不大就直接用原圖."""
        w = min((240, 360, 480, 720), key=lambda x: abs(x - int(w or 0)))
        src = self._snap_file(sid, name)
        if src is None: return None
        src = Path(src)
        try: d0 = self._edit_roots()[0] / '_thumbs' / 'snapw' / str(int(sid))
        except Exception: d0 = Path(PACKAGE_ROOT) / '_DB_SSD' / 'snapw' / str(int(sid))
        out = d0 / (f'{w}_' + re.sub(r'[^0-9A-Za-z_.-]', '_', str(name)))
        try:
            st = src.stat()
            if out.exists() and out.stat().st_mtime >= st.st_mtime: return out
        except Exception: return src
        olk = self.__dict__.setdefault('_snw_lk', {}); glk = self.__dict__.setdefault('_snw_glk', threading.Lock())
        with glk:
            lk = olk.setdefault(str(out), threading.Lock())
            if len(olk) > 2000:
                for k_ in [k_ for k_, v_ in list(olk.items()) if not v_.locked()][:1000]: olk.pop(k_, None)
        with lk:
            if out.exists() and out.stat().st_mtime >= st.st_mtime: return out
            try:
                from PySide6.QtGui import QImageReader
                from PySide6.QtCore import QSize
                rd = QImageReader(str(src)); sz = rd.size()
                if not sz.isValid() or sz.width() <= w * 1.15: return src
                rd.setScaledSize(QSize(w, max(1, round(sz.height() * w / sz.width())))); img = rd.read()
                if img.isNull(): return src
            except Exception: return src
            out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_name(out.stem + '.tmp.jpg')
            try:
                if img.save(str(tmp), 'JPG', 80) and tmp.exists() and tmp.stat().st_size > 0: os.replace(tmp, out); return out
            except Exception: pass
            try: tmp.unlink()
            except Exception: pass
            return src

    def _history_audio_file(self, session_id):
        """TK_V0.8.34.022 20 秒快取（打開一場會連問好幾次，每次都在好幾個錄音資料夾裡找）."""
        C=self.__dict__.setdefault('_haf_c',{}); k=int(session_id); c=C.get(k)
        if c and time.time()-c[0]<20 and (c[1] is None or c[1].exists()): return c[1]
        r=self._history_audio_file_find(session_id)
        lc_=getattr(self,'_lib_cache',None)
        if r is None and not (lc_ and lc_[2]): return r                         # TK_V0.8.34.026 影片庫索引還沒好：找不到的結果不要記住
        if len(C)>500: C.clear()
        C[k]=(time.time(),r); return r

    def _history_audio_file_find(self, session_id):
        # V0.4.46+: AAC 48 kbps M4A. Legacy MP3 remains readable after Package upgrades.
        roots=self._audio_roots()
        for root in roots:
            if not root or not root.exists(): continue
            for d in [x for s_ in self._sid_aliases(session_id) for x in root.glob(f'session_{s_}_*')]:   # V1.1.25
                for name in (d.name + '.m4a','audio.m4a','audio.mp3'):
                    p=d/name
                    if p.exists() and p.stat().st_size>0: return p
        try:
            lib=self._lib_audio_files(session_id)
            if lib: return lib[0][0]
        except Exception: pass
        return None

    def _history_recording_info(self, session_id, live_start, ended):
        """TK_V0.8.34.040 結束的場次記 10 分鐘（重開同一場不用再翻錄音資料夾；E 槽忙時翻一次可能好幾秒）."""
        C=self.__dict__.setdefault('_hri_c',{}); k=(int(session_id),str(live_start),str(ended)); x=C.get(k)
        if ended and x and time.time()-x[0]<600 and x[1].get('path') is not None and Path(x[1]['path']).exists(): return dict(x[1])
        info=self._history_recording_info_calc(session_id,live_start,ended)
        if ended and info.get('path') is not None:                              # 還沒有錄音檔（可能還在轉）就不記，下次重找
            if len(C)>200: C.clear()
            C[k]=(time.time(),dict(info))
        return info

    def _history_recording_info_calc(self, session_id, live_start, ended):
        """Return actual recording start offset and duration, independent from the full live duration."""
        info={'record_start_epoch':None,'record_start_sec':0.0,'record_duration_sec':0.0,'path':self._history_audio_file(session_id)}
        for d in [x for r0 in self._audio_roots() if r0.exists() for s_ in self._sid_aliases(session_id) for x in r0.glob(f'session_{s_}_*')]:   # V1.1.25
            meta=session_meta_path(d)
            if not meta.exists(): continue
            try:
                payload=json.loads(meta.read_text(encoding='utf-8'))
                stamp=payload.get('started_at')
                if stamp:
                    info['record_start_epoch']=datetime.fromisoformat(str(stamp)).timestamp()
                if info['path'] is None:
                    for name in (d.name + '.m4a','audio.m4a','audio.mp3'):
                        p=d/name
                        if p.exists() and p.stat().st_size>0:
                            info['path']=p; break
                break
            except Exception: pass
        if info['record_start_epoch'] is None:
            try:
                for _fp,payload in self._lib_audio_files(session_id):
                    if payload.get('started_at'): info['record_start_epoch']=datetime.fromisoformat(str(payload['started_at'])).timestamp(); break
            except Exception: pass
        if info['record_start_epoch'] is None:
            try:
                # Fallback: use the audio folder timestamp, which is based on live_start.
                info['record_start_epoch']=float(live_start or 0)
            except Exception: pass
        try:
            info['record_start_sec']=max(0.0,float(info['record_start_epoch'] or 0)-float(live_start or 0))
        except Exception: info['record_start_sec']=0.0
        try:
            end_epoch=datetime.fromisoformat(str(ended)).timestamp() if ended else time.time()
            info['record_duration_sec']=max(0.0,end_epoch-float(info['record_start_epoch'] or end_epoch))
        except Exception: pass
        return info

    def _history_seek_live(self, live_sec, recorded, autoplay):
        live_sec=max(0.0,min(float(getattr(self,'history_total_sec',0.0)),float(live_sec or 0)))
        self.history_current_live_sec=live_sec
        if hasattr(self,'history_timeline'): self.history_timeline.set_current_live_sec(live_sec)
        try: self.history_video.snap_unhold(); self.history_video.snap_at(live_sec)     # V0.6.62（拖時間軸＝放開 ‹ › 留住的那張）
        except Exception: pass
        if hasattr(self,'history_position_label'):
            self.history_position_label.setText(f'{self._experiment_hms(live_sec)} / {self._experiment_hms(self.history_total_sec)}  ·  {self._history_real_clock(live_sec)}')
        if getattr(self,'_history_video_mode',False) and recorded and self._history_video_seek(live_sec,autoplay):
            pass
        elif recorded and self.history_record_duration_sec>0 and live_sec>=self.history_record_start_sec:
            offset=float(self.history_offset_spin.value()) if hasattr(self,'history_offset_spin') else 0.0
            audio_sec=min(self.history_record_duration_sec,max(0.0,live_sec-self.history_record_start_sec+offset))
            self.history_player.setPosition(int(audio_sec*1000))
            if autoplay: self.history_player.play()
        else:
            self.history_player.pause()
            if hasattr(self,'history_audio_state'):
                self.history_audio_state.setText('此時間點尚未開始錄音 · 前段沒有音檔')
        self._history_refresh_lower_tables(live_sec, force=True)      # moving the timeline re-attaches every table

    def _history_audio_position_changed(self, ms):
        if not hasattr(self,'history_record_start_sec'): return
        audio_sec=max(0,float(ms)/1000.0)
        offset=float(self.history_offset_spin.value()) if hasattr(self,'history_offset_spin') else 0.0
        fo=0.0
        if getattr(self,'_history_video_mode',False):
            parts=getattr(self,'history_video_parts',[]); i=getattr(self,'_hist_part',-1)
            if 0<=i<len(parts):
                same=[j for j,p in enumerate(parts) if str(p['path'])==str(parts[i]['path']) and float(p.get('offset',0) or 0)<=audio_sec+0.05]
                if same:
                    j=max(same,key=lambda j:float(parts[j].get('offset',0) or 0))
                    if j!=i: self._hist_part=j; self.history_media_start_sec=parts[j]['start_sec']
                    fo=float(parts[j].get('offset',0) or 0)
        live_sec=getattr(self,'history_media_start_sec',self.history_record_start_sec)+audio_sec-fo-offset
        self.history_current_live_sec=min(self.history_total_sec,live_sec)
        if hasattr(self,'history_timeline'): self.history_timeline.set_current_live_sec(self.history_current_live_sec)
        try: self._hist_sub_paint(self.history_current_live_sec)                 # V0.6.52 字幕
        except Exception: pass
        try: self.history_video.snap_at(self.history_current_live_sec)          # V0.6.62 快照跟著時間
        except Exception: pass
        sec_int=int(self.history_current_live_sec)
        if sec_int==self._history_last_table_sec_int: return
        self._history_last_table_sec_int=sec_int
        if hasattr(self,'history_position_label'):
            self.history_position_label.setText(f'時間軸：{self._experiment_hms(self.history_current_live_sec)} / {self._experiment_hms(self.history_total_sec)} · 實際 {self._history_real_clock(self.history_current_live_sec)}')
        self._history_refresh_lower_tables(self.history_current_live_sec)

    def _history_duration_changed(self, ms):
        try:
            if not hasattr(self,'history_record_start_sec') or ms<=0: return
            media_sec=float(ms)/1000.0
            # The visual blue area is always 95%; its actual playable duration is the media duration.
            self.history_record_duration_sec=min(max(0.0,self.history_total_sec-self.history_record_start_sec),media_sec)
            if hasattr(self,'history_timeline'):
                self.history_timeline.set_data(self.history_total_sec,self.history_record_start_sec,self.history_record_duration_sec,self.history_current_live_sec)
            if hasattr(self,'history_info_label'):
                self.history_info_label.setText(self._history_info_text())
        except Exception: pass

    def _history_info_text(self):
        start_clock=self._history_real_clock(0); rec_clock=self._history_real_clock(self.history_record_start_sec); end_clock=self._history_real_clock(self.history_total_sec)
        return f'開播 {start_clock}　→　開始錄音 {rec_clock}　→　結束 {end_clock}　｜　直播總長 {self._experiment_hms(self.history_total_sec)}　｜　未錄製 {self._experiment_hms(max(0,self.history_record_start_sec))}（紅色 5%）　｜　已錄製 {self._experiment_hms(self.history_record_duration_sec)}（藍色 95%）'

    def _history_media_status(self, status):
        try:
            pend=getattr(self,'_hist_pending',None)
            if pend and status in (QMediaPlayer.MediaStatus.LoadedMedia,QMediaPlayer.MediaStatus.BufferedMedia):
                self._hist_pending=None; self.history_player.setPosition(int(pend[0]))
                if pend[1]: self.history_player.play()
            if status==QMediaPlayer.MediaStatus.EndOfMedia:
                parts=getattr(self,'history_video_parts',[]); i=getattr(self,'_hist_part',0)
                nxt=next((j for j in range(i+1,len(parts)) if str(parts[j]['path'])!=str(parts[i]['path'])),None) if 0<=i<len(parts) else None
                if getattr(self,'_history_video_mode',False) and nxt is not None:    # continue with the next recorded file
                    self._history_load_part(nxt,0,True); return
                if hasattr(self,'history_audio_state'): self.history_audio_state.setText('播放完成')
        except Exception: pass

    def _history_setup_video(self, sid, live_start_epoch):
        """MP4 present -> play the MP4 (has sound) synced to the timeline; missing -> grey box, M4A as before."""
        parts=[]
        try: parts=self.video_parts_for(sid)
        except Exception: parts=[]
        self.history_video_parts=[dict(x,start_sec=max(0.0,x['start_epoch']-float(live_start_epoch or 0))) for x in parts]
        self._history_video_mode=bool(parts); self._hist_part=-1; self._hist_pending=None
        self.history_media_start_sec=getattr(self,'history_record_start_sec',0.0)
        if hasattr(self,'history_video'):
            self.history_video.set_available(bool(parts),'無影片提供（只保留音訊）' if self._history_audio_file(sid) else '無影片提供')
            self.history_video.set_snaps([])
            self._hist_snap_load(sid, live_start_epoch)                         # V0.6.62 只錄聲音的快照放在影片的位置（V0.7.07 有影片也讀：預設先看 20 張圖）
            self.history_video.force_snap = True; self._hist_jpg_paint()
        if parts:
            self.history_source_path=None          # no 150% gain copies for video
            self._history_load_part(0,0,False)
            if hasattr(self,'history_audio_state'): self.history_audio_state.setText(f'影片可用 · {len(parts)} 段 · {Path(parts[0]["path"]).name}')

    def _hist_snap_load(self, sid, live_start_epoch):
        self.__dict__['_hist_snap_args'] = (int(sid), live_start_epoch)
        gen = self.__dict__['_hist_snap_gen'] = self.__dict__.get('_hist_snap_gen', 0) + 1; ls = float(live_start_epoch or 0)
        def wk():
            try: L = self._snap_list(sid)
            except Exception: L = []
            if not L: return
            def lb(t, n):
                m = self._SNAP_RE.match(n)
                return datetime.fromtimestamp(t).strftime('%H:%M:%S') + (f' · {m.group(3)}%' if m and m.group(3) else '')
            items = [(t - ls, n, lb(t, n)) for t, n, p in L]
            def ui():
                v = getattr(self, 'history_video', None)
                if v is None or self.__dict__.get('_hist_snap_gen') != gen: return
                v.set_snaps(items, lambda n, sid=sid: self._snap_file(sid, n)); v.snap_at(getattr(self, 'history_current_live_sec', 0.0))
                if hasattr(self, 'history_audio_state') and not getattr(self, '_history_video_mode', False): self.history_audio_state.setText(self.history_audio_state.text() + f' · 📷 {len(items)} 張快照（點畫面左右翻）')
                self._hist_jpg_paint()
            self._ui_call.emit(ui)
        threading.Thread(target=wk, name='TikLiveSnapList', daemon=True).start()

    def _hist_jpg_paint(self):
        """V0.7.07 MP4/JPG 按鈕：字不變，看圖時換顏色；沒有影片或沒有圖時不顯示."""
        b = getattr(self, 'history_jpg_btn', None); v = getattr(self, 'history_video', None)
        if b is None or v is None: return
        try:
            show = bool(getattr(self, '_history_video_mode', False)) and bool(v.snaps); b.setVisible(show)
            b.setStyleSheet('QPushButton{background:#f0ad4e;color:#111;font-weight:800;border-radius:6px}' if show and v.force_snap else '')
        except RuntimeError: pass

    def _hist_snap_del(self, i):
        """V0.6.93 刪掉目前看的這一張快照／截圖（不用確認），接著顯示下一張."""
        v = getattr(self, 'history_video', None); sid = int(getattr(self, 'history_session_id', 0) or 0)
        if v is None or not sid or not (0 <= i < len(v.snaps)): return
        name = v.snaps[i][1]; r = self._snap_delete(sid, name)
        if not r.get('ok'): self.statusBar().showMessage(r.get('message', ''), 4000); return
        L = list(v.snaps); L.pop(i); res = v._snap_res; v.set_snaps(L, res)
        if L: v.snap_hold(min(i, len(L) - 1))
        self.statusBar().showMessage(f'已刪除這一張（剩 {len(L)} 張）', 3000)

    def _hist_snap_step(self, d):
        v = getattr(self, 'history_video', None)
        if v is None or not v.snaps: return
        i = v._snap_i if v._snap_i >= 0 else v.snap_index(getattr(self, 'history_current_live_sec', 0.0)); j = max(0, min(len(v.snaps) - 1, i + int(d)))
        if j == i: self.statusBar().showMessage('已經是第一張快照' if d < 0 else '已經是最後一張快照', 2000); return
        playing = self.history_player.playbackState() == QMediaPlayer.PlaybackState.PlayingState
        t = max(0.0, float(v.snaps[j][0]))
        self._history_seek_live(t, recorded=True, autoplay=playing); v.snap_hold(j)

    def _history_load_part(self, i, pos_ms, autoplay):
        parts=getattr(self,'history_video_parts',[])
        if not (0<=i<len(parts)): return
        p=parts[i]; self._hist_part=i; self.history_media_start_sec=p['start_sec']
        pos_ms=float(pos_ms)+float(p.get('offset',0) or 0)*1000      # V0.4.96 parts merged into one MP4
        cur=self.history_player.source().toLocalFile() if self.history_player.source().isLocalFile() else ''
        if str(Path(cur))!=str(Path(p['path'])):
            self._hist_pending=(max(0,int(pos_ms)),bool(autoplay))
            self.history_player.setSource(QUrl.fromLocalFile(str(p['path'])))
        else:
            self.history_player.setPosition(max(0,int(pos_ms)))
            if autoplay: self.history_player.play()

    def _history_video_seek(self, live_sec, autoplay):
        """Pick the part that covers live_sec and seek inside it. Returns False when no part covers it."""
        parts=getattr(self,'history_video_parts',[])
        if not parts: return False
        idx=None
        for i,p in enumerate(parts):
            end=(p['end_epoch']-p['start_epoch']) if p.get('end_epoch') else 10**9
            if p['start_sec']<=live_sec<=p['start_sec']+end+1: idx=i
        if idx is None:
            later=[i for i,p in enumerate(parts) if p['start_sec']>live_sec]
            if not later: return False
            idx=later[0]; live_sec=parts[idx]['start_sec']
        offset=float(self.history_offset_spin.value()) if hasattr(self,'history_offset_spin') else 0.0
        self._history_load_part(idx,(live_sec-parts[idx]['start_sec']+offset)*1000,autoplay)
        return True

    def _history_set_volume(self, value):
        """Adjust playback volume without rebuilding/reloading the media on every slider tick.
        0-100% uses the original media. 101-150% uses one prebuilt 150% gain copy and
        scales QAudioOutput so dragging the slider never launches FFmpeg synchronously.
        """
        try:
            v=max(0,min(150,int(value)))
            self.history_volume_boost=v/100.0
            if hasattr(self,'history_volume_label'): self.history_volume_label.setText(f'{v}%')
            if getattr(self,'_history_video_mode',False):        # video: plain volume (max 100%)
                self.history_audio_out.setVolume(min(v,100)/100.0); return
            if v<=100:
                self.history_audio_out.setVolume(v/100.0)
                target=getattr(self,'history_source_path',None)
            else:
                gain_path=getattr(self,'history_gain_path',None)
                if gain_path and Path(gain_path).exists():
                    self.history_audio_out.setVolume(v/150.0)
                    target=gain_path
                else:
                    # Gain copy is prepared in the background when the history page opens.
                    # Never block the UI while the user drags the control.
                    self.history_audio_out.setVolume(1.0)
                    target=None
                    if hasattr(self,'history_audio_state'):
                        self.history_audio_state.setText(f'音量 {v}% · 正在準備增益音檔…')
                    self._history_prepare_gain_source(150, background_only=True)
            current=self.history_player.source().toLocalFile() if self.history_player.source().isLocalFile() else ''
            if target and str(Path(target)) != str(Path(current)):
                pos=self.history_player.position()
                playing=self.history_player.playbackState()==QMediaPlayer.PlaybackState.PlayingState
                self.history_player.setSource(QUrl.fromLocalFile(str(target)))
                self.history_player.setPosition(pos)
                if playing: self.history_player.play()
        except Exception:
            pass

    def _history_prepare_gain_source(self, value, background_only):
        src=getattr(self,'history_source_path',None)
        if not src or not Path(src).exists(): return
        gain=max(1.01,min(1.5,float(value)/100.0))
        token='1.50'
        if getattr(self,'history_gain_token',None)==token and getattr(self,'history_gain_path',None) and Path(self.history_gain_path).exists():
            return
        self.history_gain_token=token
        out=Path(src).with_name(Path(src).stem+'.gain150.m4a')
        if out.exists() and out.stat().st_size>0:
            self.history_gain_path=Path(out)
            if hasattr(self,'history_volume_slider') and self.history_volume_slider.value()>100:
                self.history_audio_out.setVolume(self.history_volume_slider.value()/150.0)
            return
        ff=self._experiment_ffmpeg() if hasattr(self,'_experiment_ffmpeg') else None
        if not ff: return
        def worker():
            cmd=[ff,'-y','-hide_banner','-loglevel','error','-i',str(src),'-vn','-af','volume=1.50','-c:a','aac','-b:a','48k','-movflags','+faststart',str(out)]
            try:
                r=subprocess.run(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=1800,**self._experiment_no_window_kwargs())
                if r.returncode==0 and out.exists() and out.stat().st_size>0:
                    self._ui_call.emit(lambda p=out:self._history_gain_ready(p))
            except Exception:
                pass
        threading.Thread(target=worker,daemon=True).start()

    def _history_gain_ready(self, path):
        self.history_gain_path=Path(path)
        try:
            v=int(self.history_volume_slider.value()) if hasattr(self,'history_volume_slider') else 80
            if v>100:
                pos=self.history_player.position(); playing=self.history_player.playbackState()==QMediaPlayer.PlaybackState.PlayingState
                self.history_audio_out.setVolume(v/150.0)
                self.history_player.setSource(QUrl.fromLocalFile(str(path)))
                self.history_player.setPosition(pos)
                if playing: self.history_player.play()
            if hasattr(self,'history_audio_state'):
                self.history_audio_state.setText(f'音檔可用 · {Path(path).name}')
        except Exception:
            pass

    def _history_context_menu(self, table_key, view, pos):
        """Context menu for every historical event row: seek or seek+play."""
        try:
            proxy=view.model()
            pidx=view.indexAt(pos)
            if not pidx.isValid(): return
            src=proxy.mapToSource(pidx)
            if not src.isValid(): return
            events=getattr(self,'history_table_events',{}).get(table_key,[])
            sr=src.row()
            if sr<0 or sr>=len(events): return
            ev=events[sr]; live=float(ev.get('live_sec',0.0) or 0.0)
            label=ev.get('label','事件')
            menu=QMenu(view)
            a=menu.addAction(f'▶ 跳轉至 {self._experiment_hms(live)}')
            b=menu.addAction(f'▶ 跳轉並播放 {self._experiment_hms(live)}')
            chosen=menu.exec(view.viewport().mapToGlobal(pos))
            if chosen is a: self._history_seek_live(live, recorded=live>=getattr(self,'history_record_start_sec',0), autoplay=False)
            elif chosen is b: self._history_seek_live(live, recorded=live>=getattr(self,'history_record_start_sec',0), autoplay=True)
        except Exception as e:
            try: self.statusBar().showMessage('歷史事件跳轉失敗：'+str(e))
            except Exception: pass

    def _history_row_live_sec(self, view, idx):
        info=self.history_table_events.get(str(view.property('hist_key') or ''),{}) if hasattr(self,'history_table_events') else {}
        try:
            r=view.model().mapToSource(idx).row() if hasattr(view.model(),'mapToSource') else idx.row()
            ev=info.get('events',[])
            return float(ev[r]['live_sec']) if 0<=r<len(ev) else None
        except Exception: return None

    def _history_row_menu(self, view, pos):
        if self.view_context!='history': return
        idx=view.indexAt(pos)
        if not idx.isValid(): return
        live=self._history_row_live_sec(view,idx)
        if live is None: return
        live=max(0.0,min(float(getattr(self,'history_total_sec',live) or live),live))
        m=QMenu(self)
        a_go=m.addAction(f'⏩ 跳到這個時間　{self._history_real_clock(live)}（直播 {self._experiment_hms(live)}）')
        a_pre=m.addAction('⏪ 跳到前 10 秒並播放（看前因後果）')
        a_stay=m.addAction('⏸ 跳過去但不播放')
        ch=m.exec(view.viewport().mapToGlobal(pos))
        if ch is None: return
        target=max(0.0,live-10) if ch is a_pre else live
        recorded=target>=float(getattr(self,'history_record_start_sec',0) or 0)
        self._history_seek_live(target,recorded=recorded,autoplay=(ch is not a_stay) and recorded)
        try: self._history_refresh_lower_tables(target,force=True)
        except Exception: pass

    def _history_make_divider(self, view, key):
        old=getattr(self,'history_dividers',{}).pop(key,None)
        if old is not None:
            try: old.hide(); old.deleteLater()
            except Exception: pass
        if key in self._HISTORY_NO_DIVIDER: return
        ov=QLabel(view.viewport())
        ov.setObjectName('history_divider')
        ov.setAlignment(Qt.AlignCenter)
        ov.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        ov.setStyleSheet(f"QLabel#history_divider{{background:{THEME['divider_bg']};color:#2b9be0;border:1px solid #2b8ab8;border-radius:3px;padding:0 8px;font-size:9pt;font-weight:600;}}")
        ov.show()
        self.history_dividers[key]=ov
        self._position_history_divider(view,key)

    def _history_update_dividers_and_scroll(self, sec, force):
        """V0.4.71: past events fill the table; the 目前時間 bar sits on the second-to-last visible row and
        covers the first future event, so at most one future row is visible below it.
        V0.4.72: a table the user scrolled away from (bar off screen) is released and no longer follows;
        moving the timeline (force) brings every table back to the current time."""
        if not hasattr(self,'history_table_events'): return
        from bisect import bisect_left
        self._hist_autoscroll=True
        try:
            for key, info in self.history_table_events.items():
                view=info.get('view'); events=info.get('events',[])
                if view is None or key=='like': continue
                if force: info['follow']=True
                times=info.get('times',[])
                idx=bisect_left(times,float(sec or 0)) if times else 0      # first event after the timeline
                proxy=view.model(); source_model=proxy.sourceModel() if hasattr(proxy,'sourceModel') else None
                if source_model is None: continue
                def prow_of(r):
                    r=max(0,min(source_model.rowCount()-1,r))
                    pi=proxy.mapFromSource(source_model.index(r,0)); return pi.row() if pi.isValid() else r
                target=prow_of(idx)
                moved=force or target!=info.get('target')
                info['target']=target
                if key in self._HISTORY_NO_DIVIDER:
                    if info.get('follow',True) and moved:
                        if idx>0: view.scrollTo(proxy.index(prow_of(idx-1),0),QAbstractItemView.PositionAtBottom)
                        else: view.scrollToTop()
                    continue
                if info.get('follow',True) and moved:
                    rh=max(18,int(view.verticalHeader().defaultSectionSize()))
                    n=max(3,view.viewport().height()//rh)                         # fully visible rows
                    top=max(0,target-(n-2))
                    sb=view.verticalScrollBar(); sb.setValue(min(sb.maximum(),top))
                ov=getattr(self,'history_dividers',{}).get(key)
                if ov is not None:
                    ov.setText(f'──── 目前時間 {self._history_real_clock(float(sec or 0))} · {self._experiment_hms(float(sec or 0))} ────')
                    self._position_history_divider(view,key,target)
        finally:
            self._hist_autoscroll=False

    def _history_user_scrolled(self, view):
        """Manual scroll: release the table while its 目前時間 row is off screen; follow again once it is back."""
        if getattr(self,'_hist_autoscroll',False) or self.view_context!='history': return
        key=view.property('hist_key')
        info=getattr(self,'history_table_events',{}).get(key)
        if not info: return
        target=info.get('target')
        if target is None: return
        y=view.rowViewportPosition(target); h=view.rowHeight(target) or 18
        visible=y>=0 and y+h<=view.viewport().height()
        info['follow']=visible
        if key not in self._HISTORY_NO_DIVIDER: self._position_history_divider(view,key,target)

    def _history_refresh_lower_tables(self, sec, force):
        """Fast historical view: load each session's five complete event streams once, then only seek/scroll."""
        if self.view_context!='history': return
        sid=getattr(self,'history_session_id',None)
        if not sid: return
        # First call for a session builds the complete in-memory cache. Subsequent timeline moves do no SQL.
        if getattr(self,'history_cache_session',None)!=int(sid):
            self._history_load_event_cache(int(sid))
        self._history_update_dividers_and_scroll(float(sec or 0), force=force)
        try:
            if not force and getattr(self,'history_player',None) is not None and self.history_player.playbackState()==QMediaPlayer.PlaybackState.PlayingState: self._gfx_replay(sec)
        except Exception: pass

    def _history_cache_fetch(self, sid):
        """TK_V0.8.34.035 回放下方表格要的資料（字幕＋5 種事件），可以在背景執行緒讀."""
        try: segs=sorted(self._stt_sub(sid).get('segs') or [],key=lambda x:float(x[0]))
        except Exception: segs=None
        con=None
        try:
            con=sqlite3.connect(DB_PATH); con.execute('PRAGMA busy_timeout=5000')
            comments=con.execute('SELECT ts,live_sec,username,nickname,comment FROM comments WHERE session_id=? ORDER BY live_sec,ts,id',(sid,)).fetchall()
            gifts=con.execute('SELECT ts,live_sec,username,nickname,gift_name,count,diamonds,gift_id FROM gifts WHERE session_id=? ORDER BY live_sec,ts,id',(sid,)).fetchall()
            songs=con.execute('SELECT ts,live_sec,username,nickname,song FROM songs WHERE session_id=? ORDER BY live_sec,ts,id',(sid,)).fetchall()
            joins=con.execute('SELECT ts,live_sec,username,nickname FROM joins WHERE session_id=? ORDER BY live_sec,ts,id',(sid,)).fetchall()
            likes=con.execute('SELECT ts,live_sec,username,nickname,count,room_total FROM likes WHERE session_id=? ORDER BY live_sec,ts,id',(sid,)).fetchall()
        finally:
            if con:
                try: con.close()
                except Exception: pass
        out={'sid':int(sid),'t':time.time(),'segs':segs,'rows':(comments,gifts,songs,joins,likes)}
        try: out['built']=self._history_rows_build(comments,gifts,songs,joins,likes)   # TK_V0.8.34.036 表格每一列也先排好
        except Exception: pass
        return out

    def _history_load_event_cache(self, sid):
        pf=self.__dict__.pop('_hist_prefetch',None)                             # TK_V0.8.34.035 背景已經讀好（開歷史場次時一起讀）就直接用；沒有才當場讀
        if not (pf and pf.get('sid')==int(sid) and time.time()-float(pf.get('t') or 0)<120): pf=self._history_cache_fetch(sid)
        segs=pf.get('segs')
        if segs is not None:                                                    # V0.6.52 語音轉字幕（這場有轉過才有）
            self._hist_subs=segs; self._hist_sub_t=[float(x[0]) for x in segs]; self._hist_sub_v='0'; self._hist_sub_vsid=int(sid)
        else: self._hist_subs=[]; self._hist_sub_t=[]
        try: self._hist_sub_btn_update()
        except Exception: pass
        comments,gifts,songs,joins,likes=pf['rows']
        self._gfx_hist_rows=gifts; self._gfx_hist_times=[float(r[1] or 0.0) for r in gifts]; self._gfx_hist_t=None      # V0.6.46 回放送禮動畫
        B=pf.get('built') or {}
        def build(key, rows, formatter, view):
            if key in B:                                                        # TK_V0.8.34.036 背景排好的
                out,tt=B[key]; events=[{'live_sec':t_,'label':o_} for t_,o_ in zip(tt,out)]
                view.model().sourceModel().replace_rows(out,prepared=True)
            else:
                events=[]; out=[]
                for r in rows:
                    live=float(r[1] or 0.0)
                    out.append(formatter(r)); events.append({'live_sec':live,'label':out[-1]})
                view.model().sourceModel().replace_rows(out)
            # Keep chronological order and avoid proxy sorting/filtering surprises for the history controller.
            proxy=view.model(); proxy.setDynamicSortFilter(True)
            self.history_table_events[key]={'events':events,'times':[e['live_sec'] for e in events],'view':view,'follow':True,'target':None}
            view.setProperty('hist_key',key)
            if not getattr(view,'_hist_scroll_hooked',False):
                view._hist_scroll_hooked=True
                view.verticalScrollBar().valueChanged.connect(lambda _v,vw=view: self._history_user_scrolled(vw))
            if not getattr(view,'_hist_menu_hooked',False):      # V0.5.06 right-click a row -> jump the timeline there
                view._hist_menu_hooked=True; view.setContextMenuPolicy(Qt.CustomContextMenu)
                view.customContextMenuRequested.connect(lambda pos,vw=view: self._history_row_menu(vw,pos))
            self._history_make_divider(view,key)
        build('chat',comments,lambda r:[fmt_real_sec(r[0]),r[3] or r[2] or '',r[4] or ''],self.dash_chat.view)
        build('gift',gifts,lambda r:[fmt_real_sec(r[0]),r[3] or r[2] or '',f'{r[4] or ""} × {int(r[5] or 1)}',r[6] if r[6] is not None else '—'],self.dash_gift.view)
        build('song',songs,lambda r:[fmt_real_sec(r[0]),r[3] or r[2] or '',_song_disp(r[4])],self.dash_song.view)
        # V0.5.02 history 點讚: one row per person, all of their likes added up, most first
        if 'like' in B: self.dash_like.model.replace_rows(B['like'],prepared=True)
        else:
            tot={}; nick={}
            for r in likes:
                k=str(r[2] or r[3] or ''); tot[k]=tot.get(k,0)+int(r[4] or 1); nick[k]=r[3] or r[2] or ''
            like_rows=[[nick[k],f'{n:,}'] for k,n in sorted(tot.items(),key=lambda kv:-kv[1])]
            self.dash_like.model.replace_rows(like_rows)
        self.history_table_events['like']={'events':[],'times':[],'view':self.dash_like.view,'follow':False,'target':None}
        self.dash_like.proxy.set_sort(1,True); self.dash_like.view.scrollToTop()
        self._set_like_title('點讚')
        # V0.5.02 IN = how many times this person has entered so far in this live (1st, 2nd, ...)
        seen={}
        def join_row(r):
            k=str(r[2] or r[3] or ''); seen[k]=seen.get(k,0)+1
            return [fmt_real_sec(r[0]),r[3] or r[2] or '',str(seen[k])]
        build('join',joins,join_row,self.dash_join.view)
        self.history_cache_session=int(sid)

    def _hist_actions_row(self, root, sid, u, on_lv):
        """V0.6.86 回放頁也可以：選保存等級（L-2…L+2，跟影片快速瀏覽同一份）、這位改只錄聲音／恢復錄影、刪除（這場 MP4／這位所有 MP4／直播間所有訊息）."""
        fr = QFrame(); fr.setObjectName('panel'); hl = QHBoxLayout(fr); hl.setContentsMargins(7, 3, 7, 3); hl.setSpacing(5)
        lvn = lambda k: ((f'L{k:+d}' if k else 'L0') + f' {self.HIST_LV[k][0]}')
        lvc = QComboBox(); lvc.setToolTip('保存等級：LEVEL -2 可丟 …… LEVEL 2 保存（跟影片快速瀏覽同一份）'); lvc.addItem('保存等級', None)
        for k in (-2, -1, 0, 1, 2): lvc.addItem(lvn(k), k); lvc.setItemData(lvc.count() - 1, QColor(self.HIST_LV[k][1]), Qt.ForegroundRole)
        hl.addWidget(lvc)
        def paint(lv):
            lvc.blockSignals(True); i = lvc.findData(lv) if lv is not None else 0; lvc.setCurrentIndex(i if i >= 0 else 0); lvc.blockSignals(False)
            c = self.HIST_LV[lv][1] if lv is not None else ''
            lvc.setStyleSheet(f'QComboBox{{border:2px solid {c};color:{c};font-weight:800;border-radius:6px;padding:2px 8px}}' if c else '')
        def pick(_i):
            lv = lvc.currentData()
            r = self._snote_set(sid, None, lv)
            if r.get('ok') is False: QMessageBox.information(self, '保存等級', r.get('message', '沒有存成功'))
            try: paint(self._snote_get(sid).get('lv'))
            except Exception: paint(lv)
            if on_lv:
                try: on_lv(lv)
                except Exception: pass
            self.statusBar().showMessage(f'#{sid:05d} 保存等級：' + (lvn(lv) if lv is not None else '已取消'), 4000)
        lvc.activated.connect(pick)
        cc = QComboBox(); cc.setMinimumWidth(150); cc.setToolTip('這位主播的分類（MP4 會在背景搬到分類資料夾）；最後一個可以新增分類／資料夾'); hl.addWidget(cc)
        def cat_fill():
            cc.blockSignals(True); cc.clear(); cc.addItem('🗂 未分類', '')
            for c_ in self._cats(): cc.addItem('🗂 ' + c_['name'], c_['id'])
            cc.addItem('＋ 新增分類（資料夾）…', '__new'); cur = self._cat_of().get(u, '')
            i = cc.findData(cur); cc.setCurrentIndex(i if i >= 0 else 0); cc.setEnabled(bool(u)); cc.blockSignals(False)
        def cat_pick(idx):
            cid = cc.itemData(idx)
            if not u: return
            if cid == '__new':
                nm, ok = QInputDialog.getText(self, '新增分類', '新分類的名字（也是影片庫裡放 MP4 的資料夾名稱）：')
                nm = str(nm or '').strip()
                if not ok or not nm: cat_fill(); return
                res = self._web_cats_add(json.dumps({'name': nm}).encode('utf-8'))
                if not res.get('ok'): QMessageBox.warning(self, '新增分類', res.get('message', '沒有成功')); cat_fill(); return
                cid = res['id']
            if cid == self._cat_of().get(u, ''): cat_fill(); return
            self._cat_assign(u, cid); cat_fill()
        cc.activated.connect(cat_pick); cat_fill(); hl.addSpacing(12)
        nvb = QPushButton(''); hl.addWidget(nvb)
        def nv_paint():
            on = u in getattr(self, 'novideo_streamers', set()); nvb.setText('🎬 恢復錄影片' if on else '🎧 這位改只錄聲音')
            nvb.setToolTip('這位目前只錄聲音，按一下可以恢復錄影片' if on else '照常監控，只錄 M4A、不錄 MP4（下播後只留 20 張截圖）')
        def release():
            try: self.history_player.stop(); self.history_player.setSource(QUrl())         # 放開 MP4，才刪得掉
            except Exception: pass
        def nv_click():
            if not u: return
            if u in getattr(self, 'novideo_streamers', set()):
                if QMessageBox.question(self, '只錄聲音', f'「{self.streamer_names.get(u, u)}」要恢復錄影片嗎？（下次開播開始錄 MP4）') == QMessageBox.Yes:
                    QMessageBox.information(self, '只錄聲音', self._set_novideo([u], False, False)['message'])
            else:
                release(); self._novideo_quick(u)
            nv_paint()
        nvb.clicked.connect(nv_click); nv_paint()
        db = QPushButton('🗑 刪除…'); db.setStyleSheet('QPushButton{color:#ff6577}'); hl.addWidget(db)
        def del_menu():
            if not u: return
            m = QMenu(self); a1 = m.addAction('🎞 刪除這場直播的 MP4（紀錄、錄音保留）'); aa = m.addAction(f'🎞 刪除 @{u} 所有 MP4（紀錄、錄音保留）'); m.addSeparator()
            ap = m.addAction(f'⛔ 刪除直播間所有訊息（@{u} 全部紀錄＋檔案，移除監控）')
            ch = m.exec(db.mapToGlobal(QPoint(0, db.height())))
            if ch is a1: release(); self.delete_videos_dialog(u, sid)
            elif ch is aa: release(); self.delete_videos_dialog(u, 0)
            elif ch is ap: release(); self.delete_streamer_purge_dialog(u)
        db.clicked.connect(del_menu); hl.addStretch()
        try: paint(self._snote_get(sid).get('lv'))
        except Exception: paint(None)
        root.addWidget(fr)

    def _hist_strip_mount(self, root, sid):
        hs = HistStrip(); self.history_strip = hs; hs.total = float(getattr(self, 'history_total_sec', 0) or 1)
        try: h = int(self.ui_settings.value('hist_strip_h', 104) or 104); hs.setFixedHeight(max(56, min(360, h)))
        except Exception: pass
        hs.on_height = lambda h: self.ui_settings.setValue('hist_strip_h', int(h))
        hs.cur_fn = lambda: float(getattr(self, 'history_current_live_sec', 0) or 0)
        hs.total_fn = lambda: float(getattr(self, 'history_total_sec', 0) or 1)
        def seek(t):
            try: playing = self.history_player.playbackState() == QMediaPlayer.PlaybackState.PlayingState
            except Exception: playing = False
            self._history_seek_live(t, recorded=True, autoplay=playing)
        hs.seekRequested.connect(seek)
        cache = {}; want = set()
        def thumb(t):
            pm = cache.get(t)
            if pm is None and t not in want and len(want) < 3:
                want.add(t)
                def wk(t=t):
                    try: pth = self._hist_thumb(sid, t)
                    except Exception: pth = None
                    def done(pth=pth, t=t):
                        want.discard(t)
                        try:
                            cache[t] = QPixmap(str(pth)) if pth is not None else QPixmap()
                            if len(cache) > 1500: cache.pop(next(iter(cache)), None)
                            hs.update()
                        except RuntimeError: pass
                    self._ui_call.emit(done)
                threading.Thread(target=wk, daemon=True).start()
            return pm
        hs.thumb_fn = thumb
        def wk2():
            try: R = [r[:2] for r in self._hist_ranges(sid)]
            except Exception: R = []
            def done(R=R):
                try: hs.ranges = R; hs.total = max(hs.total, float(getattr(self, 'history_total_sec', 0) or 1)); hs.update()
                except RuntimeError: pass
            self._ui_call.emit(done)
        threading.Thread(target=wk2, daemon=True).start()
        root.addWidget(hs)

    def _history_live_epoch(self, sid, started):
        try:
            con=sqlite3.connect(DB_PATH); r=con.execute('SELECT live_start_epoch FROM sessions WHERE id=?',(int(sid),)).fetchone(); con.close()
            if r and r[0] is not None: return float(r[0])
        except Exception: pass
        try: return datetime.fromisoformat(str(started)).timestamp()
        except Exception: return time.time()

    def _hist_sub_ver_menu(self, pos):
        """V0.6.81 右鍵「字幕」：同一場的字幕版本（切換比較、設為預設、刪除舊版本）."""
        sid = getattr(self, 'history_session_id', None)
        if not sid: return
        V = _stt_versions(int(sid)); cur = str(getattr(self, '_hist_sub_v', '0') or '0')
        if getattr(self, '_hist_sub_vsid', None) != int(sid): cur = '0'
        m = QMenu(self)
        if not V: m.addAction('這場還沒有字幕').setEnabled(False)
        acts = []
        for i, x in enumerate(V):
            lbl = ('★ 預設' if x['active'] else f'版本 {i + 1}') + f"　{datetime.fromtimestamp(x['t']).strftime('%m/%d %H:%M') if x['t'] else ''} 轉的　{x['n']} 句" + ('　防重複' if (x.get('opt') or {}).get('anti') else '')
            a = m.addAction(('▶ ' if x['v'] == cur else '　') + lbl); acts.append((a, x['v']))
        a_use = a_del = None
        if cur != '0' and len(V) > 1:
            m.addSeparator(); a_use = m.addAction('✔ 把正在看的這個設為預設'); a_del = m.addAction('🗑 刪除正在看的這個版本')
        m.addSeparator(); a_re = m.addAction('🔁 用現在的設定再轉一次（多一個版本來比較）')
        ch = m.exec(self.history_sub_btn.mapToGlobal(pos if pos is not None else QPoint(0, self.history_sub_btn.height())))
        if ch is None: return
        def show(v):
            segs = sorted(self._stt_sub(int(sid), v).get('segs') or [], key=lambda x: float(x[0]))
            self._hist_subs = segs; self._hist_sub_t = [float(x[0]) for x in segs]; self._hist_sub_v = v; self._hist_sub_vsid = int(sid)
            try: self._hist_sub_btn_update()
            except Exception: pass
            self.statusBar().showMessage(f'字幕：正在看{"預設" if v == "0" else "舊版本"}（{len(segs)} 句）', 5000)
        for a, v in acts:
            if ch is a: show(v); return
        if ch is a_re: self.statusBar().showMessage(self._stt_add([int(sid)]).get('message', ''), 8000); return
        if a_use is not None and ch is a_use:
            r = self._stt_ver_use(int(sid), cur); QMessageBox.information(self, '字幕版本', r.get('message', ''))
            if r.get('ok'): show('0')
        elif a_del is not None and ch is a_del:
            if QMessageBox.question(self, '字幕版本', '刪除正在看的這個版本的字幕？（預設的那個不會動）') != QMessageBox.Yes: return
            r = self._stt_ver_del(int(sid), cur); QMessageBox.information(self, '字幕版本', r.get('message', ''))
            if r.get('ok'): show('0')

    def _hist_sub_btn_update(self):
        b=getattr(self,'history_sub_btn',None)
        if b is None: return
        n=len(getattr(self,'_hist_subs',None) or [])
        if n: b.setText('字幕 開' if b.isChecked() else '字幕 關'); b.setToolTip(f'這場有 {n} 句字幕（語音轉字幕），點一下開／關；右鍵：字幕版本（轉過好幾次時可以切換、比較、刪掉）')
        else: b.setText('📝 轉字幕'); b.setToolTip('這場還沒有字幕：點一下加入「影片工作區 → 語音轉字幕」排隊')

    def _hist_sub_clicked(self):
        b=self.history_sub_btn
        if not (getattr(self,'_hist_subs',None) or []):
            b.setChecked(not b.isChecked()); sid=getattr(self,'history_session_id',None)
            if not sid: return
            if QMessageBox.question(self,'語音轉字幕','這一場還沒有字幕。\n要把這場的聲音轉成字幕嗎？（用電腦的 CPU，1 小時大約要 30～120 分鐘，進度在「影片工作區 → 語音轉字幕」）')!=QMessageBox.Yes: return
            QMessageBox.information(self,'語音轉字幕',self._stt_add([int(sid)])['message']); return
        self.ui_settings.setValue('hist_subs','1' if b.isChecked() else '0'); self._hist_sub_btn_update()
        self._hist_sub_paint(getattr(self,'history_current_live_sec',0.0))

    def _hist_sub_paint(self, sec):
        v=getattr(self,'history_video',None); segs=getattr(self,'_hist_subs',None) or []
        if v is None: return
        b=getattr(self,'history_sub_btn',None); txt=''
        if segs and (b is None or b.isChecked()):
            from bisect import bisect_right
            i=bisect_right(self._hist_sub_t,float(sec))-1
            if i>=0:
                a,e,tx=segs[i][:3]
                if float(sec)<=_sub_show_end(a,e,tx): txt=tx
        v.set_sub(txt)

    def _sanom_scan(self, auto):
        st = _sanom_state()
        if st['running']: return {'ok': False, 'message': '正在偵測中'}
        st.update(running=True, stop=False, done=0, total=0, msg='準備中…')
        busy = self._busy_session_ids(); names = dict(self.streamer_names)
        def prog(i, n): st['done'] = i; st['total'] = n; st['msg'] = f'檢查中 {i}/{n} 場'
        def work():
            try: work_()
            except Exception as ex: st['msg'] = f'偵測失敗：{type(ex).__name__}: {ex}'
            finally: st['running'] = False                                      # TK_V0.8.34.019 出錯也一定放開（不會一直「正在偵測中」）
        def work_():
            rows = None; err = ''
            try: rows, n = scan_session_durations(DB_PATH, busy, self._sanom_media_ends(), names, prog, lambda: st.get('stop'))
            except Exception as ex: err = f'{type(ex).__name__}: {ex}'; n = 0
            if rows is not None:
                bk = _sanom_backups()
                for r in rows: r['fixed'] = False; r['undo'] = int(r['sid']) in bk and not bk[int(r['sid'])].get('undone')
                st.update(rows=rows, t=time.time(), checked=n, msg=f'檢查了 {n} 場（超過 2 小時或沒有結束時間的），找到 {len(rows)} 場異常')
                try:
                    p = _sanom_dir() / 'session_anomalies.json'; p.parent.mkdir(parents=True, exist_ok=True); t = p.with_suffix('.tmp')
                    t.write_text(json.dumps({'t': st['t'], 'rows': rows, 'checked': n}, ensure_ascii=False), encoding='utf-8'); os.replace(t, p)
                except Exception: pass
                fixable = [r for r in rows if 'end' in r['kinds']]
                try: self._wd_log(f'場次時長偵測{"（更新後自動）" if auto else ""}：檢查 {n} 場，異常 {len(rows)} 場（可修正 {len(fixable)} 場）')
                except Exception: pass
                if fixable:
                    try: self._ui_call.emit(lambda k=len(fixable): self._anom('sess_dur', 'warn', '場次時長異常', f'{k} 場的時長不合理（例如連線假活著，顯示十幾、二十小時）',
                                                                          '到「歷史直播場次 → 🩺 偵測場次異常」看清單，勾選後修正（可以復原）'))
                    except Exception: pass
            else: st['msg'] = '偵測失敗：' + err
            st['running'] = False
        threading.Thread(target=work, name='TikLiveSessDur', daemon=True).start()
        return {'ok': True, 'message': '開始偵測'}

    def _sanom_media_ends(self):
        """{sid: 影片最後一段的結束時間} — 影片資料夾只列一次（不用每一場都去硬碟找）。"""
        ends = {}
        def take(sid, payload):
            for x in _plist((payload or {}).get('parts')):
                try:
                    if x.get('end_epoch'): ends[sid] = max(ends.get(sid, 0), float(x['end_epoch']))
                except Exception: pass
        rx = re.compile(r'session_(\d+)_')
        for root in self._video_roots():
            try:
                if not root.exists(): continue
                dirs = [root] + [d for d in root.iterdir() if d.is_dir() and not d.name.startswith('session_')]
                for top in dirs:
                    for d in top.iterdir():
                        m = rx.match(d.name)
                        if not m or not d.is_dir(): continue
                        try: take(int(m.group(1)), json.loads(session_meta_path(d).read_text(encoding='utf-8')))
                        except Exception: pass
            except Exception: pass
        try:
            for sid, v in (self._lib_index() or {}).items():
                for _jf, payload in v.get('video', []): take(int(sid), payload)
        except Exception: pass
        return ends

    def _sanom_fix(self, sids, kinds):
        """Worker thread. sids: which rows; kinds: which fixes ('end' 結束時間、'start' 開播時間)."""
        st = _sanom_state(); want = {int(x) for x in sids}; items = []
        for r in st['rows']:
            if int(r['sid']) not in want or r.get('fixed'): continue
            it = {'sid': int(r['sid']), 'expect': r.get('end_db')}
            if 'end' in kinds and r.get('new_end'): it['end'] = r['new_end']
            if 'start' in kinds and r.get('new_ls'): it['ls'] = r['new_ls']
            if it.get('end') or it.get('ls'): items.append(it)
        if not items: return {'ok': False, 'message': '沒有可以修正的項目（「開播時間」「中間沒有資料」只提示，不自動改）'}
        n, msgs = fix_session_durations(DB_PATH, items, self._busy_session_ids())
        done = {int(i['sid']) for i in items} - {int(m[1:6]) for m in msgs if m.startswith('#')}
        for r in st['rows']:
            if int(r['sid']) in done: r['fixed'] = True; r['undo'] = True
        try: self.__dict__.get('_web_rf_cache', {}).clear()
        except Exception: pass
        try: self._ui_call.emit(lambda: self._bg_refresh('sessions'))
        except Exception: pass
        self._wd_log(f'場次時長修正：{n} 場' + (f'（{"；".join(msgs[:5])}）' if msgs else ''))
        return {'ok': True, 'n': n, 'message': f'已修正 {n} 場' + (f'；{"；".join(msgs[:3])}' if msgs else '') + '。原本的時間有備份，可以按「復原」改回去。'}

    def _sanom_undo(self, sid):
        ok, msg = undo_session_duration(DB_PATH, int(sid), self._busy_session_ids())
        if ok:
            for r in _sanom_state()['rows']:
                if int(r['sid']) == int(sid): r['fixed'] = False; r['undo'] = False
            try: self.__dict__.get('_web_rf_cache', {}).clear()
            except Exception: pass
            try: self._ui_call.emit(lambda: self._bg_refresh('sessions'))
            except Exception: pass
            self._wd_log(f'場次時長修正復原：#{int(sid):05d}')
        return {'ok': ok, 'message': msg}
