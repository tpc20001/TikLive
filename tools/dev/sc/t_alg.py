import sys, time, json; sys.path.insert(0, '/home/claude/hx2/sc'); import fake
from fake import Win, _side_module
sc = _side_module('sched'); W = Win(); ok = True
def chk(name, cond, got=''):
    global ok; ok &= bool(cond); print(('✔' if cond else '✘ 失敗'), name, '' if cond else got)
def rep(frm, app, acts, idle=None, **kw):
    d = {'v': 2, 'from': frm, 'app': app, 'ver': 'V1', 'actions': [dict({'kind': 'compute', 'label': a[0]}, id=a[0], state=a[1], **(a[2] if len(a) > 2 else {})) for a in acts]}
    if idle is not None: d['idle_s'] = idle
    d.update(kw); return sc.ingest(W, d)
C = sc.cfg(W)
r = rep('3060', 'TikLive', [('ai_dance', 'run')], idle=5)
def core(d): return {k: d[k] for k in ('go', 'share', 'unload')}      # V1.5.66 回答多了 tier／rank／hold／why，舊的檢查只比原本三樣
chk('關著（只看）：誰都不受控', r['enabled'] is False and core(r['actions']['ai_dance']) == {'go': True, 'share': 100, 'unload': False} and r['cpu_share'] == 100, r)
sc.set_cfg(W, {'enabled': True})
r = rep('3060', 'TikLive', [('ai_dance', 'run')], idle=5)
chk('有人用 → 留 20，只有一套 → 80', r['reserve_now'] == 20 and r['actions']['ai_dance']['share'] == 80 and r['cpu_share'] == 80, r)
r = rep('3060', 'TikLive', [('ai_dance', 'run')], idle=3600)
chk('沒人用 → 留 5，拿 95', r['reserve_now'] == 5 and r['actions']['ai_dance']['share'] == 95, r)
rs = rep('3060', 'SortCut', [('ai_brain', 'run'), ('to480', 'run', {'kind': 'encode'})]); r = rep('3060', 'TikLive', [('ai_dance', 'run')], idle=3600)
chk('TikLive 中＋SortCut 低 → 63／32（規格的例子）', r['actions']['ai_dance']['share'] == 63 and rs['actions']['ai_brain']['share'] == 32 and rs['actions']['to480']['go'], (r, rs))
chk('CPU 也照順位：63／32', r['cpu_share'] == 63 and rs['cpu_share'] == 32, (r['cpu_share'], rs['cpu_share']))
rep('3060', 'SortCut', [('ai_brain', 'idle')]); r = rep('3060', 'TikLive', [('ai_dance', 'run')], idle=3600)
chk('SortCut 停了 → TikLive 下一次回報就拿回 95', r['actions']['ai_dance']['share'] == 95, r)
# 要整張卡（ComfyRemote 高）
rc = rep('3060', 'ComfyRemote', [('gen_video', 'wait', {'exclusive': True})]); r = rep('3060', 'TikLive', [('ai_dance', 'run')], idle=3600)
chk('整張卡來了：TikLive 被叫停＋卸模型、2 秒回報', core(r['actions']['ai_dance']) == {'go': False, 'share': 0, 'unload': True} and r['next_s'] == 2, r)
chk('別人還在跑 → 它先等', rc['actions']['gen_video']['go'] is False, rc)
r = rep('3060', 'TikLive', [('ai_dance', 'wait')], idle=3600); rc = rep('3060', 'ComfyRemote', [('gen_video', 'wait', {'exclusive': True})])
chk('TikLive 停好了 → 它可以跑、拿 95', core(rc['actions']['gen_video']) == {'go': True, 'share': 95, 'unload': False}, rc)
rc = rep('3060', 'ComfyRemote', [('gen_video', 'run', {'exclusive': True})]); r = rep('3060', 'TikLive', [('ai_dance', 'wait')], idle=3600)
chk('它在跑的時候 TikLive 繼續等', r['actions']['ai_dance']['go'] is False, r)
rep('3060', 'ComfyRemote', [('gen_video', 'idle', {'exclusive': True})]); r = rep('3060', 'TikLive', [('ai_dance', 'wait')], idle=3600)
chk('它做完 → TikLive 拿回來', core(r['actions']['ai_dance']) == {'go': True, 'share': 95, 'unload': False}, r)
# 快做完的先做完（eta_s）
rep('3060', 'TikLive', [('ai_dance', 'run', {'eta_s': 100})], idle=3600); rc = rep('3060', 'ComfyRemote', [('gen_video', 'wait', {'exclusive': True})])
sc.st(W)['yield']['3060']['t'] -= 30; sc.st(W)['calc'] = None; rc = rep('3060', 'ComfyRemote', [('gen_video', 'wait', {'exclusive': True})])
chk('說還要 100 秒 → 過了 30 秒還等它', rc['actions']['gen_video']['go'] is False, rc)
sc.st(W)['yield']['3060']['t'] -= 90; rc = rep('3060', 'ComfyRemote', [('gen_video', 'wait', {'exclusive': True})])
chk('超過它說的時間 → 不等了', rc['actions']['gen_video']['go'] is True, rc)
rep('3060', 'ComfyRemote', [('gen_video', 'idle', {'exclusive': True})])
# 整張卡但順位低
sc.set_cfg(W, {'tiers': {'ComfyRemote/gen_video': 1}})
rep('3060', 'TikLive', [('ai_dance', 'run')], idle=3600); rc = rep('3060', 'ComfyRemote', [('gen_video', 'wait', {'exclusive': True})]); r = rep('3060', 'TikLive', [('ai_dance', 'run')], idle=3600)
chk('整張卡但順位比較低 → 排隊，TikLive 照跑', rc['actions']['gen_video']['go'] is False and core(r['actions']['ai_dance']) == {'go': True, 'share': 95, 'unload': False}, (rc, r))
S = sc.state(W); a = [x for ap in S['machines']['3060']['apps'] if ap['app'] == 'ComfyRemote' for x in ap['actions']][0]
chk('畫面寫「等 TikLive」', a['why'] == '等 TikLive' and a['tier'] == 1, a)
sc.set_cfg(W, {'tiers': {'ComfyRemote/gen_video': 3}}); rep('3060', 'ComfyRemote', [('gen_video', 'idle', {'exclusive': True})])
# 絕對優先
sc.set_boost(W, {'app': 'SortCut', 'minutes': 60}); r = rep('3060', 'TikLive', [('ai_dance', 'run')], idle=3600)
chk('絕對優先的那套沒工作 → 別人照常', r['actions']['ai_dance']['go'] and r['actions']['ai_dance']['share'] == 95 and r['boost']['app'] == 'SortCut', r)
rs = rep('3060', 'SortCut', [('ai_brain', 'wait')]); r = rep('3060', 'TikLive', [('ai_dance', 'run')], idle=3600)
chk('它一送工作 → 別人讓開、CPU 降到 5', r['actions']['ai_dance']['go'] is False and r['cpu_share'] == 5, r)
r = rep('3060', 'TikLive', [('ai_dance', 'wait')], idle=3600); rs = rep('3060', 'SortCut', [('ai_brain', 'wait')])
chk('它拿整張卡', core(rs['actions']['ai_brain']) == {'go': True, 'share': 95, 'unload': False} and rs['cpu_share'] == 95, rs)
C['boost']['until'] = time.time() - 1; sc.st(W)['calc'] = None; r = rep('3060', 'TikLive', [('ai_dance', 'wait')], idle=3600)
chk('時間到自動取消，回到照順位', r['boost'] is None and r['actions']['ai_dance']['go'] and r['actions']['ai_dance']['share'] == 63, r)
rep('3060', 'SortCut', [('ai_brain', 'idle')])
# 1060 鎖定最高
r1 = rep('1060', 'TikLive', [('record', 'run', {'kind': 'cpu'}), ('stt', 'run')], idle=3600, use={'cap': 40}); rs = rep('1060', 'SortCut', [('ai_brain', 'run')])
chk('1060 的 TikLive 不受限', core(r1['actions']['stt']) == {'go': True, 'share': 100, 'unload': False} and r1['cpu_share'] == 100, r1)
chk('1060 上別套：跟 TikLive 說的上限取小的（40）', rs['actions']['ai_brain']['share'] == 40 and rs['cpu_share'] == 40, rs)
sc.set_boost(W, {'app': 'SortCut', 'minutes': 30}); r1 = rep('1060', 'TikLive', [('record', 'run', {'kind': 'cpu'}), ('stt', 'run')], idle=3600, use={'cap': 40})
chk('絕對優先也壓不到 1060 的 TikLive', r1['actions']['stt']['go'] and r1['cpu_share'] == 100, r1); sc.set_boost(W, {'off': True})
# 代為回報（3060 派到 4080）
rc = rep('3060', 'ComfyRemote', [('gen_video', 'run', {'exclusive': True, 'machine': '4080'})]); r4 = rep('4080', 'TikLive', [('yt_old', 'run')], idle=3600)
S = sc.state(W); chk('派到 4080 的工作歸在 4080 底下、寫是 3060 派的', any(a['app'] == 'ComfyRemote' and a['from'] == '3060' for a in S['machines']['4080']['apps']) and r4['actions']['yt_old']['go'] is False, S['machines']['4080']['apps'])
rep('3060', 'ComfyRemote', [('gen_video', 'idle', {'exclusive': True, 'machine': '4080'})])
# 20 秒沒回報
rep('4080', 'SortCut', [('ai_brain', 'run')]); sc.st(W)['rep'][('4080', 'SortCut')]['t'] -= 25; sc.st(W)['calc'] = None; r4 = rep('4080', 'TikLive', [('yt_old', 'run')], idle=3600)
S = sc.state(W); a = [x for x in S['machines']['4080']['apps'] if x['app'] == 'SortCut'][0]
chk('20 秒沒回報 → 份量讓出來、畫面變灰但動作還列著', r4['actions']['yt_old']['share'] == 95 and a['on'] is False and a['actions'][0]['id'] == 'ai_brain', (r4, a))
# 隱私、亂七八糟的輸入
r = sc.ingest(W, {'from': '3060', 'app': 'X<script>', 'actions': [{'id': 'a b/../c', 'label': '<img src=x onerror=1>', 'note': '@secret_user 第2場', 'state': 'run', 'prog': 'abc'}, {'id': 'b', 'note': 'C:\\Users\\a\\b.mp4'}, {'id': 'c', 'note': '第 2/5 段 40%'}, 'junk'], 'sys': {'cpu': 'x', 'vram': [1, 0], 'disk': 'zzz'}, 'idle_s': -5})
S = sc.state(W); a = [x for x in S['machines']['3060']['apps'] if x['app'] == 'Xscript'][0]['actions']
chk('怪字濾掉、有帳號或路徑樣子的說明整個不要、正常的進度留著', [x['id'] for x in a] == ['ab..c'.replace('.', ''), 'b', 'c'] and '<' not in a[0]['label'] and a[0]['note'] == '' and a[1]['note'] == '' and a[2]['note'] == '第 2/5 段 40%', a)
chk('狀態裡沒有金鑰', sc.key(W) not in json.dumps(S), '')
chk('壞的輸入不會出錯', sc.ingest(W, None)['ok'] is False and sc.ingest(W, {'from': '', 'app': ''})['ok'] is False and sc.set_cfg(W, {'tiers': {'../x': 9}, 'floor': 0, 'locked_top': []})['ok'] is False and C['floor'] == 5)
print('全部通過' if ok else '有失敗')
