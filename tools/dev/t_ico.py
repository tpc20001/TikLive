exec(open('/home/claude/hx2/load.py').read())
import base64
M = object.__new__(app.MainWindow); got=[]
M._phone_send = lambda sock, st, data, ct, cache=0: got.append(data[:8] and len(data))
for role, hp in (('main', False), ('test', True), ('test', False)):
    M.pc_role = lambda r=role: r; M._hlp_role = lambda h=hp: h
    M._web_pwa(None, 'icon-192.png', {}) if 'q' in app.MainWindow._web_pwa.__code__.co_varnames else None
print(got)
