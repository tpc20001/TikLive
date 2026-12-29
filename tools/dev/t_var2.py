exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
for c,t in [('height','我身高一六二'),('height','身高一五八啦'),('star','我上升處女座'),('star','我太陽巨蟹座'),('star','我是處女座'),('star','我月亮是天蠍座'),('bday','我國慶生日'),('age','我98年生'),('age','我今年賺了二十萬'),('age','我今年25塊'),('age','我九八年的時候')]:
    print(c,t,'→',W._pf_val(c,t))
print(W._pf_bare('height','一六二'), W._pf_bare('height','一百六十二'))
