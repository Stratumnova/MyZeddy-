"""Training-only explicit connection tags. No inference imports."""
from dataclasses import dataclass
import math
@dataclass(frozen=True)
class RewardTag:
    tag_id: str
    keys: tuple
    multiplier: float
    reason: str
    checkpoint: str
    expires_step: int
    scope: str="weight"

def resolve(tags,params,checkpoint,step):
    scales={k:1. for k in params}
    assigned=set();ids=set()
    for t in tags:
        if not t.tag_id or t.tag_id in ids or not t.reason or not checkpoint or t.checkpoint!=checkpoint: raise ValueError("tag identity or checkpoint")
        ids.add(t.tag_id)
        if type(t.expires_step) is not int or step>=t.expires_step: raise ValueError("expired tag")
        if t.scope not in ("weight","pathway","neuron","skill"): raise ValueError("scope")
        if not t.keys or (t.scope=="weight" and len(t.keys)!=1): raise ValueError("scope coverage")
        if not math.isfinite(t.multiplier) or not .05<=t.multiplier<=5: raise ValueError("automatic cap")
        for k in t.keys:
            if k not in params or k in assigned: raise ValueError("unknown or conflicting connection")
            assigned.add(k);scales[k]=t.multiplier
    return scales
