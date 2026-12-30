"""اختبار مقارنة الريل النهائي (من غير موديلات): الغلط بيتمسك، والفرق الإملائي بيعدّي."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import final_check as F

S = ['رَحْمَةٌ وَاحِدَةٌ وُضِعَتْ بَيْنَ الْخَلْقِ، فَأَيْنَ الْبَاقِي؟', 'فَكَيْفَ الظَّنُّ بِمِائَةِ رَحْمَةٍ فِي الدَّارِ الْآخِرَةِ؟',
     'يَمْكُثُ سَبْعَ سِنِينَ بَيْنَ النَّاسِ.', 'فَتُبِ الْيَوْمَ إِلَى اللَّهِ مِنْ ذَنْبٍ تَعْرِفُهُ.']
U = lambda: [{'kind': 'narration', 'para': 0, 'text': s} for s in S] + [{'kind': 'closing', 'text': 'والله أعلم.'}]
OK = 'رحمة واحدة وضعت بين الخلق فأين الباقي فكيف الظن بمئة رحمة في الدار الآخرة يمكث سبع سنين بين الناس فتب اليوم إلى الله من ذنب تعرفه والله أعلم'
kinds = lambda heard: [(b['unit'], b['kind']) for b in F.compare(U(), heard)]
assert kinds(OK) == []
for a, b in (('بمئة', 'بماءة'), ('بمئة', 'ب 100'), ('سبع سنين', '7 سنين'), ('ذنب', 'ذمب'), ('الخلق', 'الخلك'), ('واحدة', '1')):
    assert kinds(OK.replace(a, b)) == [], (a, b, kinds(OK.replace(a, b)))
assert kinds(OK.replace('سبع سنين', 'تسع سنين')) == [(2, 'number')]
assert kinds(OK.replace('سبع سنين', '9 سنين')) == [(2, 'number')]
assert kinds(OK.replace('يمكث سبع سنين بين الناس ', '')) == [(2, 'missing')]
assert kinds(OK.replace('فتب اليوم إلى الله من ذنب تعرفه', '')) == [(3, 'missing')]
assert kinds(OK.replace('إلى الله من ذنب ', '')) == [(3, 'missing')]
assert kinds(OK.replace(' والله أعلم', '')) == [(4, 'missing')]
assert F.split_num(73) == [70, 3] and F.split_num(100) == [100] and F.split_num(12) == [2, 10] and F.split_num(1200) == [1000, 200]
# مستمع واحد بس اللي شاف المشكلة = شك مش غلط
say = {F.TURBO: OK.replace('سبع سنين', 'تسع سنين'), F.LARGE: OK}
r, bad = F.speech(U(), 'x', lambda mp4, m: say[m]); assert not bad and len(r['doubt']) == 1
say[F.LARGE] = say[F.TURBO]; assert [b['kind'] for b in F.speech(U(), 'x', lambda mp4, m: say[m])[1]] == ['number']
print('ok')
