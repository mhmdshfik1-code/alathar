#!/usr/bin/env python3
"""قراية كل ريل بعد ساعة و24 و72 ساعة (الفريق v3، ARCHITECTURE §16). قراية بس من يوتيوب وفيسبوك، ومابينشرش حاجة.
كل رقم متسجل بعمره الحقيقي وقت القراية. قراية فاتت = null، ومفيش تقدير ولا حساب بين نقطتين.
  python3 v3/analyst/readings.py collect <readings.json> [--wait]   (على GitHub بس، محتاج ATHAR_VAULT_KEY)
  python3 v3/analyst/readings.py report [readings.json] [فولدر اللقطات]   (من غير مسارات: بيسحبهم من فرع القياس)"""
import datetime as dt, json, pathlib, statistics as S, subprocess, sys, tempfile, time
ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA_BRANCH = 'claude/project-thread-ppa23u'
MARKS = {'1h': (0.75, 1.75), '24h': (22, 30), '72h': (70, 84)}   # العمر المقبول بالساعات
AIM = {'1h': 1, '24h': 24, '72h': 72}
PLATS = ('youtube', 'facebook')
MAX_WAIT_MIN = 65


def is_reel(cid): return cid.startswith(('R-', 'RSV-R', 'V2-'))


def age_h(at, now): return (now - dt.datetime.fromisoformat(at)).total_seconds() / 3600


def mark_of(age): return next((m for m, (lo, hi) in MARKS.items() if lo <= age <= hi), None)


def due(pub, seen, now):
    """[(منصة، رقم، لينك، ميعاد النشر، العلامة)] للريلز اللي وقتها جه ولسه مااتقرتش."""
    out = []
    for p in PLATS:
        for cid, x in pub.get(p, {}).items():
            if not (is_reel(cid) and isinstance(x, dict) and x.get('url') and x.get('at')): continue
            m = mark_of(age_h(x['at'], now))
            if m and m not in seen.get(p, {}).get(cid, {}): out.append((p, cid, x['url'], x['at'], m))
    return out


def wait_minutes(pub, seen, now):
    """كام دقيقة لحد ما أحدث ريل يكمّل ساعة. 0 = مفيش حاجة تتستنى."""
    w = [(1 - age_h(x['at'], now)) * 60 for p in PLATS for cid, x in pub.get(p, {}).items()
         if is_reel(cid) and isinstance(x, dict) and x.get('url') and x.get('at')
         and 0 <= age_h(x['at'], now) < MARKS['1h'][0] and '1h' not in seen.get(p, {}).get(cid, {})]
    return min(max(w, default=0), MAX_WAIT_MIN)


def fetch(items):
    sys.path.insert(0, str(ROOT / 'ci'))
    got, fails = {}, []
    yt = {u.rstrip('/').rsplit('/', 1)[-1]: cid for p, cid, u, _, _ in items if p == 'youtube'}
    if yt:
        try:
            import gapi
            r, _ = gapi.api('GET', 'https://www.googleapis.com/youtube/v3/videos?part=statistics&id=' + ','.join(list(yt)[:50]))
            for it in r.get('items', []):
                s = it.get('statistics', {})
                got['youtube', yt[it['id']]] = {k: int(s[n]) for k, n in (('views', 'viewCount'), ('likes', 'likeCount'), ('comments', 'commentCount')) if n in s}
        except (SystemExit, Exception) as e: fails.append(f'youtube: {type(e).__name__}')
    fb = [(cid, u.rstrip('/').rsplit('/', 1)[-1]) for p, cid, u, _, _ in items if p == 'facebook' and '/reel/' in u]
    if fb:
        import meta
        tok = meta.vault().get('page_token')
        for cid, vid in fb:
            try:
                r = meta.call('GET', vid, {'fields': 'views', 'access_token': tok})
                if r.get('views') is not None: got['facebook', cid] = {'views': int(r['views'])}
            except (SystemExit, Exception) as e: fails.append(f'facebook {cid}: {type(e).__name__}')   # النوع بس: نص الخطأ ممكن يبقى فيه توكن
    return got, fails


def collect(path, wait=False):
    f = pathlib.Path(path); seen = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
    pub = json.loads((ROOT / 'vault' / 'published.json').read_text(encoding='utf-8'))
    now = lambda: dt.datetime.now(dt.timezone.utc)
    w = wait_minutes(pub, seen, now()) if wait else 0
    if w: print(f'مستني {w:.0f} دقيقة لحد ما الريل يكمّل ساعة', flush=True); time.sleep(w * 60 + 5)
    items = due(pub, seen, now())
    got, fails = fetch(items) if items else ({}, [])
    for p, cid, _, at, m in items:
        if (p, cid) not in got: print('⚠️ من غير رقم:', p, cid, m); continue
        row = {'age_h': round(age_h(at, now()), 2), **got[p, cid]}
        seen.setdefault(p, {}).setdefault(cid, {})[m] = row; print(p, cid, m, row)
    for x in fails: print('⚠️', x)
    if got: f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(seen, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'قرايات جديدة: {len(got)} من {len(items)}')
    return 1 if items and not got else 0


def from_snaps(folder, pub):
    """اللي فات قبل ما القارئ يشتغل: أقرب لقطة فعلية جوه نفس النافذة، بعمرها الحقيقي (من ميعاد published.json)."""
    out = {}
    for f in sorted(pathlib.Path(folder).glob('*.json')):
        d = json.loads(f.read_text(encoding='utf-8')); t = dt.datetime.fromisoformat(d['taken_utc'].replace('Z', '+00:00'))
        for p in PLATS:
            for cid, x in d.get(p, {}).items():
                at = (pub.get(p, {}).get(cid) or {}).get('at')
                if not (is_reel(cid) and at and x.get('views') is not None): continue
                a = age_h(at, t); m = mark_of(a)
                if not m: continue
                old = out.setdefault(p, {}).setdefault(cid, {}).get(m)
                if not old or abs(a - AIM[m]) < abs(old['age_h'] - AIM[m]): out[p][cid][m] = {'age_h': round(a, 2), 'views': int(x['views'])}
    return out


def table(pub, seen, snaps, eps, now, days=14):
    rows = []
    for p in PLATS:
        for cid, x in pub.get(p, {}).items():
            if not (is_reel(cid) and isinstance(x, dict) and x.get('at')) or age_h(x['at'], now) > days * 24: continue
            r = {'plat': p, 'id': cid, 'at': x['at'], 'hook': (eps.get(cid) or {}).get('hook'), 'engine': (eps.get(cid) or {}).get('engine'), 'lesson': (eps.get(cid) or {}).get('reel_lesson')}
            for m in MARKS: r[m] = seen.get(p, {}).get(cid, {}).get(m) or snaps.get(p, {}).get(cid, {}).get(m)
            rows.append(r)
    return rows


def episodes():
    out = {}
    for f in [*ROOT.glob('batch/archive/*/*.json'), *ROOT.glob('batch/next/*.json')]:
        if f.stem.startswith('R-'):
            try: out[f.stem] = json.loads(f.read_text(encoding='utf-8'))
            except ValueError: pass
    return out


def report(rows):
    L = []
    for p in PLATS:
        R = [r for r in rows if r['plat'] == p]; L.append(f'\n## {p} — {len(R)} ريل في آخر 14 يوم')
        for m in MARKS:
            v = [r[m]['views'] for r in R if r[m]]; L.append(f'- {m}: ' + (f'وسيط {S.median(v):g} مشاهدة ({len(v)} ريل)' if v else 'مش متاح'))
        for name in sorted({r['lesson'] for r in R if r['lesson']}):
            a = [r['72h']['views'] for r in R if r['72h'] and r['lesson'] == name]; b = [r['72h']['views'] for r in R if r['72h'] and r['lesson'] != name]
            L.append(f'- درس «{name}»: ' + (f'وسيط 72 ساعة {S.median(a):g} ({len(a)} ريل) مقابل {S.median(b):g} ({len(b)})' if a and b else 'لسه مفيش أرقام 72 ساعة')
                     + (' ← أقل من 5 ريلز، إشارة مش حكم' if len(a) < 5 else ''))
        done = sorted((r for r in R if r['72h']), key=lambda r: -r['72h']['views'])
        for t, part in (('أعلى 3', done[:3]), ('أوطى 3', done[-3:] if len(done) >= 6 else [])):
            for r in part: L.append(f"- {t}: {r['id']} — {r['72h']['views']} مشاهدة — {r['hook'] or 'الهوك مش في الأرشيف'}")
        L += ['', '| الريل | ساعة | 24 ساعة | 72 ساعة |', '|---|---|---|---|']
        c = lambda x: f"{x['views']} (عند {x['age_h']:g} س)" if x else 'مش متاح'
        L += [f"| {r['id']}{' v3' if r['engine'] == 'v3' else ''} | {c(r['1h'])} | {c(r['24h'])} | {c(r['72h'])} |" for r in sorted(R, key=lambda r: r['at'], reverse=True)]
    return '\n'.join(L)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['collect']: sys.exit(collect(a[1], '--wait' in a))
    if a[:1] != ['report']: sys.exit(__doc__)
    if len(a) < 3:
        tmp = tempfile.mkdtemp(); subprocess.run(['git', '-C', str(ROOT), 'fetch', '-q', 'origin', DATA_BRANCH], check=True)
        t = subprocess.run(['git', '-C', str(ROOT), 'archive', 'FETCH_HEAD', 'v2/measure'], check=True, capture_output=True).stdout
        subprocess.run(['tar', '-x', '-C', tmp], input=t, check=True); a = ['report', f'{tmp}/v2/measure/readings.json', f'{tmp}/v2/measure/snapshots']
    f = pathlib.Path(a[1]); seen = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
    pub = json.loads((ROOT / 'vault' / 'published.json').read_text(encoding='utf-8'))
    now = dt.datetime.now(dt.timezone.utc)
    print(f'# قرايات الريلز — {now:%F %H:%M} UTC'); print(report(table(pub, seen, from_snaps(a[2], pub), episodes(), now)))
