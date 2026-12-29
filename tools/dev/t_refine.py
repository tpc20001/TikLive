exec(open('/home/claude/hx2/load.py').read())
import random
M=object.__new__(app.MainWindow)
DN=[]; rnd=random.Random(1)
for i in range(0, 600*4):
    t=i/4
    if 300<=t<330: mv, st = 0.05+rnd.random()*0.03, 0.8      # 跳舞 30 秒
    elif 100<=t<250: mv, st = 0.03+rnd.random()*0.01, 0.1    # 坐著晃（相對動作不小，但坐著）
    else: mv, st = 0.004+rnd.random()*0.004, 0.7             # 站著聊天
    DN.append((t, mv, st, 1))
TL={'dn':DN,'kf':[],'au':{},'e10':[],'aw':[]}
print(M._jh_ai_refine(TL, 0, 600))
print('seated', M._jh_ai_seated({'x':[0.8,0.1,0.9,0.5,0,0,0.5,0.3]}), M._jh_ai_seated({'x':[0.8,0.6,0.9,0.5,0,0,0.5,0.3]}))
