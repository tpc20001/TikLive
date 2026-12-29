const {chromium}=require('playwright');(async()=>{const VK=process.argv[2];const b=await chromium.launch();const errs=[];
 const c=await b.newContext({viewport:{width:1300,height:900}});const m=await c.newPage();m.on('pageerror',e=>errs.push(e.message));m.on('console',x=>{if(x.type()==='error'&&!/401/.test(x.text()))errs.push(x.text());});
 await m.goto('http://127.0.0.1:9061/view#v='+VK);await m.waitForTimeout(1800);
 console.log('url after load:',m.url(),'| login shown:',await m.evaluate(()=>document.querySelector('#login').classList.contains('on')));
 console.log('title:',await m.title(),'| h1:',(await m.textContent('h1')).trim(),'| st:',await m.textContent('#st'));
 console.log('machines:',await m.evaluate(()=>[...document.querySelectorAll('.mc h2')].map(x=>x.innerText.replace(/\s+/g,' ')).join(' | ')));
 console.log('sw visible:',await m.isVisible('#sw'),'| footer buttons visible:',await m.evaluate(()=>[...document.querySelectorAll('footer button')].filter(x=>x.offsetParent).length),'| adj visible:',await m.isVisible('#adj'),'| tier buttons disabled:',await m.evaluate(()=>[...document.querySelectorAll('.tg[data-tr]')].every(x=>x.disabled)),'| rs disabled:',await m.evaluate(()=>[...document.querySelectorAll('.rs')].every(x=>x.disabled)),'| boost boxes visible:',await m.evaluate(()=>[...document.querySelectorAll('.bz')].filter(x=>x.offsetParent).length));
 console.log('roll:',(await m.textContent('#roll')).replace(/\s+/g,' '));
 const r=await m.evaluate(async()=>{const x=await fetch('api/sched/set',{method:'POST',headers:{'Content-Type':'application/json','X-Sched':'1','X-Sched-View':VK},body:'{"enabled":false}'});return x.status;});console.log('try to change from view page →',r);
 await m.screenshot({path:'/tmp/claude-0/ro1.png'});
 await m.reload();await m.waitForTimeout(1500);console.log('after reload still works:',await m.evaluate(()=>document.querySelectorAll('.mc').length),'login:',await m.evaluate(()=>document.querySelector('#login').classList.contains('on')));
 const n=await c.newPage();await n.goto('http://127.0.0.1:9061/view');await n.waitForTimeout(1500);console.log('no key → login shown:',await n.evaluate(()=>document.querySelector('#login').classList.contains('on')));
 const p=await c.newPage();await p.setViewportSize({width:400,height:860});await p.goto('http://127.0.0.1:9061/view#v='+VK);await p.waitForTimeout(1500);await p.screenshot({path:'/tmp/claude-0/ro2.png'});
 const g=await c.newPage();await g.setViewportSize({width:520,height:420});await g.goto('http://127.0.0.1:9061/view?griddeck=1#v='+VK);await g.waitForTimeout(1500);await g.screenshot({path:'/tmp/claude-0/ro3.png'});console.log('griddeck machines:',await g.evaluate(()=>document.querySelectorAll('.mc').length));
 // 調度 App 本身照舊
 const a=await c.newPage();await a.goto('http://127.0.0.1:9061/');await a.waitForTimeout(800);await a.fill('#pw','abcd');await a.click('#lf button');await a.waitForTimeout(1500);console.log('app: sw visible',await a.isVisible('#sw'),'adj visible',await a.isVisible('#adj'),'tier enabled',await a.evaluate(()=>[...document.querySelectorAll('.tg[data-tr]')].some(x=>!x.disabled)),'| roll:',(await a.textContent('#roll')).replace(/\s+/g,' '));await a.screenshot({path:'/tmp/claude-0/ro4.png'});
 console.log('errs',errs);await b.close();})();
