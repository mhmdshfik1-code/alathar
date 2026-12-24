"""تامبنيل وكاروسيل بنفس شكل v3 السينمائي (مشهد/صورة حقيقية + ذهبي على حبر).
  python3 cine_still.py thumb episode.json out_dir/      ← تامبنيل 1280×720 (حقل "thumbnail": {"title","accent","scene"})
  python3 cine_still.py carousel carousel.json out_dir/  ← 7 شرايح 1080×1350 + كابشن
الكاروسيل: {"id","hadith_id","hook","lesson","scenes":[7 مشاهد اختياري]}. الحديث والشرح من البنك بس."""
import json, sys, html, pathlib, subprocess, tempfile, re
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import design as D
from cinema import Cine, wspan
from render import split_hadith, BANK
import follow as FW
e = html.escape

def still(scene, kw, W, H, overlay, out, t=4.0, seed=7):
    cfg = {'W': W, 'H': H, 'dur': 8.0, 'scene': scene, 'seed': seed, 'overlay': overlay, 'still': t, 't0': 0, 't1': .01, 'stagger': .01, **kw}
    tmp = pathlib.Path(tempfile.mkdtemp()) / 'c.json'; tmp.write_text(json.dumps(cfg, ensure_ascii=False))
    subprocess.run(['node', str(HERE / 'cinema' / 'rec.js'), str(tmp), str(out)], check=True)
    return out

def resolve(sc):
    c = Cine.__new__(Cine); c.credits = []
    name, kw = Cine.scene_kw(c, sc); return name, kw, c.credits

BR = lambda sz: f'<div class="brand" style="bottom:46px;width:100%;justify-content:center">{D.mark(w=sz)}<span class="gold" style="font-family:Amiri;font-weight:700;font-size:{sz*0.7:.0f}px">الأثر</span><span class="sand" style="font-size:24px;margin-right:12px;direction:ltr">@qanatalathar</span></div>'
AI = f'<div class="ai" style="top:40px;width:100%;text-align:center;font-size:22px">{D.AI_LABEL}</div>'
SHOW = '<style>.w{opacity:1!important;transform:none!important;filter:none!important}.fade{opacity:1!important}</style>'

def thumb(ep, out_dir):
    t = ep.get('thumbnail', {}); name, kw, cr = resolve(t.get('scene', 'geometric'))
    ov = SHOW + (f'<div style="position:absolute;top:34px;right:40px;display:flex;align-items:center;gap:14px">{D.mark(w=70)}<span class="gold" style="font-family:Amiri;font-weight:700;font-size:42px">الأثر</span></div>'
          f'<div style="position:absolute;top:44px;left:40px"><span class="tag" style="font-size:28px;background:rgba(11,14,19,.6)">{e(ep.get("ep_label",""))}</span></div>'
          f'<div class="c" style="padding:0 70px"><div class="big" style="font-size:118px;line-height:1.22">{e(t.get("title", ep["title"]))}<br><span class="hl">{e(t.get("accent",""))}</span></div></div>'
          f'<div style="position:absolute;bottom:30px;width:100%;text-align:center" class="sand"><span style="font-size:30px">{e(ep.get("series",""))}</span></div>')
    out = pathlib.Path(out_dir) / f'{ep["id"]}-thumb.png'; still(name, kw, 1280, 720, ov, out); print(out); return out

def cover(ep, out_dir):
    """كافر الريل 1080×1920 (🔒 طلب محمد 2026-11-29: كافر احترافي لكل ريل). العنوان كبير في النص (منطقة قص الجريد 3:4)،
    وتحته أول جملة من الهوك، ومن غير أي نص جديد (كله من ملف الحلقة اللي عدّى المراجعات)."""
    t = ep.get('thumbnail', {}); name, kw, cr = resolve(t.get('scene', 'manuscript'))
    hook = re.split(r'(?<=[.؟!])\s', (ep.get('hook') or '').strip())[0] if ep.get('hook') else ''
    hook = re.sub(r'\s*رَوَاهُ\s+\S+\.?$', '', hook)
    tl = t.get('title', ep['title'])
    if ep.get('engine') == 'v3':  # الفريق v3 (§16): الغلاف 3 كلمات بالكتير ومن غير تكرار العنوان أو الهوك
        tl, hook = ep['cover_text'], ''
    fs = 150 if len(tl) <= 16 else 124 if len(tl) <= 24 else 104
    if ep.get('engine') == 'v3':  # الكلمات القليلة لازم تتقرا والكافر صغير في الفيد (الطول من غير التشكيل)
        n = len(re.sub(r'[\u064B-\u0652\u0670]', '', tl)); fs = 230 if n <= 10 else 180 if n <= 15 else 140
    ov = SHOW + (f'<div style="position:absolute;inset:0;background:radial-gradient(ellipse at 50% 48%,rgba(11,14,19,.30),rgba(11,14,19,.78) 70%)"></div>'
          f'<div style="position:absolute;top:300px;width:100%;display:flex;justify-content:center;align-items:center;gap:16px">{D.mark(w=84)}<span class="gold" style="font-family:Amiri;font-weight:700;font-size:58px">الأثر</span></div>'
          f'<div class="c" style="padding:0 80px"><div class="tag" style="font-size:34px;margin-bottom:40px;background:rgba(11,14,19,.65)">{e(ep.get("series","حديث صحيح"))}</div>'
          f'<div class="big" style="font-size:{fs}px;line-height:1.3;text-shadow:0 4px 28px rgba(0,0,0,.85)">{e(tl)}</div>'
          + (f'<div class="rule" style="width:46%;margin:44px auto 34px"></div><div style="font-size:52px;line-height:1.6;color:#f3ead6;text-shadow:0 3px 18px rgba(0,0,0,.9)">{e(hook)}</div>' if hook else '') +
          f'</div><div style="position:absolute;bottom:330px;width:100%;text-align:center"><span class="gold" style="font-size:36px;background:rgba(11,14,19,.6);padding:8px 26px;border-radius:12px">حديث صحيح · بالتخريج</span></div>' + AI)
    out = pathlib.Path(out_dir) / f'{ep["id"]}-cover.jpg'; png = out.with_suffix('.png')
    still(name, kw, 1080, 1920, ov, png)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(png), '-q:v', '2', str(out)], check=True); print(out); return out

def carousel(c, out_dir):
    bank = {r['id']: r for r in json.load(open(c.get('bank', BANK)))}
    h = bank[c['hadith_id']]; s = h.get('sharh') or {}
    if (h.get('verified_by_2') or {}).get('result') != 'مطابق': raise SystemExit('المراجعة التانية مش «مطابق» — الكاروسيل يتوقف')
    if not s.get('excerpt'): raise SystemExit('مفيش شرح معتمد في البنك — الكاروسيل يتوقف')
    parts = split_hadith(h['text'], 330)
    if len(parts) > 2: raise SystemExit('الحديث أطول من شريحتين — يتعمل ريل أو يتختار حديث تاني')
    sc = c.get('scenes') or ['night_desert', 'manuscript', 'manuscript', 'geometric', 'manuscript', 'stars', 'dawn_dunes']
    lead = D.lead(h).strip()
    def card(p, lab, first):
        fs = D._hfont(p, 'carousel') + 6
        return (f'<div class="c" style="padding:0 70px"><div class="panel" style="padding:46px 50px">'
                f'<div class="sand" style="font-size:28px;margin-bottom:20px">حديث صحيح{(" · " + lab) if lab else ""}</div>'
                f'<div class="hadith" style="font-size:{fs}px">{("<span class=sand>" + lead + "</span> ") if (first and lead) else ""}{e(p)}</div>'
                f'<div class="rule" style="width:70%;margin:26px auto 16px"></div><div class="sand" style="font-size:28px;line-height:1.7">{e(D.takhrij_line(h))}<br><span class="gold">{e(D.grade_line(h))}</span></div></div></div>')
    slides = [f'<div class="c" style="padding:0 80px"><div class="gold" style="font-family:Amiri;font-size:44px;margin-bottom:56px">بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ</div><div class="big" style="font-size:92px;line-height:1.35">{e(c["hook"])}</div><div class="sand" style="font-size:32px;margin-top:60px">اسحب ←</div></div>']
    slides += [card(p, f'{i+1}/{len(parts)}' if len(parts) > 1 else '', i == 0) for i, p in enumerate(parts)]
    slides.append(f'<div class="c" style="padding:0 90px"><div class="tag" style="font-size:30px;margin-bottom:30px">التخريج</div><div class="big" style="font-size:52px;line-height:1.9">{e(h["book"])}<br>رقم {e(str(h["number"]))}<br><span class="sand" style="font-size:36px">{e(D.narrator_line(h))}</span></div><div class="rule" style="width:60%;margin:30px 0"></div><div class="gold" style="font-family:Amiri;font-size:46px">{e(D.grade_line(h))}</div></div>')
    ex = s['excerpt']
    if len(ex) > 420:
        cut = max(ex.rfind(ch, 0, 420) for ch in '.؟!'); cut = cut + 1 if cut > 150 else max(ex.rfind(ch, 0, 420) for ch in '،؛ '); ex = ex[:cut].rstrip(' ،؛') + ' … (مختصر، والنص كامل في ملف PDF)'
    if not ex.rstrip().endswith(('.', '؟', '!', '»', ')', '…')):  # المقتطف واقف في نص جملة
        cut = max(ex.rfind(ch) for ch in '.؟!،'); ex = (ex[:cut] if cut > len(ex) * 0.5 else ex.rstrip()) + ' …'
    fs = 46 if len(ex) < 160 else 40 if len(ex) < 300 else 34
    slides.append(f'<div class="c" style="padding:0 70px"><div class="panel" style="padding:44px 48px"><div class="tag" style="font-size:30px;margin-bottom:26px">الشرح</div><div class="hadith" style="font-size:{fs}px">{e(ex)}</div><div class="sand" style="font-size:28px;margin-top:22px">{e(s.get("book",""))} · {e(s.get("author",""))} · ج{e(str(s.get("juz","")))} ص{e(str(s.get("page","")))}</div></div></div>')
    slides.append(f'<div class="c" style="padding:0 90px"><div class="big" style="font-size:68px;line-height:1.5">{e(c["lesson"])}</div></div>')
    slides.append(f'<div class="c" style="padding:0 90px">{D.mark(w=200)}<div class="big hl" style="font-size:110px;margin-top:20px">احْفَظْهُ</div><div class="big" style="font-size:46px;line-height:1.7">وَانْشُرْهُ لِمَنْ تُحِبُّ</div><div style="font-size:30px;margin-top:20px;color:#efe6d2;background:rgba(11,14,19,.55);padding:6px 18px;border-radius:10px;display:inline-block">تاريخ التحقق: {e(h.get("verified_on",""))} · المصدر في الوصف</div><div class="gold" style="font-family:Amiri;font-size:44px;margin-top:36px">وَاللَّهُ أَعْلَمُ</div></div>')
    if len(slides) < 7 and c.get('word'):  # معنى كلمة غريبة في الحديث (من الشرح المعتمد)
        slides.insert(3, f'<div class="c" style="padding:0 90px"><div class="tag" style="font-size:30px;margin-bottom:30px">مَعْنَى الْكَلِمَةِ</div><div class="big hl" style="font-size:120px">{e(c["word"])}</div><div class="big" style="font-size:58px;margin-top:26px">{e(c.get("meaning",""))}</div><div class="sand" style="font-size:26px;margin-top:26px">{e(s.get("book",""))}</div></div>')
    if len(slides) < 7 and c.get('reflect'):  # سطر تأمل من معنى الشرح (مش اقتباس)
        slides.insert(-2, f'<div class="c" style="padding:0 90px"><div class="big" style="font-size:76px;line-height:1.55;white-space:pre-line">{e(c["reflect"])}</div></div>')
    while len(slides) < 7:
        slides.insert(-2, '<div class="c" style="padding:0 90px"><div class="big hl" style="font-size:88px">الصَّحِيحُ فَقَطْ</div><div class="sand" style="font-size:38px;margin-top:20px">بالنص والتخريج والحكم واسم المحدّث</div></div>')
    out = pathlib.Path(out_dir); out.mkdir(parents=True, exist_ok=True); credits = []
    for i, sl in enumerate(slides[:7]):
        name, kw, cr = resolve(sc[i] if i < len(sc) else 'geometric'); credits += cr
        still(name, kw, 1080, 1350, SHOW + sl + AI + BR(52), out / f'{c["id"]}-{i+1}.png', seed=11 + i)
    src = h.get('dorar_url') or h['source_url']
    cap = (f'{c["hook"]}\n\n{D.takhrij_line(h)}\n{D.grade_line(h)}\nالمصدر: {src}\nتاريخ التحقق: {h.get("verified_on","")}\n'
           + (('صور: ' + ' · '.join(r[0] for r in credits) + '\n') if credits else '') + ((c['cta'] + '\n') if c.get('cta') else '') + f'\n{FW.caption_line(c)}\n\n{D.AI_LABEL}\nوالله أعلم\n\n#الأثر #حديث_صحيح ' + c.get('tag', '#أشراط_الساعة'))
    (out / f'{c["id"]}-caption.txt').write_text(cap); print(out)

def question(c, out_dir):
    """ستوري «سؤال اليوم»: صورتين 1080×1920 (السؤال، وبعده الإجابة). الإجابة من نص الحديث نفسه، والتخريج تحت."""
    bank = {r['id']: r for r in json.load(open(c.get('bank', BANK)))}
    h = bank[c['hadith_id']]
    if (h.get('verified_by_2') or {}).get('result') != 'مطابق': raise SystemExit('المراجعة التانية مش «مطابق» — السؤال يتوقف')
    out = pathlib.Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    q = (f'<div class="c" style="padding:0 90px"><div class="tag" style="font-size:36px;margin-bottom:50px">سُؤَالُ الْيَوْمِ</div>'
         f'<div class="big" style="font-size:88px;line-height:1.5">{e(c["question"])}</div>'
         f'<div class="sand" style="font-size:36px;margin-top:70px">فَكِّرْ… وَالْإِجَابَةُ فِي الْقِصَّةِ التَّالِيَةِ</div></div>')
    a = (f'<div class="c" style="padding:0 90px"><div class="tag" style="font-size:36px;margin-bottom:50px">الْإِجَابَةُ</div>'
         f'<div class="big hl" style="font-size:80px;line-height:1.5">{e(c["answer"])}</div>'
         f'<div class="rule" style="width:60%;margin:50px 0 30px"></div>'
         f'<div style="font-size:32px;line-height:1.8;color:#efe6d2">{e(D.takhrij_line(h))}<br>{e(D.grade_line(h))}</div></div>')
    for k, ov in (('q', q), ('a', a)):
        name, kw, _ = resolve('night_desert' if k == 'q' else 'dawn_dunes')
        still(name, kw, 1080, 1920, SHOW + ov + AI + BR(56), out / f'{c["id"]}-{k}.png', seed=31)
    print(out)

if __name__ == '__main__':
    a = sys.argv[1:]
    {'thumb': lambda: thumb(json.load(open(a[1])), a[2]), 'cover': lambda: cover(json.load(open(a[1])), a[2]), 'carousel': lambda: carousel(json.load(open(a[1])), a[2]), 'question': lambda: question(json.load(open(a[1])), a[2])}[a[0]]()
