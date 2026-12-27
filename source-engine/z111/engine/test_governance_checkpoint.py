from governance_checkpoint import *
from pathlib import Path
from tempfile import TemporaryDirectory
from reward_v2 import Observation
with TemporaryDirectory() as d:
    c=Path(d)/"model";c.write_bytes(b"fixture");s=Path(d)/"state"
    r=RewardV2();r.observe("skill",1,Observation(b"aaa",False,True),b"a",1)
    tags=[RewardTag("T",("w",),2.,"fixture",digest(c),50)]
    args=(s,c,25,{"w":1},r,tags,{"skill":.02},[{"step":25}],[])
    save(*args)
    a,b,x=load(s,c,25,{"w":1})
    assert a.state==r.state and b==tags and x["history"]==[{"step":25}]
    try:save(*args)
    except FileExistsError:pass
    else:raise AssertionError("overwrite")
    c.write_bytes(b"changed")
    try:load(s,c,25,{"w":1})
    except ValueError:pass
    else:raise AssertionError("binding")
    c.write_bytes(b"fixture")
    w=json.loads(s.read_bytes());w["payload"]["reward"][0][2]["debt"]=0;s.write_bytes(encode(w))
    try:load(s,c,25,{"w":1})
    except ValueError:pass
    else:raise AssertionError("digest")
print("PASS roundtrip, immutable publication, checkpoint mismatch and corruption rejection")
