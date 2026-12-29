const {chromium}=require('playwright'),fs=require('fs');(async()=>{const b=await chromium.launch();let bad=0;const ck=(n,c,g)=>{if(!c)bad++;console.log(c?'✔':'✘',n,c?'':g);};
for(const w of [390,1300]){const p=await b.newPage({viewport:{width:w,height:1000}}),e=[],set=[];p.on('pageerror',x=>e.push(x.message));const S=JSON.parse(fs.readFileSync('/tmp/s85.json','utf8'));
await p.route('**/*',r=>{const u=r.request().url();if(u.endsWith('/x'))return r.fulfill({contentType:'text/html',body:fs.readFileSync('/tmp/s79.html','utf8')});if(u.includes('sched/set')){set.push(JSON.parse(r.request().postData()));return r.fulfill({json:{ok:true}});}if(u.includes('sched/state'))return r.fulfill({json:{...S,t:Date.now()/1000}});return r.fulfill({json:{ok:true}});});
await p.goto('http://t.local/x');await p.waitForTimeout(700);await p.click('[data-pn="3060"]');const T=()=>p.evaluate(()=>document.querySelector('#pop').innerText.replace(/\s+/g,' '));
ck(w+' 一開始餘度 0、不能加',(await T()).includes('還可以分 0%')&&await p.evaluate(()=>[...document.querySelectorAll('[data-pd]')].filter(x=>+x.dataset.pd.split('|')[1]>0).every(x=>x.disabled)),await T());
const n=await p.evaluate(()=>[...document.querySelectorAll('.pnR span')].map(x=>x.innerText));const s=n.findIndex(x=>x.includes('sing')),a=n.findIndex(x=>x.includes('ai_brain'));
await p.click(`[data-pd="${s}|-5"]`);await p.click(`[data-pd="${s}|-5"]`);ck(w+' 降 10 → 餘度 10',(await T()).includes('還可以分 10%'),await T());
await p.click(`[data-pd="${a}|5"]`);await p.click(`[data-pd="${a}|1"]`);await p.click(`[data-pd="${a}|5"]`);ck(w+' 加到餘度用完就停（5+1+4）',(await T()).includes('還可以分 0%'),await T());
await p.screenshot({path:`/tmp/v85_${w}.png`});await p.click('[data-ps]');await p.waitForTimeout(300);const v=set[0]&&set[0].pcts['3060'];ck(w+' 送出去加起來 80',v&&Object.values(v).reduce((x,y)=>x+y)===80&&v['TikLive/sing']===13&&v['SortCut/ai_brain']===21,JSON.stringify(set));
ck(w+' 1060 沒有這顆',!await p.$('[data-pn="1060"]'));ck(w+' 沒破版、沒錯誤',!e.length&&await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),e);await p.screenshot({path:`/tmp/v85g_${w}.png`});}
console.log(bad?'★ 有錯':'全部通過');await b.close();})();
