"""السحب الأول من الشاملة (الصحيحين بس). بيبحث بكلمات topics.json في طبعة أساسية لكل كتاب،
ويقرا صفحة الحديث بـ BeautifulSoup، ويطلع الحديث المسند المرفوع بس.
الاستخدام: python3 -I shamela_fetch.py ../topics.json ../raw/candidates_shamela.json"""
import json, re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from bs4 import BeautifulSoup
from arabic import norm, has_tashkeel
from relevance import phrase_in
from shamela_common import PRIMARY, BOOK_NAME, EDITION, BASE, DIG, search, page, nass_html, is_sahabi

def _rx(words): return re.compile('(' + '|'.join(re.escape(norm(w)) for w in words) + ')')
CUE = _rx(['رسول الله', 'النبي', 'صلى الله عليه وسلم'])
TAIL = _rx(['مثله', 'بمثله', 'نحوه', 'بنحوه', 'بهذا الإسناد', 'بإسناده', 'بمعناه', 'معناه', 'فذكر', 'الحديث'])
FNMARK = re.compile(r'\s*\([٠-٩0-9]{1,2}\)')
ISNAD = _rx(['حدثنا', 'حدثني', 'أخبرنا', 'أخبرني'])

def paragraphs(t, which):
    soup = BeautifulSoup(nass_html(t), 'html.parser')
    for p in soup.find_all('p'):
        for a in p.select('a.btn_tag'): a.decompose()
        txt = re.sub(r'\s+', ' ', p.get_text()).strip()
        anchor = p.find('span', class_='anchor')
        pid = anchor.get('id') if anchor else None
        if which == 'bukhari':
            m = re.match(r'^([٠-٩0-9]+)\s*-\s*', txt)
            num = m and m.group(1).translate(DIG)
        else:
            m = re.match(r'^([٠-٩0-9]+)\s*-\s*\(([٠-٩0-9]+)\)\s*', txt)
            num = m and m.group(2).translate(DIG)
        if not m: continue
        yield p, pid, num, txt, txt[m.end():]

def extract(links, body):
    """النص من اسم الصحابي (أقرب راوي قبل أول « صفحته في الشاملة بتقول صحابي) لآخر «». أي شك = None."""
    if body.count('«') < 1 or body.count('«') != body.count('»'): return None, 'علامات التنصيص مش متوازنة (ممكن الحديث مكمل في صفحة تانية)'
    first = body.index('«')
    pre = body[:first]
    if not ISNAD.search(norm(pre)): return None, 'مش مسند (مفيش حدثنا/أخبرنا)'
    inside = body[first:first + 90]
    if not (CUE.search(norm(pre[-150:])) or 'ﷺ' in pre[-150:] or CUE.search(norm(inside)) or 'ﷺ' in inside):
        return None, 'مش مرفوع صريح'
    after = body[body.rindex('»') + 1:]
    if TAIL.search(norm(after)): return None, 'إحالة على رواية تانية (مثله/نحوه)'
    found = []
    for nm, nid in links:
        i = pre.rfind(nm)
        if i >= 0: found.append((i, nm, nid))
    found.sort()
    comp = [f for f in found if is_sahabi(f[2])]
    if not comp: return None, 'الصحابي مش واضح من صفحة الراوي'
    start, narrator, _ = comp[-1]
    k = found.index(comp[-1])
    while k > 0 and norm(found[k][1]).startswith('و') and is_sahabi(found[k - 1][2]):   # «عن فلان وفلان قالا»
        k -= 1; start = found[k][0]; narrator = pre[start:comp[-1][0] + len(comp[-1][1])].strip(' ،,')
    if CUE.search(norm(pre[start:])) is None and 'ﷺ' not in pre[start:] and not (CUE.search(norm(inside)) or 'ﷺ' in inside):
        return None, 'مش مرفوع صريح بعد الصحابي'
    text = FNMARK.sub('', body[start:body.rindex('»') + 1]).strip()
    matn = ' '.join(re.findall(r'«([^»]*)»', text))
    if len(norm(matn).split()) < 6: return None, 'المتن قصير جداً'
    return {'text': text, 'matn': matn, 'narrator': narrator}, None

def continuation(book, pid):
    """الفقرات اللي في أول الصفحة اللي بعدها ومن غير رقم (تكملة حديث اتقطع)."""
    try: t = page(book, pid + 1)
    except Exception: return ''
    out = []
    soup = BeautifulSoup(nass_html(t), 'html.parser')
    for p in soup.find_all('p'):
        for a in p.select('a.btn_tag'): a.decompose()
        x = re.sub(r'\s+', ' ', p.get_text()).strip()
        if re.match(r'^[٠-٩0-9]+\s*-', x): break
        out.append(x)
    return ' '.join(out)

def in_muqaddima(html):
    m = re.search(r'(?s)<ol class="breadcrumb">(.*?)</ol>', html)
    return bool(m and 'مقدمة' in re.sub('<[^>]+>', ' ', m.group(1)))

def enough(ktoks, text):
    words = set(text.split())
    got = sum(1 for k in ktoks if k in words or k in text)
    return got == len(ktoks) if len(ktoks) <= 3 else got >= round(0.75 * len(ktoks))

def main(topics_path, outp):
    topics = json.load(open(topics_path))
    cands, rejects, seen = [], [], set()
    for s in topics['series']:
        for t in s['topics']:
            kws = t['keywords'] + t.get('keywords_extra', [])
            for which, book in PRIMARY.items():
                for kw in kws:
                    ktoks = norm(kw).split()
                    for hit in search(book, kw) + search(book, kw, 2):
                        if hit['footnote']: continue
                        html = page(book, hit['pid'])
                        for p, anc, num, full, body in paragraphs(html, which):
                            nb = norm(body)
                            if not enough(ktoks, nb): continue
                            if not phrase_in(kw, body): continue
                            if which == 'muslim' and in_muqaddima(html): continue
                            key = (book, num, norm(body)[:120])
                            if key in seen: continue
                            seen.add(key)
                            links = [(a.get_text().strip(' :،,«'), a['href'].rstrip('/').split('/')[-1]) for a in p.find_all('a', href=re.compile(r'/narrator/\d+'))]
                            joined = False
                            if body.count('«') > body.count('»') and p.find_next_sibling('p') is None:
                                nxt = continuation(book, hit['pid'])
                                if nxt: body = body + ' ' + nxt; joined = True
                            rec, why = extract(links, body)
                            if rec: rec['spans_next_page'] = joined
                            base = {'topic': t['topic'], 'topic_id': t['id'], 'series': s['name'], 'series_id': s['id'],
                                    'book': BOOK_NAME[which], 'which': which, 'edition': EDITION[book], 'number': num,
                                    'source_url': f'{BASE}/book/{book}/{hit["pid"]}' + (f'#{anc}' if anc else ''),
                                    'juz': hit['juz'], 'page': hit['page'], 'keyword': kw}
                            if not rec:
                                rejects.append({**base, 'reason': why, 'example': body[:90]}); continue
                            nt = norm(rec['matn'])
                            if not phrase_in(kw, rec['matn']):
                                rejects.append({**base, 'reason': 'الكلمة مش في المتن نفسه', 'example': body[:90]}); continue
                            if has_tashkeel(rec['text']) < 0.5:
                                rejects.append({**base, 'reason': 'مش مشكول كفاية', 'example': body[:90]}); continue
                            cands.append({**base, **rec, 'full_paragraph': full})
            print(t['id'], len(cands), file=sys.stderr, flush=True)
    json.dump(cands, open(outp, 'w'), ensure_ascii=False, indent=1)
    json.dump(rejects, open(outp.replace('.json', '_rejects.json'), 'w'), ensure_ascii=False, indent=1)
    print(len(cands), 'candidates,', len(rejects), 'rejected')

if __name__ == '__main__': main(*sys.argv[1:3])
