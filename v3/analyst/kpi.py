#!/usr/bin/env python3
"""مؤشرات «الفريق v3» قبل وبعد، من لقطات القياس (v2/measure/snapshots على فرع v2). كل رقم محسوب، واللي مش متاح = null.
  python3 v3/analyst/kpi.py <فولدر اللقطات> --from 2026-12-16 --to 2026-12-30"""
import argparse, datetime as dt, json, pathlib, statistics as S


def load(folder):
    out = []
    for f in sorted(pathlib.Path(folder).glob('*.json')):
        d = json.loads(f.read_text(encoding='utf-8')); out.append((dt.datetime.fromisoformat(d['taken_utc'].replace('Z', '+00:00')), d))
    return out


def subs(d, plat):
    v = (d.get('yt_channel') or {}).get('subscriberCount') if plat == 'youtube' else (d.get('fb_page') or {}).get('followers_count')
    return int(v) if v is not None else None


def is_reel(cid, x, plat):
    return cid.startswith(('R-', 'V2-', 'RSV-R')) and (plat == 'youtube' or x.get('kind') == 'reel')


def kpi(snaps, lo, hi):
    inside = [s for s in snaps if lo <= s[0].date().isoformat() < hi]
    res = {'from': lo, 'to': hi, 'snapshots': len(inside)}
    if not inside:
        return res
    first, last = inside[0][1], inside[-1][1]
    for plat in ('youtube', 'facebook'):
        # تاريخ نشر الريل = وقت اللقطة − عمره فيها
        reels = {k: x for k, x in last.get(plat, {}).items() if is_reel(k, x, plat) and x.get('age_h') is not None
                 and inside[0][0] <= inside[-1][0] - dt.timedelta(hours=x['age_h']) <= inside[-1][0]}
        a, b = subs(first, plat), subs(last, plat); n = len(reels)
        ripe = [int(x['views']) for x in reels.values() if x['age_h'] >= 72 and x.get('views') is not None]
        res[plat] = {'reels': n, 'followers': [a, b], 'followers_per_10_reels': round((b - a) / n * 10, 2) if n and None not in (a, b) else None,
                     'median_views_72h_plus': S.median(ripe) if ripe else None,
                     'comments': sum(int(x.get('comments') or 0) for x in reels.values()) if plat == 'youtube' else None}
    return res


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('folder'); ap.add_argument('--from', dest='lo', required=True); ap.add_argument('--to', dest='hi', required=True)
    a = ap.parse_args(); print(json.dumps(kpi(load(a.folder), a.lo, a.hi), ensure_ascii=False, indent=1))
