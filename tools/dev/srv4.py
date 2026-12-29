# 測試用網頁伺服器：/tok/ 手機頁、/tok/pc 網頁版；/api/... 照 FIX（json 檔）回假資料，沒有的回 {"ok":true}
import sys, json, os, http.server, socketserver, urllib.parse
exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow); W.pc_role_name = lambda: '測試機'; W.pc_role = lambda: 'main'
W._hlp_role=lambda:True; W._hlp_nm=lambda:'4080'
import importlib
wp = importlib.import_module('webpc_page')
FIX = json.load(open(sys.argv[2], encoding='utf-8')) if len(sys.argv) > 2 else {}
POSTS = []
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def _send(s, code, body, ct):
        b = body if isinstance(body, bytes) else body.encode('utf-8')
        s.send_response(code); s.send_header('Content-Type', ct); s.send_header('Content-Length', str(len(b))); s.send_header('Cache-Control', 'no-store'); s.end_headers(); s.wfile.write(b)
    def _api(s, method):
        u = urllib.parse.urlparse(s.path); p = u.path
        for k, v in FIX.items():
            m, _, path = k.partition(' ')
            if m == method and (p == path or p.endswith(path)): return s._send(200, json.dumps(v, ensure_ascii=False), 'application/json')
        return s._send(200, json.dumps({'ok': True}), 'application/json')
    def do_GET(s):
        p = urllib.parse.urlparse(s.path).path
        if p in ('/tok', '/tok/'): return s._send(200, W._web_page_html0('/tok'), 'text/html; charset=utf-8')
        if p == '/tok/pc': return s._send(200, wp.page(W, '/tok', app.__dict__), 'text/html; charset=utf-8')
        if p == '/__posts': return s._send(200, json.dumps(POSTS, ensure_ascii=False), 'application/json')
        if '/api/' in p: return s._api('GET')
        return s._send(404, 'no', 'text/plain')
    def do_POST(s):
        n = int(s.headers.get('Content-Length') or 0); body = s.rfile.read(n).decode('utf-8', 'ignore')
        POSTS.append([urllib.parse.urlparse(s.path).path, body]); return s._api('POST')
class TS(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True; allow_reuse_address = True
print('ready', flush=True); TS(('127.0.0.1', int(sys.argv[1])), H).serve_forever()
