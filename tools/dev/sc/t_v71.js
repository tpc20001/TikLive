const {chromium}=require('playwright');const fs=require('fs');(async()=>{let br;try{br=await chromium.launch();}catch(e){br=await chromium.launch({executablePath:'/opt/pw-browsers/chromium'});}
for(const w of [390,1100]){const p=await br.newPage({viewport:{width:w,height:900}}),errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.route('**/*',r=>r.request().url().endsWith('/x')?r.fulfill({contentType:'text/html',body:fs.readFileSync('/tmp/phone.html','utf8')}):r.fulfill({json:{ok:true,items:[],sections:[]}}));
await p.goto('http://t.local/x');await p.waitForTimeout(700);
const o=await p.evaluate(async()=>{location.hash='tools';await new Promise(r=>setTimeout(r,500));viewTools();
 const C=[...document.querySelectorAll('.wsCard')].map(b=>[b.querySelector('.wsNo')?.textContent,b.querySelector('b').textContent,b.dataset.tl]);
 const ov=[...document.querySelectorAll('.wsCard')].filter(b=>{const a=b.querySelector('.wsNo').getBoundingClientRect(),t=b.querySelector('b').getBoundingClientRect(),i=b.querySelector('i').getBoundingClientRect();return a.bottom>t.top||a.left<i.left+24;}).length;
 return {C,uniq:new Set(C.map(x=>x[0])).size===C.length,ov,n:toolName('keep'),emg:toolName('emg'),host:toolName('host'),gifs:toolName('gifs'),q:qsLocal().filter(x=>x.t.startsWith('A01')||x.t.startsWith('D01')).map(x=>x.t),heads:[...document.querySelectorAll('.tgh')].map(x=>x.textContent)}});
if(w===390)console.log(o.heads.join(' | '));if(w===390)for(const x of o.C)console.log(x.join(' '));delete o.C;delete o.heads;console.log(w,JSON.stringify(o),errs);await p.screenshot({path:`/tmp/tools_${w}.png`});}
await br.close();})();
