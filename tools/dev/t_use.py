import time
exec(open('/home/claude/hx2/load.py').read())
W=object.__new__(app.MainWindow); CF={'notalk':['b']}; SS={}
W._roster_ids=lambda:['a','b','c']; W._jh_grades=lambda:{'a':'A','d':'B'}; W._jh_cfg=lambda:CF; W._jh_save=lambda k:None; W._jh_S=lambda:SS; W.streamer_names={}; W._wd_log=lambda m:None
print(sorted(W._talkon()), sorted(W._notalk()))
print(W._jh_aiflags('b',talk=True)); print(sorted(W._notalk()))
CF['talkon'].remove('a'); W._roster_ids=lambda:['a','b','c','new']; print(sorted(W._notalk()))
print(W._host_noai('c',True), sorted(W._noai()), sorted(W._notalk()))
