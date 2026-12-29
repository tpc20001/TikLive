# V1.5.62：①YouTube 舊場次：休息時不清「影片不見了」的記號 ②借用空間：真正的磁碟代號；幫手版不跳
exec(open('/home/claude/hx2/load.py').read())
import time, types, shutil, pathlib, collections, subprocess, json, re
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else g)
h2 = app._side_module('hlp2')
GONE = 'YouTube 沒下載成功（影片不見了）：ERROR: [youtube] xxxxxxxxxxx: Video unavailable'
BOT = 'YouTube 沒下載成功（被 YouTube 擋下來）：ERROR: [youtube] xxxxxxxxxxx: Sign in to confirm'
NET = 'YouTube 沒下載成功（網路不通）：ERROR: timed out'
class H: pass
def mk():
    h = H(); h.__dict__['_hlp_s'] = {}; h.logs = []; h._jh_log = lambda t: h.logs.append(t); return h, h.__dict__['_hlp_s']
def bad(h, S, sid, err): S['last_err'] = err; return h2._yt_bad(h, sid, 'u')
nxt = lambda S, sid: not (time.time() - (S.get('yt_fl') or {}).get(sid, 0) < 86400)      # hlp2._ai_next 裡挑下一場用的那一條（4080 的線）
# 照 12/25 LOG 的順序：05:14 一部不見了 → 中間都成功 → 05:55 被擋（V1.5.63 起：第一部被擋就停）
h, S = mk(); now = time.time()
bad(h, S, 7658, GONE); S['yt_bad'] = 0                                           # 中間有成功的（yt_one 會歸零）
bad(h, S, 6762, BOT)
chk('被擋 → 馬上休息（V1.5.63）', float(S.get('yt_off') or 0) > time.time() + 1700 and S['yt_bad'] == 0, S)
chk('休息中：全部先不試', not any(h2.yt_ok(S, s) for s in (7658, 6762, 1)))
S['yt_off'] = 0                                                                   # 休息完了
chk('休息完：被擋的那部馬上可以再試', h2.yt_ok(S, 6762) and nxt(S, 6762), S.get('yt_fl'))
chk('休息完：影片不見了的不再去試（以前休息完第一部又去試同一部）', not (h2.yt_ok(S, 7658) or nxt(S, 7658)), S.get('yt_fl'))
chk('沒試過的照常', h2.yt_ok(S, 5000) and nxt(S, 5000))
fl = S['yt_fl']; chk('不見了的記到大約一個星期後', 6.9 * 86400 < fl[7658] + 86400 - time.time() < 7.1 * 86400, fl)
chk('原因有分開記', S['yt_err'] == {'影片不見了': 1, '被 YouTube 擋下來': 1}, S.get('yt_err'))
# 剛好連著 4 部都被下架：以前會 休息 → 再試同樣 4 部 → 再休息，永遠卡住
h, S = mk()
for sid in (11, 12, 13, 14): bad(h, S, sid, GONE)
chk('連 4 部不見了：休息一次', S.get('yt_off', 0) > time.time() + 7000)
S['yt_off'] = 0
chk('休息完這 4 部都跳過，會往下一場做（不會卡住）', not any(nxt(S, s) or h2.yt_ok(S, s) for s in (11, 12, 13, 14)) and nxt(S, 15))
# 網路壞掉：休息完全部再試（跟以前一樣）
h, S = mk()
for sid in (21, 22, 23, 24): bad(h, S, sid, NET)
S['yt_off'] = 0; chk('網路不通 4 部：休息完全部可以再試', all(h2.yt_ok(S, s) for s in (21, 22, 23, 24)) and S['yt_fl'] == {}, S.get('yt_fl'))
# 沒到 4 部：隔一天再試（跟以前一樣）
h, S = mk(); bad(h, S, 31, NET)
chk('單獨一部網路不通：今天先不試、沒有休息', not h2.yt_ok(S, 31) and not S.get('yt_off'))
S['yt_fl'][31] = time.time() - 90000; chk('過了一天：可以再試', h2.yt_ok(S, 31) and nxt(S, 31))

# ── 借用空間
G = app.__dict__; DU = collections.namedtuple('DU', 'total used free')
class WP(pathlib.PureWindowsPath):                                               # 在 Linux 上假裝 Windows 的路徑（只在這個測試）
    def read_text(self, *a, **k): raise FileNotFoundError(str(self))
    def resolve(self): return self
    def exists(self): return False
old = {k: G.get(k) for k in ('Path', 'PACKAGE_ROOT', '_PerfInfo', '_merge_queue', '_core_module')}; odu = shutil.disk_usage
FREE = {}; JD = ['']
def run(root, role, free):
    G['Path'] = WP; G['PACKAGE_ROOT'] = root
    G['_PerfInfo'] = type('PI', (), {'get': staticmethod(lambda: types.SimpleNamespace(disks=[{'letters': ['C:'], 'kind': 'SSD'}, {'letters': ['F:'], 'kind': 'SSD'}], hist=[]))})
    G['_merge_queue'] = lambda: {'waiting': []}; G['_core_module'] = lambda: types.SimpleNamespace(DATA_ROOT='')
    FREE.clear(); FREE.update(free); shutil.disk_usage = lambda p: DU(1000e9, 1000e9 - FREE[str(p)[:2].upper()], FREE[str(p)[:2].upper()])
    W = object.__new__(app.MainWindow); W._dka_h = {}; W.video_root = lambda: 'E:\\v'
    W.sysmon = types.SimpleNamespace(data={'disks': {'C:\\': {}, 'F:\\': {}, 'E:\\': {}}})
    W._ovf_set_dir = lambda: ''; W._dka_slope = lambda a, b: None; W.cfg = lambda k, d=None: {'rec.ssd_min_free': 60, 'emg.show': False}.get(k, d)
    W._ovf_st = lambda: {}; W._ovf_dir = lambda: None; W._hlp_role = lambda: role; W._hlp_jdir = lambda: WP(JD[0] or (root + '\\_DB_SSD\\helper_jobs'))
    try: return W._lend_info(), W
    finally:
        for k, v in old.items(): G[k] = v
        shutil.disk_usage = odu
I, W = run('F:\\TikLiveMonitor', 'light', {'C:': 540e9, 'F:': 59e9, 'E:': 500e9})
print('   幫手版（4080 的情況）：', I['need'], I['why'], I['cd'], [(c['d'], round(c['free'] / 1e9)) for c in I['cand']])
chk('幫手版、裝在 F 槽、剩 59 GB：不跳提醒', I['need'] is False and I['helper'] is True and I['cd'] == 'F')
chk('說明寫的是 F 槽，不是 C 槽', len(I['why']) == 1 and '（F 槽）剩 59 GB' in I['why'][0] and 'C 槽' not in I['why'][0] and '幫手版' in I['why'][0] and '20 GB' in I['why'][0] and '50 GB' in I['why'][0], I['why'])
G['Path'] = WP
I2, W = run('F:\\TikLiveMonitor', 'light', {'C:': 540e9, 'F:': 59e9, 'E:': 500e9, 'D:': 33e9})
chk('（沒設暫存資料夾：收檔那一顆就是程式那一顆）', '（F 槽）剩 59 GB' in I2['why'][0], I2['why'])
chk('可以借的硬碟清單裡的 C: 是真的 C（540 GB）', [(c['d'], round(c['free'] / 1e9)) for c in I['cand']] == [('C:', 540)], I['cand'])
JD[0] = 'D:\\stage\\TikLive_helper_jobs'; I3, W = run('F:\\TikLiveMonitor', 'light', {'C:': 540e9, 'F:': 59e9, 'E:': 500e9, 'D:': 33e9}); JD[0] = ''
chk('有設暫存資料夾（在 D 槽）：寫的是 D 槽剩多少', '（D 槽）剩 33 GB' in I3['why'][0] and I3['need'] is False, I3['why'])
I, W = run('C:\\TikLiveMonitor', '', {'C:': 59e9, 'F:': 300e9, 'E:': 500e9})
print('   錄影那台（1060 的情況）：', I['need'], I['why'][:1], I['cd'])
chk('錄影那台、裝在 C 槽、剩 59 GB：照舊提醒，字跟以前一模一樣', I['need'] is True and I['helper'] is False and I['cd'] == 'C' and I['why'][0] == 'C 槽（錄影暫存）剩 59 GB，安全值 60 GB' and '低於安全值' in I['why'][-1], I['why'])
I, W = run('C:\\TikLiveMonitor', '', {'C:': 400e9, 'F:': 300e9, 'E:': 500e9})
chk('錄影那台空間夠：不提醒', I['need'] is False and I['why'] == ['C 槽（錄影暫存）剩 400 GB，安全值 60 GB'], I['why'])
I, W = run('F:\\TikLiveMonitor', '', {'C:': 400e9, 'F:': 59e9, 'E:': 500e9})
chk('錄影那台如果裝在 F 槽：寫 F 槽', I['need'] is True and I['why'][0] == 'F 槽（錄影暫存）剩 59 GB，安全值 60 GB' and I['cd'] == 'F', I['why'])
# 狀態列那一句
msgs = []; W2 = object.__new__(app.MainWindow); W2._lend_info = lambda: {'need': True, 'snoozed': False, 'using': '', 'cand': [{'d': 'C:', 'ok': True}], 'why': ['F 槽（錄影暫存）剩 59 GB，安全值 60 GB'], 'cd': 'F'}
W2._ui_call = types.SimpleNamespace(emit=lambda f: None); W2._wd_log = lambda t: msgs.append(t); W2._ovf_set_dir = lambda: ''
W2._lend_tick(); chk('狀態列的提醒也寫真正的磁碟', msgs and msgs[0].startswith('借用空間：⚠ F 槽空間不夠：F 槽（錄影暫存）剩 59 GB'), msgs)
W2._lend_info = lambda: {'need': False, 'snoozed': False, 'using': '', 'cand': [], 'why': [], 'cd': 'F', 'helper': True}; W2.__dict__.pop('_lend_note_t', None); msgs.clear(); W2._lend_tick()
chk('幫手版：狀態列不提醒', msgs == [])
# 網頁那一行
src = open('/home/claude/tiklive/app/webphone_page.py', encoding='utf-8').read().split('\n')
i0 = [k for k, x in enumerate(src) if x.startswith('const lendE=')][0]; i1 = [k for k, x in enumerate(src) if x.startswith('async function lendPost')][0]
js = '\n'.join(src[i0:i1]) + """
const o=(d,p)=>lendHtml(d,p).replace(/<[^>]+>/g,"|");
console.log(JSON.stringify([o({need:true,cd:"F",why:["F 槽（錄影暫存）剩 59 GB，安全值 60 GB"],cand:[]},false),o({need:false,cd:"C",why:[],cand:[]},true),o({need:false,helper:true,cd:"F",why:["這台是幫手版"],cand:[{d:"C:",kind:"SSD",free:540e9,per_day:0,ok:true,lend:400e9}]},true),o({need:true,why:[],cand:[]},false),o({need:true,cd:"<b>",why:[],cand:[]},false)]));
"""
r = subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=30); out = json.loads(r.stdout) if r.returncode == 0 else [r.stderr[-300:]] * 5
chk('網頁：F 槽不夠', 'F 槽空間不夠' in out[0] and 'C 槽' not in out[0], out[0][:120])
chk('網頁：C 槽夠用', 'C 槽空間現在夠用' in out[1], out[1][:120])
chk('網頁：幫手版不用借', '這台是幫手版（不錄影），不用借空間' in out[2] and '空間不夠' not in out[2], out[2][:160])
chk('網頁：舊版伺服器沒給磁碟代號 → 照舊寫 C 槽', 'C 槽空間不夠' in out[3], out[3][:120])
chk('網頁：怪字不會變成標籤', '&lt; 槽空間不夠' in lendraw if (lendraw := subprocess.run(['node', '-e', '\n'.join(src[i0:i1]) + '\nconsole.log(lendHtml({need:true,cd:"<b>",why:[],cand:[]},false))'], capture_output=True, text=True, timeout=30).stdout) else False, lendraw[:120] if lendraw else '')
print('全部通過' if ok else '有失敗')
