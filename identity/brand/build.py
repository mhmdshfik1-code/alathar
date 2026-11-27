import sys; sys.path.insert(0,'.')
from mark import mark
import os
OUT='/mnt/project-files/identity/brand/'
os.makedirs(OUT,exist_ok=True)
INK,NIGHT,GOLD,IVORY,SAND='#0B0E13','#151B24','#C9A35E','#EDE4D3','#9C8B70'
base=f'''<html dir="rtl"><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{background:{INK};color:{IVORY};font-family:'Amiri',serif;overflow:hidden}}
.bg{{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 40%, {NIGHT} 0%, {INK} 70%)}}
.grain{{position:absolute;inset:0;opacity:.025;background-image:repeating-linear-gradient(45deg,#fff 0 1px,transparent 1px 3px)}}
.c{{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center}}
.word{{font-family:'Amiri';font-weight:700;color:{GOLD}}}
.sub{{font-family:'Noto Naskh Arabic';color:{SAND}}}
.ph{{border:2px dashed {SAND};color:{SAND};font-family:'Noto Naskh Arabic';display:flex;align-items:center;justify-content:center;text-align:center}}
.rule{{height:2px;background:linear-gradient(90deg,transparent,{GOLD},transparent)}}
</style></head><body>'''
def page(w,h,inner): return base+f'<div style="position:relative;width:{w}px;height:{h}px"><div class="bg"></div><div class="grain"></div>{inner}</div></body></html>'
D={}
# 1 logo mark transparent svg files
open(OUT+'logo-mark-gold.svg','w').write(mark())
open(OUT+'logo-mark-ivory.svg','w').write(mark(IVORY,IVORY))
open(OUT+'logo-mark-dark.svg','w').write(mark(INK,INK))
# lockup
D['logo-lockup']=(1600,900,f'<div class="c">{mark(w=360)}<div class="word" style="font-size:190px;line-height:1.1;margin-top:10px">الأثر</div><div class="rule" style="width:520px;margin:18px 0"></div><div class="sub" style="font-size:44px">أشراط الساعة · الملاحم · التاريخ الإسلامي</div></div>')
D['profile-1080']=(1080,1080,f'<div class="c" style="border-radius:0">{mark(w=560)}</div>')
D['profile-with-word-1080']=(1080,1080,f'<div class="c">{mark(w=420)}<div class="word" style="font-size:150px;line-height:1.1">الأثر</div></div>')
# youtube banner, safe area 1546x423 centered
D['youtube-banner-2560x1440']=(2560,1440,f'<div class="c"><div style="display:flex;align-items:center;gap:50px;direction:rtl">{mark(w=300)}<div><div class="word" style="font-size:200px;line-height:1">الأثر</div><div class="sub" style="font-size:46px;margin-top:10px">أشراط الساعة والملاحم والتاريخ الإسلامي · من الصحيح فقط</div></div></div></div>')
D['facebook-cover-1640x624']=(1640,624,f'<div class="c"><div style="display:flex;align-items:center;gap:40px">{mark(w=220)}<div><div class="word" style="font-size:150px;line-height:1">الأثر</div><div class="sub" style="font-size:36px;margin-top:8px">أشراط الساعة والملاحم والتاريخ الإسلامي · من الصحيح فقط</div></div></div></div>')
D['x-header-1500x500']=(1500,500,f'<div class="c"><div style="display:flex;align-items:center;gap:36px">{mark(w=190)}<div><div class="word" style="font-size:130px;line-height:1">الأثر</div><div class="sub" style="font-size:32px;margin-top:6px">من الصحيح فقط · والله أعلم</div></div></div></div>')
# sample templates (placeholders only, no hadith text)
D['template-thumbnail-1280x720']=(1280,720,f'<div style="position:absolute;top:36px;right:40px;display:flex;align-items:center;gap:14px">{mark(w=70)}<span class="word" style="font-size:40px">الأثر</span></div><div style="position:absolute;top:44px;left:40px" class="sub"><span style="font-size:30px;border:1px solid {GOLD};padding:4px 18px;color:{GOLD}">الحلقة ٣ من ١٠</span></div><div class="c" style="padding:0 80px"><div class="word" style="font-size:118px;line-height:1.25;text-align:center;color:{IVORY}">عنوان الحلقة<br><span style="color:{GOLD}">في سطرين</span></div></div><div style="position:absolute;bottom:34px;width:100%;text-align:center" class="sub"><span style="font-size:28px">أشراط الساعة الصغرى</span></div>')
D['template-carousel-cover-1080x1350']=(1080,1350,f'<div class="c" style="padding:90px"><div class="sub" style="font-size:40px;color:{GOLD}">بسم الله الرحمن الرحيم</div><div class="rule" style="width:420px;margin:40px 0"></div><div class="ph" style="width:860px;height:560px;font-size:44px;line-height:1.7">[نص الحديث كاملاً مشكولاً<br>من بنك الأحاديث فقط]</div><div class="sub" style="font-size:34px;margin-top:40px">[التخريج: الكتاب · رقم الحديث · الحكم واسم المحدّث]</div></div><div style="position:absolute;bottom:50px;width:100%;display:flex;justify-content:center;align-items:center;gap:14px">{mark(w=60)}<span class="word" style="font-size:40px">الأثر</span><span class="sub" style="font-size:26px;margin-right:16px">@qanatalathar</span></div>')
D['template-reel-cover-1080x1920']=(1080,1920,f'<div style="position:absolute;top:120px;width:100%;display:flex;justify-content:center;align-items:center;gap:16px">{mark(w=80)}<span class="word" style="font-size:52px">الأثر</span></div><div class="c" style="padding:0 90px"><div class="sub" style="font-size:44px;color:{GOLD};margin-bottom:30px">علامة اليوم</div><div class="word" style="font-size:120px;line-height:1.3;text-align:center;color:{IVORY}">عنوان الريل<br>في سطرين</div></div><div style="position:absolute;bottom:260px;width:100%;text-align:center" class="sub"><span style="font-size:30px">محتوى مُعدّ بالذكاء الاصطناعي · المصدر في الوصف</span></div>')
D['transfer-post-1080x1350']=(1080,1350,f'<div class="c" style="padding:100px;text-align:center"><div class="sub" style="font-size:42px">«خلف القصة» تبدأ من جديد</div><div class="rule" style="width:420px;margin:44px 0"></div>{mark(w=300)}<div class="word" style="font-size:170px;line-height:1.15">الأثر</div><div class="sub" style="font-size:40px;line-height:1.7;margin-top:20px;color:{IVORY}">أشراط الساعة والملاحم والتاريخ الإسلامي<br>من الأحاديث الصحيحة فقط</div><div style="margin-top:60px;font-family:Noto Naskh Arabic;font-size:58px;color:{GOLD};direction:ltr">@qanatalathar</div><div class="sub" style="font-size:32px;margin-top:14px">على كل المنصات</div></div>')

import json
os.makedirs('html',exist_ok=True)
jobs=[]
for name,(w,h,inner) in D.items():
    open(f'html/{name}.html','w').write(page(w,h,inner)); jobs.append([name,w,h])
json.dump(jobs,open('jobs.json','w'))
