// V1.6.33 中途斷線、接成一支的 YouTube：跳到某一刻、播到哪，跟留言的時間對得上
const fs=require('fs');let ok=true;const chk=(n,c,g)=>{ok=ok&&!!c;console.log((c?'✔':'✘ 失敗')+' '+n+(c?'':' '+JSON.stringify(g)));};
const P=fs.readFileSync('/tmp/phone.html','utf8'),C=fs.readFileSync('/tmp/pc.html','utf8');
const fn=(s,n)=>{const i=s.indexOf('function '+n+'(');let d=0,j=s.indexOf('{',i);for(let k=j;k<s.length;k++){if(s[k]==='{')d++;if(s[k]==='}'&&--d===0)return s.slice(i,k+1);}};
const M={L0:100,url:'https://youtu.be/aaaaaaaaaaa',rg:[[5,105,0],[165,265,100],[300,400,200]]},S={L0:3,url:'https://youtu.be/bbbbbbbbbbb'},N={L0:600,url:'https://youtu.be/ccccccccccc'};
const F=new Function('RP',['ytBeg','ytPos','ytLive','ytPick'].map(n=>fn(P,n)).join('\n')+';return {ytBeg,ytPos,ytLive,ytPick};');
const a=F({d:{yt:[M,N]}}),b=F({d:{yt:[S]}});
chk('手機：三段都跳得準',[25,185,320].map(t=>a.ytPos(M,t)).join()==='20,120,220',[25,185,320].map(t=>a.ytPos(M,t)));
chk('手機：播到哪，換回開播後的時間也準',[20,120,220].map(c=>a.ytLive(M,c)).join()==='25,185,320');
chk('手機：來回換算一樣',Array.from({length:300},(_,i)=>i).every(c=>Math.abs(a.ytPos(M,a.ytLive(M,c))-c)<1e-9||c%100===0));
chk('手機：斷線那段貼到前一段尾巴',a.ytPos(M,140)===100);
chk('手機：一開始就選得到這一支、後面選下一支',a.ytPick(10)===M&&a.ytPick(650)===N&&a.ytBeg(M)===5);
chk('手機：只有一段的跟以前一樣',b.ytPos(S,13)===10&&b.ytLive(S,10)===13&&b.ytPick(0)===S&&b.ytPos(S,1)===0);
const m=n=>{const i=C.indexOf('  '+n+'(y');let d=0,j=C.indexOf('{',i);for(let k=j;k<C.length;k++){if(C[k]==='{')d++;if(C[k]==='}'&&--d===0)return C.slice(i,k+1);}};
const H=new Function('return {ytL:[],'+['ytBeg','ytPos','ytLive'].map(m).join(',')+',ytAt(t){let p=null;for(const y of this.ytL||[])if(this.ytBeg(y)<=t+1)p=y;return p;}};')();H.ytL=[M,N];
chk('電腦：三段都跳得準、換回來也準',[25,185,320].map(t=>H.ytPos(M,t)).join()==='20,120,220'&&[20,120,220].map(c=>H.ytLive(M,c)).join()==='25,185,320'&&H.ytAt(10)===M&&H.ytAt(700)===N);
chk('頁面上沒有留下舊的算法',!P.includes('RYT.L0')&&!C.includes('this.ytCur.L0'));
console.log(ok?'全部通過':'★ 有錯');process.exit(ok?0:1);
