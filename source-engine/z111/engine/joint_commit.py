"""Commit marker is sole publication authority; orphan files are not resumable."""
import os,json,tempfile,hashlib
from pathlib import Path
from governance_checkpoint import save,load,digest,encode,publish_noreplace
def publish(root,step,checkpoint,params,reward,tags,history,rehab,parent,run_id=None):
    root=Path(root);checkpoint=Path(checkpoint)
    if checkpoint.parent!=root or not checkpoint.is_file():raise ValueError("checkpoint location")
    side=root/f"governance-{step:05d}.json";marker=root/f"joint-{step:05d}.json"
    if marker.exists():raise FileExistsError(marker)
    previous=sorted(root.glob("joint-*.json"))
    if run_id is not None and (run_id!=root.name or step%25):raise ValueError("production identity or interval")
    if previous:
        last=json.loads(previous[-1].read_bytes())
        if run_id is not None and (last.get("run_id")!=run_id or step!=last["step"]+25):raise ValueError("production chain gap")
        if parent!=digest(previous[-1]) or step<=last["step"]:raise ValueError("parent chain")
    elif run_id is not None and step!=0:raise ValueError("production genesis")
    elif parent is not None:raise ValueError("genesis parent")
    with checkpoint.open("rb") as f:os.fsync(f.fileno())
    save(side,checkpoint,step,params,reward,tags,reward.rates,history,rehab)
    row=dict(step=step,checkpoint=checkpoint.name,neural_sha=digest(checkpoint),governance=side.name,governance_sha=digest(side),parent=parent,run_id=run_id)
    fd,tmp=tempfile.mkstemp(dir=root)
    try:
        with os.fdopen(fd,"wb") as f:f.write(encode(row));f.flush();os.fsync(f.fileno())
        publish_noreplace(tmp,marker)
        fd=os.open(root,os.O_RDONLY)
        try:os.fsync(fd)
        finally:os.close(fd)
    finally:Path(tmp).unlink(missing_ok=True)
    return digest(marker)
def recover(root,load_neural):
    root=Path(root);parent=None;step=-1;last=None
    for f in sorted(root.glob("joint-*.json")):
        x=json.loads(f.read_bytes())
        if x.get("run_id") is not None and (x["run_id"]!=root.name or x["step"]!=(0 if step==-1 else step+25)):raise ValueError("production chain identity or gap")
        if last is not None and x.get("run_id")!=last.get("run_id"):raise ValueError("run identity changed")
        if x["parent"]!=parent or x["step"]<=step:raise ValueError("commit chain")
        for name,h in ((x["checkpoint"],x["neural_sha"]),(x["governance"],x["governance_sha"])):
            if Path(name).name!=name or digest(root/name)!=h:raise ValueError("commit content")
        parent=digest(f);step=x["step"];last=x
    if last is None:raise ValueError("no committed state")
    model,opt,meta=load_neural(root/last["checkpoint"])
    if meta["step"]!=step:raise ValueError("neural step")
    reward,tags,state=load(root/last["governance"],root/last["checkpoint"],step,model.params)
    return model,opt,meta,reward,tags,state,parent
