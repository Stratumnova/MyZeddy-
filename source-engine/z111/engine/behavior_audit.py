"""Training-development contrasts only; no sealed exam access."""
from collections import Counter
import math
def audit(items, observations):
    if not items or set(items)!=set(observations):raise ValueError("coverage")
    groups={}
    for k,(prompt,target,group) in items.items():
        if group is not None:groups.setdefault(group,[]).append(k)
    correct={k for k,(_,a,_) in items.items() if observations[k].terminated and observations[k].raw==a}
    collapse=eligible=joint=0
    for keys in groups.values():
        if len(keys)!=2:raise ValueError("matched pair")
        a,b=keys
        qa,ta,_=items[a];qb,tb,_=items[b]
        if not qa or not qb:raise ValueError("empty prompt")
        if qa[-1:]==qb[-1:] and ta!=tb:
            eligible+=1
            collapse+=observations[a].raw==observations[b].raw
            joint+=a in correct and b in correct
    n=len(items)
    return dict(complete=len(correct)/n,runaway=sum(o.budget_exhausted for o in observations.values())/n,
        premature_eos=sum(o.terminated and not o.raw for o in observations.values())/n,same_ending_pairs=eligible,collapse=collapse/eligible if eligible else None,
        joint=joint/eligible if eligible else None,
        top_output_mass=max(Counter(o.raw for o in observations.values()).values())/n,
        retained=sorted(correct))
def adapt_rate(rate,history):
    if not .005<=rate<=.04:raise ValueError("rate")
    if len(history)<50:return rate
    old=sum(history[-50:-25])/25;new=sum(history[-25:])/25
    return min(.04,max(.005,rate*(1.25 if new<old or new==0 else .8 if new>=old and new>.5 else 1)))
def decay_positive(balance,rate,elapsed):
    if not 0<=balance<=100 or not .005<=rate<=.04 or elapsed<0:raise ValueError("decay")
    return balance*math.exp(-rate*elapsed)
def recover_debt(debt,verified_recovery):
    if not 0<=debt<=100:raise ValueError("debt")
    return max(0,debt-25) if verified_recovery else debt
