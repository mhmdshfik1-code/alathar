"""مولّد صوت الراوي لـ«الأثر». صمت تام تحت الصوت، مفيش أي موسيقى.
الاستخدام: python3 voice.py "نص مشكول" out.wav [--engine piper|edge]
المحرك الافتراضي بيتحدد من voice_config.json (اختيار محمد)."""
import json, os, subprocess, sys, tempfile, pathlib, asyncio
HERE = pathlib.Path(__file__).resolve().parent
CFG = json.loads((HERE / 'voice_config.json').read_text())
sys.path.insert(0, str(HERE))
from arabic_norm import spoken, for_tts

def _piper(text, out):
    c = CFG['piper']
    for k in range(3):  # piper بيقع أحياناً من غير سبب واضح؛ نعيد ونطبع الخطأ لو فضل
        r = subprocess.run(['piper', '-m', c['model'], '-f', out, '--length-scale', str(c['length_scale']),
                            '--sentence-silence', str(c['sentence_silence'])], input=text.encode(), cwd=tempfile.gettempdir(),
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        if r.returncode == 0 and os.path.exists(out) and os.path.getsize(out) > 1000: return
        print('piper failed', r.returncode, r.stderr.decode(errors='ignore')[-600:], file=sys.stderr)
    raise RuntimeError('piper failed 3x')

def _edge(text, out):
    import edge_tts
    c = CFG['edge']
    async def go():
        kw = {'proxy': os.environ.get('HTTPS_PROXY')} if os.environ.get('HTTPS_PROXY') else {}
        await edge_tts.Communicate(text, c['voice'], rate=c['rate'], pitch=c['pitch'], **kw).save(out + '.mp3')
    asyncio.run(go())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out + '.mp3', out], check=True); os.remove(out + '.mp3')

def synth(text, out, engine=None):
    """بيولّد wav نضيف 48kHz mono، معاير على -16 LUFS، ومن غير أي صوت تاني."""
    engine = engine or CFG['engine']
    raw = tempfile.mktemp(suffix='.wav')
    {'piper': _piper, 'edge': _edge}[engine](for_tts(text), raw)  # أحكام الوقف قبل الصوت
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', 'loudnorm=I=-16:TP=-1.5:LRA=7',
                    '-ar', '48000', '-ac', '1', out], check=True, cwd=tempfile.gettempdir())
    os.remove(raw)
    return out

def duration(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())

if __name__ == '__main__':
    a = sys.argv[1:]
    eng = a[a.index('--engine') + 1] if '--engine' in a else None
    print(synth(a[0], a[1], eng), round(duration(a[1]), 2), 's')
