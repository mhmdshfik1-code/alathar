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
echo "== المراجعات التلاتة على أمثلة"
T=$(mktemp -d); cp -r ci/fixtures/. "$T"/
python3 ci/reviews.py "$T/good" >/dev/null
if python3 ci/reviews.py "$T/bad" >/dev/null; then echo "الحلقة الغلط عدّت! المراجعة بايظة"; exit 1; fi
python3 ci/reviews.py "$T/bad" --reserve "$T/reserve" >/dev/null
echo "== مراجع الجودة الدائم (النص)"
python3 ci/qa.py "$T/good" --text >/dev/null
if python3 ci/qa.py "$T/bad" --text >/dev/null; then echo "الحلقة الغلط عدّت مراجع الجودة! المراجع بايظ"; exit 1; fi
echo "كله سليم"
