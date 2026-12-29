exec(open('/home/claude/hx2/load.py').read())
import os
S=app._side_module('songcut'); C=app._side_module('cutplan'); ok=True
def chk(n,c,g=''):
    global ok; ok&=bool(c); print(('✔' if c else '✘ 失敗'),n,'' if c else str(g)[:300])
bt=[round(.6*i,3) for i in range(60)]; L=[[a,a+3.9,list('abcd'),[a,a+1,a+2,a+2.6],i] for i,a in enumerate((3.05,7.25,11.4,15.6))]
r=S.lycut(L,bt); chk('每句歌詞：切在開頭前一拍，在拍子上',all(.25<z[0]-t<=.85 and min(abs(t-b) for b in bt)<.01 for z,t in zip(L,r)),r); h=S.lycut(L,bt,'lineh'); chk('前半拍',all(.2<=z[0]-t<=.41 for z,t in zip(L,h)),h); o=S.lycut(L,bt,'line0'); chk('原本的還在',o==[z[0]-.05 for z in L]); chk('找不到拍子也可以',all(.3<z[0]-t<.7 for z,t in zip(L,S.lycut(L,[]))))
M=[[0,2,list('ab'),[0,1.6],0],[2.1,4,list('cd'),[2.1,3],1]]; r=S.lycut(M,bt); chk('上一句最後一個字唱出來以後才切',r[1]>=1.84,r)
Q=[[0,'a'],[5,'b'],[5.8,'a'],[12,'b']]; t=C.trans(Q,20,'fade',2.0,{'12.0':'spin'}); chk('太短的那一格過場自動縮短、單獨改的有用',t[1][1]<=.65 and t[2][1]<=.65 and t[3]==['spin',2.0] and t[1][1]/2+t[2][1]/2<.8,t); m=C.trans(Q,20,'mix',.6,{},3); chk('每刀不同：每次算都一樣',m==C.trans(Q,20,'mix',.6,{},3) and all(z[0] in C.MIX for z in m[1:]),m)
print('全部通過' if ok else '有失敗'); os._exit(0 if ok else 1)
