# تشغيل البنك كامل من الشاملة (قرار 2026-11-26). من فولدر bank/tools
cd "$(dirname "$0")"
python3 -I shamela_fetch.py ../topics.json ../raw/candidates_shamela.json 2>/tmp/sh/fetch.log
python3 -I build_shamela.py ../raw/candidates_shamela.json ../stage1.json
python3 -I shamela_verify2.py ../stage1.json ../stage2.json 2>/tmp/sh/v2.log
python3 -I shamela_sharh.py ../stage2.json ../stage3.json 2>/tmp/sh/sh.log
python3 -I finalize_shamela.py ../stage3.json ../hadith.json ../excluded_shamela.json
python3 -I validate_bank.py ../hadith.json | tail -3
echo PIPELINE_DONE
