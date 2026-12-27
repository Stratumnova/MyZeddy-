import numpy as np
from src.core.raw_checkpoint import GenericAdam
from retention_trial import guarded_trial
for protect in (True,False):
    p={"w":np.array([.1])};o=GenericAdam(p,1200)
    def assess():
        w=float(p["w"][0])
        return dict(correct=[1] if not protect or w>=.099 else [],loss=w*w)
    r=guarded_trial(o,{"w":np.array([.2])},1,{"w":3},assess)
    assert r["accepted"]== (not protect)
    if protect:
        assert o.step==0 and p["w"][0]==.1 and o.m["w"][0]==0 and o.v["w"][0]==0
    else: assert o.step==1 and p["w"][0]<.1
print("PASS retention rejection, improvement acceptance, parameter and moment rollback")
