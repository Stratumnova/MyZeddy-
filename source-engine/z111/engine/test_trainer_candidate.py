from trainer_candidate import *
from tempfile import TemporaryDirectory
t=Trainer()
for i in range(1,4):t.fixture_step("fixture",i,b"a",b"b")
assert t.opt.step==3 and t.meta["growth_policy"]["baseline"]==0
assert not t.authorize(1900,1,"fixture")
try:t.authorize(0,501,"fixture")
except ValueError:pass
else:raise AssertionError("cap")
with TemporaryDirectory() as d:
 h=t.save(d);m,o,meta,r,tags,state,parent=recover(d,Trainer.load_neural)
 assert isinstance(m,CompletionBranch) and o.params is m.params and parent==h
 assert meta["growth_policy"]==t.meta["growth_policy"] and r.state==t.c.reward.state
 for k in m.params:
    assert np.array_equal(m.params[k],t.model.params[k]) and np.array_equal(o.m[k],t.opt.m[k]) and np.array_equal(o.v[k],t.opt.v[k])
 seq=[97,98,256];_,g=m.loss_and_grad(seq,1);_,g2=t.model.loss_and_grad(seq,1)
 o.update(g,1);t.opt.update(g2,1)
 assert all(np.array_equal(m.params[k],t.model.params[k]) for k in m.params)
try:launch()
except PermissionError:pass
else:raise AssertionError("release")
print("PASS real sparse fixture trainer, original allowance gate, actual NPZ recovery, exact continuation, release lock")
