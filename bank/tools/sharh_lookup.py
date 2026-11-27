"""بيدوّر على الحديث في كتاب الشرح على الشاملة ويرجّع رابط الصفحة + الجزء + الصفحة من الصفحة نفسها.
الاستخدام: python3 -I sharh_lookup.py <shamela_book_id> "<كلمات من الحديث>"
مابيختارش المقتطف لوحده: المقتطف لازم ينتقل حرفياً من الصفحة اللي رجعت، ويتراجع إنه بيشرح نفس الحديث."""
import re, sys, json, html as H, urllib.parse, urllib.request
def fetch(u):
    req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (athar-sharh)'})
    with urllib.request.urlopen(req, timeout=30) as r: return r.read().decode('utf-8', 'replace')
def page_meta(url):
    t = H.unescape(re.sub(r'<[^>]+>', ' ', fetch(url)))
    juz = re.search(r'الجزء\s*[:：]?\s*(\d+)', t); pg = re.search(r'الصفحة\s*[:：]?\s*(\d+)', t)
    title = re.search(r'<title>(.*?)</title>', fetch(url), re.S)
    return {'url': url, 'juz': juz and juz.group(1), 'page': pg and pg.group(1),
            'title': title and H.unescape(title.group(1)).strip(), 'text': re.sub(r'\s+', ' ', t)}
def search(book_id, q):
    u = f'https://shamela.ws/book/{book_id}/search?q={urllib.parse.quote(q)}'
    page = fetch(u)
    links = sorted(set(re.findall(rf'/book/{book_id}/\d+(?:#[\w-]+)?', page)))
    return u, ['https://shamela.ws' + l for l in links]
if __name__ == '__main__':
    u, links = search(sys.argv[1], sys.argv[2])
    print(json.dumps({'search_url': u, 'hits': [dict((k, v) for k, v in page_meta(l).items() if k != 'text') for l in links[:5]]},
                     ensure_ascii=False, indent=1))
