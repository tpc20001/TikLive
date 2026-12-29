import ast,re,collections,sys,glob
src={p:open(p,encoding='utf-8').read() for p in glob.glob('app/*.py')+glob.glob('tools/**/*.py',recursive=True)+glob.glob('*.py')}
words=collections.Counter()
for s in src.values(): words.update(re.findall(r'[A-Za-z_]\w*',s))
A=src['app/app.py']; T=ast.parse(A); D=[]
def walk(b,q,cls):
    for n in b:
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
            D.append((q+n.name,n.name,(n.decorator_list[0].lineno if n.decorator_list else n.lineno),n.end_lineno,cls))
        elif isinstance(n,ast.ClassDef): walk(n.body,q+n.name+'.',n.name)
walk(T.body,'','')
L=A.splitlines(); tot=0; out=[]
defs=collections.Counter(d[1] for d in D)
qt=set('paintEvent mousePressEvent sizeHint minimumSizeHint heightForWidth hasHeightForWidth'.split())
for q,n,a,b,c in D:
    inner=len(re.findall(r'\b'+n+r'\b','\n'.join(L[a-1:b])))
    if words[n]-inner<=0 and not n.startswith('__') and not n.endswith('Event') and n not in qt: out.append((q,a,b,b-a+1)); tot+=len('\n'.join(L[a-1:b]).encode())
out.sort(key=lambda x:-x[3]); print(len(D),'funcs; unused',len(out),'bytes',tot)
for x in out[:int(sys.argv[1]) if len(sys.argv)>1 else 60]: print(x)
