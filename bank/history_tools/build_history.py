"""يبني المرشحين من صفحات البرزنجي المحفوظة. كل رواية = من «رقم -» لحد الرقم اللي بعده.
الخرج: candidates.json (كل الروايات + حكم البرزنجي + أسباب الرفض)."""
import re, sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from hcommon import fetch, page_meta, nass, BARZANJI, DIG, norm
import html as H
RANGES = [(397, 797, 'السيرة النبوية'), (798, 1107, 'الخلفاء الراشدين')]
NUM = re.compile(r'^([٠-٩]+)\s*-\s*')
FN = re.compile(r'\(([٠-٩]{1,2})\)')
TREF = re.compile(r'\(([٠-٩]+)\s*[:/]\s*([٠-٩]+)((?:\s*[/\-–]\s*[٠-٩]+)*)\s*\)\.?')
def para_html(h):
    return [p for p in re.findall(r'(?is)<p(?![^>]*hamesh)[^>]*>(.*?)</p>', h)]
def clean(p):
    p = re.sub(r'(?is)<a href="#p\d+"[^>]*>.*?</a>', '', p)
    heads = [H.unescape(re.sub('<[^>]+>', '', x)).strip(' []') for x in re.findall(r'(?is)<span class="c4">(.*?)</span>', p)]
    ayah = bool(re.search(r'class="c3"', p))
    p = re.sub(r'(?is)<span class="c4">.*?</span>', ' ', p)
    t = re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', '', p))).strip()
    return t, heads, ayah
def footnotes(foot_html):
    txt = H.unescape(re.sub(r'<br\s*/?>', '\n', foot_html)); txt = re.sub(r'<[^>]+>', '', txt)
    out, cur, cont = {}, None, ''
    for line in txt.split('\n'):
        line = line.strip().lstrip('> ').strip()
        m = re.match(r'^\(([٠-٩]{1,2})\)\s*(.*)', line)
        if m: cur = m.group(1); out[cur] = m.group(2)
        elif cur and line: out[cur] += ' ' + line
        elif line: cont += ' ' + line.lstrip('= ')
    return out, cont.strip()
TOC = sorted((int(l.split('\t')[0]), l.split('\t')[1].strip()) for l in open(pathlib.Path(__file__).with_name('barzanji_toc.txt')) if l.strip() and l.strip()[0].isdigit())
items, cur, head, part, last_fn = [], None, '', '', None
for a, b, part in RANGES:
    for pid in range(a, b + 1):
        t = fetch(BARZANJI, pid)
        if not t: continue
        for tp, tt in TOC:
            if tp == pid: head = tt
        _, pnum, juz = page_meta(t, BARZANJI)
        body, foot = nass(t)
        fns, cont = footnotes(foot)
        if cont and last_fn: last_fn[0]['grades'][last_fn[1]] += ' ' + cont
        for ph in para_html(body):
            txt, heads, ayah = clean(ph)
            for hd in heads:
                if re.match(r'^(ذكر|غزوة|خبر|وقعة|أمر|ثم|سنة|بيعة|عمرة|حديث|صفة|شيء|فتح|يوم)', hd): head = hd
            if not txt: continue
            m = NUM.match(txt)
            if m:
                cur = {'num': int(m.group(1).translate(DIG)), 'part': part, 'event': head, 'paras': [],
                       'pages': [], 'grades': [], 'tabari_refs': [], 'has_ayah': False}
                items.append(cur); txt = txt[m.end():]
            if cur is None or cur['part'] != part: continue
            for f in FN.findall(txt):
                if f in fns:
                    cur['grades'].append(fns[f]); last_fn = (cur, len(cur['grades']) - 1)
            raw = txt
            for r in TREF.findall(txt):
                tail = re.findall('[٠-٩]+', r[2])
                ref = [int(r[0].translate(DIG)), int(r[1].translate(DIG))] + ([int(tail[-1].translate(DIG))] if tail else [])
                if len(ref) == 3 and not (ref[1] <= ref[2] <= ref[1] + 6): ref = ref[:2]
                if len(ref) == 2 and ref[0] > 11 and ref[1] <= 11: ref = [ref[1], ref[0]]   # «(٣١٠/ ٢)» مقلوبة
                if ref[0] <= 11: cur['tabari_refs'].append(ref)
            txt = TREF.sub('', FN.sub('', txt)).strip(' .')
            cur['paras'].append((txt, bool(TREF.search(raw)), ayah))
            if (pid, pnum, juz) not in [tuple(x) for x in cur['pages']]: cur['pages'].append((pid, pnum, juz))
out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'candidates.json')
for it in items:
    ps = it.pop('paras')
    last = max([i for i, p in enumerate(ps) if p[1]], default=len(ps) - 1)   # اللي بعد آخر إحالة للطبري = تعليق ربط، برّه
    ps = ps[:last + 1]
    while len(ps) > 1 and (ps[-1][0].startswith('قال أبو جعفر') or ps[-1][0].endswith(':')):   # تعليق الطبري نفسه
        ps = ps[:-1]
    it['text'] = '\n'.join(p[0] for p in ps); it['has_ayah'] = any(p[2] for p in ps)
out.write_text(json.dumps(items, ensure_ascii=False, indent=1))
print(len(items), 'narrations')
