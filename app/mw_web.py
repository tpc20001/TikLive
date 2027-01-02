"""V1.5.36 主程式瘦身：手機／電腦網頁的資料。
從 app.py 的 MainWindow 原封不動搬出來，第一次用到才載入（app.py 的 _lz）；全域變數用的是 app.py 的。
改這裡的函式內容可以直接改；要加參數，app.py 那一行也要一起改（預設值寫在 app.py）。
"""
from __future__ import annotations


class MainWindow:
    def _web_session_ok(self, sock):
        c=(getattr(sock,'_hdr',{}) or {}).get('cookie','')
        m=re.search(r'(?:^|;\s*)tlm_s=([a-z0-9]{32})',c)
        if not m: return False
        try: ok=m.group(1) in json.loads(self.ui_settings.value('web_sessions','[]') or '[]')
        except Exception: return False
        if ok: self._ws_touch(m.group(1),sock)            # V0.6.11 remember when / where each login was used (清理工具 → 網頁登入)
        return ok

    def _web_login(self, sock, body):
        peer=sock.peerAddress().toString(); fails=self.__dict__.setdefault('_web_fails',{})
        n,t=fails.get(peer,(0,0))
        if n>=5 and time.time()-t<300: self._phone_send(sock,'429 Too Many','{"ok":false,"message":"錯太多次，請 5 分鐘後再試"}','application/json; charset=utf-8'); return
        try: pw=json.loads(body.decode('utf-8') or '{}').get('pw','')
        except Exception: pw=''
        if not self._web_pw_check(str(pw)):
            fails[peer]=(n+1,time.time()); self._phone_send(sock,'401 Unauthorized','{"ok":false,"message":"密碼不對"}','application/json; charset=utf-8'); return
        fails.pop(peer,None)
        sid=''.join(random.choice('abcdefghijklmnopqrstuvwxyz0123456789') for _ in range(32))
        try: ss=json.loads(self.ui_settings.value('web_sessions','[]') or '[]')
        except Exception: ss=[]
        ss=(ss+[sid])[-20:]; self.ui_settings.setValue('web_sessions',json.dumps(ss)); self._ws_touch(sid,sock,new=True)
        sm_='None; Secure' if getattr(sock,'_cors',None) else 'Lax'           # V1.4.18 ComfyRemote（別的網址）登入：跨網站的 cookie 要 SameSite=None; Secure
        self._phone_send(sock,'200 OK','{"ok":true}','application/json; charset=utf-8',f'Set-Cookie: tlm_s={sid}; Path=/; Max-Age=31536000; HttpOnly; SameSite={sm_}\r\n')

    def _web_login_page(self):
        return ('<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TikLive・'+self.pc_role_name()+' 登入</title>'
                '<style>body{margin:0;background:#0e1116;color:#e8edf3;font-family:system-ui,"Microsoft JhengHei",sans-serif;display:flex;align-items:center;justify-content:center;min-height:100vh}'
                '.c{width:min(340px,90vw)}h1{font-size:20px}input{width:100%;box-sizing:border-box;padding:14px;border-radius:12px;border:1px solid #2b3440;background:#151a21;color:#fff;font-size:17px}'
                'button{width:100%;margin-top:10px;padding:14px;border:0;border-radius:12px;background:#e51e63;color:#fff;font-size:17px;font-weight:800}#m{color:#ff6b81;margin-top:10px;min-height:20px}</style></head>'
                '<body><div class="c"><h1>🔒 TikLive 遠端</h1><input id="p" type="password" placeholder="密碼" autocomplete="current-password"><button id="b">登入</button><div id="m"></div></div>'
                '<script>const go=async()=>{const r=await fetch("/login",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({pw:document.getElementById("p").value})});'
                'const j=await r.json();if(j.ok)location.reload();else document.getElementById("m").textContent=j.message;};'
                'document.getElementById("b").onclick=go;document.getElementById("p").onkeydown=e=>{if(e.key==="Enter")go();};</script></body></html>')

    def _web_route(self, sock, method, path, body):
        from urllib.parse import urlsplit, parse_qs
        sp=urlsplit(path); parts=[x for x in sp.path.split('/') if x]; q={k:v[-1] for k,v in parse_qs(sp.query).items()}
        if method=='GET' and re.search(r'/api/(sessions|session|replay|pc/(jh|fxh|hist|vg|vb|edit|rv|sg)/(?!new$|badge$|auto$))',sp.path): self._view_t=time.time()   # 你真的在看歷史、片段、審核、剪輯（不是幫手來問、也不是小數字）
        try:                                                                    # V1.4.18 ComfyRemote（3060 上的網頁）叫 1060 喚醒／打開 ComfyRemote／重開 3060：只開這幾個、只給 Tailscale 網址
            og_=str((getattr(sock,'_hdr',{}) or {}).get('origin','') or '')
            if og_ and re.fullmatch(r'https://[a-z0-9-]+\.[a-z0-9-]+\.ts\.net(:\d{1,5})?', og_.lower()) and (parts[-1:] == ['login'] or '/'.join(parts[-4:]) in ('api/pc/helper/live', 'api/pc/helper/wake', 'api/pc/helper/reboot', 'api/pc/helper/launch', 'api/pc/helper/info')):
                sock._cors=og_
                if method=='OPTIONS':
                    try: sock.write(f'HTTP/1.1 204 No Content\r\nAccess-Control-Allow-Origin: {og_}\r\nAccess-Control-Allow-Credentials: true\r\nAccess-Control-Allow-Methods: GET, POST, OPTIONS\r\nAccess-Control-Allow-Headers: Content-Type, X-TLM-PW\r\nAccess-Control-Max-Age: 600\r\nVary: Origin\r\nContent-Length: 0\r\nConnection: close\r\n\r\n'.encode('ascii')); sock.flush(); sock.disconnectFromHost()
                    except Exception: pass
                    return
        except Exception: pass
        if len(parts)==1 and parts[0] in ('manifest.webmanifest','sw.js','icon-192.png','icon-512.png','apple-touch-icon.png'):
            self._web_pwa(sock,parts[0],q); return                # V0.5.32 phone app files (no secrets inside)
        if parts[:4]==['api','pc','lab','w'] and str((getattr(sock,'_hdr',{}) or {}).get('x-lab-key','') or ''):   # V1.5.28 🎤 3060 的唱歌實驗室工人：用自己的鑰匙（只開 lab/w/ 這幾個，鑰匙在 singlab.route 裡比對）
            try: _side_module('singlab').route(self,sock,method,'/'.join(parts[2:]),q,body,_side_module('webpc_api'))
            except Exception as ex: self._phone_send(sock,'500 Internal Server Error',json.dumps({'ok':False,'err':f'{type(ex).__name__}: {ex}'[:200]},ensure_ascii=False),'application/json; charset=utf-8')
            return
        if parts==['api','pc','helper','oldtk'] and method=='GET':                # V1.6.20 🗄 4080 拿著票來拿那一支檔（票：3060 開的亂數、只能拿一支、12 小時過期；不用給它 3060 的密碼）
            f_=_side_module('oldpre').h_ticket(self,str((getattr(sock,'_hdr',{}) or {}).get('x-old-key','') or ''))
            if f_: self._web_send_file(sock,f_,'video/mp4',touch=False)
            else: self._phone_send(sock,'404 Not Found','{"ok":false}','application/json; charset=utf-8')
            return
        base=None
        if parts and self._web_auth(sock,parts[0]): base='/'+parts[0]; parts=parts[1:]
        elif self._web_pw_set():                              # V0.5.29 fixed address + password login
            if parts==['login'] and method=='POST': self._web_login(sock,body); return
            if self._web_session_ok(sock): base=''
            elif str((getattr(sock,'_hdr',{}) or {}).get('x-tlm-pw','') or '') and parts[:2]==['api','pc'] and self._web_pw_check(str(sock._hdr.get('x-tlm-pw'))): base=''   # V1.4.18 標頭帶密碼也算登入（ComfyRemote）
            else:
                if parts and parts[0] in ('api','add','avatar','gav','media','aud','lv','snap','radio'): self._phone_send(sock,'401 Unauthorized','{"message":"請先登入"}','application/json; charset=utf-8')
                else: self._phone_send(sock,'200 OK',self._web_login_page())
                return
        if base is None:
            self._phone_send(sock,'404 Not Found','<h3>找不到這個頁面：請用 TikLive Monitor 上顯示的完整網址（含最後的代碼）</h3>'); return
        rest='/'.join(parts); J=lambda o: self._phone_send(sock,'200 OK',json.dumps(o,ensure_ascii=False),'application/json; charset=utf-8')
        if rest=='' and method=='GET': self._phone_send(sock,'200 OK',self._web_page_html(base)); return
        if rest=='pc' and method=='GET':                                  # V0.6.01 網頁版（電腦版介面）
            try: self._phone_send(sock,'200 OK',_side_module('webpc_page').page(self,base,globals()))
            except Exception as ex: self._phone_send(sock,'500 Internal Server Error',f'<h3>網頁版載入失敗：{ex}</h3>')
            return
        if rest.startswith('api/pc/'):
            try:
                if _side_module('webpc_api').route(self,sock,method,rest,q,body): return
            except Exception as ex:
                try: (LOG_DIR/'web_error_log.txt').open('a',encoding='utf-8').write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] {rest}\n{traceback.format_exc()}\n')
                except Exception: pass
                J({'ok':False,'error':f'{type(ex).__name__}: {ex}','message':f'電腦端出錯：{ex}'}); return
        if rest=='add' and method=='POST':
            text=body.decode('utf-8','ignore'); ok_=str(q.get('ok','') or '')=='1'; unp_=str(q.get('unp','') or '')=='1'; src_='電腦網頁' if str(q.get('src','') or '')=='pc' else '手機'   # V1.1.62 unp=1：封存中的解封
            def worker(text=text, sock=sock, ok_=ok_, unp_=unp_, src_=src_):
                text=self._phone_expand_short_links(text)
                vids,rest=self._ttdl_split(text)                                # TK_V0.8.34.044 一般影片網址：下載 MP4，不當成主播
                if vids:
                    self._ttdl_add(vids)
                    if not parse_streamer_paste(rest):
                        msg=f'開始下載 {len(vids)} 個（TikTok 影片／IG 貼文）'
                        self._ui_call.emit(lambda s=sock,m=msg: self._phone_send(s,'200 OK',json.dumps({'added':[],'renamed':[],'same':[],'lookup':[],'ttdl':len(vids),'message':m},ensure_ascii=False),'application/json; charset=utf-8'))
                        return
                    text=rest
                prev={}
                if not ok_:                                                     # TK_V0.8.34.042 以前加過的：先問（在背景查資料庫）
                    try:
                        have={str(x).casefold() for x in self._roster_ids()}
                        prev=self._roster_prev_info([u for u,_n in parse_streamer_paste(text) if u.casefold() not in have])
                    except Exception: prev={}
                self._ui_call.emit(lambda t=text, s=sock, pv=prev, nv=len(vids), up=unp_, sr=src_: self._phone_added(s,t,pv,nv,up,sr))
            threading.Thread(target=worker,daemon=True).start(); return
        if rest=='api/live': J(self._web_live()); return
        if rest=='api/room': u_=q.get('u',''); _side_module('webpc_api')._bg(self,sock,lambda: self._web_room(u_)); return   # V1.2.03 直播間資料（查資料庫＋120 則聊天）改背景
        if rest=='api/sessions':                                   # V0.6.23b 背景執行，不再讓主程式畫面卡住
            a=(int(q.get('n','60') or 60),q.get('from',''),q.get('to',''),q.get('u',''),q.get('q',''),q.get('cat',''),q.get('us',''))
            gz_='gzip' in str((getattr(sock,'_hdr',{}) or {}).get('accept-encoding',''))
            def w(sock=sock,a=a,gz_=gz_):
                try: r_=self._web_sessions(*a)
                except Exception as ex: r_={'error':str(ex)}
                data=self._json_resp(r_,gz_)                                   # V1.1.52 壓縮也在背景
                self._ui_call.emit(lambda d=data,s=sock: self._phone_raw(s,d))
            threading.Thread(target=w,daemon=True).start(); return
        if rest=='api/days': _side_module('webpc_api')._bg(self,sock,self._web_days); return   # V1.2.02 背景查資料庫
        if rest=='api/hchart':                                     # V0.6.05 每場小圖表（背景執行緒查資料庫）
            ids=[x for x in str(q.get('ids','')).split(',') if x]
            def worker(sock=sock,ids=ids):
                try: b=json.dumps(_json_safe(self._web_hchart(ids)),ensure_ascii=False)
                except Exception as ex: b=json.dumps({'error':str(ex),'items':{}})
                self._ui_call.emit(lambda s=sock,b=b: self._phone_send(s,'200 OK',b,'application/json; charset=utf-8'))
            threading.Thread(target=worker,daemon=True).start(); return
        if rest=='api/session': sid_=int(q.get('id','0') or 0); _side_module('webpc_api')._bg(self,sock,lambda: self._web_session(sid_)); return   # V1.2.02 背景查資料庫
        if rest=='api/pc/fastimg': J(self._fast_info()); return       # V1.1.49 圖片快速通道（埠＋鑰匙；要登入才拿得到）
        if rest=='api/replay':                                     # V0.6.23b 背景執行
            sid_=int(q.get('id','0') or 0); gz_='gzip' in str((getattr(sock,'_hdr',{}) or {}).get('accept-encoding',''))
            def w(sock=sock,sid_=sid_,gz_=gz_):
                data=self._replay_bytes(sid_,gz_); self._replay_warm_nb(sid_)   # V1.1.59 前後場先算好
                # V1.1.49 組 JSON＋壓縮都在背景（原本壓縮在畫面執行緒）；下播的場次 3 分鐘內直接用
                self._ui_call.emit(lambda d=data,s=sock: self._phone_raw(s,d))
            threading.Thread(target=w,daemon=True).start(); return
        if rest=='api/update/status': J(self._web_update_status()); return                       # V0.5.52
        if rest=='api/update/rollback' and method=='GET': J({'items':self._web_rollback_list(),'current':APP_VERSION,'pw':self._web_pw_set()}); return   # V0.5.66
        if rest=='api/update/rollback' and method=='POST': self._web_update_rollback(sock,body); return
        if rest=='api/pcset' and method=='GET': J(self._web_pcset_info()); return                 # V0.5.59
        if rest=='api/cats' and method=='GET': J(self._web_cats_info()); return              # V0.5.73 主播分類
        if rest=='api/conn/probe' and method=='POST': J(self._web_conn_probe(body)); return   # V0.5.77 連線狀況
        if rest=='api/conn':
            def worker(sock=sock,users=self._roster_ids()):
                try: b=json.dumps(_json_safe(self._conn_info(users)),ensure_ascii=False,allow_nan=False)
                except Exception as ex: b=json.dumps({'error':f'{type(ex).__name__}: {ex}'},ensure_ascii=False)
                self._ui_call.emit(lambda b=b, s=sock: self._phone_send(s,'200 OK',b,'application/json; charset=utf-8'))
            threading.Thread(target=worker,daemon=True).start(); return
        if rest=='api/cats/save' and method=='POST': J(self._web_cats_save(body)); return
        if rest=='api/cats/assign' and method=='POST': J(self._web_cats_assign(body)); return
        if rest=='api/cats/add' and method=='POST': J(self._web_cats_add(body)); return
        if rest=='api/mq/prio' and method=='POST':                                               # V0.6.63 轉檔排隊：優先順序
            try: d=json.loads(body.decode('utf-8') or '{}')
            except Exception: d={}
            J(self._merge_prio(d.get('f'))); return          # V0.6.62 影片快速瀏覽：新增一個分類
        if rest=='api/stats/live':                              # V0.5.68 (file sizes off the UI thread)
            def worker(sock=sock,q=dict(q)):
                try: body=json.dumps(_json_safe(self._web_live_stats(q)),ensure_ascii=False,allow_nan=False)
                except Exception as ex: body=json.dumps({'error':f'{type(ex).__name__}: {ex}'},ensure_ascii=False)
                self._ui_call.emit(lambda b=body, s=sock: self._phone_send(s,'200 OK',b,'application/json; charset=utf-8'))
            threading.Thread(target=worker,daemon=True).start(); return
        if rest=='api/perf':                                    # V0.5.63 (folder sizes off the UI thread)
            full=q.get('full','1')!='0'
            def worker(sock=sock,full=full):
                try: body=json.dumps(_json_safe(self._web_perf(full)),ensure_ascii=False,allow_nan=False)
                except Exception as ex:
                    body=json.dumps({'error':f'{type(ex).__name__}: {ex}','trace':traceback.format_exc()[-1200:]},ensure_ascii=False)
                    try: (LOG_DIR/'web_error_log.txt').open('a',encoding='utf-8').write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] api/perf\n{traceback.format_exc()}\n')
                    except Exception: pass
                self._ui_call.emit(lambda b=body, s=sock: self._phone_send(s,'200 OK',b,'application/json; charset=utf-8'))
            threading.Thread(target=worker,daemon=True).start(); return
        if rest=='api/lv': J(self._web_lv_info(q.get('u','').lstrip('@'))); return                  # V0.5.60 live picture
        if rest=='api/lv/vod':
            try: t=float(q.get('t','0') or 0)
            except Exception: t=0.0
            J(self._web_lv_vod(q.get('u','').lstrip('@'),t)); return
        if parts[:1]==['lv'] and len(parts)>=3: self._web_lv_file(sock,parts[1],'/'.join(parts[2:])); return
        if rest=='api/pcset' and method=='POST': self._web_pcset_apply(sock,body); return
        if rest=='api/update/upload' and method=='POST': self._web_update_upload(sock,body,q); return
        if rest=='api/update/dl' and method=='GET': J(self._dl_upd_info()); return                   # TK_V0.9.45 下載資料夾有新的更新包嗎（只讀）
        if rest=='api/update/dl/prep' and method=='POST': self._dl_upd_prep(sock); return             # TK_V0.9.45 用下載資料夾那個更新包（還要按確定才更新）
        if rest=='api/update/apply' and method=='POST': self._web_update_apply(sock,body); return
        if parts[:1]==['media'] and len(parts)==3 and parts[1].isdigit() and parts[2].isdigit():
            self._web_media(sock,int(parts[1]),int(parts[2])); return
        if parts[:1]==['phrec'] and len(parts)==2 and re.fullmatch(r'[0-9a-f]{12}',parts[1]):   # TK_V0.9.78 手機錄屏檔（可以跳到任何位置）
            p_=self._phr_file(parts[1])
            if not p_: self._phone_send(sock,'404 Not Found','not found'); return
            self._web_send_file(sock,p_,'video/quicktime' if p_.suffix.lower()=='.mov' else 'video/mp4'); return
        if parts[:1]==['radio'] and len(parts)==2 and parts[1].isdigit():       # TK_V0.9.24 背景電台：這場的錄音檔（M4A），可以跳到任何位置
            def w_(sock=sock,sid_=int(parts[1])):
                try: a_=self._history_audio_file(sid_)                            # 找錄音檔可能要翻硬碟：放背景，不卡畫面
                except Exception: a_=None
                def send_(a_=a_,s_=sock):
                    if not a_: self._phone_send(s_,'404 Not Found','no audio'); return
                    ext_=Path(str(a_)).suffix.lower(); self._web_send_file(s_,Path(str(a_)),{'.m4a':'audio/mp4','.mp3':'audio/mpeg'}.get(ext_,'audio/mp4'),touch=False)   # 聽好幾個小時：不要讓轉檔一直放慢
                self._ui_call.emit(send_)
            threading.Thread(target=w_,name='TikLiveRadio',daemon=True).start(); return
        if parts[:1]==['snap'] and len(parts)==3 and parts[1].isdigit():         # V0.6.62 只錄聲音的快照；V1.1.49 找檔＋讀檔改背景（原本在畫面執行緒）
            sid_=int(parts[1]); nm_=parts[2]; self._img_bg_send(sock,lambda: self._snap_file(sid_,nm_),86400*7); return
        if parts[:1]==['aud'] and len(parts)==2 and parts[1].isdigit():
            try: t=float(q.get('t','0') or 0)
            except Exception: t=0.0
            self._web_audio_stream(sock,int(parts[1]),t); return
        if parts[:1]==['gav'] and len(parts)>=2:                   # V0.6.16 送禮者頭像：沒有就排隊去抓（慢慢來），先回 404 讓網頁顯示字母圓
            u=re.sub(r'\.jpg$','',parts[1]); f=_gav_path(u)
            try: self._phone_send(sock,'200 OK',f.read_bytes(),'image/jpeg',cache=86400); return
            except Exception: _gav_want(u)
            self._phone_send(sock,'404 Not Found','not found'); return
        if parts[:1]==['avatar'] and len(parts)>=2:                # V1.1.49 背景讀
            u_=parts[1]; self._img_bg_send(sock,lambda: avatar_path(u_),60 if u_.startswith('h_') else 86400); return      # V1.6.24 H 級的會換
        self._phone_send(sock,'404 Not Found','not found')

    def _web_update_upload(self, sock, body, q):
        if len(body)<200 or body[:2]!=b'PK':
            self._web_json(sock,'400 Bad Request',{'ok':False,'message':'這不是 zip 檔，請選 TK_V版本_Update.zip'}); return
        name=re.sub(r'[^\w.\-]+','_',str(q.get('name','') or 'UPDATE.zip'))[-80:]
        if not name.lower().endswith('.zip'): name+='.zip'
        d=PACKAGE_ROOT/'更新包'/'手機上傳'
        try:
            d.mkdir(parents=True,exist_ok=True)
            f=d/(time.strftime('%Y%m%d_%H%M%S_')+name); f.write_bytes(body)
            for old in sorted(d.glob('*.zip'),key=lambda x:x.stat().st_mtime)[:-5]:       # keep the last 5 uploads
                try: old.unlink()
                except Exception: pass
        except Exception as ex:
            self._web_json(sock,'500 Error',{'ok':False,'message':f'電腦存檔失敗：{ex}'}); return
        try: pkg=self._upd_parse(f)
        except Exception as ex:
            try: f.unlink()
            except Exception: pass
            self._web_json(sock,'400 Bad Request',{'ok':False,'message':f'無法使用這個更新包：{ex}'}); return
        tok=''.join(random.choice('abcdefghijklmnopqrstuvwxyz0123456789') for _ in range(20))
        self._web_upd_pending={'tok':tok,'pkg':pkg,'t':time.time()}
        vt,cur=self._version_tuple(pkg['version']),self._version_tuple(APP_VERSION)
        self._web_update_log(f'手機上傳更新包 {name}（V{pkg["version"]}，{len(body):,} bytes）來自 {sock.peerAddress().toString()}')
        self._web_json(sock,'200 OK',{'ok':True,'tok':tok,'from':APP_VERSION,'to':pkg['version'],'cmp':(1 if vt>cur else (0 if vt==cur else -1)),
                                      'notes':pkg['notes'][:40],'core':bool(pkg['core_changed']),'name':name,'size':len(body),'pw':self._web_pw_set()})

    def _web_update_apply(self, sock, body):
        try: d=json.loads(body.decode('utf-8') or '{}')
        except Exception: d={}
        if self._web_pw_set():                                      # pressing 確定 asks for the password again
            peer=sock.peerAddress().toString(); fails=self.__dict__.setdefault('_web_fails',{}); n,t=fails.get(peer,(0,0))
            if n>=5 and time.time()-t<300: self._web_json(sock,'429 Too Many',{'ok':False,'message':'錯太多次，請 5 分鐘後再試'}); return
            if not self._web_pw_check(str(d.get('pw',''))):
                fails[peer]=(n+1,time.time()); self._web_json(sock,'401 Unauthorized',{'ok':False,'message':'密碼不對'}); return
            fails.pop(peer,None)
        pend=getattr(self,'_web_upd_pending',None) or {}
        if not pend or pend.get('tok')!=str(d.get('tok','')) or time.time()-pend.get('t',0)>1800:
            self._web_json(sock,'410 Gone',{'ok':False,'message':'這次上傳已失效，請重新選擇更新包'}); return
        cur=getattr(self,'_web_upd',None) or {}
        if cur.get('state')=='installing' and time.time()-cur.get('t',0)<120:
            self._web_json(sock,'409 Conflict',{'ok':False,'message':'已經在更新中，請稍候'}); return
        if getattr(self,'_stopping_engines',None):
            self._web_json(sock,'409 Conflict',{'ok':False,'message':'電腦上的監控正在停止中，請稍候再更新'}); return
        pkg=pend['pkg']; self._web_upd_pending=None
        self._upd_pkg=pkg
        self._web_upd={'state':'installing','from':APP_VERSION,'to':pkg['version'],'t':time.time(),'core':bool(pkg['core_changed'])}
        self._web_update_log(f'手機確認安裝 V{APP_VERSION} → V{pkg["version"]}')
        self._web_json(sock,'200 OK',{'ok':True,'from':APP_VERSION,'to':pkg['version']})
        QTimer.singleShot(400,self._web_update_go)

    def _web_rollback_list(self, keep):
        root = PACKAGE_ROOT / 'app_backup'; out = []; seen = {APP_VERSION}
        try: dirs = sorted([d for d in root.iterdir() if d.is_dir() and (d / 'app.py').exists()], key=lambda d: d.stat().st_mtime, reverse=True)
        except Exception: dirs = []
        for d in dirs:
            try:
                m = re.search(r'APP_VERSION\s*=\s*"([^"]+)"', (d / 'app.py').read_text(encoding='utf-8', errors='ignore')[:20000])
                v = m.group(1) if m else ''
            except Exception: v = ''
            if not v or v in seen: continue
            seen.add(v); notes = []
            try:
                log = json.loads((d / 'CHANGELOG.json').read_text(encoding='utf-8-sig'))
                e = next((x for x in log if str(x.get('version')) == v), None); notes = [str(n) for n in (e or {}).get('items', [])][:12]
            except Exception: pass
            out.append({'id': d.name, 'version': v, 'time': datetime.fromtimestamp(d.stat().st_mtime).strftime('%m/%d %H:%M'), 'notes': notes,
                        'older': self._version_tuple(v) < self._version_tuple(APP_VERSION)})
            if len(out) >= keep: break
        return out

    def _web_update_rollback(self, sock, body):
        try: d = json.loads(body.decode('utf-8') or '{}')
        except Exception: d = {}
        if self._web_pw_set():
            peer = sock.peerAddress().toString(); fails = self.__dict__.setdefault('_web_fails', {}); n, t = fails.get(peer, (0, 0))
            if n >= 5 and time.time() - t < 300: self._web_json(sock, '429 Too Many', {'ok': False, 'message': '錯太多次，請 5 分鐘後再試'}); return
            if not self._web_pw_check(str(d.get('pw', ''))):
                fails[peer] = (n + 1, time.time()); self._web_json(sock, '401 Unauthorized', {'ok': False, 'message': '密碼不對'}); return
            fails.pop(peer, None)
        item = next((x for x in self._web_rollback_list(6) if x['id'] == str(d.get('id', ''))), None)
        if not item: self._web_json(sock, '404 Not Found', {'ok': False, 'message': '找不到這個備份，請重新整理'}); return
        cur = getattr(self, '_web_upd', None) or {}
        if cur.get('state') == 'installing' and time.time() - cur.get('t', 0) < 120: self._web_json(sock, '409 Conflict', {'ok': False, 'message': '已經在更新中，請稍候'}); return
        if getattr(self, '_stopping_engines', None): self._web_json(sock, '409 Conflict', {'ok': False, 'message': '電腦上的監控正在停止中，請稍候'}); return
        import hashlib
        src = PACKAGE_ROOT / 'app_backup' / item['id']; files = {}
        try:
            for f in src.iterdir():
                if f.is_file() and f.suffix.lower() in ('.py', '.json'): files[f.name] = f.read_bytes()
            for name, data in files.items():
                if name.endswith('.py'): compile(data.decode('utf-8'), name, 'exec')
        except Exception as ex:
            self._web_json(sock, '400 Bad Request', {'ok': False, 'message': f'這個備份不能用：{ex}'}); return
        if 'app.py' not in files: self._web_json(sock, '400 Bad Request', {'ok': False, 'message': '備份裡沒有 app.py'}); return
        cd = self._app_code_dir(); dg = lambda b: hashlib.sha256(b).hexdigest()
        core_changed = 'core.py' in files and (not (cd / 'core.py').exists() or dg((cd / 'core.py').read_bytes()) != dg(files['core.py']))
        self._upd_pkg = {'path': str(src / 'app.py'), 'files': files, 'version': item['version'], 'core_changed': core_changed, 'notes': ['（退回前一版）'] + item['notes'][:5]}
        self._web_upd = {'state': 'installing', 'from': APP_VERSION, 'to': item['version'], 't': time.time(), 'core': core_changed}
        self._web_update_log(f'手機退回版本 V{APP_VERSION} → V{item["version"]}（備份 {item["id"]}）')
        self._web_json(sock, '200 OK', {'ok': True, 'from': APP_VERSION, 'to': item['version']})
        QTimer.singleShot(400, self._web_update_go)

    def _web_update_go(self):
        pkg_ = getattr(self, '_upd_pkg', None)
        if pkg_ is not None and not pkg_.get('_pl_done') and not self._upd_light_check():   # V1.2.19 先在背景算「能不能只換函式」，算完再回來
            if not pkg_.get('_pl_run'):
                pkg_['_pl_run'] = True
                def job_(pk=pkg_):
                    try: pk['_pl'] = self._upd_pyplan()
                    except Exception as ex: pk['_pl'] = (None, str(ex))
                    finally:
                        pk['_pl_done'] = True; self._ui_call.emit(self._web_update_go)
                threading.Thread(target=job_, daemon=True, name='TikLiveUpdPlan').start()
            return
        self._upd_via_web=True
        try:
            light_ = self._upd_light_check(); pl_ = (pkg_ or {}).get('_pl') or (None, '')
            if pkg_ is not None and pl_[0] is None and pl_[1]: self._web_update_log(f'這版要一般熱更新：{pl_[1]}')
            if not self._updater_apply(confirm=False):
                self._web_upd=dict(self._web_upd,state='failed',message=getattr(self,'_upd_err','') or '寫入檔案失敗，已還原，監控沒有受到影響')
                self._web_update_log('手機安裝失敗：'+self._web_upd['message']); return
            if light_: self._upd_light_apply(); return                          # V1.2.18
            if pl_[0] is not None and self._upd_pylight_apply(pl_[0]): return     # V1.2.19 只換函式
            if self._hot_reload(announce=True) is None:
                self._web_upd=dict(self._web_upd,state='failed',message=getattr(self,'_upd_err','') or '新版無法熱更新，已還原目前版本；更新包已放進 UPDATE 資料夾，下次重開程式時套用')
                self._web_update_log('手機安裝失敗：'+self._web_upd['message'])
        finally:
            self._upd_via_web=False

    def _web_pcset_info(self):
        cats=[{'key':c,'name':n,'desc':dsc} for c,n,dsc in SETTINGS_CATEGORIES if any(x['cat']==c for x in SETTINGS_SPEC)]
        items=[]
        for d in SETTINGS_SPEC:
            k=d['key']; it={'key':k,'cat':d['cat'],'label':d['label'],'kind':d['kind'],'help':d.get('help',''),'default':d['default'],
                            'value':self.cfg(k),'restart':bool(d.get('restart')),'lock':k in self._WEB_PC_LOCK}
            for a in ('min','max','step','suffix'):
                if a in d: it[a]=d[a]
            if d['kind']=='choice': it['choices']=[[str(lb),v] for lb,v in d['choices']]
            items.append(it)
        return {'cats':cats,'items':items,'pw':self._web_pw_set()}

    def _web_pcset_apply(self, sock, body):
        Jx=lambda code,o: self._phone_send(sock,code,json.dumps(o,ensure_ascii=False),'application/json; charset=utf-8')
        try: d=json.loads(body.decode('utf-8') or '{}')
        except Exception: d={}
        if self._web_pw_set():
            peer=sock.peerAddress().toString(); fails=self.__dict__.setdefault('_web_fails',{}); n,t=fails.get(peer,(0,0))
            if n>=5 and time.time()-t<300: Jx('429 Too Many',{'ok':False,'message':'錯太多次，請 5 分鐘後再試'}); return
            if not self._web_pw_check(str(d.get('pw',''))):
                fails[peer]=(n+1,time.time()); Jx('401 Unauthorized',{'ok':False,'message':'密碼不對'}); return
            fails.pop(peer,None)
        ch=d.get('changes') if isinstance(d.get('changes'),dict) else {}
        changed=set()
        for k,v in ch.items():
            spec=SETTINGS_BY_KEY.get(str(k))
            if not spec or k in self._WEB_PC_LOCK: continue
            nv=self._cfg_coerce(spec,v)
            if nv!=self._cfg.get(k): self._cfg[k]=nv; changed.add(k)
        if changed:
            saved=dict(getattr(self,'_cfg_saved',None) or self._cfg)
            for k in changed: saved[k]=self._cfg[k]
            self._cfg_saved=saved
            self.ui_settings.setValue('cfg_v1',json.dumps(saved,ensure_ascii=False))
            try:
                self._apply_cfg(changed=changed,persist=True)
                if 'ui.theme' in changed: self.apply_theme_mode()
                if changed & {'ui.font_scale','ui.font_bold','ui.theme'}: self.apply_all_fonts()
                self._write_portable_settings()
            except Exception as ex:
                Jx('500 Error',{'ok':False,'message':f'套用時出錯：{ex}'}); return
            for k in changed:                                   # keep the PC's 設定 page in step
                w=getattr(self,'_settings_widgets',{}).get(k)
                if w is None: continue
                try: w.blockSignals(True); self._settings_set(SETTINGS_BY_KEY[k],w,self._cfg[k])
                except Exception: pass
                finally:
                    try: w.blockSignals(False)
                    except Exception: pass
            try: self._settings_mark()
            except Exception: pass
            labels=[SETTINGS_BY_KEY[k]['label'] for k in changed]
            try: self.statusBar().showMessage('手機網頁改了設定：'+'、'.join(labels))
            except Exception: pass
            try: (LOG_DIR/'update_log.txt').open('a',encoding='utf-8').write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] 手機網頁改設定（{sock.peerAddress().toString()}）：'+'、'.join(f'{k}={self._cfg[k]}' for k in changed)+'\n')
            except Exception: pass
        Jx('200 OK',{'ok':True,'changed':[SETTINGS_BY_KEY[k]['label'] for k in changed],
                     'restart':[SETTINGS_BY_KEY[k]['label'] for k in changed if SETTINGS_BY_KEY[k].get('restart')],'info':self._web_pcset_info()})

    def _web_lv_info(self, u, start):
        s, msg = (self._wl_start(u) if start else (self._wl_all().get(u), ''))
        if not s: return {'ok': False, 'message': msg or '沒有在看'}
        s['seen'] = time.time()
        if not getattr(self, '_wl_timer', None):                     # e.g. right after a hot update: keep the pieces coming
            self._wl_timer = QTimer(self); self._wl_timer.timeout.connect(self._wl_tick); self._wl_timer.start(1000)
        segs = [p for p in s['parts'] if p['segs']]
        bs = min((p['segs'][0]['start'] for p in segs), default=0.0); be = max((p['segs'][-1]['end'] for p in segs), default=0.0)
        last = s['parts'][-1] if s['parts'] else None
        ready = bool(last and last.get('lag_n', -1) >= 3)
        return {'ok': True, 'u': u, 'now': round(time.time() - s['live_start'], 2), 'live_start': s['live_start'], 'buf': [round(bs, 2), round(be, 2)],
                'ready': ready, 'live': (f"lv/{u}/p{last['n']}/tail/web.m3u8" if ready else ''), 'live_t0': round(last.get('live_t0', 0.0), 3) if last else 0,
                'back_done': all(p['back_done'] for p in s['parts']) if s['parts'] else False}

    def _web_lv_vod(self, u, sec):
        """VOD list that STARTS at the piece holding `sec` (same as the PC's 回看)."""
        s = self._wl_all().get(u)
        if not s: return {'ok': False, 'message': '請重新開啟'}
        s['seen'] = time.time()
        parts = [p for p in s['parts'] if p['segs']]
        if not parts: return {'ok': False, 'message': '回看緩衝準備中'}
        part = next((p for p in parts if p['segs'][0]['start'] <= sec <= p['segs'][-1]['end']), None) or next((p for p in parts if p['segs'][0]['start'] > sec), parts[-1])
        from bisect import bisect_right
        k = max(0, bisect_right([z['start'] for z in part['segs']], sec) - 1)
        L = part['segs'][k:]
        lines = ['#EXTM3U', '#EXT-X-VERSION:3', '#EXT-X-TARGETDURATION:5', '#EXT-X-PLAYLIST-TYPE:VOD', '#EXT-X-MEDIA-SEQUENCE:0']
        for z in L: lines += [f'#EXTINF:{z["dur"]:.6f},', z['name']]
        lines.append('#EXT-X-ENDLIST')
        s['vodk'] += 1; name = f'wvod_{s["vodk"]}.m3u8'
        try: (part['dir'] / name).write_text('\n'.join(lines) + '\n', encoding='utf-8')
        except Exception as ex: return {'ok': False, 'message': str(ex)}
        for old in part['dir'].glob('wvod_*.m3u8'):
            if old.name != name and s['vodk'] - int(re.sub(r'\D', '', old.name) or 0) > 6:
                try: old.unlink()
                except Exception: pass
        return {'ok': True, 'url': f"lv/{u}/p{part['n']}/{name}", 'start': round(L[0]['start'], 3) if L else sec, 'end': round(L[-1]['end'], 3) if L else sec}

    def _web_lv_file(self, sock, u, rest):
        s = self._wl_all().get(u)
        if not s: self._phone_send(sock, '404 Not Found', 'gone'); return
        s['seen'] = time.time()
        try:
            f = (s['dir'] / rest).resolve(); root = s['dir'].resolve()
            if root not in f.parents or not f.is_file(): raise ValueError
        except Exception:
            self._phone_send(sock, '404 Not Found', 'not found'); return
        if f.suffix == '.m3u8':
            try: self._phone_send(sock, '200 OK', f.read_bytes(), 'application/vnd.apple.mpegurl')
            except Exception: self._phone_send(sock, '404 Not Found', 'not found')
            return
        self._web_send_file(sock, f, 'video/mp2t')

    def _web_perf(self, full):
        pf = _PerfInfo.get(); sm = getattr(self, 'sysmon', None); d = sm.data if sm else {}
        names = {}
        for x in list((getattr(self, 'streamer_names', {}) or {}).items()): names[x[0]] = x[1]
        try: data_drive = (Path(PACKAGE_DIR).drive or '').upper()
        except Exception: data_drive = ''
        drives = []
        for k, (used, free) in list((d.get('disks') or {}).items()):
            L = Path(k).drive.upper() or str(k).rstrip('\\').upper()
            phys = next((p for p in pf.disks if L in p['letters']), None)
            io = pf.io.get(L, (0.0, 0.0))
            try: total = shutil.disk_usage(str(k)).total
            except Exception: total = int(free / max(0.01, 1 - used / 100.0))
            hh = self._disk_health_for(phys)                       # V0.6.02 Windows 的硬碟健康資料（管理員權限的小工具每分鐘寫一次）
            temp = phys['temp'] if phys else None; tsrc = phys['temp_src'] if phys else ''
            if temp is None and hh.get('temp'): temp = float(hh['temp']); tsrc = 'Windows（管理員）'
            drives.append({'d': L, 'used': round(used, 1), 'free': int(free), 'total': int(total), 'busy': round((d.get('disk_busy') or {}).get(L, 0.0), 1), 'rd': round(io[0]), 'wr': round(io[1]),
                           'kind': phys['kind'] if phys else '', 'name': phys['name'] if phys else '', 'temp': temp,
                           'temp_src': tsrc, 'data': L == data_drive, 'use': (L in (self.__dict__.get('_used_drives') or {L})), 'tmax': hh.get('tmax'), 'wear': hh.get('wear'), 'poh': hh.get('poh'),
                           'rerr': hh.get('rerr'), 'werr': hh.get('werr'), 'health': hh.get('health')})
        try: mq = self._merge_estimates()
        except Exception as ex: mq = {'items': [], 'all_left': 0, 'all_finish': time.time(), 'speed': 0, 'speed_enc': 0, 'samples': 0, 'error': str(ex)}
        for it in mq['items']: it['name'] = names.get(it['user'], it['user'])
        try: mq['lane'] = self._mq_lane(names)              # V0.6.17 SSD 複製／搬回 HDD 也一起顯示（三個介面同一份資料）
        except Exception: mq['lane'] = {}
        gov = _IoGovernor.get()
        recs = []
        for u, rec in list((getattr(self, 'video_recorders', {}) or {}).items()):
            recs.append({'u': u, 'name': names.get(u, u), 'speed': round(float(rec.get('speed') or 0))})
        return {'time': datetime.now().strftime('%H:%M:%S'), 'cpu': d.get('cpu'), 'ram': d.get('ram'), 'ram_used': d.get('ram_used', 0), 'ram_total': d.get('ram_total', 0), 'memx': self._memx(),
                'gpus': d.get('gpus') or [], 'temps': self._temps_now()[0], 'temp_srcs': self._temps_now()[1], 'temp_src': d.get('temp_src', ''), 'drives': drives, 'data_drive': data_drive,
                'net': {'rx': round(getattr(self, '_net_rx_rate', 0.0)), 'tx': round(getattr(self, '_net_tx_rate', 0.0)), 'video': round(getattr(self, '_net_video_rate', 0.0))},
                'rec_video': recs, 'rec_audio': len(getattr(self, 'experiment_recorders', {}) or {}), 'live': sum(1 for v in list(self.engine_status.values()) if v == 'LIVE'),
                'iogov': {'paused': bool(gov.paused), 'busy': gov.busy, 'pauses': gov.pauses, 'limit': gov.LIMIT, 'watching': bool(getattr(gov, 'watching', lambda: False)())},
                'merge': mq, 'qs': self._q_summary(), 'hist': list(pf.hist) if full else list(pf.hist)[-1:], 'disk_info_age': round(time.time() - pf.disk_t) if pf.disk_t else None,
                'store': self._web_store_safe(), 'prog_root': str(PACKAGE_ROOT), 'power': self._power_safe(), 'disk_helper': self._disk_helper_state(),
                'anom': self._anom_list(), 'health': self._health_info()}

    def _web_live_stats(self, q):
        """Concurrent lives + download speed for [from h1:00, to h2:00]. Download: measured (net_history.jsonl, from V0.5.68 on)
        and estimated for any past time from the recorded video files (size / length of each live)."""
        try:
            d1 = datetime.strptime(q.get('from') or datetime.now().strftime('%Y-%m-%d'), '%Y-%m-%d'); d2 = datetime.strptime(q.get('to') or q.get('from') or datetime.now().strftime('%Y-%m-%d'), '%Y-%m-%d')
            h1 = max(0, min(23, int(q.get('h1', 0) or 0))); h2 = max(1, min(24, int(q.get('h2', 24) or 24)))
        except Exception:
            return {'error': '日期格式不對'}
        t0 = d1.timestamp() + h1 * 3600; t1 = d2.timestamp() + h2 * 3600
        try:                                                     # V0.5.70 exact range (近 N 天 = now back N x 24 h)
            if q.get('s') and q.get('e'): t0 = float(q['s']); t1 = float(q['e'])
        except Exception: pass
        if t1 <= t0: t0, t1 = t1 - 3600, t0 + 3600
        t1 = min(t1, t0 + 92 * 86400)
        now = time.time(); span = t1 - t0
        step = 60 if span <= 2 * 86400 else 300 if span <= 8 * 86400 else 900 if span <= 32 * 86400 else 3600
        nb = int((t1 - t0) // step) + 1
        live_n = [0] * nb; rec_n = [0] * nb; est = [0.0] * nb
        active = self._web_active_sids()
        rows = self._web_db(f"SELECT s.id,s.username,{self._WEB_E},s.ended_at FROM sessions s WHERE {self._WEB_E} < ? AND (s.ended_at IS NULL OR s.ended_at >= ?) ORDER BY s.id",
                            (t1, datetime.fromtimestamp(t0 - 86400 * 2).isoformat()))
        cache = self.__dict__.setdefault('_stat_bytes', {}); sess = []
        for sid, u, st, en in rows:
            try: st = float(st)
            except Exception: continue
            if en:
                try: e = datetime.fromisoformat(str(en)).timestamp()
                except Exception: e = st
            elif int(sid) in active: e = now
            else: e = float(self._web_last_activity(int(sid)) or st)
            if e < t0 or st > t1 or e <= st: continue
            b = cache.get(sid) if en else None
            if b is None:
                try:
                    _l, files, _s = self._web_replay_files(int(sid))
                    b = sum(f['path'].stat().st_size for f in files if f['kind'] in ('video', 'flv') and f['path'].exists())
                except Exception: b = 0
                if en: cache[sid] = b
            sess.append((sid, u, st, e, b / max(60.0, e - st) if b else 0.0))
        diff_l = [0] * (nb + 1); diff_r = [0] * (nb + 1); diff_e = [0.0] * (nb + 1)
        for sid, u, st, e, rate in sess:
            a = max(0, int((st - t0) // step)); z = min(nb - 1, int((min(e, t1) - t0) // step))
            if z < a: continue
            diff_l[a] += 1; diff_l[z + 1] -= 1
            if rate: diff_r[a] += 1; diff_r[z + 1] -= 1; diff_e[a] += rate; diff_e[z + 1] -= rate
        cl = cr = 0; ce = 0.0
        for i in range(nb):
            cl += diff_l[i]; cr += diff_r[i]; ce += diff_e[i]; live_n[i] = cl; rec_n[i] = cr; est[i] = round(max(0.0, ce))
        meas = [None] * nb; mlive = [None] * nb
        try:
            with open(LOG_DIR / 'net_history.jsonl', 'r', encoding='utf-8') as f:
                sums = {}
                for ln in f:
                    try: r = json.loads(ln)
                    except Exception: continue
                    t = r.get('t', 0)
                    if t < t0 or t > t1: continue
                    i = int((t - t0) // step); v = sums.setdefault(i, [0.0, 0, 0]); v[0] += r.get('rx', 0); v[1] += 1; v[2] = max(v[2], r.get('live', 0))
                for i, (sm, n, lv) in sums.items():
                    if 0 <= i < nb: meas[i] = round(sm / n); mlive[i] = lv
        except Exception: pass
        heat = {}
        for i in range(nb):
            tt = t0 + i * step
            if tt > now: break
            dt = datetime.fromtimestamp(tt); key = dt.strftime('%Y-%m-%d'); row = heat.setdefault(key, [0] * 24)
            row[dt.hour] = max(row[dt.hour], live_n[i])
        pk = max(range(nb), key=lambda i: live_n[i]) if nb else 0
        return {'t0': t0, 't1': t1, 'step': step, 'now': now, 'live': live_n, 'rec': rec_n, 'est': est, 'meas': meas,
                'heat': [[k2, v] for k2, v in sorted(heat.items())], 'sessions': len(sess),
                'peak': {'n': live_n[pk] if nb else 0, 't': t0 + pk * step}, 'peak_dl': max([x for x in meas if x is not None] or [0]),
                'peak_est': max(est or [0]), 'log_from': self._netlog_first()}

    def _web_cats_save(self, body):
        try: d = json.loads(body.decode('utf-8') or '{}')
        except Exception: d = {}
        old = {x['id']: x for x in self._cats()}; new = []
        for i, x in enumerate(d.get('cats') or []):
            if not isinstance(x, dict): continue
            name = str(x.get('name') or '').strip()[:30]
            if not name: return {'ok': False, 'message': '分類標題不能空白'}
            cid = str(x.get('id') or '') or ('c' + ''.join(random.choice('abcdefghjkmnpqrstuvwxyz23456789') for _ in range(8)))
            f, err = self._cat_check_folder(x.get('folder') or name, new, cid)
            if err: return {'ok': False, 'message': err}
            col = str(x.get('color') or '') if re.fullmatch(r'#[0-9a-fA-F]{6}', str(x.get('color') or '')) else self.CAT_COLORS[i % len(self.CAT_COLORS)]
            new.append({'id': cid, 'name': name, 'folder': f, 'color': col})
        keep = {x['id'] for x in new}
        of = {u: c for u, c in self._cat_of().items() if c in keep}           # a deleted category: its streamers go back to 未分類
        gone = [o['folder'] for cid, o in old.items() if cid not in keep or next(x for x in new if x['id'] == cid)['folder'] != o['folder']]
        self.ui_settings.setValue('lib_cats', json.dumps(new, ensure_ascii=False)); self.ui_settings.setValue('lib_cat_of', json.dumps(of, ensure_ascii=False))
        st = self.__dict__.setdefault('_catst', {}); st.setdefault('old_dirs', []); st['old_dirs'] = list(dict.fromkeys(st['old_dirs'] + gone))
        self._cats_kick()
        return {'ok': True, 'cats': new, 'of': of}

    def _web_cats_add(self, body):
        """V0.6.62 add ONE category (name = folder) to the current list (never overwrites categories added elsewhere meanwhile)."""
        try: d = json.loads(body.decode('utf-8') or '{}')
        except Exception: d = {}
        name = str(d.get('name') or '').strip()[:30]
        if not name: return {'ok': False, 'message': '分類名字不能空白'}
        cur = self._cats(); ex = next((c for c in cur if c['name'] == name), None)
        if ex: return {'ok': True, 'id': ex['id'], 'cats': cur, 'existed': True}
        res = self._web_cats_save(json.dumps({'cats': cur + [{'name': name, 'folder': str(d.get('folder') or name)}]}, ensure_ascii=False).encode('utf-8'))
        if not res.get('ok'): return res
        c = res['cats'][-1]
        try: (LOG_DIR / 'update_log.txt').open('a', encoding='utf-8').write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] 主播分類：新增「{c["name"]}」（📁 {c["folder"]}）\n')
        except Exception: pass
        return {'ok': True, 'id': c['id'], 'cats': res['cats']}

    def _web_cats_assign(self, body):
        try: d = json.loads(body.decode('utf-8') or '{}')
        except Exception: d = {}
        u = str(d.get('u') or '').lstrip('@'); cid = str(d.get('id') or '')
        if not u: return {'ok': False, 'message': '沒有主播'}
        if cid and not any(x['id'] == cid for x in self._cats()): return {'ok': False, 'message': '這個分類不存在了，請重新整理'}
        of = self._cat_of()
        if cid: of[u] = cid
        else: of.pop(u, None)
        self.ui_settings.setValue('lib_cat_of', json.dumps(of, ensure_ascii=False))
        try: (LOG_DIR / 'update_log.txt').open('a', encoding='utf-8').write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] 主播分類：{u} → {cid or "未分類"}\n')
        except Exception: pass
        self._cats_kick()
        return {'ok': True, 'of': of}

    def _web_cats_info(self):
        of = self._cat_of(); cats = self._cats(); roster = []
        try: gr_ = self._rv_grades()
        except Exception: gr_ = {}
        for i in range(self.stream_list.count()):
            u = str(self.stream_list.item(i).data(Qt.UserRole) or '')
            if not u: continue
            ai = self._avatar_info(u)
            roster.append({'u': u, 'n': i + 1, 'name': self.streamer_names.get(u, u), 'cat': of.get(u, ''), 'avatar': bool(ai.get('avatar')), 'av': int(ai.get('avatar_mt') or 0) % 1000000007,
                           'g': str((gr_.get(u) or {}).get('g') or '')})                 # TK_V0.9.34 S／A／E／F（跟審核同一份）
        PZ = self._paused()
        for r in roster:
            if r['u'] in PZ: r['paused'] = 1; r['pt'] = PZ[r['u']]; r['pzl'] = _side_module('pzlive').get(self, r['u'])     # V1.1.45
        NC = self._nc()
        for r in roster:
            if r['u'] in NC: r['nc'] = 1                                         # V1.3.01 🔇 不收集資料
        for c in cats: c['count'] = sum(1 for r in roster if r['cat'] == c['id'])
        try:                                                     # V0.6.32 每位主播的統計（場次、MP4 合計、鑽石、留言、時長、觀眾、錄到 %…）
            stt = self._streamer_stats(); mp = self._mp4_sizes()
            for r in roster:
                x = stt.get(r['u']) or {}
                r.update({k: x.get(k, 0) for k in ('sess', 'last', 'dia', 'cmt', 'dur', 'view', 'peak')}); r['pct'] = x.get('pct')
                r['mp4'] = int(sum(mp.get(i, 0) for i in x.get('ids', [])))
            for c in cats: c['mp4'] = sum(r.get('mp4', 0) for r in roster if r['cat'] == c['id'])
            sc = self.__dict__.get('_sstat') or {}; ready = bool(sc.get('ready'))
            prog = {'done': sc.get('done', 0), 'total': sc.get('total', 0), 'err': sc.get('err', '')}
        except Exception: ready = False; prog = {}
        st = dict(self.__dict__.get('_catst') or {}); st.pop('old_dirs', None)
        return {'cats': cats, 'of': of, 'roster': roster, 'status': st, 'root': str(self._lib_root()), 'stats_ready': ready, 'stats_prog': prog}

    def _web_conn_probe(self, body):
        try: d = json.loads(body.decode('utf-8') or '{}')
        except Exception: d = {}
        u = str(d.get('u') or '').lstrip('@').strip()
        users = ([u] if u else []) + [x for x in self._conn_probe_pick() if x != u]
        ok = self._conn_probe_start(users[:5], known_live=[u] if u else [])
        return {'ok': ok, 'message': '' if ok else '已經在檢查中，請稍候'}

    def _web_live(self):
        """Same cards as the 主播清單 page: number, section (live / normal / stale), bottom band text."""
        out=[]; now=time.time()
        try: last=self._streamer_last_live()
        except Exception: last={}
        for i in range(self.stream_list.count()):
            u=str(self.stream_list.item(i).data(Qt.UserRole) or '')
            if not u: continue
            g=self.stream_grace.get(u) if hasattr(self,'stream_grace') else None
            live=self.engine_status.get(u)=='LIVE' or g is not None; st=self.stream_live_start.get(u)
            ts=last.get(u); hours=None if ts is None else max(0.0,(now-ts)/3600.0)
            section,tier,text=self._roster_tier(u,hours,live)
            ai=self._avatar_info(u)
            sid=self.engine_sessions.get(u) if live else None
            out.append({'u':u,'n':i+1,'name':self.streamer_names.get(u,u),'live':live,'section':section,'tier':tier,'text':text,
                        'viewers':int(self.stream_viewers.get(u,0) or 0) if live else 0,
                        'elapsed':fmt_elapsed(now-st) if (live and st) else '','diamonds':self._engine_stat(u,'gift_diamonds') if live else 0,
                        'gto':self._engine_stat(u,'gift_other_diamonds') if live else 0,   # V1.2.78 多人連線：送給台上其他人的（不算進這位主播）
                        'likes':(self._engine_stat(u,'like_room_total') or self._engine_stat(u,'likes')) if live else 0,
                        'priority':u in self.priority_streamers,'avatar':bool(ai.get('avatar')),'av':int(ai.get('avatar_mt') or 0)%1000000007,
                        'rec':u in getattr(self,'video_recorders',{}),'sessions':getattr(self,'_session_counts',{}).get(u,0),'sid':int(sid or 0),
                        'nv':u in getattr(self,'novideo_streamers',()),'nows':bool(live and getattr(self.engines.get(u),'_tlm_nows',False)),
                        'grace':(max(0,int(g['until']-now)) if g is not None else None),
                        'hlh':None})                 # V0.7.42.029 精彩預告
        return {'time':datetime.now().strftime('%H:%M:%S'),'rooms':out,'tier_days':list(self._tier_days())}

    def _web_db(self, sql, args):
        con=None
        try:
            con=sqlite3.connect(DB_PATH,timeout=2); con.execute('PRAGMA busy_timeout=1500'); return con.execute(sql,args).fetchall()
        except Exception: return []
        finally:
            if con:
                try: con.close()
                except Exception: pass

    def _web_room(self, u):
        sid=self.engine_sessions.get(u) or (getattr(self.engines.get(u),'session_id',None) if self.engines.get(u) else None)
        if not sid:
            r=self._web_db('SELECT id FROM sessions WHERE username=? AND id<9000000 ORDER BY id DESC LIMIT 1',(u,)); sid=r[0][0] if r else 0
        return dict(self._web_session(int(sid or 0),chat_limit=120),live=self.engine_status.get(u)=='LIVE',avatar=avatar_path(u).exists(),
                    rec=u in getattr(self,'video_recorders',{}))

    def _web_last_activity(self, sid):
        """V0.5.41 a session left open (program closed / crashed while live): it really ended at its last event."""
        best=0.0
        for t in ('comments','gifts','joins','likes','viewer_samples'):
            r=self._web_db(f'SELECT MAX(ts) FROM {t} WHERE session_id=?',(sid,))
            if r and r[0][0]: best=max(best,float(r[0][0]))
        return best or None

    def _web_sessions(self, n, frm, to, u, sq, cat, us):
        try: PN = __import__('collections').Counter(int(x['psid']) for x in self._phr_db()['items'].values() if x.get('psid'))   # TK_V1.0.11 手機場次幾段
        except Exception: PN = {}
        edc=self._edit_counts()                                    # V0.6.76 已剪輯（共 N 段）
        subs=_stt_sub_sids()                                       # V0.6.82 有字幕
        try: lvs={int(k):int(v['lv']) for k,v in self._snote_all().items() if isinstance(v,dict) and v.get('lv') is not None}   # V0.6.87 保存等級
        except Exception: lvs={}
        where=''; args=[]
        ul=[x for x in str(us or '').split(',') if x.strip()]
        if (sq or cat or ul) and not u:                    # V0.6.52／V0.6.54 搜尋、分類、選主播：那些主播的全部場次（不受一次載入場數限制）
            con=None; S=None
            try:
                con=sqlite3.connect(str(DB_PATH),timeout=3); con.execute('PRAGMA busy_timeout=3000'); S=self._sessions_filter_users(con,sq,cat,ul)
            except Exception: S=None
            finally:
                if con is not None:
                    try: con.close()
                    except Exception: pass
            sid=int(str(sq).strip().lstrip('#')) if str(sq or '').strip().lstrip('#').isdigit() else None
            if S is not None and (S or cat or ul):
                L=sorted(S); parts=[]
                for i in range(0,len(L),500): parts.append(f's.username IN ({",".join("?"*len(L[i:i+500]))})'); args.extend(L[i:i+500])
                if sid is not None: parts.append('s.id=?'); args.append(sid)
                where+=' AND ('+(' OR '.join(parts) if parts else '0')+')'; n=100000
            elif sid is not None: where+=' AND s.id=?'; args.append(sid); n=100000
        try:
            if frm: where+=f' AND {self._WEB_E}>=?'; args.append(datetime.strptime(str(frm)[:10],'%Y-%m-%d').timestamp()); n=100000     # V0.6.54 日期篩選也不限場數
            if to: where+=f' AND {self._WEB_E}<?'; args.append(datetime.strptime(str(to)[:10],'%Y-%m-%d').timestamp()+86400)
        except Exception: where=''; args=[]
        if u: where+=' AND s.username=? COLLATE NOCASE'; args.append(str(u).lstrip('@')); n=max(n,100000)   # V0.6.37 看單一主播：不限場數
        rows=self._web_db(f"""SELECT s.id,s.username,s.started_at,s.ended_at,s.live_start_epoch,s.status,COALESCE(s.last_total_viewers,0),COALESCE(s.peak_viewers,0),
                             COALESCE((SELECT SUM(g.diamonds) FROM gifts g WHERE g.session_id=s.id),0),COALESCE((SELECT COUNT(*) FROM comments c WHERE c.session_id=s.id),0)
                             FROM sessions s WHERE 1=1 {where} ORDER BY COALESCE(s.live_start_epoch,0) DESC, s.id DESC LIMIT ?""",tuple(args)+(max(1,min(1000,n)) if not u and n<100000 else 100000,))
        media=self._web_media_index(); out=[]; active=self._web_active_sids(); mp4s=self._mp4_sizes(); conv=self._converting_sids()
        for sid,u,st,en,lse,status,tv,peak,dia,com in rows:
            try: start=float(lse) if lse else datetime.fromisoformat(str(st)).timestamp()
            except Exception: start=None
            try: end=datetime.fromisoformat(str(en)).timestamp() if en else None
            except Exception: end=None
            if not en and int(sid) not in active:                # left open: not really live any more
                end=self._web_last_activity(int(sid)) or start; en='open'
            try: m0=datetime.fromisoformat(str(st)).timestamp() if st else None       # V0.6.08 錄到幾 %（同主程式「錄製區間」）
            except Exception: m0=None
            e1=end or time.time()
            pct=round(max(0.0,min(100.0,(e1-max(m0,start))/(e1-start)*100))) if (start and m0 and e1>start) else None
            out.append({'id':sid,'u':u,'name':self.streamer_names.get(u,u),'start':datetime.fromtimestamp(start).strftime('%m-%d %H:%M') if start else '',
                        'day':datetime.fromtimestamp(start).strftime('%Y-%m-%d') if start else '',
                        'dur':fmt_elapsed((end or time.time())-start) if start else '','live':not en,'viewers':tv,'peak':peak,'diamonds':dia,'comments':com,
                        'avatar':avatar_path(u).exists(),'media':media.get(int(sid),''),'ts':start or 0,'secs':int((end or time.time())-start) if start else 0,'pct':pct,'mp4':int(mp4s.get(int(sid),0)),'conv':int(sid) in conv,'pn':(PN.get(int(sid),0) if int(sid)>=9000000 else 0),'ed':int(edc.get(int(sid),0)),'srt':int(sid) in subs,'lv':lvs.get(int(sid))})
        return out

    def _web_hchart(self, ids, top):
        """{sid: {t0 開播, m0 開始監控, t1 結束, pct 錄到的比例, v [[秒, 人數|None]...], g 前 N 高價禮物 [[秒, 鑽石, 暱稱, 禮物, 數量]]}}.
        Runs on a worker thread (own SQLite connection); ended sessions are cached."""
        try: top = int(self.cfg('hchart.top') if top is None else top)
        except Exception: top = 10
        top = max(0, min(50, top)); out = {}; now = time.time()
        cache = self.__dict__.setdefault('_hc_cache', {})
        try: active = self._web_active_sids()
        except Exception: active = set()
        con = None
        try:
            con = sqlite3.connect(DB_PATH, timeout=3); con.execute('PRAGMA busy_timeout=2000')
            for sid in [int(x) for x in ids if str(x).strip().lstrip('-').isdigit()][:80]:
                key = (sid, top); live = sid in active
                if not live and key in cache: out[sid] = cache[key]; continue
                r = con.execute('SELECT started_at,ended_at,live_start_epoch FROM sessions WHERE id=?', (sid,)).fetchone()
                if not r: continue
                def _ts(v):
                    try: return datetime.fromisoformat(str(v)).timestamp() if v else None
                    except Exception: return None
                m0 = _ts(r[0])
                try: le = float(r[2]) if r[2] else None
                except Exception: le = None
                t1 = _ts(r[1]) if r[1] else None
                if t1 is None:
                    t1 = now if live else (self._web_last_activity(sid) or m0 or now)
                if m0 is None: m0 = le or t1
                t0 = le if (le and le < m0) else m0
                t1 = max(t1, m0 + 1)
                span = max(1.0, t1 - t0); pct = round(100 * (t1 - m0) / span, 1)
                vs = con.execute('SELECT ts,viewers FROM viewer_samples WHERE session_id=? ORDER BY ts', (sid,)).fetchall()
                N = 160; w = max(1.0, (t1 - m0) / N); bk = [None] * N
                for ts, v in vs:
                    try: i = int((float(ts) - m0) / w)
                    except Exception: continue
                    if 0 <= i < N: bk[i] = max(bk[i] or 0, int(v or 0))
                v = [[round(m0 - t0 + (i + .5) * w), x] for i, x in enumerate(bk)]
                while v and v[-1][1] is None: v.pop()
                g = []
                if top:
                    g = [[round(float(ts) - t0), int(d or 0), str(nk or un or ''), str(gn or ''), int(c or 1)] for ts, nk, un, gn, c, d in con.execute(
                        'SELECT ts,nickname,username,gift_name,count,diamonds FROM gifts WHERE session_id=? AND diamonds>0 ORDER BY diamonds DESC, ts LIMIT ?', (sid, top))]
                d = {'t0': round(t0), 'm0': round(m0 - t0), 't1': round(t1 - t0), 'pct': pct, 'v': v, 'vmax': max([x for _t, x in v if x] or [0]),
                     'g': g, 'live': live, 'guess': not bool(le)}
                out[sid] = d
                if not live: cache[key] = d
            while len(cache) > 600: cache.pop(next(iter(cache)), None)   # TK_V0.8.34.029 最多 600 筆（舊的先丟）
        finally:
            if con is not None:
                try: con.close()
                except Exception: pass
        return {'cfg': self._hc_cfg(), 'items': out}

    def _view_ease(self, s):
        """背景把影片傳給幫手的時候，每傳 16 MB 問一次：最近 45 秒有人在看 → 多等一點點（不停，只是慢一點），硬碟先給你看的用."""
        now=time.time()
        if now-max(float(getattr(self,'_view_t',0) or 0),float(getattr(self,'_media_t',0) or 0))<45: time.sleep(s)

    def _web_media_index(self):
        """session id -> 'v' (MP4 video) / 'f' (FLV, not merged yet: sound only on the phone) / 'a' (M4A sound). Cached 60 s.
        打開歷史清單會用到：以前超過 60 秒就當場把每一場的資料夾、每一支影片問一遍，硬碟在忙就整頁等. 現在一次只有一條在背景列，手上有上次的最多等 1 秒就先給."""
        c=getattr(self,'_web_mi_cache',None)
        if c and time.time()-c[0]<60: return c[1]
        S=self.__dict__.setdefault('_web_mi_s',{'lk':threading.Lock(),'busy':False,'ev':threading.Event(),'m':None})
        with S['lk']:
            go=not S['busy']
            if go: S['busy']=True; S['ev'].clear()
        if go:
            def bg():
                try: S['m']=self._web_mi_build()
                except Exception: pass
                finally: S['busy']=False; S['ev'].set()
            threading.Thread(target=bg,name='TikLiveMedIdx',daemon=True).start()
        S['ev'].wait(1.0 if (c or S['m']) else 60)
        c2=getattr(self,'_web_mi_cache',None) or c
        return c2[1] if c2 else (S['m'] or {})

    def _web_mi_build(self):
        idx={}; DC=self.__dict__.setdefault('_web_mi_d',{}); seen=set()
        def put(sid,k):
            rank={'v':3,'f':2,'a':1}
            if rank.get(k,0)>rank.get(idx.get(sid,''),0): idx[sid]=k
        def sess(top,aud):                                                        # 這層的 session_ 資料夾；沒變的（修改時間一樣、10 分鐘沒動）用上次看的
            try: it=os.scandir(top)
            except OSError: return
            with it:
                for d in it:
                    m=re.match(r'session_(\d+)_',d.name)
                    try:
                        if not m or not d.is_dir(): continue
                        mt=d.stat().st_mtime; key=('a' if aud else 'v',d.path); h=DC.get(key); seen.add(key)
                        if h and h[0]==mt and time.time()-mt>600: k=h[1]
                        else:
                            with os.scandir(d.path) as i2: L=[(x.name.lower(),x.stat().st_size if aud else 1) for x in i2]
                            if aud: k='a' if any(n.endswith(('.m4a','.mp3')) and z>0 for n,z in L) else ''
                            else: k='v' if any(n.endswith('.mp4') for n,_z in L) else 'f' if any(n.endswith('.flv') for n,_z in L) else ''
                            DC[key]=(mt,k)
                        if k: put(int(m.group(1)),k)
                    except OSError: pass
        try: roots=self._video_roots()
        except Exception: roots=set()
        for root in roots:
            try:
                if not root.exists(): continue
                with os.scandir(root) as it_: tops=[e.path for e in it_ if not e.name.startswith('session_') and e.is_dir()]
                for top in tops+[root]: sess(top,False)
            except Exception: pass
        for root in self._audio_roots():
            if root: sess(root,True)
        for k_ in [k_ for k_ in list(DC) if k_ not in seen]: DC.pop(k_,None)
        try:
            lroot=self._lib_root(); MM={}
            for sid,kinds in self._lib_index().items():
                vok=False                                                    # V0.6.59 MP4 被手動刪掉了（例如用檔案總管）→ 不再標「影片」
                for _jf,pl in kinds.get('video',[]) or []:
                    for x in _plist((pl or {}).get('parts'))+[{'file':(pl or {}).get('merged_file')}]:
                        n=x.get('file')
                        if n and lroot is not None:
                            p_=Path(lroot)/str(n)
                            if p_.name.lower() in self._lib_dir_z(p_.parent,MM): vok=True; break
                    if vok: break
                if vok: put(int(sid),'v')
                if kinds.get('audio'): put(int(sid),'a')
        except Exception: pass
        self._web_mi_cache=(time.time(),idx)
        return idx

    def _web_replay_files(self, sid):
        """(live_start_epoch, files[{path,kind}], segs[{f,start,end,off}]) - times in seconds from the TikTok live start.
        kind: video (MP4, plays on the phone), flv (only through the sound stream), audio (M4A/MP3 file)."""
        cache=self.__dict__.setdefault('_web_rf_cache',{})
        c=cache.get(sid)
        if c and time.time()-c[0]<20: return c[1]
        live=float(self._history_live_epoch(sid))
        try: parts=self.video_parts_for(sid)
        except Exception: parts=[]
        files=[]; segs=[]; seen={}
        for p in parts:
            key=str(p['path'])
            if key not in seen:
                seen[key]=len(files); ext=Path(key).suffix.lower()
                files.append({'path':Path(key),'kind':'video' if ext in ('.mp4','.m4v','.mov') else 'flv'})
            st=max(0.0,float(p['start_epoch'])-live); en=(float(p['end_epoch'])-live) if p.get('end_epoch') else None
            segs.append({'f':seen[key],'start':round(st,2),'end':round(en,2) if en else None,'off':float(p.get('offset',0) or 0)})
        if not files:
            a=self._history_audio_file(sid)
            if a:
                try: rec=self._history_recording_info(sid,live,None)
                except Exception: rec={}
                files.append({'path':Path(a),'kind':'audio'})
                segs.append({'f':0,'start':round(float(rec.get('record_start_sec') or 0),2),'end':None,'off':0.0})
        res=(live,files,segs); cache[sid]=(time.time(),res)
        if len(cache)>40: cache.pop(next(iter(cache)),None)
        return res

    def _web_replay(self, sid):
        s=self._web_db('SELECT username,started_at,ended_at,COALESCE(last_total_viewers,0),COALESCE(peak_viewers,0) FROM sessions WHERE id=?',(sid,))
        if not s: return {'id':0}
        u,st,en,tv,peak=s[0]
        live,files,segs=self._web_replay_files(sid)
        try: end=datetime.fromisoformat(str(en)).timestamp() if en else time.time()
        except Exception: end=time.time()
        if not en and int(sid) not in self._web_active_sids():   # V0.5.41 left open after the program closed: ends at the last event / video
            last=self._web_last_activity(int(sid)) or live
            for sg in segs:
                if sg.get('end'): last=max(last,live+float(sg['end']))
            end=max(last,live+1); en='open'
        total=max(1.0,end-live)
        R=lambda ts: round(float(ts)-live,1) if ts else 0.0
        nick='COALESCE(NULLIF(nickname,""),username)'
        chat=[[R(a),b,c] for a,b,c in self._web_db(f'SELECT ts,{nick},comment FROM comments WHERE session_id=? ORDER BY ts LIMIT 40000',(sid,))]
        gifts=[[R(a),b,c,int(d or 1),int(e or 0),f or ''] for a,b,c,d,e,f in self._web_db(f'SELECT ts,{nick},gift_name,count,diamonds,COALESCE(gift_id,"") FROM gifts WHERE session_id=? ORDER BY ts LIMIT 20000',(sid,))]   # V0.6.46 +gift_id
        joins=[[R(a),b] for a,b in self._web_db(f'SELECT ts,{nick} FROM joins WHERE session_id=? ORDER BY ts LIMIT 40000',(sid,))]
        try: songs=[[R(a),b,_song_hash(c)] for a,b,c in self._web_db(f'SELECT ts,{nick},song FROM songs WHERE session_id=? ORDER BY ts LIMIT 5000',(sid,))]   # V1.1.01
        except Exception: songs=[]
        vs=self._web_db('SELECT ts,viewers,COALESCE(total_viewers,0) FROM viewer_samples WHERE session_id=? ORDER BY ts',(sid,))
        step=max(1,len(vs)//400); vs=[[R(a),int(b or 0),int(c or 0)] for a,b,c in vs[::step]]
        # V0.5.67 the PC's 12 cards on the phone: cumulative series that follow the playback time
        def thin(L, n=600):
            if len(L) <= n: return L
            st = len(L) / float(n); out = [L[int(i * st)] for i in range(n)]; out[-1] = L[-1]; return out
        lk = []; acc = 0; rt = 0
        ui_ = {}; lkn = []; le_ = _side_module('likest').Est()                                             # V1.5.40 每個人的按讚累積：一分鐘併一筆（手機的 ❤ 按讚 分頁）
        for a, c, r, un, nk in self._web_db(f'SELECT ts,COALESCE(count,1),COALESCE(room_total,0),username,{nick} FROM likes WHERE session_id=? ORDER BY ts', (sid,)):
            acc += int(c or 0); rt = max(rt, int(r or 0)); lk.append([R(a), max(acc, rt)])
            un = str(un or nk or '')
            if un not in ui_: ui_[un] = len(lkn); lkn.append(str(nk or un))
            else: lkn[ui_[un]] = str(nk or lkn[ui_[un]])
            le_.feed(R(a), c, ui_[un], r)
        lku = [[t_, k_, a_, x_] for t_, k_, a_, x_ in le_.bins()]                # V1.6.60 [時間, 誰, 收到幾下, 估幾下]
        sh = [R(a) for (a,) in self._web_db('SELECT ts FROM shares WHERE session_id=? ORDER BY ts LIMIT 20000', (sid,))]
        fo = [R(a) for (a,) in self._web_db('SELECT ts FROM follows WHERE session_id=? ORDER BY ts LIMIT 20000', (sid,))]
        seen = set(); uo = []; jn = set(); rj = []; nrep = 0
        evs = self._web_db('SELECT ts,username,0 FROM comments WHERE session_id=? UNION ALL SELECT ts,username,0 FROM gifts WHERE session_id=? '
                           'UNION ALL SELECT ts,username,1 FROM joins WHERE session_id=? UNION ALL SELECT ts,username,0 FROM likes WHERE session_id=? ORDER BY 1', (sid, sid, sid, sid))
        for a, un, isj in evs:
            un = str(un or '')
            if un and un not in seen: seen.add(un); uo.append([R(a), len(seen)])
            if isj and un:
                if un in jn: nrep += 1; rj.append([R(a), nrep])
                else: jn.add(un)
        top=[list(r) for r in self._web_db(f'SELECT {nick},SUM(diamonds),COUNT(*) FROM gifts WHERE session_id=? GROUP BY username ORDER BY SUM(diamonds) DESC LIMIT 30',(sid,))]
        try: snaps=[[round(t-live,1),n] for t,n,_p in self._snap_list(sid)]       # V0.6.62 只錄聲音的快照
        except Exception: snaps=[]
        if not snaps:                                                           # TK_V0.8.94 還沒截 20 張：拿做好的預覽圖（每 30 秒／每 2 秒）平均挑 20 張，回放一樣可以看圖
            try: snaps=self._snap_from_pv(sid)
            except Exception: snaps=[]
        ff=bool(self._experiment_ffmpeg()) if files else False
        fl=[]
        for i,f in enumerate(files):
            try: mb=round(f['path'].stat().st_size/1e6,1)
            except Exception: mb=0
            fl.append({'url':f'/media/{sid}/{i}','kind':f['kind'],'mb':mb})
        segs=list(segs)                                                         # TK_V0.9.78 手機錄屏：另一個版本（不動快取的 segs）
        try:                                                                    # V1.1.75 手機特效＋上傳的手機／平板錄屏：照合併設定接（沒設定＝上傳的蓋過重疊的時間）
            fidx = {}
            for x in self._phr_for_sid(sid):
                fl.append({'url':f'/phrec/{x["id"]}','kind':'phone','mb':round((x.get('size') or 0)/1e6,1)}); fidx[str(x['id'])] = len(fl)-1
            for iid_, a_, b_, off_ in self._mix_segs(sid, live):
                if str(iid_) in fidx: segs.append({'f':fidx[str(iid_)],'start':round(a_,2),'end':round(b_,2),'off':round(off_,2)})
        except Exception: pass
        return {'id':sid,'u':u,'name':self.streamer_names.get(u,u),'avatar':avatar_path(u).exists(),'live_start':live,'total':round(total,1),'ended':bool(en),
                'start':datetime.fromtimestamp(live).strftime('%Y-%m-%d %H:%M'),'dur':fmt_elapsed(total),'viewers':tv,'peak':peak,
                'files':fl,'segs':segs,'stream':ff and any(f['kind'] in ('video','flv') for f in files),
                'chat':chat,'gifts':gifts,'joins':joins,'songs':songs,'vs':vs,'top':top,'lk':thin(lk),'lkn':lkn,'lku':lku,'lkp':le_.pre,'sh':sh,'fo':fo,'uo':thin(uo),'rj':thin(rj),'lv':self._web_lv_ok(u,sid) if not en else False,'snaps':snaps,'snap_layout':self._shot_layout(sid),'yt':[dict({'L0':y[0],'url':y[1],'k':y[2]},**({'rg':_side_module('vecs').ytrg(self,y[1])} if _side_module('vecs').ytrg(self,y[1]) else {})) for y in (self._yt_linkmap().get(int(sid)) or [])]}

    def _web_lv_ok(self, u, sid):
        """V0.6.53 這場還在直播、而且正在錄影 → 回放畫面可以用「直播畫面（可回看）」（LIVE 時移）。"""
        try:
            rec=dict(self.video_recorders.get(u) or {})
            return bool(self.engine_status.get(u)=='LIVE' and rec.get('flv') and Path(rec['flv']).exists() and int(rec.get('session_id') or 0)==int(sid))
        except Exception: return False

    def _web_media(self, sock, sid, i):
        """MP4 / M4A of a session with byte ranges (the phone can jump anywhere). Sent in pieces, never all at once."""
        def run():                                                             # V1.5.33 找檔案、讀大小、開檔都在背景（硬碟忙時畫面卡過 6 秒）
            try: _,files,_=self._web_replay_files(sid); f=files[i]
            except Exception: self._ui_call.emit(lambda: self._phone_send(sock,'404 Not Found','not found')); return
            if f['kind']=='flv': self._ui_call.emit(lambda: self._phone_send(sock,'415 Unsupported','flv')); return
            ext=f['path'].suffix.lower()
            ctype={'.mp4':'video/mp4','.m4v':'video/mp4','.mov':'video/quicktime','.m4a':'audio/mp4','.mp3':'audio/mpeg'}.get(ext,'application/octet-stream')
            self._web_send_file_bg(sock,f['path'],ctype)
        threading.Thread(target=run,name='TikLiveMediaFind',daemon=True).start()

    def _web_send_file_bg(self, sock, path, ctype, **kw):
        """V1.5.33 背景先讀大小、開好檔案，再回畫面執行緒傳（開檔不會卡畫面）；連線已經斷了就關檔."""
        def run():
            try: size=path.stat().st_size; fh=open(path,'rb')
            except Exception: size,fh=0,None
            def go():
                try: self._web_send_file(sock,path,ctype,_open=(size,fh),**kw)
                except RuntimeError:                                            # 手機已經斷線：連線物件沒了
                    try: fh and fh.close()
                    except Exception: pass
            self._ui_call.emit(go)
        if threading.current_thread() is threading.main_thread(): threading.Thread(target=run,name='TikLiveFileOpen',daemon=True).start()
        else: run()

    def _web_send_file(self, sock, path, ctype, touch, cache, dlname, _open):
        if _open is None: self._web_send_file_bg(sock,path,ctype,touch=touch,cache=cache,dlname=dlname); return   # V1.5.33 開檔一律在背景
        if touch:                                                # V0.6.46 touch=False: a small gift animation file, not someone watching a video
            try: _IoGovernor.get().reading()                         # V0.5.72 someone is watching: convert gently
            except Exception: pass
            self._media_t = time.time()                              # V0.6.41 真的在看影片／聽錄音（不是網頁每幾秒的更新）
        try:
            size,fh=_open if _open else (path.stat().st_size,open(path,'rb'))
            if fh is None: raise OSError
        except Exception: self._phone_send(sock,'404 Not Found','not found'); return
        rng=str((getattr(sock,'_hdr',{}) or {}).get('range','')).strip()
        m=re.match(r'bytes=(\d*)-(\d*)$',rng); a,b=0,size-1; code='200 OK'; extra=''
        if m and (m.group(1) or m.group(2)):
            if m.group(1): a=int(m.group(1)); b=int(m.group(2)) if m.group(2) else size-1
            else: a=max(0,size-int(m.group(2)))
            b=min(b,size-1)
            if a>b:
                fh.close(); self._phone_send(sock,'416 Range Not Satisfiable','',extra=f'Content-Range: bytes */{size}\r\n'); return
            code='206 Partial Content'; extra=f'Content-Range: bytes {a}-{b}/{size}\r\n'
        if dlname:                                                             # TK_V0.8.79 下載到手機（存成這個檔名）
            from urllib.parse import quote as _q
            extra+=f"Content-Disposition: attachment; filename=\"download{(Path(str(dlname)).suffix or '.mp4')}\"; filename*=UTF-8''{_q(str(dlname))}\r\n"   # TK_V1.0.51 備用檔名跟著副檔名
        try:
            fh.seek(a)
            sock.write(f'HTTP/1.1 {code}\r\nContent-Type: {ctype}\r\nContent-Length: {b-a+1}\r\nAccept-Ranges: bytes\r\nCache-Control: {f"private, max-age={int(cache)}" if cache else "no-store"}\r\n{extra}Connection: close\r\n\r\n'.encode('ascii'))
        except Exception:
            fh.close(); return
        # TK_V0.8.34.019 讀檔改在背景執行緒（硬碟忙時一次讀可能卡幾百毫秒）：畫面執行緒只把讀好的資料寫給網頁，最多先讀 4 MB
        from collections import deque as _dq
        Q=_dq(); lk=threading.Lock(); ev=threading.Event(); S={'left':b-a+1,'eof':False,'closed':False,'qb':0,'kick':False}
        def close_fh(*_):
            S['closed']=True; ev.set()
        def pump(*_):
            S['kick']=False
            if S['closed']: return
            try:
                while sock.bytesToWrite()<(1<<20):
                    with lk:
                        data=Q.popleft() if Q else None
                        if data is not None: S['qb']-=len(data)
                        eof=S['eof']
                    if data is None:
                        if eof: S['closed']=True; ev.set(); sock.disconnectFromHost()
                        break
                    sock.write(data); ev.set()
            except Exception: close_fh()
        def reader():
            try:
                while not S['closed'] and S['left']>0:
                    if S['qb']>=(4<<20): ev.wait(0.5); ev.clear(); continue
                    data=fh.read(min(256*1024,S['left'])); S['n']=S.get('n',0)+1
                    if S['n']>8 and self._busy_guard(ignore_c=True)[0]: time.sleep(0.05)     # 監控最優先：電腦真的很吃緊（CPU、錄影硬碟撐滿一段時間）→ 看片的讀檔放慢到約 5 MB/s，照樣看得了
                    if not data: break
                    S['left']-=len(data)
                    with lk: Q.append(data); S['qb']+=len(data)
                    if not S['kick']:
                        S['kick']=True
                        try: self._ui_call.emit(pump)
                        except Exception: break
            except Exception: pass
            finally:
                with lk: S['eof']=True
                try: fh.close()
                except Exception: pass
                try: self._ui_call.emit(pump)
                except Exception: pass
        sock.bytesWritten.connect(pump); sock.disconnected.connect(close_fh)
        threading.Thread(target=reader,name='TikLiveWebFile',daemon=True).start()

    def _web_audio_stream(self, sock, sid, t):
        try: _IoGovernor.get().reading()
        except Exception: pass
        """Sound only, starting at live second t (FFmpeg -> AAC 64 kbps, ~29 MB per hour). Works for FLV that is
        not merged yet and saves data on mobile internet. Paced to at most ~45 s ahead of playback."""
        ff=self._experiment_ffmpeg()
        try: _,files,segs=self._web_replay_files(sid)
        except Exception: files,segs=[],[]
        if not ff or not segs: self._phone_send(sock,'404 Not Found','no media'); return
        def seg_end(k):
            s=segs[k]
            if s['end'] is not None: return s['end']
            nxt=[x['start'] for x in segs if x['start']>s['start']]
            return min(nxt) if nxt else 1e12
        cand=None
        for k,s in enumerate(segs):
            if s['start']<=t<=seg_end(k)+1: cand=s
        if cand is None:
            later=[s for s in segs if s['start']>t]
            if not later: self._phone_send(sock,'404 Not Found','no media at this time'); return
            cand=min(later,key=lambda s:s['start']); t=cand['start']
        f=files[cand['f']]; pos=max(0.0,t-cand['start']+cand['off'])
        cmd=[ff,'-hide_banner','-loglevel','error','-nostdin']+(['-ss',f'{pos:.2f}'] if pos>0.5 else [])+['-i',str(f['path']),
             '-vn','-map','0:a:0','-ac','2','-ar','44100','-c:a','aac','-b:a','64k','-f','adts','pipe:1']
        try: p=subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,**self._experiment_no_window_kwargs())
        except Exception as ex: self._phone_send(sock,'500 Error',f'ffmpeg: {ex}'); return
        try: sock.write(b'HTTP/1.1 200 OK\r\nContent-Type: audio/aac\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n')
        except Exception: p.kill(); return
        state={'alive':True}
        sock.disconnected.connect(lambda: state.__setitem__('alive',False))
        def out(d):
            if not state['alive']: return
            try: sock.write(d)
            except Exception: state['alive']=False
        def fin():
            if not state['alive']: return
            try: sock.disconnectFromHost()
            except Exception: pass
        def worker():
            t0=time.time(); sent=0
            try:
                while state['alive']:
                    data=p.stdout.read1(16384) if hasattr(p.stdout,'read1') else p.stdout.read(16384)
                    if not data: break
                    sent+=len(data); self._ui_call.emit(lambda d=data: out(d))
                    while state['alive'] and sent/8000.0-(time.time()-t0)>45: time.sleep(0.5)
            except Exception: pass
            finally:
                try: p.kill()
                except Exception: pass
                self._ui_call.emit(fin)
        threading.Thread(target=worker,daemon=True).start()

    def _web_manifest(self, base):
        base=re.sub(r'[^A-Za-z0-9/]','',str(base or ''))[:40]
        th=THEME; nm=self.pc_role_name(); test=self.pc_role()=='test'
        try: hp_=self._hlp_role()
        except Exception: hp_=False
        if hp_:                                                                 # V1.4.07 3060 幫手版加到手機主畫面：自己的名字、橘色 3、打開就是幫手的精簡畫面
            return json.dumps({'name':(self.pc_digit()+' TikLive 幫手・'+self._hlp_nm()).strip(),'short_name':(self.pc_digit()+' TikLive 幫手').strip(),'id':'/tiklive-helper','start_url':base+'/','scope':'/','display':'standalone','orientation':'any',
                               'background_color':th['bg'],'theme_color':th.get('nav','#0a0e13'),
                               'icons':[{'src':'/icon-192.png','sizes':'192x192','type':'image/png','purpose':'any'},{'src':'/icon-512.png','sizes':'512x512','type':'image/png','purpose':'any'},
                                        {'src':'/icon-512.png','sizes':'512x512','type':'image/png','purpose':'maskable'}]},ensure_ascii=False)
        dg_=self.pc_digit(); dg_=(dg_+' ') if dg_ else ''                      # V1.4.64 共用規則 1：名稱前面帶電腦數字
        return json.dumps({'name':f'{dg_}TikLive Monitor・{nm}','short_name':('TikLive 測試' if test else f'{dg_}TikLive 24/7'),'id':('/tiklive-test' if test else '/tiklive-247'),'start_url':base+'/#live','scope':'/',
                           'display':'standalone','orientation':'any','background_color':th['bg'],'theme_color':th.get('nav','#0a0e13'),
                           'icons':[{'src':'/icon-192.png','sizes':'192x192','type':'image/png','purpose':'any'},
                                    {'src':'/icon-512.png','sizes':'512x512','type':'image/png','purpose':'any'},
                                    {'src':'/icon-512.png','sizes':'512x512','type':'image/png','purpose':'maskable'}],
                           # TK_V0.8.80 TikTok「分享」選單裡出現 TikLive（送過來的連結直接新增主播／下載影片）＋長按圖示的快捷選單
                           'share_target':{'action':base+'/','method':'GET','params':{'title':'st','text':'sx','url':'su'}},
                           'shortcuts':[{'name':'貼上並新增','short_name':'貼上新增','url':base+'/#paste','icons':[{'src':'/icon-192.png','sizes':'192x192'}]},
                                        {'name':'精彩畫面','short_name':'精彩畫面','url':base+'/#fxh','icons':[{'src':'/icon-192.png','sizes':'192x192'}]},   # V1.2.71 長按圖示直接進
                                        {'name':'TKDownloader','short_name':'TKDownloader','url':base+'/#tool/tkd','icons':[{'src':'/icon-192.png','sizes':'192x192'}]},
                                        {'name':'直播中','short_name':'直播中','url':base+'/#live','icons':[{'src':'/icon-192.png','sizes':'192x192'}]},
                                        {'name':'新增主播','short_name':'新增主播','url':base+'/#add','icons':[{'src':'/icon-192.png','sizes':'192x192'}]}]},ensure_ascii=False)

    def _web_pwa(self, sock, name, q):
        import base64
        if name=='manifest.webmanifest':
            self._phone_send(sock,'200 OK',self._web_manifest(q.get('b','')),'application/manifest+json; charset=utf-8'); return
        if name=='sw.js':
            self._phone_send(sock,'200 OK',WEB_SW_JS,'text/javascript; charset=utf-8'); return
        sz_='512' if name=='icon-512.png' else ('180' if name=='apple-touch-icon.png' else '192')
        try: bd_=(self.pc_digit() or '3') if self._hlp_role() else ('1' if self.pc_role()=='main' else '')   # V1.4.06 手機圖示：1060 綠色「1」、3060 橘色「3」
        except Exception: bd_=''
        if bd_=='4': data=json.loads((Path(__file__).resolve().parent/'ico4.json').read_text(encoding='utf-8'))[sz_]   # V1.5.47 4080＝紫色 4
        elif bd_: data=self.WEB_ICO_BADGE[bd_+'_'+sz_]
        elif self.pc_role()=='test': data=WEB_ICON_512_T if name=='icon-512.png' else (WEB_ICON_180_T if name=='apple-touch-icon.png' else WEB_ICON_192_T)
        else: data=WEB_ICON_512 if name=='icon-512.png' else (WEB_ICON_180 if name=='apple-touch-icon.png' else WEB_ICON_192)
        self._phone_send(sock,'200 OK',base64.b64decode(data),'image/png',cache=604800)

    def _web_page_html(self, base):   # V1.1.96 同一組（網址／主題／電腦名）只組一次，並拿掉版本註解（頁面小 5%）
        H_=_phone_html(); k=(base,THEME_MODE.get('mode','dark'),self.pc_role_name(),self.pc_role(),APP_VERSION,len(H_),hash(H_))   # V1.2.07 熱更新後一定重組（不靠記憶體位址）
        c=getattr(self,'_wph_c',None)
        if c and c[0]==k: return c[1]
        h=_PAGE_SLIM.sub(' ',self._web_page_html0(base)); self._wph_c=(k,h); return h

    def _web_page_html0(self, base):
        th=THEME
        themes=json.dumps({k:self._web_theme_vars(v) for k,v in THEMES.items()},ensure_ascii=False)
        css=(f"--bg:{th['bg']};--nav:{th['nav']};--panel:{th['panel']};--card:{th['card']};--line:{th['border']};--line2:{th['border_strong']};"
             f"--text:{th['text']};--strong:{th['text_strong']};--sub:{th['subtext']};--muted:{th['muted']};--hover:{th['hover']};"
             f"--tab:{th['tab_bg']};--tabon:{th['tab_active']};--tabline:{th['tab_active_border']};--head:{th['header_bg']};--headtext:{th['header_text']};"
             f"--chart:{th['chart_bg']};--grid:{th['chart_grid']};--vline:{th['viewer_line']};--track:{th['track']};--btn:{th['button']};--btnh:{th['button_hover']};"
             f"--hist:{th['hist_active_border']};--histbg:{th['hist_bg']};--gift:{th['gift_label']};--sel:{th['selection']};--alt:{th['alt_row']};"
             f"--cmt:{th['series_comments']};--like:{th['series_likes']};--join:{th['series_joins']};")
        nm=self.pc_role_name(); rc=self.pc_role()
        h_=_phone_html()
        if self._hlp_role() and self._hlp_nm()!='3060': h_=h_.replace('3060',self._hlp_nm())   # V1.5.47 幫手頁面上的字用這台自己的名字
        return (h_.replace('__BASE__',base).replace('/*__THEME__*/',css).replace('__MODE__',THEME_MODE.get('mode','dark'))
                .replace('__PCNAME__',nm).replace('__PCDIG__',(self.pc_digit()+'｜') if self.pc_digit() else '').replace('__PCROLE__',rc).replace('__APPVER__',APP_VERSION).replace('/*__THEMES__*/',f'const THEMES={themes};'))

    def _web_session(self, sid, chat_limit):
        if not sid: return {'id':0}
        s=self._web_db('SELECT username,started_at,ended_at,live_start_epoch,COALESCE(last_total_viewers,0),COALESCE(peak_viewers,0) FROM sessions WHERE id=?',(sid,))
        if not s: return {'id':0}
        u,st,en,lse,tv,peak=s[0]
        q=lambda sql,lim: [list(r) for r in self._web_db(sql,(sid,lim))][::-1]
        chat=q('SELECT ts,COALESCE(NULLIF(nickname,""),username),comment,username FROM comments WHERE session_id=? ORDER BY id DESC LIMIT ?',chat_limit)   # TK_V1.0.96 +帳號（長按跳觀眾）
        gifts=q('SELECT ts,COALESCE(NULLIF(nickname,""),username),gift_name,count,diamonds,COALESCE(gift_id,""),id,username FROM gifts WHERE session_id=? ORDER BY id DESC LIMIT ?',80)   # V0.6.46 +gift_id,rowid（送禮動畫）
        joins=q('SELECT ts,COALESCE(NULLIF(nickname,""),username),username FROM joins WHERE session_id=? ORDER BY id DESC LIMIT ?',40)
        try: songs=q('SELECT ts,COALESCE(NULLIF(nickname,""),username),song,username FROM songs WHERE session_id=? ORDER BY id DESC LIMIT ?',300)   # V1.1.01 點歌單回來
        except Exception: songs=[]
        top=[list(r) for r in self._web_db('SELECT COALESCE(NULLIF(MAX(nickname),""),username),SUM(diamonds),COUNT(*),username FROM gifts WHERE session_id=? GROUP BY username ORDER BY SUM(diamonds) DESC LIMIT 10',(sid,))]
        tot=self._web_db('SELECT COALESCE(SUM(diamonds),0),COUNT(*) FROM gifts WHERE session_id=?',(sid,)); ncom=self._web_db('SELECT COUNT(*) FROM comments WHERE session_id=?',(sid,))
        try: LK_=_side_module('likest').room(self,sid,time.time())               # V1.5.40 ❤ 按讚累積（每個人總共幾下、最近 5 分鐘幾下）；V1.6.60 照總數估
        except Exception: LK_={'likes':[],'like_room':0,'like_sum':0,'like_n':0,'like_pre':0}
        fmt=lambda ts: datetime.fromtimestamp(float(ts)).strftime('%H:%M:%S') if ts else ''
        try: start=float(lse) if lse else datetime.fromisoformat(str(st)).timestamp()
        except Exception: start=None
        try: end=datetime.fromisoformat(str(en)).timestamp() if en else None
        except Exception: end=None
        return {'id':sid,'u':u,'name':self.streamer_names.get(u,u),'start':datetime.fromtimestamp(start).strftime('%Y-%m-%d %H:%M') if start else '',
                'dur':fmt_elapsed((end or time.time())-start) if start else '','ended':bool(en),'viewers':tv,'peak':peak,
                'diamonds':tot[0][0] if tot else 0,'gift_n':tot[0][1] if tot else 0,'comments':ncom[0][0] if ncom else 0,**LK_,
                'chat':[[fmt(a),b,c,u_] for a,b,c,u_ in chat],'gifts':[[fmt(a),b,c,d,e,f,g,u_] for a,b,c,d,e,f,g,u_ in gifts],'joins':[[fmt(a),b,u_] for a,b,u_ in joins],'top':top,
                'songs':[[fmt(a),b,_song_hash(c),u_] for a,b,c,u_ in songs]}

    def _web_merge_scan(self, force):
        st = self._web_merge_state()
        if st['scanning']: return {'ok': True, 'scanning': True}
        if st['scan'] is not None and not force and time.time() - st['scan_t'] < 60: return dict(st['scan'], ok=True, scanning=False, t=st['scan_t'])
        st['scanning'] = True
        def run_():
            try:
                tol = float(self.cfg('history.merge_tol') or 60)
                busy = self._busy_session_ids()
                groups, skipped = find_session_merge_groups(DB_PATH, tol=tol, busy_ids=busy)
                out = []
                for g in groups[:300]:
                    ss = []
                    for x in g:
                        try: nv = len({str(p['path']) for p in self.video_parts_for(x['id'])})
                        except Exception: nv = 0
                        ss.append({'id': x['id'], 'start': x['started_at'], 'end': x['ended_at'], 'comments': x['comments'], 'gifts': x['gifts'], 'diamonds': x['diamonds'], 'videos': nv})
                    u = g[0]['username']
                    out.append({'ids': [x['id'] for x in g], 'user': u, 'name': self.streamer_names.get(u, u), 'live_epoch': g[0]['live_epoch'], 'sessions': ss})
                st['scan'] = {'groups': out, 'skipped': skipped, 'more': max(0, len(groups) - 300)}; st['scan_t'] = time.time()
            except Exception as ex: st['scan'] = {'groups': [], 'skipped': 0, 'error': str(ex)}; st['scan_t'] = time.time()
            finally: st['scanning'] = False
        threading.Thread(target=run_, name='TikLiveMergeScan', daemon=True).start()
        return {'ok': True, 'scanning': True}

    def _web_merge_run(self, d):
        st = self._web_merge_state()
        if st['run'] and st['run'].get('state') == 'running': return {'ok': False, 'message': '正在合併，請稍候'}
        chosen = [[int(i) for i in g] for g in (d.get('groups') or []) if isinstance(g, (list, tuple)) and len(g) >= 2][:500]
        if not chosen: return {'ok': False, 'message': '沒有勾選要合併的'}
        R = st['run'] = {'state': 'running', 'n': len(chosen), 'done': 0, 'fails': [], 'merged': [], 't0': time.time(), 'backup': ''}
        def run_():
            try:
                busy = self._busy_session_ids()
                try: R['backup'] = Path(backup_database(DB_PATH)).name
                except Exception as ex: R.update(state='error', message=f'備份資料庫失敗，沒有合併：{ex}'); return
                for ids in chosen:
                    if busy & set(ids): R['fails'].append([ids, '有直播中的場次']); continue
                    try:
                        t = merge_session_group(DB_PATH, ids)
                        if t: R['merged'].append([ids, t]); R['done'] += 1
                    except Exception as ex: R['fails'].append([ids, str(ex)[:200]])
                self.__dict__.pop('_sid_al_c', None); self.__dict__.pop('_vpf_c', None); self.__dict__.pop('_web_rf_cache', None)
                for ids, t in R['merged']:
                    try: self._lib_invalidate(); self._relabel_merged_audio(ids, t)
                    except Exception: pass
                try: self._last_live_cache = None; self._bg_refresh_last['sessions'] = 0
                except Exception: pass
                R['state'] = 'done'; R['t1'] = time.time(); st['scan'] = None
                self._wd_log(f"⧉ 合併重複場次（網頁）：合併 {R['done']} 組、沒合併 {len(R['fails'])} 組，備份 {R['backup']}")
            except Exception as ex: R.update(state='error', message=str(ex))
        threading.Thread(target=run_, name='TikLiveMergeRun', daemon=True).start()
        return {'ok': True, 'message': f'開始合併 {len(chosen)} 組（先備份資料庫）'}

    def _wel_boot(self):
        """開程式後：顯示歡迎畫面（可以關掉）、左下加「🧰 小工具」. 只是畫面，不碰錄影."""
        try: self._wel_side_btn()
        except Exception: pass
        try:
            off = str(self.ui_settings.value('wel_off', '') or '') in ('1', 'true', 'True')
        except Exception: off = False
        if not off and self.isVisible() and not self._hlp_role(): self._wel_show('wel')

    def _wel_side_btn(self):
        """左下「🤝 幫手電腦」下面加「🧰 小工具」（已經有就不加；熱更新後一分鐘內也會出現）."""
        if self.__dict__.get('_wel_btn'): return
        nb = getattr(self, 'net_btn', None); lay = nb.parentWidget().layout() if nb is not None and nb.parentWidget() else None
        if lay is None: return
        b = QPushButton('🧰 小工具'); b.setObjectName('net_btn'); b.setStyleSheet('QPushButton#net_btn{text-align:left;padding:4px 8px;}')
        b.setToolTip('幫手電腦、無邊界滑鼠、ComfyRemote、AI、幫 3060 更新…每個都寫怎麼用'); b.clicked.connect(lambda: self._wel_show('tools'))
        i = lay.indexOf(nb); lay.insertWidget(i + 2 if i >= 0 else lay.count(), b); self.__dict__['_wel_btn'] = b

    def _wel_show(self, page):
        """蓋在主畫面上的一層（不是新視窗）：歡迎（3 秒倒數進 TikLive）／小工具（卡片：狀態、怎麼用、按鈕）."""
        O = self.__dict__.get('_wel_o')
        if O is None:
            from PySide6.QtWidgets import QScrollArea, QStackedWidget
            w = QWidget(self); w.setObjectName('welO'); w.setAttribute(Qt.WA_StyledBackground, True)
            w.setStyleSheet('QWidget#welO{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #070b12,stop:0.55 #0f1a2b,stop:1 #1a1430)}'
                            'QLabel{color:#dfe9f5;background:transparent}QCheckBox{color:#7f93ab;background:transparent}'
                            'QPushButton.wb{background:rgba(20,28,40,0.75);border:1px solid rgba(120,160,210,0.35);border-radius:12px;color:#dfe9f5;padding:6px 14px;font-size:13px}'
                            'QPushButton.wb:hover{border-color:#4dc9ff;color:#fff}')
            st = QStackedWidget(w); st.setStyleSheet('background:transparent'); lo = QVBoxLayout(w); lo.setContentsMargins(0, 0, 0, 0); lo.addWidget(st)
            # 歡迎
            p1 = QWidget(); v = QVBoxLayout(p1); v.setContentsMargins(40, 30, 40, 24); v.addStretch(4)
            t = QLabel(f'<div style="font-size:44px;font-weight:800;letter-spacing:3px;color:#f2f6fb">TikLive</div>'
                       f'<div style="font-size:15px;letter-spacing:4px;color:#8ea4bf">直播監控・錄影・精華　·　V{APP_VERSION}　·　{self.pc_role_name()}</div>')
            t.setAlignment(Qt.AlignCenter); v.addWidget(t); v.addSpacing(30)
            row = QHBoxLayout(); row.addStretch(1); BB = []
            for key, txt, col in (('go', '📺  TikLive\n直播、錄影、精華', '#4dc9ff'), ('tools', '🧰  小工具\n幫手電腦・無邊界滑鼠・ComfyRemote・AI…', '#45d483')):
                b = QPushButton(txt); b.setCursor(Qt.PointingHandCursor); b.setMinimumSize(280, 110)
                b.setStyleSheet(f'QPushButton{{background:rgba(20,28,40,0.78);border:1px solid rgba(120,160,210,0.30);border-top:4px solid {col};border-radius:18px;font-size:16px;color:#dfe9f5;padding:12px}}'
                                f'QPushButton:hover{{background:rgba(40,60,90,0.9);border-color:{col};color:#fff}}')
                row.addWidget(b); row.addSpacing(18); BB.append(b)
            row.addStretch(1); v.addLayout(row); v.addSpacing(16)
            cd = QLabel(''); cd.setAlignment(Qt.AlignCenter); cd.setStyleSheet('font-size:14px;color:#8ea4bf'); v.addWidget(cd)
            v.addStretch(5)
            ck = QCheckBox('下次開程式不要顯示這個畫面（左下「🧰 小工具」隨時找得到）'); r2 = QHBoxLayout(); r2.addStretch(1); r2.addWidget(ck); r2.addStretch(1); v.addLayout(r2)
            ck.toggled.connect(lambda on: self.ui_settings.setValue('wel_off', '1' if on else ''))
            st.addWidget(p1)
            # 小工具
            p2 = QWidget(); v2 = QVBoxLayout(p2); v2.setContentsMargins(24, 18, 24, 14)
            hd = QHBoxLayout(); hl = QLabel('<span style="font-size:24px;font-weight:800">🧰 小工具</span>　<span style="color:#8ea4bf">跟直播不太相關、兩台電腦共用的東西都在這裡；每張卡片寫了怎麼用</span>'); hl.setWordWrap(True)
            hd.addWidget(hl, 1); bx = QPushButton('📺 進入 TikLive'); bx.setProperty('class', 'wb'); bx.setCursor(Qt.PointingHandCursor); hd.addWidget(bx); v2.addLayout(hd); v2.addSpacing(8)
            sa = QScrollArea(); sa.setWidgetResizable(True); sa.setFrameShape(QFrame.NoFrame); sa.setStyleSheet('QScrollArea{background:transparent}QScrollArea>QWidget>QWidget{background:transparent}')
            gw = QWidget(); g = QGridLayout(gw); g.setSpacing(12); g.setContentsMargins(0, 0, 6, 0); SL = {}; HW = {}
            for k_, (key, ic, nm, col, how) in enumerate(self.WEL_TOOLS):
                f = QFrame(); f.setObjectName('welC'); f.setStyleSheet(f'QFrame#welC{{background:rgba(20,28,40,0.78);border:1px solid rgba(120,160,210,0.28);border-left:4px solid {col};border-radius:14px}}')
                fv = QVBoxLayout(f); fv.setContentsMargins(14, 10, 14, 12); fv.setSpacing(6)
                a = QLabel(f'<span style="font-size:16px;font-weight:700">{ic} {nm}</span>'); fv.addWidget(a)
                s = QLabel('讀取中…'); s.setWordWrap(True); s.setStyleSheet('color:#a7f3d0;font-size:12.5px'); fv.addWidget(s); SL[key] = s
                h = QLabel(how); h.setWordWrap(True); h.setStyleSheet('color:#9fb3c8;font-size:12.5px'); fv.addWidget(h); HW[key] = h
                br = QHBoxLayout(); br.setSpacing(8)
                for lab, act in self._wel_acts(key):
                    b = QPushButton(lab); b.setProperty('class', 'wb'); b.setCursor(Qt.PointingHandCursor); b.clicked.connect(lambda _c=False, act=act, key=key: self._wel_do(key, act)); br.addWidget(b)
                br.addStretch(1); fv.addLayout(br); fv.addStretch(1)
                g.addWidget(f, k_ // 2, k_ % 2)
            sa.setWidget(gw); v2.addWidget(sa, 1)
            ft = QLabel('左下「🧰 小工具」隨時回來這裡　·　Esc 關掉'); ft.setAlignment(Qt.AlignCenter); ft.setStyleSheet('color:#4f6178;font-size:11px'); v2.addWidget(ft)
            st.addWidget(p2)
            tm = QTimer(w); O = {'w': w, 'st': st, 'cd': cd, 'n': 3, 'cnt': False, 'tm': tm, 'sl': SL, 'hw': HW, 'ck': ck}
            def tick():
                w.setGeometry(self.rect()); w.raise_()
                if O['cnt']:
                    O['n'] -= 1
                    if O['n'] <= 0: self._wel_close(); return
                    cd.setText(f'{O["n"]} 秒後自動進入 TikLive')
            tm.timeout.connect(tick); tm.start(1000)
            BB[0].clicked.connect(self._wel_close); bx.clicked.connect(self._wel_close)
            BB[1].clicked.connect(lambda: self._wel_show('tools'))
            from PySide6.QtGui import QShortcut, QKeySequence
            QShortcut(QKeySequence(Qt.Key_Escape), w, activated=self._wel_close)
            self.__dict__['_wel_o'] = O
            try: ck.setChecked(str(self.ui_settings.value('wel_off', '') or '') in ('1', 'true', 'True'))
            except Exception: pass
        O['w'].setGeometry(self.rect()); O['w'].show(); O['w'].raise_()
        if page == 'tools':
            O['cnt'] = False; O['st'].setCurrentIndex(1); self._wel_refresh()
        else:
            O['n'] = 3; O['cnt'] = True; O['cd'].setText('3 秒後自動進入 TikLive'); O['st'].setCurrentIndex(0)

    def _wel_acts(self, key):
        return {'hlp': [('⏰ 喚醒 3060', 'wake'), ('⚙ 設定', 'hlpset'), ('🌐 完整設定（網頁）', 'hlpweb')],
                'kvm': [('⚙ 設定（網頁）', 'hlpweb')],
                'cr': [('▶ 打開 ComfyRemote', 'cr')],
                'ai': [('🎬 打開精彩頁（網頁）', 'jhweb')],
                'rcu': [('🔍 檢查', 'rcuchk'), ('⬆ 套用更新', 'rcuupd')],
                'yt': [],
                'web': [('🌐 在這台打開', 'web')],
                'cu': []}.get(key, [])

    def _wel_do(self, key, act):
        from PySide6.QtGui import QDesktopServices
        def web(h=''):
            try: QDesktopServices.openUrl(QUrl(self.phone_url() + h))
            except Exception as ex: self._wel_say(key, f'打不開瀏覽器：{ex}', True)
        if act == 'hlpset': self._hlp_qt_open(); return
        if act == 'hlpweb': web('#tool/hlp'); return
        if act == 'jhweb': web('#fxh'); return
        if act == 'web': web(); return
        F = {'wake': lambda: self._hlp_wake(), 'cr': lambda: self._hlp_launch('ComfyRemote'),
             'rcuchk': lambda: self._hlp_rcu('check'), 'rcuupd': lambda: self._hlp_rcu('update')}.get(act)
        if not F: return
        if act == 'rcuupd' and QMessageBox.question(self, '☁ 幫 3060 更新', '叫 3060 現在套用新版？（3060 在做的工作會先停一下）') != QMessageBox.Yes: return
        self._wel_say(key, '⏳ 處理中…')
        self._bg_then(F, lambda r: self._wel_say(key, (str(r) if isinstance(r, Exception) else str((r or {}).get('message') or ('好了' if (r or {}).get('ok') else '沒有成功'))),
                                                 isinstance(r, Exception) or not (r or {}).get('ok')))

    def _wel_refresh(self):
        """各小工具現在的狀態（背景查：會連 3060、讀小檔）."""
        get = self._wel_stat
        def show(R):
            if isinstance(R, Exception) or not self.__dict__.get('_wel_o'): return
            for k_, v_ in R.items():
                if k_ == '_kvm_how':
                    h_ = dict((t[0], t[4]) for t in self.WEL_TOOLS)['kvm']
                    try: self._wel_o['hw']['kvm'].setText(h_.format(hk=v_[0], idle=v_[2]))
                    except Exception: pass
                    continue
                self._wel_say(k_, v_[0], v_[1])
        self._bg_then(get, show)

    def _wel_pub(self):
        """V1.4.51 網頁／手機的「🧰 小工具」：卡片內容＋現在狀態（背景執行緒呼叫）."""
        R = self._wel_stat(); out = []
        for key, ic, nm, col, how in self.WEL_TOOLS:
            if key == 'kvm':
                v_ = R.get('_kvm_how') or ('1', '', '')
                how = how.format(hk=v_[0], idle=v_[2])
            st, er = R.get(key) or ('', False)
            out.append({'k': key, 'ic': ic, 'nm': nm, 'col': col, 'how': how, 'st': st, 'err': bool(er), 'acts': [[l, a] for l, a in self._wel_acts(key)]})
        return {'ok': True, 'tools': out}

    def _wel_stat(self):
        if True:
            R = {}; base = bool(self._hlp_base()); hp = self._hlp_role()
            I = self._hlp_ping() if base else None
            try: k = self._kvm_pub()
            except Exception: k = {}
            try: c = self._kvm_cfg()
            except Exception: c = {}
            if hp: R['hlp'] = (f'這台就是幫手（{self._hlp_nm()}）。', False)
            elif not base: R['hlp'] = ('還沒設定幫手電腦：按「⚙ 設定」。', True)
            elif I: R['hlp'] = (f"✔ 3060 醒著（V{I.get('ver') or '?'}）" + (f"，效能上限 {I.get('cap_eff')}%" if I.get('cap_eff') else ''), False)
            else: R['hlp'] = ('3060 沒回應（睡著或關機）：要它幫忙時按「⏰ 喚醒 3060」。', True)
            R['kvm'] = (('✔ 已接上 ' + str(k.get('peer') or '')) if k.get('conn') else ('⚠ ' + (k.get('err') or k.get('why') or ('等對方連線' if k.get('alive') else '沒在跑'))), not k.get('conn'))
            hk = {0x31: '1', 0x32: '2', 0x33: '3', 0xC0: '`'}.get(int(c.get('hk') or 0x31), '1'); il = int(c.get('idle', 180) or 0)
            R['_kvm_how'] = (hk, '', (f'{il // 60} 分鐘沒動自動回到這台。' if il >= 60 else f'{il} 秒沒動自動回到這台。') if il > 0 else '不會自動回來。')
            if hp: R['cr'] = ('這台（3060）上的 ComfyRemote 被關掉時，1060 那邊按一下就會打開。', False)
            else: R['cr'] = (('3060 醒著，可以叫它打開。' if I else '3060 沒回應：先喚醒 3060。'), not I)
            ai = (I or {}).get('ai') or {}
            if hp:
                try: ai = self._ai_pub()
                except Exception: ai = {}
            if ai.get('inst') in ('run', 'err') and ai.get('msg'): R['ai'] = (('⏳ ' if ai.get('inst') == 'run' else '⚠ ') + str(ai.get('msg')) + (f"（{ai.get('pct')}%）" if ai.get('inst') == 'run' and ai.get('pct') else ''), ai.get('inst') == 'err')
            else: R['ai'] = ((f"✔ AI 元件 V{ai.get('ver')}（{'顯示卡' if str(ai.get('dev') or '').upper() not in ('', 'CPU') else 'CPU'}）" if ai.get('ver') else ('AI 元件還沒裝好' if (I or hp) else '3060 沒回應，看不到 AI 元件')), not ai.get('ver'))
            if hp: R['rcu'] = ('這台就是 3060：用 TikLive 自己的「☁ 更新」。', False)
            else: R['rcu'] = ((f"3060 是 V{I.get('ver')}、這台是 V{APP_VERSION}" if I else '3060 沒回應：先喚醒 3060。'), not I)
            try: y, dn = self._ytdlp_paths(); R['yt'] = (('✔ 裝好了' if (y and dn) else '還沒裝'), not (y and dn))
            except Exception: R['yt'] = ('看不到', True)
            R['web'] = (('✔ 網頁版開著（有密碼）' if self._web_pw_set() else '✔ 網頁版開著') if self.cfg('phone.enabled') else '網頁版關著（設定 → 手機遙控）', not self.cfg('phone.enabled'))
            R['cu'] = ('準備中', True)
            return R
