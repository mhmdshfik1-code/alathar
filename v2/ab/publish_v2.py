#!/usr/bin/env python3
"""ناشر v2 للتجربة A/B: ريل v2 واحد/يوم (خانة إضافية) على يوتيوب وفيسبوك. إنستجرام لأ (ريلزه واقفة بقرار محمد).
- مابيلمسش v1: بيقرا vault/published.json من الفرع الأساسي (قراية بس) علشان يعرف كوتا يوتيوب، وحالته في v2/ab/published_v2.json.
- يوتيوب: بيرفع بس لو v1 رفع ≤ 5 في يوم الكوتا (PT) ده، فيفضل لـ v1 رفعة احتياطية من الـ 6؛ الرفع بيتعمل آخر يوم PT (≈ 07:00 UTC) بميعاد نشر 16:00 UTC.
- كل ريل لازم: review pass + ci/qa.py pass + درجة v2 ≥ 8.5 (v2/pilot/results/score-v2.json أو v2/ab/results/score-v2.json).
- الكابشن = ci/caption.py (من غير تعديل) + سطر السلسلة + #صنع_بالذكاء_الاصطناعي. يوتيوب: containsSyntheticMedia=True (gapi).
الاستخدام: python3 v2/ab/publish_v2.py <media_dir> <v1_published.json> [--plat youtube|facebook] [--dry]"""
import json, sys, pathlib, datetime as dt
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ci'))
PT = dt.timezone(dt.timedelta(hours=-8)); UTC = dt.timezone.utc; KW = dt.timezone(dt.timedelta(hours=3))
STATE = ROOT / 'v2/ab/published_v2.json'
A = sys.argv[1:]; media = pathlib.Path(A[0]); v1 = json.loads(pathlib.Path(A[1]).read_text())
# --plat اتساب للتوافق بس: مواعيد GitHub بتتأخر ساعات، فكل تشغيل بيجرّب المنصتين، وكل منصة مرة في اليوم (الكويت).
dry = '--dry' in A
st = json.loads(STATE.read_text()) if STATE.exists() else {'youtube': {}, 'facebook': {}}
scores = {}
for f in (ROOT / 'v2/ab/results/score-v2.json',):
    if f.exists(): scores |= json.loads(f.read_text())
now = dt.datetime.now(UTC)


def ready():
    out = []
    for p in sorted((ROOT / 'v2/ab/batch').glob('V2-*.json')):
        ep = json.loads(p.read_text()); k = ep['id']; s = scores.get(k) or {}
        if s.get('pass') and (media / f'{k}.mp4').exists():
            out.append(ep)
    return out


def caption_v2(ep):
    from caption import caption
    c = caption({**ep, 'hook': ep.get('yt_title') or ep.get('title')})
    return c.replace('والله أعلم', f"📚 من سلسلة «{ep.get('series','')}» — تابعها كاملة على القناة\nوالله أعلم", 1) + ' #صنع_بالذكاء_الاصطناعي'


def run(plat):
    done = set(st[plat]); q = [e for e in ready() if e['id'] not in done]
    today_kw = now.astimezone(KW).date().isoformat()
    if any(v['at'][:10] == today_kw for v in st[plat].values()):
        print(f'{plat}: ريل v2 النهارده اتنشر خلاص'); return 0
    if not q:
        print(f'{plat}: مفيش ريل v2 جاهز (pass + ≥ 8.5)'); return 0
    ep = q[0]; k = ep['id']; mp4 = media / f'{k}.mp4'; cov = media / f'{k}-cover.jpg'
    if plat == 'youtube':
        day = now.astimezone(PT).date()
        used = sum(1 for v in v1.get('youtube', {}).values() if isinstance(v, dict) and dt.datetime.fromisoformat(v.get('up') or v['at']).astimezone(PT).date() == day)
        if used == 0:
            print('youtube: v1 لسه مانشرش دفعته في يوم PT ده — v2 مستني علشان مايسبقهوش على الكوتا'); return 0
        if used >= 6 - 1:
            print(f'youtube: v1 رفع {used} النهارده (PT) — v2 مستني علشان مايضيّعش رفعة v1'); return 0
        pub = now.replace(hour=16, minute=0, second=0, microsecond=0)
        if pub <= now: pub += dt.timedelta(days=1)
        if dry: print('DRY youtube', k, ep.get('yt_title'), pub); return 0
        import gapi
        v = gapi.youtube_upload(mp4, (ep.get('yt_title') or ep['title']) + ' #Shorts', caption_v2(ep), privacy='public', short=True,
                                publish_at=pub.strftime('%Y-%m-%dT%H:%M:%SZ'))
        st['youtube'][k] = {'url': f"https://youtu.be/{v['id']}", 'at': pub.astimezone(KW).isoformat(timespec='minutes'), 'up': now.astimezone(KW).isoformat(timespec='minutes')}
        if cov.exists():
            try: gapi.youtube_thumb(v['id'], cov)
            except (SystemExit, Exception) as e: print('⚠️ كافر يوتيوب:', str(e)[:150])
    else:
        # v1 بينشر ريلز فيسبوك كل 3 ساعات عند :37 ما عدا 13–21 UTC. ريلين قريبين من بعض أخدوا ~0 مشاهدة (15–16/12)،
        # فـ v2 بينشر بس في الفجوة دي (14:00–20:59 UTC) علشان مايزاحمش v1 ولا يتزاحم.
        if not 14 <= now.hour <= 20:
            print('facebook: برّه فجوة v1 (14:00–20:59 UTC)'); return 0
        if dry: print('DRY facebook', k); return 0
        import meta
        if 'facebook' in meta.paused(): print('facebook: متوقف مؤقتاً (pause.json)'); return 0
        # 24/12: غلاف cover_v2 طلع مكسّر (بقع حمرا وصفرا) → من غير غلاف، وفيسبوك ياخد فريم من الفيديو.
        url = meta.fb_reel(mp4, caption_v2(ep), cover=None)
        st['facebook'][k] = {'url': url, 'at': now.astimezone(KW).isoformat(timespec='minutes')}
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1)); print(plat, k, st[plat][k]['url'])
    return 0


for plat in ('youtube', 'facebook'):
    try: run(plat)
    except SystemExit as e:
        print(f'⚠️ {plat}: {e}')
