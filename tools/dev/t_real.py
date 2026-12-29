exec(open('/home/claude/hx2/load.py').read())
import csv
R=list(csv.reader(open('/tmp/claude-0/csv/a.csv',encoding='utf-8-sig')))[1:]
P=[(float(r[0]),float(r[2]),float(r[3]),float(r[4])) for r in R]
S=app.MainWindow._jh_sing_segs(P); print(len(S), [(int(a//60),round((b-a)/60,1)) for a,b,_ in S])
