"""اللي «مطابق» في المراجعة التانية ومعاه شرح مؤكد بس هو اللي يدخل hadith.json. الباقي في excluded_shamela.json بالسبب.
الاستخدام: python3 -I finalize_shamela.py ../stage3.json ../hadith.json ../excluded_shamela.json"""
import json, sys, re, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from relevance import relevant, phrase_in, lemma_of, lemma_ok
from arabic import norm
TOPICS = {t['id']: t for s in json.load(open(pathlib.Path(__file__).resolve().parent.parent / 'topics.json'))['series'] for t in s['topics']}
STOP = set(norm(w) for w in 'لا تقوم الساعة حتى قال رسول الله النبي إن أن من في على يا ما إذا ثم عن إلى هذا صلى عليه وسلم يوم القيامة الناس رجل كان فقال قالوا وهو هو لهم له لكم أو و'.split())
REFER = re.compile(r'تقدم شرحه|سيأتي شرحه|تَقَدَّمَ شَرْحُهُ|سَيَأْتِي شَرْحُهُ|تقدم الكلام عليه|تَقَدَّمَ الْكَلَامُ عَلَيْهِ')
DOUBLE = re.compile(r"[\u064B-\u0650\u0652]{2,}")   # حركتين على نفس الحرف (الشدة مش محسوبة)
FITNA_SAHABA = re.compile(r'(?<!\S)(?:و|ف|ب|ل)?(?:' + '|'.join(norm(w) for w in ['عثمان', 'علي بن أبي طالب', 'معاوية', 'عمار', 'الجمل', 'صفين', 'الحسن بن علي', 'طلحة', 'الزبير', 'الخوارج', 'الحرورية', 'يزيد', 'الجن', 'السحر', 'إبليس', 'الساحر']) + r')(?!\S)')
# 2026-11-27 (قرار: فضائل عثمان وعلي بس): في سلسلة الخلفاء الراشدين الاسمين مسموحين، والباقي برّه زي ما هو
FITNA_RASHIDUN = re.compile(r'(?<!\S)(?:و|ف|ب|ل)?(?:' + '|'.join(norm(w) for w in ['معاوية', 'عمار', 'الجمل', 'صفين', 'الحسن بن علي', 'طلحة', 'الزبير', 'الخوارج', 'الحرورية', 'يزيد', 'الجن', 'السحر', 'إبليس', 'الساحر', 'فتنة', 'الفتنة', 'قتل', 'يقتل', 'مقتول', 'الدار', 'حصر', 'بلوى', 'البلوى']) + r')(?!\S)')
CUE = re.compile('|'.join(norm(w) for w in ['رسول الله', 'النبي', 'صلى الله عليه وسلم']))
SAY = re.compile('|'.join(norm(w) for w in ['قال', 'فقال', 'يقول', 'وقال', 'قالوا', 'سمعت', 'يخطب', 'يحدث', 'يدعو', 'دعا']))
def marfu_ok(text):
    i = text.find('«'); pre = text[:i]
    if 'ﷺ' in pre or CUE.search(norm(pre)): return True
    q = text[i:i + 200].replace('ﷺ', ' صلى الله عليه وسلم ')
    m = CUE.search(norm(q))
    return bool(m and SAY.search(norm(q)[m.end():m.end() + 90]))
def main(inp, outp, exclp):
    recs = []
    for f in inp.split(','): recs += json.load(open(f))
    bank, excl, seen = [], [], set()
    for r in recs:
        k = (r['book'], r['number'], norm(r['text']))
        if k in seen: continue
        seen.add(k)
        fit = FITNA_RASHIDUN if r.get('series') == 'الخلفاء الراشدين' else FITNA_SAHABA
        if r.get('topic_source') == 'bab' and fit.search(norm(r['text'])):
            excl.append({'reason': 'فيه أسماء من الفتنة بين الصحابة (متأجلة بقرار بند 4)', 'book': r['book'], 'number': r['number'], 'url': r['source_url']}); continue
        v = r.get('verified_by_2') or {}
        if v.get('result') != 'مطابق': excl.append({'reason': 'المراجعة التانية: ' + '; '.join(v.get('problems') or []), 'book': r['book'], 'number': r['number'], 'url': r['source_url']}); continue
        if re.search(r'[0-9٠-٩]', r['text']): excl.append({'reason': 'النص فيه أرقام (ممكن حديث تاني لازق فيه)', 'book': r['book'], 'number': r['number'], 'url': r['source_url']}); continue
        if DOUBLE.search(r['text'].replace('\u0651', '')): excl.append({'reason': 'تشكيل مزدوج على حرف (شك في النص)', 'book': r['book'], 'number': r['number'], 'url': r['source_url']}); continue
        matn = ' '.join(re.findall(r'«([^»]*)»', r['text']))
        if not marfu_ok(r['text']): excl.append({'reason': 'مش مرفوع صريح (ممكن كلام صحابي)', 'book': r['book'], 'number': r['number'], 'url': r['source_url']}); continue
        if r.get('topic_source') != 'bab' and not relevant(TOPICS[r['topic_id']], matn): excl.append({'reason': 'جملة البحث مش موجودة متتالية في المتن (مش من الموضوع)', 'book': r['book'], 'number': r['number'], 'url': r['source_url']}); continue
        if r.get('sharh') and (len(r['sharh']['excerpt']) < 150 or REFER.search(r['sharh']['excerpt'][:160])): r['sharh'] = None
        if r.get('sharh') and not lemma_ok(r['sharh']['lemma'] if 'sharh_options' in r['sharh'].get('number_check', '') else lemma_of(r['sharh']['excerpt']), matn): r['sharh'] = None   # الجملة المشروحة لازم تكون من نفس المتن
        if not r.get('sharh'): excl.append({'reason': 'مفيش شرح مؤكد لنفس رقم الحديث', 'book': r['book'], 'number': r['number'], 'url': r['source_url']}); continue
        r['sharh'].setdefault('lemma', lemma_of(r['sharh']['excerpt']))
        bank.append(r)
    bank.sort(key=lambda r: (r['series_id'], r['topic_id']))
    for i, r in enumerate(bank, 1): r['id'] = f'H{i:04d}'
    bank = [{'id': r.pop('id'), **r} for r in bank]
    json.dump(bank, open(outp, 'w'), ensure_ascii=False, indent=1)
    json.dump(excl, open(exclp, 'w'), ensure_ascii=False, indent=1)
    print(len(bank), 'in bank,', len(excl), 'excluded')
if __name__ == '__main__': main(*sys.argv[1:4])
