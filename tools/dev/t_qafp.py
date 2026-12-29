exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
# 每組：觀眾問 (t) → 主播字幕
cases = [
 ('主播幾歲', ['我等一下十點要下播', '謝謝大哥十個小心心']),
 ('妳多高', ['今天只剩三十分鐘', '我們來衝一百萬']),
 ('主播什麼星座', ['我要去喝水', '你猜啊']),
 ('姊姊住哪', ['我今天去台北玩', '台中的朋友在嗎']),
 ('主播幾公斤', ['五十', '不要問啦']),
 ('主播有男朋友嗎', ['沒有啦', '單身很久了']),
 ('主播幾歲', ['你猜我幾歲', '二十五啦']),
 ('妳是哪裡人', ['我台南人啦']),
 ('主播生日幾號', ['我生日十月十號']),
 ('主播多高', ['我覺得那個人很高', '他大概一百八']),
]
subs = []; cms = []; T = 100
for q, ls in cases:
    cms.append((T, 'v%d' % T, q))
    for i, l in enumerate(ls): subs.append([T + 5 + i * 8, T + 8 + i * 8, l])
    T += 400
W._stt_sub = lambda sid, v='': {'segs': subs}
W._web_db = lambda sql, a=(): [(x[0], x[1], x[2], x[1]) for x in cms] if 'comments' in sql else []
for r in W._pf_session(1, 'x'): print(r[0], r[1], r[2], r[3], '|', [x[1] for x in r[4]['sub'][:3]])
