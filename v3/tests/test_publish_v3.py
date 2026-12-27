"""خطة يوتيوب (ARCHITECTURE §16) على rolling_reels من غير أي اتصال: python3 v3/tests/test_publish_v3.py"""
import datetime as dt, os, pathlib, sys, tempfile, types
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT / 'ci')]
os.environ['ATHAR_VAULT_KEY'] = 'x'
import publish as P  # noqa: E402
META = types.ModuleType('meta'); META.linked_kinds = lambda: {'facebook'}; META.fb_reel = lambda *a, **k: 'https://fb/x'; sys.modules['meta'] = META
P.linked = lambda: {'youtube': True, 'drive': False}; P.cover_of = lambda i: 'c.jpg'; P.save = lambda st: None; P.part_of = lambda i: None
P.cap_of = lambda i, ep: ''; P._long_hold = lambda *a: 0; P.yt_quota_left = lambda st: 6; P.QA_BLOCKED.clear()
up = []
P.yt_upload = lambda i, st, report, L, when=None: up.append(i['id'])
D = pathlib.Path(tempfile.mkdtemp())


def fetch(tag, names, dest):
    for n in names:
        (dest / n).write_text('{}')
    return [dest / n for n in names]


P.fetch = fetch


def item(k, v3=False, score=None):
    return {'id': k, 'tag': 't', 'day': k[2:12], 'assets': [f'{k}.mp4', f'{k}.json'], 'dir': D, 'v3': v3, 'score': score}


items = [item(f'R-2026-12-2{n}-1') for n in range(5, 9)] + [item('R-2026-12-28-4', True, 9.0), item('R-2026-12-28-5', True, 9.6)]


def run(day, st):
    up.clear(); st = {'youtube': {}, 'facebook': {}, **st}; rep = []
    P.rolling_reels(items, st, rep, now=dt.datetime.fromisoformat(day + 'T12:00+03:00'))
    return list(up), list(st['facebook']), rep


assert run('2026-12-29', {})[0] == ['R-2026-12-25-1']                    # قبل 30/12: الدور القديم، وv3 مستني
assert run('2026-12-30', {})[:2] == (['R-2026-12-28-5'], ['R-2026-12-25-1'])  # يوتيوب الأحسن، وفيسبوك بالدور
one = {'youtube': {'R-2026-12-28-5': {'at': '2026-12-30T06:00+03:00'}}}
assert run('2026-12-30', one)[0] == []                                    # واحد بس في اليوم
assert run('2026-12-31', one)[0] == ['R-2026-12-28-4']
two = {'youtube': {k: {'at': '2026-12-30T06:00+03:00'} for k in ('R-2026-12-28-5', 'R-2026-12-28-4')}}
assert run('2026-12-31', two)[0] == []                                    # مفيش 8.5 = مفيش نشر
fb = lambda *at: {'facebook': {f'R-2026-12-2{5 + n}-1': {'at': t + '+03:00'} for n, t in enumerate(at)}}
assert len(run('2026-12-29', fb('2026-12-29T09:00'))[1]) == 2                       # قبل 30/12: 5 في اليوم زي ما هي
assert len(run('2026-12-30', fb('2026-12-30T01:00'))[1]) == 2                       # التاني بعد 9 ساعات
assert len(run('2026-12-30', fb('2026-12-30T06:00'))[1]) == 1
assert len(run('2026-12-30', fb('2026-12-30T00:10', '2026-12-30T00:40'))[1]) == 2   # الحد 2
assert P.limits('facebook', dt.datetime.fromisoformat('2027-01-21T23:00+03:00'))[0] == 2
assert P.limits('facebook', dt.datetime.fromisoformat('2027-01-22T00:10+03:00'))[0] == 5
P.YT_ONE_A_DAY = []
assert run('2026-12-30', {})[0] == ['R-2026-12-25-1']                    # سطر واحد يرجّع القديم
print('ok')
