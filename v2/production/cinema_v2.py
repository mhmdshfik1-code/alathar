#!/usr/bin/env python3
"""مونتير v2: نفس محرك v1 (production/tools/cinema.py) من غير أي تعديل في ملفاته — بنورّث الكلاس ونغيّر 4 حاجات بس في الريل:
1) البسملة مكتوبة 0.6 ث (بند الافتتاحية لسه متطبّق) بدل 1.2.
2) مفيش كارت عنوان صامت: العنوان على الكافر وفي عنوان المنصة، والهوك بيتقال من الثانية ~0.8.
3) الحديث المكتوب في صمت: الوقفة بعد اكتمال الكتابة 1.2 ث بدل 2–3.5.
4) الختام «والله أعلم» + التخريج + دعوة المتابعة (2026-12-18)، والذيل الصامت ≤ 0.9 ث بدل 2.2+ (اللوب والإكمال).
الطويل زي v1 بالظبط. صمت تام تحت الصوت زي v1 (مفيش أي موسيقى أو مؤثرات).
الاستخدام: python3 v2/production/cinema_v2.py episode.json out_dir/"""
import json, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'production' / 'tools'))
import cinema as C  # noqa: E402

_v1_timing = C.silent_timing


def silent_timing_v2(chars, words, t0=.3, stagger=.5):
    t1 = t0 + chars / C.READ_CPS
    done = t0 + (t1 - t0) * (words - 1) / max(1, words) + stagger
    return max(4.0, done + 1.2), {'t0': t0, 't1': t1, 'stagger': stagger}


class CineV2(C.Cine):
    def seg(self, s):
        typ, f = s['type'], self.fmt
        if f != 'reel':
            return super().seg(s)
        if typ == 'bismillah':
            self.clip('stars', 0.6, C.ov_center(f, '<div id="tx" class="big hl" style="font-size:96px"><span class="w">بِسْمِ</span> <span class="w">اللَّهِ</span> <span class="w">الرَّحْمَٰنِ</span> <span class="w">الرَّحِيمِ</span></div>'), t0=.0, t1=.25)
        elif typ == 'title':
            return  # v2: مفيش كارت عنوان صامت في الريل
        elif typ == 'closing':  # + دعوة المتابعة (🔒 2026-12-18) بنفس توقيت v2 المضغوط
            wav, d = self.tts('وَاللَّهُ أَعْلَمُ.')
            src = [C.D.takhrij_line(h) for h in self.used_h][:2]
            self.closing_follow(wav, d, src, n_src=2, rule_at=.3, src_at=.4, desc_at=.5, tail=0.9, font=104, silent=(0.3, 1.2))
        else:
            C.silent_timing = silent_timing_v2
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
