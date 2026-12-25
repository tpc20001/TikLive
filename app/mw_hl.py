"""V1.5.36 主程式瘦身：精選片段。
從 app.py 的 MainWindow 原封不動搬出來，第一次用到才載入（app.py 的 _lz）；全域變數用的是 app.py 的。
改這裡的函式內容可以直接改；要加參數，app.py 那一行也要一起改（預設值寫在 app.py）。
"""
from __future__ import annotations


class MainWindow:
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
        segs = sorted(segs, key=lambda x: x[0])
        pkr = []
        for i in range(nb):
            if ispk[i]:
                if pkr and pkr[-1][1] == i * B: pkr[-1][1] = (i + 1) * B
                else: pkr.append([i * B, (i + 1) * B])
        return {'v': 4, 'sid': sid, 't': time.time(), 'dur': round(mx), 'vis': vis is not None, 'segs': segs, 'nb': nb, 'fine': bool(vis2),
                'srt': bool(subs), 'nc': len(com), 'ng': len(gif), 'pk': pkr, 'spam': len(spam_u)}

    def _hl_tick(self):
        """每分鐘：等級合併、主播審核的大圖先在背景拼好（V1.5.98 舊的「精選」分析拿掉了，這兩件原本搭它的車，留著）."""
        self._lv_merge_once()
        try: self._vg_sheet_auto()                                              # TK_V0.8.93 連續分級的大圖先在背景拼好
        except Exception: pass

    def _hl_pref(self):
        """讀 hl_pref.json（給顯示用：讀不到就當沒有設定；V0.7.42.020 Windows 暫時打不開時重試幾次）."""
        p = Path(PACKAGE_ROOT) / '_DB_SSD' / 'hl_pref.json'
        for k_ in range(3):
            try: return json.loads(p.read_text(encoding='utf-8'))
            except FileNotFoundError: break
            except PermissionError: time.sleep(0.05)
            except Exception: break
        return {'u': {}, 'tag': {}}
