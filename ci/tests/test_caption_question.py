"""سؤال الكابشن: بيعدّي الصادق، وبيقف عند الفتوى والخلاف والسياسة والميعاد وطلب التفاعل."""
import json, pathlib, sys
R = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / 'ci'))
from caption import caption, question_errors as E
ep = json.loads((R / 'v3/pilot/R-V3-P3.json').read_text(encoding='utf-8'))
q = lambda s: E({**ep, 'caption_question': s})
GOOD = ['ما أقرب نعمة عندك نسيت أن تشكر الله عليها؟', 'أي صفحة من السيرة أثرت فيك أكثر؟', 'ما العمل الصغير الذي تحب أن تداوم عليه؟', 'ماذا يساعدك على القيام إلى الصلاة في أول وقتها؟']
BAD = ['هل يجوز إطالة الثوب؟', 'متى تقوم الساعة؟', 'اكتب في التعليقات: هل أنت مستعد؟', 'أيهما أفضل، مكة أم المدينة؟', 'هل ترى هذا في زماننا؟', 'ما حكم الإسبال؟', 'شاركنا رأيك، ما النعمة؟', 'جملة من غير سؤال', 'أول؟ وثان؟', '']
for s in GOOD: assert not q(s), (s, q(s))
for s in BAD: assert q(s), s
assert not E(ep) and '💭' not in caption(ep)
c = caption({**ep, 'caption_question': GOOD[0]}); assert c.index('💭') < c.index('بمساعدة الذكاء الاصطناعي') and c.count(GOOD[0]) == 1
print('سؤال الكابشن: ok')
