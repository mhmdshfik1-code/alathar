# -*- coding: utf-8 -*-
"""بيبني ملفات الحلقات الاحتياطية reserve/RSV-0N.json من السكربتات (episodes_a/b).
الاستخدام (من جذر الريبو): python3 reserve/_build/build.py
- الحديث بالـ id بس، والنص بييجي من bank/hadith.json وقت الرندر.
- الكابشن (RSV-0N.caption.txt) بيتبني من البنك (تخريج + حكم + رابط + تاريخ التحقق + إفصاح الذكاء الاصطناعي).
"""
import json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
from episodes_a import EPISODES as A
from episodes_b import EPISODES as B

ALIAS = {
    'nasa_sunrise': {'scene': 'photo', 'img': 'nasa-sunrise-limb'},
    'nasa_sahara': {'scene': 'photo', 'img': 'nasa-sahara'},
    'nasa_dunes': {'scene': 'photo', 'img': 'nasa-dunes-orbit'},
    'nasa_desert': {'scene': 'photo', 'img': 'nasa-iss-desert'},
    'nasa_sky': {'scene': 'photo', 'img': 'nasa-night-sky'},
    'map_arabia': {'scene': 'map', 'img': 'loc-arabia-1598'},
}
bank = {h['id']: h for h in json.load(open(ROOT / 'bank' / 'hadith.json', encoding='utf-8'))}


def caption(ep):
    lines = [ep['title'], f"{ep['series']} · حلقة خاصة من «الأثر»", '', 'الأحاديث في الحلقة (الصحيحين بس):']
    seen = []
    for s in ep['segments']:
        if s['type'] == 'hadith' and s['id'] not in seen:
            seen.append(s['id']); h = bank[s['id']]
            lines.append(f"• {h['book']} رقم {h['number']} — {h['grade']} ({h['graded_by']}) — المصدر: {h['source_url']} — تاريخ التحقق: {h['verified_on']}")
    lines += ['', 'التخريج الكامل والشرح بالجزء والصفحة في ملف PDF المرفق.',
              'الأسئلة الشرعية: قطاع الإفتاء بوزارة الأوقاف والشؤون الإسلامية.',
              '🤖 الصوت والرسومات معمولة بالذكاء الاصطناعي، والنصوص من المصادر المذكورة.', 'والله أعلم.']
    return '\n'.join(lines)


def main():
    out = ROOT / 'reserve'
    for ep in A + B:
        ep = json.loads(json.dumps(ep, ensure_ascii=False))
        for s in ep['segments']:
            if s.get('scenes'):
                s['scenes'] = [ALIAS.get(x, x) for x in s['scenes']]
        ep = {'id': ep['id'], 'format': 'long', 'title': ep['title'], 'series': ep['series'], 'ep_label': 'حلقة خاصة',
              'evergreen': True, 'reserve': True, 'thumbnail': ep['thumbnail'],
              'segments': [{'type': 'bismillah'}, {'type': 'title'}] + ep['segments']}
        (out / f"{ep['id']}.json").write_text(json.dumps(ep, ensure_ascii=False, indent=1), encoding='utf-8')
        # الكابشن ملف لوحده (فيه أرقام أحاديث وروابط وتواريخ، وفلتر السنين في المراجعة بيرفض أي رقم 4 خانات جوه ملف الحلقة)
        (out / f"{ep['id']}.caption.txt").write_text(caption(ep), encoding='utf-8')
        print(ep['id'], ep['title'])


if __name__ == '__main__':
    main()
