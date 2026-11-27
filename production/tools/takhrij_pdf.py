"""PDF التخريجات لكل حلقة (بند 1.3 + 5.1): هدية المتابع. كل حديث بنصه وتخريجه وحكمه وشرحه وروابطه."""
import json, pathlib, subprocess, tempfile, html, re
import design as D
e = html.escape
HERE = pathlib.Path(__file__).resolve().parent

def _h(h, i):
    s = h.get('sharh') or {}
    links = [f'<a href="{e(h["source_url"])}">{e(h["source_url"])}</a>']
    if h.get('dorar_url'): links.insert(0, f'<a href="{e(h["dorar_url"])}">{e(h["dorar_url"])}</a>')
    sh = (f'<div class="sh"><b>الشرح:</b> {e(s.get("excerpt",""))}<br><span class="m">{e(s.get("book",""))} — {e(s.get("author",""))} — ج{e(str(s.get("juz","")))} ص{e(str(s.get("page","")))}'
          f'{" — <a href=" + chr(34) + e(s["url"]) + chr(34) + ">" + e(s["url"]) + "</a>" if s.get("url") else ""}</span></div>') if s else ''
    return f'''<div class="it"><div class="n">{i}</div><div class="t">{e(h["text"])}</div>
<table><tr><td>التخريج</td><td>{e(h["book"])} ({e(h.get("edition",""))}) — رقم {e(str(h["number"]))}{(" — ج" + e(str(h["juz"])) + " ص" + e(str(h["page"]))) if h.get("juz") else ""}</td></tr>
<tr><td>الراوي</td><td>{e(h["narrator"])}</td></tr>
<tr><td>الحكم</td><td>{e(h["grade"])} — {e(h["graded_by"])} ({e(re.sub(r"،?\s*بند [0-9.]+", "", h.get("grade_ref","")))})</td></tr>
<tr><td>المصدر</td><td>{"<br>".join(links)}</td></tr>
<tr><td>تاريخ التحقق</td><td>{e(h.get("verified_on",""))}</td></tr></table>{sh}</div>'''

def _r(r, i):
    return f'''<div class="it"><div class="n">{i}</div><div class="lab">رواية تاريخية — مش حديث</div><div class="t">{e(r["text"])}</div>
<table><tr><td>المصدر</td><td>{e(r["book"])} — ج{e(str(r["juz"]))} ص{e(str(r["page"]))}<br><a href="{e(r.get("source_url",""))}">{e(r.get("source_url",""))}</a></td></tr>
<tr><td>تاريخ التحقق</td><td>{e(r.get("verified_on",""))}</td></tr></table></div>'''

def _a(a, i):
    return f'''<div class="it"><div class="n">{i}</div><div class="t q">﴿{e(a["text"])}﴾</div>
<table><tr><td>الموضع</td><td>سورة {e(a["surah_name"])} — الآية {e(str(a["ayah"]))}</td></tr><tr><td>التلاوة</td><td>{e(a["reciter"])} — {e(a.get("license",""))}</td></tr></table></div>'''

def make_pdf(ep, hadiths, history, ayat, out_dir):
    css = f'''@font-face{{font-family:Amiri;src:url(file://{D.FONTS}/Amiri-Regular.ttf)}}@font-face{{font-family:Amiri;font-weight:700;src:url(file://{D.FONTS}/Amiri-Bold.ttf)}}
@font-face{{font-family:Naskh;src:url(file://{D.FONTS}/NotoNaskhArabic-Regular.ttf)}}
body{{font-family:Naskh;direction:rtl;color:#1a1a1a;font-size:12.5pt;line-height:1.75}}
.hd{{background:{D.INK};color:{D.IVORY};padding:22px 26px;border-bottom:4px solid {D.GOLD};display:flex;align-items:center;gap:18px}}
.hd h1{{font-family:Amiri;font-size:26pt;color:{D.GOLD};margin:0}} .hd p{{margin:4px 0 0;color:{D.SAND};font-size:11pt}}
h2{{font-family:Amiri;color:#7a5b22;border-bottom:1px solid {D.GOLD};padding-bottom:4px;margin-top:26px}}
.it{{border:1px solid #e1d6bf;border-radius:6px;padding:12px 16px;margin:14px 0;page-break-inside:avoid;position:relative}}
.n{{position:absolute;top:-12px;right:12px;background:{D.GOLD};color:#fff;border-radius:12px;padding:0 10px;font-size:10pt}}
.t{{font-family:Amiri;font-size:16pt;line-height:2;margin:6px 0 10px}} .q{{color:#5c4518}}
.lab{{display:inline-block;border:1px solid #b33;color:#b33;padding:0 10px;font-size:10pt}}
table{{width:100%;border-collapse:collapse;font-size:11pt}} td{{border-top:1px solid #eee;padding:4px 6px;vertical-align:top}} td:first-child{{width:22%;color:#7a5b22;white-space:nowrap}}
a{{color:#7a5b22;word-break:break-all;direction:ltr;unicode-bidi:embed}} .sh{{background:#faf6ee;padding:8px 10px;margin-top:8px;font-size:11pt}} .m{{color:#666;font-size:10pt}}
.ft{{margin-top:30px;font-size:10pt;color:#555;border-top:1px solid {D.GOLD};padding-top:10px}}'''
    body = ''.join(_h(h, i + 1) for i, h in enumerate(hadiths))
    hist = ''.join(_r(r, i + 1) for i, r in enumerate(history))
    ay = ''.join(_a(a, i + 1) for i, a in enumerate(ayat))
    doc = f'''<html dir="rtl"><head><meta charset="utf-8"><style>{css}</style></head><body>
<div class="hd">{D.mark(w=64)}<div><h1>الأثر — {e(ep["title"])}</h1><p>{e(ep.get("series",""))} · {e(ep.get("ep_label",""))} · ملف التخريجات والمصادر</p></div></div>
{"<h2>الآيات</h2>" + ay if ay else ""}<h2>الأحاديث (الصحيح فقط)</h2>{body or "<p>لا يوجد</p>"}
{"<h2>روايات تاريخية — مش أحاديث</h2>" + hist if hist else ""}
<div class="ft">والله أعلم.<br>المنهج: الصحيح فقط، والنص منقول من المصدر برابط ورقم، ومراجَع مرتين.
لا نُفتي ولا نُرجّح، وللأسئلة الشرعية: قطاع الإفتاء بوزارة الأوقاف والشؤون الإسلامية بالكويت.
لو لقيت خطأ، قولنا في التعليقات وهنصحّحه ونعلن التصحيح.<br>{D.AI_LABEL} · @qanatalathar</div></body></html>'''
    tmp = pathlib.Path(tempfile.mkdtemp()); p = tmp / 'pdf.html'; p.write_text(doc)
    out = str(pathlib.Path(out_dir) / f'{ep["id"]}-takhrij.pdf')
    (tmp / 'j.json').write_text(json.dumps([{'html': str(p), 'out': out, 'pdf': True}]))
    subprocess.run(['node', str(HERE / 'shot.js'), str(tmp / 'j.json')], check=True)
    return out
