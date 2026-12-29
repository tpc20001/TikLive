exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
for t in ('我下禮拜要去日本玩', '我最近感冒了', '我搬家了啦', '我要去廁所一下', '我明天要考試', '我剛去吃飯'): print(t, W._pf_val('news', t))
