import sys;exec(open('/home/claude/hx2/load.py').read())
import tempfile; from pathlib import Path
app.__dict__['PACKAGE_ROOT']=Path(tempfile.mkdtemp()); W=object.__new__(app.MainWindow); W._hlp_role=lambda:False; W._kvm_state=lambda:{}; W._hlp_c={}; W._cfg={}
h=app._side_module('hlp2'); print(W._hlp_cfg_set({'h2':{'url':'http://192.168.1.9:8765/abc','hpw':'q','ts':'http://evil/'}}), W._hlp_cfg()['h2'])
import urllib.request as U, io, json
lan=[True]; ts=[True]; seen=[]
class R(io.BytesIO): pass
class Op:
    def open(s,rq,timeout=0):
        seen.append(rq.full_url); 
        if ('192.168' in rq.full_url and not lan[0]) or ('ts.net' in rq.full_url and not ts[0]): raise OSError('timed out')
        return R(json.dumps({'ok':True,'nm':'4080','gpu':'x','ver':app.APP_VERSION,'ts':'http://l.ts.net:8765/abc'} ).encode())
U.build_opener=lambda *a:Op(); P=h.P(W)
P._hlp_http('helper/peer',data={'st':{}}); print('學到',W._hlp_cfg()['h2'].get('ts'))
print(bool(P._hlp_ping(True)),seen[-1]); lan[0]=False; print(bool(P._hlp_ping(True)),seen[-1]); n=len(seen); P._hlp_ping(); print('快取不重連',len(seen)==n)
ts[0]=False; lan[0]=True; print(bool(P._hlp_ping(True)),seen[-1]); lan[0]=False; print(P._hlp_ping(True)); print('ts.net' in json.dumps(h.pub(W)))
W._hlp_cfg_set({'h2':{'url':'192.168.1.10:8765/z'}}); print(W._hlp_cfg()['h2'])
