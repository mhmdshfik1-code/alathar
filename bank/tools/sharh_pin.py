"""تثبيت الشرح لحديث معيّن لما shamela_sharh مايلقطهوش (2026-12-09).
الحالات اللي الأداة الأساسية بتفوّتها: التعليق بيكمّل في الصفحة اللي بعدها، أو قبل القوس أكتر من 60 حرف
(«قوله ﷺ في المدينة التي … (يغزوها …)»).
نفس شروط الأداة الأساسية بالظبط، ومفيش أي نص بيتكتب بالإيد:
1) رقم الحديث نفسه لازم يكون في صفحة التعليق أو الـ 4 صفحات اللي قبلها (النووي «[N]»، فتح الباري «N -»).
2) المقتطف حرفي من الصفحة (أو الصفحة + اللي بعدها لو التعليق مكمّل)، ويبدأ بـ «قوله» وينتهي قبل «قوله» اللي بعده
   أو الرقم اللي بعده أو «باب» (= جملة كاملة)، أو عند آخر نقطة لو أطول من 1500 حرف.
3) الجملة المشروحة (بين القوسين) لازم تكون متتالية في متن نفس الحديث (lemma_ok).
4) مش «تقدم شرحه / سيأتي».
الاستخدام: python3 -I sharh_pin.py stage.json pins.json out.json
pins.json: [{"book": "صحيح مسلم", "number": "2920", "pid": 3965, "lemma_hint": "يغزوها سبعون ألفا"}]"""
import json, re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from arabic import norm
from shamela_common import SHARH, page
from shamela_sharh import page_text, numbers_on, locate, fill_ref
from relevance import lemma_ok, lemma_of
from finalize_shamela import REFER
K = re.compile(r'قَوْلُهُ|قوله|قَوْله|قَوْلُهَا|قولها')
def ends_after(txt, pos, which):
    num = r'\[\s*[٠-٩]{1,4}\s*\]' if which == 'muslim' else r'(?<![٠-٩])[٠-٩]{1,4}\s*-\s'
    c = [m.start() for m in re.finditer(K.pattern + r'|\(بَاب|\(باب|' + num, txt) if m.start() > pos]
    return c[0] if c else None
def pin(r, p):
    which = 'bukhari' if r['book'] == 'صحيح البخاري' else 'muslim'
    book, title, author = SHARH[which]
    n = int(r['number'])
    for pid in range(int(p['pid']), int(p['pid']) + 8):   # التعليق بييجي بعد صفحة الرقم بصفحات قليلة
        t0 = page_text(book, pid); t1 = page_text(book, pid + 1) + ' ' + page_text(book, pid + 2)
        txt = t0 + ' ' + t1
        hits = [h for h in locate(txt, norm(p['lemma_hint']).split()) if h < len(t0)
                and any(k.start() <= h and h - k.start() <= 200 for k in K.finditer(txt))]
        if hits: break
    else: return None, 'جملة الشرح مش في الصفحات'
    near = [x for q in range(pid - 4, pid + 1) for x in numbers_on(which, page_text(book, q))]
    if not any(abs(x - n) <= 2 for x in near): return None, f'رقم {n} (±2) مش في الصفحة {pid} ولا الـ 4 اللي قبلها'
    pos = hits[0]
    ks = [m.start() for m in K.finditer(txt) if m.start() <= pos and pos - m.start() <= 200]
    if not ks: return None, 'مفيش «قوله» قبل الجملة'
    st = ks[-1]
    en = ends_after(txt, pos, which)
    seg = txt[st:en].strip() if en and en - st <= 1500 else None
    if seg is None:
        s2 = txt[st:st + 1500]; cut = max(s2.rfind('.'), s2.rfind('؟'))
        w = list(re.finditer(r'وَاللَّهُ أَعْلَمُ|والله أعلم', s2))
        if w: cut = max(cut, w[-1].end() - 1)
        if cut < 80: return None, 'مفيش نهاية جملة'
        seg = s2[:cut + 1].strip()
    if seg.rstrip().endswith(':'):   # بيخلص قبل اقتباس = مش جملة كاملة، نرجع لآخر نقطة
        cut = seg.rfind('.')
        if cut < 80: return None, 'مفيش نهاية جملة'
        seg = seg[:cut + 1].strip()
    if REFER.search(seg[:200]): return None, 'إحالة (تقدم/سيأتي)'
    m = re.match(r'\s*(?:قَوْلُهُ|قوله|قَوْله|قَوْلُهَا|قولها)[^(]{0,200}?\(([^)]{3,420})\)', seg)
    lem = re.sub(r'صَلَّى اللَّهُ عَلَيْهِ وَسَلَّمَ|\[[٠-٩0-9]+\]', ' ', m.group(1)).strip() if m else lemma_of(seg)
    matn = ' '.join(re.findall(r'«([^»]*)»', r['text']))
    if not lemma_ok(lem, matn): return None, f'الجملة المشروحة «{lem}» مش متتالية في المتن'
    if len(seg) < 150: return None, 'المقتطف قصير'
    spans = st + len(seg) > len(t0)
    if st + len(seg) > len(t0) + 1 + len(page_text(book, pid + 1)): return None, 'التعليق أطول من صفحتين'
    s = {'book': title, 'author': author, 'juz': None, 'page': None, 'pid': pid,
         'url': f'https://shamela.ws/book/{book}/{pid}', 'excerpt': seg, 'lemma': lem,
         'number_check': f'رقم الحديث {n} (±2، زي shamela_sharh) في صفحة الشرح ({pid}) أو الـ 4 صفحات اللي قبلها، والجملة المشروحة منقولة متتالية من نفس المتن (sharh_pin)'
                         + ('، والتعليق مكمّل في الصفحة اللي بعدها' if spans else '')}
    s = fill_ref(s)
    if spans:
        t = page(book, pid + 1); pg = re.search(r'data-page-num="(\d+)"', t)
        if pg and pg.group(1) != s['page']: s['page'] = f"{s['page']}–{pg.group(1)}"
    return s, None
def main(inp, pinsf, outp):
    st = json.load(open(inp)); pins = json.load(open(pinsf))
    for p in pins:
        rs = [r for r in st if r['book'] == p['book'] and r['number'] == p['number'] and (p.get('force') or not r.get('sharh'))
              and (not p.get('text_hint') or norm(p['text_hint']) in norm(r['text']))]
        for r in rs:
            s, why = pin(r, p)
            if s: r['sharh'] = s; r.pop('sharh_error', None)
            print(p['book'], p['number'], 'OK' if s else 'NO', why or s['juz'] + '/' + s['page'], file=sys.stderr, flush=True)
    json.dump(st, open(outp, 'w'), ensure_ascii=False, indent=1)
if __name__ == '__main__': main(*sys.argv[1:4])
