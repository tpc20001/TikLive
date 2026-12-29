exec(open('/home/claude/hx2/load.py').read())
import time
M=object.__new__(app.MainWindow); M._hlp_base=lambda:'https://x'
calls=[]
def fh(path,data=None,raw=None,timeout=20):
    calls.append((path,data))
    if path=='cloud/set': return {'ok':True,'message':'檢查中…' if data['op']=='check' else '開始更新 V1.4.37'}
    return {'ok':True,'cur':'1.4.35','ver':'1.4.37','chk':{'t':time.time(),'newer':True}}
M._hlp_http=fh
print(M._hlp_rcu('check')['message'], M._hlp_rcu('update'), calls[-1])
def bad(*a,**k): raise Exception('HTTP Error 401: Unauthorized')
M._hlp_http=bad; print(M._hlp_rcu('check'))
