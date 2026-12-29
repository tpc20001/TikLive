exec(open('/home/claude/hx2/load.py').read())
import time, tempfile
from pathlib import Path
M = object.__new__(app.MainWindow)
M._hlp_cap = lambda: 90; M._hlp_game = lambda: False; M._hlp_gtemp = lambda: 60
M._hlp_j = {'a': {'st': 'run', 'kind': 'ai'}}; M._jh_S = lambda: {}
print(M._hlp_cap_eff())
M._sb = {'sc': {'want': True, 't': time.time()}}
print(M._hlp_cap_eff())
M._sb = {'sc': {'want': True, 't': time.time() - 100}}
print(M._hlp_cap_eff())
# loop logic with fake dir
d = Path(tempfile.mkdtemp(dir='/tmp/claude-0')); app.MainWindow.SB_DIR = d
caps = []
M._hlp_cap_set = lambda v, _from_sb=False: caps.append(v)
(d / 'budget.json').write_text('{"v":1,"total":70,"t":%f,"by":"SortCut"}' % time.time())
(d / 'sortcut.json').write_text('{"v":1,"t":%f,"want":true}' % time.time())
_ac = app._app_closing; cnt = [0]
def stop(): cnt[0] += 1; return cnt[0] > 1
app._app_closing = stop; app.time.sleep = lambda s: None
app.os.name='nt'; M._sb_loop(); app.os.name='posix'; print('caps', caps, (d / 'tiklive.json').read_text())
