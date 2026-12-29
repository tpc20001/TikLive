exec(open('/home/claude/hx2/load.py').read())
import random
random.seed(1); P=[]; t=0
# 3 songs of 4 min back to back with 5s dip, then 5 min talk, then 1 song
def add(sec, s, sp, mu):
    global t
    for _ in range(int(sec/5)): P.append((t, max(0,s+random.uniform(-.05,.05)), sp, max(0,mu+random.uniform(-.2,.2)))); t+=5
for _ in range(3): add(240, .08, .3, .7); add(5, .02, .6, .1)
add(300, .01, .9, .05); add(200, .15, .5, .4)
print(app.MainWindow._jh_sing_segs(P))
