exec(open('/home/claude/hx2/load.py').read())
import time
W = object.__new__(app.MainWindow)
W._pf_quick = lambda u: [['♋ 星座', '巨蟹座', 2, 0], ['📏 身高', '162 cm', 2, 0]]
print(repr(W._pf_live_ans('a', '主播多高')))
time.sleep(0.3)
for t in ['主播多高', '妳什麼星座?', '今天好冷', '主播幾歲', '']: print(t, repr(W._pf_live_ans('a', t)))
