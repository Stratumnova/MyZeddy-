"""Owner-only cosmetics and a short-lived wipe authorization. No learning operations."""
from pathlib import Path
import json,time,secrets,unicodedata
import mobile_backup as mb
DEFAULTS=dict(egg='🥚',hatched='🐣',learning='📚',sleep='💤',home='🏠',talk='💬',brain='🧠',settings='⚙️',school='🏫',lessons='✏️',review='📋',queue='🗂️',workshop_settings='⚙️')
PENDING=None
def emoji(s, pair=False):
    from mobile_emoji_catalog import EMOJIS
    if not isinstance(s,str):raise ValueError('Choose an emoji.')
    parts=s.split('|')
    if len(parts)> (2 if pair else 1) or any(x not in EMOJIS for x in parts):
        raise ValueError('Choose an emoji from the Unicode catalog.')
    return s
def validate(a):
    if not isinstance(a,dict) or set(a)!=set(DEFAULTS):raise ValueError('Unexpected appearance fields.')
    return {k:emoji(a[k],k in ('egg','hatched','learning','sleep')) for k in DEFAULTS}
def appearance(base):
    p=Path(base)/'companion/appearance.json'
    return validate(json.loads(p.read_bytes())) if p.is_file() else dict(DEFAULTS)
def save(base,root,a):
    import mobile_control as mc
    s=mc.status(root)
    if s['last_save'] is not None or s['running'] or s['unconfirmed']:raise ValueError('Personalization is only available before Zeddy hatches.')
    v=validate(a);mb.write(Path(base)/'companion/appearance.json',mb.canonical(v));return v
def snapshot(base,root):
    import mobile_control as mc
    mb.idle(base,root)
    p=Path(base)/'companion/draft.json'
    if not p.is_file() or not json.loads(p.read_bytes()).get('developer'):raise ValueError('Enable Developer Options in MyZeddy first.')
    s=mc.status(root)
    return dict(save=s['last_save'],lessons=s['lessons'],workspace=mb.fingerprint(root),companion=mb.fingerprint(Path(base)/'companion'))
def preview(base,root):
    global PENDING
    v=snapshot(base,root);token=secrets.token_urlsafe(32)
    PENDING=(str(base),token,time.monotonic()+120,v)
    return dict(approval=token,save=v['save'],lessons=v['lessons'],expires_seconds=120,requires='WIPE MYZEDDY',external_files_unchanged=True)
def authorize(base,root,a):
    global PENDING
    p=PENDING;PENDING=None
    if a.get('phrase')!='WIPE MYZEDDY' or a.get('confirm') is not True or not p or p[0]!=str(base) or time.monotonic()>=p[2] or not secrets.compare_digest(str(a.get('approval','')),p[1]):raise ValueError('Wipe confirmation missing, expired or stale. Review again.')
    if snapshot(base,root)!=p[3]:raise ValueError('Private state changed. Review the wipe again.')
    return dict(authorized=True,external_files_unchanged=True)
