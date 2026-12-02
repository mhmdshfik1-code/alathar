#!/usr/bin/env python3
"""Meta لـ«Athar Publisher»: صفحة فيسبوك «الأثر» + إنستجرام qanatalathar. تطبيق Meta منفصل (مش بتاع حاسب)، وضع التطوير
وصلاحيات Standard (حساباتنا إحنا بس، فمفيش App Review).
التوكنات في vault/meta.enc مشفّرة بنفس ATHAR_VAULT_KEY.
  python3 ci/meta.py link   ← بياخد META_TOKEN (توكن System User أو توكن مستخدم) من البيئة، ويطلّع توكن الصفحة ورقم إنستجرام ويحفظهم
  python3 ci/meta.py whoami ← اسم الصفحة ويوزر إنستجرام
"""
import datetime, json, os, sys, time, pathlib, subprocess, urllib.request, urllib.parse, urllib.error

ROOT = pathlib.Path(__file__).resolve().parent.parent
VAULT = ROOT / 'vault' / 'meta.enc'
G = 'https://graph.facebook.com/v23.0'
PAGE_NAME = 'الأثر'


def _crypt(data: bytes, decrypt=False) -> bytes:
    a = ['openssl', 'enc', '-aes-256-cbc', '-pbkdf2', '-iter', '200000', '-salt', '-pass', 'env:ATHAR_VAULT_KEY']
    if decrypt:
        a.append('-d')
    return subprocess.run(a, input=data, capture_output=True, check=True).stdout


def vault():
    return json.loads(_crypt(VAULT.read_bytes(), decrypt=True)) if VAULT.exists() else {}


def save_vault(d):
    VAULT.parent.mkdir(exist_ok=True); VAULT.write_bytes(_crypt(json.dumps(d).encode()))


def call(method, path, params=None, data=None, headers=None, url=None):
    u = url or (path if path.startswith('http') else f'{G}/{path.lstrip("/")}')
    if params:
        u += ('&' if '?' in u else '?') + urllib.parse.urlencode(params)
    body = data if isinstance(data, (bytes, type(None))) else urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(u, data=body, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=900) as r:
            return json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:
        err = e.read().decode('utf-8', 'replace')
        raise SystemExit(f'Meta {method} {path or url}: {e.code} {err[:400]}')


def link():
    tok = os.environ['META_TOKEN'].strip(); v = vault()
    v.update({k: os.environ[k.upper()] for k in ('app_id', 'app_secret') if os.environ.get(k.upper())})
    if v.get('app_id') and v.get('app_secret'):  # توكن مستخدم قصير ← طويل (60 يوم)؛ توكن الصفحة اللي منه مابيخلصش
        try:
            tok = call('GET', 'oauth/access_token', {'grant_type': 'fb_exchange_token', 'client_id': v['app_id'],
                                                     'client_secret': v['app_secret'], 'fb_exchange_token': tok})['access_token']
        except SystemExit as e:
            print('تبديل التوكن ماشتغلش (غالباً توكن System User — مش محتاج):', str(e)[:200])
    pages = call('GET', 'me/accounts', {'access_token': tok, 'fields': 'id,name,access_token,instagram_business_account{id,username}'})['data']
    pg = next((p for p in pages if p['name'].strip() == PAGE_NAME), None) or (pages[0] if len(pages) == 1 else None)
    if not pg:
        raise SystemExit('صفحة «الأثر» مش باينة في التوكن: ' + ', '.join(p['name'] for p in pages))
    ig = pg.get('instagram_business_account') or {}
    v.update({'user_token': tok, 'page_id': pg['id'], 'page_name': pg['name'], 'page_token': pg['access_token'],
              'ig_id': ig.get('id'), 'ig_username': ig.get('username'), 'linked_at': time.strftime('%Y-%m-%d')})
    save_vault(v); print('اتربط:', pg['name'], '| إنستجرام:', ig.get('username') or 'مش مربوط بالصفحة')
    return v


def whoami():
    v = vault(); p = call('GET', v['page_id'], {'fields': 'name,link', 'access_token': v['page_token']})
    out = {'facebook': p.get('link') or p['name']}
    if v.get('ig_id'):
        out['instagram'] = call('GET', v['ig_id'], {'fields': 'username', 'access_token': v['page_token']})['username']
    print(json.dumps(out, ensure_ascii=False)); return out


def paused():
    """منصات واقفة مؤقتاً (vault/pause.json: {"instagram": "2026-12-02T12:40+00:00"}). 2026-11-30: إنستجرام قيّد الحساب
    (code 4، subcode 2207051 «نحن نقيد بعض الأنشطة») فوقّفنا كل النشر عليه لحد الميعاد — الإعادة بتزوّد التقييد."""
    import datetime as dt
    f = ROOT / 'vault' / 'pause.json'
    if not f.exists():
        return set()
    now = dt.datetime.now(dt.timezone.utc)
    return {k for k, until in json.loads(f.read_text()).items() if dt.datetime.fromisoformat(until) > now}


def linked_kinds():
    try:
        v = vault()
    except Exception:
        return set()
    return {k for k, ok in (('facebook', v.get('page_token')), ('instagram', v.get('ig_id'))) if ok} - paused()


def _rupload(url, path, token):
    data = pathlib.Path(path).read_bytes()
    return call('POST', None, url=url, data=data, headers={'Authorization': f'OAuth {token}', 'offset': '0',
                                                           'file_size': str(len(data)), 'Content-Type': 'application/octet-stream'})


def _ig_wait(cid, tok, limit=600):
    for _ in range(limit // 5):
        s = call('GET', cid, {'fields': 'status_code,status', 'access_token': tok})
        if s.get('status_code') == 'FINISHED':
            return
        if s.get('status_code') in ('ERROR', 'EXPIRED'):
            raise SystemExit(f'إنستجرام رفض الملف: {s}')
        time.sleep(5)
    raise SystemExit('إنستجرام اتأخر في تجهيز الملف')


def _ig_publish(cid, tok, ig):
    _ig_wait(cid, tok)
    t0 = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=30)
    try:
        mid = call('POST', f'{ig}/media_publish', data={'creation_id': cid, 'access_token': tok})['id']
    except SystemExit:
        # 2026-11-30: media_publish رجّع 2207051 والبوست نزل فعلاً — نتأكد قبل ما نعتبره فشل (علشان مايتنشرش مرتين)
        # 2026-12-02: اتكرر وحالة الكونتينر ماكانتش PUBLISHED لسه ساعتها → نستنى شوية، وكمان نشوف آخر بوست على الحساب لو نازل من دقايق
        mid = None
        for _ in range(6):
            if call('GET', cid, {'fields': 'status_code', 'access_token': tok}).get('status_code') == 'PUBLISHED':
                mid = call('GET', f'{ig}/media', {'fields': 'id', 'limit': 1, 'access_token': tok})['data'][0]['id']; break
            last = call('GET', f'{ig}/media', {'fields': 'id,timestamp', 'limit': 1, 'access_token': tok})['data'][:1]
            if last and datetime.datetime.strptime(last[0]['timestamp'], '%Y-%m-%dT%H:%M:%S%z') >= t0:  # نزل بعد محاولتنا = هو ده
                mid = last[0]['id']; break
            time.sleep(10)
        if not mid:
            raise
    return call('GET', mid, {'fields': 'permalink', 'access_token': tok}).get('permalink') or mid


def _retry(fn, tries=3, wait=60):
    """رفع الفيديو على إنستجرام (rupload) بيقع أحياناً بـ ProcessingFailedError وبعدها بيشتغل عادي (اتشاف 2026-11-28): نعيد بكونتينر جديد."""
    for k in range(tries):
        try:
            return fn()
        except SystemExit as e:
            if k == tries - 1:
                raise
            print(f'إنستجرام: محاولة {k + 1} وقعت ({str(e)[:120]}) — هنعيد بعد {wait} ثانية'); time.sleep(wait)


def _small(mp4):
    """نسخة أخف للرفع (الملفات الأكبر من ~110MB إنستجرام بيرفضها كتير). نفس الصورة والصوت، والجودة بتفضل أعلى من اللي إنستجرام بيعرضه."""
    out = pathlib.Path(str(mp4).replace('.mp4', '.ig.mp4'))
    if not out.exists():
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(mp4), '-c:v', 'libx264', '-preset', 'veryfast', '-b:v', '6M', '-maxrate', '8M',
                        '-bufsize', '12M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', str(out)], check=True)
    return out


def ig_reel(mp4, cap, cover=None):
    cu = _page_photo(cover)[1] if cover else None  # كافر الريل: لينك JPEG عام (cover_url)
    try:
        return _retry(lambda: _ig_reel(mp4, cap, cu), tries=2)
    except SystemExit as e:
        print('إنستجرام رفض الملف الأصلي مرتين، هنرفع نسخة أخف:', str(e)[:120])
        return _retry(lambda: _ig_reel(_small(mp4), cap, cu), tries=2)


def _ig_reel(mp4, cap, cover_url=None):
    v = vault(); tok, ig = v['page_token'], v['ig_id']
    d = {'media_type': 'REELS', 'upload_type': 'resumable', 'caption': cap, 'share_to_feed': 'true', 'access_token': tok}
    if cover_url:
        d['cover_url'] = cover_url
    c = call('POST', f'{ig}/media', data=d)
    try:  # إنستجرام بيطلب توكن المستخدم (مستخدم النظام) في الرفع، مش توكن الصفحة
        _rupload(c['uri'], mp4, v.get('user_token') or tok)
    except SystemExit:
        _rupload(c['uri'], mp4, tok)
    return _ig_publish(c['id'], tok, ig)


def _page_photo(png):
    """صورة مش منشورة على الصفحة، علشان ناخد لينك JPEG عام يقراه إنستجرام (إنستجرام مابيقبلش رفع صور مباشر)."""
    v = vault(); tok = v['page_token']
    data, ctype = _multipart({'published': 'false', 'temporary': 'true', 'access_token': tok}, 'source', png)
    pid = call('POST', f"{v['page_id']}/photos", data=data, headers={'Content-Type': ctype})['id']
    src = call('GET', pid, {'fields': 'images', 'access_token': tok})['images'][0]['source']
    return pid, src


def _multipart(fields, fname, path):
    b = '----athar' + str(int(time.time() * 1000)); out = []
    for k, val in fields.items():
        out.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{val}\r\n'.encode())
    p = pathlib.Path(path)
    out.append(f'--{b}\r\nContent-Disposition: form-data; name="{fname}"; filename="{p.name}"\r\nContent-Type: {"image/jpeg" if p.suffix == ".jpg" else "image/png"}\r\n\r\n'.encode())
    out += [p.read_bytes(), f'\r\n--{b}--\r\n'.encode()]
    return b''.join(out), f'multipart/form-data; boundary={b}'


def ig_carousel(pngs, cap):
    v = vault(); tok, ig = v['page_token'], v['ig_id']; kids = []
    for p in pngs:
        _, src = _page_photo(p)
        kids.append(call('POST', f'{ig}/media', data={'image_url': src, 'is_carousel_item': 'true', 'access_token': tok})['id'])
    for k in kids:
        _ig_wait(k, tok)
    c = call('POST', f'{ig}/media', data={'media_type': 'CAROUSEL', 'children': ','.join(kids), 'caption': cap, 'access_token': tok})
    return _ig_publish(c['id'], tok, ig)


def fb_thumb(video_id, img):
    """كافر فيديو/ريل فيسبوك (POST /{video}/thumbnails، is_preferred)."""
    tok = vault()['page_token']
    data, ctype = _multipart({'is_preferred': 'true', 'access_token': tok}, 'source', img)
    return call('POST', f'{video_id}/thumbnails', data=data, headers={'Content-Type': ctype})


def fb_reel(mp4, desc, cover=None):
    v = vault(); tok, pg = v['page_token'], v['page_id']
    s = call('POST', f'{pg}/video_reels', data={'upload_phase': 'start', 'access_token': tok})
    _rupload(s['upload_url'], mp4, tok)
    call('POST', f'{pg}/video_reels', data={'upload_phase': 'finish', 'video_id': s['video_id'], 'video_state': 'PUBLISHED',
                                             'description': desc, 'access_token': tok})
    if cover:
        try:
            fb_thumb(s['video_id'], cover)
        except SystemExit as e:
            print('⚠️ كافر فيسبوك:', str(e)[:200])
    return f"https://www.facebook.com/reel/{s['video_id']}"


def fb_carousel(pngs, msg):
    v = vault(); tok, pg = v['page_token'], v['page_id']; ids = []
    for p in pngs:
        data, ctype = _multipart({'published': 'false', 'access_token': tok}, 'source', p)
        ids.append(call('POST', f'{pg}/photos', data=data, headers={'Content-Type': ctype})['id'])
    d = {'message': msg, 'access_token': tok}
    d.update({f'attached_media[{i}]': json.dumps({'media_fbid': x}) for i, x in enumerate(ids)})
    pid = call('POST', f'{pg}/feed', data=d)['id']
    return call('GET', pid, {'fields': 'permalink_url', 'access_token': tok}).get('permalink_url') or pid


def check():
    v = vault(); call('GET', 'oauth/access_token', {'client_id': v['app_id'], 'client_secret': v['app_secret'], 'grant_type': 'client_credentials'})
    print('بيانات تطبيق Meta سليمة:', v['app_id'])



# ===== ستوريز (24 ساعة) =====
def ig_story(path):
    return _retry(lambda: _ig_story(path)) if str(path).endswith('.mp4') else _ig_story(path)


def _ig_story(path):
    v = vault(); tok, ig = v['page_token'], v['ig_id']
    if str(path).endswith('.mp4'):
        c = call('POST', f'{ig}/media', data={'media_type': 'STORIES', 'upload_type': 'resumable', 'access_token': tok})
        _rupload(c['uri'], path, v.get('user_token') or tok)
    else:
        _, src = _page_photo(path)
        c = call('POST', f'{ig}/media', data={'media_type': 'STORIES', 'image_url': src, 'access_token': tok})
    _ig_publish(c['id'], tok, ig)
    return c['id']


def fb_story(path):
    v = vault(); tok, pg = v['page_token'], v['page_id']
    if str(path).endswith('.mp4'):
        s = call('POST', f'{pg}/video_stories', data={'upload_phase': 'start', 'access_token': tok})
        _rupload(s['upload_url'], path, tok)
        r = call('POST', f'{pg}/video_stories', data={'upload_phase': 'finish', 'video_id': s['video_id'], 'access_token': tok})
    else:
        data, ctype = _multipart({'published': 'false', 'access_token': tok}, 'source', path)
        pid = call('POST', f'{pg}/photos', data=data, headers={'Content-Type': ctype})['id']
        r = call('POST', f'{pg}/photo_stories', data={'photo_id': pid, 'access_token': tok})
    return r.get('post_id') or r.get('id') or str(r)

if __name__ == '__main__':
    {'link': link, 'whoami': whoami, 'check': check}[sys.argv[1]]()
