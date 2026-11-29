#!/usr/bin/env python3
"""الكافرات (🔒 طلب محمد 2026-11-29) + أرقام المشاهدات.
  python3 ci/covers.py render   ← يرندر كافر لكل ريل جاهز مالوش كافر في الـ Release ويرفعه
  python3 ci/covers.py apply    ← يحط الكافر على اللي اتنشر قبل كده: يوتيوب (thumbnails.set) وفيسبوك (thumbnails). إنستجرام: الـ API مابيغيّرش كافر بعد النشر.
  python3 ci/covers.py stats    ← المشاهدات/اللايكات لكل بوست (تشخيص)
"""
import json, pathlib, re, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import publish as P

ROOT = P.ROOT
TMP = pathlib.Path(tempfile.mkdtemp())


def render(items):
    tool = ROOT / 'production' / 'tools' / 'cine_still.py'; n = 0
    for i in items:
        if not i['id'].startswith('R-') or f"{i['id']}-cover.jpg" in i['assets']:
            continue
        j = P.fetch(i['tag'], [f"{i['id']}.json"], i['dir'])[0]
        subprocess.run([sys.executable, str(tool), 'cover', str(j), str(i['dir'])], check=True, cwd=str(pathlib.Path.home()))
        c = i['dir'] / f"{i['id']}-cover.jpg"
        subprocess.run(['gh', 'release', 'upload', i['tag'], str(c), '-R', P.REPO, '--clobber'], check=True)
        i['assets'].append(c.name); n += 1
        print('🖼️ كافر', i['id'])
    print(f'اترندر {n} كافر')


def apply(items, st):
    by = {i['id']: i for i in items}; out = []
    for eid, v in st.get('youtube', {}).items():
        if not isinstance(v, dict) or v.get('thumb') or eid not in by:
            continue
        cov = P.cover_of(by[eid])
        if cov:
            v['thumb'] = P.yt_thumb(v['url'].rsplit('/', 1)[-1], cov, out, eid)
            out.append(f"{'✅' if v['thumb'] else '❌'} يوتيوب {eid}")
    import meta
    for eid, v in st.get('facebook', {}).items():
        if not isinstance(v, dict) or v.get('thumb') or eid not in by or '/reel/' not in v['url']:
            continue
        cov = P.cover_of(by[eid])
        if cov:
            try:
                meta.fb_thumb(v['url'].rstrip('/').rsplit('/', 1)[-1], cov); v['thumb'] = True; out.append(f'✅ فيسبوك {eid}')
            except SystemExit as e:
                out.append(f'❌ فيسبوك {eid}: {str(e)[:200]}')
    P.save(st); print('\n'.join(out) or 'مفيش حاجة تتعدل')


def igreset(st):
    """قرار محمد 2026-11-29 (كارت): الريلز القديمة على إنستجرام (كافر أسود، 0 مشاهدات) تتمسح وتتنشر تاني بالكافر بالدور.
    بيمسح الفيديوهات بس (مش الكاروسيل)، وبيشيلها من الحالة علشان rolling_reels يعيد نشرها."""
    import meta
    v = meta.vault(); tok = v['page_token']; ig = st.setdefault('instagram', {})
    media = meta.call('GET', f"{v['ig_id']}/media", {'fields': 'id,permalink,media_type', 'limit': 50, 'access_token': tok}).get('data', [])
    by_url = {x['permalink'].rstrip('/'): x for x in media}
    gone = st.setdefault('instagram_deleted', {})
    for eid, rec in list(ig.items()):
        if not eid.startswith('R-') or not isinstance(rec, dict) or rec.get('cover'):
            continue
        m = by_url.get(rec['url'].rstrip('/'))
        if not m or m['media_type'] != 'VIDEO':
            print('⚠️ مش لاقيه في إنستجرام:', eid, rec['url']); continue
        try:
            meta.call('DELETE', m['id'], {'access_token': tok})
        except SystemExit as e:
            print('❌ مسح', eid, str(e)[:300]); continue
        gone[eid] = rec; del ig[eid]; P.save(st); print('🗑️ اتمسح', eid, rec['url'])
    print(f'اتمسح {len(gone)}')


def stats(st):
    res = {}
    import gapi, meta
    yt = {k: v['url'].rsplit('/', 1)[-1] for k, v in st.get('youtube', {}).items() if isinstance(v, dict)}
    try:
        s = gapi.youtube_stats(list(yt.values()))
        res['youtube'] = {k: s.get(vid) for k, vid in yt.items()}
    except (SystemExit, Exception) as e:
        res['youtube'] = str(e)[:200]
    v = meta.vault(); tok = v['page_token']
    try:
        m = meta.call('GET', f"{v['ig_id']}/media", {'fields': 'permalink,media_type,like_count,comments_count,timestamp,thumbnail_url', 'limit': 50, 'access_token': tok})
        res['instagram'] = [{k: x.get(k) for k in ('id', 'permalink', 'media_type', 'like_count', 'comments_count', 'timestamp')} | {'has_thumb': bool(x.get('thumbnail_url'))} for x in m.get('data', [])]
        if m.get('data'):
            try:
                res['instagram_insights_sample'] = meta.call('GET', f"{m['data'][0]['id']}/insights", {'metric': 'reach,views', 'access_token': tok})
            except SystemExit as e:
                res['instagram_insights_sample'] = str(e)[:300]
    except SystemExit as e:
        res['instagram'] = str(e)[:300]
    fb = {}
    for k, x in st.get('facebook', {}).items():
        if isinstance(x, dict) and '/reel/' in x.get('url', ''):
            vid = x['url'].rstrip('/').rsplit('/', 1)[-1]
            try:
                fb[k] = meta.call('GET', vid, {'fields': 'views,length,published,status', 'access_token': tok})
            except SystemExit as e:
                fb[k] = str(e)[:200]
    res['facebook'] = fb
    print('STATS ' + json.dumps(res, ensure_ascii=False))


if __name__ == '__main__':
    cmd = sys.argv[1:] or ['render', 'apply', 'stats']
    items = P.ready_items(TMP); st = P.state()
    for c in cmd:
        print(f'===== {c} =====', flush=True)
        try:
            render(items) if c == 'render' else apply(items, st) if c == 'apply' else igreset(st) if c == 'igreset' else stats(st)
        except (SystemExit, Exception) as e:
            print(f'❌ {c}: {str(e)[:400]}')
            if c == 'render':
                raise
