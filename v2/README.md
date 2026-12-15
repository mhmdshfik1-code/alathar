# الأثر v2 — فريق محترف جنب v1

> فرع `claude/project-thread-ppa23u`، فولدر `v2/` بس. **ممنوع أي تعديل في ملفات v1 أو مواعيده** — v2 بيورّث أدوات v1 ويستخدمها قراية.
> الثوابت زي v1 حرفياً: الصحيح بس من البنك، من غير موسيقى أو إيقاع، صمت تام تحت الراوي، من غير سياسة ولا فتاوى ولا ربط بأحداث معاصرة، إفصاح AI على كل بوست، نبرة وثائقية هادية من غير تخويف.

## الترتيب
| | الملف | الحالة |
|---|---|---|
| 0) القياس والتوزيع | `measure/collect.py` + `.github/workflows/v2-measure.yml` | ✅ شغال (لقطات في `measure/snapshots/`) |
| 1) جرد الفريق | `team/INVENTORY.md` | ✅ |
| 2) Benchmarks + معيار | `bench/BENCHMARKS.md`، `bench/yt_bench.py`، `qa/rubric.json`، `qa/score.py` | ✅ |
| 3) الأدوار | `roles/01..07*.md` (برومبت/سكربت + checklist + 3 قبل/بعد) | ✅ |
| 3) الأدوات | `research/reel_fit.py`، `production/cinema_v2.py`، `production/cover_v2.py`، `qa/batch_score.py` | ✅ (رندر تجريبي في `pilot/`) |
| 4) A/B | `ab/ab_compare.py`، `ab/publish_v2.py`، `ab/workflows/v2-ab.yml` | ⏳ جاهز، بيبدأ بعد ما 14 ريل v2 يعدّوا 8.5 والجدول يتفعّل |
| 6) خطة 30 يوم | `plan/30_DAYS.md` | ✅ |

## قاعدة البدايل (ملخص — التفاصيل في كل دور)
| الأداة | أساسي | بديل 1 | بديل 2 |
|---|---|---|---|
| الصوت | Piper «كريم» | كريم بمحاولات أكتر | edge-tts (متسطّب، مش مسموح للنشر من غير كارت) |
| الرندر | cinema_v2 | cinema.py v1 | render.py (الأقدم) |
| المراجع | score.py (كود) | ci/qa.py v1 | موديل تاني بنفس rubric (مش متجرّب) |
| القياس | YouTube Data API + Graph API | covers.py stats (v1) | YouTube Analytics (محتاج تفعيل) |
| النشر | API مباشر (gapi/meta) | جدولة publishAt | — (تيك توك مش متاح لسه) |
