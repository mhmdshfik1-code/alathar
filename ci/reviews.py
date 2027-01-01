#!/usr/bin/env python3
"""المراجعات التلاتة لدفعة «الأثر» (ARCHITECTURE بند 8 و9.1). كل مراجع ليه حق إيقاف الحلقة.

الاستخدام:
    python3 ci/reviews.py batch/<الأسبوع>/            # كل ملفات الحلقات *.json في الفولدر
    python3 ci/reviews.py batch/<الأسبوع>/ --reserve reserve/   # الحلقة اللي تقع تتبدل باحتياطي سليم

المراجعات:
  1) الأحاديث: البنك كله سليم (validate_bank)، وكل حديث في الحلقة موجود في البنك ومراجعته التانية «مطابق»،
     وكل رواية تاريخية موجودة في بنك الروايات، ومفيش نص حديث مكتوب في السرد من برّه البنك (match_script).
  2) العقيدة والضوابط: البسملة أول مقطع و«والله أعلم» آخر مقطع، ومفيش أي حقل صوت غير التلاوة، والآية ليها ملف
     تلاوة حقيقي مسجّل، ومفيش رؤى ومنامات ولا تحديد مواعيد ولا فتاوى في السرد، والمشاهد من القايمة المسموحة بس.
  3) القانون: قايمة الكلمات الممنوعة (rules/check_script.py) على العنوان والسرد، والصور مسجّلة review=ok،
     والتلاوة مسجّلة في recitations.csv.
الخروج: 0 = كل الحلقات (بعد التبديل) سليمة، 1 = فيه حلقة واقفة ومفيش احتياطي يكفي.
التقرير: <الفولدر>/review.json
"""
import csv, json, re, sys, pathlib, argparse

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'bank' / 'tools'))
sys.path.insert(0, str(ROOT / 'rules'))
from validate_bank import problems as bank_problems  # noqa: E402
from match_script import check as match_check        # noqa: E402
import check_script as CS                             # noqa: E402

SCENES = {'night_desert', 'dawn_dunes', 'hourglass', 'geometric', 'manuscript', 'ruins', 'stars', 'photo', 'map'}
SEG_TYPES = {'bismillah', 'title', 'narration', 'hadith', 'history', 'ayah', 'closing'}
AUDIO_KEYS = {'music', 'nasheed', 'bgm', 'soundtrack', 'track', 'sfx', 'background_audio', 'drums', 'daf'}
# سرد الكاتب (مش نص البنك): أي حاجة من دول = الحلقة تقف
AQEEDAH_RX = [
    (r'رؤي[اة]|منام|حلمت|في المنام', 'استدلال برؤى أو منامات (بند 1.4)'),
    (r'(سنة|عام)\s*(20[2-9]\d|2[1-9]\d\d)|(خلال|بعد)\s+\d+\s+(سنة|سنوات|عام|عاما)', 'تحديد موعد أو سنة مستقبلية (بند 1.4)'),
    (r'الساعة\s+(ستقوم|هتقوم|تقوم)\s+(سنة|عام|بعد)', 'تحديد موعد لقيام الساعة (بند 1.4)'),
    (r'\bفتوى\b|نفتي|الراجح عندنا|والصحيح عندنا|حكمه\s+(حرام|حلال)', 'فتوى أو ترجيح شرعي (بند 1.4)'),
    (r'\bكافر\b|\bكفار\b|كفّر|تكفير', 'تكفير أو حكم على أشخاص (بند 1.4)'),
    (r'هو\s+(الدجال|المهدي)|هي\s+(الدابة|يأجوج)', 'إسقاط علامة على شخص أو حاجة معاصرة (بند 2)'),
]
LIM = {'long': (480, 900), 'reel': (45, 75)}


def strip_d(s):
    return CS.norm(s)


def load_bank():
    bank = json.load(open(ROOT / 'bank' / 'hadith.json', encoding='utf-8'))
    hist = json.load(open(ROOT / 'bank' / 'history.json', encoding='utf-8'))
    hist = hist if isinstance(hist, list) else hist.get('items', [])
    return bank, {r['id']: r for r in bank}, {r['id']: r for r in hist}


def csv_rows(name):
    p = ROOT / 'rules' / 'licenses' / name
    return list(csv.reader(open(p, encoding='utf-8'))) if p.exists() else []


def image_ok(slug):
    rows = [r for r in csv_rows('images.csv') if r and f'file={slug}.' in r[-1]]
    return bool(rows) and 'review=ok' in rows[-1][-1] and (ROOT / 'media' / 'licensed' / f'{slug}.jpg').exists()


def recitation_ok(seg):
    audio = seg.get('audio') or ''
    if not audio:
        return False
    name = pathlib.Path(audio).name
    rows = [r for r in csv_rows('recitations.csv')[1:] if r and any(name in c for c in r)]
    local = pathlib.Path(audio)
    if str(local).startswith('/mnt/project-files/'):
        local = ROOT / str(local)[len('/mnt/project-files/'):]
    return bool(rows) and local.exists()


def walk_keys(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k
            yield from walk_keys(v)
    elif isinstance(o, list):
        for v in o:
            yield from walk_keys(v)


def shown_v3(ep):
    """نصوص مسؤول الواجهة (الفريق v3، §16) اللي بتظهر للناس: لازم تعدّي نفس المراجعات."""
    return [ep.get(k) or '' for k in ('hook', 'yt_title', 'yt_title_alt', 'cover_text', 'caption_question')] + list(ep.get('search_lines') or [])


def episode_script(ep, by_id, hist):
    """سكربت نصي للحلقة بصيغة check_script: السرد برّه، ونص البنك جوه [[HADITH]]."""
    out = [ep.get('title', ''), ep.get('series', ''), (ep.get('thumbnail') or {}).get('title', ''),
           (ep.get('thumbnail') or {}).get('accent', ''), ep.get('caption', ''), *shown_v3(ep)]
    for s in ep.get('segments', []):
        t = s.get('type')
        if t in ('narration', 'title'):
            out.append(s.get('text') or s.get('title') or '')
        elif t == 'hadith' and s.get('id') in by_id:
            out.append(f"[[HADITH {s['id']}]]\n{by_id[s['id']]['text']}\n[[/HADITH]]")
        elif t == 'history' and s.get('id') in hist:
            out.append(f"[[HISTORY {s['id']}]]\n{hist[s['id']]['text']}\n[[/HISTORY]]")
        elif t == 'ayah':
            out.append(f"[[AYAH {s.get('surah_name','')}:{s.get('ayah','')}]]\n{s.get('text','')}\n[[/AYAH]]")
    return '\n'.join(x for x in out if x)


def as_episode(c):
    """الكاروسيل ({"format":"carousel","hadith_id","hook","lesson"}) بيتراجع كأنه حلقة قصيرة بنفس القواعد."""
    # كل نص بيظهر للناس بيتراجع: الهوك والدرس + (التأمل، والكلمة ومعناها، ونداء الكابشن) + سؤال/إجابة ستوري «سؤال اليوم»
    extra = ' '.join(str(c.get(k, '')) for k in ('reflect', 'word', 'meaning', 'cta', 'question', 'answer') if c.get(k))
    segs = [{'type': 'bismillah'}, {'type': 'narration', 'text': c.get('hook', '') or c.get('question', '')},
            {'type': 'hadith', 'id': c.get('hadith_id')}, {'type': 'narration', 'text': (c.get('lesson', '') + ' ' + extra).strip()},
            {'type': 'closing'}]
    segs += [{'type': 'title', 'scenes': [sc]} for sc in (c.get('scenes') or [])]
    segs.append(segs.pop(4))  # closing آخر حاجة
    return {**c, 'format': 'reel', 'segments': segs}


def review(ep, bank, by_id, hist, rules):
    if ep.get('format') in ('carousel', 'question'):
        ep = as_episode(ep)
        if not (by_id.get(ep.get('hadith_id')) or {}).get('sharh', {}).get('excerpt'):
            return {'hadith': ['الكاروسيل لحديث مالوش شرح معتمد في البنك'], 'aqeedah': [], 'legal': [], 'warnings': [], 'pass': False}
    r = {'hadith': [], 'aqeedah': [], 'legal': [], 'warnings': []}
    segs = ep.get('segments') or []
    fmt = ep.get('format')
    if fmt not in LIM:
        r['aqeedah'].append(f'format لازم long أو reel، مش {fmt!r}')
    # ===== 1) الأحاديث =====
    for s in segs:
        if s.get('type') == 'hadith':
            h = by_id.get(s.get('id'))
            if not h:
                r['hadith'].append(f"{s.get('id')}: مش موجود في البنك")
                continue
            p = bank_problems(h)
            if p:
                r['hadith'].append(f"{h['id']}: {'; '.join(p)}")
            if set(s) - {'type', 'id', 'scene'}:
                r['hadith'].append(f"{h['id']}: مقطع الحديث فيه حقول زيادة {sorted(set(s) - {'type', 'id', 'scene'})} (النص من البنك بس)")
        elif s.get('type') == 'history':
            if s.get('id') not in hist:
                r['hadith'].append(f"{s.get('id')}: رواية مش موجودة في بنك الروايات التاريخية")
            elif hist[s['id']].get('hold'):
                r['hadith'].append(f"{s['id']}: الرواية موقوفة ({hist[s['id']].get('hold_reason') or 'hold'})")
    narr = '\n'.join((s.get('text') or '') for s in segs if s.get('type') == 'narration')
    narr_all = '\n'.join([narr, ep.get('title', ''), ep.get('caption', ''), *shown_v3(ep)])
    r['hadith'] += [f'السرد: {e}' for e in match_check(bank, narr_all)]
    # ===== 2) العقيدة والضوابط =====
    from caption import question_errors
    r['aqeedah'] += question_errors(ep)
    types = [s.get('type') for s in segs]
    if not types or types[0] != 'bismillah':
        r['aqeedah'].append('أول مقطع لازم يكون البسملة (بند 6)')
    if not types or types[-1] != 'closing':
        r['aqeedah'].append('آخر مقطع لازم يكون «والله أعلم» (بند 6)')
    for t in set(types) - SEG_TYPES:
        r['aqeedah'].append(f'نوع مقطع مش معروف: {t}')
    bad_audio = {k for k in walk_keys(ep) if str(k).lower() in AUDIO_KEYS}
    if bad_audio:
        r['aqeedah'].append(f'حقول صوت ممنوعة {sorted(bad_audio)} — ممنوع أي موسيقى أو إيقاع (بند 3)')
    for s in segs:
        if s.get('type') != 'ayah' and s.get('audio'):
            r['aqeedah'].append(f"مقطع {s.get('type')} فيه ملف صوت — الصوت المسموح الراوي والتلاوة بس")
        if s.get('type') == 'ayah' and not recitation_ok(s):
            r['aqeedah'].append(f"آية {s.get('surah_name')}:{s.get('ayah')} من غير تلاوة حقيقية مسجّلة — ممنوع تلاوة مولّدة")
        for sc in (s.get('scenes') or []) + ([s['scene']] if s.get('scene') else []):
            name = sc if isinstance(sc, str) else sc.get('scene')
            if name not in SCENES:
                r['aqeedah'].append(f'مشهد مش في القايمة المسموحة: {name}')
    nn = strip_d(narr_all)
    for rx, why in AQEEDAH_RX:
        m = re.search(rx, nn)
        if m:
            r['aqeedah'].append(f'{why}: «{m.group(0)}»')
    # ===== 3) القانون =====
    hits = CS.check(episode_script(ep, by_id, hist), rules)
    for sec, term, found, ln in hits:
        r['legal'].append(f'كلمة ممنوعة «{found}» ← {term} [{sec}]')
    for s in segs:
        for sc in (s.get('scenes') or []) + ([s['scene']] if s.get('scene') else []):
            if isinstance(sc, dict) and sc.get('img') and not image_ok(sc['img']):
                r['legal'].append(f"صورة {sc['img']} مش مسجّلة review=ok أو الملف مش موجود")
        if s.get('bg'):
            slug = pathlib.Path(s['bg']).stem
            if not image_ok(slug):
                r['legal'].append(f'خلفية {slug} مش مسجّلة review=ok')
    if ep.get('ai_disclosure') is False:
        r['legal'].append('الإفصاح عن الذكاء الاصطناعي مقفول — لازم على كل منشور (بند 3)')
    r['pass'] = not (r['hadith'] or r['aqeedah'] or r['legal'])
    return r


def part_problems(ep, all_eps):
    """سلاسل «جزء 1/2» (🔒 2026-12-18، ARCHITECTURE 5.4): دعوة المتابعة في الجزء الأول بتقول «الجزء الثاني يكمل الحكاية»،
    فلازم الجزء التاني يكون موجود فعلاً في نفس الدفعة ومربوط بيه في الاتجاهين، وإلا الوعد يبقى كذب."""
    p = ep.get('part')
    if p is None:
        return []
    if ep.get('format') != 'reel' or not isinstance(p, dict) or p.get('of') != 2 or p.get('n') not in (1, 2):
        return ['part: جزئين بس في الريل — {"n":1|2,"of":2,"next"/"prev":"<id>"}']
    key, back = ('next', 'prev') if p['n'] == 1 else ('prev', 'next')
    mate = all_eps.get(p.get(key) or '')
    if not mate:
        return [f'part: الجزء {"التاني" if p["n"] == 1 else "الأول"} ({p.get(key)}) مش موجود في نفس الدفعة — دعوة المتابعة هتبقى وعد كاذب']
    mp = mate.get('part') or {}
    if mp.get('n') != 3 - p['n'] or mp.get(back) != ep.get('id'):
        return [f'part: {mate.get("id")} مش مربوط بـ {ep.get("id")} في الاتجاه التاني']
    if p['n'] == 1 and str(ep.get('id')) > str(mate.get('id')):
        return [f'part: الجزء الأول لازم يسبق التاني في ترتيب النشر (اسم الملف) — {ep.get("id")} بعد {mate.get("id")}']
    return []


def episodes(folder):
    return sorted(p for p in pathlib.Path(folder).glob('*.json') if p.name not in ('review.json', 'plan.json'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('batch')
    ap.add_argument('--reserve')
    a = ap.parse_args()
    bank, by_id, hist = load_bank()
    rules = CS.load(ROOT / 'rules' / 'blocklist.txt')
    bank_bad = [r['id'] for r in bank if bank_problems(r)]
    report = {'bank_size': len(bank), 'bank_bad': bank_bad, 'episodes': {}, 'swaps': [], 'stopped': []}
    eps = episodes(a.batch)
    reserves = [(p, json.load(open(p, encoding='utf-8'))) for p in (episodes(a.reserve) if a.reserve else [])]
    used_reserve = set()
    all_eps = {p.stem: json.load(open(p, encoding='utf-8')) for p in eps}
    for p in eps:
        ep = json.load(open(p, encoding='utf-8'))
        rv = review(ep, bank, by_id, hist, rules)
        for e in part_problems(ep, all_eps):
            rv['aqeedah'].append(e); rv['pass'] = False
        if ep.get('id') != p.stem:
            rv['aqeedah'].append(f"id جوه الملف ({ep.get('id')}) لازم يساوي اسم الملف ({p.stem}) — علشان النشر يلاقي الملفات")
            rv['pass'] = False
        report['episodes'][p.name] = rv
        if rv['pass']:
            continue
        swap = None
        for rp, rep in reserves:
            if rp in used_reserve or rep.get('format') != ep.get('format'):
                continue
            rr = review(rep, bank, by_id, hist, rules)
            if rr['pass']:
                swap = rp
                break
        if swap:
            used_reserve.add(swap)
            report['swaps'].append({'out': p.name, 'in': str(swap)})
        else:
            report['stopped'].append(p.name)
    report['reserve_left'] = len(reserves) - len(used_reserve)
    report['pass'] = not report['stopped'] and not bank_bad
    out = pathlib.Path(a.batch) / 'review.json'
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    for name, rv in report['episodes'].items():
        print(('✅' if rv['pass'] else '⛔'), name)
        for k in ('hadith', 'aqeedah', 'legal'):
            for e in rv[k]:
                print(f'   [{k}] {e}')
    for s in report['swaps']:
        print(f"🔁 {s['out']} اتبدلت بالاحتياطي {s['in']}")
    if bank_bad:
        print(f'⛔ البنك فيه {len(bank_bad)} حديث مش سليم: {bank_bad[:10]}')
    print(f"الاحتياطي الباقي: {report['reserve_left']}")
    sys.exit(0 if report['pass'] else 1)


if __name__ == '__main__':
    main()
