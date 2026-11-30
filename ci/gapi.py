#!/usr/bin/env python3
"""جوجل لـ«Athar Publisher»: ربط مرة واحدة (Device flow) + درايف + يوتيوب. من غير أي مكتبة برّه بايثون.
السر الوحيد في GitHub Secrets: ATHAR_VAULT_KEY. وvault/google.enc فيه (client_id, client_secret, refresh_token) مشفّرين بيه
(AES-256 + PBKDF2). من غير السر ده الملف مالوش لازمة.
  python3 ci/gapi.py link youtube|drive ← يطلع كود وموقع الموافقة، ويستنى محمد يوافق، ويحفظ التوكن مشفّر
  python3 ci/gapi.py whoami          ← يتأكد إن الربط شغال (اسم قناة يوتيوب)
"""
import json, os, sys, time, pathlib, subprocess, urllib.request, urllib.parse, urllib.error, mimetypes

ROOT = pathlib.Path(__file__).resolve().parent.parent
VAULT = ROOT / 'vault' / 'google.enc'
# جوجل مابتسمحش بيوتيوب ودرايف في نفس كود الـ Device flow، فكل واحد ليه توكن
SCOPES = {'youtube': 'https://www.googleapis.com/auth/youtube', 'drive': 'https://www.googleapis.com/auth/drive.file'}
TOKEN_URL = 'https://oauth2.googleapis.com/token'


def _post(url, data, headers=None):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode(), headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read() or b'{}') | {'_status': e.code}


def _vault():
    return json.loads(_crypt(VAULT.read_bytes(), decrypt=True)) if VAULT.exists() else {}


def _cid():
    v = _vault()
    return v.get('client_id') or os.environ['GOOGLE_CLIENT_ID'], v.get('client_secret') or os.environ['GOOGLE_CLIENT_SECRET']


def save_vault(data):
    VAULT.parent.mkdir(exist_ok=True)
    VAULT.write_bytes(_crypt(json.dumps(data).encode()))


def _crypt(data: bytes, decrypt=False) -> bytes:
    a = ['openssl', 'enc', '-aes-256-cbc', '-pbkdf2', '-iter', '200000', '-salt', '-pass', 'env:ATHAR_VAULT_KEY']
    if decrypt:
        a.append('-d')
    return subprocess.run(a, input=data, capture_output=True, check=True).stdout


def link(kind, summary=None):
    cid, sec = _cid()
    d = _post('https://oauth2.googleapis.com/device/code', {'client_id': cid, 'scope': SCOPES[kind]})
    if 'user_code' not in d:
        raise SystemExit(f'Google رفض طلب الربط: {d}')
    msg = f"افتح {d['verification_url']} واكتب الكود: {d['user_code']}"
    print('LINK_CODE', d['user_code'], d['verification_url'], flush=True)
    if summary:
        open(summary, 'a').write(f'### {msg}\n')
    end = time.time() + min(d.get('expires_in', 1800), 1700)
    while time.time() < end:
        time.sleep(max(5, d.get('interval', 5)))
        t = _post(TOKEN_URL, {'client_id': cid, 'client_secret': sec, 'device_code': d['device_code'],
                              'grant_type': 'urn:ietf:params:oauth:grant-type:device_code'})
        if 'refresh_token' in t:
            v = _vault(); v.update(client_id=cid, client_secret=sec)
            v.setdefault('tokens', {})[kind] = {'refresh_token': t['refresh_token'], 'linked_at': time.strftime('%Y-%m-%d')}
            save_vault(v)
            print('LINKED', t.get('scope', ''))
            return
        if t.get('error') not in ('authorization_pending', 'slow_down'):
            raise SystemExit(f'الربط وقف: {t}')
    raise SystemExit('الكود خلص وقته من غير موافقة')


_tok = {}


def access_token(kind='drive'):
    c = _tok.setdefault(kind, {})
    if c.get('exp', 0) > time.time() + 60:
        return c['t']
    cid, sec = _cid()
    rt = _vault()['tokens'][kind]['refresh_token']
    t = _post(TOKEN_URL, {'client_id': cid, 'client_secret': sec, 'refresh_token': rt, 'grant_type': 'refresh_token'})
    if 'access_token' not in t:
        raise SystemExit(f'التوكن مارجعش (محتاج ربط تاني؟): {t}')
    c.update(t=t['access_token'], exp=time.time() + t.get('expires_in', 3600))
    return c['t']


def _kind(url):
    return 'youtube' if 'youtube' in url else 'drive'


def api(method, url, body=None, headers=None, raw=None):
    h = {'Authorization': f'Bearer {access_token(_kind(url))}', **(headers or {})}
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    if body is not None and raw is None:
        h['Content-Type'] = 'application/json; charset=UTF-8'
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    with urllib.request.urlopen(req, timeout=600) as r:
        txt = r.read()
        return (json.loads(txt) if txt else {}), r.headers


def resumable(init_url, meta, path):
    """رفع على أجزاء (8MB) علشان الملفات الكبيرة (الحلقة الطويلة ممكن توصل 1GB)."""
    size = os.path.getsize(path); mime = mimetypes.guess_type(str(path))[0] or 'application/octet-stream'
    _, hd = api('POST', init_url, meta, {'X-Upload-Content-Type': mime, 'X-Upload-Content-Length': str(size)})
    loc = hd['Location']; chunk = 8 * 1024 * 1024; off = 0
    with open(path, 'rb') as f:
        while off < size:
            buf = f.read(chunk); end = off + len(buf) - 1
            req = urllib.request.Request(loc, data=buf, method='PUT', headers={
                'Authorization': f'Bearer {access_token(_kind(init_url))}', 'Content-Length': str(len(buf)),
                'Content-Range': f'bytes {off}-{end}/{size}'})
            try:
                with urllib.request.urlopen(req, timeout=600) as r:
                    return json.loads(r.read())
            except urllib.error.HTTPError as e:
                if e.code != 308:
                    raise SystemExit(f'الرفع وقع {e.code}: {e.read()[:300]}')
            off = end + 1


# ===== درايف =====
DRIVE = 'https://www.googleapis.com/drive/v3/files'


def drive_folder(name, parent=None):
    q = f"name = '{name}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
    if parent:
        q += f" and '{parent}' in parents"
    r, _ = api('GET', DRIVE + '?' + urllib.parse.urlencode({'q': q, 'fields': 'files(id,name,webViewLink)'}))
    if r.get('files'):
        return r['files'][0]
    meta = {'name': name, 'mimeType': 'application/vnd.google-apps.folder', **({'parents': [parent]} if parent else {})}
    r, _ = api('POST', DRIVE + '?fields=id,name,webViewLink', meta)
    return r


def drive_upload(path, parent):
    path = pathlib.Path(path)
    q = f"name = '{path.name}' and '{parent}' in parents and trashed = false"
    r, _ = api('GET', DRIVE + '?' + urllib.parse.urlencode({'q': q, 'fields': 'files(id)'}))
    if r.get('files'):
        return r['files'][0]  # اترفع قبل كده (إعادة تشغيل) — مفيش تكرار
    return resumable('https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&fields=id,name',
                     {'name': path.name, 'parents': [parent]}, path)


def drive_public_link(path, parent):
    """يرفع الملف (لو مش مرفوع) ويفتحه للقراية بالرابط — لـ PDF التخريجات (هدية المتابع، بند 1.3)."""
    f = drive_upload(path, parent)
    api('POST', f"{DRIVE}/{f['id']}/permissions", {'role': 'reader', 'type': 'anyone'})
    return f"https://drive.google.com/file/d/{f['id']}/view"


# ===== يوتيوب =====
def youtube_upload(path, title, description, privacy='private', publish_at=None, tags=None, short=False):
    status = {'privacyStatus': privacy, 'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': True}
    if publish_at:
        status.update(privacyStatus='private', publishAt=publish_at)
    meta = {'snippet': {'title': title[:100], 'description': description[:4900], 'tags': tags or [],
                        'categoryId': '27', 'defaultLanguage': 'ar', 'defaultAudioLanguage': 'ar'},
            'status': status}
    return resumable('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status',
                     meta, path)


def youtube_thumb(video_id, jpg):
    """كافر الفيديو (thumbnails.set — 50 وحدة كوتا، لحد 2MB). القناة متوثقة فمسموح."""
    try:
        return api('POST', f'https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={video_id}&uploadType=media',
                   raw=pathlib.Path(jpg).read_bytes(), headers={'Content-Type': 'image/jpeg'})[0]
    except urllib.error.HTTPError as e:
        raise SystemExit(f'thumbnails.set {e.code}: {e.read().decode("utf-8", "replace")[:400]}')


def youtube_find(title):
    """آخر 50 رفعة على القناة (كوتا 2 وحدة): لو فيه فيديو بنفس العنوان بالظبط يرجّعه."""
    try:
        ch, _ = api('GET', 'https://www.googleapis.com/youtube/v3/channels?part=contentDetails&mine=true')
        up = ch['items'][0]['contentDetails']['relatedPlaylists']['uploads']
        r, _ = api('GET', f'https://www.googleapis.com/youtube/v3/playlistItems?part=snippet,status&maxResults=50&playlistId={up}')
    except Exception as e:
        print('⚠️ youtube_find:', str(e)[:200]); return None
    for x in r.get('items', []):
        if x['snippet']['title'] == title[:100]:
            print('يوتيوب: الفيديو ده اترفع قبل كده، مش هنرفعه تاني:', x['snippet']['resourceId']['videoId'])
            return {'id': x['snippet']['resourceId']['videoId'], 'status': x.get('status', {})}
    return None


def youtube_stats(ids):
    r, _ = api('GET', 'https://www.googleapis.com/youtube/v3/videos?part=statistics,status,snippet&id=' + ','.join(ids))
    return {x['id']: {**x['statistics'], 'privacy': x['status']['privacyStatus'], 'thumbs': list(x['snippet'].get('thumbnails', {}))} for x in r.get('items', [])}


def privacy_doc(key='privacy', title='Athar Publisher — Privacy Policy', src='privacy.html'):
    """صفحة عامة كـ Google Doc على درايف «الأثر» (سياسة الخصوصية / شروط الاستخدام — مطلوبة لتطبيقات المنصات)."""
    links = ROOT / 'vault' / 'links.json'; cur = json.loads(links.read_text()) if links.exists() else {}
    if cur.get(key):
        print(key.upper(), cur[key]); return cur[key]
    root = drive_folder('الأثر — الحزم اليومية')
    doc = resumable('https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&fields=id,webViewLink',
                    {'name': title, 'mimeType': 'application/vnd.google-apps.document', 'parents': [root['id']]},
                    ROOT / 'ci' / src)
    api('POST', f"{DRIVE}/{doc['id']}/permissions", {'role': 'reader', 'type': 'anyone'})
    url = f"https://docs.google.com/document/d/{doc['id']}/view"
    cur[key] = url; links.write_text(json.dumps(cur, indent=1))
    print(key.upper(), url); return url


def whoami():
    r, _ = api('GET', 'https://www.googleapis.com/youtube/v3/channels?part=snippet,status&mine=true')
    for c in r.get('items', []):
        print('قناة:', c['snippet']['title'], c['id'], c['status'].get('longUploadsStatus'))
    if not r.get('items'):
        print('مفيش قناة على الحساب ده')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'link':
        link(sys.argv[2], os.environ.get('GITHUB_STEP_SUMMARY'))
    elif cmd == 'whoami':
        whoami()
    elif cmd == 'privacy':
        privacy_doc()
    elif cmd == 'terms':
        privacy_doc('terms', 'Athar Publisher — Terms of Service', 'terms.html')
    elif cmd == 'deletion':
        privacy_doc('deletion', 'Athar Publisher — Data Deletion Instructions', 'deletion.html')
    else:
        print(__doc__)


def linked_kinds():
    try:
        return set((_vault().get('tokens') or {}).keys())
    except Exception:
        return set()
