exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
for t in ('我今年二十五歲', '我十八歲的時候', '我二十歲就出來工作', '我25歲啦', '我是主播'): print(t, W._pf_val('age', t), W._pf_val('job', t))
