exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
L = """謝謝哥哥的玫瑰 愛你喔
我今天好累喔 剛下班
你們吃飯了沒
我等一下要去洗澡
我跟你們說我今天遇到一個很誇張的事情
我媽說我太瘦了
我覺得這首歌很好聽
我想要喝珍奶
我們來PK好不好
我一百五十八啦不要再問了
我昨天熬夜到三點
我最喜歡的歌手是周杰倫
我的貓今天咬我
我上次去台北的時候遇到粉絲
我在高雄長大的
我二十三了啦
我其實是處女座的
我覺得天蠍座的男生很可怕
我今年要去考駕照
我有在吃保健食品
我男朋友?沒有啦
我國中的時候很胖
我三十公斤的時候
我最近在減肥
我要開始唱歌囉
我妹妹是射手座
我前男友是巨蟹座
我是做美甲的
我養了兩隻貓
我是A型
我覺得我是E人
我的MBTI是ENFP
我下個月要搬家
我們家住在新北
我剛剛去拿外送""".split('\n')
subs = [[i * 10.0, i * 10 + 3, t] for i, t in enumerate(L)]
W._stt_sub = lambda sid, v='': {'segs': subs}; W._web_db = lambda sql, a=(): []
for r in W._pf_session(1, 'x'): print(r[0], r[1], '|', [x[1] for x in r[4]['sub'][:1]])
