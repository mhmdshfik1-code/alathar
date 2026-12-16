#!/usr/bin/env python3
"""رندر جزئي (v2/ab/ONLY): ندمج نتايج الريلز اللي اترندرت بس فوق النتايج القديمة، علشان الباقي مايتعلّمش فاشل.
الاستخدام: merge_results.py <ONLY> <old_results_dir> <out_dir>"""
import json, sys, pathlib
only = set(pathlib.Path(sys.argv[1]).read_text().split()); old = pathlib.Path(sys.argv[2]); out = pathlib.Path(sys.argv[3])
s_old = json.loads((old / 'score-v2.json').read_text()); s_new = json.loads((out / 'score-v2.json').read_text())
s_old.update({k: v for k, v in s_new.items() if k in only})
(out / 'score-v2.json').write_text(json.dumps(s_old, ensure_ascii=False, indent=1))
q_old = json.loads((old / 'qa-v2.json').read_text()); q_new = json.loads((out / 'qa-v2.json').read_text())
q_old['items'].update({k: v for k, v in q_new.get('items', {}).items() if k in only})
(out / 'qa-v2.json').write_text(json.dumps(q_old, ensure_ascii=False, indent=1))
print('merged', sorted(only), {k: s_old[k].get('score') for k in only if k in s_old})
