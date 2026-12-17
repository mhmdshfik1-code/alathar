#!/usr/bin/env python3
"""الأثر v2 — مرحلة 0: لقطة قياس وتوزيع (قراية بس، مابتنشرش ومابتعدلش أي حاجة في v1).
بتستخدم ci/meta.py و ci/gapi.py للقراية بس. الناتج: v2/measure/snapshots/<UTC>.json
كل خطأ بيتسجل نصه (من غير توكنات) علشان نعرف القياس واقف فين بالظبط."""
import json, sys, pathlib, datetime as dt, urllib.error
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ci'))
import meta, gapi

NOW = dt.datetime.now(dt.timezone.utc)
# في جدول A/B: نسخة v1 الحية في ../v1 (الفرع الأساسي)؛ وإلا نسخة الفرع ده. + ريلز v2 من v2/ab/published_v2.json.
_v1 = ROOT.parent / 'v1' / 'vault' / 'published.json'
st = json.loads((_v1 if _v1.exists() else ROOT / 'vault' / 'published.json').read_text())
_v2 = ROOT / 'v2' / 'ab' / 'published_v2.json'
if _v2.exists():
    for _plat, _items in json.loads(_v2.read_text()).items():
        st.setdefault(_plat, {}).update(_items)
out = {'taken_utc': NOW.strftime('%Y-%m-%dT%H:%M:%SZ'), 'errors': {}}


def err(key, e):
    s = str(e)
    if isinstance(e, urllib.error.HTTPError):
        try: s = f'{e.code} ' + e.read().decode('utf-8', 'replace')
        except Exception: s = f'{e.code}'
    out['errors'][key] = s[:400]


def M(path, **p):
    return meta.call('GET', path, {**p, 'access_token': p.pop('tok', None) or TOK})


def age_h(at):
    try:
        t = dt.datetime.fromisoformat(at)
        return round((NOW - t).total_seconds() / 3600, 1)
    except Exception:
        return None


v = meta.vault(); TOK = v['page_token']
# ---- Meta: التوكنات والصلاحيات
app = v.get('app_id', '') + '|' + v.get('app_secret', '')
for nm in ('user_token', 'page_token'):
    try:
        d = meta.call('GET', 'debug_token', {'input_token': v[nm], 'access_token': app})['data']
        out[f'meta_{nm}'] = {'valid': d.get('is_valid'), 'type': d.get('type'), 'expires_at': d.get('expires_at'), 'scopes': sorted(d.get('scopes', []))}
    except (SystemExit, Exception) as e: err(f'meta_{nm}', e)
try:
    out['meta_app'] = meta.call('GET', v['app_id'], {'fields': 'name,category,link', 'access_token': app})
except (SystemExit, Exception) as e: err('meta_app', e)
# ---- فيسبوك: الصفحة
try:
    out['fb_page'] = M(v['page_id'], fields='name,followers_count,fan_count,is_published,verification_status,category')
except (SystemExit, Exception) as e: err('fb_page', e)
for met in ('page_impressions_unique', 'page_video_views', 'page_post_engagements', 'page_daily_follows_unique'):
    try:
        r = M(f"{v['page_id']}/insights", metric=met, period='day', date_preset='last_7d')
        out.setdefault('fb_page_insights', {})[met] = [(x['end_time'][:10], x['value']) for x in r['data'][0]['values']] if r.get('data') else 'empty'
    except (SystemExit, Exception) as e: err('fb_page_insights_' + met, e)
# ---- فيسبوك: كل بوست
fb = {}
for k, x in st.get('facebook', {}).items():
    if not isinstance(x, dict) or not x.get('url'): continue
    row = {'url': x['url'], 'at': x.get('at'), 'age_h': age_h(x.get('at', ''))}
    tail = x['url'].rstrip('/').rsplit('/', 1)[-1]
    try:
        if '/reel/' in x['url']:
            row['kind'] = 'reel'
            row |= {kk: vv for kk, vv in M(tail, fields='views,length,published,status,privacy{value}').items() if kk != 'id'}
            try:
                ins = M(f'{tail}/video_insights')
                row['ins'] = {i['name']: i['values'][0]['value'] for i in ins.get('data', []) if i.get('values')}
            except (SystemExit, Exception) as e: row['ins_err'] = str(e)[:200]
        else:
            row['kind'] = 'post'
            pid = f"{v['page_id']}_{tail}"
            row |= {kk: vv for kk, vv in M(pid, fields='is_published,privacy,shares,reactions.summary(total_count).limit(0),comments.summary(total_count).limit(0)').items() if kk != 'id'}
            try:
                ins = M(f'{pid}/insights', metric='post_impressions_unique,post_clicks')
                row['ins'] = {i['name']: i['values'][0]['value'] for i in ins.get('data', [])}
            except (SystemExit, Exception) as e: row['ins_err'] = str(e)[:200]
    except (SystemExit, Exception) as e:
        row['err'] = str(e)[:250]
    fb[k] = row
out['facebook'] = fb
# ---- إنستجرام
ig = v['ig_id']
try:
    out['ig_account'] = M(ig, fields='username,followers_count,media_count,has_profile_pic')
except (SystemExit, Exception) as e: err('ig_account', e)
try:
    out['ig_limit'] = M(f'{ig}/content_publishing_limit', fields='config,quota_usage')
except (SystemExit, Exception) as e: err('ig_limit', e)
rows = []
try:
    media = M(f'{ig}/media', fields='id,media_product_type,timestamp,permalink,like_count,comments_count', limit=60)
    for m in media.get('data', []):
        r = dict(m)
        r['age_h'] = age_h(m['timestamp'].replace('+0000', '+00:00'))
        try:
            ins = M(f"{m['id']}/insights", metric='reach,views,saved,shares')
            r['ins'] = {i['name']: i['values'][0]['value'] for i in ins.get('data', [])}
        except (SystemExit, Exception) as e: r['ins_err'] = str(e)[:160]
        rows.append(r)
except (SystemExit, Exception) as e: err('ig_media', e)
out['instagram'] = rows
# ---- يوتيوب
yt = {k: x['url'].rsplit('/', 1)[-1] for k, x in st.get('youtube', {}).items() if isinstance(x, dict) and x.get('url')}
ytr = {}
ids = list(yt.values())
try:
    got = {}
    for i in range(0, len(ids), 50):
        r, _ = gapi.api('GET', 'https://www.googleapis.com/youtube/v3/videos?part=statistics,status,contentDetails,snippet&id=' + ','.join(ids[i:i + 50]))
        for it in r.get('items', []):
            s, S = it['status'], it.get('statistics', {})
            got[it['id']] = {'privacy': s.get('privacyStatus'), 'upload': s.get('uploadStatus'), 'reject': s.get('rejectionReason'),
                             'fail': s.get('failureReason'), 'publishAt': s.get('publishAt'), 'kids': s.get('madeForKids'),
                             'embeddable': s.get('embeddable'), 'duration': it['contentDetails'].get('duration'),
                             'published': it['snippet'].get('publishedAt'),
                             'views': int(S.get('viewCount', 0)), 'likes': int(S.get('likeCount', 0)), 'comments': int(S.get('commentCount', 0))}
    for k, vid in yt.items():
        row = got.get(vid) or {'missing': True}
        row['id'] = vid
        if row.get('published'): row['age_h'] = age_h(row['published'].replace('Z', '+00:00'))
        ytr[k] = row
except (SystemExit, Exception) as e: err('youtube_videos', e)
out['youtube'] = ytr
try:
    r, _ = gapi.api('GET', 'https://www.googleapis.com/youtube/v3/channels?part=statistics,status&mine=true')
    c = r['items'][0]; out['yt_channel'] = {**c['statistics'], **{k: c['status'].get(k) for k in ('longUploadsStatus', 'isLinked', 'privacyStatus', 'madeForKids')}}
except (SystemExit, Exception) as e: err('yt_channel', e)
# YouTube Analytics (نسبة المشاهدة/الإكمال) — محتاجة scope yt-analytics.readonly أو youtube.readonly
try:
    end = NOW.date().isoformat(); start = (NOW.date() - dt.timedelta(days=30)).isoformat()
    r, _ = gapi.api('GET', 'https://youtubeanalytics.googleapis.com/v2/reports?ids=channel==MINE&startDate=' + start + '&endDate=' + end +
                    '&metrics=views,averageViewPercentage,averageViewDuration,subscribersGained,shares&dimensions=video&sort=-views&maxResults=200')
    out['yt_analytics'] = {'columns': [h['name'] for h in r.get('columnHeaders', [])], 'rows': r.get('rows', [])}
except (SystemExit, Exception) as e: err('yt_analytics', e)

def scrub(o):
    """الريبو Public: أي paging أو نص فيه توكن يتشال قبل الحفظ."""
    if isinstance(o, dict):
        return {k: scrub(x) for k, x in o.items() if k not in ('paging', 'next', 'previous')}
    if isinstance(o, list):
        return [scrub(x) for x in o]
    if isinstance(o, str) and ('access_token' in o or 'EAA' in o):
        return '[scrubbed]'
    return o


out = scrub(out)
blob = json.dumps(out, ensure_ascii=False)
assert 'access_token' not in blob and 'EAA' not in blob, 'token-like text in snapshot'
for _k in ('page_token', 'user_token', 'app_secret'):
    assert v.get(_k, 'zzzz-none') not in blob
p = ROOT / 'v2' / 'measure' / 'snapshots' / (NOW.strftime('%Y%m%dT%H%M%SZ') + '.json')
p.write_text(json.dumps(out, ensure_ascii=False, indent=1))
# ملخص قصير في اللوج (أرقام بس)
fbr = [x for x in fb.values() if x.get('kind') == 'reel']
print('SNAP', p.name)
print('errors:', json.dumps(out['errors'], ensure_ascii=False)[:3000])
print('yt videos:', len(ytr), 'views sum:', sum(x.get('views', 0) for x in ytr.values()),
      'privacy:', {s: sum(1 for x in ytr.values() if x.get('privacy') == s) for s in {x.get('privacy') for x in ytr.values()}})
print('fb reels:', len(fbr), 'views sum:', sum(int(x.get('views') or 0) for x in fbr))
print('ig media:', len(rows), 'ins ok:', sum(1 for r in rows if 'ins' in r))
print('scopes user:', out.get('meta_user_token', {}).get('scopes'))
print('scopes page:', out.get('meta_page_token', {}).get('scopes'))
