# جدول الأنماط لـ «النجاح يتعاد» (مؤشر بس). تشغيل: python3 ci/success_patterns.py  — بيقرا آخر ملف json (عدّل التاريخ تحت).
import json,glob,re,statistics as st,sys
sys.path.insert(0,'ci')
from success_repeat import meta_of
D=sys.argv[1] if len(sys.argv)>1 else sorted(glob.glob('متابعة/النجاح_يتعاد/2*.json'))[-1][-15:-5]
d=json.load(open(f'متابعة/النجاح_يتعاد/{D}.json'))
dd=json.load(open(f'متابعة/النجاح_يتعاد/data/{D}.json'))
pub=json.load(open('vault/published.json'))
def iso(s):
    m=re.match(r'PT(?:(\d+)M)?(?:(\d+)S)?',s or '');return int(m[1] or 0)*60+int(m[2] or 0) if m else None
dur={}
for p in dd['posts']:
    if p.get('duration'): dur[p['cid']]=iso(p['duration'])
def strip(s): return re.sub(r'[\u064B-\u0652\u0670]','',s or '')
variants={v['file'] for f in glob.glob('batch/archive/*/plan.json') for v in json.load(open(f)).get('variants_done') or []}  # نسخ «النجاح يتعاد»
rows=[]
for r in d['ranked']:
    m=meta_of(r['cid']); e=json.load(open(m['file']))
    narr=[s['text'] for s in e['segments'] if s.get('type')=='narration']
    hook=strip(narr[0]); last=strip(narr[-1]); kinds=[s['type'] for s in e['segments'] if s['type'] in('hadith','history')]
    rows.append(dict(cid=r['cid'],score=r['score'],hook=hook,last=last,history='history' in kinds,
      count=bool(re.search(r'ثلاث|ستة|ست |سبع|أربع|خمس|اثن|واحد|خطة',hook.replace('واحدا بعد واحد',''))),
      q='؟' in hook, tail=bool(re.search(r'فما (هو|هي|هما)؟|فما الذي|فمن |فأين|فأي|فماذا|فمتى|فهل',hook)), why='لماذا' in hook, rewaya=hook.find('رواية تاريخية')>=0,
      ling=bool(re.search(r'معنى|أي[: ،]|أي |جمع |القصبة|هوامها|أصل الخلة|أولاد العلات|هي معقد',re.split('والدرس|والعبرة',last)[0])),
      action=bool(re.search(r'هذا الأسبوع|اليوم|في وقتها|فلا تؤجل|أصلح|تواضع|تعلم|صل ',last)),
      isnad=bool(re.search(r'نقل \S+( \S+)? عن|وعن قتادة',last)), other='رواية' in last, mathal='مثل' in hook, part=bool(e.get('part')),
      variant=(r['cid'] in variants),
      dur=dur.get(r['cid']), fb=pub['facebook'].get(r['cid'],{}).get('at'), yt=pub['youtube'].get(r['cid'],{}).get('at')))
json.dump(rows,open('/tmp/success_rows.json','w'),ensure_ascii=False,indent=1)
def tab(name,f,rows=rows):
    a=[x['score'] for x in rows if f(x)]; b=[x['score'] for x in rows if not f(x)]
    print(f"| {name} | {len(a)} | {st.median(a) if a else 0:.1f} | {len(b)} | {st.median(b) if b else 0:.1f} |")
print('| النمط | عدد (فيه) | وسيط النقاط | عدد (مش فيه) | وسيط النقاط |')
tab('هوك فيه وعد بعدد/شيء واحد',lambda x:x['count'])
tab('رواية تاريخية (الطبري) بدل حديث',lambda x:x['history'])
tab('هوك بيعلن «رواية تاريخية»',lambda x:x['rewaya'])
tab('هوك بينتهي بسؤال «؟»',lambda x:x['q'])
tab('هوك بينتهي بـ«فما هو/فمن/فأين/فهل؟»',lambda x:x['tail'])
tab('هوك فيه «لماذا؟»',lambda x:x['why'])
tab('سطر الشرح تعريف لغوي لكلمة',lambda x:x['ling'])
tab('ختام فيه فعل صغير محدد',lambda x:x['action'])
tab('شرح فيه نقل عن ناقل («نقل فلان عن فلان»)',lambda x:x['isnad'])
tab('شرح بيذكر رواية تانية للحديث',lambda x:x['other'])
tab('هوك فيه مَثَل نبوي',lambda x:x['mathal'])
tab('جزء من سلسلة «جزء 1/2»',lambda x:x['part'])
tab('نسخة من طابور «النجاح يتعاد»',lambda x:x['variant'])
tab('نزل فيسبوك 06:00–08:59 الكويت',lambda x:6<=int((x['fb'] or 'T00')[11:13])<9)
tab('نزل فيسبوك 12:00–17:59 الكويت',lambda x:12<=int((x['fb'] or 'T00')[11:13])<18)
# البوستات الجديدة بس (اللي ماكانتش في مقارنة الأسبوع اللي فات): علشان تفاعل يوتيوب بينزل مع الوقت والخلط بيطلّع أنماط وهمية
olds=sorted(f for f in glob.glob('متابعة/النجاح_يتعاد/2*.json') if f[-15:-5]<D)
if olds:
    was={r['cid'] for r in json.load(open(olds[-1]))['ranked']}; new=[x for x in rows if x['cid'] not in was]
    print(f'\nالجديد بس: {len(new)} من {len(rows)}')
    tab('جديد: هوك بينتهي بسؤال',lambda x:x['q'],new); tab('جديد: «فما هو/فمن/فأين/فهل؟»',lambda x:x['tail'],new)
    tab('جديد: نسخة من الطابور',lambda x:x['variant'],new); tab('جديد: تعريف لغوي',lambda x:x['ling'],new); tab('جديد: فعل صغير محدد',lambda x:x['action'],new)
for x in rows: print(x['cid'],round(x['score'],2),x['count'],x['history'],x['q'],x['ling'],x['action'],x['dur'],x['fb'],x['yt'],x['hook'][:50])
