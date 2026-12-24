"""دعوة المتابعة في آخر كل ريل وفي الكابشن (🔒 قرار محمد 2026-12-18، ARCHITECTURE 5.4).
مصدر واحد للنص: الرندر (cinema.py / cinema_v2.py) والكابشن (ci/caption.py) ومراجع الجودة (ci/qa.py) بيقروا من هنا.
- بتيجي **بعد** «والله أعلم» + المصدر (الختام المطلوب في بند 6 مايتكسرش)، بصوت كريم ومكتوبة، وصمت تام تحتها.
- صادقة: «الجزء الثاني يكمل الحكاية» بتتقال بس لو الريل فعلاً جزء أول ليه جزء تاني في نفس الدفعة (حقل "part")،
  وغير كده «ليصلك الحديث القادم» (ودي حقيقة: فيه ريلز كل يوم). مفيش تهويل ولا وعود.
حقل الجزء في ملف الريل (اختياري، جزئين بس): "part": {"n": 1, "of": 2, "next": "R-YYYY-MM-DD-2"} أو {"n": 2, "of": 2, "prev": "R-..."}.
ci/reviews.py بيتأكد إن الزوج موجود في نفس الدفعة، وci/publish.py مابينشرش الجزء الأول إلا لو التاني جاهز وعدّى،
ولا التاني إلا بعد الأول على نفس المنصة."""
import re

# (المنطوق المشكول لكريم، المكتوب على الشاشة وفي الترجمة)
DEFAULT = ('تَابِعِ الْأَثَرَ، لِيَصِلَكَ الْحَدِيثُ الْقَادِمُ.', 'تابِعِ «الأثر» ليصلك الحديث القادم')
NEXT_PART = ('تَابِعِ الْأَثَرَ، فَالْجُزْءُ الثَّانِي يُكْمِلُ الْحِكَايَةَ.', 'تابِعِ «الأثر»… فالجزء الثاني يكمل الحكاية')
LAST_PART = ('تَابِعِ الْأَثَرَ، لِتَصِلَكَ الْحِكَايَةُ الْقَادِمَةُ.', 'تابِعِ «الأثر» لتصلك الحكاية القادمة')

ORD = {1: 'الأول', 2: 'الثاني', 3: 'الثالث'}
CAPTION_DEFAULT = '🔔 تابِع «الأثر» ليصلك الحديث القادم، واحفظه وانشره لمن تحب.'
CAPTION_V3 = '🔔 تابِع «الأثر» ليصلك الحديث القادم.'  # الفريق v3 (§16): طلب واحد بس في الريل = المتابعة
CAPTION_NEXT = '⏭️ الجزء الثاني ينزل بعده على «الأثر» — تابِعنا حتى لا يفوتك.'
CAPTION_PREV = '⏮️ هذا هو الجزء {n} — والجزء الأول منشور على «الأثر». تابِعنا ليصلك القادم.'


def part(ep):
    p = ep.get('part') or {}
    return p if isinstance(p, dict) and p.get('n') and p.get('of') else None


def cta(ep):
    """(المنطوق، المكتوب) لريل معيّن."""
    p = part(ep)
    if p and p['n'] < p['of']:
        return NEXT_PART
    if p and p['n'] > 1:
        return LAST_PART
    return DEFAULT


def caption_line(ep):
    p = part(ep)
    if p and p['n'] < p['of']:
        return CAPTION_NEXT
    if p and p['n'] > 1:
        return CAPTION_PREV.format(n=ORD.get(p['n'], str(p['n'])))
    return CAPTION_V3 if ep.get('engine') == 'v3' else CAPTION_DEFAULT


def part_label(ep):
    """«الجزء 1/2» للعنوان (يوتيوب) وأول سطر في الكابشن."""
    p = part(ep)
    return f"الجزء {p['n']}/{p['of']}" if p else ''


def _k(text):
    return re.sub(r'[^\u0621-\u064A]', '', re.sub('[\u064B-\u0652\u0670]', '', text or '')).replace('أ', 'ا').replace('إ', 'ا')


def is_follow(text):
    """سطر ترجمة هو دعوة المتابعة؟ (لمراجع الجودة)."""
    return _k(text).startswith('تابعالاثر')


def caption_has(cap):
    """الكابشن فيه دعوة متابعة؟"""
    return any('تابع' in _k(ln) and 'الاثر' in _k(ln) for ln in (cap or '').split('\n'))


def ensure_caption(cap, ep, ai_marker='بمساعدة الذكاء الاصطناعي'):
    """كابشن مكتوب قبل كده (احتياطي/كاروسيل قديم) من غير دعوة متابعة: بنحطها قبل سطر إفصاح الذكاء الاصطناعي."""
    if caption_has(cap):
        return cap
    ln = caption_line(ep); lines = cap.split('\n')
    for i, x in enumerate(lines):
        if ai_marker in x:
            return '\n'.join(lines[:i] + [ln, ''] + lines[i:])
    return cap.rstrip() + '\n\n' + ln
