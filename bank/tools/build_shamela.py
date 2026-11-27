"""تجميع مرشحين الشاملة (قبل المراجعة التانية والشرح).
- نفس الفقرة (الكتاب + الرقم + النص) في أكتر من موضوع: بتفضل في أول موضوع بس
- روايات متطابقة تقريباً (تشابه >= 0.8) في نفس الموضوع: واحدة بس (البخاري الأول ثم مسلم)، والباقي في other_versions
الاستخدام: python3 -I build_shamela.py ../raw/candidates_shamela.json ../stage1.json"""
import json, sys, pathlib, datetime
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from arabic import norm
def toks(s): return set(norm(s).split())
def sim(a, b):
    A, B = toks(a), toks(b); return len(A & B) / max(1, min(len(A), len(B)))
def main(inp, outp):
    recs = json.load(open(inp)); seen = set(); uniq = []
    for r in recs:
        k = (r['book'], r['number'], norm(r['text']))
        if k in seen: continue
        seen.add(k); uniq.append(r)
    uniq.sort(key=lambda r: (r['topic_id'], 0 if r['book'] == 'صحيح البخاري' else 1))
    groups = []
    for r in uniq:
        for g in groups:
            if g[0]['topic_id'] == r['topic_id'] and sim(g[0]['matn'], r['matn']) >= 0.8: g.append(r); break
        else: groups.append([r])
    today = datetime.date.today().isoformat(); out = []
    for g in groups:
        b = g[0]
        out.append({'text': b['text'], 'source_url': b['source_url'], 'source_site': 'shamela', 'edition': b['edition'],
            'dorar_url': None, 'dorar_url_pending': True,
            'book': b['book'], 'number': b['number'], 'narrator': b['narrator'],
            'grade': 'صحيح', 'graded_by': 'البخاري' if b['book'] == 'صحيح البخاري' else 'مسلم',
            'grade_ref': b['book'] + ' (أحاديث الصحيحين صحيحة بذاتها، بند 1.1)', 'sahihayn': True,
            'juz': b['juz'], 'page': b['page'], 'sharh': None,
            'topic': b['topic'], 'topic_id': b['topic_id'], 'series': b['series'], 'series_id': b['series_id'],
            'verified_on': today, 'verified_by_2': None,
            'topic_source': b.get('topic_source', 'keyword'), 'spans_next_page': b.get('spans_next_page', False),
            'other_versions': [(x['book'], x['number'], x['source_url']) for x in g[1:]]})
    json.dump(out, open(outp, 'w'), ensure_ascii=False, indent=1)
    print(len(out), 'entries from', len(recs), 'candidates')
if __name__ == '__main__': main(*sys.argv[1:3])
