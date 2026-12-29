exec(open('/home/claude/hx2/load.py').read())
M = object.__new__(app.MainWindow)
LY="我曾经跨过山和大海\n也穿过人山人海\n我曾经拥有着的一切\n转眼都飘散如烟\n我曾经失落失望失掉所有方向"
M._jh_sing_lookup=lambda q: []
M._jh_sing_ne=lambda q: [('平凡之路','朴树',LY),('別的歌','某人','今天天氣很好我們去公園')]
sub=[(0,3,'我曾經跨過山和大海'),(3,6,'也穿過人山人海'),(6,9,'我曾經擁有的一切'),(9,12,'轉眼都飄散如雲'),(12,15,'謝謝大哥的禮物'),(15,18,'我曾經失落失望')]
print(M._jh_sing_name(sub,0,20))
sub2=[(0,3,'謝謝大哥'),(3,6,'今天好累喔大家'),(6,9,'我曾經跨過山')]
print(M._jh_sing_name(sub2,0,20))
