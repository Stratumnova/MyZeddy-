"""Immutable governance sidecar bound to an exact neural checkpoint."""
import json, hashlib, os, tempfile, math
from dataclasses import asdict
from reward_tags import RewardTag,resolve
from reward_v2 import RewardV2
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def encode(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def validate(x,checkpoint,step,params):
    if x["schema"]!=1 or x["checkpoint"]!=digest(checkpoint) or x["step"]!=step:raise ValueError("checkpoint binding")
    r=RewardV2()
    for skill,lesson,s in x["reward"]:
        key=(skill,lesson)
        if key in r.state or not all(math.isfinite(s[k]) and 0<=s[k]<=100 for k in ("positive","debt")):raise ValueError("reward state")
        if "scale" in s and not (isinstance(s["scale"],(int,float)) and .75-1e-9<=s["scale"]<=1.25+1e-9):raise ValueError("reward scale")
        if not (isinstance(s.get("level"),(int,float)) and math.isfinite(s["level"]) and abs(s["level"])<=25+1e-9):raise ValueError("reward level")
        if type(s["step"]) is not int or not 0<=s["step"]<=step or type(s["streak"]) is not int or s["streak"]<0:raise ValueError("reward counters")
        r.state[key]=s
    tags=[RewardTag(**dict(t,keys=tuple(t["keys"]))) for t in x["tags"]]
    resolve(tags,params,x["checkpoint"],step)
    if not all(.005<=v<=.04 for v in x["decay"].values()):raise ValueError("decay")
    if not isinstance(x["history"],list) or not isinstance(x["rehabilitation"],list):raise ValueError("history")
    r.rates=dict(x["decay"])
    r.history=x.get("reward_history",{})
    if any(not isinstance(h,list) or len(h)>50 or any(type(v) is not int or v not in (0,1) for v in h) for h in r.history.values()):raise ValueError("reward history")
    return r,tags,x
def save(path,checkpoint,step,params,reward,tags,decay,history,rehabilitation):
    x=dict(schema=1,checkpoint=digest(checkpoint),step=step,reward=[[k[0],k[1],v] for k,v in reward.state.items()],tags=[asdict(t) for t in tags],decay=reward.rates or decay,reward_history=reward.history,history=history,rehabilitation=rehabilitation)
    validate(x,checkpoint,step,params)
    payload=encode(x);data=encode(dict(payload=x,sha256=hashlib.sha256(payload).hexdigest()))
    fd,tmp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.link(tmp,path)
        fd=os.open(path.parent,os.O_RDONLY)
        try:os.fsync(fd)
        finally:os.close(fd)
    finally:os.unlink(tmp)
def load(path,checkpoint,step,params):
    wrapper=json.loads(path.read_bytes());x=wrapper["payload"]
    if hashlib.sha256(encode(x)).hexdigest()!=wrapper["sha256"]:raise ValueError("sidecar digest")
    return validate(x,checkpoint,step,params)
