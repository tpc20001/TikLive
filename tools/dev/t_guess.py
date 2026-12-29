exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
subs = [[100, 104, '你們猜猜我幾歲'], [110, 112, '不對喔再猜'], [125, 128, '答對了'], 
        [500, 504, '猜看看我什麼星座'], [520, 523, '對！巨蟹座'],
        [900, 904, '猜猜我多高'], [920, 923, '很接近了'], [930, 933, '差一點']]
cms = [(105, 'a', '20'), (115, 'b', '30歲'), (122, 'c', '26'), (510, 'd', '獅子'), (910, 'e', '160'), (928, 'f', '158')]
W._stt_sub = lambda sid, v='': {'segs': subs}
W._web_db = lambda sql, a=(): [(x[0], x[1], x[2], x[1]) for x in cms] if 'comments' in sql else []
for r in W._pf_session(1, 'x'): print(r[0], r[1], r[2], r[3], r[4].get('cm'))
