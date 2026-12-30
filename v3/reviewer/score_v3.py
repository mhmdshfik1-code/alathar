#!/usr/bin/env python3
"""المراجع المستقل للفريق v3 (ARCHITECTURE §16): نفس مقاييس v2 (v2/qa/score.py، الحد 8.5) + 3 تشديدات، وليه حق الرفض.
بيتطبّق على ريلز `"engine": "v3"` بس. اللي تحت 8.5 مايتنشرش على أي منصة (ci/publish.py بيقرا score-*.json).
الفرق عن v2:
  one_ask    (بدل soft_cta)    طلب واحد بس في الريل: دعوة المتابعة في الختام. أي «احفظه/انشره/اكتب في التعليقات» في السرد = صفر.
  cover_unit (بدل series_hook) الغلاف 1–3 كلمات ومابيكررش العنوان.
  cover_contrast               تباين الكتابة مع الخلفية ≥ 7 (بدل الانحراف المعياري اللي كان بيكافئ الكافر المكسّر).
  والرفض المباشر: أول كلمة بعد الثانية 1 أو ذيل صامت فوق 1.5 ث، أو ورق ناقص (5 هوكات، 10 عناوين، سطرين بحث)، أو 5 ريلز ورا بعض بنفس الافتتاح.
  python3 v3/reviewer/score_v3.py <الدفعة> --text                 ← للكاتب قبل الرندر (المونتاج مفترض سليم، فالدرجة هنا أقصى درجة ممكنة)
  python3 v3/reviewer/score_v3.py <الدفعة> --media out --qa out/qa-reels.json --out out/score-reels.json"""
import argparse, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'v2/qa'))
from score import score as score_v2, TASHKEEL, MIN  # noqa: E402

ASK = re.compile(r'(احفظ|انشر|أرسل|ارسل|شارك|تابع|علق|اكتب|اشترك|التعليقات)')
IDEAL = {'first_word_at': 0.8, 'duration': 55, 'silence_share': 0.2, 'text_holds': [1.2], 'silent_tail': 0.9, 'cover': {'text_ratio': 10}}
# حدود مابتتعوّضش بدرجات تانية. 25/12: أول كلمة والذيل. 30/12: الصوت من أول فريم، والصمت تلت الريل بالكتير (R-V3-P1 كان عدّى بـ 8.5 ونصه صمت)
LIMITS = {'first_word_at': 1.0, 'silent_tail': 1.5, 'voice_start': 0.4, 'silence_share': 0.35}
MIN_FRAME_TEXT = 0.01  # أول فريم لازم يبقى فيه كلام كبير مقري، مش شاشة سودا
MAX_HOOK = 10          # كلمات أول جملة
CPS = 18               # سرعة الحديث المكتوب في صمت (v2/production/cinema_v2.py READ_CPS_V3)
SAME_OPENING = 5  # سياسة يوتيوب عن المحتوى المكرر: 5 ورا بعض مايبقوش بنفس الافتتاح
STOP = {'في', 'من', 'على', 'عن', 'الى', 'يا', 'لا', 'ما', 'هل', 'ثم', 'او', 'هو', 'هي'}


def plain(t):
    return re.sub(r'\s+', ' ', re.sub(r'[^\u0621-\u064A ]', ' ', TASHKEEL.sub('', t or ''))).translate(str.maketrans('أإآى', 'اااي')).strip()


def words(t):
    return {re.sub(r'^(وال|بال|ال|و)', '', w) for w in plain(t).split() if w not in STOP}


def paperwork(ep):
    """الورق اللي كل دور لازم يسلّمه مع الريل (الكاتب ومسؤول الواجهة)."""
    bad = []
    hooks = [plain(h) for h in ep.get('hooks') or []]
    if len(set(hooks)) < 5:
        bad.append(f'هوكات مختلفة: {len(set(hooks))} من 5')
    elif plain(ep.get('hook')) not in hooks:
        bad.append('الهوك المستخدم مش من الخمسة')
    titles = [plain(t) for t in ep.get('titles') or []]
    if len(set(titles)) < 10:
        bad.append(f'عناوين مختلفة: {len(set(titles))} من 10')
    elif not {plain(ep.get('yt_title')), plain(ep.get('yt_title_alt'))} <= set(titles) or plain(ep.get('yt_title')) == plain(ep.get('yt_title_alt')):
        bad.append('العنوانين المختارين (yt_title وyt_title_alt) لازم يبقوا من العشرة ومختلفين')
    if len(ep.get('search_lines') or []) != 2:
        bad.append('search_lines لازم سطرين')
    if not 1 <= len((ep.get('cover_text') or '').split()) <= 3:
        bad.append('cover_text لازم 1–3 كلمات')
    return bad


def score(ep, metrics, timeline=None):
    r = score_v2(ep, metrics, timeline or {'segments': []}, ep.get('yt_title') or ep.get('title'))
    val = r['detail']['value']; nar = ' '.join(s.get('text', '') for s in ep.get('segments', []) if s.get('type') == 'narration')
    ask = ASK.search(plain(nar))
    of = val.pop('soft_cta')['of']; val['one_ask'] = {'got': 0 if ask else of, 'of': of, 'note': f'طلب زيادة: {ask.group(0)}' if ask else ''}
    of = val.pop('series_hook')['of']; cov, tit = words(ep.get('cover_text')), words(ep.get('yt_title'))
    ok = 1 <= len((ep.get('cover_text') or '').split()) <= 3 and not cov & tit
    val['cover_unit'] = {'got': of if ok else 0, 'of': of, 'note': '' if ok else f'الغلاف فاضي أو طويل أو بيكرر العنوان: {sorted(cov & tit)}'}
    pk = r['detail']['packaging']['cover_contrast']; tr = (metrics.get('cover') or {}).get('text_ratio') or 0
    pk.update(got=pk['of'] if tr >= 7 else 0, note=f'تباين الكتابة {tr}')
    tot = round(sum(x['got'] for g in r['detail'].values() for x in g.values()), 2)
    bad = paperwork(ep)
    bad += [f'{k} = {metrics[k]} (الحد {v})' for k, v in LIMITS.items() if (metrics.get(k) or 0) > v]
    if metrics.get('first_frame_text', 1) < MIN_FRAME_TEXT:
        bad.append('أول فريم من غير كلام مقري')
    n = len(re.split(r'(?<=[.؟!])\s', (ep.get('hook') or '').strip())[0].split())
    if n > MAX_HOOK:
        bad.append(f'أول جملة في الهوك {n} كلمة (الحد {MAX_HOOK})')
    lost = {k: x['note'] or '-' for g in r['detail'].values() for k, x in g.items() if x['got'] < x['of']}
    return {'id': ep['id'], 'score': tot, 'pass': tot >= MIN and not bad, 'min': MIN, 'reject': bad, 'lost': lost}


def silence_estimate(ep):
    """تقدير نسبة الصمت قبل الرندر على أسوأ حالة (الحديث مكتوب في صمت). السرد 0.075 ث للحرف المشكول من ريلز 28/12."""
    load = lambda f: json.loads((ROOT / 'bank' / f).read_text(encoding='utf-8'))
    bank = {h['id']: h for h in load('hadith.json') + load('history.json')['items']}
    segs = ep.get('segments', [])
    quiet = sum(len(bank[s['id']]['text']) / CPS + 1.6 for s in segs if s.get('type') in ('hadith', 'history')) + 2
    talk = sum(len(s.get('text', '')) for s in segs if s.get('type') == 'narration') * 0.075 + 4
    return round(quiet / (quiet + talk), 2)


def opening(ep):
    w = plain(ep.get('hook')).split()
    return w[0] if w else ''


def same_openings(eps):
    """ids الريلز اللي بتكمّل 5 ورا بعض بنفس أول كلمة (بترتيب النشر)."""
    out, run = [], 0
    for prev, ep in zip([None] + eps, eps):
        run = run + 1 if prev and opening(prev) == opening(ep) else 1
        if run >= SAME_OPENING:
            out.append(ep['id'])
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('batch'); ap.add_argument('--text', action='store_true')
    ap.add_argument('--media'); ap.add_argument('--qa'); ap.add_argument('--out')
    a = ap.parse_args()
    eps = [json.loads(p.read_text(encoding='utf-8')) for p in sorted(pathlib.Path(a.batch).glob('R-*.json'))]
    eps = [e for e in eps if e.get('engine') == 'v3']
    qa = json.loads(pathlib.Path(a.qa).read_text(encoding='utf-8'))['items'] if a.qa else {}
    rep = same_openings(eps); res = {}
    for ep in eps:
        k = ep['id']
        if a.text:
            r = score(ep, {**IDEAL, 'silence_share': max(0.2, silence_estimate(ep))})
        elif k not in qa:
            continue  # مااترندرش
        else:
            tl = pathlib.Path(a.media) / f'{k}.timeline.json'
            r = score(ep, qa[k]['metrics'], json.loads(tl.read_text(encoding='utf-8')) if tl.exists() else None)
            if not qa[k]['pass']:
                r['reject'].append('مراجع الجودة ci/qa.py وقفه')
        if k in rep:
            r['reject'].append(f'{SAME_OPENING} ريلز ورا بعض بنفس الافتتاح «{opening(ep)}»')
        r['pass'] = r['pass'] and not r['reject']; res[k] = r
        print(('✅' if r['pass'] else '⛔'), k, r['score'], '؛ '.join(r['reject']), json.dumps(r['lost'], ensure_ascii=False) if r['lost'] else '')
    no = sum(not r['pass'] for r in res.values())
    print(f'المراجع: {len(res)} ريل v3، رفض {no}')
    if a.out:
        pathlib.Path(a.out).write_text(json.dumps({'version': 'v3', 'min': MIN, 'items': res}, ensure_ascii=False, indent=1), encoding='utf-8')
    sys.exit(1 if a.text and no else 0)


if __name__ == '__main__':
    main()
