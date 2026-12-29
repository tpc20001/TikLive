const {chromium}=require('playwright'),fs=require('fs');(async()=>{const b=await chromium.launch();const p=await b.newPage();let n=0,ver='1.5.81';const S0=JSON.parse(fs.readFileSync('/tmp/s79.json','utf8'));
await p.route('**/*',r=>{const u=r.request().url();if(u.endsWith('/x')){n++;return r.fulfill({contentType:'text/html',body:fs.readFileSync('/tmp/s79.html','utf8')});}if(u.includes('sched/state'))return r.fulfill({contentType:'application/json',body:JSON.stringify({...S0,ver,t:Date.now()/1000})});return r.fulfill({body:'{}',contentType:'application/json'});});
await p.goto('http://t.local/x');await p.waitForTimeout(4000);const a=n;ver='1.5.82';await p.waitForTimeout(9000);const c=n;await p.waitForTimeout(8000);
console.log(a===1&&c===2&&n===2?'全部通過':'★ 有錯',a,c,n);await b.close();})();
