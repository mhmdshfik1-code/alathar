"""مولّد صوت الراوي لـ«الأثر». صمت تام تحت الصوت، مفيش أي موسيقى.
الاستخدام: python3 voice.py "نص مشكول" out.wav
🔒 قاعدة الصوت (ARCHITECTURE 7): الصوت المعتمد «كريم» بس، بالبصمة اللي في voice_config.json. أي موديل أو محرك تاني = الرندر يقف،
ومفيش رجوع أوتوماتيك لصوت أضعف. صوت جديد يدخل بس بعد ما محمد يعتمده بالسمع."""
import hashlib, json, math, os, re, subprocess, sys, tempfile, pathlib
HERE = pathlib.Path(__file__).resolve().parent
CFG = json.loads((HERE / 'voice_config.json').read_text())
sys.path.insert(0, str(HERE))
from arabic_norm import spoken, for_tts

_ok = False

def _approved():
    """الموديل لازم يكون هو نفسه اللي محمد اعتمده (بصمة sha256)، مش أي ملف بنفس الاسم."""
    global _ok
    if _ok: return
    if CFG['engine'] != 'piper': raise RuntimeError(f"محرك صوت مش معتمد: {CFG['engine']}")
    for ext, key in (('', 'sha256'), ('.json', 'sha256_json')):  # الـ json فيه إعدادات الإلقاء نفسها
        h = hashlib.sha256(pathlib.Path(CFG['piper']['model'] + ext).read_bytes()).hexdigest()
        if h != CFG['piper'][key]: raise RuntimeError(f'موديل الصوت مش هو المعتمد (kareem.onnx{ext} sha256 {h[:12]}…)، الرندر يقف')
    _ok = True

def _piper(text, out):
    _approved()
    c = CFG['piper']
    for k in range(3):  # piper بيقع أحياناً من غير سبب واضح؛ نعيد ونطبع الخطأ لو فضل
        r = subprocess.run(['piper', '-m', c['model'], '-f', out, '--length-scale', str(c['length_scale']),
                            '--sentence-silence', str(c['sentence_silence'])], input=text.encode(), cwd=tempfile.gettempdir(),
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        if r.returncode == 0 and os.path.exists(out) and os.path.getsize(out) > 1000: return
        print('piper failed', r.returncode, r.stderr.decode(errors='ignore')[-600:], file=sys.stderr)
    raise RuntimeError('piper failed 3x')

def synth(text, out):
    """بيولّد wav نضيف 48kHz mono، معاير على -16 LUFS، ومن غير أي صوت تاني."""
    raw = tempfile.mktemp(suffix='.wav')
    _piper(for_tts(text), raw)  # أحكام الوقف قبل الصوت
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', 'loudnorm=I=-16:TP=-1.5:LRA=7',
                    '-ar', '48000', '-ac', '1', out], check=True, cwd=tempfile.gettempdir())
    os.remove(raw)
    return out

CLEAN = {'soft': "entry(0,0);entry(120,0);entry(280,-1.5);entry(500,-1.5);entry(1000,0);entry(2500,1);entry(4000,4);"
                 "entry(6000,7);entry(9000,8);entry(11000,6);entry(16000,0)"}

def clean(wav, out):
    """تنقية «كريم» (🔒 اختيار محمد بودنه 2026-12-30: «بعد ١»): بتشيل الكتمة وتظبط العلو على -16 LUFS، والمدة زي ما هي بالعيّنة.
    بتتنفذ بعد فحص النطق مش قبله: موديل التشكيل بيرفض أحاديث سليمة لو سمعها بعد التنقية. ممنوعة على التلاوات.
    لو التنقية وقعت، الحلقة تقف واللي بعدها ينزل: مفيش رجوع للصوت المكتوم."""
    prof = CFG.get('clean')
    if not prof: return wav
    pre = ("aresample=48000,highpass=f=70,firequalizer=gain_entry='" + CLEAN[prof] + "':accuracy=20:zero_phase=on,deesser=i=0.35:m=0.5:f=0.5,"
           "acompressor=threshold=-20dB:ratio=2:attack=8:release=120:knee=4,alimiter=limit=0.7:level=false")
    def ff(af, *o): return subprocess.run(['ffmpeg', '-hide_banner', '-y', '-i', wav, '-af', af, *o], capture_output=True, text=True, check=True).stderr
    try:
        m = json.loads(re.findall(r'\{[^{}]+\}', ff(pre + ',loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'))[-1])
        g = -16 - float(m['input_i']); g = g if math.isfinite(g) else 0.0
        ff(f'{pre},volume={g:.2f}dB,aresample=192000,alimiter=limit=0.82:attack=3:release=60:level=false,aresample=48000,'
           f'apad,atrim=0:{duration(wav):.6f}', '-ar', '48000', '-ac', '1', '-c:a', 'pcm_s16le', out)
        return out
    except (subprocess.CalledProcessError, IndexError, KeyError, ValueError) as e:
        raise RuntimeError('تنقية الصوت وقعت: ' + (getattr(e, 'stderr', '') or str(e))[-400:]) from e

def duration(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())

if __name__ == '__main__':
    a = sys.argv[1:]
    print(synth(a[0], a[1]), round(duration(a[1]), 2), 's')
