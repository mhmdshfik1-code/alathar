"""سحب قسم «صحيح تاريخ الطبري» (السيرة + الخلفاء الراشدين لحد قبل سنة 35) من كتاب البرزنجي."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from hcommon import fetch, BARZANJI
RANGES = [(397, 797), (798, 1107)]   # السيرة، أبو بكر/عمر/عثمان لحد قبل «سنة خمس وثلاثين» (ص 1108)
n = 0
for a, b in RANGES:
    for pid in range(a, b + 1):
        fetch(BARZANJI, pid); n += 1
        if n % 100 == 0: print(n, flush=True)
print('done', n)
