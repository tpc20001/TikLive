import ast,subprocess,time,re
from collections import Counter
def fromsrc(src):
    T=ast.parse(src); ns={'time':time,'re':re,'Counter':Counter}
    exec(compile(ast.Module([n for n in T.body if isinstance(n,ast.FunctionDef) and n.name in('_pylight_plan','_pylight_slim')],[]),'p','exec'),ns); return ns['_pylight_plan']
def git(ref): return subprocess.run(['git','-C','/home/claude/tiklive','show',ref+':app/app.py'],capture_output=True,text=True).stdout
