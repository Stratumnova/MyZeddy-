import numpy as np
from src.core.raw_checkpoint import GenericAdam
from reward_tags import RewardTag,resolve
from adam_trial import trial_update
def fixture():
    return {"i:101:14":np.array([.16]),"o:14:101":np.array([.16]),"d:97:97":np.array([.08])}
a=fixture();b=fixture();oa=GenericAdam(a,1200);ob=GenericAdam(b,1200)
tag=RewardTag("T1",("i:101:14",),3.,"synthetic attribution","fixture",25)
g={k:np.array([.2]) for k in a}
trial_update(oa,g,1,resolve([tag],a,"fixture",1))
trial_update(ob,g,1,{k:1. for k in b})
for k in a:
    if k!=tag.keys[0]:assert np.array_equal(a[k],b[k])
    else:assert np.isclose((.16-a[k])/(.16-b[k]),3.)
    assert np.array_equal(oa.m[k],ob.m[k]) and np.array_equal(oa.v[k],ob.v[k])
for tags,anchor,step in [([tag,tag],"fixture",1),([tag],"other",1),([tag],"fixture",25),([RewardTag("T2",("missing",),2.,"test","fixture",25)],"fixture",1),([RewardTag("T3",tag.keys,5.01,"test","fixture",25)],"fixture",1)]:
    try:resolve(tags,a,anchor,step)
    except ValueError:pass
    else:raise AssertionError("fail closed")
print("PASS single-weight 3x, untagged bit-identical, Adam moments unchanged, conflict/expiry/anchor/unknown/cap rejection")
