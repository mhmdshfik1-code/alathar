"""تطبيع النص العربي للمطابقة بس (النص المحفوظ في البنك بيفضل زي ما هو)."""
import re, unicodedata
TASHKEEL = re.compile(r'[ؐ-ًؚ-ٰٟۖ-ۭـ]')
def norm(s: str) -> str:
    s = unicodedata.normalize('NFC', s or '')
    s = TASHKEEL.sub('', s)
    s = re.sub('[إأآٱ]', 'ا', s)
    s = s.replace('ى', 'ي').replace('ة', 'ه').replace('ؤ', 'و').replace('ئ', 'ي')
    s = re.sub(r'[^ء-ي0-9 ]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()
def has_tashkeel(s: str) -> float:
    letters = len(re.findall(r'[ء-ي]', s or ''))
    marks = len(re.findall(r'[ً-ْ]', s or ''))
    return marks / letters if letters else 0.0
