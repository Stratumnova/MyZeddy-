import numpy as np
from types import SimpleNamespace
from pathway_attribution import attribute,intervention_gate
m=SimpleNamespace(params={"bad":np.array([.1]),"useful":np.array([.2]),"neutral":np.array([.3])})
def assess(x):
    return dict(dead_end_rate=.8 if "bad" in x.params else .2,retained=[1] if "useful" in x.params else [])
r=attribute(m,assess,list(m.params))
assert r[0]["key"]=="bad" and r[0]["candidate"]
assert not any(x["candidate"] for x in r[1:])
assert len(m.params)==3 and m.params["bad"][0]==.1
h=[dict(checkpoint=str(i),behavior="runaway",confirmed=True,rate=.8) for i in range(3)]
assert intervention_gate(h,r[0])
assert not intervention_gate(h[:2],r[0])
assert not intervention_gate([dict(x,behavior="incorrect") for x in h],r[0])
assert not intervention_gate([dict(x,rate=.8-i*.1) for i,x in enumerate(h)],r[0])
assert not intervention_gate([dict(x,checkpoint="same") for x in h],r[0])
print("PASS isolated attribution, retention protection, persistence, ordinary error exclusion, recovery exclusion")
