exec(open('/home/claude/hx2/load.py').read())
M = object.__new__(app.MainWindow)
M._rv_grades = lambda: {'a': {'g': 'S'}, 'b': {'g': 'B'}, 'c': {'g': 'X'}, 'd': {'g': ''}}
M.engines = {'a': 1, 'b': 1, 'e': 1, 'd': 1}
print(M._jh_grades())
