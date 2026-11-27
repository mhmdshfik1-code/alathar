"""كام رواية تاريخية محتاجين لأول شهرين علشان نسبة الـ 40٪. كل الافتراضات مكتوبة هنا."""
import math, datetime as D
start = D.date(2026, 12, 3)              # أول دفعة (الخميس)
end = D.date(2027, 2, 2)                 # شهرين
days = (end - start).days
weeks = math.ceil(days / 7)
LONG_PER_WEEK, REELS_PER_DAY, CAROUSEL_PER_DAY = 3, 3, 1       # ARCHITECTURE 5.1
HISTORY_SHARE = 0.40
NARR_PER_LONG = 6        # ⚠ تقدير: حلقة 8–15 دقيقة فيها 5–8 روايات مقتبسة
RESERVE_TOTAL = 7
REJECT_MARGIN = 0.25     # ⚠ تقدير: هامش لأي رواية تتشال في مراجعة الحلقة
long_total = LONG_PER_WEEK * weeks
hist_long_40 = math.ceil(long_total * HISTORY_SHARE)
hist_long_series = weeks                 # جدول السلاسل: حلقة تاريخ واحدة في الأسبوع
reserve_hist = math.ceil(RESERVE_TOTAL * HISTORY_SHARE)
reels_hist = math.ceil(REELS_PER_DAY * 7 * weeks * HISTORY_SHARE)
car_hist = math.ceil(CAROUSEL_PER_DAY * 7 * weeks * HISTORY_SHARE)
eps = hist_long_40 + reserve_hist
unique_long = eps * NARR_PER_LONG
# الريلز «مشهد من التاريخ» لحظة من حلقة طويلة، والكاروسيل كمان من نفس الروايات: مش محتاجين روايات جديدة
need = math.ceil(unique_long * (1 + REJECT_MARGIN))
print(f"المدة: {start} → {end} = {days} يوم ≈ {weeks} دفعات")
print(f"حلقات طويلة كلها: {long_total}، منهم تاريخ بنسبة 40٪: {hist_long_40} (جدول السلاسل الحالي بيدي {hist_long_series} بس = {hist_long_series/long_total:.0%})")
print(f"احتياطي تاريخ: {reserve_hist} من {RESERVE_TOTAL}")
print(f"ريلز تاريخ: {reels_hist}، كاروسيل تاريخ: {car_hist} (بيعيدوا استخدام روايات الحلقات)")
print(f"روايات مختلفة للحلقات: {eps} حلقة × {NARR_PER_LONG} = {unique_long}")
print(f"المطلوب بهامش {REJECT_MARGIN:.0%}: {need} رواية")
print(f"إعادة الاستخدام: كل رواية هتطلع في ريلز/كاروسيل حوالي {(reels_hist+car_hist)/unique_long:.1f} مرة")
