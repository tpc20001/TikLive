# V1.6.70 使用者 01/01 03:40：緊急的時候 3060、4080 都來幫 1060 轉檔（真的 FLV、真的 FFmpeg；一台最多兩部、傳檔一次一部）
SRC = open('/home/claude/hx2/t_v164.py', encoding='utf-8').read(); exec(SRC[:SRC.index('# 1 什麼時候開始')])
import types
CT = {'http': 0, 'mx': 0, 'run': {'3060': 0, '4080': 0}, 'rmx': {'3060': 0, '4080': 0}, 'home': True, 'v': 2}
HL = {}; SV = {}
def mk(nm):
    class WW(app.MainWindow): __module__ = 'app'
    b = object.__new__(WW); jd = T / ('j' + nm); b._hlp_role = lambda: True; b._hlp_nm = lambda: nm; b._experiment_ffmpeg = lambda: FF; b._hlp_jdir = lambda: jd; b._wd_log = LG.append; b._hlp_joblog = lambda x: LG.append((nm, x['st'], x.get('msg')))
    class HH(_real_http_server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            f = SM('oldrun').h_file(b, re.search(r'id=(\w+)', self.path)[1]); z = f.read_bytes(); self.send_response(200); self.send_header('Content-Length', str(len(z))); self.end_headers(); self.wfile.write(z)
    sv = _real_http_server.ThreadingHTTPServer(('127.0.0.1', 0), HH); threading.Thread(target=sv.serve_forever, daemon=True).start(); HL[nm] = b; SV[nm] = sv.server_port
for nm in ('3060', '4080'): mk(nm)
HC.plans = lambda w: [(FF, False, True, 1)]; cl0 = HC.cmdline
def cl(ff, *a, **k):                                                            # 慢一點，看得出同時幾部
    c = cl0(ff, *a, **k); c[c.index('-i'):c.index('-i')] = ['-re']; return c
HC.cmdline = cl; g0 = HC._guard
def guard(win, x, p, c):
    nm = win._hlp_nm(); CT['run'][nm] += 1; CT['rmx'][nm] = max(CT['rmx'][nm], CT['run'][nm]); p.wait(); CT['run'][nm] -= 1
HC._guard = guard
def mkh(nm):
    def http(path, data=None, raw=None, timeout=20):
        b = HL[nm]; q = dict(z.split('=') for z in path.split('?')[1].split('&')) if '?' in path else {}
        if path.startswith('helper/up'):
            CT['http'] += 1; CT['mx'] = max(CT['mx'], CT['http']); time.sleep(.3); r = app.MainWindow._hlp_up(b, q['id'], int(q['off']), int(q['size']), raw); CT['http'] -= 1; return r
        if path.startswith('helper/stt'): return app.MainWindow._hlp_stat(b, q['id'])
        if path == 'helper/start': d = dict(data); return app.MainWindow._hlp_start(b, d['id'], d['size'], d['kind'], d['label'], d)
        if path == 'helper/oldget': return SM('oldrun').h_do(b, data)
        if path == 'helper/cancel': return app.MainWindow._hlp_cancel(b, data['id'], False) or {'ok': True}
    return http
A._hlp_http = mkh('3060'); A._hlp_base = lambda: f"http://127.0.0.1:{SV['3060']}"; A._hlp_ping = lambda fresh=False: {'hconv': CT['v']}
H4 = types.SimpleNamespace(_hlp_http=mkh('4080'), _hlp_base=lambda: f"http://127.0.0.1:{SV['4080']}", _hlp_cfg=lambda: {'pw': 'x'}, _hlp_ping=lambda fresh=False: {'hconv': CT['v']}, save=lambda: not CT['home'], far=lambda: False)
HC.hp = lambda w, nm: A if nm == '3060' else H4
C['free'] = 99 * HC.GB; dd = [sess(i) for i in range(1, 6)]
for d in dd: q['waiting'].append(str(d))
HC.check(A); chk('C 槽快滿：兩台都來，一台兩條', app._mq_class_slots('X') == ['X', 'H', 'H2', 'H3', 'H4'], (app._mq_class_slots('X'), HC.info(A))); chk('說明兩台都寫', '3060 在幫忙' in HC.info(A)['why'] and '4080 在幫忙' in HC.info(A)['why'], HC.info(A)['why'])
CT['home'] = False; HC.check(A); chk('4080 在公司：不傳檔，3060 照幫', app._mq_class_slots('X') == ['X', 'H', 'H3'] and '不在家' in HC.info(A)['why']); CT['home'] = True
CT['v'] = 1; HC.check(A); chk('幫手還是舊版：一次一部', app._mq_class_slots('X') == ['X', 'H', 'H2']); CT['v'] = 2; HC.check(A); q['waiting'].clear()
xl = app._merge_lock_for('X'); xl.acquire(); q['active3'] = 'other'; q['cur3'] = {'folder': 'other', 'mode': 'encode'}; sl = set(); mx = 0; bad = 0
th = [threading.Thread(target=lambda d=d: A._video_finalize(d), daemon=True) for d in dd[:4]]
for t in th: t.start(); time.sleep(.1)
HC.check(A); C['free'] = 99 * HC.GB; S0 = HC._st(app.__dict__); S0['t'] = time.time(); t0 = time.time()
while any(t.is_alive() for t in th) and time.time() - t0 < 150:
    S0.update(on=True, t=time.time(), low=True, two=True)
    for nm in HC.PCS: HC._pc(S0, nm)['on'] = True
    a = [k for k in ('H', 'H2', 'H3', 'H4') if q.get(app._MQ_KEYS[k][0])]; sl |= set(a); mx = max(mx, len(a)); time.sleep(.1)
chk('四部都轉好，原檔收掉', all((d / (d.name + '.mp4')).exists() and not list(d.glob('*.flv')) for d in dd[:4]), ([[x.name for x in d.iterdir()] for d in dd[:4]], LG[-8:]))
chk('四條真的同時在做', sl == {'H', 'H2', 'H3', 'H4'} and mx == 4, (sl, mx)); chk('每台最多兩部', CT['rmx'] == {'3060': 2, '4080': 2}, CT); chk('傳檔一次只有一部（區網留給錄影）', CT['mx'] == 1, CT)
W_ = [l for l in LG if isinstance(l, str) and '幫忙轉好 1 段' in l]; chk('紀錄寫是哪一台', sum('4080' in l for l in W_) == 4 and sum('3060' in l for l in W_) == 4, W_); chk('做完狀態清掉', not S0.get('steps') and not S0.get('rsv'), S0)
# 4080 斷線：這一部退回來，3060 不受影響
def dead(*a, **k): raise OSError('timed out')
H4._hlp_http = dead; app._MQ_SLOT[str(dd[4])] = 'H2'
try: HC.time.sleep, z = (lambda s: None), HC.time.sleep; HC.remote(A, dd[4], next(dd[4].glob('*.flv')), app.flv_scan(next(dd[4].glob('*.flv'))), T / 'p.mp4', 0, 0, T / 'pg', FF); r = ''
except HC.Again as ex: r = 'again'
finally: HC.time.sleep = z
S0.update(on=True, t=time.time(), two=True); chk('4080 斷線：只有它先休息，3060 兩條照走，原檔還在', r == 'again' and HC.lanes(app.__dict__) == ['H', 'H3'] and list(dd[4].glob('*.flv')), (r, HC.lanes(app.__dict__)))
# 4080 的 AI 也讓
class W0(app.MainWindow): __module__ = 'app'
Z = object.__new__(W0); Z._hlp_role = lambda: False; Z._wd_log = lambda m: None; S_.cfg(Z)['enabled'] = True; X = lambda i, **k: dict({'id': i, 'label': i, 'kind': 'compute', 'state': 'run'}, **k); m = {'v': 2, 'from': '4080', 'app': 'TikLive', 'actions': [X('old_acct'), X('conv', mild=0)]}
S_.st(Z).pop('calc', None); S_.ingest(Z, m); S_.st(Z).pop('calc', None); r = {k: v['go'] for k, v in S_.ingest(Z, m)['actions'].items()}; chk('緊急：4080 手上的舊影片先停，專心轉檔', r == {'old_acct': False, 'conv': True}, r)
b = HL['4080']; b._hlp_sum = lambda: {}; b._hlp_j = {}; S_.resp = lambda w: {}; S_._sing_busy = S_._dl_busy = lambda w: False; chk('調度頁 4080 也有「幫 1060 轉檔」這一格', 'conv' in [a['id'] for a in S_.helper_actions(b)])
print('全部通過' if ok else '★ 有錯'); os._exit(0 if ok else 1)
