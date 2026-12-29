const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const errs=[];const c=await b.newContext();const m=await c.newPage();m.on('pageerror',e=>errs.push(e.message));
 await m.goto('http://127.0.0.1:9061/view#v='+'a'.repeat(40));await m.waitForTimeout(1800);
 console.log('wrong key → st:',await m.textContent('#st'),'| login shown:',await m.evaluate(()=>document.querySelector('#login').classList.contains('on')),'| machines:',await m.evaluate(()=>document.querySelectorAll('.mc').length));
 console.log('errs',errs);await b.close();})();
