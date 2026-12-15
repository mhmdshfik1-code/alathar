#!/usr/bin/env python3
"""مراجع v2 المستقل: درجة من 10 لكل ريل بمعايير مكتوبة (v2/qa/rubric.json)، محسوبة بالكود بس.
  python3 v2/qa/score.py <episode.json> [--metrics qa_item.json] [--timeline x.timeline.json] [--yt-title "..."]
  أو كمكتبة: score(ep, metrics, timeline, yt_title) -> dict
البوابات (reviews.py و ci/qa.py) بتشتغل قبله؛ لو أي بوابة فشلت الدرجة = 0."""
import json, re, sys, pathlib
R = json.loads((pathlib.Path(__file__).with_name('rubric.json')).read_text())['reel']
MIN = json.loads((pathlib.Path(__file__).with_name('rubric.json')).read_text())['min_score']
TASHKEEL = re.compile('[ً-ْٰ]')
HYPE = re.compile(r'(سر\b|أسرار|أخطر|لن تصدق|صادم|مرعب|رعب|كارثة|عاجل|حقيقة مخفية|لا يعرفه أحد|أعظم يوم)')
CURIOUS = re.compile(r'(\?|؟|لماذا|لِمَاذَا|كيف|كَيْفَ|ماذا|مَاذَا|مَنْ\b|متى|مَتَى|أين|أَيْنَ|هل|هَلْ|واحد|ثلاث|أربع|خمس|ست|سبع|عشر|أول|آخر|كَهَاتَيْنِ|بَيْنَ)')
SHARH = re.compile(r'(النووي|النَّوَوِيُّ|النَّوَوِيّ|ابن حجر|ابْنُ حَجَرٍ|القرطبي|الْقُرْطُبِيُّ|ابن كثير|ابْنُ كَثِيرٍ|قَالَ الْعُلَمَاءُ)')
LESSON = re.compile(r'(الدَّرْسُ|الدرس|الْعِبْرَةُ|العبرة|فَاعْمَلْ|فاعمل|فَبَادِرْ|بَادِرْ|اعْمَلْ|وَمَا يَعْنِينَا|فَلْنَ|احْرِصْ|فَاسْتَعِدَّ|تُبْ|فَتُبْ|اسْتَعِدَّ)')
CTA = re.compile(r'(احْفَظْ|احفظ|أَرْسِلْ|أرسل|انْشُرْ|انشر|شَارِكْ|شارك)')
SERIES = re.compile(r'(الْحَلْقَةَ|الحلقة|سِلْسِلَة|سلسلة|تَابِعْ|تابع|اكْتُبْ فِي التَّعْلِيقَاتِ|في التعليقات|التَّعْلِيقَاتِ|كَامِلَةً عَلَى الْقَنَاةِ)')


def lin(x, full, zero):
    if x is None: return 0.0
    if full < zero: return 1.0 if x <= full else 0.0 if x >= zero else (zero - x) / (zero - full)
    return 1.0 if x >= full else 0.0 if x <= zero else (x - zero) / (full - zero)


def score(ep, m=None, tl=None, yt_title=None):
    m = m or {}; segs = ep.get('segments', []); nar = [s.get('text', '') for s in segs if s.get('type') == 'narration']
    hook = ep.get('hook') or (nar[0] if nar else '')
    first_sent = re.split(r'[.!؟?،]', TASHKEEL.sub('', hook))[0].split()
    title_s = None
    if tl:
        for s in tl.get('segments', []):
            if s['type'] == 'title': title_s = s['end'] - s['start']
    elif any(s.get('type') == 'title' for s in segs):
        title_s = 1.5  # الرندر الحالي (cinema.py): كارت العنوان في الريل 1.5 ث
    out = {}
    def put(group, key, frac, note=''):
        it = R[group]['items'][key]; out.setdefault(group, {})[key] = {'got': round(it['pts'] * max(0, min(1, frac)), 3), 'of': it['pts'], 'note': note}
    I = R['hook']['items']
    fw = m.get('first_word_at'); put('hook', 'first_word_s', lin(fw, I['first_word_s']['full_at'], I['first_word_s']['zero_at']), f'أول كلمة {fw}')
    put('hook', 'no_silent_title', 1.0 if (title_s or 0) <= I['no_silent_title']['max_s'] else 0.0, f'كارت عنوان {title_s}')
    put('hook', 'hook_words', 1.0 if 0 < len(first_sent) <= I['hook_words']['max'] else 0.0, f'{len(first_sent)} كلمة')
    put('hook', 'hook_curiosity', 1.0 if CURIOUS.search(hook) else 0.0)
    put('hook', 'hook_honest', 0.0 if HYPE.search(TASHKEEL.sub('', hook + ' ' + ep.get('title', ''))) else 1.0)
    I = R['retention']['items']; d = m.get('duration')
    b, o = I['duration']['best'], I['duration']['ok']
    put('retention', 'duration', 1.0 if d and b[0] <= d <= b[1] else 0.5 if d and o[0] <= d <= o[1] else 0.0, f'{d} ث')
    put('retention', 'silence_share', lin(m.get('silence_share'), I['silence_share']['full_at'], I['silence_share']['zero_at']), f"{m.get('silence_share')}")
    th = max(m.get('text_holds') or [0]); put('retention', 'text_hold', 1.0 if th <= I['text_hold']['max_s'] else 0.0, f'{th} ث')
    stl = m.get('silent_tail', 0.0 if m.get('duration') else None);  # ci/qa.py مابيكتبش silent_tail لو مفيش صمت في الآخر
    put('retention', 'silent_tail', 1.0 if stl is not None and stl <= I['silent_tail']['max_s'] else 0.0, f'{stl} ث')
    allnar = ' '.join(nar)
    put('value', 'one_hadith', 1.0 if sum(1 for s in segs if s.get('type') in ('hadith', 'history')) == 1 else 0.0)
    put('value', 'sharh_named', 1.0 if SHARH.search(allnar) else 0.0)
    put('value', 'lesson', 1.0 if LESSON.search(allnar) else 0.0)
    put('value', 'soft_cta', 1.0 if CTA.search(nar[-1] if nar else '') else 0.0)
    put('value', 'series_hook', 1.0 if SERIES.search(allnar) else 0.0)
    t = yt_title if yt_title is not None else ep.get('title', '')
    plain = TASHKEEL.sub('', t); I = R['packaging']['items']
    put('packaging', 'title_len', 1.0 if I['title_len']['range'][0] <= len(plain) <= I['title_len']['range'][1] else 0.0, f'{len(plain)} حرف')
    put('packaging', 'title_plain', 1.0 if len(TASHKEEL.findall(t)) <= 2 else 0.0)
    cc = (m.get('cover') or {}).get('contrast'); put('packaging', 'cover_contrast', 1.0 if cc and cc >= I['cover_contrast']['min'] else 0.0, f'تباين {cc}')
    tot = round(sum(x['got'] for g in out.values() for x in g.values()), 2)
    return {'id': ep.get('id'), 'score': tot, 'pass': tot >= MIN, 'min': MIN, 'groups': {g: round(sum(x['got'] for x in v.values()), 2) for g, v in out.items()}, 'detail': out}


if __name__ == '__main__':
    a = sys.argv[1:]; ep = json.load(open(a[0])); m = tl = yt = None
    if '--metrics' in a: m = json.load(open(a[a.index('--metrics') + 1]))
    if '--timeline' in a: tl = json.load(open(a[a.index('--timeline') + 1]))
    if '--yt-title' in a: yt = a[a.index('--yt-title') + 1]
    print(json.dumps(score(ep, m, tl, yt), ensure_ascii=False, indent=1))
