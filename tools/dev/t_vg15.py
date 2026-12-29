import tempfile,hashlib,os
exec(open('/home/claude/hx2/load.py').read())
W=object.__new__(app.MainWindow)
r=app.Path(tempfile.mkdtemp()); W._edit_roots=lambda:[r]
W._hist_ranges=lambda sid:[(0,120,'a.mp4',0)]
for sid,step in ((1,15),(2,30)):
    d=r/'_thumbs'/f"{sid}_{hashlib.md5(b'a.mp4').hexdigest()[:10]}_g360"; d.mkdir(parents=True)
    for t in range(0,120,step): open(d/f'{t}.jpg','w').write('x')
    m=W._vg_sheet_meta(sid)[0]; print(sid,m[7],m[5],sum(1 for p in m[6] if p))
W._jh_load=lambda k,d:{'vg15_sid':100}
print(W._vg_step(101),W._vg_step(100))
W._jh_load=lambda k,d:{}
print(W._vg_step(5))
