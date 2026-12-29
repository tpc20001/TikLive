exec(open('/home/claude/hx2/load.py').read())
W=object.__new__(app.MainWindow); CF={}; SS={}
W._roster_ids=lambda:['abc','Def']; W._jh_cfg=lambda:CF; W._jh_save=lambda k:None; W._jh_S=lambda:SS; W.streamer_names={}; W._wd_log=print
print(W._host_noai('def',True)); print(W._noai()); print(W._host_noai('Def',False), W._noai())
