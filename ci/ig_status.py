#!/usr/bin/env python3
"""حالة حساب إنستجرام من الـ API (بدل ما محمد يفتح Account Status بإيده). مابينشرش حاجة."""
import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import meta
v = meta.vault(); tok = v['page_token']; ig = v['ig_id']; out = {}
def g(name, path, params):
    try:
        out[name] = meta.call('GET', path, {**params, 'access_token': tok})
    except SystemExit as e:
        out[name] = 'ERR ' + str(e)[:300]
g('account', ig, {'fields': 'username,followers_count,follows_count,media_count'})
g('publishing_limit', f'{ig}/content_publishing_limit', {'fields': 'config,quota_usage'})
g('recent', f'{ig}/media', {'fields': 'id,media_type,timestamp,permalink', 'limit': 5})
g('token', 'debug_token', {'input_token': tok})
if isinstance(out.get('token'), dict):
    d = out['token'].get('data', {}); out['token'] = {'valid': d.get('is_valid'), 'scopes': d.get('scopes'), 'error': d.get('error')}
out.get('recent', {}).pop('paging', None) if isinstance(out.get('recent'), dict) else None
print('IGSTATUS ' + json.dumps(out, ensure_ascii=False))
