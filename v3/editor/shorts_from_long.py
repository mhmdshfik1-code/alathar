#!/usr/bin/env python3
"""المونتير (الفريق v3، ARCHITECTURE §16): 3 ريلز من كل حلقة طويلة بدل ما تتكتب من الصفر، + تقرير الصمت بالثانية.
  python3 v3/editor/shorts_from_long.py cut batch/next/L-S1-E06.json            ← أحسن 3 مقاطع كمسودات (JSON على الشاشة)
  python3 v3/editor/shorts_from_long.py silence out/L-S1-E06.timeline.json out/L-S1-E06.srt ← الفراغات اللي من غير كلام
المسودة = حديث الحلقة + جمل الشرح اللي وراه بنصها. الكاتب بيكمّل: الهوكات الخمسة، والعناوين، والغلاف، ويوم النشر.
بيتشال: الحديث اللي نزل ريل في آخر 28 يوم (batch/ledger.json)، واللي المدة المتوقعة بتاعته برّه 48–64 ثانية."""
import datetime as dt, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
TASHKEEL = re.compile('[\u064B-\u0652\u0670]')
CPS_VOICE, CPS_READ = 6.0, 13.0  # كريم ~6 حروف/ث من غير الحركات (ci/qa.py V2)، والحديث المكتوب 13 حرف/ث بالحركات (cinema.py)
OVERHEAD = 6.5  # البسملة + الختام + دعوة المتابعة
LO, HI = 48, 64


def voice_s(t):
    return len(re.sub(r'[^\u0621-\u064A]', '', TASHKEEL.sub('', t))) / CPS_VOICE


def used_recently(ledger, day):
    lo = (day - dt.timedelta(days=28)).isoformat()
    return {h for h, uses in ledger['used'].items() if any(u['file'].startswith(('R-', 'V2-')) and u.get('date', '') >= lo for u in uses)}


def drafts(ep, bank, recent):
    segs, out = ep['segments'], []
    for i, s in enumerate(segs):
        if s['type'] != 'hadith' or s['id'] in recent or i + 1 == len(segs) or segs[i + 1]['type'] != 'narration':
            continue
        base = OVERHEAD + len(bank[s['id']]['text']) / CPS_READ + 1.8 + 6  # 6 ث للهوك اللي هيتكتب
        body, est = [], base
        for sent in re.split(r'(?<=[.؟!])\s+', segs[i + 1]['text'].strip()):
            if est + voice_s(sent) > HI:
                break
            body.append(sent); est += voice_s(sent)
        if body and LO <= est <= HI:
            out.append({'from': ep['id'], 'hadith': s['id'], 'topic': bank[s['id']]['topic'], 'est_s': round(est), 'reel': {
                'format': 'reel', 'engine': 'v3', 'series': ep['series'], 'from_long': ep['id'],
                'segments': [{'type': 'bismillah'}, {'type': 'title'}, {'type': 'narration', 'text': ''}, {'type': 'hadith', 'id': s['id']},
                             {'type': 'narration', 'text': ' '.join(body)}, {'type': 'closing'}]}})
    return sorted(out, key=lambda x: abs(x['est_s'] - 55))[:3]


def silence(timeline, srt, gap=1.2):
    """[(من، لحد)] أي فراغ من غير سطر ترجمة أطول من gap."""
    def sec(x):
        h, m, s = x.strip().replace(',', '.').split(':'); return int(h) * 3600 + int(m) * 60 + float(s)
    spans = sorted(tuple(map(sec, ln.split('-->'))) for ln in srt.split('\n') if '-->' in ln)
    end = timeline['segments'][-1]['end']; out, t = [], 0.0
    for a, b in spans + [(end, end)]:
        if a - t > gap:
            out.append((round(t, 1), round(a, 1)))
        t = max(t, b)
    return out


if __name__ == '__main__':
    cmd, f = sys.argv[1], json.loads(pathlib.Path(sys.argv[2]).read_text(encoding='utf-8'))
    if cmd == 'cut':
        bank = {h['id']: h for h in json.loads((ROOT / 'bank/hadith.json').read_text(encoding='utf-8'))}
        ledger = json.loads((ROOT / 'batch/ledger.json').read_text(encoding='utf-8'))
        d = drafts(f, bank, used_recently(ledger, dt.date.today())); print(json.dumps(d, ensure_ascii=False, indent=1))
        print(f'{len(d)} من 3', file=sys.stderr)
    else:
        for a, b in silence(f, pathlib.Path(sys.argv[3]).read_text(encoding='utf-8')):
            print(f'{a}–{b} ({b - a:.1f} ث)')
