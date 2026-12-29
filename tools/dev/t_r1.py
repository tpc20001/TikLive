import time,os
exec(open('/home/claude/hx2/load.py').read())
from pathlib import Path
import shutil
R=Path('/tmp/vr'); shutil.rmtree(R,ignore_errors=True)
for u in range(40):
    for s in range(20): (R/f'user{u}'/f'session_{u*100+s}_user{u}_2026').mkdir(parents=True)
(R/'session_7_x_1').mkdir()
W=object.__new__(app.MainWindow); W._busy_session_ids=lambda:{105}
old=lambda sid:sorted(map(str,list(R.glob(f'*/session_{sid}_*'))+list(R.glob(f'session_{sid}_*'))))
for sid in (0,7,105,319,3919,999999): assert sorted(map(str,W._sess_dirs(R,sid)))==old(sid),sid
t=time.time(); [old(s) for s in range(50)]; a=time.time()-t; t=time.time(); [W._sess_dirs(R,s) for s in range(50)]; print('找 50 場：舊',round(a,3),'新',round(time.time()-t,4))
app.PACKAGE_ROOT=Path('/tmp/pr'); app.__dict__['PACKAGE_ROOT']=Path('/tmp/pr'); (Path('/tmp/pr')/'_DB_SSD').mkdir(parents=True,exist_ok=True)
W._ytd_skip(3256,ok=False); W._ytd_skip(7161,ok=False); W._ytd_skip(7161,ok=False); print(W._ytd_skip(),W._ytds); W._ytd_skip(3256,ok=True); print(W._ytd_skip())
C=[]; W._shot10_grab=lambda ff,p,t,o:(C.append(t),t in(96.0,))[1]; print(W._shot10_grab_near('f',{'path':'x','off':0,'len':120},100,Path('o')),C)
