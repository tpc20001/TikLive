import json,tempfile,os
exec(open('/home/claude/hx2/load.py').read())
W=object.__new__(app.MainWindow); d=tempfile.mkdtemp(); f=os.path.join(d,'a.mp4'); open(f,'wb').write(b'x'*10)
J=os.path.join(d,'s.json'); json.dump({'top':[{'p':f,'s':10}],'dirs':{}},open(J,'w'))
W._sysf_path=lambda d_:app.Path(J)
print(W._sysf_play_path('R:',f), W._sysf_play_path('R:',os.path.join(d,'b.mp4')), W._sysf_play_path('R:','/etc/passwd'), W._sysf_play_path('R:',J))
