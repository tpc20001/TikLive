exec(open('/home/claude/hx2/load.py').read())
import json
M = object.__new__(app.MainWindow)
M._sc_status = lambda: {'3060': {'name':'SortCut','pc':'3060','jobs':[{'app':'SortCut','what':'轉 480p','left':12,'pct':40,'x':6.5,'from':'3060','to':'4080'}],'queue':{'todo':30,'ready480':4},'sys':{'cpu':40,'ram':50,'gpu':60}},
 '4080': {'name':'SortCut','pc':'4080','ver':'V0.7.94','msg':'ok','jobs':[{'what':'AI 分析','left':5,'pct':20,'x':13,'from':'3060','to':'3060'}],'queue':{'todo':7},'sys':{'cpu':30,'ram':40,'gpu':90},'shared':{'total':90}}}
M.sysmon=None; M.engines={}; M.engine_status={}; M._jh_S=lambda: {}; M._jh_cands=lambda: []; M._hlp_ai_cands=lambda l: []
M._hlp_base=lambda: 'x'; M._hlp_ping=lambda: {'jobs':[], 'use':{'cpu_all':10}, 'cap_eff':[80,''], 'ai':{'ver':'1.0.5'}}
r = M._kit_grid(); print(json.dumps([(c['pc'], c.get('off'), [x['t'] for x in c['run']], [x['t'] for x in c['q']]) for c in r['cols']], ensure_ascii=False))
