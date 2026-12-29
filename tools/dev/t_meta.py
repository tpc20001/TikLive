exec(open('/home/claude/hx2/load.py').read())
import tempfile
from pathlib import Path
M = object.__new__(app.MainWindow); d=Path(tempfile.mkdtemp(dir='/tmp/claude-0'))
M._hlp_jdir=lambda: d; (d/'abcdef12.part').write_bytes(b'x'*10)
cap={}
import threading
orig=threading.Thread
class T:
    def __init__(s,target=None,args=(),**k): cap['args']=args
    def start(s): pass
threading.Thread=T
M._ai_exe=lambda: 'x'; M._experiment_ffmpeg=lambda: 'ff'; M._hlp_role=lambda: 'helper'
try:
    r=M._hlp_start('abcdef12',10,'ai','l',{'who':'w','sid':'1','sing':True,'win':''})
    print(r, M.__dict__.get('_hlp_j'))
except Exception as e: print('ERR',e)
r=M._hlp_ai_url({'url':'https://x.googlevideo.com/a','sing':False,'sid':'2'}); print(M.__dict__['_hlp_j'])
