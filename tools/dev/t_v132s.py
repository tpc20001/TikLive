# V1.6.38 縮圖：影片刪了還是有
exec(open('/home/claude/hx2/load.py').read())
import os, tempfile, time
from pathlib import Path
from datetime import datetime
T = Path(tempfile.mkdtemp()); ok = True
def chk(n, c, g=''):
    global ok; ok &= bool(c); print(('✔' if c else '✘ 失敗'), n, '' if c else str(g)[:300], flush=True)
w = object.__new__(app.MainWindow); I = {k: {'id': k, 'sid': 5, 't': 3600.0, 'd': 200.0, 'f': 'yt:AAAAAAAAAAA@3600'} for k in ('a', 'b')}; I['c'] = {'id': 'c', 'sid': 6, 't': 10, 'd': 9, 'f': ''}
w._jh_load = lambda k, d: I if k == 'items' else d; w._jh_d = lambda: T; w._jh_path = lambda i: None; (T / 'th').mkdir(); (T / 'th/a.jpg').write_bytes(b'x' * 900); w._vg_sheet_meta = lambda s: []
S0 = datetime(2026, 8, 1, 20, 0, 0); D = T / 'snap'; D.mkdir(); [(D / datetime.fromtimestamp(S0.timestamp() + m * 600).strftime('%Y%m%d_%H%M%S.jpg')).write_bytes(b'j') for m in range(12)]
w._snap_dirs = lambda s: [D] if s == 5 else []; w._web_db = lambda q, a=(): [(S0.isoformat(), None)]
chk('做過的縮圖：影片刪了照樣給', w._jh_thumb('a') == T / 'th/a.jpg'); r = w._jh_thumb('b'); chk('沒做過的：用那一場最近的截圖', r and r.name == '20260801_210000.jpg', r); chk('什麼都沒有：不給，不出錯', w._jh_thumb('c') is None and w._jh_thumb('zz') is None)
print('全部通過' if ok else '有失敗'); os._exit(0 if ok else 1)
