#!/bin/bash
# discovery round 2
mkdir -p prep_out; cd prep_out; rm -f *.html links.txt mp3s.txt
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'
for u in 'https://archive.org/wayback/available?url=qurancomplex.gov.sa/en/?p=3979' 'https://archive.org/wayback/available?url=qurancomplex.gov.sa/en/category/moratal'; do curl -sL -m 60 "$u"; echo; done > wb_avail.txt
curl -sL -m 120 'https://web.archive.org/cdx/search/cdx?url=qurancomplex.gov.sa/*&filter=urlkey:.*009.*mp3.*&limit=300&collapse=urlkey' > cdx_009.txt
curl -sL -m 120 'https://web.archive.org/cdx/search/cdx?url=qurancomplex.gov.sa/*&filter=mimetype:audio/mpeg&limit=400&collapse=urlkey' > cdx_audio.txt
curl -sL -m 120 'https://web.archive.org/cdx/search/cdx?url=qurancomplex.gov.sa/*&filter=urlkey:.*(moratal|p=3979).*&limit=100&collapse=urlkey' > cdx_pages.txt
for h in https://qurancomplex.gov.sa/robots.txt https://qurancomplex.gov.sa/sitemap.xml https://dm.qurancomplex.gov.sa/ https://audio.qurancomplex.gov.sa/ https://download.qurancomplex.gov.sa/ https://quran.ksu.edu.sa/ ; do echo "$h $(curl -s -A "$UA" -o /dev/null -w '%{http_code} %{redirect_url}' -m 20 "$h")"; done > hosts.txt
curl -sL -A "$UA" -m 30 https://qurancomplex.gov.sa/sitemap.xml -o sitemap.xml
wc -l *.txt
