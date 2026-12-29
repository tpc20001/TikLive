exec(open('/home/claude/hx2/load.py').read())
import json
W = object.__new__(app.MainWindow)
P = W._pf_num
print('num', [P(x) for x in ('172', '一百七十二', '一七二', '一百七', '二十五', '兩百', '十八')])
V = W._pf_val
print('val', V('star', '我是巨蟹座的'), V('bday', '我生日是十月十號'), V('bday', '10/10'), V('age', '我今年二十五歲'), V('height', '我身高一百六十二'), V('height', '172公分'), V('height', '一米六五'),
      V('weight', '我四十八公斤'), V('blood', '我是O型'), V('mbti', '我是INFP啦'), V('home', '我住在台中'), V('love', '我現在單身'), V('pet', '我養了一隻柯基'), V('like', '我最喜歡吃火鍋'))
subs = [[100, 104, '我是巨蟹座的'], [110, 113, '你們什麼星座'], [300, 303, '一百六十二啦'], [500, 504, '你們生日幾號'], [900, 903, '我住在台中'], [1200, 1203, '謝謝大家']]
cms = [(112, '阿明', '我天蠍座'), (290, '小華', '主播妳身高多少'), (510, '大哥', '10/10'), (515, '阿明', '我3月5號'), (700, '小美', '我172公分')]
W._stt_sub = lambda sid, v='': {'segs': subs}
W._web_db = lambda sql, a=(): [(x[0], x[1], x[2], x[1]) for x in cms]
R = W._pf_session(1, 'x')
for r in R: print(r[0], r[1], r[2], r[3], r[4].get('who', ''))
