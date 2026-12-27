import numpy as np
from src.core.raw_checkpoint import GenericAdam
from reward_tags import RewardTag
from sleep_rehabilitation import rehabilitate
h=[dict(checkpoint=str(i),behavior="runaway",confirmed=True,rate=.8) for i in range(3)]
tag=RewardTag("T",("w",),3.,"persistent dead end","fixture",25)
for mode in ("improve","retention_loss","no_gain"):
    p={"w":np.array([.1])};o=GenericAdam(p,1200)
    def assess():
        changed=p["w"][0]<.099
        return dict(dead_end_rate=.4 if changed and mode!="no_gain" else .8,completion=.2,collapse=.5,retained=[] if changed and mode=="retention_loss" else [1])
    r=rehabilitate(o,{"w":np.array([.2])},1,[tag],"fixture",1,h,dict(key="w",candidate=True),assess)
    assert r["accepted"]==(mode=="improve")
    if mode!="improve":assert p["w"][0]==.1 and o.step==0 and o.m["w"][0]==0 and o.v["w"][0]==0
    else:assert o.step==1
assert not rehabilitate(o,{"w":np.array([.2])},1,[tag],"fixture",1,h[:1],dict(key="w",candidate=True),assess)["accepted"]
print("PASS behavioral improvement, retention rollback, no-gain rollback, persistence gate")
