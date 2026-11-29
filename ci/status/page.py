#!/usr/bin/env python3
"""صفحة «حالة الأثر — لمجلس الإدارة» (ق-000): بتاخد status.json وتطلّع HTML بالشكل الموحّد.
  python3 ci/status/page.py status.json out.html"""
import html, json, sys

S = json.load(open(sys.argv[1], encoding='utf-8'))
e = lambda x: html.escape('—' if x is None else str(x))
F = S['numbers']['followers']
NAMES = {'youtube': 'يوتيوب', 'facebook': 'فيسبوك', 'instagram': 'إنستجرام', 'tiktok': 'تيك توك', 'threads': 'ثريدز', 'x': 'إكس'}
SEV = {'عالي': 'hi', 'متوسط': 'mid', 'قليل': 'lo'}
fol = ''.join(f'<div class="n"><b>{e(F.get(k))}</b><span>{v}</span></div>' for k, v in NAMES.items())
probs = ''.join(f'<li><span class="sev {SEV.get(p["severity"], "lo")}">{e(p["severity"])}</span> {e(p["what"])}</li>' for p in S['problems']) or '<li>مفيش</li>'
wait = ''.join(f'<li><b>{e(w["what"])}</b><div class="mute">الاختيارات: {e(" / ".join(w["options"]))} · التوصية: {e(w["recommended"])}</div></li>' for w in S['waiting_for_mohamed']) or '<li>مفيش</li>'
decs = ''.join(f'<tr><td>{e(d["id"])}</td><td>{e(d["state"])}</td><td>{e(d["note"])}</td></tr>' for d in S['decisions'])
nxt = ''.join(f'<li>{e(x)}</li>' for x in S['next_24h'])
N = S['numbers']
out = f'''<!DOCTYPE html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>حالة الأثر — لمجلس الإدارة</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;600;700&display=swap" rel="stylesheet">
<style>
/* VOICE: تقرير حالة يومي هادي لمجلس إدارة
   IDEA: ورقة تقرير يومي من مكتب التشغيل
   PICTURE: صف أرقام المتابعين والنشر في أول الشاشة
   COLOUR and TYPE: أبيض، حبر غامق، تيل غامق واحد زي صفحة القرارات؛ IBM Plex Sans Arabic
   LAYOUT: عنوان، الأرقام، المشاكل، مستني محمد، تنفيذ القرارات، اللي جاي */
:root{{color-scheme:light dark;--bg:light-dark(#ffffff,#0d1416);--ink:light-dark(#14161a,#e8eef0);--mute:light-dark(#5b6168,#9aa7ab);--teal:light-dark(#0b5d63,#5fc2c9);--rule:light-dark(#dfe3e6,#24333a);--soft:light-dark(#eef5f5,#13232a);--hi:light-dark(#a3261b,#ff8a7a);--mid:light-dark(#8a5a00,#f2c46b)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.7 "IBM Plex Sans Arabic",Tahoma,sans-serif;overflow-x:clip}}
.band{{padding:clamp(22px,4vw,48px) max(5vw,16px);max-width:1240px;margin:auto}}
h1{{font-size:clamp(30px,5vw,44px);line-height:1.1;margin:0 0 6px;text-wrap:balance}}
h2{{font-size:22px;margin:0 0 12px;border-top:1px solid var(--rule);padding-top:18px}}
.mute{{color:var(--mute);font-size:14px}}
.grid{{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:10px;margin:18px 0}}
.n{{background:var(--soft);border-radius:12px;padding:14px}}.n b{{display:block;font-size:30px;line-height:1.1;color:var(--teal)}}.n span{{font-size:14px;color:var(--mute)}}
.row{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}}
ul{{padding-inline-start:20px;margin:0}}li{{margin:6px 0}}
.sev{{display:inline-block;border-radius:99px;padding:0 10px;font-size:13px;font-weight:600;color:var(--bg);background:var(--mute)}}.sev.hi{{background:var(--hi)}}.sev.mid{{background:var(--mid)}}
table{{border-collapse:collapse;width:100%;font-size:15px}}th,td{{border-bottom:1px solid var(--rule);padding:8px;text-align:start;vertical-align:top}}
@media(max-width:800px){{.grid{{grid-template-columns:repeat(3,minmax(0,1fr))}}.row{{grid-template-columns:1fr}}}}
@media(max-width:600px){{table{{font-size:13px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px}}.stack td{{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em;text-align:start}}.stack td::before{{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;white-space:normal;font-weight:600}}.stack td:empty{{display:none}}}}
</style>
<script>new MutationObserver(()=>{{for(const c of document.querySelectorAll('.stack td:not([data-l])')){{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}}}).observe(document,{{childList:true,subtree:true}})</script>
</head><body>
<div class="band">
<h1>حالة الأثر — لمجلس الإدارة</h1>
<div class="mute">تقرير {e(S["date"])} · آخر 24 ساعة · «—» يعني رقم مش معروف لسه</div>
<h2>الأرقام</h2>
<div class="mute">المتابعين</div>
<div class="grid">{fol}</div>
<div class="row">
<div class="n"><b>{e(N["posts_last_24h"])}</b><span>بوست اتنشر (ريلز + كاروسيل + طويل، كل المنصات)</span></div>
<div class="n"><b>{e(N["publish_failures_last_24h"])}</b><span>نشر فشل</span></div>
<div class="n"><b>{e(N["revenue_kwd"])}</b><span>إيراد (دينار)</span></div>
</div>
<h2>المشاكل</h2><ul>{probs}</ul>
<h2>مستني قرار من محمد</h2><ul>{wait}</ul>
<h2>تنفيذ القرارات</h2>
<table class="stack"><thead><tr><th>القرار</th><th>الحالة</th><th>التفاصيل</th></tr></thead><tbody>{decs}</tbody></table>
<h2>اللي جاي في 24 ساعة</h2><ul>{nxt}</ul>
</div>
<script type="application/json" id="status">
{json.dumps(S, ensure_ascii=False, indent=1).replace("</", "<\\/")}
</script>
</body></html>'''
open(sys.argv[2], 'w', encoding='utf-8').write(out)
