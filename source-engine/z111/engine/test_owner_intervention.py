from owner_intervention import *
from dataclasses import replace
p=Proposal("a"*64,"fixture","w",8.,"persistent bottleneck","b"*64,25,50)
a=dict(operator="Zed",action="isolated_trial_only",proposal=proposal_id(p))
assert not validate_request(p,a,p.checkpoint,p.run_id,25,{"w":1})["live_authority"]
for q,b,c,r,t,w in [(p,{},p.checkpoint,p.run_id,25,{"w":1}),(replace(p,multiplier=16),a,p.checkpoint,p.run_id,25,{"w":1}),(p,a,"c"*64,p.run_id,25,{"w":1}),(p,a,p.checkpoint,p.run_id,50,{"w":1}),(p,a,p.checkpoint,p.run_id,25,{}),(replace(p,multiplier=9),a,p.checkpoint,p.run_id,25,{"w":1})]:
    try:validate_request(q,b,c,r,t,w)
    except ValueError:pass
    else:raise AssertionError("invalid request")
print("PASS exact proposal binding, missing approval, range, checkpoint, expiry, target and mutation rejection; no live authority")
