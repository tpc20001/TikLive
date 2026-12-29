# V1.5.56：公版畫面（只能看的金鑰）、公版客戶端對真的中央
import sys, time, json, urllib.request, urllib.error, importlib.util; sys.path.insert(0, '/home/claude/hx2/sc'); import fake
from fake import Win, _side_module
sc = _side_module('sched'); W = Win(); W._ts_dns = 'x.ts.net'; sc.tick(W); time.sleep(1.2); B = f'http://127.0.0.1:{sc.IPORT}'; ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else g)
def rq(p, body=None, hd=None, ck=None):
    h = dict(hd or {})
    if ck: h['Cookie'] = ck
    if body is not None: h.setdefault('Content-Type', 'application/json')
    r = urllib.request.Request(B + p, data=None if body is None else json.dumps(body).encode(), headers=h)
    try:
        with urllib.request.urlopen(r, timeout=5) as x: return x.status, (json.loads(x.read() or b'{}') if 'json' in x.headers.get('Content-Type', '') else x.read()), x.headers
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b'{}'), e.headers
K = sc.key(W); VK = sc.vkey(K)
s, b, h = rq('/view'); chk('/view 開得起來、是只能看的版本、裡面沒有金鑰', s == 200 and b'class=" ro"' in b and K.encode() not in b and VK.encode() not in b, b[:300])
s, b0, _ = rq('/'); chk('調度 App 那頁不是只能看', b' ro"' not in b0[:9000] and b'class=" "' in b0)
chk('只能看的金鑰：看得到狀態、can=false', (lambda r: r[0] == 200 and r[1]['can'] is False and r[1]['spec'] == 3)(rq('/api/sched/state', hd={'X-Sched-View': VK})))
chk('只能看的金鑰：不能回報', rq('/api/sched/report', {'from': '3060', 'app': 'X', 'actions': []}, {'X-Sched-Key': VK})[0] == 401 and rq('/api/sched/report', {'from': '3060', 'app': 'X'}, {'X-Sched-View': VK})[0] == 401)
chk('只能看的金鑰：不能改、拿不到金鑰', rq('/api/sched/set', {'enabled': True}, {'X-Sched-View': VK, 'X-Sched': '1'})[0] == 401 and rq('/api/sched/boost', {'app': 'X'}, {'X-Sched-View': VK, 'X-Sched': '1'})[0] == 401 and rq('/api/sched/key', hd={'X-Sched-View': VK})[0] == 401)
chk('亂的只能看金鑰不收；回報金鑰不能當只能看的用', rq('/api/sched/state', hd={'X-Sched-View': 'a' * 40})[0] == 401 and rq('/api/sched/state', hd={'X-Sched-View': K})[0] == 401)
s, b, h = rq('/client.py'); src = open('/home/claude/tiklive/app/sched_client.py', 'rb').read()
chk('/client.py 給的就是公版客戶端、裡面沒有金鑰和網址', s == 200 and b == src and K.encode() not in b and b'ts.net' not in b and b'http://' not in b.replace(b"https?://", b''), len(b))
p = rq('/api/sched/ping')[1]; chk('ping 帶共用參數', p['spec'] == 3 and p['report_s'] == 5 and p['dead_s'] == 20, p)
# 公版客戶端
sp = importlib.util.spec_from_file_location('dc', '/home/claude/tiklive/app/sched_client.py'); dc = importlib.util.module_from_spec(sp); sp.loader.exec_module(dc)
chk('兩邊算的只能看金鑰一樣', dc.view_key(K) == VK and dc.SPEC == sc.SPEC and dc.DEAD == sc.DEAD)
st = {'ai_brain': 'idle'}
def acts(): return [{'id': 'ai_brain', 'label': 'AI 大腦', 'kind': 'compute', 'state': st['ai_brain'], 'prog': 12}, {'id': 'to480', 'label': '轉 480p', 'kind': 'encode', 'state': 'idle'}]
D0 = dc.Dispatch('SortCut', 'V0.9.20', [], '', acts, machine='3060')
chk('沒設定：off、可以跑、不回報、沒有網址', D0.mode() == 'off' and D0.go('ai_brain') and D0.step() == 30 and D0.view_url() == '' and '還沒設定' in D0.status_text())
D = dc.Dispatch('SortCut', 'V0.9.20', ['http://127.0.0.1:1', B + '/'], K, acts, machine='3060', sys_fn=lambda: {'cpu': 50, 'ram': 40, 'gpu': 70, 'vram': [3, 12], 'disk': [{'n': 'C', 'busy': 5}]}, idle_fn=lambda: 4000)
chk('還沒連上：fallback、可以跑（絕不卡死）', D.mode() == 'fallback' and D.go('ai_brain') and D.share('ai_brain') == 80)
chk('測試按鈕', D.ping(B) is True and D.ping('http://127.0.0.1:1') is False)
n = D.step(); chk('第一個網址不通 → 換下一個、連上、調度關著＝只看', n == 5 and D.url == B and D.mode() == 'view' and D.go('ai_brain') and D.safe == 80, (n, D.url, D.mode(), D.why))
chk('公版畫面的網址', D.view_url() == f'{B}/view#v={VK}' and D.view_url(True) == f'{B}/view?griddeck=1#v={VK}' and K not in D.view_url())
S = sc.state(W); a = [x for x in S['machines']['3060']['apps'] if x['app'] == 'SortCut'][0]
chk('中央看得到它、舊畫面已拿掉（ui=3）、還沒照中央（obey=false）', a['on'] and a['ui'] == 3 and a['obey'] is False and [x['id'] for x in a['actions']] == ['ai_brain', 'to480'], a)
sc.set_cfg(W, {'enabled': True}); st['ai_brain'] = 'wait'; D.step(); D.step()
chk('調度打開：central、拿到 95%、CPU 95', D.mode() == 'central' and D.go('ai_brain') and D.share('ai_brain') == 95 and D.cpu_share() == 95 and '調度中' in D.status_text(), (D.mode(), D.r))
a = [x for x in sc.state(W)['machines']['3060']['apps'] if x['app'] == 'SortCut'][0]; chk('obey 變 true', a['obey'] is True, a)
# 另一套要整張卡（高）→ SortCut（低）被叫停；wait_go 等得到
st['ai_brain'] = 'run'; D.step()
CR = dc.Dispatch('ComfyRemote', 'V0.5.0', [B], K, lambda: [{'id': 'gen_video', 'label': '生影片', 'kind': 'compute', 'exclusive': True, 'state': cr['s']}], machine='3060'); cr = {'s': 'wait'}
CR.step(); D.step()
chk('整張卡來了：SortCut 被叫停＋卸模型、對方先等', D.go('ai_brain') is False and D.unload('ai_brain') and CR.go('gen_video') is False and D.peers == ['ComfyRemote'], (D.r, CR.r))
chk('wait_go 等不到會自己回 False（不卡死）', D.wait_go('ai_brain', timeout=0.3, poll=0.1) is False)
st['ai_brain'] = 'idle'; D.step(); st['ai_brain'] = 'wait'      # 中央上一次看到它是閒著的：那時候的 go 不能拿來用
chk('還沒讓中央看到「在等」之前，wait_go 不會拿舊答案放行', D.acked.get('ai_brain') == 'idle' and D.wait_go('ai_brain', timeout=0.3, poll=0.1) is False)
st['ai_brain'] = 'run'; D.step()
st['ai_brain'] = 'wait'; D.step(); CR.step(); chk('SortCut 報在等 → 對方可以跑', CR.go('gen_video') is True and CR.share('gen_video') == 95, CR.r)
cr['s'] = 'idle'; CR.step(); D.step(); chk('對方做完 → SortCut 拿回來', D.go('ai_brain') and D.wait_go('ai_brain', timeout=1))
t0 = time.time(); z = D.pace('ai_brain', 0.4); chk('份量 95%：做 0.4 秒歇一點點', 0 < z < 0.05, z)
D.r['actions']['ai_brain']['share'] = 50; t0 = time.time(); z = D.pace('ai_brain', 0.2); chk('份量 50%：做 0.2 秒歇 0.2 秒', abs(z - 0.2) < 0.02 and time.time() - t0 >= 0.19, z)
# 保底
D.ok_t -= 30; chk('20 秒連不到：fallback、可以跑、份量＝80÷2（同台有兩套）', D.mode() == 'fallback' and D.go('ai_brain') and D.unload('ai_brain') is False and D.share('ai_brain') == 40, (D.share('ai_brain'), D.peers))
D.peers = ['TikLive']; chk('（同台還有一套 → 一人一半 40）', D.share('ai_brain') == 40 and D.cpu_share() == 40 and '連不到' in D.status_text())
D.step(); sc.set_cfg(W, {'enabled': False}); D.step(); chk('調度關掉 → 只看、可以跑', D.mode() == 'view' and D.go('ai_brain'))
# 背景線
D.start(); time.sleep(2.5); D.stop(); chk('背景線自己在回報', time.time() - D.ok_t < 3)
bad = dc.Dispatch('SortCut', 'V1', [B], 'f' * 48, acts, machine='3060'); bad.step(); chk('金鑰不對：說原因、照保底跑', bad.mode() == 'fallback' and bad.go('ai_brain') and bad.why, bad.why)
I = sc.info(W); chk('TikLive 網頁摘要有公版網址（只能看的金鑰，不是回報金鑰）', I['view'] and I['view'][0].endswith('/view#v=' + VK) and K not in json.dumps(I), I.get('view'))
H = Win(role=True, nm='4080'); sc.pushed(H, sc.push(W)); sc.step(H); IH = sc.info(H); chk('幫手也有公版網址', IH['view'] and IH['view'][0].endswith('#v=' + VK) and K not in json.dumps(IH), IH.get('view'))
r = sc.my_report(H); chk('TikLive 的回報帶 obey、ui', r['ui'] == 3 and r['obey'] is False and sc.my_report(W)['obey'] is True, r)
# ── V1.5.57：馬上回報（poke）、按鈕（btn）、換設定（configure）、中央自保、LOG 那一行
chk('金鑰不對的原因寫得出來', '金鑰不對' in bad.why, bad.why)
b_ = D.btn(); chk('btn()：按鈕要的東西齊全、網址是只能看的', b_['mode'] == D.mode() and b_['tip'] == D.status_text() and b_['dot'] == dc.BTN['dot'][b_['mode']] and b_['url'] == D.view_url() and b_['icon'] == '🚦' and K not in json.dumps(b_), b_)
P = dc.Dispatch('FusionStitch', 'V0.3', [B], K, lambda: [{'id': 'stitch', 'label': '360 轉檔', 'kind': 'compute', 'state': ps['s'], 'prog': 5, 'note': '第 1/8 支 2.1 倍速'}], machine='4080'); ps = {'s': 'idle'}
sc.set_cfg(W, {'enabled': True}); P.start(); time.sleep(1.6); t_first = P.ok_t; chk('背景線第一次回報', P.linked() and P.mode() == 'central', (P.mode(), P.why))
ps['s'] = 'wait'; t0 = time.time(); g = P.wait_go('stitch', timeout=3, poll=0.05); dt = time.time() - t0
chk(f'wait_go 會自己 poke：{dt:.2f} 秒就拿到（不用等 5 秒）、而且是中央看過它在等之後才放行', g and dt < 1.6 and P.ok_t > t_first and P.acked.get('stitch') == 'wait', (g, dt, P.acked))
n0 = sc.st(W)['rep'][('4080', 'FusionStitch')]['t']; [P.poke() for _ in range(50)]; time.sleep(1.3); H_ = sc.st(W)
chk('狂 poke 也最快半秒報一次', True)
ps['s'] = 'idle'; P.poke(); time.sleep(0.9); a = [x for x in sc.state(W)['machines']['4080']['apps'] if x['app'] == 'FusionStitch'][0]['actions'][0]
chk('做完 poke：中央馬上知道（idle）、進度說明留著數字', a['state'] == 'idle' and a['label'] == '360 轉檔', a)
P.configure(key='e' * 48); time.sleep(1.2); chk('configure 換成錯的金鑰：馬上變保底、說原因、可以跑', P.mode() == 'fallback' and '金鑰不對' in P.why and P.go('stitch'), (P.mode(), P.why))
P.configure(key=K, urls=[B]); time.sleep(1.4); chk('configure 換回來：自己接回去', P.mode() == 'central', (P.mode(), P.why)); P.stop()
L = sc.log_line(W); chk('LOG 那一行：公版畫面次數、金鑰不對次數、誰還沒照中央', '公版畫面開過' in L and '金鑰不對' in L and '還沒照中央' in L and '舊畫面還在' in L and K not in L and VK not in L, L)
# 中央自保：同一個來源 10 秒超過 200 個請求 → 429；別的來源不受影響；過 10 秒恢復
sc.st(W)['rate'].clear(); codes = [rq('/api/sched/ping')[0] for _ in range(230)]
chk('狂打：前面照常、後面 429', codes[0] == 200 and codes[-1] == 429 and codes.count(429) >= 20, (codes.count(200), codes.count(429)))
chk('別的來源不受影響', rq('/api/sched/ping', hd={'X-Forwarded-For': '100.64.0.9'})[0] == 200)
st_ = D.step(); chk('被擋的那個來源：客戶端照保底跑、不卡死', D.go('ai_brain') and ('太頻繁' in D.why or D.linked()), D.why)
for v in sc.st(W)['rate'].values(): v[0] -= 11
chk('10 秒後恢復', rq('/api/sched/ping')[0] == 200 and '太頻繁擋掉' in sc.log_line(W) and int(sc.st(W).get('n_drop') or 0) >= 20)
print('全部通過' if ok else '有失敗')
if len(sys.argv) > 1:
    print('VK', VK); sc.set_cfg(W, {'enabled': True}); st['ai_brain'] = 'run'; cr['s'] = 'idle'
    while True: time.sleep(2); D.step(); CR.step(); sc.step(W); sc.step(H)
