exec(open('/home/claude/hx2/load.py').read())
open('/tmp/b03/phone.html','w').write(app._phone_html())
pc = app._side_module('webpc_page'); h=pc._sh_html(app.__dict__); import json
for a,b in (('__BASE__',''),('__THEMES__',json.dumps(app.THEMES)),('__MODE__','dark'),('__PCNAME__','x'),('__PCDIG__',''),('__APPVER__','1')): h=h.replace(a,b)
open('/tmp/b03/pc.html','w').write(h); print(pc.sh_check(app.__dict__), 'JHQ' in open('/tmp/b03/pc.html').read()); os._exit(0)
