exec(open('/home/claude/hx2/load.py').read())
import time, types
from datetime import datetime
W = object.__new__(app.MainWindow); t = datetime.now()
W._pf_quick0 = lambda u: [['🎂 生日', f'{t.month}/{t.day}', 2, 0]]; W.streamer_names = {}
L = []; W._wd_log = lambda m: L.append(m); W._ui_call = types.SimpleNamespace(emit=lambda f: L.append('ui'))
W._pf_bd_live('abc'); time.sleep(0.3); W._pf_bd_live('abc'); time.sleep(0.3); print(L)
