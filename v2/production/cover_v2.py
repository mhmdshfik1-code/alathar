#!/usr/bin/env python3
"""كافر v2: كافر v1 (cine_still.py cover) + رفع التباين لحد ≥ 40 (مقياس ci/qa.py = الانحراف المعياري للرمادي).
تباين كافرات v1 = 25 (باهت في الفيد). الاستخدام: python3 v2/production/cover_v2.py <cover.jpg>"""
import sys
from PIL import Image, ImageOps, ImageStat, ImageEnhance
p = sys.argv[1]; im = Image.open(p).convert('RGB')
def sd(x): return ImageStat.Stat(x.convert('L')).stddev[0]
im = ImageOps.autocontrast(im, cutoff=1)
k = 1.0
while sd(im) < 40 and k < 2.2:
    k += 0.1; im = ImageEnhance.Contrast(im).enhance(1.1)
im = ImageEnhance.Brightness(im).enhance(1.08)
im.save(p, quality=92); print(p, 'contrast', round(sd(im)), 'mean', round(ImageStat.Stat(im.convert('L')).mean[0]))
