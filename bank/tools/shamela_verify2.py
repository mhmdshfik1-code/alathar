"""المراجع التاني المستقل (بند 1.2 خطوة 6) لنسخة الشاملة.
مابيستخدمش الـ cache ولا BeautifulSoup ولا نتايج السحب الأول، غير الرابط والنص المطلوب مراجعته:
1) يفتح الصفحة الأساسية من جديد ويقراها بـ regex، ويتأكد إن النص حرفياً (بعد التطبيع) في فقرة بتبدأ برقم الحديث.
2) يدوّر على المتن في طبعة تانية مستقلة (البخاري ت البغا / مسلم ت عبد الباقي) ويتأكد إن المتن والراوي موجودين،
   ولمسلم كمان إن رقم الحديث نفسه موجود.
أي فرق = «غير مطابق». الاستخدام: python3 -I shamela_verify2.py in.json out.json"""
import difflib, json, re, sys, time, datetime, pathlib, html as H, urllib.parse, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from arabic import norm
UA = {'User-Agent': 'Mozilla/5.0 (athar-verify2)', 'X-Requested-With': 'XMLHttpRequest'}
SECOND = {'صحيح البخاري': 735, 'صحيح مسلم': 1727}
AR = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')
def fetch(url, data=None):
    for i in range(4):
        try:
            time.sleep(1.0)
            req = urllib.request.Request(url, data=data, headers=UA)
            with urllib.request.urlopen(req, timeout=40) as r: return r.read().decode('utf-8', 'replace')
        except Exception:
            time.sleep(3 * (i + 1))
    raise RuntimeError('fetch failed ' + url)
def body_text(page):
    m = re.search(r'(?is)<div class="nass[^"]*"[^>]*>(.*?)<div id="appended_pages"', page)
    s = (m.group(1) if m else '').split('<hr')[0]
    paras = re.findall(r'(?is)<p[^>]*>(.*?)</p>', s)
    clean = lambda x: re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', '', re.sub(r'(?is)<a href="#p\d+".*?</a>', '', x)))).strip()
    return [clean(p) for p in paras]
def strip_fn(s): return re.sub(r'\s*\([٠-٩0-9]{1,2}\)', '', s)
def phrases(matn):
    t = norm(matn).split()
    wins = [t[i:i + 4] for i in range(0, max(1, len(t) - 3))]
    wins.sort(key=lambda w: -sum(len(x) for x in w))
    return [' '.join(w) for w in wins[:3]]
def coverage(matn, txt):
    a = norm(matn).split(); b = set(norm(txt).split())
    return sum(1 for x in a if x in b) / max(1, len(a))
def window(matn, txt):
    """أعلى تطابق للمتن بترتيب كلماته جوه نافذة واحدة (مش كلمات متفرقة في الصفحتين)."""
    a = norm(matn).split(); b = norm(txt).split(); n = int(len(a) * 1.4) + 4; best = 0
    for i in range(0, max(1, len(b) - n + 1), 5):
        seg = b[i:i + n]
        if len(set(a) & set(seg)) / len(set(a)) <= best: continue
        sm = difflib.SequenceMatcher(None, a, seg, autojunk=False)
        best = max(best, sum(x.size for x in sm.get_matching_blocks()) / len(a))
    return best
def snippets(text, pid, book2):
    """2026-12-23: صفحات كتير في طبعة البغا متنها فاضي على الموقع (الهامش بس)، والنص موجود في فهرس البحث لنفس الصفحة.
    بنجمع مقتطفات الفهرس لنفس رقم الصفحة بجمل من أول الحديث لآخره. حد التطابق نفسه (90٪)."""
    t = norm(text.replace('ﷺ', ' ')).split(); out = []
    starts = sorted(set(list(range(0, max(1, len(t) - 4), 7)) + [max(0, len(t) - 5)]))
    for i in starts:
        res = fetch('https://shamela.ws/ajax/search', urllib.parse.urlencode([('term', ' '.join(t[i:i + 5])), ('books[]', str(book2))]).encode())
        for art in re.findall(r'(?s)<article class="srch-result">.*?</article>', res):
            if 'srch-footnote-badge' in art or not re.search(rf'/book/{book2}/{pid}(?!\d)', art): continue
            x = re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', '', art))); out.append(re.split(r'ص\s*\d+\)', x, maxsplit=1)[-1])
    return ' '.join(out)
def check(r):
    probs = []
    # 1) الصفحة الأساسية
    paras = body_text(fetch(r['source_url'].split('#')[0]))
    num_ar = str(r['number']).translate(AR)
    if r['book'] == 'صحيح البخاري': start = re.compile(rf'^({num_ar}|{r["number"]})\s*-')
    else: start = re.compile(rf'^[٠-٩0-9]+\s*-\s*\(({num_ar}|{r["number"]})\)')
    PG = re.compile(r'⦗[^⦘]*⦘'); NUM = re.compile(r'^[٠-٩0-9]+\s*-')
    blocks = []
    for i, p in enumerate(paras):
        if start.match(p):
            j = i + 1; b = [p]
            while j < len(paras) and not NUM.match(paras[j]) and not re.match(r'^\(?\s*باب|^\(?\s*بَاب', paras[j]): b.append(paras[j]); j += 1
            blocks.append((re.sub(r'\s+', ' ', PG.sub(' ', ' '.join(b))), j == len(paras)))
    hit = [b for b, _ in blocks]
    at_end = bool(blocks and blocks[-1][1])
    if hit and r.get('spans_next_page') and at_end:
        u0 = r['source_url'].split('#')[0]; base, pid0 = u0.rsplit('/', 1)
        nxt = []
        for q in body_text(fetch(f'{base}/{int(pid0) + 1}')):
            if re.match(r'^[٠-٩0-9]+\s*-', q): break
            nxt.append(q)
        hit[-1] = re.sub(r'\s+', ' ', hit[-1] + ' ' + PG.sub(' ', ' '.join(nxt)))
    if not hit: probs.append('رقم الحديث مش في الصفحة')
    elif not any(norm(r['text']) in norm(strip_fn(p)) for p in hit): probs.append('النص مش مطابق للصفحة الأساسية')
    if hit and not re.search('|'.join(norm(w) for w in ['حدثنا', 'حدثني', 'أخبرنا', 'أخبرني']), norm(hit[0])): probs.append('مش مسند')
    # 2) الطبعة التانية
    book2 = SECOND.get(r['book'])
    if not book2: return probs + ['الكتاب مش من الصحيحين']
    matn = ' '.join(re.findall(r'«([^»]*)»', r['text']))
    best = (0, None)
    pages = {}; empties = 0
    def ptxt(q):
        if q not in pages: pages[q] = ' '.join(body_text(fetch(f'https://shamela.ws/book/{book2}/{q}'))) if q > 0 else ''
        return pages[q]
    for ph in phrases(matn):
        res = fetch('https://shamela.ws/ajax/search', urllib.parse.urlencode([('term', ph), ('books[]', str(book2))]).encode())
        for art in re.findall(r'(?s)<article class="srch-result">.*?</article>', res)[:6]:
            if 'srch-footnote-badge' in art: continue
            m = re.search(rf'/book/{book2}/(\d+)', art)
            if not m: continue
            pid = int(m.group(1)); u = f'https://shamela.ws/book/{book2}/{pid}'
            c = coverage(matn, ptxt(pid)); txt = ptxt(pid)
            if 0.2 <= c < 0.9:   # 2026-12-23: الحديث مقسوم على صفحتين في الطبعة التانية. نفس حد الـ 90٪، بس متتالي في نافذة بطول المتن
                for a in (pid - 1, pid):
                    both = ptxt(a) + ' ' + ptxt(a + 1); w = window(matn, both)
                    if w > c: c = w; txt = both
            if len(norm(ptxt(pid))) < 40 and empties < 2:   # صفحة متنها فاضي على الموقع
                empties += 1; x = snippets(r['text'], pid, book2); c = coverage(matn, x); txt = x
            if c > best[0]: best = (c, u, pid, txt)
            if best[0] >= 0.9: break
        if best[0] >= 0.9: break
    if best[0] < 0.9: probs.append(f'المتن مش موجود في الطبعة التانية (أعلى تطابق {best[0]:.2f})')
    else:
        u, pid, txt = best[1], best[2], best[3]
        nar = norm(r['narrator']).split()[-1]
        first = norm(r['narrator']).split()[0]   # «أنس بن مالك» ممكن تبقى «أنس» بس في الطبعة التانية
        if nar not in norm(txt) and not (first not in ('ابن', 'ابي', 'ابو', 'ابا', 'ام', 'عبد', 'بنت', 'ابيه') and first in norm(txt).split()):   # السند ممكن يبقى في آخر الصفحة اللي قبلها
            tail = ' '.join(norm(ptxt(pid - 1)).split()[-40:])
            if not (nar in tail or nar in norm(snippets(' '.join(r['text'].split()[:9]), pid - 1, book2))): probs.append('الراوي مش في الطبعة التانية')
        if r['book'] == 'صحيح مسلم':
            pat = re.compile(rf'\(\s*({num_ar}|{r["number"]})\s*\)')
            ok = bool(pat.search(txt))
            for back in (1, 2, 3):
                if ok: break
                ok = bool(pat.search(' '.join(body_text(fetch(f'https://shamela.ws/book/{book2}/{pid - back}')))))
            if not ok: probs.append('رقم مسلم مش مطابق في طبعة عبد الباقي')
    return probs, (best[1] if best[0] >= 0.9 else None), round(best[0], 3)
def main(inp, outp):
    bank = json.load(open(inp)); today = datetime.date.today().isoformat()
    for i, r in enumerate(bank):
        try:
            out = check(r)
            probs, u2, cov = out if isinstance(out, tuple) else (out, None, 0)
        except Exception as e: probs, u2, cov = [f'فشل: {e}'], None, 0
        r['verified_by_2'] = {'result': 'مطابق' if not probs else 'غير مطابق', 'problems': probs, 'on': today,
                              'second_edition_url': u2, 'second_edition_coverage': cov,
                              'method': 'فتح الصفحة من جديد + regex + مقابلة بطبعة تانية'}
        print(i, r['book'], r['number'], r['verified_by_2']['result'], probs, file=sys.stderr, flush=True)
        json.dump(bank, open(outp, 'w'), ensure_ascii=False, indent=1)
    ok = sum(1 for r in bank if r['verified_by_2']['result'] == 'مطابق')
    print(ok, 'match /', len(bank))
if __name__ == '__main__': main(*sys.argv[1:3])
