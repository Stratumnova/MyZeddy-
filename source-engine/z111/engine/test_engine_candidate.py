from engine_candidate import *
from completion_candidate import observe
from src.core.raw_checkpoint import GenericAdam
import numpy as np
m=CompletionBranch(width=1)
m.params={k:np.array([v]) for k,v in {"i:97:0":.2,"i:98:0":.1,"r:0:0":.3,"o:0:256":.4,"d:98:256":.1,"o:0:98":.2}.items()}
seq=[97,98,256];loss,g=m.loss_and_grad(seq,1)
for k,v in m.params.items():
    old=v[0];e=1e-5;v[0]=old+e;a=m.loss_and_grad(seq,1)[0];v[0]=old-e;b=m.loss_and_grad(seq,1)[0];v[0]=old
    assert abs((a-b)/(2*e)-g[k][0])<1e-8,k
z=CompletionBranch();o=GenericAdam(z.params,1200)
assert z.grow([97,98,256],1,o,np.random.default_rng(52),limit=1)==1
assert all(not k.startswith("d:256:") for k in z.params)
assert abs(CompletionBranch.prob({})[0]-1/257)<1e-15
print("PASS sparse 257-action gradient FD, zero-birth growth, no completion input transition")
