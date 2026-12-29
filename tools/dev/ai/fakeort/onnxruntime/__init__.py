import numpy as np, os
__version__='fake'
def get_available_providers(): return ['CPUExecutionProvider']
class SessionOptions: log_severity_level=0
class _IO:
    def __init__(s,n,t,sh): s.name=n; s.type=t; s.shape=sh
class InferenceSession:
    def __init__(s,p,so=None,providers=None): s.p=os.path.basename(p)
    def get_providers(s): return ['CPUExecutionProvider']
    def get_inputs(s):
        return {'person.onnx':[_IO('input','tensor(float)',[1,3,416,416])],'pose.onnx':[_IO('input','tensor(float)',[1,3,256,192])],'clip.onnx':[_IO('pixel_values','tensor(float16)',['b',3,224,224])]}[s.p]
    def get_outputs(s): return {'clip.onnx':[_IO('image_embeds','',0)]}.get(s.p,[_IO('o','',0)])
    def run(s,names,feed):
        x=list(feed.values())[0]
        if s.p=='person.onnx':
            m=float(x.mean()); return [np.array([[[100,50,300,400,0.9],[10,10,20,20,0.9]]],np.float32), np.array([[0,0]])]
        if s.p=='pose.onnx':
            K=17; rng=np.random.default_rng(int(abs(float(x.mean()))*1000)%1000)
            sx=rng.random((1,K,384)).astype(np.float32); sy=rng.random((1,K,512)).astype(np.float32); return [sx,sy]
        e=np.random.default_rng(0).random((x.shape[0],512)).astype(np.float32); return [e]
