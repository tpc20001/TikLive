exec(open('/home/claude/hx2/load.py').read())
M = object.__new__(app.MainWindow)
LY = "讓我掉下眼淚的 不止昨夜的酒\n讓我依依不捨的 不止你的溫柔\n餘下的路還要走多久 你攥著我的手\n讓我感到為難的 是掙扎的自由\n分別總是在九月 回憶是思念的愁"
M._jh_sing_lookup = lambda q: [('成都', '趙雷', LY)] if '眼淚' in q or '溫柔' in q or '自由' in q else []
sub = [[0,3,'大家好今天心情不錯'],[4,8,'等一下唱歌給大家聽']]
t = 20
for line in ['讓我掉下眼淚的不止昨夜的酒','讓我依依不捨的不止你的溫柔','餘下的路還要走多久','你攥著我的手','讓我感到為難的是掙扎的自由','分別總是在九月','回憶是思念的愁']:
    sub.append([t, t+6, line]); t += 8
sub += [[200,203,'謝謝大哥的禮物'],[205,208,'好我們繼續聊天']]
print(M._jh_sing_find(sub))
