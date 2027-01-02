"""V1.5.36 主程式瘦身：檔案總管、影片庫。
從 app.py 的 MainWindow 原封不動搬出來，第一次用到才載入（app.py 的 _lz）；全域變數用的是 app.py 的。
改這裡的函式內容可以直接改；要加參數，app.py 那一行也要一起改（預設值寫在 app.py）。
"""
from __future__ import annotations


class MainWindow:
    def open_novideo_dialog(self, preselect):
        dlg=QDialog(self); dlg.setWindowTitle('只錄聲音的主播'); dlg.resize(760,640); l=QVBoxLayout(dlg)
        info=QLabel('勾選的主播：照常監控（留言、禮物、進場、數據都記），只錄 M4A 聲音、不錄 MP4。之後要看畫面隨時可以改回來。'); info.setWordWrap(True); l.addWidget(info)
        r=QHBoxLayout(); q=QLineEdit(); q.setPlaceholderText('搜尋主播'); r.addWidget(q,1); cb=QComboBox(); cb.addItem('全部分類',''); cb.addItem('○ 未分類','none')
        for c in self._cats(): cb.addItem(c['name'],c['id'])
        r.addWidget(cb); l.addLayout(r)
        tbl=QTableWidget(0,4); tbl.setHorizontalHeaderLabels(['勾選','主播','目前','已存的 MP4']); tbl.verticalHeader().setVisible(False); tbl.setEditTriggers(QAbstractItemView.NoEditTriggers)
        tbl.horizontalHeader().setSectionResizeMode(1,QHeaderView.Stretch); l.addWidget(tbl,1)
        dele=QCheckBox('同時刪除這些主播已經存的 MP4（M4A 錄音、聊天、禮物都保留；直播中的那一場不刪）'); l.addWidget(dele)
        r2=QHBoxLayout(); b_all=QPushButton('全選（目前列出的）'); b_none=QPushButton('全不選'); b_on=QPushButton('🎧 勾選的改成只錄聲音'); b_on.setObjectName('start'); b_off=QPushButton('🎬 勾選的恢復錄影片'); b_x=QPushButton('關閉')
        for b in (b_all,b_none,b_on,b_off): r2.addWidget(b)
        r2.addStretch(); r2.addWidget(b_x); l.addLayout(r2)
        st={'rows':[],'sel':set(preselect or [])}
        def fill():
            qq=q.text().strip().lower(); f=cb.currentData() or ''
            R=[x for x in st['rows'] if (not qq or qq in x['u'].lower() or qq in str(x['name']).lower()) and (not f or (not x['cat'] if f=='none' else x['cat']==f))]
            st['shown']=R; tbl.setRowCount(len(R))
            for i,x in enumerate(R):
                ck=QTableWidgetItem(); ck.setFlags(Qt.ItemIsUserCheckable|Qt.ItemIsEnabled); ck.setCheckState(Qt.Checked if x['u'] in st['sel'] else Qt.Unchecked); tbl.setItem(i,0,ck)
                tbl.setItem(i,1,QTableWidgetItem(f"{x['name']}  @{x['u']}"+('  ● 直播中' if x['live'] else '')))
                tbl.setItem(i,2,QTableWidgetItem('🎧 只錄聲音' if x['nv'] else '🎬 錄影片'))
                tbl.setItem(i,3,QTableWidgetItem(f"{x['mp4']/1e9:.1f} GB" if x['mp4']>=1e8 else (f"{x['mp4']/1e6:.0f} MB" if x['mp4'] else '—')))
            tbl.resizeColumnsToContents(); tbl.horizontalHeader().setSectionResizeMode(1,QHeaderView.Stretch)
        def load():
            ro=self._roster_ids()
            def wk():
                try: R=self._novideo_info(ro)['rows']
                except Exception: R=[]
                self._ui_call.emit(lambda R=R: (st.__setitem__('rows',R),fill()))
            threading.Thread(target=wk,daemon=True).start()
        def on_change(it):
            if it.column()!=0: return
            i=it.row()
            if 0<=i<len(st.get('shown',[])):
                u=st['shown'][i]['u']; (st['sel'].add(u) if it.checkState()==Qt.Checked else st['sel'].discard(u))
        tbl.itemChanged.connect(on_change); q.textChanged.connect(lambda _t: fill()); cb.currentIndexChanged.connect(lambda _i: fill())
        b_all.clicked.connect(lambda: (st['sel'].update(x['u'] for x in st.get('shown',[])),fill()))
        b_none.clicked.connect(lambda: (st['sel'].clear(),fill()))
        def apply(on):
            us=sorted(st['sel'])
            if not us: QMessageBox.information(dlg,'只錄聲音','還沒有勾選主播'); return
            de=on and dele.isChecked()
            if de and QMessageBox.question(dlg,'刪除 MP4',f'確定要刪除這 {len(us)} 位主播已經存的所有 MP4 嗎？\n\nM4A 錄音、聊天、禮物、場次紀錄都會保留；刪掉的影片不能復原。')!=QMessageBox.Yes: return
            QMessageBox.information(dlg,'只錄聲音',self._set_novideo(us,on,de)['message']); load()
        b_on.clicked.connect(lambda: apply(True)); b_off.clicked.connect(lambda: apply(False)); b_x.clicked.connect(dlg.accept)
        load(); dlg.exec()

    def _vb_open_editor(self):
        it = self.vb_items[self.vb_cur] if 0 <= self.vb_cur < len(self.vb_items) else {}
        at = None
        try:
            if it.get('path') and not it.get('clip_only'): at = (Path(it['path']).name, self.vb_player.position() / 1000.0)
        except Exception: at = None
        self.open_editor(int(it.get('sid') or 0), at)

    def open_editor(self, sid, at):
        """V0.6.83 主程式的剪輯器（跟手機／網頁版一樣，像 InShot）：紅線固定在中間拖時間軸；分割、刪除段落（刪掉的跳過）；留言、字幕浮在畫面上；改字幕；分開存／合併。"""
        sid = int(sid or 0)
        if not sid: return
        old = self.__dict__.get('_ed_dlg')
        if old is not None:
            try: old.close()
            except Exception: pass
        r = self._web_db('SELECT username FROM sessions WHERE id=?', (sid,))
        if not r: QMessageBox.information(self, '剪輯', '找不到這一場'); return
        u = str(r[0][0] or ''); nick = self.streamer_names.get(u, u)
        self._pause_all_players()
        dlg = QDialog(self); dlg.setWindowTitle(f'✂ 剪輯　{nick}　#{sid:05d}'); dlg.resize(1300, 820); dlg.setAttribute(Qt.WA_DeleteOnClose, True); self._ed_dlg = dlg
        hl = QHBoxLayout(dlg); left = QVBoxLayout(); hl.addLayout(left, 3); right = QVBoxLayout(); hl.addLayout(right, 1)
        top = QHBoxLayout(); src = QComboBox(); src.setVisible(False); top.addWidget(src); top.addStretch(); left.addLayout(top)
        vsplit = QSplitter(Qt.Vertical); left.addWidget(vsplit, 1)                      # 上下拖：調整畫面大小
        stage = QWidget(); sl = QGridLayout(stage); sl.setContentsMargins(0, 0, 0, 0)
        vs = VideoSurface(); vs.set_available(False, '讀取中…'); sl.addWidget(vs, 0, 0)
        chat = QLabel(''); chat.setAttribute(Qt.WA_TransparentForMouseEvents, True); chat.setWordWrap(True); chat.setTextFormat(Qt.RichText)
        chat.setStyleSheet('QLabel{color:#fff;background:transparent;font-size:13px;padding:10px}'); chat.setAlignment(Qt.AlignLeft | Qt.AlignBottom); sl.addWidget(chat, 0, 0, Qt.AlignLeft | Qt.AlignBottom)
        vsplit.addWidget(stage)
        lower = QWidget(); ll = QVBoxLayout(lower); ll.setContentsMargins(0, 0, 0, 0)
        ctl = QHBoxLayout(); B = {}
        for k_, t_, tip in (('undo', '↶ 復原', 'Ctrl+Z'), ('redo', '↷ 重做', 'Ctrl+Y'), ('b1', '−1 秒', '←'), ('play', '▶', '播放／暫停（空白鍵）'), ('f1', '+1 秒', '→'),
                            ('split', '✂ 分割', '在紅線的位置切開（S）'), ('del', '🗑 刪除段落', '刪除選到的那一段（Delete）'), ('chat', '💬 留言', '留言浮在畫面下面'), ('sub', 'CC 字幕', '主播的字幕'),
                            ('subed', '✎ 改字幕', '改字幕的字、移時間'), ('zo', '－', '縮小時間軸'), ('zi', '＋', '放大時間軸')):
            b = QPushButton(t_); b.setToolTip(tip); ctl.addWidget(b); B[k_] = b
        B['play'].setObjectName('start'); B['chat'].setCheckable(True); B['sub'].setCheckable(True)
        clk = QLabel('0:00:00.0'); clk.setStyleSheet('font-weight:800;font-size:14px'); ctl.addStretch(); ctl.addWidget(clk); ll.addLayout(ctl)
        tl = SplitTimeline(); ll.addWidget(tl)
        info = QLabel(''); info.setAlignment(Qt.AlignCenter); info.setWordWrap(True); ll.addWidget(info)
        vsplit.addWidget(lower); vsplit.setStretchFactor(0, 3); vsplit.setStretchFactor(1, 1)
        right.addWidget(QLabel('要輸出的段落'))
        keepl = QListWidget(); right.addWidget(keepl, 2)
        o1 = QHBoxLayout(); csp = QCheckBox('每段分開存'); csp.setChecked(True); cmg = QCheckBox('合併成一部'); o1.addWidget(csp); o1.addWidget(cmg); right.addLayout(o1)
        prec = QComboBox(); prec.addItem('快速（不重新壓縮，開頭可能早 1～2 秒）', False); prec.addItem('精準（從切的那一格開始，比較慢）', True)   # V0.6.92 預設快速; right.addWidget(prec)
        o2 = QHBoxLayout(); nm = QLineEdit(); nm.setPlaceholderText('名稱（可不填）'); go = QPushButton('匯出'); go.setObjectName('start'); o2.addWidget(nm, 1); o2.addWidget(go); right.addLayout(o2)
        job = QLabel(''); job.setWordWrap(True); right.addWidget(job)
        right.addWidget(QLabel('這場剪好的（永久保留；雙擊播放，右鍵：開資料夾／刪除剪壞的）'))
        donel = QListWidget(); donel.setContextMenuPolicy(Qt.CustomContextMenu); right.addWidget(donel, 2)
        pl = QMediaPlayer(dlg); ao = QAudioOutput(dlg); pl.setAudioOutput(ao); ao.setVolume(0.8); pl.setVideoSink(vs.sink)
        drafts = self.__dict__.setdefault('_ed2_drafts', {}); dr = drafts.get(sid) or {}
        st = {'src': [], 'k': int(dr.get('k', 0)), 'cuts': {int(k): list(v) for k, v in (dr.get('cuts') or {}).items()}, 'del': {int(k): list(v) for k, v in (dr.get('del') or {}).items()},
              'undo': [], 'redo': [], 'G': [], 'P': [], 'was': False, 'chat': True, 'sub': True, 'info': {}, 'subs': [], 'th': {}, 'thq': set(), 'seekt': 0.0, 'pendS': None, 'trim': None}
        B['chat'].setChecked(True); B['sub'].setChecked(True)
        def dur(): return float(tl.dur or 0)
        def pieces():
            c = sorted(x for x in st['cuts'].get(st['k'], []) if 0.05 < x < dur() - 0.05); b = [0.0] + c + [dur()]; D = st['del'].get(st['k'], []); out = []; e0 = 0.0
            for i in range(len(b) - 1):
                gone = any(abs(x - b[i]) < 0.01 for x in D); out.append({'i': i, 'a': b[i], 'b': b[i + 1], 'gone': gone, 'e0': e0})
                if not gone: e0 += b[i + 1] - b[i]
            return out
        def refresh():
            tl.pieces = pieces(); tl.E = min(tl.E, tl.length()); tl.update()
            drafts[sid] = {'k': st['k'], 'cuts': st['cuts'], 'del': st['del']}
            K = tl.kept(); gone = len(tl.pieces) - len(K); keepl.clear()
            for j, q in enumerate(K): keepl.addItem(f"{j + 1}.　{self._edit_hms(q['a'], True)} → {self._edit_hms(q['b'], True)}　（{q['b'] - q['a']:.1f} 秒）")
            s_ = next((q for q in tl.pieces if q['i'] == tl.sel), None)
            info.setText(f"選到：{self._edit_hms(s_['a'], True)} → {self._edit_hms(s_['b'], True)}（按「🗑 刪除段落」拿掉；拖左右的白色把手可以微調開頭／結尾）" if s_ else
                         (f'目前 {len(K)} 段、共 {tl.length():.0f} 秒' + (f'（刪掉 {gone} 段，播放會跳過）' if gone else '') if (len(K) > 1 or gone) else '拖時間軸把紅線對到想切的地方，按「✂ 分割」；點一段可以選它'))
            go.setText(f'匯出 {len(K)} 段'); B['undo'].setEnabled(bool(st['undo'])); B['redo'].setEnabled(bool(st['redo']))
        def snap(): return json.dumps({'c': st['cuts'], 'd': st['del']})
        def push(): st['undo'].append(snap()); st['undo'][:] = st['undo'][-80:]; st['redo'].clear()
        def restore(j): o = json.loads(j); st['cuts'] = {int(k): v for k, v in o['c'].items()}; st['del'] = {int(k): v for k, v in o['d'].items()}; tl.sel = -1; refresh()
        def p2l(S):
            F = [x for x in (st['info'].get('fmap') or []) if x[0] == st['k']]
            if not F: return S
            best = F[0]
            for x in F:
                if S >= x[1] - 0.01: best = x
            return (S - best[1]) + best[2]
        def overlay(S):
            clk.setText(self._edit_hms(S, True)); L = p2l(S); tx = ''
            if st['sub'] and st['subs']:
                from bisect import bisect_right
                i = bisect_right([x[0] for x in st['subs']], L) - 1
                if i >= 0 and L <= _sub_show_end(*st['subs'][i][:3]): tx = st['subs'][i][2]
            vs.set_sub(tx)
            if st['chat']:
                C = st['info'].get('chat') or []; from bisect import bisect_right
                i = bisect_right([x[0] for x in C], L) if C else 0; R = [x for x in C[max(0, i - 5):i] if x[0] >= L - 12]
                import html as _h
                chat.setText('<br>'.join(f"<span style='background:rgba(0,0,0,.45)'>&nbsp;<b style='color:#ffd36b'>{_h.escape(x[1])}</b> {_h.escape(x[2])}&nbsp;</span>" for x in R))
            elif chat.text(): chat.setText('')
        def seek_e(E, now=True):
            tl.E = max(0.0, min(tl.length(), E)); S = tl.e2s(tl.E); tl.update(); overlay(S)
            if now or time.time() - st['seekt'] > 0.12: st['seekt'] = time.time(); pl.setPosition(int(S * 1000))
        def on_pos(ms):
            if tl._drag: return
            S = ms / 1000.0
            if pl.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
                cur = next((q for q in tl.pieces if q['a'] - 1e-6 <= S < q['b']), None)
                if cur and cur['gone']:                                          # 刪掉的段落直接跳過
                    nx = next((q for q in tl.pieces if not q['gone'] and q['a'] >= cur['b'] - 1e-6), None)
                    if nx: pl.setPosition(int(nx['a'] * 1000)); return
                    pl.pause()
                tl.E = tl.s2e(S); tl.update()
            overlay(S)
        def on_dur(ms):
            if ms > 0 and abs(ms / 1000.0 - dur()) > 0.5: tl.dur = ms / 1000.0; refresh()
            if ms > 0 and st['pendS'] is not None:                              # 從回放進來：跳到剛剛看到的地方
                S = max(0.0, min(st['pendS'], dur() - 0.1)); st['pendS'] = None; seek_e(tl.s2e(S)); self.statusBar().showMessage(f'跳到剛剛看到的 {self._edit_hms(S)}', 4000)
        def trim_op(side, a, b, x):                                              # V0.6.84 微調段落頭尾
            C = st['cuts'].setdefault(st['k'], []); D = st['del'].setdefault(st['k'], []); P = pieces()
            eq = lambda u, v: abs(u - v) < 0.01
            def rm(A, v):
                for i_, y in enumerate(A):
                    if eq(y, v): A.pop(i_); return
            if side == 'L':
                L = next((q for q in P if eq(q['b'], a)), None); lg = bool(L and L['gone']); x = max(L['a'] if lg else a, min(b - 0.3, x))
                if lg:
                    rm(C, a)
                    if x - L['a'] < 0.05: rm(D, L['a'])
                    else: C.append(round(x, 2))
                elif x - a >= 0.05:
                    C.append(round(x, 2))
                    if not any(eq(y, a) for y in D): D.append(round(a, 3))
            else:
                Rq = next((q for q in P if eq(q['a'], b)), None); rg = bool(Rq and Rq['gone']); x = max(a + 0.3, min(Rq['b'] if rg else b, x))
                if rg:
                    rm(D, b); rm(C, b)
                    if Rq['b'] - x >= 0.05: C.append(round(x, 2)); D.append(round(x, 2))
                elif b - x >= 0.05: C.append(round(x, 2)); D.append(round(x, 2))
            C.sort(); return x
        def trim_start(side, fx):
            q = next((q for q in tl.kept() if q['i'] == tl.sel), None)
            if q is None: return
            if pl.playbackState() == QMediaPlayer.PlaybackState.PlayingState: pl.pause()
            st['trim'] = {'side': side, 'fx': fx, 'a': q['a'], 'b': q['b'], 'base': snap()}
        def trim_move(fx):
            g = st['trim']
            if not g: return
            o = json.loads(g['base']); st['cuts'] = {int(k): list(v) for k, v in o['c'].items()}; st['del'] = {int(k): list(v) for k, v in o['d'].items()}
            x = trim_op(g['side'], g['a'], g['b'], (g['a'] if g['side'] == 'L' else g['b']) + (fx - g['fx']) / tl.pps)
            tl.pieces = pieces(); mid = (x + g['b']) / 2 if g['side'] == 'L' else (g['a'] + x) / 2
            q = next((q for q in tl.kept() if q['a'] - 1e-6 <= mid < q['b']), None)
            if q is None: return
            tl.sel = q['i']
            if g['side'] == 'L': tl.E = max(0.0, q['e0'] - (fx - tl.width() / 2) / tl.pps)       # 左邊的把手跟著滑鼠
            S = q['a'] if g['side'] == 'L' else max(q['a'], q['b'] - 0.04)
            tl.trim_lab = (q['e0'] if g['side'] == 'L' else q['e0'] + q['b'] - q['a'], q['a'] if g['side'] == 'L' else q['b'])
            if time.time() - st['seekt'] > 0.1: st['seekt'] = time.time(); pl.setPosition(int(S * 1000))
            overlay(S); tl.update()
        def trim_end():
            g = st['trim']; st['trim'] = None; tl.trim_lab = None
            if not g: return
            if snap() != g['base']: st['undo'].append(g['base']); st['undo'][:] = st['undo'][-80:]; st['redo'].clear()
            refresh(); q = next((q for q in tl.kept() if q['i'] == tl.sel), None)
            if q is not None:
                seek_e(q['e0'] if g['side'] == 'L' else q['e0'] + q['b'] - q['a'] - 0.05)
                self.statusBar().showMessage(f"這段改成 {self._edit_hms(q['a'], True)} → {self._edit_hms(q['b'], True)}（Ctrl+Z 可以復原）", 5000)
        def thumb(t):
            x = st['src'][st['k']] if 0 <= st['k'] < len(st['src']) else None
            if not x: return None
            key = (st['k'], t); pm = st['th'].get(key)
            if pm is None and key not in st['thq'] and len(st['thq']) < 3:
                st['thq'].add(key)
                def wk(key=key, n=x['name'], t=t):
                    try: pth = self._edit_thumb(sid, n, t)
                    except Exception: pth = None
                    def done(pth=pth, key=key):
                        st['thq'].discard(key)
                        try:
                            if pth is not None: st['th'][key] = QPixmap(str(pth)); tl.update()
                        except RuntimeError: pass
                    self._ui_call.emit(done)
                threading.Thread(target=wk, daemon=True).start()
            return pm
        tl.thumb_fn = thumb
        def load_src():
            if not st['src']: vs.set_available(False, '這場的 MP4 已經不在了（或還在直播／轉檔），沒辦法剪'); return
            if st['k'] >= len(st['src']): st['k'] = 0
            x = st['src'][st['k']]; tl.dur = float(x.get('dur') or 0); tl.E = 0; tl.sel = -1
            pth = x.get('path') or ''
            if not pth: vs.set_available(False, '找不到這段影片'); return
            pl.setSource(QUrl.fromLocalFile(pth)); vs.set_available(True, '')
            st_g = st['G']; tl.gifts = [(g[1], max(2.0, min(6.0, 1.3 * math.log10(1 + g[5] * g[4]) + 1.2)), _gift_ia(g[3])) for g in st_g if g[0] == st['k']]
            refresh(); QTimer.singleShot(50, tl.fit)
        def toggle(): pl.pause() if pl.playbackState() == QMediaPlayer.PlaybackState.PlayingState else (pl.setPosition(int(tl.e2s(tl.E) * 1000)), pl.play())
        def split():
            S = tl.e2s(tl.E); C = st['cuts'].setdefault(st['k'], [])
            if S < 0.3 or S > dur() - 0.3 or any(abs(x - S) < 0.3 for x in C): self.statusBar().showMessage('這裡太靠近開頭、結尾或另一條分割線', 4000); return
            push(); C.append(round(S, 2)); C.sort(); tl.sel = -1; refresh(); self.statusBar().showMessage(f'在 {self._edit_hms(S, True)} 切開', 3000)
        def delete():
            K = tl.kept(); q = next((x for x in K if x['i'] == tl.sel), None)
            if q is None: S = tl.e2s(tl.E); q = next((x for x in K if x['a'] <= S < x['b']), None)
            if q is None: return
            if len(K) <= 1: QMessageBox.information(dlg, '剪輯', '至少要留一段'); return
            push(); st['del'].setdefault(st['k'], []).append(round(q['a'], 3)); tl.sel = -1; E = q['e0']; refresh(); seek_e(min(E, tl.length()))
        def undo():
            if st['undo']: st['redo'].append(snap()); restore(st['undo'].pop())
        def redo():
            if st['redo']: st['undo'].append(snap()); restore(st['redo'].pop())
        def keep_segs():
            out = []; k0 = st['k']; d0 = tl.dur
            for k in sorted({k0} | set(st['cuts']) | set(st['del'])):
                if not (0 <= k < len(st['src'])): continue
                if k != k0 and not (st['cuts'].get(k) or st['del'].get(k)): continue
                st['k'] = k; tl.dur = d0 if k == k0 else float(st['src'][k].get('dur') or 0)
                for q in pieces():
                    if not q['gone'] and q['b'] - q['a'] >= 0.3: out.append({'k': k, 'n': st['src'][k]['name'], 'a': round(q['a'], 2), 'b': round(q['b'], 2)})
            st['k'] = k0; tl.dur = d0; return out
        def make():
            K = keep_segs()
            if not K: return
            if not csp.isChecked() and not cmg.isChecked(): QMessageBox.information(dlg, '剪輯', '「每段分開存」和「合併成一部」至少勾一個'); return
            r_ = self._edit_make_bg({'sid': sid, 'segs': K, 'split': csp.isChecked(), 'merge': cmg.isChecked(), 'precise': bool(prec.currentData()), 'name': nm.text().strip()})
            if not r_.get('ok'): QMessageBox.information(dlg, '剪輯', r_.get('message', '沒有成功')); return
            job.setText('✔ 已送出，開始輸出…' if not r_.get('ahead') else f'✔ 已送出，排隊中，前面還有 {r_["ahead"]} 個'); st['was'] = True; go.setEnabled(False); go.setText('輸出中…'); poll.start()   # V0.6.92 防呆
        def sub_edit():
            L0 = p2l(tl.e2s(tl.E)); d2 = QDialog(dlg); d2.setWindowTitle('改字幕（紅線前後 2 分鐘）'); d2.resize(760, 560); vl = QVBoxLayout(d2)
            vl.addWidget(QLabel('直接改文字；時間可以 −／＋ 0.5 秒。按「儲存」才會存；第一次儲存前，原本的字幕留著當舊版本（回放的「字幕版本」可以切回去）。'))
            tb = QTableWidget(0, 3); tb.setHorizontalHeaderLabels(['開始', '結束', '字幕']); tb.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch); vl.addWidget(tb, 1)
            rows = []
            def fill():
                rows[:] = [i for i, x in enumerate(st['subs']) if x[1] >= L0 - 120 and x[0] <= L0 + 120]; tb.blockSignals(True); tb.setRowCount(len(rows))
                for j, i in enumerate(rows):
                    x = st['subs'][i]
                    for c_, v_ in ((0, self._edit_hms(x[0], True)), (1, self._edit_hms(x[1], True))):
                        it = QTableWidgetItem(v_); it.setFlags(it.flags() & ~Qt.ItemIsEditable); tb.setItem(j, c_, it)
                    tb.setItem(j, 2, QTableWidgetItem(x[2]))
                tb.blockSignals(False)
            def changed(it):
                if it.column() == 2 and 0 <= it.row() < len(rows): st['subs'][rows[it.row()]][2] = it.text()
            tb.itemChanged.connect(changed)
            bh = QHBoxLayout()
            def sel_rows(): return sorted({rows[i.row()] for i in tb.selectedIndexes() if 0 <= i.row() < len(rows)})
            def shift(d, all_=False):
                for i in (range(len(st['subs'])) if all_ else sel_rows()): st['subs'][i][0] += d; st['subs'][i][1] += d
                st['subs'].sort(key=lambda x: x[0]); fill()
            def add():
                L = p2l(tl.e2s(tl.E)); st['subs'].append([round(L, 2), round(L + 2, 2), '（新的一句）']); st['subs'].sort(key=lambda x: x[0]); fill()
            def rm():
                for i in reversed(sel_rows()): st['subs'].pop(i)
                fill()
            def save():
                r2 = self._edit_sub_save(sid, st['subs']); QMessageBox.information(d2, '改字幕', r2.get('message', ''))
            for t_, fn in (('選到的 −0.5 秒', lambda: shift(-0.5)), ('選到的 +0.5 秒', lambda: shift(0.5)), ('整份 −0.5 秒', lambda: shift(-0.5, True)), ('整份 +0.5 秒', lambda: shift(0.5, True)),
                           ('＋ 在紅線加一句', add), ('刪掉選到的', rm), ('💾 儲存', save)):
                b = QPushButton(t_); b.clicked.connect(fn); bh.addWidget(b)
            vl.addLayout(bh); fill(); d2.exec(); overlay(tl.e2s(tl.E))
        def tick():
            es = self._edit_state()
            with es['lock']: cur = dict(es.get('cur') or {}); q = sum(1 for j in es['q'] if j['sid'] == sid); done_ = list(es['done'].values())
            if cur.get('sid') == sid or q:
                go.setEnabled(False); go.setText('輸出中…')
                job.setText((f"⏳ 正在輸出 · {cur.get('msg', '')}（{cur.get('done', 0)}/{cur.get('total', 0)}）" if cur.get('sid') == sid else '排隊中') + (f'　這場還有 {q} 個在排' if q else '')); return
            poll.stop(); go.setEnabled(True); refresh()
            if st['was']:
                st['was'] = False; last = sorted((v for v in done_ if v.get('sid') == sid), key=lambda v: -v['t'])
                job.setText(('✔ ' if last and last[0].get('ok') else '✖ ') + (last[0].get('message', '') if last else '完成')); proj_load()
        poll = QTimer(dlg); poll.setInterval(1500); poll.timeout.connect(tick)
        def proj_load():
            def wk():
                try: P = self._edit_projects(sid)
                except Exception: P = []
                self._ui_call.emit(lambda P=P: proj_fill(P))
            threading.Thread(target=wk, daemon=True).start()
        def proj_fill(P):
            try: donel.clear()
            except RuntimeError: return
            st['P'] = P
            for p_ in P:
                for f in p_['files']:
                    txt = (f"🎞 合併成一部（{f.get('n', '')} 段）　{float(f.get('dur') or 0):.0f} 秒" if f.get('kind') == 'all' else f"▣ 第 {f.get('i', '?')} 段　{self._edit_hms(f.get('a') or 0, True)} → {self._edit_hms(f.get('b') or 0, True)}")
                    it = QListWidgetItem(f"{txt}　{int(f.get('sz') or 0) / 1e6:,.1f} MB　（{p_.get('name') or datetime.fromtimestamp(p_.get('t') or 0).strftime('%m-%d %H:%M')}）"); it.setData(Qt.UserRole, (p_['id'], f['f'])); donel.addItem(it)
            if not donel.count(): donel.addItem('（這場還沒有剪好的影片）')
        def done_path(it):
            d_ = it.data(Qt.UserRole) if it is not None else None
            return self._edit_file(d_[0], d_[1]) if d_ else None
        def done_open(it):
            p_ = done_path(it)
            if p_ is not None:
                from PySide6.QtGui import QDesktopServices
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(p_)))
        def done_menu(pos):
            it = donel.itemAt(pos); d_ = it.data(Qt.UserRole) if it is not None else None
            if not d_: return
            m = QMenu(dlg); ap = m.addAction('▶ 播放'); ao_ = m.addAction('📂 開啟資料夾'); m.addSeparator(); ax = m.addAction('🗑 刪除這一支（剪壞了才刪）')
            ch = m.exec(donel.viewport().mapToGlobal(pos))
            if ch is ap: done_open(it)
            elif ch is ao_:
                p_ = done_path(it)
                if p_ is not None:
                    from PySide6.QtGui import QDesktopServices
                    QDesktopServices.openUrl(QUrl.fromLocalFile(str(p_.parent)))
            elif ch is ax:
                if not self._edit_confirm3(f'「{d_[1]}」'): return                          # V0.6.98 問三次、刪除位置都不一樣
                QMessageBox.information(dlg, '刪除剪輯', self._edit_delete(d_[0], d_[1]).get('message', '')); proj_load()
        def init(info):
            try: dlg.isVisible()
            except RuntimeError: return
            st['info'] = info; st['src'] = info.get('src') or []; st['G'] = info.get('gifts') or []
            st['subs'] = sorted([[float(x[0]), float(x[1]), str(x[2] or '')] for x in info.get('subs') or []], key=lambda x: x[0])
            src.blockSignals(True); src.clear()
            for x in st['src']: src.addItem(f"影片 {x['k'] + 1}　{self._edit_hms(x['dur'])}")
            if at is not None and st['src']:
                if isinstance(at, (tuple, list)) and len(at) >= 2:                   # (檔名, 秒)：從影片瀏覽進來
                    k_ = next((x['k'] for x in st['src'] if x.get('name') == at[0]), None)
                    if k_ is not None: st['k'] = k_; st['pendS'] = max(0.0, float(at[1] or 0))
                else:                                                              # 開播第幾秒：從歷史回放進來
                    L = float(at or 0); F = [x for x in (info.get('fmap') or []) if 0 <= x[0] < len(st['src'])]; hit = None
                    for x in F:
                        e_ = x[2] + x[3] if x[3] > 0 else x[2] + float(st['src'][x[0]].get('dur') or 0) - x[1]
                        if x[2] - 1 <= L <= e_ + 1: hit = x; break
                    if hit is None: hit = max((x for x in F if x[2] <= L), key=lambda x: x[2], default=None)
                    if hit is not None: st['k'] = hit[0]; st['pendS'] = max(0.0, L - hit[2] + hit[1])
                    elif not F and L > 0: st['pendS'] = L
            src.setVisible(len(st['src']) > 1); src.setCurrentIndex(max(0, min(st['k'], len(st['src']) - 1))); src.blockSignals(False)
            load_src(); proj_fill(info.get('projects') or [])
            if info.get('job') or info.get('queued'): st['was'] = True; poll.start()
        def wk():
            try: info = self._edit_info(sid)
            except Exception as ex: info = {'src': [], 'message': str(ex)}
            self._ui_call.emit(lambda info=info: init(info))
        threading.Thread(target=wk, daemon=True).start()
        src.currentIndexChanged.connect(lambda i: (st.__setitem__('k', max(0, i)), load_src()))
        tl.scrub.connect(lambda E: (pl.pause() if pl.playbackState() == QMediaPlayer.PlaybackState.PlayingState else None, seek_e(E, False)))
        tl.scrubEnd.connect(lambda E: seek_e(E, True))
        tl.picked.connect(lambda i: (setattr(tl, 'sel', i), refresh()))
        tl.trimStart.connect(trim_start); tl.trimMove.connect(trim_move); tl.trimEnd.connect(trim_end)
        pl.positionChanged.connect(on_pos); pl.durationChanged.connect(on_dur)
        pl.playbackStateChanged.connect(lambda *_a: B['play'].setText('⏸' if pl.playbackState() == QMediaPlayer.PlaybackState.PlayingState else '▶'))
        B['play'].clicked.connect(toggle); B['b1'].clicked.connect(lambda: seek_e(tl.E - 1)); B['f1'].clicked.connect(lambda: seek_e(tl.E + 1))
        B['split'].clicked.connect(split); B['del'].clicked.connect(delete); B['undo'].clicked.connect(undo); B['redo'].clicked.connect(redo)
        B['chat'].toggled.connect(lambda on: (st.__setitem__('chat', on), overlay(tl.e2s(tl.E)))); B['sub'].toggled.connect(lambda on: (st.__setitem__('sub', on), overlay(tl.e2s(tl.E))))
        B['subed'].clicked.connect(sub_edit); B['zi'].clicked.connect(lambda: tl.zoom(2)); B['zo'].clicked.connect(lambda: tl.zoom(0.5)); go.clicked.connect(make)
        donel.customContextMenuRequested.connect(done_menu); donel.itemDoubleClicked.connect(done_open)
        from PySide6.QtGui import QShortcut, QKeySequence
        for key, fn in (('Space', toggle), ('Left', lambda: seek_e(tl.E - 1)), ('Right', lambda: seek_e(tl.E + 1)), ('Shift+Left', lambda: seek_e(tl.E - 5)), ('Shift+Right', lambda: seek_e(tl.E + 5)),
                        (',', lambda: seek_e(tl.E - 0.1)), ('.', lambda: seek_e(tl.E + 0.1)), ('S', split), ('Delete', delete), ('Ctrl+Z', undo), ('Ctrl+Y', redo), ('+', lambda: tl.zoom(2)), ('-', lambda: tl.zoom(0.5))):
            sc = QShortcut(QKeySequence(key), dlg); sc.activated.connect(fn)
        def closed(*_a):
            try: poll.stop(); pl.stop(); pl.setSource(QUrl())
            except Exception: pass
            if self.__dict__.get('_ed_dlg') is dlg: self._ed_dlg = None
        dlg.finished.connect(closed)
        refresh(); dlg.show()

    def _vgi_state(self):
        app = QApplication.instance(); st = getattr(app, '_tlm_vgi', None) if app is not None else self.__dict__.get('_vgi')
        if st is None:
            st = {'running': False, 'cur': None, 'made': 0, 'sess': 0, 'lock': threading.Lock(), 'cand': [], 'cand_t': 0, 'why': ''}
            try:
                if app is not None: setattr(app, '_tlm_vgi', st)
                else: self.__dict__['_vgi'] = st
            except Exception: self.__dict__['_vgi'] = st
        return st

    def _vgi_fresh(self, sid, x, now, prc):
        """TK_V0.9.48 這場「做過了、先不用再做」嗎？（三個挑場次的地方共用同一套規則）
        記成做好、但實際預覽圖不到八成（影片重轉／搬過、圖被清掉）且做完超過 30 分鐘：重做（同一場最多重做 3 次，免得片尾沒畫面的一直重做）."""
        if not x: return False
        if prc is None: prc = self.__dict__.get('_vgr_c') or {}
        if x[1] and now - float(x[0]) > 1800 and (len(x) < 3 or int(x[2] or 0) < 3):
            p_ = prc.get(int(sid))
            if p_ is not None and p_[1] < 80: return False
        return now - float(x[0]) < (55 if x[1] else 1) * 86400                   # 沒做成的隔天再試

    def _vgi_mark(self, sid, ok):
        st = self._vgi_state(); lk = st.setdefault('mlock', threading.Lock())     # V0.7.31 好幾部同時做完：一個一個寫
        with lk:
            d = self._vgi_done(); o_ = d.get(str(int(sid))); n_ = (int(o_[2]) if isinstance(o_, list) and len(o_) > 2 else 0) + (1 if isinstance(o_, list) and o_ and o_[1] else 0)
            d[str(int(sid))] = [round(time.time()), 1 if ok else 0, n_]          # TK_V0.9.48 第三格＝重做過幾次
            try: p = self._vgi_done_path(); p.parent.mkdir(parents=True, exist_ok=True); t = p.with_suffix(f'.{threading.get_ident()}.tmp'); t.write_text(json.dumps(d), encoding='utf-8'); os.replace(t, p)
            except Exception: pass

    def _vgi_pv(self):
        """{sid: 1 做好 / [done,total] 做中}（給檔案總管清單左邊的小格子）."""
        out = {}; now = time.time()
        for k, v in self._vgi_done().items():
            try:
                if v[1] and now - float(v[0]) < 55 * 86400: out[int(k)] = 1
            except Exception: pass
        for c in list((self._vgi_state().get('jobs') or {}).values()):
            try: out[int(c['sid'])] = [int(c.get('done') or 0), int(c.get('total') or 0)]
            except Exception: pass
        return out

    def _vgi_pref(self, order, cat, skiplv):
        """V0.7.28 記住檔案總管最後用的排序／分類：背景先做預覽圖時照這個順序（常用的排序＝下次很可能接著看）."""
        app = QApplication.instance(); p = Path(PACKAGE_ROOT) / '_DB_SSD' / 'vg_last_order.json'
        cur = getattr(app, '_tlm_vg_pref', None)
        if cur is None:
            try: cur = json.loads(p.read_text(encoding='utf-8'))
            except Exception: cur = {'order': 'new', 'cat': '', 'skiplv': False}
            try: setattr(app, '_tlm_vg_pref', cur)
            except Exception: pass
        if order is None: return cur
        new = {'order': str(order or 'new'), 'cat': str(cat or ''), 'skiplv': bool(skiplv)}
        if new != {k: cur.get(k) for k in new}:
            cur.update(new)
            try: p.parent.mkdir(parents=True, exist_ok=True); t = p.with_suffix('.tmp'); t.write_text(json.dumps(cur), encoding='utf-8'); os.replace(t, p)
            except Exception: pass
            self._vgi_state()['cand_t'] = 0                                     # 換了排序：下一場就照新的順序
        return cur

    def _vgi_check(self, sid):
        """V0.7.30 你在檔案總管看完一場（或預載完）：每 30 秒一張的預覽圖已經有 95% 以上（任何大小都算）就算做好，清單打勾、背景不用再做."""
        import hashlib
        sid = int(sid); root = self._edit_roots()[0] / '_thumbs'; tot = 0; have = 0
        try: R = self._hist_ranges(sid)
        except Exception: R = []
        for a, b, nm, off in R:
            base = f"{sid}_{hashlib.md5(str(nm).encode('utf-8')).hexdigest()[:10]}_g"; f = math.ceil(float(off) / 30) * 30; f1 = float(off) + (b - a)
            dirs = [root / (base + str(h)) for h in (240, 360, 720)]; dirs = [d for d in dirs if d.is_dir()]
            names = set()
            for d in dirs:
                try: names.update(x.name for x in os.scandir(d))
                except Exception: pass
            while f < f1 - 0.5:
                tot += 1
                if f'{int(f)}.jpg' in names: have += 1
                f += 30
        ok = tot > 0 and have >= tot * 0.95
        if ok:
            d0 = self._vgi_done().get(str(sid))
            if not (d0 and d0[1]): self._vgi_mark(sid, True)
            st = self._vgi_state()
            try: st['cand'] = [x for x in (st.get('cand') or []) if x != sid]
            except Exception: pass
        return {'ok': True, 'done': ok, 'have': have, 'total': tot}

    def _vgi_candidates(self):
        """還有 MP4、沒在直播／轉檔、這 55 天還沒做過的場次：沒標等級的先、新的先."""
        st = self._vgi_state()
        if time.time() - st.get('cand_t', 0) < (600 if st.get('cand') else 120) and st.get('cand') is not None: return st['cand']   # TK_V0.9.48 空清單也記 2 分鐘（不然每 2 秒整份重算）
        if st.get('cand_run') and time.time() - st['cand_run'] < 900: return list(st.get('cand') or [])   # TK_V0.9.08 別人正在算：先用舊的
        st['cand_run'] = time.time()
        try: return self._vgi_candidates2(st)
        finally: st['cand_run'] = 0

    def _vgi_candidates2(self, st):
        idx = self._vb_index(); busy = self._busy_session_ids()
        try: conv = set(self._converting_sids())
        except Exception: conv = set()
        done = self._vgi_done(); now = time.time(); notes = self._snote_all()
        prc = self.__dict__.get('_vgr_c') or {}
        def fresh(s): return self._vgi_fresh(s, done.get(str(s)), now, prc)
        gs_ = set()                                                             # TK_V1.0.97 不管哪一級都做每 10 秒預覽圖（之後原檔刪了還看得到）；TK_V1.0.92／TK_V0.9.55 G 級不做縮圖；TK_V0.9.81 只錄聲音暫存 5 天的要做（快速預覽看有沒有值得留的）
        C = [int(s) for s in idx if int(s) not in busy and int(s) not in conv and int(s) not in gs_ and not fresh(int(s))]
        def marked(s):
            n = notes.get(str(s)) or {}
            return isinstance(n, dict) and n.get('lv') not in (None, 0)
        pref = self._vgi_pref(); rank = {}
        try:                                                                    # V0.7.28 照檔案總管最後用的排序（同一個分類的先）
            rows = self._vb_list('', '', None, pref.get('order') or 'new', False).get('rows') or []
            pc = pref.get('cat') or ''
            rows.sort(key=lambda r: 0 if (not pc or (pc == 'none' and not r.get('cat')) or r.get('cat') == pc) else 1)
            rank = {int(r['sid']): i for i, r in enumerate(rows)}
        except Exception: pass
        try: S_ = self._s_users(); ss_ = {int(r['sid']) for r in rows if str(r.get('u') or '').casefold() in S_} if S_ else set()   # TK_V0.9.38 S 級的預覽圖先做
        except Exception: ss_ = set()
        C.sort(key=lambda s: (0 if s in ss_ else 1, (marked(s) if pref.get('skiplv') else 0), rank.get(s, 10 ** 7), -s))
        try:                                                                    # TK_V0.9.81 順序：手機錄屏 → 一般 → 只錄聲音（冗餘另外一條）；C 槽有一般場次囤著時交錯做，不讓 C 槽塞住
            base = getattr(self, 'PHONE_SID_BASE', 9000000); nv_ = self._nvt_live_sids()
            P_ = [x for x in C if x >= base]; V_ = [x for x in C if x < base and x in nv_]; N_ = [x for x in C if x < base and x not in nv_]
            def on_c(x):
                for f in idx.get(x) or []:
                    try:
                        if self._is_ssd_path(Path(f)) or (Path(f).drive or '').upper() == (Path(str(PACKAGE_ROOT)).drive or '').upper(): return True
                    except Exception: pass
                return False
            NC = [x for x in N_ if on_c(x)]
            if NC: N_ = NC + [x for x in N_ if x not in set(NC)]                 # C 槽上的一般場次先
            mix = ''
            if P_ and NC:
                k = 2 if len(NC) >= 5 else 1; out = []; pi = ni = 0               # 1 錄屏 : 1～2 一般 輪流
                while pi < len(P_) or ni < len(N_):
                    if pi < len(P_): out.append(P_[pi]); pi += 1
                    for _ in range(k):
                        if ni < len(N_): out.append(N_[ni]); ni += 1
                C = out + V_; mix = f'C 槽有 {len(NC)} 場一般的囤著：1 錄屏 : {k} 一般 輪流'
            else: C = P_ + N_ + V_
            st['mix'] = mix; st['order_n'] = {'phone': len(P_), 'normal': len(N_), 'nv': len(V_), 'c': len(NC)}
        except Exception: pass
        try: SS_ = self._s_sids(); C.sort(key=lambda s_: 0 if s_ in SS_ else 1)       # TK_V0.9.93 S 級永遠最前面（錄屏／一般／只錄聲音的分組之上）
        except Exception: pass
        st['cand'] = C; st['cand_t'] = time.time(); return C

    def _vgi_idle(self, fx, slow):
        """電腦閒著才做：CPU、硬碟不忙；沒有在搬檔到 E 槽、沒有在轉 FLV、沒有在批量截圖；有人在看 v2 時讓給畫面上的.
        V0.7.41 slow=True：CPU 85～97% 時也可以（回 (True, 'slow')），由呼叫的那一部慢慢做——截圖的 FFmpeg 是「閒置」優先權，CPU 一被要用就讓出去，不會搶錄影."""
        try:
            bz_, why_ = self._busy_guard()                                      # V0.7.42.041 效能自我保護
            if bz_: return False, '電腦忙：' + why_
        except Exception: pass
        d = (getattr(getattr(self, 'sysmon', None), 'data', {}) or {})
        cpu = d.get('cpu'); sl = False
        if not d.get('t') or time.time() - float(d.get('t') or 0) > 30: cpu = None; d = dict(d, disk_busy={})   # V0.7.41 數字停住了（舊的 / 讀不到）：不拿舊的 92% 一直等
        if cpu is not None and cpu > 85:
            if not slow or cpu >= 97: return False, f'CPU 忙（{cpu:.0f}%）'
            sl = True
        busy = d.get('disk_busy') or {}; ud = self.__dict__.get('_used_drives')
        if ud: busy = {k: v for k, v in busy.items() if str(k).upper()[:2] in ud}     # V0.7.41 只看程式有用到的硬碟（F:、K: 這些只是列出來看，忙不忙不影響）
        if busy and max(busy.values()) > (88 if fx else 70): return False, '硬碟忙'   # TK_V0.8.93 你清單上的（檔案總管／連續分級）：硬碟 88% 以下、搬檔中也做（FFmpeg 最低優先＋IoGovernor 會讓）
        lane = getattr(QApplication.instance(), '_tlm_hdd_lane', None)
        if not fx and lane is not None and not getattr(lane, 'dead', False) and getattr(lane, 'cur', None): return False, '正在搬檔到 E 槽'
        # TK_V0.9.46 不再等「批量截 20 張」（它幾乎一直有事做，預覽圖會一直卡住）；改成批量截圖讓預覽圖先做
        pq = getattr(QApplication.instance(), '_tlm_vg_prio', None) or [0, 0, 0]
        if sum(pq[:3]): return False, '有人在看檔案總管（先給畫面上的）'
        # TK_V0.9.48 不再因為「你正在用檔案總管」整個停：畫面上要的圖有上面那個優先順序會先做；背景這時只留 1 部
        return True, ('slow' if sl else '')

    def _vgi_slow_slot(self, sid):
        """V0.7.41 CPU 一直忙（這台錄影＋語音轉字幕常常 90% 上下）時，只讓一部用慢速繼續做，其他的等；不會因為 CPU 一直忙就整個停住."""
        st = self._vgi_state()
        with st['lock']:
            o = st.get('slow_sid')
            if o is None or o == sid or o not in (st.get('jobs') or {}): st['slow_sid'] = sid; return True
        return False

    def _vgi_fxq_set(self, sids):
        """V0.7.32 檔案總管開著：照你現在清單的順序（從你正在看的下一場開始）一場一場做 30 秒預覽圖."""
        st = self._vgi_state()
        st['fxq'] = [int(x) for x in sids][:400]; st['fxq_t'] = time.time()   # TK_V0.9.08 不用鎖（一次換整個清單）：網頁問的時候絕對不等

    def _vgi_next_fx(self):
        st = self._vgi_state(); dn = self._vgi_done(); now = time.time()
        with st['lock']:
            jobs = st.setdefault('jobs', {}); skip = st.setdefault('skip', {}); busy = self._busy_session_ids()
            fxj = [j for j in jobs.values() if j.get('fx')]
            if len(fxj) >= 3: return None
            if any((j.get('done', 0) < 0.8 * max(1, j.get('total', 0))) or not j.get('total') for j in fxj): return None    # 上一場做到 80% 才開下一場
            gs_ = set()                                                         # TK_V1.0.97 每一級都做預覽；TK_V1.0.92 G 不做預覽；TK_V0.9.80 只錄聲音暫存 5 天的：你在檔案總管點開的照樣做預覽圖（背景不主動做）
            for sid in st.get('fxq') or []:
                if sid in jobs or sid in busy or sid in gs_ or now - skip.get(sid, 0) < 3600: continue
                if self._vgi_fresh(sid, dn.get(str(sid)), now): continue        # TK_V0.9.48 跟背景同一套規則（不到八成的也重做）
                jobs[sid] = {'sid': sid, 'name': '', 'done': 0, 'total': 0, 'wait': '', 't': now, 'fx': True}
                return sid
        return None

    def _vgi_tick(self):
        if not self.cfg('vg.idle_pre'): return
        st = self._vgi_state()
        try:                                                                    # V0.7.31 熱更新前的舊執行緒（舊規則：CPU 60% 就一直等）叫它停，由新版本接手
            for t in threading.enumerate():
                tg = getattr(t, '_target', None); ow = getattr(tg, '__self__', None)
                if t.name == 'TikLiveVgIdle' and t.is_alive() and ow is not None and ow is not self and not getattr(ow, '_vgi_old_stop', False):
                    def _stop(*_a, **_k): raise RuntimeError('換新版本')
                    ow._vgi_idle = _stop; ow._vgi_old_stop = True
                if t.name in ('TikLiveVgIdle2', 'TikLiveVgIdleJob') and t.is_alive() and ow is not None and ow is not self and not getattr(ow, '_vgi_stop741', False):
                    def _stop2(*_a, **_k): raise RuntimeError('換新版本')     # V0.7.41 舊版本 CPU 85% 以上就一直等：叫舊的停（舊的那幾部不算失敗），新版本接手
                    with st['lock']: st['hot741'] = set(st.get('hot741') or set()) | set((st.get('jobs') or {}).keys())
                    ow._vgi_idle = _stop2; ow._vgi_next = lambda *_a, **_k: None; ow._vgi_next_fx = lambda *_a, **_k: None; ow._vgi_inuse = lambda *_a, **_k: False; ow._vgi_stop741 = True
        except Exception: pass
        try:
            hs = st.get('hot741')
            if hs and not st.get('running2'):
                for x in list(hs): (st.get('skip') or {}).pop(x, None)
                st['hot741'] = set()
        except Exception: pass
        if not st['lock'].acquire(timeout=0.05): return                          # TK_V0.9.08 拿不到就下次再說（不卡畫面）
        try:
            if st.get('running2'): return
            st['running2'] = True; st.setdefault('jobs', {})
        finally: st['lock'].release()
        threading.Thread(target=self._vgi_boss, name='TikLiveVgIdle2', daemon=True).start()

    def _vgi_boss(self):
        """V0.7.31 同時做好幾部（設定 vg.idle_n，預設 3）：每部各自一條；某一部 1 分鐘都沒進度（例如最後幾分鐘沒畫面）就先換下一部，其他的照樣跑.
        不會過載：每一張都先看電腦閒不閒（CPU 85% 以下、硬碟 70% 以下、沒在搬檔／轉檔／批量截圖、沒人在用檔案總管），截圖的 FFmpeg 全部共用同一個「最多 3 個」的名額，畫面上要的永遠先."""
        st = self._vgi_state(); st.setdefault('jobs', {})
        try:
            while self.cfg('vg.idle_pre') and not getattr(self, '_handoff', False):   # TK_V0.8.34.029 熱更新後舊視窗的這條讓新視窗接手
                try: n = max(1, min(5, int(self.cfg('vg.idle_n') or 3)))
                except Exception: n = 3
                iu_ = self._vgi_inuse(); fxs_ = None
                if iu_ and st.get('fxq') and time.time() - st.get('fxq_t', 0) < 300:   # V0.7.32 你在用檔案總管：照你的清單順序做
                    fxs_ = self._vgi_next_fx()
                    if fxs_ is not None: threading.Thread(target=self._vgi_job, args=(fxs_,), name='TikLiveVgIdleJob', daemon=True).start()
                if iu_: n = 1 if not [j for j in st['jobs'].values() if j.get('fx')] else 0   # TK_V0.9.48 你在用檔案總管、清單上的都好了：背景照樣做剩下的（只做 1 部，不搶你的載入）
                if True:
                    while len([j for j in st['jobs'].values() if not j.get('fx')]) < n:
                        sid = self._vgi_next()
                        if sid is None: break
                        threading.Thread(target=self._vgi_job, args=(sid,), name='TikLiveVgIdleJob', daemon=True).start()
                if not st['jobs'] and not self._vgi_inuse(): st['why'] = '全部做完了'; break
                time.sleep(2)
        finally:
            st['running2'] = False

    def _vgi_next(self):
        st = self._vgi_state()
        C = self._vgi_candidates(); busy = self._busy_session_ids(); dn = self._vgi_done()   # TK_V0.9.08 清單在鎖外面算（算很久時不會把整個程式卡住）
        with st['lock']:
            jobs = st.setdefault('jobs', {}); skip = st.setdefault('skip', {})
            for sid in list(C):
                if sid in jobs or sid in busy or time.time() - skip.get(sid, 0) < 3600: continue
                if self._vgi_fresh(sid, dn.get(str(sid)), time.time()): C.remove(sid); continue   # TK_V0.9.48 以前這裡「7 天內做過就跳過」→ 0.9.46 要重做的那些永遠輪不到
                C.remove(sid); jobs[sid] = {'sid': sid, 'name': '', 'done': 0, 'total': 0, 'wait': '', 't': time.time()}
                return sid
        return None

    def _vgi_onepass(self, sid, J):
        """🧪 實驗 A：每個 MP4 只開一次 FFmpeg（顯示卡解碼、只解關鍵格、硬碟最低優先權），一次做出整段每 30 秒一張；
        檔名跟原本一張一張做的完全一樣（照原本的算法算秒數）. 回傳 None＝這場沒做完（剩下的交給原本的做法），否則 (做了幾張, 影片幾秒)."""
        import hashlib
        try: R = self._hist_ranges(sid)
        except Exception: R = []
        if not R: return None
        files = {p.name: p for p in self._edit_src_files(sid)}; ff = self._experiment_ffmpeg()
        if not ff or not files: return None
        root = self._edit_roots()[0] / '_thumbs'; S = self._vg_step(sid); want = {}     # V1.5.13 新場次 15 秒一張；{檔名: {第幾張輸出(1 起): 存成幾秒.jpg}}
        for a, b, nm, off in R:
            f = math.ceil(float(off) / S) * S; f1 = float(off) + (b - a); W = want.setdefault(nm, {})
            while f < f1 - 0.5:
                L = f - off + a; t = int(max(0.0, L - a + off))                # 跟 _vg_thumb 一模一樣的算法（浮點誤差也一樣）
                W.setdefault(int(round(f / S)) + 1, set()).add(t); f += S
        names = [nm for nm in want if nm in files and want[nm]]
        if not names or len(names) < len(want): return None
        J['total'] = len(names); J['done'] = 0; made = 0; vid = 0.0
        for k, nm in enumerate(names):
            tw = time.time()
            while True:                                                         # 等電腦閒（CPU 忙時用慢速也可以；最多 10 分鐘）
                ok, why = self._vgi_idle(fx=bool(J.get('fx')), slow=True)
                if ok: break
                J['wait'] = why; J['t'] = time.time()
                if time.time() - tw > 600 or not self.cfg('vg.idle_pre'): return None
                time.sleep(5)
            J['wait'] = '🧪 整段一次做（顯示卡解碼）'
            p = files[nm]; d = root / f"{int(sid)}_{hashlib.md5(nm.encode('utf-8')).hexdigest()[:10]}_g360"; d.mkdir(parents=True, exist_ok=True)
            W = want[nm]
            if all((d / f'{t}.jpg').exists() for ts in W.values() for t in ts): J['done'] = k + 1; continue
            tmp = d / f'.op_{os.getpid()}_{threading.get_ident()}'; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True, exist_ok=True)
            got = []; ok_file = False
            if S == 30 and self._exp_mode('vg_2s') == 'A' and self._exp_mode('hl_2s') == 'A' and self._cg2_level() == 0 and not (d / '2s' / 'gray.bin').exists():   # C 槽守門員亮燈時不做（不留還要寫一堆）   # TK_V0.8.34.027 🧪 順便做每 2 秒圖＋動作資料（精選之後直接用、不再重讀這個 MP4）
                r2 = None
                try: r2 = self._vgi_2s_file(sid, nm, p, d, tmp, ff, J, W)
                except Exception: r2 = None
                if r2 is not None:
                    made += r2; vid += max((b - a) for a, b, nm2, off in R if nm2 == nm)
                    J['done'] = k + 1; J['t'] = time.time()
                    if not self.cfg('vg.idle_pre'): return None
                    continue
                shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True, exist_ok=True)
            try:
                for gpu in ((True, False) if _gpu_dec_ok() else (False,)):
                    cmd = [ff, '-hide_banner', '-nostdin', '-loglevel', 'error', '-y'] + (['-hwaccel', 'cuda'] if gpu else []) + \
                          ['-threads', '2', '-skip_frame', 'nokey', '-i', str(p), '-map', '0:v:0', '-an', '-sn', '-dn',
                           '-vf', f'fps=1/{S},scale=-2:360:flags=fast_bilinear', '-q:v', '6', str(tmp / '%06d.jpg')]
                    rc = -1; gov = _IoGovernor.get(); pr = None
                    try:                                                        # 硬碟最低優先權、E 很忙時自動暫停（不經過轉檔排隊，不影響它的「取消」）
                        gov.wait()
                        if _app_closing(): raise RuntimeError('closing')
                        pr = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **_no_window_kwargs(idle=True))
                        _io_low_proc(pr); gov.add(pr)
                        try: rc = pr.wait(timeout=max(900, sum(len(v) for v in W.values()) * 10))
                        except subprocess.TimeoutExpired: pr.kill(); pr.wait(); rc = -9
                    except Exception: rc = -1
                    finally:
                        if pr is not None:
                            try: gov.remove(pr)
                            except Exception: pass
                    got = sorted(tmp.glob('*.jpg'))
                    if rc == 0 and got: J['gpu'] = gpu; break
                    for f in got: f.unlink()
                    got = []
                for f in got:
                    try: idx = int(f.stem)
                    except Exception: continue
                    ts = W.get(idx)
                    if not ts or f.stat().st_size <= 300: continue
                    for t in sorted(ts):
                        o = d / f'{t}.jpg'
                        if not o.exists(): shutil.copyfile(str(f), str(o)); made += 1
                ok_file = bool(got)
            finally: shutil.rmtree(tmp, ignore_errors=True)
            if not ok_file: return None                                         # 這個檔做不出來：交給原本的做法
            vid += max((b - a) for a, b, nm2, off in R if nm2 == nm)
            J['done'] = k + 1; J['t'] = time.time()
            if not self.cfg('vg.idle_pre'): return None
        return (made, vid)

    def _vgi_2s_file(self, sid, nm, p, d, tmp, ff, J, W):
        """TK_V0.8.34.027 整段一次做預覽圖時順便：每個關鍵格存一張 360 高的圖（約每 2 秒）＋ 32×56 灰階動作資料（gray.bin）.
        做完交給 _hl_2s_finish：挑出每 30 秒的預覽圖、把整批留成「每 2 秒圖」（C 槽守門員沒亮燈才留）. 回傳做了幾張 30 秒預覽圖；不成功回 None（照原本的做法）."""
        J['wait'] = '🧪 整段一次做（順便每 2 秒圖）'
        fc = '[0:v]split=2[a][b];[a]scale=-2:360:flags=fast_bilinear[A];[b]scale=32:56:flags=area,format=gray,showinfo[B]'
        for gpu in ((True, False) if _gpu_dec_ok() else (False,)):
            shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True, exist_ok=True)
            cmd = [ff, '-hide_banner', '-nostdin', '-loglevel', 'info', '-y'] + (['-hwaccel', 'cuda'] if gpu else []) + \
                  ['-threads', '2', '-skip_frame', 'nokey', '-i', str(p), '-filter_complex', fc,
                   '-map', '[A]', '-fps_mode', 'passthrough', '-q:v', '6', str(tmp / '%06d.jpg'), '-map', '[B]', '-fps_mode', 'passthrough', '-f', 'rawvideo', str(tmp / 'gray.bin')]
            gov = _IoGovernor.get(); pr = None; pts = []; rc = -1
            try:
                gov.wait()
                if _app_closing(): raise RuntimeError('closing')
                pr = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, **_no_window_kwargs(idle=True))
                _io_low_proc(pr); gov.add(pr)
                def _err(pp=pr, out=pts):
                    for ln in iter(pp.stderr.readline, b''):
                        i = ln.find(b'pts_time:')
                        if i >= 0:
                            try: out.append(float(ln[i + 9:].split()[0]))
                            except Exception: out.append(None)
                th = threading.Thread(target=_err, daemon=True); th.start()
                try: rc = pr.wait(timeout=max(1800, sum(len(v) for v in W.values()) * 15))
                except subprocess.TimeoutExpired: pr.kill(); pr.wait(); rc = -9
                th.join(timeout=5)
            except Exception: rc = -1
            finally:
                if pr is not None:
                    try: gov.remove(pr)
                    except Exception: pass
            jp = sorted(tmp.glob('*.jpg')); gb = tmp / 'gray.bin'
            try: gsz = gb.stat().st_size
            except Exception: gsz = 0
            n = gsz // (32 * 56)
            if rc == 0 and jp and n and len(pts) == n == len(jp):
                J['gpu'] = gpu
                before = sum(1 for ts in W.values() for t in ts if (d / f'{t}.jpg').exists())
                self._hl_2s_finish(sid, {nm: (tmp, pts, True)}, keep=self._cg2_level() == 0)
                after = sum(1 for ts in W.values() for t in ts if (d / f'{t}.jpg').exists()); total = sum(len(ts) for ts in W.values())
                shutil.rmtree(tmp, ignore_errors=True)
                return max(0, after - before) if total and after >= 0.95 * total else None    # TK_V0.8.34.028 關鍵格間隔太大、30 秒格子沒補齊：交給原本的做法補（每 2 秒圖照留）
        shutil.rmtree(tmp, ignore_errors=True)
        return None

    def _vgi_job(self, sid):
        st = self._vgi_state(); J = st['jobs'].get(sid) or {}; S = self._vg_step(sid); t_job = time.time()   # V1.5.13 新場次 15 秒一張
        try:
            J['name'] = self._shp_name(sid)
            m_ = self._exp_mode('vgi_onepass'); arm = 'A' if m_ == 'A' or (m_ == 'ab' and int(sid) % 2 == 0) else 'B'     # TK_V0.8.18.002 🧪 A／B 對照
            if arm == 'A':
                r_ = None
                try: r_ = self._vgi_onepass(sid, J)
                except Exception as ex:
                    try: self._wd_log(f'🧪 預覽圖整段一次做：#{sid:05d} 出錯 {type(ex).__name__}: {ex}（改用原本的做法）')
                    except Exception: pass
                if r_:
                    self._exp_stat('vgi_onepass', 'A', sec=time.time() - t_job, vid=r_[1], pics=r_[0], gpu=1 if J.get('gpu') else 0)
                    self._vgi_mark(sid, True); st['sess'] = st.get('sess', 0) + 1; st['made'] = st.get('made', 0) + r_[0]; return
                J['wait'] = ''
            try: R = self._hist_ranges(sid)
            except Exception: R = []
            grid = []                                                           # [(開播第幾秒, 第幾段)]
            for ri, (a, b, nm, off) in enumerate(R):
                f = math.ceil(float(off) / S) * S; f1 = float(off) + (b - a)
                while f < f1 - 0.5: grid.append((f - off + a, ri)); f += S
            if not grid: self._vgi_mark(sid, False); return
            J['total'] = len(grid); J['t'] = time.time(); i = 0; fails = 0; seq = 0; skip_ri = set()
            while i < len(grid):
                if not self.cfg('vg.idle_pre'): return
                L, ri = grid[i]
                if ri in skip_ri: i += 1; J['done'] = i; continue
                ok, why = self._vgi_idle(fx=bool(J.get('fx')), slow=True)
                if ok and why == 'slow' and not self._vgi_slow_slot(sid): ok, why = False, 'CPU 忙：另一部在慢慢做，這部先等'
                if not ok: J['wait'] = why; J['t'] = time.time(); time.sleep(3); continue          # 等電腦閒：不算卡住
                slow = why == 'slow'; J['wait'] = 'CPU 忙：用閒置優先權慢慢做（不搶錄影）' if slow else ''
                if time.time() - J['t'] > 120:                                  # V0.7.32 2 分鐘都沒進度：做到 80% 以上就算完成（片尾常常對不上），不到就先換下一部
                    if i >= 0.8 * len(grid): self._vgi_mark(sid, True); J['wait'] = '片尾沒畫面，算完成'
                    else: st.setdefault('skip', {})[sid] = time.time(); J['wait'] = '卡住，先換下一部'
                    try: self._wd_log(f'檔案總管預覽圖：#{sid:05d} 2 分鐘沒進度（{i}/{len(grid)}），' + ('算完成' if i >= 0.8 * len(grid) else '先換下一部'))
                    except Exception: pass
                    return
                try: r = self._vg_thumb(sid, L, h=360, prio=3, step=S)
                except Exception: r = None
                if slow: time.sleep(1.5)                                        # V0.7.41 CPU 忙時：一張一張、中間停一下
                if r is None:
                    ok2, _w = self._vgi_idle(fx=bool(J.get('fx')), slow=True)
                    if not ok2: continue                                        # 被搶先（你在用）：等一下再做同一張
                    fails += 1; seq += 1
                    if seq >= 4: skip_ri.add(ri); seq = 0                       # 這一段後面連續沒畫面（時間軸對不起來）：跳過這段剩下的
                    i += 1; J['done'] = i; continue
                seq = 0; i += 1; J['done'] = i; J['t'] = time.time(); st['made'] = st.get('made', 0) + 1
                time.sleep(0.05)
            self._vgi_mark(sid, fails <= max(30, len(grid) // 4)); st['sess'] = st.get('sess', 0) + 1
            try:
                if arm == 'B' and m_ != 'B': self._exp_stat('vgi_onepass', 'B', sec=time.time() - t_job, vid=sum(b - a for a, b, _n, _o in R), pics=i - fails)
            except Exception: pass
        except Exception as ex:
            try: self._wd_log(f'檔案總管預覽圖：#{sid:05d} 出錯 {type(ex).__name__}: {ex}')
            except Exception: pass
            st.setdefault('skip', {})[sid] = time.time()
        finally:
            st['jobs'].pop(sid, None)
            try:
                if st.get('slow_sid') == sid: st['slow_sid'] = None
            except Exception: pass
            try:
                with st['lock']: st['cand'] = [x for x in (st.get('cand') or []) if x != sid]     # 做過了：清單快取裡拿掉，不會又被挑到
            except Exception: pass

    def _vgi_info(self):
        st = self._vgi_state()
        try: left = len(self._vgi_candidates())
        except Exception: left = 0
        jobs = [dict(x) for x in list((st.get('jobs') or {}).values())]
        try: left = len([x for x in (st.get('cand') or []) if x not in (st.get('jobs') or {})]) if st.get('cand') is not None else left
        except Exception: pass
        return {'on': bool(self.cfg('vg.idle_pre')), 'running': bool(st.get('running2')), 'cur': jobs[0] if jobs else None, 'jobs': jobs, 'left': left, 'made': st.get('made', 0), 'sess': st.get('sess', 0)}

    def _hot_save(self):
        C = self._hot_cache()
        try:
            if len(C) > 2500:
                for k in sorted(C, key=lambda k: float(C[k].get('t') or 0))[:len(C) - 2000]: C.pop(k, None)
            fp = Path(PACKAGE_ROOT) / '_DB_SSD' / 'fxh_hot.json'; fp.parent.mkdir(parents=True, exist_ok=True); tp = fp.with_suffix('.tmp')
            tp.write_text(json.dumps(C, ensure_ascii=False), encoding='utf-8'); os.replace(str(tp), str(fp)); self._hot_S()['sv'] = time.time()
        except Exception: pass

    def _hot_sessions(self, days):
        """最近 days 天下播、檔案總管還有 MP4 的場次 → [(sid, 帳號, 開播時間, 下播時間)]，新的在前（最多 400 場）。只問一次資料庫＋現成的影片索引."""
        now = time.time(); out = []
        rows = self._web_db("SELECT id, username, live_start_epoch, started_at, ended_at FROM sessions WHERE started_at >= ? AND status IN ('ENDED','DISCONNECTED') AND ended_at IS NOT NULL ORDER BY id DESC LIMIT 3000",
                            (time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(now - (days + 1.5) * 86400)),))
        try: ix = self._vb_index() or {}
        except Exception: ix = {}
        for sid, u, ep, sa, en in rows:
            try:
                te = datetime.fromisoformat(str(en)).timestamp()
                if now - te > days * 86400 or not ix.get(int(sid)): continue
                e0 = float(ep or 0) or datetime.fromisoformat(str(sa)).timestamp()
            except Exception: continue
            out.append((int(sid), str(u or ''), e0, te))
            if len(out) >= 400: break
        return out

    def _hot_work(self, todo):
        """背景執行緒：一場一場算（只讀資料庫），電腦忙就停."""
        S = self._hot_S(); C = self._hot_cache(); n = 0
        try:
            for sid, te in todo:
                if _app_closing(): break
                try:
                    bz, why = self._busy_guard(ignore_c=True)[:2]
                    if bz: S['msg'] = f'電腦忙（{why}），先找到這裡，等一下再按一次'; break
                except Exception: pass
                try:
                    d = self._hl_analyze(int(sid))
                    C[str(sid)] = {'t': round(time.time()), 'te': round(te), 'dur': d.get('dur') or 0, 'nc': d.get('nc') or 0, 'segs': [[int(a), int(b), float(sc), [str(x) for x in tg]] for a, b, sc, tg in (d.get('segs') or [])][:15]}
                except Exception as ex:
                    C[str(sid)] = {'t': round(time.time()), 'te': round(te), 'dur': 0, 'nc': 0, 'segs': [], 'err': f'{type(ex).__name__}: {ex}'[:120]}
                n += 1; S['done'] = n
                if n % 20 == 0: self._hot_save()
                time.sleep(0.25)                                                # 兩場中間讓一下
        finally:
            if n: self._hot_save()
            S['busy'] = False
        return n

    def _hot_feed(self, q):
        """GET fxh/hot（只讀）：days＝最近幾天下播的（1／2／3／7）、u＝主播、go=1＝還沒算過的場次現在去算（背景，最多 80 場一批）. 回目前有的結果＋進度."""
        S = self._hot_S(); C = self._hot_cache()
        try: days = max(0.5, min(7.0, float(q.get('days') or 1)))
        except Exception: days = 1.0
        u_ = str(q.get('u') or ''); go = str(q.get('go') or '') in ('1', 'true')
        SS = self._hot_sessions(days); nm = getattr(self, 'streamer_names', {}) or {}
        miss = [(sid, te) for sid, u, e0, te in SS if not (C.get(str(sid)) and float(C[str(sid)].get('te') or 0) >= te - 1)]
        if go and miss:
            with S['lk']:
                if not S['busy']:
                    S.update(busy=True, done=0, total=min(80, len(miss)), msg='')
                    threading.Thread(target=self._hot_work, args=(miss[:80],), name='TikLiveHot', daemon=True).start()
        try: ML = list(self._mark_list())
        except Exception: ML = []
        mk = {}
        for m in ML:
            if m.get('st') in ('wait', 'done'): mk.setdefault(int(m.get('sid') or 0), []).append((float(m.get('t') or 0), str(m.get('st'))))
        items = []; users = Counter()
        for sid, u, e0, te in SS:
            c = C.get(str(sid))
            if not c: continue
            for a, b, sc, tg in c.get('segs') or []:
                users[u] += 1
                if u_ and u != u_: continue
                st_ = next((st for t, st in mk.get(sid, []) if abs(t - min(b, a + 170)) < 3), '')   # 網頁按「📌 剪下來」送的就是這個時間點（太長的只剪前 170 秒）
                items.append({'sid': sid, 'u': u, 'nm': str(nm.get(u) or u), 'a': a, 'b': b, 'sc': round(sc, 1), 'tg': tg, 'lt': round(e0 + a), 'mk': st_})
        items.sort(key=lambda x: -x['sc'])
        lab = {k: [v[0], v[1]] for k, v in self._hl_kw().items()}; lab.update({k: list(v) for k, v in self._hl_meta().items()})
        return {'ok': True, 'items': items[:200], 'total': len(items), 'sess': len(SS), 'have': len(SS) - len(miss), 'miss': len(miss), 'busy': bool(S['busy']), 'done': S['done'], 'batch': S['total'], 'msg': S.get('msg') or '',
                'users': [[uu, str(nm.get(uu) or uu), c] for uu, c in users.most_common(60)], 'lab': lab, 'days': days, 'now': time.time()}

    def _vb_kind_rows(self, rows, kind):
        """TK_V0.9.80 檔案總管分四種看：live 直播錄影／phone 手機場次（P 編號）／nv 只錄聲音暫存 5 天（冗餘另外一個畫面）."""
        if kind not in ('live', 'phone', 'nv', 'old'): return rows
        base = getattr(self, 'PHONE_SID_BASE', 9000000); nv = self._nvt_live_sids(); D = self._nvt_load(); out = []
        gs = self._g_sids() if kind in ('live', 'nv') else set()                # TK_V1.0.92 G 級自動傳 YouTube，不用在檔案總管分類
        for r in rows or []:
            try: sid = int(r.get('sid') or 0)
            except Exception: continue
            if sid in gs: continue
            if kind == 'phone' and base <= sid < 9500000: out.append(r)
            elif kind == 'old' and sid >= 9500000: out.append(r)                # V1.6.02 使用者 12/26：舊 YouTube 帳號（TPC20001）自己一類
            elif kind == 'nv' and sid in nv:
                e = D.get(sid) or {}; r['nvl'] = round((e.get('t', 0) + self.NV_KEEP_DAYS * 86400 - time.time()) / 86400, 1); out.append(r)
            elif kind == 'live' and sid < base and sid not in nv: out.append(r)
        return out

    def _vb_kind_wrap(self, res, kind, order):
        if not kind or not isinstance(res, dict) or not isinstance(res.get('rows'), list): return res
        try:
            res = dict(res); res['rows'] = self._vb_kind_rows(res['rows'], kind); res['kind'] = kind
            if kind == 'nv' and order in ('', 'new', 'exp'):                     # TK_V0.9.100 只錄聲音：快到期的排最上面（預設）
                res['rows'].sort(key=lambda r: (float(r.get('nvl') if r.get('nvl') is not None else 99), -int(r.get('sid') or 0))); res['order'] = 'exp'
        except Exception: pass
        return res

    def _vb_kinds(self):
        """四種的數量／大小（選單上顯示用）."""
        out = {'phone': {'n': 0, 'b': 0}, 'old': {'n': 0, 'b': 0}, 'nv': {'n': 0, 'b': 0, 'days': self.NV_KEEP_DAYS}, 'orph': {'b': None}}
        try:
            base = getattr(self, 'PHONE_SID_BASE', 9000000); vb = self._vb_index() or {}
            for sid, fl in vb.items():
                if int(sid) >= base:
                    k_ = 'old' if int(sid) >= 9500000 else 'phone'; out[k_]['n'] += 1
                    for f in fl or []:
                        try: out[k_]['b'] += Path(f).stat().st_size
                        except Exception: pass
            gs = self._g_sids(); nv = self._nvt_live_sids() - gs; out['nv']['n'] = sum(1 for x in nv if vb.get(x)); out['nv']['b'] = sum(v for k, v in (self._nvt_bytes() or {}).items() if int(k) not in gs)
            ob = self._orph_bytes()
            if ob is not None: out['orph']['b'] = sum(ob.values())
        except Exception: pass
        out['ok'] = True; return out

    def open_streamer_profile(self, uid):
        """Open https://www.tiktok.com/@uid in the default browser (to check the account by hand)."""
        from PySide6.QtGui import QDesktopServices
        u=str(uid or '').lstrip('@').strip()
        if not u: return False
        url=QUrl('https://www.tiktok.com/@'+u)
        ok=QDesktopServices.openUrl(url)
        self.statusBar().showMessage(('已用瀏覽器開啟 ' if ok else '無法開啟瀏覽器：')+url.toString())
        return ok

    def open_streamer_export(self):
        dlg=self._build_export_dialog()
        if dlg.exec()!=QDialog.Accepted: return
        uids=self._checked_uids(dlg._table)
        base=QFileDialog.getExistingDirectory(self,'選擇要存放匯出資料夾的位置',str(Path.home()/'Desktop'))
        if not base: return
        try: out=self.export_streamers_to(base,uids)
        except Exception as e:
            QMessageBox.warning(self,'匯出主播清單','匯出失敗：'+str(e)); return
        QMessageBox.information(self,'匯出主播清單',f'已匯出 {len(uids)} 位主播到：\n{out}\n\n把整個資料夾複製到其他電腦，在主播清單按「匯入清單」選裡面的 {self.EXPORT_FILE} 即可。')

    def open_streamer_import(self):
        path,_=QFileDialog.getOpenFileName(self,'選擇主播清單檔案',str(Path.home()/'Desktop'),f'TikLive 主播清單 ({self.EXPORT_FILE} *.json)')
        if not path: return
        try: entries=self.read_streamer_export(path)
        except Exception as e:
            QMessageBox.warning(self,'匯入主播清單','讀取失敗：'+str(e)); return
        self._streamer_last_live(0)
        dlg=self._build_import_dialog(entries,path); dlg.exec()

    def _sysf_info(self, d):
        d = str(d or '').upper()[:2] if d else ''
        st = self._sysf_state(); out = {'ok': True, 'running': st['running'] and st.get('d') == d, 'n': st.get('n', 0), 'b': st.get('b', 0), 'msg': st.get('msg', '')}
        try: out['res'] = json.loads(self._sysf_path(d).read_text(encoding='utf-8'))
        except Exception: out['res'] = None
        out['cat'] = {k: list(v) for k, v in self.SYSF_CAT.items()}
        return out

    def _sysf_play_path(self, d, p):
        """V1.5.24 系統檔案清單點檔案直接播：只放行「上次掃描清單裡真的有列出來」的影片／錄音檔（不能拿來讀任意檔案）."""
        d = str(d or '').upper()[:2] if d else ''; p = str(p or '')
        if Path(p).suffix.lower() not in ('.mp4', '.m4v', '.mov', '.m4a', '.mp3'): return None
        try: R = json.loads(self._sysf_path(d).read_text(encoding='utf-8'))
        except Exception: return None
        seen = [False]
        def walk(o):
            if seen[0]: return
            if isinstance(o, dict):
                if o.get('p') == p: seen[0] = True; return
                for v in o.values(): walk(v)
            elif isinstance(o, list):
                for v in o: walk(v)
        walk(R)
        if not seen[0]: return None
        fp = Path(p)
        return fp if fp.is_file() else None

    def _sysf_start(self, d):
        d = str(d or '').upper()[:2] if d else ''
        if d and not re.fullmatch(r'[A-Z]:', d): return {'ok': False, 'message': '磁碟代號不對'}
        st = self._sysf_state()
        if st['running']: return {'ok': False, 'message': '上一個清單還在掃描（' + st.get('msg', '') + '）'}
        st.update(running=True, d=d, n=0, b=0, msg='準備中', t0=time.time())
        threading.Thread(target=self._sysf_run, args=(d,), name='TikLiveSysFiles', daemon=True).start()
        return {'ok': True, 'message': f'開始掃描 {d or "影片庫"}（在背景、慢慢掃，不會拖慢錄影）'}

    def _sysf_run(self, d):
        """只讀：掃整顆硬碟（電腦忙就放慢），把「系統檔案」那層的每個檔分類、加總到資料夾（前 3 層），留最大的檔案."""
        import heapq
        st = self._sysf_state()
        try:
            root = (d + '\\') if d else str(Path(self._lib_root()))
            ex = set()
            for sid_, fl in (self._vb_index(fresh=True) or {}).items():
                for f in fl or []: ex.add(str(f).replace('\\', '/').lower())
            orph = set()
            try:
                for _fid, fp, _sz in self._orph_files(14) or []: orph.add(str(fp).replace('\\', '/').lower())
            except Exception: pass
            try: eroots = [str(Path(r_).resolve()).replace('\\', '/').lower().rstrip('/') + '/' for r_ in self._edit_roots()]
            except Exception: eroots = []
            S = {}
            try:
                for sid_, u_, ls_, sa_ in self._web_db('SELECT id,username,live_start_epoch,started_at FROM sessions') or []: S[int(sid_)] = (str(u_ or ''), ls_, str(sa_ or ''))
            except Exception: pass
            NV = {str(x) for x in (getattr(self, 'novideo_streamers', None) or set())}
            YS = {}; MX = {}                                                    # V1.5.14 沒對上場次的 MP4 再分：YouTube 傳好／排隊中／主播刪了／有場次沒傳／認不出
            try:
                for x_ in self._yt_q().get('items') or []:
                    try: sx_ = int(x_.get('sid') or 0)
                    except Exception: continue
                    st_ = x_.get('state')
                    if st_ == 'ready': YS[sx_] = 'ok'
                    elif st_ not in ('done', 'skip', 'gone', 'del', 'err') and YS.get(sx_) != 'ok': YS[sx_] = 'q'
            except Exception: pass
            def mx_add(fp, sz):
                m_ = re.search(r'session_(\d+)', fp) or re.search(r'#(\d{5})', fp); sx_ = int(m_.group(1)) if m_ else 0
                k_ = ('yt_ok' if YS.get(sx_) == 'ok' else 'yt_q' if YS.get(sx_) == 'q' else 'reg' if sx_ in S else 'gone') if sx_ else 'unk'
                if sx_ and k_ == 'gone' and YS.get(sx_) == 'ok': k_ = 'yt_ok'
                x_ = MX.setdefault(k_, {'b': 0, 'n': 0, 'f': {}, 's': set()}); x_['b'] += sz; x_['n'] += 1
                if sx_: x_['s'].add(sx_)
                dk_ = os.path.dirname(fp); x_['f'][dk_] = x_['f'].get(dk_, 0) + sz
            def nv_of(fp):                                                      # TK_V0.9.77 只錄聲音主播的檔另外拉出來
                if not NV: return False
                m_ = re.search(r'session_(\d+)', fp) or re.search(r'#(\d{5})', fp)
                x_ = S.get(int(m_.group(1))) if m_ else None
                return bool(x_ and x_[0] in NV)
            rn = len(root.replace('\\', '/').rstrip('/').split('/'))
            D = {}; cats = {}; TOP = []; CTOP = {}; n = 0; tot = 0; skipped = []; t_last = time.time()
            def cat_of(pl, ext):
                if '$recycle.bin' in pl: return 'bin'
                if '/_冗餘暫放/' in pl: return 'hold'
                if '/_手機錄屏/' in pl: return 'phone'
                if any(pl.startswith(e_) for e_ in eroots) or '/all_edit/' in pl or '/edit_' in pl and '_#' in pl: return 'edit'
                if ext in ('.m4a', '.aac', '.mp3', '.wav', '.opus'): return 'm4a'
                if ext == '.flv': return 'flv'
                if ext in ('.mp4', '.mov', '.mkv', '.ts'): return 'mp4x'
                if ext in ('.jpg', '.jpeg', '.png', '.webp', '.gif'): return 'img'
                if ext in ('.json', '.jsonl', '.db', '.sqlite', '.log', '.txt', '.srt', '.vtt', '.csv', '.ini'): return 'data'
                if ext in ('.part', '.tmp') or pl.endswith('.part.mp4'): return 'part'
                return 'other'
            stack = [root]
            while stack:
                if getattr(self, '_handoff', False) or getattr(QApplication.instance(), '_tlm_closing', False): raise RuntimeError('程式關閉')
                cur = stack.pop()
                try: it = list(os.scandir(cur))
                except Exception: skipped.append(cur); continue
                for e in it:
                    try:
                        if e.is_symlink(): continue
                        if e.is_dir(follow_symlinks=False): stack.append(e.path); continue
                        sz = e.stat(follow_symlinks=False).st_size
                    except Exception: continue
                    fp = e.path; pl = fp.replace('\\', '/').lower()
                    if pl in ex or pl in orph: continue
                    n += 1; tot += sz; ext = os.path.splitext(pl)[1]; k = cat_of(pl, ext)
                    if k in ('m4a', 'flv', 'img', 'mp4x', 'part', 'data') and nv_of(fp): k = 'nv'
                    if k == 'mp4x':
                        try: mx_add(fp, sz)
                        except Exception: pass
                    c_ = cats.setdefault(k, [0, 0]); c_[0] += sz; c_[1] += 1
                    parts = fp.replace('\\', '/').split('/')
                    for dep in range(1, 4):                                         # 前 3 層資料夾加總
                        if len(parts) - 1 < rn + dep - 1 + 1: break
                        key = '/'.join(parts[:rn + dep])
                        x = D.get(key)
                        if x is None: x = D[key] = {'s': 0, 'n': 0, 'c': {}, 'top': []}
                        x['s'] += sz; x['n'] += 1; x['c'][k] = x['c'].get(k, 0) + sz
                        if len(x['top']) < 25: heapq.heappush(x['top'], (sz, fp))
                        elif sz > x['top'][0][0]: heapq.heapreplace(x['top'], (sz, fp))
                    if len(TOP) < 300: heapq.heappush(TOP, (sz, fp))
                    elif sz > TOP[0][0]: heapq.heapreplace(TOP, (sz, fp))
                    h_ = CTOP.setdefault(k, [])
                    if len(h_) < 100: heapq.heappush(h_, (sz, fp))
                    elif sz > h_[0][0]: heapq.heapreplace(h_, (sz, fp))
                    if n % 400 == 0:
                        st.update(n=n, b=tot, msg=f'掃了 {n} 個檔、{tot / 1e9:.1f} GB')
                        try: bz_ = self._busy_guard()[0]
                        except Exception: bz_ = False
                        time.sleep(0.3 if bz_ else 0.02)                            # 電腦忙：放慢
            st['msg'] = '整理中'
            def info(fp, sz):
                """每個檔：為什麼在這裡、哪一場、時間."""
                pl = fp.replace('\\', '/').lower(); ext = os.path.splitext(pl)[1]; k0 = cat_of(pl, ext); k = 'nv' if k0 in ('m4a', 'flv', 'img', 'mp4x', 'part', 'data') and nv_of(fp) else k0; o = {'p': fp, 's': sz, 'k': k}
                try: stt = os.stat(fp); o['mt'] = int(stt.st_mtime); o['ct'] = int(getattr(stt, 'st_birthtime', 0) or stt.st_ctime)
                except Exception: pass
                m_ = re.search(r'session_(\d+)', fp) or re.search(r'#(\d{5})', fp)
                if m_:
                    sid_ = int(m_.group(1)); o['sid'] = sid_; x_ = S.get(sid_)
                    if x_: o['u'] = x_[0]; o['nm'] = self.streamer_names.get(x_[0], x_[0]); o['st'] = x_[2][:16]
                    else: o['gone'] = 1
                why = self.SYSF_CAT.get(k, ('', ''))[1]
                if k == 'flv': why = '錄影原始檔還沒轉成 MP4' + ('（這場還在排隊或轉檔失敗）' if m_ else '（認不出是哪一場）')
                elif k == 'mp4x':
                    why = ('有場次編號，但影片庫的場次紀錄沒登記這支 MP4（可能是重複、改過名、或還在搬）' if m_ else '影片庫找不到它的場次紀錄') + ('；放未滿 14 天，所以還不算冗餘' if o.get('mt') and time.time() - o['mt'] < 14 * 86400 else '')
                elif k == 'm4a': why = '這場直播的錄音檔' + ('' if m_ else '（認不出是哪一場）')
                elif k == 'part': why = '做到一半的暫存檔' + ('（超過 1 天了，多半是當掉留下的，可以刪）' if o.get('mt') and time.time() - o['mt'] > 86400 else '（可能正在用）')
                if k == 'nv': why = '只錄聲音的主播 · ' + {'m4a': '錄音檔', 'flv': '錄影原始檔，還沒轉成 MP4', 'img': '截圖', 'mp4x': 'MP4 沒登記在場次紀錄（不在 5 天暫存裡）', 'part': '做到一半的暫存檔', 'data': '資料檔'}.get(k0, '')
                if m_ and o.get('gone'): why += '；資料庫已經沒有這一場'
                o['why'] = why; return o
            res = {'d': d, 'root': root, 't': int(time.time()), 'secs': round(time.time() - st['t0'], 1), 'n': n, 'b': tot, 'skip': skipped[:50],
                   'mx': {k: {'b': v['b'], 'n': v['n'], 'ns': len(v['s']), 'f': sorted(([f_, b_] for f_, b_ in v['f'].items()), key=lambda r: -r[1])[:6]} for k, v in MX.items()},
                   'cats': {k: v for k, v in cats.items()}, 'top': [info(fp, sz) for sz, fp in sorted(TOP, reverse=True)],
                   'ctop': {k: [info(fp, sz) for sz, fp in sorted(h_, reverse=True)] for k, h_ in CTOP.items()},
                   'dirs': {k: {'s': v['s'], 'n': v['n'], 'c': v['c'], 'top': [info(fp, sz) for sz, fp in sorted(v['top'], reverse=True)]} for k, v in D.items()}}
            try:
                bn = (self._disk_hist_buf(fresh=True) or {}).get(d) if d else None
                if bn: res['sys'] = int(bn[0]); res['cats']['unread'] = [max(0, int(bn[0]) - tot), 0]; res['tmp'] = int(bn[3]) if len(bn) > 3 else 0
            except Exception: pass
            p = self._sysf_path(d); p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp')
            tp.write_text(json.dumps(res, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)
            st['msg'] = f'完成：{n} 個檔、{tot / 1e9:.1f} GB（{res["secs"]:.0f} 秒）'
            try: self._wd_log(f'系統檔案清單：{d or "影片庫"} {n} 個檔 {tot / 1e9:.1f} GB')
            except Exception: pass
        except Exception as ex: st['msg'] = f'掃描失敗：{ex}'
        finally: st['running'] = False

    def open_conn_gov(self):
        """Desktop: 連線管控狀態 + 簽章 API Key + 主播縮編建議 (same data as the web page)."""
        d = getattr(self, '_cg_dlg', None)
        if d is not None:
            try: d.raise_(); d.activateWindow(); return
            except Exception: pass
        dlg = QDialog(self); dlg.setWindowTitle('🚦 連線管控／主播縮編'); dlg.resize(1080, 760); self._cg_dlg = dlg; dlg.setAttribute(Qt.WA_DeleteOnClose)
        lay = QVBoxLayout(dlg); lay.setSpacing(8)
        status = QLabel('讀取中…'); status.setWordWrap(True); status.setTextFormat(Qt.RichText); status.setObjectName('hero'); lay.addWidget(status)
        status.linkActivated.connect(lambda h: self._rsq_link(h, dlg))           # V0.7.42.044 漏錄補救的連結
        kr = QHBoxLayout(); kr.addWidget(QLabel('簽章 API Key（Euler Stream，免費註冊）：'))
        ke = QLineEdit(); ke.setEchoMode(QLineEdit.Password); ke.setPlaceholderText('貼上你在 eulerstream.com 拿到的 API Key（只存在這台電腦）'); kr.addWidget(ke, 1)
        kb = QPushButton('儲存'); kr.addWidget(kb); kx = QPushButton('移除'); kr.addWidget(kx); lay.addLayout(kr)
        def save_key(v):
            ok, msg = self._cg_key_set(v); QMessageBox.information(dlg, '簽章 API Key', msg) if ok else QMessageBox.warning(dlg, '簽章 API Key', msg); ke.clear(); refresh()
        kb.clicked.connect(lambda: save_key(ke.text())); kx.clicked.connect(lambda: save_key(''))
        info = QLabel(''); info.setWordWrap(True); lay.addWidget(info)
        hdr = ['移除', '主播', '@帳號', '建議', '總場數', '30 天場數', '最後開播', '總鑽石', '30 天鑽石', '連線狀況']
        tbl = QTableWidget(0, len(hdr)); tbl.setHorizontalHeaderLabels(hdr); tbl.verticalHeader().setVisible(False); tbl.setEditTriggers(QAbstractItemView.NoEditTriggers)
        tbl.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch); lay.addWidget(tbl, 1)
        br = QHBoxLayout(); b1 = QPushButton('勾選「建議移除」'); b2 = QPushButton('也勾「可考慮」'); b3 = QPushButton('全部不勾'); br.addWidget(b1); br.addWidget(b2); br.addWidget(b3); br.addStretch()
        bgo = QPushButton('移除勾選的主播（紀錄保留）'); bgo.setObjectName('stop'); br.addWidget(bgo); lay.addLayout(br)
        SUG = {'remove': '🔴 建議移除', 'maybe': '🟠 可考慮', 'keep': '🟢 保留'}
        state = {'rows': []}
        def fill():
            R = self._roster_review(); state['rows'] = R['rows']; tbl.setRowCount(len(R['rows']))
            fmt = lambda t: datetime.fromtimestamp(t).strftime('%Y-%m-%d') if t else '從沒開播'
            for i, r in enumerate(R['rows']):
                ck = QTableWidgetItem(); ck.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled); ck.setCheckState(Qt.Unchecked)
                if r['live']: ck.setFlags(Qt.ItemIsEnabled); ck.setText('直播中')
                tbl.setItem(i, 0, ck)
                vals = [('★ ' if r['pri'] else '') + r['name'], '@' + r['u'], SUG[r['sug']], f"{r['sess']:,}", f"{r['s30']:,}", fmt(r['last']) + (f"（{r['days']:.0f} 天前）" if r['days'] is not None else ''),
                        f"{r['dia']:,}", f"{r['d30']:,}", ('帳號不存在／不能開直播' if r['dead'] else r['et'])]
                for j, v in enumerate(vals): tbl.setItem(i, j + 1, QTableWidgetItem(v))
            tbl.resizeColumnsToContents(); tbl.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
            info.setText(f"主播 {R['n']} 位：🔴 建議移除 {R['remove']} 位、🟠 可考慮 {R['maybe']} 位。依目前設定，每分鐘大約要查 {R['per_min']} 次（上限 {R['rate']} 次）。"
                         + ('' if R['ready'] else f"　（場數統計整理中 {R['stats_done']}/{R['stats_total']}，稍後按「重新整理」會更準）")
                         + '\n建議：從沒開播、超過 60 天沒開播、帳號不存在 → 建議移除；超過 21 天 → 可考慮。直播中、錄影中的不能移除。移除只是不再監控，歷史紀錄和影片都保留。')
        def tick(which):
            for i, r in enumerate(state['rows']):
                it = tbl.item(i, 0)
                if it is None or not (it.flags() & Qt.ItemIsUserCheckable): continue
                it.setCheckState(Qt.Checked if (which == 'remove' and r['sug'] == 'remove') or (which == 'maybe' and r['sug'] in ('remove', 'maybe')) else Qt.Unchecked)
        b1.clicked.connect(lambda: tick('remove')); b2.clicked.connect(lambda: tick('maybe')); b3.clicked.connect(lambda: tick('none'))
        def go():
            us = [state['rows'][i]['u'] for i in range(tbl.rowCount()) if tbl.item(i, 0) is not None and tbl.item(i, 0).checkState() == Qt.Checked]
            if not us: QMessageBox.information(dlg, '主播縮編', '還沒有勾選任何主播'); return
            if QMessageBox.question(dlg, '主播縮編', f'要把這 {len(us)} 位移出監控嗎？\n\n歷史紀錄、影片、錄音都保留；主播清單會先備份到 Package\\roster_backups，之後可以用「匯入清單」加回來。') != QMessageBox.Yes: return
            r = self._roster_remove_many(us, '主程式'); QMessageBox.information(dlg, '主播縮編', r['message']); fill()
        bgo.clicked.connect(go)
        rr = QPushButton('↻ 重新整理'); br.insertWidget(3, rr); rr.clicked.connect(fill)
        def refresh():
            try:
                I = self._cg_info(); S = I['sign']; col = ['#45d483', '#f0ad4e', '#ff6577'][I['level']]
                q = I['q']; txt = (f"<b style='color:{col}'>● 連線管控：{I['level_name'] if I['on'] else '關閉（設定 → 連線管控）'}</b>"
                    f"　每分鐘上限 {I['rate_now']} 次（設定 {I['rate']}）· 剛剛 1 分鐘檢查 {I['att_min']} 次、HTTP 請求 {I['http_min']} 個 · TikTok 拒絕 {I['block_pct']}%（5 分鐘 {I['n5']} 次）"
                    f"<br>排隊：續寫 {q[0]} · 重點 {q[1]} · 一般 {q[2]}（一般平均等 {I['wait_avg']} 秒）· 久未開播放慢 {I['stale']} 位（×{I['stale_mult']}）· 帳號不存在放慢 {I['dead']} 位"
                    + (lambda M: (f"<br>🧠 智慧排程：🔥 熱區加快 {M['hot']} 位（×{M['hot_mult']}）" + (f"：{'、'.join(x['name'] + ' ' + str(x['p']) + '%' for x in M['hot_list'][:6])}" if M['hot_list'] else '') + f" · ❄ 冷門時段放慢 {M['cold']} 位（×{M['cold_mult']}）") if M.get('on') else '<br>🧠 智慧排程：關閉')(I.get('smart') or {})
                    + f"<br>簽章伺服器：今天 {S['n']} 次（成功 {S['ok']}）" + (" · <b style='color:#ff6577'>今天的免費額度用完了</b>，" + f"{S['waiting']} 位直播中的主播在等" if S['limited'] else '')
                    + f" · API Key：{I['key'] or '<b>沒有設定</b>（到 eulerstream.com 免費註冊）'}")
                try:                                                            # V0.7.42.001 錄製檢討（背景算，算好才顯示）
                    rc = (self.__dict__.get('_rv_c') or {}).get(14)
                    rc28 = (self.__dict__.get('_rv_c') or {}).get(28)            # V0.7.42.018 每週趨勢用 28 天
                    if (not rc or time.time() - rc['t'] > 600 or not rc28 or time.time() - rc28['t'] > 600) and not getattr(self, '_rv_busy', False) and time.time() - float(getattr(self, '_rv_fail_t', 0) or 0) > 600:
                        self._rv_busy = True
                        def _w():
                            try:
                                for k_ in (14, 28):                             # V0.7.42.020 各自 try；失敗就 10 分鐘後再試（不會每 3 秒重查）
                                    try: self._rec_review(k_)
                                    except Exception: self._rv_fail_t = time.time()
                            finally: self._rv_busy = False
                        threading.Thread(target=_w, daemon=True).start()
                    if rc:
                        V = rc['d']; CZ = {'down': '🔌 程式沒在跑', 'stale': '💤 久未開播放慢', 'cold': '❄ 冷門時段', 'limited': '🚦 TikTok 限制', 'long': '⛔ 晚超過 30 分', 'interval': '⏱ 一般間隔／排隊'}
                        txt += (f"<br><b>📋 錄製檢討（14 天 {V['lives']} 場）</b>：錄到 9 成以上 <b>{V['good_pct']}%</b>（目標 90%）· 平均錄到 {V['cov_avg']}% · 開播後 {V['late_med']} 分才連上（中位數）· 晚超過 5 分 {V['late5']} 場"
                                + ('<br>原因：' + '　'.join(f"{CZ.get(k, k)} {n}" for k, n in sorted(V['causes'].items(), key=lambda x: -x[1])) if V['causes'] else '')
                                + ('<br>漏最多：' + '、'.join(f"{__import__('html').escape(str(r['name']))}（錄到 {r['cov']}%、晚 {r['late_med']} 分）" for r in V['rows'][:6]) if V['rows'] else ''))
                    if rc28: txt += self._rec_week_html(rc28['d'].get('weeks') or [])
                    rt_ = self.__dict__.get('_rvt_c')                            # V0.7.42.024 今天漏開頭（背景算、1 分鐘一次）
                    if (not rt_ or time.time() - rt_['t'] > 60) and not getattr(self, '_rvt_busy', False) and time.time() - float(getattr(self, '_rvt_fail', 0) or 0) > 300:
                        self._rvt_busy = True
                        def _wt():
                            try: self._rec_today()
                            except Exception: self._rvt_fail = time.time()
                            finally: self._rvt_busy = False
                        threading.Thread(target=_wt, daemon=True).start()
                    if rt_:
                        TD = rt_['d']; CZ2 = {'down': '🔌 程式沒在跑', 'stale': '💤 久未開播放慢', 'cold': '❄ 冷門時段', 'limited': '🚦 TikTok 限制', 'long': '⛔ 晚超過 30 分', 'interval': '⏱ 一般間隔／排隊'}
                        txt += (f"<br><b>⏰ 今天漏開頭</b>（{TD['day']} 開播 {TD['lives']} 場，晚 5 分以上 <b style='color:{'#ff6577' if TD['late'] else '#45d483'}'>{TD['late']}</b> 場）"
                                + ''.join(f"<br>　{__import__('html').escape(str(r['name']))}{'（直播中）' if r['live'] else ''}：{datetime.fromtimestamp(r['T']).strftime('%H:%M')} 開播，晚 {r['late_min']:g} 分 · {CZ2.get(r['cause'], r['cause'])}" for r in TD['rows'][:10]))
                except Exception: pass
                try: txt += self._rsq_html()                                    # V0.7.42.044 漏錄補救
                except Exception: pass
                try:                                                            # V0.7.42.026 智慧功能狀態（放最上面；背景算、1 分鐘一次）
                    sc_ = self.__dict__.get('_smt_c')
                    if (not sc_ or time.time() - sc_['t'] > 60) and not getattr(self, '_smt_busy', False):
                        self._smt_busy = True
                        def _ws():
                            try: self._smt_sum()
                            except Exception: pass
                            finally: self._smt_busy = False
                        threading.Thread(target=_ws, daemon=True).start()
                    if sc_:
                        COL = {'ok': '#45d483', 'warn': '#f0ad4e', 'bad': '#ff6577', 'off': '#8a94a3'}; esc_ = __import__('html').escape
                        txt = ("<b>🤖 智慧功能狀態</b>" + ''.join(f"<br>　{x['ic']} {esc_(x['t'])}：<span style='color:{COL.get(x.get('lv') or '', 'inherit')}'>{esc_(x['v'])}</span>" for x in sc_['d'].get('items') or [])
                               + "<br><br>" + txt)
                except Exception: pass
                status.setText(txt)
            except Exception as ex: status.setText(f'讀取失敗：{ex}')
        t = QTimer(dlg); t.timeout.connect(refresh); t.start(3000)
        dlg.finished.connect(lambda *_: setattr(self, '_cg_dlg', None))
        refresh(); fill(); dlg.show()

    def _cat_check_folder(self, folder, cats, cid):
        f = self._lib_safe(folder)
        if not f or f == '_' or f.startswith('_') or f.lower().startswith('session_'): return None, f'資料夾名稱「{folder}」不能用（不能空白、不能 _ 或 session_ 開頭）'
        if f.upper() in ('ALL_JSON', 'ALL_M4A') or f == 'FLV轉檔失敗': return None, f'「{f}」是影片庫固定使用的資料夾，換個名字'
        if any(x['folder'].lower() == f.lower() and x['id'] != cid for x in cats): return None, f'資料夾「{f}」已經被別的分類用了'
        try:
            d = self._lib_root() / f
            if d.is_dir() and not any(x['folder'].lower() == f.lower() for x in self._cats()) and any(d.glob('session_*')):
                return None, f'影片庫裡已經有「{f}」這個舊錄影資料夾，換個名字'
        except Exception: pass
        return f, ''

    def _cat_add_row(self, c):
        c = dict(c or {'id': '', 'name': '', 'folder': '', 'color': self.CAT_COLORS[len(self._cat_rows) % len(self.CAT_COLORS)]})
        w = QFrame(); w.setObjectName('hero'); g = QHBoxLayout(w); g.setContentsMargins(6, 4, 6, 4); g.setSpacing(6)
        col = QToolButton(); col.setFixedSize(26, 26); col.setToolTip('換顏色')
        name = QLineEdit(c.get('name', '')); name.setPlaceholderText('分類標題（例：舞蹈）')
        fo = QLineEdit(c.get('folder', '')); fo.setPlaceholderText('資料夾名（例：TKD-Dance）')
        dl = QToolButton(); dl.setText('🗑'); dl.setToolTip('刪除這個分類（主播變回未分類、檔案搬回影片庫，不會刪任何影片）')
        g.addWidget(col); g.addWidget(name, 2); g.addWidget(QLabel('📁')); g.addWidget(fo, 2); g.addWidget(dl)
        r = {'w': w, 'id': c.get('id', ''), 'color': c.get('color') or '#8994a4', 'name': name, 'folder': fo, 'colbtn': col}
        def paint(): col.setStyleSheet(f'QToolButton{{background:{r["color"]};border:1px solid {THEME["border_strong"]};border-radius:13px;}}')
        def pick():
            m = QMenu(self)
            for x in self.CAT_COLORS:
                pm = QPixmap(14, 14); pm.fill(QColor(x)); a = m.addAction(QIcon(pm), x); a.triggered.connect(lambda _c=False, x=x: (r.__setitem__('color', x), paint()))
            m.exec(col.mapToGlobal(QPoint(0, col.height())))
        def drop():
            nm = name.text().strip() or '（未命名）'
            if r['id'] and QMessageBox.question(self, '刪除分類', f'刪除分類「{nm}」？\n\n這個分類的主播會變回未分類，檔案搬回影片庫（不會刪任何影片）。\n按「儲存分類」後才會生效。') != QMessageBox.Yes: return
            self._cat_rows.remove(r); w.setParent(None); w.deleteLater()
        col.clicked.connect(pick); dl.clicked.connect(drop); paint()
        self._cat_rows.append(r); self.cat_ed_box.addWidget(w)
        if not c.get('id'): name.setFocus()

    def _cat_save(self):
        cats = [{'id': r['id'], 'name': r['name'].text().strip(), 'folder': (r['folder'].text().strip() or r['name'].text().strip()), 'color': r['color']} for r in self._cat_rows]
        res = self._web_cats_save(json.dumps({'cats': cats}).encode('utf-8'))
        if not res.get('ok'): self.cat_msg.setText(f'<span style="color:#ff5c5c">✖ {res.get("message", "沒有成功")}</span>'); return
        self.cat_msg.setText('<span style="color:#45d483">✔ 分類已儲存，檔案在背景整理</span>'); self._cats_page_refresh(); self._sessions_cat_fill()

    def _cat_fill_filter(self):
        C = self._cat_info or {}; cb = self.cat_flt; cur = cb.currentData(); cb.blockSignals(True); cb.clear(); R = C.get('roster') or []
        cb.addItem(f'全部 {len(R)}', ''); cb.addItem(f'○ 未分類 {sum(1 for r in R if not r["cat"])}', 'none')
        for c in C.get('cats') or []:
            pm = QPixmap(12, 12); pm.fill(QColor(c['color'])); cb.addItem(QIcon(pm), f'{c["name"]} {c.get("count", 0)}', c['id'])
        i = cb.findData(cur); cb.setCurrentIndex(i if i >= 0 else 0); cb.blockSignals(False)

    def _cat_combo(self, cur):
        cb = QComboBox(); cb.addItem('○ 未分類', '')
        for c in (self._cat_info or {}).get('cats') or []:
            pm = QPixmap(12, 12); pm.fill(QColor(c['color'])); cb.addItem(QIcon(pm), f'{c["name"]}（📁 {c["folder"]}）', c['id'])
        i = cb.findData(cur or ''); cb.setCurrentIndex(i if i >= 0 else 0); return cb

    def _cat_fill_roster(self):
        C = self._cat_info or {}; f = self.cat_flt.currentData() or ''
        R = [r for r in C.get('roster') or [] if not f or (not r['cat'] if f == 'none' else r['cat'] == f)]
        cq = self.cat_q.text().strip().lower() if hasattr(self, 'cat_q') else ''
        if cq: R = [r for r in R if cq in str(r.get('name', '')).lower() or cq in str(r.get('u', '')).lower()]
        so = self.cat_sort.currentIndex() if hasattr(self, 'cat_sort') else 0
        try:
            _lab, key, desc = self.CAT_SORTS[so]
            if key: R.sort(key=lambda r: (r.get(key) is None, -(r.get(key) or 0) if desc else (r.get(key) if r.get(key) is not None else 1e18)))
        except Exception: pass
        tb = self.cat_tb; tb.setRowCount(len(R))
        for i, r in enumerate(R):
            for j, s in enumerate((f'{r["n"]:02d}', r['name'], '@' + r['u'])): tb.setItem(i, j, QTableWidgetItem(s))
            it = QTableWidgetItem(f'{int(r.get("sess") or 0)} 場'); it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter); tb.setItem(i, 4, it)
            it = QTableWidgetItem(_mp4_txt(r.get('mp4')) or '—'); it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter); tb.setItem(i, 5, it)
            cb = self._cat_combo(r['cat']); cb.currentIndexChanged.connect(lambda _i, u=r['u'], cb=cb: self._cat_assign(u, cb.currentData() or ''))
            tb.setCellWidget(i, 3, cb)
        st = C.get('status') or {}
        self.cat_status.setText('⏳ 正在搬檔案…' if st.get('running') else (f'上次整理 {self._fmt_clk(st["last"])}：搬了 {st.get("moved_last", 0)} 個檔案'
                                + (f'，{st["busy"]} 個正在被使用（看完後自動再試）' if st.get('busy') else '') + (f'，{st["conflict"]} 個目的地已有同名檔案（沒動）' if st.get('conflict') else '')) if st.get('last') else '還沒整理過')
        try:                                                     # V0.6.35 統計進度；還沒算完就 4 秒後只更新表格（不會蓋掉你正在改的分類）
            if C.get('stats_ready') is False:
                P = C.get('stats_prog') or {}
                self.cat_status.setText(self.cat_status.text() + '\n' + (f'⚠ 統計失敗，2 分鐘後自動再試：{P.get("err")}' if P.get('err') else
                    f'⏳ 統計資料整理中 {P.get("done", 0)}／{P.get("total", 0)} 場（第一次比較久，之後只算新的場次），數字會邊算邊出現'))
                def again():
                    self._cat_poll = False
                    try:
                        if not self.cat_tb.isVisible(): return
                        N = self._web_cats_info(); self._cat_info.update({k: N[k] for k in ('roster', 'stats_ready', 'stats_prog')}); self._cat_fill_roster()
                    except Exception: pass
                if not getattr(self, '_cat_poll', False): self._cat_poll = True; QTimer.singleShot(4000, again)
        except Exception: pass

    def _cat_assign(self, u, cid):
        res = self._web_cats_assign(json.dumps({'u': u, 'id': cid}).encode('utf-8'))
        if not res.get('ok'): QMessageBox.warning(self, '主播分類', res.get('message', '沒有成功')); return
        c = next((x for x in self._cats() if x['id'] == cid), None)
        self.statusBar().showMessage(f'✔ {self.streamer_names.get(u, u)} → {c["name"]}（檔案在背景搬到 📁 {c["folder"]}）' if c else f'✔ {self.streamer_names.get(u, u)} → 未分類', 5000)
        if hasattr(self, 'cat_tb') and self.pages.currentIndex() == 18: QTimer.singleShot(0, self._cats_page_refresh)
        if hasattr(self, 'sessions_cat_cb'): self._sessions_cat_filter_changed()
        try: self._bg_refresh('sessions')
        except Exception: pass

    def _cat_submenu(self, menu, u):
        """'🗂 分類' submenu for a streamer (stream tabs, history list)."""
        if not u: return
        cats = self._cats(); cur = self._cat_of().get(u, ''); sm = menu.addMenu('🗂 分類' + (f'：{next((c["name"] for c in cats if c["id"] == cur), "")}' if cur else ''))
        a = sm.addAction('○ 未分類'); a.setCheckable(True); a.setChecked(not cur); a.triggered.connect(lambda _c=False: self._cat_assign(u, ''))
        for c in cats:
            pm = QPixmap(12, 12); pm.fill(QColor(c['color'])); a = sm.addAction(QIcon(pm), f'{c["name"]}（📁 {c["folder"]}）'); a.setCheckable(True); a.setChecked(cur == c['id'])
            a.triggered.connect(lambda _c=False, cid=c['id']: self._cat_assign(u, cid))
        sm.addSeparator(); sm.addAction('⚙ 新增／修改分類…').triggered.connect(lambda _c=False: self._nav_select_page(18))

    def _fast_srv_start(self):
        """另一個埠（網頁的埠 +1）開一個多執行緒的小伺服器，只給圖片（唯讀）：回放截圖、檔案總管預覽大圖、縮圖、頭像.
        網址裡要有一把隨機的鑰匙（每次開程式換一把，只有登入的網頁拿得到）. 熱更新：關掉舊的、用新程式碼開在同一個埠."""
        if not bool(self.cfg('phone.enabled')): return
        import http.server, socketserver, secrets
        app_ = QApplication.instance(); fs = getattr(app_, '_tlm_fastsrv', None) or {}
        key = fs.get('key') or secrets.token_urlsafe(18); old = fs.get('srv')
        if old is not None:
            try: old.shutdown(); old.server_close()
            except Exception: pass
        win = self; sem = threading.BoundedSemaphore(12)
        class H(http.server.BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'
            def log_message(self, *a): pass
            def _send(self, code, body=b'', ctype='image/jpeg', et='', cache=0):
                self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body)))
                self.send_header('Access-Control-Allow-Origin', '*')
                if et: self.send_header('ETag', et)
                self.send_header('Cache-Control', f'private, max-age={int(cache)}' if cache else 'no-store'); self.end_headers()
                if body: self.wfile.write(body)
            def _media(self, sid, i):
                try: _, files, _ = win._web_replay_files(sid); fi = files[i]
                except Exception: self._send(404, b'not found', 'text/plain'); return
                if fi['kind'] == 'flv': self._send(415, b'flv', 'text/plain'); return
                self._stream(Path(fi['path']))
            def _stream(self, pth):
                ext = pth.suffix.lower()
                ctype = {'.mp4': 'video/mp4', '.m4v': 'video/mp4', '.mov': 'video/quicktime', '.m4a': 'audio/mp4', '.mp3': 'audio/mpeg'}.get(ext, 'application/octet-stream')
                try: size = pth.stat().st_size
                except Exception: self._send(404, b'not found', 'text/plain'); return
                def touch():
                    try: _IoGovernor.get().reading()                        # 有人在看：轉檔放慢（跟原本一樣）
                    except Exception: pass
                    win._media_t = time.time()
                touch()
                rng = str(self.headers.get('Range', '') or '').strip(); m = re.match(r'bytes=(\d*)-(\d*)$', rng); a, b = 0, size - 1; code = 200
                if m and (m.group(1) or m.group(2)):
                    if m.group(1): a = int(m.group(1)); b = int(m.group(2)) if m.group(2) else size - 1
                    else: a = max(0, size - int(m.group(2)))
                    b = min(b, size - 1)
                    if a > b:
                        self.send_response(416); self.send_header('Content-Range', f'bytes */{size}'); self.send_header('Content-Length', '0'); self.end_headers(); return
                    code = 206
                self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Accept-Ranges', 'bytes'); self.send_header('Access-Control-Allow-Origin', '*')
                self.send_header('Content-Length', str(b - a + 1)); self.send_header('Cache-Control', 'no-store')
                if code == 206: self.send_header('Content-Range', f'bytes {a}-{b}/{size}')
                self.end_headers()
                left = b - a + 1; tt = time.time()
                with open(pth, 'rb') as fh:
                    fh.seek(a)
                    while left > 0:
                        ch = fh.read(min(262144, left))
                        if not ch: break
                        self.wfile.write(ch); left -= len(ch)
                        if time.time() - tt > 2: touch(); tt = time.time()
            def do_GET(self):
                try:
                    from urllib.parse import urlsplit, parse_qs, unquote
                    sp = urlsplit(self.path); P = [unquote(x) for x in sp.path.split('/') if x]; q = {k: v[-1] for k, v in parse_qs(sp.query).items()}
                    if (getattr(app_, '_tlm_fastsrv', None) or {}).get('srv') is not self.server:   # V1.1.60 熱更新後舊的連線：關掉，讓瀏覽器重連到新的
                        self.close_connection = True; self._send(503, b'restart', 'text/plain'); return
                    if not P or P[0] != key: self._send(404, b'not found', 'text/plain'); return
                    P = P[1:]; rest = '/'.join(P); cache = 86400; get = None
                    if rest == 'ping': self._send(200, b'ok', 'text/plain'); return
                    if len(P) == 3 and P[0] == 'media' and P[1].isdigit() and P[2].isdigit():     # V1.1.54 回放影片／錄音（可以跳到任何位置）
                        self._media(int(P[1]), int(P[2])); return
                    if rest == 'api/pc/vb/file':                                    # V1.1.54 檔案總管預覽影片
                        p_ = win._vb_path(int(q.get('sid', '0') or 0), int(q.get('k', '0') or 0))
                        if p_ is None or not Path(p_).exists(): self._send(404, b'not found', 'text/plain'); return
                        self._stream(Path(p_)); return
                    jf = None; sid_ = int(q.get('sid', q.get('id', '0')) or 0)          # V1.1.50 唯讀的資料也走這條（回放、檔案總管打開一場要的那幾個）
                    if rest == 'api/replay':
                        raw, gzb = win._replay_body(sid_); win._replay_warm_nb(sid_); acc = 'gzip' in str(self.headers.get('Accept-Encoding', ''))
                        self.send_response(200); self.send_header('Content-Type', 'application/json; charset=utf-8'); self.send_header('Access-Control-Allow-Origin', '*'); self.send_header('Cache-Control', 'no-store')
                        b_ = gzb if (acc and gzb) else raw
                        if acc and gzb: self.send_header('Content-Encoding', 'gzip')
                        self.send_header('Content-Length', str(len(b_))); self.end_headers(); self.wfile.write(b_); return
                    if rest == 'api/pc/vg/sheetinfo': jf = lambda: win._vg_sheet_info(sid_)
                    elif rest == 'api/pc/vg/info': jf = lambda: win._vg_info(sid_)
                    elif rest == 'api/pc/hist/strip': jf = lambda: {'ok': True, 'ranges': [r[:2] for r in win._hist_ranges(sid_)]}
                    elif rest == 'api/pc/edit/list': jf = lambda: {'sid': sid_, 'projects': win._edit_projects_cx(sid_)}
                    elif rest == 'api/pc/vb/note': jf = lambda: win._snote_get(sid_)
                    elif rest == 'api/pc/stt/sub': v_ = str(q.get('v', '') or ''); jf = lambda: win._stt_sub(sid_, v_)
                    elif rest == 'api/sessions':                                    # V1.1.52 歷史清單（唯讀）
                        a_ = (int(q.get('n', '60') or 60), q.get('from', ''), q.get('to', ''), q.get('u', ''), q.get('q', ''), q.get('cat', ''), q.get('us', ''))
                        jf = lambda: win._web_sessions(*a_)
                    if jf is not None:
                        with sem: r_ = jf()
                        b_ = json.dumps(_json_safe(r_), ensure_ascii=False).encode('utf-8'); acc = 'gzip' in str(self.headers.get('Accept-Encoding', ''))
                        self.send_response(200); self.send_header('Content-Type', 'application/json; charset=utf-8'); self.send_header('Access-Control-Allow-Origin', '*'); self.send_header('Cache-Control', 'no-store')
                        if acc and len(b_) > 2048:
                            import gzip as _gz; b_ = _gz.compress(b_, 5); self.send_header('Content-Encoding', 'gzip')
                        self.send_header('Content-Length', str(len(b_))); self.end_headers(); self.wfile.write(b_); return
                    if len(P) == 3 and P[0] == 'snap' and P[1].isdigit():
                        sid_, nm_ = int(P[1]), P[2]; w_ = int(q.get('w', '0') or 0); cache = 86400 * 7
                        get = (lambda: win._snap_small(sid_, nm_, w_) or win._snap_file(sid_, nm_)) if w_ else (lambda: win._snap_file(sid_, nm_))   # V1.1.51 ?w= 縮小版
                    elif len(P) == 2 and P[0] == 'avatar': u_ = P[1]; get = lambda: avatar_path(u_)
                    elif rest == 'api/pc/vg/sheet':
                        sid_ = int(q.get('sid', '0') or 0); ri_ = int(q.get('ri', '0') or 0); si_ = int(q.get('i', '0') or 0); get = lambda: win._vg_sheet(sid_, ri_, si_)
                    elif rest == 'api/pc/vg/cover': sid_ = int(q.get('sid', '0') or 0); get = lambda: win._vg_cover_fast(sid_)
                    elif rest == 'api/pc/hist/thumb': t_ = float(q.get('t', '0') or 0); get = lambda: win._hist_thumb(sid_, t_)
                    elif rest == 'api/pc/vg/thumb':
                        sid_ = int(q.get('sid', '0') or 0); t_ = float(q.get('t', '0') or 0); h_ = int(q.get('h', '360') or 360); p_ = int(q.get('p', '0') or 0); s_ = int(q.get('s', '0') or 0)
                        nr_ = max(0, min(60, int(q.get('near', '0') or 0))); hh = 720 if h_ >= 720 else 360 if h_ >= 360 else 240
                        get = lambda: win._vg_thumb(sid_, t_, hh, p_, s_, nr_); cache = 60 * 86400
                    if get is None: self._send(404, b'not found', 'text/plain'); return
                    with sem: p = get()
                    if p is None or not Path(p).exists(): self._send(404, b'not found', 'text/plain'); return
                    st = Path(p).stat(); et = f'"{int(st.st_mtime)}-{st.st_size}"'
                    if rest == 'api/pc/vg/sheet':
                        m_ = re.search(r'_(\d+)of(\d+)_', Path(p).name); cache = 30 * 86400 if m_ and m_.group(1) == m_.group(2) else 120
                    if self.headers.get('If-None-Match') == et: self._send(304, b'', 'image/jpeg', et, cache); return
                    self._send(200, Path(p).read_bytes(), 'image/jpeg', et, cache)
                except (BrokenPipeError, ConnectionResetError): pass
                except Exception:
                    try: self._send(500, b'err', 'text/plain')
                    except Exception: pass
        class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
            daemon_threads = True; allow_reuse_address = True; request_queue_size = 64
        base = int(self.cfg('phone.port')) + 1; srv = None; port = 0
        for k in range(6):
            try: srv = S(('0.0.0.0', base + k), H); port = base + k; break
            except Exception: srv = None
        if srv is None:
            setattr(app_, '_tlm_fastsrv', {'key': key, 'srv': None, 'port': 0}); return
        threading.Thread(target=srv.serve_forever, kwargs={'poll_interval': 0.5}, name='TikLiveFastImg', daemon=True).start()
        setattr(app_, '_tlm_fastsrv', {'key': key, 'srv': srv, 'port': port})
        try: self._wd_log(f'🚀 圖片快速通道：埠 {port}')
        except Exception: pass

    def open_deep_test(self):
        dlg=getattr(self,'_deep_dlg',None)
        if dlg is not None:
            try: dlg.show(); dlg.raise_(); dlg.activateWindow(); return
            except RuntimeError: pass
        dlg=QDialog(self); dlg.setWindowTitle('深度連線測試（久未開播／0 場主播）'); dlg.resize(1080,680); self._deep_dlg=dlg
        lay=QVBoxLayout(dlg)
        info=QLabel('對每位主播依序試 15 種方式（API 電腦／手機／台灣參數、oEmbed、個人頁、直播頁電腦／手機、瀏覽器暖身、secUid、TikTokLive 三種、check_alive、room/info、和監控相同的完整連線）。'
                    '一次只測一位、每種方式間隔 2.5 秒，不會影響正在進行的監控。'); info.setWordWrap(True); info.setObjectName('sub'); lay.addWidget(info)
        bar=QHBoxLayout()
        b_all=QPushButton('▶ 測試全部久未開播＋0 場'); b_all.setObjectName('start'); bar.addWidget(b_all)
        b_sel=QPushButton('▶ 測試選取的'); bar.addWidget(b_sel)
        b_stop=QPushButton('■ 停止'); bar.addWidget(b_stop)
        stat=QLabel(''); stat.setObjectName('sub'); bar.addWidget(stat,1); lay.addLayout(bar)
        sp=QSplitter(Qt.Vertical)
        tb=QTableWidget(0,7); tb.setHorizontalHeaderLabels(['主播','@帳號','分層','上次直播','結論','有回應的方式','測試時間'])
        tb.setSelectionBehavior(QAbstractItemView.SelectRows); tb.setEditTriggers(QAbstractItemView.NoEditTriggers); tb.verticalHeader().setVisible(False)
        tb.horizontalHeader().setStretchLastSection(True); tb.setSortingEnabled(False)
        for i,wd in enumerate((150,150,110,170,190,110)): tb.setColumnWidth(i,wd)
        det=QTableWidget(0,4); det.setHorizontalHeaderLabels(['#','方式','結果','細節']); det.verticalHeader().setVisible(False)
        det.setEditTriggers(QAbstractItemView.NoEditTriggers); det.horizontalHeader().setStretchLastSection(True)
        for i,wd in enumerate((36,300,110)): det.setColumnWidth(i,wd)
        why=QLabel(''); why.setWordWrap(True); why.setObjectName('sub')
        dw=QWidget(); dl=QVBoxLayout(dw); dl.setContentsMargins(0,0,0,0); dl.addWidget(why); dl.addWidget(det,1)
        sp.addWidget(tb); sp.addWidget(dw); sp.setSizes([380,300]); lay.addWidget(sp,1)
        TIER={'d3':'超過 {a} 天','d7':'超過 {b} 天','never':'0 場','normal':'近期有開','live':'直播中'}
        CODE={'LIVE':'🟢 直播中','ROOM':'✔ 有直播間','OFFLINE':'✔ 沒開播','EXISTS':'✔ 帳號存在','NO_ROOM':'○ 沒直播間','NOT_FOUND':'✖ 找不到',
              'LOGIN':'🔒 需登入','BLOCKED':'⛔ 被擋','WAF':'⛔ 防火牆','REGION':'🌐 地區','NET':'⚠ 網路','SIGN':'⚠ 簽章','ERR':'⚠ 錯誤','SKIP':'— 略過'}
        state={'rows':[],'sel':None}
        def fill_det(u):
            P=state.get('P') or {}
            r=(P.get('results') or {}).get(u); steps=P.get('steps') if P.get('cur')==u else None
            ms=(steps if steps is not None else (r or {}).get('methods')) or []
            why.setText((f'<b>@{u}</b>　{r["icon"]} <b>{r["label"]}</b>：{r["why"]}' if r and steps is None else f'<b>@{u}</b>　'+('測試中…' if steps is not None else '還沒測試')))
            det.setRowCount(len(ms))
            for i,m in enumerate(ms):
                for j,v in enumerate((str(i+1),m['name'],CODE.get(m['code'],m['code']),m['detail'])): det.setItem(i,j,QTableWidgetItem(v))
        def refresh():
            if not dlg.isVisible(): return
            P=self._deep_payload(); state['P']=P; a,b=P['tier_days']
            if P['running']:
                stat.setText(f'測試中：@{P["cur"] or "…"}（第 {len(P["steps"])}/15 種）· 已完成 {P["done"]}/{P["total"]} 位 · 排隊 {len(P["queue"])} 位')
            else:
                stat.setText(f'待測對象 {len(P["targets"])} 位 · 已有結果 {len(P["results"])} 位')
            b_stop.setEnabled(P['running'])
            order={'never':0,'d7':1,'d3':2}
            rows=sorted(P['rows'],key=lambda x:(order.get(x['tier'],9),x['u'].casefold()))
            keep=state['sel']; state['rows']=rows; tb.setRowCount(len(rows))
            for i,x in enumerate(rows):
                r=x['r']; cur=x['u']==P['cur']; q=x['u'] in P['queue']
                verdict=('⏳ 測試中…' if cur else ('… 排隊中' if q else (f'{r["icon"]} {r["label"]}' if r else '— 未測試')))
                vals=(x['name'],'@'+x['u'],TIER.get(x['tier'],'').format(a=a,b=b),x['text'].split(' · 測：')[0],verdict,
                      (f'{r["useful"]}/{r["n"]}' if r else ''),(datetime.fromtimestamp(r['t']).strftime('%m-%d %H:%M') if r else ''))
                for j,v in enumerate(vals):
                    it=tb.item(i,j)
                    if it is None: it=QTableWidgetItem(); tb.setItem(i,j,it)
                    if it.text()!=v: it.setText(v)
                    if j==4 and r and not cur:
                        it.setToolTip(r['why']); it.setForeground(QColor({'LIVE':'#45d483','READY':'#45d483','GONE':'#ff4d6d','BLOCKED':'#f0ad4e','LOGIN':'#f0ad4e'}.get(r['verdict'],THEME['text'])))
            if keep: fill_det(keep)
        def on_sel():
            r=tb.currentRow()
            if 0<=r<len(state['rows']): state['sel']=state['rows'][r]['u']; fill_det(state['sel'])
        tb.itemSelectionChanged.connect(on_sel)
        b_all.clicked.connect(lambda: (self._deep_start(self._deep_targets()), refresh()))
        b_sel.clicked.connect(lambda: (self._deep_start([state['rows'][i.row()]['u'] for i in tb.selectionModel().selectedRows() if i.row()<len(state['rows'])]), refresh()))
        b_stop.clicked.connect(lambda: (_deep_state().__setitem__('stop',True), refresh()))
        t=QTimer(dlg); t.timeout.connect(refresh); t.start(1500)
        dlg.finished.connect(lambda *_: setattr(self,'_deep_dlg',None))
        refresh(); dlg.show()

    def open_live_beta(self, username):
        u=str(username or '').lstrip('@')
        name=self.streamer_names.get(u,u)
        if self.engine_status.get(u)!='LIVE':
            QMessageBox.information(self,'LIVE 時移（BETA）',f'「{name}」目前沒有在直播，無法開啟時移觀看。'); return
        rec=self.video_recorders.get(u)
        if not rec or not Path(rec.get('flv','')).exists():
            QMessageBox.information(self,'LIVE 時移（BETA）',f'「{name}」目前沒有在錄影，時移觀看需要錄影檔。\n\n請確認 設定 → 錄音 →「開播自動錄影」已開啟；開啟後會立即開始錄影，稍等幾秒再試一次。'); return
        if self.beta and self.beta['user']!=u:
            old=self.streamer_names.get(self.beta['user'],self.beta['user'])
            if QMessageBox.question(self,'切換 LIVE 時移（BETA）',
                    f'目前正在 BETA 時移版面觀看「{old}」的直播。\n\n要關閉「{old}」的時移畫面，改為觀看「{name}」嗎？\n\n'
                    '只會關閉 BETA 時移畫面；兩位主播的監控、錄音與錄影都會照常繼續，不受影響。')!=QMessageBox.Yes: return
            self.close_live_beta()
        if not self.beta:
            e=self.engines.get(u)
            seg=self._fast_root()/'_beta_dvr'/u
            shutil.rmtree(seg,ignore_errors=True); seg.mkdir(parents=True,exist_ok=True)
            self.beta={'user':u,'sid':int(rec.get('session_id') or 0),'live_start':float(rec.get('live_start') or getattr(e,'live_start',0) or time.time()),
                       'segdir':seg,'procs':[],'parts':[],'flvs':set(),'mode':None,'src':None,'anchor':0.0,'vod':None,'vodk':0,'pending':None,
                       'ev':{k:[] for k in ('chat','gift','join','like','share','follow','vs','song')},'last_id':{},'join_n':{},'db_t':0.0,'shown_n':{},'card_t':-1}
            self._beta_follow(rec)
            self.beta_title.setText(f'LIVE 時移（BETA）· {name}')
            self.beta_hero.setText(f'{name}　@{u}'); self.beta_room.setText(f'Room ID：{getattr(e,"room_id","") or "-"}　·　Session {self.beta["sid"]:05d}')
            self.beta_mute.setChecked(True); self.beta_audio.setMuted(True)          # muted until the picture really plays
            self.beta['fade_wait']=True
            self.beta_video.set_available(True,''); self._beta_pull_db(); self._beta_timer.start(250)
            QTimer.singleShot(0,self._beta_apply_hist_layout); QTimer.singleShot(400,self._beta_apply_hist_layout)
        self._nav_select_page(15)
        self.statusBar().showMessage(f'LIVE 時移（BETA）：{name} · 約 6 秒後開始播放')

    def open_gifter_detail_from_index(self, index):
        try:
            src=self.gifter_table.proxy.mapToSource(index)
            if not src.isValid(): return
            row=self.gifter_model.rows[src.row()]
            if len(row)<2 or not str(row[1]).strip(): return
            self.open_gifter_detail(str(row[1]).lstrip('@'),str(row[2] if len(row)>2 else ''))
        except Exception as e: self.statusBar().showMessage('開啟送禮者詳細資料失敗：'+str(e))

    def open_gifter_detail(self, username, nickname):
        u=str(username or '').lstrip('@').strip()
        if not u: return
        self._gfd_user=u
        con=None
        try:
            con=sqlite3.connect(DB_PATH); con.execute('PRAGMA busy_timeout=5000')
            prof=con.execute("SELECT nickname FROM user_profiles WHERE username=?",(u,)).fetchone()
            display=str((prof[0] if prof and prof[0] else nickname) or u)
            self.gifter_detail_title.setText(f'送禮者詳細：{display}  @{u}')
            try:                                             # V0.6.16 circle picture (fetched quietly when missing)
                gp=_gav_path(u)
                if gp.exists(): self.gifter_detail_av.setPixmap(_circle_pixmap(str(gp),44))
                else: self.gifter_detail_av.clear(); _gav_want(u)
            except Exception: pass
            self._gifter_detail_u=u
            # V0.5.04 LEFT JOIN + redirects: a gift whose session was merged away points at the merged session
            rows=con.execute("SELECT g.ts,g.gift_name,g.count,g.diamonds,s.username,COALESCE(s.streamer_name,''),s.started_at,g.session_id,s.id FROM gifts g LEFT JOIN sessions s ON s.id=g.session_id WHERE g.username=? ORDER BY g.ts ASC, g.id ASC",(u,)).fetchall()
            out=[]; total_diamonds=0; total_count=0; hosts=set()
            first_ts=None; last_ts=None; HC_={}
            for ts,gift,count,diam,stream_u,stream_name,_started,gsid,found in rows:
                sid=gsid
                if found is None:
                    sid=resolve_session_id(con,gsid)
                    r2=con.execute("SELECT username,COALESCE(streamer_name,'') FROM sessions WHERE id=?",(sid,)).fetchone() if sid else None
                    if r2: stream_u,stream_name=r2
                    else: sid=None
                hk_=(stream_u,stream_name); host=HC_.get(hk_)                    # TK_V0.8.34.038 同一位主播只查一次暱稱（以前每筆禮物最多 7 次查詢）
                if host is None: host=HC_[hk_]=self._resolve_streamer_nickname(con,stream_u,stream_name)
                try: stamp=datetime.fromtimestamp(float(ts)).strftime('%Y-%m-%d %H:%M:%S')
                except Exception: stamp=str(ts or '')
                c=int(count or 0); d=int(diam or 0); total_count += c; total_diamonds += d; hosts.add(host)
                try:
                    tsv=float(ts); first_ts=tsv if first_ts is None else min(first_ts,tsv); last_ts=tsv if last_ts is None else max(last_ts,tsv)
                except Exception: pass
                out.append((stamp,f'{int(sid):05d}' if sid else '—',host,str(gift or ''),c,f'{d:,}',float(ts or 0),d))
            if out:
                def _fmt(tsv):
                    try: return datetime.fromtimestamp(tsv).strftime('%Y-%m-%d %H:%M:%S')
                    except Exception: return '--'
                txt=f'共 {len(out):,} 筆送禮事件｜{total_count:,} 件禮物｜{total_diamonds:,} Diamonds｜涉及 {len(hosts):,} 位主播｜首次 { _fmt(first_ts) }｜最後 { _fmt(last_ts) }'
                try: nh=self._gifter_names_html(self._gifter_names(u))           # V0.6.16 暱稱變更紀錄
                except Exception: nh=''
                self.gifter_detail_summary.setTextFormat(Qt.RichText); self.gifter_detail_summary.setText(txt+(('<br>'+nh) if nh else ''))
            else:
                self.gifter_detail_summary.setText('目前沒有找到這位送禮者的歷史送禮明細。')
            self._gfd_rows=out; self._gfd_off=set(); self._gfd_render(); self.gifter_stack.setCurrentIndex(1)
        except Exception as e: QMessageBox.warning(self,'送禮者詳細資料',str(e))
        finally:
            if con is not None:
                try: con.close()
                except Exception: pass

    def open_history_tab(self, sid):
        try:                                     # V0.5.04 merged-away session -> open the session it was merged into
            con=sqlite3.connect(DB_PATH,timeout=0.5); con.execute('PRAGMA busy_timeout=400')   # TK_V0.8.34.036 畫面執行緒：最多等 0.4 秒（以前 3 秒）
            try:
                if con.execute('SELECT 1 FROM sessions WHERE id=?',(int(sid),)).fetchone() is None:
                    new=resolve_session_id(con,int(sid))
                    if new and new!=int(sid):
                        self.statusBar().showMessage(f'場次 {int(sid):05d} 已合併到 {int(new):05d}，開啟合併後的場次'); sid=new
            finally: con.close()
        except Exception: pass
        for i in self._history_tab_indices():
            w=self.stream_tabs.widget(i)
            try:
                if int(w.property('session_id'))==int(sid):
                    self.stream_tabs.setCurrentIndex(i)
                    if hasattr(self,'nav'): self.nav.setCurrentRow(1)
                    return
            except Exception: pass
        try:
            con=sqlite3.connect(DB_PATH); con.execute('PRAGMA busy_timeout=5000'); row=con.execute('SELECT username,started_at,ended_at,live_start_epoch,status,room_id FROM sessions WHERE id=?',(int(sid),)).fetchone(); con.close()
            if not row: return
            username,started,ended,live_start,status,room_id=row; duration=self._session_duration_text(sid,live_start,ended)
            con2=sqlite3.connect(DB_PATH); con2.execute('PRAGMA busy_timeout=3000'); name=self._resolve_streamer_nickname(con2,username,''); con2.close()
            page=self.page_history_replay(int(sid),username,name,started,ended,duration); page.setProperty('tab_kind','history'); page.setProperty('session_id',int(sid)); page.setProperty('username',username); page.setProperty('display_name',name); page.setProperty('duration',duration); page.setProperty('ended_label',ended or '')
            idx=self.stream_tabs.addTab(page,name); bar=self.stream_tabs.tabBar();
            if isinstance(bar,CompactTabBar): bar.set_history_info(idx,name,duration,ended or '')
            self.stream_tabs.setCurrentIndex(idx)
            # Load the selected session into the existing Dashboard tables immediately.
            self.load_history_session(int(sid))
            if hasattr(self,'nav'): self.nav.setCurrentRow(1)
        except Exception as e: QMessageBox.warning(self,'開啟歷史失敗',str(e))

    def open_user_activity(self, u):
        """V0.6.52 Desktop: one user's every event by kind (newest first) + 匯出給 AI 分析 (text file)."""
        u=str(u or '').lstrip('@').strip()
        if not u: return
        dlg=QDialog(self); dlg.setAttribute(Qt.WA_DeleteOnClose); dlg.setWindowTitle(f'使用者全部活動 · @{u}'); dlg.resize(980,720); lay=QVBoxLayout(dlg)
        head=QLabel('讀取中…'); head.setWordWrap(True); head.setObjectName('hero'); lay.addWidget(head)
        tabs=QTabWidget(); lay.addWidget(tabs,1); tables={}
        for k,(lab,_q) in self.UA_KINDS.items():
            t=QTableWidget(0,4); t.setHorizontalHeaderLabels(['日期時間','直播間','場次','內容']); t.verticalHeader().setVisible(False); t.setEditTriggers(QAbstractItemView.NoEditTriggers)
            t.horizontalHeader().setSectionResizeMode(3,QHeaderView.Stretch); t.setColumnWidth(0,150); t.setColumnWidth(1,170); t.setColumnWidth(2,70); tabs.addTab(t,lab); tables[k]=t
        br=QHBoxLayout(); note=QLabel('每類最多先顯示最新 2,000 筆；匯出的文字檔包含全部。'); note.setObjectName('sub'); br.addWidget(note); br.addStretch()
        ex=QPushButton('📥 匯出給 AI 分析（文字檔）'); br.addWidget(ex); lay.addLayout(br)
        def fill(k,rows):
            t=tables.get(k)
            if t is None: return
            try:
                t.setRowCount(len(rows))
                for i,(ts,sid,host,txt,ls,su) in enumerate(rows):
                    for j,v in enumerate((datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S') if ts else '',host,f'#{int(sid or 0):05d}',txt)): t.setItem(i,j,QTableWidgetItem(str(v)))
            except RuntimeError: pass                      # dialog closed meanwhile
        def head_set(S):
            try:
                c=S['counts']; head.setText(f"<b>{S.get('nick') or u}</b>　@{u}<br>"+'　'.join(f"{self.UA_KINDS[k][0]} {c.get(k,0):,}" for k in self.UA_KINDS)+f"　·　出現在 {S.get('sessions',0)} 場直播"
                                            +('<br>常去：'+'、'.join(f"{h['name']}（{h['n']:,}）" for h in S['hosts'][:6]) if S.get('hosts') else ''))
                for i,k in enumerate(self.UA_KINDS): tabs.setTabText(i,f"{self.UA_KINDS[k][0]} {c.get(k,0):,}")
            except RuntimeError: pass
        def work():
            try:
                S=self._user_activity_sum(u); self._ui_call.emit(lambda S=S: head_set(S))
                for k in self.UA_KINDS:
                    rows=self._user_activity(u,k,0,2000)['rows']; self._ui_call.emit(lambda k=k,r=rows: fill(k,r))
            except Exception as e: self._ui_call.emit(lambda m=str(e): head.setText('讀取失敗：'+m))
        threading.Thread(target=work,name='TikLiveUserActivity',daemon=True).start()
        def export():
            fn,_=QFileDialog.getSaveFileName(dlg,'匯出給 AI 分析',str(Path.home()/'Desktop'/f'TikLive_使用者_{u}.txt'),'文字檔 (*.txt)')
            if not fn: return
            def w2():
                try:
                    txt,_S=self._user_export_text(u); Path(fn).write_text(txt,encoding='utf-8-sig')
                    self._ui_call.emit(lambda: QMessageBox.information(self,'匯出完成',f'已存成：\n{fn}\n\n可以直接把這個檔案丟給 AI（ChatGPT、Claude…），請它分析這位觀眾的個性、興趣、說話習慣。'))
                except Exception as e: self._ui_call.emit(lambda m=str(e): QMessageBox.warning(self,'匯出失敗',m))
            threading.Thread(target=w2,daemon=True).start()
        ex.clicked.connect(export); dlg.show()

    def _hot_reload(self, announce):  # noqa: C901
        """Load the new app.py as a fresh module and hand everything live to a new window."""
        import importlib.util
        try: self._save_all_layout_state()
        except Exception: pass
        state=self.export_live_state()
        pkg=getattr(self,'_upd_pkg',None) or {}
        if announce:
            _disable_window_animation(self)
            _reload_countdown(self, int(self.cfg('ui.reload_countdown')), test_fast=bool(os.environ.get('TLM_SETTINGS_INI')))
            state['overlay_done']=True
        if announce: state['just_updated']={'from':APP_VERSION,'to':pkg.get('version','?'),'items':list(pkg.get('notes') or []),'core_changed':bool(pkg.get('core_changed')),'via_web':bool(getattr(self,'_upd_via_web',False))}
        try:                                                                    # TK_V1.0.19 記熱更新次數（同一個程式開著；記憶體會跟著疊）
            _qa=QApplication.instance(); _qa._tlm_hot_n=int(getattr(_qa,'_tlm_hot_n',0) or 0)+1
            if not getattr(_qa,'_tlm_hot_t0',0): _qa._tlm_hot_t0=time.time()
        except Exception: pass
        try:
            name=f'tlm_app_hot_{int(time.time()*1000)}'
            spec=importlib.util.spec_from_file_location(name,str(self._app_code_dir()/'app.py'))
            mod=importlib.util.module_from_spec(spec); sys.modules[name]=mod; spec.loader.exec_module(mod)
            try:                                                                # TK_V0.8.34.029 更早的熱更新版本從模組表拿掉（留現在這版和新版），舊程式碼不會一直佔記憶體
                for k_ in [k_ for k_ in list(sys.modules) if k_.startswith('tlm_app_hot_') and k_ not in (name, __name__)]: sys.modules.pop(k_, None)
            except Exception: pass
            new_win=mod.MainWindow(adopt=state)
        except Exception as e:
            err=traceback.format_exc()
            try: (LOG_DIR/'update_log.txt').open('a',encoding='utf-8').write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] HOT RELOAD FAILED\n{err}\n')
            except Exception: pass
            # put the known-good code back; offer the safe restart path instead
            b=getattr(self,'_upd_backup',None)
            try:
                if b and Path(b).exists():
                    for f in Path(b).iterdir():
                        if f.is_file(): shutil.copy2(f,self._app_code_dir()/f.name)
                pkg=getattr(self,'_upd_pkg',None)
                if pkg: (PACKAGE_ROOT/'UPDATE').mkdir(exist_ok=True); shutil.copy2(pkg['path'],PACKAGE_ROOT/'UPDATE'/Path(pkg['path']).name)
            except Exception: pass
            self._upd_err=f'新版介面無法在執行中載入，已還原目前版本，監控沒有受到影響。更新包已放進 UPDATE 資料夾，下次重開程式時會自動套用。（{e}）'
            try:
                for ch in self.findChildren(QFrame,'reload_overlay'): ch.deleteLater()
            except Exception: pass
            if not getattr(self,'_upd_via_web',False):
                QMessageBox.warning(self,'無法熱更新',f'新版介面無法在執行中載入，已還原目前版本，監控沒有受到影響。\n\n更新包已放進 UPDATE 資料夾，下次重開程式時會自動套用（失敗會自動退回）。\n\n{e}')
            self.upd_reload.setEnabled(False)
            return None
        # hand-off: stop everything UI-side in this window, never the engines/recorders
        self._handoff=True
        for t in self.findChildren(QTimer):
            try: t.stop()
            except Exception: pass
        for pl in (getattr(self,'history_player',None),getattr(self,'experiment_replay_player',None),getattr(self,'experiment_live_audio',None),getattr(self,'vb_player',None),getattr(self,'vb_next',None)):
            try: pl and pl.stop()
            except Exception: pass
        try:
            if self._tray: self._tray.hide()
        except Exception: pass
        geo=self.saveGeometry(); was_max=self.isMaximized(); visible=self.isVisible()
        new_win.restoreGeometry(geo)
        if visible:
            (new_win.showMaximized() if was_max else new_win.show())
            new_win.raise_(); new_win.activateWindow()
        self.hide()
        app=QApplication.instance()
        if app is not None: app._tlm_window=new_win
        self.engines={}; self.experiment_recorders={}; self.video_recorders={}
        self.close(); self.deleteLater()
        return new_win

    def open_sanom_dialog(self):
        """Desktop: 歷史直播場次 → 🩺 偵測場次異常."""
        dlg = QDialog(self); dlg.setWindowTitle('偵測場次異常（時長不合理）'); dlg.resize(1100, 620); l = QVBoxLayout(dlg)
        info = QLabel(); info.setWordWrap(True); l.addWidget(info)
        tbl = QTableWidget(0, 7); tbl.setHorizontalHeaderLabels(['修正', '場次', '主播', '開播', '現在顯示', '建議時長', '原因']); tbl.verticalHeader().setVisible(False)
        tbl.setEditTriggers(QAbstractItemView.NoEditTriggers); tbl.setWordWrap(True); tbl.horizontalHeader().setSectionResizeMode(6, QHeaderView.Stretch); l.addWidget(tbl, 1)
        r = QHBoxLayout(); b_scan = QPushButton('🔍 重新偵測'); b_fix = QPushButton('✔ 修正勾選的場次'); b_fix.setObjectName('start'); b_undo = QPushButton('↺ 復原選取的這一場'); b_close = QPushButton('關閉')
        for b in (b_scan, b_fix, b_undo): r.addWidget(b)
        r.addStretch(); r.addWidget(b_close); l.addLayout(r)
        state = {'rows': [], 'running': None}
        def fill():
            I = self._sanom_info(); state['rows'] = I['rows']; busy = set(I['busy'])
            when = datetime.fromtimestamp(I['t']).strftime('%m-%d %H:%M') if I.get('t') else '還沒偵測過'
            info.setText(('⏳ ' + I['msg']) if I['running'] else f"上次偵測：{when}。{I['msg']}<br>用「最後一筆真的有資料的時間」（留言、禮物、進場、點讚、人數有變化、影片）推算正確的時長；"
                         "修正只改結束／開播時間，留言禮物等資料都不動，原本的值會備份，可以復原。直播中的場次不會修改。")
            tbl.setRowCount(len(I['rows']))
            for i, x in enumerate(I['rows']):
                ck = QTableWidgetItem(); fixable = 'end' in x['kinds'] and not x.get('fixed') and int(x['sid']) not in busy
                ck.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled if fixable else Qt.ItemIsEnabled); ck.setCheckState(Qt.Checked if fixable else Qt.Unchecked)
                if not fixable: ck.setText('✔ 已修正' if x.get('fixed') else ('直播中' if int(x['sid']) in busy else '只提示'))
                tbl.setItem(i, 0, ck)
                vals = (f"#{int(x['sid']):05d}", f"{x['name']}  @{x['u']}", datetime.fromtimestamp(x['start']).strftime('%Y-%m-%d %H:%M'), fmt_elapsed(x['dur']),
                        fmt_elapsed(x['new_dur']) if x['new_dur'] != x['dur'] else '—', '\n'.join(x['why']))
                for j, v in enumerate(vals): tbl.setItem(i, j + 1, QTableWidgetItem(v))
            tbl.resizeColumnsToContents(); tbl.horizontalHeader().setSectionResizeMode(6, QHeaderView.Stretch); tbl.resizeRowsToContents()
            b_scan.setEnabled(not I['running']); b_fix.setEnabled(not I['running'])
        tm = QTimer(dlg)
        def tick():
            I = _sanom_state()
            if I['running']: info.setText('⏳ ' + I['msg']); state['running'] = True
            elif state['running']: state['running'] = False; fill()
        tm.timeout.connect(tick); tm.start(700)
        def scan(): self._sanom_scan(); state['running'] = True; fill()
        def fix():
            sids = [state['rows'][i]['sid'] for i in range(tbl.rowCount()) if tbl.item(i, 0) and (tbl.item(i, 0).flags() & Qt.ItemIsUserCheckable) and tbl.item(i, 0).checkState() == Qt.Checked]
            if not sids: QMessageBox.information(dlg, '修正', '沒有勾選可以修正的場次'); return
            if QMessageBox.question(dlg, '修正', f'要修正 {len(sids)} 場的時間嗎？\n（只改結束／開播時間，原本的值會備份，可以復原）') != QMessageBox.Yes: return
            b_fix.setEnabled(False)
            def wk():
                res = self._sanom_fix(sids)
                self._ui_call.emit(lambda r=res: (QMessageBox.information(dlg, '修正', r['message']), fill()))
            threading.Thread(target=wk, daemon=True).start()
        def undo():
            i = tbl.currentRow()
            if not (0 <= i < len(state['rows'])): QMessageBox.information(dlg, '復原', '先點選要復原的那一場'); return
            sid = state['rows'][i]['sid']
            def wk():
                res = self._sanom_undo(sid)
                self._ui_call.emit(lambda r=res: (QMessageBox.information(dlg, '復原', r['message']), fill()))
            threading.Thread(target=wk, daemon=True).start()
        tbl.cellDoubleClicked.connect(lambda i, c: self.open_history_tab(int(state['rows'][i]['sid'])) if c > 0 and 0 <= i < len(state['rows']) else None)
        b_scan.clicked.connect(scan); b_fix.clicked.connect(fix); b_undo.clicked.connect(undo); b_close.clicked.connect(dlg.accept)
        if not _sanom_state().get('t') and not _sanom_state()['running']: self._sanom_scan(); state['running'] = True
        fill(); dlg.exec(); tm.stop()

    def _vb_index(self, fresh):
        """{sid: [mp4 Path, ...]} — the video folders are listed once (cached 60 s); only files that really exist."""
        c = self.__dict__.setdefault('_vb_idx', {'t': 0, 'm': {}})
        if c['t'] == 0 and not c.get('loaded'):                                  # TK_V0.9.07 上次存在 SSD 的索引：開程式馬上有，背景再對一次
            c['loaded'] = True
            try:
                d_ = json.loads((Path(PACKAGE_ROOT) / '_DB_SSD' / 'vb_index.json').read_text(encoding='utf-8'))
                m_ = {}
                for dp, (mt, fl) in (d_.get('dirs') or {}).items():
                    mm = re.match(r'session_(\d+)_', Path(dp).name)
                    if mm:
                        for nm, _z in fl: m_.setdefault(int(mm.group(1)), []).append(Path(dp) / nm)
                for k, L in (d_.get('lib') or {}).items(): m_.setdefault(int(k), []).extend(Path(x) for x in L)
                c.update(m={k: sorted(set(v), key=lambda p: [int(t_) if t_.isdigit() else t_ for t_ in re.split(r'(\d+)', p.name)]) for k, v in m_.items()}, dirs=d_.get('dirs') or {}, sz=d_.get('sz') or {}, t=time.time() - 59, saved=True)
                return c['m']
            except Exception: pass
        if not fresh and time.time() - c['t'] < 60: return c['m']
        if threading.current_thread() is threading.main_thread():               # TK_V0.9.06 畫面執行緒絕對不等硬碟：先給現有的（可能是空的），背景去列
            if not c.get('busy'):
                c['busy'] = True
                def _bgm(c=c):
                    try: self._vb_index_build(c, True)
                    except Exception: pass
                    finally: c['busy'] = False
                threading.Thread(target=_bgm, name='TikLiveVbIdx', daemon=True).start()
            return c['m']
        web_ = not fresh and c['t'] <= 0 and bool(c.get('m')) and threading.current_thread().name.startswith('TikLiveWebPc')   # 剛刪過、搬過檔（t＝0）：網頁最多等 1.5 秒，之後先給現有的，不要整個卡在那裡等硬碟列完
        if web_ or not fresh and c['t'] > 0 and c.get('m') is not None:         # V0.8.18 舊的先給（不讓精選、審核等 E 槽列資料夾），背景更新
            if not c.get('busy'):
                c['busy'] = True
                def _bgb(c=c):
                    try: self._vb_index_build(c)
                    except Exception: pass
                    finally: c['busy'] = False
                threading.Thread(target=_bgb, name='TikLiveVbIdx', daemon=True).start()
            if web_:
                te_ = time.time() + 1.5
                while c.get('busy') and time.time() < te_: time.sleep(0.03)
            return c['m']
        return self._vb_index_build(c, fresh)

    def _vb_look(self, sid):
        """看影片、剪輯用：這一場的 MP4. 清單裡沒有（多半是傳完 YouTube 刪掉了）→ 以前每點一場就整個硬碟重列一次、大家排隊等；
        現在清單是 60 秒內的就照它說的，太舊才請背景更新，最多等 1.5 秒."""
        sid = int(sid); r = self._vb_index().get(sid)
        if r: return r
        c = self.__dict__.get('_vb_idx') or {}; te_ = time.time() + 1.5
        if not c.get('m'): return self._vb_index(fresh=True).get(sid) or []
        while c.get('busy') and time.time() < te_ and threading.current_thread() is not threading.main_thread(): time.sleep(0.03)
        return (c.get('m') or {}).get(sid) or []

    def _lib_dir_z(self, d, memo):
        """影片庫一個資料夾裡的檔 {小寫檔名: 大小}. 資料夾沒變就用上次的；最近 10 分鐘有動過的每次重列. memo＝這一輪看過的不再看.
        以前是每一支影片各問一次硬碟（幾千次，R 槽在忙就要等很久）."""
        k = os.path.normcase(str(d)); memo = {} if memo is None else memo
        if k in memo: return memo[k]
        C = self.__dict__.setdefault('_lib_dz', {}); o = {}
        try:
            mt = os.stat(d).st_mtime; h = C.get(k)
            if h and h[0] == mt and time.time() - mt > 600: o = h[1]
            else:
                with os.scandir(d) as it:
                    for e in it:
                        try:
                            if e.is_file(): o[e.name.lower()] = e.stat().st_size
                        except OSError: pass
                C[k] = (mt, o)
        except OSError: C.pop(k, None)
        memo[k] = o; return o

    def _vb_index_build(self, c, fresh):
        lk = self.__dict__.setdefault('_vb_idx_lk', threading.Lock()); t0_ = time.time()
        while not lk.acquire(timeout=1):                                         # TK_V0.9.05 等別人列完（看得到在等）
            self._vbl_stage(f'等另一個工作列完影片資料夾（{int(time.time() - t0_)} 秒）')
        try:
            if not fresh and time.time() - c['t'] < 2: return c['m']             # 別人剛做好
            if float(c.get('tb') or 0) >= t0_ and c['t'] > 0: return c['m']       # 等的時候別人從頭列過一次（在我問之後才開始）：直接用，不要每個人再列一次
            return self._vb_index_build2(c)
        finally: lk.release()

    def _vb_index_build2(self, c):
        """TK_V0.9.07 照 VideoSift 的做法：索引存在 SSD（重開、熱更新後馬上有），之後只重看「有變動的資料夾」
        （資料夾的修改時間變了才列裡面的檔，沒變就沿用上次的檔名和大小），不再每次每個檔去問硬碟；只看本機硬碟."""
        n0 = int(c.get('reset_n') or 0); t_before = float(c.get('t') or 0)     # TK_V0.8.18.005 掃描中途有人清掉（刪檔／搬檔後）：結果照存但不算新的
        tb_ = time.time(); m = {}; rx = re.compile(r'session_(\d+)_'); VX = ('.mp4', '.m4v', '.mov')
        D0 = c.get('dirs') or {}; D1 = {}; SZ = {}; nre = 0; nd = 0
        def listdir(d, mt):
            nonlocal nre
            old = D0.get(str(d))
            if old and old[0] == mt: return old[1]
            nre += 1; out = []
            try:
                with os.scandir(d) as it:
                    for e in it:
                        if e.name.lower().endswith(VX) and not e.name.endswith('.part.mp4'):
                            try:
                                if e.is_file():
                                    z = e.stat().st_size
                                    if z > 0: out.append((e.name, z))
                            except Exception: pass
            except Exception: pass
            return out
        for root in self._video_roots():
            try:
                if not self._drive_ok(root) or not root.exists(): continue
                self._vbl_stage(f'列影片資料夾：{root}')
                tops = [root]
                with os.scandir(root) as it:
                    for e in it:
                        if e.is_dir() and not e.name.startswith('session_'): tops.append(Path(e.path))
                for top in tops:
                    self._vbl_stage(f'列影片資料夾：{top}（已找到 {len(m)} 場，重看 {nre} 個資料夾）')
                    try:
                        with os.scandir(top) as it:
                            for e in it:
                                mm = rx.match(e.name)
                                if not mm: continue
                                try:
                                    if not e.is_dir(): continue
                                    mt = e.stat().st_mtime
                                except Exception: continue
                                nd += 1; fl = listdir(e.path, mt); D1[e.path] = [mt, fl]
                                for nm, z in fl:
                                    pp = Path(e.path) / nm; m.setdefault(int(mm.group(1)), set()).add(pp); SZ[str(pp)] = z
                    except Exception: pass
            except Exception: pass
        try:
            self._vbl_stage('讀影片庫索引'); lroot = self._lib_root()
            if lroot is not None and self._drive_ok(lroot):
                MM = {}                                                         # 影片庫：整個資料夾列一次（不再每個檔各問一次）；分資料夾放的也一樣
                for sid, kinds in (self._lib_index() or {}).items():
                    for _jf, pl in kinds.get('video', []) or []:
                        for x in _plist((pl or {}).get('parts')) + [{'file': (pl or {}).get('merged_file')}]:
                            f_ = str(x.get('file') or '')
                            if not f_: continue
                            if not f_.lower().endswith(VX): continue
                            pp = Path(lroot) / f_; z = self._lib_dir_z(pp.parent, MM).get(pp.name.lower())
                            if z:
                                m.setdefault(int(sid), set()).add(pp); SZ[str(pp)] = z
        except Exception: pass
        m = {k: sorted(v, key=lambda p: [int(t_) if t_.isdigit() else t_ for t_ in re.split(r'(\d+)', p.name)]) for k, v in m.items()}
        reset = t_before > 0 and float(c.get('t') or 0) == 0
        c.update(t=0 if reset else time.time(), m=m, dirs=D1, sz=SZ, tb=tb_)
        try: self._vbl_stage(f'影片資料夾列好了：{len(m)} 場（{nd} 個資料夾，重看 {nre} 個）')
        except Exception: pass
        if nre or not c.get('saved'):                                           # 有變才存（下次開程式馬上有）
            try:
                pth = Path(PACKAGE_ROOT) / '_DB_SSD' / 'vb_index.json'; tmp = pth.with_suffix('.tmp')
                IN_ = {str(Path(d) / n) for d, (_mt, fl) in D1.items() for n, _z in fl}
                LIB_ = {str(k): [str(x) for x in v if str(x) not in IN_] for k, v in m.items()}
                tmp.write_text(json.dumps({'v': 1, 't': time.time(), 'dirs': D1, 'lib': {k: v for k, v in LIB_.items() if v}, 'sz': SZ}, ensure_ascii=False), encoding='utf-8')
                os.replace(tmp, pth); c['saved'] = True
            except Exception: pass
        return m

    def _vb_stats(self, ids):
        """V0.6.66 worker thread: history-style numbers for the rows on screen (≤ 80 sessions per call, one short read)."""
        ids = [int(x) for x in ids if str(x).strip().lstrip('-').isdigit()][:80]
        if not ids: return {'items': {}}
        ph = ','.join('?' * len(ids))
        rows = self._web_db(f"""SELECT s.id,s.username,s.started_at,s.ended_at,s.live_start_epoch,COALESCE(s.peak_viewers,0),
                                COALESCE((SELECT SUM(g.diamonds) FROM gifts g WHERE g.session_id=s.id),0),COALESCE((SELECT COUNT(*) FROM comments c WHERE c.session_id=s.id),0)
                                FROM sessions s WHERE s.id IN ({ph})""", tuple(ids))
        out = {}
        for sid, u, st, en, lse, peak, dia, com in rows:
            try: start = float(lse) if lse else datetime.fromisoformat(str(st)).timestamp()
            except Exception: start = None
            try: end = datetime.fromisoformat(str(en)).timestamp() if en else None
            except Exception: end = None
            try: m0 = datetime.fromisoformat(str(st)).timestamp() if st else None
            except Exception: m0 = None
            e1 = end or time.time()
            pct = round(max(0.0, min(100.0, (e1 - max(m0, start)) / (e1 - start) * 100))) if (start and m0 and e1 > start) else None
            out[int(sid)] = {'dia': int(dia or 0), 'com': int(com or 0), 'peak': int(peak or 0), 'pct': pct, 'avatar': avatar_path(str(u)).exists()}
        notes = self._snote_all()
        for sid in out:
            x = notes.get(str(sid)) or {}; out[sid]['note'] = str(x.get('text') or '')[:80]; out[sid]['lv'] = x.get('lv')
        return {'items': out}

    def _vb_gifts(self, sid):
        """V0.6.66 worker thread: the gifts of one session + where each one is in the browser's MP4 files
        (k = file index as in _vb_index, pos = seconds into that file). approx = no timing JSON: counted from the live start."""
        sid = int(sid); norm = lambda p: os.path.normcase(os.path.abspath(str(p)))
        rawf = [str(p) for p in (self._vb_index().get(sid) or [])]; files = [norm(p) for p in rawf]
        try: parts = self.video_parts_for(sid)
        except Exception: parts = []
        segs = [(files.index(norm(p['path'])), float(p['start_epoch']), float(p.get('end_epoch') or 0), float(p.get('offset') or 0)) for p in parts if norm(p['path']) in files]
        segs.sort(key=lambda x: x[1])
        r = self._web_db('SELECT live_start_epoch,started_at FROM sessions WHERE id=?', (sid,))
        live = 0.0
        if r:
            try: live = float(r[0][0]) if r[0][0] else datetime.fromisoformat(str(r[0][1])).timestamp()
            except Exception: live = 0.0
        nick = 'COALESCE(NULLIF(nickname,""),username)'
        rows = self._web_db(f'SELECT ts,{nick},gift_name,COALESCE(count,1),COALESCE(diamonds,0) FROM gifts WHERE session_id=? ORDER BY ts LIMIT 30000', (sid,))
        out = []; approx = not segs and bool(files)
        for ts, nk, g, c, d in rows:
            try: t = float(ts)
            except Exception: continue
            k = pos = None
            for kk, se, ee, off in segs:
                if se <= t + 1 and (not ee or t <= ee + 5): k, pos = kk, round(off + max(0.0, t - se), 1)
            if approx and live: k, pos = 0, round(max(0.0, t - live), 1)
            out.append([round(t - live, 1) if live else 0, str(nk or ''), str(g or ''), int(c or 1), int(d or 0), k, pos])
        return {'sid': sid, 'live': live, 'gifts': out, 'nf': len(files), 'approx': approx, 'files': rawf}

    def _vb_list(self, q, cat, users, order, hide_nv):
        """Worker thread. Sessions that still have MP4 (newest first), not the one being recorded."""
        self._vbl_stage('列出每顆硬碟的影片資料夾'); idx = self._vb_index(); self._vbl_stage('看哪幾場正在錄'); busy = self._busy_session_ids(); rows = []
        self._vbl_stage('讀保存等級'); 
        try: snotes = self._snote_all()
        except Exception: snotes = {}
        self._vbl_stage('讀禮物片段')
        try: clips = self._clip_sids()                                     # V0.6.69 MP4 刪了、只剩禮物片段的場次也列出來
        except Exception: clips = {}
        if not idx and not clips: return {'rows': [], 'n': 0}
        con = None
        try:
            self._vbl_stage('讀資料庫'); con = sqlite3.connect(str(DB_PATH), timeout=3); con.execute('PRAGMA busy_timeout=3000')
            S = self._sessions_filter_users(con, q, cat, users)
            ids = [s for s in set(idx) | set(clips) if s not in busy]
            res = []
            for i in range(0, len(ids), 500):
                part = ids[i:i + 500]
                res += con.execute(f'SELECT id,username,started_at,ended_at,live_start_epoch FROM sessions WHERE id IN ({",".join("?" * len(part))})', tuple(part)).fetchall()
        finally:
            if con is not None:
                try: con.close()
                except Exception: pass
        ns = set(getattr(self, 'novideo_streamers', set())); of = self._cat_of()
        self._vbl_stage(f'算每場大小（{len(res)} 場）'); nst_ = 0
        qd = str(q or '').strip().lstrip('#')
        for sid, u, st, en, lse in res:
            u = str(u or '')
            if qd.isdigit():
                if int(qd) != int(sid) and (S is None or u not in S): continue
            elif S is not None and u not in S: continue
            if hide_nv and u in ns: continue
            try: t0 = float(lse) if lse else datetime.fromisoformat(str(st)).timestamp()
            except Exception: t0 = 0
            try: t1 = datetime.fromisoformat(str(en)).timestamp() if en else t0
            except Exception: t1 = t0
            SZI_ = (self.__dict__.get('_vb_idx') or {}).get('sz') or {}
            fs = idx.get(int(sid)) or []; b = sum(int(SZI_.get(str(f_)) or 0) for f_ in fs)   # TK_V0.9.07 大小直接用索引記的（列資料夾時就拿到了）；TK_V0.9.06 拿掉 0.8.100 的影片索引快取（它在背景把每顆硬碟再掃一遍、跟這裡搶硬碟）；大小記在 _vbsz（檔案沒變就不再問）
            szc = self.__dict__.setdefault('_vbsz', {})
            if True:
                for f in (fs if not b else []):
                    k_ = str(f); v_ = szc.get(k_)
                    if v_ is not None and time.time() - v_[1] < 1800: b += v_[0]; continue
                    nst_ += 1
                    if nst_ % 50 == 0: self._vbl_stage(f'問硬碟檔案大小（{nst_} 個，現在：{str(f)[:60]}）')
                    try: z_ = f.stat().st_size; b += z_; szc[k_] = (z_, time.time())
                    except Exception: pass
            try: import hashlib as _hl_; fh_ = [_hl_.md5(Path(str(f_)).name.encode('utf-8')).hexdigest()[:10] for f_ in fs]   # TK_V0.9.41 現在這些影片檔的預覽圖資料夾代號（舊影片留下的不算）
            except Exception: fh_ = []
            rows.append({'sid': int(sid), 'u': u, 'name': self.streamer_names.get(u, u), 't': t0, 'dur': int(max(0, t1 - t0)), 'mb': round(b / 1e6), 'nf': len(fs), 'fh': fh_, 'nv': u in ns, 'cat': of.get(u, ''), 'nc': int(clips.get(int(sid), 0)),
                         'lv': (lambda x: int(x) if x is not None else None)((snotes.get(str(int(sid))) or {}).get('lv'))})          # V0.7.02 保存等級（v2 可以跳過已標記的）
        self._vbl_stage('審核等級／精選／YouTube')
        try: GR = self._rv_grades() or {}                                       # V0.8.32 篩選／排序用：審核分級、跳舞段數、YouTube
        except Exception: GR = {}
        HLC_ = self.__dict__.setdefault('_vbhl_c', {}); hl_off_ = True
        IX = {}
        YS = {}
        try:
            for x in self._yt_q()['items']:
                z = YS.setdefault(int(x['sid']), set()); z.add(str(x.get('state') or ''))
        except Exception: pass
        UB = {}; UC = {}
        for r in rows:
            g_ = GR.get(r['u']); r['g'] = (g_.get('g') if isinstance(g_, dict) else '') or ''
            hx = IX.get(r['sid']) if not hl_off_ else None; r['hl'] = None      # TK_V0.9.10 精選暫停：不讀精選檔
            if hx and hx[0] >= 4:
                hk_ = tuple(hx); c_ = HLC_.get(r['sid'])                         # TK_V0.8.34.011 精選索引沒變就用上次算的（不再每次每場去看檔案）
                if c_ and c_[0] == hk_: r['hl'] = c_[1]
                else:
                    try: r['hl'] = sum(1 for g in (self._hl_light(r['sid']) or {}).get('segs') or [] if len(g) > 3 and 'vdance' in (g[3] or []))
                    except Exception: r['hl'] = None
                    HLC_[r['sid']] = (hk_, r['hl'])
            ss = YS.get(r['sid']) or set(); r['yt'] = 'ready' if ss and ss <= {'ready'} else ('fail' if ss == {'fail'} else ('q' if ss else ''))
            UB[r['u']] = UB.get(r['u'], 0) + r['mb']; UC[r['u']] = UC.get(r['u'], 0) + 1
        for r in rows: r['ub'] = UB.get(r['u'], 0); r['uc'] = UC.get(r['u'], 0)
        GRK = {'S': 0, 'A': 1, 'E': 2, 'F': 3, '': 4}
        key = {'new': lambda r: -r['t'], 'old': lambda r: r['t'], 'big': lambda r: -r['mb'], 'small': lambda r: r['mb'], 'name': lambda r: (r['name'], -r['t']),
               'ubig': lambda r: (-r['ub'], r['u'], -r['mb']), 'ucnt': lambda r: (-r['uc'], r['u'], -r['t']), 'grade': lambda r: (GRK.get(r['g'], 4), r['name'], -r['t']),
               'dance': lambda r: (-(r['hl'] or 0), -r['t']), 'long': lambda r: -r['dur'], 'short': lambda r: r['dur'],
               'sid': lambda r: -r['sid'], 'sido': lambda r: r['sid']}.get(order, lambda r: -r['t'])   # TK_V0.8.93 序號
        rows.sort(key=key); self._vbl_stage('預覽圖狀態')
        try:                                                                    # V0.7.28 每 30 秒一張的預覽圖做好了沒（清單左邊的小格子）
            pv = self._vgi_pv()
            for r in rows: r['pv'] = pv.get(r['sid'], 0)
        except Exception: pass
        try:                                                                    # TK_V0.8.84 每 2 秒圖做好了沒（篩選「快速／還沒」用）：1＝每個 MP4 都有、0＝還沒
            S2 = self._vg_s2_dirs(); idx_ = self._vb_index()
            import hashlib as _hl
            for r in rows:
                fs_ = idx_.get(r['sid']) or []
                r['s2'] = 1 if fs_ and all(f"{r['sid']}_{_hl.md5(p_.name.encode('utf-8')).hexdigest()[:10]}" in S2 for p_ in fs_) else 0
        except Exception: pass
        return {'rows': rows, 'n': len(rows), 'gb': round(sum(r['mb'] for r in rows) / 1000, 1), 'cats': [{'id': c['id'], 'name': c['name'], 'folder': c['folder'], 'color': c.get('color', '')} for c in self._cats()]}

    def _vb_delete(self, sid):
        """刪除這一場的 MP4（場次紀錄、聊天、禮物、M4A 錄音保留）. Waits for another delete job first."""
        sid = int(sid); r = self._web_db('SELECT username FROM sessions WHERE id=?', (sid,))
        if not r: return {'ok': False, 'message': '找不到這一場'}
        if sid in self._busy_session_ids(): return {'ok': False, 'message': '這一場還在直播／錄影中'}
        res = {'ok': False}
        for _ in range(1200):                                             # 等上一個刪除工作（最多 10 分鐘）
            res = self.delete_videos(str(r[0][0]), sid, allow_fav=True)      # V0.7.42.035 你在回放／影片頁指定刪這一場
            if res.get('ok') or '上一個刪除' not in str(res.get('message', '')): break
            time.sleep(0.5)
        try: self.__dict__.get('_vb_idx', {}).update(t=0); self._web_mi_cache = None; self.__dict__.get('_mp4sz', {}).update(t=0)
        except Exception: pass
        return res

    def _vb_warm(self, paths):
        """Read the start of the next files in the background (Windows keeps them in memory): opening them later is instant even on the HDD."""
        def wk():
            for p in paths:
                try:
                    with open(p, 'rb') as fh:
                        for _ in range(16): 
                            if not fh.read(2 * 1024 * 1024): break
                except Exception: pass
        threading.Thread(target=wk, name='TikLiveVbWarm', daemon=True).start()

    def _vb_play(self, i):
        if not (0 <= i < len(self.vb_items)): return
        it = self.vb_items[i]
        if it.get('clip_only'):                                               # V0.6.69 MP4 已刪、只剩禮物片段
            self._vb_release(); self.vb_cur = i; self.vb_list.blockSignals(True); self.vb_list.setCurrentRow(i); self.vb_list.blockSignals(False)
            self.vb_video.set_available(False, f"這場的 MP4 已經刪了，留下 {it.get('nc', 0)} 段禮物片段：按「🎞 片段」看")
            self.vb_title.setText(f"{it.get('name', '')}  @{it.get('u', '')}　·　只剩禮物片段")
            try: self._vb_gift_load(it); self._vb_note_load(int(it.get('sid') or 0)); self._vb_cat_fill(it.get('u') or '')
            except Exception: pass
            self.vb_clip_btn.setText(f"🎞 片段 {it.get('nc', 0)}"); return
        p = Path(it['path'])
        if not p.exists():
            self.vb_title.setText(f"已經不在了：{p.name}"); return
        if self.vb_next_i == i:                                           # 已經先載好：交換播放器
            self.vb_player.stop()
            try: self.vb_player.positionChanged.disconnect(); self.vb_player.mediaStatusChanged.disconnect()
            except Exception: pass
            self.vb_player, self.vb_next = self.vb_next, self.vb_player; self.vb_audio, self.vb_next_audio = self.vb_next_audio, self.vb_audio
            try: self.vb_next.setVideoSink(self.vb_dummy_sink); self.vb_player.setVideoSink(self.vb_video.sink)
            except Exception: pass
            self.vb_player.positionChanged.connect(self._vb_on_pos); self.vb_player.mediaStatusChanged.connect(self._vb_on_status)
            self.vb_next.setSource(QUrl())
        else:
            self.vb_player.setSource(QUrl.fromLocalFile(str(p)))
        self.vb_audio.setVolume(0.8); self.vb_next_audio.setVolume(0.0)
        self.vb_player.setPlaybackRate(float(self.vb_rate.currentData() or 1.0)); self.vb_video.set_available(True, ''); self.vb_player.play()
        self.vb_cur = i; self.vb_list.blockSignals(True); self.vb_list.setCurrentRow(i); self.vb_list.blockSignals(False)
        u = it.get('u') or ''
        self.vb_title.setText((f"{it.get('name', '')}  @{u}" if u else it.get('name', '')) + f"　·　{p.name}")
        self.vb_nv_btn.setEnabled(bool(u)); self.vb_nv_btn.setText('🎧 已只錄聲音' if u in getattr(self, 'novideo_streamers', set()) else '🎧 只錄聲音')
        self._vb_cat_fill(u)
        try: self.vb_clip_btn.setText(f"🎞 片段 {it.get('nc', 0)}" if it.get('nc') else '🎞 片段')
        except Exception: pass
        try: self._vb_gift_load(it)
        except Exception: self._ui_error('vb gifts')
        try: self._vb_note_load(int(it.get('sid') or 0))
        except Exception: self._ui_error('vb note')
        nx = i + 1
        if nx < len(self.vb_items):                                        # 先把下一部開好（暫停、靜音、不畫面）
            self.vb_next_i = nx
            try: self.vb_next.setSource(QUrl.fromLocalFile(self.vb_items[nx]['path'])); self.vb_next.pause()
            except Exception: self.vb_next_i = -1
        else: self.vb_next_i = -1
        self._vb_warm([x['path'] for x in self.vb_items[i + 1:i + 4]])

    def _vb_skip_streamer(self):
        if self.vb_cur < 0: return
        u = self.vb_items[self.vb_cur].get('u') or Path(self.vb_items[self.vb_cur]['path']).parent.name
        for j in range(self.vb_cur + 1, len(self.vb_items)):
            if (self.vb_items[j].get('u') or Path(self.vb_items[j]['path']).parent.name) != u: self._vb_play(j); return
        self.statusBar().showMessage('後面沒有別的主播了')

    def _vb_novideo(self):
        if self.vb_cur < 0: return
        u = self.vb_items[self.vb_cur].get('u')
        if not u: return
        i = self.vb_cur; pos = self.vb_player.position(); self._vb_release(); self.vb_cur = -1      # 放開檔案：選「刪除 MP4」才刪得掉
        res = self._novideo_quick(u)                                        # V0.6.62 直接問這一位，不用再從清單選
        if res == 'del':                                                    # 這位的影片都要刪：從清單拿掉，接著播下一部
            new_i = sum(1 for j, x in enumerate(self.vb_items) if j < i and x.get('u') != u)
            self.vb_list.blockSignals(True)
            for j in range(len(self.vb_items) - 1, -1, -1):
                if self.vb_items[j].get('u') == u: self.vb_list.takeItem(j)
            self.vb_list.blockSignals(False)
            self.vb_items = [x for x in self.vb_items if x.get('u') != u]; self.vb_next_i = -1
            if self.vb_items: QTimer.singleShot(300, lambda n=min(new_i, len(self.vb_items) - 1): self._vb_play(n))
            else: self.vb_video.set_available(False, '沒有影片了'); self.vb_title.setText('')
            return
        if 0 <= i < len(self.vb_items) and Path(self.vb_items[i]['path']).exists():
            self._vb_play(i); self.vb_player.pause(); QTimer.singleShot(300, lambda: self.vb_player.setPosition(int(pos)))
        self.vb_nv_btn.setText('🎧 已只錄聲音' if u in getattr(self, 'novideo_streamers', set()) else '🎧 只錄聲音')

    def _vb_cut_dialog(self):
        if not (0 <= self.vb_cur < len(self.vb_items)): return
        it = self.vb_items[self.vb_cur]; sid = int(it.get('sid') or 0); u = it.get('u') or ''
        if not sid: QMessageBox.information(self, '擷取禮物片段', '資料夾模式沒有禮物紀錄。'); return
        if it.get('clip_only'): QMessageBox.information(self, '擷取禮物片段', '這場的 MP4 已經刪了，不能再剪。'); return
        G = getattr(self, 'vb_g', {}) or {}
        if G.get('sid') != sid or not G.get('all'): QMessageBox.information(self, '擷取禮物片段', '這場的禮物還在讀取（或這場沒有禮物），稍後再按。'); return
        A = G['all']; cfg = self._clip_cfg(); pre0, post0 = self._clip_win_for(cfg, u); names0 = set(cfg['names'])
        by = {}
        for g in A:
            x = by.setdefault(g[2], [0, 0]); x[0] += 1; x[1] = max(x[1], round(int(g[4] or 0) / max(1, int(g[3] or 1))))
        names = sorted(set(by) | names0, key=lambda n: (-(by.get(n, [0, 0])[1]), n))
        dlg = QDialog(self); dlg.setWindowTitle(f"擷取禮物片段 · {it.get('name', '')} #{sid:05d}"); dlg.resize(620, 620); l = QVBoxLayout(dlg)
        r1 = QHBoxLayout(); r1.addWidget(QLabel('⏱ 時間範圍')); pc = QComboBox()
        sg = lambda x: f'+{x}' if x > 0 else str(x)
        for a, b in self.VB_CUT_PRESETS: pc.addItem(f'禮物 {sg(a)} 秒 ～ {sg(b)} 秒', (a, b))
        r1.addWidget(pc); r1.addWidget(QLabel('從')); sa = QSpinBox(); sa.setRange(-60, 60); sa.setValue(-int(pre0)); r1.addWidget(sa)          # V0.6.73 開始（相對禮物，可以是正的）
        r1.addWidget(QLabel('到')); sb = QSpinBox(); sb.setRange(-59, 120); sb.setValue(int(post0)); r1.addWidget(sb); r1.addWidget(QLabel('秒')); r1.addStretch(); l.addLayout(r1)
        hint = QLabel('時間相對「禮物紀錄的時間」：−3 ～ +7＝禮物前 3 秒到後 7 秒。禮物紀錄常比畫面早，畫面上的動畫晚出現的話可以設成 +1 ～ +7。'); hint.setWordWrap(True); hint.setStyleSheet(f'color:{THEME["subtext"]}'); l.addWidget(hint)
        room = QCheckBox(f"記住這一間（{it.get('name', '')}）用這個時間（每間的留言和畫面時間差不一樣）"); room.setChecked(str(u) in (cfg.get('per') or {})); l.addWidget(room)
        r2 = QHBoxLayout(); r2.addWidget(QLabel('💎 單筆 ≥')); mn = QSpinBox(); mn.setRange(0, 10000000); mn.setValue(int(cfg['min'])); r2.addWidget(mn); r2.addWidget(QLabel('（0＝不用價格，只看下面勾的禮物）')); r2.addStretch(); l.addLayout(r2)
        l.addWidget(QLabel('勾選要留的禮物（這場有的禮物，依單價排序）：'))
        lw = QListWidget(); l.addWidget(lw, 1)
        for n in names:
            x = by.get(n); li = QListWidgetItem(f"{n}　" + (f"×{x[0]} · 單價 💎{x[1]}" if x else '（其他場的）')); li.setData(Qt.UserRole, n)
            li.setFlags(li.flags() | Qt.ItemIsUserCheckable); li.setCheckState(Qt.Checked if n in names0 else Qt.Unchecked); lw.addItem(li)
        rb = QHBoxLayout(); ba = QPushButton('全選'); bn = QPushButton('全不選'); rb.addWidget(ba); rb.addWidget(bn); rb.addStretch(); l.addLayout(rb)
        auto = QCheckBox('以後刪 MP4 之前，自動用這些禮物先剪片段（刪除整位主播時不會剪）'); auto.setChecked(bool(cfg['auto'])); l.addWidget(auto)
        info = QLabel(''); info.setWordWrap(True); l.addWidget(info)
        prog = QLabel(''); l.addWidget(prog)
        rr = QHBoxLayout(); go = QPushButton('✂ 開始擷取這場'); go.setObjectName('start'); sv = QPushButton('只存設定'); cx = QPushButton('取消')
        rr.addWidget(go); rr.addWidget(sv); rr.addStretch(); rr.addWidget(cx); l.addLayout(rr)
        def sel():
            return {lw.item(j).data(Qt.UserRole) for j in range(lw.count()) if lw.item(j).checkState() == Qt.Checked}
        def plan():
            S = sel(); m = mn.value(); pk = sorted([g for g in A if (g[2] in S or (m > 0 and int(g[4] or 0) >= m)) and g[5] is not None and g[6] is not None], key=lambda g: (g[5], g[6]))
            n = 0; last = None
            for g in pk:
                a, b = max(0.0, g[6] + sa.value()), g[6] + max(sb.value(), sa.value() + 1)
                if last and last[0] == g[5] and a <= last[2] and b - last[1] <= 180: last[2] = max(last[2], b)
                else: last = [g[5], a, b]; n += 1
            info.setText(f'<b>這場會剪 {len(pk)} 個禮物 → {n} 段</b>（重疊的會合成一段）。再剪一次時：這次也勾到的禮物會用新的時間重剪、換掉舊的；這次沒勾的舊片段照樣留著；<b>⭐ 的片段不會被換掉、也不能刪</b>。')
            go.setEnabled(n > 0)
        def preset(_i):
            a, b = pc.currentData(); sa.blockSignals(True); sb.blockSignals(True); sa.setValue(a); sb.setValue(b); sa.blockSignals(False); sb.blockSignals(False); plan()
        i0 = next((j for j, (a, b) in enumerate(self.VB_CUT_PRESETS) if (a, b) == (-int(pre0), int(post0))), -1)
        if i0 >= 0: pc.setCurrentIndex(i0)
        pc.activated.connect(preset); sa.valueChanged.connect(lambda _v: plan()); sb.valueChanged.connect(lambda _v: plan()); mn.valueChanged.connect(lambda _v: plan()); lw.itemChanged.connect(lambda _x: plan())
        ba.clicked.connect(lambda: [lw.item(j).setCheckState(Qt.Checked) for j in range(lw.count())]); bn.clicked.connect(lambda: [lw.item(j).setCheckState(Qt.Unchecked) for j in range(lw.count())])
        def save():
            x = {'pre': -sa.value(), 'post': max(sb.value(), sa.value() + 1), 'min': mn.value(), 'names': sorted(sel()), 'auto': auto.isChecked()}
            if room.isChecked(): x['per_set'] = {'u': u, 'pre': x['pre'], 'post': x['post']}
            return self._clip_set_cfg(x)
        def only_save(): save(); self.statusBar().showMessage('✔ 禮物片段設定已儲存', 4000); dlg.accept()
        def start():
            if self._clip_state().get('running'): QMessageBox.information(dlg, '擷取禮物片段', '上一個擷取還在進行，請稍等'); return
            save(); go.setEnabled(False); sv.setEnabled(False)
            r = self._clip_make_bg(sid)
            if not r.get('ok'): prog.setText(r.get('message', '')); go.setEnabled(True); sv.setEnabled(True); return
            t = QTimer(dlg); t.setInterval(700)
            def tick():
                st = self._clip_state()
                if st.get('running'): prog.setText(f"⏳ {st.get('msg', '')}（{st.get('done', 0)}/{st.get('total', 0)}）"); return
                t.stop(); res = st.get('result') or {}
                for x in self.vb_items:
                    if int(x.get('sid') or 0) == sid: x['nc'] = int(res.get('n') or 0)
                self.vb_clip_btn.setText(f"🎞 片段 {res.get('n', 0)}"); dlg.accept()
                QMessageBox.information(self, '擷取禮物片段', res.get('message', '完成'))
                if res.get('n'): self._vb_clips_dialog(sid)
            t.timeout.connect(tick); t.start()
        go.clicked.connect(start); sv.clicked.connect(only_save); cx.clicked.connect(dlg.reject)
        plan(); dlg.exec()

    def _vb_clips_dialog(self, sid):
        if sid is None:
            if not (0 <= self.vb_cur < len(self.vb_items)): return
            sid = int(self.vb_items[self.vb_cur].get('sid') or 0)
        if not sid: return
        L = self._clip_list(sid)
        if not L: QMessageBox.information(self, '禮物片段', '這場還沒有剪片段：按「✂ 擷取禮物片段」。'); return
        try: self.vb_player.pause()
        except Exception: pass
        dlg = QDialog(self); dlg.setWindowTitle(f'禮物片段 #{sid:05d}（← → 切換，Space 播放／暫停）'); dlg.resize(1000, 640); hl = QHBoxLayout(dlg)
        left = QVBoxLayout(); lw = QListWidget(); left.addWidget(QLabel('勾選＝要刪的片段（⭐ 的不能刪）')); left.addWidget(lw, 1)
        rb = QHBoxLayout(); ba = QPushButton('全選'); bn = QPushButton('全不選'); bd = QPushButton('🗑 刪除勾選的'); bd.setStyleSheet('QPushButton{color:#ff6577}')
        for b in (ba, bn, bd): rb.addWidget(b)
        left.addLayout(rb); hl.addLayout(left, 2)
        right = QVBoxLayout(); vs = VideoSurface(); vs.set_available(False, '選左邊的片段'); right.addWidget(vs, 1); cap = QLabel(''); cap.setWordWrap(True); right.addWidget(cap)
        nb = QHBoxLayout(); bp = QPushButton('‹ 上一段'); bs = QPushButton('☆ 加星號'); bx = QPushButton('下一段 ›'); nb.addWidget(bp); nb.addStretch(); nb.addWidget(bs); nb.addStretch(); nb.addWidget(bx); right.addLayout(nb)
        hl.addLayout(right, 3)
        pl = QMediaPlayer(dlg); ao = QAudioOutput(dlg); pl.setAudioOutput(ao); ao.setVolume(0.8); pl.setVideoSink(vs.sink); pl.setLoops(-1)
        st = {'L': L, 'i': -1}
        def fill():
            lw.blockSignals(True); lw.clear()
            for x in st['L']:
                t = x.get('top') or []; li = QListWidgetItem(('⭐ ' if x.get('star') else '') + f"開播後 {self._experiment_hms(x.get('t0') or 0)}　{t[0] if t else ''}　{t[1] if len(t) > 1 else ''}" + (f" ×{t[2]}" if len(t) > 2 and t[2] and int(t[2]) > 1 else '') + (f"　💎{t[3]}" if len(t) > 3 and t[3] else ''))
                if x.get('star'): li.setFlags(li.flags() & ~Qt.ItemIsUserCheckable)
                else: li.setFlags(li.flags() | Qt.ItemIsUserCheckable); li.setCheckState(Qt.Unchecked)
                lw.addItem(li)
            lw.blockSignals(False)
        def show(i):
            if not (0 <= i < len(st['L'])): return
            st['i'] = i; x = st['L'][i]; lw.blockSignals(True); lw.setCurrentRow(i); lw.blockSignals(False)
            pl.setSource(QUrl.fromLocalFile(str(x['path']))); vs.set_available(True, ''); pl.play()
            t = x.get('top') or []; cap.setText(f"🎞 {i + 1} / {len(st['L'])}　開播後 {self._experiment_hms(x.get('t0') or 0)}　" + ' '.join(str(v) for v in t[:2]) + (f"　💎{t[3]}" if len(t) > 3 and t[3] else '') + (f"　（共 {len(x.get('gifts') or [])} 個禮物）" if len(x.get('gifts') or []) > 1 else ''))
            bs.setText('⭐ 已加星號' if x.get('star') else '☆ 加星號')
        def star():
            i = st['i']
            if not (0 <= i < len(st['L'])): return
            x = st['L'][i]; r = self._clip_star(sid, x['f'], not x.get('star'))
            if r.get('ok'): x['star'] = r['star']; fill(); show(i)
        def delete():
            fs = [st['L'][j]['f'] for j in range(lw.count()) if lw.item(j).checkState() == Qt.Checked and not st['L'][j].get('star')]
            if not fs: QMessageBox.information(dlg, '刪除片段', '還沒有勾選（⭐ 的不能刪）'); return
            if QMessageBox.question(dlg, '刪除片段', f'刪除勾選的 {len(fs)} 段片段？刪掉的不能復原。') != QMessageBox.Yes: return
            pl.stop(); pl.setSource(QUrl())
            r = self._clip_delete(sid, fs); QMessageBox.information(dlg, '刪除片段', r.get('message', ''))
            st['L'] = self._clip_list(sid)
            for x in self.vb_items:
                if int(x.get('sid') or 0) == sid: x['nc'] = len(st['L'])
            self.vb_clip_btn.setText(f"🎞 片段 {len(st['L'])}" if st['L'] else '🎞 片段')
            if not st['L']: dlg.accept(); return
            fill(); show(min(st['i'], len(st['L']) - 1))
        lw.currentRowChanged.connect(lambda r: show(r) if r != st['i'] else None)
        bp.clicked.connect(lambda: show(st['i'] - 1)); bx.clicked.connect(lambda: show(st['i'] + 1)); bs.clicked.connect(star); bd.clicked.connect(delete)
        ba.clicked.connect(lambda: [lw.item(j).setCheckState(Qt.Checked) for j in range(lw.count()) if not st['L'][j].get('star')]); bn.clicked.connect(lambda: [lw.item(j).setCheckState(Qt.Unchecked) for j in range(lw.count()) if not st['L'][j].get('star')])
        from PySide6.QtGui import QShortcut, QKeySequence
        for key, fn in (('Left', lambda: show(st['i'] - 1)), ('Right', lambda: show(st['i'] + 1)), ('Up', lambda: show(st['i'] - 1)), ('Down', lambda: show(st['i'] + 1)),
                        ('Space', lambda: pl.pause() if pl.playbackState() == QMediaPlayer.PlaybackState.PlayingState else pl.play())):
            sc = QShortcut(QKeySequence(key), dlg); sc.activated.connect(fn)
        fill(); show(0); dlg.exec()
        pl.stop(); pl.setSource(QUrl())

    def _vb_strip_mount(self, lay):
        """V0.6.90 影片快速瀏覽也有縮圖時間軸：紅線固定在中間、拖時間軸找畫面、放大縮小、拖下緣調高度."""
        hs = HistStrip(); self.vb_strip = hs
        try: hs.setFixedHeight(max(56, min(360, int(self.ui_settings.value('vb_strip_h', 96) or 96))))
        except Exception: pass
        hs.on_height = lambda h: self.ui_settings.setValue('vb_strip_h', int(h))
        hs.cur_fn = lambda: self.vb_player.position() / 1000.0
        hs.total_fn = lambda: max(1.0, self.vb_player.duration() / 1000.0)
        hs.ranges_fn = lambda: [[0.0, max(1.0, self.vb_player.duration() / 1000.0)]] if self.vb_player.duration() > 0 else []
        def seek(t):
            self.vb_player.setPosition(int(max(0.0, t) * 1000))
        hs.seekRequested.connect(seek)
        cache = {}; want = set()
        def thumb(t):
            it = self.vb_items[self.vb_cur] if 0 <= self.vb_cur < len(self.vb_items) else {}
            sid = int(it.get('sid') or 0); pth = it.get('path') or ''
            if not sid or not pth: return None
            key = (pth, t); pm = cache.get(key)
            if pm is None and key not in want and len(want) < 3:
                want.add(key)
                def wk(key=key, sid=sid, n=Path(pth).name, t=t):
                    try: out = self._edit_thumb(sid, n, t)
                    except Exception: out = None
                    def done(out=out, key=key):
                        want.discard(key)
                        try:
                            cache[key] = QPixmap(str(out)) if out is not None else QPixmap()
                            if len(cache) > 1500: cache.pop(next(iter(cache)), None)
                            hs.update()
                        except RuntimeError: pass
                    self._ui_call.emit(done)
                threading.Thread(target=wk, daemon=True).start()
            return pm
        hs.thumb_fn = thumb; lay.addWidget(hs)

    def _vb_gift_panel(self):
        box = QWidget(); l = QVBoxLayout(box); l.setContentsMargins(0, 4, 0, 0); l.setSpacing(4)
        h0 = QHBoxLayout(); t = QLabel('🎁 這場的禮物'); t.setStyleSheet('font-weight:700'); h0.addWidget(t)
        h0.addStretch(); l.addLayout(h0); self.vb_g_n = QLabel(''); self.vb_g_n.setWordWrap(True); self.vb_g_n.setStyleSheet(f'color:{THEME["subtext"]}'); l.addWidget(self.vb_g_n)
        h = QHBoxLayout()                                                   # V0.6.68 放在左邊清單下面：拉桿一排、會跟著欄寬縮放
        h.addWidget(QLabel('價格 ≥')); self.vb_g_minl = QLabel('全部'); self.vb_g_minl.setMinimumWidth(56); h.addWidget(self.vb_g_minl)
        self.vb_g_min = QSlider(Qt.Horizontal); self.vb_g_min.setMinimumWidth(50); self.vb_g_min.setFocusPolicy(Qt.NoFocus); h.addWidget(self.vb_g_min, 1)
        self.vb_g_cntl = QLabel('全部'); self.vb_g_cnt = QSlider(Qt.Horizontal); self.vb_g_cntl.hide(); self.vb_g_cnt.hide()      # V0.6.90 數量不用選：通通列出來
        l.addLayout(h); h = QHBoxLayout()
        self.vb_g_sort = QComboBox(); self.vb_g_sort.addItem('依時間', 't'); self.vb_g_sort.addItem('依價值', 'd'); self.vb_g_sort.setFocusPolicy(Qt.NoFocus); h.addWidget(self.vb_g_sort)
        i = self.vb_g_sort.findData(str(self.ui_settings.value('vb_g_sort', 't') or 't')); self.vb_g_sort.setCurrentIndex(max(0, i))
        l.addLayout(h)
        tb = self.vb_g_tb = QTableWidget(0, 3); tb.setHorizontalHeaderLabels(['開播後', '價格', ''])          # V0.6.90 只要時間和價格
        tb.verticalHeader().setVisible(False); tb.setEditTriggers(QAbstractItemView.NoEditTriggers); tb.setSelectionBehavior(QAbstractItemView.SelectRows); tb.setSelectionMode(QAbstractItemView.SingleSelection)
        tb.setFocusPolicy(Qt.NoFocus); hh = tb.horizontalHeader(); hh.setSectionResizeMode(QHeaderView.ResizeToContents); hh.setSectionResizeMode(2, QHeaderView.Stretch)
        tb.cellClicked.connect(lambda r, c: self._vb_gift_click(r)); tb.setToolTip('點一下跳到影片裡送禮的那一刻（往前 3 秒）'); l.addWidget(tb, 1)
        self.vb_g = {'sid': 0, 'all': [], 'vals': [0], 'show': [], 'gen': 0, 'approx': False}
        self.vb_g_min.valueChanged.connect(lambda _v: self._vb_gift_fill(save=True))
        self.vb_g_cnt.valueChanged.connect(lambda _v: self._vb_gift_fill(save=True, cnt_moved=True))
        self.vb_g_sort.currentIndexChanged.connect(lambda _i: (self.ui_settings.setValue('vb_g_sort', self.vb_g_sort.currentData()), self._vb_gift_fill()))
        return box

    def _vb_gift_load(self, it):
        G = getattr(self, 'vb_g', None)
        if G is None: return
        sid = int((it or {}).get('sid') or 0)
        if sid == G['sid']: self._vb_gift_fill(); return
        G.update(sid=sid, all=[], show=[]); G['gen'] += 1; gen = G['gen']
        self.vb_g_tb.setRowCount(0); self.vb_g_n.setText('讀取禮物中…' if sid else '（資料夾模式沒有禮物紀錄）')
        if not sid: return
        def wk():
            try: res = self._vb_gifts(sid)
            except Exception: res = {'gifts': []}
            def ui():
                if self.vb_g['gen'] != gen: return
                self.vb_g['all'] = res.get('gifts') or []; self.vb_g['approx'] = bool(res.get('approx'))
                vals = sorted({int(g[4]) for g in self.vb_g['all'] if int(g[4]) > 0}); self.vb_g['vals'] = [0] + vals
                want = int(self.ui_settings.value('vb_g_min', 0) or 0); mi = max([i for i, v in enumerate(self.vb_g['vals']) if v <= want] or [0])
                self.vb_g_min.blockSignals(True); self.vb_g_min.setRange(0, max(0, len(self.vb_g['vals']) - 1)); self.vb_g_min.setValue(mi); self.vb_g_min.blockSignals(False)
                self._vb_gift_fill()
            self._ui_call.emit(ui)
        threading.Thread(target=wk, name='TikLiveVbGifts', daemon=True).start()

    def _vb_gift_fill(self, save, cnt_moved):
        G = getattr(self, 'vb_g', None)
        if G is None: return
        A = G['all']; th = G['vals'][min(self.vb_g_min.value(), len(G['vals']) - 1)] if G['vals'] else 0
        self.vb_g_minl.setText(f'{th:,} 💎' if th else '全部')
        idx = [i for i, g in enumerate(A) if int(g[4]) >= th]
        cnt = 0
        if save: self.ui_settings.setValue('vb_g_min', th); self.ui_settings.setValue('vb_g_cnt', cnt)
        n = cnt if cnt and cnt < len(idx) else len(idx)
        self.vb_g_cnt.blockSignals(True); self.vb_g_cnt.setRange(1, max(1, len(idx))); self.vb_g_cnt.setValue(max(1, n)); self.vb_g_cnt.blockSignals(False)
        self.vb_g_cntl.setText(f'全部 {len(idx)}' if n >= len(idx) else f'最大的 {n} 筆')
        if n < len(idx): idx = sorted(idx, key=lambda i: -int(A[i][4]))[:n]
        idx.sort(key=(lambda i: (-int(A[i][4]), i)) if self.vb_g_sort.currentData() == 'd' else (lambda i: i)); G['show'] = idx[:3000]
        tot = sum(int(A[i][4]) for i in idx)
        self.vb_g_n.setText(f'{len(A)} 筆，列出 {len(idx)} 筆 · {tot:,} 💎' + ('　⚠ 沒有對時資料，時間從開播推算' if G.get('approx') else ''))
        tb = self.vb_g_tb; tb.setUpdatesEnabled(False); tb.setRowCount(len(G['show'])); ck = (self.vb_items[self.vb_cur].get('k', 0) if 0 <= self.vb_cur < len(self.vb_items) else 0)
        for r, i in enumerate(G['show']):
            g = A[i]; ok = g[5] is not None and g[6] is not None
            vals = [self._experiment_hms(g[0]), f'💎 {int(g[4]):,}', ('' if g[5] == ck else f'第 {g[5] + 1} 段') if ok else '沒錄到影片']
            for c, v in enumerate(vals):
                x = QTableWidgetItem(v)
                if c == 1:
                    x.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter); x.setForeground(QColor('#ff4d6d' if int(g[4]) >= 1000 else '#f0ad4e'))
                if not ok: x.setForeground(QColor(140, 140, 140))
                tb.setItem(r, c, x)
        tb.setUpdatesEnabled(True); self._vb_g_sec = -1

    def _vb_gift_mark(self, sec):
        G = getattr(self, 'vb_g', None)
        if not G or not G['show'] or not (0 <= self.vb_cur < len(self.vb_items)): return
        k = self.vb_items[self.vb_cur].get('k', 0); A = G['all']; best = -1
        for r, i in enumerate(G['show']):
            g = A[i]
            if g[5] == k and g[6] is not None and g[6] <= sec + 0.5 and (best < 0 or g[6] > A[G['show'][best]][6]): best = r
        if best >= 0 and best != self.vb_g_tb.currentRow():
            self.vb_g_tb.blockSignals(True); self.vb_g_tb.selectRow(best); self.vb_g_tb.blockSignals(False)
            if self.vb_g_sort.currentData() == 't' and not self.vb_g_tb.underMouse(): self.vb_g_tb.scrollToItem(self.vb_g_tb.item(best, 0))

    def _vb_gift_click(self, r):
        G = getattr(self, 'vb_g', None)
        if not G or not (0 <= r < len(G['show'])) or not (0 <= self.vb_cur < len(self.vb_items)): return
        g = G['all'][G['show'][r]]
        if g[5] is None or g[6] is None: self.statusBar().showMessage('這個禮物的時間沒有錄到影片', 3000); return
        ms = int(max(0.0, float(g[6]) - 3) * 1000); cur = self.vb_items[self.vb_cur]
        if int(cur.get('k', 0)) == int(g[5]): self.vb_player.setPosition(ms); self.vb_player.play()
        else:
            j = next((j for j, x in enumerate(self.vb_items) if int(x.get('sid') or 0) == G['sid'] and int(x.get('k', 0)) == int(g[5])), -1)
            if j < 0: self.statusBar().showMessage('那一段的影片不在清單裡', 3000); return
            self._vb_pend = (j, ms); self._vb_play(j); QTimer.singleShot(500, self._vb_pend_apply)
        self.statusBar().showMessage(f'跳到 {self._experiment_hms(g[0])}（送禮前 3 秒）', 3000)

    def _vb_lv_pick(self):
        sid = getattr(self, '_vb_note_sid', 0); lv = self.vb_lv.currentData()
        if not sid: return
        try: self._snote_set(sid, None, lv); self._vb_lv_show(lv); self.vb_note_st.setText('✔ 已儲存')
        except Exception as ex: self.vb_note_st.setText(f'✖ 沒存到：{ex}'); return
        j = self.vb_cur
        if 0 <= j < len(self.vb_items):                                     # 清單上這一場的標記跟著換
            for jj, r in enumerate(self.vb_items):
                if int(r.get('sid') or 0) == sid:
                    it = self.vb_list.item(jj)
                    if it is not None:
                        it.setText((f'［L{lv:+d} {self.SNOTE_LV[lv][0]}］ ' if lv is not None else '') + re.sub(r'^［L[^］]*］ ', '', it.text())); it.setToolTip(it.text())

    def _vb_note_load(self, sid):
        if self._vb_note_t.isActive(): self._vb_note_save()                    # 換場前先把上一場打的存起來
        self._vb_note_sid = sid; x = self._snote_get(sid) if sid else {'text': '', 't': 0}
        self._vb_note_loading = True; self.vb_note.setPlainText(x.get('text') or ''); self._vb_note_loading = False
        self._vb_lv_show(x.get('lv')); self.vb_lv.setEnabled(bool(sid))
        self.vb_note.setEnabled(bool(sid)); self.vb_note_st.setText(('上次修改 ' + datetime.fromtimestamp(x['t']).strftime('%m-%d %H:%M')) if x.get('t') else '')

    def _vb_stats_fill(self, gen):
        """V0.6.66 清單補上 💎、💬、錄到 %、📝（像歷史紀錄）—— 背景一次 80 場。"""
        rows = list(self.vb_items); sids = sorted({int(r.get('sid') or 0) for r in rows if r.get('sid')})
        def wk():
            res = {}
            for i in range(0, len(sids), 80):
                if gen != getattr(self, '_vb_gen', 0): return
                try: res.update(self._vb_stats(sids[i:i + 80]).get('items') or {})
                except Exception: pass
                time.sleep(0.05)
            def ui():
                if gen != getattr(self, '_vb_gen', 0): return
                for j, r in enumerate(self.vb_items):
                    S = res.get(int(r.get('sid') or 0)); it = self.vb_list.item(j)
                    if not S or it is None: continue
                    extra = f"　💎 {S['dia']:,}　💬 {S['com']:,}" + (f"　錄到 {S['pct']}%" if S.get('pct') is not None else '') + (f"　📝 {S['note']}" if S.get('note') else '')
                    if '💎' not in it.text():
                        lv = S.get('lv'); pre = (f'［L{int(lv):+d} {self.SNOTE_LV.get(int(lv), ("", ""))[0]}］ ' if lv is not None else '')
                        it.setText(pre + re.sub(r'^［L[^］]*］ ', '', it.text()) + extra)
                    it.setToolTip(it.text())
            self._ui_call.emit(ui)
        threading.Thread(target=wk, name='TikLiveVbStats', daemon=True).start()

    def _vb_pend_apply(self):
        p = getattr(self, '_vb_pend', None)
        if not p: return
        j, ms = p
        if self.vb_cur != j: self._vb_pend = None; return                       # 換到別部了：不要跳
        if self.vb_player.duration() <= 0: return
        self._vb_pend = None; self.vb_player.setPosition(int(ms)); self.vb_player.play()

    def _vb_cat_fill(self, u):
        cb = getattr(self, 'vb_cat_cb', None)
        if cb is None: return
        if u is None: u = self.vb_items[self.vb_cur].get('u') if 0 <= self.vb_cur < len(self.vb_items) else ''
        cb.blockSignals(True); cb.clear(); cb.addItem('🗂 未分類', '')
        for c in self._cats(): cb.addItem('🗂 ' + c['name'], c['id'])
        cb.addItem('＋ 新增分類（資料夾）…', '__new'); cur = self._cat_of().get(u or '', '')
        i = cb.findData(cur); cb.setCurrentIndex(i if i >= 0 else 0); cb.setEnabled(bool(u)); cb.blockSignals(False)

    def _vb_cat_pick(self, idx):
        if not (0 <= self.vb_cur < len(self.vb_items)): return
        u = self.vb_items[self.vb_cur].get('u') or ''
        cid = self.vb_cat_cb.itemData(idx)
        if not u: return
        if cid == '__new':
            nm, ok = QInputDialog.getText(self, '新增分類', '新分類的名字（也是影片庫裡放 MP4 的資料夾名稱）：')
            nm = str(nm or '').strip()
            if not ok or not nm: self._vb_cat_fill(u); return
            res = self._web_cats_add(json.dumps({'name': nm}).encode('utf-8'))
            if not res.get('ok'): QMessageBox.warning(self, '新增分類', res.get('message', '沒有成功')); self._vb_cat_fill(u); return
            cid = res['id']
        if cid == self._cat_of().get(u, ''): self._vb_cat_fill(u); return
        self._cat_assign(u, cid); self._vb_cat_fill(u)

    def _vb_delete_cur(self):
        i = self.vb_cur
        if not (0 <= i < len(self.vb_items)): return
        it = self.vb_items[i]
        if it.get('clip_only'): self.statusBar().showMessage('這場的 MP4 已經刪了；要刪片段請按「🎞 片段」', 5000); return
        p = Path(it['path'])
        try:                                                                # V0.6.76 剪輯成品永久保留：只能在剪輯器裡刪
            rp = str(p.resolve()).lower()
            if any(rp.startswith(str(Path(r_).resolve()).lower() + os.sep) for r_ in self._edit_roots()):
                QMessageBox.information(self, '剪輯成品', '這是剪輯成品（永久保留），不能在這裡刪。\n剪壞的請到那一場的「✂ 剪輯」裡一支一支刪。'); return
        except Exception: pass
        if self.vb_ask.isChecked():
            if QMessageBox.question(self, '刪除 MP4', f'刪除這部影片？\n{p.name}\n\n只刪影片檔：場次紀錄、聊天、禮物、M4A 錄音都保留。\n（取消勾選「刪除前先問」就不會再問）') != QMessageBox.Yes: return
        self.vb_player.stop(); self.vb_player.setSource(QUrl())              # 先放開檔案（Windows 開著的檔案刪不掉）
        nxt = i                                                             # 刪掉後下一部會移到同一個位置
        self.vb_cur = -1; del self.vb_items[i]; self.vb_list.blockSignals(True); self.vb_list.takeItem(i); self.vb_list.blockSignals(False)
        if self.vb_next_i > i: self.vb_next_i -= 1
        sid = int(it.get('sid') or 0)
        def wk():
            try:
                if sid and len([x for x in self.vb_items if int(x.get('sid') or 0) == sid]) == 0:
                    res = self._vb_delete(sid); msg = '已刪除這一場的 MP4（紀錄、M4A 保留）' if res.get('ok') else res.get('message', '')
                else:
                    ok = False; cfg = self._clip_cfg(); cut = None
                    if sid:                                                         # V0.6.75 刪 MP4 前先截 20 張
                        sh = self._shot60_session(sid)                                   # TK_V0.9.23 刪的截 60 張
                        if not sh.get('ok'):
                            self._ui_call.emit(lambda m=f"{p.name}：截圖沒截完（{sh.get('msg', '')}），MP4 先不刪": self.statusBar().showMessage(m, 10000)); return
                    if sid and cfg['auto'] and (cfg['names'] or cfg['min'] > 0):        # V0.6.69 刪 MP4 前先剪禮物片段
                        cut = self._clip_make(sid, cfg, '刪 MP4 前自動')
                        if not cut.get('ok'):
                            self._ui_call.emit(lambda m=f"{p.name}：禮物片段沒剪完（{cut.get('message', '')}），MP4 先不刪": self.statusBar().showMessage(m, 10000)); return
                    for _ in range(5):
                        try: p.unlink(); ok = True; break
                        except FileNotFoundError: ok = True; break
                        except Exception: time.sleep(1)
                    msg = f'已刪除 {p.name}' if ok else f'刪不掉 {p.name}（可能還在使用中）'
                    try: self.__dict__.get('_vb_idx', {}).update(t=0); self._web_mi_cache = None
                    except Exception: pass
                    self._wd_log(f'影片快速瀏覽：{msg}')
            except Exception as ex: msg = f'刪除失敗：{ex}'
            self._ui_call.emit(lambda m=msg: self.statusBar().showMessage(m, 8000))
        threading.Thread(target=wk, daemon=True).start()
        if self.vb_items: self._vb_play(min(nxt, len(self.vb_items) - 1))
        else: self.vb_video.set_available(False, '沒有影片了'); self.vb_title.setText('')
