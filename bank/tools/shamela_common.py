"""أدوات مشتركة للشاملة (قرار محمد 2026-11-26: الصحيحين من الشاملة لحد ما الدرر تفتح).
كل نص بيتاخد من HTML الصفحة نفسها. ممنوع أي نص من الذاكرة."""
import re, time, json, hashlib, pathlib, html as H, urllib.parse, urllib.request, urllib.error
BASE = 'https://shamela.ws'
UA = {'User-Agent': 'Mozilla/5.0 (athar-bank research)', 'X-Requested-With': 'XMLHttpRequest'}
CACHE = pathlib.Path(__file__).resolve().parent.parent / 'raw' / 'shamela'
DIG = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
# الكتب (اتأكدت 2026-11-26)
PRIMARY = {'bukhari': 1681, 'muslim': 711}      # البخاري ط السلطانية (ترقيم فؤاد عبد الباقي)، مسلم ط التركية (ترقيم عبد الباقي)
SECOND = {'bukhari': 735, 'muslim': 1727}       # طبعة تانية للمراجعة: البخاري ت البغا، مسلم ت عبد الباقي
BOOK_NAME = {'bukhari': 'صحيح البخاري', 'muslim': 'صحيح مسلم'}
EDITION = {1681: 'صحيح البخاري - ط السلطانية', 711: 'صحيح مسلم - ط التركية',
           735: 'صحيح البخاري - ت البغا', 1727: 'صحيح مسلم - ت عبد الباقي'}
SHARH = {'bukhari': (1673, 'فتح الباري بشرح البخاري - ط السلفية', 'ابن حجر العسقلاني'),
         'muslim': (1711, 'شرح النووي على مسلم', 'النووي')}
_last = [0.0]
def _wait():
    d = time.time() - _last[0]
    if d < 1.0: time.sleep(1.0 - d)
    _last[0] = time.time()
def _cached(key, fn):
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / (hashlib.sha1(key.encode()).hexdigest()[:16] + '.html')
    if p.exists() and p.stat().st_size > 200: return p.read_text()
    for i in range(3):
        try:
            _wait(); t = fn(); p.write_text(t); return t
        except urllib.error.HTTPError as e:
            if e.code == 404: break
            time.sleep(3 * (i + 1))
        except Exception:
            time.sleep(3 * (i + 1))
    raise RuntimeError('fetch failed: ' + key)
def page(book, pid):
    u = f'{BASE}/book/{book}/{pid}'
    def f():
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40) as r:
            return r.read().decode('utf-8', 'replace')
    return _cached('P' + u, f)
def search(book, term, pg=1):
    data = [('term', term), ('books[]', str(book))] + ([('page', str(pg))] if pg > 1 else [])
    body = urllib.parse.urlencode(data).encode()
    def f():
        req = urllib.request.Request(BASE + '/ajax/search', data=body, headers=UA)
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.read().decode('utf-8', 'replace')
    t = _cached(f'S{book}|{term}|{pg}', f)
    out = []
    for a in re.findall(r'(?s)<article class="srch-result">.*?</article>', t):
        m = re.search(rf'/book/{book}/(\d+)', a)
        if not m: continue
        ref = re.search(r'\(ج\s*(\d+)،\s*ص\s*(\d+)\)', a)
        out.append({'pid': int(m.group(1)), 'footnote': 'srch-footnote-badge' in a,
                    'juz': ref and ref.group(1), 'page': ref and ref.group(2),
                    'snippet': re.sub(r'\s+', ' ', H.unescape(re.sub('<[^>]+>', '', a)))})
    return out
def nass_html(t):
    m = re.search(r'(?is)<div class="nass[^"]*"[^>]*>(.*?)<div id="appended_pages"', t)
    if not m: return ''
    body = m.group(1)
    return body.split('<hr')[0]   # الهامش برّه
def plain(s):
    s = re.sub(r'(?is)<a href="#p\d+"[^>]*>.*?</a>', '', s)
    s = H.unescape(re.sub(r'<[^>]+>', '', s))
    return re.sub(r'\s+', ' ', s).strip()
_sahabi = {}
def is_sahabi(nid):
    """من صفحة الراوي في الشاملة: «طبقة رواة التقريب» أو «الرتبة عند ابن حجر» فيها صحابي/صحابية."""
    if nid in _sahabi: return _sahabi[nid]
    u = f'{BASE}/narrator/{nid}'
    def f():
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40) as r:
            return r.read().decode('utf-8', 'replace')
    try: t = plain(re.sub(r'(?is)<(script|style).*?</\1>', ' ', _cached('N' + u, f)))
    except Exception: _sahabi[nid] = False; return False
    m = re.search(r'طبقة رواة التقريب\s*:\s*(.{0,60})', t); m2 = re.search(r'الرتبة عند ابن حجر\s*:\s*(.{0,60})', t)
    seg = (m.group(1) if m else '') + ' ' + (m2.group(1) if m2 else '')
    _sahabi[nid] = bool(re.search(r'صحاب', seg))
    return _sahabi[nid]
