import subprocess,os,json,time,sys
T='/home/claude/aicomp/tlm_ai'; src=sys.argv[1]; w=sys.argv[2] if len(sys.argv)>2 else '4-20,25-35'
import shutil; shutil.copy('/home/claude/tiklive/tools/ai/tlm_ai.py',T+'/tlm_ai.py')
F='/usr/local/bin/ffmpeg'
args=['scan','--ff',F,'--src',src,'--cpu','--win',w,'--auto-win','--prog','/tmp/pg.json']
t=time.time(); subprocess.run([sys.executable,T+'/tlm_ai.py']+args+['--out','/tmp/o1.json'],check=True); a=time.time()-t
e=dict(os.environ,TLM_AI_HOME=T,TLM_AI_ARGS=json.dumps(args+['--out','/tmp/o2.json'])); t=time.time()
r=subprocess.run([sys.executable,'/home/claude/tiklive/tools/sing/tlm_sing.py','test','/home/claude/tiklive/app/aicore.py'],env=e,capture_output=True,text=True); b=time.time()-t
print('舊',round(a,1),'新',round(b,1),r.returncode,r.stderr[-300:])
x,y=json.load(open('/tmp/o1.json')),json.load(open('/tmp/o2.json'))
for d in(x,y): d.pop('secs'); d.pop('fast',None)
print('一樣' if x==y else '不一樣',[k for k in x if x.get(k)!=y.get(k)]); print(len(x['kf']['t']),x['kf']['np'][:8],x['aw'],[len(d['t']) for d in x['dn']],x['dn'][0]['mv'][:6] if x['dn'] else '')
