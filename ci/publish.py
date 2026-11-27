#!/usr/bin/env python3
"""«Athar Publisher»: الحزمة اليومية على درايف «الأثر» + النشر على المنصات المربوطة. من غير موافقة محمد (قراره 2026-11-27)،
بشرط: المراجعات التلاتة عدّت (review.json في نفس الـ Release) + مراجعة الجودة ≥ 8 من 10 (plan.json → quality).
  python3 ci/publish.py [--date YYYY-MM-DD] [--dry]
- أول ما منصة تتربط ومالهاش ولا بوست: أول ريل جاهز ينزل فوراً (قرار محمد 2026-11-27)، وبعدها الجدول.
- الحالة في vault/published.json (اللي اتنشر فين ولينكه) — الـ workflow بيعمله commit.
"""
import argparse, datetime as dt, json, os, pathlib, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from caption import caption

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATE = ROOT / 'vault' / 'published.json'
KW = dt.timezone(dt.timedelta(hours=3))
MIN_Q = 8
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


def ready_items(tmp):
    """كل محتوى عدّى المراجعات التلاتة والجودة، من كل الـ Releases (الأحدث الأول)."""
    out = []
    for r in releases():
        assets = {a['name'] for a in r['assets']}
        if not {'review.json', 'plan.json'} <= assets:
            continue
        d = tmp / r['tag_name']; d.mkdir(exist_ok=True)
        rv, plan = [json.loads(p.read_text(encoding='utf-8')) for p in fetch(r['tag_name'], ['review.json', 'plan.json'], d)]
        if not rv.get('pass'):
            continue
        for name, res in rv['episodes'].items():
            eid = pathlib.Path(name).stem
            if not res.get('pass') or plan.get('quality', {}).get(eid, 0) < MIN_Q or f'{eid}.json' not in assets:
                continue
            day = next((k for k, v in plan.get('schedule', {}).items() if eid in v or name in v), None)
            out.append({'id': eid, 'tag': r['tag_name'], 'day': day, 'assets': sorted(a for a in assets if a.startswith(eid)), 'dir': d})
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
    return {'youtube': 'youtube' in k, 'drive': 'drive' in k}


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
        queue = [] if '_off' in yt else ([] if yt else [i for i in items if i['id'].startswith('R-')][:1]) + todays
        for i in queue:
            if i['id'] in yt or not (i['id'].startswith('R-') or i['id'].startswith('L-')):
                continue
            files = fetch(i['tag'], i['assets'], i['dir'])
            ep = json.loads((i['dir'] / f"{i['id']}.json").read_text(encoding='utf-8'))
            mp4 = i['dir'] / f"{i['id']}.mp4"
            cred = i['dir'] / f"{i['id']}.credits.txt"
            title = ep['title'] + (' #Shorts' if ep['format'] == 'reel' else f" | {ep.get('series','')} {ep.get('ep_label','')}")
            pdf, pdf_url = i['dir'] / f"{i['id']}-takhrij.pdf", None
            if L['drive'] and pdf.exists():
                pdir = gapi.drive_folder('PDF التخريجات', gapi.drive_folder('الأثر — الحزم اليومية')['id'])
                pdf_url = gapi.drive_public_link(pdf, pdir['id'])
            v = gapi.youtube_upload(mp4, title, caption(ep, pdf_url=pdf_url, credits=cred.read_text(encoding='utf-8') if cred.exists() else None),
                                    privacy='public', short=ep['format'] == 'reel')
            srt = i['dir'] / f"{i['id']}.srt"
            yt[i['id']] = {'url': f"https://youtu.be/{v['id']}", 'at': dt.datetime.now(KW).isoformat(timespec='minutes'),
                           'privacy': (v.get('status') or {}).get('privacyStatus'), 'first': not yt}
            report.append(f"▶️ يوتيوب {i['id']}: {yt[i['id']]['url']}" + (' (أول بوست)' if yt[i['id']]['first'] else ''))
            save(st)
    else:
        report.append('يوتيوب/درايف لسه مش مربوطين — مفيش رفع')
    # ===== 3) فيسبوك وإنستجرام: نفس القاعدة (أول بوست فوراً، وبعدين الجدول) =====
    if (ROOT / 'vault' / 'meta.enc').exists() and os.environ.get('ATHAR_VAULT_KEY'):
        import meta
        for plat in sorted(meta.linked_kinds()):
            done = st.setdefault(plat, {})
            queue = ([] if done else [i for i in items if i['id'].startswith(('R-', 'C-'))][:1]) + todays
            for i in queue:
                if i['id'] in done or not i['id'].startswith(('R-', 'C-')):
                    continue
                fetch(i['tag'], i['assets'], i['dir'])
                ep = json.loads((i['dir'] / f"{i['id']}.json").read_text(encoding='utf-8'))
                capf = i['dir'] / f"{i['id']}-caption.txt"
                cap = capf.read_text(encoding='utf-8') if capf.exists() else caption(ep)
                try:
                    if i['id'].startswith('R-'):
                        mp4 = i['dir'] / f"{i['id']}.mp4"
                        url = (meta.ig_reel if plat == 'instagram' else meta.fb_reel)(mp4, cap)
                    else:
                        pngs = sorted(i['dir'].glob(f"{i['id']}-[0-9].png"))
                        url = (meta.ig_carousel if plat == 'instagram' else meta.fb_carousel)(pngs, cap)
                except (SystemExit, Exception) as ex:
                    report.append(f"❌ {plat} {i['id']}: {str(ex)[:300]}"); failed = True; continue
                done[i['id']] = {'url': url, 'at': dt.datetime.now(KW).isoformat(timespec='minutes'), 'first': not done}
                report.append(f"{'📸' if plat == 'instagram' else '📘'} {plat} {i['id']}: {url}" + (' (أول بوست)' if done[i['id']]['first'] else ''))
                save(st)
    save(st)
    msg = '\n'.join(report) or 'مفيش حاجة للنهارده'
    print(msg)
    if failed:
        open(os.environ.get('GITHUB_STEP_SUMMARY', os.devnull), 'a').write('### النشر\n' + msg + '\n'); sys.exit(1)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        open(os.environ['GITHUB_STEP_SUMMARY'], 'a').write('### النشر\n' + msg + '\n')


if __name__ == '__main__':
    main()
