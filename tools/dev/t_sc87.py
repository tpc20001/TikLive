exec(open('/home/claude/hx2/load.py').read())
import time, json, tempfile
from pathlib import Path
M = object.__new__(app.MainWindow)
d=Path(tempfile.mkdtemp(dir='/tmp/claude-0'))
M._jh_cfg=lambda: {'sing_users':['wuna']}
M._web_db=lambda q,a: [(30,'2026-12-15T05:00:00'),(29,'2026-12-14T05:00:00'),(28,'2026-12-13T05:00:00')]
f=d/'a.mp4'; f.write_text('x')
M._vb_index=lambda: {30:[str(f)], 29:[str(d/'gone.mp4')]}
M._yt_linkmap=lambda: {29:[(0,'u',1)], 28:[(0,'u',1)]}
M._jh_S=lambda: {}
M._jh_ai_p=lambda sid: d/f'{sid}.json'
(d/'28.json').write_text(json.dumps({'files':{'x':{'sg':{'p':[[0,1,1,1]]}}}}))
print(M._hlp_ai_sing_cands())
M._jh_save=lambda k: None
print(M._jh_sing_hold())
