"""Device preference. No per-question target is used for generation."""
import json
from pathlib import Path
DEFAULT=dict(mode='auto',minimum=8,extra=4,maximum=128,manual=16,fixed=8)
def validate(v):
    if set(v)!=set(DEFAULT) or v['mode'] not in ('auto','manual','fixed'):
        raise ValueError('Choose Auto, Manual or Fixed.')
    for key in DEFAULT.keys()-{'mode'}:
        if type(v[key]) is not int or not (0 if key=='extra' else 1)<=v[key]<=512:
            raise ValueError('Use 1–512 characters. Extra may be zero.')
    if v['minimum']>v['maximum']:raise ValueError('Minimum exceeds maximum.')
    return v
def load(base):
    f=Path(base)/'answer-limits.json'
    return validate(json.loads(f.read_bytes())) if f.exists() else DEFAULT.copy()
def effective(v,longest):
    validate(v)
    if v['mode']=='auto':return min(v['maximum'],max(v['minimum'],longest+v['extra']))
    return v[v['mode']]
def configure(base,root,v=None):
    import completion_candidate as cc
    cfg=json.loads((root/'z111/engine/r12-run.json').read_bytes())
    name=cfg.get('curriculum_file')
    longest=0
    if name:
        p=(root/name).resolve()
        if not p.is_relative_to((root/'z111/curriculum').resolve()) or 'exam' in p.name.lower():raise ValueError('Invalid lesson path')
        longest=max((len(r[2]) for r in json.loads(p.read_bytes())),default=0)
    if v is None:v=load(base)
    limit=effective(v,longest)
    cc.RUNAWAY_CAP=limit
    return dict(settings=v,limit=limit,longest=longest)
def handle(base,root,action,args):
    import mobile_backup as mb
    if action=='limits-set':
        mb.idle(base,root)
        v=validate(args)
        mb.write(base/'answer-limits.json',mb.canonical(v))
    return configure(base,root)
