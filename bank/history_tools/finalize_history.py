"""فلترة + مراجعة تانية (مطابقة النص مع تاريخ الطبري الأصلي) + كتابة bank/history.json.
الاستخدام: python3 -I finalize_history.py candidates.json"""
import re, sys, json, pathlib, datetime
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent.parent / 'rules'))
from hcommon import fetch, page_meta, nass, paras, norm, BARZANJI, TABARI
import check_script as CS
TASH_RE = re.compile('[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]')
ROOT = HERE.parent
TODAY = datetime.date.today().isoformat()
RULES = [r for r in CS.load(ROOT.parent / 'rules' / 'blocklist.txt') if r[0] == 'BLOCK']
def rx(ws): return re.compile(r'(?<![ء-ي])(?:و|ف|ب|ل|ال|وال|بال)?(?:' + '|'.join(norm(w) for w in ws) + r')(?:ه|ها|هم|ا|ان|ون|ين|اء)?(?![ء-ي])')
WEAK = rx(['ضعيف', 'ضعف', 'منكر', 'منقطع', 'مرسل', 'موضوع', 'لا يصح', 'واه', 'مجهول', 'متروك', 'كذاب', 'باطل', 'شاذ', 'معضل', 'مبهم', 'لم نجد', 'لم أجد', 'مدلس', 'عنعن', 'تدليس', 'اختلط', 'اختلاط', 'وهم', 'خطا', 'غير ان', 'الا ان', 'لكن', 'فيه نظر', 'لين', 'مقال'])
GOOD = rx(['صحيح', 'حسن', 'ثابت', 'ثقات'])
ISRA = rx(['كعب', 'وهب بن منبه', 'اهل الكتاب', 'التوراه', 'الانجيل', 'بني اسرائيل', 'ابن سلام', 'الاسرائيليات'])
TAIL = rx(['نحوه', 'مثله', 'بمثله', 'بنحوه', 'بهذا الاسناد', 'باسناده', 'فذكر', 'الي اخره', 'فذكر الحديث'])
MAQDIS = rx(['بيت المقدس', 'ايلياء', 'القدس', 'الاقصي'])
SENSITIVE = rx(['سقيفه', 'سقيف', 'الافك', 'افك'])                     # خلافة أبي بكر: حساسة طائفياً، مؤجلة
MARFU = re.compile(r'(قال|فقال|يقول|وقال) (رسول الله|النبي)|(رسول الله|النبي) (صلي الله عليه وسلم )?(قال|فقال|يقول)|(قال|فقال) (لي|لنا|له|لهم)? ?(رسول الله|النبي)')
def reasons(it):
    r, g = [], ' '.join(it['grades'])
    ng, nt = norm(g), norm(it['text'])
    if not it['grades']: r.append('مفيش حكم للبرزنجي في الهامش')
    elif WEAK.search(ng): r.append('حكم البرزنجي فيه ضعف: ' + g[:120])
    elif not GOOD.search(ng): r.append('حكم البرزنجي مش صريح بالصحة: ' + g[:120])
    if not r and (norm('اسناده حسن') in ng or ('حسن' in ng and not re.search(norm('اسناده صحيح') + '|^' + norm('صحيح'), ng))):
        r.append('إسناده حسن: 🔒 قرار محمد 2026-11-27 صحيح بس في التاريخ زي الأحاديث')
    if ISRA.search(nt) or ISRA.search(ng): r.append('شبهة إسرائيليات')
    if TAIL.search(nt): r.append('إحالة على رواية تانية (نحوه/مثله)')
    if MAQDIS.search(nt): r.append('بيت المقدس: من الأحاديث الصحيحة بس')
    if SENSITIVE.search(nt) or SENSITIVE.search(norm(it.get('event') or '')): r.append('السقيفة/الإفك: مؤجلة (حساسة)')
    if MARFU.search(nt): r.append('فيها كلام مرفوع للنبي ﷺ: مكانه بنك الأحاديث')
    if it['has_ayah']: r.append('فيها آية: محتاجة تلاوة (مش جاهزة)')
    n = len(norm(split_isnad(it['text'])[1]).split())   # الطول على المتن
    if n < 6: r.append('قصيرة جداً')
    if n > 450: r.append(f'طويلة جداً ({n} كلمة)')
    hits = CS.check('[[HISTORY]]' + it['text'] + '[[/HISTORY]]', RULES)
    if hits: r.append('كلمة ممنوعة: ' + ', '.join(sorted({h[1] for h in hits})))
    if not it['tabari_refs']: r.append('مفيش إحالة لصفحة الطبري')
    return r
# ---- المراجعة التانية: نفس النص في تاريخ الطبري الأصلي (دار المعارف، ط2 1387) ----
_vol = {}
def vol_starts():
    if _vol: return _vol
    t = fetch(TABARI, 1)
    st = [(1, 1)] + [(int(n), int(s)) for s, n in re.findall(rf'<li><a href="https://shamela.ws/book/{TABARI}/(\d+)#p1">(\d+)</a></li>', t)]
    for n, s in st: _vol.setdefault(n, s)
    return _vol
def tabari_pid(v, p):
    vs = vol_starts()
    if v not in vs: return None
    lo, hi = vs[v], vs.get(v + 1, vs[v] + 2000) - 1
    guess = min(max(lo, lo + p - 5), hi)
    for _ in range(8):
        t = fetch(TABARI, guess)
        _, pn, juz = page_meta(t, TABARI)
        if pn is None: return None
        if pn == p and juz == v: return guess
        step = p - pn
        if step == 0: step = 1 if juz < v else -1
        guess = min(max(lo, guess + step), hi)
    return None
def tabari_text(refs):
    txt, urls = '', []
    for ref in refs:
        v, p = ref[0], ref[1]; p2 = ref[2] if len(ref) > 2 else p
        for pg in range(p - 1, p2 + 1):
            pid = tabari_pid(v, pg)
            if pid:
                body, _ = nass(fetch(TABARI, pid)); txt += ' ' + ' '.join(paras(body))
                if pg >= p: urls.append(f'https://shamela.ws/book/{TABARI}/{pid}')
    return norm(txt), urls
def verify2(it):
    src, urls = tabari_text(it['tabari_refs'])
    import difflib
    w, tw = norm(it['text']).split(), src.split()
    sm = difflib.SequenceMatcher(None, w, tw, autojunk=False)
    hit = sum(b.size for b in sm.get_matching_blocks() if b.size >= 3) / len(w) if w else 0
    return hit, urls
CHAIN = re.compile(r'(حد+َ?ّ?ثنا|حدَّثني|حدثني|حدّثني|حدّثنا|أخبرنا|أخبرني|أخبرَنا|سمعت|عن\s)')
SAY = re.compile(r'(قال|قالت|يقول|تقول|فقال)\s*:')
def split_isnad(text):
    """الإسناد = لحد أول «قال:» بعد آخر حلقة في السلسلة. المتن جزء حرفي من النص."""
    plain = TASH_RE.sub('', text)
    idx = [m.end() for m in CHAIN.finditer(plain)]
    if not idx: return '', text
    last = 0
    for m in CHAIN.finditer(plain):
        seg = plain[last:m.start()]
        if last and SAY.search(seg) and len(seg) > 120: break   # مسافة طويلة من غير سلسلة = دخلنا في المتن
        last = m.end()
    m = SAY.search(plain, last)
    if not m: return '', text
    # نفس الموضع في النص الأصلي (بالتشكيل)
    k, j = 0, 0
    while j < m.end() and k < len(text):
        if not TASH_RE.match(text[k]): j += 1
        k += 1
    isnad, matn = text[:k].strip(), text[k:].strip()
    if len(norm(matn).split()) < 8: return '', text
    assert isnad + ' ' + matn == text[:k].strip() + ' ' + text[k:].strip()
    return isnad, matn
def main():
    cands = json.loads(pathlib.Path(sys.argv[1]).read_text())
    ok, bad = [], []
    for it in cands:
        r = reasons(it)
        if not r:
            hit, urls = verify2(it)
            it['_match'] = round(hit, 3); it['_tabari_urls'] = urls
            if hit < 0.90: r.append(f'المراجعة التانية: النص مطابق للطبري الأصلي بنسبة {hit:.0%} بس')
        (bad if r else ok).append((it, r))
    items = []
    for i, (it, _) in enumerate(ok, 1):
        pid, pnum, juz = it['pages'][0]
        refs = '؛ '.join(f'ج{x[0]} ص{x[1]}' + (f'–{x[2]}' if len(x) > 2 else '') for x in it['tabari_refs'])
        v, pg = it['tabari_refs'][0][0], it['tabari_refs'][0][1]
        isnad, matn = split_isnad(it['text'])
        g0 = norm(' '.join(it['grades']))
        gclass = 'صحيح' if re.search(norm('اسناده صحيح') + '|^' + norm('صحيح'), g0) else ('حسن' if 'حسن' in g0 else 'صحيح')
        if 'حسن' in g0 and norm('اسناده حسن') in g0: gclass = 'حسن'
        items.append({
            'id': f'R{i:04d}', 'label': 'رواية تاريخية — مش حديث',
            'event': it['event'] or it['part'], 'part': it['part'],
            'text': matn, 'isnad': isnad, 'full_text': it['text'],
            'book': 'تاريخ الطبري', 'book_full': 'تاريخ الرسل والملوك (تاريخ الطبري) — ط دار المعارف 1387هـ',
            'juz': v, 'page': pg, 'tabari_ref': refs,
            'source_url': it['_tabari_urls'][0] if it['_tabari_urls'] else '', 'tabari_urls': it['_tabari_urls'],
            'grade': ' | '.join(it['grades']), 'grade_class': gclass,
            'graded_by': 'محمد بن طاهر البرزنجي — صحيح وضعيف تاريخ الطبري، قسم «صحيح تاريخ الطبري»',
            'graded_num': it['num'], 'graded_juz': juz, 'graded_page': pnum,
            'graded_url': f'https://shamela.ws/book/{BARZANJI}/{pid}',
            'isnad_note': 'الحكم للبرزنجي على الإسناد. الرواية تاريخية مش حديث، وتتعرض بالشارة دايماً.',
            'israiliyyat_check': 'عدّت: مفيش كعب/وهب/أهل الكتاب/التوراة/بني إسرائيل',
            'tashkeel_ratio': round(len(TASH_RE.findall(matn)) / max(1, len(re.findall('[ء-ي]', matn))), 2),
            'series': it['part'], 'verified_on': TODAY,
            'verified_by_2': f'مطابقة آلية مع تاريخ الطبري الأصلي (الشاملة {TABARI}) بنسبة {it["_match"]:.0%}، {TODAY}'})
    hist = json.loads((ROOT / 'history.json').read_text())
    hist['items'] = items
    hist['_source'] = ('2026-11-27: الروايات من قسم «صحيح تاريخ الطبري» للبرزنجي (الشاملة 145435) وحكمه في الهامش، '
                       'ومطابقة نصها مع تاريخ الطبري الأصلي (الشاملة 9783). المقبول بس: حكم صريح بالصحة من غير أي لفظ ضعف (🔒 قرار محمد 2026-11-27: صحيح بس، الحسن برّه).')
    (ROOT / 'history.json').write_text(json.dumps(hist, ensure_ascii=False, indent=1))
    (ROOT / 'excluded_history.json').write_text(json.dumps(
        [{'num': it['num'], 'part': it['part'], 'event': it['event'], 'reasons': r, 'graded_url': f'https://shamela.ws/book/{BARZANJI}/{it["pages"][0][0]}'} for it, r in bad],
        ensure_ascii=False, indent=1))
    from collections import Counter
    c = Counter(x.split(':')[0] for _, r in bad for x in r)
    print('مقبول', len(items), 'مرفوض', len(bad)); print(Counter(i['part'] for i in items))
    for k, v in c.most_common(): print(v, k)
if __name__ == '__main__': main()
