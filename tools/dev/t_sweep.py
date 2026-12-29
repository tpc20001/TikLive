exec(open('/home/claude/hx2/load.py').read())
import tempfile, os, time
from pathlib import Path
H=object.__new__(app.MainWindow); d=Path(tempfile.mkdtemp(dir='/tmp/claude-0')); H._hlp_jdir=lambda: d; H._wd_log=print
for n in ('aaaa1111.part','bbbb2222.mp4','cccc3333.part','dddd4444.wav','eeee5555.part'): (d/n).write_bytes(b'x'*1000)
old=time.time()-7200
for n in ('aaaa1111.part','bbbb2222.mp4','cccc3333.part','dddd4444.wav'): os.utime(d/n,(old,old))
(d/'thumbs').mkdir(); 
H.__dict__['_hlp_j']={'bbbb2222':{'st':'run'}}; H.__dict__['_hlp_rcv']={'cccc3333':(1,2,time.time())}
print(H._hlp_jsweep(), sorted(x.name for x in d.iterdir()))
