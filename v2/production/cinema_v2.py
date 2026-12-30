#!/usr/bin/env python3
"""مونتير v2: نفس محرك v1 (production/tools/cinema.py) من غير أي تعديل في ملفاته — بنورّث الكلاس ونغيّر 4 حاجات بس في الريل:
1) البسملة مكتوبة 0.6 ث (بند الافتتاحية لسه متطبّق) بدل 1.2.
2) مفيش كارت عنوان صامت: العنوان على الكافر وفي عنوان المنصة، والهوك بيتقال من الثانية ~0.8.
3) الحديث المكتوب في صمت: الوقفة بعد اكتمال الكتابة 1.2 ث بدل 2–3.5.
4) الختام «والله أعلم» + التخريج + دعوة المتابعة (2026-12-18)، والذيل الصامت ≤ 0.9 ث بدل 2.2+ (اللوب والإكمال).
5) ريلز `"engine": "v3"` بس (2026-12-30، ARCHITECTURE §16): الكلام والغلاف من أول فريم والبسملة مكتوبة فوقهم،
   والوقفات جوه السرد ≤ 0.4 ث، والحديث المكتوب بيظهر أسرع (18 حرف مشكول/ث). نص الحديث وتخريجه زي ما هم.
الطويل زي v1 بالظبط. صمت تام تحت الصوت زي v1 (مفيش أي موسيقى أو مؤثرات).
الاستخدام: python3 v2/production/cinema_v2.py episode.json out_dir/"""
import json, re, subprocess, sys, pathlib, wave
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'production' / 'tools'))
import cinema as C  # noqa: E402

_v1_timing = C.silent_timing


READ_CPS_V3 = 18.0  # حروف بالتشكيل في الثانية ≈ 11 حرف من غير تشكيل (كانت 13 ≈ 8)
PAUSE_V3 = 0.4      # أطول وقفة جوه السرد


def silent_timing_v2(chars, words, t0=.3, stagger=.5, cps=C.READ_CPS):
    t1 = t0 + chars / cps
    done = t0 + (t1 - t0) * (words - 1) / max(1, words) + stagger
    return max(4.0, done + 1.2), {'t0': t0, 't1': t1, 'stagger': stagger}


def silent_timing_v3(chars, words):
    return silent_timing_v2(chars, words, t0=.1, stagger=.4, cps=READ_CPS_V3)


class CineV2(C.Cine):
    @property
    def v3(self):
        return self.fmt == 'reel' and self.ep.get('engine') == 'v3'

    def tighten(self, wav, d):
        """يقصّر أي سكوت جوه السرد لـ PAUSE_V3، ويشيل السكوت من الأول والآخر. القص جوه السكوت نفسه، فالنطق مابيتلمسش."""
        if not self.v3:
            return wav, d
        r = subprocess.run(['ffmpeg', '-i', wav, '-af', 'silencedetect=noise=-40dB:d=0.1', '-f', 'null', '-'], capture_output=True, text=True).stderr
        a = [float(x) for x in re.findall(r'silence_start: (-?[\d.]+)', r)]; b = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', r)]
        b += [d] * (len(a) - len(b))
        with wave.open(wav) as w:
            p, raw = w.getparams(), w.readframes(w.getnframes())
        fr, sz, out, pos = p.framerate, p.nchannels * p.sampwidth, [], 0.0
        for s, e in zip(a, b):
            s = max(0.0, s); keep = 0.05 if s < 0.05 or e > d - 0.05 else PAUSE_V3
            if e - s <= keep:
                continue
            head, tail = (0.0, keep) if s < 0.05 else (keep, 0.0) if e > d - 0.05 else (keep / 2, keep / 2)
            out.append((pos, s + head)); pos = e - tail
        out.append((pos, d))
        dst = wav.replace('.wav', '_t.wav')
        with wave.open(dst, 'wb') as w:
            w.setparams(p)
            for s, e in out:
                w.writeframes(raw[int(s * fr) * sz:int(e * fr) * sz])
        return dst, C.duration(dst)

    def opening(self):
        """أول فريم = كلمات الغلاف كبيرة + البسملة مكتوبة فوق، والراوي بيبدأ الهوك في نفس اللحظة (العنوان والغلاف وأول فريم وحدة واحدة)."""
        if not self.v3 or self.clips:
            return ''
        t = self.ep['cover_text']; n = len(re.sub(r'[\u064B-\u0652\u0670]', '', t)); fs = 220 if n <= 10 else 176 if n <= 15 else 136
        return ('<div style="position:absolute;inset:0;background:radial-gradient(ellipse at 50% 40%,rgba(201,163,94,.34),rgba(201,163,94,.10) 38%,transparent 64%)"></div>'
                '<div class="hl" style="position:absolute;top:290px;width:100%;text-align:center;font-family:Naskh;font-weight:700;font-size:62px">بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ</div>'
                f'<div class="big" style="position:absolute;top:560px;width:100%;padding:0 60px;text-align:center;font-size:{fs}px;line-height:1.35">{C.e(t)}</div>')

    def seg(self, s):
        typ, f = s['type'], self.fmt
        if f != 'reel':
            return super().seg(s)
        if typ == 'bismillah' and self.v3:
            return  # مكتوبة في أول فريم مع الهوك (opening)
        if typ == 'bismillah':
            self.clip('stars', 0.6, C.ov_center(f, '<div id="tx" class="big hl" style="font-size:96px"><span class="w">بِسْمِ</span> <span class="w">اللَّهِ</span> <span class="w">الرَّحْمَٰنِ</span> <span class="w">الرَّحِيمِ</span></div>'), t0=.0, t1=.25)
        elif typ == 'title':
            return  # v2: مفيش كارت عنوان صامت في الريل
        elif typ == 'closing':  # + دعوة المتابعة (🔒 2026-12-18) بنفس توقيت v2 المضغوط
            wav, d = self.tts('وَاللَّهُ أَعْلَمُ.')
            src = [C.D.takhrij_line(h) for h in self.used_h][:2]
            self.closing_follow(wav, d, src, n_src=2, rule_at=.3, src_at=.4, desc_at=.5, tail=0.9, font=104, silent=(0.3, 1.2))
        else:
            C.silent_timing = silent_timing_v3 if self.v3 else silent_timing_v2
            try:
                return super().seg(s)
            finally:
                C.silent_timing = _v1_timing

    def build(self):
        mp4, total = super().build()
        tl = self.out / f"{self.ep['id']}.timeline.json"
        d = json.loads(tl.read_text()); d['tool'] = 'cinema-v2-2026-12-14'; tl.write_text(json.dumps(d, ensure_ascii=False, indent=1))
        return mp4, total


if __name__ == '__main__':
    CineV2(json.load(open(sys.argv[1])), sys.argv[2]).build()
