#!/usr/bin/env python3
"""«النجاح يتعاد» — سحب أرقام آخر 14 يوم + الترتيب بالكود (قراية بس، مابتنشرش ومابتعدّلش أي حاجة).
  python3 ci/success_repeat.py collect   ← محتاج ATHAR_VAULT_KEY (في Actions). بيكتب متابعة/النجاح_يتعاد/data/<DATE>.json
  python3 ci/success_repeat.py score [data.json]  ← من غير مفاتيح. بيكتب متابعة/النجاح_يتعاد/<DATE>.md + <DATE>.json
القاعدة: ARCHITECTURE.md §15.
النقاط = (مشاركة×3 + حفظ×2 + تعليق×1.5 + لايك×0.5) ÷ المشاهدات × 1000، ولو الإكمال متاح: × (0.5 + نسبة الإكمال).
الترتيب على مستوى المحتوى (نفس الـ id على يوتيوب + فيسبوك + إنستجرام بيتجمعوا). أي بوست مشاهداته < 10% من المتوسط يتشال."""
import json, sys, glob, pathlib, datetime as dt, urllib.error

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'متابعة' / 'النجاح_يتعاد'
KW = dt.timezone(dt.timedelta(hours=3))
WINDOW_D, MIN_AGE_H = 14, 72
MARK = '<!-- تحليل -->'
W = {'shares': 3, 'saves': 2, 'comments': 1.5, 'likes': 0.5}


def _t(s):
    s = s.replace('Z', '+00:00').replace('+0000', '+00:00')
    t = dt.datetime.fromisoformat(s)
    return t if t.tzinfo else t.replace(tzinfo=KW)


def _err(e):
    s = str(e)
    if isinstance(e, urllib.error.HTTPError):
        try: s = f'{e.code} ' + e.read().decode('utf-8', 'replace')
        except Exception: s = str(e.code)
    return s[:300]


def scrub(o):
    if isinstance(o, dict):
        return {k: scrub(x) for k, x in o.items() if k not in ('paging', 'next', 'previous')}
    if isinstance(o, list):
        return [scrub(x) for x in o]
    if isinstance(o, str) and ('access_token' in o or 'EAA' in o):
        return '[scrubbed]'
    return o


# ---------------------------------------------------------------- collect
def collect():
    sys.path.insert(0, str(ROOT / 'ci'))
    import meta, gapi
    now = dt.datetime.now(dt.timezone.utc)
    st = json.loads((ROOT / 'vault' / 'published.json').read_text())
    lo, hi = now - dt.timedelta(days=WINDOW_D), now - dt.timedelta(hours=MIN_AGE_H)
    out = {'taken_utc': now.strftime('%Y-%m-%dT%H:%M:%SZ'), 'window_utc': [lo.isoformat()[:16], hi.isoformat()[:16]],
           'errors': {}, 'delivery': {}, 'posts': [], 'first_post_utc': None}
    firsts = [_t(x['at']) for p in ('youtube', 'facebook', 'instagram') for x in st.get(p, {}).values() if isinstance(x, dict) and x.get('at')]
    out['first_post_utc'] = min(firsts).astimezone(dt.timezone.utc).isoformat()[:16] if firsts else None
    v = meta.vault(); tok = v['page_token']; app = v.get('app_id', '') + '|' + v.get('app_secret', '')
    M = lambda path, **p: meta.call('GET', path, {**p, 'access_token': tok})
    # ---- فحص الوصول: التوكن والتطبيق والحساب
    try:
        d = meta.call('GET', 'debug_token', {'input_token': tok, 'access_token': app})['data']
        out['delivery']['meta_token'] = {'valid': d.get('is_valid'), 'expires_at': d.get('expires_at'), 'scopes': sorted(d.get('scopes', []))}
    except (SystemExit, Exception) as e: out['errors']['meta_token'] = _err(e)
    try:
        out['delivery']['ig_account'] = M(v['ig_id'], fields='username,followers_count,media_count')
    except (SystemExit, Exception) as e: out['errors']['ig_account'] = _err(e)
    try:
        out['delivery']['fb_page'] = M(v['page_id'], fields='followers_count,fan_count,is_published')
    except (SystemExit, Exception) as e: out['errors']['fb_page'] = _err(e)

    def inwin(x):
        try: t = _t(x['at'])
        except Exception: return None
        return t if lo <= t <= hi else None

    # ---- فيسبوك
    for cid, x in st.get('facebook', {}).items():
        if not isinstance(x, dict) or not x.get('url') or not (t := inwin(x)): continue
        tail = x['url'].rstrip('/').rsplit('/', 1)[-1]
        row = {'platform': 'facebook', 'cid': cid, 'url': x['url'], 'at_utc': t.astimezone(dt.timezone.utc).isoformat()[:16], 'm': {}}
        try:
            if '/reel/' in x['url']:
                row['kind'] = 'reel'
                r = M(tail, fields='views,length,post_id,published,privacy{value},likes.summary(true).limit(0),comments.summary(true).limit(0)')
                row['m'] = {'views': r.get('views'), 'likes': r.get('likes', {}).get('summary', {}).get('total_count'),
                            'comments': r.get('comments', {}).get('summary', {}).get('total_count')}
                row['length_s'] = r.get('length'); row['privacy'] = (r.get('privacy') or {}).get('value'); row['published'] = r.get('published')
                if r.get('post_id'):
                    try:
                        p = M(f"{v['page_id']}_{r['post_id']}", fields='shares')
                        row['m']['shares'] = (p.get('shares') or {}).get('count', 0)
                    except (SystemExit, Exception) as e: row['shares_err'] = _err(e)
                try:
                    ins = M(f'{tail}/video_insights')
                    row['ins'] = {i['name']: i['values'][0]['value'] for i in ins.get('data', []) if i.get('values')}
                except (SystemExit, Exception) as e: row['ins_err'] = _err(e)[:160]
            else:
                row['kind'] = 'post'
                r = M(f"{v['page_id']}_{tail}", fields='is_published,shares,reactions.summary(total_count).limit(0),comments.summary(total_count).limit(0)')
                row['m'] = {'views': None, 'likes': r.get('reactions', {}).get('summary', {}).get('total_count'),
                            'comments': r.get('comments', {}).get('summary', {}).get('total_count'), 'shares': (r.get('shares') or {}).get('count', 0)}
        except (SystemExit, Exception) as e: row['err'] = _err(e)
        out['posts'].append(row)
    # ---- إنستجرام (الأرقام العامة: لايك وتعليق؛ المشاهدات محتاجة instagram_manage_insights)
    try:
        ig = {}
        media = M(f"{v['ig_id']}/media", fields='id,media_product_type,timestamp,permalink,like_count,comments_count', limit=100)
        for m in media.get('data', []): ig[m['permalink'].rstrip('/')] = m
        for cid, x in st.get('instagram', {}).items():
            if not isinstance(x, dict) or not x.get('url') or not (t := inwin(x)): continue
            m = ig.get(x['url'].rstrip('/'), {})
            row = {'platform': 'instagram', 'cid': cid, 'url': x['url'], 'at_utc': t.astimezone(dt.timezone.utc).isoformat()[:16],
                   'kind': (m.get('media_product_type') or '?').lower(), 'm': {'views': None, 'likes': m.get('like_count'), 'comments': m.get('comments_count')}}
            if not m: row['err'] = 'not in /media (deleted or failed silently?)'
            try:
                ins = M(f"{m['id']}/insights", metric='reach,views,saved,shares') if m else {}
                d = {i['name']: i['values'][0]['value'] for i in ins.get('data', [])}
                if d: row['m'] |= {'views': d.get('views'), 'reach': d.get('reach'), 'saves': d.get('saved'), 'shares': d.get('shares')}
            except (SystemExit, Exception) as e: row['ins_err'] = _err(e)[:160]
            out['posts'].append(row)
    except (SystemExit, Exception) as e: out['errors']['instagram'] = _err(e)
    # ---- يوتيوب (Data API: مشاهدات/لايك/تعليق)
    yt = {}
    for cid, x in st.get('youtube', {}).items():
        if isinstance(x, dict) and x.get('url') and (t := inwin(x)): yt[x['url'].rsplit('/', 1)[-1]] = (cid, x, t)
    ids = list(yt)
    try:
        for i in range(0, len(ids), 50):
            r, _ = gapi.api('GET', 'https://www.googleapis.com/youtube/v3/videos?part=statistics,status,contentDetails&id=' + ','.join(ids[i:i + 50]))
            for it in r.get('items', []):
                cid, x, t = yt[it['id']]; S, s = it.get('statistics', {}), it['status']
                out['posts'].append({'platform': 'youtube', 'cid': cid, 'url': x['url'], 'at_utc': t.astimezone(dt.timezone.utc).isoformat()[:16],
                                     'kind': 'long' if cid.startswith('L-') else 'short', 'privacy': s.get('privacyStatus'), 'upload': s.get('uploadStatus'),
                                     'duration': it['contentDetails'].get('duration'),
                                     'm': {'views': int(S.get('viewCount', 0)), 'likes': int(S.get('likeCount', 0)), 'comments': int(S.get('commentCount', 0))}})
            for vid in ids[i:i + 50]:
                if vid not in {p['url'].rsplit('/', 1)[-1] for p in out['posts'] if p['platform'] == 'youtube'}:
                    out['posts'].append({'platform': 'youtube', 'cid': yt[vid][0], 'url': yt[vid][1]['url'], 'err': 'missing from API (deleted/rejected?)', 'm': {}})
    except (SystemExit, Exception) as e: out['errors']['youtube'] = _err(e)
    # YouTube Analytics (الإكمال والمشاركة) — بيقع لحد ما الـ API يتفعّل في المشروع
    try:
        end = now.date().isoformat(); start = (now.date() - dt.timedelta(days=WINDOW_D + 3)).isoformat()
        r, _ = gapi.api('GET', 'https://youtubeanalytics.googleapis.com/v2/reports?ids=channel==MINE&startDate=' + start + '&endDate=' + end +
                        '&metrics=views,averageViewPercentage,shares,likes,comments&dimensions=video&maxResults=200&sort=-views')
        cols = [h['name'] for h in r.get('columnHeaders', [])]
        rows = {row[0]: dict(zip(cols, row)) for row in r.get('rows', [])}
        for p in out['posts']:
            a = rows.get(p['url'].rsplit('/', 1)[-1]) if p['platform'] == 'youtube' else None
            if a: p['m']['shares'] = a.get('shares'); p['m']['completion'] = round(a.get('averageViewPercentage', 0) / 100, 4)
        out['yt_analytics'] = 'ok'
    except (SystemExit, Exception) as e: out['errors']['yt_analytics'] = _err(e)[:160]

    out = scrub(out)
    blob = json.dumps(out, ensure_ascii=False)
    assert 'access_token' not in blob and 'EAA' not in blob
    for k in ('page_token', 'user_token', 'app_secret'):
        assert v.get(k, 'zzzz-none') not in blob
    (OUT / 'data').mkdir(parents=True, exist_ok=True)
    p = OUT / 'data' / (now.astimezone(KW).strftime('%Y-%m-%d') + '.json')
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print('DATA', p, 'posts', len(out['posts']), 'errors', list(out['errors']))
    return p


# ---------------------------------------------------------------- score
def meta_of(cid):
    """بيانات المحتوى من الدفعات (العنوان، الهوك، الحديث، السلسلة)."""
    f = sorted(glob.glob(str(ROOT / 'batch' / '*' / '*' / f'{cid}.json')) + glob.glob(str(ROOT / 'batch' / '*' / f'{cid}.json')) +
               glob.glob(str(ROOT / 'reserve' / '**' / f'{cid}.json'), recursive=True))
    if not f: return {}
    d = json.loads(pathlib.Path(f[-1]).read_text())
    hids = [s.get('id') for s in d.get('segments', []) if s.get('type') in ('hadith', 'history')] or [d.get('hadith_id')]
    return {'file': str(pathlib.Path(f[-1]).relative_to(ROOT)), 'title': d.get('title'), 'series': d.get('series'),
            'hook': d.get('hook') or next((s['text'] for s in d.get('segments', []) if s.get('type') == 'narration'), None),
            'refs': [h for h in hids if h], 'format': d.get('format')}


def score(data_path=None):
    data_path = pathlib.Path(data_path or sorted((OUT / 'data').glob('*.json'))[-1])
    d = json.loads(data_path.read_text())
    date = data_path.stem
    posts = [p for p in d['posts'] if not p.get('err')]
    # 1) قاعدة الـ 10% على مستوى البوست، ومتوسط كل منصة لوحدها (فيسبوك ~200 ويوتيوب ~50، فالمتوسط المشترك يظلم يوتيوب)
    pavg = {}
    for p in posts:
        v = (p.get('m') or {}).get('views')
        if v is not None: pavg.setdefault(p['platform'], []).append(int(v))
    pavg = {k: sum(x) / len(x) for k, x in pavg.items()}
    small_posts = [p for p in posts if (p.get('m') or {}).get('views') is not None and int(p['m']['views']) < 0.10 * pavg[p['platform']]]
    sp = {id(p) for p in small_posts}
    # 2) تجميع على مستوى المحتوى (نفس الريل على أكتر من منصة)
    agg = {}
    for p in posts:
        m = p.get('m') or {}
        if id(p) in sp or m.get('views') is None: continue
        a = agg.setdefault(p['cid'], {'cid': p['cid'], 'platforms': [], 'views': 0, 'shares': 0, 'saves': 0, 'comments': 0, 'likes': 0,
                                      'completion': [], 'at_utc': p.get('at_utc'), 'urls': [], 'missing': set()})
        a['platforms'].append(p['platform']); a['urls'].append(p['url'])
        a['at_utc'] = min(a['at_utc'] or p.get('at_utc'), p.get('at_utc') or a['at_utc'])
        a['views'] += int(m['views'])
        for k in ('shares', 'saves', 'comments', 'likes'):
            if m.get(k) is None: a['missing'].add(f"{k}@{p['platform']}")
            else: a[k] += int(m[k])
        if m.get('completion') is not None: a['completion'].append((m['completion'], int(m['views'])))
    rows = list(agg.values())
    no_views = sorted({p['cid'] for p in posts if (p.get('m') or {}).get('views') is None} - set(agg))
    avg = sum(a['views'] for a in rows) / len(rows) if rows else 0
    for a in rows:
        a['platforms'] = sorted(a['platforms'])
        a['base'] = sum(W[k] * a[k] for k in W) / a['views'] * 1000 if a['views'] else 0
        if a['completion']:
            c = sum(x * w for x, w in a['completion']) / max(1, sum(w for _, w in a['completion']))
            a['completion_w'] = round(c, 4); a['score'] = a['base'] * (0.5 + c)
        else:
            a['completion_w'] = None; a['score'] = a['base']
        a['missing'] = sorted(a['missing'])
    # 3) المقارنة بين محتوى نزل على نفس المنصات بس (التفاعل على يوتيوب أعلى بكتير من فيسبوك، فالخلط بيطلّع فايزين وهميين)
    from collections import Counter
    sig = Counter('+'.join(a['platforms']) for a in rows).most_common(1)
    pool_sig = sig[0][0] if sig else ''
    for a in rows: a['small'] = a['views'] == 0
    ranked = sorted([a for a in rows if '+'.join(a['platforms']) == pool_sig and not a['small']], key=lambda a: (-a['score'], -a['views']))
    other = [a['cid'] for a in rows if '+'.join(a['platforms']) != pool_sig]
    for i, a in enumerate(ranked, 1): a['rank'] = i
    top, bottom = ranked[:3], ranked[-3:][::-1] if len(ranked) >= 6 else ranked[3:][::-1]
    for a in top + bottom: a['meta'] = meta_of(a['cid'])
    first = d.get('first_post_utc')
    days_pub = (dt.datetime.fromisoformat(d['taken_utc'].replace('Z', '+00:00')) - dt.datetime.fromisoformat(first + '+00:00')).days if first else 0
    baseline_only = len(ranked) < 10 or days_pub < 7
    # فحص «البوستات بتوصل؟»
    views = sorted(a['views'] for a in rows)
    med = views[len(views) // 2] if views else 0
    plat = {}
    for p in posts:
        v = (p.get('m') or {}).get('views')
        s = plat.setdefault(p['platform'], {'posts': 0, 'with_views': 0, 'views': 0, 'zero': 0, 'not_public': 0})
        s['posts'] += 1
        if v is not None: s['with_views'] += 1; s['views'] += int(v); s['zero'] += int(v) == 0
        if p.get('privacy') not in (None, 'public', 'EVERYONE'): s['not_public'] += 1
    res = {'date': date, 'taken_utc': d['taken_utc'], 'window_utc': d['window_utc'], 'days_publishing': days_pub,
           'baseline_only': baseline_only, 'avg_views': round(avg, 1), 'median_views': med,
           'n_posts': len(d['posts']), 'n_failed': len(d['posts']) - len(posts), 'n_content_scored': len(rows), 'n_ranked': len(ranked),
           'n_excluded_small': len(small_posts), 'small_posts': [f"{p['cid']}@{p['platform']}={p['m']['views']}" for p in small_posts],
           'platform_avg_views': {k: round(x, 1) for k, x in pavg.items()}, 'pool': pool_sig, 'outside_pool': other,
           'no_views': no_views, 'interactions_total': {k: sum(a[k] for a in rows) for k in ('shares', 'comments', 'likes')},
           'platforms': plat, 'errors': d.get('errors', {}), 'delivery': d.get('delivery', {}),
           'top': top, 'bottom': bottom, 'ranked': [{k: a[k] for k in ('rank', 'cid', 'score', 'views', 'shares', 'comments', 'likes', 'platforms')} for a in ranked]}
    res = json.loads(json.dumps(res, ensure_ascii=False, default=lambda o: sorted(o) if isinstance(o, set) else str(o)))
    (OUT / f'{date}.json').write_text(json.dumps(res, ensure_ascii=False, indent=1))
    md = OUT / f'{date}.md'
    keep = ''  # التحليل اللي اتكتب بإيد Claude بعد العلامة دي مايتمسحش لو الأرقام اتعادت
    if md.exists() and MARK in md.read_text():
        keep = md.read_text().split(MARK, 1)[1]
    md.write_text(report(res) + '\n' + MARK + keep)
    print('SCORE', date, 'ranked', len(ranked), 'baseline_only', baseline_only, 'top', [(a['cid'], round(a['score'], 2)) for a in top])
    return res


def report(r):
    L = [f"# النجاح يتعاد — {r['date']}", '',
         f"- اللقطة: {r['taken_utc']} UTC. النافذة: النشر بين {r['window_utc'][0]} و{r['window_utc'][1]} UTC (آخر 14 يوم، وعمر البوست ≥ 72 ساعة).",
         f"- البوستات: {r['n_posts']} (فشل سحبها {r['n_failed']}). بوستات اتشالت لأنها تحت 10% من متوسط منصتها: {r['n_excluded_small']} ({', '.join(r['small_posts'])}).",
         f"- متوسط المشاهدات لكل منصة: {r['platform_avg_views']}. محتوى ليه مشاهدات: {r['n_content_scored']}، والمقارنة بين المحتوى اللي نزل على نفس المنصات ({r['pool']}): {r['n_ranked']}.",
         f"- برّه المقارنة لأنه نزل على منصات مختلفة: {', '.join(r['outside_pool']) or '—'}.",
         f"- مجموع التفاعل في المقارنة: {r['interactions_total']}. متوسط المشاهدات للمحتوى {r['avg_views']}، والوسيط {r['median_views']}.",
         f"- أيام النشر من أول بوست: {r['days_publishing']}. {'⚠️ خط أساس بس (أقل من 10 بوستات أو أقل من 7 أيام).' if r['baseline_only'] else 'مقارنة حقيقية.'}",
         '- النقاط = (مشاركة×3 + حفظ×2 + تعليق×1.5 + لايك×0.5) ÷ المشاهدات × 1000 (+ × (0.5+الإكمال) لو متاح). الكود: `ci/success_repeat.py`.', '',
         '## المنصات', '| المنصة | بوستات | بمشاهدات | مجموع المشاهدات | صفر مشاهدة | مش Public |', '|---|---|---|---|---|---|']
    for k, s in r['platforms'].items():
        L.append(f"| {k} | {s['posts']} | {s['with_views']} | {s['views']} | {s['zero']} | {s['not_public']} |")
    if r['errors']:
        L += ['', '## أخطاء السحب (الناقص بيتحسب صفر ويتكتب)'] + [f"- {k}: {str(v)[:160]}" for k, v in r['errors'].items()]
    for name, xs in (('أعلى 3', r['top']), ('أوطى 3', r['bottom'])):
        L += ['', f'## {name}', '| # | المحتوى | النقاط | مشاهدات | مشاركة | تعليق | لايك | المنصات | ناقص |', '|---|---|---|---|---|---|---|---|---|']
        for a in xs:
            L.append(f"| {a['rank']} | {a['cid']} «{(a.get('meta') or {}).get('title') or ''}» | {a['score']:.2f} | {a['views']} | {a['shares']} | {a['comments']} | {a['likes']} | {'+'.join(a['platforms'])} | {', '.join(a['missing'])} |")
    L += ['', '## الترتيب كامل', '| # | المحتوى | النقاط | مشاهدات |', '|---|---|---|---|']
    L += [f"| {a['rank']} | {a['cid']} | {a['score']:.2f} | {a['views']} |" for a in r['ranked']]
    if r['no_views']:
        L += ['', f"برّه الترتيب لأن المشاهدات مش متاحة من الـ API (كاروسيل/إنستجرام): {', '.join(r['no_views'])}"]
    return '\n'.join(L) + '\n'


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'score'
    if cmd == 'collect': collect()
    elif cmd == 'all': score(collect())
    else: score(sys.argv[2] if len(sys.argv) > 2 else None)
