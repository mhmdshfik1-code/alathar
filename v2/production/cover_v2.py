#!/usr/bin/env python3
"""إضاءة كافر الريل: بيفتّح خلفية كافر cine_still.py الغامقة من غير ما يكسّر الألوان.
2026-12-25: النسخة القديمة (autocontrast لكل لون لوحده + رفع تباين متكرر على 8-bit) كانت بتحوّل الخلفية لبقع ملونة.
دلوقتي: معامل إضاءة واحد لكل منطقة (من نسخة مموّهة)، بيتضرب في الألوان التلاتة بنفس القيمة، فاللون والكتابة مابيتغيروش.
الاستخدام: python3 v2/production/cover_v2.py <cover.jpg>   (بيقرا الـ PNG الأصلي جنبه لو موجود)"""
import pathlib, sys
import numpy as np
from PIL import Image, ImageFilter
TARGET, MAX_GAIN = 36, 3.5  # متوسط الإضاءة المطلوب (الأصل ~20)، وأقصى تفتيح


def grade(im, target=TARGET):
    a = np.asarray(im.convert('RGB'), np.float32) / 255
    w, h = im.size
    b = im.convert('L').resize((w // 4, h // 4)).filter(ImageFilter.GaussianBlur(10)).resize((w, h), Image.BICUBIC)
    b = np.clip(np.asarray(b, np.float32) / 255, .02, 1)
    lo, hi, o = .3, 1.0, a
    for _ in range(8):
        g = (lo + hi) / 2
        o = np.clip(a * np.minimum(b ** (g - 1), MAX_GAIN)[..., None], 0, 1)
        lo, hi = (lo, g) if o.mean() * 255 < target else (g, hi)
    return Image.fromarray((o * 255 + .5).astype('uint8'))


if __name__ == '__main__':
    p = pathlib.Path(sys.argv[1]); src = p.with_suffix('.png')
    grade(Image.open(src if src.exists() else p)).save(p, quality=92); print(p)
