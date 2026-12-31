"""الطبقة السينمائية لـ«الأثر»: كل جملة ليها مشهد متحرك (مرسوم بالكود، مفيش بشر ولا صور محتاجة ترخيص)،
وكتابة ذهبي على حبر بتظهر كلمة كلمة، وحركة كاميرا بطيئة، وغبار ونور. صمت تام تحت الصوت.
الاستخدام: python3 cinema.py episode.json out_dir/   (نفس ملف الحلقة بتاع render.py)
المشاهد: night_desert, dawn_dunes, hourglass, geometric, manuscript, ruins, stars
في السرد: "scenes": ["night_desert", ...] مشهد لكل جملة (اختياري)، و"hl": ["كلمة"] كلمات بالذهبي."""
import hashlib, json, os, re, sys, html, pathlib, subprocess, tempfile, shutil
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import design as D
import bank_voice as BV
from voice import synth, clean, duration
from pron_check import check_audio
from arabic_norm import spoken
from render import chunks, split_hadith, BANK, HIST
import follow as FW
e = html.escape
FPS = 30
CYCLE = ['night_desert', 'hourglass', 'geometric', 'ruins', 'stars', 'dawn_dunes']
SIZES = {'long': (1920, 1080), 'reel': (1080, 1920)}

def sh(*a): subprocess.run(a, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

def wspan(text, hl=()):
    out = []
    for w in text.split():
        bare = re.sub('[ً-ْٰ.,،:؛!?؟«»]', '', w)
        cls = 'w hl' if any(re.sub('[ً-ْٰ]', '', h) == bare for h in hl) else 'w'
        out.append(f'<span class="{cls}">{e(w)}</span>')
    return ' '.join(out)

def chrome(fmt):
    m = D.mark(w=56 if fmt == 'long' else 64)
    if fmt == 'long':
        return (f'<div class="brand fade" data-at="0" style="top:40px;right:48px">{m}<span class="gold" style="font-family:Amiri;font-weight:700;font-size:34px">الأثر</span></div>'
                f'<div class="ai" style="top:52px;left:48px;font-size:22px">{D.AI_LABEL}</div>')
    return (f'<div class="brand fade" data-at="0" style="top:140px;width:100%;justify-content:center">{m}<span class="gold" style="font-family:Amiri;font-weight:700;font-size:44px">الأثر</span></div>'
            f'<div class="ai" style="bottom:300px;width:100%;text-align:center;font-size:26px">{D.AI_LABEL}</div>')

def ov_caption(fmt, text, hl):
    if fmt == 'reel':
        return f'<div class="c" style="padding:0 80px 560px;justify-content:flex-end"><div id="tx" class="big" style="font-size:84px;line-height:1.55">{wspan(text, hl)}</div></div>' + chrome(fmt)
    return f'<div class="c" style="padding:0 220px;justify-content:flex-end;padding-bottom:120px"><div id="tx" class="big" style="font-size:66px;line-height:1.55">{wspan(text, hl)}</div></div>' + chrome(fmt)

def ov_caption_multi(fmt, groups, hl):
    style = ('padding:0 80px 560px;justify-content:flex-end', 84) if fmt == 'reel' else ('padding:0 220px;justify-content:flex-end;padding-bottom:120px', 66)
    # آخر جزء بيفضل ظاهر لآخر المقطع (data-b=999)، بس الكلمات بتظهر جوه وقته الحقيقي (data-r) — قبل كده كانت بتستنى 999 ثانية
    gs = ''.join(f'<div class="capg big" data-a="{a:.3f}" data-b="{(999 if k == len(groups) - 1 else b):.3f}" data-r="{b:.3f}" style="display:none;font-size:{style[1]}px;line-height:1.55">{wspan(x, hl)}</div>' for k, (a, b, x) in enumerate(groups))
    return f'<div class="c" style="{style[0]}">{gs}</div>' + chrome(fmt)

READ_CPS = 13.0  # سرعة ظهور الكلام المكتوب في صمت = سرعة قراية مريحة (كان بيخلص في 55٪ من المشهد والباقي وقفة فاضية)

def silent_timing(chars, words, t0=.4, stagger=.6):
    """توقيت نص مكتوب في صمت: الكتابة تمشي بسرعة القراية، وبعد ما المربع يكمل وقفة قصيرة على حسب الطول (2–3.5 ث).
    ملاحظة محمد 2026-11-30: الوقفة بعد اكتمال مربع الحديث كانت طويلة (الوسط ~9 ث)."""
    t1 = t0 + chars / READ_CPS
    done = t0 + (t1 - t0) * (words - 1) / max(1, words) + stagger  # آخر كلمة ظهرت كاملة (revealWords في engine.js)
    hold = min(3.5, max(2.0, 1.5 + chars / 120))
    return max(6.0, done + hold), {'t0': t0, 't1': t1, 'stagger': stagger}

def ov_hadith(fmt, h, part, text):
    fs = D._hfont(text, fmt) + (8 if fmt == 'reel' else 12)
    lead = f'<span class="w sand">{D.lead(h).strip()}</span> ' if (D.lead(h) and h['text'].startswith(text[:30])) else ''
    pad = '0 70px' if fmt == 'reel' else '0 200px'
    return (f'<div class="c" style="padding:{pad}"><div class="panel" style="padding:50px 56px;border-radius:4px">'
            f'<div class="sand fade" data-at="0.1" style="font-size:30px;margin-bottom:22px">حديث صحيح{(" · " + e(part)) if part else ""}</div>'
            f'<div id="tx" class="hadith" style="font-size:{fs}px">{lead}{wspan(text)}</div>'
            f'<div class="rule fade" data-at="0.6" style="width:70%;margin:30px auto 18px"></div>'
            f'<div class="sand fade" data-at="0.8" style="font-size:30px;line-height:1.7">{e(D.takhrij_line(h))}<br><span class="gold">{e(D.grade_line(h))}</span></div>'
            f'</div></div>' + chrome(fmt))

def ov_center(fmt, inner):
    return f'<div class="c" style="padding:0 100px">{inner}</div>' + chrome(fmt)

class Cine:
    def __init__(self, ep, out):
        self.ep, self.fmt = ep, ep['format']; self.W, self.H = SIZES[self.fmt]
        self.out = pathlib.Path(out); self.out.mkdir(parents=True, exist_ok=True)
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix='athar_cine_'))
        self.bank = {r['id']: r for r in json.load(open(ep.get('bank', BANK)))}
        hist = json.load(open(ep.get('history', HIST)))
        self.hist = {r['id']: r for r in (hist if isinstance(hist, list) else hist.get('items', []))}
        self.clips, self.srt, self.t, self.k = [], [], 0.0, 0
        self.used_h, self.used_r, self.used_a, self.pron = [], [], [], {}
        self.credits = []; self.wavs = []; self.timeline = []; self.reveal = []; self.follow = None
        self.layout, self.screen = [], []

    def clip(self, scene, dur, overlay, audio=None, caption=None, adelay=150, **kw):
        dur = round(dur * FPS) / FPS  # المدة على شبكة الفريمات علشان الصوت والصورة مايفلتوش
        i = len(self.clips); cfg = {'W': self.W, 'H': self.H, 'dur': round(dur, 3), 'scene': scene, 'seed': 101 + i,
                                    'overlay': overlay, 'fps': FPS, **kw}
        cj = self.tmp / f'k{i}.json'; cj.write_text(json.dumps(cfg, ensure_ascii=False))
        vid = self.tmp / f'v{i}.mp4'; sh('node', str(HERE / 'cinema' / 'rec.js'), str(cj), str(vid))
        lay = pathlib.Path(f'{vid}.layout.json')  # المكتوب ومكانه (ci/final_check.py)
        if lay.exists():
            y = json.loads(lay.read_text()); self.layout += y['bad']; self.screen += [{'at': round(self.t, 2), 'text': x} for x in y['text']]
        # الصوت بيتبني كـ WAV بالعيّنة (من غير AAC بين المقاطع = مفيش تقطيع ولا فراغات عند القص)
        wav = self.tmp / f'c{i:04d}.wav'
        a = ['-i', audio] if audio else ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=mono']
        sh('ffmpeg', '-y', *a, '-af', (f'adelay={adelay}:all=1,' if adelay else '') + f'aresample=48000,apad,atrim=0:{dur:.4f}',
           '-ac', '1', '-ar', '48000', '-c:a', 'pcm_s16le', str(wav))
        out = vid; self.wavs.append(str(wav))
        self.clips.append(str(out))
        if caption: self.srt.append((self.t, self.t + dur, caption))
        self.t += dur

    def scene_kw(self, sc):
        """مشهد بالاسم، أو {"scene":"photo"|"map","img":"slug",...}. الصورة لازم تكون review=ok في images.csv."""
        if isinstance(sc, str): return sc, {}
        kw = dict(sc); name = kw.pop('scene'); slug = kw.pop('img', None)
        if slug:
            import csv
            rows = [r for r in csv.reader(open('/mnt/project-files/rules/licenses/images.csv')) if r and f'file={slug}.' in r[-1]]
            if not rows or 'review=ok' not in rows[-1][-1]:
                raise SystemExit(f'الصورة {slug} مش متسجلة أو لسه ماتراجعتش (review=ok) في images.csv — الحلقة تتوقف')
            kw['img'] = f'/mnt/project-files/media/licensed/{slug}.jpg'; self.credits.append(rows[-1])
        return name, kw

    def narration(self, s):
        """الفقرة كلها بتتولد نَفَس واحد (إلقاء طبيعي)، وبعدين بتتقسم على المشاهد عند وقفات آخر الجمل."""
        f = self.fmt; text = s['text']
        wav, d, rep = self.tts_checked(text); self.pron[f'narration_{len(self.clips)}'] = {'text': text, **rep}
        if not rep['pass']: print('⚠️ نطق السرد فيه فرق:', text[:40], rep.get('letter_diffs') or rep.get('diac_diffs'))
        wav, d = self.tighten(wav, d)
        sents = [x.strip() for x in re.split(r'(?<=[.!?؟…])\s+', text) if x.strip()]
        # وقفات آخر الجمل من الصوت نفسه
        r = subprocess.run(['ffmpeg', '-i', wav, '-af', 'silencedetect=noise=-38dB:d=0.18', '-f', 'null', '-'], capture_output=True, text=True).stderr
        sil = [(float(a), float(b)) for a, b in zip(re.findall(r'silence_start: ([\d.]+)', r), re.findall(r'silence_end: ([\d.]+)', r)) if float(a) > 0.2 and float(b) < d - 0.2]
        # 2026-11-27: الوقفة الأقرب لمكان آخر الجملة المتوقع (بنسبة الحروف)، مش الأطول — علشان وقفة الفاصلة ماتتاخدش مكان آخر الجملة
        tot_c = sum(len(x) for x in sents); exp, acc = [], 0
        for x in sents[:-1]: acc += len(x); exp.append(d * acc / tot_c)
        cuts, pool = [], list(sil)
        for t in exp:
            if not pool: break
            best = min(pool, key=lambda x: abs((x[0] + x[1]) / 2 - t) - 0.15 * (x[1] - x[0])); pool.remove(best); cuts.append(best)
        cuts = sorted(cuts)
        bounds = [0.0] + [(a + b) / 2 for a, b in cuts] + [d]
        if len(bounds) != len(sents) + 1:  # احتياطي: تقسيم بنسبة الحروف
            tot = sum(len(x) for x in sents); acc = 0; bounds = [0.0]
            for x in sents: acc += len(x); bounds.append(d * acc / tot)
        bounds = [round(x * FPS) / FPS for x in bounds]
        wav = self.clean(wav)  # بعد الفحص وحساب الوقفات؛ المدة ما بتتغيرش
        scenes = s.get('scenes') or []
        for i, sent in enumerate(sents):  # مشهد واحد متصل لكل جملة، والترجمة بتتغير جواه
            a, b = bounds[i], bounds[i + 1]; last = i == len(sents) - 1
            sub = chunks(sent, 11 if f == 'long' else 7); tot = sum(len(x) for x in sub); acc = 0.0; groups = []
            for x in sub:
                e2 = acc + (b - a) * len(x) / tot; groups.append((acc, e2, x)); acc = e2
            piece = str(self.tmp / f'ns{len(self.clips)}.wav')
            sh('ffmpeg', '-y', '-i', wav, '-ss', f'{a:.4f}', '-t', f'{b - a:.4f}', piece)
            sc = scenes[i] if i < len(scenes) else self.next_scene(); name, kw = self.scene_kw(sc)
            for ga, gb, x in groups: self.srt.append((self.t + ga, self.t + min(gb, b - a), x))
            opening = self.opening() if i == 0 else ''
            self.clip(name, (b - a) + (0.35 if last else 0), opening + ov_caption_multi(f, groups, s.get('hl', ())), piece, None,
                      fin=0 if opening else .2 if i == 0 else .15, fout=.25 if last else .15, adelay=0, **kw)

    def clean(self, wav):
        """تنقية صوت الراوي (voice.clean) بعد فحص النطق. ماتتنادهاش على تلاوة."""
        self.nc = getattr(self, 'nc', 0) + 1
        return clean(wav, str(self.tmp / f'clean{self.nc}.wav'))

    def tighten(self, wav, d):
        """بيتغيّر في مونتاج v3 (v2/production/cinema_v2.py): تقصير الوقفات. هنا الصوت زي ما هو."""
        return wav, d

    def opening(self):
        """بيتغيّر في مونتاج v3: أول فريم في الريل. هنا مفيش."""
        return ''

    def tts_checked(self, text, tries=3):
        """Piper بيطلع نطق مختلف شوية كل مرة، فبنجرب لحد 3 مرات وناخد أول نسخة تعدّي الفحص."""
        # إعادة رندر بعد فحص الريل النهائي: الفقرات السليمة بترجع بنفس صوتها، والفقرة اللي فيها غلط بس بتتولد تاني كاملة (نَفَس واحد، مش متقطع)
        keep = os.environ.get('ATHAR_VOICE_KEEP'); key = pathlib.Path(keep) / hashlib.sha1(text.encode()).hexdigest() if keep else None
        if key and key.with_suffix('.json').exists():
            wav = str(self.tmp / f'keep_{key.name}.wav'); shutil.copy(key.with_suffix('.wav'), wav)
            return wav, duration(wav), json.loads(key.with_suffix('.json').read_text())
        for k in range(tries):
            wav, d = self.tts(text); rep = check_audio(wav, text); rep['attempts'] = k + 1
            if rep['pass']: break
        if key:
            key.parent.mkdir(parents=True, exist_ok=True); shutil.copy(wav, key.with_suffix('.wav')); key.with_suffix('.json').write_text(json.dumps(rep, ensure_ascii=False))
        return wav, d, rep

    def sub_split(self, text, dur, lead=0.0):
        """ترجمة الحديث على أجزاء قصيرة (2–4 ثواني) بنسبة الحروف، بدل سطر واحد طول المقطع."""
        sub = chunks(text, 11 if self.fmt == 'long' else 7); tot = sum(len(x) for x in sub) or 1; acc = lead
        span = max(0.5, dur - lead - 0.3)
        for x in sub:
            e2 = acc + span * len(x) / tot; self.srt.append((self.t + acc, self.t + e2, x)); acc = e2

    def next_scene(self):
        s = CYCLE[self.k % len(CYCLE)]; self.k += 1; return s

    def tts(self, text):
        wav = str(self.tmp / f'a{len(self.clips)}_{abs(hash(text)) % 10**6}.wav'); synth(text, wav); return wav, duration(wav)

    def seg(self, s):
        typ, f = s['type'], self.fmt
        if typ == 'bismillah':
            # الريل: البسملة 1.2 ث بدل 2.3 والعنوان 1.5 بدل 3.8 علشان أول كلمة تبقى قبل الثانية 3 (تشخيص 2026-12-03:
            # أول كلمة كانت عند 6.2 ث، وإنستجرام بيحكم على الريل من أول 3 ثواني). البسملة لسه مكتوبة في الأول (بند الافتتاحية).
            self.clip('stars', 3.2 if f == 'long' else 1.2, ov_center(f, '<div id="tx" class="big hl" style="font-size:104px"><span class="w">بِسْمِ</span> <span class="w">اللَّهِ</span> <span class="w">الرَّحْمَٰنِ</span> <span class="w">الرَّحِيمِ</span></div>'), t0=.2 if f == 'long' else .05, t1=1.4 if f == 'long' else .5)
        elif typ == 'title':
            inner = (f'<div class="tag fade" data-at=".2" style="font-size:32px;margin-bottom:34px">{e(self.ep.get("series",""))}'
                     f'{(" · " + e(self.ep["ep_label"])) if self.ep.get("ep_label") else ""}</div>'
                     f'<div id="tx" class="big" style="font-size:{120 if f=="long" else 112}px;line-height:1.3">{wspan(s.get("title") or self.ep["title"], s.get("hl", ()))}</div>')
            self.clip(s.get('scene', 'geometric'), 3.8 if f == 'long' else 1.5, ov_center(f, inner), **({'t0': .4, 't1': 1.8} if f == 'long' else {'t0': .05, 't1': .6}))
        elif typ == 'narration':
            self.narration(s)
        elif typ == 'hadith':
            h = self.bank[s['id']]
            if (h.get('verified_by_2') or {}).get('result') != 'مطابق':
                raise SystemExit(f'{s["id"]}: المراجعة التانية مش «مطابق» — الحلقة تتوقف')
            self.used_h.append(h); txt = D.lead(h) + h['text']
            c = BV.cached(h)  # الصوت المفحوص مسبقاً من tools/bank_voice.py
            if c and c[1]['decision'] == 'audio': wav, rep = c; d = duration(wav)
            elif c: wav, d, rep = None, 0, c[1]
            else: wav, d, rep = self.tts_checked(txt)
            self.pron[s['id']] = rep
            if rep['decision'] == 'audio': wav = self.clean(wav)
            parts = split_hadith(h['text'], 300 if f == 'reel' else 420); tot = sum(len(p) for p in parts); t0 = 0.0
            for k, p in enumerate(parts):
                lab = f'{k+1}/{len(parts)}' if len(parts) > 1 else ''
                if rep['decision'] == 'audio':
                    seg_d = d * len(p) / tot; piece = str(self.tmp / f'hs{len(self.clips)}.wav')
                    sh('ffmpeg', '-y', '-i', wav, '-ss', f'{t0:.3f}', '-t', f'{seg_d:.3f}', piece); t0 += seg_d
                    self.sub_split(spoken((D.lead(h) if k == 0 else '') + p), seg_d + 1.4, 0.15)
                    self.clip('manuscript', seg_d + 1.4, ov_hadith(f, h, lab, p), piece, None, t0=.3, t1=seg_d * .95, stagger=.4, fin=.2, fout=.15)
                else:  # مكتوب في صمت (قرار محمد 2026-11-26)
                    n = len(p.split()) + (1 if D.lead(h) and h['text'].startswith(p[:30]) else 0)
                    rd, tm = silent_timing(len(p), n)
                    self.reveal.append({'at': round(self.t, 2), 'dur': round(rd, 2), 'hold': round(rd - (tm['t0'] + (tm['t1'] - tm['t0']) * (n - 1) / max(1, n) + tm['stagger']), 2)})
                    self.sub_split(spoken((D.lead(h) if k == 0 else '') + p), rd, 0.4)
                    self.clip('manuscript', rd, ov_hadith(f, h, lab, p), None, None, **tm)
        elif typ == 'history':
            r = self.hist[s['id']]; self.used_r.append(r)
            # نفس قاعدة الأحاديث (2026-11-26): لو فحص النطق فشل، الرواية تتعرض مكتوبة في صمت
            wav, d, rep = self.tts_checked('رِوَايَةٌ تَارِيخِيَّةٌ. ' + r['text']); self.pron[s['id']] = rep
            tm = {}
            if rep.get('decision') != 'audio':  # مكتوب في صمت: نفس توقيت الحديث المكتوب (الوقفة بعد الكتابة قصيرة)
                rd, tm = silent_timing(len(r['text']), len(r['text'].split())); wav, d = None, rd - 1.2
                n = len(r['text'].split())
                self.reveal.append({'at': round(self.t, 2), 'dur': round(rd, 2), 'hold': round(rd - (tm['t0'] + (tm['t1'] - tm['t0']) * (n - 1) / max(1, n) + tm['stagger']), 2)})
            if wav: wav = self.clean(wav)
            inner = (f'<div class="panel" style="padding:44px 50px"><div class="tag" style="font-size:30px;margin-bottom:24px">رواية تاريخية — مش حديث</div>'
                     f'<div id="tx" class="hadith" style="font-size:{D._hfont(r["text"], "reel" if f=="reel" else "long")}px">{wspan(r["text"])}</div>'
                     f'<div class="sand" style="font-size:28px;margin-top:22px">{e(r["book"])} · ج{e(str(r["juz"]))} ص{e(str(r["page"]))}</div></div>')
            self.clip('ruins', d + 1.2, ov_center(f, inner), wav, 'رواية تاريخية — مش حديث: ' + r['text'], **(tm or {'t1': d * .9}))
        elif typ == 'ayah':
            a = s; self.used_a.append(a)
            if not a.get('audio') or not os.path.exists(a['audio']):
                raise SystemExit('آية من غير ملف تلاوة مرخّص — ممنوع تلاوة مولّدة (بند 3)')
            d = duration(a['audio'])
            inner = (f'<div id="tx" class="hadith hl" style="font-size:66px">﴿{wspan(a["text"])}﴾</div>'
                     f'<div class="sand fade" data-at="1" style="font-size:30px;margin-top:26px">سورة {e(a["surah_name"])} · الآية {e(str(a["ayah"]))} · التلاوة: {e(a["reciter"])}</div>')
            self.clip('geometric', d + 1.2, ov_center(f, inner), a['audio'], a['text'], t1=d * .9)
        elif typ == 'closing':
            wav, d = self.tts('وَاللَّهُ أَعْلَمُ.')
            src = [D.takhrij_line(h) for h in self.used_h][:4]
            if f == 'reel':
                return self.closing_follow(wav, d, src, n_src=4, rule_at=1.0, src_at=1.3, desc_at=1.8)
            inner = ('<div id="tx" class="big hl" style="font-size:110px"><span class="w">وَاللَّهُ</span> <span class="w">أَعْلَمُ</span></div>'
                     '<div class="rule fade" data-at="1" style="width:420px;margin:30px 0"></div>'
                     f'<div class="sand fade" data-at="1.3" style="font-size:30px;line-height:1.8">{"<br>".join(e(x) for x in src)}</div>'
                     '<div class="fade" data-at="1.8" style="font-size:30px;margin-top:22px;color:#efe6d2">التخريج الكامل في الوصف</div>')
            self.clip('dawn_dunes', max(5.0, d + 3.5) if self.fmt == 'long' else max(4.0, d + 2.2), ov_center(f, inner), self.clean(wav), 'وَاللَّهُ أَعْلَمُ', t0=.2, t1=1.0)
        else:
            raise SystemExit(f'نوع مقطع مش معروف: {typ}')

    def closing_follow(self, wav, d, src, n_src=4, rule_at=1.0, src_at=1.3, desc_at=1.8, tail=1.3, font=110, silent=None):
        """ختام الريل (🔒 قرار محمد 2026-12-18، ARCHITECTURE 5.4): «والله أعلم» + المصدر زي ما هما، وبعدهم على طول
        دعوة متابعة هادية بصوت كريم ومكتوبة على نفس الشاشة. صمت تام تحت الصوت (مفيش أي موسيقى).
        لو فحص النطق فشل 3 مرات، الدعوة بتتعرض مكتوبة بس (نفس قاعدة الأحاديث)."""
        f = self.fmt; said, shown = FW.cta(self.ep); gap = 0.35
        fwav, fd, rep = self.tts_checked(said)
        at = 0.15 + d + gap  # الدعوة بتبدأ بعد «والله أعلم» بوقفة قصيرة
        if rep['pass']:
            self.pron['narration_follow'] = {'text': said, **rep}  # بيتفحص في مراجع الجودة زي أي سرد (V1)
            both = str(self.tmp / 'closing_follow.wav')
            sh('ffmpeg', '-y', '-i', wav, '-i', fwav, '-filter_complex',
               f'[0:a]aresample=48000,apad=pad_dur={gap}[a0];[1:a]aresample=48000[a1];[a0][a1]concat=n=2:v=0:a=1', '-ac', '1', both)
            audio, dur = both, at + fd + tail
        else:
            self.pron['follow_silent'] = {'text': said, **rep}
            audio, dur = wav, at + 2.6
            if silent:  # (ميعاد ظهور الدعوة، الذيل): الدعوة المكتوبة بتظهر مع «والله أعلم» بدل ذيل صامت بعدها
                at, dur = silent[0], 0.15 + d + silent[1]
        inner = (f'<div id="tx" class="big hl" style="font-size:{font}px"><span class="w">وَاللَّهُ</span> <span class="w">أَعْلَمُ</span></div>'
                 f'<div class="rule fade" data-at="{rule_at}" style="width:420px;margin:26px 0"></div>'
                 f'<div class="sand fade" data-at="{src_at}" style="font-size:30px;line-height:1.8">{"<br>".join(e(x) for x in src[:n_src])}</div>'
                 f'<div class="fade" data-at="{desc_at}" style="font-size:28px;margin-top:16px;color:#efe6d2">التخريج الكامل في الوصف</div>'
                 f'<div class="tag fade" data-at="{at:.2f}" style="font-size:44px;margin-top:46px;padding:10px 30px;line-height:1.6">{e(shown)}</div>')
        t = self.t
        cut = 0.15 + d if at < d else at  # سطرين الترجمة مايدخلوش في بعض
        self.srt.append((t + 0.15, t + min(cut, 0.15 + d + 0.3), 'وَاللَّهُ أَعْلَمُ'))
        self.srt.append((t + cut, t + dur - 0.05 if silent else t + dur - 0.15, shown))
        self.clip('dawn_dunes', dur, ov_center(f, inner), self.clean(audio), None, t0=.05, t1=.5)
        self.follow = {'text': shown, 'voiced': bool(rep['pass']), 'at': round(t + at, 2)}

    def build(self):
        for s in self.ep['segments']:  # الخط الزمني لكل مقطع (لمراجع الجودة ci/qa.py)
            t0 = self.t; self.reveal = []; self.layout, self.screen = [], []; self.seg(s)
            self.timeline.append({'type': s['type'], 'id': s.get('id'), 'start': round(t0, 2), 'end': round(self.t, 2),
                                  'voiced': (self.pron.get(s.get('id')) or {}).get('decision') == 'audio' if s['type'] in ('hadith', 'history') else None,
                                  'silent_text': self.reveal or None, 'layout': self.layout, 'screen': self.screen})
        lst = self.tmp / 'list.txt'; lst.write_text(''.join(f"file '{c}'\n" for c in self.clips))
        name = self.ep['id']; mp4 = self.out / f'{name}.mp4'
        vcat = self.tmp / 'v.mp4'; acat = self.tmp / 'a.wav'; al = self.tmp / 'al.txt'
        al.write_text(''.join(f"file '{w}'\n" for w in self.wavs))
        sh('ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', str(vcat))
        sh('ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', str(al), '-c', 'copy', str(acat))
        sh('ffmpeg', '-y', '-i', str(vcat), '-i', str(acat), '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k',
           '-shortest', '-movflags', '+faststart', str(mp4))
        def ts(x): return f'{int(x//3600):02d}:{int(x%3600//60):02d}:{int(x%60):02d},{int(x*1000%1000):03d}'
        (self.out / f'{name}.srt').write_text('\n'.join(f'{i+1}\n{ts(a)} --> {ts(b)}\n{c}\n' for i, (a, b, c) in enumerate(self.srt)))
        (self.out / f'{name}.pron.json').write_text(json.dumps(self.pron, ensure_ascii=False, indent=1))
        (self.out / f'{name}.timeline.json').write_text(json.dumps({'tool': 'cinema-2026-12-18', 'segments': self.timeline, 'follow': self.follow}, ensure_ascii=False, indent=1))
        total = duration(str(mp4)); lim = {'long': (480, 900), 'reel': (45, 75)}[self.fmt]
        print(f'{mp4} {total:.1f}s' + ('' if lim[0] <= total <= lim[1] else f' ⚠️ برّه المدة المطلوبة {lim}'))
        if self.credits:  # نسب الصور (CC BY لازم) — بيتحط في الوصف
            seen = []; [seen.append(r) for r in self.credits if r not in seen]
            (self.out / f'{name}.credits.txt').write_text('صور: ' + ' · '.join(f'{r[1] or "Wikimedia Commons"} ({r[-1].split(";")[0].replace("license=","")}) {r[0]}' for r in seen))
        from takhrij_pdf import make_pdf
        make_pdf(self.ep, self.used_h, self.used_r, self.used_a, self.out)
        shutil.rmtree(self.tmp, ignore_errors=True)
        return mp4, total

if __name__ == '__main__':
    Cine(json.load(open(sys.argv[1])), sys.argv[2]).build()
