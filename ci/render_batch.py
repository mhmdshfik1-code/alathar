#!/usr/bin/env python3
"""بيرندر الحلقات اللي عدّت المراجعات التلاتة بس (حسب review.json، وبعد تبديل الاحتياطي).
الاستخدام: python3 ci/render_batch.py batch/<الأسبوع>/ out/ [--only reel,carousel,long] [--limit N]
الحلقة الطويلة: فيديو 16:9 + SRT + PDF التخريجات + تامبنيل. الريل: فيديو 9:16 + SRT + PDF. الكاروسيل: 7 شرايح + كابشن.
"""
import argparse, hashlib, json, os, pathlib, shutil, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS = ROOT / 'production' / 'tools'
ENGINE_V3 = ROOT / 'v2' / 'production'  # 🔒 v3 (2026-12-25، §16): أول كلمة قبل الثانية 1 ومن غير ذيل صامت — لريلز "engine": "v3"


def run(*a):
    t = time.time()
    subprocess.run([sys.executable, *map(str, a)], check=True, cwd=str(pathlib.Path.home()))
    return round(time.time() - t, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('batch'); ap.add_argument('out')
    ap.add_argument('--only', default='long,reel,carousel'); ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--skip-published', action='store_true', help='إعادة رندر: سيب اللي اتنشر خلاص على يوتيوب وفيسبوك وإنستجرام')
    a = ap.parse_args()
    batch, out = pathlib.Path(a.batch), pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rv = json.loads((batch / 'review.json').read_text(encoding='utf-8'))
    if not rv.get('pass'):
        raise SystemExit('review.json مش pass — ممنوع رندر دفعة فيها حلقة واقفة')
    swaps = {s['out']: ROOT / s['in'] if not pathlib.Path(s['in']).is_absolute() else pathlib.Path(s['in']) for s in rv['swaps']}
    files = []
    for name, r in rv['episodes'].items():
        files.append(swaps[name] if name in swaps else batch / name)
    want = set(a.only.split(',')); timing = {}; failed = []
    done = set()
    if a.skip_published and (ROOT / 'vault' / 'published.json').exists():
        st = json.loads((ROOT / 'vault' / 'published.json').read_text(encoding='utf-8'))
        plats = [set(st.get(k, {})) for k in ('youtube', 'facebook', 'instagram')]
        done = (set.intersection(*plats) if all(plats) else set()) | {k for k in st.get('youtube', {}) if k.startswith('L-')}  # الطويل على يوتيوب بس
    for i, p in enumerate(files):
        if a.limit and i >= a.limit:
            break
        ep = json.loads(p.read_text(encoding='utf-8')); fmt = ep.get('format')
        if ep.get('id') in done or (a.skip_published and fmt in ('carousel', 'question')):
            continue  # اتنشر خلاص (الكاروسيل بيتنشر في يومه، فمفيش إعادة)
        if fmt not in want and not (fmt == 'question' and 'carousel' in want):
            continue
        try:
            render_one(ep, fmt, p, out, timing)
        except subprocess.CalledProcessError as ex:  # حلقة واحدة بايظة ماتوقفش الدفعة كلها؛ مراجع الجودة والاحتياطي بيغطّوها
            failed.append(ep['id']); print(f'⛔ {ep["id"]}: الرندر وقع ({ex.returncode}) — هتتساب ويتنزل احتياطي مكانها', flush=True)
            continue
        print(f'⏱ {ep["id"]}: {timing[ep["id"]]} ثانية', flush=True)
    (out / 'timing.json').write_text(json.dumps(timing, ensure_ascii=False, indent=1))
    if failed:
        print(f'⚠️ رندر وقع في {len(failed)}: {", ".join(failed)}', flush=True)
        if not timing:
            raise SystemExit('ولا حلقة اترندرت')


REDO = 2  # أقصى عدد إعادات لريل فيه جملة ناقصة أو رقم مختلف


def render_reel(tool, ep, p, out):
    """🔒 2026-12-31: رندر الريل ثم فحص الـ mp4 النهائي (ci/final_check.py). لو جملة ناقصة أو رقم مختلف، الفقرة دي بس بتتولد تاني.
    لو الفحص نفسه وقع أو أداته ماركبتش: الريل بيكمّل بفحوصات qa.py العادية."""
    keep = pathlib.Path(tempfile.mkdtemp(prefix='athar_keep_')); total = 0
    paras = [s['text'] for s in ep['segments'] if s['type'] == 'narration']
    os.environ['ATHAR_VOICE_KEEP'] = str(keep)
    try:
        for k in range(REDO + 1):
            total += run(tool, p.resolve(), out.resolve()); t = time.time()
            try:
                code = subprocess.run([sys.executable, str(ROOT / 'ci' / 'final_check.py'), str(out.resolve()), str(p.resolve())], timeout=900).returncode
            except subprocess.TimeoutExpired:
                code = 1
            total += time.time() - t
            if code != 3 or k == REDO:
                if code not in (0, 3):
                    (out / f"{ep['id']}.final.json").unlink(missing_ok=True); print(f"⚠️ {ep['id']}: فحص الريل النهائي وقع، مكملين بالفحص العادي", flush=True)
                break
            for n in json.loads((out / f"{ep['id']}.final.json").read_text(encoding='utf-8'))['redo']:
                for f in keep.glob(hashlib.sha1(paras[n].encode()).hexdigest() + '.*'):
                    f.unlink()
            print(f"🔁 {ep['id']}: إعادة توليد الفقرة اللي فيها الغلط ({k + 1}/{REDO})", flush=True)
    finally:
        os.environ.pop('ATHAR_VOICE_KEEP', None); shutil.rmtree(keep, ignore_errors=True)
    return round(total, 1)


def render_one(ep, fmt, p, out, timing):
        if fmt == 'question':
            timing[ep['id']] = run(TOOLS / 'cine_still.py', 'question', p.resolve(), out.resolve())
        elif fmt == 'carousel':
            timing[ep['id']] = run(TOOLS / 'cine_still.py', 'carousel', p.resolve(), out.resolve())
        else:
            v3 = fmt == 'reel' and ep.get('engine') == 'v3'
            tool = ENGINE_V3 / 'cinema_v2.py' if v3 else TOOLS / 'cinema.py'
            timing[ep['id']] = render_reel(tool, ep, p, out) if fmt == 'reel' else run(tool, p.resolve(), out.resolve())
            if fmt == 'reel':  # 🔒 كافر احترافي لكل ريل (طلب محمد 2026-11-29)
                run(TOOLS / 'cine_still.py', 'cover', p.resolve(), out.resolve())
                if v3:
                    run(ENGINE_V3 / 'cover_v2.py', (out / f"{ep['id']}-cover.jpg").resolve())  # تباين الكافر
            if fmt == 'long':
                timing[ep['id'] + '-thumb'] = run(TOOLS / 'cine_still.py', 'thumb', p.resolve(), out.resolve())


if __name__ == '__main__':
    main()
