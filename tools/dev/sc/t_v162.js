const fs=require('fs');const D=JSON.parse(fs.readFileSync('/tmp/s162.json')),pc=fs.readFileSync('/tmp/pc.html','utf8'),ph=fs.readFileSync('/tmp/phone.html','utf8');const ck=(n,c,g)=>console.log(c?'✔':'✘',n,c?'':JSON.stringify(g).slice(0,500));
const cut=(s,a,b)=>{const i=s.indexOf(a);if(i<0)throw a;return s.slice(i,s.indexOf(b,i));};
const nick=r=>r[4]||r[3];const o=eval('({'+cut(pc,'likEst(R){','  likes(D){').trim().replace(/,$/,'')+'})');const e=o.likEst(D.R),t={};for(const x of e.A)t[x[1]]=(t[x[1]]||0)+x[3];
ck('網頁版跟伺服器算的一樣',Object.entries(D.O).every(([k,v])=>Math.abs(t[k]-v)<=1),[t,D.O]);ck('有標是估的',e.gap);
const k=x=>String(Math.round(x)),esc=x=>x,clock=()=>'',bs=(L,t)=>L.length;eval(cut(ph,'function lkGap(','function renderList(').replace(/function (\w+)\(/g,'globalThis.$1=function('));
const s=D.room,h=lkGap(s.like_room,s.like_sum,s.like_pre)+lkRow(0,...s.likes[0]);ck('手機寫得清楚',/估的/.test(h)&&/約 /.test(h)&&/收到 /.test(h)&&/開始監看以前/.test(h),h);ck('沒差的不寫估',!lkGap(100,100,0)&&!/約/.test(lkRow(0,'a',5,0,'',5)));
const N=[],lku=D.bins.map(b=>{let i=N.indexOf(b[1]);if(i<0){i=N.length;N.push(b[1]);}return [b[0],i,b[2],b[3]];}),q=lkHtml({lku,lkn:N,lk:[[0,s.like_room]],live_start:0,lkp:s.like_pre},1e12,lku.length);ck('回放也是估的',/約 /.test(q)&&/估的/.test(q),q.slice(0,300));
