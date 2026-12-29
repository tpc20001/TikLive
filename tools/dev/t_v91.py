src=open('/home/claude/hx2/t_v87.py',encoding='utf-8').read().splitlines()
i=next(n for n,l in enumerate(src) if l.startswith('M=mk(False)')); exec('\n'.join(src[:i+1]))
UP=[False]; HOLD=['']; SM('sched').off=lambda w,a:HOLD[0]
def http(path,data=None,raw=None,timeout=0):
    if not UP[0]: raise OSError('timed out')
    return {'ok':True,'st':'gone'}
M.__dict__['_hlp_http']=http; x={'v':'a','u':'amy','nm':'艾咪','st':'run','k':1,'tk':{},'ps':[{'v':'a'*11,'w':1,'d':5}]}; OR.load(M)['items'][:]=[x]
for _ in range(20): x['nt']=0; OR._one(M,x)
chk('3060 關機很久：不算失敗、寫開機後自己接',x['st']=='run' and not x.get('bad') and '開機' in x['msg'],x); HOLD[0]='🚦 效能調度按了「先停」：3060 幫手的舊 YouTube 帳號'; UP[0]=True; x['nt']=0; OR._one(M,x); chk('被先停：不送、寫原因',x['st']=='run' and '先停' in x['msg'] and 'jid' not in x['ps'][0],x); chk('自動的也不抓新的','先停' in OR.fill(M) or OR.cur(M))
HOLD[0]=''; M.__dict__['_hlp_http']=lambda path,data=None,raw=None,timeout=0:{'ok':True,'id':'f'*16} if data['op']=='start' else {'ok':True,'st':'done','size':9}; x['nt']=0; OR._one(M,x); chk('放行、開機：自己接著做',x['k']==2,x)
x.update(k=1); x['ps'][0].pop('size'); x['ps'][0]['jid']='f'*16; M.__dict__['_hlp_http']=lambda path,data=None,raw=None,timeout=0:{'ok':True,'st':'gone'}; x['nt']=0; OR._one(M,x); chk('3060 重開過：重新下載、不算失敗',not x.get('bad') and x['st']=='run' and 'jid' not in x['ps'][0],x)
print('全部通過' if ok else '★ 有錯',flush=True); os._exit(0)
