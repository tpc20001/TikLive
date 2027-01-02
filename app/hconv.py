"""🆘 C 槽快滿的時候，3060、4080 來幫 1060 轉檔（V1.6.63，使用者 12/30；V1.6.70 加 4080，每台最多一次兩部；下面寫 3060 的，4080 一樣）.

使用者：「假設剩餘一百二十 G，就叫三零六零停下它原本 TikLive 這邊其他 AI 判斷的動作，來把轉檔解決，然後讓它可以歸到 R 那邊去。」
為什麼會堆：要重新壓縮的（直播中畫面大小變過）1060 一次只壓一部，一秒不到 1 MB，排隊的 FLV 就一直佔著 C 槽。

怎麼做：轉檔排隊多一條「H」。要重新壓縮的排頭一部，1060 自己那條（X）有空照舊自己壓；X 忙著 → 由 H 這條把 FLV 慢慢傳給 3060、
3060 用顯示卡壓好、拿回來。只有「壓」換地方做：接成一支、量長度、刪 FLV、搬去 R 槽，全部走原本那一套（mw_misc._video_finalize_sync）。
3060 上別的 TikLive AI 要不要停，由效能調度的中央決定（sched.calc 看到「幫 1060 轉檔」在做就叫它們停在原地）。
出事（3060 沒開、斷線、太久）→ 這一部放回排隊最前面，1060 自己壓；FLV 在驗過長度以前不會動。紀錄只寫數字。
"""
import hashlib, json, os, re, shutil, subprocess, sys, threading, time, urllib.request, zipfile
from pathlib import Path

GB = 1024 ** 3
DEF = 120; MORE = 40                                                            # 剩不到 120 GB 開始；多 40 GB 才停（不要在門檻附近一直跳）
REV = 70
LN = (('H', '3060', 1, 'active5', 'cur5'), ('H2', '4080', 1, 'active6', 'cur6'), ('H3', '3060', 2, 'active7', 'cur7'), ('H4', '4080', 2, 'active8', 'cur8'))      # V1.6.70 使用者 01/01 03:40「只要有這種緊急的事件，3060 和 4080 都要直接去處理 1060 的 C 槽問題，幫他轉檔」：兩台都來，每台最多一次兩部
LANE = {x[0]: x for x in LN}; PCS = ('3060', '4080'); MANY = 20                   # C 槽真的低，或堆到 20 部以上 → 每台一次兩部（一部只吃它一點點 CPU、顯示卡）
PILE = 8; REST = 2                                                               # V1.6.66 使用者 01/01「C 槽一直爆滿」：堆到 8 部就叫，清到剩 2 部才停（不等 C 槽快滿）
FFU = 'https://github.com/GyanD/codexffmpeg/releases/download/7.1.1/ffmpeg-7.1.1-essentials_build.zip'      # 新版 FFmpeg 要驅動 610 以上；這一版舊驅動也能用顯示卡壓
FFH = '04861d3339c5ebe38b56c19a15cf2c0cc97f5de4fa8910e4d47e5e6404e4a2d4'
CH = 8 << 20; UP = 25e6; DOWN = 25e6                                            # 自動搬檔要慢（共用規則 3）：最快 25 MB/s
KEEP = 15 * GB                                                                  # 拿回來以後 C 槽至少還要剩這麼多，不然不收


class Again(Exception): pass                                                    # 這一部放回去，1060 自己壓


def G(win): return sys.modules[type(win.__dict__.get('_w') or win).__module__].__dict__


def _st(g):
    i = g['QApplication'].instance()                                             # 掛在這裡：熱更新前後看到的是同一份
    d = getattr(i, '_tlm_hconv', None) if i is not None else None
    if d is None:
        d = {'on': False, 'why': '', 'bad': {}, 'n': 0, 'gb': 0.0}
        try: setattr(i, '_tlm_hconv', d)
        except Exception: pass
    if d.get('rev') != REV: d.update(rev=REV, bad={}, own={}, pc={})      # V1.6.69 換了新做法：以前失敗的不算數（這份記憶會跟著熱更新留下來 → 修好了還是一直等那一部，3060 就不動）
    return d


# ---------- 1060：要不要叫 3060 來 ----------
def _p(g): return Path(g['PACKAGE_ROOT']) / '_DB_SSD' / 'hconv.json'


def limit(win):
    """剩幾 GB 開始（0＝不用 3060 幫忙）."""
    try: return max(0, min(500, int(json.loads(_p(G(win)).read_text(encoding='utf-8')).get('gb', DEF))))
    except Exception: return DEF


def setgb(win, v):
    try: v = int(float(v))
    except Exception: return {'ok': False, 'message': '要填數字'}
    if v and not 70 <= v <= 500: return {'ok': False, 'message': '70～500 GB，或 0＝關掉'}
    p = _p(G(win)); p.parent.mkdir(parents=True, exist_ok=True); t = p.with_suffix('.tmp'); t.write_text(json.dumps({'gb': v}), encoding='utf-8'); os.replace(t, p)
    win._wd_log(f'🆘 幫手轉檔：改成 C 槽剩不到 {v} GB 開始' if v else '🆘 幫手轉檔：關掉了')
    threading.Thread(target=check, args=(win,), name='TikLiveHconvChk', daemon=True).start()
    return {'ok': True, 'message': f'C 槽剩不到 {v} GB，就叫 3060、4080 來幫忙轉檔' if v else '關掉了：1060 自己慢慢轉'}


def hp(win, nm):
    """那一台幫手的代理人（3060＝主視窗自己、4080＝第二台）；沒設定回 None."""
    if nm == '3060': return win
    H2 = G(win)['_side_module']('hlp2'); return H2.P(win) if H2.on(win) else None


def _pc(s, nm): return s.setdefault('pc', {}).setdefault(nm, {'on': False, 'why': '', 'miss': 0, 'cool': 0.0, 'n2': 1})
def step(g, sl): return str((_st(g).get('steps') or {}).get(sl) or '')
def lname(sl): return LANE[sl][1] if sl in LANE else ''


def _ask(win, s, nm):
    """這台現在能不能幫忙 → (能不能, 原因)."""
    g = G(win); P = _pc(s, nm); h = hp(win, nm)
    if h is None: return False, f'{nm} 沒設定或關著'
    w = g['_side_module']('sched').off(h, 'conv')
    if w: return False, w
    if nm != '3060' and (h.save() or h.far()): return False, f'{nm} 不在家裡的網路'       # 在公司、手機熱點：不傳檔
    i = h._hlp_ping(); P['miss'] = 0 if i else int(P.get('miss') or 0) + 1
    if not i: return (True, f'{nm} 在幫忙') if P.get('on') and P['miss'] < 3 else (False, f'{nm} 沒開或連不到')      # 一次沒回應不算
    if not i.get('hconv'): return False, f'{nm} 還沒更新到這一版'
    P['n2'] = int(i.get('hconv') or 1); return True, f'{nm} 在幫忙'


def info(win):
    s = _st(G(win)); return {'bn': str(((win.__dict__.get('_hlp_pc') or (0, None))[1] or {}).get('gbn') or ''), 'gb': limit(win), 'on': bool(s.get('on')), 'why': s.get('why') or '', 'n': s.get('n') or 0, 'done': round(s.get('gb') or 0, 1), 'left': s.get('left') or 0, 'step': '、'.join(f'{lname(k)} {v}' for k, v in sorted((s.get('steps') or {}).items()) if v)}


def tick(win):
    """_anom_tick 每分鐘（畫面執行緒）：只開一條背景線去看."""
    s = _st(G(win))
    if win._hlp_role():
        if time.time() - float(s.get('ept') or 0) > 3600: s['ept'] = time.time(); threading.Thread(target=enc, args=(win, True), name='TikLiveHconvEnc', daemon=True).start()      # V1.6.66 先準備好：顯示卡壓不了就抓備用的 FFmpeg
        return
    if s.get('chk') and time.time() - s['chk'] < 300: return
    s['chk'] = time.time(); threading.Thread(target=check, args=(win,), name='TikLiveHconvChk', daemon=True).start()


def check(win):
    g = G(win); s = _st(g)
    try:
        if win._hlp_role(): return
        for x in LN: g['_MQ_KEYS'].setdefault(x[0], x[3:])
        q = g['_merge_queue'](); lim = limit(win); on = False; why = ''; low = False
        free = float(win._ssd_free() or 0) if win._ssd_root() else 0.0
        L = [f for f in list(q.get('waiting') or []) if g['_merge_class'](f) == 'X']; s['left'] = len(L)
        if not lim: why = '關著'
        elif free <= 0: why = '沒有用 C 槽暫存'
        elif not L and not any(q.get(x[3]) for x in LN): why = '沒有要重新壓縮的在排隊'
        elif not (free < (lim + (MORE if s.get('on') else 0)) * GB or len(L) >= PILE or s.get('on') and len(L) > REST): why = 'C 槽還夠，也沒有堆著'
        else:
            R = {nm: _ask(win, s, nm) for nm in PCS}
            for nm in PCS: _pc(s, nm).update(on=R[nm][0], why=R[nm][1])
            on = any(r[0] for r in R.values()); why = '；'.join(r[1] for r in R.values())
        low = bool(lim and 0 < free < (lim + (MORE if s.get('low') else 0)) * GB); s['low'] = low; s['two'] = low or len(L) >= MANY
        for nm in PCS:
            if not on: _pc(s, nm).update(on=False)
        s['t'] = time.time(); was = bool(s.get('on')); s['on'] = on
        if on != was or free > 0 and lim and free < lim * GB and why != s.get('why') and time.time() - float(s.get('lt') or 0) > 600:
            s['lt'] = time.time(); win._wd_log(f"🆘 C 槽剩 {free / GB:.0f} GB，要重新壓縮的還有 {len(L)} 部：" + ((f'叫幫手來轉檔（{why}）' + ('，先停 TikLive 的 AI 判斷' if low else '，它們的 AI 照跑')) if on else f'不用幫忙了（{why}）' if was else f'想叫幫手，但是{why}'))
        s['why'] = why
    except Exception as ex: s['on'] = False; s['why'] = f'{type(ex).__name__}'
    finally: s['chk'] = 0


def lanes(g):
    """轉檔排隊每條等待的線每半秒都會問：現在可以走哪幾條幫手的線（只看記憶體，不連線、不碰硬碟）."""
    s = _st(g); now = time.time()
    if not s.get('on') or now - float(s.get('t') or 0) > 240: return []
    if getattr(g['QApplication'].instance(), '_tlm_prep_rs', False) or g['_app_closing'](): return []
    o = []
    for sl, nm, k, ac, cu in LN:
        P = _pc(s, nm)
        if not P.get('on') or now < float(P.get('cool') or 0) or k > 1 and not (s.get('two') and int(P.get('n2') or 1) > 1): continue
        g['_MQ_KEYS'].setdefault(sl, (ac, cu)); o.append(sl)
    return o


def ready(g): return bool(lanes(g))


def own(g, f):
    """這一部幫手做不成兩次：1060 自己壓（別部照樣給幫手，不用一起等）."""
    return str(f) in (_st(g).get('own') or {})


# ---------- 1060：這一部交給 3060 ----------
def _slow(win, n, t0, top):
    """照上限慢慢傳；1060 忙就再慢（監看、錄影先）."""
    w = n / top - (time.time() - t0)                                            # 同時只有一部在傳（_net），全部加起來不會超過上限
    if w > 0: time.sleep(min(3.0, w))
    try:
        if win._busy_guard(ignore_c=True)[0]: time.sleep(2)
    except Exception: pass


class _net:
    """幾部一起轉，傳檔還是一次一部：區網留給監看、錄影."""
    def __init__(self, s, tick): self.k = s.setdefault('net', threading.Lock()); self.f = tick
    def __enter__(self):
        while not self.k.acquire(timeout=2): self.f()
    def __exit__(self, *a): self.k.release()


def _dl(win, h_, jid, dst, size, stop):
    part = dst.with_suffix('.get'); pw = str(h_._hlp_cfg().get('pw') or ''); er = None
    for k in range(6):
        stop(); off = part.stat().st_size if part.exists() else 0
        if off > size: part.unlink(); off = 0
        if off == size: break
        h = {'X-Pw': pw, 'Range': f'bytes={off}-'}
        if pw: h['X-TLM-PW'] = pw
        try:
            rq = urllib.request.Request(h_._hlp_base() + '/api/pc/helper/oldfile?id=' + jid, headers=h)
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(rq, timeout=60) as r, open(part, 'ab') as f:
                if off and r.status != 206: f.truncate(0)
                t0 = time.time(); n = 0
                while True:
                    b = r.read(4 << 20)
                    if not b: break
                    f.write(b); n += len(b); stop(); _slow(win, n, t0, DOWN)
        except (Again, RuntimeError): raise
        except Exception as ex: er = ex; time.sleep(5)
    if not part.exists() or part.stat().st_size != size: raise Again(f'拿回來斷了（{type(er).__name__ if er else "大小不對"}）')
    os.replace(part, dst)


def remote(win, folder, f, st, piece, tw, th, prog, ff):
    """把一個 FLV 交給 3060 壓成 MP4（跟 1060 自己壓的大小、參數一樣），放在 piece. 不行就丟 Again；使用者取消丟 RuntimeError."""
    g = G(win); s = _st(g); sl = g['_mq_slot'](folder); nm = lname(sl) or '3060'; h_ = hp(win, nm); S_ = g['_side_module']('sched'); f = Path(f); piece = Path(piece); size = f.stat().st_size; want = float(g['flv_duration'](st) or 0); aud = 1 if st.get('has_audio') else 0
    jid = win._hlp_fjid(f'conv{tw}x{th}a{aud}', f, size); t0 = time.time(); beat = [0.0]
    def stop():
        if win._flv_cancelled(folder): raise RuntimeError('已取消')
        if g['_app_closing']() or getattr(g['QApplication'].instance(), '_tlm_prep_rs', False): raise Again('要重開了')
    def say(step, pct=None):
        s.setdefault('steps', {})[sl] = step
        if time.time() - beat[0] >= 2:                                          # 進度照 FFmpeg 的寫法，畫面本來就讀得懂；也讓別人看得出這個資料夾有人在做
            beat[0] = time.time()
            try: Path(prog).write_text(f'out_time_us={int(max(0.0, pct or 0) / 100 * want * 1e6)}\n', encoding='ascii')
            except Exception: pass
    def bye():
        try: h_._hlp_http('helper/oldget', data={'op': 'free', 'id': jid}, timeout=15)
        except Exception: pass
    done = False
    try:
        if h_ is None: raise Again(f'{nm} 關掉了')
        rs = s.setdefault('rsv', {}); rs[sl] = size * 2.2                       # 幾部一起拿回來：每一部要的空間都先算進去
        if win._ssd_free() < sum(list(rs.values())) + KEEP: raise Again('C 槽放不下拿回來的檔')
        r = h_._hlp_http(f'helper/stt?id={jid}', timeout=20)                   # 上次做到一半（程式重開過）：好了就直接拿
        if r.get('st') not in ('run', 'wait', 'done'):
            off = 0; sent = 0; miss = 0
            with _net(s, lambda: (stop(), say('等著傳', 0))), open(f, 'rb') as fh:
                tu = time.time()
                while off < size:
                    stop()
                    w = S_.off(h_, 'conv')
                    if w: raise Again(w)
                    fh.seek(off); b = fh.read(CH)
                    try: r = h_._hlp_http(f'helper/up?id={jid}&off={off}&size={size}', raw=b, timeout=120); miss = 0
                    except Exception:
                        miss += 1
                        if miss >= 5: raise
                        time.sleep(4); continue
                    if not r.get('ok'): raise Again(str(r.get('message') or f'{nm} 不收')[:80])
                    n = int(r['got']) if r.get('got') is not None else off + len(b); sent += max(0, min(len(b), n - off)); off = n
                    say(f'收檔 {off * 100 / size:.0f}%', 0); _slow(win, sent, tu, UP)
            r = h_._hlp_http('helper/start', data={'id': jid, 'size': size, 'kind': 'conv', 'label': f'幫 1060 轉檔 {size / 1e9:.1f} GB', 'tw': tw, 'th': th, 'aud': aud, 'dur': round(want), 'br': fit(size, want, st), 'mild': 0 if s.get('low') else 1}, timeout=60)
            if not r.get('ok'): raise Again(str(r.get('message') or f'{nm} 沒有開始')[:80])
        t1 = tp = time.time(); lp = None; pz = 0.0; miss = 0
        while True:
            stop(); time.sleep(4)
            try: r = h_._hlp_http(f'helper/stt?id={jid}', timeout=20); miss = 0
            except Exception:
                miss += 1
                if miss >= 15: raise Again(f'{nm} 不見了')
                continue
            z = r.get('st')
            if z == 'done': break
            if z not in ('run', 'wait'): raise Again(str(r.get('message') or f'{nm} 沒做成')[:80])
            if r.get('pz') or z == 'wait': pz += 4; tp = time.time()             # 停在原地等（你在用顯示卡、別的先）：不算卡住，等太久就拿回來自己壓
            if pz > 1800: raise Again(f'{nm} 讓給別人用超過半小時')
            if r.get('pct') != lp: lp = r.get('pct'); tp = time.time()
            if time.time() - tp > 1200: raise Again('20 分鐘沒有進度')
            say('停著等' if r.get('pz') else f'在壓 {float(lp or 0):.0f}%', float(lp or 0))
        t2 = time.time(); n = int(r.get('size') or 0)
        if n <= 0: raise Again(f'{nm} 說好了，但沒有檔')
        with _net(s, lambda: (stop(), say('等著拿回來', 99))): say('拿回來', 99); _dl(win, h_, jid, piece, n, lambda: (stop(), say('拿回來', 99)))
        got = float(g['ffmpeg_info'](ff, piece)[3] or 0)
        if want >= 20 and got < want * 0.95: raise Again(f'長度不對（{got:.0f}／{want:.0f} 秒）')
        done = True; s['n'] = int(s.get('n') or 0) + 1; s['gb'] = float(s.get('gb') or 0) + size / 1e9; s['bad'].pop(str(folder), None); t3 = time.time()
        win._wd_log(f'🆘 {nm} 幫忙轉好 1 段：{size / 1e9:.1f} GB → {n / 1e9:.1f} GB；傳過去 {(t1 - t0) / 60:.1f}、壓 {(t2 - t1) / 60:.1f}、拿回來 {(t3 - t2) / 60:.1f} 分鐘（{size / 1e6 / max(1, t3 - t0):.1f} MB/s）')
    except RuntimeError as ex:
        if str(ex) == '已取消': raise
        _fail(win, folder, ex, nm); raise Again(str(ex)[:80])
    except Exception as ex:
        if str(ex) != '要重開了': _fail(win, folder, ex, nm)
        raise Again(str(ex)[:80])
    finally:
        s.setdefault('steps', {}).pop(sl, None); s.setdefault('rsv', {}).pop(sl, None)
        if done: bye()
        else:
            for x in (piece, piece.with_suffix('.get')):
                try: x.unlink()
                except OSError: pass
            if not g['_app_closing']() and not getattr(g['QApplication'].instance(), '_tlm_prep_rs', False):      # 重開的不放掉：開起來接著拿
                try: h_._hlp_http('helper/cancel', data={'id': jid}, timeout=10)
                except Exception: pass
                bye()


def _fail(win, folder, ex, nm='3060'):
    s = _st(G(win)); k = str(folder); n = s['bad'][k] = int(s['bad'].get(k) or 0) + 1; _pc(s, nm)['cool'] = time.time() + 300
    if len(s.get('own') or {}) > 200: s['own'].pop(next(iter(s['own'])))
    if len(s['bad']) > 200: s['bad'].pop(next(iter(s['bad'])))
    if n >= 2: s.setdefault('own', {})[k] = time.time()
    try: t = win._hlp_err_text(ex)
    except Exception: t = str(ex)[:80]
    win._wd_log(f"🆘 {nm} 幫忙轉檔沒成功（{re.sub(r'[A-Za-z]:[^ ]*', '…', t)[:90]}）：原檔都在，" + ('這一部 1060 自己壓' if n >= 2 else '放回排隊最前面，等一下再找幫手'))


# ---------- 3060：收到一支 FLV，用顯示卡壓 ----------
def can(win):
    try: return 2 if win._hlp_role() and win._experiment_ffmpeg() else 0          # V1.6.70 一次可以兩部
    except Exception: return 0


def h_start(win, jid, size, label, d):
    g = G(win); S_ = g['_side_module']('sched'); J = win.__dict__.setdefault('_hlp_j', {}); x = J.get(jid) or {}; p = win._hlp_jdir() / f'{jid}.part'
    if not can(win): return {'ok': False, 'message': '這台不能幫忙轉檔'}
    if x.get('st') in ('wait', 'run') and not x.get('cancel'): return {'ok': True, 'same': 1}
    if not p.exists() or p.stat().st_size != int(size): return {'ok': False, 'message': '檔案還沒傳完'}
    try: tw, th, aud, dur = int(d.get('tw') or 0), int(d.get('th') or 0), int(d.get('aud') or 0), float(d.get('dur') or 0)
    except Exception: return {'ok': False, 'message': '數字不對'}
    if not (0 <= tw <= 4096 and 0 <= th <= 4096) or tw % 2 or th % 2: return {'ok': False, 'message': '畫面大小不對'}
    try: br = max(0, min(20000, int(d.get('br') or 0)))
    except Exception: br = 0
    src = S_.mv(win, p, jid, '.flv')
    J[jid] = x = {'st': 'wait', 'pct': 0, 't': time.time(), 'ask': time.time(), 'cancel': False, 'kind': 'conv', 'gb': round(int(size) / 1e9, 2), 'dur': dur, 'label': str(label or '')[:80], 'step': '排隊', 'mild': 1 if d.get('mild') else 0}
    threading.Thread(target=h_run, args=(win, jid, x, src, tw, th, aud, br), name='TikLiveHelperConv', daemon=True).start(); return {'ok': True}


def _try(ff):
    try: return subprocess.run([str(ff), '-hide_banner', '-loglevel', 'error', '-nostdin', '-f', 'lavfi', '-i', 'color=c=black:s=640x360:d=0.3', '-c:v', 'h264_nvenc', '-f', 'null', '-'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=40, **({'creationflags': 0x08000000} if os.name == 'nt' else {})).returncode == 0
    except Exception: return False


def enc(win, get=False):
    """V1.6.66 這台要怎麼壓 → (FFmpeg, 'gpu'／'alt'／'cpu'). 12/28 晚上起 3060 的顯示卡壓縮一直不行（接過舊卡、換了舊驅動，新的 FFmpeg 不認）→ 每一部都失敗、C 槽就一直堆.
    平常那份不行 → 用 ffmpeg_gpu 那份舊版；沒有 → 背景抓一份（官方的、比對過檢查碼）；還沒好以前先用 CPU 壓. 結果記 1 小時."""
    s = _st(G(win)); c = s.get('enc'); ff = win._experiment_ffmpeg()
    if c and time.time() - c[2] < 3600 and not get and Path(c[0]).exists(): return c[0], c[1]
    if not ff: return ff, 'cpu'
    r = (str(ff), 'gpu') if _try(ff) else None
    if not r:
        a = win._ff_gpu()
        if a and _try(a): r = (str(a), 'alt')
        elif not a:
            if get and _get(win):
                win.__dict__.pop('_ffg_c', None); a = win._ff_gpu()
                if a and _try(a): r = (str(a), 'alt')
            elif not get and not s.get('getting') and time.time() - float(s.get('ept') or 0) > 600: s['ept'] = time.time(); threading.Thread(target=enc, args=(win, True), name='TikLiveHconvEnc', daemon=True).start()
    r = r or (str(ff), 'cpu')
    if not c or c[1] != r[1]: win._wd_log('🆘 這台幫 1060 轉檔：' + {'gpu': '用顯示卡壓', 'alt': '用顯示卡壓（舊版 FFmpeg，這台的驅動認不得新版）', 'cpu': '顯示卡壓不了，先用 CPU 壓'}[r[1]])
    s['enc'] = (r[0], r[1], time.time()); return r


def _get(win):
    """抓舊版 FFmpeg（約 90 MB）放到 ffmpeg_gpu 資料夾. 檢查碼不對就丟掉；只拿 ffmpeg.exe 那一個檔."""
    s = _st(G(win)); D = Path(G(win)['PACKAGE_ROOT']) / 'ffmpeg_gpu'; z = D / 'get.tmp'; o = D / 'bin' / 'ffmpeg.exe'
    if s.get('getting') or os.name != 'nt' and not s.get('test'): return False
    s['getting'] = 1
    try:
        (D / 'bin').mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(str(D)).free < 5 * GB: raise RuntimeError('放程式的硬碟快滿了')
        h = hashlib.sha256(); n = 0
        with urllib.request.urlopen(urllib.request.Request(FFU, headers={'User-Agent': 'TikLive'}), timeout=60) as r, open(z, 'wb') as f:
            while True:
                b = r.read(1 << 20)
                if not b: break
                f.write(b); h.update(b); n += len(b)
                if n > 200e6: raise RuntimeError('檔案太大')
        if h.hexdigest() != FFH: raise RuntimeError('檢查碼不對，不用這個檔')
        with zipfile.ZipFile(z) as Z:
            m = next(x for x in Z.namelist() if x.endswith('/bin/ffmpeg.exe')); t = o.with_suffix('.tmp')
            with Z.open(m) as a, open(t, 'wb') as f: shutil.copyfileobj(a, f, 1 << 20)
            os.replace(t, o)
        win._wd_log('🆘 舊版 FFmpeg 裝好了（檢查碼比對過）'); return True
    except Exception as ex: win._wd_log(f"🆘 舊版 FFmpeg 沒抓到（{type(ex).__name__} {re.sub(r'https?:[^ ]*|[A-Za-z]:[^ ]*', '…', str(ex))[:60]}）：先用 CPU 壓，1 小時後再試"); return False
    finally:
        s['getting'] = 0
        try: z.unlink()
        except OSError: pass


def fit(size, dur, st=None):
    """V1.6.72 重新壓縮的畫面要用多少 kbps → 出來接近原檔大小（使用者 01/02：接近原檔，不能比原檔小）. 0＝算不出來，照舊的固定畫質.
    原本固定畫質 cq 23，原檔一秒才 1 Mb 左右，出來變 2.3～3.3 倍大. 原檔總量 ×1.15 全給畫面，聲音另外加."""
    try:
        size = float(size); dur = float(dur)
        if size < 1e6 or dur < 20: return 0
        k = 1.15
        for v in (st or {}).get('vh') or []:
            d = bytes(v.get('data') or b'')[:5]
            if d and ((d[0] & 0x80 and d[1:5] in (b'hvc1', b'av01', b'vp09')) or (not d[0] & 0x80 and d[0] & 15 == 12)): k = 1.7; break      # 原檔是比較省的格式：同樣畫質要多一點
        return int(max(300, min(20000, size * 8 / dur / 1000 * k)))
    except Exception: return 0


def vbr(v, br):
    """把固定畫質的參數換成指定大小的."""
    if not br: return list(v)
    o = []; i = 0
    while i < len(v):
        if v[i] in ('-cq', '-crf', '-b:v', '-global_quality', '-qp_i', '-qp_p'): i += 2; continue
        if v[i] == '-rc': o += ['-rc', 'vbr_peak' if 'h264_amf' in v else v[i + 1]]; i += 2; continue
        o.append(v[i]); i += 1
    return o + ['-b:v', f'{br}k', '-maxrate', f'{br * 3}k', '-bufsize', f'{br * 6}k']


def small(src, out, br):
    """壓出來比原檔還小 → 要用原本的固定畫質重壓一次."""
    try: return bool(br) and Path(out).stat().st_size < float(src) * 0.995
    except OSError: return False


def plans(win):
    ff, m = enc(win); n = max(2, (os.cpu_count() or 4) // 2)
    return ([(ff, False, False, 0), (ff, True, False, 0), (ff, False, True, 0)] if m != 'cpu' else []) + [(ff, False, True, n)]


def cmdline(ff, src, dst, tw, th, aud, old=False, nohw=False, cpu=0, br=0):
    """跟 1060 自己壓的那一份一樣（mw_misc 的 encode），只差 3060 解碼多給一條線."""
    vf = f'scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2,setsar=1' if tw and th else 'setsar=1'
    c = [str(ff), '-y', '-hide_banner', '-loglevel', 'error', '-nostdin', '-fflags', '+genpts+discardcorrupt', '-err_detect', 'ignore_err'] + ([] if nohw else ['-hwaccel', 'cuda']) + ['-threads', '4', '-i', str(src)]
    c += ['-map', '0:v:0', '-map', '0:a:0'] if aud else ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-map', '0:v:0', '-map', '1:a:0', '-shortest']
    v = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-threads', str(cpu)] if cpu else ['-c:v', 'h264_nvenc', '-preset', 'fast' if old else 'p4', '-rc', 'vbr', '-cq', '23', '-b:v', '0']
    return c + ['-vf', vf] + vbr(v, br) + ['-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-ac', '2', '-progress', 'pipe:1', '-nostats', '-f', 'mp4', str(dst)]


def _susp(p, on):
    if os.name == 'nt':
        import ctypes
        nt = ctypes.windll.ntdll; (nt.NtSuspendProcess if on else nt.NtResumeProcess)(ctypes.c_void_p(int(p._handle)))
    else:
        import signal
        p.send_signal(signal.SIGSTOP if on else signal.SIGCONT)


def _guard(win, x, p, c):
    """壓的時候看著：調度叫停就整個停在原地、你在玩遊戲超過 20 秒就整個放掉（顯示記憶體還你，之後重壓）、超過它那一份就走走停停、15 分鐘沒動就不要了."""
    g = G(win); S_ = g['_side_module']('sched'); lp = None; lt = time.time()
    while p.poll() is None and not c.get('end'):
        try:
            if x.get('cancel') or g['_app_closing'](): p.kill(); return
            if S_.job_hold(win, x):
                yo = ys = time.time(); _susp(p, True)
                try:
                    while S_.job_hold(win, x) and not x.get('cancel') and not g['_app_closing']():
                        time.sleep(1)
                        if not S_.you(win): yo = time.time()
                        elif time.time() - yo >= 20: c['redo'] = 1; p.kill(); return
                finally:
                    c['sus'] = c.get('sus', 0) + time.time() - ys
                    try: _susp(p, False)
                    except Exception: pass
                lt = time.time(); continue
            if x.get('pct') != lp: lp = x.get('pct'); lt = time.time()
            elif time.time() - lt > 900: x['why'] = '15 分鐘沒有進度'; x['cancel'] = True; continue
            ov = S_.over(win, x, p.pid)
            if ov > 0:
                _susp(p, True)
                try: time.sleep(min(0.9, 0.2 + ov))
                finally: _susp(p, False)
        except Exception: pass
        time.sleep(1)


class _two:
    """V1.6.70 一台最多同時壓兩部；都在忙就排隊等."""
    def __init__(self, win, x, g): self.L = [win.__dict__.setdefault(k, threading.Lock()) for k in ('_hlp_cvl', '_hlp_cvl2')]; self.x = x; self.g = g; self.k = None
    def __enter__(self):
        while self.k is None:
            self.k = next((k for k in self.L if k.acquire(False)), None)
            if self.k is None:
                if self.x.get('cancel') or self.g['_app_closing'](): raise RuntimeError(self.x.get('why') or '取消了')
                time.sleep(1)
    def __exit__(self, *a): self.k.release()


def h_run(win, jid, x, src, tw, th, aud, br=0):
    import collections
    g = G(win); S_ = g['_side_module']('sched'); lk = _two(win, x, g); D = win._hlp_jdir() / 'old'; tmp = D / f'{jid}.tmp.mp4'; out = D / f'{jid}.mp4'; es = None
    try:
        with lk:                                                                # 一次一支；不跟看影片的 AI 搶位子（它們由調度叫停）
            while S_.job_hold(win, x) and not x.get('cancel') and not g['_app_closing'](): time.sleep(1)
            if x.get('cancel') or g['_app_closing'](): raise RuntimeError(x.get('why') or '取消了')
            D.mkdir(parents=True, exist_ok=True)
            if shutil.disk_usage(str(D)).free < src.stat().st_size * 1.2 + 20 * GB: raise RuntimeError('幫手的暫存硬碟快滿了')
            x['st'] = 'run'; x['t1'] = time.time()
            if os.name == 'nt':
                try: import ctypes; es = ctypes.windll.kernel32; es.SetThreadExecutionState(0x80000001)      # 壓的時候不要睡著
                except Exception: es = None
            ok = False; T = plans(win); i = 0; E = collections.deque(maxlen=3)
            while i < len(T) and not ok:
                x['pct'] = 0; nm = '用 CPU 壓' if T[i][3] else '用顯示卡壓'; x['step'] = nm; E.clear(); c = {}
                p = subprocess.Popen(cmdline(T[i][0], src, tmp, tw, th, aud, *T[i][1:], br), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **g['_no_window_kwargs'](low_priority=True)); x['ctx'] = {'proc': p}
                try:
                    S_.box(win, p); threading.Thread(target=lambda: [E.append(z) for z in p.stderr], name='TikLiveConvErr', daemon=True).start()
                    threading.Thread(target=_guard, args=(win, x, p, c), name='TikLiveConvCap', daemon=True).start()
                    for l in p.stdout:
                        m = re.match(rb'out_time_(?:us|ms)=(\d+)', l)
                        if m and x.get('dur'): x['pct'] = round(min(99.0, int(m.group(1)) / 1e4 / x['dur']), 1); x['step'] = nm if not x.get('pz') else x['step']
                    ok = p.wait() == 0 and tmp.exists() and tmp.stat().st_size > 0
                finally:
                    c['end'] = 1
                    if p.poll() is None: p.kill()
                if x.get('cancel') or g['_app_closing'](): raise RuntimeError(x.get('why') or '取消了')
                if c.get('redo'):                                               # 你在玩遊戲：等你用完，這支重壓
                    ok = False
                    while S_.job_hold(win, x) and not x.get('cancel') and not g['_app_closing'](): time.sleep(1)
                    if x.get('cancel'): raise RuntimeError(x.get('why') or '取消了')
                    continue
                if ok and small(src.stat().st_size, tmp, br): br = 0; ok = False; continue      # V1.6.72 比原檔小：固定畫質重壓一次
                i += 1
            if not ok: z = (E[-1] if E else b'').decode('utf-8', 'replace'); raise RuntimeError('壓不了：' + re.sub(r"[A-Za-z]:[\\/]\S*|/\S+", '', z).strip()[:60])
            os.replace(tmp, out); x['size'] = out.stat().st_size; x['pct'] = 100; x['step'] = '壓好了，等 1060 來拿'; x['st'] = 'done'
            try: g['_side_module']('gpubench').start(win, src, tw, th)      # V1.6.68 🧪 原檔順便拿來比快慢
            except Exception: pass
    except Exception as ex: x['st'] = 'err'; x['msg'] = str(x.get('why') or ex)[:120]
    finally:
        x['end'] = time.time(); x.pop('pz', None); x.pop('ctx', None); win._hlp_joblog(x)
        for f in (src, tmp):
            try: Path(f).unlink()
            except OSError: pass
        if es is not None:
            try: es.SetThreadExecutionState(0x80000000)
            except Exception: pass
