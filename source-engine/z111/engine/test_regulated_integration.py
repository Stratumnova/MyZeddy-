from regulated_growth_candidate import *
from recurrent_behavior import compare
from engine_candidate import CompletionBranch
from src.core.raw_checkpoint import GenericAdam
m=CompletionBranch();o=GenericAdam(m.params,1200)
try:regulated_grow(m,o,[97,98,256],1,lambda *a:False)
except PermissionError:pass
else:raise AssertionError("gate")
assert not m.params
keys=regulated_grow(m,o,[97,98,256],1,lambda *a:True)
assert keys and set(m.params)==set(o.m)==set(o.v)
assert not any(k.startswith(("i:256:","d:256:")) for k in m.params)
m.width=max(1,m.width)
m.params.update({"i:97:0":np.array([.5]),"i:98:0":np.array([-.5]),"r:0:0":np.array([.9]),"o:0:256":np.array([.5])})
r=compare(m,[(b"a=",b"b=")])
assert r["normal"][0]["hidden"]>0 and r["ablated"][0]["hidden"]==0
assert "r:0:0" in m.params
print("PASS regulated growth authorization, optimizer ownership, no completion input, recurrent ablation")
