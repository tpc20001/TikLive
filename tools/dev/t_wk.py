import json,time,os,tempfile
exec(open('/home/claude/hx2/load.py').read())
W=object.__new__(app.MainWindow); now=time.time()
Q=[{'t':now-86400*i/10,'state':'ready' if i%3 else 'wait','done_t':(now-86400*i/12) if i%3 else 0} for i in range(80)]
W._yt_q=lambda:{'items':Q}
W._hlp_ai_stat=lambda:{'qn':900}
W._hl_state=lambda:{'left':1806}; W._jh_S=lambda:{'qn':138}
d=tempfile.mkdtemp(); open(d+'/1.json','w').write('{}'); W._hl_dir=lambda:app.Path(d)
W._jh_load=lambda k,df:{'1':{'t':now-100},'2':{'t':now-90000}}
W._web_sessions=lambda n,frm:[{'ts':now-100},{'ts':now-200}]
rows=[{'t':now-k*60,'jobs':{'hl':{'q':1806+k//60},'jh':{'q':138+k//300}}} for k in range(0,3*1440,1)]
W._res_rows=lambda a,b:rows[::-1]
W.__dict__['_hlp_pc']=(now,{'sum':{'k24':{'ai':40,'stt':12,'emb':30,'err':2}}})
o=W._wk_sum(); print(json.dumps({k:v for k,v in o.items() if k!='bk'},ensure_ascii=False))
for b in o['bk']: print(b['lb'],b['now'],b['rate'],b['eta'] and time.strftime('%m/%d',time.localtime(b['eta'])),len(b['pts']))
json.dump({'GET /api/pc/perf/work':o},open('/tmp/claude-0/wk.json','w'),ensure_ascii=False)
