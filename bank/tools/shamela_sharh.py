"""الشرح المعتمد من الشاملة: فتح الباري للبخاري، وشرح النووي لمسلم.
بيدوّر بجملة من المتن في كتاب الشرح، ويقبل الصفحة بس لو هي (أو واحدة من الـ 3 صفحات اللي قبلها)
فيها رقم الحديث نفسه (فتح الباري: «N -»، النووي: «[N]»). المقتطف بيتنقل حرفياً من الصفحة،
من أقرب «قوله» قبل الجملة. لو مفيش صفحة مؤكدة: الشرح = None والحديث مايدخلش البنك.
الاستخدام: python3 -I shamela_sharh.py in.json out.json"""
import json, os, re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from arabic import norm
from shamela_common import SHARH, DIG, search, page, nass_html, plain
from relevance import lemma_of, lemma_ok
AR = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')
def page_text(book, pid):
    try: return plain(nass_html(page(book, pid)))
    except Exception: return ''
def has_num(which, txt, n):
    a = str(n).translate(AR)
    if which == 'bukhari': return bool(re.search(rf'(?<![٠-٩0-9])({a}|{n})\s*-', txt))
    return bool(re.search(rf'\[\s*({a}|{n})\s*\]', txt))
def phrases(matn):
    t = norm(matn).split()
    w = [t[i:i + 3] for i in range(0, max(1, len(t) - 2))]
    w.sort(key=lambda x: -sum(len(y) for y in x))
    return [' '.join(x) for x in w[:4]]
def locate(txt, toks):
    words = list(re.finditer(r'\S+', txt)); nw = [norm(m.group()) for m in words]
    out = []
    for i in range(len(nw) - len(toks) + 1):
        if all(toks[j] == nw[i + j] or (len(toks[j]) > 3 and toks[j] in nw[i + j]) for j in range(len(toks))):
            out.append(words[i].start())
    return out
def excerpt(txt, ph):
    """مقتطف حرفي يبدأ بـ «قوله» اللي بعدها مباشرة (خلال 80 حرف) الجملة من المتن، ولحد «قوله» اللي بعدها (أقصى 700 حرف)."""
    ks = [m.start() for m in re.finditer(r'قَوْلُهُ|قوله|قَوْله|قَوْلُهَا|قولها', txt)]
    ends = sorted(ks + [m.start() for m in re.finditer(r'\(بَاب|\(باب', txt)])
    for pos in locate(txt, ph.split()):
        before = [k for k in ks if k <= pos and pos - k <= 80]
        if not before: continue
        st = before[-1]
        after = [k for k in ends if k > pos]
        nxt = after[0] if after else None
        if nxt is not None and nxt - st <= 1500:
            seg = txt[st:nxt].strip()          # التعليق كامل لحد «قوله» اللي بعده = جملة كاملة
            if len(seg) >= 60: return seg
            continue
        seg = txt[st:st + 900]
        cut = max(seg.rfind('.'), seg.rfind('؟'), seg.rfind('!'))
        m = list(re.finditer(r'وَاللَّهُ أَعْلَمُ|والله أعلم', seg))
        if m: cut = max(cut, m[-1].end() - 1)
        if cut < 80: continue   # المقتطف لازم يخلص بجملة كاملة
        return seg[:cut + 1].strip()
    return None
def numbers_on(which, txt):
    if which == 'bukhari': return [int(x.translate(DIG)) for x in re.findall(r'(?<![٠-٩0-9])([٠-٩]{1,4})\s*-\s', txt)]
    return [int(x.translate(DIG)) for x in re.findall(r'\[\s*([٠-٩]{1,4})\s*\]', txt)]
def comments(txt):
    """كل تعليق «قوله …» لحد التعليق اللي بعده."""
    ks = [m.start() for m in re.finditer(r'قَوْلُهُ|قوله|قَوْله|قَوْلُهَا|قولها', txt)]
    ends = sorted(ks + [m.start() for m in re.finditer(r'\(بَاب|\(باب', txt)] + [len(txt)])
    for st in ks:
        en = next(e for e in ends if e > st)
        seg = txt[st:en].strip()
        if en - st > 1500:
            seg = txt[st:st + 1500]
            cut = max(seg.rfind('.'), seg.rfind('؟'), seg.rfind('!'))
            if cut < 80: continue
            seg = seg[:cut + 1].strip()
        if len(seg) >= 150: yield seg
def find(r):
    """1) نلاقي صفحة الحديث نفسه برقمه في كتاب الشرح. 2) نقرا الصفحات اللي بعدها لحد ما الشارح يبعد عن الرقم.
    3) أول «قوله (…)» الجملة اللي بين القوسين فيها موجودة متتالية في متن حديثنا = ده الشرح."""
    which = 'bukhari' if r['book'] == 'صحيح البخاري' else 'muslim'
    book, title, author = SHARH[which]
    n = int(r['number'])
    matn = ' '.join(re.findall(r'«([^»]*)»', r['text']))
    starts = set()
    for ph in phrases(matn)[:4]:
        for hit in search(book, ph)[:8]:
            if hit['footnote']: continue
            if any(abs(x - n) <= 5 for x in numbers_on(which, page_text(book, hit['pid']))): starts.add(hit['pid'])
        if starts: break
    near = False
    if not starts:   # 2026-11-27: صفحة البحث نفسها مافيهاش رقم، بس الصفحة اللي جنبها فيها رقم الحديث (±2)
        for ph in phrases(matn)[:4]:
            for hit in search(book, ph)[:8]:
                if hit['footnote']: continue
                around = [x for q in range(hit['pid'] - 2, hit['pid'] + 2) for x in numbers_on(which, page_text(book, q))]
                if any(abs(x - n) <= 2 for x in around): starts.add(max(1, hit['pid'] - 1)); near = True
            if starts: break
    for p0 in sorted(starts):
        for pid in range(p0, p0 + 12):
            txt = page_text(book, pid)
            nums = numbers_on(which, txt)
            if pid > p0 and nums and all(abs(x - n) > 12 for x in nums): break
            for seg in comments(txt):
                if lemma_ok(lemma_of(seg), matn):
                    return {'book': title, 'author': author, 'juz': None, 'page': None, 'pid': pid,
                            'url': f'https://shamela.ws/book/{book}/{pid}', 'excerpt': seg, 'lemma': lemma_of(seg),
                            'number_check': (f'رقم الحديث {n} (±2) في صفحة جنب الموضع' if near else f'موضع الحديث رقم {n} (±5) في كتاب الشرح') + f'، والجملة المشروحة منقولة من نفس المتن ({pid - p0} صفحة بعد بداية الموضع)'}
    if which == 'muslim' and os.environ.get('ATHAR_MUFHIM') == '1':
        return find_mufhim(matn)
    return None
MUFHIM = (132524, 'المفهم لما أشكل من تلخيص كتاب مسلم', 'أبو العباس القرطبي')
def find_mufhim(matn):
    """احتياطي لمسلم لو النووي مالوش شرح مؤكد: نفس شرط المحتوى (الجملة المشروحة متتالية في متن حديثنا)."""
    book, title, author = MUFHIM
    for ph in phrases(matn)[:4]:
        for hit in search(book, ph)[:6]:
            if hit['footnote']: continue
            for pid in (hit['pid'], hit['pid'] + 1):
                for seg in comments(page_text(book, pid)):
                    lem = lemma_of(seg)
                    core = norm(re.sub(r'-[^-]*-', ' ', (lem or '').split(')')[0])).split()
                    run = max([j for j in range(1, len(core) + 1) if ' '.join(core[:j]) in norm(matn)] or [0])
                    if lemma_ok(lem, matn) and core and run / len(core) >= 0.8:   # المفهم مالوش رقم: الجملة المشروحة كلها لازم تبقى في المتن
                        return {'book': title, 'author': author, 'juz': None, 'page': None, 'pid': pid,
                                'url': f'https://shamela.ws/book/{book}/{pid}', 'excerpt': seg, 'lemma': lem,
                                'number_check': 'المفهم مالوش ترقيم عبد الباقي: الصفحة جت من البحث بجملة من المتن، والجملة المشروحة منقولة متتالية من نفس المتن'}
    return None
def fill_ref(s):
    """الجزء والصفحة من رأس الصفحة نفسها لو مش من نتيجة البحث."""
    if s and not (s['juz'] and s['page']):
        t = page(int(s['url'].split('/')[-2]), s['pid'])
        j = re.search(r'id="fld_part_top" value="(\d+)"', t); pg = re.search(r'data-page-num="(\d+)"', t)
        s['juz'] = j and j.group(1); s['page'] = pg and pg.group(1)
    return s
def main(inp, outp):
    bank = json.load(open(inp))
    for i, r in enumerate(bank):
        if (r.get('verified_by_2') or {}).get('result') != 'مطابق': continue
        try: r['sharh'] = fill_ref(find(r))
        except Exception as e: r['sharh'] = None; r['sharh_error'] = str(e)
        print(i, r['book'], r['number'], 'OK' if r['sharh'] else 'NO', file=sys.stderr, flush=True)
        json.dump(bank, open(outp, 'w'), ensure_ascii=False, indent=1)
    json.dump(bank, open(outp, 'w'), ensure_ascii=False, indent=1)
    print(sum(1 for r in bank if r.get('sharh')), 'with sharh /', len(bank))
if __name__ == '__main__': main(*sys.argv[1:3])
