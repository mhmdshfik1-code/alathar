"""ماكينة إنتاج «الأثر»: ملف حلقة (JSON) ← فيديو 16:9 أو ريل 9:16 + تامبنيل + PDF التخريجات + كاروسيل.
صمت تام تحت الصوت. مفيش موسيقى ولا مؤثرات غير fade بسيط. الترجمة المكتوبة محروقة في الفيديو + ملف SRT.

الاستخدام:
  python3 render.py episode.json out_dir/            ← فيديو (long أو reel حسب format) + PDF + تامبنيل
  python3 render.py --carousel carousel.json out_dir/ ← 7 شرايح 1080×1350
ملف الحلقة: شوف templates/episode_example.json.
أي حديث لازم id من البنك. النص بييجي من البنك، مش من ملف الحلقة. مفيش طريقة تكتب حديث بإيدك."""
import json, os, re, subprocess, sys, pathlib, shutil, tempfile
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import design as D
from voice import synth, duration
from pron_check import check_audio
from arabic_norm import spoken
FPS = 30
BANK = '/mnt/project-files/bank/hadith.json'
HIST = '/mnt/project-files/bank/history.json'

def sh(*a): subprocess.run(a, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

def chunks(text, max_words):
    """تقسيم السرد لجمل قصيرة للترجمة المكتوبة."""
    parts = [p.strip() for p in re.split(r'(?<=[.!؟?،:؛])\s+', text) if p.strip()]
    out = []
    for p in parts:
        w = p.split()
        while len(w) > max_words:
            out.append(' '.join(w[:max_words])); w = w[max_words:]
        if w: out.append(' '.join(w))
    return out

def split_hadith(text, limit):
    if len(text) <= limit: return [text]
    sents = re.split(r'(?<=[،.:؛])\s+', text); out, cur = [], ''
    for s in sents:
        if cur and len(cur) + len(s) > limit: out.append(cur.strip()); cur = ''
        cur += s + ' '
    if cur.strip(): out.append(cur.strip())
    return out

class Job:
    def __init__(self, ep, out):
        self.ep, self.fmt = ep, ep['format']
        self.out = pathlib.Path(out); self.out.mkdir(parents=True, exist_ok=True)
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix='athar_'))
        self.frames, self.html, self.srt, self.t = [], [], [], 0.0
        self.bank = {r['id']: r for r in json.load(open(ep.get('bank', BANK)))}
        hist = json.load(open(ep.get('history', HIST)))
        self.hist = {r['id']: r for r in (hist if isinstance(hist, list) else hist.get('items', []))}
        self.used_h, self.used_r, self.used_a, self.pron = [], [], [], {}

    def frame(self, html, dur, audio=None, bg=False, caption=None):
        i = len(self.frames); p = self.tmp / f'f{i:04d}.html'; p.write_text(html)
        w, h = D.SIZES[self.fmt]
        self.html.append({'html': str(p), 'out': str(self.tmp / f'f{i:04d}.png'), 'w': w, 'h': h})
        self.frames.append({'png': str(self.tmp / f'f{i:04d}.png'), 'dur': dur, 'audio': audio, 'zoom': bg})
        if caption: self.srt.append((self.t, self.t + dur, caption))
        self.t += dur

    def tts(self, text, name):
        wav = str(self.tmp / f'{name}.wav'); synth(text, wav); return wav, duration(wav)

    # ---------- المقاطع ----------
    def seg(self, s):
        typ, f = s['type'], self.fmt
        if typ == 'bismillah':
            self.frame(D.bismillah(f), 3.0)  # مكتوبة بس (بند 6)
        elif typ == 'title':
            self.frame(D.title_card(f, s['title'], self.ep.get('series', ''), self.ep.get('ep_label', '')), 3.5)
        elif typ == 'narration':
            bg = s.get('bg'); mw = 11 if f == 'long' else 7
            for j, c in enumerate(chunks(s['text'], mw)):
                wav, d = self.tts(c, f'n{len(self.frames)}_{j}')
                self.frame(D.narration(f, c, bg), d + 0.25, wav, bool(bg), c)
        elif typ == 'hadith':
            h = self.bank[s['id']]
            if (h.get('verified_by_2') or {}).get('result') != 'مطابق':
                raise SystemExit(f'{s["id"]}: المراجعة التانية مش «مطابق» — الحلقة تتوقف')
            self.used_h.append(h)
            wav, d = self.tts(D.lead(h) + h['text'], f'h_{s["id"]}')
            rep = check_audio(wav, D.lead(h) + h['text']); self.pron[s['id']] = rep
            parts = split_hadith(h['text'], 420 if f == 'long' else 300)
            if rep['decision'] == 'audio' and len(parts) == 1:
                self.frame(D.hadith_card(f, h), d + 1.5, wav, caption=spoken(h['text']))
            else:  # مكتوب بس: وقت قراية ~12 حرف/ثانية، أو الصوت لو عدّى والنص متقسم
                tot = sum(len(p) for p in parts)
                for k, p in enumerate(parts):
                    rd = max(5.0, len(p) / 12) if rep['decision'] != 'audio' else d * len(p) / tot + 0.6
                    self.frame(D.hadith_card(f, h, f'{k+1}/{len(parts)}' if len(parts) > 1 else '', p),
                               rd, None, caption=spoken(p))
                if rep['decision'] == 'audio':  # الصوت كامل على الأجزاء
                    self._overlay_audio(len(self.frames) - len(parts), wav)
        elif typ == 'history':
            r = self.hist[s['id']]; self.used_r.append(r)
            txt = 'رِوَايَةٌ تَارِيخِيَّةٌ. ' + r['text']
            wav, d = self.tts(txt, f'r_{s["id"]}')
            rep = check_audio(wav, txt); self.pron[s['id']] = rep
            if rep.get('decision') != 'audio':   # مكتوبة في صمت (نفس قاعدة الأحاديث)
                wav, d = None, max(5.0, len(r['text']) / 12)
            self.frame(D.history_card(f, r), d + 1.0, wav, caption='رواية تاريخية — مش حديث: ' + r['text'])
        elif typ == 'ayah':
            a = s; self.used_a.append(a)
            if not a.get('audio') or not os.path.exists(a['audio']):
                raise SystemExit('آية من غير ملف تلاوة مرخّص — ممنوع تلاوة مولّدة (بند 3)')
            self.frame(D.ayah_card(f, a), duration(a['audio']) + 1.0, a['audio'], caption=a['text'])
        elif typ == 'closing':
            wav, d = self.tts('وَاللَّهُ أَعْلَمُ.', 'closing')
            src = [D.takhrij_line(h) for h in self.used_h] + [f'{r["book"]} ج{r["juz"]} ص{r["page"]}' for r in self.used_r]
            self.frame(D.closing(f, src), max(5.0, d + 3.0), wav, caption='والله أعلم')
        else:
            raise SystemExit(f'نوع مقطع مش معروف: {typ}')

    def _overlay_audio(self, start, wav):
        self.frames[start]['audio'] = wav; self.frames[start]['audio_spans'] = True

    # ---------- التجميع ----------
    def build(self):
        for s in self.ep['segments']: self.seg(s)
        jobs = self.tmp / 'jobs.json'; jobs.write_text(json.dumps(self.html))
        sh('node', str(HERE / 'shot.js'), str(jobs))
        w, h = D.SIZES[self.fmt]; clips = []
        i = 0
        while i < len(self.frames):
            fr = self.frames[i]
            if fr.get('audio_spans'):  # حديث متقسم على أكتر من شاشة والصوت واحد
                grp = [fr]; j = i + 1
                while j < len(self.frames) and self.frames[j]['audio'] is None and self.frames[j]['png'].endswith('.png') and j - i < 8:
                    grp.append(self.frames[j]); j += 1
                    if sum(g['dur'] for g in grp) >= duration(fr['audio']): break
                clips.append(self._clip_multi(grp, fr['audio'], w, h, len(clips))); i = j; continue
            clips.append(self._clip(fr, w, h, len(clips))); i += 1
        lst = self.tmp / 'list.txt'; lst.write_text(''.join(f"file '{c}'\n" for c in clips))
        name = self.ep['id']; mp4 = self.out / f'{name}.mp4'
        sh('ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', '-movflags', '+faststart', str(mp4))
        self._srt(self.out / f'{name}.srt')
        (self.out / f'{name}.pron.json').write_text(json.dumps(self.pron, ensure_ascii=False, indent=1))
        total = duration(str(mp4))
        lim = {'long': (480, 900), 'reel': (45, 75)}[self.fmt]
        warn = '' if lim[0] <= total <= lim[1] else f' ⚠️ برّه المدة المطلوبة {lim}'
        print(f'{mp4} {total:.1f}s{warn}')
        return mp4, total

    def _vf(self, fr, w, h, d):
        fade = f'fade=t=in:st=0:d=0.3,fade=t=out:st={max(0, d-0.3):.2f}:d=0.3'
        if fr.get('zoom'):  # حركة كاميرا بطيئة جداً على صور الأماكن
            n = int(d * FPS)
            return f'scale={w*2}:{h*2},zoompan=z=\'1+0.04*on/{n}\':x=\'iw/2-(iw/zoom/2)\':y=\'ih/2-(ih/zoom/2)\':d={n}:s={w}x{h}:fps={FPS},{fade}'
        return f'{fade}'

    def _enc(self, inputs, vf, d, out, has_audio):
        a = ['-i', has_audio] if has_audio else ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=mono']
        sh('ffmpeg', '-y', *inputs, *a, '-t', f'{d:.3f}', '-vf', vf, '-af', f'apad,atrim=0:{d:.3f}',
           '-map', '0:v', '-map', '1:a', '-r', str(FPS), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
           '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '1', str(out))
        return str(out)

    def _clip(self, fr, w, h, k):
        d = fr['dur']; out = self.tmp / f'c{k:04d}.mp4'
        return self._enc(['-loop', '1', '-framerate', str(FPS), '-i', fr['png']], self._vf(fr, w, h, d), d, out, fr['audio'])

    def _clip_multi(self, grp, wav, w, h, k):
        cat = self.tmp / f'g{k}.txt'
        cat.write_text(''.join(f"file '{g['png']}'\nduration {g['dur']:.3f}\n" for g in grp) + f"file '{grp[-1]['png']}'\n")
        d = sum(g['dur'] for g in grp); out = self.tmp / f'c{k:04d}.mp4'
        return self._enc(['-f', 'concat', '-safe', '0', '-i', str(cat)], f'fps={FPS},' + self._vf({}, w, h, d), d, out, wav)

    def _srt(self, path):
        def ts(x): return f'{int(x//3600):02d}:{int(x%3600//60):02d}:{int(x%60):02d},{int(x*1000%1000):03d}'
        path.write_text('\n'.join(f'{i+1}\n{ts(a)} --> {ts(b)}\n{c}\n' for i, (a, b, c) in enumerate(self.srt)))

def run(ep_path, out):
    ep = json.load(open(ep_path)); j = Job(ep, out)
    mp4, total = j.build()
    from takhrij_pdf import make_pdf
    make_pdf(ep, j.used_h, j.used_r, j.used_a, out)
    if ep['format'] == 'long':
        t = ep.get('thumbnail', {}); p = j.tmp / 'thumb.html'
        p.write_text(D.thumbnail(t.get('title', ep['title']), ep.get('series', ''), ep.get('ep_label', ''), t.get('accent', '')))
        jobs = j.tmp / 'tj.json'; jobs.write_text(json.dumps([{'html': str(p), 'out': str(pathlib.Path(out) / f'{ep["id"]}-thumb.png'), 'w': 1280, 'h': 720}]))
        sh('node', str(HERE / 'shot.js'), str(jobs))
    shutil.rmtree(j.tmp, ignore_errors=True)

if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == '--carousel':
        from carousel import make_carousel; make_carousel(json.load(open(a[1])), a[2])
    else:
        run(a[0], a[1])
