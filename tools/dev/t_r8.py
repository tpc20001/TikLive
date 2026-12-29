exec(open('/home/claude/hx2/load.py').read())
import zipfile,glob,json,time
from pathlib import Path
from datetime import datetime
D=Path('/tmp/lg'); (D/'res').mkdir(parents=True,exist_ok=True)
for f in (D/'res').glob('*'): f.unlink()
R=[];F=''
for z in sorted(glob.glob('/home/claude/tiklivelogs/logs/main/2026122[1-3]*.zip')):
    Z=zipfile.ZipFile(z)
    for n in Z.namelist():
        if n.endswith('res_minutes.jsonl'): R+=[json.loads(l) for l in Z.read(n).decode().splitlines()]
        if n.endswith('ui_freeze_log.txt'): F=Z.read(n).decode('utf-8','ignore')
last=max(r['t'] for r in R); sh=time.time()-last-60
for r in {r['t']:r for r in R}.values():
    r['t']+=sh
    with open(D/'res'/f"res_{datetime.fromtimestamp(r['t']).strftime('%Y%m%d')}.jsonl",'a') as f: f.write(json.dumps(r)+'\n')
(D/'ui_freeze_log.txt').write_text(F); app.LOG_DIR=D
W=object.__new__(app.MainWindow); W._jh_load=lambda k,d:{str(i):{'t':time.time()-i*3000} for i in range(50)}; W._res_jobs=lambda:{}
print(len(R),W._res_daycmp()); r=W._res_api(24); print(r['v']['lines'][:2],len(r['pts']))
