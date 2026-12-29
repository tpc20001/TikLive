exec(open('/home/claude/hx2/load.py').read())
import json, time, os, sys, tempfile, subprocess, threading
from pathlib import Path
class P:
    name='nt'
    def __getattr__(s,k): return getattr(os,k)
app.os = P()
M = object.__new__(app.MainWindow); logs=[]; M._wd_log = lambda x: (logs.append(x), print(x))
D = Path(tempfile.mkdtemp()); M._buddy_dir = lambda: D
app.sys.frozen = True; app.sys.executable = '/usr/bin/true'
M._buddy_write(True); print(json.loads((D/'TikLive.launch.json').read_text()))
# other app: stale, dead
mark = D/'launched.txt'
(D/'ComfyRemote.launch.json').write_text(json.dumps({'proto':'buddy/1','app':'ComfyRemote','exe':'/usr/bin/touch','args':[str(mark)],'cwd':str(D),'pid':999999,'t':time.time()-600,'keep':True}))
(D/'Other.launch.json').write_text(json.dumps({'proto':'buddy/1','app':'Other','exe':'/usr/bin/touch','args':[str(D/'o.txt')],'cwd':str(D),'pid':1,'t':time.time()-600,'keep':False}))
M._buddy_alive = lambda pid: int(pid) == 1
M._hlp_role = lambda: True
real_popen = subprocess.Popen
app.subprocess.Popen = lambda cmd, **k: real_popen(cmd, cwd=k.get('cwd'))
# speed: fake time so startup grace passes
t = [time.time()]
import types
ft = types.SimpleNamespace(time=lambda: t[0], sleep=lambda s: t.__setitem__(0, t[0]+s))
app.time = ft
cnt=[0]
app._app_closing = lambda: (cnt.__setitem__(0,cnt[0]+1), cnt[0]>400)[1]
M._buddy_tick()
for th in threading.enumerate():
    if th.name=='TikLiveBuddy': th.join(10)
time.sleep(0.5)
print('launched', mark.exists(), 'other', (D/'o.txt').exists(), logs)
