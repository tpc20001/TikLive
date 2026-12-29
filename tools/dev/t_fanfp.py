exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
subs = [[5000, 5003, '嗨']]
cms = [(10,'a','我在台北看你'),(20,'b','我要去台中了'),(30,'c','我住台中'),(40,'d','我是巨蟹座的'),(50,'e','我覺得主播是處女座'),(60,'f','我媽是射手座'),(70,'g','我25歲'),(80,'h','我送你一百個'),(90,'i','我172'),(100,'j','我是老師'),(110,'k','我在上班'),(120,'l','我也是A型'),(130,'m','我高雄人'),(140,'n','我十八歲的時候')]
W._stt_sub = lambda sid, v='': {'segs': subs}
W._web_db = lambda sql, a=(): [(x[0], x[1], x[2], x[1]) for x in cms] if 'comments' in sql else []
for r in W._pf_session(1, 'x'): print(r[0], r[1], r[2], (r[4] or {}).get('who'), (r[4] or {}).get('cm'))
