# V1.5.58：1060 沒重開（那個 15 秒一次的迴圈是舊版本、不會帶 sched）→ 幫手也要拿得到中央的網址，而且真的回報得進去
exec(open('/home/claude/hx2/load.py').read())
import json, time, tempfile, types, threading, socket
from pathlib import Path
app.__dict__['PACKAGE_ROOT'] = Path(tempfile.mkdtemp()); sc = app._side_module('sched'); ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else g)
def mk(role, nm='3060'):
    W = object.__new__(app.MainWindow); W._cfg = {}; W._hlp_role = lambda: role; W._hlp_nm = lambda: nm; W.pc_role = lambda: 'main'; W._web_pw_set = lambda: True; W._web_pw_check = lambda p: p == 'abcd'
    W.sysmon = types.SimpleNamespace(data={'cpu': 11.0, 'ram': 40.0, 'gpus': [{'use': 5.0}], 'disk_busy': {'C:': 3.0}}); W._wd_log = lambda t: None; W._lan_ip = lambda: '127.0.0.1'; W._ts_dns = ''; W._ts_host = ''
    W.engine_status = {}; W.priority_streamers = set(); W.stream_live_start = {}; W.streamer_names = {}; W._hlp_game = lambda: False; W._hlp_gtemp = lambda: None; W._sb_want = lambda: []
    W._tailscale_refresh = lambda: None; W.tailscale_url = lambda: ''
    return W
C = mk(False, '1060'); H = mk(True, '3060')
sc.st(C)['me'] = '1060'
sc.tick(C); time.sleep(1.0); chk('中央的伺服器開著', sc.hold(C).get('srv') is not None and sc.port(C) == 9061, sc.st(C).get('srv_err'))
# 假裝是 3060 的網頁（只收 helper/peer，交給真的 _hlp_peer_in）
got = []
def helper_web():
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(('127.0.0.1', 18765)); s.listen(8)
    while True:
        c, _ = s.accept(); buf = b''
        while b'\r\n\r\n' not in buf: buf += c.recv(65536)
        head, _, body = buf.partition(b'\r\n\r\n'); n = int([l.split(b':')[1] for l in head.split(b'\r\n') if l.lower().startswith(b'content-length')][0])
        while len(body) < n: body += c.recv(65536)
        d = json.loads(body); got.append(d); out = json.dumps(H._hlp_peer_in(d)).encode()
        c.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: ' + str(len(out)).encode() + b'\r\nConnection: close\r\n\r\n' + out); c.close()
threading.Thread(target=helper_web, daemon=True).start(); time.sleep(0.3)
C._hlp_base = lambda: 'http://127.0.0.1:18765'; C._hlp_cfg = lambda: {'pw': 'x'}
chk('幫手一開始：沒收到網址、不回報、說原因', sc.step(H) == 15 and '還沒收到' in sc.st(H)['cli']['why'] and '15 秒內' in sc.st(H)['cli']['why'])
# 舊版本的迴圈：只送 st，沒有 sched（V1.5.52 以前的寫法；沒重開的 1060 就是在跑這個）
r = C._hlp_http('helper/peer', data={'st': {'now': None, 'q': [], 'qn': 0}}, timeout=6)
d = got[-1]
chk('舊迴圈送出去的東西，現在會自動帶上中央的網址和金鑰', isinstance(d.get('sched'), dict) and d['sched']['key'] == sc.key(C) and any(':9061' in u for u in d['sched']['urls']), {k: (v if k != 'sched' else '…') for k, v in d.items()})
chk('原本的狀態照樣送到、密碼照舊', d.get('st') == {'now': None, 'q': [], 'qn': 0} and d.get('pw') == 'x' and H.__dict__['_hlp_peer'].get('qn') == 0)
chk('幫手收到了', (sc.st(H).get('cc') or {}).get('key') == sc.key(C))
chk('幫手回的話裡說「還沒連上」（第一次）、1060 記下來了', r.get('sc', {}).get('me') == '3060' and r['sc']['ok'] is False and sc.st(C)['hnote']['3060']['ok'] is False, r.get('sc'))
S = sc.state(C); chk('調度 App：3060 那格寫出原因（不用跑去 3060 看）', '還沒連上中央' in S['machines']['3060'].get('hint', ''), S['machines']['3060'])
chk('LOG 也寫', '幫手自己說：3060 沒連上' in sc.log_line(C), sc.log_line(C))
n = sc.step(H); chk('幫手下一次就真的連上中央（走真的網路、真的伺服器）', n == 5 and sc.st(H)['cli']['url'].endswith(':9061') and not sc.st(H)['cli']['why'], sc.st(H)['cli'])
S = sc.state(C); a = [x for x in S['machines']['3060']['apps'] if x['app'] == 'TikLive']
chk('調度 App：3060 出現了、有 CPU、九個動作', a and a[0]['on'] and len(a[0]['actions']) == 9 and a[0]['actions'][-1]['id'] == 'dance_lab' and a[0]['actions'][-2]['id'] == 'old_life' and a[0]['actions'][-2]['kind'] == 'cpu' and S['machines']['3060']['sys']['cpu'] == 11 and 'hint' not in S['machines']['3060'], S['machines']['3060'])
r = C._hlp_http('helper/peer', data={'st': {}}, timeout=6)
chk('幫手改說「連上了」', r['sc']['ok'] is True and sc.st(C)['hnote']['3060']['ok'] is True and '3060 連上了' in sc.log_line(C), sc.log_line(C))
# 新版本的迴圈（自己帶 sched）不會被蓋掉；不是 helper/peer 的不帶
C._hlp_http('helper/peer', data={'st': {}, 'sched': {'urls': ['http://127.0.0.1:9061'], 'key': sc.key(C)}}, timeout=6); chk('已經帶 sched 的照原樣送', got[-1]['sched']['urls'] == ['http://127.0.0.1:9061'])
try: C._hlp_http('helper/other', data={'a': 1}, timeout=3)
except Exception: pass
chk('別的請求不會帶金鑰', 'sched' not in got[-1] or got[-1].get('st') is not None)
# 第二台幫手（4080）走代理人：一樣會帶
h2 = app._side_module('hlp2'); P = h2.P(C) if hasattr(h2, 'P') else None
if P is not None:
    try:
        C._hlp_cfg = lambda: {'pw': 'x', 'url': 'http://127.0.0.1:18765', 'h2': {'url': 'http://127.0.0.1:18765', 'pw': 'y', 'on': True}}
        got.clear(); P._hlp_http('helper/peer', data={'st': {}}, timeout=6); chk('第二台幫手（4080 那條線）也會帶', got and isinstance(got[-1].get('sched'), dict) and got[-1]['pw'] == 'y', got[-1] if got else None)
    except Exception as e: chk('第二台幫手（4080 那條線）也會帶', False, repr(e))
# 這台不是中央（幫手自己）→ 不會亂帶
H._hlp_base = lambda: 'http://127.0.0.1:18765'; H._hlp_cfg = lambda: {'pw': 'z'}; got.clear(); H._hlp_http('helper/peer', data={'st': {}}, timeout=6)
chk('不是中央的那台送出去的沒有 sched', got[-1].get('sched') is None, got[-1])
print('全部通過' if ok else '有失敗')
