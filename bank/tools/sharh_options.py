"""كل تعليقات الشارح على حديث معيّن، علشان يتختار منها بالعين (2026-12-23).
shamela_sharh بيبدأ من البحث بجملة، فبيفوّت شرح أحاديث كتير موجود فعلاً. هنا بنوصل لصفحة الحديث في كتاب الشرح برقمه
(بحث ثنائي على الأرقام)، وبعدها نجمع كل «قوله …» لحد ما الشارح يبعد عن الرقم. نفس شروط القبول من غير تخفيف:
1) رقم الحديث نفسه لازم يكون ظاهر في كتاب الشرح (فتح الباري «N -»، النووي «[N]»).
2) المقتطف حرفي، ويبدأ بـ «قوله» ويخلص قبل «قوله»/«باب»/رقم الحديث اللي بعده، أو عند آخر نقطة لو أطول من 1500 حرف.
3) الجملة المشروحة متتالية في متن نفس الحديث (lemma_ok).  4) مش إحالة (تقدم/سيأتي شرحه).
الاستخدام:
  python3 -I sharh_options.py options in.json out.json          # بيضيف r['sharh_options']
  python3 -I sharh_options.py pick out.json picks.json final.json   # picks: {"<الكتاب>|<الرقم>|<أول المتن>": رقم الاختيار}
      أو [رقم الاختيار، "آخر جملة"] لو بعد الشرح كلام في الإسناد أو في حديث تاني: المقتطف بيقف بعد الجملة دي، ولسه حرفي."""
import json, re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from arabic import norm
from shamela_common import SHARH, page, search
from shamela_sharh import page_text, numbers_on, fill_ref, phrases
from relevance import lemma_ok, lemma_of, phrase_in, STOP
from finalize_shamela import REFER
K = re.compile(r'قَوْلُهُ|قوله|قَوْله|قَوْلُهَا|قولها')
LAST = {'bukhari': 7985, 'muslim': 4095}
AHEAD = 40
def nums_near(which, book, pid, n):
    """أرقام الصفحة المنطقية (أرقام الأبواب والحواشي الصغيرة بتتشال)."""
    return [x for x in numbers_on(which, page_text(book, pid)) if x > 0]
def find_page(which, n):
    """بحث ثنائي على رقم الحديث. أرقام الأبواب («٣٣ - باب») بتتشال: أي رقم برّه المدى اللي وصلناله مش رقم حديث."""
    book = SHARH[which][0]; lo, hi = 1, LAST[which]; vlo, vhi = 0, 10 ** 6
    while hi - lo > 6:
        mid = (lo + hi) // 2; k = mid; ns = []
        while k < min(hi, mid + 40) and not ns:
            ns = [x for x in nums_near(which, book, k, n) if x == n or (vlo <= x <= vhi and (x > 200 or n < 600))]; k += 1
        if not ns: hi = mid; continue   # مفيش أرقام في 40 صفحة = بعد آخر الكتاب أو فاضي
        if n in ns: return first(which, book, k - 1, n)
        if max(ns) > n: hi = mid; vhi = max(ns)
        else: lo = k - 1; vlo = min(ns)
    for p in range(max(1, lo - 6), hi + 8):
        if n in nums_near(which, book, p, n): return first(which, book, p, n)
    return None
def first(which, book, p, n):
    while p > 1 and n in numbers_on(which, page_text(book, p - 1)): p -= 1
    return p
def lemma(seg):
    m = re.match(r'\s*(?:قَوْلُهُ|قوله|قَوْله|قَوْلُهَا|قولها)[^(]{0,200}?\(([^)]{3,420})\)', seg)
    if m: return re.sub(r'صَلَّى اللَّهُ عَلَيْهِ وَسَلَّمَ|صلى الله عليه وسلم|\[[٠-٩0-9]+\]', ' ', m.group(1)).strip()
    return lemma_of(seg)
SALLA = {'صلي', 'الله', 'عليه', 'وسلم', 'صليالله'}
def prefix(seg, matn):
    """الجملة المشروحة لو مش أول قوس: 1) قوس تاني في أول التعليق («وفي الرواية الأخرى (…)»)، 2) من غير أقواس: أطول بداية متتالية في المتن."""
    head = seg[:420]
    for m in re.finditer(r'\(([^)]{8,300})\)', head):
        if lemma_ok(m.group(1), matn): return m.group(1).strip()
    if re.match(r'\s*\S+\s*[^(]{0,60}\(', seg): return None
    w = seg.split()[1:]
    if [norm(x) for x in w[:2]] in (['صلي', 'الله'], ['صليالله', 'عليه']) or norm(w[0]) == 'صليالله':
        while w and norm(w[0]) in SALLA: w = w[1:]
    w = w[:12]
    for k in range(len(w), 1, -1):
        t = norm(' '.join(w[:k])).split()
        if len([x for x in t if x not in STOP and len(x) > 2]) >= 2 and phrase_in(' '.join(t), matn): return ' '.join(w[:k]).strip(' :،.')
    return None
def near_lemma(lem, matn):
    """الشارح ساق الجملة بفرق كلمة عن طبعتنا («ولكني أخاف…» / «ولكن أخاف…»): بناخد الجزء المتتالي بحروفه في متننا،
    بشرط يبقى 4 كلمات أو أكتر و75٪ على الأقل من الجملة المشروحة. أقل من كده = برّه."""
    w = [x for x in (lem or '').split() if norm(x) and norm(x) not in SALLA]
    for k in range(len(w) - 1, 3, -1):
        if k / len(w) < .75: break
        for i in range(len(w) - k + 1):
            if lemma_ok(' '.join(w[i:i + k]), matn): return ' '.join(w[i:i + k])
    return None
def by_phrase(which, r, n):
    """احتياطي لو البحث الثنائي تاه: صفحة جت من البحث بجملة من المتن وفيها رقم الحديث (±5)، زي shamela_sharh."""
    book = SHARH[which][0]
    for ph in phrases(' '.join(re.findall(r'«([^»]*)»', r['text'])))[:4]:
        hit = [h['pid'] for h in search(book, ph)[:8] if not h['footnote'] and any(abs(x - n) <= 5 for x in numbers_on(which, page_text(book, h['pid'])))]
        if hit:   # التعليق ممكن يبقى قبل صفحة البحث بصفحة
            return max(1, min(hit) - 1)
    return None
def options(r):
    which = 'bukhari' if r['book'] == 'صحيح البخاري' else 'muslim'
    book, title, author = SHARH[which]; n = int(r['number'])
    p0 = near = None
    if which == 'muslim': p0 = by_phrase(which, r, n); near = n   # أرقام النووي ناقصة، والبحث الثنائي فيها بيتوه
    for d in (() if p0 else (0,) if which == 'muslim' else (0, -1, 1, -2, 2)):   # النووي مش بيرقّم كل حديث: أقرب رقم ظاهر (±5 زي shamela_sharh)، والجملة المشروحة هي الفيصل
        p0 = find_page(which, n + d); near = n + d
        if p0: break
    if not p0 and which == 'bukhari': p0 = by_phrase(which, r, n); near = n
    if not p0: return []
    txt, marks, commented = '', [], False
    for pid in range(p0, p0 + AHEAD):
        t = page_text(book, pid); ns = nums_near(which, book, pid, n)
        if which == 'bukhari':   # الباب الطويل: كل أحاديثه الأول وبعدها الشرح، فمانقفش قبل ما الشرح نفسه يبدأ
            ns = [x for x in ns if abs(x - n) < 400]
            if pid > p0 + 1 and commented and ns and min(ns) > n + 12: break
            commented = commented or len(K.findall(t)) >= 3 or (pid > p0 and not ns and bool(K.search(t)))
        elif pid > p0 + 1 and ns and all(abs(x - n) > 12 for x in ns): break
        marks.append((len(txt), pid)); txt += t + ' '
    numrx = r'\[\s*[٠-٩]{1,4}\s*\]' if which == 'muslim' else r'(?<![٠-٩])[٠-٩]{1,4}\s*-\s'
    ks = [m.start() for m in K.finditer(txt)]
    ends = sorted(ks + [m.start() for m in re.finditer(r'\(بَاب|\(باب', txt)]
                  + ([m.start() for m in re.finditer(numrx, txt)] if which == 'bukhari' else []) + [len(txt)])
    matn = ' '.join(re.findall(r'«([^»]*)»', r['text'])); out = []
    for st in ks:
        en = next(e for e in ends if e > st); seg = txt[st:en].strip()
        if en - st > 1500 or en == len(txt):
            seg = txt[st:min(en, st + 1500)]
            cut = max(seg.rfind('.'), seg.rfind('؟'))
            w = list(re.finditer(r'وَاللَّهُ أَعْلَمُ|والله أعلم', seg))
            if w: cut = max(cut, w[-1].end() - 1)
            if cut < 80: continue
            seg = seg[:cut + 1].strip()
        if seg.endswith(':'):
            cut = seg.rfind('.')
            if cut < 80: continue
            seg = seg[:cut + 1]
        if len(seg) < 150 or REFER.search(seg[:200]): continue
        lem = lemma(seg)
        if not lemma_ok(lem, matn):
            lem = prefix(seg, matn) or near_lemma(lem, matn)   # «قوله ويلقى الشح فالمراد …» من غير أقواس: أطول بداية متتالية في المتن
            if not lem: continue
        pid = [p for o, p in marks if o <= st][-1]; pid2 = [p for o, p in marks if o < st + len(seg)][-1]
        out.append({'book': title, 'author': author, 'juz': None, 'page': None, 'pid': pid,
                    'url': f'https://shamela.ws/book/{book}/{pid}', 'excerpt': seg, 'lemma': lem,
                    'number_check': f'رقم الحديث {near}' + ('' if near == n else f' (أقرب رقم لـ {n})') + ' (±5) ظاهر حوالين صفحة ' + f'{p0} من كتاب الشرح، والجملة المشروحة منقولة متتالية من نفس المتن ({pid - p0} صفحة بعدها) (sharh_options، اختيار بالعين)'
                                    + ('، والتعليق مكمّل في الصفحة اللي بعدها' if pid2 > pid else ''), '_pid2': pid2})
    return out
def tidy(e):
    """نهاية المقتطف: بيتشال رقم الحديث اللي بعده «[٢٩٦٢]»، وواو العطف المعلّقة قبل «قوله» اللي بعده. اللي فاضل حرفي زي ما هو."""
    e = re.sub(r'(?:\s*\[[٠-٩]+\])+\s*$', '', e.strip()).strip()
    if re.search(r'[\s،؛.](?:وَ|و|وَأَمَّا|وَهِيَ)$', e):
        e = re.sub(r'\s*(?:وَ|و|وَأَمَّا|وَهِيَ)$', '', e).rstrip(' ،؛')
    return e
def key(r): return f"{r['book']}|{r['number']}|{norm(' '.join(re.findall('«([^»]*)»', r['text'])))[:40]}"
def main(a):
    if a[0] == 'options':
        recs = json.load(open(a[1]))
        for i, r in enumerate(recs):
            if (r.get('verified_by_2') or {}).get('result') != 'مطابق': continue
            try: r['sharh_options'] = options(r)
            except Exception as e: r['sharh_options'] = []; r['sharh_error'] = str(e)
            print(i, r['book'], r['number'], len(r['sharh_options']), file=sys.stderr, flush=True)
            if i % 2 == 0: json.dump(recs, open(a[2], 'w'), ensure_ascii=False, indent=1)
        json.dump(recs, open(a[2], 'w'), ensure_ascii=False, indent=1)
    else:
        recs = json.load(open(a[1])); picks = json.load(open(a[2])); out = []
        for r in recs:
            if key(r) not in picks: continue
            pk = picks[key(r)]; pk, end = pk if isinstance(pk, list) else (pk, None)
            s = r['sharh_options'][pk]
            if end:
                assert s['excerpt'].count(end) == 1, ('آخر جملة مش موجودة مرة واحدة في المقتطف', key(r))
                s['excerpt'] = s['excerpt'][:s['excerpt'].index(end) + len(end)]
            s['excerpt'] = tidy(s['excerpt']); p2 = s.pop('_pid2'); s = fill_ref(s)
            if p2 > s['pid']:
                pg = re.search(r'data-page-num="(\d+)"', page(int(s['url'].split('/')[-2]), p2))
                if pg and pg.group(1) != s['page']: s['page'] = f"{s['page']}–{pg.group(1)}"
            r['sharh'] = s; r.pop('sharh_options'); r.pop('sharh_error', None); out.append(r)
        missing = set(picks) - {key(r) for r in out}
        json.dump(out, open(a[3], 'w'), ensure_ascii=False, indent=1)
        print(len(out), 'picked', 'missing:' if missing else '', *missing)
if __name__ == '__main__': main(sys.argv[1:])
