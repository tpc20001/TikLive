import sys, os
a = sys.argv; f = a[a.index('-f') + 1]; of = a[a.index('-of') + 1]
print('progress = 50%', flush=True)
open(of + '.srt', 'w', encoding='utf-8').write('1\n00:00:01,000 --> 00:00:03,000\n大家好我是巨蟹座\n\n')
print('progress = 100%', flush=True)
