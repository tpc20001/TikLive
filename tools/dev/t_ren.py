exec(open('/home/claude/hx2/load.py').read())
import threading
M = object.__new__(app.MainWindow)
I={'a':{'id':'a','k':'sing','sid':5,'t':10,'d':20},'b':{'id':'b','k':'sing','sid':5,'t':100,'d':20,'ed':1,'song':'x'},'c':{'id':'c','k':'sing','sid':5,'t':200,'d':20}}
S={'lk':threading.Lock()}; M._jh_S=lambda: S; M._jh_load=lambda k,d=None: I; saves=[]
M._jh_save=lambda k: saves.append(dict((k_,v.get('song')) for k_,v in I.items()))
M._jh_log=print
M._jh_sing_name=lambda sub,a,b: ('平凡之路','朴樹','我曾經',0) if a<50 else ('','','',1)
print(M._jh_sing_rename(5,[1]), saves, I['c'].get('nmv'))
