import json,time
exec(open('/home/claude/hx2/load.py').read())
W=object.__new__(app.MainWindow)
DB={'yt_blocked.json':{'v':{'aaaaaaaaaaa':{'sid':8810,'why':'版權封鎖（全世界）','t':1},'bbbbbbbbbbb':{'sid':9000,'why':'版權封鎖（台灣看不到）','t':1},'ccccccccccc':{'sid':8000,'why':'版權封鎖（全世界）','t':1}},'t':time.time()}}
W._yt_json=lambda n,d: json.loads(json.dumps(DB.get(n,d)))
W._yt_save=lambda n,b: DB.__setitem__(n,json.loads(json.dumps(b)))
W._sid_users=lambda L:{8810:'hana'}; W._others=lambda:{}; W.streamer_names={'hana':'韓好甜'}
W._wd_log=print; W._yt_access=lambda:'x'; W._yt_urls=lambda:('', 'https://api')
print([ (r['sid'],r['st']) for r in W._yt_blk_pub()['L']])
print(W._yt_blk_set('aaaaaaaaaaa','doing'), W._yt_blk_set('ccccccccccc','doing'), W._yt_blk_set('zz','doing'))
print([ (r['sid'],r['st']) for r in W._yt_blk_pub()['L']])
for k in ('aaaaaaaaaaa','ccccccccccc'): DB['yt_blocked.json']['v'][k]['st_t']=time.time()-6000
items=[{'id':'aaaaaaaaaaa','status':{},'contentDetails':{}},{'id':'ccccccccccc','status':{},'contentDetails':{'regionRestriction':{'blocked':['TW']}}}]
W._yt_http=lambda *a,**k:(200,{},json.dumps({'items':items}).encode())
W._yt_blk_check()
p=W._yt_blk_pub(); print(p['fixed'],[ (r['sid'],r['st'],r['n']) for r in p['L']])
