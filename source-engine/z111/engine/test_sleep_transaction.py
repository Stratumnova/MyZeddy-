from sleep_transaction import *
from engine_candidate import CompletionBranch
from src.core.raw_checkpoint import GenericAdam
m=CompletionBranch();o=GenericAdam(m.params,1200);c=Controller(m,o)
items={1:(b"a=",b"a",None),2:(b"b=",b"b",None)}
meta={"sleep_updates":0,"reward_births":{}}
before=anchor(m,o,100)
r=cycle(c,items,[1,2],meta,100,lambda *a:False)
assert not r["accepted"] and anchor(m,o,100)==before and meta["sleep_updates"]==0
r=cycle(c,items,[1,2],meta,100,lambda *a:True)
assert r["accepted"] and o.step==0 and meta["sleep_updates"]>=4
assert set(m.params)==set(o.m)==set(o.v)
assert r["structural"]["attempts"]
before=anchor(m,o,200)
try:cycle(c,items,[1,2],meta,200,lambda *a:True,{"checkpoint":"wrong"})
except ValueError:pass
else:raise AssertionError("anchor")
assert anchor(m,o,200)==before
print("PASS combined ordinary and structural trials, whole-cycle rollback, actual state binding")
