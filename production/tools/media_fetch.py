"""جلب صور/خرايط مرخّصة من Wikimedia Commons + تسجيلها في rules/licenses/images.csv (قواعد legal_review بند 4).
مسموح: Public domain و CC0 و CC BY (من غير SA ومن غير NC). ممنوع: الحرمين والأقصى من Commons (مفيش حرية بانوراما).
كل صورة بتنزل بحالة review=pending، ومابتتستخدمش غير بعد مراجعة بالعين: مفيش وشوش/بشر واضحين، ومفيش حدود دول حالية.
الاستخدام:
  python3 media_fetch.py search "query" [n]      ← يطبع المرشحين المسموحين
  python3 media_fetch.py get "File:Name.jpg" slug "الموضوع"
  python3 media_fetch.py approve slug           ← بعد المراجعة بالعين"""
import csv, json, re, sys, datetime, pathlib, urllib.parse, urllib.request, urllib.error
UA = 'AtharProductionTool/1.0 (media licensing check)'
API = 'https://commons.wikimedia.org/w/api.php'
MEDIA = pathlib.Path('/mnt/project-files/media/licensed')
CSV = pathlib.Path('/mnt/project-files/rules/licenses/images.csv')
SNAP = pathlib.Path('/mnt/project-files/rules/licenses/snapshots')
OK = re.compile(r'^(public domain|pd.*|cc0.*|cc by \d(\.\d)?( [a-z]+)?)$', re.I)
BANNED = re.compile(r'kaaba|kaba|ka\'ba|masjid al-haram|haram|mecca|makkah|medina|madinah|nabawi|aqsa|dome of the rock|qubbat', re.I)

def _open(url, tries=15):
    """ويكيميديا بتحدد عدد الطلبات من عنوان السحابة المشترك؛ بنحترم Retry-After."""
    import time
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=180)
        except urllib.error.HTTPError as e:
            if e.code != 429 or i == tries - 1: raise
            time.sleep(int(e.headers.get('Retry-After') or 30) + 3)

def api(**p):
    p.update(format='json')
    return json.load(_open(API + '?' + urllib.parse.urlencode(p)))

def info(titles, width=2400):
    d = api(action='query', titles=titles, prop='imageinfo', iiprop='url|size|extmetadata', iiurlwidth=width)
    return list(d['query']['pages'].values())

def allowed(p):
    ii = p['imageinfo'][0]; m = ii.get('extmetadata', {})
    lic = re.sub('<[^>]+>', '', m.get('LicenseShortName', {}).get('value', '')).strip()
    if BANNED.search(p['title']): return False, lic, 'الحرمين/الأقصى ممنوعين من Commons'
    if not OK.match(lic) or 'sa' in lic.lower().split(): return False, lic, 'ترخيص مش مسموح'
    return True, lic, ''

def search(q, n=10):
    d = api(action='query', generator='search', gsrnamespace=6, gsrsearch=q + ' filetype:bitmap', gsrlimit=n, prop='imageinfo',
            iiprop='url|size|extmetadata', iiurlwidth=400)
    for p in d.get('query', {}).get('pages', {}).values():
        ok, lic, why = allowed(p); ii = p['imageinfo'][0]
        print(('✅' if ok else '❌'), p['title'], ii['width'], 'x', ii['height'], '|', lic, '|', why, '|', ii.get('thumburl'))

def get(title, slug, subject):
    p = info(title)[0]; ok, lic, why = allowed(p)
    if not ok: raise SystemExit(f'مرفوض: {why} ({lic})')
    ii = p['imageinfo'][0]; m = ii['extmetadata']
    url = ii['url']  # الأصل من upload.wikimedia.org، وبنصغّره هنا لـ 3000 بكسل
    out = MEDIA / f'{slug}.jpg'
    import io
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(io.BytesIO(_open(url).read())).convert('RGB'); im.thumbnail((3000, 3000)); im.save(out, quality=90)
    today = datetime.date.today().isoformat()
    snap = SNAP / f'{slug}.json'
    snap.write_text(json.dumps({'title': p['title'], 'page': ii.get('descriptionurl'), 'license': lic,
                                'license_url': m.get('LicenseUrl', {}).get('value', ''),
                                'artist': re.sub('<[^>]+>', '', m.get('Artist', {}).get('value', '')).strip(),
                                'credit': re.sub('<[^>]+>', '', m.get('Credit', {}).get('value', '')).strip(),
                                'retrieved': today, 'extmetadata': m}, ensure_ascii=False, indent=1))
    with CSV.open('a', newline='') as f:
        csv.writer(f).writerow([ii.get('descriptionurl'), re.sub('<[^>]+>', '', m.get('Artist', {}).get('value', '')).strip()[:120],
                                'Wikimedia Commons', m.get('LicenseUrl', {}).get('value', '') or lic, today,
                                str(snap.relative_to('/mnt/project-files')), subject,
                                f'license={lic}; file={out.name}; review=pending'])
    print(out, lic)

def approve(slug):
    rows = list(csv.reader(CSV.open()))
    for r in rows[1:]:
        if f'file={slug}.' in r[-1]: r[-1] = r[-1].replace('review=pending', f'review=ok {datetime.date.today()} (مفيش وشوش/بشر، مفيش حدود حالية)')
    csv.writer(CSV.open('w', newline='')).writerows(rows); print('ok', slug)

if __name__ == '__main__' and sys.argv[1] in ('search', 'get', 'approve'):
    a = sys.argv[1:]
    {'search': lambda: search(a[1], int(a[2]) if len(a) > 2 else 10), 'get': lambda: get(a[1], a[2], a[3]),
     'approve': lambda: approve(a[1])}[a[0]]()

# ---------- مكتبة الكونجرس + ناسا (اختيار محمد 2026-11-26) ----------
def _log(url, artist, platform, lic_url, slug, subject, lic, meta):
    today = datetime.date.today().isoformat(); snap = SNAP / f'{slug}.json'
    snap.write_text(json.dumps({'page': url, 'license': lic, 'artist': artist, 'retrieved': today, 'meta': meta}, ensure_ascii=False, indent=1))
    with CSV.open('a', newline='') as f:
        csv.writer(f).writerow([url, artist[:120], platform, lic_url, today, str(snap.relative_to('/mnt/project-files')), subject,
                                f'license={lic}; file={slug}.jpg; review=pending'])

def _save(url, slug):
    import io
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(io.BytesIO(_open(url).read())).convert('RGB'); im.thumbnail((3000, 3000)); im.save(MEDIA / f'{slug}.jpg', quality=90)
    return MEDIA / f'{slug}.jpg'

def loc_search(q, n=10):
    d = json.load(_open('https://www.loc.gov/maps/?' + urllib.parse.urlencode({'q': q, 'fo': 'json', 'c': n, 'fa': 'online-format:image'})))
    for r in d['results']:
        print(r.get('id'), '|', r.get('title', '')[:80], '|', r.get('date'))

def loc_get(item_url, slug, subject):
    item_url = item_url.replace('http://', 'https://'); d = json.load(_open(item_url.rstrip('/') + '/?fo=json'))
    it = d['item']; rights = ' '.join(it.get('rights_advisory') or it.get('rights') or [])
    if not re.search(r'no known restrictions|public domain|unaware of any copyright or other restrictions|free to use and reuse', rights, re.I):
        raise SystemExit(f'مرفوض: الحقوق مش واضحة: {rights[:200]}')
    iiif = [u for u in d.get('resources', [{}])[0].get('files', [[]])[0] if u.get('mimetype') == 'image/jpeg'] if d.get('resources') else []
    url = (d.get('item', {}).get('image_url') or [])
    src = max(iiif, key=lambda u: u.get('width', 0))['url'] if iiif else url[-1]
    out = _save(src.replace('http://', 'https://'), slug)
    _log(item_url, ', '.join(it.get('contributor_names', [])[:2]) or 'Library of Congress', 'Library of Congress',
         'https://www.loc.gov/legal/', slug, subject, 'No known restrictions (LoC)', {'rights': rights, 'title': it.get('title'), 'date': it.get('date')})
    print(out, rights[:100])

def nasa_search(q, n=10):
    d = json.load(_open('https://images-api.nasa.gov/search?' + urllib.parse.urlencode({'q': q, 'media_type': 'image'})))
    for it in d['collection']['items'][:n]:
        m = it['data'][0]; print(m['nasa_id'], '|', m['title'][:70], '|', m.get('center'), '|', (m.get('secondary_creator') or '')[:40])

def nasa_get(nasa_id, slug, subject):
    d = json.load(_open(f'https://images-api.nasa.gov/search?nasa_id={urllib.parse.quote(nasa_id)}'))
    m = d['collection']['items'][0]['data'][0]
    if m.get('secondary_creator') and 'nasa' not in m['secondary_creator'].lower():
        raise SystemExit(f'مرفوض: فيه صاحب حقوق تاني: {m["secondary_creator"]}')
    files = json.load(_open(d['collection']['items'][0]['href']))
    jpg = [u for u in files if re.search(r'~(orig|large)\.jpg$', u)]
    out = _save(sorted(jpg)[-1].replace('http://', 'https://'), slug)
    _log(f'https://images.nasa.gov/details/{nasa_id}', m.get('photographer') or m.get('center') or 'NASA', 'NASA Image Library',
         'https://www.nasa.gov/nasa-brand-center/images-and-media/', slug, subject, 'NASA media (not copyrighted, no endorsement)',
         {'title': m['title'], 'center': m.get('center'), 'date': m.get('date_created')})
    print(out)

if __name__ == '__main__' and sys.argv[1] in ('loc-search', 'loc-get', 'nasa-search', 'nasa-get'):
    a = sys.argv[1:]
    {'loc-search': lambda: loc_search(a[1]), 'loc-get': lambda: loc_get(a[1], a[2], a[3]),
     'nasa-search': lambda: nasa_search(a[1]), 'nasa-get': lambda: nasa_get(a[1], a[2], a[3])}[a[0]]()
