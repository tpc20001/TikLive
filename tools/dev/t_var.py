exec(open('/home/claude/hx2/load.py').read())
W = object.__new__(app.MainWindow)
T = [('height','我身高一米六'),('height','我一米六五'),('height','我一六二'),('height','我身高162'),('height','我才155公分'),('height','我有170cm'),
     ('weight','我四十八公斤'),('weight','我九十斤'),('weight','我體重50'),
     ('age','我今年二十'),('age','我00年的'),('age','我九零後'),('age','我今年25'),('age','我民國88年生的'),
     ('bday','我生日是十二月三號'),('bday','我12月3號生日'),('bday','我生日在聖誕節'),('bday','我是七月生的'),
     ('star','我是巨蟹'),('star','我上升處女'),('job','我是護理師'),('job','我還在讀大學'),('job','我在當老師'),('pet','我家有一隻柯基'),('love','我單身'),('blood','我O型的')]
for c,t in T: print(c, t, '→', W._pf_val(c,t))
