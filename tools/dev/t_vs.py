exec(open('/home/claude/hx2/load.py').read())
import tempfile, json, base64, struct, random, math
from pathlib import Path
M = object.__new__(app.MainWindow); M.streamer_names={'wuna':'巫娜'}
d=Path(tempfile.mkdtemp(dir='/tmp/claude-0')); M._jh_d=lambda: d
random.seed(1)
def unit(v): n=math.sqrt(sum(x*x for x in v)); return [x/n for x in v]
cat=unit([random.gauss(0,1) for _ in range(512)])
def frame(c): 
    v=[random.gauss(0,1) for _ in range(512)]; v=unit(v); return unit([a*(1-c)+b*c*3 for a,b in zip(v,cat)])
E=[]
for i in range(360):   # 1 hour every 10s
    t=i*10+5; c=0.6 if (60<=i<=78 or 180<=i<=185) else 0.0; E.append((t,frame(c)))
M._jh_ai_tl=lambda sid: {'e10':E}
M._web_db=lambda q,a: [('wuna',)]
print(M._jh_vec_build(8900))
M._hlp_base=lambda: 'x'
M._hlp_http=lambda p,data=None,timeout=0: {'ok':True,'v':base64.b64encode(struct.pack('<512e',*cat)).decode()}
import time; t=time.time(); R=M._jh_vsearch('貓咪'); print(round(time.time()-t,2),'s')
for r in R: print(r)
json.dump({'ok':True,'items':[],'n':0,'vs':R,'nv':1},open('/tmp/claude-0/vs.json','w'),ensure_ascii=False)
