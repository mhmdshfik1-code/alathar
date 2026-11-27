"""أدوات مشتركة لبنك الروايات التاريخية. كل نص من HTML صفحة الشاملة نفسها، ممنوع الذاكرة."""
import re, time, hashlib, pathlib, html as H, urllib.request, urllib.error
BASE = 'https://shamela.ws'
UA = {'User-Agent': 'Mozilla/5.0 (athar-bank research)'}
CACHE = pathlib.Path(__file__).resolve().parent.parent / 'raw' / 'history'
DIG = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
BARZANJI = 145435   # صحيح وضعيف تاريخ الطبري - محمد بن طاهر البرزنجي
TABARI = 9783       # تاريخ الطبري = تاريخ الرسل والملوك (دار التراث)
_last = [0.0]
def fetch(book, pid):
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / f'{book}_{pid}.html'
    if p.exists() and p.stat().st_size > 500: return p.read_text()
    u = f'{BASE}/book/{book}/{pid}'
    for i in range(4):
        try:
            d = time.time() - _last[0]
            if d < 0.7: time.sleep(0.7 - d)
            _last[0] = time.time()
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40) as r:
                t = r.read().decode('utf-8', 'replace')
            p.write_text(t); return t
        except urllib.error.HTTPError as e:
            if e.code == 404: return ''
            time.sleep(3 * (i + 1))
        except Exception:
            time.sleep(3 * (i + 1))
    raise RuntimeError('fetch failed ' + u)
def page_meta(t, book):
    m = re.search(r'data-page-id="(\d+)" data-page-num="(\d+)"', t)
    starts = [int(x) for x in re.findall(rf'<li><a href="https://shamela.ws/book/{book}/(\d+)#p1">\d+</a></li>', t)]
    nums = [int(x) for x in re.findall(rf'<li><a href="https://shamela.ws/book/{book}/\d+#p1">(\d+)</a></li>', t)]
    pid = int(m.group(1)) if m else None
    # القايمة بتشيل الجزء الحالي (active)، فالجزء الناقص هو جزء الصفحة لو الصفحة بين اللي قبله واللي بعده
    st = dict(zip(nums, starts)); juz = None
    missing = [n for n in range(1, max(nums, default=0) + 2) if n not in st]
    if pid is not None:
        for n, s in sorted(st.items()):
            if s <= pid: juz = n
        if missing:
            m0 = missing[0]
            lo = st.get(m0 - 1, 0); hi = st.get(m0 + 1, 10 ** 9)
            if lo <= pid < hi and (m0 - 1 not in st or pid >= lo): juz = m0 if (m0 - 1 not in st or juz == m0 - 1) and pid < hi else juz
    return pid, (int(m.group(2)) if m else None), juz
def nass(t):
    m = re.search(r'(?is)<div class="nass[^"]*"[^>]*>(.*?)<div id="appended_pages"', t)
    if not m: return '', ''
    body = m.group(1)
    parts = body.split('<hr', 1)
    return parts[0], (parts[1] if len(parts) > 1 else '')
def paras(h):
    out = []
    for p in re.findall(r'(?is)<p[^>]*>(.*?)</p>', h):
        p = re.sub(r'(?is)<a href="#p\d+"[^>]*>.*?</a>', '', p)
        out.append(re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', '', p))).strip())
    return [x for x in out if x]
TASH = re.compile('[ؐ-ًؚ-ٰٟۖ-ۭـ]')
def norm(s):
    s = TASH.sub('', s).translate(DIG)
    s = re.sub('[أإآٱ]', 'ا', s).replace('ى', 'ي').replace('ة', 'ه')
    s = re.sub('[ئؤ]', 'ء', s)
    s = re.sub(r'[^ء-ي0-9 ]', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return re.sub(r'(?<![ء-ي])صلي الله عليه وسلم(?![ء-ي])', 'ص', s)
