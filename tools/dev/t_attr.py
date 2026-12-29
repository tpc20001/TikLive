exec(open('/home/claude/hx2/load.py').read()); import re,glob,os
A=os.path.dirname(app.__file__); src=open(A+'/app.py').read(); i=src.index('class MainWindow'); defs=set(re.findall(r'^    def (\w+)',src[i:],re.M))|set(re.findall(r'^    (\w+) *=',src[i:],re.M))|set(re.findall(r'self\.(\w+) *=',src))
s=open(A+'/hlp2.py').read(); own=set(re.findall(r'def (\w+)',s))
print('不存在：',{n for n in re.findall(r"\b(?:w|win|self|h)\.([A-Za-z_]\w*)\(",s) if n not in own|defs})
