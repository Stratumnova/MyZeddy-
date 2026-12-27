from sleep_connected import *
from engine_candidate import CompletionBranch
from src.core.raw_checkpoint import GenericAdam
m=CompletionBranch();o=GenericAdam(m.params,1200);c=Controller(m,o)
items={1:(b"a",b"b",None),2:(b"c",b"d",None)}
r=sleep(c,items,[1,2],lambda *a:False,0)
assert not r["accepted"] and not m.params and o.step==0
r=sleep(c,items,[1,2],lambda *a:True,0)
assert r["accepted"] and r["sleep_updates"]==4 and o.step==0
assert set(m.params)==set(o.m)==set(o.v)
assert r["local_after"]<r["local_before"]
print("PASS actual sparse Sleep replay, growth gate rollback, optimizer continuity, measured loss")
