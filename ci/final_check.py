#!/usr/bin/env python3
"""فحص الريل النهائي بعد المونتاج وقبل النشر (🔒 2026-12-31، محمد عن طريق صندوق الأفكار). ARCHITECTURE بند 7.1.
الفرق عن pron_check: هناك الصوت بيتفحص خام قبل المونتاج، وهنا بيتفحص ملف الـ mp4 اللي هينزل فعلاً (بعد التنقية والقص والتجميع).
  الكلام: faster-whisper large-v3-turbo على السيرفر (من غير مفتاح ومن غير رفع لأي خدمة) ← مقارنة بالسكريبت.
          رقم مختلف أو جملة ناقصة = مشكلة. الفرق الإملائي بيتعدّى لأن التفريغ نفسه بيغلط.
          أي شك بيتسمع تاني بـ large-v3، ولازم الاتنين يتفقوا علشان تبقى مشكلة.
  الصور:  من فريمات الريل: العربي بيتقري (متصل ومش معكوس)، والكلام داخل من اليمين. ومن المتصفح وقت الرندر
          (layout في timeline.json): مفيش نص متغطي أو برّه الكادر.
  الحديث والرواية: المكتوب على الشاشة وفي الترجمة بيتقارن بنص البنك حرف وحركة، مش بالتفريغ.
لو أداة ماركبتش، الفحص بيتسجل «ماتعملش» بالسبب والنشر بيكمّل بفحوصات qa.py العادية.
  python3 ci/final_check.py <فولدر الريل> <ملف الحلقة json>     ← بيكتب <id>.final.json، وqa.py بيقراه
الخروج: 0 سليم أو الأداة مش متاحة، 3 فيه جملة محتاجة توليد تاني (أرقام الفقرات في "redo")."""
import difflib, io, json, os, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'ci'), str(ROOT / 'production' / 'tools'), str(ROOT / 'identity' / 'brand')]
os.environ.setdefault('HF_HUB_DISABLE_XET', '1')
from arabic_norm import letters, spoken  # noqa: E402
import follow as FW  # noqa: E402
TURBO = os.environ.get('ATHAR_TURBO', 'mobiuslabsgmbh/faster-whisper-large-v3-turbo')
LARGE = os.environ.get('ATHAR_LARGE', 'large-v3')
MIN_HEARD = 0.55   # أقل من كده من حروف الجملة اتسمع = الجملة ناقصة
MIN_READ = 0.60    # وسيط قراية الكلام من الفريمات؛ الريل السليم فوق 0.9 والمعكوس تحت 0.5

# ======================= الأرقام =======================
_U = {'واحد': 1, 'واحده': 1, 'اثنان': 2, 'اثنين': 2, 'اثنتان': 2, 'اثنتين': 2, 'اثنا': 2, 'اثني': 2, 'اثنتا': 2, 'اثنتي': 2,
      'ثلاث': 3, 'اربع': 4, 'خمس': 5, 'ست': 6, 'سبع': 7, 'ثمان': 8, 'ثماني': 8, 'تسع': 9, 'عشر': 10}
NUM = {**_U, **{k + 'ه': v for k, v in _U.items() if v > 2}}
for _w, _v in (('عشر', 20), ('ثلاث', 30), ('اربع', 40), ('خمس', 50), ('ست', 60), ('سبع', 70), ('ثمان', 80), ('تسع', 90)):
    NUM[_w + 'ون'] = NUM[_w + 'ين'] = _v
for _h in ('مايه', 'ميه', 'مييه'):
    NUM[_h] = 100
    NUM.update({k + _h: v * 100 for k, v in _U.items() if 2 < v < 10})
NUM.update({'مايتان': 200, 'مايتين': 200, 'ميتان': 200, 'ميتين': 200, 'الف': 1000, 'الاف': 1000, 'الفان': 2000, 'الفين': 2000,
            'مليون': 10 ** 6, 'نصف': .5, 'ثلث': 1 / 3, 'ربع': .25})
DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')


def num_of(tok):
    """قيمة كلمة عدد (بعد letters)، أو None."""
    for t in (tok, re.sub(r'^[وف]', '', tok), re.sub(r'^[وف]?(بال|كال|ال|لل|ب|ل|ك)', '', tok)):
        if t in NUM:
            return NUM[t]
    return None


def split_num(n):
    """73 ← [70، 3] و1200 ← [1000، 200]: التفريغ بيكتب الرقم بالأرقام والسكريبت بيكتبه كلمات."""
    if n >= 1000:
        k = n // 1000
        return ([2000] if k == 2 else ([] if k == 1 else split_num(k)) + [1000]) + split_num(n % 1000)
    out = [n // 100 * 100] if n >= 100 else []
    n %= 100
    if 10 < n < 20:
        return out + [n - 10, 10]
    return out + [x for x in (n // 10 * 10, n % 10) if x]


def tokens(text):
    """[(حروف الكلمة، قيم الأعداد)] مع الأرقام المكتوبة أرقام."""
    out = []
    for w in re.sub(r'([0-9٠-٩]+)', r' \1 ', text or '').split():
        d = w.translate(DIGITS)
        if d.isdigit():
            out.append(('', split_num(int(d)))); continue
        for t in letters(w).split():
            v = num_of(t); out.append((t, [] if v is None else [v]))
    return out


# ======================= الكلام =======================
def sentences(text):
    return [x.strip() for x in re.split(r'(?<=[.!?؟…])\s+', text) if x.strip()]


def units(ep, tline, bank, hist, lead):
    """كل اللي لازم يتسمع بالترتيب. الحديث المكتوب في صمت مش فيهم، فغيابه من التفريغ مش نقص."""
    out, para = [], -1
    for s, g in zip(ep['segments'], tline['segments']):
        if s['type'] == 'narration':
            para += 1
            out += [{'kind': 'narration', 'para': para, 'text': x} for x in sentences(s['text'])]
        elif s['type'] in ('hadith', 'history') and g.get('voiced'):
            r = (bank if s['type'] == 'hadith' else hist)[s['id']]
            out.append({'kind': 'quote', 'id': s['id'], 'text': (lead(r) if s['type'] == 'hadith' else 'رواية تاريخية. ') + r['text']})
        elif s['type'] == 'closing':
            out.append({'kind': 'closing', 'text': 'والله أعلم.'})
            if (tline.get('follow') or {}).get('voiced'):
                out.append({'kind': 'follow', 'text': FW.cta(ep)[0]})
    return out


def compare(us, heard):
    """بيرجّع المشاكل: [{'unit','why','kind'}]. المقارنة بالحروف من غير مسافات ولا تشكيل."""
    exp, own = '', []
    for i, u in enumerate(us):
        u['a'] = len(exp); exp += letters(u['text']).replace(' ', ''); u['b'] = len(exp)
    hs, hn = '', []
    for t, v in tokens(heard):
        hn += [(len(hs), x) for x in v]; hs += t
    match = [None] * len(exp)
    for m in difflib.SequenceMatcher(None, exp, hs, autojunk=False).get_matching_blocks():
        if m.size >= 2:
            for k in range(m.size):
                match[m.a + k] = m.b + k
    bad = []
    for i, u in enumerate(us):
        span = match[u['a']:u['b']]; hit = [x for x in span if x is not None]; n = max(1, len(span))
        u['heard'] = round(len(hit) / n, 2)
        # أول ورا آخر حرف اتسمع قبل الجملة وبعدها: الأعداد اللي في النص بينهم بتاعة الجملة دي
        lo = max((x for x in match[:u['a']] if x is not None), default=-1)
        hi = min((x for x in match[u['b']:] if x is not None), default=len(hs) + 1)
        want = [v for _, vs in tokens(u['text']) for v in vs]; got = [v for p, v in hn if lo < p <= hi]
        # العدد لوحده (٪ أرقام) بيخلّي الجملة تبان ناقصة وهي مش ناقصة
        digits = sum(len(t) for t, v in tokens(u['text']) if v) if got and sorted(want) == sorted(got) else 0
        if (len(hit) + digits) / n < MIN_HEARD:
            bad.append({'unit': i, 'kind': 'missing', 'why': f'الجملة ناقصة: «{u["text"][:70]}»'}); continue
        if u['kind'] == 'quote':
            continue  # نص الحديث بيتقارن بالمصدر المكتوب، مش بالتفريغ
        run = start = 0
        for k, x in enumerate(span + [0]):
            if x is None:
                start = k if not run else start; run += 1; continue
            if run >= 9 and not digits:
                p, q = [y for y in match[:u['a'] + start] if y is not None], [y for y in match[u['a'] + start + run:] if y is not None]
                gap = (min(q) if q else len(hs)) - (max(p) + 1 if p else 0)
                if gap < .4 * run:
                    bad.append({'unit': i, 'kind': 'missing', 'why': f'جزء ناقص («{exp[u["a"] + start:u["a"] + start + run]}») من: «{u["text"][:70]}»'}); break
            run = 0
        if u['kind'] != 'narration':
            continue
        miss, extra = list(want), []
        for v in got:
            miss.remove(v) if v in miss else extra.append(v)
        # عدد اتكتب غلط إملائي في التفريغ («مائة» ← «ماءة»): حروفه اتسمعت ومفيش عدد تاني مكانه = سليم
        if miss and not extra:
            pos, lost = u['a'], []
            for t, vs in tokens(u['text']):
                if vs and vs[0] in miss and sum(x is not None for x in match[pos:pos + len(t)]) < .5 * len(t):
                    lost += vs
                pos += len(t)
            miss = lost
        if miss or extra:
            bad.append({'unit': i, 'kind': 'number', 'why': f'رقم مختلف في «{u["text"][:70]}»: المكتوب {want} والمسموع {got}'})
    return bad


def hear(mp4, model):
    import numpy as np
    from faster_whisper import WhisperModel
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(mp4), '-vn', '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    # من غير initial_prompt: لو عرف النص هيخبّي الغلط. vad علشان الصمت مايطلّعش كلام من عنده.
    segs, _ = WhisperModel(model, device='cpu', compute_type='int8').transcribe(
        np.frombuffer(raw, np.float32), language='ar', beam_size=5, temperature=0.0, condition_on_previous_text=False, vad_filter=True)
    return ' '.join(s.text.strip() for s in segs)


def speech(us, mp4, listen=hear):
    r = {'heard': listen(mp4, TURBO)}
    bad = compare(us, r['heard'])
    if bad:
        r['heard_2'] = listen(mp4, LARGE)
        second = {(b['unit'], b['kind']) for b in compare(us, r['heard_2'])}
        r['doubt'] = [b['why'] for b in bad if (b['unit'], b['kind']) not in second]  # التفريغ الأول بس هو اللي غلط
        bad = [b for b in bad if (b['unit'], b['kind']) in second]
    return r, bad


# ======================= الصور =======================
def frame(mp4, t):
    from PIL import Image
    p = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{max(0, t):.3f}', '-i', str(mp4), '-frames:v', '1', '-c:v', 'png', '-f', 'image2pipe', '-'], capture_output=True, check=True)
    return Image.open(io.BytesIO(p.stdout)).convert('L')


def ocr(im, scale):
    im = im.point(lambda v: 255 if v <= 60 else max(0, int(255 - (v - 60) * 1.7)))
    im = im.resize((int(im.width * scale), int(im.height * scale))); b = io.BytesIO(); im.save(b, 'PNG')
    r = subprocess.run(['tesseract', '-', '-', '-l', 'ara', '--psm', '6'], input=b.getvalue(), capture_output=True, env={**os.environ, 'OMP_THREAD_LIMIT': '1'}, check=True)
    return letters(r.stdout.decode('utf-8', 'ignore')).replace(' ', '')


def read_score(im, text):
    """كام من حروف النص اتقرا بالترتيب من الصورة (أحسن مقاسين). المعكوس أو المفكوك مابيتقريش."""
    want = letters(text.replace('ﷺ', '')).replace(' ', '')
    best = 0
    for sc in (.5, 1.0):
        got = ocr(im, sc)
        m = sum(b.size for b in difflib.SequenceMatcher(None, want, got, autojunk=False).get_matching_blocks() if b.size >= 2)
        best = max(best, m / max(1, len(want)))
        if best > .9:
            break
    return round(best, 2)


def from_right(early, late):
    """الكلام داخل من اليمين؟ بنقارن فريم في أول الجملة بفريم في آخرها: اللي ظهر الأول لازم يكون في يمين السطر. None = مش واضح."""
    w, h = late.size; a, b = early.tobytes(), late.tobytes()
    rows = [sum(v > 170 for v in b[y * w:(y + 1) * w]) for y in range(h)]
    y0 = next((y for y in range(h) if rows[y] > 12), None)
    if y0 is None:
        return None
    cols_a, cols_b = set(), set()
    for y in range(y0, min(h, y0 + 80), 2):
        for x in range(0, w, 2):
            if b[y * w + x] > 170:
                cols_b.add(x)
                if a[y * w + x] > 120:
                    cols_a.add(x)
    if len(cols_b) < 60 or not .1 < len(cols_a) / len(cols_b) < .8:
        return None
    return sum(cols_a) / len(cols_a) > sum(cols_b) / len(cols_b)


def visual(ep, mp4, subs, tline, bank, hist, lead, split_hadith):
    """[(النوع، النص، الدرجة)] + تصويت «داخل من اليمين»."""
    from qa import classify_subs
    jobs, turns = [], []
    for a, b, t, k in classify_subs(ep, subs):
        if k == 'narr' and b - a >= 1.0:
            jobs.append(('narration', t, b - .3)); turns.append((a + .05 + max(.4, (b - a) * .75) * .5, b - .3))
        elif k == 'close':
            jobs.append(('closing', t, b - .35))
    for s, g in zip(ep['segments'], tline['segments']):
        if s['type'] not in ('hadith', 'history'):
            continue
        r = (bank if s['type'] == 'hadith' else hist)[s['id']]
        parts = split_hadith(r['text'], 300) if s['type'] == 'hadith' else [r['text']]
        if g.get('silent_text') and len(g['silent_text']) == len(parts):
            jobs += [(s['type'], p, x['at'] + x['dur'] - .3) for p, x in zip(parts, g['silent_text'])]
        elif len(parts) == 1:
            jobs.append((s['type'], parts[0], g['end'] - .35))
    box = lambda im: im.crop((30, 250, im.width - 30, 1640))
    sub = lambda im: im.crop((30, 960, im.width - 30, 1500))  # السرد تحت، ورسمة المشهد (الساعة الرملية) بتلخبط القراية
    cap = lambda im: im.crop((30, 1000, im.width - 30, 1400))
    with ThreadPoolExecutor(os.cpu_count() or 2) as ex:
        scores = list(ex.map(lambda j: read_score((sub if j[0] == 'narration' else box)(frame(mp4, j[2])), j[1]), jobs))
        votes = list(ex.map(lambda x: from_right(cap(frame(mp4, x[0])), cap(frame(mp4, x[1]))), turns))
    return [(j[0], j[1], s) for j, s in zip(jobs, scores)], [v for v in votes if v is not None]


def written(ep, subs, tline, bank, hist, lead):
    """الحديث في الترجمة وعلى الشاشة = نص البنك بالحرف والحركة. والقفلة «والله أعلم» + المصدر."""
    bad = []; flat = lambda t: re.sub(r'\s+', '', spoken(t))
    for s, g in zip(ep['segments'], tline['segments']):
        scr = ' '.join(x['text'] for x in g.get('screen') or [])
        if s['type'] in ('hadith', 'history'):
            r = (bank if s['type'] == 'hadith' else hist)[s['id']]
            sub = ' '.join(t for a, b, t in subs if g['start'] - .02 <= a < g['end'] - .02)
            if flat(r['text']) not in flat(sub):
                bad.append(f'{s["id"]}: الترجمة مش مطابقة لنص البنك')
            if g.get('screen') and flat(r['text']) not in flat(scr):
                bad.append(f'{s["id"]}: المكتوب على الشاشة مش مطابق لنص البنك')
        elif s['type'] == 'closing':
            if not any(letters(t) == 'والله اعلم' for a, b, t in subs):
                bad.append('القفلة من غير «والله أعلم»')
            nums = [str(bank[x['id']]['number']) for x in ep['segments'] if x['type'] == 'hadith'][:1]
            if g.get('screen') and not all(n in scr for n in nums):
                bad.append('القفلة من غير المصدر')
    return bad


# ======================= التشغيل =======================
def check(folder, ep, listen=hear):
    import design
    from qa import read_srt, load_bank
    from render import split_hadith
    folder = pathlib.Path(folder); i = ep['id']; mp4 = folder / f'{i}.mp4'
    tline = json.loads((folder / f'{i}.timeline.json').read_text(encoding='utf-8')); subs = read_srt(folder / f'{i}.srt')
    bank, hist = load_bank(); notes, redo = [], []
    note = lambda level, code, msg: notes.append({'level': level, 'code': code, 'msg': msg})
    rep = {'id': i, 'notes': notes, 'redo': redo}
    for m in written(ep, subs, tline, bank, hist, design.lead):
        note('block', 'R3', m)
    for g in tline['segments']:
        for m in g.get('layout') or []:
            note('block', 'R4', m)
    try:
        us = units(ep, tline, bank, hist, design.lead); sp, bad = speech(us, mp4, listen); rep['speech'] = sp
        sp['units'] = [[u['kind'], u['heard']] for u in us]
        for b in bad:
            u = us[b['unit']]; note('warn' if u['kind'] == 'follow' else 'block', 'R1' if b['kind'] == 'missing' else 'R2', b['why'])
            if u['kind'] == 'narration' and u['para'] not in redo:
                redo.append(u['para'])
    except Exception as ex:  # الأداة ماركبتش أو الموديل مانزلش: النشر مايقفش
        note('warn', 'R0', f'تفريغ الريل النهائي ماتعملش، والاعتماد على فحص النطق قبل المونتاج: {type(ex).__name__}: {str(ex)[:160]}')
    try:
        seen, votes = visual(ep, mp4, subs, tline, bank, hist, design.lead, split_hadith)
        sc = sorted(x[2] for x in seen); med = sc[len(sc) // 2] if sc else 1
        rep['frames'] = {'read_median': med, 'read_min': sc[0] if sc else None, 'right': f'{sum(votes)}/{len(votes)}'}
        if med < MIN_READ:
            note('block', 'R5', f'الكلام على الشاشة مش مقري في الفريمات (وسيط {med:.0%}): معكوس أو مفكوك')
        rep['frames']['weak'] = [t[:50] for k, t, x in seen if x < .5]  # للمعلومة بس: القراية الآلية بتغلط في سطر واحد والنص سليم
        if len(votes) >= 3 and sum(votes) * 2 < len(votes):
            note('block', 'R6', f'الكلام مش داخل من اليمين ({sum(votes)} من {len(votes)})')
    except Exception as ex:
        note('warn', 'R0', f'قراية الفريمات ماتعملتش: {type(ex).__name__}: {str(ex)[:160]}')
    (folder / f'{i}.final.json').write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding='utf-8')
    return rep


if __name__ == '__main__':
    r = check(sys.argv[1], json.loads(pathlib.Path(sys.argv[2]).read_text(encoding='utf-8')))
    print(r['id'], json.dumps(r.get('frames'), ensure_ascii=False), 'شكوك التفريغ الأول:', len((r.get('speech') or {}).get('doubt') or []))
    for n in r['notes']:
        print(f"   [{n['level']} {n['code']}] {n['msg']}")
    sys.exit(3 if r['redo'] else 0)
