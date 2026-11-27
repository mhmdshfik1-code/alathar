"""فحص النطق (ARCHITECTURE بند 7): صوت مولّد ← نص ← مقارنة بنص البنك.
المرحلة 1 (الحروف): Whisper large-v3 بيكتب اللي سمعه، ولازم يطابق حروف الحديث 100٪.
المرحلة 2 (التشكيل): موديل DiaCTC بيستخرج الحركات اللي اتنطقت فعلاً، وبتتقارن بتشكيل البنك.
أي فرق في أي مرحلة = الحديث يتعرض مكتوب بس (text_only). مفيش «تقريباً».

الاستخدام:
  python3 pron_check.py audio.wav "النص المشكول"          ← فحص ملف واحد
  python3 pron_check.py --script episode.txt bank.json out/ ← يولّد صوت كل حديث في السكربت ويفحصه
الخروج: 0 = كله عدّى، 1 = فيه حديث هيتعرض مكتوب بس."""
import difflib, json, os, re, subprocess, sys, pathlib
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from arabic_norm import letters, spoken
os.environ.setdefault('HF_HUB_DISABLE_XET', '1')
SECOND = json.loads((pathlib.Path(__file__).parent / 'voice_config.json').read_text()).get('second_listener', False)
TAG = re.compile(r'\[\[(H\d{4})\]\]\s*«([^»]+)»')
_whisper = None

def load16k(path):
    raw = subprocess.run(['ffmpeg', '-v', 'quiet', '-i', path, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)

def transcribe(path):
    global _whisper
    if _whisper is None:
        from faster_whisper import WhisperModel
        _whisper = WhisperModel('large-v3', device='cpu', compute_type='int8')
    # من غير initial_prompt عمداً: لو اديناه النص هيتحيّز ويخبّي الغلط.
    segs, _ = _whisper.transcribe(load16k(path), language='ar', beam_size=5, temperature=0.0,
                                  condition_on_previous_text=False, vad_filter=False)
    return ' '.join(s.text for s in segs).strip()

def letter_diff(expected, heard):
    """مقارنة حرف بحرف من غير مسافات (Whisper ساعات بيفصل/يلزق الكلمات: «فيمن» = «في من»)."""
    a, b = list(letters(expected).replace(' ', '')), list(letters(heard).replace(' ', ''))
    ops = [(t, ''.join(a[max(0,i1-3):i2+3]), ''.join(b[max(0,j1-3):j2+3]))
           for t, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if t != 'equal']
    return ops

def _spans(expected, heard):
    a, b = letters(expected).replace(' ', ''), letters(heard).replace(' ', '')
    return [(i1, i2) for t, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if t != 'equal']

def second_listener(text, whisper_heard, diac_heard, max_diffs=2, max_len=4):
    """المستمع التاني (DiaCTC): كل فرق صغير لقاه Whisper لازم DiaCTC يسمعه صح بالظبط في نفس المكان (±1 حرف).
    أكتر من max_diffs فروق، أو فرق أطول من max_len حرف = يفضل مرفوض."""
    w = _spans(text, whisper_heard)
    if not w or len(w) > max_diffs: return False, 'كتير'
    d = _spans(text, re.sub('[\u064b-\u0652\u0670]', '', diac_heard))
    for i1, i2 in w:
        if (i2 - i1) > max_len: return False, 'فرق طويل'
        if any(not (j2 < i1 - 1 or j1 > i2 + 1) for j1, j2 in d): return False, f'المستمع التاني سمع فرق عند {i1}'
    return True, f'{len(w)} فرق من Whisper، المستمع التاني سمعهم صح'

def check_audio(path, text, diac=True, second=None):
    if second is None: second = SECOND
    if re.search(r'[0-9\u0660-\u0669]', text):
        return {'pass': False, 'decision': 'text_only', 'letters_ok': False,
                'letter_diffs': [('bank', 'نص البنك فيه أرقام (غالباً حديث تاني ملزوق) — يترجع لثريد البنك', '')]}
    heard = transcribe(path)
    ops = letter_diff(text, heard)
    rep = {'heard': heard, 'letters_ok': not ops, 'letter_diffs': ops}
    if diac and not ops:
        try:
            from diac_check import diac_compare
            rep.update(diac_compare(path, spoken(text)))
        except ImportError as e:
            rep.update({'diac_ok': False, 'diac_error': f'موديل التشكيل مش متسطب: {e}'})
    elif diac and second:  # قرار محمد على «المستمع التاني» — مقفول افتراضياً
        from diac_check import diac_compare
        dc = diac_compare(path, spoken(text)); ok, why = second_listener(spoken(text), heard, dc['heard_diac'])
        rep['second_listener'] = why
        if ok: rep['letters_ok'] = True; rep.update(dc)
        else: rep['diac_ok'] = False
    elif diac:
        rep['diac_ok'] = False
    rep['pass'] = rep['letters_ok'] and rep.get('diac_ok', True)
    rep['decision'] = 'audio' if rep['pass'] else 'text_only'
    return rep

def check_script(script_path, bank_path, out_dir):
    from voice import synth
    bank = {r['id']: r for r in json.load(open(bank_path))}
    out = pathlib.Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    results = {}
    for hid, _q in TAG.findall(pathlib.Path(script_path).read_text()):
        if hid in results: continue
        text = bank[hid]['text']
        wav = str(out / f'{hid}.wav')
        synth(text, wav)
        results[hid] = check_audio(wav, text)
        print(hid, results[hid]['decision'], results[hid].get('letter_diffs') or results[hid].get('diac_diffs', ''))
    (out / 'pron_report.json').write_text(json.dumps(results, ensure_ascii=False, indent=1))
    return results

if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == '--script':
        res = check_script(a[1], a[2], a[3])
        sys.exit(0 if all(r['pass'] for r in res.values()) else 1)
    r = check_audio(a[0], a[1])
    print(json.dumps(r, ensure_ascii=False, indent=1))
    sys.exit(0 if r['pass'] else 1)
