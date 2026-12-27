'''Strict pilot checkpoint wrapper; original engine and optimizer unchanged.'''
from pathlib import Path
import json
import numpy as np
from src.core.raw_checkpoint import save_checkpoint
from src.core.raw_sparse_engine import restore

def save(path,m,opt,rng,meta):
    path=Path(path)
    if path.exists(): raise FileExistsError(path)
    payload=dict(meta,checkpoint_schema=2,optimizer_lr=opt.lr,optimizer_max_norm=opt.max_norm,sat_counts=list(m.sat_counts))
    save_checkpoint(path,m,opt,rng,payload)

def load(path,digest,branch):
    with np.load(path,allow_pickle=False) as z:
        meta=json.loads(str(z['meta']))
    if meta.get('checkpoint_schema')!=2 or meta.get('data_hash')!=digest or meta.get('branch')!=branch:
        raise ValueError('strict checkpoint identity mismatch')
    for k in ('optimizer_lr','optimizer_max_norm'):
        if not isinstance(meta.get(k),(int,float)) or not np.isfinite(meta[k]) or meta[k]<=0:
            raise ValueError('invalid optimizer setting')
    counts=meta.get('sat_counts')
    if not isinstance(counts,list) or len(counts)!=2 or any(type(x) is not int or x<0 for x in counts) or counts[0]>counts[1]:
        raise ValueError('invalid saturation counters')
    m,opt,rng,meta=restore(path,digest,meta['total_steps'],branch)
    opt.lr=meta['optimizer_lr'];opt.max_norm=meta['optimizer_max_norm'];m.sat_counts=tuple(counts)
    return m,opt,rng,meta
