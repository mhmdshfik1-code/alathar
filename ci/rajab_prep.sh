#!/bin/bash
# discovery round 1
set -x
mkdir -p prep_out
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'
curl -sL -A "$UA" -m 60 -o prep_out/license.html 'https://qurancomplex.gov.sa/en/?p=3979'; echo "lic $?"
curl -sL -A "$UA" -m 60 -o prep_out/moratal.html 'https://qurancomplex.gov.sa/en/category/moratal'; echo "mor $?"
curl -sL -A "$UA" -m 60 -o prep_out/moratal_ar.html 'https://qurancomplex.gov.sa/category/moratal'; echo "mor_ar $?"
curl -sL -m 60 -o prep_out/tanzil_9_36.txt 'https://api.alquran.cloud/v1/ayah/9:36/quran-uthmani'
curl -sL -m 60 -o prep_out/qurancom_9_36.json 'https://api.quran.com/api/v4/quran/verses/uthmani?verse_key=9:36'
ls -la prep_out
grep -oE 'href="[^"]+"' prep_out/moratal*.html | sort -u | head -200 > prep_out/links.txt
grep -oiE 'https?://[^"'"'"' ]+\.(mp3|zip)' prep_out/*.html | sort -u > prep_out/mp3s.txt
wc -l prep_out/*.txt
