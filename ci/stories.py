#!/usr/bin/env python3
"""ستوريز «الأثر»: ستوري كل 3 ساعات (8 في اليوم) على إنستجرام وفيسبوك، علشان يفضل فيه ستوري شغال طول الـ 24 ساعة (طلب محمد 2026-11-27).
المحتوى من حاجات عدّت المراجعات التلاتة والجودة بس (نفس شرط النشر): ريلز اليوم كفيديو ستوري، وشرايح الكاروسيل كصور 9:16.
مفيش نص جديد بيتكتب هنا، فمفيش حاجة محتاجة مراجعة زيادة. لو مفيش محتوى للنهارده: آخر محتوى اتنشر.
  python3 ci/stories.py [--slot N] [--dry]
"""
import argparse, datetime as dt, json, pathlib, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import publish as P

SLOTS = 8  # كل 3 ساعات


def to_story_jpg(png, out):
    """شريحة 1080x1350 ← ستوري 1080x1920 بخلفية الهوية الغامقة."""
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(png), '-vf', 'scale=1080:-1,pad=1080:1920:0:(oh-ih)/2:color=0x0b0e13',
                    '-q:v', '2', str(out)], check=True)
    return out


def dur(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)], capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def candidates(items):
    """ترتيب ثابت لليوم: ريل، شريحة الهوك، الحديث، ريل تاني (لو فيه)، الشرح، الدرس، احفظه…"""
    reels = [i for i in items if i['id'].startswith('R-')]
    cars = [i for i in items if i['id'].startswith('C-')]
    out = []
    order = [1, 2, 4, 6, 3, 5, 7]
    for k in range(SLOTS):
        if reels and (k % 3 == 0 or not cars):
            out.append(('reel', reels[(k // 3) % len(reels)], None))
        elif cars:
            c = cars[k % len(cars)]; out.append(('slide', c, order[(k // len(cars)) % len(order)]))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--slot', type=int); ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    now = dt.datetime.now(P.KW); today = now.strftime('%Y-%m-%d')
    slot = a.slot if a.slot is not None else now.hour // 3
    tmp = pathlib.Path(tempfile.mkdtemp()); items = P.ready_items(tmp); st = P.state()
    pool = [i for i in items if i['day'] == today]
    if not pool:  # مفيش جدول النهارده: آخر محتوى اتنشر فعلاً
        done = set(st.get('instagram', {})) | set(st.get('facebook', {}))
        pool = [i for i in items if i['id'] in done][:4]
    # النشر اللي ميعاده جه على فيسبوك وإنستجرام (الريلز موزعة على اليوم: P.REEL_TIMES)
    if not a.dry:
        report = []
        pub_failed = P.publish_meta(items, [i for i in items if i['day'] == today], st, report, today)
        pub_failed = P.rolling_reels(items, st, report) or pub_failed  # الريل الجاي في الدور على كل منصة
        print('\n'.join(report) or 'مفيش بوست ميعاده جه دلوقتي'); P.save(st)
    else:
        pub_failed = False
    if not pool:
        print('مفيش محتوى جاهز للستوري'); return
    cands = candidates([i for i in pool if not i['id'].startswith('Q-')] or pool)
    qs = [i for i in pool if i['id'].startswith('Q-') and i['day'] == today]
    if qs:  # «سؤال اليوم»: السؤال في خانة 4 (الضهر) والإجابة في خانة 5 بعدها بـ 3 ساعات
        cands[4], cands[5] = ('q', qs[0], 'q'), ('q', qs[0], 'a')
    kind, item, n = cands[slot % SLOTS]
    P.fetch(item['tag'], item['assets'], item['dir'])
    if kind == 'reel':
        path = item['dir'] / f"{item['id']}.mp4"
    elif kind == 'q':
        path = to_story_jpg(item['dir'] / f"{item['id']}-{n}.png", tmp / f"{item['id']}-{n}-story.jpg")
    else:
        path = to_story_jpg(item['dir'] / f"{item['id']}-{n}.png", tmp / f"{item['id']}-{n}-story.jpg")
    label = f"{item['id']}{'' if n is None else f' شريحة {n}'}"
    def slide_alt():
        sl = next((c for c in cands if c[0] == 'slide'), None)
        if not sl:  # مفيش كاروسيل النهارده (اتساب في الرندر مثلاً) ← شريحة من آخر كاروسيل اتنشر فعلاً
            done = set(st.get('instagram', {})) | set(st.get('facebook', {}))
            old = sorted((i for i in items if i['id'].startswith('C-') and i['id'] in done and i['day'] <= today),
                         key=lambda i: i['day'])
            sl = ('slide', old[-1], 2) if old else None
        if not sl:
            return None, None
        P.fetch(sl[1]['tag'], sl[1]['assets'], sl[1]['dir'])
        return (to_story_jpg(sl[1]['dir'] / f"{sl[1]['id']}-{sl[2]}.png", tmp / f"{sl[1]['id']}-{sl[2]}-story.jpg"),
                f"{sl[1]['id']} شريحة {sl[2]}")
    alt, alt_label = None, None  # ستوري الفيديو على إنستجرام حدّه 60 ثانية: الريل الأطول ← شريحة بداله
    if kind == 'reel' and dur(path) > 59.5:
        alt, alt_label = slide_alt()
    print(f'{today} خانة {slot}: {label}')
    if a.dry:
        return
    import meta
    day = st.setdefault('stories', {}).setdefault(today, {})
    key = str(slot); failed = False
    for plat in sorted(meta.linked_kinds()):
        if plat in day.get(key, {}):
            continue
        if plat == 'instagram' and now < P.IG_SLOW_UNTIL.astimezone(now.tzinfo) and \
                sum('instagram' in v for v in day.values()) >= 3:  # 🔒 3 ستوريز بس في اليوم (قرار محمد 2026-11-30)
            print('⏸️ ستوري إنستجرام: 3 النهارده (الحد المؤقت)'); continue
        try:
            use, what = (alt, alt_label) if (plat == 'instagram' and alt) else (path, label)
            sid = (meta.ig_story if plat == 'instagram' else meta.fb_story)(use)
            day.setdefault(key, {})[plat] = {'what': what, 'id': sid, 'at': dt.datetime.now(P.KW).isoformat(timespec='minutes')}
            print(f'✅ ستوري {plat}: {what}')
        except (SystemExit, Exception) as ex:
            print(f'❌ ستوري {plat}: {str(ex)[:300]}')
            # إنستجرام بيرفض ملف فيديو الستوري أحياناً (ProcessingFailedError) ← شريحة بداله علشان الخانة ماتفضاش
            if plat == 'instagram' and kind == 'reel' and not alt:
                try:
                    fb_path, fb_what = slide_alt()
                    if not fb_path:
                        raise RuntimeError('مفيش شريحة بديلة')
                    sid = meta.ig_story(fb_path)
                    day.setdefault(key, {})[plat] = {'what': fb_what, 'id': sid, 'at': dt.datetime.now(P.KW).isoformat(timespec='minutes')}
                    print(f'✅ ستوري {plat} (شريحة بدل الفيديو): {fb_what}')
                except (SystemExit, Exception) as ex2:
                    print(f'❌ ستوري {plat} (الشريحة كمان): {str(ex2)[:300]}'); failed = True
            else:
                failed = True
        P.save(st)
    for d in list(st['stories']):  # نحتفظ بآخر 14 يوم بس
        if d < (now - dt.timedelta(days=14)).strftime('%Y-%m-%d'):
            del st['stories'][d]
    P.save(st)
    if failed or pub_failed:
        sys.exit(1)


if __name__ == '__main__':
    main()
