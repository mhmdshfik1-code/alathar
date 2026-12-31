#!/usr/bin/env python3
"""مقارنة A/B بين v1 وv2 من لقطات القياس (v2/measure/snapshots/*.json). كل رقم محسوب، واللي مش متاح = «مش متاح».
الريل v2 = أي id بيبدأ بـ V2-. المقارنة على نفس فترة النشر بس (ريلز v1 اللي اتنشرت في نفس أيام v2).
قاعدة القرار (مكتوبة قبل التجربة):
  v2 «كسب بفرق واضح» لو: (1) عدد ريلز v2 ≥ 10 على المنصة، و(2) وسيط مشاهدات 72 ساعة لـ v2 ≥ 1.5 × وسيط v1،
  و(3) الحد الأدنى لفترة ثقة 90٪ (bootstrap) لنسبة الوسيطين > 1.0، و(4) مفيش مؤشر احتفاظ/حفظ متاح أسوأ بأكتر من 10٪.
  غير كده: «مفيش فرق واضح» أو «خسر». الاستبدال نفسه محتاج كارت من محمد.
الاستخدام: python3 v2/ab/ab_compare.py [--start 2026-12-16] [--md out.md]"""
import json, glob, sys, pathlib, random, statistics as S, datetime as dt
ROOT = pathlib.Path(__file__).resolve().parents[2]
a = sys.argv[1:]; start = a[a.index('--start') + 1] if '--start' in a else '2026-12-16'
end = a[a.index('--end') + 1] if '--end' in a else '9999-12-31'
snaps = []
for f in sorted(glob.glob(str(ROOT / 'v2/measure/snapshots/*.json'))):
    d = json.loads(pathlib.Path(f).read_text()); snaps.append((dt.datetime.fromisoformat(d['taken_utc'].replace('Z', '+00:00')), d))


def series(plat):
    """views عبر الزمن لكل بوست: {id: [(age_h, views, pub)]}"""
    out = {}
    for t, d in snaps:
        if plat == 'youtube':
            for k, x in d.get('youtube', {}).items():
                if x.get('published'):
                    pub = dt.datetime.fromisoformat(x['published'].replace('Z', '+00:00'))
                    out.setdefault(k, []).append(((t - pub).total_seconds() / 3600, x.get('views'), pub, x))
        else:
            for k, x in d.get('facebook', {}).items():
                if x.get('kind') == 'reel' and x.get('at'):
                    pub = dt.datetime.fromisoformat(x['at'])
                    out.setdefault(k, []).append(((t - pub).total_seconds() / 3600, int(x['views']) if x.get('views') is not None else None, pub, x))
    return out


def at_age(pts, h):
    """المشاهدات عند عمر h ساعة: استيفاء خطي بين أقرب لقطتين (لو الفرق ≤ 18 ساعة)، وإلا None."""
    pts = sorted(p for p in pts if p[1] is not None)
    for (a1, v1, *_), (a2, v2, *_) in zip(pts, pts[1:]):
        if a1 <= h <= a2 and a2 - a1 <= 18:
            return v1 + (v2 - v1) * (h - a1) / (a2 - a1) if a2 > a1 else v1
    near = [p for p in pts if abs(p[0] - h) <= 3]
    return near[0][1] if near else None


def boot_ratio(x, y, n=4000, seed=7):
    r = random.Random(seed); out = []
    for _ in range(n):
        bx = [r.choice(x) for _ in x]; by = [r.choice(y) for _ in y]
        my = S.median(by); out.append(S.median(bx) / my if my else float('inf'))
    out.sort(); return out[int(.05 * n)], out[int(.95 * n)]


rows = []; md = [f'# A/B v1 × v2 — من {start} لـ {end}', '', f'لقطات القياس: {len(snaps)}', '']
for plat in ('youtube', 'facebook'):
    s = series(plat); v1, v2 = {}, {}
    for k, pts in s.items():
        pub = pts[0][2]
        if pub.date().isoformat() < start or pub.date().isoformat() > end: continue
        (v2 if k.startswith('V2-') else v1)[k] = pts
    res = {}
    for h in (24, 72):
        x = [at_age(p, h) for p in v2.values()]; y = [at_age(p, h) for p in v1.values()]
        x = [v for v in x if v is not None]; y = [v for v in y if v is not None]
        res[h] = (x, y)
    x72, y72 = res[72]
    line = {'plat': plat, 'n_v2': len(v2), 'n_v1': len(v1)}
    for h in (24, 72):
        x, y = res[h]
        line[f'med{h}_v2'] = round(S.median(x), 1) if x else None
        line[f'med{h}_v1'] = round(S.median(y), 1) if y else None
    if len(x72) >= 3 and len(y72) >= 3 and S.median(y72) > 0:
        lo, hi = boot_ratio(x72, y72); line['ratio72'] = round(S.median(x72) / S.median(y72), 2); line['ci90'] = (round(lo, 2), round(hi, 2))
    else:
        line['ratio72'] = None; line['ci90'] = None
    win = (len(x72) >= 10 and line['ratio72'] and line['ratio72'] >= 1.5 and line['ci90'][0] > 1.0)
    lose = (len(x72) >= 10 and line['ci90'] and line['ci90'][1] < 1.0)
    line['verdict'] = 'v2 كسب بفرق واضح' if win else 'v2 خسر' if lose else ('بيانات مش كفاية' if len(x72) < 10 else 'مفيش فرق واضح')
    rows.append(line)
NA = 'مش متاح'
md += ['| المنصة | ريلز v2 | ريلز v1 | وسيط 24س v2 | وسيط 24س v1 | وسيط 72س v2 | وسيط 72س v1 | النسبة 72س | ثقة 90٪ | الحكم |', '|---|---:|---:|---:|---:|---:|---:|---:|---|---|']
for r in rows:
    md.append(f"| {r['plat']} | {r['n_v2']} | {r['n_v1']} | {r['med24_v2'] if r['med24_v2'] is not None else NA} | {r['med24_v1'] if r['med24_v1'] is not None else NA} | "
              f"{r['med72_v2'] if r['med72_v2'] is not None else NA} | {r['med72_v1'] if r['med72_v1'] is not None else NA} | {r['ratio72'] if r['ratio72'] else NA} | {r['ci90'] if r['ci90'] else NA} | {r['verdict']} |")
md += ['', 'نسبة الإكمال / متوسط المشاهدة / الحفظ والمشاركة / المتابعين الجداد لكل فيديو: **مش متاح** لحد تفعيل YouTube Analytics API وصلاحيات Meta الإحصائية.']
txt = '\n'.join(md); print(txt)
if '--md' in a: pathlib.Path(a[a.index('--md') + 1]).write_text(txt)
