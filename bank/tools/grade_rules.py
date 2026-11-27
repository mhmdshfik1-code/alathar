"""قواعد الحكم (بند 1.1). أي حاجة مش في القايمة البيضا = برّه."""
from arabic import norm
SAHIHAYN = {norm('صحيح البخاري'), norm('صحيح مسلم')}
WHITELIST = {norm(x) for x in [
    'صحيح', '[صحيح]', 'صحيح [أورده في صحيحه]', 'أورده في صحيحه', 'صحيح على شرط الشيخين',
    'صحيح على شرط البخاري', 'صحيح على شرط مسلم', 'متفق عليه', 'صحيح [متفق عليه]']}
REJECT_WORDS = [norm(w) for w in ['حسن', 'ضعيف', 'منكر', 'موضوع', 'لا يصح', 'شاذ', 'مرسل', 'موقوف',
                                  'منقطع', 'باطل', 'لا أصل', 'فيه', 'إسناده', 'مختلف', 'معلول', 'غريب']]
def is_sahihayn(book): return norm(book) in SAHIHAYN
def grade_ok(rec):
    """True = الحكم صحيح صريح. 'إسناده صحيح' مرفوض بقاعدة الشك (حكم على السند مش المتن)."""
    g = norm(rec.get('grade', ''))
    if any(w in g for w in REJECT_WORDS): return False
    if is_sahihayn(rec.get('book', '')): return True
    return g in WHITELIST
def grade_bad(rec):
    """True = فيه حكم صريح بغير الصحة (يستبعد المجموعة كلها)."""
    g = norm(rec.get('grade', ''))
    return any(w in g for w in REJECT_WORDS[:9])
