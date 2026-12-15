#!/usr/bin/env python3
"""باحث v2: أنهي أحاديث البنك تصلح لريل؟ (قراية بس من bank/hadith.json + report النطق + ledger).
الناتج: v2/research/reel_fit.json  ← python3 v2/research/reel_fit.py"""
import json, re, pathlib, datetime as dt, glob
ROOT = pathlib.Path(__file__).resolve().parents[2]
bank = json.loads((ROOT / 'bank/hadith.json').read_text())
rep = json.loads((ROOT / 'production/audio/hadith/report.json').read_text())
TK = re.compile('[ً-ْٰ]')
MEANING = re.compile(r'(يعني|يَعْنِي|معناه|مَعْنَاهُ|ومعنى|وَمَعْنَى|المراد|الْمُرَادُ|أي |أَيْ |والمقصود|قال العلماء|قَالَ الْعُلَمَاءُ|فيه دليل|فِيهِ دَلِيلٌ|وفيه|وَفِيهِ)')
PHILO = re.compile(r'(كذا ثبت|كَذَا ثَبَتَ|في بعض النسخ|فِي بَعْضِ النُّسَخِ|بفتح|بِفَتْحِ|بكسر|بِكَسْرِ|بضم|بِضَمِّ|وسقط|وَسَقَطَ|رواية أبي ذر|لِأَبِي ذَرٍّ)')
last = {}
for f in glob.glob(str(ROOT / 'batch/archive/*/R-*.json')) + glob.glob(str(ROOT / 'batch/next/*/R-*.json')):
    e = json.loads(pathlib.Path(f).read_text()); d = e['id'][2:12]
    for s in e.get('segments', []):
        if s.get('type') == 'hadith' and re.match(r'\d{4}-\d\d-\d\d', d):
            last[s['id']] = max(last.get(s['id'], ''), d)
today = dt.date.today(); out = {}
for h in bank:
    ex = (h.get('sharh') or {}).get('excerpt', ''); sents = [x.strip() for x in re.split(r'[.؛]', ex) if x.strip()]
    ml = [x for x in sents if MEANING.search(x) and not PHILO.search(x)][:4]
    voiced = (rep.get(h['id']) or {}).get('decision') == 'audio'
    chars = len(h['text']); kind = 'معنى' if ml else ('لغوي/نسخ' if PHILO.search(ex) else 'غير واضح')
    lu = last.get(h['id']); fresh = (not lu) or (today - dt.date.fromisoformat(lu)).days >= 28
    fit = (1 if (voiced or chars <= 170) else 0) + (1 if kind == 'معنى' else 0) + (1 if fresh else 0)
    out[h['id']] = {'chars': chars, 'voiced': voiced, 'sharh_kind': kind, 'meaning_lines': ml, 'last_reel': lu, 'reel_fit': fit, 'series': h.get('series')}
p = ROOT / 'v2/research/reel_fit.json'; p.write_text(json.dumps(out, ensure_ascii=False, indent=1))
n = len(out); c = {k: sum(1 for v in out.values() if v['reel_fit'] == k) for k in range(4)}
print('bank', n, 'fit counts', c, 'fit>=2', sum(v['reel_fit'] >= 2 for v in out.values()),
      'meaning', sum(v['sharh_kind'] == 'معنى' for v in out.values()), 'voiced', sum(v['voiced'] for v in out.values()),
      'fit3 voiced', sum(v['reel_fit'] == 3 and v['voiced'] for v in out.values()))
