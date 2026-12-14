#!/usr/bin/env python3
"""الأثر v2 — benchmarks من YouTube Data API نفسه (مصدر رسمي، أرقام عامة، بتاريخ اليوم).
تكلفة الكوتا: ~3 وحدات لكل قناة (forHandle + playlistItems + videos). مفيش search.list (100 وحدة).
الناتج: v2/bench/data/yt_<UTC>.json (أرقام عامة بس، من غير توكنات)."""
import json, sys, re, pathlib, datetime as dt, statistics as S, collections
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ci'))
import gapi
Y = 'https://www.googleapis.com/youtube/v3/'
CH = json.loads((ROOT / 'v2' / 'bench' / 'channels.json').read_text())
NOW = dt.datetime.now(dt.timezone.utc)


def dur(s):
    m = re.match(r'P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', s or '')
    d, h, mi, se = (int(x or 0) for x in m.groups()) if m else (0, 0, 0, 0)
    return d * 86400 + h * 3600 + mi * 60 + se


def med(v):
    return round(S.median(v), 3) if v else None


out = {'taken_utc': NOW.strftime('%Y-%m-%dT%H:%M:%SZ'), 'source': 'YouTube Data API v3 (channels/playlistItems/videos)', 'channels': {}}
for c in CH:
    key = c.get('id') or c['handle']
    try:
        q = f"id={c['id']}" if c.get('id') else f"forHandle={c['handle']}"
        r, _ = gapi.api('GET', Y + 'channels?part=snippet,statistics,contentDetails&' + q)
        if not r.get('items'):
            out['channels'][key] = {'error': 'not found'}; continue
        it = r['items'][0]
        up = it['contentDetails']['relatedPlaylists']['uploads']
        pl, _ = gapi.api('GET', Y + f'playlistItems?part=contentDetails&maxResults=50&playlistId={up}')
        ids = [x['contentDetails']['videoId'] for x in pl.get('items', [])]
        vs, _ = gapi.api('GET', Y + 'videos?part=snippet,statistics,contentDetails&id=' + ','.join(ids)) if ids else ({'items': []}, None)
        vids = []
        for v in vs['items']:
            st = v.get('statistics', {}); pub = dt.datetime.fromisoformat(v['snippet']['publishedAt'].replace('Z', '+00:00'))
            vids.append({'id': v['id'], 'title': v['snippet']['title'], 'pub': v['snippet']['publishedAt'], 'age_d': round((NOW - pub).total_seconds() / 86400, 1),
                         'sec': dur(v['contentDetails']['duration']), 'views': int(st.get('viewCount', 0)), 'likes': int(st.get('likeCount', 0) or 0),
                         'comments': int(st.get('commentCount', 0) or 0), 'hour_utc': pub.hour, 'wd': pub.strftime('%a')})
        def agg(rows):
            ok = [x for x in rows if x['age_d'] >= 3]
            return {'n': len(rows), 'n_age3d': len(ok), 'median_views': med([x['views'] for x in ok]), 'median_sec': med([x['sec'] for x in rows]),
                    'like_rate': med([x['likes'] / x['views'] for x in ok if x['views']]), 'comment_rate': med([x['comments'] / x['views'] for x in ok if x['views']]),
                    'title_chars': med([len(x['title']) for x in rows])}
        shorts = [x for x in vids if x['sec'] <= 180]; longs = [x for x in vids if x['sec'] > 180]
        span = (max(x['age_d'] for x in vids) - min(x['age_d'] for x in vids)) if len(vids) > 1 else None
        s = it['statistics']
        out['channels'][key] = {'title': it['snippet']['title'], 'handle': c.get('handle'), 'lang': c.get('lang'), 'why': c.get('why'),
                                'url': 'https://www.youtube.com/channel/' + it['id'], 'subs': int(s.get('subscriberCount', 0)), 'views': int(s.get('viewCount', 0)),
                                'videos': int(s.get('videoCount', 0)), 'uploads_per_week_last50': round(len(vids) / span * 7, 2) if span else None,
                                'shorts': agg(shorts), 'long': agg(longs),
                                'hours_utc': collections.Counter(x['hour_utc'] for x in vids).most_common(4),
                                'weekdays': collections.Counter(x['wd'] for x in vids).most_common(3),
                                'top_titles': [(x['views'], x['sec'], x['title']) for x in sorted(vids, key=lambda x: -x['views'])[:5]],
                                'recent': [(x['pub'][:10], x['views'], x['sec'], x['title']) for x in vids[:8]]}
    except (SystemExit, Exception) as e:
        out['channels'][key] = {'error': str(e)[:300]}
od = ROOT / 'v2' / 'bench' / 'data'; od.mkdir(exist_ok=True)
p = od / ('yt_' + NOW.strftime('%Y%m%dT%H%M%SZ') + '.json'); p.write_text(json.dumps(out, ensure_ascii=False, indent=1))
for k, v in out['channels'].items():
    print(k, '|', v.get('title'), v.get('subs'), (v.get('shorts') or {}).get('median_views'), (v.get('long') or {}).get('median_views'), v.get('error', ''))
