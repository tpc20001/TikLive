# V1.6.56 只有公司的網路省流量
exec(open('/home/claude/hx2/load.py').read())
import time, types, tempfile, json
from pathlib import Path
ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:600], flush=True)
H = app._side_module('hlp2'); OP = app._side_module('oldpre'); C = app._side_module('sched'); T = Path(tempfile.mkdtemp())
w = object.__new__(app.MainWindow); CF = {'h2': {'url': 'http://100.1.1.1:8/x', 'pw': 'p'}}; w._hlp_cfg = lambda: w.__dict__.get('_hlp_c') or CF; w._hlp_path = lambda: T / 'h.json'; w._wd_log = print; w._hlp_role = lambda: False; w._hlp_lan_ips = lambda: ['192.168.1.5']
w.__dict__['_net_me'] = {'t': time.time() + 9e5, 'v': {'g': 'HOME', 'n': ''}, 'on': 0}; h = H.P(w); d = H.state(w); PG = {}
def at(net, lan):
    app.MainWindow._hlp_ping = lambda self, fresh=False: dict({'nm': '4080', 'lan': lan}, **({'net': net} if net is not None else {})); h._hlp_ping(True); d['_hlp_pc'] = (time.time(), {'nm': '4080', 'gpu': 'x'}); return h.kind(), h.save(), h.far()
chk('在家', at({'g': 'HOME', 'n': 'wifi'}, ['192.168.1.9']) == ('home', False, False), at({'g': 'HOME', 'n': 'wifi'}, ['192.168.1.9']))
chk('舊版的 4080 沒有報：在家照舊、在外面先省', at(None, ['192.168.1.9']) == ('home', False, False) and at(None, ['10.0.0.3']) == ('new', True, True))
chk('在家不能按成公司', at({'g': 'HOME', 'n': ''}, ['192.168.1.9']) and not H.cfg_set(w, {'net': 'co'})['ok'])
chk('新的網路：先省著用', at({'g': 'C1', 'n': 'CORP'}, ['10.0.0.3']) == ('new', True, True)); chk('請他說是哪裡', any('新的網路' in x.get('ask', '') for x in C.alerts(w, {})), C.alerts(w, {}) if hasattr(C, 'alerts') else '')
r = H.cfg_set(w, {'net': 'co'}); chk('按「這裡是公司」', r['ok'] and at({'g': 'C1', 'n': 'CORP'}, ['10.0.0.3']) == ('co', True, True) and not any('新的網路' in x.get('ask', '') for x in C.alerts(w, {})), r); chk('設定有存、別的設定沒掉', json.loads((T / 'h.json').read_text())['h2']['url'] == CF['h2']['url'] and 'pw' in w._hlp_cfg()['h2'])
chk('公司跟家裡區網位址一樣：還是認得', at({'g': 'C1', 'n': ''}, ['192.168.1.9']) == ('co', True, True)); chk('公司換一台基地台、同一個 Wi-Fi：認得', at({'g': 'C2', 'n': 'CORP'}, ['10.9.0.3'])[0] == 'co')
at({'g': 'P1', 'n': 'PHONE'}, ['172.20.10.2']); H.cfg_set(w, {'net': 'ok'}); chk('手機熱點：全速（位址換了也認得）', at({'g': 'P2', 'n': 'PHONE'}, ['172.20.10.2']) == ('ok', False, True), at({'g': 'P2', 'n': 'PHONE'}, ['172.20.10.2']))
SENT = []; type(h)._hlp_http = lambda self, path, data=None, **k: (SENT.append(data), {'ok': False, 'message': 'x'})[1]; w._yt_linkmap = lambda: {1: [(0, 'https://youtu.be/' + 'a' * 11, 'k')]}; h._hlp_ai_yt(1, 'u'); a = SENT[-1]; at({'g': 'C1', 'n': 'CORP'}, ['10.0.0.3']); h._hlp_ai_yt(1, 'u'); b = SENT[-1]; chk('熱點 5 MB/秒、公司 1 MB/秒低畫質', a['rate'] == 5 and 'lo' not in a and b['rate'] == 1 and b['lo'] == 1, (a, b)); chk('TPC20001 也一樣', OP._save(w) is True); at({'g': 'P2', 'n': 'PHONE'}, ['172.20.10.2']); chk('熱點的 TPC20001 全速', OP._save(w) is False and OP._far(w) is True)
H.cfg_set(w, {'net': 'no'}); chk('忘掉', h.kind() == 'new'); p = H.pub(w); chk('給畫面的：沒有代碼', p['net'] == 'new' and 'PHONE' not in json.dumps(p) and 'P2' not in json.dumps(p), p)
import re; chk('網路／Network 這種通用的名字不當成 Wi-Fi 名字', all(re.match(H.GEN, s, re.I) for s in ('網路', '網路 2', 'Network', 'network 3', '乙太網路 2')) and not re.match(H.GEN, 'MyNetwork', re.I)); chk('不是 Windows：空的', H._net_now() == {})
print('全部通過' if ok else '★ 有錯'); os._exit(0)
