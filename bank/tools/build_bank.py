"""من candidates.json لـ hadith_candidates.json (قبل الشرح والمراجعة التانية).
- تجميع روايات نفس الحديث (تشابه كلمات >= 0.5)
- فلتر الاختلاف: لو أي رواية في المجموعة حكمها حسن/ضعيف... المجموعة كلها برّه
- الممثل: البخاري ثم مسلم ثم غيرهم بحكم صحيح صريح
الاستخدام: python3 -I build_bank.py raw/candidates.json out.json excluded.json"""
import json, sys, datetime
from arabic import norm, has_tashkeel
from grade_rules import grade_ok, grade_bad, is_sahihayn
MIN_TASHKEEL = 0.5
def toks(s): return set(norm(s).split())
def sim(a, b):
    A, B = toks(a), toks(b)
    return len(A & B) / max(1, min(len(A), len(B)))
def cluster(recs):
    groups = []
    for r in recs:
        for g in groups:
            if g[0]['topic_id'] == r['topic_id'] and sim(g[0]['text'], r['text']) >= 0.5:
                g.append(r); break
        else:
            groups.append([r])
    return groups
def rank(r):
    b = norm(r.get('book', ''))
    return (0 if b == norm('صحيح البخاري') else 1 if b == norm('صحيح مسلم') else 2, -has_tashkeel(r['text']))
def main(inp, outp, exclp):
    recs = [r for r in json.load(open(inp)) if r.get('text') and r.get('source_url')]
    keep, excl, seen = [], [], set()
    for g in cluster(recs):
        bad = [r for r in g if grade_bad(r)]
        if bad:
            excl.append({'reason': 'اختلاف في الحكم / حكم غير الصحة', 'example': g[0]['text'][:80],
                         'conflict': [(r.get('muhaddith'), r.get('grade'), r.get('source_url')) for r in bad]}); continue
        ok = sorted([r for r in g if grade_ok(r)], key=rank)
        if not ok:
            excl.append({'reason': 'مفيش حكم صحيح صريح', 'example': g[0]['text'][:80]}); continue
        best = ok[0]
        if has_tashkeel(best['text']) < MIN_TASHKEEL:
            excl.append({'reason': 'النص مش مشكول كفاية في الدرر', 'example': best['text'][:80], 'url': best['source_url']}); continue
        if best['source_url'] in seen: continue
        seen.add(best['source_url'])
        best['_group_size'] = len(g)
        best['_other_grades'] = [(r.get('muhaddith'), r.get('grade'), r.get('source_url')) for r in g if r is not best]
        keep.append(best)
    today = datetime.date.today().isoformat()
    bank = []
    for i, r in enumerate(keep, 1):
        bank.append({'id': f'H{i:04d}', 'text': r['text'], 'source_url': r['source_url'],
            'book': r.get('book'), 'number': r.get('number'), 'narrator': r.get('narrator'),
            'grade': 'صحيح', 'graded_by': r.get('muhaddith'), 'grade_ref': r.get('book'),
            'grade_raw': r.get('grade'), 'sahihayn': is_sahihayn(r.get('book', '')),
            'sharh': None, 'topic': r['topic'], 'topic_id': r['topic_id'], 'series': r['series'],
            'verified_on': today, 'verified_by_2': None, 'other_versions': r['_other_grades']})
    json.dump(bank, open(outp, 'w'), ensure_ascii=False, indent=1)
    json.dump(excl, open(exclp, 'w'), ensure_ascii=False, indent=1)
    print(len(bank), 'kept,', len(excl), 'excluded')
if __name__ == '__main__': main(*sys.argv[1:4])
