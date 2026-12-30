// V1.6.63 審核長按：懸浮窗馬上跳出來、轉圈圈，影片好了自己播；緊急頁：C 剩多少叫 3060
const {chromium}=require('playwright'),fs=require('fs'),{execSync}=require('child_process');(async()=>{
execSync('ffmpeg -v error -y -f lavfi -i testsrc=s=180x320:r=10:d=60 -c:v libvpx -b:v 200k -g 10 /tmp/v164.webm');const vid=fs.readFileSync('/tmp/v164.webm'),html=fs.readFileSync('/tmp/phone.html','utf8');
const b=await chromium.launch(),e=[],ck=(n,c,g)=>console.log(c?'✔':'✘',n,c?'':JSON.stringify(g===undefined?'':g).slice(0,600)),w=t=>new Promise(r=>setTimeout(r,t));
for(const [W,H] of [[390,800],[820,1180]]){const c=await b.newContext({viewport:{width:W,height:H},hasTouch:true,isMobile:true}),p=await c.newPage();p.on('pageerror',x=>e.push(x.message));let info=2500,bad=0,n=0,set=[];const px=Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==','base64');
 await p.route('**/*',async r=>{const u=new URL(r.request().url()),J=o=>r.fulfill({contentType:'application/json',body:JSON.stringify(o)});
  if(u.pathname==='/'||u.pathname==='/x')return r.fulfill({contentType:'text/html',body:html});
  if(u.pathname.endsWith('/vg/info')){n++;await w(info);return J(bad?{ok:true,ranges:[]}:{ok:true,sid:5,ranges:[[0,60,'a.mp4',0,0]]});}
  if(u.pathname.endsWith('/vb/file')){await w(1200);const m=/bytes=(\d+)-(\d*)/.exec(r.request().headers().range||''),a=m?+m[1]:0;return r.fulfill({status:m?206:200,contentType:'video/webm',headers:{'accept-ranges':'bytes','content-range':`bytes ${a}-${vid.length-1}/${vid.length}`},body:vid.slice(a)});}
  if(u.pathname.endsWith('/emg/set')){set.push(JSON.parse(r.request().postData()));return J({ok:true,message:'好'});}
  if(/\.(jpg|png)$|avatar|rv\/im/.test(u.pathname))return r.fulfill({contentType:'image/png',body:px});return J({ok:false});});
 await p.goto('http://t.test/');await w(600);
 await p.evaluate(px=>{document.body.insertAdjacentHTML('beforeend','<div id="zz" style="position:fixed;inset:0;z-index:50;background:#222"></div>');const R=document.getElementById('zz');RV.root=R;RV.u='u';RV.ed=null;R.innerHTML=`<div class="rvT" data-s="5" data-t="30" style="width:120px;height:200px;margin:200px auto 0;background:#456"><img src="data:image/png;base64,${px}"></div>`;rvLpBind(R);},px.toString('base64'));
 const cdp=await c.newCDPSession(p),q=await p.locator('#zz .rvT').boundingBox(),pt=[{x:q.x+40,y:q.y+60}],down=()=>cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:pt}),up=()=>cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
 const S=()=>p.evaluate(()=>{const o=document.getElementById('vgPv');if(!o)return null;const l=o.querySelector('.vgPvLd'),v=o.querySelector('video');return {ld:l.style.display!=='none',t:l.textContent,img:!!l.querySelector('img').getAttribute('src'),rs:v.readyState,ct:v.currentTime,er:l.classList.contains('er'),h:l.getBoundingClientRect().height};});
 await down();await w(620);let s=await S();ck(`${W} 長按不到 0.7 秒：懸浮窗已經在轉圈圈，墊著那一格的圖`,s&&s.ld&&s.img&&s.h>200,s);await p.screenshot({path:`/tmp/v164_${W}.png`});await up();await w(500);ck(`${W} 放開手指不會關掉`,await S());
 await w(2900);s=await S();ck(`${W} 等超過 3 秒會寫幾秒`,s&&(/\d+ 秒/.test(s.t)||!s.ld),s);await w(3000);s=await S();ck(`${W} 影片好了：圈圈收掉、停在那個時間附近`,s&&!s.ld&&s.rs>=2&&s.ct>=19&&s.ct<40,s);
 await p.locator('#vgPv [data-p=x]').tap();await w(400);ck(`${W} ✕ 關得掉`,!(await S()));const n0=n;await down();await w(620);await up();await w(100);ck(`${W} 第二次不用再問`,n===n0,[n,n0]);await p.locator('#vgPv [data-p=x]').tap();await w(300);
 await p.evaluate(()=>{RV.vi={};});info=1500;await down();await w(620);await up();await w(80);await p.locator('#vgPv [data-p=x]').tap();await w(2200);ck(`${W} 還在轉就關掉：不會自己又跳出來`,!(await S()));
 await p.evaluate(()=>{RV.vi={};});bad=1;info=300;await down();await w(620);await up();await w(600);s=await S();ck(`${W} 沒有錄影：寫在懸浮窗裡`,s&&s.er&&/沒有錄影/.test(s.t),s);await p.locator('#vgPv [data-p=x]').tap();await w(300);
 const t=await p.evaluate(()=>{const R=document.getElementById('zz');EMG.root=R;EMG.d={t:1,drives:{C:{d:'C:',free:1e11}},conv:{wait:{C:3},H:{name:'x',mode:'encode',enc:'3060',bytes:4e9,el:60,pct:33},hc:{gb:120,why:'3060 在幫忙',step:'3060 在壓 33%',n:2,done:7.5,left:3}},hdd:{},ovf:{},mode:{},gpu:{},hist:{}};emgDraw();return R.innerText;});
 ck(`${W} 緊急頁：看得到 3060 在幫忙、可以調幾 GB`,/3060 幫忙轉檔/.test(t)&&/（3060）/.test(t)&&/120 GB/.test(t)&&/轉好 2 段/.test(t),t);await c.close();}
ck('沒有程式錯誤',!e.length,e);await b.close();process.exit(0);})().catch(x=>{console.log('✘',x);process.exit(1);});
