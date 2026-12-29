# V1.5.64：🧾 還留在硬碟的原檔——每一場為什麼還沒刪；要跟「原檔保留期限」（_ret_tick）真的會做的一模一樣
exec(open('/home/claude/hx2/load.py').read())
import time, types, threading, json, subprocess, tempfile
from datetime import datetime
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else g)
kl = app._side_module('keeplist'); now = time.time(); DAY = 86400; G1 = 10 ** 9
iso = lambda d: datetime.fromtimestamp(now - d * DAY).isoformat()
# 場次：sid → (主播, 下播幾天前 或 None, 檔案)
SES = {1: ('s_user', 0.1), 2: ('s_user', 30), 3: ('s_user', 40), 4: ('s_user', 41), 5: ('nog', 50), 6: ('s_user', 12), 7: ('s_user', 3), 8: ('a_user', 9), 9: ('a_user', 1), 10: ('a_user', 1), 11: ('a_user', 60),
       12: ('a_user', 55), 13: ('a_user', 70), 14: ('b_user', 20), 15: ('b_user', 3), 16: ('x_user', 80), 17: ('f_user', 5), 18: ('b_user', None), 19: ('b_user', 20), 20: ('s_user', 12), 21: ('b_user', 20), 22: ('b_user', 20)}
VI = {s: [f'R:\\v\\session_{s}_a.mp4', f'R:\\v\\session_{s}_b.mp4'] if s != 22 else [f'R:\\v\\session_22.jpg'] for s in SES}
VI[6] = ['R:\\v\\session_6.mp4', 'E:\\old\\session_6_2.mp4']
SZ = {p: 2 * G1 for ps in VI.values() for p in ps}
RULE = {'s_user': ('S', 1, 1), 'a_user': ('A', 1, 0), 'b_user': ('B', 0, 1), 'x_user': ('X', 0, 1), 'f_user': ('F', 0, 1)}
Q = [{'sid': 6, 'state': 'ready', 'ready_t': now - 10 * DAY, 'url': 'u'}, {'sid': 7, 'state': 'ready', 'ready_t': now - 2 * DAY, 'url': 'u'}, {'sid': 8, 'state': 'ready', 'ready_t': now - 8 * DAY, 'url': 'u'},
     {'sid': 9, 'state': 'up'}, {'sid': 10, 'state': 'proc'}, {'sid': 11, 'state': 'wait'}, {'sid': 12, 'state': 'skip', 'err': '檔案不見了（已經刪除或轉出），不傳'}, {'sid': 19, 'state': 'wait'},
     {'sid': 20, 'state': 'ready', 'ready_t': now - 10 * DAY, 'url': 'u'}, {'sid': 2, 'state': 'ready', 'ready_t': now - 25 * DAY, 'url': 'u'}, {'sid': 3, 'state': 'ready', 'ready_t': now - 30 * DAY, 'url': 'u'}]
W = object.__new__(app.MainWindow); W.__dict__['_vb_idx'] = {'sz': SZ}
W._vb_index = lambda fresh=False: VI; W._grade_rule_of = lambda: RULE; W._sid_users = lambda sids: {s: SES[s][0] for s in sids}
W._busy_session_ids = lambda: [1]; W._hlf_sids = lambda: {2: 1}; W._snote_all = lambda: {'3': {'lv': 2}, '4': {'lv': 1}, '21': {'lv': -1}}
W._yt_q = lambda: {'items': Q}; W._yt_ready_sids = lambda include_restored=True: [x['sid'] for x in Q if x['state'] == 'ready']
def web_db(sql, args=()):
    rows = []
    for s in args:
        d = SES[int(s)][1]
        if 'ended_at IS NOT NULL' in sql:
            if d is not None: rows.append((s, iso(d)))
        else: rows.append((s, (now - (d or 0) * DAY - 7200) if d is not None else None, iso(d) if d is not None else None))
    return rows
W._web_db = web_db; CFG = {'ret.be_days': 14, 'ret.yt_keep_days': 7, 'ret.on': True, 'yt.hold_auto': True}; W.cfg = lambda k, d=None: CFG.get(k, d)
W._ret_days_eff = lambda: {'S': 7, 'A': 0, 'B': 14, 'X': None, 'F': 0}
W._yt_blk = lambda: {'v': {'vidX': {'sid': 20, 'why': '版權封鎖'}}}
W._yt_hold_load = lambda: {'items': [{'sid': 20, 'size': 3 * G1, 'dst': 'R:\\h\\a.mp4'}, {'sid': 99, 'size': 1 * G1, 'dst': 'R:\\h\\b.mp4'}]}
W.streamer_names = {'s_user': '小 S', 'a_user': '阿 A', 'b_user': '小 B'}
type(W).RV_GN = property(lambda self: {'S': 'S 級', 'A': 'A 級', 'B': 'B 級', 'X': '自訂 X', 'F': 'F 要刪'}) if False else type(W).RV_GN
W._rv_gdefs = lambda: [{'k': 'S', 'n': 'S 級'}, {'k': 'A', 'n': 'A 級'}, {'k': 'B', 'n': 'B 級'}, {'k': 'X', 'n': '自訂 X'}, {'k': 'F', 'n': 'F 要刪'}]
tmp = Path(tempfile.mkdtemp()); (tmp / '_DB_SSD').mkdir(); app.__dict__['PACKAGE_ROOT'] = tmp
(tmp / '_DB_SSD' / 'sysfiles_R.json').write_text(json.dumps({'d': 'R:', 't': now - 3600, 'mx': {'yt_ok': {'n': 5, 'b': 9 * G1, 'f': {}, 's': []}, 'unk': {'n': 2, 'b': 1 * G1}}}), encoding='utf-8')
r = kl.scan(W); K = {x['sid']: x for x in r['rows']}
want = {1: 'live', 2: 'fav', 3: 'lv2', 4: 'lv1', 5: 'nograde', 6: 'ytdue', 7: 'ytkeep', 8: 'ytdue', 9: 'ytup', 10: 'ytproc', 11: 'ytwait', 12: 'ytbad', 13: 'ytnone', 14: 'bedue', 15: 'bewait', 16: 'forever', 17: 'fgrade', 18: 'noend', 19: 'ytwait', 20: 'ytdue', 21: 'bedue'}
got = {s: K[s]['k'] for s in K}
chk('每一場的原因都對（21 種情況）', got == want, {s: (got.get(s), want[s]) for s in want if got.get(s) != want[s]})
chk('沒有影片檔的場次不列', 22 not in K and r['n'] == 21)
chk('還有幾天寫得出來', abs(K[7]['left'] - 5) < 0.2 and abs(K[15]['left'] - 11) < 0.2 and K[14]['left'] <= 0, (K[7]['left'], K[15]['left']))
chk('沒傳成的原因帶出來；版權被擋有註明', '檔案不見了' in K[12]['ex'] and '版權被擋' in K[20]['ex'])
chk('大小、檔數、在哪顆硬碟', K[14]['b'] == 4 * G1 and K[14]['n'] == 2 and K[14]['dr'] == ['R:'] and K[6]['dr'] == ['E:', 'R:'])
chk('主播名字；沒有名字的寫帳號', K[6]['nick'] == '小 S' and K[16]['nick'] == 'x_user')
chk('最舊的排最前面；沒有日期的排最後', [x['sid'] for x in r['rows']][:3] == [16, 13, 11] and r['rows'][-1]['sid'] == 18, [x['sid'] for x in r['rows']][:5])
o7 = sorted(x['sid'] for x in r['rows'] if x['yt'] == 'ok' and (x['age'] or 0) >= 7)
chk('「YouTube 已經有、超過 7 天還在」＝ 2、3、6、8、20', o7 == [2, 3, 6, 8, 20] and r['old7'] == {'n': 5, 'b': 20 * G1}, (o7, r['old7']))
stay = sorted(k for k, v in r['kinds'].items() if not v['auto'])
chk('不會自己消失的類別', stay == sorted(['fav', 'lv2', 'lv1', 'nograde', 'ytbad', 'ytnone', 'forever', 'noend']), stay)
chk('照月份、照硬碟有加總', sum(m['n'] for m in r['months']) == 21 and {d['d'] for d in r['drives']} == {'R:', 'E:'} and any(m['m'] == '不知道' for m in r['months']))
chk('隔離區：2 個 4 GB，其中版權被擋 1 個 3 GB', r['hold'] == {'n': 2, 'b': 4 * G1, 'blk_n': 1, 'blk_b': 3 * G1}, r['hold'])
chk('沒對上場次的 MP4：讀上次掃描的數字（不重掃）', r['other'] and r['other'][0]['d'] == 'R:' and r['other'][0]['mx']['yt_ok'] == {'n': 5, 'b': 9 * G1}, r['other'])
# 跟真的保留流程對：它這一輪會動的，就是我寫「下一輪」的那些
W._purge_state = lambda: {'running': False}; W._yt_state = lambda: {'del_busy': False}
d = W._ret_tick(dry=True)
due_yt = sorted(s for s, x in K.items() if x['k'] == 'ytdue'); due_be = sorted(s for s, x in K.items() if x['k'] == 'bedue')
chk('跟「原檔保留期限」真的會移的一樣（YouTube 傳好的）', sorted(d['ytnow_l'] + d['yt7_l']) == due_yt, (sorted(d['ytnow_l'] + d['yt7_l']), due_yt))
chk('跟「原檔保留期限」真的會刪的一樣（不傳的等級；22 是測試用的沒有影片檔的場次）', sorted(x for x in d['be_l'] if x != 22) == due_be, (sorted(d['be_l']), due_be))
ln = kl.line(W); print('  ', ln)
chk('LOG 那一行只有數字，沒有主播名字、帳號、檔名', '21 場' in ln and '5 場（20 GB）' in ln and not any(t in ln for t in ('小 S', 's_user', 'session_', '.mp4', 'R:\\')), ln)
W._vb_index = lambda fresh=False: {}; r0 = kl.scan(W); chk('一場都沒有：不出錯', r0['ok'] and r0['n'] == 0 and r0['rows'] == [])
W._vb_index = lambda fresh=False: VI; W._web_db = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('db')); r1 = kl.scan(W)
chk('資料庫問不到：照樣列（日期不明），不出錯', r1['ok'] and r1['n'] == 21 and all(x['t'] == 0 for x in r1['rows']))
# 網頁那一頁：用 node 跑一次畫面的程式（假的 DOM）
src = open('/home/claude/tiklive/app/webphone_page.py', encoding='utf-8').read().split('\n')
i0 = [k for k, x in enumerate(src) if x.startswith('const KEEP=')][0]; i1 = [k for k, x in enumerate(src) if x.startswith('/* TK_V1.0.97 🗑 YouTube 已上傳-刪除隔離區')][0]
W._web_db = web_db; data = kl.scan(W); data['yt'] = {'ok': True, 'v': 3000, 's': 2100, 'pfx': 12, 'chan': 4160, 'r': {'done': {'s': 100, 'v': 150}, 'todo': {'s': 1920, 'v': 2700}}, 'q': {'wait': 40}, 'names': [['done', 'AI 看過了'], ['todo', '還沒給 AI 看（幫手在排的）']]}
js = """
const rvE=s=>String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const DATA=%s; const rvGet=async p=>DATA;
const root={innerHTML:"",onclick:null,querySelector(q){return {oninput:null,value:"",selectionStart:0,focus(){},setSelectionRange(){}};}};
%s
(async()=>{await keepMount(root);const a=root.innerHTML;
 const click=k=>{root.onclick({target:{closest:s=>s==="[data-kf]"?{dataset:{kf:k}}:null}});return root.innerHTML;};
 const cnt=h=>(h.match(/class="keepR"/g)||[]).length;
 const out={first:cnt(a),hasStyle:a.includes("<style>"),old7Label:a.includes("YouTube 已經有、超過 7 天還在"),all:cnt(click("all")),stay:cnt(click("stay")),lv2:cnt(click("lv2")),month:cnt(click("m:"+DATA.rows[0].mo)),warn:(click("stay").match(/keepW no/g)||[]).length,
  txt:click("all").replace(/<style>[\\s\\S]*?<\\/style>/,"").replace(/<[^>]+>/g," ").replace(/\\s+/g," ").slice(0,9000)};
 console.log(JSON.stringify(out));})();
""" % (json.dumps(data, ensure_ascii=False), '\n'.join(src[i0:i1]))
p = subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
o = json.loads(p.stdout) if p.returncode == 0 and p.stdout.strip() else {'err': p.stderr[-600:]}
chk('畫面：一打開先列「YouTube 已經有、超過 7 天還在」的 5 場', o.get('first') == 5 and o.get('hasStyle') and o.get('old7Label'), o)
chk('畫面：全部 21 場；不會自己刪的 8 場（都標黃色）；+2 的 1 場', o.get('all') == 21 and o.get('stay') == 8 and o.get('warn') == 8 and o.get('lv2') == 1, {k: o.get(k) for k in ('all', 'stay', 'warn', 'lv2')})
chk('畫面：照月份點得進去', (o.get('month') or 0) >= 1, o.get('month'))
print('   畫面的字（前面一段）：', (o.get('txt') or '')[:420])
chk('畫面：寫得出原因和規則', all(t in (o.get('txt') or '') for t in ('這一頁只列出來，不會刪', '照原因看', '照月份看', '隔離區', '現在的規則')), (o.get('txt') or '')[:200])
chk('畫面：YouTube 對帳那一塊', all(t in (o.get('txt') or '') for t in ('YouTube 對帳', '3000 部＝2100 場', '頻道上實際： 4160 部', '1148 部這邊沒有紀錄', '還沒給 AI 看（幫手在排的）：1920 場（2700 部）', '還在排隊／上傳／處理的：40 部')), (o.get('txt') or '')[-900:])
# ── YouTube 對帳（V1.5.65）
aid = Path(tempfile.mkdtemp())
W._jh_ai_p = lambda sid: aid / f'{int(sid)}.json'
for s_ in (100, 101): (aid / f'{s_}.json').write_text('{}')
QY = ([{'sid': 100, 'state': 'ready', 'url': 'u', 'k': k} for k in (1, 2, 3)] + [{'sid': 101, 'state': 'ready', 'url': 'u'}] +          # AI 看過：2 場 4 部
      [{'sid': 102, 'state': 'ready', 'url': 'u', 'k': k} for k in (1, 2)] + [{'sid': 103, 'state': 'ready', 'url': 'u'}] +             # 還沒看：2 場 3 部
      [{'sid': 104, 'state': 'ready', 'url': 'u'}] +                                                                                      # Others（主播刪了）
      [{'sid': 105, 'state': 'ready', 'url': 'u'}] +                                                                                      # 原檔還在這台
      [{'sid': 106, 'state': 'ready', 'url': 'u'}] + [{'sid': 107, 'state': 'ready', 'url': 'u'}] + [{'sid': 108, 'state': 'ready', 'url': 'u'}] +   # 唱歌、不用 AI、封存
      [{'sid': 109, 'state': 'ready', 'url': 'u'}] + [{'sid': 110, 'state': 'ready', 'url': 'u'}] +                                      # 不給幫手看、找不到主播
      [{'sid': 111, 'state': 'wait'}, {'sid': 112, 'state': 'up'}, {'sid': 100, 'state': 'ready', 'url': 'u', 'pfx': 1}, {'sid': 113, 'state': 'skip', 'err': 'x'}])
W._yt_q = lambda: {'items': QY}
UU = {100: 'a', 101: 'a', 102: 'a', 103: 'b', 105: 'a', 106: 'sing_u', 107: 'noai_u', 108: 'pz_u', 109: 'a'}
W._web_db = lambda sql, args=(): [(s_, UU[int(s_)]) for s_ in args if int(s_) in UU]
ex = tmp / 'x105.mp4'; ex.write_bytes(b'0')
W._vb_index = lambda fresh=False: {105: [str(ex)], 102: [str(tmp / 'gone.mp4')]}
W._jh_S = lambda: {'nohlp': {'109'}}; W._noai = lambda: {'noai_u'}; W._jh_pz = lambda: {'pz_u'}; W._jh_sgu = lambda: {'sing_u'}
W._others = lambda: {'104': {'u': 'deleted_u', 'name': '刪掉的'}}; W._jh_cfg = lambda: {}
calls = []
W._yt_json = lambda nm, df=None: {'channel_id': 'UCabc123'}; W._yt_access = lambda: 'tok'; W._yt_urls = lambda: ('A', 'https://api')
def yh(m, url, body=None, headers=None):
    calls.append(url); return 200, {}, json.dumps({'pageInfo': {'totalResults': 4160}}).encode()
W._yt_http = yh; W.__dict__.pop('_yt_chant', None)
y = kl.ytsum(W)
chk('對帳：有紀錄的 14 部＝11 場，手機錄特效另外算 1 部', y['v'] == 14 and y['s'] == 11 and y['pfx'] == 1, (y['v'], y['s'], y['pfx']))
chk('對帳：每一類的場數、部數', y['r'] == {'done': {'s': 2, 'v': 4}, 'todo': {'s': 2, 'v': 3}, 'oth': {'s': 1, 'v': 1}, 'local': {'s': 1, 'v': 1}, 'sing': {'s': 1, 'v': 1}, 'noai': {'s': 2, 'v': 2}, 'skip': {'s': 1, 'v': 1}, 'lost': {'s': 1, 'v': 1}}, y['r'])
chk('對帳：每一場只算在一類，加起來等於全部', sum(v['s'] for v in y['r'].values()) == y['s'] and sum(v['v'] for v in y['r'].values()) == y['v'])
chk('對帳：頻道實際幾部問得到，問的是自己的上傳清單、只拿總數', y['chan'] == 4160 and len(calls) == 1 and 'playlistItems?part=id&maxResults=1&playlistId=UUabc123' in calls[0], calls)
kl.ytsum(W); chk('對帳：6 小時內不重複問 YouTube', len(calls) == 1)
chk('對帳：還在排隊／上傳的另外算', y['q'] == {'wait': 1, 'up': 1})
yl = kl.ytline(W); print('  ', yl)
chk('LOG 那一行：只有數字', '14 部＝11 場' in yl and '頻道上實際 4160 部' in yl and '4145 部這邊沒有紀錄' in yl and '還沒給 AI 看（幫手在排的） 2 場（3 部）' in yl and not any(t in yl for t in ('sing_u', 'deleted_u', 'UCabc', 'tok')), yl)
W.__dict__.pop('_yt_chant', None); W._yt_access = lambda: None; chk('沒連結帳號：頻道那個數字就是空的，其他照算', kl.ytsum(W)['chan'] is None and kl.ytsum(W)['v'] == 14)
W.__dict__.pop('_yt_chant', None); W._yt_access = lambda: 'tok'; W._yt_http = lambda *a, **k: (403, {}, b'{}'); chk('YouTube 回錯誤：不當掉', kl.ytsum(W)['chan'] is None)
W._others = lambda: {}; W.__dict__.pop('_yt_chant', None); y2 = kl.ytsum(W, ask=False); chk('Others 沒有那一場：算成「找不到是哪位主播」', y2['r']['lost']['s'] == 2 and y2['r']['oth']['s'] == 0 and y2['chan'] is None)
print('全部通過' if ok else '有失敗')
