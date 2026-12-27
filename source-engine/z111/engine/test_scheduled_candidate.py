from trainer_candidate import *
from owner_pause_candidate import request,apply
from tempfile import TemporaryDirectory
t=Trainer()
for i in range(1,26):t.fixture_step("s",i,b"a",b"b")
assert t.meta["step"]==25 and len(t.meta["window"])==25 and t.meta["previous_loss"]!=float(np.log(257))
with TemporaryDirectory() as d:
 req=request(t,"fixture",200)
 try:apply(t,d,req,{}, "fixture")
 except ValueError:pass
 else:raise AssertionError("unapproved")
 apply(t,d,req,dict(operator="Zed",action="allow_growth",request=req,amount=200),"fixture")
 assert t.meta["growth_policy"]["extra"]==200
 try:apply(t,d,req,dict(operator="Zed",action="allow_growth",request=req,amount=200),"fixture")
 except ValueError:pass
 else:raise AssertionError("replay")
print("PASS 25-step actual maintenance scheduling, stall calculation, scoped approval journal and replay rejection")
