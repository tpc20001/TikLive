"""V1.5.36 主程式瘦身：3060 小幫手：收影片、轉字幕、看動作、AI 元件、遠端更新。
從 app.py 的 MainWindow 原封不動搬出來，第一次用到才載入（app.py 的 _lz）；全域變數用的是 app.py 的。
改這裡的函式內容可以直接改；要加參數，app.py 那一行也要一起改（預設值寫在 app.py）。
"""
from __future__ import annotations


class MainWindow:
    def _hlp_ai_cands(self, local):
        """還沒有 AI 結果的 AD 場次（精華做過了）：local＝MP4 還在這台；不然＝只剩 YouTube. 新的先（V1.4.40 不限天數）."""
        D = self._jh_load('done', {}); S = self._jh_S(); nohlp = S.get('nohlp', set()); out = []
        try: VB = self._vb_index() or {}
        except Exception: VB = {}
        SGU = self._jh_sgu()                                                    # V1.4.78 勾唱歌的主播不管哪一級都要讓 AI 聽（那位 AS 之前被擋掉）
        try: OL_ = set(_side_module('oldrun').olds(self))                       # V1.5.87 📦 舊帳號收進來的：不管哪一級都看
        except Exception: OL_ = set()
        for k, v in D.items():
            try: sid = int(k)
            except Exception: continue
            if (v.get('g') not in ('S', 'A', 'AD') and str(v.get('u') or '') not in SGU and sid not in OL_) or v.get('st') not in ('done', 'none') or str(sid) in nohlp: continue   # V1.4.59 使用者 12/13：快被刪的 S／A／AD 都補（其他等級不用）
            if self._jh_ai_p(sid).exists(): continue                          # V1.4.40 使用者：以前的 AD 全部拿來給 AI 看（不限 30 天，影片還在就補）
            fs = [Path(str(p)) for p in (VB.get(sid) or []) if str(p).lower().endswith('.mp4')]
            has = bool(fs) and all(f.exists() for f in fs)
            if local and has: out.append((float(v.get('t') or 0), sid, str(v.get('u') or ''), fs))
        if not local:                                                           # YouTube 上有、這台沒有 MP4 的 AD 場次（不管以前精華做過沒）
            G = self._jh_grades(); seen = set(); oth_ = []
            for sid in sorted(self._yt_linkmap().keys(), reverse=True):
                if sid in seen or str(sid) in nohlp or self._jh_ai_p(sid).exists(): continue
                seen.add(sid)
                fs = [Path(str(p)) for p in (VB.get(sid) or []) if str(p).lower().endswith('.mp4')]
                if fs and all(f.exists() for f in fs): continue
                try: u = str((self._web_db('SELECT username FROM sessions WHERE id=?', (sid,)) or [['']])[0][0] or '')
                except Exception: u = ''
                if u: out.append((float(sid), sid, u, []))                     # V1.4.59 使用者：YouTube 上的全部都補（最新的往回）
                elif self._jh_cfg().get('others_ai', True):                     # V1.5.03 📦 Others（主播刪了、YouTube 還在）：也給 AI 看，排在最後
                    ou = str((self._others().get(str(sid)) or {}).get('u') or '')
                    if ou: oth_.append((float(sid), sid, ou, []))
        rdl_ = []
        if local:                                                               # V1.5.04 🧹 _冗餘檔案 裡的（Others）也給 AI 看（排最後）
            try:
                rd_ = str(self._rd_dir() or '\0'); have_ = {r[1] for r in out}
                for sid_ in self._jh_cfg().get('rd_after') or []:              # V1.5.05 🧹 排上傳的冗餘場次：上傳前先給 AI 看（比照一般）
                    sid_ = int(sid_)
                    if sid_ in have_ or str(sid_) in nohlp or self._jh_ai_p(sid_).exists(): continue
                    fs_ = [Path(str(p)) for p in (VB.get(sid_) or []) if str(p).lower().endswith('.mp4')]
                    if not (fs_ and all(f.exists() for f in fs_)): continue
                    try: u_ = str((self._web_db('SELECT username FROM sessions WHERE id=?', (sid_,)) or [['']])[0][0] or '')
                    except Exception: u_ = ''
                    u_ = u_ or str((self._others().get(str(sid_)) or {}).get('u') or '')
                    if u_: rdl_.append((1.0, sid_, u_, fs_)); have_.add(sid_)
                for k_, v_ in self._others().items():
                    sid_ = int(k_)
                    if sid_ in have_ or str(sid_) in nohlp or self._jh_ai_p(sid_).exists(): continue
                    fs_ = [Path(str(p)) for p in (VB.get(sid_) or []) if str(p).lower().endswith('.mp4') and str(p).startswith(rd_)]
                    if fs_ and all(f.exists() for f in fs_): rdl_.append((0.0, sid_, str(v_.get('u') or ''), fs_))
            except Exception: pass
        if local:                                                               # V1.4.84 使用者 12/15：① 剛監控完的（1 天內，新的先）② 快到 7 天要刪的（最舊先）
            nw = time.time() - 86400
            def mt_(r):
                try: return max(f.stat().st_mtime for f in r[3])
                except Exception: return 0
            out.sort(key=lambda r: (0, -r[1]) if mt_(r) >= nw else (1, r[1]))
            out += rdl_                                                         # 🧹 冗餘（Others）排在這台的最後
        else:                                                                   # ③ 一般（YouTube）：每位主播輪流一場（各自新的先），不要一次做完同一位，對別人不公平
            out.sort(reverse=True); byu = {}
            for r in out: byu.setdefault(r[2], []).append(r)
            rr = []; L_ = list(byu.values())
            while L_:
                for q_ in L_: rr.append(q_.pop(0))
                L_ = [q_ for q_ in L_ if q_]
            out = rr
            if oth_:                                                            # V1.5.03 📦 Others 排最後（也每位輪流）
                byo = {}
                for r in sorted(oth_, reverse=True): byo.setdefault(r[2], []).append(r)
                L_ = list(byo.values())
                while L_:
                    for q_ in L_: out.append(q_.pop(0))
                    L_ = [q_ for q_ in L_ if q_]
        NA_ = self._noai() | self._jh_pz()                                      # V1.5.15 不用 AI 判斷的主播：拿掉；V1.5.22 封存的也拿掉
        if NA_: out = [r for r in out if r[2] not in NA_]
        P = list(self._jh_cfg().get('ai_pri') or [])                         # V1.4.50 指定的主播先做
        if P: out.sort(key=lambda r: P.index(r[2]) if r[2] in P else len(P))
        return out

    def _hlp_ai_lane(self):
        """V1.4.35 🤖 1060 這邊的 AI 補跑線：3060 醒著、裝好 AI 元件 → 一場一場把還在這台的 MP4 傳過去只跑 AI（一次只傳一個，跟精華線共用）；
        做完了換 YouTube 上的舊場次（只傳網址，3060 邊讀邊看）."""
        S = self.__dict__.setdefault('_hlp_s', {}); S['ai_why'] = ''
        try:
            CF = self._jh_cfg()
            if not CF.get('sgoff94'):                                           # V1.4.94 唱歌 AI 停用：專注關掉、唱歌主播從 AI 優先名單拿掉（回到大家一樣）
                CF['sgoff94'] = 1; CF['focus'] = 0; CF['focus91'] = 1
                SG_ = set(CF.get('sing_users') or []); CF['ai_pri'] = [x for x in (CF.get('ai_pri') or []) if x not in SG_]
                self._jh_save('cfg'); self.__dict__.pop('_jh_shc', None); self._jh_log('🎤 唱歌 AI 先停用（功能和名單保留）：專注模式關掉、巫娜回到跟大家一樣')
            if not CF.get('yt51'): CF['yt51'] = 1; CF['ai_yt'] = True; self._jh_save('cfg')   # V1.5.51 使用者 12/25：「3060 也要開放 YouTube，做完本地的就自己去找 YouTube 的」
            if not CF.get('vg15_sid'):                                          # V1.5.13 從現在起的新場次：預覽圖每 15 秒一張
                try: CF['vg15_sid'] = int((self._web_db("SELECT MAX(id) FROM sessions", ()) or [[0]])[0][0] or 0); self._jh_save("cfg")
                except Exception: pass
            if not CF.get('hloff111'):                                          # V1.5.11 使用者 12/19：舊的「背景分析」（每 2 秒圖找站起來坐下）跟 3060 AI 重複 → 暫停（功能保留；工具 →「⏯ 精選／審核 開關」可再打開）
                CF['hloff111'] = 1; self._jh_save('cfg')
                try: self._ui_call.emit(lambda: (None if self.cfg('hl.pause') else self._cfg_set_one('hl.pause', True)))
                except Exception: pass
                self._jh_log('⏸ 背景分析（舊的每 2 秒找站起來坐下）先暫停：找跳舞交給 AI；主播審核的每 30 秒預覽圖照常')
            if time.time() - float(self.__dict__.get('_rd_tk') or 0) > 600:     # V1.5.04 🧹 冗餘場次傳好 YouTube → 刪原檔
                self.__dict__['_rd_tk'] = time.time()
                try: self._rd_tick()
                except Exception: pass
                threading.Thread(target=self._yt_blk_check, name='TikLiveYtBlk', daemon=True).start()   # V1.5.05 ⛔ 7 天查一次版權封鎖
                threading.Thread(target=self._wk_snap, name='TikLiveWk', daemon=True).start()          # V1.5.11 30 分鐘記一筆排隊數（效能頁曲線）
            if time.time() - float(CF.get('oth_bf') or 0) > 86400:              # V1.5.03 📦 一天一次：主播刪了、YouTube 還在的場次補進 Others
                CF['oth_bf'] = round(time.time()); self._jh_save('cfg')
                threading.Thread(target=self._others_backfill, name='TikLiveOthers', daemon=True).start()
            if not CF.get('vec_from'): CF['vec_from'] = round(time.time()); self._jh_save('cfg')   # V1.5.01 從這版起新看完的場次才建畫面索引（以前的不跑）
            if not CF.get('copy8763'):                                          # V1.4.95 使用者 12/16 01:41：#8763 複製一份到 3060（只做一次）
                CF['copy8763'] = 1; self._jh_save('cfg')
                threading.Thread(target=self._hlp_copy_session, args=(8763,), name='TikLiveCopy', daemon=True).start()
            son_ = self._jh_sing_ai_on()                                        # 唱歌 AI 關著：下面那些唱歌的一次性整理都不做
            if son_ and not CF.get('focus91'):                                           # V1.4.91 使用者 12/15 23:58：「更新之後直接開始做 #8763，其餘的 AI 判斷通通暫停」（只做一次；畫面上可以結束）
                CF['focus91'] = 1; self._jh_save('cfg')
                try: self._jh_focus_set(8763)
                except Exception as ex: self._jh_log(f'🎯 專注 #8763 沒開成：{ex}')
            if son_ and int(CF.get('sing_pri_v') or 0) == 3:                             # V1.4.90 用 #8763 真實分數調的新切歌 → 唱歌主播全部重找；舊規則切的唱歌片段藏起來（檔案留著；按過 👍／⭐ 的不動）
                SD = self._jh_load('sdone', {}); SGU_ = set(CF.get('sing_users') or []); I_ = self._jh_load('items', {})
                with self._jh_S()['lk']:
                    for k_ in [k_ for k_, v_ in SD.items() if v_.get('u') in SGU_]: SD.pop(k_, None)
                    for x_ in I_.values():
                        if x_.get('k') == 'sing' and x_.get('u') in SGU_ and not x_.get('hid') and not x_.get('fav') and int(x_.get('fb') or 0) <= 0: x_['hid'] = 5; x_['key'] = 'old_' + str(x_.get('key') or '')
                self._jh_save('sdone'); self._jh_save('items'); CF['sing_pri_v'] = 4; self._jh_save('cfg')
                self._jh_log('🎤 新切歌方法（看伴奏＋沒在講話）：唱歌主播全部重找，舊的唱歌片段藏起來')
            if son_ and 2 <= int(CF.get('sing_pri_v') or 0) < 3:                         # V1.4.84 新切歌方法 → 之前 0 首的場次重找（AI 結果還在，不用重聽）
                SD = self._jh_load('sdone', {}); SGU_ = set(CF.get('sing_users') or [])
                for k_ in [k_ for k_, v_ in SD.items() if v_.get('u') in SGU_ and not v_.get('n')]: SD.pop(k_, None)
                self._jh_save('sdone'); CF['sing_pri_v'] = 3; self._jh_save('cfg')
            if son_ and int(CF.get('sing_pri_v') or 0) < 2:                     # V1.4.78 之前用字幕硬找、找不到就記成做完的場次 → 重來（這次等 AI）
                SD = self._jh_load('sdone', {}); SGU_ = set(CF.get('sing_users') or [])
                for k_ in [k_ for k_, v_ in SD.items() if v_.get('u') in SGU_ and not v_.get('n')]: SD.pop(k_, None)
                self._jh_save('sdone'); CF['sing_pri_v'] = 0
            if son_ and int(CF.get('sing_pri_v') or 0) < 1:                     # V1.4.77 使用者 12/15：已經勾唱歌的主播（例如那位 AS）優先實驗 → 排最前面、最近幾天補聽
                CF['sing_pri_v'] = 4; self._jh_save('cfg')
                for su in list(CF.get('sing_users') or []):
                    try: self._jh_sing_set(su, True)
                    except Exception: pass
            if not CF.get('redo8179'):                                          # V1.4.50 使用者 12/12：「直播場次 8179 這位主播的所有場次」用新版 AI 重看（只做一次）
                try:
                    u0 = str((self._web_db('SELECT username FROM sessions WHERE id=?', (8179,)) or [['']])[0][0] or '')
                    if u0: self._jh_ai_redo_user(u0)
                except Exception as ex: self._jh_log(f'🤖 #8179 主播重看沒排成：{ex}')
                CF['redo8179'] = 1; self._jh_save('cfg')
            I0 = (self._hlp_ping() or {}).get('ai') or {}
            try: vv = tuple(int(x) for x in str(I0.get('ver') or '0').split('.'))
            except Exception: vv = (0,)
            if I0.get('have') and (I0.get('ver') or I0.get('err')) and vv < self.AI_WANT:   # V1.5.40 3060 剛開、還沒問到版本（空的）不算壞掉                               # V1.4.50 使用者：「一律自動」→ 3060 的 AI 元件舊了就自己更新到最新（這條線停著時才換，不會換到一半）
                if I0.get('inst') != 'run' and time.time() - float(S.get('ai_upd_t') or 0) > 1800:
                    S['ai_upd_t'] = time.time()
                    try: self._hlp_http('helper/aiinst', data={}, timeout=30); self._jh_log(f"🤖 3060 的 AI 元件 V{I0.get('ver') or '?'} 太舊 → 自動更新到最新版")
                    except Exception as ex: self._jh_log(f'🤖 叫 3060 更新 AI 元件沒成功：{ex}')
                S['ai_cur'] = S['ai_why'] = '⏳ 3060 的 AI 元件更新中（好了自動接著看）'; return
            CL = self._hlp_ai_cands(True)
            CY = []
            if self._jh_cfg().get('ai_yt', True) is not False:                  # V1.4.59 YouTube 清單一天整理一次（使用者：一天找一次有沒有漏掉新的就好）；新上傳的那天會排到最前面
                yc = S.get('ai_ytc')
                if not yc or time.time() - yc[0] > 86400: yc = S['ai_ytc'] = (time.time(), self._hlp_ai_cands(False))
                NA_ = self._noai() | self._jh_pz(); ok_ = _side_module('hlp2').yt_ok; CY = [r for r in yc[1] if not self._jh_ai_p(r[1]).exists() and r[2] not in NA_ and ok_(S, r[1])]
            S['ai_ytq'] = len(CY)
            C = [(True,) + tuple(r) for r in CL] + [(False,) + tuple(r) for r in CY]
            try:                                                                # V1.5.07 🧹 冗餘舊場次的 AI 也穿插：每 2 支一般的插 1 支舊的（不再全部排最後）
                RS_ = set(int(x) for x in (CF.get('rd_after') or []))
                if RS_:
                    A_ = [r for r in C if r[2] not in RS_]; B_ = [r for r in C if r[2] in RS_]; C = []
                    while A_ or B_:
                        C += A_[:2]; A_ = A_[2:]
                        if B_: C.append(B_.pop(0))
            except Exception: pass
            try:                                                                # V1.4.87 唱歌主播的直接查、排最前面（不等一天一次的清單）
                SC_ = self._hlp_ai_sing_cands(); ss_ = {r[2] for r in SC_}
                C = SC_ + [r for r in C if r[2] not in ss_]
            except Exception as ex: self._jh_log(f'🎤 唱歌場次排不進 AI：{ex}')
            Q_ = _side_module('sched'); sg0 = Q_.sig(self); ow_ = {True: Q_.off(self, 'ai_dance'), False: Q_.off(self, 'yt_old')}   # V1.5.67 🚦 每個功能分開：按了先停的不排；使用者把 YouTube 調到前面就先做 YouTube
            if any(ow_.values()): C = [r for r in C if not ow_[bool(r[0])]]
            if sg0[5]: C.sort(key=lambda r: bool(r[0]))
            SGU = self._jh_sgu()
            if SGU: C.sort(key=lambda r: r[3] not in SGU)
            HS = self._jh_sing_hold()
            if HS:                                                              # V1.4.83 唱歌試驗中：只聽那幾場，別的（含大腦）先停
                C = [r for r in C if r[2] in HS]
                if not C: S['ai_cur'] = S['ai_why'] = (f'🎯 專注 #{self._jh_focus()}：AI 已經聽過了，別的先停' if self._jh_focus() else '🎤 唱歌試驗：等那幾場先看完動作'); S['ai_q'] = []; S['ai_qn'] = 0; return                       # V1.4.82 唱歌的主播（這台的、YouTube 的）都排最前面
            def _q(i0):                                                         # V1.4.82 使用者 12/15：狀態列寫正在處理誰＋後面 3 個排隊
                S['ai_q'] = [{'sid': r[2], 'u': r[3], 'sing': r[3] in SGU, 'src': '這台' if r[0] else 'YouTube'} for r in C[i0:i0 + 3]]
                S['ai_qn'] = max(0, len(C) - i0)
            _q(0); S['ai_now'] = None
            if not C and not self._jh_focus():                                  # V1.4.81 🧠 沒有別的要補 → 慢慢做大腦（有新場次就先讓）；V1.4.91 專注時不做
                for _i in range(20):                                            # V1.4.98 ✂ 初剪片段先
                    ET_ = self._jh_ed_todo()
                    if not ET_ or _app_closing() or (not sg0[3] and self._hlp_jh_pending()): break
                    S['ai_now'] = {'edit': 1, 'n': len(ET_)}
                    try:
                        if self._jh_ed_one(ET_[0]) is None: return
                    except Exception as ex: self._jh_log(f'✂ 初剪這支沒成功：{ex}'); break
                for _i in range(20):
                    BT = self._jh_brain_todo()
                    if not BT or _app_closing() or self._hlp_jh_pending(): break
                    S['ai_cur'] = f"🧠 AI 大腦看片段（還有 {len(BT)} 支）"
                    try:
                        if self._jh_brain_one(BT[0]) is None: return
                    except Exception as ex: self._jh_log(f'🧠 大腦這支沒成功：{ex}'); _side_module('vecs').brbad(self, BT[0]['id'])   # V1.4.58 使用者：新下播的 → 這台快過期的舊 AD（最舊先）→ 都做完才看 YouTube
            if True:
                nb = 0; tchk = time.time(); Csid = {r[2] for r in C}
                for i_, (local, _t, sid, u, fs) in enumerate(C[:200]):
                    if _app_closing(): return
                    if SGU and time.time() - tchk > 60:                         # V1.4.82 跑很久的這一輪中間有唱歌主播的新場次好了 → 重新排（下一分鐘它排最前面）
                        tchk = time.time()
                        try:
                            if any(r[2] not in Csid for r in self._hlp_ai_sing_cands()): self.__dict__.pop('_jh_shc', None); return
                        except Exception: pass
                    tg_ = _side_module('oldrun').tag(sid); _q(i_ + 1); S['ai_now'] = {'sid': sid, 'u': u, 'sing': u in SGU, 'src': '這台' if local else 'YouTube'}
                    if u not in SGU:                # V1.4.81 🧠 大腦不插隊：每做 2 場才做 1 支片段（唱歌主播照樣插隊、不穿插）
                        nb += 1
                        if nb % 3 == 0:
                            ET_ = self._jh_ed_todo() if not self._jh_focus() else []
                            if ET_:                                             # V1.4.98 ✂ 初剪片段給 AI 再剪一刀（跟大腦同一格、先做這個；每做 2 場監控才插 1 支）
                                S['ai_now'] = {'edit': 1, 'n': len(ET_)}; _q(i_)
                                try:
                                    if self._jh_ed_one(ET_[0]) is None: return
                                except Exception as ex: self._jh_log(f'✂ 初剪這支沒成功：{ex}')
                                continue
                            BT = self._jh_brain_todo()
                            if BT:
                                S['ai_cur'] = f"🧠 AI 大腦看片段（還有 {len(BT)} 支）"; _q(i_); S['ai_now'] = {'brain': 1, 'n': len(BT)}
                                try:
                                    if self._jh_brain_one(BT[0]) is None: return
                                except Exception as ex: self._jh_log(f'🧠 大腦這支沒成功：{ex}'); _side_module('vecs').brbad(self, BT[0]['id'])
                                continue
                    if Q_.sig(self) != sg0: S['ai_why'] = '🚦 效能調度改了順序，一分鐘內重新排'; return   # V1.5.67
                    if u not in SGU and not sg0[3 if local else 4] and self._hlp_jh_pending(): S['ai_cur'] = S['ai_why'] = '⏸ 先讓新下播的場次看動作（做完再回來補舊的；唱歌主播不用等）'; _q(i_); return   # V1.4.57 新的優先；V1.4.82 唱歌主播插隊不等
                    if _side_module('hlp2').took(self, sid) or (not local and self._jh_ai_p(sid).exists()): continue   # V1.5.46 第二台幫手正在做／做完了
                    S['ai_cur'] = f"{tg_} @{u} " + ('🎤 聽唱歌＋看跳舞' if u in SGU else '🤖 AI 看跳舞') + ('（YouTube）' if not local else '')
                    info = self._hlp_ping()
                    if not info or not (info.get('ai') or {}).get('ok') or self._jh_cfg().get('ai', True) is False: S['ai_why'] = '⏸ 3060 沒回應或 AI 元件不能用'; return
                    y6 = '' if local or u in SGU else _side_module('help60').why(self, self)      # V1.6.64 1060 有事先幫 1060，YouTube 上的舊場次等一下
                    if y6: S['ai_why'] = '⏸ ' + y6; return
                    if local: ok = self._hlp_remote_ai(fs, sid, u)
                    else: ok = self._hlp_ai_yt(sid, u)
                    if ok:
                        self._jh_ai_apply(sid, rescore=True)
                        if not local: S['yt_seg'] = int(S.get('yt_seg') or 0) + int(self._jh_ai_yt_items(sid, u) or 0)
                    elif ok is False and not local and time.time() < float(S.get('yt_off') or 0): S['ai_why'] = '⏸ YouTube 連續下載失敗，休息 2 小時'; return
                    elif ok is None: S['ai_why'] = '⏸ ' + (Q_.off(self, 'ai_dance' if local else 'yt_old') or '3060 那邊出事（睡著／斷線），一分鐘後再試'); return   # 幫手那邊出事（睡著、斷線）→ 先停，下一分鐘再看
            S['ai_now'] = None; S['ai_q'] = []; S['ai_qn'] = 0
            if any(ow_.values()): S['ai_why'] = '⏸ ' + next(v for v in ow_.values() if v)
        finally:
            S['ai_cur'] = ''; S['ai_now'] = None; S['ai_t'] = time.time(); self.__dict__['_hlp_al_run'] = False

    def _hlp_jh_pending(self):
        """V1.4.57 還有新下播、還沒看動作的 AD 場次（精華線該先做的）→ AI 補舊的先讓路. 1 分鐘快取."""
        c = self.__dict__.get('_hlp_jpc')
        if c and time.time() - c[0] < 60: return c[1]
        n = 0
        try:
            S = self._jh_S(); bad = S.get('hbad') or set(); WT = S.get('wt') or {}; D = self._jh_load('done', {})
            for sid, u, g, t0, te in self._jh_cands()[:30]:
                if sid in bad or time.time() < float(WT.get(sid) or 0) or str(sid) in D: continue   # V1.4.61 全部等級
                try:
                    F0 = json.loads((self._jh_d() / 'feat' / f'{int(sid)}.json').read_text(encoding='utf-8'))
                    if F0.get('b') and int(F0.get('v') or 0) >= 4: continue       # 動作已經看好了，只差剪（這台很快）
                except Exception: pass
                n += 1; break
            if n and not self.__dict__.get('_hlp_jl_run'): n = 0                 # 精華線沒在跑（等轉檔之類）→ 不擋 AI
            if n:                                                               # 擋太久（30 分鐘）也放一場過去，免得 AI 完全停住
                t0_ = self.__dict__.setdefault('_hlp_jpc_t0', time.time())
                if time.time() - t0_ > 1800: self.__dict__['_hlp_jpc_t0'] = time.time(); n = 0
            else: self.__dict__.pop('_hlp_jpc_t0', None)
        except Exception: n = 0
        self.__dict__['_hlp_jpc'] = (time.time(), bool(n)); return bool(n)

    def _hlp_ai_win(self, sid, ra, rb, off):
        """這支影片要仔細看（每秒 4 張）的段落：這場已經剪出來的跳舞片段，換成影片裡的秒數（前後多 5 秒）."""
        W = []
        for it in self._jh_load('items', {}).values():
            if it.get('k') != 'dance' or int(it.get('sid') or 0) != int(sid): continue
            a = float(it.get('t') or 0) - 5; b = a + float(it.get('d') or 0) + 10
            if b < ra or a > rb: continue
            W.append(f'{max(0.0, off + max(a, ra) - ra):.1f}-{off + min(b, rb) - ra:.1f}')
        return ','.join(W[:60])

    def _hlp_remote_ai(self, paths, sid, u):
        """把這場的 MP4 一支一支傳給 3060 只跑 AI；回 True（全部有結果）／False（這場不行，跳過）／None（幫手出事，整條線先停）."""
        S = self.__dict__.setdefault('_hlp_s', {}); CH = 16 << 20; tg_ = _side_module('oldrun').tag(sid); S['ai_sid'] = int(sid)
        try: rng = _side_module('vecs').rmap(self._hist_ranges(sid))            # V1.6.33 一支裡接了好幾段的，每一段都算
        except Exception: rng = {}
        got = 0
        for i, pth in enumerate(paths):
            nm = pth.name
            if nm not in rng: continue
            if _side_module('sched').off(self, 'ai_dance'): return None         # V1.5.67 🚦 做到一半按了先停：這一支不傳
            try:
                size = pth.stat().st_size; jid = self._hlp_fjid('ai', pth, size); drv = self._jh_hdd_drv(pth); off = 0; tb = time.time(); sent = 0
                S['ai_cur'] = f'{tg_} @{u} 🤖 傳給 3060 給 AI 看 {i + 1}/{len(paths)}（{size / 1e9:.1f} GB）'
                if _side_module('oldrun').lend(self, sid, size, jid): off = size      # V1.6.01 舊帳號的：3060 手上就有
                with self.__dict__.setdefault('_hlp_uplk', threading.Lock()), open(pth, 'rb') as fh:
                    while off < size:
                        t_ = time.time()
                        while self._jh_scan_pause(drv):
                            if _app_closing() or time.time() - t_ > 900: return None
                            time.sleep(2)
                        b = fh.read(CH)
                        r = self._hlp_http(f'helper/up?id={jid}&off={off}&size={size}', raw=b, timeout=180)
                        if not r.get('ok'): raise RuntimeError(r.get('message') or '上傳失敗')
                        off = int(r['got']) if r.get('got') is not None else off + len(b); fh.seek(off); sent += len(b)
                        el = time.time() - tb
                        if drv and sent / 80e6 > el: time.sleep(min(2.0, sent / 80e6 - el))
                        if drv: self._view_ease()                         # 你在看歷史、片段：慢一點點，不停
                win_ = ','.join(w for w in (self._hlp_ai_win(sid, *r_) for r_ in rng[nm]) if w)
                if len(win_) > 3900: win_ = win_[:3900].rsplit(',', 1)[0]
                r = self._hlp_http('helper/start', data={'id': jid, 'size': size, 'kind': 'ai', 'label': f'🤖 {tg_} @{u} {i + 1}/{len(paths)}'[:80],
                                                         'who': self._jh_name(u) if hasattr(self, '_jh_name') else u, 'fn': nm[:100], 'sid': str(sid), 'win': win_, 'sing': self._jh_sing_on(u)}, timeout=60)
                if not r.get('ok'): raise RuntimeError(r.get('message') or '幫手沒有開始')
                S['ai_p'] = None; S['ai_cur'] = f'{tg_} @{u} 🤖 3060 的 AI 在看 {i + 1}/{len(paths)}'; tS_ = time.time()
                res = self._hlp_ai_wait(jid)
                if res is None: return None
                if res:
                    if isinstance(res, dict): res['sec'] = round(time.time() - tS_); res['at'] = round(time.time()); res['av'] = APP_VERSION   # V1.4.85 記下 AI 看多久、什麼時候、哪一版程式
                    self._jh_ai_put(sid, nm, res); got += 1
            except Exception as ex:
                S['last_err'] = str(ex)[:120]; self._jh_log(f'@{u} #{sid} 🤖 AI 補跑沒成功：{ex}')
                return None if ('幫手' in str(ex) or '連' in str(ex)) else False
        if got: self._jh_log(f'@{u} #{sid} 🤖 3060 的 AI 看完 {got} 支')
        return got > 0

    def _hlp_ai_wait(self, jid, limit):
        """等 3060 的 AI 做完：回結果 dict／{}（沒結果）／None（幫手不見了）."""
        t1 = t0 = time.time(); miss = 0
        while not _app_closing():
            time.sleep(5)
            try: r = self._hlp_http(f'helper/stt?id={jid}', timeout=60); miss = 0
            except Exception:
                miss += 1
                if miss >= 12: return None
                continue
            st = r.get('st')
            if st == 'wait':                                                    # V1.6.34 還在排隊、還沒開始看：不算「看太久」（以前排太久就當成這支不行、整支作廢，其實根本沒看過）；排超過 12 小時才收回來，之後再排
                t1 += 5
                if time.time() - t0 > 12 * 3600:
                    try: self._hlp_http('helper/cancel', data={'id': jid}, timeout=10)
                    except Exception: pass
                    return None
            if st in ('run', 'wait'):
                H_ = self.__dict__.setdefault('_hlp_s', {}); H_['ai_p'] = (H_.get('ai_sid'), float(r.get('pct') or 0), time.time(), '停著等' if r.get('pz') else '') if st == 'run' else None      # V1.6.02 進度條
                if r.get('pz'): t1 += 5                                         # V1.5.67 🚦 停在原地等（調度叫它讓）：這段時間不算「看太久」
                if time.time() - t1 > limit:
                    try: self._hlp_http('helper/cancel', data={'id': jid}, timeout=10)
                    except Exception: pass
                    return {}
                continue
            if st == 'done' and isinstance(r.get('ai'), dict): return r['ai']
            if st == 'gone': return None
            self.__dict__.setdefault('_hlp_s', {})['last_err'] = str(r.get('message') or st)[:120]
            if str(r.get('message') or '').startswith('🚦'): return None        # V1.5.67 按了「先停」它才放掉的：不是這一場壞掉，不記失敗，放行以後重做
            return {}
        return None

    def _hlp_ai_yt(self, sid, u):
        """AI 看 YouTube 上的舊場次. V1.5.51 跟第二台同一套：幫手自己下載 480P 來看、看完刪（以前是 1060 拿串流網址給它，1060 也要裝下載工具）. 回 True／False／None（幫手出事）."""
        return _side_module('hlp2').yt_one(self, self, sid, u, 5)

    def _hlp_rcu(self, op):
        """V1.4.37 在 1060（手機／平板的 1060 App）幫 3060 檢查／套用雲端更新：轉給 3060 的「☁ 更新」（cloud、cloud/set），密碼用幫手設定裡那組.
        使用者 12/11：3060 裝不成平板 App，「我要幫 3060 更新」."""
        if not self._hlp_base(): return {'ok': False, 'message': '還沒設定幫手電腦（工具 → 🤝 幫手電腦）'}
        try:
            if op in ('check', 'update'):
                r = self._hlp_http('cloud/set', data={'op': op}, timeout=30)
                if op == 'check':
                    t0 = time.time()
                    while time.time() - t0 < 25:
                        time.sleep(2); i_ = self._hlp_http('cloud', timeout=15)
                        if (i_.get('chk') or {}).get('t') and float((i_.get('chk') or {}).get('t') or 0) >= t0 - 2: return dict(i_, ok=True, message='3060 檢查好了')
                    return dict(self._hlp_http('cloud', timeout=15), ok=True, message='3060 還在檢查，等一下再看')
                return {'ok': bool(r.get('ok')), 'message': '3060：' + str(r.get('message') or '')}
            return dict(self._hlp_http('cloud', timeout=15), ok=True)
        except Exception as ex: return {'ok': False, 'message': '連不到 3060：' + self._hlp_err_text(ex)}

    def _hlp_ai_lane_start(self, info):
        try: _side_module('singlab').auto_start(self)                           # V1.5.32 🎤 有唱歌要聽、3060 的工人沒開 → 開起來
        except Exception: pass
        ai = (info or {}).get('ai') or {}
        try: vv = tuple(int(x) for x in str(ai.get('ver') or '0').split('.'))
        except Exception: vv = (0,)
        if ai and (ai.get('ver') or ai.get('err') or ai.get('inst') == 'err') and (not ai.get('ok') or vv < self.AI_WANT) and ai.get('inst') != 'run' and (ai.get('have') or ai.get('inst') == 'err' or ai.get('ver')):
            S = self.__dict__.setdefault('_hlp_s', {})                          # V1.4.53 元件舊了／壞了／上次沒換成 → 自動再裝（30 分鐘試一次）；以前「壞掉」時整條線就停住不動
            if time.time() - float(S.get('ai_upd_t') or 0) > 1800 and not self.__dict__.get('_hlp_al_run'):
                S['ai_upd_t'] = time.time()
                try:
                    self._hlp_http('helper/aiinst', data={}, timeout=30)
                    self._jh_log(f"🤖 3060 的 AI 元件 {('V' + ai.get('ver')) if ai.get('ver') else '不能用'}（{ai.get('err') or ai.get('msg') or ''}）→ 自動更新到最新版")
                except Exception as ex: self._jh_log(f'🤖 叫 3060 更新 AI 元件沒成功：{ex}')
            if not ai.get('ok'): return
        if self.__dict__.get('_hlp_al_run') or not ai.get('ok'): return
        c = self._jh_cfg()
        if c.get('ai', True) is False or not c.get('on', True): return
        self.__dict__['_hlp_al_run'] = True
        threading.Thread(target=self._hlp_ai_lane, name='TikLiveHlpAi', daemon=True).start()

    def _host_pause(self, u, on, src):
        """暫停（on）：關掉這位的連線（直播中的話這一場就停在這裡，已錄的照常收尾、轉檔）、之後不再連線；主播清單、等級、分類、以前的場次全部留著，
        YouTube 排隊、轉檔、整理照常. 恢復（not on）：監控有在跑就馬上把這位接回來."""
        u = str(u or '').strip(); roster = set(self._roster_ids())
        if u not in roster:
            m = {x.casefold(): x for x in roster}; u = m.get(u.casefold(), u)
        if u not in roster: return {'ok': False, 'message': '主播清單裡沒有這位'}
        d = self._paused(); nm = self.streamer_names.get(u, u)
        if on:
            if u in d: return {'ok': True, 'message': f'{nm} 已經是暫停中', 'paused': True}
            live = self.engine_status.get(u) == 'LIVE'
            d[u] = time.time(); self._paused_save(); self._pzlog_add(u, 'pause', src)
            e = self.engines.pop(u, None)
            if e:
                try: e.close()
                except Exception: pass
            self.engine_status.pop(u, None)
            try: self.update_stream_tabs(); self.update_pending_tiles()
            except Exception: pass
            try: self._wd_log(f'⏸ 暫停監控並封存：{nm}（@{u}）' + ('，原本直播中、這一場停在這裡' if live else ''))
            except Exception: pass
            return {'ok': True, 'paused': True, 'message': f'⏸ {nm} 暫停監控了：不再連線、不錄新的；以前的場次照常整理、傳 YouTube' + ('（剛剛直播中的這一場已收尾）' if live else '')}
        if u not in d: return {'ok': True, 'message': f'{nm} 本來就在監控', 'paused': False}
        d.pop(u, None); self._paused_save(); self._pzlog_add(u, 'resume', src); started = False
        if self.engines:
            try: self.start_monitor(auto=True); started = u in self.engines
            except Exception: pass
        try: self._wd_log(f'▶ 恢復監控：{nm}（@{u}）')
        except Exception: pass
        return {'ok': True, 'paused': False, 'message': f'▶ {nm} 恢復監控' + ('，已經開始連線' if started else '（下次開始監控時一起連）')}

    def _host_noai(self, u, on, src):
        u = str(u or '').lstrip('@').strip(); roster = set(self._roster_ids())
        if u not in roster:
            m = {x.casefold(): x for x in roster}; u = m.get(u.casefold(), u)
        if u not in roster: return {'ok': False, 'message': '主播清單裡沒有這位'}
        CF = self._jh_cfg(); self._talkon()
        L = [x for x in (CF.get('noai') or []) if x != u]                       # V1.5.17 主播清單的開關＝跳舞＋有趣的話一起開／關
        if on: L.append(u)
        CF['noai'] = L
        L = [x for x in (CF.get('talkon') or []) if x != u]
        if not on: L.append(u)
        CF['talkon'] = L
        if on: CF['sg2'] = [x for x in (CF.get('sg2') or []) if x != u]         # V1.5.32 不用 AI＝唱歌也不聽
        self._jh_save('cfg'); nm = self.streamer_names.get(u, u)
        S = self._jh_S(); S.pop('ai_ytc', None)                                # YouTube 清單下次重排
        try: self._wd_log(f'{"🤖✖ 不用 AI 判斷" if on else "🤖 恢復 AI 判斷"}：{nm}（@{u}）（{src or "網頁"}）')
        except Exception: pass
        return {'ok': True, 'noai': bool(on), 'message': (f'🤖✖ {nm} 不用 AI 判斷了：錄影、轉字幕、精華、上傳 YouTube 照常，只是不給 AI 看' if on else f'🤖 {nm} 恢復 AI 判斷')}

    def _host_nochat(self, u, on, src):
        u = str(u or '').lstrip('@').strip(); roster = set(self._roster_ids())
        if u not in roster:
            m = {x.casefold(): x for x in roster}; u = m.get(u.casefold(), u)
        if u not in roster: return {'ok': False, 'message': '主播清單裡沒有這位'}
        d = self._nc(); nm = self.streamer_names.get(u, u)
        if on: d[u] = time.time()
        else: d.pop(u, None)
        try:
            p = self._nc_path(); p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp')
            tp.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)
        except Exception as ex: return {'ok': False, 'message': f'存不起來：{ex}'}
        try: _cg()['nochat'] = {str(k).lower() for k in d}
        except Exception: pass
        try: self._wd_log(f'{"🔇 不收集資料" if on else "💬 恢復收集資料"}：{nm}（@{u}）（{src or "網頁"}）')
        except Exception: pass
        live = self.engine_status.get(u) == 'LIVE'
        if on: msg = f'🔇 {nm} 不收集資料：之後開播只錄影片＋聲音＋字幕，不佔簽章' + ('（現在這一場已經連上聊天室，照收到下播）' if live else '')
        else: msg = f'💬 {nm} 恢復收集資料（留言、禮物）' + ('：直播中的這一場 1 分鐘內接回聊天室' if live else '')
        return {'ok': True, 'nc': bool(on), 'message': msg}

    def _wkr_build(self, wid):
        t0, t1 = self._wkr_range(wid); now = time.time(); nm = getattr(self, 'streamer_names', {}) or {}
        rows = self._web_db("SELECT username, live_start_epoch, started_at, ended_at, time_source FROM sessions WHERE id<9000000 AND started_at >= ? AND started_at < ? ORDER BY id LIMIT 30000",
                            (datetime.fromtimestamp(t0 - 86400).strftime('%Y-%m-%d'), datetime.fromtimestamp(t1 + 86400).strftime('%Y-%m-%d')))
        lives = {}
        for u, lse, st0, en0, ts in rows:
            try: a = datetime.fromisoformat(str(st0)).timestamp(); b = datetime.fromisoformat(str(en0)).timestamp() if en0 else None
            except Exception: continue
            T = float(lse) if lse and str(ts or '').startswith('TIKTOK') else a
            if not (t0 <= T < t1): continue
            L = lives.setdefault((str(u), int(T) // 120), {'u': str(u), 'T': T, 'a': a, 'b': 0.0, 'rec': 0.0, 'open': False, 'tk': str(ts or '').startswith('TIKTOK')})
            L['a'] = min(L['a'], a)
            if b is None: L['open'] = True
            else: L['b'] = max(L['b'], b); L['rec'] += max(0.0, b - a)
        done = [L for L in lives.values() if L['b'] and not L['open'] and L['b'] - L['T'] >= 300]
        covs = [min(1.0, L['rec'] / max(1.0, L['b'] - L['T'])) for L in done if L['tk']]; lates = sorted(max(0.0, L['a'] - L['T']) for L in done if L['tk'])
        hrs = Counter()
        for L in done: hrs[L['u']] += max(0.0, L['b'] - L['T']) / 3600
        rec = {'lives': len(lives), 'streamers': len({L['u'] for L in lives.values()}), 'hours': round(sum(hrs.values()), 1),
               'good_pct': round(sum(1 for c in covs if c >= 0.9) / len(covs) * 100) if covs else None, 'cov_avg': round(sum(covs) / len(covs) * 100) if covs else None,
               'late_med': round(lates[len(lates) // 2] / 60, 1) if lates else None, 'top_hours': [{'u': u, 'name': nm.get(u, u), 'h': round(h, 1)} for u, h in hrs.most_common(5)]}
        hl = {'n': 0, 'top': []}; lab = {}; pend = 0                             # V1.5.98 舊的「精選」拿掉了
        F = self._hl_pref().get('fav') or {}; fav_new = sum(1 for v in (F.values() if isinstance(F, dict) else []) if isinstance(v, (int, float)) and t0 <= v < t1)
        disk = []
        try:
            H = json.loads(self._dkf_path().read_text(encoding='utf-8'))
            for dv, L in (H.items() if isinstance(H, dict) else []):
                L = [x for x in L if isinstance(x, list) and t0 <= x[0] < t1]
                if len(L) >= 2: disk.append({'d': dv, 'used': int(L[0][1] - L[-1][1]), 'free': int(L[-1][1]), 'total': int(L[-1][2])})
        except Exception: pass
        try: yt = sum(1 for x in self._yt_q()['items'] if isinstance(x.get('ready_t'), (int, float)) and t0 <= x['ready_t'] < t1)
        except Exception: yt = 0
        return {'ok': True, 'w': wid, 'from': datetime.fromtimestamp(t0).strftime('%m/%d'), 'to': datetime.fromtimestamp(t1 - 1).strftime('%m/%d'), 'partial': t1 > now,
                'rec': rec, 'hl': hl, 'lab': lab, 'fav_new': fav_new, 'disk': disk, 'yt': yt, 'made': now, 'pend': pend}

    def _wkr_get(self, wid, save):
        """GET weekly/get：沒給就上週；只讀（存檔只有 _wkr_tick 做）——有存好的檔就讀，沒有就算好放記憶體 10 分鐘（這週 5 分鐘）.
        V0.7.42.040 save=True（只有 _wkr_tick）：那週已經結束、而且每天的精彩片段都分析完了才存成檔（留 12 週）."""
        now = time.time(); cur = self._wkr_id(now)
        if not wid: wid = self._wkr_id(now - 7 * 86400)
        if not re.fullmatch(r'\d{4}-W\d{2}', wid): return {'ok': False, 'message': '週數不對'}
        try: t0, t1 = self._wkr_range(wid)
        except Exception: return {'ok': False, 'message': '週數不對'}
        if t0 > now or t0 < now - 13 * 7 * 86400: return {'ok': False, 'message': '只能看最近 12 週'}
        p = self._wkr_dir() / f'{wid}.json'; MC = self.__dict__.setdefault('_wkr_mc', {}); ttl = 300 if wid == cur else 600
        def cached():
            if wid != cur:
                try: return json.loads(p.read_text(encoding='utf-8'))
                except Exception: pass
            x = MC.get(wid)
            return x[1] if x and now - x[0] < ttl else None
        d = cached()
        if d is not None and not (save and wid != cur and not p.exists()): return d
        lk = self.__dict__.setdefault('_wkr_lk', threading.Lock())
        with lk:
            d = cached()                                                    # 等鎖的時候別人可能已經算好了
            if d is None or (save and wid != cur and not p.exists()):
                d = self._wkr_build(wid)
                if len(MC) > 20: MC.clear()
                MC[wid] = (time.time(), d)
            if save and wid != cur and not p.exists() and not d.get('pend') and t1 < now:
                try:
                    p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp'); tp.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)
                    for q in sorted(self._wkr_dir().glob('*.json'), key=lambda q: q.name, reverse=True)[12:]: q.unlink()
                except Exception: pass
        return d

    def _wkr_list(self):
        now = time.time(); ids = [self._wkr_id(now - k * 7 * 86400) for k in range(0, 12)]
        have = {q.stem for q in self._wkr_dir().glob('*.json')} if self._wkr_dir().exists() else set()
        return {'ok': True, 'weeks': [{'w': w, 'from': datetime.fromtimestamp(self._wkr_range(w)[0]).strftime('%m/%d'), 'cur': i == 0, 'saved': w in have} for i, w in enumerate(ids)]}

    def _wkr_tick(self):
        """每分鐘 tick：週一早上 6 點以後，上週的報告還沒做就在背景做（程式那天沒開的話，之後開了也會補）."""
        if not self.cfg('x742.auto'): return                                    # V0.7.42.049 今天新增的自動背景工作先關（功能保留，按了照樣能用）
        now = datetime.now()
        if now.weekday() == 0 and now.hour < 6: return
        if self._busy_guard()[0]: return                                       # V0.7.42.041 電腦忙就晚點做
        wid = self._wkr_id(time.time() - 7 * 86400)
        if (self._wkr_dir() / f'{wid}.json').exists() or getattr(self, '_wkr_busy', False) or time.time() - float(getattr(self, '_wkr_try', 0) or 0) < 3600: return
        self._wkr_busy = True; self._wkr_try = time.time()
        def work():
            try: self._wkr_get(wid, save=True)                                  # 還有沒分析完的就先不存，1 小時後再試
            except Exception: pass
            finally: self._wkr_busy = False
        threading.Thread(target=work, name='TikLiveWeekly', daemon=True).start()

    def _lane_room(self):
        """Copy the next old FLV to the SSD only when at most 1 is already waiting there and the SSD has space."""
        try:
            if self.cfg('rec.catchup'): return False                            # V0.7.42.049 清倉模式：E 上的舊 FLV 先不拿回來轉（不急）
        except Exception: pass
        if not self._ssd_ok(): return False
        n = sum(1 for j in list(_flv_jobs().values()) if j.get('state') in ('ssd_wait', 'convert'))
        return n < 2

    def _lane_fetch(self, folder):
        """HDD -> SSD (one straight read), then convert there. The original FLVs stay on the HDD until the MP4 is safely back."""
        folder = Path(folder); key = str(folder)
        try: _HddLane.get().limit = float(self.cfg('rec.hdd_copy_limit'))
        except Exception: pass
        if str(folder) in self._active_rec_dirs(): self._flv_job(key, state='failed', msg='還在錄影中'); return
        flvs = [f for f in sorted(folder.glob('*.flv')) if f.stat().st_size > 0]
        if not flvs: self._flv_job(key, state='done', msg='已經沒有 FLV'); return
        ssd = self._ssd_root()
        if not ssd or not self._ssd_ok(sum(f.stat().st_size for f in flvs) * 2.2):
            self._flv_job(key, state='convert', msg='SSD 空間不夠，直接在 HDD 上轉')
            threading.Thread(target=self._video_finalize, args=(folder,), daemon=True).start(); return
        dst = ssd / folder.parent.name / folder.name
        shutil.rmtree(dst, ignore_errors=True); dst.mkdir(parents=True, exist_ok=True)
        lane = _HddLane.get(); total = sum(f.stat().st_size for f in flvs); done = 0; sizes = {}
        self._flv_job(key, state='copy_in', pct=0, msg='', bytes=total)
        try:
            mp = session_meta_path(folder)
            if mp.exists(): shutil.copy2(mp, dst / mp.name)
            for f in flvs:
                n = lane.copy(f, dst / f.name, f'{folder.name} → SSD'); sizes[f.name] = n; done += n
                self._flv_job(key, pct=round(done / max(1, total) * 100, 1))
            (dst / '_fetched.json').write_text(json.dumps({'origin': str(folder), 'files': sizes, 't': time.time()}, ensure_ascii=False), encoding='utf-8')
        except _HddLane.Cancelled:
            shutil.rmtree(dst, ignore_errors=True); _flv_jobs().pop(key, None)        # back in the list, nothing touched on the HDD
            try: self._experiment_status(f'已取消：{folder.name}（FLV 留在原處）')
            except Exception: pass
            return
        except Exception as ex:
            shutil.rmtree(dst, ignore_errors=True); self._flv_job(key, state='failed', msg=f'複製到 SSD 失敗：{ex}'); return
        self._flv_job(key, state='ssd_wait', pct=0, ssd=str(dst))
        threading.Thread(target=self._video_finalize, args=(dst,), daemon=True).start()

    def _lane_publish(self, folder):
        """SSD folder -> its place in the video library on the HDD (one straight write), then the SSD copy is removed."""
        folder = Path(folder)
        try: _HddLane.get().limit = float(self.cfg('rec.hdd_copy_limit'))
        except Exception: pass
        try:                                                                    # V1.1.07 搬硬碟最後切換那幾分鐘：先別搬進硬碟，等切好再搬（會搬到 R）
            if self._mig_load().get('phase') == 'final':
                threading.Timer(60, lambda f=str(folder): _HddLane.get().put('publish', f)).start(); return
        except Exception: pass
        if not folder.exists() or str(folder) in self._active_rec_dirs(): return
        if (folder / '_merge_work').exists() or any(folder.glob('*.part')): return        # still converting
        fe = self._fetched_info(folder); key = fe['origin'] if fe else str(folder)
        if self._is_ovf_path(folder) and (key in (self.__dict__.get('_ovf_busy') or set()) or any(folder.glob('*.copying')) or any(folder.glob('*.flv'))): return    # 還在分流進來，先不要動      # V0.7.42.045 分流：直接搬到分流資料夾（SSD → SSD，不經過 HDD）
        mp4s = sorted(folder.glob('*.mp4'))
        if fe and not mp4s:
            shutil.rmtree(folder, ignore_errors=True)
            if (_flv_jobs().get(key) or {}).get('cancel'): _flv_jobs().pop(key, None); return        # cancelled: back in the list
            self._flv_job(key, state='failed', msg='轉檔沒有成功，FLV 照樣留在 HDD 原處'); return
        if not fe and mp4s and self._pub_hold_try(folder): return              # V1.4.29 C 槽還沒用到 80%：先留在 C 槽（看、剪、給 3060 都快），滿了才搬
        if fe: dst = Path(fe['origin'])
        else:
            dst = self.video_root() / folder.parent.name / folder.name
            if dst.exists() and any(dst.iterdir()):                   # an older part of this live already sits there: keep both
                dst = dst.with_name(dst.name + '_ssd'); k = 2
                while dst.exists(): dst = dst.with_name(f'{folder.name}_ssd{k}'); k += 1
        lane = _HddLane.get(); src_meta = session_meta_path(folder)
        files = [f for f in folder.iterdir() if f.is_file() and f.name != '_fetched.json' and not f.name.endswith(('.part', '.copying'))]
        total = sum(f.stat().st_size for f in files); done = 0
        self._flv_job(key, state='copy_out', pct=0, msg='')
        try:
            dst.mkdir(parents=True, exist_ok=True)
            for f in sorted(files, key=lambda f: f.suffix.lower() == '.json'):          # the info file last: it points at the video
                name = f'{dst.name}.json' if f.resolve() == src_meta.resolve() else f.name
                t = dst / name
                if f.suffix.lower() == '.flv' and t.exists() and t.stat().st_size == f.stat().st_size: done += f.stat().st_size; continue
                done += lane.copy(f, t, f'{folder.name} → HDD')
                self._flv_job(key, pct=round(done / max(1, total) * 100, 1))
        except Exception as ex:
            self._flv_job(key, state='failed', msg=f'搬回 HDD 失敗（SSD 上的檔案保留，稍後重試）：{ex}')
            threading.Timer(600, lambda: _HddLane.get().put('publish', str(folder))).start(); return
        if fe and mp4s:                                   # only FLVs that really went into the MP4 (the converter removed their SSD copy)
            for n in (fe.get('files') or {}):
                if (folder / n).exists(): continue
                try: (dst / n).unlink()
                except Exception: pass
        shutil.rmtree(folder, ignore_errors=True)
        try:
            if folder.parent != self._ssd_dir() and not any(folder.parent.iterdir()): folder.parent.rmdir()
        except Exception: pass
        self._lib_invalidate()
        self._flv_job(key, state='done' if mp4s else 'failed', pct=100, msg='' if mp4s else '轉檔沒有成功，FLV 已搬到 HDD，可在「FLV 待處理」重試', where=str(dst))
        try: self._experiment_status(f'已搬到影片庫：{dst.name}' + ('' if mp4s else '（FLV，轉檔失敗）'))
        except Exception: pass
        if mp4s: self._lib_auto_publish_later(dst, 'video', 3000)

    def _lend_dirs(self):
        """借過（或救急用過）的緩衝資料夾清單；裡面還有東西就會繼續慢慢搬回 E. 10/21 救急用的 I 槽也在裡面."""
        c = self.__dict__.get('_lendd_c')
        if c and time.time() - c[0] < 60: return list(c[1])                    # 快取：影片庫掃描常常呼叫
        p = Path(PACKAGE_ROOT) / '_DB_SSD' / 'lend_dirs.json'
        try: L = json.loads(p.read_text(encoding='utf-8'))
        except Exception: L = ['I:\\TikLiveMonitor_Video2']
        L = [str(x) for x in L if x]; self.__dict__['_lendd_c'] = (time.time(), L); return list(L)

    def _lend_dirs_add(self, d):
        L = self._lend_dirs()
        if str(d) not in L: L.append(str(d))
        self.__dict__['_lendd_c'] = (time.time(), list(L))
        try:
            p = Path(PACKAGE_ROOT) / '_DB_SSD' / 'lend_dirs.json'; p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp')
            tp.write_text(json.dumps(L, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)
        except Exception: pass

    def _lend_info(self):
        """借用空間：C 槽是不是真的不夠（用真實的空間變化算）、哪幾顆硬碟可以借多少. 只讀，背景呼叫."""
        now = time.time(); H = self.__dict__.get('_dka_h')
        if H is None:
            try: H = json.loads((Path(PACKAGE_ROOT) / '_DB_SSD' / 'disk_all.json').read_text(encoding='utf-8'))
            except Exception: H = {}
            self._dka_h = H
        Cd = (Path(PACKAGE_ROOT).drive or 'C:').upper(); Ed = (Path(self.video_root()).drive or '').upper()
        try: dd = (Path(getattr(_core_module(), 'DATA_ROOT', '') or '').drive or '').upper()
        except Exception: dd = ''
        pf = _PerfInfo.get(); kinds = {}
        for x in list(pf.disks or []):
            for L_ in x.get('letters') or []: kinds[str(L_).upper()[:2]] = x.get('kind') or '?'
        hist = list(pf.hist)[-150:]
        sm = getattr(self, 'sysmon', None); ks = [(Path(str(k)).drive or str(k).rstrip('\\/')).upper() for k in list(((sm.data if sm else {}) or {}).get('disks') or {})]
        cur = str(self._ovf_set_dir() or ''); curd = (Path(cur).drive or '').upper() if cur else ''
        cand = []
        for L_ in ks:
            if L_ in (Cd, Ed, dd) or not L_: continue
            try: u = shutil.disk_usage(L_ + '\\')
            except Exception: continue
            sl = self._dka_slope(H.get(L_) or [], 72); per_day = (-sl * 24) if (sl is not None and sl < 0) else 0.0
            busy = [((h.get('busy') or {}).get(L_)) for h in hist]; busy = [b for b in busy if b is not None]; bavg = sum(busy) / len(busy) if busy else None
            reserve = max(0.15 * u.total, 100e9) + per_day * 14
            lend = max(0.0, u.free - reserve)
            note = '這顆在用（平均忙 %d%%）' % bavg if (bavg is not None and bavg > 40) else ''
            cand.append({'d': L_, 'kind': kinds.get(L_, '?'), 'free': u.free, 'total': u.total, 'per_day': round(per_day), 'busy': None if bavg is None else round(bavg),
                         'lend': int(lend), 'ok': lend >= 50e9 and not note, 'note': note, 'using': L_ == curd})
        cand.sort(key=lambda x: (not x['ok'], x['kind'] != 'SSD', -x['lend']))
        try: cu = shutil.disk_usage(Cd + '\\'); c_free = cu.free
        except Exception: c_free = None
        floor = float(self.cfg('rec.ssd_min_free') or 60) * 1e9
        sl = self._dka_slope(H.get(Cd) or [], 3); per_h = (-sl) if (sl is not None and sl < 0) else 0.0
        S = self._ovf_st(); pend = S.get('c_b'); q = _merge_queue(); nq = len(list(q.get('waiting') or []))
        hrs = ((c_free - floor) / per_h) if (c_free is not None and per_h > 1e9) else None
        need = c_free is not None and (c_free < floor * 1.5 or (hrs is not None and hrs < 6))
        Cn = Cd[:1] or 'C'                                                      # V1.5.62 真正的磁碟代號（以前字寫死成「C 槽」；4080 裝在 F 槽，看起來像 C 槽不夠）
        try: hp_ = bool(self._hlp_role())
        except Exception: hp_ = False
        why = []
        if hp_:                                                                 # V1.5.62 幫手版不錄影：這個提醒是給 24 小時錄影那台用的，這裡不跳
            need = False
            try: jd_ = (Path(str(self._hlp_jdir())).drive or Cd).upper(); jf_ = shutil.disk_usage(jd_ + '\\').free   # 幫手真正在意的是收檔那一顆
            except Exception: jd_ = Cd; jf_ = c_free
            if jf_ is not None: why.append(f'這台是幫手版、不錄影，用不到借用空間。收檔那一顆（{jd_[:1]} 槽）剩 {jf_ / 1e9:.0f} GB：抓 YouTube 要剩 20 GB 以上，收 1060 傳來的影片要剩 50 GB 以上')
        else:
            if c_free is not None: why.append(f'{Cn} 槽（錄影暫存）剩 {c_free / 1e9:.0f} GB，安全值 {floor / 1e9:.0f} GB')
            if per_h > 1e9: why.append(f'最近 3 小時 {Cn} 每小時少 {per_h / 1e9:.1f} GB' + (f'，照這樣約 {hrs:.1f} 小時後低於安全值' if hrs is not None and hrs > 0 else '，已經低於安全值'))
            if pend: why.append(f'{Cn} 上還有 {pend / 1e9:.0f} GB 等著轉檔／搬到 E（轉檔排隊 {nq} 部）')
            if need: why.append('低於安全值時新的錄影會直接寫到 E（HDD），E 一忙主程式會卡、轉檔也會更慢')
        sn = float(self.__dict__.get('_lend_snooze', 0) or 0)
        ld = self._ovf_dir(); ldl = ('' if ld is None else str(ld))
        return {'ok': True, 't': now, 'need': bool(need), 'snoozed': now < sn, 'snooze_until': sn, 'why': why, 'c_free': c_free, 'per_h': per_h, 'hrs': hrs, 'cd': Cn, 'helper': hp_,
                'cand': cand, 'using': cur, 'left_dir': ldl if not cur else '', 'left_b': S.get('i_b'), 'emg_show': bool(self.cfg('emg.show'))}

    def _lend_use(self, d):
        """借一顆硬碟當緩衝：<那顆>:\\TikLiveMonitor_Buffer（你按了才借）."""
        d = str(d or '').upper()[:2]
        if not re.fullmatch(r'[A-Z]:', d): return {'ok': False, 'message': '不認得的磁碟'}
        info = self._lend_info(); c = next((x for x in info['cand'] if x['d'] == d), None)
        if not c: return {'ok': False, 'message': f'{d} 不能借（是主程式／影片庫那顆，或找不到）'}
        p = f'{d}\\TikLiveMonitor_Buffer'
        r = self._cfg_set_one('rec.overflow_dir', p); self._lend_dirs_add(p); self._lend_auto = True
        self.__dict__['_ovf_c'] = None
        try: self._wd_log(f'借用空間：開始借 {d}（可借約 {c["lend"] / 1e9:.0f} GB）當緩衝 → {p}；原因：' + '；'.join(info['why']))
        except Exception: pass
        r['message'] = f'已開始借 {d} 當緩衝（{p}）；C 不緊了會自動歸還，裡面的會慢慢搬回 E'
        return r

    def _lend_stop(self):
        r = self._cfg_set_one('rec.overflow_dir', ''); self.__dict__['_ovf_c'] = None; self.__dict__['_lend_st_t'] = time.time()
        try: self._wd_log('借用空間：停止借用（裡面還有的會繼續轉好、搬回 E）')
        except Exception: pass
        r['message'] = '已停止借用；裡面還有的會繼續轉好、慢慢搬回 E'; return r

    def _lend_tick(self):
        """背景每分鐘：借著的時候，C 已經不緊 30 分鐘 → 自動停止借用（裡面的照樣慢慢搬回 E）；需要借的時候在主程式狀態列提醒."""
        try: _side_module('lendauto').tick(self)                                # V1.6.66 C 槽快滿自動借 D 槽
        except Exception: pass
        try: _side_module('sidehdd').tick(self)                                 # 🗄 零碎檔案慢慢搬到另一顆硬碟（沒選就不動）
        except Exception: pass
        try:
            if time.time() - float(self.__dict__.get('_lend_note_t', 0) or 0) > 600:
                I_ = self._lend_info(); self._lend_note_t = time.time()
                if I_['need'] and not I_['snoozed'] and not I_['using']:
                    ok_ = [x['d'] for x in I_['cand'] if x['ok']]
                    msg = f"⚠ {I_.get('cd') or 'C'} 槽空間不夠：" + '；'.join(I_['why'][:2]) + ('。建議借 ' + '、'.join(ok_) + '（到「緊急處理」或手機／網頁版決定）' if ok_ else '')
                    self._ui_call.emit(lambda m=msg: self.statusBar().showMessage(m, 120000))
                    self._wd_log('借用空間：' + msg)
        except Exception: pass
        if not self._ovf_set_dir(): self.__dict__.pop('_lend_ok_since', None); return
        try:
            cf = shutil.disk_usage((Path(PACKAGE_ROOT).drive or 'C:') + '\\').free; floor = float(self.cfg('rec.ssd_min_free') or 60) * 1e9
        except Exception: return
        if cf > floor * 2.5:
            t0 = self.__dict__.setdefault('_lend_ok_since', time.time())
            if time.time() - t0 > 1800: self._lend_stop(); self.__dict__.pop('_lend_ok_since', None); self.__dict__['_lend_st_t'] = 0
        else: self.__dict__.pop('_lend_ok_since', None)

    def _lane_encoder(self, ff, folder):
        """V0.8.07 C 那條、I 那條各自的壓縮方式（rec.enc_c／rec.enc_i：auto／gpu／cpu）. gpu 但顯示卡不能用 → 照自動."""
        try: pref = str(self.cfg('rec.enc_i' if _merge_lane(folder) == 'I' else 'rec.enc_c') or 'auto')
        except Exception: pref = 'auto'
        if pref == 'cpu': return 'libx264'
        e = self._video_encoder(ff)
        if pref == 'gpu' and e != 'h264_nvenc':
            try:
                C_ = getattr(QApplication.instance(), '_tlm_enc_ok', None) or {}
                if C_.get('h264_nvenc') or C_.get('nvenc_alt'): return 'h264_nvenc'
            except Exception: pass
        return e

    def _host_gift(self, u):
        """TK_V1.0.61 主播總覽的禮物區（只讀、背景、分開載入）：最近 8 週每週鑽石、60 天前 10 位送禮者. 只查這位 60 天內的場次（用 session_id 索引）."""
        u = str(u or '').strip().lstrip('@'); now = time.time()
        S = [x for x in self._web_sessions(n=100000, u=u) if x.get('ts') and now - x['ts'] < 60 * 86400]
        if not S: return {'ok': True, 'wk': [], 'top': [], 'tot': 0}
        ids = [int(x['id']) for x in S]; ts = {int(x['id']): float(x['ts']) for x in S}
        mon = (datetime.now() - timedelta(days=datetime.now().weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
        W8 = [0] * 8; G = {}
        for i in range(0, len(ids), 400):
            part = ids[i:i + 400]
            for sid, dia in self._web_db(f'SELECT session_id, COALESCE(SUM(diamonds),0) FROM gifts WHERE session_id IN ({",".join("?" * len(part))}) GROUP BY session_id', tuple(part)):
                k_ = int((mon.timestamp() + 7 * 86400 - ts.get(int(sid), 0)) // (7 * 86400))
                if 0 <= k_ < 8: W8[7 - k_] += int(dia or 0)
            for gu, nk, dia, n_ in self._web_db(f'SELECT username, MAX(nickname), COALESCE(SUM(diamonds),0), COUNT(DISTINCT session_id) FROM gifts WHERE session_id IN ({",".join("?" * len(part))}) GROUP BY username', tuple(part)):
                g_ = G.setdefault(str(gu or ''), [str(nk or gu or ''), 0, 0]); g_[1] += int(dia or 0); g_[2] += int(n_ or 0)
        top = sorted(([k, v[0], v[1], v[2]] for k, v in G.items() if k), key=lambda z: -z[2])[:10]
        wk = [{'d': (mon - timedelta(weeks=7 - i)).strftime('%m/%d'), 'v': W8[i]} for i in range(8)]
        return {'ok': True, 'wk': wk, 'top': top, 'tot': sum(v[1] for v in G.values()), 'n': len(G)}

    def _host_info(self, u):
        """TK_V1.0.42 一位主播的總覽（只讀，背景算）：60 天開播時段熱圖（星期×小時）、14／60 天場數與時數、錄到幾成、保存等級分布、最近 8 場、手機錄屏、YouTube."""
        u = str(u or '').strip().lstrip('@')
        if not u:                                                               # TK_V1.0.66 沒指定 → 給主播清單讓你選
            try: UL = self._phr_users()
            except Exception: UL = []
            pri = set(getattr(self, 'priority_streamers', ()) or ()); es = dict(getattr(self, 'engine_status', {}) or {})
            def pfq_(u_):                                                       # V1.3.09 選主播時也能用主播資料找（「巨蟹座」「台中」）
                try: return ' · '.join(str(x[1]) for x in self._pf_quick(u_))
                except Exception: return ''
            return {'ok': True, 'pick': [[str(r[0]), str(r[1]), es.get(r[0]) == 'LIVE', r[0] in pri, pfq_(str(r[0]))] for r in UL][:300]}
        S = self._web_sessions(n=100000, u=u); now = time.time()
        S60 = [x for x in S if x.get('ts') and now - x['ts'] < 60 * 86400 and int(x['id']) < 9000000]; S14 = [x for x in S60 if now - x['ts'] < 14 * 86400]
        hm = [[0] * 24 for _ in range(7)]
        for x in S60:
            t0 = float(x['ts']); secs = max(60, int(x.get('secs') or 0)); t = t0
            while t < t0 + secs and t < t0 + 12 * 3600:                         # 每個在播的小時 +1（最多算 12 小時）
                d_ = datetime.fromtimestamp(t); hm[d_.weekday()][d_.hour] += 1; t = (d_.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)).timestamp()
        P = [x['pct'] for x in S14 if x.get('pct') is not None]
        cal = {}                                                                # TK_V1.0.68 最近 5 週每天播了幾小時
        for x in S60:
            k_ = datetime.fromtimestamp(float(x['ts'])).strftime('%Y-%m-%d'); cal[k_] = round(cal.get(k_, 0) + int(x.get('secs') or 0) / 3600, 1)
        st_ = [[0] * 24 for _ in range(7)]                                      # TK_V1.0.48 開播時間（只算開始那一刻）→ 接下來最可能什麼時候開播
        for x in S60: d_ = datetime.fromtimestamp(float(x['ts'])); st_[d_.weekday()][d_.hour] += 1
        nxt = None; n0 = datetime.now().replace(minute=0, second=0, microsecond=0)
        for k_ in range(1, 7 * 24 + 1):
            d_ = n0 + timedelta(hours=k_); c_ = st_[d_.weekday()][d_.hour]
            if c_ >= 2: nxt = {'t': d_.timestamp(), 'n': c_, 'weeks': max(1, len({datetime.fromtimestamp(float(x['ts'])).isocalendar()[:2] for x in S60}))}; break
        top = sorted(((st_[d][h], d, h) for d in range(7) for h in range(24) if st_[d][h] >= 2), reverse=True)[:3]
        lv = {}
        for x in S:
            k_ = 'none' if x.get('lv') is None else str(x['lv']); lv[k_] = lv.get(k_, 0) + 1
        try: ph = sum(1 for it in self._phr_db()['items'].values() if str(it.get('u') or '').lower() == u.lower())
        except Exception: ph = 0
        sids = {int(x['id']) for x in S}; yt = {}
        try:
            for it in self._yt_q()['items']:
                if int(it.get('sid') or 0) in sids: k_ = str(it.get('state') or ''); yt[k_] = yt.get(k_, 0) + 1
        except Exception: pass
        gb = round(sum(int(x.get('mp4') or 0) for x in S) / 1e9, 1)
        NT = []                                                                 # TK_V1.0.62 這位的場次筆記（最新 10 則）
        try:
            al_ = self._snote_all() or {}; lab_ = {int(x['id']): x for x in S}
            for k_, v_ in al_.items():
                if str(k_).isdigit() and int(k_) in lab_ and str((v_ or {}).get('text') or '').strip():
                    x_ = lab_[int(k_)]; NT.append({'id': int(k_), 'lab': self._sid_label(int(k_)), 'start': x_.get('start'), 'ts': x_.get('ts') or 0, 'tx': str(v_['text'])[:200]})
            NT.sort(key=lambda z: -float(z['ts'] or 0)); NT = NT[:10]
        except Exception: NT = []
        last = [{k: x.get(k) for k in ('id', 'start', 'dur', 'pct', 'lv', 'live', 'mp4', 'diamonds', 'pn')} | {'lab': self._sid_label(x['id'])} for x in S[:8]]
        live = any(x.get('live') for x in S[:3])
        return {'ok': True, 'u': u, 'name': self.streamer_names.get(u, u), 'pri': u in (getattr(self, 'priority_streamers', ()) or ()), 'live': live, 'mon': u in (self.streamer_names or {}),
                'cal': cal, 'notes': NT, 'n_all': len(S), 'n14': len(S14), 'h14': round(sum(int(x.get('secs') or 0) for x in S14) / 3600, 1), 'n60': len(S60), 'h60': round(sum(int(x.get('secs') or 0) for x in S60) / 3600, 1),
                'pct14': round(sum(P) / len(P)) if P else None, 'hm': hm, 'next': nxt, 'top': [[d, h, n] for n, d, h in top], 'lv': lv, 'phone': ph, 'yt': yt, 'gb': gb, 'last': last}

    def _hlp_cfg_set(self, d):
        if isinstance(d.get('h2'), dict): return _side_module('hlp2').cfg_set(self, d['h2'])   # V1.5.46 🤝🤝 第二台幫手（4080）
        c = dict(self._hlp_cfg())
        for k in ('url', 'mac', 'bcast', 'stage'):
            if k in d: c[k] = str(d.get(k) or '').strip()[:300]
        if str(d.get('hpw') or '') != '': c['pw'] = str(d.get('hpw'))[:200]      # 幫手那台的網頁密碼（欄位叫 hpw：pw 是這台自己的網頁密碼）
        if d.get('clear_pw'): c.pop('pw', None)
        for k in ('stt', 'jh'):
            if k in d: c[k] = bool(d.get(k))
        if 'pre' in d:
            try: c['pre'] = max(1, min(8, int(d.get('pre'))))
            except Exception: pass
        if c.get('mac') and not re.fullmatch(r'(?:[0-9A-Fa-f]{2}[:\-]?){5}[0-9A-Fa-f]{2}', c['mac']): return {'ok': False, 'message': '網卡實體位址（MAC）格式不對，例如 1C-87-2C-AB-CD-EF'}
        try:
            p = self._hlp_path(); p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp'); tp.write_text(json.dumps(c, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)
        except Exception as ex: return {'ok': False, 'message': f'存檔失敗：{ex}'}
        self.__dict__['_hlp_c'] = c; self.__dict__.pop('_hlp_pc', None)
        return {'ok': True, 'message': '存好了'}

    def _hlp_role(self):
        r = self.__dict__.get('_hlp_rl_v')
        if r is None:
            try: r = str(json.loads((Path(PACKAGE_ROOT) / '_DB_SSD' / 'helper_role.json').read_text(encoding='utf-8')).get('role') or '')
            except Exception: r = ''
            self.__dict__['_hlp_rl_v'] = r
        return r == 'helper'

    def _hlp_role_set(self, on):
        on = bool(on)
        if on and len(getattr(self, 'engines', {}) or {}) > 0: return {'ok': False, 'message': '這台正在監控主播：幫手版只給「另一台、沒有監控」的電腦用（不然會分不清是哪台在錄）'}
        try:
            p = Path(PACKAGE_ROOT) / '_DB_SSD' / 'helper_role.json'; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps({'role': 'helper' if on else '', 't': round(time.time())}), encoding='utf-8')
        except Exception as ex: return {'ok': False, 'message': f'存檔失敗：{ex}'}
        self.__dict__['_hlp_rl_v'] = 'helper' if on else ''; self.__dict__.pop('_wph_c', None)
        try: self._ui_call.emit(lambda: self.setWindowTitle(f"TikLive Monitor V{APP_VERSION}　·　{self.pc_role_name()}"))
        except Exception: pass
        try: self._ui_call.emit(self._hlp_role_ui)
        except Exception: pass
        return {'ok': True, 'message': '這台改成🤝 幫手版：不監控、畫面精簡' if on else '這台改回一般版'}

    def _hlp_nm(self):
        """V1.5.47 這台幫手叫什麼：看自己的顯示卡（RTX 3060 → 3060、RTX 4080 Laptop → 4080）；問不到就用電腦名稱. 每台自己認，不用設定."""
        n = self.__dict__.get('_hlp_nm_w')
        if n: return n
        n = _side_module('gpus').host()                                         # V1.6.42 認得的電腦名稱最準：加了別張卡還是同一台（12/28 1080 裝進 3060 那台，被當成新的一台「1080」）
        if n: self.__dict__['_hlp_nm_w'] = n; return n
        try: g = ' '.join(str(r[0]) for r in (_nvml_rows() or []))
        except Exception: g = ''
        try: g += ' ' + ' '.join(str(q.get('name') or '') for q in ((getattr(self, 'sysmon', None).data or {}).get('gpus') or []))      # 全部的卡都看，不是只看第一張
        except Exception: pass
        L_ = re.findall(r'(?:RTX|GTX)\s*(\d{4})', g, re.I); n_ = next((x for x in L_ if x in ('1060', '3060', '4080')), L_[0] if L_ else '')   # V1.5.60 一台裝兩張卡（3060 之後可能加 1080 Ti）：先認這三台的代號，3060 不會變成「1080」
        if n_ in ('1060', '3060', '4080'): self.__dict__['_hlp_nm_w'] = n_      # 不認得的不要記住，下次再認一次
        if n_: return n_
        import socket as _sk
        return re.sub(r'[^0-9A-Za-z_\-]+', '', _sk.gethostname())[:24] or '這台'

    def _hlp_role_ui(self):
        """主執行緒：幫手版 → 開一個小視窗只顯示「幫手在做什麼」，大視窗藏起來；按「完整畫面」才打開原本的."""
        dlg = self.__dict__.get('_hlp_dlg')
        if not self._hlp_role():
            try: self._hlp_icon(False); QApplication.instance().setQuitOnLastWindowClosed(True)
            except Exception: pass
            if dlg is not None:
                try: dlg.close()
                except Exception: pass
                self.__dict__['_hlp_dlg'] = None
            return
        try: QApplication.instance().setQuitOnLastWindowClosed(False)           # V1.4.03 小視窗關掉＝縮到系統匣，程式繼續在背景幫忙
        except Exception: pass
        try: self._hlp_icon(True)
        except Exception: pass
        if dlg is not None:
            try: dlg.show(); dlg.raise_(); dlg.activateWindow(); return
            except Exception: pass
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton, QHBoxLayout, QCheckBox
        dlg = QDialog(None); NM_ = self._hlp_nm(); dlg.setWindowTitle(f'🤝 TikLive 幫手版（{NM_}）'); dlg.resize(520, 420)        # V1.4.03 簡單畫面：1060 在做什麼、排隊多少、這台在做什麼、分擔的勾
        v = QVBoxLayout(dlg); t = QLabel('🤝 這台是幫手電腦（不監控主播）'); t.setStyleSheet('font-size:20px;font-weight:700'); v.addWidget(t)
        lb = QLabel('讀取中…'); lb.setWordWrap(True); lb.setStyleSheet('font-size:16px;line-height:1.6'); v.addWidget(lb, 1)
        c1 = QCheckBox(f'{NM_} 分擔轉字幕（從 1060 的排隊抓過來轉）'); c2 = QCheckBox(f'{NM_} 分擔精華看動作（影片傳過來看，剪片還是在 1060）')
        for cb in (c1, c2): cb.setStyleSheet('font-size:16px'); v.addWidget(cb)
        cl = QLabel(''); cl.setStyleSheet('font-size:15px'); cl.setWordWrap(True); v.addWidget(cl)   # V1.5.56 上限拉桿拿掉了：同一個位置換成 🚦（公版，只能看）；要調整到 1060 的調度 App
        cs = QPushButton('🚦 效能調度（只能看）'); cs.setToolTip('打開公版畫面：三台電腦、每套軟體現在在做什麼。要調整：到 1060 的調度 App'); v.addWidget(cs)
        def cap_txt(*_a):
            try:                                                                # 只看記憶體裡的東西（這裡是畫面執行緒，不能去問顯示卡溫度那種慢的）
                c_ = int(cs.property('cap0') or 100); z_ = _side_module('sched').cap(self)
                if z_: cl.setText(f'TikLive 現在最多用到：{z_[0]}%（{z_[1]}）')
                else: cl.setText('TikLive 現在最多用到：' + ('不限制（全速）' if c_ >= 100 else f'{c_}%（以前拉桿設的；要調整到 1060 的調度 App）'))
            except Exception: pass
        def sched_open():
            try:
                u_ = ((_side_module('sched').info(self) or {}).get('view') or [''])[0]
                if not u_: msg.setText('還沒連上 1060 的調度中心（1060 的 TikLive 開著、而且有把這台設成幫手，15 秒內會連上）'); return
                from PySide6.QtGui import QDesktopServices
                QDesktopServices.openUrl(QUrl(u_))
            except Exception as ex: msg.setText(f'打不開：{ex}')
        cs.setProperty('cap0', int(self._hlp_cap())); cs.clicked.connect(sched_open); cap_txt()
        msg = QLabel(''); msg.setStyleSheet('font-size:14px;opacity:.8'); msg.setWordWrap(True); msg.setTextInteractionFlags(Qt.TextSelectableByMouse); v.addWidget(msg)
        hb = QHBoxLayout(); b1 = QPushButton('完整畫面'); b4 = QPushButton('📊 儀表板'); b3 = QPushButton('📱 加到手機'); b2 = QPushButton('改回一般版'); hb.addWidget(b1); hb.addWidget(b4); hb.addWidget(b3); hb.addStretch(); hb.addWidget(b2); v.addLayout(hb)
        def dash():                                                             # V1.4.13 瀏覽器開這台的網頁（幫手版一打開就是兩欄狀態＋儀表板）
            try:
                from PySide6.QtGui import QDesktopServices
                QDesktopServices.openUrl(QUrl(self.phone_url()))
            except Exception as ex: msg.setText(f'打不開瀏覽器：{ex}')
        b4.clicked.connect(dash)
        def phone():                                                            # V1.4.07 手機網址（Tailscale，出門也連得到）複製起來 → 手機瀏覽器打開 → 加到主畫面
            try: u = self.tailscale_url() or self.phone_url()
            except Exception: u = ''
            if not u: msg.setText('找不到這台的網址（Tailscale 沒開？）'); return
            try: QApplication.clipboard().setText(u)
            except Exception: pass
            msg.setText(f'已複製：{u}\n用 LINE 傳給自己 → 手機瀏覽器打開 → 選單「加到主畫面」，就會多一個「{self._hlp_nm()} 幫手」。' + ('' if u.startswith('http://100.') or u.startswith('https://') else '\n⚠ 這是家裡區網的網址，出門連不到；開 Tailscale 後再按一次就會換成 100 開頭的。'))
        b3.clicked.connect(phone)
        def full():
            self.__dict__['_hlp_full'] = True
            try: dlg.hide(); self.showNormal(); self.raise_(); self.activateWindow()
            except Exception: pass
        b1.clicked.connect(full); b2.clicked.connect(lambda: self._hlp_role_set(False))
        try: dlg.setWindowIcon(self.windowIcon())
        except Exception: pass
        def _fin(*_a):
            try:
                if self._tray and not self.__dict__.get('_hlp_tip'): self.__dict__['_hlp_tip'] = True; self._tray.showMessage('TikLive 幫手版', '還在背景幫忙。點右下角系統匣的圖示就能再打開。', QSystemTrayIcon.Information, 3500)
            except Exception: pass
        dlg.finished.connect(_fin)
        busy = {'x': False}
        def tog(k, on):
            if busy['x']: return
            r = self._hlp_want_set({k: bool(on)}); msg.setText(str(r.get('message') or ''))
        c1.toggled.connect(lambda on: tog('stt', on)); c2.toggled.connect(lambda on: tog('jh', on))
        def upd():
            try:
                lines, P = self._hlp_light_lines(); lb.setText('\n'.join(lines))
                busy['x'] = True
                try:
                    for cb, k in ((c1, 'h_stt'), (c2, 'h_jh')):
                        cb.setEnabled(bool(P.get('rx')))
                        if k in P and cb.isChecked() != bool(P.get(k)): cb.setChecked(bool(P.get(k)))
                finally: busy['x'] = False
            except Exception as ex: lb.setText(f'讀不到狀態：{ex}')
        tm = QTimer(dlg); tm.timeout.connect(upd); tm.timeout.connect(cap_txt); tm.start(3000); upd()
        self.__dict__['_hlp_dlg'] = dlg; dlg.show()
        try: self.hide()
        except Exception: pass

    def _hlp_icon(self, on):
        """V1.4.03 幫手版的圖示改藍色（綠色的地方換成藍色），一眼分得出哪台；改回一般版就換回來."""
        from PySide6.QtGui import QImage
        orig = self.__dict__.get('_hlp_ico0')
        if orig is None: orig = self.__dict__['_hlp_ico0'] = QIcon(self.windowIcon())
        if not on:
            ic = self.__dict__.get('_main_ico')
            if ic is None: ic = self.__dict__['_main_ico'] = self._main_icon_make(orig)
        else:
            ic = self.__dict__.get('_hlp_icoB')
            if ic is None:
                sz = max([q.width() for q in orig.availableSizes()] or [256]); im = orig.pixmap(min(256, sz), min(256, sz)).toImage().convertToFormat(QImage.Format_ARGB32)
                for y in range(im.height()):
                    for x in range(im.width()):
                        c = im.pixelColor(x, y)
                        if c.alpha() and c.green() > c.red() + 20 and c.green() > c.blue() + 10:
                            g, b = c.green(), c.blue(); c.setGreen(min(255, int(b * 0.9 + 60))); c.setBlue(g); c.setRed(int(c.red() * 0.6)); im.setPixelColor(x, y, c)
                ic = self.__dict__['_hlp_icoB'] = self._main_icon_make(QIcon(QPixmap.fromImage(im)))
        self.setWindowIcon(ic)
        try: QApplication.instance().setWindowIcon(ic)
        except Exception: pass
        try:
            if self._tray: self._tray.setIcon(ic); self._tray.setToolTip(f"TikLive {f'幫手版（{self._hlp_nm()}）' if on else 'Monitor'} V{APP_VERSION}")
        except Exception: pass

    def _hlp_qt_open(self):
        """V1.3.101 主程式左下「🤝 幫手電腦」：設成幫手版／改回、打開網頁的完整設定（使用者 12/10：主程式找不到幫手電腦）."""
        from PySide6.QtGui import QDesktopServices
        hp = self._hlp_role(); n = len(getattr(self, 'engines', {}) or {})
        try: k = self._kvm_pub()
        except Exception: k = {}
        txt = (('這台現在是 <b>🤝 幫手版</b>（不監控主播、畫面精簡）。' if hp else '這台現在是<b>一般版</b>（24 小時錄影那台就是這個）。') +
               f"<br>🖱 無邊界滑鼠：{'已接上 ' + str(k.get('peer') or '') if k.get('conn') else (k.get('why') or ('等對方連線' if k.get('alive') else '沒在跑'))}" +
               '<br><br>喚醒、分擔轉字幕、填對方網址和密碼：按「打開完整設定」（瀏覽器開這台的網頁版 → 工具 → 🤝 幫手電腦）。')
        box = QMessageBox(self); box.setWindowTitle('🤝 幫手電腦'); box.setTextFormat(Qt.RichText); box.setText(txt)
        b_role = box.addButton('改回一般版' if hp else '把這台設成 🤝 幫手版（3060、4080 這種來幫忙的電腦按這個）', QMessageBox.AcceptRole)
        b_web = box.addButton('打開完整設定', QMessageBox.ActionRole); box.addButton('關閉', QMessageBox.RejectRole)
        if not hp and n: b_role.setEnabled(False); b_role.setToolTip('這台正在監控主播：幫手版只給另一台、沒有監控的電腦用')
        box.exec(); c = box.clickedButton()
        if c is b_web:
            try: QDesktopServices.openUrl(QUrl(self.phone_url() + '#tool/hlp'))
            except Exception as ex: self.statusBar().showMessage(f'打不開瀏覽器：{ex}', 8000)
        elif c is b_role:
            if not hp and QMessageBox.question(self, '🤝 幫手版', '把這台設成幫手版？\n\n不會監控主播、不能加主播，畫面只顯示它在幫忙做什麼。\n（24 小時錄影那台不要按這個）') != QMessageBox.Yes: return
            r = self._hlp_role_set(not hp)
            self.statusBar().showMessage(str(r.get('message') or ''), 10000)
            if not r.get('ok'): QMessageBox.warning(self, '🤝 幫手版', str(r.get('message') or '沒有成功'))

    def _hlp_live(self):
        """V1.3.95 精簡畫面：幫手電腦現在在幹嘛（這台去問它）＋這台交給它的進度."""
        c = self._hlp_cfg(); S = self.__dict__.get('_hlp_s') or {}
        if not self._hlp_base(): return {'ok': True, 'set': False}
        r = self._hlp_ping(fresh=True)
        try: st = _stt_state(); q = len(st.get('bq2') or []) + len(st.get('mq2') or []); back = int(st.get('back_n') or 0)
        except Exception: q = back = 0
        return {'ok': True, 'h2': _side_module('hlp2').pub(self), 'set': True, 'on': bool(c.get('stt')), 'awake': bool(r), 'info': r, 'cur': S.get('cur', ''), 'done': S.get('done', 0), 'fail': S.get('fail', 0), 'audio': S.get('audio', 0), 'sec': S.get('sec', 0),
                'last_err': S.get('last_err', ''), 'warn': S.get('warn', ''), 'woke': S.get('woke'), 'q': q, 'back': back}

    def _hlp_cfg_pub(self):
        c = self._hlp_cfg(); S = self.__dict__.setdefault('_hlp_s', {})
        try: self._tailscale_refresh()                                          # V1.5.48 幫手頁直接給 Tailscale 網址（換地方也連得到）
        except Exception: pass
        try: ts_ = self.tailscale_url()
        except Exception: ts_ = ''
        return {'ok': True, 'ts': ts_, 'h2': _side_module('hlp2').pub(self), 'url': c.get('url', ''), 'mac': c.get('mac', ''), 'bcast': c.get('bcast', ''), 'has_pw': bool(c.get('pw')), 'stt': bool(c.get('stt')), 'jh': c.get('jh', True) is not False, 'stage': c.get('stage', ''), 'stage_ok': bool(c.get('stage')) and self._hlp_jdir().name == 'TikLive_helper_jobs',
                'stat': {k: S.get(k) for k in ('done', 'fail', 'last', 'last_ok', 'last_err', 'woke', 'cur', 'sec', 'audio', 'jh_done', 'jh_fail', 'jh_gb', 'warn')}, 'me': self._hlp_info()}

    def _hlp_base(self):
        u = str(self._hlp_cfg().get('url') or '').strip()
        if not u: return ''
        if not re.match(r'https?://', u): u = 'http://' + u
        u = u.split('#')[0].split('?')[0].rstrip('/')
        for suf in ('/pc', '/api/pc', '/api'):
            if u.endswith(suf): u = u[:-len(suf)]
        return u

    def _hlp_http(self, path, data, raw, timeout):
        import urllib.request
        b = self._hlp_base()
        if not b: raise RuntimeError('還沒設定幫手電腦的網址')
        if _side_module('sched').labhold(self) and str(path).split('?')[0] in ('helper/up', 'helper/start', 'helper/aiurl'): raise RuntimeError('3060 現在讓給唱歌實驗室')   # V1.5.28
        if data is not None and str(path) in ('helper/start', 'helper/aiyt', 'helper/aiurl'):   # V1.5.67 🚦 最後一道：效能調度按了「先停」的功能，這裡不送（各條線自己開始前也會看；更新前就在跑的舊線靠這裡）
            S_ = _side_module('sched'); k_ = str(data.get('kind') or 'stt') if str(path) == 'helper/start' else 'pre' if data.get('pre') else 'aiurl'; w_ = S_.off(self, S_.KIND[k_]) if k_ in S_.KIND else ''
            if w_: raise RuntimeError(w_)
        h = {'X-Pw': str(self._hlp_cfg().get('pw') or '')}
        if h['X-Pw']: h['X-TLM-PW'] = h['X-Pw']                                 # V1.4.21 幫手設了網頁密碼、網址沒帶代碼時：讀資料（GET）也要帶密碼，不然 401
        if raw is not None: body = raw; h['Content-Type'] = 'application/octet-stream'
        elif data is not None:
            d = dict(data); d['pw'] = h['X-Pw']
            if str(path) == 'helper/peer' and not d.get('sched'):               # V1.5.58 🚦 告訴幫手中央在哪：放在這裡才一定送得到（那個 15 秒一次的迴圈是開程式時的舊版本，熱更新換不到它；V1.5.52 加在迴圈裡的那行，沒重開的 1060 從來沒跑過 → 幫手一直「沒有回報」）
                try: d['sched'] = _side_module('sched').push(self)
                except Exception: pass
            if str(path) == 'helper/peer':                                      # V1.5.63 這台幫手的 YouTube 在休息：叫它先不要睡（睡著了休息完就叫不動它）
                try: d['aw'] = _side_module('hlp2').aw_hint(self)
                except Exception: pass
            body = json.dumps(d).encode('utf-8'); h['Content-Type'] = 'application/json'
        else: body = None
        rq = urllib.request.Request(b + '/api/pc/' + path, data=body, headers=h, method='POST' if body is not None else 'GET')
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}))                   # 區網直連，不走代理
        t0_ = time.time()
        with op.open(rq, timeout=timeout) as r: out = json.loads(r.read().decode('utf-8', 'replace') or '{}')
        if str(path) == 'helper/peer':                                          # V1.5.58 🚦 幫手順便說它連上中央了沒（沒連上的原因會顯示在調度 App、寫進 LOG）
            try: _side_module('sched').cli_seen(self, out.get('sc') if isinstance(out, dict) else None)
            except Exception: pass
        if raw is not None and len(raw) > (1 << 20):                            # V1.4.22 滑鼠在 3060 那邊：傳檔放慢到 10 MB/s（大檔塞滿網路，滑鼠會卡、還會被彈回來）
            try:
                if self._kvm_state().get('mode') in ('remote', 'controlled'):  # V1.4.27 不管是哪台在控制哪台（你的鍵盤在 3060 → 1060 這邊是「被控制」）
                    w_ = len(raw) / 10e6 - (time.time() - t0_)
                    if w_ > 0: time.sleep(min(4.0, w_))
            except Exception: pass
        return out

    def _hlp_err_text(self, ex):
        """V1.4.28 連幫手的錯誤翻成看得懂的話（401 → 密碼不對…）."""
        t = str(ex)
        if '401' in t: return '幫手電腦的網頁密碼不對（3060 改過密碼？在這裡重新填一次）'
        if '403' in t: return '幫手電腦不讓連（網址後面的代碼不對？重新複製 3060 的外網網址）'
        if '404' in t: return '網址不對（重新複製 3060 的外網網址）'
        if 'timed out' in t or 'timeout' in t.lower(): return '等太久沒回應（3060 睡著或關機？）'
        if 'refused' in t.lower() or '10061' in t: return '3060 沒開 TikLive 幫手版'
        if 'getaddrinfo' in t or 'Name or service' in t or '11001' in t: return '找不到 3060（Tailscale 沒開？）'
        return re.sub(r"'[^']*[\\/][^']*'", '…', t)[:120]                       # V1.6.29 檔案路徑不寫進紀錄

    def _hlp_ping(self, fresh):
        """幫手電腦在不在、能不能轉字幕（30 秒快取）. 回 info dict 或 None."""
        c = self.__dict__.get('_hlp_pc')
        if not fresh and _side_module('sched').labhold(self): self.__dict__.setdefault('_hlp_s', {})['last_err'] = '3060 現在讓給唱歌實驗室'; return None   # V1.5.28 🎤 實驗室在用：當作 3060 不在
        if c and not fresh and time.time() - c[0] < 30: return c[1]
        t0_ = time.time()
        try: r = self._hlp_http('helper/info', timeout=5)
        except Exception as ex: r = None; self.__dict__.setdefault('_hlp_s', {})['last_err'] = self._hlp_err_text(ex)
        try:                                                                    # V1.4.28 兩台版本不一樣／時間差太多 → 提醒
            S_ = self.__dict__.setdefault('_hlp_s', {}); w_ = []
            if r and r.get('ver') and str(r.get('ver')) != APP_VERSION: w_.append(f"3060 是 V{r.get('ver')}、這台是 V{APP_VERSION}（等它自己更新，或在 3060 按「☁ 更新」）")
            if r and r.get('now'):
                sk_ = float(r['now']) - (t0_ + time.time()) / 2
                if abs(sk_) > 60: w_.append(f"兩台電腦的時間差 {abs(sk_) / 60:.0f} 分鐘（Windows 設定 → 時間與語言 → 立即同步）")
            if r is not None: S_['warn'] = '；'.join(w_)
        except Exception: pass
        if r is not None and not r.get('ok'): self.__dict__.setdefault('_hlp_s', {})['last_err'] = str(r.get('message') or '')[:120]; r = None
        self.__dict__['_hlp_pc'] = (time.time(), r)
        if r: self.__dict__.setdefault('_hlp_s', {})['last_ok'] = round(time.time())
        return r

    def _hlp_wake(self):
        """送網路喚醒封包（magic packet：6 個 FF＋MAC 重複 16 次，UDP 9 和 7 埠廣播）."""
        import socket as _sk
        mac = re.sub(r'[^0-9A-Fa-f]', '', str(self._hlp_cfg().get('mac') or ''))
        if len(mac) != 12: return {'ok': False, 'message': '還沒填幫手電腦的網卡實體位址（MAC）'}
        pkt = b'\xff' * 6 + bytes.fromhex(mac) * 16; sent = 0
        for bc in [x for x in (str(self._hlp_cfg().get('bcast') or '').strip(), '255.255.255.255') if x]:
            for port in (9, 7):
                try:
                    s = _sk.socket(_sk.AF_INET, _sk.SOCK_DGRAM); s.setsockopt(_sk.SOL_SOCKET, _sk.SO_BROADCAST, 1); s.sendto(pkt, (bc, port)); s.close(); sent += 1
                except Exception: pass
        S = self.__dict__.setdefault('_hlp_s', {}); S['woke'] = round(time.time()); self.__dict__.pop('_hlp_pc', None)
        try: self._wd_log(f'🤝 送出喚醒封包給幫手電腦（{sent} 個）')
        except Exception: pass
        return {'ok': sent > 0, 'message': f'喚醒封包送出去了（{sent} 個），電腦開起來大約要 30 秒～2 分鐘' if sent else '送不出去'}

    def _hlp_ready(self, ctx):
        """要用幫手時：開著「讓幫手分擔轉字幕」、幫手電腦醒著、轉字幕元件裝好 → 回 info；否則 None（這台自己轉）.
        使用者 12/10：一定由我按「喚醒」才叫醒，程式不會自己叫醒（1060 自己跑得動，3060 只是我需要快的時候來支援）."""
        c = self._hlp_cfg()
        if not c.get('stt') or not self._hlp_base() or _side_module('sched').off(self, 'stt'): return None
        r = self._hlp_ping()
        return r if r and r.get('stt') else None

    def _hlp_remote_stt(self, wav, srt, ctx, frac):
        """把 WAV 傳給幫手電腦辨識，成功就把 SRT 寫到 srt 回 True；任何一步失敗回 False（呼叫的人自己在這台轉）."""
        info = self._hlp_ready(ctx)
        if not info: return False
        S = self.__dict__.setdefault('_hlp_s', {}); jid = os.urandom(8).hex(); size = Path(wav).stat().st_size; t0 = time.time()
        try:
            ctx['stage'] = f"傳給幫手電腦（{info.get('gpu') or '顯示卡'}）"; S['cur'] = f"#{ctx.get('sid')} 傳檔中"; off = 0; CH = 16 << 20
            with self.__dict__.setdefault('_hlp_uplk', threading.Lock()), open(wav, 'rb') as fh:
                while off < size:
                    if ctx.get('cancel'): return False
                    b = fh.read(CH)
                    r = self._hlp_http(f'helper/up?id={jid}&off={off}&size={size}', raw=b, timeout=120)
                    if not r.get('ok'): raise RuntimeError(r.get('message') or '上傳失敗')
                    off = int(r['got']) if r.get('got') is not None else off + len(b); fh.seek(off); frac(0.08 + 0.1 * off / max(1, size))
            r = self._hlp_http('helper/start', data={'id': jid, 'size': size, 'label': f"#{ctx.get('sid', '')} {ctx.get('name') or ctx.get('u') or ''}"[:80],
                                                     'who': str(ctx.get('name') or ctx.get('u') or '')[:60], 'fn': str(ctx.get('file') or '')[:120], 'sid': ctx.get('sid', '')}, timeout=20)
            if not r.get('ok'): raise RuntimeError(r.get('message') or '幫手沒有開始')
            ctx['stage'] = f"幫手電腦辨識中（{info.get('gpu') or ''}）"; S['cur'] = f"#{ctx.get('sid')} 辨識中"; miss = 0
            while True:
                if ctx.get('cancel'):
                    try: self._hlp_http('helper/cancel', data={'id': jid}, timeout=10)
                    except Exception: pass
                    return False
                time.sleep(4)
                try: r = self._hlp_http(f'helper/stt?id={jid}', timeout=15); miss = 0
                except Exception:
                    miss += 1
                    if miss >= 15: raise RuntimeError('幫手電腦 1 分鐘沒回應（睡著或斷線）')
                    continue
                st = r.get('st')
                if st == 'run' or st == 'wait': frac(0.18 + 0.8 * float(r.get('pct') or 0) / 100.0); continue
                if st == 'done' and r.get('srt') is not None:
                    Path(srt).write_text(str(r['srt']), encoding='utf-8')
                    S['done'] = int(S.get('done') or 0) + 1; S['sec'] = round(float(S.get('sec') or 0) + time.time() - t0); S['audio'] = round(float(S.get('audio') or 0) + size / 32000.0); S['last'] = round(time.time())
                    _stt_log(f"🤝 幫手電腦辨識完成：{size / 32000 / 60:.0f} 分鐘的聲音，花 {(time.time() - t0) / 60:.1f} 分鐘（{info.get('gpu') or ''}）")
                    return True
                raise RuntimeError(r.get('message') or f'幫手回報 {st}')
        except Exception as ex:
            S['fail'] = int(S.get('fail') or 0) + 1; S['last_err'] = str(ex)[:120]; self.__dict__.pop('_hlp_pc', None)
            _stt_log(f'🤝 幫手電腦沒成功（{ex}），改在這台轉'); return False
        finally: S['cur'] = ''

    def _hlp_remote_jh(self, paths, sid, u):
        """V1.4.03 精華看動作交給幫手：一支一支傳過去，傳完馬上叫它看（它看這支時這邊傳下一支），全部收回動作數字.
        回 {檔名: 掃描結果}；沒開、幫手沒醒、出錯的那支就不在裡面（呼叫的人這台自己看）。讀硬碟照精華的規矩：電腦忙／那顆硬碟忙就先停."""
        import base64
        c = self._hlp_cfg()
        if c.get('jh', True) is False or not self._hlp_base(): return {}
        info = self._hlp_ping()
        if not info or not info.get('jh'): return {}
        tg_ = _side_module('oldrun').tag(sid); S = self.__dict__.setdefault('_hlp_s', {}); out = {}; jobs = []; CH = 16 << 20; t0 = time.time(); tot = 0
        def wait_free(drv):
            t_ = time.time()
            while True:
                w_ = self._jh_scan_pause(drv)
                if not w_: return True
                self._jh_S()['pz'] = w_
                if _app_closing() or time.time() - t_ > 900: return False
                time.sleep(2)
        def H(path, **k):
            """V1.6.30 3060 剛好在更新、重開的那一兩分鐘：等它回來從斷的地方接著傳（LOG：一天 6 次整場退回來，幾 GB 要重傳）."""
            for n in range(9):
                try: return self._hlp_http(path, **k)
                except OSError as e:
                    if n == 8 or getattr(e, 'code', None) or _app_closing(): raise      # 有回答錯誤代碼的（密碼不對…）、等了兩分鐘還沒回來 → 照原本的
                    self._jh_S()['pz'] = '3060 在重開，等它回來'; time.sleep(15)
        try:
            t_up = 0.0; t_ = time.time(); stg = {} if _side_module('oldrun').mine(self, sid) else self._hlp_stage(paths, sid, u); t_stg = time.time() - t_                                # V1.4.17 先把這場從 HDD 搬一份到 C 槽中繼（一次一份、照限速），排在前面的在傳的時候這場就在搬
            for i, pth in enumerate(paths):
                w_ = _side_module('sched').off(self, 'motion')                  # V1.5.67 🚦 按了先停：後面的不傳，這場留著之後做
                if w_: raise RuntimeError(w_)
                onm = Path(str(pth)).name; pth = Path(str(stg.get(str(pth)) or pth)); size = pth.stat().st_size; jid = self._hlp_fjid('jh', onm, size); drv = self._jh_hdd_drv(pth); off = 0; tb = time.time(); sent = 0
                self._jh_S()['cur'] = f'@{u} 🤝 傳給幫手看動作 {onm}（{size / 1e9:.1f} GB' + ('，從 C 槽中繼' if str(pth) != str(paths[i]) else '') + '）'; S['cur'] = f'{tg_} 精華影片傳過去 {i + 1}/{len(paths)}'
                if _side_module('oldrun').lend(self, sid, size, jid): off = size      # V1.6.01 舊帳號的：3060 手上就有，不用再傳一趟
                with self.__dict__.setdefault('_hlp_uplk', threading.Lock()), open(pth, 'rb') as fh:   # 一次只傳一個（另一個在幫手那邊看／轉）
                    while off < size:
                        if not wait_free(drv): raise RuntimeError('電腦一直很忙，先不傳')
                        self._jh_S()['pz'] = ''
                        b = fh.read(CH)
                        r = H(f'helper/up?id={jid}&off={off}&size={size}', raw=b, timeout=180)
                        if not r.get('ok'): raise RuntimeError(r.get('message') or '上傳失敗')
                        off = int(r['got']) if r.get('got') is not None else off + len(b); fh.seek(off); sent += len(b)
                        el = time.time() - tb
                        if drv and sent / 80e6 > el: time.sleep(min(2.0, sent / 80e6 - el))   # 傳統硬碟上的檔最快 80 MB/s（V1.4.13 從 40 調高：使用者看兩邊硬碟都不忙；那顆忙還是會先停）；還在 C 槽 SSD 的檔不限速
                        if drv: self._view_ease()                         # 你在看歷史、片段：慢一點點，不停
                t_up += time.time() - tb; ia_ = info.get('ai') or {}
                ai_ = '1' if ((ia_.get('ok') or (ia_.get('have') and not ia_.get('ver') and not ia_.get('err') and ia_.get('inst') != 'run')) and self._jh_cfg().get('ai', True) is not False and not _side_module('sched').off(self, 'ai_dance')) else ''   # V1.4.35 🤖 3060 裝好 AI → 看完動作接著看 AI；V1.5.67 🚦 只停「AI 看跳舞」→ 動作照看，AI 之後補
                r = H('helper/start', data={'ai': ai_, 'sing': self._jh_sing_on(u), 'id': jid, 'size': size, 'kind': 'jh', 'label': f'{tg_} @{u} {i + 1}/{len(paths)}'[:80], 'who': self._jh_name(u) if hasattr(self, '_jh_name') else u, 'fn': onm[:120], 'sid': sid}, timeout=30)
                if not r.get('ok'): raise RuntimeError(r.get('message') or '幫手沒有開始')
                jobs.append((onm, jid)); tot += size
            self._jh_S()['cur'] = f'@{u} 🤝 幫手在看動作（{len(jobs)} 支）'; S['cur'] = f'{tg_} 幫手在看精華動作'
            left = dict(jobs); miss = 0; t1 = time.time()
            while left:
                if _app_closing(): break
                time.sleep(5)
                for nm, jid in list(left.items()):
                    try: r = self._hlp_http(f'helper/stt?id={jid}', timeout=60); miss = 0
                    except Exception:
                        miss += 1
                        if miss >= 12: raise RuntimeError('幫手電腦 1 分鐘沒回應（睡著或斷線）')
                        continue
                    st = r.get('st')
                    if st in ('run', 'wait'):
                        S['jh_p'] = (int(sid), float(r.get('pct') or 0), time.time(), '停著等' if r.get('pz') else '') if st == 'run' else S.get('jh_p')      # V1.6.02 舊帳號那頁的進度條
                        if r.get('pz'): t1 += 5.0 / max(1, len(left))             # V1.5.67 🚦 停在原地等的時間不算
                        if time.time() - t1 > 3 * 3600: raise RuntimeError('幫手看太久（3 小時）')
                        continue
                    left.pop(nm, None)
                    if st == 'done' and isinstance(r.get('res'), list):
                        out[nm] = [tuple(x[:-1]) + ((base64.b64decode(x[-1]) if x[-1] else b''),) for x in r['res']]
                        if isinstance(r.get('ai'), dict): self._jh_ai_put(sid, nm, r['ai'])   # V1.4.35 🤖
                        if isinstance(r.get('tsp'), dict): z_ = r['tsp']; self._jh_log(f"@{u} #{sid} 🤝 3060 的時間：影片 {float(z_.get('dur') or 0) / 60:.0f} 分鐘｜排隊 {float(z_.get('q') or 0) / 60:.1f}、看動作 {float(z_.get('s') or 0) / 60:.1f}、AI {float(z_.get('a') or 0) / 60:.1f} 分鐘{'（加速版）' if z_.get('af') else '（加速版沒用到：' + str(z_['fw'])[:100] + '）' if z_.get('fw') else ''}{'（' + '、'.join(f'{str(k)[:24]} {float(v) / 60:.1f}' for k, v in list(z_['sg'].items())[:7]) + '）' if isinstance(z_.get('sg'), dict) and z_['sg'] else ''}" + (f"｜AI 沒做：{z_.get('ae')}" if z_.get('ae') else '') + f"｜搬到 C 槽 {t_stg / 60:.1f}、傳過去 {t_up / 60:.1f} 分鐘")   # V1.5.31 看得到慢在哪
                    else: S['last_err'] = str(r.get('message') or st)[:120]
            if out:
                S['jh_done'] = int(S.get('jh_done') or 0) + len(out); S['jh_gb'] = round(float(S.get('jh_gb') or 0) + tot / 1e9, 1)
                self._jh_log(f'@{u} #{sid} 🤝 幫手看完動作 {len(out)}/{len(paths)} 支（{tot / 1e9:.1f} GB，{(time.time() - t0) / 60:.1f} 分鐘）')
        except Exception as ex:
            S['jh_fail'] = int(S.get('jh_fail') or 0) + 1; S['last_err'] = str(ex)[:120]; self.__dict__.pop('_hlp_pc', None)
            for nm, jid in jobs:
                if nm not in out:
                    try: self._hlp_http('helper/cancel', data={'id': jid}, timeout=10)
                    except Exception: pass
            self._jh_log(f'@{u} #{sid} 🤝 幫手看動作沒成功（{ex}），這台自己看')
        finally:
            S['cur'] = ''; self._jh_S()['pz'] = ''
            for v in (locals().get('stg') or {}).values():                     # 3060 收到、看完（或失敗）→ C 槽那份就刪；原本的檔一直都在 HDD
                try: Path(v).unlink()
                except Exception: pass
        return out

    def _hlp_stage(self, paths, sid, u):
        """V1.4.17 使用者：「HDD → 1060 的 C 槽 → 3060 的 SSD」。HDD 上的檔先照共用限速複製到 C 槽中繼，再從 C 槽全速傳給 3060；
        C 槽剩不到 100 GB、或中繼已經放了 40 GB 就不搬（直接從 HDD 傳）。回 {原路徑: C 槽那份}."""
        out = {}; tg_ = _side_module('oldrun').tag(sid)
        D = self._hlp_stage_dir()
        try:
            D.mkdir(parents=True, exist_ok=True)
            for f in D.glob('*'):
                try:
                    if time.time() - f.stat().st_mtime > 86400: f.unlink()      # 一天以上沒用到的（程式中途關掉留下的）
                except Exception: pass
        except Exception: return out
        with self.__dict__.setdefault('_hlp_stlk', threading.Lock()):          # 一次只從 HDD 搬一份（HDD 不要同時被兩邊讀）
            for pth in paths:
                p = Path(str(pth))
                try:
                    if not self._jh_hdd_drv(p): continue                        # 本來就在 SSD 上：不用搬
                    sz = p.stat().st_size; used = sum(f.stat().st_size for f in D.glob('*') if f.is_file())
                    if shutil.disk_usage(str(D)).free - sz < 100e9 or used + sz > 40e9: continue
                    while self._jh_scan_pause(self._jh_hdd_drv(p)):             # HDD 忙（轉檔、搬檔）就先等
                        if _app_closing(): return out
                        time.sleep(5)
                    dst = D / f'{sid}_{os.urandom(4).hex()}{p.suffix}'
                    self.__dict__.setdefault('_hlp_s', {})['cur'] = f'{tg_} 從 HDD 搬到 C 槽中繼：{p.name}（{sz / 1e9:.1f} GB）'
                    _thr_copy(p, dst); out[str(pth)] = str(dst)
                except Exception as ex:
                    try: self._jh_log(f'@{u} #{sid} 搬到 C 槽中繼沒成功（{ex}），直接從 HDD 傳')
                    except Exception: pass
        return out

    def _hlp_lane_tick(self):
        """_anom_tick 每分鐘（主執行緒）：開背景看一下幫手醒著沒，醒著就開幫手的轉字幕線／精華線（已經在跑就不管）."""
        if self.__dict__.get('_hlp_lane_chk') or self._hlp_role() or not self._hlp_base(): return
        if not self.__dict__.get('_hlp_peer_run'):
            self.__dict__['_hlp_peer_run'] = True; threading.Thread(target=self._hlp_peer_loop, name='TikLiveHlpPeer', daemon=True).start()
        c = self._hlp_cfg(); w_stt = bool(c.get('stt')); w_jh = c.get('jh', True) is not False
        if not (w_stt or w_jh): return
        if w_jh and '_w' not in self.__dict__ and self.__dict__.get('_hlp_al_run') and not self.__dict__.get('_hlp_xl') and any(_side_module('sched').boosted(self, a) for a in ('ai_dance', 'yt_old', 'clip_ai')):   # V1.5.68 ⚡ 使用者按了先做：不等 AI 那條線手上那一場
            self.__dict__['_hlp_xl'] = True; threading.Thread(target=_side_module('hlp2').extra, args=(self,), name='TikLiveHlpX', daemon=True).start()
        if (not w_stt or self.__dict__.get('_hlp_sl_run')) and (not w_jh or self.__dict__.get('_hlp_jl_run')) and (not w_jh or self.__dict__.get('_hlp_al_run')): return
        self.__dict__['_hlp_lane_chk'] = True
        def chk():
            try:
                info = self._hlp_ping()
                if not info: self._hlp_wake_hint(); return
                self.__dict__['_hlp_whint'] = ''; of_ = _side_module('sched').off   # V1.5.67 🚦 按了先停的功能：不開那條線
                if w_stt and info.get('stt') and not self.__dict__.get('_hlp_sl_run') and _stt_state().get('bq2') and not of_(self, 'stt'):
                    self.__dict__['_hlp_sl_run'] = True; threading.Thread(target=self._hlp_stt_lane, name='TikLiveHlpStt', daemon=True).start()
                if w_jh and not info.get('jh') and time.time() - float(self.__dict__.get('_hlp_ff_t') or 0) > 6 * 3600 and not self.__dict__.get('_hlp_ff_run'):
                    self.__dict__['_hlp_ff_t'] = time.time(); self.__dict__['_hlp_ff_run'] = True
                    threading.Thread(target=self._hlp_push_ffmpeg, name='TikLiveHlpFf', daemon=True).start()
                if w_jh and info.get('jh') and not self.__dict__.get('_hlp_jl_run') and self._jh_cfg().get('on', True) and not of_(self, 'motion'):
                    self.__dict__['_hlp_jl_run'] = True; threading.Thread(target=self._hlp_jh_lane, name='TikLiveHlpJh', daemon=True).start()
                if w_jh and info.get('jh'): self._hlp_ai_lane_start(info)       # V1.4.35 🤖 舊場次補跑 AI
            except Exception: pass
            finally: self.__dict__['_hlp_lane_chk'] = False
        threading.Thread(target=chk, name='TikLiveHlpChk', daemon=True).start()

    def _hlp_peer_stat(self):
        st = _stt_state(); L = self._stt_lanes(); c = self._hlp_cfg(); S = self._jh_S()
        ln = [{'k': k, 'sid': x.get('sid'), 'name': x.get('name') or x.get('u') or '', 'pct': x.get('pct', 0), 'stage': x.get('stage', '')} for k in ('fg', 'bg', 'hlp', 'hlp2', 'hlp3') for x in [L.get(k)] if x]
        try: back = int(st.get('back_n') or 0)
        except Exception: back = 0
        return {'name': self.pc_role_name(), 'oth': _side_module('hlp2').second(self), 'ver': APP_VERSION, 't': round(time.time()), 'stt_q': len(st.get('bq2') or []) + len(st.get('mq2') or []), 'stt_back': back, 'stt': ln,
                'ai': self._hlp_ai_stat(), 'sg2': _side_module('singlab').auto_status(self),
                'jh_cur': str(S.get('cur') or '') if S.get('busy') else '', 'jh_q': int(S.get('qn') or 0), 'jh_pz': str(S.get('pz') or ''), 'jh_on': bool(self._jh_cfg().get('on', True)),
                'h_stt': bool(c.get('stt')), 'h_jh': c.get('jh', True) is not False, 'lane_stt': bool(self.__dict__.get('_hlp_sl_run')), 'lane_jh': bool(self.__dict__.get('_hlp_jl_run')),
                'h_cur': str((self.__dict__.get('_hlp_s') or {}).get('cur') or ''), 'h_err': str((self.__dict__.get('_hlp_s') or {}).get('last_err') or ''), 'why_stt': self._hlp_why()[0], 'why_jh': self._hlp_why()[1],
                'catchup': bool(self._stt_catchup_block()), 'pre': max(1, min(8, int(c.get('pre') or 4))), 'jh_done': int((self.__dict__.get('_hlp_s') or {}).get('jh_done') or 0), 'stt_done': int((self.__dict__.get('_hlp_s') or {}).get('done') or 0)}

    def _hlp_ai_sing_cands(self):
        """V1.4.87 使用者 12/15：按了重看／強制重跑的唱歌主播場次要馬上插隊. 以前 YouTube 那份清單一天才整理一次 → 剛拿掉 AI 結果的場次要等到明天才排得到.
        現在每次都直接查：唱歌主播各自最近 6 場，沒有 AI 結果（或舊結果沒聽唱歌）的 → [(local, t, sid, u, fs)]，這台有 MP4 用這台的，不然用 YouTube."""
        SGU = list(self._jh_sgu()); out = []
        fo = self._jh_focus()
        if fo:                                                                  # V1.4.91 🎯 專注：只看這一場（還沒聽唱歌才排）
            A = self._jh_ai_load(fo)
            if A and A.get('files') and any((F.get('sg') or {}).get('p') for F in A['files'].values()): return out
            try:
                u0 = str((self._web_db('SELECT username FROM sessions WHERE id=?', (fo,)) or [['']])[0][0] or '')
                fs = [Path(str(p_)) for p_ in ((self._vb_index() or {}).get(fo) or []) if str(p_).lower().endswith('.mp4')]
                if u0 and fs and all(f.exists() for f in fs): out.append((True, float(fo), fo, u0, fs))
            except Exception: pass
            return out
        if not SGU: return out
        try: VB = self._vb_index() or {}
        except Exception: VB = {}
        try: YL = self._yt_linkmap() or {}
        except Exception: YL = {}
        nohlp = self._jh_S().get('nohlp', set())
        for u in SGU:
            try: rows = self._web_db('SELECT id, ended_at FROM sessions WHERE username=? COLLATE NOCASE AND ended_at IS NOT NULL ORDER BY id DESC LIMIT 6', (u,)) or []
            except Exception: rows = []
            for sid, ea in rows:
                sid = int(sid)
                if str(sid) in nohlp or ((self.__dict__.get('_sing_fx') or {}).get(sid) or {}).get('ai_run'): continue   # 強制重跑正在直接聽的不要重複
                try:
                    if time.time() - datetime.fromisoformat(str(ea)).timestamp() < 600: continue
                except Exception: pass
                A = self._jh_ai_load(sid)
                if A and A.get('files') and any((F.get('sg') or {}).get('p') for F in A['files'].values()): continue   # 已經聽過唱歌了
                fs = [Path(str(p_)) for p_ in (VB.get(sid) or []) if str(p_).lower().endswith('.mp4')]
                if fs and all(f.exists() for f in fs): out.append((True, float(sid), sid, u, fs))   # V1.4.88 使用者：先只做這台有 MP4 的（不讀 YouTube）
        return out

    def _hlp_ai_stat(self):
        """V1.4.82 使用者 12/15：AI 補跑線（🎤 唱歌插隊／🤖 舊場次／🧠 大腦）正在處理誰、在幹嘛、後面 3 個排隊."""
        S = self.__dict__.get('_hlp_s') or {}; run = bool(self.__dict__.get('_hlp_al_run'))
        o = {'run': run, 'cur': str(S.get('ai_cur') or '') if run else '', 'now': S.get('ai_now') if run else None, 'q': list(S.get('ai_q') or []), 'qn': int(S.get('ai_qn') or 0),
             'why': str(S.get('ai_why') or ''), 'sing': list(self._jh_sgu())}
        try:
            hs = self._jh_sing_hold()
            if hs: o['hold'] = f"🎤 唱歌試驗中：3060 先只做唱歌主播最近 {len(hs)} 場還沒做完的（#{'、#'.join(str(x) for x in sorted(hs))}），別的先停（錄影照常）"
        except Exception: pass
        try:
            I = (self.__dict__.get('_hlp_pc') or (0, None))[1] or {}; a = I.get('ai') or {}
            if a.get('inst') == 'run': o['inst'] = f"⏳ 3060 正在下載新版 AI 元件 {a.get('pct') or 0}%（{a.get('msg') or ''}）——好了自動接著做"
            elif a and not a.get('ok'): o['inst'] = '⚠ 3060 的 AI 元件還不能用：' + str(a.get('err') or a.get('msg') or '等它自己裝')
        except Exception: pass
        SGU = set(o['sing'])
        if not run or not o['q']:                                               # V1.4.83 使用者 12/15：沒在跑時也要看得到誰在排（2 分鐘算一次）；唱歌主播還沒看完動作的也列出來
            pv = self.__dict__.get('_hlp_aiqpv')
            if not pv or time.time() - pv[0] > 120:
                L = []
                try:
                    for sid, u, g, t0, te in self._jh_cands():
                        if u in SGU: L.append({'sid': sid, 'u': u, 'sing': True, 'src': '這台', 'wait': '先看動作'})
                        else: break
                except Exception: pass
                try:
                    CL = self._hlp_ai_cands(True); CL.sort(key=lambda r: r[2] not in SGU)
                    L += [{'sid': r[1], 'u': r[2], 'sing': r[2] in SGU, 'src': '這台'} for r in CL]
                except Exception: pass
                pv = self.__dict__['_hlp_aiqpv'] = (time.time(), L)
            o['q'] = [dict(x) for x in pv[1][:3]]; o['qn'] = len(pv[1]); o['pv'] = 1
        NM = getattr(self, 'streamer_names', {}) or {}
        for x in ([o['now']] if o['now'] else []) + o['q']:
            if x.get('u'): x['nm'] = NM.get(x['u']) or x['u']
        return o

    def _hlp_peer_loop(self):
        """1060 這邊：幫手醒著就每 15 秒送一次狀態；它回「使用者在幫手那邊改了分擔的勾」就照改（改完馬上開線）."""
        try:
            while not _app_closing() and self._hlp_base() and not self._hlp_role():
                try:
                    r = self._hlp_http('helper/peer', data={'st': self._hlp_peer_stat(), 'sched': _side_module('sched').push(self)}, timeout=6)   # V1.5.52 🚦 順便告訴幫手中央在哪
                    try:                                                        # V1.4.30 3060 上按「退回 1060 做」的場次 → 這台自己做、不再送
                        for sid_ in (r or {}).get('back') or []: self._jh_S().setdefault('nohlp', set()).add(str(sid_))
                    except Exception: pass
                    W = (r or {}).get('want') or {}
                    if W and float(W.get('t') or 0) > float(self.__dict__.get('_hlp_want_t') or 0):
                        self.__dict__['_hlp_want_t'] = float(W.get('t') or 0); d_ = {k: bool(W[k]) for k in ('stt', 'jh') if k in W}
                        if 'pre' in W: d_['pre'] = W['pre']
                        if d_:
                            self._hlp_cfg_set(d_); self._wd_log('🤝 在幫手電腦那邊改了分擔：' + '、'.join((f'預先傳 {v} 場' if k == 'pre' else f"{'轉字幕' if k == 'stt' else '精華看動作'}{'開' if v else '關'}") for k, v in d_.items()))
                            try: self._ui_call.emit(self._hlp_lane_tick)
                            except Exception: pass
                    time.sleep(15)
                except Exception: time.sleep(60)
        finally: self.__dict__['_hlp_peer_run'] = False

    def _hlp_peer_in(self, d):
        """幫手這邊：收 1060 的狀態，回使用者在這邊勾的分擔."""
        st = d.get('st') if isinstance(d.get('st'), dict) else {}
        self.__dict__['_hlp_peer'] = dict(st, rx=time.time())
        try: _side_module('sched').pushed(self, d.get('sched'))                 # V1.5.52 🚦 中央的網址和金鑰（只放記憶體，不給網頁）
        except Exception: pass
        try:
            if 'aw' in d: _side_module('hlp2').aw_in(self, d.get('aw'))         # V1.5.63 1060 說 YouTube 在休息、等一下還要抓：先不要睡
        except Exception: pass
        B = self.__dict__.get('_hlp_back') or {}
        for k in [k for k, t in B.items() if time.time() - t > 86400]: B.pop(k, None)
        try: self._tailscale_refresh(); ts_ = self.tailscale_url()             # V1.5.48 告訴 1060 這台的 Tailscale 網址（要密碼才問得到）：帶去公司時它自己換過去
        except Exception: ts_ = ''
        try: sc_ = _side_module('sched').cli_note(self)                         # V1.5.58 🚦 這台連上中央了沒（給 1060 看；只有「有沒有連上、原因」）
        except Exception: sc_ = None
        return {'ok': True, 'want': self.__dict__.get('_hlp_want') or {}, 'back': list(B), 'ts': ts_, 'sc': sc_}

    def _hlp_want_set(self, d):
        """幫手這邊：勾／取消「分擔轉字幕」「分擔精華看動作」→ 1060 下次送狀態（15 秒內）時照做."""
        W = dict(self.__dict__.get('_hlp_want') or {})
        for k in ('stt', 'jh'):
            if k in d: W[k] = bool(d.get(k))
        if 'pre' in d:
            try: W['pre'] = max(1, min(8, int(d.get('pre'))))
            except Exception: pass
        W['t'] = time.time(); self.__dict__['_hlp_want'] = W
        P = self.__dict__.get('_hlp_peer') or {}
        for k in ('stt', 'jh'):
            if k in d: P['h_' + k] = bool(d.get(k))
        if 'pre' in W: P['pre'] = W['pre']
        ok = bool(P.get('rx')) and time.time() - float(P.get('rx') or 0) < 120
        return {'ok': True, 'message': '好了，15 秒內 1060 會照做' if ok else '記下了；1060 連過來時就會照做（現在還沒連上）'}

    def _hlp_light(self):
        """幫手版簡單畫面要的全部：1060 在做什麼、排隊多少、這台在做什麼、分擔的勾."""
        P = dict(self.__dict__.get('_hlp_peer') or {}); I = self._hlp_info()
        P['ago'] = round(time.time() - float(P['rx'])) if P.get('rx') else None
        try: self._tailscale_refresh(); ts_ = self.tailscale_url()
        except Exception: ts_ = ''
        try: sc_ = _side_module('sched').info(self)                             # V1.5.52 🚦
        except Exception: sc_ = None
        return {'ok': True, 'peer': P, 'me': I, 'ts': ts_, 'sched': sc_, 'awake': self._hlp_awake_line()}

    def _hlp_light_lines(self):
        """Qt 小視窗用：幾行字."""
        L = self._hlp_light(); P = L['peer']; I = L['me']; out = []
        try:                                                                    # V1.5.47 小視窗開著時更新：標題和勾選的字也換成這台的名字
            d_ = self.__dict__.get('_hlp_dlg'); n_ = self._hlp_nm()
            if d_ is not None and n_ not in d_.windowTitle():
                from PySide6.QtWidgets import QCheckBox
                d_.setWindowTitle(f'🤝 TikLive 幫手版（{n_}）')
                for cb in d_.findChildren(QCheckBox): cb.setText(cb.text().replace('3060', n_))
        except Exception: pass
        if not P.get('rx'): out.append('🖥 1060：還沒連過來（1060 要在「🤝 幫手電腦」填這台的網址和密碼）')
        else:
            ag = P.get('ago') or 0
            out.append(f"🖥 1060（{P.get('name') or '24 小時那台'}）" + ('' if ag < 60 else f'　⚠ {ag // 60} 分鐘沒消息'))
            S_ = P.get('stt') or []
            for x in S_: out.append(f"　🎙 {'幫手線' if x.get('k') == 'hlp' else '手動' if x.get('k') == 'fg' else '背景'}轉字幕：#{x.get('sid')} {x.get('name') or ''} {x.get('pct', 0)}%")
            if not S_: out.append('　🎙 轉字幕：沒在轉')
            out.append(f"　⏳ 轉字幕排隊 {P.get('stt_q', 0)} 場" + (f"（還有 {P.get('stt_back')} 場等著補轉）" if P.get('stt_back') else ''))
            out.append(f"　💃 精華：{P.get('jh_cur') or ('沒在做' if P.get('jh_on', True) else '已暫停')}" + (f"（先停：{P.get('jh_pz')}）" if P.get('jh_pz') else '') + f"・還有 {P.get('jh_q', 0)} 場")
        O = P.get('oth')                                                        # V1.5.49 三台都看得到
        if O:
            r_ = [x for x in O.get('jobs') or [] if x.get('st') == 'run']; w_ = len(O.get('jobs') or []) - len(r_)
            out.append(f"💻 {O.get('name')}（另一台幫手）：" + ('連不到' if not O.get('awake') else (f'{len(r_)} 個在做' + (f'、{w_} 個排隊' if w_ else '')) if (r_ or w_) else '閒著'))
        J = I.get('jobs') or []
        out.append(f'💻 {self._hlp_nm()}（這台）：' + ('、'.join((f"{'💃 看精華動作' if x.get('st') == 'run' else '⏳ 等著看動作'}（{x.get('gb') or '?'} GB）" if x.get('k') == 'jh' else f"{'🎙 轉字幕' if x.get('st') == 'run' else '⏳ 等著轉字幕'}（{x.get('min') or '?'} 分鐘）{x.get('pct', 0)}%") for x in J) if J else '閒著'))
        if not I.get('stt'): out.append('　✖ 轉字幕元件還沒裝好（完整畫面 → 語音轉字幕）')
        elif str(I.get('gpu')) == 'CPU': out.append('　⚠ 現在用 CPU 轉字幕：到「語音轉字幕」裝顯示卡版')
        if L.get('awake'): out.append(L['awake'])
        return out, P

    def _buddy_write(self, keep):
        if os.name != 'nt' or not getattr(sys, 'frozen', False): return
        exe = Path(sys.executable).resolve()
        d = {'proto': 'buddy/1', 'app': self.BUDDY_APP, 'exe': str(exe), 'args': [], 'cwd': str(exe.parent), 'pid': os.getpid(), 't': int(time.time()), 'keep': bool(keep)}
        D = self._buddy_dir(); D.mkdir(parents=True, exist_ok=True)
        p = D / f'{self.BUDDY_APP}.launch.json'; tp = D / f'{self.BUDDY_APP}.ltmp'
        tp.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)

    def _buddy_ack(self):
        """%LOCALAPPDATA%\\AppHandshake\\handoff\\TikLive\\index.json 列的交辦單：做好的寫 <名稱>.ack {sha, state: done, ver}（sha 一樣就不重寫）."""
        D = self._buddy_dir() / 'handoff' / 'TikLive'; ix = D / 'index.json'
        if not ix.exists(): return
        data = json.loads(ix.read_text(encoding='utf-8'))
        items = []
        def walk(o, key=''):
            if isinstance(o, dict):
                if 'sha' in o: items.append((str(o.get('id') or o.get('name') or o.get('file') or key), str(o.get('sha'))))
                else:
                    for k_, v_ in o.items(): walk(v_, str(k_))
            elif isinstance(o, list):
                for v_ in o: walk(v_, key)
        walk(data)
        for nm, sha in items:
            stem = next((d for d in self.BUDDY_DONE if Path(nm).stem.startswith(d) or nm.startswith(d)), None)
            if not stem or not sha: continue
            af = D / f'{stem}.ack'
            try:
                if json.loads(af.read_text(encoding='utf-8')).get('sha') == sha: continue
            except Exception: pass
            tp = D / f'{stem}.ack.tmp'; tp.write_text(json.dumps({'sha': sha, 'state': 'done', 'ver': APP_VERSION}, ensure_ascii=False), encoding='utf-8'); os.replace(tp, af)
            try: self._wd_log(f'🤝 ComfyRemote 交辦單 {stem}：寫了 ✅ 做好了')
            except Exception: pass

    def _buddy_alive(self, pid):
        """查不到就當它還在（寧可不開也不要開兩個）；只有確定「沒有這個行程」或「已經結束」才回 False."""
        try:
            pid = int(pid)
            if pid <= 0: return True
            k = ctypes.windll.kernel32; k.OpenProcess.restype = ctypes.c_void_p
            h = k.OpenProcess(0x1000, False, pid)                               # PROCESS_QUERY_LIMITED_INFORMATION
            if not h: return ctypes.GetLastError() != 87                         # 87＝沒有這個行程；其他（沒權限…）當它還在
            try:
                c = ctypes.c_ulong(0)
                if not k.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(c)): return True
                return c.value == 259                                           # STILL_ACTIVE
            finally: k.CloseHandle(ctypes.c_void_p(h))
        except Exception: return True

    def _buddy_tick(self):
        """只在幫手版（3060）開：背景一條線，每 60 秒寫心跳、每 2 分鐘看別人."""
        if os.name != 'nt' or not getattr(sys, 'frozen', False) or self.__dict__.get('_buddy_run') or not self._hlp_role(): return
        self.__dict__['_buddy_run'] = True
        def loop():
            t0 = time.time(); last = time.time(); woke = 0.0; k = 0; opened = self.__dict__.setdefault('_buddy_opened', {})
            try:
                while not _app_closing() and self._hlp_role():
                    now = time.time()
                    if now - last > 150: woke = now                             # 計時器一下子跳很久＝剛從睡眠醒來
                    last = now
                    try: self._buddy_write(True)
                    except Exception: pass
                    if k % 5 == 0:
                        try: self._buddy_ack()                                  # V1.4.18 ComfyRemote 交辦單：做完的寫 .ack
                        except Exception: pass
                    k += 1
                    if k % 2 == 0 and now - t0 > 180 and now - woke > 180:
                        try:
                            for f in self._buddy_dir().glob('*.launch.json'):
                                try: d = json.loads(f.read_text(encoding='utf-8'))
                                except Exception: continue
                                app_ = str(d.get('app') or '')
                                if d.get('proto') != 'buddy/1' or not app_ or app_ == self.BUDDY_APP or d.get('keep') is not True: continue
                                if now - float(d.get('t') or 0) < 180 or now - float(opened.get(app_) or 0) < 600: continue
                                if self._buddy_alive(d.get('pid')): continue
                                exe = str(d.get('exe') or '')
                                if not exe or not Path(exe).is_file(): continue
                                opened[app_] = now
                                args = [str(a) for a in (d.get('args') or []) if isinstance(a, (str, int, float))]
                                cwd = str(d.get('cwd') or '') or str(Path(exe).parent)
                                fl = 0x00000008 | 0x00000200                    # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP：不綁在 TikLive 身上
                                try: subprocess.Popen([exe] + args, cwd=cwd, creationflags=fl | 0x01000000, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                                except Exception: subprocess.Popen([exe] + args, cwd=cwd, creationflags=fl, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                                self._wd_log(f'🤝 互相守護：{app_} 沒在跑（{int((now - float(d.get("t") or 0)) // 60)} 分鐘沒心跳），幫它打開')
                        except Exception as ex:
                            try: self._wd_log(f'🤝 互相守護出錯：{ex}')
                            except Exception: pass
                    for _ in range(60):
                        if _app_closing(): break
                        time.sleep(1)
            finally:
                self.__dict__['_buddy_run'] = False
                if not self._hlp_role():
                    try: self._buddy_write(False)                               # 改回一般版：不要再被叫起來
                    except Exception: pass
        threading.Thread(target=loop, name='TikLiveBuddy', daemon=True).start()

    def _hlp_wake_hint(self):
        """V1.4.04 幫手睡著、這台排隊越來越多 → 建議你按喚醒（程式不會自己叫醒）：智慧卡一行＋系統匣通知（4 小時最多一次）."""
        c = self._hlp_cfg(); txt = ''
        if c.get('mac') and (c.get('stt') or c.get('jh', True) is not False):
            st = _stt_state(); sq = len(st.get('bq2') or []) + len(st.get('mq2') or [])
            try: bk = int(st.get('back_n') or 0)
            except Exception: bk = 0
            try: jq = int(self._jh_S().get('qn') or 0)
            except Exception: jq = 0
            P = []
            if c.get('stt') and (sq >= 20 or bk >= 100): P.append(f'轉字幕排隊 {sq} 場' + (f'（還有 {bk} 場等著補轉）' if bk else ''))
            if c.get('jh', True) is not False and jq >= 10: P.append(f'精華還有 {jq} 場')
            pc_ = self.__dict__.get('_hlp_pc')                                  # V1.4.30 3060 已經醒著在幫忙 → 不用提示
            awake_ = bool(pc_ and pc_[1] and time.time() - float(pc_[0] or 0) < 300)
            if P and not awake_: txt = '、'.join(P) + '，這台趕不上；可以按「⏰ 喚醒」叫 3060 來幫忙'
        self.__dict__['_hlp_whint'] = txt
        if txt and time.time() - float(self.__dict__.get('_hlp_whint_t') or 0) > 4 * 3600:
            self.__dict__['_hlp_whint_t'] = time.time()
            def note():
                try:
                    if self._tray: self._tray.showMessage('🤝 可以叫醒 3060 幫忙', txt, QSystemTrayIcon.Information, 8000)
                except Exception: pass
            try: self._ui_call.emit(note)
            except Exception: pass
            try: self._wd_log('🤝 建議喚醒 3060：' + txt)
            except Exception: pass

    def _hlp_launch(self, app_):
        """1060：轉給 3060."""
        app_ = str(app_ or 'ComfyRemote')
        if app_ not in self.HLP_LAUNCH_OK: return {'ok': False, 'message': f'只能打開：{"、".join(self.HLP_LAUNCH_OK)}'}
        if not self._hlp_base(): return {'ok': False, 'message': '1060 還沒設定幫手電腦'}
        try: r = self._hlp_http('helper/launchme', data={'app': app_}, timeout=20)
        except Exception: return {'ok': False, 'message': '3060 沒回應（睡著了？先用喚醒）'}
        try: self._wd_log(f'🤝 叫 3060 打開 {app_}：' + str(r.get('message') or ''))
        except Exception: pass
        return r

    def _hlp_launch_me(self, app_):
        """3060 幫手：照 ComfyRemote 自己寫的 launch.json 打開它（不開任意路徑）."""
        app_ = str(app_ or '')
        if app_ not in self.HLP_LAUNCH_OK: return {'ok': False, 'message': '這個程式不在可以打開的名單裡'}
        if not self._hlp_role(): return {'ok': False, 'message': '這台不是幫手版'}
        f = self._buddy_dir() / f'{app_}.launch.json'
        try: d = json.loads(f.read_text(encoding='utf-8'))
        except Exception: return {'ok': False, 'message': f'3060 上找不到 {app_} 的啟動資料（它要先開過一次）'}
        if d.get('proto') != 'buddy/1' or str(d.get('app') or '') != app_: return {'ok': False, 'message': '啟動資料格式不對'}
        if d.get('pid') and time.time() - float(d.get('t') or 0) < 180 and self._buddy_alive(d.get('pid')): return {'ok': True, 'message': f'{app_} 已經在跑了'}
        if d.get('pid') and os.name == 'nt' and self._buddy_alive(d.get('pid')) and time.time() - float(d.get('t') or 0) < 600: return {'ok': True, 'message': f'{app_} 已經在跑了'}
        exe = str(d.get('exe') or '')
        if not exe or not Path(exe).is_file() or not exe.lower().endswith('.exe'): return {'ok': False, 'message': f'找不到 {app_} 的程式檔'}
        args = [str(a) for a in (d.get('args') or []) if isinstance(a, (str, int, float))]; cwd = str(d.get('cwd') or '') or str(Path(exe).parent)
        fl = 0x00000008 | 0x00000200
        try:
            try: subprocess.Popen([exe] + args, cwd=cwd, creationflags=fl | 0x01000000, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception: subprocess.Popen([exe] + args, cwd=cwd, creationflags=fl, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as ex: return {'ok': False, 'message': f'打不開：{ex}'}
        self.__dict__.setdefault('_buddy_opened', {})[app_] = time.time()
        try: self._wd_log(f'🤝 照 1060 的要求打開 {app_}')
        except Exception: pass
        return {'ok': True, 'message': f'叫 3060 打開 {app_} 了'}

    def _hlp_reboot(self):
        if not self._hlp_base(): return {'ok': False, 'message': '1060 還沒設定幫手電腦'}
        try: r = self._hlp_http('helper/rebootme', data={}, timeout=20)
        except Exception: return {'ok': False, 'message': '3060 沒回應（睡著了？先用喚醒）'}
        try: self._wd_log('🤝 叫 3060 重新開機：' + str(r.get('message') or ''))
        except Exception: pass
        return r

    def _hlp_reboot_me(self):
        """3060 幫手：重新開機（只有幫手版、只有使用者按了按鈕才會走到這裡）."""
        if not self._hlp_role(): return {'ok': False, 'message': '這台不是幫手版'}
        if os.name != 'nt': return {'ok': False, 'message': '只有 Windows 能重開'}
        try:
            try: self._buddy_write(True)                                        # 重開後讓 ComfyRemote 知道 TikLive 要被打開
            except Exception: pass
            self._wd_log('🤝 照 1060 的要求：5 秒後重新開機')
            subprocess.Popen(['shutdown', '/r', '/t', '5', '/f'], creationflags=0x08000000, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as ex: return {'ok': False, 'message': f'重開不了：{ex}'}
        return {'ok': True, 'message': '叫 3060 重新開機了'}

    def _hlp_copy_session(self, sid):
        """V1.4.95 使用者 12/16 01:41：把 #8763 複製一份到 3060（另外開專案做唱歌用）→ MP4、字幕（.srt）、唱歌分數 CSV 都傳過去；1060 原檔不動. 背景跑."""
        S = self.__dict__.setdefault('_hlp_s', {}); sid = int(sid); out = []
        try:
            fs = [Path(str(p_)) for p_ in ((self._vb_index() or {}).get(sid) or []) if str(p_).lower().endswith('.mp4')]
            fs = [f for f in fs if f.exists()]
            tmp = []
            try:
                segs = self._stt_sub(sid).get('segs') or []
                if segs:
                    def ts(x): x = max(0.0, float(x)); return f'{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{int(x % 60):02d},{int(x * 1000 % 1000):03d}'
                    sp = self._jh_d() / 'sgdiag' / f'{sid}_開播後時間.srt'; sp.parent.mkdir(parents=True, exist_ok=True)
                    sp.write_text(''.join(f'{i + 1}\n{ts(a)} --> {ts(b)}\n{str(t).strip()}\n\n' for i, (a, b, t, *_r) in enumerate(segs)), encoding='utf-8'); tmp.append(sp)
            except Exception as ex: self._jh_log(f'📤 #{sid} 字幕沒匯出：{ex}')
            cp = self._jh_d() / 'sgdiag' / f'{sid}.csv'
            L = fs + tmp + ([cp] if cp.exists() else [])
            if not L: self._jh_log(f'📤 #{sid} 這台沒有檔案可以複製'); return
            for f in L:
                size = f.stat().st_size; jid = os.urandom(8).hex(); off = 0
                with self.__dict__.setdefault('_hlp_uplk', threading.Lock()), open(f, 'rb') as fh:
                    while off < size:
                        S['cur'] = f'📤 #{sid} 複製到 3060：{f.name}（{off / 1e9:.2f}／{size / 1e9:.2f} GB）'
                        b = fh.read(16 << 20); r = self._hlp_http(f'helper/up?id={jid}&off={off}&size={size}', raw=b, timeout=180)
                        if not r.get('ok'): raise RuntimeError(r.get('message') or '傳不過去')
                        off = int(r['got']) if r.get('got') is not None else off + len(b); fh.seek(off)
                r = self._hlp_http('helper/start', data={'id': jid, 'size': size, 'kind': 'save', 'fn': f.name, 'label': f'#{sid} 複製'}, timeout=120)
                out.append(str(r.get('message') or ''))
                self._jh_log(f'📤 #{sid} {f.name} 複製到 3060：' + (str(r.get('message')) if r.get('ok') else '沒成功 ' + str(r.get('message') or '')))
            self.__dict__['_hlp_copy_res'] = {'sid': sid, 't': round(time.time()), 'files': out}
        except Exception as ex: self._jh_log(f'📤 #{sid} 複製到 3060 失敗：{ex}')
        finally: S['cur'] = ''

    def _hlp_push_ffmpeg(self):
        """V1.4.12 3060 沒有 FFmpeg（安裝包裡沒有）→ 把這台的傳過去（約 100 MB，只傳一次）."""
        S = self.__dict__.setdefault('_hlp_s', {})
        try:
            ff = self._experiment_ffmpeg()
            if not ff or not Path(ff).is_file(): return
            size = Path(ff).stat().st_size; jid = os.urandom(8).hex(); off = 0
            with self.__dict__.setdefault('_hlp_uplk', threading.Lock()), open(ff, 'rb') as fh:
                while off < size:
                    S['cur'] = f'把 FFmpeg 傳給 3060（{off / 1e6:.0f}／{size / 1e6:.0f} MB）'
                    b = fh.read(16 << 20); r = self._hlp_http(f'helper/up?id={jid}&off={off}&size={size}', raw=b, timeout=120)
                    if not r.get('ok'): raise RuntimeError(r.get('message') or '傳不過去')
                    off = int(r['got']) if r.get('got') is not None else off + len(b); fh.seek(off)
            r = self._hlp_http('helper/start', data={'id': jid, 'size': size, 'kind': 'ffmpeg'}, timeout=60)
            self._wd_log('🤝 把 FFmpeg 傳給 3060：' + str(r.get('message') or ('好了' if r.get('ok') else '沒成功')))
            self.__dict__.pop('_hlp_pc', None)
        except Exception as ex:
            S['last_err'] = f'FFmpeg 傳不過去：{ex}'[:120]
        finally:
            S['cur'] = ''; self.__dict__['_hlp_ff_run'] = False

    def _hlp_why(self):
        """V1.4.12 3060 為什麼閒著（給簡單畫面看）."""
        c = self._hlp_cfg(); P = self.__dict__.get('_hlp_pc'); info = P[1] if P and time.time() - P[0] < 120 else None; st = _stt_state()
        of_ = _side_module('sched').off                                         # V1.5.67 🚦
        if not c.get('stt'): ws = '沒勾「分擔轉字幕」'
        elif of_(self, 'stt'): ws = of_(self, 'stt')
        elif self.__dict__.get('_hlp_sl_run'): ws = ''
        elif not info: ws = '連不到 3060（睡著或網路不通）'
        elif not info.get('stt'): ws = '3060 的轉字幕元件沒裝好'
        elif not st.get('bq2'): ws = '轉字幕排隊是空的（下播的場次每 5 分鐘加進來）'
        else: ws = '一分鐘內開始'
        if c.get('jh', True) is False: wj = '沒勾「分擔精華看動作」'
        elif of_(self, 'motion'): wj = of_(self, 'motion')
        elif self.__dict__.get('_hlp_jl_run'): wj = ''
        elif not info: wj = '連不到 3060'
        elif not info.get('jh'): wj = '3060 沒有 FFmpeg' + ('（正在從 1060 傳過去）' if self.__dict__.get('_hlp_ff_run') else '（會自動從 1060 傳過去）')
        elif not self._jh_cfg().get('on', True): wj = '精華關著'
        else: wj = self.__dict__.get('_hlp_jl_why') or '一分鐘內開始'
        return ws, wj

    def _hlp_stt_lane(self):
        """V1.4.15 兩個一起送：一場在 3060 轉的時候，另一場已經在取聲音／傳過去（顯示卡不用等傳檔）."""
        nd = [0]
        try:
            ts = [threading.Thread(target=self._hlp_stt_worker, args=('hlp', nd), name='TikLiveHlpStt1', daemon=True)]; ts[0].start()
            for _ in range(20):
                if not ts[0].is_alive(): break
                time.sleep(1)
            if ts[0].is_alive():
                ts.append(threading.Thread(target=self._hlp_stt_worker, args=('hlp2', nd), name='TikLiveHlpStt2', daemon=True)); ts[1].start()
            for t in ts: t.join()
        finally:
            self.__dict__['_hlp_sl_run'] = False
            if nd[0]:
                try: self._wd_log(f'🤝 幫手的轉字幕線停了：這次幫忙轉完 {nd[0]} 場')
                except Exception: pass

    def _hlp_stt_worker(self, slot, ndc):
        """幫手的轉字幕線：從背景排隊的最後面拿（這台的線從最前面拿），一場一場交給幫手；幫手沒成功就放回排隊、這條線停."""
        st = _stt_state(); L = self._stt_lanes(); nd = 0
        try:
            while not _app_closing():
                info = self._hlp_ping()
                if not self._hlp_cfg().get('stt') or not info or not info.get('stt') or _side_module('sched').off(self, 'stt'): break   # V1.4.12 清倉模式也照做（重的在 3060，這台只取出聲音）
                q = st['bq2']; job = None
                if len(q) < (1 if _side_module('sched').boosted(self, 'stt') else 3 if slot == 'hlp2' else 1):   # V1.6.64 使用者 12/30：「有空就去全力幫忙 1060」→ 有一場就幫（以前排到 6 場才幫）
                    # V1.4.68 使用者 12/15：字幕主要交回 1060 自己轉，3060 專心跑 AI；1060 排到 6 場以上（例如清倉模式擋住）才請 3060 幫忙；V1.5.68 ⚡ 按了先做這台的「轉字幕」：有一場就送過去
                    break
                with st['lock']:
                    busy = self._stt_busy()
                    try: nc = {str(x).lower() for x in (self._nc() or ())}
                    except Exception: nc = set()
                    for k in sorted(range(len(q)), key=lambda i_: (-int(q[i_].get('vip') or 0), not q[i_].get('s'), int(q[i_]['sid']) >= 9000000, -int(q[i_]['sid']))):      # V1.6.75 你指定的 → S 級 → 最新的直播 → 舊影片（以前從最後面拿，最新的反而最晚）
                        j_ = q[k]
                        if int(j_['sid']) in busy or (not j_.get('s') and not j_.get('vip') and str(j_.get('u') or '').lower() in nc): continue
                        if int(j_.get('rf') or 0) >= 2 or str(j_['sid']) in self._jh_S().get('nohlp', set()): continue   # V1.4.30 你在 3060 按了「退回 1060 做」
                        job = q.pop(k); break
                if not job: break
                sid = int(job['sid'])
                ctx = {'sid': sid, 'u': job.get('u', ''), 'name': job.get('name', ''), 'lane': slot, 'remote_only': True, 'manual': False, 'stage': '準備', 'pct': 0.0, 't0': time.time(),
                       'eta': None, 'file': '', 'nfile': 0, 'ifile': 0, 'cancel': False, 'proc': None, 'duty': 1.0, 'paused': False, 'boost': False, 'run_s': 0.0, 'wp': 0.0, 'audio_s': 0.0}
                L[slot] = ctx
                try:
                    n = self._stt_job(sid, ctx); nd += 1; ndc[0] += 1
                    st['hist'].append({'sid': sid, 'name': job.get('name', ''), 'ok': True, 'n': n, 'secs': int(time.time() - ctx['t0']), 't': time.time(), 'lane': 'hlp'})
                except Exception as ex:
                    if ctx.get('remote_fail'):
                        job['rf'] = int(job.get('rf') or 0) + 1                  # V1.6.38 交給幫手兩次都不行：不再交，這台自己轉（以前每半小時重傳一次，重來五次）
                        with st['lock']: q.append(job)
                        _stt_log(f'🤝 #{sid:05d} 幫手沒成功，放回排隊；幫手那條線先停'); break
                    _stt_log(f'✖ #{sid:05d}（幫手線）沒有完成：{ex}')
                    if not ctx.get('cancel'): _side_module('sched').prob(self, 'stt', sid, str(ex)[:120], job.get('name', ''))
                    st['hist'].append({'sid': sid, 'name': job.get('name', ''), 'ok': False, 'msg': str(ex)[:160], 't': time.time(), 'lane': 'hlp'})
                finally:
                    L[slot] = None
                    for old in (Path(PACKAGE_ROOT) / '_DB_SSD' / 'stt_tmp').glob(f'{sid}_*'):
                        try: old.unlink()
                        except Exception: pass
        finally:
            L[slot] = None

    def _hlp_jh_lane(self):
        """幫手的精華線：從還沒看動作的 AD 場次「另一頭」拿，最多 2 場同時（一場在傳、一場在幫手那邊看）；看完的動作數字存起來，
        這台的精華線輪到那場時直接用（不用再看），只剩剪片（照抄、很快，存回原本的影片庫）."""
        HB = self.__dict__.get('_hbk') or 'hbad'; S = self._jh_S(); CL = S.setdefault('hclaim', set()); fly = []; C = []; tC = 0.0; nd = [0]
        def one(sid, u):
            try:
                F = self._jh_feat(sid, u, remote=True)
                if isinstance(F, dict): nd[0] += 1
                else: S.setdefault(HB, set()).add(sid)                      # 這次沒成功（還沒轉好、幫手出錯）：這條線這輪不再拿它，交給這台的線
            except Exception as ex: self._jh_log(f'@{u} #{sid} 幫手線出錯：{ex}')
            finally:
                with S['lk']: CL.discard(sid)
        try:
            while not _app_closing():
                info = self._hlp_ping()
                if self._hlp_cfg().get('jh', True) is False or not info or not info.get('jh') or not self._jh_cfg().get('on', True) or _side_module('sched').off(self, 'motion'): break
                fly = [t for t in fly if t.is_alive()]
                SGU = self._jh_sgu()
                if time.time() - tC > (60 if SGU else 300): C = list(self._jh_cands()); tC = time.time()   # V1.4.83 有勾唱歌的主播 → 1 分鐘看一次有沒有她的新場次
                sg1 = any(u_ in SGU and sid_ not in CL and time.time() >= float((S.get('wt') or {}).get(sid_) or 0) and sid_ not in S.get(HB, set()) for sid_, u_, *_r in C[:5])
                if len(fly) >= max(1, min(8, int(self._hlp_cfg().get('pre') or 4))) + (1 if sg1 else 0): time.sleep(5); continue   # V1.4.13 預先傳幾場；V1.4.83 唱歌主播的多開一格插隊，不等前面傳完   # V1.4.57 使用者 12/13：3060 幾乎不睡了 → 3060 也從最新下播的先做（以前拿最舊那頭）
                WT = S.get('wt') or {}; pick = None; HS = self._jh_sing_hold()
                for sid, u, g, t0, te in C:
                    if HS and sid not in HS: continue                            # V1.4.83 唱歌試驗中：只做那幾場
                    if time.time() < float(WT.get(sid) or 0): continue           # V1.4.61 全部等級都看動作（找跳舞）
                    try:
                        F0 = json.loads((self._jh_d() / 'feat' / f'{int(sid)}.json').read_text(encoding='utf-8'))
                        if F0.get('b') and int(F0.get('v') or 0) >= 4: continue
                    except Exception: pass
                    with S['lk']:
                        if sid in CL or sid == S.get('lsid') or sid in S.get(HB, set()) or str(sid) in S.get('nohlp', set()): continue
                        CL.add(sid); pick = (sid, u)
                    break
                if not pick:
                    if fly or HS: time.sleep(10); continue                       # V1.4.83 試驗中：等那幾場（AI 那邊做完就放行）
                    self.__dict__['_hlp_jl_why'] = '沒有要看的場次（精華只做 AD 級、還沒看過動作的）'; break
                self.__dict__['_hlp_jl_why'] = ''
                C = [c for c in C if c[0] != pick[0]]
                t = threading.Thread(target=one, args=pick, name='TikLiveHlpJh1', daemon=True); t.start(); fly.append(t)
                time.sleep(5)
            for t in fly: t.join(timeout=4 * 3600)
        finally:
            self.__dict__['_hlp_jl_run'] = False; S[HB] = set()
            if nd[0]: self._jh_log(f'🤝 幫手的精華線停了：這次幫忙看完 {nd[0]} 場的動作')

    def _hlp_jdir(self):
        """幫手收檔的地方：有設「暫存資料夾」（例如另外裝的過渡硬碟）而且在 → 用它；不然 C 槽程式資料夾."""
        st = str(self._hlp_cfg().get('stage') or '').strip()
        if st:
            try:
                if Path(st).exists(): return Path(st) / 'TikLive_helper_jobs'
            except Exception: pass
        return Path(PACKAGE_ROOT) / '_DB_SSD' / 'helper_jobs'

    def _hlp_info(self):
        try:
            c = self._stt_cfg(); exe = _stt_exe(); model = _stt_model_path(c['model'])
            ok = bool(exe) and model.exists(); gx = _stt_exe_cuda() if c.get('gpu') else None
            J = self.__dict__.get('_hlp_j') or {}
            jl = [{'st': x.get('st'), 'pct': x.get('pct', 0), 'sec': round(time.time() - float(x.get('t1') or x.get('t') or time.time())), 'min': x.get('min'), 'dur': x.get('dur'), 'k': x.get('kind', 'stt'), 'gb': x.get('gb'), 'label': x.get('label', ''), 'id': k if x.get('thumb') else '', 'jid': k, 'who': x.get('who', ''), 'fn': x.get('fn', ''), 'step': x.get('step', ''), 'sid': self._hlp_job_sid(x)}
                  for k, x in sorted(J.items(), key=lambda kv: float(kv[1].get('t') or 0)) if x.get('st') in ('run', 'wait')]
            hist = [{'st': x.get('st'), 'k': x.get('kind', 'stt'), 'gb': x.get('gb'), 'min': x.get('min'), 'label': x.get('label', ''), 'id': k if x.get('thumb') else '', 'end': round(float(x.get('end') or 0)), 'who': x.get('who', ''), 'fn': x.get('fn', ''),
                     'secs': round(float(x.get('end') or 0) - float(x.get('t1') or x.get('t') or 0)) if x.get('end') else None, 'msg': x.get('msg', ''), 'step': x.get('step', ''), 'tk': 1 if (x.get('tk') or x.get('st') == 'taken') else 0}
                    for k, x in sorted(J.items(), key=lambda kv: -float(kv[1].get('end') or kv[1].get('t') or 0)) if x.get('st') not in ('run', 'wait')][:24]
            dn = [x for x in J.values() if x.get('st') == 'done']
            self._hlp_gpu_share(J)
            try: gu = [round(float(g.get('use') or 0)) for g in ((getattr(self, 'sysmon', None).data or {}).get('gpus') or [])] if getattr(self, 'sysmon', None) else []
            except Exception: gu = []
            return {'ok': True, 'now': round(time.time(), 1), 'role': 'helper' if self._hlp_role() else '', 'nm': self._hlp_nm() if self._hlp_role() else '', 'stt': ok, 'gpu': (self._stt_gpu_name() or 'NVIDIA') if gx else 'CPU', 'model': c['model'], 'busy': len(jl), 'jobs': jl, 'done6h': len(dn), 'gpu_use': gu, 'ver': APP_VERSION, 'hconv': _side_module('hconv').can(self), 'gbn': _side_module('gpubench').text(self) if self._hlp_role() else '', 'jh': bool(self._experiment_ffmpeg()), 'cpu': ((getattr(self, 'sysmon', None).data or {}).get('cpu') if getattr(self, 'sysmon', None) else None), 'ram': ((getattr(self, 'sysmon', None).data or {}).get('ram') if getattr(self, 'sysmon', None) else None), 'awake_line': self._hlp_awake_line() if self._hlp_role() else '', 'rcv': [[round(a / 1e9, 2), round(b / 1e9, 2), round(((self.__dict__.get('_hlp_rcvsp') or {}).get(j_) or (0, 0))[0] / 1e6, 1), self._kvm_state().get('mode') in ('remote', 'controlled')] for j_, (a, b, t) in list((self.__dict__.get('_hlp_rcv') or {}).items()) if time.time() - t < 60],
                    'hist': hist, 'lan': self._hlp_lan_ips(), 'net': _side_module('hlp2').net_id(self), 'jdir': str(self._hlp_jdir()), 'use': self._hlp_usage(), 'cap': self._hlp_cap(), 'cap_eff': self._hlp_cap_eff(), 'ai': self._ai_pub(), 'gtemp': self._hlp_gtemp(), 'sum': self._hlp_sum()}
        except Exception as ex: return {'ok': True, 'stt': False, 'message': str(ex)[:120]}

    def _hlp_gpu_share(self, J):
        """V1.4.65 跟 SortCut 對接（使用者 12/14：3060 上 TikLive 優先、約用八成；SortCut 跑舊檔慢慢來）.
        寫 C:\\ProgramData\\TikLive\\gpu_share.json（1060 每分鐘問一次時更新）：
        {v:1, t:現在秒數, busy:TikLive 有沒有在用顯示卡（AI／精華／字幕在跑）, kinds:[...], cap:TikLive 上限%, want:'tiklive'}
        SortCut 讀這個檔：busy＝true → 自己退到剩下的（100−cap）%；t 超過 180 秒沒更新 → 當作 TikLive 沒在用."""
        try:
            if os.name != 'nt' or not self._hlp_role(): return
            J = J if J is not None else (self.__dict__.get('_hlp_j') or {})
            ks = sorted({str(x.get('kind', 'stt')) for x in J.values() if x.get('st') == 'run'})
            d = Path(os.environ.get('ProgramData') or r'C:\ProgramData') / 'TikLive'; d.mkdir(parents=True, exist_ok=True)
            o = {'v': 1, 't': round(time.time()), 'busy': bool(ks), 'kinds': ks, 'cap': int(self._hlp_cap_eff()[0]), 'want': 'tiklive', 'app': 'TikLive', 'ver': APP_VERSION}
            tp = d / 'gpu_share.tmp'; tp.write_text(json.dumps(o), encoding='utf-8'); os.replace(tp, d / 'gpu_share.json')
        except Exception: pass

    def _hlp_up(self, jid, off, size, body):
        if not re.fullmatch(r'[0-9a-f]{8,32}', str(jid or '')): return {'ok': False, 'message': 'id 不對'}
        d = self._hlp_jdir(); d.mkdir(parents=True, exist_ok=True); p = d / f'{jid}.part'
        lk = self.__dict__.setdefault('_hlp_wl', threading.Lock())
        if int(off) == 0 and _side_module('sched').same(self, jid): return {'ok': True, 'got': int(size), 'same': 1}      # V1.6.33 這一支已經在這裡了：不用再傳
        with lk:
            cur = p.stat().st_size if p.exists() else 0
            if int(off) != cur: return {'ok': True, 'got': cur, 'resync': True}
            if cur + len(body) > int(size) or int(size) > 64 << 30: return {'ok': False, 'message': '大小不對'}
            if cur == 0:                                                        # V1.4.32 暫存硬碟剩不到 50 GB（收完這支之後）→ 先不收，1060 自己做
                try:
                    if shutil.disk_usage(str(d)).free - int(size) < 50 * 1024 ** 3: return {'ok': False, 'message': f'{self._hlp_nm()} 的暫存硬碟（{d.drive or d}）剩不到 50 GB，先不收'}
                except Exception: pass
            with open(p, 'ab') as f: f.write(body)
            rb_ = self.__dict__.setdefault('_hlp_rxb', [0, time.time()]); rb_[0] += len(body)   # V1.4.13 網路收了多少（儀表板）
            RC = self.__dict__.setdefault('_hlp_rcv', {})                       # V1.4.12 收檔進度（簡單畫面顯示「收檔中 x／y GB」）
            RC[jid] = (cur + len(body), int(size), time.time())
            SP = self.__dict__.setdefault('_hlp_rcvsp', {}); o_ = SP.get(jid)     # V1.4.27 收檔速度（卡片寫「xx MB/s · 約 y 秒」）
            if o_ and time.time() > o_[1]: v_ = len(body) / max(0.05, time.time() - o_[1]); SP[jid] = ((o_[0] * 0.7 + v_ * 0.3) if o_[0] else v_, time.time())
            else: SP[jid] = (0.0, time.time())
            for k in [k for k in SP if k not in RC]: SP.pop(k, None)
            for k in [k for k, v in RC.items() if time.time() - v[2] > 120 or v[0] >= v[1]]: RC.pop(k, None)
            return {'ok': True, 'got': cur + len(body)}

    def _hlp_start(self, jid, size, kind, label, meta):
        if kind == 'conv' and re.fullmatch(r'[0-9a-f]{16}', str(jid or '')): return _side_module('hconv').h_start(self, jid, size, label, meta or {})      # V1.6.63 🆘 幫 1060 轉檔
        win_ = str((meta or {}).get('win') or '')[:4000]
        sg_ = (meta or {}).get('sing')
        meta = {k: str(v)[:120] for k, v in (meta or {}).items() if k in ('who', 'fn', 'sid', 'ai') and v not in (None, '')}
        if win_: meta['win'] = win_
        if sg_ and str(sg_).lower() not in ('0', 'false', 'none', ''): meta['sing'] = '1'   # V1.4.88 🎤 大錯：以前這裡把「要聽唱歌」丟掉 → 這台的影片傳過來從來沒聽過唱歌
        if not re.fullmatch(r'[0-9a-f]{8,32}', str(jid or '')): return {'ok': False, 'message': 'id 不對'}
        p = self._hlp_jdir() / f'{jid}.part'
        if _side_module('sched').same(self, jid, kind):                                           # V1.6.33 同一支已經在排隊、在看、看好了等人拿（上一次的回答斷在路上、1060 重開過）→ 接著等那一份就好
            try: p.unlink(missing_ok=True)
            except OSError: pass
            self.__dict__['_hlp_j'][jid]['ask'] = time.time(); return {'ok': True, 'same': 1}
        if not p.exists() or p.stat().st_size != int(size): return {'ok': False, 'message': '檔案還沒傳完'}
        if kind == 'ffmpeg':                                                    # V1.4.12 1060 把自己的 FFmpeg 傳過來（這台沒有就看不了精華動作）
            if self._experiment_ffmpeg(): p.unlink(); return {'ok': True, 'message': '這台已經有 FFmpeg'}
            dst = Path(PACKAGE_ROOT) / 'ffmpeg.exe'
            try: os.replace(p, dst)
            except Exception as ex: return {'ok': False, 'message': f'放不進去：{ex}'}
            self._ffmpeg_probed = False
            ok = bool(self._experiment_ffmpeg())
            try: self._wd_log('🤝 收到 1060 傳來的 FFmpeg：' + ('可以用了' if ok else '打不開'))
            except Exception: pass
            return {'ok': ok, 'message': 'FFmpeg 裝好了' if ok else 'FFmpeg 打不開'}
        if kind == 'save':                                                      # V1.4.95 使用者 12/16：把 1060 的影片「複製」一份放到這台（傳過來的就是複本，1060 原檔不動）
            nm = re.sub(r'[\\/:*?"<>|]+', '_', str(meta.get('fn') or label or f'{jid}.mp4'))[:150]
            dd = self._hlp_jdir().parent / '複製出來的影片'
            try:
                dd.mkdir(parents=True, exist_ok=True); dst = dd / nm
                if dst.exists(): dst = dd / f'{Path(nm).stem}_{jid[:4]}{Path(nm).suffix}'
                os.replace(p, dst)
            except Exception as ex: return {'ok': False, 'message': f'放不進去：{ex}'}
            try: self._wd_log(f'📥 收到 1060 複製過來的檔案：{dst}')
            except Exception: pass
            return {'ok': True, 'message': str(dst)}
        if kind == 'jh':                                                        # V1.4.03 幫別台的精華看動作（影片傳過來，這裡全速看，回傳動作數字）
            ff = self._experiment_ffmpeg()
            if not ff: return {'ok': False, 'message': '這台沒有 FFmpeg'}
            mp4 = _side_module('sched').mv(self, p, jid, '.mp4')
            J = self.__dict__.setdefault('_hlp_j', {})
            for k in [k for k, v in J.items() if time.time() - float(v.get('t') or 0) > 6 * 3600]: J.pop(k, None)
            J[jid] = dict({'st': 'wait', 'pct': 0, 't': time.time(), 'cancel': False, 'kind': 'jh', 'gb': round(int(size) / 1e9, 2), 'label': str(label or '')[:80]}, **meta)
            threading.Thread(target=self._hlp_run_jh, args=(jid, mp4, ff), name='TikLiveHelperJh', daemon=True).start()
            return {'ok': True}
        if kind == 'emb':                                                       # V1.4.81 🧠 片段每 2 秒一張 CLIP 圖向量（AI 大腦）
            ff = self._experiment_ffmpeg()
            if not ff or not self._ai_exe(): return {'ok': False, 'message': '這台還沒裝 AI 判斷元件'}
            mp4 = _side_module('sched').mv(self, p, jid, '.mp4')
            J = self.__dict__.setdefault('_hlp_j', {})
            J[jid] = dict({'st': 'wait', 'pct': 0, 't': time.time(), 'cancel': False, 'kind': 'emb', 'gb': round(int(size) / 1e9, 3), 'label': str(label or '')[:80]}, **meta)
            threading.Thread(target=self._hlp_run_emb, args=(jid, mp4, ff), name='TikLiveHelperEmb', daemon=True).start()
            return {'ok': True}
        if kind == 'ai':                                                        # V1.4.35 🤖 只跑 AI（舊場次：動作看過了）
            ff = self._experiment_ffmpeg()
            if not ff: return {'ok': False, 'message': '這台沒有 FFmpeg'}
            if not self._ai_exe(): return {'ok': False, 'message': '這台還沒裝 AI 判斷元件'}
            mp4 = _side_module('sched').mv(self, p, jid, '.mp4')
            J = self.__dict__.setdefault('_hlp_j', {})
            J[jid] = dict({'st': 'wait', 'pct': 0, 't': time.time(), 'cancel': False, 'kind': 'ai', 'gb': round(int(size) / 1e9, 2), 'label': str(label or '')[:80]}, **meta)
            threading.Thread(target=self._hlp_run_ai, args=(jid, mp4, ff), name='TikLiveHelperAi', daemon=True).start()
            return {'ok': True}
        if not self._hlp_info().get('stt'): return {'ok': False, 'message': '這台的語音轉字幕元件還沒裝好（到「語音轉字幕」頁安裝）'}
        wav = _side_module('sched').mv(self, p, jid, '.wav')
        J = self.__dict__.setdefault('_hlp_j', {})
        for k in [k for k, v in J.items() if time.time() - float(v.get('t') or 0) > 6 * 3600]: J.pop(k, None)
        J[jid] = dict({'st': 'wait', 'pct': 0, 't': time.time(), 'cancel': False, 'min': round(wav.stat().st_size / 32000 / 60), 'label': str(label or '')[:80]}, **meta)
        threading.Thread(target=self._hlp_run, args=(jid, wav), name='TikLiveHelperStt', daemon=True).start()
        return {'ok': True}

    def _hlp_cap_set(self, v, _from_sb):
        try: v = max(10 if _from_sb else 20, min(100, int(v)))
        except Exception: return {'ok': False, 'message': '數字不對'}
        try:
            p = Path(PACKAGE_ROOT) / '_DB_SSD' / 'helper_cap.json'; p.parent.mkdir(parents=True, exist_ok=True)
            try: d0 = json.loads(p.read_text(encoding='utf-8'))                  # V1.4.32 留著其他設定（玩遊戲時的上限）
            except Exception: d0 = {}
            d0['cap'] = v; p.write_text(json.dumps(d0), encoding='utf-8')
        except Exception as ex: return {'ok': False, 'message': f'存不了：{ex}'}
        if not _from_sb: self._sb_write(v)                                      # V1.4.67 共用總上限：我拉的 → 寫 budget.json，SortCut 跟上
        return {'ok': True, 'message': '不限制（全速）' if v >= 100 else f'這台 TikLive＋SortCut 加起來最多 {v}%（兩邊都在跑時各一半）'}

    def _hlp_pids(self):
        """這個程式自己＋它開的子行程（whisper、FFmpeg…，兩層）."""
        me = os.getpid(); out = {me}
        if os.name != 'nt': return out
        try:
            k = ctypes.windll.kernel32
            class PE(ctypes.Structure): _fields_ = [('dwSize', ctypes.c_ulong), ('cntUsage', ctypes.c_ulong), ('th32ProcessID', ctypes.c_ulong), ('th32DefaultHeapID', ctypes.c_size_t), ('th32ModuleID', ctypes.c_ulong), ('cntThreads', ctypes.c_ulong), ('th32ParentProcessID', ctypes.c_ulong), ('pcPriClassBase', ctypes.c_long), ('dwFlags', ctypes.c_ulong), ('szExeFile', ctypes.c_wchar * 260)]
            k.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
            h = k.CreateToolhelp32Snapshot(2, 0); e = PE(); e.dwSize = ctypes.sizeof(PE); par = {}
            try:
                ok = k.Process32FirstW(ctypes.c_void_p(h), ctypes.byref(e))
                while ok: par[e.th32ProcessID] = e.th32ParentProcessID; ok = k.Process32NextW(ctypes.c_void_p(h), ctypes.byref(e))
            finally: k.CloseHandle(ctypes.c_void_p(h))
            for _ in range(2):
                for pid, pp in par.items():
                    if pp in out and pid != pp: out.add(pid)
        except Exception: pass
        return out

    def _hlp_usage(self):
        """每 2 秒算一次（快取）：TikLive 自己用的 vs 整台的."""
        U = self.__dict__.setdefault('_hlp_u', {}); now = time.time()
        self.__dict__['_hlp_u_want'] = now                                      # 有人在看（或在限速）才去算顯示卡
        if now - float(U.get('t') or 0) < 2 and U.get('d'): return U['d']
        sm = (getattr(self, 'sysmon', None).data or {}) if getattr(self, 'sysmon', None) else {}
        d = {'cpu_all': sm.get('cpu'), 'ram_all': sm.get('ram'), 'gpu_all': max([float(g.get('use') or 0) for g in (sm.get('gpus') or [])] or [0]) if sm.get('gpus') else None}
        rc = self.__dict__.get('_hlp_rxb') or [0, now]
        d['net'] = round((rc[0] - float(U.get('rx0') or rc[0])) / max(0.5, now - float(U.get('t') or now)) / 1e6, 1) if U.get('t') else 0.0; U['rx0'] = rc[0]
        if os.name == 'nt':
            try:
                k = ctypes.windll.kernel32; ps = ctypes.windll.psapi
                class IOC(ctypes.Structure): _fields_ = [(n, ctypes.c_ulonglong) for n in ('ro', 'wo', 'oo', 'rb', 'wb', 'ob')]
                class PMC(ctypes.Structure): _fields_ = [('cb', ctypes.c_ulong), ('pf', ctypes.c_ulong)] + [(n, ctypes.c_size_t) for n in ('pws', 'ws', 'qppp', 'qpp', 'qpnp', 'qnp', 'pfu', 'ppfu')]
                k.OpenProcess.restype = ctypes.c_void_p
                cpu = 0; io = 0; ws = 0; pids = self._hlp_pids(); CP = {}
                for pid in pids:
                    h = k.OpenProcess(0x1000 | 0x0010, False, pid)
                    if not h: continue
                    try:
                        a, b, c_, u_ = (ctypes.c_ulonglong() for _ in range(4))
                        if k.GetProcessTimes(ctypes.c_void_p(h), ctypes.byref(a), ctypes.byref(b), ctypes.byref(c_), ctypes.byref(u_)): cpu += c_.value + u_.value; CP[pid] = c_.value + u_.value
                        o = IOC()
                        if k.GetProcessIoCounters(ctypes.c_void_p(h), ctypes.byref(o)): io += o.rb + o.wb
                        m = PMC(); m.cb = ctypes.sizeof(PMC)
                        if ps.GetProcessMemoryInfo(ctypes.c_void_p(h), ctypes.byref(m), m.cb): ws += m.ws
                    finally: k.CloseHandle(ctypes.c_void_p(h))
                if U.get('t'):
                    dt = max(0.5, now - float(U['t'])); ncpu = os.cpu_count() or 1
                    O = U.get('cp')                                               # V1.5.83 一個一個程式算：以前是全部加起來相減，有一個子程式結束，總數變小就算成 0（調度畫面寫 TikLive 只用 1%）
                    dc = sum(max(0, v - O.get(q, 0)) for q, v in CP.items()) if O is not None else cpu - float(U.get('cpu0') or cpu)
                    d['cpu'] = round(min(100.0, max(0.0, dc / 1e7 / dt / ncpu * 100)), 1)
                    d['disk'] = round(max(0.0, (io - float(U.get('io0') or io)) / dt / 1e6), 1)
                U['cpu0'] = cpu; U['io0'] = io; U['cp'] = CP
                class MS(ctypes.Structure): _fields_ = [('l', ctypes.c_ulong), ('ld', ctypes.c_ulong), ('tp', ctypes.c_ulonglong), ('ap', ctypes.c_ulonglong), ('tf', ctypes.c_ulonglong), ('af', ctypes.c_ulonglong), ('tv', ctypes.c_ulonglong), ('av', ctypes.c_ulonglong), ('ae', ctypes.c_ulonglong)]
                ms = MS(); ms.l = ctypes.sizeof(MS); k.GlobalMemoryStatusEx(ctypes.byref(ms))
                d['ram'] = round(ws / max(1, ms.tp) * 100, 1); d['ram_gb'] = round(ws / 1e9, 1)
                d['gpu'] = self._hlp_gpu_mine(pids)
                try:
                    dv = str(self._hlp_jdir().drive or '').upper(); d['drv'] = dv
                    d['drv_busy'] = round(float((sm.get('disk_busy') or {}).get(dv) or 0))
                except Exception: pass
            except Exception as ex: d['err'] = str(ex)[:80]
        U['t'] = now; U['d'] = d
        return d

    def _hlp_gpu_mine(self, pids):
        """Windows 的效能計數器「GPU Engine」：每個行程、每種引擎的使用率（工作管理員也是看這個）；加總我們的行程、取最忙的引擎."""
        try:
            pe = (getattr(self, 'sysmon', None).data or {}).get('gpu_pe') if getattr(self, 'sysmon', None) else None
            if pe is not None:                                                  # 電腦效能那邊本來就每 2 秒在讀，直接用
                eng = {}
                for (pid, et), v in pe.items():
                    if pid in pids: eng[et] = eng.get(et, 0.0) + v
                return round(min(100.0, max(eng.values() or [0.0])), 1)
        except Exception: pass
        G = self.__dict__.setdefault('_hlp_pdh', {})
        try:
            pdh = ctypes.WinDLL('pdh')
            if not G.get('q') or time.time() - float(G.get('t0') or 0) > 60:      # 每分鐘重開（新開的 whisper 才數得到）
                if G.get('q'):
                    try: pdh.PdhCloseQuery(ctypes.c_void_p(G['q']))
                    except Exception: pass
                q = ctypes.c_void_p(); c = ctypes.c_void_p()
                if pdh.PdhOpenQueryW(None, 0, ctypes.byref(q)) != 0: return None
                if pdh.PdhAddEnglishCounterW(q, '\\GPU Engine(*)\\Utilization Percentage', 0, ctypes.byref(c)) != 0: pdh.PdhCloseQuery(q); return None
                pdh.PdhCollectQueryData(q); G.update(q=q.value, c=c.value, t0=time.time()); return G.get('last')
            q = ctypes.c_void_p(G['q']); c = ctypes.c_void_p(G['c'])
            if pdh.PdhCollectQueryData(q) != 0: return G.get('last')
            sz = ctypes.c_ulong(0); n = ctypes.c_ulong(0)
            pdh.PdhGetFormattedCounterArrayW(c, 0x200, ctypes.byref(sz), ctypes.byref(n), None)
            if not sz.value: return G.get('last')
            buf = ctypes.create_string_buffer(sz.value)
            if pdh.PdhGetFormattedCounterArrayW(c, 0x200, ctypes.byref(sz), ctypes.byref(n), buf) != 0: return G.get('last')
            arr = ctypes.cast(buf, _pdh_types()[2]); eng = {}
            for i in range(n.value):
                nm = arr[i].name or ''; m = re.match(r'pid_(\d+)_.*engtype_(.+)$', nm)
                if m and int(m.group(1)) in pids: eng[m.group(2)] = eng.get(m.group(2), 0.0) + float(arr[i].v.dbl or 0)
            G['last'] = round(min(100.0, max(eng.values() or [0.0])), 1)
            return G['last']
        except Exception: return G.get('last')

    def _hlp_game(self):
        """V1.4.32 3060 有全螢幕遊戲／全螢幕程式在前面（Windows 的「請勿打擾」判斷：QUNS_BUSY／D3D 全螢幕／簡報）；10 秒快取."""
        c = self.__dict__.get('_hlp_game_c')
        if c and time.time() - c[0] < 10: return c[1]
        g = False
        if os.name == 'nt':
            try:
                import ctypes; v = ctypes.c_int(0)
                if ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(v)) == 0: g = v.value in (2, 3, 4)
            except Exception: g = False
        self.__dict__['_hlp_game_c'] = (time.time(), g); return g

    def _hlp_gtemp(self):
        """V1.4.32 顯示卡溫度（nvidia-smi；1 分鐘快取；讀不到＝None）."""
        c = self.__dict__.get('_hlp_gt_c')
        if c and time.time() - c[0] < 60: return c[1]
        t = None
        try:
            rw_ = _nvml_rows()                                                  # V1.6.48 直接問驅動：以前每分鐘開一次 nvidia-smi，關機剛好碰到就跳錯誤
            if rw_: t = max((int(x[2]) for x in rw_ if str(x[2]).isdigit()), default=None)
            ex = None if rw_ else shutil.which('nvidia-smi') or (r'C:\Windows\System32\nvidia-smi.exe' if os.name == 'nt' else None)
            if ex and Path(ex).exists():
                o = subprocess.run([ex, '--query-gpu=temperature.gpu', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=5,
                                   creationflags=0x08000000 if os.name == 'nt' else 0)
                t = max(int(x.strip()) for x in o.stdout.splitlines() if x.strip().isdigit())
        except Exception: t = None
        self.__dict__['_hlp_gt_c'] = (time.time(), t); return t

    def _hlp_cap_eff(self):
        """V1.4.32 現在真的用的上限：你設的、玩遊戲時的上限（預設 40%）、顯示卡 83°C 以上（50%）取最小；回 (上限, 原因).
        V1.4.67 共用總上限（試算表「對接」第六段）：SortCut 也在跑（sortcut.json want、60 秒內）→ TikLive 只拿一半."""
        cap = self._hlp_cap(); why = ''
        try: cs_ = _side_module('sched').cap(self); sp_ = _side_module('sched').peer(self, 'SortCut')   # V1.5.53 🚦 調度開著：照中央給的（跟拉桿取小的）；SortCut 也接上中央就不用舊的「一人一半」
        except Exception: cs_ = None; sp_ = False
        if cs_: cap, why = cs_                                                  # V1.5.56 調度開著＝聽中央的（舊的拉桿已經拿掉，不再拿它來比）；遊戲、太熱一樣會再往下降
        sc = (self.__dict__.get('_sb') or {}).get('sc')
        if not cs_ and not sp_ and sc and sc.get('want') and time.time() - float(sc.get('t') or 0) < 60 and self._sb_want():
            cap = max(10, int(cap / 2)); why = f'SortCut 也在跑，總上限分一半 → TikLive {cap}%'
        try: d = json.loads((Path(PACKAGE_ROOT) / '_DB_SSD' / 'helper_cap.json').read_text(encoding='utf-8'))
        except Exception: d = {}
        gc = max(10, min(100, int(d.get('game', 40)))) if str(d.get('game', 40)).isdigit() else 40
        if gc < 100 and self._hlp_game() and gc < cap: cap = gc; why = f'有全螢幕遊戲／程式，先降到 {gc}%'
        t = self._hlp_gtemp()
        if t is not None and t >= 83 and cap > 50: cap = 50; why = f'顯示卡 {t}°C 太熱，先降到 50%'
        return cap, why

    def _hlp_joblog(self, x):
        """V1.4.13 幫手做完一件就記一行（_DB_SSD\\helper_log.jsonl，留 30 天）：之後可以看一小時／一天做了多少、卡在哪."""
        try:
            p = Path(PACKAGE_ROOT) / '_DB_SSD' / 'helper_log.jsonl'; p.parent.mkdir(parents=True, exist_ok=True)
            e = {'t': round(time.time()), 'k': x.get('kind', 'stt'), 'st': x.get('st'), 'label': x.get('label', ''), 'gb': x.get('gb'), 'min': x.get('min') or (round(float(x.get('dur') or 0) / 60, 1) if x.get('dur') else None),   # V1.5.23 精華／AI 也記影片多長（算倍速）
                 'secs': round(time.time() - float(x.get('t1') or x.get('t') or time.time())), 'wait': round(float(x.get('t1') or x.get('t') or 0) - float(x.get('t') or 0)), 'msg': str(x.get('msg') or '')[:120]}
            with open(p, 'a', encoding='utf-8') as f: f.write(json.dumps(e, ensure_ascii=False) + '\n')
            if p.stat().st_size > 3 << 20:
                L = [l for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]
                keep = [l for l in L if time.time() - float((json.loads(l) or {}).get('t') or 0) < 30 * 86400][-20000:]
                tp = p.with_suffix('.tmp'); tp.write_text('\n'.join(keep) + '\n', encoding='utf-8'); os.replace(tp, p)
            self.__dict__.pop('_hlp_sum_c', None)
        except Exception: pass

    def _hlp_sum(self):
        """一小時內、今天做了多少（30 秒快取）."""
        c = self.__dict__.get('_hlp_sum_c')
        if c and time.time() - c[0] < 30: return c[1]
        o = {'h1': {'stt': 0, 'min': 0, 'jh': 0, 'gb': 0.0, 'err': 0}, 'd1': {'stt': 0, 'min': 0, 'jh': 0, 'gb': 0.0, 'err': 0},
             'hr': [[0, 0] for _ in range(24)], 'hr0': datetime.now().hour,           # V1.4.31 最近 24 小時每小時 [轉字幕, 精華]（最後一格＝這個小時）
             'hrv': [[0, 0.0, 0, 0, 0, 0.0, 0, 0, 0, 0.0, 0.0] for _ in range(24)]}    # V1.5.23 再加 [9 精華影片分鐘, 10 AI 影片分鐘]：算倍速            # V1.5.21 再加 [6 字幕秒, 7 精華秒, 8 AI 秒]：算每小時忙幾 %、閒幾 %                    # V1.5.19 每小時 [字幕分鐘, 精華 GB, 字幕場, 精華場, AI 場, AI GB]（看份量不是看支數）
        try:
            p = Path(PACKAGE_ROOT) / '_DB_SSD' / 'helper_log.jsonl'; now = time.time()
            t0 = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
            for l in (p.read_text(encoding='utf-8').splitlines()[-5000:] if p.exists() else []):
                try: e = json.loads(l)
                except Exception: continue
                t = float(e.get('t') or 0)
                hb = int((datetime.now().replace(minute=0, second=0, microsecond=0).timestamp() + 3600 - t) // 3600)
                if 0 <= hb < 24 and e.get('st') != 'err':
                    o['hr'][23 - hb][1 if e.get('k') == 'jh' else 0] += 1
                    V_ = o['hrv'][23 - hb]; k_ = e.get('k') or 'stt'; sc_ = max(0, int(e.get('secs') or 0))
                    if k_ == 'stt': V_[0] += int(e.get('min') or 0); V_[2] += 1; V_[6] += sc_
                    elif k_ == 'jh': V_[1] = round(V_[1] + float(e.get('gb') or 0), 2); V_[3] += 1; V_[7] += sc_; V_[9] = round(V_[9] + float(e.get('min') or 0), 1)
                    elif k_ in ('ai', 'aiurl', 'pre'): V_[4] += 1; V_[5] = round(V_[5] + float(e.get('gb') or 0), 2); V_[8] += sc_; V_[10] = round(V_[10] + float(e.get('min') or 0), 1)
                if now - t < 86400 and e.get('st') != 'err' and float(e.get('min') or 0) > 0 and str(e.get('k') or 'stt') in ('jh', 'ai', 'aiurl', 'pre', 'stt'):      # V1.6.22 調度的每一張卡：最近 24 小時 [幾件, 影片幾分鐘, 花幾秒]
                    F_ = o.setdefault('fs', {}).setdefault(_side_module('sched').KIND[str(e.get('k') or 'stt')], [0, 0.0, 0]); F_[0] += 1; F_[1] = round(F_[1] + float(e['min']), 1); F_[2] += max(1, int(e.get('secs') or 0))
                if now - t < 86400 and e.get('st') == 'err' and not re.search('取消|先停|放掉|換人做', str(e.get('msg') or '')):      # V1.6.29 最近 24 小時真的失敗幾件（自己取消、先停的不算）
                    fk_ = _side_module('sched').KIND.get(str(e.get('k') or 'stt'), 'stt'); fe_ = o.setdefault('fe', {}); fe_[fk_] = fe_.get(fk_, 0) + 1
                if now - t < 86400:                                             # V1.5.11 最近 24 小時各種工作各做了幾件（效能頁的「誰做了什麼」）
                    k24_ = o.setdefault('k24', {}); kk_ = 'err' if e.get('st') == 'err' else str(e.get('k') or 'stt'); k24_[kk_] = k24_.get(kk_, 0) + 1
                for key, ok in (('h1', now - t < 3600), ('d1', t >= t0)):
                    if not ok: continue
                    D = o[key]
                    if e.get('st') == 'err': D['err'] += 1; continue
                    if e.get('k') == 'jh': D['jh'] += 1; D['gb'] = round(D['gb'] + float(e.get('gb') or 0), 2)
                    else: D['stt'] += 1; D['min'] += int(e.get('min') or 0)
        except Exception: pass
        self.__dict__['_hlp_sum_c'] = (time.time(), o)
        return o

    def _hlp_cap_guard(self, ctx, x):
        """轉字幕（whisper）時：超過上限就暫停它一小段（跟背景轉字幕的節流一樣的做法）."""
        if os.name != 'nt': return
        try:
            nt = ctypes.windll.ntdll; t0 = time.time(); lp = -1; lt = time.time()
            while x.get('st') in ('run', 'wait') and time.time() - t0 < 6 * 3600:
                p = ctx.get('proc')
                if p is None: time.sleep(1); lt = time.time(); continue
                if x.get('pct') != lp: lp = x.get('pct'); lt = time.time()
                elif time.time() - lt > 900:                                    # V1.4.13 卡住：15 分鐘進度都沒動 → 取消（1060 那邊會改自己轉）
                    x['msg'] = '卡住 15 分鐘沒進度，取消了（1060 會自己轉這場）'; ctx['cancel'] = True
                    try: p.kill()
                    except Exception: pass
                    try: self._wd_log('🤝 ' + x['msg'] + f"：{x.get('label', '')}")
                    except Exception: pass
                    break
                if _side_module('sched').job_hold(self, x):                     # V1.5.67 🚦 調度叫這個功能先停：整個停在原地（以前只是走走停停），放行就接著跑
                    yo_ = time.time(); h = ctypes.c_void_p(int(p._handle)); _kill_job_add(p); nt.NtSuspendProcess(h)      # 程式要是這時候當掉，它跟著結束，不會留一個停住的佔著顯示卡
                    try:
                        while _side_module('sched').job_hold(self, x) and not x.get('cancel') and not ctx.get('cancel') and not _app_closing() and p.poll() is None:
                            time.sleep(1)
                            if not _side_module('sched').you(self): yo_ = time.time()
                            elif time.time() - yo_ >= 20: ctx['redo'] = 1; p.kill(); return      # V1.6.59 使用者在玩遊戲：顯示記憶體還給他，用完這場重轉
                    finally: nt.NtResumeProcess(h)
                    lt = time.time()
                    if x.get('cancel') or ctx.get('cancel') or _app_closing():
                        ctx['cancel'] = True
                        try: p.kill()
                        except Exception: pass
                        break
                    continue
                ov = _side_module('sched').over(self, x, p.pid)                 # V1.6.29 看它自己有沒有超過它那一份
                if ov > 0:
                    h = ctypes.c_void_p(int(p._handle)); nt.NtSuspendProcess(h)
                    try: time.sleep(min(0.9, 0.2 + ov))
                    finally: nt.NtResumeProcess(h)
                time.sleep(1)
        except Exception: pass

    def _hlp_run(self, jid, wav):
        J = self.__dict__.setdefault('_hlp_j', {}); x = J.get(jid) or {}; lk = self.__dict__.setdefault('_hlp_rl', threading.Lock())
        es = None; x['step'] = '排隊，等前一場轉完'                             # V1.4.27 卡片寫每一步
        try:
            with lk:                                                            # 一次辨識一個（第二個在旁邊等、順便收檔）
                while _side_module('sched').job_hold(self, x) and not x.get('cancel') and not _app_closing(): time.sleep(1)   # V1.5.67 🚦
                if x.get('cancel'): x['st'] = 'err'; x['msg'] = x.get('why') or '取消了'; return
                x['st'] = 'run'; x['t1'] = time.time(); x['step'] = '載入模型'
                if os.name == 'nt':
                    try: import ctypes; es = ctypes.windll.kernel32; es.SetThreadExecutionState(0x80000000 | 0x00000001)   # 辨識中不要睡著
                    except Exception: es = None
                c = self._stt_cfg(); model = _stt_model_path(c['model']); base = wav.with_suffix('')
                gx = _stt_exe_cuda() if c.get('gpu') else None; exe = gx or _stt_exe()
                x['dev'] = '顯示卡' if gx else 'CPU'; x['step'] = f"載入模型（用{x['dev']}）"
                vad = _stt_vad_path(); extra = ['-mc', '0', '-sns'] + (['--vad', '-vm', _stt_short(vad)] if vad.exists() else [])
                cmd = lambda ex_: [str(exe), '-m', _stt_short(model), '-f', _stt_short(wav), '-l', 'zh', '-t', str(4 if gx else max(1, int(c['threads']))), '-osrt', '-of', _stt_short(base, dir_only=True), '-pp'] + (extra if ex_ else [])
                def wl(ln):
                    m = re.search(r'progress\s*=\s*(\d+)%', ln)
                    if m: x['pct'] = int(m.group(1)); x['step'] = f"轉字幕中（用{x.get('dev', '')}）" + (' · 超過上限，放慢' if self._hlp_over() > 0 else '')
                srt = base.with_suffix('.srt')
                while True:
                    ctx = {'lane': 'fg', 'cancel': False}; x['ctx'] = ctx
                    threading.Thread(target=self._hlp_cap_guard, args=(ctx, x), name='TikLiveHlpCap', daemon=True).start()   # V1.4.13 超過你設的上限就讓它停一下
                    rc = self._stt_run(cmd(True), wl, low=False, ctx=ctx)
                    if not ctx.get('redo'): break
                    while _side_module('sched').job_hold(self, x) and not x.get('cancel') and not _app_closing(): time.sleep(1)      # V1.6.59 讓給使用者玩遊戲：等他用完，這場重轉
                    if x.get('cancel') or _app_closing(): x['st'] = 'err'; x['msg'] = x.get('why') or '取消了'; return
                    x['pct'] = 0
                if (rc != 0 or not srt.exists()) and not ctx.get('cancel'): rc = self._stt_run(cmd(False), wl, low=False, ctx=ctx)
                if rc != 0 or not srt.exists(): x['st'] = 'err'; x['msg'] = x.get('why') or f'辨識失敗（代碼 {rc}）'; return
                x['srt'] = srt.read_text(encoding='utf-8', errors='replace'); x['st'] = 'done'; x['pct'] = 100; x['end'] = time.time(); x['step'] = '做完，等 1060 來拿字幕'
                try: srt.unlink()
                except Exception: pass
                try: self._wd_log(f'🤝 幫別台轉字幕：{wav.stat().st_size / 32000 / 60:.0f} 分鐘的聲音，花 {(time.time() - float(x.get("t") or time.time())) / 60:.1f} 分鐘')
                except Exception: pass
        except Exception as ex: x['st'] = 'err'; x['msg'] = x.get('why') or str(ex)[:160]
        finally:
            if x.get('st') == 'run': x['st'] = 'err'
            x.setdefault('end', time.time()); self._hlp_joblog(x)
            try: wav.unlink()
            except Exception: pass
            if es is not None:
                try: es.SetThreadExecutionState(0x80000000)
                except Exception: pass

    def _hlp_run_jh(self, jid, mp4, ff):
        """幫手這邊：一次看一支（另一支在旁邊收檔），看完把動作數字留著等那邊來拿，影片馬上刪."""
        import base64
        J = self.__dict__.setdefault('_hlp_j', {}); x = J.get(jid) or {}; lk = self.__dict__.setdefault('_hlp_jl', threading.Lock()); es = None
        x['step'] = '抓第一張圖'
        try: x['dur'] = float(ffmpeg_info(ff, mp4, timeout=30)[3] or 0)        # V1.4.20 影片多長（算看到幾 %）
        except Exception: x['dur'] = 0
        try:                                                                    # V1.4.13 收到的影片先抓一張圖（排隊清單看得到是哪一場）
            td = self._hlp_jdir() / 'thumbs'; td.mkdir(parents=True, exist_ok=True); tj = td / f'{jid}.jpg'
            subprocess.run([ff, '-v', 'error', '-y', '-ss', '30', '-i', str(mp4), '-frames:v', '1', '-vf', 'scale=320:-2', str(tj)], timeout=30, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **self._experiment_no_window_kwargs())
            if tj.exists(): x['thumb'] = 1
            for old in sorted(td.glob('*.jpg'), key=lambda q: q.stat().st_mtime)[:-40]:
                try: old.unlink()
                except Exception: pass
        except Exception: pass
        lk2 = self.__dict__.setdefault('_hlp_jl2', threading.Lock()); got = None; y = None; x['step'] = '排隊，等前一支看完'
        x['lkq'] = 1; Q_ = _side_module('sched')
        try:
            while got is None and not x.get('cancel'):                          # V1.4.13 第二條：TikLive 自己用不到一半（也沒超過上限）就同時看第二支
                if Q_.job_hold(self, x) or not Q_.job_turn(self, x): time.sleep(2); continue   # V1.5.67 🚦 被叫停、或有排在前面的功能在等：先不拿
                if lk.acquire(False): got = lk; break
                try: u_ = self._hlp_usage(); spare = max(float(u_.get('cpu') or 0), _side_module('gpus').load(self, u_, _side_module('gpus').want(self, 'ai'))) < min(60.0, self._hlp_cap() * 0.7)
                except Exception: spare = False
                if spare and lk2.acquire(False): got = lk2; x['lane2'] = 1; break
                time.sleep(2)
        finally: x.pop('lkq', None)                                             # 不管怎麼離開都拿掉「在排隊」的記號（不然後面的功能會一直讓它）
        if got is None: got = threading.Lock(); got.acquire()
        def go_(ts=0):                                                          # 看動作時每 2 秒問一次：True＝取消、'pz'＝停在原地（V1.5.67 🚦）、False＝繼續
            self._hlp_jh_prog(x, ts); Q2_ = _side_module('sched')
            if y is not None: x['mp'] = x.get('pct'); x['ai_p'] = y.get('pct') or 0; x['ai_s'] = y.get('step') or '🤖 AI 準備中'; x['pct'] = round(float(x.get('mp') or 0) * 0.06 + float(x['ai_p']) * 0.94, 1)      # V1.6.29 兩半各自的進度；整支＝看動作 6%＋AI 94%
            if x.get('cancel'): return True
            if Q2_.job_hold(self, x): return True if x.get('cancel') else 'pz'
            ov_ = Q2_.over(self, x)
            if ov_ > 0: time.sleep(min(3.0, 0.5 + ov_ * 2))
            return bool(x.get('cancel'))
        try:
            with Q_.keep(x, got):                                               # V1.5.68 停在原地的時候位子讓出來，別的功能可以先看
                if x.get('cancel'): x['st'] = 'err'; x['msg'] = x.get('why') or '取消了'; return
                x['st'] = 'run'; x['t1'] = time.time(); x['step'] = '開始看動作'; x['tsp'] = {'q': round(time.time() - float(x.get('t') or time.time())), 'dur': round(float(x.get('dur') or 0))}
                if os.name == 'nt':
                    try: es = ctypes.windll.kernel32; es.SetThreadExecutionState(0x80000000 | 0x00000001)   # 看的時候不要睡著
                    except Exception: es = None
                y = None; t_ai = time.time()
                hA_ = any(a.get('hold') for a in _side_module('sched').job_fn(self, {'kind': 'ai'}))   # V1.5.67 🚦 「AI 看跳舞」正按著先停：這支只看動作，AI 之後補
                if str(x.get('ai') or '') == '1' and self._ai_exe() and not hA_:  # V1.5.34 🤖 AI 跟看動作同時做（以前看完動作才開始）
                    y = {'cancel': False, 'sing': x.get('sing'), 'kind': 'ai', 'kind2': 'jh', 'up': x}   # V1.5.67 🚦 AI 那一半：「AI 看跳舞」或「看動作」其中一個被叫停就停
                    def ai_run_(y=y):
                        try: y['r'] = self._hlp_ai_scan(y, mp4, ff, auto=True, dur=float(x.get('dur') or 0))
                        except Exception as e_: y['ai_err'] = str(e_)[:160]
                        y['secs'] = round(time.time() - t_ai)
                    yt = threading.Thread(target=ai_run_, name='TikLiveHlpAi', daemon=True); yt.start()
                R = self._jh_scan_file(ff, mp4, 0, helper=go_)                    # V1.4.13 超過你設的上限就慢下來
                if R is None:
                    if y: y['cancel'] = True; yt.join(20)
                    x['st'] = 'err'; x['msg'] = (x.get('why') or '取消了') if x.get('cancel') else '看到一半停了'; return
                x['tsp']['s'] = round(time.time() - x['t1'])
                x['res'] = [list(r[:-1]) + [base64.b64encode(bytes(r[-1])).decode('ascii') if isinstance(r[-1], (bytes, bytearray)) else None] for r in R]
                if y:                                                           # V1.4.35 🤖 同一支影片給 AI 看（找人、姿勢、CLIP、節拍）
                    x['kind2'] = 'ai'; x['mp'] = 100                            # 動作看完了、只剩 AI 那一半：它被叫停時位子也讓出來（這支的動作結果留著，不放掉）
                    while yt.is_alive():
                        _side_module('sched').job_hold(self, x, drop=False)
                        x['ai_p'] = y.get('pct') or 0; x['ai_s'] = x['step'] = y.get('step') or '🤖 AI'; x['pct'] = round(6 + float(x['ai_p']) * 0.94, 1); y['cancel'] = bool(y.get('cancel') or x.get('cancel')); yt.join(1)
                    x['ai_res'] = y.get('r'); x['tsp']['a'] = y.get('secs'); x['tsp']['af'] = y.get('ai_fast'); x['tsp']['sg'] = dict(sorted(((k, round(v)) for k, v in (y.get('ai_st') or {}).items() if v >= 20), key=lambda z: -z[1])[:7])
                    if not y.get('ai_fast') and self.__dict__.get('_ai_fast_why'): x['tsp']['fw'] = str(self.__dict__['_ai_fast_why'])[:100]      # V1.6.30 加速版為什麼沒用到（1060 的紀錄看得到）
                    if y.get('ai_err'): x['ai_err'] = y['ai_err']; x['tsp']['ae'] = str(y['ai_err'])[:120]
                elif hA_: x['tsp']['ae'] = '效能調度按了先停「AI 看跳舞」（之後補）'
                elif str(x.get('ai') or '') != '1': x['tsp']['ae'] = '1060 沒叫它看（AI 元件還沒好、或在效能調度按了先停）'
                else: x['tsp']['ae'] = '3060 沒有 AI 元件（正在裝？）'
                x['st'] = 'done'; x['pct'] = 100; x['end'] = time.time(); x['step'] = f'做完 {len(R)} 張，等 1060 來拿結果'
                try: self._wd_log(f'🤝 幫別台看精華動作：{x.get("gb")} GB，{len(R)} 張，花 {(time.time() - float(x.get("t") or time.time())) / 60:.1f} 分鐘')
                except Exception: pass
        except Exception as ex: x['st'] = 'err'; x['msg'] = str(ex)[:160]
        finally:
            if x.get('st') == 'run': x['st'] = 'err'
            x.setdefault('end', time.time()); self._hlp_joblog(x)
            try: mp4.unlink()
            except Exception: pass
            if es is not None:
                try: es.SetThreadExecutionState(0x80000000)
                except Exception: pass

    def _hlp_jh_prog(self, x, ts):
        """V1.4.20 看動作的進度：看到第幾秒／全長（使用者 12/11：「我看不到他現在在干嘛…收檔中了，做完他就直接寫做完」）."""
        try:
            d = float(x.get('dur') or 0); ts = float(ts or 0)
            if d > 0 and ts > 0: x['pct'] = round(min(99.0, ts / d * 100), 1)
            x['step'] = '看動作中' + (f'（看到 {int(ts // 60)} 分 {int(ts % 60)} 秒' + (f'／共 {int(d // 60)} 分）' if d > 0 else '）') if ts > 0 else '')
            if self._hlp_over() > 0: x['step'] += ' · 超過上限，放慢'
        except Exception: pass

    def _ai_info(self, fresh):
        """元件版本、用顯示卡還是 CPU（跑一次 `tlm_ai info`，10 分鐘快取；背景跑，不卡畫面）."""
        S = self._ai_st(); ex = self._ai_exe()
        if not ex: S['info'] = None; return None
        if S.get('info') and not fresh and time.time() - float(S.get('info_t') or 0) < 600: return S['info']
        if S.get('info_run'): return S.get('info')
        def run():
            S['info_run'] = True
            try:
                r = subprocess.run([str(ex), 'info'], capture_output=True, text=True, errors='replace', timeout=120, **_no_window_kwargs())
                L_ = (r.stdout or '').strip().splitlines()
                if not L_: raise RuntimeError('元件沒有回應（檔案不完整？）' + ((' ' + (r.stderr or '').strip().splitlines()[-1][:150]) if (r.stderr or '').strip() else ''))   # V1.4.53 以前只會說 list index out of range
                S['info'] = json.loads(L_[-1]); S['info_t'] = time.time()
            except Exception as e_: S['info'] = {'err': str(e_)[:200]}; S['info_t'] = time.time()
            finally: S['info_run'] = False
        if fresh: run()
        else: threading.Thread(target=run, name='TikLiveAiInfo', daemon=True).start()
        return S.get('info')

    def _ai_pub(self):
        S = self._ai_st(); ex = self._ai_exe(); I = self._ai_info() if ex else None
        try: vo = tuple(int(v) for v in str((I or {}).get('ver') or '0').split('.')) >= (1, 0, 1)   # 1.0.0 沒有「自己挑段落」→ 要更新
        except Exception: vo = False
        ok = bool(ex and I and I.get('ver') and vo and all((I.get('models') or {}).values()))
        return {'ok': ok, 'have': bool(ex), 'ver': (I or {}).get('ver', ''), 'dev': (I or {}).get('dev', ''), 'err': (I or {}).get('err', ''),
                'inst': S.get('inst', ''), 'msg': S.get('msg', ''), 'pct': S.get('pct', 0)}

    def _ai_install(self):
        """使用者按「安裝／更新 AI 判斷元件」才做：從這個專案的 GitHub Releases（ai-v*）下載 TikLive_AI_V*.zip（約 400 MB）解開到 tools\ai\tlm_ai. 背景做."""
        S = self._ai_st()
        if S.get('inst') == 'run': return {'ok': False, 'message': '已經在下載了'}
        S.update({'inst': 'run', 'msg': '找最新版…', 'pct': 0})
        def run():
            import urllib.request, zipfile
            d = self._ai_dir(); d.mkdir(parents=True, exist_ok=True); zp = d / '_dl.zip'
            try:
                hd = {'User-Agent': 'TikLive', 'Accept': 'application/vnd.github+json'}
                rq = urllib.request.Request(f'https://api.github.com/repos/{self.AI_REPO}/git/matching-refs/tags/ai-v', headers=hd)   # V1.4.36 先找 ai-v 標籤（程式版本發很多，releases 第一頁會被擠掉）
                tl_ = _side_module('vecs').tls()                                # V1.6.30 Windows 的憑證不一定有 GitHub 那一串
                with urllib.request.urlopen(rq, timeout=60, context=tl_) as r: TG = [str(x.get('ref', '')).rsplit('/', 1)[-1] for x in json.loads(r.read().decode('utf-8'))]
                def vk(t):
                    try: return tuple(int(x) for x in t[4:].split('.'))
                    except Exception: return (0,)
                RL = []
                for tg in sorted(TG, key=vk, reverse=True)[:3]:
                    try:
                        with urllib.request.urlopen(urllib.request.Request(f'https://api.github.com/repos/{self.AI_REPO}/releases/tags/{tg}', headers=hd), timeout=60, context=tl_) as r: RL.append(json.loads(r.read().decode('utf-8')))
                    except Exception: continue
                best = None
                for rl in RL:
                    tg = str(rl.get('tag_name') or '')
                    if not tg.startswith('ai-v'): continue
                    try: vv = tuple(int(x) for x in tg[4:].split('.'))
                    except Exception: continue
                    for asx in rl.get('assets') or []:
                        if str(asx.get('name', '')).startswith('TikLive_AI_V') and str(asx.get('name', '')).endswith('.zip') and (best is None or vv > best[0]):
                            best = (vv, asx['browser_download_url'], int(asx.get('size') or 0), tg)
                if not best: raise RuntimeError('GitHub 上還沒有 AI 元件（雲端還在打包？晚點再按）')
                S['msg'] = f'下載 {best[3]}（{best[2] / 1e6:.0f} MB）'
                rq = urllib.request.Request(best[1], headers={'User-Agent': 'TikLive'})
                with urllib.request.urlopen(rq, timeout=120, context=tl_) as r, open(zp, 'wb') as f:
                    got = 0
                    while True:
                        b = r.read(1 << 20)
                        if not b: break
                        f.write(b); got += len(b); S['pct'] = round(got / max(1, best[2]) * 100, 1)
                S['msg'] = '解壓縮…'; nd = d / '_new'; shutil.rmtree(nd, ignore_errors=True)
                with zipfile.ZipFile(zp) as z:
                    for m in z.namelist():                                       # 只解到 _new 底下（不讓壓縮檔亂寫別的地方）
                        if m.startswith('/') or '..' in m.replace('\\', '/').split('/'): raise RuntimeError('壓縮檔內容怪怪的，不解')
                    z.extractall(nd)
                old = d / 'tlm_ai'
                for od in d.glob('_old*'): shutil.rmtree(od, ignore_errors=True)
                if os.name == 'nt' and old.exists():                             # V1.4.53 卡住沒結束的舊 tlm_ai.exe 會鎖住檔案（上次就是這樣換到一半壞掉）→ 只關我們自己的 tlm_ai.exe
                    try: _side_module('singlab').a_kill(self, ['tlm_ai'], old)
                    except Exception: pass
                if old.exists():                                                 # V1.4.53 先整個改名（舊的還在跑就改不了 → 不刪任何東西、舊版照用、等一下再換），不再邊刪邊換弄壞
                    bk = d / f'_old{int(time.time())}'
                    try: os.replace(old, bk)
                    except Exception: raise RuntimeError('舊的 AI 元件正在用，換不了（舊版照常可用，等一下會自己再試）')
                try: os.replace(nd / 'tlm_ai', old)
                except Exception:
                    try: os.replace(bk, old)
                    except Exception: pass
                    raise
                shutil.rmtree(nd, ignore_errors=True)
                try: shutil.rmtree(bk, ignore_errors=True)
                except Exception: pass
                I = self._ai_info(fresh=True) or {}
                if I.get('err') or not I.get('ver'): raise RuntimeError(f"裝好了但打不開：{I.get('err') or '沒有回應'}")
                S.update({'inst': 'ok', 'msg': f"✔ 裝好了 V{I.get('ver')}（用{'顯示卡' if 'GPU' in str(I.get('dev')) else ' CPU（比較慢）'}）", 'pct': 100})
                self._wd_log(f"🤖 AI 判斷元件裝好了：V{I.get('ver')}，{I.get('dev')}")
            except Exception as ex:
                S.update({'inst': 'err', 'msg': f'沒裝成：{ex}'[:200]})
                try: self._wd_log(f'🤖 AI 判斷元件沒裝成：{ex}')
                except Exception: pass
            finally:
                try: zp.unlink()
                except Exception: pass
        threading.Thread(target=run, name='TikLiveAiInst', daemon=True).start()
        return {'ok': True, 'message': '開始下載 AI 判斷元件（約 400 MB，只要下載一次）'}

    def _ai_fast_exe(self):
        """V1.5.34 (執行檔, app/aicore.py)：用這台已經有的 tlm_sing 執行環境跑加速版（不用重新下載 1.2 GB）；沒有 → None＝用原本的 tlm_ai.
        V1.6.30 這裡只管「有沒有這個執行環境」：搜尋、找大頭照也用它. 加速版連續跑不起來要不要先停用，由看跳舞那邊自己看（以前寫在這裡，看跳舞失敗 3 次，搜尋和大頭照也跟著不能用，而且要重開程式才會好）."""
        D_ = self.__dict__
        try:
            core = Path(__file__).resolve().parent / 'aicore.py'; e0 = _side_module('singlab').a_exe(self)
            if not e0 or not core.exists(): D_['_ai_fast_why'] = '還沒裝唱歌工人' if not e0 else '少了 aicore.py'; return None
            e1 = e0.with_name('tlm_aifast' + e0.suffix)                         # 換一個名字：唱歌工人是用檔名看有沒有在跑的，不要混在一起
            if not e1.exists() or e1.stat().st_size != e0.stat().st_size: shutil.copy2(e0, e1)
            return e1, core
        except Exception as e_: D_['_ai_fast_why'] = f'執行檔複製不了（{type(e_).__name__}）'; return None

    def _hlp_ai_scan(self, x, src, ff, win, auto, thumbs, dur):
        """叫 tlm_ai 看一支影片（或 YouTube 網址）；超過效能上限、ComfyUI 在跑、玩遊戲 → 叫它暫停；取消 → 叫它停. 回結果 dict 或 None."""
        ex = self._ai_exe()
        if not ex: return None
        d = self._hlp_jdir() / 'ai'; d.mkdir(parents=True, exist_ok=True); k = os.urandom(5).hex()
        out = d / f'{k}.json'; ctl = d / f'{k}.ctl'; prog = d / f'{k}.prog'
        cmd = [str(ex), 'scan', '--ff', str(ff), '--src', str(src), '--out', str(out), '--ctl', str(ctl), '--prog', str(prog)]
        if win: cmd += ['--win', str(win)]
        if auto: cmd += ['--auto-win']
        if thumbs: cmd += ['--thumbs', str(thumbs)]
        if dur: cmd += ['--dur', str(dur)]
        if x.get('sing'):                                                       # V1.4.71 🎤 有勾唱歌的主播：AI 元件 V1.0.4 起也聽唱歌（AST）
            try: vv_ = tuple(int(z) for z in str((self._ai_pub() or {}).get('ver') or '0').split('.'))
            except Exception: vv_ = (0,)
            if vv_ >= (1, 0, 4): cmd += ['--sing']
        kw = _no_window_kwargs(low_priority=True)                               # 比一般低一點（但不是最低：要餵顯示卡）
        D_ = self.__dict__
        if D_.get('_ai_fast_v') != APP_VERSION: D_['_ai_fast_v'] = APP_VERSION; D_['_ai_fast_bad'] = 0      # V1.6.30 每次更新再給加速版試一次
        fast = None if x.get('_noai_fast') or int(D_.get('_ai_fast_bad') or 0) >= 3 else self._ai_fast_exe()      # V1.5.34 加速版：解影片、找人、關節、聽節拍同時做（數字一樣）；跑不起來自動用原本的
        if fast: kw = dict(kw, env=dict(os.environ, TLM_AI_HOME=str(ex.parent), TLM_AI_ARGS=json.dumps(cmd[1:]), TLM_AI_GL='1', TLM_AI_OPT=str(x['opt']) if x.get('opt') is not None else _side_module('ailab').opt(self))); cmd = [str(fast[0]), 'test', str(fast[1])]      # V1.6.33 TLM_AI_GL＝顯示卡一次只算一個模型：12/27 LOG 3060 上三個同時算，7 次 7 次出事（當掉 4、顯示卡裝置被重設 2、卡住 20 分鐘 1）；一次一個都順利
        def wctl(o_):
            try: tp_ = Path(str(ctl) + '.w'); tp_.write_text(json.dumps(o_), encoding='utf-8'); os.replace(tp_, ctl)
            except Exception: pass
        GP_ = _side_module('gpus'); gc_ = GP_.take(self, self._hlp_nm(), x.get('_nogc') or (), GP_.want(self, str(x.get('kind') or ''))) if fast else None; gk_ = None      # V1.6.42 兩張顯示卡：這一支給哪一張（一張卡＝None，跟以前一樣）
        if gc_: kw['env']['TLM_AI_DEV'] = str(gc_['i'])
        x['gc'] = gc_['nm'] if gc_ else ''
        if isinstance(x.get('up'), dict): x['up']['gc'] = x['gc']
        x['step'] = '🤖 AI 準備中'; x['pct'] = 0; sg_ = '--sing' in (cmd if not fast else json.loads(kw['env']['TLM_AI_ARGS'])); wk_ = None; tw_ = time.time()
        try: p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, **kw)
        except Exception as e_:
            if gc_: GP_.give(self, gc_)
            if fast:                                                            # V1.5.40 加速版連開都開不起來（被防毒擋之類）→ 一樣換回原本的
                self.__dict__['_ai_fast_bad'] = int(self.__dict__.get('_ai_fast_bad') or 0) + 1; x['_noai_fast'] = 1; D_['_ai_fast_why'] = f"打不開（{type(e_).__name__} {getattr(e_, 'winerror', None) or getattr(e_, 'errno', None) or ''}）"
                try: self._wd_log(f'🤖 加速版 AI 打不開（{str(e_)[:120]}）→ 這次用原本的')
                except Exception: pass
                return self._hlp_ai_scan(x, src, ff, win, auto, thumbs, dur)
            x['ai_err'] = str(e_)[:160]; return None
        _side_module('sched').box(self, p)                                      # V1.5.79 CPU 照調度分的份量，Windows 自己擋
        yo_ = 0.0; t0 = time.time(); tq = 0.0; pz = False; hd = ''; SC_ = x['ai_st'] = {}; l_ = t0
        try:
            while p.poll() is None:
                time.sleep(1)
                if not hd: self.__dict__['_hlp_ai_on'] = time.time()            # V1.5.42 告訴唱歌的工人：現在在看跳舞；V1.5.68 被調度叫停的時候不算（不然唱歌也在等它，兩邊都不動）
                if time.time() - tq > 5:                                        # 5 秒看一次要不要讓路
                    tq = time.time(); _side_module('sched').box(self)
                    try: cq = 0 if _side_module('sched').ruled(self, 'ComfyRemote') else self._hlp_comfy_q() or 0      # V1.5.70 中央在管：ComfyUI 要不要讓由中央決定
                    except Exception: cq = 0
                    hd = _side_module('sched').job_hold(self, x)                # V1.5.67 🚦 這個功能被叫停
                    gm_ = GP_.move(self, gc_) if gc_ and not x.get('cancel') else ''      # V1.6.43 這張卡調成 0%、或實驗室要用：換到另一張重做；沒有另一張就停在原地
                    if gm_ == 'go' and not hd:
                        p.kill(); p.wait(20); GP_.give(self, gc_); g0_ = gc_['nm']; gc_ = None
                        try: self._wd_log(f'🤖 {g0_} 讓出來（實驗室要用，或你調成 0%）→ 這支換另一張卡重做')
                        except Exception: pass
                        return self._hlp_ai_scan(x, src, ff, win, auto, thumbs, dur)
                    if gm_ and gm_ != 'go' and not hd: hd = gm_
                    yo_ = (yo_ or time.time()) if hd and _side_module('sched').you(self) else 0.0      # V1.6.59 使用者在玩遊戲：20 秒還在用 → 關掉程式把顯示記憶體還給他，用完再重看這一步
                    if yo_ and time.time() - yo_ >= 20 and not x.get('cancel'):
                        p.kill(); p.wait(20)
                        if gc_: GP_.give(self, gc_); gc_ = None
                        while _side_module('sched').job_hold(self, x) and not x.get('cancel') and not _app_closing(): time.sleep(1)
                        if x.get('cancel') or _app_closing(): return None
                        return self._hlp_ai_scan(x, src, ff, win, auto, thumbs, dur)
                    pz = bool(hd or _side_module('sched').over(self, x, p.pid) > 0 or cq > 0)      # V1.6.29 只看 AI 自己那一份：以前轉字幕用滿了，AI 就一直停著等
                    wctl({'pause': pz, 'cancel': bool(x.get('cancel'))})
                try: pr = json.loads(prog.read_text(encoding='utf-8'))
                except Exception: pr = {}
                if pr:
                    if (pr.get('stage'), pr.get('pct')) != wk_: wk_ = (pr.get('stage'), pr.get('pct')); tw_ = time.time()
                    x['pct'] = max(float(x.get('pct') or 0), _side_module('sched').ai_tot(pr.get('stage'), pr.get('pct'), sg_))      # V1.6.29 整支做到幾 %（以前每一步都從 0 走到 99）
                    x['step'] = f"🤖 AI {pr.get('stage', '')} {round(float(pr.get('pct') or 0))}%" + (f' · 🚦 停在原地：{hd}' if hd else ' · 讓路中（ComfyUI／超過上限）' if pz else '')
                n_ = time.time(); k_ = '停著（' + hd[:16] + '）' if hd else '停著（超過自己那一份）' if pz else re.sub(r'[^\u4e00-\u9fff]', '', str(pr.get('stage') or '')) or '準備'; SC_[k_] = SC_.get(k_, 0) + n_ - l_; l_ = n_      # V1.6.32 時間花在哪一步（1060 的紀錄看得到）
                if hd: t0 += 1                                                  # 停在原地的時間不算「看太久」
                if hd or pz: tw_ = time.time()
                elif time.time() - tw_ > 1200 and not x.get('cancel'):          # V1.6.29 沒有人叫它停、20 分鐘一步都沒走：真的卡住 → 關掉，這支的 AI 之後再補（連續幾次就換回原本的版本）
                    p.kill(); x['ai_err'] = 'AI 20 分鐘沒動，先放掉，之後再補'
                    if fast: self.__dict__['_ai_fast_bad'] = int(self.__dict__.get('_ai_fast_bad') or 0) + 1
                    try: self._wd_log(f"🤖 AI 看跳舞 20 分鐘沒動（{(wk_ or ('還沒開始', 0))[0]} {(wk_ or ('', 0))[1]}%），先放掉")
                    except Exception: pass
                    return None
                if x.get('cancel'): wctl({'cancel': True})
                if time.time() - t0 > 4 * 3600: p.kill(); x['ai_err'] = 'AI 看太久（4 小時）'; return None
            if p.returncode != 0:
                try: er = (p.stderr.read() or b'').decode('utf-8', 'replace')
                except Exception: er = ''
                try: er = str(json.loads(er[er.rindex('{"ok"'):])['err'])       # 程式自己報的錯（一行 JSON）；前面是顯示卡元件印的亂碼，不要
                except Exception: er = re.sub(r'[\x00-\x1f\ufffd]+', ' ', er)
                er = er.strip()[-300:]
                if gc_ and not x.get('cancel') and not _app_closing() and len(x.get('_nogc') or ()) < 1:      # V1.6.42 這張卡跑不起來：換另一張再做一次；另一張可以＝真的是這張卡的問題，先不用它
                    x['_nogc'] = (gc_['nm'],); GP_.give(self, gc_); g0_ = gc_; gc_ = None
                    try: self._wd_log(f"🤖 {g0_['nm']} 跑 AI 出錯（{p.returncode}）→ 這支換另一張卡")
                    except Exception: pass
                    r_ = self._hlp_ai_scan(x, src, ff, win, auto, thumbs, dur)
                    if r_ is not None and x.get('gc') and x['gc'] != g0_['nm']:
                        with GP_.st(self)['lk']: GP_.st(self)['n'][g0_['nm']] = GP_.st(self)['n'].get(g0_['nm'], 0) + 1
                        GP_.give(self, g0_, False, f'跑不起來（{p.returncode}）')
                    return r_
                if fast and x.get('opt') is None and not x.get('cancel') and not _app_closing():      # V1.6.50 🧪 比較用的：跑不起來就記失敗，不要影響平常的
                    x['_noai_fast'] = 1; el_ = re.sub(r'https?://\S+|[A-Za-z]:[\\/]\S*', '…', (er.strip().splitlines() or [''])[-1])[-70:]
                    try: self._wd_log(f'🤖 加速版 AI 沒跑起來（{p.returncode}）{er[-160:]} → 這次用原本的')
                    except Exception: pass
                    r_ = self._hlp_ai_scan(x, src, ff, win, auto, thumbs, dur)
                    if r_ is not None: D_['_ai_fast_bad'] = int(D_.get('_ai_fast_bad') or 0) + 1; D_['_ai_fast_why'] = f'沒跑起來（{p.returncode}）{el_}'      # V1.6.30 原本的可以、它不行才算它壞；兩個都不行＝那支影片的問題（被 YouTube 擋、檔壞掉），以前這種也算，三次就永遠不用加速版了
                    return r_
                x['ai_err'] = f'AI 沒跑完（{p.returncode}）{er}'[:200]; return None
            try: r_ = json.loads(out.read_text(encoding='utf-8')); gk_ = True; x['ai_secs'] = r_.get('secs'); x['ai_fast'] = 1 if r_.get('fast') else 0
            except Exception as e_: x['ai_err'] = f'AI 結果讀不到：{e_}'[:160]; return None
            if fast and x['ai_fast']: D_['_ai_fast_bad'] = 0; D_.pop('_ai_fast_why', None)      # 成功一次就重新算
            return r_
        finally:
            if gc_: GP_.give(self, gc_, gk_)
            try: p.kill()
            except Exception: pass
            for f in (out, ctl, prog, Path(str(out) + '.tmp'), Path(str(prog) + '.tmp')):
                try: f.unlink()
                except Exception: pass

    def _hlp_run_emb(self, jid, src, ff):
        J = self.__dict__.setdefault('_hlp_j', {}); x = J.get(jid) or {}; lk = self.__dict__.setdefault('_hlp_jl', threading.Lock())
        x['step'] = '排隊，等前一支看完'
        try:
            with _side_module('sched').turn(self, x, lk):                       # V1.5.67 🚦 照效能調度排的先後拿；沒開調度跟以前一樣
                if x.get('cancel'): x['st'] = 'err'; x['msg'] = x.get('why') or '取消了'; return
                x['st'] = 'run'; x['t1'] = time.time(); x['step'] = '🧠 AI 大腦看片段'
                r = subprocess.run([str(self._ai_exe()), 'embed', '--ff', str(ff), '--src', str(src), '--every', '2', '--max', '180'], capture_output=True, timeout=1800, **_no_window_kwargs(low_priority=True))
                L = [l_ for l_ in r.stdout.decode('utf-8', 'replace').strip().splitlines() if l_.startswith('{')]
                o = json.loads(L[-1]) if L else {}
                if not o.get('ok'): x['st'] = 'err'; x['msg'] = (o.get('err') or r.stderr.decode('utf-8', 'replace')[-150:] or '沒有結果'); return
                x['ai_res'] = {'t': o.get('t'), 'E': o.get('E'), 'ver': o.get('ver')}; x['st'] = 'done'; x['pct'] = 100; x['end'] = time.time()
        except Exception as ex: x['st'] = 'err'; x['msg'] = str(ex)[:160]
        finally:
            if x.get('st') == 'run': x['st'] = 'err'
            x.setdefault('end', time.time())
            try: self._hlp_joblog(x)
            except Exception: pass
            try: Path(str(src)).unlink()
            except Exception: pass

    def _hlp_aitext(self, q):
        """V1.4.81 🧠 3060：中文字 → 向量（跟片段圖向量同一個空間）."""
        q = str(q or '').strip()[:100]
        if not q or not self._ai_exe(): return {'ok': False, 'message': 'AI 元件還沒裝好'}
        C = self.__dict__.setdefault('_aitext_c', {})
        if q in C: return C[q]
        try:
            r = subprocess.run([str(self._ai_exe()), 'text', '--q', q], capture_output=True, timeout=120, **_no_window_kwargs())
            L = [l_ for l_ in r.stdout.decode('utf-8', 'replace').strip().splitlines() if l_.startswith('{')]
            o = json.loads(L[-1]) if L else {'ok': False}
        except Exception as ex: o = {'ok': False, 'message': str(ex)[:120]}
        if o.get('ok'):
            C[q] = {'ok': True, 'v': o.get('v')}
            if len(C) > 300: C.pop(next(iter(C)))
        return C.get(q) or o

    def _hlp_run_ai(self, jid, src, ff, url):
        """kind ai（已經看過動作、只差 AI 的舊場次）／aiurl（YouTube 網址）：排在看動作那條（顯示卡一次一件）."""
        J = self.__dict__.setdefault('_hlp_j', {}); x = J.get(jid) or {}; lk = self.__dict__.setdefault('_hlp_jl', threading.Lock()); es = None
        x['step'] = '排隊，等前一支看完'
        if not url and not x.get('dur'):                                        # V1.6.22 調度寫得出這一支多長、現在幾倍速
            try: x['dur'] = float(ffmpeg_info(ff, src, timeout=30)[3] or 0)
            except Exception: pass
        try:
            with _side_module('sched').turn(self, x, lk):                       # V1.5.67 🚦 照效能調度排的先後拿；沒開調度跟以前一樣
                if x.get('cancel'): x['st'] = 'err'; x['msg'] = x.get('why') or '取消了'; return
                x['st'] = 'run'; x['t1'] = time.time()
                if os.name == 'nt':
                    try: es = ctypes.windll.kernel32; es.SetThreadExecutionState(0x80000000 | 0x00000001)
                    except Exception: es = None
                res = self._hlp_ai_scan(x, src, ff, win=x.get('win', ''), auto=True, thumbs='auto' if url else '', dur=float(x.get('dur') or 0))
                if res is None: x['st'] = 'err'; x['msg'] = (x.get('why') or '取消了') if x.get('cancel') else (x.get('ai_err') or 'AI 沒跑完'); return
                x['ai_res'] = res; x['st'] = 'done'; x['pct'] = 100; x['end'] = time.time(); x['step'] = '🤖 AI 看完，等 1060 來拿'
                try: x['dur'] = float(res.get('dur') or x.get('dur') or 0)          # V1.5.23 影片多長（算倍速）
                except Exception: pass
        except Exception as ex: x['st'] = 'err'; x['msg'] = str(ex)[:160]
        finally:
            if x.get('st') == 'run': x['st'] = 'err'
            x.setdefault('end', time.time()); self._hlp_joblog(x)
            if not url:
                try: Path(str(src)).unlink()
                except Exception: pass
            if es is not None:
                try: es.SetThreadExecutionState(0x80000000)
                except Exception: pass

    def _hlp_ai_url(self, d):
        """POST helper/aiurl：1060 把 YouTube 的串流網址給這台，AI 邊讀邊看（不存檔）."""
        if not self._hlp_role(): return {'ok': False, 'message': '這台不是幫手版'}
        if not self._ai_exe(): return {'ok': False, 'message': '這台還沒裝 AI 判斷元件'}
        ff = self._experiment_ffmpeg()
        if not ff: return {'ok': False, 'message': '這台沒有 FFmpeg'}
        url = str(d.get('url') or '')
        if not re.match(r'^https://[a-z0-9.-]+\.(googlevideo|youtube)\.com/', url): return {'ok': False, 'message': '只收 YouTube 的網址'}
        jid = os.urandom(8).hex(); J = self.__dict__.setdefault('_hlp_j', {})
        meta = {k: str(v)[:120] for k, v in d.items() if k in ('who', 'fn', 'sid') and v not in (None, '')}
        if d.get('sing') and str(d.get('sing')).lower() not in ('0', 'false', 'none', ''): meta['sing'] = '1'   # V1.4.88 以前 False 變成字串 'False' 也算要聽
        J[jid] = dict({'st': 'wait', 'pct': 0, 't': time.time(), 'cancel': False, 'kind': 'aiurl', 'label': str(d.get('label') or '')[:80], 'dur': float(d.get('dur') or 0)}, **meta)
        threading.Thread(target=self._hlp_run_ai, args=(jid, url, ff, True), name='TikLiveHelperAiUrl', daemon=True).start()
        return {'ok': True, 'id': jid}

    def _hlp_stat(self, jid):
        x = (self.__dict__.get('_hlp_j') or {}).get(str(jid or '')); self.__dict__['_hlp_ask'] = time.time()
        if not x: return {'ok': True, 'st': 'gone', 'message': '找不到這個工作（幫手電腦重開過？）'}
        x['ask'] = time.time()                                                  # V1.6.33 有人在等這一件
        o = {'ok': True, 'st': x.get('st'), 'pct': x.get('pct', 0), 'message': x.get('msg', '')}
        if x.get('pz') and x.get('st') in ('run', 'wait'): o['pz'] = 1          # V1.5.67 🚦 停在原地等：1060 不要算它「看太久」
        if x.get('st') == 'done':
            if x.get('kind') == 'jh': o['tsp'] = x.get('tsp'); o['res'] = x.pop('res', None) or []; o['ai'] = x.pop('ai_res', None); x['st'] = 'taken'; x['step'] = '1060 已經拿走結果'   # 拿走就清掉（很大）
            elif x.get('kind') in ('ai', 'aiurl', 'pre'): o['ai'] = x.pop('ai_res', None); x['st'] = 'taken'; x['step'] = '1060 已經拿走 AI 結果'
            elif x.get('kind') == 'conv': o['size'] = x.get('size')               # V1.6.63 檔案自己來拿（helper/oldfile）
            else: o['srt'] = x.get('srt', ''); x['tk'] = 1; x['step'] = '1060 已經拿走字幕'
        return o

    def _hlp_cancel(self, jid, back):
        x = (self.__dict__.get('_hlp_j') or {}).get(str(jid or ''))
        if x:
            x['cancel'] = True
            if back:                                                            # V1.4.30 你按「↩ 退回 1060 做」：記住這場，1060 下次送狀態時告訴它別再送來
                x['msg'] = '你退回 1060 了'
                if x.get('sid'): self.__dict__.setdefault('_hlp_back', {})[str(x['sid'])] = time.time()
            c = x.get('ctx') or {}; c['cancel'] = True
            p = c.get('proc')
            try:
                if p and p.poll() is None: p.kill()
            except Exception: pass
        return {'ok': True}

    def _hlp_fjid(self, kind, name, size):
        """V1.4.49 同一支影片每次傳都用同一個編號：斷線重傳時從斷的地方接著傳（幫手那邊的半截檔會接上），不會每次重來、留一堆半截檔."""
        import hashlib
        return hashlib.sha1(f'{kind}|{Path(str(name)).name}|{int(size)}'.encode('utf-8')).hexdigest()[:16]

    def _hlp_jsweep(self, age):
        """V1.4.49 使用者 12/12 截圖：3060 的 helper_jobs 堆了 282 個檔、393.5 GB.
        原因：傳到一半斷線（SSL EOF、1060 重開、更新）→ 1060 重傳用新的編號，舊的半截檔（.part）沒人收；開始失敗、取消的也可能留下.
        → 收檔資料夾裡「不是正在收、也不是排隊／正在做的工作」而且 1 小時沒動的檔，刪掉；ai 資料夾裡 6 小時沒動的也刪. 只刪這個資料夾第一層的檔."""
        d = self._hlp_jdir()
        if not d.exists(): return 0
        J = self.__dict__.get('_hlp_j') or {}; RC = self.__dict__.get('_hlp_rcv') or {}
        keep = {k for k, x in J.items() if x.get('st') in ('run', 'wait')} | set(RC.keys())
        n = 0; gb = 0.0; now = time.time()
        for f in list(d.iterdir()):
            try:
                if not f.is_file() or f.stem.split('.')[0] in keep: continue
                st = f.stat()
                if now - st.st_mtime < age: continue
                f.unlink(); n += 1; gb += st.st_size / 1e9
            except Exception: pass
        try:
            for f in list((d / 'ai').iterdir()):
                try:
                    if f.is_file() and now - f.stat().st_mtime > 6 * 3600: f.unlink()
                except Exception: pass
        except Exception: pass
        if n:
            try: self._wd_log(f'🧹 幫手收檔資料夾清掉 {n} 個沒人要的檔（{gb:.1f} GB；傳到一半斷掉、沒開始的）')
            except Exception: pass
        return n

    def _hlp_awake_tick(self):
        """每分鐘（_anom_tick，只有幫手版）：在背景查一次，忙就重設 Windows 的閒置計時（一次性，不是一直醒著）."""
        if not self._hlp_role() or self.__dict__.get('_hlp_aw_run'): return
        self.__dict__['_hlp_aw_run'] = True
        def work():
            why = []
            try:                                                                # V1.4.49 順便清收檔資料夾裡沒人要的檔（10 分鐘一次）
                if time.time() - float(self.__dict__.get('_hlp_sw_t') or 0) > 600: self.__dict__['_hlp_sw_t'] = time.time(); self._hlp_jsweep()
            except Exception: pass
            try:
                J = self.__dict__.get('_hlp_j') or {}
                n = sum(1 for x in J.values() if x.get('st') in ('run', 'wait'))
                if n: why.append(f'幫忙轉字幕 {n} 個')
                q = self._hlp_comfy_q()
                if q is not None and q > 0: why.append(f'ComfyUI 還有 {q} 個工作')
                try:
                    if _side_module('hlp2').aw_on(self): why.append('YouTube 被擋在休息，等一下還要抓')   # V1.5.63
                except Exception: pass
                A = self.__dict__.setdefault('_hlp_aw', {'idle_since': time.time()})
                A['comfy'] = q; A['t'] = time.time(); A['why'] = '、'.join(why)
                if why:
                    A['idle_since'] = time.time()
                    if os.name == 'nt':
                        try: ctypes.windll.kernel32.SetThreadExecutionState(0x00000001)      # ES_SYSTEM_REQUIRED：閒置計時從現在重算
                        except Exception: pass
            except Exception: pass
            finally: self.__dict__['_hlp_aw_run'] = False
        threading.Thread(target=work, name='TikLiveHlpAwake', daemon=True).start()

    def _hlp_comfy_q(self):
        """ComfyUI 排隊＋在跑幾個（本機 /queue）；沒開回 None."""
        import urllib.request
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for port in self.HLP_COMFY_PORTS:
            try:
                with op.open(f'http://127.0.0.1:{port}/queue', timeout=2) as r: d = json.loads(r.read().decode('utf-8', 'replace') or '{}')
                if isinstance(d, dict) and ('queue_running' in d or 'queue_pending' in d):
                    return len(d.get('queue_running') or []) + len(d.get('queue_pending') or [])
            except Exception: continue
        return None

    def _hlp_awake_line(self):
        A = self.__dict__.get('_hlp_aw') or {}
        if not A.get('t'): return ''
        if A.get('why'): return f"💤 不讓它睡：{A['why']}"
        m = int((time.time() - float(A.get('idle_since') or time.time())) // 60)
        return f"💤 閒著 {m} 分鐘：交給 Windows 的睡眠設定（建議 30 分鐘）" + ('' if A.get('comfy') is None else '｜ComfyUI 開著、沒在算')

    def _kvm_cfg(self):
        c = self._hlp_cfg()
        return {'on': c.get('kvm', True) is not False, 'side': c.get('kvm_side') if c.get('kvm_side') in ('left', 'right') else 'right',
                'edge': c.get('kvm_edge') is True, 'clip': c.get('kvm_clip', True) is not False,
                'idle': int(c.get('kvm_idle', 180)) if str(c.get('kvm_idle', 180)).lstrip('-').isdigit() else 180,
                'hk': int(c.get('kvm_hk') or 0x31) if str(c.get('kvm_hk') or 0x31).isdigit() else 0x31,   # V1.4.32 切換鍵
                'aud': c.get('kvm_aud', True) is not False, 'aud_vol': int(c.get('kvm_aud_vol', 100)) if str(c.get('kvm_aud_vol', 100)).isdigit() else 100}   # V1.4.25 🔊 1060 的聲音送 3060   # V1.4.24 幾秒沒動自己回來（0＝不要）      # 使用者 12/10：絕對不要推到邊緣 → 預設關、畫面不給開

    def _hlp_lan_ips(self):
        """V1.4.22 這台的區網 IP（192.168／10／172.16-31）：無邊界滑鼠先走區網直連，不跟 Tailscale 傳檔擠."""
        import socket as _sk, ipaddress as _ip
        o = []
        try:
            for a in _sk.gethostbyname_ex(_sk.gethostname())[2]:
                try: ia = _ip.ip_address(a)
                except Exception: continue
                if ia.is_private and not ia.is_loopback and not ia.is_link_local and ia not in _ip.ip_network('100.64.0.0/10') and a not in o: o.append(a)
        except Exception: pass
        return o[:3]

    def _kvm_want(self):
        """要跑哪一種：幫手版那台「聽」、24 小時那台「連過去」；回 (role, host, secret) 或 (None, 原因)."""
        k = self._kvm_cfg()
        if os.name != 'nt': return None, '只有 Windows 能用'
        if not k['on']: return None, '關著'
        if self._hlp_role():
            rec = str(self.ui_settings.value('web_pw', '') or '')
            if ':' not in rec: return None, '這台（幫手）要先設網頁密碼'
            return ('listen', '', rec), ''
        b = self._hlp_base()
        if not b: return None, '還沒設定幫手電腦的網址'
        pw = str(self._hlp_cfg().get('pw') or '')
        if not pw: return None, '還沒填幫手電腦的網頁密碼'
        from urllib.parse import urlparse
        h = urlparse(b).hostname or ''
        if not h: return None, '幫手電腦的網址看不懂'
        try:                                                                    # V1.4.22 先試區網 IP（記住上次知道的，不會一下有一下沒有害小程式重開）
            ln = [str(a) for a in ((self.__dict__.get('_hlp_pc') or (0, {}))[1] or {}).get('lan') or [] if re.match(r'^[0-9.]+$', str(a))][:3]
            if ln: self.__dict__['_kvm_lan'] = ln
        except Exception: pass
        ln = self.__dict__.get('_kvm_lan') or []
        return ('connect', ','.join([a for a in ln if a != h] + [h]), pw), ''

    def _kvm_write_cfg(self, role):
        k = dict(self._kvm_cfg()); k['role'] = role or ''
        if not role: k['on'] = False
        try:
            p = Path(PACKAGE_ROOT) / '_DB_SSD' / 'kvm_cfg.json'; p.parent.mkdir(parents=True, exist_ok=True)
            old = p.read_text(encoding='utf-8') if p.exists() else ''
            new = json.dumps(k, ensure_ascii=False)
            if old != new: tp = p.with_suffix('.tmp'); tp.write_text(new, encoding='utf-8'); os.replace(tp, p)
        except Exception: pass

    def _kvm_tick(self):
        """每分鐘（_anom_tick）：該跑沒跑 → 開；不該跑 → 關；設定換了 → 重開. 只看小檔，不連網路."""
        c0 = self._hlp_cfg()
        if not c0.get('kvm_hk_v60'):                                            # V1.4.60 使用者 12/13：切換鍵改成 Alt＋`（兩台都跑這段、只改一次；之後在設定改回來也不會再被改）
            c1 = dict(c0); c1['kvm_hk'] = 0xC0; c1['kvm_hk_v60'] = 1
            try:
                p = self._hlp_path(); p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp'); tp.write_text(json.dumps(c1, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)
                self.__dict__['_hlp_c'] = c1
            except Exception: pass
        w, why = self._kvm_want()
        self.__dict__['_kvm_why'] = why
        self._kvm_write_cfg(w[0] if w else '')
        if not w:
            if self.__dict__.get('_kvm_p') is not None or self.__dict__.get('_kvm_sig'): self._kvm_kill()
            return
        import hashlib as _h
        try: kv_ = (self._app_code_dir() / 'kvm_agent.py').stat(); kv_ = f'{kv_.st_size}:{int(kv_.st_mtime)}'   # V1.4.12 小程式更新了也重開（換切換鍵）
        except Exception: kv_ = ''
        sig = _h.sha256(('|'.join(w) + '|' + kv_).encode('utf-8')).hexdigest()[:16]
        if self.__dict__.get('_kvm_sig') not in (None, sig): self._kvm_kill()
        try:                                                                    # V1.4.26 滑鼠連線卡住 → 記到 LOG（含當時有沒有在傳檔）
            st_ = self._kvm_state(); n_ = int(st_.get('stall') or 0); o_ = self.__dict__.get('_kvm_stall_seen')
            if o_ is not None and n_ > o_:
                up_ = bool((self.__dict__.get('_hlp_s') or {}).get('cur'))
                self._wd_log(f"🖱 滑鼠連線卡住 {n_ - o_} 次（最久 {st_.get('gap_max')} 秒；延遲平均 {st_.get('rtt')} ms、最慢 {st_.get('rtt_max')} ms；走{'區網' if st_.get('via') == 'lan' else 'Tailscale'}；{'正在傳檔給幫手' if up_ else '沒在傳檔'}）")
            self.__dict__['_kvm_stall_seen'] = n_
        except Exception: pass
        if self._kvm_alive() and self.__dict__.get('_kvm_sig') == sig: return
        if self.__dict__.get('_kvm_sig') == sig:                                # V1.4.34 同一個設定一直死掉重開：一小時最多 6 次
            B = [t for t in (self.__dict__.get('_kvm_boom') or []) if time.time() - t < 3600]; self.__dict__['_kvm_boom'] = B
            if len(B) >= 6:
                if not self.__dict__.get('_kvm_boom_said'):
                    self.__dict__['_kvm_boom_said'] = True
                    try: self._wd_log('🖱 無邊界滑鼠小程式一小時內停了 6 次 → 先不重開，下一個小時再試')
                    except Exception: pass
                self.__dict__['_kvm_why'] = '滑鼠小程式一小時內停了 6 次，先休息（下一個小時再試；LOG 有紀錄）'; return
            B.append(time.time()); self.__dict__['_kvm_boom_said'] = False
        self._kvm_launch(w, sig)

    def _kvm_launch(self, w, sig):
        role, host, secret = w
        ex = Path(sys.executable).resolve().parent
        if (ex / 'UPDATE' / 'shell_new').exists():                              # V1.4.12 只有換 EXE 的時候才不開（更新包是同一版的檔，啟動器套用也沒差；之前因為這樣一直開不起來）
            self.__dict__['_kvm_why'] = '正在換 EXE，先不開（重開程式後就好）'; return
        if getattr(sys, 'frozen', False): cmd = [sys.executable, '--kvm', role]
        else: cmd = [sys.executable, str(Path(__file__).resolve()), '--kvm', role]
        if role == 'connect': cmd.append(host)
        cmd += ['--ppid', str(os.getpid())]
        env = dict(os.environ); env['TLM_KVM_SECRET'] = secret
        try:
            P = subprocess.Popen(cmd, env=env, cwd=str(ex), creationflags=0x08000000, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
        except Exception as e:
            self.__dict__['_kvm_why'] = f'開不起來：{e}'[:120]; return
        self.__dict__['_kvm_p'] = P; self.__dict__['_kvm_sig'] = sig; self.__dict__['_kvm_t0'] = time.time()
        try: self._wd_log(f'🖱 無邊界滑鼠開了（{"等 24 小時那台連過來" if role == "listen" else "連到幫手 " + host}）')
        except Exception: pass
        def guard():                                                            # 它不動了（10 秒沒寫狀態）→ 直接關掉，滑鼠一定回到這台
            time.sleep(15)
            while P.poll() is None:
                s = self._kvm_state()
                if int(s.get('pid') or 0) == P.pid and time.time() - float(s.get('t') or 0) > 10:
                    try: P.kill(); self._wd_log('🖱 無邊界滑鼠 10 秒沒反應，關掉（滑鼠回到這台；下一分鐘再開）')
                    except Exception: pass
                    break
                time.sleep(3)
        threading.Thread(target=guard, name='TikLiveKvmGuard', daemon=True).start()

    def _kvm_pub(self):
        s = self._kvm_state(); k = self._kvm_cfg(); w, why = self._kvm_want(); al = self._kvm_alive(s)
        return {'ok': True, 'cfg': k, 'role': (w[0] if w else ''), 'why': why or self.__dict__.get('_kvm_why') or '', 'alive': al,
                'conn': bool(al and s.get('conn')), 'mode': s.get('mode') if al else '', 'peer': s.get('peer_name') or s.get('peer') or '', 'since': s.get('since'),
                'sw': s.get('sw', 0), 'side': s.get('side') or k['side'], 'aud': s.get('aud', '') if al else '', 'aud_pk': s.get('aud_pk', 0) if al else 0,
                'rtt': s.get('rtt') if al else None, 'rtt_max': s.get('rtt_max') if al else None, 'stall': s.get('stall', 0) if al else 0, 'gap_max': s.get('gap_max', 0) if al else 0,
                'via': s.get('via', '') if al else '',
                'via_hint': ('走 Tailscale（家裡區網連不上，可能是 3060 的防火牆擋了 TCP 24850；滑鼠會比較容易卡）' if al and s.get('conn') and s.get('via') == 'ts' and s.get('role') == 'connect' and self.__dict__.get('_kvm_lan') else ''),
                'err': ('Windows 擋住了：這台前面是「系統管理員」權限的視窗（工作管理員、安裝程式…），滑鼠鍵盤送不進去；把那個視窗縮小或關掉就好'   # V1.4.24
                        if al and s.get('inj_fail') and time.time() - float(s.get('inj_ft') or 0) < 120 else (s.get('err', '') if al else ''))}

    def _kvm_set(self, d):
        c = dict(self._hlp_cfg())
        if 'on' in d: c['kvm'] = bool(d.get('on'))
        if d.get('side') in ('left', 'right'): c['kvm_side'] = d.get('side')
        if 'edge' in d: c['kvm_edge'] = bool(d.get('edge'))
        if 'clip' in d: c['kvm_clip'] = bool(d.get('clip'))
        if 'hk' in d:                                                           # V1.4.32 切換鍵
            try:
                if int(d.get('hk')) in (0x31, 0x32, 0x33, 0xC0): c['kvm_hk'] = int(d.get('hk'))
            except Exception: pass
        if 'aud' in d: c['kvm_aud'] = bool(d.get('aud'))                       # V1.4.25 🔊
        if 'aud_vol' in d:
            try: c['kvm_aud_vol'] = max(0, min(100, int(d.get('aud_vol'))))
            except Exception: pass
        if 'idle' in d:                                                         # V1.4.24 幾秒沒動自己回來（0＝不要）
            try: c['kvm_idle'] = max(0, min(3600, int(d.get('idle'))))
            except Exception: pass
        try:
            p = self._hlp_path(); p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp'); tp.write_text(json.dumps(c, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)
        except Exception as ex: return {'ok': False, 'message': f'存檔失敗：{ex}'}
        self.__dict__['_hlp_c'] = c
        threading.Thread(target=lambda: (time.sleep(0.2), self._ui_call.emit(self._kvm_tick)), daemon=True).start()
        if 'hk' in d and not d.get('_peer') and not self._hlp_role() and self._hlp_base():   # V1.4.60 切換鍵兩台要一樣 → 1060 改了順便叫 3060 也改
            hk_ = c.get('kvm_hk')
            def _sync():
                try: self._hlp_http('helper/kvmset', data={'hk': hk_, '_peer': 1}, timeout=10)
                except Exception: pass
            threading.Thread(target=_sync, daemon=True).start()
        return {'ok': True, 'message': '存好了（幾秒內生效）' + ('；3060 也一起改' if 'hk' in d and self._hlp_base() and not self._hlp_role() else '')}

    def _host_sum(self, u):
        """TK_V1.0.90 背景（GET host/sum，只讀）：主播小視窗的統計——觀測幾天、幾場、平均幾分鐘、各等級幾場；
        −2 分成「直接 −2（沒剪、從沒 +1/+2）」「剪完才 −2」「曾 +1/+2 後 −2」；曾經 +1／+2 幾場（等級紀錄＋YouTube 傳過＋轉出紀錄）."""
        u = str(u or '').lstrip('@').strip()
        if not u: return {'ok': False, 'message': '沒有帳號'}
        try: S = [x for x in self._web_sessions(n=100000, u=u) if str(x.get('u') or u).lower() == u.lower()]
        except Exception: S = []
        N = self._snote_all()
        try: E = (self.__dict__.get('_edit_sc') or {}).get('m') or self._edit_scan()
        except Exception: E = {}
        clip = {int(k) for k, v in (E or {}).items() if v}
        yt2 = set()
        try:
            for it in self._yt_q().get('items') or []:
                if it.get('state') in ('ready', 'proc'): yt2.add(int(it.get('sid') or 0))     # TK_V1.0.97 修：欄位是 state、傳好是 proc／ready
        except Exception: pass
        out1, out2 = set(), set()
        try:
            with open(self._lv_out_log_path(), encoding='utf-8') as fh:
                for ln in fh:
                    try: o = json.loads(ln)
                    except Exception: continue
                    lv_ = o.get('lv')
                    if lv_ == 1: out1.add(int(o.get('sid') or 0))
                    elif lv_ == 2: out2.add(int(o.get('sid') or 0))
        except Exception: pass
        now = time.time(); ts = []; secs = []; C = {'2': 0, '1': 0, '0': 0, 'n': 0, '-2': 0}
        d2 = {'direct': 0, 'clip': 0, 'was': 0, 'auto': 0}; e1 = e2 = ytn = outn = clipn = 0
        for x in S:
            sid = int(x.get('id') or 0); t_ = float(x.get('ts') or 0); sc = float(x.get('secs') or 0)
            if t_ and sid < 9000000: ts.append(t_)                              # V1.6.66 ⚖ 幾場、平均幾分鐘只看監控到的；保存等級照舊全部算
            if sc > 0 and not x.get('live') and sid < 9000000: secs.append(sc)
            n_ = N.get(str(sid)) or {}; lv = n_.get('lv') if isinstance(n_, dict) else None
            H = [h[1] for h in (n_.get('lvh') or []) if isinstance(h, list) and len(h) >= 2] if isinstance(n_, dict) else []
            w1 = 1 in H or sid in out1; w2 = 2 in H or sid in yt2 or sid in out2; cl = sid in clip
            e1 += 1 if w1 else 0; e2 += 1 if w2 else 0; ytn += 1 if sid in yt2 else 0; outn += 1 if (sid in out1 or sid in out2) else 0; clipn += 1 if cl else 0
            if lv is None: C['n'] += 1
            elif lv <= -1: C['-2'] += 1
            else: C[str(min(2, max(0, int(lv))))] += 1
            if lv is not None and lv <= -1:
                if cl: d2['clip'] += 1
                elif w1 or w2: d2['was'] += 1
                else:
                    d2['direct'] += 1
                    lh = [h for h in (n_.get('lvh') or []) if isinstance(h, list) and len(h) >= 3]
                    if lh and lh[-1][1] == -2 and lh[-1][2]: d2['auto'] += 1
        first = min(ts) if ts else None; last = max(ts) if ts else None
        days_seen = len({datetime.fromtimestamp(t).strftime('%Y-%m-%d') for t in ts})
        PZL_ = [list(x) for x in (self._pzlog().get(u) or [])[-30:]]                # V1.1.62 封存／解封紀錄
        try: PFQ_ = self._pf_quick(u)                                          # V1.3.08 長按選單：主播資料前幾項
        except Exception: PFQ_ = []
        try: md_ = _side_module('mondays').detail(self, u)                      # V1.6.28 🗓 哪幾段時間在監控
        except Exception: md_ = None
        return {'ok': True, 'u': u, 'md': md_, 'olds': _side_module('hostmerge').olds(self, u), 'pzlog': PZL_, 'pf': PFQ_, 'nc': u in self._nc(), 'noai': u in self._noai() and u in self._notalk() and u not in self._sg2_users(), 'paused': (self._paused().get(u) or 0) if u in self._paused() else None, 'n': len(ts), 'first': first, 'last': last, 'obs_days': int((now - first) // 86400) + 1 if first else 0, 'live_days': days_seen,
                'avg_min': round(sum(secs) / len(secs) / 60) if secs else 0, 'tot_h': round(sum(secs) / 3600, 1), 'lv': C, 'm2': d2,
                'ever1': e1, 'ever2': e2, 'yt': ytn, 'out': outn, 'clip': clipn}
