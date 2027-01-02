"""V1.5.36 主程式瘦身：剪輯、轉檔。
從 app.py 的 MainWindow 原封不動搬出來，第一次用到才載入（app.py 的 _lz）；全域變數用的是 app.py 的。
改這裡的函式內容可以直接改；要加參數，app.py 那一行也要一起改（預設值寫在 app.py）。
"""
from __future__ import annotations


class MainWindow:
    def _clip_cfg(self):
        c = self.__dict__.get('_clip_cfg_c')
        if c is not None and threading.current_thread() is not threading.main_thread(): return json.loads(json.dumps(c))     # 背景執行緒不碰 QSettings
        d = {'pre': 3, 'post': 7, 'min': 0, 'names': [], 'auto': True, 'per': {}, 'gwin': {}, 'after': False}   # V1.2.72 after＝下播後自動剪（預設關）
        try:
            x = json.loads(self.ui_settings.value('clip_cfg', '') or '{}')
            if isinstance(x, dict): d.update({k: x[k] for k in d if k in x})
        except Exception: pass
        # V0.6.73 pre/post 可以是負的：剪「禮物 −pre 秒 ～ +post 秒」，例如 pre=-1、post=7 ＝ 禮物後 1～7 秒（禮物紀錄比畫面早時用）
        d['pre'] = max(-60, min(60, int(float(d['pre'] or 0)))); d['post'] = max(-59, min(120, int(float(d['post'] or 0))))
        if d['post'] < -d['pre'] + 1: d['post'] = -d['pre'] + 1
        d['min'] = max(0, int(float(d['min'] or 0))); d['names'] = [str(x) for x in (d['names'] or []) if str(x).strip()][:500]; d['auto'] = bool(d['auto']); d['after'] = bool(d.get('after'))
        per = {}                                                            # V0.6.69 每個直播間各自的「前幾秒／後幾秒」（留言和畫面的時間差每間不一樣）
        for u, v in (d.get('per') or {}).items() if isinstance(d.get('per'), dict) else []:
            try:
                a_ = max(-60, min(60, int(float(v[0])))); b_ = max(-59, min(120, int(float(v[1])))); per[str(u)] = [a_, max(b_, -a_ + 1)]
            except Exception: pass
        d['per'] = per
        gw = {}                                                             # V0.6.74 每種禮物各自的時間（例如大禮物要前後 10 秒）
        for n, v in (d.get('gwin') or {}).items() if isinstance(d.get('gwin'), dict) else []:
            try:
                a_ = max(-60, min(60, int(float(v[0])))); b_ = max(-59, min(120, int(float(v[1])))); gw[str(n)] = [a_, max(b_, -a_ + 1)]
            except Exception: pass
        d['gwin'] = gw
        self.__dict__['_clip_cfg_c'] = json.loads(json.dumps(d))
        return d

    def _clip_set_cfg(self, x):
        d = self._clip_cfg()
        for k in d:
            if k in (x or {}) and k != 'per': d[k] = x[k]
        if isinstance((x or {}).get('per_set'), dict):                      # {'u': 帳號, 'pre': 3, 'post': 7} 只改這一間
            ps = x['per_set']
            if ps.get('u'): d['per'][str(ps['u'])] = [ps.get('pre', d['pre']), ps.get('post', d['post'])]
        self.ui_settings.setValue('clip_cfg', json.dumps(d, ensure_ascii=False))
        return self._clip_cfg()

    def _clip_dirs(self, sid):
        sid = int(sid); out = []
        for root, pat in ((self._clip_ssd_root(), f'session_{sid}_*'), (self._clip_lib_root(), f'*_#{sid:05d}')):
            try: out += [d for d in root.glob(pat) if not self._badp_is(d) and d.is_dir()]   # V1.1.70 壞掉的資料夾不碰
            except Exception: pass
        return out

    def _clip_list(self, sid):
        """Every clip of a session (SSD folder first, then the library), sorted by the live time."""
        seen = {}; meta = {}
        for d in self._clip_dirs(sid):
            try: m = json.loads((d / 'clips.json').read_text(encoding='utf-8'))
            except Exception: m = {}
            for it in m.get('items') or []:
                if it.get('f') and it['f'] not in meta: meta[it['f']] = it
            try:
                for f in d.iterdir():
                    if f.suffix.lower() == '.mp4' and f.name not in seen and not f.name.endswith('.part.mp4'):
                        try: seen[f.name] = (f, f.stat().st_size)
                        except Exception: pass
            except Exception: pass
        out = []
        for n, (f, sz) in seen.items():
            it = dict(meta.get(n) or {}); it.update(f=n, sz=sz, path=str(f))
            it.setdefault('t0', 0); it.setdefault('gifts', [])
            out.append(it)
        out.sort(key=lambda x: (float(x.get('t0') or 0), x['f']))
        return out

    def _clip_sids(self):
        """{sid: number of clips} for the video browser list (cached 60 s; folder names + file counts only)."""
        c = self.__dict__.setdefault('_clip_sc', {'t': 0, 'm': {}})
        if time.time() - c['t'] < 60: return c['m']
        if c['t'] and not c.get('bg'):                                          # TK_V0.9.10 有舊的先給，背景再數（不讓清單等）
            c['bg'] = True
            def _r():
                try: self._clip_sids_build(c)
                except Exception: pass
                finally: c['bg'] = False
            threading.Thread(target=_r, name='TikLiveClipSids', daemon=True).start()
            return c['m']
        return self._clip_sids_build(c)

    def _clip_sids_build(self, c):
        m = {}
        for root, rx in ((self._clip_ssd_root(), r'^session_(\d+)_'), (self._clip_lib_root(), r'_#(\d+)$')):
            try:
                for d in root.iterdir():
                    mm = re.search(rx, d.name)
                    if mm and d.is_dir():
                        try: n = sum(1 for f in d.iterdir() if f.suffix.lower() == '.mp4' and not f.name.endswith('.part.mp4'))
                        except Exception: n = 0
                        if n: m[int(mm.group(1))] = m.get(int(mm.group(1)), 0) + n
            except Exception: pass
        c.update(t=time.time(), m=m); return m

    def _clip_pick(self, gifts, cfg):
        names = set(cfg.get('names') or []); mn = int(cfg.get('min') or 0)
        if not names and mn <= 0: return []
        return [g for g in gifts if ((g[2] in names) or (mn > 0 and int(g[4] or 0) >= mn)) and not _gift_no(g[2])]   # TK_V0.9.68 確認「不是互動禮物」的：任何剪輯都不剪（送禮紀錄照留）

    def _clip_plan(self, sid, cfg):
        """Windows to cut: [(k, a, b, [gifts])] - each picked gift gives [pos-pre, pos+post]; overlapping windows become one (max 180 s)."""
        G = self._vb_gifts(sid); files = list(G.get('files') or [])             # the same file list the gift positions were made with
        r = self._web_db('SELECT username FROM sessions WHERE id=?', (int(sid),)); pre, post = self._clip_win_for(cfg, str(r[0][0]) if r else '')
        pre, post = float(pre), float(post)
        allp = self._clip_pick(G.get('gifts') or [], cfg)
        pick = sorted([g for g in allp if g[5] is not None and g[6] is not None], key=lambda g: (g[5], g[6]))
        G['unmapped'] = len(allp) - len(pick)
        wins = []
        gw = cfg.get('gwin') or {}
        for g in pick:
            p_, q_ = (gw[g[2]] if g[2] in gw else (pre, post))
            a, b = max(0.0, float(g[6]) - float(p_)), float(g[6]) + float(q_)
            if wins and wins[-1][0] == g[5] and a <= wins[-1][2] and b - wins[-1][1] <= 180: wins[-1][2] = max(wins[-1][2], b); wins[-1][3].append(g)
            else: wins.append([g[5], a, b, [g]])
        return wins, files, G

    def _clip_lock(self):
        """ONE lock for every clip job / star / delete / move (kept on QApplication, so hot updates share it). RLock: a job may delete its old clips."""
        app = QApplication.instance(); lk = getattr(app, '_tlm_clip_rlock', None)
        if lk is None:
            with _CLIP_GUARD:
                lk = getattr(app, '_tlm_clip_rlock', None)
                if lk is None:
                    lk = threading.RLock()
                    try: setattr(app, '_tlm_clip_rlock', lk)
                    except Exception: pass
        return lk

    def _clip_make(self, sid, cfg, why, overwrite, bg):
        st = self._clip_state(); res = {'ok': False, 'message': '沒有執行'}
        try:
            res = self._clip_make_(sid, cfg, why, overwrite); return res
        finally:
            if bg: st['result'] = dict(res, sid=int(sid))
            st.update(running=False, t1=time.time())

    def _clip_make_(self, sid, cfg, why, overwrite):
        """Worker thread. Cut the planned windows that are not cut yet (a gift already inside a clip is not cut again).
        Lossless (-c copy, starts at the keyframe just before). Returns {'ok', 'made', 'skip', 'failed', 'n'}."""
        sid = int(sid); cfg = cfg or self._clip_cfg(); st = self._clip_state()
        if overwrite is None: overwrite = (why == '手動')          # V0.6.69 再剪一次：同一個禮物用新的時間重剪、蓋掉舊的（⭐ 的不蓋）；自動（刪 MP4 前）只補沒剪過的
        with self._clip_lock():
            st.update(running=True, sid=sid, done=0, total=0, msg='找禮物…', why=why, t0=time.time())
            try:
                wins, files, G = self._clip_plan(sid, cfg)
                if not files and G.get('unmapped') and why != '手動' and any(Path(x).suffix.lower() == '.flv' for x in (self._video_files('', [sid])[0] or [])):
                    return {'ok': False, 'message': '這場還是 FLV（還沒轉成 MP4），先不剪也先不刪', 'made': 0, 'failed': 1, 'n': len(self._clip_list(sid))}
                # 選到的禮物如果不在任何影片的時間裡（那段沒錄到影片），本來就沒有畫面可剪：略過
                have = self._clip_list(sid); covered = set(); starred = set()
                for it in have:
                    for g in it.get('gifts') or []:
                        k_ = self._clip_gkey(g)
                        if k_: covered.add(k_); (starred.add(k_) if it.get('star') else None)
                skip_set = starred if overwrite else covered
                todo = [w for w in wins if not all(self._clip_gkey(g) in skip_set for g in w[3])]
                newnames = []
                st.update(total=len(todo), msg=f'要剪 {len(todo)} 段')
                if not todo: return {'ok': True, 'made': 0, 'skip': len(wins), 'failed': 0, 'n': len(have)}
                ff = self._experiment_ffmpeg()
                if not ff: return {'ok': False, 'message': '找不到 ffmpeg', 'made': 0, 'failed': len(todo), 'n': len(have)}
                r = self._web_db('SELECT username FROM sessions WHERE id=?', (sid,)); u = str(r[0][0]) if r else 'x'
                root = self._clip_ssd_root(); root.mkdir(parents=True, exist_ok=True)
                if shutil.disk_usage(str(root)).free < 3 * 1024 ** 3: return {'ok': False, 'message': 'C 槽剩不到 3 GB，先不剪', 'made': 0, 'failed': len(todo), 'n': len(have)}
                d = root / f'session_{sid}_{self._lib_safe(u)}'; d.mkdir(exist_ok=True)
                mp = d / 'clips.json'
                try: meta = json.loads(mp.read_text(encoding='utf-8'))
                except Exception: meta = {'sid': sid, 'u': u, 'items': []}
                taken = {it['f'] for it in have}                                # 不寫到已經有的檔名（⭐ 的不會被蓋掉）
                for dd in self._clip_dirs(sid):
                    try: taken |= {f.name for f in dd.iterdir()}
                    except Exception: pass
                made = failed = reenc = 0
                kw = self._experiment_no_window_kwargs()
                if os.name == 'nt': kw['creationflags'] = kw.get('creationflags', 0) | 0x00004000
                for k, a, b, gs in todo:
                    src = files[k] if 0 <= k < len(files) else None
                    t0 = float(gs[0][0]) - (float(gs[0][6]) - a)
                    g1 = max(gs, key=lambda g: int(g[4] or 0))
                    base = f'{int(max(0, t0)) // 3600:02d}{int(max(0, t0)) % 3600 // 60:02d}{int(max(0, t0)) % 60:02d}_{self._lib_safe(g1[2])[:24]}_k{k}'; name = base + '.mp4'; nn = 2
                    while name in taken: name = f'{base}_{nn}.mp4'; nn += 1
                    taken.add(name)
                    out = d / name; tmp = d / (name[:-4] + '.part.mp4')
                    ok = False
                    if not (src and Path(src).exists()):                       # 那個影片檔已經不在了：沒東西可剪，也沒東西要刪
                        st.update(done=made + failed, msg=f'已剪 {made} 段'); continue
                    if src and Path(src).exists():
                        ok, how, a2 = self._clip_cut(ff, src, a, b, tmp, kw)       # V0.6.71 從關鍵畫面開始剪、檢查畫面能不能解碼，不行就只重新壓縮畫面
                        if ok:
                            try: os.replace(str(tmp), str(out))
                            except Exception: ok = False
                        if ok and how != 'copy': reenc += 1
                        if ok: t0 -= (a - a2); a = a2                               # 實際從哪裡開始（關鍵畫面）
                    if not ok:
                        failed += 1
                        try: tmp.unlink()
                        except Exception: pass
                    else:
                        made += 1; newnames.append(name)
                        meta['items'] = [x for x in meta.get('items') or [] if x.get('f') != name] + [{'f': name, 'k': k, 'a': round(a, 2), 'b': round(b, 2), 't0': round(t0, 1), 't1': round(t0 + (b - a), 1),
                                                                                                       'gifts': [list(g) for g in gs], 'top': [g1[1], g1[2], int(g1[3] or 1), int(g1[4] or 0)], 'made': round(time.time()), 'why': why}]
                        try: tmp2 = mp.with_suffix('.tmp'); tmp2.write_text(json.dumps(meta, ensure_ascii=False), encoding='utf-8'); os.replace(tmp2, mp)
                        except Exception: pass
                    st.update(done=made + failed, msg=f'已剪 {made} 段' + (f'，失敗 {failed}' if failed else ''))
                replaced = 0
                if overwrite and made and not failed:                       # 舊的（沒加 ⭐）：裡面的禮物這次都重剪了 → 刪掉舊的
                    cut = {self._clip_gkey(g) for w in todo for g in w[3]}
                    old = [it['f'] for it in have if not it.get('star') and it['f'] not in newnames and it.get('gifts') and all(self._clip_gkey(g) in cut for g in it['gifts'])]
                    if old: replaced = int(self._clip_delete(sid, old).get('deleted') or 0)
                self.__dict__.get('_clip_sc', {}).update(t=0)
                self._wd_log(f'禮物片段（{why}）：#{sid:05d} 剪了 {made} 段' + (f'，換掉舊的 {replaced} 段' if replaced else '') + (f'，失敗 {failed} 段' if failed else ''))
                return {'ok': failed == 0, 'made': made, 'skip': len(wins) - len(todo), 'failed': failed, 'n': len(self._clip_list(sid)),
                        'replaced': replaced, 'reenc': reenc, 'message': f'剪好 {made} 段' + (f'（其中 {reenc} 段無損剪會黑畫面，改成重新壓縮畫面）' if reenc else '') + (f'（換掉舊的 {replaced} 段，⭐ 的保留）' if replaced else '') + (f'，{failed} 段失敗（原本的 MP4 先不刪）' if failed else '')}
            except Exception as ex:
                return {'ok': False, 'message': f'剪片段失敗：{ex}', 'made': 0, 'failed': 1, 'n': 0}

    def _clip_keyframe(self, ff, src, a, kw):
        """The last keyframe at or before a (seconds in the source), found by decoding only keyframes of the 15 s before it."""
        s0 = max(0.0, a - 15.0)
        rc, err = self._clip_run([ff, '-hide_banner', '-nostdin', '-skip_frame', 'nokey', '-ss', f'{s0:.3f}', '-t', f'{a - s0 + 0.6:.3f}', '-copyts', '-i', src,
                                  '-map', '0:v:0', '-vf', 'showinfo', '-fps_mode', 'passthrough', '-f', 'null', '-'], kw, 60)
        ks = [float(x) for x in re.findall(r'pts_time:\s*([0-9.]+)', err)]
        ks = [k for k in ks if k <= a + 0.05]
        return max(ks) if ks else None

    def _clip_video_ok(self, ff, path, kw):
        """True when the clip's video decodes from its start (first picture within 1 s); a clip without video counts as ok."""
        rc, err = self._clip_run([ff, '-hide_banner', '-nostdin', '-i', str(path), '-map', '0:v:0?', '-t', '3', '-vf', 'showinfo', '-fps_mode', 'passthrough', '-f', 'null', '-'], kw, 60)
        if 'Video:' not in err: return True
        ts = [float(x) for x in re.findall(r'pts_time:\s*([0-9.]+)', err)]
        return bool(ts) and min(ts) <= 1.0 and len(ts) >= 3

    def _clip_cut(self, ff, src, a, b, tmp, kw):
        """1) lossless from the keyframe at/before a, no edit list (some phones / browsers show a black picture with edit lists);
        2) check the picture really decodes; 3) else re-encode the picture only (sound copied). Returns (ok, 'copy'|'video', start)."""
        kf = self._clip_keyframe(ff, src, a, kw)
        st = kf if kf is not None and a - kf <= 15 else a
        base = [ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-ss', f'{st:.3f}', '-i', src, '-t', f'{b - st:.3f}', '-map', '0:v:0?', '-map', '0:a:0?']
        rc, _e = self._clip_run(base + ['-c', 'copy', '-avoid_negative_ts', 'make_zero', '-use_editlist', '0', '-movflags', '+faststart', '-y', str(tmp)], kw)
        if rc == 0 and tmp.exists() and tmp.stat().st_size > 10000 and self._clip_video_ok(ff, tmp, kw): return True, 'copy', st
        enc = str(self.cfg('rec.video_encoder') or 'auto')
        venc = self._video_encoder_args(enc) if enc not in ('auto', '') else ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-threads', '2']
        base2 = [ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-ss', f'{a:.3f}', '-i', src, '-t', f'{b - a:.3f}', '-map', '0:v:0?', '-map', '0:a:0?']
        rc, _e = self._clip_run(base2 + venc + ['-c:a', 'copy', '-movflags', '+faststart', '-y', str(tmp)], kw, 300)
        if rc != 0 and venc[1] != 'libx264':                                    # 顯示卡壓不了：改用 CPU
            rc, _e = self._clip_run(base2 + ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-threads', '2', '-c:a', 'copy', '-movflags', '+faststart', '-y', str(tmp)], kw, 300)
        ok = rc == 0 and tmp.exists() and tmp.stat().st_size > 10000
        return ok, 'video', a

    def _clip_make_bg(self, sid, cfg):
        st = self._clip_state()
        if st.get('running'): return {'ok': False, 'message': '上一個擷取還在進行，請稍等'}
        st.update(running=True, sid=int(sid), done=0, total=0, msg='準備中…', result=None)
        def wk():
            try: self._clip_make(sid, cfg, bg=True)
            except Exception as ex: st['result'] = {'ok': False, 'message': str(ex), 'sid': int(sid)}; st['running'] = False
        threading.Thread(target=wk, name='TikLiveClip', daemon=True).start()
        return {'ok': True}

    def _clip_star(self, sid, f, on):
        """⭐ 的片段：再剪一次不會被蓋掉，也不能刪（要先取消星號）。"""
        sid = int(sid); f = str(f); lk = self._clip_lock()
        if not lk.acquire(timeout=3): return {'ok': False, 'message': '正在剪片段，稍等一下再按'}
        try: return self._clip_star_(sid, f, on)
        finally: lk.release()

    def _clip_star_(self, sid, f, on):
        for d in self._clip_dirs(sid):
            if not (d / f).exists(): continue
            mp = d / 'clips.json'
            try: m = json.loads(mp.read_text(encoding='utf-8')) if mp.exists() else {'sid': sid, 'items': []}
            except Exception: m = {'sid': sid, 'items': []}
            it = next((x for x in m.get('items') or [] if x.get('f') == f), None)
            if it is None: it = {'f': f}; m.setdefault('items', []).append(it)
            if on: it['star'] = True
            else: it.pop('star', None)
            tmp = mp.with_suffix('.tmp'); tmp.write_text(json.dumps(m, ensure_ascii=False), encoding='utf-8'); os.replace(tmp, mp)
            return {'ok': True, 'star': bool(on)}
        return {'ok': False, 'message': '找不到這段片段'}

    def _clip_delete_(self, sid, names, force):
        sid = int(sid); names = set(str(x) for x in (names or [])); gone = 0; err = []; starred = 0
        for it in self._clip_list(sid):
            if it['f'] not in names: continue
            if it.get('star') and not force: starred += 1; continue                # ⭐ 不刪
            for _ in range(5):
                try: Path(it['path']).unlink(); gone += 1; break
                except FileNotFoundError: break
                except Exception as ex:
                    if _ == 4: err.append(f"{it['f']}：{ex}")
                    else: time.sleep(0.6)
        for d in self._clip_dirs(sid):
            try:
                mp = d / 'clips.json'; m = json.loads(mp.read_text(encoding='utf-8')) if mp.exists() else None
                if m is not None:
                    m['items'] = [x for x in m.get('items') or [] if (d / str(x.get('f'))).exists()]
                    if m['items']: tmp = mp.with_suffix('.tmp'); tmp.write_text(json.dumps(m, ensure_ascii=False), encoding='utf-8'); os.replace(tmp, mp)
                    else: mp.unlink()
                if not any(d.iterdir()): d.rmdir()
            except Exception: pass
        self.__dict__.get('_clip_sc', {}).update(t=0)
        self._wd_log(f'禮物片段：#{sid:05d} 刪除 {gone} 段' + (f'（失敗 {len(err)}）' if err else ''))
        return {'ok': not err, 'deleted': gone, 'message': f'已刪除 {gone} 段片段' + (f'；{starred} 段有 ⭐ 不刪' if starred else '') + (f'；{len(err)} 段刪不掉（可能正在播放）' if err else ''), 'n': len(self._clip_list(sid))}

    def _clip_publish(self, loop):
        """_SnapLoop thread: a finished clip folder (no cutting for 2 min) moves SSD → library ALL_CLIP, one folder per minute."""
        if time.time() - getattr(loop, 'cpub_t', 0) < 60: return
        loop.cpub_t = time.time(); root = self._clip_ssd_root()
        if not root.exists(): return
        lk = self._clip_lock()
        if not lk.acquire(blocking=False): return                               # 正在剪／加星號／刪：下一分鐘再搬
        try: self._clip_publish_(loop, root)
        finally: lk.release()

    def _clip_publish_(self, loop, root):
        lane = getattr(QApplication.instance(), '_tlm_hdd_lane', None)
        if lane is not None and getattr(lane, 'cur', None): return
        st = self._clip_state()
        for d in sorted(root.iterdir(), key=lambda d: [int(t_) if t_.isdigit() else t_ for t_ in re.split(r'(\d+)', d.name)]):   # V1.4.97 場次 10000 以後也照數字排（不會排到 9999 前面）
            m = re.match(r'^session_(\d+)_', d.name)
            if not m or not d.is_dir(): continue
            sid = int(m.group(1))
            if st.get('running') and int(st.get('sid') or 0) == sid: continue
            if time.time() - (self.__dict__.get('_clip_pub_skip') or {}).get(sid, 0) < 3600: continue
            files = [f for f in d.iterdir() if f.is_file()]
            if not files:
                try: d.rmdir()
                except Exception: pass
                continue
            if time.time() - max(f.stat().st_mtime for f in files) < 120: continue
            r = self._web_db('SELECT username,started_at FROM sessions WHERE id=?', (sid,))
            u = str(r[0][0] or '') if r else ''; nick = self.streamer_names.get(u, u) or u or 'session'
            try: stp = datetime.fromisoformat(str(r[0][1])).strftime('%Y%m%d_%H%M%S')
            except Exception: stp = time.strftime('%Y%m%d_%H%M%S')
            ex = list(self._clip_lib_root().glob(f'*_#{sid:05d}'))
            tgt = ex[0] if ex else self._clip_lib_root() / f'{self._lib_safe(nick)}_{stp}_#{sid:05d}'
            tgt.mkdir(parents=True, exist_ok=True)
            try:                                                                # merge clips.json with what is already in the library
                old = json.loads((tgt / 'clips.json').read_text(encoding='utf-8')) if (tgt / 'clips.json').exists() else {'sid': sid, 'u': u, 'items': []}
                new = json.loads((d / 'clips.json').read_text(encoding='utf-8')) if (d / 'clips.json').exists() else {'items': []}
                names = {x.get('f') for x in new.get('items') or []}
                old['items'] = [x for x in old.get('items') or [] if x.get('f') not in names] + list(new.get('items') or [])
            except Exception: old = None
            mv = 0
            for f in sorted(files):
                if f.name == 'clips.json' or f.name.endswith('.part.mp4'): continue
                if loop.dead: return
                _calm_move(self, f, tgt / f.name); mv += 1; time.sleep(0.05)
            if old is not None:
                tj = tgt / 'clips.tmp'; tj.write_text(json.dumps(old, ensure_ascii=False), encoding='utf-8'); os.replace(tj, tgt / 'clips.json')
                try: (d / 'clips.json').unlink()
                except Exception: pass
            elif (d / 'clips.json').exists():                                   # TK_V1.0.98 clips.json 讀不懂：原本留在原地 → 每分鐘重搬一次（#04174 3 小時記了 163 次）；改成整份搬過去另存
                try: shutil.move(str(d / 'clips.json'), str(tgt / f'clips_壞掉_{time.strftime("%Y%m%d_%H%M%S")}.json'))
                except Exception: pass
            for f in d.iterdir():
                if f.is_dir() and not any(f.iterdir()):
                    try: f.rmdir()
                    except Exception: pass
            for f in d.iterdir():
                if f.name.endswith('.part.mp4'):
                    try: f.unlink()
                    except Exception: pass
            try: d.rmdir()
            except Exception: pass
            self.__dict__.get('_clip_sc', {}).update(t=0)
            if d.exists():                                                      # 還是搬不完：這一場 1 小時內不要再試（不會每分鐘重複）
                self.__dict__.setdefault('_clip_pub_skip', {})[sid] = time.time()
            if mv or old is not None: self._wd_log(f'禮物片段：#{sid:05d} 搬到 {tgt}' + (f'（{mv} 個檔）' if mv else ''))
            return

    def _split_projects(self):
        out = {}
        for root in self._split_roots():
            try: ds = [d for d in root.iterdir() if d.is_dir()]
            except Exception: continue
            for d in ds:
                try: m = json.loads((d / 'project.json').read_text(encoding='utf-8'))
                except Exception: m = {'id': d.name, 'name': d.name, 'items': []}
                pid = str(m.get('id') or d.name)
                files = {}
                try:
                    for f in d.iterdir():
                        if f.suffix.lower() == '.mp4' and not f.name.endswith('.part.mp4'): files[f.name] = f.stat().st_size
                except Exception: pass
                p = out.setdefault(pid, {'id': pid, 'name': m.get('name') or pid, 't': m.get('t') or 0, 'cfg': m.get('cfg') or {}, 'items': {}, 'dirs': [], 'status': m.get('status', '')})
                p['dirs'].append(str(d))
                for it in m.get('items') or []:
                    if it.get('f') in files and it['f'] not in p['items']: p['items'][it['f']] = dict(it, sz=files[it['f']], dir=str(d))
                for n, sz in files.items():
                    if n not in p['items']: p['items'][n] = {'f': n, 'sz': sz, 'dir': str(d)}
        res = []
        for p in out.values():
            items = sorted(p['items'].values(), key=lambda x: (str(x.get('u') or ''), float(x.get('ts') or 0), x['f']))
            p['items'] = items; p['n'] = len(items); p['bytes'] = sum(int(x.get('sz') or 0) for x in items); res.append(p)
        res.sort(key=lambda p: -float(p['t'] or 0))
        st = self._split_state()
        if st.get('running'):
            for p in res:
                if p['id'] == st.get('pid'): p['status'] = 'running'
        return res

    def _split_file(self, pid, f):
        if not re.fullmatch(r'[^\\/:*?"<>|]+\.mp4', str(f or '')) or '..' in str(f): return None
        for root in self._split_roots():
            try:
                for d in root.iterdir():
                    if not d.is_dir(): continue
                    if d.name == pid or d.name.startswith(pid + '_'):
                        p = d / f
                        if p.is_file(): return p
            except Exception: pass
        return None

    def _split_users(self):
        """Streamers that still have MP4, with how many sessions (worker thread)."""
        idx = self._vb_index(); by = {}
        if idx:
            ids = list(idx)
            for i in range(0, len(ids), 500):
                part = ids[i:i + 500]
                for sid, u in self._web_db(f'SELECT id,username FROM sessions WHERE id IN ({",".join("?" * len(part))})', tuple(part)): by[str(u)] = by.get(str(u), 0) + 1
        of = self._cat_of(); cats = {c['id']: c for c in self._cats()}
        rows = [{'u': u, 'name': self.streamer_names.get(u, u), 'n': n, 'cat': of.get(u, ''), 'color': (cats.get(of.get(u, '')) or {}).get('color', '')} for u, n in by.items()]
        rows.sort(key=lambda r: (-r['n'], r['name']))
        return {'rows': rows, 'cats': [{'id': c['id'], 'name': c['name'], 'color': c.get('color', '')} for c in cats.values()]}

    def _split_sessions(self, users, frm, to):
        idx = self._vb_index(); busy = self._busy_session_ids(); us = {str(u) for u in users}
        if not idx or not us: return []
        out = []; ids = [s for s in idx if s not in busy]
        try: t0 = datetime.strptime(str(frm)[:10], '%Y-%m-%d').timestamp() if frm else 0
        except Exception: t0 = 0
        try: t1 = datetime.strptime(str(to)[:10], '%Y-%m-%d').timestamp() + 86400 if to else 1e12
        except Exception: t1 = 1e12
        for i in range(0, len(ids), 500):
            part = ids[i:i + 500]
            for sid, u, lse, st in self._web_db(f'SELECT id,username,live_start_epoch,started_at FROM sessions WHERE id IN ({",".join("?" * len(part))})', tuple(part)):
                if str(u) not in us: continue
                try: t = float(lse) if lse else datetime.fromisoformat(str(st)).timestamp()
                except Exception: t = 0
                if t0 <= t < t1: out.append((int(sid), str(u), t))
        out.sort(key=lambda x: x[2]); return out

    def _split_gifts(self, users, frm, to):
        """Gift names in these streamers' sessions (that still have MP4) with how many and the price of one."""
        ss = self._split_sessions(users, frm, to); sids = [x[0] for x in ss]; by = {}
        for i in range(0, len(sids), 300):
            part = sids[i:i + 300]
            for g, n, unit in self._web_db(f'SELECT gift_name,COUNT(*),MAX(CAST(diamonds AS REAL)/MAX(1,COALESCE(count,1))) FROM gifts WHERE session_id IN ({",".join("?" * len(part))}) GROUP BY gift_name', tuple(part)):
                x = by.setdefault(str(g or ''), [0, 0]); x[0] += int(n or 0); x[1] = max(x[1], int(round(unit or 0)))
        rows = [{'g': g, 'n': v[0], 'unit': v[1], 'zh': _gift_zh(g), 'ia': _gift_ia(g), 'no': _gift_no(g)} for g, v in by.items() if g]
        rows.sort(key=lambda r: (not r['ia'], -r['unit'], -r['n'], r['g']))           # V0.6.76 互動禮物（影片看得到動畫）排最上面
        return {'sessions': len(ss), 'rows': rows, 'users': len(set(x[1] for x in ss))}

    def _split_make_bg(self, x):
        st = self._split_state()
        if st.get('running'): return {'ok': False, 'message': '上一個批量剪輯還在進行，請稍等'}
        users = [str(u) for u in (x.get('users') or []) if str(u).strip()][:500]
        names = [str(n) for n in (x.get('names') or []) if str(n).strip()][:500]
        if not users: return {'ok': False, 'message': '還沒有選主播'}
        if not names and not int(x.get('min') or 0): return {'ok': False, 'message': '還沒有選禮物'}
        base = self._clip_cfg()
        cfg = {'pre': int(x.get('pre', base['pre'])), 'post': int(x.get('post', base['post'])), 'min': int(x.get('min') or 0), 'names': names, 'per': {},
               'gwin': {str(k): v for k, v in (x.get('gwin') or {}).items()}}
        pid = 'p' + time.strftime('%Y%m%d_%H%M%S'); name = self._lib_safe(str(x.get('name') or '').strip() or time.strftime('%m%d_%H%M') + '_' + '+'.join(self.streamer_names.get(u, u) for u in users[:3]))[:50]
        st.update(running=True, pid=pid, done=0, total=0, msg='找場次…', result=None, cancel=False, t0=time.time())
        def wk():
            res = {'ok': False}
            try: res = self._split_make(pid, name, users, str(x.get('from') or ''), str(x.get('to') or ''), cfg)
            except Exception as ex: res = {'ok': False, 'message': f'批量剪輯失敗：{ex}'}
            finally:
                st['result'] = dict(res, pid=pid); st['running'] = False
        threading.Thread(target=wk, name='TikLiveSplit', daemon=True).start()
        return {'ok': True, 'id': pid}

    def _split_make(self, pid, name, users, frm, to, cfg):
        st = self._split_state(); ff = self._experiment_ffmpeg()
        if not ff: return {'ok': False, 'message': '找不到 ffmpeg'}
        root = self._split_roots()[0]; root.mkdir(parents=True, exist_ok=True)
        d = root / f'{pid}_{name}'; d.mkdir(exist_ok=True); mp = d / 'project.json'
        meta = {'id': pid, 'name': name, 't': round(time.time()), 'status': 'running', 'cfg': dict(cfg, users=users, frm=frm, to=to), 'items': []}
        def save():
            tmp = mp.with_suffix('.tmp'); tmp.write_text(json.dumps(meta, ensure_ascii=False), encoding='utf-8'); os.replace(tmp, mp)
        save()
        ss = self._split_sessions(users, frm, to); plans = []
        st.update(msg=f'找禮物（{len(ss)} 場）…')
        for sid, u, t in ss:
            if st.get('cancel'): break
            try: wins, files, G = self._clip_plan(sid, cfg)
            except Exception: continue
            for w in wins: plans.append((sid, u, t, files, w))
        st.update(total=len(plans), msg=f'要剪 {len(plans)} 段')
        kw = self._experiment_no_window_kwargs()
        if os.name == 'nt': kw['creationflags'] = kw.get('creationflags', 0) | 0x00004000
        made = failed = 0; taken = set()
        for sid, u, t, files, (k, a, b, gs) in plans:
            if st.get('cancel'): break
            try:
                if shutil.disk_usage(str(root)).free < 3 * 1024 ** 3: meta['status'] = 'C 槽空間不夠，停在這裡'; break
            except Exception: pass
            src = files[k] if 0 <= k < len(files) else None
            g1 = max(gs, key=lambda g: int(g[4] or 0)); gt = t + float(g1[0]) if t else 0
            nick = self.streamer_names.get(u, u)
            base = f"{self._lib_safe(nick)[:20]}_{datetime.fromtimestamp(gt).strftime('%m%d_%H%M%S') if gt else sid}_{self._lib_safe(g1[2])[:20]}"
            fname = base + '.mp4'; nn = 2
            while fname in taken: fname = f'{base}_{nn}.mp4'; nn += 1
            taken.add(fname); out = d / fname; tmp = d / (fname[:-4] + '.part.mp4'); ok = False
            if src and Path(src).exists():
                ok, how, a2 = self._clip_cut(ff, src, a, b, tmp, kw)
                if ok:
                    try: os.replace(str(tmp), str(out))
                    except Exception: ok = False
            if not ok:
                failed += 1
                try: tmp.unlink()
                except Exception: pass
            else:
                made += 1
                meta['items'].append({'f': fname, 'sid': sid, 'u': u, 'name': nick, 'ts': round(gt, 1), 't0': round(float(gs[0][0]) - (float(gs[0][6]) - a2), 1),
                                      'dur': round(b - a2, 1), 'top': [g1[1], g1[2], int(g1[3] or 1), int(g1[4] or 0)], 'n': len(gs)})
                if made % 5 == 0: save()
            st.update(done=made + failed, msg=f'已剪 {made} 段' + (f'，失敗 {failed}' if failed else ''))
        meta['status'] = '已取消' if st.get('cancel') else (meta['status'] if meta['status'] != 'running' else 'done'); save()
        self._wd_log(f'批量剪輯：{name} 剪了 {made} 段' + (f'，失敗 {failed} 段' if failed else ''))
        return {'ok': True, 'made': made, 'failed': failed, 'message': f'「{name}」輸出 {made} 段' + (f'，{failed} 段失敗' if failed else '') + ('（已取消）' if st.get('cancel') else '')}

    def _split_delete(self, pid, files):
        """files=None → the whole project."""
        gone = 0; err = []
        for root in self._split_roots():
            try: ds = [x for x in root.iterdir() if x.is_dir() and (x.name == pid or x.name.startswith(pid + '_'))]
            except Exception: continue
            for d in ds:
                if self._split_state().get('running') and self._split_state().get('pid') == pid: return {'ok': False, 'message': '這個專案還在輸出，先取消或等它做完'}
                if files is None:
                    try: n = sum(1 for f in d.iterdir() if f.suffix.lower() == '.mp4'); shutil.rmtree(d); gone += n
                    except Exception as ex: err.append(str(ex))
                    continue
                for f in files:
                    p = d / str(f)
                    if p.parent != d: continue
                    try: p.unlink(); gone += 1
                    except FileNotFoundError: pass
                    except Exception as ex: err.append(f'{f}：{ex}')
                try:
                    mp = d / 'project.json'; m = json.loads(mp.read_text(encoding='utf-8'))
                    m['items'] = [x for x in m.get('items') or [] if (d / str(x.get('f'))).exists()]
                    tmp = mp.with_suffix('.tmp'); tmp.write_text(json.dumps(m, ensure_ascii=False), encoding='utf-8'); os.replace(tmp, mp)
                except Exception: pass
        self._wd_log(f'批量剪輯：{pid} 刪除 ' + ('整個專案' if files is None else f'{gone} 支'))
        return {'ok': not err, 'deleted': gone, 'message': ('已刪除整個專案' if files is None else f'已刪除 {gone} 支') + (f'；{len(err)} 個刪不掉（可能正在播放／下載）' if err else '')}

    def _split_publish(self, loop):
        """_SnapLoop thread: a finished project folder (nothing new for 2 min) moves SSD → library SPLITTER."""
        if time.time() - getattr(loop, 'spub_t', 0) < 60: return
        loop.spub_t = time.time(); root = self._split_roots()[0]
        if not root.exists(): return
        lane = getattr(QApplication.instance(), '_tlm_hdd_lane', None)
        if lane is not None and getattr(lane, 'cur', None): return
        st = self._split_state()
        for d in sorted(root.iterdir(), key=lambda d: [int(t_) if t_.isdigit() else t_ for t_ in re.split(r'(\d+)', d.name)]):   # V1.4.97 場次 10000 以後也照數字排（不會排到 9999 前面）
            if not d.is_dir(): continue
            if st.get('running') and d.name.startswith(str(st.get('pid')) + '_'): continue
            files = [f for f in d.iterdir() if f.is_file()]
            if not files:
                try: d.rmdir()
                except Exception: pass
                continue
            if time.time() - max(f.stat().st_mtime for f in files) < 120: continue
            tgt = self._split_roots()[1] / d.name; tgt.mkdir(parents=True, exist_ok=True)
            for f in sorted(files, key=lambda f: f.name == 'project.json'):
                if loop.dead: return
                if f.name.endswith('.part.mp4') or f.suffix == '.tmp':
                    try: f.unlink()
                    except Exception: pass
                    continue
                _calm_move(self, f, tgt / f.name); time.sleep(0.05)
            try: d.rmdir()
            except Exception: pass
            self._wd_log(f'批量剪輯：{d.name} 搬到 {tgt}')
            return

    def _edit_state(self):
        app = QApplication.instance(); st = getattr(app, '_tlm_edit_st', None) if app is not None else self.__dict__.get('_edit_st')
        if st is None:
            st = {'running': False, 'q': [], 'cur': None, 'done': {}, 'lock': threading.Lock()}
            try:
                if app is not None: setattr(app, '_tlm_edit_st', st)
                else: self.__dict__['_edit_st'] = st
            except Exception: self.__dict__['_edit_st'] = st
        return st

    def _edit_scan(self, fresh, only):
        """{sid: [project]} from the SSD folder and the library (cached 20 s; worker threads)."""
        c = self.__dict__.setdefault('_edit_sc', {'t': 0, 'm': {}})
        if not fresh and not only and time.time() - c['t'] < 20: return c['m']
        if not fresh and not only and c['m'] and time.time() - c['t'] < 600 and threading.current_thread() is not threading.main_thread():      # 20 秒～10 分鐘：先給現有的，背景更新（改過剪輯的會把 t 歸零，不走這裡）
            if not c.get('busy'):
                c['busy'] = True
                def bg_():
                    try: self._edit_scan(True)
                    except Exception: pass
                    finally: c['busy'] = False
                threading.Thread(target=bg_, name='TikLiveEditScan', daemon=True).start()
            return c['m']
        tb_ = c['t']; m = {}; CH = self.__dict__.setdefault('_edit_ch', {}); keep = set()
        for root in self._edit_roots():
            try:
                with os.scandir(root) as it_: ds = [Path(e_.path) for e_ in it_ if self._EDIT_DIR_RE.search(e_.name) and e_.is_dir()]     # 一次列完，不用每個資料夾各問一次
            except Exception: continue
            for d in ds:
                mm = self._EDIT_DIR_RE.search(d.name)
                if not mm or only and int(mm.group(1)) != only: continue         # only＝只看這一場（打開回放、剪輯不用把全部專案問一遍）
                sid = int(mm.group(1)); eid = mm.group(2)
                try:                                                            # V1.5.37 資料夾和 project.json 都沒變 → 用上次讀的（以前打開回放頁、剪輯頁都把全部專案重讀一遍）
                    a_ = os.stat(d); 
                    try: b_ = os.stat(d / 'project.json'); k_ = (a_.st_mtime_ns, b_.st_mtime_ns, b_.st_size)
                    except OSError: k_ = (a_.st_mtime_ns, 0, 0)
                except OSError: k_ = None
                h_ = CH.get(str(d)); keep.add(str(d))
                if h_ and k_ and h_[0] == k_ and time.time() - a_.st_mtime > 10: meta, fl = h_[1], [dict(x) for x in h_[2]]
                else:
                    try: meta = json.loads((d / 'project.json').read_text(encoding='utf-8'))
                    except Exception: meta = {}
                    info = {x.get('f'): x for x in meta.get('files') or [] if isinstance(x, dict)}
                    fl = []
                    try:
                        for f in d.iterdir():
                            if f.suffix.lower() == '.mp4' and not f.name.endswith('.part.mp4'):
                                x = dict(info.get(f.name) or {'f': f.name, 'kind': 'seg'}); x['sz'] = f.stat().st_size; fl.append(x)
                    except Exception: k_ = None
                    if k_: CH[str(d)] = (k_, meta, [dict(x) for x in fl])
                pr = next((p for p in m.get(sid, []) if p['id'] == eid), None)
                if pr is None:
                    pr = {'id': eid, 'sid': sid, 'name': meta.get('name') or '', 't': meta.get('t') or 0, 'segs': meta.get('segs') or [], 'opt': meta.get('opt') or {},
                          'files': [], 'status': meta.get('status', ''), 'dirs': []}
                    m.setdefault(sid, []).append(pr)
                pr['dirs'].append(str(d)); have = {x['f'] for x in pr['files']}
                pr['files'] += [x for x in fl if x['f'] not in have]
                pr['files'].sort(key=lambda x: (x.get('kind') == 'all', int(x.get('i') or 0), x['f']))
        for L in m.values(): L.sort(key=lambda p: -float(p['t'] or 0))
        if only: return m
        for k in [k for k in list(CH) if k not in keep]: CH.pop(k, None)
        c.update(t=0 if tb_ > 0 and c['t'] == 0 else time.time(), m=m); return m          # 列到一半有人改了剪輯 → 下次再列

    def _edit_counts(self):
        """{sid: 段數}：歷史紀錄的「✂ 已剪輯（共 N 段）」— 每個還有影片的剪輯專案標了幾節，加總。"""
        out = {}
        try:
            for sid, L in self._edit_scan().items():
                n = sum((len(p.get('segs') or []) or len(p['files'])) for p in L if p['files'])
                if n: out[int(sid)] = n
        except Exception: pass
        return out

    def _edit_cut_files(self, sid, fresh):
        """V0.6.98 這場的「初剪」（影片快速瀏覽 v2 剪出來的）：剪輯器可以再拿來剪（MP4 刪了也還在）."""
        out = []
        try:
            for p in sorted(self._edit_scan(fresh=fresh).get(int(sid), []), key=lambda p: float(p.get('t') or 0)):
                if (p.get('opt') or {}).get('from') != 'grid': continue
                for f in p.get('files') or []:
                    for d in p.get('dirs') or []:
                        x = Path(d) / str(f.get('f') or '')
                        if x.is_file(): out.append(x); break
        except Exception: pass
        return out

    def _edit_src_files(self, sid, fresh):
        """MP4s of the session (_vb_index) + its 初剪 files, in this order (k = index)."""
        sid = int(sid); fs = list((self._vb_index(fresh=fresh).get(sid) if fresh else self._vb_look(sid)) or [])
        names = {p.name for p in fs}
        out = fs + [x for x in self._edit_cut_files(sid, fresh) if x.name not in names]
        try:                                                                    # V1.1.66 手機錄特效版也可以剪（放在最後，原本的編號不變）
            nm2 = {p.name for p in out}
            out += [Path(x['f']) for x in self._pfx_idx() if str(x.get('sid')) == str(sid) and Path(x['f']).name not in nm2 and Path(x['f']).is_file()]
        except Exception: pass
        return out

    def _edit_dur_cache(self):
        """TK_V0.9.11 每個 MP4 的長度記在 SSD（_DB_SSD/edit_dur.json）：同一個檔（路徑＋大小一樣）一輩子只跑一次 FFmpeg 量長度，熱更新、重開都不用重量."""
        dc = self.__dict__.get('_edit_dur')
        if dc is None:
            dc = {}
            try:
                for k, v in json.loads((Path(PACKAGE_ROOT) / '_DB_SSD' / 'edit_dur.json').read_text(encoding='utf-8')).items():
                    pth, _, sz = k.rpartition('|')
                    try: dc[(pth, int(sz))] = float(v)
                    except Exception: pass
            except Exception: pass
            self.__dict__['_edit_dur'] = dc
        return dc

    def _edit_dur_save(self):
        if time.time() - float(self.__dict__.get('_edit_dur_t', 0)) < 20: self.__dict__['_edit_dur_dirty'] = True; return
        self._edit_dur_t = time.time(); self.__dict__['_edit_dur_dirty'] = False
        try:
            dc = dict(self._edit_dur_cache()); pth = Path(PACKAGE_ROOT) / '_DB_SSD' / 'edit_dur.json'; tmp = pth.with_suffix(f'.{threading.get_ident()}.tmp')
            tmp.write_text(json.dumps({f'{k[0]}|{k[1]}': v for k, v in dc.items() if v}, ensure_ascii=False), encoding='utf-8'); os.replace(tmp, pth)
        except Exception: pass

    def _edit_sources(self, sid):
        """This session's MP4s for the editor: [{'k','name','dur'}] (lengths cached). V0.6.98 + 初剪 files (cut=True)."""
        fs = self._edit_src_files(sid); nv = len(self._vb_index().get(int(sid)) or [])
        ff = self._experiment_ffmpeg(); dc = self._edit_dur_cache(); out = []; new_ = False
        for k, p in enumerate(fs):
            try: key = (str(p), p.stat().st_size)
            except Exception: continue
            if key not in dc: dc[key] = ffmpeg_info(ff, p)[3] if ff else 0.0; new_ = True
            out.append({'k': k, 'name': p.name, 'dur': round(float(dc[key] or 0), 2), 'sz': key[1], 'path': str(p), 'cut': k >= nv and '手機特效' not in p.name, 'pfx': '手機特效' in p.name})
        if new_: self._edit_dur_save()
        return out

    def _edit_info(self, sid):
        sid = int(sid); r = self._web_db('SELECT username,live_start_epoch,started_at,ended_at FROM sessions WHERE id=?', (sid,))
        if not r: return {'ok': False, 'message': '找不到這一場'}
        u = str(r[0][0] or '')
        try: live = float(r[0][1]) if r[0][1] else datetime.fromisoformat(str(r[0][2])).timestamp()
        except Exception: live = 0
        try: G = self._vb_gifts(sid)
        except Exception: G = {}
        gifts = []
        GL = G.get('gifts') or []
        if len(GL) > 4000: GL = sorted(GL, key=lambda g: -(float(g[4] or 0) * float(g[3] or 1)))[:4000]      # 禮物太多：只畫比較大的
        for g in GL:
            try: gifts.append([int(g[5] or 0), round(float(g[6]), 1), str(g[1] or ''), str(g[2] or ''), int(g[3] or 1), int(g[4] or 0)])   # [檔, 秒, 誰, 禮物, 數量, 鑽]
            except Exception: pass
        st = self._edit_state()
        with st['lock']: cur = dict(st.get('cur') or {}); qn = sum(1 for j in st['q'] if j['sid'] == sid)
        fmap = []                                                              # V0.6.83 影片第幾秒 ↔ 開播第幾秒（留言、字幕浮在畫面上用）
        try:
            norm = lambda p_: os.path.normcase(os.path.abspath(str(p_)))
            files = [norm(p_) for p_ in (self._vb_index().get(sid) or [])]
            for p_ in self.video_parts_for(sid):
                if norm(p_['path']) in files:
                    se = float(p_['start_epoch']); ee = float(p_.get('end_epoch') or 0)
                    fmap.append([files.index(norm(p_['path'])), round(float(p_.get('offset') or 0), 3), round(se - live, 3) if live else 0, round(ee - se, 3) if ee else 0])
        except Exception: fmap = []
        nick = 'COALESCE(NULLIF(nickname,""),username)'
        chat = [[round(float(a) - live, 1) if live else 0, str(b or ''), str(c or '')] for a, b, c in self._web_db(f'SELECT ts,{nick},comment FROM comments WHERE session_id=? ORDER BY ts LIMIT 40000', (sid,)) if a]
        try: subs = self._stt_sub(sid).get('segs') or []
        except Exception: subs = []
        return {'ok': True, 'sid': sid, 'u': u, 'name': self.streamer_names.get(u, u), 'live': live, 'src': self._edit_sources(sid), 'gifts': gifts,
                'fmap': fmap, 'chat': chat, 'subs': subs,
                'projects': self._edit_projects(sid), 'busy': sid in self._busy_session_ids(),
                'job': {k: cur.get(k) for k in ('eid', 'sid', 'done', 'total', 'msg')} if cur.get('sid') == sid else None,
                'queued': qn}

    def _edit_thumb(self, sid, n, t, h, prio, step, fend):
        """V0.6.83 時間軸的小縮圖：C 槽 _EDIT_SSD\\_thumbs 快取；一次只做一張（不搶監控）. V0.6.85 有流暢版就從流暢版截（C 槽、比較快）.
        V0.6.98 h=360／720：影片快速瀏覽 v2 的大圖（只解關鍵格、很快；最多同時 2 張，跟小縮圖分開排）."""
        sid = int(sid); t = max(0, int(t)); n = str(n or ''); h = 160 if int(h or 160) not in (240, 360, 720) else int(h)
        if not n or '/' in n or '\\' in n or '..' in n: return None
        import hashlib
        d = self._edit_roots()[0] / '_thumbs' / (f"{sid}_{hashlib.md5(n.encode('utf-8')).hexdigest()[:10]}_" + ('h' if h == 160 else f'g{h}')); out = d / f'{t}.jpg'
        if out.exists():
            tc = self.__dict__.setdefault('_thumb_touch', {})                  # V0.7.01 有在看就延長（V0.7.20 v2 大圖：最後一次用過後 2 個月才清）
            if time.time() - tc.get(str(d), 0) > 600:
                tc[str(d)] = time.time()
                try: os.utime(str(d), None)
                except Exception: pass
            return out
        if h != 160:                                                            # V0.7.20 別的大小已經有了（例如閒置時先做好的 360）：直接用，不重做
            base_ = d.name[:d.name.rfind('_g')] if '_g' in d.name else ''
            for h2 in sorted((240, 360, 720), key=lambda x: (x < h, abs(x - h))):
                if h2 == h or not base_ or (h2 < h and int(prio or 0) >= 3): continue     # 閒置先做的：只有更大的才算有
                o2 = d.parent / f'{base_}_g{h2}' / f'{t}.jpg'
                if o2.exists(): return o2
            if base_:                                                           # TK_V0.8.34.016 精選保留的每 2 秒圖（C 槽）：最接近的那張直接用，不去 E 槽解
                f2_ = self._vg_2s_pick(d.parent / f'{base_}_g360' / '2s', t)
                if f2_ is not None: return f2_
        app = QApplication.instance(); ip = None; my_ev = None
        if h != 160:                                                            # V0.7.05 同一張正在做（例如一批一起做）：等它做好就好，不重做
            with _CLIP_GUARD:
                ip = getattr(app, '_tlm_vg_ip', None) if app is not None else self.__dict__.get('_tlm_vg_ip')
                if ip is None:
                    ip = {}
                    try: setattr(app, '_tlm_vg_ip', ip)
                    except Exception: self.__dict__['_tlm_vg_ip'] = ip
                ev = ip.get(str(out))
                if ev is None: my_ev = ip[str(out)] = threading.Event()
            if ev is not None:
                ev.wait(25)
                if out.exists(): return out
                with _CLIP_GUARD:                                               # 那一批沒做成這張：自己做
                    if str(out) in ip: return None
                    my_ev = ip[str(out)] = threading.Event()
        try: return self._edit_thumb_go(app, ip, sid, n, t, h, prio, step, fend, d, out)
        finally:
            if my_ev is not None:
                with _CLIP_GUARD: ip.pop(str(out), None)
                my_ev.set()

    def _edit_thumb_go(self, app, ip, sid, n, t, h, prio, step, fend, d, out):
        px = self._edit_proxy_path(sid, n); orig = next((p_ for p_ in self._edit_src_files(sid) if p_.name == n), None)
        cands = ([px] if px.exists() and h <= 360 else []) + ([orig] if orig is not None else []) + ([px] if px.exists() and h > 360 else [])
        if not cands: return None
        ff = self._experiment_ffmpeg()
        if not ff: return None
        an = '_tlm_thumb_lock' if h == 160 else '_tlm_vg_sem3'
        with _CLIP_GUARD:
            lk = getattr(app, an, None) if app is not None else self.__dict__.get(an)
            if lk is None:
                lk = threading.Lock() if h == 160 else threading.BoundedSemaphore(3)
                try: setattr(app, an, lk)
                except Exception: self.__dict__[an] = lk
        pq = None
        if h != 160:                                                            # V0.7.03 優先順序：0 畫面上的 → 1 這場其他的 → 2 預載下兩場；後面的等前面的做完才做
            with _CLIP_GUARD:
                pq = getattr(app, '_tlm_vg_prio', None) if app is not None else self.__dict__.get('_tlm_vg_prio')
                if pq is None:
                    pq = [0, 0, 0, 0]
                    try: setattr(app, '_tlm_vg_prio', pq)
                    except Exception: self.__dict__['_tlm_vg_prio'] = pq
                while len(pq) < 4: pq.append(0)                                 # V0.7.20 3＝閒置時先做（最後才輪到）
                prio = max(0, min(3, int(prio or 0))); pq[prio] += 1
        try:
            if pq is not None and prio > 0:
                t_end = time.time() + (6 if prio >= 3 else 25); got = False
                while not got:                                                  # 排隊時也一直讓：前面有更優先的就不搶
                    if time.time() > t_end: return None                       # 一直被搶先：這次先不做（之後會再來要）
                    if sum(pq[:prio]) == 0 and lk.acquire(blocking=False):
                        if sum(pq[:prio]) == 0: got = True
                        else: lk.release()
                    if not got: time.sleep(0.03)
                try: return self._edit_thumb_make(None, out, d, t, h, ff, cands, ip, step, fend)
                finally: lk.release()
            return self._edit_thumb_make(lk, out, d, t, h, ff, cands, ip, step, fend)
        finally:
            if pq is not None:
                with _CLIP_GUARD: pq[prio] -= 1

    def _edit_thumb_make(self, lk, out, d, t, h, ff, cands, ip, step, fend):
        import contextlib
        with (lk if lk is not None else contextlib.nullcontext()):
            if out.exists(): return out
            d.mkdir(parents=True, exist_ok=True); tid = threading.get_ident(); tmp = d / f'{t}.{tid}.part.jpg'
            fast = ['-skip_frame', 'nokey', '-noaccurate_seek'] if h != 160 else []          # 只解最近的關鍵格：一張幾十毫秒
            q = {160: '6', 240: '7', 360: '6', 720: '5'}.get(h, '6')
            vf = f'scale=-2:{h}:flags=fast_bilinear' if h != 160 else f'scale=-2:{h}'
            extra = []; evs = []
            if ip is not None and step and step > 0:                           # V0.7.05 一次開 ffmpeg 順便做後面 5 張（開程式本身就要時間，一批一起做快很多）
                with _CLIP_GUARD:
                    for k in range(1, 6):
                        x = int(t + k * step)
                        if fend and x > fend - 0.5: break
                        o2 = d / f'{x}.jpg'
                        if o2.exists() or str(o2) in ip: continue
                        ev = ip[str(o2)] = threading.Event(); evs.append((o2, ev)); extra.append((x, o2))
            try: self._thumb_hdd_pace(cands)                                    # TK_V0.8.34.016 那顆硬碟 80% 以上：稍等一下再開（順順地讀，不衝到 100% 卡住）
            except Exception: pass
            try:
                for src in cands:                                               # 流暢版還沒做完整（比較短）就改用原檔
                    if extra:
                        J = [(t, out)] + extra; cmd = [ff, '-hide_banner', '-loglevel', 'error', '-nostdin']
                        for x, _o in J: cmd += fast + ['-ss', str(x), '-i', str(src)]
                        tm = [d / f'{x}.{tid}.part.jpg' for x, _o in J]
                        for j, tp in enumerate(tm): cmd += ['-map', f'{j}:v:0', '-frames:v', '1', '-vf', vf, '-q:v', q, '-f', 'mjpeg', '-y', str(tp)]
                        rc, _e = self._shot_run(cmd, 30 + 5 * len(J))
                        for (x, o2), tp in zip(J, tm):
                            try:
                                if tp.exists() and tp.stat().st_size > 300: os.replace(str(tp), str(o2))
                                elif tp.exists(): tp.unlink()
                            except Exception: pass
                        if out.exists(): return out
                    rc, _e = self._shot_run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin'] + fast + ['-ss', str(t), '-i', str(src), '-map', '0:v:0', '-frames:v', '1', '-vf', vf,
                                             '-q:v', q, '-f', 'mjpeg', '-y', str(tmp)], 30)
                    try:
                        if rc == 0 and tmp.exists() and tmp.stat().st_size > 300: os.replace(str(tmp), str(out)); return out
                        if tmp.exists(): tmp.unlink()
                    except Exception: pass
            finally:
                if evs:
                    with _CLIP_GUARD:
                        for o2, ev in evs: ip.pop(str(o2), None)
                    for o2, ev in evs: ev.set()
        return None

    def _edit_all(self, sum_only):
        """TK_V0.9.16 所有剪好的片段（初剪＋剪輯成品）：每一支檔一列；sum_only＝只要總數和總大小（按鈕上用）."""
        E = (self.__dict__.get('_edit_sc') or {}).get('m') or self._edit_scan()
        out = []; tot = 0
        for sid, L in E.items():
            for p_ in L:
                for f in p_.get('files') or []:
                    z = int(f.get('sz') or 0); tot += z
                    if not sum_only: out.append({'sid': int(sid), 'id': p_['id'], 'f': f.get('f'), 'kind': f.get('kind') or 'seg', 'n': f.get('n'), 'i': f.get('i'), 'dur': f.get('dur'), 'sz': z,
                                                 't': p_.get('t') or 0, 'pname': p_.get('name') or '', 'grid': (p_.get('opt') or {}).get('from') == 'grid'})
        if sum_only: return {'ok': True, 'n': sum(len(p_.get('files') or []) for L in E.values() for p_ in L), 'sz': tot}
        U = {}
        try:
            ids = sorted({x['sid'] for x in out})
            for i in range(0, len(ids), 500):
                part = ids[i:i + 500]
                for sid, u, st in self._web_db(f'SELECT id,username,started_at FROM sessions WHERE id IN ({",".join("?" * len(part))})', tuple(part)): U[int(sid)] = (str(u or ''), str(st or ''))
        except Exception: pass
        of = self._cat_of(); GR = self._rv_grades() or {}
        for x in out:
            u, st = U.get(x['sid'], ('', '')); x['u'] = u; x['name'] = self.streamer_names.get(u, u); x['st'] = st; x['cat'] = of.get(u, '')
            g_ = GR.get(u); x['g'] = (g_.get('g') if isinstance(g_, dict) else '') or ''
        return {'ok': True, 'items': out, 'n': len(out), 'sz': tot}

    def _edit_proxy_state(self):
        app = QApplication.instance(); st = getattr(app, '_tlm_px_st', None) if app is not None else self.__dict__.get('_px_st')
        if st is None:
            st = {'q': [], 'cur': None, 'lock': threading.Lock(), 'running': False, 'bad': {}, 'proc': None}
            try: app._tlm_px_st = st
            except Exception: self._px_st = st
            import atexit
            def _kill(st=st):
                try:
                    if st.get('proc') is not None and st['proc'].poll() is None: st['proc'].kill()
                except Exception: pass
            atexit.register(_kill)
        return st

    def _edit_proxy(self, sid, n, want):
        """540p、每秒一個關鍵格（拖時間軸馬上跳到）、檔案小，放 C 槽 _EDIT_SSD\\_proxy（3 天沒用就刪）。匯出一律用原檔，畫質不變."""
        sid = int(sid); n = str(n or '')
        if not n or '/' in n or '\\' in n or '..' in n: return {'ok': False}
        out = self._edit_proxy_path(sid, n)
        if out.exists():
            try: os.utime(str(out), None)
            except Exception: pass
            return {'ok': True, 'ready': True}
        st = self._edit_proxy_state(); key = (sid, n); start = False
        with st['lock']:
            cur = st['cur']
            if cur and cur['key'] == key: return {'ok': True, 'ready': False, 'done': round(cur.get('done', 0)), 'total': round(cur.get('total', 0)), 'wait': bool(cur.get('wait'))}
            if time.time() - st['bad'].get(key, 0) < 600: return {'ok': True, 'ready': False, 'failed': True}
            if want and key not in st['q']:
                st['q'].append(key)
                while len(st['q']) > 4: st['q'].pop(0)                    # 只留最近要的幾個
            ahead = (st['q'].index(key) + (1 if cur else 0)) if key in st['q'] else 0
            if st['q'] and not st['running']: st['running'] = True; start = True
        if start: threading.Thread(target=self._edit_proxy_worker, daemon=True).start()
        return {'ok': True, 'ready': False, 'queued': ahead, 'done': 0, 'total': 0}

    def _edit_proxy_worker(self):
        st = self._edit_proxy_state()
        while True:
            with st['lock']:
                if not st['q']: st['cur'] = None; st['running'] = False; return
                key = st['q'].pop(0); cur = st['cur'] = {'key': key, 'done': 0, 'total': 0}
            try: ok = self._edit_proxy_make(key[0], key[1], cur)
            except Exception: ok = False
            if not ok:
                with st['lock']: st['bad'][key] = time.time()

    def _edit_proxy_prune(self, d):
        """流暢版只是快取：3 天沒用就刪、全部超過 30 GB 從最舊的刪（不會碰到剪輯成品）."""
        try:
            F = [f for f in d.iterdir() if f.is_file() and f.suffix.lower() == '.mp4']
            now = time.time(); keep = []
            for f in F:
                age = now - f.stat().st_mtime
                if ('.part' in f.name and age > 86400) or ('.part' not in f.name and age > 3 * 86400): f.unlink()
                elif '.part' not in f.name: keep.append(f)
            keep.sort(key=lambda f: f.stat().st_mtime); tot = sum(f.stat().st_size for f in keep)
            while keep and tot > 30e9: f = keep.pop(0); tot -= f.stat().st_size; f.unlink()
        except Exception: pass

    def _edit_proxy_make(self, sid, n, cur):
        src = next((p_ for p_ in self._edit_src_files(sid) if p_.name == n and p_.exists()), None)
        ff = self._experiment_ffmpeg()
        if src is None or not ff: return False
        out = self._edit_proxy_path(sid, n); out.parent.mkdir(parents=True, exist_ok=True); self._edit_proxy_prune(out.parent)
        try:
            if shutil.disk_usage(str(out.parent)).free < 8e9: return False          # C 槽空間不夠就不做（監控優先）
        except Exception: pass
        try: cur['total'] = float(next((x['dur'] for x in self._edit_sources(sid) if x['name'] == n), 0) or 0)
        except Exception: pass
        for _w in range(600):                                                      # 影片在轉 MP4、剪輯在輸出：先等它們（最多 10 分鐘）
            busy = False
            try: busy = any(_mq_act_t(_merge_queue()))
            except Exception: pass
            try: busy = busy or bool(self._edit_state().get('cur'))
            except Exception: pass
            if not busy: break
            cur['wait'] = True; time.sleep(1)
        cur['wait'] = False
        tmp = out.with_name(f'{out.stem}.{os.getpid()}.part.mp4'); encs = []
        try:
            if self._video_encoder(ff) == 'h264_nvenc': encs.append(['-c:v', 'h264_nvenc', '-preset', 'p3', '-rc', 'vbr', '-cq', '30', '-b:v', '0', '-maxrate', '1500k', '-bufsize', '3000k'])
        except Exception: pass
        encs.append(['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '28', '-maxrate', '1500k', '-bufsize', '3000k', '-threads', '2'])
        st = self._edit_proxy_state()
        for ea in encs:
            cmd = [ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-i', str(src), '-map', '0:v:0', '-map', '0:a:0?', '-vf', "scale=-2:'min(540,ih)'", *ea,
                   '-pix_fmt', 'yuv420p', '-force_key_frames', 'expr:gte(t,n_forced*1)', '-c:a', 'aac', '-b:a', '64k', '-ac', '1', '-movflags', '+faststart',
                   '-progress', 'pipe:1', '-nostats', '-y', str(tmp)]
            try:
                p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, **_no_window_kwargs(idle=True)); _io_low_proc(p); st['proc'] = p
                for raw in p.stdout:
                    ln = raw.decode('utf-8', 'ignore').strip()
                    if ln.startswith('out_time=') and ':' in ln:
                        try: h_, m_, s_ = ln[9:].split(':'); cur['done'] = int(h_) * 3600 + int(m_) * 60 + float(s_)
                        except Exception: pass
                rc = p.wait(); st['proc'] = None
            except Exception: rc = -1
            try:
                if rc == 0 and tmp.exists() and tmp.stat().st_size > 10000: os.replace(str(tmp), str(out)); return True
                if tmp.exists(): tmp.unlink()
            except Exception: pass
        return False

    def _edit_sub_save(self, sid, segs):
        """V0.6.83 剪輯器裡改字幕：存到預設的那一份；第一次改之前，原本的留著當舊版本（可以切回去）."""
        sid = int(sid); clean = []
        for x in (segs or [])[:20000]:
            try:
                a = round(float(x[0]), 2); b = round(float(x[1]), 2); tx = str(x[2] or '').strip()[:300]
                if tx and b > a: clean.append([a, b, tx])
            except Exception: pass
        clean.sort(key=lambda x: x[0])
        p = _stt_sub_path(sid)
        try: d = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {'sid': sid, 'model': '', 't': time.time()}
        except Exception: d = {'sid': sid, 'model': '', 't': time.time()}
        if p.exists() and not d.get('edited'): _stt_archive(sid); d = dict(d, t=time.time())
        d['segs'] = clean; d['edited'] = True; d.setdefault('opt', {})
        _stt_subs_dir().mkdir(parents=True, exist_ok=True); t = p.with_suffix('.tmp')
        t.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8'); os.replace(t, p)
        (_stt_subs_dir() / f'{sid}.srt').write_text(_stt_srt_text([(max(0, a), max(0, b), tx) for a, b, tx in clean]), encoding='utf-8-sig')
        _STT_SIDS['t'] = 0
        self._wd_log(f'剪輯器：#{sid:05d} 改了字幕（{len(clean)} 句）')
        return {'ok': True, 'n': len(clean), 'message': f'字幕已儲存（{len(clean)} 句）'}

    def _edit_make_bg(self, x):
        sid = int(x.get('sid') or 0); segs = []
        for s_ in (x.get('segs') or [])[:200]:
            try:
                k = int(s_.get('k') or 0); a = max(0.0, float(s_['a'])); b = float(s_['b']); n_ = str(s_.get('n') or '')[:200]
                if b - a >= 0.3: segs.append({'k': k, 'a': round(a, 3), 'b': round(b, 3), 'n': n_})
            except Exception: pass
        src_ = ''; onick = ''
        if x.get('orph'):                                                       # TK_V0.9.76 檔案總管「冗餘」：沒有場次的 MP4 也能初剪（sid＝0，直接用那個檔）
            src_ = str((self.__dict__.get('_old_ids') or {}).get(str(x.get('orph'))) or '')
            if not src_ or not Path(src_).is_file(): return {'ok': False, 'message': '找不到這個檔案（可能被移走了，重新整理）'}
            sid = 0; onick = str(x.get('nick') or '')[:40]
            for s_ in segs: s_['k'] = 0; s_['n'] = Path(src_).name
        if (not sid and not src_) or not segs: return {'ok': False, 'message': '還沒有標任何一節（每節至少 0.3 秒）'}
        split = bool(x.get('split', True)); merge = bool(x.get('merge', False))
        if not split and not merge: return {'ok': False, 'message': '「每節一支」和「合併成一部」至少要勾一個'}
        if not src_ and not self._web_db('SELECT 1 FROM sessions WHERE id=?', (sid,)): return {'ok': False, 'message': '找不到這一場'}
        st = self._edit_state()
        sig = json.dumps([sid, segs, split, merge, bool(x.get('precise', False))] + ([src_] if src_ else []), sort_keys=True)          # V0.6.92 防呆：一樣的剪輯已經在排隊／輸出中就不再排
        with st['lock']:
            if any(j.get('sig') == sig for j in st['q']) or (st.get('cur') or {}).get('sig') == sig:
                return {'ok': False, 'dup': True, 'message': '一樣的剪輯已經在排隊或輸出中了，不用再按（進度看「後台狀態」）'}
            eid = 'e' + time.strftime('%Y%m%d_%H%M%S'); used = {j['eid'] for j in st['q']} | {(st.get('cur') or {}).get('eid')}; n = 2
            while eid in used: eid = 'e' + time.strftime('%Y%m%d_%H%M%S') + f'_{n}'; n += 1
            job = {'sid': sid, 'segs': segs, 'split': split, 'merge': merge, 'precise': bool(x.get('precise', False)), 'name': str(x.get('name') or '').strip()[:40], 'eid': eid, 'sig': sig, 't': time.time(), 'from': str(x.get('from') or '')[:12], 'src': src_, 'onick': onick}
            st['q'].append(job); start = not st['running']
            if start: st['running'] = True
        if start: threading.Thread(target=self._edit_worker, name='TikLiveEdit', daemon=True).start()
        self._wd_log((f'剪輯：冗餘 {Path(src_).name} 排入 {len(segs)} 節（' if src_ else f'剪輯：#{sid:05d} 排入 {len(segs)} 節（') + '、'.join(t for t, on in (('每節一支', split), ('合併成一部', merge)) if on) + '）')
        return {'ok': True, 'eid': eid, 'ahead': len(st['q']) - 1 + (0 if start else 1)}

    def _edit_worker(self):
        st = self._edit_state()
        while True:
            with st['lock']:
                if not st['q']: st['running'] = False; st['cur'] = None; return
                job = st['q'].pop(0); st['cur'] = {'eid': job['eid'], 'sid': job['sid'], 'src': job.get('src') or '', 'done': 0, 'total': 0, 'msg': '準備中…', 'sig': job.get('sig'), 'n': len(job['segs']), 'merge': job['merge'], 'split': job['split']}
            try: res = self._edit_make(job, st['cur'])
            except Exception as ex: res = {'ok': False, 'message': f'剪輯失敗：{ex}'}
            with st['lock']:
                st['done'][job['eid']] = dict(res, sid=job['sid'], t=time.time())
                if len(st['done']) > 50:
                    for k_ in sorted(st['done'], key=lambda k_: st['done'][k_]['t'])[:20]: st['done'].pop(k_, None)
            self.__dict__.get('_edit_sc', {}).update(t=0); self.__dict__.pop('_ebu_c', None); self.__dict__.get('_prof_c', {}).clear()

    def _edit_cut(self, ff, src, a, b, out, precise, kw):
        """precise: re-encode (starts exactly at a; graphics card when there is one, idle priority). Otherwise lossless from the keyframe before a."""
        if not precise:
            try: ok, _how, _a2 = self._clip_cut(ff, str(src), a, b, out, kw); return bool(ok)
            except Exception: return False
        def run(enc, cap=True):
            cmd = [ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-ss', f'{a:.3f}', '-i', str(src), '-t', f'{b - a:.3f}', '-map', '0:v:0', '-map', '0:a:0?'] \
                  + self._video_encoder_args(enc) + (['-fpsmax', '60'] if cap else []) + ['-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', '-f', 'mp4', str(out)]
            rc, _e = self._clip_run(cmd, kw, max(180, int((b - a) * 8) + 120))
            return rc == 0 and out.exists() and out.stat().st_size > 1000
        enc = self._video_encoder(ff); ok = run(enc)                           # TK_V0.8.34.005 最多 60 fps：錄影檔時間基準 1k 時，顯示卡會把 level 標到 6.x，手機瀏覽器就只有聲音沒畫面
        if not ok: ok = run(enc, False)                                         # 很舊的 FFmpeg 沒有 -fpsmax：照原本
        if not ok and enc != 'libx264': ok = run('libx264')
        return ok

    def _edit_concat(self, ff, files, out, d, kw, precise):
        lst = d / '_list.txt'
        try:
            lst.write_text(''.join("file '" + Path(f).resolve().as_posix().replace("'", "'\\''") + "'\n" for f in files), encoding='utf-8')
            rc, _e = self._clip_run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-map', '0:v:0', '-map', '0:a:0?',
                                     '-c', 'copy', '-movflags', '+faststart', '-f', 'mp4', str(out)], kw, 1800)
            if rc == 0 and out.exists() and out.stat().st_size > 1000: return True
            enc = self._video_encoder(ff)                                       # 每節畫面大小不一樣：重新壓縮成一部
            rc, _e = self._clip_run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-map', '0:v:0', '-map', '0:a:0?']
                                    + self._video_encoder_args(enc) + ['-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', '-f', 'mp4', str(out)], kw, 7200)
            return rc == 0 and out.exists() and out.stat().st_size > 1000
        except Exception: return False
        finally:
            try: lst.unlink()
            except Exception: pass

    def _edit_make(self, job, cur):
        sid = int(job['sid']); ff = self._experiment_ffmpeg()
        if not ff: return {'ok': False, 'message': '找不到 ffmpeg'}
        if job.get('src'):                                                      # TK_V0.9.76 冗餘檔（沒有場次）：來源就是那個檔，時間取檔名裡的開播時間（沒有就用修改時間）
            fs = [Path(job['src'])]; u = ''; nick = job.get('onick') or re.sub(r'_\d{8}_\d{6}.*$', '', fs[0].stem) or '冗餘'
            m_ = re.search(r'(\d{8}_\d{6})', fs[0].name)
            try: live = datetime.strptime(m_.group(1), '%Y%m%d_%H%M%S').timestamp() if m_ else fs[0].stat().st_mtime
            except Exception: live = 0
        else:
            fs = self._edit_src_files(sid, fresh=True)                         # V0.6.98 也可以從初剪再剪
            r = self._web_db('SELECT username,live_start_epoch,started_at FROM sessions WHERE id=?', (sid,))
            u = str(r[0][0] or '') if r else ''; nick = self.streamer_names.get(u, u) or u or 'session'
            try: live = float(r[0][1]) if r and r[0][1] else datetime.fromisoformat(str(r[0][2])).timestamp()
            except Exception: live = 0
        root = self._edit_roots()[0]; root.mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(str(root)).free < 3 * 1024 ** 3: return {'ok': False, 'message': 'C 槽剩不到 3 GB，先清一點空間再剪'}
        stamp = datetime.fromtimestamp(live).strftime('%Y%m%d_%H%M%S') if live else '00000000_000000'
        sn = self._lib_safe(nick)[:24]
        d = root / f"EDIT_{sn}_{stamp}_#{sid:05d}_{job['eid']}"; d.mkdir(exist_ok=True); mp = d / 'project.json'     # EDIT_ 開頭：絕不會被當成 session_ 錄影資料夾
        base = f'{sn}_{stamp[:8]}_' + ('冗餘' if job.get('src') else f'#{sid:05d}') + (f"_初剪{job['eid'][5:9]}-{job['eid'][10:14]}" if job.get('from') == 'grid' else '') + (f"_{self._lib_safe(job['name'])[:20]}" if job.get('name') else '')
        meta = {'id': job['eid'], 'sid': sid, 'u': u, 'name': job.get('name') or (f'冗餘 {nick}' if job.get('src') else ''), 't': round(time.time()), 'segs': job['segs'], 'src': job.get('src') or '',
                'opt': {'split': job['split'], 'merge': job['merge'], 'precise': job['precise'], 'from': job.get('from', '')}, 'files': [], 'status': 'running'}
        def save():
            tmp = mp.with_suffix('.tmp'); tmp.write_text(json.dumps(meta, ensure_ascii=False), encoding='utf-8'); os.replace(tmp, mp)
        save(); self.__dict__.get('_edit_sc', {}).update(t=0); self.__dict__.pop('_ebu_c', None); self.__dict__.get('_prof_c', {}).clear()
        kw = _no_window_kwargs(idle=True); n = len(job['segs']); cur['total'] = n + (1 if job['merge'] else 0)
        pieces = []; failed = []
        for i, sg in enumerate(job['segs'], 1):
            if self._edit_state().get('cancel') == job['eid']: failed += list(range(i, n + 1)); cur['msg'] = '已取消'; break      # V0.6.92 從後台狀態取消（已經剪好的留著）
            if sg.get('n'):                                                   # 用檔名找（清單順序可能在轉檔、搬到影片庫後變了）
                hits = [p_ for p_ in fs if p_.name == sg['n']]
                src = (fs[sg['k']] if 0 <= sg['k'] < len(fs) and fs[sg['k']].name == sg['n'] else hits[0]) if hits else None
            else: src = fs[sg['k']] if 0 <= sg['k'] < len(fs) else None
            cur['msg'] = f'第 {i} 節（共 {n} 節）'
            fn = f'{base}_第{i:02d}節.mp4'; out = d / fn; tmp = d / (fn[:-4] + '.part.mp4')
            ok = bool(src is not None and Path(src).exists() and self._edit_cut(ff, src, sg['a'], sg['b'], tmp, job['precise'], kw))
            if ok:
                try: os.replace(str(tmp), str(out))
                except Exception: ok = False
            if ok: pieces.append((i, out, sg))
            else:
                failed.append(i)
                try: tmp.unlink()
                except Exception: pass
            cur['done'] = i
        merged = None
        if job['merge'] and pieces and self._edit_state().get('cancel') != job['eid']:
            cur['msg'] = f'把 {len(pieces)} 節合併成一部'
            fn = f'{base}_合併{len(pieces)}節.mp4'; out = d / fn; tmp = d / (fn[:-4] + '.part.mp4')
            if self._edit_concat(ff, [p for _i, p, _s in pieces], tmp, d, kw, job['precise']):
                try: os.replace(str(tmp), str(out)); merged = fn
                except Exception: merged = None
            if not merged:
                try: tmp.unlink()
                except Exception: pass
            cur['done'] = cur['total']
        keep_segs = job['split'] or (job['merge'] and not merged)                    # 合併失敗：至少把每一節留著
        for i, p, sg in pieces:
            if keep_segs: meta['files'].append({'f': p.name, 'kind': 'seg', 'i': i, 'k': sg['k'], 'a': sg['a'], 'b': sg['b']})
            else:
                try: p.unlink()
                except Exception: pass
        if merged: meta['files'].append({'f': merged, 'kind': 'all', 'n': len(pieces), 'dur': round(sum(sg['b'] - sg['a'] for _i, _p, sg in pieces), 1)})
        meta['status'] = 'done' if not failed and (merged or not job['merge']) else 'partial'; save()
        self.__dict__.get('_edit_sc', {}).update(t=0); self.__dict__.pop('_ebu_c', None); self.__dict__.get('_prof_c', {}).clear()
        msg = (f'冗餘 {nick} 剪好了：' if job.get('src') else f'#{sid:05d} 剪好了：') + (f'{len(pieces)} 節' if keep_segs else '') + ('，' if keep_segs and merged else '') + ('合併成 1 部' if merged else '') \
              + (f'；第 {"、".join(map(str, failed))} 節沒剪成功' if failed else '') + ('；合併沒成功，先留每一節' if job['merge'] and pieces and not merged else '')
        self._wd_log('剪輯：' + msg)
        return {'ok': bool(pieces), 'message': msg, 'eid': job['eid']}

    def _edit_vinfo(self, path):
        """{'c': 'avc1'|'hvc1'|'av01'|'vp09'|'', 'prof': H.264 profile, 'lvl': H.264 level×10}. 讀檔頭 4 MB＋檔尾 8 MB 找 avcC／hvcC… 盒子."""
        out = {'c': '', 'prof': 0, 'lvl': 0}
        try:
            sz = os.path.getsize(path)
            with open(path, 'rb') as fh:
                bufs = [fh.read(4 << 20)]
                if sz > (4 << 20):
                    fh.seek(max(4 << 20, sz - (8 << 20))); bufs.append(fh.read(8 << 20))
            for bb in bufs:
                i = bb.find(b'avcC')
                if i >= 0 and i + 8 <= len(bb): out.update(c='avc1', prof=bb[i + 5], lvl=bb[i + 7]); return out
                for tag, nm in ((b'hvcC', 'hvc1'), (b'av1C', 'av01'), (b'vpcC', 'vp09')):
                    if bb.find(tag) >= 0: out['c'] = nm; return out
        except Exception: pass
        return out

    def _edit_compat(self, p):
        """(相容?, 原因, 資訊). 記憶體快取（檔名＋大小＋修改時間）."""
        try: stt = p.stat(); key = (str(p), stt.st_size, int(stt.st_mtime))
        except Exception: return True, '', {}
        C = self.__dict__.setdefault('_edc_c', {})
        if key in C: return C[key]
        v = self._edit_vinfo(str(p)); why = ''
        if not v['c']: why = ''                                                 # 認不出來：不亂說
        elif v['c'] != 'avc1': why = {'hvc1': 'HEVC（H.265）', 'av01': 'AV1', 'vp09': 'VP9'}.get(v['c'], v['c']) + ' 格式'
        elif v['prof'] not in (66, 77, 100): why = f"H.264 profile {v['prof']}（10-bit／4:2:2 之類）"
        elif v['lvl'] > 51: why = f"H.264 level {v['lvl'] / 10:g}（太高，很多手機的硬體解碼器不收）"
        r = (not why, why, v)
        if len(C) > 3000: C.clear()
        C[key] = r; return r

    def _edit_fix_state(self):
        app = QApplication.instance(); st = getattr(app, '_tlm_edfix', None) if app is not None else self.__dict__.get('_edfix')
        if st is None:
            st = {'q': [], 'cur': None, 'done': {}, 'fail': {}, 'lock': threading.Lock(), 'running': False}
            try: app._tlm_edfix = st
            except Exception: self.__dict__['_edfix'] = st
        return st

    def _edit_projects_cx(self, sid):
        """回放頁用（只讀）：每個檔加上 cx＝{ok, why, fix 狀態, auto}."""
        out = []; st = self._edit_fix_state(); auto = bool(self.cfg('edit.autofix'))
        for p_ in self._edit_scan(fresh=True, only=int(sid)).get(int(sid), []):
            q = {k: v for k, v in p_.items() if k not in ('dirs', 'files')}; fl = []
            for f in p_.get('files') or []:
                f2 = dict(f); path = self._edit_file(p_['id'], f.get('f'))
                if path is not None:
                    ok, why, v = self._edit_compat(path); k_ = str(path)
                    fx = 'run' if (st.get('cur') or {}).get('path') == k_ else 'q' if any(x['path'] == k_ for x in st['q']) else 'fail' if k_ in st['fail'] else 'done' if k_ in st['done'] else ''
                    f2['cx'] = {'ok': ok, 'why': why, 'c': v.get('c'), 'lvl': v.get('lvl'), 'prof': v.get('prof'), 'fix': fx, 'err': st['fail'].get(k_, '')}
                    f2['cx']['auto'] = auto                                    # GET 只讀：要不要自動轉由網頁那邊送 edit/fix（要密碼）
                fl.append(f2)
            q['files'] = fl; out.append(q)
        return out

    def _edit_fix_add(self, eid, f, path, force):
        path = path or self._edit_file(eid, f)
        if path is None: return {'ok': False, 'message': '找不到這支'}
        st = self._edit_fix_state(); k_ = str(path)
        with st['lock']:
            st['fail'].pop(k_, None)
            if (st.get('cur') or {}).get('path') != k_ and not any(x['path'] == k_ for x in st['q']): st['q'].append({'eid': eid, 'f': f, 'path': k_, 'force': bool(force)})
            run_ = not st['running']; st['running'] = True
        if run_: threading.Thread(target=self._edit_fix_loop, name='TikLiveEditFix', daemon=True).start()
        return {'ok': True, 'message': '已排隊：背景用顯示卡轉成手機瀏覽器能播的格式（原檔留著，檔名加 .orig）'}

    def _edit_fix_loop(self):
        st = self._edit_fix_state()
        try:
            while True:
                with st['lock']:
                    if not st['q']: st['cur'] = None; st['running'] = False; return      # 同一把鎖裡關掉（不會跟新排進來的錯過）
                    job = st['q'].pop(0); st['cur'] = job
                self._busy_wait(None, max_s=3600)                               # 電腦很忙先等（錄影、監控優先）
                try: ok, msg = self._edit_fix_one(Path(job['path']), force=bool(job.get('force')))
                except Exception as ex: ok, msg = False, f'{type(ex).__name__}: {ex}'
                with st['lock']:
                    (st['done'] if ok else st['fail'])[job['path']] = msg if not ok else time.time()
                try: self._wd_log(f"剪輯成品轉相容格式：{Path(job['path']).name} → {'完成' if ok else '失敗：' + msg}")
                except Exception: pass
                time.sleep(3)
        except Exception:
            with st['lock']: st['running'] = False; st['cur'] = None
            raise

    def _edit_fix_one(self, p, force):
        ff = self._experiment_ffmpeg()
        if not ff: return False, '找不到 ffmpeg'
        if not p.is_file(): return False, '檔案不見了'
        ok0, _w, _v = self._edit_compat(p)
        if ok0 and not force: return True, ''
        try:
            if shutil.disk_usage(str(p.parent)).free < p.stat().st_size * 2 + 2 * 1024 ** 3: return False, '那顆硬碟空間不夠'
        except Exception: pass
        tmp = p.with_name(p.stem + '.fix.part.mp4'); kw = _no_window_kwargs(idle=True)
        def run(enc, cap):
            cmd = [ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-i', str(p), '-map', '0:v:0', '-map', '0:a:0?'] + self._video_encoder_args(enc) \
                  + (['-profile:v', 'high'] if enc in ('h264_nvenc', 'libx264') else []) + (['-fpsmax', '60'] if cap else ['-r', '30']) \
                  + ['-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', '-f', 'mp4', str(tmp)]
            rc, _e = self._clip_run(cmd, kw, 7200)
            return rc == 0 and tmp.exists() and tmp.stat().st_size > 1000
        enc = self._video_encoder(ff); good = False
        for e_, cap in ((enc, True), (enc, False), ('libx264', False)):
            if run(e_, cap):
                ok1, why1, _v1 = self._edit_compat(tmp)
                if ok1 and (self._edit_vinfo(str(tmp)).get('c') == 'avc1' or not force): good = True; break
            try: tmp.unlink()
            except Exception: pass
            if e_ == 'libx264' and enc == 'libx264' and not cap: break
        if not good:
            try: tmp.unlink()
            except Exception: pass
            return False, '轉不出相容的格式'
        bak = p.with_name(p.name + '.orig')
        if bak.exists(): bak = p.with_name(p.name + f'.{int(time.time())}.orig')
        moved = False; err = None
        for _t in range(60):                                                    # 正在播放／下載時 Windows 不讓改名：每 10 秒再試，最多 10 分鐘
            try:
                os.replace(p, bak); moved = True
            except Exception as ex: err = ex; time.sleep(10); continue
            for _k in range(30):                                                # 原檔已經改名：新檔一定要放上去（或把原檔放回去）才離開
                try: os.replace(tmp, p); err = None; break
                except Exception as ex2:
                    err = ex2
                    try: os.replace(bak, p); moved = False; break               # 換不過去：原檔放回原名
                    except Exception: time.sleep(2)
            if err is None or not moved: break
        if err is not None or not moved:
            if p.exists():                                                      # 原名的檔還在才清暫存（原檔不見時絕不刪新檔）
                try: tmp.unlink()
                except Exception: pass
            return False, f'換檔失敗（檔案可能正在播放）：{err}'
        self.__dict__.get('_edit_sc', {}).update(t=0)
        return True, ''

    def _edit_delete(self, eid, f):
        """Only ONE file at a time (剪壞的那支)；never a whole folder by request, never from a batch delete."""
        st = self._edit_state()
        if (st.get('cur') or {}).get('eid') == eid: return {'ok': False, 'message': '這個剪輯還在做，等它做完再刪'}
        p = self._edit_file(eid, f)
        if p is None: return {'ok': False, 'message': '找不到這支影片'}
        try: p.unlink()
        except Exception as ex: return {'ok': False, 'message': f'刪不掉（可能正在播放或下載）：{ex}'}
        d = p.parent
        try:
            mp = d / 'project.json'; m = json.loads(mp.read_text(encoding='utf-8'))
            m['files'] = [x for x in m.get('files') or [] if (d / str(x.get('f'))).exists()]
            tmp = mp.with_suffix('.tmp'); tmp.write_text(json.dumps(m, ensure_ascii=False), encoding='utf-8'); os.replace(tmp, mp)
        except Exception: pass
        try:
            if not any(x.suffix.lower() == '.mp4' for x in d.iterdir()): shutil.rmtree(d, ignore_errors=True)
        except Exception: pass
        self.__dict__.get('_edit_sc', {}).update(t=0); self.__dict__.pop('_ebu_c', None); self.__dict__.get('_prof_c', {}).clear()
        self._wd_log(f'剪輯：刪除 {d.name}\\{f}（使用者一支一支刪）')
        return {'ok': True, 'message': f'已刪除 {f}'}

    def _edit_publish(self, loop):
        """_SnapLoop thread: a finished project (nothing new for 2 min) moves SSD → library ALL_EDIT. Moves only, never deletes a video."""
        if time.time() - getattr(loop, 'epub_t', 0) < 60: return
        loop.epub_t = time.time(); root = self._edit_roots()[0]
        if not root.exists(): return
        try:                                                                    # 縮圖快取：3 天沒用就刪（只是縮圖，不是剪輯成品）
            for d in (root / '_thumbs').iterdir() if (root / '_thumbs').exists() else []:
                if d.is_dir() and time.time() - d.stat().st_mtime > (60 if re.search(r'_g\d+\Z', d.name) else 3) * 86400: shutil.rmtree(d, ignore_errors=True)   # V0.7.20 v2 大圖留 2 個月
        except Exception: pass
        if (root / '_proxy').exists(): self._edit_proxy_prune(root / '_proxy')       # V0.6.85 流暢版快取
        lane = getattr(QApplication.instance(), '_tlm_hdd_lane', None)
        if lane is not None and getattr(lane, 'cur', None): return
        st = self._edit_state(); cur = (st.get('cur') or {}).get('eid'); queued = {j['eid'] for j in st['q']}
        for d in sorted(root.iterdir(), key=lambda d: [int(t_) if t_.isdigit() else t_ for t_ in re.split(r'(\d+)', d.name)]):   # V1.4.97 場次 10000 以後也照數字排（不會排到 9999 前面）
            mm = self._EDIT_DIR_RE.search(d.name) if d.is_dir() else None
            if not mm or mm.group(2) == cur or mm.group(2) in queued: continue
            files = [f for f in d.iterdir() if f.is_file()]
            if not files:
                try: d.rmdir()
                except Exception: pass
                continue
            if time.time() - max(f.stat().st_mtime for f in files) < 120: continue
            tgt = self._edit_roots()[1] / d.name; tgt.mkdir(parents=True, exist_ok=True)
            for f in sorted(files, key=lambda f: f.name == 'project.json'):
                if loop.dead: return
                if f.name.endswith('.part.mp4') or f.suffix in ('.tmp', '.copying') or f.name == '_list.txt':
                    try: f.unlink()
                    except Exception: pass
                    continue
                t2 = tgt / f.name
                try:
                    sz = f.stat().st_size
                    if t2.exists() and f.name != 'project.json' and t2.stat().st_size != sz: t2 = tgt / (f.stem + '_2' + f.suffix)
                    if not (t2.exists() and t2.stat().st_size == sz and f.name != 'project.json'):
                        _thr_copy(f, t2, stop=_app_closing)      # V1.5.99 照共用速度上限；複製完整才改名（不會留下半截的影片）
                    f.unlink()                                                    # 正在播放／下載刪不掉：下次再刪（不會再複製一次）
                except Exception: pass
                time.sleep(0.05)
            try: d.rmdir()
            except Exception: pass
            self.__dict__.get('_edit_sc', {}).update(t=0); self.__dict__.pop('_ebu_c', None); self.__dict__.get('_prof_c', {}).clear()
            self._wd_log(f'剪輯：{d.name} 搬到 {tgt}')
            return

    def _edit_confirm3(self, what, parent):
        """剪輯成品手動刪除：問三次，每次「確定刪除」的位置都不一樣（Enter 一律是取消）."""
        steps = ((f'要刪除 {what} 嗎？\n\n剪輯成品平常是永久保留的（刪 MP4、批量刪除都不會動到），只有剪壞的才刪。', ('del', 'cancel')),
                 ('再確認一次：刪除後沒辦法還原。', ('cancel', 'del')), (f'最後確認：刪除 {what}？', ('cancel', 'keep', 'del')))
        for i, (msg, order) in enumerate(steps, 1):
            if not self._confirm_delete_step(f'刪除剪輯（{i}/3）', msg, order): self.statusBar().showMessage('已取消刪除', 3000); return False
        return True

    def _edit_clip_thumb(self, p):
        """剪好的影片的小縮圖（C 槽 _EDIT_SSD\\_thumbs\\_clips 快取）."""
        import hashlib
        try: key = hashlib.md5(f'{p}|{Path(p).stat().st_size}'.encode('utf-8')).hexdigest()[:16]
        except Exception: return None
        d = self._edit_roots()[0] / '_thumbs' / '_clips'; out = d / f'{key}.jpg'
        if out.exists(): return out
        ff = self._experiment_ffmpeg()
        if not ff: return None
        d.mkdir(parents=True, exist_ok=True); tmp = d / f'{key}.{threading.get_ident()}.part.jpg'
        rc, _e = self._shot_run([ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-ss', '0.5', '-i', str(p), '-map', '0:v:0', '-frames:v', '1', '-vf', 'scale=-2:240', '-q:v', '5', '-f', 'mjpeg', '-y', str(tmp)], 30)
        try:
            if rc == 0 and tmp.exists() and tmp.stat().st_size > 300: os.replace(str(tmp), str(out)); return out
            tmp.unlink()
        except Exception: pass
        return None

    def _edit_clip_rows(self, sid):
        """[{id,f,path,kind,i,n,dur,sz,grid,name,t}] newest project first."""
        out = []
        for p in self._edit_scan(fresh=True).get(int(sid), []):
            for f in p.get('files') or []:
                path = next((Path(d) / f['f'] for d in p.get('dirs') or [] if (Path(d) / f['f']).is_file()), None)
                if path is None: continue
                out.append({'id': p['id'], 'f': f['f'], 'path': path, 'kind': f.get('kind'), 'i': f.get('i'), 'n': f.get('n'), 'sz': f.get('sz', 0), 'name': p.get('name') or '', 't': p.get('t') or 0,
                            'dur': float(f.get('dur') or 0) if f.get('kind') == 'all' else float(f.get('b') or 0) - float(f.get('a') or 0), 'grid': (p.get('opt') or {}).get('from') == 'grid'})
        return out

    def _edit_mp4_rows(self):
        """「刪除已剪輯」：有剪輯成品、而且 MP4 還在的場次。"""
        sc = self._edit_scan(fresh=True); idx = self._vb_index(); busy = self._busy_session_ids(); rows = []; es = self._edit_state()
        with es['lock']: editing = {j['sid'] for j in es['q']} | ({int((es.get('cur') or {}).get('sid') or 0)} if es.get('cur') else set())
        for sid, L in sc.items():
            fl = [x for p in L for x in p['files']]
            if not fl: continue
            mp4 = idx.get(int(sid)) or []
            b = 0
            for p in mp4:
                try: b += p.stat().st_size
                except Exception: pass
            r = self._web_db('SELECT username,live_start_epoch,started_at FROM sessions WHERE id=?', (int(sid),))
            u = str(r[0][0] or '') if r else ''
            try: t = float(r[0][1]) if r and r[0][1] else datetime.fromisoformat(str(r[0][2])).timestamp()
            except Exception: t = 0
            rows.append({'sid': int(sid), 'u': u, 'name': self.streamer_names.get(u, u), 't': t, 'segs': sum(len(p.get('segs') or []) for p in L if p['files']),
                         'files': len(fl), 'ebytes': sum(int(x.get('sz') or 0) for x in fl), 'mp4': len(mp4), 'bytes': b, 'busy': int(sid) in busy or int(sid) in editing})
        rows.sort(key=lambda r: (r['mp4'] == 0, -r['t']))
        return {'rows': rows}

    def _edit_badge(self):
        """V0.7.36 上面「✂ 轉檔」的小數字：做好的支數＋排隊中還沒做好的段數（網頁記住看過幾支，多出來的就是新的）、正在轉的工作數."""
        es = self._edit_state()
        with es['lock']: cur = dict(es.get('cur') or {}); q = [dict(j) for j in es['q']]
        def nseg(j):
            n = int(j.get('n') or len(j.get('segs') or []) or 0)
            return (n if j.get('split') else 0) + (1 if j.get('merge') else 0) or n
        pend = sum(nseg(j) for j in q) + (max(0, nseg(cur) - int(cur.get('done') or 0)) if cur else 0)
        try: files = sum(len(p.get('files') or []) for P in self._edit_scan().values() for p in P)
        except Exception: files = 0
        return {'ok': True, 'files': files, 'pend': pend, 'run': len(q) + (1 if cur else 0)}

    def _edit_jobs(self):
        """V0.7.20 「轉檔」浮動視窗：剪輯／初剪正在做的、排隊的、最近做好的（每一筆可以開那一場的回放）."""
        es = self._edit_state(); nm = lambda u: self.streamer_names.get(u, u)
        def sname(sid):
            try: r = self._web_db('SELECT username FROM sessions WHERE id=?', (int(sid),)); return nm(r[0][0]) if r else ''
            except Exception: return ''
        with es['lock']: cur = dict(es.get('cur') or {}); q = [dict(j) for j in es['q']]
        def job(j, state):
            sg = j.get('segs') or []
            return {'sid': int(j['sid']), 'name': sname(j['sid']), 'state': state, 'n': int(j.get('n') or len(sg)), 'msg': str(j.get('msg') or ''), 'done': j.get('done', 0), 'total': j.get('total', 0),
                    'split': bool(j.get('split')), 'merge': bool(j.get('merge')), 'eid': j.get('eid', ''),
                    'segs': [[float(x.get('a') or 0), float(x.get('b') or 0)] for x in sg[:60] if isinstance(x, dict)]}
        run = ([job(cur, 'run')] if cur else []) + [job(j, 'wait') for j in q]
        recent = []
        try:
            for sid, P in self._edit_scan().items():
                for p in P:
                    fs = p.get('files') or []
                    if not fs: continue
                    recent.append({'sid': int(sid), 'name': sname(sid), 't': float(p.get('t') or 0), 'grid': (p.get('opt') or {}).get('from') == 'grid', 'pname': p.get('name') or '',
                                   'segs': [[float(x.get('a') or 0), float(x.get('b') or 0)] for x in (p.get('segs') or [])[:60] if isinstance(x, dict)],
                                   'files': [{'f': x['f'], 'kind': x.get('kind'), 'i': x.get('i'), 'n': x.get('n'), 'dur': (x.get('dur') or 0) if x.get('kind') == 'all' else (float(x.get('b') or 0) - float(x.get('a') or 0)), 'sz': x.get('sz', 0)} for x in fs]})
        except Exception: pass
        recent.sort(key=lambda x: -x['t'])
        return {'ok': True, 'run': run, 'recent': recent[:80]}

    def _edit_del_mp4(self, sids):
        """Delete the MP4 of these edited sessions, one after the other (delete_videos: 10 pictures + gift clips first). The edits stay."""
        sids = [int(x) for x in sids][:2000]
        es = self._edit_state()
        with es['lock']: editing = {j['sid'] for j in es['q']} | ({int((es.get('cur') or {}).get('sid') or 0)} if es.get('cur') else set())
        skip = [x for x in sids if x in editing]; sids = [x for x in sids if x not in editing]
        if not sids: return {'ok': False, 'message': '勾選的場次還在剪輯（排隊或輸出中），等剪完再刪 MP4'}
        fv = self._hlf_sids(); fmsg = self._hlf_skip_msg(fv, sids); sids = [x for x in sids if not fv.get(x)]   # V0.7.42.033 有 ⭐ 收藏的場次不刪
        if not sids: return {'ok': False, 'message': '勾選的場次都有 ⭐ 收藏的片段，沒有刪 MP4（真的要刪請先取消收藏）'}
        def work():
            for sid in sids:
                try:
                    r = self._web_db('SELECT username FROM sessions WHERE id=?', (sid,))
                    if not r: continue
                    for _ in range(3600):
                        if not self._purge_state().get('running'): break
                        time.sleep(1)
                    for _t in range(1200):
                        rr = self.delete_videos(str(r[0][0]), sid, why='edit')
                        if rr.get('ok') or '上一個刪除' not in str(rr.get('message', '')): break
                        time.sleep(0.5)
                    time.sleep(0.5)
                    for _ in range(36000):
                        if not self._purge_state().get('running'): break
                        time.sleep(1)
                except Exception: self._ui_error(f'刪除已剪輯 MP4 #{sid}')
            try: self.__dict__.get('_vb_idx', {}).update(t=0); self.__dict__.get('_mp4sz', {}).update(t=0); self._web_mi_cache = None
            except Exception: pass
        threading.Thread(target=work, name='TikLiveEditDelMp4', daemon=True).start()
        self._wd_log(f'刪除已剪輯：{len(sids)} 場的 MP4（剪輯成品保留）')
        return {'ok': True, 'message': f'正在背景刪除 {len(sids)} 場的 MP4（剪輯成品、M4A、紀錄都保留；刪之前會先截 60 張圖）' + (f'；{len(skip)} 場還在剪輯，先不刪' if skip else '') + fmsg}

    def _clipaf_done(self):
        S = self._clipaf_S()
        if S['done'] is None:
            try: S['done'] = {str(k): v for k, v in dict(json.loads((Path(PACKAGE_ROOT) / '_DB_SSD' / 'clip_after.json').read_text(encoding='utf-8'))).items() if isinstance(v, dict)}
            except Exception: S['done'] = {}
        return S['done']

    def _clipaf_save(self):
        D = self._clipaf_done()
        try:
            if len(D) > 4000:
                for k in sorted(D, key=lambda k: float(D[k].get('t') or 0))[:len(D) - 3000]: D.pop(k, None)
            fp = Path(PACKAGE_ROOT) / '_DB_SSD' / 'clip_after.json'; fp.parent.mkdir(parents=True, exist_ok=True); tp = fp.with_suffix('.tmp')
            tp.write_text(json.dumps(D, ensure_ascii=False), encoding='utf-8'); os.replace(str(tp), str(fp))
        except Exception: pass

    def _clipaf_cands(self, cfg, hours):
        """最近 hours 小時下播（至少 20 分鐘前）、還沒處理的場次 → [(sid, 帳號, 下播時間, 符合條件的禮物數, 檔案總管有沒有這場的 MP4)]，新的在前。只問資料庫（兩次查詢）＋現成的影片索引."""
        names = [str(x) for x in (cfg.get('names') or [])][:500]; mn = int(cfg.get('min') or 0)
        if not names and mn <= 0: return []
        now = time.time(); D = self._clipaf_done(); S = []
        rows = self._web_db("SELECT id, username, ended_at FROM sessions WHERE started_at >= ? AND status IN ('ENDED','DISCONNECTED') AND ended_at IS NOT NULL ORDER BY id DESC LIMIT 1500",
                            (time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(now - (hours + 30) * 3600)),))
        for sid, u, en in rows:
            x = D.get(str(sid))
            if x and not (x.get('retry') and now >= float(x.get('retry') or 0)): continue      # 做過了；失敗的要到重試時間才再排
            try: te = datetime.fromisoformat(str(en)).timestamp()
            except Exception: continue
            if now - hours * 3600 <= te <= now - 20 * 60: S.append((int(sid), str(u or ''), te))
        out = []
        for i in range(0, len(S), 400):
            cond = []; par = []
            if mn > 0: cond.append('COALESCE(diamonds,0) >= ?'); par.append(mn)
            if names: cond.append('gift_name IN (%s)' % ','.join('?' * len(names))); par += names
            cnt = {int(a): int(b) for a, b in self._web_db(f'SELECT session_id, COUNT(*) FROM gifts WHERE session_id IN ({",".join(str(x[0]) for x in S[i:i + 400])}) AND ({" OR ".join(cond)}) GROUP BY session_id', tuple(par))}
            out += [(sid, u, te, cnt.get(sid, 0)) for sid, u, te in S[i:i + 400]]
        try: ix = self._vb_index() or {}
        except Exception: ix = {}
        return [(sid, u, te, n, bool(n and ix.get(sid))) for sid, u, te, n in out]

    def _clipaf_why_not(self, user):
        """現在不適合剪 → 原因（空字串＝可以）. user＝你親手按的（📌 標記、✂ 現在剪）：C 槽守門員 1 級不擋（LOG 11/29：C 還有 140 GB，照速度預測就亮 1 級，晚上一半時間都是 1 級），2 級以上才擋."""
        if _app_closing(): return '程式正在關'
        if self._clip_state().get('running'): return '有別的禮物片段正在剪'
        try:
            if self._purge_state().get('running'): return '正在刪 MP4'
        except Exception: pass
        try:
            lv_ = int(self._cg2_level() or 0)
            if lv_ >= (2 if user else 1): return f'C 槽空間吃緊（守門員第 {lv_} 級）'
        except Exception: pass
        try:
            bz, why = self._busy_guard(ignore_c=True)[:2]
            if bz: return f'電腦忙（{why}）'
        except Exception: pass
        lane = getattr(QApplication.instance(), '_tlm_hdd_lane', None)
        if lane is not None and not getattr(lane, 'dead', False) and getattr(lane, 'cur', None): return '正在搬檔到硬碟'
        return ''

    def _clipaf_ssd_gb(self):
        """C 槽 _CLIP_SSD 裡還沒搬到影片庫的禮物片段共幾 GB（背景執行緒用）."""
        n = 0
        try:
            for d in os.scandir(str(self._clip_ssd_root())):
                if not d.is_dir(): continue
                try:
                    for f in os.scandir(d.path):
                        try: n += f.stat().st_size
                        except Exception: pass
                except Exception: pass
        except Exception: pass
        return n / 1073741824

    def _clipaf_work(self, cfg, once):
        """背景執行緒：一場一場剪，做到時間用完或電腦忙為止."""
        S = self._clipaf_S(); D = self._clipaf_done(); t_end = time.time() + (1500 if once else 120); nm = getattr(self, 'streamer_names', {}) or {}; dirty = False
        C = self._clipaf_cands(cfg); now = time.time()
        for sid, u, te, n, has in C:
            if not n: D[str(sid)] = {'t': round(now), 'made': 0, 'msg': '沒有符合的禮物'}; dirty = True
        todo = [c for c in C if c[4]]; S['wait'] = len(todo); S['msg'] = ''     # 檔案總管還沒有 MP4 的（還在轉、只錄聲音、已經刪了）先不碰，下一輪再看；過了 48 小時就不看了
        try:
            for sid, u, te, n, has in todo:
                if time.time() > t_end: break
                why = self._clipaf_why_not(user=bool(once))
                if why: S['msg'] = f'{why}，等下一輪'; break
                gb = self._clipaf_ssd_gb()
                if gb > 6: S['msg'] = f'剪好的片段還有 {gb:.1f} GB 在 C 槽、還沒搬到影片庫，等搬走再剪'; break     # C 槽不准滿：這個功能最多佔 6 GB
                S['cur'] = f'#{sid:05d} {nm.get(u, u)}'
                r = self._clip_make(sid, cfg, '下播後自動', overwrite=False) or {}
                msg = str(r.get('message') or ''); made = int(r.get('made') or 0); old = D.get(str(sid)) or {}
                if r.get('ok'): D[str(sid)] = {'t': round(time.time()), 'made': made, 'msg': ''}
                else:
                    tries = int(old.get('tries') or 0) + (0 if 'C 槽' in msg else 1)   # 沒成功：30 分鐘後再試，最多 3 次（C 槽不夠不算次數）
                    D[str(sid)] = dict({'t': round(time.time()), 'made': made, 'msg': msg[:120], 'tries': tries}, **({'retry': round(time.time() + 1800)} if tries < 3 else {}))
                dirty = True; S['wait'] = max(0, S['wait'] - 1)
                if made or not r.get('ok'):
                    S['last'] = (S['last'] + [[int(sid), str(nm.get(u, u)), made, round(time.time()), '' if r.get('ok') else msg[:80]]])[-12:]
                if 'C 槽' in msg: S['msg'] = msg; break
                time.sleep(1.0)                                                    # 兩場中間讓一下
        finally:
            S['cur'] = ''
            if dirty: self._clipaf_save()
            try: self.__dict__.get('_fxh', {}).update(t=0)                          # 精彩畫面清單下次打開重新列
            except Exception: pass

    def _clipaf_start(self, cfg, once, marks_only):
        """開一條背景執行緒做一輪（一次只有一條）。正在做 → 記下來，這一輪做完接著做：標記再看一次；「現在剪」按的那一次排在後面."""
        S = self._clipaf_S()
        with S['lk']:
            if S['busy']:
                S['again'] = True
                if once and not marks_only and cfg is not None: S['next'] = cfg
                return False
            S['busy'] = True; S['once'] = bool(once); S['again'] = False
        def run_():
            c_, o_, mo_ = cfg, once, marks_only; ok_ = False
            try:
                while True:
                    try: self._mark_work()                                      # V1.2.73 📌 標記的先剪（你親手標的）
                    except Exception as ex: self._mark_S()['msg'] = f'出錯：{type(ex).__name__}: {ex}'
                    if not mo_ and c_ is not None:
                        try: self._clipaf_work(c_, o_)
                        except Exception as ex: S['msg'] = f'出錯：{type(ex).__name__}: {ex}'
                    with S['lk']:                                               # 同一把鎖裡決定要不要收工 → 剛排進來的不會漏掉
                        nx = S.pop('next', None); ag = bool(S.get('again')); S['again'] = False
                        if nx is None and not ag: S['busy'] = False; S['once'] = False; S['t'] = time.time(); ok_ = True; return
                    c_, o_, mo_ = (nx, True, False) if nx is not None else (None, False, True)
                    S['once'] = bool(o_)
            finally:
                if not ok_: S['busy'] = False; S['once'] = False; S['t'] = time.time()
        threading.Thread(target=run_, name='TikLiveClipAfter', daemon=True).start(); return True

    def _clipaf_tick(self):
        """每分鐘（主執行緒，只看時間）：開關有開、5 分鐘到了 → 開背景執行緒做一輪."""
        S = self._clipaf_S(); now = time.time()
        if S['busy'] or now - float(S['t'] or 0) < 300: return
        S['t'] = now
        cfg = self._clip_cfg(); auto = bool(cfg.get('after') and (cfg['names'] or cfg['min'] > 0))
        ML = self._mark_S()['L']; marks = ML is None or any(m.get('st') == 'wait' for m in ML)    # V1.2.73 有 📌 標記在等影片（還沒讀過檔也去看一次）
        if not auto and not marks: return
        self._clipaf_start(cfg if auto else None, marks_only=not auto)

    def _clipaf_info(self, count, cfg):
        """GET fxh/auto（只讀）：開關、條件、還有幾場沒剪、最近剪了什麼."""
        S = self._clipaf_S(); cfg = cfg or self._clip_cfg(); can = bool(cfg['names'] or cfg['min'] > 0); wait = gifts = pend = 0
        if can and count:
            try:
                C = self._clipaf_cands(cfg); R = [c for c in C if c[4]]; wait = len(R); gifts = sum(c[3] for c in R)
                pend = sum(1 for c in C if c[3] and not c[4] and time.time() - c[2] < 12 * 3600)      # 下播 12 小時內、還沒有 MP4：多半還在轉
            except Exception: pass
        return {'ok': True, 'after': bool(cfg.get('after')), 'min': int(cfg['min']), 'names': len(cfg['names']), 'pre': cfg['pre'], 'post': cfg['post'], 'can': can, 'busy': bool(S['busy']), 'once': bool(S.get('once')),
                'cur': S.get('cur') or '', 'msg': S.get('msg') or '', 'wait': wait, 'gifts': gifts, 'pend': pend, 'last': list(reversed(S.get('last') or []))[:8], 'now': time.time(),
                'marks': sum(1 for m in (self._mark_S()['L'] or []) if m.get('st') == 'wait')}

    def _clipaf_set(self, d):
        """POST fxh/auto（要密碼，主執行緒）：after＝開關、min＝鑽石門檻、now＝現在剪一次."""
        x = {}
        if 'after' in d: x['after'] = bool(d.get('after'))
        if 'min' in d:
            try: x['min'] = max(0, min(10000000, int(float(d.get('min') or 0))))
            except Exception: return {'ok': False, 'message': '鑽石數要填數字'}
        cfg = self._clip_set_cfg(x) if x else self._clip_cfg()
        msg = '已儲存'
        if d.get('now'):
            if not (cfg['names'] or cfg['min'] > 0): return {'ok': False, 'message': '還沒設定要剪哪些禮物（先填鑽石數，或到檔案總管的「禮物片段」選禮物）'}
            why = self._clipaf_why_not(user=True)
            if why: return {'ok': False, 'message': f'現在先不剪：{why}'}
            msg = '開始剪了（一場一場來，電腦忙會自己停）' if self._clipaf_start(cfg, once=True) else '正在剪別的，這一輪做完接著剪'
        elif 'after' in x: msg = '下播後自動剪：' + ('開（影片轉好之後自己剪，電腦忙會等）' if x['after'] else '關')
        return dict(self._clipaf_info(count=False), message=msg)

    def _edit_by_user(self):
        """TK_V0.8.33 {主播: {'n': 剪過幾場, 'p': 幾個剪輯成品, 't': 最近一次}}（不限日期；有影片檔的剪輯專案才算，禮物自動小片段不算）. 10 分鐘快取."""
        c = self.__dict__.get('_ebu_c')
        if c and time.time() - c[0] < 600: return c[1]
        out = {}
        try:
            E = {int(sid): L for sid, L in self._edit_scan().items() if any(p_.get('files') for p_ in L)}
            E = {s: L for s, L in E.items() if s < 9000000}; ids = sorted(E); um = {}      # V1.6.66 ⚖ 剪輯比例：兩邊都只看監控到的場次
            for i in range(0, len(ids), 500):
                ch = ids[i:i + 500]
                for sid, u in self._web_db(f"SELECT id, username FROM sessions WHERE id IN ({','.join('?' * len(ch))})", tuple(ch)) or []: um[int(sid)] = str(u or '')
            for sid, L in E.items():
                u = um.get(sid)
                if not u: continue
                x = out.setdefault(u, {'n': 0, 'p': 0, 't': 0, 'sec': 0.0})
                x['n'] += 1; x['p'] += sum(1 for p_ in L if p_.get('files')); x['t'] = max(x['t'], max(float(p_.get('t') or 0) for p_ in L))
                for p_ in L:                                                    # 剪了多長：標的每一節加總（沒有標節的，每個檔當 1 分鐘）
                    if not p_.get('files'): continue
                    sg_ = [g for g in p_.get('segs') or [] if isinstance(g, dict)]
                    x['sec'] += sum(max(0.0, float(g.get('b') or 0) - float(g.get('a') or 0)) for g in sg_) if sg_ else 60.0 * len(p_['files'])
            if out:                                                             # 這位總共幾場（不限日期）→ 剪輯比例
                for u_, n_ in self._web_db(f"SELECT username, COUNT(*) FROM sessions WHERE id<9000000 AND username IN ({','.join('?' * len(out))}) GROUP BY username", tuple(out)) or []:
                    if str(u_) in out: out[str(u_)]['tot'] = int(n_ or 0)
        except Exception: pass
        self.__dict__['_ebu_c'] = (time.time(), out); return out

    def _mix_items(self, sid, live):
        """這場所有手機版：[{id, up(上傳的), s, e（開播後第幾秒）, dur, name, path}]."""
        if live is None:
            try: live = float(self._history_live_epoch(int(sid)))               # 跟回放用同一個開播時間
            except Exception: live = 0.0
        out = []
        for x in self._phr_for_sid(sid):
            st_ = float(x['e0']) - float(live); d_ = float(x.get('dur') or 0)
            out.append({'id': str(x['id']), 'up': not x.get('pfx'), 'man': x.get('align') == 'man', 's': round(st_, 2), 'e': round(st_ + d_, 2) if d_ else None, 'dur': d_, 'name': Path(str(x.get('path') or '')).name, 'path': str(x.get('path') or '')})
        return out, float(live or 0)

    def _mix_plan(self, sid, items):
        """[[開始秒, 結束秒, 上傳的 id], ...]：有存過用存的，沒有＝每個上傳的整段都蓋上去."""
        p = self._mix_all().get(str(int(sid)))
        if isinstance(p, list): return [[float(a), float(b), str(i)] for a, b, i in p]
        items = items if items is not None else self._mix_items(sid)[0]
        return [[x['s'], x['e'], x['id']] for x in items if x['up'] and x['e'] is not None]

    def _mix_segs(self, sid, live):
        """算出要接的段：[(id, 開始秒, 結束秒, 檔案內第幾秒)]；上傳的照設定蓋上去，其他時間用手機特效（同時有好幾段時後開始的優先）."""
        items, live = self._mix_items(sid, live)
        if not items: return []
        M = {x['id']: x for x in items}; plan = self._mix_plan(sid, items)
        top = []
        for a, b, i in plan:
            x = M.get(str(i))
            if not x or x['e'] is None: continue
            a, b = max(a, x['s']), min(b, x['e'])
            if b - a > 0.5: top.append((a, b, x['id']))
        base = [(x['s'], x['e'] if x['e'] is not None else x['s'] + 1e7, x['id']) for x in items if not x['up']]
        cuts = sorted({v for a, b, _ in top + base for v in (a, b)})
        res = []
        for k in range(len(cuts) - 1):
            a, b = cuts[k], cuts[k + 1]; m = (a + b) / 2; pick = None
            for ta, tb, i in top:
                if ta <= m < tb: pick = i                                       # 後面設定的優先
            if pick is None:
                c = [(ba, i) for ba, bb, i in base if ba <= m < bb]
                if c: pick = max(c)[1]
            if pick is None: continue
            if res and res[-1][0] == pick and abs(res[-1][2] - a) < 0.01: res[-1][2] = b
            else: res.append([pick, a, b])
        return [(i, a, b, a - M[i]['s']) for i, a, b in res]

    def _mix_info(self, sid):
        items, live = self._mix_items(sid)
        return {'ok': True, 'sid': int(sid), 'live': live, 'items': [{k: v for k, v in x.items() if k != 'path'} for x in items], 'plan': self._mix_plan(sid, items),
                'saved': str(int(sid)) in self._mix_all(), 'segs': [[i, round(a, 1), round(b, 1)] for i, a, b, _o in self._mix_segs(sid, live)], 'mj': dict(self._pfx_S().get('mj') or {}), 'ma': dict(self._pfx_S().get('ma') or {})}

    def _mix_align(self, d):
        """V1.1.76 手動對齊：上傳的影片第 ut 秒＝開播後第 rt 秒（你在兩個播放器對到同一瞬間）；fine=1 再用聲音在前後 2 秒內找最準的一點. d=秒數 → 只挪幾秒."""
        sid = int(d.get('sid') or 0); iid = str(d.get('id') or ''); S = self._pfx_S()
        it = self._phr_db()['items'].get(iid)
        if not it or it.get('st') != 'ok' or int(it.get('sid') or 0) != sid: return {'ok': False, 'message': '找不到這支上傳的影片（要先歸檔到這場）'}
        if (S.get('ma') or {}).get('run'): return {'ok': False, 'message': '上一次對齊還在算'}
        try: live = float(self._history_live_epoch(sid))
        except Exception: return {'ok': False, 'message': '讀不到這場的開播時間'}
        s_old = float(it['e0']) - live
        if d.get('glob'):                                                       # V1.1.91 🎧 讓電腦用聲音整場找
            S['ma'] = {'run': True, 'sid': sid, 'id': iid, 'msg': '🎧 整場錄音找這支在哪（幾十秒～幾分鐘）…', 't': time.time()}
            def gw():
                try: m_ = self._phr_global_fix(iid, sid) or '✖ 這場沒有錄音檔可以比'
                except Exception as ex: m_ = f'✖ {ex}'
                S['ma'].update(run=False, msg=m_)
            threading.Thread(target=gw, daemon=True, name='TikLiveMixGlobal').start()
            return {'ok': True, 'message': '🎧 開始整場找'}
        if d.get('d') is not None:
            s_new = s_old + max(-600.0, min(600.0, float(d['d'])))
            self._mix_set_e0(sid, it, live, s_old, s_new, f'手動挪 {float(d["d"]):+.1f} 秒')
            return {'ok': True, 'message': f'✔ 挪了 {float(d["d"]):+.1f} 秒', 's': round(s_new, 2)}
        try: ut = float(d['ut']); rt = float(d['rt'])
        except Exception: return {'ok': False, 'message': '缺少兩邊的時間'}
        s_man = rt - ut
        S['ma'] = {'run': True, 'sid': sid, 'id': iid, 'msg': '用聲音在前後 2 秒內找最準的一點…' if d.get('fine', 1) else '存起來…', 't': time.time()}
        threading.Thread(target=self._mix_align_run, args=(sid, it, live, s_old, s_man, ut, bool(d.get('fine', 1))), daemon=True, name='TikLiveMixAlign').start()
        return {'ok': True, 'message': '🎯 對齊中…', 's': round(s_man, 2)}

    def _mix_align_refs(self, sid, live, T):
        """開播後第 T 秒有聲音的檔：[(檔案, 這個檔第 0 秒＝開播後第幾秒, 說明)]."""
        out = []
        try:
            _l, files, segs = self._web_replay_files(sid)
            for g in segs:
                f = files[g['f']]
                if f['kind'] not in ('video', 'flv'): continue
                if g['start'] - 30 <= T and (g.get('end') is None or T <= g['end'] + 30): out.append((f['path'], g['start'] - float(g.get('off') or 0), '原本錄的'))
        except Exception: pass
        try:
            a = self._history_audio_file(sid)
            if a:
                rec = self._history_recording_info(sid, live, None) or {}
                R0 = rec.get('record_start_epoch')
                if R0: out.append((Path(a), float(R0) - live, '錄音檔'))
        except Exception: pass
        for x in self._mix_items(sid, live)[0]:
            if not x['up'] and x['s'] - 30 <= T <= (x['e'] or x['s'] + 1e7) + 30: out.append((Path(x['path']), x['s'], '手機特效'))
        return out

    def _mix_align_run(self, sid, it, live, s_old, s_man, ut, fine):
        S = self._pfx_S(); J = S['ma']; s_new = s_man; how = '你對的'
        try:
            if fine:
                ff = self._experiment_ffmpeg(); up = Path(it['path']); dur = float(it.get('dur') or 0)
                if not ff: raise RuntimeError('找不到 ffmpeg')
                if not dur:
                    try: dur = float(ffmpeg_info(ff, up)[3] or 0)
                    except Exception: dur = 0
                plen = max(6.0, min(20.0, (dur or 30) - 1)); pss = max(0.0, min(ut - plen / 2, (dur or ut + plen) - plen))
                best = None
                for ref, z0, lab in self._mix_align_refs(sid, live, s_man + ut):
                    if not Path(ref).is_file(): continue
                    J['msg'] = f'聲音比對：{lab}…'
                    center = s_man + pss - z0                                   # 上傳的第 pss 秒在參考檔第幾秒
                    if center < 0: continue
                    try: c, apos, _sec = self._phr_align(ff, up, pss, plen, ref, center, 2.0)
                    except Exception: continue
                    if c > -1 and (best is None or c > best[0]): best = (c, z0 + apos - pss, lab)
                if best and best[0] >= 0.3 and abs(best[1] - s_man) <= 2.05:
                    s_new = best[1]; how = f'聲音微調 {s_new - s_man:+.2f} 秒（{best[2]}，相似度 {best[0]:.2f}）'
                elif best: how = f'聲音前後 2 秒內沒找到更準的（最像 {best[0]:.2f}），照你對的'
                else: how = '這段沒有可以比的聲音，照你對的'
            self._mix_set_e0(sid, it, live, s_old, s_new, '手動對齊・' + how)
            J.update(msg=f'✔ 對齊好了：這支從開播 {fmt_elapsed(max(0, s_new)) if s_new >= 0 else "前 " + fmt_elapsed(-s_new)} 開始；{how}', s=round(s_new, 2), ok=True)
        except Exception as e: J.update(msg=f'✖ 對齊失敗：{e}')
        finally: J['run'] = False

    def _mix_set_e0(self, sid, it, live, s_old, s_new, why):
        it['e0'] = float(live) + float(s_new); it['L0'] = round(float(s_new), 1); it['align'] = 'man'
        it['msg'] = f'{why}：#{int(sid):05d}'; self._phr_save()
        dlt = float(s_new) - float(s_old); dd = self._mix_all(); p = dd.get(str(int(sid)))
        if isinstance(p, list) and abs(dlt) > 0.001:                            # 存過的「蓋幾分到幾分」跟著這支一起挪（蓋的還是同一段內容）
            dd[str(int(sid))] = [[round(float(a) + dlt, 2), round(float(b) + dlt, 2), i] if str(i) == str(it['id']) else [a, b, i] for a, b, i in p]
            pp = self._mix_path(); tp = pp.with_suffix('.tmp'); tp.write_text(json.dumps(dd, ensure_ascii=False), encoding='utf-8'); os.replace(tp, pp)
        self.__dict__.get('_rpb_c', {}).pop(int(sid), None)
        try: self._pfx_log(f'🎯 手機版對齊 #{int(sid):05d} {Path(str(it.get("path") or "")).name}：{s_old:.2f} → {s_new:.2f} 秒（{why}）')
        except Exception: pass

    def _mix_save(self, sid, plan):
        self.__dict__.get('_rpb_c', {}).pop(int(sid), None)
        d = self._mix_all()
        if plan is None: d.pop(str(int(sid)), None)
        else: d[str(int(sid))] = [[round(float(a), 2), round(float(b), 2), str(i)] for a, b, i in plan if float(b) > float(a)]
        p = self._mix_path(); tp = p.with_suffix('.tmp'); tp.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)
        return {'ok': True, 'message': '✔ 已套用（回放的「手機」版本照這個接）' if plan is not None else '✔ 回到預設（上傳的整段蓋上去）'}

    def _mix_out(self, sid):
        S = self._pfx_S()
        if (S.get('mj') or {}).get('run'): return {'ok': False, 'message': '上一支合併還在做'}
        items, live = self._mix_items(sid); segs = self._mix_segs(sid, live); M = {x['id']: x for x in items}
        segs = [z for z in segs if Path(M[z[0]]['path']).is_file() and z[2] - z[1] >= 0.5]
        if not segs: return {'ok': False, 'message': '這場沒有可以接的手機版'}
        S['mj'] = {'run': True, 'sid': int(sid), 'msg': f'準備接 {len(segs)} 段', 'done': 0, 'total': len(segs)}
        threading.Thread(target=self._mix_out_run, args=(int(sid), segs, M), daemon=True, name='TikLiveMix').start()
        return {'ok': True, 'message': f'🎬 開始輸出：{len(segs)} 段，每段一支（各自原本的解析度；被上傳的蓋掉的那段手機特效不輸出）'}

    def _mix_out_run(self, sid, segs, M):
        """V1.1.78 照「結果」每一段各輸出一支（不同解析度不混在一起、不補黑邊）：上傳的那段蓋掉的手機特效不輸出；
        整支檔案都用到 → 直接複製（不重新壓縮）；只用到一部分 → 照原本解析度精準剪（顯示卡壓縮）."""
        S = self._pfx_S(); J = S['mj']; done = []
        try:
            ff, enc = self._pfx_ffenc()
            if not ff: raise RuntimeError('找不到 ffmpeg')
            va = self._video_encoder_args(enc)
            r_ = self._web_db('SELECT username, started_at FROM sessions WHERE id=?', (sid,)) or [['', '']]
            u = str(r_[0][0] or ''); nick = self.streamer_names.get(u, u)
            try: ts = datetime.fromisoformat(str(r_[0][1])).strftime('%Y%m%d_%H%M%S')
            except Exception: ts = time.strftime('%Y%m%d_%H%M%S')
            od = self._pfx_vdir(u or 'x') / re.sub(r'[\\/:*?"<>|\s]+', '_', f'{nick}_{ts}_#{sid}_手機合併'); k_ = 2
            while od.exists() and any(od.iterdir()): od = od.with_name(od.name.rsplit('_手機合併', 1)[0] + f'_手機合併{k_}'); k_ += 1
            od.mkdir(parents=True, exist_ok=True); n = len(segs); hm = lambda t: ('前' if t < 0 else '') + fmt_elapsed(abs(t)).replace(':', '')
            for k, (i, a, b, off) in enumerate(segs):
                for _w in range(120):
                    try: bz = self._busy_guard()[0]
                    except Exception: bz = False
                    if not bz: break
                    J['msg'] = '電腦忙，先等'; time.sleep(5)
                x = M[i]; src = Path(x['path']); lab = '上傳的' if x['up'] else '手機特效'
                out = od / re.sub(r'[\\/:*?"<>|\s]+', '_', f'{k + 1:02d}_{lab}_開播{hm(a)}-{hm(b)}.mp4'); part = out.with_suffix('.part.mp4')
                dur = float(x.get('dur') or 0) or self._pfx_fdur(src, 0)
                whole = off <= 0.3 and (not dur or (b - a) >= dur - 0.3)
                J.update(msg=f'第 {k + 1}/{n} 段：{lab} {fmt_elapsed(b - a)}（{"整支複製" if whole else "照原本解析度剪"}）', done=k)
                if whole: cmd = [ff, '-y', '-v', 'error', '-i', str(src), '-map', '0:v:0', '-map', '0:a:0?', '-c', 'copy', '-movflags', '+faststart', str(part)]
                else: cmd = [ff, '-y', '-v', 'error', '-ss', f'{max(0.0, off):.3f}', '-i', str(src), '-t', f'{b - a:.3f}', '-map', '0:v:0', '-map', '0:a:0?'] + va + ['-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', str(part)]
                r = None
                if not whole and enc != 'libx264':                                         # V1.1.85 先連解碼都交給顯示卡
                    r = subprocess.run(cmd[:4] + ['-hwaccel', 'auto'] + cmd[4:], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=4 * 3600, **_no_window_kwargs(idle=True))
                if r is None or r.returncode != 0: r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=4 * 3600, **_no_window_kwargs(idle=True))
                if r.returncode != 0 and not whole and enc != 'libx264':                   # 顯示卡不行就用 CPU 再做一次
                    cmd = [c for c in cmd]; vi = cmd.index(va[0]); cmd[vi:vi + len(va)] = self._video_encoder_args('libx264')
                    r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=4 * 3600, **_no_window_kwargs(idle=True))
                if r.returncode != 0 or not part.is_file(): raise RuntimeError(f'第 {k + 1} 段失敗：' + (r.stderr or b'').decode('utf-8', 'replace')[-200:])
                os.replace(part, out); done.append(out)
            J.update(msg=f'✔ 好了：{n} 支（各自原本的解析度）在 {od.name}\\', out=str(od), done=n)
            self._pfx_log(f'🧩 手機版合併：{n} 段各一支 → {od.name}')
            L = self._pfx_idx()
            for k, (i, a, b, off) in enumerate(segs):
                if k < len(done): L.append({'u': u, 'name': nick, 'sid': sid, 'ls': None, 'seg': k + 1, 't0': time.time() - (b - a), 't1': time.time(), 'f': str(done[k]), 'sz': done[k].stat().st_size, 'mp4': True, 'mix': 1})
            p = self._pfx_idx_path(); tp = p.with_suffix('.tmp'); tp.write_text(json.dumps(L[-2000:], ensure_ascii=False), encoding='utf-8'); os.replace(tp, p)
        except Exception as e: J['msg'] = f'✖ {e}' + (f'（已做好 {len(done)} 支）' if done else ''); self._pfx_log(f'手機版合併失敗：{e}')
        finally: J['run'] = False

    def _external_merge_media(self, src_pkg, mapping, say):
        """Copy the other computer's recordings (old session_<id> folders) here with the new ids, then organize them
        into TikLiveMonitor_Video as 暱稱_開播時間. Returns (copied folders, organized jobs)."""
        src_pkg=Path(src_pkg); done=[]
        sources=[]
        for r in (src_pkg/'TikLiveMonitor_History_M4A', src_pkg/'TikLiveMonitor_History_MP3'):
            if r.exists(): sources+=[(d,'audio') for d in r.glob('session_*') if d.is_dir()]
        for r in (src_pkg/'TikLiveMonitor_Video', src_pkg.parent/'Video'):
            if r.exists(): sources+=[(d,'video') for d in list(r.glob('*/session_*'))+list(r.glob('session_*')) if d.is_dir()]
        lib_src=src_pkg/'TikLiveMonitor_Video'/'_JSON'              # the other computer already organized: copy files + JSON
        for i,(d,kind) in enumerate(sources):
            m=re.match(r'session_(\d+)_(.*)$',d.name)
            if not m: continue
            new=mapping.get(int(m.group(1)))
            if not new: continue
            if say: say(f'複製錄音／錄影 {i+1}/{len(sources)}：{d.name}')
            base=(self.experiment_audio_root if kind=='audio' else self.video_root()/d.parent.name)
            dst=base/f'session_{new}_{m.group(2)}'
            if dst.exists(): dst=base/f'session_{new}_{m.group(2)}_247'
            try:
                shutil.copytree(d,dst)
                mp=session_meta_path(dst)
                if mp.exists():
                    meta=json.loads(mp.read_text(encoding='utf-8')); meta.update({'session_id':int(new),'merged_from_other_pc':int(m.group(1))})
                    mp.write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
                done.append((dst,kind))
            except Exception as ex:
                if say: say(f'複製失敗 {d.name}：{ex}')
        if lib_src.exists():
            lroot=self._lib_root(); jd=self._lib_json_dir(); jd.mkdir(parents=True,exist_ok=True)
            for jf in lib_src.glob('*.json'):
                try:
                    p=json.loads(jf.read_text(encoding='utf-8')); new=mapping.get(int(p.get('session_id')))
                    if not new: continue
                    names=[x.get('file') for x in _plist(p.get('parts')) if x.get('file')]+list(p.get('audio_files') or [])
                    for n in dict.fromkeys(names):
                        s=src_pkg/'TikLiveMonitor_Video'/str(n); t=lroot/str(n)
                        if s.exists() and not t.exists(): t.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(s,t)
                    p.update({'session_id':int(new),'merged_from_other_pc':int(p.get('session_id'))})
                    if not (jd/jf.name).exists(): (jd/jf.name).write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
                except Exception: pass
            self._lib_invalidate()
        jobs=[]
        if done:
            if say: say('整理檔名…')
            jobs=self._lib_plan(only_dirs=[(str(d),k) for d,k in done])
            self._lib_execute(jobs)
        return done,jobs

    def _external_merge_roster(self, src_pkg):
        """Streamers only the other computer had are added at the end (our names / priority / order win)."""
        try:
            sp=json.loads((Path(src_pkg)/'TikLiveMonitor_Config.json').read_text(encoding='utf-8-sig'))
            theirs=sp.get('streamers',[]) if isinstance(sp,dict) else (sp if isinstance(sp,list) else [])
        except Exception: theirs=[]
        mine=self._streamer_records(); have={str(x['username']).casefold():x for x in mine}; added=[]
        for x in theirs:
            u=str(x.get('username','')).lstrip('@').strip()
            if not u: continue
            cur=have.get(u.casefold())
            if cur is None:
                rec={'username':u,'name':str(x.get('name') or u),'enabled':True,'priority':bool(x.get('priority',False))}
                mine.append(rec); have[u.casefold()]=rec; added.append(u)
            elif str(cur.get('name') or u)==u and str(x.get('name') or u)!=u:
                cur['name']=str(x.get('name'))
        self._write_streamer_config(mine)
        return added

    def _external_merge_run(self, then_start):
        req=self._external_merge_request()
        if not req: return
        src_pkg=Path(str(req.get('source_package') or ''))
        src_db=src_pkg/'TikLiveMonitor_History.sqlite3'
        label=str(req.get('label') or src_pkg)
        if not src_db.exists():
            QMessageBox.warning(self,'合併另一台電腦的資料',f'找不到要合併的資料庫：\n{src_db}\n\n這次先不合併（MERGE_REQUEST.json 保留）。')
            if then_start: QTimer.singleShot(0,self._auto_start_after_merge)
            return
        dlg=QDialog(self); dlg.setWindowTitle('合併另一台電腦的資料'); dlg.setModal(True); dlg.resize(560,180)
        v=QVBoxLayout(dlg); t=QLabel(f'正在把「{label}」的歷史紀錄、錄音、錄影合併進來，請稍候（監控會在完成後才開始）…'); t.setWordWrap(True); v.addWidget(t)
        st=QLabel('準備中…'); st.setWordWrap(True); v.addWidget(st)
        dlg.setWindowFlag(Qt.WindowCloseButtonHint,False)
        res={}
        def say(x): self._ui_call.emit(lambda x=x: st.setText(x))
        def worker():
            try:
                r=merge_external_db(DB_PATH,src_db,progress=say); res.update(r)
                folders,jobs=self._external_merge_media(src_pkg,r['map'],say); res['media']=len(folders)
                res['organized']=sum(1 for j in jobs if not j.get('skip') and j.get('moves'))
            except Exception as ex:
                res['error']=str(ex)+'\n'+traceback.format_exc()[-1500:]
            self._ui_call.emit(finish)
        def finish():
            dlg.accept()
            stamp=datetime.now().strftime('%Y%m%d_%H%M%S')
            if res.get('error'):
                QMessageBox.warning(self,'合併另一台電腦的資料','合併沒有完成（MERGE_REQUEST.json 保留，可重開程式再試）。請把這段訊息給 Claude：\n\n'+res['error'][:1500]+f'\n\n合併前的備份：{res.get("backup","")}')
            else:
                try: res['roster']=self._external_merge_roster(src_pkg)
                except Exception: res['roster']=[]
                rep=[f'合併來源：{label}',f'時間：{stamp}',f'來源場次：{len(res["map"])}',f'  與這邊同一場（已合併、重複的留言／禮物已去除）：{res["matched"]}',
                     f'  只有來源才有（新增）：{res["added"]}',f'搬入資料筆數：'+'、'.join(f'{k} {v:,}' for k,v in res['rows'].items()),
                     f'重新統計的觀眾：{res["users"]:,} 人',f'複製的錄音／錄影：{res.get("media",0)} 場，已整理檔名 {res.get("organized",0)} 場',
                     f'新增主播：{"、".join(res.get("roster") or []) or "（沒有）"}',f'合併前資料庫備份：{res["backup"]}']
                try: (PACKAGE_DIR/f'合併報告_{stamp}.txt').write_text('\n'.join(rep),encoding='utf-8')
                except Exception: pass
                try: Path(req['_path']).rename(PACKAGE_DIR/f'MERGE_REQUEST.done_{stamp}.json')
                except Exception: pass
                self.load_streamer_library()
                try: self._last_live_cache=None; self._bg_refresh_last['sessions']=0
                except Exception: pass
                QMessageBox.information(self,'合併另一台電腦的資料','✔ 合併完成\n\n'+'\n'.join(rep[2:]))
            if then_start: QTimer.singleShot(500,self._auto_start_after_merge)
        threading.Thread(target=worker,daemon=True).start()
        dlg.exec()

    def _cu_state(self):
        app = QApplication.instance(); st = getattr(app, '_tlm_cloud', None) if app is not None else self.__dict__.get('_cu_st')
        if st is None:
            st = {'chk': None, 'dl': None, 'busy': False, 'loop': False, 'cancel': False, 'msg': ''}
            try:
                if app is not None: setattr(app, '_tlm_cloud', st)
                else: self.__dict__['_cu_st'] = st
            except Exception: self.__dict__['_cu_st'] = st
        return st

    def _cu_store(self, **kw):
        p = Path(PACKAGE_ROOT) / '_DB_SSD' / 'cloud_upd.json'
        try: D = json.loads(p.read_text(encoding='utf-8'))
        except Exception: D = {}
        if kw:
            D.update(kw)
            try: p.parent.mkdir(parents=True, exist_ok=True); t = p.with_suffix('.tmp'); t.write_text(json.dumps(D, ensure_ascii=False), encoding='utf-8'); os.replace(str(t), str(p))
            except Exception: pass
        return D

    def _cu_open(self, url, timeout):
        import ssl, urllib.request
        req = urllib.request.Request(url, headers={'User-Agent': f'TikLive-Updater/{APP_VERSION}', 'Accept': 'application/octet-stream, application/json'})
        # V1.1.15 Windows 內建憑證不一定有 GitHub 那串的根憑證（舊 EXE 會 CERTIFICATE_VERIFY_FAILED）→ 再加上 certifi 的憑證清單（httpx 本來就帶），一樣完整驗證
        ctx = ssl.create_default_context()
        try:
            import certifi; ctx.load_verify_locations(cafile=certifi.where())
        except Exception: pass
        return urllib.request.urlopen(req, timeout=timeout, context=ctx)

    def _cu_check(self, manual):
        """背景：讀 update.json → 有沒有新版、要不要換 EXE。有新版只提示（同一版只提示一次；略過的那版不提示）."""
        st = self._cu_state(); err = ''; R = None
        for u in self.CU_URLS:
            try:
                with self._cu_open(u) as r: info = json.loads(r.read().decode('utf-8-sig'))
                if str(info.get('app') or 'TikLive') != 'TikLive' or not info.get('version'): err = f'{u}：不是 TikLive 的 update.json'; continue
                need_shell = False                                              # V1.1.30 使用者 11/19：以後只熱更新、絕對不換殼（EXE）；雲端有新殼也不提示
                if bool(info.get('shell')) and int(info.get('launcher') or 1) > self._cu_launcher():
                    try: self._wd_log(f"☁ 雲端有新的 EXE 外殼（第 {info.get('launcher')} 版），照你的設定不換，只熱更新程式")
                    except Exception: pass
                newer_code = self._version_tuple(info['version']) > self._version_tuple(APP_VERSION)
                R = {'ok': True, 'info': info, 'url': u, 't': time.time(), 'need_shell': need_shell, 'newer_code': newer_code, 'newer': newer_code or need_shell,
                     'cur': APP_VERSION, 'launcher': self._cu_launcher()}
                break
            except Exception as ex: err = f'{type(ex).__name__}: {ex}'[:200]
        if R is None: R = {'ok': False, 'newer': False, 't': time.time(), 'cur': APP_VERSION, 'message': '連不到 GitHub 更新：' + err}
        D = self._cu_store(last_t=time.time(), last_ok=R['ok'])
        R['skipped'] = bool(R.get('newer') and D.get('skip') == (R.get('info') or {}).get('version') and not R.get('need_shell'))
        st['chk'] = R
        if R.get('newer') and not R['skipped']:
            v = R['info']['version']; key = f"{v}/{R['info'].get('launcher')}"
            if manual or D.get('told') != key:
                self._cu_store(told=key)
                msg = f"雲端有新版 V{v}（現在 V{APP_VERSION}）" + ('，這次要換 EXE（會重新開程式）' if R['need_shell'] else '，可以熱更新、不中斷錄影') + '：到「線上更新」或手機網頁按「更新」'
                try: self._wd_log('☁ ' + msg)
                except Exception: pass
                try: self._ui_call.emit(lambda m=msg: (self._tray.showMessage('TikLive Monitor · 有新版', m, QSystemTrayIcon.Information, 10000) if getattr(self, '_tray', None) else None, self.statusBar().showMessage('☁ ' + m, 60000)))
                except Exception: pass
        try: self._ui_call.emit(self._cu_paint)
        except Exception: pass
        if R.get('newer') and not R.get('skipped') and not R.get('need_shell') and self._cu_auto() and not manual:   # V1.4.76 使用者 12/15：完整版也自動套用熱更新（不換 EXE、不中斷錄影）
            try:
                rr = self._cu_update(False)
                self._wd_log(f"☁ 自動熱更新到 V{R['info']['version']}：{rr.get('message', '')}")
            except Exception as ex:
                try: self._wd_log(f'☁ 自動熱更新沒成功：{ex}')
                except Exception: pass
        return R

    def _cu_loop(self):
        st = self._cu_state()
        if st.get('loop'): return
        st['loop'] = True
        def run_():
            try:
                time.sleep(60)
                while not _app_closing():
                    try:
                        if self.cfg('upd.cloud_on'): self._cu_check()
                    except Exception: pass
                    t0 = time.time()
                    while time.time() - t0 < (1800 if self._cu_auto() else 6 * 3600) and not _app_closing(): time.sleep(20)   # V1.4.76 自動套用時每 30 分鐘看一次
            finally: st['loop'] = False
        threading.Thread(target=run_, name='TikLiveCloudUpd', daemon=True).start()

    def _cu_download(self, url, dest, sha, size, label):
        """背景、限速（設定 upd.cloud_kbps，預設 2 MB/s）、先寫 .part、比 SHA-256；可以取消."""
        import hashlib
        st = self._cu_state(); dest = Path(dest); dest.parent.mkdir(parents=True, exist_ok=True); tmp = dest.with_name(dest.name + '.part')
        lim = max(64.0, float(self.cfg('upd.cloud_kbps') or 2048)) * 1024; h = hashlib.sha256(); got = 0; t0 = time.time()
        st['dl'] = {'label': label, 'got': 0, 'size': int(size or 0), 't0': t0, 'spd': 0.0}
        try:
            with self._cu_open(url, timeout=60) as r, open(tmp, 'wb') as f:
                tot = int(r.headers.get('Content-Length') or size or 0); st['dl']['size'] = tot
                while True:
                    if st.get('cancel') or _app_closing(): raise InterruptedError('取消了')
                    b = r.read(256 * 1024)
                    if not b: break
                    f.write(b); h.update(b); got += len(b)
                    el = time.time() - t0; need = got / lim
                    if need > el: time.sleep(need - el)
                    st['dl'].update(got=got, spd=got / max(0.001, time.time() - t0))
            if sha and h.hexdigest().lower() != str(sha).lower(): raise IOError('下載的檔案不完整（SHA-256 對不上），請再按一次更新')
            os.replace(str(tmp), str(dest)); return dest
        except BaseException:
            try: tmp.unlink()
            except Exception: pass
            raise

    def _cu_recording(self):
        """現在正在錄影的直播間（換 EXE 要關程式前列給你看）."""
        out = []
        try:
            for u, r in list((getattr(self, 'video_recorders', None) or {}).items()):
                p = r.get('process') if isinstance(r, dict) else None
                if p is not None and p.poll() is None: out.append({'u': u, 'name': self.streamer_names.get(u, u), 'since': r.get('live_start'), 'sid': r.get('session_id')})
        except Exception: pass
        live = 0
        try: live = sum(1 for u in self.engines if self.engine_status.get(u) == 'LIVE')
        except Exception: pass
        return out, live

    def _cu_update(self, force):
        """按「更新」：沒有要換 EXE → 下載後熱更新；要換 EXE → 有在錄影就先回清單（force＝我堅持）→ 下載 → 換 EXE、重開."""
        st = self._cu_state(); R = st.get('chk')
        if st.get('busy'): return {'ok': False, 'message': '已經在更新了，請稍候'}
        if not R or not R.get('ok') or not R.get('newer'): return {'ok': False, 'message': '沒有新版（先按「檢查更新」）'}
        info = R['info']
        if R['need_shell']:
            if not getattr(sys, 'frozen', False): return {'ok': False, 'message': '這不是 EXE 執行的（原始碼模式），不能換 EXE'}
            rec, live = self._cu_recording()
            if rec and not force:
                return {'ok': False, 'need_confirm': True, 'rec': rec, 'live': live,
                        'message': f"這次要換 EXE，程式會關掉再自動打開（約 1 分鐘）。現在有 {len(rec)} 間正在錄影：" + '、'.join(x['name'] for x in rec[:12]) + ('…' if len(rec) > 12 else '') + '。建議等錄完再更新；堅持現在更新的話，會記下錄到一半的場次，開起來接著錄同一場。'}
        st['busy'] = True; st['cancel'] = False; st['msg'] = '下載中…'
        def run_():
            try:
                if R['need_shell']:
                    if R['newer_code']:                                            # 程式也有新的：放進 UPDATE，新 EXE 開起來時套用
                        self._cu_download(info['zip'], Path(PACKAGE_ROOT) / 'UPDATE' / f"TK_V{info['version']}_Update.zip", info.get('zip_sha256'), info.get('zip_size'), f"程式 V{info['version']}")
                    # V1.1.16 EXE 外殼放 UPDATE\shell_dl（不放 UPDATE 那層：舊 EXE 開機會當成程式更新包；路徑用英文，BAT 比較穩）
                    sz = self._cu_download(info['shell'], Path(PACKAGE_ROOT) / 'UPDATE' / 'shell_dl' / f"TK_Shell_L{info.get('launcher')}.zip", info.get('shell_sha256'), info.get('shell_size'), f"EXE 第 {info.get('launcher')} 版")
                    st['msg'] = '下載好了，準備換 EXE（程式會關掉再自動打開）'; self._wd_log(f"☁ 雲端更新：EXE 第 {info.get('launcher')} 版下載好了（SHA-256 對過），準備換 EXE")
                    self._ui_call.emit(lambda p=str(sz): self._cu_swap_exe(p))
                else:
                    zp = self._cu_download(info['zip'], Path(PACKAGE_ROOT) / '更新包' / '雲端' / f"TK_V{info['version']}_Update.zip", info.get('zip_sha256'), info.get('zip_size'), f"程式 V{info['version']}")
                    pkg = self._upd_parse(zp)
                    st['msg'] = f"下載好了（SHA-256 對過），熱更新到 V{pkg['version']}…"; self._wd_log(f"☁ 雲端更新：V{APP_VERSION} → V{pkg['version']}（熱更新，監控錄影不中斷）")
                    def go_(pkg=pkg):
                        self._upd_pkg = pkg
                        self._web_upd = {'state': 'installing', 'from': APP_VERSION, 'to': pkg['version'], 't': time.time(), 'core': bool(pkg['core_changed'])}
                        QTimer.singleShot(400, self._web_update_go)
                    self._ui_call.emit(go_)
                    st['busy'] = False
            except Exception as ex:
                st['busy'] = False; st['msg'] = f'更新失敗：{ex}'
                try: self._wd_log(f'☁ 雲端更新失敗：{ex}')
                except Exception: pass
            finally:
                st['dl'] = None
                try: self._ui_call.emit(self._cu_paint)
                except Exception: pass
        threading.Thread(target=run_, name='TikLiveCloudDl', daemon=True).start()
        return {'ok': True, 'message': '開始下載（背景、限速），好了會自動更新' + ('；要換 EXE，程式會關掉再自動打開' if R['need_shell'] else '，不中斷錄影')}

    def _cu_bat(self, shell_zip, pid):
        """等 TikLive（pid）關掉 → 解開新 EXE → 換 TikLiveMonitor.exe、_internal → 開起來；換不成就換回舊的照常打開。過程寫進 LOG\\update_log.txt."""
        root = Path(PACKAGE_ROOT); okf = root / 'UPDATE' / 'shell_ok.flag'; bat = root / 'UPDATE' / 'shell_update.bat'; tmp = root / 'UPDATE' / 'shell_new'; logf = root / 'LOG' / 'update_log.txt'; exe = self.CU_EXE
        q = lambda p: str(p).replace('%', '%%')
        s = f"""@echo off
chcp 65001 >nul
title TikLive 換 EXE
set "LOGF={q(logf)}"
echo [%date% %time%] [換 EXE] 換 EXE 的小程式開始了，等 TikLive 關掉 >> "%LOGF%"
echo 等 TikLive 關掉...（這個視窗跑完會自己關，請不要關掉它）
set /a N=0
:wait
set /a N+=1
if %N% GTR 180 goto go
tasklist /FI "PID eq {int(pid)}" /NH 2>nul | find "{int(pid)}" >nul && (timeout /t 1 /nobreak >nul & goto wait)
:go
timeout /t 3 /nobreak >nul
echo [%date% %time%] [換 EXE] 開始（{q(shell_zip)}） >> "%LOGF%"
if exist "{q(tmp)}" rmdir /s /q "{q(tmp)}"
echo 解壓縮新的 EXE...
mkdir "{q(tmp)}" 2>nul
tar -xf "{q(shell_zip)}" -C "{q(tmp)}" 2>>"%LOGF%"
if not exist "{q(tmp)}\\{exe}" powershell -NoProfile -ExecutionPolicy Bypass -Command "Expand-Archive -LiteralPath '{q(shell_zip)}' -DestinationPath '{q(tmp)}' -Force"
echo 換檔案...
if not exist "{q(tmp)}\\{exe}" goto fail
if exist "{q(root)}\\_internal_old" rmdir /s /q "{q(root)}\\_internal_old"
if exist "{q(root)}\\{exe}.old" del /f /q "{q(root)}\\{exe}.old"
if exist "{q(root)}\\_internal" move "{q(root)}\\_internal" "{q(root)}\\_internal_old" >nul
move "{q(root)}\\{exe}" "{q(root)}\\{exe}.old" >nul
if exist "{q(root)}\\{exe}" goto restore
robocopy "{q(tmp)}" "{q(root)}" /E /R:3 /W:2 /NFL /NDL /NJH /NJS /NP >nul
if not exist "{q(root)}\\{exe}" goto restore
if not exist "{q(root)}\\_internal" goto restore
echo [%date% %time%] [換 EXE] 檔案換好了，打開新的 EXE、等它開起來（最多 3 分鐘） >> "%LOGF%"
rmdir /s /q "{q(tmp)}"
if exist "{q(okf)}" del /f /q "{q(okf)}"
start "" /D "{q(root)}" "{q(root)}\\{exe}"
set /a K=0
:chk
timeout /t 3 /nobreak >nul
if exist "{q(okf)}" goto good
set /a K+=1
if %K% GTR 60 goto slow
tasklist /FI "IMAGENAME eq {exe}" /NH 2>nul | find /I "{exe}" >nul && goto chk
echo [%date% %time%] [換 EXE] 新的 EXE 開不起來（自己關掉了），換回舊的 >> "%LOGF%"
goto restore
:good
echo [%date% %time%] [換 EXE] 新的 EXE 開起來了，刪掉舊的 >> "%LOGF%"
del /f /q "{q(okf)}"
if exist "{q(root)}\\_internal_old" rmdir /s /q "{q(root)}\\_internal_old"
if exist "{q(root)}\\{exe}.old" del /f /q "{q(root)}\\{exe}.old"
del /f /q "{q(shell_zip)}" 2>nul
exit /b 0
:slow
echo [%date% %time%] [換 EXE] 新的 EXE 還在跑但 3 分鐘沒回報，先留著舊的備份（_internal_old） >> "%LOGF%"
exit /b 0
:restore
echo [%date% %time%] [換 EXE] 失敗，換回舊的 >> "%LOGF%"
if exist "{q(root)}\\_internal_old" (if exist "{q(root)}\\_internal" rmdir /s /q "{q(root)}\\_internal")
if exist "{q(root)}\\_internal_old" move "{q(root)}\\_internal_old" "{q(root)}\\_internal" >nul
if exist "{q(root)}\\{exe}.old" (if exist "{q(root)}\\{exe}" del /f /q "{q(root)}\\{exe}")
if exist "{q(root)}\\{exe}.old" move "{q(root)}\\{exe}.old" "{q(root)}\\{exe}" >nul
:fail
echo [%date% %time%] [換 EXE] 沒有換成（解壓縮或搬檔失敗），用原本的 EXE 打開 >> "%LOGF%"
if exist "{q(tmp)}" rmdir /s /q "{q(tmp)}"
tasklist /FI "IMAGENAME eq {exe}" /NH 2>nul | find /I "{exe}" >nul && exit /b 1
start "" /D "{q(root)}" "{q(root)}\\{exe}"
exit /b 1
"""
        bat.parent.mkdir(parents=True, exist_ok=True); logf.parent.mkdir(parents=True, exist_ok=True)
        bat.write_text(s, encoding='utf-8'); return bat

    def _cu_swap_exe(self, shell_zip):
        """畫面執行緒：寫 BAT → 記「開起來要恢復監控」＋錄到一半的場次 → 開 BAT（程式關了它還在跑）→ 照「重新啟動」那套關程式."""
        st = self._cu_state()
        try:
            bat = self._cu_bat(shell_zip, os.getpid())
            rec, live = self._cu_recording()
            (Path(PACKAGE_ROOT) / '_DB_SSD').mkdir(parents=True, exist_ok=True)
            (Path(PACKAGE_ROOT) / '_DB_SSD' / 'resume_after_update.json').write_text(json.dumps({'t': time.time(), 'rec': [x['u'] for x in rec], 'live': live, 'why': 'cloud_shell'}, ensure_ascii=False), encoding='utf-8')
            self._wd_log(f"☁ 換 EXE：程式先關掉（正在錄 {len(rec)} 間、直播中 {live} 位，開起來會自動恢復監控、續寫同一場）")
            try: self._resume_handoff_write()
            except Exception: pass
            if os.name == 'nt':
                si = subprocess.STARTUPINFO(); si.dwFlags |= 1; si.wShowWindow = 7          # SW_SHOWMINNOACTIVE：縮小在工作列，看得到在跑
                P0 = getattr(sys, '_tk_popen0', None) or subprocess.Popen                   # 用原本的 Popen（不進控溫工作物件）
                last = None
                for fl in (0x00000010 | 0x00000200 | 0x01000000, 0x00000010 | 0x00000200):  # 新主控台＋新群組（＋脫離工作物件）
                    try: P0(['cmd', '/c', str(bat)], creationflags=fl, startupinfo=si, close_fds=True, cwd=str(Path(PACKAGE_ROOT))); last = None; break
                    except Exception as ex_: last = ex_
                if last is not None: raise last
                self._web_update_log(f'[換 EXE] 開了換 EXE 的小程式：{bat}')
            st['msg'] = '換 EXE 中：程式會關掉再自動打開（約 1 分鐘）'
        except Exception as ex:
            st['busy'] = False; st['msg'] = f'換 EXE 準備失敗（程式沒關）：{ex}'
            self._wd_log(f'☁ 換 EXE 準備失敗（程式照常執行）：{ex}'); return
        threading.Thread(target=lambda: (time.sleep(12), os._exit(0)), daemon=True).start()
        self._really_exit = True
        try: self.close()
        except Exception: os._exit(0)

    def _cu_info(self):
        st = self._cu_state(); R = dict(st.get('chk') or {}); D = self._cu_store()
        info = R.get('info') or {}
        try:                                                                    # V1.4.46 檢查是更新前做的、現在已經是那一版（或更新）→ 不算有新版（使用者：已經更新了還一直跳）
            vn = lambda v: tuple(int(x) for x in re.findall(r'\d+', str(v or ''))[:4])
            if R.get('newer') and info.get('version') and vn(APP_VERSION) >= vn(info.get('version')) and not R.get('need_shell'): R['newer'] = False; R['newer_code'] = False
        except Exception: pass
        rec, live = self._cu_recording()
        return {'ok': True, 'cur': APP_VERSION, 'launcher': self._cu_launcher(), 'on': bool(self.cfg('upd.cloud_on')), 'kbps': int(self.cfg('upd.cloud_kbps') or 2048),
                'chk': {k: R.get(k) for k in ('ok', 'newer', 'need_shell', 'newer_code', 'skipped', 't', 'message', 'url')} if R else None,
                'ver': info.get('version'), 'new_launcher': info.get('launcher'), 'notes': list(info.get('notes') or [])[:30], 'date': info.get('date'),
                'zip_size': info.get('zip_size'), 'shell_size': info.get('shell_size'), 'skip': D.get('skip'), 'last_t': D.get('last_t'),
                'busy': bool(st.get('busy')), 'msg': st.get('msg') or '', 'dl': dict(st.get('dl') or {}) or None, 'rec': rec, 'live': live,
                'frozen': bool(getattr(sys, 'frozen', False))}

    def _cu_set(self, d):
        op = str(d.get('op') or ''); st = self._cu_state()
        if op == 'check':
            if st.get('checking'): return {'ok': True, 'message': '檢查中…'}
            st['checking'] = True
            def run_():
                try: self._cu_check(manual=True)
                finally: st['checking'] = False
            threading.Thread(target=run_, name='TikLiveCloudChk', daemon=True).start()
            return {'ok': True, 'message': '檢查中…（幾秒）'}
        if op == 'update': return self._cu_update(force=bool(d.get('force')))
        if op == 'skip':
            v = str(((st.get('chk') or {}).get('info') or {}).get('version') or '')
            if not v: return {'ok': False, 'message': '沒有可以略過的版本'}
            self._cu_store(skip=v); R = st.get('chk') or {}
            if R and not R.get('need_shell'): R['skipped'] = True
            self._wd_log(f'☁ 略過雲端版本 V{v}'); self._ui_call.emit(self._cu_paint)
            return {'ok': True, 'message': f'這版（V{v}）不再提示；有更新的版本才會再提示'}
        if op == 'unskip': self._cu_store(skip=''); return {'ok': True, 'message': '取消略過'}
        if op == 'cancel': st['cancel'] = True; return {'ok': True, 'message': '取消下載'}
        return {'ok': False, 'message': '不認得'}

    def _cu_paint(self):
        """桌面「線上更新」頁的雲端那一塊（有開那頁才畫）."""
        import html
        try:
            lab = getattr(self, 'cu_label', None)
            if lab is None: return
            I = self._cu_info(); c = I.get('chk') or {}
            if I['busy'] or I['dl']:
                dl = I.get('dl') or {}; p = (dl.get('got', 0) / dl['size'] * 100) if dl.get('size') else 0
                t = f"☁ {I['msg'] or '下載中'}" + (f"　{dl.get('label', '')} {p:.0f}%（{dl.get('spd', 0) / 1048576:.1f} MB/s）" if dl else '')
            elif not c: t = '☁ 雲端更新：還沒檢查（開程式 1 分鐘後會自動檢查，之後每 6 小時）'
            elif not c.get('ok'): t = '☁ ' + (c.get('message') or '連不到 GitHub')
            elif c.get('newer'):
                t = f"☁ <b>雲端有新版 V{I['ver']}</b>（現在 V{I['cur']}）" + ('　⚠ 這次要換 EXE（程式會關掉再自動打開）' if c.get('need_shell') else '　熱更新、不中斷錄影') + (' · 已略過這版' if c.get('skipped') else '')
                if I['notes']: t += '<br>' + '<br>'.join('• ' + html.escape(str(x)) for x in I['notes'][:8])
            else: t = f"☁ 已經是最新（雲端 V{I['ver']}，{datetime.fromtimestamp(c.get('t') or time.time()).strftime('%m-%d %H:%M')} 檢查）"
            if I['msg'] and not I['busy']: t += '<br>' + html.escape(I['msg'])
            lab.setText(t)
            self.cu_btn_up.setEnabled(bool(c.get('newer')) and not I['busy']); self.cu_btn_skip.setEnabled(bool(c.get('newer')) and not c.get('need_shell') and not I['busy'])
        except Exception: pass

    def _cu_desktop_update(self):
        r = self._cu_update(False)
        if r.get('need_confirm'):
            if QMessageBox.question(self, '要換 EXE（會重開程式）', r['message'] + '\n\n確定現在更新？', QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes: return
            r = self._cu_update(True)
        elif r.get('ok') and (self._cu_state().get('chk') or {}).get('need_shell'):
            pass
        self.statusBar().showMessage(('☁ ' if r.get('ok') else '✖ ') + r.get('message', ''), 15000); self._cu_paint()

    def _cu_box(self):
        box = QFrame(); box.setObjectName('hero'); bl = QVBoxLayout(box); bl.setContentsMargins(12, 10, 12, 10); bl.setSpacing(6)
        self.cu_label = QLabel('☁ 雲端更新'); self.cu_label.setWordWrap(True); self.cu_label.setTextFormat(Qt.RichText); bl.addWidget(self.cu_label)
        row = QHBoxLayout()
        b1 = QPushButton('☁ 檢查更新'); b1.clicked.connect(lambda: (self._cu_set({'op': 'check'}), self.statusBar().showMessage('☁ 檢查雲端更新中…', 5000), QTimer.singleShot(6000, self._cu_paint)))
        self.cu_btn_up = QPushButton('更新'); self.cu_btn_up.setObjectName('start'); self.cu_btn_up.clicked.connect(self._cu_desktop_update)
        self.cu_btn_skip = QPushButton('略過這版'); self.cu_btn_skip.clicked.connect(lambda: (self._cu_set({'op': 'skip'}), self._cu_paint()))
        row.addWidget(b1); row.addStretch(); row.addWidget(self.cu_btn_skip); row.addWidget(self.cu_btn_up); bl.addLayout(row)
        t = QTimer(box); t.timeout.connect(self._cu_paint); t.start(2000); QTimer.singleShot(50, self._cu_paint)
        return box
