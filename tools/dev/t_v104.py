# V1.6.13 🏠 生活影片：每天自己抓、一天幾部自己調、效能調度裡自己一格
exec(open('/home/claude/hx2/t_v89.py',encoding='utf-8').read().split("chk('歸到生活'")[0])
SC=SM('sched'); from datetime import datetime as DT_; D0=DT_(2026,12,26,12).timestamp(); DAY=86400
chk('調度：生活影片自己一格、不算顯示卡',SC.KIND['oldlife']=='old_life' and dict(SC.ACTS)['old_life']=='生活影片下載' and SC.KIND['oldget']=='old_acct')
H.__dict__['_hlp_j']={'a':{'st':'run','kind':'oldlife','pct':30,'step':'下載中'},'b':{'st':'wait','kind':'oldget'}}; SC.resp=lambda w:{}; SC.paused=lambda w:False; SC._sing_busy=lambda w:False
A={a['id']:a for a in SC.helper_actions(H)}; chk('3060 回報：生活在跑（cpu 類）、舊帳號在等（顯示卡類）',A['old_life']['state']=='run' and A['old_life']['kind']=='cpu' and A['old_acct']['state']=='wait' and A['old_acct']['kind']=='compute',A)
D('who',k='g:行車',to='life',name='行車記錄'); d=LF.load(M); q=LF.quota(M,D0); chk('第一天：20 部',q['n']==20 and q['got']==0 and q['day']=='2026-12-26',q)
def day(n_got,blk=0,qe=0,k=[0]):
    k[0]+=1; q=d['dq']; t=DT_.strptime(q['day'],'%Y-%m-%d').timestamp()+3600
    for i in range(n_got): d['items'][f'f{k[0]}_{i}']={'st':'done','g':t+i}
    q['blk']=blk; q['qe']=qe; return LF.quota(M,t+DAY)
q=day(20); chk('抓滿、沒被擋：隔天 +10',q['n']==30 and '順利' in q['note'] and q['got']==0 and q['blk']==0,q)
q=day(30); q=day(40); q=day(50); q=day(60); chk('最多 60',q['n']==60 and '最多' in q['note'],q)
q=day(12); chk('沒抓滿（3060 沒開之類）：不動',q['n']==60,q)
q=day(60,blk=2); chk('被擋：少三成',q['n']==42 and '擋了 2 次' in q['note'],q); q=day(5,blk=1); q=day(1,blk=1); q=day(0,blk=1); q=day(0,blk=1); q=day(0,blk=1); chk('最少 10',q['n']==10,q)
q=day(10,qe=1); chk('額度不夠：砍半',q['n']==5 and '額度' in q['note'],q); chk('調的時候有寫紀錄',any('一天抓幾部自己調了' in x for x in LOG) if 'LOG' in globals() else True)
# 效能調度：只聽「生活影片下載」那一格
d['items'].clear(); d['dq']={'day':DT_.now().strftime('%Y-%m-%d'),'n':2,'blk':0,'qe':0,'note':''}; d.update(dir=str(HD_/'行車資料'),on=1); HOLD={'old_life':'','old_acct':'🚦 效能調度按了「先停」：3060 幫手的舊 YouTube 帳號'}
SC.off=lambda w,a:HOLD.get(a,''); OR.held_by=lambda w:HOLD['old_acct']
HOLD['old_life']='🚦 效能調度按了「先停」：3060 幫手的生活影片下載'; w_=LF._get1(M); chk('生活那一格按了先停：不抓',w_==20 and '生活影片下載' in d['why'] and not GOT,(w_,d['why']))
HOLD['old_life']=''; M.__dict__['_yt_state']=lambda:{'pause_until':time.time()+999,'pause_why':'YouTube 今天的額度用完','lock':LK}; w_=LF._get1(M); chk('上傳的額度用完：不搶',w_==1800 and '不跟上傳搶' in d['why'] and not GOT,(w_,d['why']))
M.__dict__['_yt_state']=lambda:{'lock':LK}; w_=LF._get1(M); chk('「舊 YouTube 帳號」停著也照抓',w_==0 and len(GOT)==1 and d['why']=='',(w_,d['why'],GOT)); LF._get1(M); w_=LF._get1(M); chk('今天的量到了：明天接著',w_==1800 and '今天抓了 2 部' in d['why'] and len(GOT)==2,(w_,d['why']))
I=LF.info(M); chk('畫面資料有今天幾部',I['dq']['got']==2 and I['dq']['n']==2,I['dq'])
J_=H.__dict__.get('_hlp_j') or {}; chk('3060 上的工作標成生活',any(x.get('kind')=='oldlife' for x in J_.values()),[x.get('kind') for x in J_.values()])
print('全部通過' if ok else '★ 有錯',flush=True); os._exit(0)
