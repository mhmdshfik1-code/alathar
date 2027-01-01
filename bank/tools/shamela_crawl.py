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
    for rng in RANGES:
        which, book, a, b, sid, sname = rng[:6]
        # 2026-12-09: مسلم فيه إحالات بأرقام قديمة جوه الكتب (مثلاً (١٤٤) في كتاب الفتن) فالبحث الثنائي بيتلخبط؛ ممكن نحدد صفحة البداية
        pid = rng[6] if len(rng) > 6 else locate(which, book, a); bab = None; babn = 0; misses = 0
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
                links = [(x.get_text().strip(' :،,«'), x['href'].rstrip('/').split('/')[-1]) for q in plist for x in q.find_all('a', href=re.compile(r'/narrator/\d+'))]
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
S3N = 'الملاحم الكبرى وفتح القسطنطينية'; S1N = 'أشراط الساعة الصغرى'
EXTRA8B = [('muslim', 711, 2889, 2889, 'S3', S3N, 8684), ('muslim', 711, 2914, 2914, 'S3', S3N, 8754),
           ('muslim', 711, 2918, 2920, 'S3', S3N, 8766), ('muslim', 711, 1920, 1924, 'S3', S3N, 5907)]
EXTRA8 = [('muslim', 711, 2889, 2889, 'S3', S3N, 8684), ('muslim', 711, 2898, 2898, 'S3', S3N),   # 2026-12-09 توسيع الملاحم (تاني)
          ('muslim', 711, 2914, 2914, 'S3', S3N, 8754), ('muslim', 711, 2918, 2920, 'S3', S3N, 8766),
          ('muslim', 711, 1920, 1924, 'S3', S3N, 5907), ('muslim', 711, 1037, 1037, 'S3', S3N),
          ('muslim', 711, 2532, 2532, 'S3', S3N),
          ('bukhari', 1681, 3176, 3176, 'S3', S3N), ('bukhari', 1681, 3594, 3595, 'S3', S3N),
          ('bukhari', 1681, 3120, 3120, 'S3', S3N), ('bukhari', 1681, 3619, 3619, 'S3', S3N)]
EXTRA9 = [('bukhari', 1681, 59, 59, 'S1', S1N), ('bukhari', 1681, 81, 81, 'S1', S1N),   # 2026-12-09 توسيع الأشراط الصغرى
          ('bukhari', 1681, 1036, 1036, 'S1', S1N), ('bukhari', 1681, 1413, 1424, 'S1', S1N),
          ('bukhari', 1681, 6037, 6037, 'S1', S1N), ('bukhari', 1681, 6496, 6497, 'S1', S1N),
          ('bukhari', 1681, 7061, 7068, 'S1', S1N), ('bukhari', 1681, 7115, 7120, 'S1', S1N),
          ('muslim', 711, 1012, 1016, 'S1', S1N), ('muslim', 711, 2671, 2674, 'S1', S1N),
          ('muslim', 711, 2894, 2894, 'S1', S1N), ('muslim', 711, 2907, 2908, 'S1', S1N),
          ('muslim', 711, 143, 143, 'S1', S1N)]
S8N = 'السيرة النبوية'
EXTRA10 = [('bukhari', 1681, 3949, 4473, 'S8', S8N),   # 2026-12-14 توسيع التاريخ للريلز: كتاب المغازي
           ('bukhari', 1681, 3776, 3948, 'S8', S8N),   # مناقب الأنصار (الهجرة)
           ('bukhari', 1681, 3532, 3588, 'S8', S8N),   # صفة النبي ﷺ وعلامات النبوة
           ('muslim', 711, 1730, 1817, 'S8', S8N)]     # الجهاد والسير
EXTRA11 = [('muslim', 711, 2276, 2380, 'S8', S8N)]     # 2026-12-14 كتاب الفضائل (فضائل النبي ﷺ وشمائله)
S5N = 'اليوم الآخر'
EXTRA12 = [('bukhari', 1681, 6412, 6499, 'S5', S5N),   # 2026-12-23 توسيع لريلز W53: الرقاق
           ('bukhari', 1681, 2440, 2449, 'S5', S5N),   # المظالم
           ('bukhari', 1681, 1338, 1379, 'S5', S5N),   # عذاب القبر
           ('bukhari', 1681, 3190, 3239, 'S5', S5N),   # بدء الخلق
           ('bukhari', 1681, 7405, 7563, 'S5', S5N),   # التوحيد
           ('bukhari', 1681, 1591, 1597, 'S4', 'أشراط الساعة الكبرى'),
           ('bukhari', 1681, 1, 7, 'S8', S8N),         # بدء الوحي
           ('bukhari', 1681, 2782, 3090, 'S8', S8N),   # الجهاد والسير
           ('bukhari', 1681, 3649, 3775, 'S7', 'الخلفاء الراشدين'),   # فضائل الصحابة
           ('bukhari', 1681, 3489, 3531, 'S8', S8N)]   # المناقب
EXTRA13 = [('muslim', 711, 2956, 3014, 'S5', S5N),     # الزهد والرقائق
           ('muslim', 711, 2577, 2591, 'S5', S5N),     # الظلم
           ('muslim', 711, 2744, 2770, 'S5', S5N),     # التوبة
           ('muslim', 711, 2675, 2739, 'S5', S5N),     # الذكر والدعاء
           ('muslim', 711, 1363, 1399, 'S1', S1N),     # المدينة
           ('muslim', 711, 2405, 2547, 'S7', 'الخلفاء الراشدين')]     # فضائل الصحابة
EXTRA14 = [('bukhari', 1681, 1039, 1066, 'S1', S1N),   # مفاتيح الغيب، والكسوف
           ('bukhari', 1681, 1867, 1890, 'S1', S1N),   # فضائل المدينة
           ('bukhari', 1681, 4697, 4697, 'S1', S1N), ('bukhari', 1681, 7379, 7379, 'S1', S1N),
           ('bukhari', 1681, 660, 660, 'S5', S5N), ('bukhari', 1681, 136, 136, 'S5', S5N),
           ('bukhari', 1681, 1402, 1410, 'S5', S5N), ('bukhari', 1681, 3149, 3189, 'S8', S8N),
           ('muslim', 711, 244, 251, 'S5', S5N), ('muslim', 711, 804, 805, 'S5', S5N),
           ('muslim', 711, 850, 867, 'S1', S1N), ('muslim', 711, 901, 915, 'S5', S5N),
           ('muslim', 711, 2620, 2626, 'S5', S5N)]
S2N, S4N, S6N = 'قصص الأمم السابقة', 'أشراط الساعة الكبرى', 'الفتن وأشراط الساعة (كتاب الفتن)'
EXTRA15 = [('bukhari', 1681, 7048, 7136, 'S6', S6N), ('muslim', 711, 2880, 2955, 'S6', S6N),   # 2026-12-24 حصر كامل: الفتن والأشراط
           ('bukhari', 1681, 3571, 3648, 'S6', 'الفتن وأشراط الساعة (علامات النبوة)'),
           ('muslim', 711, 155, 160, 'S4', S4N), ('muslim', 711, 2669, 2674, 'S1', S1N), ('muslim', 711, 2532, 2536, 'S3', S3N),
           ('muslim', 711, 1920, 1925, 'S3', S3N), ('muslim', 711, 1843, 1857, 'S6', S6N), ('muslim', 711, 141, 149, 'S6', S6N),
           ('bukhari', 1681, 7311, 7320, 'S1', S1N), ('bukhari', 1681, 2924, 2929, 'S3', S3N), ('bukhari', 1681, 2118, 2118, 'S3', S3N),
           ('bukhari', 1681, 3120, 3121, 'S3', S3N), ('bukhari', 1681, 1876, 1882, 'S4', S4N), ('bukhari', 1681, 2222, 2222, 'S4', S4N)]
EXTRA16 = [('bukhari', 1681, 3326, 3488, 'S2', S2N), ('muslim', 711, 2342, 2380, 'S2', S2N),   # 2026-12-24 قصص الأمم
           ('muslim', 711, 2742, 2743, 'S2', S2N), ('muslim', 711, 2766, 2767, 'S2', S2N), ('muslim', 711, 2963, 2964, 'S2', S2N),
           ('muslim', 711, 3005, 3005, 'S2', S2N), ('muslim', 711, 2241, 2245, 'S2', S2N), ('muslim', 711, 2550, 2550, 'S2', S2N),
           ('muslim', 711, 1720, 1720, 'S2', S2N), ('muslim', 711, 1747, 1747, 'S2', S2N), ('muslim', 711, 1560, 1562, 'S2', S2N),
           ('bukhari', 1681, 3124, 3124, 'S2', S2N), ('bukhari', 1681, 2070, 2078, 'S2', S2N), ('bukhari', 1681, 2215, 2217, 'S2', S2N),
           ('bukhari', 1681, 2272, 2272, 'S2', S2N), ('bukhari', 1681, 2291, 2291, 'S2', S2N), ('bukhari', 1681, 278, 279, 'S2', S2N),
           ('bukhari', 1681, 7506, 7508, 'S2', S2N), ('bukhari', 1681, 5189, 5189, 'S2', S2N)]
EXTRA17 = [('bukhari', 1681, n, n, s, nm) for n, s, nm in   # 2026-12-24 علامات متفرقة في أبواب تانية
           [(115, 'S6', S6N), (1126, 'S6', S6N), (1593, 'S4', S4N), (3027, 'S3', S3N), (5590, 'S1', S1N), (5231, 'S1', S1N), (2476, 'S4', S4N)]]
EXTRA17 += [('muslim', 711, n, n, s, nm) for n, s, nm in
            [(706, 'S6', S6N), (1381, 'S1', S1N), (1822, 'S3', S3N), (1918, 'S3', S3N), (2083, 'S6', S6N), (2857, 'S1', S1N), (144, 'S6', S6N), (1924, 'S4', S4N)]]
EXTRA18 = [('muslim', 711, n, n, s, nm) for n, s, nm in   # 2027-01-01 قصير للريلز (200 حرف أو أقل)
           [(1610, 'S5', S5N), (2547, 'S5', S5N), (2566, 'S5', S5N), (2568, 'S5', S5N), (2572, 'S5', S5N), (2598, 'S5', S5N)]]
EXTRA18 += [('bukhari', 1681, 6058, 6058, 'S5', S5N), ('bukhari', 1681, 6407, 6407, 'S5', S5N)]
if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == 'extra18': RANGES[:] = EXTRA18
    if len(sys.argv) > 2 and sys.argv[2] == 'extra17': RANGES[:] = EXTRA17
    if len(sys.argv) > 2 and sys.argv[2] == 'extra15': RANGES[:] = EXTRA15
    if len(sys.argv) > 2 and sys.argv[2] == 'extra16': RANGES[:] = EXTRA16
    if len(sys.argv) > 2 and sys.argv[2] == 'extra14': RANGES[:] = EXTRA14
    if len(sys.argv) > 2 and sys.argv[2] == 'extra12': RANGES[:] = EXTRA12
    if len(sys.argv) > 2 and sys.argv[2] == 'extra13': RANGES[:] = EXTRA13
    if len(sys.argv) > 2 and sys.argv[2] == 'extra10': RANGES[:] = EXTRA10
    if len(sys.argv) > 2 and sys.argv[2] == 'extra11': RANGES[:] = EXTRA11
    if len(sys.argv) > 2 and sys.argv[2] == 'extra8': RANGES[:] = EXTRA8
    if len(sys.argv) > 2 and sys.argv[2] == 'extra9': RANGES[:] = EXTRA9
    if len(sys.argv) > 2 and sys.argv[2] == 'extra8b': RANGES[:] = EXTRA8B
    if len(sys.argv) > 2 and sys.argv[2] == 'extra7': RANGES[:] = EXTRA7
    if len(sys.argv) > 2 and sys.argv[2] == 'extra6': RANGES[:] = EXTRA6
    if len(sys.argv) > 2 and sys.argv[2] == 'extra5': RANGES[:] = EXTRA5
    if len(sys.argv) > 2 and sys.argv[2] == 'extra4': RANGES[:] = EXTRA4
    if len(sys.argv) > 2 and sys.argv[2] == 'extra3': RANGES[:] = EXTRA3
    if len(sys.argv) > 2 and sys.argv[2] == 'extra2': RANGES[:] = EXTRA2
    if len(sys.argv) > 2 and sys.argv[2] == 'extra': RANGES[:] = EXTRA
    main(sys.argv[1])
