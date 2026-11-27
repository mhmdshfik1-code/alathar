"""سحب كتب كاملة من الصحيحين بالترتيب (مش بالبحث): كل حديث مسند مرفوع في المدى، والموضوع = عنوان الباب من الصفحة نفسها.
نفس قواعد shamela_fetch (الصحابي من صفحة الراوي، التشكيل، إحالات مثله/نحوه برّه).
الاستخدام: python3 -I shamela_crawl.py ../raw/candidates_crawl.json"""
import json, re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from bs4 import BeautifulSoup
from arabic import norm, has_tashkeel
from shamela_common import BOOK_NAME, EDITION, BASE, DIG, page, nass_html
from shamela_fetch import extract, continuation, in_muqaddima
PG = re.compile(r'⦗[^⦘]*⦘')
RANGES = [  # (which, book, from, to, series_id, series)
    ('bukhari', 1681, 7048, 7136, 'S6', 'الفتن وأشراط الساعة (كتاب الفتن)'),
    ('bukhari', 1681, 6519, 6593, 'S5', 'اليوم الآخر'),
    ('bukhari', 1681, 3326, 3488, 'S2', 'قصص الأمم السابقة'),
    ('muslim', 711, 2880, 2955, 'S6', 'الفتن وأشراط الساعة (كتاب الفتن)'),
]
def nums(which, txt):
    pat = r'^([٠-٩0-9]+)\s*-\s' if which == 'bukhari' else r'^[٠-٩0-9]+\s*-\s*\(([٠-٩0-9]+)\)'
    m = re.match(pat, txt); return int(m.group(1).translate(DIG)) if m else None
def paras(book, pid):
    try: h = page(book, pid)
    except Exception: return None
    soup = BeautifulSoup(nass_html(h), 'html.parser')
    out = []
    for p in soup.find_all('p'):
        for a in p.select('a.btn_tag'): a.decompose()
        anc = p.find('span', class_='anchor')
        out.append((p, anc.get('id') if anc else None, re.sub(r'\s+', ' ', p.get_text()).strip()))
    return out
def page_nums(which, book, pid):
    ps = paras(book, pid)
    if ps is None: return None
    return [n for n in (nums(which, t) for _, _, t in ps) if n]
def locate(which, book, target, lo=1, hi=11300):
    """أول صفحة فيها رقم >= target (بحث ثنائي، والصفحات اللي من غير أرقام بنكمل بعدها)."""
    while lo < hi:
        mid = (lo + hi) // 2; k = mid; ns = []
        while not ns and k < hi:
            ns = page_nums(which, book, k); k += 1
            if ns is None: break
        if not ns or max(ns) >= target: hi = mid
        else: lo = k
    return max(1, lo - 2)
def main(outp):
    cands, rejects = [], []
    for which, book, a, b, sid, sname in RANGES:
        pid = locate(which, book, a); bab = None; babn = 0; misses = 0
        while misses < 40:
            ps = paras(book, pid)
            if ps is None: break
            if not ps: misses += 1; pid += 1; continue
            last = None
            for i, (p, anc, txt) in enumerate(ps):
                if re.match(r'^\(?\s*بَابُ?|^\(?\s*باب', txt):
                    bab = re.sub(r'\s+', ' ', txt)[:120]; babn += 1; continue
                n = nums(which, txt)
                if not n: continue
                last = n
                if n < a or n > b: continue
                if which == 'muslim' and in_muqaddima(page(book, pid)): continue
                # الفقرة + الفقرات اللي بعدها من غير رقم (الحديث ممكن يتقسم على كذا فقرة)
                j = i + 1; parts = [txt]; plist = [p]
                while j < len(ps) and not nums(which, ps[j][2]) and not re.match(r'^\(?\s*بَاب|^\(?\s*باب', ps[j][2]):
                    parts.append(ps[j][2]); plist.append(ps[j][0]); j += 1
                full = PG.sub(' ', ' '.join(parts)); full = re.sub(r'\s+', ' ', full).strip()
                body = re.sub(r'^[٠-٩0-9]+\s*-\s*(\([٠-٩0-9]+\)\s*)?', '', full)
                links = [(x.get_text().strip(' :،,'), x['href'].rstrip('/').split('/')[-1]) for q in plist for x in q.find_all('a', href=re.compile(r'/narrator/\d+'))]
                joined = False
                if body.count('«') > body.count('»') and j == len(ps):
                    nxt = continuation(book, pid)
                    if nxt: body += ' ' + PG.sub(' ', nxt); body = re.sub(r'\s+', ' ', body); joined = True
                txt = full
                base = {'topic': bab or sname, 'topic_id': f'{sid}-B{which[0]}{babn:03d}', 'topic_source': 'bab',
                        'series': sname, 'series_id': sid, 'book': BOOK_NAME[which], 'which': which,
                        'edition': EDITION[book], 'number': str(n), 'juz': None, 'page': None,
                        'source_url': f'{BASE}/book/{book}/{pid}' + (f'#{anc}' if anc else ''), 'keyword': None}
                rec, why = extract(links, body)
                if not rec: rejects.append({**base, 'reason': why, 'example': body[:90]}); continue
                if has_tashkeel(rec['text']) < 0.5: rejects.append({**base, 'reason': 'مش مشكول كفاية'}); continue
                rec['spans_next_page'] = joined
                cands.append({**base, **rec, 'full_paragraph': txt})
            if last and last > b: break
            misses = 0 if last else misses + 1
            pid += 1
        print(sname, which, len(cands), file=sys.stderr, flush=True)
    json.dump(cands, open(outp, 'w'), ensure_ascii=False, indent=1)
    json.dump(rejects, open(outp.replace('.json', '_rejects.json'), 'w'), ensure_ascii=False, indent=1)
    print(len(cands), 'candidates,', len(rejects), 'rejected')
EXTRA = [('bukhari', 1681, 3589, 3640, 'S6', 'الفتن وأشراط الساعة (علامات النبوة)'),
         ('bukhari', 1681, 6500, 6518, 'S5', 'اليوم الآخر'),
         ('bukhari', 1681, 3240, 3272, 'S5', 'اليوم الآخر')]
EXTRA2 = [('muslim', 711, 2786, 2821, 'S5', 'اليوم الآخر'),
          ('muslim', 711, 2822, 2879, 'S5', 'اليوم الآخر'),
          ('bukhari', 1681, 7437, 7440, 'S5', 'اليوم الآخر')]
EXTRA3 = [('muslim', 711, 182, 220, 'S5', 'اليوم الآخر'),
          ('bukhari', 1681, 7509, 7510, 'S5', 'اليوم الآخر'),
          ('bukhari', 1681, 3641, 3648, 'S6', 'الفتن وأشراط الساعة (علامات النبوة)')]
EXTRA4 = [('bukhari', 1681, 3653, 3694, 'S7', 'الخلفاء الراشدين'),   # فضائل أبي بكر وعمر (2026-11-27)
          ('muslim', 711, 2381, 2399, 'S7', 'الخلفاء الراشدين')]
EXTRA5 = [('bukhari', 1681, 3695, 3707, 'S7', 'الخلفاء الراشدين'),   # فضائل عثمان وعلي (2026-11-27)
          ('muslim', 711, 2401, 2404, 'S7', 'الخلفاء الراشدين')]
EXTRA6 = [('muslim', 711, 2896, 2925, 'S3', 'الملاحم الكبرى وفتح القسطنطينية'),   # 2026-11-27 توسيع الملاحم
          ('bukhari', 1681, 2924, 2933, 'S3', 'الملاحم الكبرى وفتح القسطنطينية')]
EXTRA7 = [('muslim', 711, 2926, 2955, 'S4', 'أشراط الساعة الكبرى'),   # 2026-11-27 توسيع الأشراط الكبرى
          ('muslim', 711, 155, 160, 'S4', 'أشراط الساعة الكبرى'),
          ('bukhari', 1681, 4635, 4636, 'S4', 'أشراط الساعة الكبرى'),
          ('bukhari', 1681, 6506, 6506, 'S4', 'أشراط الساعة الكبرى')]
if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == 'extra7': RANGES[:] = EXTRA7
    if len(sys.argv) > 2 and sys.argv[2] == 'extra6': RANGES[:] = EXTRA6
    if len(sys.argv) > 2 and sys.argv[2] == 'extra5': RANGES[:] = EXTRA5
    if len(sys.argv) > 2 and sys.argv[2] == 'extra4': RANGES[:] = EXTRA4
    if len(sys.argv) > 2 and sys.argv[2] == 'extra3': RANGES[:] = EXTRA3
    if len(sys.argv) > 2 and sys.argv[2] == 'extra2': RANGES[:] = EXTRA2
    if len(sys.argv) > 2 and sys.argv[2] == 'extra': RANGES[:] = EXTRA
    main(sys.argv[1])
