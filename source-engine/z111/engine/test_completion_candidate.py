from completion_candidate import *
from src.core.raw_sparse_engine import ZeddyPureBranch
import numpy as np
m=ZeddyPureBranch(width=0,seed=52)
assert observe(m,b"a",4).budget_exhausted
m.params["d:97:97"]=np.array([.2])
assert observe(m,b"a",4).raw==b"aaaa"
# Fixture only: prove action is selected by logits, not a runtime rule.
m.params["d:97:256"]=np.array([.3])
assert observe(m,b"a",4).terminated
assert training_targets(b"cat")== (99,97,116,256)
z={97:.2,256:.3}
loss,g=objective(z,256)
eps=1e-5
for k in (97,256,0):
    a=dict(z);b=dict(z);a[k]=z.get(k,0)+eps;b[k]=z.get(k,0)-eps
    fd=(objective(a,256)[0]-objective(b,256)[0])/(2*eps)
    assert abs(fd-g[k])<1e-8
print("PASS zero birth does not stop, runaway observed, learned-action interface fixture, completion objective FD <1e-8")
