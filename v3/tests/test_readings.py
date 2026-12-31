"""قرايات 1/24/72 ساعة: كل قراية في نافذتها مرة واحدة، والناقص يفضل ناقص."""
import datetime as dt, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'analyst')); import readings as R
N = dt.datetime(2027, 1, 1, 12, tzinfo=dt.timezone.utc)
at = lambda h: (N - dt.timedelta(hours=h)).isoformat()
x = lambda h: {'url': 'https://youtu.be/a', 'at': at(h)}
pub = {'youtube': {'R-a': x(1), 'R-b': x(24), 'R-c': x(73), 'R-d': x(10), 'R-e': x(.2), 'L-f': x(1), 'R-g': x(-3)}, 'facebook': {'R-a': x(1.2)}}
assert {(p, c, m) for p, c, _, _, m in R.due(pub, {}, N)} == {('youtube', 'R-a', '1h'), ('youtube', 'R-b', '24h'), ('youtube', 'R-c', '72h'), ('facebook', 'R-a', '1h')}
assert not [1 for p, c, *_ in R.due(pub, {'youtube': {'R-a': {'1h': {}}}}, N) if (p, c) == ('youtube', 'R-a')]
assert 47 < R.wait_minutes(pub, {}, N) < 49 and R.wait_minutes({'youtube': {'R-d': x(10)}}, {}, N) == 0
rows = R.table({'youtube': {'R-d': x(10)}}, {}, {}, {}, N)
assert rows[0]['1h'] is None and 'مش متاح' in R.report(rows)
print('القرايات: ok')
