"""🚦 調度 App 的畫面（V1.5.52）. 一頁、不放任何資料：資料都是登入後才去問 /api/sched/state.
V1.5.56 同一頁也是「公版畫面」：/view（body 多一個 ro）＝只能看，四套軟體都開這一頁，所以長得一模一樣；用網址 # 後面的「只能看的金鑰」讀狀態，不用登入."""

PAGE = r'''<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="theme-color" content="#0b0f14">
<title>效能調度</title><link rel="manifest" href="manifest.webmanifest"><link rel="icon" href="icon-192.png"><link rel="apple-touch-icon" href="apple-touch-icon.png">
<style>
*{box-sizing:border-box}html,body{margin:0;background:#0b0f14;color:#e5e7eb;font:15px/1.35 system-ui,-apple-system,"Segoe UI","Microsoft JhengHei","PingFang TC",sans-serif}
button,input,select{font:inherit;color:inherit}button{cursor:pointer}
header{position:sticky;top:0;z-index:5;display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;padding:10px 14px;background:#0b0f14ee;border-bottom:1px solid #1f2937;backdrop-filter:blur(6px)}
header h1{margin:0;font-size:18px}.dot{display:inline-flex;align-items:center;gap:6px;font-size:13px;color:#9ca3af}.dot:before{content:"";width:9px;height:9px;border-radius:50%;background:#6b7280}
.dot.ok:before{background:#22c55e}.dot.bad:before{background:#ef4444}.grow{flex:1}
.pill{border:1px solid #374151;background:#111827;border-radius:999px;padding:5px 12px;font-size:13px}.pill.on{background:#14532d;border-color:#22c55e}.pill:disabled{opacity:.5;cursor:default}
#bst{display:flex;gap:8px;align-items:center;background:#422006;border:1px solid #f59e0b;border-radius:999px;padding:3px 6px 3px 12px;font-size:13px}#bst:empty{display:none}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px;padding:12px 14px;align-items:start}
.mc{border:1.5px solid var(--c);border-radius:14px;background:color-mix(in srgb,var(--c) 6%,#0f141b);overflow:hidden}.mc.off{opacity:.62}
.mc h2{margin:0;display:flex;align-items:center;gap:8px;padding:9px 12px;font-size:19px;background:color-mix(in srgb,var(--c) 20%,transparent)}
.mc h2 small{font-size:12.5px;font-weight:400;color:#cbd5e1}.bd{display:inline-grid;place-items:center;width:26px;height:26px;border-radius:50%;background:var(--c);color:#fff;font-weight:800;font-size:16px}
.rs{margin-left:auto;border:1px solid #475569;background:#0b0f14aa;border-radius:8px;padding:3px 8px;font-size:12.5px}
.mts{display:grid;grid-template-columns:repeat(5,1fr);gap:6px;padding:9px 12px 4px}
.mt{position:relative;border-radius:8px;background:#1f2937;overflow:hidden;padding:4px 6px;min-height:40px}.mt i{position:absolute;inset:0 auto 0 0;background:#2563eb55}
.mt.o i{background:#f59e0b77}.mt.r i{background:#ef444488}.mt b,.mt span{position:relative;display:block}.mt b{font-size:11px;font-weight:500;color:#9ca3af}.mt span{font-size:14px;font-weight:700}
.mt.o span{color:#fbbf24}.mt.r span{color:#fca5a5}[data-dk]{cursor:pointer}
.dks{display:flex;flex-wrap:wrap;gap:6px;padding:2px 12px 6px;font-size:12px;color:#9ca3af}.dks .o{color:#fbbf24}.dks .r{color:#fca5a5}
.ap{border:1.5px solid #334155;border-radius:13px;background:#0c121a;margin:10px;padding:9px 10px 11px}.ap.off{opacity:.5}.ap h3{margin:0 0 6px;font-size:14.5px;display:flex;align-items:center;gap:6px}
.ap h3 small{font-size:11.5px;color:#9ca3af;font-weight:400}.bz{margin-left:auto;display:inline-flex;align-items:center;gap:3px;border:1px solid #374151;border-radius:8px;padding:1px 7px;font-size:13px}
.bz:has(input:checked){background:#422006;border-color:#f59e0b}.lk{margin-left:auto;font-size:12px;color:#86efac}
.ts{display:grid;grid-template-columns:1fr;gap:7px}.hd{display:flex;align-items:center;gap:7px;min-width:0}.hd div.t1{flex:1;min-width:0}.hd .tg{flex:none}.hd em{font-style:normal;font-weight:700;color:#93c5fd;font-size:12px;white-space:nowrap}.hd u{text-decoration:none;font-size:11px;color:#9ca3af;white-space:nowrap}.pc{font-size:14px;color:#86efac}.pb{height:4px;border-radius:2px;background:#ffffff14;overflow:hidden;margin:2px 0}.pb i{display:block;height:100%;background:#22c55e}.ls{display:grid;grid-template-columns:auto 1fr;gap:1px 9px;font-size:12.5px;line-height:1.5}.ls i{font-style:normal;color:#94a3b8;white-space:nowrap}.ls span{color:#e2e8f0;overflow-wrap:anywhere}.ls .ok{color:#a7f3d0}.ls .wr{color:#fcd34d}.ls .bad{color:#fca5a5;font-weight:700}.sm{padding:6px 14px 2px;font-size:13px;color:#cbd5e1}.sm b{color:#fff}.sm .bad,.sm .bad b{color:#fca5a5}.tl.stuck{border-color:#ef4444!important;background:#2a1214!important}.al.b{border-color:#ef4444;background:#2a1214}
.tl{border:1px solid #263041;border-radius:10px;background:#111827;padding:6px 7px;display:flex;flex-direction:column;gap:3px}
.hp{font-size:10px;font-weight:400;margin-left:4px;padding:0 4px;border-radius:5px;background:#1e3a5f;color:#93c5fd}.al{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;margin:6px 0;padding:9px 11px;border-radius:10px;background:#1b2130;border:1px solid #475569;font-size:13px}.al.f{border-color:#f59e0b;background:#2a1f08}.al span{flex:1;min-width:200px}.tl.idle{opacity:.72}.tl.run{border-color:#22c55e;background:#0f2417}.tl.wait{border-color:#f59e0b;background:#261c08}.tl.hold{border-style:dashed}
.t1{font-size:13.5px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.t2{font-size:12px;color:#cbd5e1;min-height:16px;display:flex;gap:4px;justify-content:space-between}
.h24{font-size:12px;color:#cbd5e1;margin:2px 0 6px}.h24 b{color:#a7f3d0}.t1[data-wi]{cursor:pointer}.spT{width:100%;border-collapse:collapse;font-size:13px;text-align:right;margin:8px 0}.spT th{color:#9ca3af;font-weight:400}.spT td,.spT th{padding:5px 4px;border-bottom:1px solid #263041}.spT td:first-child{text-align:left}.spT .me td{background:#ffffff0d}.t2 em{font-style:normal;font-weight:700;color:#93c5fd}.t3{margin-top:auto;display:flex;align-items:center;justify-content:space-between;font-size:11px;color:#9ca3af}.t3 u{text-decoration:none}
.tg{border:0;border-radius:6px;padding:1px 9px;font-size:12px;font-weight:700;color:#0b0f14}.tg.t3{background:#fca5a5}.tg.t2{background:#fde68a}.tg.t1{background:#a5b4fc}.tg.lk{background:none;color:#86efac;padding:0}.tg:disabled{cursor:default}
.none{padding:10px 12px;color:#6b7280;font-size:13px;border-top:1px solid #1f2937}
footer{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:4px 14px 22px;color:#6b7280;font-size:12.5px}
#login,#pop{position:fixed;inset:0;z-index:20;display:none;place-items:center;background:#000a;padding:16px}#login.on,#pop.on{display:grid}
.box{width:min(420px,100%);background:#111827;border:1px solid #374151;border-radius:14px;padding:16px;display:grid;gap:10px}.box h2{margin:0;font-size:17px}.box p{margin:0;color:#9ca3af;font-size:13px}
.box input,.box select{width:100%;background:#0b0f14;border:1px solid #374151;border-radius:8px;padding:8px 10px}.box label{display:grid;gap:4px;font-size:13px;color:#cbd5e1}
.rs.pnH{margin-left:6px}.pnF{background:#1f2937;border-radius:10px;padding:9px 12px;margin:8px 0}.pnF b{font-size:20px}.pnF.y b{color:#86efac}.pnF small{display:block;color:#94a3b8}.pnR{margin:9px 0}.pnR>div{display:flex;gap:6px;align-items:center;margin-top:4px}.pnR b{min-width:54px;text-align:center;font-size:17px}.pnR .pill{min-width:46px;min-height:38px}.pill:disabled{opacity:.35}.cu{margin-left:auto;font-size:11.5px;font-weight:600;color:#86efac}.cu.ov{color:#fff;background:#dc2626;border-radius:6px;padding:0 6px}.cu.no{color:#fbbf24}.cu+.bz{margin-left:0}.t2.lm{color:#7dd3fc}.row{display:flex;gap:8px;flex-wrap:wrap}.row>*{flex:1}.box code{display:block;word-break:break-all;background:#0b0f14;border:1px solid #374151;border-radius:8px;padding:8px;font-size:12.5px;user-select:all}
.err{color:#fca5a5;font-size:13px;min-height:18px}
body.ro #sw,body.ro footer button,body.ro .bz{display:none}body.ro .rs,body.ro .tg{cursor:default;opacity:1}#adj{text-decoration:none;color:#e5e7eb}body:not(.ro) #adj{display:none}
.old{color:#fbbf24}#roll b{font-weight:600}#roll .y{color:#86efac}#roll .n{color:#6b7280}
body.gd{font-size:13px}body.gd .tl.idle,body.gd .ap.off,body.gd .mc.off .ap{display:none}body.gd .mc h2{font-size:15px;padding:6px 9px}body.gd .bd{width:21px;height:21px;font-size:13px}body.gd .mt{min-height:32px}body.gd .ls i,body.gd .hd u,body.gd .sm{display:none}body.gd .ls{grid-template-columns:1fr;font-size:11.5px}body.gd .ap{margin:6px;padding:6px}body.gd header h1{font-size:15px}body.gd footer,body.gd .rs,body.gd #sw,body.gd .bz,body.gd #adj{display:none}body.gd main{padding:8px;gap:8px;grid-template-columns:repeat(auto-fit,minmax(240px,1fr))}
@media(max-width:640px){main{grid-template-columns:1fr;padding:10px}.mts{grid-template-columns:repeat(5,1fr)}}
.mts.g2{grid-template-columns:repeat(12,1fr)}.mts.g2>*{grid-column:span 4}.mts.g2>*:nth-child(n+4){grid-column:span 3}
/* V1.6.26 使用者 12/27 04:33：「3060、4080 那邊字比較多會爆出去，不要爆出去」→ 每一層都不准比外框寬；放不下就換行 */
.mc,.ap,.ts,.tl,.ls,.ls span,.h24{min-width:0;max-width:100%}.ts{grid-template-columns:minmax(0,1fr)}.ls{grid-template-columns:auto minmax(0,1fr)}.hd,.ap h3,.mc h2{flex-wrap:wrap}.hd{row-gap:2px;justify-content:flex-end}.hd div.t1{flex:1 1 auto;max-width:100%;white-space:normal;overflow:visible;text-overflow:clip;overflow-wrap:anywhere}.mc h2 small{white-space:nowrap}.rs,.bz{white-space:nowrap;flex:none}.ap h3,.h24,.sm{overflow-wrap:anywhere}.mts{grid-template-columns:repeat(5,minmax(0,1fr))}.mt b,.mt span{white-space:nowrap}
</style></head><body class="__GD__ __RO__">
<header><h1>🚦 效能調度<small id="rot" style="font-size:12.5px;font-weight:400;color:#9ca3af"></small></h1><span id="st" class="dot">連線中…</span><span id="bst"></span><span class="grow"></span><a id="adj" class="pill" href="./" target="_blank" rel="noopener">要調整：開調度 App</a><button id="sw" class="pill" hidden></button></header>
<div id="alr" style="padding:0 10px"></div><main id="grid"></main>
<footer><button class="pill" data-f="key">🔑 給其他軟體的金鑰</button><button class="pill" data-f="out">登出</button><span id="roll"></span><span id="ft"></span></footer>
<div id="login"><form class="box" id="lf"><h2>🚦 效能調度</h2><p>用 1060 的 TikLive 網頁密碼登入。</p><input id="pw" type="password" autocomplete="current-password" placeholder="TikLive 網頁密碼"><div class="err" id="le"></div><button class="pill on">登入</button></form></div>
<div id="pop"></div>
<script>
"use strict";
const $=s=>document.querySelector(s),E=s=>String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);
const COL={"1060":"#22c55e","3060":"#f97316","4080":"#8b5cf6"},TN={3:"高",2:"中",1:"低"},ORD=["TikLive","SortCut","ComfyRemote","FusionStitch"];
let S=null,live=false,dk={},busy=false,skew=0,VK="",BADK=false;const RO=document.body.classList.contains("ro");
/* 公版（只能看）：網址 # 後面帶「只能看的金鑰」→ 記在這個分頁、馬上從網址列拿掉；它只能讀狀態，改不了任何東西 */
try{const m=/[#&]v=([0-9a-f]{20,64})/.exec(location.hash||"");if(m){VK=m[1];try{sessionStorage.setItem("sv",VK);}catch(e){}history.replaceState(null,"",location.pathname+location.search);}else if(RO){try{VK=sessionStorage.getItem("sv")||"";}catch(e){}}}catch(e){}
if(RO){$("#rot").textContent="（只能看）";document.title="效能調度（只能看）";}
async function api(p,body){const o={credentials:"same-origin",cache:"no-store",headers:{}};if(RO&&VK)o.headers["X-Sched-View"]=VK;if(body!==undefined){o.method="POST";o.headers["Content-Type"]="application/json";o.headers["X-Sched"]="1";o.body=JSON.stringify(body);}
  const r=await fetch(p,o);let j=null;try{j=await r.json();}catch(e){}if(r.status===401&&p!=="api/sched/login"){if(RO&&VK)BADK=true;else $("#login").classList.add("on");}else if(r.ok)BADK=false;return j||{ok:false,message:"沒有回應（"+r.status+"）"};}
function dur(s){s=Math.round(s);if(s<90)return s+" 秒";if(s<5400)return Math.round(s/60)+" 分";return (Math.round(s/360)/10)+" 小時";}
function lv(v){return v==null?"":v>=95?"r":v>=90?"o":"";}
function mt(k,v,t){return `<div class="mt ${lv(v)}" title="${E(t||"")}"><i style="width:${v==null?0:Math.max(0,Math.min(100,v))}%"></i><b>${k}</b><span>${v==null?"—":Math.round(v)+"%"}</span></div>`;}
/* V1.6.22 使用者 12/27 03:18：「我想知道他在幹什麼」「每個卡片都寫倍數，我心裡比較踏實」 */
const DESC={"TikLive":{"record":"盯著每一位主播，開播就自動錄影、錄音。最優先，誰都不能擋它。","upload":"把錄好的影片傳到 YouTube。","convert":"把剛錄完的檔接好、轉成 MP4。","stt":"把講的話轉成字幕。","highlight":"從看完的場次剪出精彩片段。","motion":"快轉看整場，找出哪裡在跳舞、動作比較大。","ai_dance":"AI 看畫面，確認是不是真的在跳舞；打字搜畫面用的資料也是它做的。","yt_old":"電腦裡已經沒有原檔的舊場次，從 YouTube 抓小檔回來給 AI 看。","sing":"聽整場，找出哪幾段在唱歌、唱的是哪一首。","clip_ai":"幫以前的片段建搜尋資料，之後打字就找得到。","old_acct":"舊 YouTube 帳號和 SortCut 那批舊影片：抓下來、先看好，放著等上傳。","old_life":"舊 YouTube 帳號裡的生活影片（行車記錄這類），下載到你選的資料夾。","dance_lab":"實驗室的工作：跳舞實驗室（把放同一段音樂的跳舞歸在一起）、唱歌剪輯（同一首歌對齊、輸出）。你在那一頁按了才會做；3060 和 4080 一起分。"},"SortCut":{"dance":"看影片找跳舞。這個已經交給 TikLive 做了。","ai_brain":"看 SortCut 裡的照片和影片、建搜尋資料，之後打字就找得到。","cut":"把你選的段落剪下來、接起來。","xfer":"在硬碟之間搬檔案。","to480":"把大影片先轉小一份，給幫手電腦拿。","conv":"把你在 SortCut 排進去的影片，轉成比較省空間的 H.265。跟 TikLive 的錄影、上傳沒有關係。","slim":"把很大的舊格式影片重新壓小，畫質比對過才算成功。","smooth":"把剪好的精華轉成拖拉比較順的版本。","thumb":"做影片的預覽圖。","tidy":"比對有沒有重複、檢查檔案有沒有壞。","dance_b":"第二張顯示卡上的跳舞分析。","brain_b":"第二張顯示卡上的 AI 大腦。"},"ComfyRemote":{"gen_image":"用 AI 生圖。","gen_video":"用 AI 生影片。","upscale":"把圖或影片放大、修復。","gen_stable":"在 Stable 分頁生圖。","dl_model":"下載生圖要用的模型。"},"FusionStitch":{"stitch":"把 360 度相機的影片接起來、轉成一般的影片。"}};
const desc=(a,x)=>x.ab||(DESC[a.app]||{})[String(x.id).replace(/_(1060|3060|4080)$/,"")]||"",nf=v=>v>=10?Math.round(v):Math.round(v*10)/10;
/* V1.6.22 使用者 12/27 03:24：「排隊二是幾 GB、多長、幾倍速…寫得清清楚楚。這是我的總覽，我是老闆，看得到員工在做什麼、有沒有人卡著」 */
const gbT=g=>g>=1000?nf(g/1000)+" TB":nf(g)+" GB",hrT=h=>h<1?Math.max(1,Math.round(h*60))+" 分鐘":nf(h)+" 小時",etT=h=>h>=48?nf(h/24)+" 天":hrT(h),hrV=(w,h,n)=>/聲音|錄音/.test(w)?hrT(h):(n>1?"影片共 ":"片長 ")+hrT(h),un=w=>/影片/.test(w)?"支":/照片|圖/.test(w)?"張":/場次|抓的|看好/.test(w)?"場":"件";
const wkT=(z,c)=>[z.n!=null&&!(c&&z.n<=1)?`${z.w} ${z.n.toLocaleString()} ${un(z.w)}`:z.w,z.gb?gbT(z.gb):"",z.h?hrV(z.w,z.h,z.n==null?1:z.n):"",z.x?nf(z.x)+" "+z.u:"",z.s?"還要 "+etT(z.s/3600):""].filter(Boolean).join("・");   /* V1.6.29 影片長度寫清楚是「片長」「影片共」，不會看成還要等這麼久；一種一種各寫多快、還要多久 */
const atT=h=>{const d=new Date((S.t||Date.now()/1000)*1000+h*36e5),n=new Date((S.t||Date.now()/1000)*1000),k=Math.round((new Date(d.getFullYear(),d.getMonth(),d.getDate())-new Date(n.getFullYear(),n.getMonth(),n.getDate()))/864e5);return h>=48?`${d.getMonth()+1}/${d.getDate()}`:`${k===0?"今天":k===1?"明天":k===2?"後天":(d.getMonth()+1)+"/"+d.getDate()} ${String(d.getHours()).padStart(2,"0")}:${String(d.getMinutes()).padStart(2,"0")}`;};
function lines(a,x,run,wait){const L=[],P=(k,v,c)=>v&&L.push([k,v,c||""]),p=x.sp,hw=S.enabled||a.app==="TikLive",W=x.wk||[],pl=(x.pool||{}).L||[];
  if(x.still)P("⚠ 卡住？",`進度 ${x.still>=90?nf(x.still/60)+" 小時":x.still+" 分鐘"}沒動了`,"bad");
  if(x.stk)P("狀態",x.stk,"wr");else if(x.hold)P("狀態",hw?"你停的":"先停（調度關著，還沒生效）","wr");else if(x.blk)P("狀態",(x.rel&&!x.blk.includes("按了")?"等著：":"被停著：")+x.blk,"wr");else if(a.on&&x.why)P("狀態",x.why,"wr");else if(wait&&x.note)P("狀態",x.note,/等|讓/.test(x.note)?"wr":"");
  if(x.all)P("整批",`做完 ${[x.all.of!=null?`${x.all.w?x.all.w+" ":""}${(x.all.n||0).toLocaleString()}／${x.all.of.toLocaleString()}`:"",x.all.p!=null?(x.all.of!=null?`（${x.all.p}%）`:x.all.p+"%"):""].join("")}`);
  if(x.cur)P("現在",wkT(x.cur,1));else if(run&&x.note)P("現在",x.note);
  W.forEach((z,i)=>P(i?"":pl.length?"手上排隊":"還有",wkT(z)));if(!W.length&&!pl.length&&x.q>0)P("還有",x.q.toLocaleString()+" 件");else if(wait&&!W.length&&!pl.length&&!(x.q>0)&&!x.hold&&!x.blk&&!x.why&&!x.note)P("狀態","排隊等");
  pl.forEach((z,i)=>P(i?"":"全部還有",wkT(z)+(x.pool.both&&!i?"（兩台一起做）":"")));
  if(x.eta)P("大約還要",`${etT(x.eta.h)}（${x.eta.by==="day"?"照最近一天的速度，":x.eta.by==="avg"?"一直做的話，":""}${atT(x.eta.h)}${x.eta.h>=48?" 左右":" "}做完）`);
  if(p){const A=[run&&p.now!=null?"現在 "+nf(p.now):"",p.avg!=null?"平均 "+nf(p.avg):""].filter(Boolean);const F=[p.avg==null&&p.old!=null?`以前大約 ${nf(p.old)} ${p.u}`:"",p.full!=null&&!(p.now>=p.full*.9)?`全給它約 ${nf(p.full)} ${p.u}`:""].filter(Boolean);if(A.length||F.length)P("速度",[A.length?A.join("・")+" "+p.u:"",...F].filter(Boolean).join("・"),"ok");const B=[p.h?hrT(p.h):"",p.n?p.n+" 件":"",x.got||"",p.p!=null?"佔 "+p.p+"%":""].filter(Boolean);if(B.length)P("近一天",B.join("・"));}else if(x.got)P("近一天",x.got);
  if(x.bad)P("⚠ 失敗",`近一天 ${x.bad} 件`,"bad");
  if(x.limit&&a.on)P("搬檔速度",(run?Math.round(x.limit.now)+" "+x.limit.unit+"・":"")+(x.lim||x.limit.cap?"上限 "+(x.lim||x.limit.cap):"自動（忙就停）"));
  return L.length?`<div class="ls">${L.map(([k,v,c])=>`<i>${E(k)}</i><span class="${c}">${E(v)}</span>`).join("")}</div>`:"";}
function infoPop(app,id,m){const M=S.machines[m]||{},a=(M.apps||[]).find(z=>z.app===app&&z.actions.some(q=>q.id===id)),x=a&&a.actions.find(q=>q.id===id);if(!x)return;const b=i=>String(i).replace(/_(1060|3060|4080)$/,""),R=[];
  for(const mm in S.machines)for(const z of S.machines[mm].apps||[])if(z.app===app)for(const q of z.actions)if(b(q.id)===b(id)&&(q.sp||q.state==="run"||q.state==="wait"))R.push([mm,q,z.on]);
  pop(`<h2>${E(app)}・${E(x.label)}</h2><p style="font-size:15px;line-height:1.6">${E(desc(a,x)||"這一項還沒有寫說明。")}</p>${R.length?`<table class="spT"><tr><th></th><th>現在</th><th>平均</th><th>近一天</th><th>佔</th></tr>${R.map(([mm,q])=>{const p=q.sp||{};return `<tr${mm===m?' class="me"':""}><td><b style="color:${COL[mm]||"#cbd5e1"}">${E(mm)}</b></td><td>${q.state==="run"&&p.now!=null?nf(p.now):q.state==="run"?"在跑":q.state==="wait"?"在等":"—"}</td><td>${p.avg!=null?nf(p.avg):"—"}</td><td>${p.h?nf(p.h)+" 小時":p.n?p.n+" 件":"—"}</td><td>${p.p!=null?p.p+"%":"—"}</td></tr>`;}).join("")}</table><p>${R.some(r=>r[1].sp)?`單位：${E((R.find(r=>r[1].sp)[1].sp||{}).u||"倍速")}。${(R.find(r=>r[1].sp)[1].sp||{}).u==="倍速"?"5 倍速＝1 小時的影片，12 分鐘看完。":/\/小時$/.test((R.find(r=>r[1].sp)[1].sp||{}).u||"")?"就是一小時做出多少。":""}平均是最近 24 小時的，讓給別人停著的時間也算在裡面。`:`${E(app)} 還沒回報速度，等它更新。`}</p>`:"<p>現在沒有在做這個。</p>"}<div class="row">${S.can&&!x.lock?`<button class="pill" data-ac="${E(app)}|${E(id)}|${E(m)}">調順位、先做、先停</button>`:""}<button class="pill" data-x="1">關閉</button></div>`);}
function tile(a,x,m){const run=a.on&&x.state==="run",wait=a.on&&x.state==="wait",ic=x.hold?"⏸":run?(x.go?"▶":"⏸"):wait?(x.go?"⏳":"⏸"):"·";
  const sh=S.enabled&&x.kind==="compute"&&(run||wait)&&!x.lock&&x.share!=null&&x.go?`<em title="分到的顯示卡">${x.pin?"🎚":""}分到 ${x.share}%</em>`:"",ls=a.on?lines(a,x,run,wait):"";
  return `<div class="tl ${x.still?"stuck ":""}${run?"run":wait?"wait":"idle"}${x.go&&!x.hold?"":" hold"}"><div class="hd"><div class="t1" data-wi="${E(a.app)}|${E(x.id)}|${E(m)}" role="button" tabindex="0" title="${E(x.label)}：點一下看它在做什麼">${ic}${run&&x.kind==="compute"&&x.go?"🟢":""}${x.boost?"⚡":""} ${E(x.label)}</div>${run&&x.prog!=null?`<b class="pc">${x.prog}%</b>`:""}${sh}
  <u>${x.hp&&x.hp!==m?`<b class="hp">幫 ${E(x.hp)}</b> `:""}${x.kind==="encode"?"編碼":x.kind==="cpu"?"CPU":x.exclusive?"整張卡":"顯示卡"}</u>${x.lock?'<span class="tg lk">🔒</span>':`<button class="tg t${x.tier}" data-ac="${E(a.app)}|${E(x.id)}|${E(m)}" ${S.can?"":"disabled"} title="點一下：調這個功能的順位、先做、先停">${TN[x.tier]||"中"}${S.can?" ▾":""}</button>`}</div>${run&&x.prog!=null?`<div class="pb"><i style="width:${x.prog}%"></i></div>`:""}${ls}</div>`;}
/* V1.5.66 每個功能單獨調（使用者 12/25）：點功能右下角的「高／中／低」→ 順位、⚡ 先做這個、⏸ 先停／▶ 放行。只改那一台的那個功能 */
function actPop(app,id,m){const M=S.machines[m]||{},a=(M.apps||[]).find(z=>z.app===app&&z.actions.some(q=>q.id===id)),x=a&&a.actions.find(q=>q.id===id);if(!x)return;const k=E(app+"|"+id+"|"+m);
  pop(`<h2>${E(m)}・${E(app)}・${E(x.label)}</h2>${desc(a,x)?`<p>${E(desc(a,x))}</p>`:""}${S.enabled?"":'<p style="color:#fbbf24">調度現在關著（只看）：這裡設的會先記住，要等右上角打開以後才會生效。</p>'}
<label>順位：同一台大家都要用的時候，高的先做、分得多</label><div class="row">${[3,2,1].map(v=>`<button class="pill${x.tier===v?" on":""}" data-at="${v}" data-k="${k}">${TN[v]}</button>`).join("")}</div>
${x.kind==="compute"&&!x.exclusive&&!x.lock?`<label>🎚 百分比${x.share!=null&&S.enabled&&(x.state==="run"||x.state==="wait")?`（現在 ${x.share}%${x.pin?"，你調過的":"，照順位算的"}）`:""}：想要更細就微調</label><div class="row"><button class="pill" data-pn="${E(m)}">🎚 微調這台的百分比</button></div>`:""}
<label>⚡ 先做這個：它有工作的時候，同一台其他背景工作先讓它；時間到自動取消</label><div class="row">${x.boost?`<button class="pill on" data-ab="off" data-k="${k}">取消「先做」</button>`:[[30,"30 分"],[60,"1 小時"],[120,"2 小時"]].map(v=>`<button class="pill" data-ab="${v[0]}" data-k="${k}">${v[1]}</button>`).join("")}</div>
<label>⏯ 要不要讓它做</label><div class="row c3">${[["1","⏸ 先停",x.hold],["go","▶ 放行（照常）",!x.hold&&!x.fc],["0","⏩ 強制繼續",!x.hold&&!!x.fc]].map(v=>`<button class="pill${v[2]?" on":""}" data-ah="${v[0]}" data-k="${k}">${v[1]}</button>`).join("")}</div><p><b>先停</b>：不做，排隊的留著。<br><b>放行（照常）</b>：正常排隊，輪到它、有空就做，忙的時候會讓別人。<br><b>強制繼續</b>：現在就做，別的軟體叫它停也不聽。</p>
${x.limit||x.lim?`<label>🚚 速度上限${x.limit?`（現在 ${E(x.limit.now)} ${E(x.limit.unit)}）`:""}：跟它自己的設定比，取慢的</label><div class="row">${[...new Set([0,...((x.limit||{}).set||[])])].map(v=>`<button class="pill${(x.lim||0)===v?" on":""}" data-al="${v}" data-k="${k}">${v||"自動"}</button>`).join("")}</div><div class="row"><input id="lmv" type="number" min="1" max="5000" inputmode="numeric" placeholder="自己打 1～5000" value="${x.lim||""}"><button class="pill" data-al="in" data-k="${k}">用這個</button></div><div class="err" id="lme"></div>`:""}
<p>只改 ${E(m)} 這一台的這個功能。1060 的錄影不受影響。</p><button class="pill" data-x="1">關閉</button>`);}
/* V1.5.85 🎚 微調百分比（使用者 12/26：「跟硬碟移植空間一樣，要先把空的挪出來，才可以加給第二個」） */
let PN=null;
function pinPop(m){const M=S.machines[m]||{},R=[];for(const a of M.apps||[])if(a.on)for(const x of a.actions)if(x.kind==="compute"&&!x.exclusive&&!x.lock&&!x.hold&&x.go&&x.share&&(x.state==="run"||x.state==="wait"))R.push({k:a.app+"/"+x.id,n:a.app+"・"+x.label,v:x.share});
  const b=S.boost&&(!S.boost.machine||S.boost.machine===m);
  if(!S.enabled||b||!R.length){pop(`<h2>🎚 ${E(m)}：微調百分比</h2><p>${!S.enabled?"調度關著，還沒有在分。先把右上角打開。":b?"現在有「⚡ 先做」，時間到或取消以後再調。":"這台現在沒有正在分顯示卡的工作（或整張卡被一個工作拿著）。有工作在跑的時候再調。"}</p>${M.pin?`<button class="pill" data-pz="${E(m)}">↺ 恢復自動</button> `:""}<button class="pill" data-x="1">好</button>`);return;}
  PN={m,cap:M.avo,R};let t=R.reduce((p,r)=>p+r.v,0);while(t>PN.cap){const z=R.reduce((p,r)=>r.v>p.v?r:p);if(z.v<2)break;z.v--;t--;}pop('<div id="pnB"></div>');pinDraw();}
function pinDraw(){const f=PN.cap-PN.R.reduce((p,r)=>p+r.v,0),M=S.machines[PN.m]||{};
  $("#pnB").innerHTML=`<h2>🎚 ${E(PN.m)}：微調百分比</h2><div class="pnF${f?" y":""}">還可以分 <b>${f}%</b><small>這台現在總共可以分 ${PN.cap}%</small></div>${PN.R.map((r,i)=>`<div class="pnR"><span>${E(r.n)}</span><div>${[-5,-1].map(d=>`<button class="pill" data-pd="${i}|${d}" ${r.v>1?"":"disabled"}>−${-d}</button>`).join("")}<b>${r.v}%</b>${[1,5].map(d=>`<button class="pill" data-pd="${i}|${d}" ${f>0?"":"disabled"}>＋${d}</button>`).join("")}</div></div>`).join("")}
<p>${f?"沒分出去的會空著。可以加給別的，也可以就這樣留著。":"現在分完了。先把一個降下來，才能加給別的。"}那一套的 CPU 也會跟著變多、變少。</p><div class="err" id="pnE"></div><div class="row"><button class="pill on" data-ps="1">儲存</button>${M.pin?`<button class="pill" data-pz="${E(PN.m)}">↺ 恢復自動</button>`:""}<button class="pill" data-x="1">取消</button></div>`;}
function appB(m,a){const b=S.boost&&S.boost.app===a.app&&!S.boost.action,lock=a.actions.some(x=>x.lock);
  return `<div class="ap${a.on?"":" off"}"><h3>${E(a.app)}<small>${E(a.ver)}${a.from!==m?`（${E(a.from)} 派）`:""}${a.on?"":" · 沒開"}${a.on&&S.enabled&&a.obey===false?' · <span class="old">還在用舊的方式</span>':""}${a.on&&a.app!=="TikLive"&&a.rev<4?' · <span class="old">要更新才會聽「強制繼續」</span>':""}</small>${lock?'<span class="lk">🔒 最高</span>':`${cpuT(a,m)}<label class="bz" title="絕對優先"><input type="checkbox" data-bz="${E(a.app)}" ${b?"checked":""} ${S.can?"":"disabled"}>⚡</label>`}</h3>${a.hp24&&a.actions.some(x=>x.id==="motion")?`<div class="h24">🤝 近一天幫 1060 看了 <b>${nf(a.hp24.h)}</b> 小時的影片${a.hp24.p!=null?`，佔 <b>${a.hp24.p}%</b>`:""}</div>`:""}<div class="ts">${a.actions.map(x=>tile(a,x,m)).join("")}</div></div>`;}
/* V1.5.79 每套實際用了多少 CPU、分到多少；超過就紅（使用者 12/25：「留給我 20% 沒有留，到底是誰」） */
function cpuT(a,m){if(!a.on||!a.wk||a.actions.some(x=>x.lock))return "";if(a.cu==null)return S.enabled&&(!m||a.from===m)?'<span class="cu no">沒回報用多少 CPU</span>':"";const o=S.enabled&&a.cs!=null&&a.cs<100;return `<span class="cu${o&&a.cu>a.cs+8?" ov":""}" title="CPU：實際用的／中央分給它的">CPU ${Math.round(a.cu)}%${o?"／分到 "+a.cs+"%":""}</span>`;}
function lbl(app,id){for(const m in S.machines)for(const a of S.machines[m].apps||[])if(a.app===app)for(const x of a.actions)if(x.id===id)return x.label;return id;}
function restT(M,A,m){const c=(M.sys||{}).cpu,W=A.filter(a=>a.on&&a.from===m&&a.cu!=null);if(!S.enabled||c==null||c<=100-M.reserve_now+5||!W.length||A.some(a=>a.actions.some(x=>x.lock)))return "";const z=Math.max(0,Math.round(c-W.reduce((p,a)=>p+a.cu,0))),ov=W.filter(a=>a.cs!=null&&a.cu>a.cs+8),no=A.filter(a=>a.on&&a.wk&&a.cu==null);
  return `<div class="none" style="color:#fbbf24">⚠ 沒有留到 ${M.reserve_now}%：${[...ov.map(a=>`${E(a.app)} 用超過了`),...no.map(a=>`${E(a.app)} 沒回報`),z>=8?`其他程式（Windows、瀏覽器、沒回報的）${z}%`:""].filter(Boolean).join("、")||"大家加起來剛好滿"}</div>`;}
function sumT(A){let r=0,w=0,h=0,k=0;for(const a of A)if(a.on)for(const x of a.actions){if(x.still)k++;if(x.hold||(x.blk&&(x.state!=="idle"||x.q>0)))h++;else if(x.state==="run")r++;else if(x.state==="wait")w++;}return `<div class="sm">▶ 在做 <b>${r}</b>　⏳ 在等 <b>${w}</b>　⏸ 停著 <b>${h}</b>${k?`　<span class="bad">⚠ 卡住 <b>${k}</b></span>`:""}</div>`;}
function mach(m,M){const sy=M.sys||{},on=(S.t-M.seen)<20,D=sy.disk||[],dm=D.length?Math.max(...D.map(d=>d.busy)):null,vr=sy.vram;
  const who=!on?"沒有回報":M.active?"有人用":(M.idle_s!=null?"沒人用 "+dur(M.idle_s):"沒人用");
  const A=(M.apps||[]).slice().sort((p,q)=>((p.from!==m)-(q.from!==m))||((ORD.indexOf(p.app)+99)%99-(ORD.indexOf(q.app)+99)%99)||(p.app<q.app?-1:1));
  return `<section class="mc${on?"":" off"}" style="--c:${COL[m]||"#64748b"}"><h2><span class="bd">${E(m[0])}</span>${E(m)}<small>${who}</small><button class="rs" data-rs="${E(m)}" ${S.can?"":"disabled"}>留給我 ${M.reserve_now}%</button>${S.can&&A.some(a=>a.on)&&!A.some(a=>a.actions.some(x=>x.lock))?`<button class="rs pnH" data-pn="${E(m)}">🎚 微調</button>`:""}</h2>
  <div class="mts${sy.gpus?" g2":""}">${mt("CPU",sy.cpu)}${sy.gpus?"":mt("顯示卡",sy.gpu)+mt("顯存",vr?vr[0]/vr[1]*100:null,vr?vr[0]+" / "+vr[1]+" GB":"")}${mt("記憶體",sy.ram)}<div data-dk="${E(m)}" title="點一下看每一顆">${mt("硬碟",dm)}</div>${(sy.gpus||[]).map(g=>mt(E(g.n)+(g.bad?" ⚠":""),g.use)+mt("顯存",g.vram?g.vram[0]/g.vram[1]*100:null,g.vram?g.vram[0]+" / "+g.vram[1]+" GB":"")).join("")}</div>
  ${dk[m]&&D.length?`<div class="dks">${D.map(d=>`<span class="${lv(d.busy)}">${E(d.n)} 槽 ${d.busy}%</span>`).join("")}${vr?`<span>顯存 ${vr[0]} / ${vr[1]} GB</span>`:""}</div>`:""}
  ${M.hint?`<div class="none" style="color:#fbbf24">${E(M.hint)}</div>`:""}${(sy.gpus||[]).some(g=>g.bad)?`<div class="none" style="color:#fbbf24">⚠ ${sy.gpus.filter(g=>g.bad).map(g=>E(g.n)).join("、")} 這張卡跑 AI 會出錯，先只用另一張（多半是驅動版本，6 小時後再試）</div>`:""}${restT(M,A,m)}${on&&A.some(a=>a.on)?sumT(A):""}${A.length?A.map(a=>appB(m,a)).join(""):(M.hint?"":'<div class="none">這台還沒有軟體回報</div>')}</section>`;}
function draw(){if(!S)return;const b=S.boost,left=b?Math.max(0,b.until-(Date.now()/1000+skew)):0;
  $("#st").className="dot "+(live?"ok":"bad");$("#st").textContent=live?(S.enabled?"調度中":"只看，不控制"):"連不到中央";
  $("#bst").innerHTML=b&&left>0?`⚡ ${b.action?"先做":"絕對優先"}：${b.machine?E(b.machine)+" 的 ":""}${E(b.app)}${b.action?"／"+E(lbl(b.app,b.action)):""}　剩 ${Math.max(1,Math.ceil(left/60))} 分${S.can?' <button class="pill" data-bx="more">＋30 分</button><button class="pill" data-bx="off">取消</button>':""}`:"";
  const sw=$("#sw");sw.hidden=!S.can;sw.className="pill"+(S.enabled?" on":"");sw.textContent=S.enabled?"調度：開著":"調度：關著（只看）";
  const ms=Object.keys(S.machines).sort((a,b)=>(["1060","3060","4080"].indexOf(a)+9)%9-(["1060","3060","4080"].indexOf(b)+9)%9||(a<b?-1:1));
  $("#alr").innerHTML=(S.alerts||[]).slice(0,window._al?99:3).map(x=>x.ask?`<div class="al b"><span>🙋 要你動手：<b>${E(x.m)}・${E(x.app)}</b> ${E(x.ask)}</span></div>`:x.still?`<div class="al b"><span>⚠ <b>${E(x.m)}・${E(x.app)}・${E(x.label)}</b> 說在跑，可是進度 ${x.still>=90?nf(x.still/60)+" 小時":x.still+" 分鐘"}沒動了，可能卡住</span></div>`:`<div class="al${x.free?" f":""}"><span>${x.free?"💡":"⏸"} <b>${E(x.m)}・${E(x.app)}・${E(x.label)}</b> ${x.blk?"被停著（"+E(x.blk)+"）":"你停的"}，${x.q>0?`還有 ${x.q} 件在等`:"有東西在等"}${x.free?`。這台顯示卡最近只用 ${x.gpu}%，要不要放行？`:""}</span>${S.can?`<button class="pill${x.free?" on":""}" data-ah="go" data-k="${E(x.app+"|"+x.id+"|"+x.m)}">▶ 放行</button>`:""}</div>`).join("")+((S.alerts||[]).length>3?`<button class="pill" data-am="1">${window._al?"收起來":"還有 "+((S.alerts||[]).length-3)+" 個在等"}</button> `:"")+(S.can&&((S.settings||{}).log||[]).length?'<button class="pill" data-hl="1">🕘 停和繼續的紀錄</button> ':"")+(S.can?`<button class="pill" data-hz="1">⏸ 現在沒在動的，全部先停</button>`:"");
  $("#grid").innerHTML=ms.map(m=>mach(m,S.machines[m])).join("");
  const ON={};for(const m in S.machines)for(const a of S.machines[m].apps||[])if(a.on)ON[a.app]=Math.max(ON[a.app]||0,a.ui||0,1);
  $("#roll").innerHTML="接上中央："+ORD.map(a=>`<b class="${ON[a]?"y":"n"}">${a} ${ON[a]?(ON[a]>=3?"✔":"✔（舊畫面還在）"):"✖"}</b>`).join("　");
  $("#ft").textContent="中央在 "+S.me+" 的 TikLive V"+S.ver;}
async function load(){if(busy||document.hidden)return;busy=true;try{const j=await api("api/sched/state");if(j&&j.ok){if(window._v0&&j.ver&&j.ver!==window._v0&&!document.querySelector("#pop.on,#login.on")){location.reload();return;}window._v0=window._v0||j.ver;if(RO)j.can=false;S=j;live=true;skew=j.t-Date.now()/1000;$("#login").classList.remove("on");}else{live=false;}}catch(e){live=false;}busy=false;draw();if(!S&&!live){$("#st").className="dot bad";$("#st").textContent="連不到中央";}
  if(BADK){$("#st").className="dot bad";$("#st").textContent="金鑰換過了：請回原本的軟體，再按一次 🚦";}}
function pop(html){const p=$("#pop");p.innerHTML=`<div class="box">${html}</div>`;p.classList.add("on");}
function shut(){$("#pop").classList.remove("on");$("#pop").innerHTML="";load();}
async function act(p,body){const r=await api(p,body);if(!r.ok){pop(`<h2>沒有改成</h2><p>${E(r.message||"")}</p><button class="pill" data-x="1">好</button>`);return false;}await load();return true;}
document.addEventListener("click",async e=>{const t=e.target.closest("button,[data-dk],[data-wi]");if(!t)return;
  if(t.dataset.wi){infoPop(...t.dataset.wi.split("|"));return;}
  if(t.dataset.x){shut();return;}
  if(t.dataset.am){window._al=!window._al;draw();return;}
  if(t.dataset.hl){pop(`<h2>最近的停和繼續</h2><p>${((S.settings||{}).log||[]).slice().reverse().map(z=>{const [p,m]=z[1].split("@"),[a,i]=p.split("/"),d=new Date(z[0]*1000);return `${d.getMonth()+1}/${d.getDate()} ${String(d.getHours()).padStart(2,"0")}:${String(d.getMinutes()).padStart(2,"0")}　${["⏸ 先停","⏩ 強制繼續","▶ 放行"][z[2]]||""}　${E(m)}・${E(a)}・${E(lbl(a,i))}`;}).join("<br>")}</p><div class="row"><button class="pill" data-x="1">關閉</button></div>`);return;}
  if(t.dataset.hz){const L=[];for(const m in S.machines)for(const a of S.machines[m].apps||[])if(a.on)for(const x of a.actions)if(!x.lock&&!x.hold&&x.state==="idle")L.push([`${a.app}/${x.id}@${m}`,`${m}・${a.app}・${x.label}`]);
    if(t.dataset.hz==="1"){pop(`<h2>現在沒在動的 ${L.length} 個，全部先停？</h2><p>正在做、正在排隊的不會動到。之後有東西要跑，上面會提醒你，按「放行」就接著做。${S.enabled?"":"調度現在關著：TikLive 的馬上有用，其他軟體要等調度打開才會聽。"}</p><p>${L.map(z=>E(z[1])).join("<br>")||"沒有"}</p><div class="row">${L.length?'<button class="pill on" data-hz="2">⏸ 全部先停</button>':""}<button class="pill" data-x="1">取消</button></div>`);return;}
    if(await act("api/sched/set",{holds:Object.fromEntries(L.map(z=>[z[0],true]))}))shut();return;}
  if(t.dataset.dk){dk[t.dataset.dk]=!dk[t.dataset.dk];draw();return;}
  if(t.dataset.pn){pinPop(t.dataset.pn);return;}
  if(t.dataset.pd){const [i,d]=t.dataset.pd.split("|").map(Number),r=PN.R[i],f=PN.cap-PN.R.reduce((p,z)=>p+z.v,0);r.v=Math.max(1,r.v+Math.min(d,f));pinDraw();return;}
  if(t.dataset.ps){const r=await api("api/sched/set",{pcts:{[PN.m]:Object.fromEntries(PN.R.map(z=>[z.k,z.v]))}});if(r.ok)shut();else $("#pnE").textContent=r.message||"沒有改成";return;}
  if(t.dataset.pz){if(await act("api/sched/set",{pcts:{[t.dataset.pz]:null}}))shut();return;}
  if(t.dataset.ac){const p=t.dataset.ac.split("|");actPop(p[0],p[1],p[2]);return;}
  if(t.dataset.al){const p=t.dataset.k.split("|"),v=t.dataset.al==="in"?Number($("#lmv").value):+t.dataset.al;if(t.dataset.al==="in"&&!(Number.isInteger(v)&&v>=1&&v<=5000)){$("#lme").textContent="請打 1 到 5000 的數字";return;}
    if(await act("api/sched/set",{limits:{[p[0]+"/"+p[1]+"@"+p[2]]:v}}))shut();return;}
  if(t.dataset.at||t.dataset.ab||t.dataset.ah){const p=t.dataset.k.split("|"),key=p[0]+"/"+p[1]+"@"+p[2];let ok=false;
    if(t.dataset.at)ok=await act("api/sched/set",{tiers:{[key]:+t.dataset.at}});
    else if(t.dataset.ah)ok=await act("api/sched/set",{holds:{[key]:t.dataset.ah==="go"?"go":t.dataset.ah==="1"}});
    else ok=t.dataset.ab==="off"?await act("api/sched/boost",{off:true}):await act("api/sched/boost",{app:p[0],action:p[1],machine:p[2],minutes:+t.dataset.ab});
    if(ok)shut();return;}
  if(t.dataset.bx){const b=S.boost;if(t.dataset.bx==="off")await act("api/sched/boost",{off:true});else if(b)await act("api/sched/boost",{app:b.app,action:b.action,machine:b.machine,minutes:Math.ceil(Math.max(0,b.until-(Date.now()/1000+skew))/60)+30});return;}
  if(t.dataset.rs){const m=t.dataset.rs,c=(S.settings.machines||{})[m]||{reserve_active:20,reserve_idle:5,idle_after_min:10};
    pop(`<h2>${E(m)}：留多少給我</h2><p>留下來的不會被背景工作用掉。沒人用的時候可以少留，但要夠遠端連回來。</p><div class="row"><label>有人用時留 %<input id="r1" type="number" min="0" max="90" value="${c.reserve_active}"></label><label>沒人用時留 %<input id="r2" type="number" min="0" max="90" value="${c.reserve_idle}"></label></div><label>鍵盤滑鼠幾分鐘沒動，算沒人用<input id="r3" type="number" min="1" max="240" value="${c.idle_after_min}"></label><p>連不到中央時的保底：這台上的軟體加起來最多用 ${100-c.reserve_active}%（＝100 − 有人用時留的），同一台有幾套就平分。</p><div class="row"><button class="pill on" data-sv="${E(m)}">儲存</button><button class="pill" data-x="1">取消</button></div>`);return;}
  if(t.dataset.sv){const ok=await act("api/sched/set",{machines:{[t.dataset.sv]:{reserve_active:+$("#r1").value,reserve_idle:+$("#r2").value,idle_after_min:+$("#r3").value}}});if(ok)shut();return;}
  if(t.id==="sw"){pop(S.enabled?`<h2>把調度關掉？</h2><p>關掉以後只是看，每套軟體照自己原本的方式跑。</p><div class="row"><button class="pill on" data-en="0">關掉</button><button class="pill" data-x="1">取消</button></div>`:`<h2>把調度打開？</h2><p>打開以後，有接上的軟體會照這裡分的份量跑。還沒接上的軟體不受影響，照它原本的方式跑。</p><p>${E($("#roll").textContent)}</p><div class="row"><button class="pill on" data-en="1">打開</button><button class="pill" data-x="1">取消</button></div>`);return;}
  if(t.dataset.en){const ok=await act("api/sched/set",{enabled:t.dataset.en==="1"});if(ok)shut();return;}
  if(t.dataset.bm){const ok=await act("api/sched/boost",{app:t.dataset.app,minutes:+t.dataset.bm});if(ok)shut();return;}
  if(t.dataset.f==="out"){await api("api/sched/logout",{});S=null;$("#grid").innerHTML="";$("#login").classList.add("on");return;}
  if(t.dataset.f==="key"){const r=await api("api/sched/key");if(!r.ok)return;
    pop(`<h2>🔑 給其他軟體的金鑰</h2><p>SortCut、ComfyRemote、FusionStitch 各貼一次。有這把只能回報和看，不能改設定。不要貼到聊天或試算表。</p><label>中央網址（挑那台連得到的）<code>${(r.urls||[]).map(E).join("<br>")||"（還沒有）"}</code></label><label>金鑰<code id="kv">${E(r.key)}</code></label><div class="row"><button class="pill on" data-cp="1">複製金鑰</button><button class="pill" data-nk="1">換一把新的</button><button class="pill" data-x="1">關閉</button></div><div class="err" id="ke"></div>`);return;}
  if(t.dataset.cp){try{await navigator.clipboard.writeText($("#kv").textContent);$("#ke").textContent="✔ 複製了";}catch(x){$("#ke").textContent="複製不了，請長按金鑰自己複製";}return;}
  if(t.dataset.nk){if(t.dataset.nk==="2"){const r=await api("api/sched/key",{renew:true});if(r.ok){$("#kv").textContent=r.key;$("#ke").textContent="✔ 換好了：其他軟體要重貼；TikLive 的幫手會自己更新";t.dataset.nk="1";t.textContent="換一把新的";}}else{t.dataset.nk="2";t.textContent="確定要換（舊的作廢）";}return;}
});
document.addEventListener("change",async e=>{const t=e.target;if(!t.dataset||!t.dataset.bz)return;
  if(!t.checked){await act("api/sched/boost",{off:true});return;}
  t.checked=false;pop(`<h2>⚡ 絕對優先：${E(t.dataset.bz)}</h2><p>它有工作的時候，同一台的其他背景工作先讓它。時間到自動取消。1060 的錄影不受影響。</p><div class="row">${[[30,"30 分"],[60,"1 小時"],[120,"2 小時"]].map(v=>`<button class="pill${v[0]===60?" on":""}" data-bm="${v[0]}" data-app="${E(t.dataset.bz)}">${v[1]}</button>`).join("")}</div><button class="pill" data-x="1">取消</button>`);});
$("#lf").addEventListener("submit",async e=>{e.preventDefault();$("#le").textContent="";const r=await api("api/sched/login",{pw:$("#pw").value});if(r.ok){$("#pw").value="";$("#login").classList.remove("on");load();}else $("#le").textContent=r.message||"登入不了";});
document.addEventListener("visibilitychange",()=>{if(!document.hidden)load();});
setInterval(load,3000);setInterval(()=>{if(S&&S.boost)draw();},20000);load();
if("serviceWorker" in navigator&&location.protocol==="https:")navigator.serviceWorker.register("sw.js").catch(()=>{});
</script></body></html>'''


def page(win, q, ro=False):
    return PAGE.replace('__GD__', 'gd' if str((q or {}).get('griddeck') or '') == '1' else '').replace('__RO__', 'ro' if ro else '')
