exec(open('/home/claude/hx2/load.py').read())
M = object.__new__(app.MainWindow)
M._sing_mo = {5: [(t, 0.03) for t in range(100, 130)] + [(t, 0.03 + (t % 3) * 0.05) for t in range(200, 230)]}
print(M._jh_sing_bg(5, 100, 140), M._jh_sing_bg(5, 200, 240), M._jh_sing_bg(5, 300, 340))
