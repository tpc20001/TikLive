import sys,time; sys.path.insert(0,'/home/claude/hx2'); from planlib import *
new=open('/home/claude/tiklive/app/app.py').read(); P=fromsrc(new); O=fromsrc(git('HEAD'))
refs=subprocess.run(['git','-C','/home/claude/tiklive','log','--format=%h','-n','26','--','app/app.py'],capture_output=True,text=True).stdout.split()
def norm(c):
    return (c.co_code,c.co_names,c.co_varnames,c.co_firstlineno,tuple(norm(k) if hasattr(k,'co_code') else repr(k) for k in c.co_consts))
ta=tb=0; bad=0
for a,b in zip(refs[1:],refs):
    x,y=git(a),git(b); t=time.time(); r=O(x,y); ta+=time.time()-t; t=time.time(); q=P(x,y); tb+=time.time()-t
    same=(r[1]==q[1]) and (r[0] is None)==(q[0] is None)
    if same and r[0]: same=[(n,norm(c)) for n,c in r[0]['swap']]==[(n,norm(c)) for n,c in q[0]['swap']] and [(z[0],norm(z[1]),z[2:]) for z in r[0]['add']]==[(z[0],norm(z[1]),z[2:]) for z in q[0]['add']] and r[0]['exec']==q[0]['exec']
    if not same: bad+=1; print(a,b,'不一樣',r[1][:80],'|',q[1][:80],r[0] and len(r[0]['swap']),q[0] and len(q[0]['swap']))
print('比了',len(refs)-1,'次更新，不一樣',bad,'；舊',round(ta/(len(refs)-1),2),'秒 新',round(tb/(len(refs)-1),2),'秒')
r=P(git('HEAD'),new); print('這版：',r[1], r[0] and (len(r[0]['swap']),len(r[0]['add'])))
r=O(git('HEAD'),new); print('舊版自己算：',r[1], r[0] and (len(r[0]['swap']),len(r[0]['add'])))
