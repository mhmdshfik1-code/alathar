#!/usr/bin/env python3
"""فحص سكربت حلقة «الأثر» على rules/blocklist.txt.

الاستخدام:
    python3 rules/check_script.py episode.txt [blocklist.txt]
الخروج: 0 = نضيف، 1 = مرفوض (فيه كلمة ممنوعة)، 2 = خطأ في الاستخدام.

[BLOCK]   ممنوع في أي حتة.
[CONTEXT] ممنوع برّه [[HADITH ...]] / [[AYAH ...]] / [[HISTORY ...]] (نص من البنك).
"""
import re
import sys
from pathlib import Path

AR = "ء-ي"
DIACRITICS = re.compile("[ؐ-ًؚ-ٰٟۖ-ۭـ]")
QUOTE_SPAN = re.compile(r"\[\[(HADITH|AYAH|HISTORY)\b[^\]]*\]\].*?\[\[/\1\]\]", re.S)
PREFIX = r"(?:و|ف)?(?:ب|ل|ك)?(?:ال|لل)?"
SUFFIX = r"(?:ي|يه|ية|يون|يين|يات|ه|ها|هم|ين|ون)?"
EASTERN = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def norm(s: str) -> str:
    s = DIACRITICS.sub("", s).translate(EASTERN)
    s = re.sub("[أإآٱ]", "ا", s)
    return s.replace("ى", "ي")


def term_regex(term: str) -> re.Pattern:
    if term.startswith("re:"):
        return re.compile(term[3:])
    t = norm(term)
    if " " not in t and t.startswith("ال") and len(t) > 4:
        t = t[2:]  # السوابق بتغطي «ال»
    body = r"\s+".join(re.escape(w) for w in t.split())
    return re.compile(rf"(?<![{AR}]){PREFIX}{body}{SUFFIX}(?![{AR}])")


def load(path: Path):
    rules, section = [], None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line in ("[BLOCK]", "[CONTEXT]"):
            section = line[1:-1]
            continue
        if section:
            rules.append((section, line, term_regex(line)))
    return rules


def check(text: str, rules):
    full = norm(text)
    outside = QUOTE_SPAN.sub(lambda m: " " + "\n" * m.group(0).count("\n"), full)
    hits = []
    for section, term, rx in rules:
        target = full if section == "BLOCK" else outside
        for m in rx.finditer(target):
            line_no = target.count("\n", 0, m.start()) + 1
            hits.append((section, term, m.group(0), line_no))
    return hits


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    script = Path(sys.argv[1])
    bl = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).with_name("blocklist.txt")
    hits = check(script.read_text(encoding="utf-8"), load(bl))
    if not hits:
        print(f"OK: {script} نضيف")
        return 0
    print(f"REJECTED: {script} فيه {len(hits)} مخالفة")
    for section, term, found, ln in sorted(hits, key=lambda h: h[3]):
        where = "" if section == "BLOCK" else " (برّه الاقتباس)"
        print(f"  سطر {ln}: «{found}» ← {term} [{section}]{where}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
