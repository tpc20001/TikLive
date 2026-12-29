exec(open('/home/claude/hx2/load.py').read())
import random, tempfile
from pathlib import Path
M=object.__new__(app.MainWindow); JD=Path(tempfile.mkdtemp(dir='/tmp/claude-0')); M._jh_d=lambda: JD
CFG={}; M._jh_cfg=lambda: CFG; M._jh_log=print
# refine: bursts every 25 s
DN=[]; rnd=random.Random(2)
for i in range(600*4):
    t=i/4; burst = any(b<=t<b+2 for b in (100,125,150,175))
    DN.append((t, (0.09 if burst else 0.004+rnd.random()*0.003), 0.8, 1))
print('bursts', M._jh_ai_refine({'dn':DN}, 0, 600))
I=M._jh_load('items', {}); I['q']={'id':'q','k':'dance','u':'amy','sid':5,'t':100.0,'d':150.0,'f':''}; M._jh_save('items')
M._jh_ai_tl=lambda sid: None
print(M._jh_trim('q', 20, 60)); print(M._jh_load('items',{})['q'].get('trim'), CFG.get('sens'))
print(M._jh_trim('q', None, None)['message'], 'trim' in M._jh_load('items',{})['q'])
