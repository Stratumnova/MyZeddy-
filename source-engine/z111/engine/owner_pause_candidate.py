"""Explicit external approval journal, no automatic extensions."""
import runpy
from trainer_candidate import ROOT
from sleep_transaction import anchor
record=runpy.run_path(str(ROOT/"approval_journal_candidate.py"))["record"]
reconcile=runpy.run_path(str(ROOT/"approval_reconcile_candidate.py"))["reconcile"]
def request(t,run_id,additional):
    s=t.meta["growth_policy"]
    return dict(run_id=run_id,checkpoint_sha256=anchor(t.model,t.opt,t.meta["step"]),group=s["group"],approval=s["approved"]+1,step=t.meta["step"],requested=additional)
def apply(t,directory,request_row,decision,run_id):
    expected=request(t,run_id,request_row["requested"])
    if request_row!=expected or decision.get("operator")!="Zed" or decision.get("action")!="allow_growth" or decision.get("request")!=expected:raise ValueError("approval scope")
    amount=decision.get("amount")
    row=dict(expected,amount=amount)
    state=reconcile(t.meta["growth_policy"],[row],run_id,expected["checkpoint_sha256"])
    record(directory,row)
    t.meta["growth_policy"].update(state)

def recover_approvals(t,directory,run_id):
    import json
    from pathlib import Path
    state=t.meta["growth_policy"]
    a=anchor(t.model,t.opt,t.meta["step"])
    rows=[json.loads(f.read_bytes()) for f in Path(directory).glob("approval-*.json")]
    rows=[r for r in rows if r["group"]==state["group"] and r["approval"]>state["approved"]]
    state.update(reconcile(state,rows,run_id,a))

def external_decision(t,directory,req,run_id):
    import json,os
    from pathlib import Path
    directory=Path(directory)
    # Replay only the exact approval anchored to this deterministic pause.
    rows=[json.loads(f.read_bytes()) for f in directory.glob("approval-*.json")]
    for row in rows:
        if all(row.get(k)==v for k,v in req.items()):
            return dict(operator="Zed",action="allow_growth",request=req,amount=row["amount"])
    if any(row.get("group")==req["group"] and row.get("approval")==req["approval"] for row in rows):raise PermissionError("OWNER_PAUSED: approval replay anchor mismatch")
    pending=directory/"owner-pause.json"
    payload=json.dumps(req,sort_keys=True)
    tmp=pending.with_suffix(".tmp")
    with tmp.open("w") as out:out.write(payload);out.flush();os.fsync(out.fileno())
    os.replace(tmp,pending)
    decision=directory/"owner-decision.json"
    if not decision.exists():raise PermissionError("OWNER_PAUSED: external decision required")
    response=json.loads(decision.read_bytes())
    if response.get("request")!=req:raise PermissionError("OWNER_PAUSED: stale decision")
    return response

def pruning_decision(t,directory,req,response):
    import copy,json,os
    from pathlib import Path
    from maintenance_candidate import maintain,birth_protected
    from completion_candidate import training_targets
    if response.get("operator")!="Zed" or response.get("request")!=req or response.get("action") not in ("assess_pruning","prune"):raise ValueError("pruning approval scope")
    if req!=request(t,req["run_id"],req["requested"]):raise ValueError("stale pruning request")
    if not t.items:raise PermissionError("no presented lessons")
    m,o=copy.deepcopy((t.model,t.opt))
    seqs=[(list(q)+list(training_targets(a)),len(q)) for q,a,_ in t.items.values()]
    result=maintain(m,o,seqs,t.meta["step"],t.meta["reward_births"],t.meta["last"],frozen=tuple(k for tag in t.tags for k in tag.keys),protected=birth_protected(t.meta))
    removed=sorted(set(t.model.params)-set(m.params))
    report=dict(request=req,action=response["action"],removed=removed,result=result)
    f=Path(directory)/"pruning-assessment.json";tmp=f.with_suffix(".tmp")
    with tmp.open("w") as out:json.dump(report,out);out.flush();os.fsync(out.fileno())
    os.replace(tmp,f)
    # Assessment never mutates the live model. Execution is restricted to the
    # committed boundary; mid-step pruning would invalidate pending growth trials.
    if response["action"]=="prune":
        raise PermissionError("OWNER_PAUSED: pruning requires committed boundary")
    raise PermissionError("OWNER_PAUSED: pruning assessment ready")

def boundary_prune(t,root,decision):
    import copy
    from maintenance_candidate import maintain,birth_protected
    from completion_candidate import training_targets
    from governance_checkpoint import digest
    from pathlib import Path
    step=t.meta["step"]
    expected=dict(operator="Zed",action="prune",run_id=Path(root).name,step=step,checkpoint_sha256=digest(Path(root)/f"neural-{step:05d}.npz"))
    if isinstance(decision,dict) and decision.get("method")=="use_rule":expected["method"]="use_rule"
    if decision!=expected or step%25 or not t.items:raise ValueError("boundary pruning scope")
    if expected in t.meta.get("owner_pruning",[]):return False
    m0,o0,_=t.load_neural(Path(root)/f"neural-{step:05d}.npz")
    if anchor(m0,o0,step)!=anchor(t.model,t.opt,step):raise ValueError("boundary state mismatch")
    m,o=copy.deepcopy((t.model,t.opt))
    seqs=[(list(q)+list(training_targets(a)),len(q)) for q,a,_ in t.items.values()]
    if expected.get("method")=="use_rule":
        from use_prune import use_prune
        result=use_prune(m,o,seqs,frozen=tuple(k for tag in t.tags for k in tag.keys),protected=birth_protected(t.meta))  # Zeddybase C03
    else:result=maintain(m,o,seqs,step,t.meta["reward_births"],t.meta["last"],frozen=tuple(k for tag in t.tags for k in tag.keys),protected=birth_protected(t.meta))
    t.model.params.clear();t.model.params.update(m.params);t.opt.m=o.m;t.opt.v=o.v
    t.meta.setdefault("owner_pruning",[]).append(expected)
    t.meta.setdefault("owner_pruning_results",[]).append(result)
    return result


def validate_journal(t,directory,run_id):
    import json,hashlib
    from pathlib import Path
    state=t.meta["growth_policy"]
    rows={}
    for f in Path(directory).glob("approval-*.json"):
        r=json.loads(f.read_bytes())
        if r.get("run_id")!=run_id or type(r.get("group")) is not int or type(r.get("approval")) is not int or r["approval"]<1 or r.get("amount") not in (50,200,500):raise ValueError("invalid approval journal")
        key=(r["group"],r["approval"])
        if key in rows:raise ValueError("duplicate approval journal")
        rows[key]=r
    group=state.get("group",1)
    ledger=state.get("approval_ledger",{})
    for n in range(1,state.get("approved",0)+1):
        r=rows.get((group,n))
        if r is None:raise ValueError("missing committed approval")
        h=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        if ledger.get(str(n))!=h:raise ValueError("committed approval mismatch")
    pending=sorted(n for g,n in rows if g==group and n>state.get("approved",0))
    if pending and pending!=list(range(state.get("approved",0)+1,pending[-1]+1)):raise ValueError("approval sequence gap")



def boundary_surgery(t,root,decision):
    """Owner surgery (Zed, 2026-12-25): set ONE existing weight to an owner-chosen value at a committed save.
    Decision file owner-boundary-surgery.json:
      {"operator":"Zed","action":"set_weight","run_id":...,"step":S,"checkpoint_sha256":<sha256 of neural-S.npz>,"key":...,"value":...}
    Only that weight's value changes. Its Adam moments (m, v), every other weight and every training mechanism stay as they are.
    Applied once, in memory, right after resuming from save S; the next save commits it through the normal chain.
    Recorded in meta owner_surgery (the decision) and owner_surgery_results (before/after)."""
    import math
    import numpy as np
    from governance_checkpoint import digest
    from pathlib import Path
    step=t.meta["step"]
    if not isinstance(decision,dict) or step%25:raise ValueError("surgery scope")
    key=decision.get("key");value=decision.get("value")
    expected=dict(operator="Zed",action="set_weight",run_id=Path(root).name,step=step,
                  checkpoint_sha256=digest(Path(root)/f"neural-{step:05d}.npz"),key=key,value=value)
    if decision!=expected or step%25:raise ValueError("surgery scope")
    if not isinstance(value,(int,float)) or isinstance(value,bool) or not math.isfinite(value):raise ValueError("surgery value")
    if key not in t.model.params:raise ValueError("surgery key: only an existing weight can be set")
    if expected in t.meta.get("owner_surgery",[]):return False
    before=float(t.model.params[key][0])
    arr=np.array(t.model.params[key],copy=True);arr[0]=float(value);t.model.params[key]=arr
    result=dict(key=key,step=step,before=before,after=float(arr[0]))
    t.meta.setdefault("owner_surgery",[]).append(expected)
    t.meta.setdefault("owner_surgery_results",[]).append(result)
    return result
