exec(open('/home/claude/hx2/load.py').read())
import tempfile, json, time
from pathlib import Path
M = object.__new__(app.MainWindow); M.streamer_names={'amy':'Amy'}
d=Path(tempfile.mkdtemp(dir='/tmp/claude-0')); M._jh_d=lambda: d
M._yt_q=lambda: {'items':[{'sid':5,'url':'https://youtu.be/a','name':'session_5_amy_20261201-1.mp4'},{'sid':6,'url':'https://youtu.be/b','name':'session_6_bob.x_20261202.mp4'},{'sid':7,'url':'u','name':'session_7_alive_20261203.mp4'}]}
M._yt_linkmap=lambda: {5:[(0,'https://youtu.be/a',1)],6:[(0,'b',1)],7:[(0,'u',1)]}
M._wd_log=print
def db(q,a=()):
    if q.startswith('SELECT id FROM sessions'): return [(7,)]
    if 'live_start' in q: return [(1765000000,None,None)]
    return []
M._web_db=db
print(M._others_keep('amy','Amy',[5]))
print(M._others_backfill(), M._others())
M._jh_cfg=lambda: {}; M._jh_ai_p=lambda sid: d/f'{sid}.json'
print(M._others_sum())
