exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow); import re
R = re.compile(W.PF_SELF)
for t in ('對啊我是巨蟹座', '其實我今年二十五歲', '我們是巨蟹座', '你我是巨蟹座', '嗯我住在台中'):
    print(t, bool(R.search(t)))
print(W._pf_val('age', '我85年次'))
