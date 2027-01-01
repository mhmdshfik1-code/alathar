#!/usr/bin/env python3
"""كابشن كل منشور من البنك بس (بند 1.3): التخريج والحكم، وتاريخ التحقق، ورابط المصدر، ودعوة المتابعة (5.4)، وإفصاح الذكاء الاصطناعي، و«والله أعلم»."""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'production' / 'tools'))
import follow as FW  # noqa: E402  دعوة المتابعة (🔒 2026-12-18، ARCHITECTURE 5.4)
AI = '🤖 محتوى مُعدّ بمساعدة الذكاء الاصطناعي'
TAGS = {'أشراط الساعة الصغرى': '#أشراط_الساعة', 'أشراط الساعة الكبرى': '#أشراط_الساعة', 'قصص الأمم السابقة': '#قصص_الأمم_السابقة',
        'الملاحم الكبرى وفتح القسطنطينية': '#الملاحم', 'اليوم الآخر': '#اليوم_الآخر'}


def is_gen(h):
    import sys as _s; _s.path.insert(0, str(ROOT / 'production' / 'tools')); _s.path.insert(0, str(ROOT / 'identity' / 'brand'))
    try:
        import design
        return bool(design.lead(h))
    except Exception:
        return h['narrator'].startswith(('أَبِي', 'أَبِى'))


def _who(h):
    try:
        import design
        return design.narrator_line(h)
    except Exception:
        return f"عَنْ {h['narrator']}" if is_gen(h) else f"الراوي: {h['narrator']}"


def bank():
    return {r['id']: r for r in json.load(open(ROOT / 'bank' / 'hadith.json', encoding='utf-8'))}


def hadith_ids(ep):
    if ep.get('format') == 'carousel':
        return [ep['hadith_id']]
    return [s['id'] for s in ep.get('segments', []) if s.get('type') == 'hadith']


# سؤال الكابشن (2027-01-01): للتفكير، مش طلب. ممنوع يجرّ فتوى أو خلاف أو سياسة أو ميعاد، وممنوع يطلب تفاعل (§16.6 و§16.7)
Q_BAD = (('فتوى', r'حكم|يجوز|حلال|حرام|فتوى|واجب|يجب|مكروه|بدعه|كفاره|يبطل|الشرع'), ('خلاف أو جدل', r'افضل من|ايهما|الارجح|الراجح|مذهب|طائفه|تتفق|توافق|رايك في|تختلف'),
         ('سياسة أو واقع معاصر', r'حاكم|حكام|حكومه|دوله|سياس|زماننا|عصرنا|هذه الايام|الاحداث|اليوم في العالم'),
         ('تحديد ميعاد', r'متي|كم بقي|اقتربت|هل قربت'), ('طلب تفاعل (طلب واحد = المتابعة)', r'اكتب|علق|تعليق|كومنت|شارك|انشر|احفظ|ارسل|منشن|اعجاب|لايك|تابع'),
         ('حكم على مصير حد', r'من اهل النار|من اهل الجنه|كافر|منافق'))


def question_errors(ep):
    """أخطاء الحقل caption_question. الحقل ناقص = مفيش خطأ."""
    import re
    q = ep.get('caption_question')
    if q is None: return []
    if not isinstance(q, str) or not q.strip(): return ['سؤال الكابشن فاضي']
    n = re.sub(r'[\u064B-\u065F\u0670\u0640]', '', q).translate(str.maketrans('أإآىة', 'ااايه'))
    e = [f'سؤال الكابشن فيه {why}: «{m.group(0)}»' for why, rx in Q_BAD if (m := re.search(r'(?:^|[^\w])[وفبلك]?(?:ال)?(?:' + rx + ')', n))]
    if not n.strip().endswith('؟') or n.count('؟') != 1: e.append('سؤال الكابشن لازم يبقى سؤال واحد بيخلص بـ «؟»')
    if len(n.split()) > 14: e.append(f'سؤال الكابشن {len(n.split())} كلمة، الحد 14')
    if re.search(r'[«»]|ﷺ', q): e.append('سؤال الكابشن فيه نص منقول: النص من البنك بس')
    if re.sub(r'\W', '', q) in [re.sub(r'\W', '', str(s.get('text') or '')) for s in ep.get('segments', [])]: e.append('سؤال الكابشن مكرر من السرد')
    return e


def caption(ep, pdf_url=None, credits=None, extra=None):
    B = bank(); hs = [B[i] for i in hadith_ids(ep) if i in B]
    title = ep.get('hook') or ep.get('title') or ''
    if FW.part_label(ep):
        title = f'({FW.part_label(ep)}) {title}'
    lines = [title, '']
    if ep.get('engine') == 'v3':  # مسؤول الواجهة (§16): أول سطرين بكلام البحث
        lines = [*ep['search_lines'], '', title, '']
    if ep.get('format') == 'carousel' and ep.get('lesson'):
        lines += [ep['lesson'], '']
    for h in hs:
        who = _who(h)
        lines.append(f"📜 {h['book']} · رقم {h['number']} · {who} — الحكم: {h['grade']} ({h['graded_by']})")
        lines.append(f"🔗 {h.get('dorar_url') or h['source_url']}")
        lines.append(f"✅ تاريخ التحقق: {h['verified_on']}")
        s = h.get('sharh') or {}
        if ep.get('engine') == 'v3' and s.get('url'):  # الهدية من غير ما نطلب كومنت (سياسة Meta عن comment baiting، §16)
            lines.append(f"🎁 هديتك — شرح الحديث كاملاً: {s['book']}، ج{s['juz']} ص{s['page']}\n{s['url']}")
    if pdf_url:
        lines += ['', f'📄 التخريج الكامل (PDF): {pdf_url}']
    if credits:
        lines += ['', credits.strip()]
    if extra:
        lines += ['', extra]
    if ep.get('caption_question'):
        lines += ['', f"💭 {ep['caption_question'].strip()}"]
    tag = TAGS.get(ep.get('series', ''), '#الأثر')
    lines += ['', FW.caption_line(ep), '', AI, 'والله أعلم', '', ' '.join(dict.fromkeys(['#الأثر', tag, '#حديث_صحيح']))]
    return '\n'.join(lines).strip()


if __name__ == '__main__':
    import sys
    print(caption(json.load(open(sys.argv[1], encoding='utf-8'))))
