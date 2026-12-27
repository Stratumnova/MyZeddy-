from connected_governance import *
from engine_candidate import CompletionBranch
from src.core.raw_checkpoint import GenericAdam
from reward_tags import RewardTag
from governance_checkpoint import save,load,digest
from tempfile import TemporaryDirectory
from pathlib import Path
import numpy as np
m=CompletionBranch();o=GenericAdam(m.params,1200);c=Controller(m,o)
m.grow([97,98,256],1,o,np.random.default_rng(52),limit=1)
ref=copy.deepcopy((m,o));_,g=ref[0].loss_and_grad([97,98,256],1);ref[1].update(g,1)
event,loss=c.wake("letter",1,b"a",b"b",1)
assert event["earned"]<0
assert any(not np.array_equal(v,ref[0].params[k]) for k,v in m.params.items())
assert o.step==ref[1].step
items={1:(b"a",b"b",None)}
tag=RewardTag("T",(next(iter(m.params)),),3.,"fixture","anchor",25)
before={k:v.copy() for k,v in m.params.items()}
assert not c.correct(g,items,[tag],"anchor",1,[],"runaway")["accepted"]
assert all(np.array_equal(v,before[k]) for k,v in m.params.items())
with TemporaryDirectory() as d:
    f=Path(d)/"model";f.write_bytes(b"fixture");s=Path(d)/"state"
    save(s,f,1,m.params,c.reward,[],{},[],[])
    r,_,_=load(s,f,1,m.params);assert r.state==c.reward.state
print("PASS actual sparse wake differs from neutral Adam, unconfirmed correction blocked, reward checkpoint roundtrip")
