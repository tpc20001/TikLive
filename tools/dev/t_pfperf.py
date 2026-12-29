exec(open('/home/claude/hx2/load.py').read())
import random, time
W = object.__new__(app.MainWindow); random.seed(1)
subs = [[i * 3.0, i * 3 + 2.5, random.choice(['今天好累喔', '謝謝哥哥的禮物', '你們今天吃什麼', '我是巨蟹座的', '你們幾歲', '哈哈哈哈好好笑'])] for i in range(4000)]
cms = [(i * 0.4, f'u{i % 300}', random.choice(['哈哈', '主播幾歲', '我172', '10/10', '好漂亮', '妳住哪'])) for i in range(30000)]
W._stt_sub = lambda sid, v='': {'segs': subs}; W._web_db = lambda sql, a=(): [(x[0], x[1], x[2], x[1]) for x in cms]
t = time.time(); R = W._pf_session(1, 'x'); print('secs', round(time.time() - t, 2), 'facts', len(R))
