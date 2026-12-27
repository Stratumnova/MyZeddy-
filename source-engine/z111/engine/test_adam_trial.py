import numpy as np
from src.core.raw_checkpoint import GenericAdam
from adam_trial import trial_update
for scale in (.05,.1,.25,1,1.25,2,3,5):
    p={"w":np.array([.1],dtype=float)}
    o=GenericAdam(p,1200)
    try:
        _,r=trial_update(o,{"w":np.array([.2])},1,{"w":scale},owner_high=scale>10,max_delta=.2 if scale==15 else .015)
        a,b=r["w"];assert np.isclose(b/a,scale)
        print(scale,round(a,8),round(b,8))
    except Exception: raise
p={"w":np.array([.1])};o=GenericAdam(p,1200)
try:trial_update(o,{"w":np.array([.2])},1,{"w":15},owner_high=True)
except ValueError:assert o.step==0 and p["w"][0]==.1
else:raise AssertionError("cap")
for scale in (5.01,8,10,15):
    try:trial_update(o,{"w":np.array([.2])},1,{"w":scale},owner_high=True)
    except ValueError:assert o.step==0 and p["w"][0]==.1
    else:raise AssertionError("high range must fail closed")
print("PASS displacement, rollback and high-range lock")
