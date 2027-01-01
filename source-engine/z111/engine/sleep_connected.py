"""Transactional ordinary Sleep plus optional attributed rehabilitation."""
import copy, math
from sleep_xray import emit
import numpy as np
from regulated_growth_candidate import regulated_grow
from connected_governance import Controller
from completion_candidate import training_targets,observe
def sleep(controller,items,recent,authorize,clock,correction=None,skills=None,wake=None,allowance=0):
    if not items or not recent or not set(recent)<=set(items):raise ValueError("presented scope")
    m,o=controller.model,controller.opt
    def seq(k):
        q,a,_=items[k];return list(q)+list(training_targets(a)),len(q)
    def loss(model,ids):
        return float(np.mean([model.loss_and_grad(*seq(k))[0] for k in ids])) if ids else None
    chosen=[];answers=set()
    for k in sorted(set(recent),key=lambda k:m.loss_and_grad(*seq(k))[0],reverse=True):
        a=items[k][1]
        if a not in answers:chosen.append(k);answers.add(a)
        if len(chosen)==5:break
    emit("ordinary_selected",lessons=chosen)
    prior=[k for k in items if k not in chosen]
    base=controller.assess(items);local=loss(m,chosen);ret=loss(m,prior)
    tm,to=copy.deepcopy((m,o));tc=Controller(tm,to);tc.reward=copy.deepcopy(controller.reward);to.step+=clock
    added=[]
    def trial_gate(n,a,source):return n+a-len(m.params)<=500
    for _ in range(2):
        for k in chosen:
            emit("ordinary_replay",lesson=k)
            s,b=seq(k)
            added+=regulated_grow(tm,to,s,b,trial_gate,contrast=chosen,seqs={i:seq(i) for i in chosen},sleep=True)
            added+=regulated_grow(tm,to,s,b,trial_gate,sleep=True)
            emit("ordinary_growth",lesson=k,added=list(added))
            if skills is not None:
                q,a,_=items[k]
                tc.replay(skills[k],k,q,a)
            else:
                _,g=tm.loss_and_grad(s,b);to.update(g,1)
    after=tc.assess(items);newlocal=loss(tm,chosen);newret=loss(tm,prior)
    import sleep_policy as rules
    pairs={i:(q,a) for i,(q,a,_) in items.items()}
    exchange=rules.trade(pairs,base["retained"],after["retained"],len(m.params),allowance,rules.profile(m,pairs),rules.profile(tm,pairs))
    keep=(newlocal<local and (ret is None or newret<=ret+1e-10) and exchange["ok"])
    # Optional rehabilitation is separate from ordinary replay; same-state neutral comparison.
    rehab=None
    if correction is not None:raise PermissionError("rehabilitation requires independently bound post-replay checkpoint")
    if keep and added:keep=bool(authorize(len(m.params),len(added),"ordinary_sleep"))
    updates=to.step-o.step-clock
    if keep:
        m.params.clear();m.params.update(tm.params);m.width=tm.width
        m.peak_train_sat=tm.peak_train_sat;m.peak_exam_sat=tm.peak_exam_sat;m.sat_counts=tm.sat_counts
        o.m=to.m;o.v=to.v;controller.reward=tc.reward
    return dict(accepted=keep,trade=exchange,chosen=chosen,added=added if keep else [],local_before=local,local_after=newlocal,retention_before=ret,retention_after=newret,behavior_before=base,behavior_trial=after,rehabilitation=rehab,sleep_updates=clock+(updates if keep else 0))
