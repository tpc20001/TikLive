const {chromium}=require('playwright'),fs=require('fs');(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:412,height:900}}),e=[];p.on('pageerror',x=>e.push(x.message));const ck=(n,c,g)=>console.log(c?'✔':'✘',n,c?'':JSON.stringify(g||'').slice(0,600));
const REAL=JSON.parse(fs.readFileSync('/tmp/info_real.json','utf8'));let mode='slow',n=0;
await p.route('**/*',async r=>{const q=r.request(),u=decodeURIComponent(q.url());if(u.includes('/x'))return r.fulfill({contentType:'text/html',body:fs.readFileSync('/tmp/phone.html','utf8')});
 if(u.includes('oldyt/info')){n++;
  if(mode==='slow'){await new Promise(z=>setTimeout(z,3200));mode='part';}
  if(mode==='part')return r.fulfill({json:{...REAL,plan:null,life:null,calc:{nm:'主播核對表',sec:7},st:{stuck:[],err:{},pend:['plan','life']}}});
  if(mode==='stuck')return r.fulfill({json:{...REAL,run1:null,calc:null,st:{stuck:[{k:'run1',nm:'一場一場做的進度',sec:300}],err:{'生活影片':'KeyError'},pend:['run1']}}});
  if(mode==='bad')return r.fulfill({json:{...REAL,run1:{...REAL.run1,step:null},calc:null,st:{stuck:[],err:{},pend:[]}}});
  if(mode==='err')return r.fulfill({json:{error:'ValueError: x'}});
  return r.fulfill({json:REAL});}
 return r.fulfill({json:{ok:false}});});
await p.goto('http://t.local/x#tool/oldyt');await p.waitForTimeout(2300);let t=await p.innerText('#sbody');ck('等的時候寫第幾秒',/讀取中…（\d 秒）/.test(t),t);
await p.waitForTimeout(1600);t=await p.innerText('#sbody');ck('先顯示算好的、寫正在算哪一塊',t.includes('還在算：主播核對表（第 7 秒）')&&t.includes('主播核對表還在算')&&t.includes('連結舊帳號')&&t.includes('全部')&&!t.includes('讀取中'),t.slice(0,500));await p.screenshot({path:'/tmp/d15_part.png'});
mode='real';await p.waitForTimeout(3000);t=await p.innerText('#sbody');ck('真的資料（伺服器算出來的那一包）畫得出來',t.includes('主播全部')&&t.includes('確定要做')&&t.includes('SortCut 那批')&&t.includes('生活影片')&&!t.includes('還在算')&&!t.includes('畫不出來'),t.slice(0,300));await p.screenshot({path:'/tmp/d15_real.png',fullPage:false});
const rows=await p.locator('.oyR').count();ck('主播清單有列出來',rows>10,rows);
await p.evaluate(()=>{location.hash='tools';});await p.waitForTimeout(300);mode='stuck';await p.evaluate(()=>{location.hash='tool/oldyt';});await p.waitForTimeout(1500);t=await p.innerText('#sbody');ck('有一塊卡住：其他照樣能用、寫清楚',t.includes('「一場一場做的進度」算了 5 分鐘還沒好')&&t.includes('「生活影片」算不出來（KeyError）')&&t.includes('主播全部')&&t.includes('進度還在算'),t.slice(0,600));
await p.evaluate(()=>{location.hash='tools';});await p.waitForTimeout(300);mode='bad';await p.evaluate(()=>{location.hash='tool/oldyt';});await p.waitForTimeout(1500);t=await p.innerText('#sbody');ck('有一塊畫不出來：只有那一塊寫錯誤，其他照樣',t.includes('「一場一場做的進度」這一塊畫不出來')&&t.includes('主播全部')&&t.includes('SortCut 那批'),t.slice(0,600));
await p.evaluate(()=>{location.hash='tools';});await p.waitForTimeout(300);mode='err';n=0;await p.evaluate(()=>{location.hash='tool/oldyt';});await p.waitForTimeout(1200);t=await p.innerText('#sbody');ck('伺服器回錯誤：寫出來、會再試',t.includes('讀不到：ValueError: x')&&t.includes('10 秒後再試'),t);
ck('沒有沒接住的錯誤',!e.length,e);await b.close();})();
