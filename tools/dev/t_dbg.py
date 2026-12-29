exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
for t in ['我是天蝎座','我是天平座','我是白羊座','我是人馬座','我是處女','我是狮子座','我是水瓶','我是双鱼座','我是魔羯座']: print(t, W._pf_val('star',t))
