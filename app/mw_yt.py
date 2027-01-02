"""V1.5.36 主程式瘦身：YouTube：上傳、刪除、留言、授權。
從 app.py 的 MainWindow 原封不動搬出來，第一次用到才載入（app.py 的 _lz）；全域變數用的是 app.py 的。
改這裡的函式內容可以直接改；要加參數，app.py 那一行也要一起改（預設值寫在 app.py）。
"""
from __future__ import annotations


class MainWindow:
    def _yt_state(self):
        app = QApplication.instance(); st = getattr(app, '_tlm_yt', None) if app is not None else self.__dict__.get('_yt_st')
        if st is None:
            st = {'lock': threading.Lock(), 'gen': None, 'running': False, 'cur': None, 'dev': None, 'msg': '', 'speed': 0.0, 'pause_until': 0.0}
            try: app._tlm_yt = st
            except Exception: self._yt_st = st
        return st

    def _yt_json(self, nm, default):
        try: return json.loads(self._yt_path(nm).read_text(encoding='utf-8'))
        except Exception:                                                       # TK_V1.0.17 壞掉／被鎖住：重讀、從備份還原
            r_ = _json_rescue(self._yt_path(nm)); return r_ if r_ is not None else default

    def _yt_http(self, method, url, data, headers, timeout):
        """(status, headers, body bytes). JSON dict → form or json body chosen by caller."""
        import urllib.request, urllib.error
        req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r: return r.status, dict(r.headers), r.read()
        except urllib.error.HTTPError as e:
            try: b = e.read()
            except Exception: b = b''
            return e.code, dict(e.headers or {}), b

    def _yt_want(self):
        """只能連結這個 Google 帳號（使用者指定的；存在 _DB_SSD 的 yt_client.json，不寫在程式裡）。沒存的話＝目前連結的那個帳號."""
        return str(self._yt_json('yt_client.json', {}).get('account') or self._yt_json('yt_token.json', {}).get('email') or '').strip().lower()

    def _yt_client_set(self, cid, secret):
        cid = str(cid or '').strip(); secret = str(secret or '').strip()
        if not cid.endswith('.apps.googleusercontent.com'): return {'ok': False, 'message': '用戶端 ID 應該是 ….apps.googleusercontent.com 結尾'}
        if len(secret) < 10: return {'ok': False, 'message': '用戶端密鑰看起來不完整'}
        self._yt_save('yt_client.json', {'id': cid, 'secret': secret, 'account': self._yt_want()}); self._wd_log('YouTube：已儲存 OAuth 用戶端（電視和有限輸入裝置）')
        return {'ok': True, 'message': '已儲存，可以按「連結 YouTube」'}

    def _yt_link_start(self):
        """裝置授權：拿一組代碼，使用者在任何裝置打開 google.com/device 輸入代碼、選指定的帳號、按允許."""
        cl = self._yt_json('yt_client.json', {}); st = self._yt_state()
        if not cl.get('id'): return {'ok': False, 'message': '先貼上 OAuth 用戶端 ID 和密鑰（設定步驟 3）'}
        A, _ = self._yt_urls()
        c, j = self._yt_form(A + '/device/code', {'client_id': cl['id'], 'scope': 'https://www.googleapis.com/auth/youtube openid email'})
        if c != 200 or not j.get('device_code'):
            return {'ok': False, 'message': f"Google 拒絕：{j.get('error_description') or j.get('error') or c}（用戶端類型要選「電視和有限輸入裝置」）"}
        st['dev'] = {'code': j['device_code'], 'user_code': j.get('user_code'), 'url': j.get('verification_url') or j.get('verification_uri') or 'https://www.google.com/device',
                     'exp': time.time() + float(j.get('expires_in') or 1800), 'iv': max(5.0, float(j.get('interval') or 5)), 'msg': '等你在 google.com/device 輸入代碼…'}
        threading.Thread(target=self._yt_link_poll, args=(st['dev'],), name='TikLiveYTLink', daemon=True).start()
        return {'ok': True, 'user_code': st['dev']['user_code'], 'url': st['dev']['url'], 'exp': st['dev']['exp']}

    def _yt_link_poll(self, dv):
        st = self._yt_state(); cl = self._yt_json('yt_client.json', {}); A, Ap = self._yt_urls(); iv = dv['iv']
        while st.get('dev') is dv and time.time() < dv['exp']:
            time.sleep(iv)
            try: c, j = self._yt_form(A + '/token', {'client_id': cl.get('id', ''), 'client_secret': cl.get('secret', ''), 'device_code': dv['code'], 'grant_type': 'urn:ietf:params:oauth:grant-type:device_code'})   # V0.7.42.016 網路斷一下不會讓等待停掉
            except Exception: dv['msg'] = '網路不穩，繼續等你在 google.com/device 輸入代碼…'; continue
            if c == 200 and j.get('refresh_token'):
                em = self._yt_jwt_email(j.get('id_token', '')); want = self._yt_want()
                if want and em != want:
                    dv['msg'] = f'✖ 你登入的是 {em or "（看不到帳號）"}，不是 {want}：沒有連結，請重新按「連結 YouTube」並選 {want}'
                    try: self._yt_form(A + '/revoke', {'token': j.get('refresh_token')})
                    except Exception: pass
                    self._wd_log(f'YouTube：登入帳號不對（{em}），已拒絕'); return
                tok = {'refresh': j['refresh_token'], 'access': j.get('access_token', ''), 'exp': time.time() + float(j.get('expires_in') or 3000) - 60, 'email': em, 't': time.time(), 'scope': str(j.get('scope') or '')}
                if j.get('scope') and 'auth/youtube' not in str(j.get('scope')):          # TK_V0.9.85 Google 讓你逐項勾權限：沒勾 YouTube 就等於沒授權
                    self._yt_save('yt_token.json', tok); self._yt_state()['auth_bad'] = '授權裡沒有 YouTube 權限（允許時要勾選「管理您的 YouTube 帳戶」）'
                    dv['msg'] = '⚠ 這次沒有勾到「管理您的 YouTube 帳戶」，上傳會被拒絕：請再按一次「🔗 續授權」，允許時把 YouTube 那一項勾起來'; self._wd_log('YouTube：' + dv['msg']); return
                self._yt_save('yt_token.json', tok)
                try:
                    cc, hh, bb = self._yt_http('GET', Ap + '/youtube/v3/channels?part=snippet&mine=true', headers={'Authorization': 'Bearer ' + tok['access']})
                    it = (json.loads(bb.decode('utf-8')).get('items') or [{}])[0]
                    tok['channel'] = (it.get('snippet') or {}).get('title', ''); tok['channel_id'] = it.get('id', ''); self._yt_save('yt_token.json', tok)
                except Exception: pass
                dv['msg'] = f"✔ 已連結 {em}" + (f"（頻道：{tok.get('channel')}）" if tok.get('channel') else ''); self._wd_log('YouTube：' + dv['msg'])
                try:                                                            # TK_V0.9.83 重新連結：之前因為授權過期／中斷停下來的，馬上接著傳
                    ys_ = self._yt_state(); ys_.pop('auth_bad', None); ys_['pause_until'] = 0; ys_['pause_why'] = ''; ys_['retry_run'] = 0
                    with ys_['lock']: q6 = self._yt_q(); q6['pause_until'] = 0; q6['pause_why'] = ''; self._yt_save('yt_queue.json', q6)
                except Exception: pass
                return
            err = j.get('error', '')
            if err == 'authorization_pending': continue
            if err == 'slow_down': iv += 5; continue
            dv['msg'] = f"✖ 沒有連結：{j.get('error_description') or err or c}"; return
        if st.get('dev') is dv: dv['msg'] = '代碼過期了，請重新按「連結 YouTube」'

    def _yt_unlink(self):
        tok = self._yt_json('yt_token.json', {})
        if tok.get('refresh'):
            try: self._yt_form(self._yt_urls()[0] + '/revoke', {'token': tok['refresh']})
            except Exception: pass
        try: self._yt_path('yt_token.json').unlink()
        except Exception: pass
        return {'ok': True, 'message': '已取消連結（排隊中的不會上傳）'}

    def _yt_access(self):
        tok = self._yt_json('yt_token.json', {})
        if not tok.get('refresh'): return None
        if tok.get('access') and time.time() < float(tok.get('exp') or 0): return tok['access']
        cl = self._yt_json('yt_client.json', {}); A, _ = self._yt_urls()
        c, j = self._yt_form(A + '/token', {'client_id': cl.get('id', ''), 'client_secret': cl.get('secret', ''), 'refresh_token': tok['refresh'], 'grant_type': 'refresh_token'})
        if c != 200 or not j.get('access_token'):
            self._yt_state()['msg'] = f"✖ 授權失效：{j.get('error_description') or j.get('error') or c}（請重新連結）"
            if str(j.get('error') or '') in ('invalid_grant', 'invalid_client', 'unauthorized_client'):   # TK_V0.9.83 授權真的失效（不是網路問題）：不要當成「上傳中斷」一直重試
                self._yt_state()['auth_bad'] = f"{j.get('error')}：{j.get('error_description') or ''}"
            return None
        self._yt_state().pop('auth_bad', None)
        tok['access'] = j['access_token']; tok['exp'] = time.time() + float(j.get('expires_in') or 3000) - 60; self._yt_save('yt_token.json', tok)
        return tok['access']

    def _yt_blk_check(self, force):
        """7 天一次：所有傳好的影片問 YouTube 一次（每 50 部 1 點額度），被封鎖的記下來；解除了的拿掉."""
        try: yc_ = _side_module('ytcut'); yc_.daily(self); yc_.retry(self)        # V1.5.54 ✂ 一天比一次 YouTube 影片的長度（變短＝被剪過）
        except Exception: pass
        B = self._yt_blk()
        if not force and time.time() - float(B.get('t') or 0) < 7 * 86400:
            try: self._yt_blk_re(B)                                             # V1.5.10 按過「處理好了」的：90 分鐘後自己再問一次
            except Exception: pass
            return
        acc = self._yt_access(); _, Ap = self._yt_urls()
        if not acc: return
        vids = sorted({x['vid'] for x in self._yt_q()['items'] if x.get('vid') and x.get('state') == 'ready'})
        sidof = {x['vid']: int(x['sid']) for x in self._yt_q()['items'] if x.get('vid')}
        new = {}; ok_n = 0
        for i in range(0, len(vids), 50):
            try:
                c, h, b = self._yt_http('GET', Ap + f"/youtube/v3/videos?part=status,contentDetails&id={','.join(vids[i:i + 50])}", headers={'Authorization': 'Bearer ' + acc})
                if c != 200: continue
                vs_ = json.loads(b.decode('utf-8')).get('items') or []
                try: _side_module('ytcut').seen(self, vs_)                       # V1.5.54 ✂
                except Exception: pass
                for v in vs_:
                    ok_n += 1; w_ = self._yt_blk_why(v)
                    if w_: new[v['id']] = dict((B['v'].get(v['id']) or {}), sid=sidof.get(v['id'], 0), why=w_, t=(B['v'].get(v['id']) or {}).get('t') or round(time.time()))
            except Exception: continue
            time.sleep(0.3)
        if ok_n: B['ok'] = int(B.get('ok') or 0) + len([k for k in B['v'] if k not in new]); B['v'] = new; B['t'] = round(time.time()); self._yt_save('yt_blocked.json', B)
        if new: self._wd_log(f'⛔ YouTube 版權封鎖：{len(new)} 部（工具頁有清單，點了直接到 YouTube Studio 處理）')

    def _yt_blk_re(self, B):
        """V1.5.10 工作流：按過「處理好了」超過 90 分鐘的那幾部，再問 YouTube 一次（30 分鐘最多一次）。解除了 → 拿掉；還封鎖 → 回到待處理（多半還有別首）."""
        now = time.time()
        if now - float(self.__dict__.get('_ybre_t') or 0) < 1800: return
        due = [k for k, x in B['v'].items() if x.get('st') == 'doing' and now - float(x.get('st_t') or 0) > 5400][:50]
        if not due: return
        self.__dict__['_ybre_t'] = now
        acc = self._yt_access(); _, Ap = self._yt_urls()
        if not acc: return
        c, h, b = self._yt_http('GET', Ap + f"/youtube/v3/videos?part=status,contentDetails&id={','.join(due)}", headers={'Authorization': 'Bearer ' + acc})
        if c != 200: return
        got = {v['id']: v for v in json.loads(b.decode('utf-8')).get('items') or []}
        try: _side_module('ytcut').seen(self, list(got.values()))               # V1.5.54 ✂ 你按「處理好了」的那幾部：順便看有沒有被剪短
        except Exception: pass
        B = self._yt_blk(); fix = 0
        for k in due:
            x = B['v'].get(k)
            if not x or k not in got: continue
            w_ = self._yt_blk_why(got[k])
            if not w_: B['v'].pop(k, None); fix += 1
            else: x.update(why=w_, st='todo', st_t=round(now), n=int(x.get('n') or 0) + 1)
        B['ok'] = int(B.get('ok') or 0) + fix; self._yt_save('yt_blocked.json', B)
        if fix: self._wd_log(f'✅ YouTube 版權封鎖解除 {fix} 部（原檔照一般規則處理）')

    def _yt_blk_set(self, vid, st):
        """V1.5.10 工作流按鈕：doing＝我在 Studio 處理好了（等 YouTube 跑）；skip＝這部不救；todo＝放回待處理."""
        if st not in ('doing', 'skip', 'todo'): return {'ok': False, 'message': '不認得'}
        B = self._yt_blk(); x = B['v'].get(str(vid or ''))
        if not x: return {'ok': False, 'message': '清單裡沒有這部（可能已經解除了）'}
        x['st'] = st; x['st_t'] = round(time.time()); self._yt_save('yt_blocked.json', B)
        return {'ok': True, 'message': {'doing': '好，YouTube 跑完（約 1～2 小時）會自己再查一次', 'skip': '這部先不救，放到最下面', 'todo': '放回待處理'}[st]}

    def _yt_songs(self):
        """V1.5.27 使用者 12/22：台灣不能用的歌單（yt_songs.json）. 每首 {id, t 歌名, a 歌手, tw: 'y' 確認有台灣／'?' 待確認, who 聲明方, note 備註, at 加入時間}."""
        D = self._yt_json('yt_songs.json', None)
        if D is None:
            n_ = round(time.time())
            D = {'L': [{'id': 1, 't': 'We No Speak Americano', 'a': 'Yolanda be Cool, DCUP', 'tw': 'y', 'who': 'Kontor Records、[Merlin] XelonEntertainment、SME', 'note': '位置：1:38:34-1:39:14、2:08:08-2:08:48', 'at': n_},
                       {'id': 2, 't': 'I Am Fine', 'a': 'Sun Yan-Zi', 'tw': '?', 'who': 'WMG（WM Taiwan）', 'note': '只看到「部分地域遭到封鎖」，還沒確認有沒有台灣；位置 6:13:51-6:18:49', 'at': n_}], 'n': 2}
            self._yt_save('yt_songs.json', D)
        return D

    def _yt_songs_set(self, d):
        """op=add（text 一行一首「歌名｜歌手｜備註」）／del（id）／tw（id, v 'y'|'?'）／edit（id, t, a, who, note）."""
        D = self._yt_songs(); L = D.setdefault('L', []); op = str(d.get('op') or '')
        if op == 'add':
            add_ = 0; have = {(str(x.get('t', '')).strip().lower(), str(x.get('a', '')).strip().lower()) for x in L}
            for ln in str(d.get('text') or '').replace('\r', '').split('\n'):
                ps = [x.strip() for x in re.split(r'[｜|]', ln)]
                if not ps or not ps[0]: continue
                t_, a_ = ps[0][:120], (ps[1] if len(ps) > 1 else '')[:120]
                if (t_.lower(), a_.lower()) in have: continue
                D['n'] = int(D.get('n') or len(L)) + 1
                L.append({'id': D['n'], 't': t_, 'a': a_, 'tw': 'y' if d.get('tw') == 'y' else '?', 'who': '', 'note': ('｜'.join(ps[2:]))[:300], 'at': round(time.time())}); have.add((t_.lower(), a_.lower())); add_ += 1
            self._yt_save('yt_songs.json', D)
            return {'ok': True, 'message': f'加了 {add_} 首' if add_ else '沒有新的（可能已經在歌單裡）'}
        x = next((x for x in L if int(x.get('id') or 0) == int(d.get('id') or -1)), None)
        if not x: return {'ok': False, 'message': '找不到這首'}
        if op == 'del': L.remove(x)
        elif op == 'tw': x['tw'] = 'y' if d.get('v') == 'y' else '?'
        elif op == 'edit':
            for k in ('t', 'a', 'who', 'note'):
                if k in d: x[k] = str(d.get(k) or '')[:300]
        else: return {'ok': False, 'message': '不認得'}
        self._yt_save('yt_songs.json', D)
        return {'ok': True, 'message': {'del': '刪掉了', 'tw': '改好了', 'edit': '改好了'}[op]}

    def _yt_blk_pub(self):
        B = self._yt_blk(); NM = getattr(self, 'streamer_names', {}) or {}; out = []
        try: U = self._sid_users(sorted({int(x.get('sid') or 0) for x in B['v'].values()}))
        except Exception: U = {}
        for vid, x in B['v'].items():
            u = U.get(int(x.get('sid') or 0), '') or (self._others().get(str(x.get('sid'))) or {}).get('u', '')
            out.append({'vid': vid, 'sid': x.get('sid'), 'u': u, 'name': NM.get(u, u), 'why': x.get('why'), 'st': x.get('st') or 'todo', 'st_t': x.get('st_t') or 0, 'n': x.get('n') or 0, 'studio': f'https://studio.youtube.com/video/{vid}/copyright'})
        o_ = {'todo': 0, 'doing': 1, 'skip': 2}
        out.sort(key=lambda r: (o_.get(r['st'], 0), 0 if '全世界' in str(r['why']) else 1, -int(r['sid'] or 0)))   # V1.5.10 待處理 → 處理中 → 不救；全世界封鎖排前面
        return {'ok': True, 't': B.get('t') or 0, 'fixed': int(B.get('ok') or 0), 'L': out}

    def _yt_g_done(self, sid):
        """TK_V1.0.92 G 級的場次：YouTube 開著時，每個檔都傳好（done）才算；YouTube 沒開＝照原本 5 天到期刪."""
        try:
            if not self.cfg('yt.on') or not self._yt_json('yt_token.json', {}).get('refresh'): return True
            its = [x for x in self._yt_q().get('items') or [] if int(x.get('sid') or 0) == int(sid)]
            return bool(its) and all(x.get('state') in ('ready', 'skip') for x in its)       # TK_V1.0.97 修：狀態名稱是 ready（之前寫成 done 永遠不成立）
        except Exception: return True

    def _yt_grade_ready(self):
        """TK_V1.0.97 照等級自動上傳（S／A／A-Dance／A-Sing／G… 等級設定裡勾「傳 YouTube」的）：
        該做的都做好了才排——每 10 秒預覽圖、截圖（G 60 張／其他 20 張）、字幕（下播 2 天還沒好就不等）；V1.1.02 標了 −2 也照傳."""
        c_ = self.__dict__.get('_ytgr_c')
        if c_ and time.time() - c_[0] < 600: return list(c_[1])
        out = []
        try:
            R = self._grade_rule_of(); vi = self._vb_index() or {}
            if not any(r[1] for r in R.values()): self.__dict__['_ytgr_c'] = (time.time(), []); return []
            busy = self._busy_session_ids()
            try: conv = set(self._converting_sids())
            except Exception: conv = set()
            have = {int(x['sid']) for x in self._yt_q().get('items') or []} | _side_module('oldrun').held(self)      # V1.5.87 舊帳號的：還沒輪到不要自己排
            sids = [int(s) for s in vi if int(s) not in have and int(s) not in busy and int(s) not in conv]
            U = self._sid_users(sids); N = self._snote_all(); vg = self._vgi_done(); sd = _stt_subs_dir(); now = time.time()
            for sid in sids:
                r = R.get(U.get(sid, ''))
                if not r or not r[1]: continue
                g = r[0]; n_ = N.get(str(sid)) or {}
                # V1.1.02 你標了 −2 也照傳（等級設定要傳 YouTube 的，一定先傳上去才刪）
                if str(sid) not in vg: continue                                   # 每 10 秒預覽圖還沒做
                if g == 'G':
                    if not self._shotg_has(sid): continue
                elif not self._shot_sheet_ok(sid): continue
                if not (sd / f'{sid}.json').exists():
                    try: mt = max(p.stat().st_mtime for p in vi.get(sid) or [])
                    except Exception: mt = now
                    if now - mt < 2 * 86400: continue
                out.append(sid)
        except Exception: pass
        self.__dict__['_ytgr_c'] = (time.time(), out)
        return out

    def _yt_must_sids(self, sids):
        """V1.1.02 還沒傳上 YouTube、但一定要傳的場次（有 MP4）：主播等級設定勾了「傳 YouTube」，或已經在排隊／正在傳。
        這些場次不管怎麼刪（−2 整理、剪輯完刪、刪主播、回放頁刪…）都要先傳完."""
        S = {int(x) for x in (sids or [])}
        if not S: return set()
        try:
            vi = self._vb_index() or {}; S = {s for s in S if vi.get(s)}
            if not S: return set()
            OH_ = _side_module('oldrun').held(self); by = {}
            for x in self._yt_q().get('items') or []:
                s = int(x['sid'])
                if s in S: by.setdefault(s, []).append(x)
            R = self._grade_rule_of(); U = self._sid_users(sorted(S)); out = set()
            for s in S:
                L = by.get(s) or []; stt = [x.get('state') for x in L]
                if any(v in ('wait', 'up') for v in stt): out.add(s); continue
                names = {p.name for p in (vi.get(s) or [])}
                if any(v == 'proc' for v in stt): out.add(s); continue           # V1.1.36 傳完、YouTube 還在處理：也要等處理好
                done = bool(names) and all(any(x['name'] == n and x.get('state') == 'ready' for x in L) for n in names)
                if done: continue
                r = R.get(U.get(s, ''))
                if (r and r[1]) or s in OH_: out.add(s)
            return out
        except Exception: return set(S)                                         # 查不到：寧可先不刪

    def _yt_del_after(self, add, drop):
        """{sid: {'t','why'}}：你要刪、但要先傳 YouTube 的場次；傳好了自動移到「YouTube已上傳-刪除隔離區」."""
        with _YTH_LOCK:
            p = self._yt_del_after_path()
            try: D = json.loads(p.read_text(encoding='utf-8'))
            except Exception: D = {}
            if add or drop:
                for s in (add or []): D.setdefault(str(int(s)), {'t': time.time(), 'why': str((add or {}).get(s) if isinstance(add, dict) else '')})
                for s in (drop or []): D.pop(str(int(s)), None)
                try:
                    p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp'); tp.write_text(json.dumps(D, ensure_ascii=False), encoding='utf-8'); os.replace(str(tp), str(p))
                except Exception: pass
            return D

    def _yt_must_hold(self, sids, why):
        """刪除前呼叫：回 (可以刪的, 先不刪的, 訊息)。先不刪的記到「傳完再刪」，並確定有排進 YouTube."""
        sids = [int(x) for x in (sids or [])]
        M = self._yt_must_sids(sids)
        if not M: return sids, [], ''
        keep = [s for s in sids if s in M]
        self._yt_del_after(add={s: why for s in keep})
        def enq_(K=list(keep)):
            try:
                q = self._yt_q(); have = {int(x['sid']) for x in q.get('items') or [] if x.get('state') in ('wait', 'up', 'proc', 'ready')}
                need = [s for s in K if s not in have]
                if need: self._yt_enqueue(need, why='must')
            except Exception: pass
        threading.Thread(target=enq_, name='TikLiveYtMust', daemon=True).start()
        return [s for s in sids if s not in M], keep, f'{len(keep)} 場設定要傳 YouTube、還沒傳完：先傳，傳好自動移到「YouTube已上傳-刪除隔離區」'

    def _yt_del_after_tick(self):
        """傳好的 → 移到隔離區（跟 A／A-Sing 傳完一樣）；MP4 已經不在的 → 從清單拿掉。不看「傳完自動刪」開關（這些是你按過刪除的）."""
        D = self._yt_del_after()
        if not D: return
        try:
            if self._yt_state().get('del_busy') or self._lv_state().get('running') or self._purge_state().get('running'): return
            vi = self._vb_index() or {}; S = [int(k) for k in D]
            gone = [s for s in S if not vi.get(s)]
            if gone: self._yt_del_after(drop=gone)
            rd = set(self._yt_ready_sids(include_restored=False)); want = [s for s in S if s in rd and vi.get(s)]
            if want: self._yt_delete_ready(want)
        except Exception: pass

    def _yt_unskip_lv(self):
        """V1.1.02 一次：以前整理 −2 時被拿出 YouTube 排隊、但主播等級要傳、MP4 還在的 → 放回排隊."""
        fl_ = Path(PACKAGE_ROOT) / '_DB_SSD' / 'yt_unskip_lv.done'
        if fl_.exists(): return 0
        n = 0
        try:
            st = self._yt_state(); vi = self._vb_index() or {}; R = self._grade_rule_of()
            with st['lock']:
                q = self._yt_q(); cand = [x for x in q['items'] if x.get('state') == 'skip' and '整理 MP4 刪掉' in str(x.get('err') or '') and Path(str(x.get('path') or '')).exists()]
                U = self._sid_users(sorted({int(x['sid']) for x in cand}))
                for x in cand:
                    r = R.get(U.get(int(x['sid']), ''))
                    if r and r[1]: x['state'] = 'wait'; x['sent'] = 0; x.pop('err', None); n += 1
                if n: self._yt_save('yt_queue.json', q)
            try: fl_.parent.mkdir(parents=True, exist_ok=True); fl_.write_text(str(time.time()), encoding='utf-8')
            except Exception: pass
            if n: self._wd_log(f'YouTube：{n} 個以前整理 −2 時被拿掉、但等級設定要傳的 MP4 放回排隊')
        except Exception: pass
        return n

    def _yt_enqueue(self, sids, why):
        """把場次的每個 MP4 排進去（已經排過／傳過的不重複）. sids=None：照設定的等級自動找."""
        st = self._yt_state()
        with st['lock']:
            q = self._yt_q(); have = {(int(x['sid']), x['name']) for x in q['items']}; vi = self._vb_index(); busy = self._busy_session_ids(); add = 0
            if sids is None:
                lvmin = int(self.cfg('yt.level') or 2); sids = []
                if lvmin >= 10:                                                 # V0.8.19 照主播審核分級：S（10）或 S＋A（11）主播最近 60 天下播的每一場
                    G_ = {'S'} if lvmin == 10 else {'S', 'A'}
                    us = [u for u, x in (self._rv_grades() or {}).items() if isinstance(x, dict) and x.get('g') in G_]
                    d0 = datetime.fromtimestamp(time.time() - 60 * 86400).strftime('%Y-%m-%d')
                    for i0 in range(0, len(us), 200):
                        ch = us[i0:i0 + 200]
                        for (sid_,) in self._web_db(f"SELECT id FROM sessions WHERE ended_at IS NOT NULL AND started_at >= ? AND username IN ({','.join('?' * len(ch))})", (d0, *ch)):
                            if vi.get(int(sid_)): sids.append(int(sid_))
                else:
                    notes = self._snote_all()
                    for k, v in notes.items():
                        try:
                            if isinstance(v, dict) and v.get('lv') is not None and int(v['lv']) >= lvmin: sids.append(int(k))
                        except Exception: pass
            if why == 'auto':                                                   # TK_V0.8.34.006 自動排的：你標了 -1／-2（要丟）、已經轉出、主播標 F 的不排
                try:
                    nt_ = self._snote_all(); outs_ = set(self._lv_out_sids()); gr_ = self._rv_grades() or {}
                    fu_ = {u for u, x in gr_.items() if isinstance(x, dict) and x.get('g') == 'F'}
                    um_ = {}
                    if fu_:
                        ss_ = sorted(set(int(x) for x in sids))
                        for i0 in range(0, len(ss_), 500):
                            ch = ss_[i0:i0 + 500]
                            for a_, b_ in self._web_db(f"SELECT id, username FROM sessions WHERE id IN ({','.join('?' * len(ch))})", tuple(ch)) or []: um_[int(a_)] = str(b_)
                    def bad_(x):
                        n_ = nt_.get(str(x))
                        if isinstance(n_, dict) and n_.get('lv') is not None and int(n_['lv']) < 0: return True
                        return x in outs_ or um_.get(x) in fu_
                    sids = [x for x in sids if not bad_(int(x))]
                except Exception: pass
                try: sids = list(dict.fromkeys(list(sids) + self._yt_grade_ready()))   # TK_V1.0.97 照等級自動上傳（G 也在裡面）
                except Exception: pass
                try: OH_ = _side_module('oldrun').held(self); sids = [x for x in sids if int(x) not in OH_]
                except Exception: pass
            for sid in sorted(set(int(x) for x in sids)):
                if sid in busy: continue
                fs = sorted(vi.get(sid) or [], key=lambda p: [int(t_) if t_.isdigit() else t_ for t_ in re.split(r'(\d+)', p.name)])
                if all((sid, p.name) in have for p in fs): continue             # V0.7.42.016 都排過了：不用再查（查檔案長度很慢）
                try: RG_ = _side_module('vecs').rmap(self._hist_ranges(sid)); L0m = {nm: r_[-1][0] - r_[-1][2] for nm, r_ in RG_.items()}    # V0.7.42.006 這個檔的第 0 秒＝開播第幾秒（MP4 刪掉後用 YouTube 跳到對的時間）
                except Exception: RG_ = {}; L0m = {}
                for k, p in enumerate(fs):
                    if (sid, p.name) in have: continue
                    try: sz = p.stat().st_size
                    except Exception: continue
                    q['items'].append({'sid': sid, 'name': p.name, 'path': str(p), 'size': sz, 'k': k + 1, 'n': len(fs), 'state': 'wait', 'sent': 0, 't': time.time(), 'why': why, 'L0': L0m.get(p.name), **({'rg': [list(z) for z in RG_[p.name]]} if len(RG_.get(p.name) or ()) > 1 else {})}); add += 1      # V1.6.33 rg＝中途斷線、接成一支的：每一段各從哪裡開始（時間才不會歪）
            if add: self._yt_save('yt_queue.json', q)
        return {'ok': True, 'message': f'排進 {add} 個 MP4' if add else '沒有新的要排（已經排過／傳過，或沒有 MP4）', 'n': add}

    def _yt_meta(self, it):
        sid = int(it['sid']); r = self._web_db('SELECT username, live_start_epoch, started_at FROM sessions WHERE id=?', (sid,)); u = ''; t0 = 0
        if r:
            u = str(r[0][0] or '')
            try: t0 = float(r[0][1]) if r[0][1] else datetime.fromisoformat(str(r[0][2])).timestamp()
            except Exception: t0 = 0
        nm = (getattr(self, 'streamer_names', {}) or {}).get(u, u); dt = datetime.fromtimestamp(t0).strftime('%Y-%m-%d %H:%M') if t0 else ''
        clean = lambda s: re.sub(r'[<>]', '', str(s))
        if u == getattr(self, 'PHR_UNKNOWN', ''):                               # TK_V0.9.90 未指定主播的手機場次
            title = clean(f"手機錄屏 未指定主播 {dt} {self._sid_label(sid)}")[:100]
            desc = clean(f"TikLive Monitor 手機錄屏備份\n主播：未指定\n錄影開始：{dt}\n場次：{self._sid_label(sid)}\n檔案：{it['name']}")[:4900]
            return {'snippet': {'title': title, 'description': desc, 'categoryId': '22'}, 'status': {'privacyStatus': self._yt_priv_want(), 'selfDeclaredMadeForKids': False, 'embeddable': True}}
        if it.get('pfx'):                                                       # V1.1.66 手機錄特效版
            title = clean(f"{nm} @{u} {dt} #{sid:05d} 手機特效版" + (f" (p{it['k']})" if int(it.get('k') or 1) > 1 else ''))[:100]
            desc = clean(f"TikLive Monitor 手機錄特效（手機畫面，含禮物動畫）\n主播：{nm} (@{u})\n開播：{dt}\n場次：#{sid:05d}\n檔案：{it['name']}")[:4900]
            return {'snippet': {'title': title, 'description': desc, 'categoryId': '22'}, 'status': {'privacyStatus': self._yt_priv_want(), 'selfDeclaredMadeForKids': False, 'embeddable': True}}
        title = clean(f"{nm} @{u} {dt} #{sid:05d}" + (f" ({it['k']}/{it['n']})" if int(it.get('n') or 1) > 1 else ''))[:100]
        desc = clean(f"TikLive Monitor 錄影備份\n主播：{nm} (@{u})\n開播：{dt}\n場次：#{sid:05d}\n檔案：{it['name']}" + ("\n來源：SortCut 整理的舊錄影" if sid >= 9700000 else "\n來源：舊 YouTube 帳號整理" if sid >= 9500000 else ''))[:4900]
        return {'snippet': {'title': title, 'description': desc, 'categoryId': '22'}, 'status': {'privacyStatus': self._yt_priv_want(), 'selfDeclaredMadeForKids': False, 'embeddable': True}}

    def _yt_hdd_gate(self, path):
        """V0.8.20 硬碟優先：要上傳的 MP4 在傳統硬碟（HDD）上時，看那顆硬碟有多忙、有沒有在搬檔進去，決定上傳要不要讓.
        回傳 (倍率, 說明, 細節)：倍率 1＝照你設定的速度、0.35＝放慢、0＝先停（每 2 秒再看）. 在 SSD 上的不受影響."""
        info = {'drive': '', 'hdd': False, 'busy': None, 'moving': False}
        try:
            drv = (Path(path).drive or '').upper(); info['drive'] = drv
            hd = (Path(str(self.video_root())).drive or '').upper()            # 影片庫那顆（E）＝傳統硬碟，搬檔也是寫到這顆
            if not drv or drv != hd or self._is_ssd_path(Path(path)): return 1.0, f'{drv or "這個檔"} 不在影片庫硬碟（{hd}）上，不會搶硬碟', info
            info['hdd'] = True
            d = (getattr(getattr(self, 'sysmon', None), 'data', {}) or {})
            if d.get('t') and time.time() - float(d.get('t') or 0) < 30:
                bz = d.get('disk_busy') or {}; info['busy'] = next((float(v) for k, v in bz.items() if str(k).upper()[:2] == drv[:2]), None)
            lane = getattr(QApplication.instance(), '_tlm_hdd_lane', None)
            info['moving'] = bool(lane is not None and not getattr(lane, 'dead', False) and getattr(lane, 'cur', None))
            b = info['busy']; st_ = self._yt_state(); held = bool(st_.get('hdd_hold'))
            if b is not None:                                                   # 扣掉上傳自己讀硬碟造成的忙碌（不然自己讀一讀就以為硬碟很忙、停停走走）
                now_ = time.time(); rd = [x for x in list(st_.get('rd') or []) if now_ - x[0] < 6]
                own = sum(n for _t, n in rd) / 6.0                              # 最近 6 秒每秒讀多少
                info['own'] = round(min(b, own / 1.5e6), 1); b = max(0.0, b - info['own']); info['busy_other'] = round(b, 1)
            if b is not None and (b >= (70 if held else 85) or (info['moving'] and b >= 60)):
                return 0.0, f'{drv} 硬碟忙（{b:.0f}%）' + ('、正在搬檔進去' if info['moving'] else '') + '：上傳先停，硬碟閒下來自動繼續', info
            if info['moving'] or (b is not None and b >= 60):
                return 0.35, (f'{drv} 正在搬檔進去' if info['moving'] else f'{drv} 硬碟有點忙（{b:.0f}%）') + '：上傳放慢到 35%', info
            return 1.0, f'{drv} 硬碟閒（{b:.0f}%）：照你設定的速度' if b is not None else f'{drv} 讀不到忙碌度：照你設定的速度', info
        except Exception: return 1.0, '', info

    def _yt_inflow(self, q):
        """V1.1.36 平均一天新增幾部要上傳（照場次開播那天算排進上傳的檔案數；最近 7／14 天、不含今天）。10 分鐘快取."""
        c = self.__dict__.setdefault('_yt_inf_c', [0.0, None])
        if time.time() - c[0] < 600 and c[1] is not None: return c[1]
        q = q or self._yt_q(); by = {}
        for x in q.get('items') or []:
            try: by[int(x['sid'])] = by.get(int(x['sid']), 0) + 1
            except Exception: pass
        days = {}; today = datetime.now().date()
        sids = sorted(by)
        for i in range(0, len(sids), 400):
            ch = sids[i:i + 400]
            try:
                for sid, ep in self._web_db(f"SELECT s.id,{self._WEB_E} FROM sessions s WHERE s.id IN ({','.join('?' * len(ch))})", tuple(ch)):
                    if not ep: continue
                    d = datetime.fromtimestamp(float(ep)).date(); age = (today - d).days
                    if 1 <= age <= 14: days[age] = days.get(age, 0) + by[int(sid)]
            except Exception: pass
        a7 = sum(days.get(k, 0) for k in range(1, 8)) / 7.0; a14 = sum(days.get(k, 0) for k in range(1, 15)) / 14.0
        L = [[(today - timedelta(days=k)).strftime('%m/%d'), days.get(k, 0)] for k in range(14, 0, -1)]
        out = {'a7': round(a7, 1), 'a14': round(a14, 1), 'days': L}
        c[0] = time.time(); c[1] = out; return out

    def _yt_eta(self, q):
        """TK_V1.0.03 排隊全部傳完要幾天：一天能傳幾部＝min(每天最多, YouTube 學到的上限 lim, 最近 7 天實際單日最多)；
        照「先傳哪些」的順序，算今天／明天各會傳哪些、多少 GB。只讀記憶體裡的排隊檔，不碰硬碟."""
        try:
            q = q or self._yt_q(); its = q.get('items') or []
            W = sorted([x for x in its if x.get('state') == 'wait' or (x.get('state') == 'up')], key=self._yt_disp_key())
            if not W: return {'n': 0}
            W24 = self._yt_w24(); rate = max(1, W24['cap']); lim = 0; best = 0           # V1.1.05 照 24 小時窗：現在可以傳的＝上限 − 最近 24 小時已傳
            left_today = max(0, rate - W24['n'])
            gb = lambda L: round(sum(int(x.get('size') or 0) for x in L) / 1e9, 1)
            t1 = W[:left_today]; t2 = W[left_today:left_today + rate]
            import math
            # V1.1.39 使用者 11/19：每天還會新增（最近 7 天平均）→ 真正每天消化的＝上限 − 每天新增；不夠就永遠追不上
            try: inf = float((self._yt_inflow(q) or {}).get('a7') or 0)
            except Exception: inf = 0.0
            net = rate - inf; rest = max(0, len(W) - left_today)
            if rest == 0: days = 0
            elif net <= 0.5: days = None
            else: days = math.ceil(rest / net)
            days0 = 0 if rest == 0 else math.ceil(rest / rate)
            return {'n': len(W), 'gb': gb(W), 'rate': rate, 'why': '每 24 小時最多', 'inf': round(inf, 1), 'net': round(net, 1), 'days0': days0,
                    'today': len(t1), 'today_gb': gb(t1), 'tom': len(t2), 'tom_gb': gb(t2), 'days': days, 'never': days is None,
                    'need': math.ceil(inf + max(1, len(W)) / 30.0),
                    'done_d': (datetime.now() + timedelta(days=days)).strftime('%m/%d') if days else ''}
        except Exception as ex:
            return {'n': 0, 'err': str(ex)}

    def _yt_new_sids(self, days):
        """V1.1.13 開播時間在最近 days 天內的場次（10 分鐘快取）."""
        c = self.__dict__.get('_yt_new_c')
        if c and c[0] == days and time.time() - c[1] < 600: return c[2]
        lim = datetime.fromtimestamp(time.time() - days * 86400).strftime('%Y-%m-%d %H:%M:%S')
        try: S = {int(r[0]) for r in self._web_db('SELECT id FROM sessions WHERE replace(started_at,\'T\',\' \') >= ?', (lim,))}
        except Exception: S = set()
        self.__dict__['_yt_new_c'] = (days, time.time(), S); return S

    def _yt_disp_key(self):
        """TK_V0.9.98 清單照真的會傳的順序排：傳輸中 → 排隊中（照「先傳哪些」）→ 其他（新的在前）."""
        od = str(self.cfg('yt.order') or 'big'); SS = set()
        try: SS = self._s_sids() or set()
        except Exception: pass
        def k(x):
            st_ = x.get('state'); up = st_ == 'up' or (st_ == 'wait' and x.get('sent'))
            if up: return (0, 0, 0)
            if st_ == 'wait':
                sz = int(x.get('size') or 0)
                v = -sz if od == 'big' else sz if od == 'small' else -int(x['sid']) if od == 'new' else (int(x['sid']) if int(x['sid']) < 9000000 else 9e6 + float(x.get('t') or 0) / 1e3) if od == 'old' else float(x.get('t') or 0)
                if x.get('pri'): return (0.5, 0, float(x['pri']))              # TK_V1.0.10 插隊的
                return (1, int(x['sid']) not in SS, v)
            return (2, 0, -float(x.get('t') or 0))
        return k

    def _yt_space_tight(self):
        """TK_V0.8.34.002 影片庫那顆剩不到 12%（或不到 300 GB）就算快滿. 60 秒快取."""
        c = self.__dict__.get('_ysp_c')
        if c and time.time() - c[0] < 60: return c[1]
        r = False
        try:
            u = shutil.disk_usage(str(self.video_root())); r = u.free < 0.12 * u.total or u.free < 300 * 1024 ** 3
        except Exception: r = False
        self.__dict__['_ysp_c'] = (time.time(), r); return r

    def _yt_read(self, fh, n):
        """V0.8.20 讀要上傳的檔：只有讀的這一下用「背景」磁碟優先權（錄影、搬檔要用硬碟時 Windows 先給它們）；記下讀了多少（給硬碟閘門扣掉自己）."""
        st = self._yt_state(); t0 = time.time()
        try: _io_background(True)
        except Exception: pass
        try: blk = fh.read(n)
        finally:
            try: _io_background(False)
            except Exception: pass
        rd = st.setdefault('rd', deque(maxlen=64)); rd.append((time.time(), len(blk))); st['rd_t'] = st.get('rd_t', 0.0) + (time.time() - t0)
        return blk

    def _yt_buf_root(self, need, dst_name):
        """V0.8.20 上傳緩衝資料夾：有設定、存在、不在 C（程式／預覽圖那顆）也不在影片庫硬碟、剩餘空間夠（檔案＋50 GB）才用；不然回 (None, 原因)."""
        d = str(self.cfg('yt.buf_dir') or '').strip()
        if not d: return None, '沒有選上傳緩衝資料夾'
        r = Path(d)
        try:
            if not r.is_dir(): return None, f'緩衝資料夾不存在：{d}'
            if dst_name and (r / '_yt_buf' / dst_name).is_file(): return r / '_yt_buf', ''      # 已經複製好的：直接用（不用再看剩餘空間）
            drv = (r.drive or '').upper(); bad = {(Path(str(self.video_root())).drive or '').upper(), (Path(str(PACKAGE_DIR)).drive or '').upper(), (Path(str(self._edit_roots()[0])).drive or '').upper()}
            if not drv or drv in bad: return None, f'緩衝資料夾不能在 {drv or "這顆"}（C 或影片庫那顆）'
            if shutil.disk_usage(str(r)).free < need + 50e9: return None, f'{drv} 剩餘空間不夠（要檔案大小＋50 GB）'
            (r / '_yt_buf').mkdir(exist_ok=True); return r / '_yt_buf', ''
        except Exception as ex: return None, f'緩衝資料夾不能用：{ex}'

    def _yt_buf_copy(self, it, p, size, gen, T):
        """V0.8.20 🧪 A：硬碟閒時一口氣複製到緩衝資料夾（16 MB 一塊；硬碟忙就等、有點忙就降到 40 MB/s）. 回傳緩衝檔路徑；不行回 None（照 B 直接傳）."""
        st = self._yt_state(); root, why = self._yt_buf_root(size, f"{int(it['sid'])}_{it['name']}")
        if root is None: T['buf_why'] = why; return None
        dst = root / f"{int(it['sid'])}_{it['name']}"
        try:
            if dst.exists() and dst.stat().st_size == size: T['reused'] = True; return dst
        except Exception: pass
        part = dst.with_name(dst.name + '.part'); t0 = time.time(); CH = 16 * 1024 * 1024
        try:
            with open(p, 'rb') as fi, open(part, 'wb') as fo:
                done = 0
                while done < size:
                    if st.get('gen') is not gen or not self.cfg('yt.on'): raise InterruptedError
                    while True:
                        f_, why_, inf_ = self._yt_hdd_gate(p); st['hdd'] = dict(inf_, f=f_, why='（先搬到緩衝）' + why_, t=time.time()); st['hdd_hold'] = f_ <= 0
                        if f_ > 0: break
                        th = time.time(); time.sleep(2); T['hold'] += time.time() - th
                        if st.get('gen') is not gen or not self.cfg('yt.on'): raise InterruptedError
                    tb = time.time(); blk = self._yt_read(fi, min(CH, size - done)); T['hdd'] += time.time() - tb
                    if not blk: break
                    fo.write(blk); done += len(blk)
                    st['cur'] = {'sid': it['sid'], 'name': it['name'], 'sent': done, 'size': size, 'buf': True}; st['speed'] = len(blk) / max(0.001, time.time() - tb)
                    if f_ < 1:
                        need = len(blk) / 40e6 - (time.time() - tb)
                        if need > 0: time.sleep(need)
            if done != size: raise IOError('複製不完整')
            os.replace(str(part), str(dst)); return dst
        except Exception as ex:
            try: part.unlink()
            except Exception: pass
            if isinstance(ex, InterruptedError): raise
            T['buf_why'] = f'複製到緩衝失敗：{ex}'; return None

    def _yt_buf_clean(self, it, all_old):
        try:
            root = Path(str(self.cfg('yt.buf_dir') or '')) / '_yt_buf'
            if not str(self.cfg('yt.buf_dir') or '').strip() or not root.is_dir(): return
            if it is not None:
                for f in (root / f"{int(it['sid'])}_{it['name']}", root / f"{int(it['sid'])}_{it['name']}.part"):
                    try: f.unlink()
                    except Exception: pass
            if all_old:
                for f in root.iterdir():
                    try:
                        if time.time() - f.stat().st_mtime > 3 * 86400: f.unlink()
                    except Exception: pass
        except Exception: pass

    def _yt_find_file(self, it):
        """這個排隊項目的 MP4 現在在哪（被搬到分類資料夾、被影片庫整理改名都找得到）. 找不到＝None."""
        try:
            p = Path(str(it.get('path') or ''))
            if str(it.get('path') or '') and p.exists(): return p
            fs = [Path(f) for f in (self._vb_index(fresh=True).get(int(it['sid'])) or [])]
            nm = str(it.get('name') or ''); sz = int(it.get('size') or 0)
            for f in fs:
                if f.name == nm and f.exists(): return f
            for f in fs:
                try:
                    if sz and f.stat().st_size == sz: return f
                except Exception: pass
            m_ = re.search(r'(\d{8}_\d{6})', nm)
            if m_:
                for f in fs:
                    if m_.group(1) in f.name and f.exists(): return f
            try:                                                                # 上傳好被移到暫放資料夾的（只看，不建資料夾）
                for hd in (Path((p.drive or p.anchor) + os.sep) / self.YT_HOLD_NAME, Path(str(self.video_root())) / ('_' + self.YT_HOLD_NAME)):
                    if (hd / nm).exists(): return hd / nm
            except Exception: pass
        except Exception: pass
        return None

    def _yt_refind_gone(self, manual):
        """TK_V0.9.83 以前標成「檔案不見了，不傳」的：重新找一次（多半是被影片庫整理搬走／改名，不是真的刪了），找到的放回排隊."""
        st = self._yt_state(); back = []; still = 0
        try:
            with st['lock']:
                q = self._yt_q()
                for it in q.get('items') or []:
                    if it.get('state') != 'skip' or '不見' not in str(it.get('err') or ''): continue
                    f = self._yt_find_file(it)
                    if f is None: still += 1; continue
                    it['path'] = str(f); it['name'] = f.name; it['state'] = 'wait'; it.pop('err', None); it.pop('up', None); it['sent'] = 0
                    try: it['size'] = f.stat().st_size
                    except Exception: pass
                    back.append(int(it['sid']))
                if back: self._yt_save('yt_queue.json', q)
        except Exception as ex: return {'ok': False, 'message': f'重新找失敗：{ex}'}
        msg = (f'找回 {len(back)} 部（被影片庫整理搬走／改名，檔案都還在），放回排隊' if back else '沒有找回的') + (f'；{still} 部真的找不到（可能真的刪了或轉出）' if still else '')
        if back or manual:
            try: self._yt_note('🔎 ' + msg); self._wd_log('YouTube：' + msg)
            except Exception: pass
        return {'ok': True, 'n': len(back), 'still': still, 'message': msg}

    def _yt_upload_one(self, it, gen):
        """可續傳上傳：每塊 8 MB；照設定限速；斷線從 YouTube 記得的位置接著傳. 回傳 'done'／'retry'／'fail'／'quota'／'stop'."""
        st = self._yt_state(); _, Ap = self._yt_urls(); p = Path(it['path']); size = int(it['size'])
        if not p.exists():                                                      # TK_V0.8.34.006 分類搬檔換了資料夾：在這場的 MP4 裡找回來；TK_V0.9.83 影片庫整理改了檔名也找得到（比大小／檔名裡的時間）
            np_ = self._yt_find_file(it)
            if np_ is not None: p = np_; it['path'] = str(p)
        if not p.exists(): it['err'] = '檔案不見了（已經刪除或轉出），不傳'; return 'gone'      # TK_V0.9.59 不是 YouTube 的問題：不算失敗、不整個停
        if p.stat().st_size != size: it['size'] = size = p.stat().st_size; it.pop('up', None)
        T = {'t0': time.time(), 'hold': 0.0, 'hdd': 0.0, 'fresh': not it.get('up') and not it.get('sent')}   # V0.8.20 🧪 統計
        acc = self._yt_access()
        if not acc: return 'auth' if st.get('auth_bad') else 'retry'
        if not it.get('up'):
            body = json.dumps(self._yt_meta(it)).encode('utf-8')
            c, h, b = self._yt_http('POST', Ap + '/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status', body,
                                    {'Authorization': 'Bearer ' + acc, 'Content-Type': 'application/json; charset=UTF-8', 'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': str(size)})
            if c in (403, 429) and b'quota' in b.lower(): return 'quota'
            if c == 403 and b'insufficient' in b.lower() and b'scope' in b.lower():   # TK_V0.9.85 授權時沒勾「管理 YouTube」：要重新續授權，不是失敗
                st['auth_bad'] = '授權裡沒有 YouTube 權限（允許時要勾選「管理您的 YouTube 帳戶」）'; return 'auth'
            if b'uploadlimitexceeded' in b.lower() or b'exceeded the number of videos' in b.lower(): return 'limit'   # V0.8.23 頻道 24 小時上傳部數上限（不是失敗）
            if c in (401,): self._yt_save('yt_token.json', dict(self._yt_json('yt_token.json', {}), exp=0)); return 'retry'
            loc = {k.lower(): v for k, v in h.items()}.get('location')
            if c != 200 or not loc:
                try: em_ = ((json.loads(b.decode('utf-8')).get('error') or {}).get('message') or '')[:160]
                except Exception: em_ = b[:160].decode('utf-8', 'ignore')
                it['err'] = f'開始上傳失敗 {c}：{em_}'; return 'retry' if c >= 500 or c == 0 else 'fail'
            it['up'] = loc; it['sent'] = 0; it['up_t'] = time.time(); it['up_t0'] = time.time(); it['priv'] = self._yt_priv_want()
        elif time.time() - float(it.get('up_t') or 0) > 3 * 86400:               # V0.8.21 3 天前開始的上傳：不接了，從頭傳
            self._yt_fresh(it, '上次中斷太久', delay=5); return 'restart'
        else:                                                                   # 問 YouTube 已經收到多少
            try: c, h, b = self._yt_http('PUT', it['up'], b'', {'Authorization': 'Bearer ' + acc, 'Content-Range': f'bytes */{size}', 'Content-Length': '0'})
            except Exception: c, h, b = 0, {}, b''
            if c in (200, 201):
                try: it['vid'] = json.loads(b.decode('utf-8')).get('id', '')
                except Exception: pass
                return 'done'
            if c == 308:
                rg = {k.lower(): v for k, v in h.items()}.get('range', '')
                it['sent'] = int(rg.split('-')[1]) + 1 if '-' in rg else 0
            else:                                                               # V0.8.21 接不回去（斷線太久、停電重開、YouTube 不認得）：不勉強，從頭傳
                self._yt_fresh(it, f'上次中斷的接不回去（{c or "連不上"}）', delay=5); return 'restart'
        m_ = self._exp_mode('yt_buf'); arm = m_ if m_ in ('A', 'B') else ('A' if (int(it['sid']) + len(it['name'])) % 2 else 'B')   # V0.8.20 先問過 YouTube 收了多少，才決定要不要先搬到緩衝
        src = p; f0_, _w, inf0 = self._yt_hdd_gate(p)
        if arm == 'A' and inf0.get('hdd') and it.get('sent', 0) < size * 0.8:
            try: b_ = self._yt_buf_copy(it, p, size, gen, T)
            except InterruptedError: return 'stop'
            if b_ is not None: src = b_
            else: arm = 'B'
        elif arm == 'A': arm = 'B'                                               # 檔案本來就不在硬碟上／快傳完了：沒得比
        T['arm'] = arm; T['src_buf'] = src != p
        if T.get('reused'): T['fresh'] = False
        CH = 32 * 1024 * 1024                                             # V1.2.16 每塊 8 → 32 MB：一天少 1.4 萬次來回（LOG：一天 1.9 萬次 308）
        with open(src, 'rb') as fh:
            while it['sent'] < size:
                if st.get('gen') is not gen or not self.cfg('yt.on'): return 'stop'
                while True:                                                     # V0.8.20 硬碟優先：HDD 忙就先等（讀之前就讓，不搶錄影／搬檔）
                    f_, why_, inf_ = self._yt_hdd_gate(src); st['hdd'] = dict(inf_, f=f_, why=('已經先搬到緩衝槽，' if T['src_buf'] else '') + why_, t=time.time())
                    st['hdd_hold'] = f_ <= 0
                    if f_ > 0: break
                    st['speed'] = 0.0; th = time.time(); time.sleep(2); T['hold'] += time.time() - th
                    if st.get('gen') is not gen or not self.cfg('yt.on'): st['hdd_hold'] = False; return 'stop'
                a = int(it['sent']); fh.seek(a); tr_ = time.time(); blk = self._yt_read(fh, min(CH, size - a)); t0 = time.time()
                if not T['src_buf']: T['hdd'] += t0 - tr_
                acc = self._yt_access()
                if not acc: return 'auth' if st.get('auth_bad') else 'retry'
                c, h, b = self._yt_http('PUT', it['up'], blk, {'Authorization': 'Bearer ' + acc, 'Content-Length': str(len(blk)), 'Content-Range': f'bytes {a}-{a + len(blk) - 1}/{size}'}, timeout=300)
                if c in (200, 201):
                    it['sent'] = size
                    try: it['vid'] = json.loads(b.decode('utf-8')).get('id', '')
                    except Exception: pass
                    try:                                                        # V0.8.20 🧪 統計（整支從頭傳的才算）＋刪緩衝檔
                        if T['fresh']: self._exp_stat('yt_buf', T['arm'], files=1, gb=size / 1e9, sec=time.time() - T['t0'], hold=T['hold'], hdd=T['hdd'])
                        if T.get('buf_why'):
                            with _EXP_LOCK: self._exp_cfg()['stats'].setdefault('yt_buf', {})['note'] = {'msg': 'A 沒做成：' + T['buf_why'], 't': round(time.time())}
                    except Exception: pass
                    if T['src_buf']: self._yt_buf_clean(it)
                    return 'done'
                if c != 308: it['err'] = f'上傳中斷 {c}'; return 'retry'
                st['up_hb'] = time.time()
                rg = {k.lower(): v for k, v in h.items()}.get('range', '')
                it['sent'] = int(rg.split('-')[1]) + 1 if '-' in rg else a
                dt = max(0.001, time.time() - t0); st['speed'] = len(blk) / dt
                                                                                # V0.8.19 限速隨時可改：每 0.5 秒重看一次設定（0＝不限速）
                while st.get('gen') is gen and self.cfg('yt.on'):
                    try: mb_ = float(self.cfg('yt.mbps'))
                    except Exception: mb_ = 20.0
                    f_ = float((st.get('hdd') or {}).get('f') or 1.0)          # V0.8.20 硬碟有點忙：放慢
                    if mb_ <= 0 and f_ >= 1: break
                    if mb_ <= 0: mb_ = 200.0                                    # 不限速但硬碟忙：當 200 Mbps 再乘倍率
                    mb_ = mb_ * f_; st['eff'] = mb_
                    need = len(blk) / (max(0.5, mb_) * 1e6 / 8) - (time.time() - t0)
                    if need <= 0: break
                    time.sleep(min(0.5, need))
                st['cur'] = {'sid': it['sid'], 'name': it['name'], 'sent': it['sent'], 'size': size}
                if time.time() - float(it.get('_sv', 0)) > 20:
                    it['_sv'] = time.time(); self._yt_sync_item(it)
        return 'retry'

    def _yt_sync_item(self, it):
        st = self._yt_state()
        with st['lock']:
            q = self._yt_q()
            for x in q['items']:
                if int(x['sid']) == int(it['sid']) and x['name'] == it['name']:
                    if x.get('state') == 'skip' and it.get('state') in ('wait', 'up') and not it.get('sent'):   # TK_V0.8.34.006 剛被拿掉（刪除／處置 F）：不要蓋回去
                        it['_skip'] = True; it['state'] = 'skip'; continue
                    x.update({k: v for k, v in it.items() if not k.startswith('_')})
            self._yt_save('yt_queue.json', q)

    def _yt_note(self, msg):
        """V0.7.42.013 YouTube 通知：電腦右下角跳一下＋「YouTube 上傳」頁最近通知（最多 20 則）."""
        st = self._yt_state(); L = st.setdefault('notes', []); L.append({'t': time.time(), 'msg': msg}); del L[:-20]
        try: self._wd_log('YouTube：' + msg)
        except Exception: pass
        try: self._ui_call.emit(lambda m=msg: self._tray.showMessage('TikLive Monitor · YouTube', m, QSystemTrayIcon.Information, 6000))
        except Exception: pass

    def _yt_fresh(self, it, why, delay):
        """V0.8.21 接不回去就不勉強：把這個檔重新從頭傳（換一個新的上傳），最多 4 次；還不行就標失敗、換下一個."""
        it['tries'] = int(it.get('tries') or 0) + 1
        for k in ('up', 'vid', 'url', 'yt_status', 'up_t', 'done_t'): it.pop(k, None)
        it['sent'] = 0
        if it['tries'] >= 4:                                                   # TK_V0.9.36 試 4 次都不行：多半是 YouTube 每日上限 → 留下失敗訊息、回到排隊（6 小時後再輪到），不標失敗
            it['state'] = 'wait'; it['tries'] = 0; it['nfail'] = int(it.get('nfail') or 0) + 1
            it['err'] = f'上次失敗（{time.strftime("%m/%d %H:%M")}，第 {it["nfail"]} 輪）：{why}'; it['retry_t'] = time.time(); it['retry_in'] = 6 * 3600
            self._yt_note(f"⏳ #{int(it['sid']):05d} {it['name']}：試了 4 次沒成功（多半是 YouTube 每日上限），放回排隊，6 小時後再輪到")
        else:
            it['state'] = 'wait'; it['err'] = why + '：重新從頭傳'; it['retry_t'] = time.time(); it['retry_in'] = delay

    def _yt_check(self, it):
        """上傳完：問 YouTube 處理好了沒. processed＝拿到網址；被刪掉／處理失敗＝重新從頭傳；太長被拒＝標失敗（要先驗證帳號）."""
        acc = self._yt_access(); _, Ap = self._yt_urls()
        if not acc: return
        if not it.get('vid'): self._yt_fresh(it, '上傳完成但沒有影片編號'); return
        c, h, b = self._yt_http('GET', Ap + f"/youtube/v3/videos?part=status,processingDetails,contentDetails&id={it['vid']}", headers={'Authorization': 'Bearer ' + acc})
        if c != 200:
            it['chk_bad'] = int(it.get('chk_bad') or 0) + 1                      # 一直問不到（超過 1 天）：重傳
            if it['chk_bad'] >= 288: it.pop('chk_bad', None); self._yt_fresh(it, f'問不到 YouTube 處理狀態（{c}）')
            return
        it.pop('chk_bad', None)
        try: x = (json.loads(b.decode('utf-8')).get('items') or [None])[0]
        except Exception: x = None
        if x and it.get('state') == 'ready' and not it.get('ydur'):             # V1.5.54 ✂ 記下這部在 YouTube 上多長（之後變短＝被剪過）
            try: it['ydur'] = _side_module('ytcut').iso(x['contentDetails']['duration']) or None
            except Exception: pass
        if not x:                                                               # V1.2.65 LOG 11/28：同一個檔 1 小時內「找不到 → 從頭傳」4 次（一次 1～2 GB）
            now_ = time.time(); nf_ = float(it.get('nf_t') or 0)
            if not nf_: it['nf_t'] = now_; return                                # 剛傳完 YouTube 有時候一下子還查不到：先等，30 分鐘內一直找不到才算
            if now_ - nf_ < 1800: return
            it.pop('nf_t', None); it['nf_n'] = int(it.get('nf_n') or 0) + 1
            if it['nf_n'] >= 3:                                                 # 重傳 2 次還是傳完就不見：多半是被 YouTube 刪掉，不要一直重傳（帳號會被盯上）
                it['state'] = 'fail'; it['err'] = f'YouTube 上傳完 30 分鐘還是找不到，已經重傳 {it["nf_n"] - 1} 次（可能被 YouTube 刪掉），先不再傳'
                self._yt_note(f"✖ #{int(it['sid']):05d} {it['name']}：傳完 30 分鐘 YouTube 上還是找不到，已經重傳 {it['nf_n'] - 1} 次，先不再傳（可能被 YouTube 刪掉；要再傳到 YouTube 頁按重試）")
                return
            self._yt_fresh(it, 'YouTube 上找不到這部（可能被刪了）')
            self._yt_note(f"#{int(it['sid']):05d} {it['name']}：傳完 30 分鐘 YouTube 上還是找不到（被刪了？），重新排隊從頭傳（第 {it['nf_n']} 次）")
            return
        it.pop('nf_t', None)
        stt = x.get('status') or {}; us = stt.get('uploadStatus', ''); ps = (x.get('processingDetails') or {}).get('processingStatus', '')
        rr = stt.get('rejectionReason') or stt.get('failureReason') or ''
        it['yt_status'] = us
        if us == 'processed' or ps == 'succeeded':
            it['state'] = 'ready'; it['url'] = f"https://youtu.be/{it['vid']}"; it['ready_t'] = time.time(); it.pop('err', None)
            self._yt_note(f"✔ #{int(it['sid']):05d} 上傳好了：{it['url']}")
        elif us == 'rejected' and rr in ('length', 'tooLong'):
            it['state'] = 'fail'; it['err'] = 'YouTube：影片超過 15 分鐘被拒（帳號要先驗證手機）'; it['long'] = True
            st = self._yt_state(); st['long_t'] = 0                              # 馬上重新檢查帳號能不能傳長影片
            self._yt_note(f"✖ #{int(it['sid']):05d} 影片太長被 YouTube 拒絕：要先到 youtube.com/verify 驗證手機（驗證好按「我驗證好了」會自動重傳）")
        elif us == 'rejected' and rr == 'duplicate':
            it['state'] = 'fail'; it['err'] = 'YouTube：跟頻道上另一部一模一樣（重複）'
        elif us in ('rejected', 'failed', 'deleted') or ps in ('failed', 'terminated'):
            self._yt_fresh(it, f'YouTube 處理失敗 {us} {rr}'.strip())
        elif time.time() - float(it.get('done_t') or time.time()) > 3 * 86400:
            self._yt_fresh(it, '傳上去 3 天了 YouTube 還沒處理好')

    def _yt_24h(self, q):
        """V0.8.23 最近 24 小時開始上傳的部數、最早那部的時間（YouTube 的頻道上限是滾動 24 小時）."""
        q = q or self._yt_q(); now = time.time()
        ts = sorted(float(x.get('up_t0') or x.get('done_t') or 0) for x in q['items'] if x.get('state') in ('proc', 'ready', 'up') or x.get('done_t'))
        ts = [t for t in ts if now - t < 86400]
        return len(ts), (ts[0] if ts else None)

    def _yt_priv_sync(self, max_n):
        """V0.8.24 已經傳上去的影片照設定改隱私（不公開／私人）；每次最多 20 部（每部 50 點 API 額度）."""
        want = self._yt_priv_want(); st = self._yt_state(); acc = self._yt_access(); _, Ap = self._yt_urls()
        if not acc: return 0
        with st['lock']: todo = [dict(x) for x in self._yt_q()['items'] if x.get('vid') and x.get('state') in ('proc', 'ready') and x.get('priv', 'private') != want][:max_n]
        n = 0; done = {}
        for it in todo:
            body = json.dumps({'id': it['vid'], 'status': {'privacyStatus': want, 'embeddable': True, 'selfDeclaredMadeForKids': False}}).encode('utf-8')
            try: c, h, b = self._yt_http('PUT', Ap + '/youtube/v3/videos?part=status', body, {'Authorization': 'Bearer ' + acc, 'Content-Type': 'application/json; charset=UTF-8'})
            except Exception: continue
            if c == 200: done[(int(it['sid']), it['name'])] = want; n += 1
            elif c == 404: done[(int(it['sid']), it['name'])] = want              # 影片不見了：不要一直試（處理狀態那邊會重傳）
            elif c in (403, 429) and b'quota' in b.lower(): break
            time.sleep(0.5)
        if done:
            with st['lock']:
                q = self._yt_q()
                for x in q['items']:
                    k = (int(x['sid']), x['name'])
                    if k in done: x['priv'] = done[k]
                self._yt_save('yt_queue.json', q)
            self._yt_note(f"已經把 {n} 部改成「{'不公開' if want == 'unlisted' else '私人'}」")
        return n

    def _ytc_info(self):
        st = self._ytdlp_state(); y, dn = self._ytdlp_paths()
        return {'ok': True, 'ready': bool(y and dn), 'inst': st.get('inst'), 'inst_msg': st.get('inst_msg', ''), 'cur': st.get('cur'), 'q': len(st.get('q') or []),
                'msg': st.get('msg', ''), 'last': st.get('last'), 'priv': self._yt_priv_want()}

    def _ytc_add(self, sid, a, b, name):
        """排一個「從 YouTube 抓這段」：a、b＝開播後第幾秒（最長 30 分鐘）."""
        try: sid = int(sid); a = float(a); b = float(b)
        except Exception: return {'ok': False, 'message': '參數不對'}
        if b < a: a, b = b, a
        if b - a < 2: return {'ok': False, 'message': '至少要 2 秒'}
        if b - a > 1800: return {'ok': False, 'message': '一次最多 30 分鐘'}
        y, dn = self._ytdlp_paths()
        if not (y and dn): return {'ok': False, 'need_install': True, 'message': '還沒安裝剪輯工具（yt-dlp＋Deno）：先按「安裝」'}
        L = sorted((self._yt_linkmap().get(sid) or []), key=lambda x: x[0])
        if not L: return {'ok': False, 'message': '這場還沒有 YouTube 網址（還沒傳好）'}
        if self._yt_priv_want() != 'unlisted': return {'ok': False, 'message': '影片是「私人」：要抓片段請先在設定把 YouTube 影片隱私改成「不公開」'}
        st = self._ytdlp_state()
        with st['lock']:
            if len(st['q']) >= 20: return {'ok': False, 'message': '排太多了，等前面的做完'}
            st['q'].append({'sid': sid, 'a': a, 'b': b, 'name': str(name or '')[:30], 't': time.time()})
            if not st.get('running'):
                st['running'] = True; threading.Thread(target=self._ytc_boss, name='TikLiveYtc', daemon=True).start()
        return {'ok': True, 'message': f'排進去了：從 YouTube 抓 {fmt_elapsed(int(a))}～{fmt_elapsed(int(b))}（{int(b - a)} 秒）'}

    def _ytc_boss(self):
        st = self._ytdlp_state()
        try:
            while True:
                with st['lock']:
                    if not st['q']: return
                    job = st['q'].pop(0); st['cur'] = dict(job, pct=0, msg='準備中')
                try: r = self._ytc_make(job, st['cur'])
                except Exception as ex: r = {'ok': False, 'message': f'{type(ex).__name__}: {ex}'}
                st['last'] = dict(r, sid=job['sid'], t=time.time()); st['cur'] = None
                self._wd_log('YouTube 抓片段：' + str(r.get('message')))
        finally: st['running'] = False

    def _ytc_make(self, job, cur):
        sid = int(job['sid']); a = float(job['a']); b = float(job['b']); y, dn = self._ytdlp_paths(); ff = self._experiment_ffmpeg()
        L = sorted((self._yt_linkmap().get(sid) or []), key=lambda x: x[0])
        va, pick = _side_module('vecs').ytpos(self, L, a); url = pick[1]; vb = va + max(2.0, b - a)
        r = self._web_db('SELECT username,live_start_epoch,started_at FROM sessions WHERE id=?', (sid,))
        u = str(r[0][0] or '') if r else ''; nick = self.streamer_names.get(u, u) or u or 'session'
        try: live = float(r[0][1]) if r and r[0][1] else datetime.fromisoformat(str(r[0][2])).timestamp()
        except Exception: live = 0
        root = self._edit_roots()[0]; root.mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(str(root)).free < 3 * 1024 ** 3: return {'ok': False, 'message': 'C 槽剩不到 3 GB，先清一點空間'}
        eid = 'e' + datetime.now().strftime('%Y%m%d_%H%M%S'); stamp = datetime.fromtimestamp(live).strftime('%Y%m%d_%H%M%S') if live else '00000000_000000'
        sn = self._lib_safe(nick)[:24]; d = root / f"EDIT_{sn}_{stamp}_#{sid:05d}_{eid}"; d.mkdir(exist_ok=True)
        fn = f"{sn}_{stamp[:8]}_#{sid:05d}_YouTube{fmt_elapsed(int(a)).replace(':', '')}" + (f"_{self._lib_safe(job.get('name') or '')[:20]}" if job.get('name') else '') + '.mp4'
        out = d / fn; tmpl = str(d / (fn[:-4] + '.dl.%(ext)s'))
        cmd = [str(y), '--no-playlist', '--newline', '--js-runtimes', f'deno:{dn}',
               '-f', 'bv*[height<=1080][ext=mp4]+ba[ext=m4a]/bv*[height<=1080]+ba/b', '--merge-output-format', 'mp4',
               '--download-sections', f'*{va:.1f}-{vb:.1f}', '-o', tmpl]
        if ff: cmd += ['--ffmpeg-location', str(Path(ff).parent)]
        cmd.append(url); cur['msg'] = '向 YouTube 要這一段…'
        try: pr = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **_no_window_kwargs(idle=True))
        except Exception as ex: shutil.rmtree(d, ignore_errors=True); return {'ok': False, 'message': f'yt-dlp 開不起來：{ex}'}
        tail = deque(maxlen=12); t0 = time.time()
        for ln in iter(pr.stdout.readline, b''):
            s_ = ln.decode('utf-8', 'ignore').strip(); tail.append(s_)
            m_ = re.search(r'(\d+(?:\.\d+)?)%', s_)
            if m_: cur['pct'] = float(m_.group(1)); cur['msg'] = '下載中'
            if time.time() - t0 > 3600:
                try: pr.kill()
                except Exception: pass
                break
        try: rc = pr.wait(timeout=30)
        except Exception: rc = -1
        got = [x for x in d.glob(fn[:-4] + '.dl.*') if x.suffix.lower() == '.mp4']
        if rc != 0 or not got or got[0].stat().st_size < 10000:
            shutil.rmtree(d, ignore_errors=True)
            err = next((x for x in reversed(tail) if 'ERROR' in x), tail[-1] if tail else '')
            hint = '（YouTube 改版時 yt-dlp 要更新：上傳頁按「安裝／更新剪輯工具」）' if 'Sign in' not in err else '（影片要「不公開」才抓得到）'
            return {'ok': False, 'message': f'沒抓成功：{err[:160]}{hint}'}
        os.replace(str(got[0]), str(out))
        for x in d.glob(fn[:-4] + '.dl.*'):
            try: x.unlink()
            except Exception: pass
        meta = {'id': eid, 'sid': sid, 'u': u, 'name': job.get('name') or 'YouTube 片段', 't': round(time.time()), 'segs': [{'k': -1, 'a': a, 'b': b, 'yt': url}],
                'opt': {'split': True, 'merge': False, 'precise': False, 'from': 'grid', 'yt': True}, 'status': 'done',
                'files': [{'f': fn, 'kind': 'seg', 'i': 1, 'k': -1, 'a': a, 'b': b}]}
        (d / 'project.json').write_text(json.dumps(meta, ensure_ascii=False), encoding='utf-8')
        self.__dict__.get('_edit_sc', {}).update(t=0); self.__dict__.pop('_ebu_c', None); self.__dict__.get('_prof_c', {}).clear()
        return {'ok': True, 'eid': eid, 'file': fn, 'message': f'#{sid:05d} 從 YouTube 抓好了：{fmt_elapsed(int(a))}～{fmt_elapsed(int(b))}（在「剪好的」裡，也可以當初剪再細剪）'}

    def _yt_long_ok(self, force):
        """V0.8.21 這個頻道能不能傳超過 15 分鐘的影片（longUploadsStatus）；1 小時問一次. 回傳 (可以?, 狀態)."""
        st = self._yt_state()
        if not force and time.time() - float(st.get('long_t') or 0) < 3600: return st.get('long_ok', True), st.get('long_s', '')
        st['long_t'] = time.time()
        try:
            acc = self._yt_access(); _, Ap = self._yt_urls()
            if not acc: return st.get('long_ok', True), st.get('long_s', '')
            c, h, b = self._yt_http('GET', Ap + '/youtube/v3/channels?part=status&mine=true', headers={'Authorization': 'Bearer ' + acc})
            if c != 200: return st.get('long_ok', True), st.get('long_s', '')
            s_ = ((json.loads(b.decode('utf-8')).get('items') or [{}])[0].get('status') or {}).get('longUploadsStatus', '')
            st['long_s'] = s_; st['long_ok'] = s_ in ('allowed', '')
            if st['long_ok']:                                                   # 驗證好了：被拒的那些自動重傳
                with st['lock']:
                    q = self._yt_q(); n = 0
                    for x in q['items']:
                        if x.get('long') and x.get('state') == 'fail':
                            x.pop('long', None); x['tries'] = 0; self._yt_fresh(x, '帳號已經可以傳長影片'); n += 1
                    if n: self._yt_save('yt_queue.json', q); self._yt_note(f'✔ 帳號已經可以傳長影片：{n} 個被拒的重新排隊')
        except Exception: pass
        return st.get('long_ok', True), st.get('long_s', '')

    def _yt_boss(self, gen):
        st = self._yt_state(); last_auto = 0.0; last_chk = 0.0
        self._yt_buf_clean(all_old=True); last_bc = time.time()
        try: self._yt_fail_back()                                               # TK_V0.9.36 以前標失敗的放回排隊（只做一次）
        except Exception: pass
        try:                                                                    # V0.8.23 之前被「超過上傳部數」標失敗的：放回排隊（不是真的失敗）
            with st['lock']:
                q0 = self._yt_q(); n0 = 0
                for x in q0['items']:
                    if x.get('state') == 'fail' and 'exceeded the number of videos' in str(x.get('err') or ''):
                        x['state'] = 'wait'; n0 += 1
                        for k in ('err', 'up', 'tries', 'rtries', 'retry_in'): x.pop(k, None)
                        x['sent'] = 0
                if n0:
                    n24, _t = self._yt_24h(q0); q0['lim'] = max(int(q0.get('lim') or 0), n24, 1); q0['lim_t'] = time.time(); self._yt_save('yt_queue.json', q0)
                    self._yt_note(f'{n0} 個因為「YouTube 一天上傳部數上限」被標失敗的，放回排隊；會照 24 小時視窗自動傳')
        except Exception: pass                                        # V0.8.20 3 天以上的緩衝檔（當機、沒傳完）清掉
        try:                                                                    # TK_V0.8.97 重開程式前因為失敗停著的：照停
            q_ = self._yt_q()
            if float(q_.get('pause_until') or 0) > time.time() and float(q_['pause_until']) > float(st.get('pause_until') or 0): st['pause_until'] = float(q_['pause_until']); st['pause_why'] = str(q_.get('pause_why') or '')
        except Exception: pass
        try:                                                                    # TK_V0.9.59 以前「檔案不見了」被當成失敗：改成不傳，並解開因為它停住的 12 小時
            with st['lock']:
                q7 = self._yt_q(); ng = 0
                try: vix_ = self._vb_index()
                except Exception: vix_ = None
                for x in q7.get('items') or []:
                    if x.get('state') == 'wait' and '檔案不見了' in str(x.get('err') or '') and not Path(str(x.get('path') or '')).exists() \
                       and vix_ is not None and not any(f.name == x.get('name') for f in (vix_.get(int(x.get('sid') or 0)) or [])):
                        x['state'] = 'skip'; x['err'] = '檔案不見了（已經刪除或轉出），不傳'; x.pop('retry_in', None); ng += 1
                if ng:
                    if str(q7.get('pause_why') or '').startswith('⏸ 上傳失敗'): q7.pop('pause_until', None); q7.pop('pause_why', None); st['pause_until'] = 0; st['pause_why'] = ''; st['fail_run'] = 0
                    self._yt_save('yt_queue.json', q7)
            if ng: self._yt_note(f'{ng} 個檔案已經不見了（刪除或轉出），改成不傳；因為它們停住的上傳已經解開')
        except Exception: pass
        try:
            while st.get('gen') is gen and self.cfg('yt.on'):
                if not self._yt_json('yt_token.json', {}).get('refresh'): st['msg'] = '還沒連結 YouTube'; time.sleep(30); continue
                now = time.time()
                if now - last_bc > 3600: last_bc = now; self._yt_buf_clean(all_old=True)      # V0.8.20 每小時清一次 3 天以上的緩衝檔
                if now - last_auto > 600:
                    last_auto = now
                    try: self._yt_hold_migrate()                                # TK_V1.0.97 一次：舊暫放資料夾改名、私人 → 不公開
                    except Exception: pass
                    try: self._yt_priv_sync()                                   # V0.8.24 已經傳上去的照設定改「不公開／私人」
                    except Exception: pass
                    try: self._yt_enqueue(None, 'auto')
                    except Exception: pass
                if now - last_chk > 300:                                        # 處理中的：每 5 分鐘問一次
                    last_chk = now
                    q = self._yt_q(); ch = False
                    for it in q['items']:
                        if it.get('state') == 'proc':
                            try: self._yt_check(it); ch = True
                            except Exception: pass
                    if ch:
                        with st['lock']:
                            q2 = self._yt_q(); m = {(int(x['sid']), x['name']): x for x in q['items']}
                            for x in q2['items']:
                                y = m.get((int(x['sid']), x['name']))
                                if y and y.get('state') != x.get('state'): x.update({k: v for k, v in y.items() if not k.startswith('_')})
                            self._yt_save('yt_queue.json', q2)
                    try: self._yt_out_after_tick()                              # TK_V0.8.34.006 傳完再轉出（跟自動刪除無關）
                    except Exception: pass
                    try: self._yt_auto_delete()
                    except Exception: pass
                    try: self._yt_unskip_lv(); self._yt_del_after_tick()          # V1.1.02 先傳再刪
                    except Exception: pass
                    try: self._yt_hold_auto()                                  # V1.1.35 隔離區：YouTube 上再確認一次沒問題 → 自動刪原檔
                    except Exception: pass
                if now < float(st.get('pause_until') or 0): st['msg'] = (st.get('pause_why') or 'YouTube 今天的額度用完') + '，' + datetime.fromtimestamp(st['pause_until']).strftime('%m/%d %H:%M') + ' 再繼續'; time.sleep(30); continue
                day = datetime.now().strftime('%Y-%m-%d')
                with st['lock']:
                    q = self._yt_q()
                    if q.get('day') != day: q['day'] = day; q['n'] = 0; self._yt_save('yt_queue.json', q)
                hok_, hmsg_ = self._yt_hours_ok()                               # TK_V1.0.41 上傳時段
                if not hok_: st['msg'] = '⏰ ' + hmsg_; st['cur'] = None; time.sleep(60); continue
                W24 = self._yt_w24()                                            # V1.1.05 每 24 小時最多 N 部（照完成時間滾動）
                if not W24.get('ready', True):
                    st['msg'] = '讀取上傳紀錄中（算最近 24 小時傳了幾部）…'; st['cur'] = None; time.sleep(5); continue
                if not W24['ok']:
                    left_ = max(0, W24['next'] - now)
                    st['msg'] = f"24 小時內已傳完 {W24['n']} 部（上限 {W24['cap']}）：第 {W24['cap'] + 1} 部 {datetime.fromtimestamp(W24['next']).strftime('%m/%d %H:%M')} 開始（還要 {int(left_ // 3600)} 小時 {int(left_ % 3600 // 60)} 分）"
                    st['cur'] = None; time.sleep(min(60, max(5, left_ + 1))); continue
                lok_, ls_ = self._yt_long_ok()                                  # V0.8.21 帳號還不能傳長影片：先不傳（傳了也會被拒）
                if not lok_:
                    st['msg'] = f'⚠ 你的 YouTube 帳號還不能傳超過 15 分鐘的影片（{ls_}）：請到 youtube.com/verify 用手機驗證，驗證好按「我驗證好了」'; st['cur'] = None; time.sleep(60); continue
                upk = st.get('uploading'); busy_k = upk if upk and now - float(st.get('up_hb') or 0) < 420 else None     # V0.7.42.016 熱更新：舊版本還在傳的那個先不要碰（不會兩邊同時傳）
                cand = [x for x in q['items'] if x.get('state') in ('wait', 'up') and now - float(x.get('retry_t') or 0) > float(x.get('retry_in') or 600) and (int(x['sid']), x['name']) != busy_k]
                try:                                                            # TK_V0.9.98 照你選的順序（預設大的先：一天 10 部的限制下傳最多 GB）
                    od_ = str(self.cfg('yt.order') or 'big')
                    if od_ == 'big': cand.sort(key=lambda x: -int(x.get('size') or 0))
                    elif od_ == 'small': cand.sort(key=lambda x: int(x.get('size') or 0))
                    elif od_ == 'new': cand.sort(key=lambda x: -int(x['sid']) if int(x['sid']) < 9000000 else -float(x.get('t') or 0) / 1e3)
                    elif od_ == 'old': cand.sort(key=lambda x: int(x['sid']) if int(x['sid']) < 9000000 else 9e6 + float(x.get('t') or 0) / 1e3)   # V1.1.13 舊的場次先傳
                except Exception: pass
                try:                                                            # V1.1.13 最近幾天的場次先不傳（可能還要合併）；已經開始傳的照傳完
                    hd_ = float(self.cfg('yt.hold_new_days') or 0)
                    if hd_ > 0:
                        new_ = self._yt_new_sids(hd_)
                        if new_: cand = [x for x in cand if (x.get('state') == 'up' or x.get('sent')) or int(x['sid']) not in new_]
                    cand.sort(key=lambda x: not (x.get('state') == 'up' or x.get('sent')))
                except Exception: pass
                try:                                                            # TK_V0.8.34.002 影片庫硬碟快滿：大的先傳（傳完、確認後刪掉空出最多）；不然照排隊順序
                    if self._yt_space_tight():
                        cand.sort(key=lambda x: (not (x.get('state') == 'up' or x.get('sent')), -int(x.get('size') or 0)))
                        self._yt_note_once('big_first', '影片庫硬碟剩不多：先傳大的檔（確認刪除後空出最多空間）', 6 * 3600)
                except Exception: pass
                try:                                                            # TK_V0.9.93 S 級主播永遠先傳（已經在傳的那部照傳完）
                    SS_ = self._s_sids()
                    if SS_: cand.sort(key=lambda x: (not (x.get('state') == 'up' or x.get('sent')), int(x['sid']) not in SS_))
                except Exception: pass
                try:                                                            # V1.5.05 使用者 12/18：🧹 冗餘（舊）的跟新的穿插：每傳 2 部新的、插 1 部舊的；舊的要 AI 看完才傳
                    RD_ = {id(x) for x in cand if x.get('why') == 'rd' and not (x.get('state') == 'up' or x.get('sent'))}
                    if RD_:
                        NA_ = self._noai(); SU_ = {}
                        if NA_:                                                 # V1.5.15 不用 AI 判斷的主播：不等 AI，直接排上傳
                            try: SU_ = self._sid_users([int(x['sid']) for x in cand if id(x) in RD_ and not x.get('u')]) or {}
                            except Exception: SU_ = {}
                        aiok_ = lambda x: self._jh_ai_p(int(x['sid'])).exists() or str(x['sid']) in self._jh_S().get('nohlp', set()) or (x.get('rd_t') and now - float(x['rd_t']) > 14 * 86400) or bool(NA_ and str(x.get('u') or SU_.get(int(x['sid'])) or '') in NA_)   # V1.5.07 使用者：願意等 AI 看完再傳（看不了的或等 14 天才照傳）
                        for x in cand:
                            if id(x) in RD_: x.setdefault('rd_t', round(now))
                        oldturn = int(st.get('rdc') or 0) >= 2
                        cand = [x for x in cand if id(x) not in RD_ or aiok_(x)]
                        cand.sort(key=lambda x: (not (x.get('state') == 'up' or x.get('sent')), (x.get('why') == 'rd') != oldturn))
                except Exception: pass
                try:                                                            # TK_V1.0.10 你按「⏫ 下一個傳」的最先（照按的先後）
                    cand.sort(key=lambda x: (not (x.get('state') == 'up' or x.get('sent')), not x.get('pri'), float(x.get('pri') or 0)))
                except Exception: pass
                it = None; nprep = 0                                            # V0.8.20 精選（每 2 秒）做完才傳；已經開始傳的照傳
                chg = {}
                for x in cand:
                    if x.get('state') == 'up' or x.get('sent'): it = x; break
                    ok_, why_ = self._yt_prep_ok(x['sid'])
                    if not ok_ and x.get('prep_t') and now - float(x['prep_t']) > 2 * 86400: ok_ = True; why_ = ''       # 等了 2 天還做不完（壞檔、一直出錯）：照傳，不卡住
                    pv = ('' if ok_ else why_, x.get('prep_t') or (None if ok_ else round(now)))
                    if (x.get('prep') or '', x.get('prep_t')) != pv: chg[(int(x['sid']), x['name'])] = pv; x['prep'], x['prep_t'] = pv
                    if ok_: it = x; break
                    nprep += 1
                if it is not None and not (it.get('state') == 'up' or it.get('sent')):   # TK_V0.8.34.001 要開始新的一部：它那顆硬碟現在很忙、別顆有可傳的 → 先傳別顆的
                    try:
                        if self._yt_hdd_gate(it.get('path') or '')[0] <= 0:
                            alt_ = next((x for x in cand if x is not it and not x.get('sent') and self._yt_hdd_gate(x.get('path') or '')[0] >= 1 and self._yt_prep_ok(x['sid'])[0]), None)
                            if alt_ is not None: it = alt_; self._yt_note_once('alt_drive', '影片庫硬碟正忙：先傳放在別顆硬碟上的')
                    except Exception: pass
                if it is None and cand:                                         # V0.8.21 不空等：精選還沒做完的也先傳（上傳不會刪任何東西）；精選做完才會移到暫放
                    it = next((x for x in cand if x.get('state') in ('wait', 'up')), None)
                if it is not None and not (it.get('state') == 'up' or it.get('sent')) and st.get('rdk') != (int(it['sid']), it['name']):   # V1.5.05 穿插計數（同一部重試不重算）
                    st['rdk'] = (int(it['sid']), it['name']); st['rdc'] = 0 if it.get('why') == 'rd' else int(st.get('rdc') or 0) + 1
                if chg:                                                         # 記到佇列檔（頁面看得到每個在等什麼）
                    with st['lock']:
                        q2 = self._yt_q()
                        for y in q2['items']:
                            k_ = (int(y['sid']), y['name'])
                            if k_ in chg: y['prep'], y['prep_t'] = chg[k_]
                        self._yt_save('yt_queue.json', q2)
                if it is None:
                    st['msg'] = '待命：沒有要上傳的'; st['cur'] = None; time.sleep(30); continue
                it['state'] = 'up'; st['cur'] = {'sid': it['sid'], 'name': it['name'], 'sent': it.get('sent', 0), 'size': it['size']}; st['msg'] = '上傳中'; self._yt_sync_item(it)
                if it.get('_skip'): st['cur'] = None; continue                  # 剛剛被拿掉了：不傳
                st['uploading'] = (int(it['sid']), it['name']); st['up_hb'] = time.time()
                try: r = self._yt_upload_one(it, gen)
                except Exception as ex: r = 'retry'; it['err'] = f'{type(ex).__name__}: {ex}'
                if st.get('uploading') == (int(it['sid']), it['name']): st['uploading'] = None
                if r == 'stop': return                                          # 換新版本／關掉：不寫回（新版本會接手，從 YouTube 記得的位置續傳）
                if r == 'done' and not it.get('vid'): r = 'fail'; it['err'] = 'YouTube 說收完了，但沒有給影片編號（請到 YouTube Studio 看一下）'
                if r == 'gone':                                                 # TK_V0.9.59 檔案已經刪掉／轉出：直接不傳，換下一部（以前當成失敗 → 整個停 12 小時，一直輪到它就一直停）
                    it['state'] = 'skip'; it.pop('retry_in', None); st['cur'] = None; self._yt_sync_item(it)
                    try: self._wd_log(f"YouTube：#{int(it['sid']):05d} {it['name']} 檔案不見了，不傳（換下一部）")
                    except Exception: pass
                    continue
                if r in ('done', 'fail', 'quota'): self._yt_buf_clean(it)             # V0.8.20 緩衝檔不留
                if r == 'done': st['fail_run'] = 0; st['retry_run'] = 0
                elif r == 'fail':                                               # TK_V0.8.97 失敗一次就整個先停（不要幾百部一部接一部去失敗，怕被 YouTube 當成濫用）
                    st['fail_run'] = int(st.get('fail_run') or 0) + 1; hrs_ = 12 if st['fail_run'] <= 1 else 24
                    st['pause_until'] = time.time() + hrs_ * 3600; st['pause_why'] = f'⏸ 上傳失敗，先停 {hrs_} 小時（不一部接一部試，怕被 YouTube 封鎖；要馬上再試按「重試失敗的」）'
                    try: self._wd_log(f"YouTube：#{int(it['sid']):05d} 上傳失敗（{str(it.get('err', ''))[:120]}）→ 全部先停 {hrs_} 小時")
                    except Exception: pass
                    try:                                                        # 記到佇列檔：重開程式也照停
                        with st['lock']: q5 = self._yt_q(); q5['pause_until'] = st['pause_until']; q5['pause_why'] = st['pause_why']; self._yt_save('yt_queue.json', q5)
                    except Exception: pass
                elif r == 'auth':                                               # TK_V0.9.83 YouTube 授權過期（Google「測試中」的應用程式，授權 7 天就失效）：停到你重新連結
                    it['state'] = 'wait'; it.pop('err', None)
                    st['pause_until'] = time.time() + 30 * 86400; st['pause_why'] = '⛔ YouTube 授權過期了（' + str(st.get('auth_bad') or '')[:80] + '）→ 請按「取消連結」再「🔗 連結 YouTube」重新登入一次，就會接著傳'
                    try:
                        with st['lock']: q5 = self._yt_q(); q5['pause_until'] = st['pause_until']; q5['pause_why'] = st['pause_why']; self._yt_save('yt_queue.json', q5)
                    except Exception: pass
                    try: self._anom('yt_auth', 'bad', '⛔ YouTube 授權過期，上傳停住了', str(st.get('auth_bad') or '')[:120], '到「YouTube 上傳」頁按「取消連結」再「🔗 連結 YouTube」重新登入一次')   # V1.5.05 真的停住才提醒（異常提醒每次打開都看得到）
                    except Exception: pass
                    try: self._wd_log('YouTube：授權過期（' + str(st.get('auth_bad') or '') + '）→ 停到重新連結')
                    except Exception: pass
                    try: self._yt_sync_item(it)
                    except Exception: pass
                    st['cur'] = None; return
                elif r == 'retry':                                              # 連續 3 次中斷（不管哪一部）：先停 2 小時
                    st['retry_run'] = int(st.get('retry_run') or 0) + 1
                    if st['retry_run'] >= 3:
                        st['retry_run'] = 0; st['pause_until'] = time.time() + 2 * 3600; st['pause_why'] = '⏸ 連續 3 次上傳中斷，先停 2 小時（YouTube 或網路可能有狀況）'
                        try: self._wd_log('YouTube：連續 3 次上傳中斷 → 先停 2 小時')
                        except Exception: pass
                if r == 'done':
                    it['state'] = 'proc'; it['done_t'] = time.time(); it.pop('err', None); it.pop('rtries', None); it.pop('retry_in', None)
                    with st['lock']:
                        q3 = self._yt_q(); q3['n'] = int(q3.get('n') or 0) + 1
                        n24_, _t = self._yt_24h(q3)
                        if q3.get('lim') and n24_ + 1 > int(q3['lim']): q3['lim'] = n24_ + 1     # 上限放寬了：跟著調高
                        self._yt_save('yt_queue.json', q3)
                    self._wd_log(f"YouTube：#{int(it['sid']):05d} {it['name']} 上傳完成（{it.get('vid')}），等 YouTube 處理")
                elif r == 'quota': it['state'] = 'wait'; st['pause_until'] = time.time() + 6 * 3600; st['pause_why'] = 'YouTube 今天的額度用完'; self._yt_note('今天的上傳額度用完，6 小時後自動繼續')
                elif r == 'fail':                                               # TK_V0.9.36 失敗也放回排隊（留下訊息），整個先停的保護照舊
                    it['nfail'] = int(it.get('nfail') or 0) + 1; it['state'] = 'wait'; it['retry_t'] = time.time(); it['retry_in'] = 6 * 3600
                    it['err'] = f'上次失敗（{time.strftime("%m/%d %H:%M")}，第 {it["nfail"]} 輪）：{it.get("err", "")}'
                    self._yt_note(f"⏳ #{int(it['sid']):05d} {it['name']} 這次沒傳成（{str(it.get('err', ''))[:80]}），放回排隊")
                elif r == 'limit':                                              # V0.8.23 頻道 24 小時上限：不算失敗，記住上限、等視窗空出來
                    it['state'] = 'wait'; it.pop('err', None); it.pop('up', None); it['sent'] = 0
                    try: n24r = int(self._yt_daily().get('n24') or 0)           # V1.1.04 也看實際上傳紀錄（排隊檔有時少算 → 上限被記成 2）；讀檔放在鎖外面
                    except Exception: n24r = 0
                    with st['lock']:
                        q4 = self._yt_q(); n24, t0_ = self._yt_24h(q4)
                        nl_ = max(1, n24, n24r)
                        old_ = int(q4.get('lim') or 0); q4['lim'] = nl_; q4['lim_t'] = time.time(); self._yt_save('yt_queue.json', q4)
                    st['pause_until'] = time.time() + 3600; st['pause_why'] = f'YouTube 拒絕再傳（24 小時內已傳 {nl_} 部）：1 小時後再試'   # V1.1.05 照 24 小時窗傳，被拒就 1 小時後再試
                    if old_ != nl_: self._yt_note(f'YouTube 拒絕再傳：24 小時內已傳 {nl_} 部，1 小時後再試（不會標失敗）')
                elif r == 'restart': pass                                       # V0.8.21 _yt_fresh 已經設好（重新從頭傳／試太多次標失敗）
                elif r == 'retry':                                              # 斷線、YouTube 暫時有問題：2 分鐘後再試；同一個連續 5 次 → 從頭傳
                    it['rtries'] = int(it.get('rtries') or 0) + 1
                    if it['rtries'] >= 5: it['rtries'] = 0; self._yt_fresh(it, f"連續 5 次中斷（{it.get('err', '')}）")
                    else: it['state'] = 'wait'; it['retry_t'] = time.time(); it['retry_in'] = 120
                else: it['state'] = 'wait'
                self._yt_sync_item(it); st['cur'] = None; time.sleep(2)
        finally:
            if st.get('gen') is gen: st['running'] = False

    def _yt_prep_ok(self, sid):
        """V0.8.20 刪掉 MP4 就救不回來的事要先做完：精選分析（每 2 秒一張，順便做好檔案總管的每 30 秒預覽圖）.
        V0.8.21 不擋上傳了（上傳不刪東西，跟精選同時跑比較快）；只擋「移到暫放」：精選沒做完的場次不會被移走.
        （20 張截圖、禮物片段在「移到暫放」那一步一定先做.）回傳 (可以傳?, 還在等什麼)."""
        sid = int(sid)
        return True, ''                                                         # V1.5.98 舊的「精選」拿掉了，不用等它

    def _yt_ready_sids(self, include_restored):
        """每個 MP4 都已經在 YouTube 處理好的場次（可以移到暫放）. V0.8.20 自動那邊不算你「放回原位」過的場次."""
        q = self._yt_q(); by = {}
        for x in q['items']:
            if not include_restored and x.get('restored'): continue
            by.setdefault(int(x['sid']), []).append(x)
        vi = self._vb_index(); out = []
        for sid, L in by.items():
            names = {p.name for p in (vi.get(sid) or [])}
            if names and all(any(x['name'] == n and x.get('state') == 'ready' for x in L) for n in names) and self._yt_prep_ok(sid)[0]: out.append(sid)
        return sorted(out)

    def _yt_delete_ready(self, sids, _q, _user):
        """刪已經上傳好的場次的 MP4（跟整理 MP4 同一套：先截 20 張、只刪 MP4、剪輯成品不碰）."""
        ok = set(self._yt_ready_sids()); want = [s for s in (sids or sorted(ok)) if int(s) in ok]
        if not _user:
            sk_ = self._ytd_skip(); want = [s for s in want if int(s) not in sk_]   # V1.5.33 截圖截不夠的先跳過（你自己指定的照做）
        if not want: return {'ok': False, 'message': '沒有已經上傳好、還有 MP4 的場次'}
        nC = 0
        try:                                                                    # V1.2.55 MP4 全都還在 C 的場次先不排（排了也搬不了，LOG：每小時白試 400 多場）
            vi = self._vb_index() or {}; w2 = []
            for s in want:
                L = [p for p in (vi.get(int(s)) or []) if str(p).lower().endswith('.mp4')]
                if L and all(self._hold_on_c(p) for p in L): nC += 1
                else: w2.append(s)
            want = w2
        except Exception: pass
        if not want: return {'ok': False, 'message': f'{nC} 場的 MP4 都還在 C 槽（SSD），等搬到硬碟再移到隔離區'}
        fv = self._hlf_sids(); fmsg = self._hlf_skip_msg(fv, want); want = [s for s in want if not fv.get(int(s))]   # V0.7.42.033 有 ⭐ 收藏的場次不刪
        if not want: return {'ok': False, 'message': '已經上傳好的場次都有 ⭐ 收藏的片段，沒有刪本機 MP4'}
        st = self._lv_state()
        if st.get('running') or (st.get('pend') and not _q): return self._lv_enqueue('ytdel', want)     # TK_V1.0.72 排隊，不叫你等
        ys_ = self._yt_state()                                                  # V0.7.42.040 手動、自動都檢查；狀態放 QApplication（熱更新也認得）
        with ys_['lock']:
            if ys_.get('del_busy'): return {'ok': False, 'message': '上一批還在刪，請稍等'}
            ys_['del_busy'] = True
        KL = _side_module('keeplist')
        if not _user: want = want[:KL.AUTO_N]                                   # V1.5.72 自動的：一輪最多 6 場、一場一場來、中間休息、電腦忙就停
        if len(want) >= 30:                                                     # V1.2.55 一次很多（修好之後補做）：這批先在隔離區留 12 小時才自動刪原檔
            try:
                if not float(ys_.get('hold_grace') or 0) > time.time():
                    ys_['hold_grace'] = time.time() + 12 * 3600; self._wd_log(f'YouTube：這次一次移 {len(want)} 場到隔離區，先留 12 小時才照「隔離區自動刪原檔」的設定刪')
            except Exception: pass
        def work():
            n = 0; nf = 0; nb = 0; n0 = 0
            for sid in want:
                r = self._web_db('SELECT username FROM sessions WHERE id=?', (sid,))
                if not r: continue
                if not _user and not KL.wait(self, ((self._vb_index() or {}).get(int(sid)) or [''])[0]): break
                for _ in range(3600):
                    if not self._purge_state().get('running'): break
                    time.sleep(1)
                rr = self.delete_videos(str(r[0][0]), sid, only_mp4=True, force_shots=True, why='yt', hold=True)   # V0.8.20 先移到暫放，等你確認再刪
                if rr.get('ok'):
                    for _ in range(36000):
                        if not self._purge_state().get('running'): break
                        time.sleep(1)
                    res_ = self._purge_state().get('result') or {}                # V1.2.55 算真的搬了幾個（原本「開始」就算一場：LOG 寫 420 場，其實 0 個）
                    if int(res_.get('files') or 0): n += 1; nf += int(res_.get('files') or 0); nb += int(res_.get('bytes') or 0)
                    else: n0 += 1
                    if int(res_.get('files') or 0): self._ytd_skip(sid, ok=True)
                    else: self._ytd_skip(sid, ok=False)                        # V1.5.41 截不夠、或沒有可以移的 MP4（#08408 每 5 分鐘白做一次）→ 都隔天再試
                if not _user: KL.rest(self, KL.AUTO_REST)
            self._wd_log(f'YouTube：{n} 場已上傳好的 MP4 移到暫放資料夾（{nf} 個、{nb / 1e9:.1f} GB；先截 60 張、網址留在場次裡）' + (f'；{n0} 場沒有可以移的 MP4' if n0 else '') + (f'；{nC} 場還在 C 槽先不移' if nC else ''))
            try: self.__dict__.get('_vb_idx', {}).update(t=0)
            except Exception: pass
        threading.Thread(target=self._ytdel_run, args=(work,), name='TikLiveYTDel', daemon=True).start()
        return {'ok': True, 'message': f'開始處理 {len(want)} 場：先截 60 張圖，再把 MP4 移到暫放資料夾（YouTube 網址留著；確認後再刪）' + fmsg}

    def _yt_hold_migrate(self):
        """TK_V1.0.97 背景、一次：各顆槽舊名的暫放資料夾 → 新名字（同一顆槽改名＝一瞬間）；清單路徑跟著改；資料夾裡清單上沒有的 MP4 也補進清單（不會漏）.
        也把「私人」改成「不公開」（之前傳的由 _yt_priv_sync 每 10 分鐘改 20 部）."""
        st = self._yt_state()
        if st.get('hold_mig'): return
        st['hold_mig'] = 1
        def run():
            try:
                if str(self.cfg('yt.privacy') or '') == 'private' and not self.ui_settings.value('yt_priv_mig97', ''):
                    self.ui_settings.setValue('yt.privacy', 'unlisted'); self.ui_settings.setValue('yt_priv_mig97', '1'); self._yt_note('照你的決定：之後上傳改「不公開」，之前「私人」的會每 10 分鐘改 20 部')
            except Exception: pass
            try:
                import string
                drives = [f'{c}:\\' for c in string.ascii_uppercase if os.path.exists(f'{c}:\\')] if os.name == 'nt' else []
                with _YTH_LOCK: L = self._yt_hold_load(); dsts = {x['dst'] for x in L['items']}
                for x in L['items']:
                    p = Path(x['dst'])
                    if p.parent.name in self.YT_HOLD_OLD: drives.append(str(p.parent.parent))
                moved = 0; added = 0
                for dv in dict.fromkeys(drives):
                    for old in self.YT_HOLD_OLD:
                        od = Path(dv) / old; nd = Path(dv) / self.YT_HOLD_NAME
                        if not od.is_dir(): continue
                        with _YTH_LOCK:
                            if not nd.exists():
                                try: os.replace(str(od), str(nd))
                                except Exception: nd.mkdir(exist_ok=True)
                            if od.is_dir():                                     # 新資料夾早就有：一個一個搬進去
                                for f in list(od.iterdir()):
                                    t_ = nd / f.name; k = 1
                                    while t_.exists(): t_ = nd / f'{f.stem}_{k}{f.suffix}'; k += 1
                                    try: os.replace(str(f), str(t_)); moved += 1
                                    except Exception: pass
                                try: od.rmdir()
                                except Exception: pass
                            L = self._yt_hold_load()
                            for x in L['items']:
                                p = Path(x['dst'])
                                if p.parent == od:
                                    np_ = nd / p.name
                                    if np_.exists(): x['dst'] = str(np_)
                            known = {Path(x['dst']).name for x in L['items'] if Path(x['dst']).parent == nd}
                            for f in nd.iterdir():
                                if f.is_file() and f.suffix.lower() in ('.mp4', '.flv', '.mkv') and f.name not in known:
                                    m_ = re.match(r'#(\d+)__', f.name)
                                    L['items'].append({'src': '', 'dst': str(f), 'sid': int(m_.group(1)) if m_ else 0, 'size': f.stat().st_size, 't': round(f.stat().st_mtime, 3), 'found': 1}); added += 1
                            self._yt_save('yt_hold.json', L)
                if moved or added: self._wd_log(f'YouTube 隔離區：舊資料夾併到「{self.YT_HOLD_NAME}」，搬 {moved} 個、補進清單 {added} 個')
            except Exception as ex: self._wd_log(f'YouTube 隔離區改名失敗：{ex}')
        threading.Thread(target=run, daemon=True, name='TikLiveHoldMig').start()

    def _yt_hold_dir(self, f):
        """V0.8.20 暫放資料夾：跟那個 MP4 同一顆槽的最上層（同一顆＝改名搬過去，一瞬間）；最上層不能建（沒權限、網路磁碟）就放影片庫資料夾裡."""
        drv = Path(f).drive or Path(f).anchor
        d = Path(drv + os.sep) / self.YT_HOLD_NAME
        try: d.mkdir(parents=True, exist_ok=True); return d
        except Exception: pass
        d = Path(str(self.video_root())) / ('_' + self.YT_HOLD_NAME)
        if (d.drive or '').upper() != (Path(f).drive or '').upper(): raise OSError('暫放資料夾建不起來')
        d.mkdir(parents=True, exist_ok=True); return d

    def _yt_hold_move(self, f, sids):
        """先把這筆記進清單、再改名搬過去（搬失敗就把那筆拿掉）：不會有「檔案搬了但清單上沒有」."""
        f = Path(f); d = self._yt_hold_dir(f)
        m_ = re.search(r'session_(\d+)_', str(f)); sid = int(m_.group(1)) if m_ else (int(sids[0]) if sids else 0)
        dst = d / f"#{sid:05d}__{f.parent.name.replace('session_', 's_')}__{f.name}"
        k = 1
        while dst.exists(): dst = d / f"#{sid:05d}__{k}__{f.name}"; k += 1
        if (f.drive or '').upper() != (dst.drive or '').upper(): raise OSError('不同顆槽，不搬')
        sz = f.stat().st_size; ent = {'src': str(f), 'dst': str(dst), 'sid': sid, 'size': sz, 't': round(time.time(), 3)}
        try:
            g_ = float(self._yt_state().get('hold_grace') or 0)
            if g_ > time.time(): ent['grace'] = round(g_)                       # V1.2.55 補做的那一大批：時間到之前不自動刪
        except Exception: pass
        with _YTH_LOCK:
            L = self._yt_hold_load()
            if not L.get('g12'):                                                # V1.2.66 第一次用修好的搬法（1.2.55）：之後 12 小時內搬進來的都先留 12 小時
                try:                                                            # （更新時正在跑的那一批是舊程式開的，不會設 hold_grace；用這個補上）
                    L['g12'] = time.time(); ys_ = self._yt_state(); ys_['hold_grace'] = max(float(ys_.get('hold_grace') or 0), time.time() + 12 * 3600)
                    ent['grace'] = round(ys_['hold_grace'])
                    self._wd_log('YouTube：修好之後第一次移到隔離區 → 接下來 12 小時移進去的都先留 12 小時，才照「隔離區自動刪原檔」的設定刪')
                except Exception: pass
            L['items'].append(ent); self._yt_save('yt_hold.json', L)
            try: os.replace(str(f), str(dst))
            except Exception:
                L = self._yt_hold_load(); L['items'] = [x for x in L['items'] if x.get('dst') != str(dst)]; self._yt_save('yt_hold.json', L); raise

    def _yt_hold_list(self):
        """TK_V1.0.97 隔離區抽查頁（背景、只讀）：每個 MP4 的場次、主播、開播時間、大小、YouTube 連結."""
        with _YTH_LOCK: L = [dict(x) for x in self._yt_hold_load()['items']]
        L = [x for x in L if os.path.exists(x['dst'])]
        sids = sorted({int(x.get('sid') or 0) for x in L if x.get('sid')}); info = {}
        for i in range(0, len(sids), 400):
            ch = sids[i:i + 400]
            try:
                for sid, u, nick, st_ in self._web_db(f"SELECT s.id,s.username,COALESCE(NULLIF(s.streamer_name,''),s.username),{self._WEB_E} FROM sessions s WHERE s.id IN ({','.join('?' * len(ch))})", tuple(ch)): info[int(sid)] = (u, nick, st_)
            except Exception: pass
        url = {}
        for x in self._yt_q().get('items') or []:
            if x.get('url'): url.setdefault(int(x['sid']), []).append(x['url'])
        out = []
        for i, x in enumerate(L):
            sid = int(x.get('sid') or 0); u, nick, st_ = info.get(sid, ('', '', 0))
            out.append({'i': i, 'sid': sid, 'u': u, 'nick': nick, 'st': st_, 'size': int(x.get('size') or 0), 'name': Path(x['dst']).name, 'dst': x['dst'], 't': x.get('t'), 'url': (url.get(sid) or [''])[0], 'found': x.get('found', 0)})
        out.sort(key=lambda r: (-(r['st'] or 0), r['sid']))
        return {'ok': True, 'items': out, 'n': len(out), 'bytes': sum(r['size'] for r in out), 'upto': max((x.get('t') or 0 for x in L), default=0), 'name': self.YT_HOLD_NAME}

    def _yt_hold_info(self):
        with _YTH_LOCK: L = list(self._yt_hold_load()['items'])
        live = [x for x in L if Path(x['dst']).exists()]
        dirs = sorted({str(Path(x['dst']).parent) for x in live}); low = []
        for d in dirs:
            try:
                fr = shutil.disk_usage(d).free
                if fr < 150e9: low.append(f'{Path(d).drive or d} 只剩 {fr / 1e9:.0f} GB')
            except Exception: pass
        return {'n': len(live), 'bytes': sum(int(x.get('size') or 0) for x in live), 'sessions': len({x.get('sid') for x in live}), 'dirs': dirs,
                'oldest': min((x['t'] for x in live), default=None), 'newest': max((x['t'] for x in live), default=None), 'low': low}

    def _yt_hold_auto(self):
        """V1.1.35 使用者 11/19：隔離區不用手動刪。放進來超過 yt.hold_auto_h 小時、而且當下再問 YouTube 一次
        （那部影片還在、已經處理好 processed）→ 自動刪原檔。問不到、找不到、不是 processed 的一律留著（寧可不刪）。30 分鐘做一次."""
        if not self.cfg('yt.hold_auto'): return 0
        st = self._yt_state(); now = time.time()
        if now - float(st.get('hold_auto_t') or 0) < 1800 or st.get('hold_busy'): return 0
        bz_ = bool(st.get('del_busy'))
        if bz_:                                                                 # V1.5.45 別的場次一直在搬 → 最多等 1 小時就照清（12/19～12/24 被 6 場一直重做擋住 5 天，隔離區堆到 1.3 TB）
            if not st.get('hold_wait_t'): st['hold_wait_t'] = now
            if now - st['hold_wait_t'] < 3600: return 0
        st['hold_wait_t'] = 0; st['hold_auto_t'] = now
        acc = self._yt_access(); _, Ap = self._yt_urls()
        if not acc: return 0
        wait_h = max(0.0, float(self.cfg('yt.hold_auto_h') or 0))
        with _YTH_LOCK: L = [dict(x) for x in self._yt_hold_load()['items']]
        due = [x for x in L if now - float(x.get('t') or now) >= wait_h * 3600 and float(x.get('grace') or 0) <= now and os.path.exists(x['dst'])]
        if not due: return 0
        qi = {}
        for it in self._yt_q().get('items') or []:
            if it.get('vid') and it.get('state') == 'ready': qi.setdefault(int(it['sid']), []).append(it)
        pick = []
        for x in due:
            src_n = Path(str(x.get('src') or '')).name
            cand = [it for it in qi.get(int(x.get('sid') or 0), []) if it.get('name') == src_n or Path(str(it.get('path') or '')).name == src_n]
            if cand: pick.append((x, cand[0]['vid']))
        if not pick: return 0
        ok_v = set()
        for i in range(0, len(pick), 50):                                       # 每次問 50 部（1 點額度）
            ids = ','.join(sorted({v for _, v in pick[i:i + 50]}))
            try:
                c, h, b = self._yt_http('GET', Ap + f"/youtube/v3/videos?part=status,contentDetails&id={ids}", headers={'Authorization': 'Bearer ' + acc})
                if c != 200: continue
                for v in json.loads(b.decode('utf-8')).get('items') or []:
                    bw_ = self._yt_blk_why(v)
                    if bw_: self._yt_blk_mark(v.get('id'), bw_); continue                 # V1.5.05 被版權封鎖：原檔先留著（那部看不到，原檔是唯一一份）
                    if (v.get('status') or {}).get('uploadStatus') == 'processed': ok_v.add(v.get('id'))
            except Exception: continue
        go = [x for x, v in pick if v in ok_v]
        if not go: return 0
        KL = _side_module('keeplist'); more = len(go) > KL.PURGE_N; go = sorted(go, key=lambda x: float(x.get('t') or 0))[:KL.PURGE_N]
        with st['lock']:
            if st.get('hold_busy'): return 0
            st['hold_busy'] = True
        def run():                                                              # V1.5.72 使用者：「慢慢的、循序的刪，不要讓系統卡死」→ 自己一條線、一次一個、中間休息、電腦忙就等；不擋上傳
            n = 0; bb = 0; dirs = set()
            try:
                for x in go:
                    p = Path(x['dst'])
                    if p.parent.name.lstrip('_') not in (self.YT_HOLD_NAME,) + self.YT_HOLD_OLD: continue
                    if not self.cfg('yt.hold_auto') or not KL.wait(self, p): break
                    with _YTH_LOCK:
                        Lk = self._yt_hold_load()
                        if not any(y['dst'] == x['dst'] for y in Lk['items']): continue      # 剛剛被你放回原位了
                        try:
                            if p.exists(): sz = p.stat().st_size; p.unlink(); n += 1; bb += sz
                        except Exception: continue                                # 正在播放之類：下一輪再試
                        dirs.add(p.parent); Lk['items'] = [y for y in Lk['items'] if y['dst'] != x['dst']]; self._yt_save('yt_hold.json', Lk)
                    KL.rest(self, KL.PURGE_REST)
                for d in dirs:
                    try:
                        if not self._yt_state().get('del_busy') and d.exists() and not any(d.iterdir()): d.rmdir()      # 正在搬檔進來就先不收空資料夾
                    except Exception: pass
                if more: st['hold_auto_t'] = time.time() - 1500                 # 還有：5 分鐘後接著刪
                if n: self._wd_log(f'YouTube 隔離區：{n} 個 MP4（{bb / 1e9:.1f} GB）YouTube 上再確認過還在、已處理好 → 自動刪原檔（截圖、預覽圖、字幕、留言都留著）')
            finally: st['hold_busy'] = False
        threading.Thread(target=run, name='TikLiveHoldDel', daemon=True).start()
        return len(go)

    def _yt_hold_purge(self, upto):
        """確認沒問題：刪暫放清單上的 MP4——只刪你看到的那一批（放進來的時間 ≤ upto；之後才放進來的不刪）；檔案一定要在暫放資料夾裡才刪."""
        st = self._yt_state()
        if st.get('del_busy'): return {'ok': False, 'message': '還在把上傳好的移到暫放，等它做完、畫面更新後再按'}
        try: upto = float(upto) if upto is not None else None
        except Exception: upto = None
        if upto is None: return {'ok': False, 'message': '請重新整理頁面再按一次（要確認你看到的是哪一批）'}
        with st['lock']:
            if st.get('hold_busy'): return {'ok': False, 'message': '正在處理，請稍等'}
            st['hold_busy'] = True
        try:
            n = 0; b = 0; err = []; dirs = set()
            with _YTH_LOCK:
                L = self._yt_hold_load(); keep = []
                for x in L['items']:
                    p = Path(x['dst'])
                    if _side_module('sidehdd').down(self, x['dst']) or float(x.get('t') or 0) > upto + 0.001 or p.parent.name.lstrip('_') not in (self.YT_HOLD_NAME,) + self.YT_HOLD_OLD: keep.append(x); continue
                    try:
                        if p.exists(): sz = p.stat().st_size; p.unlink(); n += 1; b += sz
                        dirs.add(p.parent)
                    except Exception as ex: keep.append(x); err.append(f'{p.name}：{ex}')
                L['items'] = keep; self._yt_save('yt_hold.json', L)
            for d in dirs:                                                      # 空了就把暫放資料夾也刪掉
                try:
                    if d.exists() and not any(d.iterdir()): d.rmdir()
                except Exception: pass
            self._wd_log(f'YouTube：暫放資料夾刪除 {n} 個 MP4（{b / 1e9:.1f} GB）' + (f'；{len(err)} 個刪不掉' if err else ''))
            return {'ok': not err, 'message': f'已刪除暫放的 {n} 個 MP4（{b / 1e9:.1f} GB）' + (f'；{len(err)} 個刪不掉（可能正在播放）：' + '、'.join(err[:3]) if err else '') + (f'；{len(keep)} 個是後來才放進來的，這次沒刪' if keep and not err else '')}
        finally: st['hold_busy'] = False

    def _yt_hold_restore(self):
        """反悔：暫放的 MP4 全部搬回原來的位置（同一顆槽，一瞬間）；那幾場之後不會再自動移到暫放."""
        st = self._yt_state()
        with st['lock']:
            if st.get('hold_busy') or st.get('del_busy'): return {'ok': False, 'message': '正在處理，請稍等'}
            st['hold_busy'] = True
        try:
            n = 0; back = set()
            with _YTH_LOCK:
                L = self._yt_hold_load(); keep = []
                for x in L['items']:
                    p = Path(x['dst']); o = Path(x['src'])
                    try:
                        if _side_module('sidehdd').down(self, p): keep.append(x); continue      # V1.6.74 放在另一顆硬碟、現在沒接著：紀錄留著
                        if not p.exists(): continue
                        o.parent.mkdir(parents=True, exist_ok=True)
                        if o.exists(): keep.append(x); continue
                        os.replace(str(p), str(o)); n += 1; back.add(int(x.get('sid') or 0))
                    except Exception: keep.append(x)
                L['items'] = keep; self._yt_save('yt_hold.json', L)
            if back:                                                            # 反悔的場次：標記起來，自動移到暫放不會再把它們搬走
                with st['lock']:
                    q = self._yt_q()
                    for it in q['items']:
                        if int(it['sid']) in back: it['restored'] = True
                    self._yt_save('yt_queue.json', q)
            try: self.__dict__.get('_vb_idx', {}).update(t=0); self._lib_invalidate()
            except Exception: pass
            return {'ok': True, 'message': f'已把 {n} 個 MP4 搬回原位（這幾場之後不會再自動移到暫放；要移請再按「移到暫放」）' + (f'；{len(keep)} 個沒搬（原位置已經有檔案，或放在另一顆硬碟）' if keep else '')}
        finally: st['hold_busy'] = False

    def _yt_pipe(self):
        """{sid: 'wait'|'up'|'proc'|'ready'}：還在 YouTube 流程裡、MP4 還不能動的場次（10 秒快取）. ready＝傳好了、還沒移到暫放."""
        c = self.__dict__.get('_ypp_c')
        if c and time.time() - c[0] < 10: return c[1]
        m = {}; rank = {'up': 4, 'wait': 3, 'proc': 2, 'ready': 1}
        try:
            for x in self._yt_q()['items']:
                s_ = x.get('state')
                if s_ == 'wait' and (x.get('up') or x.get('sent')): s_ = 'up'           # 傳到一半（可續傳）的也算正在傳
                if s_ in rank and not x.get('held'):
                    sid = int(x['sid'])
                    if rank[s_] > rank.get(m.get(sid), 0): m[sid] = s_
        except Exception: pass
        self.__dict__['_ypp_c'] = (time.time(), m); return m

    def _yt_out_after(self, add, drop):
        """傳完 YouTube 之後要「轉出（冷儲存）」而不是移到暫放的場次（_DB_SSD\\yt_then_out.json）."""
        p = self._yt_path('yt_then_out.json'); app = QApplication.instance()
        lk = getattr(app, '_tlm_yoa_lk', None) if app is not None else None
        if lk is None:
            lk = threading.Lock()
            try: app._tlm_yoa_lk = lk
            except Exception: pass
        with lk:
            try: S = set(int(x) for x in json.loads(p.read_text(encoding='utf-8')) or [])
            except Exception: S = set()
            if add or drop:
                S |= set(int(x) for x in add or []); S -= set(int(x) for x in drop or [])
                try:
                    T_ = self._yt_state().setdefault('oa_try', {})
                    for x in add or []: T_.pop(int(x), None)
                except Exception: pass
                try:
                    p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp'); tp.write_text(json.dumps(sorted(S)), encoding='utf-8'); os.replace(tp, p)
                except Exception: pass
            return S

    def _yt_out_after_tick(self):
        """TK_V0.8.34.006 傳完 YouTube（處理好）的場次，照你之前按的「轉出」搬到 TIKTOK LIVE OUTPUT. 不管「自動刪除」有沒有開都會做；每 5 分鐘一次.
        轉不成的（等級改了、一直截不到圖…）試 3 次就從清單拿掉並記一筆，不會卡住其他場次."""
        OA = self._yt_out_after()
        if not OA: return
        try:
            done_ = OA & set(self._lv_out_sids())
            if done_: self._yt_out_after(drop=done_); OA -= done_
            nt = self._snote_all(); gone = []
            if not nt: return                                                   # 保存等級讀不到（暫時打不開）：這次什麼都不動
            T = self._yt_state().setdefault('oa_try', {})
            for x in done_: T.pop(x, None)
            for x in list(OA):
                n_ = nt.get(str(x))
                if not (isinstance(n_, dict) and n_.get('lv') is not None and int(n_['lv']) > 0): gone.append(x)   # 等級改了：不轉了
            for x in gone: T.pop(x, None)
            if gone: self._yt_out_after(drop=gone); OA -= set(gone); self._yt_note(f'{len(gone)} 場原本要「傳完 YouTube 再轉出」，但等級已經不是 +1／+2：不轉了')
            ready = set(self._yt_ready_sids(include_restored=True)); oa_ = sorted(x for x in OA if x in ready)
            if not oa_ or self._lv_state().get('running') or self._purge_state().get('running'): return
            for x in oa_: T[x] = T.get(x, 0) + 1
            bad = [x for x in oa_ if T[x] > 3]
            for x in bad: T.pop(x, None)
            if bad:
                self._yt_out_after(drop=bad); oa_ = [x for x in oa_ if x not in bad]
                self._yt_note(f"{len(bad)} 場「傳完 YouTube 再轉出」試了 3 次都沒轉成（#{', #'.join(f'{x:05d}' for x in bad[:5])}），拿掉了；要轉請到整理 MP4 再按一次")
            if not oa_: return
            r_ = self._lv_export(oa_, after_yt=True)
            self._yt_note(f"{len(oa_)} 場傳完 YouTube：照你之前按的「轉出」，開始搬到 TIKTOK LIVE OUTPUT" if r_.get('ok') else f"傳完 YouTube 要轉出的 {len(oa_)} 場這次沒轉成：{r_.get('message', '')}（5 分鐘後再試）")
        except Exception: pass

    def _yt_back(self, sid):
        """TK_V0.9.39 YouTube 排隊的這場「退回分類」：還沒開始傳的拿掉（標 skip），回傳這場現在的保存等級（讓網頁跳到那一頁重新分）.
        之後再把這場設成 +2 會自動放回排隊."""
        sid = int(sid or 0)
        if not sid: return {'ok': False, 'message': '沒有場次'}
        n = self._yt_drop_wait([sid], '退回分類（你按的；再設成 +2 會自動回來排隊）')
        lv = (self._snote_get(sid) or {}).get('lv')
        return {'ok': True, 'n': n, 'lv': lv, 'message': (f'#{sid:05d} 已從 YouTube 排隊拿掉' if n else f'#{sid:05d} 已經開始上傳或不在排隊裡，沒有拿掉')}

    def _yt_pri(self, sid, on):
        """TK_V1.0.10 指定「下一個傳這場」（可以按好幾場，照按的先後；再按一次取消）."""
        st = self._yt_state(); n = 0; sid = int(sid or 0)
        with st['lock']:
            q = self._yt_q()
            for x in q['items']:
                if int(x['sid']) == sid and x.get('state') == 'wait':
                    if on: x['pri'] = time.time()
                    else: x.pop('pri', None)
                    n += 1
            if n: self._yt_save('yt_queue.json', q)
        if not n: return {'ok': False, 'message': '這場不在排隊中（可能已經在傳或傳好了）'}
        return {'ok': True, 'n': n, 'message': (f'⏫ #{sid:05d} 會是下一批傳的（傳完這部就換它）' if on else f'#{sid:05d} 取消插隊，照原本順序')}

    def _yt_unskip_back(self, sid):
        """TK_V0.9.39 退回分類的那場又設成 +2：放回排隊."""
        st = self._yt_state(); n = 0
        with st['lock']:
            q = self._yt_q()
            for x in q['items']:
                if int(x['sid']) == int(sid) and x.get('state') == 'skip' and str(x.get('err') or '').startswith('退回分類'): x['state'] = 'wait'; x.pop('err', None); n += 1
            if n: self._yt_save('yt_queue.json', q)
        if n: self.__dict__.pop('_ypp_c', None)
        return n

    def _yt_drop_wait(self, sids, why):
        """排隊還沒開始傳的拿掉（標 skip）；回傳拿掉幾個."""
        st = self._yt_state(); n = 0; S = {int(x) for x in sids}
        with st['lock']:
            q = self._yt_q()
            for x in q['items']:
                if int(x['sid']) in S and x.get('state') == 'wait' and not x.get('sent') and not x.get('up'): x['state'] = 'skip'; x['err'] = why; n += 1
            if n: self._yt_save('yt_queue.json', q)
        self.__dict__.pop('_ypp_c', None); return n

    def _yt_auto_delete(self):
        if not self.cfg('yt.auto_delete'): return
        if self.cfg('ret.on'): _side_module('keeplist').enable(self)              # V1.5.72 傳好就刪（只做一次；存不了就丟例外、這輪不刪）
        if self._yt_state().get('del_busy'): return                             # V0.7.42.035 上一批還在刪就不再開一批
        try:
            if time.time() - float(self._yt_state().get('hold_fail_t') or 0) < 6 * 3600: return     # V0.8.20 上次搬不過去：6 小時後再試
            fv = self._hlf_sids(); want = [x for x in self._yt_ready_sids(include_restored=False) if not fv.get(int(x))]   # 有 ⭐ 收藏的不算（不會每 5 分鐘一直重試）
            OA = self._yt_out_after()                                           # TK_V0.8.34.006 你要轉出的：交給 _yt_out_after_tick（不移到待確認刪除）
            want = [x for x in want if int(x) not in OA]
            try: OS_ = set(self._lv_out_sids()); want = [x for x in want if int(x) not in OS_]     # 已經轉出的：MP4 不在原地，不用再移到暫放
            except Exception: pass
            try:                                                                # TK_V1.0.97 等級設定「傳好原檔留著」（S、A-Dance…）的不移
                R_ = self._grade_rule_of(); U_ = self._sid_users(want)
                want = [x for x in want if not (R_.get(U_.get(int(x), '')) and R_[U_[int(x)]][2])]
            except Exception: pass
        except Exception: want = []
        if want and not self._lv_state().get('running') and not self._purge_state().get('running'): self._yt_delete_ready(want)

    def _yt_linkmap(self):
        """{sid: [(L0, url), ...]}（已經在 YouTube 處理好的）；30 秒快取."""
        c = self.__dict__.setdefault('_yt_lm', {'t': 0, 'm': {}})
        if time.time() - c['t'] < 30: return c['m']
        m = {}; g = {}
        for x in self._yt_q()['items']:
            if x.get('url') and not x.get('pfx'):
                m.setdefault(int(x['sid']), []).append((float(x.get('L0') if x.get('L0') is not None else 0.0), x['url'], int(x.get('k') or 1)))
                if x.get('rg'): g[x['url']] = x['rg']
        for v in m.values(): v.sort(key=lambda y: (y[0], y[2]))
        c.update(t=time.time(), m=m, g=g); return m

    def _yt_at(self, sid, live_sec):
        """開播第 live_sec 秒在 YouTube 上的網址（找開始時間在它之前、最晚的那一部，加 ?t=秒）."""
        L = self._yt_linkmap().get(int(sid)) or []
        if not L: return ''
        t, pick = _side_module('vecs').ytpos(self, L, live_sec); t = int(t)     # V1.6.33 中途斷線接成一支的：照它落在哪一段算（以前前面幾段會歪掉斷線的那些秒數）
        try: t = _side_module('ytcut').adj(self, pick[1], t)                    # V1.5.54 ✂ 這部在 YouTube 上被剪過 → 扣掉前面剪掉的秒數
        except Exception: pass
        return pick[1] + ('?t=' + str(t) if t else '')

    def _yt_retry(self):
        st = self._yt_state(); n = 0
        with st['lock']:
            q = self._yt_q()
            for x in q['items']:
                if x.get('state') == 'fail' and Path(x.get('path', '')).exists():
                    x['state'] = 'wait'; x['retry_t'] = 0; n += 1
                    for k in ('err', 'up', 'vid', 'url', 'tries', 'rtries', 'retry_in', 'long', 'yt_status', 'nf_n', 'nf_t'): x.pop(k, None)   # V1.2.65 你按重試：「傳完找不到」重新算
                    x['sent'] = 0                                               # V0.8.21 重試＝從頭傳
            self._yt_save('yt_queue.json', q)
        st['long_t'] = 0                                                        # 順便重新問一次帳號能不能傳長影片
        if str(st.get('pause_why') or '').startswith('⏸'): st['pause_until'] = 0; st['pause_why'] = ''; st['fail_run'] = 0   # TK_V0.8.97 你按了重試：失敗後的暫停解開
        try:
            with st['lock']: q6 = self._yt_q(); q6.pop('pause_until', None); q6.pop('pause_why', None); self._yt_save('yt_queue.json', q6)
        except Exception: pass
        return {'ok': True, 'message': f'{n} 個重新排隊（從頭傳）'}

    def _yt_auth_info(self):
        """TK_V0.9.86 開頁面就要知道的授權狀態（很輕：讀一個小檔）."""
        tok = self._yt_json('yt_token.json', {}); st = self._yt_state(); dv = st.get('dev') or {}
        left = round(7 - (time.time() - float(tok['t'])) / 86400, 2) if tok.get('t') else None
        return {'ok': True, 'linked': bool(tok.get('refresh')), 'left': left, 'bad': st.get('auth_bad') or '', 'email': tok.get('email', ''), 'want': self._yt_want(),
                'need': bool(tok.get('refresh')) and bool(st.get('auth_bad')),
                'dev': {'user_code': dv.get('user_code'), 'url': dv.get('url'), 'msg': dv.get('msg'), 'exp': dv.get('exp')} if dv else None}

    def _yt_auth_remind(self):
        """TK_V0.9.84 V1.6.05 使用者 12/26：「過期才提醒」（他要故意放到過期，看還要不要 7 天續一次）→ 真的被 Google 拒絕才提醒，每 6 小時一次."""
        if time.time() - self.__dict__.get('_yt_ar_t', 0) < 6 * 3600: return
        tok = self._yt_json('yt_token.json', {}); st = self._yt_state()
        if not tok.get('refresh'): return
        if not st.get('auth_bad'): return
        self._yt_ar_t = time.time()
        msg = 'YouTube 授權過期了，上傳停住'
        try: self._anom('yt_auth', 'warn', '🔑 ' + msg, '到「工具 → YouTube 上傳」按「🔗 續授權」，手機打開 google.com/device 輸入代碼、按允許（約 1 分鐘）', 'Google「測試中」的應用程式授權約 7 天要續一次')
        except Exception: pass
        try: self._yt_note('🔑 ' + msg + '：按「🔗 續授權」')
        except Exception: pass

    def _yt_hours_ok(self, now):
        """TK_V1.0.41 只在這個時段開始上傳新的一部（正在傳的照傳完，不會中途斷）. 回傳 (可以, 說明)."""
        try: v = str(self.cfg('yt.hours') or 'all')
        except Exception: v = 'all'
        if v == 'all' or '-' not in v: return True, ''
        try: a_, b_ = (int(x) for x in v.split('-', 1))
        except Exception: return True, ''
        h = (now or datetime.now()).hour
        ok = (a_ <= h < b_) if a_ < b_ else (h >= a_ or h < b_)
        return ok, ('' if ok else f'只在 {a_}:00～{b_}:00 上傳（設定 → 自動化 → YouTube 上傳時段），{a_}:00 開始')

    def _yt_tick(self):
        try: _side_module('oldrun').kick(self)                                  # V1.5.87 📦 舊帳號那一場做到一半（更新、重開）→ 接著做
        except Exception: pass
        try:
            if not self._hlp_role() and time.time() - float(self.__dict__.get('_md_tk') or 0) > 55: self.__dict__['_md_tk'] = time.time(); _side_module('mondays').tick(self, [u for u in list(getattr(self, 'streamer_names', None) or {}) if not str(u).startswith('h_')])      # V1.6.13 🗓 監控天數：名單有變就記. V1.6.14 這條線不是畫面執行緒，不能去讀畫面上的清單 → 用名字表（H 級的不算）
        except Exception: pass
        try: self._yt_auth_remind()
        except Exception: pass
        if not self.__dict__.get('_yt_refind_done'):                            # TK_V0.9.83 開程式／熱更新後一次：把誤標「檔案不見了」的找回來
            self._yt_refind_done = True; threading.Thread(target=self._yt_refind_gone, name='TikLiveYTRefind', daemon=True).start()
        if not self.cfg('yt.on'): return                                        # V0.8.21 只看「開始自動上傳」：你按了就跑（不再被「⏸ 今天新增功能的自動背景工作」擋住）
        st = self._yt_state()
        with st['lock']:
            if st.get('running') and st.get('owner') is self: return
            gen = object(); st['gen'] = gen; st['running'] = True; st['owner'] = self
        threading.Thread(target=self._yt_boss, args=(gen,), name='TikLiveYT', daemon=True).start()

    def _yt_hdd_view(self, st):
        """V0.8.20 上傳頁的「硬碟 ↔ 網路」：硬碟多忙、有沒有在搬檔、現在實際上傳多快（全部上傳流量也列出來）、為什麼."""
        h = dict(st.get('hdd') or {}); cur = st.get('cur')
        if not cur or time.time() - float(h.get('t') or 0) > 30:               # 沒在傳：照下一個要傳的檔看一下現在的狀況
            nxt = next((x for x in self._yt_q()['items'] if x.get('state') in ('wait', 'up')), None)
            if nxt:
                f_, why_, inf_ = self._yt_hdd_gate(nxt.get('path') or ''); h = dict(inf_, f=f_, why=why_)
        try: mb = float(self.cfg('yt.mbps'))
        except Exception: mb = 20.0
        f_ = float(h.get('f') if h.get('f') is not None else 1.0)
        h['set'] = mb; h['eff'] = (0.0 if f_ <= 0 else (mb * f_ if mb > 0 else (None if f_ >= 1 else 200 * f_)))
        h['tx'] = round(float(getattr(self, '_net_tx_rate', 0.0) or 0) * 8 / 1e6, 1); h['up'] = round(float(st.get('speed') or 0) * 8 / 1e6, 1) if cur else 0.0
        h['active'] = bool(cur)
        return h

    def _yt_fail_back(self):
        """TK_V0.9.36 以前標「失敗」的（不是太長被拒、不是重複）全部放回排隊，留下失敗訊息；只做一次."""
        st = self._yt_state(); n = 0
        with st['lock']:
            q = self._yt_q()
            if q.get('fb936'): return 0
            for x in q['items']:
                if x.get('state') == 'fail' and not x.get('long') and '重複' not in str(x.get('err') or ''):
                    x['state'] = 'wait'; x['tries'] = 0; x['nfail'] = int(x.get('nfail') or 0) + 1; x['err'] = '上次失敗：' + str(x.get('err') or '')
                    for k in ('up', 'vid', 'url', 'yt_status', 'up_t', 'done_t', 'retry_t', 'retry_in', 'rtries'): x.pop(k, None)
                    x['sent'] = 0; n += 1
            q['fb936'] = 1; self._yt_save('yt_queue.json', q)
        if n:
            try: self._wd_log(f'YouTube：以前標失敗的 {n} 部放回排隊（失敗訊息留著）')
            except Exception: pass
        return n

    def _yt_daily(self):
        """TK_V0.9.36 實際上傳完成的部數（照 LOG\\update_log.txt 的「上傳完成」＋排隊檔的完成時間，同一場同一分鐘算一次）：
        最近 14 天每天幾部、滾動 24 小時最多幾部、現在 24 小時內幾部. 檔案沒變就用上次算的."""
        c = self.__dict__.get('_ytd_c')
        if c and time.time() - c[1] < 20: return c[2]                           # V1.1.06 20 秒內直接用上次的（網頁每 4 秒問一次）
        ev = dict(self._ytd_scan())                                             # V1.1.06 只讀 LOG 新加的部分（第一次整份在背景讀）
        key = None
        try:
            for x in self._yt_q()['items']:
                t = float(x.get('done_t') or 0)
                if t and not any((int(x['sid']), datetime.fromtimestamp(t + k_).strftime('%Y-%m-%d %H:%M')) in ev for k_ in (-60, 0, 60)): ev[(int(x['sid']), datetime.fromtimestamp(t).strftime('%Y-%m-%d %H:%M'))] = t      # V1.6.05 紀錄檔和排隊檔差幾秒、剛好跨過一分鐘 → 同一部被算兩次
        except Exception: pass
        T = sorted(ev.values()); now = time.time(); days = Counter(datetime.fromtimestamp(t).strftime('%Y-%m-%d') for t in T)
        mx = 0; mx_t = None; j = 0
        for i, t in enumerate(T):                                               # 滾動 24 小時最多幾部
            while T[j] < t - 86400: j += 1
            if i - j + 1 > mx: mx = i - j + 1; mx_t = t
        d14 = [((datetime.now() - timedelta(days=k)).strftime('%Y-%m-%d')) for k in range(13, -1, -1)]
        bd = max(days.items(), key=lambda kv: kv[1]) if days else None
        r = {'days': [[d[5:].replace('-', '/'), days.get(d, 0)] for d in d14], 'total': len(T), 'n24': sum(1 for t in T if now - t < 86400),
             'max24': mx, 'max24_t': datetime.fromtimestamp(mx_t).strftime('%m/%d %H:%M') if mx_t else '', 'best_day': [bd[0][5:].replace('-', '/'), bd[1]] if bd else None,
             'first': datetime.fromtimestamp(T[0]).strftime('%m/%d') if T else ''}
        self.__dict__['_ytd_c'] = (key, time.time(), r); self.__dict__['_ytd_T'] = (time.time(), T); return r

    def _ytd_scan(self):
        """V1.1.06 LOG\\update_log.txt 的「上傳完成」：記住讀到哪裡，之後只讀新加的；檔案變小（瘦身／換新）就重讀。
        還沒讀過 → 背景開一條線讀整份，這次先回已經有的（不卡網頁、不卡上傳）. 回 {(sid, 'YYYY-MM-DD HH:MM'): t}."""
        S = self.__dict__.setdefault('_ytd_s', {'pos': 0, 'ev': {}, 'busy': False, 'ready': False, 'lock': threading.Lock()})
        p = LOG_DIR / 'update_log.txt'
        def scan_():
            if not S['lock'].acquire(blocking=False): return
            try:
                try: size = p.stat().st_size
                except Exception: return
                if size < S['pos']: S['pos'] = 0; S['ev'] = {}
                if size == S['pos']: S['ready'] = True; return
                pat = re.compile(r'^\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}):\d{2}\] YouTube：#(\d+) .*上傳完成')
                ev = dict(S['ev']); pos = S['pos']; key_ = '上傳完成'.encode('utf-8')
                with open(p, 'rb') as fh:
                    fh.seek(pos)
                    while True:
                        blk = fh.read(4 << 20)
                        if not blk: break
                        cut = blk.rfind(b'\n')
                        if cut < 0:
                            if len(blk) < (4 << 20): break                      # 最後一行還沒寫完：下次再讀
                            pos += len(blk); continue
                        if cut + 1 < len(blk): fh.seek(pos + cut + 1)
                        part = blk[:cut + 1]; pos += cut + 1
                        if key_ not in part: continue
                        for ln in part.split(b'\n'):
                            if key_ not in ln: continue
                            m = pat.match(ln.decode('utf-8', 'replace'))
                            if m:
                                try: ev[(int(m.group(2)), m.group(1))] = datetime.strptime(m.group(1), '%Y-%m-%d %H:%M').timestamp()
                                except Exception: pass
                        time.sleep(0.005)                                       # 讓一下，不搶 CPU／硬碟
                S['ev'] = ev; S['pos'] = pos; S['ready'] = True
            except Exception: pass
            finally:
                S['busy'] = False; S['lock'].release()
        if not S['ready'] or threading.current_thread() is threading.main_thread():
            if not S['busy']:
                S['busy'] = True; threading.Thread(target=scan_, name='TikLiveYtLogScan', daemon=True).start()
        else: scan_()                                                           # 讀過了：只讀新加的幾行
        return S['ev']

    def _yt_w24(self):
        """V1.1.05 YouTube 每 24 小時上限（照「上傳完成」的時間滾動算）：
        最近 24 小時完成了 n 部；n < 上限就可以傳；滿了 → 這 24 小時裡最早完成的那部再過 24 小時，就可以傳下一部
        （例：第 1 部 02:20 傳完，第 101 部就是隔天 02:20 以後）。回 {'n','cap','next','ok'}."""
        now = time.time(); cap = int(self.cfg('yt.daily') or 100)
        c = self.__dict__.get('_ytd_T')
        if not c or now - c[0] > 120:
            try: self._yt_daily()
            except Exception: pass
            c = self.__dict__.get('_ytd_T') or (now, [])
        T = list(c[1]); seen = {(round(t / 60)) for t in T}
        try:
            for x in self._yt_q().get('items') or []:                           # 剛傳好、紀錄還沒算進去的
                t = float(x.get('done_t') or 0)
                if t > c[0] - 600 and round(t / 60) not in seen: T.append(t); seen.add(round(t / 60))
        except Exception: pass
        L = sorted(t for t in T if now - t < 86400); n = len(L)
        nxt = (L[n - cap] + 86400) if n >= cap else None
        cap_t = (L[max(0, n - cap)] + 86400) if n else None                     # 第 cap+1 部最早幾點可以傳（這 24 小時裡最早傳完那部 + 24 小時）
        rdy = bool((self.__dict__.get('_ytd_s') or {}).get('ready'))           # V1.1.06 LOG 還沒讀完：先不傳（不然會少算、傳超過）
        return {'n': n, 'cap': cap, 'next': nxt, 'ok': (nxt is None or nxt <= now) and rdy, 'ready': rdy, 'first': L[max(0, n - cap)] if n else None, 'cap_t': cap_t}

    def _yt_info(self):
        try: self._yt_fail_back()                                               # TK_V0.9.36 只做一次（做過就直接回）
        except Exception: pass
        st = self._yt_state(); tok = self._yt_json('yt_token.json', {}); cl = self._yt_json('yt_client.json', {}); q = self._yt_q(); nm = getattr(self, 'streamer_names', {}) or {}
        its = q['items']; dv = st.get('dev') or {}
        names = {}
        SH_ = sorted([x for x in its if not (x.get('state') == 'skip' and str(x.get('err') or '').startswith('退回分類'))], key=self._yt_disp_key()); PO_ = {id(x): i_ for i_, x in enumerate([x for x in SH_ if x.get('state') == 'wait'])}
        OD_ = [x for x in SH_ if int(x['sid']) >= 9500000][:60]; oi_ = {id(x) for x in OD_}; SH_ = OD_ + [x for x in SH_ if id(x) not in oi_][:200]      # V1.6.05 只列前 200 部 → 舊帳號的（排很後面）看不到（使用者 12/26 04:10）→ 一定列出來、寫前面還有幾部
        for (sid, u) in self._web_db(f"SELECT id, username FROM sessions WHERE id IN ({','.join(str(int(x['sid'])) for x in SH_) or '0'})"): names[int(sid)] = nm.get(u, u)
        cnt = Counter(x.get('state') for x in its)
        try: notes_ = self._snote_all() or {}
        except Exception: notes_ = {}
        return {'on': bool(self.cfg('yt.on')), 'client': bool(cl.get('id')), 'client_id': (cl.get('id', '')[:12] + '…') if cl.get('id') else '',
                'linked': bool(tok.get('refresh')), 'email': tok.get('email', ''), 'channel': tok.get('channel', ''), 'want': self._yt_want(),
                'auth_t': tok.get('t'), 'auth_left': round(7 - (time.time() - float(tok['t'])) / 86400, 2) if tok.get('t') else None, 'auth_bad': st.get('auth_bad') or '',
                'dev': {'user_code': dv.get('user_code'), 'url': dv.get('url'), 'msg': dv.get('msg'), 'exp': dv.get('exp')} if dv else None,
                'lim': 0, 'n24': self._yt_24h(q)[0], 'real': self._yt_daily(), 'eta': self._yt_eta(q), 'inflow': self._yt_inflow(q), 'w24': self._yt_w24_safe(),
                'long_ok': st.get('long_ok', True), 'long_s': st.get('long_s', ''),
                'msg': (st.get('msg', '') if st.get('running') or not self.cfg('yt.on') else '上傳程式啟動中…（幾秒內開始）'), 'cur': st.get('cur'), 'speed': round(float(st.get('speed') or 0) * 8 / 1e6, 1),
                'hdd': self._yt_hdd_view(st), 'today': int(q.get('n') or 0) if q.get('day') == datetime.now().strftime('%Y-%m-%d') else 0,
                'daily': int(self.cfg('yt.daily') or 50), 'order': str(self.cfg('yt.order') or 'big'), 'hold_new': float(self.cfg('yt.hold_new_days') or 0), 'hours': str(self.cfg('yt.hours') or 'all'), 'level': int(self.cfg('yt.level') or 2), 'auto_delete': bool(self.cfg('yt.auto_delete')), 'mbps': int(self.cfg('yt.mbps') if self.cfg('yt.mbps') is not None else 20),
                'cnt': dict(cnt), 'ready_sids': len(self._yt_ready_sids()), 'hold': self._yt_hold_info(), 'notes': list(reversed(st.get('notes') or []))[:8],
                'items': [{'sid': int(x['sid']), 'lb': self._sid_label(x['sid']), 'pos': PO_.get(id(x)), 'pri': 1 if x.get('pri') else 0, 'name': names.get(int(x['sid']), ''), 'file': x['name'], 'k': x.get('k'), 'n': x.get('n'), 'size': x.get('size'), 'sent': x.get('sent', 0), 'prep': (x.get('prep', '') if x.get('state') == 'wait' else (self._yt_prep_ok(x['sid'])[1] if x.get('state') == 'ready' else '')),
                           'state': x.get('state'), 'url': x.get('url', ''), 'err': x.get('err', ''), 'lv': (notes_.get(str(int(x['sid']))) or {}).get('lv')} for x in SH_]}   # TK_V0.9.41 退回分類的不列出來（資料留著：再設 +2 會自動回來）

    def _ytd_skip(self, sid, ok):
        """V1.5.33 傳好 YouTube 要移走、但截圖一直截不夠的場次：不要每 8 分鐘重試（12/23 有 6 場一下午重做 53 輪，還擋住精華）.
        失敗第 1 次隔 1 天、第 2 次 3 天、之後 30 天. sid＝記一次結果；不給＝回現在要跳過的 {sid}."""
        p = Path(PACKAGE_ROOT) / '_DB_SSD' / 'ytdel_skip.json'; D = self.__dict__.get('_ytds')
        if D is None:
            try: D = json.loads(p.read_text(encoding='utf-8'))
            except Exception: D = {}
            self.__dict__['_ytds'] = D = D if isinstance(D, dict) else {}
        if not D.get('_v'): D.clear(); D['_v'] = 1                              # V1.5.43 截不滿的規則改了（YouTube 有就照移）→ 以前記的重新來一次
        if sid is None: return {int(k) for k, v in D.items() if k != '_v' and time.time() < float((v or {}).get('u') or 0)}
        k = str(int(sid))
        if ok: gone = D.pop(k, None) is not None
        else: n = int((D.get(k) or {}).get('n') or 0) + 1; D[k] = {'n': n, 'u': round(time.time() + {1: 1, 2: 3}.get(n, 30) * 86400)}; gone = True
        if gone:
            try: tp = p.with_suffix('.tmp'); tp.write_text(json.dumps(D), encoding='utf-8'); os.replace(tp, p)
            except Exception: pass
