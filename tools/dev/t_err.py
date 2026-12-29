exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
for e in ['HTTP Error 401: Unauthorized','<urlopen error timed out>','[WinError 10061] refused','x']: print(W._hlp_err_text(Exception(e)))
import time
W._hlp_http=lambda *a,**k: {'ok':True,'ver':'1.4.10','now':time.time()+600}
print(W._hlp_ping(fresh=True) is not None, W.__dict__['_hlp_s'].get('warn'))
def bad(*a,**k): raise Exception('HTTP Error 401: Unauthorized')
W._hlp_http=bad; W._hlp_ping(fresh=True); print(W.__dict__['_hlp_s'].get('last_err'))
