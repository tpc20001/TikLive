// V1.6.15 核對視窗：按「生活」「新增」以後，打名字那一格和確定的按鈕要看得到（以前在捲動區下面，看起來像沒反應）
const {chromium}=require('playwright'),fs=require('fs');(async()=>{const b=await chromium.launch(),e=[],post=[];const ck=(n,c,g)=>console.log(c?'✔':'✘',n,c?'':JSON.stringify(g||'').slice(0,500));
const REAL=JSON.parse(fs.readFileSync('/tmp/info_real.json','utf8'));const k0=REAL.plan.P.find(z=>!z.st).k;
for(const [W,H] of [[412,800],[390,660],[1100,900]]){const p=await b.newPage({viewport:{width:W,height:H}});p.on('pageerror',x=>e.push(x.message));
await p.route('**/*',r=>{const q=r.request(),u=decodeURIComponent(q.url());if(u.includes('/x'))return r.fulfill({contentType:'text/html',body:fs.readFileSync(process.env.PG||'/tmp/phone.html','utf8')});
 if(u.includes('oldyt/info'))return r.fulfill({json:REAL});
 if(u.includes('oldyt/pick'))return r.fulfill({json:{ok:true,me:{k:k0,name:'行車記錄器前鏡頭',all:230,h:120,a:1700000000,z:1760000000,st:'',to:'',tn:''},F:[1,2,3,4,5,6].map(i=>'行車記錄器前鏡頭_2024010'+i+'_083000_很長很長的檔名.mp4'),V:['a','b','c','d','e','f'],L:[1,2,3,4,5,6,7,8,9].map(i=>({u:'u'+i,name:'主播'+i,g:'A',s:0,b:1})),sim:[1,2,3,4,5,6,7,8].map(i=>({k:'g:像'+i,name:'行車記錄器後鏡頭'+i,n:10+i}))}});
 if(q.method()==='POST'){post.push(q.postDataJSON());return r.fulfill({json:{ok:true,message:'歸到生活'}});}
 return r.fulfill({json:{ok:false}});});
await p.goto('http://t.local/x#tool/oldyt');await p.waitForTimeout(1200);await p.locator('[data-wk]').first().click();await p.waitForTimeout(500);
const seen=async sel=>p.evaluate(s=>{const el=document.querySelector(s);if(!el||el.hidden)return {no:1};const r=el.getBoundingClientRect(),x=(r.left+r.right)/2,y=(r.top+r.bottom)/2,top=document.elementFromPoint(x,y);return {ok:!!top&&(top===el||el.contains(top)),y:Math.round(y),h:innerHeight,in:r.top>=0&&r.bottom<=innerHeight};},sel);
let a=await seen('#hmP [data-w=life]');ck(`${W}×${H} 不用捲就看得到四個按鈕`,a.ok&&a.in,a);
for(const c of await p.locator('#hmP [data-sm]').all())await c.check();
await p.click('#hmP [data-w=life]');await p.waitForTimeout(200);a=await seen('#hmP [data-lc="行車記錄"]');const i=await seen('#hmP .oyLf input');ck(`${W}×${H} 按「生活」：資料夾名字那一格和「歸到生活」馬上看得到`,a.ok&&a.in&&i.ok&&i.in,{a,i});
const on=await p.evaluate(()=>document.querySelector('#hmP [data-w=life]').classList.contains('on'));ck(`${W}×${H} 按下去的按鈕有亮起來`,on);
const l=await seen('#hmP .hmL');ck(`${W}×${H} 下面的主播清單還在`,!l.no,l);
if(W===412){await p.screenshot({path:'/tmp/who_life.png'});await p.click('#hmP [data-lc="行車記錄"]');await p.waitForTimeout(400);const x=post.at(-1);ck('送出去：歸到生活、勾的 8 堆一起',x&&x.op==='who'&&x.to==='life'&&x.name==='行車記錄'&&x.also&&x.also.length===8,x);}
else{await p.click('#hmP [data-w=new]');await p.waitForTimeout(200);a=await seen('#hmP [data-w=newok]');const lf=await p.evaluate(()=>document.querySelector('#hmP .oyLf').hidden);ck(`${W}×${H} 按「新增」：名字那一格看得到、生活那一格收起來`,a.ok&&a.in&&lf,a);}
await p.close();}
ck('沒有錯誤',!e.length,e);await b.close();})();
