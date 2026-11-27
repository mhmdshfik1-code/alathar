"""تطبيع النص العربي للمقارنة (نسخة مستقلة لأدوات الإنتاج)."""
import re
DIAC = re.compile('[ؐ-ًؚ-ٰٟۖ-ۭ]')
TATWEEL = 'ـ'
PUNCT = re.compile(r'[^ء-ي\s]')
SAW = 'ﷺ'
SAW_SPOKEN = 'صَلَّى اللهُ عَلَيْهِ وَسَلَّمَ'

def spoken(text: str) -> str:
    """النص اللي هيتقري: ﷺ بتتنطق كاملة، وعلامات التنصيص بتتشال."""
    t = text.replace(SAW, SAW_SPOKEN).replace('\uFD41', 'رَضِيَ اللهُ عَنْهُ').replace('\uFD42', 'رَضِيَ اللهُ عَنْهَا').replace(TATWEEL, '')
    t = re.sub(r'[«»"“”()\[\]]', '', t)
    return re.sub(r'\s+', ' ', t).strip()

def letters(text: str) -> str:
    """حروف بس من غير تشكيل، مع توحيد الهمزات والتاء المربوطة والألف المقصورة."""
    t = DIAC.sub('', spoken(text))
    t = re.sub('[أإآٱ]', 'ا', t)
    t = t.replace('ى', 'ي').replace('ة', 'ه').replace('ؤ', 'و').replace('ئ', 'ي')
    t = PUNCT.sub(' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    # حروف بتتكتب ومابتتنطقش (مش غلط نطق): واو «عمرو»، وألف واو الجماعة
    t = re.sub(r'(?<!\S)عمرو(?!\S)', 'عمر', t)
    t = re.sub(r'وا(?=\s|$)', 'و', t)
    return t

HARAKAT = 'ًٌٍَُِْ'
PAUSE = r'[.!?؟…]'  # الوقف في آخر الجملة بس (ملاحظة محمد 2026-11-26: الوقف عند كل فاصلة خلّى الكلام متقطع)

def _waqf_word(w):
    """الوقف: آخر الكلمة قبل وقفة بيتسكّن (قاعدة النطق العربي)، والتنوين المنصوب بيبقى ألف، والتاء المربوطة هاء ساكنة."""
    core = w.rstrip(HARAKAT)
    tail = w[len(core):]
    if core.endswith('ا') and 'ً' in (w[-3:]):          # ـًا ← ـَا
        return re.sub('ً', 'َ', w)
    if 'ً' in tail and not core.endswith('ة'):            # تنوين فتح من غير ألف (زي ـًى/ـءً)
        return core + 'َ'
    if core.endswith('ة'):
        return core + 'ْ'
    if core.endswith(('ا', 'ى', 'و', 'ي')) and not tail:        # حرف مد
        return w
    return core + 'ْ'

def for_tts(text):
    """النص اللي بيروح لمحرك الصوت: spoken + أحكام الوقف عند كل علامة ترقيم وآخر النص."""
    t = spoken(text)
    out = re.sub(r'(\S+?)(\s*(?:' + PAUSE + r')+|\s*$)',
                 lambda m: (_waqf_word(m.group(1)) if re.search('[ء-ي]', m.group(1)) else m.group(1)) + m.group(2), t)
    return out
