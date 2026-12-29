import importlib.util,threading,time
sp=importlib.util.spec_from_file_location('sl','/home/claude/tiklive/app/singlab.py'); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
ok=1
def chk(n,c,g=''):
    global ok; ok&=bool(c); print('✔' if c else '✘',n,'' if c else g)
m.core=lambda:{'sha':'NEW','b':b'x','ns':{}}; m.cfg=lambda w:{'key':'k','models':{}}; m.q_save=lambda w:None; m.hold_on=lambda w,*a:None; S={}
m.L=lambda w:S; J={'run':'r9','sid':1,'auto':1}; m.auto_next=lambda w,*a:dict(J)
def new(auto): S.clear(); S.update(lk=threading.Lock(),cmd=None,q=[],ag={},agt=0,seen=0,msg='',keep=0,cur={'job':{'run':'r1','sid':1,'auto':auto},'t':time.time(),'seen':time.time(),'k':0,'f':0})
R=lambda sha,**k:m.poll(None,{'sha':sha,'st':k or {'run':'r1','k':2,'f':.3}})
new(1); chk('舊程式、自動的：叫它停',R('OLD').get('stop')=='r1'); chk('一直叫到它停',R('OLD').get('stop')=='r1')
new(1); chk('新程式：不停',not R('NEW').get('stop')); new(0); chk('你自己按的測試：不打斷',not R('OLD').get('stop'))
new(1); S['cur']=None; o=R('OLD',idle=1); chk('停好了：舊程式拿不到新工作，只拿到「有新版」',not o.get('job') and o['core']=='NEW'); o=R('NEW',idle=1); chk('換好才派工作',o['job']['run']=='r9')
print('全部通過' if ok else '★ 有錯')
