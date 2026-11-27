"""المراجع التاني المستقل (بند 1.2 خطوة 6). مابيستخدمش نتايج السحب الأول:
بيفتح source_url نفسه من جديد، ويقرا الصفحة بطريقة تانية (regex على النص الخام، مش bs4 selectors)،
ويقارن النص والكتاب والرقم والراوي والمحدث والحكم. أي فرق = الحديث مايدخلش.
الاستخدام: python3 -I verify2.py in.json out.json"""
import json, re, sys, html as H, datetime, urllib.request, time
from arabic import norm
from grade_rules import grade_ok
def fetch(u):
    req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (verify2)'})
    with urllib.request.urlopen(req, timeout=30) as r: return r.read().decode('utf-8', 'replace')
def plain(page):
    page = re.sub(r'(?is)<(script|style).*?</\1>', ' ', page)
    return H.unescape(re.sub(r'<[^>]+>', ' ', page))
def field(txt, label):
    m = re.search(label + r'\s*:\s*(.+?)(?=\s(?:الراوي|المحدث|المصدر|الصفحة أو الرقم|خلاصة حكم المحدث)\s*:|\s{3,}|$)', txt)
    return m.group(1).strip(' |') if m else None
def check(rec, page):
    txt = re.sub(r'[ \t\r\n]+', ' ', plain(page))
    probs = []
    if norm(rec['text']) not in norm(txt): probs.append('النص مش مطابق للصفحة')
    for lab, key in [('الراوي', 'narrator'), ('المحدث', 'graded_by'), ('المصدر', 'book'), ('الصفحة أو الرقم', 'number')]:
        v = field(txt, lab)
        if v is None or norm(str(rec.get(key))) not in norm(v): probs.append(f'{lab}: البنك={rec.get(key)} الصفحة={v}')
    g = field(txt, 'خلاصة حكم المحدث')
    if g is None or not grade_ok({'grade': g, 'book': rec.get('book', '')}): probs.append(f'الحكم: {g}')
    return probs
def main(inp, outp):
    bank = json.load(open(inp)); today = datetime.date.today().isoformat()
    for r in bank:
        try: probs = check(r, fetch(r['source_url']))
        except Exception as e: probs = [f'فشل الفتح: {e}']
        r['verified_by_2'] = {'result': 'مطابق' if not probs else 'غير مطابق', 'problems': probs, 'on': today}
        time.sleep(1.5)
    json.dump(bank, open(outp, 'w'), ensure_ascii=False, indent=1)
    ok = sum(1 for r in bank if r['verified_by_2']['result'] == 'مطابق')
    print(ok, 'match /', len(bank))
if __name__ == '__main__': main(*sys.argv[1:3])
