"""فحص bank/history.json. الخروج 0 = سليم."""
import json, re, sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'rules'))
import check_script as CS
p = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / 'history.json'
d = json.loads(p.read_text())
RULES = [r for r in CS.load(HERE.parent.parent / 'rules' / 'blocklist.txt') if r[0] == 'BLOCK']
NEED = ['id', 'label', 'event', 'text', 'book', 'juz', 'page', 'source_url', 'grade', 'israiliyyat_check', 'series', 'verified_on', 'verified_by_2', 'tabari_ref', 'tabari_urls']
BAN = re.compile('كعب|وهب بن منبه|أهل الكتاب|التوراة|بني إسرائيل|بيت المقدس|إيلياء')
errs, ids = [], set()
for it in d['items']:
    i = it.get('id', '?')
    for k in NEED:
        if it.get(k) in (None, '', []): errs.append(f'{i}: {k} فاضي')
    if it.get('label') != 'رواية تاريخية — مش حديث': errs.append(f'{i}: الشارة غلط')
    if not re.match(r'^https://shamela\.ws/book/\d+/\d+$', str(it.get('source_url'))): errs.append(f'{i}: رابط المصدر')
    if not re.match(r'^\d{4}-\d{2}-\d{2}$', str(it.get('verified_on'))): errs.append(f'{i}: تاريخ التحقق')
    if i in ids: errs.append(f'{i}: مكرر')
    ids.add(i)
    if BAN.search(re.sub('[ً-ْٰ]', '', it.get('text', ''))): errs.append(f'{i}: كلمة إسرائيليات/بيت المقدس')
    if CS.check(it.get('text', ''), RULES): errs.append(f'{i}: كلمة ممنوعة')
print(f'{len(d["items"])} رواية، {len(errs)} خطأ'); [print(' ', e) for e in errs[:50]]
sys.exit(1 if errs else 0)
