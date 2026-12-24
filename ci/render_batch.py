#!/usr/bin/env python3
"""بيرندر الحلقات اللي عدّت المراجعات التلاتة بس (حسب review.json، وبعد تبديل الاحتياطي).
الاستخدام: python3 ci/render_batch.py batch/<الأسبوع>/ out/ [--only reel,carousel,long] [--limit N]
الحلقة الطويلة: فيديو 16:9 + SRT + PDF التخريجات + تامبنيل. الريل: فيديو 9:16 + SRT + PDF. الكاروسيل: 7 شرايح + كابشن.
"""
import argparse, json, pathlib, subprocess, sys, time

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


def render_one(ep, fmt, p, out, timing):
        if fmt == 'question':
            timing[ep['id']] = run(TOOLS / 'cine_still.py', 'question', p.resolve(), out.resolve())
        elif fmt == 'carousel':
            timing[ep['id']] = run(TOOLS / 'cine_still.py', 'carousel', p.resolve(), out.resolve())
        else:
            v3 = fmt == 'reel' and ep.get('engine') == 'v3'
            timing[ep['id']] = run(ENGINE_V3 / 'cinema_v2.py' if v3 else TOOLS / 'cinema.py', p.resolve(), out.resolve())
            if fmt == 'reel':  # 🔒 كافر احترافي لكل ريل (طلب محمد 2026-11-29)
                run(TOOLS / 'cine_still.py', 'cover', p.resolve(), out.resolve())
                if v3:
                    run(ENGINE_V3 / 'cover_v2.py', (out / f"{ep['id']}-cover.jpg").resolve())  # تباين الكافر
            if fmt == 'long':
                timing[ep['id'] + '-thumb'] = run(TOOLS / 'cine_still.py', 'thumb', p.resolve(), out.resolve())


if __name__ == '__main__':
    main()
