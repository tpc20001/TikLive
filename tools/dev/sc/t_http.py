# 真的開伺服器（假主視窗）：登入、金鑰、權限、幫手從網路回報
import sys, time, json, urllib.request, urllib.error; sys.path.insert(0, '/home/claude/hx2/sc'); import fake
from fake import Win, _side_module
sc = _side_module('sched'); W = Win(); W._ts_dns = 'x.ts.net'; sc.tick(W); time.sleep(1.2); B = f'http://127.0.0.1:{sc.IPORT}'; ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else g)
def rq(p, body=None, hd=None, ck=None):
    h = dict(hd or {});
    if ck: h['Cookie'] = ck
    if body is not None: h.setdefault('Content-Type', 'application/json')
    r = urllib.request.Request(B + p, data=None if body is None else (body if isinstance(body, bytes) else json.dumps(body).encode()), headers=h)
    try:
        with urllib.request.urlopen(r, timeout=5) as x: return x.status, json.loads(x.read() or b'{}') if 'json' in x.headers.get('Content-Type', '') else x.read(), x.headers
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b'{}'), e.headers
s, b, h = rq('/'); chk('首頁開得起來、裡面沒有資料', s == 200 and b'api/sched/state' in b and sc.key(W).encode() not in b)
chk('圖示、manifest', rq('/icon-512.png')[0] == 200 and rq('/manifest.webmanifest')[1]['name'] == '1 效能調度')
chk('沒登入看不到狀態', rq('/api/sched/state')[0] == 401)
chk('金鑰不對不收回報', rq('/api/sched/report', {'from': '3060', 'app': 'X'}, {'X-Sched-Key': 'bad'})[0] == 401)
K = {'X-Sched-Key': sc.key(W)}
s, b, _ = rq('/api/sched/report', {'v': 2, 'from': '3060', 'app': 'SortCut', 'ver': 'V0.9.10', 'idle_s': 4000, 'sys': {'cpu': 91, 'ram': 60, 'gpu': 97, 'vram': [9.8, 12], 'disk': [{'n': 'C', 'busy': 12}, {'n': 'D', 'busy': 96}]}, 'actions': [{'id': 'ai_brain', 'label': 'AI 大腦', 'kind': 'compute', 'state': 'run', 'prog': 33}, {'id': 'to480', 'label': '轉 480p', 'kind': 'encode', 'state': 'run'}]}, K)
chk('有金鑰可以回報', s == 200 and b['ok'] and b['actions']['ai_brain']['go'], b)
s, b, _ = rq('/api/sched/state', hd=K); chk('有金鑰可以看、但不能改（can=false）', s == 200 and b['can'] is False and '3060' in b['machines'])
chk('有金鑰也不能改設定', rq('/api/sched/set', {'enabled': True}, dict(K, **{'X-Sched': '1'}))[0] == 401 and rq('/api/sched/boost', {'app': 'SortCut'}, K)[0] == 401 and rq('/api/sched/key', hd=K)[0] == 401)
chk('密碼錯', rq('/api/sched/login', {'pw': 'zzz'})[0] == 401)
s, b, h = rq('/api/sched/login', {'pw': 'abcd'}); ck = h.get('Set-Cookie', '').split(';')[0]
chk('登入', s == 200 and ck.startswith('sched_s=') and 'HttpOnly' in h.get('Set-Cookie') and 'SameSite=Lax' in h.get('Set-Cookie'))
chk('登入了但少標頭（別的網站的表單）不能改', rq('/api/sched/set', {'enabled': True}, ck=ck)[0] == 401)
chk('登入＋標頭可以改', rq('/api/sched/set', {'enabled': True}, {'X-Sched': '1'}, ck)[1]['ok'] and sc.cfg(W)['enabled'] is True)
s, b, _ = rq('/api/sched/state', ck=ck); chk('登入看到 can=true、設定裡沒有金鑰', b['can'] is True and sc.key(W) not in json.dumps(b))
chk('金鑰只給登入的看', rq('/api/sched/key', ck=ck)[1]['key'] == sc.key(W))
chk('太大的內容擋掉', rq('/api/sched/report', b'x' * 70000, K)[0] == 413)
chk('亂的 JSON', rq('/api/sched/report', b'{{{', K)[1]['ok'] is False and rq('/api/sched/set', b'[1]', {'X-Sched': '1'}, ck)[0] == 400)
for i in range(9): rq('/api/sched/login', {'pw': 'no'})
chk('密碼錯太多次先鎖', rq('/api/sched/login', {'pw': 'abcd'})[0] == 429); sc.st(W)['fails'].clear()
# 設定有寫檔、重開還在
sc.st(W)['cfg'] = None; sc.st(W)['sess'] = None; sc.st(W)['key'] = None
chk('重開後設定、登入、金鑰都還在', sc.cfg(W)['enabled'] is True and rq('/api/sched/state', ck=ck)[0] == 200 and rq('/api/sched/state', hd=K)[0] == 200)
# 幫手：1060 把網址和金鑰傳給它 → 它自己回報
H = Win(role=True, nm='4080'); H.__dict__['_hlp_j'] = {'a': {'st': 'run', 'kind': 'aiurl', 'pct': 40, 'label': '#9 @secret'}, 'b': {'st': 'wait', 'kind': 'aiurl'}}
chk('幫手還沒收到設定 → 不報、說原因', sc.step(H) == 15 and '還沒收到' in sc.st(H)['cli']['why'] and sc.resp(H) is None and sc.cap(H) is None)
p = sc.push(W); sc.pushed(H, dict(p, urls=['http://127.0.0.1:1'] + p['urls'])); n = sc.step(H)
chk('第一個網址不通 → 自己換下一個', n == 5 and sc.st(H)['cli']['url'].startswith('http') and ':1' != sc.st(H)['cli']['url'][-2:], sc.st(H)['cli'])
s, b, _ = rq('/api/sched/state', ck=ck); a = [x for x in b['machines']['4080']['apps'] if x['app'] == 'TikLive'][0]['actions']
y = [x for x in a if x['id'] == 'yt_old'][0]
chk('4080 那格看得到 YouTube 舊場次 40%、沒有主播名字', y['state'] == 'run' and y['prog'] == 40 and y['note'] == '排隊 1' and 'secret' not in json.dumps(b), y)
chk('幫手拿到份量（沒人用 95%）', sc.cap(H)[0] == 95 and sc.paused(H) is False, sc.cap(H))
rq('/api/sched/report', {'from': '3060', 'app': 'ComfyRemote', 'actions': [{'id': 'gen_video', 'label': '生影片', 'kind': 'compute', 'exclusive': True, 'machine': '4080', 'state': 'wait'}]}, K); sc.step(H)
chk('有人要整張卡 → 幫手知道要先停', sc.paused(H) is True); sc.step(H)
chk('幫手改報「在等」', sc.st(H)['mine']['yt_old'][1] == 'wait')
s, b, _ = rq('/api/sched/report', {'from': '3060', 'app': 'ComfyRemote', 'actions': [{'id': 'gen_video', 'label': '生影片', 'kind': 'compute', 'exclusive': True, 'machine': '4080', 'state': 'wait'}]}, K)
chk('對方拿到可以跑', b['actions']['gen_video']['go'] is True, b)
# 保底：中央不見
sc.st(H)['cli']['ok'] -= 30; chk('20 秒連不到 → 回到原本的方式（不暫停、不限制）', sc.resp(H) is None and sc.cap(H) is None and sc.paused(H) is False)
rq('/api/sched/set', {'enabled': False}, {'X-Sched': '1'}, ck); sc.step(H); chk('調度關著 → 一樣照原本的', sc.resp(H) is None and sc.paused(H) is False)
m = sc.step(W); s, b, _ = rq('/api/sched/state', ck=ck); a = {x['id']: x for x in [x for x in b['machines']['1060']['apps'] if x['app'] == 'TikLive'][0]['actions']}
chk('1060 自己也回報：錄影 3 場、上傳 30%、鎖定', a['record']['note'] == '3 場' and a['upload']['prog'] == 30 and a['record']['lock'] and b['machines']['1060']['sys']['disk'][1] == {'n': 'R', 'busy': 85}, a)
chk('給 TikLive 網頁的摘要、LOG 那一行', sc.info(W)['central'] and sc.info(H)['linked'] and '中央' in sc.log_line(W) and sc.key(W) not in json.dumps(sc.info(H)) + json.dumps(sc.info(W)), sc.log_line(W))
chk('登出', rq('/api/sched/logout', {}, {'X-Sched': '1'}, ck)[0] == 200 and rq('/api/sched/state', ck=ck)[0] == 401)
print('全部通過' if ok else '有失敗'); print(sc.log_line(W)); print(W.logs)
if len(sys.argv) > 1:
    rq('/api/sched/login', {'pw': 'abcd'}); print('serving'); 
    while True:
        time.sleep(2)
        for f, a, v in (('3060', 'SortCut', [{'id': 'ai_brain', 'label': 'AI 大腦', 'kind': 'compute', 'state': 'run', 'prog': 33}, {'id': 'dance', 'label': '跳舞分析', 'kind': 'compute', 'state': 'idle'}, {'id': 'to480', 'label': '轉 480p', 'kind': 'encode', 'state': 'run'}]), ('3060', 'ComfyRemote', [{'id': 'gen_video', 'label': '生影片', 'kind': 'compute', 'exclusive': True, 'machine': '4080', 'state': 'run', 'prog': 42, 'note': '第 2/5 段'}, {'id': 'gen_image', 'label': '生圖', 'kind': 'compute', 'exclusive': True, 'state': 'idle'}])):
            rq('/api/sched/report', {'from': f, 'app': a, 'ver': 'V0.9', 'idle_s': 1500, 'sys': {'cpu': 91, 'ram': 60, 'gpu': 97, 'vram': [9.8, 12], 'disk': [{'n': 'C', 'busy': 12}, {'n': 'D', 'busy': 96}]}, 'actions': v}, K)
        sc.step(H); sc.step(W)
        H3 = globals().setdefault('H3', Win(role=True, nm='3060')); H3.__dict__['_hlp_j'] = {'a': {'st': 'run', 'kind': 'jh', 'pct': 62}, 'b': {'st': 'wait', 'kind': 'ai'}}; sc.pushed(H3, sc.push(W)); sc.step(H3)
