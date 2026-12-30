#!/usr/bin/env python3
"""مراجع الجودة الدائم لـ«الأثر» (طلب محمد 2026-11-30: «مراقب ومراجع على المحتوى يراقب النص والسكربت والأداء الصوتي والمونتاج كل شيء»).
المرحلة دي بتشتغل بعد الرندر وقبل النشر، وفوق المراجعات التلاتة (ci/reviews.py) ومراجعة الجودة من 10 (plan.json).
أي ملاحظة «block» = المحتوى ده مايتنشرش (publish.py بيعدّيه وبينزّل اللي بعده في الدور / الاحتياطي). «warn» = بتتسجل وتتبعت في التقرير.

الاستخدام:
    python3 ci/qa.py <فولدر فيه الـ json + mp4/srt/pron.json/cover> [--out qa.json] [--text]
      --text  = النص بس (قبل الرندر، للكاتب): السكربت، والتشكيل، والهوك، والكابشن.
الخروج: 0 دايماً في وضع الرندر (الحكم لكل حلقة في qa.json)، و1 في --text لو فيه block.

الفحوصات (كل رقم بيتحسب من الملف نفسه):
  النص:    التشكيل في السرد، أرقام بالأرقام، تهويل/رعب في الهوك، طول الهوك، نداء «احفظه/انشره»، «رواه مسلم» بعد سؤال،
           كلام الكاتب لازق في نقل العالم، طول العنوان على الكافر.
  الصوت:   فحص النطق (pron.json) للسرد كمان مش الحديث بس، وسرعة الإلقاء (حرف/ثانية).
  المونتاج: المدة، المقاس، وجود الصوت، علو الصوت (LUFS) والذروة، أول كلمة بتتقال إمتى، الفراغات الميتة (صمت مش جوه حديث مكتوب)،
           الذيل الصامت في الآخر، الكادر الواقف، الشاشة السودا، نسبة الصمت.
  الترجمة: موجودة، مفيش سطر بيلمع أقل من 0.7 ثانية، سرعة القراية.
  الكافر والكابشن: المقاس، الإضاءة، الحجم، إفصاح الذكاء الاصطناعي، التخريج، تاريخ التحقق، اللينك، حد الحروف، دعوة المتابعة.
  الريل النهائي (2026-12-31): نتيجة ci/final_check.py: جملة ناقصة (R1)، رقم مختلف (R2)، نص الحديث مش زي البنك (R3)،
           نص متغطي أو برّه الكادر (R4)، مش مقري في الفريمات (R5)، مش داخل من اليمين (R6)، والأداة ماشتغلتش (R0، تحذير بس).
  دعوة المتابعة (2026-12-18): في آخر كل ريل بعد «والله أعلم» (F1) وفي الكابشن (C5).
"""
import argparse, json, pathlib, re, statistics, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'rules'))
sys.path.insert(0, str(ROOT / 'ci'))
import check_script as CS  # noqa: E402
sys.path.insert(0, str(ROOT / 'production' / 'tools'))
import follow as FW  # noqa: E402  دعوة المتابعة (🔒 2026-12-18)

HARAKAT = re.compile('[\u064B-\u0652\u0670]')
LETTER = re.compile('[\u0621-\u064A]')
# الحروف اللي مش لازم عليها حركة عشان كريم ينطق صح (حروف المد والتاء المربوطة في الوقف وأل الشمسية)
NO_MARK = set('اىآٱوي')  # و/ي ممكن تبقى حرف مد؛ بنقيسها بالتساهل
HYPE_BLOCK = [r'لن تصدق', r'صادم', r'مرعب', r'رعب', r'كارث[ةي]', r'فضيحة', r'قبل فوات الأوان', r'لا يعرفه أحد', r'سيصدمك']
HYPE_WARN = [r'\bسر\b', r'أسرار', r'أعظم', r'أخطر', r'خطير', r'الحقيقة المخفية', r'لم يخبرك', r'انتبه', r'آخر الزمان']
SCHOLARS = r'(النووي|ابن حجر|الحافظ|القرطبي|ابن كثير|الطبري|السعدي|العلماء|الشراح|قال أهل العلم)'
REFLECT = r'(فاجعل|فلنجعل|بيدك|علينا|لنا|نحن|فلنستعد|فاستعد|احفظه|أرسله|انشره|فهل|فماذا)'
BRIDGE = r'(والعبرة|والدرس|وما يعنينا|والمطلوب منا|وأما نحن|فما الذي علينا|والذي بيدك|أما نحن)'
LIM = {'long': (480, 900), 'reel': (45, 75)}
SIZE = {'long': (1920, 1080), 'reel': (1080, 1920)}


def N(s):
    return CS.norm(s or '')


def add(out, level, code, msg):
    out.append({'level': level, 'code': code, 'msg': msg})


def load_bank():
    b = json.load(open(ROOT / 'bank' / 'hadith.json', encoding='utf-8'))
    h = json.load(open(ROOT / 'bank' / 'history.json', encoding='utf-8'))
    h = h if isinstance(h, list) else h.get('items', [])
    return {r['id']: r for r in b}, {r['id']: r for r in h}


def lead(h):
    try:
        sys.path.insert(0, str(ROOT / 'production' / 'tools')); sys.path.insert(0, str(ROOT / 'identity' / 'brand'))
        import design
        return design.lead(h) or ''
    except Exception:
        return ''


# ======================= النص =======================
def tashkeel_cov(text):
    """نسبة الحروف اللي عليها حركة (من غير حروف المد والـ«ال» وآخر حرف في الكلمة اللي بيتوقف عليه)."""
    tot = hit = 0
    for w in re.findall(r'[\u0621-\u0652\u0670]+', text):
        chars = list(w)
        for i, c in enumerate(chars):
            if not LETTER.match(c) or c in NO_MARK:
                continue
            nxt = chars[i + 1] if i + 1 < len(chars) else ''
            if c == 'ل' and i == 1 and chars[0] == 'ا':
                continue  # لام «ال»
            last_letter = not any(LETTER.match(x) for x in chars[i + 1:])
            if last_letter and not HARAKAT.match(nxt):
                continue  # الوقف على آخر الكلمة مسموح
            tot += 1; hit += bool(HARAKAT.match(nxt))
    return hit / tot if tot else 1.0


def narrations(ep):
    if ep.get('format') in ('carousel', 'question'):
        return [ep.get(k, '') for k in ('hook', 'lesson', 'reflect', 'question', 'answer') if ep.get(k)]
    return [s.get('text', '') for s in ep.get('segments', []) if s.get('type') == 'narration']


def text_checks(ep, out):
    fmt = ep.get('format')
    nar = narrations(ep)
    allt = ' '.join(nar)
    voiced = fmt in ('reel', 'long')
    if voiced:
        for i, t in enumerate(nar):
            cov = tashkeel_cov(t)
            if cov < 0.80:
                add(out, 'block', 'T1', f'السرد {i+1} تشكيله {cov:.0%} بس — كريم هيقرا غلط (الحد 80٪)')
            elif cov < 0.92:
                add(out, 'warn', 'T1', f'السرد {i+1} تشكيله {cov:.0%} (المستهدف 92٪+)')
    if re.search(r'[0-9\u0660-\u0669]', allt):
        add(out, 'block', 'T2', 'رقم مكتوب بالأرقام في السرد — لازم بالحروف')
    hook = nar[0] if nar else ''
    head = ' '.join([ep.get('title', ''), hook, ep.get('hook', ''), ep.get('yt_title', ''), ep.get('cover_text', '')])
    for rx in HYPE_BLOCK:
        m = re.search(rx, N(head))
        if m:
            add(out, 'block', 'T3', f'تهويل/رعب في العنوان أو الهوك: «{m.group(0)}» (رهبة هادية من غير رعب)')
    for rx in HYPE_WARN:
        m = re.search(rx, N(head))
        if m:
            add(out, 'warn', 'T3', f'كلمة تشويق محتاجة تتأكد إنها صادقة: «{m.group(0)}»')
    if voiced and hook:
        first = re.split(r'(?<=[.!?؟…])\s+', hook.strip())[0]
        nw = len(first.split())
        if nw > (22 if fmt == 'reel' else 35):
            add(out, 'warn', 'T4', f'أول جملة في الهوك {nw} كلمة — طويلة، المشاهد بيقرر في أول 3 ثواني')
    if fmt == 'reel' and ep.get('engine') != 'v3' and not re.search(r'احفظ|انشر|أرسل|ارسل|شارك', N(nar[-1] if nar else '')):
        add(out, 'warn', 'T5', 'آخر سرد مافيهوش «احفظه/انشره» — الحفظ والمشاركة هما مقياس النجاح الأول')
    if re.search(r'[؟?]\s*(رواه|أخرجه|اخرجه)', allt):
        add(out, 'warn', 'T6', '«رواه …» بعد سؤال على طول بيبان غريب — الأحسن «وَالْحَدِيثُ فِي صَحِيحِ …»')
    for t in nar:
        nt = N(t)
        m = re.search(r'قال\s+' + SCHOLARS, nt)
        if m and re.search(REFLECT, nt[m.end():]) and not re.search(BRIDGE, nt[m.end():]):
            add(out, 'warn', 'T7', f'كلام الكاتب جاي ورا «قال {m.group(1)}» من غير فاصل — ممكن يتفهم إنه كلام العالم')
            break
    title = ep.get('title', '')
    if voiced and len(N(title)) > 28:
        add(out, 'warn', 'T8', f'العنوان {len(N(title))} حرف — طويل على الكافر (≤ 28)')


def caption_checks(ep, out, folder):
    try:
        from caption import caption
        capf = folder / f"{ep['id']}-caption.txt"
        cap = capf.read_text(encoding='utf-8') if capf.exists() else caption(ep)
    except Exception as ex:
        add(out, 'block', 'C0', f'الكابشن مااتعملش: {ex}'); return
    if 'بمساعدة الذكاء الاصطناعي' not in cap:
        add(out, 'block', 'C1', 'الكابشن من غير إفصاح الذكاء الاصطناعي (بند 3)')
    has_h = ep.get('format') == 'carousel' or any(x.get('type') == 'hadith' for x in ep.get('segments', []))
    if has_h:
        for rx, why in ((r'(صحيح|سنن|مسند)[^\n]*رقم\s*\d+', 'التخريج (الكتاب + الرقم)'), (r'الحكم', 'الحكم'),
                        (r'https?://', 'رابط المصدر'), (r'تاريخ التحقق', 'تاريخ التحقق')):
            if not re.search(rx, cap):
                add(out, 'block', 'C2', f'الكابشن ناقصه {why} (بند 1.3)')
    if ep.get('format') in ('reel', 'long', 'carousel') and not FW.caption_has(FW.ensure_caption(cap, ep)):
        add(out, 'warn', 'C5', 'الكابشن من غير دعوة متابعة (5.4)')
    if len(cap) > 2200:
        add(out, 'block', 'C3', f'الكابشن {len(cap)} حرف — حد إنستجرام 2200')
    yt_title = (ep.get('yt_title') or ep.get('title', '')) + (f' ({FW.part_label(ep)})' if FW.part_label(ep) else '') + (' #Shorts' if ep.get('format') == 'reel' else f" | {ep.get('series','')} {ep.get('ep_label','')}")
    if ep.get('format') in ('reel', 'long') and len(yt_title) > 100:
        add(out, 'block', 'C4', f'عنوان يوتيوب {len(yt_title)} حرف — الحد 100')


# ======================= الصوت =======================
HALLU = re.compile(r'اشتركو|القناه|ترجمه|نانسي|موسيقى')


def voice_checks(ep, out, folder, srt):
    pj = folder / f"{ep['id']}.pron.json"
    if not pj.exists():
        add(out, 'block', 'V0', 'pron.json مش موجود — مفيش دليل إن النطق اتفحص'); return {}
    pron = json.loads(pj.read_text(encoding='utf-8'))
    worst = 0.0; n_bad = 0
    for k, v in pron.items():
        if not k.startswith('narration'):
            continue
        if v.get('letters_ok'):
            continue
        ops = [d for d in (v.get('letter_diffs') or []) if not HALLU.search(str(d[-1]))]
        if not ops:
            continue
        n_bad += 1
        letters = max(1, len(LETTER.findall(N(v.get('text', '')))))
        rate = 100 * len(ops) / letters
        worst = max(worst, rate)
        words = ', '.join(f'«{d[1]}»→«{d[2]}»' for d in ops[:3])
        lvl = 'block' if rate > 4.0 else 'warn'
        add(out, lvl, 'V1', f'نطق السرد فيه {len(ops)} فرق ({rate:.1f} لكل 100 حرف): {words}')
    # سرعة الإلقاء: من الترجمة (السرد بس) — كريم الطبيعي ~12 حرف/ثانية
    rates = [len(LETTER.findall(N(t))) / (b - a) for a, b, t in srt.get('narr', []) if b - a > 1.2]
    if rates:
        r = statistics.median(rates); out_rate = r
        if r > 8.5:
            add(out, 'warn', 'V2', f'الإلقاء سريع: {r:.1f} حرف/ثانية (كريم الطبيعي ~6 من غير الحركات)')
        elif r < 4.5:
            add(out, 'warn', 'V2', f'الإلقاء بطيء: {r:.1f} حرف/ثانية (كريم الطبيعي ~6 من غير الحركات)')
    return pron


# ======================= المونتاج =======================
def ts(x):
    h, m, s = x.replace(',', '.').split(':'); return int(h) * 3600 + int(m) * 60 + float(s)


def read_srt(p):
    if not p.exists():
        return []
    out = []
    for blk in re.split(r'\n\s*\n', p.read_text(encoding='utf-8').strip()):
        ln = blk.strip().split('\n')
        if len(ln) >= 3 and '-->' in ln[1]:
            a, b = ln[1].split('-->'); out.append((ts(a.strip()), ts(b.strip()), ' '.join(ln[2:])))
    return out


def _k(t):
    return re.sub(r'[^\u0621-\u064A]', '', N(t).replace('ﷺ', 'صلىاللهعليهوسلم'))


def classify_subs(ep, subs):
    """كل سطر ترجمة: سرد، أو ختام، أو نص (حديث/رواية) — بالترتيب: الترجمة بتمشي مع المقاطع واحد ورا التاني،
    والسرد بيتعرف لما سطوره ورا بعض تكوّن أول نص السرد."""
    segs = [x for x in ep.get('segments', []) if x.get('type') in ('narration', 'hadith', 'history', 'closing')]
    ks = [_k(t) for a, b, t in subs]; kind = ['quote'] * len(subs); i = 0
    for j, sg in enumerate(segs):
        if sg['type'] == 'narration':
            target, acc = _k(sg.get('text', '')), ''
            while i < len(subs) and ks[i] and target.startswith((acc + ks[i])):
                acc += ks[i]; kind[i] = 'narr'; i += 1
        elif sg['type'] == 'closing':
            while i < len(subs) and (ks[i].startswith('واللهاعلم') or FW.is_follow(subs[i][2])):
                kind[i] = 'close'; i += 1
        else:
            nxt = segs[j + 1] if j + 1 < len(segs) else None
            nt = _k(nxt.get('text', '')) if nxt and nxt['type'] == 'narration' else ''
            while i < len(subs):
                k = ks[i]
                if ks[i].startswith('واللهاعلم') or FW.is_follow(subs[i][2]):
                    break
                if nt and k and nt.startswith(k) and (i + 1 >= len(subs) or nt.startswith(k + ks[i + 1]) or len(k) >= len(nt) - 1):
                    break
                kind[i] = 'quote'; i += 1
    return [(a, b, t, kind[n]) for n, (a, b, t) in enumerate(subs)]


def quote_windows(ep, csubs, pron, by_id, hist):
    """فترات الحديث/الرواية بالترتيب (كل تتابع سطور «نص» = مقطع حديث أو رواية)."""
    runs, cur = [], []
    for a, b, t, k in csubs:
        if k == 'quote':
            cur.append((a, b, t))
        elif cur:
            runs.append(cur); cur = []
    if cur:
        runs.append(cur)
    segs = [s for s in ep.get('segments', []) if s.get('type') in ('hadith', 'history')]
    wins = []
    for s, run in zip(segs, runs):
        rec = (by_id if s['type'] == 'hadith' else hist).get(s.get('id')) or {}
        voiced = (pron.get(s['id']) or {}).get('decision') == 'audio'
        chars = len(rec.get('text', ''))
        parts = max(1, -(-chars // (300 if ep['format'] == 'reel' else 420)))
        wins.append({'id': s['id'], 'voiced': voiced, 'a': run[0][0] - 1.0, 'b': run[-1][1] + 0.8, 'chars': chars, 'parts': parts})
    return wins


def ff(path, *a):
    return subprocess.run(['ffmpeg', '-nostats', '-hide_banner', '-i', str(path), *a, '-f', 'null', '-'], capture_output=True, text=True).stderr


def probe(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height,r_frame_rate:format=duration',
                        '-of', 'json', str(path)], capture_output=True, text=True)
    return json.loads(r.stdout or '{}')


def media_checks(ep, out, folder, subs, pron, by_id, hist, metrics):  # noqa: C901
    fmt = ep['format']; mp4 = folder / f"{ep['id']}.mp4"
    if not mp4.exists():
        add(out, 'block', 'M0', 'الفيديو مش موجود'); return
    p = probe(mp4)
    dur = float((p.get('format') or {}).get('duration') or 0); metrics['duration'] = round(dur, 1)
    vs = [s for s in p.get('streams', []) if s['codec_type'] == 'video']; au = [s for s in p.get('streams', []) if s['codec_type'] == 'audio']
    lo, hi = LIM[fmt]
    if not lo <= dur <= hi:
        add(out, 'block', 'M1', f'المدة {dur:.1f} ثانية برّه الحد {lo}–{hi}')
    if not vs or (vs[0]['width'], vs[0]['height']) != SIZE[fmt]:
        add(out, 'block', 'M2', f"المقاس {vs[0]['width'] if vs else '?'}×{vs[0]['height'] if vs else '?'} مش {SIZE[fmt][0]}×{SIZE[fmt][1]}")
    if not au:
        add(out, 'block', 'M3', 'الفيديو من غير صوت'); return
    e = ff(mp4, '-af', 'silencedetect=noise=-40dB:d=1.0,ebur128=peak=true:framelog=quiet',
           '-vf', 'freezedetect=n=0.002:d=6,blackdetect=d=0.4:pix_th=0.05')
    I = re.findall(r'I:\s+(-?[\d.]+) LUFS', e); P = re.findall(r'Peak:\s+(-?[\d.]+|-inf) dBFS', e)
    lufs = float(I[-1]) if I else None; peak = float(P[-1]) if P and P[-1] != '-inf' else None
    metrics.update(lufs=lufs, peak=peak)
    if lufs is not None:
        if lufs < -24:
            add(out, 'block', 'M4', f'الصوت واطي جداً: {lufs} LUFS (المستهدف −14 لـ −16)')
        elif not -18 <= lufs <= -12:
            add(out, 'warn', 'M4', f'علو الصوت {lufs} LUFS (المستهدف −14 لـ −16 للسوشيال)')
    if peak is not None and peak > -0.5:
        add(out, 'warn', 'M5', f'ذروة الصوت {peak} dBFS — خطر تقطيع (الحد −1)')
    sil = [(float(a), float(b)) for a, b in zip(re.findall(r'silence_start: (-?[\d.]+)', e), re.findall(r'silence_end: ([\d.]+)', e))]
    if len(re.findall(r'silence_start', e)) > len(sil):  # صمت لحد آخر الفيديو
        sil.append((float(re.findall(r'silence_start: (-?[\d.]+)', e)[-1]), dur))
    sil = [(max(0.0, a), b) for a, b in sil]
    metrics['silence_total'] = round(sum(b - a for a, b in sil), 1)
    metrics['silence_share'] = round(metrics['silence_total'] / dur, 2) if dur else None
    # أول كلمة
    first_voice = sil[0][1] if sil and sil[0][0] <= 0.05 else 0.0
    metrics['first_word_at'] = round(first_voice, 1)
    if ep.get('engine') == 'v3':  # §16: الهوك من أول فريم. القياس اللي فوق مابيشوفش سكوت أقل من ثانية
        head = ff(mp4, '-t', '3', '-vn', '-af', 'silencedetect=noise=-40dB:d=0.1')
        s0, e0 = re.search(r'silence_start: (-?[\d.]+)', head), re.search(r'silence_end: ([\d.]+)', head)
        metrics['voice_start'] = round(float(e0.group(1)), 2) if s0 and e0 and float(s0.group(1)) <= 0.05 else 0.0
        px = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(mp4), '-frames:v', '1', '-vf', 'scale=270:-1', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
        metrics['first_frame_text'] = round(sum(v > 150 for v in px) / max(1, len(px)), 4)  # نسبة الكلام الفاتح في أول فريم
    if fmt == 'reel' and first_voice > 3.0:
        add(out, 'warn', 'E1', f'أول كلمة بتتقال عند الثانية {first_voice:.1f} — الريل بيتحكم عليه في أول 3 ثواني (البسملة + العنوان صامتين)')
    tl = folder / f"{ep['id']}.timeline.json"
    tline = json.loads(tl.read_text(encoding='utf-8')) if tl.exists() else None
    if fmt == 'reel' and tline and 'follow' in tline:  # الرندر من 2026-12-18 بيكتب المفتاح ده
        # 🔒 2026-12-18: كل ريل بيخلص بدعوة متابعة بعد «والله أعلم» (5.4). الرندر القديم قبل القرار مابيتحاسبش عليها.
        if not tline.get('follow') or not any(FW.is_follow(t) for a, b, t in subs):
            add(out, 'block', 'F1', 'الريل من غير دعوة المتابعة بعد «والله أعلم» (مكتوبة + في الترجمة)')
        elif not tline['follow'].get('voiced'):
            add(out, 'warn', 'F2', 'دعوة المتابعة اتعرضت مكتوبة بس (فحص نطق كريم فشل 3 مرات)')
    if tline:
        wins = [{'id': g.get('id'), 'voiced': bool(g.get('voiced')), 'a': g['start'], 'b': g['end'], 'parts': len(g.get('silent_text') or []) or 1}
                for g in tline.get('segments', []) if g['type'] in ('hadith', 'history')]
    else:
        wins = quote_windows(ep, classify_subs(ep, subs), pron, by_id, hist)
    dead = []
    for a, b in sil:
        if a <= 0.05 or b >= dur - 0.05:
            continue  # البداية والذيل بيتحسبوا لوحدهم
        inside = sum(max(0, min(b, w['b']) - max(a, w['a'])) for w in wins if not w['voiced'])
        rest = (b - a) - inside
        if rest >= 1.5:
            dead.append((a, b, rest))
    metrics['dead_gaps'] = [{'at': round(a, 1), 'len': round(r, 1)} for a, b, r in dead]
    for a, b, r in dead:
        lvl = 'block' if r >= 3.0 else 'warn'
        add(out, lvl, 'E2', f'فراغ ميت {r:.1f} ثانية عند {a:.1f} (صمت مش جوه حديث مكتوب)')
    holds = []
    if tline:  # الرندر الجديد بيكتب الخط الزمني بالظبط (cinema.py)
        for sg in tline.get('segments', []):
            for r in sg.get('silent_text') or []:
                holds.append((sg.get('id'), r['hold'], False))
    else:  # رندر قديم (قبل 2026-11-30): الكتابة كانت بتخلص عند 55٪ من المشهد، والوقفة ≈ 45٪ − 0.6 ث لكل جزء
        for w in wins:
            if not w['voiced']:
                per = (w['b'] - w['a'] - 1.8) / w['parts']
                holds += [(w['id'], 0.45 * per - 0.6, True)] * w['parts']
    for hid, hold, est in holds:
        tag = ' (تقدير من معادلة الرندر القديم)' if est else ''
        if hold > 5.0:
            add(out, 'block', 'E7', f'الحديث المكتوب {hid}: بعد ما الكتابة تخلص الشاشة واقفة {hold:.1f} ثانية{tag} — الحد 5 (المستهدف ≤ 3.5)')
        elif hold > 3.6:
            add(out, 'warn', 'E7', f'الحديث المكتوب {hid}: وقفة بعد الكتابة {hold:.1f} ثانية{tag}')
    metrics['text_holds'] = [round(h, 1) for _, h, _ in holds]
    if sil and sil[-1][1] >= dur - 0.05:
        tail = dur - sil[-1][0]; metrics['silent_tail'] = round(tail, 1)
        if tail > 2.5:
            add(out, 'warn', 'E3', f'آخر {tail:.1f} ثانية صامتة بعد «والله أعلم» — بتقلل إكمال المشاهدة واللوب')
    if metrics['silence_share'] and metrics['silence_share'] > 0.45:
        add(out, 'warn', 'E4', f"{metrics['silence_share']:.0%} من الفيديو صامت (حديث مكتوب + فراغات) — المشاهد ممكن يمشي")
    fr = [(float(a), float(b)) for a, b in zip(re.findall(r'freeze_start: ([\d.]+)', e), re.findall(r'freeze_end: ([\d.]+)', e))]
    for a, b in fr:
        add(out, 'warn', 'E5', f'الكادر واقف {b - a:.1f} ثانية عند {a:.1f}')
    for a, b in zip(re.findall(r'black_start:([\d.]+)', e), re.findall(r'black_end:([\d.]+)', e)):
        a, b = float(a), float(b)
        if 0.5 < a < dur - 1.5:
            add(out, 'block', 'E6', f'شاشة سودا {b - a:.1f} ثانية عند {a:.1f}')


def subtitle_checks(ep, out, subs, metrics):
    if not subs:
        add(out, 'block', 'S0', 'مفيش ترجمة (SRT) — الترجمة إجبارية على كل فيديو'); return
    flash = [(a, t) for a, b, t in subs if b - a < 0.7]
    fast = [(a, t) for a, b, t in subs if b - a >= 0.7 and len(N(t).replace(' ', '')) / (b - a) > 22]
    metrics['subs'] = len(subs)
    if flash:
        add(out, 'warn', 'S1', f'{len(flash)} سطر ترجمة بيلمع أقل من 0.7 ثانية (مثلاً «{flash[0][1]}» عند {flash[0][0]:.1f})')
    if fast:
        add(out, 'warn', 'S2', f'{len(fast)} سطر ترجمة أسرع من القراية (>22 حرف/ثانية)')
    over = sum(1 for i in range(1, len(subs)) if subs[i][0] < subs[i - 1][1] - 0.05)
    if over:
        add(out, 'warn', 'S3', f'{over} سطر ترجمة داخلين في بعض')


def cover_checks(ep, out, folder, metrics):
    from PIL import Image, ImageStat
    fmt = ep['format']
    f = folder / (f"{ep['id']}-cover.jpg" if fmt == 'reel' else f"{ep['id']}-thumb.png")
    if not f.exists():
        add(out, 'block', 'K0', f'الكافر {f.name} مش موجود (🔒 مفيش ريل من غير كافر)'); return
    im = Image.open(f); want = (1080, 1920) if fmt == 'reel' else (1280, 720)
    if im.size != want:
        add(out, 'block', 'K1', f'مقاس الكافر {im.size} مش {want}')
    g = im.convert('L'); st = ImageStat.Stat(g)
    mean, sd = st.mean[0], st.stddev[0]; metrics['cover'] = {'mean': round(mean), 'contrast': round(sd)}
    # تباين الكتابة مع الخلفية (معادلة WCAG)، ونسبة البكسلات فاقعة اللون (الكافر المكسّر الألوان 2026-12-25)
    lin = lambda v: ((v / 255 + .055) / 1.055) ** 2.4 if v > 10 else v / 3294.6
    hist = g.histogram(); tot = sum(hist); acc = 0; q = {}
    for v, n in enumerate(hist):
        acc += n
        for k in (.5, .985):
            if k not in q and acc >= k * tot:
                q[k] = v
    metrics['cover']['text_ratio'] = round((lin(q[.985]) + .05) / (lin(q[.5]) + .05), 1)
    h_, s_, v_ = im.convert('RGB').resize((270, 480), 0).convert('HSV').split()
    loud = sum(1 for s, v in zip(s_.tobytes(), v_.tobytes()) if s > 150 and v > 90) / (270 * 480)
    metrics['cover']['loud'] = round(loud, 3)
    if ep.get('engine') == 'v3' and loud > .03:
        add(out, 'block', 'K5', f'ألوان الكافر مكسّرة ({loud:.0%} من الصورة ألوان فاقعة)')
    if mean < 18 or sd < 18:
        add(out, 'warn', 'K2', f'الكافر غامق أو باهت (إضاءة {mean:.0f}، تباين {sd:.0f}) — مش هيبان في الفيد')
    if fmt == 'long' and f.stat().st_size > 2_000_000:
        add(out, 'warn', 'K3', 'التامبنيل أكبر من 2MB (حد يوتيوب) — بيتحول JPG وقت النشر')


def carousel_checks(ep, out, folder):
    pngs = sorted(folder.glob(f"{ep['id']}-[0-9].png"))
    if ep.get('format') == 'carousel' and len(pngs) != 7:
        add(out, 'block', 'K4', f'الكاروسيل {len(pngs)} شريحة مش 7')


# ======================= التشغيل =======================
def review(ep, folder, by_id, hist, text_only=False):
    out, metrics = [], {}
    text_checks(ep, out)
    caption_checks(ep, out, folder)
    if not text_only and ep.get('format') in ('reel', 'long'):
        srt = read_srt(folder / f"{ep['id']}.srt")
        narr_subs = [(a, b, t) for a, b, t, k in classify_subs(ep, srt) if k == 'narr']
        pron = voice_checks(ep, out, folder, {'narr': narr_subs})
        media_checks(ep, out, folder, srt, pron, by_id, hist, metrics)
        subtitle_checks(ep, out, srt, metrics)
        fin = folder / f"{ep['id']}.final.json"  # فحص الريل النهائي بعد المونتاج (ci/final_check.py، 2026-12-31)
        if fin.exists():
            fr = json.loads(fin.read_text(encoding='utf-8')); out += fr['notes']; metrics['final'] = fr.get('frames')
        elif ep['format'] == 'reel':
            add(out, 'warn', 'R0', 'فحص الريل النهائي ماتعملش (رندر قبل 31/12 أو الفحص وقع)')
        cover_checks(ep, out, folder, metrics)
    elif not text_only:
        carousel_checks(ep, out, folder)
    blocks = [x for x in out if x['level'] == 'block']
    return {'pass': not blocks, 'blocks': len(blocks), 'warns': len(out) - len(blocks), 'notes': out, 'metrics': metrics}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('folder'); ap.add_argument('--out'); ap.add_argument('--text', action='store_true')
    ap.add_argument('--src', nargs='*', default=[], help='فولدرات تانية فيها ملفات الحلقات json (الدفعة والاحتياطي) والميديا في folder')
    a = ap.parse_args(); folder = pathlib.Path(a.folder)
    by_id, hist = load_bank()
    rep = {'version': 1, 'items': {}}
    files = {}
    for d in [folder] + [pathlib.Path(x) for x in a.src]:
        for p in sorted(d.glob('*.json')):
            files.setdefault(p.name, p)
    for p in files.values():
        if p.name in ('review.json', 'plan.json', 'ledger.json') or p.name.startswith(('qa', 'timing')) or p.name.endswith(('.pron.json', '.final.json')):
            continue
        ep = json.loads(p.read_text(encoding='utf-8'))
        if not isinstance(ep, dict) or ep.get('format') not in ('reel', 'long', 'carousel', 'question'):
            continue
        if not a.text and ep['format'] in ('reel', 'long') and not (folder / f"{ep['id']}.mp4").exists():
            continue  # مااترندرش في الحتة دي (lane تانية)
        if not a.text and ep['format'] == 'carousel' and not (folder / f"{ep['id']}-1.png").exists():
            continue  # الكاروسيل مااترندرش هنا (lane الطويل، أو إعادة رندر بتسيب المنشور)
        if ep.get('id') in rep['items']:
            continue
        rep['items'][ep['id']] = review(ep, folder, by_id, hist, a.text)
    rep['pass'] = all(v['pass'] for v in rep['items'].values())
    if a.out:
        pathlib.Path(a.out).write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding='utf-8')
    for k, v in rep['items'].items():
        print(('✅' if v['pass'] else '⛔'), k, json.dumps(v['metrics'], ensure_ascii=False) if v['metrics'] else '')
        for n in v['notes']:
            print(f"   [{n['level']} {n['code']}] {n['msg']}")
    sys.exit(1 if (a.text and not rep['pass']) else 0)


if __name__ == '__main__':
    main()
