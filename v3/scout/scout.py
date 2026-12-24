#!/usr/bin/env python3
"""الكشّاف (الفريق v3، ARCHITECTURE §16) — كل خميس، قراية بس.
8 قنوات × آخر 20 فيديو من YouTube Data API. المضاعف = مشاهدات الفيديو ÷ وسيط قناته (مش المشاهدات الخام).
- الفيديو اللي عمره أقل من 3 أيام مابيدخلش (لسه بيجمّع مشاهدات). القناة اللي يفضل ليها أقل من 8 فيديوهات بتتشال،
  والاحتياطي اللي بعدها في channels.json بياخد مكانها.
- الهوك = أول 15 ثانية من الترجمة العامة (yt-dlp) لو متاحة، وإلا «مش متاح» (ممنوع يتخمّن).
التكلفة: 3 وحدات كوتا للقناة، ومن غير search.list. الناتج: متابعة/الفريق_v3/كشاف_<التاريخ>.json"""
import datetime as dt, json, pathlib, re, statistics as S, subprocess, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ci'))
Y = 'https://www.googleapis.com/youtube/v3/'
LAST, MIN_VIDEOS, MIN_AGE_D, WANT, TOP, MIN_X = 20, 8, 3, 8, 5, 3.0
MIN_MEDIAN = 1000  # قناة وسيطها أقل من كده: المضاعف بتاعها ضوضاء (6 آلاف مشاهدة بتبان «39×»)
PER_CHANNEL = 2  # في أعلى 5: علشان النتيجة نمط بين القنوات، مش قناة واحدة
NOW = dt.datetime.now(dt.timezone.utc)
KW = dt.timezone(dt.timedelta(hours=3))


def seconds(iso):
    m = re.match(r'P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', iso or '')
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def rank(videos):
    """المضاعف لكل فيديو من قناة واحدة، أو None لو الفيديوهات أقل من الحد."""
    ok = [v for v in videos if v['age_d'] >= MIN_AGE_D]
    if len(ok) < MIN_VIDEOS:
        return None
    med = S.median(v['views'] for v in ok)
    if not med:
        return None
    for v in ok:
        same = [x['views'] for x in ok if x['short'] == v['short']]
        v['x'] = round(v['views'] / med, 2)
        # للعلم بس: القناة اللي بتخلط شورتس وطويل وسيطها مخلوط
        v['x_same_format'] = round(v['views'] / S.median(same), 2) if len(same) >= 5 and S.median(same) else None
    return {'median': med, 'n': len(ok), 'videos': sorted(ok, key=lambda v: -v['x'])}


def channel(c, api):
    q = f"id={c['id']}" if c.get('id') else f"forHandle={c['handle']}"
    items = api('GET', Y + 'channels?part=snippet,statistics,contentDetails&' + q)[0].get('items')
    if not items:
        return {'error': 'القناة مش موجودة'}
    it = items[0]; up = it['contentDetails']['relatedPlaylists']['uploads']
    pl = api('GET', Y + f'playlistItems?part=contentDetails&maxResults={LAST}&playlistId={up}')[0].get('items', [])
    ids = ','.join(x['contentDetails']['videoId'] for x in pl)
    vids = []
    for v in (api('GET', Y + 'videos?part=snippet,statistics,contentDetails&id=' + ids)[0]['items'] if ids else []):
        if 'viewCount' not in v.get('statistics', {}):
            continue
        pub = dt.datetime.fromisoformat(v['snippet']['publishedAt'].replace('Z', '+00:00')); sec = seconds(v['contentDetails']['duration'])
        vids.append({'id': v['id'], 'url': 'https://www.youtube.com/watch?v=' + v['id'], 'title': v['snippet']['title'], 'published': v['snippet']['publishedAt'][:10],
                     'age_d': round((NOW - pub).total_seconds() / 86400, 1), 'sec': sec, 'short': sec <= 180,
                     'views': int(v['statistics']['viewCount']), 'comments': int(v['statistics'].get('commentCount', 0) or 0)})
    base = {'title': it['snippet']['title'], 'url': 'https://www.youtube.com/channel/' + it['id'], 'lang': c['lang'], 'subs': int(it['statistics'].get('subscriberCount', 0))}
    r = rank(vids)
    if not r:
        return {**base, 'error': f'أقل من {MIN_VIDEOS} فيديوهات صالحة'}
    if r['median'] < MIN_MEDIAN:
        return {**base, 'error': f"وسيط القناة {r['median']:.0f} مشاهدة (أقل من {MIN_MEDIAN})"}
    return {**base, **r}


def hook_text(url):
    """أول 15 ثانية من الترجمة العامة. فشل yt-dlp (يوتيوب بيرفض سيرفرات السحابة أحياناً) = None."""
    with tempfile.TemporaryDirectory() as d:
        try:
            r = subprocess.run(['yt-dlp', '-q', '--skip-download', '--write-subs', '--write-auto-subs', '--sub-langs', 'ar.*,en.*', '--sub-format', 'json3',
                            '-o', d + '/%(id)s', url], capture_output=True, text=True, timeout=90)
        except (OSError, subprocess.TimeoutExpired):
            return None
        if r.returncode:
            print('yt-dlp:', r.stderr.strip()[-200:])
        for f in sorted(pathlib.Path(d).glob('*.json3')):
            ev = json.loads(f.read_text()).get('events', [])
            t = ''.join(s.get('utf8', '') for x in ev if x.get('tStartMs', 0) < 15000 for s in x.get('segs', []))
            if t.strip():
                return re.sub(r'\s+', ' ', t).strip()[:400]
    return None


def main():
    import gapi
    used, dropped = {}, {}
    for c in json.loads((ROOT / 'v3/scout/channels.json').read_text(encoding='utf-8')):
        if len(used) == WANT:
            break
        key = c.get('handle') or c['id']
        try:
            r = channel(c, gapi.api)
        except (SystemExit, Exception) as e:
            r = {'error': str(e)[:200]}
        (dropped if r.get('error') else used)[key] = r
    pool = sorted(({**v, 'channel': r['title'], 'channel_median': r['median']} for r in used.values() for v in r['videos']), key=lambda v: -v['x'])
    top, seen = [], {}
    for v in pool:
        if v['x'] >= MIN_X and len(top) < TOP and seen.get(v['channel'], 0) < PER_CHANNEL:
            top.append(v); seen[v['channel']] = seen.get(v['channel'], 0) + 1
    ids = {v['id'] for v in top}
    for v in top:
        v['hook'] = hook_text(v['url'])
    out = {'taken_utc': NOW.strftime('%Y-%m-%dT%H:%M:%SZ'), 'rule': f'x = views / channel median; last {LAST}, age >= {MIN_AGE_D}d, >= {MIN_VIDEOS} videos',
           'channels': {k: {a: b for a, b in r.items() if a != 'videos'} for k, r in used.items()}, 'dropped': dropped, 'top': top, 'runners_up': [v for v in pool if v['id'] not in ids][:20]}
    p = ROOT / 'متابعة/الفريق_v3' / f'كشاف_{NOW.astimezone(KW):%Y-%m-%d}.json'; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(p, 'channels', len(used), 'dropped', list(dropped))
    for v in top:
        print(v['x'], v['channel'], '|', v['title'], '|', v['views'], '| hook:', v['hook'])


if __name__ == '__main__':
    main()
