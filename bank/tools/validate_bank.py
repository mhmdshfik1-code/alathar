"""فحص البنك النهائي على حقول بند 1.2. أي حديث ناقص = خطأ. بيرجع exit 1 لو فيه مشكلة."""
import json, re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from arabic import has_tashkeel
REQ = ['id', 'text', 'source_url', 'book', 'number', 'narrator', 'grade', 'graded_by', 'grade_ref',
       'sharh', 'topic', 'series', 'verified_on', 'verified_by_2']
def problems(r):
    p = [f'حقل ناقص: {k}' for k in REQ if not r.get(k)]
    if not re.fullmatch(r'H\d{4}', r.get('id', '')): p.append('id غلط')
    src = str(r.get('source_url', ''))
    # قرار محمد 2026-11-26: الصحيحين من الشاملة مسموح لحد ما الدرر تفتح، ورابط الدرر يتضاف بعدين
    if not (src.startswith('https://dorar.net/') or (src.startswith('https://shamela.ws/book/') and r.get('sahihayn') and r.get('dorar_url_pending'))):
        p.append('الرابط مش من الدرر (ولا من الشاملة لحديث في الصحيحين)')
    if r.get('grade') != 'صحيح': p.append('الحكم مش صحيح')
    if has_tashkeel(r.get('text', '')) < 0.5: p.append('مش مشكول كفاية')
    v = r.get('verified_by_2') or {}
    if v.get('result') != 'مطابق': p.append('المراجعة التانية مش مطابقة')
    s = r.get('sharh') or {}
    for k in ['book', 'juz', 'page', 'url', 'excerpt']:
        if not s.get(k): p.append(f'الشرح ناقص: {k}')
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(r.get('verified_on', ''))): p.append('تاريخ التحقق غلط')
    return p
if __name__ == '__main__':
    bank = json.load(open(sys.argv[1])); bad = 0
    ids = [r.get('id') for r in bank]
    if len(ids) != len(set(ids)): print('ids مكررة'); bad += 1
    for r in bank:
        p = problems(r)
        if p: bad += 1; print(r.get('id'), '|', '; '.join(p))
    print(f'{len(bank) - bad} سليم من {len(bank)}')
    sys.exit(1 if bad else 0)
