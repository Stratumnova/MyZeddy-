from trainer_candidate import *
from maintenance_candidate import maintain
t=Trainer()
for i in range(1,4):t.fixture_step("s",i,b"a",b"b")
m,o=t.model,t.opt
m.params["d:255:255"]=np.array([0.]);o.m["d:255:255"]=np.zeros(1);o.v["d:255:255"]=np.zeros(1)
r=maintain(m,o,[([97,98,256],1)],100,{"d:255:255":1},{"d:255:255":1})
assert r["pruned"]==1 and "d:255:255" not in m.params and set(m.params)==set(o.m)==set(o.v)
print("PASS real sparse maintenance, 257-action parity, protected pruning")
