"""حفظ vault/published.json من غير تعارض: يدمج حالتنا فوق آخر نسخة على الريبو ويرفع (لحد 5 محاولات).
2026-12-05: تشغيلين ورا بعض (dispatch بيثبّت الـ SHA وقت الطلب) خلّوا rebase يقع، وحلقة يوتيوب اترفعت من غير ما تتسجل."""
import json, subprocess, sys, time, pathlib
P = pathlib.Path('vault/published.json'); BR = sys.argv[2] if len(sys.argv) > 2 else 'claude/project-thread-bxftep'
MSG = sys.argv[1] if len(sys.argv) > 1 else 'حالة النشر'


def merge(base, ours):
    for k, v in ours.items():
        base[k] = merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return base


def sh(*a, check=True):
    return subprocess.run(a, check=check, capture_output=True, text=True)


ours = json.loads(P.read_text(encoding='utf-8'))
for k in range(5):
    sh('git', 'fetch', '-q', 'origin', BR)
    theirs = json.loads(sh('git', 'show', f'origin/{BR}:{P}').stdout)
    out = merge(theirs, ours)
    sh('git', 'reset', '-q', '--hard', f'origin/{BR}')
    P.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    sh('git', 'add', str(P))
    if sh('git', 'diff', '--cached', '--quiet', check=False).returncode == 0:
        print('الحالة محفوظة من قبل'); break
    sh('git', 'commit', '-qm', MSG)
    if sh('git', 'push', '-q', 'origin', f'HEAD:{BR}', check=False).returncode == 0:
        print('اتحفظت الحالة'); break
    time.sleep(5 * (k + 1))
else:
    sys.exit('❌ ماقدرتش أحفظ الحالة بعد 5 محاولات')
