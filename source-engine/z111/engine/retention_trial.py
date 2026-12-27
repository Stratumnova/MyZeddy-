"""Training-only transaction. Assessment callback must be independent of optimizer."""
import numpy as np
from adam_trial import trial_update
def guarded_trial(opt, gradients, count, scales, assess, **kwargs):
    params={k:v.copy() for k,v in opt.params.items()}
    m={k:v.copy() for k,v in opt.m.items()};v={k:a.copy() for k,a in opt.v.items()};step=opt.step
    before=assess()
    accepted=False
    try:
        info,report=trial_update(opt,gradients,count,scales,**kwargs)
        after=assess()
        # Require item-level retention and strictly improved corrective objective.
        accepted=(set(before["correct"])<=set(after["correct"]) and
                  np.isfinite(after["loss"]) and after["loss"]<before["loss"])
        return dict(accepted=accepted,before=before,after=after,displacement=report)
    finally:
        if not accepted:
            for k,a in opt.params.items():a[...] = params[k]
            opt.m=m;opt.v=v;opt.step=step
