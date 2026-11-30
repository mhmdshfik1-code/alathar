"""قوالب «الأثر» البصرية (HTML ← PNG بـ Chromium). سينمائي داكن، ذهبي، خط أميري.
مفيش بشر ولا وشوش: خلفيات ألوان/خرايط/أماكن مرخّصة بس."""
import sys, html, pathlib
sys.path.insert(0, '/mnt/project-files/identity/brand')
from mark import mark
FONTS = '/mnt/project-files/identity/brand/fonts'
INK, NIGHT, GOLD, IVORY, SAND = '#0B0E13', '#151B24', '#C9A35E', '#EDE4D3', '#9C8B70'
AI_LABEL = 'محتوى مُعدّ بمساعدة الذكاء الاصطناعي'
SIZES = {'long': (1920, 1080), 'reel': (1080, 1920), 'carousel': (1080, 1350), 'thumb': (1280, 720)}
e = html.escape

CSS = f'''@font-face{{font-family:Amiri;src:url(file://{FONTS}/Amiri-Regular.ttf)}}
@font-face{{font-family:Amiri;font-weight:700;src:url(file://{FONTS}/Amiri-Bold.ttf)}}
@font-face{{font-family:Naskh;src:url(file://{FONTS}/NotoNaskhArabic-Regular.ttf)}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{background:{INK};color:{IVORY};font-family:Amiri,serif;overflow:hidden;direction:rtl}}
.f{{position:relative;overflow:hidden}}
.bg{{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 40%,{NIGHT} 0%,{INK} 72%)}}
.img{{position:absolute;inset:0;background-size:cover;background-position:center;filter:brightness(.42) saturate(.75)}}
.vig{{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,transparent 40%,rgba(0,0,0,.75) 100%)}}
.grain{{position:absolute;inset:0;opacity:.025;background-image:repeating-linear-gradient(45deg,#fff 0 1px,transparent 1px 3px)}}
.c{{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}}
.gold{{color:{GOLD}}} .sand{{color:{SAND};font-family:Naskh}}
.rule{{height:2px;background:linear-gradient(90deg,transparent,{GOLD},transparent)}}
.hadith{{font-family:Amiri;line-height:2.05;color:{IVORY}}}
.tag{{border:1px solid {GOLD};color:{GOLD};font-family:Naskh;padding:4px 20px;display:inline-block}}
.ai{{position:absolute;font-family:Naskh;color:{SAND};opacity:.85}}
.brand{{position:absolute;display:flex;align-items:center;gap:12px}}
.cap{{position:absolute;left:0;right:0;text-align:center;font-family:Naskh;color:{IVORY};text-shadow:0 2px 8px #000}}
.cap span{{background:rgba(11,14,19,.72);padding:6px 22px;line-height:1.9;box-decoration-break:clone;-webkit-box-decoration-break:clone}}'''

def page(fmt, inner, bg=None):
    w, h = SIZES[fmt]
    img = f'<div class="img" style="background-image:url(\'file://{bg}\')"></div>' if bg else ''
    return (f'<html dir="rtl"><head><meta charset="utf-8"><style>{CSS}</style></head><body>'
            f'<div class="f" style="width:{w}px;height:{h}px"><div class="bg"></div>{img}<div class="vig"></div>'
            f'<div class="grain"></div>{inner}</div></body></html>')

def _k(fmt):  # مقياس الخط حسب الشكل
    return {'long': 1.0, 'reel': 1.05, 'carousel': 0.95, 'thumb': 0.8}[fmt]

def chrome(fmt, ai=True):
    """اللوجو + إفصاح الذكاء الاصطناعي في كل فريم."""
    if fmt == 'long':
        b = f'<div class="brand" style="top:40px;right:48px">{mark(w=54)}<span class="gold" style="font-size:34px;font-weight:700">الأثر</span></div>'
        a = f'<div class="ai" style="top:52px;left:48px;font-size:22px">{AI_LABEL}</div>'
    elif fmt == 'reel':
        b = f'<div class="brand" style="top:150px;width:100%;justify-content:center">{mark(w=64)}<span class="gold" style="font-size:42px;font-weight:700">الأثر</span></div>'
        a = f'<div class="ai" style="bottom:330px;width:100%;text-align:center;font-size:26px">{AI_LABEL}</div>'
    else:
        b = f'<div class="brand" style="bottom:46px;width:100%;justify-content:center">{mark(w=52)}<span class="gold" style="font-size:36px;font-weight:700">الأثر</span><span class="sand" style="font-size:24px;margin-right:12px;direction:ltr">@qanatalathar</span></div>'
        a = f'<div class="ai" style="top:40px;width:100%;text-align:center;font-size:22px">{AI_LABEL}</div>'
    return b + (a if ai else '')

def _hfont(text, fmt):
    n = len(text); k = _k(fmt)
    base = {'long': [(160, 64), (320, 52), (600, 42), (99999, 34)],
            'reel': [(140, 66), (280, 54), (520, 44), (99999, 36)],
            'carousel': [(140, 58), (280, 48), (520, 40), (99999, 33)]}[fmt]
    return int(next(s for lim, s in base if n <= lim) * (1 if k else 1))

# ---------- الفريمات ----------
def bismillah(fmt):
    s = 92 * _k(fmt)
    return page(fmt, f'<div class="c"><div class="gold" style="font-size:{s}px;font-weight:700">بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ</div></div>' + chrome(fmt))

def title_card(fmt, title, series='', ep=''):
    k = _k(fmt)
    return page(fmt, f'''<div class="c" style="padding:0 120px">
<div class="tag" style="font-size:{30*k}px;margin-bottom:34px">{e(series)}{' · ' + e(ep) if ep else ''}</div>
<div style="font-size:{118*k}px;font-weight:700;line-height:1.3">{e(title)}</div>
<div class="rule" style="width:{520*k}px;margin-top:40px"></div></div>''' + chrome(fmt))

def narration(fmt, caption, bg=None):
    """فريم سرد: خلفية (مكان/خريطة/رمز) + الترجمة المكتوبة تحت."""
    bottom = {'long': 90, 'reel': 520}[fmt]; size = {'long': 44, 'reel': 54}[fmt]
    pad = {'long': 220, 'reel': 80}[fmt]
    sym = '' if bg else f'<div class="c" style="opacity:.10">{mark(w=520 if fmt=="long" else 640)}</div>'
    return page(fmt, sym + f'<div class="cap" style="bottom:{bottom}px;padding:0 {pad}px;font-size:{size}px"><span>{e(caption)}</span></div>' + chrome(fmt), bg)

def takhrij_line(h):
    # الراوي في البنك منقول بصيغة «عن فلان» (مجرور)، فبنكتبه «عن أبي هريرة» مش «الراوي: أبي هريرة»
    who = narrator_line(h)
    return f'{h["book"]} · رقم {h["number"]} · {who}'

def narrator_line(h):
    """«عَنْ أَبِي هُرَيْرَةَ» لو الاسم مجرور، وإلا «الراوي: …» (مايتكتبش «عن أبا ذر»)."""
    import re
    w = h['narrator'].split()[0]; core = re.sub('[\u064B-\u0652]+$', '', w); tail = w[len(core):]
    gen = w.startswith(('أَبِي', 'أَبِى')) or '\u0650' in tail or '\u064D' in tail or (h.get('lead') or '').strip() in ('عَنْ',)
    return f'عَنْ {h["narrator"]}' if gen else f'الراوي: {h.get("narrator_nom") or h["narrator"]}'

def grade_line(h):
    return f'الحكم: {h["grade"]} — {h["graded_by"]}'

def lead(h):
    """🔒 2026-11-29: لو البنك فيه "lead" (الكلام اللي قبل النص مباشرة في نفس صفحة الشاملة، منقول حرفياً ومتفحوص) بيتكتب هو
    («سَمِعْتُ أَبَا ذَرٍّ…»، «أَنَّ أَبَا هُرَيْرَةَ…») علشان النص مايبدأش باسم منصوب مقطوع.
    البنك بينقل النص من اسم الصحابي كما في المصدر. لو أول كلمة مجرورة («أَبِي هُرَيْرَةَ»، «أَنَسٍ») بنزود «عَنْ» برّه النص بلون مختلف (مش جزء من الاقتباس)."""
    import re
    if h.get('lead'):
        return h['lead'] + ' '
    w = h['text'].strip().split()[0] if h['text'].strip() else ''
    core = re.sub('[\u064B-\u0652]+$', '', w)
    tail = w[len(core):]
    genitive = w.startswith(('أَبِي', 'أَبِى')) or ('\u0650' in tail or '\u064D' in tail)
    return 'عَنْ ' if genitive else ''

def hadith_card(fmt, h, part='', text=None):
    """الحديث كامل ومشكول + التخريج + الحكم على الشاشة (بند 1.3)."""
    t = text or h['text']; fs = _hfont(t, fmt); k = _k(fmt)
    pad = {'long': 170, 'reel': 80, 'carousel': 80}[fmt]
    return page(fmt, f'''<div class="c" style="padding:0 {pad}px">
<div class="sand" style="font-size:{28*k}px;margin-bottom:26px">حديث صحيح{(' · ' + e(part)) if part else ''}</div>
<div class="hadith" style="font-size:{fs}px">{('<span class="sand">' + lead(h) + '</span>') if (lead(h) and h['text'].startswith(t[:30])) else ''}{e(t)}</div>
<div class="rule" style="width:60%;margin:34px 0 22px"></div>
<div class="sand" style="font-size:{30*k}px;line-height:1.7">{e(takhrij_line(h))}<br><span class="gold">{e(grade_line(h))}</span></div></div>''' + chrome(fmt))

def history_card(fmt, r):
    k = _k(fmt)
    return page(fmt, f'''<div class="c" style="padding:0 160px">
<div class="tag" style="font-size:{30*k}px;margin-bottom:30px">رواية تاريخية — مش حديث</div>
<div class="hadith" style="font-size:{_hfont(r["text"], "long" if fmt=="long" else "reel")}px">{e(r["text"])}</div>
<div class="sand" style="font-size:{28*k}px;margin-top:30px">{e(r["book"])} · ج{e(str(r["juz"]))} ص{e(str(r["page"]))}</div></div>''' + chrome(fmt))

def ayah_card(fmt, a):
    k = _k(fmt)
    return page(fmt, f'''<div class="c" style="padding:0 160px">
<div class="hadith gold" style="font-size:{60*k}px">﴿{e(a["text"])}﴾</div>
<div class="sand" style="font-size:{30*k}px;margin-top:30px">سورة {e(a["surah_name"])} · الآية {e(str(a["ayah"]))}</div>
<div class="sand" style="font-size:{24*k}px;margin-top:12px">التلاوة: {e(a["reciter"])}</div></div>''' + chrome(fmt))

def not_sahih_card(fmt, item):
    """فقرة «مشهور بس مش صحيح»: «لا يصح» واضحة + حكم المحدّث بالاسم والمصدر."""
    k = _k(fmt)
    return page(fmt, f'''<div class="c" style="padding:0 140px">
<div style="font-size:{96*k}px;font-weight:700;color:#C0533F;border:4px solid #C0533F;padding:0 40px;margin-bottom:30px">لا يصح</div>
<div class="hadith" style="font-size:{44*k}px;opacity:.8;text-decoration:line-through;text-decoration-color:#C0533F">{e(item["text"])}</div>
<div class="sand" style="font-size:{30*k}px;margin-top:30px">{e(item["graded_by"])}: {e(item["grade"])} — {e(item["grade_ref"])}</div></div>''' + chrome(fmt))

def closing(fmt, sources):
    k = _k(fmt)
    src = '<br>'.join(e(s) for s in sources[:6])
    return page(fmt, f'''<div class="c" style="padding:0 140px">
<div class="gold" style="font-size:{100*k}px;font-weight:700">وَاللَّهُ أَعْلَمُ</div>
<div class="rule" style="width:{480*k}px;margin:30px 0"></div>
<div class="sand" style="font-size:{28*k}px;line-height:1.8">المصادر:<br>{src}</div>
<div class="sand" style="font-size:{24*k}px;margin-top:26px">كل التخريجات والروابط في ملف PDF في الوصف</div></div>''' + chrome(fmt))

def thumbnail(title, series, ep, accent=''):
    return page('thumb', f'''<div style="position:absolute;top:36px;right:40px;display:flex;align-items:center;gap:14px">{mark(w=70)}<span class="gold" style="font-size:40px;font-weight:700">الأثر</span></div>
<div style="position:absolute;top:44px;left:40px"><span class="tag" style="font-size:28px">{e(ep)}</span></div>
<div class="c" style="padding:0 80px"><div style="font-size:112px;font-weight:700;line-height:1.25">{e(title)}<br><span class="gold">{e(accent)}</span></div></div>
<div style="position:absolute;bottom:34px;width:100%;text-align:center" class="sand"><span style="font-size:28px">{e(series)}</span></div>''')
