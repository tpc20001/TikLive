const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const errs=[];
 const c=await b.newContext({viewport:{width:1300,height:900}});const m=await c.newPage();m.on('pageerror',e=>errs.push(e.message));m.on('console',x=>{if(x.type()==='error'&&!/401/.test(x.text()))errs.push(x.text());});
 await m.goto('http://127.0.0.1:9061/');await m.waitForTimeout(1200);console.log('login shown',await m.evaluate(()=>document.querySelector('#login').classList.contains('on')));
 await m.fill('#pw','wrong');await m.click('#lf button');await m.waitForTimeout(500);console.log('err:',await m.textContent('#le'));
 await m.fill('#pw','abcd');await m.click('#lf button');await m.waitForTimeout(1500);
 console.log(await m.evaluate(()=>[...document.querySelectorAll('.mc h2')].map(x=>x.innerText.replace(/\s+/g,' ')).join(' | ')));
 await m.screenshot({path:'/tmp/claude-0/sc1.png'});
 // 順位
 // 留給我
 await m.click('[data-rs="3060"]');await m.fill('#r1','30');await m.click('[data-sv="3060"]');await m.waitForTimeout(800);console.log('reserve cfg',await m.evaluate(()=>S.settings.machines["3060"].reserve_active));
 // 總開關
 await m.click('#sw');await m.click('[data-en="1"]');await m.waitForTimeout(800);console.log('switch',await m.textContent('#sw'),'|',await m.textContent('#st'));
 // 絕對優先
 await m.click('[data-bz="SortCut"]');await m.waitForTimeout(200);await m.click('[data-bm="60"]');await m.waitForTimeout(900);console.log('boost:',(await m.textContent('#bst')).replace(/\s+/g,' '));
 await m.waitForTimeout(3500);await m.screenshot({path:'/tmp/claude-0/sc2.png'});
 await m.click('[data-bx="more"]');await m.waitForTimeout(700);console.log('more:',(await m.textContent('#bst')).replace(/\s+/g,' ').slice(0,30));await m.click('[data-bx="off"]');await m.waitForTimeout(700);console.log('off:',JSON.stringify(await m.textContent('#bst')));
 await m.click('[data-dk="3060"]');await m.waitForTimeout(200);console.log('disks:',await m.evaluate(()=>document.querySelector('.dks')&&document.querySelector('.dks').innerText));
 await m.click('[data-f="key"]');await m.waitForTimeout(500);console.log('key pop:',await m.evaluate(()=>document.querySelector('#kv').textContent.length+' chars; '+document.querySelector('#pop code').innerText.replace(/\n/g,' , ')));await m.click('#pop [data-x]');
 const p=await c.newPage();await p.setViewportSize({width:400,height:860});await p.goto('http://127.0.0.1:9061/');await p.waitForTimeout(1500);await p.screenshot({path:'/tmp/claude-0/sc3.png'});
 const g=await c.newPage();await g.setViewportSize({width:520,height:420});await g.goto('http://127.0.0.1:9061/?griddeck=1');await g.waitForTimeout(1500);await g.screenshot({path:'/tmp/claude-0/sc4.png'});
 console.log('errs',errs);await b.close();})();
