exec(open('/home/claude/hx2/load.py').read())
import tempfile,time,types
from pathlib import Path
ok=True
def chk(n,c,g=''):
    global ok; ok&=bool(c); print('✔' if c else '✘',n,'' if c else g)
T=Path(tempfile.mkdtemp()); a=T/'a.mp4'; a.write_bytes(os.urandom(5<<20)); d0=a.read_bytes(); w=types.SimpleNamespace(sysmon=types.SimpleNamespace(data={'t':time.time()+1e6,'cpu':10,'disk_busy':{}})); CL=[False]; app._app_closing=lambda:CL[0]
app._calm_move(w,a,T/'b.mp4'); chk('同一顆：改名',(T/'b.mp4').read_bytes()==d0 and not a.exists())
_calm=app._calm_move; import inspect
class Fake:                                                                     # 只把「哪一顆硬碟」換掉
    def __init__(s,p): s.p=Path(str(p))
    def __getattr__(s,k): return getattr(s.p,k)
    def __str__(s): return str(s.p)
    def __fspath__(s): return str(s.p)
    @property
    def drive(s): return 'R:' if '/r/' in str(s.p) else 'K:'
_thr=app._thr_copy; app._thr_copy=lambda a,b,**k:_thr(str(a),str(b),**k); _gp=Path; app.Path=lambda x: Fake(x) if inspect.stack()[1].function=='_calm_move' else _gp(x); (T/'r').mkdir(); thr=app._IoThrottle(); app._IoThrottle.get=staticmethod(lambda:thr); thr.pct=5; thr.ref=60e6; t=time.time(); app._calm_move(w,T/'b.mp4',T/'r'/'c.mp4'); dt=time.time()-t
chk('不同顆：照速度上限（約 3 MB/s）',(T/'r/c.mp4').read_bytes()==d0 and not (T/'b.mp4').exists() and dt>1,dt)
thr.pct=100; w.sysmon.data['disk_busy']={'R:':95}; _s=time.sleep; sl=[]
def sleep(x): sl.append(x); w.sysmon.data['disk_busy']={} if len(sl)>=3 else {'R:':95}; _s(.001)
app.time=types.SimpleNamespace(sleep=sleep,time=time.time); (T/'k').mkdir(); app._calm_move(w,T/'r/c.mp4',T/'k'/'d.mp4'); chk('硬碟忙：停著等，閒了接著搬',len(sl)==3 and (T/'k/d.mp4').read_bytes()==d0,sl)
CL[0]=True; (T/'r').mkdir(exist_ok=True)
try: app._calm_move(w,T/'k/d.mp4',T/'r/e.mp4'); x=False
except RuntimeError: x=True
chk('程式要關：停下來、來源還在、沒有半截檔',x and (T/'k/d.mp4').read_bytes()==d0 and not list((T/'r').iterdir())); print('全部通過' if ok else '★ 有錯'); os._exit(0)
