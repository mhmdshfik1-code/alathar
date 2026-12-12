#!/usr/bin/env python3
"""تشخيص أداء ريلز إنستجرام (قراية بس، مابينشرش): insights لكل ميديا + insights الحساب + حالة الحساب."""
import json, sys, pathlib, datetime
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import meta
v = meta.vault(); tok = v['page_token']; ig = v['ig_id']; out = {}
def g(path, params):
    try:
        return meta.call('GET', path, {**params, 'access_token': tok})
    except SystemExit as e:
        return 'ERR ' + str(e)[:400]
out['account'] = g(ig, {'fields': 'username,followers_count,follows_count,media_count,has_profile_pic,biography'})
out['limit'] = g(f'{ig}/content_publishing_limit', {'fields': 'config,quota_usage'})
media = g(f'{ig}/media', {'fields': 'id,media_type,media_product_type,timestamp,permalink,is_shared_to_feed,like_count,comments_count,caption', 'limit': 40})
rows = []
for m in (media.get('data', []) if isinstance(media, dict) else []):
    r = {k: m.get(k) for k in ('id', 'media_type', 'media_product_type', 'timestamp', 'permalink', 'is_shared_to_feed', 'like_count', 'comments_count')}
    cap = m.get('caption') or ''
    r['cap_len'] = len(cap); r['hashtags'] = cap.count('#'); r['cap_first'] = cap[:120]
    mets = 'reach,views,saved,shares,total_interactions'
    if m.get('media_product_type') == 'REELS':
        mets += ',ig_reels_avg_watch_time,ig_reels_video_view_total_time'
    ins = g(f"{m['id']}/insights", {'metric': mets})
    r['ins'] = {x['name']: x['values'][0]['value'] for x in ins.get('data', [])} if isinstance(ins, dict) else ins
    rows.append(r)
out['media'] = rows
now = int(datetime.datetime.utcnow().timestamp())
for met in ('reach', 'views', 'accounts_engaged', 'profile_views', 'follows_and_unfollows'):
    out['acct_' + met] = g(f'{ig}/insights', {'metric': met, 'period': 'day', 'metric_type': 'total_value', 'since': now - 86400 * 2, 'until': now})
out['reach_daily'] = g(f'{ig}/insights', {'metric': 'reach', 'period': 'day', 'since': now - 86400 * 7, 'until': now})
out['follower_daily'] = g(f'{ig}/insights', {'metric': 'follower_count', 'period': 'day', 'since': now - 86400 * 7, 'until': now})
for nm, t in (('page_token', tok), ('user_token', v.get('user_token'))):
    d = g('debug_token', {'input_token': t}) if t else {}
    if isinstance(d, dict):
        d = d.get('data', {}); out['scopes_' + nm] = {'type': d.get('type'), 'valid': d.get('is_valid'), 'scopes': d.get('scopes')}
for r in rows[:8]:
    r['copyright'] = g(r['id'], {'fields': 'copyright_check_information,media_url'})
    if isinstance(r['copyright'], dict): r['copyright'].pop('media_url', None)
print('IGINS ' + json.dumps(out, ensure_ascii=False))
