# V1.6.29／32 圖片的隊伍：同時最多幾條、後要的先做、慢的不擋快的
exec(open('/home/claude/hx2/load.py').read())
import threading, time, types
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:900], flush=True)
import importlib.util as iu
A = sys.modules.get('webpc_api') or app._side_module('webpc_api'); W = types.SimpleNamespace(); D = []; mx = [0, 0]; lk = threading.Lock(); gate = threading.Event()
def slow(i):
    def f():
        with lk: mx[0] += 1; mx[1] = max(mx)
        gate.wait(5)
        with lk: mx[0] -= 1
        D.append(i)
    return f
DR = []
for i in range(300): A._img_run(W, 'vgt', 8, slow(i), lambda i=i: DR.append(i))
time.sleep(.3); chk('慢的（現場抓畫面）同時最多 8 條', mx[1] == 8, mx); t = time.time(); F = []
for i in range(40): A._img_run(W, '', 16, lambda i=i: F.append(i), lambda: None)
while len(F) < 40 and time.time() - t < 3: time.sleep(.01)
chk('慢的全部塞住的時候，封面、大頭照照樣馬上出來', len(F) == 40 and time.time() - t < 1, (len(F), time.time() - t)); gate.set(); t = time.time()
while len(D) < 300 and time.time() - t < 10: time.sleep(.01)
chk('全部都做完、沒有漏', sorted(D) == list(range(300)), len(D)); chk('後要的先做（看得到的先出來）', D[8:20] == sorted(D[8:20], reverse=True) or sum(1 for a, b in zip(D[8:60], D[9:61]) if a > b) > 40, D[:30]); time.sleep(.2)
chk('做完線就收掉', W.__dict__['_imq']['vgt']['n'] == 0 and W.__dict__['_imq']['']['n'] == 0 and not [t_ for t_ in threading.enumerate() if t_.name == 'TikLiveImg'])
gate.clear(); DR.clear(); D.clear()
for i in range(420): A._img_run(W, 'vgt', 8, slow(i), lambda i=i: DR.append(i))
chk('排太多：最早的先回「沒有」，不會一直佔著', len(DR) >= 10 and DR == sorted(DR) and DR[0] < 20, DR[:20]); gate.set(); time.sleep(1.0); print('全部通過' if ok else '★ 有錯')
