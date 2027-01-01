"""Isolated learned completion action and training objective."""
import math
from reward_v2 import Observation
COMPLETE=256
ACTIONS=257

RUNAWAY_CAP=8
def observe(model,prompt,budget=None):
    cap=RUNAWAY_CAP
    if budget is None:budget=4*cap+1
    if not prompt or budget<1:raise ValueError("observation")
    h={};z={};edges=model.edges()
    for b in prompt:h,z=model.tick(b,h,edges)
    raw=bytearray();chars=0
    for _ in range(budget):
        action=max(range(ACTIONS),key=lambda a:z.get(a,0.))
        if action==COMPLETE:return Observation(bytes(raw),True)
        if not 0x80<=action<=0xBF:
            if chars>=cap:return Observation(bytes(raw),False,True)
            chars+=1
        raw.append(action);h,z=model.tick(action,h,edges)
    return Observation(bytes(raw),False,True)
def cutoff_reason(obs):
    if not obs.budget_exhausted:return None
    return 'action_budget' if len(obs.raw)>=4*RUNAWAY_CAP+1 else 'character_limit'

def objective(logits,target):
    # Training-only cross entropy over all actions, including completion.
    if not 0<=target<ACTIONS:raise ValueError("target")
    z=[float(logits.get(i,0.)) for i in range(ACTIONS)]
    if not all(map(math.isfinite,z)):raise ValueError("logits")
    peak=max(z);e=[math.exp(x-peak) for x in z];total=sum(e)
    grad=[x/total for x in e];grad[target]-=1.
    return peak+math.log(total)-z[target],grad

def training_targets(answer):
    if not answer:raise ValueError("answer")
    return tuple(answer)+(COMPLETE,)
