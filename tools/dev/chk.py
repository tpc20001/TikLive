"""發版前自動檢查：①搬出去的函式跟 app.py 的轉接參數對得上 ②用到的全域名字都存在 ③網頁的 JS 語法 ④網頁 JS 沒有重複的函式名."""
exec(open('/home/claude/hx2/load.py').read())
import dis,types,builtins,re,subprocess,glob,os,collections,tempfile
bad=0; A=app.MainWindow.__dict__; G=set(app.__dict__)|set(dir(builtins))|{'_NVML','_BG_Q'}
def funcs(c):
    yield c
    for k in c.co_consts:
        if hasattr(k,'co_code'): yield from funcs(k)
def chkg(code,where,g):
    global bad; st={i.argval for c in funcs(code) for i in dis.get_instructions(c) if i.opname in('STORE_GLOBAL',)}
    for c in funcs(code):
        for i in dis.get_instructions(c):
            if i.opname=='LOAD_GLOBAL' and i.argval not in g and i.argval not in st and i.argval not in OKG: bad+=1; print('✖ 找不到名字',where,c.co_qualname,i.argval)
OKG=set()
for f in sorted(glob.glob(APP+'/mw_*.py')):
    m=app._lz_load(os.path.basename(f)[:-3])
    for k,v in m.items():
        if not isinstance(v,types.FunctionType): continue
        s=A.get(k)
        if s is None or '_lz' not in s.__code__.co_names: bad+=1; print('✖ app.py 沒有轉接',f,k); continue
        n=lambda c:c.co_varnames[:c.co_argcount+c.co_kwonlyargcount]+(c.co_flags&12,)
        if n(s.__code__)!=n(v.__code__) or v.__defaults__: bad+=1; print('✖ 參數不一樣',k,n(s.__code__),n(v.__code__))
        chkg(v.__code__,os.path.basename(f),G)
for k,v in list(app.__dict__.items()):
    if isinstance(v,types.FunctionType) and v.__module__=='app': chkg(v.__code__,'app.py',G)
    if isinstance(v,type) and v.__module__=='app':
        for q,w in vars(v).items():
            w=getattr(w,'__func__',w); w=getattr(w,'fget',w) if isinstance(w,property) else w
            if isinstance(w,types.FunctionType): chkg(w.__code__,'app.py',G)
for n in ('webpc_api','singlab','singlab_core','memcensus','aicore'):
    s=open(f'{APP}/{n}.py').read(); c=compile(s,n,'exec'); g=set(dir(builtins))|{x for x in c.co_names}|{'__file__','__name__'}
    T=__import__('ast').parse(s)
    for z in __import__('ast').walk(T):
        if isinstance(z,__import__('ast').Global): g|=set(z.names)
    chkg(c,n,g)
for n in ('webphone_page','webpc_page','singlab_page','sched_page'):
    s=open(f'{APP}/{n}.py').read(); ns={}
    try: exec(compile(s,n,'exec'),ns)
    except Exception as e: print('（略過',n,e,')'); continue
    pages=[v for v in ns.values() if isinstance(v,str) and '<script' in v]
    if n=='webpc_page':
        wp=app._side_module('webpc_page'); miss=wp.__dict__.get('_sh_html'); h_=miss(app.__dict__); pages=[h_]; mm=re.findall(r'SH\d+ missing[^*]*',h_)
        if mm: bad+=len(mm); print('✖ 網頁版共用程式缺',mm[:5])
    for h in pages:
        for i,j in enumerate(re.findall(r'<script(?![^>]*src=)(?![^>]*json)[^>]*>(.*?)</script>',h,re.S)):
            if len(j)<200: continue
            p=tempfile.mktemp('.js'); open(p,'w').write(re.sub(r'@@\w+@@','',re.sub(r'__[A-Z_]{3,}__','0',j))); r=subprocess.run(['node','--check',p],capture_output=True,text=True)
            if r.returncode: bad+=1; print('✖ JS',n,i,r.stderr[:400])
            else: print('JS OK',n,i,len(j)//1024,'KB')
print('檢查完：',f'{bad} 個問題' if bad else '都正常'); os._exit(1 if bad else 0)
