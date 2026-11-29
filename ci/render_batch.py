#!/usr/bin/env python3
"""بيرندر الحلقات اللي عدّت المراجعات التلاتة بس (حسب review.json، وبعد تبديل الاحتياطي).
الاستخدام: python3 ci/render_batch.py batch/<الأسبوع>/ out/ [--only reel,carousel,long] [--limit N]
الحلقة الطويلة: فيديو 16:9 + SRT + PDF التخريجات + تامبنيل. الريل: فيديو 9:16 + SRT + PDF. الكاروسيل: 7 شرايح + كابشن.
"""
import argparse, json, pathlib, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS = ROOT / 'production' / 'tools'


def run(*a):
    t = time.time()
    subprocess.run([sys.executable, *map(str, a)], check=True, cwd=str(pathlib.Path.home()))
    return round(time.time() - t, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('batch'); ap.add_argument('out')
    ap.add_argument('--only', default='long,reel,carousel'); ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()
    batch, out = pathlib.Path(a.batch), pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rv = json.loads((batch / 'review.json').read_text(encoding='utf-8'))
    if not rv.get('pass'):
        raise SystemExit('review.json مش pass — ممنوع رندر دفعة فيها حلقة واقفة')
    swaps = {s['out']: ROOT / s['in'] if not pathlib.Path(s['in']).is_absolute() else pathlib.Path(s['in']) for s in rv['swaps']}
    files = []
    for name, r in rv['episodes'].items():
        files.append(swaps[name] if name in swaps else batch / name)
    want = set(a.only.split(',')); timing = {}
    for i, p in enumerate(files):
        if a.limit and i >= a.limit:
            break
        ep = json.loads(p.read_text(encoding='utf-8')); fmt = ep.get('format')
        if fmt not in want and not (fmt == 'question' and 'carousel' in want):
            continue
        if fmt == 'question':
            timing[ep['id']] = run(TOOLS / 'cine_still.py', 'question', p.resolve(), out.resolve())
        elif fmt == 'carousel':
            timing[ep['id']] = run(TOOLS / 'cine_still.py', 'carousel', p.resolve(), out.resolve())
        else:
            timing[ep['id']] = run(TOOLS / 'cinema.py', p.resolve(), out.resolve())
            if fmt == 'reel':  # 🔒 كافر احترافي لكل ريل (طلب محمد 2026-11-29)
                run(TOOLS / 'cine_still.py', 'cover', p.resolve(), out.resolve())
            if fmt == 'long':
                timing[ep['id'] + '-thumb'] = run(TOOLS / 'cine_still.py', 'thumb', p.resolve(), out.resolve())
        print(f'⏱ {ep["id"]}: {timing[ep["id"]]} ثانية', flush=True)
    (out / 'timing.json').write_text(json.dumps(timing, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
