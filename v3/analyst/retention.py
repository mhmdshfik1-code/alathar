#!/usr/bin/env python3
"""محلل الاحتفاظ (الفريق v3، ARCHITECTURE §16) — بالثانية مش بالمتوسط. قراية بس.
لكل فيديو يوتيوب: خسرنا كام في أول 3 ثواني، وأكبر وقعة بعدها عند أنهي ثانية، وإيه اللي كان بيتقال ساعتها (من ملف الترجمة بتاع الرندر).
YouTube Analytics API: audienceWatchRatio,relativeRetentionPerformance × elapsedVideoTimeRatio، فيديو واحد في كل طلب.
  python3 v3/analyst/retention.py [--days 28] [--max 40]
الناتج: متابعة/الفريق_v3/احتفاظ_<التاريخ>.json. لو الـ API مقفول بيتكتب «مش متاح» ولينك التفعيل، ومن غير أي رقم تقديري."""
import argparse, datetime as dt, json, os, pathlib, re, statistics as S, subprocess, sys, urllib.error, urllib.parse
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ci'))
REPO = os.environ.get('GITHUB_REPOSITORY', 'mhmdshfik1-code/alathar')
ENABLE = 'https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com?project=organic-setup-516016-g1'
KW = dt.timezone(dt.timedelta(hours=3)); NOW = dt.datetime.now(dt.timezone.utc)


def at(curve, x):
    """قيمة المنحنى عند نسبة x (استيفاء خطي). curve = [(نسبة الوقت، نسبة المشاهدين)]."""
    if x <= curve[0][0]:
        return curve[0][1]
    for (a, u), (b, v) in zip(curve, curve[1:]):
        if a <= x <= b:
            return u + (v - u) * (x - a) / (b - a)
    return curve[-1][1]


def said(srt, sec):
    """السطر اللي على الشاشة/بيتقال عند الثانية دي. srt = [(من، لحد، نص)]."""
    for a, b, t in srt:
        if a <= sec < b:
            return t
    return None


def analyse(curve, dur, srt):
    start = curve[0][1]; t3 = at(curve, min(1, 3 / dur))
    drops = [((a * dur, b * dur), u - v) for (a, u), (b, v) in zip(curve, curve[1:]) if b * dur > 3]
    (a, b), d = max(drops, key=lambda x: x[1])
    return {'start': round(start, 3), 'at_3s': round(t3, 3), 'lost_first_3s': round(1 - t3 / start, 3) if start else None,
            'worst_at_s': round((a + b) / 2, 1), 'worst_drop': round(d, 3), 'line': said(srt, (a + b) / 2) or 'مفيش كلام عند الثانية دي (بسملة/ختام/انتقال)'}


def secs(x):
    h, m, s = x.strip().replace(',', '.').split(':'); return int(h) * 3600 + int(m) * 60 + float(s)


def parse_srt(txt):
    out = []
    for blk in re.split(r'\n\s*\n', txt.strip()):
        ln = blk.split('\n')
        if len(ln) >= 3 and '-->' in ln[1]:
            a, b = ln[1].split('-->'); out.append((secs(a), secs(b), ' '.join(ln[2:])))
    return out


def gh(*a):
    return subprocess.run(['gh', 'api', *a], capture_output=True, text=True, check=True).stdout


def srt_index():
    """{id المحتوى: asset id} من كل الـ Releases (الأحدث الأول، زي النشر)."""
    idx = {}
    for r in json.loads(gh(f'repos/{REPO}/releases?per_page=50')):
        for a in r['assets']:
            if a['name'].endswith('.srt'):
                idx.setdefault(a['name'][:-4], a['id'])
    return idx


def report(q):
    import gapi
    return gapi.api('GET', 'https://youtubeanalytics.googleapis.com/v2/reports?' + urllib.parse.urlencode({'ids': 'channel==MINE', **q}))[0]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--days', type=int, default=28); ap.add_argument('--max', type=int, default=40)
    a = ap.parse_args()
    import gapi
    st = json.loads((ROOT / 'vault/published.json').read_text(encoding='utf-8'))['youtube']
    v2 = ROOT / '_v2/v2/ab/published_v2.json'  # ريلز التجربة v2 متسجّلة على فرعها
    if v2.exists():
        st = {**st, **json.loads(v2.read_text(encoding='utf-8')).get('youtube', {})}
    lo = NOW - dt.timedelta(days=a.days); hi = NOW - dt.timedelta(hours=72)
    vids = sorted(((k, x['url'].rsplit('/', 1)[-1], x['at']) for k, x in st.items() if isinstance(x, dict) and x.get('url')
                   and lo <= dt.datetime.fromisoformat(x['at']) <= hi), key=lambda x: x[2], reverse=True)[:a.max]
    per = {'startDate': lo.date().isoformat(), 'endDate': NOW.date().isoformat()}
    out = {'taken_utc': NOW.strftime('%Y-%m-%dT%H:%M:%SZ'), 'status': 'ok', 'videos': []}
    p = ROOT / 'متابعة/الفريق_v3' / f'احتفاظ_{NOW.astimezone(KW):%Y-%m-%d}.json'; p.parent.mkdir(parents=True, exist_ok=True)
    try:
        avg = report({**per, 'metrics': 'views,averageViewDuration,averageViewPercentage,subscribersGained', 'dimensions': 'video', 'sort': '-views', 'maxResults': 200})
        avg = {r[0]: r[1:] for r in avg.get('rows', [])}
        idx = srt_index()
        for cid, vid, when in vids:
            row = {'cid': cid, 'url': f'https://youtu.be/{vid}', 'at': when}
            if vid in avg:
                row |= dict(zip(('views', 'avg_seconds', 'avg_percent', 'subs_gained'), avg[vid]))
            rows = report({**per, 'metrics': 'audienceWatchRatio,relativeRetentionPerformance', 'dimensions': 'elapsedVideoTimeRatio', 'filters': f'video=={vid}'}).get('rows') or []
            if len(rows) < 2:
                row['curve'] = 'مش متاح (مشاهدات قليلة)'
            else:
                meta = gapi.api('GET', f'https://www.googleapis.com/youtube/v3/videos?part=contentDetails&id={vid}')[0]['items'][0]
                m = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', meta['contentDetails']['duration']); h, mi, s = (int(x or 0) for x in m.groups())
                srt = parse_srt(gh('-H', 'Accept: application/octet-stream', f'repos/{REPO}/releases/assets/{idx[cid]}')) if cid in idx else []
                row |= analyse([(float(r[0]), float(r[1])) for r in rows], h * 3600 + mi * 60 + s, srt)
                row['relative'] = round(S.median(float(r[2]) for r in rows if r[2] is not None), 3)
            out['videos'].append(row)
        got = [v['avg_seconds'] for v in out['videos'] if v.get('avg_seconds')]
        out['median_avg_seconds'] = S.median(got) if got else None
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8', 'replace')
        if e.code == 403 and ('has not been used' in body or 'disabled' in body):
            out['status'] = 'YouTube Analytics API مش متفعّل'; out['enable'] = ENABLE
        else:
            out['status'] = f'خطأ {e.code}: {body[:200]}'
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(p, out['status'], len(out['videos']))


if __name__ == '__main__':
    main()
