#!/usr/bin/env bash
# فحص سريع لأدوات المراجعة نفسها (أقل من دقيقة). أي فشل = الدفعة ماتتجهزش.
set -euo pipefail
cd "$(dirname "$0")/.."
echo "== البنك (بند 1.2)"; (cd bank/tools && python3 -I validate_bank.py ../hadith.json | tail -1)
echo "== أدوات البنك"; python3 -I -c "
import sys; sys.path.insert(0,'bank/tools/tests'); import test_tools as t
[getattr(t,n)() for n in dir(t) if n.startswith('test_')]; print('ok')"
echo "== قايمة الكلمات الممنوعة"
python3 rules/check_script.py rules/tests/clean.txt
python3 rules/check_script.py rules/tests/false_positives.txt
if python3 rules/check_script.py rules/tests/dirty.txt >/dev/null; then echo "dirty.txt عدّى! الفحص بايظ"; exit 1; fi
echo "== الصوت المعتمد بس (7)"
python3 -I -c "
import json; c = json.load(open('production/tools/voice_config.json'))
assert c['engine'] == 'piper' and c['clean'] == 'soft' and c['piper']['model'].endswith('/kareem.onnx') and c['piper']['sha256'].startswith('9e95cab07b67'), 'الصوت اتغيّر من غير اعتماد محمد'
print('ok')"
echo "== المراجعات التلاتة على أمثلة"
T=$(mktemp -d); cp -r ci/fixtures/. "$T"/
python3 ci/reviews.py "$T/good" >/dev/null
if python3 ci/reviews.py "$T/bad" >/dev/null; then echo "الحلقة الغلط عدّت! المراجعة بايظة"; exit 1; fi
python3 ci/reviews.py "$T/bad" --reserve "$T/reserve" >/dev/null
if python3 ci/reviews.py "$T/parts_bad" >/dev/null; then echo "«جزء 1/2» من غير جزء تاني عدّى! (5.4)"; exit 1; fi
echo "== دعوة المتابعة (5.4)"
python3 -I -c "
import sys, json; sys.path[:0] = ['production/tools', 'ci']; import follow as F; from caption import caption
assert F.is_follow(F.cta({})[1]) and F.is_follow(F.cta({'part': {'n': 1, 'of': 2}})[1]) and F.is_follow(F.cta({'part': {'n': 2, 'of': 2}})[1])
assert 'الْجُزْءُ الثَّانِي' in F.cta({'part': {'n': 1, 'of': 2}})[0]
assert 'الجزء الثاني' not in F.cta({})[1] and 'الجزء' not in F.cta({'part': {'n': 2, 'of': 2}})[1]
for f in ('T-REEL-1', 'T-REEL-P1', 'T-REEL-P2', 'T-CAR-1'):
    c = caption(json.load(open('ci/fixtures/good/' + f + '.json'))); assert F.caption_has(c) and 'بمساعدة الذكاء الاصطناعي' in c, f
    assert c.index('تابِع') < c.index('بمساعدة الذكاء الاصطناعي'), f
print('ok')"
echo "== مراجع الجودة الدائم (النص)"
python3 ci/qa.py "$T/good" --text >/dev/null
if python3 ci/qa.py "$T/bad" --text >/dev/null; then echo "الحلقة الغلط عدّت مراجع الجودة! المراجع بايظ"; exit 1; fi
python3 ci/tests/test_caption_question.py
echo "== الفريق v3 (§16): خطة يوتيوب + المراجع المستقل"
python3 v3/tests/test_publish_v3.py; python3 v3/tests/test_readings.py
python3 v3/reviewer/score_v3.py v3/pilot --text >/dev/null
! python3 v3/reviewer/score_v3.py v3/pilot/rejected --text >/dev/null || { echo '⛔ المراجع عدّى ريل نصه صمت'; exit 1; }
echo "== فحص الريل النهائي (7.1)"; python3 ci/tests/test_final_check.py
echo "كله سليم"
