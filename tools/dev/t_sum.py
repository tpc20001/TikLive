exec(open('/home/claude/hx2/load.py').read())
import json,time
from pathlib import Path
p=Path(app.PACKAGE_ROOT)/'_DB_SSD'/'helper_log.jsonl'; p.parent.mkdir(parents=True,exist_ok=True)
p.write_text('\n'.join(json.dumps({'t':time.time()-h*3600-10,'k':'jh' if h%2 else 'stt','st':'done','gb':1,'min':5}) for h in range(30)),encoding='utf-8')
W=object.__new__(app.MainWindow); o=W._hlp_sum(); print(o['hr'], o['h1'])
p.unlink()
