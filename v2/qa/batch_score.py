#!/usr/bin/env python3
"""يحسب درجة مراجع v2 لكل ريل في فولدر بعد الرندر: python3 v2/qa/batch_score.py <src_dir> <out_dir>
بياخد المقاييس من qa-v2.json (ci/qa.py) والـ timeline. البوابات: reviews.py pass + ci/qa.py pass، غير كده الدرجة 0."""
import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from score import score
src, out = map(pathlib.Path, sys.argv[1:3])
qa = json.loads((out / 'qa-v2.json').read_text()).get('items', {}) if (out / 'qa-v2.json').exists() else {}
rv = json.loads((src / 'review.json').read_text()).get('episodes', {}) if (src / 'review.json').exists() else {}
res = {}
for p in sorted(src.glob('*.json')):
    if p.name in ('review.json', 'plan.json'): continue
    ep = json.loads(p.read_text()); k = ep['id']
    if ep.get('format') != 'reel': continue
    q = qa.get(k, {}); tlp = out / f'{k}.timeline.json'
    r = score(ep, q.get('metrics'), json.loads(tlp.read_text()) if tlp.exists() else None, ep.get('yt_title'))
    gates = {'reviews': (rv.get(p.name) or {}).get('pass'), 'qa_v1': q.get('pass')}
    if not all(gates.values()):
        r['score_raw'] = r['score']; r['score'] = 0.0; r['pass'] = False
    r['gates'] = gates; res[k] = r
print(json.dumps(res, ensure_ascii=False, indent=1))
