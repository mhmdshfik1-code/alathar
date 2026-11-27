"""سكربت المطابقة: أي حديث في سكربت حلقة لازم يكون من البنك حرفياً.
الصيغة في السكربت: [[H0001]] «نص الحديث»
- كل وسم لازم يبقى id موجود في البنك ومراجعته التانية «مطابق»
- النص بين «» بعد الوسم لازم يطابق نص البنك (بعد التطبيع) كامل
- أي جملة فيها (رسول الله / النبي / ﷺ / قال) وبعدها «...» من غير وسم = مرفوض
- أي كلمة من rules/blocklist.txt = مرفوض
الاستخدام: python3 -I match_script.py bank/hadith.json episode.txt [rules/blocklist.txt]
exit 0 = السكربت سليم، exit 1 = الحلقة تتوقف."""
import json, re, sys, pathlib
from arabic import norm
TAG = re.compile(r'\[\[(H\d{4})\]\]\s*«([^»]+)»')
QUOTE = re.compile(r'«([^»]{15,})»')
CUE = re.compile(r'(رسول الله|النبي|ﷺ|صلى الله عليه وسلم|قال)')
def check(bank, script, blocklist=()):
    by_id = {r['id']: r for r in bank}; errs = []
    tagged_spans = []
    for m in TAG.finditer(script):
        hid, q = m.group(1), m.group(2); tagged_spans.append(m.span(2))
        r = by_id.get(hid)
        if not r: errs.append(f'{hid}: مش موجود في البنك'); continue
        if (r.get('verified_by_2') or {}).get('result') != 'مطابق': errs.append(f'{hid}: المراجعة التانية مش مطابقة')
        if norm(q) != norm(r['text']): errs.append(f'{hid}: النص في السكربت مختلف عن البنك')
    for m in QUOTE.finditer(script):
        if any(a <= m.start(1) < b for a, b in tagged_spans): continue
        before = script[max(0, m.start() - 60):m.start()]
        if CUE.search(before): errs.append(f'نص منسوب من غير وسم بنك: «{m.group(1)[:40]}…»')
    ns = norm(script)
    for w in blocklist:
        w = w.strip()
        if w and not w.startswith('#') and re.search(rf'(?<!\S){re.escape(norm(w))}(?!\S)', ns):
            errs.append(f'كلمة ممنوعة: {w}')
    return errs
if __name__ == '__main__':
    bank = json.load(open(sys.argv[1])); script = pathlib.Path(sys.argv[2]).read_text()
    bl = pathlib.Path(sys.argv[3]).read_text().splitlines() if len(sys.argv) > 3 and pathlib.Path(sys.argv[3]).exists() else []
    errs = check(bank, script, bl)
    print('\n'.join(errs) if errs else 'سليم'); sys.exit(1 if errs else 0)
