"""اختبارات على بيانات وهمية (نص تجريبي مش أحاديث)."""
import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from dorar_fetch import parse_blocks
from build_bank import cluster
from grade_rules import grade_ok, grade_bad
from match_script import check
from validate_bank import problems
FIX = '''<div class="hadith">1 - نَصٌّ تَجْرِيبِيٌّ أَوَّلُ لِلِاخْتِبَارِ فَقَطْ</div>
<div class="hadith-info"><span class="info-subtitle">الراوي:</span> راوٍ تجريبي <span class="info-subtitle">المحدث:</span> البخاري
<span class="info-subtitle">المصدر:</span> صحيح البخاري <span class="info-subtitle">الصفحة أو الرقم:</span> 123
<span class="info-subtitle">خلاصة حكم المحدث:</span> [صحيح] <a href="/h/AbCd123?sims=1">مشابه</a></div>'''
def test_parse():
    r = parse_blocks(FIX)[0]
    assert r['text'].startswith('نَصٌّ'), r
    assert r['narrator'] == 'راوٍ تجريبي' and r['book'] == 'صحيح البخاري' and r['number'] == '123'
    assert r['source_url'] == 'https://dorar.net/h/AbCd123'
def test_grades():
    assert grade_ok({'grade': '[صحيح]', 'book': 'صحيح البخاري'})
    assert grade_ok({'grade': 'صحيح', 'book': 'صحيح الجامع'})
    assert not grade_ok({'grade': 'إسناده صحيح', 'book': 'مسند أحمد'})
    assert not grade_ok({'grade': 'حسن صحيح', 'book': 'سنن الترمذي'})
    assert grade_bad({'grade': 'ضعيف', 'book': 'x'}) and not grade_bad({'grade': 'صحيح', 'book': 'x'})
def test_cluster():
    a = {'topic_id': 'T', 'text': 'كلمة واحد اتنين تلاتة اربعة'}
    b = {'topic_id': 'T', 'text': 'كلمة واحد اتنين تلاتة خمسة'}
    c = {'topic_id': 'T', 'text': 'حاجة تانية خالص مختلفة'}
    assert len(cluster([a, b, c])) == 2
BANK = [{'id': 'H0001', 'text': 'نَصٌّ تَجْرِيبِيٌّ أَوَّلُ لِلِاخْتِبَارِ فَقَطْ', 'verified_by_2': {'result': 'مطابق'}}]
def test_match():
    assert check(BANK, 'قال ﷺ: [[H0001]] «نص تجريبي اول للاختبار فقط»') == []
    assert check(BANK, 'قال ﷺ: [[H0001]] «نص تجريبي تاني»')
    assert check(BANK, 'قال رسول الله ﷺ: «نص من الذاكرة طويل كفاية هنا»')
    assert check(BANK, '[[H0009]] «اي حاجة»')
    assert check(BANK, 'كلام عن سنة 2030 هنا', ['2030'])
def test_validate():
    assert problems({'id': 'H0001'})
if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_'): f(); print('PASS', n)
