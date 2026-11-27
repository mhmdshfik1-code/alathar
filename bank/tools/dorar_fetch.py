"""سحب نتايج البحث من الدرر السنية (الموسوعة الحديثية) وحفظ الصفحة الخام.
الاستخدام: python3 -I dorar_fetch.py topics.json raw/
محتاج شبكة فيها dorar.net. ممنوع أي نص من الذاكرة: كل حاجة من HTML الصفحة نفسها."""
import json, sys, time, hashlib, pathlib, urllib.parse, urllib.request
from bs4 import BeautifulSoup
UA = {'User-Agent': 'Mozilla/5.0 (research; athar-bank)'}
SEARCH = 'https://dorar.net/hadith/search?q={q}&st=p'   # st=p: بحث بأي ترتيب للكلمات
API = 'https://dorar.net/dorar_api.json?skey={q}'
LABELS = {'الراوي': 'narrator', 'المحدث': 'muhaddith', 'المصدر': 'book',
          'الصفحة أو الرقم': 'number', 'خلاصة حكم المحدث': 'grade'}

def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8', 'replace')

def parse_blocks(html):
    """كل نتيجة = div.hadith (النص) + div.hadith-info (البيانات). بيرجع list of dict."""
    soup = BeautifulSoup(html, 'html.parser')
    out = []
    for h in soup.select('div.hadith'):
        info = h.find_next_sibling('div', class_='hadith-info')
        if not info:
            continue
        rec = {'text': h.get_text(' ', strip=True)}
        # إزالة الترقيم "1 - " من أول النص لو موجود
        import re
        rec['text'] = re.sub(r'^\s*\d+\s*-\s*', '', rec['text'])
        for sub in info.select('span.info-subtitle'):
            key = sub.get_text(strip=True).rstrip(':').strip()
            val = []
            for sib in sub.next_siblings:
                if getattr(sib, 'name', None) == 'span' and 'info-subtitle' in (sib.get('class') or []):
                    break
                val.append(sib.get_text(' ', strip=True) if hasattr(sib, 'get_text') else str(sib))
            if key in LABELS:
                rec[LABELS[key]] = ' '.join(v for v in val if v.strip()).strip(' |')
        link = None
        for a in info.find_all('a', href=True):
            if '/h/' in a['href']:
                link = urllib.parse.urljoin('https://dorar.net', a['href'].split('?')[0]); break
        rec['source_url'] = link
        out.append(rec)
    return out

def search(q):
    url = SEARCH.format(q=urllib.parse.quote(q))
    try:
        html = get(url); recs = parse_blocks(html)
        if recs: return url, html, recs
    except Exception as e:
        print('search page failed', e, file=sys.stderr)
    url = API.format(q=urllib.parse.quote(q))
    data = json.loads(get(url)); html = data['ahadith']['result']
    return url, html, parse_blocks(html)

def main(topics_path, raw_dir):
    raw = pathlib.Path(raw_dir); raw.mkdir(parents=True, exist_ok=True)
    topics = json.load(open(topics_path))
    cands = []
    for s in topics['series']:
        for t in s['topics']:
            for kw in t['keywords']:
                url, html, recs = search(kw)
                h = hashlib.sha1(url.encode()).hexdigest()[:12]
                (raw / f'search_{h}.html').write_text(html)
                for r in recs:
                    r.update(series=s['name'], series_id=s['id'], topic=t['topic'], topic_id=t['id'],
                             search_url=url, raw_file=f'raw/search_{h}.html')
                    cands.append(r)
                time.sleep(1.5)
    json.dump(cands, open(raw / 'candidates.json', 'w'), ensure_ascii=False, indent=1)
    print(len(cands), 'candidates')

if __name__ == '__main__':
    main(*sys.argv[1:3])
