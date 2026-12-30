# V1.6.64 外來的（舊帳號、SortCut）只放一天傳得完的在 R 槽，其他留在 3060
src=open('/home/claude/hx2/t_v107.py',encoding='utf-8').read().split("\nOR.dayn=")[0]; exec(src)
def fillup():
    n=0
    while not OR.room(M) and n<200: add(1); M.__dict__.pop('_oldrun_dn',None); n+=1
    return n
def sent(n):
    for x in [x for x in I if x.get('up')!='ready'][:n]: x['up']='ready'; x['upt']=T_(); VI.pop(x['sid'],None)
    M.__dict__.pop('_oldrun_dn',None)
OR.quota=lambda w:20; NOW[0]=dt_.datetime(2026,12,28,9,0)
n=fillup(); chk('一天傳 20 部 → 早上也只放 20 支',n==20 and '一天傳得完的 20 支' in OR.room(M) and '放在 3060' in OR.room(M),(n,OR.room(M)))
sent(9); chk('剩 11：不補',fillup()==0); sent(1); chk('剩 10：補回 20',fillup()==10 and OR.rnum(M)==20)
for x in [x for x in I if x.get('up')!='ready'][:4]: x['rel']=T_()-3600
M.__dict__.pop('_oldrun_dn',None); chk('已經排進上傳、還沒傳完的 4 支不占明天的',OR.rcfg(M)['n']==24,OR.rcfg(M))
OR.quota=lambda w:60; M.__dict__.pop('_oldrun_dn',None); chk('名額變多：照他設的上限 50',OR.rcfg(M)['n']==50); OR.quota=lambda w:20; M.__dict__.pop('_oldrun_dn',None)
I[:]=[]; VI.clear(); add(50); M.__dict__.pop('_oldrun_dn',None); chk('更新前就放了 50 支：不再拿、也不會搬走或刪',fillup()==0 and len(I)==50 and OR.rnum(M)==50)
r=OY.do(M,'rbuf',{'n':'50'}); chk('設定時寫清楚只放一天的','留在 3060' in r['message'],r); chk('半夜快沒了：一樣補到夠傳',(sent(45),NOW.__setitem__(0,dt_.datetime(2026,12,29,2,0)),fillup())[2]>=10)
i=OR.info(M); json.dumps(i); chk('畫面的數字跟著變',i['rb']['n']==20,i['rb'])
print('全部通過' if ok else '★ 有錯'); os._exit(0)
