# V1.6.36 ✂ 佇列、取消、接著做；1060 沒裝抓 YouTube 的工具 → 幫手自己問
import numpy as np
exec(open('/home/claude/hx2/load.py').read())
import json, os, sys, stat, tempfile, threading, time, types, importlib.util as iu
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:700], flush=True)
T = Path(tempfile.mkdtemp()); app.__dict__['PACKAGE_ROOT'] = T; SG = app._side_module('songcut'); SL = app._side_module('singlab'); DL = app._side_module('dancelab')
sp = iu.spec_from_file_location('core_x', APP + '/singlab_core.py'); C = iu.module_from_spec(sp); sp.loader.exec_module(C)
w = object.__new__(app.MainWindow); w._hlp_role = lambda: False; w.streamer_names = {'amy': '艾咪'}; w._ytdlp_paths = lambda: (None, None); w._wd_log = w._jh_log = lambda *a: None
r = SG._yturl(w, ('AAAAAAAAAAA', 30), 60); chk('1060 沒裝：給編號，不說失敗', r['ok'] and r['vid'] == 'AAAAAAAAAAA' and r['off'] == 25 and r['pre'] == 5 and r['dur'] == 70, r); chk('跳舞的聲音也一樣', DL._yturl(w, 'AAAAAAAAAAA') == 'yt:AAAAAAAAAAA')
d = T / 'tools/ytdlp'; d.mkdir(parents=True); ex = T / 'tools/sing/tlm_sing'; ex.mkdir(parents=True); so = sys.executable
def fake(body): (d / 'yt-dlp').write_text('#!/bin/sh\n' + body); [((d / n).exists() or (d / n).write_text('x'), os.chmod(d / n, 0o755)) for n in ('yt-dlp', 'deno')]
def err(f):
    try: f(); return ''
    except RuntimeError as e: return str(e)
sys.executable = str(ex / 'tlm_sing'); chk('都沒裝：寫得懂', '都還沒裝' in err(lambda: C.yt_urls('AAAAAAAAAAA')))
fake('echo "$@" > ' + str(T / 'arg') + '\necho \'{"requested_formats":[{"url":"http://v"},{"url":"http://a"}]}\'\n'); chk('幫手用自己那份拿到影片和聲音', C.yt_urls('AAAAAAAAAAA') == ['http://v', 'http://a'] and 'deno:' + str(d / 'deno') in (T / 'arg').read_text())
fake('echo "ERROR: Private video" >&2; exit 1\n'); chk('影片不見了：寫清楚', '不見了' in err(lambda: C.yt_urls('AAAAAAAAAAA'))); fake('echo "Sign in to confirm you are not a bot" >&2; exit 1\n'); chk('被擋：寫清楚', '擋下來' in err(lambda: C.yt_urls('AAAAAAAAAAA'))); chk('奇怪的編號不送出去', '不對' in err(lambda: C.yt_urls('x; rm'))); sys.executable = so
def mk(i, song, **k): K = ['a' * 12, 'b' * 12]; p = dict({'v': 2, 'id': i, 'kd': 'sing', 'u': 'amy', 'sk': 'x', 'g': 0, 'song': song, 'art': '', 't': time.time(), 'K': K, 'T': {q: {'sid': 1, 'lb': '#1', 'w': 0, 'd': 60} for q in K}, 'px': {}, 'al': {}, 'ref': '', 'main': K[0], 'vol': {}, 'aj': {}, 'lay': 'grid', 'cut': 's5', 'sep': 0, 'tn': 1, 'sub': 1, 'R': []}, **k); SG.save(w, p); return p
RD = {q * 12: {'ok': 1, 'd': 60, 'w': 1, 'h': 1} for q in 'ab'}; AL = {q * 12: {'o': 0, 'q': 90, 'dr': 0, 'key': 0, 'how': ''} for q in 'ab'}
(T / '_DB_SSD/songcut/p').mkdir(parents=True); mk('1' * 10, '淚海', px={'a' * 12: {'try': 3, 'err': '1060 還沒裝 yt-dlp（第 1553 行）', 'dead': 1}}); mk('2' * 10, '後來', px=dict(RD), al=dict(AL), R=[{'v': 1, 'st': 'wait', 'spec': {'t0': 0, 't1': 50, 'lay': 'grid'}, 't': 1}]); XT = {x: {'a' * 12: {'ok': 1, 'n': 1}, 'b' * 12: {'ok': 1, 'n': 1}} for x in ('lk', 'ly', 'sv')}
mk('3' * 10, '做完的', px=dict(RD), al=dict(AL), xt=XT); mk('4' * 10, '找臉的', px=dict(RD), al=dict(AL)); SG.S(w).pop('ids', None); SG.hold = lambda w: ''; SG.kick = lambda w: ''
L = SL.L(w); L['agt'] = time.time() + 1e6; J = SG.jobs(w); S = {x['song']: x for x in J['L']}; chk('列出沒做完的三支，做完的不列', set(S) == {'淚海', '後來', '找臉的'}, J); chk('輸出的先、找臉的最後', [x['song'] for x in J['L']] == ['後來', '淚海', '找臉的'], J['L']); chk('做完的寫在「剛做好的」', [(x['song'], x['ok']) for x in J['F']] == [('做完的', 1)], J['F']); chk('寫做到哪', S['淚海']['st'] == '準備影片（0／2 段好了）' and S['後來']['o'] == 1)
chk('以前因為沒裝工具放棄的：自己再做', len(SG._left(SG.P(w, '1' * 10), time.time())) == 2)
cur = {'job': {'pid': '1' * 10, 'kind': 'sgp', 'k': 'a' * 12, 'run': 'z'}, 'f': .4, 'msg': '拿影片'}; SL.slot(L, '3060')['cur'] = cur; x = SG.jobs(w)['L'][0]; chk('正在做的排最前面，寫哪一台幾 %', x['song'] == '淚海' and x['run'][0]['pc'] == '3060' and x['run'][0]['f'] == 40, x)
do = lambda **k: SG.do(w, k); r = do(op='cancel', id='2' * 10); chk('取消輸出：排好的留著、別支不停', r['ok'] and not SG.P(w, '2' * 10)['R'] and not SG.P(w, '2' * 10).get('off') and not cur.get('stop'), r)
r = do(op='cancel', id='1' * 10); chk('取消對齊中的：手上那件也停', r['ok'] and SG.P(w, '1' * 10)['off'] == 1 and cur.get('stop') == 1); SL.slot(L, '3060')['cur'] = None
n = SG.nxt(w); chk('取消的不再派工作', n and n['pid'] != '1' * 10, n); chk('取消的列在最後', SG.jobs(w)['L'][-1]['off'] == 1 and SG.stage(w, SG.P(w, '1' * 10)) == '停著'); do(op='go', id='1' * 10); n = SG.nxt(w); chk('接著做：又派給它', n['pid'] == '1' * 10 and n['kind'] == 'sgp', n)
print('全部通過' if ok else '有失敗'); os._exit(0 if ok else 1)
