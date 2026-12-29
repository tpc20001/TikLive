exec(open('/home/claude/hx2/load.py').read())
import random, time
random.seed(1)
W = object.__new__(app.MainWindow)
words = ['謝謝哥哥', '我今天好累', '你們好', '主播好美', '主播幾歲', '我是巨蟹座的', '來PK', '哈哈哈', '主播多高', '妳住哪', '我172', '10/10', '你們猜猜我幾歲', '答對了', '我一百六十二啦', '我生日快到了']
subs = sorted([[t, t + 3, random.choice(words) + random.choice(['', '喔', '啦', '你們知道嗎'])] for t in random.sample(range(0, 4 * 3600), 3000)])
cms = sorted([(random.uniform(0, 4 * 3600), 'u%d' % random.randint(1, 800), random.choice(words)) for _ in range(30000)])
W._stt_sub = lambda sid, v='': {'segs': subs}
W._web_db = lambda sql, a=(): [(x[0], x[1], x[2], x[1]) for x in cms] if 'comments' in sql else []
t0 = time.time(); R = W._pf_session(1, 'x'); print('secs', round(time.time() - t0, 2), 'facts', len(R))
