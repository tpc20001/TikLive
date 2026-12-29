exec(open('/home/claude/hx2/load.py').read())
M = object.__new__(app.MainWindow)
P = [(t, 0.05, 0.8, 0.2) for t in range(0, 100, 5)] + [(t, 0.7, 0.2, 0.9) for t in range(100, 300, 5)] + [(300, 0.1, 0.3, 0.8)] + [(t, 0.6, 0.2, 0.9) for t in range(305, 330, 5)] + [(t, 0.05, 0.9, 0.1) for t in range(330, 400, 5)]
print(M._jh_sing_segs(P))
LY = "讓我掉下眼淚的 不止昨夜的酒\n讓我依依不捨的 不止你的溫柔\n餘下的路還要走多久 你攥著我的手\n讓我感到為難的 是掙扎的自由"
M._jh_sing_lookup = lambda q: [('成都', '趙雷', LY)]
sub = [[110,115,'讓我掉下眼淚的不止昨夜的酒'],[118,124,'讓我依依不捨的不止你的溫柔'],[126,131,'餘下的路還要走多久'],[133,140,'讓我感到為難的是掙扎的自由']]
print(M._jh_sing_name(sub, 100, 340)); print(M._jh_sing_name(sub[:1], 100, 340))
