exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
subs = [[100, 101.2, '我是'], [101.5, 103, '巨蟹座的'], [300, 302, '天蠍啊'], [500, 502, '台中啊'], [700, 702, '他說他二十歲'], [900, 902, '二十三']]
cms = [(295, '甲', '主播什麼星座'), (495, '乙', '妳住哪'), (695, '丙', '主播幾歲'), (890, '丁', '妳幾歲啊')]
W._stt_sub = lambda sid, v='': {'segs': subs}; W._web_db = lambda sql, a=(): [(x[0], x[1], x[2], x[1]) for x in cms]
for r in W._pf_session(1, 'x'): print(r[0], r[1], r[2], r[3])
