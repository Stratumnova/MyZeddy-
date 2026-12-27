from joint_commit import *
from reward_v2 import *
from reward_tags import RewardTag
from tempfile import TemporaryDirectory
from types import SimpleNamespace
r=RewardV2()
for i in range(51,101):r.observe("s",i,Observation(b"a",True),b"a",i)
assert r.rates["s"]==.016
r.observe("s",1,Observation(b"x",False,True),b"a",101)
assert r.state["s",1]["debt"]==0  # zeddy111: level was -25 after 50 right answers; one miss -> -24, debt 0
r.observe("s",1,Observation(b"a",True),b"a",102)
assert r.state["s",1]["debt"]==0
with TemporaryDirectory() as d:
 p=Path(d);f=p/"neural-00102";f.write_bytes(b"fixture")
 tag=RewardTag("a",("w",),2.,"test",digest(f),150)
 h=publish(p,102,f,{"w":1},r,[tag],[],[],None)
 (p/"neural-00125").write_bytes(b"orphan")
 a=recover(p,lambda f:(SimpleNamespace(params={"w":1}),None,{"step":102}))
 assert a[3].state==r.state and a[3].rates==r.rates and a[3].history==r.history and a[4]==[tag] and a[-1]==h
 f.write_bytes(b"corrupt")
 try:recover(p,lambda f:None)
 except ValueError:pass
 else:raise AssertionError("corruption")
print("PASS adaptive decay, verified debt recovery, joint marker, orphan ignored, tags/history restored, corruption rejected")
