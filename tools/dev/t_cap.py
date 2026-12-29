import types,os,json,time,sys
os.environ['ProgramData']='/tmp/pdx'; os.makedirs('/tmp/pdx/TikLive',exist_ok=True)
s=open('/home/claude/tiklive/app/singlab_core.py').read(); m=types.ModuleType('c'); m.__file__='x'; exec(compile(s,'c','exec'),m.__dict__)
W=lambda **k: json.dump(k,open('/tmp/pdx/TikLive/sing_ctl.json','w'))
def g(): m.LIM['t']=0; return m.limit()
W(t=time.time(),cap=40,set=80); print('開著 40:',g()); W(t=time.time()-99,cap=40,set=80); print('關著用拉桿 80:',g()); W(t=time.time()); print('舊版檔 100:',g()); os.remove('/tmp/pdx/TikLive/sing_ctl.json'); print('沒檔:',g())
W(t=time.time(),cap=40,set=80)
class S:
    def run(s,a,b): time.sleep(.05); return [1]
n=object.__new__(m.Net); n.s=S(); n.dev='GPU'; g(); t=time.time(); [n({}) for _ in range(20)]; d=time.time()-t; print('顯示卡忙的比例',round(100*1.0/d),'%')
W(t=time.time(),cap=100,set=100); g(); t=time.time(); [n({}) for _ in range(20)]; print('不限',round(100/(time.time()-t)))
