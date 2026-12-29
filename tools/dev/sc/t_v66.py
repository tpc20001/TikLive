# V1.5.66：每個功能單獨控制——每一台的順位、⚡ 先做這個、⏸ 先停／放行；回答多帶 tier／rank／hold／why；公版客戶端 REV 3
import sys, time, json; sys.path.insert(0, '/home/claude/hx2/sc'); import fake
from fake import Win, _side_module
sc = _side_module('sched'); W = Win(); ok = True
def chk(name, cond, got=''):
    global ok; ok &= bool(cond); print(('✔' if cond else '✘ 失敗'), name, '' if cond else got)
def rep(frm, app, acts, idle=None, **kw):
    d = {'v': 2, 'from': frm, 'app': app, 'ver': 'V1', 'actions': [dict({'kind': 'compute', 'label': a[0]}, id=a[0], state=a[1], **(a[2] if len(a) > 2 else {})) for a in acts]}
    if idle is not None: d['idle_s'] = idle
    d.update(kw); return sc.ingest(W, d)
SC3 = [('ai_brain', 'run'), ('dance', 'run'), ('to480', 'run', {'kind': 'encode'})]
C = sc.cfg(W)
# 關著：只帶資訊，不控制
chk('設定：先停 SortCut 的跳舞分析（只有 3060）', sc.set_cfg(W, {'holds': {'SortCut/dance@3060': True}})['ok'] and C['holds'].get('SortCut/dance@3060') is True)
r = rep('3060', 'SortCut', SC3, idle=9999)
chk('調度關著：按了先停也不擋（只看）；回答有帶順位、先後、先停', r['enabled'] is False and r['actions']['dance']['go'] is True and r['actions']['dance']['hold'] is True and r['actions']['dance']['tier'] == 1 and r['actions']['dance']['rank'] == 3, r['actions'])
sc.set_cfg(W, {'enabled': True})
r = rep('3060', 'SortCut', SC3, idle=9999)
chk('打開以後：先停的那個不做、寫原因；其他照常', {k: v for k, v in r['actions']['dance'].items() if k not in ('force', 'mode')} == {'go': False, 'share': 0, 'unload': False, 'tier': 1, 'rank': 3, 'hold': True, 'why': '在效能調度按了「先停」'} and r['actions']['ai_brain']['go'] and r['actions']['ai_brain']['share'] == 95 and r['actions']['to480']['go'], r['actions'])
r4 = rep('4080', 'SortCut', SC3, idle=9999)
chk('只停 3060 的：4080 的同一個功能照跑', r4['actions']['dance']['go'] is True and r4['actions']['dance']['hold'] is False and r4['actions']['dance']['share'] == 48, r4['actions'])
chk('被停的排在這套的最後面', [k for k, v in sorted(r['actions'].items(), key=lambda kv: kv[1]['rank'])] == ['ai_brain', 'to480', 'dance'], r['actions'])
sc.set_cfg(W, {'holds': {'SortCut/dance@3060': False}}); r = rep('3060', 'SortCut', SC3, idle=9999)
chk('放行：又可以跑，兩個平分', not C['holds'].get('SortCut/dance@3060') and r['actions']['dance']['force'] and r['actions']['dance']['go'] and r['actions']['dance']['share'] == 48 and r['actions']['ai_brain']['share'] == 48 and r['actions']['dance']['hold'] is False, r['actions'])
# 順位：只改某一台的某個功能
sc.set_cfg(W, {'tiers': {'SortCut/dance@3060': 3}})
r = rep('3060', 'SortCut', SC3, idle=9999); r4 = rep('4080', 'SortCut', SC3, idle=9999)
chk('3060 的跳舞分析調高：高 4：低 1 → 76／19，排第一', r['actions']['dance']['tier'] == 3 and r['actions']['dance']['share'] == 76 and r['actions']['ai_brain']['share'] == 19 and r['actions']['dance']['rank'] == 1 and r['actions']['ai_brain']['rank'] == 2, r['actions'])
chk('4080 的沒有跟著變', r4['actions']['dance']['tier'] == 1 and r4['actions']['dance']['share'] == 48 and r4['actions']['dance']['rank'] == 2, r4['actions'])
chk('整套的順位（沒寫哪一台）照舊可以設，單獨設的優先', sc.set_cfg(W, {'tiers': {'SortCut/dance': 2}})['ok'] and sc._tier(C, 'SortCut', 'dance', '4080') == 2 and sc._tier(C, 'SortCut', 'dance', '3060') == 3 and sc._tier(C, 'SortCut', 'ai_brain', '3060') == 1)
sc.set_cfg(W, {'tiers': {'SortCut/dance': 1}})
# 調高的功能會把整套的 CPU 份量也帶上去（跟別套比）
rt = rep('3060', 'TikLive', [('motion', 'run')], idle=9999); r = rep('3060', 'SortCut', SC3, idle=9999)
chk('SortCut 有一個功能是高：CPU 份量 高 4：TikLive 中 2', r['cpu_share'] == 63 and rep('3060', 'TikLive', [('motion', 'run')], idle=9999)['cpu_share'] == 32, (r['cpu_share'],))
chk('顯示卡：高 4：中 2：低 1', (r['actions']['dance']['share'], rep('3060', 'TikLive', [('motion', 'run')], idle=9999)['actions']['motion']['share'], r['actions']['ai_brain']['share']) == (54, 27, 14), r['actions'])
rep('3060', 'TikLive', [('motion', 'idle')], idle=9999)
# ⚡ 先做這個：只指定某一台的某個功能
sc.set_cfg(W, {'tiers': {'SortCut/dance@3060': 1}})
b = sc.set_boost(W, {'app': 'SortCut', 'action': 'ai_brain', 'machine': '3060', 'minutes': 30})
chk('先做：記下哪一套、哪個功能、哪一台、到幾點', b['ok'] and b['boost']['app'] == 'SortCut' and b['boost']['action'] == 'ai_brain' and b['boost']['machine'] == '3060' and abs(b['boost']['until'] - time.time() - 1800) < 5, b)
r = rep('3060', 'SortCut', SC3, idle=9999)
chk('3060：跳舞分析手上那一段還在跑 → 先叫它停，AI 大腦等它讓出來', r['actions']['dance']['go'] is False and '讓給' in r['actions']['dance']['why'] and r['next_s'] == 2, r['actions'])
r = rep('3060', 'SortCut', [('ai_brain', 'run'), ('dance', 'wait'), ('to480', 'run', {'kind': 'encode'})], idle=9999); r4 = rep('4080', 'SortCut', SC3, idle=9999)
chk('3060：跳舞分析停好了 → AI 大腦先做（拿全部）', r['actions']['ai_brain']['go'] and r['actions']['ai_brain']['share'] == 95 and r['actions']['ai_brain']['rank'] == 1 and r['actions']['dance']['go'] is False and '讓給' in r['actions']['dance']['why'], r['actions'])
chk('4080：不受影響，兩個照樣平分', r4['actions']['ai_brain']['share'] == 48 and r4['actions']['dance']['go'] and r4['actions']['ai_brain']['rank'] == 1, r4['actions'])
sc.set_boost(W, {'off': True}); r = rep('3060', 'SortCut', SC3, idle=9999)
chk('取消先做：恢復', r['actions']['dance']['go'] and r['actions']['dance']['share'] == 48)
b = sc.set_boost(W, {'app': 'SortCut', 'minutes': 30}); r4 = rep('4080', 'SortCut', SC3, idle=9999)
chk('舊的「整套絕對優先」照舊（沒指定功能、沒指定哪一台）', b['boost']['action'] is None and b['boost']['machine'] is None and r4['actions']['ai_brain']['go'] and r4['actions']['dance']['go'], r4['actions'])
sc.set_boost(W, {'off': True})
# 鎖定最高的（1060 的錄影）不能被停
sc.set_cfg(W, {'holds': {'TikLive/record@1060': True}}); r1 = rep('1060', 'TikLive', [('record', 'run', {'kind': 'cpu'})], idle=5)
chk('1060 的錄影：按了先停也沒用（鎖定最高）', r1['actions']['record']['go'] is True and r1['actions']['record']['hold'] is False, r1['actions'])
sc.set_cfg(W, {'holds': {'TikLive/record@1060': False}})
# CPU 類的功能也可以停
sc.set_cfg(W, {'holds': {'SortCut/to480@3060': True}}); r = rep('3060', 'SortCut', [('to480', 'run', {'kind': 'encode'})], idle=9999)
chk('用 CPU 的功能也停得住', r['actions']['to480']['go'] is False and r['actions']['to480']['hold'] is True and r['next_s'] == 2, r)
sc.set_cfg(W, {'holds': {'SortCut/to480@3060': False}})
# 亂填的不收
n0 = json.dumps(C['tiers'], sort_keys=True) + json.dumps(C['holds'])
for bad in ({'holds': {'SortCut/dance': True}}, {'holds': {'SortCut/*@3060': True}}, {'holds': {'a b/c@d': True}}, {'tiers': {'SortCut/dance@30 60': 3}}, {'tiers': {'SortCut/dance@3060': 'x'}}, {'tiers': {'SortCut/dance@': 3}}, {'holds': 'x'}):
    sc.set_cfg(W, bad)
chk('格式不對的順位／先停一律不收', json.dumps(C['tiers'], sort_keys=True) + json.dumps(C['holds']) == n0, (C['tiers'], C['holds']))
# 畫面讀的狀態
sc.set_cfg(W, {'holds': {'SortCut/dance@3060': True}, 'tiers': {'SortCut/ai_brain@3060': 3}}); sc.set_boost(W, {'app': 'SortCut', 'action': 'to480', 'machine': '3060', 'minutes': 60})
rep('3060', 'SortCut', SC3, idle=9999); s = sc.state(W, can=True)
A3 = {x['id']: x for a in s['machines']['3060']['apps'] if a['app'] == 'SortCut' for x in a['actions']}; A4 = {x['id']: x for a in s['machines']['4080']['apps'] if a['app'] == 'SortCut' for x in a['actions']}
chk('畫面：3060 那一格看得到先停、先做、順位', A3['dance']['hold'] is True and A3['to480']['boost'] is True and A3['ai_brain']['tier'] == 3 and A3['dance']['go'] is False, A3)
chk('畫面：4080 那一格沒有被改到', A4['dance']['hold'] is False and A4['to480']['boost'] is False and A4['ai_brain']['tier'] == 1, A4)
chk('畫面：上面那一行的先做有寫哪一台', s['boost']['machine'] == '3060' and s['boost']['action'] == 'to480')
sc.set_boost(W, {'off': True}); sc.set_cfg(W, {'holds': {'SortCut/dance@3060': False}, 'tiers': {'SortCut/ai_brain@3060': 1}})
# 熱更新那幾秒：舊格式的快取（沒有 hold／rank）也不出錯
c = sc.calc(W, 0.0)
for v in c['act'].values():
    for k in ('hold', 'boost', 'rank'): v.pop(k, None)
c['t'] = time.time(); sc.st(W)['calc'] = c
try:
    A0 = sc.calc(W, 3.0); DA = {'tier': 2, 'rank': 99, 'hold': False, 'why': ''}
    g = A0['act'].get(('3060', 'SortCut', 'dance')); okk = (g.get('rank', 99) == 99 and g.get('hold', False) is False); s2 = sc.state(W)
    chk('舊格式的快取：回答和畫面都不出錯', okk and s2['ok'])
except Exception as ex: chk('舊格式的快取：回答和畫面都不出錯', False, repr(ex))
sc.st(W)['calc'] = None

# ── 公版客戶端 REV 3：對真的中央
cl = _side_module('sched_client'); chk('公版客戶端是 REV 4、SPEC 還是 3', cl.REV == 4 and cl.SPEC == 3 and sc.SPEC == 3)
acts = [{'id': 'dance', 'label': '跳舞分析', 'kind': 'compute', 'state': 'wait'}, {'id': 'ai_brain', 'label': 'AI 大腦', 'kind': 'compute', 'state': 'run'}, {'id': 'to480', 'label': '轉 480p', 'kind': 'encode', 'state': 'idle'}]
D = cl.Dispatch('SortCut', 'V1', ['http://x:9061'], sc.key(W), lambda: acts, machine='3060', idle_fn=lambda: 9999)
D._post = lambda url, obj, timeout=4: sc.ingest(W, obj)
chk('還沒連上：照原本的順序、順位當成中、沒有先停', D.order(['to480', 'dance', 'ai_brain']) == ['to480', 'dance', 'ai_brain'] and D.tier('dance') == 2 and D.rank('dance') == 99 and not D.held('dance') and D.reason('dance') == '')
D.step()
chk('連上、同順位：照它自己列的順序（dance → ai_brain → to480）', D.mode() == 'central' and D.order(['to480', 'ai_brain', 'dance']) == ['dance', 'ai_brain', 'to480'] and D.tier('dance') == 1, [D.rank(i) for i in ('dance', 'ai_brain', 'to480')])
sc.set_cfg(W, {'tiers': {'SortCut/to480@3060': 3}}); D.step()
chk('使用者把轉 480p 調高：它排第一', D.order(['dance', 'ai_brain', 'to480']) == ['to480', 'dance', 'ai_brain'] and D.tier('to480') == 3)
sc.set_boost(W, {'app': 'SortCut', 'action': 'ai_brain', 'machine': '3060', 'minutes': 30}); D.step()
chk('使用者按「先做 AI 大腦」：它排第一，跳舞分析被叫讓', D.order(['dance', 'ai_brain', 'to480'])[0] == 'ai_brain' and D.go('ai_brain') and not D.go('dance') and '讓給' in D.reason('dance'), (D.order(['dance', 'ai_brain', 'to480']), D.reason('dance')))
sc.set_boost(W, {'off': True}); sc.set_cfg(W, {'holds': {'SortCut/dance@3060': True}}); D.step()
chk('使用者按「先停跳舞分析」：held、go 都對，排最後，原因拿得到', D.held('dance') and not D.go('dance') and D.order(['dance', 'ai_brain', 'to480'])[-1] == 'dance' and '先停' in D.reason('dance') and D.go('ai_brain'))
chk('wait_go：被停的時候不會放行（等到取消）', D.wait_go('dance', timeout=0.6, poll=0.1) is False)
sc.set_cfg(W, {'holds': {'SortCut/dance@3060': False}}); D.step(); chk('放行以後：wait_go 馬上回 True', D.wait_go('dance', timeout=1, poll=0.1) is True and not D.held('dance'))
sc.set_cfg(W, {'enabled': False}); D.step()
chk('調度關掉（只看）：全部回到原本的樣子', D.mode() == 'view' and D.go('dance') and D.order(['to480', 'dance']) == ['to480', 'dance'] and D.tier('to480') == 2 and not D.held('dance'))
src = open('/home/claude/tiklive/app/sched_client.py', encoding='utf-8').read()
chk('公版客戶端還是只用內建的東西、裡面沒有網址和金鑰', 'import hashlib, hmac, json, os, re, socket, subprocess, threading, time, urllib.error, urllib.request' in src and 'tail0example' not in src and len(src.splitlines()) < 260)
print('全部通過' if ok else '有失敗')
