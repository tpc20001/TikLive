# 用真的 MainWindow 類別跑一次（抓「呼叫了不存在的函式」這種錯）
exec(open('/home/claude/hx2/load.py').read())
import re, json, time, tempfile, types
from pathlib import Path
A = os.path.dirname(app.__file__); src = open(A + '/app.py').read(); defs = set(re.findall(r'^    def (\w+)', src, re.M)) | set(re.findall(r'self\.(\w+) *=', src))
for f in ('sched.py', 'hlp2.py'):
    s = open(A + '/' + f).read(); own = set(re.findall(r'def (\w+)', s))
    print(f, '不存在：', {n for n in re.findall(r"\b(?:w|win|self|h)\.(_?[A-Za-z]\w*)\(", s) if n not in own | defs and n not in ('get', 'update', 'setdefault', 'pop', 'items', 'values', 'append', 'send_response', 'send_header', 'end_headers', 'send_error', 'insert', 'remove', 'clear', 'keys', 'serve_forever')})
app.__dict__['PACKAGE_ROOT'] = Path(tempfile.mkdtemp()); sc = app._side_module('sched')
for role in (False, True):
    W = object.__new__(app.MainWindow); W._cfg = {}; W._hlp_role = lambda r=role: r; W._hlp_nm = lambda: '4080'; W.pc_role = lambda: 'main'
    W.sysmon = types.SimpleNamespace(data={'cpu': 11.0, 'ram': 40.0, 'gpus': [{'use': 5.0}], 'disk_busy': {'C:': 3.0}})
    W.engine_status = {'a': 'LIVE', 'b': 'OFF'}; W.priority_streamers = set(); W.stream_live_start = {}; W.streamer_names = {}
    r = sc.my_report(W); print(role, json.dumps(r, ensure_ascii=False)[:420])
    print('   info', json.dumps(sc.info(W), ensure_ascii=False)[:200]); print('   ', sc.log_line(W)[:160])
