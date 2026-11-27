"""الحديث يتحسب على الموضوع بس لو جملة البحث كاملة موجودة متتالية في المتن (مش كلمات متفرقة)."""
import re
from arabic import norm
PRE = ('و', 'ف', 'ب', 'ل', 'ك', 'ال', 'وال', 'فال', 'بال', 'لل', 'س')
def tok_eq(k, w):
    if k == w: return True
    if len(k) < 3: return False
    for p in PRE:
        if w.startswith(p) and w[len(p):] == k: return True
        if w.startswith(p) and len(k) >= 4 and w[len(p):].startswith(k): return True
    return len(k) >= 4 and w.startswith(k) and len(w) - len(k) <= 2
def phrase_in(kw, text):
    k = norm(kw).split(); w = norm(text).split()
    return any(all(tok_eq(k[j], w[i + j]) for j in range(len(k))) for i in range(len(w) - len(k) + 1))
def relevant(topic, matn):
    return any(phrase_in(kw, matn) for kw in topic['keywords'] + topic.get('keywords_extra', []))

STOP = set(norm(w) for w in 'لا تقوم الساعة حتى قال رسول الله النبي إن أن من في على يا ما إذا ثم عن إلى هذا صلى عليه وسلم يوم القيامة الناس رجل كان فقال قالوا وهو هو لهم له لكم أو و'.split())
def lemma_of(excerpt):
    """الجملة اللي الشارح بيشرحها: «قوله [صلى الله عليه وسلم] [رقم] (…)»."""
    head = excerpt[:520]
    m = re.match(r'\s*(قَوْلُهُ|قوله|قَوْله|قَوْلُهَا|قولها)[^(]{0,60}?\(([^)]{3,420})\)', head)
    if m:
        lem = m.group(2)
    else:
        m = re.match(r'\s*(قَوْلُهُ|قوله|قَوْله|قَوْلُهَا|قولها)\s*:?\s*(.{3,120}?)[.،:؛]', head)
        if not m: return None
        lem = m.group(2)
    lem = re.sub(r'صَلَّى اللَّهُ عَلَيْهِ وَسَلَّمَ|صلى الله عليه وسلم|\[[٠-٩0-9]+\]', ' ', lem)
    return lem.strip()
def lemma_ok(lemma, matn):
    """الجملة المشروحة (أو أولها: 3 كلمات على الأقل، منهم 2 مميزين) لازم تكون متتالية في متن حديثنا."""
    if not lemma: return False
    t = norm(lemma).split()[:10]
    for k in range(len(t), 2, -1):
        if len([x for x in t[:k] if x not in STOP]) >= 2 and phrase_in(' '.join(t[:k]), matn): return True
    return len(t) == 2 and all(x not in STOP for x in t) and phrase_in(' '.join(t), matn)
