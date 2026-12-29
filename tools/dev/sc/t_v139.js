// V1.6.35 ✂ 剪輯選歌：一首歌一張卡片、預設一列 5 欄、按加減、記住、找歌手
const {chromium}=require('playwright'),fs=require('fs');(async()=>{const b=await chromium.launch(),e=[],ck=(n,c,g)=>console.log(c?'✔':'✘',n,c?'':JSON.stringify(g||'').slice(0,500));
const N=['浪漫愛','淚海','小幸運','後來','天黑黑','Because of You (Live Acoustic)','修煉愛情','如果可以','愛人錯過','我想念我自己','說好不哭','慢冷','字字句句','有一種悲傷'],A=['A-Lin','許茹芸','田馥甄','劉若英','孫燕姿','Kelly Clarkson'];
const L=[...Array(70)].map((_,i)=>({k:'s'+i,nm:N[i%N.length]+(i>=N.length?' '+i:''),art:A[i%6],n:Math.max(1,30-i)}));
for(const [W,H] of [[360,760],[912,900],[1300,900]]){const c=await b.newContext({viewport:{width:W,height:H}}),p=await c.newPage();p.on('pageerror',x=>e.push(x.message));
await p.route('**/*',r=>{const u=decodeURIComponent(r.request().url()),J=o=>r.fulfill({json:o});if(u.includes('/x'))return r.fulfill({contentType:'text/html',body:fs.readFileSync('/tmp/phone.html','utf8')});
if(u.includes('sg/hosts'))return J({ok:true,L:[{u:'amy',nm:'小安',n:90,s:70,m:12}],P:[]});if(u.includes('sg/songs')){const q=(/q=([^&]*)/.exec(u)||[])[1]||'',M=L.filter(x=>!q||x.nm.includes(q)||x.art.includes(q));return J({ok:true,n:M.length,L:M});}
if(u.includes('sg/takes'))return J({ok:true,nm:'x',art:'',L:[1,2].map(i=>({k:String(i).repeat(12),sid:i,lb:'#'+i,w:1760000000,d:200,yt:0,bg:0,fav:0,sh:0,th:''}))});return J({ok:true});});
const S=()=>p.evaluate(()=>{const K=[...document.querySelectorAll('.sgN .sgK')],y=K[0].getBoundingClientRect().top;return{n:K.length,row:K.filter(x=>Math.abs(x.getBoundingClientRect().top-y)<3).length,t:document.querySelector('#sgCn').textContent,h:Math.max(...K.map(x=>x.offsetHeight)),ov:document.documentElement.scrollWidth-innerWidth,out:K.filter(x=>x.scrollWidth>x.clientWidth+1).length};});
await p.goto('http://t.local/x#tool/sgcut');await p.waitForTimeout(700);await p.click('[data-hu=amy]');await p.waitForTimeout(400);let s=await S();ck(`${W} 預設一列 5 張、70 首都在`,s.row===5&&s.n===70&&s.t==='5',s);ck(`${W} 沒有超出去`,s.ov<=0&&!s.out,s);console.log(s);await p.screenshot({path:`/tmp/sgc${W}.png`});
await p.click('[data-nc="1"]');s=await S();ck(`${W} 加一欄`,s.row===6&&s.t==='6',s);for(let i=0;i<6;i++)await p.click('[data-nc="-1"]');s=await S();ck(`${W} 最少 2 欄`,s.row===2&&s.t==='2',s);await p.click('[data-nc="1"]');
await p.reload();await p.waitForTimeout(900);s=await S();ck(`${W} 重開記得 3 欄`,s.row===3&&s.t==='3',s);
await p.fill('#sgSq','孫燕姿');await p.waitForTimeout(600);const t=await p.$$eval('.sgK small',x=>x.map(y=>y.textContent));ck(`${W} 打歌手找得到`,t.length>5&&t.every(y=>y==='孫燕姿'),t);
await p.fill('#sgSq','zzz');await p.waitForTimeout(600);ck(`${W} 沒有的寫出來`,(await p.innerText('#sgSl')).includes('沒有這首歌'));await p.fill('#sgSq','淚海');await p.waitForTimeout(600);await p.click('.sgK');await p.waitForTimeout(400);ck(`${W} 點卡片進去選場`,await p.locator('[data-tk]').count()===2);await c.close();}
ck('沒有程式錯誤',!e.length,e);await b.close();})();
