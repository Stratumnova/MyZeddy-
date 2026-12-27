"""Isolated behavioral rehabilitation; no answer-specific gradient construction."""
import numpy as np
from reward_tags import resolve
from pathway_attribution import intervention_gate
from adam_trial import trial_update

def rehabilitate(opt,gradients,count,tags,checkpoint,step,history,attribution,assess):
    if not intervention_gate(history,attribution):return dict(accepted=False,reason="no persistent dead end")
    if not tags or any(k!=attribution["key"] for t in tags for k in t.keys):raise ValueError("unattributed target")
    scales=resolve(tags,opt.params,checkpoint,step)
    params={k:v.copy() for k,v in opt.params.items()}
    m={k:v.copy() for k,v in opt.m.items()};v={k:a.copy() for k,a in opt.v.items()};old_step=opt.step
    before=assess()
    accepted=False
    try:
        _,report=trial_update(opt,gradients,count,scales)
        after=assess()
        for a in (before,after):
            if not all(np.isfinite(a[k]) and 0<=a[k]<=1 for k in ("dead_end_rate","completion","collapse")):raise ValueError("assessment")
        accepted=(after["dead_end_rate"]<before["dead_end_rate"] and
            after["completion"]>=before["completion"] and after["collapse"]<=before["collapse"] and
            set(before["retained"])<=set(after["retained"]))
        return dict(accepted=accepted,before=before,after=after,displacement=report)
    finally:
        if not accepted:
            for k,a in opt.params.items():a[...] = params[k]
            opt.m=m;opt.v=v;opt.step=old_step
