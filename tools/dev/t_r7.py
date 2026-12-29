exec(open('/home/claude/hx2/load.py').read())
import time,threading,json,os
from pathlib import Path
import tempfile
L=[]
for i in range(5): app._bg_do(lambda i=i:L.append(i))
app._bg_do(lambda:1/0); app._bg_do(lambda:L.append(9)); time.sleep(.3); print(L,[t.name for t in threading.enumerate()])
print(app._nvml_rows())
# 假的 nvml.dll
class D:
    def nvmlInit_v2(s): return 0
    def nvmlDeviceGetCount_v2(s,n): n._obj.value=1; return 0
    def nvmlDeviceGetHandleByIndex_v2(s,i,h): return 0
    def nvmlDeviceGetName(s,h,n,k): n.value=b'GTX 1060'; return 0
    def nvmlDeviceGetUtilizationRates(s,h,u): u._obj[0]=37; u._obj[1]=5; return 0
    def nvmlDeviceGetTemperature(s,h,k,t): t._obj.value=57; return 0
    def nvmlDeviceGetPowerUsage(s,h,w): return 3
app._NVML.clear(); app._NVML['dll']=D(); print(app._nvml_rows())
W=object.__new__(app.MainWindow); R=Path(tempfile.mkdtemp()); W._edit_roots=lambda:[R]
n=0
for i in range(300):
    d=R/f'EDIT_x_20261214_#{8000+i:05d}_e20261214_12{i:04d}'; d.mkdir(); (d/'project.json').write_text(json.dumps({'name':'n','t':i,'segs':[1],'files':[{'f':'a.mp4','kind':'all'}]})); (d/'a.mp4').write_bytes(b'x'*i); os.utime(d,(1e9,1e9))
print(app.MainWindow._EDIT_DIR_RE.search(d.name))
t=time.time(); a=W._edit_scan(True); x=time.time()-t; a=json.dumps(a,sort_keys=True); t=time.time(); b=W._edit_scan(True); print(len(b),round(x,3),round(time.time()-t,3),json.dumps(b,sort_keys=True)==a)
(d/'b.mp4').write_bytes(b'123'); print([f['f'] for f in W._edit_scan(True)[8299][0]['files']])
