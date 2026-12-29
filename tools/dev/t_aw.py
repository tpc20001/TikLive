exec(open('/home/claude/hx2/load.py').read())
import threading, http.server, json, time
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def do_GET(s):
        b=json.dumps({'queue_running':[[1]],'queue_pending':[[2],[3]]}).encode(); s.send_response(200); s.end_headers(); s.wfile.write(b)
srv=http.server.HTTPServer(('127.0.0.1',18188),H); threading.Thread(target=srv.serve_forever,daemon=True).start()
M=object.__new__(app.MainWindow); M.__dict__['_hlp_rl_v']='helper'
app.MainWindow.HLP_COMFY_PORTS=(18999,18188)
M._hlp_awake_tick(); time.sleep(1.5); print(M._hlp_awake_line())
app.MainWindow.HLP_COMFY_PORTS=(18999,)
M.__dict__['_hlp_aw']['idle_since']=time.time()-600
M._hlp_awake_tick(); time.sleep(1.5); print(M._hlp_awake_line())
M.__dict__['_hlp_j']={'a':{'st':'run'}}; M._hlp_awake_tick(); time.sleep(0.5); print(M._hlp_awake_line())
