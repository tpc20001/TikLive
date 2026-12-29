import json
exec(open('/home/claude/hx2/load.py').read())
W=object.__new__(app.MainWindow); DB={}
W._yt_json=lambda n,d: json.loads(json.dumps(DB[n])) if n in DB else d
W._yt_save=lambda n,b: DB.__setitem__(n,json.loads(json.dumps(b)))
print(len(W._yt_songs()['L']))
print(W._yt_songs_set({'op':'add','text':'A song｜X\nwe no speak americano｜yolanda be cool, dcup\n\nB｜Y｜note'}))
print(W._yt_songs_set({'op':'tw','id':2,'v':'y'}), W._yt_songs_set({'op':'del','id':3}), [ (x['id'],x['t'],x['tw']) for x in W._yt_songs()['L']])
