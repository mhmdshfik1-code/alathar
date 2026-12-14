# الدور 7 — المحلل (v2)

**السكربت:** `v2/measure/collect.py` (لقطة) + `v2/ab/ab_compare.py` (المقارنة) + `v2/bench/yt_bench.py` (السوق).
**مصدر الأرقام:** YouTube Data API + Meta Graph API بس. أي رقم مش متاح يتكتب «مش متاح».

## المؤشرات (بالترتيب: الوصول ← الاحتفاظ ← التحويل)
| المرحلة | المؤشر | المصدر | متاح دلوقتي؟ |
|---|---|---|---|
| وصول | مشاهدات بعد 24 و72 ساعة لكل بوست | YT videos.list / FB video.views | ✅ |
| وصول | Viewed vs swiped (يوتيوب) | YouTube Analytics | ❌ (API مش متفعّل) |
| احتفاظ | averageViewPercentage / avg watch time | YouTube Analytics / FB video_insights | ❌ (API + read_insights) |
| تحويل | مشتركين جداد لكل فيديو | YouTube Analytics subscribersGained | ❌ |
| تحويل | الحفظ والمشاركة | IG insights (saved/shares) / FB shares | ❌ (instagram_manage_insights + pages_read_user_content) |
| تحويل | لايكات وتعليقات | YT statistics | ✅ |

## الإيقاع
لقطة كل 12 ساعة (عشان رقم 24 و72 ساعة يطلع من أقرب لقطة) — مهمة مجدولة بتعمل push لملف `v2/measure/RUN` فـ workflow القياس يشتغل.

## 3 أمثلة قبل / بعد
| | قبل | بعد |
|---|---|---|
| متوسط المشاهدات | «—» في صفحة الحالة من 1/12 | يوتيوب وسيط 11 / فيسبوك 203 (لقطة 14/12) |
| أسباب الضعف | «المشاهدات قليلة» | 42 من 55 ريل فيسبوك محصورين 190–240 = توزيع أولي من غير توسّع |
| التقرير الأسبوعي | مااتعملش | `v2/ab/ab_compare.py` بيطلع جدول A/B كل يوم في التجربة |
