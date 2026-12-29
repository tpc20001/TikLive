# V1.5.57：自己寫的小伺服器（EXE 裡沒有 http.server）：速度、亂七八糟的請求、同時很多連線、埠被占用
import sys, time, json, socket, threading, urllib.request, urllib.error; sys.path.insert(0, '/home/claude/hx2/sc'); import fake
from fake import Win, _side_module
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else g)
try:
    import http.server; chk('測試環境真的沒有 http.server', False)
except ImportError: chk('測試環境真的沒有 http.server（跟 EXE 一樣）', True)
# 先把 9061 占住 → 中央要自己換到 9161，網址也要跟著換
blk = socket.socket(); blk.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); blk.bind(('0.0.0.0', 9061)); blk.listen(1)
sc = _side_module('sched'); W = Win(); W._ts_dns = 'x.ts.net'; sc.tick(W); time.sleep(1.0)
chk('9061 被占用 → 自己換到 9161、說原因', sc.port(W) == 9161 and '9061 埠開不了' in sc.st(W).get('srv_note', '') and sc.st(W)['srv_err'] == '', (sc.port(W), sc.st(W).get('srv_note'), sc.st(W).get('srv_err')))
chk('網址跟著換（給幫手的、給畫面的）', all(':9161' in u for u in sc.urls(W) if u.startswith('http://')) and ':9161' in sc.push(W)['urls'][0] and ':9161' in sc.info(W)['view'][0], sc.urls(W))
chk('LOG 那一行寫得出來', '開著（9161 埠' in sc.log_line(W), sc.log_line(W))
B = 'http://127.0.0.1:9161'; K = sc.key(W)
def raw(data, wait=2.0, chunks=None):
    s = socket.create_connection(('127.0.0.1', 9161), timeout=5)
    try:
        if chunks:
            for c in chunks: s.sendall(c); time.sleep(0.15)
        else: s.sendall(data)
        s.settimeout(wait); out = b''
        try:
            while True:
                d = s.recv(65536)
                if not d: break
                out += d
        except socket.timeout: pass
        return out
    finally: s.close()
r = raw(b'GET /api/sched/ping HTTP/1.1\r\nHost: x\r\n\r\n'); chk('最基本的 GET', r.startswith(b'HTTP/1.1 200 OK\r\n') and b'Connection: close' in r and b'"app": "Dispatch"' in r and b'Content-Length:' in r, r[:200])
r = raw(b'GET /api/sched/ping?x=1 HTTP/1.0\r\n\r\n'); chk('HTTP/1.0、沒有標頭', b' 200 ' in r[:20])
body = json.dumps({'v': 2, 'from': '3060', 'app': 'SortCut', 'actions': [{'id': 'ai_brain', 'kind': 'compute', 'state': 'run'}]}).encode()
hd = b'POST /api/sched/report HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\nx-sched-key: ' + K.encode() + b'\r\nContent-Length: ' + str(len(body)).encode() + b'\r\n\r\n'
r = raw(hd + body); chk('POST 回報（標頭小寫也認）', b' 200 ' in r[:20] and b'"ok": true' in r, r[:300])
r = raw(None, chunks=[hd[:40], hd[40:], body[:10], body[10:]]); chk('請求切成好幾段慢慢送', b' 200 ' in r[:20] and b'"ok": true' in r, r[:200])
for name, req, want in (('亂的第一行', b'hello\r\n\r\n', b' 400 '), ('不支援的方法', b'DELETE / HTTP/1.1\r\n\r\n', b' 405 '), ('HEAD', b'HEAD / HTTP/1.1\r\n\r\n', b' 405 '), ('OPTIONS', b'OPTIONS /api/sched/report HTTP/1.1\r\n\r\n', b' 405 '),
                        ('分塊傳送不收', b'POST /api/sched/report HTTP/1.1\r\nTransfer-Encoding: chunked\r\n\r\n5\r\nhello\r\n0\r\n\r\n', b' 411 '), ('沒有 Content-Length 的 POST', b'POST /api/sched/report HTTP/1.1\r\n\r\n', b' 413 '),
                        ('內容太大', b'POST /api/sched/report HTTP/1.1\r\nContent-Length: 999999\r\n\r\n', b' 413 '), ('路徑不是 / 開頭', b'GET http://evil/ HTTP/1.1\r\n\r\n', b' 400 '), ('往上跳的路徑', b'GET /../../etc/passwd HTTP/1.1\r\n\r\n', b' 404 ')):
    r = raw(req); chk(f'{name} → {want.decode().strip()}', want in r[:24], r[:80])
r = raw(b'GET / HTTP/1.1\r\n' + b'X-A: ' + b'a' * 20000 + b'\r\n\r\n'); chk('標頭太大：直接關掉、不出錯', r == b'' or b' 431 ' in r[:24], r[:60])
r = raw(b'\x00\xff\xfe' * 50 + b'\r\n\r\n'); chk('亂碼', b' 400 ' in r[:24] or r == b'', r[:60])
t0 = time.time(); r = raw(b'GET /api/sched/ping HTTP/1.1\r\nHost: x', wait=1.0); chk('請求沒送完就不動：不回、不出錯', r == b'')
s = socket.create_connection(('127.0.0.1', 9161)); s.close(); time.sleep(0.1)
chk('連上就斷', True)
r = raw(b'POST /api/sched/report HTTP/1.1\r\nContent-Length: 50\r\nX-Sched-Key: ' + K.encode() + b'\r\n\r\n{"from":', wait=1.0); chk('內容沒送完就不動', r == b'' or b'"ok": false' in r, r[:120])
chk('上面那些亂七八糟之後伺服器還活著、沒有記到 500', b' 200 ' in raw(b'GET /api/sched/ping HTTP/1.1\r\n\r\n')[:20] and not sc.st(W).get('req_err'), sc.st(W).get('req_err'))
# 速度
def ping():
    with urllib.request.urlopen(B + '/api/sched/ping', timeout=5) as x: return x.status
t0 = time.time(); n = 100
for i in range(n): ping()
dt = (time.time() - t0) / n * 1000; chk(f'一個請求平均 {dt:.1f} 毫秒', dt < 15, dt)
# 同時 60 個
res = []
def one():
    try: res.append(ping())
    except Exception as e: res.append(type(e).__name__)
sc.st(W)['rate'].clear(); T = [threading.Thread(target=one) for _ in range(60)]; t0 = time.time(); [t.start() for t in T]; [t.join() for t in T]
chk(f'同時 60 個連線：{res.count(200)} 個成功、{time.time() - t0:.2f} 秒', res.count(200) >= 55, res)
time.sleep(0.8); chk('連線都收乾淨了', int(sc.hold(W).get('nconn') or 0) == 0, sc.hold(W).get('nconn'))
# 卡住 48 條不放 → 新的被拒絕、不會無限開執行緒；放掉以後恢復
hang = [socket.create_connection(('127.0.0.1', 9161)) for _ in range(48)]; time.sleep(0.4)
try: x = ping()
except Exception as e: x = type(e).__name__
chk('48 條連線都被占住：新的不收（自保）', x != 200 and int(sc.hold(W).get('nconn') or 0) == 48, (x, sc.hold(W).get('nconn')))
[h.close() for h in hang]; time.sleep(1.0); chk('放掉以後恢復', ping() == 200 and int(sc.hold(W).get('nconn') or 0) <= 1, sc.hold(W).get('nconn'))
# 處理請求時程式出錯 → 500、記下來、伺服器不受影響
old = sc.handle
def boom(*a, **k): raise ValueError('test')
sc.handle = boom; r = raw(b'GET /api/sched/ping HTTP/1.1\r\n\r\n'); sc.handle = old
chk('處理時出錯 → 回 500、記下原因、伺服器照常', b' 500 ' in r[:24] and 'ValueError' in sc.st(W).get('req_err', '') and ping() == 200 and '出過錯 1 次' in sc.log_line(W), (r[:60], sc.log_line(W)))
# 伺服器沒開的時候，有人打開 TikLive 的那一頁 → 馬上開
H = sc.hold(W); s0 = H['srv']; H.pop('srv'); s0.close(); time.sleep(1.3)
i = sc.info(W); time.sleep(0.8); blk.close()
chk('伺服器不見了：打開那一頁就馬上重開', i['srv'] is False and sc.hold(W).get('srv') is not None and ping() == 200, (i.get('srv'), sc.hold(W).get('srv')))
# 真的用 curl 打（它的習慣跟 Python 不一樣：大一點的 POST 會先送 Expect: 100-continue、預設想保持連線）
import subprocess, shutil
if shutil.which('curl'):
    big = json.dumps({'v': 2, 'from': '3060', 'app': 'SortCut', 'actions': [{'id': f'a{i}', 'label': f'動作{i}', 'kind': 'compute', 'state': 'idle'} for i in range(30)]})
    r = subprocess.run(['curl', '-s', '-m', '8', '--noproxy', '*', '-H', 'Content-Type: application/json', '-H', 'X-Sched-Key: ' + K, '--data-binary', big, B.replace('9161', str(sc.port(W))) + '/api/sched/report'], capture_output=True, text=True)
    chk(f'curl 送 {len(big)} 位元組的回報', '"ok": true' in r.stdout, (r.stdout[:120], r.stderr[:120]))
    r = subprocess.run(['curl', '-s', '-m', '8', '--noproxy', '*', '-o', '/dev/null', '-w', '%{http_code} %{http_code}', B.replace('9161', str(sc.port(W))) + '/view', B.replace('9161', str(sc.port(W))) + '/api/sched/ping'], capture_output=True, text=True)
    chk('curl 一次抓兩個網址（它想重複用同一條連線，我們每次都關）', r.stdout.strip().startswith('200') and r.stdout.strip().endswith('200'), (r.stdout, r.stderr[:100]))
print('全部通過' if ok else '有失敗')
