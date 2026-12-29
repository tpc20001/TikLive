# 模擬顯示卡：模型改成「睡固定毫秒、回固定結果」，量排工作的方式差多少（影片解碼是真的）
import sys,os,time,json,types
import numpy as np
which,src=sys.argv[1],sys.argv[2]; T='/home/claude/aicomp/tlm_ai'
os.environ['TLM_AI_HOME']=T
p={'old':T+'/tlm_ai.py','new':'/home/claude/tiklive/app/aicore.py'}[which]
m=types.ModuleType('m'); m.__file__=p; exec(compile(open(p).read(),p,'exec'),m.__dict__)
class I:
    def __init__(s,n,sh): s.name=n; s.shape=sh; s.type='tensor(float)'
class S:
    def __init__(s,k): s.k=k
    def get_inputs(s): return [I('i',{'det':[1,3,640,640],'pose':['b',3,256,192],'clip':['b',3,224,224]}[s.k])]
    def get_outputs(s): return [I('image_embeds',[1,512])]
    def get_providers(s): return ['DmlExecutionProvider']
    def run(s,o,d):
        x=list(d.values())[0]
        if s.k=='det': time.sleep(.014); return [np.array([[[100,20,300,620,.9]]],np.float32),np.zeros((1,1))]
        if s.k=='pose': time.sleep(.006); r=np.zeros((1,17,384),np.float32); r[:,:,200]=1; q=np.zeros((1,17,512),np.float32); q[:,:,260]=1; return [r,q]
        time.sleep(.003*len(x)); return [np.ones((len(x),512),np.float32)]
O=m.Models.__init__
def init(self,cpu=False):
    import onnxruntime as ort
    R=ort.InferenceSession; ort.InferenceSession=lambda p,*a,**k: S('det' if 'person' in p else 'pose' if 'pose' in p else 'clip') if not('audio' in p or 'face' in p) else None
    try: O(self,cpu)
    finally: ort.InferenceSession=R
m.Models.__init__=init
t=time.time(); m.main(['scan','--ff','/usr/local/bin/ffmpeg','--src',src,'--out','/tmp/os.json','--cpu','--win','10-190','--prog','/tmp/pg']); print(which,round(time.time()-t,1),'秒')
