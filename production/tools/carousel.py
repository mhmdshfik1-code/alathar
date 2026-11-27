"""كاروسيل يومي 7 شرايح 1080×1350 (بند 5.1): الحديث مشكول + التخريج + الشرح + «احفظه».
الملف: {"id","hadith_id","hook","lesson","bank"(اختياري)}. الحديث والشرح من البنك بس.
«lesson» = جملة من الكاتب بتلخّص الشرح المعتمد، من غير فتوى ولا ترجيح ولا إسقاط."""
import json, pathlib, subprocess, tempfile, html
import design as D
e = html.escape
HERE = pathlib.Path(__file__).resolve().parent

def make_carousel(c, out_dir):
    bank = {r['id']: r for r in json.load(open(c.get('bank', '/mnt/project-files/bank/hadith.json')))}
    h = bank[c['hadith_id']]
    if (h.get('verified_by_2') or {}).get('result') != 'مطابق':
        raise SystemExit('المراجعة التانية مش «مطابق» — الكاروسيل يتوقف')
    s = h.get('sharh') or {}
    if not s.get('excerpt') or not s.get('book'):
        raise SystemExit(f'{c["hadith_id"]}: مفيش شرح معتمد في البنك — الكاروسيل يتوقف')
    f = 'carousel'; P = D.page; ch = D.chrome(f)
    big = lambda t, sz=84: f'<div class="c" style="padding:0 90px"><div style="font-size:{sz}px;font-weight:700;line-height:1.35">{t}</div></div>'
    parts = __import__('render').split_hadith(h['text'], 330)
    slides = [P(f, big(e(c['hook'])) + '<div class="c" style="justify-content:flex-end;padding-bottom:150px"><div class="sand" style="font-size:30px">اسحب ←</div></div>' + ch)]
    slides += [D.hadith_card(f, h, f'{i+1}/{len(parts)}' if len(parts) > 1 else '', p) for i, p in enumerate(parts[:2])]
    if len(parts) > 2: raise SystemExit('الحديث أطول من شريحتين — يتعمل ريل أو يتختار حديث تاني')
    slides.append(P(f, f'''<div class="c" style="padding:0 90px"><div class="tag" style="font-size:30px;margin-bottom:30px">التخريج</div>
<div style="font-size:46px;line-height:1.9">{e(h["book"])}<br>رقم {e(str(h["number"]))}<br><span class="sand" style="font-size:36px">الراوي: {e(h["narrator"])}</span></div>
<div class="rule" style="width:60%;margin:30px 0"></div><div class="gold" style="font-size:42px">{e(D.grade_line(h))}</div></div>''' + ch))
    ex = s['excerpt']
    if len(ex) > 420:  # بنقص على آخر جملة كاملة، والشرح كامل في الـ PDF
        cut = max(ex.rfind(ch, 0, 420) for ch in '.،؛:')
        ex = ex[:cut if cut > 150 else 420].rstrip('،؛: ') + ' … (مختصر، والنص كامل في ملف PDF)'
    fs = 46 if len(ex) < 160 else 40 if len(ex) < 300 else 34
    slides.append(P(f, f'''<div class="c" style="padding:0 90px"><div class="tag" style="font-size:30px;margin-bottom:30px">الشرح</div>
<div class="hadith" style="font-size:{fs}px">{e(ex)}</div>
<div class="sand" style="font-size:28px;margin-top:26px">{e(s.get("book",""))} · {e(s.get("author",""))} · ج{e(str(s.get("juz","")))} ص{e(str(s.get("page","")))}</div></div>''' + ch))
    slides.append(P(f, big(e(c['lesson']), 64) + ch))
    slides.append(P(f, f'''<div class="c" style="padding:0 90px">{D.mark(w=200)}<div class="gold" style="font-size:96px;font-weight:700;margin-top:20px">احفظه</div>
<div style="font-size:44px;line-height:1.7;margin-top:10px">وانشره لمن تحب<br><span class="sand" style="font-size:30px">تاريخ التحقق: {e(h.get("verified_on",""))} · المصدر في الوصف</span></div>
<div class="gold" style="font-size:40px;margin-top:40px">وَاللَّهُ أَعْلَمُ</div></div>''' + ch))
    while len(slides) < 7:  # حديث قصير = شريحة واحدة للنص، فبنزود شريحة «ليه الحديث ده؟» من الشرح
        slides.insert(-2, P(f, big('الصحيح فقط<br><span class="sand" style="font-size:40px">بالنص والتخريج والحكم واسم المحدّث</span>', 80) + ch))
    tmp = pathlib.Path(tempfile.mkdtemp()); out = pathlib.Path(out_dir); out.mkdir(parents=True, exist_ok=True); jobs = []
    for i, sl in enumerate(slides[:7]):
        p = tmp / f's{i}.html'; p.write_text(sl)
        jobs.append({'html': str(p), 'out': str(out / f'{c["id"]}-{i+1}.png'), 'w': 1080, 'h': 1350})
    (tmp / 'j.json').write_text(json.dumps(jobs))
    subprocess.run(['node', str(HERE / 'shot.js'), str(tmp / 'j.json')], check=True)
    caption = (f'{c["hook"]}\n\n{D.takhrij_line(h)}\n{D.grade_line(h)}\nالمصدر: {h.get("dorar_url") or h["source_url"]}\n'
               f'تاريخ التحقق: {h.get("verified_on","")}\n\n{D.AI_LABEL}\n#الأثر')
    (out / f'{c["id"]}-caption.txt').write_text(caption)
    print('\n'.join(j['out'] for j in jobs)); return jobs
