#!/usr/bin/env python3
"""«Athar Publisher»: الحزمة اليومية على درايف «الأثر» + النشر على المنصات المربوطة. من غير موافقة محمد (قراره 2026-11-27)،
بشرط: المراجعات التلاتة عدّت (review.json في نفس الـ Release) + مراجعة الجودة ≥ 8 من 10 (plan.json → quality).
  python3 ci/publish.py [--date YYYY-MM-DD] [--dry]
- أول ما منصة تتربط ومالهاش ولا بوست: أول ريل جاهز ينزل فوراً (قرار محمد 2026-11-27)، وبعدها الجدول.
- الحالة في vault/published.json (اللي اتنشر فين ولينكه) — الـ workflow بيعمله commit.
"""
import argparse, datetime as dt, json, os, pathlib, re, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from caption import caption

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATE = ROOT / 'vault' / 'published.json'
KW = dt.timezone(dt.timedelta(hours=3))
MIN_Q = 8
# مواعيد النشر في اليوم (الكويت) — نفس مواعيد تشغيل الستوريز (كل 3 ساعات :20)، علشان النشر يتوزع على اليوم مش مرة واحدة
REEL_TIMES = ['09:20', '12:20', '18:20', '21:20', '15:20', '06:20']  # الريل 1، 2، 3، 4 (والزيادة لو فيه)
CAROUSEL_TIME = '15:20'
LONG_TIME = '18:20'


def due_at(i, day):
    """ميعاد نشر المحتوى ده (datetime بتوقيت الكويت)."""
    eid = i['id']
    if eid.startswith('R-'):
        m = re.search(r'-(\d+)$', eid); k = int(m.group(1)) - 1 if m else 0
        t = REEL_TIMES[min(k, len(REEL_TIMES) - 1)]
    elif eid.startswith('L-'):
        t = LONG_TIME
    else:
        t = CAROUSEL_TIME
    return dt.datetime.strptime(f'{day} {t}', '%Y-%m-%d %H:%M').replace(tzinfo=KW)
REPO = os.environ.get('GITHUB_REPOSITORY', 'mhmdshfik1-code/alathar')


def gh(*a):
    return subprocess.run(['gh', *a], capture_output=True, text=True, check=True).stdout


def releases():
    rs = json.loads(gh('api', f'repos/{REPO}/releases?per_page=50'))
    return [r for r in rs if r['tag_name'].startswith('batch-')]


def fetch(tag, names, dest):
    for n in names:
        if not (dest / n).exists():
            subprocess.run(['gh', 'release', 'download', tag, '-R', REPO, '-p', n, '-D', str(dest)], check=True)
    return [dest / n for n in names]


QA_BLOCKED = []  # اللي مراجع الجودة (ci/qa.py) وقفه في التشغيل ده


def ready_items(tmp):
    """كل محتوى عدّى المراجعات التلاتة والجودة ≥ 8 ومراجع الجودة الدائم (qa*.json)، من كل الـ Releases (الأحدث الأول).
    🔒 2026-11-30 (طلب محمد «مراقب ومراجع على المحتوى»): أي محتوى مالوش حكم «pass» من ci/qa.py مايتنشرش.
    لو نفس الـ id اترندر تاني في Release أحدث (إعادة رندر بعد تصليح)، الأحدث اللي عدّى هو اللي بيتنشر."""
    out, seen = [], set(); QA_BLOCKED.clear()
    for r in releases():
        assets = {a['name'] for a in r['assets']}
        if not {'review.json', 'plan.json'} <= assets:
            continue
        d = tmp / r['tag_name']; d.mkdir(exist_ok=True)
        rv, plan = [json.loads(p.read_text(encoding='utf-8')) for p in fetch(r['tag_name'], ['review.json', 'plan.json'], d)]
        if not rv.get('pass'):
            continue
        qa = {}
        for qn in sorted(a for a in assets if a.startswith('qa') and a.endswith('.json')):
            qa.update(json.loads(fetch(r['tag_name'], [qn], d)[0].read_text(encoding='utf-8')).get('items', {}))
        for name, res in rv['episodes'].items():
            eid = pathlib.Path(name).stem
            if eid in seen or not res.get('pass') or plan.get('quality', {}).get(eid, 0) < MIN_Q or f'{eid}.json' not in assets:
                continue
            q = qa.get(eid)
            if not q or not q.get('pass'):
                why = 'مستني مراجع الجودة' if not q else '؛ '.join(n['msg'] for n in q['notes'] if n['level'] == 'block')[:300]
                QA_BLOCKED.append(f"{eid} ({r['tag_name']}): {why}")
                continue
            seen.add(eid)
            day = next((k for k, v in plan.get('schedule', {}).items() if eid in v or name in v), None)
            out.append({'id': eid, 'tag': r['tag_name'], 'day': day, 'assets': sorted(a for a in assets if a.startswith(eid)), 'dir': d})
    blocked = [b for b in QA_BLOCKED if b.split(' ')[0] not in seen]
    if blocked:
        msg = f'⛔ مراجع الجودة موقف {len(blocked)}:\n' + '\n'.join(f'- {b}' for b in blocked[:40])
        print(msg)
        if os.environ.get('GITHUB_STEP_SUMMARY'):
            open(os.environ['GITHUB_STEP_SUMMARY'], 'a').write('### مراجع الجودة\n' + msg + '\n')
    return out


def state():
    return json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}


def save(st):
    STATE.parent.mkdir(exist_ok=True); STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding='utf-8')


def linked():
    if not ((ROOT / 'vault' / 'google.enc').exists() and os.environ.get('ATHAR_VAULT_KEY')):
        return {'youtube': False, 'drive': False}
    import gapi
    k = gapi.linked_kinds()
    out = {'youtube': 'youtube' in k, 'drive': 'drive' in k}
    # 2026-12-04: توكن درايف خلص (invalid_grant) ووقّع رفع يوتيوب علشان رابط PDF التخريج. أي ربط توكنه مش شغال يتعامل كأنه مش مربوط
    for kind in [x for x in out if out[x]]:
        try:
            gapi.access_token(kind)
        except SystemExit as e:
            out[kind] = False
            print(f'⚠️ {kind}: الربط مش شغال ({str(e)[:120]}) — هنكمّل من غيره')
    return out


# ===== الريلز بالدور (قرار محمد 2026-11-27: «كتّر ريلز على قد ما تقدر ومتحكمش نفسك بتواريخ») =====
# كل تشغيل (كل 3 ساعات مع الستوريز) بينزل الريل الجاي في الدور على كل منصة، بشرط:
#   - مسافة MIN_GAP على الأقل من آخر ريل على نفس المنصة
#   - يوتيوب: كوتا 10,000 وحدة/يوم (توقيت المحيط الهادي)، والرفع بـ 1,600 ← 6 رفعات في اليوم بالكتير (ريلز + حلقات طويلة)
#   - يفضل RESERVE ريلز جاهزة على الأقل مااتنشرتش (احتياطي لو حاجة وقعت)
YT_DAILY_UPLOADS = 6
REELS_PER_DAY = 5  # البنك: 150 حديث يصلح لريل ÷ 28 يوم من غير تكرار = 5.36 في اليوم (محسوبة 2026-11-27)
MIN_GAP = dt.timedelta(minutes=120)
# 🔒 قرار محمد 2026-11-30 (كارت، بعد تقييد إنستجرام): إنستجرام بس ريلين في اليوم + كاروسيل + 3 ستوريز لمدة أسبوعين بعد التقييد
IG_SLOW_UNTIL = dt.datetime(2026, 12, 16, 12, 42, tzinfo=dt.timezone.utc)
IG_REELS_PER_DAY, IG_MIN_GAP = 2, dt.timedelta(hours=6)
# 🔒 قرار محمد 2026-12-03 (كارت): ريلز إنستجرام واقفة مؤقتاً لحد ما Account Status يتأكد إن الحساب بيترشّح
# (آخر 3 ريلز 0 مشاهدة بعد التقييد). الكاروسيل والستوريز مكملين. الرجوع = IG_REELS_PAUSED = False.
IG_REELS_PAUSED = True


def limits(plat, now):
    if plat == 'instagram' and IG_REELS_PAUSED:
        return 0, IG_MIN_GAP
    if plat == 'instagram' and now < IG_SLOW_UNTIL:
        return IG_REELS_PER_DAY, IG_MIN_GAP
    return REELS_PER_DAY, MIN_GAP
RESERVE = 2
PT = dt.timezone(dt.timedelta(hours=-8))  # يوم كوتا يوتيوب (PST؛ في الصيف PDT ساعة فرق، فبنحسبها على الأحوط)


def _t(x):
    return dt.datetime.fromisoformat(x)


def yt_quota_left(st):
    today_pt = dt.datetime.now(PT).date()
    used = sum(1 for v in st.get('youtube', {}).values()
               if isinstance(v, dict) and _t(v.get('up') or v['at']).astimezone(PT).date() == today_pt)
    return YT_DAILY_UPLOADS - used


def cover_of(i):
    """🔒 طلب محمد 2026-11-29: كافر احترافي لكل ريل وفيديو. الريل ← {id}-cover.jpg، الطويلة ← {id}-thumb.png (بتتحول JPG لحد 2MB بتاع يوتيوب)."""
    for n in (f"{i['id']}-cover.jpg", f"{i['id']}-thumb.png"):
        if n in i['assets']:
            f = fetch(i['tag'], [n], i['dir'])[0]
            if f.suffix == '.png':
                j = f.with_suffix('.jpg')
                try:
                    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(f), '-q:v', '3', str(j)], check=True); f = j
                except (OSError, subprocess.CalledProcessError) as ex:
                    print('⚠️ تحويل التامبنيل:', ex); return None
            return f
    return None


def yt_thumb(vid, img, report, eid):
    import gapi
    try:
        gapi.youtube_thumb(vid, img); return True
    except (SystemExit, Exception) as ex:
        report.append(f"⚠️ كافر يوتيوب {eid}: {str(ex)[:200]}"); return False


def yt_upload(i, st, report, L, when=None):
    import gapi
    yt = st.setdefault('youtube', {})
    fetch(i['tag'], i['assets'], i['dir'])
    ep = json.loads((i['dir'] / f"{i['id']}.json").read_text(encoding='utf-8'))
    mp4 = i['dir'] / f"{i['id']}.mp4"
    cred = i['dir'] / f"{i['id']}.credits.txt"
    title = ep['title'] + (' #Shorts' if ep['format'] == 'reel' else f" | {ep.get('series','')} {ep.get('ep_label','')}")
    pdf, pdf_url = i['dir'] / f"{i['id']}-takhrij.pdf", None
    if L.get('drive') and pdf.exists():
        pdir = gapi.drive_folder('PDF التخريجات', gapi.drive_folder('الأثر — الحزم اليومية')['id'])
        pdf_url = gapi.drive_public_link(pdf, pdir['id'])
    old = gapi.youtube_find(title)  # اترفع قبل كده في تشغيل وقع قبل ما يحفظ الحالة؟ ماترفعهوش تاني
    v = old or gapi.youtube_upload(mp4, title, caption(ep, pdf_url=pdf_url, credits=cred.read_text(encoding='utf-8') if cred.exists() else None),
                            privacy='public', short=ep['format'] == 'reel',
                            publish_at=when.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ') if when else None)
    now = dt.datetime.now(KW).isoformat(timespec='minutes')
    yt[i['id']] = {'url': f"https://youtu.be/{v['id']}", 'at': (when.isoformat(timespec='minutes') if when else now), 'up': now,
                   'privacy': (v.get('status') or {}).get('privacyStatus'), 'first': not yt}
    cov = cover_of(i)
    if cov:
        yt[i['id']]['thumb'] = yt_thumb(v['id'], cov, report, i['id'])
    report.append(f"▶️ يوتيوب {i['id']}: {yt[i['id']]['url']}" + (' (أول بوست)' if yt[i['id']]['first'] else ''))
    save(st)


def _long_hold(items, st, now):
    """رفعة محجوزة في كوتا يوتيوب لو فيه حلقة طويلة جاية (النهارده/بكره) أو متأخرة لسه مااترفعتش."""
    lim = (now + dt.timedelta(days=1)).strftime('%Y-%m-%d')
    return int(any(i['id'].startswith('L-') and i['day'] and i['day'] <= lim and i['id'] not in st.get('youtube', {}) for i in items))


def reel_queue(items):
    """كل الريلز الجاهزة بالترتيب (يوم الجدول ثم الرقم)، من غير ما نتقيد بالتاريخ."""
    rs = {}
    for i in items:  # الأحدث الأول (ready_items بيرجّع كل id مرة واحدة)
        if i['id'].startswith('R-'):
            rs.setdefault(i['id'], i)
    return sorted(rs.values(), key=lambda i: (i['day'] or '9999', i['id']))


def rolling_reels(items, st, report, now=None):
    """ريل واحد بالكتير لكل منصة في التشغيل. بيرجّع True لو فيه فشل."""
    now = now or dt.datetime.now(KW); failed = False
    q = reel_queue(items)
    plats = []
    if (ROOT / 'vault' / 'google.enc').exists() and os.environ.get('ATHAR_VAULT_KEY') and linked()['youtube']:
        plats.append('youtube')
    if (ROOT / 'vault' / 'meta.enc').exists() and os.environ.get('ATHAR_VAULT_KEY'):
        import meta
        plats += sorted(meta.linked_kinds())
    for plat in plats:
        done = st.setdefault(plat, {})
        left = [i for i in q if i['id'] not in done]
        reels = [v for k, v in done.items() if k.startswith('R-') and isinstance(v, dict)]
        last = max((_t(v.get('up') or v['at']) for v in reels), default=None)
        today_n = sum(1 for v in reels if _t(v.get('up') or v['at']).astimezone(KW).date() == now.date())
        why = None
        if len(left) <= RESERVE:
            why = f'فاضل {len(left)} بس (الاحتياطي {RESERVE})'
        per_day, gap = limits(plat, now)
        if why:
            pass
        elif last and now - last < gap:
            why = f'آخر ريل من {int((now - last).total_seconds() // 60)} دقيقة'
        elif today_n >= per_day:
            why = f'{today_n} ريلز النهارده (الحد {per_day})'
        elif plat == 'youtube' and yt_quota_left(st) <= _long_hold(items, st, now):
            why = 'كوتا يوتيوب النهارده خلصت (أو محجوزة للحلقة الطويلة)'
        if why:
            report.append(f'⏸️ ريل {plat}: {why}'); continue
        left = [x for x in left if f"{x['id']}.mp4" in x['assets']]  # الرندر لسه شغال على الدفعة = مستني الفيديو
        if not left:
            report.append(f'⏸️ ريل {plat}: مفيش ريل متريندر جاهز'); continue
        i = left[0]
        cov = cover_of(i)
        if not cov:
            report.append(f"⏸️ ريل {plat} {i['id']}: مستني الكافر (covers.yml)"); continue
        try:
            if plat == 'youtube':
                yt_upload(i, st, report, linked())
                continue
            import meta
            fetch(i['tag'], i['assets'], i['dir'])
            ep = json.loads((i['dir'] / f"{i['id']}.json").read_text(encoding='utf-8'))
            capf = i['dir'] / f"{i['id']}-caption.txt"
            cap = capf.read_text(encoding='utf-8') if capf.exists() else caption(ep)
            url = (meta.ig_reel if plat == 'instagram' else meta.fb_reel)(i['dir'] / f"{i['id']}.mp4", cap, cover=cov)
            t = dt.datetime.now(KW).isoformat(timespec='minutes')
            done[i['id']] = {'url': url, 'at': t, 'up': t, 'first': not done, 'cover': True}
            report.append(f"{'📸' if plat == 'instagram' else '📘'} {plat} {i['id']}: {url}"); save(st)
        except (SystemExit, Exception) as ex:
            report.append(f"❌ ريل {plat} {i['id']}: {str(ex)[:300]}"); failed = True
    return failed


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--date'); ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    today = a.date or dt.datetime.now(KW).strftime('%Y-%m-%d')
    tmp = pathlib.Path(tempfile.mkdtemp()); items = ready_items(tmp); st = state(); report = []; failed = False
    todays = [i for i in items if i['day'] == today]
    print(f'{today}: {len(items)} جاهز، منهم {len(todays)} للنهارده')
    if a.dry:
        for i in todays:
            print(' -', i['id'], i['assets'])
        return
    L = linked()
    if L['youtube'] or L['drive']:
        import gapi
        # ===== 1) الحزمة اليومية على درايف «الأثر» =====
        if todays and L['drive']:
            root = gapi.drive_folder('الأثر — الحزم اليومية'); day = gapi.drive_folder(today, root['id'])
            for i in todays:
                files = fetch(i['tag'], i['assets'], i['dir'])
                ep = json.loads((i['dir'] / f"{i['id']}.json").read_text(encoding='utf-8'))
                cap = i['dir'] / f"{i['id']}-caption.txt"
                if not cap.exists():
                    cap.write_text(caption(ep), encoding='utf-8')
                for f in files + [cap]:
                    gapi.drive_upload(f, day['id'])
            st.setdefault('drive', {})[today] = day.get('webViewLink') or f"https://drive.google.com/drive/folders/{day['id']}"
            report.append(f"📦 حزمة {today}: {st['drive'][today]}")
        # ===== 2) يوتيوب: أول بوست فوراً، وبعدين الجدول =====
        yt = st.setdefault('youtube', {}) if L['youtube'] else {'_off': 1}
        late = [i for i in items if i['id'].startswith('L-') and i['day'] and i['day'] < today and i['id'] not in yt]  # حلقة اتأجلت (كوتا)
        queue = [] if '_off' in yt else ([] if yt else [i for i in items if i['id'].startswith('R-')][:1]) + late + todays
        for i in queue:
            if i['id'] in yt or not (i['id'].startswith('R-') or i['id'].startswith('L-')):
                continue
            if i['id'].startswith('R-') and yt:
                continue  # الريلز بقت بالدور (rolling_reels) مش بالتاريخ
            when = due_at(i, today) if (yt and i['day'] == today) else None
            if when and when <= dt.datetime.now(KW) + dt.timedelta(minutes=15):
                when = None  # ميعاده عدّى: ينزل دلوقتي
            if yt_quota_left(st) <= 0:
                report.append(f"⏸️ يوتيوب {i['id']}: كوتا النهارده خلصت، هيتنشر بكره"); continue
            yt_upload(i, st, report, L, when)
    else:
        report.append('يوتيوب/درايف لسه مش مربوطين — مفيش رفع')
    # ===== 3) فيسبوك وإنستجرام: أول بوست فوراً، والباقي في مواعيده (تشغيل الستوريز كل 3 ساعات بينشر اللي ميعاده جه)
    failed = publish_meta(items, todays, st, report, today) or failed
    save(st)
    msg = '\n'.join(report) or 'مفيش حاجة للنهارده'
    print(msg)
    if failed:
        open(os.environ.get('GITHUB_STEP_SUMMARY', os.devnull), 'a').write('### النشر\n' + msg + '\n'); sys.exit(1)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        open(os.environ['GITHUB_STEP_SUMMARY'], 'a').write('### النشر\n' + msg + '\n')


def publish_meta(items, todays, st, report, today, now=None):
    """فيسبوك وإنستجرام: أول بوست على منصة جديدة فوراً، وبعدها كل محتوى في ميعاده (due_at). بيرجّع True لو فيه فشل."""
    if not ((ROOT / 'vault' / 'meta.enc').exists() and os.environ.get('ATHAR_VAULT_KEY')):
        return False
    import meta
    now = now or dt.datetime.now(KW); failed = False
    for plat in sorted(meta.linked_kinds()):
        done = st.setdefault(plat, {})
        queue = ([] if done else [i for i in items if i['id'].startswith(('R-', 'C-'))][:1]) + \
                [i for i in todays if not i['id'].startswith('R-') and due_at(i, today) <= now + dt.timedelta(minutes=10)]
        for i in queue:
            if i['id'] in done or not i['id'].startswith(('R-', 'C-')):
                continue
            fetch(i['tag'], i['assets'], i['dir'])
            ep = json.loads((i['dir'] / f"{i['id']}.json").read_text(encoding='utf-8'))
            capf = i['dir'] / f"{i['id']}-caption.txt"
            cap = capf.read_text(encoding='utf-8') if capf.exists() else caption(ep)
            try:
                if i['id'].startswith('R-'):
                    url = (meta.ig_reel if plat == 'instagram' else meta.fb_reel)(i['dir'] / f"{i['id']}.mp4", cap, cover=cover_of(i))
                else:
                    pngs = sorted(i['dir'].glob(f"{i['id']}-[0-9].png"))
                    url = (meta.ig_carousel if plat == 'instagram' else meta.fb_carousel)(pngs, cap)
            except (SystemExit, Exception) as ex:
                report.append(f"❌ {plat} {i['id']}: {str(ex)[:300]}"); failed = True; continue
            done[i['id']] = {'url': url, 'at': dt.datetime.now(KW).isoformat(timespec='minutes'), 'first': not done}
            report.append(f"{'📸' if plat == 'instagram' else '📘'} {plat} {i['id']}: {url}" + (' (أول بوست)' if done[i['id']]['first'] else ''))
            save(st)
    return failed


if __name__ == '__main__':
    main()
