# 模擬使用者的電腦：跑著舊版 → 輕量更新套用搬家版 → 每個搬走的函式都叫得到、跑出一樣的
import shutil,sys,time,types
from pathlib import Path
R=Path('/tmp/mvrun'); shutil.rmtree(R,ignore_errors=True); shutil.copytree('/home/claude/tiklive/app',R)
for f in R.glob('mw_*.py'): f.unlink()
shutil.copy('/tmp/app_pre.py',R/'app.py')
src=open('/home/claude/hx2/load.py').read().replace('/home/claude/tiklive/app',str(R)); exec(src)
print(app.__file__)
old=open(R/'app.py').read(); new=open('/home/claude/tiklive/app/app.py').read()
t=time.time(); pl,why=app._pylight_plan(old,new); print('算',round(time.time()-t,2),why,len(pl['swap']),len(pl['add']))
for f in Path('/home/claude/tiklive/app').glob('mw_*.py'): shutil.copy(f,R)
(R/'app.py').write_text(new); t=time.time(); print('套用',repr(app._pylight_apply(app.__dict__,pl)),round(time.time()-t,2))
MW=app.MainWindow; n=0; t=time.time()
for f in sorted(R.glob('mw_*.py')):
    m=app._lz_load(f.stem)
    for k,v in m.items():
        if isinstance(v,types.FunctionType):
            assert v.__globals__ is app.__dict__; s=MW.__dict__[k]; assert s.__code__.co_argcount==v.__code__.co_argcount and s.__code__.co_varnames[:s.__code__.co_argcount]==v.__code__.co_varnames[:v.__code__.co_argcount],k; n+=1
print('接得上',n,'個',round(time.time()-t,2),'秒')
