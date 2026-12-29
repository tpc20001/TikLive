exec(open('/home/claude/hx2/load.py').read())
import time
M=app._side_module('memcensus')
class Eng: pass
class W: pass
w=W(); w.engines={i:Eng() for i in range(119)}
for e in w.engines.values(): e.chat=[{'u':'abc%d'%i,'t':'hello world %d'%i,'ts':i*1.0} for i in range(3000)]
w.big=[('x%d'%i,float(i)) for i in range(300000)]; w.sm={}; w.me=w
t=time.time(); r=M.run(w,app.__dict__,dict(app._SIDE_MODULES),apps=type("A",(),{})()); print(time.time()-t); print(M.brief(r))
for x in r['top'][:14]: print(x)
