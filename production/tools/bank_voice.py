"""صوت البنك كله مرة واحدة: كل حديث يتولد بصوت كريم ويتفحص (لحد 3 محاولات).
اللي يعدّي يتحفظ في audio/hadith/<id>-<hash>.wav ويتعاد استخدامه في الحلقات؛ اللي مايعدّيش = مكتوب في صمت.
الاستخدام: python3 tools/bank_voice.py [bank.json] [--only H0001,H0002]
"""
import json, os, sys, hashlib, pathlib, shutil, time, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from voice import synth
from pron_check import check_audio
import design as D

ROOT = pathlib.Path(os.environ.get('BV_ROOT', '/mnt/project-files/production/audio/hadith'))  # BV_ROOT = تجربة في فولدر منفصل
REPORT = ROOT / 'report.json'

def key(h):
    txt = D.lead(h) + h['text']
    return txt, f"{h['id']}-{hashlib.sha1(txt.encode()).hexdigest()[:10]}"

def cached(h):
    """للـ cinema.py: يرجّع (wav, rep) لو الحديث اتفحص قبل كده بنفس النص بالظبط."""
    txt, k = key(h); rep = json.loads(REPORT.read_text()).get(h['id']) if REPORT.exists() else None
    if not rep or rep.get('key') != k: return None
    return (str(ROOT / f'{k}.wav') if rep['decision'] == 'audio' else None), rep

def run(bank_path, only=None, tries=3):
    ROOT.mkdir(parents=True, exist_ok=True)
    bank = json.load(open(bank_path)); report = json.loads(REPORT.read_text()) if REPORT.exists() else {}
    tmp = pathlib.Path(tempfile.mkdtemp())
    for h in bank:
        if only and h['id'] not in only: continue
        if (h.get('verified_by_2') or {}).get('result') != 'مطابق': report[h['id']] = {'decision': 'skip', 'why': 'verified_by_2'}; continue
        txt, k = key(h)
        if report.get(h['id'], {}).get('key') == k: continue  # اتعمل قبل كده
        t = time.time()
        for n in range(tries):
            wav = str(tmp / f'{k}-{n}.wav'); synth(txt, wav); rep = check_audio(wav, txt, second=(os.environ.get('BV_SECOND') == '1') or None); rep['attempts'] = n + 1
            if rep['pass']: shutil.copy(wav, ROOT / f'{k}.wav'); break
        rep.update(key=k, chars=len(h['text']), secs=round(time.time() - t, 1)); report[h['id']] = rep
        REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=1))
        print(h['id'], rep['decision'], rep['attempts'], rep['secs'], flush=True)
    ok = sum(r.get('decision') == 'audio' for r in report.values())
    print(f'audio {ok} / {len(report)}')

if __name__ == '__main__':
    a = sys.argv[1:]; only = None
    if '--only' in a: i = a.index('--only'); only = set(a[i + 1].split(',')); del a[i:i + 2]
    run(a[0] if a else '/mnt/project-files/bank/hadith.json', only)
