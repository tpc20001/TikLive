"""V1.5.36 主程式瘦身：主播報告、個人頁。
從 app.py 的 MainWindow 原封不動搬出來，第一次用到才載入（app.py 的 _lz）；全域變數用的是 app.py 的。
改這裡的函式內容可以直接改；要加參數，app.py 那一行也要一起改（預設值寫在 app.py）。
"""
from __future__ import annotations


class MainWindow:
    def _prof_build(self, days, force):
        c = self.__dict__.setdefault('_prof_c', {})
        if not force and c.get(days) and time.time() - c[days]['t'] < 1800: return c[days]['d']
        now = time.time(); day0 = datetime.fromtimestamp(now - days * 86400).strftime('%Y-%m-%d'); nm = getattr(self, 'streamer_names', {}) or {}
        rows = self._web_db('SELECT id, username, live_start_epoch, started_at, ended_at FROM sessions WHERE started_at >= ? ORDER BY id LIMIT 40000', (day0,))
        U = {}; vi = self._vb_index(); notes = self._snote_all(); KW_ = self._hl_kw()
        for sid, u, lse, st0, en0 in rows:
            try:
                t0 = float(lse) if lse else datetime.fromisoformat(str(st0)).timestamp(); t1 = datetime.fromisoformat(str(en0)).timestamp() if en0 else now
            except Exception: continue
            x = U.setdefault(str(u), {'lives': {}, 'sids': [], 'mp4': 0, 'lv': Counter(), 'pk': 0.0, 'vis_s': 0.0, 'hl': 0, 'hl_s': 0.0, 'tl': {}, 'hn': Counter()})
            k = int(t0 // 120); x['sids'].append(int(sid))
            if int(sid) < 9000000: L = x['lives'].setdefault(k, [t0, t1]); L[1] = max(L[1], t1)      # V1.6.66 ⚖ 場數、平均時長只看監控到的
            for p in vi.get(int(sid)) or []:
                try: x['mp4'] += p.stat().st_size
                except Exception: pass
            n_ = notes.get(str(int(sid)))
            if isinstance(n_, dict) and n_.get('lv') is not None:
                try: x['lv'][int(n_['lv'])] += 1
                except Exception: pass
            h = self._hl_light(sid)
            if h:
                dur = float(h.get('dur') or 0); x['hl'] += len(h.get('segs') or []); x['hl_s'] += dur
                x['tl'].setdefault(k, set()).update(t for sg in h.get('segs') or [] if sg and len(sg) > 3 for t in (sg[3] or []) if t in KW_); x['hn'][k] += len(h.get('segs') or [])   # V0.7.42.031 這一場有哪些精彩類型
                if h.get('vis'): x['vis_s'] += dur; x['pk'] += sum(b - a for a, b in (h.get('pk') or []))
        try: rv = {r['u']: r for r in (self._rec_review(days).get('rows') or [])}
        except Exception: rv = {}
        G = _cg(); P = G.get('smart_p') or {}; nov = set(getattr(self, 'novideo_streamers', set()) or set()); pri = set(getattr(self, 'priority_streamers', set()) or set())
        out = []; EB = self._edit_by_user(); KEEP_ = float(self.cfg('prof.edit_keep_pct') or 10)
        try: GR_ = self._rv_grades() or {}
        except Exception: GR_ = {}
        for u in self._roster_ids():
            x = U.get(u) or {'lives': {}, 'mp4': 0, 'lv': Counter(), 'pk': 0.0, 'vis_s': 0.0, 'hl': 0, 'hl_s': 0.0, 'tl': {}, 'hn': Counter()}
            hla = len(x['tl']); tgc = Counter(t for ts in x['tl'].values() for t in ts)   # V0.7.42.031 分析好的場次裡，每一類出現在幾成的場次
            lives = list(x['lives'].values()); n = len(lives); tot = sum(max(0, b - a) for a, b in lives)
            dy = (P.get(u) or {}).get('dy') or [0] * 24; top = sorted(range(24), key=lambda h: -dy[h])[:3] if sum(dy) else []
            hrs = sorted(h for h in top if dy[h] > 0)
            lvn = sum(x['lv'].values()); drop = (x['lv'][-2] + x['lv'][-1]) / lvn if lvn else 0.0; keep = (x['lv'][2] + x['lv'][1]) / lvn if lvn else 0.0
            pk = x['pk'] / x['vis_s'] if x['vis_s'] > 600 else None
            r = rv.get(u) or {}; gbw = x['mp4'] / 1e9 / max(1.0, days / 7.0)
            sug = []; ed = EB.get(u) or {}; isS = (GR_.get(u) or {}).get('g') == 'S'
            etot = max(int(ed.get('tot') or 0), int(ed.get('n') or 0), 1); epct = round(100.0 * int(ed.get('n') or 0) / etot, 1) if ed.get('n') else 0.0
            eprot = bool(ed.get('n')) and epct >= KEEP_                         # TK_V0.8.34 剪輯比例夠高才算「你喜歡」；剪過但很少（100 場剪 2 分鐘）照樣列出
            enote = f"（✂ 剪過 {ed['n']}／{etot} 場、約 {max(1, round(float(ed.get('sec') or 0) / 60))} 分鐘，佔 {epct:g}%）" if ed.get('n') else ''
            alt_ = [{'k': 'f', 'act': '標 F（之後刪除）'}] if (GR_.get(u) or {}).get('g') != 'F' else []
            if isS: pass                                                        # TK_V0.8.34 S 級永遠不建議只錄聲音／刪除
            elif u not in nov and pk is not None and pk >= 0.5 and x['vis_s'] >= 3 * 3600: sug.append({'k': 'nv', 'why': f'一直 PK（PK 佔 {round(pk * 100)}%）' + enote, 'act': '改成只錄聲音', 'save': round(gbw, 1), 'alt': alt_})   # PK：剪過也照樣提醒
            elif u not in nov and lvn >= 5 and drop >= 0.7 and not eprot: sug.append({'k': 'nv', 'why': f'你標「可丟」{round(drop * 100)}%' + enote, 'act': '改成只錄聲音', 'save': round(gbw, 1), 'alt': alt_})
            if u not in pri and r.get('n', 0) >= 3 and r.get('cov', 100) < 80 and r.get('late_med', 0) >= 5 and keep >= 0.3: sug.append({'k': 'pri', 'why': f"常常晚連上（只錄到 {r.get('cov')}%、晚 {r.get('late_med')} 分）", 'act': '設成重點'})
            try: nx_t, nx_p = self._smart_next(P[u], now) if u in P else (None, 0)
            except Exception: nx_t, nx_p = None, 0
            out.append({'u': u, 'name': nm.get(u, u), 'n': n, 'avg': round(tot / n) if n else 0, 'hours': hrs, 'dy': dy, 'next': nx_t, 'next_p': nx_p, 'pt': (P.get(u) or {}).get('pt') or None, 'pk': round(pk * 100) if pk is not None else None,
                        'hl_h': round(x['hl'] / (x['hl_s'] / 3600), 1) if x['hl_s'] > 1800 else None, 'lv': {str(k): v for k, v in x['lv'].items()}, 'lvn': lvn,
                        'tg': {t: round(c_ / hla * 100) for t, c_ in tgc.most_common()} if hla else {}, 'hla': hla, 'hl_l': round(sum(x['hn'].values()) / hla, 1) if hla else None,
                        'cov': r.get('cov'), 'late': r.get('late_med'), 'gbw': round(gbw, 1), 'nv': u in nov, 'pri': u in pri, 'sug': sug, 'ed': int(ed.get('n') or 0), 'edp': int(ed.get('p') or 0), 'edt': etot if ed.get('n') else 0, 'edpct': epct, 'edmin': round(float(ed.get('sec') or 0) / 60), 'edkeep': eprot, 'gS': isS})
        out.sort(key=lambda z: (-len(z['sug']), -(z['sug'][0].get('save', 0) if z['sug'] else 0), -z['n']))
        d = {'ok': True, 'days': days, 'rows': out, 'lab': {k: [v[0], v[1]] for k, v in KW_.items()}, 'n_sug': sum(1 for z in out if z['sug']), 'save': round(sum(s.get('save', 0) for z in out for s in z['sug']), 1), 't': now}
        c[days] = {'t': now, 'd': d}; return d

    def _pup_db(self):
        c = self.__dict__.get('_pup_c')
        if c is not None: return c
        try: d = json.loads(self._pup_path().read_text(encoding='utf-8')); d = d if isinstance(d, dict) else {}
        except Exception: d = _json_rescue(self._pup_path()); d = d if isinstance(d, dict) else {}   # TK_V1.0.17
        d.setdefault('items', {}); d.setdefault('none', {}); d.setdefault('since', time.time() - 86400)   # 第一次用：從昨天開始算「新的直播」
        self._pup_c = d
        if not self._pup_path().exists(): self._pup_save()
        return d

    def _pup_save(self):
        with self._pup_lock():
            try:
                p = self._pup_path(); p.parent.mkdir(parents=True, exist_ok=True); t_ = p.with_suffix('.tmp')
                t_.write_text(json.dumps(self._pup_db(), ensure_ascii=False), encoding='utf-8'); os.replace(t_, p)
            except Exception: pass

    def _pup_space(self, dest):
        try:
            du = shutil.disk_usage(str(self._pup_dir(dest))); keep = max(20 * 1024 ** 3, min(60 * 1024 ** 3, du.total * 0.10))
            try: kg = float(self.ui_settings.value('pup_keep_gb', '') or 0)
            except Exception: kg = 0
            if kg > 0: keep = kg * 1024 ** 3                                     # 要留多少空間（設定 pup_keep_gb）
            return {'free': du.free, 'total': du.total, 'keep': int(keep), 'room': max(0, int(du.free - keep))}
        except Exception: return {'free': 0, 'total': 0, 'keep': 0, 'room': 0}

    def _pup_users(self):
        """要問的主播：設定 pup_users（帳號，逗號分開）；沒設＝主播清單編號 1、2、3."""
        v = str(self.ui_settings.value('pup_users', '') or '').strip()
        if v: return [x.strip().lstrip('@') for x in v.split(',') if x.strip()]
        try: return [r[0] for r in sorted((r for r in self._phr_users() if r[4]), key=lambda r: r[4])[:3]]
        except Exception: return []

    def _pup_guess(self, lm, dur, u):
        """TK_V1.0.08 上傳前猜「應該是哪一場」：手機檔案最後修改時間（錄完）− 長度＝開始；找編號 1～3（或你選的那位）在這段時間有直播紀錄的場次。只讀資料庫."""
        try:
            lm = float(lm or 0); dur = float(dur or 0)
            if lm > 1e11: lm /= 1000.0
            if not (1.4e9 < lm < time.time() + 86400) or dur <= 0: return {'ok': False}
            a, b = lm - dur, lm; U = [str(u).lstrip('@')] if u else self._pup_users()
            if not U: return {'ok': True, 'start': a, 'end': b, 'hits': []}
            rows = self._web_db('SELECT id, username, streamer_name, live_start_epoch, ended_at FROM sessions WHERE id<? AND live_start_epoch IS NOT NULL AND live_start_epoch<? AND live_start_epoch>? AND username COLLATE NOCASE IN (' + ','.join('?' * len(U)) + ')',
                                (self.PHONE_SID_BASE, b + 600, a - 2 * 86400, *U)) or []
            hits = []
            for sid, un, nm, ls, ea in rows:
                try: e_ = datetime.fromisoformat(str(ea)).timestamp() if ea else time.time()
                except Exception: e_ = float(ls) + 4 * 3600
                ov = min(b, e_ + 600) - max(a, float(ls) - 600)
                if ov <= 0: continue
                hits.append({'sid': int(sid), 'u': un, 'nick': nm or self.streamer_names.get(un, un), 'ls': float(ls), 'le': e_, 'pct': round(min(1.0, ov / max(1.0, dur)) * 100)})
            hits.sort(key=lambda h: -h['pct'])
            return {'ok': True, 'start': a, 'end': b, 'hits': hits[:3]}
        except Exception as ex:
            return {'ok': False, 'message': str(ex)}

    def _pup_sessions(self, days):
        """這幾位最近下播的場次＋已經有幾段手機錄屏."""
        U = self._pup_users(); D = self._pup_db()
        if not U: return []
        since = max(float(D.get('since') or 0), time.time() - days * 86400)
        d0 = datetime.fromtimestamp(since - 86400).astimezone().isoformat(timespec='seconds')
        rows = self._web_db(f"SELECT id,username,live_start_epoch,started_at,ended_at FROM sessions WHERE id<? AND ended_at IS NOT NULL AND started_at>=? AND lower(username) IN ({','.join('?' * len(U))}) ORDER BY id DESC",
                            (self.PHONE_SID_BASE, d0, *[u.lower() for u in U])) or []
        n_ph = Counter(int(x.get('sid') or 0) for x in self._phr_db()['items'].values() if x.get('st') == 'ok')
        out = []
        for sid, u, le, sa, en in rows:
            try: st = float(le) if le else datetime.fromisoformat(str(sa)).timestamp(); et = datetime.fromisoformat(str(en)).timestamp()
            except Exception: continue
            if et < since: continue
            out.append({'sid': int(sid), 'u': str(u), 'nick': self.streamer_names.get(u, u), 'start': st, 'end': et, 'dur': max(0, et - st), 'n': n_ph.get(int(sid), 0), 'none': str(sid) in D['none']})
        return out

    def _pup_none(self, sids):
        D = self._pup_db(); now = int(time.time())
        for s_ in sids: D['none'][str(int(s_))] = now
        for k in [k for k, t in D['none'].items() if now - int(t) > 60 * 86400]: D['none'].pop(k, None)
        self._pup_save(); return {'ok': True, 'message': f'{len(sids)} 場記成「沒錄」，不會再問'}

    def _pup_info(self):
        D = self._pup_db(); now = time.time(); L = []
        for it in sorted(D['items'].values(), key=lambda x: -(x.get('t') or 0)):
            if it.get('done') and now - float(it['done']) > 3 * 86400: continue
            g = self._pup_got(it); ph = self._phr_db()['items'].get(str(it.get('iid') or '')) or {}
            L.append({k: it.get(k) for k in ('id', 'name', 'size', 'dest', 'u', 't', 'done', 'iid')} | {'got': g, 'stale': (not it.get('done')) and now - float(it.get('tl') or 0) > 20,
                      'st': ph.get('st'), 'msg': ph.get('msg'), 'psid': ph.get('psid'), 'sid': ph.get('sid'), 'iid': str(it.get('iid') or ''), 'unal': self._phr_unal(ph)})
        return {'ok': True, 'items': L[:300], 'ssd': self._pup_space('ssd'), 'hdd': self._pup_space('hdd'), 'sessions': self._pup_sessions(7), 'users': self._pup_ask()['users']}

    def _pup_plan(self, files):
        """選好檔案先問一次：哪些傳過了（同名同大小）、哪些傳到一半可以接著、C 槽夠不夠."""
        known = self._phr_known(); D = self._pup_db(); out = []; need = 0; fixed = 0
        for f in files:
            nm = str(f.get('name') or ''); sz = int(f.get('size') or 0); key = (nm.lower(), sz)
            if f.get('lm') and key in known:                                   # TK_V0.9.97 傳過的再選一次：順便補上正確的錄影時間
                try: fixed += 1 if self._phr_fix_time(nm, sz, f.get('lm')) else 0
                except Exception: pass
            part = next((x for x in D['items'].values() if not x.get('done') and (str(x['name']).lower(), int(x['size'])) == key), None)
            done = key in known or any(x.get('done') and (str(x['name']).lower(), int(x['size'])) == key for x in D['items'].values())
            g = self._pup_got(part) if part else 0
            if not done: need += sz - g
            out.append({'name': nm, 'size': sz, 'dup': bool(done), 'id': part['id'] if part else '', 'got': g, 'dest': part.get('dest') if part else ''})
        sp = self._pup_space('ssd')
        return {'ok': True, 'files': out, 'need': need, 'ssd': sp, 'hdd': self._pup_space('hdd'), 'tight': need > sp['room'], 'fixed': fixed}

    def _pup_start(self, name, size, dest, u, over, lm):
        import hashlib
        name = Path(str(name)).name; size = int(size)
        if not name.lower().endswith(self.PHR_VIDEO_EXT) or size <= 0: return {'ok': False, 'message': '不是影片檔'}
        D = self._pup_db(); key = (name.lower(), size)
        with self._pup_lock():
            it = next((x for x in D['items'].values() if not x.get('done') and (str(x['name']).lower(), int(x['size'])) == key), None)
            if it is None:
                if not over and key in self._phr_known(): return {'ok': False, 'dup': True, 'message': '傳過了（同名同大小）'}
                dest = 'hdd' if dest == 'hdd' else 'ssd'
                sp = self._pup_space(dest)
                if size > sp['room']: return {'ok': False, 'space': True, 'message': f'{"C 槽" if dest == "ssd" else "影片庫硬碟"}空間不夠（剩 {sp["free"] / 1e9:.0f} GB，要留 {sp["keep"] / 1e9:.0f} GB）'}
                iid = hashlib.md5(f'{name.lower()}|{size}|{time.time()}'.encode()).hexdigest()[:12]
                d = self._pup_dir(dest)
                it = {'id': iid, 'name': name, 'size': size, 'dest': dest, 'u': str(u or '').lstrip('@'), 't': time.time(), 'tl': time.time(), 'over': bool(over), 'part': str(d / f'{iid}.part')}
                if lm: it['lm'] = float(lm) / (1000.0 if float(lm) > 1e11 else 1.0)   # TK_V0.9.97 手機上的檔案最後修改時間（錄完的時間）
                D['items'][iid] = it; self._pup_save()
            else:
                it['tl'] = time.time()
                if u: it['u'] = str(u).lstrip('@')
        return {'ok': True, 'id': it['id'], 'got': self._pup_got(it), 'dest': it['dest']}

    def _pup_chunk(self, iid, off, body):
        """背景執行緒：把一塊寫到 .part 的最後面（off 要等於現在的大小，不然回現在的大小讓手機對齊）；寫滿就收進手機錄屏."""
        it = self._pup_db()['items'].get(str(iid))
        if not it: return {'ok': False, 'gone': True, 'message': '找不到這筆上傳（被取消了？）'}
        if it.get('done'): return {'ok': True, 'got': int(it['size']), 'done': True}
        lk = self.__dict__.setdefault('_pup_wl', {}).setdefault(str(iid), threading.Lock())
        with lk:
            p = Path(it['part']); cur = p.stat().st_size if p.exists() else 0
            if int(off) != cur: return {'ok': True, 'got': cur, 'resync': True}
            if cur + len(body) > int(it['size']): return {'ok': False, 'message': '大小不對（傳多了）', 'got': cur}
            with open(p, 'ab') as f: f.write(body)
            cur += len(body); it['tl'] = time.time()
            if cur < int(it['size']): return {'ok': True, 'got': cur}
            return self._pup_finish(it)

    def _pup_finish(self, it):
        p = Path(it['part']); d = p.parent; nm = Path(it['name']); dst = d / nm.name; k = 2
        while dst.exists(): dst = d / f'{nm.stem} ({k}){nm.suffix}'; k += 1
        os.replace(str(p), str(dst))
        try:
            lm = float(it.get('lm') or 0)
            if 1.4e9 < lm < time.time() + 86400: os.utime(str(dst), (lm, lm))  # TK_V0.9.97 檔案時間＝手機上錄完的時間（不是上傳完的時間）→ 比對找得到那場
        except Exception: pass
        D = self._phr_db()
        if it.get('over'):                                                     # 你選「繼續上傳並覆蓋」：舊的紀錄拿掉，當新的處理
            for k_, x in list(D['items'].items()):
                if (str(x.get('orig') or '').lower(), int(x.get('size') or 0)) == (nm.name.lower(), int(it['size'])) and not x.get('psid'): D['items'].pop(k_, None)
        iid = self._phr_add(dst, nm.name, int(it['size']), src='📱 手機上傳')
        if iid and it.get('lm'):
            try: D['items'][iid]['lm'] = float(it['lm']); self._phr_save()
            except Exception: pass
        if iid and it.get('u'):
            try: D['items'][iid]['hint'] = it['u']; self._phr_save()
            except Exception: pass
        it.update(done=time.time(), iid=iid, path=str(dst)); self._pup_save()
        try: self._wd_log(f'📤 手機上傳：{nm.name}（{int(it["size"]) / 1e9:.2f} GB）→ {dst}' + (f'，你選的主播 @{it["u"]}' if it.get('u') else ''))
        except Exception: pass
        try: self._phr_kick()
        except Exception: pass
        return {'ok': True, 'got': int(it['size']), 'done': True, 'iid': iid}

    def _pup_hint(self, iid, u):
        """上傳中／傳好後幫這支選主播：比對只找這位的場次；對不上就直接建這位的手機場次."""
        u = str(u or '').lstrip('@'); it = self._pup_db()['items'].get(str(iid))
        if not it: return {'ok': False, 'message': '找不到'}
        it['u'] = u; self._pup_save(); ph = self._phr_db()['items'].get(str(it.get('iid') or ''))
        if ph is not None:
            ph['hint'] = u
            if ph.get('psid') and str(ph.get('u')) == self.PHR_UNKNOWN: self._phr_save(); self._phr_setu([ph['id']], u)
            elif not ph.get('psid') and ph.get('st') in ('fail', 'ask', 'none'): ph.update(st='wait', msg='照你選的主播重新比對'); self._phr_save(); self._phr_kick()
            else: self._phr_save()
        return {'ok': True, 'message': f'這支是 {self.streamer_names.get(u, u)}'}

    def _pup_cancel(self, iid):
        D = self._pup_db(); it = D['items'].get(str(iid))
        if not it: return {'ok': True}
        if not it.get('done'):
            try: Path(it['part']).unlink()
            except Exception: pass
        D['items'].pop(str(iid), None); self._pup_save(); return {'ok': True, 'message': '取消了'}

    def _pf_tick(self):
        if not hasattr(self, 'pf_big') or self.pages.currentIndex() != 16 or not self.isVisible() or self.isMinimized() or self._pf_busy: return
        self._pf_busy = True
        def done(d):
            self._pf_busy = False
            if isinstance(d, dict) and not d.get('error'): self._pf_data = d; self._pf_render()
            else: self.pf_time.setText('讀取失敗：' + str((d or {}).get('error', '')))
        self._bg(lambda: _json_safe(self._web_perf(True)), done)

    def _pf_series(self, P, key):
        H = P.get('hist') or []; C = self.PF_COLORS
        if key in ('cpu', 'ram', 'gpu'): return [h.get(key) for h in H], None, 100, C[key]
        if key.startswith('gpu:'):                                              # V0.7.18 每張顯示卡各自一條
            i = int(key[4:] or 0)
            return [((h.get('gpus') or [])[i] if i < len(h.get('gpus') or []) else None) if 'gpus' in h else (h.get('gpu') if i == 0 else None) for h in H], None, 100, ('#c084fc' if i else C['gpu'])
        if key.startswith('disk:'): L = key[5:]; return [(h.get('busy') or {}).get(L) for h in H], None, 100, C['disk']
        if key == 'net':
            v = [h.get('rx') for h in H]; v2 = [h.get('tx') for h in H]; mx = max([1e5] + [x for x in v + v2 if x is not None])
            return v, v2, mx * 1.15, C['net']
        if key == 'pw':
            v = [h.get('pw') for h in H]; return v, None, max([100] + [x for x in v if x is not None]) * 1.2, '#ffd166'
        return [], None, 100, '#888'

    def _pf_tiles_spec(self, P):
        T = []; tp = P.get('temps') or {}
        T.append(('cpu', 'CPU', f'{round(P["cpu"])}%' if P.get('cpu') is not None else '—', f'{round(tp["cpu"])}°C' if tp.get('cpu') else ''))
        T.append(('ram', '記憶體', f'{round(P["ram"])}%' if P.get('ram') is not None else '—', f'{self._fmt_b(P.get("ram_used"))} / {self._fmt_b(P.get("ram_total"))}' if P.get('ram_total') else ''))
        for d in P.get('drives') or []:
            T.append((f'disk:{d["d"]}', f'磁碟 {d["d"]}' + (f' ({d["kind"]})' if d.get('kind') else '') + (' 📁' if d.get('data') else ''), f'{round(d.get("busy") or 0)}%',
                      (f'🌡 {round(d["temp"])}°C · ' if d.get('temp') is not None else '') + f'讀 {fmt_rate(d.get("rd"))} · 寫 {fmt_rate(d.get("wr"))}'))
        n = P.get('net') or {}
        T.append(('net', '網路', self._fmt_mbps(n.get('rx')), '↑ ' + self._fmt_mbps(n.get('tx'))))
        for i, g in enumerate(P.get('gpus') or []):                              # V0.7.18 內顯、NVIDIA 都列出來
            if g.get('use') is not None:
                T.append((f'gpu:{i}', self._gpu_label(g), f'{round(g["use"])}%', (f'{round(g["temp"])}°C · ' if g.get('temp') is not None else '') + str(g.get('name') or '')))
        pw = P.get('power') or {}
        if pw.get('wall'): T.append(('pw', '耗電（估）', f'約 {pw["wall"]} W', f'{round(pw["wall"] * .8)}–{round(pw["wall"] * 1.2)} W'))
        return T

    def _pf_render(self):
        P = self._pf_data
        if not P or not hasattr(self, 'pf_big'): return
        self.pf_time.setText(f'{P.get("time", "")} · 每 2 秒更新')
        spec = self._pf_tiles_spec(P); keys = [k for k, *_ in spec]
        if list(self.pf_tiles.keys()) != keys:
            for t in self.pf_tiles.values(): t.setParent(None); t.deleteLater()
            self.pf_tiles = {}
            for i, k in enumerate(keys):
                t = PerfTile(k); t.clicked.connect(self._pf_pick); self.pf_tiles[k] = t; self.pf_tiles_lay.addWidget(t, i // 2, i % 2)
        if self.pf_sel not in keys:
            dd = next((k for k, *_ in spec if k.startswith('disk:') and '📁' in _[0]), None); self.pf_sel = dd or keys[0]
        for k, title, val, sub in spec:
            t = self.pf_tiles[k]; t.t.setText(title); t.v.setText(val); t.s.setText(sub); t.set_on(k == self.pf_sel)
            v, v2, mx, c = self._pf_series(P, k); t.chart.set_data(v, v2, mx, c)
        k, title, val, sub = next(x for x in spec if x[0] == self.pf_sel)
        v, v2, mx, c = self._pf_series(P, k); self.pf_big.set_data(v, v2, mx, c)
        self.pf_big_t.setText(title); self.pf_big_t.setStyleSheet(f'font-size:13pt;font-weight:800;color:{c};'); self.pf_big_v.setText(val)
        self.pf_ax.setText('實線＝下載、虛線＝上傳' if k == 'net' else '瓦（估算）' if k == 'pw' else '0–100%')
        self.pf_detail.setText(self._pf_detail_html(P, k))
        self.pf_power.setText(self._pf_power_html(P.get('power') or {}))
        self.pf_temps.setText(self._pf_temps_html(P))
        dh = P.get('disk_helper') or {}
        self.pf_dh_btn.setText('停用硬碟溫度讀取' if dh.get('on') else '🌡 啟用硬碟溫度讀取'); self.pf_dh_btn.setVisible(bool(dh.get('nt', True)))
        self.pf_dh_lab.setText((f'Windows 硬碟健康資料：讀取中（{dh.get("n", 0)} 顆硬碟，{dh.get("temps", 0)} 顆有回報溫度；沒回報的是硬碟本身不提供）' if dh.get('on')
                                else '硬碟溫度要管理員權限才讀得到：按右邊按鈕一次，Windows 會問「是否允許」，按「是」之後每分鐘自動讀取（不用裝其他軟體）。'))
        self._pf_merge_fill(P.get('merge') or {})
        self.pf_store.setText(self._pf_store_html(P))
        try:
            H = P.get('health') or {}
            hl = ('🩺 自我檢查：' + (f'<b style="color:#45d483">資料庫寫入正常</b>（{H.get("ms")} ms）' if H.get('ok', True) else f'<b style="color:#ff4d6d">資料庫寫不進去 {H.get("blocked_min")} 分鐘</b>（{H.get("err", "")}）')
                  + (' · <b style="color:#f0ad4e">連線一直失敗</b>：' + str(H.get('conn_msg', '')) if H.get('conn') == 'bad' else ' · <b style="color:#45d483">連線正常</b>')
                  + ''.join(f'<br><span style="color:{THEME["subtext"]}">{datetime.fromtimestamp(a["t"]).strftime("%H:%M")} {a["msg"]}</span>' for a in (H.get('actions') or [])[-3:]) + '<br>') if H.get('t') else ''
            n_an = len(P.get('anom') or [])
            self.pf_anom.setText((hl if (H.get('t') and not H.get('ok', True)) else '') + f'自我檢查、網路狀態、觀察到的異常 → 移到左邊「LOG 與問題」' + (f'（最近 7 天 {n_an} 項）' if n_an else ''))
        except Exception: pass
        self.pf_adv.setText(self._pf_advice_html(P))

    def _pf_dh_toggle(self):
        on = bool(((self._pf_data or {}).get('disk_helper') or {}).get('on'))
        if on and QMessageBox.question(self, '硬碟溫度', '停用硬碟溫度讀取？（會移除工作排程器裡的工作，Windows 會再問一次管理員權限）') != QMessageBox.Yes: return
        ok, msg = self._disk_helper_install(not on)
        if not ok: QMessageBox.warning(self, '硬碟溫度', msg); return
        self.statusBar().showMessage('已送出：Windows 會跳出管理員詢問，按「是」後約 1 分鐘內開始顯示硬碟溫度' if not on else '已停用硬碟溫度讀取', 8000)

    def _pf_detail_html(self, P, k):
        tp = P.get('temps') or {}; n = P.get('net') or {}; esc = lambda s: str(s).replace('&', '&amp;').replace('<', '&lt;')
        if k == 'cpu': return self._kv_html([('使用率', f'{round(P.get("cpu") or 0)}%'), ('溫度', f'{round(tp["cpu"])}°C' if tp.get('cpu') else '—'), ('主機板', f'{round(tp["board"])}°C' if tp.get('board') else '—'), ('型號', esc((P.get('power') or {}).get('cpu_name') or '—'))])
        if k == 'ram': return self._kv_html([('使用中', self._fmt_b(P.get('ram_used'))), ('總共', self._fmt_b(P.get('ram_total'))), ('使用率', f'{round(P.get("ram") or 0)}%')] + self._memx_rows(P))   # TK_V0.9.22 誰在用
        if k == 'net': return self._kv_html([('下載', f'{self._fmt_mbps(n.get("rx"))}（{fmt_rate(n.get("rx"))}）'), ('上傳', self._fmt_mbps(n.get('tx'))), ('其中錄影下載', fmt_rate(n.get('video'))), ('1000 Mbps 光纖用掉', f'{(n.get("rx") or 0) * 8 / 1e6 / 10:.1f}%')])
        if k == 'gpu' or k.startswith('gpu:'):
            try: g = (P.get('gpus') or [{}])[int(k.split(':')[1]) if ':' in k else 0]
            except Exception: g = {}
            return self._kv_html([('型號', esc(g.get('name') or '—')), ('使用率', f'{round(g["use"])}%' if g.get('use') is not None else '—'), ('溫度', f'{round(g["temp"])}°C' if g.get('temp') is not None else '—'), ('功耗', f'{round(g["power"])} W' if g.get('power') is not None else '—')])
        if k == 'pw': return self._pf_power_html(P.get('power') or {}, short=True)
        if k.startswith('disk:'):
            d = next((x for x in P.get('drives') or [] if f'disk:{x["d"]}' == k), {})
            rows = [('使用中時間', f'{round(d.get("busy") or 0)}%'), ('讀取', fmt_rate(d.get('rd'))), ('寫入', fmt_rate(d.get('wr'))), ('溫度', f'{round(d["temp"])}°C' if d.get('temp') is not None else '讀不到*'),
                    ('已用', f'{round(d.get("used") or 0)}%（剩 {self._fmt_b(d.get("free"))}）'), ('型號', esc(d.get('name') or '—') + (f' · {d["kind"]}' if d.get('kind') else ''))]
            if d.get('data'): rows.append(('用途', '📁 資料／錄影硬碟'))
            elif d.get('use') is False: rows.append(('用途', '沒用到（只是列出來看）'))
            if d.get('health'): rows.append(('健康狀態', {'Healthy': '✔ 良好', 'Warning': '⚠ 警告', 'Unhealthy': '✖ 不良'}.get(d['health'], d['health'])))
            if d.get('tmax'): rows.append(('出廠最高溫', f'{d["tmax"]}°C'))
            if d.get('poh'): rows.append(('通電時數', f'{int(d["poh"]):,} 小時（約 {int(d["poh"]) / 24 / 365:.1f} 年）'))
            if d.get('wear') is not None and d.get('kind') == 'SSD': rows.append(('SSD 磨損', f'{d["wear"]}%'))
            if d.get('rerr') or d.get('werr'): rows.append(('讀／寫錯誤', f'{int(d.get("rerr") or 0):,} ／ {int(d.get("werr") or 0):,}'))
            gov = P.get('iogov') or {}
            if d.get('data'): rows.append(('轉檔讓路', ('⏸ 暫停中（硬碟忙）' if gov.get('paused') else '▶ 正常') + f'，已讓路 {gov.get("pauses", 0)} 次'))
            return self._kv_html(rows)
        return ''

    def _pf_power_html(self, pw, short):
        if not pw or pw.get('error') or not pw.get('wall'): return f'<span style="color:{THEME["subtext"]}">還算不出來{("：" + pw["error"]) if pw.get("error") else ""}</span>'
        w = pw['wall']; day = w * 24 / 1000
        head = f'<span style="font-size:18pt;font-weight:800">約 {w} W</span>　<span style="color:{THEME["subtext"]}">（{round(w * .8)}–{round(w * 1.2)} W，插座端，最近 {pw.get("avg_secs", 12)} 秒平均）</span><br>' \
               f'每天約 <b>{day:.1f} 度</b>、每月約 <b>{day * 30:.0f} 度</b>'
        if short: return head
        gs = '、'.join(f'{a}：{b}' for a, b in pw.get('gpu_src') or []) or '—'
        rows = [('CPU', f'{pw.get("cpu")} W（{pw.get("cpu_name") or "?"}，滿載約 {pw.get("tdp")} W）'), ('顯示卡', f'{pw.get("gpu")} W（{gs}）'),
                ('硬碟', f'{pw.get("disks")} W（' + '、'.join(f'{x["kind"] or "?"} {x["w"]}W' for x in pw.get('disk_list') or []) + '）'),
                ('記憶體', f'{pw.get("ram")} W'), ('主機板／風扇等', f'{pw.get("base")} W'), ('電源損耗（效率 87%）', f'{pw.get("psu_loss")} W')]
        return head + '<br><br>' + self._kv_html(rows, 1) + f'<br><span style="color:{THEME["subtext"]}">依 CPU 使用率 × 型號功耗、顯示卡實測（NVIDIA）或估算、硬碟忙碌程度推算；螢幕不算在內。要精準請用插座電表。</span>'

    def _pf_temps_html(self, P):
        tp = P.get('temps') or {}; srcs = P.get('temp_srcs') or {}; T = []
        acpi = srcs.get('cpu') == 'ACPI'
        T.append(('CPU（主機板量）' if acpi else 'CPU', tp.get('cpu')))
        T.append(('記憶體', None))
        seen = self.__dict__.setdefault('_temp_seen', set())                  # V0.7.39 讀到過的溫度格子就一直留著，版面不會上下跳
        if tp.get('board'): seen.add('board')
        if 'board' in seen: T.append(('主機板', tp.get('board')))
        for g in P.get('gpus') or []:
            k = 'g:' + str(g.get('name') or '')
            if g.get('temp') is not None: seen.add(k)
            if k in seen: T.append((self._gpu_label(g), g.get('temp')))
        for d in P.get('drives') or []: T.append((f'磁碟 {d["d"]}', d.get('temp')))
        def c(t):
            if t is None: return '—'
            col = '#ff5c5c' if t >= 80 else '#f0ad4e' if t >= 50 else THEME['text']
            return f'<span style="color:{col}">{round(t)}°C</span>'
        h = self._kv_html([(a, c(b)) for a, b in T], 2)
        if any(d.get('temp') is None for d in P.get('drives') or []) and not (P.get('disk_helper') or {}).get('on'):
            h += f'<br><span style="color:{THEME["subtext"]}">* 有的硬碟讀不到溫度：按下面「啟用硬碟溫度讀取」（Windows 會問一次管理員權限）。</span>'
        h += f'<br><span style="color:{THEME["subtext"]}">' + self._temps_note(P) + '</span>'
        return h

    def _pf_merge_fill(self, M):
        """V0.6.17 same content as the phone / web PC panel (mqHtml): summary, speed note, give-way note, SSD flow, queue."""
        L = M.get('items') or []; tb = self.pf_mq; sub = THEME['subtext']; N = M.get('lane') or {}; lane = ''
        if N.get('cur') or N.get('fetch') or N.get('pub'):
            c = N.get('cur') or {}
            lane = ('<br><b>💽 SSD 流程</b>' + (' <span style="color:#f0ad4e">⏸ 已暫停</span>' if N.get('paused') else '') +
                    (f'<br>{"⬇ 正在複製到 SSD" if c.get("kind") == "fetch" else "⬆ 正在搬回 HDD"}：<b>{__import__("html").escape(str(c.get("name", "")))}</b> {float(c.get("pct") or 0):.0f}%'
                     + (f' · {self._fmt_b(c.get("bytes"))}' if c.get('bytes') else '') if c else '') +
                    f'<br><span style="color:{sub}">等著複製到 SSD {N.get("fetch", 0)} 部 · 等著搬回 HDD {N.get("pub", 0)} 部（這兩步不算在下面的轉檔排隊裡）</span>')
        if N.get('cap_pct') is not None:                       # V0.6.17 E 槽傳輸速度
            lane += (f'<br><span style="color:{sub}">🚦 E 槽傳輸速度上限 <b>' + ('不限速' if N['cap_pct'] >= 100 else f'{N["cap_pct"]}%（約 {fmt_rate(N.get("cap"))}）')
                     + f'</b> · 目前實際 {fmt_rate(N.get("now") or 0)} · 設定 → 錄音 →「E 槽傳輸速度」可調</span>')
        if not L:
            self.pf_mq_sum.setText('目前沒有影片在排隊轉檔 ✔' + lane); tb.setRowCount(0); tb.setVisible(False); self._pf_mq_sig = None; return
        tb.setVisible(True)
        try: gov = _IoGovernor.get(); watching = bool(getattr(gov, 'watching', lambda: False)()); glim = gov.LIMIT
        except Exception: watching = False; glim = 0
        smp = M.get('samples', 0); ls = M.get('last') or {}
        lastline = (f'<br>🕘 上一部開始轉：<b>{__import__("html").escape(str(ls.get("who") or ls.get("name")))}</b> ' + ('<b style="color:#ff4d6d">⬆ 插隊</b>' if ls.get('prio') else '（照順序）') + f' · {self._fmt_clk(ls.get("t"))}') if ls.get('name') else ''
        pre = (lastline[4:] + '<br>') if lastline else ''
        self.pf_mq_sum.setText(pre + f'排隊 <b>{len(L)}</b> 部 · 全部預估 <b>{self._fmt_dur(M.get("all_left"))}</b> 後完成（約 {self._fmt_clk(M.get("all_finish"))}）<br>'
                               f'<span style="color:{sub}">參考速度 {fmt_rate(M.get("speed"))}（依最近 10 次轉檔{"" if smp else "；還沒有紀錄，先用預設值，之後會越來越準"}）'
                               + (f' ＋ 每部另外約 <b>{self._fmt_dur(M.get("over"))}</b>（掃描、檢查、換下一部' + (f'，依最近 {M.get("ngap")} 次實際間隔' if M.get('ngap') else '，預設值') + '）' if M.get('over') is not None else '') + '，再和正在轉的這部實際速度混合推算。'
                               + (f'📱 現在有人在用網頁／看影片：硬碟忙超過 {round(glim)}% 就先暫停轉檔讓路（停用 2 分鐘後恢復全速）。' if watching else '沒人在用：全速轉檔（一打開網頁或看影片就會自動讓路）。') + '</span>' + lane)
        NMAX = 40; more = max(0, len(L) - NMAX); L = L[:NMAX]                  # V0.8.01 只畫前 40 部（排隊幾百部時，每 2 秒重畫整張表會讓主程式卡死；手機／網頁版不受影響）
        sig = tuple((x.get('folder'), x.get('state'), int(x.get('pct') or 0), int(x.get('prio') or 0), x.get('mode'), int((x.get('left') or 0) // 60)) for x in L) + (more,)
        if sig == getattr(self, '_pf_mq_sig', None): return                    # 跟上次一樣：不重畫
        self._pf_mq_sig = sig
        tb.setUpdatesEnabled(False)
        try:
            self._pf_mq_fill_rows(tb, L, more)
        finally:
            tb.setUpdatesEnabled(True)
        if not getattr(self, '_pf_mq_sized', False):
            try: tb.resizeColumnsToContents(); tb.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch); self._pf_mq_sized = True
            except Exception: pass

    def _pf_mq_fill_rows(self, tb, L, more):
        tb.setRowCount(len(L) + (1 if more else 0)); self._pf_mq_rows = [(None if x.get('state') == 'active' else x.get('folder'), bool(x.get('old'))) for x in L] + ([('', False)] if more else [])
        if more:
            for j in range(tb.columnCount()): tb.setItem(len(L), j, QTableWidgetItem(f'…還有 {more} 部（完整清單看手機／網頁版）' if j == 1 else ''))
        for i, x in enumerate(L):
            act = x.get('state') == 'active'
            mode = ({'encode': '重新壓縮', 'audio': '重整聲音'}.get(x.get('mode'), '直接複製') + (('（顯示卡）' if str(x.get('enc')).startswith('h264_nvenc') else '（CPU）') if x.get('mode') == 'encode' and x.get('enc') else '')) if act else f'單檔約 {self._fmt_dur(x.get("dur"))}' + ('（🐢 要重新壓縮）' if x.get('cls') == 'encode' else '')
            prog = (('⏸ 讓路中 ' if x.get('paused') else '▶ ') + ({'main': '快1 ', 'M2': '快2 ', 'X': '慢 '}.get(x.get('slot'), '') if _mq_split_on() else '') + f'{x.get("pct", 0):.0f}% · 已 {self._fmt_dur(x.get("elapsed"))}') if act else ('等複製到 SSD' if x.get('state') == 'fetch' else '等待')
            vals = [str(i + 1), f'{x.get("name") or x.get("user")}', self._fmt_b(x.get('bytes')), mode, prog, self._fmt_dur(x.get('left')), self._fmt_clk(x.get('finish'))]
            for j, s in enumerate(vals):
                it = QTableWidgetItem(s)
                if act: f = it.font(); f.setBold(True); it.setFont(f)
                if j in (2, 4, 5, 6): it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                tb.setItem(i, j, it)
            self._pf_mq_mark(i, int(x.get('prio') or 0))
        tb.setFixedHeight(min(420, 28 + 26 * (len(L) + (1 if more else 0))))

    def _pf_mq_mark(self, i, k):
        """V0.6.63 a prioritized row: red text, light red background, '⬆k' in the first column."""
        tb = self.pf_mq
        for j in range(tb.columnCount()):
            it = tb.item(i, j)
            if it is None: continue
            if k:
                it.setForeground(QColor('#ff4d6d')); it.setBackground(QColor(255, 77, 109, 40)); f = it.font(); f.setBold(True); it.setFont(f)
            else:
                it.setData(Qt.ForegroundRole, None); it.setData(Qt.BackgroundRole, None); f = it.font(); f.setBold(False); it.setFont(f)
        c0 = tb.item(i, 0)
        if c0 is not None: c0.setText(f'⬆{k}' if k else str(i + 1))

    def _pf_mq_click(self, r, c):
        rows = getattr(self, '_pf_mq_rows', [])
        if not (0 <= r < len(rows)): return
        f, old = rows[r]
        if f == '': return                                                      # V0.8.01「…還有 N 部」那一列
        if not f: self.statusBar().showMessage('正在轉的那部不能調順序', 3000); return
        res = self._merge_prio(f)
        if not res.get('ok'): self.statusBar().showMessage(res.get('message', '沒有成功'), 5000); return
        P = res.get('prio') or []
        for i, (ff, _o) in enumerate(rows):
            if ff: self._pf_mq_mark(i, P.index(ff) + 1 if ff in P else 0)
        k = P.index(f) + 1 if f in P else 0
        self.statusBar().showMessage(f'⬆ 優先第 {k} 個（重新整理後會排到前面）' if k else '已取消優先，後面的號碼往前補', 4000)

    def _pf_store_html(self, P):
        """V0.6.03 只留重點：C／E 槽、MP4 影片、M4A 錄音、舊檔案 vs 各分類資料夾（各主播占比按下面的按鈕看）。"""
        sub = THEME['subtext']; out = []
        bar = lambda pct, col: (f'<table width="100%" cellspacing="0" cellpadding="0" style="background:{THEME["track"]}"><tr>'
                                f'<td width="{max(1, min(100, int(pct)))}%" style="background:{col}">&nbsp;</td><td></td></tr></table>')
        out.append('<table width="100%" cellspacing="0" cellpadding="3">')
        for d in P.get('drives') or []:
            u = d.get('used') or 0; col = '#ff5c5c' if u >= 90 else '#f0ad4e' if u >= 80 else '#45d483'
            out.append(f'<tr><td width="150"><b>{d["d"]}</b> {d.get("kind") or ""}{" 📁" if d.get("data") else ""}</td><td>{bar(u, col)}</td>'
                       f'<td width="230" align="right">已用 {round(u)}% · 剩 {self._fmt_b(d.get("free"))} / {self._fmt_b(d.get("total"))}</td></tr>')
        out.append('</table>')
        st = P.get('store') or {}; M = st.get('media') or {}
        if not st.get('t') or not M: out.append(f'<br><span style="color:{sub}">影片與錄音大小統計中…（在背景慢慢算，不影響錄影）</span>'); return ''.join(out)
        if M.get('error'): out.append(f'<br><span style="color:{sub}">統計失敗：{M["error"]}</span>'); return ''.join(out)
        allb = max(1, M['mp4'][0] + M['m4a'][0] + M['flv'][0])
        row = lambda name, b, n, col='#4dc9ff': (f'<tr><td width="40%">{name}</td><td>{bar(b / allb * 100, col)}</td>'
                                                 f'<td width="210" align="right">{self._fmt_b(b)} · {n:,} 個 · {b / allb * 100:.1f}%</td></tr>')
        out.append(f'<br><b>🎞 影片與錄音</b>　<span style="color:{sub}">共 {self._fmt_b(allb)}</span><table width="100%" cellspacing="0" cellpadding="2">')
        out.append(row('🎞 MP4 影片', M['mp4'][0], M['mp4'][1])); out.append(row('🎙 M4A 錄音', M['m4a'][0], M['m4a'][1], '#b48cff'))
        if M['flv'][1]: out.append(row('⏳ FLV 還沒轉檔', M['flv'][0], M['flv'][1], '#f0ad4e'))
        out.append('</table>')
        out.append(f'<br><b>📁 放在哪裡</b>　<span style="color:{sub}">舊檔案 vs 分類資料夾</span><table width="100%" cellspacing="0" cellpadding="2">')
        out.append(row('🗃 舊的（還沒分資料夾）', M['old'][0], M['old'][1], '#8994a4'))
        for c in M.get('cats') or []: out.append(row(f'<span style="color:{c["color"]}">●</span> {c["name"]}（📁 {c["folder"]}）', c['bytes'], c['n'], c['color']))
        out.append('</table>')
        out.append(f'<br><span style="color:{sub}">每 10 分鐘重算一次（上次 {self._fmt_clk(st["t"])}）{"，計算中…" if st.get("busy") else ""}</span>')
        return ''.join(out)

    def _pf_who_dialog(self):
        M = (((self._pf_data or {}).get('store') or {}).get('media') or {})
        W = M.get('who') or []
        if not W: QMessageBox.information(self, '各主播占比', '還在統計中，請稍候再看。'); return
        allb = max(1, sum(w['mp4'] + w['m4a'] + w['flv'] for w in W))
        dlg = QDialog(self); dlg.setWindowTitle('各主播占用（大 → 小）'); dlg.resize(900, 620); v = QVBoxLayout(dlg)
        tb = QTableWidget(len(W), 8); tb.setHorizontalHeaderLabels(['主播', 'MP4', '影片數', 'M4A', '錄音數', '合計', '占比', '分類／舊檔'])
        tb.verticalHeader().setVisible(False); tb.setEditTriggers(QAbstractItemView.NoEditTriggers); tb.setSortingEnabled(False)
        for i, w in enumerate(W):
            t = w['mp4'] + w['m4a'] + w['flv']
            vals = [w['name'], self._fmt_b(w['mp4']), f'{w["mp4n"]:,}', self._fmt_b(w['m4a']), f'{w["m4an"]:,}', self._fmt_b(t), f'{t / allb * 100:.1f}%',
                    '、'.join(w['cats']) + (('；' if w['cats'] else '') + f'舊 {self._fmt_b(w["old"])}' if w['old'] else '') + (f'；FLV {self._fmt_b(w["flv"])}' if w['flv'] else '')]
            for j, x in enumerate(vals):
                it = QTableWidgetItem(x)
                if 1 <= j <= 6: it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                tb.setItem(i, j, it)
        h = tb.horizontalHeader(); h.setSectionResizeMode(QHeaderView.ResizeToContents); h.setSectionResizeMode(7, QHeaderView.Stretch)
        v.addWidget(tb); bb = QDialogButtonBox(QDialogButtonBox.Close); bb.rejected.connect(dlg.reject); v.addWidget(bb); dlg.exec()

    def _pf_advice_html(self, P):
        M = P.get('merge') or {}; data = next((d for d in P.get('drives') or [] if d.get('data')), {}); H = P.get('hist') or []; n = P.get('net') or {}
        b = [(h.get('busy') or {}).get(data.get('d')) for h in H[-150:]]; b = [x for x in b if x is not None]; busy5 = sum(b) / len(b) if b else 0
        nv = len(P.get('rec_video') or []); vr = n.get('video') or 0; rx = n.get('rx') or 0
        tips = [f'現在 {P.get("live", 0)} 位直播中、錄影 {nv} 路、錄音 {P.get("rec_audio", 0)} 路；錄影一共 {fmt_rate(vr)}（每小時約 {self._fmt_b(vr * 3600)}）。',
                f'網路：下載用到 {self._fmt_mbps(rx)}，1000 Mbps 光纖只用了 {rx * 8 / 1e6 / 10:.1f}%，' + ('綽綽有餘，下載不是瓶頸。' if rx * 8 / 1e6 < 300 else '還夠，但已經不少。'),
                f'上傳 {self._fmt_mbps(n.get("tx"))}：只有手機／朋友從外面看影片時才會用到，一支手機看原畫約 2～4 Mbps。']
        if data.get('d'):
            tips.append(f'{data["d"]} 硬碟（{data.get("kind") or "?"}）最近 5 分鐘平均忙碌 {round(busy5)}%' + ('：很忙，畫面可能會卡' if busy5 >= 70 else '：中等' if busy5 >= 45 else '：還很輕鬆') + '。'
                        + (f'溫度 {round(data["temp"])}°C' + ('，偏熱，建議加強散熱。' if data['temp'] >= 50 else '，稍溫。' if data['temp'] >= 45 else '，正常。') if data.get('temp') is not None else ''))
        backlog = M.get('all_left') or 0
        if M.get('items'): tips.append(f'轉檔排隊 {len(M["items"])} 部，全部做完還要約 {self._fmt_dur(backlog)}。' + ('⚠ 已經跟不上，建議下面的做法。' if backlog > 4 * 3600 else '有點多，但直播少時會慢慢消化。' if backlog > 3600 else '正常。'))
        todo = []
        if backlog > 4 * 3600 or busy5 >= 70 or nv >= 12:
            todo += ['設定 → 錄音 →「只錄重點主播的影片」：一般主播只錄聲音（最有效）', '「錄影畫質」改成「高清」或「標清」：檔案小一半以上，轉檔也快一半']
        todo.append('Windows 防毒排除 E:\\TikLiveMonitor_Data、E 槽關閉索引，可以少掉不少硬碟負擔')
        li = lambda L: '<ul style="margin:2px 0 2px -18px">' + ''.join(f'<li>{x}</li>' for x in L) + '</ul>'
        return li(tips) + ('<b>可以怎麼做</b>' + li(todo) if todo else '')

    def _pf_val(self, cat, t):
        """從一句話抓這一類的值（不管是誰講的）；抓不到回 None."""
        import re as _re
        N = r'([0-9]{1,3}|[零〇一二兩两三四五六七八九十百]{1,5})'
        if cat == 'star':
            m = _re.search('(' + '|'.join(self.PF_ZOD) + ')座', t) or _re.search(r'我(?:是|算)(' + '|'.join(self.PF_ZOD) + r')(?:的|啦|喔|哦|啊)?$', t)   # V1.3.37「我是巨蟹」沒講座也算
            if m and _re.search(r'(?:上升|月亮|金星|火星|水星)\s*(?:是|在)?\s*$', t[:m.start(1)]): m = None   # V1.3.37「我上升處女座」不是太陽星座
            if m:
                z = m.group(1); z = {'白羊': '牡羊', '双子': '雙子', '狮子': '獅子', '处女': '處女', '天平': '天秤', '天蝎': '天蠍', '人馬': '射手', '人马': '射手', '魔羯': '摩羯', '双鱼': '雙魚'}.get(z, z)
                return z + '座'
        elif cat == 'bday':
            m = _re.search(N + r'\s*月\s*' + N + r'\s*(?:號|号|日)', t) or _re.search(r'(?<![0-9/])([01]?[0-9])\s*[/／.]\s*([0-3]?[0-9])(?![0-9/])', t)
            if m:
                mo, d = self._pf_num(m.group(1)), self._pf_num(m.group(2))
                if mo and d and 1 <= mo <= 12 and 1 <= d <= 31: return f'{mo}/{d}'
            if '生日' in t:                                                     # V1.3.37「我生日在聖誕節」
                for k_, v_ in (('聖誕', '12/25'), ('圣诞', '12/25'), ('情人節', '2/14'), ('情人节', '2/14'), ('光棍節', '11/11'), ('光棍节', '11/11'), ('元旦', '1/1'), ('愚人節', '4/1'), ('愚人节', '4/1'), ('國慶', '10/10'), ('国庆', '10/1'), ('萬聖', '10/31'), ('万圣', '10/31')):
                    if k_ in t: return v_
        elif cat == 'age':
            m = _re.search(N + r'\s*(?:歲|岁)(?!的時候|的时候|那年|那時|那时|時候|时候|以前|之前|就|開始|开始|的時|的时)', t) or _re.search(r'([0-9]{2})\s*年次', t)   # V1.3.26「我十八歲的時候」是以前，不算
            if m:
                v = self._pf_num(m.group(1))
                if m.group(0).endswith('年次') and v: return f'{v} 年次（約 {datetime.now().year - 1911 - v} 歲）' if 60 <= v <= 99 else f'{v} 年次'   # V1.3.17 民國年次換成大概幾歲
                if v and 16 <= v <= 60: return f'{v} 歲'
            m = _re.search(r'今年(?:才|已經|已经|都)?\s*' + N + r'(?![年月號号日點点分塊块個个公斤])', t)   # V1.3.37「我今年二十五」
            if m:
                v = self._pf_num(m.group(1))
                if v and 16 <= v <= 60: return f'{v} 歲'
            m = _re.search(r'民國\s*' + N + r'\s*年(?:生|出生|次)', t)
            if m:
                v = self._pf_num(m.group(1))
                if v and 60 <= v <= 99: return f'{v} 年次（約 {datetime.now().year - 1911 - v} 歲）'
            m = _re.search(r'(?<![0-9])(0[0-9]|19[0-9]{2}|20[01][0-9]|[89][0-9])\s*年(?:生|出生|的)(?!時|时|事)', t)   # 「我00年的」「我98年生」
            if m:
                y = int(m.group(1)); y = y if y > 1900 else (2000 + y if y < 30 else 1900 + y); a_ = datetime.now().year - y
                if 16 <= a_ <= 60: return f'{y} 年生（約 {a_} 歲）'
        elif cat == 'height':
            m = _re.search(r'([一壹]米[五六七八]{1}[0-9一二三四五六七八九]?)', t) or _re.search(N + r'\s*(?:公分|cm|CM|釐米|厘米)', t) or _re.search(r'(?:身高|高)\s*(?:是|有|大概|才|差不多)?\s*' + N, t)   # V1.3.37「一米六」先找
            if m:
                g = m.group(1)
                if _re.fullmatch(r'一[四五六七八九][〇零一二三四五六七八九]', g): g = ''.join(str('零一二三四五六七八九'.find(ch)) if ch != '〇' else '0' for ch in g)   # 「一六二」→ 162
                if '米' in g:
                    rest = g.split('米')[1]; v = 100 + (self._pf_num(rest[0]) or 0) * 10 + (self._pf_num(rest[1]) or 0 if len(rest) > 1 else 0)
                else: v = self._pf_num(g)
                if v and 140 <= v <= 200: return f'{v} cm'
        elif cat == 'weight':
            m = _re.search(N + r'\s*(公斤|kg|KG|斤)', t) or _re.search(r'(?:體重|体重)\s*(?:是|有|大概|才|差不多)?\s*' + N + r'()(?![0-9])', t)   # V1.3.37「我體重50」
            if m:
                v = self._pf_num(m.group(1))
                if v and m.group(2) == '斤': v = round(v * 0.6) if v > 70 else v   # 台斤
                if v and 35 <= v <= 120: return f'{v} kg'
        elif cat == 'blood':
            m = _re.search(r'(?<![A-Za-z])(AB|A|B|O)\s*型', t)
            if m: return m.group(1) + ' 型'
        elif cat == 'mbti':
            m = _re.search(r'(?<![A-Za-z])([IEie][NSns][TFtf][JPjp])(?![A-Za-z])', t)
            if m: return m.group(1).upper()
            m = _re.search(r'(?<![A-Za-z])([IEie])\s*人', t)                    # V1.3.28「我是 E 人」
            if m: return m.group(1).upper() + ' 人'
        elif cat == 'home':
            m = _re.search('(' + '|'.join(self.PF_PLACES) + ')', t)
            if m: return {'臺北': '台北', '臺中': '台中', '臺南': '台南', '臺東': '台東'}.get(m.group(1), m.group(1))
        elif cat == 'love':
            if _re.search(r'單身|单身', t): return '單身'
            if _re.search(r'(?:有|交了)(?:男朋友|男友|女朋友|女友)', t) and not _re.search(r'沒有|没有|沒|没', t): return '有男／女朋友'
            if _re.search(r'(?:結婚|结婚)了|(?:我|她|他)老公|(?:我|她|他)老婆', t) and not _re.search(r'還沒|还没|沒有|没有', t): return '已婚'
        elif cat == 'job':
            m = _re.search(r'(護士|护士|老師|老师|美甲師|美甲|美髮|美发|會計|会计|工程師|工程师|業務|业务|空姐|模特|大學生|大学生|高中生|學生|学生|上班族|服務生|服务生|房仲|保險|保险|設計師|设计师|網拍|网拍|護理師|护理师|研究生|健身教練|健身教练|瑜伽老師|瑜珈老師|客服|店員|店员|廚師|厨师|櫃姐|柜姐|美容師|美容师|紋身師|纹身师|攝影師|摄影师|軍人|军人|警察)', t)
            if m: return {'护士': '護士', '老师': '老師', '美甲師': '美甲', '美发': '美髮', '会计': '會計', '工程师': '工程師', '业务': '業務', '大学生': '大學生', '学生': '學生', '服务生': '服務生', '保险': '保險', '设计师': '設計師', '网拍': '網拍', '护理师': '護理師', '健身教练': '健身教練', '瑜珈老師': '瑜伽老師', '店员': '店員', '厨师': '廚師', '柜姐': '櫃姐', '美容师': '美容師', '纹身师': '紋身師', '摄影师': '攝影師', '军人': '軍人'}.get(m.group(1), m.group(1))   # V1.3.69 簡體合併
            m = _re.search(r'(?:讀|读|念|唸)(?:大學|大学|高中|高職|高职|研究所|五專|五专)', t)   # V1.3.37「我還在讀大學」
            if m: return {'大學': '大學生', '大学': '大學生', '高中': '高中生', '高職': '高職生', '高职': '高職生', '研究所': '研究生', '五專': '五專生', '五专': '五專生'}.get(m.group(0)[1:], '學生')
        elif cat == 'pet':
            m = _re.search(r'(?:養了|养了|養|养|我家的|我的)\s*(?:一隻|一只|兩隻|两只)?\s*(柯基|柴犬|博美|貴賓|贵宾|法鬥|法斗|哈士奇|黃金|金毛|貓咪|猫咪|貓|猫|狗狗|狗|兔子|倉鼠|仓鼠|鸚鵡|鹦鹉)', t)
            if m: return {'贵宾': '貴賓', '法斗': '法鬥', '金毛': '黃金', '猫咪': '貓', '貓咪': '貓', '猫': '貓', '狗狗': '狗', '仓鼠': '倉鼠', '鹦鹉': '鸚鵡'}.get(m.group(1), m.group(1))   # V1.3.69 簡體／暱稱合併
        elif cat == 'news':                                                     # V1.3.21 近況／計畫：「我下禮拜要去日本」「我最近感冒」「我搬家了」
            m = _re.search(r'我(?:最近|前幾天|前几天|昨天|今天|明天|後天|后天|下禮拜|下礼拜|下週|下周|下個月|下个月|這週末|这周末|週末|周末|過幾天|过几天|上禮拜|上礼拜|上週|上周|上個月|上个月|月底|月初|年底|過年|过年|暑假|寒假|這陣子|这阵子)?(?:要|會|会|準備|准备|剛|刚|剛剛|刚刚|已經|已经|打算|在|正在|還在|还在|開始|开始){0,2}(去|搬家|生病|感冒|發燒|发烧|住院|開刀|开刀|考試|考试|面試|面试|離職|离职|辭職|辞职|換工作|换工作|出國|出国|回台灣|回台湾|回老家|結婚|结婚|訂婚|订婚|分手|畢業|毕业|開店|开店|整形|做醫美|做医美|減肥|减肥|追劇|追剧|健身|失眠|學|学|拔牙|看牙醫|看牙医|養了|养了)([^\s，。,.!！?？啦喔哦嗎吗呢了]{0,8})', t)   # V1.3.55 多認得「上禮拜、月底、最近在…、開始…」「減肥、追劇、健身、學吉他」
            if m and m.group(1) in ('學', '学', '養了', '养了') and len(m.group(2) or '') < 2: m = None   # 「學」「養了」後面要有東西（學吉他、養了一隻貓）
            if m and m.group(1) in ('學', '学') and _re.match(r'(?:生|校|姊|姐|長|长|妹|弟|到|會|会|乖)', m.group(2) or ''): m = None
            if m and m.group(1) == '去' and not _re.search('|'.join(self.PF_PLACES) + r'|日本|韓國|韩国|泰國|泰国|越南|美國|美国|歐洲|欧洲|澳洲|加拿大|旅行|旅遊|旅游|出差|當兵|当兵|留學|留学|醫院|医院|看醫生|看医生|比賽|比赛|上課|上课|演唱會|演唱会', m.group(2) or ''): m = None   # V1.3.30「我要去喝水」不算近況
            if m and not _re.search(r'廁所|厕所|洗澡|睡覺|睡觉|吃飯|吃饭|拿|一下|上班', m.group(0)):
                w = re.sub(r'^我', '', m.group(0))[:16]
                if len(w) >= 2: return w
        elif cat == 'like':
            m = _re.search(r'(?:最喜歡|最喜欢|最愛|最爱|喜歡|喜欢|愛|爱)(吃|喝)(?:的是|的)?\s*([^\s，。,.!！?？的了啦喔哦嗎吗呢什麼什么]{1,8})', t)   # V1.3.49「我喜歡吃火鍋」→ 吃火鍋
            if m and _re.search(r'不|沒|没|別|别|討厭|讨厌', t[max(0, m.start() - 4):m.start()]): m = None   # 「我不喜歡吃香菜」「我沒有很愛吃辣」
            if m and not _re.search(r'你們|你们|大家|哥哥|寶寶|宝宝|東西|东西', m.group(2)): return m.group(1) + m.group(2)
            m = _re.search(r'(?:最喜歡|最喜欢|最愛|最爱)(?:的)?\s*([^\s，。,.!！?？的了啦喔哦嗎吗呢]{2,8})', t)
            if m and not _re.search(r'你們|你们|大家|哥哥|寶寶|宝宝', m.group(1)): return m.group(1)
        return None

    def _pf_bare(self, c, t):
        """已經知道在問哪一類（觀眾問身高、主播問你們幾歲）→ 一句裡只有一個數字也算."""
        import re as _re
        if c == 'star':                                                         # V1.3.10 問星座 → 主播只回「天蠍啊」也算
            m = _re.findall('(' + '|'.join(self.PF_ZOD) + ')', t)
            return self._pf_val('star', m[0] + '座') if len(set(m)) == 1 else None
        if c == 'home':
            return self._pf_val('home', t) if len(t) <= 10 else None
        m = _re.findall(r'[0-9]{2,3}|[一二兩两三四五六七八九十百]{2,5}', t)
        if len(m) != 1: return None
        v = self._pf_num(m[0])
        if not v: return None
        if c == 'height' and 140 <= v <= 200: return f'{v} cm'
        if c == 'weight' and 35 <= v <= 120: return f'{v} kg'
        if c == 'age' and 16 <= v <= 60: return f'{v} 歲'
        return None

    def _pf_session(self, sid, u):
        """一場：[(類別, 值, 方式, 時間, 證據)]. 方式：self＝主播自己講；qa＝觀眾問、主播回；fan＝觀眾講自己的（放「粉絲說的」）."""
        import re as _re
        subs = []
        for x in (self._stt_sub(sid).get('segs') or []):
            try: subs.append((float(x[0]), float(x[1]), str(x[2] or '').replace(' ', '')))
            except Exception: pass
        if not subs: return None
        J = []                                                                  # V1.3.10 字幕常把一句切兩段（「我是」｜「巨蟹座的」）→ 很短的一段跟下一段接起來再比對
        for i, (s0, s1, t) in enumerate(subs):
            if len(t) <= 6 and i + 1 < len(subs) and subs[i + 1][0] - s1 <= 1.5: J.append((s0, subs[i + 1][1], t + subs[i + 1][2]))
            else: J.append((s0, s1, t))
        cm = []
        try:
            WU = self.__dict__.setdefault('_pf_wu', {})                          # V1.3.13 暱稱 → 帳號（送禮者頁可以看「這位觀眾在哪些直播間說過」）
            for ls, nk, tx, un in (self._web_db('SELECT live_sec, nickname, comment, username FROM comments WHERE session_id=? AND live_sec IS NOT NULL ORDER BY ts LIMIT 30000', (int(sid),)) or []):
                if tx: cm.append((float(ls or 0), str(nk or un or ''), str(tx)[:120])); WU[str(nk or un or '')] = str(un or '')
        except Exception: cm = []
        out = []; cats = [c for c, _ in self.PF_CATS]
        ASK = [(c, _re.compile(p)) for c, p in self.PF_ASK]
        SELF = _re.compile(self.PF_SELF)
        import bisect as _bs                                                    # V1.3.12 用二分搜尋找前後文（留言很多的場次也快）
        cm.sort(key=lambda z: z[0]); CT = [z[0] for z in cm]; ST = [z[0] for z in subs]; JT = [z[0] for z in J]
        def rng(T, L, a, b): return L[_bs.bisect_left(T, a):_bs.bisect_right(T, b)]
        def ctx_subs(t, a=-8, b=20): return [[round(s0, 1), s2] for s0, s1, s2 in rng(ST, subs, t + a, t + b)][:6]
        def ctx_cm(t, a=-60, b=10): return [[round(c0, 1), c1, c2] for c0, c1, c2 in rng(CT, cm, t + a, t + b)][-6:]
        # 1) 主播自己講（字幕一句以「我」開頭、有具體的值）
        for s0, s1, t in J:
            m_ = _re.search(r'^.{0,4}我(?:們|们)家(?:是)?(?:住)?在?(' + '|'.join(self.PF_PLACES) + ')', t)   # V1.3.28「我們家住在新北」
            if m_:
                v = self._pf_val('home', m_.group(1))
                if v: out.append(('home', v, 'self', s0, {'sub': ctx_subs(s0), 'cm': ctx_cm(s0, -40, 5)}))
            if len(t) < 3 or len(t) > 60 or not SELF.search(t): continue
            for c in cats:
                if c in ('like',) and not _re.search(r'我最(?:喜歡|喜欢|愛|爱)|我(?:超|很|最|蠻|蛮)?(?:喜歡|喜欢|愛|爱)(?:吃|喝)', t): continue
                if c == 'home' and not _re.search(r'住|老家|家在|出生|長大|长大|.人(?![家氣气])|是.{1,4}的', t): continue   # V1.3.25「我要去台中」不是住台中
                v = self._pf_val(c, t)
                if v:                                                           # V1.3.27「我妹妹是射手座」「我覺得天蠍座的男生…」講的是別人
                    i_ = t.find(re.sub(r'[^\u4e00-\u9fffA-Za-z0-9]', '', str(v))[:2]); pre = t[:i_] if i_ > 0 else t
                    if _re.search(r'覺得|觉得|妹妹|弟弟|哥哥|姊姊|姐姐|媽|妈|爸|朋友|男友|女友|老公|老婆|同學|同学|閨蜜|闺蜜|客人|粉絲|粉丝|他|她|喜歡|喜欢|討厭|讨厌|遇到|最怕', pre.replace('覺得我', '').replace('觉得我', '')) and c != 'like': continue
                    out.append((c, v, 'self', s0, {'sub': ctx_subs(s0), 'cm': ctx_cm(s0, -40, 5)}))
            for c, rx_ in (('height', r'^.{0,4}我(?:才|有|只有|大概)?([0-9]{3}|一百[四五六七八九]十?[一二三四五六七八九]?|一[四五六七八九][0-9一二三四五六七八九])(?:公分|cm)?(?:啦|喔|哦|了)?(?:[，, ]?(?:不要|別|别|不用)再?問.{0,3})?$'),
                           ('age', r'^.{0,4}我(?:才|已經|已经|今年)?([0-9]{2}|[二三四]十[一二三四五六七八九]?|十[六七八九])(?:了|啦|喔|哦)+$')):   # V1.3.27 「我一百五十八啦」「我二十三了啦」
                m_ = _re.search(rx_, t)
                if m_:
                    v = self._pf_bare(c, m_.group(1))
                    if v: out.append((c, v, 'self', s0, {'sub': ctx_subs(s0), 'cm': ctx_cm(s0, -40, 5)}))
        # 2) 觀眾問 → 主播 90 秒內回（字幕裡有那一類的值）
        last_ask = {}; AK = Counter(); AKS = {}
        for c0, nk, tx in cm:
            for c, rx in ASK:
                if not rx.search(tx) or not _re.search(r'你|妳|主播|姊|姐|寶|宝|妹', tx): continue
                AK[c] += 1                                                      # V1.3.15 觀眾問了幾次（有沒有答都算）
                if len(AKS.setdefault(c, [])) < 2 and (not AKS[c] or c0 - AKS[c][-1][0] > 120): AKS[c].append([round(c0, 1), nk, tx[:40], ctx_subs(c0, 0, 45)[:4]])   # V1.3.35 記下問的那一刻（找不到答案時給你自己聽）
                if c0 - last_ask.get(c, -999) < 60: continue
                for s0, s1, t in rng(JT, J, c0 - 2, c0 + 90):
                    if len(t) > 60: continue
                    v = self._pf_val(c, t) or (self._pf_bare(c, t) if len(t) <= 14 and c in ('height', 'weight', 'age', 'star', 'home') else None)   # 問了身高 → 主播只回「一百六十二啦」也算
                    if not v and c == 'love' and len(t) <= 8 and _re.search(r'男朋友|男友|女朋友|女友|單身|单身', tx):   # V1.3.22 問「有男朋友嗎」→ 回「沒有啦」「有啊」
                        if _re.search(r'沒有|没有|沒啊|没啊|單身|单身', t): v = '單身（回答沒有）'
                        elif _re.match(r'^(?:有啊|有喔|有哦|有呀|有的|當然有|当然有)', t): v = '有男／女朋友'
                    if v and not _re.search(r'你們|你们|大家|哥哥你|寶寶你|宝宝你|他說|她說|他说|她说|我媽|我妈|我爸|我妹|我弟|我哥|我姊|我姐|朋友|男友|女友|老公|老婆|(?<![其吉])他|她|那個人|那个人|別人|别人', t) \
                       and not (c == 'home' and _re.search(r'去|到|玩|朋友|在嗎|在吗|的人|你們|你们', t)):   # V1.3.08 講別人的不算；V1.3.30「我今天去台北玩」不是住台北
                        out.append((c, v, 'qa', s0, {'ask': [round(c0, 1), nk, tx], 'sub': ctx_subs(s0, -10, 15), 'cm': ctx_cm(c0, -20, 5)})); last_ask[c] = c0; break
        # 3) 主播問觀眾（「你們幾歲」「你們生日幾號」）→ 後面 60 秒觀眾打的（「10/10」「我172」）＝那位觀眾的資料
        for s0, s1, t in subs:
            if not _re.search(r'你們|你们|大家|寶寶們|宝宝们|哥哥們|哥哥们', t): continue
            if _re.search(r'猜|我(?:幾歲|几岁|多高|幾公分|几公分|什麼星座|什么星座|的生日|生日|哪裡人|哪里人)', t): continue   # V1.3.43「你們猜猜我幾歲」問的是主播，觀眾打的不是自己的
            for c, rx in ASK:
                if not rx.search(t): continue
                seen = set()
                for c0, nk, tx in rng(CT, cm, s0, s0 + 60):
                    if nk in seen or len(tx) > 30: continue
                    v = self._pf_val(c, tx) or (self._pf_bare(c, tx) if len(tx) <= 8 else None)
                    if v: seen.add(nk); out.append((c, v, 'fan', c0, {'who': nk, 'q': [round(s0, 1), t], 'cm': [[round(c0, 1), nk, tx]], 'sub': ctx_subs(s0, -5, 10)}))
        # 4) 觀眾講自己（「我172」「我10月10號生日」）
        had = {(c, v, (ev or {}).get('who'), round(t)) for c, v, how, t, ev in out if how == 'fan'}
        for c0, nk, tx in cm:
            if len(tx) > 30 or not SELF.search(tx): continue
            for c in ('star', 'bday', 'age', 'height', 'weight', 'blood', 'mbti', 'home', 'job'):
                v = self._pf_val(c, tx)
                if v:                                                           # V1.3.52 跟主播自己說的一樣：「我要去台中」「我媽是射手座」「我覺得主播是…」不算
                    if c == 'home' and (not _re.search(r'住|老家|家在|出生|長大|长大|.人(?![家氣气])|是.{1,4}的', tx) or _re.search(r'去|到|看你|玩', tx)): continue
                    i_ = tx.find(re.sub(r'[^\u4e00-\u9fffA-Za-z0-9]', '', str(v))[:2]); pre = tx[:i_] if i_ > 0 else tx
                    if _re.search(r'覺得|觉得|主播|妳|你|妹妹|弟弟|哥哥|姊姊|姐姐|媽|妈|爸|朋友|男友|女友|老公|老婆|同學|同学|他|她|喜歡|喜欢|討厭|讨厌', pre): continue
                if v and (c, v, nk, round(c0)) not in had: out.append((c, v, 'fan', c0, {'who': nk, 'cm': [[round(c0, 1), nk, tx]], 'sub': ctx_subs(c0, -30, 10)}))
        # 7) V1.3.74 「今天是我生日」「明天我生日」→ 用這場開播的日期＋講的時間算出幾月幾號
        try:
            st_ = None
            for s0, s1, t in J:
                m_ = _re.search(r'(今天|明天|昨天|後天|后天)(?:就)?(?:是)?我(?:的)?生日|我(今天|明天|昨天|後天|后天)(?:就)?(?:是)?生日', t)
                if not m_ or _re.search(r'不是|沒有|没有|是不是|嗎|吗|\?|？', t): continue
                if st_ is None:
                    r_ = self._web_db('SELECT started_at FROM sessions WHERE id=?', (int(sid),)) or []
                    try: st_ = datetime.fromisoformat(str(r_[0][0]).replace('T', ' ')[:19]) if r_ and r_[0][0] else False
                    except Exception: st_ = False
                if not st_: break
                w_ = m_.group(1) or m_.group(2); dd = {'今天': 0, '明天': 1, '昨天': -1, '後天': 2, '后天': 2}.get(w_, 0)
                when = st_ + timedelta(seconds=float(s0)); when = when - timedelta(hours=4) if when.hour < 4 else when   # 半夜 4 點前還算前一天
                x_ = (when + timedelta(days=dd)).date()
                out.append(('bday', f'{x_.month}/{x_.day}', 'self', s0, {'sub': ctx_subs(s0), 'cm': ctx_cm(s0, -40, 5)}))
                break
        except Exception: pass
        # 8) V1.3.75 一堆觀眾在刷「主播生日快樂」（30 分鐘內 6 位以上、其中 3 位有叫主播／姊／寶…），主播那時沒有在「祝某某生日快樂」→ 這場就是生日場
        try:
            if not any(c_ == 'bday' and h_ == 'self' for c_, v_, h_, t_, e_ in out):
                B = [(c0, nk, tx) for c0, nk, tx in cm if _re.search(r'生日快樂|生日快乐|生快|HBD|(?i:happy\s*birthday)', tx)]
                for i_, (c0, nk, tx) in enumerate(B):
                    W_ = [z for z in B[i_:] if z[0] - c0 <= 1800]; U_ = {z[1] for z in W_}
                    if len(U_) < 6: continue
                    if len({z[1] for z in W_ if _re.search(r'主播|姊|姐|寶|宝|妳|你|老婆|女神|公主', z[2])}) < 3: continue
                    if any(_re.search(r'祝.{0,10}生日快樂|祝.{0,10}生日快乐|(?:你|妳)生日', t2) for s2, s3, t2 in rng(JT, J, c0 - 300, c0 + 1800)): break
                    r_ = self._web_db('SELECT started_at FROM sessions WHERE id=?', (int(sid),)) or []
                    st_ = datetime.fromisoformat(str(r_[0][0]).replace('T', ' ')[:19]) if r_ and r_[0][0] else None
                    if not st_: break
                    when = st_ + timedelta(seconds=float(c0)); when = when - timedelta(hours=4) if when.hour < 4 else when
                    out.append(('bday', f'{when.month}/{when.day}', 'hbd', c0, {'sub': ctx_subs(c0, -10, 30), 'cm': [[round(z[0], 1), z[1], z[2]] for z in W_[:6]], 'n': len(U_)}))
                    break
        except Exception: pass
        # 6) V1.3.43 主播說「猜猜我幾歲／什麼星座」→ 觀眾猜 → 主播說「答對了／對！」：答對前 20 秒內那個猜的值＝主播的
        GQ = (('age', r'幾歲|几岁|多大'), ('star', r'星座'), ('height', r'多高|幾公分|几公分'), ('home', r'哪裡人|哪里人|住哪'), ('bday', r'生日|幾月幾號|几月几号'), ('weight', r'幾公斤|几公斤|多重'), ('blood', r'血型'), ('mbti', r'(?i)mbti'))
        for s0, s1, t in J:
            if not _re.search(r'猜', t) or not _re.search(r'猜(?:猜|一下|看看|看)?(?:看)?(?:我|姊|姐|主播)', t): continue
            gc = next((c for c, rx in GQ if _re.search(rx, t)), None)
            if not gc: continue
            for s2, s3, t2 in rng(JT, J, s0 + 3, s0 + 150):
                if _re.search(r'不對|不对|錯|错|不是|差一點|差一点|再猜|接近|很接近', t2) and not _re.search(r'答對|答对|猜對|猜对', t2): continue
                if not _re.search(r'答對|答对|猜對|猜对|賓果|宾果|沒錯|没错|對對對|对对对|^對+[!！啊耶]|^对+[!！啊耶]|恭喜', t2): continue
                v = self._pf_val(gc, t2) or (self._pf_bare(gc, t2) if len(t2) <= 12 else None); who = ''
                if not v:
                    for c0, nk, tx in reversed(rng(CT, cm, s2 - 20, s2 + 1)):
                        if len(tx) > 20: continue
                        v = self._pf_val(gc, tx) or (self._pf_bare(gc, tx) if len(tx) <= 10 else None)
                        if v: who = nk; break
                if v:
                    out.append((gc, v, 'guess', s2, {'q': [round(s0, 1), t], 'sub': ctx_subs(s2, -3, 8), 'cm': [x for x in ctx_cm(s2, -20, 2) if x[1] == who][-3:] if who else []}))
                break
        # 5) V1.3.31 主播講到自己生日（「謝謝你們記得我的生日」「我生日快到了」）→ 前後觀眾打的日期（「10/10」「主播10/10生日快樂」）：2 位以上一樣、或有人明講主播生日
        last5 = -999
        for s0, s1, t in J:
            if s0 - last5 < 300 or not _re.search(r'我的?生日|生日快樂|生日快乐|生日禮物|生日礼物|壽星|寿星|慶生|庆生', t) or _re.search(r'(?:你們|你们|大家|妳|你)(?:的)?生日|(?<![其吉])他|她|朋友|我媽|我妈|我爸', t): continue
            vs = Counter(); who = {}; strong = Counter(); used = []
            for c0, nk, tx in rng(CT, cm, s0 - 120, s0 + 60):
                if len(tx) > 30 or _re.search(r'我|嗎|吗|\?|？|還是|还是|猜', tx): continue
                v = self._pf_val('bday', tx) or (self._pf_bare('bday', tx) if len(tx) <= 10 else None)
                if not v or nk in who.get(v, ()): continue
                who.setdefault(v, set()).add(nk); vs[v] += 1; used.append((c0, nk, tx, v))
                if _re.search(r'主播|妳|你|姊|姐|寶|宝|生日快樂|生日快乐', tx): strong[v] += 1
            if not vs: continue
            v, n = vs.most_common(1)[0]
            if n < 2 and not strong[v]: continue
            if len(vs) > 1 and vs.most_common(2)[1][1] >= n: continue                # 兩個日期一樣多 → 不確定，不記
            last5 = s0
            out.append(('bday', v, 'crowd', s0, {'sub': ctx_subs(s0), 'cm': [[round(c0, 1), nk, tx] for c0, nk, tx, v_ in used if v_ == v][-6:], 'n': n}))
        keep = []; per = Counter(); seen_ = set()                               # V1.3.12 一場最多：同一個答案 3 筆、同一位觀眾同一類 1 筆、自己說／問答各 40、觀眾 60（不讓檔案越長越大）
        for c, v, how, t, ev in out:
            k1 = (how, c, v) if how != 'fan' else (how, c, (ev or {}).get('who'))
            if k1 in seen_ and (how == 'fan' or per[k1] >= 3): continue
            if per[how] >= (60 if how == 'fan' else 40): continue
            seen_.add(k1); per[k1] += 1; per[how] += 1; keep.append((c, v, how, t, ev))
        self.__dict__['_pf_ak'] = dict(AK); self.__dict__['_pf_aks'] = AKS
        return keep

    def _pf_load(self, u):
        C = self.__dict__.setdefault('_pf_c', {}); k = str(u).lower()          # V1.3.16 記憶體裡最多留 12 位（每次改都已經存檔，丟掉也不會掉資料）
        if k in C: C[k] = C.pop(k); return C[k]
        while len(C) >= 12: C.pop(next(iter(C)))
        try: d = json.loads(self._pf_path(u).read_text(encoding='utf-8'))
        except Exception: d = {}
        d.setdefault('done', {}); d.setdefault('f', []); d.setdefault('mark', {}); d.setdefault('man', {})
        C[k] = d; return d

    def _pf_save(self, u):
        d = self._pf_load(u); p = self._pf_path(u)
        try:                                                                    # V1.3.16 別的地方剛存的 ✔✖✏ 不要被蓋掉（合併）
            o_ = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
            for k_ in ('mark', 'man'):
                for kk, vv in (o_.get(k_) or {}).items(): d[k_].setdefault(kk, vv)
        except Exception: pass
        try:
            p.parent.mkdir(parents=True, exist_ok=True); tp = p.with_suffix('.tmp'); tp.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8'); os.replace(str(tp), str(p))
        except Exception: pass

    def _pf_work(self, only_u, max_n):
        S = self.__dict__.setdefault('_pf_s', {'t': 0, 'busy': False, 'n': 0, 'last': ''}); t_end = time.time() + 300; n = 0
        try:
            since = datetime.fromtimestamp(time.time() - 60 * 86400).strftime('%Y-%m-%d')
            if only_u: rows = self._web_db('SELECT id, username FROM sessions WHERE username=? COLLATE NOCASE AND ended_at IS NOT NULL AND started_at >= ? ORDER BY id DESC', (only_u, since)) or []
            else:
                try: mon = {str(x).lower() for x in (list(self.engines) or self._roster_ids())}
                except Exception: mon = set()
                rows = [r for r in (self._web_db('SELECT id, username FROM sessions WHERE ended_at IS NOT NULL AND started_at >= ? ORDER BY id DESC', (since,)) or []) if str(r[1]).lower() in mon]
            if not only_u:                                                      # V1.3.09 幾乎沒人在播（白天）一輪多做一點
                try:
                    if sum(1 for v_ in (getattr(self, 'engine_status', {}) or {}).values() if v_ == 'LIVE') <= 3: max_n = max(max_n, 90)
                except Exception: pass
            CL = self.__dict__.setdefault('_pf_clean', {}); jw_t = 0.0; pend = {}   # V1.3.53 先挑有字幕的場次、整位都做完的主播不再讀檔（以前每一輪每一場都讀一次主播檔）
            for sid, u in rows:
                try:
                    if _stt_sub_path(int(sid)).exists(): pend.setdefault(u, []).append(int(sid))
                except Exception: pass
            todo = []
            for u, sids in pend.items():
                key = (len(sids), max(sids), self.PF_V)
                if CL.get(str(u).lower()) == key: continue
                d = self._pf_load(u); t_ = [s_ for s_ in sids if int(d['done'].get(str(s_)) or 0) < self.PF_V]
                if not t_: CL[str(u).lower()] = key
                todo += [(s_, u) for s_ in t_]
                if len(todo) >= max_n * 3: break
            todo.sort(key=lambda z: -z[0])
            for sid, u in todo:
                if n >= max_n or time.time() > t_end or _app_closing(): break
                d = self._pf_load(u)
                if int(d['done'].get(str(sid)) or 0) >= self.PF_V: continue
                if not only_u and time.time() - jw_t > 20:                      # 「電腦忙嗎」20 秒問一次就好
                    jw_t = time.time()
                    try:
                        if self._jh_why_not(): break                            # 電腦忙、C 槽吃緊…：下一輪再做
                    except Exception: pass
                t0_ = time.time()
                try: R = self._pf_session(int(sid), u)
                except Exception as ex: R = None; S['last'] = f'#{sid} {ex}'
                if R is None:                                                   # 還沒有字幕：之後再看（不記 done）
                    continue
                d['f'] = [x for x in d['f'] if int(x.get('sid') or 0) != int(sid)]
                WU = self.__dict__.get('_pf_wu') or {}
                try: y_ = str((self._web_db('SELECT started_at FROM sessions WHERE id=?', (int(sid),)) or [['']])[0][0] or '')[:4]   # V1.3.39 哪一年講的（年紀用）
                except Exception: y_ = ''
                if not re.fullmatch(r'(?:19|20)\d\d', y_ or ''): y_ = ''
                for c, v, how, t, ev in R:
                    if how == 'fan' and isinstance(ev, dict) and WU.get(ev.get('who')): ev['wu'] = WU[ev['who']]
                    import hashlib
                    d['f'].append({'id': hashlib.md5(f'{sid}:{c}:{v}:{how}:{round(t)}'.encode('utf-8')).hexdigest()[:10], 'c': c, 'v': v, 'how': how, 'sid': int(sid), 't': round(t, 1), 'ev': ev, **({'y': y_} if y_ else {})})
                ak_ = self.__dict__.get('_pf_ak') or {}
                if ak_: d.setdefault('ask', {})[str(sid)] = ak_
                else: d.setdefault('ask', {}).pop(str(sid), None)
                aks_ = self.__dict__.get('_pf_aks') or {}
                if aks_: d.setdefault('aks', {})[str(sid)] = aks_
                else: d.setdefault('aks', {}).pop(str(sid), None)
                d['done'][str(sid)] = self.PF_V; self._pf_save(u); n += 1
                S['ms'] = round((S.get('ms') or 0) * 0.8 + (time.time() - t0_) * 1000 * 0.2) if S.get('ms') else round((time.time() - t0_) * 1000); S['tot'] = int(S.get('tot') or 0) + 1   # V1.3.36 一場平均花幾毫秒（LOG 看）
                time.sleep(min(3.0, max(0.2, time.time() - t0_)))                # V1.3.36 算多久就休息多久（最多一半時間在算，不搶主程式）
            S['n'] = n
        except Exception as ex: S['last'] = str(ex)[:200]
        finally: S['busy'] = False
        return n

    def _pf_info(self, u):
        """主播總覽「🪪 主播資料」：每一類合併（同一個值幾場都講）、證據、時間軸（YouTube／本機）、你標的 ✔✖✏."""
        u = str(u or '').strip().lstrip('@')
        if not u: return {'ok': False}
        d = self._pf_load(u); M = d['mark']; MAN = d['man']
        try: lab = {int(x['id']): x for x in self._web_sessions(n=100000, u=u)}
        except Exception: lab = {}
        RC = {}
        def at(sid, t):
            o = {'yt': ''}
            try: o['yt'] = self._yt_at(sid, max(0.0, float(t) - 6))           # 早 6 秒開始（聽得到前因後果）
            except Exception: pass
            x = lab.get(int(sid)) or {}
            o['start'] = x.get('start') or ''; o['lab'] = self._sid_label(int(sid)) if lab else f'#{sid}'
            try:                                                                # 本機影片：第幾個檔、檔內幾秒（小浮窗沒有 YouTube 時用）
                R_ = RC.get(int(sid))
                if R_ is None: R_ = RC[int(sid)] = (self._hist_ranges(int(sid)) or [], [Path(str(p_)).name for p_ in (self._vb_index().get(int(sid)) or [])])
                for ra, rb, nm, off in R_[0]:
                    if ra - 1 <= float(t) <= rb and nm in R_[1]: o['k'] = R_[1].index(nm); o['pos'] = round(float(off) + max(0.0, float(t) - 6 - ra), 1); break
            except Exception: pass
            return o
        G = {}; F = {}
        for x in d['f']:
            if M.get(x['id']) == 'no': continue
            if x['how'] == 'fan':
                who = str((x.get('ev') or {}).get('who') or '?'); F.setdefault(who, []).append(x); continue
            v_ = self._pf_agek(x['v'], x.get('y') or str((lab.get(int(x['sid'])) or {}).get('start') or '')[:4]) if x['c'] == 'age' else x['v']   # V1.3.39 年紀換成「現在約幾歲」再合併
            g = G.setdefault(x['c'], {}); g.setdefault(v_, []).append(x)
        cats = []
        for c, lb in self.PF_CATS:
            vals = []
            for v, L in (G.get(c) or {}).items():
                ss = len({y['sid'] for y in L}); ok = any(M.get(y['id']) == 'ok' for y in L)
                sc = ss * 2 + sum(1.5 if y['how'] == 'self' else 1.0 for y in L) + (100 if ok else 0)
                L = sorted(L, key=lambda y: (-(M.get(y['id']) == 'ok'), -y['sid'], y['t']))[:12]
                ev_ = [{**y, **at(y['sid'], y['t']), 'm': M.get(y['id'], '')} for y in L]
                ids_ = [y['id'] for y in (G.get(c) or {}).get(v, [])]
                vals.append({'ids': ids_, 'v': v, 'ss': ss, 'n': len(L), 'ok': ok, 'sc': round(sc, 1), 'last': max((str(e_.get('start') or '') for e_ in ev_), default='')[:10], 'ev': ev_})   # V1.3.19 最近一次哪天講的
            vals.sort(key=lambda z: (z['last'], z['sc']) if c == 'news' else (z['sc'],), reverse=True)   # 近況照日期（新的先），其他照講過幾場
            if vals or MAN.get(c): cats.append({'c': c, 'lab': lb, 'man': MAN.get(c, ''), 'vals': vals[:8 if c == 'news' else 5]})
        try:                                                                    # V1.3.32 有生日 → 推算星座（沒找到星座就補上；對不上就提醒）
            CB = {c_['c']: c_ for c_ in cats}; bd = CB.get('bday'); bv = bd and (bd['man'] or (bd['vals'][0]['v'] if bd['vals'] else ''))
            zs = self._pf_zod(bv) if bv else ''
            if zs:
                st = CB.get('star')
                if not st: cats.insert(0, {'c': 'star', 'lab': dict(self.PF_CATS)['star'], 'man': '', 'vals': [], 'der': zs, 'derf': bv})
                else:
                    sv = st['man'] or (st['vals'][0]['v'] if st['vals'] else '')
                    if sv and sv != zs: st['clash'] = f'生日 {bv} 推算是{zs}'
            n_ = self._pf_bdsoon(bv) if bv else None                            # V1.3.40 生日快到了
            if n_ is not None and n_ <= 30 and bd: bd['soon'] = n_
        except Exception: pass
        fans = []
        for who, L in F.items():
            byc = {}
            for y in L: byc.setdefault(y['c'], {}).setdefault(y['v'], []).append(y)
            items = [{'c': c, 'lab': dict(self.PF_CATS).get(c, c), 'v': v, 'n': len(Y), 'ev': [{**y, **at(y['sid'], y['t']), 'm': M.get(y['id'], '')} for y in sorted(Y, key=lambda y: -y['sid'])[:4]]}
                     for c, V in byc.items() for v, Y in V.items()]
            fans.append({'who': who, 'items': sorted(items, key=lambda z: -z['n']), 'n': len(L)})
        try: FD = self._pf_fandia(u)
        except Exception: FD = {}
        for f_ in fans: f_['dia'] = int(FD.get(f_['who']) or 0)
        fans.sort(key=lambda z: (-z['dia'], -z['n']))                            # V1.3.08 送比較多的大哥排前面
        S = self.__dict__.get('_pf_s') or {}
        try: nsub = sum(1 for s in lab if _stt_sub_path(int(s)).exists())
        except Exception: nsub = 0
        try: nosub = [int(s) for s in sorted(lab, reverse=True)[:30] if not _stt_sub_path(int(s)).exists()][:5]   # V1.3.57 最近還沒字幕的（給「排去轉字幕」按鈕）
        except Exception: nosub = []
        AKc = Counter()
        for v_ in (d.get('ask') or {}).values(): AKc.update(v_)
        have = {c['c'] for c in cats if c['vals'] or c['man']}; LB = dict(self.PF_CATS)
        asked = [[LB.get(c, c), n_, c in have] for c, n_ in AKc.most_common(8) if n_ >= 2]   # V1.3.15 觀眾最常問什麼（有沒有找到答案）
        try:                                                                    # V1.3.35 還沒找到答案的：列出觀眾問的那幾刻（最近 6 場），點 ▶ 自己聽主播怎麼回，再 ✏ 填
            AQ = d.get('aks') or {}
            for a_ in asked:
                if a_[2]: continue
                c_ = next((k for k, l in self.PF_CATS if l == a_[0]), '')
                L_ = []
                for sid_ in sorted(AQ, key=lambda z: -int(z)):
                    for q_ in (AQ[sid_].get(c_) or []):
                        t_, nk_, tx_ = q_[:3]
                        L_.append({'c': c_, 'sid': int(sid_), 't': t_, 'id': '', 'how': 'ask', 'v': a_[0].split(' ')[-1], 'm': '', 'ev': {'ask': [t_, nk_, tx_], 'sub': q_[3] if len(q_) > 3 else [], 'cm': []}, **at(int(sid_), t_ + 6)})
                    if len(L_) >= 6: break
                a_.append(L_[:6]); a_.append(c_)
        except Exception: pass
        return {'ok': True, 'u': u, 'asked': asked, 'cats': cats, 'fans': fans[:40], 'done': len(d['done']), 'sessions': len(lab), 'subs': nsub, 'nosub': nosub, 'allc': [[c_, l_] for c_, l_ in self.PF_CATS if c_ != 'news'], 'busy': bool(S.get('busy'))}

    def _pf_agek(self, v, y):
        """V1.3.39 年紀：「25 歲」（那場是哪一年講的）、「88 年次」、「1998 年生」→ 都換成「約 N 歲」（照出生年算到今年），不同時間講的才合得起來."""
        try:
            v = str(v); now = datetime.now().year
            try: y = int(str(y)[:4]) if y else now
            except Exception: y = now
            m = re.match(r'(\d+) 歲', v)
            if m: by = y - int(m.group(1))
            elif re.match(r'(\d+) 年次', v): by = 1911 + int(re.match(r'(\d+)', v).group(1))
            elif re.match(r'(\d{4}) 年生', v): by = int(v[:4])
            else: return v
            a = now - by
            return f'約 {a} 歲' if 10 <= a <= 80 else v
        except Exception: return v

    def _pf_zod(self, bv):
        """V1.3.32「10/10」→ 天秤座."""
        try:
            m, d = [int(x) for x in str(bv).split('/')[:2]]
            E = ((20, '水瓶座'), (19, '雙魚座'), (21, '牡羊座'), (20, '金牛座'), (21, '雙子座'), (22, '巨蟹座'), (23, '獅子座'), (23, '處女座'), (23, '天秤座'), (24, '天蠍座'), (23, '射手座'), (22, '摩羯座'))   # 每個月從幾號開始是哪一座
            if not (1 <= m <= 12 and 1 <= d <= 31): return ''
            return E[m - 1][1] if d >= E[m - 1][0] else E[m - 2][1]
        except Exception: return ''

    def _pf_all(self):
        """V1.3.50 主播資料表：監控中每位主播每一類最多人講（或你 ✔／✏）的值. 每個檔照修改時間快取，沒變不重讀."""
        C = self.__dict__.setdefault('_pf_ac', {}); out = []
        try: ids = list(self._roster_ids() or [])
        except Exception: ids = []
        cats = [c for c, _ in self.PF_CATS]
        for u in ids[:3000]:
            try:
                p = self._pf_path(u)
                try: mt = p.stat().st_mtime
                except Exception: continue
                c_ = C.get(p.name)
                if not c_ or c_[0] != mt:
                    d = json.loads(p.read_text(encoding='utf-8')); M = d.get('mark') or {}; MAN = d.get('man') or {}; G = {}
                    for x in d.get('f') or []:
                        if x.get('how') == 'fan' or M.get(x.get('id')) == 'no' or x.get('c') == 'news': continue
                        v = self._pf_agek(x['v'], x.get('y')) if x.get('c') == 'age' else x.get('v')
                        g = G.setdefault(x['c'], {}).setdefault(v, [set(), False]); g[0].add(x.get('sid')); g[1] = g[1] or M.get(x.get('id')) == 'ok'
                    top = {}
                    for c in cats:
                        if MAN.get(c): top[c] = [MAN[c], 1, 9]; continue
                        V = G.get(c)
                        if V:
                            v, (ss, ok) = max(V.items(), key=lambda kv: (kv[1][1], len(kv[1][0])))
                            top[c] = [v, 2 if ok else 0, len(ss)]
                    if 'star' not in top and 'bday' in top:
                        z = self._pf_zod(top['bday'][0])
                        if z: top['star'] = [z, 0, 0]
                    c_ = C[p.name] = (mt, top)
                if c_[1]: out.append({'u': u, 'name': self.streamer_names.get(u, u), 'pf': c_[1], **({'live': 1} if (getattr(self, 'engine_status', {}) or {}).get(u) == 'LIVE' else {})})
            except Exception: continue
        for r in out:
            b = (r['pf'].get('bday') or [''])[0]; n_ = self._pf_bdsoon(b) if b else None
            if n_ is not None: r['bd'] = n_
        return {'ok': True, 'cats': [[c, l] for c, l in self.PF_CATS if c != 'news'], 'rows': out}

    def _pf_news(self, days):
        """V1.3.54 📰 主播近況：監控中的主播最近 N 天講到的近況／計畫（「下禮拜要去日本」「最近感冒」），新的在上面；每筆可開小視窗."""
        C = self.__dict__.setdefault('_pf_nc', {}); L = []
        try: ids = list(self._roster_ids() or [])
        except Exception: ids = []
        for u in ids[:3000]:
            try:
                p = self._pf_path(u)
                try: mt = p.stat().st_mtime
                except Exception: continue
                c_ = C.get(p.name)
                if not c_ or c_[0] != mt:
                    d = json.loads(p.read_text(encoding='utf-8')); M = d.get('mark') or {}
                    c_ = C[p.name] = (mt, [dict(x, m=M.get(x.get('id'), '')) for x in (d.get('f') or []) if x.get('c') == 'news' and x.get('how') != 'fan' and M.get(x.get('id')) != 'no'])
                L += [dict(x, u=u) for x in c_[1]]
            except Exception: continue
        if not L: return {'ok': True, 'items': []}
        sids = sorted({int(x['sid']) for x in L}, reverse=True)[:400]; info = {}
        for i in range(0, len(sids), 200):
            part = sids[i:i + 200]
            try:
                for sid_, st_ in self._web_db(f'SELECT id, started_at FROM sessions WHERE id IN ({",".join("?" * len(part))})', tuple(part)) or []: info[int(sid_)] = str(st_ or '')[:16].replace('T', ' ')
            except Exception: pass
        since = (datetime.now() - timedelta(days=int(days or 14))).strftime('%Y-%m-%d')
        L = [x for x in L if info.get(int(x['sid']), '') >= since]
        L.sort(key=lambda x: (info.get(int(x['sid']), ''), x.get('t') or 0), reverse=True)
        seen = set(); out = []
        for x in L:
            k = (x['u'].lower(), x['v'])
            if k in seen: continue
            seen.add(k)
            o = {'id': x['id'], 'u': x['u'], 'name': self.streamer_names.get(x['u'], x['u']), 'v': x['v'], 'c': 'news', 'how': x.get('how'), 'sid': int(x['sid']), 't': x.get('t') or 0, 'ev': x.get('ev') or {}, 'm': x.get('m', ''), 'start': info.get(int(x['sid']), '')}
            try: o['yt'] = self._yt_at(o['sid'], max(0.0, float(o['t']) - 6))
            except Exception: o['yt'] = ''
            out.append(o)
            if len(out) >= 80: break
        return {'ok': True, 'items': out, 'days': int(days or 14)}

    def _pf_review(self, n):
        """V1.3.71 全部主播一起審：每位主播每一類最多人講、還沒 ✔／✏ 的那個答案，挑一筆證據（講過越多場越前面）."""
        try: ids = list(self._roster_ids() or [])
        except Exception: ids = []
        LB = dict(self.PF_CATS); cand = []; RC = self.__dict__.setdefault('_pf_rvc', {})   # V1.3.77 每個檔照修改時間快取
        for u in ids[:3000]:
            try:
                p = self._pf_path(u)
                try: mt = p.stat().st_mtime
                except Exception: continue
                if RC.get(p.name, (None,))[0] == mt: cand += RC[p.name][1]; continue
                c0_ = len(cand)
                d = json.loads(p.read_text(encoding='utf-8')); M = d.get('mark') or {}; MAN = d.get('man') or {}; G = {}
                for x in d.get('f') or []:
                    c = x.get('c')
                    if x.get('how') == 'fan' or c == 'news' or M.get(x.get('id')) == 'no' or MAN.get(c): continue
                    v = self._pf_agek(x['v'], x.get('y')) if c == 'age' else x.get('v')
                    G.setdefault(c, {}).setdefault(v, []).append(x)
                for c, V in G.items():
                    if any(M.get(y.get('id')) == 'ok' for L_ in V.values() for y in L_): continue
                    v, L_ = max(V.items(), key=lambda kv: len({y.get('sid') for y in kv[1]}))
                    rep = max(L_, key=lambda y: (y.get('how') == 'self', int(y.get('sid') or 0)))
                    cand.append((len({y.get('sid') for y in L_}), u, c, v, rep, [y['id'] for y in L_]))
                have_ = set(G) | {c for c, v in MAN.items() if v}                 # V1.3.80 觀眾常問、還沒有答案的也排進來（聽了 ✏ 填）
                AKc = Counter()
                for v_ in (d.get('ask') or {}).values(): AKc.update(v_)
                for c, k_ in AKc.most_common(3):
                    if k_ < 3 or c in have_ or c == 'news': continue
                    q_ = next(((int(sid_), q) for sid_ in sorted(d.get('aks') or {}, key=lambda z: -int(z)) for q in ((d['aks'][sid_] or {}).get(c) or [])[:1]), None)
                    if q_: cand.append((min(k_, 9) / 10.0, u, c, '？', {'id': '', 'sid': q_[0], 't': q_[1][0], 'how': 'ask', 'ev': {'ask': q_[1][:3], 'sub': q_[1][3] if len(q_[1]) > 3 else []}}, []))
                RC[p.name] = (mt, cand[c0_:])
            except Exception: continue
        cand.sort(key=lambda z: -z[0]); out = []
        for ss, u, c, v, x, ids_ in cand[:n]:
            o = {'id': x['id'], 'ids': ids_, 'u': u, 'c': c, 'v': f"{self.streamer_names.get(u, u)}：{LB.get(c, c).split(' ')[0]} {v}" if v != '？' else f"{self.streamer_names.get(u, u)}：{LB.get(c, c)}？（觀眾常問、還沒答案）", 'how': x.get('how'), 'sid': int(x['sid']), 't': x.get('t') or 0, 'ev': x.get('ev') or {}, 'm': '', 'ss': ss}
            try: o['yt'] = self._yt_at(o['sid'], max(0.0, float(o['t']) - 6))
            except Exception: o['yt'] = ''
            try:
                r_ = self._web_db('SELECT started_at FROM sessions WHERE id=?', (o['sid'],)) or []
                o['start'] = str((r_[0][0] if r_ else '') or '')[:16].replace('T', ' ')
            except Exception: o['start'] = ''
            out.append(o)
        return {'ok': True, 'items': out, 'total': len(cand)}

    def _pf_news1(self, u, days):
        """V1.3.67 直播間那一行用：這位最近 N 天最新的一則近況（沒有就 None）. 跟 _pf_news 共用每檔快取."""
        try:
            p = self._pf_path(u); mt = p.stat().st_mtime; C = self.__dict__.setdefault('_pf_nc', {}); c_ = C.get(p.name)
            if not c_ or c_[0] != mt:
                d = json.loads(p.read_text(encoding='utf-8')); M = d.get('mark') or {}
                c_ = C[p.name] = (mt, [dict(x, m=M.get(x.get('id'), '')) for x in (d.get('f') or []) if x.get('c') == 'news' and x.get('how') != 'fan' and M.get(x.get('id')) != 'no'])
            if not c_[1]: return None
            x = max(c_[1], key=lambda z: (int(z.get('sid') or 0), z.get('t') or 0))
            r_ = self._web_db('SELECT started_at FROM sessions WHERE id=?', (int(x['sid']),)) or []
            st = str((r_[0][0] if r_ else '') or '')[:16].replace('T', ' ')
            if not st or st[:10] < (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d'): return None
            return {'v': x['v'], 'start': st, 'sid': int(x['sid']), 't': x.get('t') or 0}
        except Exception: return None

    def _pf_sid(self, u, sid):
        """V1.3.48 回放頁：這一場找到的主播資料（不含你標 ✖ 的、不含觀眾自己的），照時間排."""
        try:
            u = str(u or '').strip().lstrip('@'); sid = int(sid or 0)
            if not u or not sid: return {'ok': True, 'items': []}
            if not self._pf_path(u).exists(): return {'ok': True, 'items': []}
            d = self._pf_load(u); M = d['mark']; LB = dict(self.PF_CATS); L = []
            for x in d['f']:
                if int(x.get('sid') or 0) != sid or x.get('how') == 'fan' or M.get(x['id']) == 'no': continue
                L.append({'id': x['id'], 'c': x['c'], 'lab': LB.get(x['c'], x['c']), 'v': x['v'], 'how': x['how'], 't': x['t'], 'm': M.get(x['id'], '')})
            L.sort(key=lambda z: z['t'])
            return {'ok': True, 'items': L[:40], 'done': str(sid) in d['done']}
        except Exception as ex: return {'ok': False, 'message': str(ex)[:120]}

    def _pf_bd_live(self, u):
        """V1.3.44 主播開播時：主播資料說今天（或明天）生日 → 狀態列＋LOG 提醒一次（讀檔在背景）."""
        def wk():
            try:
                bv = next((str(x[1]) for x in (self._pf_quick0(u) or []) if '生日' in str(x[0])), '')
                n_ = self._pf_bdsoon(bv) if bv else None
                if n_ is None or n_ > 1: return
                k_ = f'{u}:{datetime.now():%Y%m%d}'; D = self.__dict__.setdefault('_pf_bdn', set())
                if k_ in D: return
                D.add(k_); m_ = f"🎂 {self.streamer_names.get(u, u)}（@{u}）開播了：主播資料說{'今天' if n_ == 0 else '明天'}是主播生日（{bv}），禮物可能會比較多"
                self._wd_log(m_); self._ui_call.emit(lambda: self.statusBar().showMessage(m_, 20000))
            except Exception: pass
        threading.Thread(target=wk, name='TikLiveProfBd', daemon=True).start()

    def _pf_bdsoon(self, bv):
        """V1.3.40 生日「12/10」→ 還有幾天（今天＝0）；看不懂回 None."""
        try:
            m, d = [int(x) for x in str(bv).split('/')[:2]]; t = datetime.now().date()
            for yy in (t.year, t.year + 1):
                try: x = t.replace(year=yy, month=m, day=d)
                except ValueError: x = t.replace(year=yy, month=3, day=1) if (m, d) == (2, 29) else None
                if x and x >= t: return (x - t).days
        except Exception: pass
        return None

    def _pf_quick(self, u):
        """V1.3.40 外面包一層：生日 30 天內加「再 N 天」（每次算，不進快取）."""
        out = self._pf_quick0(u)
        try:
            o2 = []
            for x in out:
                if '生日' in str(x[0]):
                    n_ = self._pf_bdsoon(x[1])
                    if n_ is not None and n_ <= 30: x = [x[0], f"{x[1]}（{'今天生日 🎉' if n_ == 0 else f'再 {n_} 天'}）"] + list(x[2:])
                o2.append(x)
            return o2
        except Exception: return out

    def _pf_quick0(self, u):
        """V1.3.08 主播長按選單用：每一類最多人講（或你 ✔／✏）的那個值，最多 5 項（只讀記憶體裡的，不查資料庫）.
        V1.3.24 另外記一份「檔案時間 → 結果」：選主播、主播清單一次問很多位時不用每位都整份讀進來."""
        QC = self.__dict__.setdefault('_pf_qc', {}); k_ = str(u).lower()
        try: mt = self._pf_path(u).stat().st_mtime
        except Exception: mt = 0
        if k_ not in (self.__dict__.get('_pf_c') or {}):
            c_ = QC.get(k_)
            if c_ and c_[0] == mt: return c_[1]
            if not mt: QC[k_] = (0, []); return []
        d = self._pf_load(u); M = d['mark']; MAN = d['man']; G = {}
        for x in d['f']:
            if x.get('how') == 'fan' or M.get(x['id']) == 'no': continue
            v_ = self._pf_agek(x['v'], x.get('y')) if x['c'] == 'age' else x['v']   # V1.3.39
            g = G.setdefault(x['c'], {}).setdefault(v_, [set(), False]); g[0].add(x['sid']); g[1] = g[1] or M.get(x['id']) == 'ok'
        out = []
        for c, lb in self.PF_CATS:
            if c == 'news': continue                                            # 近況不放在一行摘要裡
            if MAN.get(c): out.append([lb, MAN[c], 0, 1]); continue
            if G.get(c):
                v, (ss, ok) = max(G[c].items(), key=lambda kv: (kv[1][1], len(kv[1][0])))
                out.append([lb, v, len(ss), int(ok)])
        QC[k_] = (mt, out[:5])
        return out[:5]

    def _pf_fandia(self, u):
        """V1.3.08 「觀眾自己說的」旁邊寫他送過這位多少鑽（60 天，照暱稱；10 分鐘快取）."""
        C = self.__dict__.setdefault('_pf_fd', {}); k = str(u).lower(); c = C.get(k)
        if c and time.time() - c[0] < 600: return c[1]
        out = {}
        try:
            S = [x for x in self._web_sessions(n=100000, u=u) if x.get('ts') and time.time() - x['ts'] < 60 * 86400]; ids = [int(x['id']) for x in S]
            for i in range(0, len(ids), 400):
                part = ids[i:i + 400]
                for nk, dia in self._web_db(f'SELECT nickname, COALESCE(SUM(diamonds),0) FROM gifts WHERE session_id IN ({",".join("?" * len(part))}) GROUP BY nickname', tuple(part)) or []:
                    if nk: out[str(nk)] = out.get(str(nk), 0) + int(dia or 0)
        except Exception: pass
        C[k] = (time.time(), out); return out

    def _pf_fan(self, wu):
        """V1.3.13 送禮者頁：這位觀眾（帳號）在各個直播間自己說過的資料（全部主播的主播資料裡找；5 分鐘快取一份索引）."""
        wu = str(wu or '').strip().lstrip('@').lower()
        C = self.__dict__.get('_pf_fx')
        if not C or time.time() - C[0] > 300:
            idx = {}; pd = Path(PACKAGE_ROOT) / '_DB_SSD' / 'prof'; FC = self.__dict__.setdefault('_pf_fxf', {})   # V1.3.55 每個檔照修改時間快取（沒變的不重讀）
            for f in (list(pd.glob('*.json')) if pd.exists() else [])[:2000]:
                try:
                    mt = f.stat().st_mtime; c_ = FC.get(f.name)
                    if not c_ or c_[0] != mt:
                        d = json.loads(f.read_text(encoding='utf-8')); M = d.get('mark') or {}; host = f.stem
                        c_ = FC[f.name] = (mt, [{**x, 'host': host} for x in (d.get('f') or []) if x.get('how') == 'fan' and (x.get('ev') or {}).get('wu') and M.get(x.get('id')) != 'no'])
                except Exception: continue
                for x in c_[1]: idx.setdefault(str(x['ev']['wu']).lower(), []).append(x)
            C = (time.time(), idx); self.__dict__['_pf_fx'] = C
        L = sorted(C[1].get(wu) or [], key=lambda y: (-int(y.get('sid') or 0), y.get('t') or 0))[:60]
        lab = dict(self.PF_CATS); out = []
        for y in L:
            o = {**y, 'lab': lab.get(y['c'], y['c'])}
            try: o['yt'] = self._yt_at(y['sid'], max(0.0, float(y['t']) - 6))
            except Exception: o['yt'] = ''
            try:
                r_ = self._web_db('SELECT username, started_at FROM sessions WHERE id=?', (int(y['sid']),)) or []
                if r_: o['hu'] = str(r_[0][0]); o['hn'] = self.streamer_names.get(str(r_[0][0]), str(r_[0][0])); o['start'] = str(r_[0][1] or '')[:16].replace('T', ' ')
            except Exception: pass
            out.append(o)
        return {'ok': True, 'u': wu, 'items': out}

    def _pf_mark(self, u, fid, m):
        """✔ ok／✖ no／清掉 ''（對一筆證據）."""
        d = self._pf_load(u)
        for f_ in (fid if isinstance(fid, list) else [fid])[:500]:              # V1.3.20 一次標很多筆（整個答案都不對）
            d['mark'][str(f_)] = m if m in ('ok', 'no') else ''                  # 清掉＝記成空的（存檔合併時才不會被舊的蓋回來）
        self._pf_save(u); return {'ok': True}

    def _pf_now(self, u):
        """「🔄 現在整理這位」：背景只做這位（最多 200 場），不等 10 分鐘一輪."""
        S = self.__dict__.setdefault('_pf_s', {'t': 0, 'busy': False, 'n': 0, 'last': ''})
        if S['busy']: return {'ok': True, 'message': '正在整理中，等一下再按重新整理'}
        S['busy'] = True
        threading.Thread(target=lambda: self._pf_work(only_u=str(u), max_n=200), daemon=True, name='TikLiveProf').start()
        return {'ok': True, 'message': '開始整理這位的字幕和留言（背景，不影響錄影）'}

    def _pfx_pkg(self):
        S = self._pfx_S(); d = S.get('dev') or {}
        if d.get('pkg'): return d['pkg']
        T = self._pfx_tools()                                                    # V1.1.72 還沒查到（剛開機系統沒準備好）→ 現在再查一次，查到就記住
        if T and d.get('st') == 'ok' and d.get('serial'):
            for pk in self.PFX_PKGS:
                rc, out = self._pfx_sh(T[0], d['serial'], 'pm path ' + pk, 10)
                if 'package:' in out: d['pkg'] = pk; d['tiktok'] = True; return pk
        return self.PFX_PKG

    def _pfx_S(self):
        app = QApplication.instance(); S = getattr(app, '_tlm_pfx', None) if app is not None else None
        if not isinstance(S, dict):
            S = {'gen': 0, 'log': [], 'dev': {'st': 'none'}, 'cur': None, 'proc': None, 'man': None}
            try: app._tlm_pfx = S
            except Exception: self.__dict__['_tlm_pfx_local'] = S
        return S

    def _pfx_cfg(self):
        d = {'auto': False, 'users': [], 'temp_stop': 46, 'temp_ok': 41, 'mbps': 8, 'max_size': 1920, 'off_grace': 90, 'pre': 2, 'post': 12, 'min': 10, 'big': 2000, 'rb_on': True, 'bright': 50, 'idle_off': True}
        try: d.update(json.loads(self._pfx_cfg_path().read_text(encoding='utf-8')) or {})
        except Exception: pass
        return d

    def _pfx_log(self, msg):
        S = self._pfx_S(); L = S.setdefault('log', []); L.append([round(time.time()), str(msg)[:300]]); del L[:-80]
        try:
            with open(LOG_DIR / 'update_log.txt', 'a', encoding='utf-8') as fh: fh.write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] 📱 手機錄特效：{str(msg)[:300]}\n')
        except Exception: pass

    def _pfx_tools(self):
        """找 adb.exe／scrcpy.exe（程式資料夾\\tools\\scrcpy\\，整包解壓縮進去也找得到；30 秒快取）."""
        S = self._pfx_S(); c = S.get('tools_c'); now = time.time()
        if c and now - c[0] < 30: return c[1]
        res = None; d = self._pfx_tdir()
        try:
            if d.is_dir():
                a = s = None
                for p in [d] + [x for x in d.iterdir() if x.is_dir()]:
                    if a is None and (p / 'adb.exe').is_file(): a = p / 'adb.exe'
                    if s is None and (p / 'scrcpy.exe').is_file(): s = p / 'scrcpy.exe'
                if a and s: res = (str(a), str(s))
        except Exception: res = None
        S['tools_c'] = (now, res); return res

    def _pfx_run(self, args, timeout):
        try:
            r = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout, **_no_window_kwargs())
            return r.returncode, (r.stdout or b'').decode('utf-8', 'replace')
        except subprocess.TimeoutExpired: return -9, 'timeout'
        except Exception as e: return -1, repr(e)

    def _pfx_scan(self, adb):
        rc, out = self._pfx_run([adb, 'devices', '-l'], 20)
        if rc != 0: return {'st': 'err', 'msg': out.strip()[-200:]}
        devs = []
        for ln in out.splitlines()[1:]:
            ps = ln.split()
            if len(ps) >= 2 and not ln.startswith('*'):
                m_ = re.search(r'model:(\S+)', ln); devs.append({'serial': ps[0], 'st': ps[1], 'model': (m_.group(1).replace('_', ' ') if m_ else '')})
        ok = [x for x in devs if x['st'] == 'device']
        if ok: return dict(ok[0], st='ok', n=len(devs))
        if any(x['st'] == 'unauthorized' for x in devs): return {'st': 'unauth', 'n': len(devs)}
        if devs: return {'st': devs[0]['st'], 'n': len(devs)}
        return {'st': 'none'}

    def _pfx_info(self, adb, ser):
        o = {}
        rc, out = self._pfx_sh(adb, ser, 'dumpsys battery', 10)
        for k, rx in (('bat', r'\blevel:\s*(\d+)'), ('temp', r'\btemperature:\s*(\d+)'), ('plug', r'\bAC powered:\s*(\w+)'), ('usb', r'\bUSB powered:\s*(\w+)')):
            m_ = re.search(rx, out)
            if m_: o[k] = m_.group(1)
        try: o['bat'] = int(o['bat'])
        except Exception: o.pop('bat', None)
        try: o['temp'] = int(o['temp']) / 10.0
        except Exception: o.pop('temp', None)
        rc, out = self._pfx_sh(adb, ser, 'dumpsys power | grep -E "mWakefulness="', 10)
        m_ = re.search(r'mWakefulness=(\w+)', out); o['awake'] = (m_.group(1) == 'Awake') if m_ else None
        rc, out = self._pfx_sh(adb, ser, 'dumpsys window | grep -E "mCurrentFocus|mFocusedApp"', 10)
        m1 = re.search(r'mCurrentFocus=Window\{[^}]*?\s(\S+)\}', out); o['focus'] = m1.group(1) if m1 else ''
        m2 = re.search(r'^([\w.]+)/([\w.$]+)$', o['focus']) or re.search(r'mFocusedApp=.*?\s([\w.]+)/([\w.$]+)', out)
        o['fg'], o['act'] = (m2.group(1), m2.group(2)) if m2 else ('', '')
        return o

    def _pfx_props(self, adb, ser):
        o = {}
        for k, p in (('model', 'ro.product.model'), ('andv', 'ro.build.version.release'), ('miui', 'ro.miui.ui.version.name')):
            rc, out = self._pfx_sh(adb, ser, 'getprop ' + p, 8); o[k] = out.strip()[:40] if rc == 0 else ''
        o['pkg'] = ''
        for pk in self.PFX_PKGS:
            rc, out = self._pfx_sh(adb, ser, 'pm path ' + pk, 10)
            if 'package:' in out: o['pkg'] = pk; break
        o['tiktok'] = bool(o['pkg']) or None                                     # V1.1.72 沒查到＝不確定（剛開機），之後再查
        o['clones'] = self._pfx_clones(adb, ser, o['pkg']) if o['pkg'] else []   # V1.1.73 小米分身
        rc, out = self._pfx_sh(adb, ser, 'getprop gsm.sim.operator.iso-country', 8); o['sim'] = ','.join(x for x in re.split(r'[,\s]+', out.strip().lower()) if x)[:20]   # V1.1.73 SIM 卡國家（cn＝TikTok 整頁錯誤）
        rc, out = self._pfx_sh(adb, ser, 'input keyevent 0', 10)                     # 小米沒開「USB 調試（安全設置）」會不准程式按手機
        o['inject'] = not ('INJECT_EVENTS' in out or 'SecurityException' in out)
        return o

    def _pfx_order(self, cfg):
        """V1.1.65 手機錄的順序＝S 級主播：照你拖好、套用過的順序（cfg users），還沒排過的新 S 接在後面（照名單編號）."""
        cfg = cfg or self._pfx_cfg(); S = self._pfx_S()
        try: G = dict(self._rv_grades())
        except Exception: G = {}
        sset = [u for u, x in G.items() if isinstance(x, dict) and x.get('g') == 'S' and not x.get('done')]
        low = {u.casefold(): u for u in sset}; out = []
        for u in cfg.get('users') or []:
            k = low.pop(str(u).casefold(), None)
            if k and k not in out: out.append(k)
        rno = S.get('rno') or {}
        out += sorted(low.values(), key=lambda u: (rno.get(u, 99999), u.casefold()))
        return out

    def _pfx_target(self, S, cfg):
        es = dict(getattr(self, 'engine_status', {}) or {}); now = time.time()
        def live(u): return es.get(u) == 'LIVE'
        cur = S.get('cur'); grace = float(cfg.get('off_grace') or 90)
        if cur and not live(cur['u']):                                          # 斷線沒多久的先等（10 分鐘內接回會續寫同一場）
            cur.setdefault('off_t', now)
            if now - cur['off_t'] < grace and (S.get('man') or {}).get('u', cur['u']) == cur['u']: return {'u': cur['u']}
        elif cur: cur.pop('off_t', None)
        man = S.get('man')
        if man:
            if live(man['u']): man.pop('off_t', None); return {'u': man['u']}
            man.setdefault('off_t', now)
            if now - man['off_t'] < grace: return None
            self._pfx_log(f'@{man["u"]} 下播了（測試錄製結束）'); S['man'] = None
        if cfg.get('auto'):
            pz = self._paused() if hasattr(self, '_paused') else {}
            for u in self._pfx_order(cfg):
                if live(u) and u not in pz: return {'u': u}
        return None

    def _pfx_loop(self, g):
        S = self._pfx_S(); self._pfx_log(f'背景開始（第 {g} 代）')
        while S.get('gen') == g:
            try: self._pfx_step(S)
            except Exception as e: self._pfx_log(f'出錯：{e!r}')
            try: self._pfx_alert_upd(S)
            except Exception: pass
            time.sleep(3)

    def _pfx_start(self):
        S = self._pfx_S(); S['gen'] = int(S.get('gen') or 0) + 1
        threading.Thread(target=self._pfx_loop, args=(S['gen'],), daemon=True, name='TikLivePhoneFx').start()
        if not S.get('quit_hook'):
            try: QApplication.instance().aboutToQuit.connect(lambda: self._pfx_kill(self._pfx_S())); S['quit_hook'] = True
            except Exception: pass

    def _pfx_step(self, S):
        now = time.time(); cfg = self._pfx_cfg(); T = self._pfx_tools(); S['tools'] = bool(T)
        if not T:
            S['dev'] = {'st': 'notools'}; time.sleep(7); return
        adb, scr = T
        cur = S.get('cur'); busy = bool(cur) or bool(S.get('man')) or cfg.get('auto')
        if now - float(S.get('dev_t') or 0) >= (5 if busy else 15):
            S['dev_t'] = now; d0 = S.get('dev') or {}; d = self._pfx_scan(adb)
            if d.get('st') == 'ok':
                if d0.get('serial') != d.get('serial') or d0.get('st') != 'ok':
                    d.update(self._pfx_props(adb, d['serial'])); S['info_t'] = 0
                    self._pfx_prep(adb, d['serial'])                                # V1.1.66 連上（含重開機後）：亮度最低、插 USB 不關螢幕
                    self._pfx_log(f'手機連上：{d.get("model") or d["serial"]}（Android {d.get("andv","?")}）' + (f'；TikTok：{d.get("pkg")}' + (f'＋小米分身 {d.get("clones")}' if d.get('clones') else '') if d.get('tiktok') else '；還沒查到 TikTok（剛開機？之後每 20～60 秒再查）') + ('' if d.get('inject') else '；沒開「USB 偵錯（安全設定）」：程式不能按手機，螢幕要一直亮著才行'))
                else:
                    for k in ('model', 'andv', 'miui', 'tiktok', 'pkg', 'clones', 'sim', 'inject', 'bat', 'temp', 'awake', 'fg', 'act', 'focus', 'info_t'): 
                        if k in d0: d.setdefault(k, d0[k])
            elif d0.get('st') == 'ok': self._pfx_log('手機斷線（' + {'unauth': '要在手機上按允許', 'none': '找不到手機', 'offline': '離線'}.get(d.get('st'), d.get('st', '')) + '）')
            S['dev'] = d
        dev = S.get('dev') or {}; ok = dev.get('st') == 'ok'; ser = dev.get('serial')
        if ok and now - float(S.get('info_t') or 0) >= (20 if cur else 60):
            S['info_t'] = now; dev.update(self._pfx_info(adb, ser))
            if not dev.get('pkg'):
                pk_ = self._pfx_pkg()
                if dev.get('pkg'):
                    self._pfx_log(f'TikTok：{pk_}（剛開機時沒查到，現在查到了）'); dev['clones'] = self._pfx_clones(adb, ser, pk_)
        t_ = dev.get('temp')
        if t_ is not None:
            if t_ >= float(cfg.get('temp_stop') or 46) and not S.get('hot'):
                S['hot'] = True; self._pfx_log(f'🌡 手機 {t_:.1f}°C 太熱，先停錄（降到 {cfg.get("temp_ok")}°C 再繼續）')
                try: self._ui_call.emit(lambda t=t_: self.statusBar().showMessage(f'📱 手機 {t:.1f}°C 太熱，手機錄特效先停'))
                except Exception: pass
            elif t_ <= float(cfg.get('temp_ok') or 41) and S.get('hot'): S['hot'] = False; self._pfx_log(f'🌡 手機降到 {t_:.1f}°C，可以繼續錄')
        if ok: S['ok_t'] = now; S['wait'] = ''                                    # V1.1.73 舊的「找不到手機」不要一直留著
        elif (cur or S.get('man') or cfg.get('auto')) and now - float(S.get('ok_t') or now) > 180 and now - float(S.get('fix_t') or 0) > 600:
            S['fix_t'] = now; self._pfx_log('手機連不上 3 分鐘：重新啟動 adb 再找一次')    # V1.1.66 自己先試著修
            self._pfx_run([adb, 'kill-server'], 15); self._pfx_run([adb, 'start-server'], 30); S['dev_t'] = 0
        tgt = self._pfx_target(S, cfg); p = S.get('proc'); S['tgt'] = tgt
        if ok and not cur and not tgt and not S.get('man'):
            self._pfx_reboot_chk(S, adb, ser, cfg, now)
            if dev.get('awake') and now - float(S.get('shot_t') or 0) >= 30:   # V1.1.71 沒在錄也每 30 秒看一次畫面（螢幕亮著才截）
                S['shot_t'] = now; sh_ = self._pfx_shot(adb, ser)
                if sh_ is not None: S['shot'] = {'t': now, 'st': 'black' if (sh_[0] < 10 and sh_[1] < 6) else 'idle', 'm': round(sh_[0], 1)}
            elif dev.get('awake') is False and (S.get('shot') or {}).get('st') != 'sleep': S['shot'] = {'t': now, 'st': 'sleep'}
            if cfg.get('idle_off', True) and dev.get('awake'):                    # V1.1.71 沒在錄、沒人操作 1 分鐘 → 回桌面、亮度最低、關螢幕
                S.setdefault('idle_on_t', now)
                if now - max(float(S['idle_on_t']), float(S.get('ctl_t') or 0)) > 60 and dev.get('inject') is not False:
                    if dev.get('fg') in self.PFX_PKGS: self._pfx_sh(adb, ser, 'input keyevent KEYCODE_HOME', 8)   # 不要停在 TikTok（一直播影片耗電）
                    self._pfx_kill_tk(adb, ser)                                  # V1.1.74 背景的也關掉
                    self._pfx_bright(adb, ser, 1); self._pfx_sleep(adb, ser, '沒在錄'); S['info_t'] = 0; S['shot'] = {'t': now, 'st': 'sleep'}
            else: S.pop('idle_on_t', None)
        if cur and tgt and tgt['u'] != cur['u'] and not S.get('hot') and (getattr(self, 'engine_status', {}) or {}).get(cur['u']) == 'LIVE':
            sw = S.get('sw')                                                     # V1.1.65 換人前倒數 10 秒（套用新順序、排前面的開播了）
            if not sw or sw.get('to') != tgt['u'] or sw.get('from') != cur['u']:
                S['sw'] = {'to': tgt['u'], 'from': cur['u'], 'at': now + 10}; self._pfx_log(f'⏱ 10 秒後停掉 @{cur["u"]}，換錄 @{tgt["u"]}'); return
            if now < float(sw['at']): return
        if not (cur and tgt and tgt['u'] != cur['u']): S.pop('sw', None)
        if cur and (not tgt or tgt['u'] != cur['u'] or S.get('hot')):
            S.pop('sw', None)
            self._pfx_stop(S, adb, ser if ok else None, ('下播' if (getattr(self, 'engine_status', {}) or {}).get(cur['u']) != 'LIVE' else '按了停止') if not tgt else ('太熱' if S.get('hot') else '換錄另一位')); return
        if not tgt or S.get('hot'): S['wait'] = ''; return
        if p is not None and p.poll() is not None:                                # scrcpy 自己結束了（拔線、手機重開…）→ 這段收尾，等一下開下一段
            self._pfx_log(f'錄影程式結束了（代碼 {p.returncode}），這段先收尾'); S['proc'] = None; self._pfx_seg_done(cur); p = None
            S['dev_t'] = 0; cur['next_t'] = max(float(cur.get('next_t') or 0), now + 6); return      # 先重新看手機還在不在，再開下一段
        if not ok:
            S['wait'] = {'unauth': '手機上要按「允許 USB 調試」', 'none': '找不到手機（USB 有插好嗎？）'}.get(dev.get('st'), '手機沒連上'); return
        if p is None:
            self._pfx_begin(S, adb, scr, ser, tgt['u'], cfg); return
        if now - float(cur.get('chk') or 0) >= 20:                               # 錄影中：TikTok 被關掉／跳走 → 重新打開直播間（畫面一直在錄）
            cur['chk'] = now
            if dev.get('awake') is False: self._pfx_wake(adb, ser)
            fg, act, foc = dev.get('fg') or '', dev.get('act') or '', dev.get('focus') or ''; cur['act'] = act
            if re.search(r'proxim|pocketmode|pocket_mode|mistouch|misoper|earpiece', foc, re.I) and now - float(S.get('pocket_t') or 0) > 20:   # V1.2.36 防誤觸那層搶到焦點（看視窗名字）→ 音量+
                v0_ = self._pfx_vol(adb, ser); self._pfx_sh(adb, ser, 'input keyevent KEYCODE_VOLUME_UP', 8); time.sleep(0.8)
                if v0_ is not None: self._pfx_vol(adb, ser, v0_)
                S['pocket_t'] = now; S['pocket_n'] = int(S.get('pocket_n') or 0) + 1
                self._pfx_log(f'📵 小米防誤觸畫面（視窗 {foc[:60]}）→ 按「音量+」關掉')
            if re.search(r'NotificationShade|StatusBar|PopupWindow|Usb|Dialog|Chooser|Toast', foc, re.I) or (fg and fg not in self.PFX_PKGS):
                self._pfx_sh(adb, ser, 'cmd statusbar collapse', 8)                  # V1.1.66 通知欄、USB 用途選單、系統對話框：自己收掉（不用按鍵）
                self._pfx_sh(adb, ser, 'am broadcast -a android.intent.action.CLOSE_SYSTEM_DIALOGS', 8)
                if fg and fg not in self.PFX_PKGS and re.search(r'Dialog|Warning|Alert|securitycenter|systemui|Usb|Chooser', foc, re.I):
                    self._pfx_sh(adb, ser, 'input keyevent KEYCODE_BACK', 8)          # V1.1.72 小米「充電速度慢」這類跳出來的視窗：按返回關掉
                cur['clean'] = int(cur.get('clean') or 0) + 1; S['info_t'] = 0
                if now - float(S.get('clean_log') or 0) > 300: S['clean_log'] = now; self._pfx_log(f'畫面被蓋住（{foc or fg}）→ 收掉通知欄／對話框')
            if fg and fg not in self.PFX_PKGS:
                cur['bad'] = int(cur.get('bad') or 0) + 1
                if cur['bad'] >= 2:
                    self._pfx_log(f'前景不是 TikTok（{fg}），重新打開 @{cur["u"]} 的直播間'); cur['bad'] = 0; cur['reopen'] = int(cur.get('reopen') or 0) + 1
                    self._pfx_open(adb, ser, cur['u'])
            else: cur['bad'] = 0
        if now - float(cur.get('shot_t') or 0) >= 30 and now - float(cur.get('t0') or now) >= 20:
            cur['shot_t'] = now; self._pfx_watch(S, adb, ser, cur, now)        # V1.1.69 看畫面：黑畫面／卡住／錄影檔沒在長 → 一步一步救
        if cur.get('file') and S.get('proc') is not None and self._pfx_cfg().get('aud_chk', True): self._pfx_aud_chk(S, adb, ser, cur, now)   # V1.2.11 聲音比對：有沒有錄錯主播

    def _pfx_prep(self, adb, ser):
        for c in ('settings put system screen_brightness_mode 0', 'svc power stayon usb',
                  'settings put system screen_off_timeout 2147483647'): self._pfx_sh(adb, ser, c, 8)   # V1.1.70 亮度改成開錄時調（設定的 %）   # V1.1.69 螢幕永遠不自己關（沒開安全設定叫不醒）

    def _pfx_bmax(self, adb, ser):
        """這支手機亮度的最大值（小米常見 2047／4095，一般 255）."""
        S = self._pfx_S(); c = S.setdefault('bmax', {})
        if ser not in c:
            mx = 0
            rc, out = self._pfx_sh(adb, ser, 'dumpsys power | grep -E "mScreenBrightnessSettingMaximum|mScreenBrightnessMaximum"', 10)
            for v in re.findall(r'Maximum=(\d+)', out):
                mx = max(mx, int(v))
            if mx <= 1:
                rc, out = self._pfx_sh(adb, ser, 'dumpsys display | grep -iE "mMaxBrightness|brightnessMaximum|mScreenBrightnessRangeMaximum"', 10)
                ints = [int(v) for v in re.findall(r'(?:mMaxBrightness|Maximum)[=:]\s*(\d+)\b(?!\.)', out) if int(v) > 1]
                mx = max(ints) if ints else 255
            c[ser] = mx if mx > 1 else 255
        return c[ser]

    def _pfx_bright(self, adb, ser, pct):
        pct = int(self._pfx_cfg().get('bright', 50) if pct is None else pct); mx = self._pfx_bmax(adb, ser)
        v = max(1, round(mx * max(1, min(100, pct)) / 100))
        self._pfx_sh(adb, ser, 'settings put system screen_brightness_mode 0', 8); self._pfx_sh(adb, ser, f'settings put system screen_brightness {v}', 8)
        return v

    def _pfx_sleep(self, adb, ser, why):
        """V1.1.70 關螢幕（待機）：要先亮著才按電源鍵（按了不會反過來打開）."""
        rc, out = self._pfx_sh(adb, ser, 'dumpsys power | grep -E "mWakefulness="', 8)
        if 'Awake' not in out: return
        self._pfx_sh(adb, ser, 'input keyevent KEYCODE_SLEEP', 8)
        S = self._pfx_S(); S.pop('idle_on_t', None)
        if time.time() - float(S.get('sleep_log') or 0) > 600: S['sleep_log'] = time.time(); self._pfx_log('🌙 螢幕關掉待機' + (f'（{why}）' if why else ''))

    def _pfx_wake(self, adb, ser):
        """V1.1.69 叫醒螢幕：能用的都試（沒開安全設定時按鍵會被擋，其他照樣有用）."""
        for c in ('input keyevent KEYCODE_WAKEUP', 'cmd power wakeup', 'svc power stayon usb', 'settings put system screen_off_timeout 2147483647', 'wm dismiss-keyguard'):
            self._pfx_sh(adb, ser, c, 8)
        try: time.sleep(0.8); self._pfx_pocket(adb, ser)                        # V1.2.28 一亮起來就看有沒有跳小米「請勿蓋住聽筒區域」
        except Exception: pass

    def _pfx_winlog(self, adb, ser, why):
        """V1.2.32 記下手機現在有哪些視窗（名字），下次 LOG 就知道那層畫面是哪個系統視窗（之後可以直接用名字認）."""
        try:
            rc, o = self._pfx_sh(adb, ser, 'dumpsys window windows | grep -E "Window #|mCurrentFocus|mFocusedApp"', 12)
            names = re.findall(r'Window\{[0-9a-f]+ u\d+ ([^}]+)\}', o)
            self._pfx_log(f'（{why}）手機現在的視窗：' + '、'.join(dict.fromkeys(n.strip() for n in names))[:600])
        except Exception: pass

    def _pfx_pocket(self, adb, ser, xml):
        """V1.2.28 小米防誤觸：手機上方的距離感應器被擋住（太靠近牆）→ 整個畫面蓋一層「請勿蓋住聽筒區域，或按下音量+」，錄影也錄到這層.
        讀畫面上的字（uiautomator，連系統的浮動視窗一起讀）→ 看到就按「音量+」關掉、音量調回原本的；順便把防誤觸關掉（找得到那個設定才關）."""
        if xml is None:
            rc, xml = self._pfx_sh(adb, ser, 'rm -f /sdcard/tlm_ui2.xml; uiautomator dump --windows /sdcard/tlm_ui2.xml >/dev/null 2>&1; [ -s /sdcard/tlm_ui2.xml ] || uiautomator dump /sdcard/tlm_ui2.xml >/dev/null 2>&1; cat /sdcard/tlm_ui2.xml', 25)
        R = re.compile(r'蓋住聽筒|盖住听筒|遮擋聽筒|遮挡听筒|遮住聽筒|遮住听筒|cover the earpiece|cover the earphone|防誤觸|防误触', re.I)
        hit = next((t for t in re.findall(r'(?:text|content-desc)="([^"]{1,80})"', xml or '') if R.search(t)), '')
        if not hit: return False
        v0 = self._pfx_vol(adb, ser)
        self._pfx_sh(adb, ser, 'input keyevent KEYCODE_VOLUME_UP', 8); time.sleep(0.8)
        if v0 is not None: self._pfx_vol(adb, ser, v0)
        S = self._pfx_S(); S['pocket_n'] = int(S.get('pocket_n') or 0) + 1; S['pocket_t'] = time.time()
        if not S.get('pocket_win'): S['pocket_win'] = 1; self._pfx_winlog(adb, ser, '防誤觸')
        msg = f'📵 小米防誤觸畫面（{hit[:20]}：手機上方感應器被擋住，可能太靠近牆）→ 按「音量+」關掉'
        try:
            if self._pfx_cfg().get('no_pocket', True) and not S.get('pocket_off'):   # 把防誤觸本身關掉（之後就不會再跳）
                rc2, o2 = self._pfx_sh(adb, ser, 'settings list system | grep -iE "pocket|proxim"; settings list secure | grep -iE "pocket|proxim"', 12)
                self._pfx_log('防誤觸相關設定：' + (' / '.join(x.strip() for x in o2.splitlines() if '=' in x)[:300] or '（沒找到）'))
                for ln in o2.splitlines():
                    k_, _, v_ = ln.strip().partition('=')
                    if k_ in ('enable_screen_on_proximity_sensor', 'pocket_mode', 'pocket_mode_enabled', 'pocket_mode_enable', 'is_pocket_mode_enabled', 'button_enable_proximity') and v_.strip() == '1':   # V1.2.65 使用者的小米只有 button_enable_proximity（LOG 11/28）
                        for ns_ in ('system', 'secure'):
                            rc3, o3 = self._pfx_sh(adb, ser, f'settings get {ns_} {k_}', 8)
                            if o3.strip() == '1':
                                self._pfx_sh(adb, ser, f'settings put {ns_} {k_} 0', 8); S['pocket_off'] = f'{ns_} {k_}'
                                msg += f'；已把防誤觸關掉（{ns_} {k_} 1→0）'
        except Exception: pass
        self._pfx_log(msg)
        return True

    def _pfx_shot(self, adb, ser, keep):
        """手機現在的畫面（screencap，不用按鍵）→ 存一張給頁面看；回 (平均亮度, 變化量, 36x80 灰階)；拿不到回 None."""
        try:
            r = subprocess.run([adb, '-s', ser, 'exec-out', 'screencap', '-p'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=20, **_no_window_kwargs())
            png = r.stdout or b''
            if r.returncode != 0 or not png.startswith(b'\x89PNG'): return None
            p = self._pfx_tmp() / 'shot.png'; tp = p.with_suffix('.tmp'); tp.write_bytes(png); os.replace(tp, p)
            ff = self._experiment_ffmpeg()
            if not ff: return None
            j = self._pfx_tmp() / 'shot.tmp.jpg'
            g = subprocess.run([ff, '-v', 'error', '-i', str(p), '-filter_complex', '[0:v]split=2[a][b];[a]scale=36:80,format=gray[g];[b]scale=360:-2[t]',
                                '-map', '[g]', '-f', 'rawvideo', '-', '-map', '[t]', '-q:v', '6', '-y', str(j)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=20, **_no_window_kwargs(idle=True)).stdout or b''
            if len(g) < 36 * 80: return None
            try:                                                                # V1.1.71 頁面看的是 360 寬 JPG（小）；錄影中另外留一份當預覽圖
                if keep is not None: Path(keep).parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(j, keep)
                os.replace(j, self._pfx_tmp() / 'shot.jpg')
            except Exception: pass
            v = list(g[:36 * 80]); m = sum(v) / len(v); sd = (sum((x - m) ** 2 for x in v) / len(v)) ** 0.5
            return (m, sd, v)
        except Exception: return None

    def _pfx_ui_err(self, adb, ser):
        """V1.1.72 讀手機畫面上的文字（uiautomator，不按任何東西），有錯誤訊息就回那段字；讀不到回空字串."""
        rc, out = self._pfx_sh(adb, ser, 'rm -f /sdcard/tlm_ui.xml; uiautomator dump --windows /sdcard/tlm_ui.xml >/dev/null 2>&1; [ -s /sdcard/tlm_ui.xml ] || uiautomator dump /sdcard/tlm_ui.xml >/dev/null 2>&1; cat /sdcard/tlm_ui.xml', 25)   # V1.2.28 連系統浮動視窗一起讀
        S_ = self._pfx_S()
        if '<hierarchy' not in out:                                             # V1.2.35 讀不到（直播畫面一直動，uiautomator 等不到靜止）：連續 5 次記一次
            S_['ui_fail'] = int(S_.get('ui_fail') or 0) + 1
            if S_['ui_fail'] == 5: self._pfx_log('（uiautomator 連續 5 次讀不到畫面上的字：' + (out.strip().splitlines() or ['?'])[-1][:80] + '）→ 錯誤訊息／防誤觸改靠截圖判斷（畫面變暗、黑畫面）')
            return ''
        S_['ui_fail'] = 0
        try:
            if self._pfx_pocket(adb, ser, out): return ''                       # V1.2.28 小米防誤觸畫面：已經按音量+關掉
        except Exception: pass
        for t in re.findall(r'(?:text|content-desc)="([^"]{1,60})"', out):
            if self.PFX_ERR_RE.search(t): return t[:30]
        return ''

    def _pfx_watch(self, S, adb, ser, cur, now):
        """V1.1.69／1.1.72 錄影中每 30 秒：①錄影檔有沒有在長 ②截手機畫面：全黑、跟 30 秒前一模一樣（卡住）③畫面上的字有錯誤訊息 ④不在直播間
        → 看到就馬上動手，下一次還不對換下一招：1 回桌面重開直播間 → 2 關掉 TikTok 重開 → 3 查網路（不通就關開 Wi-Fi）→ 4 重開錄影 → 5 重開手機（6 小時最多一次）
        （以下舊說明）
        → 每連續 2 次（1 分鐘）不對就往下救一步：1 叫醒＋回桌面＋重新打開直播間 → 2 關掉 TikTok 重開 → 3 再加重開錄影 → 4 重開手機（6 小時最多一次）."""
        if cur.get('w_f') != cur.get('file'): cur['w_f'] = cur.get('file'); cur['w_sz'] = -1   # 新的一段：重新量
        try: sz = os.path.getsize(cur['file']) if cur.get('file') else -1
        except Exception: sz = -1
        grow = sz < 0 or sz > int(cur.get('w_sz') or -1); cur['w_sz'] = max(sz, int(cur.get('w_sz') or -1))
        kp = None
        if cur.get('base') and cur.get('t0'): kp = self._pfx_tmp() / 'shots' / cur['base'] / f'{int(max(0, now - float(cur["t0"]))):06d}.jpg'   # V1.1.71 第幾秒
        sh = self._pfx_shot(adb, ser, kp); st = 'ok'
        fg_, act_ = self._pfx_fg(adb, ser); cur['act'] = act_                    # V1.1.72 現在真的在直播間嗎（Activity 名稱有 Live）
        etx = self._pfx_ui_err(adb, ser) if fg_ in self.PFX_PKGS else ''        # 畫面上的錯誤訊息（發生錯誤、請稍後再試…）
        if sh is not None:
            try:                                                                # V1.2.28 畫面突然暗到不到一半、但不是黑的：可能是小米防誤觸那層（字讀不到時的備案）→ 按一次音量+（10 分鐘最多一次）
                pm_ = float(cur.get('w_m') or 0)
                if pm_ > 40 and 10 <= sh[0] < pm_ * 0.45 and (fg_ in self.PFX_PKGS or re.search(r'systemui|miui|android$', fg_ or '', re.I)) and now - float(cur.get('pk_t') or 0) > 600 and now - float(self._pfx_S().get('pocket_t') or 0) > 30:
                    cur['pk_t'] = now; v0_ = self._pfx_vol(adb, ser); self._pfx_sh(adb, ser, 'input keyevent KEYCODE_VOLUME_UP', 8); time.sleep(0.8)
                    if v0_ is not None: self._pfx_vol(adb, ser, v0_)
                    if not self._pfx_S().get('dim_win'): self._pfx_S()['dim_win'] = 1; self._pfx_winlog(adb, ser, '變暗')
                    sh2 = self._pfx_shot(adb, ser)
                    self._pfx_log(f'畫面突然變暗（亮度 {pm_:.0f} → {sh[0]:.0f}，可能是小米防誤觸）→ 按音量+' + (f'，亮度回到 {sh2[0]:.0f}' if sh2 else ''))
                    if sh2 is not None: sh = sh2
            except Exception: pass
            m, sd, v = sh; v = v[36 * 6:]; pv = cur.get('w_pv'); cur['w_pv'] = v   # 卡住比對不算最上面的狀態列（時間、網速會變）
            if m < 10 and sd < 6: st = 'black'
            elif etx: st = 'error'
            elif (fg_ and fg_ not in self.PFX_PKGS) or (fg_ in self.PFX_PKGS and act_ and 'live' not in act_.lower()): st = 'notlive'   # V1.1.72 前景不是 TikTok 直播間
            elif pv is not None and sum(abs(a - b) for a, b in zip(v, pv)) / len(v) < 0.3:
                cur['w_same'] = int(cur.get('w_same') or 0) + 1
                if cur['w_same'] >= 1: st = 'frozen'                             # V1.1.72 跟 30 秒前一模一樣
            else: cur['w_same'] = 0
            cur['w_m'] = round(m, 1)
        if not grow: st = 'stall'
        S['shot'] = {'t': now, 'st': st, 'm': cur.get('w_m'), 'act': act_, 'etx': etx}
        if st == 'ok':
            if int(cur.get('w_lv') or 0): self._pfx_log(f'✔ 畫面恢復正常（救到第 {cur["w_lv"]} 步）')
            cur['w_bad'] = 0; cur['w_lv'] = 0; cur['w_cyc'] = 0; S.pop('tk_bad', None); return
        if float(cur.get('w_hold') or 0) > now: return                            # 剛救完、或卡住類退避中
        lv = int(cur.get('w_lv') or 0) + 1; cur['w_lv'] = lv; cur['fix_n'] = int(cur.get('fix_n') or 0) + 1   # V1.1.72 每 30 秒看一次，不對就馬上動手，下一次還不對就換下一招
        why = {'black': '黑畫面', 'frozen': '畫面 30 秒完全沒動', 'stall': '錄影檔沒有在長', 'error': f'TikTok 顯示錯誤（{etx}）', 'notlive': f'不在直播間（{(act_ or "?").split(".")[-1]}）'}[st]; pkg = self._pfx_pkg()
        def reopen_(force=False):
            self._pfx_wake(adb, ser); self._pfx_bright(adb, ser)
            if fg_ and fg_ not in self.PFX_PKGS: self._pfx_sh(adb, ser, 'input keyevent KEYCODE_BACK', 8); self._pfx_sh(adb, ser, 'am broadcast -a android.intent.action.CLOSE_SYSTEM_DIALOGS', 8)
            if force: self._pfx_sh(adb, ser, f'am force-stop {self._pfx_uf()}{pkg}', 10); time.sleep(2)
            else:
                self._pfx_sh(adb, ser, 'input keyevent KEYCODE_HOME', 8); self._pfx_sh(adb, ser, 'am start -a android.intent.action.MAIN -c android.intent.category.HOME', 10); time.sleep(1.5)
            self._pfx_open(adb, ser, cur['u'])
        if st == 'stall':
            self._pfx_log(f'⚠ {why} → 重開錄影（接著錄下一段）'); self._pfx_kill(S); self._pfx_seg_done(cur); cur['next_t'] = now + 3; return
        if st == 'frozen' and lv > 3:                                            # 只是畫面沒動（主播可能停在同一個畫面）：救 2 招後放慢，3 分鐘再試
            self._pfx_log(f'⚠ {why}，已經重開過直播間、TikTok → 3 分鐘後再看'); cur['w_lv'] = 0; cur['w_hold'] = now + 180; return
        if lv == 1:
            self._pfx_log(f'⚠ {why} → 回桌面、重新打開直播間'); reopen_()
        elif lv == 2:
            self._pfx_log(f'⚠ 還是{why} → 先進別人的直播間再回來')
            if not self._pfx_hop(adb, ser, cur['u']): self._pfx_log('（沒有別人在播）→ 關掉 TikTok 重新開'); reopen_(True)
        elif lv == 3:
            if st in ('error', 'notlive') and self._pfx_switch(why):              # V1.1.73 TikTok 這個帳號可能被擋 → 換小米分身／主帳號
                reopen_(True)
            else:
                self._pfx_log(f'⚠ 還是{why} → 關掉 TikTok 重新開'); reopen_(True)
        elif lv == 4:
            rc1, o1 = self._pfx_sh(adb, ser, 'ping -c 1 -W 3 8.8.8.8', 10); rc2, o2 = self._pfx_sh(adb, ser, 'ping -c 1 -W 3 www.tiktok.com', 10)
            net_ok = (' 0% packet loss' in o1) or (' 0% packet loss' in o2)
            if net_ok:
                self._pfx_log(f'⚠ 還是{why}；手機網路是通的 → 關掉 TikTok 再開一次'); reopen_(True)
            else:
                self._pfx_log(f'⚠ 還是{why}；手機連不到網路 → 關掉 Wi-Fi 再打開'); S['net_bad_t'] = now
                self._pfx_sh(adb, ser, 'svc wifi disable', 10); time.sleep(3); self._pfx_sh(adb, ser, 'svc wifi enable', 10); time.sleep(10); reopen_(True)
        elif lv == 5:
            self._pfx_log(f'⚠ 還是{why} → 重開錄影＋關掉 TikTok 重開'); self._pfx_kill(S); self._pfx_seg_done(cur); cur['next_t'] = now + 3; reopen_(True)
        elif st in ('error', 'notlive'):                                        # V1.1.73 TikTok 那邊的問題：重開手機沒用，也不要一直猛重開（越試越被擋）→ 等 5／10／20 分鐘
            cyc = int(cur.get('w_cyc') or 0); wait_ = (300, 600, 1200)[min(cyc, 2)]; cur['w_cyc'] = cyc + 1; cur['w_lv'] = 0; cur['w_hold'] = now + wait_
            S['tk_bad'] = {'t': now, 'until': now + wait_, 'why': why}
            self._pfx_log(f'⚠ 救了一輪還是{why} → 先不要一直重開，{wait_ // 60} 分鐘後再試（TikTok 可能在擋這個帳號）')
        else:
            if now - float(S.get('rb_t') or 0) > 6 * 3600:
                self._pfx_log(f'⚠ 救了 5 招還是{why} → 重開手機'); S['rb_t'] = now; self._pfx_kill(S); self._pfx_seg_done(cur); cur['next_t'] = now + 60
                self._pfx_run([adb, '-s', ser, 'reboot'], 20); S['dev_t'] = 0; cur['w_lv'] = 0; cur['w_hold'] = now + 120
            else:
                self._pfx_log(f'⚠ 還是{why}（6 小時內重開過手機）→ 2 分鐘後從第 1 招再試'); cur['w_lv'] = 0; cur['w_hold'] = now + 120

    def _pfx_mkv_pcm(self, ff, path, pos, dur, elapsed, sr):
        """V1.2.11 錄影中的 MKV 還沒有索引：用 -ss 會從頭讀整個檔（錄 4 小時＝十幾 GB）.
        改成只讀「檔頭（第一個 Cluster 之前）＋估計那幾十秒的位元組（從 Cluster 開頭切）」接起來給 FFmpeg，用檔案裡的時間（-copyts＋atrim）切出要的那段."""
        from array import array
        CL = b'\x1fC\xb6u'
        try:
            size = os.path.getsize(path); rate = size / max(1.0, float(elapsed))
            if pos * rate < (8 << 20): return self._phr_pcm(ff, path, pos, dur, sr)  # 檔案前面一點點：直接讀
            with open(path, 'rb') as f:
                h = f.read(1 << 20); i = h.find(CL)
                if i <= 0: return self._phr_pcm(ff, path, pos, dur, sr)
                hdr = h[:i]
                for pad in (1.0, 2.0):
                    a0 = max(i, int(rate * (pos - 10 * pad))); a1 = min(size, int(rate * (pos + dur + 15 * pad)))
                    f.seek(a0); buf = f.read(max(0, a1 - a0)); j = buf.find(CL)
                    if j < 0: continue
                    r = subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-copyts', '-i', 'pipe:0', '-vn', '-sn', '-af', f'atrim=start={pos:.2f}:duration={dur:.2f},asetpts=PTS-STARTPTS', '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'],
                                       input=hdr + buf[j:], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60, **_no_window_kwargs(idle=True))   # -copyts：用檔案裡的真時間切（切到的位元組從哪一秒開始都沒關係）
                    a = array('h'); a.frombytes(r.stdout[:len(r.stdout) // 2 * 2])
                    if len(a) >= int(dur * sr * 0.95): return a                        # 不夠長＝切得太後面 → 多讀一點再試
        except Exception: pass
        return array('h')

    def _pfx_aud_chk(self, S, adb, ser, cur, now):
        """V1.2.11 錄影中每 3 分鐘：拿手機錄到的聲音（約 75 秒前那 20 秒）跟電腦正在錄的這位主播的聲音（前後 45 秒）比對.
        相似度很低、而且兩邊都有聲音 → 記一次；連續 2 次 → 判定「進錯直播間」（錄到別人）→ 這段收尾、回桌面重新打開這位的直播間（跟你手動回主頁一樣）.
        兩邊有一邊沒聲音（主播靜音、斷線）不判斷；電腦沒在錄這位的聲音也不判斷。在背景跑，不擋畫面檢查."""
        ac = cur.setdefault('ac', {})
        if ac.get('run') or now - float(ac.get('t') or 0) < 180 or now - float(cur.get('t0') or now) < 110: return
        rec = (getattr(self, 'experiment_recorders', {}) or {}).get(cur['u']) or {}
        ts = rec.get('ts'); pf = cur.get('file')
        try: r0 = datetime.fromisoformat(str(rec.get('started_at'))).timestamp()
        except Exception: r0 = 0
        if not ts or not pf or not r0 or now - r0 < 130 or not Path(str(ts)).is_file() or not Path(pf).is_file():
            ac.update(t=now, st='noref'); return
        ff = self._experiment_ffmpeg()
        if not ff: return
        ac.update(run=True, t=now)
        def job(ts=str(ts), pf=pf, r0=r0, t0=float(cur['t0']), u=cur['u'], cur=cur):
            try:
                T = now - 75.0; pss = T - t0; PL = 20.0; W = 45.0
                pa = self._pfx_mkv_pcm(ff, pf, pss, PL, now - t0); aa = self._phr_pcm(ff, ts, T - r0 - W, PL + 2 * W)
                lv = lambda a: (sum(abs(x) for x in a[::7]) / max(1, len(a[::7]))) if a else 0.0
                lp, la = lv(pa), lv(aa)
                if lp < 60 or la < 60: ac.update(st='quiet', sc=None, lp=round(lp), la=round(la)); return
                fp, fa = self._phr_feat(pa), self._phr_feat(aa)
                if len(fp) < 500 or len(fa) < len(fp): ac.update(st='short', sc=None); return
                ds = lambda v: [sum(v[i:i + 10]) for i in range(0, len(v) - 9, 10)]
                (c1, L1), allc = self._phr_xcorr(ds(fp), ds(fa), range(0, len(ds(fa)) - len(ds(fp)) + 1))
                (c2, _L2), _ = self._phr_xcorr(fp, fa, range(L1 * 10 - 30, L1 * 10 + 31))
                sec = max([c for L, c in allc.items() if abs(L - L1) > 20] or [-1.0])   # 離最高點 2 秒以外的第二高（錄錯人：到處都差不多，沒有明顯的高點）
                sc = round(max(c1, c2), 3); pr = round(c1 - sec, 3)
                good = sc >= 0.45 or (sc >= 0.3 and pr >= 0.1); bad = sc < 0.35 and pr < 0.06
                ac.update(st='bad' if bad else ('ok' if good else 'weak'), sc=sc, pr=pr, lag=round(L1 / 10.0 - W, 1))
                ac['n_bad'] = int(ac.get('n_bad') or 0) + 1 if bad else 0
                if bad and ac['n_bad'] >= 2 and S.get('cur') is cur and cur.get('file') == pf:
                    ac['n_bad'] = 0; ac['fix'] = int(ac.get('fix') or 0) + 1; cur['wrong'] = True
                    self._pfx_log(f'⚠ 手機錄到的聲音跟電腦錄的 @{u} 對不上（相似度 {sc:.2f}，連續 2 次）→ 可能進錯直播間（錄到別人）：這段先收尾、回桌面重新打開 @{u}')
                    self._pfx_kill(S); self._pfx_seg_done(cur); cur['next_t'] = time.time() + 3
                elif bad: self._pfx_log(f'🔊 手機聲音跟 @{u} 對不太上（{sc:.2f}），3 分鐘後再比一次')
            except Exception as ex:
                ac.update(st='err', msg=str(ex)[:80])
            finally: ac['run'] = False
        threading.Thread(target=job, daemon=True, name='TikLivePfxAud').start()

    def _pfx_reboot_chk(self, S, adb, ser, cfg, now):
        lt = time.localtime(now); day = time.strftime('%Y-%m-%d', lt)
        if lt.tm_wday not in self.PFX_RB_DAYS or not (3 <= lt.tm_hour < 7) or cfg.get('rb_last') == day or not cfg.get('rb_on', True): return
        es = dict(getattr(self, 'engine_status', {}) or {})
        if any(es.get(u) == 'LIVE' for u in self._pfx_order(cfg)): return      # S 級有人在播：等他們下播
        cfg['rb_last'] = day; self._pfx_cfg_save(cfg); S['rb_t'] = now; self._pfx_log('🔄 例行重開手機（週二／週五凌晨）')
        self._pfx_run([adb, '-s', ser, 'reboot'], 20); S['dev_t'] = 0

    def _pfx_alert_upd(self, S):
        """V1.1.66 自己處理不了的才提醒（狀態卡、這頁最上面、狀態列）."""
        now = time.time(); cfg = self._pfx_cfg(); dev = S.get('dev') or {}; cur = S.get('cur'); tgt = S.get('tgt'); A = []
        on = bool(cfg.get('auto') or S.get('man') or cur)
        if not on: S['alerts'] = []; return
        es = dict(getattr(self, 'engine_status', {}) or {})
        if not S.get('tools'): A.append(['bad', '還沒裝 scrcpy'])
        elif dev.get('st') != 'ok':
            off = now - float(S.get('ok_t') or now)
            if off > 120 and now - float(S.get('rb_t') or 0) > 600:
                A.append(['bad', {'unauth': '手機要按「允許 USB 偵錯」', 'none': '找不到手機'}.get(dev.get('st'), '手機連不上') + f'（{int(off // 60)} 分鐘）：USB 線、手機有沒有當機或沒電？'])
        else:
            if dev.get('bat') is not None and int(dev['bat']) <= 20 and str(dev.get('usb')).lower() != 'true' and str(dev.get('plug')).lower() != 'true': A.append(['bad', f'手機電量 {dev["bat"]}% 而且沒在充電'])
            if S.get('hot'): A.append(['warn', f'手機太熱（{dev.get("temp")}°C），先停錄，降溫會自己繼續'])
        sh_ = S.get('shot') or {}
        if cur and sh_.get('st') in ('black', 'frozen', 'error', 'notlive') and now - float(sh_.get('t') or 0) < 90 and int(cur.get('w_lv') or 0) >= 3:
            A.append(['bad', {'black': '手機錄到黑畫面', 'frozen': '手機畫面卡住', 'error': f'TikTok 一直顯示錯誤（{sh_.get("etx")}）', 'notlive': '手機一直沒進到直播間'}[sh_['st']] + f'，已經自己救了 {cur["fix_n"]} 次：看一下手機網路、TikTok 有沒有卡住'])
        if dev.get('st') == 'ok' and dev.get('awake') is False and cur: A.append(['warn', '手機螢幕關著（程式試著叫醒）'])
        if cur and now - float(S.get('net_bad_t') or 0) < 300: A.append(['bad', '手機連不到網路（已經關開 Wi-Fi 試過）：看一下手機的 Wi-Fi'])
        if dev.get('st') == 'ok' and 'cn' in str(dev.get('sim') or '').split(','): A.append(['bad', '手機插著中國的 SIM 卡：TikTok 會把手機當成在中國，整頁「發生錯誤」、不能登入 → 請把 SIM 卡拔掉，只用 Wi-Fi'])
        tb_ = S.get('tk_bad') or {}
        if cur and tb_ and float(tb_.get('until') or 0) > now:
            A.append(['bad', f'TikTok 一直{tb_.get("why")}，可能在擋帳號：先停 {int((float(tb_["until"]) - now) // 60) + 1} 分鐘再試' + ('' if (dev.get('clones')) else '（加一個小米分身登入另一個帳號，可以自動換著用）')])
        if tgt and not (cur and S.get('proc') is not None and S['proc'].poll() is None):
            S.setdefault('miss_t', now)
            if now - S['miss_t'] > 120 and not S.get('hot'): A.append(['bad', f'@{tgt["u"]} 在播，但手機 {int((now - S["miss_t"]) // 60)} 分鐘沒在錄'])
        else: S.pop('miss_t', None)
        if cur and cfg.get('auto'):
            od = self._pfx_order(cfg); others = [u for u in od if u != cur['u'] and es.get(u) == 'LIVE']
            if others: A.append(['info', '也在播、沒錄到：' + '、'.join(f'@{u}（第 {od.index(u) + 1}）' for u in others[:4])])
        old = {a[1] for a in S.get('alerts') or []}
        for lv, m in A:
            if lv == 'bad' and m not in old:
                self._pfx_log('⚠ ' + m)
                try: self._ui_call.emit(lambda m=m: self.statusBar().showMessage('📲 手機錄特效：' + m, 20000))
                except Exception: pass
        S['alerts'] = A

    def _pfx_ffenc(self):
        ff = self._experiment_ffmpeg(); enc = self._video_encoder(ff) if ff else 'libx264'
        try:
            c = getattr(QApplication.instance(), '_tlm_enc_ok', None) or self.__dict__.get('_enc_ok') or {}
            if enc == 'h264_nvenc' and not c.get('h264_nvenc') and c.get('nvenc_alt'): ff = self._ff_gpu() or ff   # 顯示卡壓縮用 ffmpeg_gpu 那份
        except Exception: pass
        return ff, enc

    def _pfx_yt_add(self, dst, meta):
        """V1.1.66 等級要傳 YouTube 的（S）：手機特效版也排進去，標題加「手機特效版」；跟原本的同一場、不同一部."""
        try:
            r = self._grade_rule_of().get(str(meta.get('u') or '').lower())
            if not r or not r[1] or not meta.get('sid'): return
            st = self._yt_state()
            with st['lock']:
                q = self._yt_q(); key = (int(meta['sid']), dst.name)
                if any((int(x['sid']), x['name']) == key for x in q['items']): return
                q['items'].append({'sid': int(meta['sid']), 'name': dst.name, 'path': str(dst), 'size': dst.stat().st_size, 'k': int(meta.get('seg') or 1), 'n': int(meta.get('seg') or 1),
                                   'state': 'wait', 'sent': 0, 't': time.time(), 'why': 'pfx', 'pfx': 1, 'L0': None})
                self._yt_save('yt_queue.json', q)
            self._pfx_log(f'▶ 排進 YouTube：{dst.name}')
        except Exception as e: self._pfx_log(f'排 YouTube 失敗：{e!r}')

    def _pfx_fdur(self, p, dflt):
        """V1.1.68 手機特效檔真正的長度（FFmpeg 量，記住）；量不到用錄影的起訖時間."""
        c = self.__dict__.setdefault('_pfx_fdur_c', {})
        try: k = (str(p), p.stat().st_size)
        except Exception: return dflt
        if k not in c:
            try:
                ff = self._experiment_ffmpeg(); c[k] = float(ffmpeg_info(ff, p)[3] or 0) if ff else 0.0
            except Exception: c[k] = 0.0
        return c[k] if c[k] > 0 else dflt

    def _pfx_segs(self, sid):
        """這場手機特效的每一段：[(檔案, 影片第 0 秒的時間 e0, 長度)]；e0 用聲音對齊的（還沒對好用錄影開始時間）."""
        D = self._phr_db()['items']; out = []
        for k, it in D.items():                                                 # V1.2.09 上傳的平板／手機錄屏也算（排前面：同一時間優先用上傳的，跟合併、禮物陣列一樣）
            try:
                if it.get('pfx') or it.get('psid') or it.get('st') != 'ok' or str(it.get('sid')) != str(sid) or it.get('e0') is None or not re.fullmatch(r'[0-9a-f]{12}', str(k)): continue
                p = Path(str(it.get('path') or ''))
                if not p.is_file(): continue
                out.append((p, float(it['e0']), self._pfx_fdur(p, float(it.get('dur') or 0)), '用錄影時間' not in str(it.get('msg') or '') or it.get('align') == 'man', str(k)))
            except Exception: continue
        for ix, x in enumerate(self._pfx_idx()):
            if str(x.get('sid')) != str(sid) or x.get('mix'): continue
            p = Path(x['f'])
            if not p.is_file(): continue
            it = D.get(str(x.get('phr') or '')) or {}
            e0 = float(it['e0']) if it.get('e0') is not None else float(x.get('t0') or 0)
            out.append((p, e0, self._pfx_fdur(p, float(x.get('t1') or 0) - float(x.get('t0') or 0)), bool(it.get('e0') is not None and it.get('st') == 'ok' and '用錄影時間' not in str(it.get('msg') or '')), ix))
        return out

    def _pfx_gifts(self, sid, mn):
        sid = int(sid)
        rows = self._web_db('SELECT username, nickname, COUNT(*), SUM(diamonds), MAX(diamonds) FROM gifts WHERE session_id=? AND diamonds>=? GROUP BY username ORDER BY SUM(diamonds) DESC LIMIT 200', (sid, int(mn))) or []
        big = self._web_db('SELECT COUNT(*) FROM gifts WHERE session_id=? AND diamonds>=?', (sid, int(self._pfx_cfg().get('big') or 2000))) or [[0]]
        segs = self._pfx_segs(sid)
        return {'ok': True, 'sid': sid, 'rows': [[str(a or ''), str(b or a or ''), int(c or 0), int(d or 0), int(e or 0)] for a, b, c, d, e in rows], 'big': int(big[0][0] or 0),
                'segs': len(segs), 'aligned': sum(1 for x in segs if x[3]), 'cfg': {k: self._pfx_cfg().get(k) for k in ('pre', 'post', 'min', 'big')}}

    def _pfx_grows(self, sid, mode, u, mn):
        if mode == 'user': return self._web_db('SELECT rowid, ts, gift_name, diamonds, nickname FROM gifts WHERE session_id=? AND username=? AND diamonds>=? ORDER BY ts', (int(sid), u, int(mn))) or []
        return self._web_db('SELECT rowid, ts, gift_name, diamonds, nickname FROM gifts WHERE session_id=? AND diamonds>=? ORDER BY ts', (int(sid), int(mn))) or []

    def _pfx_gtiles(self, sid, mode, u, mn):
        """V1.1.67 禮物格子：每個禮物在手機影片的第幾秒、預設前後（學到的優先）."""
        segs = self._pfx_segs(sid); cfg = self._pfx_cfg(); out = []
        for rid, ts, g, dd, nk in self._pfx_grows(sid, mode, u, mn):
            for p, e0, dur, al, ix in segs:
                pos = float(ts) - e0
                if -5 <= pos <= dur + 1:
                    dp = self._pfx_gdef(g)
                    out.append({'rid': rid, 'ts': float(ts), 'g': str(g or ''), 'dia': int(dd or 0), 'nick': str(nk or ''), 'f': ix, 'pos': round(pos, 2), 'fdur': round(dur, 1), 'al': al,
                                'pre': dp[0] if dp else float(cfg.get('pre', 2)), 'post': dp[1] if dp else float(cfg.get('post', 12)), 'dn': dp[2] if dp else 0})
                    break
        return {'ok': True, 'sid': int(sid), 'rows': out, 'n_all': len(out)}

    def _pfx_learn_add(self, d):
        """每次在格子按 OK：記下這個禮物你調的前後秒數＋當時的情況（之後分析延遲原因、算預設）."""
        L = self._pfx_learn()
        try:
            es = dict(getattr(self, 'engine_status', {}) or {})
            L.append({'t': round(time.time()), 'sid': int(d.get('sid') or 0), 'rid': int(d.get('rid') or 0), 'g': str(d.get('g') or '')[:40], 'dia': int(d.get('dia') or 0),
                      'pre': round(float(d.get('pre')), 1), 'post': round(float(d.get('post')), 1), 'd_pre': d.get('d_pre'), 'd_post': d.get('d_post'),
                      'al': bool(d.get('al')), 'live_n': sum(1 for v in es.values() if v == 'LIVE'), 'u': str((self._web_db('SELECT username FROM sessions WHERE id=?', (int(d.get('sid') or 0),)) or [['']])[0][0] or '')})
        except Exception as e: return {'ok': False, 'message': f'記不起來：{e}'}
        del L[:-3000]
        try:
            p = self._pfx_learn_path(); tp = p.with_suffix('.tmp'); tp.write_text(json.dumps(L, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)
        except Exception: pass
        dp = self._pfx_gdef(d.get('g'))
        return {'ok': True, 'message': '✔ 記住了' + (f'（{d.get("g")} 之後預設 前 {dp[0]:g}／後 {dp[1]:g} 秒，{dp[2]} 筆）' if dp else ''), 'def': dp}

    def _pfx_gdef(self, g):
        """學到的預設（前, 後, 筆數）：同一種禮物最近 10 筆（≥2 筆）→ 不然全部最近 20 筆（≥3 筆）；
        取中位數，離中位數太遠的（差 > max(2 秒, 35%)）先不算，剩下的平均（剩不到 2 筆就再等資料）."""
        L = self._pfx_learn(); g = str(g or '')
        S_ = [x for x in L if x.get('g') == g][-10:]
        if len(S_) < 2: S_ = L[-20:] if len(L) >= 3 else []
        if len(S_) < 2: return None
        res = []
        for k in ('pre', 'post'):
            v = sorted(float(x[k]) for x in S_); m = v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2
            keep = [x for x in v if abs(x - m) <= max(2.0, abs(m) * 0.35)]
            if len(keep) < 2: return None
            res.append(round(sum(keep) / len(keep) * 2) / 2)
        return (res[0], res[1], len(S_))

    def _pfx_gclip(self, d):
        S = self._pfx_S(); cfg = self._pfx_cfg()
        if (S.get('gj') or {}).get('run'): return {'ok': False, 'message': '上一支禮物剪輯還在做，等它好'}
        try: sid = int(d.get('sid'))
        except Exception: return {'ok': False, 'message': '沒有場次'}
        mode = 'big' if d.get('mode') == 'big' else 'user'; u = str(d.get('u') or '')
        pre = max(-60.0, min(60.0, float(d.get('pre', cfg.get('pre', 2))))); post = max(-pre + 1.0, min(180.0, float(d.get('post', cfg.get('post', 12)))))
        mn = int(d.get('min', cfg.get('big', 2000) if mode == 'big' else cfg.get('min', 10)))
        for k_, v_ in (('pre', pre), ('post', post), ('big' if mode == 'big' else 'min', mn)): cfg[k_] = v_
        self._pfx_cfg_save(cfg)
        rows = self._pfx_grows(sid, mode, u, mn)
        segs = self._pfx_segs(sid)
        if not segs: return {'ok': False, 'message': '這場沒有手機特效版'}
        adj = d.get('adj') if isinstance(d.get('adj'), dict) else {}; use_def = bool(d.get('adj') is not None)
        W0 = []; n_in = 0                                                       # V1.1.67 每個禮物自己的前後（格子調過的 → 學到的 → 面板的）
        for rid, ts, g, dd, nk in rows:
            a_ = adj.get(str(rid))
            if a_: p0 = max(-120.0, min(60.0, float(a_[0]))); p1 = max(-p0 + 1.0, min(180.0, float(a_[1])))   # V1.1.68 開始可以比送禮晚（前＝負的）
            elif use_def: dp = self._pfx_gdef(g); p0, p1 = (dp[0], dp[1]) if dp else (pre, post)
            else: p0, p1 = pre, post
            p1 = max(p1, -p0 + 1.0)
            for i, (p, e0, dur, _al, _ix) in enumerate(segs):
                pos = float(ts) - e0
                if pos + p1 > 0 and pos - p0 < dur:
                    a0, b0 = max(0.0, pos - p0), min(dur, pos + p1)
                    if b0 - a0 >= 0.5: W0.append([i, a0, b0]); n_in += 1
                    break
        W = []                                                                  # (檔案序, 開始, 結束)：同一檔相連的併成一段
        for i, a, b in sorted(W0):
            if W and W[-1][0] == i and a <= W[-1][2] + 0.5: W[-1][2] = max(W[-1][2], b)
            else: W.append([i, a, b])
        rows = [r[1:] for r in rows]; n_all = len(rows)
        if not W: return {'ok': False, 'message': f'沒有符合的禮物落在手機錄到的時間裡（{len(rows)} 個禮物）'}
        u0 = str((self._web_db('SELECT username FROM sessions WHERE id=?', (sid,)) or [['']])[0][0] or ''); nick = self.streamer_names.get(u0, u0)
        who = (re.sub(r'[\\/:*?"<>|\s]+', '_', (rows[0][3] if rows else u) or u)[:20] if mode == 'user' else f'{mn}鑽以上')
        name = re.sub(r'[\\/:*?"<>|\s]+', '_', f'{nick or sid}_#{sid}_{who}_禮物{n_in}個')[:90]
        S['gj'] = {'run': True, 'msg': f'準備剪 {len(W)} 段', 'done': 0, 'total': len(W), 'name': name, 't0': time.time()}
        threading.Thread(target=self._pfx_gclip_run, args=(segs, W, name), daemon=True, name='TikLivePfxGift').start()
        return {'ok': True, 'message': f'🎁 開始剪：{n_in} 個禮物 → {len(W)} 段（照每一格設定的前後；連在一起的併成一段），好了會出現在下面'}

    def _pfx_gclip_run(self, segs, W, name):
        S = self._pfx_S(); J = S['gj']; tmpd = self._pfx_tmp() / ('g_' + str(int(time.time())))
        try:
            tmpd.mkdir(parents=True, exist_ok=True); ff, enc = self._pfx_ffenc(); parts = []
            if not ff: raise RuntimeError('找不到 ffmpeg')
            va = self._video_encoder_args(enc)
            for k, (i, a, b) in enumerate(W):
                for _w in range(120):                                           # 電腦忙就等（一次一件、idle）
                    try: bz = self._busy_guard()[0]
                    except Exception: bz = False
                    if not bz: break
                    J['msg'] = '電腦忙，先等'; time.sleep(5)
                o = tmpd / f'{k:04d}.mp4'
                for hw_ in ((['-hwaccel', 'auto'], []) if enc != 'libx264' else ([],)):   # V1.1.85 先用顯示卡解碼，不行再 CPU
                    r = subprocess.run([ff, '-y', '-v', 'error'] + hw_ + ['-ss', f'{a:.3f}', '-i', str(segs[i][0]), '-t', f'{b - a:.3f}', '-map', '0:v:0', '-map', '0:a:0?'] + va +
                                       ['-r', '30', '-af', 'aresample=async=1:first_pts=0,apad', '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', str(o)],
                                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=900, **_no_window_kwargs(idle=True))   # 輸入端 -ss＋重新壓縮＝對到那一格；輸出 -t 讓影音都剛好那麼長
                    if r.returncode == 0 and o.is_file(): break
                if r.returncode == 0 and o.is_file():
                    parts.append(o)
                    try:
                        got = float(ffmpeg_info(ff, o)[3] or 0); J['req'] = J.get('req', 0) + (b - a); J['got'] = J.get('got', 0) + got
                        if abs(got - (b - a)) > 0.2: self._pfx_log(f'禮物剪輯第 {k + 1} 段長度 {got:.2f} 秒，設定 {b - a:.2f} 秒')
                    except Exception: pass
                J.update(done=k + 1, msg=f'剪第 {k + 1}/{len(W)} 段（{"顯示卡" if enc != "libx264" else "CPU"}）')
            if not parts: raise RuntimeError('一段都沒剪成')
            lst = tmpd / 'list.txt'; lst.write_text(''.join(f"file '{p.as_posix()}'\n" for p in parts), encoding='utf-8')
            out = self._pfx_gdir() / (name + '.mp4'); k_ = 2
            while out.exists(): out = out.with_name(f'{name}_{k_}.mp4'); k_ += 1
            tmp = out.with_suffix('.part.mp4')
            r = subprocess.run([ff, '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', '-movflags', '+faststart', str(tmp)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=1800, **_no_window_kwargs(idle=True))
            if r.returncode != 0 or not tmp.is_file(): raise RuntimeError('接起來失敗：' + (r.stderr or b'').decode('utf-8', 'replace')[-200:])
            try: tot = float(ffmpeg_info(ff, out if out.exists() else tmp)[3] or 0) if tmp.exists() or out.exists() else 0
            except Exception: tot = 0
            os.replace(tmp, out); J.update(msg=f'✔ 好了：{out.name}（{len(parts)} 段，共 {tot:.1f} 秒；設定 {float(J.get("req") or 0):.1f} 秒）', out=out.name); self._pfx_log('🎁 禮物剪輯：' + out.name)
        except Exception as e: J['msg'] = f'✖ {e}'; self._pfx_log(f'禮物剪輯失敗：{e}')
        finally:
            J['run'] = False; shutil.rmtree(tmpd, ignore_errors=True)

    def _pfx_clones(self, adb, ser, pkg):
        """手機上其他使用者（小米分身＝999）有沒有同一個 TikTok."""
        out_ = []
        rc, out = self._pfx_sh(adb, ser, 'pm list users', 10)
        for m_ in re.finditer(r'UserInfo\{(\d+):', out):
            uid = int(m_.group(1))
            if uid == 0: continue
            rc2, o2 = self._pfx_sh(adb, ser, f'pm list packages --user {uid} {pkg}', 10)
            if f'package:{pkg}' in o2: out_.append(uid)
        return out_

    def _pfx_switch(self, why):
        """換另一個帳號；現在這個休息 30 分鐘（被 TikTok 擋了）。沒有可換的回 False."""
        S = self._pfx_S(); now = time.time(); cl = list((S.get('dev') or {}).get('clones') or [])
        if not cl: return False
        cur_u = self._pfx_uid(); rest = S.setdefault('rest', {})
        cands = [u for u in [0] + cl if u != cur_u and float(rest.get(str(u)) or 0) <= now]
        if not cands: return False
        rest[str(cur_u)] = now + 1800; S['acct'] = cands[0]
        self._pfx_log(f'🔀 換帳號：{self._pfx_acct_name(cur_u)} 先休息 30 分鐘 → 改用 {self._pfx_acct_name(cands[0])}' + (f'（{why}）' if why else ''))
        return True

    def _pfx_kill_tk(self, adb, ser):
        """V1.1.74 TikTok 完全關掉（主帳號＋小米分身），不在背景一直播、耗電、出聲."""
        for uid_ in [0] + list((self._pfx_S().get('dev') or {}).get('clones') or []):
            self._pfx_sh(adb, ser, f'am force-stop {"--user " + str(uid_) + " " if uid_ else ""}{self._pfx_pkg()}', 10)

    def _pfx_vol(self, adb, ser, v):
        """媒體音量：v=None 讀現在的（回 int 或 None），否則設成 v."""
        if v is None:
            rc, out = self._pfx_sh(adb, ser, 'cmd media_session volume --stream 3 --get', 10)
            m_ = re.search(r'volume is (\d+)', out); return int(m_.group(1)) if m_ else None
        self._pfx_sh(adb, ser, f'cmd media_session volume --stream 3 --set {int(v)}', 10)

    def _pfx_hop(self, adb, ser, u):
        """V1.1.72 TikTok 卡在上一場（已結束）的直播間：先進另一位正在播的直播間 6 秒，再進回這位."""
        es = dict(getattr(self, 'engine_status', {}) or {})
        oth = [x for x in es if es.get(x) == 'LIVE' and x != u]
        if not oth: return False
        o = oth[int(time.time()) % len(oth)]; pkg = self._pfx_pkg()
        self._pfx_sh(adb, ser, f'am start {self._pfx_uf()}-a android.intent.action.VIEW -d "https://www.tiktok.com/@{o}/live" -p {pkg}', 20); time.sleep(6)
        self._pfx_sh(adb, ser, f'am start {self._pfx_uf()}-a android.intent.action.VIEW -d "https://www.tiktok.com/@{u}/live" -p {pkg}', 20); time.sleep(4)
        self._pfx_log(f'先進 @{o} 的直播間再回來 @{u}'); return True

    def _pfx_open(self, adb, ser, u):
        sh = lambda c, t=12: self._pfx_sh(adb, ser, c, t)
        sh('input keyevent KEYCODE_WAKEUP'); time.sleep(0.7); sh('wm dismiss-keyguard'); time.sleep(0.5)   # 沒開「安全設定」時按鍵會被擋：沒關係，螢幕設成充電時不休眠就一直亮著
        sh('svc power stayon usb')                                               # 插著 USB 不關螢幕
        for uid_ in [0] + list((self._pfx_S().get('dev') or {}).get('clones') or []):   # V1.1.72 先完全關掉 TikTok（兩個帳號都關，畫面上只留要用的那個）
            sh(f'am force-stop {"--user " + str(uid_) + " " if uid_ else ""}{self._pfx_pkg()}')
        time.sleep(1.5)
        sh(f'am start {self._pfx_uf()}-a android.intent.action.VIEW -d "https://www.tiktok.com/@{u}/live" -p {self._pfx_pkg()}', 20)
        for _ in range(12):
            time.sleep(1.5); fg, act = self._pfx_fg(adb, ser)
            if fg in self.PFX_PKGS: return act or '?'
        return ''

    def _pfx_begin(self, S, adb, scr, ser, u, cfg):
        cur = S.get('cur')
        if not cur or cur.get('u') != u:
            sid = (getattr(self, 'engine_sessions', {}) or {}).get(u); ls = float((getattr(self, 'stream_live_start', {}) or {}).get(u) or time.time())
            cl_ = list((S.get('dev') or {}).get('clones') or [])
            if cl_:                                                              # V1.1.73 主帳號、小米分身輪流（每一場換一個；在休息的跳過）
                rest_ = S.setdefault('rest', {}); now_ = time.time(); order_ = [0] + cl_; ci_ = order_.index(self._pfx_uid()) if self._pfx_uid() in order_ else 0
                for k_ in range(1, len(order_) + 1):
                    c_ = order_[(ci_ + k_) % len(order_)]
                    if float(rest_.get(str(c_)) or 0) <= now_: S['acct'] = c_; break
            cur = {'u': u, 'name': self.streamer_names.get(u, u), 'sid': sid, 'ls': ls, 'seg': 0, 'segs': [], 't_start': time.time(), 'reopen': 0, 'acct': self._pfx_uid()}
            S['cur'] = cur; self._pfx_log(f'開始錄 @{u}（{cur["name"]}）' + (f' #場次 {sid}' if sid else '') + f'・用{self._pfx_acct_name()}')
        if float(cur.get('next_t') or 0) > time.time(): return
        vv = self._pfx_vol(adb, ser)                                              # V1.1.74 先靜音：錄影還沒開始那幾秒手機不出聲
        if vv: S['vol0'] = vv
        self._pfx_vol(adb, ser, 0)
        self._pfx_wake(adb, ser); bv = self._pfx_bright(adb, ser)                 # V1.1.70 開播：亮起來、亮度照設定（預設 50%）
        self._pfx_sh(adb, ser, 'input keyevent KEYCODE_HOME', 8); time.sleep(1)   # V1.1.71 先回桌面再進直播間
        act = self._pfx_open(adb, ser, u)
        if act:                                                                   # 開錄前先看一眼：黑畫面就回桌面再開一次
            time.sleep(3); sh_ = self._pfx_shot(adb, ser)
            for k_ in range(2):                                                  # V1.1.72 黑畫面／不在直播間／有錯誤訊息 → 回桌面再開（最多 2 次）
                fg2, act2 = self._pfx_fg(adb, ser); et2 = self._pfx_ui_err(adb, ser)
                bad_ = ('黑畫面' if (sh_ is not None and sh_[0] < 10 and sh_[1] < 6) else '') or (f'錯誤訊息「{et2}」' if et2 else '') or (f'不在直播間（{(act2 or "?").split(".")[-1]}）' if act2 and 'live' not in act2.lower() else '')
                if not bad_: break
                self._pfx_wake(adb, ser)
                if k_ == 0 or not self._pfx_hop(adb, ser, u):
                    self._pfx_log(f'開錄前看到{bad_} → 關掉 TikTok、再打開一次')
                    if fg2 and fg2 not in self.PFX_PKGS: self._pfx_sh(adb, ser, 'input keyevent KEYCODE_BACK', 8)
                    self._pfx_sh(adb, ser, 'input keyevent KEYCODE_HOME', 8); time.sleep(1.5); act = self._pfx_open(adb, ser, u) or act
                time.sleep(4); sh_ = self._pfx_shot(adb, ser)
        if not act: self._pfx_log('等 12 秒還沒看到 TikTok 在前面（照樣開始錄，之後會再試著打開）')
        else: time.sleep(3)                                                      # 等直播間畫面出來
        cur['seg'] = int(cur.get('seg') or 0) + 1
        ts = time.strftime('%Y%m%d_%H%M%S', time.localtime(cur['ls']))
        nice = re.sub(r'[\\/:*?"<>|\s]+', '_', f'{cur["name"]}_{ts}_#{cur["sid"] or "x"}_手機特效')   # 最後的檔名（暱稱_開播時間_#場次）
        asc = re.sub(r'[^A-Za-z0-9_.-]+', '_', f'pfx_{u}_{ts}_{cur["sid"] or "x"}')                   # 錄影中的暫存檔名只用英數（scrcpy／FFmpeg 不怕路徑編碼）
        def nm_(k): return (nice + (f'_p{k}' if k > 1 else ''), f'{asc}_p{k}.mkv')
        while True:                                                              # 同一場停過又錄（太熱、換人又換回來）→ 往下編號，不蓋掉
            cur['base'], fn_ = nm_(cur['seg']); f = self._pfx_tmp() / fn_
            if not (f.exists() or f.with_suffix('.mp4').exists() or (self._pfx_vdir(u) / (cur['base'] + '.mp4')).exists() or (self._pfx_vdir(u) / (cur['base'] + '.mkv')).exists()): break
            cur['seg'] += 1
        lg = f.with_suffix('.log')
        mb = max(2, min(20, int(cfg.get('mbps') or 8))); ms = max(720, min(2400, int(cfg.get('max_size') or 1920)))
        v = [int(x) for x in re.findall(r'\d+', self._pfx_scr_ver(scr))[:2]] or [0, 0]
        args = [scr, '-s', ser, '--no-control', f'--record={f}', '--record-format=mkv', '--audio-source=output', f'--video-bit-rate={mb}M', f'--max-size={ms}', '--max-fps=30']
        args.insert(3, '--no-window' if v >= [2, 5] else '--no-playback')
        try:
            fh = open(lg, 'ab'); p = subprocess.Popen(args, stdout=fh, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, **_no_window_kwargs()); fh.close()
        except Exception as e:
            self._pfx_log(f'開不了錄影程式：{e!r}'); cur['next_t'] = time.time() + 60; return
        S['proc'] = p; cur.update(file=str(f), t0=time.time(), chk=time.time(), bad=0, next_t=time.time() + 30)
        def vol_back_(p=p, v=int(S.get('vol0') or 7)):                           # 錄影接手聲音後（手機本來就不出聲）把音量調回來，確保錄得到聲音
            time.sleep(4)
            if p.poll() is None: self._pfx_vol(adb, ser, v)
        threading.Thread(target=vol_back_, daemon=True).start()
        self._pfx_log(f'第 {cur["seg"]} 段開始錄：{cur["base"]}（{mb} Mbps、長邊 {ms}）')

    def _pfx_stop(self, S, adb, ser, why):
        cur = S.get('cur'); self._pfx_kill(S)
        if cur: self._pfx_seg_done(cur); self._pfx_log(f'停止錄 @{cur["u"]}（{why}）')
        S['cur'] = None
        if adb and ser:
            self._pfx_sh(adb, ser, 'am start -a android.intent.action.MAIN -c android.intent.category.HOME', 10)   # 回桌面（不用按鍵，沒開安全設定也行）；不關「充電時螢幕不休眠」
            self._pfx_kill_tk(adb, ser)                                                 # V1.1.74 回桌面後把 TikTok 完全關掉（不然在背景一直播、耗電、有聲音）
            self._pfx_bright(adb, ser, 1); S['idle_on_t'] = time.time()                 # V1.1.71 下播：回桌面、亮度最低，1 分鐘後關螢幕

    def _pfx_seg_done(self, cur):
        f = (cur or {}).get('file')
        if not f: return
        cur['file'] = None; meta = {k: cur.get(k) for k in ('u', 'name', 'sid', 'ls', 'seg', 't0', 'base')}; meta['t1'] = time.time(); meta['wrong'] = bool(cur.pop('wrong', False))   # V1.2.11 這段後面錄到別人（聲音比對發現）
        threading.Thread(target=self._pfx_finish, args=(f, meta), daemon=True, name='TikLivePhoneFxFin').start()

    def _pfx_idx(self):
        """phone_fx_index.json（V1.1.82 檔案沒變就用記憶體裡的，每次回傳一份新的清單）."""
        p = self._pfx_idx_path()
        try: k = (p.stat().st_mtime_ns, p.stat().st_size)
        except Exception: return []
        c = self.__dict__.get('_pfx_idx_c')
        if c and c[0] == k: return [dict(x) for x in c[1]]
        try: L = list(json.loads(p.read_text(encoding='utf-8')) or [])
        except Exception: return []
        self.__dict__['_pfx_idx_c'] = (k, L); return [dict(x) for x in L]

    def _pfx_finish(self, f, meta):
        """背景：MKV → MP4（不重新壓縮、idle）→ 搬到影片資料夾 → 記到 phone_fx_index.json. 太短（<15 秒）的丟掉."""
        src = Path(f); time.sleep(2)
        try:
            if not src.is_file():
                try: src.with_suffix('.log').unlink()
                except Exception: pass
                return
            if meta['t1'] - float(meta.get('t0') or meta['t1']) < 15 or src.stat().st_size < 300 * 1024:
                src.unlink(); self._pfx_log(f'第 {meta.get("seg")} 段太短，不留')
                if meta.get('base'): shutil.rmtree(self._pfx_tmp() / 'shots' / str(meta['base']), ignore_errors=True)
                try: src.with_suffix('.log').unlink()
                except Exception: pass
                return
            out = src.with_suffix('.mp4'); ff = self._experiment_ffmpeg(); ok = False
            if ff:
                try:
                    r = subprocess.run([ff, '-y', '-v', 'error', '-i', str(src), '-map', '0', '-c', 'copy', '-movflags', '+faststart', str(out)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=3600, **_no_window_kwargs(idle=True))
                    ok = r.returncode == 0 and out.is_file() and out.stat().st_size > src.stat().st_size * 0.8
                except Exception: ok = False
            fin = out if ok else src
            if ok: src.unlink()
            else:
                try: out.unlink()
                except Exception: pass
            stem = meta.get('base') or fin.stem; dst = self._pfx_vdir(meta['u']) / (stem + fin.suffix); k_ = 2
            while dst.exists(): dst = dst.with_name(f'{stem}_{k_}{fin.suffix}'); k_ += 1
            _calm_move(self, fin, dst)
            try: fin.with_suffix('.log').unlink()
            except Exception: pass
            iid = None
            try:                                                                # V1.1.66 接回放的「手機」版本：用聲音對齊（跟手機錄屏同一套），對不上用錄影時間
                iid = self._phr_add(dst, dst.name, dst.stat().st_size, src='pfx'); it = self._phr_db()['items'][iid]
                it.update(hint=meta['u'], start=float(meta.get('t0') or 0), pfx=1, pfx_sid=meta.get('sid')); self._phr_save(); self._phr_kick()
            except Exception as e: self._pfx_log(f'接回放失敗：{e!r}')
            shd = None
            try:                                                                # V1.1.71 每 30 秒的手機截圖 → 影片旁邊「…_預覽」資料夾（檔名＝影片第幾秒）
                sd = self._pfx_tmp() / 'shots' / str(meta.get('base') or '')
                if meta.get('base') and sd.is_dir() and any(sd.iterdir()):
                    shd = dst.with_name(dst.stem + '_預覽'); k_ = 2
                    while shd.exists(): shd = dst.with_name(f'{dst.stem}_預覽{k_}'); k_ += 1
                    shutil.move(str(sd), str(shd))
                elif sd.is_dir(): shutil.rmtree(sd, ignore_errors=True)
            except Exception as e: self._pfx_log(f'預覽圖搬移失敗：{e!r}')
            if meta.get('wrong'): self._pfx_log(f'這段（{dst.name}）聲音比對發現錄到別人 → 不自動上傳 YouTube，檔案留著給你看')   # V1.2.11
            else: self._pfx_yt_add(dst, meta)
            L = self._pfx_idx(); L.append(dict(meta, f=str(dst), sz=dst.stat().st_size, mp4=ok, phr=iid, shots=str(shd) if shd else None)); L = L[-2000:]
            p = self._pfx_idx_path(); tp = p.with_suffix('.tmp'); tp.write_text(json.dumps(L, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)
            self._pfx_log(f'✔ 存好：{dst}（{dst.stat().st_size/1e9:.2f} GB' + ('' if ok else '，MKV 沒換成 MP4') + '）')
        except Exception as e: self._pfx_log(f'收尾出錯：{e!r}（檔案留在 {src}）')

    def _pfx_tools_get(self):
        """背景：從 scrcpy 官方 GitHub 下載最新 Windows 版（內含 adb），比對 GitHub 給的 SHA-256，解壓到 tools\\scrcpy."""
        S = self._pfx_S()
        if S.get('dl_run'): return
        S['dl_run'] = True; S['dl'] = '查最新版…'
        try:
            import hashlib, zipfile
            J_ = json.load(self._cu_open('https://api.github.com/repos/Genymobile/scrcpy/releases/latest', 30))
            a = next((x for x in J_.get('assets') or [] if re.fullmatch(r'scrcpy-win64-v[\d.]+\.zip', str(x.get('name') or ''))), None)
            if not a: raise RuntimeError('找不到 Windows 版檔案')
            dg = str(a.get('digest') or ''); tot = int(a.get('size') or 0)
            tmp = Path(PACKAGE_ROOT) / 'tools' / (a['name'] + '.part'); tmp.parent.mkdir(parents=True, exist_ok=True)
            h = hashlib.sha256(); n = 0
            with self._cu_open(a['browser_download_url'], 60) as r, open(tmp, 'wb') as fh:
                while True:
                    b = r.read(256 * 1024)
                    if not b: break
                    fh.write(b); h.update(b); n += len(b); S['dl'] = f'下載 {a["name"]} {n/1e6:.1f}/{tot/1e6:.1f} MB'
            if dg.startswith('sha256:') and dg[7:].lower() != h.hexdigest(): raise RuntimeError('SHA-256 對不上，不用這個檔')
            dst = self._pfx_tdir(); new = dst.with_name('scrcpy.new')
            shutil.rmtree(new, ignore_errors=True); new.mkdir(parents=True)
            with zipfile.ZipFile(tmp) as z:
                for m in z.infolist():
                    nm = m.filename.replace('\\', '/'); ps = [x for x in nm.split('/') if x]
                    if len(ps) > 1: ps = ps[1:]                                  # 拿掉最上層資料夾
                    if not ps or m.is_dir() or '..' in ps: continue
                    o = new.joinpath(*ps); o.parent.mkdir(parents=True, exist_ok=True)
                    with z.open(m) as zi, open(o, 'wb') as fo: shutil.copyfileobj(zi, fo)
            if not (new / 'scrcpy.exe').is_file() or not (new / 'adb.exe').is_file(): raise RuntimeError('壓縮檔裡沒有 scrcpy.exe／adb.exe')
            if dst.exists():
                try: self._pfx_run([str(dst / 'adb.exe'), 'kill-server'], 10)
                except Exception: pass
                shutil.rmtree(dst, ignore_errors=True)
            os.replace(new, dst); tmp.unlink(); S['tools_c'] = None
            S['dl'] = f'✔ 裝好 {a["name"]}' + ('（SHA-256 比對過）' if dg.startswith('sha256:') else ''); self._pfx_log(S['dl'])
        except Exception as e:
            S['dl'] = f'✖ 下載失敗：{e}'; self._pfx_log(S['dl'])
        finally: S['dl_run'] = False

    def _pfx_info_web(self):
        S = self._pfx_S(); cfg = self._pfx_cfg(); cur = dict(S.get('cur') or {}) if S.get('cur') else None; now = time.time()
        if not S.get('gen') and self._pfx_tools(): self._pfx_start()               # 打開這頁（或剛裝好 scrcpy）→ 背景開始看手機
        if cur:
            try: cur['size'] = os.path.getsize(cur['file']) if cur.get('file') else 0
            except Exception: cur['size'] = 0
            cur['rec'] = S.get('proc') is not None and S['proc'].poll() is None
            cur.pop('segs', None)
        es = dict(getattr(self, 'engine_status', {}) or {}); st = dict(getattr(self, 'stream_live_start', {}) or {})
        live = sorted([[u, self.streamer_names.get(u, u), float(st.get(u) or 0)] for u, v in es.items() if v == 'LIVE'], key=lambda x: -x[2])
        T = self._pfx_tools()
        PD = self._phr_db()['items']
        up_sids = sorted({int(x.get('sid')) for x in PD.values() if x.get('st') == 'ok' and not x.get('pfx') and not x.get('psid') and x.get('sid')})
        unal = [{'sid': int(x['sid']), 'id': str(x.get('id') or k), 'name': Path(str(x.get('path') or '')).name} for k, x in PD.items() if self._phr_unal(x)][-20:]   # V1.1.82 聲音沒對上、還沒手動對齊的上傳   # V1.1.75 有上傳的手機／平板錄屏的場次
        rec = [dict(x, f=Path(x['f']).name, i=i, al=(lambda it: 'ok' if it.get('st') == 'ok' and 'pfx' in it and '用錄影時間' not in str(it.get('msg') or '') else ('time' if it.get('st') == 'ok' else ('wait' if it.get('st') in ('wait', 'run') else '')))(PD.get(str(x.get('phr') or '')) or {}))
               for i, x in enumerate(self._pfx_idx())][-30:][::-1]
        try: S['rno'] = {u: i for i, u in enumerate(self._roster_ids(), 1)}
        except Exception: pass
        pz = self._paused() if hasattr(self, '_paused') else {}
        sl = [{'u': u, 'name': self.streamer_names.get(u, u), 'live': es.get(u) == 'LIVE', 'lt': float(st.get(u) or 0), 'pz': u in pz} for u in self._pfx_order(cfg)]
        sw = dict(S['sw'], left=max(0, round(float(S['sw']['at']) - now))) if S.get('sw') else None
        return {'ok': True, 'now': now, 'tools': bool(T), 'tdir': str(self._pfx_tdir()), 'scrv': (self._pfx_scr_ver(T[1]) if T else ''), 'dl': S.get('dl') or '', 'dl_run': bool(S.get('dl_run')),
                'dev': dict(S.get('dev') or {}), 'cur': cur, 'man': S.get('man'), 'hot': bool(S.get('hot')), 'wait': S.get('wait') or '', 'run': bool(S.get('gen')),
                'up_sids': up_sids, 'unal': unal, 'mj': dict(S.get('mj') or {}), 'acct': self._pfx_uid(), 'rest': {k: v for k, v in (S.get('rest') or {}).items() if float(v) > now}, 'tk_bad': S.get('tk_bad'),
                'shot': dict(S.get('shot') or {}), 'alerts': list(S.get('alerts') or []), 'gj': dict(S.get('gj') or {}), 'gl': self._pfx_glist(), 'rb_t': S.get('rb_t'),
                'cfg': cfg, 'live': live, 'sl': sl, 'sw': sw, 'log': list(S.get('log') or [])[-40:][::-1], 'rec': rec,
                'gr': {u: self._rv_grade_of(u) for u in [x[0] for x in live] + list(cfg.get('users') or [])}}

    def _pfx_set(self, d):
        S = self._pfx_S(); op = str(d.get('op') or ''); cfg = self._pfx_cfg()
        if op == 'rec':
            u = str(d.get('u') or '').strip().lstrip('@')
            if (getattr(self, 'engine_status', {}) or {}).get(u) != 'LIVE': return {'ok': False, 'message': f'@{u} 現在不在直播中（程式要先偵測到他開播）'}
            S['man'] = {'u': u, 't': time.time()}; self._pfx_log(f'手動指定錄 @{u}（測試）')
            if not S.get('gen'): self._pfx_start()
            return {'ok': True, 'message': f'📱 開始準備錄 @{u}：手機會自己打開直播間（約 20 秒）'}
        if op == 'stop':
            S['man'] = None                                                     # 背景那條 3 秒內看到沒有目標 → 停、收尾（只讓它一條處理，不會收尾兩次）
            if S.get('cur'): S['cur']['off_t'] = 0
            if cfg.get('auto'): cfg['auto'] = False; self._pfx_cfg_save(cfg); self._pfx_log('自動錄關掉（按了停止）')
            return {'ok': True, 'message': '⏹ 停止錄影，檔案在背景收尾'}
        if op == 'auto':
            cfg['auto'] = bool(d.get('on')); self._pfx_cfg_save(cfg); self._pfx_log('自動錄 ' + ('打開' if cfg['auto'] else '關掉'))
            if cfg['auto'] and not S.get('gen'): self._pfx_start()
            return {'ok': True, 'message': '已' + ('打開' if cfg['auto'] else '關掉') + '自動錄'}
        if op == 'apply':                                                       # V1.1.65 拖好順序按「套用」
            L = []
            for u in d.get('users') or []:
                u = str(u).strip().lstrip('@')
                if u and u not in L: L.append(u)
            cfg['users'] = L[:300]; self._pfx_cfg_save(cfg); self._pfx_log('套用新順序：' + '、'.join(L[:5]) + ('…' if len(L) > 5 else ''))
            if not S.get('gen') and self._pfx_tools(): self._pfx_start()
            return {'ok': True, 'message': '✔ 已套用' + ('（正在錄的不是新的第一順位會倒數 10 秒換人）' if cfg.get('auto') and S.get('cur') else '')}
        if op == 'users':
            L = []
            for u in d.get('users') or []:
                u = str(u).strip().lstrip('@')
                if u and u not in L: L.append(u)
            cfg['users'] = L[:50]; self._pfx_cfg_save(cfg); return {'ok': True, 'message': f'名單 {len(L)} 位'}
        if op == 'opt':
            for k, lo, hi in (('mbps', 2, 20), ('max_size', 720, 2400), ('temp_stop', 38, 60), ('temp_ok', 30, 55), ('off_grace', 30, 900), ('bright', 1, 100)):
                if k in d:
                    try: cfg[k] = max(lo, min(hi, int(d[k])))
                    except Exception: pass
            self._pfx_cfg_save(cfg); return {'ok': True, 'message': '已存'}
        if op == 'tools':
            threading.Thread(target=self._pfx_tools_get, daemon=True, name='TikLivePhoneFxDl').start(); return {'ok': True, 'message': '開始下載 scrcpy（官方 GitHub）'}
        if op == 'gclip': return self._pfx_gclip(d)
        if op == 'mix': return self._mix_save(int(d.get('sid') or 0), None if d.get('reset') else (d.get('plan') or []))   # V1.1.75
        if op == 'mixout': return self._mix_out(int(d.get('sid') or 0))
        if op == 'mixalign': return self._mix_align(d)                         # V1.1.76
        if op == 'gav_save': return self._gav_save(d)                           # V1.1.77 禮物陣列影片
        if op == 'gav_out': return self._gav_out(d)
        if op == 'gav_onset':                                                   # V1.1.87 🪄 自動對齊：每格找特效出現的時間
            out = {}
            for c in (d.get('cells') or [])[:120]:
                try: out[str(int(c['rid']))] = self._gav_onset(c['f'], float(c['pos']))
                except Exception: out[str(c.get('rid'))] = None
            return {'ok': True, 'on': out}
        if op == 'glearn': return self._pfx_learn_add(d)
        if op == 'reboot':
            T = self._pfx_tools(); dev = S.get('dev') or {}
            if not T or dev.get('st') != 'ok': return {'ok': False, 'message': '手機還沒連上'}
            if S.get('cur'): return {'ok': False, 'message': '正在錄，先停止再重開'}
            S['rb_t'] = time.time(); self._pfx_log('🔄 手動重開手機'); threading.Thread(target=lambda: self._pfx_run([T[0], '-s', dev['serial'], 'reboot'], 20), daemon=True).start()
            return {'ok': True, 'message': '🔄 手機重開中（約 1 分鐘後會自己連回來、亮度調到最低）'}
        if op == 'rb_on': cfg['rb_on'] = bool(d.get('on')); self._pfx_cfg_save(cfg); return {'ok': True, 'message': '已存'}
        if op == 'ctl':                                                         # V1.1.71 手動控制（任何裝置按都行）
            T = self._pfx_tools(); dev = S.get('dev') or {}; a = str(d.get('a') or '')
            if not T or dev.get('st') != 'ok': return {'ok': False, 'message': '手機還沒連上'}
            adb, ser = T[0], dev['serial']; S['ctl_t'] = time.time()
            def run_(a=a, v=d.get('v')):
                try:
                    if a == 'wake': self._pfx_wake(adb, ser)
                    elif a == 'sleep': self._pfx_sh(adb, ser, 'input keyevent KEYCODE_SLEEP', 8)
                    elif a == 'home': self._pfx_wake(adb, ser); self._pfx_sh(adb, ser, 'input keyevent KEYCODE_HOME', 8)
                    elif a == 'tiktok': self._pfx_wake(adb, ser); self._pfx_sh(adb, ser, f'am start {self._pfx_uf()}-a android.intent.action.VIEW -d "https://www.tiktok.com/" -p {self._pfx_pkg()}', 15)
                    elif a == 'acct':
                        if not self._pfx_switch('手動'): self._pfx_log('沒有另一個可以用的帳號（沒有小米分身，或在休息）')
                    elif a == 'bright': self._pfx_bright(adb, ser, int(v or 50))
                    elif a == 'volup':                                           # V1.2.28 關掉小米防誤觸畫面（音量調回原本的）
                        self._pfx_winlog(adb, ser, '手動按音量+之前')                # V1.2.32 你按的時候多半那層畫面還在：記下它是哪個視窗
                        try:
                            rcx_, xx_ = self._pfx_sh(adb, ser, 'rm -f /sdcard/tlm_ui3.xml; uiautomator dump --windows /sdcard/tlm_ui3.xml >/dev/null 2>&1; cat /sdcard/tlm_ui3.xml', 25)
                            tx_ = [t for t in re.findall(r'(?:text|content-desc)="([^"]{1,60})"', xx_ or '') if t.strip()]
                            self._pfx_log('（手動按音量+之前）畫面上的字：' + ('、'.join(tx_[:15])[:300] if tx_ else ('讀不到' if '<hierarchy' not in (xx_ or '') else '沒有字')))
                        except Exception: pass
                        v0_ = self._pfx_vol(adb, ser); self._pfx_sh(adb, ser, 'input keyevent KEYCODE_VOLUME_UP', 8); time.sleep(0.8)
                        if v0_ is not None: self._pfx_vol(adb, ser, v0_)
                    time.sleep(1.5 if a != 'tiktok' else 4)
                    S['info_t'] = 0; S['dev_t'] = 0
                    if a != 'sleep':
                        sh_ = self._pfx_shot(adb, ser)
                        if sh_ is not None: S['shot'] = {'t': time.time(), 'st': 'black' if (sh_[0] < 10 and sh_[1] < 6) else ('ok' if S.get('cur') else 'idle'), 'm': round(sh_[0], 1)}
                    else: S['shot'] = {'t': time.time(), 'st': 'sleep'}
                    self._pfx_log({'wake': '手動：亮屏', 'sleep': '手動：熄屏', 'home': '手動：回桌面', 'tiktok': '手動：開 TikTok', 'bright': f'手動：亮度 {v}%', 'shot': '手動：截一張', 'volup': '手動：按音量+（關掉防誤觸畫面）'}.get(a, a))
                except Exception as e: self._pfx_log(f'手動控制失敗：{e!r}')
            threading.Thread(target=run_, daemon=True, name='TikLivePfxCtl').start()
            return {'ok': True, 'message': {'wake': '☀ 亮屏', 'sleep': '🌙 熄屏', 'home': '🏠 回桌面', 'tiktok': '▶ 開 TikTok', 'bright': f'亮度 {d.get("v")}%', 'shot': '📷 截一張', 'volup': '🔊 音量+'}.get(a, a) + '（1～4 秒後畫面會更新）'}
        if op == 'idle_off': cfg['idle_off'] = bool(d.get('on')); self._pfx_cfg_save(cfg); return {'ok': True, 'message': '已存'}
        if op == 'test':
            T = self._pfx_tools(); dev = S.get('dev') or {}
            if not T or dev.get('st') != 'ok': return {'ok': False, 'message': '手機還沒連上'}
            def run_(T=T, ser=dev['serial']):
                self._pfx_sh(T[0], ser, 'input keyevent KEYCODE_WAKEUP', 8); time.sleep(0.6); self._pfx_sh(T[0], ser, 'wm dismiss-keyguard', 8)
                self._pfx_sh(T[0], ser, f'am start {self._pfx_uf()}-a android.intent.action.VIEW -d "https://www.tiktok.com/" -p {self._pfx_pkg()}', 15); time.sleep(5)
                fg, act = self._pfx_fg(T[0], ser); self._pfx_log(f'測試：前景 {fg or "?"} / {act or "?"}' + ('（✔ TikTok 打開了）' if fg in self.PFX_PKGS else '（✖ 沒看到 TikTok）'))
                S['info_t'] = 0
            threading.Thread(target=run_, daemon=True).start(); return {'ok': True, 'message': '叫醒手機、打開 TikTok…（5 秒後看下面紀錄）'}
        return {'ok': False, 'message': '不認得的操作'}

    def _pfx_thumbs(self, i):
        try:
            x = self._pfx_idx()[int(i)]; d = Path(x.get('shots') or '')
            if not x.get('shots') or not d.is_dir(): return {'ok': True, 'i': int(i), 'L': []}
            return {'ok': True, 'i': int(i), 'L': sorted(int(p.stem) for p in d.glob('*.jpg') if p.stem.isdigit())}
        except Exception: return {'ok': True, 'i': i, 'L': []}

    def _pf_live_ans(self, u, t):
        """V1.3.33 即時聊天室：觀眾問「主播幾歲／多高／什麼星座」→ 回傳主播資料那一項（「📏 162 cm」）；沒有就空字串. 每位主播的摘要 2 分鐘才讀一次."""
        try:
            t = str(t or '')
            if not u or not t or len(t) > 40 or not re.search(r'你|妳|主播|姊|姐|寶|宝|妹|\?|？|嗎|吗', t): return ''
            C = self.__dict__.setdefault('_pf_lq', {}); c = C.get(u)
            if not c or time.time() - c[0] > 120:                              # 讀檔放背景（不在畫面執行緒讀），這次先用舊的
                C[u] = (time.time(), c[1] if c else [])
                def wk(u=u):
                    try: C[u] = (time.time(), self._pf_quick(u) or [])
                    except Exception: pass
                threading.Thread(target=wk, name='TikLiveProfQ', daemon=True).start(); c = C[u]
            if not c[1]: return ''
            for k, rx in self.PF_LIVE_Q:
                if re.search(rx, t):
                    for x in c[1]:
                        if k in str(x[0]): return f"{str(x[0]).split(' ')[0]} {x[1]}"
            return ''
        except Exception: return ''
